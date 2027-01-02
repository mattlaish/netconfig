"""R1/R2 regression: diagnostics are not new collection or mutation authority."""
import json
import pytest
from netconfig import site_snmp_quality as quality, site04_vendor_identity as vi, snmp
from test_site_snmp_controller import setup, send, samples
from test_site04_resource_projection import configure, poll, saved
from test_site04_resource_continuity import if_values
from test_web_ux import console, _device


def report(s, cfg, **kw):
    return s.assignment(cfg['site'], cfg['token'], cfg['instance'], **kw)


@pytest.mark.parametrize('case,reason', [('locked','vault_unavailable'), ('missing','credential_reference_missing'), ('disabled','feature_disabled'), ('transport','transport_or_capability_unavailable')])
def test_dispatch_reason(setup, case, reason):
    m,s,cfg=setup
    kw={}
    if case=='locked':
        m._vault_unlocked=False
    elif case=='missing':
        m.inv.upsert(name='sw',snmp_ref='missing-reference-fixture')
    elif case=='disabled':
        m.settings['optional_site_snmp']=False
    else:
        kw['allow_snmp']=False
    response=report(s,cfg,**kw)
    assert not any(j['kind']=='snmp' for j in response['jobs'])
    d=response['snmp_assignment']
    assert d['assigned']==0 and d['state']=='not_assigned' and d['reasons'][reason]==1
    text=json.dumps(d)
    assert all(secret not in text for secret in ('fixture-community','missing-reference-fixture','branch-snmp','192.0.2.1'))


def test_invalid_scope_does_not_discard_other_jobs(setup):
    m,s,cfg=setup
    m.vault.set_secret('branch-snmp',community='fixture-community',snmp_route_context='invalid context',snmp_route_vrf='red')
    response=report(s,cfg,allow_routes=True)
    assert any(j['target']=='system' for j in response['jobs'])
    assert not any(j['target']=='routes' for j in response['jobs'])
    assert response['snmp_assignment']['reasons']['route_mapping_or_assignment_invalid']==1
    assert response['snmp_assignment']['state']=='partially_assigned'


@pytest.mark.parametrize('gap,expected',[('orphan','orphan_ifx'),('missing_counter','mixed_resource_coverage'),('hidden','resource_not_observed')])
def test_interface_history_exact_resource_reason(setup,monkeypatch,gap,expected):
    m,s,cfg,j,t=configure(setup,monkeypatch)
    good=poll(monkeypatch,j,{'1':if_values('1'),'2':if_values('2')})
    assert send(s,cfg,samples(j,good,t+1,2))=={'ack':2}
    before=saved(m)
    rows={'1':if_values('1',count=300),'2':if_values('2',count=300)}
    if gap=='orphan':
        rows['2']={snmp.IF['name']:b'orphan'}
    elif gap=='missing_counter':
        del rows['2'][snmp.IF['in_octets']]
    else:
        del rows['2']
    partial=poll(monkeypatch,j,rows)
    assert send(s,cfg,samples(j,partial,t+3,3))=={'ack':3}
    assert saved(m)['2']==before['2']
    history=m.channels.history(m.channels.for_device('sw','interface.status','2')['id'])['samples']
    omission=next(x for x in history if x['observed_at']==t+3)
    assert omission['unknown_reason']==expected and all(v is None for v in omission['values'].values())


def test_mixed_vendor_known_failures():
    j={'roots':[{'root':'1.3.6.1.4.1.1.1'},{'root':'1.3.6.1.4.1.1.2'}]}
    required=[x['root']+'.0' for x in j['roots']]
    d={'tables':{'vendor_root_01':'timeout','vendor_root_02':'reported_access_denied'}}
    assert vi.omitted_measurement_reason(j,d,required,[])=='mixed_collection_failure'
    assert vi.omitted_measurement_reason(j,d,required+["1.3.6.1.4.1.1.3.0"],[])=='resource_not_observed'


