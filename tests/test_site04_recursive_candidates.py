"""Bounded route admissions, recursive evidence and equal-prefix alternatives."""
import time
import ipaddress
from urllib.parse import urlencode
import pytest
from netconfig import historical_topology as history, site_route_evidence as route, site_roster, site_snmp_controller as site
from test_site_snmp_controller import setup,send,samples,result
from test_historical_topology import archive,identity
from test_site04_multivrf_path import scopes,mapped
from test_site04_route_history import V4
from test_site_collectors import console,setup as console_setup


def evidence(specs):
    rows=[]
    for prefix,hop,index,kind in specs:
        net=ipaddress.ip_network(prefix); address=net.network_address
        def vec(a):
            return '.'.join(map(str,a.packed))
        suffix='0.0' if not hop else f'{1 if ipaddress.ip_address(hop).version==4 else 2}.{len(ipaddress.ip_address(hop).packed)}.{vec(ipaddress.ip_address(hop))}'
        key=f'{1 if net.version==4 else 2}.{len(address.packed)}.{vec(address)}.{net.prefixlen}.2.0.0.{suffix}'
        rows.append(dict(index=key,**route.parse_index(key),ifindex=index,type=kind,protocol=2,status=1))
    return dict(context=route.CONTEXT,count_before=len(rows),count_after=len(rows),uptime_before=100,uptime_after=101,rows=rows)


def neighbor(ip,mac,idx='2'):
    return dict(ip=ip,address_family='ipv4',mac=mac,ifindex=idx,ifdescr='',neighbor_type='dynamic',state='reachable',source='ipNetToPhysicalTable')


def test_dispatch_checkpoint_remove_and_readd(setup):
    m,s,cfg=setup
    secret=dict(snmp_user='u',snmp_auth_proto='sha256',snmp_auth_pass='fixture-auth',snmp_route_contexts=scopes())
    m.vault.set_secret('branch-snmp',**secret);m.inv.upsert(name='sw',snmp_version='v3')
    def dispatch():
        return {j['route_scope']['context_name']:j for j in s.assignment(cfg['site'],cfg['token'],cfg['instance'],allow_routes=True)['jobs'] if j['target']=='routes'}
    jobs=dispatch();first=site_roster.as_of(m.db.conn,'branch',time.time())
    assert first['reason']=='route_admission' and len(first['route_admission']['sw'])==2
    dispatch(); assert site_roster.as_of(m.db.conn,'branch',time.time())['revision']==first['revision']
    blue=jobs['ctx-blue'];t=time.time()
    assert send(s,cfg,samples(blue,result('routes',mapped([V4],blue['route_scope'])),t))=={'ack':1}
    old=time.time();assert history.graph(m,'branch',old)['routes']
    secret['snmp_route_contexts']=[scopes()[0]];m.vault.set_secret('branch-snmp',**secret);dispatch()
    assert not history.graph(m,'branch',time.time())['routes']
    assert history.graph(m,'branch',old)['routes']
    secret['snmp_route_contexts']=scopes();m.vault.set_secret('branch-snmp',**secret);dispatch()
    g=history.graph(m,'branch',time.time());assert not g['routes']
    assert g['nodes'][0]['route_views'][0]['state']=='outside_route_admission'
    assert 'fixture-auth' not in str(site_roster.as_of(m.db.conn,'branch',time.time()))


