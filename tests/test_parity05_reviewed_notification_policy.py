"""Reviewed DB authority, scope inheritance, and linked automatic recovery."""
import html
import json
import re
import pytest
from netconfig import notification_policy as np
from test_parity05_notification_policy import active_case,config,transport,A,B,E
from test_parity04_azure_health import record,DEVICE
from test_web_ux import console


def revised(console,monkeypatch,**changes):
    m,t,item,alert=active_case(console,monkeypatch)
    data=json.loads(__import__('os').environ[np.ENV])
    monkeypatch.setenv(np.WEB_ENV,'1')
    return m,t,item,alert,json.dumps(dict(data,**changes))


def test_review_save_and_outbox(console,monkeypatch):
    m,t,item,alert,raw=revised(console,monkeypatch,shifts=[],fallback=[B])
    assert np.route(np.read(m.settings,m.db.conn),'ALERT_OPEN',t)[0]==[A]
    body,stamp,revision=np.review(m,raw)
    assert revision.startswith('seed:')
    assert not m.db.conn.execute('SELECT * FROM notification_policy_revisions').fetchall()
    assert np.save(m,body,stamp,'admin')==1
    assert np.route(np.read(m.settings,m.db.conn),'ALERT_OPEN',t)[0]==[B]
    calls=transport(monkeypatch)
    assert m.alert_lifecycle.process_notifications(now=t+1)[0]['state']=='SENT'
    assert calls[0][0]==B
    assert any(a['action']=='notification_policy_save' for a in m.db.recent_audit())
    with pytest.raises(ValueError,match='review changed'):
        np.save(m,body,stamp,'admin')


def test_review_invalid_and_stale_authority(console,monkeypatch):
    m,t,item,alert,raw=revised(console,monkeypatch,shifts=[],fallback=[B])
    body,stamp,_=np.review(m,raw)
    with pytest.raises(ValueError):
        np.save(m,json.dumps(dict(json.loads(body),fallback=['no@example.test'])),stamp,'admin')
    m.settings['smtp_to']+=',extra@example.test'
    with pytest.raises(ValueError,match='review changed'):
        np.save(m,body,stamp,'admin')
    assert not m.db.conn.execute('SELECT * FROM notification_policy_revisions').fetchall()
    monkeypatch.delenv(np.WEB_ENV)
    with pytest.raises(ValueError):
        np.review(m,raw)


def test_seed_drift_fails_closed(console,monkeypatch):
    m,t,item,alert,raw=revised(console,monkeypatch,shifts=[],fallback=[B])
    body,stamp,_=np.review(m,raw); np.save(m,body,stamp,'admin')
    monkeypatch.setenv(np.ENV,json.dumps(dict(json.loads(raw),max_repeats=0)))
    calls=transport(monkeypatch)
    row=m.alert_lifecycle.process_notifications(now=t+1)[0]
    assert row['state']=='PENDING' and row['attempts']==0 and not calls


def test_audit_rollback(console,monkeypatch):
    m,t,item,alert,raw=revised(console,monkeypatch)
    body,stamp,_=np.review(m,raw)
    def fail(*args):
        raise RuntimeError('audit fixture')
    monkeypatch.setattr(m.db,'audit',fail)
    with pytest.raises(RuntimeError):
        np.save(m,body,stamp,'admin')
    assert not m.db.conn.execute('SELECT * FROM notification_policy_revisions').fetchall()


