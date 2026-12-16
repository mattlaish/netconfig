"""One interface bundle per actual poll; existing scalar alert identities remain."""

import hashlib
import json
import time

from . import service_channels

ALIASES = ("interface.status", "interface.utilization", "interface.errors", "interface.discards")
DEFINITIONS = [
    {
        "id": "oper",
        "label": "Operational state",
        "type": "lookup",
        "unit": "",
        "required": True,
        "lookup": {
            "up": "OK",
            "admin_down": "OK",
            "down": "WARNING",
            "testing": "WARNING",
            "dormant": "WARNING",
            "notPresent": "WARNING",
            "lowerLayerDown": "WARNING",
            "unknown": "UNKNOWN",
        },
    },
    {
        "id": "admin",
        "label": "Administrative state",
        "type": "lookup",
        "unit": "",
        "lookup": {"up": "OK", "down": "OK", "unknown": "UNKNOWN"},
    },
    *[
        {"id": key, "label": label, "type": "number", "unit": unit}
        for key, label, unit in (
            ("in_bps", "Incoming", "bps"),
            ("out_bps", "Outgoing", "bps"),
            ("in_utilization", "Incoming utilization", "%"),
            ("out_utilization", "Outgoing utilization", "%"),
            ("in_errors_ps", "Incoming errors", "/s"),
            ("out_errors_ps", "Outgoing errors", "/s"),
            ("in_discards_ps", "Incoming discards", "/s"),
            ("out_discards_ps", "Outgoing discards", "/s"),
        )
    ],
]
DEFAULT_LIMITS = {
    **{key: {"warning_above": 80, "critical_above": 95} for key in ("in_utilization", "out_utilization")},
    **{
        key: {"warning_above": 0}
        for key in ("in_errors_ps", "out_errors_ps", "in_discards_ps", "out_discards_ps")
    },
}
RANK = {"OK": 0, "UNKNOWN": 1, "WARNING": 2, "CRITICAL": 3}


def link_alert_selected(manager, device, resource):
    """An operator-selected operational-state rule, not inferred port role."""
    item = manager.channels.for_device(device, "interface.status", resource)
    return bool(item and "oper" in item["limits"])


def context(dev):
    return hashlib.sha256(
        json.dumps([dev["host"], dev.get("snmp_version"), dev.get("snmp_ref")]).encode()
    ).hexdigest()


def observation_context(dev, state):
    return hashlib.sha256(
        ((state.get("source") or context(dev)) + json.dumps([state.get("identity_digest", state.get("identity", [])), state.get("generation", 0)])).encode()
    ).hexdigest()


def channel_values(row, data):
    oper = str(row.get("oper") or "unknown")
    if row.get("admin") == "down" and oper in {"down", "unknown", ""}:
        oper = "admin_down"
    values = {
        "oper": oper if oper in DEFINITIONS[0]["lookup"] else "unknown",
        "admin": row.get("admin") if row.get("admin") in {"up", "down"} else "unknown",
    }
    speed = data["speed"]
    for direction in ("in", "out"):
        rate = data["rates"][direction + "_octets"]
        values[direction + "_bps"] = rate
        values[direction + "_utilization"] = (
            rate / speed * 100 if rate is not None and speed else None
        )
        for category in ("errors", "discards"):
            values[direction + "_" + category + "_ps"] = data["rates"][direction + "_" + category]
    notes = "; ".join(dict.fromkeys(v for v in data["reasons"].values() if v))
    return values, notes


