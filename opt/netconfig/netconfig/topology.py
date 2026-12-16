"""LLDP/CDP neighbour normalization and fleet-topology analysis."""
import re

LLDP_REM_BASE = "1.0.8802.1.1.2.1.4.1.1"
CDP_CACHE_BASE = "1.3.6.1.4.1.9.9.23.1.2.1.1"
LLDP_LOC_PORT_DESC = "1.0.8802.1.1.2.1.3.7.1.4"
LLDP_COLUMNS = {
    "chassis_id_subtype": LLDP_REM_BASE + ".4",
    "chassis_id": LLDP_REM_BASE + ".5",
    "port_id_subtype": LLDP_REM_BASE + ".6",
    "port_id": LLDP_REM_BASE + ".7",
    "port_desc": LLDP_REM_BASE + ".8",
    "sys_name": LLDP_REM_BASE + ".9",
    "sys_desc": LLDP_REM_BASE + ".10",
    "sys_cap_supported": LLDP_REM_BASE + ".11",
    "sys_cap_enabled": LLDP_REM_BASE + ".12",
}

LLDP_LOCAL_IDENTITY = {
    "chassis_id_subtype": ".1.0.8802.1.1.2.1.3.1.0",
    "chassis_id": ".1.0.8802.1.1.2.1.3.2.0",
    "sys_name": ".1.0.8802.1.1.2.1.3.3.0",
    "sys_cap_supported": ".1.0.8802.1.1.2.1.3.5.0",
    "sys_cap_enabled": ".1.0.8802.1.1.2.1.3.6.0",
}
ENTITY_COLUMNS = {
    "descr": ".1.3.6.1.2.1.47.1.1.1.1.2",
    "class": ".1.3.6.1.2.1.47.1.1.1.1.5",
    "name": ".1.3.6.1.2.1.47.1.1.1.1.7",
    "serial": ".1.3.6.1.2.1.47.1.1.1.1.11",
    "model": ".1.3.6.1.2.1.47.1.1.1.1.13",
}


def _rows(pairs, base):
    out = {}
    pfx = base + "."
    for oid, value in pairs:
        oid = oid.lstrip(".")
        if oid.startswith(pfx):
            out[oid[len(pfx):]] = str(value)
    return out



def _text(value):
    if isinstance(value, bytes):
        try:
            return value.decode("utf-8", "replace").strip()
        except Exception:
            return ""
    return str(value or "").strip()


def _mac(value):
    if isinstance(value, bytes) and len(value) == 6:
        return ":".join(f"{x:02x}" for x in value)
    text = _text(value).lower().strip()
    if text.startswith("0x"):
        text = text[2:]
    compact = re.sub(r"[.:-]", "", text)
    if re.fullmatch(r"[0-9a-f]{12}", compact):
        return ":".join(compact[i:i+2] for i in range(0, 12, 2))
    return ""


def normalize_identity_token(value):
    text = _text(value).strip().lower().rstrip(".")
    mac = _mac(value)
    return mac or text


def _subtype(value, kind="chassis"):
    try:
        n = int(value)
    except (TypeError, ValueError):
        return _text(value)
    if kind == "chassis":
        return {1:"chassisComponent",2:"interfaceAlias",3:"portComponent",4:"macAddress",5:"networkAddress",6:"interfaceName",7:"local"}.get(n, str(n))
    return {1:"interfaceAlias",2:"portComponent",3:"macAddress",4:"networkAddress",5:"interfaceName",6:"agentCircuitId",7:"local"}.get(n, str(n))


def _caps(value):
    if isinstance(value, bytes):
        return value.hex()
    return _text(value)