def test_web_review_save_and_permissions(console,monkeypatch):
    m,t,item,alert,raw=revised(console,monkeypatch,shifts=[],fallback=[B])
    form={'csrf':'ux-csrf','action':'review','policy':raw}
    assert console.request('POST','/notification-policy',form,token=console.session('viewer'))[0]==403
    tok=console.session()
    assert console.request('POST','/notification-policy',dict(form,csrf='invalid'),token=tok)[0]==403
    code,headers,page=console.request('POST','/notification-policy',form,token=tok)
    assert code==200 and headers['Cache-Control']=='no-store'
    stamp=re.search(r'name=review value="([a-f0-9]{64})"',page).group(1)
    body=html.unescape(re.search(r'<textarea name=policy hidden>(.*?)</textarea>',page,re.S).group(1))
    assert not m.db.conn.execute('SELECT * FROM notification_policy_revisions').fetchall()
    before=m.db.list_notifications()
    save=dict(form,action='save',policy=body,review=stamp)
    assert console.request('POST','/notification-policy',save,token=tok)[0]==200
    assert console.request('POST','/notification-policy',save,token=tok)[0]==400
    assert m.db.list_notifications()==before
    assert 'revision:1:' in console.request('GET','/notification-policy',token=tok)[2]
    preview=console.request('GET','/notification-policy?id='+str(alert['id']),token=tok)[2]
    assert 'Current exact scope identities' in preview
    dev=m.inv.get(DEVICE)
    assert np.scope_binding('device',DEVICE,dev['host'],dev['created']) in preview


def test_scoped_schedule_escalation_and_reminder(console,monkeypatch):
    m,t,item,alert=active_case(console,monkeypatch)
    dev=m.inv.get(DEVICE)
    entry=dict(scope='device',target=DEVICE,binding=np.scope_binding('device',DEVICE,dev['host'],dev['created']),
               timezone='UTC',shifts=[],holidays={},fallback=[B],repeat_seconds=60,max_repeats=1,
               escalation_seconds=120,escalation_recipients=[A],recovery_delay_seconds=60)
    config(m,monkeypatch,max_repeats=0,escalation_seconds=0,escalation_recipients=[],scope_overrides=[entry])
    p=np.effective(m,np.read(m.settings),alert)
    assert p['zone'].key=='UTC' and p['recovery_delay_seconds']==60
    assert np.route(p,'ALERT_OPEN',t)[0]==[B]
    calls=transport(monkeypatch)
    for offset in (1,61,121,181):
        m.alert_lifecycle.process_notifications(now=t+offset)
    assert [c[0] for c in calls]==[B,B,A]


def test_recovery_wait_and_linked_up(console,monkeypatch):
    m,t,item,alert=active_case(console,monkeypatch,recovery_delay_seconds=60)
    calls=transport(monkeypatch)
    m.alert_lifecycle.process_notifications(now=t+1)
    record(m,t=t+10)
    row=m.alert_lifecycle.process_notifications(now=t+11)[0]
    assert row['kind']=='ALERT_RESOLVED' and row['attempts']==0 and 'linked Up' in row['last_error']
    record(m,t=t+40);record(m,t=t+70)
    assert m.alert_lifecycle.process_notifications(now=t+71)[0]['state']=='SENT'
    assert len(calls)==2


def test_recovery_superseded_by_new_outage(console,monkeypatch):
    m,t,item,alert=active_case(console,monkeypatch,recovery_delay_seconds=60)
    calls=transport(monkeypatch)
    m.alert_lifecycle.process_notifications(now=t+1)
    record(m,t=t+10)
    m.alert_lifecycle.process_notifications(now=t+11)
    record(m,'Unavailable',t+30)
    rows=m.alert_lifecycle.process_notifications(now=t+71)
    assert any(r['kind']=='ALERT_RESOLVED' and r['state']=='SUPPRESSED' for r in rows)
    assert not any('Resolved' in x[1] for x in calls)


def _receipt_case(console,monkeypatch,**changes):
    from netconfig import mailer
    m,t,item,alert=active_case(console,monkeypatch,recipient_receipts=True,shifts=[],fallback=[A,B],**changes)
    monkeypatch.setattr(mailer,'resolve_auth',lambda *_:(None,None))
    return m,t,item,alert


