"""Offline report plus read-only cross-context history comparison."""
import copy
import time
from urllib.parse import urlencode
import pytest
from netconfig import site_vrf_leak as leak, historical_topology as history, site_route_evidence as route
from test_site_snmp_controller import setup
from test_historical_topology import archive
from test_site04_recursive_candidates import evidence
from test_site_collectors import console, setup as console_setup

PREFIX='192.168.2.0/24'
DEST='192.168.2.5'
HOP='10.1.2.2'
REPORT=('IP Route Table for VRF "BLUE"\n'+'\n'.join(leak.LEGEND)+'\n'+PREFIX+', ubest/mbest: 1/0\n'+f'    *via {HOP}%RED, Eth2/1, [20/130816], 00:15:00, bgp-65535, external, tag 65535,\n').encode()

def decode(raw=REPORT):
    return leak.decode(raw,prefix=PREFIX,importing_vrf='BLUE')


def test_decode():
    report=decode()
    assert report['rows'][0]['next_hop_native_vrf']=='RED'
    assert report['rows'][0]['next_hop']==HOP
    assert report['import_origin']==report['hardware_fib']==report['packet_forwarding']=='unverified'
    assert report['source_authentication']==report['observation_time']=='not_verified'
    import hashlib
    assert report['sha256']==hashlib.sha256(REPORT).hexdigest()

@pytest.mark.parametrize('old,new',[
    (b'"BLUE"',b'"RED"'),(b'%RED',b'%BLUE'),(b'%RED',b''),(b'192.168.2.0/24',b'192.168.0.0/16'),
    (b'1/0',b'2/0'),(b'1/0',b'1/1'),(b'1/0',b'33/0'),(b'10.1.2.2',b'0.0.0.0'),(b'10.1.2.2',b'224.0.0.1'),
    (b'10.1.2.2',b'010.1.2.2'),(b'20/130816',b'256/130816'),(b'20/130816',b'20/4294967296'),
    (b'00:15:00',b'00:60:00'),(b'bgp-65535',b'ospf-1'),(b'65535,',b'4294967296,'),
    (b'\n',b'\r'),(b'Eth2/1',b'\x1bEth2/1'),(b'Eth2/1',b'not an interface'),(b'\n',b'\nNexus#\n'),
])
def test_reject(old,new):
    with pytest.raises(ValueError):
        decode(REPORT.replace(old,new))


def test_duplicate_and_size():
    row=REPORT.splitlines()[-1]
    with pytest.raises(ValueError):
        decode(REPORT.replace(b'1/0',b'2/0')+row+b'\n')
    with pytest.raises(ValueError):
        decode(REPORT+b' '*leak.MAX_BYTES)
    assert decode(REPORT.replace(b'\n',b'\r\n'))['rows']==decode()['rows']


def scoped(ctx, label, specs):
    return dict(evidence(specs),**route.mapped_scope(ctx,label))


def seed(m,cfg,t,*,peer_prefix=PREFIX,peer_hop=HOP,peer_time=None,peer_type=4):
    archive(m,cfg,1,'a','routes',t,scoped('ctx-blue','operator-blue',[(PREFIX,HOP,1,4)]))
    archive(m,cfg,2,'a','routes',t+1 if peer_time is None else peer_time,scoped('ctx-red','operator-red',[(peer_prefix,peer_hop,1,peer_type)]))


def compare(g):
    return leak.compare(g,'a',DEST,'ctx-blue','ctx-red')


def correlate(g,**kw):
    return leak.correlate_report(g,REPORT,prefix=PREFIX,importing_vrf='BLUE',next_hop_vrf=kw.get('next_hop_vrf','RED'),device='a',destination=DEST,ingress_context='ctx-blue',peer_context='ctx-red')


def test_archived_comparison(setup):
    m,s,cfg=setup;t=time.time()-10;seed(m,cfg,t)
    g=history.graph(m,'branch',t+2);old=copy.deepcopy(g)
    c=compare(g)
    assert c['state']=='coobserved_prefix_not_leak_proof' and c['prefix']==PREFIX
    assert [p['context_name'] for p in c['paths']]==['ctx-blue','ctx-red']
    assert c['observation_skew']==1 and [o['seq'] for o in c['observations']]==[1,2]
    assert g==old
    r=correlate(g)
    assert r['report_correlation']=='matching_prefix_and_next_hops_untrusted_report'
    assert r['mapping_authentication']=='caller_supplied_not_verified' and r['import_origin']=='unverified'
    assert correlate(g,next_hop_vrf='OTHER')['report_correlation']=='not_corroborated'
    assert g==old

