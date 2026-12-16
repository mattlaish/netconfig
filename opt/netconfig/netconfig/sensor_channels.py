"""Typed channels on a stable Sensor, one bounded JSON observation per check."""

from __future__ import annotations

import hashlib
import json
import math
import re
import time
import uuid

from .history_policy import history_since, history_space_available
from .history_rollup import read_daily

STATES = {"OK", "WARNING", "CRITICAL", "UNKNOWN"}
LIMITS = {
    "warning_above",
    "warning_below",
    "critical_above",
    "critical_below",
    "hysteresis",
    "trigger_seconds",
    "recovery_seconds",
}
TIMING = {"trigger_seconds", "recovery_seconds"}
RANK = {"OK": 0, "UNKNOWN": 1, "WARNING": 2, "CRITICAL": 3}


def numeric(value):
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and abs(value) <= 1e12
        and math.isfinite(value)
    )


def validate_definitions(definitions):
    if not isinstance(definitions, list) or not 1 <= len(definitions) <= 32:
        raise ValueError("Use between 1 and 32 channels.")
    seen = set()
    for d in definitions:
        if not isinstance(d, dict):
            raise ValueError("Each channel needs a definition.")
        key = d.get("id", "")
        if not isinstance(key, str) or not re.fullmatch(r"[a-z][a-z0-9_]{0,31}", key) or key in seen:
            raise ValueError("Channel IDs must be unique stable names.")
        seen.add(key)
        if not isinstance(d.get("type"), str) or d.get("type") not in {"number", "boolean", "lookup"}:
            raise ValueError("Unsupported channel type.")
        if (not isinstance(d.get("label", ""), str) or len(d.get("label", "")) > 100
                or not isinstance(d.get("unit", ""), str) or len(d.get("unit", "")) > 24
                or not isinstance(d.get("required", False), bool)):
            raise ValueError("Invalid channel label, unit or required flag.")
        lookup = d.get("lookup", {})
        if (
            not isinstance(lookup, dict)
            or len(lookup) > 32
            or any(not isinstance(k, str) or len(k) > 128 or not isinstance(v, str) or v not in STATES
                   for k, v in lookup.items())
        ):
            raise ValueError("Invalid channel status lookup.")
    if len(json.dumps(definitions, allow_nan=False).encode()) > 16384:
        raise ValueError("Channel definitions exceed their size limit.")
    return {d["id"]: d for d in definitions}


def validate_limits(definitions, limits):
    by_id = validate_definitions(definitions)
    if not isinstance(limits, dict) or set(limits) - by_id.keys():
        raise ValueError("Unknown channel in limits.")
    for key, rules in limits.items():
        if (
            not isinstance(rules, dict)
            or set(rules) - LIMITS
            or (by_id[key]["type"] != "number" and set(rules) - TIMING)
        ):
            raise ValueError(
                "Only numeric channels accept numeric limits and hysteresis; other channels accept confirmation times."
            )
        if any(not numeric(v) for v in rules.values()):
            raise ValueError("Channel limits must be finite numbers.")
        if any(not 0 <= rules[k] <= 86400 for k in TIMING if k in rules):
            raise ValueError("Confirmation times must be 0–86400 seconds.")
        if rules.get("hysteresis", 0) < 0:
            raise ValueError("Recovery margin must not be negative.")
        for severity in ("warning", "critical"):
            low, high = rules.get(severity + "_below"), rules.get(severity + "_above")
            if low is not None and high is not None and low + 2 * rules.get("hysteresis", 0) >= high:
                raise ValueError("Lower/upper limits and recovery margin must leave a safe range.")
        if (
            "critical_above" in rules
            and "warning_above" in rules
            and rules["critical_above"] < rules["warning_above"]
        ):
            raise ValueError("Upper critical limit must not be below warning.")
        if (
            "critical_below" in rules
            and "warning_below" in rules
            and rules["critical_below"] > rules["warning_below"]
        ):
            raise ValueError("Lower critical limit must not be above warning.")
    return limits


