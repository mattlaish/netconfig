"""Counter precision, reset safety, typed interface state and operator workflow."""

import json
import time

import pytest

from test_web_ux import console as console_fixture, _device
from netconfig.interface_counters import derive, integer, MOD32
from netconfig.interface_channels import context
from netconfig.apitokens import ApiTokens

console = console_fixture


def row(**kw):
    data = dict(
        ifindex="1",
        descr="uplink",
        name="Gi1",
        phys="00:11:22:33:44:55",
        admin="up",
        oper="up",
        speed=100_000_000,
        in_octets=1000,
        out_octets=2000,
        in_hc_octets=1000,
        out_hc_octets=2000,
        in_errors=10,
        out_errors=20,
        in_discards=5,
        out_discards=6,
        discontinuity=0,
        uptime_ticks=100000,
    )
    data.update(kw)
    return data


def setup(console):
    m = console.m
    _device(m, "sw", "192.0.2.1", snmp_version="v2c")
    m.inv.set_facts("sw", reachable=True, sysobjectid="1.3.6.1.4.1.9")
    return m


def save(m, data, at, name="sw"):
    m.inv.set_interfaces(name, data, observed_at=at, source_identity=context(m.inv.get(name)))
    m._refresh_sensors_and_bridge_events(name)


def count(m, table):
    return m.db.conn.execute("SELECT COUNT(*) FROM " + table).fetchone()[0]


def test_counter64_is_exact_above_signed_range():
    start = (1 << 63) + 1234567
    a = derive(row(in_hc_octets=start), None, 100)
    b = derive(row(in_hc_octets=start + 250), a, 102)
    assert a["counters"]["in_octets"] == str(start)
    assert b["rates"]["in_octets"] == 1000


@pytest.mark.parametrize("value", [None, True, -1, 1 << 64, "1.5", float("nan"), float(1 << 63)])
def test_invalid_counter_never_becomes_zero(value):
    assert integer(value) is None


def test_proven_single_counter32_wrap_and_ambiguous_long_interval():
    data = row(in_hc_octets=None, out_hc_octets=None, in_octets=MOD32 - 100)
    a = derive(data, None, 100)
    b = derive(row(in_hc_octets=None, out_hc_octets=None, in_octets=100, uptime_ticks=100100), a, 101)
    assert b["rates"]["in_octets"] == 1600
    c = derive(
        row(in_hc_octets=None, out_hc_octets=None, in_octets=100, uptime_ticks=101000, speed=1_000_000_000),
        a,
        160,
    )
    assert c["rates"]["in_octets"] is None


@pytest.mark.parametrize(
    "change",
    [
        {"uptime_ticks": 10},
        {"discontinuity": 20},
        {"name": "reused-port"},
        {"high_speed": 1000},
        {"in_hc_octets": 1},
    ],
)
def test_restarts_changes_and_counter_decrease_never_make_spikes(change):
    a = derive(row(in_hc_octets=5000), None, 100)
    b = (
        derive(row(in_hc_octets=6000, **{k: v for k, v in change.items() if k != "in_hc_octets"}), a, 110)
        if "in_hc_octets" not in change
        else derive(row(**change), a, 110)
    )
    assert b["rates"]["in_octets"] is None


def test_unproven_counter_decrease_does_not_assume_wrap():
    a = derive(row(in_hc_octets=None, in_octets=MOD32 - 100, discontinuity=None), None, 100)
    b = derive(row(in_hc_octets=None, in_octets=20, discontinuity=None), a, 101)
    assert b["rates"]["in_octets"] is None


def test_unsigned_precision_saved_without_integer_overflow_and_cache_dedup(console):
    m = setup(console)
    start = (1 << 63) + 999
    at = time.time() - 20
    save(m, [row(in_hc_octets=start)], at)
    save(m, [row(in_hc_octets=start + 1000, uptime_ticks=101000)], at + 10)
    port = m.inv.get_interfaces("sw")[0]
    assert port["counter_state"]["counters"]["in_octets"] == str(start + 1000)
    assert port["in_bps"] == 800
    item = m.channels.for_device("sw", "interface.status", "1")
    assert item["values"]["in_bps"] == 800
    assert len(m.sensors.list(device="sw", sensor_type="interface.status")) == 1
    assert count(m, "sensor_channel_samples") == 2

    def interface_observations():
        return m.db.conn.execute(
            "SELECT COUNT(*) FROM sensor_observations WHERE device='sw' AND source='interface_channels'"
        ).fetchone()[0]

    before = interface_observations()
    m._refresh_sensors_and_bridge_events("sw")
    assert interface_observations() == before
    assert count(m, "sensor_channel_samples") == 2
    m.inv.set_interfaces("sw", [row()], observed_at=at, source_identity=context(m.inv.get("sw")))
    assert m.inv.get_interfaces("sw")[0]["ts"] == at + 10