def test_no_membership_and_invalid_credential(setup, monkeypatch):
    from netconfig import site_roster
    m,s,cfg=setup
    with monkeypatch.context() as patch:
        patch.setattr(site_roster, 'job_membership', lambda *args: None)
        r=report(s,cfg)
        assert r['snmp_assignment']['reasons']=={'membership_unavailable':1}
        assert not r['jobs']
    m.vault.set_secret('branch-snmp',username='do-not-report')
    r=report(s,cfg)
    assert r['snmp_assignment']['reasons']=={'credential_material_missing':1}
    assert 'do-not-report' not in json.dumps(r)


def test_capability_rejection_does_not_change_keys(setup, monkeypatch):
    m,s,cfg=setup
    monkeypatch.setenv('NETCONFIG_SITE04_POSITIVE_ROUTE_RESOURCES','1')
    rejected=report(s,cfg,allow_routes=True)
    assert rejected['snmp_assignment']['reasons']['collector_capability_missing']==1
    allowed=report(s,cfg,allow_routes=True,allow_positive_routes=True)
    assert not allowed['snmp_assignment']['reasons'].get('collector_capability_missing')
    assert any(j['target']=='routes' for j in allowed['jobs'])
    common={j['key'] for j in rejected['jobs']}
    assert common <= {j['key'] for j in allowed['jobs']}
    assert allowed['snmp_assignment']['assigned']==sum(j['kind']=='snmp' for j in allowed['jobs'])


def test_route_budget_diagnostic_uses_existing_drop_decision(setup,monkeypatch):
    from netconfig import site_collectors
    m,s,cfg=setup
    # Synthetic job list tests the existing combined budget without creating 500 devices.
    n=len(report(s,cfg)['jobs'])
    monkeypatch.setattr(site_collectors,'jobs_for',lambda d,central=True:[{'kind':'port','key':str(i),'target':'tcp/1'} for i in range(500-n)])
    response=report(s,cfg,allow_routes=True)
    assert len(response['jobs'])==500
    assert not any(j['target']=='routes' for j in response['jobs'])
    assert response['snmp_assignment']['reasons']['route_job_budget_exceeded']==1
    assert response['route_history']['assigned']==0


def test_profile_rejection_retains_existing_jobs(setup,monkeypatch):
    m,s,cfg=setup
    monkeypatch.setattr(m.vendor_profiles,'match',lambda *args:None)
    monkeypatch.setattr(m.mibindex,'collection_roots',lambda *args,**kwargs:[{'root':'bad-oid','max_values':1}])
    response=report(s,cfg)
    assert response['snmp_assignment']['reasons']['vendor_profile_or_budget_invalid']==1
    assert any(j['target']=='system' for j in response['jobs'])
    assert not any(j['target']=='vendor' for j in response['jobs'])


def test_dispatch_diagnostics_not_returned_to_unauthenticated_site(setup):
    m,s,cfg=setup
    with pytest.raises(PermissionError):
        report(s,dict(cfg,token='wrong'))
    report(s,cfg)
    with pytest.raises(PermissionError):
        report(s,dict(cfg,instance='d'*32))


def test_interface_hints_are_not_borrowed_or_inferred_from_truncation():
    tables={'if_table':'invalid_or_incomplete','ifx_table':'invalid_or_incomplete'}
    base={'target':'interfaces','status':'observed','positive_only':True}
    row=dict(base,detail=quality.encode_resources('missing_identity',tables,[['if_table','2','invalid_snapshot']],False))
    assert quality.omitted_interface_reason(row,'2')=='invalid_snapshot'
    assert quality.omitted_interface_reason(row,'3')=='resource_not_observed'
    row['detail']=quality.encode_resources('missing_identity',tables,[['if_table','2','invalid_snapshot']],True)
    assert quality.omitted_interface_reason(row,'2')=='resource_not_observed'
    assert quality.omitted_interface_reason(dict(row,detail='invalid'),'2')=='resource_not_observed'