def parse_device_identity(local_pairs=(), entity_rows=None, facts=None):
    """Normalize local LLDP + ENTITY-MIB identity without guessing.

    ENTITY-MIB chassis rows (entPhysicalClass=3) are preferred.  If no chassis
    class exists, serial/model/name are left empty rather than borrowing an
    arbitrary component identity.
    """
    facts = facts or {}
    by_oid = {"." + str(oid).lstrip("."): value for oid, value in (local_pairs or [])}
    ident = {
        "sys_name": _text(by_oid.get(LLDP_LOCAL_IDENTITY["sys_name"])) or _text(facts.get("sysname")),
        "chassis_id_subtype": _subtype(by_oid.get(LLDP_LOCAL_IDENTITY["chassis_id_subtype"]), "chassis"),
        "chassis_id": _text(by_oid.get(LLDP_LOCAL_IDENTITY["chassis_id"])),
        "chassis_mac": "",
        "chassis_serial": "",
        "chassis_name": "",
        "chassis_model": "",
        "sys_cap_supported": _caps(by_oid.get(LLDP_LOCAL_IDENTITY["sys_cap_supported"])),
        "sys_cap_enabled": _caps(by_oid.get(LLDP_LOCAL_IDENTITY["sys_cap_enabled"])),
        "source": "LLDP-MIB/ENTITY-MIB",
    }
    if ident["chassis_id_subtype"] == "macAddress":
        ident["chassis_mac"] = _mac(by_oid.get(LLDP_LOCAL_IDENTITY["chassis_id"]))
        if ident["chassis_mac"]:
            ident["chassis_id"] = ident["chassis_mac"]
    for _idx, row in sorted((entity_rows or {}).items(), key=lambda item: str(item[0])):
        klass = row.get(ENTITY_COLUMNS["class"])
        try:
            is_chassis = int(klass) == 3
        except (TypeError, ValueError):
            is_chassis = False
        if not is_chassis:
            continue
        ident["chassis_serial"] = _text(row.get(ENTITY_COLUMNS["serial"]))
        ident["chassis_name"] = _text(row.get(ENTITY_COLUMNS["name"])) or _text(row.get(ENTITY_COLUMNS["descr"]))
        ident["chassis_model"] = _text(row.get(ENTITY_COLUMNS["model"]))
        break
    return ident


def parse_lldp_walk(remote_pairs, local_port_pairs=()):
    """Normalize canned/live LLDP-MIB walks into neighbour records.

    Remote row index is timeMark.localPortNum.remIndex. The parser is pure and
    therefore easy to test with captured walks.
    """
    cols = {name: _rows(remote_pairs, base) for name, base in LLDP_COLUMNS.items()}
    local = _rows(local_port_pairs, LLDP_LOC_PORT_DESC)
    indexes = sorted({idx for values in cols.values() for idx in values})
    out = []
    for idx in indexes:
        parts = idx.split(".")
        local_port = parts[-2] if len(parts) >= 3 else ""
        row = {name: values.get(idx, "") for name, values in cols.items()}
        row["chassis_id_subtype"] = _subtype(row.get("chassis_id_subtype"), "chassis")
        row["port_id_subtype"] = _subtype(row.get("port_id_subtype"), "port")
        if row.get("chassis_id_subtype") == "macAddress":
            row["chassis_id"] = _mac(row.get("chassis_id")) or _text(row.get("chassis_id"))
        else:
            row["chassis_id"] = _text(row.get("chassis_id"))
        row["port_id"] = _text(row.get("port_id"))
        row["sys_name"] = _text(row.get("sys_name"))
        row["sys_desc"] = _text(row.get("sys_desc"))
        row["sys_cap_supported"] = _caps(row.get("sys_cap_supported"))
        row["sys_cap_enabled"] = _caps(row.get("sys_cap_enabled"))
        row.update({"protocol": "lldp", "local_port_num": local_port,
                    "local_port": local.get(local_port, local_port), "raw_index": idx})
        if row["sys_name"] or row["chassis_id"] or row["port_id"]:
            out.append(row)
    return out


def parse_cdp_walk(pairs):
    """CISCO-CDP-MIB cache (ifIndex, deviceIndex); no CLI or guessed IP."""
    cols={key:_rows(pairs,CDP_CACHE_BASE+"."+str(col)) for key,col in (("sys_name",6),("port_id",7),("sys_desc",8))}
    out=[]
    for index,name in sorted(cols["sys_name"].items()):
        parts=index.split(".")
        if len(parts)!=2 or any(not part.isdigit() or not 1<=int(part)<2**31 for part in parts) or not name.strip():
            continue
        out.append(dict(protocol="cdp",sys_name=name,local_port_num=parts[0],local_port=parts[0],
                        port_id=cols["port_id"].get(index,""),sys_desc=cols["sys_desc"].get(index,""),raw_index=index))
    return out


