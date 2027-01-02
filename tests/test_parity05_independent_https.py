"""Local outbox and fixed HTTPS authority tests; no external send."""
import json
import pytest
from netconfig import notification_https as nh, notification_policy as np, mailer
from test_parity05_https_email import case, rows, ROUTES, URLS
from test_web_ux import console


def independent(console, mp):
    m,t,item,alert,mail=case(console,mp,('S','W'),actions=True)
    mp.setenv(nh.INDEPENDENT_ENV,'S')
    mp.setattr(mailer,'resolve_auth',lambda *_:pytest.fail('SMTP auth invoked'))
    mp.setattr(mailer,'send_mail',lambda *a,**k:pytest.fail('SMTP invoked'))
    mp.setattr(mailer,'send_mail_receipts',lambda *a,**k:pytest.fail('SMTP receipts invoked'))
    return m,t,alert


def test_independent_submission(console,monkeypatch):
    m,t,alert=independent(console,monkeypatch)
    calls=[]
    monkeypatch.setattr(nh,'send',lambda *a:calls.append(a) or ('ACCEPTED',200,None))
    out=m.alert_lifecycle.process_notifications(now=t+1)
    assert out[0]['state']=='SENT' and len(calls)==1 and calls[0][0]=='slack'
    assert rows(m)[0]['state']=='ACCEPTED' and len(rows(m))==1
    assert not np._tracked_sent(m.db.conn,out[0])
    assert m.db.conn.execute('SELECT COUNT(*) FROM notification_email_actions').fetchone()[0]==0
    assert nh.independent_marker(m.db.conn,out[0]['id'])['alias']=='S'
    status,_,page=console.request('GET','/notification-policy?delivery='+str(out[0]['id']),token=console.session())
    assert status==200 and 'independent_route' in page and 'ACCEPTED' in page
    m.alert_lifecycle.process_notifications(now=t+2)
    assert len(calls)==1


def test_unknown_no_replay(console,monkeypatch):
    m,t,_=independent(console,monkeypatch)
    calls=[]
    monkeypatch.setattr(nh,'send',lambda *a:calls.append(a) or ('UNKNOWN',None,None))
    out=m.alert_lifecycle.process_notifications(now=t+1)
    assert out[0]['state']=='FAILED' and rows(m)[0]['state']=='UNKNOWN'
    monkeypatch.delenv(nh.INDEPENDENT_ENV)
    m.alert_lifecycle.process_notifications(now=t+61)
    assert len(calls)==1 and rows(m)[0]['state']=='UNKNOWN'


@pytest.mark.parametrize('change',['alias','credential','policy','disabled'])
def test_retry_authority_fence(console,monkeypatch,change):
    m,t,_=independent(console,monkeypatch)
    calls=[]
    monkeypatch.setattr(nh,'send',lambda *a:calls.append(a) or ('RATE_LIMIT',429,60))
    out=m.alert_lifecycle.process_notifications(now=t+1)
    assert out[0]['state']=='FAILED' and rows(m)[0]['state']=='RETRY'
    if change=='alias':
        monkeypatch.setenv(nh.INDEPENDENT_ENV,'W')
    elif change=='credential':
        m.vault.set_notification_endpoint('S',URLS['S'].replace('secretFixture','changedFixture'))
    elif change=='policy':
        import os
        data=json.loads(os.environ[np.ENV]);data['repeat_seconds']=120;monkeypatch.setenv(np.ENV,json.dumps(data))
    else:
        monkeypatch.delenv(nh.INDEPENDENT_ENV)
    m.alert_lifecycle.process_notifications(now=t+61)
    assert len(calls)==1 and rows(m)[0]['state']=='SUPPRESSED'


def test_invalid_alias_no_smtp(console,monkeypatch):
    m,t,_=independent(console,monkeypatch)
    monkeypatch.setenv(nh.INDEPENDENT_ENV,'UNKNOWN')
    monkeypatch.setattr(nh,'send',lambda *a:pytest.fail('HTTPS invoked'))
    out=m.alert_lifecycle.process_notifications(now=t+1)
    assert out[0]['state']=='PENDING' and out[0]['attempts']==0 and not rows(m)


