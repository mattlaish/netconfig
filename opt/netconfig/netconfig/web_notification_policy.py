"""Notification policy preview/editing and duty-review handoff for the console.

Split from web.py without behaviour change. Policy edits remain explicit,
reviewed and audited; nothing here sends a notification.
"""
import html
import json
import secrets
import time

from . import workspaces
from .users import can as _can
from .web_security_runtime import _SESSIONS, _SESSIONS_LOCK
from .web_ui import _fmt_ts


class WebNotificationPolicyMixin:
    def _notification_policy_page(self,q,sess):
        """Preview and explicitly delegated policy editing; no delivery side effect."""
        if not _can(sess["role"],"settings"):
            return self._send("Forbidden",403,"text/plain")
        if not workspaces.visible(self.manager,"alerts"):
            return self._workspace_off("alerts",sess)
        from . import notification_policy as policy, notification_receipts as receipts
        headers=[("Cache-Control","no-store")]
        body='<div class=panel><h2>Notification policy preview</h2><p>Preview does not send mail or change policy. Editing requires explicit OS delegation.</p><form method=get action="/notification-policy"><label>Existing alert ID</label><input type=number name=id min=1 max=2147483647 required><button>Preview effective policy</button></form></div>'
        body+='<div class=panel><h2>HTTPS companion delivery and email actions</h2><p>Companion delivery follows confirmed tracked SMTP. Explicit OS independent HTTPS routing uses a fixed alias or reviewed scope-inherited route plan without SMTP. No automatic replay of UNKNOWN.</p><form method=post action="/notification-policy">'+self._csrf_field()+'<label>Delivery ID</label><input type=number name=delivery min=1 max=2147483647 required><button name=action value=revoke_email_actions>Revoke unused email actions</button></form></div>'
        if getattr(self.manager.db.conn,'dialect','sqlite') in {'sqlite','postgres'}:
            delivery_id=(q.get('delivery') or [''])[0]
            if delivery_id.isascii() and delivery_id.isdigit() and len(delivery_id)<=10:
                records=self.manager.db.conn.execute('SELECT alias,kind,state,attempts FROM notification_https_deliveries WHERE delivery_id=? ORDER BY alias LIMIT 3',(int(delivery_id),)).fetchall()
                attempts=self.manager.db.conn.execute('SELECT alias,attempt,state,status,completed_ts FROM notification_https_attempts WHERE delivery_id=? ORDER BY alias,attempt LIMIT 9',(int(delivery_id),)).fetchall()
                independent=self.manager.db.conn.execute('SELECT alias,config_proof FROM notification_https_independent WHERE delivery_id=?',(int(delivery_id),)).fetchone()
                body+='<div class=panel><h3>HTTPS submission history</h3><pre>'+html.escape(json.dumps({'independent_route':dict(independent) if independent else None,'deliveries':[dict(r) for r in records],'attempts':[dict(r) for r in attempts]},indent=2))+'</pre><p>Acceptance is endpoint response, not downstream channel delivery.</p></div>'
                from . import notification_reconciliation as reconciliation
                body+=reconciliation.https_render(self.manager.db.conn,int(delivery_id),independent,attempts,self._csrf_field())
        body+='<div class=panel><h2>Recipient submission history</h2><form method=get action="/notification-policy"><label>Delivery ID</label><input type=number name=delivery min=1 max=2147483647 required><button>View recipients</button></form><p>Accepted means submission server accepted the message, not mailbox delivery.</p></div>'
        delivery=(q.get("delivery") or [""])[0]
        if delivery:
            if not delivery.isascii() or not delivery.isdigit() or len(delivery)>10 or not 1<=int(delivery)<=2147483647:
                return self._send("Invalid delivery ID",400,"text/plain",headers=headers)
            from . import notification_reconciliation as reconciliation
            body+=reconciliation.render_legacy(self.manager.db.conn,int(delivery))
            rows=receipts.records(self.manager.db.conn,int(delivery))
            body+='<div class=panel><table><tr><th>Recipient</th><th>Submission state</th><th>Attempts</th><th>SMTP code</th></tr>'+''.join(
                f'<tr><td>{html.escape(r["recipient"])}</td><td>{html.escape(r["state"])}</td><td>{r["attempts"]}</td><td>{r["smtp_code"] if r["smtp_code"] is not None else "—"}</td></tr>' for r in rows[:32])+'</table>'+('' if rows else '<p>No individual receipt evidence.</p>')+'</div>'
            if rows:
                attempts=self.manager.db.conn.execute("SELECT * FROM notification_recipient_attempts WHERE delivery_id=? ORDER BY attempt DESC,recipient LIMIT 65",(int(delivery),)).fetchall()
                body+='<div class=panel><h3>Most recent submission attempts (64)</h3><table><tr><th>Recipient</th><th>Attempt</th><th>Admitted</th><th>Completed</th><th>Outcome</th><th>SMTP code</th></tr>'+''.join(
                    f'<tr><td>{html.escape(r["recipient"])}</td><td>{r["attempt"]}</td><td>{_fmt_ts(r["admitted_ts"])}</td><td>{_fmt_ts(r["completed_ts"]) if r["completed_ts"] is not None else "Unknown"}</td><td>{html.escape(r["state"])}</td><td>{r["smtp_code"] if r["smtp_code"] is not None else "—"}</td></tr>' for r in attempts[:64])+'</table>'+('<p>Older attempts retained; display truncated.</p>' if len(attempts)>64 else '')+'</div>'

                from . import notification_reconciliation as reconciliation
                body+=reconciliation.render(self.manager.db.conn,int(delivery),attempts,self._csrf_field())

        try:
            config=policy.read(self.manager.settings,self.manager.db.conn)
            if policy.web_enabled() and getattr(self.manager.db.conn,"dialect","sqlite") in {"sqlite","postgres"}:
                raw,revision=policy._authority(self.manager.settings,self.manager.db.conn)
                body+=('<div class=panel><h2>Review and edit notification policy</h2>'
                    '<p>OS administrator has delegated policy editing. SMTP allow-list remains authoritative. No mail is sent by this form.</p>'
                    f'<p>Current authority: {html.escape(revision)}</p><form method=post action="/notification-policy">{self._csrf_field()}'
                    f'<label>Policy JSON</label><textarea name=policy rows=18 maxlength=16384 required>{html.escape(json.dumps(json.loads(raw),indent=2,ensure_ascii=True))}</textarea>'
                    '<button name=action value=review>Review policy</button></form></div>')
                from . import notification_rotation_web as rotation_web
                body+=rotation_web.editor(self.manager,raw,revision,self._csrf_field())
                from . import notification_escalation_web
                body+=notification_escalation_web.editor(self.manager,raw,revision,self._csrf_field())
                from . import notification_schedule_web
                body+=notification_schedule_web.editor(self.manager,raw,revision,self._csrf_field())
                entries=json.loads(raw).get('scope_overrides',[])
                if entries:
                    options=''.join(f'<option value="{i}">'+html.escape(entry['scope']+' / '+entry['target'])+'</option>' for i,entry in enumerate(entries))
                    body+='<div class=panel><h3>Edit an existing scoped rotation or escalation</h3><form method=get action="/notification-policy"><select name=scope_index>'+options+'</select><button>Open scoped editors</button></form></div>'
                    index=(q.get('scope_index') or [''])[0]
                    if index.isascii() and index.isdigit() and len(index)<=2 and int(index)<len(entries):
                        body+=rotation_web.editor(self.manager,raw,revision,self._csrf_field(),int(index))
                        body+=notification_escalation_web.editor(self.manager,raw,revision,self._csrf_field(),int(index))
                revisions=self.manager.db.conn.execute("SELECT revision,actor,created_ts,body_digest FROM notification_policy_revisions ORDER BY revision DESC LIMIT 20").fetchall()
                retained_count=self.manager.db.conn.execute("SELECT COUNT(*) AS n FROM notification_policy_revisions").fetchone()["n"]
                body+=f'<p>Retained policy revisions: {retained_count}. Keep the latest 128 and older referenced revisions. Cleanup is bounded and refused if historical references cannot be established.</p>'
                body+='<div class=panel><h2>Recent policy revisions</h2><table><tr><th>Revision</th><th>Actor</th><th>Saved</th><th>Digest</th></tr>'+''.join(f'<tr><td>{r["revision"]}</td><td>{html.escape(r["actor"])}</td><td>{_fmt_ts(r["created_ts"])}</td><td>{html.escape(r["body_digest"])}</td></tr>' for r in revisions)+'</table></div>' 
            if config is None:
                body+='<p>Optional policy is off; legacy routing remains active.</p>' 
            elif getattr(self.manager.db.conn,"dialect","sqlite") not in {"sqlite","postgres"}:
                body+='<p>Optional policy unsupported on this database; delivery deferred.</p>'
            else:
                body+=f'<p>Timezone: {html.escape(config["timezone"])}; weekly shifts: {len(config["shifts"])}; holiday overrides: {len(config["holidays"])}; scoped overrides: {len(config["scoped"])}.</p>'
                raw=(q.get("id") or [""])[0]
                if raw:
                    if not raw.isascii() or not raw.isdigit() or len(raw)>10 or not 1<=int(raw)<=2147483647:
                        return self._send("Invalid alert ID",400,"text/plain",headers=headers)
                    alert=self.manager.alert_lifecycle.get(int(raw))
                    if not alert:
                        return self._send("Alert not found",404,"text/plain",headers=headers)
                    effective=policy.effective(self.manager,config,alert)
                    now=time.time()
                    recipients,label=policy.route(effective,"ALERT_OPEN",now)
                    sources=effective.get("scope_sources",{})
                    bindings=policy.bindings_for_alert(self.manager,alert)
                    if policy.web_enabled():
                        body+='<div class=panel><h3>Current exact scope identities</h3><p>Use a current scope, target and binding in scope_overrides. A stale binding never transfers authority.</p><pre>'+html.escape(json.dumps([dict(scope=k,target=t,binding=b) for k,t,b in bindings],indent=2))+'</pre></div>'
                    opening=policy._latest_open(self.manager.db.conn,alert["id"])
                    verdict=policy.down_delay(self.manager.alert_lifecycle,alert,now,effective["down_delay_seconds"],since=opening["created_ts"] if opening else None)
                    body+=('<div class=panel><h2>Effective policy now</h2>'
                        f'<p>Alert #{alert["id"]} · {html.escape(alert["device"])} · {html.escape(alert["state"])}</p>'
                        f'<p>Down delay: {effective["down_delay_seconds"]} seconds ({html.escape(sources.get("down_delay_seconds","global"))}); evidence: {html.escape(verdict)}.</p>'
                        f'<p>Fallback source: {html.escape(sources.get("fallback","global"))}.</p>'
                        f'<p>Recovery delay: {effective["recovery_delay_seconds"]} seconds; repeat: {effective["repeat_seconds"]}; max repeats: {effective["max_repeats"]}; escalation: {effective["escalation_seconds"]}; timezone: {html.escape(effective["timezone"])}.</p>'
                        f'<p>Effective field origins: {html.escape(json.dumps(sources,sort_keys=True))}.</p>' 
                        f'<p>Opening route (SMTP policy preview only): {html.escape(label)}; recipients: {html.escape(", ".join(recipients) or "None — deferred")}.</p>'
                        '<p>Preview only; maintenance, notification pauses, current state, queue deadline and authorization are rechecked by the delivery path. No delivery guarantee.</p></div>')
                    from . import notification_escalation_web
                    body+=notification_escalation_web.route_review(effective,recipients,label,opening,alert["state"],
                        bool(self.manager.settings.get("operational_notifications_enabled")))
        except (ValueError,TypeError,RecursionError,OverflowError):
            body+='<p>Notification policy or scope invalid; delivery deferred. Review OS configuration.</p>'
        return self._send(self._page("Notification policy",body,sess),headers=headers)

    def _stage_duty_review(self,sess,inputs,digest):
        # A preview ticket is not a policy review stamp or an approval token.
        # Keep only one request-local proposal per existing authenticated session.
        sid,current=self._session()
        with _SESSIONS_LOCK:
            if current is not sess or _SESSIONS.get(sid) is not sess or sess.get("role")!="admin":
                raise ValueError("Session changed; preview again.")
            sess.pop("duty_policy_handoff",None)
            if digest is None:
                return None
            token=secrets.token_hex(32)
            sess["duty_policy_handoff"]=(token,time.monotonic()+300,inputs,digest)
            return token

    def _consume_duty_review(self,form,sess):
        import sqlite3
        from . import duty_policy_draft
        if set(form)!={"csrf","action","ticket"} or any(len(v)!=1 for v in form.values()) or form["action"]!=["policy-handoff"]:
            raise ValueError("Invalid duty review handoff form.")
        sid,current=self._session()
        with _SESSIONS_LOCK:
            if current is not sess or _SESSIONS.get(sid) is not sess or sess.get("role")!="admin":
                raise ValueError("Session changed; preview again.")
            ticket=sess.get("duty_policy_handoff")
            if not ticket or not secrets.compare_digest(form["ticket"][0],ticket[0]) or time.monotonic()>=ticket[1]:
                raise ValueError("Duty review handoff expired or not authorized in this session.")
            sess.pop("duty_policy_handoff",None)
            prior=sess.get("notification_policy_review")
        try:
            reviewed=duty_policy_draft.formal_review(self.manager,sess["username"],ticket[2],ticket[3])
        except (PermissionError,RuntimeError,sqlite3.Error):
            raise ValueError("Duty review unavailable; preview again.") from None
        return reviewed,prior,(ticket[2],ticket[3])

    def _notification_policy_action(self,form,sess,*,duty_handoff=False):
        from . import notification_policy as policy
        headers=[("Cache-Control","no-store")]
        if sess.get("role")!="admin":
            return self._send("Forbidden",403,"text/plain",headers=headers)
        if not workspaces.visible(self.manager,"alerts"):
            return self._workspace_off("alerts",sess)
        try:
            if form.get("action")==["revoke_email_actions"]:
                from . import notification_email_actions
                if set(form)!={"csrf","action","delivery"} or any(len(v)!=1 for v in form.values()) or not form["delivery"][0].isascii() or not form["delivery"][0].isdigit() or len(form["delivery"][0])>10:
                    raise ValueError("Invalid delivery identity")
                notification_email_actions.revoke(self.manager,int(form["delivery"][0]),sess)
                return self._send(self._page("Email actions revoked",'<p>Unused email actions revoked.</p><a href="/notification-policy">Return to policy</a>',sess),headers=headers)
            if form.get("action") in (["https_observation"],["https_incomplete_observation"]):
                from . import notification_reconciliation as reconciliation
                delivery_id=reconciliation.https_submit(self.manager,form,sess["username"])
                return self._send(self._page("Observation recorded",f'<p>Operator observation recorded; HTTPS state unchanged.</p><a href="/notification-policy?delivery={delivery_id}">Return to delivery</a>',sess),headers=headers)
            if form.get("action") in (["unknown_observation"],["incomplete_observation"]):
                from . import notification_reconciliation as reconciliation
                delivery_id=reconciliation.submit(self.manager,form,sess["username"])
                return self._send(self._page("Observation recorded",f'<p>Operator observation recorded; SMTP state unchanged.</p><a href="/notification-policy?delivery={delivery_id}">Return to delivery</a>',sess),headers=headers)
            duty_reviewed=None
            if duty_handoff:
                duty_reviewed,prior_review,duty_source=self._consume_duty_review(form,sess)
                raw,_,base_revision=duty_reviewed
                form={"csrf":form.get("csrf",[]),"action":["review"],"policy":[raw]}
            elif form.get("action")==["schedule_review"]:
                from . import notification_schedule_web
                raw,base_revision=notification_schedule_web.proposal(self.manager,form)
                form={"csrf":form.get("csrf",[]),"action":["review"],"policy":[raw]}
            elif form.get("action")==["escalation_review"]:
                from . import notification_escalation_web
                raw,base_revision=notification_escalation_web.proposal(self.manager,form)
                form={"csrf":form.get("csrf",[]),"action":["review"],"policy":[raw]}
            elif form.get("action")==["rotation_review"]:
                from . import notification_rotation_web as rotation_web
                raw,base_revision=rotation_web.proposal(self.manager,form)
                form={"csrf":form.get("csrf",[]),"action":["review"],"policy":[raw]}
            else:
                base_revision=None
            if any(len(v)!=1 for v in form.values()) or set(form)-{"csrf","action","policy","review"}:
                raise ValueError("Invalid notification policy form.")
            action=(form.get("action") or [""])[0]
            raw=(form.get("policy") or [""])[0]
            if action=="review" and "review" not in form:
                body,stamp,revision=duty_reviewed if duty_handoff else policy.review(self.manager,raw)
                if base_revision is not None and revision!=base_revision:
                    raise ValueError("Policy editor is stale; reopen policy.")
                rendered=html.escape(json.dumps(json.loads(body),indent=2,ensure_ascii=True))
                token=secrets.token_hex(32)
                if duty_handoff and not workspaces.visible(self.manager,"alerts"):
                    raise ValueError("Alerts workspace changed; preview again.")
                sid,current=self._session()
                with _SESSIONS_LOCK:
                    if current is not sess or _SESSIONS.get(sid) is not sess or sess.get("role")!="admin":
                        raise ValueError("Session changed; review again.")
                    if duty_handoff and (sess.get("notification_policy_review") is not prior_review or "duty_policy_handoff" in sess):
                        raise ValueError("Another review changed this session; preview again.")
                    sess["notification_policy_review"]=(token,stamp,time.monotonic()+300) + ((duty_source,) if duty_handoff else ())
                origin=('<p>From local duty planning: explicit human policy review only. No policy saved and no notification sent. '
                        'A separate manual Save rechecks the exact duty source and policy authority before committing. '
                        'Downstream HTTPS and escalation effects have not been evaluated.</p>') if duty_handoff else ''
                page=('<div class=panel><h2>Confirm reviewed notification policy</h2>'
                      f'<p>Previous authority: {html.escape(revision)}</p>{origin}<pre>{rendered}</pre>'
                      f'<form method=post action="/notification-policy">{self._csrf_field()}'
                      f'<input type=hidden name=review value="{token}">'
                      f'<textarea name=policy hidden>{html.escape(body)}</textarea>'
                      '<button name=action value=save>Save reviewed policy</button></form></div>')
                return self._send(self._page("Review notification policy",page,sess),headers=headers)
            if action=="save":
                token=(form.get("review") or [""])[0]
                sid,current=self._session()
                with _SESSIONS_LOCK:
                    if current is not sess or _SESSIONS.get(sid) is not sess or sess.get("role")!="admin":
                        raise ValueError("Session changed; review again.")
                    reviewed=sess.get("notification_policy_review")
                    if not reviewed or not secrets.compare_digest(token,reviewed[0]) or time.monotonic()>=reviewed[2]:
                        raise ValueError("Review expired or not authorized in this session.")
                    sess.pop("notification_policy_review",None)
                if len(reviewed)==4:
                    from . import duty_policy_draft
                    inputs,proposal_digest=reviewed[3]
                    revision=duty_policy_draft.save_reviewed_duty(self.manager,sess["username"],raw,reviewed[1],reviewed[2],inputs,proposal_digest)
                elif len(reviewed)==3:
                    revision=policy.save(self.manager,raw,reviewed[1],sess["username"])
                else:
                    raise ValueError("Review expired or invalid; review again.")
                return self._send(self._page("Notification policy saved",f'<p>Saved revision {revision}.</p><a href="/notification-policy">Return to policy</a>',sess),headers=headers)
            raise ValueError("Review notification policy before saving.")
        except (ValueError,TypeError,RecursionError,OverflowError) as exc:
            return self._send(self._page("Notification policy refused",'<p>'+html.escape(str(exc)[:500])+'</p>',sess),400,headers=headers)
