"""Actual local outbox, Vault, HTTP console and token actions; no external send."""
import json
import re
import time
import pytest
from netconfig import notification_https as nh, notification_email_actions as ea, mailer
from test_parity05_notification_policy import active_case, A
from test_web_ux import console

URLS={'S':'https://hooks.slack.com/services/T111/B222/secretFixture','W':'https://webhook.example.test/path?secret=fixture','T':'https://flow.logic.azure.com/workflows/fixture?sig=secret'}
ROUTES={'S':{'kind':'slack','host':'hooks.slack.com'},'W':{'kind':'webhook','host':'webhook.example.test'},'T':{'kind':'teams','host':'flow.logic.azure.com'}}

def case(console,mp,aliases=('S',),actions=False):
    m,t,item,alert=active_case(console,mp,recipient_receipts=True,max_repeats=0,escalation_seconds=0,escalation_recipients=[])
    m.vault.create('fixture-master-password',iters=10000);m.unlock_vault('fixture-master-password')
    mp.setenv(nh.ENV,json.dumps({a:ROUTES[a] for a in aliases}))
    for a in aliases:
        m.vault.set_notification_endpoint(a,URLS[a])
    if actions:
        mp.setenv(ea.ENV,'https://netconfig.example.test');m.settings['cookie_secure']=True
    calls=[]
    mp.setattr(mailer,'resolve_auth',lambda *_:(None,None))
    mp.setattr(mailer,'send_mail_receipts',lambda settings,subject,body,**kw:calls.append(body) or {A:('ACCEPTED',None)})
    return m,t,item,alert,calls

def rows(m):
    return [dict(r) for r in m.db.conn.execute('SELECT * FROM notification_https_deliveries ORDER BY alias').fetchall()]
def tokens(calls):
    return re.findall(r'/email-action#([0-9a-f]{64})',calls[-1])

@pytest.mark.parametrize('url',['http://hooks.slack.com/services/A/B/C','https://hooks.slack.com.evil.test/services/A/B/C','https://hooks.slack.com:443/services/A/B/C','https://user@hooks.slack.com/services/A/B/C','https://hooks.slack.com/services/A/B/C?x=1','https://hooks.slack.com/services/A/B/C#fragment','https://hooks.slack.com//services/A/B/C','https://hooks.slack.com/services/A/B/C\n'])
def test_endpoint_refusal(monkeypatch,url):
    monkeypatch.setenv(nh.ENV,json.dumps({'S':ROUTES['S']}))
    with pytest.raises(ValueError):
        nh.endpoint('S',url)

def test_all_transports_and_receipts(console,monkeypatch):
    m,t,item,alert,mail=case(console,monkeypatch,('S','W','T'))
    calls=[]
    monkeypatch.setattr(nh,'send',lambda *a:calls.append(a) or ('ACCEPTED',200,None))
    out=m.alert_lifecycle.process_notifications(now=t+1)
    assert out[0]['state']=='SENT' and len(mail)==1 and len(calls)==3
    assert {x['state'] for x in rows(m)}=={'ACCEPTED'}
    data={x[0]:x[3] for x in calls}
    assert data['slack']['mrkdwn'] is False and data['teams']['attachments'][0]['contentType']=='application/vnd.microsoft.card.adaptive'
    assert set(data['webhook'])=={'delivery_id','alert_id','kind','severity'}
    assert 'secret' not in json.dumps(rows(m)) and 'secret' not in json.dumps(data)
    m.alert_lifecycle.process_notifications(now=t+2);assert len(calls)==3
    code,h,page=console.request('GET','/notification-policy?delivery='+str(out[0]['id']),token=console.session())
    assert code==200 and 'HTTPS submission history' in page and 'ACCEPTED' in page and 'secretFixture' not in page

def test_bounded_retry_off_and_exhaustion(console,monkeypatch):
    m,t,*_=case(console,monkeypatch)
    calls=[];monkeypatch.setattr(nh,'send',lambda *a:calls.append(a) or ('RATE_LIMIT',429,60))
    m.alert_lifecycle.process_notifications(now=t+1);assert rows(m)[0]['state']=='RETRY'
    m.settings['operational_notifications_enabled']=False
    m.alert_lifecycle.process_notifications(now=t+61);assert len(calls)==1
    m.settings['operational_notifications_enabled']=True
    m.alert_lifecycle.process_notifications(now=t+61);assert len(calls)==2
    m.alert_lifecycle.process_notifications(now=t+121);assert len(calls)==3 and rows(m)[0]['state']=='EXHAUSTED'
    m.alert_lifecycle.process_notifications(now=t+181);assert len(calls)==3

