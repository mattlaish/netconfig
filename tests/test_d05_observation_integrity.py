"""D05 existing audit-only reconciliation, synthetic local console; no external transport."""
import json
import pytest
from netconfig import notification_reconciliation as nr, notification_https as nh, mailer
from test_parity05_independent_https import independent
from test_parity05_https_email import case, rows
from test_parity05_notification_policy import A
from test_web_ux import console


def notes(m):
    return [dict(r) for r in m.db.conn.execute(
        'SELECT action,target,actor,detail FROM audit WHERE action IN (?,?,?,?) ORDER BY id',
        (nr.ACTION,nr.INCOMPLETE,nr.HTTPS_OBSERVATION,nr.HTTPS_INCOMPLETE)).fetchall()]


def snapshot(m):
    return {table:[dict(r) for r in m.db.conn.execute('SELECT * FROM '+table).fetchall()]
            for table in ('notification_deliveries','notification_https_deliveries',
                          'notification_https_attempts','notification_https_independent',
                          'notification_recipient_receipts','notification_recipient_attempts',
                          'notification_email_actions')}


def test_https_phase_specific_annotation(console,monkeypatch):
    m,t,_=independent(console,monkeypatch)
    tok=console.session(); forms=[]
    def send(*args):
        ident=rows(m)[0]['delivery_id']
        f=dict(csrf='ux-csrf',action='https_incomplete_observation',delivery=str(ident),alias='S',attempt='1',outcome='UNRESOLVED',reference='BEFORE-1')
        forms.append(f)
        page=console.request('GET',f'/notification-policy?delivery={ident}',token=tok)[2]
        assert 'value="https_incomplete_observation"' in page
        before=snapshot(m)
        assert console.request('POST','/notification-policy',dict(f,action='https_observation'),token=tok)[0]==400
        assert not notes(m)
        assert console.request('POST','/notification-policy',f,token=tok)[0]==200
        assert snapshot(m)==before
        return ('UNKNOWN',None,None)
    monkeypatch.setattr(nh,'send',send)
    m.alert_lifecycle.process_notifications(now=t+1)
    f=forms[0]; before=snapshot(m)
    assert len(notes(m))==1 and json.loads(notes(m)[0]['detail'])['claim_incomplete_at_observation'] is True
    assert console.request('POST','/notification-policy',dict(f,reference='STALE-1'),token=tok)[0]==400
    page=console.request('GET','/notification-policy?delivery='+f['delivery'],token=tok)[2]
    assert 'BEFORE-1' in page and 'value="https_observation"' in page
    assert 'value="https_incomplete_observation"' not in page
    f=dict(f,action='https_observation',reference='AFTER-1')
    assert console.request('POST','/notification-policy',f,token=tok)[0]==200
    assert console.request('POST','/notification-policy',f,token=tok)[0]==400
    assert [n['action'] for n in notes(m)]==[nr.HTTPS_INCOMPLETE,nr.HTTPS_OBSERVATION]
    assert json.loads(notes(m)[1]['detail'])['claim_incomplete_at_observation'] is False
    assert snapshot(m)==before
    monkeypatch.setattr(nh,'send',lambda *a:pytest.fail('unexpected replay'))
    m.alert_lifecycle.process_notifications(now=t+120)
    assert snapshot(m)==before


@pytest.mark.parametrize('transport',['smtp','https'])
@pytest.mark.parametrize('publication',['missing','changed'])
def test_observation_requires_exact_audit_publication(console,monkeypatch,transport,publication):
    if transport=='https':
        m,t,_=independent(console,monkeypatch)
        monkeypatch.setattr(nh,'send',lambda *a:('UNKNOWN',None,None))
        row=m.alert_lifecycle.process_notifications(now=t+1)[0]
        f=dict(action='https_observation',alias='S')
    else:
        m,t,*_=case(console,monkeypatch,())
        monkeypatch.setattr(mailer,'send_mail_receipts',lambda *a,**k:{A:('UNKNOWN',None)})
        row=m.alert_lifecycle.process_notifications(now=t+1)[0]
        f=dict(action='unknown_observation',recipient=A)
    assert row['state']=='FAILED'
    tok=console.session()
    f.update(csrf='ux-csrf',delivery=str(row['id']),attempt='1',outcome='UNRESOLVED',reference='AUDIT-1')
    before=snapshot(m); old=m.db.audit
    assert not notes(m)
    def audit(actor,action,target='',detail=''):
        if action not in {nr.ACTION,nr.HTTPS_OBSERVATION}:
            return old(actor,action,target,detail)
        if publication=='changed':
            return old(actor,action,target,'unconfirmed')
    monkeypatch.setattr(m.db,'audit',audit)
    assert console.request('POST','/notification-policy',f,token=tok)[0]==400
    assert not notes(m) and snapshot(m)==before
    monkeypatch.setattr(m.db,'audit',old)
    assert console.request('POST','/notification-policy',f,token=tok)[0]==200
    assert len(notes(m))==1 and snapshot(m)==before
