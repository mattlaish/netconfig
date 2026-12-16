"""Confirmation, hysteresis and recovery are based on saved, continuous evidence."""

import json
import time

import pytest

from test_web_ux import console as console_fixture
from test_sensor_channels_ping import setup
from netconfig import icmp
from netconfig.monitor_schedule import MonitorSchedule
from netconfig.sensor_channels import evaluate, validate_limits
from netconfig.channel_conditions import advance

console = console_fixture
DEFS = [{"id": "value", "label": "Value", "type": "number", "unit": "%", "required": True}]


def step(value, at, limits, previous=None, max_gap=180):
    values, raw, _ = evaluate(DEFS, {"value": value}, limits)
    return advance(DEFS, values, limits, raw, previous, at, max_gap)


def test_short_breach_does_not_trigger_and_sustained_breach_does():
    limits = {"value": {"warning_above": 80, "trigger_seconds": 30}}
    state = step(50, 0, limits)
    assert state["states"]["value"] == "OK"
    state = step(90, 10, limits, state)
    assert state["states"]["value"] == "OK"
    assert state["pending"]["value"]["status"] == "WARNING"
    state = step(50, 20, limits, state)
    assert not state["pending"]
    state = step(90, 30, limits, state)
    state = step(90, 59, limits, state)
    assert state["states"]["value"] == "OK"
    state = step(90, 60, limits, state)
    assert state["states"]["value"] == "WARNING" and not state["pending"]


def test_first_bad_and_first_healthy_confirmations_do_not_invent_baselines():
    limits = {"value": {"critical_above": 80, "trigger_seconds": 30, "recovery_seconds": 20}}
    first = step(90, 10, limits)
    assert first["states"]["value"] == "UNKNOWN"
    assert step(90, 40, limits, first)["states"]["value"] == "CRITICAL"
    first = step(10, 10, limits)
    assert first["states"]["value"] == "UNKNOWN"
    assert step(10, 30, limits, first)["states"]["value"] == "OK"


def test_numeric_hysteresis_uses_independent_upper_and_lower_latches():
    limits = {"value": {"warning_above": 80, "critical_above": 100, "hysteresis": 10}}
    state = step(110, 0, limits)
    state = step(95, 10, limits, state)
    assert state["raw_states"]["value"] == "WARNING"
    assert state["states"]["value"] == "CRITICAL"
    state = step(90, 20, limits, state)
    assert state["states"]["value"] == "WARNING"
    state = step(75, 30, limits, state)
    assert state["raw_states"]["value"] == "OK" and state["states"]["value"] == "WARNING"
    assert step(70, 40, limits, state)["states"]["value"] == "OK"
    low = {"value": {"critical_below": 20, "hysteresis": 5}}
    state = step(10, 0, low)
    assert step(24, 10, low, state)["states"]["value"] == "CRITICAL"
    assert step(25, 10, low, state)["states"]["value"] == "OK"


def test_unknown_interrupts_trigger_and_does_not_clear_a_recovery_latch():
    limits = {"value": {"critical_above": 80, "trigger_seconds": 30, "recovery_seconds": 20}}
    state = step(90, 0, limits)
    state = step(None, 20, limits, state)
    assert state["states"]["value"] == "UNKNOWN" and not state["pending"]
    state = step(90, 30, limits, state)
    assert state["pending"]["value"]["since"] == 30
    state = step(90, 60, limits, state)
    assert state["states"]["value"] == "CRITICAL"
    state = step(10, 70, limits, state)
    state = step(None, 80, limits, state)
    state = step(10, 90, limits, state)
    assert state["states"]["value"] == "CRITICAL"
    assert state["pending"]["value"]["since"] == 90
    assert step(10, 110, limits, state)["states"]["value"] == "OK"


def test_gap_clock_jump_and_duplicate_timestamp_do_not_mature_a_timer():
    limits = {"value": {"critical_above": 80, "trigger_seconds": 30}}
    state = step(90, 0, limits, max_gap=20)
    state = step(90, 40, limits, state, max_gap=20)
    assert state["states"]["value"] == "UNKNOWN" and state["pending"]["value"]["since"] == 40
    duplicate = step(90, 40, limits, state, max_gap=20)
    assert duplicate["pending"]["value"]["samples"] == 1
    assert step(90, 50, limits, duplicate, max_gap=20)["states"]["value"] == "UNKNOWN"
    # A large forward wall-clock correction cannot count missing observations.
    assert step(90, 10000, limits, state, max_gap=20)["pending"]["value"]["since"] == 10000


@pytest.mark.parametrize(
    "rules",
    [
        {"trigger_seconds": -1},
        {"trigger_seconds": 86401},
        {"recovery_seconds": True},
        {"recovery_seconds": float("inf")},
        {"hysteresis": -1},
        {"warning_below": 20, "warning_above": 30, "hysteresis": 5},
        {"warning_above": 20, "critical_above": 10},
    ],
)
def test_invalid_confirmation_policies_are_rejected(rules):
    with pytest.raises(ValueError):
        validate_limits(DEFS, {"value": rules})