def evaluate(definitions, values, limits, quality="valid"):
    by_id = validate_definitions(definitions)
    validate_limits(definitions, limits)
    if not isinstance(values, dict) or set(values) - by_id.keys():
        raise ValueError("Result contains unknown channels.")
    if not isinstance(quality, str) or quality not in {"valid", "unknown"}:
        raise ValueError("Invalid result quality.")
    normalized, states = {}, {}
    for key, d in by_id.items():
        value = values.get(key)
        kind = d["type"]
        if value is not None and not (
            (kind == "number" and numeric(value))
            or (kind == "boolean" and isinstance(value, bool))
            or (kind == "lookup" and isinstance(value, str) and len(value) <= 128)
        ):
            raise ValueError("Wrong value type for channel " + key)
        if quality == "unknown":
            value = None
        normalized[key] = value
        state = "UNKNOWN" if value is None else "OK"
        if value is not None:
            lookup = d.get("lookup", {})
            if lookup or kind == "lookup":
                state = lookup.get(str(value).lower() if kind == "boolean" else str(value), "UNKNOWN")
            if kind == "number":
                rules = limits.get(key, {})
                for severity, prefix in (("WARNING", "warning"), ("CRITICAL", "critical")):
                    if (prefix + "_above" in rules and value > rules[prefix + "_above"]) or (
                        prefix + "_below" in rules and value < rules[prefix + "_below"]
                    ):
                        state = severity
        states[key] = state
    return normalized, states, aggregate_states(definitions, states, limits, quality)


def aggregate_states(definitions, states, limits, quality="valid"):
    considered = [
        states[d["id"]]
        for d in definitions
        if d.get("required", False) or d["id"] in limits or states[d["id"]] in {"WARNING", "CRITICAL"}
    ]
    aggregate = max(considered or list(states.values()), key=RANK.get)
    if quality == "unknown":
        aggregate = "UNKNOWN"
    return aggregate


def primary_result(item, *, current):
    """One selected primary contract; saved values are not live after a policy edit.

    Legacy scalar alert identities and metric values remain separate. A source
    freshness decision is supplied by the existing adapter, not inferred here.
    """
    primary = item["primary_channel"]
    definition = next(d for d in item["channels"] if d["id"] == primary)
    current_epoch = bool(current and item["result_revision"] == item["revision"])
    value = item["values"].get(primary) if current_epoch else None
    # A current bundle can lack its selected measurement (e.g. first counter
    # sample). A missing primary is not a fresh value, even with a fresh poll.
    fresh = current_epoch and value is not None
    state = item.get("evaluation", {}).get("states", {}).get(primary, "UNKNOWN") if fresh else "UNKNOWN"
    return {"id": primary, "label": definition.get("label", primary),
            "unit": definition.get("unit", ""), "value": value, "status": state,
            "fresh": fresh, "observed_at": item["observed_at"] if fresh else None,
            "revision": item["revision"]}


def _sample_token(value):
    if not isinstance(value, str) or len(value) > 256:
        raise ValueError("Invalid sample token.")
    return value


def _sample_id(ident, token):
    return hashlib.sha256((ident + "|" + token).encode()).hexdigest()


def _sample_identity(values, quality, now, context, source):
    # Only acquired evidence, not mutable thresholds, derived messages or the
    # process that happens to retry projection. JSON types remain distinct.
    return hashlib.sha256(json.dumps([values, quality, now, context, source],
                                    sort_keys=True, allow_nan=False, separators=(",", ":")).encode()).hexdigest()