def test_staging_commit_before_send(console,monkeypatch):
    m,t,_=independent(console,monkeypatch)
    def crash(*a):
        import sqlite3
        with sqlite3.connect(m.db.path) as db:
            assert db.execute('SELECT state FROM notification_https_deliveries').fetchone()[0]=='UNKNOWN'
            assert db.execute('SELECT state FROM notification_deliveries').fetchone()[0]=='FAILED'
        raise KeyboardInterrupt
    monkeypatch.setattr(nh,'send',crash)
    with pytest.raises(KeyboardInterrupt):
        m.alert_lifecycle.process_notifications(now=t+1)
    assert rows(m)[0]['state']=='UNKNOWN'
    monkeypatch.setattr(nh,'send',lambda *a:pytest.fail('replay'))
    m.alert_lifecycle.process_notifications(now=t+61)


def test_no_smtp_config_needed(console,monkeypatch):
    m,t,_=independent(console,monkeypatch)
    import os
    data=json.loads(os.environ[np.ENV]);data.update(shifts=[],fallback=[],escalation_seconds=0,escalation_recipients=[])
    m.settings['smtp_to']='';monkeypatch.setenv(np.ENV,json.dumps(data))
    monkeypatch.setattr(nh,'send',lambda *a:('ACCEPTED',200,None))
    assert m.alert_lifecycle.process_notifications(now=t+1)[0]['state']=='SENT'


def test_explicit_holiday_hold(console,monkeypatch):
    m,t,_=independent(console,monkeypatch)
    import os
    from datetime import datetime
    from zoneinfo import ZoneInfo
    data=json.loads(os.environ[np.ENV]);data['holidays']={datetime.fromtimestamp(t+1,ZoneInfo('Asia/Taipei')).date().isoformat():[]}
    monkeypatch.setenv(np.ENV,json.dumps(data))
    monkeypatch.setattr(nh,'send',lambda *a:pytest.fail('holiday hold bypassed'))
    assert m.alert_lifecycle.process_notifications(now=t+1)[0]['attempts']==0 and not rows(m)


def test_scoped_escalation_review(console,monkeypatch):
    import re
    from test_parity05_https_email import save_review
    from test_parity05_notification_policy import config,A,B,E
    m,t,item,alert,mail=case(console,monkeypatch,())
    dev=m.inv.get(alert['device'])
    entry=dict(scope='device',target=alert['device'],binding=np.scope_binding('device',alert['device'],dev['host'],dev['created']),fallback=[B])
    config(m,monkeypatch,recipient_receipts=True,scope_overrides=[entry]);monkeypatch.setenv(np.WEB_ENV,'1');tok=console.session()
    status,_,page=console.request('GET','/notification-policy?scope_index=0',token=tok)
    assert status==200 and 'Scoped escalation: device' in page
    base=re.search(r'name="base" value="([^"]+)"',page).group(1)
    form=dict(csrf='ux-csrf',action='escalation_review',base=base,scope_index='0',mode='override',offset0='120',offset1='180',offset2='0',recipients0=A,recipients1=E)
    saved=save_review(console,tok,form)
    assert saved['scope_overrides']==[dict(entry,escalation_seconds=120,escalation_recipients=[A],escalation_levels=[{'after_seconds':180,'recipients':[E]}])]
    assert not mail
    _,_,page=console.request('GET','/notification-policy?scope_index=0',token=tok)
    form.update(base=re.search(r'name="base" value="([^"]+)"',page).group(1),mode='inherit')
    assert save_review(console,tok,form)['scope_overrides']==[entry]


def test_marker_survives_offline_rebuild(tmp_path):
    import sqlite3
    from netconfig.db import Database
    from test_seven_day_retention import rebuild_tool
    source,target=tmp_path/'source.db',tmp_path/'rebuilt.db'
    db=Database(str(source));db.conn.execute("INSERT INTO notification_https_independent VALUES(1,'S','proof')");db.conn.commit();db.close()
    assert not rebuild_tool().rebuild(source,target,reserve=0,require_idle=False)['applied']
    with sqlite3.connect(target) as conn:
        assert conn.execute('SELECT * FROM notification_https_independent').fetchall()==[(1,'S','proof')]


