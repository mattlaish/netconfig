import sqlite3
import time

from netconfig.l3topology import L3TopologyService, parse_interfaces


def _make_service():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(
        """
        CREATE TABLE l3_interface_observations (
            id INTEGER PRIMARY KEY AUTOINCREMENT, tenant_id TEXT NOT NULL DEFAULT 'default',
            device TEXT NOT NULL, vrf TEXT NOT NULL DEFAULT 'default', interface TEXT NOT NULL,
            ip_address TEXT NOT NULL, prefix_length INTEGER NOT NULL DEFAULT 0,
            network_prefix TEXT NOT NULL DEFAULT '', source_kind TEXT NOT NULL DEFAULT 'CLI_COLLECTION',
            collection_id TEXT NOT NULL DEFAULT '', evidence_ref TEXT NOT NULL DEFAULT '',
            observed_ts REAL NOT NULL, received_ts REAL NOT NULL DEFAULT 0,
            max_age_seconds INTEGER NOT NULL DEFAULT 3600
        );
        CREATE TABLE l3_route_observations (
            id INTEGER PRIMARY KEY AUTOINCREMENT, tenant_id TEXT NOT NULL DEFAULT 'default',
            device TEXT NOT NULL, vrf TEXT NOT NULL DEFAULT 'default',
            destination_prefix TEXT NOT NULL, protocol TEXT NOT NULL DEFAULT 'STATIC',
            next_hop TEXT NOT NULL DEFAULT '', next_device TEXT NOT NULL DEFAULT '',
            outgoing_interface TEXT NOT NULL DEFAULT '', metric INTEGER NOT NULL DEFAULT 0,
            admin_distance INTEGER NOT NULL DEFAULT 0, terminal INTEGER NOT NULL DEFAULT 0,
            source_kind TEXT NOT NULL DEFAULT 'CLI_COLLECTION', collection_id TEXT NOT NULL DEFAULT '',
            evidence_ref TEXT NOT NULL DEFAULT '', observed_ts REAL NOT NULL,
            received_ts REAL NOT NULL DEFAULT 0, max_age_seconds INTEGER NOT NULL DEFAULT 3600,
            route_origin TEXT NOT NULL DEFAULT 'OBSERVED_ROUTE_TABLE',
            route_confidence TEXT NOT NULL DEFAULT 'OBSERVED_CURRENT',
            config_evidence_ref TEXT NOT NULL DEFAULT ''
        );
        CREATE TABLE l3_collection_state (
            device TEXT PRIMARY KEY, collection_id TEXT NOT NULL DEFAULT '', platform TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'UNKNOWN', route_count INTEGER NOT NULL DEFAULT 0,
            interface_count INTEGER NOT NULL DEFAULT 0, observed_ts REAL NOT NULL DEFAULT 0,
            received_ts REAL NOT NULL DEFAULT 0, error TEXT NOT NULL DEFAULT ''
        );
        """
    )

    class _Inv:
        def __init__(self, rows):
            self._rows = rows

        def all(self):
            return list(self._rows)

    class _DB:
        def __init__(self, c):
            self.conn = c

    class _Profiles:
        def list(self):
            return []

    class _Manager:
        def __init__(self, c, rows):
            self.db = _DB(c)
            self.inv = _Inv(rows)
            self.protocol_profiles = _Profiles()

    devices = [
        {"name": "eh-foc-router", "host": "192.168.0.205", "platform": "cisco_ios", "device_type": "network"},
        {"name": "foc-cisco", "host": "192.168.40.206", "platform": "cisco_ios", "device_type": "network"},
    ]
    conn.executemany(
        "INSERT INTO l3_collection_state (device, collection_id, platform, status, observed_ts, received_ts) VALUES (?, 'c1', 'cisco_ios', 'OK', ?, ?)",
        [(d["name"], time.time(), time.time()) for d in devices],
    )
    return L3TopologyService(_Manager(conn, devices)), conn


def test_parse_interfaces_ip_and_dotted_mask_is_reachable():
    text = """
    GigabitEthernet0/0/0 10.1.1.5 255.255.255.252 up up
    GigabitEthernet0/0/1 192.168.0.205/21 up up
    Loopback0 10.99.0.1 YES NVRAM up up
    """
    rows = parse_interfaces("cisco_ios", text)
    by_iface = {r["interface"]: r for r in rows}

    assert by_iface["GigabitEthernet0/0/0"]["prefix_length"] == 30
    assert by_iface["GigabitEthernet0/0/0"]["network_prefix"] == "10.1.1.4/30"

    assert by_iface["GigabitEthernet0/0/1"]["prefix_length"] == 21
    assert by_iface["GigabitEthernet0/0/1"]["network_prefix"] == "192.168.0.0/21"

    assert by_iface["Loopback0"]["prefix_length"] == 0
    assert by_iface["Loopback0"]["network_prefix"] == ""