@pytest.mark.parametrize('mode',['resolved','conflict','future','loop','ifindex_conflict'])
def test_recursive_and_interface_identity(setup,mode):
    m,s,cfg=setup;t=time.time()-20;mac='02:00:00:00:00:02'
    archive(m,cfg,1,'b','interfaces',t+4 if mode=='future' else t,[dict(ifindex='7',phys=mac,uptime_ticks=100)])
    if mode=='conflict':
        archive(m,cfg,7,'c','identity',t,identity(mac,'c'))
    archive(m,cfg,2,'a','ip_neighbors',t+1,[neighbor('192.0.2.1',mac)])
    specs=[('203.0.113.0/24','198.51.100.1',9 if mode=='ifindex_conflict' else 0,4),('198.51.100.0/24','198.51.100.1' if mode=='loop' else '192.0.2.1',2,4),('192.0.2.0/24','',2,3)]
    archive(m,cfg,3,'a','routes',t+2,evidence(specs))
    archive(m,cfg,4,'b','routes',t+2,evidence([('203.0.113.0/24','',7,3)]))
    g=history.graph(m,'branch',t+5);r=next(r for r in g['routes'] if r['device']=='a' and r['destination_prefix']=='203.0.113.0/24')
    p=route.historical_path(g,'a','203.0.113.5')
    if mode=='resolved':
        assert p['state']=='connected_route_observed' and r['next_device']=='b'
        assert len(r['recursive_resolution']['chain'])==2
    else:
        assert p['state']=='next_hop_unresolved' and not r['next_device']
        assert r['recursive_resolution']['state']=={'conflict':'conflicting','future':'neighbor_identity_unresolved','loop':'recursive_loop_or_budget','ifindex_conflict':'recursive_unsupported_or_interface_conflict'}[mode]


def test_equal_prefix_candidates_not_ecmp(setup):
    m,s,cfg=setup;t=time.time()-20
    archive(m,cfg,1,'a','routes',t,evidence([('203.0.113.0/24','192.0.2.1',1,4),('203.0.113.0/24','192.0.2.2',1,4)]))
    p=route.historical_path(history.graph(m,'branch',t+1),'a','203.0.113.1')
    assert p['state']=='ambiguous_equal_prefix' and len(p['candidate_paths'])==2
    assert p['candidate_coverage']=='enumerated_observed_prefix_alternatives_not_ecmp_proof'
    assert {x['hops'][0]['route']['next_hop'] for x in p['candidate_paths']}=={'192.0.2.1','192.0.2.2'}


def test_path_budget_refuses_partial_result(setup):
    m,s,cfg=setup;t=time.time()-20
    archive(m,cfg,1,'a','routes',t,evidence([('203.0.113.0/24',f'192.0.2.{i}',1,4) for i in range(1,34)]))
    p=route.historical_path(history.graph(m,'branch',t+1),'a','203.0.113.1')
    assert p['candidate_coverage']=='budget_exceeded' and not p['candidate_paths']


def test_candidate_http(console):
    _,cfg=console_setup(console);m=console.m;m.settings['optional_site_snmp']=True;t=time.time()-10
    archive(m,cfg,1,'a','routes',t,evidence([('203.0.113.0/24','192.0.2.1',1,4),('203.0.113.0/24','192.0.2.2',1,4)]))
    q=urlencode(dict(site='branch',view='graph',as_of=t+1,source='a',destination='203.0.113.1'))
    status,_,body=console.request('GET','/site-snmp-history?'+q,token=console.session())
    assert status==200 and 'Candidate 1' in body and 'Candidate 2' in body and 'not proven ECMP' in body


def test_recursive_equal_prefix_branches(setup):
    m,s,cfg=setup;t=time.time()-20
    for i,device in enumerate(['b','c'],2):
        mac=f'02:00:00:00:00:{i:02x}'
        archive(m,cfg,i,device,'interfaces',t,[dict(ifindex='7',phys=mac,uptime_ticks=100)])
        archive(m,cfg,i+10,device,'routes',t+2,evidence([('203.0.113.0/24','',7,3)]))
    archive(m,cfg,5,'a','ip_neighbors',t+1,[neighbor('192.0.2.2','02:00:00:00:00:02'),neighbor('192.0.2.3','02:00:00:00:00:03')])
    archive(m,cfg,6,'a','routes',t+2,evidence([('203.0.113.0/24','198.51.100.1',0,4),('198.51.100.0/24','192.0.2.2',2,4),('198.51.100.0/24','192.0.2.3',2,4),('192.0.2.0/24','',2,3)]))
    p=route.historical_path(history.graph(m,'branch',t+3),'a','203.0.113.5')
    assert p['state']=='next_hop_unresolved'
    assert len(p['candidate_paths'])==2
    assert {x['hops'][-1]['device'] for x in p['candidate_paths']}=={'b','c'}
    assert all(x['state']=='connected_route_observed' for x in p['candidate_paths'])
    assert all(x['hops'][0]['route']['next_identity']['remote_ifindex']=='7' for x in p['candidate_paths'])


