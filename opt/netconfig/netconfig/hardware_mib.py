"""ADP-19 standard hardware health MIBs, for any vendor.

Vendor profiles may only read below the device's own enterprise OID, so the
standard MIB-2 hardware tables that most switches, routers, servers and UPS
cards implement were never collected. These roots are walked with the
existing vendor poll (same cadence, same evidence-bound save) and turned
into sensors here:

- ENTITY-SENSOR-MIB (RFC 3433) entPhySensorTable: temperature, fan speed,
  voltage, current, power, humidity, frequency and optical power, converted
  with the row's own scale and precision. Health is the sensor's reported
  operational status (ok / unavailable / nonoperational).
- ENTITY-STATE-MIB (RFC 4268) for power supplies and fans: operational
  state enabled / disabled, ignoring administratively locked units.
- UPS-MIB (RFC 1628): battery status, charge, minutes remaining, time on
  battery, battery temperature, output source, output load and alarms.

No thresholds are guessed: a temperature is OK unless the device itself
reports the sensor nonoperational. Missing tables produce no sensors.
"""
from .snmp_channels import HOST_SOURCE, number

SENSOR = "1.3.6.1.2.1.99.1.1.1."            # entPhySensorEntry
ENT_NAME = "1.3.6.1.2.1.47.1.1.1.1.7."      # entPhysicalName
ENT_DESCR = "1.3.6.1.2.1.47.1.1.1.1.2."     # entPhysicalDescr
ENT_CLASS = "1.3.6.1.2.1.47.1.1.1.1.5."     # entPhysicalClass
STATE = "1.3.6.1.2.1.131.1.1.1."            # entStateEntry
UPS = "1.3.6.1.2.1.33.1."

# (root, max values, label). Walked in addition to any vendor profile roots.
STANDARD_ROOTS = (
    ("1.3.6.1.2.1.99.1.1.1", 1024, "ENTITY-SENSOR-MIB entPhySensorTable"),
    ("1.3.6.1.2.1.47.1.1.1.1.5", 512, "ENTITY-MIB entPhysicalClass"),
    ("1.3.6.1.2.1.47.1.1.1.1.7", 512, "ENTITY-MIB entPhysicalName"),
    # INV-02 component inventory (descr, hardware/firmware/software revision, serial, model).
    ("1.3.6.1.2.1.47.1.1.1.1.2", 512, "ENTITY-MIB entPhysicalDescr"),
    ("1.3.6.1.2.1.47.1.1.1.1.8", 512, "ENTITY-MIB entPhysicalHardwareRev"),
    ("1.3.6.1.2.1.47.1.1.1.1.9", 512, "ENTITY-MIB entPhysicalFirmwareRev"),
    ("1.3.6.1.2.1.47.1.1.1.1.10", 512, "ENTITY-MIB entPhysicalSoftwareRev"),
    ("1.3.6.1.2.1.47.1.1.1.1.11", 512, "ENTITY-MIB entPhysicalSerialNum"),
    ("1.3.6.1.2.1.47.1.1.1.1.13", 512, "ENTITY-MIB entPhysicalModelName"),
    ("1.3.6.1.2.1.131.1.1.1", 512, "ENTITY-STATE-MIB entStateTable"),
    ("1.3.6.1.2.1.33.1.2", 16, "UPS-MIB upsBattery"),
    ("1.3.6.1.2.1.33.1.4", 64, "UPS-MIB upsOutput"),
    ("1.3.6.1.2.1.33.1.6.1", 4, "UPS-MIB upsAlarmsPresent"),
)

_TYPES = {  # entPhySensorType -> (sensor type suffix, unit)
    3: ("voltage", "V AC"), 4: ("voltage", "V DC"), 5: ("current", "A"), 6: ("power", "W"),
    7: ("frequency", "Hz"), 8: ("temperature", "°C"), 9: ("humidity", "%RH"), 10: ("fan_speed", "rpm"),
    11: ("airflow", "CMM"), 14: ("optical_power", "dBm"),
}
_OPER = {"1": "OK", "2": "UNKNOWN", "3": "CRITICAL"}
PREFIX = "hardware."


def _get(values, oid):
    row = values.get(oid)
    return None if row is None else row


def _label(values, index):
    for base in (ENT_NAME, ENT_DESCR):
        row = values.get(base + index)
        if row and str(row["value"]).strip():
            return str(row["value"]).strip()[:120]
    return f"entity {index}"


def _spec(sensor_type, resource, value, unit, status, message, ts, oids, include_evidence, channel_spec):
    out = dict(sensor_type=PREFIX + sensor_type, resource=resource, value=value, unit=unit, status=status,
               message=message, source=HOST_SOURCE, observed_at=ts, channel_spec=channel_spec)
    if include_evidence:
        out["evidence_oids"] = tuple(sorted(oids))
    return out