def test_authenticated_http_diagnostic_and_legacy_agent(console):
    from urllib.parse import urlencode
    from netconfig.site_collectors import Sites
    from netconfig.site_agent import _validate_assignment_jobs
    m=console.m
    m.settings.update(optional_site_collectors=True,optional_site_snmp=True)
    _device(m,'remote','192.0.2.1',device_type='system',monitor_ports='tcp/25')
    cfg=Sites(m).configure('branch','Branch',['remote'],'tester')
    url='/api/v1/site-collector/assignment?'+urlencode({'site':'branch','instance':'a'*32,'snmp_chunks':'1'})
    status,headers,body=console.request('GET',url,headers={'Authorization':'Bearer '+cfg['token']})
    assert status==200 and headers['Cache-Control']=='no-store'
    response=json.loads(body)
    assert response['snmp_assignment']['reasons']=={'transport_or_capability_unavailable':1}
    assert len(_validate_assignment_jobs(response['jobs']))==1
    status,_,body=console.request('GET',url,headers={'Authorization':'Bearer wrong'})
    assert status==403 and 'snmp_assignment' not in body


def test_history_page_displays_saved_typed_reason(console,monkeypatch):
    from netconfig.site_collectors import Sites
    from test_site04_resource_projection import poll
    from test_site_snmp_controller import assignment, result
    from test_site_snmp import FACTS
    import time
    from urllib.parse import urlencode
    m=console.m
    m.settings.update(optional_site_collectors=True,optional_site_snmp=True,snmp_poll_interval=60)
    m.vault.create('fixture-only-password',iters=1000)
    m.unlock_vault('fixture-only-password')
    m.vault.set_secret('branch-snmp',community='fixture-community')
    _device(m,'sw','192.0.2.1',snmp_version='v2c',snmp_ref='branch-snmp')
    s=Sites(m);cfg=s.configure('branch','Branch',['sw'],'tester');cfg['instance']='b'*32
    monkeypatch.setenv('NETCONFIG_SITE04_POSITIVE_INTERFACES','1')
    jobs=assignment(s,cfg);j=jobs['interfaces'];t=time.time()-30
    assert send(s,cfg,samples(jobs['system'],result('system',FACTS),t))=={'ack':1}
    assert send(s,cfg,samples(j,poll(monkeypatch,j,{'1':if_values('1'),'2':if_values('2')}),t+1,2))=={'ack':2}
    partial=poll(monkeypatch,j,{'1':if_values('1',count=300),'2':{snmp.IF['name']:b'orphan'}})
    assert send(s,cfg,samples(j,partial,t+3,3))=={'ack':3}
    item=m.channels.for_device('sw','interface.status','2')
    status,_,body=console.request('GET','/sensor-channels?'+urlencode({'id':item['id']}),token=console.session())
    assert status==200 and 'Unknown reason' in body and 'orphan_ifx' in body
    assert 'fixture-community' not in body


def test_mixed_route_hints_agree_in_archive_and_durable_view(setup,monkeypatch):
    import time
    from test_site04_durable_inventory import start,resources
    from test_site04_route_continuity import get_view
    from test_site04_route_history import V4,V6,proof
    from test_site04_route_projection import positive
    m,s,cfg,j=start(setup,monkeypatch)
    t=time.time()
    send(s,cfg,samples(j,positive(proof([V4,V6])),t))
    p=proof([V4]);p.update(count_before=2,count_after=2)
    r=positive(p)
    r[0]['detail']=quality.encode_resources('missing_identity',{'route_rows':'invalid_or_incomplete'},
        [['route_rows',V6,'invalid_snapshot'],['route_rows',V6,'missing_identity']],False)
    send(s,cfg,samples(j,r,time.time(),2))
    archived={r['index']:r for r in get_view(m)['resources']}
    durable=resources(m)
    assert archived[V6]['unknown_reason']==durable[V6]['latest_reason']=='mixed_resource_coverage'
    assert archived[V6]['observed_at']==durable[V6]['observed_at']==t
    assert 'resource_gap' not in archived[V6]
    assert archived[V4]['unknown_reason'] is None and durable[V4]['latest_reason'] is None
