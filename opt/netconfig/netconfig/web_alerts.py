"""Alerts page, alert rules and email delivery tests for the console.

Split from web.py without behaviour change.
"""
import html
import json
import time

from . import workspaces, optional_features
from .users import can as _can
from .web_ui import _fmt_ts


class WebAlertsMixin:
    def _alerts_page(self, q, sess, flash=None, group_preview=None):
        from . import monitor as _mon
        m = self.manager
        life = m.alert_lifecycle
        can_write = sess.get("role") in {"operator", "approver", "admin"}
        can_manage = _can(sess["role"], "settings")
        view = str((q.get("view") or ["overview"])[0] or "overview").lower()
        if view not in {"overview", "active", "maintenance", "reports", "legacy"}:
            view = "overview"
        incident_tab = ('<a class="tab" href="/incidents">Incidents</a>'
                        if workspaces.visible(m, "incidents") else "")
        tabs = (
            '<div class="tabs">'
            f'<a class="tab {"active" if view=="overview" else ""}" href="/alerts">Overview</a>'
            f'<a class="tab {"active" if view=="active" else ""}" href="/alerts?view=active">Active Alerts</a>'
            '<a class="tab" href="/events">Events</a>'
            f'{incident_tab}'
            '<a class="tab" href="/traffic">Traffic Analytics</a>'
            + f'<a class="tab {"active" if view=="maintenance" else ""}" href="/alerts?view=maintenance">Maintenance</a>'
            + ('<a class="tab" href="/notification-policy">Notification policy</a>' if can_manage else '')
            + f'<a class="tab {"active" if view=="reports" else ""}" href="/alerts?view=reports">Reports</a>'
            f'<a class="tab {"active" if view=="legacy" else ""}" href="/alerts?view=legacy">Legacy history</a>'
            '</div>')
        from .monitor_diagnostics import public_alerts
        alerts = public_alerts(m,life.list(limit=1000))
        open_alerts = [a for a in alerts if a["state"] in {"OPEN", "ACKNOWLEDGED"}]
        resolved = [a for a in alerts if a["state"] == "RESOLVED"]
        events = m.events.list(limit=2000)
        suppressed = sum(1 for e in events if e.get("suppressed"))
        maint_active = life.maintenance(active_only=True)
        cards = (
            '<div class="sensor-grid">'
            f'<div class="sensor-card {"bad" if open_alerts else "ok"}"><div class="sensor-head"><span class="sensor-dot"></span>Active alerts</div><div class="sensor-value">{len(open_alerts)}</div><div class="sensor-detail">active monitoring alerts</div></div>'
            f'<div class="sensor-card ok"><div class="sensor-head"><span class="sensor-dot"></span>Events</div><div class="sensor-value">{len(events)}</div><div class="sensor-detail">normalized evidence rows</div></div>'
            f'<div class="sensor-card {"warn" if suppressed else "ok"}"><div class="sensor-head"><span class="sensor-dot"></span>Suppressed events</div><div class="sensor-value">{suppressed}</div><div class="sensor-detail">dependency suppression preserved</div></div>'
            f'<div class="sensor-card {"warn" if maint_active else "ok"}"><div class="sensor-head"><span class="sensor-dot"></span>Maintenance</div><div class="sensor-value">{len(maint_active)}</div><div class="sensor-detail">active windows</div></div>'
            '</div>')

        def alert_table(rows, title):
            body = []
            for a in rows:
                actions = ""
                if can_write and a["state"] != "RESOLVED":
                    if a["state"] == "OPEN":
                        actions += (f'<form method=post action="/op-alert-action" class="inline-form">{self._csrf_field()}'
                                    f'<input type=hidden name=id value="{a["id"]}"><input type=hidden name=action value=ack><button class=ghost>Acknowledge</button></form> ')
                    actions += (f'<form method=post action="/op-alert-action" class="inline-form">{self._csrf_field()}'
                                f'<input type=hidden name=id value="{a["id"]}"><input type=hidden name=action value=resolve><button class=ghost>Resolve</button></form>')
                body.append(f'<tr><td>#{a["id"]}</td><td><span class="badge {"b-bad" if a["severity"] in {"CRITICAL","MAJOR","ERROR"} else "b-chg"}">{html.escape(a["severity"])}</span></td><td>{html.escape(a["state"])}</td><td>{html.escape(a["device"] or "-")}</td><td>{html.escape(a["event_type"])}</td><td>{a["event_count"]}</td><td>{html.escape(a["message"])}</td><td>{actions}</td></tr>')
            return (f'<div class="panel"><h2>{html.escape(title)}</h2><div class="table-wrap"><table><tr><th>ID</th><th>Severity</th><th>State</th><th>Device</th><th>Event</th><th>Count</th><th>Message</th><th>Actions</th></tr>{"".join(body) or "<tr><td colspan=8 class=muted>None.</td></tr>"}</table></div></div>')

        body = tabs
        if view == "active":
            body += ('<div class="panel"><p class="muted">Each monitored condition has one alert. A worsening condition updates that alert; recovery can resolve it automatically.</p></div>'
                     + alert_table(open_alerts, f"Active Alerts · {len(open_alerts)}"))
        elif view == "maintenance":
            windows = life.maintenance(False); now = time.time(); rows=[]
            for w in windows[:200]:
                active = not w.get("cancelled_ts") and w["start_ts"] <= now < w["end_ts"]
                cancel = ""
                if can_write and not w.get("cancelled_ts") and w["end_ts"]+int(w.get("recovery_seconds") or 0)>now:
                    cancel = f'<form method=post action="/maintenance-cancel" class="inline-form">{self._csrf_field()}<input type=hidden name=id value="{w["id"]}"><button class=ghost>Cancel</button></form>'
                rows.append(f'<tr><td>#{w["id"]}</td><td>{html.escape(w["name"])}</td><td>{html.escape(w["device"] or "all")}<br>{html.escape("Reviewed group: "+w["policy_group"]) if w.get("policy_group") else ""}</td><td>{_fmt_ts(w["start_ts"])}</td><td>{_fmt_ts(w["end_ts"])}</td><td>{html.escape(w.get("created_by") or "—")}<br>{html.escape(w.get("reason") or "—")}<br>Recovery wait: {int(w.get("recovery_seconds") or 0)} s</td><td><span class="badge {"b-ok" if active else "b-dim"}">{"active" if active else "inactive"}</span></td><td>{cancel}</td></tr>')
            body += f'<div class="panel"><h2>Maintenance windows</h2><div class="table-wrap"><table><tr><th>ID</th><th>Name</th><th>Device</th><th>Start</th><th>End</th><th>Reason / actor / wait</th><th>State</th><th></th></tr>{"".join(rows) or "<tr><td colspan=8 class=muted>None.</td></tr>"}</table></div></div>'
            if can_write:
                devopts='<option value="">all devices</option>'+''.join(f'<option value="{html.escape(d["name"])}">{html.escape(d["name"])}</option>' for d in m.inv.all())
                body += (f'<div class="panel"><h3>Add maintenance window</h3><form method=post action="/maintenance-add">{self._csrf_field()}<div class=row><div><label>Name</label><input name=name required></div><div><label>Device</label><select name=device>{devopts}</select></div><div><label>Minutes</label><input name=minutes value=60></div><div><label>Reason</label><input name=reason></div><div><label>Recovery wait (seconds; 0–3600)</label><input type=number name=recovery_seconds min=0 max=3600 value=0></div></div><p>Maintenance suppresses new alerts; collection continues. Optional wait is for named central Ping/Service only, and requires a fresh post-wait observation.</p><button>Add maintenance</button> <button name=quick_minutes value=5>5 minutes</button> <button name=quick_minutes value=60>60 minutes</button> <button name=quick_minutes value=1440>24 hours</button></form></div>')
            if can_manage and optional_features.enabled(m,"policy_inheritance"):
                groupopts=''.join(f'<option value="{html.escape(g["name"])}">{html.escape(g["name"])}</option>' for g in m.inv.groups())
                body += (f'<div class=panel><h3>Reviewed group maintenance</h3><p>Selected policy ancestry only; exact enabled central devices, no automatic expansion.</p><form method=post action="/maintenance-add">{self._csrf_field()}'
                         f'<label>Policy group</label><select name=group>{groupopts}</select><label>Name</label><input name=name required maxlength=160>'
                         '<label>Minutes (1–1440)</label><input type=number name=minutes min=1 max=1440 value=60><label>Reason</label><input name=reason required maxlength=1024>'
                         '<label>Scheduled start (UTC; leave both starts blank for immediate maintenance)</label><input type=datetime-local name=start_utc><p>Or choose a finite local-time schedule (leave UTC start blank).</p><label>Local start</label><input type=datetime-local name=start_local><label>IANA zone</label><input name=schedule_zone value=Asia/Taipei maxlength=100><label>Weekly occurrences (1–4)</label><input type=number min=1 max=4 name=weeks value=1><button name=action value=group-preview>Preview maintenance scope</button></form></div>')
                if group_preview:
                    import secrets
                    token=secrets.token_urlsafe(24)
                    sess['group_maintenance_preview']={'token':token,'approved':group_preview}
                    body += '<div class=panel><h3>Review group maintenance</h3><p>'+html.escape(str({k:group_preview[k] for k in ('group','name','minutes','reason')}))+'</p><p>Start: '+html.escape('; '.join((time.strftime('%Y-%m-%d %H:%M UTC',time.gmtime(ts))+' to '+time.strftime('%Y-%m-%d %H:%M UTC',time.gmtime(ts+group_preview['minutes']*60))) if ts is not None else 'Immediately on confirmation' for ts in group_preview['starts']))+'</p><p>Schedule: '+html.escape(str(group_preview['schedule'] or 'Single window'))+'</p><ul>'
                    body += ''.join('<li>'+html.escape(t['device']+' — '+t['host'])+'</li>' for t in group_preview['targets'])+'</ul>'
                    body += f'<form method=post action="/maintenance-add">{self._csrf_field()}<input type=hidden name=token value="{token}"><button name=action value=group-apply>Apply exact reviewed scope</button></form></div>'
        elif view == "reports":
            schedules = life.report_schedules(); rows = []
            for item in schedules:
                actions = ""
                if can_write:
                    next_action = "disable" if item["enabled"] else "enable"
                    actions = (f'<form method=post action="/report-schedule-action" class="inline-form">{self._csrf_field()}'
                               f'<input type=hidden name=id value="{item["id"]}"><input type=hidden name=action value=run><button class=ghost>Run now</button></form> '
                               f'<form method=post action="/report-schedule-action" class="inline-form">{self._csrf_field()}'
                               f'<input type=hidden name=id value="{item["id"]}"><input type=hidden name=action value="{next_action}"><button class=ghost>{"Disable" if item["enabled"] else "Enable"}</button></form>')
                avail = (f'{html.escape(item.get("availability_group") or "")}, {item.get("availability_days")} days'
                         if item.get("availability_group") else "—")
                rows.append(f'<tr><td>#{item["id"]}</td><td>{html.escape(item["name"])}</td><td>{"on" if item["enabled"] else "off"}</td><td>{item["interval_seconds"]}s</td><td>{item["lookback_hours"]}h</td><td>{avail}</td><td>{_fmt_ts(item["next_run_ts"])}</td><td>{actions}</td></tr>')
            body += f'<div class="panel"><h2>Operational report schedules</h2><p class=muted>Create and manage scheduled monitoring summary reports here. A schedule can also include one group\'s availability (CSV and printable report on each run).</p><div class="table-wrap"><table><tr><th>ID</th><th>Name</th><th>State</th><th>Interval</th><th>Lookback</th><th>Availability</th><th>Next run</th><th>Actions</th></tr>{"".join(rows) or "<tr><td colspan=8 class=muted>No schedules.</td></tr>"}</table></div></div>'
            runs = life.report_runs(20)
            run_rows = "".join(
                f'<tr><td>#{r["id"]}</td><td>{_fmt_ts(r["finished_ts"])}</td><td>{html.escape(r["status"])}</td>'
                + (f'<td>{html.escape(str((r["summary"].get("availability") or {}).get("group", "")))}: '
                   + (html.escape(r["summary"]["availability"]["error"]) if r["summary"]["availability"].get("error") else
                      ("Unknown" if r["summary"]["availability"].get("availability") is None else
                       f'{r["summary"]["availability"]["availability"]:.3f}%')
                      + (' (incomplete)' if r["summary"]["availability"].get("incomplete") else ''))
                   + f' <a href="/report-run?id={r["id"]}&amp;format=csv">CSV</a> '
                     f'<a href="/report-run?id={r["id"]}&amp;format=html">Printable</a></td>'
                   if r["summary"].get("availability") else '<td class=muted>—</td>')
                + '</tr>' for r in runs)
            body += ('<div class="panel"><h2>Recent report runs</h2><table><tr><th>Run</th><th>Finished</th><th>Status</th>'
                     f'<th>Availability</th></tr>{run_rows or "<tr><td colspan=4 class=muted>No runs yet.</td></tr>"}</table></div>')
            if can_write:
                body += (f'<div class="panel"><h3>Add report schedule</h3><form method=post action="/report-schedule-add">{self._csrf_field()}'
                         f'<div class=row><div><label>Name</label><input name=name required></div><div><label>Interval seconds</label><input name=interval_seconds value=86400></div><div><label>Lookback hours</label><input name=lookback_hours value=24></div></div>'
                         '<div class=row><div><label>Availability group (optional)</label><select name=availability_group><option value="">None</option>'
                         + "".join(f'<option value="{html.escape(g["name"])}">{html.escape(g["name"])}</option>' for g in m.inv.groups())
                         + '</select></div><div><label>Availability days (1–30)</label><input name=availability_days value=7></div></div><button>Add schedule</button></form></div>')
        elif view == "legacy":
            legacy = m.db.alerts(limit=200)
            rows = ''.join(f'<tr><td>#{a["id"]}</td><td>{html.escape(a["state"])}</td><td>{html.escape(a["severity"])}</td><td>{html.escape(a["device"])}</td><td>{html.escape(a["message"])}</td><td>{_fmt_ts(a["last_ts"])}</td></tr>' for a in legacy)
            body += ('<div class="panel"><h2>Legacy monitor alert history</h2><p class="muted">Previous monitoring alerts are kept here for reference only. New alerts appear under Active Alerts; existing alert rules still set monitoring thresholds.</p>'
                     f'<div class="table-wrap"><table><tr><th>ID</th><th>State</th><th>Severity</th><th>Device</th><th>Message</th><th>Last seen</th></tr>{rows or "<tr><td colspan=6 class=muted>No legacy rows.</td></tr>"}</table></div></div>')
        else:
            body += ('<div class="panel"><h2>Unified Alert Plane</h2><p class="muted">Sensor transitions and normalized cross-domain events feed the operational alert lifecycle. Legacy monitor alert rows remain readable, but new service/HTTP/TLS alerting is authoritative here.</p></div>'
                     + cards + alert_table(open_alerts[:20], "Current operational alerts"))
            rules = m.db.rules(); rulerows=""
            for r in rules:
                state = '<span class="badge b-ok">on</span>' if r["enabled"] else '<span class="badge b-dim">off</span>'
                delete = ""
                if can_manage:
                    delete = f'<form method=post action="/alert-rule-delete" class="inline-form" data-confirm="Delete this alert rule?">{self._csrf_field()}<input type=hidden name=id value="{r["id"]}"><button class=ghost>delete</button></form>'
                rulerows += f'<tr><td>{html.escape(r["name"])}</td><td>{html.escape(r["device"] or "all")}</td><td>{html.escape(r["metric"])} {html.escape(r["op"])} {html.escape(r["threshold"])}</td><td>{html.escape(r["target"] or "any")}</td><td>{html.escape(r["severity"])}</td><td>{state}</td><td>{delete}</td></tr>'
            body += f'<div class="panel"><h2>Service / application monitor rules</h2><p class="muted">These existing rules now set Sensor severity thresholds; they do not write a second legacy alert lifecycle.</p><div class="table-wrap"><table><tr><th>Name</th><th>Device</th><th>Condition</th><th>Target</th><th>Severity</th><th>State</th><th></th></tr>{rulerows or "<tr><td colspan=7 class=muted>No rules yet.</td></tr>"}</table></div></div>'
            if can_manage:
                devopts = '<option value="">all devices</option>' + ''.join(f'<option value="{html.escape(d["name"])}">{html.escape(d["name"])}</option>' for d in m.inv.all())
                metopts = ''.join(f'<option value="{v}">{html.escape(lbl)}</option>' for v,lbl in _mon.METRIC_LABELS)
                opts_json = json.dumps(_mon.OPS_BY_METRIC)
                body += (f'<div class="panel"><h2>New monitor rule</h2><form method=post action="/alert-rule-add">{self._csrf_field()}<div class=row><div><label>Name</label><input name=name required></div><div><label>Device</label><select name=device>{devopts}</select></div><div><label>Severity</label><select name=severity><option value=high>high</option><option value=medium selected>medium</option><option value=low>low</option></select></div></div><div class=row><div><label>Monitor</label><select name=metric id=metric>{metopts}</select></div><div><label>Condition</label><select name=op id=op></select></div><div><label>Threshold</label><input name=threshold id=threshold></div><div><label>Target</label><input name=target placeholder="blank = any"></div></div><button>Create rule</button></form><script>(function(){{var OPS={opts_json},m=document.getElementById("metric"),o=document.getElementById("op");function u(){{o.innerHTML="";(OPS[m.value]||[]).forEach(function(x){{var e=document.createElement("option");e.value=x;e.textContent=x;o.appendChild(e);}});}}m.addEventListener("change",u);u();}})();</script></div>')
            if resolved:
                body += alert_table(resolved[:10], "Recently resolved")
        self._send(self._page("Alerts", body, sess, flash))

    def _do_alert_rule_add(self, form, sess):
        if not _can(sess["role"], "settings"):
            return self._alerts_page({}, sess, flash="Not permitted.")
        def g(k, d=""):
            return (form.get(k) or [d])[0].strip()
        name = g("name")
        metric = g("metric")
        if not name or metric not in ("port_state","http_status","response_time","tls_expiry","tls_valid"):
            return self._alerts_page({}, sess, flash="Name and a valid monitor are required.")
        self.manager.db.add_rule(name, g("device"), metric, g("target"),
                                 g("op") or "is", g("threshold"), g("severity") or "medium")
        self.manager.db.audit(sess["username"], "alert_rule_add", name, metric)
        return self._redirect("/alerts")

    def _do_alert_rule_delete(self, form, sess):
        if not _can(sess["role"], "settings"):
            return self._alerts_page({}, sess, flash="Not permitted.")
        try:
            self.manager.db.delete_rule(int((form.get("id") or ["0"])[0]))
        except ValueError:
            pass
        return self._redirect("/alerts")

    def _do_smtp_test(self, form, sess):
        if not _can(sess["role"], "settings"):
            return self._settings_page_v2(sess, q={"section": ["email"]}, flash="Not permitted.")
        from . import mailer
        pw, tok = mailer.resolve_auth(self.manager)
        ok, msg = mailer.send_mail(self.manager.settings,
                                   "NetConfig SMTP test",
                                   "This is a test email from NetConfig alerts.",
                                   password=pw, oauth_token=tok)
        return self._settings_page_v2(
            sess, q={"section": ["email"]},
            flash=("Test email " + ("sent: " if ok else "failed: ") + msg))

    def _do_oauth_test(self, form, sess):
        if not _can(sess["role"], "settings"):
            return self._settings_page_v2(sess, q={"section": ["email"]}, flash="Not permitted.")
        from . import oauth
        secret = None
        try:
            if self.manager.vault_ready():
                secret = self.manager.vault.get_secret(oauth.O365_SECRET).get("client_secret")
        except Exception:
            secret = None
        if not self.manager.vault_ready():
            return self._settings_page_v2(
                sess, q={"section": ["email"]},
                flash="Unlock the vault first (the client secret is stored there).")
        tok, err = oauth.get_token(self.manager.settings, secret, use_cache=False)
        if tok:
            msg = "O365 OAuth OK \u2014 access token acquired from Entra."
        else:
            msg = "O365 OAuth failed: " + (err or "unknown error")
        return self._settings_page_v2(sess, q={"section": ["email"]}, flash=msg)
