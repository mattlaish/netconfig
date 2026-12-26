"""ADP-13 process sensors from the standard HOST-RESOURCES-MIB process table.

``process=NAME`` or ``process=NAME:MIN`` in a device's ports/markers field
asks for at least MIN (default 1) running processes named NAME. The table
(hrSWRunName / hrSWRunStatus) is walked with the device's SNMP vendor poll,
only for devices that configure a process check. Linux (Net-SNMP) and
Windows SNMP agents both implement it; Linux reports the kernel process
name (at most 15 characters), Windows the executable name (e.g. sshd.exe).
Names are compared case-insensitively and exactly; running and runnable
processes count. No table at all means Unknown, never "zero processes".
"""
import re

from .snmp_channels import HOST_SOURCE

PREFIX = "process="
MAX_CHECKS = 16
NAME_ROOT = "1.3.6.1.2.1.25.4.2.1.2"
STATUS_ROOT = "1.3.6.1.2.1.25.4.2.1.7"
ROOTS = ((NAME_ROOT, 2048, "HOST-RESOURCES-MIB hrSWRunName"),
         (STATUS_ROOT, 2048, "HOST-RESOURCES-MIB hrSWRunStatus"))
_TOKEN = re.compile(r"process=([A-Za-z0-9._+\-]{1,64})(?::([0-9]{1,4}))?", re.I)


def configured(dev, *, strict=False):
    """{name: minimum} from the device's ports/markers field."""
    out = {}
    for token in re.split(r"[,\s]+", str((dev or {}).get("monitor_ports") or "")):
        if not token.lower().startswith(PREFIX):
            continue
        m = _TOKEN.fullmatch(token)
        minimum = int(m.group(2) or 1) if m else 0
        if not m or not 1 <= minimum <= 1000 or m.group(1).lower() in out:
            if strict:
                raise ValueError("Use process=NAME or process=NAME:MIN (MIN 1-1000), once per name.")
            continue
        out[m.group(1).lower()] = minimum
    if len(out) > MAX_CHECKS:
        if strict:
            raise ValueError(f"At most {MAX_CHECKS} process checks per device.")
        out = dict(list(out.items())[:MAX_CHECKS])
    return out


def process_measurements(rows, checks, *, include_evidence=False):
    if not checks:
        return []
    values = {str(r["oid"]).lstrip("."): r for r in rows or ()}
    names = {oid[len(NAME_ROOT) + 1:]: r for oid, r in values.items() if oid.startswith(NAME_ROOT + ".")}
    stamps = [r.get("ts") for r in names.values() if isinstance(r.get("ts"), (int, float))]
    observed = min(stamps) if stamps else None
    out = []
    for name, minimum in checks.items():
        matching = []
        for index, row in names.items():
            if str(row["value"]).strip().lower() != name:
                continue
            status = values.get(f"{STATUS_ROOT}.{index}")
            if status is None or str(status["value"]) in ("1", "2"):     # running / runnable
                matching.append(index)
        if not names:
            value, state, message = "", "UNKNOWN", f"{name}: the device did not report a process table (HOST-RESOURCES-MIB)"
        else:
            value = str(len(matching))
            state = "OK" if len(matching) >= minimum else "CRITICAL"
            message = f"{name}: {len(matching)} running, at least {minimum} expected (HOST-RESOURCES-MIB)"
        spec = dict(sensor_type="host.process", resource=name, value=value, unit="processes", status=state,
                    message=message, source=HOST_SOURCE, observed_at=observed,
                    channel_spec={"unit": "processes", "value_from": "value", "status_from": "value"})
        if include_evidence:
            spec["evidence_oids"] = tuple(sorted(f"{NAME_ROOT}.{i}" for i in matching)) or (NAME_ROOT,)
        out.append(spec)
    return out
