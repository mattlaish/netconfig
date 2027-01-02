"""Reviewed schedule operations, recipient binding and genuine HTTPS escalation."""
import json
import os
from datetime import datetime
from zoneinfo import ZoneInfo
import pytest
from netconfig import notification_policy as np, notification_https as nh, notification_email_actions as ea, mailer
from test_parity05_notification_policy import A,B,E
from test_parity05_https_email import case,tokens,save_review,rows
from test_parity05_independent_https import independent
from test_web_ux import console


def setup(console,mp):
    m,t,*_=case(console,mp,())
    mp.setenv(np.WEB_ENV,'1')
    return m,t


def form(m,op,**kw):
    return dict(csrf='ux-csrf',action='schedule_review',operation=op,base=np._authority(m.settings,m.db.conn)[1],**kw)


def test_catalog_and_schedule_review(console,monkeypatch):
    m,t=setup(console,monkeypatch);tok=console.session()
    page=console.request('GET','/notification-policy',token=tok)[2]
    assert 'Named roster catalog' in page and 'Weekly schedule' in page and 'Holiday schedule and date swaps' in page
    f=form(m,'catalog_set',name='Primary',recipients=A)
    p=save_review(console,tok,f);assert p['roster_catalog']=={'Primary':A}
    assert console.request('POST','/notification-policy',f,token=tok)[0]==400
    f=form(m,'weekly',index='0',days=['1','2'],start='08:00',end='24:00',recipients=[A,B])
    p=save_review(console,tok,f);assert p['shifts'][0]==dict(days=[1,2],start='08:00',end='24:00',recipients=[A,B])
    p=save_review(console,tok,form(m,'holiday',date='2026-12-25'))
    assert p['holidays']['2026-12-25']==[]
    p=save_review(console,tok,form(m,'holiday_delete',date='2026-12-25'));assert p['holidays']=={}
    p=save_review(console,tok,form(m,'weekly_delete',index='0'));assert not p['shifts']
    p=save_review(console,tok,form(m,'catalog_delete',name='Primary'));assert not p['roster_catalog']


@pytest.mark.parametrize('op,fields',[
    ('catalog_set',dict(name='Name',recipients='notapproved@example.test')),
    ('catalog_set',dict(name='<script>',recipients=A)),
    ('weekly',dict(index='new',days=['1','1'],start='09:00',end='10:00',recipients=A)),
    ('weekly',dict(index='new',days=['1'],start='20:00',end='08:00',recipients=A)),
    ('holiday',dict(date='2026-02-30',recipients=A)),
    ('weekly_delete',dict(index='99')),
])
def test_invalid_schedule_refused(console,monkeypatch,op,fields):
    m,t=setup(console,monkeypatch)
    assert console.request('POST','/notification-policy',form(m,op,**fields),token=console.session())[0]==400
    assert not m.db.conn.execute('SELECT * FROM notification_policy_revisions').fetchall()


def test_swap_explicit_dates_and_preserve_rotation(console,monkeypatch):
    m,t=setup(console,monkeypatch);tok=console.session()
    data=json.loads(os.environ[np.ENV]);data['rotation']={'anchor':'2026-12-01','days':1,'roster':[A,B]};monkeypatch.setenv(np.ENV,json.dumps(data))
    f=form(m,'swap',first='2026-12-01',second='2026-12-02')
    assert console.request('POST','/notification-policy',f,token=console.session('viewer'))[0]==403
    p=save_review(console,tok,f);assert p['rotation']==data['rotation'] and p['holidays']=={'2026-12-01':[B],'2026-12-02':[A]}
    at=datetime(2026,12,1,12,tzinfo=ZoneInfo('Asia/Taipei')).timestamp()
    assert np.route(np.read(m.settings,m.db.conn),'ALERT_OPEN',at)==([B],'holiday')
    assert console.request('POST','/notification-policy',form(m,'swap',first='2026-12-01',second='2026-12-03'),token=tok)[0]==400


