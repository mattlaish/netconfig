"""ADP-14 Windows service sensors from the Windows SNMP agent's LanManager MIB.

``winservice=NAME`` in a system device's ports/markers field (spaces in the
display name written as %20, e.g. ``winservice=DHCP%20Client``). The
service table (LanMgr-Mib-II svSvcTable, 1.3.6.1.4.1.77.1.2.3) is walked
with the SNMP vendor poll, only for devices that configure a service check.

The Windows agent lists started services only: a configured service that
is absent from a reported table is not running (critical); paused or
pending is a warning; a device that reports no table at all is Unknown.
Names are the service display names, compared case-insensitively.
"""
import re
from urllib.parse import unquote

from .snmp_channels import HOST_SOURCE

PREFIX = "winservice="
MAX_CHECKS = 16
NAME_ROOT = "1.3.6.1.4.1.77.1.2.3.1.1"     # svSvcName
STATE_ROOT = "1.3.6.1.4.1.77.1.2.3.1.3"    # svSvcOperatingState
ROOTS = ((NAME_ROOT, 1024, "LanMgr-Mib-II svSvcName"),
         (STATE_ROOT, 1024, "LanMgr-Mib-II svSvcOperatingState"))
_STATES = {"1": ("active", "OK"), "2": ("continue-pending", "WARNING"),
           "3": ("pause-pending", "WARNING"), "4": ("paused", "WARNING")}


def configured(dev, *, strict=False):
    out = {}
    for token in re.split(r"[,\s]+", str((dev or {}).get("monitor_ports") or "")):
        if not token.lower().startswith(PREFIX):
            continue
        name = unquote(token[len(PREFIX):]).strip()
        if not name or len(name) > 128 or not name.isprintable() or name.lower() in out:
            if strict:
                raise ValueError("Use winservice=NAME (display name, spaces as %20), once per service.")
            continue
        out[name.lower()] = name
    if len(out) > MAX_CHECKS:
        if strict:
            raise ValueError(f"At most {MAX_CHECKS} Windows service checks per device.")
        out = dict(list(out.items())[:MAX_CHECKS])
    return out


def service_measurements(rows, checks, *, include_evidence=False):
    if not checks:
        return []
    values = {str(r["oid"]).lstrip("."): r for r in rows or ()}
    names = {oid[len(NAME_ROOT) + 1:]: r for oid, r in values.items() if oid.startswith(NAME_ROOT + ".")}
    stamps = [r.get("ts") for r in names.values() if isinstance(r.get("ts"), (int, float))]
    observed = min(stamps) if stamps else None
    by_name = {str(r["value"]).strip().lower(): index for index, r in names.items()}
    out = []
    for key, shown in checks.items():
        if not names:
            value, status, message = "", "UNKNOWN", f"{shown}: the device did not report a service table (Windows SNMP LanManager MIB)"
        elif key not in by_name:
            value, status, message = "not running", "CRITICAL", f"{shown}: not in the started-services table"
        else:
            raw = values.get(f"{STATE_ROOT}.{by_name[key]}")
            value, status = _STATES.get(str(raw["value"]) if raw else "1", ("unknown", "UNKNOWN"))
            message = f"{shown}: {value}"
        spec = dict(sensor_type="host.windows_service", resource=shown, value=value, unit="", status=status,
                    message=message, source=HOST_SOURCE, observed_at=observed,
                    channel_spec={"value_from": "value", "status_from": "value",
                                  "value_map": {s: s for s in ("active", "continue-pending", "pause-pending",
                                                               "paused", "not running", "unknown")},
                                  "status_map": {"active": "OK", "continue-pending": "WARNING", "pause-pending": "WARNING",
                                                 "paused": "WARNING", "not running": "CRITICAL", "unknown": "UNKNOWN"}})
        if include_evidence:
            spec["evidence_oids"] = (f"{NAME_ROOT}.{by_name[key]}",) if key in by_name else (NAME_ROOT,)
        out.append(spec)
    return out


PERF_PREFIX = "winperf="
# The Windows SNMP agent reports performance through HOST-RESOURCES-MIB only:
# processor load per CPU and the storage table (physical memory, fixed disks).
# Disk queue length and network throughput are not exposed over SNMP, so they
# are refused instead of silently reported as Unknown forever.
_CPU = "1.3.6.1.2.1.25.3.3.1.2"          # hrProcessorLoad
_STORAGE = "1.3.6.1.2.1.25.2.3.1"        # hrStorageEntry: 2 type, 3 descr, 4 unit, 5 size, 6 used
_RAM, _FIXED_DISK = "1.3.6.1.2.1.25.2.1.2", "1.3.6.1.2.1.25.2.1.4"
PERF_ROOTS = ((_CPU, 256, "HOST-RESOURCES-MIB hrProcessorLoad"),) + tuple(
    (f"{_STORAGE}.{col}", 256, f"HOST-RESOURCES-MIB hrStorage column {col}") for col in (2, 3, 4, 5, 6))
