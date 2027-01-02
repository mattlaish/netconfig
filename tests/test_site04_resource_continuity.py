"""Local SITE-04 resource gaps and exact observed interface continuity."""
import copy
import json
import time
from urllib.parse import urlencode

import pytest
from netconfig import site_snmp as site, site_snmp_quality as q, snmp, topology
from netconfig import interface_counters as counters, site_snmp_controller as controller
from test_site_snmp import FACTS, job
from test_site_snmp_controller import setup, assignment, send, samples, result
from test_site04_row_coverage import fdb_fixture, neighbor_pairs
from test_site_collectors import console, setup as console_setup
from test_historical_topology import archive
from test_interface_channels import row


def if_values(idx, *, extended=True, name=None, count=100):
    base = dict(descr=b'interface '+idx.encode(), phys=bytes.fromhex('001122334455'), type=6,
                speed=100000000, admin=1, oper=1, in_octets=count, out_octets=count,
                in_errors=0,out_errors=0,in_discards=0,out_discards=0)
    if extended:
        base.update(name=(name or 'Gi'+idx).encode(),alias=b'',in_hc_octets=count,out_hc_octets=count,
                    high_speed=100,discontinuity=0)
    return {snmp.IF[k]:v for k,v in base.items()}


def wire(monkeypatch, rows):
    monkeypatch.setattr(snmp,'poll_system',lambda *a,**k:dict(FACTS))
    pairs= [(col+'.'+idx,v) for idx,cols in rows.items() for col,v in cols.items()]
    def order(oid):
        return tuple(map(int,oid.lstrip('.').split('.')))
    pairs.sort(key=lambda p:order(p[0]))
    def getnext(host,community,oids,*args):
        return [next(((o,v) for o,v in pairs if order(o)>order(cur)),(cur,None)) for cur in oids]
    monkeypatch.setattr(snmp,'getnext_v2c',getnext)


@pytest.mark.parametrize('gap,expected', [('orphan',['ifx_table','2','orphan_ifx']),
                                         ('no_admin',['if_table','2','missing_identity']),
                                         ('no_counter',['if_table','2','invalid_snapshot'])])
def test_bad_interface_resource_does_not_replace_any_valid_row(setup,monkeypatch,gap,expected):
    m,s,cfg=setup;j=assignment(s,cfg)['interfaces']; t=time.time()-20
    wire(monkeypatch,{'1':if_values('1'),'2':if_values('2')})
    good=site.collect(j);assert good[0]['status']=='observed';assert send(s,cfg,samples(j,good,t))=={'ack':1}
    previous=m.inv.get_interfaces('sw');assert len(previous)==2
    rows={'1':if_values('1',count=300),'2':if_values('2',count=300)}
    if gap=='orphan':
        rows['2']={snmp.IF['name']:b'new-orphan'}
    elif gap=='no_admin':
        del rows['2'][snmp.IF['admin']]
    else:
        del rows['2'][snmp.IF['in_octets']]
    wire(monkeypatch,rows)
    bad=site.collect(j);d=q.decode(bad[0]['detail'])
    assert bad[0]['status']=='unknown' and 'evidence' not in bad[0] and expected in d['resources']
    assert send(s,cfg,samples(j,bad,t+1,2))=={'ack':2}
    assert m.inv.get_interfaces('sw')==previous
    for idx in ('1','2'):
        assert m.interface_channels.current('sw','interface.status',idx)['state']=='unknown'
    detail=controller.topology_history_detail(m,'branch',cfg['generation'],2)
    assert detail['resource_coverage']['entries']==d['resources']
    # A fresh good observation is not allowed to calculate across the gap.
    wire(monkeypatch,{'1':if_values('1',count=500),'2':if_values('2',count=500)})
    assert send(s,cfg,samples(j,site.collect(j),t+2,3))=={'ack':3}
    assert all(r['counter_state']['rates']['in_octets'] is None for r in m.inv.get_interfaces('sw'))


def test_optional_ifx_gap_remains_observed_without_inventing_values(monkeypatch):
    wire(monkeypatch,{'1':if_values('1'),'2':if_values('2',extended=False)})
    j=job('interfaces'); rows=site.collect(j);d=q.decode(rows[0]['detail'])
    assert rows[0]['status']=='observed' and d['tables']['ifx_table']=='partial_columns'
    assert ['ifx_table','2','optional_ifx_missing'] in d['resources']
    assert 'in_hc_octets' not in rows[0]['evidence'][1] and 'name' not in rows[0]['evidence'][1]
    assert site.validate_result(j,rows)==rows
    altered=copy.deepcopy(rows);del altered[0]['evidence'][1]['in_octets']
    with pytest.raises(ValueError):
        site.validate_result(j,altered)
    altered=copy.deepcopy(rows);altered[0]['detail']=q.encode_resources('partial_coverage',d['tables'],[['ifx_table','9','optional_ifx_missing']],False)
    with pytest.raises(ValueError):
        site.validate_result(j,altered)