@pytest.mark.parametrize('mutation',['wrong_user','mapping','role','recreate','off','none'])
def test_recipient_bound_actions(console,monkeypatch,mutation):
    m,t,item,alert,mail=case(console,monkeypatch,(),actions=True)
    m.users.create('other','fixture-password',role='admin')
    monkeypatch.setenv(ea.ACCOUNT_ENV,json.dumps({A:'tester'}))
    assert m.alert_lifecycle.process_notifications(now=t+1)[0]['state']=='SENT'
    code=tokens(mail)[0];sess={'username':'tester','role':'admin'}
    if mutation=='wrong_user':
        sess['username']='other'
    elif mutation=='mapping':
        monkeypatch.setenv(ea.ACCOUNT_ENV,json.dumps({A:'other'}))
    elif mutation=='role':
        m.db.conn.execute("UPDATE users SET role='operator' WHERE username='tester'");m.db.conn.commit();sess['role']='operator'
    elif mutation=='recreate':
        m.db.conn.execute("DELETE FROM users WHERE username='tester'");m.db.conn.commit();m.users.create('tester','fixture-password',role='admin')
    elif mutation=='off':
        monkeypatch.delenv(ea.ACCOUNT_ENV)
    if mutation=='none':
        assert ea.execute(m,code,sess)=='ack';assert m.alert_lifecycle.get(alert['id'])['state']=='ACKNOWLEDGED'
    else:
        with pytest.raises(ValueError):
            ea.execute(m,code,sess)
        assert m.alert_lifecycle.get(alert['id'])['state']=='OPEN'


def test_shared_envelope_no_personalized_link(console,monkeypatch):
    m,t,item,alert,mail=case(console,monkeypatch,(),actions=True)
    m.users.create('other','fixture-password',role='admin')
    data=json.loads(os.environ[np.ENV]);data.update(shifts=[],fallback=[A,B]);monkeypatch.setenv(np.ENV,json.dumps(data))
    monkeypatch.setenv(ea.ACCOUNT_ENV,json.dumps({A:'tester',B:'other'}))
    monkeypatch.setattr(mailer,'send_mail_receipts',lambda s,sub,b,**kw:mail.append(b) or {A:('ACCEPTED',None),B:('ACCEPTED',None)})
    assert m.alert_lifecycle.process_notifications(now=t+1)[0]['state']=='SENT'
    assert not tokens(mail)


@pytest.mark.parametrize('crash',[False,True])
def test_https_unknown_annotation(console,monkeypatch,crash):
    m,t,_=independent(console,monkeypatch)
    def send(*a):
        if crash:
            raise KeyboardInterrupt
        return ('UNKNOWN',None,None)
    monkeypatch.setattr(nh,'send',send)
    if crash:
        with pytest.raises(KeyboardInterrupt):
            m.alert_lifecycle.process_notifications(now=t+1)
    else:
        m.alert_lifecycle.process_notifications(now=t+1)
    ident=rows(m)[0]['delivery_id'];tok=console.session();path=f'/notification-policy?delivery={ident}'
    assert 'Record HTTPS observation' in console.request('GET',path,token=tok)[2]
    f=dict(csrf='ux-csrf',action='https_incomplete_observation' if crash else 'https_observation',delivery=str(ident),alias='S',attempt='1',outcome='REPORTED_ACCEPTED',reference='OPS-123')
    assert console.request('POST','/notification-policy',f,token=console.session('operator'))[0]==403
    assert console.request('POST','/notification-policy',f,token=tok)[0]==200
    assert console.request('POST','/notification-policy',f,token=tok)[0]==400
    assert 'OPS-123' in console.request('GET',path,token=tok)[2]
    assert rows(m)[0]['state']=='UNKNOWN' and m.db.list_notifications()[0]['state']=='FAILED'
    monkeypatch.setattr(nh,'send',lambda *a:pytest.fail('replay'))
    m.alert_lifecycle.process_notifications(now=t+600)