def _entity_sensors(values, include_evidence):
    out = []
    indexes = sorted({o[len(SENSOR) + 2:] for o in values if o.startswith(SENSOR + "4.")},
                     key=lambda x: int(x) if x.isdigit() else 0)[:512]
    for index in indexes:
        rows = {col: values.get(f"{SENSOR}{col}.{index}") for col in (1, 2, 3, 4, 5)}
        if not all(rows[c] for c in (1, 4)):
            continue
        kind = number(rows[1]["value"])
        if kind not in _TYPES:
            continue
        oper = str(rows[5]["value"]) if rows[5] else ""
        status = _OPER.get(oper, "UNKNOWN")
        raw = number(rows[4]["value"])
        scale = number(rows[2]["value"]) if rows[2] else 9
        precision = number(rows[3]["value"]) if rows[3] else 0
        label = _label(values, index)
        ts = min(r["ts"] for r in rows.values() if r and r.get("ts") is not None) if any(
            r and r.get("ts") is not None for r in rows.values()) else None
        oids = [f"{SENSOR}{c}.{index}" for c, r in rows.items() if r]
        name, unit = _TYPES[kind]
        valid = (raw is not None and scale is not None and precision is not None
                 and 1 <= scale <= 17 and -8 <= precision <= 9 and status != "UNKNOWN")
        value = ""
        if valid:
            converted = raw * (10 ** (3 * (int(scale) - 9))) / (10 ** int(precision))
            value = f"{converted:.6g}"
        out.append(_spec(name, index, value, unit, status if valid or status == "CRITICAL" else "UNKNOWN",
                         f"{label} (ENTITY-SENSOR; operational {dict(zip('123', ('ok', 'unavailable', 'nonoperational'), strict=False)).get(oper, 'unknown')})",
                         ts, oids, include_evidence, {"unit": unit, "value_from": "value", "status_from": "oper"}))
    return out


def _unit_states(values, include_evidence):
    out = []
    for oid, row in list(values.items()):
        if not oid.startswith(ENT_CLASS):
            continue
        index = oid[len(ENT_CLASS):]
        kind = str(row["value"])
        if kind not in ("6", "7"):          # powerSupply, fan
            continue
        oper_row = values.get(f"{STATE}3.{index}")
        if not oper_row:
            continue
        admin_row = values.get(f"{STATE}2.{index}")
        admin, oper = (str(admin_row["value"]) if admin_row else ""), str(oper_row["value"])
        shown = {"1": "unknown", "2": "disabled", "3": "enabled", "4": "testing"}.get(oper, "unknown")
        if admin == "2":                    # locked by an administrator: not a fault
            shown = "locked"
        status = {"enabled": "OK", "disabled": "CRITICAL", "testing": "WARNING", "locked": "OK"}.get(shown, "UNKNOWN")
        label = _label(values, index)
        ts = row.get("ts")
        oids = [oid, f"{STATE}3.{index}"] + ([f"{STATE}2.{index}"] if admin_row else [])
        name = "power_supply" if kind == "6" else "fan"
        out.append(_spec(name, index, shown, "", status, f"{label} (ENTITY-STATE operational state)", ts, oids,
                         include_evidence,
                         {"value_from": "value", "status_from": "value",
                          "value_map": {s: s for s in ("enabled", "disabled", "testing", "locked", "unknown")},
                          "status_map": {"enabled": "OK", "disabled": "CRITICAL", "testing": "WARNING",
                                         "locked": "OK", "unknown": "UNKNOWN"}}))
    return out


