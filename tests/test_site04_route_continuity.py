"""Positive route resource continuity: exact receipt authority, never a deletion."""
import time
import pytest
from netconfig import historical_topology as history, site_snmp, site_snmp_quality as quality
from test_site_snmp import job
from test_site_snmp_controller import setup, send, samples
from test_site04_route_history import proof, V4, V6
from test_site04_route_projection import configure, positive, neighbor, neighbor_result
from test_site04_multivrf_path import scopes


def get_view(m, category='route_views', as_of=None):
    return history.graph(m,'branch',time.time() if as_of is None else as_of)['nodes'][0][category][0]


def test_uptime_discontinuity_fences_old_positive_resources(setup,monkeypatch):
    m,s,cfg,j=configure(setup,monkeypatch)
    old=proof([V4]);old.update(uptime_before=10000,uptime_after=10001)
    t=time.time();send(s,cfg,samples(j,positive(old),t))
    send(s,cfg,samples(j,site_snmp.unknown('routes',job=j,reason='timeout'),time.time(),2))
    t3=time.time();send(s,cfg,samples(j,positive(proof([V6])),t3,3))
    view=get_view(m)
    assert [r['index'] for r in view['resources']]==[V6]
    assert view['replay_boundary']==dict(reason='uptime_discontinuity',observed_at=t,seq=1)
    assert view['resources'][0]['observed_seq']==3
    assert get_view(m,as_of=t)['resources'][0]['index']==V4
    assert history.graph(m,'branch',time.time())['routes']==[]


def test_monotonic_uptime_preserves_resource_and_seq(setup,monkeypatch):
    m,s,cfg,j=configure(setup,monkeypatch)
    t=time.time();send(s,cfg,samples(j,positive(proof([V4])),t))
    newer=proof([V6]);newer.update(uptime_before=102,uptime_after=103)
    t2=time.time();send(s,cfg,samples(j,positive(newer),t2,2))
    view=get_view(m);rows={r['index']:r for r in view['resources']}
    assert view['replay_boundary'] is None
    assert rows[V4]['observed_at']==t and rows[V4]['observed_seq']==1
    assert rows[V4]['unknown_reason']=='resource_not_observed'
    assert rows[V6]['observed_at']==t2 and rows[V6]['observed_seq']==2
    assert view['freshness_receipt']==dict(seq=2,observed_at=t2,status='observed')


def test_exact_route_gap_not_assigned_to_sibling(setup,monkeypatch):
    m,s,cfg,j=configure(setup,monkeypatch)
    other=V4[:-1]+'2';t=time.time();send(s,cfg,samples(j,positive(proof([V4,V6,other])),t))
    p=proof([V4]);p.update(count_before=3,count_after=3)
    r=positive(p);r[0]['detail']=quality.encode_resources('missing_identity',{'route_rows':'invalid_or_incomplete'},[['route_rows',V6,'missing_identity']],False)
    t2=time.time();send(s,cfg,samples(j,r,t2,2))
    rows={r['index']:r for r in get_view(m)['resources']}
    assert rows[V6]['unknown_reason']=='missing_identity'
    assert rows[V6]['resource_gap']==dict(table='route_rows',index=V6,reason='missing_identity',seq=2,observed_at=t2)
    assert rows[V6]['observed_at']==t and rows[V6]['observed_seq']==1
    assert rows[other]['unknown_reason']=='resource_not_observed' and 'resource_gap' not in rows[other]
    assert rows[V4]['unknown_reason'] is None and 'resource_gap' not in rows[V4]


def test_unknown_receipt_fences_each_resource_without_refresh(setup,monkeypatch):
    m,s,cfg,j=configure(setup,monkeypatch);t=time.time()
    send(s,cfg,samples(j,positive(proof([V4,V6])),t))
    t2=time.time();send(s,cfg,samples(j,site_snmp.unknown('routes',job=j,reason='timeout'),t2,2))
    view=get_view(m)
    assert view['freshness_receipt']==dict(seq=2,observed_at=t2,status='unknown')
    assert all(r['unknown_reason']=='timeout' and r['observed_at']==t and r['observed_seq']==1 for r in view['resources'])
    assert view['current_count']==0 and view['retained_count']==2