class SensorChannels:
    def __init__(self, manager):
        self.manager, self.conn = manager, manager.db.conn

    def list(self, device=None, limit=200):
        limit = max(1, min(int(limit), 500))
        rows = self.conn.execute(
            "SELECT s.*, c.state_json AS evaluation_json, c.revision AS evaluation_revision, c.source_key AS source_key FROM channel_sensors s LEFT JOIN channel_conditions c ON c.sensor_id=s.id"
            + (" WHERE device=?" if device else "")
            + " ORDER BY device,sensor_type,resource LIMIT ?",
            (device, limit) if device else (limit,),
        ).fetchall()
        return [self.decode(dict(row)) for row in rows]

    def get(self, ident):
        row = self.conn.execute(
            "SELECT s.*, c.state_json AS evaluation_json, c.revision AS evaluation_revision, c.source_key AS source_key FROM channel_sensors s LEFT JOIN channel_conditions c ON c.sensor_id=s.id WHERE s.id=?",
            (ident,),
        ).fetchone()
        return self.decode(dict(row)) if row else None

    def for_device(self, device, sensor_type="network.ping", resource="icmp"):
        row = self.conn.execute(
            "SELECT s.*, c.state_json AS evaluation_json, c.revision AS evaluation_revision, c.source_key AS source_key FROM channel_sensors s LEFT JOIN channel_conditions c ON c.sensor_id=s.id WHERE device=? AND sensor_type=? AND resource=?",
            (device, sensor_type, resource),
        ).fetchone()
        return self.decode(dict(row)) if row else None

    @staticmethod
    def decode(row):
        row["channels"] = json.loads(row.pop("definitions"))
        row["values"] = json.loads(row.pop("values_json"))
        row["limits"] = json.loads(row.pop("limits_json"))
        evaluation = row.pop("evaluation_json", None)
        revision = row.pop("evaluation_revision", None)
        row["evaluation"] = json.loads(evaluation) if evaluation and revision == row["revision"] else {}
        return row

    def record(
        self,
        *,
        sensor_type,
        device,
        resource,
        definitions,
        values,
        primary,
        default_limits=None,
        quality="valid",
        message="",
        observed_at=None,
        context_key="",
        observer="",
        source_key=None,
        max_gap_seconds=180,
        base_states=None,
        sample_token="",
    ):
        from .site_collectors import atomic

        by_id = validate_definitions(definitions)
        if primary not in by_id or not re.fullmatch(r"[a-z][a-z0-9_.]{1,63}", sensor_type):
            raise ValueError("Invalid sensor identity or primary channel.")
        if len(resource) > 1024 or not self.manager.inv.get(device):
            raise ValueError("Unknown device or invalid resource.")
        limits = validate_limits(definitions, default_limits or {})
        encoded = json.dumps(definitions, sort_keys=True)
        schema = hashlib.sha256(encoded.encode()).hexdigest()
        now = time.time() if observed_at is None else float(observed_at)
        if not math.isfinite(now) or now < 0 or now > time.time() + 30:
            raise ValueError("Invalid observation time.")
        message = str(message)[:1000]
        observer = str(observer)[:128]
        source_key = str(observer if source_key is None else source_key)[:256]
        context_key = str(context_key)[:128]
        sample_token = _sample_token(sample_token)
        if not numeric(max_gap_seconds) or not 1 <= max_gap_seconds <= 259200:
            raise ValueError("Invalid maximum sample gap.")
        with atomic(self.manager) as conn:
            # Existing targets require a lookup, not a redundant INSERT and
            # freshly generated UUID on every observation. Keep the unique key
            # and locked reread for concurrent first collection.
            suffix = " FOR UPDATE" if getattr(self.manager.db, "dialect", "sqlite") == "postgres" else ""
            sql = "SELECT * FROM channel_sensors WHERE sensor_type=? AND device=? AND resource=?" + suffix
            key = (sensor_type, device, resource)
            existing = conn.execute(sql, key).fetchone()
            if existing is None:
                conn.execute(
                    "INSERT INTO channel_sensors(id,sensor_type,device,resource,primary_channel,definitions,"
                    "limits_json,revision) VALUES(?,?,?,?,?,?,?,?) "
                    "ON CONFLICT(sensor_type,device,resource) DO NOTHING",
                    (uuid.uuid4().hex, sensor_type, device, resource, primary, encoded,
                     json.dumps(limits), uuid.uuid4().hex),
                )
                existing = conn.execute(sql, key).fetchone()
            row = dict(existing)
            if now < row["observed_at"]:
                raise ValueError("Older observations cannot overwrite current Sensor state.")
            ident = row["id"]
            if row["definitions"] != encoded:
                raise ValueError("Channel schema changed; review a migration before collecting it.")
            primary = row["primary_channel"]
            limits = json.loads(row["limits_json"])
            old = conn.execute("SELECT * FROM channel_conditions WHERE sensor_id=?", (ident,)).fetchone()
            old_evaluation = json.loads(old["state_json"]) if old else {}
            vals, raw_states, _status = evaluate(definitions, values, limits, quality)
            if base_states is not None:
                if (
                    not isinstance(base_states, dict)
                    or set(base_states) - by_id.keys()
                    or any(not isinstance(v, str) or v not in STATES for v in base_states.values())
                ):
                    raise ValueError("Invalid collector channel states.")
            identity = _sample_identity(vals, quality, now, context_key, source_key)
            if sample_token and old_evaluation.get("sample_token") == sample_token:
                # The token is a write-once observation identity, not a license
                # to reinterpret a cached sample using a different source/value.
                previous_identity = old_evaluation.get("sample_identity")
                if (old["source_key"] != source_key or old["context_key"] != context_key
                        or row["observed_at"] != now or json.loads(row["values_json"]) != vals
                        or (previous_identity is not None and previous_identity != identity)):
                    raise ValueError("Conflicting reuse of a Sensor sample token.")
                return self._result(
                    row, by_id, json.loads(row["values_json"]),
                    old_evaluation.get("states", {}), replayed=True,
                )
            if sample_token and conn.execute(
                    "SELECT 1 FROM sensor_channel_samples WHERE sample_id=?",
                    (_sample_id(ident, sample_token),)).fetchone():
                # Do not advance the current projection on a retained older or
                # history-only token, even if a caller supplies a newer time.
                raise ValueError("Sensor sample token already belongs to retained history.")
            if base_states is not None:
                for key, state in base_states.items():
                    if raw_states[key] != "UNKNOWN":
                        raw_states[key] = max((raw_states[key], state), key=RANK.get)

            previous = None
            if (
                old
                and old["revision"] == row["revision"]
                and old["context_key"] == str(context_key)[:128]
                and old["source_key"] == source_key
                and row["result_revision"] == row["revision"]
            ):
                previous = json.loads(old["state_json"])
            from .channel_conditions import advance

            evaluation = advance(
                definitions, vals, limits, raw_states, previous, now, max_gap_seconds, base_states=base_states
            )
            evaluation["sample_token"] = sample_token
            evaluation["sample_identity"] = identity
            # Capture the actual history link even when history storage later
            # fails: a subsequent report cannot bridge a missing predecessor.
            sample_id = _sample_id(ident, sample_token) if sample_token else uuid.uuid4().hex
            from .availability_reports import observation
            availability_evidence = observation(self.manager, sensor_type, device, resource, vals, quality,
                context_key, source_key, previous.get("sla_sample_id") if previous else None, sample_id, now, sample_token=sample_token)
            if availability_evidence is not None:
                evaluation["sla_sample_id"] = sample_id
            states = evaluation["states"]
            status = aggregate_states(definitions, states, limits, quality)
            encoded_state = json.dumps(evaluation, allow_nan=False, separators=(",", ":"))
            conn.execute(
                "INSERT INTO channel_conditions(sensor_id,revision,context_key,source_key,state_json) VALUES(?,?,?,?,?) "
                "ON CONFLICT(sensor_id) DO UPDATE SET revision=excluded.revision,context_key=excluded.context_key,"
                "source_key=excluded.source_key,state_json=excluded.state_json",
                (ident, row["revision"], str(context_key)[:128], source_key, encoded_state),
            )
            primary_value = vals[primary]
            shown = "unknown" if primary_value is None else str(primary_value)
            prefix = (
                by_id[primary].get("label", primary) + ": " + shown + " " + by_id[primary].get("unit", "")
            )
            breaches = [
                by_id[k].get("label", k) + ": " + state
                for k, state in states.items()
                if state in {"WARNING", "CRITICAL"}
            ]
            message = (prefix + ". " + message + (" " + "; ".join(breaches) if breaches else ""))[:1000]
            waiting = [
                by_id[k].get("label", k)
                + ": waiting for "
                + entry["status"]
                + " ("
                + f"{entry['observed_seconds']:g}/{entry['required_seconds']:g}s observed)"
                for k, entry in evaluation["pending"].items()
            ]
            held = [
                by_id[k].get("label", k) + ": recovery margin not yet reached"
                for k in states
                if evaluation["candidates"][k] != raw_states[k] and raw_states[k] != "UNKNOWN"
            ]
            if waiting or held:
                message = (message + " " + "; ".join(waiting + held))[:1200]
            payload = json.dumps(
                {
                    "values": vals,
                    "states": states,
                    "raw_states": raw_states,
                    "pending": evaluation["pending"],
                    "policy_revision": row["revision"],
                    "sample_identity": identity,
                    "primary_channel": primary,
                    **({("site_availability_evidence" if "site_scope" in availability_evidence else "availability_evidence"): availability_evidence} if availability_evidence is not None else {}),
                },
                allow_nan=False,
                separators=(",", ":"),
            )
            conn.execute(
                "UPDATE channel_sensors SET values_json=?,status=?,message=?,observed_at=?,result_revision=?,context_key=?,observer=? WHERE id=?",
                (
                    json.dumps(vals, allow_nan=False),
                    status,
                    message,
                    now,
                    row["revision"],
                    str(context_key)[:128],
                    observer,
                    ident,
                ),
            )
            paused = getattr(conn, "central_history_paused", False)
            available = not paused and history_space_available(conn)
            if not available and getattr(conn,"strict_site_projection",False) and not paused:
                raise RuntimeError("Site SNMP history reserve unavailable")
            if not available:
                message = (message + " History saving paused: less than 2 GiB free space.")[:1200]
                conn.execute(
                    "UPDATE channel_sensors SET message=? WHERE id=?", (message, ident),
                )
            if not available and getattr(conn,"central_projection_history_counts",None) is not None:
                from .monitor_persistence import count_projection_history
                count_projection_history(conn,device,"channel",skipped=True)
            if available:
                conn.execute("SAVEPOINT channel_history_write")
                try:
                    conn.execute(
                        "INSERT INTO sensor_channel_samples(sample_id,sensor_key,schema_key,device,sensor_type,"
                        "resource,observed_at,status,payload,observer) VALUES(?,?,?,?,?,?,?,?,?,?)",
                        (
                            sample_id,
                            ident,
                            schema,
                            device,
                            sensor_type,
                            resource,
                            now,
                            status,
                            payload,
                            observer,
                        ),
                    )
                except Exception as exc:
                    conn.execute("ROLLBACK TO SAVEPOINT channel_history_write")
                    conn.execute("RELEASE SAVEPOINT channel_history_write")
                    if getattr(conn, "strict_site_projection", False):
                        raise
                    message = (
                        message
                        + " History could not be saved ("
                        + type(exc).__name__
                        + "); current result is available."
                    )[:1200]
                    conn.execute("UPDATE channel_sensors SET message=? WHERE id=?", (message, ident))
                else:
                    conn.execute("RELEASE SAVEPOINT channel_history_write")
                    if getattr(conn,"central_projection_history_counts",None) is not None:
                        from .monitor_persistence import count_projection_history
                        count_projection_history(conn,device,"channel",skipped=False)
        current = {**row, "message": message, "status": status, "observed_at": now}
        return self._result(current, by_id, vals, states)

    def append_history_only(
        self,
        *,
        conn,
        sensor_type,
        device,
        resource,
        definitions,
        values,
        primary,
        default_limits=None,
        quality="valid",
        message="",
        observed_at,
        context_key="",
        observer="",
        source_key="",
        sample_token="",
        preserve_current=False,
        revise_history=False,
        unknown_reason=None,
    ):
        """Save an offline replay without making it current health or alert evidence.

        The caller supplies its existing transaction so sequence ACK, generic
        monitor history and the Channel sample commit atomically.  Replayed
        observations remain visible in the normal Channel history but never
        advance confirmation or resolve/open alerts.
        """
        if unknown_reason is not None and (quality != "unknown" or not isinstance(unknown_reason, str) or not re.fullmatch(r"[a-z][a-z0-9_]{0,63}", unknown_reason)):
            raise ValueError("Invalid historical Unknown reason.")
        if revise_history and (not preserve_current or not sample_token):
            raise ValueError("History revision requires an explicit replay identity and current-state preservation.")
        by_id = validate_definitions(definitions)
        if primary not in by_id or not re.fullmatch(r"[a-z][a-z0-9_.]{1,63}", sensor_type):
            raise ValueError("Invalid history-only Sensor identity.")
        if len(resource) > 1024 or not self.manager.inv.get(device):
            raise ValueError("Unknown device or invalid history-only resource.")
        now = float(observed_at)
        if not math.isfinite(now) or now < 0 or now > time.time() + 30:
            raise ValueError("Invalid history-only observation time.")
        observer = str(observer)[:128]
        source_key = str(source_key)[:256]
        context_key = str(context_key)[:128]
        sample_token = _sample_token(sample_token)
        encoded = json.dumps(definitions, sort_keys=True)
        schema = hashlib.sha256(encoded.encode()).hexdigest()
        initial_limits = validate_limits(definitions, default_limits or {})
        key = (sensor_type, device, resource)
        suffix = " FOR UPDATE" if getattr(conn, "dialect", "sqlite") == "postgres" else ""
        sql = "SELECT * FROM channel_sensors WHERE sensor_type=? AND device=? AND resource=?" + suffix
        row = conn.execute(sql, key).fetchone()
        if row is None:
            if revise_history:
                return False
            conn.execute(
                "INSERT INTO channel_sensors(id,sensor_type,device,resource,primary_channel,definitions,"
                "limits_json,revision) VALUES(?,?,?,?,?,?,?,?) "
                "ON CONFLICT(sensor_type,device,resource) DO NOTHING",
                (uuid.uuid4().hex, sensor_type, device, resource, primary, encoded,
                 json.dumps(initial_limits), uuid.uuid4().hex),
            )
            row = conn.execute(sql, key).fetchone()
        if not row or row["definitions"] != encoded:
            raise ValueError("Channel schema changed; review a migration before replaying history.")
        ident = row["id"]
        vals, raw_states, _status = evaluate(definitions, values, {}, quality)
        sample_id = (
            _sample_id(ident, sample_token)
            if sample_token else uuid.uuid4().hex
        )
        existing = conn.execute(
            "SELECT schema_key,observed_at,observer,payload FROM sensor_channel_samples WHERE sample_id=?", (sample_id,)
        ).fetchone()
        if existing:
            if not revise_history:
                return False
            old = json.loads(existing["payload"])
            if (existing["schema_key"] != schema or existing["observed_at"] != now
                    or existing["observer"] != observer or old.get("history_only") is not True
                    or old.get("source_key") != source_key or old.get("sample_token") != sample_token):
                return False
        elif revise_history:
            return False  # Never recreate evicted or previously absent history.
        if not preserve_current and now >= float(row["observed_at"]):
            note = ("Historical replay only; current health remains Unknown. " + str(message))[:1200]
            conn.execute(
                "UPDATE channel_sensors SET values_json=?,status='UNKNOWN',message=?,observed_at=?,"
                "result_revision='',context_key=?,observer=? WHERE id=?",
                (json.dumps(vals, allow_nan=False), note, now, context_key, observer, ident),
            )
        if not history_space_available(conn):
            if getattr(conn,"strict_site_projection",False):
                raise RuntimeError("Site SNMP history reserve unavailable")
            return False
        payload = json.dumps(
            {
                "values": vals,
                "states": {},
                "raw_states": raw_states,
                "pending": {},
                "policy_revision": None,
                "history_only": True,
                "source_key": source_key,
                "sample_token": sample_token,
                **({"unknown_reason": unknown_reason} if unknown_reason is not None else {}),
            },
            allow_nan=False,
            separators=(",", ":"),
        )
        if existing:
            conn.execute("UPDATE sensor_channel_samples SET payload=? WHERE sample_id=?", (payload, sample_id))
            return True
        conn.execute(
            "INSERT INTO sensor_channel_samples(sample_id,sensor_key,schema_key,device,sensor_type,"
            "resource,observed_at,status,payload,observer) VALUES(?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(sample_id) DO NOTHING",
            (sample_id, ident, schema, device, sensor_type, resource, now, "UNKNOWN", payload, observer),
        )
        return True

    @staticmethod
    def _result(row, by_id, vals, states, replayed=False):
        primary = row["primary_channel"]
        return {
            "metric": "channel_state",
            "sensor_type": row["sensor_type"],
            "device": row["device"],
            "resource": row["resource"],
            "value": "" if vals[primary] is None else vals[primary],
            "unit": by_id[primary].get("unit", ""),
            "status": row["status"],
            "message": row["message"],
            "threshold": row["limits_json"],
            "source": "sensor_channels",
            "channel_states": states,
            "channel_values": vals,
            "bundle_id": row["id"],
            "primary_channel": primary,
            "observed_at": row["observed_at"],
            "replayed": replayed,
            # A cached observation may repair an interrupted scalar projection
            # only while its original evaluation epoch is still current.
            "projection_allowed": not replayed or row["result_revision"] == row["revision"],
        }

    def save_policy(self, ident, revision, primary, limits, actor):
        # Policy mutation participates in the same fence as SNMP projection;
        # never interleave a policy revision with a strict site transaction.
        from .storage_transactions import write_transaction
        from .site_collectors import atomic
        scope=write_transaction(self.conn) if getattr(self.conn,"dialect","sqlite")=="postgres" else atomic(self.manager)
        with scope:
            item = self.get(ident)
            if not item:
                raise ValueError("Sensor not found.")
            if item["sensor_type"] == "network.ping":
                from .optional_features import require

                require(self.manager, "icmp_checks")
            if primary not in validate_definitions(item["channels"]):
                raise ValueError("Unknown primary channel.")
            validate_limits(item["channels"], limits)
            cur = self.conn.execute(
                "UPDATE channel_sensors SET primary_channel=?,limits_json=?,revision=? WHERE id=? AND revision=?",
                (primary, json.dumps(limits), uuid.uuid4().hex, ident, revision),
            )
            self.conn.commit()
            if not cur.rowcount:
                raise ValueError("Sensor settings changed. Reload before saving.")
            self.manager.db.audit(
                actor,
                "sensor_channel_policy",
                ident,
                "Primary channel and limits changed; next check applies them.",
            )

    def presentation(self, item, now=None):
        result = dict(item)
        if item["sensor_type"] == "network.ping":
            current = self.manager.ping.current(item["device"], now)
            result["availability"] = current["state"]
            result["last_status"] = item["status"]
            if current["state"] not in {"up", "down"}:
                result["status"] = "UNKNOWN"
        else:
            from .service_channels import current

            service = current(self.manager, item["device"], item["sensor_type"], item["resource"], now)
            if service is None and hasattr(self.manager,"snmp_channels"):
                service = self.manager.snmp_channels.current(item["device"],item["sensor_type"],item["resource"], now)
            if service is None and hasattr(self.manager,"interface_channels"):
                service=self.manager.interface_channels.current(item["device"],item["sensor_type"],item["resource"], now, bundle=True)
            if service:
                result["availability"] = service["state"]
                result["last_status"] = item["status"]
                if service.get("reason"):
                    result["freshness_reason"]=service["reason"]
                if service["state"] not in {"up", "down"}:
                    result["status"] = "UNKNOWN"
        result["primary_result"] = primary_result(item, current=result.get("availability") in {"up", "down"})
        return result

    def history(self, ident, limit=240, since=None):
        if not self.get(ident):
            raise ValueError("Sensor not found.")
        since = history_since(since)
        rows = self.conn.execute(
            "SELECT observed_at,status,payload,observer FROM sensor_channel_samples "
            "WHERE sensor_key=? AND observed_at>=? ORDER BY observed_at DESC LIMIT ?",
            (ident, since, max(1, min(int(limit), 2000))),
        ).fetchall()
        return {
            "samples": [
                {
                    "observed_at": r["observed_at"],
                    "status": r["status"],
                    "observer": r["observer"],
                    **json.loads(r["payload"]),
                }
                for r in reversed(rows)
            ],
            "daily": read_daily(self.conn, "sensor_channel_samples", identity={"sensor_key": ident}),
            "retention": {"detail_days": 7, "daily_days": 30},
        }
