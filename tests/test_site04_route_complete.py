"""Complete core/empty reports through synthetic SNMP and real SQLite admission."""
import time
import pytest
from netconfig import site04_route_complete as c, site04_route_withdrawal as w, site04_durable_inventory as inv, site_snmp, site_snmp_quality as q, site_route_evidence as route, snmp, historical_topology as history
from test_site04_route_withdrawal import assigned, report, SCOPE, IDENT, start
from test_site_snmp_controller import setup, send, samples, count
from test_site04_route_history import V4,V6
from test_site04_durable_inventory import resources
from test_site04_multivrf_path import scopes
from test_site_collectors import console

OUT='1.3.6.1.2.1.4.25.0'

def assignment():
    return dict(assigned(),**{c.FLAG:True})


def complete(indexes=(),up=100):
    r=report(indexes,up=up)
    if not indexes:
        r[0].pop(w.FIELD)
        r[0]['detail']=q.encode_tables('empty_unproven',{'route_rows':'empty_unproven'})
    rows=r[0]['evidence']['rows'] if indexes else []
    r[0][c.FIELD]=dict(identity=IDENT.copy(),uptime_before=up,uptime_after=up+3,count=len(indexes),core_sha256=c._digest(rows),boundaries=[OUT]*(4 if indexes else 10))
    return r


@pytest.mark.parametrize('indexes',[[],[V4],[V4,V6]])
def test_valid_wire(indexes):
    r=complete(indexes); assert site_snmp.validate_result(assignment(),r)==r


@pytest.mark.parametrize('change',['unassigned','missing_parent','false','wrong_scope','count_bool','count','boot','uptime','digest','short','null','inside','nonadvancing','invalid_oid','inactive','timeout','gap','no_diagnostic','partial'])
def test_reject_contradiction(change):
    j=assignment(); r=complete(); p=r[0][c.FIELD]
    if change=='unassigned':
        j.pop(c.FLAG)
    elif change=='missing_parent':
        j.pop(w.FLAG)
    elif change=='false':
        j[c.FLAG]=False
    elif change=='wrong_scope':
        r[0]['route_scope']=route.mapped_scope(**scopes()[1])
    elif change=='count_bool':
        p['count']=False
    elif change=='count':
        p['count']=1
    elif change=='boot':
        p['identity']['boots']=0
    elif change=='uptime':
        p['uptime_after']=99
    elif change=='digest':
        p['core_sha256']='0'*64
    elif change=='short':
        p['boundaries'].pop()
    elif change=='null':
        p['boundaries'][0]=None
    elif change=='inside':
        p['boundaries'][0]=c.ROOTS[0]+'.'+V4
    elif change=='nonadvancing':
        p['boundaries'][0]='1.3.6.1.2.1.4.1'
    elif change=='invalid_oid':
        p['boundaries'][0]='1.3.6.01.999'
    elif change=='inactive':
        r=report([],[V4]);r[0][c.FIELD]=p
    elif change=='timeout':
        r=site_snmp.unknown('routes',job=j,reason='timeout');r[0][c.FIELD]=p
    elif change=='gap':
        r[0]['detail']=q.encode_resources('empty_unproven',{'route_rows':'invalid_or_incomplete'},[['route_rows',V4,'missing_identity']],False)
    elif change=='no_diagnostic':
        r[0]['detail']=q.encode('empty_unproven')
    elif change=='partial':
        r=report([V6],[V4]);r[0][c.FIELD]=complete([V6])[0][c.FIELD]
    with pytest.raises(ValueError):
        site_snmp.validate_result(j,r)