@pytest.mark.parametrize('field,new',[('name','x'*128+'B'),('descr','new description'),('type',135),('phys','00:11:22:33:44:66')])
def test_exact_identity_change_breaks_rate_despite_display_collision(field,new):
    first=row(name='x'*128+'A',type=6);second=dict(first,**{field:new},in_hc_octets=2000,out_hc_octets=3000)
    old=counters.derive(first,None,100,source='site',exact_identity=True)
    current=counters.derive(second,old,110,source='site',exact_identity=True)
    assert current['identity_digest']!=old['identity_digest'] and current['rates']['in_octets'] is None
    assert current['generation']==old['generation']+1
    if field=='name':
        assert current['identity']==old['identity']
    # Once a new baseline exists, exact same identity can produce a real rate.
    again=counters.derive(dict(second,in_hc_octets=3000),current,120,source='site',exact_identity=True)
    assert again['rates']['in_octets']==800


def test_live_and_history_exact_name_collision_no_false_rate(setup):
    m,s,cfg=setup;j=assignment(s,cfg)['interfaces']; t=time.time()-20
    first=row(name='x'*128+'A',type=6);second=dict(first,name='x'*128+'B',in_hc_octets=2000)
    assert send(s,cfg,samples(j,result('interfaces',[first]),t))=={'ack':1}
    assert send(s,cfg,samples(j,result('interfaces',[second]),t+2,2))=={'ack':2}
    assert m.inv.get_interfaces('sw')[0]['counter_state']['rates']['in_octets'] is None
    assert m.channels.for_device('sw','interface.status','1')['values']['in_bps'] is None
    earlier=t-600
    assert send(s,cfg,samples(j,result('interfaces',[first]),earlier,3))=={'ack':3}
    assert send(s,cfg,samples(j,result('interfaces',[second]),earlier+10,4))=={'ack':4}
    sample=m.db.conn.execute("SELECT payload FROM sensor_channel_samples WHERE sensor_type='interface.status' AND observed_at=?",(earlier+10,)).fetchone()
    assert json.loads(sample['payload'])['values']['in_bps'] is None


def test_legacy_counter_state_requires_new_site_baseline():
    r=row();old=counters.derive(r,None,100,source='site')
    second=dict(r,in_hc_octets=2000)
    assert 'identity_digest' not in old
    assert counters.derive(second,old,110,source='site',exact_identity=True)['rates']['in_octets'] is None
    assert counters.derive(second,old,110,source='site')['rates']['in_octets']==800


@pytest.mark.parametrize('cat,table,idx',[('lldp','lldp_remote','0.2.1'),('cdp','cdp_cache','2.1')])
def test_neighbor_resource_identity_hint(monkeypatch,cat,table,idx):
    remote=topology.LLDP_REM_BASE if cat=='lldp' else topology.CDP_CACHE_BASE
    monkeypatch.setattr(snmp,'walk_subtree',lambda h,r,**k:neighbor_pairs(cat,True) if r==remote else [])
    rows=site.collect(job(cat));d=q.decode(rows[0]['detail'])
    assert rows[0]['status']=='unknown' and [table,idx,'missing_identity'] in d['resources']


@pytest.mark.parametrize('legacy,table,idx', [(False,'q_bridge_fdb','100.0.17.34.51.68.85'),(True,'bridge_fdb','0.17.34.51.68.85')])
def test_fdb_resource_join_hint(monkeypatch,legacy,table,idx):
    fdb_fixture(monkeypatch,missing_port=True,legacy=legacy)
    rows=site.collect(job('vlan_fdb'));d=q.decode(rows[0]['detail'])
    assert rows[0]['status']=='unknown' and [table,idx,'missing_join'] in d['resources']


