"""PARITY-01: probes, bundled history, canonical alerts and real HTTP controls."""

import json
import time
from unittest.mock import Mock

import pytest

from test_web_ux import console as console_fixture, _device
from netconfig import icmp, monitor
from netconfig.monitor_schedule import MonitorSchedule
from netconfig.sensor_channels import evaluate
from netconfig.history_rollup import retire_batch, read_daily
from netconfig.cli import build_parser

console = console_fixture

LINUX = """64 bytes from 192.0.2.1: icmp_seq=1 ttl=64 time=2.0 ms
64 bytes from 192.0.2.1: icmp_seq=2 ttl=64 time=4.0 ms
4 packets transmitted, 2 received, 50% packet loss, time 600ms
rtt min/avg/max/mdev = 2.000/3.000/4.000/1.000 ms"""
DOWN = "4 packets transmitted, 0 received, 100% packet loss, time 600ms"
WIN = """Reply from 192.0.2.1: bytes=32 time=2ms TTL=128
Reply from 192.0.2.1: bytes=32 time=4ms TTL=128
Packets: Sent = 4, Received = 4, Lost = 0 (0% loss),
Minimum = 2ms, Maximum = 4ms, Average = 3ms"""


def setup(console):
    m = console.m
    m.settings["optional_icmp_checks"] = True
    _device(m, "router", "192.0.2.1")
    m.ping.configure("router", enabled=True)
    return m


def save(m, text=WIN, code=0):
    job = m.ping.jobs()[0]
    scheduler = MonitorSchedule(m, 60)
    scheduler._save(job, [icmp.parse_output(text, code, 4)])
    return m.channels.for_device("router")


@pytest.mark.parametrize(
    "target",
    [
        "-c10",
        "0.0.0.0",
        "224.0.0.1",
        "255.255.255.255",
        "::",
        "ff02::1",
        "x;whoami",
        "host\nthing",
        "ftp://example.com",
    ],
)
def test_invalid_ping_destinations_are_rejected(target):
    with pytest.raises(ValueError):
        icmp.target_host(target)


def test_ping_url_ipv4_ipv6_and_no_shell(monkeypatch):
    assert icmp.target_host("https://example.com:8443/app") == "example.com"
    assert icmp.target_host("[::1]") == "::1"
    monkeypatch.setattr(icmp.shutil, "which", lambda name: "ping")
    result = Mock(stdout=WIN.encode(), returncode=0)
    run = Mock(return_value=result)
    monkeypatch.setattr(icmp.subprocess, "run", run)
    value = icmp.check("https://example.com/app")
    assert value["values"]["latency"] == 3
    args, kw = run.call_args
    assert args[0][-1] == "example.com" and not kw.get("shell")
    assert kw["timeout"] <= 13


def test_ping_check_accepts_ipv6_destination_without_shell(monkeypatch):
    monkeypatch.setattr(icmp.shutil, "which", lambda name: "ping")
    run = Mock(return_value=Mock(stdout=WIN.encode(), returncode=0))
    monkeypatch.setattr(icmp.subprocess, "run", run)
    result = icmp.check("2001:db8::25", count=4)
    assert result["status"] == "up"
    argv, options = run.call_args
    assert argv[0][-1] == "2001:db8::25"
    assert "-c" in argv[0] and "--" in argv[0]
    assert options.get("shell") is not True


def test_loss_jitter_and_total_loss_are_real_values():
    row = icmp.parse_output(LINUX, 1, 4)
    assert row["values"]["jitter"] == 2
    assert row["values"]["loss"] == 50
    assert evaluate(icmp.DEFINITIONS, row["values"], icmp.DEFAULT_LIMITS)[2] == "WARNING"
    row = icmp.parse_output(DOWN, 1, 4)
    assert row["values"]["reachable"] is False and row["values"]["latency"] is None
    assert evaluate(icmp.DEFINITIONS, row["values"], icmp.DEFAULT_LIMITS)[2] == "CRITICAL"