def neighbor_evidence(category, evidence):
    """Parse observed links without resolving them against today's inventory.

    Refuse a partially parseable table rather than silently dropping rows and
    replacing previously known links. Unknown columns are not link identities.
    """
    if category == "lldp":
        pairs = evidence["remote"]
        base = LLDP_REM_BASE
        width = 3
        entries = parse_lldp_walk(pairs, evidence["local"])
    elif category == "cdp":
        pairs = evidence
        base = CDP_CACHE_BASE
        width = 2
        entries = parse_cdp_walk(pairs)
    else:
        raise ValueError("Unsupported neighbor protocol")
    indexes = set()
    for oid, _ in pairs:
        if not oid.startswith(base+"."):
            return None
        suffix = oid[len(base)+1:].split(".")
        if len(suffix) != width+1 or not all(part.isdigit() for part in suffix):
            return None
        indexes.add(".".join(suffix[1:]))
    if (not entries or {r["raw_index"] for r in entries} != indexes
            or any(not r.get("local_port_num") or not 0 < int(r["local_port_num"]) < 2**31
                   or not (r.get("sys_name") or r.get("chassis_id")) for r in entries)):
        return None
    return entries


def parse_cdp_detail(text):
    """Best-effort parser for common `show cdp neighbors detail` output."""
    records = []
    chunks = re.split(r"\n-{3,}\n|\nDevice ID:\s*", "\n" + (text or ""))
    for chunk in chunks:
        chunk = chunk.strip()
        if not chunk:
            continue
        lines = chunk.splitlines()
        sys_name = lines[0].strip() if not lines[0].lower().startswith("device id:") else lines[0].split(":",1)[1].strip()
        port = re.search(r"Interface:\s*([^,\n]+).*?Port ID \(outgoing port\):\s*([^\n]+)", chunk, re.I|re.S)
        platform = re.search(r"Platform:\s*([^,\n]+)", chunk, re.I)
        ip = re.search(r"IP address:\s*([^\s]+)", chunk, re.I)
        records.append({"protocol": "cdp", "sys_name": sys_name,
                        "chassis_id": ip.group(1) if ip else "",
                        "local_port": port.group(1).strip() if port else "",
                        "local_port_num": "", "port_id": port.group(2).strip() if port else "",
                        "port_desc": "", "sys_desc": platform.group(1).strip() if platform else "",
                        "raw_index": ""})
    return [r for r in records if r["sys_name"]]



def _identity_tokens(device, identity=None):
    identity = identity or {}
    tokens = []
    for kind, value in (
        ("inventory_name", device.get("name")),
        ("inventory_host", device.get("host")),
        ("sys_name", identity.get("sys_name") or device.get("sysname")),
        ("chassis_id", identity.get("chassis_id")),
        ("chassis_mac", identity.get("chassis_mac")),
        ("chassis_serial", identity.get("chassis_serial")),
    ):
        token = normalize_identity_token(value)
        if token:
            tokens.append((kind, token))
    return tokens


def analyze(neighbors, inventory, identities=None):
    """Resolve observed neighbours to managed devices without identity guessing.

    A token is usable only when it uniquely names one inventory device.  When
    different usable tokens on the same observation point at different managed
    devices, the edge is AMBIGUOUS and is not considered traversable.
    """
    identities = identities or []
    id_by_device = {x.get("device", ""): x for x in identities}
    token_map = {}
    for dev in inventory:
        for kind, token in _identity_tokens(dev, id_by_device.get(dev.get("name", ""))):
            token_map.setdefault(token, []).append((dev, kind))

    edges = []
    for n in neighbors:
        observed = []
        for kind, value in (("sys_name", n.get("sys_name")), ("chassis_id", n.get("chassis_id"))):
            token = normalize_identity_token(value)
            if token:
                observed.append((kind, token))
        matches = []
        evidence = []
        for observed_kind, token in observed:
            candidates = token_map.get(token, [])
            unique_devices = {c[0].get("name", "") for c in candidates if c[0].get("name")}
            if len(unique_devices) == 1:
                name = next(iter(unique_devices))
                matches.append(name)
                evidence.append(f"{observed_kind}:{token}")
            elif len(unique_devices) > 1:
                evidence.append(f"conflict:{observed_kind}:{token}")
        unique_matches = sorted(set(matches))
        x = dict(n)
        if len(unique_matches) == 1:
            x["managed_neighbor"] = True
            x["neighbor_device"] = unique_matches[0]
            x["unmanaged"] = False
            x["resolution_state"] = "RESOLVED"
        elif len(unique_matches) > 1 or any(e.startswith("conflict:") for e in evidence):
            x["managed_neighbor"] = False
            x["neighbor_device"] = ""
            x["unmanaged"] = False
            x["resolution_state"] = "AMBIGUOUS"
        else:
            x["managed_neighbor"] = False
            x["neighbor_device"] = ""
            x["unmanaged"] = True
            x["resolution_state"] = "UNMANAGED"
        x["resolution_evidence"] = ",".join(evidence)[:512]
        edges.append(x)
    return edges