def test_ip_neighbor_missing_mac_resource(monkeypatch):
    a,b,c='.1.3.6.1.2.1.4.35.1.2','.1.3.6.1.2.1.4.35.1.3','.1.3.6.1.2.1.4.35.1.4'
    wire(monkeypatch,{'1.1.4.192.0.2.1':{a:1,b:b'\xc0\x00\x02\x01',c:bytes.fromhex('001122334455')},'1.1.4.192.0.2.2':{a:1,b:b'\xc0\x00\x02\x02'}})
    rows=site.collect(job('ip_neighbors'));d=q.decode(rows[0]['detail'])
    assert rows[0]['status']=='unknown' and ['ip_net_to_physical','1.1.4.192.0.2.2','missing_identity'] in d['resources']


def test_bounded_report_is_deterministic_and_explicitly_truncated():
    def run(indices):
        report={'entries':set(),'truncated':False}
        with q.capture(job('interfaces'),report):
            for idx in indices:
                q.record_resource('ifx_table',str(idx),'orphan_ifx')
        return q.resource_detail('missing_identity',{'ifx_table':'invalid_or_incomplete'},report)
    a=run(range(1,200));b=run(reversed(range(1,200)));assert a==b
    d=q.decode(a);assert len(a)<=1500 and d['resources_truncated'] and len(d['resources'])==12
    with pytest.raises(ValueError):
        q.decode(a+' ')


@pytest.mark.parametrize('entry',[['ifx_table','01','orphan_ifx'],['ifx_table','<script>','orphan_ifx'],['ifx_table','4294967296','orphan_ifx'],['if_table','1','orphan_ifx'],['ip_net_to_media','1','missing_join']])
def test_invalid_resource_claims_rejected(entry):
    with pytest.raises(ValueError):
        q.encode_resources('missing_identity',{'ifx_table':'invalid_or_incomplete','if_table':'invalid_or_incomplete'},[entry],False)


def test_critical_observed_or_foreign_scope_rejected():
    with pytest.raises(ValueError):
        q.encode_resources('partial_coverage',{'ifx_table':'partial_columns'},[['ifx_table','1','orphan_ifx']],False)
    detail=q.encode_resources('missing_identity',{'ifx_table':'invalid_or_incomplete'},[['ifx_table','1','orphan_ifx']],False)
    r=site.unknown('ip_neighbors',job=job('ip_neighbors'));r[0]['detail']=detail
    with pytest.raises(ValueError):
        site.validate_result(job('ip_neighbors'),r)
    assert not q.archived_resources(r[0],'ip_neighbors')


def test_resource_web_detail_and_rbac(console):
    _,cfg=console_setup(console);m=console.m;m.settings['optional_site_snmp']=True;t=time.time()-10
    r=site.unknown('interfaces',job=job('interfaces'));r[0]['detail']=q.encode_resources('missing_identity',{'ifx_table':'invalid_or_incomplete'},[['ifx_table','2','orphan_ifx']],True)
    archive(m,cfg,1,'remote','interfaces',t,None,status='unknown',body=json.dumps(r))
    path='/site-snmp-history?'+urlencode(dict(site='branch',generation=cfg['generation'],seq=1))
    status,_,body=console.request('GET',path,token=console.session())
    assert status==200 and 'Resource gaps (collector-reported)' in body and 'orphan_ifx' in body and 'additional gaps may exist' in body
    assert console.request('GET',path,token=console.session('viewer'))[0]==403


def test_whole_ifx_empty_is_unproven_not_partial_table(monkeypatch):
    wire(monkeypatch,{'1':if_values('1',extended=False),'2':if_values('2',extended=False)})
    r=site.collect(job('interfaces'));d=q.decode(r[0]['detail'])
    assert r[0]['status']=='observed' and d['tables']['ifx_table']=='empty_unproven'
    assert d['resources']==[['ifx_table','1','optional_ifx_missing'],['ifx_table','2','optional_ifx_missing']]


def test_resource_size_budget_keeps_table_metadata_and_marks_omission():
    report={'entries':set(),'truncated':False}
    with q.capture(job('ip_neighbors'),report):
        for i in range(12):
            q.record_resource('ip_net_to_physical',str(i)+'.'+'.'.join(['4294967295']*10),'missing_identity')
    tables={'ip_net_to_physical':'invalid_or_incomplete','ip_net_to_media':'not_collected'}
    detail=q.resource_detail('missing_identity',tables,report);d=q.decode(detail)
    assert len(detail)<=1500 and d['tables']==tables and d['resources_truncated'] and 0<len(d['resources'])<12


def test_observed_resource_report_cannot_contradict_table_state():
    with pytest.raises(ValueError):
        q.encode_resources('partial_coverage',{'ifx_table':'walk_values_returned','if_table':'partial_columns'},[['ifx_table','1','optional_ifx_missing']],False)
