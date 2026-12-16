"""SNMP provenance, typed conversion, saved charts and canonical alert contracts."""

import json
import time
from unittest.mock import Mock

import pytest

from test_web_ux import console as console_fixture, _device
from netconfig.apitokens import ApiTokens
from netconfig.vendor_profiles import normalize

console = console_fixture
CPU = "1.3.6.1.4.1.12356.101.4.1.3.0"
MEM = "1.3.6.1.4.1.12356.101.4.1.4.0"


def setup(console):
    m = console.m
    _device(m, "fg", "192.0.2.207", device_type="network", snmp_version="v2c")
    m.inv.set_facts("fg", reachable=True, sysobjectid="1.3.6.1.4.1.12356.101.1")
    return m, m.vendor_profiles.match("1.3.6.1.4.1.12356.101.1")


def save(m, rows, at=None, name="fg"):
    m.db.set_mib_values(
        name, [dict(oid=oid, value=str(value), name=oid, mib_source="test") for oid, value in rows], roots=1
    )
    if at is not None:
        m.db.conn.execute("UPDATE mib_values SET ts=? WHERE device=?", (at, name))
        m.db.conn.execute("UPDATE mib_poll_status SET ts=? WHERE device=?", (at, name))
        m.db.conn.commit()
    m._refresh_sensors_and_bridge_events(name)


def count(m, table):
    return m.db.conn.execute("SELECT COUNT(*) FROM " + table).fetchone()[0]


def test_cached_vendor_values_keep_observation_time_without_more_history(console):
    m, p = setup(console)
    at = time.time() - 20
    save(m, [(CPU, 20)], at)
    item = m.channels.for_device("fg", "vendor.fortigate.cpu", "")
    scalar = m.sensors.list(device="fg", sensor_type="vendor.fortigate.cpu")[0]
    assert item["observed_at"] == at == scalar["updated_at"]
    before = (count(m, "sensor_channel_samples"), count(m, "sensor_observations"))
    for _ in range(3):
        m.sensors.refresh_vendor_profile("fg", p)
    assert (count(m, "sensor_channel_samples"), count(m, "sensor_observations")) == before
    assert len(m.channels.history(item["id"])["samples"]) == 1


def test_nine_cpus_share_one_saved_chart_and_do_not_refresh_other_device(console, monkeypatch):
    m, p = setup(console)
    _device(m, "untouched", "192.0.2.9", snmp_version="v2c")
    m.sensors.upsert("vendor.other.cpu", device="untouched", value=55, status="OK")
    before = m.sensors.list(device="untouched")[0]
    rows = [(CPU, 8)]
    for n in range(1, 9):
        rows += [
            (f"1.3.6.1.4.1.12356.101.4.4.2.1.1.{n}", n),
            (f"1.3.6.1.4.1.12356.101.4.4.2.1.2.{n}", n + 10),
        ]
    save(m, rows)
    assert len(m.channels.list("fg")) == 9
    assert m.sensors.list(device="untouched")[0]["updated_at"] == before["updated_at"]
    monkeypatch.setattr(
        "netconfig.manager._snmp.poll_system", lambda *a, **k: pytest.fail("GET must not poll")
    )
    status, _, body = console.request("GET", "/snmp?device=fg", token=console.session())
    assert status == 200 and body.count("CPU usage</h3>") == 1
    assert "Channel settings and history" in body and "/sensor-channels?id=" in body


