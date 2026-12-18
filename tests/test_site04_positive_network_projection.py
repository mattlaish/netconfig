"""Negotiated SITE-04 positive network rows, end-to-end SQLite evidence tests.

All network traffic is a synthetic SNMP GETNEXT or subtree fixture. The
controller, assignment, spool envelope, transaction and history are real code.
"""
import copy
import ipaddress
import json
import time

import pytest

from netconfig import historical_topology, site_snmp as site, site_snmp_controller as controller, site_snmp_quality as q, snmp, topology
from netconfig.site04_positive_network import inet_index_matches
from netconfig.web_evidence import endpoints_csv
from test_site_snmp import job
from test_site_snmp_controller import setup, assignment, send, samples, result
from test_site04_row_coverage import FDB_PORT, FDB_STATUS, VLAN, BP, LEGACY_PORT

CATEGORIES = ('ip_neighbors','vlan_fdb','lldp','cdp')
IPBASE = '.1.3.6.1.2.1.4.35.1.'
LEGACYIP = '.1.3.6.1.2.1.4.22.1.'


def configure(setup, monkeypatch):
    m,s,cfg=setup
    old=assignment(s,cfg)
    assert all('positive_network_resources' not in j for j in old.values())
    monkeypatch.setenv('NETCONFIG_SITE04_POSITIVE_NETWORK_RESOURCES','1')
    jobs=assignment(s,cfg)
    assert all(jobs[k]['positive_network_resources'] is True and jobs[k]['key'] != old[k]['key'] for k in CATEGORIES)
    assert jobs['interfaces']==old['interfaces'] and jobs['identity']==old['identity']
    return m,s,cfg,jobs,time.time()-25


def getnext(monkeypatch, values):
    def order(oid):
        return tuple(map(int,oid.lstrip('.').split('.')))
    pairs=sorted(values,key=lambda p:order(p[0]))
    def next_rows(host,community,oids,*a):
        return [next(((oid,v) for oid,v in pairs if order(oid)>order(cur)),(cur,None)) for cur in oids]
    monkeypatch.setattr(snmp,'getnext_v2c',next_rows)


def ip_wire(monkeypatch, entries, *, legacy=False):
    """(ifindex, address, MAC bytes, valid); invalid row has conflicting address."""
    values=[]
    for idx,address,mac,valid in entries:
        ip=ipaddress.ip_address(address)
        parts=[str(idx)] if legacy else [str(idx),str(1 if ip.version==4 else 2),str(len(ip.packed))]
        tail='.'.join(parts+[str(x) for x in ip.packed])
        wrong=ipaddress.ip_address('192.0.2.99').packed if not valid else ip.packed
        columns={2:mac,3:wrong} if legacy else {2:1 if ip.version==4 else 2,3:wrong,4:mac,6:3,7:1}
        for c,v in columns.items():
            values.append(((LEGACYIP if legacy else IPBASE)+str(c)+'.'+tail,v))
    getnext(monkeypatch,values)


def fdb_wire(monkeypatch, entries, *, legacy=False, shared=False, conflict=False):
    """(fdb ID, MAC suffix, port, valid mapping); rows have independent joins."""
    values=[]
    for fid,mac,port,valid in entries:
        tail='.'.join(str(x) for x in mac)
        if legacy:
            values.append((LEGACY_PORT+'.'+tail,port))
        else:
            suffix=str(fid)+'.'+tail
            values.extend([(FDB_PORT+'.'+suffix,port),(FDB_STATUS+'.'+suffix,3)])
            if valid:
                values.append((VLAN+'.0.'+str(fid),fid))
        if valid and port:
            values.append((BP+'.'+str(port),port+100))
    if shared:
        values.append((VLAN+'.0.400',entries[0][0]))
    if conflict:
        values.append((VLAN+'.1.'+str(entries[0][0]),999))
    getnext(monkeypatch,list(dict(values).items()))


def links_wire(monkeypatch, category, entries):
    remote=[]
    base=topology.LLDP_REM_BASE if category=='lldp' else topology.CDP_CACHE_BASE
    for port,name,valid in entries:
        if category=='lldp':
            idx=f'.0.{port}.1'
            remote.append((topology.LLDP_COLUMNS['port_id']+idx,'Gi1'))
            if valid:
                remote.append((topology.LLDP_COLUMNS['sys_name']+idx,name))
        else:
            idx=f'.{port}.1'
            remote.append((base+'.7'+idx,'Gi1'))
            if valid:
                remote.append((base+'.6'+idx,name))
    monkeypatch.setattr(snmp,'walk_subtree',lambda h,r,**k:remote if r==base else [])


