"""ADP-19: standard ENTITY-SENSOR / ENTITY-STATE / UPS-MIB hardware health for any vendor."""
import time

from netconfig import hardware_mib as hw
from netconfig import manager as mm
from netconfig.snmp_channels import definition
from test_snmp_channels import console, save  # noqa: F401
from test_web_ux import _device

S = "1.3.6.1.2.1.99.1.1.1."
NAME = "1.3.6.1.2.1.47.1.1.1.1.7."
CLASS = "1.3.6.1.2.1.47.1.1.1.1.5."
STATE = "1.3.6.1.2.1.131.1.1.1."
UPS = "1.3.6.1.2.1.33.1."


def sensor(index, kind, scale, precision, value, oper, name):
    return [(S + f"1.{index}", kind), (S + f"2.{index}", scale), (S + f"3.{index}", precision),
            (S + f"4.{index}", value), (S + f"5.{index}", oper), (NAME + str(index), name)]


def rows(pairs, ts=1000.0):
    return [{"oid": o, "value": str(v), "ts": ts} for o, v in pairs]


def by(specs):
    return {(s["sensor_type"], s["resource"]): s for s in specs}


def chassis():
    return (sensor(10, 8, 9, 1, 412, 1, "CPU temp")           # 41.2 °C
            + sensor(11, 10, 9, 0, 5400, 1, "Fan 1")          # rpm
            + sensor(12, 4, 8, 0, 11950, 1, "12V rail")       # milli -> 11.95 V
            + sensor(13, 6, 9, 0, 0, 3, "PSU 2 output")       # nonoperational
            + sensor(14, 14, 9, 2, -312, 2, "SFP rx")         # unavailable
            + sensor(15, 1, 9, 0, 7, 1, "other")              # unsupported type: skipped
            + [(CLASS + "20", 6), (STATE + "2.20", 3), (STATE + "3.20", 3), (NAME + "20", "PSU 1"),
               (CLASS + "21", 6), (STATE + "3.21", 2), (NAME + "21", "PSU 2"),
               (CLASS + "22", 7), (STATE + "2.22", 2), (STATE + "3.22", 2), (NAME + "22", "Fan tray 2"),
               (CLASS + "23", 9), (STATE + "3.23", 2)])   # a module: not a PSU/fan


def test_entity_sensors_are_scaled_and_use_reported_status():
    out = by(hw.hardware_measurements(rows(chassis())))
    temp = out[("hardware.temperature", "10")]
    assert (temp["value"], temp["unit"], temp["status"]) == ("41.2", "°C", "OK") and "CPU temp" in temp["message"]
    assert out[("hardware.fan_speed", "11")]["value"] == "5400"
    assert out[("hardware.voltage", "12")]["value"] == "11.95" and out[("hardware.voltage", "12")]["unit"] == "V DC"
    assert out[("hardware.power", "13")]["status"] == "CRITICAL" and "nonoperational" in out[("hardware.power", "13")]["message"]
    rx = out[("hardware.optical_power", "14")]
    assert rx["status"] == "UNKNOWN" and rx["value"] == ""
    assert not any(k[1] == "15" for k in out)


def test_power_supply_and_fan_state_ignore_admin_locked():
    out = by(hw.hardware_measurements(rows(chassis())))
    assert out[("hardware.power_supply", "20")]["status"] == "OK" and out[("hardware.power_supply", "20")]["value"] == "enabled"
    assert out[("hardware.power_supply", "21")]["status"] == "CRITICAL"
    assert out[("hardware.fan", "22")]["value"] == "locked" and out[("hardware.fan", "22")]["status"] == "OK"
    assert ("hardware.power_supply", "23") not in out and ("hardware.fan", "23") not in out


