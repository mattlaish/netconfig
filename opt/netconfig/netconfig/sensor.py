"""Sensor normalization and evidence-generation layer.

Sensors are derived only from already-persisted NetConfig evidence.  This module
must never cause device I/O, broaden a walk, or shorten a polling interval.
"""
from __future__ import annotations

import logging
import math
import threading
import time

from .db import delete_sensor_history_batch
from .history_policy import HISTORY_SECONDS, history_since, history_space_available


_SENSOR_STATUSES = {"OK", "WARNING", "CRITICAL", "UNKNOWN"}
_INTERFACE_SENSOR_TYPES = (
    "interface.status",
    "interface.utilization",
    "interface.errors",
    "interface.discards",
)
_TOPOLOGY_SENSOR_TYPES = (
    "topology.neighbor",
    "topology.managed_neighbor_count",
    "topology.unmanaged_neighbor_count",
)

_SENSOR_VALUE_THRESHOLDS = {
    "interface.utilization": {
        "WARNING": 80,
        "CRITICAL": 95,
    },
}

_SENSOR_OBSERVATION_RETENTION_SECONDS = HISTORY_SECONDS
_SENSOR_TRANSITION_RETENTION_SECONDS = HISTORY_SECONDS
_SENSOR_HISTORY_PRUNE_INTERVAL_SECONDS = 60 * 60
_SENSOR_HISTORY_BATCH_ROWS = 500
_SENSOR_HISTORY_BACKLOG_RETRY_SECONDS = 1
_SENSOR_HISTORY_ERROR_RETRY_SECONDS = 60
_LOG = logging.getLogger(__name__)


def _mib_truth(value):
    text = str(value or "").strip().lower()
    if text in {"1", "true", "yes", "enabled", "enable", "detected", "active", "on"}:
        return True
    if text in {"2", "0", "false", "no", "disabled", "disable", "clear", "normal", "off"}:
        return False
    return None




