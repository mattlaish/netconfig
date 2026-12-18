"""Pure local policy projection; all recipients and dates are synthetic."""
import json
from types import SimpleNamespace

import pytest

from netconfig import duty_policy_draft as bridge, notification_policy as policy, mailer
from netconfig.duty_planning_local import LocalDutyPlanning
from netconfig.users import Users
from test_ntf05_local_duty import local, setup, change, state
from test_web_ux import console

A='a@example.test'; B='b@example.test'
D='2026-12-18'; E='2026-12-22'


def configure(m, monkeypatch, **overrides):
    m.settings['smtp_to']=A+','+B
    raw={'repeat_seconds':60,'max_repeats':1,'escalation_seconds':0,
         'timezone':'Asia/Taipei','shifts':[{'days':[1,2,3,4,5], 'start':'09:00','end':'17:00','recipients':[A]}],
         'fallback':[], 'escalation_recipients':[], 'roster_catalog':{'Primary':A,'Backup':B}}
    raw.update(overrides)
    monkeypatch.setenv(policy.ENV,policy.canonical(raw)); monkeypatch.setenv(policy.WEB_ENV,'1')
    return raw


@pytest.fixture
def case(local,monkeypatch):
    db,s=local; team,a,b=setup(s)
    m=SimpleNamespace(db=db,settings={}); raw=configure(m,monkeypatch)
    return m,s,team,a,b,raw


def run(case, start=D, end=D, mapping=None, ctx=None):
    m,s,t,a,b,raw=case
    ctx=ctx or bridge.form_context(m,'admin')
    return bridge.review(m,'admin',ctx['revision'],ctx['base'],start,end,{a:'Backup',b:'Primary'} if mapping is None else mapping)


def test_read_only_validated_policy_and_no_approval_token(case,monkeypatch):
    m,s,t,a,b,raw=case; before=m.db.conn.total_changes; settings=dict(m.settings); old=s.snapshot('admin')
    seen=[]; parse=policy.parse
    def observe(settings,body):
        seen.append(json.loads(body)); return parse(settings,body)
    monkeypatch.setattr(policy,'parse',observe)
    def forbidden(*a,**kw):
        pytest.fail('unexpected publishing/transport call')
    for obj,name in [(policy,'save'),(policy,'review'),(mailer,'send_mail'),(mailer,'resolve_auth')]:
        monkeypatch.setattr(obj,name,forbidden)
    result=run(case)
    assert not result['blocked'] and result['added']==1
    assert result['rows'][0]['proposed']=='Backup' and 'Otherwise: No matching recipient' in result['rows'][0]['current']
    assert seen[-1]==dict(raw,holidays={D:[B]})
    assert A not in repr(result) and B not in repr(result) and 'stamp' not in result
    assert m.db.conn.total_changes==before and settings==m.settings and old==s.snapshot('admin')
    assert not m.db.conn.execute('SELECT * FROM notification_policy_revisions').fetchall()


@pytest.mark.parametrize('start,end', [('2026-02-30',D),(E,D),('2026-12-01','2027-01-01'),('2026-12-18T00:00',D)])
def test_invalid_ranges(case,start,end):
    with pytest.raises(ValueError):
        run(case,start,end)


@pytest.mark.parametrize('mapping_kind',['unknown','email','duplicate','nonstring'])
def test_invalid_mappings(case,mapping_kind):
    m,s,t,a,b,_=case
    mapping={'unknown':{'f'*32:'Primary'},'email':{a:A},'duplicate':{a:'Primary',b:'Primary'},'nonstring':{a:1}}[mapping_kind]
    with pytest.raises(ValueError):
        run(case,mapping=mapping)


def test_missing_explicit_mapping(case):
    assert 'no explicit roster selection' in run(case,mapping={})['rows'][0]['status']


def test_no_match_visible_and_all_or_nothing(case):
    result=run(case,start=D,end='2026-12-19')
    assert result['blocked'] and result['added']==0
    assert 'no matching draft assignment' in result['rows'][1]['status']


