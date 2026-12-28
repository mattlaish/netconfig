"""DSC-04: find devices registered more than once and merge them by hand.

The same switch or firewall is often added twice, under two management
addresses (an SVI and a loopback, an in-band and an out-of-band address);
both entries are then polled, collected and alerted on. Candidates are
grouped by identity the devices report themselves:

* strong: the same chassis serial number (ENTITY-MIB or LLDP identity) or
  the same chassis MAC address
* weak: the same sysName together with the same sysObjectID

Nothing is merged automatically. An operator chooses the entry to keep; the
other entry is disabled (it stays in the inventory with its history, and
disabled devices are skipped by collection, monitoring and SNMP polling),
its group memberships are added to the kept device, and it is tagged
``merged-into:<kept>``. Every merge is recorded with its evidence and can
be undone, which restores the duplicate's previous enabled state.
"""
import json
import re
import time

_BAD_SERIAL = {"", "0", "none", "n/a", "na", "unknown", "not available", "notavailable", "default", "123456789"}
_MAC = re.compile(r"^([0-9a-f]{2}:){5}[0-9a-f]{2}$")


def _serial(value):
    text = str(value or "").strip()
    return "" if text.lower() in _BAD_SERIAL or len(text) < 4 or len(text) > 64 else text.upper()


def _mac(value):
    text = str(value or "").strip().lower().replace("-", ":")
    if not _MAC.match(text) or text in ("00:00:00:00:00:00", "ff:ff:ff:ff:ff:ff"):
        return ""
    return text


def identities(manager):
    """{device: {"serial": set, "mac": set, "name": (sysname, sysobjectid) or None, "enabled": bool}}"""
    from .web_hardware_inventory import device_inventory
    out = {}
    conn = manager.db.conn
    ident = {r["device"]: dict(r) for r in conn.execute("SELECT * FROM topology_device_identity")}
    facts = {r["device"]: dict(r) for r in conn.execute("SELECT device, sysname, sysobjectid FROM device_facts")}
    for dev in manager.inv.all():
        name = dev["name"]
        serials, macs = set(), set()
        row = ident.get(name) or {}
        if _serial(row.get("chassis_serial")):
            serials.add(_serial(row.get("chassis_serial")))
        if _mac(row.get("chassis_mac")):
            macs.add(_mac(row.get("chassis_mac")))
        for item in device_inventory(manager, name):
            if item["class"] in ("chassis", "stack") and _serial(item.get("serial")):
                serials.add(_serial(item["serial"]))
        fact = facts.get(name) or {}
        sysname = str(fact.get("sysname") or row.get("sys_name") or "").strip().lower()
        oid = str(fact.get("sysobjectid") or "").strip()
        out[name] = {"serial": serials, "mac": macs, "name": (sysname, oid) if sysname and oid else None,
                     "enabled": bool(dev.get("enabled", 1)), "host": dev.get("host", "")}
    return out


def candidates(manager):
    """Groups of devices sharing identity evidence, strongest first; merged duplicates are left out."""
    ids = identities(manager)
    merged = {r["duplicate"] for r in manager.db.conn.execute("SELECT duplicate FROM device_merges WHERE undone_ts IS NULL")}
    keys = {}
    for name, info in ids.items():
        if name in merged:
            continue
        for s in info["serial"]:
            keys.setdefault(("serial", s), set()).add(name)
        for m in info["mac"]:
            keys.setdefault(("mac", m), set()).add(name)
        if info["name"]:
            keys.setdefault(("name", "/".join(info["name"])), set()).add(name)
    groups = {}
    for (kind, value), members in keys.items():
        if len(members) < 2:
            continue
        group = groups.setdefault(frozenset(members), [])
        group.append({"kind": kind, "value": value})
    out = []
    for members, evidence in groups.items():
        strong = any(e["kind"] in ("serial", "mac") for e in evidence)
        out.append({"devices": sorted(members), "strength": "strong" if strong else "weak",
                    "evidence": sorted(evidence, key=lambda e: (e["kind"] != "serial", e["kind"] != "mac", e["value"])),
                    "hosts": {n: ids[n]["host"] for n in members}, "enabled": {n: ids[n]["enabled"] for n in members}})
    out.sort(key=lambda g: (g["strength"] != "strong", g["devices"]))
    return out


