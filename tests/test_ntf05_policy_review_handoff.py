"""Local synthetic policy review handoff; never dispatch or publish a policy."""
import html
import json
import re
import time

import pytest
from netconfig import duty_policy_draft as bridge, notification_policy as policy, mailer, web
from test_ntf05_duty_policy_draft import local, case, console, web_case, configure, A, B, D


def preview(console, token, form):
    status, headers, body = console.request('POST', '/duty-planning', form, token=token)
    assert status == 200 and headers['Cache-Control'] == 'no-store'
    match = re.search(r'name="ticket" value="([a-f0-9]{64})"', body)
    return match.group(1) if match else None, body


def post(console, token, ticket, **changes):
    return console.request('POST', '/duty-planning', dict(action='policy-handoff', csrf='ux-csrf', ticket=ticket, **changes), token=token)


def forbid_publication(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail('No policy save, secret resolution or transport permitted')
    monkeypatch.setattr(policy, 'save', forbidden)
    monkeypatch.setattr(mailer, 'send_mail', forbidden)
    monkeypatch.setattr(mailer, 'resolve_auth', forbidden)


def test_exact_preview_to_existing_review_no_write(console, monkeypatch):
    m, sid, planner, form = web_case(console, monkeypatch)
    raw = json.loads(__import__('os').environ[policy.ENV]); before = m.db.conn.total_changes
    old = planner.snapshot('tester'); settings = dict(m.settings); pending = m.db.list_notifications()
    marker = ('prior', 'prior', time.monotonic()+100)
    web._SESSIONS[sid]['notification_policy_review'] = marker
    calls = []; real_review = policy.review
    def observe(manager, body):
        calls.append(body)
        assert manager.db.conn._transaction_depth == 1
        return real_review(manager, body)
    monkeypatch.setattr(policy, 'review', observe); forbid_publication(monkeypatch)
    ticket, page = preview(console, sid, form)
    assert ticket and not calls and 'Open formal policy review (no save)' in page
    assert A not in page and B not in page
    assert web._SESSIONS[sid]['notification_policy_review'] is marker
    rec = web._SESSIONS[sid]['duty_policy_handoff']; assert A not in repr(rec) and B not in repr(rec)
    status, headers, page = post(console, sid, ticket)
    assert status == 200 and headers['Cache-Control'] == 'no-store'
    assert 'Confirm reviewed notification policy' in page and 'No policy saved and no notification sent' in page
    review_token = re.search(r'name=review value="([a-f0-9]{64})"', page).group(1)
    body = html.unescape(re.search(r'<textarea name=policy hidden>(.*?)</textarea>', page, re.S).group(1))
    assert json.loads(body) == dict(raw, holidays={D:[B]}) and calls == [body]
    assert review_token != ticket and web._SESSIONS[sid]['notification_policy_review'][0] == review_token
    assert 'duty_policy_handoff' not in web._SESSIONS[sid]
    assert post(console, sid, ticket)[0] == 400
    assert web._SESSIONS[sid]['notification_policy_review'][0] == review_token
    assert m.db.conn.total_changes == before and old == planner.snapshot('tester') and settings == m.settings
    assert m.db.list_notifications() == pending and not m.db.conn.execute('SELECT * FROM notification_policy_revisions').fetchall()


@pytest.mark.parametrize('mode', ['missing','conflict','unchanged','unmapped'])
def test_no_ticket_for_blocked_or_no_change(console,monkeypatch,mode):
    m,sid,planner,form=web_case(console,monkeypatch)
    old,_=preview(console,sid,form); assert old
    if mode in ('conflict','unchanged'):
        configure(m,monkeypatch,holidays={D:[A if mode=='conflict' else B]})
        ctx=bridge.form_context(m,'tester'); form.update(revision=str(ctx['revision']),base=ctx['base'])
    elif mode=='missing':
        form['end']='2026-12-19'
    else: form={k:v for k,v in form.items() if not k.startswith('map_')}
    forbid_publication(monkeypatch)
    ticket,page=preview(console,sid,form)
    assert ticket is None and 'Open formal policy review (no save)' not in page
    assert 'duty_policy_handoff' not in web._SESSIONS[sid]
    assert post(console,sid,old)[0]==400


@pytest.mark.parametrize('mode',['planning','seed','allowlist','delegation','backend','workspace','disabled'])
def test_drift_after_preview_refused(console,monkeypatch,mode):
    m,sid,planner,form=web_case(console,monkeypatch)
    ticket,_=preview(console,sid,form); assert ticket
    if mode=='planning':
        planner.change('tester',planner.snapshot('tester')['revision'],'holiday-set',day=D,label='Changed')
    elif mode=='seed':
        configure(m,monkeypatch,max_repeats=2)
    elif mode=='allowlist':
        m.settings['smtp_to']+=',c@example.test'
    elif mode=='delegation':
        monkeypatch.delenv(policy.WEB_ENV)
    elif mode=='backend':
        m.settings['core_db_backend']='postgres'
    elif mode=='workspace':
        m.settings['workspace_alerts']='off'
    else: m.users.set_disabled('tester',True)
    forbid_publication(monkeypatch)
    assert post(console,sid,ticket)[0] in (303,400,403)
    assert not web._SESSIONS.get(sid,{}).get('notification_policy_review')
    assert not m.db.conn.execute('SELECT * FROM notification_policy_revisions').fetchall()


def test_form_and_cross_session_rejection(console,monkeypatch):
    m,sid,planner,form=web_case(console,monkeypatch); ticket,_=preview(console,sid,form)
    web._SESSIONS['other-admin']={'username':'tester','role':'admin','csrf':'ux-csrf','created':1.0}
    forbid_publication(monkeypatch)
    assert post(console,'other-admin',ticket)[0]==400
    assert console.request('POST','/duty-planning',{'action':'policy-handoff','ticket':ticket,'csrf':'bad'},token=sid)[0]==403
    assert post(console,sid,[ticket,ticket])[0]==400
    assert post(console,sid,ticket,policy='{}')[0]==400
    assert console.request('POST','/notification-policy',{'action':'policy-handoff','csrf':'ux-csrf','ticket':ticket},token=sid)[0]==400
    assert 'notification_policy_review' not in web._SESSIONS[sid]
    assert post(console,sid,ticket)[0]==200


def test_ticket_expiry_replacement_and_no_direct_save(console,monkeypatch):
    m,sid,planner,form=web_case(console,monkeypatch); first,_=preview(console,sid,form)
    ticket,_=preview(console,sid,form); assert first!=ticket
    forbid_publication(monkeypatch)
    assert post(console,sid,first)[0]==400
    rec=web._SESSIONS[sid]['duty_policy_handoff']; web._SESSIONS[sid]['duty_policy_handoff']=(rec[0],time.monotonic()-1,*rec[2:])
    assert post(console,sid,ticket)[0]==400
    assert console.request('POST','/notification-policy',{'action':'save','csrf':'ux-csrf','review':ticket,'policy':'{}'},token=sid)[0]==400
    assert 'notification_policy_review' not in web._SESSIONS[sid]


@pytest.mark.parametrize('kind',['body','stamp','revision','settings','digest'])
def test_exact_review_authority(case,monkeypatch,kind):
    m,s,t,a,b,raw=case; ctx=bridge.form_context(m,'admin')
    inputs=dict(revision=ctx['revision'],base=ctx['base'],start=D,end=D,mapping={a:'Backup',b:'Primary'})
    result,digest=bridge.preview_handoff(m,'admin',**inputs); assert digest
    real=policy.review
    def changed(manager,body):
        b,stamp,rev=real(manager,body)
        if kind=='body':
            b=policy.canonical(dict(json.loads(b),max_repeats=2))
        elif kind=='stamp':
            stamp='0'*64
        elif kind=='revision':
            rev='wrong'
        elif kind=='settings':
            m.settings['smtp_to']+=',c@example.test'
        return b,stamp,rev
    monkeypatch.setattr(policy,'review',changed); forbid_publication(monkeypatch)
    with pytest.raises(ValueError):
        bridge.formal_review(m,'admin',inputs,'0'*64 if kind=='digest' else digest)
    assert not m.db.conn.execute('SELECT * FROM notification_policy_revisions').fetchall()


def test_policy_review_change_in_same_session_is_not_overwritten(console,monkeypatch):
    m,sid,planner,form=web_case(console,monkeypatch); ticket,_=preview(console,sid,form)
    real=bridge.formal_review; replacement=('another','stamp',time.monotonic()+300)
    def changed(*a,**kw):
        result=real(*a,**kw)
        with web._SESSIONS_LOCK:
            web._SESSIONS[sid]['notification_policy_review']=replacement
        return result
    monkeypatch.setattr(bridge,'formal_review',changed); forbid_publication(monkeypatch)
    assert post(console,sid,ticket)[0]==400
    assert web._SESSIONS[sid]['notification_policy_review'] is replacement


def test_session_removed_during_review_no_token(console,monkeypatch):
    m,sid,planner,form=web_case(console,monkeypatch); ticket,_=preview(console,sid,form)
    real=bridge.formal_review
    def removed(*a,**kw):
        result=real(*a,**kw)
        with web._SESSIONS_LOCK:
            web._SESSIONS.pop(sid,None)
        return result
    monkeypatch.setattr(bridge,'formal_review',removed); forbid_publication(monkeypatch)
    assert post(console,sid,ticket)[0]==400
    assert sid not in web._SESSIONS


def test_workspace_disabled_during_review_no_token(console,monkeypatch):
    m,sid,planner,form=web_case(console,monkeypatch); ticket,_=preview(console,sid,form)
    real=bridge.formal_review
    def changed(*a,**kw):
        result=real(*a,**kw)
        m.settings['workspace_alerts']='off'
        return result
    monkeypatch.setattr(bridge,'formal_review',changed); forbid_publication(monkeypatch)
    assert post(console,sid,ticket)[0]==400
    assert 'notification_policy_review' not in web._SESSIONS[sid]
