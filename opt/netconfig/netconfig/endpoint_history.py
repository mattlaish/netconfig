"""INV-03 endpoint first/last seen and moves, from the existing endpoint correlation.

A move is recorded only when a MAC that had one direct (non-trunk,
non-neighbour-facing) switch-port location is next located on a different
direct port. Sightings through trunks, uplinks or neighbour-facing ports
(the path a MAC is learned along) update "last seen" but never count as a
move, and ambiguous or unresolved observations do not change the location.

Snapshots are throttled (``endpoint_history_interval``, default 300 s) and
retention is bounded: sightings not seen for 30 days and moves older than
30 days are removed, and at most MAX_SIGHTINGS MACs are kept.
"""
import time

RETENTION = 30 * 86400
MAX_SIGHTINGS = 50000
DEFAULT_INTERVAL = 300


def _location(row):
    loc = row.get("observed_location") if row.get("status") == "CANDIDATE" else None
    if not loc or not loc.get("device"):
        return None
    port = loc.get("ifdescr") or (f'ifIndex {loc["ifindex"]}' if loc.get("ifindex") else f'bridge port {loc.get("bridge_port", "")}')
    return {"device": loc["device"], "port": str(port)[:120], "ifindex": str(loc.get("ifindex") or ""),
            "vlan": str(loc.get("vlan_id") or "")}


def record(manager, *, now=None, rows=None):
    """Take one snapshot; returns (sightings updated, moves recorded)."""
    now = time.time() if now is None else float(now)
    db = manager.db
    rows = manager.endpoint_inventory() if rows is None else rows
    seen = moves = 0
    for row in rows:
        mac = str(row.get("mac") or "").lower()
        fresh = [r for r in (row.get("candidates") or []) + (row.get("transit_observations") or [])
                 + (row.get("unknown_location_observations") or []) if r.get("fresh")]
        if not mac or not fresh:
            continue
        ip = (row.get("ipv4") or row.get("ipv6") or [""])[0]
        loc = _location(row)
        prev = db.conn.execute("SELECT * FROM endpoint_sightings WHERE mac=?", (mac,)).fetchone()
        if prev is None:
            where = tuple(loc[k] for k in ("device", "port", "ifindex", "vlan")) if loc else ("", "", "", "")
            db.conn.execute(
                "INSERT INTO endpoint_sightings (mac, first_seen, last_seen, last_ip, device, port, ifindex, vlan, located_ts) "
                "VALUES (?,?,?,?,?,?,?,?,?)", (mac, now, now, ip, *where, now if loc else None))
            seen += 1
            continue
        if prev["last_seen"] >= now:
            continue
        fields = {"last_seen": now, "last_ip": ip or prev["last_ip"]}
        if loc:
            same = (prev["device"], prev["ifindex"] or prev["port"]) == (loc["device"], loc["ifindex"] or loc["port"])
            if prev["device"] and not same:
                db.conn.execute(
                    "INSERT INTO endpoint_moves (mac, from_device, from_port, to_device, to_port, vlan, ts) "
                    "VALUES (?,?,?,?,?,?,?)",
                    (mac, prev["device"], prev["port"], loc["device"], loc["port"], loc["vlan"], now))
                moves += 1
            fields.update(device=loc["device"], port=loc["port"], ifindex=loc["ifindex"], vlan=loc["vlan"],
                          located_ts=now)
        db.conn.execute("UPDATE endpoint_sightings SET " + ", ".join(f"{k}=?" for k in fields) + " WHERE mac=?",
                        (*fields.values(), mac))
        seen += 1
    cutoff = now - RETENTION
    db.conn.execute("DELETE FROM endpoint_sightings WHERE last_seen<?", (cutoff,))
    db.conn.execute("DELETE FROM endpoint_moves WHERE ts<?", (cutoff,))
    total = db.conn.execute("SELECT COUNT(*) AS n FROM endpoint_sightings").fetchone()["n"]
    if total > MAX_SIGHTINGS:
        oldest = db.conn.execute("SELECT last_seen FROM endpoint_sightings ORDER BY last_seen LIMIT 1 OFFSET ?",
                                 (total - MAX_SIGHTINGS,)).fetchone()
        if oldest:
            db.conn.execute("DELETE FROM endpoint_sightings WHERE last_seen<?", (oldest["last_seen"],))
    db.conn.commit()
    return seen, moves


def maybe_record(manager, *, now=None):
    """Throttled snapshot after SNMP polls; shared across nodes via the saved last_seen."""
    now = time.time() if now is None else float(now)
    interval = max(60, int(manager.settings.get("endpoint_history_interval", DEFAULT_INTERVAL) or DEFAULT_INTERVAL))
    last = getattr(manager, "_endpoint_history_at", 0.0)
    if now - last < interval:
        return None
    saved = manager.db.conn.execute("SELECT MAX(last_seen) AS t FROM endpoint_sightings").fetchone()["t"]
    if saved is not None and now - float(saved) < interval:
        manager._endpoint_history_at = float(saved)
        return None
    manager._endpoint_history_at = now
    return record(manager, now=now)


def _chunks(macs, size=400):
    macs = sorted({str(m).lower() for m in macs if m})
    for i in range(0, len(macs), size):
        yield macs[i:i + size]


def sightings(db, macs):
    out = {}
    for part in _chunks(macs):
        marks = ",".join("?" * len(part))
        for row in db.conn.execute(f"SELECT * FROM endpoint_sightings WHERE mac IN ({marks})", part).fetchall():
            out[row["mac"]] = dict(row)
    return out


def move_counts(db, macs, since):
    out = {}
    for part in _chunks(macs):
        marks = ",".join("?" * len(part))
        for row in db.conn.execute(f"SELECT mac, COUNT(*) AS n FROM endpoint_moves WHERE ts>=? AND mac IN ({marks}) "
                                   "GROUP BY mac", [since, *part]).fetchall():
            out[row["mac"]] = row["n"]
    return out


def recent_moves(db, *, since, limit=100, mac=None):
    q = "SELECT * FROM endpoint_moves WHERE ts>=?"
    args = [since]
    if mac:
        q += " AND mac=?"
        args.append(str(mac).lower())
    q += " ORDER BY ts DESC, id DESC LIMIT ?"
    args.append(int(limit))
    return [dict(r) for r in db.conn.execute(q, args).fetchall()]
