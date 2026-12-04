"""Trunk filtering from saved config through classification, HTTP/CSV and overrides."""
import csv
import io
import json
import urllib.parse

import pytest

from netconfig.apitokens import ApiTokens
from netconfig.config import load_settings
from netconfig.endpoint_ports import parse_port_list, parse_trunks, visible_endpoints
from test_web_ux import console as console, _device

PC = "02:00:00:00:00:01"
OTHER = "02:00:00:00:00:02"


def seed(manager, edge=True):
    _device(manager, "core", "192.0.2.1", platform="cisco_ios")
    manager.store.save("core",
                       "interface GigabitEthernet1/0/48\n switchport mode trunk\n!\n")
    manager.db.set_ip_neighbors("gateway", [
        {"ip": "192.0.2.10", "mac": PC, "address_family": "ipv4", "source": "ARP"},
        {"ip": "192.0.2.11", "mac": OTHER, "address_family": "ipv4", "source": "ARP"},
    ])
    core = [{"mac": mac, "vlan_id": "10", "ifindex": "48", "bridge_port": "7",
             "ifdescr": "Gi1/0/48", "source": "Q-BRIDGE-MIB"} for mac in (PC, OTHER)]
    manager.db.set_vlan_fdb("core", core)
    manager.db.set_mac_table("core", [
        {"mac": mac, "port": "7", "ifindex": "48", "ifdescr": "Gi1/0/48"} for mac in (PC, OTHER)])
    if edge:
        _device(manager, "edge", "192.0.2.2", platform="aruba_aoscx")
        manager.store.save("edge", "interface 1/1/3\n vlan access 10\n!\n")
        manager.db.set_vlan_fdb("edge", [
            {"mac": PC, "vlan_id": "10", "ifindex": "3", "bridge_port": "3",
             "ifdescr": "1/1/3", "source": "Q-BRIDGE-MIB"}])


def get_rows(console, **params):
    return console.request("GET", "/endpoints?" + urllib.parse.urlencode(params),
                           token=console.session())[2]


@pytest.mark.parametrize("platform,text,expected", [
    ("cisco_ios", "interface GigabitEthernet1/0/48\n switchport mode trunk\n!\n",
     {"gigabitethernet1/0/48"}),
    ("cisco_nxos", "interface Ethernet1/1\n switchport mode trunk\n!\n", {"ethernet1/1"}),
    ("aruba_aoscx", "interface 1/1/48\n vlan trunk allowed all\n!\n", {"1/1/48"}),
    ("aruba_aoscx", "interface lag 1\n vlan trunk native 10\n vlan trunk allowed all\n"
     "interface 1/1/49\n lag 1\n", {"lag1", "1/1/49"}),
    ("cisco_ios", "interface Port-channel1\n switchport mode trunk\n!\n"
     "interface Gi1/0/1\n channel-group 1 mode active\n!\n",
     {"port-channel1", "gigabitethernet1/0/1"}),
    ("cisco_ios", "interface Gi1/0/1\n switchport trunk allowed vlan 10\n!\n", set()),
    ("cisco_ios", "interface Gi1/0/1\n switchport mode trunk\n switchport mode access\n!\n", set()),
    ("aruba_aoscx", "interface 1/1/48\n vlan trunk allowed all\n routing\n!\n", set()),
    ("hp_procurve", "trunk 1-4 trk1 lacp\n", set()),
    ("fortigate_fortios", "config system interface\n edit vlan10\n set vlanid 10\nend\n", set()),
])
def test_explicit_port_modes_and_lag_members_only(platform, text, expected):
    assert set(parse_trunks(platform, text)) == expected


