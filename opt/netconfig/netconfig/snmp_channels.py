"""Typed saved SNMP measurements; no additional walks or historical backfill."""

import hashlib
import json
import math
import re
import time
from dataclasses import asdict

from . import service_channels

HOST_SOURCE = "snmp-host-mib"
HOST_PREFIX = "snmp.host."


def number(value):
    from .service_channels import number as adapter_number
    return adapter_number(value)


def profile_key(profile):
    if profile is None:
        return HOST_SOURCE
    data = asdict(profile)
    data.pop("source_path", None)
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def context(dev, profile):
    return hashlib.sha256(
        json.dumps(
            [dev["host"], dev.get("snmp_version"), dev.get("snmp_ref"), profile_key(profile)], sort_keys=True
        ).encode()
    ).hexdigest()


def host_measurements(rows, *, include_evidence=False):
    """Standard HOST-RESOURCES-MIB semantics; opaque OIDs are never guessed."""
    values = {str(r["oid"]).lstrip("."): r for r in rows}
    out = []
    cpu = "1.3.6.1.2.1.25.3.3.1.2."
    storage = "1.3.6.1.2.1.25.2.3.1."
    for oid, row in list(values.items())[:8192]:
        if oid.startswith(cpu):
            value = number(row["value"])
            out.append(
                dict(
                    sensor_type=HOST_PREFIX + "cpu",
                    resource=oid[len(cpu) :],
                    value="" if value is None else str(row["value"]),
                    unit="%",
                    status="OK" if value is not None and 0 <= value <= 100 else "UNKNOWN",
                    message="HOST-RESOURCES-MIB processor load",
                    source=HOST_SOURCE,
                    observed_at=row.get("ts"),
                    channel_spec={"numeric": {"minimum": 0, "maximum": 100}, "status": "OK"},
                )
            )
            if include_evidence:
                out[-1]["evidence_oids"] = (oid,)
    indexes = sorted({o[len(storage + "5.") :] for o in values if o.startswith(storage + "5.")})[:256]
    for index in indexes:
        fields = {col: values.get(storage + str(col) + "." + index) for col in (2, 3, 4, 5, 6)}
        if not all(fields[k] for k in (2, 4, 5, 6)):
            continue
        kind = str(fields[2]["value"]).lstrip(".")
        if kind not in {"1.3.6.1.2.1.25.2.1.2", "1.3.6.1.2.1.25.2.1.4"}:
            continue  # RAM and fixed disks only; do not count virtual memory as RAM.
        unit, total, used = (number(fields[k]["value"]) for k in (4, 5, 6))
        valid = (
            unit is not None
            and total is not None
            and used is not None
            and unit > 0
            and total > 0
            and 0 <= used <= total
        )
        pct = used / total * 100 if valid else None
        label = str((fields[3] or {}).get("value") or index)
        spec = dict(
            sensor_type=HOST_PREFIX + ("memory" if kind.endswith(".2") else "disk"),
            resource=index,
            value="" if pct is None else f"{pct:.6g}",
            unit="%",
            status="OK" if valid else "UNKNOWN",
            message=label[:200],
            source=HOST_SOURCE,
            observed_at=min(fields[k]["ts"] for k in (2, 4, 5, 6)),
            channel_spec={"numeric": {"minimum": 0, "maximum": 100}, "status": "OK"},
        )
        if valid and total * unit / 1024**3 <= 1e12:
            spec["channel_values"] = {
                "used_gib": used * unit / 1024**3,
                "capacity_gib": total * unit / 1024**3,
            }
        if include_evidence:
            spec["evidence_oids"] = tuple(storage+str(k)+"."+index for k in sorted(fields) if fields[k] is not None)
        out.append(spec)
    return out


def definition(spec):
    if not re.fullmatch(r"[a-z][a-z0-9_.]{1,63}", spec["sensor_type"]):
        return None
    declared = spec.get("channel_spec") or {}
    unit = str(spec.get("unit") or "")
    if len(unit) > 24:
        return None
    numeric = declared.get("numeric")
    # Only declared numeric semantics / units / explicit table readings.
    if numeric or unit or (declared.get("value_from") and not declared.get("value_map")):
        channels = [{"id": "value", "label": "Value", "type": "number", "unit": unit[:24], "required": True}]
        if spec.get("source") == HOST_SOURCE and spec["sensor_type"].endswith(("memory", "disk")):
            channels += [
                {"id": k, "label": label, "type": "number", "unit": "GiB"}
                for k, label in (("used_gib", "Used space"), ("capacity_gib", "Capacity"))
            ]
        if declared.get("status_from") and not numeric:
            channels.append(
                {
                    "id": "health",
                    "label": "Device health",
                    "type": "lookup",
                    "unit": "",
                    "required": True,
                    "lookup": {s: s for s in ("OK", "WARNING", "CRITICAL", "UNKNOWN")},
                }
            )
        return channels
    mapped = declared.get("value_map") or {}
    states = declared.get("status_map") or {}
    if mapped and states and declared.get("status_from") == declared.get("value_from"):
        lookup = {}
        for raw, shown in mapped.items():
            state = states.get(raw, "UNKNOWN")
            if shown in lookup and lookup[shown] != state:
                return None
            lookup[shown] = state
        if 1 <= len(lookup) <= 32 and all(len(str(k)) <= 128 for k in lookup):
            return [
                {
                    "id": "value",
                    "label": "State",
                    "type": "lookup",
                    "unit": "",
                    "required": True,
                    "lookup": lookup,
                }
            ]
    return None


