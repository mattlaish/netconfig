"""SITE-04 scoped bridge counts and per-table Unknown; local/synthetic only."""
import json
import time
from urllib.parse import urlencode

import pytest

from netconfig import site_snmp as site, site_snmp_quality as q, snmp, topology
from netconfig import site_snmp_controller as controller, historical_topology as history
from test_site_snmp import job
from test_site04_unknown_quality import v3job
from test_site_snmp_controller import setup, assignment, send, samples, result, facts, CPU
from test_site_collectors import console, setup as console_setup
from test_historical_topology import archive
from test_site04_metric_policy import fake_walk, rt_row
from test_site04_route_history import V4

MAC = bytes.fromhex('020000000123')
PORT = '.'+q.BRIDGE_PORTS


def bridge_fixture(monkeypatch, *, first=(0,100,MAC), second=(0,101,MAC),
                   positive_port=False, changing_port=False, error=None):
    """Drive the real strict walk_table/poll_vlan_fdb with synthetic GETNEXT."""
    scalar_calls=[]
    samples=iter([first,second])
    count_read=False
    def get(host,oids,**kw):
        nonlocal count_read
        assert snmp._STRICT_WALKS.get()
        scalar_calls.append(tuple(oids))
        if oids==[snmp.SYS['sysUpTime']]:
            return [(oids[0],99)]  # old dynamic-count probe
        assert oids==[q.BRIDGE_COUNT,snmp.SYS['sysUpTime'],q.BRIDGE_ADDRESS]
        count_read=True
        if error:
            raise error('must-not-leak-fixture-password')
        values=next(samples)
        return list(zip(oids,values, strict=False))
    def next_rows(host,params,oids,engine,port,timeout,retries):
        assert snmp._STRICT_WALKS.get()
        return [(PORT+'.1',3) if oid==PORT and (positive_port or (count_read and changing_port)) else (oid,None) for oid in oids]
    monkeypatch.setattr(snmp,'get_oids',get)
    monkeypatch.setattr(snmp,'getnext_v3',next_rows)
    monkeypatch.setattr(snmp,'getnext_v2c',lambda h,c,oids,*a:next_rows(h,None,oids,None,*a))
    monkeypatch.setattr(snmp,'_engine_for',lambda *a:None)
    return scalar_calls


def bridge_report(monkeypatch,j=None,**kw):
    calls=bridge_fixture(monkeypatch,**kw)
    j=j or v3job()
    rows=site.collect(j)
    assert rows[0]['status']=='unknown' and rows[0]['value'] is None and 'evidence' not in rows[0]
    assert site.validate_result(j,rows)==rows
    assert 'must-not-leak' not in json.dumps(rows) and 'fixture-secret' not in json.dumps(rows)
    return rows,q.decode(rows[0]['detail']),calls


def test_counted_bridge_view_requires_actual_empty_mapping_and_identity(monkeypatch):
    rows,d,calls=bridge_report(monkeypatch)
    assert d['reason']==q.BRIDGE_ZERO
    assert d['proof']==dict(count_before=0,count_after=0,uptime_before=100,uptime_after=101,bridge_mac=MAC.hex())
    assert d['tables']=={'q_bridge_fdb':'empty_unproven','bridge_fdb':'empty_unproven','vlan_fdb_mapping':'empty_unproven','bridge_ports':'counted_zero_view'}
    assert len(calls)==3 and calls.count((q.BRIDGE_COUNT,snmp.SYS['sysUpTime'],q.BRIDGE_ADDRESS))==2
    assert q.archived_diagnostic(rows[0],'vlan_fdb')==d


@pytest.mark.parametrize('opts,reason',[
    ({'first':(1,100,MAC)},'missing_count_proof'),
    ({'first':(False,100,MAC)},'missing_count_proof'),
    ({'first':(None,100,MAC)},'missing_count_proof'),
    ({'first':(0,100)},'missing_count_proof'),
    ({'first':(0,100,b'\0'*6)},'missing_identity'),
    ({'first':(0,100,b'\x01'+b'\0'*5)},'missing_identity'),
    ({'first':(0,100,'02:00:00:00:01:23')},'missing_identity'),
    ({'second':(0,99,MAC)},'unstable_snapshot'),
    ({'second':(0,101,bytes.fromhex('020000000124'))},'unstable_snapshot'),
    ({'second':(2,101,MAC)},'missing_count_proof'),
    ({'changing_port':True},'unstable_snapshot'),
    ({'error':snmp.SNMPAccessError},'reported_access_denied'),
    ({'error':snmp.SNMPNoResponse},'no_response'),
    ({'error':TimeoutError},'timeout'),
    ({'error':snmp.SNMPBudgetError},'budget_exceeded'),
])
def test_unproved_bridge_scope_stays_unknown(monkeypatch,opts,reason):
    _,d,_=bridge_report(monkeypatch,**opts)
    assert d['reason']!=q.BRIDGE_ZERO and 'proof' not in d
    assert d['tables']['bridge_ports']==reason


