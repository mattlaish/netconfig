"""SITE-04 positive routing evidence: actual worker, admission and archive replay."""
import copy
import time
import pytest
from netconfig import site_snmp, site_route_evidence as route, site_snmp_quality as q, snmp, historical_topology as history
from netconfig import site04_route_projection as projection
from test_site_snmp import job
from test_site_snmp_controller import setup, assignment, send, samples, result, count
from test_site04_route_history import proof, V4, V6
from test_site04_multivrf_path import scopes, mapped
from test_site_collectors import console


def route_wire(monkeypatch, indexes, *, missing=None, count_after=None, bad_index=None, uptime_after=101, duplicate=False):
    n=len(indexes); values=iter([(n,100),(n if count_after is None else count_after,uptime_after)])
    monkeypatch.setattr(snmp,'get_oids',lambda host,oids,**kw:list(zip(oids,next(values), strict=False)))
    def walk(host,root,**kw):
        col=int(root.split('.')[-1]); nums={7:1,8:4,9:2,17:1}
        rows=[(root+'.'+(bad_index or i),str(nums[col])) for i in indexes if (i,col)!=missing]
        return rows+rows[:1] if duplicate else rows
    monkeypatch.setattr(snmp,'walk_subtree',walk)


def positive(p):
    p=copy.deepcopy(p); p['projection']='positive_resources_v1'
    r=result('routes',p); r[0]['positive_only']=True
    r[0]['detail']=''
    return r


def test_worker_partial_and_legacy_refusal(monkeypatch):
    j=job('routes',positive_route_resources=True)
    route_wire(monkeypatch,[V4,V6],missing=(V6,9))
    r=site_snmp.collect(j)
    assert r[0]['status']=='observed',r
    assert r[0]['positive_only'] is True and r[0]['evidence']['projection']=='positive_resources_v1'
    assert [x['index'] for x in r[0]['evidence']['rows']]==[V4]
    assert q.decode(r[0]['detail'])['reason']=='missing_identity'
    assert site_snmp.validate_result(j,r)==r
    with pytest.raises(ValueError):
        site_snmp.validate_result(job('routes'),r)
    with pytest.raises(ValueError):
        route.validate(r[0]['evidence'])
    route_wire(monkeypatch,[V4,V6],missing=(V6,9))
    assert site_snmp.collect(job('routes'))[0]['status']=='unknown'


@pytest.mark.parametrize('opts,indexes',[({},[]),({'count_after':0},[V4]),({'uptime_after':99},[V4]),({'bad_index':'01.2'},[V4]),({'duplicate':True},[V4]),({'missing':(V4,9)},[V4])])
def test_worker_unknown(monkeypatch,opts,indexes):
    route_wire(monkeypatch,indexes,**opts)
    r=site_snmp.collect(job('routes',positive_route_resources=True))
    assert r[0]['status']=='unknown' and 'positive_only' not in r[0]


@pytest.mark.parametrize('mutation',[lambda r:r[0].pop('positive_only'),lambda r:r[0]['evidence'].pop('projection'),lambda r:r[0]['evidence']['rows'].append(r[0]['evidence']['rows'][0]),lambda r:r[0]['evidence'].update(count_before=2,count_after=2),lambda r:r[0].update(detail=q.encode_resources('missing_identity',{'route_rows':'invalid_or_incomplete'},[['route_rows',V4,'missing_identity']],False)),lambda r:r[0]['evidence']['rows'][0].update(next_hop='192.0.2.8')])
def test_conflicting_wire_rejected(mutation):
    r=positive(proof([V4]));mutation(r)
    with pytest.raises(ValueError):
        site_snmp.validate_result(job('routes',positive_route_resources=True),r)


def configure(setup,monkeypatch):
    m,s,cfg=setup
    old=assignment(s,cfg,allow_routes=True)['routes']
    monkeypatch.setenv('NETCONFIG_SITE04_POSITIVE_ROUTE_RESOURCES','1')
    assert 'routes' not in assignment(s,cfg,allow_routes=True)
    j=assignment(s,cfg,allow_routes=True,allow_positive_routes=True)['routes']
    assert j['key']!=old['key'] and j['positive_route_resources'] is True
    return m,s,cfg,j