def observations(m,category):
    if category=='ip_neighbors':
        return m.db.get_ip_neighbors('sw')
    if category=='vlan_fdb':
        return m.db.get_vlan_fdb('sw')
    return [r for r in m.db.get_neighbors('sw') if r['protocol']==category]


def fixture(monkeypatch,category,*,partial=False,hidden=False):
    if category=='ip_neighbors':
        entries=[(1,'192.0.2.10',b'\x02\x00\x00\x00\x00\x01',True),(2,'192.0.2.20',b'\x02\x00\x00\x00\x00\x02',not partial)]
        ip_wire(monkeypatch,entries[:1] if hidden else entries)
    elif category=='vlan_fdb':
        entries=[(10,(2,0,0,0,0,1),1,True),(20,(2,0,0,0,0,2),2,not partial)]
        fdb_wire(monkeypatch,entries[:1] if hidden else entries)
    else:
        entries=[(1,'central',True),(2,'other',not partial)]
        links_wire(monkeypatch,category,entries[:1] if hidden else entries)


@pytest.mark.parametrize('category',CATEGORIES)
@pytest.mark.parametrize('hidden',[False,True])
def test_project_valid_siblings_and_retain_unknown(setup,monkeypatch,category,hidden):
    m,s,cfg,jobs,t=configure(setup,monkeypatch);j=jobs[category]
    fixture(monkeypatch,category)
    first=site.collect(j)
    assert first[0]['status']=='observed' and first[0]['positive_only'] is True,first
    assert send(s,cfg,samples(j,first,t,1))=={'ack':1}
    before=observations(m,category);assert len(before)==2
    fixture(monkeypatch,category,partial=True,hidden=hidden)
    next_result=site.collect(j)
    assert next_result[0]['status']=='observed' and next_result[0]['positive_only'] is True,next_result
    if not hidden:
        assert q.decode(next_result[0]['detail'])['reason']=='missing_identity',next_result
    assert send(s,cfg,samples(j,next_result,t+2,2))=={'ack':2}
    after=observations(m,category);assert len(after)==2
    old=[r for r in after if r['ts']==t];assert len(old)==1 and old[0] in before
    current=controller.current_topology_rows(m,after,category)
    assert len(current)==1 and current[0]['ts']==t+2
    if category=='ip_neighbors':
        assert len(m.current_arp('sw'))==1 and len(m.db.get_arp('sw'))==2
    if category=='vlan_fdb':
        assert len(m.mac_endpoint_context('sw')[0])==1 and len(m.db.get_mac_table('sw'))==2
    if category in ('lldp','cdp'):
        assert len(m.topology('sw'))==1
    d=controller.topology_history_detail(m,'branch',cfg['generation'],2)
    assert d['coverage_scope']=='positive_resources_only'
    if not hidden:
        assert d['resource_coverage']['entries']
    obs=next(n['observations'][category] for n in historical_topology.graph(m,'branch',t+3)['nodes'] if n['device']=='sw')
    assert obs['state']=='observed' and obs['count']==1 and obs['count_scope']=='returned_validated_resources'
    if category in ('lldp','cdp'):
        assert next(a for a in controller.historical_adjacency(m,d) if a['category']==category)['coverage_scope']=='positive_resources_only'
    # A late result cannot refresh the omitted current row.
    assert send(s,cfg,samples(j,first,t-600,3))=={'ack':3}
    assert observations(m,category)==after
    m.settings['optional_site_snmp']=False
    assert controller.current_topology_rows(m,after,category)==[]
    assert controller.observation_source(m,{'name':'sw'},category,t) is None


