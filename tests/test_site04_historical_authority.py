"""Actual SQLite retained observations; no physical forwarding qualification."""
import hashlib
import time
import pytest
from urllib.parse import urlencode
from netconfig import historical_topology as history, site_route_evidence as route
from netconfig import site04_historical_authority as authority
from test_site_snmp_controller import setup
from test_historical_topology import archive, identity, lldp
from test_site04_route_history import proof, V4
from test_site04_multivrf_path import mapped
from test_site_collectors import console, setup as console_setup

MAC='02:00:00:00:00:02'

@pytest.mark.parametrize('skew,state',[(2,'bounded_retained_receipts_not_atomic'),(61,'observation_skew_exceeded')])
def test_path_receipt_provenance(setup,skew,state):
    m,s,cfg=setup;t=time.time()-100
    archive(m,cfg,1,'b','identity',t,identity(MAC,'b'))
    neighbor=dict(ip='192.0.2.1',address_family='ipv4',mac=MAC,ifindex='1',ifdescr='',neighbor_type='dynamic',state='reachable',source='ipNetToPhysicalTable')
    archive(m,cfg,2,'a','ip_neighbors',t+1,[neighbor])
    archive(m,cfg,3,'a','routes',t+skew,proof([V4]))
    p=proof([V4]);p['rows'][0]['type']=3
    archive(m,cfg,4,'b','routes',t+skew,p)
    p=route.historical_path(history.graph(m,'branch',t+skew+1),'a','192.0.2.100')
    assert p['state']=='connected_route_observed'
    for auth in (p['authority'],p['candidate_paths'][0]['authority']):
        assert auth['state']==state and auth['observation_skew']==skew
        assert auth['hardware_fib']==auth['packet_forwarding']==auth['route_leak']==auth['ecmp_selection']=='unverified'
        assert {r['seq'] for r in auth['receipts']}=={1,2,3,4}
        for r in auth['receipts']:
            raw=m.db.conn.execute('SELECT body FROM site_snmp_history WHERE site=? AND seq=?',('branch',r['seq'])).fetchone()['body']
            assert r['sha256']==hashlib.sha256(raw.encode()).hexdigest()


def test_missing_anchors_remain_unknown():
    a=authority.path_authority([dict(device='a',route={'next_device':'b'})],{})
    assert a['state']=='receipt_coverage_incomplete' and a['packet_forwarding']=='unverified'


def test_same_receipt_cef_only(setup):
    from netconfig import site_vendor_fib as fib
    from test_site04_vendor_fib import I4, OID
    m,s,cfg=setup;t=time.time()-30
    p=mapped([V4],dict(context_name='ctx',vrf_label='BLUE'))
    p['vendor_fib']=dict(adapter=fib.ADAPTER,state='observed',sysobjectid=OID,rows=[dict(index=I4,**fib.parse_index(I4),path_type=5,ifindex=1,next_hop_hex='c0000201',recursive_vrf_hex='00')])
    archive(m,cfg,1,'a','routes',t,p)
    g=history.graph(m,'branch',t+1)
    path=route.historical_path(g,'a','192.0.2.100','ctx')
    assert len(path['authority']['cef_tuple_coobservations'])==1
    assert path['authority']['hardware_fib']=='unverified'
    g['vendor_fib_rows'][0]['receipt']=dict(g['vendor_fib_rows'][0]['receipt'],seq=99)
    assert not route.historical_path(g,'a','192.0.2.100','ctx')['authority']['cef_tuple_coobservations']


@pytest.mark.parametrize('mode,expected', [('same','same_retained_receipt'),('changed','reported_fields_changed'),('omitted','not_reobserved_at_later_cutoff'),('unknown','comparison_unknown'),('assignment','comparison_unknown'),('identity','comparison_unknown'),('future_identity','comparison_unknown'),('epoch','scope_or_epoch_changed')])
def test_cutoff_compare(setup,mode,expected):
    m,s,cfg=setup;t=time.time()-100
    archive(m,cfg,1,'a','identity',t,identity(MAC,'a'))
    archive(m,cfg,2,'a','routes',t+1,proof([V4]))
    if mode!='same':
        p=proof([V4]);p['rows'][0]['ifindex']=2
        if mode=='identity':
            archive(m,cfg,3,'a','identity',t+3,identity('02:00:00:00:00:03','a'))
        if mode=='future_identity':
            archive(m,cfg,5,'a','identity',t+6,identity(MAC,'a'))
        kwargs={'job_key':'b'*64} if mode=='assignment' else {'generation':'c'*32} if mode=='epoch' else {}
        archive(m,cfg,4,'a','routes',t+4,proof([]) if mode=='omitted' else p,status='unknown' if mode=='unknown' else 'observed',**kwargs)
    g,c=authority.compare_at(m,'branch',t+2,t+7,900)
    if mode=='epoch':
        assert c['state']==expected and not c['events']
    else:
        assert c['events'][0]['state']==expected
        assert c['authority']=='retained_observation_comparison_not_physical_lifecycle'