def test_replay_retains_omitted_ecmp_and_ipv6(setup,monkeypatch):
    m,s,cfg,j=configure(setup,monkeypatch)
    t=time.time(); other=V4[:-1]+'2'
    assert send(s,cfg,samples(j,positive(proof([V4,other,V6])),t))=={'ack':1}
    t2=time.time();assert send(s,cfg,samples(j,positive(proof([V4])),t2,2))=={'ack':2}
    g=history.graph(m,'branch',time.time());v=g['nodes'][0]['route_views'][0]
    assert v['state']=='positive_only' and v['current_count']==1 and v['retained_count']==2
    rows={r['index']:r for r in v['resources']}
    assert rows[V4]['observed_at']==t2 and rows[other]['observed_at']==t and rows[V6]['resource_state']=='retained_unknown'
    assert g['routes']==[] and route.historical_path(g,'sw','192.0.2.100')['state']=='positive_only'
    assert route.historical_path(g,'sw','198.51.100.1')['state']=='positive_only'
    assert count(m,'site_snmp_projection')==0
    assert send(s,cfg,samples(j,site_snmp.unknown('routes',job=j,reason='timeout'),time.time(),3))=={'ack':3}
    v=history.graph(m,'branch',time.time())['nodes'][0]['route_views'][0]
    assert v['current_count']==0 and v['retained_count']==3 and v['unknown_reason']=='timeout'
    assert all(r['resource_state']=='retained_unknown' for r in v['resources'])
    old=history.graph(m,'branch',t2)['nodes'][0]['route_views'][0]
    assert old['current_count']==1


def test_changed_assignment_and_equal_time(setup,monkeypatch):
    m,s,cfg,j=configure(setup,monkeypatch); t=time.time()
    send(s,cfg,samples(j,positive(proof([V4])),t))
    send(s,cfg,samples(j,positive(proof([V6])),t,2))
    g=history.graph(m,'branch',time.time());assert g['nodes'][0]['route_views'][0]['state']=='conflicting'
    assert not g['routes']
    m.vault.set_secret('branch-snmp',community='rotated')
    new=assignment(s,cfg,allow_routes=True,allow_positive_routes=True)['routes']
    assert new['key']!=j['key']
    send(s,cfg,samples(new,positive(proof([V6])),time.time(),3))
    v=history.graph(m,'branch',time.time())['nodes'][0]['route_views'][0]
    assert [r['index'] for r in v['resources']]==[V6]


def neighbor(ip,mac):
    return dict(ip=ip,address_family='ipv4',mac=mac,ifindex='1',ifdescr='',neighbor_type='dynamic',state='reachable',source='ipNetToPhysicalTable')


def neighbor_result(j,rows):
    r=result('route_neighbors',dict(scope=route.job_scope(j),rows=rows));r[0]['positive_only']=True
    r[0]['detail']=q.encode_tables('partial_coverage',{'ip_net_to_physical':'walk_values_returned','ip_net_to_media':'not_collected'})
    return r


def test_scoped_neighbors_and_isolation(setup,monkeypatch):
    m,s,cfg=setup
    m.vault.set_secret('branch-snmp',snmp_user='u',snmp_auth_proto='sha256',snmp_auth_pass='fixture-auth',snmp_route_contexts=scopes())
    m.inv.upsert(name='sw',snmp_version='v3')
    monkeypatch.setenv('NETCONFIG_SITE04_POSITIVE_ROUTE_RESOURCES','1')
    jobs=s.assignment(cfg['site'],cfg['token'],cfg['instance'],allow_routes=True,allow_route_neighbors=True,allow_positive_routes=True)['jobs']
    ns={j['route_scope']['context_name']:j for j in jobs if j['target']=='route_neighbors'}
    a,b=ns['ctx-red'],ns['ctx-blue']; n1=neighbor('192.0.2.1','02:00:00:00:00:01'); n2=neighbor('192.0.2.2','02:00:00:00:00:02')
    r=neighbor_result(a,[n1,n2]);assert site_snmp.validate_result(a,r)==r
    with pytest.raises(ValueError):
        site_snmp.validate_result(b,r)
    with pytest.raises(ValueError):
        site_snmp.validate_result(a,neighbor_result(a,[n1,n1]))
    t=time.time();send(s,cfg,samples(a,r,t))
    send(s,cfg,samples(b,neighbor_result(b,[n2]),time.time(),2))
    send(s,cfg,samples(a,neighbor_result(a,[n1]),time.time(),3))
    g=history.graph(m,'branch',time.time()); vs={v['scope']['context_name']:v for v in g['nodes'][0]['route_neighbor_views']}
    assert vs['ctx-red']['retained_count']==1 and vs['ctx-blue']['retained_count']==0
    assert vs['ctx-red']['resources'][1]['observed_at']==t and vs['ctx-red']['resources'][1]['resource_state']=='retained_unknown'


