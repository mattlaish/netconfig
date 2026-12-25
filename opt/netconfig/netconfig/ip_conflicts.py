"""INV-05 IP address conflicts from repeated ARP observations.

A router's ARP table holds one MAC per IP, so two hosts using the same
address show up as the MAC for that IP flipping back and forth between
polls. One change (A -> B) is a replaced NIC, a new DHCP lease or a moved
host, not a conflict. A conflict needs the address to keep returning to a
MAC it already had (A -> B -> A -> B: at least two returns) and each MAC to
be seen in at least two polls. Gateways sharing a first-hop-redundancy
virtual MAC (VRRP/HSRP/GLBP) are listed separately, never as conflicts.

Only same-device observations are compared: the same IP on two different
routers may be overlapping private space in separate VRFs.
"""
import re
import time

WINDOW = 24 * 3600
MIN_POLLS = 2
MAX_RESULTS = 500
KINDS = ("conflict", "suspected", "redundancy", "changed")
KIND_LABELS = {
    "conflict": "Conflict",
    "suspected": "Suspected",
    "redundancy": "First-hop redundancy",
    "changed": "Changed MAC",
}
_FHRP = (
    re.compile(r"^00:00:5e:00:0[12]:"),      # VRRP IPv4 / IPv6
    re.compile(r"^00:00:0c:07:ac:"),         # HSRPv1
    re.compile(r"^00:00:0c:9f:f[0-9a-f]:"),  # HSRPv2
    re.compile(r"^00:07:b4:00:"),            # GLBP
)


def normalize_mac(value):
    hexes = re.sub(r"[^0-9a-f]", "", str(value or "").lower())
    if len(hexes) != 12:
        return str(value or "").lower()
    return ":".join(hexes[i:i + 2] for i in range(0, 12, 2))


def is_fhrp(mac):
    mac = normalize_mac(mac)
    return any(p.match(mac) for p in _FHRP)


def _classify(sequence, polls):
    macs = list(dict.fromkeys(sequence))
    returns = sum(1 for i in range(1, len(sequence)) if sequence[i] in sequence[:i])
    if any(is_fhrp(m) for m in macs):
        return "redundancy", returns
    seen_enough = sum(1 for m in macs if polls.get(m, 0) >= MIN_POLLS)
    if returns >= 2 and seen_enough >= 2:
        return "conflict", returns
    if returns >= 1:
        return "suspected", returns
    return "changed", returns


def analyze(db, *, now=None, window=WINDOW, device=None, ip=None):
    """Classify every IP whose MAC changed in ``window`` (newest first)."""
    now = time.time() if now is None else now
    groups = {}
    for row in db.ip_mac_changes(now - window):
        if (device and row["device"] != device) or (ip and row["ip"] != ip):
            continue
        groups.setdefault((row["device"], row["ip"]), []).append(row)
    out = []
    for (dev, addr), changes in groups.items():
        sequence = [normalize_mac(changes[0]["old_mac"])] + [normalize_mac(c["new_mac"]) for c in changes]
        history = db.ip_mac_history(dev, addr)
        polls, seen = {}, {}
        for h in history:
            mac = normalize_mac(h["mac"])
            polls[mac] = polls.get(mac, 0) + int(h["polls"] or 0)
            first, last = seen.get(mac, (h["first_seen"], h["last_seen"]))
            seen[mac] = (min(first, h["first_seen"]), max(last, h["last_seen"]))
        kind, returns = _classify(sequence, polls)
        macs = [{"mac": m, "polls": polls.get(m, 0), "first_seen": seen.get(m, (None, None))[0],
                 "last_seen": seen.get(m, (None, None))[1], "fhrp": is_fhrp(m)}
                for m in dict.fromkeys(sequence)]
        out.append({
            "device": dev, "ip": addr, "kind": kind, "returns": returns, "changes": len(changes),
            "ifindexes": sorted({str(c["ifindex"]) for c in changes if c["ifindex"]}),
            "first_change": changes[0]["ts"], "last_change": changes[-1]["ts"], "macs": macs,
            "timeline": [{"ts": c["ts"], "old_mac": normalize_mac(c["old_mac"]),
                          "new_mac": normalize_mac(c["new_mac"])} for c in changes[-20:]],
        })
    out.sort(key=lambda r: (KINDS.index(r["kind"]), -r["last_change"]))
    return out[:MAX_RESULTS]


def for_address(db, ip, *, now=None):
    """Observation result for one address across devices (for the IPAM review)."""
    return analyze(db, now=now, ip=ip)


# -- alerts --------------------------------------------------------------------
EVENT_TYPE = "IP_CONFLICT"
QUIET_SECONDS = 4 * 3600   # no MAC change for this long ends a conflict (typical ARP timeout)


def _event(device, ip):
    return dict(source_type="snmp_poll", source="ip-conflicts", device=device, event_type=EVENT_TYPE,
                domain="NETWORK", entity_type="ip_address", entity_id=ip, resource=ip)


def record_alerts(manager, device, *, now):
    """Open one alert per newly conflicting IP on this device; resolve quiet ones.

    Runs inside the SNMP save transaction right after the ARP rows are saved.
    """
    from .db import operational_alert_correlation_key
    recorded = []
    results = analyze(manager.db, now=now, device=device)
    conflicting = {r["ip"]: r for r in results if r["kind"] == "conflict"}
    for ip, r in conflicting.items():
        if now - r["last_change"] > QUIET_SECONDS:
            continue
        base = _event(device, ip)
        if manager.db.active_operational_alert_for_correlation(operational_alert_correlation_key(base)):
            continue
        macs = ", ".join(m["mac"] for m in r["macs"][:4])
        recorded.append(manager.events.record(
            **base, severity="MAJOR", status="DOWN", dedup_seconds=0,
            message=f"IP conflict: {ip} alternates between MACs {macs} on {device} ({r['returns']} returns)",
            metadata={"macs": [m["mac"] for m in r["macs"][:8]], "changes": r["changes"],
                      "ifindexes": r["ifindexes"][:4]}))
    for alert in manager.db.list_operational_alerts(device=device, limit=500):
        if alert.get("event_type") != EVENT_TYPE or alert.get("state") not in ("OPEN", "ACKNOWLEDGED"):
            continue
        origin = manager.db.conn.execute("SELECT entity_id FROM operational_events WHERE id=?",
                                         (alert["event_id"],)).fetchone()
        ip = origin["entity_id"] if origin else ""
        if not ip:
            continue
        r = conflicting.get(ip)
        if r is not None and now - r["last_change"] <= QUIET_SECONDS:
            continue
        recorded.append(manager.events.record(
            **_event(device, ip), severity="INFO", status="RECOVERED", dedup_seconds=0,
            message=f"IP conflict on {ip} ended: no MAC change on {device} for {QUIET_SECONDS // 3600} hours",
            metadata={}))
    return recorded
