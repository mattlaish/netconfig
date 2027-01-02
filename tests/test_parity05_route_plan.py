"""Local multi-endpoint authority and atomic staging; no external delivery."""
import json
import os
import sqlite3
import pytest
from netconfig import notification_https as nh, notification_policy as np, notification_reconciliation as nr, mailer
from test_parity05_https_email import case, rows, URLS
from test_parity05_notification_policy import A,B,E
from test_web_ux import console


def setup(console,mp,plan=None,**extra):
    m,t,item,alert,mail=case(console,mp,('S','W','T'))
    data=json.loads(os.environ[np.ENV]);data.update(https_routes=plan or {'default':['S','W']},**extra)
    mp.setenv(np.ENV,json.dumps(data));mp.setenv(nh.INDEPENDENT_ENV,'@policy')
    mp.setattr(mailer,'resolve_auth',lambda *_:pytest.fail('SMTP auth'))
    return m,t,alert

@pytest.mark.parametrize('plan',[{}, {'default':[]},{'default':['S','S']},{'default':['s']},{'default':['S'],'x':['W']}])
def test_invalid_plan(console,monkeypatch,plan):
    m,t,_=setup(console,monkeypatch)
    data=json.loads(os.environ[np.ENV]);data['https_routes']=plan
    with pytest.raises(ValueError):
        np.parse(m.settings,json.dumps(data))


def test_all_acceptance_and_no_smtp(console,monkeypatch):
    m,t,alert=setup(console,monkeypatch)
    seen=[]
    def send(kind,*args):
        with sqlite3.connect(m.db.path) as db:
            assert db.execute('SELECT state FROM notification_deliveries').fetchone()[0]=='FAILED'
            assert db.execute('SELECT count(*) FROM notification_https_deliveries').fetchone()[0]==2
        seen.append(kind);return 'ACCEPTED',200,None
    monkeypatch.setattr(nh,'send',send)
    delivery=m.alert_lifecycle.process_notifications(now=t+1)[0]
    assert delivery['state']=='SENT' and seen==['slack','webhook']
    assert {r['state'] for r in rows(m)}=={'ACCEPTED'}
    assert not np._tracked_sent(m.db.conn,delivery)
    assert np._escalation_sent(m.db.conn,delivery,delivery)


def test_unknown_does_not_promote_and_can_annotate(console,monkeypatch):
    m,t,alert=setup(console,monkeypatch)
    monkeypatch.setattr(nh,'send',lambda kind,*a:('UNKNOWN',None,None) if kind=='slack' else ('ACCEPTED',200,None))
    delivery=m.alert_lifecycle.process_notifications(now=t+1)[0]
    assert delivery['state']=='FAILED' and not np._escalation_sent(m.db.conn,delivery,delivery)
    nr.https_record(m,delivery['id'],'S',1,'UNRESOLVED','EVIDENCE-1','tester')
    assert 'EVIDENCE-1' in console.request('GET',f'/notification-policy?delivery={delivery["id"]}',token=console.session())[2]
    with pytest.raises(ValueError):
        nr.https_record(m,delivery['id'],'W',1,'UNRESOLVED','EVIDENCE-2','tester')
    monkeypatch.setattr(nh,'send',lambda *a:pytest.fail('replay'))
    m.alert_lifecycle.process_notifications(now=t+80)


def test_scoped_plan(console,monkeypatch):
    m,t,alert=setup(console,monkeypatch)
    data=json.loads(os.environ[np.ENV]);dev=m.inv.get(alert['device'])
    binding=np.scope_binding('device',dev['name'],dev['host'],dev['created'])
    data['scope_overrides']=[{'scope':'device','target':dev['name'],'binding':binding,'https_routes':{'default':['T']}}]
    monkeypatch.setenv(np.ENV,json.dumps(data));seen=[]
    monkeypatch.setattr(nh,'send',lambda kind,*a:seen.append(kind) or ('ACCEPTED',200,None))
    assert m.alert_lifecycle.process_notifications(now=t+1)[0]['state']=='SENT'
    assert seen==['teams']


def test_distinct_escalation_destinations(console,monkeypatch):
    plan={'default':['S','W'],'ALERT_ESCALATION':['T'],'ALERT_ESCALATION_2':['W'],'ALERT_ESCALATION_3':['S']}
    m,t,alert=setup(console,monkeypatch,plan,escalation_seconds=60,escalation_recipients=[A],escalation_levels=[{'after_seconds':120,'recipients':[B]},{'after_seconds':180,'recipients':[E]}])
    seen=[];monkeypatch.setattr(nh,'send',lambda kind,*a:seen.append(kind) or ('ACCEPTED',200,None))
    for dt in (1,61,121,181,241):
        m.alert_lifecycle.process_notifications(now=t+dt)
    assert seen==['slack','webhook','teams','webhook','slack']
    assert all(r['state']=='SENT' for r in m.db.list_notifications())


