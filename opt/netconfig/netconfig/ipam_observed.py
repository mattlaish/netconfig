"""INV-04 observed IP use for a local IPAM subnet, from polled ARP history (INV-05).

An address is "seen" when a polled router's ARP table listed it in the last
7 days (the ARP history retention). Utilization is seen / usable host
addresses. Free candidates are addresses not seen and without a current
local reservation or recorded use; they are candidates, not proof: a host
that never talks to a polled router, another VRF, or a gap in polling
leaves no ARP entry.
"""
import ipaddress
import time

WINDOW = 7 * 86400
MAX_FREE = 20
MAX_SCAN = 65536


def _usable(net):
    if net.version == 4 and net.prefixlen <= 30:
        return net.num_addresses - 2
    return net.num_addresses


def observed(db, cidr, *, subnet_id=None, now=None, window=WINDOW):
    now = time.time() if now is None else now
    net = ipaddress.ip_network(cidr, strict=False)
    seen = {}
    for row in db.conn.execute(
            "SELECT ip, mac, device, MAX(last_seen) AS last_seen FROM ip_mac_history WHERE last_seen>=? "
            "GROUP BY ip, mac, device", (now - window,)).fetchall():
        try:
            address = ipaddress.ip_address(row["ip"])
        except ValueError:
            continue
        if address.version != net.version or address not in net:
            continue
        entry = seen.setdefault(str(address), {"last_seen": 0.0, "macs": set(), "devices": set()})
        entry["last_seen"] = max(entry["last_seen"], float(row["last_seen"]))
        entry["macs"].add(row["mac"])
        entry["devices"].add(row["device"])
    for entry in seen.values():
        entry["macs"], entry["devices"] = sorted(entry["macs"]), sorted(entry["devices"])
    reserved = set()
    if subnet_id:
        reserved = {r["address"] for r in db.conn.execute(
            "SELECT address FROM ipam_local_records WHERE subnet_id=? AND cancelled IS NULL AND expires>?",
            (subnet_id, now)).fetchall()}
    usable = _usable(net)
    free, truncated = [], False
    if net.version == 4 and net.num_addresses <= MAX_SCAN:
        for host in (net.hosts() if net.prefixlen <= 30 else net):
            text = str(host)
            if text in seen or text in reserved:
                continue
            if len(free) >= MAX_FREE:
                truncated = True
                break
            free.append(text)
    return {"cidr": str(net), "usable": usable, "seen_count": len(seen),
            "utilization": 100.0 * len(seen) / usable if usable else None,
            "addresses": dict(sorted(seen.items(), key=lambda kv: ipaddress.ip_address(kv[0]))),
            "free": free, "free_truncated": truncated, "free_listed": net.version == 4 and net.num_addresses <= MAX_SCAN,
            "window_days": window // 86400}


def use_text(info, address):
    if info is None:
        return "Unknown"
    entry = info["addresses"].get(address)
    if not entry:
        return f"Not seen in ARP for {info['window_days']} days"
    when = time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(entry["last_seen"]))
    return f"Seen {when} ({', '.join(entry['macs'][:2])} via {', '.join(entry['devices'][:2])})"