def test_edge_compare_and_budget(setup,monkeypatch):
    m,s,cfg=setup;t=time.time()-100
    archive(m,cfg,1,'a','identity',t,identity('02:00:00:00:00:01','a'))
    archive(m,cfg,2,'b','identity',t,identity(MAC,'old-b'))
    archive(m,cfg,3,'a','lldp',t+1,lldp())
    archive(m,cfg,4,'a','lldp',t+3,lldp('02:00:00:00:00:03','c'))
    g,c=authority.compare_at(m,'branch',t+2,t+4,900)
    assert {e['state'] for e in c['events']}=={'observed_only_at_later_cutoff','not_reobserved_at_later_cutoff'}
    monkeypatch.setattr(authority,'MAX_EVENTS',1)
    g,c=authority.compare_at(m,'branch',t+2,t+4,900)
    assert c['state']=='budget_exceeded' and not c['events']


def test_compare_http(console):
    _,cfg=console_setup(console);m=console.m;m.settings['optional_site_snmp']=True;t=time.time()-30
    archive(m,cfg,1,'a','identity',t,identity(MAC,'a'))
    archive(m,cfg,2,'a','routes',t+1,proof([V4]))
    q='/site-snmp-history?'+urlencode(dict(site='branch',view='graph',as_of=t+3,compare_as_of=t+2,source='a',destination='192.0.2.100'))
    status,headers,body=console.request('GET',q,token=console.session())
    assert status==200 and headers.get('Cache-Control')=='no-store'
    assert 'Historical observation comparison' in body and 'same_retained_receipt' in body
    assert 'Receipt authority:' in body and 'SHA-256' in body and 'packet forwarding unverified' in body
    assert console.request('GET',q,token=console.session('viewer'))[0]==403
    assert console.request('GET',q.replace(str(t+2),'nan'),token=console.session())[0]==400


def test_changed_scope_unknown(setup):
    m,s,cfg=setup;t=time.time()-30
    archive(m,cfg,1,'a','identity',t,identity(MAC,'a'))
    archive(m,cfg,2,'a','routes',t+1,mapped([V4],dict(context_name='ctx',vrf_label='OLD')))
    archive(m,cfg,3,'a','routes',t+3,mapped([V4],dict(context_name='ctx',vrf_label='NEW')))
    _,c=authority.compare_at(m,'branch',t+2,t+4,900)
    assert len(c['events'])==2 and {e['state'] for e in c['events']}=={'comparison_unknown'}


def test_stale_and_reverse_cutoff(setup):
    m,s,cfg=setup;t=time.time()-200
    archive(m,cfg,1,'a','identity',t,identity(MAC,'a'))
    archive(m,cfg,2,'a','routes',t+1,proof([V4]))
    _,c=authority.compare_at(m,'branch',t+2,t+80,60)
    assert c['events'][0]['state']=='comparison_unknown'
    with pytest.raises(ValueError):
        authority.compare_at(m,'branch',t+2,t+2,60)


def test_rt_evidence_receipt_binding(setup):
    from netconfig import site_vrf_leak as leak
    from test_site04_vrf_leak import seed, DEST
    m,s,cfg=setup;t=time.time()-30;seed(m,cfg,t)
    g=history.graph(m,'branch',t+2)
    r=g['nodes'][0]['route_views'][0]['receipt']
    row=dict(device='a',context_name='ctx-blue',receipt=r,source_native_vrf='RED',destination_native_vrf='BLUE',target_hex='0002000000000001')
    g['route_policy_matches']=[row,dict(row,receipt=dict(r,seq=999))]
    c=leak.compare(g,'a',DEST,'ctx-blue','ctx-red')
    assert c['reported_rt_policy_evidence']==[row] and c['rt_native_mapping']=='unverified'
    assert c['import_origin']==c['packet_forwarding']=='unverified'