def test_pending_and_approved_exchange(case):
    m,s,t,a,b,_=case
    change(s,'exchange-create',team=t,day_a=D,day_b=E); ident=next(iter(state(s)['exchanges']))
    assert 'pending administrative exchange' in run(case)['rows'][0]['status']
    for side in 'ab':
        change(s,'exchange-confirm',exchange=ident,side=side)
    change(s,'exchange-resolve',exchange=ident,decision='Approved')
    result=run(case); assert not result['blocked'] and result['rows'][0]['person']==state(s)['people'][b]['label'] and result['rows'][0]['proposed']=='Primary'


def test_holiday_label_is_not_hold(case):
    m,s,t,a,b,_=case; change(s,'holiday-set',day=D,label='Local holiday')
    result=run(case); assert not result['blocked'] and result['rows'][0]['holiday_label']=='Local holiday'


@pytest.mark.parametrize('existing,blocked', [([B],False),([A],True),([],True)])
def test_existing_override_never_replaced(case,monkeypatch,existing,blocked):
    m,s,t,a,b,_=case; configure(m,monkeypatch,holidays={D:existing})
    result=run(case); assert result['blocked']==blocked and result['added']==0
    assert 'Existing all-day override' in result['rows'][0]['current']


def test_rotation_baseline(case,monkeypatch):
    m,*_=case; configure(m,monkeypatch,rotation={'anchor':D,'days':1,'roster':[A,B]})
    assert run(case)['rows'][0]['current']=='Rotation: Primary'


def test_existing_validator_budget(case,monkeypatch):
    from datetime import date,timedelta
    m,*_=case; holidays={(date(2025,1,1)+timedelta(days=i)).isoformat():[A] for i in range(128)}
    configure(m,monkeypatch,holidays=holidays)
    r=run(case); assert r['blocked'] and 'existing policy validator' in r['validation'] and r['added']==0


@pytest.mark.parametrize('drift',['planning','seed','allowlist','delegate','stored_revision'])
def test_stale_authority(case,monkeypatch,drift):
    m,s,t,a,b,_=case; ctx=bridge.form_context(m,'admin')
    if drift=='planning':
        change(s,'holiday-set',day=D,label='Changed')
    elif drift=='seed':
        configure(m,monkeypatch,max_repeats=2)
    elif drift=='allowlist':
        m.settings['smtp_to']+=',c@example.test'
    elif drift=='delegate':
        monkeypatch.delenv(policy.WEB_ENV)
    else:
        # Existing save path used only as a synthetic intervening policy edit.
        raw=policy.canonical(dict(case[-1],max_repeats=2)); body,stamp,_=policy.review(m,raw); policy.save(m,body,stamp,'admin')
    with pytest.raises(ValueError):
        run(case,ctx=ctx)


@pytest.mark.parametrize('kind',['timezone','scope','multi_team','catalog','seed','backend'])
def test_unsupported_context(case,monkeypatch,kind):
    m,s,t,a,b,_=case
    if kind=='timezone':
        configure(m,monkeypatch,timezone='UTC')
    elif kind=='scope':
        configure(m,monkeypatch,scope_overrides=[{'scope':'group','target':'fixture','binding':'a'*64,'fallback':[B]}])
    elif kind=='multi_team':
        change(s,'team-add',label='Other')
    elif kind=='catalog':
        configure(m,monkeypatch,roster_catalog={})
    elif kind=='seed':
        monkeypatch.delenv(policy.ENV)
    else:m.settings['core_db_backend']='postgres'
    with pytest.raises(ValueError):
        bridge.form_context(m,'admin')


def test_disabled_account(case):
    m,s,t,a,b,_=case;ctx=bridge.form_context(m,'admin')
    Users(m.db.conn).set_disabled('admin',True)
    with pytest.raises(PermissionError):
        run(case,ctx=ctx)


def web_case(console,monkeypatch):
    m=console.m; token=console.session(); configure(m,monkeypatch)
    s=LocalDutyPlanning(m.db)
    def ch(action,**kw):
        return s.change('tester',s.snapshot('tester')['revision'],action,**kw)
    ch('timezone',timezone='Asia/Taipei');ch('team-add',label='Team <A>')
    team=next(iter(s.snapshot('tester')['state']['teams']));ch('person-add',team=team,label='Person <A>')
    pid=next(iter(s.snapshot('tester')['state']['people']));ch('assign',team=team,day=D,person=pid)
    ctx=bridge.form_context(m,'tester')
    return m,token,s,{'action':'policy-draft','csrf':'ux-csrf','month':'2026-12','revision':str(ctx['revision']), 'base':ctx['base'],'start':D,'end':D,'map_'+pid:'Backup'}


