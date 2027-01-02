"""Independent route metric cells: negotiated worker, controller, archive and UI."""
import time
from urllib.parse import urlencode
import html
import pytest
from netconfig import site_snmp, site_route_evidence as route, site_snmp_quality as quality, snmp
from netconfig import historical_topology as history, site04_route_projection as projection
from netconfig.site_agent import _validate_assignment_jobs
from test_site_snmp import job
from test_site_snmp_controller import setup, assignment, send, samples, count
from test_site04_route_history import V4, V6, proof
from test_site04_route_projection import positive
from test_site04_route_continuity import get_view
from test_site_collectors import console

FLAGS=dict(positive_route_resources=True,route_metrics=True,route_metric_resources=True)
ENABLE='NETCONFIG_SITE04_ROUTE_METRIC_RESOURCES'
POSITIVE='NETCONFIG_SITE04_POSITIVE_ROUTE_RESOURCES'


def enable(setup, monkeypatch):
    m,s,cfg=setup
    monkeypatch.setenv(POSITIVE,'1');monkeypatch.setenv(ENABLE,'1')
    j=assignment(s,cfg,allow_routes=True,allow_positive_routes=True,allow_route_metrics=True,allow_route_metric_resources=True)['routes']
    return m,s,cfg,j


def wire(monkeypatch, indexes, values=None, *, errors=None, count_after=None, uptime_after=101):
    values=values or {};errors=errors or {}; n=len(indexes)
    bracket=iter([(n,100),(n if count_after is None else count_after,uptime_after)])
    monkeypatch.setattr(snmp,'get_oids',lambda host,oids,**kwargs:list(zip(oids,next(bracket), strict=False)))
    def walk(host,root,**kw):
        col=int(root.split('.')[-1])
        if col in route.METRIC_COLUMNS:
            assert kw['raw_values'] is True
            if col in errors:
                raise errors[col]
            return [(root+'.'+idx,val) for idx,val in values.get(col,[(i,-1) for i in indexes])]
        return [(root+'.'+i,str({7:1,8:4,9:2,17:1}[col])) for i in indexes]
    monkeypatch.setattr(snmp,'walk_subtree',walk)


def observed(indexes, vectors, states=None, *, uptime=100, ifindex=1):
    p=proof(indexes);p.update(uptime_before=uptime,uptime_after=uptime+1)
    for i,(row,vector) in enumerate(zip(p['rows'],vectors, strict=False)):
        row['ifindex']=ifindex
        row['metrics']=list(vector)
        row['metric_states']=list(states[i] if states is not None else ['observed' if v is not None else 'not_returned' for v in vector])
    r=positive(p)
    if any(None in v for v in vectors):
        r[0]['detail']=quality.encode_tables('partial_coverage',{'route_rows':'walk_values_returned','route_metrics':'partial_columns'})
    return r


def get_cells(view, idx=V4):
    row=next(r for r in view['resources'] if r['index']==idx)
    return row,row['metric_observations']


def test_explicit_negotiation_and_hmac_bound_mode(setup,monkeypatch):
    m,s,cfg=setup;monkeypatch.setenv(POSITIVE,'1');monkeypatch.delenv(ENABLE,raising=False)
    args=dict(allow_routes=True,allow_positive_routes=True,allow_route_metrics=True)
    old=assignment(s,cfg,**args)['routes'];assert 'route_metric_resources' not in old
    assert assignment(s,cfg,**args,allow_route_metric_resources=True)['routes']['key']==old['key']
    monkeypatch.setenv(ENABLE,'1')
    assert 'routes' not in assignment(s,cfg,**args)
    assert 'routes' not in assignment(s,cfg,allow_routes=True,allow_positive_routes=True,allow_route_metric_resources=True)
    new=assignment(s,cfg,**args,allow_route_metric_resources=True)['routes']
    assert new['key']!=old['key'] and new['route_metric_resources'] is True
    assert _validate_assignment_jobs([new])[new['key']]==new
    monkeypatch.delenv(ENABLE)
    assert assignment(s,cfg,**args)['routes']['key']==old['key']


