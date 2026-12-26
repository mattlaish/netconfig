"""NI-4 operational alert lifecycle, maintenance, delivery retry and reports.

This layer consumes NI-3 normalized operational events.  It does not parse traps,
copy raw packets, or infer new topology.  Only unsuppressed events at/above the
configured severity threshold can become operational alerts.  Maintenance windows
suppress alert creation without deleting the underlying event evidence.
"""
from __future__ import annotations

import json
import os
import time
from .workspaces import enabled as workspace_enabled

from . import mailer
from .db import operational_alert_correlation_key

_ALERT_STATES = {"OPEN", "ACKNOWLEDGED", "RESOLVED"}
_SEVERITY_RANK = {
    "DEBUG": 0, "INFO": 1, "NOTICE": 2, "WARNING": 3,
    "MINOR": 4, "MAJOR": 5, "ERROR": 5, "CRITICAL": 6,
}


def _clean(value, limit=1024):
    return str(value or "").replace("\x00", "")[:limit]


def _event_metadata(event):
    raw = event.get("metadata") if event else None
    if isinstance(raw, dict):
        return dict(raw)
    try:
        value = json.loads(raw or "{}")
    except Exception:
        return {}
    return value if isinstance(value, dict) else {}


def _correlation_key(event):
    return operational_alert_correlation_key(event)


def _is_recovery(event):
    meta = _event_metadata(event)
    if str(event.get("source_type") or "").lower() == "sensor_transition":
        return str(meta.get("new_status") or event.get("status") or "").upper() == "OK"
    return str(event.get("status") or "").upper() in {"RECOVERED", "RESOLVED"}


