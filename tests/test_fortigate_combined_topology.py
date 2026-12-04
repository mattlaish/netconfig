"""FortiGate config -> saved routes -> Combined diagram regression coverage."""
import http.client
import json
import threading
import time
from html.parser import HTMLParser

import pytest

from netconfig.apitokens import ApiTokens
from netconfig.drivers import get_driver
from netconfig.l3topology import (
    _classify_route_origin, parse_configured_static_routes, parse_interfaces, parse_routes,
)
from netconfig.manager import Manager
from netconfig.web import Console, _Server


CONFIG = """config router static
    edit 1
        set status enable
        set dst 0.0.0.0 0.0.0.0
        set gateway 118.143.135.81
        set preferred-source 0.0.0.0
        set distance 20
        set weight 0
        set priority 21
        set device "wan1"
        set comment ''
        set blackhole disable
        set dynamic-gateway disable
        set dstaddr ''
        unset internet-service
        set internet-service-custom ''
        set link-monitor-exempt disable
        set tag 0
        set bfd disable
    next
    edit 3
        set status enable
        set dst 192.168.16.0 255.255.248.0
        set gateway 192.168.0.171
        set preferred-source 0.0.0.0
        set distance 10
        set weight 0
        set priority 12
        set device "EH"
        set comment ''
        set blackhole disable
        set dynamic-gateway disable
        set link-monitor-exempt disable
        set tag 0
        set bfd disable
"""
ROUTES = """Routing table for VRF=0
S* 0.0.0.0/0 [20/0] via 118.143.135.81, wan1, [21/0]
C 192.168.0.0/21 is directly connected, EH
S 192.168.16.0/21 [10/0] via 192.168.0.171, EH, 00:01:20
"""
INTERFACES = """== [ EH ]
name: EH vrf: 0 ip: 192.168.0.207 255.255.248.0
== [ wan1 ]
name: wan1 vrf: 0 ip: 118.143.135.82 255.255.255.248
"""


class FortiTransport:
    transcript = b""
    prompt = b"fw #"
    command_timeout = 5

    def discover_prompt(self):
        return self.prompt

    def execute(self, command, expect=None):
        return {
            "show full-configuration": CONFIG + "    next\nend\n",
            "get system interface": INTERFACES,
            "get router info routing-table all": ROUTES,
        }[command]

    def close(self):
        pass


def add(manager, name, host, platform="fortigate_fortios"):
    manager.inv.upsert(
        name=name, host=host, port=22, platform=platform, device_type="network",
        secret_ref="", enable_ref="", use_key=False, legacy=False, scrub=True,
        enabled=True, tags=[], notes="", snmp_version="", snmp_ref=None,
    )


def populate(manager):
    add(manager, "Forti101F-EH", "192.168.0.207")
    add(manager, "Core", "192.168.0.171", "aruba_aoscx")
    # Both devices share a connected subnet: removing subnet nodes must
    # not suppress the next-hop line that previously duplicated that subnet.
    result = manager.l3_topology.collect_from_session(
        manager.inv.get("Forti101F-EH"), get_driver("fortigate_fortios"),
        FortiTransport(), config_text=CONFIG,
    )
    assert result["status"] == "OK" and result["configured_static"] == 2

    class PeerTransport:
        def execute(self, command):
            return {
                "show ip interface brief": "vlan1 192.168.0.171/21 up up\n",
                "show ip route": "C 192.168.0.0/21 is directly connected, vlan1\n",
            }[command]

    peer = manager.l3_topology.collect_from_session(
        manager.inv.get("Core"), get_driver("aruba_aoscx"), PeerTransport())
    assert peer["status"] == "OK"


class Nodes(HTMLParser):
    def __init__(self, page):
        super().__init__()
        self.nodes = {}
        self.feed(page)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "g" and "data-node" in attrs:
            self.nodes[attrs["data-node"]] = attrs


