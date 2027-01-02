"""Original NTF-05 calendar rotation and delegated graphical editor."""
import html
import json
import re
from datetime import datetime
from zoneinfo import ZoneInfo
import pytest
from netconfig import notification_policy as np
from test_parity05_notification_policy import active_case,config,transport,A,B,E
from test_web_ux import console
ROT={'anchor':'2026-12-01','days':7,'roster':[A,B,E]}

def parsed(**changes):
    data=dict(repeat_seconds=60,max_repeats=2,escalation_seconds=120,timezone='Asia/Taipei',shifts=[dict(days=list(range(1,8)),start='00:00',end='24:00',recipients=[A])],fallback=[B],escalation_recipients=[E])
    data.update(changes)
    return np.parse({'smtp_to':','.join([A,B,E])},json.dumps(data))

def ts(day):
    return datetime.fromisoformat(day).replace(tzinfo=ZoneInfo('Asia/Taipei')).timestamp()

@pytest.mark.parametrize('day,expected',[('2026-11-30T23:59:59',A),('2026-12-01T00:00:00',A),('2026-12-07T23:59:59',A),('2026-12-08T00:00:00',B),('2026-12-15T00:00:00',E),('2026-12-22T00:00:00',A)])
def test_rotation_calendar(day,expected):
    assert np.route(parsed(rotation=ROT),'ALERT_OPEN',ts(day))[0]==[expected]

@pytest.mark.parametrize('rotation',[dict(ROT,anchor='2026-02-30'),dict(ROT,days=True),dict(ROT,days=29),dict(ROT,roster=[A,A]),dict(ROT,roster=[A,'unapproved@example.test']),dict(ROT,roster=[A]),dict(ROT,extra=1)])
def test_invalid_rotation(rotation):
    with pytest.raises(ValueError):
        parsed(rotation=rotation)

def test_holiday_and_escalation_precedence():
    p=parsed(rotation=ROT,holidays={'2026-12-08':[]})
    assert np.route(p,'ALERT_OPEN',ts('2026-12-08'))[0]==[]
    assert np.route(p,'ALERT_ESCALATION',ts('2026-12-08'))[0]==[E]

def test_rotation_delivery_and_scoped_disable(console,monkeypatch):
    m,t,item,alert=active_case(console,monkeypatch,rotation=dict(ROT,anchor='2000-01-01',days=1))
    expected=np.route(np.read(m.settings),'ALERT_OPEN',t+1)[0]
    calls=transport(monkeypatch)
    assert m.alert_lifecycle.process_notifications(now=t+1)[0]['state']=='SENT'
    assert calls[0][0]==expected[0]
    dev=m.inv.get(alert['device'])
    config(m,monkeypatch,rotation=ROT,scope_overrides=[dict(scope='device',target=alert['device'],binding=np.scope_binding('device',alert['device'],dev['host'],dev['created']),rotation=None)])
    assert np.effective(m,np.read(m.settings),alert)['rotation'] is None

def test_graphical_review_save_and_stale_form(console,monkeypatch):
    m,t,item,alert=active_case(console,monkeypatch)
    monkeypatch.setenv(np.WEB_ENV,'1'); tok=console.session()
    page=console.request('GET','/notification-policy',token=tok)[2]
    assert 'Global on-call rotation and roster' in page
    base=re.search(r'name="base" value="([^"]+)"',page).group(1)
    form=dict(csrf='ux-csrf',action='rotation_review',base=base,enabled='1',anchor=ROT['anchor'],days='7',**{f'member{i}':([A,B,E][i] if i<3 else '') for i in range(8)})
    assert console.request('POST','/notification-policy',form,token=console.session('viewer'))[0]==403
    assert console.request('POST','/notification-policy',dict(form,csrf='bad'),token=tok)[0]==403
    assert console.request('POST','/notification-policy',dict(form,member0='unapproved@example.test'),token=tok)[0]==400
    code,headers,page=console.request('POST','/notification-policy',form,token=tok)
    assert code==200 and headers['Cache-Control']=='no-store'
    assert not m.db.conn.execute('SELECT * FROM notification_policy_revisions').fetchall()
    token=re.search(r'name=review value="([a-f0-9]{64})"',page).group(1)
    body=html.unescape(re.search(r'<textarea name=policy hidden>(.*?)</textarea>',page,re.S).group(1))
    assert json.loads(body)['rotation']==ROT
    assert console.request('POST','/notification-policy',dict(csrf='ux-csrf',action='save',policy=body,review=token),token=tok)[0]==200
    assert np.read(m.settings,m.db.conn)['rotation']==ROT
    assert console.request('POST','/notification-policy',form,token=tok)[0]==400

LEVELS=[dict(after_seconds=180,recipients=[B]),dict(after_seconds=240,recipients=[A])]

@pytest.mark.parametrize('changes',[dict(recipient_receipts=False),dict(escalation_levels=[dict(after_seconds=121,recipients=[B])]),dict(escalation_levels=[dict(after_seconds=180,recipients=['no@example.test'])]),dict(escalation_levels=LEVELS+[dict(after_seconds=300,recipients=[B])])])
def test_invalid_multi_level(changes):
    data=dict(recipient_receipts=True,escalation_levels=LEVELS);data.update(changes)
    with pytest.raises(ValueError):
        parsed(**data)