def test_encrypted_vault_config_lifecycle(tmp_path,monkeypatch):
    from netconfig.vault import Vault
    import netconfig.vault as vault_module
    v=Vault(str(tmp_path/'vault'));v.create('fixture-password',iters=1000)
    v.set_secret('route',snmp_route_contexts=scopes(),snmp_auth_pass='DO-NOT-HISTORY')
    v.set_secret('route',snmp_route_contexts=list(reversed(scopes())),snmp_auth_pass='OTHER-SECRET')
    assert v.route_context_history()['revision']==1
    v.set_secret('route',snmp_route_contexts=[scopes()[0]])
    v.delete_secret('route')
    v.unlock('fixture-password')
    ledger=v.route_context_history(limit=2)
    assert ledger['revision']==3 and [x['revision'] for x in ledger['events']]==[3,2]
    assert ledger['events'][0]['after']['state']=='absent' and ledger['next_before']==2
    assert v.route_context_history(before=2)['events'][0]['before']['state']=='absent'
    assert 'DO-NOT-HISTORY' not in str(ledger) and 'OTHER-SECRET' not in str(ledger)
    assert b'ctx-blue' not in (tmp_path/'vault').read_bytes()
    original=(tmp_path/'vault').read_bytes()
    with monkeypatch.context() as patch:
        def fail():
            raise OSError('injected')
        patch.setattr(v,'_flush',fail)
        with pytest.raises(OSError):
            v.set_secret('route',snmp_route_contexts=scopes())
    assert v.route_context_history()['revision']==3 and (tmp_path/'vault').read_bytes()==original
    with pytest.raises(KeyError):
        v.get_secret('route')
    monkeypatch.setattr(vault_module,'_ROUTE_HISTORY_MAX_EVENTS',2)
    v.set_secret('route',snmp_route_contexts=scopes())
    assert v.route_context_history()['evicted']==2 and len(v.route_context_history()['events'])==2


def test_vault_configuration_history_http(console):
    _,cfg=console_setup(console);m=console.m
    if not m.vault.exists():
        m.vault.create('fixture-password',iters=1000)
    m.unlock_vault('fixture-password');token=console.session()
    status,_,_=console.request('POST','/vault-secret-save',form=dict(csrf='ux-csrf',name='vrf-history',snmp_route_context='ctx-blue',snmp_route_vrf='BLUE',snmp_auth_pass='NO-OUTPUT-PASSWORD'),token=token)
    assert status in (302,303)
    status,_,body=console.request('GET','/vault?route_history=1',token=token)
    assert status==200 and 'VRF mapping configuration history' in body and 'ctx-blue / BLUE' in body and 'NO-OUTPUT-PASSWORD' not in body


def test_known_adjacency_without_managed_identity_never_substitutes_recursive_hop(setup):
    m,s,cfg=setup;t=time.time()-20
    archive(m,cfg,1,'b','interfaces',t,[dict(ifindex='7',phys='02:00:00:00:00:02',uptime_ticks=100)])
    archive(m,cfg,2,'a','ip_neighbors',t+1,[neighbor('198.51.100.1','02:00:00:00:00:99'),neighbor('192.0.2.2','02:00:00:00:00:02')])
    archive(m,cfg,3,'a','routes',t+2,evidence([('203.0.113.0/24','198.51.100.1',2,4),('198.51.100.0/24','192.0.2.2',2,4),('192.0.2.0/24','',2,3)]))
    g=history.graph(m,'branch',t+3)
    r=next(r for r in g['routes'] if r['destination_prefix']=='203.0.113.0/24')
    assert r['next_state']=='neighbor_identity_unresolved' and not r['next_device'] and 'recursive_resolution' not in r