class SensorHistoryRecorder:
    """Persist sensor observations and meaningful state transitions.

    MC-2 history is derived from already-persisted evidence only.  Recording is
    best-effort: a history write failure must never block the canonical current
    Sensor snapshot.
    """

    def __init__(self, conn):
        self.conn = conn
        self._next_prune = 0.0
        self._prune_lock = threading.Lock()
        self.storage_paused = False
        self.skipped_for_space = 0
        self._last_space_log = 0.0

    @staticmethod
    def key(sensor_type, device, resource):
        return "|".join((str(sensor_type or ""), str(device or ""), str(resource or "")))

    def _status_for_value(self, sensor_type, value, current_status):
        """Normalize numeric Sensors into the same threshold severity used by UI/API."""
        thresholds = _SENSOR_VALUE_THRESHOLDS.get(sensor_type)
        if not thresholds or current_status == "UNKNOWN":
            return current_status
        try:
            if isinstance(value, bool):
                return "UNKNOWN"
            numeric = float(value)
            if not math.isfinite(numeric):
                return "UNKNOWN"
        except (TypeError, ValueError, OverflowError):
            return "UNKNOWN"
        if numeric >= thresholds["CRITICAL"]:
            return "CRITICAL"
        if numeric >= thresholds["WARNING"]:
            return "WARNING"
        return "OK"

    @staticmethod
    def _transition_reason(previous_status, new_status):
        previous_status = str(previous_status or "UNKNOWN").upper()
        new_status = str(new_status or "UNKNOWN").upper()
        if previous_status == "UNKNOWN" and new_status != "UNKNOWN":
            return "evidence_recovered"
        if previous_status != "UNKNOWN" and new_status == "UNKNOWN":
            return "evidence_lost"
        rank = {"UNKNOWN": 0, "OK": 1, "WARNING": 2, "CRITICAL": 3}
        if rank.get(new_status, 0) > rank.get(previous_status, 0):
            return "severity_increased"
        if rank.get(new_status, 0) < rank.get(previous_status, 0):
            return "severity_recovered"
        return "status_change"

    @staticmethod
    def _meaningful_transition(previous_status, new_status):
        return str(previous_status or "UNKNOWN").upper() != str(new_status or "UNKNOWN").upper()

    def _prune_history(self, now):
        if getattr(self.conn, "dialect", "") == "postgres":
            return  # dedicated transactional maintenance; never autocommit compaction
        if time.monotonic() < self._next_prune or not self._prune_lock.acquire(blocking=False):
            return
        try:
            if time.monotonic() < self._next_prune:
                return
            # Avoid one failed cleanup attempt per sensor during a DB outage.
            self._next_prune = time.monotonic() + _SENSOR_HISTORY_ERROR_RETRY_SECONDS
            args = (now - _SENSOR_OBSERVATION_RETENTION_SECONDS,
                    now - _SENSOR_TRANSITION_RETENTION_SECONDS, _SENSOR_HISTORY_BATCH_ROWS)
            prune = getattr(self.conn, "prune_sensor_history_batch", None)
            if prune is not None:
                counts = prune(*args)
            else:
                # Other adapters retain their own connection contract. Skip a
                # busy shared handle instead of queuing behind web requests.
                lock = getattr(self.conn, "lock", None)
                if lock is not None and not lock.acquire(blocking=False):
                    counts = None
                else:
                    try:
                        counts = delete_sensor_history_batch(self.conn, *args)
                    except Exception:
                        try:
                            self.conn.rollback()
                        except Exception:
                            pass
                        raise
                    finally:
                        if lock is not None:
                            lock.release()
            more = counts is None or any(n >= _SENSOR_HISTORY_BATCH_ROWS for n in counts)
            delay = (_SENSOR_HISTORY_BACKLOG_RETRY_SECONDS if more
                     else _SENSOR_HISTORY_PRUNE_INTERVAL_SECONDS)
            self._next_prune = time.monotonic() + delay
        except Exception as exc:
            # No SQL, connection strings or device values in service logs.
            _LOG.warning("Sensor history cleanup deferred (%s)", type(exc).__name__)
        finally:
            self._prune_lock.release()

    def record(self, previous, current, observed_at=None):
        """Record one observation and, when severity changed, one transition.

        Restart duplicate protection comes from comparing against the persisted
        current Sensor row before it is updated.  Reconstructing SensorEngine on
        the same database therefore does not create a duplicate transition for
        an unchanged state.
        """
        try:
            paused = getattr(self.conn, "central_history_paused", False)
            self.storage_paused = paused or not history_space_available(self.conn)
            if self.storage_paused:
                if getattr(self.conn,"strict_site_projection",False) and not paused:
                    raise RuntimeError("Site SNMP history reserve unavailable")
                self.skipped_for_space += 1
                if time.monotonic() >= self._last_space_log + 60:
                    _LOG.warning("Sensor history paused by storage reserve or evidence capacity")
                    self._last_space_log = time.monotonic()
            now = time.time() if observed_at is None else float(observed_at)
            sensor_type = str(current.get("sensor_type") or "")
            device = str(current.get("device") or "")
            resource = str(current.get("resource") or "")
            key = self.key(sensor_type, device, resource)
            status = str(current.get("status") or "UNKNOWN").upper()
            value = "" if current.get("value") is None else str(current["value"])
            unit = str(current.get("unit") or "")
            message = str(current.get("message") or "")
            source = str(current.get("source") or "")

            if not self.storage_paused:
                self.conn.execute(
                    "INSERT INTO sensor_observations("
                    "sensor_key,sensor_type,device,resource,value,unit,status,message,source,"
                    "observed_at,metadata_json,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                    (key, sensor_type, device, resource, value, unit, status, message, source,
                     now, "{}", now))

            if getattr(self.conn,"central_projection_history_counts",None) is not None:
                from .monitor_persistence import count_projection_history
                count_projection_history(self.conn,device,"scalar",skipped=self.storage_paused)

            if previous:
                old_status = str(previous.get("status") or "UNKNOWN").upper()
                old_value = "" if previous.get("value") is None else str(previous["value"])
                if self._meaningful_transition(old_status, status):
                    import json
                    transition_meta={
                        "reason": self._transition_reason(old_status, status),
                        "generator": "SensorEngine",
                    }
                    if source in {"monitor_results","sensor_channels","snmp-host-mib","interface_channels"} or source.startswith("vendor-profile:"):
                        transition_meta["observation_message"]=message[:1200]
                        transition_meta["unit"]=unit
                    metadata = json.dumps(transition_meta, sort_keys=True, separators=(",", ":"))
                    self.conn.execute(
                        "INSERT INTO sensor_transitions("
                        "sensor_key,sensor_type,device,resource,previous_status,new_status,"
                        "previous_value,new_value,source,observed_at,metadata_json,created_at) "
                        "VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                        (key, sensor_type, device, resource, old_status, status,
                         old_value, value, source, now, metadata, now))
            self.conn.commit()
            # Cleanup cannot discard the new observation or its transition.
            if not getattr(self, "external_maintenance", False) and not getattr(self.conn, "strict_site_projection", False):
                self._prune_history(now)
        except Exception:
            if getattr(self.conn, "strict_site_projection", False):
                raise
            # The current Sensor row is already committed by SensorEngine.upsert().
            # History is diagnostic evidence and must fail independently.
            try:
                self.conn.rollback()
            except Exception:
                pass


