"""INV-06: read-only DNS reconciliation of managed devices and observed addresses.

For every managed device (and optionally every address seen in ARP within
one subnet) this asks the controller's system resolver, never a DNS server
chosen here:

* device name given as a DNS name: does it resolve?
* address: is there a PTR record, and does the PTR name resolve back to the
  same address (forward-confirmed reverse DNS)?
* device given as an address: does the PTR name's first label differ from
  the device name? (informational)

Nothing is written to DNS, DHCP or the inventory. A lookup that errors or
does not finish within the run deadline is "unknown", never a mismatch.
Runs are saved (latest ``KEEP`` runs) so a change in DNS shows up between runs.
"""
import ipaddress
import json
import queue
import socket
import threading
import time

MAX_ADDRESSES = 1024
WORKERS = 8
DEADLINE = 30.0
KEEP = 20
STATES = ("ptr_mismatch", "ptr_name_missing", "name_not_found", "no_ptr", "unknown", "ok")
LABELS = {"ok": "PTR confirmed", "no_ptr": "no PTR record", "ptr_mismatch": "PTR name points elsewhere",
          "ptr_name_missing": "PTR name does not resolve", "name_not_found": "device name does not resolve",
          "unknown": "lookup failed or timed out"}
_NOT_FOUND = "not_found"


def forward(name):
    """Addresses for a name, _NOT_FOUND, or None when the lookup failed."""
    try:
        rows = socket.getaddrinfo(name, None, socket.AF_UNSPEC, socket.SOCK_STREAM)
    except socket.gaierror as exc:
        if exc.errno in {socket.EAI_NONAME, getattr(socket, "EAI_NODATA", socket.EAI_NONAME)}:
            return _NOT_FOUND
        return None
    except (OSError, UnicodeError):
        return None
    out = set()
    for row in rows[:256]:
        try:
            out.add(str(ipaddress.ip_address(row[4][0].split("%", 1)[0])))
        except (ValueError, IndexError, TypeError):
            continue
    return out or None


def reverse(address):
    """PTR name, _NOT_FOUND, or None when the lookup failed."""
    try:
        name = socket.gethostbyaddr(address)[0]
    except socket.herror as exc:
        return _NOT_FOUND if exc.errno in (1, 4) else None     # HOST_NOT_FOUND, NO_DATA
    except (OSError, UnicodeError):
        return None
    name = str(name or "").strip().rstrip(".").lower()
    return name if name and len(name) <= 253 and name.isprintable() else None


def _literal(value):
    try:
        return str(ipaddress.ip_address(str(value).strip()))
    except ValueError:
        return None


def targets(manager, cidr=""):
    """(address or None, device, host) tuples, managed devices first."""
    out, seen = [], set()
    for dev in manager.inv.all():
        host = str(dev.get("host") or "").strip()
        out.append((_literal(host), dev["name"], host))
        if _literal(host):
            seen.add(_literal(host))
    if cidr:
        from .ipam_observed import observed
        try:
            net = ipaddress.ip_network(str(cidr).strip(), strict=False)
        except ValueError:
            raise ValueError("Enter a subnet such as 10.20.0.0/24.") from None
        for address in observed(manager.db, str(net))["addresses"]:
            if address not in seen:
                out.append((address, "", ""))
                seen.add(address)
    if len(out) > MAX_ADDRESSES:
        raise ValueError(f"At most {MAX_ADDRESSES} devices and addresses per run; choose a smaller subnet.")
    return out


def _check(address, device, host):
    rows = []
    if address is None:
        found = forward(host)
        if found == _NOT_FOUND:
            return [{"address": "", "device": device, "host": host, "ptr": "", "state": "name_not_found", "note": ""}]
        if found is None:
            return [{"address": "", "device": device, "host": host, "ptr": "", "state": "unknown",
                     "note": "name lookup failed"}]
        addresses = sorted(found, key=ipaddress.ip_address)[:8]
    else:
        addresses = [address]
    for addr in addresses:
        ptr = reverse(addr)
        row = {"address": addr, "device": device, "host": host, "ptr": "", "state": "ok", "note": ""}
        if ptr == _NOT_FOUND:
            row["state"] = "no_ptr"
        elif ptr is None:
            row.update(state="unknown", note="PTR lookup failed")
        else:
            row["ptr"] = ptr
            back = forward(ptr)
            if back == _NOT_FOUND:
                row["state"] = "ptr_name_missing"
            elif back is None:
                row.update(state="unknown", note="PTR name lookup failed")
            elif addr not in back:
                row.update(state="ptr_mismatch", note="resolves to " + ", ".join(sorted(back)[:4]))
            elif device and address is not None and ptr.split(".", 1)[0] != device.lower().split(".", 1)[0]:
                row["note"] = "PTR name differs from the device name"
        rows.append(row)
    return rows


