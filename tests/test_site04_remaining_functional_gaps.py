"""Bounded optional routing diagnostics: no new hardware/forwarding authority."""
import copy
import time
import pytest
from netconfig import site_snmp as site, snmp, site_snmp_quality as q
from netconfig import site_vendor_fib as cef, site_fib_resources as fib
from netconfig import site_route_policy as policy, site_route_evidence as route
from netconfig import historical_topology as history
from test_site_snmp import job
from test_site04_multivrf_path import scopes
from test_site04_vendor_fib import fixture_walk, configure
from test_site04_fib_resources import fixtures, resource_job
from test_site04_metric_policy import fake_walk
from test_site04_route_history import V4
from test_site_snmp_controller import setup, assignment, send, samples


def cef_job(**kw):
    return job('routes', version='v3', credential=dict(username='u', auth_proto='sha256', auth_pass='fixture-auth'), route_scope=scopes()[0], route_fib=True, **kw)


def fail_walk(monkeypatch, base, error):
    old = snmp.walk_subtree
    def walk(host, root, **kw):
        if root.startswith(base+'.'):
            raise error('fixture-sensitive-string')
        return old(host, root, **kw)
    monkeypatch.setattr(snmp, 'walk_subtree', walk)


@pytest.mark.parametrize('adapter,error,reason', [
    (cef.ADAPTER, TimeoutError, 'timeout'),
    (cef.ADAPTER, snmp.SNMPAccessError, 'reported_access_denied'),
    (cef.ADAPTER, snmp.SNMPNoResponse, 'no_response'),
    (fib.CISCO, TimeoutError, 'timeout'),
    (fib.ARISTA_FIB, TimeoutError, 'timeout'),
    (fib.ARISTA_HW, TimeoutError, 'timeout'),
    ('route_targets', TimeoutError, 'timeout'),
    ('route_targets', snmp.SNMPAccessError, 'reported_access_denied'),
    ('route_targets', snmp.SNMPNoResponse, 'no_response'),
])
def test_optional_failure_retains_independent_rib(monkeypatch, adapter, error, reason):
    if adapter == cef.ADAPTER:
        fixture_walk(monkeypatch); j=cef_job(); base=cef.BASE; name='cisco_cef'
    elif adapter == 'route_targets':
        fake_walk(monkeypatch, [V4]); j=cef_job(route_metrics=True); j.pop('route_fib'); base=policy.BASE; name=adapter
    else:
        v='cisco' if adapter==fib.CISCO else 'arista'
        fixtures(monkeypatch,v); j=resource_job(v); base=fib.TABLES[adapter][0]; name=adapter
    fail_walk(monkeypatch,base,error)
    r=site.collect(j)[0]
    assert r['status']=='observed' and len(r['evidence']['rows'])==1
    assert q.decode(r['detail'])['tables'][name]==reason
    assert 'fixture-sensitive-string' not in str(r)
    assert site.validate_result(j,[r])==[r]
    if adapter in (fib.ARISTA_HW,fib.ARISTA_FIB):
        states={t['adapter']:t['state'] for t in r['evidence']['fib_resources']['tables']}
        assert states[adapter]=='unavailable' and states[fib.ARISTA_HW if adapter==fib.ARISTA_FIB else fib.ARISTA_FIB]=='observed'


@pytest.mark.parametrize('adapter,kind', [('cisco_cef','positive'),('cisco_cef','unavailable'),(fib.ARISTA_HW,'positive'),(fib.ARISTA_HW,'unavailable'),('route_targets','absent')])
def test_explicit_adapter_coverage_cannot_contradict_evidence(monkeypatch, adapter, kind):
    if adapter=='cisco_cef':
        fixture_walk(monkeypatch,issue='empty' if kind=='unavailable' else None); j=cef_job()
    elif adapter=='route_targets':
        fake_walk(monkeypatch,[V4]); j=cef_job(route_metrics=True); j.pop('route_fib')
    else:
        fixtures(monkeypatch,issue='empty' if kind=='unavailable' else None); j=resource_job()
    row=site.collect(j)[0]
    assert row['status']=='observed'
    if kind=='absent':
        row['evidence'].pop('route_targets')
    # Keep a nonpositive table state so the report remains valid partial syntax.
    row['detail']=q.encode_tables('partial_coverage',{'route_rows':'partial_columns',adapter:'timeout' if kind=='positive' else 'walk_values_returned'})
    with pytest.raises(ValueError, match='Optional route coverage'):
        site.validate_result(j,[row])
    with pytest.raises(ValueError, match='Optional route coverage'):
        route.archived_scope([row])
    assert q.archived_coverage(row,'routes')=={}


@pytest.mark.parametrize('category,table,index',[('identity','entity_physical','1'),('vendor','vendor_root_01',None)])
def test_archived_positive_gap_coverage_matches_live_scope(category,table,index):
    tables={table:'invalid_or_incomplete'}
    detail=q.encode_resources('missing_identity',tables,[[table,index,'missing_identity']],False) if index else q.encode_tables('missing_identity',tables)
    r=dict(target=category,status='observed',positive_only=True,detail=detail)
    assert q.archived_coverage(r,category)==tables
    if index:
        assert q.archived_resources(r,category)['entries']==[[table,index,'missing_identity']]
    assert q.archived_coverage(dict(r,positive_only=False),category)=={}


