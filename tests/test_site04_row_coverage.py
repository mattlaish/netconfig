"""SITE-04 row coverage, mapping dependencies and unreturned evidence."""
import json
import time
from urllib.parse import urlencode

import pytest
from netconfig import site_snmp as site, site_snmp_quality as q, snmp, topology
from netconfig import site_snmp_controller as controller, historical_topology as history
from test_site_snmp import job
from test_site_snmp_controller import setup, assignment, send, samples, result
from test_site_collectors import console, setup as console_setup
from test_historical_topology import archive


def test_disjoint_columns_do_not_claim_row_coverage(monkeypatch):
    columns = [snmp.IF['descr'], snmp.IF['oper']]
    def next_rows(host, community, oids, *args):
        return [(o+'.'+str(i+1), 'x') if o in columns else (o,None)
                for i,o in enumerate(oids)]
    monkeypatch.setattr(snmp,'getnext_v2c',next_rows)
    with q.capture(job('interfaces')) as states, snmp.strict_walks():
        rows=snmp.walk_table('192.0.2.1',columns)
    assert len(rows)==2 and all(len(r)==1 for r in rows.values())
    assert states=={'if_table':'partial_columns'}
    assert q._TRACKER.get() is None


def test_complete_rows_and_sparse_optional_columns_are_distinguished():
    cols=[snmp.IF['descr'],snmp.IF['oper'],snmp.IF['name']]
    a,b,c=cols
    with q.capture(job('interfaces')) as states:
        q.record_columns(cols,{'1':{a:'a',b:1,c:'n'},'2':{a:'b',b:2}})
        # IF-X has one returned row; do not claim its whole view or join completeness.
        assert states=={'if_table':'walk_values_returned','ifx_table':'walk_values_returned'}
        q.record_columns(cols,{'1':{a:'a',b:1,c:'n'},'2':{a:'b',c:'m'}})
        assert states['if_table']=='partial_columns'


def neighbor_pairs(category, bad=False):
    if category=='lldp':
        rows=[(topology.LLDP_COLUMNS['sys_name']+'.0.1.1','old-neighbor'),(topology.LLDP_COLUMNS['port_id']+'.0.1.1','Gi1')]
        if bad:
            rows.append((topology.LLDP_COLUMNS['port_desc']+'.0.2.1','orphan'))
        return rows
    base=topology.CDP_CACHE_BASE
    rows=[(base+'.6.1.1','old-neighbor'),(base+'.7.1.1','Gi1')]
    if bad:
        rows.append((base+'.7.2.1','orphan'))
    return rows


@pytest.mark.parametrize('category,table',[('lldp','lldp_remote'),('cdp','cdp_cache')])
def test_worker_partial_neighbor_becomes_typed_unknown_and_retains_links(setup,monkeypatch,category,table):
    m,s,cfg=setup; j=assignment(s,cfg)[category]; t=time.time()-20
    remote=topology.LLDP_REM_BASE if category=='lldp' else topology.CDP_CACHE_BASE
    monkeypatch.setattr(snmp,'walk_subtree',lambda h,r,**k:neighbor_pairs(category) if r==remote else [])
    good=site.collect(j); assert good[0]['status']=='observed'
    assert send(s,cfg,samples(j,good,t))=={'ack':1}
    previous=m.db.get_neighbors('sw'); assert len(previous)==1
    monkeypatch.setattr(snmp,'walk_subtree',lambda h,r,**k:neighbor_pairs(category,True) if r==remote else [])
    bad=site.collect(j); diag=q.decode(bad[0]['detail'])
    assert bad[0]['status']=='unknown' and 'evidence' not in bad[0]
    assert diag['reason']=='invalid_snapshot' and diag['tables'][table]=='invalid_or_incomplete'
    assert send(s,cfg,samples(j,bad,t+1,2))=={'ack':2}
    assert m.db.get_neighbors('sw')==previous
    detail=controller.topology_history_detail(m,'branch',cfg['generation'],2)
    assert detail['status']=='unknown' and detail['table_coverage']==diag['tables']
    assert history.graph(m,'branch',t+2)['nodes'][0]['observations'][category]['state']=='unavailable'
    # Legacy-shaped evidence still uses existing controller parse guard.
    evidence=([list(p) for p in neighbor_pairs(category,True)] if category=='cdp' else
              {'remote':[list(p) for p in neighbor_pairs(category,True)],'local':[]})
    legacy=result(category,evidence); assert site.validate_result(j,legacy)==legacy
    if category=='lldp':
        tagged=json.loads(json.dumps(legacy));tagged[0]['detail']=q.encode_tables('partial_coverage',{'lldp_local_ports':'empty_unproven'})
        with pytest.raises(ValueError):
            site.validate_result(j,tagged)


FDB_PORT='.1.3.6.1.2.1.17.7.1.2.2.1.2'
FDB_STATUS='.1.3.6.1.2.1.17.7.1.2.2.1.3'
VLAN='.1.3.6.1.2.1.17.7.1.4.2.1.3'
BP='.1.3.6.1.2.1.17.1.4.1.2'
LEGACY_PORT='.1.3.6.1.2.1.17.4.3.1.2'