@pytest.mark.parametrize(
    "text,code",
    [
        (LINUX, 2),
        ("Operation not permitted", 2),
        ("garbage", 0),
        ("4 packets transmitted, 5 received", 0),
        ("2 packets transmitted, 0 received", 1),
    ],
)
def test_execution_or_parse_failures_are_unknown_not_down(text, code):
    row = icmp.parse_output(text, code, 4)
    assert row["status"] == "unknown" and all(v is None for v in row["values"].values())


def test_missing_binary_does_not_create_false_down(monkeypatch):
    monkeypatch.setattr(icmp.shutil, "which", lambda name: None)
    assert icmp.check("192.0.2.1")["status"] == "unknown"


def test_one_check_one_bundle_and_one_canonical_sensor_not_inventory_wide(console):
    m = setup(console)
    _device(m, "unrelated", "192.0.2.2")
    item = save(m)
    assert item["values"]["jitter"] == 2 and item["status"] == "OK"
    assert len(item["channels"]) == 10
    assert m.db.conn.execute("SELECT COUNT(*) FROM sensor_channel_samples").fetchone()[0] == 1
    assert m.db.conn.execute("SELECT COUNT(*) FROM sensor_observations").fetchone()[0] == 1
    assert len(m.sensors.list()) == 1
    assert m.ping.current("router")["state"] == "up"
    assert monitor.saved_availability(m, m.inv.get("router"), time.time())["up"] == 1
    assert not m.sensors.list(device="unrelated")


def test_limits_primary_revision_and_live_status_apply_on_next_check(console):
    m = setup(console)
    item = save(m)
    m.channels.save_policy(item["id"], item["revision"], "loss", {"latency": {"critical_above": 2}}, "tester")
    assert m.ping.current("router")["state"] == "unknown"
    with pytest.raises(ValueError, match="Reload"):
        m.channels.save_policy(item["id"], item["revision"], "loss", {}, "tester")
    save(m)
    current = m.channels.get(item["id"])
    assert current["status"] == "CRITICAL" and current["primary_channel"] == "loss"
    sensor = m.sensors.list()[0]
    assert sensor["status"] == "CRITICAL" and sensor["unit"] == "%"
    assert m.alert_lifecycle.list()


def test_off_discards_inflight_result_and_stops_alert_delivery(console, monkeypatch):
    m = setup(console)
    save(m, DOWN, 1)
    assert m.alert_lifecycle.list()
    old = m.ping.jobs()[0]
    m.settings["optional_icmp_checks"] = False
    m.ping.pause()
    scheduler = MonitorSchedule(m, 60)
    scheduler._save(old, [icmp.parse_output(WIN, 0, 4)])
    assert len(m.channels.history(m.channels.for_device("router")["id"])["samples"]) == 1
    assert not m.alert_lifecycle.reconcile_sensor_conditions()
    m.settings["operational_notifications_enabled"] = True
    send = Mock()
    monkeypatch.setattr("netconfig.operational_alerts.mailer.send_mail", send)
    m.alert_lifecycle.process_notifications()
    assert not send.called
    assert m.ping.current("router")["state"] == "paused"
    with pytest.raises(ValueError, match="off"):
        m.ping.configure("router", enabled=True)


def test_freshness_target_change_and_disabled_device_never_stay_up(console):
    m = setup(console)
    item = save(m)
    assert m.ping.current("router", item["observed_at"] + 181)["state"] == "unknown"
    _device(m, "router", "192.0.2.2")
    assert m.ping.current("router")["state"] == "unknown"
    _device(m, "router", "192.0.2.2", enabled=False)
    assert m.ping.current("router")["state"] == "paused"


