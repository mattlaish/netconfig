"""Cross-revision Site SLA over actual local accepted Site samples."""
import time
from types import SimpleNamespace
import pytest
from netconfig import site_sla_contracts as c
from netconfig.history_rollup import summary_since
from test_parity04_site_sla_contracts import console, _start, _save, _observations, RULE


def test_cross_revision_weighted_seconds_and_targets(console):
    m,site,cfg,job,ident=_start(console)
    start=time.time()
    one,_=_save(m,ident,goal=99)
    _observations(site,cfg,job)
    two,_=_save(m,ident,goal=75,coverage=20)
    # Next series uses increasing sequence numbers, not replayed samples.
    _observations(site,cfg,job,6)
    end=time.time()
    r=c.history(m,'branch',start,end,now=end)
    assert [x['id'] for x in r['segments']]==[one,two]
    a,b=r['segments']; assert a['end']==b['start']
    assert r['gaps']==[{'start':start,'end':a['start'],'seconds':a['start']-start}]
    assert r['contracted_seconds']+r['uncontracted_seconds']==pytest.approx(end-start)
    for key in ('site','business'):
        for state in r[key]['seconds']:
            assert r[key]['seconds'][state]==pytest.approx(sum(x[key]['seconds'][state] for x in r['segments']))
        assert 'target' not in r[key]
    assert r['site']['seconds']['UP']>0 and r['site']['seconds']['DOWN']>0
    assert a['site']['target']['availability_target']==99
    assert b['site']['target']['availability_target']==75
    assert a['service']['required_sensors']==[ident]
    assert all(d['revision'] in (one,two) for d in r['site']['downtime'])
    assert r['site']['downtime_count']==sum(x['site']['downtime_count'] for x in r['segments'])
    assert sum(r['site']['seconds'].values())==pytest.approx(r['contracted_seconds'])


def test_expired_contract_gap_and_changed_calendar(console,monkeypatch):
    m,site,cfg,job,ident=_start(console)
    args=(m,'branch',1,RULE,[ident],99,90)
    obj,digest=c.preview(*args); one=c.save(*args,digest,'tester')
    next_time=obj['expires_at']+120
    monkeypatch.setattr(c,'time',SimpleNamespace(time=lambda:next_time))
    two,_=_save(m,ident,rule={**RULE,'shifts':['00:00-00:01']},goal=80)
    end=next_time+120
    r=c.history(m,'branch',obj['expires_at']-60,end,now=end)
    assert [s['id'] for s in r['segments']]==[one,two]
    assert r['gaps']==[{'start':obj['expires_at'],'end':next_time,'seconds':120}]
    assert r['contracted_seconds']==180
    assert sum(r['site']['seconds'].values())==pytest.approx(180)
    assert sum(r['business']['seconds'].values())==0
    assert r['site']['seconds']['UNKNOWN']==180
    assert r['site']['availability'] is None


def test_no_contract_is_not_a_successful_empty_denominator(console):
    m,*_=_start(console)
    end=time.time();r=c.history(m,'branch',end-10,end,now=end)
    assert r['segments']==[] and r['uncontracted_seconds']==10
    assert r['contract_time_coverage']==0 and r['site']['availability'] is None
    assert r['site']['coverage'] is None
    with pytest.raises(ValueError,match='existing Site'):
        c.history(m,'not-found',end-10,end,now=end)
    with pytest.raises(ValueError,match='thirty'):
        c.history(m,'branch',summary_since(end)-1,end,now=end)


def test_missing_predecessor_refuses_history(console):
    m,site,cfg,job,ident=_start(console)
    one,_=_save(m,ident);_save(m,ident)
    m.db.conn.execute('DELETE FROM site_sla_contracts WHERE id=?',(one,));m.db.conn.commit()
    end=time.time()
    with pytest.raises(ValueError,match='revision chain'):
        c.history(m,'branch',end-10,end,now=end)


def test_shared_budget_and_corrupt_revision_refuse(console,monkeypatch):
    m,site,cfg,job,ident=_start(console)
    one,_=_save(m,ident);_observations(site,cfg,job)
    _save(m,ident);_observations(site,cfg,job,6)
    end=time.time()
    with monkeypatch.context() as patch:
        patch.setattr(c.sla,'MAX_ROWS',5)
        with pytest.raises(ValueError,match='budget'):
            c.history(m,'branch',end-10,end,now=end)
    m.db.conn.execute('UPDATE site_sla_contracts SET actor=? WHERE id=?',('tampered',one));m.db.conn.commit()
    with pytest.raises(ValueError,match='Invalid stored contract'):
        c.history(m,'branch',end-10,end,now=end)


def test_web_cross_revision_report_is_read_only_and_admin_only(console):
    m,site,cfg,job,ident=_start(console)
    one,_=_save(m,ident);_observations(site,cfg,job)
    two,_=_save(m,ident,goal=80)
    token=console.session();path='/site-sla-contracts?site=branch&history_days=1'
    assert console.request('GET',path,token=console.session('viewer'))[0]==403
    status,_,body=console.request('GET',path,token=token)
    assert status==200 and 'Cross-revision historical SLA' in body and 'Uncontracted intervals' in body
    assert one in body and two in body and 'No combined target' in body
    assert len(c.revisions(m,'branch'))==2
    assert console.request('GET',path+'&history_days=2',token=token)[0]==400
    assert console.request('GET',path+'&id='+one,token=token)[0]==400
    assert console.request('GET','/site-sla-contracts?site=branch&history_days=31',token=token)[0]==400


