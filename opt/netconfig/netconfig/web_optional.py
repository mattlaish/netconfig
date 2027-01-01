"""Operator controls for explicitly enabled extension services."""
from __future__ import annotations
import html
import json
import secrets
import math
import time
import re
from datetime import datetime, timezone
from urllib.parse import urlencode
from . import optional_features
from .device_templates import DeviceTemplates, PRESETS, validated_review_pack, decode_saved_template
from . import template_catalog


def e(value):
    return html.escape(str(value if value is not None else ""), quote=True)


def value(form, key):
    return (form.get(key) or [""])[0]


def template_snapshot_summary(data):
    """Display saved snapshot metadata only, not effective monitoring or validation."""
    tags = data.get("tags")
    if tags is None or tags == []:
        tag_html = '<span class="muted">None recorded</span>'
    elif isinstance(tags, list) and all(isinstance(tag, str) and tag.strip() for tag in tags):
        tag_html = '<ul>' + ''.join(f'<li>{e(tag)}</li>' for tag in tags) + '</ul>'
    else:
        tag_html = '<span class="muted">Unrecognized saved tags</span>'
    fields = []
    for key, label in (("monitor_ports", "Port settings"), ("monitor_urls", "URL settings"),
                       ("snmp_version", "SNMP settings")):
        saved = data.get(key)
        if isinstance(saved, str) and saved.strip():
            fields.append(label)
        elif saved is not None and not isinstance(saved, str):
            fields.append(label + " (unrecognized value)")
    if "ping_profile" in data:
        fields.append("Ping profile field recorded")
    if data.get("netflow") is True or type(data.get("netflow")) is int and data["netflow"] == 1:
        fields.append("Flow setting recorded as on")
    elif data.get("netflow") is not None and not (type(data["netflow"]) in (bool, int) and data["netflow"] == 0):
        fields.append("Flow setting (unrecognized value)")
    field_html = ('<ul>' + ''.join(f'<li>{e(label)}</li>' for label in fields) + '</ul>'
                  if fields else '<span class="muted">No listed fields recorded</span>')
    return tag_html, field_html


def review_pack_html(pack):
    if pack is None:
        return ''
    items = ''.join('<li>'+e(template_catalog.CAPABILITIES[key][0])+': '+
                    e(template_catalog.CAPABILITIES[key][1])+'</li>' for key in pack['selected'])
    return ('<div class="muted"><strong>Review-only '+e(pack['preset'].title())+' pack</strong>'
            '<p>Family selection valid; device compatibility Unknown. Not configured or enabled.</p><ul>'+items+'</ul></div>')


def saved_review_pack_html(data):
    try:
        return review_pack_html(validated_review_pack(data))
    except ValueError:
        return '<p>Invalid saved review pack; preview refused.</p>'


def review_catalog_html(csrf):
    body = ('<div class=panel><h2>Monitoring review packs</h2>'
            '<p>Select review items for a single family. All choices are planning metadata, not executable settings. '
            'No device, credential, endpoint, Sensor, alert or schedule is configured by saving a pack. '
            'Actual compatibility requires separate evidence and configuration review.</p>')
    for preset, keys in template_catalog.FAMILIES.items():
        body += ('<details><summary>'+e(preset.title())+'</summary><form method=post action="/device-template-action">'+csrf+
                 '<input type=hidden name=preset value="'+e(preset)+'">'
                 '<label>Template name<input name=name required maxlength=100></label>')
        for key in keys:
            label, note = template_catalog.CAPABILITIES[key]
            body += ('<label><input type=checkbox name=capability value="'+e(key)+'"> '+e(label)+'</label><p class="muted">'+e(note)+'</p>')
        body += '<button name=action value=review_preset>Save review pack (disabled starter)</button></form></details>'
    return body+'</div>'


def site_outage_history_html(sensors):
    """Expose actual linked detection evidence, independently of SLA seconds."""
    evidence=[(item,item['outage_evidence']) for item in sensors if 'outage_evidence' in item]
    total=sum(x['event_count'] for _,x in evidence)
    complete=sum(x['completed_count'] for _,x in evidence)
    groups=any('missing_evidence' in x for _,x in evidence)
    missing=sum(int(x['missing_evidence']) if 'missing_evidence' in x else x['missing_evidence_days'] for _,x in evidence)
    missing_unit='missing evidence groups' if groups else 'missing evidence partitions'
    body=(f'<h3>Linked Site outage evidence</h3><p>{total} observed chains; {complete} linked detection/recovery; '
          f'{total-complete} censored; {missing} {missing_unit}. Detection estimates are not physical outage time '
          'or an SLA exclusion. Legacy archives and unsupported scope are not reconstructed. Maximum 200 rows shown.</p>'
          '<table><tr><th>Sensor / event ID</th><th>Failure detected UTC</th><th>First / last Down UTC</th>'
          '<th>Recovery observed UTC</th><th>Boundary / detection seconds</th></tr>')
    def stamp(v):
        return 'Unknown' if v is None else datetime.fromtimestamp(v,timezone.utc).isoformat(timespec='microseconds')
    shown=0
    for item,result in evidence:
        for event in result['events']:
            if shown>=200:
                break
            label=' · '.join(item[k] for k in ('device','sensor_type','resource'))
            label+=' · '+(event['event_id'] or 'Unknown origin')
            duration=event['detection_seconds']
            body+=f'<tr><td>{e(label)}</td><td>{e(stamp(event["failure_observed_at"]))}</td><td>{e(stamp(event["first_down_at"]))} / {e(stamp(event["last_down_at"]))}</td><td>{e(stamp(event["recovery_observed_at"]))}</td><td>{e(event["boundary"])} · {e("Unknown" if duration is None else f"{duration:.3f}")}</td></tr>'
            shown+=1
    return body+'</table>'+ (f'<p>Showing {shown} of {total} chains (truncated).</p>' if shown<total else '')