def test_projection_budget_and_stale(setup,monkeypatch):
    m,s,cfg,j=configure(setup,monkeypatch);t=time.time()
    send(s,cfg,samples(j,positive(proof([V4,V6])),t))
    monkeypatch.setattr(projection,'MAX_RESOURCES',1)
    v=history.graph(m,'branch',time.time())['nodes'][0]['route_views'][0]
    assert v['state']=='budget_exceeded' and v['resources']==[] and v['current_count'] is None


def test_full_worker_and_partial_metrics(monkeypatch):
    from test_site04_metric_policy import fake_walk
    j=job('routes',positive_route_resources=True,route_metrics=True)
    fake_walk(monkeypatch,[V4,V6],metric_partial=True)
    r=site_snmp.collect(j)
    assert r[0]['status']=='observed' and r[0]['positive_only'] is True
    assert all(row['metrics'][0] is None for row in r[0]['evidence']['rows'])
    assert q.decode(r[0]['detail'])['tables']['route_metrics']=='invalid_or_incomplete'
    assert site_snmp.validate_result(j,r)==r
    route_wire(monkeypatch,[V4,V6])
    full=site_snmp.collect(job('routes',positive_route_resources=True))
    assert full[0]['status']=='observed' and len(full[0]['evidence']['rows'])==2
    assert full[0]['detail']==''


def test_positive_fib_evidence_remains_separate(setup,monkeypatch):
    from test_site04_vendor_fib import configure as fib_configure, fixture_walk
    m,s,cfg=setup;fib_configure(m)
    monkeypatch.setenv('NETCONFIG_SITE04_POSITIVE_ROUTE_RESOURCES','1')
    monkeypatch.setenv('NETCONFIG_SITE04_VENDOR_FIB','1')
    j=assignment(s,cfg,allow_routes=True,allow_positive_routes=True,allow_route_fib=True)['routes']
    fixture_walk(monkeypatch)
    r=site_snmp.collect(j);assert r[0]['status']=='observed'
    send(s,cfg,samples(j,r,time.time()))
    g=history.graph(m,'branch',time.time())
    assert g['vendor_fib_coverage']=='positive_observations_only' and len(g['vendor_fib_rows'])==1
    assert g['routes']==[] and g['nodes'][0]['route_views'][0]['state']=='positive_only'
    fixture_walk(monkeypatch,issue='empty')
    r=site_snmp.collect(j);assert r[0]['status']=='observed'
    send(s,cfg,samples(j,r,time.time(),2))
    assert history.graph(m,'branch',time.time())['vendor_fib_rows']==[]


def test_scoped_worker_isolates_invalid_sibling(monkeypatch):
    import ipaddress
    j=job('route_neighbors',positive_route_resources=True,version='v3',credential=dict(username='u',auth_proto='sha256',auth_pass='fixture-auth',priv_proto=None,priv_pass=None),route_scope=scopes()[0])
    def table(host,cols,**kw):
        assert kw['v3'].context_name==b'ctx-red' and snmp._STRICT_WALKS.get()
        def fields(ip,invalid):
            packed=ipaddress.ip_address(ip).packed
            vals={2:1,3:ipaddress.ip_address('192.0.2.99').packed if invalid else packed,4:b'\x02\x00\x00\x00\x00\x01',6:3,7:1}
            return {'1.1.4.'+'.'.join(map(str,packed)):{col:vals[int(col.split('.')[-1])] for col in cols}}
        return dict(fields('192.0.2.1',False),**fields('192.0.2.2',True))
    monkeypatch.setattr(snmp,'_walk_table_impl',table)
    r=site_snmp.collect(j)
    assert r[0]['status']=='observed',r
    assert [row['ip'] for row in r[0]['evidence']['rows']]==['192.0.2.1']
    assert q.decode(r[0]['detail'])['reason']=='missing_identity'
    assert site_snmp.validate_result(j,r)==r
    monkeypatch.setattr(snmp,'_walk_table_impl',lambda *a,**kw:{})
    assert site_snmp.collect(j)[0]['status']=='unknown'