@pytest.mark.parametrize('mode',['empty','positive','null','same','inside','empty_response','duplicate','changed_core','extra_row','changed_boot','changed_count','inner_count','second_sweep','timeout','denied'])
def test_actual_collector(monkeypatch,mode):
    j=assignment(); indexes=[V4] if mode in {'positive','changed_core','extra_row'} else []
    engine=b'fixture-engine'; calls=[]; get_calls=[]; n=len(indexes); tick=100
    def get(host,oids,**kw):
        nonlocal tick
        names=[o.lstrip('.') for o in oids]; get_calls.append(names)
        assert kw['v3'].context_name==SCOPE['context_name'].encode()
        boots=2 if mode=='changed_boot' and sum(w.identity.ENGINE_ID.lstrip('.') in a for a in get_calls)>1 else 1
        kw['v3']._engines[(host,j['port'])]=(engine,boots,tick)
        known={w.identity.ENGINE_ID.lstrip('.'):engine,w.identity.ENGINE_BOOTS.lstrip('.'):boots,route.COUNT.lstrip('.'):n,snmp.SYS['sysUpTime'].lstrip('.'):tick}
        if mode=='changed_count' and sum(route.COUNT.lstrip('.') in a for a in get_calls)>2:
            known[route.COUNT.lstrip('.')]=1
        if mode=='inner_count' and sum(route.COUNT.lstrip('.') in a for a in get_calls)==2:
            known[route.COUNT.lstrip('.')]=1
        tick+=1
        return [(o,known[o]) for o in names]
    def walk(host,root,**kw):
        col=int(root.split('.')[-1]); return [(root+'.'+i,str({7:1,8:4,9:2,17:1}[col])) for i in indexes]
    def nxt(host,params,oids,eng,*args):
        cursor=oids[0].lstrip('.'); calls.append(cursor)
        assert params.context_name==SCOPE['context_name'].encode() and snmp._STRICT_WALKS.get()
        if mode=='null':
            return [(OUT,None)]
        if mode=='same':
            return [(cursor,1)]
        if mode=='inside':
            return [(c.ROOTS[0]+'.'+V4,1)]
        if mode=='empty_response':
            return []
        if mode=='duplicate':
            return [(OUT,1),(OUT,1)]
        if mode=='timeout':
            raise snmp.SNMPNoResponse('fixture')
        if mode=='denied':
            raise snmp.SNMPAccessError('fixture')
        if mode=='second_sweep' and len(calls)>5:
            return [(c.ROOTS[0]+'.'+V4,1)]
        if indexes and cursor in c.ROOTS:
            col=int(cursor.split('.')[-1]); return [(cursor+'.'+V4,99 if mode=='changed_core' else {7:1,8:4,9:2,17:1}[col])]
        if mode=='extra_row':
            return [(cursor+'.1',1)]
        return [(OUT,1)]
    monkeypatch.setattr(snmp,'get_oids',get);monkeypatch.setattr(snmp,'walk_subtree',walk);monkeypatch.setattr(snmp,'getnext_v3',nxt)
    r=site_snmp.collect(j)[0]
    assert (c.FIELD in r)==(mode in {'empty','positive'}),r
    if mode=='empty':
        assert calls==list((c.TABLE,*c.ROOTS)*2) and r['status']=='unknown'
    if mode=='positive':
        assert len(calls)==8 and r['status']=='observed'


def enable(setup,monkeypatch):
    m,s,cfg,_=start(setup,monkeypatch)
    monkeypatch.setenv(c.ENV,'1')
    def jobs(**kw):
        return s.assignment(cfg['site'],cfg['token'],cfg['instance'],allow_routes=True,allow_positive_routes=True,allow_route_withdrawal=True,**kw)['jobs']
    assert not any(j['target']=='routes' for j in jobs())
    return m,s,cfg,next(j for j in jobs(allow_route_complete_scope=True) if j['target']=='routes' and j['route_scope']==SCOPE)


def checkpoint(m,scope=SCOPE):
    return next(s for s in inv.view(m,'branch')['scopes'] if s['scope']==route.mapped_scope(**scope))


def test_durable_empty_preserves_rows_and_no_path(setup,monkeypatch):
    m,s,cfg,j=enable(setup,monkeypatch);t=time.time();send(s,cfg,samples(j,complete([V4,V6]),t))
    assert checkpoint(m)['complete_observation']['count']==2
    monkeypatch.setattr(inv.time,'time',lambda:t+4)
    send(s,cfg,samples(j,complete(up=104),t+1,2))
    assert checkpoint(m)['complete_observation']['count']==0
    assert set(resources(m))=={V4,V6}
    assert all(r['observed_at']==t and r['latest_reason']=='scoped_empty_observed' and r['resource_state']=='retained_unknown' for r in resources(m).values())
    assert count(m,'site_snmp_projection')==0 and history.graph(m,'branch',time.time())['routes']==[]
    send(s,cfg,samples(j,site_snmp.unknown('routes',job=j,reason='timeout'),t+2,3))
    assert 'complete_observation' not in checkpoint(m)
    assert all(r['latest_reason']=='timeout' for r in resources(m).values())


def test_delayed_empty_does_not_apply(setup,monkeypatch):
    m,s,cfg,j=enable(setup,monkeypatch);t=time.time();send(s,cfg,samples(j,complete([V4]),t))
    monkeypatch.setattr(inv.time,'time',lambda:t+200)
    send(s,cfg,samples(j,complete(up=104),t+1,2))
    assert 'complete_observation' not in checkpoint(m)
    assert resources(m)[V4]['latest_reason']=='empty_unproven'