def test_recipient_transient_retry_excludes_accepted_and_web(console,monkeypatch):
    from netconfig import mailer,notification_receipts as nr
    m,t,item,alert=_receipt_case(console,monkeypatch)
    calls=[]
    def submit(settings,*args,**kwargs):
        route=settings['smtp_to'];calls.append(route)
        return {A:('ACCEPTED',None),B:('RETRY',450)} if len(calls)==1 else {B:('ACCEPTED',None)}
    monkeypatch.setattr(mailer,'send_mail_receipts',submit)
    row=m.alert_lifecycle.process_notifications(now=t+1)[0]
    assert row['state']=='RETRY'
    assert [(r['recipient'],r['state'],r['attempts']) for r in nr.records(m.db.conn,row['id'])]==[(A,'ACCEPTED',1),(B,'RETRY',1)]
    row=m.alert_lifecycle.process_notifications(now=t+61)[0]
    assert row['state']=='SENT' and calls==[A+','+B,B]
    assert [(r['state'],r['attempts']) for r in nr.records(m.db.conn,row['id'])]==[('ACCEPTED',1),('ACCEPTED',2)]
    attempts=m.db.conn.execute('SELECT recipient,attempt,state,smtp_code,completed_ts FROM notification_recipient_attempts WHERE delivery_id=? ORDER BY attempt,recipient',(row['id'],)).fetchall()
    assert [(r['recipient'],r['attempt'],r['state'],r['smtp_code']) for r in attempts]==[(B,1,'RETRY',450),(A,1,'ACCEPTED',None),(B,2,'ACCEPTED',None)]
    assert all(r['completed_ts'] is not None for r in attempts)
    code,headers,body=console.request('GET','/notification-policy?delivery='+str(row['id']),token=console.session())
    assert code==200 and headers['Cache-Control']=='no-store' and A in body and 'ACCEPTED' in body
    assert console.request('GET','/notification-policy?delivery='+str(row['id']),token=console.session('viewer'))[0]==403


def test_fixed_route_drift_never_retargets(console,monkeypatch):
    from netconfig import mailer,notification_receipts as nr
    m,t,item,alert=_receipt_case(console,monkeypatch)
    calls=[]
    monkeypatch.setattr(mailer,'send_mail_receipts',lambda settings,*a,**kw:calls.append(settings['smtp_to']) or {A:('ACCEPTED',None),B:('RETRY',450)})
    row=m.alert_lifecycle.process_notifications(now=t+1)[0]
    config(m,monkeypatch,recipient_receipts=True,shifts=[],fallback=[E])
    row=m.alert_lifecycle.process_notifications(now=t+61)[0]
    assert row['state']=='FAILED' and len(calls)==1
    assert [r['state'] for r in nr.records(m.db.conn,row['id'])]==['ACCEPTED','SUPPRESSED']


def test_uncertain_envelope_terminal(console,monkeypatch):
    from netconfig import mailer,notification_receipts as nr
    m,t,item,alert=_receipt_case(console,monkeypatch)
    calls=[]
    monkeypatch.setattr(mailer,'send_mail_receipts',lambda settings,*a,**kw:calls.append(settings['smtp_to']) or {A:('UNKNOWN',None),B:('RETRY',450)})
    row=m.alert_lifecycle.process_notifications(now=t+1)[0]
    assert row['state']=='FAILED'
    assert [r['state'] for r in nr.records(m.db.conn,row['id'])]==['UNKNOWN','SUPPRESSED']
    assert not m.alert_lifecycle.process_notifications(now=t+300) and len(calls)==1


def test_disabled_receipts_never_fall_back_to_legacy(console,monkeypatch):
    from netconfig import mailer,notification_receipts as nr
    m,t,item,alert=_receipt_case(console,monkeypatch)
    monkeypatch.setattr(mailer,'send_mail_receipts',lambda *a,**kw:{A:('ACCEPTED',None),B:('RETRY',450)})
    row=m.alert_lifecycle.process_notifications(now=t+1)[0]
    config(m,monkeypatch,recipient_receipts=False,shifts=[],fallback=[A,B])
    calls=transport(monkeypatch)
    row=m.alert_lifecycle.process_notifications(now=t+61)[0]
    assert row['state']=='SUPPRESSED' and not calls
    assert [r['state'] for r in nr.records(m.db.conn,row['id'])]==['ACCEPTED','SUPPRESSED']


