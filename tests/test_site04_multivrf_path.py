"""Multiple explicit route contexts, archive isolation and version admission."""
import json
import time
from types import SimpleNamespace
import pytest
from netconfig import site_contract as contract, site_route_evidence as route, historical_topology as history, site_snmp, site_snmp_controller as site
from test_site_snmp_controller import setup, send, samples, result, count
from test_site04_route_history import proof, V4, V6
from test_historical_topology import archive, identity
from test_site_collectors import console, setup as console_setup
from urllib.parse import urlencode


def scopes():
    return [dict(context_name='ctx-red',vrf_label='RED'),dict(context_name='ctx-blue',vrf_label='BLUE')]


def mapped(indexes,scope):
    return dict(proof(indexes),**route.mapped_scope(**scope))


def test_multiple_context_dispatch_archive_and_unknown(setup):
    m,s,cfg=setup
    secret=dict(snmp_user='u',snmp_auth_proto='sha256',snmp_auth_pass='fixture-auth',snmp_route_contexts=scopes())
    m.vault.set_secret('branch-snmp',**secret); m.inv.upsert(name='sw',snmp_version='v3')
    jobs=s.assignment(cfg['site'],cfg['token'],cfg['instance'],allow_routes=True)['jobs']
    routes={j['route_scope']['context_name']:j for j in jobs if j['target']=='routes'}
    assert set(routes)=={'ctx-blue','ctx-red'} and routes['ctx-blue']['key']!=routes['ctx-red']['key']
    assert all('route_scope' not in j for j in jobs if j['target']!='routes')
    t=time.time()-30
    blue,red=routes['ctx-blue'],routes['ctx-red']
    assert send(s,cfg,samples(blue,result('routes',mapped([V4],blue['route_scope'])),t,1))=={'ack':1}
    assert send(s,cfg,samples(red,result('routes',mapped([V6],red['route_scope'])),t,2))=={'ack':2}
    g=history.graph(m,'branch',t+1)
    assert {r['vrf_label'] for r in g['routes']}=={'RED','BLUE'}
    assert len(g['nodes'][0]['route_views'])==2
    assert send(s,cfg,samples(blue,site_snmp.unknown('routes',job=blue),t+2,3))=={'ack':3}
    g=history.graph(m,'branch',t+3)
    assert {r['vrf_label'] for r in g['routes']}=={'RED'}
    assert {v['scope']['vrf_label']:v['state'] for v in g['nodes'][0]['route_views']}=={'BLUE':'unavailable','RED':'observed'}
    assert send(s,cfg,samples(red,result('routes',mapped([],red['route_scope'])),t+4,4))=={'ack':4}
    assert not history.graph(m,'branch',t+5)['routes']
    assert count(m,'site_snmp_history')==4
    with pytest.raises(ValueError):
        site_snmp.validate_result(blue,result('routes',mapped([V6],red['route_scope'])))


@pytest.mark.parametrize('bad',[[],[{'context_name':'a','vrf_label':'x'}]*2,[{'context_name':'a','vrf_label':'x'},{'context_name':'b','vrf_label':'x'}],[{'context_name':'a','vrf_label':'x','extra':'y'}],list(range(9)),{'bad':'shape'}])
def test_invalid_contexts(bad):
    with pytest.raises(ValueError):
        route.configured_scopes({'snmp_route_contexts':bad})


def test_context_label_change_and_equal_timestamp_conflict(setup):
    m,s,cfg=setup;t=time.time()-20
    archive(m,cfg,1,'a','routes',t,mapped([V4],dict(context_name='ctx',vrf_label='OLD')))
    archive(m,cfg,2,'a','routes',t+1,mapped([V6],dict(context_name='ctx',vrf_label='NEW')))
    g=history.graph(m,'branch',t+2)
    assert [r['vrf_label'] for r in g['routes']]==['NEW']
    archive(m,cfg,3,'a','routes',t+1,mapped([],dict(context_name='ctx',vrf_label='NEW')))
    g=history.graph(m,'branch',t+2)
    assert not g['routes'] and g['nodes'][0]['route_views'][0]['state']=='conflicting'


