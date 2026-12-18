"""Scoped inactive evidence: wire validation, collector reads and real SQLite admission."""
import copy
import time
import pytest
from netconfig import site04_route_withdrawal as w, site04_durable_inventory as inv, site_snmp, site_snmp_quality as q, site_route_evidence as route, snmp, historical_topology as history
from test_site_snmp import job
from test_site_snmp_controller import setup, send, samples, count
from test_site04_route_history import V4, V6
from test_site04_route_projection import positive
from test_site04_multivrf_path import mapped, scopes
from test_site04_durable_inventory import resources
from test_site_collectors import console

SCOPE=scopes()[0]
IDENT=dict(engine='a'*64,boots=1)


def assigned():
    return job('routes',version='v3',credential=dict(username='u',auth_proto='sha256',auth_pass='fixture-auth'),route_scope=SCOPE,chunked=True,positive_route_resources=True,route_withdrawal=True)


def report(indexes, inactive=(), up=100, ident=None):
    p=mapped(indexes,SCOPE); p.update(count_before=len(indexes)+len(inactive),count_after=len(indexes)+len(inactive),uptime_before=up+1,uptime_after=up+2)
    if indexes:
        rows=positive(p)
    else:
        rows=site_snmp.unknown('routes',job=assigned(),reason='empty_unproven')
    if inactive:
        rows[0]['detail']=q.encode_resources('missing_identity' if indexes else 'empty_unproven',{'route_rows':'invalid_or_incomplete'},[['route_rows',i,'missing_identity'] for i in sorted(inactive)],False)
    rows[0][w.FIELD]=dict(identity=ident or IDENT.copy(),uptime_before=up,uptime_after=up+3,count=p['count_before'],inactive=[dict(index=i,ifindex=1,type=4 if i==V4 else 3,protocol=2,status=2) for i in inactive])
    return rows


def start(setup,monkeypatch):
    m,s,cfg=setup
    monkeypatch.setenv('NETCONFIG_SITE04_POSITIVE_ROUTE_RESOURCES','1')
    monkeypatch.setenv(inv.FLAG,'1'); monkeypatch.setenv(w.ENV,'1')
    m.vault.set_secret('branch-snmp',snmp_user='u',snmp_auth_proto='sha256',snmp_auth_pass='fixture-auth',snmp_route_contexts=scopes())
    m.inv.upsert(name='sw',snmp_version='v3')
    def dispatch(**kw):
        return s.assignment(cfg['site'],cfg['token'],cfg['instance'],allow_routes=True,allow_positive_routes=True,**kw)['jobs']
    assert not any(j['target']=='routes' for j in dispatch())
    j=next(j for j in dispatch(allow_route_withdrawal=True) if j['target']=='routes' and j['route_scope']==SCOPE)
    assert j[w.FLAG] is True
    return m,s,cfg,j


@pytest.mark.parametrize('indexes,inactive',[([V4,V6],()),([V6],[V4]),([],[V4])])
def test_wire_valid(indexes,inactive):
    r=report(indexes,inactive); assert site_snmp.validate_result(assigned(),r)==r


@pytest.mark.parametrize('change',['unassigned','v2c','unmapped','neighbor','status','duplicate','wrong_index','count','identity','uptime','core','truncated','timeout','active_conflict'])
def test_invalid(change):
    j=assigned(); r=report([V6],[V4]); p=r[0][w.FIELD]
    if change=='unassigned':
        j.pop(w.FLAG)
    elif change=='v2c':
        j['version']='v2c'
    elif change=='unmapped':
        j.pop('route_scope')
    elif change=='neighbor':
        j['target']='route_neighbors'
    elif change=='status':
        p['inactive'][0]['status']=6
    elif change=='duplicate':
        p['inactive']*=2
    elif change=='wrong_index':
        p['inactive'][0]['index']=V4[:-1]+'2'
    elif change=='count':
        p['count']=1
    elif change=='identity':
        p['identity']['boots']=True
    elif change=='uptime':
        p['uptime_after']=99
    elif change=='core':
        p['inactive'][0]['ifindex']=True
    elif change=='truncated':
        r[0]['detail']=q.encode_resources('missing_identity',{'route_rows':'invalid_or_incomplete'},[['route_rows',V4,'missing_identity']],True)
    elif change=='timeout':
        r=site_snmp.unknown('routes',job=j,reason='timeout');r[0][w.FIELD]=p
    elif change=='active_conflict':
        p['inactive'][0]['index']=V6
    with pytest.raises(ValueError):
        site_snmp.validate_result(j,r)