def test_future_destination_rotation_refuses_followup(console,monkeypatch):
    m,t,alert=setup(console,monkeypatch,{'default':['S'],'ALERT_ESCALATION':['W']},escalation_seconds=60,escalation_recipients=[A])
    seen=[];monkeypatch.setattr(nh,'send',lambda kind,*a:seen.append(kind) or ('ACCEPTED',200,None))
    m.alert_lifecycle.process_notifications(now=t+1)
    m.vault.set_notification_endpoint('W',URLS['W'])
    m.alert_lifecycle.process_notifications(now=t+61)
    assert seen==['slack']
    assert m.db.list_notifications()[0]['state']=='SUPPRESSED'


def test_rate_limit_other_endpoint_not_resent(console,monkeypatch):
    m,t,alert=setup(console,monkeypatch);seen=[]
    def send(kind,*a):
        seen.append(kind)
        return ('RATE_LIMIT',429,60) if kind=='slack' and seen.count(kind)==1 else ('ACCEPTED',200,None)
    monkeypatch.setattr(nh,'send',send)
    delivery=m.alert_lifecycle.process_notifications(now=t+1)[0];assert delivery['state']=='FAILED'
    m.alert_lifecycle.process_notifications(now=t+61)
    assert seen==['slack','webhook','slack']
    parent=m.db.list_notifications()[0];assert parent['state']=='SENT' and parent['attempts']==2
    assert np._escalation_sent(m.db.conn,parent,parent)


def test_atomic_companion_receipt_staging(console,monkeypatch):
    m,t,*_=case(console,monkeypatch,('S','W'))
    original=nh.stage
    def crash(*a):
        original(*a)
        assert len(rows(m))==2
        with sqlite3.connect(m.db.path) as db:
            assert db.execute('SELECT state FROM notification_deliveries').fetchone()[0]=='FAILED'
            assert db.execute('SELECT count(*) FROM notification_https_deliveries').fetchone()[0]==0
        raise KeyboardInterrupt
    monkeypatch.setattr(nh,'stage',crash)
    with pytest.raises(KeyboardInterrupt):
        m.alert_lifecycle.process_notifications(now=t+1)
    assert not rows(m)
    assert m.db.list_notifications()[0]['state']=='FAILED'
    assert m.db.conn.execute('SELECT state FROM notification_recipient_receipts').fetchone()[0]=='UNKNOWN'
    monkeypatch.setattr(mailer,'send_mail_receipts',lambda *a,**k:pytest.fail('replay'))
    m.alert_lifecycle.process_notifications(now=t+61)


def test_no_smtp_shaped_escalation_config(console,monkeypatch):
    plan={'default':['S','W'],'ALERT_ESCALATION':['T'],'ALERT_ESCALATION_2':['W'],'ALERT_ESCALATION_3':['S']}
    m,t,alert=setup(console,monkeypatch,plan,https_escalation_seconds=[60,120,180],recipient_receipts=False)
    data=json.loads(os.environ[np.ENV]);data.update(shifts=[],fallback=[],escalation_seconds=0,escalation_recipients=[])
    m.settings['smtp_to']='';monkeypatch.setenv(np.ENV,json.dumps(data))
    seen=[];monkeypatch.setattr(nh,'send',lambda kind,*a:seen.append(kind) or ('ACCEPTED',200,None))
    for dt in (1,61,121,181,241):
        m.alert_lifecycle.process_notifications(now=t+dt)
    assert seen==['slack','webhook','teams','webhook','slack']


def test_missing_opening_receipt_blocks_first_escalation(console,monkeypatch):
    m,t,alert=setup(console,monkeypatch,{'default':['S'],'ALERT_ESCALATION':['W']},https_escalation_seconds=[60])
    monkeypatch.setattr(nh,'send',lambda *a:('ACCEPTED',200,None))
    delivery=m.alert_lifecycle.process_notifications(now=t+1)[0]
    m.db.conn.execute('DELETE FROM notification_https_attempts WHERE delivery_id=?',(delivery['id'],));m.db.conn.commit()
    monkeypatch.setattr(nh,'send',lambda *a:pytest.fail('missing predecessor receipt'))
    m.alert_lifecycle.process_notifications(now=t+61)
    assert len(m.db.list_notifications())==1


def test_companion_vault_change_during_smtp_refuses_staging(console,monkeypatch):
    m,t,*_=case(console,monkeypatch,('S',))
    def submit(*a,**k):
        m.vault.set_notification_endpoint('S',URLS['S'])
        return {A:('ACCEPTED',None)}
    monkeypatch.setattr(mailer,'send_mail_receipts',submit)
    monkeypatch.setattr(nh,'send',lambda *a:pytest.fail('changed endpoint'))
    assert m.alert_lifecycle.process_notifications(now=t+1)[0]['state']=='SENT'
    assert not rows(m)