def test_credential_change_blocks_retry(console,monkeypatch):
    m,t,*_=case(console,monkeypatch)
    calls=[];monkeypatch.setattr(nh,'send',lambda *a:calls.append(a) or ('RATE_LIMIT',429,60))
    m.alert_lifecycle.process_notifications(now=t+1)
    m.vault.set_notification_endpoint('S',URLS['S'])
    m.alert_lifecycle.process_notifications(now=t+61)
    assert len(calls)==1 and rows(m)[0]['state']=='SUPPRESSED'

def test_unknown_no_replay(console,monkeypatch):
    m,t,*_=case(console,monkeypatch)
    calls=[];monkeypatch.setattr(nh,'send',lambda *a:calls.append(a) or ('UNKNOWN',None,None))
    m.alert_lifecycle.process_notifications(now=t+1)
    assert rows(m)[0]['state']=='UNKNOWN'
    m.alert_lifecycle.process_notifications(now=t+120);assert len(calls)==1

def test_never_mirror_partial_smtp(console,monkeypatch):
    m,t,*_=case(console,monkeypatch)
    monkeypatch.setattr(mailer,'send_mail_receipts',lambda *a,**kw:{A:('UNKNOWN',None)})
    monkeypatch.setattr(nh,'send',lambda *a:pytest.fail('unexpected send'))
    m.alert_lifecycle.process_notifications(now=t+1);assert not rows(m)

def test_private_dns_refused_before_connection(monkeypatch):
    monkeypatch.setattr(nh.socket,'getaddrinfo',lambda *a,**kw:[(2,1,6,'',('127.0.0.1',443))])
    monkeypatch.setattr(nh.http.client,'HTTPSConnection',lambda *a,**kw:pytest.fail('unexpected connection'))
    assert nh._worker_request('webhook','example.test','/secret',{})==['REFUSED',None,None]

def test_vault_dedicated_web_permissions(console,monkeypatch):
    m,t,*_=case(console,monkeypatch)
    name='notification-webhook-S'
    with pytest.raises(KeyError):
        m.vault.get_secret(name)
    assert m.vault.read_secrets_once('fixture-master-password',[name])=={name:{}}
    form={'csrf':'ux-csrf','name':name,'notification_url':URLS['S']}
    assert console.request('POST','/vault-secret-save',form,token=console.session('approver'))[0]==403
    assert console.request('POST','/vault-secret-delete',{'csrf':'ux-csrf','name':name},token=console.session('approver'))[0]==403
    assert console.request('POST','/vault-secret-save',form,token=console.session())[0]==303
    assert URLS['S'] not in console.request('GET','/vault',token=console.session())[2]

def test_email_ack_review_confirm_replay(console,monkeypatch):
    m,t,item,alert,mail=case(console,monkeypatch,(),actions=True)
    m.alert_lifecycle.process_notifications(now=t+1)
    code,pause=tokens(mail);tok=console.session()
    assert code not in json.dumps([dict(r) for r in m.db.conn.execute('SELECT * FROM notification_email_actions').fetchall()])
    assert console.request('GET','/email-action',token=tok)[0]==200
    assert m.alert_lifecycle.get(alert['id'])['state']=='OPEN'
    f={'csrf':'ux-csrf','action':'review','code':code}
    assert console.request('POST','/email-action',dict(f,action='confirm'),token=tok)[0]==400
    assert console.request('POST','/email-action',dict(f,csrf='bad'),token=tok)[0]==403
    status,h,b=console.request('POST','/email-action',f,token=tok);assert status==200 and h['Cache-Control']=='no-store' and 'Confirm action' in b
    assert m.alert_lifecycle.get(alert['id'])['state']=='OPEN'
    assert console.request('POST','/email-action',dict(f,action='confirm'),token=tok)[0]==200
    assert m.alert_lifecycle.get(alert['id'])['state']=='ACKNOWLEDGED'
    assert console.request('POST','/email-action',f,token=tok)[0]==400
    assert console.request('POST','/email-action',dict(f,code=pause),token=tok)[0]==400