@pytest.mark.parametrize('other',[True,False])
def test_explicit_withdrawal_durable_no_canonical_effect(setup,monkeypatch,other):
    m,s,cfg,j=start(setup,monkeypatch)
    t=time.time(); send(s,cfg,samples(j,report([V4,V6]),t))
    assert set(resources(m))=={V4,V6}
    monkeypatch.setattr(inv.time,"time",lambda:t+4)
    t2=t+1; send(s,cfg,samples(j,report([V6] if other else [],[V4],up=104),t2,2))
    rows=resources(m); a=rows[V4]; assert a['observed_at']==t and a['observed_seq']==1
    assert a['latest_reason']=='explicit_not_in_service' and a['resource_state']=='retained_unknown'
    assert a['withdrawal_observation']['receipt']['observed_at']==t2 and a['withdrawal_observation']['prior_seq']==1
    assert count(m,'site_snmp_projection')==0 and history.graph(m,'branch',time.time())['routes']==[]
    send(s,cfg,samples(j,site_snmp.unknown('routes',job=j,reason='timeout'),t+2,3))
    a=resources(m)[V4]; assert a['latest_reason']=='timeout' and a['withdrawal_observation']['receipt']['seq']==2
    send(s,cfg,samples(j,report([V4],up=108),time.time(),4))
    assert 'withdrawal_observation' not in resources(m)[V4]


@pytest.mark.parametrize('kind',['no_anchor','timeout_between','old','changed_core','boot','uptime','different_index','late'])
def test_no_withdrawal_without_exact_prior(setup,monkeypatch,kind):
    m,s,cfg,j=start(setup,monkeypatch)
    t=time.time()
    a=report([V4,V6]); b=report([V6],[V4],up=104)
    if kind=='no_anchor':
        a[0].pop(w.FIELD)
    if kind=='changed_core':
        b[0][w.FIELD]['inactive'][0]['ifindex']=2
    if kind=='boot':
        b[0][w.FIELD]['identity']['boots']=2
    if kind=='uptime':
        b=report([V6],[V4],up=99)
    if kind=='different_index':
        b=report([V6],[V4[:-1]+'2'],up=104)
    send(s,cfg,samples(j,a,t))
    assert set(resources(m))=={V4,V6}
    monkeypatch.setattr(inv.time,"time",lambda:t+(200 if kind=="old" else 5))
    seq=2
    if kind=='timeout_between':
        send(s,cfg,samples(j,site_snmp.unknown('routes',job=j,reason='timeout'),t+1,2));seq=3
    send(s,cfg,samples(j,b,t-1 if kind=='late' else time.time(),seq))
    assert all('withdrawal_observation' not in r for r in resources(m).values())


@pytest.mark.parametrize('status,second,boots,count_after,expected',[(2,2,1,2,True),(2,1,1,2,False),(6,6,1,2,False),(2,2,2,2,False),(2,2,1,1,False)])
def test_collector_exact_repeated_reads(monkeypatch,status,second,boots,count_after,expected):
    j=assigned(); rows=report([V6],[V4]); rows[0].pop(w.FIELD)
    identities=iter([(IDENT,100),(dict(IDENT,boots=boots),103)])
    monkeypatch.setattr(w.identity,'identity_sample',lambda *a:next(identities))
    counts=iter([2,count_after]); monkeypatch.setattr(w,'_count',lambda *a:next(counts))
    reads=iter([[1,4,2,status],[1,4,2,second]])
    def exact(host,oids,kwargs):
        assert len(oids)==4 and all(o.endswith('.'+V4) for o in oids)
        return next(reads)
    monkeypatch.setattr(w.identity,'_exact_get',exact)
    monkeypatch.setattr(site_snmp,'_collect_quality',lambda *a:copy.deepcopy(rows))
    result=site_snmp.collect(j)[0]
    assert bool(result.get(w.FIELD,{}).get('inactive'))==expected

