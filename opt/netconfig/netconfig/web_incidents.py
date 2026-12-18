"""Incident pages and incident actions for the console.

Split from web.py without behaviour change; existing RBAC, CSRF and audit
paths are unchanged.
"""
import html

from .debug import DebugBundle
from .incidents import EVIDENCE_TYPES as _INCIDENT_EVIDENCE_TYPES
from .incidents import SEVERITIES as _INCIDENT_SEVERITIES
from .incidents import STATUSES as _INCIDENT_STATUSES
from .web_ui import _fmt_ts, _q, render_incident_correlation


class WebIncidentsMixin:
    def _incidents_page(self, q, sess):
        status = (q.get("status") or [""])[0].strip().upper()
        severity = (q.get("severity") or [""])[0].strip().upper()
        if status not in _INCIDENT_STATUSES:
            status = ""
        if severity not in _INCIDENT_SEVERITIES:
            severity = ""
        rows = self.manager.incidents.list(status=status or None, severity=severity or None, limit=500)
        body_rows = []
        for item in rows:
            sev_class = "b-bad" if item["severity"] in {"HIGH", "CRITICAL"} else ("b-chg" if item["severity"] == "MEDIUM" else "b-dim")
            state_class = "b-ok" if item["status"] == "CLOSED" else ("b-chg" if item["status"] in {"OPEN", "INVESTIGATING"} else "b-brass")
            tags = ", ".join(item.get("tags") or [])
            body_rows.append(
                f'<tr><td><a href="/incident?ref={_q(item["incident_key"])}"><b>{html.escape(item["incident_key"])}</b></a></td>'
                f'<td>{html.escape(item["title"])}</td>'
                f'<td><span class="badge {sev_class}">{html.escape(item["severity"])}</span></td>'
                f'<td><span class="badge {state_class}">{html.escape(item["status"])}</span></td>'
                f'<td>{html.escape(tags) if tags else "<span class=muted>—</span>"}</td>'
                f'<td>{html.escape(_fmt_ts(item.get("updated_ts")))}</td></tr>')
        status_opts = '<option value="">All statuses</option>' + ''.join(
            f'<option value="{s}" {"selected" if status == s else ""}>{s}</option>' for s in _INCIDENT_STATUSES)
        sev_opts = '<option value="">All severities</option>' + ''.join(
            f'<option value="{s}" {"selected" if severity == s else ""}>{s}</option>' for s in _INCIDENT_SEVERITIES)
        filters = f'''<div class="panel"><form method=get action="/incidents"><div class=row>
<div><label>Status</label><select name=status>{status_opts}</select></div>
<div><label>Severity</label><select name=severity>{sev_opts}</select></div>
<div style="align-self:end"><button>Filter</button> <a class="btn ghost" href="/incidents">Clear</a></div>
</div></form></div>'''
        table = (f'<div class="panel"><h2>Incident register · {len(rows)}</h2><table>'
                 f'<tr><th>Incident</th><th>Title</th><th>Severity</th><th>Status</th><th>Tags</th><th>Updated</th></tr>'
                 f'{"".join(body_rows) or "<tr><td colspan=6 class=muted>No incidents match this filter.</td></tr>"}</table></div>')
        create = ""
        if self._incident_write_allowed(sess):
            sev_create = ''.join(f'<option value="{s}" {"selected" if s == "MEDIUM" else ""}>{s}</option>' for s in _INCIDENT_SEVERITIES)
            create = f'''<div class="panel"><h2>Create incident</h2>
<form method=post action="/incident-create">{self._csrf_field()}
<label>Title</label><input name=title maxlength=200 required>
<div class=row><div><label>Severity</label><select name=severity>{sev_create}</select></div>
<div><label>Tags <span class=muted>(comma-separated)</span></label><input name=tags maxlength=512></div></div>
<label>Description</label><textarea name=description maxlength=10000></textarea>
<button>Create incident</button></form></div>'''
        notice = self._incident_notice(q)
        tabs = self._correlation_workspace_tabs("incidents")
        return self._send(self._page("Incidents", tabs + filters + table + create, sess, flash=notice))

    def _incident_page(self, q, sess):
        ref = (q.get("ref") or [""])[0].strip()
        incident = self.manager.incidents.get(ref)
        if not incident:
            return self._send(self._page("Incident", '<div class="err">Incident not found.</div><p><a href="/incidents">Back to incidents</a></p>', sess), 404)
        key = incident["incident_key"]
        can_write = self._incident_write_allowed(sess)
        tags = ", ".join(incident.get("tags") or [])
        sev_class = "b-bad" if incident["severity"] in {"HIGH", "CRITICAL"} else ("b-chg" if incident["severity"] == "MEDIUM" else "b-dim")
        status_class = "b-ok" if incident["status"] == "CLOSED" else ("b-chg" if incident["status"] in {"OPEN", "INVESTIGATING"} else "b-brass")
        summary = f'''<div class="panel"><div style="display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap">
<div><h2 style="margin-bottom:4px">{html.escape(key)} · {html.escape(incident["title"])}</h2>
<span class="badge {sev_class}">{html.escape(incident["severity"])}</span> <span class="badge {status_class}">{html.escape(incident["status"])}</span></div>
<div><a class="btn ghost" href="/incidents">Back to incidents</a></div></div>
<table><tr><th>Created</th><td>{html.escape(_fmt_ts(incident.get("created_ts")))}</td><th>Created by</th><td>{html.escape(incident.get("created_by") or "—")}</td></tr>
<tr><th>Updated</th><td>{html.escape(_fmt_ts(incident.get("updated_ts")))}</td><th>Updated by</th><td>{html.escape(incident.get("updated_by") or "—")}</td></tr>
<tr><th>Tags</th><td colspan=3>{html.escape(tags) if tags else "—"}</td></tr></table>
<p>{html.escape(incident.get("description") or "No description.")}</p></div>'''

        controls = ""
        if can_write:
            sev_options = ''.join(f'<option value="{s}" {"selected" if s == incident["severity"] else ""}>{s}</option>' for s in _INCIDENT_SEVERITIES)
            allowed_transitions = {
                "OPEN": ("INVESTIGATING", "RESOLVED", "CLOSED"),
                "INVESTIGATING": ("RESOLVED", "CLOSED"),
                "RESOLVED": ("INVESTIGATING", "CLOSED"),
                "CLOSED": ("INVESTIGATING",),
            }.get(incident["status"], ())
            status_options = ''.join(f'<option value="{s}">{s}</option>' for s in allowed_transitions)
            controls = f'''<div class=row><div class="panel"><h2>Edit incident</h2>
<form method=post action="/incident-update">{self._csrf_field()}<input type=hidden name=ref value="{html.escape(key)}">
<label>Title</label><input name=title maxlength=200 required value="{html.escape(incident["title"])}">
<label>Severity</label><select name=severity>{sev_options}</select>
<label>Tags</label><input name=tags maxlength=512 value="{html.escape(tags)}">
<label>Description</label><textarea name=description maxlength=10000>{html.escape(incident.get("description") or "")}</textarea>
<button>Save metadata</button></form></div>
<div class="panel"><h2>Lifecycle</h2><form method=post action="/incident-status">{self._csrf_field()}
<input type=hidden name=ref value="{html.escape(key)}"><label>New status</label><select name=status {"" if status_options else "disabled"}>{status_options or '<option>No valid transition</option>'}</select>
<label>Change note</label><textarea name=note maxlength=500 style="min-height:80px"></textarea><button>Update status</button></form>
<p class=muted>Invalid lifecycle transitions are rejected server-side. Closed incidents may only reopen to INVESTIGATING.</p></div></div>'''

        linked = self.manager.incidents.bundles(incident["id"])
        bundle_rows = []
        for item in linked:
            action = ""
            if can_write:
                action = (f'<form method=post action="/incident-bundle-unlink" style="margin:0">{self._csrf_field()}'
                          f'<input type=hidden name=ref value="{html.escape(key)}"><input type=hidden name=bundle value="{html.escape(item["bundle_name"])}">'
                          f'<button class="ghost">Unlink</button></form>')
            bundle_rows.append(f'<tr><td>{html.escape(item["bundle_name"])}</td><td>{html.escape(_fmt_ts(item.get("linked_ts")))}</td><td>{html.escape(item.get("linked_by") or "")}</td><td>{action}</td></tr>')
        link_form = ""
        if can_write:
            linked_names = {x["bundle_name"] for x in linked}
            choices = [b for b in DebugBundle(self.manager).list_bundles() if b["name"] not in linked_names]
            opts = ''.join(f'<option value="{html.escape(b["name"])}">{html.escape(b["name"])} · {self._human_bytes(b["size"])}</option>' for b in choices)
            link_form = (f'<form method=post action="/incident-bundle-link">{self._csrf_field()}<input type=hidden name=ref value="{html.escape(key)}">'
                         f'<label>Link diagnostic bundle</label><select name=bundle {"" if opts else "disabled"}>{opts or "<option>No unlinked bundles available</option>"}</select>'
                         f'<button {"" if opts else "disabled"}>Link bundle</button></form>')
        bundles_panel = (f'<div class="panel"><h2>Diagnostic bundles · {len(linked)}</h2><table><tr><th>Bundle</th><th>Linked</th><th>By</th><th></th></tr>'
                         f'{"".join(bundle_rows) or "<tr><td colspan=4 class=muted>No diagnostic bundles linked.</td></tr>"}</table>{link_form}</div>')

        evidence = self.manager.incidents.evidence_links(incident["id"])
        ev_rows = []
        for item in evidence:
            action = ""
            if can_write:
                action = (f'<form method=post action="/incident-evidence-unlink" style="margin:0">{self._csrf_field()}'
                          f'<input type=hidden name=ref value="{html.escape(key)}"><input type=hidden name=link_id value="{item["id"]}">'
                          f'<button class="ghost">Unlink</button></form>')
            ev_rows.append(f'<tr><td>{html.escape(item["source_type"])}</td><td><code>{html.escape(str(item["source_ref"]))}</code></td><td>{html.escape(item.get("note") or "")}</td><td>{html.escape(_fmt_ts(item.get("linked_ts")))}</td><td>{action}</td></tr>')
        evidence_form = ""
        if can_write:
            ev_options = ''.join(f'<option value="{html.escape(t)}">{html.escape(t)}</option>' for t in _INCIDENT_EVIDENCE_TYPES if t != "protocol_trace")
            evidence_form = f'''<form method=post action="/incident-evidence-link">{self._csrf_field()}<input type=hidden name=ref value="{html.escape(key)}">
<div class=row><div><label>Evidence type</label><select name=type>{ev_options}</select></div>
<div><label>Source ID / device for drift</label><input name=source_ref required></div></div>
<label>Note</label><input name=note maxlength=1000><button>Link evidence reference</button></form>'''
        evidence_panel = (f'<div class="panel"><h2>Evidence references · {len(evidence)}</h2><p class=muted>Links reference authoritative stores; raw evidence is not copied into the incident.</p>'
                          f'<table><tr><th>Type</th><th>Source</th><th>Note</th><th>Linked</th><th></th></tr>{"".join(ev_rows) or "<tr><td colspan=5 class=muted>No external evidence linked.</td></tr>"}</table>{evidence_form}</div>')

        traces = self.manager.protocol_traces.list(incident_ref=key, limit=200)
        trace_rows = []
        for tr in traces:
            view = f'<a href="/incident?ref={_q(key)}&trace={_q(tr["trace_key"])}">events</a>'
            stop = ""
            if can_write and tr["status"] == "ACTIVE":
                stop = (f' <form method=post action="/incident-trace-stop" style="display:inline;margin:0">{self._csrf_field()}'
                        f'<input type=hidden name=ref value="{html.escape(key)}"><input type=hidden name=trace value="{html.escape(tr["trace_key"])}">'
                        f'<button class="ghost" style="padding:4px 9px">Stop</button></form>')
            trace_rows.append(f'<tr><td><code>{html.escape(tr["trace_key"])}</code></td><td>{html.escape(tr["device"])}</td><td>{html.escape(tr["protocol"])}</td><td>{html.escape(tr["status"])}</td><td>{tr["event_count"]}/{tr["max_events"]}</td><td>{view}{stop}</td></tr>')
        trace_form = ""
        if can_write:
            devices = ''.join(f'<option value="{html.escape(d["name"])}">{html.escape(d["name"])}</option>' for d in self.manager.inv.all())
            trace_form = f'''<form method=post action="/incident-trace-start">{self._csrf_field()}<input type=hidden name=ref value="{html.escape(key)}">
<div class=row><div><label>Device</label><select name=device {"" if devices else "disabled"}>{devices or "<option>No devices</option>"}</select></div>
<div><label>Protocol</label><select name=protocol><option value=cli_ssh>CLI / SSH</option><option value=snmp>SNMP</option></select></div>
<div><label>TTL seconds</label><input type=number min=30 max=3600 name=ttl value=900></div></div>
<label>Reason</label><input name=reason maxlength=1000><button {"" if devices else "disabled"}>Start trace</button></form>'''
        trace_events = ""
        selected_trace = (q.get("trace") or [""])[0].strip()
        if selected_trace:
            tr = self.manager.protocol_traces.get(selected_trace)
            if tr and tr.get("incident_id") == incident["id"]:
                events = self.manager.protocol_traces.events(selected_trace, 500)
                trs = ''.join(
                    f'<tr><td>{e.get("seq")}</td><td>{html.escape(_fmt_ts(e.get("ts")))}</td><td>{html.escape(e.get("event_type") or "")}</td>'
                    f'<td>{html.escape(e.get("operation") or "")}</td><td>{html.escape(e.get("status") or "")}</td><td>{html.escape(str(e.get("duration_ms") if e.get("duration_ms") is not None else "—"))}</td>'
                    f'<td>{int(e.get("tx_bytes") or 0)} / {int(e.get("rx_bytes") or 0)}</td></tr>' for e in events)
                trace_events = (f'<div class="panel"><h3>Trace events · {html.escape(selected_trace)}</h3><table><tr><th>#</th><th>Time</th><th>Event</th><th>Operation</th><th>Status</th><th>ms</th><th>Tx/Rx</th></tr>'
                                f'{trs or "<tr><td colspan=7 class=muted>No captured events.</td></tr>"}</table></div>')
        traces_panel = (f'<div class="panel"><h2>Protocol traces · {len(traces)}</h2><p class=muted>Metadata-only capture. Raw SSH output, SNMP packets and credentials are never stored.</p>'
                        f'<table><tr><th>Trace</th><th>Device</th><th>Protocol</th><th>Status</th><th>Events</th><th></th></tr>{"".join(trace_rows) or "<tr><td colspan=6 class=muted>No traces linked.</td></tr>"}</table>{trace_form}</div>{trace_events}')

        exports = self.manager.case_exports.list_exports(key, 200)
        export_rows = []
        for item in exports:
            signature = html.escape(item.get("signature_state") or "UNSIGNED")
            avail = "available" if item.get("available") else "missing"
            actions = ""
            if can_write and item.get("available"):
                actions = (f'<a href="/incident-export-download?incident={_q(key)}&export={_q(item["export_key"])}">Download</a> '
                           f'<form method=post action="/incident-export-verify" style="display:inline;margin:0">{self._csrf_field()}'
                           f'<input type=hidden name=ref value="{html.escape(key)}"><input type=hidden name=export value="{html.escape(item["export_key"])}">'
                           f'<button class="ghost" style="padding:4px 9px">Verify</button></form>')
            export_rows.append(f'<tr><td><code>{html.escape(item["export_key"])}</code></td><td>{html.escape(_fmt_ts(item.get("created_ts")))}</td><td>{self._human_bytes(item.get("size"))}</td><td>{signature}</td><td>{avail}</td><td>{actions}</td></tr>')
        export_form = ""
        if can_write:
            checks = ''.join(f'<label style="font-weight:400"><input style="width:auto;margin-right:6px" type=checkbox name=bundle value="{html.escape(b["bundle_name"])}">{html.escape(b["bundle_name"])}</label>' for b in linked)
            export_form = f'''<form method=post action="/incident-export-create">{self._csrf_field()}<input type=hidden name=ref value="{html.escape(key)}">
<label>Reason</label><input name=reason maxlength=1000>
<div><label>Diagnostic bundles <span class=muted>(leave all unchecked to include all linked bundles)</span></label>{checks or '<span class=muted>No bundles linked.</span>'}</div>
<label style="font-weight:400;margin-top:10px"><input style="width:auto;margin-right:6px" type=checkbox name=require_signature value=1>Require evidence signature</label>
<button>Create support-case export</button></form>'''
        exports_panel = (f'<div class="panel"><h2>Support-case exports · {len(exports)}</h2><table><tr><th>Export</th><th>Created</th><th>Size</th><th>Signature</th><th>State</th><th></th></tr>'
                         f'{"".join(export_rows) or "<tr><td colspan=6 class=muted>No case exports.</td></tr>"}</table>{export_form}</div>')

        investigation = self.manager.incidents.investigation_view(key, 500)
        investigation_panels = render_incident_correlation(self, key, can_write, investigation)

        notice = self._incident_notice(q)
        body = summary + controls + investigation_panels + evidence_panel + traces_panel + bundles_panel + exports_panel
        return self._send(self._page("Incident", body, sess, flash=notice))

    def _incident_error(self, sess, ref, exc, status=400):
        link = f'/incident?ref={_q(ref)}' if ref else "/incidents"
        body = f'<div class="err">{html.escape(str(exc))}</div><p><a href="{link}">Return to incident console</a></p>'
        return self._send(self._page("Incident operation failed", body, sess), status)

    def _incident_export_download(self, q, sess):
        if not self._incident_write_allowed(sess):
            return self._send("forbidden", 403, "text/plain")
        ref = (q.get("incident") or [""])[0].strip()
        export_key = (q.get("export") or [""])[0].strip()
        try:
            item, path = self.manager.case_exports.record_download(ref, export_key, sess["username"])
        except ValueError as exc:
            return self._incident_error(sess, ref, exc, 409 if "integrity" in str(exc) or "signature" in str(exc) else 404)
        return self._send_file(path, "application/gzip", [("Content-Disposition", f'attachment; filename="{item["filename"]}"')])

    def _do_incident_create(self, form, sess):
        if not self._incident_write_allowed(sess):
            return self._send("forbidden", 403, "text/plain")
        try:
            item = self.manager.incidents.create(
                (form.get("title") or [""])[0],
                (form.get("description") or [""])[0],
                (form.get("severity") or ["MEDIUM"])[0],
                sess["username"], (form.get("tags") or [""])[0])
        except ValueError as exc:
            return self._incident_error(sess, "", exc)
        return self._redirect(f'/incident?ref={_q(item["incident_key"])}&notice=created')

    def _do_incident_update(self, form, sess):
        ref = (form.get("ref") or [""])[0]
        if not self._incident_write_allowed(sess):
            return self._send("forbidden", 403, "text/plain")
        try:
            self.manager.incidents.update(
                ref, sess["username"], title=(form.get("title") or [""])[0],
                description=(form.get("description") or [""])[0],
                severity=(form.get("severity") or ["MEDIUM"])[0],
                tags=(form.get("tags") or [""])[0])
        except ValueError as exc:
            return self._incident_error(sess, ref, exc)
        return self._redirect(f'/incident?ref={_q(ref)}&notice=updated')

    def _do_incident_status(self, form, sess):
        ref = (form.get("ref") or [""])[0]
        if not self._incident_write_allowed(sess):
            return self._send("forbidden", 403, "text/plain")
        try:
            self.manager.incidents.set_status(ref, (form.get("status") or [""])[0], sess["username"], (form.get("note") or [""])[0])
        except ValueError as exc:
            return self._incident_error(sess, ref, exc)
        return self._redirect(f'/incident?ref={_q(ref)}&notice=status')

    def _do_incident_bundle_link(self, form, sess, unlink=False):
        ref = (form.get("ref") or [""])[0]
        bundle = (form.get("bundle") or [""])[0]
        if not self._incident_write_allowed(sess):
            return self._send("forbidden", 403, "text/plain")
        try:
            if unlink:
                self.manager.incidents.unlink_bundle(ref, bundle, sess["username"])
            else:
                self.manager.incidents.link_bundle(ref, bundle, sess["username"])
        except ValueError as exc:
            return self._incident_error(sess, ref, exc)
        return self._redirect(f'/incident?ref={_q(ref)}&notice={"bundle-unlinked" if unlink else "bundle-linked"}')

    def _do_incident_evidence_link(self, form, sess):
        ref = (form.get("ref") or [""])[0]
        kind = (form.get("type") or [""])[0]
        source = (form.get("source_ref") or [""])[0]
        note = (form.get("note") or [""])[0]
        if not self._incident_write_allowed(sess):
            return self._send("forbidden", 403, "text/plain")
        try:
            if kind == "drift":
                self.manager.incidents.link_drift(ref, source, sess["username"], note)
            else:
                self.manager.incidents.link_evidence(ref, kind, source, sess["username"], note)
        except ValueError as exc:
            return self._incident_error(sess, ref, exc)
        return self._redirect(f'/incident?ref={_q(ref)}&notice=evidence-linked')

    def _do_incident_evidence_unlink(self, form, sess):
        ref = (form.get("ref") or [""])[0]
        if not self._incident_write_allowed(sess):
            return self._send("forbidden", 403, "text/plain")
        try:
            self.manager.incidents.unlink_evidence(ref, int((form.get("link_id") or ["0"])[0]), sess["username"])
        except (ValueError, TypeError) as exc:
            return self._incident_error(sess, ref, exc)
        return self._redirect(f'/incident?ref={_q(ref)}&notice=evidence-unlinked')

    def _do_incident_trace_start(self, form, sess):
        ref = (form.get("ref") or [""])[0]
        if not self._incident_write_allowed(sess):
            return self._send("forbidden", 403, "text/plain")
        try:
            self.manager.protocol_traces.start(
                (form.get("device") or [""])[0], (form.get("protocol") or [""])[0],
                actor=sess["username"], incident_ref=ref,
                ttl=int((form.get("ttl") or ["900"])[0]), reason=(form.get("reason") or [""])[0])
        except (ValueError, TypeError) as exc:
            return self._incident_error(sess, ref, exc)
        return self._redirect(f'/incident?ref={_q(ref)}&notice=trace-started')

    def _do_incident_trace_stop(self, form, sess):
        ref = (form.get("ref") or [""])[0]
        trace_ref = (form.get("trace") or [""])[0]
        if not self._incident_write_allowed(sess):
            return self._send("forbidden", 403, "text/plain")
        try:
            incident = self.manager.incidents.get(ref)
            trace = self.manager.protocol_traces.get(trace_ref)
            if not incident or not trace or trace.get("incident_id") != incident["id"]:
                raise ValueError("protocol trace is not linked to this incident")
            self.manager.protocol_traces.stop(trace_ref, sess["username"])
        except ValueError as exc:
            return self._incident_error(sess, ref, exc)
        return self._redirect(f'/incident?ref={_q(ref)}&notice=trace-stopped')

    def _do_incident_export_create(self, form, sess):
        ref = (form.get("ref") or [""])[0]
        if not self._incident_write_allowed(sess):
            return self._send("forbidden", 403, "text/plain")
        bundles = form.get("bundle") or []
        try:
            self.manager.case_exports.export_case(
                ref, sess["username"], bundle_names=bundles or None,
                reason=(form.get("reason") or [""])[0],
                require_signature=(form.get("require_signature") or [""])[0] == "1")
        except ValueError as exc:
            return self._incident_error(sess, ref, exc)
        return self._redirect(f'/incident?ref={_q(ref)}&notice=export-created')

    def _do_incident_export_verify(self, form, sess):
        ref = (form.get("ref") or [""])[0]
        export_key = (form.get("export") or [""])[0]
        if not self._incident_write_allowed(sess):
            return self._send("forbidden", 403, "text/plain")
        try:
            self.manager.case_exports.verify_signature(ref, export_key, actor=sess["username"])
        except ValueError as exc:
            return self._incident_error(sess, ref, exc, 409)
        return self._redirect(f'/incident?ref={_q(ref)}&notice=export-verified')