class InterfaceChannels:
    def __init__(self, manager):
        self.manager = manager

    def current(self, device, kind, resource, now=None, *, bundle=False):
        if kind not in ALIASES:
            return None
        m = self.manager
        item = m.channels.for_device(device, "interface.status", resource)
        if not item:
            return None
        dev = m.inv.get(device)
        row = m.db.conn.execute(
            "SELECT ts,payload FROM interface_counter_state WHERE device=? AND ifindex=?", (device, resource)
        ).fetchone()
        if not dev or not dev["enabled"] or not dev.get("snmp_version") or row is None:
            return {"state": "paused", "item": item, "reason": "Interface monitoring is disabled or removed."}
        state = json.loads(row["payload"])
        facts = m.inv.get_facts(device) or {}
        now = time.time() if now is None else float(now)
        from .site_snmp_controller import observation_source, interface_source, system_state, ownership
        if ownership(m, device):
            from .site_stop_checks import current_gate
            gate = current_gate(m, device, row["ts"], now)
            if gate:
                return {"state":gate["state"],"bundle_availability":gate["state"],"item":item,"reason":gate["reason"]}
        else:
            from .stop_checks import presentation, SNMP_BUNDLE_KEY
            status = presentation(m, device, row["ts"], now, key=SNMP_BUNDLE_KEY)
            if status:
                return {"state":status,"bundle_availability":status,"item":item,
                        "reason":"Central SNMP bundle held or awaiting a post-hold observation."}
        source = observation_source(m, dev, "interfaces", row["ts"])
        fresh = (
            source is not None and (not state.get("source") or state["source"] == interface_source(dev,source))
            and system_state(m, device) != "unknown"
            and item["result_revision"] == item["revision"]
            and item["context_key"] == observation_context(dev, state)
            and row["ts"] == item["observed_at"]
            and 0 <= now - row["ts"] <= max(60, 3 * int(m.settings.get("snmp_poll_interval") or 300))
            and (not facts or bool(facts.get("reachable")))
        )
        oper = item["values"].get("oper")
        availability = (
            ("up" if oper == "up" else "down") if fresh and oper not in {None, "unknown"} else "unknown"
        )
        bundle_availability = availability
        if not bundle and fresh:
            keys = {
                "interface.status": ("oper",),
                "interface.utilization": ("in_utilization", "out_utilization"),
                "interface.errors": ("in_errors_ps", "out_errors_ps"),
                "interface.discards": ("in_discards_ps", "out_discards_ps"),
            }[kind]
            if kind == "interface.utilization":
                keys = tuple(keys) + tuple(k for k in ("in_bps", "out_bps") if k in item["limits"])
            states = item["evaluation"].get("states", {})
            if max((states.get(k, "UNKNOWN") for k in keys), key=RANK.get) == "UNKNOWN":
                availability = "unknown"
        reason = (
            ""
            if availability in {"up", "down"}
            else "No current confirmed measurement; wait for valid observations after any setting change or counter reset."
        )
        return {"state": availability, "bundle_availability": bundle_availability, "item": item, "reason": reason}

    def invalidate(self, device, resource=None):
        sql = "UPDATE channel_sensors SET result_revision='' WHERE device=? AND sensor_type='interface.status'"
        args = (device,)
        if resource is not None:
            sql += ' AND resource=?'
            args += (resource,)
        self.manager.db.conn.execute(sql, args)
        self.manager.db.conn.commit()

    def refresh(self, device):
        m = self.manager
        dev = m.inv.get(device)
        rows = m.inv.get_interfaces(device)
        typed = [r for r in rows if r.get("counter_state")]
        if not typed:
            return None  # Legacy direct-DB/standalone evidence keeps its old reader.
        for row in typed:
            data = row["counter_state"]
            if data["ts"] != row["ts"]:
                continue
            from .site_snmp_controller import observation_source, interface_source
            source = observation_source(m, dev, "interfaces", row["ts"])
            if source is None or (data.get("source") and data["source"] != interface_source(dev,source)):
                self.invalidate(device, row["ifindex"])
                continue
            old = m.channels.for_device(device, "interface.status", row["ifindex"])
            if old and old["observed_at"] > row["ts"]:
                continue
            values, notes = channel_values(row, data)
            oper = values["oper"]
            saved = m.channels.record(
                sensor_type="interface.status",
                device=device,
                resource=row["ifindex"],
                definitions=DEFINITIONS,
                values=values,
                primary="oper",
                default_limits={},  # New ports collect only; existing saved policies remain intact.
                observed_at=row["ts"],
                context_key=observation_context(dev, data),
                source_key="interface:" + (source or observation_context(dev, data)),
                observer=":".join(source.split(":")[:2]) if source else str(getattr(m, "cluster_node_id", "controller")),
                message=str(row["descr"]) + (". " + notes if notes else ""),
                max_gap_seconds=max(60, min(259200, 3 * int(m.settings.get("snmp_poll_interval") or 300))),
                sample_token="interface:" + ((source + ":") if source else "") + str(row["ts"]),
            )
            if not saved["projection_allowed"]:
                continue
            states = saved["channel_states"]
            policy = m.channels.get(saved["bundle_id"])["limits"]
            utilization_keys = ("in_utilization", "out_utilization") + tuple(
                k for k in ("in_bps", "out_bps") if k in policy
            )

            def worst(keys, states=states):
                return max((states[k] for k in keys), key=RANK.get)

            def combined_raw(category, data=data):
                raw = [data["counters"][direction + "_" + category] for direction in ("in", "out")]
                return "" if any(v is None for v in raw) else str(sum(int(v) for v in raw))

            utils = [values[k] for k in ("in_utilization", "out_utilization") if values[k] is not None]
            specs = [
                (
                    "interface.status",
                    "UP" if oper == "up" else "DOWN" if oper == "admin_down" else row["oper"],
                    "",
                    states["oper"],
                ),
                (
                    "interface.utilization",
                    "" if not utils else f"{max(utils):.2f}",
                    "%",
                    worst(utilization_keys),
                ),
                (
                    "interface.errors",
                    combined_raw("errors"),
                    "count",
                    worst(("in_errors_ps", "out_errors_ps")),
                ),
                (
                    "interface.discards",
                    combined_raw("discards"),
                    "count",
                    worst(("in_discards_ps", "out_discards_ps")),
                ),
            ]
            for kind, value, unit, status in specs:
                previous = m.db.conn.execute(
                    "SELECT * FROM sensors WHERE device=? AND sensor_type=? AND resource=?",
                    (device, kind, row["ifindex"]),
                ).fetchone()
                spec = dict(
                    device=device,
                    sensor_type=kind,
                    resource=row["ifindex"],
                    value=value,
                    unit=unit,
                    status=status,
                    message=saved["message"] + " " + kind + ": " + status,
                    source="interface_channels",
                    observed_at=row["ts"],
                    bundle_id=saved["bundle_id"],
                    sample_token="interface:" + ((source + ":") if source else "") + str(row["ts"]),
                    threshold=json.dumps(m.channels.get(saved["bundle_id"])["limits"], sort_keys=True),
                )
                if not (saved["replayed"] and previous and previous["updated_at"] >= row["ts"]):
                    m.sensors.upsert(
                        kind,
                        device=device,
                        resource=row["ifindex"],
                        value=value,
                        unit=unit,
                        status=status,
                        message=spec["message"],
                        source="interface_channels",
                        threshold=spec["threshold"],
                        observed_at=row["ts"],
                        status_normalized=True,
                    )
                if previous is None or previous["status"] == status:
                    current = m.db.conn.execute(
                        "SELECT * FROM sensors WHERE device=? AND sensor_type=? AND resource=?",
                        (device, kind, row["ifindex"]),
                    ).fetchone()
                    service_channels.repair_alert_projection(m, spec, dict(current) if current else None)
        m.sensors._prune_resources(device, ALIASES, {r["ifindex"] for r in rows})
        return m.sensors.list(device=device)