@pytest.mark.parametrize('bad',[{'positive_route_resources':False},{'route_metrics':False},{'route_metric_resources':1},{'target':'route_neighbors'}])
def test_invalid_assignment(bad):
    with pytest.raises(ValueError):
        site_snmp.validate_job(dict(job('routes',**FLAGS),**bad))


def test_worker_partial_independent_and_legacy_unchanged(monkeypatch):
    wire(monkeypatch,[V4,V6],{12:[(V6,0)],13:[(V4,17)],14:[]})
    r=site_snmp.collect(job('routes',**FLAGS));assert r[0]['status']=='observed',r
    by={x['index']:x for x in r[0]['evidence']['rows']}
    assert by[V4]['metrics']==[None,17,None,-1,-1]
    assert by[V6]['metrics']==[0,None,None,-1,-1]
    assert by[V4]['metric_states']==['not_returned','observed','empty_unproven','observed','observed']
    assert by[V6]['metric_states']==['observed','not_returned','empty_unproven','observed','observed']
    assert quality.decode(r[0]['detail'])=={'reason':'partial_coverage','tables':{'route_rows':'walk_values_returned','route_metrics':'partial_columns'}}
    assert site_snmp.validate_result(job('routes',**FLAGS),r)==r
    wire(monkeypatch,[V4,V6],{12:[(V6,0)]})
    legacy=site_snmp.collect(job('routes',positive_route_resources=True,route_metrics=True))
    assert all(x['metrics'][0] is None and 'metric_states' not in x for x in legacy[0]['evidence']['rows'])


@pytest.mark.parametrize('error,reason',[(snmp.SNMPNoResponse('fixture'),'no_response'),(snmp.SNMPAccessError('fixture'),'reported_access_denied'),(snmp.SNMPError('fixture'),'snmp_failure')])
def test_optional_walk_failure_isolated(monkeypatch,error,reason):
    wire(monkeypatch,[V4,V6],{13:[(V6,29)]},errors={12:error})
    r=site_snmp.collect(job('routes',**FLAGS));assert r[0]['status']=='observed',r
    by={x['index']:x for x in r[0]['evidence']['rows']}
    assert all(x['metrics'][0] is None and x['metric_states'][0]==reason for x in by.values())
    assert by[V6]['metrics'][1]==29 and by[V6]['metric_states'][1]=='observed'
    assert by[V4]['metric_states'][1]=='not_returned'
    assert 'fixture' not in str(r)


@pytest.mark.parametrize('bad',[[ (V4,5),(V6,'bad')],[(V4,5),(V4,6)],[(V4,True)],[(V4,2**31)],[(V4,5),(V4[:-1]+'2',6)]])
def test_malformed_optional_column_not_partially_admitted(monkeypatch,bad):
    wire(monkeypatch,[V4,V6],{12:bad,13:[(V4,20)]})
    r=site_snmp.collect(job('routes',**FLAGS));assert r[0]['status']=='observed',r
    by={x['index']:x for x in r[0]['evidence']['rows']}
    assert all(x['metrics'][0] is None and x['metric_states'][0]=='invalid_snapshot' for x in by.values())
    assert by[V4]['metrics'][1]==20


@pytest.mark.parametrize('error,reason',[(snmp.SNMPBudgetError('fixture'),'budget_exceeded'),(TimeoutError('fixture'),'timeout')])
def test_deadline_and_budget_still_fail_whole_receipt(monkeypatch,error,reason):
    wire(monkeypatch,[V4],errors={12:error})
    r=site_snmp.collect(job('routes',**FLAGS));assert r[0]['status']=='unknown'
    assert quality.decode(r[0]['detail'])['reason']==reason


def test_final_bracket_still_required(monkeypatch):
    wire(monkeypatch,[V4],{12:[]},uptime_after=99)
    r=site_snmp.collect(job('routes',**FLAGS));assert r[0]['status']=='unknown'
    assert quality.decode(r[0]['detail'])['reason']=='unstable_snapshot'