def test_initial_positive_bridge_ports_cannot_be_overridden(monkeypatch):
    _,d,calls=bridge_report(monkeypatch,positive_port=True)
    assert d['tables']['bridge_ports']=='walk_values_returned' and d['reason']=='empty_unproven'
    assert len(calls)==1  # old dynamic count uptime only; no bridge count


@pytest.mark.parametrize('j',[job('vlan_fdb'),job('vlan_fdb',version='v3',credential={'username':'no-auth'})])
def test_unauthenticated_assignment_does_not_probe_count(monkeypatch,j):
    _,d,calls=bridge_report(monkeypatch,j=j)
    assert not calls and d['reason']=='empty_unproven'
    assert 'counted_zero_view' not in d['tables'].values()


def test_llpd_table_failure_does_not_relabel_other_table(monkeypatch):
    def walk(host,root,**kwargs):
        if root==topology.LLDP_REM_BASE:
            return []
        raise snmp.SNMPAccessError('fixture-secret')
    monkeypatch.setattr(snmp,'walk_subtree',walk)
    rows=site.collect(job('lldp'));d=q.decode(rows[0]['detail'])
    assert d==dict(reason='reported_access_denied',tables={'lldp_remote':'empty_unproven','lldp_local_ports':'reported_access_denied'})
    assert rows[0]['status']=='unknown' and 'fixture-secret' not in rows[0]['detail']


def test_lldp_optional_port_description_missing_positive_remote(monkeypatch):
    remote=[(topology.LLDP_COLUMNS['chassis_id']+'.0.1.1','02:00:00:00:00:02'),(topology.LLDP_COLUMNS['port_id']+'.0.1.1','Gi1')]
    monkeypatch.setattr(snmp,'walk_subtree',lambda h,r,**k:remote if r==topology.LLDP_REM_BASE else [])
    rows=site.collect(job('lldp')); d=q.decode(rows[0]['detail'])
    assert rows[0]['status']=='observed' and d==dict(reason='partial_coverage',tables={'lldp_remote':'walk_values_returned','lldp_local_ports':'empty_unproven'})
    assert site.validate_result(job('lldp'),rows)==rows


def test_identity_missing_whole_entity_subtable_not_projectable(monkeypatch):
    monkeypatch.setattr(snmp,'get_oids',lambda h,oids,**k:[(oids[0],1),(oids[1],MAC)])
    monkeypatch.setattr(snmp,'walk_subtree',lambda *a,**k:[])
    rows=site.collect(job('identity'));d=q.decode(rows[0]['detail'])
    assert rows[0]['status']=='unknown' and d['reason']=='missing_identity'
    assert d['tables']=={'lldp_local_identity':'partial_columns','entity_physical':'empty_unproven'}


def test_vendor_subset_rejected_before_projection(monkeypatch):
    j=job('vendor',roots=[{'root':'1.3.6.1.4.1.9','max_values':2},{'root':'1.3.6.1.4.1.10','max_values':2}])
    monkeypatch.setattr(snmp,'walk_subtree',lambda h,r,**k:[(r+'.1','9')] if r.endswith('.9') else [])
    rows=site.collect(j);d=q.decode(rows[0]['detail'])
    assert rows[0]['status']=='unknown' and 'evidence' not in rows[0]
    assert d['tables']=={'vendor_root_01':'walk_values_returned','vendor_root_02':'empty_unproven'}
    r=result('vendor',[[j['roots'][0]['root']+'.1','9']]);r[0]['detail']=q.encode_tables('partial_coverage',d['tables'])
    with pytest.raises(ValueError):
        site.validate_result(j,r)