@pytest.mark.parametrize('stop',[False,True])
def test_multi_level_delivery(console,monkeypatch,stop):
    from netconfig import mailer
    m,t,item,alert=active_case(console,monkeypatch,max_repeats=0,recipient_receipts=True,escalation_levels=LEVELS)
    calls=[]
    monkeypatch.setattr(mailer,'resolve_auth',lambda *_:(None,None))
    def send(settings,*args,**kwargs):
        recipient=settings['smtp_to'];calls.append(recipient)
        return {recipient:('UNKNOWN',None) if stop and len(calls)==2 else ('ACCEPTED',None)}
    monkeypatch.setattr(mailer,'send_mail_receipts',send)
    for offset in (1,121,181,241,301):
        m.alert_lifecycle.process_notifications(now=t+offset)
    assert calls==([A,E] if stop else [A,E,B,A])
    rows=m.db.list_notifications()
    assert [r['kind'] for r in reversed(rows)]==(['ALERT_OPEN','ALERT_ESCALATION'] if stop else ['ALERT_OPEN','ALERT_ESCALATION','ALERT_ESCALATION_2','ALERT_ESCALATION_3'])

def test_new_route_snapshot_preserves_historical_authority(console,monkeypatch):
    from netconfig import mailer
    m,t,item,alert=active_case(console,monkeypatch,recipient_receipts=True,rotation=dict(ROT,anchor='2000-01-01',days=1))
    monkeypatch.setattr(mailer,'resolve_auth',lambda *_:(None,None))
    monkeypatch.setattr(mailer,'send_mail_receipts',lambda settings,*a,**kw:{settings['smtp_to']:('ACCEPTED',None)})
    row=m.alert_lifecycle.process_notifications(now=t+1)[0]
    audit=m.db.conn.execute("SELECT detail FROM audit WHERE action='notification_route_authority' AND target=?",(str(row['id']),)).fetchone()
    assert audit
    snapshot=json.loads(audit['detail'])
    assert snapshot['attempt']==1 and snapshot['route']=='on-call rotation' and snapshot['authority']=='os'
    import os
    assert snapshot['policy_digest']==np.digest(os.environ[np.ENV])
    config(m,monkeypatch,shifts=[],fallback=[B])
    assert json.loads(m.db.conn.execute("SELECT detail FROM audit WHERE action='notification_route_authority' AND target=?",(str(row['id']),)).fetchone()['detail'])==snapshot

def test_unknown_observation_never_replays_or_changes_receipts(console,monkeypatch):
    from netconfig import mailer,notification_receipts as nr
    m,t,item,alert=active_case(console,monkeypatch,recipient_receipts=True)
    monkeypatch.setattr(mailer,'resolve_auth',lambda *_:(None,None))
    calls=[]
    monkeypatch.setattr(mailer,'send_mail_receipts',lambda settings,*a,**kw:calls.append(settings['smtp_to']) or {A:('UNKNOWN',None)})
    row=m.alert_lifecycle.process_notifications(now=t+1)[0]
    before=nr.records(m.db.conn,row['id']); tok=console.session()
    assert row['state']=='FAILED' and before[0]['state']=='UNKNOWN'
    form=dict(csrf='ux-csrf',action='unknown_observation',delivery=str(row['id']),recipient=A,attempt='1',outcome='REPORTED_ACCEPTED',reference='MAIL-LOG-123')
    url='/notification-policy?delivery='+str(row['id'])
    assert 'Record observation only' in console.request('GET',url,token=tok)[2]
    assert console.request('POST','/notification-policy',form,token=console.session('viewer'))[0]==403
    assert console.request('POST','/notification-policy',dict(form,csrf='bad'),token=tok)[0]==403
    assert console.request('POST','/notification-policy',dict(form,recipient=B),token=tok)[0]==400
    assert console.request('POST','/notification-policy',dict(form,attempt='2'),token=tok)[0]==400
    assert console.request('POST','/notification-policy',form,token=tok)[0]==200
    assert console.request('POST','/notification-policy',form,token=tok)[0]==400
    assert 'MAIL-LOG-123' in console.request('GET',url,token=tok)[2]
    assert nr.records(m.db.conn,row['id'])==before and m.db.list_notifications()[0]==row
    assert not m.alert_lifecycle.process_notifications(now=t+301) and calls==[A]

def test_legacy_opening_cannot_be_promoted_to_extra_escalation(console,monkeypatch):
    from netconfig import mailer
    m,t,item,alert=active_case(console,monkeypatch,max_repeats=0)
    legacy=transport(monkeypatch)
    assert m.alert_lifecycle.process_notifications(now=t+1)[0]['state']=='SENT'
    config(m,monkeypatch,max_repeats=0,recipient_receipts=True,escalation_levels=LEVELS)
    tracked=[]
    monkeypatch.setattr(mailer,'send_mail_receipts',lambda settings,*a,**kw:tracked.append(settings['smtp_to']) or {settings['smtp_to']:('ACCEPTED',None)})
    for offset in (121,181,241,301):
        m.alert_lifecycle.process_notifications(now=t+offset)
    assert len(legacy)==1 and tracked==[E]


def test_rotation_retry_does_not_retarget(console,monkeypatch):
    from netconfig import mailer,notification_receipts as nr
    m,t,item,alert=active_case(console,monkeypatch,recipient_receipts=True,rotation=dict(ROT,anchor='2000-01-01',days=1))
    calls=[]
    monkeypatch.setattr(mailer,'resolve_auth',lambda *_:(None,None))
    def send(settings,*a,**kw):
        address=settings['smtp_to'];calls.append(address);return {address:('RETRY',450)}
    monkeypatch.setattr(mailer,'send_mail_receipts',send)
    row=m.alert_lifecycle.process_notifications(now=t+1)[0]
    assert row['state']=='RETRY'
    different=next(x for x in [A,B,E] if x!=calls[0])
    config(m,monkeypatch,recipient_receipts=True,shifts=[],fallback=[different])
    result=m.alert_lifecycle.process_notifications(now=t+61)[0]
    assert result['state']=='FAILED' and len(calls)==1 and nr.records(m.db.conn,row['id'])[0]['state']=='SUPPRESSED'
