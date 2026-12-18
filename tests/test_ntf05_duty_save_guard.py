"""Synthetic local manual Save guard: no real recipients or transport."""
import html
import json
import re
import sqlite3
import time

import pytest
from netconfig import duty_policy_draft as bridge, notification_policy as policy, mailer, web
from test_ntf05_duty_policy_draft import console, web_case, configure, A, B, D
from test_ntf05_policy_review_handoff import preview, post


def handoff(console, monkeypatch):
    m,sid,planner,form=web_case(console,monkeypatch)
    ticket,_=preview(console,sid,form)
    assert ticket
    status,_,page=post(console,sid,ticket)
    assert status==200
    token=re.search(r'name=review value="([a-f0-9]{64})"',page).group(1)
    raw=html.unescape(re.search(r'<textarea name=policy hidden>(.*?)</textarea>',page,re.S).group(1))
    return m,sid,planner,dict(action='save',csrf='ux-csrf',review=token,policy=raw)


def submit(console,sid,form):
    return console.request('POST','/notification-policy',form,token=sid)


def forbid_transport(monkeypatch):
    def forbidden(*a,**kw):
        pytest.fail('Transport or secret access not allowed')
    monkeypatch.setattr(mailer,'send_mail',forbidden)
    monkeypatch.setattr(mailer,'resolve_auth',forbidden)


def rows(m):
    return [dict(r) for r in m.db.conn.execute('SELECT * FROM notification_policy_revisions ORDER BY revision').fetchall()]


def test_exact_manual_save(console,monkeypatch):
    m,sid,p,form=handoff(console,monkeypatch); forbid_transport(monkeypatch)
    old=p.snapshot('tester'); queue=m.db.list_notifications(); assert not rows(m)
    status,headers,_=submit(console,sid,form)
    assert status==200 and headers['Cache-Control']=='no-store'
    assert len(rows(m))==1 and json.loads(rows(m)[0]['body'])['holidays']=={D:[B]}
    assert p.snapshot('tester')==old and m.db.list_notifications()==queue
    assert sum(r['action']=='notification_policy_save' for r in m.db.recent_audit())==1
    assert submit(console,sid,form)[0]==400


@pytest.mark.parametrize('kind',['planning','restore','seed','allowlist','delegation','backend','stored_policy','tampered_body','pending_exchange','expired','workspace'])
def test_after_handoff_drift_refused(console,monkeypatch,kind):
    m,sid,p,form=handoff(console,monkeypatch); forbid_transport(monkeypatch)
    def change(action,**kw):
        return p.change('tester',p.snapshot('tester')['revision'],action,**kw)
    if kind=='planning':
        change('holiday-set',day=D,label='Changed')
    elif kind=='restore':
        prev=p.snapshot('tester')['revision'];change('holiday-set',day=D,label='Changed');change('restore',from_revision=prev)
    elif kind=='seed':
        configure(m,monkeypatch,max_repeats=2)
    elif kind=='allowlist':
        m.settings['smtp_to']+=',c@example.test'
    elif kind=='delegation':
        monkeypatch.delenv(policy.WEB_ENV)
    elif kind=='backend':
        m.settings['core_db_backend']='postgres'
    elif kind=='stored_policy':
        raw=policy.canonical(dict(json.loads(form['policy']),max_repeats=2));body,stamp,_=policy.review(m,raw);policy.save(m,body,stamp,'tester')
    elif kind=='tampered_body':
        form['policy']=policy.canonical(dict(json.loads(form['policy']),max_repeats=2))
    elif kind=='pending_exchange':
        s=p.snapshot('tester')['state'];team=next(iter(s['teams']));person=next(iter(s['people']))
        change('person-add',team=team,label='Second');other=next(k for k in p.snapshot('tester')['state']['people'] if k!=person)
        change('assign',team=team,day='2026-12-22',person=other);change('exchange-create',team=team,day_a=D,day_b='2026-12-22')
    elif kind=='expired':
        rec=web._SESSIONS[sid]['notification_policy_review'];web._SESSIONS[sid]['notification_policy_review']=(*rec[:2],time.monotonic()-1,*rec[3:])
    else:m.settings['workspace_alerts']='off'
    before=rows(m);queue=m.db.list_notifications()
    assert submit(console,sid,form)[0] in (400,403)
    assert rows(m)==before and m.db.list_notifications()==queue
    if kind not in ('expired','workspace'):
        assert 'notification_policy_review' not in web._SESSIONS[sid]


def test_writer_lock_covers_validation_and_existing_save(console,monkeypatch):
    m,sid,p,form=handoff(console,monkeypatch);forbid_transport(monkeypatch)
    real=policy.save; evaluate=bridge._evaluate; observed=[]
    def excluded(manager, stage):
        assert manager.db.conn._transaction_depth==1
        competitor=sqlite3.connect(manager.db.path,timeout=0)
        try:
            with pytest.raises(sqlite3.OperationalError,match='locked'):
                competitor.execute('BEGIN IMMEDIATE')
            assert competitor.execute('SELECT COUNT(*) FROM notification_policy_revisions').fetchone()[0]==0
        finally:
            competitor.close()
        observed.append(stage)
    def validate(manager,*a,**kw):
        excluded(manager,'validation')
        return evaluate(manager,*a,**kw)
    def save(manager,raw,stamp,actor):
        excluded(manager,'before nested Save')
        revision=real(manager,raw,stamp,actor)
        excluded(manager,'after nested Save')
        return revision
    monkeypatch.setattr(bridge,'_evaluate',validate)
    monkeypatch.setattr(policy,'save',save)
    assert submit(console,sid,form)[0]==200 and observed==['validation','before nested Save','after nested Save'] and len(rows(m))==1


