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
