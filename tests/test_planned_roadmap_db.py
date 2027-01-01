"""SITE-08 / NET-09 against NetConfig's own database (shared schema, not runtime DDL)."""
from netconfig import site_local_health as slh
from test_web_ux import console  # noqa: F401


def test_outbox_uses_shared_schema_and_reads_values(console):  # noqa: F811
    m = console.m
    box = slh.LocalAlertOutbox(m.db.conn)
    eid, inserted = box.record("foc", "wan-down", "OPEN", "link down", epoch=1)
    assert inserted and box.record("foc", "wan-down", "OPEN", "link down", epoch=1)[1] is False
    row, = box.pending_for_sync()
    assert row["event_id"] == eid and row["site_id"] == "foc" and row["summary"] == "link down"
    assert box.acknowledge_synced([eid]) == 1 and box.pending_for_sync() == []


def test_site_and_wireless_pages_on_console_db(console):  # noqa: F811
    m = console.m
    admin = console.session("admin")
    form = {"csrf": "ux-csrf", "action": "outbox_record", "site_id": "foc", "alert_key": "wan-down",
            "state": "OPEN", "epoch": "1", "summary": "HGC link unreachable"}
    code, _, body = console.request("POST", "/site-operations", form, token=admin)
    assert code == 200 and "HGC link unreachable" in body
    code, _, body = console.request("POST", "/site-operations", dict(form, epoch="x"), token=admin)
    assert code == 400
    obs = {"csrf": "ux-csrf", "source_kind": "MANUAL", "controller": "wlc1", "source_ref": "site survey",
           "ap_name": "ap-lobby", "band": "5GHz", "channel": "36", "client_mac": "00-11-22-33-44-55",
           "ssid": "corp", "rssi_dbm": "-61"}
    code, _, body = console.request("POST", "/wireless", obs, token=admin)
    assert code == 200 and "ap-lobby" in body
    code, _, body = console.request("POST", "/wireless", dict(obs, channel="abc"), token=admin)
    assert code == 400 and "whole numbers" in body
    code, _, body = console.request("GET", "/wireless", token=admin)
    assert code == 200 and "ap-lobby" in body and "00:11:22:33:44:55" in body
    actions = [r["action"] for r in m.db.conn.execute(
        "SELECT action FROM audit WHERE action IN ('site_local_alert_record','wireless_observation_add') ORDER BY id")]
    assert actions == ["site_local_alert_record", "wireless_observation_add"]


def test_site_ops_runs_allowed_command_on_managed_device(console, monkeypatch):  # noqa: F811
    from test_web_ux import _device
    m = console.m
    _device(m, "lab-r1", "192.0.2.50", platform="cisco_ios")
    calls = []
    monkeypatch.setattr(m, "vault_ready", lambda: True)
    monkeypatch.setattr(m, "run", lambda name, cmd: calls.append((name, cmd)) or
                        "hostname R1\nenable secret 5 $1$abcd$SECRETHASH\nusername admin password 0 p4ssw0rd\n")
    admin = console.session("admin")
    form = {"csrf": "ux-csrf", "action": "ssh_check", "target": "lab-r1", "platform": "arista_eos",
            "command": "show running-config"}
    code, _, body = console.request("POST", "/site-operations", form, token=admin)
    assert code == 200 and calls == [("lab-r1", "show running-config")]
    assert "hostname R1" in body and "SECRETHASH" not in body and "p4ssw0rd" not in body
    assert "Secrets in the output are masked" in body
    code, _, body = console.request("POST", "/site-operations", dict(form, command="configure terminal"), token=admin)
    assert code == 200 and "command_not_allowlisted" in body and len(calls) == 1
    code, _, body = console.request("POST", "/site-operations", dict(form, target="not-managed", platform="cisco_ios",
                                                                      command="show version"), token=admin)
    assert "unsupported" in body and len(calls) == 1
