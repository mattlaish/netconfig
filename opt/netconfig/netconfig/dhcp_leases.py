"""INV-06: read-only DHCP lease import and comparison with observed use.

An administrator copies a DHCP server's lease file into the lease directory
(``NETCONFIG_DHCP_DIR`` or ``$NETCONFIG_HOME/dhcp``) and imports it under a
source name. Supported formats (detected from the content):

* ISC dhcpd ``dhcpd.leases`` (times in UTC, the dhcpd default; the last
  block for an address wins, as dhcpd appends)
* Kea ``kea-leases4.csv`` (memfile)
* dnsmasq ``dnsmasq.leases``
* Windows ``Get-DhcpServerv4Lease | Export-Csv`` (expiry is a local-time
  string and is not interpreted; ``AddressState`` decides active)

Leases are compared with ARP history (INV-05), managed devices and the
latest DNS check. Nothing is written to a DHCP server, DNS or the
inventory, and NetConfig never connects to a DHCP server.
"""
import calendar
import csv
import hashlib
import io
import ipaddress
import json
import os
import re
import stat
import time

MAX_FILE_BYTES = 16 * 1024 * 1024
MAX_LEASES = 50000
RECENT = 24 * 3600
_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,199}")
_MAC = re.compile(r"^([0-9a-f]{2})[:-]?([0-9a-f]{2})[:-]?([0-9a-f]{2})[:-]?([0-9a-f]{2})[:-]?([0-9a-f]{2})[:-]?([0-9a-f]{2})$")
KINDS = ("mac_mismatch", "used_after_expiry", "managed_on_lease", "mac_multiple_leases", "hostname_differs")
LABELS = {"mac_mismatch": "address used by another MAC", "used_after_expiry": "in use after the lease ended",
          "managed_on_lease": "managed device on a dynamic lease", "mac_multiple_leases": "MAC holds several active leases",
          "hostname_differs": "lease hostname differs from PTR"}


def lease_dir(manager):
    return os.environ.get("NETCONFIG_DHCP_DIR") or os.path.join(manager.paths.home, "dhcp")


def mac(value):
    m = _MAC.match(str(value or "").strip().lower())
    return ":".join(m.groups()) if m else ""


def _ip(value):
    try:
        addr = ipaddress.ip_address(str(value).strip())
    except ValueError:
        return ""
    return str(addr) if addr.version == 4 else ""


def _host(value):
    value = str(value or "").strip().strip('"').rstrip(".").lower()
    return value[:253] if value and value != "*" and value.isprintable() else ""


def _lease(ip, hw, hostname, starts, ends, state):
    return {"ip": ip, "mac": hw, "hostname": hostname, "starts": starts, "ends": ends, "state": state}


# ---------------------------------------------------------------- parsers
_ISC_TIME = re.compile(r"\d (\d{4})/(\d{2})/(\d{2}) (\d{2}):(\d{2}):(\d{2})")


def _isc_time(text):
    text = text.strip()
    if text == "never":
        return None
    if text.startswith("epoch "):
        return float(text.split()[1])
    m = _ISC_TIME.fullmatch(text)
    if not m:
        raise ValueError(f"unreadable time '{text}'")
    return float(calendar.timegm(tuple(int(x) for x in m.groups()) + (0, 0, 0)))


def parse_isc(text):
    leases = {}
    for m in re.finditer(r"lease\s+([0-9.]+)\s*\{(.*?)\}", text, re.S):
        ip, body = _ip(m.group(1)), m.group(2)
        if not ip:
            continue
        fields = {}
        for stmt in body.split(";"):
            stmt = stmt.strip()
            for key in ("starts", "ends", "binding state", "hardware ethernet", "client-hostname"):
                if stmt.startswith(key + " "):
                    fields[key] = stmt[len(key) + 1:].strip()
        state = fields.get("binding state", "active").lower()
        leases[ip] = _lease(ip, mac(fields.get("hardware ethernet")), _host(fields.get("client-hostname")),
                            _isc_time(fields["starts"]) if "starts" in fields else None,
                            _isc_time(fields["ends"]) if "ends" in fields else None,
                            "active" if state == "active" else state)
    return list(leases.values())


def parse_kea(text):
    out = []
    for row in csv.DictReader(io.StringIO(text)):
        ip = _ip(row.get("address"))
        if not ip:
            continue
        expire = float(row.get("expire") or 0) or None
        life = float(row.get("valid_lifetime") or 0)
        state = {"0": "active", "1": "declined", "2": "expired"}.get(str(row.get("state") or "0").strip(), "unknown")
        out.append(_lease(ip, mac(row.get("hwaddr")), _host(row.get("hostname")),
                          (expire - life) if expire and life else None, expire, state))
    return out