def test_ups_mib():
    pairs = [(UPS + "2.1.0", 3), (UPS + "2.4.0", 37), (UPS + "2.3.0", 12), (UPS + "2.2.0", 540), (UPS + "2.7.0", 31),
             (UPS + "4.1.0", 5), (UPS + "4.4.1.5.1", 64), (UPS + "6.1.0", 2)]
    out = by(hw.hardware_measurements(rows(pairs)))
    assert out[("hardware.ups_battery", "ups")]["value"] == "low" and out[("hardware.ups_battery", "ups")]["status"] == "CRITICAL"
    assert out[("hardware.ups_charge", "ups")]["value"] == "37" and out[("hardware.ups_runtime", "ups")]["unit"] == "min"
    assert out[("hardware.ups_output_source", "ups")]["value"] == "battery"
    assert out[("hardware.ups_output_source", "ups")]["status"] == "WARNING"
    assert out[("hardware.ups_load", "ups line 1")]["value"] == "64"
    assert out[("hardware.ups_alarms", "ups")]["status"] == "WARNING"
    normal = by(hw.hardware_measurements(rows([(UPS + "2.1.0", 2), (UPS + "4.1.0", 3), (UPS + "6.1.0", 0)])))
    assert {s["status"] for s in normal.values()} == {"OK"}


def test_every_spec_has_a_channel_definition():
    pairs = chassis() + [(UPS + "2.1.0", 2), (UPS + "2.4.0", 90), (UPS + "4.1.0", 3), (UPS + "4.4.1.5.1", 10), (UPS + "6.1.0", 0)]
    for spec in hw.hardware_measurements(rows(pairs), include_evidence=True):
        assert definition(spec), spec
        assert spec["evidence_oids"] and spec["source"] == "snmp-host-mib"


def test_absent_tables_create_nothing():
    assert hw.hardware_measurements(rows([("1.3.6.1.2.1.1.5.0", "x")])) == []


def test_poll_walks_standard_roots_and_creates_sensors_and_alerts(console, monkeypatch):  # noqa: F811
    m = console.m
    _device(m, "core", "192.0.2.80", device_type="network", snmp_version="v2c")
    m.inv.set_facts("core", reachable=True, sysobjectid="1.3.6.1.4.1.99999.1")
    tables = dict(chassis())

    def walk(host, root, **kw):
        return [(o, v) for o, v in tables.items() if o.startswith(root + ".")][:kw["max_vars"]]
    monkeypatch.setattr(mm._snmp, "walk_subtree", walk)
    dev = m.inv.get("core")
    result = m._poll_vendor_mibs("core", dev, m.inv.get_facts("core"), "v2c", "public", None, 161, force=True)
    assert result["hardware_objects"] == len(tables) and result["roots"] == len(hw.STANDARD_ROOTS)
    sources = {r["mib_source"] for r in m.db.conn.execute("SELECT mib_source FROM mib_values WHERE device='core'").fetchall()}
    assert all(s.startswith("Standard hardware MIB: ") for s in sources)
    m._refresh_sensors_and_bridge_events("core")
    sensors = {(s["sensor_type"], s["resource"]): s for s in m.sensors.list(device="core")}
    assert sensors[("hardware.temperature", "10")]["value"] == "41.2"
    assert sensors[("hardware.power_supply", "21")]["status"] == "CRITICAL"
    assert m.channels.for_device("core", "hardware.temperature", "10")["values"]["value"] == 41.2
    # Off switch: no standard walks.
    calls = []
    monkeypatch.setattr(mm._snmp, "walk_subtree", lambda host, root, **kw: calls.append(root) or [])
    m.settings["snmp_standard_hardware"] = False
    m._poll_vendor_mibs("core", dev, m.inv.get_facts("core"), "v2c", "public", None, 161, force=True)
    assert calls == []


def test_saved_rows_refresh_and_prune(console):  # noqa: F811
    m = console.m
    _device(m, "ups1", "192.0.2.81", device_type="system", snmp_version="v2c")
    m.inv.set_facts("ups1", reachable=True, sysobjectid="1.3.6.1.4.1.318.1")
    save(m, [(UPS + "2.1.0", 2), (UPS + "4.1.0", 3)], at=time.time() - 5, name="ups1")
    types = {s["sensor_type"] for s in m.sensors.list(device="ups1")}
    assert {"hardware.ups_battery", "hardware.ups_output_source"} <= types
    save(m, [(UPS + "2.1.0", 2)], at=time.time() - 2, name="ups1")
    assert "hardware.ups_output_source" not in {s["sensor_type"] for s in m.sensors.list(device="ups1")}
