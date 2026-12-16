"""VLAN-aware endpoint/topology correlation.

This module never invents topology facts.  It correlates authoritative SNMP
observations already persisted by NetConfig and makes ambiguity explicit.
"""
from __future__ import annotations

import re
import math
import time

from . import topology as _topology
from .endpoint_ports import row_port_keys

_MAC = re.compile(r"^[0-9a-f]{2}(?::[0-9a-f]{2}){5}$")


def normalize_mac(value):
    raw = str(value or "").strip().lower().replace("-", ":")
    if "." in raw and ":" not in raw:
        hexed = raw.replace(".", "")
        if len(hexed) == 12 and all(c in "0123456789abcdef" for c in hexed):
            raw = ":".join(hexed[i:i + 2] for i in range(0, 12, 2))
    if not _MAC.fullmatch(raw):
        return ""
    octets = [int(x, 16) for x in raw.split(":")]
    if not any(octets) or all(x == 0xff for x in octets) or (octets[0] & 1):
        return ""
    return raw


def _fresh(ts, now, max_age):
    try:
        timestamp = float(ts or 0)
        return math.isfinite(timestamp) and timestamp > 0 and -60 <= now - timestamp <= max_age
    except (TypeError, ValueError):
        return False


def _port_keys(row):
    keys = set()
    for key in ("ifindex", "ifdescr", "bridge_port", "port"):
        value = str(row.get(key, "") or "").strip().lower()
        if value:
            keys.add(value)
    return keys


def _neighbor_port_keys(row):
    keys = set()
    for key in ("local_port", "local_port_num"):
        value = str(row.get(key, "") or "").strip().lower()
        if value:
            keys.add(value)
    return keys


