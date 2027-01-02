"""MC-6 operator WebUI for the Service & Dependency Graph."""
from __future__ import annotations

import html
import math
import time
import urllib.parse

from .dependencies import EVIDENCE_STATES, ENTITY_TYPES, RELATIONSHIPS
from .users import can as _can
from datetime import UTC


def _q(value):
    return urllib.parse.quote(str(value or ""), safe="")


def _badge(state):
    state = str(state or "UNKNOWN").upper()
    cls = "b-ok" if state in {"CONFIGURED", "DISCOVERED", "FRESH"} else ("b-warn" if state in {"INFERRED", "STALE"} else "b-dim")
    return f'<span class="badge {cls}">{html.escape(state)}</span>'


# Present only fields already returned by the saved dependency projection.
DEPENDENCY_EVIDENCE_HEADERS = ("Information source", "Saved time (UTC)",
                               "Evidence age (s)", "Maximum age (s)")
DEPENDENCY_EVIDENCE_NOTE = ('<p class="muted">Saved evidence only. CONFIGURED time is record time, not proof of observation. '
                            'Age and freshness are from the existing result, not a new calculation. '
                            'UNKNOWN, STALE and INACTIVE do not establish service failure.</p>')


def dependency_evidence_cells(edge):
    """Render existing evidence, without recalculating freshness or reading data."""
    source = edge.get("provenance")
    source = source if isinstance(source, str) and source.strip() else "Unknown"
    stamp = edge.get("observed_ts")
    observed = "Unknown"
    if type(stamp) in (int, float) and stamp > 0:
        try:
            observed = time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime(stamp))
        except (ValueError, OverflowError, OSError):
            pass
    if observed != "Unknown" and edge.get("evidence_state") == "CONFIGURED":
        observed += " (configured record)"
    age = edge.get("age_seconds")
    try:
        age_text = (f"{age:.3f}".rstrip("0").rstrip(".")
                    if type(age) in (int, float) and age >= 0 and math.isfinite(age)
                    else "Unknown")
    except OverflowError:
        age_text = "Unknown"
    if observed == "Unknown":
        age_text = "Unknown"
    maximum = edge.get("max_age_seconds")
    if type(maximum) is int and maximum > 0:
        maximum_text = str(maximum)
    elif type(maximum) is int and maximum == 0 and edge.get("evidence_state") == "CONFIGURED":
        maximum_text = "Not applicable (configured)"
    else:
        maximum_text = "Unknown"
    return "".join(f"<td>{html.escape(value)}</td>" for value in
                   (source, observed, age_text, maximum_text))


def sensor_dependency_phase_details(rule):
    """Render saved revision and phase timestamps, never infer readiness."""
    def stamp(value):
        if type(value) not in (int, float) or value <= 0:
            return 'Unknown'
        try:
            if math.isfinite(value):
                from datetime import datetime
                return datetime.fromtimestamp(value, UTC).isoformat()
        except (ValueError, OverflowError, OSError):
            pass
        return 'Unknown'

    phase = rule.get('phase')
    changed = rule.get('changed_at')
    transition = ('No saved transition for this revision'
                  if phase == 'CLEAR' and type(changed) in (int, float) and changed == 0
                  else stamp(changed))
    deadline = stamp(rule.get('ready_after')) if phase == 'WAIT' else 'Not applicable'
    revision = html.escape(str(rule.get('revision') or 'Unknown'), quote=True)
    return (f'<br>Rule revision: <code>{revision}</code>'
            f'<br>Saved phase transition (UTC): {transition}'
            f'<br>Saved recovery deadline (UTC): {deadline}')