def test_malformed_route_gap_index_rejected():
    r=positive(proof([V4]));r[0]['evidence'].update(count_before=2,count_after=2)
    r[0]['detail']=quality.encode_resources('missing_identity',{'route_rows':'invalid_or_incomplete'},[['route_rows','1.2.3','missing_identity']],False)
    with pytest.raises(ValueError):
        site_snmp.validate_result(job('routes',positive_route_resources=True),r)


def scoped_jobs(setup,monkeypatch):
    m,s,cfg=setup
    m.vault.set_secret('branch-snmp',snmp_user='u',snmp_auth_proto='sha256',snmp_auth_pass='fixture-auth',snmp_route_contexts=scopes())
    m.inv.upsert(name='sw',snmp_version='v3')
    monkeypatch.setenv('NETCONFIG_SITE04_POSITIVE_ROUTE_RESOURCES','1')
    jobs=s.assignment(cfg['site'],cfg['token'],cfg['instance'],allow_routes=True,allow_route_neighbors=True,allow_positive_routes=True)['jobs']
    ns={j['route_scope']['context_name']:j for j in jobs if j['target']=='route_neighbors'}
    return m,s,cfg,ns


def test_neighbor_mapping_change_is_exact_and_non_deleting(setup,monkeypatch):
    m,s,cfg,ns=scoped_jobs(setup,monkeypatch);j=ns['ctx-red']
    a=neighbor('192.0.2.1','02:00:00:00:00:01');b=dict(a,mac='02:00:00:00:00:02')
    other=dict(a,ifindex='2');t=time.time()
    send(s,cfg,samples(j,neighbor_result(j,[a,other]),t))
    t2=time.time();send(s,cfg,samples(j,neighbor_result(j,[b]),t2,2))
    view=get_view(m,'route_neighbor_views')
    old=next(r for r in view['resources'] if r['mac']==a['mac'] and r['ifindex']=='1')
    sibling=next(r for r in view['resources'] if r['ifindex']=='2')
    assert old['unknown_reason']=='mapping_changed' and old['resource_state']=='retained_unknown'
    assert old['mapping_observation']==dict(mac=b['mac'],seq=2,observed_at=t2)
    assert old['observed_at']==t and sibling['unknown_reason']=='resource_not_observed'
    assert 'mapping_observation' not in sibling
    assert view['current_count']==1 and view['retained_count']==2
    assert history.graph(m,'branch',time.time())['edges']==[]


def test_scoped_neighbor_gap_matches_exact_raw_index(setup,monkeypatch):
    m,s,cfg,ns=scoped_jobs(setup,monkeypatch);j=ns['ctx-red']
    a=neighbor('192.0.2.1','02:00:00:00:00:01');b=neighbor('192.0.2.2','02:00:00:00:00:02')
    sibling=dict(b,ifindex='2');t=time.time();send(s,cfg,samples(j,neighbor_result(j,[a,b,sibling]),t))
    r=neighbor_result(j,[a]);idx='1.1.4.192.0.2.2'
    r[0]['detail']=quality.encode_resources('missing_identity',{'ip_net_to_physical':'invalid_or_incomplete','ip_net_to_media':'not_collected'},[['ip_net_to_physical',idx,'missing_identity']],False)
    t2=time.time();send(s,cfg,samples(j,r,t2,2))
    rows={(r['ip'],r['ifindex']):r for r in get_view(m,'route_neighbor_views')['resources']}
    assert rows[(b['ip'],'1')]['resource_gap']==dict(table='ip_net_to_physical',index=idx,reason='missing_identity',seq=2,observed_at=t2)
    assert rows[(b['ip'],'2')]['unknown_reason']=='resource_not_observed'