def rename_scalar_history(conn, old, new):
    """Relocate the existing logical history of current scalar Sensors.

    Caller holds the inventory rename transaction. No identity inference from
    names that are no longer present, no merging into an existing destination
    history. Raw IDs, observations, transition evidence and summary statistics
    are unchanged; only logical device/key fields move. Channel UUID history is
    already independent of the device name and is not rewritten here.
    """
    import hashlib
    import json

    rows = conn.execute("SELECT sensor_type,resource FROM sensors WHERE device=?", (old,)).fetchall()
    if not rows:
        return
    if ("|" in old or "|" in new or any("|" in row["sensor_type"] for row in rows)
            or len({(row["sensor_type"], row["resource"]) for row in rows}) != len(rows)):
        raise ValueError("Ambiguous legacy Sensor identity; history rename requires review.")
    if conn.execute("SELECT 1 FROM sensors WHERE device=? LIMIT 1", (new,)).fetchone():
        raise ValueError("Destination has retained Sensor identities; history rename requires review.")
    tables = ("sensor_observations", "sensor_transitions")
    plans = []
    for row in rows:
        kind, resource = row["sensor_type"], row["resource"]
        source = SensorHistoryRecorder.key(kind, old, resource)
        target = SensorHistoryRecorder.key(kind, new, resource)
        for table in tables:
            if conn.execute(f"SELECT 1 FROM {table} WHERE sensor_key=? LIMIT 1", (target,)).fetchone():
                raise ValueError("Destination has retained Sensor history; history rename requires review.")
            if conn.execute(f"SELECT 1 FROM {table} WHERE sensor_key=? AND "
                            "(device<>? OR sensor_type<>? OR resource<>?) LIMIT 1",
                            (source, old, kind, resource)).fetchone():
                raise ValueError("Ambiguous legacy Sensor history; history rename requires review.")
        summary = []
        if conn.execute("SELECT 1 FROM history_daily WHERE subject=? AND kind IN "
                        "('sensor_observations','sensor_transitions') LIMIT 1", (target,)).fetchone():
            raise ValueError("Destination has retained Sensor summaries; history rename requires review.")
        for daily in conn.execute("SELECT * FROM history_daily WHERE subject=? AND kind IN "
                                  "('sensor_observations','sensor_transitions')", (source,)).fetchall():
            identity = json.loads(daily["identity_json"])
            if (daily["device"] != old or any(identity.get(k) != v for k, v in
                    {"sensor_key": source, "device": old, "sensor_type": kind, "resource": resource}.items())):
                raise ValueError("Ambiguous legacy Sensor summary; history rename requires review.")
            identity.update(sensor_key=target, device=new)
            encoded = json.dumps(identity, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
            digest = hashlib.sha256(encoded.encode()).hexdigest()
            if conn.execute("SELECT 1 FROM history_daily WHERE kind=? AND series_key=? AND day=?",
                            (daily["kind"], digest, daily["day"])).fetchone():
                raise ValueError("Destination Sensor summary collides; history rename requires review.")
            summary.append((digest, json.dumps(identity, sort_keys=True), daily["kind"], daily["series_key"], daily["day"]))
        if conn.execute("SELECT 1 FROM operational_alerts WHERE correlation_key=? AND state IN "
                        "('OPEN','ACKNOWLEDGED') LIMIT 1", ("sensor:" + target,)).fetchone():
            raise ValueError("Destination has an active Sensor alert; history rename requires review.")
        plans.append((source, target, summary))
    counts = {table: 0 for table in tables}
    counts.update(history_daily=0, active_alerts=0)
    for source, target, summary in plans:
        for table in tables:
            counts[table] += conn.execute(f"UPDATE {table} SET device=?,sensor_key=? WHERE sensor_key=?",
                                          (new, target, source)).rowcount
        for digest, encoded, kind, previous, day in summary:
            counts["history_daily"] += conn.execute("UPDATE history_daily SET series_key=?,identity_json=?,"
                "device=?,subject=? WHERE kind=? AND series_key=? AND day=?",
                (digest, encoded, new, target, kind, previous, day)).rowcount
        counts["active_alerts"] += conn.execute("UPDATE operational_alerts SET device=?,correlation_key=? "
                "WHERE device=? AND correlation_key=? AND state IN ('OPEN','ACKNOWLEDGED')",
                (new, "sensor:" + target, old, "sensor:" + source)).rowcount
    conn.execute("INSERT INTO audit(ts,actor,action,target,detail) VALUES(?,?,?,?,?)",
                 (time.time(), "system", "sensor_history_rename", old,
                  json.dumps({"from": old, "to": new, "series": len(plans), "rows": counts}, sort_keys=True)))


class SensorEngine:
    """Normalize existing observations into a stable sensor contract."""

    def __init__(self, conn):
        self.conn = conn
        if getattr(conn, "dialect", "sqlite") == "postgres":
            id_column = "id BIGSERIAL PRIMARY KEY"
            timestamp_type = "DOUBLE PRECISION"
        else:
            id_column = "id INTEGER PRIMARY KEY AUTOINCREMENT"
            timestamp_type = "REAL"
        self.conn.execute(f"""
        CREATE TABLE IF NOT EXISTS sensors (
          {id_column},
          sensor_type TEXT NOT NULL,
          device TEXT NOT NULL DEFAULT '',
          resource TEXT NOT NULL DEFAULT '',
          value TEXT NOT NULL DEFAULT '',
          unit TEXT NOT NULL DEFAULT '',
          status TEXT NOT NULL DEFAULT 'UNKNOWN',
          message TEXT NOT NULL DEFAULT '',
          threshold TEXT NOT NULL DEFAULT '',
          source TEXT NOT NULL DEFAULT '',
          updated_at {timestamp_type} NOT NULL
        )
        """)
        self.conn.commit()
        self.history = SensorHistoryRecorder(conn)

    def upsert(self, sensor_type, device="", resource="", value="",
               unit="", status="UNKNOWN", message="", threshold="",
               source="", observed_at=None, status_normalized=False):
        status = str(status or "UNKNOWN").upper()
        if not status_normalized:
            status = self.history._status_for_value(sensor_type, value, status)
        if status not in _SENSOR_STATUSES:
            raise ValueError(f"unsupported sensor status: {status}")
        row = self.conn.execute(
            "SELECT * FROM sensors WHERE sensor_type=? AND device=? AND resource=?",
            (sensor_type, device, resource)).fetchone()
        previous = dict(row) if row else None
        now = time.time() if observed_at is None else float(observed_at)
        if observed_at is not None and previous and previous["updated_at"]>=now:
            same=(previous["value"]==str(value) and previous["status"]==status and
                  previous["unit"]==unit and previous["message"]==message and previous["threshold"]==threshold)
            if previous["updated_at"]>now or same:
                return
        if row:
            self.conn.execute(
                "UPDATE sensors SET value=?,unit=?,status=?,message=?,threshold=?,"
                "source=?,updated_at=? WHERE id=?",
                (str(value), unit, status, message, threshold, source, now, row["id"]))
        else:
            self.conn.execute(
                "INSERT INTO sensors(sensor_type,device,resource,value,unit,status,"
                "message,threshold,source,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
                (sensor_type, device, resource, str(value), unit, status, message,
                 threshold, source, now))
        self.conn.commit()
        self.history.record(previous, {
            "sensor_type": sensor_type,
            "device": device,
            "resource": resource,
            "value": str(value),
            "unit": unit,
            "status": status,
            "message": message,
            "source": source,
        },observed_at=observed_at)

    def list(self, device=None, sensor_type=None, status=None, limit=200):
        clauses = []
        args = []
        if device:
            clauses.append("device=?")
            args.append(device)
        if sensor_type:
            clauses.append("sensor_type=?")
            args.append(sensor_type)
        if status:
            status = str(status).upper()
            if status not in _SENSOR_STATUSES:
                raise ValueError(f"unsupported sensor status: {status}")
            clauses.append("(status=? OR sensor_type IN ('network.ping','service.port_state','application.http_status','application.response_time','application.tls_valid','application.tls_expiry','interface.status','interface.utilization','interface.errors','interface.discards') OR substr(source,1,15)='vendor-profile:' OR source='snmp-host-mib')" if hasattr(self,"ping_current") else "status=?")
            args.append(status)
        where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        requested_limit=max(1,min(int(limit),2000))
        args.append(2000 if status and hasattr(self,"ping_current") else requested_limit)
        rows = self.conn.execute(
            "SELECT * FROM sensors" + where + " ORDER BY id DESC LIMIT ?",
            tuple(args)).fetchall()
        items=[]
        for row in rows:
            item=dict(row)
            # Do not replace legacy scalar fields used by explicit rules,
            # historical charts and per-metric alert identities.
            def selected_primary(current, item=item):
                if current and current.get("item") and current["item"]["sensor_type"] == item["sensor_type"]:
                    from .sensor_channels import primary_result
                    item["primary_result"] = primary_result(current["item"], current=current.get("bundle_availability", current["state"]) in {"up", "down"})
                    item["bundle_id"] = current["item"]["id"]
            if item["sensor_type"]=="network.ping" and hasattr(self,"ping_current"):
                current=self.ping_current(item["device"])
                selected_primary(current)
                item["availability"]=current["state"]
                if current["state"] not in {"up","down"}:
                    item["last_status"]=item["status"]
                    item["status"]="UNKNOWN"
                    item["message"]="Ping "+current["state"]+". Last saved: "+item["message"]
            if hasattr(self,"snmp_current") and str(item["source"]).startswith(("vendor-profile:","snmp-host-mib")):
                current=self.snmp_current(item["device"],item["sensor_type"],item["resource"])
                selected_primary(current)
                if current:
                    item["availability"]=current["state"]
                    if current["state"] not in {"up","down"}:
                        item["last_status"]=item["status"]
                        item["status"]="UNKNOWN"
                elif hasattr(self,"vendor_row_filter") and not self.vendor_row_filter(item['device'],[{'ts':item['updated_at']}]):
                    # Legacy scalar vendor measurements without a typed bundle
                    # must not retain a current status after source retirement.
                    item['availability']='unknown'
                    item['last_status']=item['status']
                    item['status']='UNKNOWN'
            if hasattr(self,"interface_current") and item["sensor_type"].startswith("interface."):
                current=self.interface_current(item["device"],item["sensor_type"],item["resource"])
                selected_primary(current)
                if current:
                    item["availability"]=current["state"]
                    if current["state"] not in {"up","down"}:
                        item["last_status"]=item["status"]
                        item["status"]="UNKNOWN"
            if hasattr(self,"service_current"):
                current=self.service_current(item["device"],item["sensor_type"],item["resource"])
                selected_primary(current)
                if current:
                    item["availability"]=current["state"]
                    if current["state"] not in {"up","down"}:
                        item["last_status"]=item["status"]
                        item["status"]="UNKNOWN"
                        item["message"]="Service "+current["state"]+". Last saved: "+item["message"]
            if not status or item["status"]==status:
                items.append(item)
        return items[:requested_limit]

    @staticmethod
    def sensor_key(sensor_type, device="", resource=""):
        return SensorHistoryRecorder.key(sensor_type, device, resource)

    def daily_for(self, sensor_key, since=None, before=None):
        from .history_rollup import read_daily
        return read_daily(self.conn, "sensor_observations",
                          device=(str(sensor_key).split("|")+[""])[1], identity={"sensor_key": sensor_key}, since=since, before=before)

    def history_for(self, sensor_key, limit=200, since=None, before=None):
        """Return bounded observation + transition history for one stable Sensor key."""
        limit = max(1, min(int(limit), 2000))
        requested_since = since
        since = history_since(since)
        obs_sql = "SELECT * FROM sensor_observations WHERE sensor_key=?"
        tr_sql = "SELECT * FROM sensor_transitions WHERE sensor_key=?"
        obs_args = [sensor_key]
        tr_args = [sensor_key]
        if since is not None:
            obs_sql += " AND observed_at>=?"
            tr_sql += " AND observed_at>=?"
            obs_args.append(float(since))
            tr_args.append(float(since))
        if before is not None:
            obs_sql += " AND observed_at<?"
            tr_sql += " AND observed_at<?"
            obs_args.append(float(before))
            tr_args.append(float(before))
        obs_sql += " ORDER BY observed_at DESC,id DESC LIMIT ?"
        tr_sql += " ORDER BY observed_at DESC,id DESC LIMIT ?"
        obs_args.append(limit)
        tr_args.append(limit)
        observations = [dict(row) for row in self.conn.execute(obs_sql, tuple(obs_args)).fetchall()]
        transitions = [dict(row) for row in self.conn.execute(tr_sql, tuple(tr_args)).fetchall()]
        return {
            "sensor_key": sensor_key,
            "daily": self.daily_for(sensor_key, since=requested_since, before=before),
            "retention": {"detail_days": 7, "daily_days": 30},
            "observations": observations,
            "transitions": transitions,
        }

    def history_for_many(self, sensor_keys, limit=60, since=None, before=None):
        """Return bounded observation history for multiple Sensors in one query.

        Monitoring pages use this instead of issuing one history query per chart
        line. Individually bounded indexed subqueries avoid ranking all retained
        history before selecting the newest points for each key.
        """
        keys = list(dict.fromkeys(str(key) for key in sensor_keys if str(key)))[:100]
        if not keys:
            return {}
        limit = max(1, min(int(limit), 400))
        since = history_since(since)
        queries, args = [], []
        for i, key in enumerate(keys):
            where = "sensor_key=? AND observed_at>=?"
            args.extend((key, since))
            if before is not None:
                where += " AND observed_at<?"
                args.append(float(before))
            args.append(limit)
            queries.append(
                "SELECT * FROM (SELECT * FROM sensor_observations WHERE " +
                where + " ORDER BY observed_at DESC,id DESC LIMIT ?) AS h" + str(i))
        grouped = {key: [] for key in keys}
        for row in self.conn.execute(" UNION ALL ".join(queries), tuple(args)).fetchall():
            item = dict(row)
            grouped[str(item["sensor_key"])].append(item)
        return grouped

    def latest_transition_id(self):
        row = self.conn.execute("SELECT COALESCE(MAX(id),0) AS id FROM sensor_transitions").fetchone()
        return int(row["id"] if row else 0)

    def transitions_after_id(self, after_id, device=None, limit=5000):
        """Return durable transitions created after a captured high-water mark.

        This is used by MC-3 to bridge only transitions created by the current
        refresh.  It is DB-only and never performs device I/O.
        """
        clauses = ["id>?"]
        args = [int(after_id or 0)]
        if device is not None:
            clauses.append("device=?")
            args.append(str(device))
        args.append(max(1, min(int(limit), 10000)))
        rows = self.conn.execute(
            "SELECT * FROM sensor_transitions WHERE " + " AND ".join(clauses) +
            " ORDER BY id ASC LIMIT ?", tuple(args)).fetchall()
        return [dict(row) for row in rows]

    def transitions(self, device=None, sensor_type=None, from_status=None,
                    to_status=None, since=None, before=None, limit=200):
        """Return bounded Sensor transitions for API/UI investigation."""
        since = history_since(since)
        clauses = []
        args = []
        if device:
            clauses.append("device=?")
            args.append(device)
        if sensor_type:
            clauses.append("sensor_type=?")
            args.append(sensor_type)
        if from_status:
            from_status = str(from_status).upper()
            if from_status not in _SENSOR_STATUSES:
                raise ValueError(f"unsupported previous sensor status: {from_status}")
            clauses.append("previous_status=?")
            args.append(from_status)
        if to_status:
            to_status = str(to_status).upper()
            if to_status not in _SENSOR_STATUSES:
                raise ValueError(f"unsupported new sensor status: {to_status}")
            clauses.append("new_status=?")
            args.append(to_status)
        if since is not None:
            clauses.append("observed_at>=?")
            args.append(float(since))
        if before is not None:
            clauses.append("observed_at<?")
            args.append(float(before))
        where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        args.append(max(1, min(int(limit), 2000)))
        rows = self.conn.execute(
            "SELECT * FROM sensor_transitions" + where +
            " ORDER BY observed_at DESC,id DESC LIMIT ?", tuple(args)).fetchall()
        return [dict(row) for row in rows]

    def _query(self, sql, params=()):
        """Return persisted evidence rows; missing legacy tables mean no evidence."""
        try:
            return [dict(row) for row in self.conn.execute(sql, params).fetchall()]
        except Exception:
            if getattr(self.conn, "strict_site_projection", False):
                raise
            return None

    def _delete_types(self, device, sensor_types):
        for sensor_type in sensor_types:
            self.conn.execute(
                "DELETE FROM sensors WHERE device=? AND sensor_type=?",
                (device, sensor_type))
        self.conn.commit()

    def _prune_resources(self, device, sensor_types, active_resources):
        """Delete stale current-state rows only after active Sensors were upserted.

        This preserves the prior current row long enough for MC-2 transition
        comparison while retaining MC-1's stale-resource cleanup behavior.
        """
        active = {str(item) for item in active_resources}
        for sensor_type in sensor_types:
            rows = self.conn.execute(
                "SELECT id,resource FROM sensors WHERE device=? AND sensor_type=?",
                (device, sensor_type)).fetchall()
            for row in rows:
                if str(row["resource"] or "") not in active:
                    self.conn.execute("DELETE FROM sensors WHERE id=?", (row["id"],))
        self.conn.commit()

    def _refresh_device_state(self, device):
        rows = self._query("SELECT * FROM device_facts WHERE device=?", (device,))
        fact = rows[0] if rows else None
        if hasattr(self,"site_snmp_state") and self.site_snmp_state(device)=="unknown":
            for kind in ("device.reachability","device.polling"):
                self.upsert(kind,device=device,status="UNKNOWN",message="No current confirmed site SNMP observation",source="device_facts")
            return
        if not fact:
            self.upsert(
                "device.reachability", device=device, status="UNKNOWN",
                message="No reachability observation collected", source="device_facts")
            self.upsert(
                "device.polling", device=device, status="UNKNOWN",
                message="Device has not been polled", source="device_facts")
            return

        reachable = bool(fact.get("reachable"))
        error = str(fact.get("error") or "").strip()
        from .monitor_diagnostics import snmp_fact_reason, REASONS, snmp_public_error
        reason=snmp_fact_reason(fact)
        if reason:
            for kind in ("device.reachability","device.polling"):
                self.upsert(kind,device=device,status="UNKNOWN",message=REASONS[reason],source="device_facts")
            return
        self.upsert(
            "device.reachability", device=device,
            value="reachable" if reachable else "unreachable",
            status="OK" if reachable else "CRITICAL",
            message="Latest persisted reachability observation",
            source="device_facts")
        self.upsert(
            "device.polling", device=device,
            value="error" if error else "healthy",
            status="WARNING" if error else "OK",
            message=snmp_public_error(fact) if error else "Latest persisted poll completed without an error",
            source="device_facts")

    def refresh_interface_health(self, device):
        """Generate interface sensors from persisted interface_stats only."""
        if hasattr(self,"interface_refresh"):
            result=self.interface_refresh(device)
            if result is not None:
                return result
        rows = self._query(
            "SELECT * FROM interface_stats WHERE device=? ORDER BY ifindex", (device,))
        if not rows:
            self._delete_types(device, _INTERFACE_SENSOR_TYPES)
            for sensor_type, message in (
                ("interface.status", "No interface status evidence collected"),
                ("interface.utilization", "No interface rate/capacity evidence collected"),
                ("interface.errors", "No interface error-counter evidence collected"),
                ("interface.discards", "Discard counters are not persisted in current interface evidence"),
            ):
                self.upsert(sensor_type, device=device, status="UNKNOWN",
                            message=message, source="interface_stats")
            return self.list(device=device)

        active_resources = {str(row.get("ifindex") or "") for row in rows}
        for row in rows:
            ifindex = str(row.get("ifindex") or "")
            descr = str(row.get("descr") or ifindex)
            admin = str(row.get("admin") or "").lower()
            oper = str(row.get("oper") or "").lower()
            if oper == "up":
                status = "OK"
                state_value = "UP"
            elif admin == "down" and oper in {"down", ""}:
                status = "OK"
                state_value = "DOWN"
            elif oper:
                status = "WARNING"
                state_value = oper.upper()
            else:
                status = "UNKNOWN"
                state_value = ""
            self.upsert(
                "interface.status", device=device, resource=ifindex,
                value=state_value, status=status,
                message=f"{descr}: admin={admin or 'unknown'} oper={oper or 'unknown'}",
                source="interface_stats")

            speed = int(row.get("speed") or 0)
            in_bps = row.get("in_bps")
            out_bps = row.get("out_bps")
            if speed > 0 and (in_bps is not None or out_bps is not None):
                peak_bps = max(float(in_bps or 0.0), float(out_bps or 0.0))
                utilization = (peak_bps / float(speed)) * 100.0
                if utilization >= 95.0:
                    util_status = "CRITICAL"
                elif utilization >= 80.0:
                    util_status = "WARNING"
                else:
                    util_status = "OK"
                self.upsert(
                    "interface.utilization", device=device, resource=ifindex,
                    value=f"{utilization:.2f}", unit="%", status=util_status,
                    message=f"{descr}: max persisted in/out rate against interface speed",
                    threshold="warning=80%;critical=95%", source="interface_stats")
            else:
                self.upsert(
                    "interface.utilization", device=device, resource=ifindex,
                    value="", unit="%", status="UNKNOWN",
                    message=f"{descr}: no rate/capacity evidence available",
                    threshold="warning=80%;critical=95%", source="interface_stats")

            error_count = int(row.get("in_errors") or 0) + int(row.get("out_errors") or 0)
            self.upsert(
                "interface.errors", device=device, resource=ifindex,
                value=str(error_count), unit="count",
                status="WARNING" if error_count else "OK",
                message=f"{descr}: persisted cumulative in/out error counters",
                source="interface_stats")
            self.upsert(
                "interface.discards", device=device, resource=ifindex,
                value="", unit="count", status="UNKNOWN",
                message=f"{descr}: discard counters are not persisted in current interface evidence",
                source="interface_stats")
        self._prune_resources(device, _INTERFACE_SENSOR_TYPES, active_resources)
        return self.list(device=device)

    def refresh_topology_health(self, device):
        """Generate topology sensors from persisted LLDP/CDP normalization only."""
        reader = getattr(self, "topology_neighbor_filter", None)
        rows = reader(device) if reader else self._query(
            "SELECT * FROM l2_neighbors WHERE device=? ORDER BY local_port,sys_name", (device,))
        if not rows:
            for sensor_type in _TOPOLOGY_SENSOR_TYPES:
                self.upsert(
                    sensor_type, device=device, value="", status="UNKNOWN",
                    message="No LLDP/CDP topology evidence collected",
                    source="l2_neighbors")
            return self.list(device=device)

        managed = sum(1 for row in rows if row.get("managed_neighbor"))
        uncertain = sum(1 for row in rows if row.get("resolution_state") in {"UNRESOLVED", "AMBIGUOUS"} and row.get("resolution_evidence") == "current identity proof required")
        unmanaged = len(rows) - managed - uncertain
        self.upsert(
            "topology.neighbor", device=device, value=str(len(rows)), unit="count",
            status="UNKNOWN" if uncertain else "WARNING" if unmanaged else "OK",
            message=f"Observed neighbors={len(rows)} managed={managed} unmanaged={unmanaged} uncertain={uncertain}",
            source="l2_neighbors")
        self.upsert(
            "topology.managed_neighbor_count", device=device, value=str(managed), unit="count",
            status="UNKNOWN" if uncertain else "OK", message=f"Managed LLDP/CDP neighbors={managed}", source="l2_neighbors")
        self.upsert(
            "topology.unmanaged_neighbor_count", device=device, value=str(unmanaged), unit="count",
            status="UNKNOWN" if uncertain else "WARNING" if unmanaged else "OK",
            message=f"Unmanaged LLDP/CDP neighbors={unmanaged}", source="l2_neighbors")
        return self.list(device=device)

    def refresh_vendor_profile(self, device, profile):
        prefix="vendor-profile:%"
        from .vendor_profiles import normalize
        rows=self._query("SELECT oid,name,value,mib_source,ts FROM mib_values WHERE device=? ORDER BY oid",(device,)) or []
        if hasattr(self,"vendor_row_filter"):
            rows = self.vendor_row_filter(device,rows)
        normalized = normalize(profile, rows) if profile else []
        from .snmp_channels import host_measurements
        from .hardware_mib import hardware_measurements
        normalized.extend(host_measurements(rows))
        normalized.extend(hardware_measurements(rows))
        from .host_processes import configured as process_checks, process_measurements
        device_row = self.conn.execute("SELECT monitor_ports FROM devices WHERE name=?", (device,)).fetchone()
        normalized.extend(process_measurements(rows, process_checks(dict(device_row) if device_row else {})))
        from .windows_services import (
            configured as service_checks,
            configured_perf as perf_checks,
            perf_measurements,
            perf_values_from_rows,
            service_measurements,
        )
        _dev_cfg = dict(device_row) if device_row else {}
        normalized.extend(service_measurements(rows, service_checks(_dev_cfg)))
        _pchecks = perf_checks(_dev_cfg)
        if _pchecks:
            _pvals, _pobs = perf_values_from_rows(rows)
            normalized.extend(perf_measurements(_pvals, _pchecks, observed_at=_pobs))
        from .site04_vendor_identity import POLL_PARTIAL, unique_specs
        poll=self.conn.execute("SELECT error FROM mib_poll_status WHERE device=?",(device,)).fetchone()
        if poll and poll['error']==POLL_PARTIAL:
            normalized=unique_specs(normalized)
        if hasattr(self,"vendor_project"):
            normalized=self.vendor_project(device,profile,normalized)
        active = set()
        for item in normalized:
            active.add((item["sensor_type"], item.get("resource", "")))
            if item.get("skip_update"):
                continue
            self.upsert(
                item["sensor_type"], device=device, resource=item.get("resource", ""),
                value=item.get("value", ""), unit=item.get("unit", ""),
                status=item.get("status", "UNKNOWN"), message=item.get("message", ""),
                threshold=item.get("threshold", ""),
                source=item.get("source", f"vendor-profile:{profile.id}" if profile else "snmp-host-mib"),
                observed_at=item.get("observed_at"))
            active.add((item["sensor_type"], item.get("resource", "")))
        for row in self.conn.execute(
                "SELECT id,sensor_type,resource FROM sensors WHERE device=? AND (source LIKE ? OR source=?)",
                (device, prefix,"snmp-host-mib")).fetchall():
            if ((str(row["sensor_type"]), str(row["resource"] or "")) not in active
                    and (not hasattr(self,"vendor_prune") or self.vendor_prune(device))):
                self.conn.execute("DELETE FROM sensors WHERE id=?", (row["id"],))
        self.conn.commit()
        if hasattr(self,"vendor_complete"):
            self.vendor_complete(device,normalized)
        return self.list(device=device)

    def refresh_mib_summary(self, device):
        """Map only known semantic MIB families; unknown raw OIDs stay raw/advanced."""
        rows = self._query(
            "SELECT * FROM mib_values WHERE device=? ORDER BY name,oid", (device,))
        if hasattr(self,"vendor_row_filter"):
            rows = self.vendor_row_filter(device,rows or [])
        from .site04_vendor_identity import POLL_PARTIAL
        poll = self.conn.execute("SELECT error,ts FROM mib_poll_status WHERE device=?",(device,)).fetchone()
        if poll and poll["error"] == POLL_PARTIAL:
            # An incomplete set cannot support a global healthy loop verdict.
            # Do not create an unrelated sensor just because this mode is active.
            existing = self.conn.execute("SELECT id FROM sensors WHERE device=? AND sensor_type='loop_protection.health'",(device,)).fetchone()
            if existing or any("loopprotect" in str(r.get("name") or "").lower() for r in rows):
                self.upsert("loop_protection.health",device=device,value="",status="UNKNOWN",message="Positive-only vendor evidence; aggregate loop coverage Unknown",source="mib_values:loopprotect",observed_at=poll["ts"])
            return self.list(device=device)
        loop_values = [
            row for row in (rows or [])
            if "loopprotect" in str(row.get("name") or "").lower()
        ]
        if not loop_values:
            self.conn.execute(
                "DELETE FROM sensors WHERE device=? AND sensor_type='loop_protection.health'",
                (device,))
            self.conn.commit()
            return self.list(device=device)

        enabled_ports = set()
        enabled_known = False
        detected_ports = set()
        historical_ports = set()
        last_event_ports = set()
        for item in loop_values:
            name = str(item.get("name") or "").lower()
            raw = item.get("value")
            port_key = name.rsplit(".", 1)[-1] if "." in name else name
            if "portenable" in name:
                truth = _mib_truth(raw)
                if truth is not None:
                    enabled_known = True
                    if truth:
                        enabled_ports.add(port_key)
            if "loopdetected" in name and _mib_truth(raw) is True:
                detected_ports.add(port_key)
            if "loopcount" in name:
                try:
                    if int(str(raw).strip()) > 0:
                        historical_ports.add(port_key)
                except ValueError:
                    pass
            if "lastlooptime" in name:
                try:
                    if int(str(raw).strip()) > 0:
                        last_event_ports.add(port_key)
                except ValueError:
                    pass
        affected_ports = detected_ports | historical_ports
        status = "CRITICAL" if detected_ports else ("WARNING" if affected_ports else "OK")
        value = "loop_detected" if detected_ports else "healthy"
        enabled_text = str(len(enabled_ports)) if enabled_known else "unknown"
        self.upsert(
            "loop_protection.health", device=device, value=value, status=status,
            message=(f"Enabled ports={enabled_text} Loop detected={len(detected_ports)} "
                     f"Ports with loop history={len(affected_ports)} "
                     f"Ports with recorded last event={len(last_event_ports)}"),
            source="mib_values:loopprotect")
        return self.list(device=device)

    def refresh_endpoint_evidence(self, device=""):
        """Summarize persisted L2/L3 endpoint evidence without treating absence as failure."""
        where = " WHERE device=?" if device else ""
        params = (device,) if device else ()
        select = getattr(self, "topology_row_filter", lambda rows, category: rows)
        ip_rows = select([dict(r) for r in self._query("SELECT device,ip,ts FROM ip_neighbors" + where, params) or []], "ip_neighbors")
        arp_rows = select([dict(r) for r in self._query("SELECT device,ip,ts FROM arp_entries" + where, params) or []], "ip_neighbors")
        fdb_rows = select([dict(r) for r in self._query("SELECT device,mac,ts FROM vlan_fdb" + where, params) or []], "vlan_fdb")
        mac_rows = select([dict(r) for r in self._query("SELECT device,mac,ts FROM mac_table" + where, params) or []], "vlan_fdb")
        l3_count = len(ip_rows or []) + len(arp_rows or [])
        l2_count = len(fdb_rows or []) + len(mac_rows or [])
        self.upsert(
            "endpoint.arp_evidence", device=device,
            value=str(l3_count) if l3_count else "", unit="count",
            status="OK" if l3_count else "UNKNOWN",
            message=(f"Persisted ARP/IP-neighbor evidence entries={l3_count}" if l3_count
                     else "No L3 IP neighbor evidence collected; this is not a failure verdict"),
            source="ip_neighbors+arp_entries")
        self.upsert(
            "endpoint.fdb_evidence", device=device,
            value=str(l2_count) if l2_count else "", unit="count",
            status="OK" if l2_count else "UNKNOWN",
            message=(f"Persisted FDB/MAC evidence entries={l2_count}" if l2_count
                     else "No FDB/MAC evidence collected"),
            source="vlan_fdb+mac_table")
        return self.list(device=device or None)

    def refresh_device_health(self, device):
        self._refresh_device_state(device)
        self.refresh_interface_health(device)
        self.refresh_topology_health(device)
        self.refresh_mib_summary(device)
        self.refresh_endpoint_evidence(device)
        return self.list(device=device)

    def refresh_sensor_set(self, inventory=None):
        """Generate the normalized set from existing DB/cache evidence only."""
        if inventory is not None:
            try:
                if hasattr(inventory, "all"):
                    devices = inventory.all()
                else:
                    devices = inventory.list()
            except Exception:
                devices = []
            for item in devices:
                name = item.get("name") or item.get("id") or ""
                if name:
                    self.refresh_device_health(name)
        else:
            rows = self._query("SELECT name FROM devices ORDER BY name") or []
            for row in rows:
                if row.get("name"):
                    self.refresh_device_health(row["name"])
        self.refresh_endpoint_evidence("")
        return self.list()

    def refresh_static_health(self):
        """Backward-compatible aggregate endpoint-evidence refresh."""
        return self.refresh_endpoint_evidence("")

    def refresh_inventory_health(self, inventory):
        """Backward-compatible entrypoint for API/UI callers."""
        return self.refresh_sensor_set(inventory)