_PERF_KEYS = {
    "cpu_pct": "average processor load",
    "mem_pct": "physical memory used",
    "disk_pct": "fullest fixed disk used",
}


def configured_perf(dev, *, strict=False):
    """Parse ``winperf=KEY[:WARN[:CRIT]]`` (KEY: cpu_pct, mem_pct or disk_pct)."""
    out = {}
    for token in re.split(r"[,\s]+", str((dev or {}).get("monitor_ports") or "")):
        if not token.lower().startswith(PERF_PREFIX):
            continue
        parts = unquote(token[len(PERF_PREFIX):]).strip().split(":")
        key = parts[0].strip().lower()
        if key not in _PERF_KEYS or len(parts) > 3:
            if strict:
                raise ValueError("Use winperf=cpu_pct|mem_pct|disk_pct[:WARN[:CRIT]] (percent); the Windows "
                                 "SNMP agent does not report other counters.")
            continue
        if key in out:
            if strict:
                raise ValueError(f"Duplicate winperf check: {key}")
            continue
        try:
            warn = float(parts[1]) if len(parts) >= 2 and parts[1].strip() else None
            crit = float(parts[2]) if len(parts) == 3 and parts[2].strip() else None
        except ValueError:
            if strict:
                raise ValueError(f"Invalid numeric threshold for winperf={key}") from None
            continue
        bad = any(v is not None and not 0 <= v <= 100 for v in (warn, crit)) or (
            warn is not None and crit is not None and warn > crit)
        if bad:
            if strict:
                raise ValueError(f"winperf={key} thresholds are percentages 0-100 with warning <= critical")
            continue
        out[key] = {"key": key, "warn": warn, "crit": crit, "unit": "%"}
    return out


def _num(value):
    try:
        number = float(str(value).strip())
    except (TypeError, ValueError):
        return None
    return number if number == number else None


def perf_values_from_rows(rows):
    """cpu_pct, mem_pct and disk_pct from HOST-RESOURCES-MIB rows, with the oldest sample time."""
    values = {str(r.get("oid") or "").lstrip("."): r for r in rows or ()}
    out, stamps = {}, []
    loads = [(_num(r.get("value")), r) for oid, r in values.items() if oid.startswith(_CPU + ".")]
    loads = [(v, r) for v, r in loads if v is not None and 0 <= v <= 100]
    if loads:
        out["cpu_pct"] = sum(v for v, _ in loads) / len(loads)
        stamps += [r.get("ts") for _, r in loads]
    disks = []
    for oid in values:
        if not oid.startswith(_STORAGE + ".2."):
            continue
        index = oid[len(_STORAGE + ".2."):]
        cols = {c: values.get(f"{_STORAGE}.{c}.{index}") for c in (2, 4, 5, 6)}
        if not all(cols.values()):
            continue
        kind = str(cols[2].get("value") or "").lstrip(".")
        unit, size, used = (_num(cols[c].get("value")) for c in (4, 5, 6))
        if kind not in (_RAM, _FIXED_DISK) or not unit or not size or used is None or not 0 <= used <= size:
            continue
        pct = used / size * 100
        stamps += [cols[c].get("ts") for c in cols]
        if kind == _RAM:
            out["mem_pct"] = max(out.get("mem_pct", 0.0), pct)
        else:
            disks.append(pct)
    if disks:
        out["disk_pct"] = max(disks)
    known = [s for s in stamps if isinstance(s, (int, float))]
    return out, (min(known) if known else None)


def perf_measurements(counters, checks, *, observed_at=None):
    """One host.windows_perf sensor per configured counter, with its thresholds."""
    out = []
    for key, cfg in (checks or {}).items():
        raw = (counters or {}).get(key)
        num = _num(raw) if raw is not None else None
        if num is None:
            val, status = "", "UNKNOWN"
            message = f"{_PERF_KEYS[key]}: not reported by the device (HOST-RESOURCES-MIB)"
        else:
            val = round(num, 2)
            status = ("CRITICAL" if cfg["crit"] is not None and num >= cfg["crit"] else
                      "WARNING" if cfg["warn"] is not None and num >= cfg["warn"] else "OK")
            message = f"{_PERF_KEYS[key]}: {val} %"
        out.append(dict(sensor_type="host.windows_perf", resource=key, value="" if val == "" else str(val), unit="%",
                        status=status, message=message, source=HOST_SOURCE, observed_at=observed_at,
                        channel_spec={"numeric": {"minimum": 0, "maximum": 100}, "status": "OK"}))
    return out