@pytest.mark.parametrize('only_inactive',[False,True])
def test_worker_actual_walk_and_exact_get(monkeypatch,only_inactive):
    """Run real collector/quality pipeline, synthetic device responses only."""
    j=assigned(); idxs=[V4] if only_inactive else [V4,V6]; engine=b'fixture-engine'; n=len(idxs)
    calls=[]; clocks=iter([100,101,102,103] if not only_inactive else [100,101,103])
    def get(host,oids,**kw):
        oids=[o.lstrip('.') for o in oids]; calls.append(oids)
        assert kw['v3'].context_name==SCOPE['context_name'].encode() and snmp._STRICT_WALKS.get()
        kw['v3']._engines[(host,j['port'])]=(engine,1,100)
        known={w.identity.ENGINE_ID.lstrip('.'):engine,w.identity.ENGINE_BOOTS.lstrip('.'):1,route.COUNT.lstrip('.'):n}
        if snmp.SYS['sysUpTime'].lstrip('.') in oids:
            known[snmp.SYS['sysUpTime'].lstrip('.')]=next(clocks)
        for k,col in route.COLUMNS.items():
            known[f'{route.BASE}.{col}.{V4}']={'ifindex':1,'type':4,'protocol':2,'status':2}[k]
        return [(o,known[o]) for o in oids]
    def walk(host,root,**kw):
        col=int(root.split('.')[-1]); return [(root+'.'+i,str({7:1,8:4 if i==V4 else 3,9:2,17:2 if i==V4 else 1}[col])) for i in idxs]
    monkeypatch.setattr(snmp,'get_oids',get);monkeypatch.setattr(snmp,'walk_subtree',walk)
    result=site_snmp.collect(j)[0]
    assert result['status']==('unknown' if only_inactive else 'observed'),result
    assert result[w.FIELD]['inactive']==[dict(index=V4,ifindex=1,type=4,protocol=2,status=2)]
    assert sum(len(c)==4 and all(o.endswith('.'+V4) for o in c) for c in calls)==2


def test_archive_eviction_and_rollback(setup,monkeypatch):
    from netconfig import site_snmp_controller as controller
    m,s,cfg,j=start(setup,monkeypatch);t=time.time()
    send(s,cfg,samples(j,report([V4]),t))
    assert set(resources(m))=={V4}
    monkeypatch.setattr(inv.time,'time',lambda:t+2)
    real=inv._save
    def fail(*a,**kw):
        real(*a,**kw);raise RuntimeError('withdrawal fixture rollback')
    monkeypatch.setattr(inv,'_save',fail)
    with pytest.raises(RuntimeError):
        send(s,cfg,samples(j,report([],[V4],up=104),t+1,2))
    assert 'withdrawal_observation' not in resources(m)[V4]
    assert count(m,'site_snmp_history')==1 and count(m,'site_snmp_pending')==1
    monkeypatch.setattr(inv,'_save',real);monkeypatch.setattr(controller,'ARCHIVE_ROWS',1)
    controller.project(m,'branch')
    assert resources(m)[V4]['withdrawal_observation']['prior_seq']==1
    assert count(m,'site_snmp_history')==1 and count(m,'site_snmp_pending')==0


def test_delayed_receipt_never_applies_withdrawal(setup,monkeypatch):
    m,s,cfg,j=start(setup,monkeypatch);t=time.time()
    send(s,cfg,samples(j,report([V4]),t))
    monkeypatch.setattr(inv.time,'time',lambda:t+200)
    send(s,cfg,samples(j,report([],[V4],up=104),t+1,2))
    assert 'withdrawal_observation' not in resources(m)[V4]
    assert resources(m)[V4]['observed_at']==t