@pytest.mark.parametrize('mutate',[
    lambda r:r[0]['evidence']['rows'][0]['metric_states'].__setitem__(0,'observed'),
    lambda r:r[0]['evidence']['rows'][0]['metric_states'].__setitem__(1,'not_returned'),
    lambda r:r[0]['evidence']['rows'][0]['metric_states'].__setitem__(0,'fiction'),
    lambda r:r[0]['evidence']['rows'][0]['metric_states'].__setitem__(0,'reported_access_denied'),
    lambda r:r[0]['evidence']['rows'][0].pop('metric_states'),
    lambda r:r[0].update(detail=''),
    lambda r:r[0].update(detail=quality.encode_tables('partial_coverage',{'route_rows':'partial_columns','route_metrics':'walk_values_returned'})),
])
def test_invalid_cell_and_aggregate_evidence_rejected(mutate):
    r=observed([V4,V6],[[None,7,-1,-1,-1],[12,7,-1,-1,-1]])
    mutate(r)
    with pytest.raises(ValueError):
        site_snmp.validate_result(job('routes',**FLAGS),r)
    with pytest.raises(ValueError):
        projection.validate_archived(r[0])


def test_unassigned_or_missing_mode_refused():
    r=observed([V4],[[1,2,3,4,5]])
    with pytest.raises(ValueError):
        site_snmp.validate_result(job('routes',positive_route_resources=True,route_metrics=True),r)
    with pytest.raises(ValueError):
        route.validate(r[0]['evidence'])
    with pytest.raises(ValueError):
        site_snmp.validate_result(job('routes',**FLAGS),positive(proof([V4])))


def test_independent_archive_freshness_and_no_path_authority(setup,monkeypatch):
    m,s,cfg,j=enable(setup,monkeypatch);t=time.time()
    send(s,cfg,samples(j,observed([V4,V6],[[10,11,-1,0,5],[20,21,-1,0,6]]),t))
    t2=time.time();send(s,cfg,samples(j,observed([V4,V6],[[None,12,-1,0,None],[22,None,-1,0,None]],uptime=102),t2,2))
    g=history.graph(m,'branch',time.time());v=g['nodes'][0]['route_views'][0];row,cells=get_cells(v)
    assert row['resource_state']=='observed_at_view' and row['observed_at']==t2
    assert row['metrics']==[None,12,-1,0,None] # raw latest, not a composite vector
    assert cells[0]['value']==10 and cells[0]['state']=='retained_unknown' and cells[0]['unknown_reason']=='not_returned'
    assert cells[0]['observed_at']==t and cells[0]['observed_seq']==1 and cells[0]['freshness_receipt']['seq']==2
    assert cells[1]['value']==12 and cells[1]['state']=='observed_at_view' and cells[1]['observed_at']==t2
    assert cells[2]['value']==-1 and cells[3]['value']==0
    assert get_cells(v,V6)[1][0]['value']==22
    assert get_cells(v,V6)[1][1]['value']==21 and get_cells(v,V6)[1][1]['observed_seq']==1
    assert get_cells(get_view(m,as_of=t))[1][0]['state']=='observed_at_view'
    assert g['routes']==[] and route.historical_path(g,'sw','192.0.2.10')['state']=='positive_only'
    assert count(m,'site_snmp_projection')==0


def test_never_observed_metric_has_no_value_or_timestamp(setup,monkeypatch):
    m,s,cfg,j=enable(setup,monkeypatch)
    send(s,cfg,samples(j,observed([V4],[[None,2,3,4,5]],[['empty_unproven','observed','observed','observed','observed']]),time.time()))
    _,cells=get_cells(get_view(m))
    assert cells[0]['state']=='unavailable' and cells[0]['value'] is None
    assert cells[0]['observed_seq'] is None and cells[0]['observed_at'] is None
    assert cells[0]['unknown_reason']=='empty_unproven'