@pytest.mark.parametrize('category',CATEGORIES)
def test_explicit_mode_and_failed_diagnostics(setup,monkeypatch,category):
    m,s,cfg,jobs,t=configure(setup,monkeypatch);j=jobs[category]
    fixture(monkeypatch,category)
    r=site.collect(j); assert r[0]['status']=='observed',r
    with pytest.raises(ValueError):
        site.validate_result(job(category),r)
    bad=copy.deepcopy(r);del bad[0]['positive_only']
    with pytest.raises(ValueError):
        site.validate_result(j,bad)
    bad=copy.deepcopy(r);bad[0]['positive_only']=1
    with pytest.raises(ValueError):
        site.validate_result(j,bad)
    bad=copy.deepcopy(r);bad[0]['detail']=q.encode_tables('partial_coverage',{k:'timeout' for k in q.TABLES[category]})
    with pytest.raises(ValueError):
        site.validate_result(j,bad)
    assert send(s,cfg,samples(j,r,t,1))=={'ack':1}
    before=observations(m,category)
    if category in ('lldp','cdp'):
        monkeypatch.setattr(snmp,'walk_subtree',lambda *a,**k:[])
    else:
        getnext(monkeypatch,[])
    empty=site.collect(j);assert empty[0]['status']=='unknown' and 'positive_only' not in empty[0]
    assert send(s,cfg,samples(j,empty,t+2,2))=={'ack':2}
    assert observations(m,category)==before and controller.current_topology_rows(m,before,category)==[]


def test_route_and_identity_modes_not_granted():
    for category in ('interfaces','identity','routes','route_neighbors','vendor','system'):
        with pytest.raises(ValueError):
            site.validate_job(job(category,positive_network_resources=True))
    with pytest.raises(ValueError):
        site.validate_job(job('ip_neighbors',positive_network_resources=False))


@pytest.mark.parametrize('legacy',[False,True])
def test_ip_index_and_legacy_fallback_isolation(monkeypatch,legacy):
    j=job('ip_neighbors',positive_network_resources=True)
    ip_wire(monkeypatch,[(1,'192.0.2.10',b'\x02\x00\x00\x00\x00\x01',True),(2,'192.0.2.20',b'\x02\x00\x00\x00\x00\x02',False)],legacy=legacy)
    r=site.collect(j);assert r[0]['status']=='observed',r
    assert len(r[0]['evidence'])==1 and r[0]['evidence'][0]['source']==('ipNetToMediaTable' if legacy else 'ipNetToPhysicalTable')
    assert q.decode(r[0]['detail'])['reason']=='missing_identity'
    ip_wire(monkeypatch,[(2,'192.0.2.20',b'\x02\x00\x00\x00\x00\x02',False)],legacy=legacy)
    assert site.collect(j)[0]['status']=='unknown'
    assert inet_index_matches('1.2.16.'+'.'.join(str(x) for x in ipaddress.ip_address('2001:db8::1').packed),'2001:db8::1','1',2)
    assert not inet_index_matches('1.1.4.192.0.2.10','192.0.2.11','1',1)


@pytest.mark.parametrize('legacy',[False,True])
def test_fdb_independent_joins_and_zero_port(monkeypatch,legacy):
    j=job('vlan_fdb',positive_network_resources=True)
    entries=[(10,(2,0,0,0,0,1),1,True),(20,(2,0,0,0,0,2),2,False)]
    fdb_wire(monkeypatch,entries,legacy=legacy)
    r=site.collect(j);assert r[0]['status']=='observed',r
    assert len(r[0]['evidence'])==1 and r[0]['evidence'][0]['ifindex']=='101'
    assert q.decode(r[0]['detail'])['reason']=='missing_identity'
    fdb_wire(monkeypatch,[(10,(2,0,0,0,0,1),0,True)],legacy=legacy,shared=not legacy)
    r=site.collect(j);assert r[0]['status']=='observed',r
    assert r[0]['evidence'][0]['ifindex']=='' and r[0]['evidence'][0]['vlan_id']==''
    if not legacy:
        fdb_wire(monkeypatch,[(10,(2,0,0,0,0,1),1,True)],conflict=True)
        assert site.collect(j)[0]['status']=='unknown'


def positive(target,rows):
    r=result(target,rows);r[0]['positive_only']=True
    if target == 'ip_neighbors':
        modern=rows[0]['source']=='ipNetToPhysicalTable'
        r[0]['detail']=q.encode_tables('partial_coverage',{'ip_net_to_physical':'walk_values_returned' if modern else 'empty_unproven','ip_net_to_media':'not_collected' if modern else 'walk_values_returned'})
    elif target == 'vlan_fdb':
        modern=rows[0]['source']=='Q-BRIDGE-MIB'
        r[0]['detail']=q.encode_tables('partial_coverage',{'q_bridge_fdb':'walk_values_returned' if modern else 'empty_unproven','bridge_fdb':'not_collected' if modern else 'walk_values_returned','vlan_fdb_mapping':'walk_values_returned' if modern else 'empty_unproven','bridge_ports':'walk_values_returned'})
    return r