def test_crash_claim_is_durable_and_not_replayed(console,monkeypatch):
    from netconfig import notification_receipts as nr
    m,t,item,alert=_receipt_case(console,monkeypatch)
    row=m.db.due_notifications(t+1)[0]
    pending,admitted=nr.claim(m.alert_lifecycle,row,dict(m.settings,smtp_to=A+','+B),t+1,True)
    assert pending==[A,B] and admitted['state']=='FAILED'
    assert nr.claim(m.alert_lifecycle,row,dict(m.settings,smtp_to=A+','+B),t+2,True)==([],None)
    calls=transport(monkeypatch)
    assert not m.alert_lifecycle.process_notifications(now=t+300) and not calls
    assert [r['state'] for r in nr.records(m.db.conn,row['id'])]==['UNKNOWN','UNKNOWN']


def test_transport_receipts_explicit_refusals_and_ambiguity():
    from netconfig import mailer
    import smtplib
    class Fake:
        result={B:(450,b'busy')}
        def __init__(self,*a,**kw):
            pass
        def ehlo(self):
            pass
        def quit(self):
            pass
        def send_message(self,msg):
            if isinstance(self.result,Exception):
                raise self.result
            return self.result
    settings=dict(smtp_host='localhost',smtp_starttls=False,smtp_to=A+','+B)
    assert mailer.send_mail_receipts(settings,'fixture','body',_smtp=Fake)=={A:('ACCEPTED',None),B:('RETRY',450)}
    Fake.result=smtplib.SMTPRecipientsRefused({A:(550,b'no'),B:(451,b'later')})
    assert mailer.send_mail_receipts(settings,'fixture','body',_smtp=Fake)=={A:('REJECTED',550),B:('RETRY',451)}
    Fake.result=TimeoutError('ambiguous')
    assert mailer.send_mail_receipts(settings,'fixture','body',_smtp=Fake)=={A:('UNKNOWN',None),B:('UNKNOWN',None)}


def test_web_review_token_cannot_be_used_after_session_reset(console,monkeypatch):
    m,t,item,alert,raw=revised(console,monkeypatch)
    tok=console.session()
    form={'csrf':'ux-csrf','action':'review','policy':raw}
    code,_,page=console.request('POST','/notification-policy',form,token=tok)
    assert code==200
    stamp=re.search(r'name=review value="([a-f0-9]{64})"',page).group(1)
    body=html.unescape(re.search(r'<textarea name=policy hidden>(.*?)</textarea>',page,re.S).group(1))
    # New session object (same fixture token) loses the review slot.
    tok=console.session()
    assert console.request('POST','/notification-policy',dict(form,action='save',policy=body,review=stamp),token=tok)[0]==400
    assert not m.db.conn.execute('SELECT * FROM notification_policy_revisions').fetchall()