def test_graph_backfills_missing_interface_prefix_from_connected_routes():
    svc, conn = _make_service()
    now = time.time()

    # Brief Cisco IOS interface rows have prefix_length=0 and empty network_prefix
    conn.executemany(
        """
        INSERT INTO l3_interface_observations
        (device, vrf, interface, ip_address, prefix_length, network_prefix, collection_id, observed_ts, received_ts)
        VALUES (?, 'default', ?, ?, 0, '', 'c1', ?, ?)
        """,
        [
            ("eh-foc-router", "GigabitEthernet0/0/0", "10.1.1.5", now, now),
            ("foc-cisco", "GigabitEthernet0/0/0", "10.1.1.6", now, now),
        ],
    )
    conn.executemany(
        """
        INSERT INTO l3_route_observations
        (device, vrf, destination_prefix, protocol, next_hop, outgoing_interface, terminal, collection_id, observed_ts, received_ts)
        VALUES (?, 'default', ?, 'CONNECTED', '', ?, 1, 'c1', ?, ?)
        """,
        [
            ("eh-foc-router", "10.1.1.4/30", "GigabitEthernet0/0/0", now, now),
            ("foc-cisco", "10.1.1.4/30", "GigabitEthernet0/0/0", now, now),
        ],
    )

    graph = svc.graph(now=now)
    iface_edges = [
        e for e in graph["edges"]
        if e["kind"] == "DIRECTLY_CONNECTED"
        and e.get("resolution_state") == "RESOLVED"
        and e["to"] == "subnet:default:10.1.1.4/30"
    ]
    assert sorted(e["from"] for e in iface_edges) == ["device:eh-foc-router", "device:foc-cisco"]


def test_graph_resolves_recursive_static_next_hop_without_default_route_fallback():
    svc, conn = _make_service()
    now = time.time()

    conn.executemany(
        """
        INSERT INTO l3_interface_observations
        (device, vrf, interface, ip_address, prefix_length, network_prefix, collection_id, observed_ts, received_ts)
        VALUES (?, 'default', ?, ?, ?, ?, 'c1', ?, ?)
        """,
        [
            ("eh-foc-router", "GigabitEthernet0/0/0", "10.1.1.5", 30, "10.1.1.4/30", now, now),
            ("foc-cisco", "GigabitEthernet0/0/0", "10.1.1.6", 30, "10.1.1.4/30", now, now),
        ],
    )
    # foc-cisco has a recursive static route pointing to remote 192.168.0.207,
    # resolved through 192.168.0.0/21 -> 10.1.1.5 (eh-foc-router), plus a default route
    # that must NOT be used to resolve unrelated unknown IPs.
    conn.executemany(
        """
        INSERT INTO l3_route_observations
        (device, vrf, destination_prefix, protocol, next_hop, outgoing_interface, terminal, collection_id, observed_ts, received_ts)
        VALUES (?, 'default', ?, 'STATIC', ?, '', 0, 'c1', ?, ?)
        """,
        [
            ("foc-cisco", "10.10.10.0/24", "192.168.0.207", now, now),
            ("foc-cisco", "192.168.0.0/21", "10.1.1.5", now, now),
            ("foc-cisco", "0.0.0.0/0", "192.168.40.250", now, now),
            ("foc-cisco", "203.0.113.0/24", "198.51.100.1", now, now),
        ],
    )

    graph = svc.graph(now=now)
    rec_edges = [
        e for e in graph["edges"]
        if e["kind"] == "NEXT_HOP"
        and e["from"] == "device:foc-cisco"
        and e["to"] == "device:eh-foc-router"
    ]
    assert rec_edges
    states = {e["resolution_state"] for e in rec_edges}
    # Combined edge preserves either MANAGED_INTERFACE_IP (from 192.168.0.0/21) or RECURSIVE_NEXT_HOP
    assert states <= {"MANAGED_INTERFACE_IP", "RECURSIVE_NEXT_HOP"}

    unresolved_prefixes = {u["destination_prefix"] for u in graph["unresolved_next_hops"]}
    assert "10.10.10.0/24" not in unresolved_prefixes
    # Unknown next-hop must remain unresolved rather than recursing through 0.0.0.0/0
    assert "203.0.113.0/24" in unresolved_prefixes


def test_collection_status_handles_capitalized_network_device_type():
    import sqlite3
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute(
        """CREATE TABLE l3_collection_state (
            device TEXT PRIMARY KEY, collection_id TEXT NOT NULL DEFAULT '', platform TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'UNKNOWN', route_count INTEGER NOT NULL DEFAULT 0,
            interface_count INTEGER NOT NULL DEFAULT 0, observed_ts REAL NOT NULL DEFAULT 0,
            received_ts REAL NOT NULL DEFAULT 0, error TEXT NOT NULL DEFAULT ''
        )"""
    )
    class _Inv:
        def all(self):
            return [{"name": "foc-cap", "host": "192.168.40.206", "platform": "cisco_ios", "device_type": "Network"}]
    class _DB:
        def __init__(self, c):
            self.conn = c
    class _Profiles:
        def list(self):
            return []
    class _Mgr:
        def __init__(self, c):
            self.db = _DB(c)
            self.inv = _Inv()
            self.protocol_profiles = _Profiles()
    svc = L3TopologyService(_Mgr(conn))
    rows = svc.collection_status()
    assert len(rows) == 1
    assert rows[0]["device"] == "foc-cap"
    assert rows[0]["supports_cli_collection"] is True
