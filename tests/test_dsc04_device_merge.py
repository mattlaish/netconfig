"""DSC-04: duplicate device candidates from reported identity, manual merge, undo, polling skip."""
import time

import pytest

from netconfig import device_merge as dm
from test_snmp_channels import save  # noqa: F401
from test_web_ux import _device, console  # noqa: F401

E = "1.3.6.1.2.1.47.1.1.1.1."


def identity(m, device, serial="", mac=""):
    m.db.conn.execute("INSERT INTO topology_device_identity (device, chassis_serial, chassis_mac, source, ts) VALUES (?,?,?,?,?)",
                      (device, serial, mac, "lldp", time.time()))
    m.db.conn.commit()


@pytest.fixture
def fleet(console):  # noqa: F811
    m = console.m
    for name, ip in (("core-a", "192.0.2.1"), ("core-b", "10.0.0.1"), ("edge-a", "192.0.2.2"), ("edge-b", "10.0.0.2"),
                     ("fw-a", "192.0.2.3"), ("fw-b", "10.0.0.3"), ("solo", "192.0.2.9")):
        _device(m, name, ip, device_type="network", snmp_version="v2c")
    identity(m, "core-a", serial="FOC1234X0AB")
    save(m, [(E + "5.1", 3), (E + "11.1", "FOC1234X0AB")], at=time.time() - 5, name="core-b")   # ENTITY-MIB serial
    identity(m, "edge-a", mac="00:11:22:33:44:55")
    identity(m, "edge-b", mac="00-11-22-33-44-55")
    m.inv.set_facts("fw-a", reachable=True, sysname="FW1", sysobjectid="1.3.6.1.4.1.12356.101.1")
    m.inv.set_facts("fw-b", reachable=True, sysname="fw1", sysobjectid="1.3.6.1.4.1.12356.101.1")
    identity(m, "solo", serial="N/A")
    m.db.conn.execute("INSERT INTO groups (name) VALUES ('dc')") if m.db.conn.execute(
        "SELECT 1 FROM groups WHERE name='dc'").fetchone() is None else None
    m.db.conn.execute("INSERT INTO group_members (group_name, device_name) VALUES ('dc','core-b')")
    m.db.conn.commit()
    return console


def test_candidates_by_serial_mac_and_name(fleet):
    groups = {tuple(g["devices"]): g for g in dm.candidates(fleet.m)}
    assert set(groups) == {("core-a", "core-b"), ("edge-a", "edge-b"), ("fw-a", "fw-b")}
    assert groups[("core-a", "core-b")]["strength"] == "strong" and groups[("core-a", "core-b")]["evidence"][0]["kind"] == "serial"
    assert groups[("edge-a", "edge-b")]["evidence"] == [{"kind": "mac", "value": "00:11:22:33:44:55"}]
    assert groups[("fw-a", "fw-b")]["strength"] == "weak"
    assert [g["strength"] for g in dm.candidates(fleet.m)][-1] == "weak"


def test_candidates_connected_components_and_type_mismatch(fleet):
    m = fleet.m
    _device(m, "core-c", "10.0.0.99", device_type="system", snmp_version="v2c")
    identity(m, "core-b", mac="AA:BB:CC:DD:EE:FF")
    identity(m, "core-c", mac="AA:BB:CC:DD:EE:FF")
    groups = {tuple(g["devices"]): g for g in dm.candidates(m)}
    assert ("core-a", "core-b", "core-c") in groups
    g = groups[("core-a", "core-b", "core-c")]
    assert g["strength"] == "strong"
    assert g["type_mismatch"] is True
    assert {e["kind"] for e in g["evidence"]} == {"serial", "mac"}


def test_merge_disables_moves_groups_skips_polling_and_undo(fleet, monkeypatch):
    m = fleet.m
    with pytest.raises(ValueError, match="no shared"):
        dm.merge(m, "appr", "core-a", "solo", "x")
    with pytest.raises(ValueError, match="reason"):
        dm.merge(m, "appr", "core-a", "core-b", " ")
    merge_id = dm.merge(m, "appr", "core-a", "core-b", "same chassis via loopback")
    dup = m.inv.get("core-b")
    assert dup["enabled"] == 0 and "merged-into:core-a" in dup["tags"]
    assert m.db.conn.execute("SELECT 1 FROM group_members WHERE group_name='dc' AND device_name='core-a'").fetchone()
    assert ("core-a", "core-b") not in {tuple(g["devices"]) for g in dm.candidates(m)}
    with pytest.raises(ValueError, match="already merged"):
        dm.merge(m, "appr", "core-b", "core-a", "reverse")
    polled = []
    monkeypatch.setattr(m, "snmp_poll", lambda name, **kw: polled.append(name) or {"ok": True})
    m.snmp_poll_all()
    assert "core-b" not in polled and "core-a" in polled
    h, = dm.history(m)
    assert h["id"] == merge_id and h["groups_added"] == ["dc"] and h["evidence"][0]["value"] == "FOC1234X0AB"
    m.inv.rename("core-a", "core-1")
    assert dm.history(m)[0]["keep"] == "core-1"
    assert "merged-into:core-1" in m.inv.get("core-b")["tags"]
    assert "merged-into:core-a" not in m.inv.get("core-b")["tags"]
    assert dm.undo(m, "appr", merge_id) == "core-b"
    restored = m.inv.get("core-b")
    assert restored["enabled"] == 1
    assert not any(t.startswith("merged-into:") for t in restored["tags"])
    assert m.db.conn.execute("SELECT 1 FROM group_members WHERE group_name='dc' AND device_name='core-1'").fetchone() is None
    with pytest.raises(ValueError, match="not active"):
        dm.undo(m, "appr", merge_id)
    actions = [r["action"] for r in m.db.conn.execute("SELECT action FROM audit WHERE action LIKE 'device_merge%' ORDER BY id")]
    assert actions == ["device_merge", "device_merge_undo"]


def test_delete_closes_active_merge(fleet):
    m = fleet.m
    merge_id = dm.merge(m, "appr", "edge-a", "edge-b", "duplicate OOB")
    m.inv.delete("edge-b")
    with pytest.raises(ValueError, match="not active"):
        dm.undo(m, "appr", merge_id)
    row = dm.history(m)[0]
    assert row["id"] == merge_id and row["undone_ts"] is not None and row["undone_by"] == "device deleted"


def test_page_and_permissions(fleet):
    oper, appr = fleet.session("operator"), fleet.session("approver")
    code, _, body = fleet.request("GET", "/device-duplicates", token=oper)
    assert code == 200 and "strong match" in body and "weak match" in body and "FOC1234X0AB" in body and "<button>Merge" not in body
    assert "copied to the kept device" in body
    form = {"csrf": "ux-csrf", "action": "merge", "keep": "edge-a", "duplicate": "edge-b", "reason": "OOB address"}
    assert fleet.request("POST", "/device-duplicates", form, token=oper)[0] == 403
    code, _, body = fleet.request("POST", "/device-duplicates", dict(form, action="bogus"), token=appr)
    assert code == 400 and "Unknown action" in body
    code, _, body = fleet.request("POST", "/device-duplicates", form, token=appr)
    assert code == 200 and "edge-b merged into edge-a and disabled" in body and "Undo" in body
    code, _, body = fleet.request("POST", "/device-duplicates", dict(form, keep="edge-a", duplicate="solo"), token=appr)
    assert code == 400 and "no shared" in body
