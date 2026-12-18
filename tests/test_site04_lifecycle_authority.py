"""Local SQLite persistence with simulated PostgreSQL lock/clock; no native HA claim."""
import time
from pathlib import Path
from types import SimpleNamespace
import pytest
from netconfig import site_snmp_controller as site, historical_topology as history, site_snmp
from test_site_snmp_controller import setup, assignment, send, samples, result
from test_historical_topology import archive, identity, lldp


@pytest.mark.parametrize('mode,expected',[('same','matching_observations'),('changed','identity_changed'),('unknown','identity_gap'),('late','identity_gap')])
def test_history_identity_observation_lifecycle(setup,mode,expected):
    m,s,cfg=setup; t=time.time()-1000
    archive(m,cfg,1,'a','identity',t,identity('02:00:00:00:00:01','old'),status='unknown' if mode=='unknown' else 'observed')
    ts=t+950 if mode=='late' else t+1
    archive(m,cfg,2,'a','identity',ts,identity('02:00:00:00:00:02' if mode=='changed' else '02:00:00:00:00:01','new'))
    node=history.graph(m,'branch',ts+1)['nodes'][0]
    assert node['identity_lifecycle']==dict(state=expected,previous_at=t,current_at=ts)


def test_current_endpoint_and_arp_index_do_not_use_unknown_site_evidence(setup):
    m,s,cfg=setup; jobs=assignment(s,cfg); t=time.time()-10
    ip=dict(ip='192.0.2.9',address_family='ipv4',mac='02:00:00:00:00:09',ifindex='1',ifdescr='',neighbor_type='dynamic',state='reachable',source='ipNetToPhysicalTable')
    fdb=dict(vlan_id='10',fdb_id='10',mac=ip['mac'],bridge_port='1',ifindex='1',ifdescr='',status='learned',source='Q-BRIDGE-MIB')
    m.db.set_arp('central',[dict(ip=ip['ip'],mac='02:00:00:00:00:08',ifindex='1')],observed_at=t-1)
    send(s,cfg,samples(jobs['ip_neighbors'],result('ip_neighbors',[ip]),t,1))
    send(s,cfg,samples(jobs['vlan_fdb'],result('vlan_fdb',[fdb]),t,2))
    assert m.current_arp_index()[ip['ip']]['device']=='sw'
    assert m.endpoint_inventory()
    send(s,cfg,samples(jobs['ip_neighbors'],site_snmp.unknown('ip_neighbors'),t+1,3))
    send(s,cfg,samples(jobs['vlan_fdb'],site_snmp.unknown('vlan_fdb'),t+1,4))
    assert m.current_arp_index()[ip['ip']]['device']=='central'
    assert not m.endpoint_inventory()
    assert len(m.db.get_ip_neighbors('sw'))==len(m.db.get_vlan_fdb('sw'))==1


def test_site_neighbor_target_not_resolved_by_stored_name(setup):
    m,s,cfg=setup; jobs=assignment(s,cfg); t=time.time()-10
    send(s,cfg,samples(jobs['lldp'],result('lldp',lldp(name='central')),t,1))
    assert m.db.get_neighbors('sw')[0]['managed_neighbor']
    assert not m.topology('sw')[0]['managed_neighbor']
    m.db.set_topology_device_identity('central',dict(chassis_mac='02:00:00:00:00:02',sys_name='central'),observed_at=t-1)
    assert m.topology('sw')[0]['neighbor_device']=='central'
    m.db.set_topology_device_identity('central',dict(chassis_mac='02:00:00:00:00:02',sys_name='central'),observed_at=t+1)
    assert not m.topology('sw')[0]['managed_neighbor']