def test_policy_confirmation_changes_real_scalar_alert_and_recovers(console):
    m, p = setup(console)
    at = time.time() - 80
    save(m, [(CPU, 10)], at)
    item = m.channels.for_device("fg", "vendor.fortigate.cpu", "")
    m.channels.save_policy(
        item["id"],
        item["revision"],
        "value",
        {"value": {"warning_above": 20, "trigger_seconds": 10, "recovery_seconds": 10, "hysteresis": 5}},
        "test",
    )
    save(m, [(CPU, 30)], at + 10)
    assert not m.db.list_operational_alerts(state="OPEN")
    save(m, [(CPU, 30)], at + 21)
    alert = m.db.list_operational_alerts(state="OPEN")[0]
    assert alert["correlation_key"] == "sensor:vendor.fortigate.cpu|fg|"
    save(m, [(CPU, 14)], at + 30)
    assert m.db.get_operational_alert(alert["id"])["state"] == "OPEN"
    save(m, [(CPU, 14)], at + 41)
    assert m.db.get_operational_alert(alert["id"])["state"] == "RESOLVED"


def test_policy_edit_does_not_reinterpret_cached_sample(console):
    m, p = setup(console)
    save(m, [(CPU, 40)])
    item = m.channels.for_device("fg", "vendor.fortigate.cpu", "")
    before = count(m, "sensor_observations")
    m.channels.save_policy(item["id"], item["revision"], "value", {"value": {"critical_above": 10}}, "test")
    m.sensors.refresh_vendor_profile("fg", p)
    assert count(m, "sensor_observations") == before
    assert m.snmp_channels.current("fg", "vendor.fortigate.cpu", "")["state"] == "unknown"
    assert not m.db.list_operational_alerts(state="OPEN")
    save(m, [(CPU, 40)])
    assert len(m.db.list_operational_alerts(state="OPEN")) == 1


def test_stale_failed_disabled_and_removed_evidence_is_not_current(console, monkeypatch):
    m, p = setup(console)
    save(m, [(CPU, 99)])
    m.settings["operational_notifications_enabled"] = True
    send = Mock()
    monkeypatch.setattr("netconfig.operational_alerts.mailer.send_mail", send)
    m.inv.set_facts("fg", reachable=False, sysobjectid="1.3.6.1.4.1.12356.101.1")
    assert m.sensors.list(device="fg", sensor_type="vendor.fortigate.cpu", status="UNKNOWN")
    m.alert_lifecycle.process_notifications()
    assert not send.called
    m.inv.set_facts("fg", reachable=True, sysobjectid="1.3.6.1.4.1.12356.101.1")
    assert m.snmp_channels.current("fg", "vendor.fortigate.cpu", "", time.time() + 901)["state"] == "unknown"
    item = m.channels.for_device("fg", "vendor.fortigate.cpu", "")
    save(m, [])
    assert (
        m.channels.get(item["id"])
        and m.snmp_channels.current("fg", "vendor.fortigate.cpu", "")["state"] == "paused"
    )


def test_first_bad_and_interrupted_event_retry_do_not_duplicate_samples(console, monkeypatch):
    m, p = setup(console)
    at = time.time() - 2
    original = m.events.record
    monkeypatch.setattr(m.events, "record", lambda **kw: (_ for _ in ()).throw(RuntimeError("interrupt")))
    m.db.set_mib_values("fg", [dict(oid=CPU, value="99")], roots=1)
    m.db.conn.execute("UPDATE mib_values SET ts=? WHERE device='fg'", (at,))
    m.db.conn.commit()
    with pytest.raises(RuntimeError):
        m.sensors.refresh_vendor_profile("fg", p)
    assert count(m, "sensor_channel_samples") == 1
    monkeypatch.setattr(m.events, "record", original)
    m._refresh_sensors_and_bridge_events("fg")
    assert count(m, "sensor_channel_samples") == 1
    assert len(m.db.list_operational_alerts(state="OPEN")) == 1
    event = m.db.operational_events(device="fg", source_type="sensor_transition")[0]
    assert event["observed_at"] == at


