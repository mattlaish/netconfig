"""FLW-03: exporter aliases, interface-address matching and observation domains."""
import struct
import time

import pytest

from netconfig import web_traffic
from netconfig.netflow import NetflowParser, parse_exporter_aliases, format_exporter_aliases
from netconfig.operations_correlation import exporter_identities
from test_web_ux import _device, console  # noqa: F401

NOW = 1_800_000_000.0


def test_alias_text_round_trip_and_errors():
    table = parse_exporter_aliases("10.255.0.1 core-rtr1\n# comment\n2001:db8::1 = edge fw  # tail\n")
    assert table == {"10.255.0.1": "core-rtr1", "2001:db8::1": "edge fw"}
    assert parse_exporter_aliases(format_exporter_aliases(table)) == table
    for bad, why in (("router 1", "not an IP"), ("10.0.0.1", "use"), ("10.0.0.1 a\n10.0.0.1 b", "twice")):
        with pytest.raises(ValueError, match=why):
            parse_exporter_aliases(bad)


def test_observation_domains_are_tracked():
    p = NetflowParser()
    v5 = struct.pack(">HHIIIIBBH", 5, 0, 100_000, int(NOW), 0, 1, 1, 7, 0)
    p.parse(v5, "192.0.2.1", now=NOW)
    for source in (7, 256):
        p.parse(struct.pack("!HHIIII", 9, 0, 100_000, int(NOW), 1, source), "192.0.2.2", now=NOW)
    health = p.health_snapshot()
    assert health["192.0.2.1"]["domains"] == ["v5 engine 1/7"]
    assert health["192.0.2.2"]["domains"] == ["v9 source ID 256", "v9 source ID 7"]


def _interface(m, device, address):
    m.db.conn.execute("INSERT INTO l3_interface_observations (device, interface, ip_address, observed_ts) VALUES (?,?,?,?)",
                      (device, "Loopback0", address, time.time()))
    m.db.conn.commit()


def test_identity_alias_wins_then_interface_address_and_no_guess_when_ambiguous(console):  # noqa: F811
    m = console.m
    for name, host in (("rtr1", "192.0.2.1"), ("rtr2", "192.0.2.2")):
        _device(m, name, host)
    _interface(m, "rtr1", "10.255.0.1/32")
    _interface(m, "rtr1", "10.255.9.9")
    _interface(m, "rtr2", "10.255.9.9")                        # same address on two devices
    m.settings["netflow_exporter_aliases"] = {"10.255.0.7": "rtr2", "10.255.0.8": "lab box"}
    ids = exporter_identities(m)
    assert ids["10.255.0.1"] == ("rtr1", "interface address")
    assert "10.255.9.9" not in ids
    assert ids["10.255.0.7"] == ("rtr2", "alias") and ids["10.255.0.8"] == ("lab box", "alias (not in inventory)")


def test_traffic_exporters_view_shows_device_basis_and_domains(console):  # noqa: F811
    from netconfig.netflow import Collector
    m = console.m
    _device(m, "rtr1", "192.0.2.1")
    m.settings["netflow_exporter_aliases"] = {"10.255.0.1": "rtr1"}
    collector = Collector(port=0)
    header = struct.pack("!HHIIII", 9, 1, 100_000, int(time.time()), 1, 42)
    template = struct.pack("!HH", 0, 4 + 20) + struct.pack("!HH", 256, 4) + b"".join(
        struct.pack("!HH", t, n) for t, n in ((8, 4), (12, 4), (4, 1), (1, 4)))
    data = struct.pack("!HH", 256, 4 + 13) + struct.pack("!IIBI", 0x0A000001, 0xCB007101, 6, 500)
    collector.accept_datagram(header + template + data, ("10.255.0.1", 2055))
    collector.accept_datagram(header + template + data, ("203.0.113.9", 2055))
    out = m.operations_console.traffic(collector, window_seconds=3600, view_limit=10)
    rows = {r["exporter"]: r for r in out["exporters"]}
    assert (rows["10.255.0.1"]["device"], rows["10.255.0.1"]["device_basis"]) == ("rtr1", "alias")
    assert rows["10.255.0.1"]["domains"] == ["v9 source ID 42"] and rows["203.0.113.9"]["device"] == ""
    html = web_traffic.exporters_table(out, "/traffic", {"view": "exporters", "window": 3600, "q": "", "exporter": ""})
    assert "by alias" in html and "v9 source ID 42" in html and "add an exporter alias" in html
    assert "QoS / AS / Apps view" in web_traffic._analysis_basis()


def test_settings_save_and_reject_aliases(console):  # noqa: F811
    token = console.session("admin")
    form = {"csrf": "ux-csrf", "section": "netflow", "netflow_port": "2055", "netflow_max_flows": "10000",
            "netflow_exporter_aliases": "10.255.0.1 core-rtr1"}
    status, _h, _b = console.request("POST", "/settings-save", form, token=token)
    assert status in (200, 303) and console.m.settings["netflow_exporter_aliases"] == {"10.255.0.1": "core-rtr1"}
    assert "10.255.0.1 core-rtr1" in console.request("GET", "/settings?section=netflow", token=token)[2]
    status, _h, body = console.request("POST", "/settings-save", dict(form, netflow_exporter_aliases="core 1"), token=token)
    assert status == 400 and "not an IP" in body
    assert console.m.settings["netflow_exporter_aliases"] == {"10.255.0.1": "core-rtr1"}