def test_slack_known_retry_can_complete(console,monkeypatch):
    m,t,_=independent(console,monkeypatch)
    results=iter([('RATE_LIMIT',429,60),('ACCEPTED',200,None)])
    calls=[]
    monkeypatch.setattr(nh,'send',lambda *a:calls.append(a) or next(results))
    parent=m.alert_lifecycle.process_notifications(now=t+1)[0]
    assert parent['state']=='FAILED' and rows(m)[0]['state']=='RETRY'
    m.alert_lifecycle.process_notifications(now=t+61)
    assert len(calls)==2 and calls[0]==calls[1] and rows(m)[0]['state']=='ACCEPTED'
    live=m.db.conn.execute('SELECT * FROM notification_deliveries WHERE id=?',(parent['id'],)).fetchone()
    assert live['state']=='SENT' and live['attempts']==2 and not np._tracked_sent(m.db.conn,live)
    assert [r['state'] for r in m.db.conn.execute('SELECT state FROM notification_https_attempts ORDER BY attempt')]==['RATE_LIMIT','ACCEPTED']


def test_independent_followup_no_smtp_fallback(console,monkeypatch):
    m,t,_=independent(console,monkeypatch)
    import os
    data=json.loads(os.environ[np.ENV]);data['max_repeats']=1;monkeypatch.setenv(np.ENV,json.dumps(data))
    calls=[]
    monkeypatch.setattr(nh,'send',lambda *a:calls.append(a) or ('ACCEPTED',200,None))
    assert m.alert_lifecycle.process_notifications(now=t+1)[0]['state']=='SENT'
    monkeypatch.delenv(nh.INDEPENDENT_ENV)
    out=m.alert_lifecycle.process_notifications(now=t+61)
    assert out[0]['kind']=='ALERT_REMINDER' and out[0]['state']=='SUPPRESSED' and len(calls)==1


def test_independent_stage_audit_failure_rolls_back(console,monkeypatch):
    m,t,_=independent(console,monkeypatch)
    audit=m.db.audit
    def fail(actor,action,*args,**kwargs):
        if action=='notification_https_independent_staged':
            raise RuntimeError('injected audit failure')
        return audit(actor,action,*args,**kwargs)
    monkeypatch.setattr(m.db,'audit',fail)
    monkeypatch.setattr(nh,'send',lambda *a:pytest.fail('unstaged route sent'))
    out=m.alert_lifecycle.process_notifications(now=t+1)
    assert out[0]['state']=='PENDING' and out[0]['attempts']==0 and not rows(m)
    assert not nh.independent_marker(m.db.conn,out[0]['id'])


def test_reviewed_policy_retention_reference_is_staged_atomically(console,monkeypatch):
    import os
    m,t,_=independent(console,monkeypatch)
    monkeypatch.setenv(np.WEB_ENV,'1')
    body,stamp,_=np.review(m,os.environ[np.ENV]); rev=np.save(m,body,stamp,'fixture')
    # Stage only: no HTTPS or SMTP submission is performed.
    monkeypatch.setattr(nh,'send',lambda *a:pytest.fail('external send invoked'))
    due=m.db.due_notifications(t+1)[0]
    out=nh.stage_independent(m.alert_lifecycle,due,t+1)
    assert out['state']=='FAILED' and out['attempts']==0
    audit=m.db.conn.execute("SELECT detail FROM audit WHERE action='notification_https_policy_reference' AND target=?",(str(out['id']),)).fetchone()
    assert json.loads(audit['detail'])=={'authority':f'revision:{rev}:{np.digest(body)}','policy_digest':np.digest(body)}
    assert rows(m)[0]['policy_proof']==nh.authority(m)
    assert np._retention_references(m.db.conn)=={rev}
