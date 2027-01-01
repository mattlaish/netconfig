"""MC-9 Operations Correlation Console presentation mixin."""

import html
import json
from . import workspaces
import time
import urllib.parse

from .web_ui import _fmt_ts
from .web_noc_layout import widget, dashboard_content, dashboard_shell
from .web_dependencies import (dependency_evidence_cells, DEPENDENCY_EVIDENCE_HEADERS,
                               DEPENDENCY_EVIDENCE_NOTE)


def _q(value):
    return urllib.parse.quote(str(value or ""), safe="")


def _badge(value):
    value = str(value or "UNKNOWN").upper()
    css = "b-ok" if value in {"CONNECTED", "CONFIGURED", "OK", "FRESH"} else ("b-bad" if value in {"CRITICAL", "FAILED", "STALE", "UNKNOWN", "DEGRADED"} else "b-chg")
    return f'<span class="badge {css}">{html.escape(value)}</span>'


def _dashboard_traffic_panel(data):
    """Present the existing dashboard result only; never query or rank again."""
    from .web_traffic import fmt_bytes

    def timestamp(value):
        if type(value) not in (int, float) or not value > 0:
            return "Unknown"
        try:
            return time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime(value))
        except (ValueError, OverflowError, OSError):
            return "Unknown"

    def count(value):
        return f"{value:,}" if type(value) is int and value >= 0 else "Unknown"

    head = '<div class="panel"><h2>Top traffic · available records</h2>'
    tail = '<p><a href="/traffic">Open Traffic Analytics</a></p></div>'
    if not isinstance(data, dict) or not isinstance(data.get("analysis"), dict):
        return head + '<p class="muted">Unknown — traffic evidence unavailable. Not proof of zero traffic.</p>' + tail

    analysis = data["analysis"]
    storage = data.get("storage") or {}
    status = storage.get("status") or {}
    collector = data.get("collector_status") or {}
    summary = data.get("summary") or {}
    source = {"postgres": "PostgreSQL history (may include pending records)",
              "memory": "Available memory ring"}.get(storage.get("source"), "Unknown")
    window = count(data.get("window_seconds"))
    notes = [f'<p class="muted">Requested range: 3,600 s · Analyzed range: {window} s. '
             f'Window start: {timestamp(data.get("cutoff_ts"))} · Analysis generated: {timestamp(data.get("generated_ts"))}.</p>',
             f'<p class="muted">Data source: {source}. Latest returned record time (all returned records): '
             f'{timestamp(summary.get("last_ts"))}. Analysis time is not record freshness; '
             'individual host freshness is not established.</p>',
             '<p class="muted">Up to five local-role hosts in the existing order, ranked by available-record byte totals '
             '(sent + received; decimal B/kB/MB/GB/TB, not throughput). '
             'Host roles use locality and service-port inference; service labels use protocol/port heuristics, not DPI or NBAR. '
             'Device/name labels are existing associations, not verified identities. Complete coverage is not established.</p>']
    if data.get("window_seconds") != 3600:
        notes.append('<p class="err">Analyzed range differs from the requested range or is Unknown.</p>')
    if storage.get("truncated"):
        notes.append('<p class="err">Results are incomplete: saved-record query was truncated.</p>')
    if analysis.get("ring_full_exporters"):
        notes.append('<p class="err">Results are incomplete: memory ring does not cover the requested window.</p>')
    if any(status.get(key) for key in ("read_error", "write_error", "maintenance_error", "exporter_error")):
        notes.append('<p class="err">History reports a read, write, maintenance or exporter-listing problem; coverage may be incomplete.</p>')
    if status.get("dropped") or status.get("expired"):
        notes.append('<p class="err">History reports records lost before saving.</p>')
    if collector.get("running") is not True:
        notes.append('<p class="err">Collector running state: ' + ("Not running" if collector.get("running") is False else "Unknown") + '. Saved records may still be available.</p>')

    rows = analysis.get("sources") or []
    identities = analysis.get("identities") or {}
    body = []
    for r in rows[:5]:
        ip = str(r["ip"])
        identity = identities.get(ip) or {}
        device = identity.get("device") or identity.get("name") or "Unknown"
        value = r.get("bytes")
        volume = fmt_bytes(value) if type(value) is int and 0 <= value and value.bit_length() <= 1023 else "Unknown"
        services = ", ".join((r.get("services") or [])[:2]) or "Unknown"
        body.append(f'<tr><td><a href="/traffic?view=destinations&q={_q(ip)}">{html.escape(ip)}</a></td>'
                    f'<td>{html.escape(str(device))}</td><td>{html.escape(volume)}</td>'
                    f'<td>{html.escape(services)}</td></tr>')
    result = ('<table><tr><th>Local-role host</th><th>Reported device/name</th><th>Traffic volume</th>'
              '<th>Top inferred services</th></tr>' + "".join(body) + '</table>' if body else
              '<p class="muted">Unknown traffic volume — no matching flow records available. Not proof of zero traffic.</p>')
    return head + "".join(notes) + result + tail