def test_rename_preserves_channel_history_scalar_and_active_alert(console):
    m, p = setup(console)
    save(m, [(CPU, 99)])
    item = m.channels.for_device("fg", "vendor.fortigate.cpu", "")
    scalar = m.sensors.list(device="fg", sensor_type="vendor.fortigate.cpu")[0]
    alert = m.db.list_operational_alerts(state="OPEN")[0]
    m.inv.rename("fg", "renamed")
    assert m.channels.for_device("renamed", "vendor.fortigate.cpu", "")["id"] == item["id"]
    assert m.sensors.list(device="renamed", sensor_type="vendor.fortigate.cpu")[0]["id"] == scalar["id"]
    assert (
        m.db.get_operational_alert(alert["id"])["correlation_key"] == "sensor:vendor.fortigate.cpu|renamed|"
    )
    save(m, [(CPU, 99)], name="renamed")
    assert len(m.db.list_operational_alerts(state="OPEN")) == 1
    assert m.db.list_operational_alerts(state="OPEN")[0]["id"] == alert["id"]


def host_rows():
    base = "1.3.6.1.2.1.25.2.3.1."
    return [("1.3.6.1.2.1.25.3.3.1.2.1", 15)] + [
        (base + f"{col}.{index}", value)
        for index, kind, name, used in (
            (1, 2, "Physical memory", 25),
            (2, 4, "/", 50),
            (3, 3, "Virtual memory", 80),
        )
        for col, value in ((2, f"1.3.6.1.2.1.25.2.1.{kind}"), (3, name), (4, 4096), (5, 100), (6, used))
    ]


def test_standard_host_resources_have_typed_cpu_memory_disk_and_capacity(console):
    m = console.m
    _device(m, "host", "127.0.0.1", device_type="system", snmp_version="v2c")
    save(m, host_rows(), name="host")
    bundles = {x["sensor_type"]: x for x in m.channels.list("host")}
    assert set(bundles) == {"snmp.host.cpu", "snmp.host.memory", "snmp.host.disk"}
    disk = bundles["snmp.host.disk"]
    assert disk["values"]["value"] == 50
    assert disk["values"]["used_gib"] == 50 * 4096 / 1024**3
    assert disk["values"]["capacity_gib"] == 100 * 4096 / 1024**3
    token = console.session()
    status, _, body = console.request("GET", "/device?name=host", token=token)
    assert status == 200 and "Disk usage" in body and "Memory usage" in body
    reader = ApiTokens(m.db.conn).create("reader", {"analytics:read"}, created_by="test", role="viewer")[1]
    status, _, body = console.request(
        "GET", "/api/v1/sensor-channels/" + disk["id"], headers={"Authorization": "Bearer " + reader}
    )
    assert status == 200 and json.loads(body)["values"]["value"] == 50


@pytest.mark.parametrize("bad", [float("nan"), "bad", -1, 101])
def test_invalid_cpu_is_unknown_not_zero(console, bad):
    m, p = setup(console)
    save(m, [(CPU, bad)])
    item = m.channels.for_device("fg", "vendor.fortigate.cpu", "")
    assert item["values"]["value"] is None
    assert m.channels.presentation(item)["status"] == "UNKNOWN"


def test_firmware_version_is_not_guessed_as_numeric_metric(console):
    m, p = setup(console)
    save(m, [("1.3.6.1.4.1.12356.101.4.1.1.0", "7.4")])
    assert not m.channels.list("fg")
    assert m.sensors.list(device="fg", sensor_type="vendor.fortigate.firmware")[0]["value"] == "7.4"


def test_table_observation_uses_oldest_required_evidence(console):
    m, p = setup(console)
    prefix = "1.3.6.1.4.1.12356.101.4.4.2.1."
    data = [dict(oid=prefix + "1.4", value="4", ts=10), dict(oid=prefix + "2.4", value="20", ts=30)]
    spec = normalize(p, data)[0]
    assert spec["observed_at"] == 10