def parse_dnsmasq(text):
    out = []
    for line in text.splitlines():
        parts = line.split()
        if len(parts) < 4 or not parts[0].isdigit():
            continue
        ip = _ip(parts[2])
        if not ip:
            continue
        expiry = float(parts[0]) or None      # 0 means an infinite lease
        out.append(_lease(ip, mac(parts[1]), _host(parts[3]), None, expiry, "active"))
    return out


def parse_windows(text):
    out = []
    lines = [line for line in text.splitlines() if not line.startswith("#TYPE")]
    for row in csv.DictReader(io.StringIO("\n".join(lines))):
        ip = _ip(row.get("IPAddress"))
        if not ip:
            continue
        state = str(row.get("AddressState") or "").strip().lower()
        # ActiveReservation / InactiveReservation are reservations, not dynamic leases.
        kind = ("reserved" if "reservation" in state and state.startswith("active") else
                "inactive-reservation" if "reservation" in state else
                "active" if state.startswith("active") else state or "unknown")
        out.append(_lease(ip, mac(row.get("ClientId")), _host(row.get("HostName")), None, None, kind))
    return out


def detect(text):
    head = text.lstrip()[:4000]
    first = head.splitlines()[0] if head else ""
    if first.startswith("address,hwaddr"):
        return "kea", parse_kea
    if first.startswith("#TYPE") or '"IPAddress"' in first or first.startswith("IPAddress,"):
        return "windows", parse_windows
    if re.search(r"^\s*lease\s+[0-9.]+\s*\{", head, re.M):
        return "isc", parse_isc
    if re.match(r"\d+ \S+ [0-9.]+ ", first):
        return "dnsmasq", parse_dnsmasq
    raise ValueError("The file is not an ISC dhcpd, Kea, dnsmasq or Windows lease export.")


# ---------------------------------------------------------------- import
def _read(manager, filename):
    if not isinstance(filename, str) or not _NAME.fullmatch(filename):
        raise ValueError("Use the lease file name only (letters, digits, '.', '_', '+', '-').")
    base = lease_dir(manager)
    path = os.path.join(base, filename)
    try:
        st = os.lstat(path)
    except FileNotFoundError:
        raise ValueError(f"{filename} is not in {base}.") from None
    if not stat.S_ISREG(st.st_mode):
        raise ValueError(f"{filename} must be a regular file, not a link or directory.")
    if st.st_size <= 0 or st.st_size > MAX_FILE_BYTES:
        raise ValueError("The lease file must be between 1 byte and 16 MiB.")
    with open(path, "rb") as fh:
        raw = fh.read(MAX_FILE_BYTES + 1)
    return raw, st.st_mtime


def import_file(manager, actor, source, filename, *, now=None):
    now = time.time() if now is None else float(now)
    source = str(source or "").strip()
    if not source or len(source) > 80 or not source.isprintable():
        raise ValueError("Enter a source name of 1-80 printable characters (for example the DHCP server).")
    raw, mtime = _read(manager, filename)
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("utf-16") if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else raw.decode("latin-1")
    fmt, parser = detect(text)
    try:
        leases = parser(text)
    except (ValueError, KeyError, csv.Error) as exc:
        raise ValueError(f"The {fmt} lease file could not be read: {exc}.") from None
    if not leases:
        raise ValueError("The file contains no IPv4 leases.")
    if len(leases) > MAX_LEASES:
        raise ValueError(f"At most {MAX_LEASES} leases per file.")
    digest = hashlib.sha256(raw).hexdigest()
    conn = manager.db.conn
    try:
        old = conn.execute("SELECT id FROM dhcp_lease_sources WHERE name=?", (source,)).fetchone()
        if old is not None:
            conn.execute("DELETE FROM dhcp_leases WHERE source_id=?", (old["id"],))
            conn.execute("DELETE FROM dhcp_lease_sources WHERE id=?", (old["id"],))
        active = sum(1 for lease in leases if _active(lease, now))
        cur = conn.execute(
            "INSERT INTO dhcp_lease_sources (name, filename, format, sha256, file_mtime, lease_count, active_count, "
            "imported_by, imported_ts) VALUES (?,?,?,?,?,?,?,?,?)",
            (source, filename, fmt, digest, mtime, len(leases), active, str(actor)[:128], now))
        source_id = cur.lastrowid if getattr(cur, "lastrowid", None) else conn.execute(
            "SELECT id FROM dhcp_lease_sources WHERE name=?", (source,)).fetchone()["id"]
        for lease in leases:
            conn.execute("INSERT INTO dhcp_leases (source_id, ip, mac, hostname, starts, ends, state) VALUES (?,?,?,?,?,?,?)",
                         (source_id, lease["ip"], lease["mac"], lease["hostname"], lease["starts"], lease["ends"],
                          lease["state"]))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    manager.db.audit(actor, "dhcp_lease_import", source, json.dumps(
        {"file": filename, "format": fmt, "sha256": digest, "leases": len(leases), "active": active,
         "replaced": old is not None}))
    return {"source": source, "format": fmt, "leases": len(leases), "active": active, "replaced": old is not None}