def test_path_from_archived_neighbor_evidence(setup):
    m,s,cfg=setup;t=time.time()-20
    mac='02:00:00:00:00:02'
    archive(m,cfg,1,'b','identity',t,identity(mac,'b'))
    neighbor=dict(ip='192.0.2.1',address_family='ipv4',mac=mac,ifindex='1',ifdescr='',neighbor_type='dynamic',state='reachable',source='ipNetToPhysicalTable')
    archive(m,cfg,2,'a','ip_neighbors',t+1,[neighbor])
    archive(m,cfg,3,'a','routes',t+2,proof([V4]))
    p=proof([V4]);p['rows'][0]['type']=3
    archive(m,cfg,4,'b','routes',t+2,p)
    g=history.graph(m,'branch',t+3)
    path=route.historical_path(g,'a','192.0.2.100')
    assert [h['device'] for h in path['hops']]==['a','b']
    assert path['state']=='connected_route_observed'
    assert route.historical_path(g,'a','198.51.100.1')['state']=='no_matching_route_in_view'
    assert route.historical_path(g,'a','192.0.2.100','not-present')['state']=='missing_view'
    archive(m,cfg,5,'a','routes',t+3,mapped([V4],scopes()[0]))
    g=history.graph(m,'branch',t+4)
    path=route.historical_path(g,'a','192.0.2.100','ctx-red')
    assert path['state']=='named_vrf_next_hop_unresolved' and len(path['hops'])==1


def test_longest_prefix_and_equal_cost_ambiguity(setup):
    m,s,cfg=setup;t=time.time()-20
    # Same destination, different next hop is an unresolved equal-prefix decision.
    other=V4[:-1]+'2'
    archive(m,cfg,1,'a','routes',t,proof([V4,other]))
    g=history.graph(m,'branch',t+1)
    assert route.historical_path(g,'a','192.0.2.20')['state']=='ambiguous_equal_prefix'


def test_vault_list_and_path_http(console):
    _,cfg=console_setup(console);m=console.m;m.settings['optional_site_snmp']=True
    if not m.vault.exists():
        m.vault.create('fixture-password',iters=1000)
    m.unlock_vault('fixture-password');token=console.session()
    status,_,_=console.request('POST','/vault-secret-save',form=dict(csrf='ux-csrf',name='multi',snmp_route_contexts=json.dumps(scopes())),token=token)
    assert status in (302,303) and len(m.vault.get_secret('multi')['snmp_route_contexts'])==2
    t=time.time()-10
    archive(m,cfg,1,'remote','routes',t,mapped([V4],scopes()[0]))
    q=urlencode(dict(site='branch',view='graph',as_of=t+1,source='remote',destination='192.0.2.80',context='ctx-red'))
    status,_,body=console.request('GET','/site-snmp-history?'+q,token=token)
    assert status==200 and 'Historical L3 path candidates' in body and 'named_vrf_next_hop_unresolved' in body


def test_v1_fence_rejected_by_v2_contract(monkeypatch):
    conn=SimpleNamespace(dialect='postgres',_transaction_depth=1)
    rows=[dict(table_name=t,enabled='A',kind=62,function_name=contract.FUNCTION,body=contract.function_body(contract.PREVIOUS_CONTRACT),function_schema='nc',table_schema='nc') for t in contract.PREVIOUS_GUARDED_TABLES]
    monkeypatch.setattr(contract,'_guards',lambda c:rows)
    assert contract.fence_ready(conn,contract.PREVIOUS_CONTRACT)
    assert not contract.fence_ready(conn)
    m=SimpleNamespace(db=SimpleNamespace(conn=conn))
    monkeypatch.delenv('NETCONFIG_SITE04_DB_FENCE_UPGRADE',raising=False)
    with pytest.raises(RuntimeError,match='explicit coordinated upgrade'):
        contract.upgrade_previous_fence(m)