def iprow(ip='192.0.2.10',idx='1',mac='02:00:00:00:00:01',source='ipNetToPhysicalTable'):
    return dict(ip=ip,address_family='ipv4',mac=mac,ifindex=idx,ifdescr='',neighbor_type='dynamic',state='reachable',source=source)


def fdbrow(fid='10',port='1',mac='02:00:00:00:00:01',source='Q-BRIDGE-MIB'):
    return dict(vlan_id=fid,fdb_id=fid,mac=mac,bridge_port=port,ifindex=port,ifdescr='',status='learned',source=source)


@pytest.mark.parametrize('category,one,other',[('ip_neighbors',iprow(),iprow(idx='2')),('vlan_fdb',fdbrow(),fdbrow(fid='20',port='2'))])
def test_lossy_mirror_never_collapses_scopes(setup,monkeypatch,category,one,other):
    m,s,cfg,jobs,t=configure(setup,monkeypatch);j=jobs[category]
    assert send(s,cfg,samples(j,positive(category,[one]),t,1))=={'ack':1}
    mirror=m.current_arp('sw') if category=='ip_neighbors' else m.mac_endpoint_context('sw')[0]
    assert len(mirror)==1
    assert send(s,cfg,samples(j,positive(category,[one,other]),t+1,2))=={'ack':2}
    assert len(controller.current_topology_rows(m,observations(m,category),category))==2
    assert not (m.current_arp('sw') if category=='ip_neighbors' else m.mac_endpoint_context('sw')[0])
    assert send(s,cfg,samples(j,positive(category,[one]),t+2,3))=={'ack':3}
    # Previously observed alternate scope is Unknown, not absent.
    assert not (m.current_arp('sw') if category=='ip_neighbors' else m.mac_endpoint_context('sw')[0])


@pytest.mark.parametrize('category,rows',[('ip_neighbors',[iprow(),iprow(mac='02:00:00:00:00:02')]),('vlan_fdb',[fdbrow(),fdbrow(port='2')])])
def test_contradictory_simultaneous_identity_rejected(category,rows):
    with pytest.raises(ValueError):
        site.validate_result(job(category,positive_network_resources=True),positive(category,rows))


@pytest.mark.parametrize('category,one,legacy',[('ip_neighbors',iprow(),iprow(source='ipNetToMediaTable')),('vlan_fdb',fdbrow(),fdbrow(fid='',source='BRIDGE-MIB'))])
def test_lower_fidelity_retains_richer_resource(setup,monkeypatch,category,one,legacy):
    m,s,cfg,jobs,t=configure(setup,monkeypatch);j=jobs[category]
    assert send(s,cfg,samples(j,positive(category,[one]),t,1))=={'ack':1}
    before=observations(m,category)
    assert send(s,cfg,samples(j,positive(category,[legacy]),t+2,2))=={'ack':2}
    assert observations(m,category)==before
    assert not controller.current_topology_rows(m,before,category)
    assert controller.topology_history_detail(m,'branch',cfg['generation'],2)['disposition']=='lower_fidelity'


def test_gap_cannot_contradict_admitted_resource(monkeypatch):
    j=job('ip_neighbors',positive_network_resources=True)
    r=positive('ip_neighbors',[iprow()])
    r[0]['detail']=q.encode_resources('missing_identity',{'ip_net_to_physical':'invalid_or_incomplete','ip_net_to_media':'not_collected'},[['ip_net_to_physical','1.1.4.192.0.2.10','missing_identity']],False)
    with pytest.raises(ValueError):
        site.validate_result(j,r)


def test_capacity_rejects_without_eviction(setup,monkeypatch):
    m,s,cfg,jobs,t=configure(setup,monkeypatch);j=jobs['ip_neighbors']
    rows=[iprow(str(ipaddress.ip_address(int(ipaddress.ip_address('10.0.0.1'))+i))) for i in range(4096)]
    m.db.set_ip_neighbors('sw',rows,observed_at=t-1)
    before=m.db.get_ip_neighbors('sw')
    assert send(s,cfg,samples(j,positive('ip_neighbors',[iprow()]),t,1))=={'ack':1}
    assert m.db.get_ip_neighbors('sw')==before and not m.db.get_arp('sw')
    assert controller.topology_history_detail(m,'branch',cfg['generation'],1)['disposition']=='resource_capacity'