def test_archived_missing_identity_without_critical_gap_refused():
    detail=q.encode_resources('missing_identity',{'if_table':'partial_columns'},[['if_table','1','missing_identity']],False)
    r=dict(target='interfaces',status='observed',positive_only=True,detail=detail)
    assert q.archived_coverage(r,'interfaces')=={}
    assert q.archived_resources(r,'interfaces')=={}


def test_optional_failure_still_requires_final_count_bracket(monkeypatch):
    fixture_walk(monkeypatch); fail_walk(monkeypatch,cef.BASE,TimeoutError)
    old=snmp.get_oids; calls=0
    def get(host,oids,**kw):
        nonlocal calls
        if oids==[route.COUNT,snmp.SYS['sysUpTime']]:
            calls+=1
            if calls==2:
                return [(oids[0],2),(oids[1],100)]
        return old(host,oids,**kw)
    monkeypatch.setattr(snmp,'get_oids',get)
    r=site.collect(cef_job())[0]
    assert r['status']=='unknown' and q.decode(r['detail'])['reason']=='unstable_snapshot'
    assert 'evidence' not in r


def test_actual_controller_archive_keeps_rib_but_not_failed_cef(setup,monkeypatch):
    m,s,cfg=setup;configure(m)
    monkeypatch.setenv('NETCONFIG_SITE04_VENDOR_FIB','1')
    j=assignment(s,cfg,allow_routes=True,allow_route_fib=True)['routes']
    fixture_walk(monkeypatch); t=time.time()-5
    good=site.collect(j); assert send(s,cfg,samples(j,good,t))=={'ack':1}
    assert history.graph(m,'branch',t+0.1)['vendor_fib_rows']
    fail_walk(monkeypatch,cef.BASE,TimeoutError)
    r=site.collect(j); assert send(s,cfg,samples(j,r,t+1,2))=={'ack':2}
    g=history.graph(m,'branch',t+2)
    assert g['routes'] and g['routes'][0]['hardware_fib']=='unverified' and not g['vendor_fib_rows']
    assert g['nodes'][0]['route_views'][0]['table_coverage']['cisco_cef']=='timeout'
    assert history.graph(m,'branch',t+0.1)['vendor_fib_rows']


@pytest.mark.parametrize('mode,expected,count',[
    ('match','exact_tuple_coobserved_not_forwarding_proof',1),
    ('different_ifindex','no_matching_tuple_in_returned_rib_rows',0),
    ('different_prefix','no_matching_tuple_in_returned_rib_rows',0),
    ('zero_hop','tuple_not_comparable',None),
    ('zero_ifindex','tuple_not_comparable',None),
    ('duplicate_rib_tuple','ambiguous_reported_rib_tuple',2),
])
def test_same_receipt_tuple_only(monkeypatch,mode,expected,count):
    fixture_walk(monkeypatch); row=site.collect(cef_job())[0]; p=row['evidence']; c=p['vendor_fib']['rows'][0]
    c['ifindex']=1  # actual fixture RIB uses ifIndex 1
    if mode=='different_ifindex':
        c['ifindex']=2
    if mode=='different_prefix':
        c['index']=c['index'].replace('192.0.2.0.24','192.0.2.0.25'); c.update(cef.parse_index(c['index']))
    if mode=='zero_hop':
        c['next_hop_hex']='00000000'
    if mode=='zero_ifindex':
        c['ifindex']=0
    if mode=='duplicate_rib_tuple':
        r=copy.deepcopy(p['rows'][0]);r['index']=r['index'].replace('.24.2.0.0.','.24.2.0.1.');r.update(route.parse_index(r['index']));p['rows'].append(r);p.update(count_before=2,count_after=2)
    result=cef.rib_tuple_coobservations(p)[c['index']]
    assert result['state']==expected and result['matching_rib_rows']==count
    assert bool(result['rib_index'])==(count==1)
    assert 'hardware_installed' not in result


def test_conflicting_optional_vendor_identities_preserve_rib(monkeypatch):
    fixtures(monkeypatch,'cisco'); old=snmp.get_oids; count=0
    def get(host,oids,**kw):
        nonlocal count
        if oids==[snmp.SYS['sysObjectID']]:
            count+=1
            if count==2:
                return [(oids[0],'.1.3.6.1.4.1.9.1.9999')]
        return old(host,oids,**kw)
    monkeypatch.setattr(snmp,'get_oids',get)
    j=cef_job(route_fib_resources='cisco'); r=site.collect(j)[0]
    assert r['status']=='observed' and len(r['evidence']['rows'])==1
    assert r['evidence']['vendor_fib']['state']=='unavailable'
    assert r['evidence']['fib_resources']['tables'][0]['state']=='unavailable'
    d=q.decode(r['detail'])['tables'];assert d['cisco_cef']==d[fib.CISCO]=='unstable_snapshot'
    assert site.validate_result(j,[r])==[r]