def test_rollback_keeps_exact_previous_projection(setup,monkeypatch):
    from netconfig import site_snmp_controller as controller
    m,s,cfg,j=configure(setup,monkeypatch);t=time.time()
    send(s,cfg,samples(j,positive(proof([V4])),t))
    payload=samples(j,positive(proof([V6])),time.time(),2)
    finish=controller._finish
    def fail(*args,**kwargs):
        finish(*args,**kwargs)
        raise RuntimeError('injected history commit failure')
    monkeypatch.setattr(controller,'_finish',fail)
    with pytest.raises(RuntimeError,match='injected'):
        send(s,cfg,payload)
    assert count(m,'site_snmp_history')==1 and count(m,'site_snmp_pending')==1
    assert [r['index'] for r in history.graph(m,'branch',time.time())['nodes'][0]['route_views'][0]['resources']]==[V4]
    monkeypatch.setattr(controller,'_finish',finish)
    assert send(s,cfg,payload)=={'ack':2}
    v=history.graph(m,'branch',time.time())['nodes'][0]['route_views'][0]
    assert v['current_count']==v['retained_count']==1 and count(m,'site_snmp_pending')==0
    assert count(m,'site_snmp_projection')==0


def test_stale_replay_and_revoked_admission(setup,monkeypatch):
    m,s,cfg,j=configure(setup,monkeypatch);t=time.time()
    send(s,cfg,samples(j,positive(proof([V4])),t))
    # Replay at a future simulated read time, not a fabricated sample timestamp.
    monkeypatch.setattr(history.time,'time',lambda:t+100)
    v=history.graph(m,'branch',t+90,60)['nodes'][0]['route_views'][0]
    assert v['state']=='stale' and v['resources'][0]['observed_at']==t and v['resources'][0]['unknown_reason']=='stale'
    monkeypatch.undo()
    monkeypatch.setenv('NETCONFIG_SITE04_POSITIVE_ROUTE_RESOURCES','1')
    # Older collector cannot receive the new job, and its empty issued-scope
    # checkpoint fences the previously admitted view at that new as-of time.
    assert 'routes' not in assignment(s,cfg,allow_routes=True)
    v=history.graph(m,'branch',time.time())['nodes'][0]['route_views'][0]
    assert v['state']=='outside_route_admission' and 'resources' not in v


def test_archive_positive_without_admission_is_not_authoritative(setup):
    from test_historical_topology import archive
    m,s,cfg=setup;t=time.time()-10
    # A legacy reader cannot reinterpret even a full-count new RIB proof.
    p=positive(proof([V4]))[0]['evidence']
    archive(m,cfg,1,'unadmitted','routes',t,p)
    assert history.graph(m,'branch',time.time())['routes']==[]
    with pytest.raises(ValueError):
        route.validate(p)




def test_resource_view_permission_and_no_store(console,monkeypatch):
    from netconfig.site_collectors import Sites
    from test_web_ux import _device
    from urllib.parse import urlencode
    m=console.m;m.settings.update(optional_site_collectors=True,optional_site_snmp=True,snmp_poll_interval=60)
    m.vault.create('fixture-only-password',iters=1000);m.unlock_vault('fixture-only-password')
    m.vault.set_secret('branch-snmp',community='fixture-community')
    _device(m,'sw','192.0.2.1',snmp_version='v2c',snmp_ref='branch-snmp')
    s=Sites(m);cfg=s.configure('branch','Branch',['sw'],'tester');cfg['instance']='b'*32
    m,s,cfg,j=configure((m,s,cfg),monkeypatch)
    send(s,cfg,samples(j,positive(proof([V4,V6])),time.time()))
    send(s,cfg,samples(j,positive(proof([V4])),time.time(),2))
    path='/site-snmp-history?'+urlencode(dict(site='branch',view='graph'))
    status,headers,body=console.request('GET',path,token=console.session())
    assert status==200 and headers['Cache-Control']=='no-store'
    assert 'Route / scoped neighbor resource observations' in body and 'retained_unknown' in body and '2001:db8::/64' in body
    assert 'fixture-community' not in body
    assert console.request('GET',path,token=console.session('viewer'))[0]==403