@pytest.mark.parametrize('boundary',['uptime','core','assignment','intervening_core'])
def test_metric_replay_does_not_bridge_boundaries(setup,monkeypatch,boundary):
    m,s,cfg,j=enable(setup,monkeypatch);t=time.time()
    send(s,cfg,samples(j,observed([V4],[[10,11,12,13,14]],uptime=500 if boundary=='uptime' else 100),t))
    seq=2
    if boundary=='intervening_core':
        send(s,cfg,samples(j,observed([V4],[[None,2,3,4,5]],uptime=102,ifindex=2),time.time(),seq));seq+=1
    if boundary=='assignment':
        m.vault.set_secret('branch-snmp',community='rotated')
        m,s,cfg,j=enable((m,s,cfg),monkeypatch)
    send(s,cfg,samples(j,observed([V4],[[None,2,3,4,5]],uptime=104,ifindex=2 if boundary=='core' else 1),time.time(),seq))
    _,cells=get_cells(get_view(m));assert cells[0]['value'] is None and cells[0]['state']=='unavailable'


def test_omitted_and_unknown_receipts_do_not_refresh(setup,monkeypatch):
    m,s,cfg,j=enable(setup,monkeypatch);t=time.time()
    send(s,cfg,samples(j,observed([V4],[[10,11,12,13,14]]),t))
    t2=time.time();send(s,cfg,samples(j,observed([V6],[[20,21,22,23,24]],uptime=102),t2,2))
    _,cells=get_cells(get_view(m));assert all(c['unknown_reason']=='resource_not_observed' and c['observed_at']==t for c in cells)
    send(s,cfg,samples(j,site_snmp.unknown('routes',job=j,reason='timeout'),time.time(),3))
    _,cells=get_cells(get_view(m));assert all(c['unknown_reason']=='timeout' and c['freshness_receipt']['seq']==3 and c['observed_at']==t for c in cells)


def test_stale_cell_retains_latest_missing_reason(setup,monkeypatch):
    m,s,cfg,j=enable(setup,monkeypatch);t=time.time()
    send(s,cfg,samples(j,observed([V4],[[10,11,12,13,14]]),t))
    monkeypatch.setattr(history.time,'time',lambda:t+90)
    t2=time.time();send(s,cfg,samples(j,observed([V4],[[None,2,3,4,5]],uptime=102),t2,2))
    v=history.graph(m,'branch',time.time(),60)['nodes'][0]['route_views'][0]
    _,cells=get_cells(v)
    assert cells[0]['value']==10 and cells[0]['unknown_reason']=='stale' and cells[0]['latest_reason']=='not_returned'
    assert cells[1]['state']=='observed_at_view'


def test_malformed_metric_ingest_rolls_back(setup,monkeypatch):
    m,s,cfg,j=enable(setup,monkeypatch)
    r=observed([V4],[[None,2,3,4,5]]);r[0]['evidence']['rows'][0]['metric_states'][0]='observed'
    with pytest.raises(ValueError):
        send(s,cfg,samples(j,r,time.time()))
    assert count(m,'site_snmp_history')==0


def test_web_metric_history_is_explicit_and_admin_only(console,monkeypatch):
    from netconfig.site_collectors import Sites
    from test_web_ux import _device
    m=console.m;m.settings.update(optional_site_collectors=True,optional_site_snmp=True,snmp_poll_interval=60)
    m.vault.create('fixture-only-password',iters=1000);m.unlock_vault('fixture-only-password')
    m.vault.set_secret('branch-snmp',community='fixture-community')
    _device(m,'sw','192.0.2.1',snmp_version='v2c',snmp_ref='branch-snmp')
    s=Sites(m);cfg=s.configure('branch','Branch',['sw'],'tester');cfg['instance']='b'*32
    m,s,cfg,j=enable((m,s,cfg),monkeypatch)
    send(s,cfg,samples(j,observed([V4],[[10,-1,3,4,5]]),time.time()))
    send(s,cfg,samples(j,observed([V4],[[None,-1,3,4,5]],uptime=102),time.time(),2))
    path='/site-snmp-history?'+urlencode(dict(site='branch',view='graph'))
    status,headers,body=console.request('GET',path,token=console.session())
    assert status==200 and headers['Cache-Control']=='no-store'
    assert 'Metric 1: 10' in body and 'retained_unknown not_returned' in body
    assert 'Metric 2: reported -1 (unused)' in body and 'Last metric observation' in body
    assert html.escape('/site-snmp-history?'+urlencode(dict(site='branch',generation=cfg['generation'],seq=1))) in body
    assert console.request('GET',path,token=console.session('viewer'))[0]==403


