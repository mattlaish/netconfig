"""NET-11: shared topology layouts (positions only) and draw.io / GraphML diagram export."""
import json
import re
import xml.etree.ElementTree as ET

import pytest

from netconfig import topology_export as tx
from test_web_ux import _device, console  # noqa: F401

G = "{http://graphml.graphdrawing.org/xmlns}"


@pytest.fixture
def topo(console):  # noqa: F811
    m = console.m
    for name, ip in (("core", "192.0.2.1"), ("sw1", "192.0.2.2"), ("sw2", "192.0.2.3"), ("lonely", "192.0.2.4")):
        _device(m, name, ip, device_type="network", snmp_version="v2c")
    m.db.set_neighbors("core", [
        {"protocol": "lldp", "local_port": "Gi1/0/1", "local_port_num": "1", "port_id": "Gi0/48",
         "neighbor_device": "sw1", "sys_name": "sw1", "managed_neighbor": True},
        {"protocol": "lldp", "local_port": "Gi1/0/2", "local_port_num": "2", "port_id": "Gi0/48",
         "neighbor_device": "sw2", "sys_name": "sw2", "managed_neighbor": True}])
    return console


def page_ids(body):
    nodes = set(re.findall(r'class="topology-node[^"]*"[^>]*data-node="([^"]+)"', body))
    edges = {tuple(sorted(p)) for p in re.findall(r'<line class="topology-edge[^"]*" data-from="([^"]+)" data-to="([^"]+)"', body)}
    return nodes, edges


def test_export_matches_page_selection_and_opens_as_diagram(topo):
    viewer = topo.session("viewer")
    code, _, body = topo.request("GET", "/topology?view=physical", token=viewer)
    nodes, edges = page_ids(body)
    assert code == 200 and nodes == {"core", "sw1", "sw2"} and len(edges) == 2
    assert "Export draw.io" in body and "Save layout for everyone" not in body
    code, headers, xml = topo.request("GET", "/topology-export?view=physical&format=drawio", token=viewer)
    assert code == 200
    root = ET.fromstring(xml)
    cells = root.find("diagram").find("mxGraphModel").find("root").findall("mxCell")
    vertices = {c.get("id"): c for c in cells if c.get("vertex") == "1" and c.get("id") != "caption"}
    labels = {c.get("value").split("\n")[0] for c in vertices.values()}
    assert labels == nodes
    drawn = {tuple(sorted((vertices[c.get("source")].get("value").split("\n")[0],
                           vertices[c.get("target")].get("value").split("\n")[0]))) for c in cells if c.get("edge") == "1"}
    assert drawn == edges
    assert any("Gi1/0/1" in (c.get("value") or "") for c in cells if c.get("edge") == "1")
    assert "not proof of live connectivity" in next(c for c in cells if c.get("id") == "caption").get("value")
    code, _, gml = topo.request("GET", "/topology-export?view=physical&format=graphml&show_unconnected=1", token=viewer)
    g = ET.fromstring(gml).find(G + "graph")
    assert code == 200 and len(g.findall(G + "node")) == 4 and len(g.findall(G + "edge")) == 2
    for view in ("l3", "combined"):
        code, _, xml = topo.request("GET", f"/topology-export?view={view}&format=drawio", token=viewer)
        assert code == 200 and ET.fromstring(xml).tag == "mxfile"
    assert topo.request("GET", "/topology-export?view=nope&format=drawio", token=viewer)[0] == 400


def test_shared_layout_saved_applied_and_cleared(topo):
    m = topo.m
    viewer, oper = topo.session("operator"), topo.session("approver")
    positions = json.dumps({"core": {"x": 500, "y": 80}, "sw1": {"x": 300, "y": 400}, "gone": {"x": 1, "y": 1}})
    form = {"csrf": "ux-csrf", "view": "physical", "action": "save", "positions": positions,
            "back": "/topology?view=physical"}
    assert topo.request("POST", "/topology-layout", form, token=viewer)[0] == 403
    code, headers, _ = topo.request("POST", "/topology-layout", form, token=oper)
    assert code in (302, 303)
    assert tx.saved_positions(m, "physical")["core"] == (500.0, 80.0)
    code, _, body = topo.request("GET", "/topology?view=physical", token=viewer)
    assert 'data-node="core" data-default-x="500.0" data-default-y="80.0"' in body and "3 positions saved by" in body
    model = tx.diagram(m, "physical", {})
    assert model["positions"]["core"] == (500.0, 80.0) and model["positions"]["sw1"] == (300.0, 400.0)
    assert "gone" not in model["positions"] and model["positions"]["sw2"] != (1.0, 1.0)
    xml = tx.drawio(model)
    assert 'x="430.0" y="53.0"' in xml          # node centred on the saved position
    # Layout never touches evidence.
    assert {n["id"] for n in model["nodes"]} == {"core", "sw1", "sw2"}
    for bad in ("not json", json.dumps({"core": {"x": 1e9, "y": 0}}), json.dumps({}), json.dumps({"core": {"x": "a"}})):
        assert topo.request("POST", "/topology-layout", dict(form, positions=bad), token=oper)[0] == 400
    code, _, _ = topo.request("POST", "/topology-layout", dict(form, action="clear"), token=oper)
    assert code in (302, 303) and tx.saved_positions(m, "physical") == {}
    actions = [r["action"] for r in m.db.conn.execute("SELECT action FROM audit WHERE action LIKE 'topology_layout_%' ORDER BY id")]
    assert actions == ["topology_layout_save", "topology_layout_clear"]
    code, headers, _ = topo.request("POST", "/topology-layout", dict(form, back="https://evil.example/"), token=oper)
    assert code in (302, 303)
    location = {k.lower(): v for k, v in headers.items()}["location"]
    assert location.endswith("/topology") and "evil" not in location
