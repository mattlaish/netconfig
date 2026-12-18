"""Administrator-only planning UI; no live notification integration."""
import csv
from datetime import datetime
import html
import io
import sqlite3
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

from . import workspaces
from .duty_planning_local import ACTIONS, LocalDutyPlanning, month_rows, supported, MAX_REVISIONS
from .web_evidence import _csv_cell
from . import duty_policy_draft


def e(value):
    return html.escape(str(value if value is not None else ''), quote=True)


def _options(items):
    return ''.join(f'<option value="{e(k)}">{e(v["label"])}</option>' for k,v in sorted(items.items(),key=lambda kv:kv[1]['label'].casefold()) if v['active'])


def _csv(rows, columns):
    stream=io.StringIO(newline=''); w=csv.writer(stream)
    w.writerow(columns)
    for row in rows:
        w.writerow([_csv_cell(v) for v in row])
    return '\ufeff'+stream.getvalue()


class WebDutyPlanningMixin:
    def _duty_error(self,sess,message,status):
        return self._send(self._page('Local duty planning', f'<p class="err">{e(message)}</p><a href="/duty-planning">Return to local duty planning</a>',sess),status,headers=[('Cache-Control','no-store')])

    def _duty_allowed(self,sess):
        if sess.get('role')!='admin':
            self._duty_error(sess,'Administrator required.',403); return False
        if not workspaces.visible(self.manager,'alerts'):
            self._workspace_off('alerts',sess); return False
        if not supported(self.manager.db) or self.manager.settings.get('core_db_backend','sqlite')!='sqlite':
            self._duty_error(sess,'Local duty planning requires SQLite. PostgreSQL / HA are not qualified.',403); return False
        return True

    def _duty_form(self,action,revision,month,controls,button,fields=None):
        fields={**(fields or {}),'action':action,'revision':revision,'month':month}
        hidden=''.join(f'<input type="hidden" name="{e(k)}" value="{e(v)}">' for k,v in fields.items())
        return f'<form method="post" action="/duty-planning">{self._csrf_field()}{hidden}{controls}<button>{e(button)}</button></form>'

    def _duty_page(self,q,sess):
        if not self._duty_allowed(sess):
            return
        try:
            if set(q)-{'month','revision','format'} or any(len(v)!=1 for v in q.values()):
                raise ValueError('Invalid filter.')
            fmt=(q.get('format') or [''])[0]
            if fmt not in ('','csv','exchanges'):
                raise ValueError('Invalid format.')
            data=LocalDutyPlanning(self.manager.db).snapshot(sess['username'],(q.get('revision') or [None])[0])
            s=data['state']; rev=data['revision']; viewed=data['view_revision']; editing=rev==viewed
            month=(q.get('month') or [datetime.now(ZoneInfo(s['timezone'])).strftime('%Y-%m')])[0]
            rows=month_rows(s,month)
        except PermissionError:
            return self._duty_error(sess,'Administrator required.',403)
        except (ValueError,RuntimeError):
            return self._duty_error(sess,'Invalid or unavailable local planning data.',400)
        if fmt:
            if fmt=='csv':
                body=_csv(([viewed,s['timezone'],r['day'],r['team'],r['person'],r['status'],r['holiday']] for r in rows),['Revision','Time zone','Date','Team','Person label','Administrative status','Holiday'])
            else:
                body=_csv(([viewed,s['timezone'],k,s['teams'][x['team']]['label'],x['day_a'],s['people'][x['person_a']]['label'],x['day_b'],s['people'][x['person_b']]['label'],x['state'],(x['confirm_a'] or {}).get('actor',''),(x['confirm_a'] or {}).get('at',''),(x['confirm_b'] or {}).get('actor',''),(x['confirm_b'] or {}).get('at',''),x['resolved_by'],x['resolved']] for k,x in s['exchanges'].items() if x['day_a'].startswith(month) or x['day_b'].startswith(month)),['Revision','Time zone','Exchange ID','Team','Date A','Person A','Date B','Person B','Administrative state','A recorded by','A recorded at UTC','B recorded by','B recorded at UTC','Resolved by','Resolved at UTC'])
            return self._send(body,ctype='text/csv; charset=utf-8',headers=[('Cache-Control','no-store'),('Content-Disposition','attachment; filename="local-duty-'+fmt+'.csv"')])
        form=lambda a,c,b,f=None:self._duty_form(a,rev,month,c,b,f) if editing else ''
        base={'month':month,'revision':viewed}
        link=lambda fmt:'/duty-planning?'+urlencode({**base,'format':fmt})
        person_options=_options(s['people']); team_options=_options(s['teams'])
        team_select=f'<label>Team<select name="team" required>{team_options}</select></label>'
        day_input='<label>Date<input type="date" name="day" required></label>'
        assigned=sum(r['status']=='Assigned draft' for r in rows)
        body=('<div class="panel"><h2>Administrative draft only</h2><p>Not a live notification schedule. No email addresses, account binding, self-service consent, policy publication or notification delivery. '
              'Confirmation is an administrator-recorded statement, not proof of personal consent. Do not enter credentials or contact details.</p>'
              f'<p>Revision {viewed} (current {rev}); history limit {MAX_REVISIONS}, no automatic purge. Time zone: {e(s["timezone"])}. Daily draft slots only, no intraday or automatic rotation.</p>'
              f'<form method="get" action="/duty-planning"><input type="hidden" name="revision" value="{viewed}"><label>Month<input type="month" name="month" value="{e(month)}" required></label><button>View month</button></form>'
              f'<p><a href="{e(link("csv"))}">Export draft month CSV</a> · <a href="{e(link("exchanges"))}">Export month exchange history CSV</a> · <a href="/duty-planning">Current draft</a></p>')
        if not editing:
            body+='<p>Historical view — read-only.</p>'
        if editing:
            body+=form('timezone',f'<label>Planning time zone (before dates are recorded)<input name="timezone" maxlength="80" value="{e(s["timezone"])}" required></label>','Set time zone')
        body+='</div><div class="panel"><h2>Local teams and people</h2>'
        body+=form('team-add','<label>Team label<input name="label" maxlength="100" required></label>','Add team')
        if team_options:
            body+=form('person-add',team_select+'<label>Person label<input name="label" maxlength="100" required></label>','Add person')
        body+='<table><tr><th>Team</th><th>State</th><th>Action</th></tr>'
        for tid,t in s['teams'].items():
            active=t['active']; body+=f'<tr><td>{e(t["label"])}</td><td>{"Active" if active else "Inactive"}</td><td>'+form('team-state','','Deactivate' if active else 'Reactivate',{'team':tid,'active':'no' if active else 'yes'})+'</td></tr>'
        body+='</table><table><tr><th>Person</th><th>Team</th><th>State</th><th>Action</th></tr>'
        for pid,p in s['people'].items():
            active=p['active']; body+=f'<tr><td>{e(p["label"])}</td><td>{e(s["teams"][p["team"]]["label"])}</td><td>{"Active" if active else "Inactive"}</td><td>'+form('person-state','','Deactivate' if active else 'Reactivate',{'person':pid,'active':'no' if active else 'yes'})+'</td></tr>'
        body+='</table><p>Assigned people and teams cannot be deactivated until current draft references are removed. History remains.</p></div>'
        body+=f'<div class="panel"><h2>Monthly draft — {e(month)}</h2><p>Assigned slots: {assigned}; unassigned slots: {len(rows)-assigned}. One daily slot per active team; holidays are labels, not exclusions. No active teams means coverage is not established.</p>'
        if team_options and person_options:
            body+=form('assign',team_select+day_input+f'<label>Person<select name="person" required>{person_options}</select></label>','Set draft assignment')
        body+=form('holiday-set',day_input+'<label>Holiday label<input name="label" maxlength="100" required></label>','Record holiday')
        body+='<table><tr><th>Date</th><th>Team</th><th>Person</th><th>Holiday</th><th>Draft state</th><th>Action</th></tr>'
        for r in rows:
            body+=f'<tr><td>{e(r["day"])}</td><td>{e(r["team"])}</td><td>{e(r["person"])}</td><td>{e(r["holiday"])}</td><td>{e(r["status"])}</td><td>'+ (form('unassign','','Remove draft assignment',{'team':r['team_id'],'day':r['day']}) if r['person_id'] else '')+'</td></tr>'
        body+='</table><h3>Month holidays</h3>'
        for day,label in s['holidays'].items():
            if day.startswith(month):
                body+=f'<p>{e(day)} — {e(label)}</p>'+form('holiday-remove','','Remove holiday',{'day':day})
        body+='</div><div class="panel"><h2>Administrative shift exchange</h2><p>Approval swaps two dates in this draft only. Resolve pending exchanges before editing their assignments or restoring a draft.</p>'
        if team_options:
            body+=form('exchange-create',team_select+'<label>Date A<input type="date" name="day_a" required></label><label>Date B<input type="date" name="day_b" required></label>','Record exchange request')
        for ident,x in s['exchanges'].items():
            if not (x['day_a'].startswith(month) or x['day_b'].startswith(month) or x['state']=='Pending'):
                continue
            body+=f'<div class="panel"><p>{e(x["state"])} — {e(s["teams"][x["team"]]["label"])}: {e(x["day_a"])} {e(s["people"][x["person_a"]]["label"])} ↔ {e(x["day_b"])} {e(s["people"][x["person_b"]]["label"])}. Created by {e(x["created_by"])} at {e(x["created"])} UTC.</p>'
            for side in ('a','b'):
                rec=x['confirm_'+side]
                body+=f'<p>Side {side.upper()} administrative confirmation: '+(f'{e(rec["actor"])} at {e(rec["at"])}' if rec else 'Not recorded')+'</p>'
                if not rec and x['state']=='Pending':
                    body+=form('exchange-confirm','',f'Record side {side.upper()} confirmation',{'exchange':ident,'side':side})
            if x['state']=='Pending':
                for decision in ('Approved','Rejected','Cancelled'):
                    if decision!='Approved' or (x['confirm_a'] and x['confirm_b']):
                        body+=form('exchange-resolve','',decision+' (draft only)',{'exchange':ident,'decision':decision})
            else: body+=f'<p>Resolved by {e(x["resolved_by"])} at {e(x["resolved"])}.</p>'
            body+='</div>'
        body+='</div><div class="panel"><h2>Revision history</h2><p>Restore as a new revision of assignments, holidays and time zone only; identities and exchange history are not rolled back.</p><table><tr><th>Revision</th><th>UTC</th><th>Actor</th><th>Action</th><th>Restore</th></tr>'
        for h in data['history']:
            url='/duty-planning?'+urlencode({'month':month,'revision':h['revision']})
            body+=f'<tr><td><a href="{e(url)}">{h["revision"]}</a></td><td>{e(h["saved_at"])}</td><td>{e(h["actor"])}</td><td>{e(h["action"])}'+(f' from {h["restored_from"]}' if h['restored_from'] else '')+'</td><td>'+(form('restore','','Restore planning only',{'from_revision':h['revision']}) if h['revision']<rev else '')+'</td></tr>'
        body+='</table></div>'
        if editing:
            body+=self._duty_policy_form(sess, rev, month)
        return self._send(self._page('Local duty planning',body,sess),headers=[('Cache-Control','no-store')])

    def _duty_policy_form(self,sess,rev,month):
        body=('<div class="panel"><h2>Notification policy draft review</h2>'
              '<p>Unsubmitted global SMTP date-override review only. An explicit roster selection is not an identity binding or proof of personal consent. '
              'Each proposed date replaces the full day’s normal rotation, weekly and fallback routing for non-escalation SMTP notifications. '
              'Scoped policies, conflicting existing overrides, pending exchanges and missing assignments block the whole proposal. '
              'No policy save or delivery. No HTTPS/escalation fields are proposed; downstream effects of any later publication are not evaluated.</p>')
        try:
            ctx=duty_policy_draft.form_context(self.manager,sess['username'])
            if ctx['revision']!=rev:
                raise ValueError('Planning revision changed; reload.')
        except (ValueError,PermissionError,RuntimeError,sqlite3.Error) as exc:
            return body+f'<p>{e(exc) if isinstance(exc,ValueError) else "Draft review unavailable."}</p></div>'
        body+=f'<p>Team: {e(ctx["team"])} · Time zone: {e(ctx["timezone"])} · Policy authority: {e(ctx["authority"])}</p>'
        controls='<label>First date<input type="date" name="start" required></label><label>Last date<input type="date" name="end" required></label>'
        choices='<option value="">Not selected</option>'+''.join(f'<option value="{e(k)}">{e(k)}</option>' for k in ctx['roster'])
        for ident,label in ctx['people'].items():
            controls+=f'<label>{e(label)} — existing roster label<select name="map_{e(ident)}">{choices}</select></label>'
        return body+self._duty_form('policy-draft',rev,month,controls,'Validate unsubmitted policy draft',{'base':ctx['base']})+'</div>'

    def _duty_policy_action(self,val,sess):
        if self.headers.get('Content-Type','').split(';',1)[0].strip().lower()!='application/x-www-form-urlencoded':
            raise ValueError('Use the existing policy draft form.')
        fixed={'action','csrf','revision','month','base','start','end'}
        if not fixed<=set(val) or any(not k.startswith('map_') for k in set(val)-fixed):
            raise ValueError('Invalid draft review fields.')
        month_rows({'teams':{},'slots':{},'holidays':{},'people':{}},val['month'])
        inputs={k:val[k] for k in ('revision','base','start','end')}
        inputs['mapping']={k[4:]:val[k] for k in set(val)-fixed}
        result, digest=duty_policy_draft.preview_handoff(self.manager,sess['username'],**inputs)
        ticket=self._stage_duty_review(sess,inputs,digest)
        ctx=result['context']
        body=('<div class="panel"><h2>Unsubmitted notification policy difference review</h2>'
              f'<p>Planning revision {ctx["revision"]} · Policy authority {e(ctx["authority"])} · {e(ctx["timezone"])}</p>'
              f'<p>{e(result["validation"])}. Proposed new date overrides: {result["added"]}.</p>'
              '<p>Global, all-day non-escalation SMTP rules only; existing scoped policies are excluded. '
              'Local holiday labels do not create holds. Confirmations are administrative records, not personal consent. No evaluation of downstream publication effects. '
              'No saved policy, approval token or notification. This comparison is a snapshot, not current delivery evidence.</p>'
              '<table><tr><th>Date</th><th>Local person / holiday label</th><th>Current declared rule</th><th>Proposed roster label</th><th>Difference</th></tr>')
        for row in result['rows']:
            body+=f'<tr><td>{e(row["date"])}</td><td>{e(row["person"])} / {e(row["holiday_label"])}</td><td>{e(row["current"])}</td><td>{e(row["proposed"])}</td><td>{e(row["status"])}</td></tr>'
        body+='</table>'
        if ticket:
            body+=('<p>Explicitly open the existing formal policy review. This replaces any previous pending formal review in this session. '
                   'The existing separate Save reviewed policy action is not performed here. It rechecks the reviewed duty source; later planning changes require a new review.</p>'
                   '<form method="post" action="/duty-planning">'+self._csrf_field()+
                   f'<input type="hidden" name="action" value="policy-handoff"><input type="hidden" name="ticket" value="{e(ticket)}">'
                   '<button>Open formal policy review (no save)</button></form>')
        body+='<p><a href="/duty-planning">Reopen current local planning</a></p></div>'
        return self._send(self._page('Unsubmitted notification policy draft',body,sess),headers=[('Cache-Control','no-store')])

    def _duty_action(self,form,sess):
        if not self._duty_allowed(sess):
            return
        try:
            if any(len(v)!=1 for v in form.values()):
                raise ValueError('Duplicate field.')
            val={k:v[0] for k,v in form.items()}; action=val.get('action')
            if action=='policy-handoff':
                if (set(val)!={'action','csrf','ticket'} or
                        self.headers.get('Content-Type','').split(';',1)[0].strip().lower()!='application/x-www-form-urlencoded'):
                    raise ValueError('Invalid duty review handoff form.')
                return self._notification_policy_action(form,sess,duty_handoff=True)
            if action=='policy-draft':
                try:
                    return self._duty_policy_action(val,sess)
                except (RuntimeError,sqlite3.Error):
                    return self._duty_error(sess,'Draft review unavailable.',400)
            if action not in ACTIONS or set(val)!=ACTIONS[action]|{'csrf','action','revision','month'}:
                raise ValueError('Invalid fields.')
            month_rows({'teams':{},'slots':{},'holidays':{},'people':{}},val['month'])
            LocalDutyPlanning(self.manager.db).change(sess['username'],val['revision'],action,**{k:val[k] for k in ACTIONS[action]})
        except PermissionError:
            return self._duty_error(sess,'Administrator required.',403)
        except ValueError as exc:
            return self._duty_error(sess,str(exc),400)
        return self._redirect('/duty-planning?'+urlencode({'month':val['month']}),headers=[('Cache-Control','no-store')])