def test_email_pause_exact_sensor(console,monkeypatch):
    m,t,item,alert,mail=case(console,monkeypatch,(),actions=True)
    m.alert_lifecycle.process_notifications(now=t+1);_,code=tokens(mail)
    f={'csrf':'ux-csrf','action':'review','code':code};tok=console.session()
    assert console.request('POST','/email-action',f,token=console.session('operator'))[0]==400
    assert console.request('POST','/email-action',f,token=tok)[0]==200
    assert console.request('POST','/email-action',dict(f,action='confirm'),token=tok)[0]==200
    row=m.db.conn.execute('SELECT sensor_id,start_ts,end_ts FROM monitor_notification_pauses').fetchone()
    assert row['sensor_id']==item['id'] and row['end_ts']-row['start_ts']==300
    assert m.alert_lifecycle.get(alert['id'])['state']=='OPEN'

@pytest.mark.parametrize('reason',['expired','revoked','off','policy','smtp_unknown','role'])
def test_email_refused(console,monkeypatch,reason):
    m,t,item,alert,mail=case(console,monkeypatch,(),actions=True)
    if reason=='smtp_unknown':
        monkeypatch.setattr(mailer,'send_mail_receipts',lambda s,sub,b,**kw:mail.append(b) or {A:('UNKNOWN',None)})
    row=m.alert_lifecycle.process_notifications(now=t+1)[0];code=tokens(mail)[0];tok=console.session()
    if reason=='expired':
        m.db.conn.execute('UPDATE notification_email_actions SET expires_ts=?',(time.time()-1,));m.db.conn.commit()
    if reason=='revoked':
        assert console.request('POST','/notification-policy',{'csrf':'ux-csrf','action':'revoke_email_actions','delivery':str(row['id'])},token=tok)[0]==200
    if reason=='off':
        monkeypatch.delenv(ea.ENV)
    if reason=='policy':
        m.settings['smtp_to']+=',other@example.test'
    if reason=='role':
        tok=console.session('viewer')
    assert console.request('POST','/email-action',{'csrf':'ux-csrf','action':'review','code':code},token=tok)[0]==400
    assert m.alert_lifecycle.get(alert['id'])['state']=='OPEN'


def save_review(console,tok,form):
    import html
    status,headers,page=console.request('POST','/notification-policy',form,token=tok)
    assert status==200
    code=re.search(r'name=review value="([0-9a-f]{64})"',page).group(1)
    body=html.unescape(re.search(r'<textarea name=policy hidden>(.*?)</textarea>',page,re.S).group(1))
    assert console.request('POST','/notification-policy',dict(csrf='ux-csrf',action='save',review=code,policy=body),token=tok)[0]==200
    return json.loads(body)


def test_graphical_escalation_review(console,monkeypatch):
    from netconfig import notification_policy as np
    from test_parity05_notification_policy import B,E
    m,t,item,alert,mail=case(console,monkeypatch,())
    monkeypatch.setenv(np.WEB_ENV,'1');tok=console.session()
    status,headers,page=console.request('GET','/notification-policy',token=tok)
    assert status==200 and 'Global escalation levels' in page
    base=re.search(r'name="base" value="([^"]+)"',page).group(1)
    form=dict(csrf='ux-csrf',action='escalation_review',base=base,offset0='120',offset1='180',offset2='240',recipients0=[A,B],recipients1=E,recipients2=B)
    assert console.request('POST','/notification-policy',dict(form,offset1='121'),token=tok)[0]==400
    assert console.request('POST','/notification-policy',dict(form,recipients2='notapproved@example.test'),token=tok)[0]==400
    p=save_review(console,tok,form)
    assert p['escalation_seconds']==120 and p['escalation_recipients']==[A,B] and p['escalation_levels']==[{'after_seconds':180,'recipients':[E]},{'after_seconds':240,'recipients':[B]}]
    assert not mail and console.request('POST','/notification-policy',form,token=tok)[0]==400


def test_scoped_rotation_review(console,monkeypatch):
    from netconfig import notification_policy as np
    from test_parity05_notification_policy import B,E,config
    m,t,item,alert,mail=case(console,monkeypatch,())
    dev=m.inv.get(alert['device'])
    entry=dict(scope='device',target=alert['device'],binding=np.scope_binding('device',alert['device'],dev['host'],dev['created']),fallback=[B])
    config(m,monkeypatch,scope_overrides=[entry]);monkeypatch.setenv(np.WEB_ENV,'1');tok=console.session()
    status,headers,page=console.request('GET','/notification-policy?scope_index=0',token=tok)
    assert status==200 and 'Scoped rotation: device' in page
    base=re.search(r'name="base" value="([^"]+)"',page).group(1)
    f=dict(csrf='ux-csrf',action='rotation_review',base=base,scope_index='0',enabled='1',anchor='2000-01-01',days='7',**{f'member{i}':([A,E][i] if i<2 else '') for i in range(8)})
    p=save_review(console,tok,f)
    assert p['scope_overrides']==[dict(entry,rotation={'anchor':'2000-01-01','days':7,'roster':[A,E]})] and 'rotation' not in p
    assert not mail