def test_exact_user_config_matches_active_vrf_zero_routes_and_interfaces():
    configured = parse_configured_static_routes("fortigate", CONFIG)
    assert [(r["destination_prefix"], r["next_hop"], r["outgoing_interface"], r["vrf"])
            for r in configured] == [
        ("0.0.0.0/0", "118.143.135.81", "wan1", "default"),
        ("192.168.16.0/21", "192.168.0.171", "EH", "default"),
    ]
    active = [r for r in parse_routes("fortios", ROUTES) if r["protocol"] == "STATIC"]
    assert [r["outgoing_interface"] for r in active] == ["wan1", "EH"]
    assert all(_classify_route_origin(r, configured)[:2] ==
               ("CONFIGURED_STATIC", "CONFIRMED") for r in active)
    assert all(r["vrf"] == "default" for r in parse_interfaces("fortigate", INTERFACES))


def test_fortios_selected_route_markers_keep_gateway_and_interface():
    routes = parse_routes(
        "fortigate", "Routing table for VRF=0\n"
        "C    *> 192.168.0.0/21 is directly connected, EH\n"
        "S    *> 192.168.16.0/21 [10/0] via 192.168.0.171, EH, [12/0]\n")
    assert len(routes) == 2 and routes[0]["terminal"]
    assert routes[1]["outgoing_interface"] == "EH"
    assert _classify_route_origin(
        routes[1], parse_configured_static_routes("fortigate", CONFIG))[:2] == (
        "CONFIGURED_STATIC", "CONFIRMED")


@pytest.mark.parametrize("setting", [
    "set status disable", "set blackhole enable", "set dynamic-gateway enable",
    "set dst 192.168.16.0 255.0.255.0",
])
def test_non_forwarding_or_invalid_config_cannot_confirm_a_next_hop(setting):
    text = ('config router static\n edit 1\n'
            ' set dst 192.168.16.0 255.255.248.0\n'
            ' set gateway 192.168.0.171\n set device "EH"\n'
            f' {setting}\n next\nend\n')
    assert parse_configured_static_routes("fortigate", text) == []
    baseline = text.replace(f" {setting}\n", "")
    assert len(parse_configured_static_routes("fortigate", baseline)) == 1


def test_nonzero_vrf_and_mismatched_interface_are_not_confirmed():
    configured = parse_configured_static_routes("fortigate", CONFIG)
    route = parse_routes("fortigate", ROUTES)[-1]
    assert _classify_route_origin({**route, "vrf": "14"}, configured)[0] == "OBSERVED_STATIC"
    assert _classify_route_origin({**route, "outgoing_interface": "other"}, configured)[0] == "OBSERVED_STATIC"
    interfaces = parse_interfaces("fortigate", INTERFACES.replace("vrf: 0", "vrf: 14"))
    assert {r["vrf"] for r in interfaces} == {"14"}
    routes = parse_routes("fortigate", ROUTES.replace("VRF=0", "VRF=14"))
    assert {r["vrf"] for r in routes} == {"14"}


def test_manager_collection_saves_confirmed_fortigate_routes(tmp_path, monkeypatch):
    manager = Manager(str(tmp_path / "home"))
    try:
        add(manager, "Forti101F-EH", "192.168.0.207")
        monkeypatch.setattr(manager, "_connect", lambda _device: (FortiTransport(), None))
        result = manager.collect("Forti101F-EH")
        assert result.ok and result.l3["configured_static"] == 2
        saved = [r for r in manager.l3_topology.routes("Forti101F-EH")
                 if r["protocol"] == "STATIC"]
        assert len(saved) == 2
        assert all(r["vrf"] == "default" and r["route_confidence"] == "CONFIRMED"
                   and r["config_evidence_ref"].startswith("configured-static:") for r in saved)
    finally:
        manager.close()