def test_vendor_partial_preserves_prior_values_and_channel_history(setup,monkeypatch):
    m,s,cfg=setup;t=time.time()-20
    j=assignment(s,cfg)['system'];assert send(s,cfg,samples(j,result('system',facts()),t))=={'ack':1}
    v=assignment(s,cfg)['vendor'];assert len(v['roots'])>1
    assert send(s,cfg,samples(v,result('vendor',[[CPU,'99']]),t+1,2))=={'ack':2}
    before=m.channels.for_device('sw','vendor.fortigate.cpu','')
    monkeypatch.setattr(snmp,'walk_subtree',lambda h,r,**k:[(CPU,'10')] if CPU.startswith(r+'.') else [])
    rows=site.collect(v); assert rows[0]['status']=='unknown'
    assert send(s,cfg,samples(v,rows,t+2,3))=={'ack':3}
    after=m.channels.for_device('sw','vendor.fortigate.cpu','')
    # Live health may become Unknown; old sample must not be rewritten as 10/0.
    assert before and after and before['observed_at']==after['observed_at']
    detail=controller.topology_history_detail(m,'branch',cfg['generation'],3,all_categories=True)
    assert detail['table_coverage']==q.decode(rows[0]['detail'])['tables'] and detail['status']=='unknown'
    payload=json.loads(m.db.conn.execute("SELECT payload FROM sensor_channel_samples WHERE sensor_type='vendor.fortigate.cpu' AND observed_at=?",(t+2,)).fetchone()['payload'])
    assert payload['history_only'] and payload['values']['value'] is None


def test_real_legacy_fallback_reports_modern_empty(monkeypatch):
    phys='.1.3.6.1.2.1.4.22.1.2';net='.1.3.6.1.2.1.4.22.1.3'
    def next_rows(host,community,oids,*a):
        return [(o+'.1.192.0.2.3',MAC if o==phys else bytes([192,0,2,3])) if o in (phys,net) else (o,None) for o in oids]
    monkeypatch.setattr(snmp,'getnext_v2c',next_rows)
    rows=site.collect(job('ip_neighbors')); d=q.decode(rows[0]['detail'])
    assert rows[0]['status']=='observed' and rows[0]['evidence'][0]['source']=='ipNetToMediaTable'
    assert d['tables']=={'ip_net_to_physical':'empty_unproven','ip_net_to_media':'walk_values_returned'}
    assert site.validate_result(job('ip_neighbors'),rows)==rows


def test_scoped_route_neighbors_preserves_context_and_reports_empty(monkeypatch):
    monkeypatch.setattr(snmp,'_engine_for',lambda *a:None)
    def next_rows(host,v3,oids,*a):
        assert v3.context_name==b'ctx-blue'
        return [(o,None) for o in oids]
    monkeypatch.setattr(snmp,'getnext_v3',next_rows)
    j=dict(v3job('route_neighbors'),route_scope={'context_name':'ctx-blue','vrf_label':'BLUE'})
    rows=site.collect(j);d=q.decode(rows[0]['detail'])
    assert d['tables']=={'ip_net_to_physical':'empty_unproven','ip_net_to_media':'empty_unproven'}
    assert rows[0]['route_scope']['context_name']=='ctx-blue'
    with pytest.raises(ValueError):
        site.validate_result(dict(j,route_scope={'context_name':'ctx-red','vrf_label':'RED'}),rows)


def test_optional_route_policy_reason_visible_without_changing_rib(monkeypatch):
    j=dict(v3job('routes'),route_scope={'context_name':'ctx-blue','vrf_label':'BLUE'},route_metrics=True)
    fake_walk(monkeypatch,[V4],rt_rows=[rt_row('NATIVE',1),rt_row('NATIVE',2)],rt_partial=True,expected_context='ctx-blue')
    rows=site.collect(j);d=q.decode(rows[0]['detail'])
    assert rows[0]['status']=='observed' and rows[0]['evidence']['rows']
    assert rows[0]['evidence']['route_targets']=={'state':'unavailable','rows':[]}
    assert d['tables']['route_targets']=='invalid_or_incomplete'
    # Optional metrics negotiation is removed from controller reconstruction.
    base={k:v for k,v in j.items() if k!='route_metrics'}
    assert site.validate_result(base,rows)==rows
    wrong=dict(base);wrong.pop('route_scope')
    with pytest.raises(ValueError):
        site.validate_result(wrong,rows)


@pytest.mark.parametrize('bad',[{'bridge_ports':'counted_zero_view'},{'bogus_table':'timeout'}, {'bridge_ports':'secret text'}])
def test_invalid_table_diagnostic_refused(bad):
    with pytest.raises(ValueError):
        q.encode_tables('timeout',bad)