def test_incomplete_claim_observation_remains_after_receipt(console,monkeypatch):
    from netconfig import notification_receipts as nr
    m,t,item,alert,mail=case(console,monkeypatch,())
    row=m.db.due_notifications(t+1)[0]
    pending,admitted=nr.claim(m.alert_lifecycle,row,dict(m.settings,smtp_to=A),t+1,True)
    assert pending==[A]
    tok=console.session();path='/notification-policy?delivery='+str(row['id'])
    assert 'Record incomplete-claim observation only' in console.request('GET',path,token=tok)[2]
    f=dict(csrf='ux-csrf',action='incomplete_observation',delivery=str(row['id']),recipient=A,attempt='1',outcome='UNRESOLVED',reference='INCOMPLETE-1')
    assert console.request('POST','/notification-policy',dict(f,action='unknown_observation'),token=tok)[0]==400
    assert console.request('POST','/notification-policy',f,token=tok)[0]==200
    assert console.request('POST','/notification-policy',f,token=tok)[0]==400
    assert nr.records(m.db.conn,row['id'])[0]['state']=='UNKNOWN'
    assert m.db.list_notifications()[0]['state']=='FAILED'
    nr.complete(m.alert_lifecycle,admitted,pending,{A:('ACCEPTED',None)},t+2,5,60,3600)
    assert 'INCOMPLETE-1' in console.request('GET',path,token=tok)[2]
    assert m.db.list_notifications()[0]['state']=='SENT'


def test_legacy_route_intent(console,monkeypatch):
    from test_parity05_notification_policy import transport
    m,t,item,alert=active_case(console,monkeypatch)
    calls=transport(monkeypatch)
    result=m.alert_lifecycle.process_notifications(now=t+1)[0]
    assert calls and result['state']=='SENT'
    path='/notification-policy?delivery='+str(result['id'])
    page=console.request('GET',path,token=console.session())[2]
    assert 'Legacy SMTP pre-send route intent' in page and 'pre-send intent only' in page
    assert not m.db.conn.execute('SELECT * FROM notification_recipient_receipts').fetchall()


def test_email_insecure_listener_refused(console,monkeypatch):
    m,t,item,alert,mail=case(console,monkeypatch,(),actions=True)
    m.alert_lifecycle.process_notifications(now=t+1);code=tokens(mail)[0]
    m.settings['cookie_secure']=False
    tok=console.session()
    assert console.request('GET','/email-action',token=tok)[0]==403
    assert console.request('POST','/email-action',{'csrf':'ux-csrf','action':'review','code':code},token=tok)[0]==400


@pytest.mark.parametrize('provider,status,reply,retry,expected',[
    ('slack',200,b'ok','',('ACCEPTED',200,None)),
    ('slack',200,b'error','',('UNKNOWN',200,None)),
    ('slack',429,b'','90',('RATE_LIMIT',429,90)),
    ('slack',429,b'','9999',('REFUSED',429,None)),
    ('teams',202,b'','',('ACCEPTED',202,None)),
    ('webhook',302,b'','',('UNKNOWN',302,None)),
    ('webhook',500,b'','',('UNKNOWN',500,None)),
])
def test_https_protocol(provider,status,reply,retry,expected,monkeypatch):
    calls=[]
    monkeypatch.setattr(nh.socket,'getaddrinfo',lambda *a,**kw:[(2,1,6,'',('8.8.8.8',443))])
    class Fake:
        def __init__(self,host,port,timeout,context):
            assert host=='host.example.test' and port==443 and timeout==3 and context.check_hostname
        def connect(self):
            pass
        def request(self,*a,**kw):
            calls.append((a,kw));assert a[0]=='POST' and a[1]=='/fixture' and not self.auto_open
        def getresponse(self):
            class Response:
                def __enter__(self):
                    return self
                def __exit__(self,*a):
                    pass
                def read(self,n):
                    assert n==65;return reply
                def getheader(self,*a):
                    return retry
            response=Response();response.status=status;return response
        def close(self):
            pass
    monkeypatch.setattr(nh.http.client,'HTTPSConnection',Fake)
    assert tuple(nh._worker_request(provider,'host.example.test','/fixture',{'alert_id':1}))==expected and len(calls)==1


