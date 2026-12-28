"""INV-02: model, serial, revisions and modules exactly as reported in ENTITY-MIB."""
import time

from netconfig import hardware_mib as hw
from netconfig import manager as mm
from test_snmp_channels import console, save  # noqa: F401
from test_web_ux import _device

E = "1.3.6.1.2.1.47.1.1.1.1."


def entity(index, klass, name="", model="", serial="", sw="", descr="", fw="", hwrev=""):
    out = [(E + f"5.{index}", klass)]
    for col, value in ((7, name), (13, model), (11, serial), (10, sw), (2, descr), (9, fw), (8, hwrev)):
        if value:
            out.append((E + f"{col}.{index}", value))
    return out


def stack():
    return (entity(1, 3, "Switch 1", "C9300-48P", "FOC1234X0AB", "17.9.4", "Cisco Catalyst 9300", "17.9.4r", "V02")
            + entity(2, 9, "Slot 1 uplink", "C9300-NM-8X", "FOC5555", descr="8x10G uplink")
            + entity(3, 6, "PSU A", "PWR-C1-715WAC", "LIT111")
            + entity(4, 7, "Fan 1")                              # nothing but a name
            + entity(5, 10, "Gi1/0/1")                           # a port: not inventory
            + entity(6, 5, "slot container"))                    # a container: not inventory


def rows(pairs, ts=1000.0):
    return [{"oid": o, "value": str(v), "ts": ts} for o, v in pairs]


def test_components_are_reported_values_only():
    items = hw.hardware_inventory(rows(stack()))
    assert [i["class"] for i in items] == ["chassis", "module", "power supply", "fan"]
    chassis = items[0]
    assert (chassis["model"], chassis["serial"], chassis["sw_rev"], chassis["fw_rev"], chassis["hw_rev"]) == \
        ("C9300-48P", "FOC1234X0AB", "17.9.4", "17.9.4r", "V02")
    fan = items[-1]
    assert fan["name"] == "Fan 1" and fan["model"] == "" and fan["serial"] == ""   # not guessed
    assert all(i["observed_at"] == 1000.0 for i in items)


def test_control_characters_are_removed():
    item, = hw.hardware_inventory(rows(entity(1, 3, "a\x1b[31mb", "M\x00X")))
    assert item["name"] == "a[31mb" and item["model"] == "MX"


def test_standard_roots_include_inventory_columns():
    roots = {r for r, _, _ in hw.STANDARD_ROOTS}
    assert {E.rstrip(".") + "." + str(c) for c in (2, 5, 7, 8, 9, 10, 11, 13)} <= roots


def test_poll_saves_and_pages_show_inventory(console, monkeypatch):  # noqa: F811
    m = console.m
    _device(m, "sw1", "192.0.2.90", device_type="network", snmp_version="v2c")
    m.inv.set_facts("sw1", reachable=True, sysobjectid="1.3.6.1.4.1.9.1.2494",
                    sysdescr="Cisco IOS XE Software, Version 17.09.04")
    _device(m, "old", "192.0.2.91", device_type="network", snmp_version="v2c")
    tables = dict(stack())
    monkeypatch.setattr(mm._snmp, "walk_subtree",
                        lambda host, root, **kw: [(o, v) for o, v in tables.items() if o.startswith(root + ".")])
    m._poll_vendor_mibs("sw1", m.inv.get("sw1"), m.inv.get_facts("sw1"), "v2c", "public", None, 161, force=True)
    token = console.session()
    code, _, body = console.request("GET", "/device?name=sw1", token=token)
    assert code == 200 and "Hardware inventory" in body and "FOC1234X0AB" in body and "C9300-NM-8X" in body
    assert "not reported" in body and "sysDescr (as reported, not parsed)" in body
    code, _, page = console.request("GET", "/hardware-inventory", token=token)
    assert code == 200 and "1 of 2 SNMP devices" in page and "C9300-48P" in page
    code, headers, csv_body = console.request("GET", "/hardware-inventory?format=csv", token=token)
    assert code == 200 and headers["Content-Type"].startswith("text/csv")
    lines = csv_body.strip().splitlines()
    assert lines[0].startswith("device,host,class,index,name") and len(lines) == 5
    assert "FOC1234X0AB" in lines[1] and "ENTITY-MIB (SNMP)" in lines[1]
    assert 'href="/hardware-inventory"' in console.request("GET", "/", token=token)[2]


def test_csv_neutralises_formulas(console):  # noqa: F811
    m = console.m
    _device(m, "evil", "192.0.2.92", device_type="network", snmp_version="v2c")
    save(m, entity(1, 3, "=HYPERLINK(\"x\")", "+cmd"), at=time.time() - 5, name="evil")
    token = console.session()
    body = console.request("GET", "/hardware-inventory?format=csv", token=token)[2]
    assert "'=HYPERLINK" in body and "'+cmd" in body


def test_device_without_entity_mib_says_so(console):  # noqa: F811
    m = console.m
    _device(m, "plain", "192.0.2.93", device_type="network", snmp_version="v2c")
    token = console.session()
    body = console.request("GET", "/device?name=plain", token=token)[2]
    assert "has not reported ENTITY-MIB components" in body