def test_assignment_scope_and_status_diagnostics(monkeypatch):
    rows,d,_=bridge_report(monkeypatch)
    with pytest.raises(ValueError):
        site.validate_result(job('vlan_fdb'),rows)
    with pytest.raises(ValueError):
        site.validate_result(job('vlan_fdb',version='v3',credential={'username':'noauth'}),rows)
    with pytest.raises(ValueError):
        site.validate_result(v3job('ip_neighbors'),[dict(rows[0],target='ip_neighbors')])
    with pytest.raises(ValueError):
        site.validate_result(v3job(),[dict(rows[0],status='observed',evidence=[])])
    with pytest.raises(ValueError):
        site.validate_result(job('vendor'),[dict(site.unknown('vendor')[0],detail=q.encode_tables('timeout',{'vendor_root_02':'timeout'}))])
    with pytest.raises(ValueError):
        q.decode(rows[0]['detail']+' ')
    with pytest.raises(ValueError):
        q.encode_tables(q.BRIDGE_ZERO,d['tables'],dict(d['proof'],count_after=False))
    with pytest.raises(ValueError):
        q.encode_tables(q.BRIDGE_ZERO,d['tables'],dict(d['proof'],bridge_mac='000000000000'))
    assert q.decode(q.encode('timeout'))=={'reason':'timeout'}


def test_bridge_zero_admission_freshness_and_old_epoch(setup,monkeypatch):
    m,s,cfg=setup
    m.vault.set_secret('branch-snmp',snmp_user='u',snmp_auth_proto='sha256',snmp_auth_pass='fixture-auth')
    m.inv.upsert(name='sw',snmp_version='v3')
    j=assignment(s,cfg)['vlan_fdb'];t=time.time()-20
    entry=dict(vlan_id='10',fdb_id='7',mac='02:00:00:00:00:02',bridge_port='1',ifindex='1',ifdescr='',status='mgmt',source='Q-BRIDGE-MIB')
    assert send(s,cfg,samples(j,result('vlan_fdb',[entry]),t))=={'ack':1}
    before=m.db.get_vlan_fdb('sw');assert before
    rows,d,_=bridge_report(monkeypatch,j)
    assert send(s,cfg,samples(j,rows,t+1,2))=={'ack':2}
    assert m.db.get_vlan_fdb('sw')==before
    detail=controller.topology_history_detail(m,'branch',cfg['generation'],2)
    assert detail['unknown_diagnostic']==d and detail['table_coverage']==d['tables']
    g=history.graph(m,'branch',t+2)
    obs=g['nodes'][0]['observations']['vlan_fdb']
    assert obs['state']=='unavailable' and obs['table_coverage']['bridge_ports']=='counted_zero_view'
    # Late report is history-only; cannot replace the current raw observation.
    assert send(s,cfg,samples(j,rows,t-500,3))=={'ack':3}
    assert controller.topology_history_detail(m,'branch',cfg['generation'],3)['disposition']=='history'
    assert m.db.get_vlan_fdb('sw')==before
    # Credential epoch changes retire the original assignment; no new history.
    m.vault.set_secret('branch-snmp',snmp_user='u',snmp_auth_proto='sha256',snmp_auth_pass='rotated-auth')
    assert assignment(s,cfg)['vlan_fdb']['key']!=j['key']
    assert send(s,cfg,samples(j,rows,t+3,4))=={'ack':4}
    assert controller.topology_history_detail(m,'branch',cfg['generation'],4) is None
    assert m.db.get_vlan_fdb('sw')==before


def test_web_detail_and_graph_show_scope_not_zero_fdb(console,monkeypatch):
    _,cfg=console_setup(console);m=console.m;m.settings['optional_site_snmp']=True;t=time.time()-10
    rows,d,_=bridge_report(monkeypatch)
    archive(m,cfg,1,'remote','vlan_fdb',t,None,status='unknown',body=json.dumps(rows))
    base='/site-snmp-history?'+urlencode(dict(site='branch'));token=console.session()
    status,_,body=console.request('GET',base+'&'+urlencode(dict(view='graph',as_of=t+1)),token=token)
    assert status==200 and 'bridge_ports: counted_zero_view' in body and 'not measured' in body
    detail=base+'&'+urlencode(dict(generation=cfg['generation'],seq=1))
    status,_,body=console.request('GET',detail,token=token)
    assert status==200 and 'Table coverage (collector-reported)' in body and 'not full FDB or VLAN emptiness' in body
    assert console.request('GET',detail,token=console.session('viewer'))[0]==403


def test_capture_does_not_leak_between_jobs(monkeypatch):
    _,d,_=bridge_report(monkeypatch)
    monkeypatch.setattr(snmp,'walk_subtree',lambda *a,**k:[])
    rows=site.collect(job('cdp'))
    assert q.decode(rows[0]['detail'])['tables']=={'cdp_cache':'empty_unproven'}
    assert q._TRACKER.get() is None