class OperationalAlertLifecycle:
    def __init__(self, manager):
        self.manager = manager
        self.db = manager.db

    def _sensor_current(self,key,device,now,*,require_known=False):
        key=str(key or "")
        if key.startswith("sensor:"):
            key=key[len("sensor:"):]
        kind=key.split("|",1)[0]
        if kind=="network.ping":
            return self.manager.ping.current(device,now)["state"] in {"up","down"}
        prefix=kind+"|"+str(device)+"|"
        if key.startswith(prefix):
            from .service_channels import current
            item=current(self.manager,device,kind,key[len(prefix):],now)
            if item is None and hasattr(self.manager,"snmp_channels"):
                item=self.manager.snmp_channels.current(device,kind,key[len(prefix):],now)
            if item is None and hasattr(self.manager,"interface_channels"):
                item=self.manager.interface_channels.current(device,kind,key[len(prefix):],now)
            if item is None:
                row=self.db.conn.execute("SELECT source,updated_at FROM sensors WHERE device=? AND sensor_type=? AND resource=?",(device,kind,key[len(prefix):])).fetchone()
                if row and str(row['source']).startswith(('vendor-profile:','snmp-host-mib')):
                    from .site_snmp_controller import vendor_current_rows
                    return bool(vendor_current_rows(self.manager,device,[{'ts':row['updated_at']}]))
            return (item is None and not require_known) or (item is not None and item["state"] in {"up","down"})
        return not require_known

    # Longest a queued alert email waits for this node's own observation.
    FOREIGN_SOURCE_WAIT_SECONDS = 3600

    def _awaiting_own_observation(self, key, device, row, now):
        """True when the latest central result was saved by another node.

        After scheduler leadership moves (PostgreSQL), results stamped by the
        previous node are not current here until this node observes again.
        That is a wait, not a reason to drop the queued email. Bounded in time
        and only while the check is still configured on an enabled central
        device.
        """
        if getattr(self.db.conn, "dialect", "sqlite") != "postgres":
            return False
        if not (0 <= now - float(row.get("created_ts") or 0) <= self.FOREIGN_SOURCE_WAIT_SECONDS):
            return False
        key = str(key or "")
        if key.startswith("sensor:"):
            key = key[len("sensor:"):]
        kind = key.split("|", 1)[0]
        prefix = kind + "|" + str(device) + "|"
        if not key.startswith(prefix) or kind == "network.ping":
            return False
        resource = key[len(prefix):]
        item = self.manager.channels.for_device(device, kind, resource)
        source = str((item or {}).get("source_key") or "")
        own = str(getattr(self.manager, "cluster_owner_id", "controller"))[:256]
        if not source or source == own or source.startswith("site:"):
            return False
        dev = self.manager.inv.get(device)
        if not dev or not dev.get("enabled"):
            return False
        from .site_collectors import assigned_devices
        from .stop_checks import sensor_job
        return device not in assigned_devices(self.manager) and sensor_job(self.manager, dev, kind, resource) is not None

    def _threshold_rank(self):
        name = str(self.manager.settings.get("operational_alert_min_severity", "WARNING") or "WARNING").upper()
        return _SEVERITY_RANK.get(name, _SEVERITY_RANK["WARNING"])

    def _link_admitted(self, key, device):
        prefix = "sensor:interface.status|" + str(device) + "|"
        if not str(key or "").startswith(prefix):
            return True
        from .interface_channels import link_alert_selected
        return link_alert_selected(self.manager, device, key[len(prefix):])

    def _qualifies(self, event):
        if int(event.get("suppressed") or 0):
            return False
        return _SEVERITY_RANK.get(str(event.get("severity") or "INFO").upper(), 1) >= self._threshold_rank()

    def active_maintenance(self, device, now=None):
        now = time.time() if now is None else float(now)
        return self.db.active_maintenance_window(_clean(device, 255), now)

    def reconcile_sensor_conditions(self, device=None, now=None, *, identities=None):
        """Reconcile persistent firing Sensors without inventing transitions.

        Manual resolution of a still-firing Sensor reopens the same alert
        lifecycle on the next Sensor refresh. Events observed during maintenance
        are re-evaluated after maintenance ends. The method is DB-only and does
        not poll devices.
        """
        if not workspace_enabled(self.manager.settings, "alerts"):
            return []
        now = time.time() if now is None else float(now)
        if identities is None:
            sensors = self.manager.sensors.list(device=device, limit=2000)
        else:
            # At most two legacy scalar metrics per central acquisition row.
            # Only the actually acquired target identities may be reconciled.
            identities = sorted(set(identities))
            if not identities:
                return []
            if not device or len(identities) > 256:
                raise ValueError("Target-scoped Sensor reconciliation exceeds its budget.")
            placeholders = ",".join("(?,?)" for _ in identities)
            args = [device, *(part for identity in identities for part in identity)]
            sensors = [dict(r) for r in self.db.conn.execute(
                "SELECT * FROM sensors WHERE device=? AND (sensor_type,resource) IN (" + placeholders + ")", args).fetchall()]
        firing = [s for s in sensors if str(s.get("status") or "").upper() in {"WARNING", "CRITICAL"}]
        firing = [s for s in firing if self._sensor_current(
            self.manager.sensors.sensor_key(s["sensor_type"],s["device"],s["resource"]),s["device"],now)]
        if not firing:
            return []

        # Build one bounded latest-event map once; do not execute one query per
        # Sensor. Sensor events carry the durable sensor_key in metadata.
        events = self.db.operational_events(
            limit=5000, device=device, include_suppressed=True, source_type="sensor_transition")
        latest_event = {}
        for event in events:
            meta = _event_metadata(event)
            sensor_key = str(meta.get("sensor_key") or "")
            if sensor_key and sensor_key not in latest_event:
                latest_event[sensor_key] = event

        changed = []
        for sensor in firing:
            sensor_key = self.manager.sensors.sensor_key(
                sensor.get("sensor_type") or "", sensor.get("device") or "",
                sensor.get("resource") or "")
            correlation_key = "sensor:" + sensor_key[:900]
            if self.db.active_operational_alert_for_correlation(correlation_key):
                continue
            sensor_device = str(sensor.get("device") or "")
            if not self._link_admitted(correlation_key, sensor_device):
                continue
            if self.active_maintenance(sensor_device, now):
                continue
            from .availability_reports import recovery_wait
            if recovery_wait(self.manager,sensor_key,sensor_device,now):
                continue
            if self.db.active_operational_suppressions(sensor_device, now):
                continue

            if self.manager.sensor_dependencies.decision(sensor_key, sensor_device, now):
                continue

            previous = self.db.latest_operational_alert_for_correlation(correlation_key)
            if (previous and previous.get("state") == "RESOLVED" and
                    str(previous.get("resolved_by") or "") != "sensor-recovery"):
                row = self.db.reopen_operational_alert(previous["id"], now)
                self.db.audit("sensor-reconcile", "operational_alert_reopen", str(row["id"]),
                              f'{row.get("device","")} persistent Sensor condition')
                if self._alert_notifications_enabled():
                    self.db.enqueue_notification("ALERT_OPEN", now, alert_id=row["id"])
                changed.append(row)
                continue

            # A transition/initial-bad event that occurred during maintenance has
            # durable evidence but no alert. Re-evaluate that same event after the
            # window ends rather than manufacturing a fake Sensor transition.
            event = latest_event.get(sensor_key)
            if not event or str(event.get("status") or "").upper() != str(sensor.get("status") or "").upper():
                continue
            # Stored suppression describes the original observation, not a
            # perpetual verdict. Recheck current authority after expiry without
            # rewriting evidence or creating a fake Sensor transition.
            row = self.observe_event(event, now=now, recheck_suppression=True)
            if row and not row.get("maintenance_suppressed"):
                changed.append(row)
        return changed

    def observe_event(self, event, now=None, *, recheck_suppression=False):
        """Attach the canonical MC-4 alert lifecycle to normalized evidence.

        One Sensor condition owns at most one active alert. Severity escalation
        touches that alert; an OK recovery transition resolves it automatically.
        Maintenance/dependency suppression still prevents alert creation while
        preserving the event evidence.
        """
        if not event or not event.get("id") or not workspace_enabled(self.manager.settings, "alerts"):
            return None
        if event.get("source_type") in {"sensor_flap", "interface_poll_hold"}:
            return None
        now = float(event.get("last_ts") or time.time()) if now is None else float(now)
        meta = _event_metadata(event)
        if meta.get("sensor_key") and not self._sensor_current(meta["sensor_key"],event.get("device") or "",now):
            return None
        existing = self.db.operational_alert_for_event(event["id"])
        if existing:
            row = self.db.touch_operational_alert(existing["id"], event)
            self.db.set_operational_event_lifecycle_refs(event["id"], alert_id=row["id"])
            return row

        key = _correlation_key(event)
        active = self.db.active_operational_alert_for_correlation(key)
        if _is_recovery(event):
            if not active:
                return None
            self.db.touch_operational_alert_recovery(active["id"], event)
            row = self.db.update_operational_alert_state(
                active["id"], "RESOLVED", "sensor-recovery",
                _clean(event.get("message") or "automatic recovery", 1024), now)
            self.db.set_operational_event_lifecycle_refs(event["id"], alert_id=row["id"])
            self.db.audit("sensor-recovery", "operational_alert_auto_resolve", str(row["id"]),
                          f'{row.get("device","")} {event.get("event_type","")}')
            if self._alert_notifications_enabled():
                self._queue_link_notification("ALERT_RESOLVED", row, now)
            return row

        if active:
            row = self.db.touch_operational_alert(active["id"], event)
            self.db.set_operational_event_lifecycle_refs(event["id"], alert_id=row["id"])
            return row
        # Actual wire link traps remain evidence; the selected Poll condition
        # owns notification and recovery. No separate trap alert is created.
        if (event.get("source_type") == "snmp_trap" and meta.get("protocol") == "snmp-trap"
                and event.get("event_type") in {"LINK_DOWN", "LINK_UP"}):
            return None
        if not self._link_admitted(key, event.get("device") or ""):
            return None
        if (meta.get("sensor_key") and meta.get("dependency_identity_exact") is True and event.get("source_type") == "sensor_transition"
                and self.manager.sensor_dependencies.decision(meta["sensor_key"], event.get("device") or "",
                                                              now if recheck_suppression else time.time())):
            return None
        candidate = event
        if recheck_suppression and int(event.get("suppressed") or 0):
            if (event.get("source_type") != "sensor_transition" or not meta.get("sensor_key")
                    or not self._sensor_current(meta["sensor_key"], event.get("device") or "", now, require_known=True)
                    or self.db.active_operational_suppressions(event.get("device") or "", now)):
                return None
            candidate = dict(event, suppressed=0)
        if not self._qualifies(candidate):
            return None
        maint = self.active_maintenance(event.get("device") or "", now)
        if maint:
            self.db.set_operational_event_lifecycle_refs(event["id"], maintenance_window_id=maint["id"])
            return {"maintenance_suppressed": True, "maintenance_window_id": maint["id"]}
        if event.get('source_type')=='sensor_transition' and meta.get('sensor_key'):
            from .availability_reports import recovery_wait
            wait=recovery_wait(self.manager,meta['sensor_key'],event.get('device') or '',now)
            if wait:
                return {'maintenance_suppressed':True,'recovery_wait':True,'ready_after':wait['ready_after']}
        alert = self.db.create_operational_alert(event, correlation_key=key, opened_ts=now)
        self.db.set_operational_event_lifecycle_refs(event["id"], alert_id=alert["id"])
        self.db.audit("operational-events", "operational_alert_open", str(alert["id"]),
                      f'{alert.get("device","")} {alert.get("event_type","")}')
        if self._alert_notifications_enabled():
            self._queue_link_notification("ALERT_OPEN", alert, now)
        return alert

    def _queue_link_notification(self, kind, alert, now):
        """Optional quiet period for confirmed Link cycles, never other Sensors.

        Keep the existing outbox and actual alert history. Coalesce only when
        the automatic recovery precedes the deadline and every opening delivery
        is still untouched. Attempted/sent/ambiguous deliveries remain normal.
        """
        key = str(alert.get("correlation_key") or "")
        if not key.startswith("sensor:interface.status|" + alert["device"] + "|"):
            return self.db.enqueue_notification(kind, now, alert_id=alert["id"])
        from .monitor_inheritance import effective_link_delay
        try:
            delay = effective_link_delay(self.manager, alert["device"])["seconds"]
        except ValueError:
            delay = 0
            self.db.audit("operational-events", "link_quiet_policy_invalid", str(alert["id"]), "Immediate notification; invalid inheritance.")
        conn = self.db.conn
        from .storage_transactions import write_transaction
        with write_transaction(conn):
            wall = time.time()
            if kind == "ALERT_OPEN" and delay:
                row = self.db.enqueue_notification(kind, wall, alert_id=alert["id"])
                conn.execute("UPDATE notification_deliveries SET next_attempt_ts=? WHERE id=?", (wall+delay,row["id"]))
                return row
            if kind == "ALERT_RESOLVED" and alert.get("resolved_by") == "sensor-recovery":
                opening = conn.execute("SELECT * FROM notification_deliveries WHERE alert_id=? AND kind='ALERT_OPEN'", (alert["id"],)).fetchall()
                if len(opening)==1 and opening[0]["state"]=="PENDING" and not opening[0]["attempts"] and opening[0]["next_attempt_ts"]>wall:
                    old = opening[0]
                    changed = conn.execute("UPDATE notification_deliveries SET state='SUPPRESSED',last_error=? "
                        "WHERE id=? AND state='PENDING' AND attempts=0 AND next_attempt_ts>?",
                        ("Confirmed recovery within unsent Link quiet period",old["id"],wall))
                    if changed.rowcount == 1:
                        row=self.db.enqueue_notification(kind, wall, alert_id=alert["id"])
                        conn.execute("UPDATE notification_deliveries SET state='SUPPRESSED',last_error=? WHERE id=?",
                                     ("Paired unsent Link cycle coalesced",row["id"]))
                        return row
            return self.db.enqueue_notification(kind, now, alert_id=alert["id"])

    def _alert_notifications_enabled(self):
        # MC-4 preserves the old monitor SMTP behaviour while the dedicated
        # operational-notification toggle remains available.
        return bool(self.manager.settings.get("operational_notifications_enabled")
                    or self.manager.settings.get("smtp_enabled"))

    def get(self, alert_id):
        return self.db.get_operational_alert(int(alert_id))

    def list(self, state=None, device=None, limit=200):
        if state:
            state = str(state).upper()
            if state not in _ALERT_STATES:
                raise ValueError("invalid alert state")
        return self.db.list_operational_alerts(state=state, device=device, limit=limit)

    def acknowledge(self, alert_id, actor, note="", now=None):
        now = time.time() if now is None else float(now)
        row = self.get(alert_id)
        if not row:
            raise ValueError("operational alert not found")
        if row["state"] == "RESOLVED":
            raise ValueError("resolved alert cannot be acknowledged")
        if row["state"] == "ACKNOWLEDGED":
            return row
        out = self.db.update_operational_alert_state(alert_id, "ACKNOWLEDGED", _clean(actor,128), _clean(note,1024), now)
        self.db.audit(actor, "operational_alert_ack", str(alert_id), _clean(note,500))
        return out

    def resolve(self, alert_id, actor, note="", now=None):
        now = time.time() if now is None else float(now)
        row = self.get(alert_id)
        if not row:
            raise ValueError("operational alert not found")
        if row["state"] == "RESOLVED":
            return row
        out = self.db.update_operational_alert_state(alert_id, "RESOLVED", _clean(actor,128), _clean(note,1024), now)
        self.db.audit(actor, "operational_alert_resolve", str(alert_id), _clean(note,500))
        if self._alert_notifications_enabled():
            self.db.enqueue_notification("ALERT_RESOLVED", now, alert_id=int(alert_id))
        return out

    def add_maintenance(self, name, actor, *, minutes=60, device="", reason="", start_ts=None, now=None, recovery_seconds=0):
        now = time.time() if now is None else float(now)
        start = now if start_ts is None else float(start_ts)
        minutes = int(minutes)
        if not _clean(name, 160):
            raise ValueError("maintenance name is required")
        if minutes < 1 or minutes > 43200:
            raise ValueError("maintenance duration must be 1..43200 minutes")
        if device and not self.manager.inv.get(device):
            raise ValueError("maintenance device not found")
        from .storage_transactions import write_transaction
        with write_transaction(self.db.conn):
            row = self.db.add_maintenance_window(_clean(name,160), _clean(device,255), start,
                                                 start + minutes * 60, _clean(reason,1024),
                                                 _clean(actor,128), now,recovery_seconds=recovery_seconds)
            self.db.audit(actor, "maintenance_window_add", str(row["id"]),
                          f'{row["name"]} device={row["device"] or "all"} recovery_seconds={recovery_seconds}')
        return row

    def maintenance(self, active_only=False, now=None):
        return self.db.list_maintenance_windows(active_only=active_only, now=now)

    def cancel_maintenance(self, window_id, actor, now=None):
        now = time.time() if now is None else float(now)
        row = self.db.cancel_maintenance_window(window_id, _clean(actor,128), now)
        if not row:
            raise ValueError("maintenance window not found")
        self.db.audit(actor, "maintenance_window_cancel", str(window_id), row.get("name") or "")
        self.reconcile_sensor_conditions(device=(row.get("device") or None), now=now)
        return row

    def add_report_schedule(self, name, actor, *, interval_seconds=86400, lookback_hours=24,
                            first_run_ts=None, now=None, availability_group="", availability_days=0):
        now = time.time() if now is None else float(now)
        interval_seconds = int(interval_seconds)
        lookback_hours = int(lookback_hours)
        if not _clean(name,160):
            raise ValueError("report schedule name is required")
        if interval_seconds < 300 or interval_seconds > 2678400:
            raise ValueError("report interval must be 300..2678400 seconds")
        if lookback_hours < 1 or lookback_hours > 8760:
            raise ValueError("report lookback must be 1..8760 hours")
        availability_group = str(availability_group or "").strip()
        availability_days = int(availability_days or 0)
        if availability_group:
            if not self.db.conn.execute("SELECT 1 FROM groups WHERE name=?", (availability_group,)).fetchone():
                raise ValueError("Choose an existing group for the availability report.")
            if not 1 <= availability_days <= 30:
                raise ValueError("Availability report days must be 1..30.")
        else:
            availability_days = 0
        first = now + interval_seconds if first_run_ts is None else float(first_run_ts)
        row = self.db.add_report_schedule(_clean(name,160), interval_seconds, lookback_hours,
                                          first, _clean(actor,128), now, availability_group=availability_group,
                                          availability_days=availability_days)
        self.db.audit(actor, "operational_report_schedule_add", str(row["id"]), row["name"])
        return row

    def report_schedules(self):
        return self.db.list_report_schedules()

    def set_report_schedule_enabled(self, schedule_id, enabled, actor, now=None):
        now = time.time() if now is None else float(now)
        self.db.set_report_schedule_enabled(schedule_id, enabled, _clean(actor,128), now)
        self.db.audit(actor, "operational_report_schedule_state", str(schedule_id), "enabled" if enabled else "disabled")
        rows = [x for x in self.db.list_report_schedules() if x["id"] == int(schedule_id)]
        if not rows:
            raise ValueError("report schedule not found")
        return rows[0]

    def _summary(self, start_ts, end_ts):
        ev = self.db.conn.execute(
            "SELECT severity,event_type,suppressed,COUNT(*) AS rows,SUM(event_count) AS observations FROM operational_events WHERE last_ts>=? AND last_ts<=? GROUP BY severity,event_type,suppressed",
            (float(start_ts), float(end_ts))).fetchall()
        alerts = self.db.conn.execute(
            "SELECT state,severity,COUNT(*) AS count FROM operational_alerts WHERE last_ts>=? AND last_ts<=? GROUP BY state,severity",
            (float(start_ts), float(end_ts))).fetchall()
        return {
            "window": {"start_ts": float(start_ts), "end_ts": float(end_ts)},
            "events": [dict(r) for r in ev],
            "alerts": [dict(r) for r in alerts],
            "active_maintenance": len(self.db.list_maintenance_windows(active_only=True, now=end_ts)),
            "active_dependency_suppressions": len(self.db.operational_suppressions(active_only=True, now=end_ts)),
        }

    def run_report(self, *, schedule_id=None, lookback_hours=None, now=None, actor="scheduler"):
        now = time.time() if now is None else float(now)
        schedule = None
        if schedule_id is not None:
            schedule = next((x for x in self.db.list_report_schedules() if x["id"] == int(schedule_id)), None)
            if not schedule:
                raise ValueError("report schedule not found")
        hours = int(lookback_hours if lookback_hours is not None else (schedule["lookback_hours"] if schedule else 24))
        if hours < 1 or hours > 8760:
            raise ValueError("report lookback must be 1..8760 hours")
        start = now - hours * 3600
        summary = self._summary(start, now)
        status = "COMPLETE"
        if schedule and schedule.get("availability_group"):
            from .report_availability import availability_section
            summary["availability"] = availability_section(self.manager, schedule["availability_group"],
                                                           int(schedule.get("availability_days") or 0), now=now)
            if summary["availability"].get("error") or summary["availability"].get("incomplete"):
                status = "PARTIAL"
        run = self.db.create_report_run(schedule["id"] if schedule else None, now, now, status,
                                        start, now, json.dumps(summary, sort_keys=True, separators=(",", ":")))
        self.db.audit(actor, "operational_report_run", str(run["id"]), f"lookback_hours={hours}")
        if self.manager.settings.get("operational_notifications_enabled"):
            delivery = self.db.enqueue_notification("REPORT", now, report_run_id=run["id"])
            self.db.set_report_delivery(run["id"], delivery["id"])
            run["delivery_id"] = delivery["id"]
        return self._decode_run(run)

    def _decode_run(self, run):
        out = dict(run)
        try:
            out["summary"] = json.loads(out.get("summary") or "{}")
        except Exception:
            out["summary"] = {}
        return out

    def report_runs(self, limit=100):
        return [self._decode_run(x) for x in self.db.list_report_runs(limit)]

    def run_due_reports(self, now=None):
        now = time.time() if now is None else float(now)
        out = []
        for schedule in self.db.due_report_schedules(now):
            try:
                out.append(self.run_report(schedule_id=schedule["id"], now=now, actor="scheduler"))
            finally:
                nxt = max(now, float(schedule.get("next_run_ts") or now)) + int(schedule["interval_seconds"])
                self.db.update_report_schedule_next(schedule["id"], nxt, "scheduler", now)
        return out

    def _delivery_primary(self, alert, now):
        """Current bundle primary, not a rewrite of the original alert evidence."""
        key = str(alert.get("correlation_key") or "")
        if not key.startswith("sensor:") or not hasattr(self.manager, "channels"):
            return None
        kind = key[len("sensor:"):].split("|", 1)[0]
        device = alert["device"]
        prefix = f"sensor:{kind}|{device}|"
        if not key.startswith(prefix):
            return None
        resource = key[len(prefix):]
        from .service_channels import ALIASES as service_aliases
        from .interface_channels import ALIASES as interface_aliases
        parent = service_aliases.get(kind, "interface.status" if kind in interface_aliases else kind)
        item = self.manager.channels.for_device(device, parent, resource)
        if not item:
            return None
        return self.manager.channels.presentation(item, now=now)["primary_result"]

    def _delivery_message(self, row, now=None):
        kind = row["kind"]
        if kind in {"ALERT_OPEN", "ALERT_RESOLVED", "ALERT_REMINDER", "ALERT_ESCALATION", "ALERT_ESCALATION_2", "ALERT_ESCALATION_3"}:
            alert = self.get(row.get("alert_id"))
            if not alert:
                raise ValueError("alert missing for delivery")
            subject = f'NetConfig {kind.replace("_", " ").title()}: {alert["device"] or alert["event_type"]}'
            body = (f'Alert #{alert["id"]}\nState: {alert["state"]}\nSeverity: {alert["severity"]}\n'
                    f'Device: {alert["device"]}\nEvent: {alert["event_type"]}\nMessage: {alert["message"]}\n')
            primary = self._delivery_primary(alert, time.time() if now is None else now)
            if primary is not None:
                value = primary["value"]
                shown = "Unknown" if value is None else str(value)
                body += (f'Current primary at delivery: {primary["label"]}: {shown}'
                         f' {primary["unit"]} ({primary["status"]})\n')
            return subject, body
        if kind == "REPORT":
            run = next((x for x in self.report_runs(500) if x["id"] == int(row.get("report_run_id") or 0)), None)
            if not run:
                raise ValueError("report run missing for delivery")
            subject = f'NetConfig operational report #{run["id"]}'
            from .report_availability import email_text
            body = email_text(run) + json.dumps(run["summary"], indent=2, sort_keys=True)
            return subject, body
        raise ValueError("unknown delivery kind")

    def process_notifications(self, now=None, limit=50):
        now = time.time() if now is None else float(now)
        if not workspace_enabled(self.manager.settings, "alerts") or not self.manager.settings.get("operational_notifications_enabled"):
            return []
        max_attempts = max(1, int(self.manager.settings.get("operational_notification_max_attempts", 5)))
        base = max(1, int(self.manager.settings.get("operational_notification_backoff_base_seconds", 60)))
        cap = max(base, int(self.manager.settings.get("operational_notification_backoff_max_seconds", 3600)))
        from . import notification_policy as policy, notification_receipts as receipts
        configured=None
        invalid=False
        try:
            configured=policy.read(self.manager.settings,self.db.conn)
        except (ValueError,TypeError,RecursionError,OverflowError):
            invalid=True
        if configured is not None and not invalid:
            policy.queue_due(self,configured,now)
        auth = None
        out = []
        for row in self.db.due_notifications(now, limit):
            # A short Link cycle may have been coalesced since the due-list read.
            latest=self.db.conn.execute("SELECT * FROM notification_deliveries WHERE id=?",(row["id"],)).fetchone()
            if not latest or latest["state"] not in {"PENDING","RETRY"} or latest["next_attempt_ts"]>now:
                continue
            row=dict(latest)
            alert = self.db.get_operational_alert(row["alert_id"]) if row.get("alert_id") else None
            # PAU-05 / notification delivery: do not consume SMTP attempts
            # for an already queued alert while an admitted maintenance window
            # is active. Short bounded recheck notices explicit cancellation.
            # Report deliveries are not device alerts and remain independent.
            if alert:
                window=self.active_maintenance(alert['device'],now)
                if window:
                    held=self.db.defer_maintenance_notification(row['id'],now,min(window['end_ts'],now+60),window['id'])
                    if held:
                        out.append(held)
                    continue
            if alert:
                from .notification_pauses import active as notification_pause
                pause=notification_pause(self.manager,alert.get('correlation_key'),alert['device'],now)
                if pause:
                    held=self.db.defer_notification(row['id'],now,min(pause['end_ts'],now+60),
                        'Notification-only hold '+pause['batch']+': delivery deferred')
                    if held:
                        out.append(held)
                    continue
            # A new reviewed policy may have committed during the prior delivery.
            # Re-read for each alert; a queue-time policy is not delivery authority.
            if row["kind"] in policy.ALERT_KINDS:
                configured=None
                invalid=False
                try:
                    raw_authority,authority_revision=policy._authority(self.manager.settings,self.db.conn)
                    configured=policy.parse(self.manager.settings,raw_authority) if raw_authority is not None else None
                except (ValueError,TypeError,RecursionError,OverflowError):
                    invalid=True
            effective_policy=configured
            if alert and not invalid and configured is not None and row["kind"] in policy.ALERT_KINDS:
                try:
                    effective_policy=policy.effective(self.manager,configured,alert)
                    if row["kind"]=="ALERT_OPEN":
                        verdict=policy.down_delay(self,alert,now,effective_policy["down_delay_seconds"],since=row["created_ts"])
                        latest_open=policy._latest_open(self.db.conn,alert["id"]) if verdict!="not-applicable" else None
                        if verdict=="closed" or (latest_open and latest_open["id"]!=row["id"]):
                            out.append(receipts.suppress(self,row,now,
                                error="Delayed Down opening closed or superseded"))
                            continue
                        if verdict=="wait":
                            held=self.db.defer_notification(row["id"],now,now+60,"Awaiting linked Down observations; delivery deferred")
                            if held:
                                out.append(held)
                            continue
                    if row["kind"]=="ALERT_RESOLVED":
                        verdict=policy.recovery_delay(self,alert,now,effective_policy["recovery_delay_seconds"],since=row["created_ts"])
                        if verdict=="closed":
                            out.append(receipts.suppress(self,row,now,error="Delayed recovery superseded"))
                            continue
                        if verdict=="wait":
                            held=self.db.defer_notification(row["id"],now,now+60,"Awaiting linked Up observations; delivery deferred")
                            if held:
                                out.append(held)
                            continue
                except (ValueError,TypeError,RecursionError,OverflowError):
                    held=self.db.defer_notification(row["id"],now,now+60,"Notification scope or evidence invalid; delivery deferred")
                    if held:
                        out.append(held)
                    continue
            if alert and (not self._sensor_current(alert.get("correlation_key"),alert["device"],now)
                          or (row["kind"] == "ALERT_OPEN" and not self._link_admitted(
                              alert.get("correlation_key"), alert["device"]))):
                if (self._link_admitted(alert.get("correlation_key"), alert["device"])
                        and self._awaiting_own_observation(alert.get("correlation_key"), alert["device"], row, now)):
                    held=self.db.defer_notification(row["id"],now,now+60,
                        "Awaiting this node's own observation after a leadership change; delivery deferred")
                    if held:
                        out.append(held)
                    continue
                out.append(receipts.suppress(self,row,now,
                                                      error="Monitoring is paused or its result is no longer current"))
                continue
            delivery_settings=self.manager.settings
            route_label=None
            if row["kind"] in policy.ALERT_KINDS:
                if invalid:
                    held=self.db.defer_notification(row["id"],now,now+60,"Notification policy invalid or unsupported; delivery deferred")
                    if held:
                        out.append(held)
                    continue
                if row["kind"] in policy.FOLLOWUPS and (configured is None or not policy.followup_current(self,row,alert,now,effective_policy)
                        or (row["kind"]=="ALERT_REMINDER" and not effective_policy["max_repeats"])):
                    out.append(receipts.suppress(self,row,now,
                                                          error="Follow-up no longer authorized or current"))
                    continue
                from . import notification_https
                # No fallback from independent transport to SMTP on a later cycle item.
                if getattr(self.db.conn,'dialect','sqlite') in {'sqlite','postgres'} and alert:
                    opening=policy._latest_open(self.db.conn,alert['id'])
                    if row['kind']!='ALERT_OPEN' and opening and notification_https.independent_marker(self.db.conn,opening['id']) and not os.environ.get(notification_https.INDEPENDENT_ENV):
                        out.append(receipts.suppress(self,row,now,error='Independent opening transport disabled'))
                        continue
                if notification_https.INDEPENDENT_ENV in os.environ:
                    try:
                        if not configured or not notification_https.enabled_here(self.manager):
                            raise ValueError('Independent route requires policy and supported storage')
                        result=notification_https.stage_independent(self,row,now)
                    except (ValueError,TypeError,RuntimeError,OSError,KeyError,RecursionError,OverflowError):
                        result=self.db.defer_notification(row['id'],now,now+60,'Independent HTTPS authority unavailable; no SMTP fallback')
                    if result:
                        out.append(result)
                    continue
                if configured is not None:
                    recipients,route_label=policy.route(effective_policy,row["kind"],now)
                    if not recipients:
                        held=self.db.defer_notification(row["id"],now,now+60,"No matching holiday route; delivery deferred" if route_label=="no matching holiday route" else "No matching on-call route; delivery deferred")
                        if held:
                            out.append(held)
                        continue
                    delivery_settings=dict(self.manager.settings,smtp_to=",".join(recipients))
            tracked=bool(receipts.records(self.db.conn,row["id"]))
            receipt_enabled=bool(effective_policy and effective_policy.get("recipient_receipts") and row["kind"] in policy.ALERT_KINDS)
            if tracked or receipt_enabled:
                # The fixed route can never fall back to legacy whole-batch retry.
                if not receipt_enabled or route_label is None:
                    out.append(receipts.suppress(self,row,now,error="Recipient policy disabled; fixed route not retried"))
                    continue
                try:
                    subject,body=self._delivery_message(row,now=now)
                    if auth is None:
                        auth=mailer.resolve_auth(self.manager)
                    pending,admitted=receipts.claim(self,row,delivery_settings,now,receipt_enabled,max_attempts)
                except (ValueError,TypeError,RecursionError,OverflowError):
                    held=self.db.defer_notification(row["id"],now,now+60,"Recipient authority invalid; delivery deferred")
                    if held:
                        out.append(held)
                    continue
                if not pending:
                    if admitted:
                        out.append(admitted)
                    continue
                password,oauth_token=auth
                from . import notification_email_actions as email_actions
                body=email_actions.append(self,admitted,body)
                try:
                    outcomes=mailer.send_mail_receipts(dict(delivery_settings,smtp_to=",".join(pending)),subject,body,password=password,oauth_token=oauth_token)
                except Exception:
                    outcomes={a:("UNKNOWN",None) for a in pending}
                updated=receipts.complete(self,admitted,pending,outcomes,now,max_attempts,base,cap,alert_before=alert)
                out.append(updated)
                continue
            if auth is None:
                auth = mailer.resolve_auth(self.manager)
            password, oauth_token = auth
            if getattr(self.db.conn,"dialect","sqlite")=="postgres":
                # Existing legacy route only. Commit the one-attempt admission
                # before network I/O; a lost commit or SMTP receipt is not replayed.
                try:
                    subject,body=self._delivery_message(row,now=now)
                    route=None
                    if row["kind"] in policy.ALERT_KINDS:
                        # With or without a policy, as on SQLite: every alert
                        # attempt records its route intent (retention evidence).
                        route={"raw":raw_authority,"revision":authority_revision,"settings":delivery_settings,
                               "effective":effective_policy,"label":route_label}
                    admitted,terminal=receipts.claim_legacy(self,row,now,alert_before=alert,route=route)
                except (ValueError,TypeError,RecursionError,OverflowError):
                    held=self.db.defer_notification(row['id'],now,now+60,'Legacy notification authority unavailable')
                    if held:
                        out.append(held)
                    continue
                if terminal:
                    out.append(terminal)
                if not admitted:
                    continue
                try:
                    outcome,detail=mailer.send_mail_outcome(delivery_settings,subject,body,password=password,oauth_token=oauth_token)
                except Exception:
                    outcome,detail=mailer.UNKNOWN,''
                updated=receipts.complete_legacy(self.db,admitted,outcome==mailer.ACCEPTED,time.time(),
                                                 outcome=outcome,detail=_clean(detail,400),
                                                 max_attempts=max_attempts,base=base,cap=cap)
                if updated:
                    out.append(updated)
                continue
            attempts = int(row.get("attempts") or 0) + 1
            try:
                subject, body = self._delivery_message(row, now=now)
                if row["kind"] in policy.ALERT_KINDS and getattr(self.db.conn,"dialect","sqlite")=="sqlite":
                    from . import notification_reconciliation as reconciliation
                    delivery_settings=dict(delivery_settings)
                    reconciliation.legacy_intent(self.manager,row,attempts,delivery_settings,raw_authority,authority_revision,effective_policy,route_label)
                ok, msg = mailer.send_mail(delivery_settings, subject, body,
                                           password=password, oauth_token=oauth_token)
            except Exception as exc:
                ok, msg = False, f"{type(exc).__name__}: {exc}"
            if ok:
                updated = self.db.update_notification(row["id"], "SENT", attempts, now, error="")
            elif attempts >= max_attempts or msg == mailer.PARTIAL_ACCEPTANCE:
                updated = self.db.update_notification(row["id"], "FAILED", attempts, now, error=_clean(msg,500))
            else:
                delay = min(cap, base * (2 ** (attempts - 1)))
                updated = self.db.update_notification(row["id"], "RETRY", attempts, now,
                                                      next_attempt_ts=now + delay, error=_clean(msg,500))
            if route_label is not None:
                import hashlib
                recipient_digest=hashlib.sha256(delivery_settings["smtp_to"].encode()).hexdigest()
                field={"fallback":"fallback","on-call":"shifts","on-call rotation":"rotation","holiday":"holidays","escalation":"escalation_recipients"}.get(route_label)
                origin=effective_policy.get("scope_sources",{}).get(field,"global")
                self.db.audit("notification-policy","notification_route_attempt",str(row["id"]),
                              route_label+"; origin="+_clean(origin,255)+"; state="+updated["state"]+"; recipients_sha256="+recipient_digest)
            out.append(updated)
        from . import notification_https
        notification_https.process(self,now)
        return [dict(self.db.conn.execute("SELECT * FROM notification_deliveries WHERE id=?",(r["id"],)).fetchone()) if r and getattr(self.db.conn,"dialect","sqlite") in {"sqlite","postgres"} and notification_https.independent_marker(self.db.conn,r["id"]) else r for r in out]

    def notifications(self, limit=100):
        return self.db.list_notifications(limit)

    def tick(self, now=None):
        if not workspace_enabled(self.manager.settings, "alerts"):
            return {"reports": [], "deliveries": []}
        now = time.time() if now is None else float(now)
        return {"reports": self.run_due_reports(now), "deliveries": self.process_notifications(now)}


def poller(manager, interval, stop):
    interval = max(30, int(interval))
    while not stop.is_set():
        try:
            if manager.scheduler_leader("operational-lifecycle"):
                manager.alert_lifecycle.tick()
        except Exception as exc:
            manager.db.audit("scheduler", "operational_lifecycle_failed", "ni4", str(exc)[:500])
        stop.wait(interval)