@pytest.mark.parametrize('unknown',[False,True])
def test_independent_escalation_predecessors(console,monkeypatch,unknown):
    m,t,alert=independent(console,monkeypatch)
    data=json.loads(os.environ[np.ENV]);data.update(escalation_seconds=60,escalation_recipients=[A],escalation_levels=[{'after_seconds':120,'recipients':[B]},{'after_seconds':180,'recipients':[E]}]);monkeypatch.setenv(np.ENV,json.dumps(data))
    calls=[]
    def send(*a):
        calls.append(a)
        return ('UNKNOWN',None,None) if unknown and len(calls)==2 else ('ACCEPTED',200,None)
    monkeypatch.setattr(nh,'send',send)
    for dt in [1,61,121,181,241]:
        m.alert_lifecycle.process_notifications(now=t+dt)
    assert len(calls)==(2 if unknown else 4)
    assert not m.db.conn.execute('SELECT * FROM notification_recipient_receipts').fetchall()
    assert not m.db.conn.execute('SELECT * FROM notification_email_actions').fetchall()


def test_bound_web_confirmation(console,monkeypatch):
    m,t,item,alert,mail=case(console,monkeypatch,(),actions=True)
    m.users.create('other','fixture-password',role='admin')
    monkeypatch.setenv(ea.ACCOUNT_ENV,json.dumps({A:'tester'}))
    m.alert_lifecycle.process_notifications(now=t+1);code=tokens(mail)[0]
    f={'csrf':'ux-csrf','action':'review','code':code}
    assert console.request('POST','/email-action',f,token=console.session('admin','other'))[0]==400
    tok=console.session('admin','tester')
    assert console.request('POST','/email-action',dict(f,action='confirm'),token=tok)[0]==400
    assert console.request('POST','/email-action',f,token=tok)[0]==200
    assert console.request('POST','/email-action',dict(f,action='confirm'),token=tok)[0]==200
    assert console.request('POST','/email-action',f,token=tok)[0]==400
    assert m.alert_lifecycle.get(alert['id'])['state']=='ACKNOWLEDGED'


def test_strict_mapping_does_not_adopt_old_link(console,monkeypatch):
    m,t,item,alert,mail=case(console,monkeypatch,(),actions=True)
    m.alert_lifecycle.process_notifications(now=t+1);code=tokens(mail)[0]
    monkeypatch.setenv(ea.ACCOUNT_ENV,json.dumps({A:'tester'}))
    with pytest.raises(ValueError):
        ea.inspect(m,code,{'username':'tester','role':'admin'})


def test_incomplete_https_note_retained_after_actual_receipt(console,monkeypatch):
    from netconfig import notification_reconciliation as nr
    m,t,_=independent(console,monkeypatch)
    def send(*a):
        ident=rows(m)[0]['delivery_id']
        nr.https_record(m,ident,'S',1,'UNRESOLVED','PENDING-1','tester',incomplete=True)
        return ('ACCEPTED',200,None)
    monkeypatch.setattr(nh,'send',send)
    row=m.alert_lifecycle.process_notifications(now=t+1)[0]
    assert row['state']=='SENT'
    assert 'PENDING-1' in console.request('GET',f'/notification-policy?delivery={row["id"]}',token=console.session())[2]
    with pytest.raises(ValueError):
        nr.https_record(m,row['id'],'S',1,'REPORTED_REJECTED','INVALID','tester')


def test_independent_escalation_refuses_missing_predecessor_receipt(console,monkeypatch):
    m,t,alert=independent(console,monkeypatch)
    data=json.loads(os.environ[np.ENV]);data.update(escalation_seconds=60,escalation_recipients=[A],escalation_levels=[{'after_seconds':120,'recipients':[B]}]);monkeypatch.setenv(np.ENV,json.dumps(data))
    calls=[];monkeypatch.setattr(nh,'send',lambda *a:calls.append(a) or ('ACCEPTED',200,None))
    for dt in (1,61):
        m.alert_lifecycle.process_notifications(now=t+dt)
    assert len(calls)==2
    row=m.db.conn.execute("SELECT id FROM notification_deliveries WHERE kind='ALERT_ESCALATION'").fetchone()
    m.db.conn.execute('DELETE FROM notification_https_attempts WHERE delivery_id=?',(row['id'],));m.db.conn.commit()
    m.alert_lifecycle.process_notifications(now=t+121)
    assert len(calls)==2