def test_old_error_totals_do_not_keep_alerting_and_new_errors_recover(console):
    m = setup(console)
    at = time.time() - 50
    save(m, [row()], at)
    item = m.channels.for_device("sw", "interface.status", "1")
    m.channels.save_policy(item["id"], item["revision"], "oper", {"in_errors_ps": {"warning_above": 0}}, "test")
    save(m, [row(in_hc_octets=2000, out_hc_octets=3000, uptime_ticks=101000)], at + 10)
    errors = m.sensors.list(device="sw", sensor_type="interface.errors")[0]
    assert errors["value"] == "30" and errors["status"] == "OK"
    assert not m.db.list_operational_alerts(state="OPEN")
    save(m, [row(in_errors=15, uptime_ticks=102000)], at + 20)
    alert = m.db.list_operational_alerts(state="OPEN")[0]
    assert alert["correlation_key"] == "sensor:interface.errors|sw|1"
    save(m, [row(in_errors=15, uptime_ticks=103000)], at + 30)
    assert m.db.get_operational_alert(alert["id"])["state"] == "RESOLVED"


def test_discard_increase_is_collected_typed_and_alerted(console):
    m = setup(console)
    at = time.time() - 20
    save(m, [row()], at)
    item = m.channels.for_device("sw", "interface.status", "1")
    m.channels.save_policy(item["id"], item["revision"], "oper", {"in_discards_ps": {"warning_above": 0}}, "test")
    save(m, [row(in_discards=8, uptime_ticks=101000)], at + 10)
    item = m.channels.for_device("sw", "interface.status", "1")
    assert item["values"]["in_discards_ps"] == pytest.approx(0.3)
    discards = m.sensors.list(device="sw", sensor_type="interface.discards")[0]
    assert discards["value"] == "14" and discards["status"] == "WARNING"


def test_channel_confirmation_is_not_overridden_by_legacy_utilization_threshold(console):
    m = setup(console)
    at = time.time() - 80
    save(m, [row()], at)
    save(m, [row(in_hc_octets=2000, uptime_ticks=101000)], at + 10)
    item = m.channels.for_device("sw", "interface.status", "1")
    m.channels.save_policy(
        item["id"],
        item["revision"],
        "in_bps",
        {"in_utilization": {"warning_above": 50, "trigger_seconds": 15}},
        "test",
    )
    save(m, [row(in_hc_octets=125002000, uptime_ticks=102000)], at + 20)
    assert not m.db.list_operational_alerts(state="OPEN")
    save(m, [row(in_hc_octets=375002000, uptime_ticks=104000)], at + 40)
    active = m.db.list_operational_alerts(state="OPEN")
    assert len(active) == 1 and active[0]["correlation_key"] == "sensor:interface.utilization|sw|1"


def test_failed_poll_invalidates_wait_and_cached_read_does_not_freshen(console):
    m = setup(console)
    at = time.time() - 10
    save(m, [row()], at)
    item = m.channels.for_device("sw", "interface.status", "1")
    m.inv.set_facts("sw", reachable=False, error="timeout")
    m._refresh_sensors_and_bridge_events("sw")
    assert m.channels.get(item["id"])["result_revision"] == ""
    assert m.sensors.list(device="sw", sensor_type="interface.status", status="UNKNOWN")
    m.inv.set_facts("sw", reachable=True)
    m._refresh_sensors_and_bridge_events("sw")
    assert m.interface_channels.current("sw", "interface.status", "1")["state"] == "unknown"
    assert count(m, "sensor_channel_samples") == 1