def infer_fdb_edges(fdb_rows, inventory, identities=None, interfaces=None):
    """Build bounded managed-device path evidence from persisted FDB data.

    An FDB observation proves only that a managed device MAC is reachable via a
    source port; it does *not* prove direct physical adjacency.  Therefore these
    rows are explicitly marked ``INFERRED`` and are never consumed by
    ``downstream_impact()`` as observed LLDP/CDP edges.
    """
    identities = identities or []
    interfaces = interfaces or []
    managed = {str(d.get("name", "")) for d in inventory if d.get("name")}
    mac_targets = {}

    def add_target(mac_value, device, port="", source=""):
        mac = _mac(mac_value)
        device = str(device or "")
        if not mac or not device or device not in managed:
            return
        mac_targets.setdefault(mac, []).append({
            "device": device,
            "port": str(port or ""),
            "identity_source": source,
        })

    for row in interfaces:
        port = row.get("ifname") or row.get("ifdescr") or (
            "if" + str(row.get("ifindex", "")) if row.get("ifindex") else "")
        add_target(row.get("phys_address"), row.get("device"), port, "ifPhysAddress")
    for row in identities:
        add_target(row.get("chassis_mac"), row.get("device"), "", "chassis_mac")
        if row.get("chassis_id_subtype") == "macAddress":
            add_target(row.get("chassis_id"), row.get("device"), "", "chassis_id")

    grouped = {}
    for row in fdb_rows or []:
        # Bridge port zero is a valid observed value, not a forwarding port.
        if str(row.get("bridge_port", "")) == "0":
            continue
        src = str(row.get("device", "") or "")
        mac = _mac(row.get("mac"))
        if not src or src not in managed or not mac:
            continue
        candidates = [x for x in mac_targets.get(mac, []) if x["device"] != src]
        target_devices = sorted({x["device"] for x in candidates})
        if len(target_devices) != 1:
            continue
        dst = target_devices[0]
        remote_ports = sorted({x.get("port", "") for x in candidates
                               if x["device"] == dst and x.get("port")})
        local_port = str(row.get("ifdescr") or row.get("ifindex") or row.get("bridge_port") or "")
        remote_port = remote_ports[0] if len(remote_ports) == 1 else ""
        # Keep FDB evidence as reachability, not one diagram edge per learned
        # port/MAC.  A switch can learn the same managed chassis through many
        # trunks; rendering each observation creates a false near-full-mesh.
        key = (src, dst)
        edge = grouped.setdefault(key, {
            "from": src,
            "to": dst,
            "local_port": "",
            "remote_port": "",
            "protocol": "fdb",
            "evidence_kind": "INFERRED",
            "direct_adjacency": False,
            "confidence": "LOW",
            "resolution_state": "INFERRED",
            "matched_macs": set(),
            "vlans": set(),
            "sources": set(),
            "local_ports": set(),
            "remote_ports": set(),
        })
        edge["matched_macs"].add(mac)
        if local_port:
            edge["local_ports"].add(local_port)
        if remote_port:
            edge["remote_ports"].add(remote_port)
        if row.get("vlan_id") not in (None, ""):
            edge["vlans"].add(str(row.get("vlan_id")))
        if row.get("source"):
            edge["sources"].add(str(row.get("source")))

    out = []
    for key in sorted(grouped):
        edge = grouped[key]
        macs = sorted(edge.pop("matched_macs"))
        vlans = sorted(edge.pop("vlans"))
        sources = sorted(edge.pop("sources"))
        local_ports = sorted(edge.pop("local_ports"))
        remote_ports = sorted(edge.pop("remote_ports"))
        edge["local_port"] = ", ".join(local_ports[:4])
        edge["remote_port"] = ", ".join(remote_ports[:4])
        edge["local_ports"] = local_ports
        edge["remote_ports"] = remote_ports
        edge["evidence_count"] = len(macs)
        edge["evidence"] = "FDB MAC " + ",".join(macs[:4])
        if len(macs) > 4:
            edge["evidence"] += f" (+{len(macs)-4})"
        if vlans:
            edge["evidence"] += " VLAN " + ",".join(vlans[:4])
        edge["source_detail"] = ",".join(sources)
        out.append(edge)
    return out


