"""Normalized operational evidence stream.

MC-3 keeps the existing durable NI-3 event/dependency-suppression behavior, but
adds a stable cross-domain semantic envelope used by later correlation slices.
Collectors remain responsible only for collection; normalization happens at this
boundary.  Sensor transitions are bridged from durable MC-2 transition rows, so
ordinary Sensor refreshes never create events.
"""
from __future__ import annotations

import hashlib
import json
import time


DOMAINS = {
    "NETWORK", "SECURITY", "APPLICATION", "DATABASE", "STORAGE",
    "SYSTEM", "CONFIGURATION", "IDENTITY", "EXTERNAL",
}

_SEVERITY_FOR_SENSOR_STATUS = {
    "OK": "INFO",
    "WARNING": "WARNING",
    "CRITICAL": "CRITICAL",
    # UNKNOWN means missing/insufficient evidence, not a failure verdict.
    "UNKNOWN": "INFO",
}


def _safe_text(value, limit=1024):
    text = str(value or "").replace("\x00", "")
    return text[:limit]


def _json_dict(value):
    if isinstance(value, dict):
        return dict(value)
    if not value:
        return {}
    try:
        parsed = json.loads(value)
    except Exception:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _infer_domain(source_type, event_type, metadata):
    source_type = str(source_type or "").lower()
    event_type_u = str(event_type or "").upper()
    if event_type_u in {"CONFIG_CHANGE", "CONFIGURATION_CHANGE"}:
        return "CONFIGURATION"
    if "AUTH" in event_type_u or "LOGIN" in event_type_u or "SECURITY" in event_type_u:
        return "SECURITY"
    if source_type in {"snmp_trap", "snmp_poll", "sensor_transition", "netflow"}:
        return "NETWORK"
    if source_type == "syslog":
        if str((metadata or {}).get("protocol") or "").lower() == "syslog":
            return "SYSTEM"
    return "SYSTEM"


def _infer_entity(device, interface, ifindex, source, entity_type, entity_id):
    if entity_type:
        return _safe_text(entity_type, 64).lower(), _safe_text(entity_id, 255)
    if interface or ifindex:
        return "interface", _safe_text(interface or ifindex, 255)
    if device:
        return "device", _safe_text(device, 255)
    if source:
        return "source", _safe_text(source, 255)
    return "unknown", ""