def correlate(db, device=None, *, inventory=None, max_age=1800, now=None, port_filters=None, row_filter=None, neighbor_filter=None, unknown_adjacency_devices=()):
    """Return endpoint attachment records with explicit confidence/provenance.

    Fresh FDB observations on ports with LLDP/CDP neighbours are treated as
    transit observations.  A single fresh non-neighbour-facing observation is
    considered only a possible location, never proof of direct attachment. Multiple candidates remain
    AMBIGUOUS rather than being guessed.
    """
    now = time.time() if now is None else float(now)
    max_age = max(1, int(max_age))
    # Correlate globally first. ARP/IP-neighbour evidence often lives on an L3
    # gateway while FDB evidence lives on access/distribution switches. Filtering
    # either table by device before the MAC join breaks the IP -> MAC -> port chain.
    select = row_filter or (lambda rows, category: rows)
    ip_rows = select(db.get_ip_neighbors(), "ip_neighbors")
    fdb_rows = select(db.get_vlan_fdb(), "vlan_fdb")
    topo = neighbor_filter() if neighbor_filter else db.get_neighbors()

    unknown_adjacency_devices = set(unknown_adjacency_devices)
    neighbor_ports = {}
    downstream = {}
    for n in topo:
        dev = n.get("device", "")
        keys = _neighbor_port_keys(n)
        neighbor_ports.setdefault(dev, set()).update(keys)
        for key in keys:
            downstream.setdefault((dev, key), []).append({
                "neighbor": n.get("neighbor_device") or n.get("sys_name") or n.get("chassis_id") or "",
                "managed": bool(n.get("managed_neighbor")),
                "protocol": n.get("protocol", ""),
                "remote_port": n.get("port_id", ""),
            })

    # R51-HF1 FDB-derived managed-device path evidence can identify additional
    # transit-facing ports when LLDP/CDP is absent (for example firewalls that do
    # not expose LLDP-MIB). It is supplementary only and never becomes a direct
    # adjacency assertion.
    if inventory:
        try:
            inferred = _topology.infer_fdb_edges(
                fdb_rows, inventory, select(db.get_topology_device_identities(), "identity"),
                select(db.get_topology_interfaces(), "interfaces"))
        except Exception:
            inferred = []
        for edge in inferred:
            dev = str(edge.get("from") or "")
            port = str(edge.get("local_port") or "").strip().lower()
            if not dev or not port:
                continue
            neighbor_ports.setdefault(dev, set()).add(port)
            downstream.setdefault((dev, port), []).append({
                "neighbor": edge.get("to") or "", "managed": True,
                "protocol": "fdb-inferred", "remote_port": edge.get("remote_port") or "",
                "evidence_kind": "INFERRED",
            })

    by_mac_ip = {}
    for row in ip_rows:
        mac = normalize_mac(row.get("mac"))
        if not mac:
            continue
        item = dict(row)
        item["fresh"] = _fresh(row.get("ts"), now, max_age)
        by_mac_ip.setdefault(mac, []).append(item)

    by_mac_fdb = {}
    for row in fdb_rows:
        mac = normalize_mac(row.get("mac"))
        if not mac:
            continue
        item = dict(row)
        keys = _port_keys(item)
        nkeys = neighbor_ports.get(item.get("device", ""), set())
        match = sorted(keys & nkeys)
        item["fresh"] = _fresh(row.get("ts"), now, max_age)
        item["neighbor_facing"] = bool(match)
        item["adjacency_coverage_unknown"] = item.get("device") in unknown_adjacency_devices and not bool(match)
        filters = (port_filters or {}).get(item.get("device"), {})
        matching_keys = row_port_keys(item) & set(filters)
        # An exception identified by either name or index wins over trunk rules.
        allowed = any(filters[key] == "" for key in matching_keys)
        filtered_keys = [] if allowed else sorted(key for key in matching_keys if filters[key])
        item["trunk_filtered"] = bool(filtered_keys)
        item["filter_reason"] = "; ".join(sorted({filters[key] for key in filtered_keys}))
        item["downstream"] = []
        for key in match:
            item["downstream"].extend(downstream.get((item.get("device", ""), key), []))
        by_mac_fdb.setdefault(mac, []).append(item)

    out = []
    for mac in sorted(set(by_mac_ip) | set(by_mac_fdb)):
        ips = sorted(by_mac_ip.get(mac, []), key=lambda r: (r.get("ip", ""), r.get("device", "")))
        fdb = by_mac_fdb.get(mac, [])
        fresh = [r for r in fdb if r.get("fresh")]
        unknown_location = [r for r in fresh if r.get("adjacency_coverage_unknown") and not r.get("trunk_filtered")]
        direct = [r for r in fresh if not r.get("neighbor_facing") and not r.get("trunk_filtered") and not r.get("adjacency_coverage_unknown")]
        fresh_ip = [r for r in ips if r.get("fresh")]
        status = "UNRESOLVED"
        confidence = "NONE"
        observation = None
        if unknown_location and len(direct) <= 1:
            # Absence of an LLDP/CDP row under positive-only coverage is not
            # evidence that this port is non-transit or that a sibling is unique.
            status, confidence = "UNRESOLVED", "NONE"
        elif len(direct) == 1:
            observation = direct[0]
            # One observed non-neighbour-facing port is NOT proof of direct
            # attachment: an unmanaged bridge may exist beyond it.
            status, confidence = "CANDIDATE", "LOW"
        elif len(direct) > 1:
            status, confidence = "AMBIGUOUS", "LOW"
        elif fresh:
            status, confidence = "TRANSIT_ONLY", "LOW"
        elif fdb:
            status, confidence = "STALE", "NONE"

        ipv4 = sorted({r.get("ip", "") for r in ips if r.get("address_family") == "ipv4" and r.get("ip")})
        ipv6 = sorted({r.get("ip", "") for r in ips if r.get("address_family") == "ipv6" and r.get("ip")})
        transit = [r for r in fresh if r.get("neighbor_facing") or r.get("trunk_filtered")]
        record = {
            "mac": mac,
            "ipv4": ipv4,
            "ipv6": ipv6,
            "status": status,
            "confidence": confidence,
            "attachment": None,
            "observed_location": None,
            "direct_connection_proven": False,
            "location_note": "FDB observations do not prove a direct physical connection.",
            "candidates": direct,
            "unknown_location_observations": unknown_location,
            "transit_observations": transit,
            "neighbor_observations": ips,
            "max_age_seconds": max_age,
            "ip_mapping_fresh": bool(fresh_ip) if ips else None,
            "evidence_chain": {
                "ip_neighbors": [{
                    "device": r.get("device", ""), "ip": r.get("ip", ""),
                    "ifdescr": r.get("ifdescr", ""), "ifindex": r.get("ifindex", ""),
                    "source": r.get("source", ""), "fresh": bool(r.get("fresh")),
                } for r in ips],
                "fdb_candidates": [{
                    "device": r.get("device", ""), "ifdescr": r.get("ifdescr", ""),
                    "ifindex": r.get("ifindex", ""), "bridge_port": r.get("bridge_port", ""),
                    "vlan_id": r.get("vlan_id", ""), "source": r.get("source", ""),
                    "fresh": bool(r.get("fresh")),
                    "transit": bool(r.get("neighbor_facing") or r.get("trunk_filtered")),
                    "adjacency_coverage_unknown": bool(r.get("adjacency_coverage_unknown") and not r.get("trunk_filtered")),
                    "trunk_filtered": bool(r.get("trunk_filtered")),
                    "filter_reason": r.get("filter_reason") or "",
                } for r in fdb],
            },
        }
        if observation:
            record["observed_location"] = {
                "device": observation.get("device", ""),
                "vlan_id": str(observation.get("vlan_id", "") or ""),
                "fdb_id": str(observation.get("fdb_id", "") or ""),
                "ifindex": str(observation.get("ifindex", "") or ""),
                "ifdescr": observation.get("ifdescr", ""),
                "bridge_port": str(observation.get("bridge_port", "") or ""),
                "source": observation.get("source", ""),
                "ts": observation.get("ts"),
            }
        if device:
            observed_devices = {str(r.get("device") or "") for r in ips + fdb}
            if str(device) not in observed_devices:
                continue
        out.append(record)
    return out


def endpoint_matches(row, needle):
    needle = str(needle or "").strip().lower()
    if not needle:
        return True
    values = [row.get("mac", ""), row.get("status", ""), row.get("confidence", "")]
    values.extend(row.get("ipv4") or [])
    values.extend(row.get("ipv6") or [])
    attachment = row.get("attachment") or {}
    values.extend([attachment.get("device", ""), attachment.get("ifdescr", ""),
                   attachment.get("ifindex", ""), attachment.get("bridge_port", ""),
                   attachment.get("vlan_id", "")])
    for item in (row.get("candidates") or []) + (row.get("transit_observations") or []) + (row.get("unknown_location_observations") or []):
        values.extend([item.get("device", ""), item.get("ifdescr", ""),
                       item.get("ifindex", ""), item.get("bridge_port", "")])
    return any(needle in str(value or "").lower() for value in values)


def summary(rows):
    stats = {"total": len(rows), "attached": 0, "candidate": 0, "ambiguous": 0, "transit_only": 0,
             "stale": 0, "unresolved": 0, "with_ipv4": 0, "with_ipv6": 0}
    for r in rows:
        key = str(r.get("status", "unresolved")).lower()
        if key in stats:
            stats[key] += 1
        if r.get("ipv4"):
            stats["with_ipv4"] += 1
        if r.get("ipv6"):
            stats["with_ipv6"] += 1
    return stats