@pytest.mark.parametrize('case',['active','live_lock','success','broken_guard'])
def test_coordinated_guard_upgrade(monkeypatch,case):
    calls=[]; changed=[False]
    def execute(sql,args=()):
        calls.append(sql)
        if sql.startswith('SELECT node_id'):
            return SimpleNamespace(fetchall=lambda:[dict(node_id='old',state='ACTIVE' if case=='active' else 'DRAINED')])
        if sql.startswith('SELECT pg_try'):
            return SimpleNamespace(fetchone=lambda:{'locked':case!='live_lock'})
        if sql.startswith('CREATE OR REPLACE'):
            changed[0]=True
        return SimpleNamespace()
    conn=SimpleNamespace(dialect='postgres',execute=execute,_transaction_depth=1)
    m=SimpleNamespace(db=SimpleNamespace(conn=conn,_lock_key=lambda name:17),cluster_node_id='new')
    def guards(c):
        tables = contract.GUARDED_TABLES if changed[0] else contract.PREVIOUS_GUARDED_TABLES
        if case == 'broken_guard':
            tables = tables[:-1]
        return [dict(table_name=t,enabled='A',kind=62,function_name=contract.FUNCTION,
                     body=contract.function_body(contract.CONTRACT if changed[0] else contract.PREVIOUS_CONTRACT),
                     function_schema='nc',table_schema='nc') for t in tables]
    monkeypatch.setattr(contract,'_guards',guards);monkeypatch.setenv('NETCONFIG_SITE04_DB_FENCE_UPGRADE','1')
    if case=='success':
        contract.upgrade_previous_fence(m); assert changed[0] and any(s.startswith('LOCK TABLE') for s in calls)
    else:
        with pytest.raises(RuntimeError):
            contract.upgrade_previous_fence(m)
        assert not changed[0]


def test_retired_route_scope_does_not_hide_other_context(setup):
    m,s,cfg=setup;t=time.time()-20
    archive(m,cfg,1,'a','routes',t,mapped([V4],scopes()[0]))
    archive(m,cfg,2,'a','routes',t+1,mapped([V6],scopes()[1]),disposition='retired')
    g=history.graph(m,'branch',t+2)
    assert g['state']=='available' and [r['vrf_label'] for r in g['routes']]==['RED']
    assert {v['scope']['vrf_label']:v['state'] for v in g['nodes'][0]['route_views']}=={'BLUE':'retired','RED':'observed'}


def test_pg_route_dispatch_requires_new_guard_and_compatible_controller(setup,monkeypatch):
    m,s,cfg=setup; s.assignment(cfg['site'],cfg['token'],cfg['instance'])
    dev=m.inv.get('sw');state=dict(m.db.conn.execute('SELECT * FROM site_collectors WHERE site=?',('branch',)).fetchone())
    m.db.dialect='postgres'
    monkeypatch.setattr(site,'feature_enabled',lambda *a:True)
    monkeypatch.setattr(site,'is_authority',lambda *a:True)
    monkeypatch.setattr(contract,'compatible',lambda *a,**kw:True)
    monkeypatch.setattr(contract,'fence_ready',lambda *a:False)
    try:
        assert not any(j['target']=='routes' for j in site.credential_jobs(m,dev,state))
        monkeypatch.setattr(contract,'fence_ready',lambda *a:True)
        assert any(j['target']=='routes' for j in site.credential_jobs(m,dev,state))
        monkeypatch.setattr(contract,'compatible',lambda *a,**kw:False)
        assert not any(j['target']=='routes' for j in site.credential_jobs(m,dev,state))
    finally:
        m.db.dialect='sqlite'


def test_longest_prefix_prefers_specific_and_rejects_unknown_view(setup):
    m,s,cfg=setup;t=time.time()-20
    default='1.4.0.0.0.0.0.2.0.0.1.4.192.0.2.1'
    p=proof([V4,default]);p['rows'][1]['type']=4
    archive(m,cfg,1,'a','routes',t,p)
    g=history.graph(m,'branch',t+1)
    assert route.historical_path(g,'a','192.0.2.10')['hops'][0]['route']['destination_prefix']=='192.0.2.0/24'
    assert route.historical_path(g,'a','198.51.100.1')['hops'][0]['route']['destination_prefix']=='0.0.0.0/0'
    archive(m,cfg,2,'a','routes',t+2,None,status='unknown')
    assert route.historical_path(history.graph(m,'branch',t+3),'a','192.0.2.10')['state']=='unavailable'