def test_trunk_is_excluded_per_device_port_without_losing_mac_or_arp(console):
    seed(console.m)
    before_fdb = console.m.db.get_vlan_fdb()
    before_arp = console.m.db.get_ip_neighbors()
    rows = console.m.endpoint_inventory()
    pc = next(row for row in rows if row["mac"] == PC)
    assert pc["status"] == "CANDIDATE"
    assert pc["observed_location"]["device"] == "edge"
    assert [r["device"] for r in pc["candidates"]] == ["edge"]
    assert [r["device"] for r in pc["transit_observations"]] == ["core"]
    assert pc["transit_observations"][0]["trunk_filtered"]
    assert not pc["direct_connection_proven"]
    assert len(rows) == 2  # Core/API correlation still retains the trunk-only MAC.
    assert [row["mac"] for row in visible_endpoints(rows)] == [PC]
    assert visible_endpoints(rows, "core") == []
    assert len(visible_endpoints(rows, "core", True)) == 2
    assert console.m.db.get_vlan_fdb() == before_fdb
    assert console.m.db.get_ip_neighbors() == before_arp


def test_endpoint_page_and_csv_match_show_trunk_toggle(console, monkeypatch):
    seed(console.m)
    monkeypatch.setattr(console.m, "_connect", lambda *a: pytest.fail("GET contacted a device"))
    default = get_rows(console)
    assert PC in default and OTHER not in default
    assert "Show trunk MACs" in default and "1 trunk-only result(s)" in default
    shown = get_rows(console, show_trunk="1", q="192.0.2.11")
    assert OTHER in shown and "filtered trunk / uplink" in shown
    assert "show_trunk=1" in shown  # CSV retains the selection.
    hidden = get_rows(console, device="core")
    assert PC not in hidden and OTHER not in hidden
    assert "Enable Show trunk MACs to review them." in hidden
    code, _, body = console.request("GET", "/endpoints?format=csv", token=console.session())
    records = list(csv.DictReader(io.StringIO(body.lstrip("\ufeff"))))
    assert code == 200 and len(records) == 1
    assert records[0]["MAC"] == PC and records[0]["Likely switch"] == "edge"
    assert "core" in records[0]["Transit observations"]
    code, _, body = console.request("GET", "/endpoints?format=csv&show_trunk=1",
                                    token=console.session())
    assert code == 200
    assert {row["MAC"] for row in csv.DictReader(io.StringIO(body.lstrip("\ufeff")))} == {PC, OTHER}


def test_device_mac_table_hides_trunks_and_restores_all_on_request(console):
    seed(console.m, edge=False)
    _, _, page = console.request("GET", "/device?name=core", token=console.session())
    section = page.split("<h2>MAC address → port</h2>", 1)[1].split("</div>", 1)[0]
    assert PC not in section and "2 trunk / uplink observation(s) hidden" in section
    assert "Show trunk MACs" in section and "Port filtering settings" in section
    assert "show_trunk=1#tab-addresses" in section
    _, _, page = console.request("GET", "/device?name=core&show_trunk=1",
                                 token=console.session())
    section = page.split("<h2>MAC address → port</h2>", 1)[1].split("</div>", 1)[0]
    assert PC in section and OTHER in section and "Filtered trunk / uplink" in section


def test_exception_is_saved_and_known_neighbors_still_remain_transit(console):
    seed(console.m, edge=False)
    token = console.session()
    code, headers, _ = console.request("POST", "/endpoint-port-filter", {
        "csrf": "ux-csrf", "device": "core", "excluded": "", "included": "Gi1/0/48",
    }, token=token)
    assert code == 303 and headers["Location"] == "/endpoints?device=core"
    assert load_settings(console.m.paths)["endpoint_port_filters"]["core"]["include"] == [
        "gigabitethernet1/0/48"]
    assert all(r["status"] == "CANDIDATE" for r in console.m.endpoint_inventory())
    console.m.db.set_neighbors("core", [{
        "protocol": "lldp", "local_port": "Gi1/0/48", "local_port_num": "48",
        "sys_name": "another-switch", "managed_neighbor": False,
    }])
    assert all(r["status"] == "TRANSIT_ONLY" for r in console.m.endpoint_inventory())
    code, _, _ = console.request("POST", "/endpoint-port-filter", {
        "csrf": "ux-csrf", "device": "core", "excluded": "", "included": "",
    }, token=token)
    assert code == 303 and "core" not in load_settings(console.m.paths)["endpoint_port_filters"]