def test_rename_keeps_interface_bundle_and_active_alert(console):
    m = setup(console)
    now = time.time()
    save(m, [row()], now - 10)
    item = m.channels.for_device("sw", "interface.status", "1")
    m.channels.save_policy(item["id"], item["revision"], "oper", {**item["limits"], "oper": {}}, "test")
    save(m, [row(oper="down")], now - 5)
    alert = m.db.list_operational_alerts(state="OPEN")[0]
    m.inv.rename("sw", "renamed")
    assert m.channels.for_device("renamed", "interface.status", "1")["id"] == item["id"]
    assert m.inv.get_interfaces("renamed")[0]["counter_state"]
    assert m.db.get_operational_alert(alert["id"])["correlation_key"] == "sensor:interface.status|renamed|1"


def test_interface_web_api_and_fragment_are_saved_only_and_passive(console, monkeypatch):
    import netconfig.web as web

    m = setup(console)
    at = time.time() - 20
    save(m, [row()], at)
    save(m, [row(in_hc_octets=2000, uptime_ticks=101000)], at + 10)
    monkeypatch.setattr(
        "netconfig.manager._snmp.poll_interfaces", lambda *a, **kw: pytest.fail("GET must not poll")
    )
    token = console.session()
    status, _, body = console.request("GET", "/snmp?device=sw", token=token)
    assert status == 200 and "Interface monitoring" in body and "Channels, limits and history" in body
    sess = web._SESSIONS[token]
    sess["last_seen"] = time.time() - 10
    previous = sess["last_seen"]
    status, headers, body = console.request(
        "GET", "/interface-channel-fragment?device=sw&interface=1", token=token
    )
    assert status == 200 and headers["Cache-Control"] == "no-store" and sess["last_seen"] == previous
    item = m.channels.for_device("sw", "interface.status", "1")
    reader = ApiTokens(m.db.conn).create("reader", {"analytics:read"}, created_by="test", role="viewer")[1]
    status, _, body = console.request(
        "GET", "/api/v1/sensor-channels/" + item["id"], headers={"Authorization": "Bearer " + reader}
    )
    assert status == 200 and json.loads(body)["values"]["in_bps"] == 800


def test_postgres_ddl_uses_bigint_only_for_current_interface_fields():
    from netconfig.postgres_core import postgres_schema_statements

    ddl = next(s for s in postgres_schema_statements() if "CREATE TABLE IF NOT EXISTS interface_stats" in s)
    assert "speed BIGINT" in ddl and "in_octets BIGINT" in ddl
    counter = next(
        s for s in postgres_schema_statements() if "CREATE TABLE IF NOT EXISTS interface_counter_state" in s
    )
    assert "payload TEXT" in counter


def test_collector_keeps_high_capacity_and_discard_fields(monkeypatch):
    from netconfig import snmp

    calls = []

    def table(host, cols, **kw):
        calls.append(cols)
        return {
            "1": {
                snmp.IF[k]: v
                for k, v in {
                    "descr": b"uplink",
                    "in_hc_octets": (1 << 63) + 1,
                    "out_hc_octets": 42,
                    "high_speed": 10000,
                    "in_discards": 3,
                    "out_discards": 5,
                    "discontinuity": 22,
                }.items()
            }
        }

    monkeypatch.setattr(snmp, "walk_table", table)
    result = snmp.poll_interfaces("127.0.0.1")[0]
    assert result["in_hc_octets"] == (1 << 63) + 1 and result["in_discards"] == 3
    assert result["high_speed"] == 10000 and result["discontinuity"] == 22


def test_disable_enable_requires_new_observation_without_resurrecting_cached_up(console):
    m = setup(console)
    save(m, [row()], time.time() - 10)
    m.inv.upsert(name="sw", enabled=False)
    assert m.interface_channels.current("sw", "interface.status", "1")["state"] == "paused"
    m.inv.upsert(name="sw", enabled=True)
    m._refresh_sensors_and_bridge_events("sw")
    assert m.interface_channels.current("sw", "interface.status", "1")["state"] == "unknown"
    assert count(m, "sensor_channel_samples") == 1


def test_counter_storage_failure_rolls_back_snapshot(console, monkeypatch):
    m = setup(console)
    at = time.time() - 20
    save(m, [row()], at)
    original = m.inv._conn.execute

    def execute(sql, args=()):
        if sql.startswith("INSERT INTO interface_counter_state"):
            raise RuntimeError("simulated storage failure")
        return original(sql, args)

    monkeypatch.setattr(m.inv._conn, "execute", execute)
    with pytest.raises(RuntimeError):
        m.inv.set_interfaces("sw", [row(in_hc_octets=5000)], observed_at=at + 10)
    monkeypatch.setattr(m.inv._conn, "execute", original)
    port = m.inv.get_interfaces("sw")[0]
    assert port["ts"] == at and port["counter_state"]["counters"]["in_octets"] == "1000"