def test_persisted_authority_and_receipts_survive_offline_rebuild(tmp_path,monkeypatch):
    import sqlite3
    from netconfig.db import Database
    from test_seven_day_retention import rebuild_tool
    from types import SimpleNamespace
    source,target=tmp_path/'fixture.db',tmp_path/'rebuilt.db'
    db=Database(str(source))
    settings=dict(smtp_to=A+','+B+','+E)
    manager=SimpleNamespace(db=db,settings=settings)
    data=config(manager,monkeypatch)
    monkeypatch.setenv(np.WEB_ENV,'1')
    body,stamp,_=np.review(manager,json.dumps(dict(data,shifts=[],fallback=[B])))
    np.save(manager,body,stamp,'admin')
    db.conn.execute("INSERT INTO notification_recipient_receipts(delivery_id,recipient,ordinal,route_digest,state,attempts) VALUES(1,?,0,?,'UNKNOWN',1)",(A,'0'*64))
    db.conn.execute("INSERT INTO notification_recipient_attempts(delivery_id,recipient,attempt,admitted_ts,state) VALUES(1,?,1,100,'UNKNOWN')",(A,))
    db.conn.commit()
    tables=['notification_policy_revisions','notification_recipient_receipts','notification_recipient_attempts']
    expected={table:[tuple(r) for r in db.conn.execute('SELECT * FROM '+table).fetchall()] for table in tables}
    db.close()
    result=rebuild_tool().rebuild(source,target,reserve=0,require_idle=False)
    assert not result['applied']
    with sqlite3.connect(target) as conn:
        assert {table:conn.execute('SELECT * FROM '+table).fetchall() for table in tables}==expected
    reopened=Database(str(target))
    try:
        assert np.route(np.read(settings,reopened.conn),'ALERT_OPEN',100)[0]==[B]
    finally:
        reopened.close()


def test_permanent_refusal_and_retry_exhaustion(console,monkeypatch):
    from netconfig import mailer,notification_receipts as nr
    m,t,item,alert=_receipt_case(console,monkeypatch)
    m.settings['operational_notification_max_attempts']=1
    monkeypatch.setattr(mailer,'send_mail_receipts',lambda *a,**kw:{A:('REJECTED',550),B:('RETRY',450)})
    row=m.alert_lifecycle.process_notifications(now=t+1)[0]
    assert row['state']=='FAILED'
    assert [(r['state'],r['smtp_code']) for r in nr.records(m.db.conn,row['id'])]==[('REJECTED',550),('EXHAUSTED',450)]
    assert not m.alert_lifecycle.process_notifications(now=t+301)


def test_actual_loopback_smtp_partial_and_retry_envelope():
    import socketserver
    import threading
    from netconfig import mailer
    accepted=[]
    class SMTPFixture(socketserver.StreamRequestHandler):
        def handle(self):
            self.wfile.write(b'220 fixture ESMTP\r\n');self.wfile.flush()
            current=[]
            while True:
                data=self.rfile.readline(8192)
                if not data:
                    return
                line=data.decode('ascii','replace').strip()
                upper=line.upper()
                if upper.startswith(('EHLO ','HELO ')):
                    response=b'250 fixture\r\n'
                elif upper.startswith('MAIL FROM:'):
                    response=b'250 sender\r\n';current=[]
                elif upper.startswith('RCPT TO:'):
                    if B in line and not accepted:
                        response=b'450 temporary refusal\r\n'
                    else:
                        response=b'250 recipient\r\n';current.append(B if B in line else A)
                elif upper=='DATA':
                    self.wfile.write(b'354 finish with dot\r\n');self.wfile.flush()
                    while True:
                        chunk=self.rfile.readline(8192)
                        if not chunk:
                            return
                        if chunk==b'.\r\n':
                            break
                    accepted.append(current[:]);response=b'250 queued\r\n'
                elif upper=='QUIT':
                    self.wfile.write(b'221 bye\r\n');self.wfile.flush();return
                else:
                    response=b'250 ok\r\n'
                self.wfile.write(response);self.wfile.flush()
    with socketserver.TCPServer(('127.0.0.1',0),SMTPFixture) as server:
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            settings=dict(smtp_host='127.0.0.1',smtp_port=server.server_address[1],smtp_from='fixture@example.test',smtp_starttls=False,smtp_to=A+','+B)
            assert mailer.send_mail_receipts(settings,'fixture','body')=={A:('ACCEPTED',None),B:('RETRY',450)}
            assert mailer.send_mail_receipts(dict(settings,smtp_to=B),'fixture','body')=={B:('ACCEPTED',None)}
            assert accepted==[[A],[B]]
        finally:
            server.shutdown();thread.join(timeout=5)