def test_profile_schema_change_keeps_old_ids_without_relabelling_history(console):
    m, p = setup(console)
    save(m, [(CPU, 20)])
    item = m.channels.for_device("fg", "vendor.fortigate.cpu", "")
    from dataclasses import replace

    metrics = [dict(x, unit="different") if x["id"] == "cpu" else x for x in p.metrics]
    altered = replace(p, metrics=tuple(metrics), version="changed")
    m.vendor_profiles.profiles[p.id] = altered
    save(m, [(CPU, 25)])
    assert m.channels.get(item["id"])["channels"] == item["channels"]
    assert m.sensors.list(device="fg", sensor_type="vendor.fortigate.cpu")[0]["status"] == "UNKNOWN"


def test_vpn_lookup_and_hardware_alarm_are_typed_and_keep_existing_health(console):
    m, p = setup(console)
    root = "1.3.6.1.4.1.12356.101."
    data = [
        (root + "12.2.2.1.2.1", "office"),
        (root + "12.2.2.1.3.1", "vpn"),
        (root + "12.2.2.1.20.1", 1),
        (root + "4.3.2.1.2.1", "CPU Temp"),
        (root + "4.3.2.1.3.1", 45),
        (root + "4.3.2.1.4.1", 1),
    ]
    save(m, data)
    vpn = m.channels.for_device("fg", "vendor.fortigate.vpn_tunnel", "office/vpn")
    hardware = m.channels.for_device("fg", "vendor.fortigate.hardware", "CPU Temp")
    assert vpn["channels"][0]["type"] == "lookup" and vpn["values"]["value"] == "down"
    assert vpn["status"] == "CRITICAL"
    assert hardware["values"] == {"value": 45.0, "health": "CRITICAL"}
    assert hardware["channels"][0]["unit"] == ""  # no unit guessed from the label
    assert len(m.db.list_operational_alerts(state="OPEN")) == 2
    data[2] = (data[2][0], 2)
    data[-1] = (data[-1][0], 0)
    save(m, data)
    assert not m.db.list_operational_alerts(state="OPEN")


def test_typed_temperature_profile_has_real_units_without_extra_walks(console):
    m, p = setup(console)
    from dataclasses import replace

    metric = dict(
        p.metrics[0],
        id="temperature",
        oid=CPU,
        sensor_type="vendor.custom.temperature",
        unit="°C",
        numeric={"minimum": -50, "maximum": 150, "critical_above": 80},
    )
    custom = replace(p, metrics=(metric,), tables=(), version="temperature-test")
    m.vendor_profiles.profiles[p.id] = custom
    save(m, [(CPU, 33)])
    item = m.channels.for_device("fg", "vendor.custom.temperature", "")
    assert item["channels"][0]["unit"] == "°C" and item["values"]["value"] == 33
    status, _, body = console.request("GET", "/sensor-channels?id=" + item["id"], token=console.session())
    assert status == 200 and "°C" in body


def test_zero_capacity_is_unknown_not_zero_percent(console):
    m = console.m
    _device(m, "host", "127.0.0.1", device_type="system", snmp_version="v2c")
    data = [(oid, 0 if oid == "1.3.6.1.2.1.25.2.3.1.5.2" else value) for oid, value in host_rows()]
    save(m, data, name="host")
    item = m.channels.for_device("host", "snmp.host.disk", "2")
    assert item["values"]["value"] is None and item["status"] == "UNKNOWN"


def test_history_space_failure_keeps_current_result(console, monkeypatch):
    m, p = setup(console)
    monkeypatch.setattr("netconfig.sensor_channels.history_space_available", lambda conn: False)
    save(m, [(CPU, 42)])
    item = m.channels.for_device("fg", "vendor.fortigate.cpu", "")
    assert item["values"]["value"] == 42 and item["status"] == "OK"
    assert not m.channels.history(item["id"])["samples"]