def test_gap_count_cannot_exceed_bracketed_route_count():
    r=positive(proof([V4]));r[0]['detail']=quality.encode_resources('missing_identity',{'route_rows':'invalid_or_incomplete'},[['route_rows',V6,'missing_identity']],False)
    with pytest.raises(ValueError,match='count'):
        site_snmp.validate_result(job('routes',positive_route_resources=True),r)


def test_late_archive_uses_observation_time_not_receipt_sequence(setup,monkeypatch):
    m,s,cfg,j=configure(setup,monkeypatch);t=time.time()
    # Latest device view arrives first. Later delivery of the older uptime
    # cannot bridge the discontinuity or refresh the previous route.
    t2=t+0.001
    time.sleep(max(0,t2-time.time()))
    send(s,cfg,samples(j,positive(proof([V6])),t2))
    earlier=proof([V4]);earlier.update(uptime_before=4000,uptime_after=4001)
    send(s,cfg,samples(j,positive(earlier),t,2))
    view=get_view(m)
    assert [r['index'] for r in view['resources']]==[V6]
    assert view['freshness_receipt']['seq']==1 and view['replay_boundary']['seq']==2


def test_stale_gap_retains_provenance_not_current(setup,monkeypatch):
    m,s,cfg,j=configure(setup,monkeypatch);t=time.time()
    send(s,cfg,samples(j,positive(proof([V4,V6])),t))
    p=proof([V4]);p.update(count_before=2,count_after=2)
    r=positive(p);r[0]['detail']=quality.encode_resources('missing_identity',{'route_rows':'invalid_or_incomplete'},[['route_rows',V6,'missing_identity']],False)
    t2=time.time();send(s,cfg,samples(j,r,t2,2))
    monkeypatch.setattr(history.time,'time',lambda:t2+120)
    view=history.graph(m,'branch',t2+100,60)['nodes'][0]['route_views'][0]
    old=next(r for r in view['resources'] if r['index']==V6)
    assert old['unknown_reason']=='stale' and old['resource_gap']['seq']==2 and old['observed_at']==t
    assert view['current_count']==0


from test_site_collectors import console


def test_web_receipt_links_and_gap_provenance(console,monkeypatch):
    from netconfig.site_collectors import Sites
    from test_web_ux import _device
    from urllib.parse import urlencode
    import html
    m=console.m;m.settings.update(optional_site_collectors=True,optional_site_snmp=True,snmp_poll_interval=60)
    m.vault.create('fixture-only-password',iters=1000);m.unlock_vault('fixture-only-password')
    m.vault.set_secret('branch-snmp',community='fixture-community')
    _device(m,'sw','192.0.2.1',snmp_version='v2c',snmp_ref='branch-snmp')
    s=Sites(m);cfg=s.configure('branch','Branch',['sw'],'tester');cfg['instance']='b'*32
    m,s,cfg,j=configure((m,s,cfg),monkeypatch)
    send(s,cfg,samples(j,positive(proof([V4,V6])),time.time()))
    p=proof([V4]);p.update(count_before=2,count_after=2)
    r=positive(p);r[0]['detail']=quality.encode_resources('missing_identity',{'route_rows':'invalid_or_incomplete'},[['route_rows',V6,'missing_identity']],False)
    send(s,cfg,samples(j,r,time.time(),2))
    path='/site-snmp-history?'+urlencode(dict(site='branch',view='graph'))
    status,headers,body=console.request('GET',path,token=console.session())
    assert status==200 and headers['Cache-Control']=='no-store'
    assert 'Reported gap: route_rows' in body and 'Last positive observation' in body
    for seq in (1,2):
        detail='/site-snmp-history?'+urlencode(dict(site='branch',generation=cfg['generation'],seq=seq))
        assert html.escape(detail) in body
        assert console.request('GET',detail,token=console.session())[0]==200
        assert console.request('GET',detail,token=console.session('viewer'))[0]==403