def delete_source(manager, actor, source_id):
    conn = manager.db.conn
    row = conn.execute("SELECT * FROM dhcp_lease_sources WHERE id=?", (int(source_id),)).fetchone()
    if row is None:
        raise ValueError("That lease source does not exist.")
    try:
        conn.execute("DELETE FROM dhcp_leases WHERE source_id=?", (row["id"],))
        conn.execute("DELETE FROM dhcp_lease_sources WHERE id=?", (row["id"],))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    manager.db.audit(actor, "dhcp_lease_source_delete", row["name"], json.dumps({"sha256": row["sha256"]}))
    return row["name"]


def sources(manager):
    return [dict(r) for r in manager.db.conn.execute("SELECT * FROM dhcp_lease_sources ORDER BY name")]


def _active(lease, now):
    return lease["state"] == "active" and (lease["ends"] is None or lease["ends"] > now)


def leases(manager, query="", limit=500):
    sql = ("SELECT l.*, s.name AS source FROM dhcp_leases l JOIN dhcp_lease_sources s ON s.id=l.source_id")
    params = []
    q = str(query or "").strip().lower()
    if q:
        hw = mac(q)
        sql += " WHERE l.ip=? OR l.mac=? OR l.hostname LIKE ?"
        params += [q, hw or q, f"%{q}%"]
    sql += " ORDER BY l.ip, s.name LIMIT ?"
    params.append(int(limit))
    return [dict(r) for r in manager.db.conn.execute(sql, params)]


# ---------------------------------------------------------------- comparison
def evaluate(manager, *, now=None):
    now = time.time() if now is None else float(now)
    rows = [dict(r) for r in manager.db.conn.execute(
        "SELECT l.*, s.name AS source FROM dhcp_leases l JOIN dhcp_lease_sources s ON s.id=l.source_id")]
    if not rows:
        return []
    seen = {}
    for r in manager.db.conn.execute(
            "SELECT ip, mac, MAX(last_seen) AS last_seen FROM ip_mac_history WHERE last_seen>=? GROUP BY ip, mac",
            (now - 7 * 86400,)):
        seen.setdefault(r["ip"], []).append((mac(r["mac"]), float(r["last_seen"])))
    managed = {}
    for dev in manager.inv.all():
        addr = _ip(dev.get("host"))
        if addr:
            managed.setdefault(addr, []).append(dev["name"])
    ptr = {}
    from .dns_reconcile import runs
    latest = runs(manager, limit=1)
    if latest:
        ptr = {r["address"]: r["ptr"] for r in latest[0]["results"] if r["address"] and r["ptr"]}
    findings = []

    def add(kind, lease, detail):
        findings.append({"kind": kind, "ip": lease["ip"], "mac": lease["mac"], "hostname": lease["hostname"],
                         "source": lease["source"], "detail": detail})
    by_mac = {}
    for lease in rows:
        active = _active(lease, now)
        observed = seen.get(lease["ip"], [])
        others = [(m, ts) for m, ts in observed if m and lease["mac"] and m != lease["mac"] and now - ts <= RECENT]
        if active and others:
            add("mac_mismatch", lease, "ARP saw " + ", ".join(sorted({m for m, _ in others})[:3])
                + " in the last 24 h; the lease is for " + lease["mac"])
        if not active and lease["ends"] and lease["state"] in ("active", "free", "expired", "released"):
            after = [ts for m, ts in observed if m == lease["mac"] and ts > lease["ends"] and now - ts <= RECENT]
            if after:
                add("used_after_expiry", lease, "lease ended " + time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(lease["ends"]))
                    + "; still seen in ARP " + time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(max(after))))
        if active and lease["ip"] in managed:
            add("managed_on_lease", lease, "managed device " + ", ".join(managed[lease["ip"]])
                + " uses this address; a dynamic lease can move it (use a reservation)")
        if active and lease["mac"]:
            by_mac.setdefault(lease["mac"], []).append(lease)
        if active and lease["hostname"] and lease["ip"] in ptr:
            if lease["hostname"].split(".", 1)[0] != ptr[lease["ip"]].split(".", 1)[0]:
                add("hostname_differs", lease, f"PTR is {ptr[lease['ip']]} (latest DNS check)")
    for hw, held in by_mac.items():
        addresses = sorted({lease["ip"] for lease in held}, key=ipaddress.ip_address)
        if len(addresses) > 1:
            add("mac_multiple_leases", held[0], "active leases for " + ", ".join(addresses[:6])
                + (" (sources: " + ", ".join(sorted({lease["source"] for lease in held})) + ")"))
    order = {k: i for i, k in enumerate(KINDS)}
    findings.sort(key=lambda f: (order[f["kind"]], ipaddress.ip_address(f["ip"])))
    return findings