class WebDependenciesMixin:
    def _dependencies_page(self, q, sess):
        root = (q.get("root") or [""])[0]
        depth = max(0, min(int((q.get("depth") or ["4"])[0] or 4), 8))
        include_inferred = (q.get("include_inferred") or [""])[0] in {"1", "true", "yes", "on"}
        entities = self.manager.dependencies.entities(limit=500)
        all_edges = self.manager.dependencies.dependencies(limit=1000)
        graph = None
        error = ""
        if root:
            try:
                graph = self.manager.dependencies.graph(root, max_depth=depth, max_nodes=150,
                                                          include_inferred=include_inferred)
            except ValueError as exc:
                error = str(exc)

        options = ['<option value="">Select service entity</option>']
        for item in entities:
            selected = " selected" if item["entity_key"] == root else ""
            options.append(f'<option value="{html.escape(item["entity_key"])}"{selected}>{html.escape(item["name"])} · {html.escape(item["entity_type"])}</option>')
        checked = " checked" if include_inferred else ""
        inner = [
            '<div class="panel"><h2>Service &amp; Dependency Graph</h2>',
            '<p class="muted">Shows dependencies you configured or NetConfig discovered. Suggested links are included only when selected; links without enough data are excluded. Opening this page does not poll devices.</p>',
            '<form method=get action="/dependencies"><div class=row>',
            f'<div><label>Starting service or device</label><select name=root>{"".join(options)}</select></div>',
            f'<div><label>Relationship levels</label><input name=depth type=number min=0 max=8 value="{depth}"></div>',
            f'<div><label>&nbsp;</label><label style="font-weight:400"><input type=checkbox name=include_inferred value=1{checked}> include suggested links</label></div>',
            '<div style="flex:0"><label>&nbsp;</label><button>View graph</button></div></div></form></div>'
        ]
        if error:
            inner.append(f'<div class="err">{html.escape(error)}</div>')
        if graph:
            summary = graph["summary"]
            inner.append('<div class="panel"><h2>Dependency paths</h2>' + DEPENDENCY_EVIDENCE_NOTE)
            inner.append(f'<p><b>{summary["nodes"]}</b> nodes · <b>{summary["edges"]}</b> evidence edges · <b>{summary["cycle_edges"]}</b> cycle edge(s)</p>')
            if graph.get("truncated"):
                inner.append(f'<div class="warn">Results limited by {html.escape(graph.get("truncation_reason") or "limit")}.</div>')
            chain = []
            for node in graph["nodes"]:
                chain.append(f'<div style="margin-left:{min(int(node["depth"]),8)*22}px"><span class="muted">{"↳ " if node["depth"] else ""}</span><b>{html.escape(node["name"])}</b> <span class="badge b-dim">{html.escape(node["entity_type"])}</span></div>')
            inner.append('<div style="margin:12px 0">' + ''.join(chain) + '</div>')
            rows = []
            for edge in graph["edges"]:
                status = _badge(edge["evidence_state"]) + ' ' + _badge(edge["freshness"])
                traversal = 'yes' if edge.get("traversed") else html.escape(edge.get("exclusion_reason") or 'no')
                scope = ''
                if edge.get("vrf") or edge.get("destination_prefix"):
                    scope = f'{html.escape(edge.get("vrf") or "default")} · {html.escape(edge.get("destination_prefix") or "")}'
                rows.append(f'<tr><td><code>{html.escape(edge["source_key"])}</code></td><td>{html.escape(edge["relationship"])}</td><td><code>{html.escape(edge["target_key"])}</code></td><td>{status}</td>{dependency_evidence_cells(edge)}<td>{html.escape(edge.get("evidence_ref") or "—")}</td><td>{scope or "—"}</td><td>{traversal}</td></tr>')
            inner.append('<div class="table-wrap"><table><tr><th>Source</th><th>Relationship</th><th>Target</th><th>Evidence</th><th>Information source</th><th>Saved time (UTC)</th><th>Evidence age (s)</th><th>Maximum age (s)</th><th>Reference</th><th>Network scope</th><th>Traversed</th></tr>' + (''.join(rows) or '<tr><td colspan=11 class=muted>No outgoing dependency evidence.</td></tr>') + '</table></div></div>')

            src = (q.get("source_device") or [""])[0]
            prefix = (q.get("destination_prefix") or [""])[0]
            vrf = (q.get("vrf") or ["default"])[0] or "default"
            overlay = None
            if src and prefix:
                try:
                    overlay = self.manager.dependencies.network_overlay(root, src, vrf, prefix)
                except ValueError as exc:
                    inner.append(f'<div class="err">Network overlay: {html.escape(str(exc))}</div>')
            devices = self.manager.inv.all()
            dopts = ['<option value="">Select managed device</option>'] + [f'<option value="{html.escape(d["name"])}"{" selected" if d["name"]==src else ""}>{html.escape(d["name"])}</option>' for d in devices]
            inner.append('<div class="panel"><h2>Network path overlay</h2><p class="muted">Uses previously collected routes within the selected VRF. Conflicting routes are shown as unresolved; a next-hop IP alone is not treated as a known managed device.</p><form method=get action="/dependencies">'
                         f'<input type=hidden name=root value="{html.escape(root)}"><input type=hidden name=depth value="{depth}">'
                         f'<div class=row><div><label>Source device</label><select name=source_device>{"".join(dopts)}</select></div><div><label>VRF</label><input name=vrf value="{html.escape(vrf)}"></div><div><label>Destination prefix</label><input name=destination_prefix value="{html.escape(prefix)}" placeholder="10.20.0.0/16"></div><div style="flex:0"><label>&nbsp;</label><button>Overlay path</button></div></div></form>')
            if overlay:
                p = overlay["path"]
                inner.append(f'<p>Status {_badge(p["status"])} · {html.escape(p["stop_reason"])}</p>')
                hops = ''.join(f'<tr><td>{h["depth"]}</td><td>{html.escape(h["device"])}</td><td>{html.escape(h.get("outgoing_interface") or "—")}</td><td>{html.escape(h.get("next_device") or "—")}</td><td>{html.escape(h.get("next_hop") or "—")}</td></tr>' for h in p["hops"])
                inner.append('<div class="table-wrap"><table><tr><th>Hop</th><th>Managed device</th><th>Interface</th><th>Explicit next device</th><th>Next-hop IP (evidence only)</th></tr>' + (hops or '<tr><td colspan=5 class=muted>No resolved hops.</td></tr>') + '</table></div>')
            inner.append('</div>')

        rows = []
        for edge in all_edges:
            rows.append(f'<tr><td><code>{html.escape(edge["source_key"])}</code></td><td>{html.escape(edge["relationship"])}</td><td><code>{html.escape(edge["target_key"])}</code></td><td>{_badge(edge["evidence_state"])} {_badge(edge["freshness"])}</td>{dependency_evidence_cells(edge)}</tr>')
        inner.append('<div class="panel"><h2>Saved dependencies</h2>' + DEPENDENCY_EVIDENCE_NOTE + '<div class="table-wrap"><table><tr><th>Source</th><th>Relationship</th><th>Target</th><th>State</th><th>Information source</th><th>Saved time (UTC)</th><th>Evidence age (s)</th><th>Maximum age (s)</th></tr>' + (''.join(rows) or '<tr><td colspan=8 class=muted>No dependency evidence configured.</td></tr>') + '</table></div></div>')

        if _can(sess["role"], "manage_dependencies"):
            types = ''.join(f'<option>{x}</option>' for x in ENTITY_TYPES)
            rels = ''.join(f'<option>{x}</option>' for x in RELATIONSHIPS)
            states = ''.join(f'<option>{x}</option>' for x in EVIDENCE_STATES)
            entity_opts = ''.join(f'<option value="{html.escape(e["entity_key"])}">{html.escape(e["name"])} · {html.escape(e["entity_key"])}</option>' for e in entities)
            inner.append(f'''<div class="panel"><h2>Manage service dependencies</h2><p class="muted">This changes NetConfig's dependency inventory only; it does not configure network/application infrastructure.</p>
<div class=row><form method=post action="/dependency-entity-save" style="flex:1">{self._csrf_field()}<h3>Service or device</h3><label>Unique reference</label><input name=entity_key required placeholder="service:payment-api"><label>Type</label><select name=entity_type>{types}</select><label>Name</label><input name=name required><label>Description</label><input name=description><button style="margin-top:10px">Save entity</button></form>
<form method=post action="/dependency-edge-save" style="flex:1">{self._csrf_field()}<h3>Dependency evidence</h3><label>Source</label><select name=source_key>{entity_opts}</select><label>Relationship</label><select name=relationship>{rels}</select><label>Target</label><select name=target_key>{entity_opts}</select><label>Evidence state</label><select name=evidence_state>{states}</select><label>Information source</label><input name=provenance required placeholder="operator / CMDB / discovery"><label>Evidence reference</label><input name=evidence_ref placeholder="ticket:123 / lldp:42"><label>Treat data as outdated after (s)</label><input name=max_age_seconds type=number min=60 placeholder="3600"><button style="margin-top:10px">Save dependency</button></form></div></div>''')
        inner.append(self._sensor_dependency_panel(q, sess))
        self._send(self._page("Dependencies", ''.join(inner), sess))

    def _do_dependency_entity_save(self, form, sess):
        if not _can(sess["role"], "manage_dependencies"):
            return self._send("forbidden", 403, "text/plain")
        try:
            item = self.manager.dependencies.put_entity(
                (form.get("entity_key") or [""])[0], (form.get("entity_type") or [""])[0],
                (form.get("name") or [""])[0], description=(form.get("description") or [""])[0],
                actor=sess["username"])
        except ValueError as exc:
            return self._send(self._page("Dependencies", f'<div class="err">{html.escape(str(exc))}</div>', sess), 400)
        return self._redirect('/dependencies?root=' + _q(item["entity_key"]))

    def _do_dependency_edge_save(self, form, sess):
        if not _can(sess["role"], "manage_dependencies"):
            return self._send("forbidden", 403, "text/plain")
        raw_age = (form.get("max_age_seconds") or [""])[0]
        try:
            item = self.manager.dependencies.put_dependency(
                (form.get("source_key") or [""])[0], (form.get("target_key") or [""])[0],
                (form.get("relationship") or [""])[0],
                evidence_state=(form.get("evidence_state") or [""])[0],
                provenance=(form.get("provenance") or [""])[0],
                evidence_ref=(form.get("evidence_ref") or [""])[0],
                max_age_seconds=None if not raw_age else int(raw_age), actor=sess["username"])
        except (ValueError, TypeError) as exc:
            return self._send(self._page("Dependencies", f'<div class="err">{html.escape(str(exc))}</div>', sess), 400)
        return self._redirect('/dependencies?root=' + _q(item["source_key"]))

    def _sensor_dependency_panel(self, q, sess):
        service = self.manager.sensor_dependencies
        def esc(value):
            return html.escape(str(value), quote=True)
        rows = []
        can_edit = _can(sess["role"], "manage_dependencies")
        def name(ident):
            item = self.manager.channels.get(ident)
            return (esc(f'{item["device"]} · {item["sensor_type"]} · {item["resource"]}')
                    if item else 'Missing Sensor') + f' <code>{esc(ident)}</code>'
        # Reuse the existing bounded local list; no new query or authority.
        rules = service.list()
        requested = q.get('sensor_rule_uuid') or ['']
        selected_uuid = requested[0]
        invalid_filter = len(requested) != 1 or len(selected_uuid) > 64 or '\x00' in selected_uuid
        if invalid_filter:
            visible = []
            match_note = 'Invalid Sensor UUID filter; no rules shown.'
        elif selected_uuid:
            upstream = sum(r['child_id'] == selected_uuid for r in rules)
            downstream = sum(selected_uuid in r['masters'] for r in rules)
            visible = [r for r in rules if r['child_id'] == selected_uuid or selected_uuid in r['masters']]
            match_note = (f'Direct rules in loaded list: {upstream} as dependent, '
                          f'{downstream} as master. No inferred or transitive relationships.')
        else:
            visible = rules
            match_note = f'Loaded direct rules: {len(rules)}.'
        for rule in visible:
            ident = rule['child_id']
            states, result = service.master_states(rule)
            actions = ''
            if can_edit:
                actions = (f'<a href="/dependencies?sensor_child={_q(ident)}#sensor-dependency">Edit</a>'
                           f'<form method=post action="/sensor-dependency-remove">{self._csrf_field()}'
                           f'<input type=hidden name=child_id value="{esc(ident)}">'
                           f'<input type=hidden name=revision value="{esc(rule["revision"])}">'
                           '<button>Remove rule</button></form>')
            rows.append(f'<tr><td>{name(ident)}</td><td>{"<br>".join(name(x)+" "+_badge(states[x]) for x in rule["masters"])}</td>'
                        f'<td>{esc(rule["mode"])}</td><td>{esc(rule["scope_key"])}</td>'
                        f'<td>{rule["recovery_seconds"]} s</td><td>{esc(rule["phase"])} · current expression {_badge(result)}'
                        f'{sensor_dependency_phase_details(rule)}</td><td>{actions}</td></tr>')
        out = ['<div class="panel" id="sensor-dependency"><h2>Explicit Sensor alert dependencies</h2>'
               '<p class="muted">Separate from the service evidence graph. AND suppresses when all selected masters are confirmed Down; OR when any is confirmed Down. Unknown or paused is not Down. Collection and existing open alerts continue. Rules match each alert by its exact Sensor identity.</p>'
               '<form method=get action="/dependencies#sensor-dependency">'
               '<label>Direct dependency lookup — exact Sensor UUID</label>'
               f'<input name=sensor_rule_uuid maxlength=64 value="{esc(selected_uuid if not invalid_filter else "")}">'
               '<button>Find direct rules</button> <a href="/dependencies#sensor-dependency">Clear lookup</a></form>'
               f'<p>{esc(match_note)}</p>'
               '<p class="muted">Saved phase and transition time belong to the shown rule revision. Current expression is a separate read of saved Sensor evidence, not a new alert decision. A recovery deadline is not proof of recovery or permission to alert; a fresh eligible dependent sample and evaluation are still required.</p>'
               '<div class="table-wrap"><table><tr><th>Dependent Sensor</th><th>Master Sensors</th><th>Failure rule</th><th>Scope</th><th>Recovery wait</th><th>Saved phase / current expression</th><th>Actions</th></tr>',
               ''.join(rows) or ('<tr><td colspan=7>No matching direct rules.</td></tr>' if selected_uuid or invalid_filter else '<tr><td colspan=7>No explicit Sensor rules.</td></tr>'), '</table></div>']
        if can_edit:
            selected = (q.get('sensor_child') or [''])[0]
            rule = service.get(selected) if selected else None
            out.append(f'<form method=post action="/sensor-dependency-save">{self._csrf_field()}'
                       f'<input type=hidden name=revision value="{esc(rule["revision"] if rule else "")}">'
                       '<label>Dependent Sensor UUID</label>'
                       f'<input name=child_id required maxlength=64 value="{esc(rule["child_id"] if rule else "")}"{" readonly" if rule else ""}>'
                       '<label>Master Sensor UUIDs (one per line; 1–8)</label>'
                       f'<textarea name=masters required maxlength=520 rows=4>{esc(chr(10).join(rule["masters"]) if rule else "")}</textarea>'
                       '<label>Failure rule</label><select name=mode>'
                       f'<option value=AND{" selected" if not rule or rule["mode"]=="AND" else ""}>AND — all Down</option>'
                       f'<option value=OR{" selected" if rule and rule["mode"]=="OR" else ""}>OR — any Down</option></select>'
                       '<label>Recovery wait (seconds; fresh dependent sample required)</label>'
                       f'<input name=recovery_seconds type=number min=0 max=3600 required value="{rule["recovery_seconds"] if rule else 60}">'
                       '<button>Save Sensor dependency</button></form>')
        import json
        from datetime import datetime
        out.append('<h3>Observed dependency phase transitions (latest 100)</h3><p>Evaluation timestamps, not proof of continuous suppression or SLA exclusions. Older policy edits and removals remain in the audit log.</p><table><tr><th>Evaluated (UTC)</th><th>Sensor UUID</th><th>Transition</th><th>Rule revision</th></tr>')
        for event in self.manager.db.conn.execute("SELECT target,detail FROM audit WHERE action='sensor_dependency_phase' ORDER BY id DESC LIMIT 100").fetchall():
            try:
                value=json.loads(event['detail'])
                stamp=datetime.fromtimestamp(value['evaluated_at'],UTC).isoformat()
                out.append(f'<tr><td>{esc(stamp)}</td><td>{esc(event["target"])}</td><td>{esc(value["from"])} → {esc(value["to"])}</td><td>{esc(value["revision"])}</td></tr>')
            except (ValueError,TypeError,KeyError,OverflowError,OSError):
                out.append('<tr><td colspan=4>Unreadable historical transition</td></tr>')
        out.append('</table>')
        # Bounded passive lookup; UUID entry also permits rules for sensors
        # beyond the first page, without requiring an unbounded option list.
        device = (q.get('sensor_device') or [''])[0]
        out.append('<h3>Sensor UUID lookup</h3><form method=get action="/dependencies">'
                   f'<label>Exact device name (optional)</label><input name=sensor_device value="{esc(device)}">'
                   '<button>Find Sensors</button></form><p class="muted">First 500 matching Sensors; filter by device for additional entries.</p><div class="table-wrap"><table><tr><th>Sensor</th><th>UUID</th></tr>')
        for item in self.manager.channels.list(device=device or None, limit=500):
            out.append(f'<tr><td>{esc(item["device"])} · {esc(item["sensor_type"])} · {esc(item["resource"])}</td><td><code>{esc(item["id"])}</code> '
                       f'<a href="/dependencies?sensor_rule_uuid={_q(item["id"])}#sensor-dependency">Find direct rules</a></td></tr>')
        out.append('</table></div></div>')
        return ''.join(out)

    def _do_sensor_dependency(self, form, sess, remove=False):
        if not _can(sess['role'], 'manage_dependencies'):
            return self._send('forbidden', 403, 'text/plain')
        def val(key):
            return (form.get(key) or [''])[0]
        try:
            if remove:
                self.manager.sensor_dependencies.delete(val('child_id'), val('revision'), sess['username'])
            else:
                self.manager.sensor_dependencies.save(val('child_id'), val('masters').split(), val('mode'),
                    int(val('recovery_seconds')), val('revision'), sess['username'])
        except (ValueError, TypeError) as exc:
            return self._send(self._page('Dependencies', f'<div class="err">{html.escape(str(exc))}</div>', sess), 400)
        return self._redirect('/dependencies#sensor-dependency')
