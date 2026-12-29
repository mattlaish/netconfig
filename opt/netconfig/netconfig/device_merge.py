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
its missing group memberships are added to the kept device, and it is tagged
``merged-into:<kept>``. All mutations happen inside a single transaction.
Every merge is recorded with its evidence and can be undone, which restores
the duplicate's previous enabled state, removes its ``merged-into:`` tag,
and removes group memberships that were added by that merge (unless now
referenced by an explicit device inheritance policy).
"""
import json
import re
import time

_BAD_SERIAL = {"", "0", "none", "n/a", "na", "unknown", "not available", "notavailable", "default", "123456789"}
_MAC = re.compile(r"^([0-9a-f]{2}:){5}[0-9a-f]{2}$")
_ENTITY_PREFIX = "1.3.6.1.2.1.47.1.1.1.1."


def _serial(value):
    text = str(value or "").strip()
    return "" if text.lower() in _BAD_SERIAL or len(text) < 4 or len(text) > 64 else text.upper()


def _mac(value):
    text = str(value or "").strip().lower().replace("-", ":")
    if not _MAC.match(text) or text in ("00:00:00:00:00:00", "ff:ff:ff:ff:ff:ff"):
        return ""
    return text


def _load_tags(raw):
    if not raw:
        return []
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, list) else []
    except json.JSONDecodeError:
        return []


def _update_merged_tag(conn, name, *, add="", remove_prefix="merged-into:", now=None):
    """Update a device's merged-into tag inside the caller's write transaction."""
    row = conn.execute("SELECT tags FROM devices WHERE name=?", (name,)).fetchone()
    if row is None:
        raise ValueError(f"Device '{name}' no longer exists.")
    tags = [t for t in _load_tags(row["tags"]) if not (isinstance(t, str) and t.startswith(remove_prefix))]
    if add and add not in tags:
        tags.append(add)
    ts = time.time() if now is None else float(now)
    conn.execute("UPDATE devices SET tags=?, updated=? WHERE name=?", (json.dumps(tags), ts, name))


def _bulk_entity_serials(conn, target_devices=None):
    """Fetch ENTITY-MIB chassis/stack serial numbers in one query (avoids N+1)."""
    from .hardware_mib import hardware_inventory
    if target_devices is not None:
        names = [str(n) for n in target_devices if n]
        if not names:
            return {}
        placeholders = ",".join("?" for _ in names)
        rows = conn.execute(
            f"SELECT device, oid, value, ts FROM mib_values WHERE device IN ({placeholders}) "
            "AND oid LIKE ? ORDER BY device, oid",
            (*names, _ENTITY_PREFIX + "%"),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT device, oid, value, ts FROM mib_values WHERE oid LIKE ? ORDER BY device, oid",
            (_ENTITY_PREFIX + "%",),
        ).fetchall()
    grouped = {}
    for r in rows:
        grouped.setdefault(r["device"], []).append(dict(r))
    out = {}
    for dev_name, dev_rows in grouped.items():
        serials = set()
        for item in hardware_inventory(dev_rows):
            if item["class"] in ("chassis", "stack"):
                s = _serial(item.get("serial"))
                if s:
                    serials.add(s)
        if serials:
            out[dev_name] = serials
    return out


def _open_alert_counts(conn, target_devices=None):
    """Return {device: count} of OPEN/ACKNOWLEDGED alerts when the table exists."""
    table_check = (
        "SELECT 1 FROM information_schema.tables WHERE table_schema=current_schema() AND table_name='operational_alerts'"
        if getattr(conn, "dialect", "sqlite") == "postgres"
        else "SELECT 1 FROM sqlite_master WHERE type='table' AND name='operational_alerts'"
    )
    if not conn.execute(table_check).fetchone():
        return {}
    if target_devices is not None:
        names = [str(n) for n in target_devices if n]
        if not names:
            return {}
        placeholders = ",".join("?" for _ in names)
        rows = conn.execute(
            f"SELECT device, COUNT(*) AS n FROM operational_alerts "
            f"WHERE device IN ({placeholders}) AND state IN ('OPEN','ACKNOWLEDGED') GROUP BY device",
            tuple(names),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT device, COUNT(*) AS n FROM operational_alerts "
            "WHERE state IN ('OPEN','ACKNOWLEDGED') GROUP BY device"
        ).fetchall()
    return {r["device"]: int(r["n"]) for r in rows}


def identities(manager, only_devices=None):
    """{device: {"serial": set, "mac": set, "name": (sysname, sysobjectid) or None, ...}}"""
    conn = manager.db.conn
    if only_devices is not None:
        wanted = {str(n) for n in only_devices}
        devices = [d for d in manager.inv.all() if d["name"] in wanted]
        if not devices:
            return {}
        names = [d["name"] for d in devices]
        placeholders = ",".join("?" for _ in names)
        ident = {
            r["device"]: dict(r)
            for r in conn.execute(
                f"SELECT * FROM topology_device_identity WHERE device IN ({placeholders})", tuple(names)
            )
        }
        facts = {
            r["device"]: dict(r)
            for r in conn.execute(
                f"SELECT device, sysname, sysobjectid FROM device_facts WHERE device IN ({placeholders})",
                tuple(names),
            )
        }
        entity_serials = _bulk_entity_serials(conn, target_devices=names)
    else:
        devices = manager.inv.all()
        ident = {r["device"]: dict(r) for r in conn.execute("SELECT * FROM topology_device_identity")}
        facts = {r["device"]: dict(r) for r in conn.execute("SELECT device, sysname, sysobjectid FROM device_facts")}
        entity_serials = _bulk_entity_serials(conn)

    out = {}
    for dev in devices:
        name = dev["name"]
        serials, macs = set(entity_serials.get(name) or ()), set()
        row = ident.get(name) or {}
        if _serial(row.get("chassis_serial")):
            serials.add(_serial(row.get("chassis_serial")))
        if _mac(row.get("chassis_mac")):
            macs.add(_mac(row.get("chassis_mac")))
        fact = facts.get(name) or {}
        sysname = str(fact.get("sysname") or row.get("sys_name") or "").strip().lower()
        oid = str(fact.get("sysobjectid") or "").strip()
        out[name] = {
            "serial": serials,
            "mac": macs,
            "name": (sysname, oid) if sysname and oid else None,
            "enabled": bool(dev.get("enabled", 1)),
            "host": dev.get("host", ""),
            "device_type": str(dev.get("device_type") or ""),
        }
    return out


def already_merged_into(manager, name):
    """Return the active merge row dict if *name* is currently merged into another device."""
    row = manager.db.conn.execute(
        "SELECT * FROM device_merges WHERE duplicate=? AND undone_ts IS NULL ORDER BY id DESC LIMIT 1",
        (str(name),),
    ).fetchone()
    return dict(row) if row is not None else None


def candidates(manager):
    """Connected groups of devices sharing identity evidence, strongest first.

    Merged duplicates are excluded. Devices linked transitively (e.g. A-B by
    serial, B-C by MAC) appear together in a single group with all shared
    evidence instead of being split into overlapping cards.
    """
    ids = identities(manager)
    merged = {
        r["duplicate"]
        for r in manager.db.conn.execute("SELECT duplicate FROM device_merges WHERE undone_ts IS NULL")
    }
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

    # Union-find across all devices sharing at least one identity key.
    parent = {}

    def find(x):
        while parent.get(x, x) != x:
            parent[x] = parent.get(parent[x], parent[x])
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    shared_keys = []
    for (kind, value), members in keys.items():
        if len(members) < 2:
            continue
        ordered = sorted(members)
        for m in ordered[1:]:
            union(ordered[0], m)
        shared_keys.append((kind, value, ordered))

    comp_members = {}
    comp_evidence = {}
    for kind, value, ordered in shared_keys:
        root = find(ordered[0])
        comp_members.setdefault(root, set()).update(ordered)
        comp_evidence.setdefault(root, []).append({"kind": kind, "value": value})

    all_candidate_names = {n for ms in comp_members.values() for n in ms}
    alert_counts = _open_alert_counts(manager.db.conn, target_devices=all_candidate_names)

    out = []
    for root, members in comp_members.items():
        evidence = sorted(
            comp_evidence[root],
            key=lambda e: (e["kind"] != "serial", e["kind"] != "mac", e["value"]),
        )
        strong = any(e["kind"] in ("serial", "mac") for e in evidence)
        sorted_members = sorted(members)
        types = {n: ids[n]["device_type"] for n in sorted_members}
        non_empty_types = {t for t in types.values() if t}
        out.append({
            "devices": sorted_members,
            "strength": "strong" if strong else "weak",
            "evidence": evidence,
            "hosts": {n: ids[n]["host"] for n in sorted_members},
            "enabled": {n: ids[n]["enabled"] for n in sorted_members},
            "device_types": types,
            "type_mismatch": len(non_empty_types) > 1,
            "open_alerts": {n: alert_counts.get(n, 0) for n in sorted_members},
        })
    out.sort(key=lambda g: (g["strength"] != "strong", g["devices"]))
    return out


def shared_evidence(manager, keep, duplicate):
    ids = identities(manager, only_devices=(keep, duplicate))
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
    conn = manager.db.conn
    from .site_snmp_controller import write_transaction
    with write_transaction(conn):
        evidence = shared_evidence(manager, keep, duplicate)
        if evidence is None:
            raise ValueError("Both devices must exist.")
        if not evidence:
            raise ValueError(
                f"{keep} and {duplicate} report no shared serial number, chassis MAC or sysName/sysObjectID."
            )
        if conn.execute(
            "SELECT 1 FROM device_merges WHERE undone_ts IS NULL AND (duplicate=? OR duplicate=?)",
            (keep, duplicate),
        ).fetchone():
            raise ValueError("One of these devices is already merged into another; undo that merge first.")
        dup = manager.inv.get(duplicate)
        if dup is None:
            raise ValueError("Both devices must exist.")
        prior = 1 if dup.get("enabled", 1) else 0
        groups = [
            r["group_name"]
            for r in conn.execute("SELECT group_name FROM group_members WHERE device_name=?", (duplicate,))
        ]
        have = {
            r["group_name"]
            for r in conn.execute("SELECT group_name FROM group_members WHERE device_name=?", (keep,))
        }
        added = [g for g in groups if g not in have]
        for group in added:
            conn.execute("INSERT INTO group_members (group_name, device_name) VALUES (?,?)", (group, keep))
        conn.execute("UPDATE devices SET enabled=0, updated=? WHERE name=?", (now, duplicate))
        _update_merged_tag(conn, duplicate, add=f"merged-into:{keep}", now=now)
        cur = conn.execute(
            "INSERT INTO device_merges (keep, duplicate, evidence, reason, groups_added, prior_enabled, merged_by, merged_ts) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (keep, duplicate, json.dumps(evidence), reason, json.dumps(added), prior, str(actor)[:128], now),
        )
        merge_id = cur.lastrowid if getattr(cur, "lastrowid", None) else conn.execute(
            "SELECT MAX(id) AS id FROM device_merges"
        ).fetchone()["id"]
        manager.db.audit(
            actor,
            "device_merge",
            duplicate,
            json.dumps({"id": merge_id, "keep": keep, "evidence": evidence, "groups_added": added, "reason": reason}),
        )
    return merge_id


def undo(manager, actor, merge_id, *, now=None):
    now = time.time() if now is None else float(now)
    conn = manager.db.conn
    from .site_snmp_controller import write_transaction
    with write_transaction(conn):
        row = conn.execute(
            "SELECT * FROM device_merges WHERE id=? AND undone_ts IS NULL", (int(merge_id),)
        ).fetchone()
        if row is None:
            raise ValueError("That merge is not active.")
        dup_row = conn.execute("SELECT name FROM devices WHERE name=?", (row["duplicate"],)).fetchone()
        if dup_row is None:
            raise ValueError(f"Duplicate device '{row['duplicate']}' no longer exists.")
        try:
            groups_added = json.loads(row["groups_added"] or "[]")
        except json.JSONDecodeError:
            groups_added = []
        groups_removed = []
        groups_kept = []
        if groups_added:
            policy_table = (
                "SELECT 1 FROM information_schema.tables WHERE table_schema=current_schema() "
                "AND table_name='monitor_device_policies'"
                if getattr(conn, "dialect", "sqlite") == "postgres"
                else "SELECT 1 FROM sqlite_master WHERE type='table' AND name='monitor_device_policies'"
            )
            has_policy_table = bool(conn.execute(policy_table).fetchone())
            for group in groups_added:
                bound = (
                    conn.execute(
                        "SELECT 1 FROM monitor_device_policies WHERE device=? AND group_name=?",
                        (row["keep"], group),
                    ).fetchone()
                    if has_policy_table
                    else None
                )
                if bound:
                    groups_kept.append(group)
                else:
                    conn.execute(
                        "DELETE FROM group_members WHERE group_name=? AND device_name=?",
                        (group, row["keep"]),
                    )
                    groups_removed.append(group)
        conn.execute(
            "UPDATE devices SET enabled=?, updated=? WHERE name=?",
            (row["prior_enabled"], now, row["duplicate"]),
        )
        _update_merged_tag(conn, row["duplicate"], add="", remove_prefix="merged-into:", now=now)
        conn.execute(
            "UPDATE device_merges SET undone_ts=?, undone_by=? WHERE id=?",
            (now, str(actor)[:128], row["id"]),
        )
        manager.db.audit(
            actor,
            "device_merge_undo",
            row["duplicate"],
            json.dumps({
                "id": row["id"],
                "keep": row["keep"],
                "restored_enabled": bool(row["prior_enabled"]),
                "groups_removed": groups_removed,
                "groups_kept": groups_kept,
            }),
        )
    return row["duplicate"]


def history(manager, limit=100):
    out = []
    for r in manager.db.conn.execute(
        "SELECT * FROM device_merges ORDER BY merged_ts DESC, id DESC LIMIT ?", (int(limit),)
    ):
        item = dict(r)
        item["evidence"] = json.loads(item["evidence"])
        item["groups_added"] = json.loads(item["groups_added"])
        out.append(item)
    return out