def test_audit_failure_rolls_back_and_consumes_review(console,monkeypatch):
    m,sid,p,form=handoff(console,monkeypatch);forbid_transport(monkeypatch)
    old=p.snapshot('tester');queue=m.db.list_notifications();audit=m.db.recent_audit()
    def fail(*args):
        raise RuntimeError('synthetic audit failure')
    monkeypatch.setattr(m.db,'audit',fail)
    assert submit(console,sid,form)[0]==400
    assert not rows(m) and p.snapshot('tester')==old and m.db.recent_audit()==audit and m.db.list_notifications()==queue
    assert submit(console,sid,form)[0]==400


def test_ordinary_review_remains_independent(console,monkeypatch):
    m,sid,p,form=handoff(console,monkeypatch);forbid_transport(monkeypatch)
    raw=policy.canonical(dict(json.loads(form['policy']),holidays={},max_repeats=2))
    status,_,page=submit(console,sid,dict(action='review',csrf='ux-csrf',policy=raw));assert status==200
    token=re.search(r'name=review value="([a-f0-9]{64})"',page).group(1)
    assert len(web._SESSIONS[sid]['notification_policy_review'])==3
    assert submit(console,sid,form)[0]==400
    p.change('tester',p.snapshot('tester')['revision'],'holiday-set',day=D,label='Changed')
    assert submit(console,sid,dict(action='save',csrf='ux-csrf',review=token,policy=raw))[0]==200
    assert json.loads(rows(m)[0]['body'])['max_repeats']==2


def test_csrf_cross_session_and_replay(console,monkeypatch):
    m,sid,p,form=handoff(console,monkeypatch);forbid_transport(monkeypatch)
    web._SESSIONS['other-admin']={'username':'tester','role':'admin','csrf':'ux-csrf','created':1.0}
    assert submit(console,'other-admin',form)[0]==400
    assert submit(console,sid,dict(form,csrf='bad'))[0]==403
    assert not rows(m)
    assert submit(console,sid,form)[0]==200
    assert submit(console,sid,form)[0]==400


def test_deadline_checked_inside_writer(console,monkeypatch):
    m,sid,p,form=handoff(console,monkeypatch);forbid_transport(monkeypatch)
    real=bridge._evaluate
    def evaluate(*a,**kw):
        r=real(*a,**kw)
        monkeypatch.setattr(bridge.time,'monotonic',lambda: float('inf'))
        return r
    monkeypatch.setattr(bridge,'_evaluate',evaluate)
    assert submit(console,sid,form)[0]==400 and not rows(m)


def test_account_disabled_after_handoff(console,monkeypatch):
    m,sid,p,form=handoff(console,monkeypatch);forbid_transport(monkeypatch)
    m.users.set_disabled('tester',True)
    assert submit(console,sid,form)[0] in (303,400,403) and not rows(m)


def test_origin_retained_only_with_formal_token(console,monkeypatch):
    m,sid,p,form=handoff(console,monkeypatch);forbid_transport(monkeypatch)
    rec=web._SESSIONS[sid]['notification_policy_review']
    assert len(rec)==4 and rec[0]==form['review'] and A not in repr(rec) and B not in repr(rec)
    inputs,digest=rec[3];assert inputs['revision']==p.snapshot('tester')['revision'] or int(inputs['revision'])==p.snapshot('tester')['revision']
    assert digest==policy.digest(form['policy'])
    assert 'duty_policy_handoff' not in web._SESSIONS[sid]
    assert not rows(m)


def test_authority_changes_during_recheck(console,monkeypatch):
    m,sid,p,form=handoff(console,monkeypatch);forbid_transport(monkeypatch)
    real=bridge._evaluate
    def evaluate(*a,**kw):
        result=real(*a,**kw)
        m.settings['smtp_to']+=',c@example.test'
        return result
    monkeypatch.setattr(bridge,'_evaluate',evaluate)
    assert submit(console,sid,form)[0]==400 and not rows(m)


def test_missing_audit_after_handoff_refused(console,monkeypatch):
    m,sid,p,form=handoff(console,monkeypatch);forbid_transport(monkeypatch)
    # Damage only this disposable database to exercise the existing history gate.
    with m.db.conn.transaction():
        m.db.conn.execute("DELETE FROM audit WHERE action GLOB 'duty_local_*'")
    assert submit(console,sid,form)[0]==400 and not rows(m)


def test_outer_rollback_after_nested_save(console,monkeypatch):
    m,sid,p,form=handoff(console,monkeypatch);forbid_transport(monkeypatch)
    audit=m.db.recent_audit();queue=m.db.list_notifications();real=policy.save
    def save(*a,**kw):
        assert real(*a,**kw)==1 and len(rows(m))==1
        raise RuntimeError('synthetic failure after nested Save')
    monkeypatch.setattr(policy,'save',save)
    assert submit(console,sid,form)[0]==400
    assert not rows(m) and m.db.recent_audit()==audit and m.db.list_notifications()==queue