def fdb_fixture(monkeypatch, *, missing_port=False, missing_vlan=False, shared=False, legacy=False, zero_port=False, port_value=None, map_value=7, fdb_id_value=100):
    # Real walk_table GETNEXT, with positive unrelated mappings even if one join is absent.
    port=(0 if zero_port else 5) if port_value is None else port_value
    values={BP:[(BP+'.1',1)]+([] if missing_port else [(BP+'.5',map_value)]),
            VLAN:[(VLAN+'.0.1',1)]+([] if missing_vlan else [(VLAN+'.0.20',fdb_id_value)])}
    if shared:
        values[VLAN].append((VLAN+'.0.30',100))
    if legacy:
        values[LEGACY_PORT]=[(LEGACY_PORT+'.0.17.34.51.68.85',port)]
    else:
        values[FDB_PORT]=[(FDB_PORT+'.100.0.17.34.51.68.85',port)]
        values[FDB_STATUS]=[(FDB_STATUS+'.100.0.17.34.51.68.85',3)]
    def order(oid):
        return tuple(map(int,oid.lstrip('.').split('.')))
    def next_rows(host,community,oids,*a):
        return [next(((oid,v) for oid,v in sorted((p for rs in values.values() for p in rs),key=lambda p:order(p[0])) if order(oid)>order(cur)),(cur,None)) for cur in oids]
    monkeypatch.setattr(snmp,'getnext_v2c',next_rows)


@pytest.mark.parametrize('options,table',[({'missing_port':True},'bridge_ports'),({'missing_vlan':True},'vlan_fdb_mapping'),({'missing_port':True,'legacy':True},'bridge_ports')])
def test_positive_unrelated_mapping_cannot_clear_prior_fdb(setup,monkeypatch,options,table):
    m,s,cfg=setup;j=assignment(s,cfg)['vlan_fdb'];t=time.time()-20
    fdb_fixture(monkeypatch,legacy=options.get('legacy',False))
    good=site.collect(j);assert good[0]['status']=='observed'
    assert send(s,cfg,samples(j,good,t))=={'ack':1}
    previous=m.db.get_vlan_fdb('sw');assert previous
    fdb_fixture(monkeypatch,**options)
    assert snmp.poll_vlan_fdb('192.0.2.1')  # central legacy scope unchanged
    rows=site.collect(j);d=q.decode(rows[0]['detail'])
    assert rows[0]['status']=='unknown' and d['reason']=='missing_identity'
    assert d['tables'][table]=='invalid_or_incomplete'
    assert send(s,cfg,samples(j,rows,t+1,2))=={'ack':2}
    assert m.db.get_vlan_fdb('sw')==previous
    detail=controller.topology_history_detail(m,'branch',cfg['generation'],2)
    assert detail['table_coverage']==d['tables']
    assert history.graph(m,'branch',t+2)['nodes'][0]['observations']['vlan_fdb']['state']=='unavailable'
    forged=json.loads(json.dumps(good));forged[0]['detail']=q.encode_tables('partial_coverage',{table:'invalid_or_incomplete'})
    with pytest.raises(ValueError):
        site.validate_result(j,forged)


@pytest.mark.parametrize('options',[{'shared':True},{'zero_port':True,'missing_port':True},{'legacy':True}])
def test_valid_ambiguous_vlan_or_zero_port_retains_positive_evidence(monkeypatch,options):
    fdb_fixture(monkeypatch,**options)
    rows=site.collect(job('vlan_fdb'));assert rows[0]['status']=='observed'
    evidence=rows[0]['evidence'][0]
    if options.get('shared'):
        assert evidence['vlan_id']=='' and evidence['fdb_id']=='100'
    if options.get('zero_port'):
        assert evidence['bridge_port']=='0' and evidence['ifindex']==''
    assert site.validate_result(job('vlan_fdb'),rows)==rows


def test_unreturned_reason_rendered_without_inventing_zero(console):
    _,cfg=console_setup(console);m=console.m;m.settings['optional_site_snmp']=True;t=time.time()-10
    j=job('ip_neighbors');rows=site.unknown('ip_neighbors',job=j,reason='worker_deadline',unreturned=True)
    archive(m,cfg,1,'remote','ip_neighbors',t,None,status='unknown',body=json.dumps(rows))
    base='/site-snmp-history?'+urlencode(dict(site='branch'));token=console.session()
    status,_,body=console.request('GET',base+'&'+urlencode(dict(generation=cfg['generation'],seq=1)),token=token)
    assert status==200 and 'worker_deadline' in body and 'not_collected' in body
    assert console.request('GET',base+'&'+urlencode(dict(generation=cfg['generation'],seq=1)),token=console.session('viewer'))[0]==403


@pytest.mark.parametrize('options,table,reason',[
    ({'map_value':True},'bridge_ports','missing_identity'),
    ({'map_value':'7'},'bridge_ports','missing_identity'),
    ({'fdb_id_value':'100'},'vlan_fdb_mapping','missing_identity'),
    ({'port_value':True},'q_bridge_fdb','invalid_snapshot'),
    ({'port_value':'5','legacy':True},'bridge_fdb','invalid_snapshot'),
])
def test_invalid_raw_join_types_are_not_coerced(monkeypatch,options,table,reason):
    fdb_fixture(monkeypatch,**options)
    r=site.collect(job('vlan_fdb')); d=q.decode(r[0]['detail'])
    assert r[0]['status']=='unknown' and d['reason']==reason
    assert d['tables'][table]=='invalid_or_incomplete'