def check_all(items, *, workers=WORKERS, deadline=DEADLINE):
    """Run lookups in daemon threads; anything unfinished at the deadline is unknown."""
    work = queue.Queue()
    for index, item in enumerate(items):
        work.put((index, item))
    done = {}
    lock = threading.Lock()

    def run():
        while True:
            try:
                index, item = work.get_nowait()
            except queue.Empty:
                return
            try:
                rows = _check(*item)
            except Exception:
                rows = None
            with lock:
                done[index] = rows
    threads = [threading.Thread(target=run, daemon=True, name="dns-reconcile") for _ in range(max(1, min(workers, len(items))))]
    for t in threads:
        t.start()
    end = time.monotonic() + deadline
    for t in threads:
        t.join(max(0.0, end - time.monotonic()))
    out = []
    with lock:
        finished = dict(done)
    for index, (address, device, host) in enumerate(items):
        rows = finished.get(index)
        if rows is None:
            rows = [{"address": address or "", "device": device, "host": host, "ptr": "", "state": "unknown",
                     "note": "not finished before the deadline" if index not in finished else "lookup error"}]
        out.extend(rows)
    order = {s: i for i, s in enumerate(STATES)}
    out.sort(key=lambda r: (order[r["state"]], r["device"] == "", r["device"].lower(), r["address"]))
    return out


def run(manager, actor, cidr="", *, now=None):
    now = time.time() if now is None else float(now)
    items = targets(manager, cidr)
    if not items:
        raise ValueError("No managed devices or observed addresses to check.")
    rows = check_all(items)
    summary = {s: sum(1 for r in rows if r["state"] == s) for s in STATES}
    conn = manager.db.conn
    cur = conn.execute(
        "INSERT INTO dns_reconcile_runs (created_ts, actor, scope, summary, results) VALUES (?,?,?,?,?)",
        (now, str(actor)[:128], str(cidr or "").strip(), json.dumps(summary), json.dumps(rows)))
    run_id = cur.lastrowid if getattr(cur, "lastrowid", None) else conn.execute(
        "SELECT MAX(id) AS id FROM dns_reconcile_runs").fetchone()["id"]
    conn.execute("DELETE FROM dns_reconcile_runs WHERE id < (SELECT MIN(id) FROM "
                 "(SELECT id FROM dns_reconcile_runs ORDER BY id DESC LIMIT ?) AS kept)", (KEEP,))
    conn.commit()
    manager.db.audit(actor, "dns_reconcile_run", str(cidr or "devices"),
                     json.dumps({"id": run_id, "targets": len(items), **summary}))
    return run_id


def runs(manager, limit=KEEP):
    out = []
    for r in manager.db.conn.execute("SELECT * FROM dns_reconcile_runs ORDER BY id DESC LIMIT ?", (int(limit),)):
        item = dict(r)
        item["summary"] = json.loads(item["summary"])
        item["results"] = json.loads(item["results"])
        out.append(item)
    return out


def changes(newer, older):
    """Rows whose state or PTR changed between two runs (by device and address)."""
    def key(r):
        return (r["device"], r["address"] or r["host"])
    before = {key(r): r for r in older["results"]}
    out = []
    for row in newer["results"]:
        prev = before.get(key(row))
        if prev is not None and (prev["state"] != row["state"] or prev["ptr"] != row["ptr"]):
            out.append({"device": row["device"], "address": row["address"] or row["host"],
                        "was": prev["state"], "now": row["state"], "ptr_was": prev["ptr"], "ptr_now": row["ptr"]})
    return out


def build_change_draft(reconcile_rows, *, domain="", actor=""):
    """Turn read-only DNS reconciliation findings into reviewable change proposals.

    Never modifies DNS or DHCP directly; every item is marked ``requires_approval=True``.
    """
    dom = str(domain or "").strip().strip(".").lower()
    proposals = []
    for row in reconcile_rows or ():
        state = str(row.get("state") or "")
        dev = str(row.get("device") or "").strip()
        addr = str(row.get("address") or "").strip()
        host = str(row.get("host") or "").strip()
        ptr = str(row.get("ptr") or "").strip()
        fqdn = ""
        if dev:
            fqdn = dev.lower() if "." in dev or not dom else f"{dev.lower()}.{dom}"
        if state == "no_ptr" and addr and fqdn:
            proposals.append({
                "action": "add",
                "record_type": "PTR",
                "name": addr,
                "value": fqdn,
                "reason": "Observed address has no PTR record",
                "requires_approval": True,
            })
        elif state == "ptr_mismatch" and addr and fqdn:
            proposals.append({
                "action": "update",
                "record_type": "PTR",
                "name": addr,
                "value": fqdn,
                "previous": ptr,
                "reason": row.get("note") or "PTR target does not resolve back to address",
                "requires_approval": True,
            })
        elif state == "ptr_name_missing" and ptr and addr:
            proposals.append({
                "action": "add",
                "record_type": "AAAA" if ":" in addr else "A",
                "name": ptr,
                "value": addr,
                "reason": "PTR hostname does not resolve forward",
                "requires_approval": True,
            })
        elif state == "name_not_found" and host:
            proposals.append({
                "action": "review",
                "record_type": "A/AAAA",
                "name": host,
                "value": "",
                "reason": "Device hostname does not resolve; confirm IP or remove stale inventory entry",
                "requires_approval": True,
            })
    return {
        "created_by": str(actor or ""),
        "domain": dom,
        "count": len(proposals),
        "applied": False,
        "proposals": proposals,
    }


def record_change_draft(manager, actor, reconcile_rows, *, domain=""):
    """Build a DNS change draft and record an audit trail entry."""
    draft = build_change_draft(reconcile_rows, domain=domain, actor=actor)
    manager.db.audit(
        str(actor),
        "dns_change_draft_created",
        draft["domain"] or "default",
        json.dumps({"count": draft["count"], "applied": False}),
    )
    return draft
