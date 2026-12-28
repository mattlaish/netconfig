"""MC-9 read-only operations correlation console aggregation.

This service is deliberately presentation-oriented.  It consumes persisted
NetConfig evidence plus seven-day detailed PostgreSQL NetFlow history (memory fallback) and never
initiates device I/O, external connector actions, or configuration changes.
"""

from collections import defaultdict
import time

from .netflow import REVERSE_DNS, analyze_traffic, flow_matches_query, summarize_flows
from .topology_snapshot import atomic_read


_ACTIVE_INCIDENT_STATES = {"OPEN", "INVESTIGATING"}
_CRITICAL_SEVERITIES = {"CRITICAL", "MAJOR", "ERROR", "HIGH"}


class OperationsCorrelationConsole:
    """Bounded DB/ring-read-only aggregation for the MC-9 console."""

    def __init__(self, manager):
        self.manager = manager
        self.db = manager.db
        self.conn = manager.db.conn

    def incident(self, incident_ref, *, timeline_limit=500):
        investigation = self.manager.incidents.investigation_view(
            incident_ref, max(1, min(int(timeline_limit), 2000)))
        hypotheses = self.manager.correlation.list(
            incident_ref, active_only=True, limit=100)
        current = hypotheses[0] if hypotheses else None
        investigation["hypotheses"] = hypotheses
        investigation["current_hypothesis"] = current
        investigation["root_cause"] = None
        investigation["root_cause_state"] = "NOT_CONFIRMED" if current else "NOT_EVALUATED"
        investigation["correlation_runs"] = self.manager.correlation_hardening.runs(
            incident_ref, limit=20)
        return investigation

    def dashboard(self, *, incident_limit=50, alert_limit=100, dependency_limit=500,
                  connector_limit=500):
        incident_limit = max(1, min(int(incident_limit), 200))
        incidents = [i for i in self.manager.incidents.list(limit=incident_limit * 4)
                     if i.get("status") in _ACTIVE_INCIDENT_STATES][:incident_limit]

        incident_rows = []
        impacted_services = {}
        correlated_changes = {}
        for incident in incidents:
            hypotheses = self.manager.correlation.list(
                incident["incident_key"], active_only=True, limit=100)
            current = hypotheses[0] if hypotheses else None
            incident_rows.append({
                "incident": incident,
                "current_hypothesis": current,
                "hypothesis_count": len(hypotheses),
            })
            for hypothesis in hypotheses:
                for entity in hypothesis.get("affected_entities") or []:
                    key = str(entity.get("entity_key") if isinstance(entity, dict) else entity or "").strip()
                    if not key:
                        continue
                    svc = self.manager.dependencies.get_entity(key)
                    if svc:
                        impacted_services[key] = svc
                for evidence in hypothesis.get("supporting_evidence") or []:
                    if not isinstance(evidence, dict):
                        continue
                    st = str(evidence.get("source_type") or evidence.get("type") or "").lower()
                    if st != "change_event":
                        continue
                    ref = str(evidence.get("source_ref") or evidence.get("source_id") or evidence.get("ref") or "")
                    if ref:
                        correlated_changes[ref] = {
                            "source_ref": ref,
                            "incident": incident["incident_key"],
                            "hypothesis_type": hypothesis.get("hypothesis_type") or "",
                            "summary": evidence.get("summary") or "",
                        }

        alerts = self.manager.alert_lifecycle.list(limit=max(1, min(int(alert_limit), 500)))
        from .monitor_diagnostics import public_alerts
        critical_alerts = [a for a in public_alerts(self.manager,alerts)
                           if a.get("state") in {"OPEN", "ACKNOWLEDGED"}
                           and str(a.get("severity") or "").upper() in _CRITICAL_SEVERITIES]

        dependencies = self.manager.dependencies.dependencies(
            include_inactive=True, limit=max(1, min(int(dependency_limit), 2000)))
        unhealthy_dependencies = []
        for edge in dependencies:
            reason = ""
            if not edge.get("active"):
                reason = "INACTIVE"
            elif edge.get("evidence_state") == "UNKNOWN":
                reason = "UNKNOWN"
            elif edge.get("freshness") == "STALE":
                reason = "STALE"
            if reason:
                unhealthy_dependencies.append({**edge, "console_state": reason})

        connectors = self.manager.external_evidence.sources(
            limit=max(1, min(int(connector_limit), 1000)))
        degraded_connectors = [c for c in connectors
                               if c.get("status") not in {"CONNECTED", "CONFIGURED"}
                               or c.get("auth_state") == "FAILED"]

        correlation_health = self.manager.correlation_hardening.health(window_seconds=900)
        return {
            "generated_ts": time.time(),
            "correlation_health": correlation_health,
            "active_incidents": incident_rows,
            "active_incident_count": len(incident_rows),
            "impacted_services": sorted(impacted_services.values(), key=lambda x: (x.get("entity_type", ""), x.get("name", ""), x.get("entity_key", ""))),
            "correlated_changes": sorted(correlated_changes.values(), key=lambda x: (x["incident"], x["source_ref"])),
            "critical_alerts": critical_alerts,
            "unhealthy_dependencies": unhealthy_dependencies,
            "connectors": connectors,
            "degraded_connectors": degraded_connectors,
            "truth": {
                "correlation_is_causation": False,
                "device_polling_performed": False,
                "external_actions_performed": False,
            },
        }

    @staticmethod
    def _endpoint_index(rows):
        index = {}
        for row in rows or []:
            ips = list(row.get("ipv4") or []) + list(row.get("ipv6") or [])
            for ip in ips:
                index[str(ip)] = {
                    "mac": row.get("mac") or "",
                    "status": row.get("status") or "",
                    "confidence": row.get("confidence") or "",
                    "attachment": row.get("attachment"),
                    "observed_location": row.get("observed_location"),
                }
        return index

    def traffic(self, collector, *, window_seconds=3600, bucket_seconds=300, limit=12, now=None,
                query="", exporter=None, view_limit=50, resolve_names=None):
        window_seconds = max(60, min(int(window_seconds), 86400))
        bucket_seconds = max(10, min(int(bucket_seconds), 3600))
        limit = max(1, min(int(limit), 20))
        now = time.time() if now is None else float(now)
        cutoff = now - window_seconds

        flows = []
        ring_full = []
        exporter_counts = collector.exporters() if collector is not None else {}
        history = getattr(collector, "history", None)
        saved = history.read_window(cutoff, now, exporter=exporter) if history is not None else None
        storage = saved or {"source": "memory", "truncated": False,
                            "status": history.status() if history is not None else {"enabled": False}}
        if saved is not None:
            flows = saved["flows"]
        elif collector is not None:
            max_flows = max(1, int(getattr(collector, "max_flows", 500)))
            for exp in sorted(exporter_counts):
                if exporter and exp != exporter:
                    continue
                ring = collector.flows_for(exp, limit=max_flows)
                # A full ring whose oldest record is newer than the window start
                # means the window is only partially covered.
                if len(ring) >= max_flows and ring and float(ring[-1].get("ts") or 0) > cutoff:
                    ring_full.append(exp)
                for flow in ring:
                    ts = float(flow.get("ts") or 0)
                    if cutoff <= ts <= now:
                        flows.append(dict(flow))
        flows.sort(key=lambda f: (float(f.get("ts") or 0), str(f.get("exporter") or ""), str(f.get("src") or ""), str(f.get("dst") or "")))

        summary = summarize_flows(flows, limit=limit)
        endpoints = self._endpoint_index(self.manager.endpoint_inventory())
        for key in ("top_sources", "top_destinations"):
            for row in summary.get(key) or []:
                row["endpoint"] = endpoints.get(str(row.get("label") or ""))

        exporter_buckets = defaultdict(lambda: {"bytes": 0, "packets": 0, "flows": 0})
        trend = defaultdict(lambda: {"bytes": 0, "packets": 0, "flows": 0})
        for flow in flows:
            b = max(0, int(flow.get("bytes") or 0))
            p = max(0, int(flow.get("packets") or 0))
            exp = str(flow.get("exporter") or "unknown")
            exporter_buckets[exp]["bytes"] += b
            exporter_buckets[exp]["packets"] += p
            exporter_buckets[exp]["flows"] += 1
            bucket = int(float(flow.get("ts") or 0) // bucket_seconds) * bucket_seconds
            trend[bucket]["bytes"] += b
            trend[bucket]["packets"] += p
            trend[bucket]["flows"] += 1

        exporters = [{"exporter": key, **value, "packet_datagrams": int(exporter_counts.get(key, 0))}
                     for key, value in exporter_buckets.items()]
        exporters.sort(key=lambda x: (x["bytes"], x["packets"], x["flows"], x["exporter"]), reverse=True)
        trend_rows = [{"bucket_ts": ts, **trend[ts]} for ts in sorted(trend)]

        host_to_device, arp = traffic_host_context(self.manager)
        analysis = analyze_traffic(
            flows, window_seconds=window_seconds, now=now, bucket_seconds=bucket_seconds,
            local_ips=set(host_to_device) | set(arp), query=query, limit=view_limit)
        if resolve_names is None:
            resolve_names = bool(self.manager.settings.get("netflow_resolve_names"))
        analysis["identities"] = traffic_identities(
            analysis, host_to_device, arp, endpoints, resolve_names=resolve_names, now=now)
        analysis["resolve_names"] = resolve_names
        analysis["ring_full_exporters"] = ring_full
        identities = exporter_identities(self.manager)
        configured_hosts = {str(d.get("host") or ""): d["name"] for d in self.manager.inv.all() if d.get("host")}
        domains = {}
        if collector is not None and hasattr(collector, "receiver_health"):
            domains = {e: h.get("domains", []) for e, h in collector.receiver_health()["exporters"].items()}
        for row in exporters:
            exp = row["exporter"]
            if exp in (self.manager.settings.get("netflow_exporter_aliases") or {}):
                row["device"], row["device_basis"] = identities[exp]
            elif exp in configured_hosts:
                row["device"], row["device_basis"] = configured_hosts[exp], "device address"
            else:
                row["device"], row["device_basis"] = identities.get(exp, ("", ""))
            row["domains"] = domains.get(exp, [])
        choices = set(exporter_counts) | set(exporter_buckets)
        if exporter:
            choices.add(str(exporter))
        if history is not None and hasattr(history, "exporter_choices"):
            choices.update(history.exporter_choices(cutoff, now))
            storage["status"] = history.status()
        exporter_choices = [{"exporter": exp, "device": host_to_device.get(exp, "")} for exp in sorted(choices)]

        return {
            "window_seconds": window_seconds,
            "bucket_seconds": bucket_seconds,
            "cutoff_ts": cutoff,
            "generated_ts": now,
            "ring_bounded": True,
            "storage": {k: v for k, v in storage.items() if k != "flows"},
            "analysis": analysis,
            "summary": summary,
            "exporters": exporters[:limit],
            "exporter_choices": exporter_choices,
            "trend": trend_rows,
            # Raw records are an explicit filtered drill-down, never a default
            # payload on the traffic summary page.
            "raw_flows": ([f for f in reversed(flows) if flow_matches_query(f, query)][:200]
                          if str(query or "").strip() else []),
            "collector_status": collector.status() if collector is not None else {"running": False, "exporters": 0},
        }


@atomic_read
def traffic_host_context(manager):
    """({host_ip: inventory device name}, {ip: newest ARP row}) for labelling
    traffic hosts. Two queries total; no per-row lookups, no device I/O."""
    inventory = manager.inv.all()
    host_to_device = {str(d.get("host") or ""): d["name"] for d in inventory if d.get("host")}
    for address, (name, _basis) in exporter_identities(manager, inventory).items():
        host_to_device.setdefault(address, name)
    return host_to_device, manager.current_arp_index()


def exporter_identities(manager, inventory=None):
    """FLW-03 {address: (device, basis)} for flow exporters that are not the
    device's configured host: an administrator alias wins, then an interface
    address the device itself reported (L3 interface observations)."""
    inventory = manager.inv.all() if inventory is None else inventory
    names = {d["name"] for d in inventory}
    out = {}
    try:
        for row in manager.db.conn.execute(
                "SELECT device, ip_address, MAX(observed_ts) AS ts FROM l3_interface_observations "
                "GROUP BY device, ip_address").fetchall():
            if row["device"] in names and row["ip_address"]:
                address = str(row["ip_address"]).split("/")[0]
                if address in out and out[address][0] != row["device"]:
                    out[address] = ("", "ambiguous")       # two devices report it: no guess
                else:
                    out[address] = (row["device"], "interface address")
    except Exception:
        pass
    out = {k: v for k, v in out.items() if v[0]}
    for address, name in (manager.settings.get("netflow_exporter_aliases") or {}).items():
        if isinstance(address, str) and isinstance(name, str):
            out[address] = (name, "alias" if name in names else "alias (not in inventory)")
    return out


def traffic_identities(analysis, host_to_device, arp, endpoints=None, *, resolve_names=False, now=None):
    """Who is behind each IP in an analysis: managed device name, MAC and the
    device whose ARP table learned it, switch attachment, optional DNS name."""
    endpoints = endpoints or {}
    ips = {r["ip"] for key in ("sources", "destinations") for r in analysis.get(key) or ()}
    ips |= {r[k] for r in analysis.get("conversations") or () for k in ("local", "remote")}
    out = {}
    for ip in ips:
        ident = {"device": host_to_device.get(ip, ""), "mac": "", "learned_on": "",
                 "attachment": "", "name": ""}
        row = arp.get(ip)
        if row:
            ident["mac"] = row.get("mac") or ""
            ident["learned_on"] = row.get("device") or ""
        ep = endpoints.get(ip)
        if ep:
            ident["mac"] = ep.get("mac") or ident["mac"]
            att = ep.get("attachment") or {}
            seen = ep.get("observed_location") or {}
            if att.get("device"):
                ident["attachment"] = f'{att.get("device")} {att.get("ifdescr") or ""}'.strip()
            elif seen.get("device"):
                # Possible location only (one MAC-table port); worded as such.
                ident["seen_on"] = f'{seen.get("device")} {seen.get("ifdescr") or ""}'.strip()
        if resolve_names:
            ident["name"] = REVERSE_DNS.name(ip, now=now)
        out[ip] = ident
    return out