def test_actual_worker_private_loopback_refusal():
    assert nh.send('webhook','localhost','/fixture',{'alert_id':1})==('REFUSED',None,None)


def test_email_audit_failure_rolls_back(console,monkeypatch):
    m,t,item,alert,mail=case(console,monkeypatch,(),actions=True)
    m.alert_lifecycle.process_notifications(now=t+1);code=tokens(mail)[0]
    tok=console.session();f={'csrf':'ux-csrf','action':'review','code':code}
    assert console.request('POST','/email-action',f,token=tok)[0]==200
    original=m.db.audit
    def fail(actor,action,*a):
        if action=='notification_email_action_consumed':
            raise RuntimeError('fixture')
        return original(actor,action,*a)
    monkeypatch.setattr(m.db,'audit',fail)
    assert console.request('POST','/email-action',dict(f,action='confirm'),token=tok)[0]==400
    assert m.alert_lifecycle.get(alert['id'])['state']=='OPEN'
    assert not m.db.conn.execute('SELECT * FROM notification_email_actions WHERE consumed_ts IS NOT NULL').fetchall()
    monkeypatch.setattr(m.db,'audit',original)
    assert console.request('POST','/email-action',f,token=tok)[0]==200
    assert console.request('POST','/email-action',dict(f,action='confirm'),token=tok)[0]==200


def test_email_old_cycle_refused(console,monkeypatch):
    m,t,item,alert,mail=case(console,monkeypatch,(),actions=True)
    m.alert_lifecycle.process_notifications(now=t+1);code=tokens(mail)[0]
    # Same alert ID can reopen. A newer last observation invalidates old links.
    m.db.reopen_operational_alert(alert['id'],t+10)
    assert console.request('POST','/email-action',{'csrf':'ux-csrf','action':'review','code':code},token=console.session())[0]==400


def test_policy_change_during_smtp_suppresses_companion_and_email(console,monkeypatch):
    from netconfig import notification_policy as np
    m,t,item,alert,mail=case(console,monkeypatch,actions=True)
    def changed(settings,subject,body,**kw):
        mail.append(body)
        p=json.loads(__import__('os').environ[np.ENV]);p['repeat_seconds']=120
        monkeypatch.setenv(np.ENV,json.dumps(p))
        return {A:('ACCEPTED',None)}
    monkeypatch.setattr(mailer,'send_mail_receipts',changed)
    monkeypatch.setattr(nh,'send',lambda *a:pytest.fail('unexpected send'))
    assert m.alert_lifecycle.process_notifications(now=t+1)[0]['state']=='SENT'
    assert not rows(m)
    code=tokens(mail)[0]
    assert console.request('POST','/email-action',{'csrf':'ux-csrf','action':'review','code':code},token=console.session())[0]==400


def test_new_tables_survive_offline_rebuild(tmp_path):
    import sqlite3
    from netconfig.db import Database
    from test_seven_day_retention import rebuild_tool
    source,target=tmp_path/'source.db',tmp_path/'rebuilt.db'
    db=Database(str(source))
    db.conn.execute("INSERT INTO notification_https_deliveries VALUES(1,'S','slack','route','policy','alert','UNKNOWN',1,100,100)")
    db.conn.execute("INSERT INTO notification_https_attempts VALUES(1,'S',1,100,NULL,'UNKNOWN',NULL)")
    db.conn.execute("INSERT INTO notification_email_actions(token_hash,delivery_id,attempt,action,alert_proof,scope_proof,config_proof,issued_ts,expires_ts) VALUES(?,1,1,'ack','alert','','config',100,700)",('a'*64,))
    db.conn.commit()
    tables=['notification_https_deliveries','notification_https_attempts','notification_email_actions']
    expected={table:[tuple(r) for r in db.conn.execute('SELECT * FROM '+table).fetchall()] for table in tables};db.close()
    result=rebuild_tool().rebuild(source,target,reserve=0,require_idle=False)
    assert not result['applied']
    with sqlite3.connect(target) as conn:
        assert {table:conn.execute('SELECT * FROM '+table).fetchall() for table in tables}==expected
