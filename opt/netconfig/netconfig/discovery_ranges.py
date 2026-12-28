"""DSC-01: administrator-approved IPv4 discovery ranges with their own limits.

A range names one IPv4 prefix (at most 4096 addresses), addresses inside it
that must never be probed, and the limits a scan inside it must keep: hosts
per run, probe starts per second, probes in flight, and an expiry. Approval
needs a reason and is audited; revocation takes effect at the next probe of
a running scan. Active ranges never overlap, so exactly one set of limits
applies to an address. Exclusions of every active range apply to every scan,
ad hoc ones included. Ranges are never widened or created by a scan.
"""
import ipaddress
import json
import math
import time

MAX_PREFIX_ADDRESSES = 4096
MAX_HOSTS_PER_RUN = 256
MAX_RATE = 20
MAX_PARALLELISM = 8
MAX_DAYS = 365
MAX_EXCLUDES = 32
PROBE_SECONDS = 1.0     # one ICMP packet with a 500 ms timeout, plus process overhead


def _text(value, field, limit):
    value = str(value or "").strip()
    if not value or len(value) > limit or not value.isprintable():
        raise ValueError(f"{field} is required, printable and at most {limit} characters.")
    return value


def _int(value, field, low, high):
    try:
        number = int(str(value).strip())
    except (TypeError, ValueError):
        raise ValueError(f"{field} must be a whole number from {low} to {high}.") from None
    if not low <= number <= high:
        raise ValueError(f"{field} must be a whole number from {low} to {high}.")
    return number


def _unicast(net):
    first = net.network_address
    return not (first.is_multicast or first.is_loopback or first.is_link_local or first.is_reserved
                or first.is_unspecified or net.broadcast_address == ipaddress.IPv4Address("255.255.255.255"))


def run_seconds(hosts, rate, parallelism):
    """A scan's deadline. At the largest limits (256 hosts, 1/s, 1 in flight)
    this is 527 s."""
    return int(math.ceil(hosts / rate + math.ceil(hosts / parallelism) * PROBE_SECONDS + 15))


def approve(manager, actor, *, name, cidr, excludes, max_hosts, rate, parallelism, days, reason, now=None):
    now = time.time() if now is None else float(now)
    name = _text(name, "Name", 64)
    reason = _text(reason, "Reason", 300)
    try:
        net = ipaddress.IPv4Network(str(cidr).strip(), strict=True)
    except ValueError:
        raise ValueError("Enter one canonical IPv4 prefix such as 10.20.0.0/24.") from None
    if net.num_addresses > MAX_PREFIX_ADDRESSES or not _unicast(net):
        raise ValueError(f"A range is an ordinary unicast IPv4 prefix of at most {MAX_PREFIX_ADDRESSES} addresses (/20 or longer).")
    if len(excludes) > MAX_EXCLUDES:
        raise ValueError(f"At most {MAX_EXCLUDES} exclusions per range.")
    try:
        omitted = sorted({ipaddress.IPv4Network(str(x).strip(), strict=True) for x in excludes})
    except ValueError:
        raise ValueError("Exclusions must be IPv4 addresses or canonical prefixes.") from None
    for item in omitted:
        if not item.overlaps(net):
            raise ValueError(f"Exclusion {item} is outside {net}.")
    max_hosts = _int(max_hosts, "Hosts per run", 1, MAX_HOSTS_PER_RUN)
    rate = _int(rate, "Probe starts per second", 1, MAX_RATE)
    parallelism = _int(parallelism, "Probes in flight", 1, MAX_PARALLELISM)
    days = _int(days, "Valid for (days)", 1, MAX_DAYS)
    from .site_snmp_controller import write_transaction
    conn = manager.db.conn
    with write_transaction(conn):
        for other in active(manager, now=now):
            if ipaddress.IPv4Network(other["cidr"]).overlaps(net):
                raise ValueError(f"{net} overlaps the approved range {other['name']} ({other['cidr']}); revoke it first.")
        cur = conn.execute(
            "INSERT INTO discovery_ranges (name, cidr, excludes, max_hosts, rate, parallelism, expires_ts, reason, "
            "approved_by, approved_ts) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (name, str(net), json.dumps([str(x) for x in omitted]), max_hosts, rate, parallelism,
             now + days * 86400, reason, str(actor)[:128], now))
        range_id = cur.lastrowid if getattr(cur, "lastrowid", None) else conn.execute(
            "SELECT MAX(id) AS id FROM discovery_ranges").fetchone()["id"]
        manager.db.audit(actor, "discovery_range_approve", str(net), json.dumps(
            {"id": range_id, "name": name, "excludes": [str(x) for x in omitted], "max_hosts": max_hosts,
             "rate": rate, "parallelism": parallelism, "days": days, "reason": reason}))
    return range_id


def revoke(manager, actor, range_id, *, now=None):
    now = time.time() if now is None else float(now)
    from .site_snmp_controller import write_transaction
    conn = manager.db.conn
    with write_transaction(conn):
        row = conn.execute("SELECT * FROM discovery_ranges WHERE id=? AND revoked_ts IS NULL", (int(range_id),)).fetchone()
        if row is None:
            raise ValueError("That range is not active.")
        conn.execute("UPDATE discovery_ranges SET revoked_ts=?, revoked_by=? WHERE id=?", (now, str(actor)[:128], row["id"]))
        manager.db.audit(actor, "discovery_range_revoke", row["cidr"], json.dumps({"id": row["id"], "name": row["name"]}))
    return row["name"]


def _decode(row):
    item = dict(row)
    item["excludes"] = json.loads(item["excludes"])
    return item


def active(manager, *, now=None):
    now = time.time() if now is None else float(now)
    return [_decode(r) for r in manager.db.conn.execute(
        "SELECT * FROM discovery_ranges WHERE revoked_ts IS NULL AND expires_ts>? ORDER BY cidr", (now,))]


def listing(manager, limit=100):
    return [_decode(r) for r in manager.db.conn.execute(
        "SELECT * FROM discovery_ranges ORDER BY approved_ts DESC, id DESC LIMIT ?", (int(limit),))]


def still_active(manager, range_id, approved_ts, *, now=None):
    now = time.time() if now is None else float(now)
    row = manager.db.conn.execute(
        "SELECT 1 FROM discovery_ranges WHERE id=? AND approved_ts=? AND revoked_ts IS NULL AND expires_ts>?",
        (int(range_id), float(approved_ts), now)).fetchone()
    return row is not None
