import sqlite3
import pytest

from netconfig.site_readonly_ssh import allowed_commands, collect_readonly, validate_command
from netconfig.site_local_health import LocalAlertOutbox, build_local_status, render_local_status_html
from netconfig.site_agent_lifecycle import admit_agent_payload, check_compatibility, plan_retirement
from netconfig.wireless_inventory import detect_roaming_events, normalize_wireless_observation


# --- SITE-05 ---
def test_site05_allowlist_blocks_arbitrary_shell_and_requires_runner():
    assert "show ip route" in allowed_commands("cisco_ios")
    assert validate_command("cisco_ios", "show ip route") == (True, "")
    assert validate_command("cisco_ios", "show ip route; rm -rf /")[0] is False
    assert validate_command("cisco_ios", "configure terminal")[0] is False
    assert validate_command("unknown_os", "show version")[0] is False
    assert validate_command("juniper_junos", "show configuration") == (True, "")
    # Pipes are refused everywhere, matching the controller's common read-only rule.
    assert validate_command("juniper_junos", "show configuration | display set")[0] is False

    res_no_runner = collect_readonly("cisco_ios", "show ip route")
    assert res_no_runner["status"] == "unsupported"

    res_rejected = collect_readonly("cisco_ios", "show ip route | cat /etc/passwd", runner=lambda p, c: "bad")
    assert res_rejected["status"] == "rejected"

    res_ok = collect_readonly("cisco_ios", "show ip route", runner=lambda p, c: "C 10.1.1.4/30")
    assert res_ok["status"] == "ok"
    assert res_ok["output"] == "C 10.1.1.4/30"


# --- SITE-08 ---
def test_site08_local_status_and_deduplicated_outbox():
    conn = sqlite3.connect(":memory:")
    outbox = LocalAlertOutbox(conn)

    eid1, ins1 = outbox.record("foc", "wan-down", "OPEN", "HGC Metro down", epoch=1, now=100.0)
    eid2, ins2 = outbox.record("foc", "wan-down", "OPEN", "HGC Metro down", epoch=1, now=105.0)
    assert eid1 == eid2
    assert ins1 is True
    assert ins2 is False  # no duplicate alert recorded

    pending = outbox.pending_for_sync("foc")
    assert len(pending) == 1
    assert outbox.acknowledge_synced([eid1], now=200.0) == 1
    assert outbox.pending_for_sync("foc") == []
    # Re-recording same transition after recovery does not re-queue notification.
    _, ins3 = outbox.record("foc", "wan-down", "OPEN", "HGC Metro down", epoch=1, now=210.0)
    assert ins3 is False
    assert outbox.pending_for_sync("foc") == []

    snap = build_local_status(
        "foc",
        [{"name": "local-switch", "status": "OK", "detail": "reachable"}],
        central_reachable=False,
        pending_alerts=0,
        now=220.0,
    )
    assert snap["central_link"] == "UNREACHABLE"
    assert snap["overall_status"] == "OK"
    markup = render_local_status_html(snap)
    assert "UNREACHABLE" in markup and "local-switch" in markup


# --- SITE-14 ---
def test_site14_version_compatibility_admission_and_retirement():
    assert check_compatibility("1.4.2", "1.0.0", "2.0.0")["compatible"] is True
    assert check_compatibility("0.9.9", "1.0.0", "2.0.0")["reason"] == "TOO_OLD"
    assert check_compatibility("3.0.0", "1.0.0", "2.0.0")["reason"] == "TOO_NEW"
    assert check_compatibility("bad", "1.0.0", "2.0.0")["reason"] == "INVALID_VERSION"

    assert admit_agent_payload("ag-1", "1.5.0", {"schema": "site.v1"})["accepted"] is True
    assert admit_agent_payload("ag-1", "1.5.0", {"schema": "site.v1"}, state="RETIRED")["reason"] == "AGENT_RETIRED"
    assert admit_agent_payload("ag-1", "0.5.0", {"schema": "site.v1"})["accepted"] is False
    assert admit_agent_payload("ag-1", "1.5.0", {})["reason"] == "MISSING_SCHEMA"

    with pytest.raises(ValueError):
        plan_retirement("ag-1", [{"id": "r1"}], disposition="drop_silently")
    plan = plan_retirement("ag-1", [{"id": "r1"}, {"id": "r2"}], disposition="export")
    assert plan["next_state"] == "RETIRED"
    assert plan["pending_count"] == 2
    assert plan["requires_audit"] is True


# --- NET-09 ---
def test_net09_wireless_provenance_and_roaming():
    with pytest.raises(ValueError):
        normalize_wireless_observation(source_kind="GUESS", controller="wlc1", source_ref="ref1", ap_name="ap-1")
    with pytest.raises(ValueError):
        normalize_wireless_observation(source_kind="SNMP_MIB", controller="wlc1", source_ref="", ap_name="ap-1")

    obs1 = normalize_wireless_observation(
        source_kind="CONTROLLER_API", controller="eh-wlc1", source_ref="api:/clients/1",
        ap_name="eh-ap-2f-01", band="5GHz", channel=36, client_mac="AA-BB-CC-DD-EE-01",
        ssid="EH-STAFF", rssi_dbm=-58, observed_ts=100.0,
    )
    obs2 = normalize_wireless_observation(
        source_kind="CONTROLLER_API", controller="eh-wlc1", source_ref="api:/clients/2",
        ap_name="eh-ap-3f-02", band="5GHz", channel=149, client_mac="aa:bb:cc:dd:ee:01",
        ssid="EH-STAFF", rssi_dbm=-62, observed_ts=130.0,
    )
    assert obs1["client_mac"] == "aa:bb:cc:dd:ee:01"
    events = detect_roaming_events([obs1], [obs2])
    assert len(events) == 1
    assert events[0]["from_ap"] == "eh-ap-2f-01"
    assert events[0]["to_ap"] == "eh-ap-3f-02"
    assert events[0]["from_source_ref"] == "api:/clients/1"
    assert events[0]["to_source_ref"] == "api:/clients/2"