def test_legacy_signed_width_migration_and_current_schema_do_not_scan_history():
    import inspect
    from netconfig.postgres_core import PostgresDatabase

    source = inspect.getsource(PostgresDatabase._migrate_postgres)
    assert "interface_stats ALTER COLUMN" in source
    assert "sensor_observations ALTER" not in source


def test_historical_errors_are_neutral_in_table_and_discards_reach_health_card(console):
    m = setup(console)
    at = time.time() - 20
    save(m, [row()], at)
    item = m.channels.for_device("sw", "interface.status", "1")
    m.channels.save_policy(item["id"], item["revision"], "oper", {"in_discards_ps": {"warning_above": 0}}, "test")
    save(m, [row(in_discards=8, uptime_ticks=101000)], at + 10)
    status, _, body = console.request("GET", "/snmp?device=sw", token=console.session())
    assert status == 200 and "30 total" in body
    assert "interface(s) with measurement alerts" in body


def test_counter_rate_drops_missing_evidence_and_rebases_after_source_change():
    old = derive(row(), None, 100, source="old")
    new = derive(row(in_hc_octets=None, in_octets=None), old, 110, source="old")
    assert new["rates"]["in_octets"] is None and new["counters"]["in_octets"] is None
    changed = derive(row(in_hc_octets=5000), old, 110, source="new")
    assert changed["rates"]["in_octets"] is None


def test_counter_reset_restarts_link_confirmation_epoch(console):
    m = setup(console)
    at = time.time() - 100
    save(m, [row()], at)
    item = m.channels.for_device("sw", "interface.status", "1")
    m.channels.save_policy(item["id"], item["revision"], "oper", {"oper": {"trigger_seconds": 30}}, "test")
    save(m, [row(oper="down", uptime_ticks=101000)], at + 10)
    save(m, [row(oper="down", uptime_ticks=10)], at + 50)
    assert not m.db.list_operational_alerts(state="OPEN")
    save(m, [row(oper="down", uptime_ticks=4010)], at + 90)
    assert len(m.db.list_operational_alerts(state="OPEN")) == 1


def test_manager_poll_pipeline_passes_uptime_and_preserves_state_on_failed_or_empty_walk(
    console, monkeypatch
):
    from netconfig import manager as module

    m = setup(console)
    m.inv.upsert(name="sw", device_type="system")
    state = {"n": 0}
    at = time.time() - 80

    def facts(*a, **kw):
        state["n"] += 1
        return {"reachable": True, "sysobjectid": "1.3.6.1.4.1.9", "uptime_ticks": 100000 + state["n"] * 1000}

    def interfaces(*a, **kw):
        return [row(in_hc_octets=1000 * state["n"])]

    monkeypatch.setattr(module._snmp, "poll_system", facts)
    monkeypatch.setattr(module._snmp, "poll_interfaces", interfaces)
    monkeypatch.setattr(m, "_refresh_topology_identity", lambda *a, **kw: None)
    monkeypatch.setattr(m, "_poll_vendor_mibs", lambda *a, **kw: {"objects": 0})
    from netconfig import monitor_persistence
    # Set the controlled observation time before minting its bound identity.
    # Changing observed_at after binding must now be refused by the writer.
    original = monitor_persistence.bound_snmp_snapshot

    def snapshot(manager, dev, category, payload, observed_at, credential_proof=None):
        if category == "interfaces":
            observed_at = at + 10 * state["n"]
        return original(manager, dev, category, payload, observed_at, credential_proof)

    monkeypatch.setattr(monitor_persistence, "bound_snmp_snapshot", snapshot)
    assert m.snmp_poll("sw")["ok"]
    assert m.snmp_poll("sw")["ok"]
    port = m.inv.get_interfaces("sw")[0]
    item = m.channels.for_device("sw", "interface.status", "1")
    assert port["counter_state"]["uptime_ticks"] == 102000 and port["in_bps"] == 800
    assert item["values"]["in_bps"] == 800

    def failed(*a, **kw):
        raise module._snmp.SNMPError("simulated interface timeout")

    monkeypatch.setattr(module._snmp, "poll_interfaces", failed)
    result = m.snmp_poll("sw")
    assert result["ok"] and "iface walk failed" in result["interfaces"]
    assert m.channels.presentation(m.channels.get(item["id"]))["status"] == "UNKNOWN"
    monkeypatch.setattr(module._snmp, "poll_interfaces", lambda *a, **kw: [])
    assert "saved evidence retained" in m.snmp_poll("sw")["interfaces"]
    assert m.channels.get(item["id"]) and count(m, "sensor_channel_samples") == 2