def test_named_services_frozen_with_distinct_targets_and_revisions(console):
    m,site,cfg,job,ident=_start(console)
    args=(m,'branch',30,RULE,[],99,90)
    services=[dict(name='Mail',required=[ident],target=99,coverage=90),
              dict(name='Mail backup objective',required=[ident],target=75,coverage=25)]
    obj,digest=c.preview(*args,services=services)
    first=c.save(*args,digest,'tester',services=services)
    _observations(site,cfg,job)
    changed=[{**services[0],'target':85}]
    _,digest=c.preview(*args,services=changed)
    second=c.save(*args,digest,'tester',services=changed)
    _observations(site,cfg,job,6)
    end=time.time()
    before=c.report(m,'branch',first,now=end)
    after=c.report(m,'branch',second,now=end)
    assert before['definition']==obj
    assert before['service'] is None and len(before['named_services'])==2
    assert before['named_services'][0]['target']['availability_target']==99
    assert before['named_services'][1]['target']['availability_target']==75
    assert before['named_services'][0]['seconds']==before['site']['seconds']
    assert after['named_services'][0]['target']['availability_target']==85
    assert len(after['named_services'])==1
    r=c.history(m,'branch',before['start'],end,now=end)
    assert [len(s['named_services']) for s in r['segments']]==[2,1]
    assert 'named_services' not in r  # no merged identity based on a name


def test_named_service_invalid_definitions_and_stale_review(console):
    m,site,cfg,job,ident=_start(console)
    args=(m,'branch',30,RULE,[],99,90)
    valid=dict(name='Mail',required=[ident],target=99,coverage=90)
    for bad in [[valid,{**valid,'name':'MAIL'}], [{**valid,'required':['not-member']}],
                [{**valid,'required':[ident,ident]}], [{**valid,'target':float('nan')}],
                [{**valid,'name':'Bad\nName'}], [valid]*9, [{**valid,'required':[]}]]:
        with pytest.raises(ValueError):
            c.preview(*args,services=bad)
    _,digest=c.preview(*args,services=[valid])
    with pytest.raises(ValueError,match='changed'):
        c.save(*args,digest,'tester',services=[{**valid,'target':90}])
    assert c.revisions(m,'branch')==[]


def test_named_services_web_review_confirm_and_history(console):
    import re
    from html import unescape
    m,site,cfg,job,ident=_start(console)
    token=console.session()
    form=dict(site='branch',action='preview',days='30',shifts='09:00-17:00',weekdays='1,2,3,4,5',holidays='',makeup='',zone='Asia/Taipei',required='',target='99',coverage='90',csrf='ux-csrf',named_services=f'Mail <primary> | {ident} | 99 | 90\nSupport | {ident} | 90 | 75')
    status,_,body=console.request('POST','/site-sla-contracts',form,token=token)
    assert status==200 and 'Mail &lt;primary&gt;' in body and 'Named service definitions' in body
    form['review']=re.search(r'name=review value="([a-f0-9]{64})"',body).group(1)
    assert unescape(re.search(r'name="named_services" value="([^"]*)"',body).group(1))==form['named_services']
    form['action']='save'
    status,headers,_=console.request('POST','/site-sla-contracts',form,token=token)
    assert status in (302,303)
    status,_,body=console.request('GET',headers['Location'],token=token)
    assert status==200 and 'Mail &lt;primary&gt; service SLA' in body and 'Support business SLA' in body
    status,_,body=console.request('GET','/site-sla-contracts?site=branch&history_days=1',token=token)
    assert status==200 and 'Mail &lt;primary&gt;' in body


def test_cross_revision_archive_equivalence(console):
    from test_parity04_site_archive import _retire
    m,site,cfg,job,ident=_start(console)
    start=time.time();_save(m,ident);_observations(site,cfg,job)
    _save(m,ident,goal=85);_observations(site,cfg,job,6)
    end=time.time()
    before=c.history(m,'branch',start,end,now=end)
    _retire(m,end+8*86400)
    after=c.history(m,'branch',start,end,now=end+8*86400)
    assert after==before


def test_cross_revision_changed_roster_uses_each_frozen_denominator(console):
    from test_web_ux import _device
    m,site,cfg,job,ident=_start(console)
    start=time.time();one,_=_save(m,ident);_observations(site,cfg,job)
    _device(m,'second','127.0.0.2',device_type='system',monitor_ports='tcp/25')
    replacement=site.configure('branch','Branch',['remote','second'],'tester')
    site.assignment(replacement['site'],replacement['token'],cfg['instance'])
    two,obj=_save(m,ident,goal=85)
    assert len(obj['sensors'])==2
    time.sleep(.03);end=time.time()
    r=c.history(m,'branch',start,end,now=end)
    a,b=r['segments']
    assert (a['id'],b['id'])==(one,two)
    assert (a['sensor_count'],b['sensor_count'])==(1,2)
    assert sum(r['site']['seconds'].values())==pytest.approx(a['end']-a['start']+2*(b['end']-b['start']))
    assert sum(b['site']['seconds'].values())==pytest.approx(2*(b['end']-b['start']))
    assert b['site']['seconds']['UNKNOWN']>0