def test_scoped_neighbor_assignment_worker_and_archive(setup,monkeypatch):
    m,s,cfg=setup
    m.vault.set_secret('branch-snmp',snmp_user='u',snmp_auth_proto='sha256',snmp_auth_pass='fixture-auth',snmp_route_contexts=scopes())
    m.inv.upsert(name='sw',snmp_version='v3')
    args=(cfg['site'],cfg['token'],cfg['instance'])
    assert not any(j['target']=='route_neighbors' for j in s.assignment(*args,allow_routes=True)['jobs'])
    jobs=s.assignment(*args,allow_routes=True,allow_route_neighbors=True)['jobs']
    j=next(j for j in jobs if j['target']=='route_neighbors' and j['route_scope']['context_name']=='ctx-blue')
    neighbor=dict(ip='192.0.2.1',address_family='ipv4',mac='02:00:00:00:00:02',ifindex='1',ifdescr='',neighbor_type='dynamic',state='reachable',source='ipNetToPhysicalTable')
    def poll(host,**kwargs):
        assert kwargs['v3'].context_name==b'ctx-blue'
        return [neighbor]
    monkeypatch.setattr('netconfig.snmp.poll_ip_neighbors',poll)
    r=site_snmp.collect(j)
    assert r[0]['status']=='observed' and r[0]['evidence']['scope']['vrf_label']=='BLUE'
    t=time.time()-10
    assert send(s,cfg,samples(j,r,t))=={'ack':1}
    assert count(m,'site_snmp_history')==1 and count(m,'site_snmp_projection')==0
    assert not m.db.get_ip_neighbors('sw')
    bad=json.loads(json.dumps(r));bad[0]['evidence']['scope']['context_name']='ctx-red'
    with pytest.raises(ValueError):
        site_snmp.validate_result(j,bad)
    monkeypatch.setattr('netconfig.snmp.poll_ip_neighbors',lambda *a,**kw:[])
    assert site_snmp.collect(j)==site_snmp.unknown('route_neighbors',job=j,reason='empty_unproven',unreturned=True)


def test_named_vrf_path_uses_scoped_not_default_neighbor(setup):
    m,s,cfg=setup;t=time.time()-20
    mac='02:00:00:00:00:02'
    neighbor=dict(ip='192.0.2.1',address_family='ipv4',mac=mac,ifindex='1',ifdescr='',neighbor_type='dynamic',state='reachable',source='ipNetToPhysicalTable')
    a=dict(context_name='ctx-a',vrf_label='BLUE');b=dict(context_name='ctx-b',vrf_label='BLUE')
    archive(m,cfg,1,'b','identity',t,identity(mac,'b'))
    archive(m,cfg,2,'a','ip_neighbors',t+1,[neighbor])
    archive(m,cfg,3,'a','routes',t+2,mapped([V4],a))
    p=mapped([V4],b);p['rows'][0]['type']=3
    archive(m,cfg,4,'b','routes',t+2,p)
    assert route.historical_path(history.graph(m,'branch',t+3),'a','192.0.2.80','ctx-a')['state']=='named_vrf_next_hop_unresolved'
    archive(m,cfg,5,'a','route_neighbors',t+1,dict(scope=route.mapped_scope(**a),rows=[neighbor]))
    g=history.graph(m,'branch',t+3)
    path=route.historical_path(g,'a','192.0.2.80','ctx-a')
    assert path['state']=='connected_route_observed' and [h['device'] for h in path['hops']]==['a','b']
    assert path['hops'][1]['route']['context_name']=='ctx-b'
    unknown=site_snmp.unknown('route_neighbors',job=dict(target='route_neighbors',version='v3',credential=dict(username='u',auth_proto='sha256',auth_pass='fixture-auth'),route_scope=a))
    archive(m,cfg,6,'a','route_neighbors',t+3,None,status='unknown',body=json.dumps(unknown))
    assert route.historical_path(history.graph(m,'branch',t+4),'a','192.0.2.80','ctx-a')['state']=='named_vrf_next_hop_unresolved'