def test_boolean_lookup_supports_confirmation_but_no_numeric_limits():
    defs = [
        {
            "id": "ready",
            "label": "Ready",
            "type": "boolean",
            "required": True,
            "lookup": {"true": "OK", "false": "CRITICAL"},
        }
    ]
    rules = {"ready": {"trigger_seconds": 20}}
    vals, raw, _ = evaluate(defs, {"ready": False}, rules)
    first = advance(defs, vals, rules, raw, None, 0, 30)
    assert first["states"]["ready"] == "UNKNOWN"
    assert advance(defs, vals, rules, raw, first, 20, 30)["states"]["ready"] == "CRITICAL"
    with pytest.raises(ValueError):
        validate_limits(defs, {"ready": {"hysteresis": 1}})


def test_confirmed_state_drives_real_alert_open_and_recovery(console, monkeypatch):
    m = setup(console)
    clock = [time.time()]
    monkeypatch.setattr("netconfig.sensor_channels.time.time", lambda: clock[0])
    base = clock[0]
    collected = []

    def collect(seconds, value):
        collected.append(seconds)
        clock[0] = base + seconds
        # Build one internally consistent synthetic Ping observation. Preserve
        # the original timing, alert and recovery assertions below.
        output = "\n".join(
            [f"Reply from 192.0.2.1: bytes=32 time={value}ms TTL=128"] * 4
            + ["Packets: Sent = 4, Received = 4, Lost = 0 (0% loss),",
               f"Minimum = {value}ms, Maximum = {value}ms, Average = {value}ms"]
        )
        row = icmp.parse_output(output, 0, 4)
        MonitorSchedule(m, 60)._save(m.ping.jobs()[0], [row])
        return m.channels.for_device("router")

    item = collect(0, 5)
    m.channels.save_policy(
        item["id"],
        item["revision"],
        "latency",
        {"latency": {"warning_above": 10, "hysteresis": 2, "trigger_seconds": 30, "recovery_seconds": 20}},
        "tester",
    )
    assert collect(1, 5)["status"] == "UNKNOWN"
    assert collect(21, 5)["status"] == "OK"
    assert collect(30, 20)["status"] == "OK"
    assert collect(50, 5)["status"] == "OK"
    assert not m.db.list_operational_alerts(state="OPEN")
    assert collect(60, 20)["status"] == "OK"
    assert collect(89, 20)["status"] == "OK"
    assert collect(90, 20)["status"] == "WARNING"
    alerts = m.db.list_operational_alerts(state="OPEN")
    assert len(alerts) == 1
    item = collect(95, 9)
    assert item["status"] == "WARNING" and "margin not yet reached" in item["message"]
    assert collect(100, 8)["status"] == "WARNING"
    assert collect(119, 8)["status"] == "WARNING"
    assert collect(120, 8)["status"] == "OK"
    assert not m.db.list_operational_alerts(state="OPEN")
    assert m.db.get_operational_alert(alerts[0]["id"])["resolved_by"] == "sensor-recovery"
    assert m.db.conn.execute("SELECT COUNT(*) FROM channel_conditions").fetchone()[0] == 1
    history = m.channels.history(item["id"])
    assert len(history["samples"]) == len(collected)
    assert any(s["pending"] for s in history["samples"])
    assert all("raw_states" in s and "policy_revision" in s for s in history["samples"])


def test_restart_keeps_confirmation_without_a_history_scan(console):
    from netconfig.manager import Manager

    m = setup(console)
    now = time.time() - 100
    kwargs = dict(
        sensor_type="test.load",
        device="router",
        resource="load",
        definitions=DEFS,
        primary="value",
        default_limits={"value": {"critical_above": 80, "trigger_seconds": 30}},
        context_key="host-and-job",
        source_key="same-controller",
    )
    m.channels.record(**kwargs, values={"value": 90}, observed_at=now)
    other = Manager(str(m.paths.home))
    try:
        result = other.channels.record(**kwargs, values={"value": 90}, observed_at=now + 30)
        assert result["status"] == "CRITICAL"
        assert other.db.conn.execute("SELECT COUNT(*) FROM channel_conditions").fetchone()[0] == 1
    finally:
        other.close()


def test_source_target_and_policy_changes_restart_confirmation(console):
    m = setup(console)
    now = time.time() - 100
    kwargs = dict(
        sensor_type="test.load",
        device="router",
        resource="load",
        definitions=DEFS,
        primary="value",
        default_limits={"value": {"critical_above": 80, "trigger_seconds": 30}},
    )
    m.channels.record(**kwargs, values={"value": 90}, observed_at=now, context_key="A", source_key="node-A")
    assert (
        m.channels.record(
            **kwargs, values={"value": 90}, observed_at=now + 30, context_key="B", source_key="node-A"
        )["status"]
        == "UNKNOWN"
    )
    assert (
        m.channels.record(
            **kwargs, values={"value": 90}, observed_at=now + 60, context_key="B", source_key="node-B"
        )["status"]
        == "UNKNOWN"
    )
    item = m.channels.for_device("router", "test.load", "load")
    m.channels.save_policy(item["id"], item["revision"], "value", kwargs["default_limits"], "tester")
    assert not m.channels.get(item["id"])["evaluation"]
    assert (
        m.channels.record(
            **kwargs, values={"value": 90}, observed_at=now + 90, context_key="B", source_key="node-B"
        )["status"]
        == "UNKNOWN"
    )