def test_combined_moves_networks_to_hover_but_keeps_routes_and_l3_api(tmp_path):
    import netconfig.web as web
    manager = Manager(str(tmp_path / "home"))
    server = thread = None
    try:
        populate(manager)
        graph = manager.combined_topology_graph()
        route = next(e for e in graph["edges"] if e["kind"] == "NEXT_HOP")
        assert (route["from"], route["to"], route["next_hop"]) == (
            "device:Forti101F-EH", "device:Core", "192.168.0.171")
        assert route["route_confidence"] == "CONFIRMED"
        assert route["destination_prefixes"] == ["192.168.16.0/21"]
        assert any(r["next_hop"] == "118.143.135.81" for r in graph["unresolved_next_hops"])
        assert not any(n["id"] == "device:118.143.135.81" for n in graph["nodes"])
        token = ApiTokens(manager.db.conn).create(
            "forti-read", {"topology:read"}, created_by="test", role="viewer")[1]
        sid = "fortigate-combined-viewer"
        web._SESSIONS[sid] = {
            "username": "viewer", "role": "viewer", "csrf": "x", "created": time.time(),
        }
        Console.manager = manager
        Console.tls_enabled = False
        server = _Server(("127.0.0.1", 0), Console)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()

        def get(path, headers=None):
            conn = http.client.HTTPConnection("127.0.0.1", server.server_address[1], timeout=5)
            conn.request("GET", path, headers=headers or {"Cookie": f"ncsid={sid}"})
            response = conn.getresponse()
            page = response.read().decode()
            conn.close()
            assert response.status == 200
            return page

        combined = get("/topology?view=combined")
        canvas = combined.split('<svg id="topology-canvas"', 1)[1].split("</svg>", 1)[0]
        nodes = Nodes(combined).nodes
        assert set(nodes) == {"device:Forti101F-EH", "device:Core"}
        assert "topology-edge routing" in canvas and "kind-subnet" not in canvas
        assert "topology-edge l3-connected" not in canvas
        assert "netconfig-topology-layout-v3-combined" in combined
        assert "Show next-hop lines on shared subnets" not in combined
        detail = nodes["device:Forti101F-EH"]["data-topology-details"]
        assert "192.168.0.0/21" in detail and "118.143.135.80/29" in detail
        assert "EH" in detail and "192.168.0.207/21" in detail
        assert "DIRECTLY_CONNECTED" in combined  # Evidence table is preserved.
        l3 = get("/topology?view=l3")
        assert "kind-subnet" in l3 and "topology-edge l3-connected" in l3
        api = json.loads(get("/api/v1/topology/combined", {"Authorization": f"Bearer {token}"}))
        assert any(n["kind"] == "SUBNET" for n in api["nodes"])
        assert any(e["kind"] == "NEXT_HOP" and e["route_confidence"] == "CONFIRMED"
                   for e in api["edges"])
    finally:
        if server:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)
        web._SESSIONS.pop("fortigate-combined-viewer", None)
        manager.close()


def test_old_fortigate_vrf_zero_observations_resolve_without_fabricating_proof(tmp_path):
    manager = Manager(str(tmp_path / "home"))
    try:
        populate(manager)
        manager.db.conn.execute(
            "UPDATE l3_interface_observations SET vrf='0' WHERE device='Forti101F-EH'")
        manager.db.conn.execute(
            "UPDATE l3_route_observations SET vrf='0',route_origin='OBSERVED_STATIC',"
            "route_confidence='OBSERVED_CURRENT',config_evidence_ref='' "
            "WHERE device='Forti101F-EH' AND protocol='STATIC'")
        manager.db.conn.commit()
        graph = manager.l3_topology_graph()
        route = next(e for e in graph["edges"] if e["kind"] == "NEXT_HOP")
        assert route["to"] == "device:Core" and route["vrf"] == "default"
        assert route["route_origin"] == "OBSERVED_STATIC"
        assert route["route_confidence"] == "OBSERVED_CURRENT"
        assert not route["config_evidence_ref"]
    finally:
        manager.close()