def build_graph(neighbors, inventory, identities=None, interfaces=None, fdb_rows=None):
    """Return managed topology nodes plus observed and inferred evidence edges.

    Every managed inventory device becomes a node even when it exposes no
    LLDP/CDP MIB.  FDB-derived edges are supplementary path evidence only.
    """
    identities = identities or []
    interfaces = interfaces or []
    id_by = {r.get("device", ""): r for r in identities}
    nodes = []
    for dev in sorted(inventory, key=lambda d: str(d.get("name", ""))):
        name = str(dev.get("name", "") or "")
        if not name:
            continue
        ident = id_by.get(name, {})
        nodes.append({
            "device": name,
            "host": str(dev.get("host", "") or ""),
            "sys_name": str(ident.get("sys_name") or dev.get("sysname") or ""),
            "chassis_mac": str(ident.get("chassis_mac") or ""),
            "state": "UNKNOWN",
        })

    observed_by_pair = {}
    observed_pairs = set()
    for row in neighbors or []:
        if not row.get("managed_neighbor") or not row.get("neighbor_device"):
            continue
        src = str(row.get("device", "") or "")
        dst = str(row.get("neighbor_device", "") or "")
        if not src or not dst:
            continue
        left, right = sorted((src, dst))
        pair = (left, right)
        observed_pairs.add(pair)
        local_port = str(row.get("local_port", "") or "")
        remote_port = str(row.get("port_id", "") or "")
        if src != left:
            local_port, remote_port = remote_port, local_port
        edge = observed_by_pair.setdefault(pair, {
            "from": left,
            "to": right,
            "local_port": "",
            "remote_port": "",
            "protocol": "",
            "evidence_kind": "OBSERVED",
            "direct_adjacency": True,
            "confidence": "HIGH",
            "resolution_state": "RESOLVED",
            "links": set(),
            "protocols": set(),
            "evidence_items": set(),
        })
        edge["links"].add((local_port, remote_port))
        edge["protocols"].add(str(row.get("protocol", "") or "lldp").lower())
        evidence = str(row.get("resolution_evidence", "") or "LLDP/CDP neighbour")
        if evidence:
            edge["evidence_items"].add(evidence)

    observed = []
    for pair in sorted(observed_by_pair):
        edge = observed_by_pair[pair]
        links = sorted(edge.pop("links"))
        protocols = sorted(edge.pop("protocols"))
        evidence_items = sorted(edge.pop("evidence_items"))
        left_ports = sorted({item[0] for item in links if item[0]})
        right_ports = sorted({item[1] for item in links if item[1]})
        edge["local_port"] = ", ".join(left_ports[:4])
        edge["remote_port"] = ", ".join(right_ports[:4])
        edge["protocol"] = "/".join(protocols) or "lldp"
        edge["link_count"] = max(1, len(links))
        edge["links"] = [
            {"from_port": left_port, "to_port": right_port}
            for left_port, right_port in links
        ]
        edge["evidence"] = "; ".join(evidence_items[:4]) or "LLDP/CDP neighbour"
        observed.append(edge)

    inferred = [e for e in infer_fdb_edges(fdb_rows or [], inventory, identities, interfaces)
                if tuple(sorted((e["from"], e["to"]))) not in observed_pairs]
    edges = observed + inferred
    kind_by_device = {n["device"]: set() for n in nodes}
    for edge in edges:
        for name in (edge.get("from"), edge.get("to")):
            if name in kind_by_device:
                kind_by_device[name].add(edge.get("evidence_kind"))
    for node in nodes:
        kinds = kind_by_device.get(node["device"], set())
        node["state"] = "OBSERVED" if "OBSERVED" in kinds else (
            "INFERRED" if "INFERRED" in kinds else "UNKNOWN")
    return {
        "nodes": nodes,
        # ``edges`` remains the compatibility union for API consumers.  New
        # renderers use the explicit sets so reachability can never be mistaken
        # for physical adjacency.
        "edges": edges,
        "physical_edges": observed,
        "reachability_edges": inferred,
        "summary": {
            "managed_nodes": len(nodes),
            "observed_edges": len(observed),
            "inferred_edges": len(inferred),
            "unknown_nodes": sum(1 for n in nodes if n["state"] == "UNKNOWN"),
        },
    }