def test_failed_poll_keeps_scalar_identity_and_breaks_pending_confirmation(console):
    m, p = setup(console)
    at = time.time() - 100
    save(m, [(CPU, 10)], at)
    item = m.channels.for_device("fg", "vendor.fortigate.cpu", "")
    ident = m.sensors.list(device="fg", sensor_type="vendor.fortigate.cpu")[0]["id"]
    m.channels.save_policy(
        item["id"], item["revision"], "value", {"value": {"warning_above": 20, "trigger_seconds": 30}}, "test"
    )
    save(m, [(CPU, 30)], at + 10)
    before = count(m, "sensor_channel_samples")
    m.inv.set_facts("fg", reachable=False, error="SNMP timeout")
    m._refresh_sensors_and_bridge_events("fg")
    assert m.sensors.list(device="fg", sensor_type="vendor.fortigate.cpu")[0]["id"] == ident
    assert count(m, "sensor_channel_samples") == before
    m.inv.set_facts("fg", reachable=True, sysobjectid="1.3.6.1.4.1.12356.101.1")
    m._refresh_sensors_and_bridge_events("fg")  # cached replay cannot validate the epoch
    assert m.snmp_channels.current("fg", "vendor.fortigate.cpu", "")["state"] == "unknown"
    save(m, [(CPU, 30)], at + 50)
    assert not [
        a
        for a in m.db.list_operational_alerts(state="OPEN")
        if a["correlation_key"].startswith("sensor:vendor.")
    ]
    save(m, [(CPU, 30)], at + 81)
    assert (
        len(
            [
                a
                for a in m.db.list_operational_alerts(state="OPEN")
                if a["correlation_key"].startswith("sensor:vendor.")
            ]
        )
        == 1
    )


def test_partial_vendor_walk_retains_omitted_identity_as_unknown(console):
    m, p = setup(console)
    save(m, [(CPU, 12), (MEM, 60)], time.time() - 20)
    memory = m.sensors.list(device="fg", sensor_type="vendor.fortigate.memory")[0]
    m.db.set_mib_values("fg", [dict(oid=CPU, value="15")], roots=2, error="one subtree timed out")
    m._refresh_sensors_and_bridge_events("fg")
    retained = m.sensors.list(device="fg", sensor_type="vendor.fortigate.memory")[0]
    assert retained["id"] == memory["id"] and retained["status"] == "UNKNOWN"


def test_custom_profile_kind_without_vendor_prefix_keeps_freshness_alert_and_rename(console):
    m, p = setup(console)
    from dataclasses import replace

    metric = dict(p.metrics[1], id="custom-cpu", oid=CPU, sensor_type="system.custom_cpu")
    custom = replace(p, metrics=(metric,), tables=(), version="custom-kind")
    m.vendor_profiles.profiles[p.id] = custom
    save(m, [(CPU, 99)])
    item = m.channels.for_device("fg", "system.custom_cpu", "")
    assert item and m.snmp_channels.current("fg", "system.custom_cpu", "")["state"] == "up"
    alert = m.db.list_operational_alerts(state="OPEN")[0]
    assert m.snmp_channels.current("fg", "system.custom_cpu", "", time.time() + 901)["state"] == "unknown"
    m.inv.rename("fg", "new")
    assert m.db.get_operational_alert(alert["id"])["correlation_key"] == "sensor:system.custom_cpu|new|"
    m.inv.set_facts("new", reachable=False, error="timeout")
    m._refresh_sensors_and_bridge_events("new")
    assert m.channels.get(item["id"])["result_revision"] == ""
    assert m.sensors.list(device="new", sensor_type="system.custom_cpu", status="UNKNOWN")


def test_legacy_unrepresentable_profile_identity_does_not_abort_other_metrics(console):
    m, p = setup(console)
    from dataclasses import replace

    metric = dict(p.metrics[1], id="legacy", oid=CPU, sensor_type="Legacy Custom Sensor")
    m.vendor_profiles.profiles[p.id] = replace(p, metrics=(metric,), tables=())
    save(m, [(CPU, 12)])
    assert not m.channels.list("fg")
    assert m.sensors.list(device="fg", sensor_type="Legacy Custom Sensor")[0]["value"] == "12"