def test_web_and_api_save_confirmation_times_and_enforce_revision(console):
    from netconfig.apitokens import ApiTokens
    from test_sensor_channels_ping import save

    m = setup(console)
    item = save(m)
    token = console.session()
    form = {
        "csrf": "ux-csrf",
        "id": item["id"],
        "revision": item["revision"],
        "primary": "latency",
        "latency.warning_above": "100",
        "latency.hysteresis": "10",
        "latency.trigger_seconds": "30",
        "latency.recovery_seconds": "60",
        "reachable.trigger_seconds": "20",
    }
    assert console.request("POST", "/channel-policy", form, token)[0] == 303
    item = m.channels.get(item["id"])
    assert item["limits"]["latency"]["trigger_seconds"] == 30
    assert item["limits"]["reachable"]["trigger_seconds"] == 20
    assert console.request("POST", "/channel-policy", form, token)[0] == 409
    status, _, page = console.request("GET", "/sensor-channels?id=" + item["id"], token=token)
    assert status == 200 and "Confirm alerts and recovery" in page and "Confirmed health" in page
    writer = ApiTokens(m.db.conn).create(
        "condition-editor", {"analytics:write"}, created_by="test", role="admin"
    )[1]
    request = {
        "revision": item["revision"],
        "primary": "latency",
        "limits": json.dumps(
            {
                "latency": {
                    "critical_above": 100,
                    "trigger_seconds": 12.5,
                    "recovery_seconds": 30,
                    "hysteresis": 5,
                }
            }
        ),
    }
    status, _, body = console.request(
        "POST",
        "/api/v1/sensor-channels/" + item["id"] + "/policy",
        request,
        headers={"Authorization": "Bearer " + writer},
    )
    assert status == 200 and json.loads(body)["limits"]["latency"]["trigger_seconds"] == 12.5


def test_pause_clears_confirmation_without_inventing_samples(console):
    from test_sensor_channels_ping import save

    m = setup(console)
    item = save(m)
    before = len(m.channels.history(item["id"])["samples"])
    assert m.db.conn.execute("SELECT COUNT(*) FROM channel_conditions").fetchone()[0] == 1
    m.ping.configure("router", enabled=False)
    assert m.db.conn.execute("SELECT COUNT(*) FROM channel_conditions").fetchone()[0] == 0
    assert len(m.channels.history(item["id"])["samples"]) == before


def test_missing_or_expired_good_baseline_is_not_reported_healthy_during_pending_fault():
    limits = {"value": {"critical_above": 80, "trigger_seconds": 30}}
    healthy = step(10, 0, limits)
    gap = step(90, 200, limits, healthy, max_gap=180)
    assert gap["states"]["value"] == "UNKNOWN"
    assert gap["pending"]["value"]["since"] == 200
    unknown = step(None, 10, limits, healthy)
    pending = step(90, 20, limits, unknown)
    assert pending["states"]["value"] == "UNKNOWN"
    assert step(90, 50, limits, pending)["states"]["value"] == "CRITICAL"


def test_unconfirmed_spike_cannot_latch_hysteresis_and_later_trigger_below_the_limit():
    limits = {"value": {"warning_above": 100, "hysteresis": 10, "trigger_seconds": 30}}
    good = step(80, 0, limits)
    pending = step(110, 10, limits, good)
    assert pending["states"]["value"] == "OK"
    back = step(95, 40, limits, pending)
    assert back["states"]["value"] == "OK" and not back["pending"]
    fresh = step(110, 50, limits, back)
    assert fresh["pending"]["value"]["since"] == 50


def test_recovery_must_stay_inside_the_safe_margin_for_the_full_confirmation():
    limits = {"value": {"warning_above": 100, "hysteresis": 10, "recovery_seconds": 30}}
    bad = step(110, 0, limits)
    pending = step(90, 10, limits, bad)
    assert pending["states"]["value"] == "WARNING"
    back = step(95, 30, limits, pending)
    assert back["states"]["value"] == "WARNING" and not back["pending"]
    again = step(90, 40, limits, back)
    assert again["pending"]["value"]["since"] == 40
    assert step(90, 70, limits, again)["states"]["value"] == "OK"


def test_unconfirmed_critical_spike_does_not_latch_a_warning_channel_as_critical():
    limits = {"value": {"warning_above": 80, "critical_above": 100, "hysteresis": 10, "trigger_seconds": 30}}
    state = step(90, 0, limits)
    state = step(90, 30, limits, state)
    assert state["states"]["value"] == "WARNING"
    pending = step(110, 40, limits, state)
    assert pending["states"]["value"] == "WARNING"
    back = step(95, 70, limits, pending)
    assert back["states"]["value"] == "WARNING" and not back["pending"]