def test_contexts_and_late_observation_never_cross_join(setup,monkeypatch):
    from test_site04_multivrf_path import scopes
    m,s,cfg=setup
    m.vault.set_secret('branch-snmp',snmp_user='u',snmp_auth_proto='sha256',snmp_auth_pass='fixture-auth',snmp_route_contexts=scopes())
    m.inv.upsert(name='sw',snmp_version='v3')
    monkeypatch.setenv(POSITIVE,'1');monkeypatch.setenv(ENABLE,'1')
    jobs=s.assignment(cfg['site'],cfg['token'],cfg['instance'],allow_routes=True,allow_positive_routes=True,allow_route_metrics=True,allow_route_metric_resources=True)['jobs']
    by={j['route_scope']['context_name']:j for j in jobs if j['target']=='routes'}
    red,blue=by['ctx-red'],by['ctx-blue']
    def scoped(j,vector,uptime=100):
        r=observed([V4],[vector],uptime=uptime)
        r[0]['evidence'].update(route.mapped_scope(**j['route_scope']))
        return r
    t=time.time();send(s,cfg,samples(blue,scoped(blue,[99,2,3,4,5]),t))
    t2=time.time();send(s,cfg,samples(red,scoped(red,[None,2,3,4,5],uptime=102),t2,2))
    def views():
        return {v['scope']['context_name']:get_cells(v)[1] for v in history.graph(m,'branch',time.time())['nodes'][0]['route_views']}
    assert views()['ctx-red'][0]['value'] is None
    send(s,cfg,samples(red,scoped(red,[17,2,3,4,5]),t,3))
    assert views()['ctx-red'][0]['value']==17 and views()['ctx-red'][0]['observed_seq']==3
    assert views()['ctx-red'][0]['freshness_receipt']['seq']==2 and views()['ctx-red'][0]['state']=='retained_unknown'
    assert views()['ctx-blue'][0]['value']==99 and views()['ctx-blue'][0]['state']=='observed_at_view'
    with pytest.raises(ValueError):
        site_snmp.validate_result(red,scoped(blue,[5,2,3,4,5]))


def test_worker_to_controller_and_archive_end_to_end(setup,monkeypatch):
    m,s,cfg,j=enable(setup,monkeypatch)
    wire(monkeypatch,[V4,V6],{12:[(V4,7)],13:[]},errors={14:snmp.SNMPAccessError('fixture')})
    rows=site_snmp.collect(j);assert rows[0]['status']=='observed'
    send(s,cfg,samples(j,rows,time.time()))
    v=get_view(m);_,a=get_cells(v,V4);_,b=get_cells(v,V6)
    assert a[0]['state']=='observed_at_view' and a[0]['value']==7
    assert b[0]['state']=='unavailable' and b[0]['unknown_reason']=='not_returned'
    assert a[1]['unknown_reason']=='empty_unproven' and a[2]['unknown_reason']=='reported_access_denied'
    assert count(m,'site_snmp_projection')==0


def test_optional_metric_and_core_gap_can_coexist(monkeypatch):
    wire(monkeypatch,[V4,V6],{12:[(V4,4)],13:[]})
    original=snmp.walk_subtree
    monkeypatch.setattr(snmp,'walk_subtree',lambda host,root,**kw:[(oid,v) for oid,v in original(host,root,**kw) if not (root.endswith('.9') and oid.endswith('.'+V6))])
    r=site_snmp.collect(job('routes',**FLAGS));assert r[0]['status']=='observed',r
    diag=quality.decode(r[0]['detail'])
    assert diag['reason']=='missing_identity' and diag['tables']['route_rows']=='invalid_or_incomplete'
    assert diag['tables']['route_metrics']=='partial_columns'
    assert r[0]['evidence']['rows'][0]['metrics'][0]==4
    assert site_snmp.validate_result(job('routes',**FLAGS),r)==r