@pytest.mark.parametrize('case,expected',[('off','off'),('old_live','blocked_old_session'),('fresh_old','blocked_node_evidence'),('wrong_vault','blocked_vault_revision'),('changed_proof','blocked_changed_proof'),('drained','blocked_controller_contract'),('success','transferred'),('fault','exception')])
def test_auto_authority_policy_and_atomic_owner_witness(setup,monkeypatch,case,expected):
    m,s,cfg=setup; conn=m.db.conn; now=time.time()
    root=Path(m.paths.home)/'.ha-storage';root.mkdir(exist_ok=True)
    storage_id='1'*64;(root/'identity').write_text(storage_id)
    m.ha_runtime=SimpleNamespace(status={'ready':True,'last_heartbeat':time.monotonic()},verified_storage=True,storage_id=storage_id)
    proof=site.authority_proof(m); assert proof
    conn.execute('CREATE TABLE optional_ha_owner(id INTEGER PRIMARY KEY,primary_node TEXT NOT NULL)')
    conn.execute("INSERT INTO optional_ha_owner VALUES(1,'old')")
    conn.execute('CREATE TABLE optional_feature_controls(feature TEXT PRIMARY KEY,enabled INTEGER NOT NULL)')
    for f in ('site_snmp','site_collectors','high_availability'):
        conn.execute('INSERT INTO optional_feature_controls VALUES(?,1)',(f,))
    conn.execute('INSERT INTO site_snmp_authority_witness VALUES(1,?,?,?)',('old',storage_id,'wrong' if case=='wrong_vault' else proof[1]))
    conn.execute('DELETE FROM cluster_nodes')
    m.db.register_cluster_node('old','old',1,now-10 if case=='fresh_old' else now-120,failure_domain='zone-a',instance_id='old-instance')
    m.db.register_cluster_node('new','new',2,now,failure_domain='zone-b',instance_id='new-instance')
    if case=='drained':
        m.db.set_cluster_node_state('new','DRAINED','fixture')
    from netconfig.site_contract import CONTRACT
    monkeypatch.setattr("netconfig.site_contract.fence_ready",lambda conn:True)  # Native catalog/trigger qualification is separate.
    conn.execute('CREATE TABLE site_controller_contracts(node_id TEXT PRIMARY KEY,instance_id TEXT NOT NULL,contract TEXT NOT NULL)')
    for node in ('old','new'):
        conn.execute('INSERT INTO site_controller_contracts VALUES(?,?,?)',(node,node+'-instance',CONTRACT))
    conn.commit()
    m.db.dialect='postgres'; m.db.distributed_capable=True
    m.cluster_owner_id=m.cluster_node_id='new';m.cluster_instance_id='new-instance';m.cluster_failure_domain='zone-b'
    monkeypatch.setenv('NETCONFIG_NODE_ID','new')
    monkeypatch.setenv('NETCONFIG_SITE_SNMP_AUTO_FAILOVER','0' if case=='off' else '1')
    monkeypatch.setattr(m.ha,'ensure_node_identity_fence',lambda:True)
    monkeypatch.setattr(m.db,'_lock_key',lambda name: 17 if name=='netconfig:cluster-node:old' else 0,raising=False)
    execute=conn.execute
    def sql(query,args=()):
        if query.startswith('SELECT EXTRACT'):
            return SimpleNamespace(fetchone=lambda:{'now':now})
        if query.startswith('SELECT pg_try_advisory_xact_lock'):
            assert conn._transaction_depth and args==(17,)
            return SimpleNamespace(fetchone=lambda:{'locked':case!='old_live'})
        if case=='fault' and query.startswith('UPDATE optional_ha_owner SET'):
            raise RuntimeError('injected owner update failure')
        return execute(query,args)
    monkeypatch.setattr(conn,'execute',sql)
    if case=='changed_proof':
        proofs=iter([proof,None]);monkeypatch.setattr(site,'authority_proof',lambda manager:next(proofs))
    try:
        if expected=='exception':
            with pytest.raises(RuntimeError,match='injected'):
                site.automatic_authority_transfer(m)
        else:
            assert site.automatic_authority_transfer(m)==expected
        owner='new' if case=='success' else 'old'
        assert conn.execute('SELECT primary_node FROM optional_ha_owner').fetchone()['primary_node']==owner
        assert conn.execute('SELECT owner FROM site_snmp_authority_witness').fetchone()['owner']==owner
        if case=='success':
            assert site.automatic_authority_transfer(m)=='primary'
            assert any(x['action']=='site_snmp_auto_authority' for x in m.db.recent_audit())
    finally:
        m.db.dialect='sqlite'