def test_manual_index_matches_ifindex_not_bridge_number(console):
    seed(console.m, edge=False)
    console.m.store.save("core", "interface Gi1/0/48\n switchport mode access\n!\n")
    console.m.endpoint_port_filters.save("core", "ifindex:7", "")
    assert all(r["status"] == "CANDIDATE" for r in console.m.endpoint_inventory())
    console.m.endpoint_port_filters.save("core", "ifindex:48", "")
    assert all(r["status"] == "TRANSIT_ONLY" for r in console.m.endpoint_inventory())


def test_exception_by_index_overrides_automatic_trunk_name(console):
    seed(console.m, edge=False)
    console.m.endpoint_port_filters.save("core", "", "ifindex:48")
    assert all(r["status"] == "CANDIDATE" for r in console.m.endpoint_inventory())


def test_access_switch_uplink_can_be_manually_excluded(console):
    seed(console.m, edge=False)
    console.m.store.save("core", "interface Gi1/0/48\n switchport mode access\n!\n")
    assert all(r["status"] == "CANDIDATE" for r in console.m.endpoint_inventory())
    console.m.endpoint_port_filters.save("core", "Gi1/0/48", "")
    assert all(r["status"] == "TRANSIT_ONLY" for r in console.m.endpoint_inventory())


def test_cache_invalidates_on_config_mode_change(console, monkeypatch):
    import netconfig.endpoint_ports as module
    seed(console.m, edge=False)
    calls = []
    original = module.parse_trunks

    def counted(platform, text):
        calls.append(platform)
        return original(platform, text)

    monkeypatch.setattr(module, "parse_trunks", counted)
    assert len(console.m.endpoint_inventory()) == 2
    console.m.endpoint_inventory()
    assert len(calls) == 1
    console.m.store.save("core", "interface Gi1/0/48\n switchport mode access\n!\n")
    assert all(r["status"] == "CANDIDATE" for r in console.m.endpoint_inventory())
    assert len(calls) == 2


def test_filter_controls_require_permission_csrf_and_valid_ports(console):
    seed(console.m)
    code, _, _ = console.request("POST", "/endpoint-port-filter", {
        "csrf": "ux-csrf", "device": "core", "excluded": "Gi1/0/48",
    }, token=console.session("viewer", "viewer"))
    assert code == 403
    code, _, _ = console.request("POST", "/endpoint-port-filter", {
        "device": "core", "excluded": "Gi1/0/48",
    }, token=console.session())
    assert code == 403
    for excluded, included in [("Gi1/0/48", "GigabitEthernet1/0/48"), ("<script>", "")]:
        code, _, _ = console.request("POST", "/endpoint-port-filter", {
            "csrf": "ux-csrf", "device": "core", "excluded": excluded, "included": included,
        }, token=console.session())
        assert code == 400
    assert not console.m.settings.get("endpoint_port_filters")
    _, _, page = console.request("GET", "/endpoints?device=core",
                                 token=console.session("viewer", "viewer"))
    assert "Port filtering" in page and 'action="/endpoint-port-filter"' not in page


def test_invalid_port_lists_are_rejected():
    with pytest.raises(ValueError):
        parse_port_list(",".join(f"1/1/{n}" for n in range(257)))


def test_api_keeps_all_observations_but_excludes_trunk_from_candidates(console):
    seed(console.m)
    _, token = ApiTokens(console.m.db.conn).create(
        "trunk-reader", {"endpoint:read"}, created_by="test", role="viewer")
    code, _, body = console.request("GET", "/api/v1/endpoints",
                                    headers={"Authorization": f"Bearer {token}"})
    assert code == 200
    rows = json.loads(body)["endpoints"]
    assert len(rows) == 2
    pc = next(row for row in rows if row["mac"] == PC)
    assert pc["observed_location"]["device"] == "edge"
    assert pc["candidates"][0]["device"] == "edge"
    assert any(row["device"] == "core" and row["trunk_filtered"]
               and row["filter_reason"] for row in pc["evidence_chain"]["fdb_candidates"])


def test_saved_rules_apply_after_settings_reload(console):
    seed(console.m, edge=False)
    console.m.endpoint_port_filters.save("core", "", "ifindex:48")
    console.m.settings = load_settings(console.m.paths)
    assert all(row["status"] == "CANDIDATE" for row in console.m.endpoint_inventory())