class WebMC9Mixin:
    def _correlation_workspace_tabs(self, current):
        items = []
        if workspaces.visible(self.manager, "alerts"):
            items += [("overview", "/alerts", "Overview"),
                      ("alerts", "/alerts?view=active", "Active Alerts")]
        items.append(("events", "/events", "Events"))
        if workspaces.visible(self.manager, "incidents"):
            items.append(("incidents", "/incidents", "Incidents"))
        items.append(("traffic", "/traffic", "Traffic Analytics"))
        if workspaces.visible(self.manager, "alerts"):
            items.append(("maintenance", "/alerts?view=maintenance", "Maintenance"))
        return '<div class="tabs">' + ''.join(
            f'<a class="tab {"active" if current == key else ""}" href="{href}">{label}</a>'
            for key, href, label in items) + '</div>'

    def _network_glance(self, data):
        """Network-first summary: device reachability, config changes, compliance,
        approvals, alerts and traffic. Reads saved records only."""
        m = self.manager
        show_changes = workspaces.enabled(m.settings, "changes")
        show_alerts = workspaces.visible(m, "alerts")
        show_incidents = workspaces.visible(m, "incidents")
        now = time.time()
        devices = m.inv.all()
        facts = m.inv.all_facts()
        polled = [d for d in devices if d.get("snmp_version")]
        # Only recent polls count; an old "reachable" result is not current status.
        from .monitor import snmp_availability, status_max_age
        max_age = status_max_age(m.settings.get("snmp_poll_interval"))
        states = {d["name"]: snmp_availability(facts.get(d["name"]), m.settings, now, manager=m, device=d["name"])
                  for d in polled}
        down = [d for d in polled if states[d["name"]] == "unreachable"]
        up = sum(state == "up" for state in states.values())
        # Present the existing authority's classifications; do not re-evaluate facts.
        unobserved = len(polled) - up - len(down)
        not_polled = sum(state == "not polled" for state in states.values())
        outdated = sum(state == "out of date" for state in states.values())
        unknown = unobserved - not_polled - outdated
        runs = m.inv.recent_runs(500)
        day = [r for r in runs if float(r.get("ts") or 0) >= now - 86400]
        changes = [r for r in day if r.get("changed")]
        failed = [r for r in day if not r.get("ok")]
        pending = []
        pending_total = workspaces.pending_approvals(m)
        if show_changes:
            try:
                pending = self.wf.pending()
            except Exception:
                pending = []
        comp = m.db.conn.execute("SELECT * FROM compliance_runs ORDER BY ts DESC LIMIT 1").fetchone()
        comp = dict(comp) if comp else None
        from .compliance import saved_report_summary
        try:
            comp_summary = saved_report_summary(json.loads(comp["report"])) if comp else None
        except (ValueError, TypeError):
            comp_summary = None
        ct = comp_summary["totals"] if comp_summary else None
        if ct and ct["failed"]:
            comp_state, comp_value = "bad", f'{ct["failed"]} failed'
        elif ct and ct["passing_devices"] and not ct["incomplete_devices"]:
            comp_state, comp_value = "ok", "Passed saved checks"
        elif ct and (ct["passing_devices"] or ct["unknown"] or any(row["inconsistent"] for row in comp_summary["rows"])):
            comp_state, comp_value = "dim", "Not fully evaluated"
        else:
            comp_state, comp_value = "dim", "Not evaluated" if comp else "—"
        from .web_ux import drift_flags
        drifted = []
        unavailable = []
        for d in devices[:500]:
            try:
                state = drift_flags(m.store, d["name"]).get("comparison_state")
                if state == "DRIFTED":
                    drifted.append(d["name"])
                elif state == "UNAVAILABLE":
                    unavailable.append(d["name"])
            except Exception:
                unavailable.append(d["name"])
        critical = (data.get("critical_alerts") or []) if show_alerts else []

        def _span(seconds):
            return f"{seconds // 3600} h" if seconds >= 3600 else f"{seconds // 60} min"

        def card(state, title, value, detail):
            return (f'<div class="sensor-card {state}"><div class="sensor-head"><span class="sensor-dot"></span>{html.escape(title)}</div>'
                    f'<div class="sensor-value">{value}</div><div class="sensor-detail">{detail}</div></div>')
        if polled:
            reach_state = "bad" if down else ("dim" if unobserved else "ok")
            reach_value = "Unknown" if unobserved == len(polled) else f'{up} / {len(polled)}'
            reach_detail = (f'{up} reachable · {len(down)} unreachable · {not_polled} not polled · '
                            f'{outdated} out of date · {unknown} unknown. '
                            f'{len(polled)} SNMP-configured / {len(devices)} inventory devices. '
                            f'Central saved-poll age limit: {_span(max_age)}. '
                            'Uses existing SNMP status rules; not proof of current overall health.')
            reach_card = card(reach_state, "Devices reachable (saved SNMP status)", reach_value, reach_detail)
        else:
            reach_card = card("dim", "Inventory devices", len(devices),
                              '<a href="/">no SNMP polling configured</a> · Reachability: Unknown.')
        cards = ('<div class="sensor-grid dash-kpis">'
                 + reach_card
                 + card("warn" if changes else "ok", "Config changes (24 h)", len(changes),
                        f'<a href="/runs">{len(failed)} failed collection(s)</a>')
                 + card(comp_state, "Compliance", comp_value,
                        (f'<a href="/compliance">{ct["passing_devices"]}/{ct["device_count"]} devices with passing saved checks · {_fmt_ts(comp.get("ts"))}</a>' if ct
                         else '<a href="/compliance">saved report unavailable</a>' if comp
                         else '<a href="/compliance">not run yet</a>')))
        approval = ""
        if show_changes or pending_total:
            detail = ('<a href="/requests">change requests</a>' if show_changes else
                      'Changes is off. Requests are retained.')
            approval = '<div class="sensor-grid dash-kpis">' + card("warn" if pending_total else "ok", "Waiting for approval", pending_total, detail) + '</div>'
        if show_alerts or show_incidents:
            alert_detail = ((f'<a href="/alerts?view=active">open alerts</a>' if show_alerts else "")
                            + (" · " if show_alerts and show_incidents else "")
                            + (f'<a href="/incidents">{int(data.get("active_incident_count") or 0)} active incident(s)</a>'
                               if show_incidents else ""))
            cards += card("bad" if critical else ("warn" if show_incidents and data.get("active_incident_count") else "ok"),
                          "Critical alerts" if show_alerts else "Incidents", len(critical) if show_alerts else int(data.get("active_incident_count") or 0),
                          alert_detail)
        cards += '</div>'
        items = []
        from .monitor_diagnostics import snmp_public_error
        for d in down[:10]:
            items.append(f'<li><span class="badge b-bad">unreachable</span> <a href="/snmp?device={_q(d["name"])}">{html.escape(d["name"])}</a> '
                         f'<span class="muted">{html.escape(snmp_public_error(facts.get(d["name"])) or "did not answer the last SNMP poll")}</span></li>')
        for r in (pending[:10] if show_changes else []):
            items.append(f'<li><span class="badge b-chg">approval</span> <a href="/request?id={_q(r.get("id"))}">{html.escape(r.get("title") or "Change request")}</a> '
                         f'<span class="muted">requested by {html.escape(r.get("requested_by") or "")} · {_fmt_ts(r.get("requested_ts"))}</span></li>')
        for a in (critical[:10] if show_alerts else []):
            items.append(f'<li><span class="badge b-bad">critical</span> <a href="/alerts?view=active">{html.escape(a.get("message") or a.get("event_type") or "alert")}</a> '
                         f'<span class="muted">{html.escape(a.get("device") or "")}</span></li>')
        if unavailable:
            items.append(f'<li><span class="badge b-dim">Unable to compare</span> {len(unavailable)} saved baseline comparison(s) unavailable in the existing dashboard scan.</li>')
        for name in drifted[:10]:
            items.append(f'<li><span class="badge b-chg">drift</span> <a href="/device?name={_q(name)}#tab-config">{html.escape(name)}</a> '
                         '<span class="muted">configuration differs from its baseline</span></li>')
        for r in failed[:10]:
            items.append(f'<li><span class="badge b-bad">failed</span> <a href="/device?name={_q(r.get("device"))}">{html.escape(r.get("device") or "")}</a> '
                         f'<span class="muted">{html.escape((r.get("message") or "")[:160])} · {_fmt_ts(r.get("ts"))}</span></li>')
        attention = ('<div class="panel"><h2>Needs attention</h2>'
                     + (f'<ul class="attention">{"".join(items)}</ul>' if items else
                        '<p class="muted">No listed attention items; SNMP reachability is not fully established.</p>'
                        if unobserved or not polled or len(polled) < len(devices) else
                        '<p><span class="badge b-ok">all clear</span> Nothing needs attention right now.</p>')
                     + '</div>')
        change_rows = "".join(
            f'<tr><td class=muted>{_fmt_ts(r.get("ts"))}</td><td><a href="/device?name={_q(r.get("device"))}#tab-config">{html.escape(r.get("device") or "")}</a></td>'
            f'<td class=muted>{html.escape((r.get("message") or "")[:160])}</td></tr>' for r in changes[:8])
        recent = ('<div class="panel"><h2>Recent configuration changes</h2>'
                  + (f'<table><tr><th>Time</th><th>Device</th><th>Detail</th></tr>{change_rows}</table>' if change_rows
                     else '<p class="muted">No configuration changes were collected in the last 24 hours.</p>')
                  + '<p><a href="/runs">Open the run log</a></p></div>')
        traffic = ""
        if m.settings.get("netflow_enabled"):
            try:
                t = None
                if getattr(self, "netflow", None) is not None:
                    t = m.operations_console.traffic(self.netflow, window_seconds=3600, bucket_seconds=300, view_limit=5)
                traffic = _dashboard_traffic_panel(t)
            except Exception:
                # Missing evidence is not a zero result. Do not expose exception details.
                traffic = _dashboard_traffic_panel(None)
        return approval + attention, widget("overview", cards) + widget("changes", recent) + widget("traffic", traffic)

    def _mc9_dashboard_page(self, sess):
        data = self.manager.operations_console.dashboard()
        if not workspaces.visible(self.manager, "incidents"):
            data["active_incidents"] = []
            data["active_incident_count"] = 0
            data["impacted_services"] = []
            data["correlated_changes"] = []
        if not workspaces.visible(self.manager, "alerts"):
            data["critical_alerts"] = []
        health = data.get("correlation_health") or {}
        corr = health.get("correlation") or {}
        bounds = health.get("bounds") or {}
        correlation_health_panel = (
            '<details class="panel"><summary><b>Analysis service health</b></summary>'
            '<p class="muted">Shows recent analysis activity and service limits. Viewing this page does not run checks or change devices.</p>'
            '<div class="sensor-grid">'
            f'<div class="sensor-card {"bad" if corr.get("failed") or corr.get("non_deterministic") else "ok"}"><div class="sensor-head"><span class="sensor-dot"></span>Correlation runs</div><div class="sensor-value">{int(corr.get("runs") or 0)}</div><div class="sensor-detail">last {int(health.get("window_seconds") or 0)}s</div></div>'
            f'<div class="sensor-card {"warn" if float((corr.get("latency_ms") or {}).get("p95") or 0) > 1000 else "ok"}"><div class="sensor-head"><span class="sensor-dot"></span>95th-percentile analysis time</div><div class="sensor-value">{float((corr.get("latency_ms") or {}).get("p95") or 0):.1f} ms</div><div class="sensor-detail">95% of runs finish within this time</div></div>'
            f'<div class="sensor-card {"warn" if int(corr.get("late_evidence") or 0) or int(corr.get("out_of_order") or 0) else "ok"}"><div class="sensor-head"><span class="sensor-dot"></span>Late / out-of-order</div><div class="sensor-value">{int(corr.get("late_evidence") or 0)} / {int(corr.get("out_of_order") or 0)}</div><div class="sensor-detail">late or reordered records, not device failures</div></div>'
            f'<div class="sensor-card {"warn" if int(corr.get("queue_depth") or 0) else "ok"}"><div class="sensor-head"><span class="sensor-dot"></span>In flight / waiting</div><div class="sensor-value">{int(corr.get("inflight") or 0)} / {int(corr.get("queue_depth") or 0)}</div><div class="sensor-detail">maximum wait {float(bounds.get("lock_wait_seconds") or 0):.1f}s</div></div>'
            '</div>'
            f'<p class="muted">Analysis limits: {int(bounds.get("max_facts_per_run") or 0)} facts/run · {int(bounds.get("max_hypotheses_per_run") or 0)} hypotheses/run · dependency depth {int(bounds.get("max_relationship_depth") or 0)} · replay range {int(bounds.get("max_replay_range_seconds") or 0)}s.</p>'
            '</details>'
        )
        incident_rows = []
        for row in data["active_incidents"]:
            inc = row["incident"]; hyp = row.get("current_hypothesis") or {}
            incident_rows.append(
                f'<tr><td><a href="/incident?ref={_q(inc["incident_key"])}"><b>{html.escape(inc["incident_key"])}</b></a> · <a href="/operations?tab=workflow&incident={_q(inc["incident_key"])}">journey</a></td>'
                f'<td>{html.escape(inc.get("title") or "")}</td><td>{html.escape(inc.get("severity") or "")}</td><td>{html.escape(inc.get("status") or "")}</td>'
                f'<td>{html.escape(hyp.get("hypothesis_type") or "No current hypothesis")}</td>'
                f'<td>{int(hyp.get("confidence") or 0)}%</td><td>{html.escape(hyp.get("summary") or "Evidence has not produced an active hypothesis.")}</td></tr>')
        service_rows = ''.join(
            f'<tr><td>{html.escape(x.get("entity_type") or "")}</td><td>{html.escape(x.get("name") or x.get("entity_key") or "")}</td><td><code>{html.escape(x.get("entity_key") or "")}</code></td></tr>'
            for x in data["impacted_services"])
        change_rows = ''.join(
            f'<tr><td><a href="/incident?ref={_q(x["incident"])}">{html.escape(x["incident"])}</a></td><td>{html.escape(x["hypothesis_type"])}</td><td><code>{html.escape(x["source_ref"])}</code></td><td>{html.escape(x["summary"])}</td></tr>'
            for x in data["correlated_changes"])
        dep_rows = ''.join(
            f'<tr><td>{html.escape(x.get("source_key") or "")}</td><td>{html.escape(x.get("relationship") or "")}</td><td>{html.escape(x.get("target_key") or "")}</td><td>{_badge(x.get("console_state"))}</td><td>{html.escape(x.get("evidence_state") or "UNKNOWN")} {_badge(x.get("freshness"))}</td>{dependency_evidence_cells(x)}</tr>'
            for x in data["unhealthy_dependencies"][:100])
        connector_rows = ''.join(
            f'<tr><td>{html.escape(x.get("display_name") or x.get("source_key") or "")}</td><td>{html.escape(x.get("source_type") or "")}</td><td>{_badge(x.get("status"))}</td><td>{_badge(x.get("auth_state"))}</td><td>{_fmt_ts(x.get("last_event_ts"))}</td></tr>'
            for x in data["connectors"])
        alert_rows = ''.join(
            f'<tr><td>#{x.get("id")}</td><td>{html.escape(x.get("severity") or "")}</td><td>{html.escape(x.get("device") or "-")}</td><td>{html.escape(x.get("event_type") or "")}</td><td>{html.escape(x.get("message") or "")}</td></tr>'
            for x in data["critical_alerts"][:50])

        def section(title, head, rows, note=""):
            if not rows:
                return ""
            return (f'<div class="panel"><h2>{title}</h2>{note}<div class="table-wrap"><table><tr>'
                    + "".join(f"<th>{h}</th>" for h in head) + f'</tr>{rows}</table></div></div>')
        sections = (
            section("Active incidents and current hypotheses",
                    ("Incident", "Title", "Severity", "Status", "Current hypothesis", "Confidence", "Evidence-backed summary"),
                    "".join(incident_rows), '<p class="muted">Correlation is decision support only; causation and root cause remain unconfirmed.</p>')
            + section("Services impacted", ("Type", "Service / entity", "Key"), service_rows)
            + section("Recent changes correlated to active hypotheses", ("Incident", "Hypothesis", "Change evidence", "Summary"), change_rows)
            + section("Critical operational alerts", ("ID", "Severity", "Device", "Event", "Message"), alert_rows)
            + section("Unhealthy dependency evidence", ("Source", "Relationship", "Target", "Console state", "Evidence", *DEPENDENCY_EVIDENCE_HEADERS), dep_rows,
                      DEPENDENCY_EVIDENCE_NOTE)
            + section("External source health", ("Source", "Type", "Status", "Auth", "Last evidence"), connector_rows))
        if not sections and workspaces.visible(self.manager, "incidents"):
            sections = ('<div class="panel"><h2>Incidents &amp; correlation</h2><p class="muted">No active incidents, '
                        'impacted services, unhealthy dependencies or external sources to show. '
                        '<a href="/incidents">Open incidents</a></p></div>')
        tabs = self._correlation_workspace_tabs("dashboard")
        required, optional = self._network_glance(data)
        content = dashboard_content(sess, tabs, required, optional + widget("correlation", sections)
                                    + widget("analysis", correlation_health_panel))
        if self.headers.get("X-NetConfig-Dashboard") == "refresh":
            return self._send(content)
        return self._send(self._page("Dashboard", dashboard_shell(content), sess))

    def _mc9_traffic_page(self, q, sess):
        from .web_traffic import render_traffic_body, TRAFFIC_CSS, TRAFFIC_JS
        mode = self.headers.get("X-NetConfig-Traffic")
        content = render_traffic_body(self, q, lookup_destinations=mode == "lookup")
        if mode in {"refresh", "lookup"}:
            return self._send(content, headers=[("Cache-Control", "no-store")])
        body = (self._correlation_workspace_tabs("traffic") + f'<style>{TRAFFIC_CSS}</style>'
                + content + f'<script>{TRAFFIC_JS}</script>')
        return self._send(self._page("Traffic Analytics", body, sess))