@pytest.mark.parametrize('mode,state',[('different','different_longest_prefix'),('missing','no_matching_route_in_view'),('skew','observation_skew_exceeded'),('future','view_unavailable'),('stale','view_unavailable'),('unknown','view_unavailable'),('retired','view_unavailable'),('conflict','view_unavailable')])
def test_history_refusal(setup,mode,state):
    m,s,cfg=setup;t=time.time()-200
    seed(m,cfg,t,peer_prefix={'different':'192.168.0.0/16','missing':'198.51.100.0/24'}.get(mode,PREFIX),peer_time={'skew':t+61,'future':t+150,'stale':t-2000}.get(mode,t+1))
    if mode=='unknown':
        import json
        from netconfig import site_snmp
        unknown=site_snmp.unknown('routes',job=dict(target='routes',version='v3',credential=dict(username='u',auth_proto='sha256',auth_pass='fixture-auth'),route_scope=dict(context_name='ctx-red',vrf_label='operator-red')))
        archive(m,cfg,3,'a','routes',t+2,None,status='unknown',body=json.dumps(unknown))
    if mode in {'retired','conflict'}:
        archive(m,cfg,3,'a','routes',t+2 if mode=='retired' else t+1,scoped('ctx-red','operator-red',[(PREFIX,HOP,1,4)]),disposition='retired' if mode=='retired' else 'history')
    g=history.graph(m,'branch',t+100)
    assert compare(g)['state']==state and not compare(g)['paths']

@pytest.mark.parametrize('hop,kind',[('10.1.2.3',4),(HOP,3)])
def test_report_mismatch(setup,hop,kind):
    m,s,cfg=setup;t=time.time()-10;seed(m,cfg,t,peer_hop=hop,peer_type=kind)
    assert correlate(history.graph(m,'branch',t+2))['report_correlation']=='not_corroborated'


def test_budget(setup):
    m,s,cfg=setup;t=time.time()-10;seed(m,cfg,t)
    archive(m,cfg,3,'a','routes',t+2,scoped('ctx-blue','operator-blue',[(PREFIX,f'10.1.2.{i}',1,4) for i in range(1,34)]))
    assert compare(history.graph(m,'branch',t+3))['state']=='budget_exceeded'


def test_invalid_context():
    for a,b in [('','x'),('x','x'),('x','<bad>')]:
        with pytest.raises(ValueError):
            leak.compare({},'a',DEST,a,b)


def test_http(console):
    _,cfg=console_setup(console);m=console.m;m.settings['optional_site_snmp']=True;t=time.time()-10;seed(m,cfg,t)
    q=urlencode(dict(site='branch',view='graph',as_of=t+2,source='a',destination=DEST,context='ctx-blue',peer_context='ctx-red'))
    status,_,body=console.request('GET','/site-snmp-history?'+q,token=console.session())
    assert status==200 and 'Cross-VRF historical comparison' in body and 'coobserved_prefix_not_leak_proof' in body and 'Context ctx-red' in body


def test_hypothetical_next_hop_resolution(setup):
    m,s,cfg=setup;t=time.time()-10
    seed(m,cfg,t)
    archive(m,cfg,3,'a','routes',t+2,scoped('ctx-red','operator-red',[(PREFIX,HOP,1,4),('10.1.2.0/24','',1,3)]))
    g=history.graph(m,'branch',t+3)
    c=correlate(g)
    assert c['resolution_coverage']=='hypothetical_next_hop_lookup_not_packet_path'
    leg,=c['next_hop_resolution_candidates']
    assert leg['from_context']=='ctx-blue' and leg['to_context']=='ctx-red'
    assert leg['path']['destination']==HOP and leg['path']['state']=='connected_route_observed'
    assert leg['path']['hops'][0]['route']['destination_prefix']=='10.1.2.0/24'
    assert c['packet_forwarding']=='unverified' and c['report']['observation_time']=='not_verified'
    assert c['archive_scope']['site']=='branch' and c['archive_scope']['as_of']==t+3
    assert c['explicit_native_mapping']=={'ctx-blue':'BLUE','ctx-red':'RED'}


def test_resolution_budget(setup,monkeypatch):
    m,s,cfg=setup;t=time.time()-10;seed(m,cfg,t)
    monkeypatch.setattr(leak,'MAX_RESOLUTION_HOPS',0)
    c=correlate(history.graph(m,'branch',t+2))
    assert c['resolution_coverage']=='budget_exceeded' and not c['next_hop_resolution_candidates']


def test_cli():
    import subprocess
    import sys
    import json
    p=subprocess.run([sys.executable,'-m','netconfig.site_vrf_leak','--prefix',PREFIX,'--importing-vrf','BLUE'],input=REPORT,capture_output=True,timeout=5)
    assert p.returncode==0 and json.loads(p.stdout)['source_authentication']=='not_verified'
    p=subprocess.run([sys.executable,'-m','netconfig.site_vrf_leak','--prefix',PREFIX,'--importing-vrf','RED'],input=REPORT,capture_output=True,timeout=5)
    assert p.returncode==2 and not p.stdout