def test_daily_rollup_keeps_channel_averages_and_retires_raw_atomically(console):
    m = setup(console)
    now = time.time()
    for days, latency in ((31, 99), (8, 10), (8, 20)):
        m.channels.record(
            sensor_type="network.ping",
            device="router",
            resource="old" if days == 31 else "icmp",
            definitions=icmp.DEFINITIONS,
            values={**icmp.parse_output(WIN, 0, 4)["values"], "latency": latency},
            primary="latency",
            observed_at=now - days * 86400,
        )
    conn = m.db.conn
    conn.execute("BEGIN IMMEDIATE")
    assert retire_batch(conn, "sensor_channel_samples", now=now) == 3
    conn.commit()
    rows = read_daily(conn, "sensor_channel_samples", now=now)
    assert len(rows) == 1
    assert rows[0]["metrics"]["channel:latency"]["avg"] == 15
    assert not conn.execute("SELECT * FROM sensor_channel_samples").fetchall()


def test_history_rollup_failure_cannot_delete_raw(console, monkeypatch):
    m = setup(console)
    m.channels.record(
        sensor_type="network.ping",
        device="router",
        resource="icmp",
        definitions=icmp.DEFINITIONS,
        values=icmp.parse_output(WIN, 0, 4)["values"],
        primary="latency",
        observed_at=time.time() - 8 * 86400,
    )

    def broken(*a, **k):
        raise ValueError("forced")

    monkeypatch.setattr("netconfig.history_rollup.summarize_rows", broken)
    with pytest.raises(ValueError):
        from netconfig.site_collectors import atomic

        with atomic(m):
            retire_batch(m.db.conn, "sensor_channel_samples")
    assert m.db.conn.execute("SELECT COUNT(*) FROM sensor_channel_samples").fetchone()[0] == 1


def test_web_settings_saved_results_limits_and_viewer_permissions(console):
    m = setup(console)
    token = console.session()
    form = {
        "csrf": "ux-csrf",
        "device": "router",
        "action": "save",
        "enabled": "1",
        "packets": "4",
        "interval": "10",
    }
    assert console.request("POST", "/ping-action", form, token)[0] == 303
    item = save(m)
    status, _, page = console.request("GET", "/device?name=router", token=token)
    assert status == 200 and "Check Ping now" in page and "data-channel-live" in page
    assert "Packet loss / down at check" in page and "<title>Average delay:" in page
    status, _, page = console.request("GET", "/sensor-channels?id=" + item["id"], token=token)
    assert status == 200 and "Save channel settings" in page
    viewer = console.session("viewer", "viewer")
    assert console.request("POST", "/ping-action", form, viewer)[0] == 403
    form.pop("csrf")
    assert console.request("POST", "/ping-action", form, token)[0] == 403
    status, _, page = console.request("GET", "/sensor-channels?id=" + item["id"], token=viewer)
    assert status == 200 and "Save channel settings" not in page


def test_cli_parser_uses_same_service_and_no_arbitrary_targets():
    args = build_parser().parse_args(["ping", "configure", "router", "--enabled", "on", "--interval", "60"])
    assert args.device == "router" and args.packets == 4
    assert build_parser().parse_args(["ping", "status", "router"]).action == "status"


def test_nonfinite_channel_limits_and_wrong_types_rejected():
    with pytest.raises(ValueError):
        evaluate(icmp.DEFINITIONS, {"latency": "2"}, {})
    with pytest.raises(ValueError):
        evaluate(icmp.DEFINITIONS, {}, {"latency": {"critical_above": float("nan")}})
    with pytest.raises(ValueError):
        evaluate(icmp.DEFINITIONS, {}, {"latency": {"critical_above": 1, "warning_above": 2}})


