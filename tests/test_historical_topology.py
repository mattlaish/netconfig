"""SITE-04 archive-only graph and freshness regressions."""
import json
import time
import pytest
from netconfig import historical_topology as history, topology, site_snmp_controller as site, site_snmp
from test_site_snmp_controller import setup, assignment, send, samples, result
from test_site_collectors import console, setup as console_setup
from urllib.parse import urlencode


def archive(m,cfg,seq,device,category,ts,evidence,*,status='observed',disposition='history',**overrides):
    row=dict(site=cfg['site'],generation=cfg['generation'],instance=cfg['instance'],device=device,category=category,job_key='a'*64,observed_at=ts,seq=seq,body=json.dumps(result(category,evidence) if status=='observed' else site_snmp.unknown(category)),status=status,disposition=disposition)
    row.update(overrides)
    m.db.conn.execute('INSERT INTO site_snmp_history(site,generation,instance,device,category,job_key,observed_at,seq,body,status,disposition) VALUES(?,?,?,?,?,?,?,?,?,?,?)',tuple(row.values()))
    m.db.conn.commit()


def identity(mac,name):
    o=topology.LLDP_LOCAL_IDENTITY
    return {'local':[[o['chassis_id_subtype'].lstrip('.'),'4'],[o['chassis_id'].lstrip('.'),mac],[o['sys_name'].lstrip('.'),name]],'entity':[]}


def lldp(mac='02:00:00:00:00:02',name='old-b'):
    return {'remote':[[topology.LLDP_COLUMNS[k]+'.0.1.1',v] for k,v in [('chassis_id_subtype','4'),('chassis_id',mac),('sys_name',name),('port_id','Gi2')]],'local':[[topology.LLDP_LOC_PORT_DESC+'.1','Gi1']]}


def test_multidevice_asof_graph_no_current_inventory(setup):
    m,s,cfg=setup; t=time.time()-100
    archive(m,cfg,1,'archived-a','identity',t,identity('02:00:00:00:00:01','old-a'))
    archive(m,cfg,2,'archived-b','identity',t,identity('02:00:00:00:00:02','old-b'))
    archive(m,cfg,3,'archived-a','lldp',t+1,lldp())
    archive(m,cfg,4,'archived-a','cdp',t+2,[[topology.CDP_CACHE_BASE+'.6.1.1','old-b'],[topology.CDP_CACHE_BASE+'.7.1.1','Gi2']])
    archive(m,cfg,5,'archived-a','vlan_fdb',t+2,[dict(mac='02:00:00:00:00:02',ifindex='1',vlan_id='10')])
    archive(m,cfg,6,'foreign','identity',t+2,identity('02:00:00:00:00:02','old-b'),site='other')
    archive(m,cfg,7,'archived-b','identity',t+10,identity('02:00:00:00:00:03','new-b'))
    g=history.graph(m,'branch',t+3)
    assert [n['device'] for n in g['nodes']]==['archived-a','archived-b']
    assert [(e['protocol'],e['target'],e['state']) for e in g['edges']]==[('lldp','archived-b','resolved'),('cdp','','name_candidate'),('vlan_fdb','archived-b','resolved')]
    assert g['edges'][2]['evidence_kind']=='INFERRED'
    assert history.graph(m,'branch',t+11)['edges'][0]['state']!='resolved'
    assert 'central' not in json.dumps(g) and 'new-b' not in json.dumps(g)


@pytest.mark.parametrize('case,expected',[('unknown','unavailable'),('equal','conflicting'),('stale','stale')])
def test_latest_bad_evidence_never_forward_fills(setup,case,expected):
    m,s,cfg=setup;t=time.time()-200
    archive(m,cfg,1,'a','identity',t,identity('02:00:00:00:00:01','old-a'))
    archive(m,cfg,2,'b','identity',t,identity('02:00:00:00:00:02','old-b'))
    archive(m,cfg,3,'a','lldp',t+1,lldp())
    if case=='unknown':
        archive(m,cfg,4,'a','lldp',t+2,None,status='unknown')
    if case=='equal':
        archive(m,cfg,4,'a','lldp',t+1,lldp())
    g=history.graph(m,'branch',t+100,60 if case=='stale' else 900)
    assert g['nodes'][0]['observations']['lldp']['state']==expected
    assert not g['edges']