def channel_values(spec, definitions):
    declared = spec.get("channel_spec") or {}
    values = {"value": number(spec["value"]) if definitions[0]["type"] == "number" else spec["value"]}
    if (
        "minimum" in (declared.get("numeric") or {})
        and values["value"] is not None
        and values["value"] < declared["numeric"]["minimum"]
    ):
        values["value"] = None
    if (
        "maximum" in (declared.get("numeric") or {})
        and values["value"] is not None
        and values["value"] > declared["numeric"]["maximum"]
    ):
        values["value"] = None
    for channel in definitions[1:]:
        key = channel["id"]
        values[key] = spec["status"] if key == "health" else spec.get("channel_values", {}).get(key)
    limits = {
        k: v
        for k, v in (declared.get("numeric") or {}).items()
        if k.startswith(("warning_", "critical_"))
    }
    return values, limits


class SnmpChannels:
    def __init__(self, manager):
        self.manager = manager

    def current(self, device, sensor_type, resource, now=None):
        m = self.manager
        item = m.channels.for_device(device, sensor_type, resource)
        if not item or not str(item.get("source_key") or "").startswith("snmp:"):
            return None
        dev = m.inv.get(device)
        row = m.db.conn.execute(
            "SELECT * FROM sensors WHERE device=? AND sensor_type=? AND resource=?",
            (device, sensor_type, resource),
        ).fetchone()
        if not dev or not dev["enabled"] or not dev.get("snmp_version") or not row:
            return {
                "state": "paused",
                "item": item,
                "reason": "Monitoring is disabled, removed or no longer matches the active profile.",
            }
        facts = m.inv.get_facts(device) or {}
        profile = m.vendor_profiles.match(facts.get("sysobjectid", ""))
        if not facts and str(row["source"]).startswith("vendor-profile:"):
            profile = m.vendor_profiles.profiles.get(str(row["source"]).split("/", 1)[0][15:])
        if str(row["source"]).startswith("vendor-profile:") and (
            profile is None or not str(row["source"]).startswith("vendor-profile:" + profile.id + "/")
        ):
            return {
                "state": "paused",
                "item": item,
                "reason": "Monitoring is disabled, removed or no longer matches the active profile.",
            }
        expected = context(dev, None if row["source"] == HOST_SOURCE else profile)
        budget = max(900, int(m.settings.get("snmp_poll_interval") or 0) * 30)
        now = time.time() if now is None else float(now)
        from .site_snmp_controller import ownership
        if ownership(m, device):
            from .site_stop_checks import current_gate
            gate = current_gate(m, device, item["observed_at"], now)
            if gate:
                return {"state":gate["state"],"item":item,"reason":gate["reason"]}
        else:
            from .stop_checks import presentation, SNMP_BUNDLE_KEY
            state = presentation(m, device, item["observed_at"], now, key=SNMP_BUNDLE_KEY)
            if state:
                return {"state":state,"item":item,"reason":"Central SNMP bundle held or awaiting a post-hold observation."}
        valid = item["values"].get("value") is not None
        if item["channels"][0]["type"] == "lookup":
            valid = (
                item["channels"][0]["lookup"].get(str(item["values"].get("value")), "UNKNOWN") != "UNKNOWN"
            )
        poll = m.db.get_mib_poll_status(device) or {}
        omitted_during_failure = bool(poll.get("error")) and item["observed_at"] < float(poll.get("ts") or 0)
        from .site_snmp_controller import observation_source, system_state
        source = observation_source(m, dev, "vendor", item["observed_at"])
        fresh = (
            source is not None and item["source_key"] == "snmp:" + (source or dev["host"])
            and system_state(m, device) != "unknown"
            and not omitted_during_failure
            and valid
            and item["context_key"] == expected
            and item["result_revision"] == item["revision"]
            and row["updated_at"] == item["observed_at"]
            and 0 <= now - item["observed_at"] <= budget
            and (not facts or bool(facts.get("reachable")))
        )
        reason = ""
        if not fresh:
            reason = "The saved observation is outdated, invalid, awaiting a new check after a policy/target change, or its SNMP poll failed."
            if profile and str(row["source"]).startswith("vendor-profile:"):
                specs = [*profile.metrics, *(s for table in profile.tables for s in table["sensors"])]
                candidates = [
                    definition(
                        dict(
                            sensor_type=s["sensor_type"],
                            resource=resource,
                            unit=s.get("unit", ""),
                            channel_spec=s,
                        )
                    )
                    for s in specs
                    if s["sensor_type"] == sensor_type
                ]
                if candidates and item["channels"] not in candidates:
                    reason = "Profile channel definitions changed. Review the measurement schema; saved history and policy have been retained."
        return {"state": "up" if fresh else "unknown", "item": item, "reason": reason}

    def project(self, device, profile, specs):
        m = self.manager
        dev = m.inv.get(device)
        result = []
        for spec in specs:
            ts = spec.get("observed_at")
            definitions = definition(spec)
            if ts is None or not definitions:
                result.append(spec)
                continue
            from .site_snmp_controller import observation_source
            source = observation_source(m, dev, "vendor", ts)
            if source is None:
                result.append(dict(spec, skip_update=True))
                continue
            old = m.channels.for_device(device, spec["sensor_type"], spec["resource"])
            # An upgraded legacy snapshot can be newer than its source. Wait for
            # a genuinely new sample instead of inventing time or reinterpreting it.
            previous = m.db.conn.execute(
                "SELECT * FROM sensors WHERE device=? AND sensor_type=? AND resource=?",
                (device, spec["sensor_type"], spec["resource"]),
            ).fetchone()
            if previous and previous["updated_at"] > ts:
                result.append(dict(spec, skip_update=True))
                continue
            if old and old["observed_at"] > ts:
                result.append(dict(spec, skip_update=True))
                continue
            # A changed declared schema cannot silently replace policy or history.
            if old and old["channels"] != definitions:
                result.append(dict(spec, skip_update=True))
                continue
            values, limits = channel_values(spec, definitions)
            active_limits = old["limits"] if old else {"value": limits}
            bounded = any(k.startswith(("warning_", "critical_")) for k in active_limits.get("value", {}))
            base = {"value": spec["status"]} if spec["status"] in {"WARNING", "CRITICAL"} else None
            if (
                spec["status"] == "UNKNOWN"
                and not bounded
                and len(definitions) == 1
                and definitions[0]["type"] == "number"
            ):
                base = {"value": "UNKNOWN"}
            saved = m.channels.record(
                sensor_type=spec["sensor_type"],
                device=device,
                resource=spec["resource"],
                definitions=definitions,
                values=values,
                primary="value",
                default_limits={"value": limits} if limits else {},
                base_states=base,
                observed_at=ts,
                context_key=context(dev, profile if spec["source"] != HOST_SOURCE else None),
                source_key="snmp:" + (source or dev["host"]),
                observer=":".join(source.split(":")[:2]) if source else str(getattr(m, "cluster_node_id", "controller")),
                message=spec["message"],
                max_gap_seconds=max(900, min(259200, int(m.settings.get("snmp_poll_interval") or 0) * 30)),
                sample_token="snmp:" + ((source + ":") if source else "") + str(ts),
            )
            if not saved["projection_allowed"]:
                result.append(dict(spec, skip_update=True))
                continue
            new = dict(
                spec,
                device=device,
                status=saved["status"],
                message=saved["message"],
                observed_at=saved["observed_at"],
                bundle_id=saved["bundle_id"],
                sample_token="snmp:" + ((source + ":") if source else "") + str(ts),
            )
            policy = m.channels.get(saved["bundle_id"])["limits"]
            if policy:
                new["threshold"] = (
                    str(spec.get("threshold") or "")
                    + "; Channel policy: "
                    + json.dumps(policy, sort_keys=True)
                ).strip("; ")
            if (
                spec["status"] == "UNKNOWN"
                and values["value"] is not None
                and not policy
                and len(definitions) == 1
                and definitions[0]["type"] == "number"
            ):
                new["status"] = "UNKNOWN"
            if saved["replayed"] and previous:
                # Preserve the scalar API representation (including decimal text).
                new.update({k: previous[k] for k in ("value", "unit", "status", "message", "threshold")})
            new["repair_required"] = previous is None or previous["status"] == new["status"]
            result.append(new)
        return result

    def complete(self, device, specs):
        for spec in specs:
            if not spec.get("repair_required") or spec.get("skip_update"):
                continue
            row = self.manager.db.conn.execute(
                "SELECT * FROM sensors WHERE device=? AND sensor_type=? AND resource=?",
                (device, spec["sensor_type"], spec["resource"]),
            ).fetchone()
            service_channels.repair_alert_projection(self.manager, spec, dict(row) if row else None)

    def invalidate(self, device):
        # Invalidate the evaluation epoch, not the sample token. A cached retry
        # stays cached; only a genuinely new observation restarts confirmation.
        self.manager.db.conn.execute(
            "UPDATE channel_sensors SET result_revision='' WHERE device=? AND "
            "id IN (SELECT sensor_id FROM channel_conditions WHERE substr(source_key,1,5)='snmp:')",
            (device,),
        )
        self.manager.db.conn.commit()

    def can_prune(self, device):
        poll = self.manager.db.get_mib_poll_status(device) or {}
        if poll.get("error"):
            return False
        from .site_snmp_controller import observation_source, ownership, marker
        if ownership(self.manager,device) or marker(self.manager,device,"vendor"):
            return bool(poll and observation_source(self.manager,{"name":device},"vendor",poll.get("ts")) is not None)
        return True