def test_atomic_rollback_and_retry(setup,monkeypatch):
    m,s,cfg,jobs,t=configure(setup,monkeypatch);j=jobs['vlan_fdb']
    assert send(s,cfg,samples(j,positive('vlan_fdb',[fdbrow()]),t,1))=={'ack':1}
    before=m.db.get_vlan_fdb('sw');original=m.db.set_mac_table
    def fail(*a,**kw):
        raise RuntimeError('fixture projection fault')
    monkeypatch.setattr(m.db,'set_mac_table',fail)
    try:
        send(s,cfg,samples(j,positive('vlan_fdb',[fdbrow(port='2')]),t+2,2))
    except RuntimeError:
        pass
    assert m.db.get_vlan_fdb('sw')==before
    assert m.db.conn.execute('SELECT COUNT(*) AS n FROM site_snmp_pending WHERE seq=2').fetchone()['n']==1
    monkeypatch.setattr(m.db,'set_mac_table',original)
    controller.project(m,'branch')
    assert len(m.db.get_vlan_fdb('sw'))==2 and len(controller.current_topology_rows(m,m.db.get_vlan_fdb('sw'),'vlan_fdb'))==1


def test_no_candidate_from_unknown_adjacency(setup,monkeypatch):
    m,s,cfg,jobs,t=configure(setup,monkeypatch);j=jobs['vlan_fdb']
    assert send(s,cfg,samples(j,positive('vlan_fdb',[fdbrow()]),t,1))=={'ack':1}
    row=next(r for r in m.endpoint_inventory() if r['mac']==fdbrow()['mac'])
    assert row['status']=='UNRESOLVED' and not row['candidates'] and not row['observed_location']
    assert row['unknown_location_observations'] and row['evidence_chain']['fdb_candidates'][0]['adjacency_coverage_unknown']
    assert 'Unknown adjacency coverage' in endpoints_csv([row])
    links_wire(monkeypatch,'lldp',[(1,'central',True)])
    assert send(s,cfg,samples(jobs['lldp'],site.collect(jobs['lldp']),t+1,2))=={'ack':2}
    row=next(r for r in m.endpoint_inventory() if r['mac']==fdbrow()['mac'])
    assert row['status']=='TRANSIT_ONLY' and not row['unknown_location_observations']
    links_wire(monkeypatch,'lldp',[(2,'other',True)])
    assert send(s,cfg,samples(jobs['lldp'],site.collect(jobs['lldp']),t+2,3))=={'ack':3}
    row=next(r for r in m.endpoint_inventory() if r['mac']==fdbrow()['mac'])
    assert row['status']=='UNRESOLVED' and not row['observed_location']


def test_epoch_change_fences_old_positive_network(setup,monkeypatch):
    m,s,cfg,jobs,t=configure(setup,monkeypatch);j=jobs['ip_neighbors']
    assert send(s,cfg,samples(j,positive('ip_neighbors',[iprow()]),t,1))=={'ack':1}
    before=observations(m,'ip_neighbors')
    m.vault.set_secret('branch-snmp',community='rotated-fixture')
    assert assignment(s,cfg)['ip_neighbors']['key']!=j['key']
    assert send(s,cfg,samples(j,positive('ip_neighbors',[iprow(idx='2')]),t+2,2))=={'ack':2}
    assert observations(m,'ip_neighbors')==before and not m.current_arp('sw')


def test_normalized_positive_result_requires_table_report():
    for category,rows in [('ip_neighbors',[iprow()]),('vlan_fdb',[fdbrow()])]:
        r=positive(category,rows);r[0]['detail']=''
        with pytest.raises(ValueError):
            site.validate_result(job(category,positive_network_resources=True),r)