def test_conflicting_identity_and_epoch(setup):
    m,s,cfg=setup;t=time.time()-100
    archive(m,cfg,1,'b','identity',t,identity('02:00:00:00:00:02','old-b'))
    archive(m,cfg,2,'c','identity',t,identity('02:00:00:00:00:02','old-c'))
    archive(m,cfg,3,'a','lldp',t+1,lldp())
    g=history.graph(m,'branch',t+2)
    assert g['edges'][0]['state']=='conflicting' and not g['edges'][0]['target']
    archive(m,cfg,4,'new-epoch','identity',t+1,identity('02:00:00:00:00:04','new'),generation='c'*32)
    assert history.graph(m,'branch',t+2)['state']=='conflicting_epoch'
    archive(m,cfg,5,'new-epoch','identity',t+3,identity('02:00:00:00:00:04','new'),generation='c'*32)
    assert [n['device'] for n in history.graph(m,'branch',t+4)['nodes']]==['new-epoch']
    archive(m,cfg,6,'a','lldp',t+5,lldp(),disposition='retired')
    assert history.graph(m,'branch',t+6)['state']=='retired_epoch'


def test_graph_budget_and_invalid_time(setup,monkeypatch):
    m,s,cfg=setup;t=time.time()-10
    archive(m,cfg,1,'a','lldp',t,lldp())
    monkeypatch.setattr(history,'MAX_BYTES',1)
    g=history.graph(m,'branch',t+1)
    assert g['state']=='budget_exceeded' and not g['nodes']
    with pytest.raises(ValueError):
        history.graph(m,'branch',float('nan'))
    with pytest.raises(ValueError):
        history.graph(m,'branch',t,1)


def test_current_graph_unknown_age_and_feature_off_preserves_raw(setup):
    m,s,cfg=setup; jobs=assignment(s,cfg); t=time.time()-10
    send(s,cfg,samples(jobs['lldp'],result('lldp',lldp(name='central')),t))
    assert len(m.topology())==1 and len(m.db.get_neighbors())==1
    assert not site.current_topology_rows(m,m.db.get_neighbors(),now=t+181)
    send(s,cfg,samples(jobs['lldp'],site_snmp.unknown('lldp'),t+1,2))
    assert not m.topology() and len(m.db.get_neighbors())==1
    assert not m.topology_graph()['physical_edges']
    m.settings['optional_site_snmp']=False
    assert not m.topology() and len(m.db.get_neighbors())==1
    m.db.set_neighbors('central',[dict(protocol='lldp',local_port='1',sys_name='central-only')],observed_at=t-10000)
    assert [r['device'] for r in m.topology()]==['central']


def test_historical_graph_http_and_escaping(console):
    _,cfg=console_setup(console);m=console.m;m.settings['optional_site_snmp']=True;t=time.time()-10
    archive(m,cfg,1,'<script>bad</script>','identity',t,identity('02:00:00:00:00:02','old-b'))
    archive(m,cfg,2,'remote','lldp',t+1,lldp())
    path='/site-snmp-history?'+urlencode(dict(site='branch',view='graph',as_of=t+2))
    status,headers,body=console.request('GET',path,token=console.session())
    assert status==200 and headers.get('Cache-Control')=='no-store'
    assert 'Historical site network graph' in body and 'aria-label="Historical network graph"' in body
    assert '&lt;script&gt;bad&lt;/script&gt;' in body and '<script>bad</script>' not in body
    assert 'resolved' in body and 'marker-end="url(#hist-arrow)"' in body
    assert console.request('GET',path,token=console.session('viewer'))[0]==403
    assert console.request('GET','/site-snmp-history?site=branch&view=graph&as_of=nan',token=console.session())[0]==400
    m.settings['optional_site_snmp']=False
    assert console.request('GET',path,token=console.session())[0]==403


def test_unproven_empty_table_and_detail_freshness(setup):
    m,s,cfg=setup;t=time.time()-1500
    archive(m,cfg,1,'a','lldp',t,lldp())
    archive(m,cfg,2,'a','interfaces',t+1000,[])
    g=history.graph(m,'branch',t+1001)
    assert g['nodes'][0]['observations']['interfaces']['state']=='unparseable'
    assert g['nodes'][0]['observations']['lldp']['state']=='stale'
    anchor=site.topology_history_detail(m,'branch',cfg['generation'],2)
    assert site.historical_adjacency(m,anchor)[0]['state']=='stale'