def identity_view(inventory, identities, interfaces, *, include_source=False):
    id_by = {r.get("device", ""): r for r in identities}
    if_by = {}
    for row in interfaces:
        if_by.setdefault(row.get("device", ""), []).append(dict(row))
    out = []
    for dev in sorted(inventory, key=lambda d: d.get("name", "")):
        name = dev.get("name", "")
        ident = dict(id_by.get(name, {}))
        out.append({
            "device": name,
            "host": dev.get("host", ""),
            "sys_name": ident.get("sys_name", ""),
            "chassis_id": ident.get("chassis_id", ""),
            "chassis_id_subtype": ident.get("chassis_id_subtype", ""),
            "chassis_mac": ident.get("chassis_mac", ""),
            "chassis_serial": ident.get("chassis_serial", ""),
            "chassis_name": ident.get("chassis_name", ""),
            "chassis_model": ident.get("chassis_model", ""),
            "sys_cap_supported": ident.get("sys_cap_supported", ""),
            "sys_cap_enabled": ident.get("sys_cap_enabled", ""),
            "interfaces": sorted(if_by.get(name, []), key=lambda r: str(r.get("ifindex", ""))),
            "ts": ident.get("ts"),
        })
        if include_source:
            # Web presentation metadata from the same admitted identity row.
            out[-1]["source"] = ident.get("source", "")
    return out


def downstream_impact(neighbors, root_device, root_port=None, max_depth=16):
    """Traverse only unambiguous managed adjacency observations.

    This is observed-L2 downstream impact, not a routing-dependency claim.
    Traversal is cycle-safe and bounded.  root_port limits only the first hop.
    """
    root = str(root_device or "").strip()
    if not root:
        raise ValueError("root device is required")
    max_depth = max(1, min(int(max_depth), 64))
    adjacency = {}
    for row in neighbors:
        if not row.get("managed_neighbor") or row.get("resolution_state") not in ("", "RESOLVED"):
            continue
        src = row.get("device", "")
        dst = row.get("neighbor_device", "")
        if not src or not dst:
            continue
        adjacency.setdefault(src, []).append(dict(row))
    queue = [(root, 0)]
    visited = {root}
    devices = []
    edges = []
    while queue:
        current, depth = queue.pop(0)
        if depth >= max_depth:
            continue
        for row in adjacency.get(current, []):
            if depth == 0 and root_port:
                keys = {str(row.get("local_port", "")), str(row.get("local_port_num", ""))}
                if str(root_port) not in keys:
                    continue
            dst = row.get("neighbor_device", "")
            edge = {
                "from": current, "to": dst, "local_port": row.get("local_port", ""),
                "remote_port": row.get("port_id", ""), "protocol": row.get("protocol", ""),
                "depth": depth + 1, "provenance": "observed_l2_neighbor",
            }
            if len(edges) >= 1000 or (dst not in visited and len(visited) >= 250):
                # A truncated adjacency traversal must not authorize partial
                # dependency suppression. The read API reports incompleteness.
                return {"root_device": root, "root_port": root_port or "", "max_depth": max_depth,
                        "scope": "observed_managed_l2_adjacency", "devices": devices,
                        "edges": edges, "device_count": len(devices), "edge_count": len(edges),
                        "truncated": True}
            edges.append(edge)
            if dst not in visited:
                visited.add(dst)
                devices.append({"device": dst, "depth": depth + 1, "via": current})
                queue.append((dst, depth + 1))
    return {
        "root_device": root, "root_port": root_port or "", "max_depth": max_depth,
        "scope": "observed_managed_l2_adjacency", "devices": devices, "edges": edges,
        "device_count": len(devices), "edge_count": len(edges),
    }