def test_rename_preserves_bundle_history_and_current_sensor(console):
    m = setup(console)
    item = save(m, DOWN, 1)
    before = m.alert_lifecycle.list()
    m.inv.rename("router", "renamed")
    assert m.channels.for_device("renamed")["id"] == item["id"]
    assert m.ping.config("renamed")["enabled"]
    assert len(m.channels.history(item["id"])["samples"]) == 1
    assert not m.sensors.list(device="router")
    job = m.ping.jobs()[0]
    MonitorSchedule(m, 60)._save(job, [icmp.parse_output(DOWN, 1, 4)])
    assert len(m.sensors.list(device="renamed")) == 1
    assert len(m.alert_lifecycle.list()) == len(before)
    assert m.alert_lifecycle.list()[0]["device"] == "renamed"


def test_passive_fragment_does_not_keep_idle_session_alive(console):
    import netconfig.web as web

    m = setup(console)
    save(m)
    token = console.session()
    web._SESSIONS[token]["absolute_expires"] = time.time() + 43200
    # Use a managed session rather than the legacy fixture shortcut.
    assert console.request("GET", "/device?name=router", token=token)[0] == 200
    web._SESSIONS[token]["last_seen"] = time.time() - 10
    before = web._SESSIONS[token]["last_seen"]
    status, headers, _ = console.request("GET", "/ping-fragment?name=router", token=token)
    assert status == 200 and headers["Cache-Control"] == "no-store"
    assert web._SESSIONS[token]["last_seen"] == before
    web._SESSIONS[token]["last_seen"] = time.time() - 1801
    assert console.request("GET", "/ping-fragment?name=router", token=token)[0] == 303


def test_api_reads_are_saved_only_and_policy_requires_admin_write(console, monkeypatch):
    from netconfig.apitokens import ApiTokens

    m = setup(console)
    item = save(m)
    reader = ApiTokens(m.db.conn).create(
        "channels-read", {"analytics:read"}, created_by="test", role="viewer"
    )[1]
    writer = ApiTokens(m.db.conn).create(
        "channels-write", {"analytics:write"}, created_by="test", role="admin"
    )[1]
    monkeypatch.setattr(icmp, "check", lambda *a, **k: pytest.fail("GET must not contact the device"))
    hdr = {"Authorization": "Bearer " + reader}
    status, _, body = console.request("GET", "/api/v1/sensor-channels?device=router", headers=hdr)
    assert status == 200 and json.loads(body)["items"][0]["values"]["loss"] == 0
    status, _, body = console.request(
        "GET", "/api/v1/sensor-channels/" + item["id"] + "/history", headers=hdr
    )
    assert status == 200 and len(json.loads(body)["samples"]) == 1
    policy = {
        "revision": item["revision"],
        "primary": "loss",
        "limits": json.dumps({"loss": {"warning_above": 1}}),
    }
    assert (
        console.request("POST", "/api/v1/sensor-channels/" + item["id"] + "/policy", policy, headers=hdr)[0]
        == 403
    )
    assert (
        console.request(
            "POST",
            "/api/v1/sensor-channels/" + item["id"] + "/policy",
            policy,
            headers={"Authorization": "Bearer " + writer},
        )[0]
        == 200
    )
    m.settings["optional_icmp_checks"] = False
    setup_form = {"device": "router", "enabled": "true"}
    assert (
        console.request(
            "POST", "/api/v1/ping-settings", setup_form, headers={"Authorization": "Bearer " + writer}
        )[0]
        == 400
    )


def test_ping_schedule_runs_with_legacy_checks_off_and_uses_own_interval(console):
    from test_monitor_schedule import Process

    class PingProcess(Process):
        def result(self):
            return [icmp.parse_output(WIN, 0, 4)]

    m = setup(console)
    m.settings["monitor_poll_interval"] = 0
    m.ping.configure("router", enabled=True, interval_seconds=10)
    now = [0]
    scheduler = MonitorSchedule(m, 60, clock=lambda: now[0], process_factory=PingProcess)
    try:
        scheduler.tick(legacy=False)
        key = next(iter(scheduler.active))
        assert scheduler.due[key] == 10
        scheduler.active[key][1].finished = True
        now[0] = 2
        scheduler.tick(legacy=False)
        assert m.ping.current("router")["state"] == "up"
        m.settings["optional_icmp_checks"] = False
        scheduler.tick(legacy=False)
        assert not scheduler.active and not scheduler.due
    finally:
        scheduler.close()