class WebOptionalMixin:
    def _optional_allowed(self, sess, feature):
        if sess["role"] != "admin":
            self._send(self._page("Not permitted", "<p>Only administrators can manage this feature.</p>", sess), 403)
            return False
        if not optional_features.enabled(self.manager, feature):
            self._send(self._page(optional_features.LABELS[feature],
                '<p>This feature is off. Enable it in <a href="/settings?section=features">Settings → Features</a>.</p>', sess), 403)
            return False
        return True

    def _template_classification_field(self):
        groups = self.manager.db.conn.execute('SELECT name FROM groups ORDER BY name').fetchall()
        choices = ''.join(f'<option value="{e(g["name"])}">{e(g["name"])}</option>' for g in groups)
        return ('<label>Optional existing classification group (disabled snapshots only)</label>'
                '<select name=classification_group><option value="">No group</option>'+choices+'</select>'
                '<p>When a group is selected, new devices remain disabled. Classification only; no selected policy parent or Site assignment.</p>')

    def _templates_page(self, sess, flash=None, preview=None, status=200):
        if not self._optional_allowed(sess, "device_templates"):
            return
        service = DeviceTemplates(self.manager)
        items = service.all()
        opts = "".join(f'<option value="{e(d["name"])}">{e(d["name"])}</option>' for d in self.manager.inv.all())
        rows = ""
        usable = []
        for item in items:
            try:
                data = decode_saved_template(item["data"])
            except ValueError:
                rows += (f'<tr><td>{e(item["name"])}</td><td colspan=6>Invalid saved template; preview refused. '
                         'Record retained for recovery.</td></tr>')
                continue
            usable.append(item)
            from .web_template_policy_draft import button as draft_button
            draft_link = (draft_button(item, self._csrf_field())
                          if validated_review_pack(data) is not None else '')
            summary = json.dumps(data, ensure_ascii=False, indent=2)
            tag_html, field_html = template_snapshot_summary(data)
            rows += (f'<tr><td>{e(item["name"])}</td><td>{e(data.get("device_type"))}</td>'
                     f'<td>{e(data.get("platform"))}</td><td>{tag_html}</td><td>{field_html}{saved_review_pack_html(data)}</td>'
                     '<td><details><summary>Setup details</summary>'
                     f'<pre>{e(summary)}</pre></details></td><td>'
                     f'<form method=post action="/device-template-action">{self._csrf_field()}'
                     f'<input type=hidden name=name value="{e(item["name"])}">'
                     f'<input type=hidden name=revision value="{e(item["revision"])}">'
                     '<button class=ghost name=action value=delete>Delete template</button></form>'+draft_link+'</td></tr>')
        body = ('<div class=panel><h2>Save a setup template</h2><p>Copy the settings of an existing device. '
                'Passwords stay in the vault. Addresses matching the original device become {host} in application URLs. '
                'Other URLs stay fixed. Existing devices never inherit later template changes.</p>'
                f'<form method=post action="/device-template-action">{self._csrf_field()}'
                '<label>Template name</label><input name=name required maxlength=100>'
                f'<label>Copy setup from</label><select name=device>{opts}</select>'
                '<label><input type=checkbox name=include_ping value=1> Include saved Ping settings (disabled on all new devices)</label>'
                '<button name=action value=save>Save template</button></form></div>'
                '<div class=panel><h2>Saved templates</h2>'
                '<p>Snapshot contents only: saved tags and selected monitoring fields, not effective policy, '
                'validation, enabled checks or running Sensors. Review the full setup before adding devices.</p>'
                '<table><tr><th>Name</th><th>Type</th><th>Platform</th><th>Saved tags</th>'
                f'<th>Saved monitoring fields</th><th>Settings</th><th></th></tr>{rows or "<tr><td colspan=7 class=muted>No saved templates</td></tr>"}</table></div>')
        preset_opts=''.join(f'<option value="{e(key)}">{e(key.title())}</option>' for key in PRESETS)
        from .web_local_policy_drafts import list_button
        body += list_button(self._csrf_field())
        body += (f'<div class=panel><h2>Credential-free starter preset</h2><p>Creates only a setup snapshot. New devices remain disabled until separately configured and enabled.</p><form method=post action="/device-template-action">{self._csrf_field()}'
                 f'<label>Preset</label><select name=preset>{preset_opts}</select><label>Template name</label><input name=name required maxlength=100><button name=action value=preset>Save starter preset</button></form></div>')
        body += review_catalog_html(self._csrf_field())
        if usable:
            opts = "".join(f'<option value="{e(item["name"])}">{e(item["name"])}</option>' for item in usable)
            body += ('<div class=panel><h2>Add devices with a template</h2>'
                     f'<form method=post action="/device-template-action">{self._csrf_field()}'
                     f'<label>Template</label><select name=name>{opts}</select>'
                     '<label>Device names and addresses (up to 100)</label>'
                     '<textarea name=devices rows=6 required placeholder="name,host&#10;Switch A,192.0.2.10"></textarea>'
                     '<p>Only new devices are added. Review the setup before confirming.</p>'+self._template_classification_field()+
                     '<button name=action value=preview>Preview devices</button></form></div>')
        if preview:
            token = secrets.token_urlsafe(24)
            sess["template_preview"] = {"token": token, "preview": preview}
            rows = "".join('<tr><td>' + e(r["values"]["name"]) + '</td><td>' + e(r["values"]["host"]) +
                '</td><td>' + e("; ".join(r["errors"] + r["warnings"]) or "Ready") +
                '</td><td><details><summary>Review setup</summary><pre>' + e(json.dumps(dict(r["values"],**({"ping_profile":r["ping_profile"]} if "ping_profile" in r else {})),indent=2)) +
                '</pre></details></td></tr>' for r in preview["rows"])
            disabled = " disabled" if any(r["errors"] for r in preview["rows"]) else ""
            classification = preview.get('classification')
            scope = ('<p>Classification group: <strong>'+e(classification['name'])+'</strong>; '
                     +e(classification['member_count'])+' existing memberships retained; new devices disabled. '
                     'No selected policy parent or Site assignment.</p>') if classification else ''
            if preview.get('discovery_run_id'):
                scope += '<p>Reviewed discovery: '+e(preview['discovery_run_id'])+'; evidence and freshness rechecked on confirmation.</p>'
            body += ('<div class=panel id=preview><h2>Review new devices</h2>'+scope+review_pack_html(preview.get('review_pack'))+'<table>'
                     f'<tr><th>Name</th><th>Address</th><th>Validation</th><th>Settings</th></tr>{rows}</table>'
                     f'<form method=post action="/device-template-action">{self._csrf_field()}'
                     f'<input type=hidden name=preview_token value="{e(token)}">'
                     f'<button name=action value=apply{disabled}>Add these devices</button></form></div>')
        return self._send(self._page("Device setup templates", body, sess, flash=flash), status)

    def _template_action(self, form, sess):
        if not self._optional_allowed(sess, "device_templates"):
            return
        action = value(form, "action")
        if action in ('resource_assoc_open','resource_assoc_preview','resource_assoc_confirm','resource_assoc_cancel'):
            from .web_local_resource_associations import page
            return page(self, sess, form)
        if action in ('persistent_draft_list', 'persistent_draft_open', 'persistent_draft_save',
                      'persistent_draft_restore', 'persistent_draft_compare'):
            from .web_local_policy_drafts import page
            return page(self, sess, form)
        if action in ('draft_open', 'draft_review'):
            from .web_template_policy_draft import page
            return page(self, sess, form)
        service = DeviceTemplates(self.manager)
        try:
            if action == "save":
                service.save_from_device(value(form,"name"), value(form,"device"), sess["username"],include_ping=value(form,'include_ping')=='1')
                message = "Template saved. Existing devices kept their settings."
            elif action == "preset":
                service.save_preset(value(form,"name"),value(form,"preset"),sess["username"])
                message = "Disabled credential-free starter preset saved."
            elif action == "review_preset":
                if (set(form) != {'csrf','action','name','preset','capability'} or
                        any(len(form.get(k, [])) != 1 for k in ('csrf','action','name','preset'))):
                    raise ValueError('Choose a single family and explicit review items.')
                service.save_preset(value(form, 'name'), value(form, 'preset'), sess['username'],
                                    capabilities=form['capability'])
                message = "Disabled credential-free review pack saved. No monitoring configured."
            elif action == "delete":
                service.delete(value(form,"name"), value(form,"revision"), sess["username"])
                message = "Template deleted. Existing devices kept their settings."
            elif action == "preview":
                return self._templates_page(sess, preview=service.preview(value(form,"name"),value(form,"devices"),classification_group=value(form,"classification_group")))
            elif action == "apply":
                pending = sess.pop("template_preview", None)
                if not pending or not secrets.compare_digest(pending["token"], value(form,"preview_token")):
                    raise ValueError("Preview the devices again before adding them.")
                result = service.apply(pending["preview"], sess["username"])
                message = f'{len(result["saved"])} device(s) added; {len(result["failed"])} need review.'
                if result["failed"]:
                    message += " Creation not confirmed: " + ", ".join(result["failed"])
            else:
                raise ValueError("Choose a template action.")
        except ValueError as exc:
            return self._templates_page(sess, flash=str(exc), status=400)
        return self._templates_page(sess, flash=message)


    def _discovery_page(self, sess, flash=None, preview=None, status=200):
        if not self._optional_allowed(sess, "discovery_enrollment"):
            return
        from . import manual_discovery as discovery
        from . import discovery_ranges
        from .web import _can
        admin=_can(sess['role'],'settings')
        now=time.time()

        def range_state(r):
            if r['revoked_ts']:
                return 'revoked by '+e(r['revoked_by'] or '')
            if r['expires_ts']<=now:
                return 'expired'
            return 'active until '+time.strftime('%Y-%m-%d',time.gmtime(r['expires_ts']))
        rows=''.join(
            '<tr><td>'+e(r['name'])+'</td><td><code>'+e(r['cidr'])+'</code></td><td>'+(e(', '.join(r['excludes'])) or '—')+'</td>'
            f'<td>{r["max_hosts"]} hosts · {r["rate"]}/s · {r["parallelism"]} in flight</td>'
            '<td>'+range_state(r)+'</td><td class=muted>'+e(r['approved_by'])+': '+e(r['reason'])+'</td>'
            + (f'<td><form method=post action="/discovery-action" style="margin:0">{self._csrf_field()}'
               f'<input type=hidden name=range value="{r["id"]}"><button class="btn ghost" name=action value=revoke-range>Revoke</button></form></td>'
               if admin and not r['revoked_ts'] and r['expires_ts']>now else ('<td></td>' if admin else ''))
            + '</tr>' for r in discovery_ranges.listing(self.manager))
        body = ('<div class=panel><h2>Approved discovery ranges</h2><p class=muted>Scans inside an approved range may cover up to '
                'its hosts-per-run limit at its probe rate and parallelism, and run in the background. Addresses excluded by '
                'any active range are never probed. Ranges do not overlap and are never widened by a scan.</p>'
                '<table><tr><th>Name</th><th>Prefix</th><th>Never probe</th><th>Limits</th><th>State</th><th>Approval</th>'
                + ('<th></th>' if admin else '') + '</tr>'
                + (rows or f'<tr><td colspan={7 if admin else 6} class=muted>No approved ranges; only ad hoc discovery of up to 16 addresses is possible.</td></tr>')
                + '</table>')
        if admin:
            body += (f'<form method=post action="/discovery-action">{self._csrf_field()}'
                     '<div class=row><div><label>Name</label><input name=name required maxlength=64></div>'
                     '<div><label>IPv4 prefix (/20 or longer)</label><input name=cidr required maxlength=18 placeholder="10.20.0.0/24"></div>'
                     '<div><label>Valid for (days, 1–365)</label><input name=days type=number min=1 max=365 value=30 required></div></div>'
                     '<div class=row><div><label>Hosts per run (1–256)</label><input name=max_hosts type=number min=1 max=256 value=64 required></div>'
                     '<div><label>Probe starts per second (1–20)</label><input name=rate type=number min=1 max=20 value=4 required></div>'
                     '<div><label>Probes in flight (1–8)</label><input name=parallelism type=number min=1 max=8 value=2 required></div></div>'
                     '<label>Never probe (IPv4 addresses or prefixes inside the range, one per line)</label><textarea name=excludes maxlength=1024></textarea>'
                     '<label>Reason</label><input name=reason required maxlength=300>'
                     '<button name=action value=approve-range>Approve range</button></form>')
            active_ranges=discovery_ranges.active(self.manager)
            if active_ranges:
                sched=self.manager.settings.get('discovery_rescan_intervals') or {}
                on=self.manager.settings.get('discovery_rescan_enabled') is True
                rows_h=''.join(
                    f'<div><label>{e(r["name"])} <code>{e(r["cidr"])}</code> — rescan every (hours, 0 = manual)</label>'
                    f'<input name="rescan_{r["id"]}" type=number min=0 max=720 value="{e(str(sched.get(str(r["id"]), sched.get(r["id"], 0)) or 0))}"></div>'
                    for r in active_ranges)
                body += (f'<h3>Scheduled rescans</h3><form method=post action="/discovery-action">{self._csrf_field()}'
                         '<p class=muted>When on, the controller starts at most one due range scan every five minutes, within '
                         "the range's own limits. New and disappeared addresses appear in the review queue; nothing is enrolled.</p>"
                         f'<label><input type=checkbox name=rescan_enabled value=1{" checked" if on else ""}> Run scheduled rescans</label>'
                         + rows_h + '<button name=action value=rescan-settings>Save schedule</button></form>')
        body += '</div>'
        pq = discovery.pending_queue(self.manager, now)
        if pq['items'] or pq['pending_runs']:
            qrows = ''.join(
                '<tr><td><code>' + e(it['scope_key']) + '</code></td>'
                + '<td>' + (', '.join(e(h) for h in it['new']) or '—') + '</td>'
                + '<td>' + (', '.join(e(h) for h in it['disappeared']) or '—') + '</td>'
                + '<td class=muted>' + e(it['latest_run_id'][:8]) + ' (' + e(it['latest_state']) + ')</td></tr>'
                for it in pq['items']
            )
            body += (
                '<div class=panel><h2>Pending discovery review queue</h2>'
                f'<p class=muted>{pq["pending_runs"]} pending/reviewed run(s)'
                + (f' ({pq["stale_runs"]} expired)' if pq['stale_runs'] else '')
                + f' · {pq["new_count"]} newly appeared · {pq["disappeared_count"]} disappeared since prior scan. '
                  'No reply is not proof of absence; nothing is enrolled or removed automatically.</p>'
                + ('<table><tr><th>Scope</th><th>Newly appeared</th><th>Disappeared</th><th>Latest run</th></tr>' + qrows + '</table>'
                   if qrows else '')
                + '</div>'
            )
        body += ('<div class=panel><h2>Manual IPv4 discovery</h2><p>Approve literal unicast scope and exclusions first. '
                 'Outside an approved range: at most 16 destinations. One packet per host, no automatic device enrollment. '
                 'No reply is not proof of absence.</p>'
                f'<form method=post action="/discovery-action">{self._csrf_field()}'
                '<label>Approved IPv4 addresses or CIDRs (one per line)</label><textarea name=scopes required maxlength=1024></textarea>'
                '<label>Excluded IPv4 addresses or CIDRs</label><textarea name=excludes maxlength=1024></textarea>'
                '<button name=action value=preview>Preview exact destinations</button></form></div>')
        if preview:
            token=secrets.token_urlsafe(24)
            sess['discovery_preview']={'token':token,'plan':preview,'created':time.time()}
            within=preview.get('range')
            limits=(f"<p class=muted>Inside approved range {e(within['name'])} ({e(within['cidr'])}): {len(preview['hosts'])} hosts, "
                    f"{preview['parallelism']} in flight, at most {preview['run_seconds']} s; runs in the background.</p>" if within else '')
            body += ('<div class=panel><h2>Review exact destinations</h2>'+limits+'<p>'+e(', '.join(preview['hosts']))+'</p>'
                     f'<form method=post action="/discovery-action">{self._csrf_field()}'
                     f'<input type=hidden name=token value="{e(token)}"><button name=action value=scan>Run reviewed discovery</button></form></div>')
        for run in discovery.runs(self.manager):
            progress=f" — {len(run['results'])} of {len(run['plan']['hosts'])} addresses so far; reload to update" if run['state']=='RUNNING' else ''
            elig_hosts=discovery.eligible_hosts(run,now)
            status_labels={'eligible':('b-ok','eligible'),'already_managed':('b-dim','already managed'),
                           'conflict':('b-bad','conflict'),'expired':('b-chg','expired'),
                           'no_evidence':('b-dim','no evidence')}
            body += ('<div class=panel><h2>Discovery '+e(run['id'])+'</h2><p>'+e(run['state'])+progress
                     +f' · <span class=muted>{len(elig_hosts)} eligible for reviewed enrollment</span></p>'
                     '<table><tr><th>Address</th><th>Observation</th><th>Enrollment status</th><th>Saved identity hints</th></tr>')
            for result in run['results']:
                c_state=discovery.candidate_status(result,now)
                badge_cls,badge_txt=status_labels.get(c_state,('b-dim',c_state))
                body += ('<tr><td>'+e(result['host'])+'</td><td>'+e(result['state'])+'</td>'
                         f'<td><span class="badge {badge_cls}">{e(badge_txt)}</span></td>'
                         '<td><pre>'+e(json.dumps(result['hints'],indent=2))+'</pre></td></tr>')
            body += '</table>'
            if run['state']=='PENDING_REVIEW':
                body += (f'<form method=post action="/discovery-action">{self._csrf_field()}'
                         f'<input type=hidden name=run value="{e(run["id"])}"><button name=action value=review>Mark reviewed (no enrollment)</button></form>')
            if run['state'] in ('PENDING_REVIEW','REVIEWED'):
                body += (f'<form method=post action="/discovery-action">{self._csrf_field()}'
                         f'<input type=hidden name=run value="{e(run["id"])}"><label>Dismissal reason</label><input name=reason required maxlength=512><button name=action value=dismiss>Dismiss without enrollment</button></form>')
            if run['state']=='REVIEWED' and optional_features.enabled(self.manager,'device_templates'):
                def _template_enabled_flag(tpl):
                    try:
                        return json.loads(tpl.get('data') or '{}').get('enabled') is True
                    except (TypeError, ValueError):
                        return False
                choices=''.join(
                    f'<option value="{e(t["name"])}">{e(t["name"])}'
                    + (' (enabled — starts polling)' if _template_enabled_flag(t) else ' (disabled)')
                    + '</option>' for t in DeviceTemplates(self.manager).all())
                if choices:
                    prefill='\n'.join(f'disc-{h.replace(".","-")},{h}' for h in elig_hosts)
                    body += (f'<form method=post action="/discovery-action">{self._csrf_field()}'
                             f'<input type=hidden name=run value="{e(run["id"])}"><label>Setup template</label><select name=name>{choices}</select>'
                             '<label>Reviewed candidates (name,host CSV; only positive unconflicted literal addresses)</label>'
                             f'<textarea name=devices required maxlength=4096>{e(prefill)}</textarea>'
                             +self._template_classification_field()+'<button name=action value=template>Preview candidate enrollment</button></form>')
            body += '</div>'
        return self._send(self._page('Manual discovery',body,sess,flash=flash),status)

    def _discovery_action(self, form, sess):
        if not self._optional_allowed(sess,'discovery_enrollment'):
            return
        from . import manual_discovery as discovery
        try:
            action=value(form,'action')
            if action=='preview':
                def lines(key):
                    raw=value(form,key)
                    if len(raw)>1024:
                        raise ValueError('Discovery scope is too large.')
                    return [v.strip() for v in raw.splitlines() if v.strip()]
                return self._discovery_page(sess,preview=discovery.plan_for(self.manager,lines('scopes'),lines('excludes')))
            if action=='scan':
                pending=sess.pop('discovery_preview',None)
                if not pending or not 0<=time.time()-pending['created']<=600 or not secrets.compare_digest(pending['token'],value(form,'token')):
                    raise ValueError('Preview the exact scope again before discovery.')
                background=bool(pending['plan'].get('range'))
                ident=discovery.scan(self.manager,pending['plan'],sess['username'],background=background)
                return self._discovery_page(sess,flash=('Discovery started in the background: ' if background else 'Discovery recorded: ')+ident)
            if action=='rescan-settings':
                from . import discovery_ranges
                from .web import _can
                from .config import save_settings
                if not _can(sess['role'],'settings'):
                    return self._send(self._page('Manual discovery','<div class="err">Admin only.</div>',sess),403)
                intervals={}
                for r in discovery_ranges.active(self.manager):
                    raw=value(form,f'rescan_{r["id"]}').strip() or '0'
                    if not raw.isdigit() or int(raw)>720:
                        raise ValueError('Rescan hours must be a whole number from 0 to 720.')
                    if int(raw):
                        intervals[str(r['id'])]=int(raw)
                enabled=bool(form.get('rescan_enabled'))
                settings=dict(self.manager.settings)
                settings.update(discovery_rescan_enabled=enabled,discovery_rescan_intervals=intervals)
                save_settings(self.manager.paths,settings)
                self.manager.settings.update(discovery_rescan_enabled=enabled,discovery_rescan_intervals=intervals)
                self.manager.db.audit(sess['username'],'discovery_rescan_schedule','',json.dumps({'enabled':enabled,'intervals':intervals}))
                return self._discovery_page(sess,flash='Rescan schedule saved'+(' and on.' if enabled else ' (off).'))
            if action in ('approve-range','revoke-range'):
                from . import discovery_ranges
                from .web import _can
                if not _can(sess['role'],'settings'):
                    return self._send(self._page('Manual discovery','<div class="err">Admin only.</div>',sess),403)
                if action=='revoke-range':
                    name=discovery_ranges.revoke(self.manager,sess['username'],int(value(form,'range') or 0))
                    return self._discovery_page(sess,flash=f'Range {name} revoked; a running scan inside it stops at its next probe.')
                raw=value(form,'excludes')
                if len(raw)>1024:
                    raise ValueError('Too many exclusions.')
                discovery_ranges.approve(self.manager,sess['username'],name=value(form,'name'),cidr=value(form,'cidr'),
                                         excludes=[v.strip() for v in raw.splitlines() if v.strip()],
                                         max_hosts=value(form,'max_hosts'),rate=value(form,'rate'),
                                         parallelism=value(form,'parallelism'),days=value(form,'days'),reason=value(form,'reason'))
                return self._discovery_page(sess,flash=f"Range {value(form,'name')} approved.")
            if action=='review':
                discovery.review(self.manager,value(form,'run'),sess['username'])
                return self._discovery_page(sess,flash='Review recorded; inventory unchanged.')
            if action=='dismiss':
                discovery.dismiss(self.manager,value(form,'run'),value(form,'reason'),sess['username'])
                return self._discovery_page(sess,flash='Discovery dismissed; original evidence retained and enrollment refused.')
            if action=='template':
                preview=DeviceTemplates(self.manager).preview(value(form,'name'),value(form,'devices'),
                    classification_group=value(form,'classification_group'),discovery_run_id=value(form,'run'))
                return self._templates_page(sess,preview=preview)
            raise ValueError('Unknown discovery action.')
        except ValueError as exc:
            return self._discovery_page(sess,flash=str(exc),status=400)

    def _sites_page(self,sess,flash=None,setup=None,status=200):
        if not self._optional_allowed(sess,"site_collectors"):
            return
        from .site_collectors import Sites
        sites=Sites(self.manager).all()
        from .web_group_view import site_members, site_unassigned
        rows=""
        for site in sites:
            history_link = ('<br><a href="/site-snmp-history?'+e(urlencode({"site":site["site"]}))+'">SNMP topology history</a>'
                            if optional_features.enabled(self.manager,"site_snmp") else "")
            if optional_features.enabled(self.manager,"availability_reports"):
                history_link += '<br><a href="/site-availability?'+e(urlencode({'site':site['site']}))+'">Site availability</a>'
            from .workspaces import enabled as workspace_enabled
            if workspace_enabled(self.manager.settings,'alerts'):
                history_link += '<br><a href="/notification-pause?'+e(urlencode({'scope':'site','target':site['site']}))+'">Notification-only pause</a>'
            rows+=(f'<tr><td>{e(site["label"])} ({e(site["site"])}){history_link}</td><td>{e(site["status"])}</td>'
                   f'<td>{site_members(site["devices"])}</td><td>{site["dropped"]}</td><td>'
                   f'<form method=post action="/site-action">{self._csrf_field()}'
                   f'<input type=hidden name=site value="{e(site["site"])}">'
                   f'<button name=action value={"pause" if site["enabled"] else "resume"}>'
                   f'{"Pause" if site["enabled"] else "Resume"}</button>'
                   '<button class=ghost name=action value=release>Return checks to this server</button></form></td></tr>')
        from . import site_stop_checks as site_stop
        stop_controls=''
        if site_stop.central(self.manager):
            stop_controls='<div class=panel><h2>Site Stop-check (paired collectors)</h2><p>Withhold all new read-only check work for the reviewed pairing. The collector reports whether its tracked workers drained; this is not physical stop proof or SLA exclusion. Existing lease work may continue until the collector contacts this server. Existing Site disable/return operations remain separate.</p>'
            for site in sites:
                holds=site_stop.history(self.manager,site['site'])
                current=next((h for h in holds if h['state'] in ('WAITING_CONFIRMATION','DRAIN_REPORTED')),None)
                stop_controls+=f'<h3>{e(site["label"])} · {e(site["site"])}</h3>'
                if current:
                    stop_controls+=(f'<p>Stop-check: {e(current["state"])} · Reason: {e(current["reason"])} · End (epoch seconds): {current["end_ts"]:.3f}</p>'
                        f'<form method=post action="/site-action">{self._csrf_field()}<input type=hidden name=site value="{e(site["site"])}"><input type=hidden name=hold value="{e(current["id"])}"><button name=action value=stop-resume>Resume check assignment</button></form>')
                elif site['enabled'] and site['instance']:
                    stop_controls+=(f'<form method=post action="/site-action">{self._csrf_field()}<input type=hidden name=site value="{e(site["site"])}">'
                        '<label>Duration</label><select name=minutes><option value=5>5 minutes</option><option value=60>60 minutes</option><option value=1440>24 hours</option></select>'
                        '<label>Reason</label><input name=reason required maxlength=500><button name=action value=stop-preview>Review Site Stop-check</button></form>')
                else:
                    stop_controls+='<p>Enabled and paired Site required.</p>'
                if holds:
                    stop_controls+='<table><tr><th>Request / end (epoch seconds)</th><th>State</th><th>Reason / actor</th><th>First / last drain receipt (epoch seconds), count</th></tr>'
                    for h in holds:
                        stop_controls+=f'<tr><td>{h["start_ts"]:.3f} / {h["end_ts"]:.3f}</td><td>{e(h["state"])}</td><td>{e(h["reason"])} · {e(h["actor"])}</td><td>{e(h["first_confirmed_at"] if h["first_confirmed_at"] is not None else "—")} / {e(h["confirmed_at"] if h["confirmed_at"] is not None else "—")} · {h["receipt_count"]}</td></tr>'
                    stop_controls+='</table>'
            stop_controls+='</div>'
        ping_enabled = optional_features.enabled(self.manager, "icmp_checks")
        inventory = self.manager.inv.all()
        choices="".join(
            f'<label><input type=checkbox name=devices value="{e(d["name"])}"> {e(d["name"])}</label>'
            for d in inventory
            if d.get("monitor_ports") or "application" in (d.get("device_type") or "")
            or (ping_enabled and self.manager.ping.config(d["name"])["enabled"])
            or (optional_features.enabled(self.manager, "site_snmp") and d.get("snmp_version") in {"v2c", "v3"} and d.get("snmp_ref"))
        )
        body=('<div class=panel><h2>Site checks</h2>'
              '<p>Sites check TCP/UDP ports, HTTP/TLS endpoints and, when ICMP Ping is also enabled, IPv4/IPv6 Ping. '
              'SNMP can run on the assigned site when Site SNMP collection is enabled, using explicit Vault credentials and HTTPS. Route history is limited to negotiated SQLite collectors and a bounded SNMP view; named VRF labels require an explicit authenticated SNMPv3 context mapping. SSH remains central. '
              'Each device belongs to one site. A lost site connection is shown separately from a device outage.</p>'
              '<p>The collector sends results over HTTPS. It keeps at most 10,000 pending checks in a local database capped at '
              '100 MiB. Checks pause if the controller cannot renew access for 120 seconds. Replayed history keeps its original time.</p>'
              f'<table><tr><th>Site</th><th>Connection</th><th>Devices</th><th>Checks not saved</th><th></th></tr>{rows}</table>'
              + site_unassigned(sites, [d["name"] for d in inventory]) + '</div>'
              '<p><a href="/groups">Groups (separate classification and policy view)</a></p>'
              '<div class=panel><h2>Set up or replace a collector</h2>'
              '<p>Replacing a site rotates its token and requires a new collector setup and spool. '
              'Keep the old spool if you need to review unsent results.</p>'
              f'<form method=post action="/site-action">{self._csrf_field()}'
              '<label>Site ID</label><input name=site required pattern="[A-Za-z0-9_-]{1,64}">'
              '<label>Site name</label><input name=label maxlength=100>'
              '<label>Controller HTTPS base address</label><input name=controller required placeholder="https://netconfig.example">'
              f'<fieldset><legend>Devices checked here (up to 100 devices / 500 checks)</legend>{choices}</fieldset>'
              '<button name=action value=setup>Create collector setup</button></form></div>')
        body+=stop_controls
        if ping_enabled:
            grants=self.manager.db.conn.execute("SELECT site,sensor_id,generation,owner_scope FROM ping_observer_grants ORDER BY site,sensor_id LIMIT 100").fetchall()
            samples=self.manager.db.conn.execute("SELECT * FROM ping_observer_samples WHERE observed_at>=? ORDER BY observed_at DESC,sample_id DESC LIMIT 100",(time.time()-7*86400,)).fetchall()
            options="".join(f'<option value="{e(x["site"])}">{e(x["site"])}</option>' for x in sites if x["enabled"])
            sensors="".join(f'<option value="{e(x["id"])}">{e(x["device"])} — {e(x["id"])}</option>' for x in self.manager.channels.list(limit=500) if x["sensor_type"]=="network.ping")
            body+=('<div class=panel><h2>Independent Ping observers (history only)</h2>'
                   '<p>Explicit grants for existing paired sites; never change canonical health or alert ownership. HTTPS and negotiated observer capability required. Re-enroll after pairing, target, profile or owner changes. Up to 20 grants per site, 100 total; history capped at 2,048 samples per site and seven days.</p>'
                   f'<form method=post action="/site-action">{self._csrf_field()}<label>Observer site</label><select name=site required>{options}</select><label>Existing Ping Sensor UUID</label><select name=sensor_id required>{sensors}</select><button name=action value=ping-observer-grant>Grant / replace</button></form>'
                   '<table><tr><th>Site</th><th>Sensor UUID</th><th>Pinned owner</th><th>Pairing generation</th><th>Action</th></tr>')
            for g in grants:
                body+=(f'<tr><td>{e(g["site"])}</td><td>{e(g["sensor_id"])}</td><td>{e(g["owner_scope"])}</td><td>{e(g["generation"])}</td><td><form method=post action="/site-action">{self._csrf_field()}<input type=hidden name=site value="{e(g["site"])}"><input type=hidden name=sensor_id value="{e(g["sensor_id"])}"><button name=action value=ping-observer-revoke>Revoke</button></form></td></tr>')
            body+='</table><h3>Recent non-authoritative observations</h3><table><tr><th>Site</th><th>Device / Sensor UUID</th><th>Time (epoch seconds)</th><th>Status</th><th>RTT (ms) / loss (%)</th></tr>'
            for x in samples:
                v=json.loads(x["payload"])["values"]
                body+=f'<tr><td>{e(x["site"])}</td><td>{e(x["device"])} / {e(x["sensor_id"])}</td><td>{e(str(x["observed_at"]))}</td><td>{e(x["status"])}</td><td>{e(str(v["latency"]))} / {e(str(v["loss"]))}</td></tr>'
            body+='</table></div>'
        if setup:
            body+=('<div class=panel><h2>Save this collector setup now</h2>'
                   '<p>The access token is shown once. On the site host save this JSON as '
                   '<code>/etc/netconfig/site-agent.json</code>, owned by the service account with permissions 600. '
                   'Use the same NetConfig source/package version on that host.</p>'
                   f'<textarea readonly rows=12>{e(json.dumps(setup,indent=2))}</textarea>'
                   '<p>Start the supplied <code>netconfig-site.service</code> after setting up its service account and paths. '
                   'Do not run the Web service on the collector unless you also need it there.</p></div>')
        return self._send(self._page("Site collectors",body,sess,flash=flash),status,
                          headers=[("Cache-Control","no-store")])

    def _site_sla_contracts_page(self,q,sess):
        if not self._optional_allowed(sess,'site_collectors') or not self._optional_allowed(sess,'availability_reports'):
            return
        from .site_sla_contract_web import page
        return page(self,q,sess)

    def _site_sla_contracts_action(self,form,sess):
        if not self._optional_allowed(sess,'site_collectors') or not self._optional_allowed(sess,'availability_reports'):
            return
        from .site_sla_contract_web import action
        return action(self,form,sess)

    def _site_availability_page(self,q,sess):
        if not self._optional_allowed(sess,'site_collectors'):
            return
        from .site_availability import report
        site=value(q,'site')
        try:
            days=int(value(q,'days') or '1')
            if not 1<=days<=30:
                raise ValueError('Choose 1–30 days.')
            now=time.time()
            opening=value(q,'opening');closing=value(q,'closing')
            custom=value(q,'calendar')
            weekdays=value(q,'weekdays') or '1,2,3,4,5'
            holidays=value(q,'holidays');makeup=value(q,'makeup')
            zone=value(q,'zone') or 'Asia/Taipei'
            overnight=value(q,'overnight')
            if custom not in ('','1') or overnight not in ('','1'):
                raise ValueError('Invalid calendar selector.')
            calendar=dict(weekdays=weekdays,holidays=holidays,makeup=makeup,zone=zone,overnight=overnight=='1') if custom=='1' else None
            service_ids=value(q,'required_sensors')
            required=service_ids.split(',') if service_ids else []
            target_text=value(q,'report_target'); coverage_text=value(q,'report_coverage')
            report_target=float(target_text) if target_text else None
            report_coverage=float(coverage_text) if coverage_text else None
            from .history_rollup import summary_since
            result=report(self.manager,site,max(summary_since(now),now-days*86400),now,now=now,opening=opening or None,closing=closing or None,calendar=calendar,required_sensors=required,report_target=report_target,report_coverage=report_coverage)
        except ValueError as exc:
            return self._send(self._page('Site availability','<p class=err>'+e(exc)+'</p>',sess),400)
        def pct(x):
            return 'Unknown' if x is None else f'{x:.2f}%'
        body=f'<p><a href="/sites">Back to Sites</a></p><div class=panel><h2>{e(site)} · Site availability</h2><form method=get action="/site-availability"><input type=hidden name=site value="{e(site)}"><label>Past days (1–30, calendar retention)</label><input type=number min=1 max=30 name=days value="{days}"><label>Optional business hours (UTC+8 weekdays)</label><input type=time name=opening value="{e(opening)}"><input type=time name=closing value="{e(closing)}"><label><input type=checkbox name=calendar value=1 {"checked" if custom else ""}> Use explicit report calendar</label><label>Weekdays (1=Monday, 7=Sunday)</label><input name=weekdays maxlength=13 value="{e(weekdays)}"><label>Holiday dates (YYYY-MM-DD, comma separated)</label><input name=holidays maxlength=704 value="{e(holidays)}"><label>Make-up dates (YYYY-MM-DD, comma separated)</label><input name=makeup maxlength=704 value="{e(makeup)}"><label>IANA time zone</label><input name=zone maxlength=80 value="{e(zone)}"><label><input type=checkbox name=overnight value=1 {"checked" if overnight else ""}> Overnight shift</label><label>Required service Sensors (optional, comma-separated IDs from table, max 8)</label><input name=required_sensors maxlength=520 value="{e(service_ids)}"><label>Report availability target (%)</label><input type=number name=report_target min=0.01 max=100 step=any value="{e(target_text)}"><label>Minimum coverage (%)</label><input type=number name=report_coverage min=0.01 max=100 step=any value="{e(coverage_text)}"><button>Report</button></form>'
        body+='<p><a href="/site-sla-contracts?'+e(urlencode({'site':site}))+'">Saved Site SLA contracts and historical reports</a></p>'
        body+='<p>Current assigned enabled configured Ping/Service Sensors only; retained raw or immutable daily intervals matching current collector/roster identity. Unmaterialized configured Sensors count as Unknown. Old, replayed, missing or different authority evidence stays Unknown. No historical membership, independent maintenance/dependency exclusion or saved business calendars. Default business hours use UTC+8 weekdays. Explicit report calendar is user-selected, not historical policy; holidays close the whole local date, including overnight carry-in.</p>'
        body+=f'<p>Members: {result["member_count"]} · Represented: {result["represented_devices"]} · Without configured supported jobs: {result["excluded_members"]} · Configured Sensors: {result["expected_sensors"]} · Unmaterialized: {result["unmaterialized_sensors"]}</p><p>Availability: {e(pct(result["availability"]))} · Coverage: {e(pct(result["coverage"]))}</p>'
        body+='<p>'+e(' · '.join(k+': '+f'{v:.3f} sensor-s' for k,v in result['seconds'].items()))+'</p>'
        if result['report_target']:
            body+=f'<p>Selected Site sensor-time target: {e(result["report_target"]["status"])}</p>'
        if result['required_service']:
            svc=result['required_service']
            body+=f'<h3>Selected all-required service SLA</h3><p>All selected Sensors must be Up for service Up; any evidenced Down is Down; otherwise Unknown. Current selection, not historical policy. Required Sensors: {len(svc["required_sensors"])} · Availability: {e(pct(svc["availability"]))} · Coverage: {e(pct(svc["coverage"]))}</p>'
            body+='<p>'+e(' · '.join(k+': '+f'{v:.3f} s' for k,v in svc['seconds'].items()))+'</p>'
            if svc['target']:
                body+=f'<p>Selected service target: {e(svc["target"]["status"])}</p>'
            if svc.get('business'):
                body+=f'<p>Service business availability: {e(pct(svc["business"]["availability"]))} · Coverage: {e(pct(svc["business"]["coverage"]))}</p>'
                if svc['business']['target']:
                    body+=f'<p>Service business target: {e(svc["business"]["target"]["status"])}</p>'
            body+=f'<p>Service observed Down intervals: {svc["downtime_count"]}; incomplete boundaries, at most 200 shown.</p><table><tr><th>Start (UTC+8)</th><th>End (UTC+8)</th><th>Seconds</th></tr>'
            from datetime import datetime
            from .availability_windows import ZONE
            for d in svc['downtime']:
                body+=f'<tr><td>{e(datetime.fromtimestamp(d["start"],ZONE).isoformat(timespec="seconds"))}</td><td>{e(datetime.fromtimestamp(d["end"],ZONE).isoformat(timespec="seconds"))}</td><td>{d["seconds"]:.3f}</td></tr>'
            body+='</table>'
        if result['business']:
            b=result['business']
            body+=f'<p>Business hours {e(b["opening"])}–{e(b["closing"])} · Availability: {e(pct(b["availability"]))} · Coverage: {e(pct(b["coverage"]))}</p><p>'+e(' · '.join(k+': '+f'{v:.3f} sensor-s' for k,v in b['seconds'].items()))+'</p>'
        if result['business'] and calendar is not None:
            body+=f'<p>Explicit calendar: {e(zone)} · weekdays {e(weekdays)} · holidays {e(holidays or "none")} · make-up {e(makeup or "none")} · overnight {e(str(calendar["overnight"]))} · selected seconds {result["business"]["calendar_period_seconds"]:.0f}</p>'
        body+='<table><tr><th>Sensor</th><th>Availability</th><th>Coverage</th><th>Current Sensor target (all hours)</th>'+('<th>Business availability / coverage</th>' if result['business'] else '')+'</tr>'
        for item in result['sensors']:
            link='/sensor-channels?'+urlencode({'id':item['id']}) if item['id'] else None
            label=e(item['device']+' · '+item['sensor_type']+' · '+item['resource'])
            cell=f'<a href="{e(link)}">{label}</a> <code>{e(item["id"])}</code>' if link else label+' (not materialized)'
            body+=f'<tr><td>{cell}</td><td>{e(pct(item["availability"]))}</td><td>{e(pct(item["coverage"]))}</td><td>{e(item["target"]["status"] if item["target"] else "Not set")}</td>'+('<td>'+e(pct(item['business']['availability']))+' / '+e(pct(item['business']['coverage']))+'</td>' if result['business'] else '')+'</tr>'
        body+='</table>'
        body+=f'<p>Archived Sensor-days: {result["archived_days"]} · Missing archive Sensor-days: {result["missing_archive_days"]} · Budget-refused archive Sensor-days: {result["budget_refused_archive_days"]}</p>'
        body+=site_outage_history_html(result['sensors'])
        body+=f'<h3>Observed downtime intervals (all hours)</h3><p>{result["downtime_count"]} intervals; longest first, at most 200 displayed. All boundaries incomplete; missing evidence is not downtime.</p>'
        body+='<table><tr><th>Sensor</th><th>Start (UTC+8)</th><th>End (UTC+8)</th><th>Observed seconds</th></tr>'
        from datetime import datetime
        from .availability_windows import ZONE
        for d in result['downtime']:
            label=e(d['device']+' · '+d['sensor_type']+' · '+d['resource'])
            start=e(datetime.fromtimestamp(d['start'],ZONE).isoformat(timespec='seconds'))
            end=e(datetime.fromtimestamp(d['end'],ZONE).isoformat(timespec='seconds'))
            body+=f'<tr><td>{label}</td><td>{start}</td><td>{end}</td><td>{d["seconds"]:.3f}</td></tr>'
        body+='</table>'
        if result['business'] and calendar is not None:
            from zoneinfo import ZoneInfo
            b=result['business']
            body+=f'<h3>Observed downtime within selected business calendar</h3><p>{b["downtime_count"]} intervals; at most 200 displayed. Clipped boundaries are incomplete.</p><table><tr><th>Sensor</th><th>Start</th><th>End</th><th>Observed seconds</th></tr>'
            for d in b['downtime']:
                label=e(d['device']+' · '+d['sensor_type']+' · '+d['resource'])
                start=e(datetime.fromtimestamp(d['start'],ZoneInfo(zone)).isoformat(timespec='seconds'))
                end=e(datetime.fromtimestamp(d['end'],ZoneInfo(zone)).isoformat(timespec='seconds'))
                body+=f'<tr><td>{label}</td><td>{start}</td><td>{end}</td><td>{d["seconds"]:.3f}</td></tr>'
            body+='</table>'
        return self._send(self._page('Site availability',body+'</div>',sess),headers=[('Cache-Control','no-store')])

    def _site_snmp_graph_body(self, graph):
        """Render only resolved archived relationships; unknowns remain evidence rows."""
        def stamp(ts):
            return datetime.fromtimestamp(ts,timezone.utc).isoformat(timespec="seconds") if ts is not None else "—"
        def receipt_link(seq):
            # Same graph epoch, existing admin-only archived detail endpoint.
            href='/site-snmp-history?'+e(urlencode(dict(site=graph['site'],generation=graph['generation'],seq=seq)))
            return f'<a href="{href}">{e(str(seq))}</a>'
        def measurement(observation, unit):
            if 'resources' in observation:
                if observation.get('current_count') is None:
                    return 'resource budget exceeded; total Unknown'
                current=observation['current_count']
                return (f'{current} returned resources' if current else 'no current positive evidence') + f' · {observation["retained_count"]} retained Unknown · total Unknown'
            if observation['state'] not in {'observed','multiple_views'}:
                return 'not measured'
            note=f'{observation["count"]} {unit}'
            if observation.get('empty_scope'):
                note+=' · proven zero in observed SNMP view'
            if observation.get('coverage_scope') == 'positive_resources_only':
                note=(note if observation['count'] else 'no current positive evidence')+' · returned validated resources only; total Unknown'
            return note
        def diagnostic(observation):
            note=' · '+e(observation['unknown_reason']) if observation.get('unknown_reason') else ''
            if observation.get('replay_boundary'):
                boundary=observation['replay_boundary']
                note+=' · resource replay stopped: '+e(boundary['reason'])+' (receipt '+receipt_link(boundary['seq'])+', '+e(stamp(boundary['observed_at']))+')'
            if observation.get('table_coverage'):
                note+=' · table reports: '+e(', '.join(f'{k}: {v}' for k,v in observation['table_coverage'].items()))
            if observation.get('invalid_fdb_indexes'):
                note+=' · exact FDB invalidation reported: '+e(', '.join(observation['invalid_fdb_indexes']))
                note+=' · scoped removal recorded' if observation.get('scoped_disappearance_applied') else ' · not applied'
            return note
        nodes=graph["nodes"]; edges=graph["edges"]
        body=(f'<h2>Historical site network graph</h2><p>As of {e(stamp(graph["as_of"]))} · freshness window {graph["max_age"]} seconds · state {e(graph["state"])}</p>'
              f'<p>{e(graph["coverage"])}</p><p>Source generation {e(graph["generation"])} · instance {e(graph["instance"])}</p>'
              '<p>Solid: resolved directed LLDP observation. Dashed: inferred FDB reachability, not direct adjacency. '
              'CDP name-only candidates, conflicts and missing or stale observations do not create confirmed links. '
              'No present inventory, named VRF or unobserved devices are inferred. Route evidence is shown separately.</p>')
        roster=graph.get("roster",{})
        body+='<h3>Historical administrative roster</h3><p>Administrative membership, not a physical identity or link claim. No reconstruction before the first retained checkpoint.</p>'
        if roster.get("state")=="administrative_checkpoint":
            body+=(f'<p>Checkpoint {e(roster["revision"])} · {e(stamp(roster["recorded_at"]))} · {e(roster["reason"])} · site enabled {e(str(roster["enabled"]))}</p>'
                   '<table><tr><th>Managed ID</th><th>Device label</th><th>Host</th><th>Enabled</th></tr>')
            for member in roster["members"]:
                body+=(f'<tr><td>{e(member["managed_id"])}</td><td>{e(member["name"])}</td><td>{e(member["host"])}</td><td>{e(str(member["enabled"]))}</td></tr>')
            body+='</table>'
        else:
            body+='<p>Roster unavailable for this time.</p>'
        if not nodes:
            return body+'<p>No safe graph can be reconstructed within these limits.</p>'
        # Bounded static SVG; no device-controlled SVG IDs or event handlers.
        positions={n["device"]:(110+(i%4)*220,55+(i//4)*105) for i,n in enumerate(nodes)}
        height=max(130,((len(nodes)+3)//4)*105+10)
        svg=[f'<div style="overflow:auto"><svg role="img" aria-label="Historical network graph" viewBox="0 0 880 {height}" width="880" height="{height}">',
             '<defs><marker id="hist-arrow" markerWidth="7" markerHeight="7" refX="6" refY="3" orient="auto"><path d="M0 0 L6 3 L0 6 Z" fill="currentColor"/></marker></defs>']
        for edge in edges:
            if edge["state"]!="resolved" or edge["target"] not in positions:
                continue
            x,y=positions[edge["source"]]; a,b=positions[edge["target"]]
            # End lines at node boundary instead of hiding arrowheads behind nodes.
            dx,dy=a-x,b-y
            scale=1/max(abs(dx)/95,abs(dy)/24,1)
            a,b=a-dx*scale,b-dy*scale
            dash=' stroke-dasharray="6 4"' if edge["evidence_kind"]=="INFERRED" else ''
            svg.append(f'<line x1="{x}" y1="{y}" x2="{a:.1f}" y2="{b:.1f}" stroke="currentColor" stroke-width="1.5"{dash} marker-end="url(#hist-arrow)"/>')
        for node in nodes:
            x,y=positions[node["device"]]
            name=node["device"]
            svg.append(f'<g><title>{e(name)}</title><rect x="{x-94}" y="{y-23}" width="188" height="46" rx="7" fill="#eff6ff" stroke="#64748b"/><text x="{x}" y="{y+4}" text-anchor="middle" font-size="12" fill="#172554">{e(name[:23])}</text></g>')
        svg.append('</svg></div>')
        body+=''.join(svg)
        body+='<h3>Archived device coverage and identity</h3><table><tr><th>Archived device label</th><th>Historical identity</th><th>Observation status / time</th></tr>'
        for node in nodes:
            ident=node['identity']
            lifecycle=node['identity_lifecycle']
            identity_note=f'<br>Identity evidence: {e(lifecycle["state"])} · previous {e(stamp(lifecycle["previous_at"]))}'
            states='<br>'.join(f'{e(c)}: {e(o["state"])} · {e(stamp(o["observed_at"]))} · {measurement(o,"values")}{diagnostic(o)}'+ (f' · {e(o["scope"].get("vrf_label") or "VRF unidentified")} / context {e(o["scope"].get("context_name","unidentified"))}' if c=="routes" and "scope" in o else '') for c,o in node['observations'].items())
            if node.get('route_admission') is not None:
                states+='<br>Historical issued route scopes: '+e(', '.join(x['target']+' / '+(x['context_name'] or 'unidentified')+' / '+x['vrf_label'] for x in node['route_admission']) or 'none admitted')
            else:
                states+='<br>Historical route admission checkpoint unavailable'
            for view in node.get('route_views',[]):
                scope=view['scope']
                states+=f'<br>Route view {e(scope.get("context_name","unidentified"))} / {e(scope.get("vrf_label","unidentified"))}: {e(view["state"])} · {e(stamp(view["observed_at"]))} · {measurement(view,"rows")}{diagnostic(view)}'
                states+=f' · RT policy {e(view.get("route_target_state","unavailable"))} · {view.get("route_target_rows",0)} rows'
                if view.get('fib_resource_states'):
                    states+=' · '+e(', '.join(f'{k}: {v}' for k,v in view['fib_resource_states'].items()))
                states+=f' · Vendor FIB {e(view.get("vendor_fib_state","unavailable"))} · {view.get("vendor_fib_count",0)} rows'
            for view in node.get('route_neighbor_views',[]):
                scope=view['scope']
                states+=f'<br>Scoped neighbors {e(scope.get("context_name",""))} / {e(scope.get("vrf_label",""))}: {e(view["state"])} · {e(stamp(view["observed_at"]))} · {measurement(view,"rows")}{diagnostic(view)}'
            body+=(f'<tr><td>{e(node["device"])}</td><td>{e(ident.get("sys_name") or node.get("system_name",""))}<br>{e(ident.get("chassis_mac",""))}<br>{e(ident.get("chassis_serial",""))}{identity_note}</td><td>{states}</td></tr>')
        body+='</table>'
        projections=[(node['device'],view) for node in nodes for view in node.get('route_views',[])+node.get('route_neighbor_views',[]) if 'resources' in view]
        if projections:
            body+='<h3>Route / scoped neighbor resource observations</h3><p>Positive observations only. Retained Unknown rows keep their original time and are not routing, adjacency or forwarding authority.</p><table><tr><th>Device / scope</th><th>Resource / interface</th><th>Evidence state / freshness receipt</th><th>Last positive observation</th></tr>'
            shown=0
            for device,view in projections:
                for resource in view['resources']:
                    if shown>=128:
                        break
                    scope=view['scope']
                    label=(resource['destination_prefix']+' / '+resource['next_hop']+' / '+resource['policy_oid'] if 'destination_prefix' in resource else resource['ip']+' / '+resource['mac'])
                    fence=view['freshness_receipt']
                    detail=f'<br>View receipt {receipt_link(fence["seq"])} · {e(stamp(fence["observed_at"]))} · {e(fence["status"])}'
                    gap=resource.get('resource_gap')
                    if gap:
                        detail+=f'<br>Reported gap: {e(gap["table"])} / {e(gap["index"])} · {e(gap["reason"])}'
                    mapping=resource.get('mapping_observation')
                    if mapping:
                        detail+=f'<br>Later same-index mapping: {e(mapping["mac"])} · receipt {receipt_link(mapping["seq"])} · {e(stamp(mapping["observed_at"]))}'
                    for metric in resource.get('metric_observations',[]):
                        value=metric['value']
                        label_value='Unknown' if value is None else 'reported -1 (unused)' if value==-1 else str(value)
                        detail+=f'<br>Metric {e(metric["metric"])}: {e(label_value)} · {e(metric["state"])} {e(metric["unknown_reason"] or "")}'
                        if metric['latest_reason']!=metric['unknown_reason']:
                            detail+=f' · Latest reason: {e(metric["latest_reason"])}'
                        if metric['observed_seq'] is not None:
                            detail+=f' · Last metric observation {receipt_link(metric["observed_seq"])} · {e(stamp(metric["observed_at"]))}'
                    body+=f'<tr><td>{e(device)} / {e(scope.get("vrf_label","unidentified"))} / {e(scope.get("context_name","unidentified"))}</td><td>{e(label)} / {e(resource["ifindex"])}</td><td>{e(resource["resource_state"])} {e(resource.get("unknown_reason") or "")}{detail}</td><td>{e(stamp(resource["observed_at"]))} · receipt {receipt_link(resource["observed_seq"])}</td></tr>'
                    shown+=1
            body+='</table>'
            if sum(len(view['resources']) for _,view in projections)>shown:
                body+='<p>Resource display truncated (128 rows).</p>'
        body+='<h3>Directed historical evidence</h3><table><tr><th>Source / local port</th><th>Remote evidence / port</th><th>Protocol / resolution</th><th>Observed at</th></tr>'
        for edge in edges:
            body+=(f'<tr><td>{e(edge["source"])} / {e(edge["local_port"])}</td><td>{e(edge["target"] or edge["remote_name"] or edge["remote_identity"])} / {e(edge["remote_port"])}<br>Candidates: {e(", ".join(edge["candidates"]))}</td>'
                   f'<td>{e(edge["protocol"])} · {e(edge["evidence_kind"])} · {e(edge["state"])} · VLAN {e(edge["vlan"])}</td><td>{e(stamp(edge["observed_at"]))}</td></tr>')
        body+='</table><h3>Historical route evidence</h3><p>IP-FORWARD-MIB view only. VRF unidentified unless explicitly mapped by the operator to an authenticated SNMPv3 context. Policy OID is not a VRF name. Next hop is an observed address, not a resolved physical link.</p>'
        if graph.get("routes"):
            body+='<table><tr><th>Device / VRF label / context</th><th>Destination / next hop</th><th>Policy / interface</th><th>Type / protocol</th><th>Metric1–5 / evidence</th><th>Observed at</th></tr>'
            for route in graph["routes"]:
                body+=(f'<tr><td>{e(route["device"])} / {e(route.get("vrf_label") or "VRF unidentified")} / {e(route.get("context_name","unidentified"))}</td><td>{e(route["destination_prefix"])} / {e(route["next_hop"])}</td>'
                       f'<td>{e(route["policy_oid"])} / {e(route["ifindex"])}</td><td>{e(route["type"])} / {e(route["protocol"])}</td><td>{e(", ".join("unavailable" if v is None else str(v) for v in route.get("metrics",[None]*5)))}<br>{e(route.get("multipath_assessment","unavailable"))}<br>Active SNMP row; hardware FIB unverified</td><td>{e(stamp(route["observed_at"]))}</td></tr>')
            body+='</table>'
        else:
            body+='<p>No available route rows. See per-device observation state; missing and Unknown are not empty.</p>'
        body+='<h3>Vendor FIB evidence (Cisco CEF)</h3><p>Positive CEF path observations only; exact RIB tuple co-observation compares prefix, next-hop bytes and ifIndex within the same receipt. Missing matches are not negative evidence. Native VRF identity, ASIC installation, actual ECMP and traffic forwarding are unverified. Coverage: '+e(graph.get('vendor_fib_coverage','no_evidence'))+'</p>'
        if graph.get('vendor_fib_rows'):
            body+='<table><tr><th>Device / observed context</th><th>Module / prefix / path ID</th><th>Raw type / ifIndex</th><th>Next hop / recursive VRF octets (hex)</th><th>Observed at</th></tr>'
            for fib in graph['vendor_fib_rows']:
                body+=f'<tr><td>{e(fib["device"])} / {e(fib["context_name"])}<br>{e(fib["sysobjectid"])}</td><td>{e(fib["module_index"])} / {e(fib["destination_prefix"])} / {e(fib["path_id"])}</td><td>{e(fib["path_type"])} / {e(fib["ifindex"])}<br>{e(fib.get("rib_coobservation",{}).get("state","unavailable"))}<br>Reported RIB matches: {e("Unknown" if fib.get("rib_coobservation",{}).get("matching_rib_rows") is None else fib["rib_coobservation"]["matching_rib_rows"])}<br>{e(fib.get("rib_coobservation",{}).get("rib_index",""))}</td><td>{e(fib["next_hop_hex"])} / {e(fib["recursive_vrf_hex"])}</td><td>{e(stamp(fib["observed_at"]))}</td></tr>'
            body+='</table>'
        else:
            body+='<p>No positive CEF evidence; not proof of an empty FIB.</p>'
        body+='<h3>FIB statistics / hardware resource evidence</h3><p>Aggregate vendor-reported values; no per-prefix ASIC installation or actual ECMP proof. Hardware capacity is not attributed to a VRF; context identifies only the observed SNMP view. Shared resources are not summed. Coverage: '+e(graph.get('fib_resource_coverage','no_evidence'))+'</p>'
        if graph.get('fib_resource_rows'):
            body+='<table><tr><th>Device / observed context</th><th>Adapter / index</th><th>Reported values (raw)</th><th>Observed at</th></tr>'
            for r in graph['fib_resource_rows']:
                values=', '.join(f'{k}={v}' for k,v in r.items() if k not in {'device','context_name','adapter','index','observed_at','sysobjectid'})
                body+=f'<tr><td>{e(r["device"])} / {e(r["context_name"])}<br>{e(r["sysobjectid"])}</td><td>{e(r["adapter"])} / {e(r["index"])}</td><td>{e(values)}</td><td>{e(stamp(r["observed_at"]))}</td></tr>'
            body+='</table>'
        else:
            body+='<p>No positive resource evidence; not proof of zero capacity or an empty FIB.</p>'
        body+='<h3>VRF Route Target policy evidence</h3><p>RFC 4382 native VRF names and exact reported RT octets, within one authenticated view/sample. Import/export matches are policy candidates, not proof of a leaked route. No cross-context path selection. Coverage: '+e(graph.get('route_policy_coverage','no_evidence'))+'</p>'
        if graph.get('route_policy_matches'):
            body+='<table><tr><th>Device / observed context</th><th>Native export VRF</th><th>Native import VRF</th><th>RT octets (hex)</th><th>Observed at</th></tr>'
            for match in graph['route_policy_matches']:
                body+=f'<tr><td>{e(match["device"])} / {e(match["context_name"])}</td><td>{e(match["source_native_vrf"])}</td><td>{e(match["destination_native_vrf"])}</td><td>{e(match["target_hex"])}</td><td>{e(stamp(match["observed_at"]))}</td></tr>'
            body+='</table>'
        else:
            body+='<p>No positive policy match in the retained view. This does not prove isolation or absence of route leaking.</p>'
        return body

    def _site_snmp_history_page(self, q, sess):
        if not self._optional_allowed(sess,"site_collectors") or not self._optional_allowed(sess,"site_snmp"):
            return
        from . import site_snmp_controller as snmp_site
        site, device = value(q,"site"), value(q,"device")
        headers=[("Cache-Control","no-store")]
        def respond(body,status=200):
            return self._send(self._page("Site SNMP topology history",body,sess),status,headers=headers)
        def link(fields):
            return "/site-snmp-history?"+e(urlencode(fields))
        def stamp(ts):
            return datetime.fromtimestamp(ts,timezone.utc).isoformat(timespec="milliseconds")
        def summary(row):
            return (f'{e(stamp(row["observed_at"]))} · {e(row["device"])} · {e(row["category"])} · '
                    f'{e(row["status"])} / {e(row["disposition"])} · generation {e(row["generation"])} · '
                    f'instance {e(row["instance"])} · sequence {row["seq"]}')
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",site) or len(device)>128:
            return respond("<p>Invalid site or device.</p>",400)
        scope=value(q,"scope") or "topology"
        if scope not in {"topology","all"}:
            return respond("<p>Invalid history scope.</p>",400)
        all_categories=scope=="all"
        lifecycle=value(q,"lifecycle")
        if lifecycle not in {"","1"}:
            return respond("<p>Invalid lifecycle filter.</p>",400)
        base={"site":site,"device":device,"scope":scope}
        if lifecycle:
            base["lifecycle"]="1"
        body=('<div class=panel><h2>Retained topology observations</h2><p>Original observation time (UTC), source generation and result. '
              'Unknown, retired and unparseable evidence is not an asserted link or outage. '
              'At most seven days; per-site capacity eviction can shorten coverage. Use the historical graph for a bounded reconstruction from retained observations.</p>'
              '<p><a href="/sites">Return to sites</a></p>')
        body+=f'<p><a href="{link({"site":site,"view":"graph"})}">Historical site network graph</a></p>'
        body+=f'<p><a href="{link({"site":site,"device":device,"view":"inventory"})}">Durable route resource evidence (development only)</a></p>'
        body+=f'<p><a href="{link({"site":site,"device":device,"view":"component-inventory"})}">Durable adjacency and ENTITY evidence (development only)</a></p>'
        body+=f'<p><a href="{link({"site":site,"device":device,"view":"permanent-ledger"})}">Long-term resource lifecycle receipts (development only)</a></p>'
        body+=f'<p><a href="{link({"site":site,"device":device,"view":"reconstruction"})}">Historical inventory evidence reconstruction</a></p>'
        # Cutoff is an observation-time filter, not a replay of database state.
        inventory_cutoff=None
        if value(q,"view") in {"reconstruction","inventory","component-inventory","permanent-ledger"} and value(q,"inventory_as_of"):
            try:
                from .site04_inventory_reconstruction import cutoff_time
                inventory_cutoff=cutoff_time(float(value(q,"inventory_as_of")),time.time())
            except (ValueError,OverflowError):
                return respond("<p>Invalid historical inventory cutoff.</p>",400)
        cutoff_fields={} if inventory_cutoff is None else {"inventory_as_of":inventory_cutoff}
        if value(q,"view")=="reconstruction":
            from .site04_inventory_reconstruction import reconstruct
            try:
                cutoff=time.time() if inventory_cutoff is None else inventory_cutoff
                age=int(value(q,"max_age") or snmp_site.HISTORY_TOPOLOGY_MAX_AGE)
                data=reconstruct(self.manager,site,cutoff,age,device)
            except (ValueError,OverflowError,OSError):
                return respond("<p>Invalid historical inventory cutoff or freshness window.</p>",400)
            fields={"site":site,"device":device,"inventory_as_of":cutoff}
            body+=('<h2>Historical inventory evidence reconstruction</h2><p>Bounded retained evidence only; not a complete point-in-time inventory. '
                   'Observation time is not transaction knowledge time. No forwarding, deletion or physical topology authority. '
                   'Archive, durable checkpoints (including explicitly captured prior versions when enabled) and lifecycle events remain separate; no replay or resurrection. Drill-down reads the same cutoff again; retention or later arrivals may change available evidence.</p>')
            body+=(f'<form method=get action="/site-snmp-history"><input type=hidden name=site value="{e(site)}"><input type=hidden name=device value="{e(device)}">'
                   f'<input type=hidden name=view value=reconstruction><label>Observation cutoff (Unix UTC seconds)</label><input name=inventory_as_of value="{e(cutoff)}">'
                   f'<label>Archive maximum evidence age (seconds)</label><input type=number name=max_age min=60 max=3600 value="{age}"><button>Inspect retained evidence</button></form>')
            g=data['archive']; c=g.get('inventory_components',{})
            body+=f'<h3>Raw archive</h3><p>Site-wide graph: {e(g["state"])}. Generation {e(g["generation"])}; instance {e(g["instance"])}.</p>'
            if g['state']=='available':
                body+=f'<p><a href="{link({"site":site,"view":"graph","as_of":cutoff,"max_age":age})}">Inspect retained graph and routes</a></p>'
            body+=f'<p>Admitted component reports: {e(c.get("state","unavailable"))}; reported rows {e(c["count"] if c.get("count") is not None else "Unknown")}; display truncated: {e(c.get("truncated",False))}.</p>'
            for item in c.get('scopes',[]):
                r=item['receipt']
                body+=f'<p>{e(item["device"])} / {e(item["category"])} · {e(item["state"])} · {e(stamp(r["observed_at"]))} · <a href="{link({"site":site,"generation":item["generation"],"seq":r["seq"]})}">Receipt {e(r["seq"])}</a> · SHA-256 {e(r["sha256"])}</p>'
                for row in item['resources']:
                    details=row.get('component') or {k:row[k] for k in ('port','remote_identity','local_port_identity','local_identity','mode')}
                    body+=f'<p>Index {e(row["index"])}; {e(row["identity_state"])}; reported fields (octets hex): {e(str(details))}</p>'
            for key,view_name,title in (("durable_routes","inventory","Durable route evidence"),("durable_components","component-inventory","Durable component evidence")):
                item=data[key]
                body+=f'<h3>{title}</h3><p>{e(item["state"])}; retained rows {e(item["count"])}; withheld scopes {e(item.get("withheld_scopes",0))}; captured prior scopes {e(item.get("versioned_scopes",0))}; truncated {e(item["truncated"])}. Current admission and retention still apply.</p>'
                body+=f'<p><a href="{link(dict(fields,view=view_name))}">Inspect cutoff-filtered checkpoint evidence</a></p>'
            item=data['lifecycle']
            body+=f'<h3>Long-term lifecycle events</h3><p>{e(item["state"])}; batches in page {len(item["records"])}; more results {e(item["truncated"])}. Events are not an inventory.</p>'
            body+=f'<p><a href="{link(dict(fields,view="permanent-ledger"))}">Inspect lifecycle events at or before cutoff</a></p>'
            return respond(body+'</div>')
        if inventory_cutoff is not None:
            body+=f'<p>Observation cutoff: {e(stamp(inventory_cutoff))}. Retained evidence only, not a complete point-in-time inventory. Only explicitly captured prior checkpoints can represent an earlier interval; missing intervals are withheld.</p>'
            body+=f'<p><a href="{link(dict({"site":site,"device":device,"view":"reconstruction"},**cutoff_fields))}">Return to the same inventory cutoff</a></p>'
        if value(q,"view")=="permanent-ledger":
            from .site04_permanent_ledger import view
            before=None
            if value(q,"ledger_before"):
                try:
                    ts,generation,seq=value(q,"ledger_before").split(",")
                    before=(float(ts),generation,int(seq))
                    if not math.isfinite(before[0]) or not re.fullmatch(r"[0-9a-f]{32}",generation) or not 0<before[2]<2**63:
                        raise ValueError()
                except (ValueError,OverflowError):
                    return respond("<p>Invalid ledger cursor.</p>",400)
            managed_id=value(q,"managed_id") or None
            reported_uuid=value(q,"reported_uuid") or None
            try:
                data=view(self.manager,site,device,before=before,as_of=inventory_cutoff,managed_id=managed_id,reported_uuid=reported_uuid)
            except ValueError:
                return respond("<p>Invalid captured managed ID, reported UUID or combined device-name filter.</p>",400)
            body+=(f'<form method=get action="/site-snmp-history"><input type=hidden name=site value="{e(site)}">'
                   '<input type=hidden name=view value=permanent-ledger>'
                   + (f'<input type=hidden name=inventory_as_of value="{e(inventory_cutoff)}">' if inventory_cutoff is not None else '')
                   + f'<label>Exact captured managed ID (all historical names at this site)</label><input name=managed_id value="{e(managed_id or "")}" maxlength=32 pattern="[0-9a-f]{{32}}">'
                   + f'<label>Exact device-reported ENTITY UUID (not physical identity proof)</label><input name=reported_uuid value="{e(reported_uuid or "")}" maxlength=36><button>Find identity receipts</button></form>')
            if managed_id is not None or reported_uuid is not None:
                body+=f'<p>Scanned {data.get("scanned_count",0)} historical batches on this page. Uncaptured identities excluded; no match on a page does not prove absence. Follow Older receipts when available.</p>'
            body+=f'<h2>Long-term resource lifecycle receipts</h2><p>Historical only. No automatic expiry, deletion or current-state authority. Evidence may be lost on restore; capture may be disabled or refused. State: {e(data["state"])}; capture enabled: {e(data["capture_enabled"])}</p>'
            for record in data['records']:
                identity=record.get('managed_identity')
                label=('Captured managed ID: '+identity['managed_id']+' (administrative, not physical identity)') if identity else 'Managed identity: Unknown (not captured; no name-based backfill)'
                body+=f'<h3>{e(record["device"])} / {e(record["category"])} / receipt {e(record["seq"])}</h3><p>{e(label)}</p>'
                if identity:
                    body+=f'<p><a href="{link(dict(site=site,view="permanent-ledger",managed_id=identity["managed_id"],**cutoff_fields))}">All retained receipts for this managed ID</a></p>'
                for observed_uuid in sorted({event['evidence']['reported_uuid'] for event in record['events'] if event.get('authority')=='reported_entity_uuid_observation'}):
                    fields=dict(site=site,view='permanent-ledger',reported_uuid=observed_uuid,**cutoff_fields)
                    if managed_id:
                        fields['managed_id']=managed_id
                    body+=f'<p><a href="{link(fields)}">Reported UUID {e(observed_uuid)} — historical observations only</a></p>'
                body+=f'<pre>{e(json.dumps(record,ensure_ascii=True,indent=2))}</pre>' 
            if data['next_before']:
                cursor=','.join(str(x) for x in data['next_before'])
                body+=f'<p><a href="{link({"site":site,"device":device,"view":"permanent-ledger","ledger_before":cursor,**({"managed_id":managed_id} if managed_id else {}),**({"reported_uuid":reported_uuid} if reported_uuid else {}),**cutoff_fields})}">Older receipts</a></p>'
            return respond(body+'</div>')
        traversal_filter=value(q,"inventory_traversal")
        if traversal_filter not in {"","1"} or traversal_filter and value(q,"view")!="inventory":
            return respond("<p>Invalid route traversal filter.</p>",400)
        def inventory_navigation(data, view_name):
            fields={"site":site,"device":device,"view":view_name,**cutoff_fields}
            if data.get("traversal_only"):
                fields["inventory_traversal"]="1"
            restart=link(fields)
            if data['state']=='inventory_page_changed':
                return f'<p>Retained evidence changed. <a href="{restart}">Restart inventory review</a>.</p>'
            if not data['displayed_count']:
                return ''
            start=data['page_offset']+1
            end=data['page_offset']+data['displayed_count']
            links=[]
            if data['previous_cursor'] is not None:
                prev=data['previous_cursor']
                links.append(f'<a href="{link(dict(fields,inventory_page=prev)) if prev else restart}">Previous page</a>')
            if data['next_cursor']:
                links.append(f'<a href="{link(dict(fields,inventory_page=data["next_cursor"]))}">Next page</a>')
            return f'<p>Showing retained rows {start}–{end} of {data["count"]}. '+ ' · '.join(links)+'</p>'
        if value(q,"view") in {"inventory","component-inventory"}:
            from .site04_durable_inventory import view, RETENTION_SECONDS, MAX_DISPLAY
            try:
                data=view(self.manager,site,device,component_view=value(q,"view")=="component-inventory",
                          as_of=inventory_cutoff,cursor=value(q,"inventory_page") or None,
                          traversal_only=traversal_filter=="1")
            except ValueError:
                return respond('<p>Invalid inventory page cursor.</p>',400)
            if data['state']=='inventory_page_changed':
                return respond(body+inventory_navigation(data,value(q,"view"))+'</div>',409)
        if value(q,"view")=="component-inventory":
            body+=(f'<h2>Durable adjacency and ENTITY evidence</h2><p>Historical retained Unknown only; no physical disappearance or replacement authority. Candidate retention {RETENTION_SECONDS//86400} days; page limit {MAX_DISPLAY}. Raw receipt may have expired.</p>'
                   f'<p>State: {e(data["state"])}; retained evidence rows: {data["count"]}; truncated: {e(data["truncated"])}</p>')
            if inventory_cutoff is not None:
                body+=f'<p>Withheld checkpoint scopes: {e(data.get("withheld_scopes",0))}; captured prior scopes: {e(data.get("versioned_scopes",0))}. This is not proof of absence.</p>'
            for checkpoint in data['scopes']:
                receipt=checkpoint['receipt']
                body+=(f'<h3>{e(checkpoint["device"])} / {e(checkpoint["category"])}</h3><p>{e("Captured prior" if checkpoint.get("checkpoint_version")=="captured_prior" else "Latest")} receipt {receipt["seq"]}; {e(stamp(receipt["observed_at"]))}; SHA-256 {e(receipt["sha256"])}; boundary {e(checkpoint["boundary"] or "none observed")}</p>')
                coverage=checkpoint.get('component_observation')
                if coverage:
                    body+=f'<p>Historical complete view: {e(coverage["kind"])}; observed rows {coverage["observed_count"]} (not total device inventory).</p>'
                for row in checkpoint['resources']:
                    details=row.get('component') or {k:row[k] for k in ('port','remote_identity','local_port_identity','local_identity','mode')}
                    body+=(f'<p>Index {e(row["index"])}; {e(row["identity_state"])}; {e(row["unknown_reason"])}; retained Unknown; last positive {e(stamp(row["observed_at"]))}; seq {row["observed_seq"]}; SHA-256 {e(row["observed_sha256"])}; reported fields (octets hex): {e(str(details))}</p>')
                    if checkpoint['category']=='identity':
                        body+=f'<p>Device-reported UUID: {e(row.get("reported_uuid") or "Unknown")}; {e(row.get("reported_uuid_state","not_collected_or_unproven"))}. Historical evidence only, not physical identity proof.</p>'
                    event=row.get('lifecycle_observation')
                    if event:
                        body+=f'<p>Historical event {e(event["event"]["state"])}; prior seq {event["prior"]["seq"]}; receipt seq {event["receipt"]["seq"]}; SHA-256 {e(event["receipt"]["sha256"])}</p>'
            return respond(body+inventory_navigation(data,'component-inventory')+'</div>')
        if value(q,"view")=="inventory":
            body+=('<h2>Durable route resource evidence</h2><p>Historical last-positive observations only. '
                   'All retained values are Unknown as current state. No path, disappearance or physical identity authority. '
                   f'Candidate retention: {RETENTION_SECONDS//86400} days; up to {MAX_DISPLAY} rows per page. '
                   'Raw archive receipts may have expired; hashes identify the original observed body, not a signature.</p>')
            fields={"site":site,"device":device,"view":"inventory",**cutoff_fields}
            if traversal_filter:
                body+=(f'<p>Only linked reported traversal rows. Scopes without matching retained provenance withheld: '
                       f'{e(data.get("withheld_traversal_scopes",0))}. <a href="{link(fields)}">Show all retained route evidence</a>.</p>')
            else:
                body+=f'<p><a href="{link(dict(fields,inventory_traversal="1"))}">Inspect linked reported traversal rows only</a></p>'
            body+=f'<p>State: {e(data["state"])}; retained evidence rows: {data["count"]}. '
            body+=('Retained rows span multiple pages.</p>' if data['truncated'] else '</p>')
            if data.get('clock_ahead_scope_hidden'):
                body+='<p>Future-dated scope evidence withheld until its observation time.</p>'
            if inventory_cutoff is not None:
                body+=f'<p>Withheld checkpoint scopes: {e(data.get("withheld_scopes",0))}; captured prior scopes: {e(data.get("versioned_scopes",0))}. This is not proof of absence.</p>'
            for checkpoint in data['scopes']:
                scope=checkpoint['scope']; receipt=checkpoint['receipt']; binding=checkpoint['binding']
                body+=(f'<h3>{e(checkpoint["device"])} / {e(checkpoint["category"])} / '
                       f'{e(scope.get("context_name", "default"))} / {e(scope.get("vrf_label", ""))}</h3>'
                       f'<p>Generation {e(binding["generation"])}; instance {e(binding["instance"])}; '
                       f'{e("Captured prior" if checkpoint.get("checkpoint_version")=="captured_prior" else "Latest")} receipt {receipt["seq"]} at {e(stamp(receipt["observed_at"]))}; '
                       f'{e(receipt["status"])}; boundary: {e(checkpoint["boundary"] or "none observed")}. '
                       f'Receipt SHA-256: {e(receipt["sha256"])}</p>')
                traversal=checkpoint.get('traversal_evidence')
                if traversal:
                    body+=f'<p>Reported route traversal (historical only): {e(traversal["state"])}.'
                    if 'window_count' in traversal:
                        body+=(f' Windows {e(traversal["window_count"])}; status rows scanned {e(traversal["scanned_status_rows"])}; '
                               f'device-reported count {e(traversal["reported_count"])}; retained positives '
                               f'{e(traversal["retained_positive_rows"])} of {e(traversal["reported_positive_rows"])}; '
                               f'receipts {e(traversal["first_receipt"]["seq"])}–{e(traversal["last_receipt"]["seq"])}.')
                    body+=' Not an atomic snapshot, complete route table, withdrawal or forwarding authority.</p>'
                coverage=checkpoint.get('complete_observation')
                if coverage:
                    label='Scoped empty MIB view' if coverage['count']==0 else 'Complete scoped core rows'
                    body+=f'<p>{label}: {e(coverage["count"])}; historical receipt {e(coverage["receipt"]["seq"])}; core SHA-256 {e(coverage["core_sha256"])}. Not current routing or deletion authority.</p>'
                neighbor_empty=checkpoint.get('neighbor_empty_observation')
                if neighbor_empty:
                    body+=f'<p>Scoped empty neighbor MIB views (modern and legacy); historical receipt {e(neighbor_empty["receipt"]["seq"])}; SHA-256 {e(neighbor_empty["receipt"]["sha256"])}. No independent cardinality or physical disappearance authority.</p>'
                body+='<table><thead><tr><th>Resource</th><th>Last positive</th><th>Latest reason / current state</th><th>Independent metrics</th></tr></thead><tbody>'
                for resource in checkpoint['resources']:
                    key=resource.get('index') or ' / '.join(str(resource[k]) for k in ('address_family','ip','ifindex','mac','source'))
                    if 'index' in resource:
                        key += f' / {resource["destination_prefix"]} / next hop {resource["next_hop"] or "none reported"} / ifIndex {resource["ifindex"]} / type {resource["type"]} / protocol {resource["protocol"]} / status {resource["status"]}'
                    detail=f'{e(stamp(resource["observed_at"]))}; seq {resource["observed_seq"]}; SHA-256 {e(resource["observed_sha256"])}'
                    event=resource.get('withdrawal_observation')
                    if event:
                        detail+=f'; historical explicit inactive receipt {e(event["receipt"]["seq"])} at {e(stamp(event["receipt"]["observed_at"]))}; SHA-256 {e(event["receipt"]["sha256"])} (not a deletion)'
                    invalidation=resource.get('neighbor_invalidation_observation')
                    if invalidation:
                        detail+=f'; historical explicit invalidated cache mapping receipt {e(invalidation["receipt"]["seq"])} at {e(stamp(invalidation["receipt"]["observed_at"]))}; SHA-256 {e(invalidation["receipt"]["sha256"])} (not physical disappearance)'
                    metrics=[]
                    for cell in resource.get('metric_observations',[]):
                        val='Unknown' if cell['value'] is None else '-1 (reported unused)' if cell['value']==-1 else str(cell['value'])
                        provenance='' if cell['observed_at'] is None else f'; {stamp(cell["observed_at"])}; seq {cell["observed_seq"]}; SHA-256 {cell["observed_sha256"]}'
                        metrics.append(e(f'Metric {cell["metric"]}: {val}; {cell["state"]}; {cell["unknown_reason"] or "historical_evidence_only"}; latest {cell["latest_reason"] or "last-positive"}{provenance}'))
                    body+=(f'<tr><td>{e(key)}</td><td>{detail}</td><td>{e(resource["latest_reason"] or "last-positive")} / {e(resource["unknown_reason"])} / retained Unknown</td>'
                           f'<td>{"; ".join(metrics)}</td></tr>')
                body+='</tbody></table>'
            return respond(body+inventory_navigation(data,'inventory')+'</div>')
        if value(q,"view")=="graph":
            from .historical_topology import graph, DEFAULT_AGE
            try:
                as_of=time.time()
                if value(q,"at"):
                    dt=datetime.fromisoformat(value(q,"at"))
                    if dt.tzinfo is not None:
                        raise ValueError("Expected UTC wall time")
                    as_of=dt.replace(tzinfo=timezone.utc).timestamp()
                elif value(q,"as_of"):
                    as_of=float(value(q,"as_of"))
                age=int(value(q,"max_age") or DEFAULT_AGE)
                temporal=None
                if value(q,"compare_as_of"):
                    from .site04_historical_authority import compare_at
                    data,temporal=compare_at(self.manager,site,float(value(q,"compare_as_of")),as_of,age)
                else:
                    data=graph(self.manager,site,as_of,age)
                path=None
                comparison=None
                if value(q,"source") or value(q,"destination"):
                    from .site_route_evidence import historical_path
                    path=historical_path(data,value(q,"source"),value(q,"destination"),value(q,"context"))
                if value(q,"peer_context"):
                    from .site_vrf_leak import compare
                    comparison=compare(data,value(q,"source"),value(q,"destination"),value(q,"context"),value(q,"peer_context"))
            except (ValueError,OverflowError,OSError):
                return respond("<p>Invalid historical time or freshness window.</p>",400)
            body+=(f'<form method=get action="/site-snmp-history"><input type=hidden name=site value="{e(site)}"><input type=hidden name=view value=graph>'
                   f'<label>As of (UTC)</label><input type=datetime-local name=at step=1 value="{e(datetime.fromtimestamp(as_of,timezone.utc).strftime("%Y-%m-%dT%H:%M:%S"))}">'
                   f'<label>Maximum evidence age (seconds, 60–3600)</label><input type=number name=max_age min=60 max=3600 value="{age}"><button>Reconstruct</button></form>')
            body+=(f'<form method=get action="/site-snmp-history"><input type=hidden name=site value="{e(site)}"><input type=hidden name=view value=graph><input type=hidden name=as_of value="{as_of}"><input type=hidden name=max_age value="{age}">'
                   f'<label>Historical source device</label><input name=source maxlength=128 value="{e(value(q,"source"))}">'
                   f'<label>Destination IP</label><input name=destination maxlength=45 value="{e(value(q,"destination"))}">'
                   f'<label>Exact context (blank = unidentified view)</label><input name=context maxlength=32 value="{e(value(q,"context"))}">'
                   f'<label>Optional peer context (same device; compare only)</label><input name=peer_context maxlength=32 value="{e(value(q,"peer_context"))}"><button>Inspect historical L3 path</button></form>')
            body+=(f'<form method=get action="/site-snmp-history"><input type=hidden name=site value="{e(site)}"><input type=hidden name=view value=graph>'
                   f'<input type=hidden name=as_of value="{as_of}"><input type=hidden name=max_age value="{age}">'
                   f'<label>Earlier cutoff (Unix UTC seconds)</label><input name=compare_as_of value="{e(value(q,"compare_as_of"))}"><button>Compare retained observations</button></form>')
            if temporal is not None:
                body+=f'<h3>Historical observation comparison</h3><p>{e(temporal["state"])} · {e(stamp(temporal["before"]))} to {e(stamp(temporal["after"]))}. No physical lifecycle or deletion authority.</p>'
                events=temporal['events']
                body+=f'<p>Showing {min(128,len(events))} of {len(events)} reported resource comparisons.</p>'
                for event in events[:128]:
                    body+=f'<p>{e(" / ".join(str(x) for x in event["resource"]))} · {e(event["state"])}'
                    for label in ('before_receipt','after_receipt'):
                        r=event[label]
                        if r:
                            link='/site-snmp-history?'+e(urlencode(dict(site=site,generation=data['generation'],seq=r['seq'])))
                            body+=f' · {e(label)} <a href="{link}">{e(r["seq"])}</a> SHA-256 {e(r["sha256"])}'
                    body+='</p>'
            if path is not None:
                body+=f'<h3>Historical L3 path candidates</h3><p>{e(path["destination"])} · {e(path["state"])}. Evidence-only longest-prefix decisions; no claim of actual forwarding or cross-device VRF equivalence.</p>'
                for hop in path['hops']:
                    r=hop.get('route',{})
                    body+=f'<p>{e(hop["device"])} · {e(hop["state"])} · {e(r.get("destination_prefix",""))} → {e(r.get("next_hop",""))} · candidate {e(r.get("next_device",""))}</p>'
                body+=f'<p>Prefix candidate coverage: {e(path["candidate_coverage"])}. Equal prefixes are not proven ECMP.</p>'
                for i,candidate in enumerate(path['candidate_paths'],1):
                    body+=f'<h4>Candidate {i}: {e(candidate["state"])}</h4>'
                    auth=candidate['authority']
                    body+=f'<p>Receipt authority: {e(auth["state"])} · observation skew {e(auth["observation_skew"])} seconds · same-receipt CEF tuple observations {len(auth["cef_tuple_coobservations"])}. Hardware FIB, ECMP selection, route leak and packet forwarding unverified.</p>'
                    body+=f'<p>Showing {min(32,len(auth["receipts"]))} of {len(auth["receipts"])} linked receipts.</p>'
                    for receipt in auth['receipts'][:32]:
                        link='/site-snmp-history?'+e(urlencode(dict(site=site,generation=data['generation'],seq=receipt['seq'])))
                        body+=f'<p>{e(receipt["device"])} / {e(receipt["category"])} · <a href="{link}">receipt {e(receipt["seq"])}</a> · SHA-256 {e(receipt["sha256"])}</p>'
                    for hop in candidate['hops']:
                        r=hop['route']; rec=r.get('recursive_resolution',{}); identity=r.get('next_identity',{})
                        chain=' → '.join(x['prefix']+' via '+x['next_hop'] for x in rec.get('chain',[]))
                        body+=f'<p>{e(hop["device"])} · {e(r["destination_prefix"])} → {e(r["next_hop"])} · {e(r.get("next_device",""))} · metric assessment {e(r.get("multipath_assessment","unavailable"))} · recursive {e(rec.get("state",""))} {e(chain)} · remote interface {e(identity.get("remote_interface_state","unavailable"))} {e(identity.get("remote_ifindex",""))} {e(identity.get("remote_ifname",""))}</p>'
            if comparison is not None:
                body+=f'<h3>Cross-VRF historical comparison</h3><p>{e(comparison["state"])} · {e(comparison["prefix"])}. Explicit context selection; co-observed prefixes are not leak proof. Paths are separate hypotheses, not a cross-VRF forwarding trace.</p>'
                for p in comparison['paths']:
                    body+=f'<h4>Context {e(p["context_name"])}: {e(p["state"])}</h4>'
                    for i,candidate in enumerate(p['candidate_paths'],1):
                        body+=f'<p>Candidate {i}: {e(candidate["state"])}</p>'
                        for hop in candidate['hops']:
                            r=hop['route']
                            body+=f'<p>{e(hop["device"])} / {e(r.get("context_name",""))} · {e(r["destination_prefix"])} → {e(r["next_hop"])} · {e(stamp(r["observed_at"]))}</p>'
                for observation in comparison.get('observations',[]):
                    body+=f'<p>{e(observation["context_name"])} · {e(stamp(observation["observed_at"]))} · sequence {e(observation["seq"])}'
                    receipt=observation.get('receipt')
                    if receipt:
                        body+=f' · SHA-256 {e(receipt["sha256"])}'
                    body+='</p>'
                if comparison.get('reported_rt_policy_evidence'):
                    body+=f'<p>{len(comparison["reported_rt_policy_evidence"])} same-receipt native RT policy matches; native mapping and import origin unverified.</p>'
            return respond(body+self._site_snmp_graph_body(data)+'</div>')
        if "generation" in q or "seq" in q:
            generation=value(q,"generation")
            seq_text=value(q,"seq")
            if not re.fullmatch(r"[a-f0-9]{32}",generation) or not re.fullmatch(r"[0-9]{1,19}",seq_text) or not 0<int(seq_text)<2**63:
                return respond("<p>Invalid snapshot identity.</p>",400)
            record=snmp_site.topology_history_detail(self.manager,site,generation,int(seq_text),all_categories=all_categories)
            if not record or (device and record["device"]!=device):
                return respond("<p>Snapshot unavailable or expired.</p>",404)
            body+=f'<p><a href="{link(base)}">Back to timeline</a> · <a href="{link({"site":site,"view":"graph","as_of":record["observed_at"]})}">Site graph at this observation</a></p><p>{summary(record)}</p>'
            body+=('<h3>Historical neighbor observations at this time</h3>'
                   '<p>Directed evidence for this device and source epoch only. Each protocol has its own observation time; '
                   'the default 900-second freshness limit applies; links are unresolved and do not establish continuous availability or a complete site graph. '
                   'Missing, failed, conflicting or unparseable evidence is not an empty table.</p>')
            for item in snmp_site.historical_adjacency(self.manager,record):
                when=stamp(item["observed_at"]) if item["observed_at"] is not None else "No retained evidence"
                body+=f'<h4>{e(item["category"].upper())}: {e(item["state"])}</h4><p>{e(when)}</p>'
                if item.get("coverage_scope") == "positive_resources_only":
                    body+='<p>Returned validated resources only; total Unknown.</p>'
                if item["edges"]:
                    body+='<table><tr><th>Observed device / local port</th><th>Reported neighbor / chassis</th><th>Remote port</th></tr>'
                    for edge in item["edges"]:
                        body+=(f'<tr><td>{e(record["device"])} / {e(edge["local_port"] or edge["local_port_num"])}</td>'
                               f'<td>{e(edge["sys_name"])} / {e(edge["chassis_id"])}</td><td>{e(edge["port_id"])}</td></tr>')
                    body+='</table>'
            if record["status"]=="unknown":
                body+='<p>Collection Unknown is retained even when no unambiguous prior typed resource exists. It is not a zero value or an empty table.</p>'
                diagnostic=record.get("unknown_diagnostic", {"reason":"legacy_unclassified"})
                body+=f'<p>Unknown diagnostic: {e(diagnostic["reason"])}</p>'
                if diagnostic["reason"]=="dynamic_fdb_zero_reported":
                    proof=diagnostic["proof"]
                    body+=f'<p>Collector-reported zero dynamic entries at two samples for FDB IDs {e(", ".join(map(str,proof["ids"])))}; not a full FDB empty proof. Diagnostic alone authorizes no canonical deletion.</p>' 
                if diagnostic['reason']=='bridge_ports_zero_reported':
                    body+='<p>Collector-reported zero bridge ports in the identified bridge view at bracketed samples; not full FDB or VLAN emptiness. No canonical deletion authorized.</p>'
            if (record['category'] in {'interfaces','ip_neighbors','vlan_fdb','lldp','cdp'} and isinstance(record['body'],list) and len(record['body']) == 1
                    and isinstance(record['body'][0],dict) and record['body'][0].get('positive_only') is True):
                body+='<p>Positive-only '+e('interface' if record['category']=='interfaces' else record['category'])+' evidence: only returned validated resources are current. Missing resources are Unknown, not measured zero. Explicit scoped negative proof follows a separate admission path.</p>'
            if record.get('vendor_identity_resources'):
                view=record['vendor_identity_resources']
                body+='<h3>Vendor / identity resource observations</h3><p>Raw OIDs are observation-local keys, not permanent hardware identity. Returned values are historical evidence; known omissions are Unknown, not removal. Only an immediate unique same-assignment predecessor is compared.</p>'
                body+=f'<p>Returned: {view["returned"]}; known omitted: {view["known_omitted"]}; prior receipt available: {e(str(view["prior_available"]))}.</p>'
                if record['disposition']=='identity_resource_only':
                    body+='<p>Identity resources archived only; canonical chassis identity was not replaced.</p>'
                if view.get('identity_decision'):
                    body+=f'<p>Identity decision: {e(view["identity_decision"])}.</p>'
                current=snmp_site.current_identity_resources(self.manager,record)
                if current is not None:
                    body+='<h3>Current raw identity resources</h3><p>Independent raw OIDs, not a joined chassis identity. Retained rows are Unknown and keep their original observation times.</p><table><tr><th>OID</th><th>Value</th><th>Observed (UTC)</th><th>State</th></tr>'
                    for r in current['entries']:
                        body+=f'<tr><td>{e(r["oid"])}</td><td>{e(r["value"][:300])}</td><td>{e(stamp(r["observed_at"]))}</td><td>{e(r["state"])}</td></tr>'
                    body+='</table>'
                    if current['truncated']:
                        body+='<p>Bounded retained resource view; further evidence may exist in history.</p>'

                body+='<table><tr><th>Raw OID</th><th>Observation state</th></tr>'
                for oid,state in view['entries']:
                    body+=f'<tr><td>{e(oid)}</td><td>{e(state)}</td></tr>'
                body+='</table>'
                if view['truncated']:
                    body+='<p>Resource display bounded; additional OIDs are in raw evidence.</p>'
            if record.get('entity_lifecycle'):
                view=record['entity_lifecycle']
                body+='<h3>Historical ENTITY component lifecycle</h3><p>Reported component identities and hierarchy in a bounded accessible view only; no physical replacement or removal authority.</p><table><tr><th>Index</th><th>Parent</th><th>Relative position</th><th>Class</th><th>FRU</th><th>Device-reported UUID (observation only)</th></tr>'
                for component in view['components']:
                    body+='<tr>'+''.join(f'<td>{e(str(component[k]))}</td>' for k in ('index','parent','position','class_label','fru'))+f'<td>{e(component.get("reported_uuid") or "Unknown")}; {e(component.get("reported_uuid_state","not_collected_or_unproven"))}</td></tr>'
                body+='</table>'
                if view['prior_seq'] is not None:
                    prior_link=link({'site':site,'generation':record['generation'],'seq':view['prior_seq'],'scope':scope})
                    body+=f'<p>Prior receipt: <a href="{prior_link}">{e(str(view["prior_seq"]))}</a></p><table><tr><th>Prior index</th><th>Current index</th><th>Class</th><th>Reported state</th></tr>'
                    for event in view['events']:
                        body+='<tr>'+''.join(f'<td>{e(str(event[k]) if event[k] is not None else "Unknown")}</td>' for k in ('prior_index','current_index','component_class','state'))+'</tr>'
                    body+='</table>'
            if record.get('adjacency_lifecycle'):
                view=record['adjacency_lifecycle']
                body+=f'<h3>Historical adjacency lifecycle</h3><p>{e(view["kind"])}. Twice-observed accessible MIB view only; no physical link or device removal authority. Prior receipt may be unavailable after archive retention.</p>'
                if view.get('cache_statistics'):
                    stats=view['cache_statistics']; reported=stats['reported']; difference=stats['observed_difference'] or {}
                    body+='<h4>Reported LLDP cache statistics</h4><p>Aggregate agent-reported values only; changes do not identify a missing neighbor or prove exact event counts, link loss or cache completeness. Unknown comparison may indicate reset, wrap or missing evidence.</p><table><tr><th>Statistic</th><th>Reported value</th><th>Observed difference</th></tr>'
                    for name in ('last_change_ticks','inserts','deletes','drops','ageouts'):
                        body+=f'<tr><td>{e(name)}</td><td>{e(str(reported[name]))}</td><td>{e(str(difference.get(name,"Unknown")))}</td></tr>'
                    body+='</table>'
                    if stats.get('port_ageouts'):
                        body+='<h4>Reported LLDP per-port age-outs</h4><table><tr><th>LLDP local port</th><th>Reported count</th><th>Observed difference</th></tr>'
                        for idx,port in sorted(stats['port_ageouts'].items(),key=lambda item:int(item[0])):
                            diff=port['observed_difference']
                            body+=f'<tr><td>{e(idx)}</td><td>{e(str(port["reported"]))}</td><td>{e(str(diff) if diff is not None else "Unknown")}</td></tr>'
                        body+='</table>'
                    else:
                        body+='<p>Per-port age-outs: Unknown (not returned or unproven).</p>'
                    if stats['prior_seq'] is not None:
                        stats_link=link({'site':site,'generation':record['generation'],'seq':stats['prior_seq'],'scope':scope})
                        body+=f'<p>Statistics comparison: <a href="{stats_link}">{e(str(stats["prior_seq"]))}</a></p>'
                if view['prior_seq'] is not None:
                    prior_link=link({'site':site,'generation':record['generation'],'seq':view['prior_seq'],'scope':scope})
                    body+=f'<p>Prior receipt: <a href="{prior_link}">{e(str(view["prior_seq"]))}</a></p><table><tr><th>Local port</th><th>Prior index</th><th>Remote identity (typed octets)</th><th>Historical state</th></tr>'
                    for event in view['events'][:128]:
                        earlier=''
                        if 'earliest_seq' in event:
                            original_link=link({'site':site,'generation':record['generation'],'seq':event['earliest_seq'],'scope':scope})
                            earlier=f' / <a href="{original_link}">Original observation {e(str(event["earliest_seq"]))}</a>'
                        body+=f'<tr><td>{e(event["port"])}</td><td>{e(event["prior_index"])}</td><td>{e(" / ".join(event["remote_identity"]))}</td><td>{e(event["state"])}{earlier}</td></tr>'
                    body+='</table>'
                    if len(view['events'])>128:
                        body+='<p>Display limited to 128 events.</p>'
            if record.get('resource_authority'):
                proof=record['resource_authority']
                if proof['scopes'] or proof.get('invalid_fdb_indexes'):
                    scope_label='FDB IDs (dynamic entries only)' if record['category']=='vlan_fdb' else 'IP-MIB invalidated mapping indexes'
                    if proof.get('invalid_fdb_indexes'):
                        scope_label='Explicit invalid FDB-ID / MAC indexes'
                    scopes=proof.get('invalid_fdb_indexes',proof['scopes'])
                    state='Scoped removal applied' if record['scoped_disappearance_applied'] else 'No scoped removal recorded'
                    body+=f'<h3>Scoped resource authority</h3><p>{e(scope_label)}: {e(", ".join(map(str,scopes)))}</p><p>{e(state)}. Collector-reported authenticated epoch and exact prior live snapshot required; not full table emptiness or physical disappearance.</p>'
                else:
                    body+='<p>Authenticated engine epoch anchor reported; no negative scope.</p>'
            if record.get('resource_lifecycle'):
                body+='<h3>Resource lifecycle ledger</h3><p>Controller-recorded applied mapping transitions; not physical device disappearance or permanent identity. Retained with this historical snapshot only.</p><table><tr><th>Event</th><th>Reason</th><th>Mapping</th><th>Prior receipt</th></tr>'
                for event in record['resource_lifecycle']['events']:
                    mapping=', '.join(f'{k}: {v}' for k,v in sorted(event['mapping'].items()))
                    prior_link=link({'site':site,'generation':record['generation'],'seq':event['prior_seq'],'scope':scope})
                    body+=f'<tr><td>{e(event["event"])}</td><td>{e(event["reason"])}</td><td>{e(mapping)}</td><td><a href="{prior_link}">{e(str(event["prior_seq"]))}</a> / {e(stamp(event["prior_observed_at"]))}</td></tr>'
                body+='</table>'
            elif record.get('resource_lifecycle_unavailable'):
                body+='<p>Exact resource lifecycle ledger unavailable for this historical removal; no keys inferred from the reported scope.</p>'
            if record.get('table_coverage'):
                body+='<h3>Table coverage (collector-reported)</h3><p>Returned walk values are not proof of complete or valid normalized rows. Partial columns may include gaps across row indexes. Not collected means no table receipt was returned; it does not prove that no device read occurred. Unavailable tables are not measured zero.</p><table><tr><th>Table / subtable</th><th>Reported state</th></tr>'
                for name,state in sorted(record['table_coverage'].items()):
                    body+=f'<tr><td>{e(name)}</td><td>{e(state)}</td></tr>'
                body+='</table>'
            if record.get('resource_coverage'):
                resources=record['resource_coverage']
                body+='<h3>Resource gaps (collector-reported)</h3><p>Raw table indexes are scoped to this observation, not permanent device or interface identities. A gap does not prove absence or authorize deletion.</p><table><tr><th>Table</th><th>Raw index</th><th>Reported state</th></tr>'
                for table,index,state in resources['entries']:
                    body+=f'<tr><td>{e(table)}</td><td>{e(index)}</td><td>{e(state)}</td></tr>'
                body+='</table>'
                if resources['truncated']:
                    body+='<p>Resource hints bounded or unavailable; additional gaps may exist.</p>'
            if record["category"]=="nxapi_report":
                body+='<p>Collector-reported HTTPS command completion only. No verified ASIC installation, imported path, packet forwarding or negative authority. Raw command output is not retained.</p>'
            body+=f'<h3>Raw evidence</h3><pre>{e(json.dumps(record["body"],ensure_ascii=False,indent=2))}</pre></div>'
            return respond(body)
        before=None
        if any(k in q for k in ("before_ts","before_generation","before_seq")):
            try:
                ts=float(value(q,"before_ts")); gen=value(q,"before_generation"); seq=int(value(q,"before_seq"))
                if not math.isfinite(ts) or not re.fullmatch(r"[a-f0-9]{32}",gen) or not 0<seq<2**63:
                    raise ValueError
                before=(ts,gen,seq)
            except (ValueError,OverflowError):
                return respond("<p>Invalid timeline cursor.</p>",400)
        rows=snmp_site.topology_history(self.manager,site,device=device,before=before,limit=51,all_categories=all_categories,lifecycle_only=lifecycle=="1")
        body+=(f'<form method=get action="/site-snmp-history"><input type=hidden name=site value="{e(site)}">'
               f'<label>Device (exact name)</label><input name=device maxlength=128 value="{e(device)}">'
               f'<label>Evidence scope</label><select name=scope><option value=topology {"selected" if not all_categories else ""}>Topology and routes</option><option value=all {"selected" if all_categories else ""}>All site device collections (including Unknown and NX-API diagnostics)</option></select>'
               f'<label><input type=checkbox name=lifecycle value=1 {"checked" if lifecycle else ""}> Resource lifecycle receipts only</label>'
               '<button>Filter</button></form><table><tr><th>Observation</th><th>Evidence</th></tr>')
        for row in rows[:50]:
            body+=f'<tr><td>{summary(row)}</td><td><a href="{link(dict(base,generation=row["generation"],seq=row["seq"]))}">View snapshot</a></td></tr>'
        if not rows:
            body+='<tr><td colspan=2>No retained observations match.</td></tr>'
        body+='</table>'
        if len(rows)>50:
            last=rows[49]
            body+=f'<p><a href="{link(dict(base,before_ts=last["observed_at"],before_generation=last["generation"],before_seq=last["seq"]))}">Older observations</a></p>'
        return respond(body+'</div>')

    def _site_action(self,form,sess):
        if not self._optional_allowed(sess,"site_collectors"):
            return
        from .site_collectors import Sites
        from .site_agent import validate_config
        service=Sites(self.manager)
        try:
            action,site=value(form,"action"),value(form,"site")
            if action=="setup":
                controller=value(form,"controller").strip().rstrip("/")
                validate_config({"controller":controller,"token":"pending","site":site,"generation":"pending"})
                setup=service.configure(site,value(form,"label"),form.get("devices") or [],sess["username"])
                setup["controller"]=controller
                return self._sites_page(sess,setup=setup)
            if action in {'stop-preview','stop-confirm','stop-resume'}:
                if any(len(form.get(k,[]))!=1 for k in ('action','site')):
                    raise ValueError('Missing or duplicate Site action fields.')
                if action=='stop-resume':
                    if len(form.get('hold',[]))!=1:
                        raise ValueError('Choose one active Site hold.')
                    service.stop_resume(site,value(form,'hold'),sess['username'])
                    return self._sites_page(sess,flash='Site Stop-check resumed; a new assignment is required.')
                if any(len(form.get(k,[]))!=1 for k in ('minutes','reason')):
                    raise ValueError('Choose one duration and reason.')
                minutes=int(value(form,'minutes'));reason=value(form,'reason')
                if action=='stop-preview':
                    obj,digest=service.stop_preview(site,minutes,reason)
                    body=('<h2>Review Site Stop-check</h2><p>All new read-only jobs for this exact pairing will be withheld. Tracked worker drain confirmation is asynchronous; old leases and missing receipts are not proof of stop. New pairing does not inherit this hold.</p>'
                          f'<p>Site: {e(site)} · generation: {e(obj["generation"])} · collector: {e(obj["instance"])} · roster: {obj["roster_revision"]} · members: {e(", ".join(obj["members"]))}</p>'
                          f'<p>{minutes} minutes · {e(obj["reason"])}</p><form method=post action="/site-action">{self._csrf_field()}<input type=hidden name=site value="{e(site)}"><input type=hidden name=minutes value="{minutes}"><input type=hidden name=reason value="{e(reason)}"><input type=hidden name=review value="{e(digest)}"><button name=action value=stop-confirm>Confirm Site Stop-check</button></form>')
                    return self._send(self._page('Review Site Stop-check',body,sess),headers=[('Cache-Control','no-store')])
                if len(form.get('review',[]))!=1:
                    raise ValueError('Review the paired Site scope first.')
                service.stop_pause(site,minutes,reason,value(form,'review'),sess['username'])
                return self._sites_page(sess,flash='Site Stop-check requested; waiting for collector confirmation.')
            if action in {"pause","resume"}:
                service.set_enabled(site,action=="resume",sess["username"])
            elif action in {"ping-observer-grant","ping-observer-revoke"}:
                service.set_ping_observer(site,value(form,"sensor_id"),action=="ping-observer-grant",sess["username"])
            elif action=="release":
                service.release(site,sess["username"])
            else:
                raise ValueError("Choose a site action.")
        except ValueError as exc:
            return self._sites_page(sess,flash=str(exc),status=400)
        return self._sites_page(sess,flash="Site settings updated.")

    def _site_api(self,path,query,form=None):
        if not path.startswith("/api/v1/site-collector/"):
            return False
        if not self.tls_enabled and self._client_ip() not in {"127.0.0.1","::1","localhost"}:
            self._api_json({"error":"Use HTTPS for collector credentials."},403)
            return True
        from .site_collectors import Sites
        from .site_snmp_controller import SiteSNMPUnavailable
        from .optional_features import enabled
        if not enabled(self.manager,"site_collectors"):
            self._api_json({"error":"Site collectors are off."},403)
            return True
        auth=self.headers.get("Authorization","")
        if not auth.startswith("Bearer "):
            self._api_json({"error":"Collector credentials required."},401)
            return True
        try:
            service=Sites(self.manager)
            args=(value(query,"site"),auth[7:],value(query,"instance"))
            from .r8_collector_retirement import admission
            with admission(args[0]):
                if path.endswith("/assignment") and form is None:
                    response=service.assignment(*args, allow_snmp=bool(self.tls_enabled and value(query,"snmp_chunks")=="1"), allow_routes=value(query,"snmp_routes")=="1", allow_route_neighbors=value(query,"snmp_route_neighbors")=="1", allow_route_metrics=value(query,"snmp_route_metrics")=="1", allow_route_fib=value(query,"snmp_route_fib")=="1", allow_fib_resources=value(query,"snmp_fib_resources")=="1", allow_positive_routes=value(query,"snmp_positive_routes")=="1", allow_route_metric_resources=value(query,"snmp_route_metric_resources")=="1", allow_route_withdrawal=value(query,"snmp_route_withdrawal")=="1", allow_route_complete_scope=value(query,"snmp_route_complete_scope")=="1", allow_route_neighbor_negative=value(query,"snmp_route_neighbor_negative")=="1", allow_adjacency_lifecycle=value(query,"snmp_adjacency_lifecycle")=="1", allow_lldp_cache_stats=value(query,"snmp_lldp_cache_stats")=="1", allow_entity_lifecycle=value(query,"snmp_entity_lifecycle")=="1", allow_entity_uuid=value(query,"snmp_entity_uuid")=="1", allow_route_large_sample=value(query,"snmp_route_large_sample")=="1", allow_route_large_pages=value(query,"snmp_route_large_pages")=="1", allow_route_resume_pages=(value(query,"snmp_route_resume_pages")=="1" and value(query,"snmp_route_resume_confirmed")=="1"), allow_route_legacy_neighbor_negative=value(query,"snmp_route_legacy_neighbor_negative")=="1", allow_nxapi=bool(self.tls_enabled and value(query,"nxapi_reports")=="1"), allow_observers=bool(self.tls_enabled and value(query,"ping_observers")=="1"))
                elif path.endswith("/results") and form is not None:
                    raw=value(form,"samples")
                    payload={"generation":value(form,"generation"),"samples":json.loads(raw) if raw else [],
                             "dropped":int(value(form,"dropped") or 0)}
                    if 'stop_check_ack' in form:
                        if len(form['stop_check_ack'])!=1:
                            raise ValueError('Exactly one Site stop receipt required.')
                        payload['stop_check_ack']=json.loads(value(form,'stop_check_ack'))
                    confirmations=value(form,"route_confirmations")
                    if confirmations:
                        if value(query,'snmp_route_resume_confirmed')!='1':
                            raise ValueError('Route confirmation capability required.')
                        payload['route_confirmations']=json.loads(confirmations)
                    response=service.ingest(*args,payload, allow_snmp=bool(self.tls_enabled and value(query,"snmp_chunks")=="1"), allow_nxapi=bool(self.tls_enabled and value(query,"nxapi_reports")=="1"), allow_observers=bool(self.tls_enabled and value(query,"ping_observers")=="1"))
                else:
                    self._api_json({"error":"Collector operation not found."},404)
                    return True
                self._api_json(response)
        except SiteSNMPUnavailable:
            self._api_json({"error":"Site SNMP authority unavailable; retry."},503)
        except PermissionError:
            self._api_json({"error":"Collector access refused. Review the site setup."},403)
        except (ValueError,TypeError,KeyError,AttributeError) as exc:
            self._api_json({"error":str(exc)},400)
        return True


    def _ha_management_page(self,sess):
        if not self._optional_allowed(sess,"high_availability"):
            return
        from .optional_features import primary_node
        owner=primary_node(self.manager)
        primary_control=(
            f'<p>Server used when HA is off: <strong>{e(owner or "Not selected")}</strong></p>'
            f'<form method=post action="/ha-primary-action">{self._csrf_field()}'
            '<button>Use this server when HA is off</button></form>'
            '<p>When Site SNMP is on, primary changes also transfer SNMP authority. '
            'The previous authority must have published a matching verified shared-storage and unlocked Vault revision witness. '
            'A mismatch refuses the transfer. Automatic SITE-04 authority handoff is separately opt-in via NETCONFIG_SITE_SNMP_AUTO_FAILOVER=1 on homogeneous controllers with explicit stable NETCONFIG_NODE_ID values. It requires loss of the old database session lock and a matching Vault witness.</p>')
        readiness=self.manager.ha.readiness()
        runtime=getattr(self.manager,"ha_runtime",None)
        st=runtime.status if runtime else {"state":"Restart required","reason":"Restart the Web service to begin participation."}
        if readiness["backend"]!="postgres":
            st={"state":"Blocked","reason":"Switch the Core database to PostgreSQL before using scheduler failover."}
        nodes="".join(f'<tr><td>{e(n["node_id"])}</td><td>{e(n.get("failure_domain"))}</td>'
                      f'<td>{e(n.get("state"))}</td><td>{e(n.get("hostname"))}</td></tr>'
                      for n in readiness["fresh_nodes"])
        body=('<div class=panel><h2>Scheduler failover</h2>'+primary_control+
              f'<p><strong>{e(st["state"])}</strong> {e(st.get("reason"))}</p>'
              f'<p>Site SNMP automatic authority: {e(st.get("site_snmp_failover", "off_or_unready"))}</p>'
              '<p>Requires a shared PostgreSQL Core database, a shared NetConfig data directory, and separate '
              'failure domains. One node owns each background scheduler; PostgreSQL connection locks prevent '
              'two nodes from owning the same scheduler at once. A standby waits until that ownership is released.</p>'
              '<p>Database replication/failover and the HTTPS load balancer are managed outside NetConfig. '
              'Browser sessions are local to a node; users may need to sign in again after a node fails. '
              'Uncertain device-changing work still requires recovery review.</p>'
              '<p>Set a unique <code>NETCONFIG_NODE_ID</code> and <code>NETCONFIG_FAILURE_DOMAIN</code> '
              'in each node’s service environment. Set <code>NETCONFIG_HA_STANDBY=1</code> on standby nodes so '
              'turning this feature off also stops them from taking scheduled work.</p>'
              '<p>Both nodes must read and write the same data directory and see each other’s storage check '
              'before scheduled checks start. Use service credentials to unlock the vault independently on both nodes.</p>'
              '<p><a href="/operations?tab=ha">Node draining and recovery review</a></p>'
              f'<table><tr><th>Node</th><th>Failure domain</th><th>State</th><th>Host</th></tr>{nodes}</table></div>')
        return self._send(self._page("High availability",body,sess))


    def _ha_primary_action(self,sess):
        if not self._optional_allowed(sess,"high_availability"):
            return
        if getattr(self.manager.db,"dialect","sqlite")!="postgres":
            return self._send(self._page("High availability","<p>Select a PostgreSQL Core database first.</p>",sess),400)
        from .site_snmp_controller import select_primary
        try:
            select_primary(self.manager)
        except ValueError as exc:
            return self._send(self._page("High availability",f"<p>{e(exc)}</p>",sess),409)
        self.manager.db.audit(sess["username"],"ha_primary_select",self.manager.cluster_node_id,
                              "Selected the server used when HA is off.")
        return self._redirect("/ha-management")