class OperationalEventStore:
    def __init__(self, manager):
        self.manager = manager
        self.db = manager.db

    def _active_suppression(self, device, now=None):
        now = time.time() if now is None else float(now)
        self.db.expire_operational_suppressions(now)
        rows = self.db.active_operational_suppressions(device, now)
        return rows[0] if rows else None

    def record(self, *, source_type, source="", device="", event_type="EVENT",
               severity="INFO", interface="", ifindex="", trap_oid="",
               message="", metadata=None, dedup_seconds=None, now=None,
               allow_suppression=True, domain="", entity_type="", entity_id="",
               resource="", status="OBSERVED", evidence_ref=""):
        """Normalize and persist one operational evidence record.

        Legacy callers may continue to provide the NI-3 fields only.  MC-3
        semantic fields are inferred at the event boundary and are persisted on
        every row.  A non-empty evidence_ref is treated as a durable idempotency
        reference, which is especially important for Sensor-transition bridging.
        """
        now = time.time() if now is None else float(now)
        dedup_seconds = int(self.manager.settings.get("operational_event_dedup_seconds", 30)
                            if dedup_seconds is None else dedup_seconds)
        meta = dict(metadata or {})
        # Explicit allow-list/bounds. Raw packets, community strings and arbitrary
        # secret material are never accepted by this storage boundary.
        clean_meta = {}
        for key in (
            "protocol", "version", "generic_trap", "specific_trap",
            "uptime_ticks", "if_admin_status", "if_oper_status",
            "source_port", "poll_ok", "reason",
            "transition_id", "sensor_key", "sensor_type",
            "previous_status", "new_status", "previous_value", "new_value",
            "transition_reason",
        ):
            if key in meta and meta[key] is not None:
                clean_meta[key] = _safe_text(meta[key], 512)

        exact_dependency_identity = (isinstance(meta.get("sensor_key"), str) and len(meta["sensor_key"]) <= 500
                                     and "\x00" not in meta["sensor_key"] and device == _safe_text(device, 255))
        device = _safe_text(device, 255)
        interface = _safe_text(interface, 255)
        ifindex = _safe_text(ifindex, 64)
        event_type = _safe_text(event_type, 128) or "EVENT"
        source_type = _safe_text(source_type, 32).lower() or "unknown"
        trap_oid = _safe_text(trap_oid, 255)
        source = _safe_text(source, 255)
        severity = _safe_text(severity, 16).upper() or "INFO"
        message = _safe_text(message, 2048)
        status = _safe_text(status, 32).upper() or "OBSERVED"
        evidence_ref = _safe_text(evidence_ref, 255)
        resource = _safe_text(resource or interface, 255)

        domain = _safe_text(domain, 32).upper()
        if domain not in DOMAINS:
            domain = _infer_domain(source_type, event_type, clean_meta)
        entity_type, entity_id = _infer_entity(
            device, interface, ifindex, source, entity_type, entity_id)

        if evidence_ref:
            existing = self.db.operational_event_by_evidence_ref(evidence_ref)
            if existing:
                existing["deduplicated"] = True
                return existing

        dedup_basis = "\x1f".join([
            source_type, source, device, event_type, domain, entity_type,
            entity_id, resource, interface, ifindex, trap_oid, message,
            evidence_ref,
        ])
        dedup_key = hashlib.sha256(dedup_basis.encode("utf-8", "replace")).hexdigest()
        if dedup_seconds > 0:
            existing = self.db.find_recent_operational_event(dedup_key, now - dedup_seconds)
            if existing:
                row = self.db.touch_operational_event(existing["id"], now)
                row["deduplicated"] = True
                lifecycle = getattr(self.manager, "alert_lifecycle", None)
                if lifecycle is not None:
                    lifecycle.observe_event(row, now=now)
                return row
        suppression = self._active_suppression(device, now) if allow_suppression and device else None
        dependency_reason = None
        if source_type == "sensor_transition" and exact_dependency_identity:
            clean_meta["dependency_identity_exact"] = True
        if (allow_suppression and source_type == "sensor_transition" and status in {"WARNING", "CRITICAL"}
                and exact_dependency_identity and clean_meta.get("sensor_key")):
            dependency_reason = self.manager.sensor_dependencies.decision(clean_meta["sensor_key"], device)
            if dependency_reason:
                clean_meta["dependency_reason"] = dependency_reason
        row = self.db.insert_operational_event(
            now, source_type, source, device, event_type, severity, interface, ifindex,
            trap_oid, message, dedup_key, 1 if suppression or dependency_reason else 0,
            suppression["id"] if suppression else None,
            json.dumps(clean_meta, sort_keys=True, separators=(",", ":")),
            domain=domain, entity_type=entity_type, entity_id=entity_id,
            resource=resource, status=status, observed_at=now,
            evidence_ref=evidence_ref)
        row["deduplicated"] = False
        lifecycle = getattr(self.manager, "alert_lifecycle", None)
        if lifecycle is not None:
            lifecycle.observe_event(row, now=now)
            refreshed = self.db.conn.execute(
                "SELECT * FROM operational_events WHERE id=?", (int(row["id"]),)).fetchone()
            if refreshed:
                row = dict(refreshed)
                row["deduplicated"] = False
        return row

    @staticmethod
    def _sensor_event_semantics(transition):
        sensor_type = str(transition.get("sensor_type") or "")
        previous = str(transition.get("previous_status") or "UNKNOWN").upper()
        current = str(transition.get("new_status") or "UNKNOWN").upper()
        resource = str(transition.get("resource") or "")
        device = str(transition.get("device") or "")

        if sensor_type.startswith("interface."):
            domain = "NETWORK"
            entity_type = "interface"
            entity_id = resource
        elif sensor_type.startswith("endpoint."):
            domain = "NETWORK"
            entity_type = "device" if device else "network"
            entity_id = device or "global"
        elif sensor_type.startswith("application."):
            domain = "APPLICATION"
            entity_type = "application"
            entity_id = resource or device or "application"
        elif sensor_type.startswith("service."):
            domain = "SYSTEM"
            entity_type = "service"
            entity_id = resource or device or "service"
        else:
            domain = "NETWORK"
            entity_type = "device" if device else "network"
            entity_id = device or "global"

        if current == "UNKNOWN":
            event_type = f"{sensor_type}.evidence_unavailable" if sensor_type else "sensor.evidence_unavailable"
        elif sensor_type == "device.reachability":
            event_type = "device.reachable" if current == "OK" else "device.unreachable"
        elif sensor_type == "interface.status":
            event_type = "interface.up" if current == "OK" else "interface.down"
        elif previous in {"WARNING", "CRITICAL"} and current == "OK":
            event_type = f"{sensor_type}.recovered" if sensor_type else "sensor.recovered"
        else:
            suffix = current.lower()
            event_type = f"{sensor_type}.{suffix}" if sensor_type else f"sensor.{suffix}"

        return {
            "domain": domain,
            "event_type": event_type,
            "entity_type": entity_type,
            "entity_id": entity_id,
            "resource": resource,
            "severity": _SEVERITY_FOR_SENSOR_STATUS.get(current, "INFO"),
            "status": current,
            "previous_status": previous,
            "new_status": current,
        }

    def record_sensor_transition(self, transition):
        """Bridge one durable MC-2 transition into normalized MC-3 evidence."""
        if not transition or not transition.get("id"):
            return None
        semantics = self._sensor_event_semantics(transition)
        metadata = _json_dict(transition.get("metadata_json"))
        sensor_type = str(transition.get("sensor_type") or "")
        previous = semantics["previous_status"]
        current = semantics["new_status"]
        resource = str(transition.get("resource") or "")
        device = str(transition.get("device") or "")
        transition_id = int(transition["id"])
        evidence_ref = f"sensor-transition:{transition_id}"
        message = f"{sensor_type or 'sensor'} {previous}→{current}"
        if resource:
            message += f" on {resource}"
        detail=metadata.get("observation_message")
        # New events must not copy old free-form device-facts diagnostics.
        if ((transition.get("source")=="device_facts" and sensor_type in {"device.reachability","device.polling"})
                or (transition.get("source")=="monitor_results" and current=="UNKNOWN")):
            from .monitor_diagnostics import public_sensor_diagnostic
            safe=public_sensor_diagnostic(dict(transition,message=detail or ""))
            metadata=_json_dict(safe.get("metadata_json"))
            detail=safe["message"] if detail else ""
        if isinstance(detail,str) and detail:
            message+=f' ({transition.get("new_value") or "unknown"} {metadata.get("unit") or ""}): '+detail[:1200]
        metadata.update({
            "transition_id": transition_id,
            "sensor_key": transition.get("sensor_key") or "",
            "sensor_type": sensor_type,
            "previous_status": previous,
            "new_status": current,
            "previous_value": transition.get("previous_value") or "",
            "new_value": transition.get("new_value") or "",
            "transition_reason": metadata.get("reason") or "status_change",
        })
        event = self.record(
            source_type="sensor_transition",
            source=transition.get("source") or "SensorEngine",
            device=device,
            event_type=semantics["event_type"],
            severity=semantics["severity"],
            message=message,
            metadata=metadata,
            now=float(transition.get("observed_at") or time.time()),
            allow_suppression=True,
            domain=semantics["domain"],
            entity_type=semantics["entity_type"],
            entity_id=semantics["entity_id"],
            resource=semantics["resource"],
            status=semantics["status"],
            evidence_ref=evidence_ref,
        )
        if sensor_type == "interface.status" and event and not event.get("deduplicated"):
            self._confirmed_poll_link(transition, event)
        return event

    def _poll_link(self, device, idx, now, *, require_identity=True):
        """Resolve one current selected interface, never a stale port alias."""
        from .interface_channels import link_alert_selected
        if not link_alert_selected(self.manager, device, idx):
            return None
        current = self.manager.interface_channels.current(device, "interface.status", idx, now)
        if not current or current["state"] not in {"up", "down"}:
            return None
        item = current["item"]
        values = item["values"]
        confirmed = item.get("evaluation", {}).get("states", {}).get("oper")
        if values.get("admin") != "up" or not (
                values.get("oper") == "down" and confirmed in {"WARNING", "CRITICAL"}
                or values.get("oper") == "up" and confirmed == "OK"):
            return None
        if not require_identity:
            return item, None
        age_limit = max(60, min(3600, 3 * int(self.manager.settings.get("snmp_poll_interval") or 300)))
        identities = [r for r in self.manager.current_interface_identities(device)
                      if isinstance(r.get("ts"), (int, float)) and 0 <= now-r["ts"] <= age_limit]
        matching = [r for r in identities if str(r.get("ifindex")) == str(idx)]
        if len(matching) != 1:
            return None
        port = matching[0].get("ifname") or matching[0].get("ifdescr") or ""
        if not port or sum((r.get("ifname") or r.get("ifdescr") or "") == port for r in identities) != 1:
            return None
        return item, port

    def _confirmed_poll_link(self, transition, event):
        """Only exact fresh confirmed typed Poll evidence affects link scope."""
        device, idx = transition["device"], transition["resource"]
        now = time.time()
        resolved = self._poll_link(device, idx, now)
        if not resolved:
            return
        item, port = resolved
        if (item["observed_at"] != transition["observed_at"]
                or item["evaluation"]["states"]["oper"] != transition["new_status"]):
            return
        if item["values"]["oper"] == "down":
            self.suppress_downstream(device, port, event["id"], now=now, scoped=True,
                                     observed_at=item["observed_at"])
        else:
            self.clear_upstream(device, port, now=now)
        self._summarize_link_flap(item, transition, port)

    def refresh_poll_suppressions(self, device, transitioned=()):
        """Extend unchanged confirmed Down only from a fresh, distinct sample.

        The deadline is acquisition time + TTL, never refresh/read time. A
        repeated saved sample cannot extend it. Each actual extension has its
        own retained evidence; the original suppression/event link is kept.
        """
        now = time.time()
        ttl = max(0, min(3600, int(self.manager.settings.get("operational_suppression_ttl_seconds", 300))))
        if not ttl:
            return
        # Query only the device's already collected bundles, no extra network IO.
        resources = self.db.conn.execute(
            "SELECT resource FROM channel_sensors WHERE device=? AND sensor_type='interface.status'", (device,)).fetchall()
        for row in resources:
            idx = row["resource"]
            resolved = self._poll_link(device, idx, now, require_identity=False)
            if not resolved:
                continue
            item, port = resolved
            observed = float(item["observed_at"])
            # Consume a confirmed acquisition once even if no eligible scope
            # existed at the time. A later cache read cannot create authority.
            claim = self.db.conn.execute(
                "INSERT INTO interface_poll_hold_seen(bundle_id,observed_at) VALUES(?,?) "
                "ON CONFLICT(bundle_id) DO UPDATE SET observed_at=excluded.observed_at "
                "WHERE excluded.observed_at>interface_poll_hold_seen.observed_at", (item["id"], observed))
            if not claim.rowcount:
                continue
            self.db.conn.commit()
            if idx in transitioned or item["values"]["oper"] != "down":
                continue
            resolved = self._poll_link(device,idx,now)
            if not resolved:
                continue
            current_item,port = resolved
            # The second resolution must be the exact acquisition/policy
            # already consumed by the claim, never a newer replacement.
            if any(current_item[k] != item[k] for k in ("id", "revision", "context_key", "observed_at")):
                continue
            item = current_item
            expiry = observed + ttl
            if expiry <= now:
                continue
            # A policy/source change cannot revive evidence from the old epoch.
            ident = hashlib.sha256(json.dumps([item["id"], item["revision"], item["context_key"], observed],
                                                separators=(",", ":")).encode()).hexdigest()
            ref = "interface-poll-hold:" + ident
            if self.db.operational_event_by_evidence_ref(ref):
                continue
            targets = self._downstream_targets(device, port, now, scoped=True)
            if targets is None:
                continue
            active = [dict(r) for r in self.db.conn.execute(
                "SELECT * FROM operational_suppressions WHERE root_device=? AND root_port=? AND active=1 AND expires_ts>?",
                (device, port, now)).fetchall()]
            # Scope shrink never extends an obsolete downstream edge. Preserve
            # historical expiry and event links when retiring the active row.
            for old in active:
                if old["target_device"] not in targets:
                    self.db.conn.execute("UPDATE operational_suppressions SET active=0 WHERE id=?", (old["id"],))
            self.db.conn.commit()
            existing = {r["target_device"]: r for r in active}
            extend = [target for target in targets if target not in existing or existing[target]["expires_ts"] < expiry]
            if not extend:
                continue
            evidence = self.record(source_type="interface_poll_hold", source="interface_channels", device=device,
                                   event_type="interface.poll_confirmed_down", severity="INFO", interface=port,
                                   ifindex=idx, resource=idx, domain="NETWORK", entity_type="interface", entity_id=idx,
                                   message="Fresh confirmed Link Down extends bounded downstream suppression.",
                                   metadata={"reason": "fresh_selected_poll", "sensor_key": "interface.status|"+device+"|"+idx},
                                   now=observed, evidence_ref=ref, dedup_seconds=0, allow_suppression=False)
            for target in extend:
                old = existing.get(target)
                if old:
                    # New row references new proof; old suppressed events keep their original reference.
                    self.db.conn.execute("UPDATE operational_suppressions SET active=0 WHERE id=?", (old["id"],))
                self.db.add_operational_suppression(now, expiry, device, port, target,
                                                    evidence["id"], "upstream_link_down")

    def _summarize_link_flap(self, item, transition, port):
        # One non-notifying summary per configured bucket and exact bundle.
        # Original transitions and alert state remain untouched.
        window = int(self.manager.settings.get("interface_flap_window_seconds", 300))
        threshold = int(self.manager.settings.get("interface_flap_min_transitions", 4))
        if not 60 <= window <= 3600 or not 2 <= threshold <= 64:
            return
        at = float(transition["observed_at"])
        start = int(at // window) * window
        key = transition["sensor_key"]
        rows = self.db.conn.execute(
            "SELECT previous_status,new_status,previous_value,new_value,observed_at FROM sensor_transitions "
            "WHERE sensor_key=? AND observed_at>=? AND observed_at<=? ORDER BY observed_at DESC,id DESC LIMIT 65",
            (key, start, at)).fetchall()
        if len(rows) > 64:
            return
        flips = 0
        for r in rows:
            old, new = str(r["previous_value"]).lower(), str(r["new_value"]).lower()
            before, after = r["previous_status"], r["new_status"]
            if ((old, new) == ("up", "down") and before == "OK" and after in {"WARNING", "CRITICAL"}
                    or (old, new) == ("down", "up") and before in {"WARNING", "CRITICAL"} and after == "OK"):
                flips += 1
            else:
                break
        if flips < threshold:
            return
        # Earlier transitions do not carry a policy/source revision, so this
        # is a bounded reported-transition summary, not physical flap proof.
        ident = hashlib.sha256((item["id"] + "|" + str(window) + "|" + str(threshold) + "|" + str(start)).encode()).hexdigest()
        self.record(source_type="sensor_flap", source="interface_channels", device=item["device"],
                    event_type="interface.flap", severity="INFO", interface=port, ifindex=item["resource"],
                    resource=item["resource"], domain="NETWORK", entity_type="interface", entity_id=item["resource"],
                    message=f"At least {threshold} confirmed Link Up/Down transitions in one {window}-second observation window.",
                    metadata={"reason": "confirmed_transition_summary", "sensor_key": key},
                    evidence_ref="interface-flap:" + ident, now=at, dedup_seconds=0, allow_suppression=False)

    def get(self, event_id):
        return self.db.operational_event(int(event_id))

    def list(self, limit=200, device=None, include_suppressed=True, domain=None,
             source_type=None, entity_type=None, status=None):
        self.db.expire_operational_suppressions(time.time())
        return self.db.operational_events(
            limit=limit, device=device, include_suppressed=include_suppressed,
            domain=domain, source_type=source_type, entity_type=entity_type,
            status=status)

    def related_sensor(self, event):
        """Return the current Sensor most closely related to an event, if any."""
        if not event:
            return None
        metadata = _json_dict(event.get("metadata"))
        sensor_type = str(metadata.get("sensor_type") or "")
        device = str(event.get("device") or "")
        resource = str(event.get("resource") or event.get("interface") or "")
        if not sensor_type and str(event.get("entity_type") or "") == "interface":
            sensor_type = "interface.status"
        if not sensor_type and str(event.get("event_type") or "").startswith("device."):
            sensor_type = "device.reachability"
        if not sensor_type:
            return None
        try:
            rows = self.manager.sensors.list(device=device or None, sensor_type=sensor_type, limit=500)
        except Exception:
            return None
        from .monitor_diagnostics import public_sensor_diagnostic
        for row in rows:
            if str(row.get("resource") or "") == resource:
                return public_sensor_diagnostic(row)
        if not resource and rows:
            return public_sensor_diagnostic(rows[0])
        return None

    def _downstream_targets(self, root_device, root_port, now, *, scoped=False):
        self._skip_reason = ""
        if not root_port:
            return None
        try:
            from .topology import downstream_impact
            max_age = max(60, min(3600, 3 * int(self.manager.settings.get("snmp_poll_interval") or 300)))
            all_rows = self.manager.topology()
            rows = [row for row in all_rows
                    if isinstance(row.get("ts"), (int, float)) and 0 <= now - row["ts"] <= max_age]
            def touches(r):
                return root_device in (r.get("device"), r.get("neighbor_device"))
            if not any(touches(r) for r in rows) and any(touches(r) for r in all_rows):
                # Old neighbour data is not trusted for suppression; say so instead of failing silently.
                self._skip_reason = (f"neighbour data for {root_device} is older than "
                                     f"{max_age // 60} min; poll or rediscover topology")
            if scoped:
                from .site_roster import owner
                root_scope = owner(self.db.conn, root_device)
                # Exclude the entire foreign-authority path, not only its leaf.
                devices = {d["name"] for d in self.manager.inv.all(only_enabled=True)}
                from .site_snmp_controller import table_present
                assignments = {r['device']:r['site'] for r in self.db.conn.execute('SELECT device,site FROM site_device_assignments').fetchall()} if table_present(self.db.conn,'site_device_assignments') else {}
                eligible = {name for name in devices if assignments.get(name) == root_scope}
                rows = [r for r in rows if r.get("device") in eligible and r.get("neighbor_device") in eligible]
            impact = downstream_impact(rows, root_device, root_port=root_port,
                max_depth=int(self.manager.settings.get("operational_impact_max_depth", 16)))
            if impact.get("truncated"):
                self._skip_reason = "downstream path exceeds the configured depth limit"
                return None
            return sorted({item["device"] for item in impact.get("devices", [])
                           if item.get("device") and item["device"] != root_device})
        except Exception as exc:
            self._skip_reason = f"topology lookup failed ({type(exc).__name__})"
            return None

    def suppress_downstream(self, root_device, root_port, parent_event_id, ttl=None, now=None, *, scoped=False, observed_at=None):
        now = time.time() if now is None else float(now)
        ttl = int(self.manager.settings.get("operational_suppression_ttl_seconds", 300)
                  if ttl is None else ttl)
        if scoped:
            ttl = min(3600, ttl)
        if ttl <= 0 or not root_port:
            return []
        # Typed Poll admission has an acquisition clock. Do not renew stale
        # evidence simply because it was projected or a Trap was handled later.
        expiry = now + ttl
        if observed_at is not None:
            observed = float(observed_at)
            if not 0 <= observed <= now or observed + ttl <= now:
                return []
            expiry = observed + ttl
        targets = self._downstream_targets(root_device, root_port, now, scoped=scoped)
        reason = getattr(self, "_skip_reason", "")
        if reason and not targets:
            try:
                self.db.audit("system", "suppression_skipped", f"{root_device}:{root_port}", reason[:300])
            except Exception:
                pass
        if targets is None:
            return []
        out = []
        for target in targets:
            # A Trap-triggered Poll and the subsequent Trap handler share the
            # same existing active root/port/target authority, not two rows.
            existing = next((r for r in self.db.active_operational_suppressions(target, now)
                             if r["root_device"] == root_device and r["root_port"] == root_port), None)
            if existing:
                out.append(existing)
                continue
            row = self.db.add_operational_suppression(
                now, expiry, root_device, root_port or "", target,
                int(parent_event_id), "upstream_link_down")
            out.append(row)
        return out

    def suppression_skips(self, since):
        """Recent upstream events that could not suppress downstream alerts, newest first."""
        rows = self.db.conn.execute(
            "SELECT ts, target, detail FROM audit WHERE action='suppression_skipped' AND ts>=? "
            "ORDER BY ts DESC LIMIT 20", (float(since),)).fetchall()
        return [dict(r) for r in rows]

    def clear_upstream(self, root_device, root_port, now=None):
        return self.db.clear_operational_suppressions(
            root_device, root_port or "", time.time() if now is None else float(now))

    def suppressions(self, active_only=True):
        now = time.time()
        self.db.expire_operational_suppressions(now)
        return self.db.operational_suppressions(active_only=active_only, now=now)