def test_interrupted_interface_projection_recovers_one_alert_without_duplicate_sample(console, monkeypatch):
    m = setup(console)
    now = time.time()
    save(m, [row()], now - 5)
    item = m.channels.for_device("sw", "interface.status", "1")
    m.channels.save_policy(item["id"], item["revision"], "oper", {**item["limits"], "oper": {}}, "test")
    m.inv.set_interfaces(
        "sw", [row(oper="down")], observed_at=now - 2, source_identity=context(m.inv.get("sw"))
    )
    original = m.events.record

    def failed(**kw):
        raise RuntimeError("simulated event projection interruption")

    monkeypatch.setattr(m.events, "record", failed)
    with pytest.raises(RuntimeError):
        m._refresh_sensors_and_bridge_events("sw")
    assert count(m, "sensor_channel_samples") == 2
    monkeypatch.setattr(m.events, "record", original)
    m._refresh_sensors_and_bridge_events("sw")
    active = m.db.list_operational_alerts(state="OPEN")
    assert len(active) == 1 and active[0]["correlation_key"] == "sensor:interface.status|sw|1"
    assert count(m, "sensor_channel_samples") == 2
    m._refresh_sensors_and_bridge_events("sw")
    assert len(m.db.list_operational_alerts(state="OPEN")) == 1


def test_unknown_error_interval_cannot_drive_old_alert_notifications(console):
    m = setup(console)
    at = time.time() - 40
    save(m, [row()], at)
    item = m.channels.for_device("sw", "interface.status", "1")
    m.channels.save_policy(item["id"], item["revision"], "oper", {"in_errors_ps": {"warning_above": 0}}, "test")
    save(m, [row(in_errors=15, uptime_ticks=101000)], at + 10)
    alert = m.db.list_operational_alerts(state="OPEN")[0]
    save(m, [row(in_errors=0, out_errors=0, uptime_ticks=102000)], at + 20)
    assert m.sensors.list(device="sw", sensor_type="interface.errors", status="UNKNOWN")
    assert not m.alert_lifecycle._sensor_current(alert["correlation_key"], "sw", time.time())
    bundle = m.channels.for_device("sw", "interface.status", "1")
    assert m.channels.presentation(bundle)["availability"] == "up"


def test_throughput_limit_uses_existing_utilization_alert_lifecycle(console):
    m = setup(console)
    at = time.time() - 40
    save(m, [row()], at)
    save(m, [row(in_hc_octets=2000, uptime_ticks=101000)], at + 10)
    item = m.channels.for_device("sw", "interface.status", "1")
    m.channels.save_policy(item["id"], item["revision"], "in_bps", {"in_bps": {"warning_above": 100}}, "test")
    save(m, [row(in_hc_octets=3000, uptime_ticks=102000)], at + 20)
    active = m.db.list_operational_alerts(state="OPEN")
    assert len(active) == 1 and active[0]["correlation_key"] == "sensor:interface.utilization|sw|1"
    assert m.alert_lifecycle._sensor_current(active[0]["correlation_key"], "sw", time.time())


def test_low_disk_space_preserves_current_rates_and_pauses_external_history_feed(console, monkeypatch):
    m = setup(console)
    at = time.time() - 20
    monkeypatch.setattr("netconfig.inventory.history_space_available", lambda c: False)
    monkeypatch.setattr("netconfig.sensor_channels.history_space_available", lambda c: False)
    monkeypatch.setattr("netconfig.sensor.history_space_available", lambda c: False)
    save(m, [row()], at)
    feed = m.inv.set_interfaces(
        "sw",
        [row(in_hc_octets=2000, uptime_ticks=101000)],
        observed_at=at + 10,
        source_identity=context(m.inv.get("sw")),
    )
    m._refresh_sensors_and_bridge_events("sw")
    assert not feed  # no external historical feed under the same reserve decision
    assert not count(m, "interface_samples") and not count(m, "sensor_channel_samples")
    item = m.channels.for_device("sw", "interface.status", "1")
    assert item["values"]["in_bps"] == 800