def test_real_loopback_worker_normalizes_and_saves_one_check(console):
    import shutil

    if not shutil.which("ping"):
        pytest.skip("Local ping utility is unavailable")
    m = setup(console)
    _device(m, "router", "127.0.0.1")
    m.ping.configure("router", enabled=True, packets=2)
    result = m.ping.run_now("router")
    assert result["state"] == "up"
    assert result["item"]["values"]["sent"] == 2
    assert result["item"]["observer"] == m.cluster_node_id
    assert len(m.channels.history(result["item"]["id"])["samples"]) == 1


def test_failed_history_insert_rolls_back_current_result_and_reports_problem(console):
    import sqlite3
    m = setup(console)
    previous=save(m)
    m.db.conn.execute(
        "CREATE TRIGGER fail_channel_history BEFORE INSERT ON sensor_channel_samples BEGIN SELECT RAISE(FAIL,'fixture'); END"
    )
    m.db.conn.commit()
    with pytest.raises(sqlite3.IntegrityError,match='fixture'):
        save(m,DOWN,1)
    assert m.channels.for_device('router')['observed_at']==previous['observed_at']
    assert m.ping.current('router')['state']=='up'
    assert len(m.channels.history(previous['id'])['samples'])==1
    assert not m.db.conn.strict_site_projection


def test_current_snapshot_survives_low_space_without_bundled_history(console, monkeypatch):
    m = setup(console)
    monkeypatch.setattr("netconfig.monitor_persistence.history_space_available", lambda conn: False)
    item = save(m)
    assert item["status"] == "OK" and "2 GiB" in item["message"]
    assert not m.channels.history(item["id"])["samples"]
    row=m.db.latest_monitor_results('router',[('ping','icmp')])[('ping','icmp')]
    assert row['history_paused'] and row['gap_skipped']==1


def test_rebuild_and_runtime_retire_the_same_history_kinds():
    import importlib.util
    from pathlib import Path
    from netconfig.history_policy import CORE_HISTORY

    spec = importlib.util.spec_from_file_location(
        "ping_rebuild", Path(__file__).resolve().parents[1] / "opt/netconfig/rebuild_history.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.HISTORY == {name: stamp for name, stamp, _keys in CORE_HISTORY}


def test_general_check_now_uses_ping_on_network_device_without_snmp(console, monkeypatch):
    from netconfig.collection_operations import CollectionOperations

    m = setup(console)
    item = save(m)
    monkeypatch.setattr(m.ping, "run_now", lambda device: {"state": "up", "item": item})
    monkeypatch.setattr(
        m, "snmp_poll", lambda *a, **k: pytest.fail("Ping-only device must not fall back to SNMP")
    )
    service = CollectionOperations(m)
    try:
        ok, message = service._one("check", "router", "tester")
        assert ok and "Average delay" in message
    finally:
        service.close()


def test_legacy_sensor_api_uses_the_same_ping_freshness_rule(console):
    from netconfig.apitokens import ApiTokens

    m = setup(console)
    save(m)
    m.db.conn.execute("UPDATE channel_sensors SET observed_at=?", (time.time() - 181,))
    m.db.conn.commit()
    token = ApiTokens(m.db.conn).create(
        "freshness-reader", {"analytics:read"}, created_by="test", role="viewer"
    )[1]
    status, _, body = console.request(
        "GET",
        "/api/v1/sensors?type=network.ping&status=UNKNOWN",
        headers={"Authorization": "Bearer " + token},
    )
    items = json.loads(body)
    assert status == 200 and len(items) == 1
    assert items[0]["status"] == "UNKNOWN" and items[0]["last_status"] == "OK"
    assert m.sensors.list(sensor_type="network.ping", status="OK") == []