def test_web_form_and_result_no_side_effect(console,monkeypatch):
    m,token,s,form=web_case(console,monkeypatch); before=m.db.conn.total_changes
    status,h,body=console.request('GET','/duty-planning?month=2026-12',token=token)
    assert status==200 and 'Validate unsubmitted policy draft' in body and 'Person &lt;A&gt;' in body
    assert h['Cache-Control']=='no-store' and A not in body and B not in body
    import netconfig.web as web
    marker=('fixture','unchanged',1);web._SESSIONS[token]['notification_policy_review']=marker
    status,h,body=console.request('POST','/duty-planning',form,token=token)
    assert status==200 and 'Validated unsubmitted draft' in body and 'Proposed new date overrides: 1' in body
    assert 'Person &lt;A&gt;' in body and A not in body and B not in body and h['Cache-Control']=='no-store'
    assert 'action="/notification-policy"' not in body and web._SESSIONS[token]['notification_policy_review']==marker
    assert m.db.conn.total_changes==before


def test_web_reject_auth_csrf_extra_duplicate_and_stale(console,monkeypatch):
    m,token,s,form=web_case(console,monkeypatch)
    assert console.request('POST','/duty-planning',form)[0]==303
    m.users.create('viewer','fixture',role='viewer'); viewer=console.session('viewer','viewer')
    assert console.request('POST','/duty-planning',form,token=viewer)[0]==403
    for changes,code in [({'csrf':'bad'},403),({'policy':'{}'},400),({'base':['x','y']},400),({'revision':'0'},400)]:
        assert console.request('POST','/duty-planning',dict(form,**changes),token=token)[0]==code
    m.settings['workspace_alerts']='off'; assert console.request('POST','/duty-planning',form,token=token)[0]==403


def test_historical_page_has_no_draft_form(console,monkeypatch):
    m,token,s,form=web_case(console,monkeypatch)
    assert 'Validate unsubmitted policy draft' not in console.request('GET','/duty-planning?month=2026-12&revision=1',token=token)[2]


def test_preserve_non_date_policy_fields(case,monkeypatch):
    m,s,t,a,b,_=case
    raw=configure(m,monkeypatch,escalation_seconds=120,escalation_recipients=[A],
                  recipient_receipts=True,rotation={'anchor':D,'days':2,'roster':[A,B]},
                  https_routes={'default':['FIXTURE']},https_escalation_seconds=[120],
                  holidays={'2026-12-17':[A]})
    seen=[]; parse=policy.parse
    def observe(settings,body):
        seen.append(json.loads(body));return parse(settings,body)
    monkeypatch.setattr(policy,'parse',observe)
    r=run(case)
    assert not r['blocked'] and r['added']==1
    assert seen[-1]==dict(raw,holidays={'2026-12-17':[A],D:[B]})


def test_existing_explicit_hold_not_changed(case,monkeypatch):
    m,*_=case; configure(m,monkeypatch,holidays={D:[]})
    r=run(case); assert r['blocked'] and 'hold' in r['rows'][0]['current'] and r['added']==0


def test_not_sqlite_rejected_before_db_access():
    m=SimpleNamespace(db=SimpleNamespace(dialect='postgres'),settings={})
    with pytest.raises(ValueError,match='requires SQLite'):
        bridge.form_context(m,'admin')


def test_web_os_delegation_off(console,monkeypatch):
    m,token,s,form=web_case(console,monkeypatch)
    monkeypatch.delenv(policy.WEB_ENV)
    st,h,body=console.request('GET','/duty-planning?month=2026-12',token=token)
    assert st==200 and 'has not delegated' in body and 'Validate unsubmitted policy draft' not in body
    assert console.request('POST','/duty-planning',form,token=token)[0]==400