def test_other_context_cannot_reconcile(setup,monkeypatch):
    m,s,cfg,j=start(setup,monkeypatch)
    jobs=s.assignment(cfg['site'],cfg['token'],cfg['instance'],allow_routes=True,allow_positive_routes=True,allow_route_withdrawal=True)['jobs']
    blue=next(x for x in jobs if x['target']=='routes' and x['route_scope']==scopes()[1])
    t=time.time();send(s,cfg,samples(j,report([V4]),t))
    r=report([],[V4],up=104);r[0]['route_scope']=route.mapped_scope(**scopes()[1])
    monkeypatch.setattr(inv.time,'time',lambda:t+2)
    send(s,cfg,samples(blue,r,t+1,2))
    assert resources(m)[V4]['observed_at']==t and 'withdrawal_observation' not in resources(m)[V4]


def test_admin_display_withdrawal_receipt(console,monkeypatch):
    from netconfig.site_collectors import Sites
    from test_web_ux import _device
    m=console.m;m.settings.update(optional_site_collectors=True,optional_site_snmp=True,snmp_poll_interval=60)
    m.vault.create('fixture-only-password',iters=1000);m.unlock_vault('fixture-only-password')
    m.vault.set_secret('branch-snmp',community='fixture-community')
    _device(m,'sw','192.0.2.1',snmp_version='v2c',snmp_ref='branch-snmp')
    s=Sites(m);cfg=s.configure('branch','Branch',['sw'],'tester');cfg['instance']='b'*32
    m,s,cfg,j=start((m,s,cfg),monkeypatch);t=time.time();send(s,cfg,samples(j,report([V4]),t))
    monkeypatch.setattr(inv.time,'time',lambda:t+2);send(s,cfg,samples(j,report([],[V4],up=104),t+1,2))
    path='/site-snmp-history?site=branch&view=inventory'
    status,headers,body=console.request('GET',path,token=console.session())
    assert status==200 and headers['Cache-Control']=='no-store'
    assert 'historical explicit inactive receipt 2' in body and 'explicit_not_in_service' in body and 'retained Unknown' in body
    assert 'fixture-auth' not in body
    assert console.request('GET',path,token=console.session('viewer'))[0]==403


def test_independent_metrics_keep_positive_provenance(setup,monkeypatch):
    m,s,cfg,j=start(setup,monkeypatch);monkeypatch.setenv('NETCONFIG_SITE04_ROUTE_METRIC_RESOURCES','1')
    j=next(x for x in s.assignment(cfg['site'],cfg['token'],cfg['instance'],allow_routes=True,allow_positive_routes=True,allow_route_withdrawal=True,allow_route_metrics=True,allow_route_metric_resources=True)['jobs'] if x['target']=='routes' and x['route_scope']==SCOPE)
    a=report([V4]);a[0]['evidence']['rows'][0].update(metrics=[1,2,3,4,5],metric_states=['observed']*5)
    t=time.time();send(s,cfg,samples(j,a,t));assert resources(m)[V4]['metric_observations'][0]['value']==1
    b=report([],[V4],up=104);monkeypatch.setattr(inv.time,'time',lambda:t+2)
    send(s,cfg,samples(j,b,t+1,2));r=resources(m)[V4]
    assert r['latest_reason']=='explicit_not_in_service'
    assert all(c['observed_at']==t and c['latest_reason']=='explicit_not_in_service' and c['state']=='retained_unknown' for c in r['metric_observations'])


def test_feature_disable_fences_old_assignment(setup,monkeypatch):
    m,s,cfg,j=start(setup,monkeypatch);t=time.time();send(s,cfg,samples(j,report([V4]),t))
    monkeypatch.delenv(w.ENV);jobs=s.assignment(cfg['site'],cfg['token'],cfg['instance'],allow_routes=True,allow_positive_routes=True,allow_route_withdrawal=True)['jobs']
    assert all(w.FLAG not in x for x in jobs)
    assert all('withdrawal_observation' not in r for r in resources(m).values())