def test_zero_bridge_port_never_infers_forwarding_path(setup,monkeypatch):
    m,s,cfg,jobs,t=configure(setup,monkeypatch)
    j=jobs['vlan_fdb']
    row=dict(fdbrow(port='0'),ifindex='')
    assert send(s,cfg,samples(j,positive('vlan_fdb',[row]),t,1))=={'ack':1}
    observed=controller.current_topology_rows(m,m.db.get_vlan_fdb('sw'),'vlan_fdb')
    assert len(observed)==1 and observed[0]['bridge_port']=='0'
    assert not m.db.get_mac_table('sw')
    target=[{'device':'central','chassis_mac':row['mac']}]
    assert topology.infer_fdb_edges(observed,m.inv.all(),target,[])==[]
    assert next(x for x in m.endpoint_inventory() if x['mac']==row['mac'])['status']=='UNRESOLVED'


def test_ipv6_worker_returns_only_exact_index(monkeypatch):
    j=job('ip_neighbors',positive_network_resources=True)
    ip_wire(monkeypatch,[(1,'2001:db8::1',b'\x02\x00\x00\x00\x00\x01',True),(2,'2001:db8::2',b'\x02\x00\x00\x00\x00\x02',False)])
    r=site.collect(j)
    assert r[0]['status']=='observed' and r[0]['evidence'][0]['ip']=='2001:db8::1' and len(r[0]['evidence'])==1,r


def test_completed_remote_walk_followed_by_timeout_not_salvaged(monkeypatch):
    j=job('lldp',positive_network_resources=True)
    def walk(host,root,**kw):
        if root==topology.LLDP_REM_BASE:
            return [(topology.LLDP_COLUMNS['sys_name']+'.0.1.1','peer'),(topology.LLDP_COLUMNS['port_id']+'.0.1.1','Gi1')]
        raise TimeoutError('fixture')
    monkeypatch.setattr(snmp,'walk_subtree',walk)
    r=site.collect(j)
    assert r[0]['status']=='unknown' and 'evidence' not in r[0]
    assert q.decode(r[0]['detail'])['tables']['lldp_local_ports']=='timeout'


def test_protocol_isolation_and_mode_switch(setup,monkeypatch):
    m,s,cfg,jobs,t=configure(setup,monkeypatch)
    for i,category in enumerate(('lldp','cdp')):
        links_wire(monkeypatch,category,[(1,'central',True),(2,'other',True)])
        assert send(s,cfg,samples(jobs[category],site.collect(jobs[category]),t+i,1+i))=={'ack':1+i}
    cdp=observations(m,'cdp')
    links_wire(monkeypatch,'lldp',[(1,'central',True)])
    assert send(s,cfg,samples(jobs['lldp'],site.collect(jobs['lldp']),t+3,3))=={'ack':3}
    assert observations(m,'cdp')==cdp and len(controller.current_topology_rows(m,cdp,'cdp'))==2
    monkeypatch.delenv('NETCONFIG_SITE04_POSITIVE_NETWORK_RESOURCES')
    assert not m.topology('sw')  # old assignment no longer authorizes current rows
    assert len(m.db.get_neighbors('sw'))==4


from test_web_ux import console, _device


def test_http_history_and_endpoint_coverage(console,monkeypatch):
    from netconfig.site_collectors import Sites
    from urllib.parse import urlencode
    m=console.m
    m.settings.update(optional_site_collectors=True,optional_site_snmp=True,snmp_poll_interval=60)
    m.vault.create('fixture-only-password',iters=1000);m.unlock_vault('fixture-only-password')
    m.vault.set_secret('branch-snmp',community='fixture-community')
    _device(m,'sw','192.0.2.1',snmp_version='v2c',snmp_ref='branch-snmp')
    s=Sites(m);cfg=s.configure('branch','Branch',['sw'],'tester');cfg['instance']='b'*32
    m,s,cfg,jobs,t=configure((m,s,cfg),monkeypatch)
    j=jobs['vlan_fdb']
    assert send(s,cfg,samples(j,positive('vlan_fdb',[fdbrow()]),t,1))=={'ack':1}
    path='/site-snmp-history?'+urlencode(dict(site='branch',generation=cfg['generation'],seq=1))
    token=console.session()
    code,_,body=console.request('GET',path,token=token)
    assert code==200 and 'Positive-only vlan_fdb evidence' in body
    assert console.request('GET',path,token=console.session('viewer'))[0]==403
    code,_,body=console.request('GET','/endpoints',token=token)
    assert code==200 and 'adjacency coverage Unknown' in body
    code,_,body=console.request('GET','/endpoints?format=csv',token=token)
    assert code==200 and 'Unknown adjacency coverage' in body