def test_conflicting_optional_vendor_identities_refused_on_receipt(monkeypatch):
    fixtures(monkeypatch,'cisco'); j=cef_job(route_fib_resources='cisco'); r=site.collect(j)[0]
    assert r['status']=='observed' and r['evidence']['vendor_fib']['state']=='observed'
    r['evidence']['fib_resources']['sysobjectid']='.1.3.6.1.4.1.9.1.9999'
    with pytest.raises(ValueError,match='Conflicting optional FIB identities'):
        site.validate_result(j,[r])
    with pytest.raises(ValueError,match='Conflicting optional FIB identities'):
        route.archived_scope([r])


def test_actual_archive_tuple_comparison_is_observation_local(setup,monkeypatch):
    m,s,cfg=setup;configure(m);monkeypatch.setenv('NETCONFIG_SITE04_VENDOR_FIB','1')
    j=assignment(s,cfg,allow_routes=True,allow_route_fib=True)['routes'];fixture_walk(monkeypatch)
    r=site.collect(j);r[0]['evidence']['vendor_fib']['rows'][0]['ifindex']=1
    t=time.time()-5; assert send(s,cfg,samples(j,r,t))=={'ack':1}
    g=history.graph(m,'branch',t+0.1)
    assert g['vendor_fib_rows'][0]['rib_coobservation']['state']=='exact_tuple_coobserved_not_forwarding_proof'
    assert g['routes'][0]['hardware_fib']=='unverified'
    assert 'rib_coobservation' not in g['routes'][0]
    # The next receipt carries a different RIB next hop; it cannot borrow a match from history.
    r[0]['evidence']['rows'][0]['index']=V4[:-1]+'2';r[0]['evidence']['rows'][0].update(route.parse_index(V4[:-1]+'2'))
    assert send(s,cfg,samples(j,r,t+1,2))=={'ack':2}
    assert history.graph(m,'branch',t+2)['vendor_fib_rows'][0]['rib_coobservation']['state']=='no_matching_tuple_in_returned_rib_rows'


def test_ipv6_exact_tuple_and_raw_recursive_vrf_preserved(monkeypatch):
    fixture_walk(monkeypatch); p=site.collect(cef_job())[0]['evidence']
    from test_site04_route_history import V6
    from test_site04_vendor_fib import I6
    import ipaddress
    idx=V6.rsplit('.0.0',1)[0]+'.2.16.'+'.'.join(str(x) for x in ipaddress.ip_address('2001:db8::1').packed)
    # Replace the original no-next-hop type/length pair in the V6 index.
    assert route.parse_index(idx)['next_hop']=='2001:db8::1'
    p['rows']=[dict(index=idx,**route.parse_index(idx),ifindex=1,type=4,protocol=2,status=1)]
    c=p['vendor_fib']['rows'][0]
    c.update(index=I6,**cef.parse_index(I6),ifindex=1,next_hop_hex=ipaddress.ip_address('2001:db8::1').packed.hex(),recursive_vrf_hex='524544')
    assert cef.rib_tuple_coobservations(p)[I6]['state']=='exact_tuple_coobserved_not_forwarding_proof'
    assert c['recursive_vrf_hex']=='524544'


def test_positive_route_report_no_new_path_authority(setup,monkeypatch):
    m,s,cfg=setup;configure(m);monkeypatch.setenv('NETCONFIG_SITE04_VENDOR_FIB','1');monkeypatch.setenv('NETCONFIG_SITE04_POSITIVE_ROUTE_RESOURCES','1')
    j=assignment(s,cfg,allow_routes=True,allow_route_fib=True,allow_positive_routes=True)['routes'];fixture_walk(monkeypatch)
    r=site.collect(j);assert r[0]['positive_only'] is True
    r[0]['evidence']['vendor_fib']['rows'][0]['ifindex']=1
    t=time.time();assert send(s,cfg,samples(j,r,t))=={'ack':1}
    g=history.graph(m,'branch',time.time())
    assert not g['routes'] and g['vendor_fib_rows'][0]['rib_coobservation']['matching_rib_rows']==1
    assert route.historical_path(g,'sw','192.0.2.10','ctx-red')['state']=='positive_only'


from test_site_collectors import console, setup as console_setup
from test_historical_topology import archive
from urllib.parse import urlencode


def test_actual_history_ui_labels_tuple_as_unverified(console,monkeypatch):
    _,cfg=console_setup(console);m=console.m;m.settings['optional_site_snmp']=True
    fixture_walk(monkeypatch);p=site.collect(cef_job())[0]['evidence'];p['vendor_fib']['rows'][0]['ifindex']=1
    t=time.time()-5;archive(m,cfg,1,'a','routes',t,p)
    status,_,body=console.request('GET','/site-snmp-history?'+urlencode(dict(site='branch',view='graph',as_of=t+1)),token=console.session())
    assert status==200 and 'exact_tuple_coobserved_not_forwarding_proof' in body
    assert 'ASIC installation, actual ECMP and traffic forwarding are unverified' in body
    assert 'fixture-auth' not in body