def shared_evidence(manager, keep, duplicate):
    ids = identities(manager)
    a, b = ids.get(keep), ids.get(duplicate)
    if a is None or b is None:
        return None
    evidence = [{"kind": "serial", "value": s} for s in sorted(a["serial"] & b["serial"])]
    evidence += [{"kind": "mac", "value": m} for m in sorted(a["mac"] & b["mac"])]
    if a["name"] and a["name"] == b["name"]:
        evidence.append({"kind": "name", "value": "/".join(a["name"])})
    return evidence


def merge(manager, actor, keep, duplicate, reason, *, now=None):
    now = time.time() if now is None else float(now)
    reason = str(reason or "").strip()
    if not reason or len(reason) > 300 or not reason.isprintable():
        raise ValueError("Enter a reason of 1-300 printable characters.")
    if keep == duplicate:
        raise ValueError("Choose two different devices.")
    evidence = shared_evidence(manager, keep, duplicate)
    if evidence is None:
        raise ValueError("Both devices must exist.")
    if not evidence:
        raise ValueError(f"{keep} and {duplicate} report no shared serial number, chassis MAC or sysName/sysObjectID.")
    conn = manager.db.conn
    if conn.execute("SELECT 1 FROM device_merges WHERE undone_ts IS NULL AND (duplicate=? OR duplicate=?)",
                    (keep, duplicate)).fetchone():
        raise ValueError("One of these devices is already merged into another; undo that merge first.")
    dup = manager.inv.get(duplicate)
    prior = 1 if dup.get("enabled", 1) else 0
    groups = [r["group_name"] for r in conn.execute("SELECT group_name FROM group_members WHERE device_name=?", (duplicate,))]
    have = {r["group_name"] for r in conn.execute("SELECT group_name FROM group_members WHERE device_name=?", (keep,))}
    added = [g for g in groups if g not in have]
    from .site_snmp_controller import write_transaction
    with write_transaction(conn):
        for group in added:
            conn.execute("INSERT INTO group_members (group_name, device_name) VALUES (?,?)", (group, keep))
        conn.execute("UPDATE devices SET enabled=0, updated=? WHERE name=?", (now, duplicate))
        cur = conn.execute(
            "INSERT INTO device_merges (keep, duplicate, evidence, reason, groups_added, prior_enabled, merged_by, merged_ts) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (keep, duplicate, json.dumps(evidence), reason, json.dumps(added), prior, str(actor)[:128], now))
        merge_id = cur.lastrowid if getattr(cur, "lastrowid", None) else conn.execute(
            "SELECT MAX(id) AS id FROM device_merges").fetchone()["id"]
        manager.db.audit(actor, "device_merge", duplicate, json.dumps(
            {"id": merge_id, "keep": keep, "evidence": evidence, "groups_added": added, "reason": reason}))
    manager.inv.update_operator_fields(duplicate, add_tags=(f"merged-into:{keep}",))
    return merge_id


def undo(manager, actor, merge_id, *, now=None):
    now = time.time() if now is None else float(now)
    conn = manager.db.conn
    row = conn.execute("SELECT * FROM device_merges WHERE id=? AND undone_ts IS NULL", (int(merge_id),)).fetchone()
    if row is None:
        raise ValueError("That merge is not active.")
    from .site_snmp_controller import write_transaction
    with write_transaction(conn):
        conn.execute("UPDATE devices SET enabled=?, updated=? WHERE name=?", (row["prior_enabled"], now, row["duplicate"]))
        conn.execute("UPDATE device_merges SET undone_ts=?, undone_by=? WHERE id=?", (now, str(actor)[:128], row["id"]))
        manager.db.audit(actor, "device_merge_undo", row["duplicate"],
                         json.dumps({"id": row["id"], "keep": row["keep"], "restored_enabled": bool(row["prior_enabled"])}))
    return row["duplicate"]


def history(manager, limit=100):
    out = []
    for r in manager.db.conn.execute("SELECT * FROM device_merges ORDER BY merged_ts DESC, id DESC LIMIT ?", (int(limit),)):
        item = dict(r)
        item["evidence"] = json.loads(item["evidence"])
        item["groups_added"] = json.loads(item["groups_added"])
        out.append(item)
    return out