def test_archive_eviction_and_rollback(setup,monkeypatch):
    from netconfig import site_snmp_controller as controller
    m,s,cfg,j=enable(setup,monkeypatch);t=time.time();send(s,cfg,samples(j,complete([V4]),t))
    monkeypatch.setattr(inv.time,'time',lambda:t+2)
    real=inv._save
    def fail(*a,**kw):
        real(*a,**kw);raise RuntimeError('fixture rollback')
    monkeypatch.setattr(inv,'_save',fail)
    with pytest.raises(RuntimeError):
        send(s,cfg,samples(j,complete(up=104),t+1,2))
    assert checkpoint(m)['complete_observation']['count']==1
    monkeypatch.setattr(inv,'_save',real);monkeypatch.setattr(controller,'ARCHIVE_ROWS',1)
    controller.project(m,'branch');assert checkpoint(m)['complete_observation']['count']==0 and count(m,'site_snmp_history')==1


def test_scope_isolation(setup,monkeypatch):
    m,s,cfg,j=enable(setup,monkeypatch);t=time.time();send(s,cfg,samples(j,complete([V4]),t))
    blue=next(x for x in s.assignment(cfg['site'],cfg['token'],cfg['instance'],allow_routes=True,allow_positive_routes=True,allow_route_withdrawal=True,allow_route_complete_scope=True)['jobs'] if x['target']=='routes' and x['route_scope']==scopes()[1])
    r=complete(up=104);r[0]['route_scope']=route.mapped_scope(**scopes()[1]);monkeypatch.setattr(inv.time,'time',lambda:t+2);send(s,cfg,samples(blue,r,t+1,2))
    assert checkpoint(m)['complete_observation']['count']==1 and checkpoint(m,scopes()[1])['complete_observation']['count']==0


def test_epoch_boundary(setup,monkeypatch):
    m,s,cfg,j=enable(setup,monkeypatch);t=time.time();send(s,cfg,samples(j,complete([V4]),t));monkeypatch.setattr(inv.time,'time',lambda:t+2)
    r=complete(up=104);r[0][c.FIELD]['identity']['boots']=2;send(s,cfg,samples(j,r,t+1,2))
    assert checkpoint(m)['boundary']=='authenticated_epoch_discontinuity' and not resources(m)
    assert checkpoint(m)['complete_observation']['count']==0


def test_disable_fences_assignment(setup,monkeypatch):
    m,s,cfg,j=enable(setup,monkeypatch);t=time.time();send(s,cfg,samples(j,complete(),t))
    monkeypatch.delenv(c.ENV)
    s.assignment(cfg['site'],cfg['token'],cfg['instance'],allow_routes=True,allow_positive_routes=True,allow_route_withdrawal=True,allow_route_complete_scope=True)
    assert not inv.view(m,'branch')['scopes']


def test_metrics_are_not_certified_by_core_completeness():
    j=dict(assignment(),route_metrics=True,route_metric_resources=True)
    r=complete([V4]);r[0]['evidence']['rows'][0].update(metrics=[None,2,3,4,5],metric_states=['not_returned']+['observed']*4)
    r[0]['detail']=q.encode_tables('partial_coverage',{'route_rows':'walk_values_returned','route_metrics':'partial_columns'})
    assert site_snmp.validate_result(j,r)==r


def test_late_receipt_suppresses_marker(setup,monkeypatch):
    m,s,cfg,j=enable(setup,monkeypatch);t=time.time()+2
    monkeypatch.setattr(inv.time,'time',lambda:t+2)
    send(s,cfg,samples(j,complete([V4]),t))
    send(s,cfg,samples(j,complete(up=104),t-1,2))
    assert 'complete_observation' not in checkpoint(m)
    assert checkpoint(m)['boundary']=='late_or_conflicting_receipt'


def test_admin_view_explicit_historical_scope(console,monkeypatch):
    from netconfig.site_collectors import Sites
    from test_web_ux import _device
    m=console.m;m.settings.update(optional_site_collectors=True,optional_site_snmp=True,snmp_poll_interval=60)
    m.vault.create('fixture-only-password',iters=1000);m.unlock_vault('fixture-only-password')
    m.vault.set_secret('branch-snmp',community='fixture-community')
    _device(m,'sw','192.0.2.1',snmp_version='v2c',snmp_ref='branch-snmp')
    s=Sites(m);cfg=s.configure('branch','Branch',['sw'],'tester');cfg['instance']='b'*32
    m,s,cfg,j=enable((m,s,cfg),monkeypatch);t=time.time();send(s,cfg,samples(j,complete(),t))
    path='/site-snmp-history?site=branch&view=inventory'
    status,headers,body=console.request('GET',path,token=console.session())
    assert status==200 and headers['Cache-Control']=='no-store'
    assert 'Scoped empty MIB view: 0' in body and 'Not current routing or deletion authority' in body
    assert 'fixture-auth' not in body
    assert console.request('GET',path,token=console.session('viewer'))[0]==403