def _ups(values, include_evidence):
    out = []

    def scalar(suffix):
        return values.get(UPS + suffix)

    def add(name, row, value, unit, status, message, oid, channel_spec):
        out.append(_spec(name, "ups", value, unit, status, message, row.get("ts"), [oid], include_evidence, channel_spec))

    battery = scalar("2.1.0")
    if battery:
        raw = str(battery["value"])
        shown = {"1": "unknown", "2": "normal", "3": "low", "4": "depleted"}.get(raw, "unknown")
        states = {"normal": "OK", "low": "CRITICAL", "depleted": "CRITICAL", "unknown": "UNKNOWN"}
        add("ups_battery", battery, shown, "", states[shown], "UPS battery status (UPS-MIB)", UPS + "2.1.0",
            {"value_from": "value", "status_from": "value", "value_map": {s: s for s in states}, "status_map": states})
    for suffix, name, unit, label, maximum in (
            ("2.4.0", "ups_charge", "%", "UPS estimated charge remaining", 100),
            ("2.3.0", "ups_runtime", "min", "UPS estimated minutes remaining", 1e6),
            ("2.2.0", "ups_on_battery", "s", "UPS seconds on battery", 1e9),
            ("2.7.0", "ups_battery_temperature", "°C", "UPS battery temperature", 200)):
        row = scalar(suffix)
        if row:
            value = number(row["value"])
            ok = value is not None and 0 <= value <= maximum if suffix != "2.7.0" else value is not None
            add(name, row, "" if not ok else f"{value:g}", unit, "OK" if ok else "UNKNOWN", label + " (UPS-MIB)",
                UPS + suffix, {"numeric": {"minimum": -100 if suffix == "2.7.0" else 0, "maximum": maximum}, "status": "OK"})
    source = scalar("4.1.0")
    if source:
        raw = str(source["value"])
        shown = {"1": "other", "2": "none", "3": "normal", "4": "bypass", "5": "battery",
                 "6": "booster", "7": "reducer"}.get(raw, "other")
        states = {"normal": "OK", "none": "CRITICAL", "battery": "WARNING", "bypass": "WARNING",
                  "booster": "WARNING", "reducer": "WARNING", "other": "UNKNOWN"}
        add("ups_output_source", source, shown, "", states[shown], "UPS output source (UPS-MIB)", UPS + "4.1.0",
            {"value_from": "value", "status_from": "value", "value_map": {s: s for s in states}, "status_map": states})
    for oid, row in sorted(values.items()):
        if oid.startswith(UPS + "4.4.1.5."):        # upsOutputPercentLoad per output line
            line = oid[len(UPS + "4.4.1.5."):]
            value = number(row["value"])
            ok = value is not None and 0 <= value <= 200
            out.append(_spec("ups_load", "ups line " + line, "" if not ok else f"{value:g}", "%", "OK" if ok else "UNKNOWN",
                             f"UPS output line {line} load (UPS-MIB)", row.get("ts"), [oid], include_evidence,
                             {"numeric": {"minimum": 0, "maximum": 200}, "status": "OK"}))
    alarms = scalar("6.1.0")
    if alarms:
        value = number(alarms["value"])
        status = "UNKNOWN" if value is None or value < 0 else "WARNING" if value else "OK"
        add("ups_alarms", alarms, "" if value is None else str(int(value)), "", status,
            "UPS alarms present (UPS-MIB)", UPS + "6.1.0",
            {"unit": "alarms", "value_from": "value", "status_from": "value"})
    return out


def hardware_measurements(rows, *, include_evidence=False):
    """Typed hardware sensors from saved standard-MIB rows (oid, value, ts)."""
    values = {str(r["oid"]).lstrip("."): r for r in rows or ()}
    return (_entity_sensors(values, include_evidence) + _unit_states(values, include_evidence)
            + _ups(values, include_evidence))


# -- INV-02 component inventory -------------------------------------------------
ENT = "1.3.6.1.2.1.47.1.1.1.1."
INVENTORY_CLASSES = {"3": "chassis", "9": "module", "6": "power supply", "7": "fan", "11": "stack",
                     "12": "CPU", "14": "battery"}
_INV_COLUMNS = {"descr": 2, "hw_rev": 8, "fw_rev": 9, "sw_rev": 10, "serial": 11, "model": 13, "name": 7}


def _text(row):
    value = str(row["value"]).strip() if row else ""
    return "".join(c for c in value if c.isprintable())[:120]


def hardware_inventory(rows):
    """Components as the device reports them in ENTITY-MIB (chassis, modules,
    power supplies, fans, stack members, CPUs, batteries). Empty fields stay
    empty: a model or serial is never derived from descriptions or sysDescr."""
    values = {str(r["oid"]).lstrip("."): r for r in rows or ()}
    out = []
    for oid, row in values.items():
        if not oid.startswith(ENT + "5."):
            continue
        index = oid[len(ENT + "5."):]
        kind = INVENTORY_CLASSES.get(str(row["value"]))
        if kind is None:
            continue
        item = {"index": index, "class": kind}
        stamps = [row.get("ts")]
        for key, col in _INV_COLUMNS.items():
            found = values.get(f"{ENT}{col}.{index}")
            item[key] = _text(found)
            if found:
                stamps.append(found.get("ts"))
        known = [t for t in stamps if isinstance(t, (int, float))]
        item["observed_at"] = min(known) if known else None
        out.append(item)
    order = list(INVENTORY_CLASSES.values())
    out.sort(key=lambda i: (order.index(i["class"]), int(i["index"]) if i["index"].isdigit() else 0))
    return out[:512]
