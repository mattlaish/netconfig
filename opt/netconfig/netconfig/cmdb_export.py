"""INV-07 CMDB export: chosen fields and scope, CSV or JSON, never credentials.

The field catalog is fixed. Credential references, vault names, monitor
markers (which may name profiles) and free-text notes are not in it, so
they cannot be selected. Hardware fields come from the device's own
ENTITY-MIB report (INV-02) and stay empty when not reported.
"""
import csv
import io
import json
import time

MAX_ROWS = 10000


def _ts(value):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(value)) if isinstance(value, (int, float)) and value else ""


def _tags(dev):
    tags = dev.get("tags") or []
    if isinstance(tags, str):
        try:
            tags = json.loads(tags)
        except ValueError:
            return []
    return [str(t) for t in tags] if isinstance(tags, list) else []


FIELDS = {
    "name": ("Device name", lambda c: c["dev"]["name"]),
    "host": ("Management address", lambda c: c["dev"]["host"]),
    "device_type": ("Type", lambda c: c["dev"].get("device_type") or ""),
    "platform": ("Platform", lambda c: c["dev"].get("platform") or ""),
    "enabled": ("Enabled", lambda c: "yes" if c["dev"].get("enabled") else "no"),
    "tags": ("Tags", lambda c: ";".join(_tags(c["dev"]))),
    "groups": ("Groups", lambda c: ";".join(c["groups"])),
    "sysname": ("SNMP sysName", lambda c: c["facts"].get("sysname") or ""),
    "sysdescr": ("SNMP sysDescr", lambda c: (c["facts"].get("sysdescr") or "")[:300]),
    "sysobjectid": ("SNMP sysObjectID", lambda c: c["facts"].get("sysobjectid") or ""),
    "location": ("SNMP sysLocation", lambda c: c["facts"].get("location") or ""),
    "contact": ("SNMP sysContact", lambda c: c["facts"].get("contact") or ""),
    "reachable": ("Reachable at last poll", lambda c: ("yes" if c["facts"].get("reachable") else "no") if c["facts"] else ""),
    "last_polled": ("Last polled (UTC)", lambda c: _ts(c["facts"].get("last_polled"))),
    "model": ("Model (ENTITY-MIB)", lambda c: c["chassis"].get("model", "")),
    "serial": ("Serial (ENTITY-MIB)", lambda c: c["chassis"].get("serial", "")),
    "software": ("Software version (ENTITY-MIB)", lambda c: c["chassis"].get("sw_rev", "")),
    "created": ("Added (UTC)", lambda c: _ts(c["dev"].get("created"))),
    "updated": ("Changed (UTC)", lambda c: _ts(c["dev"].get("updated"))),
}
DEFAULT_FIELDS = ("name", "host", "device_type", "platform", "groups", "model", "serial", "software", "location")
NEVER = ("secret_ref", "enable_ref", "snmp_ref", "key_path", "monitor_ports", "monitor_urls", "notes",
         "config_collect_command")


def parse_fields(values):
    chosen = [f for f in values if f]
    if not chosen:
        return list(DEFAULT_FIELDS)
    unknown = [f for f in chosen if f not in FIELDS]
    if unknown:
        raise ValueError("Unknown export field(s): " + ", ".join(sorted(set(unknown))[:5]))
    return list(dict.fromkeys(chosen))


def rows(manager, fields, *, group="", tag=""):
    from .web_hardware_inventory import device_inventory
    devices = manager.inv.all()
    membership = {}
    for g in manager.inv.groups():
        for member in manager.inv.group_members(g["name"]):
            membership.setdefault(member, []).append(g["name"])
    if group:
        if group not in {g["name"] for g in manager.inv.groups()}:
            raise ValueError("Choose an existing group.")
        devices = [d for d in devices if group in membership.get(d["name"], [])]
    if tag:
        devices = [d for d in devices if tag in _tags(d)]
    if len(devices) > MAX_ROWS:
        raise ValueError(f"The export is limited to {MAX_ROWS} devices; choose a group or tag.")
    out = []
    for dev in devices:
        need_hw = any(f in fields for f in ("model", "serial", "software"))
        chassis = {}
        if need_hw:
            items = [i for i in device_inventory(manager, dev["name"]) if i["class"] in ("chassis", "stack")]
            chassis = items[0] if items else {}
        ctx = {"dev": dev, "facts": manager.inv.get_facts(dev["name"]) or {},
               "groups": sorted(membership.get(dev["name"], [])), "chassis": chassis}
        out.append({f: FIELDS[f][1](ctx) for f in fields})
    return out


def _safe(value):
    text = "" if value is None else str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


def to_csv(fields, data):
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(fields)
    for row in data:
        writer.writerow([_safe(row[f]) for f in fields])
    return buf.getvalue()


def to_json(fields, data):
    return json.dumps({"fields": fields, "generated_utc": _ts(time.time()), "devices": data}, indent=1)
