"""SITE-04 controller, durable fragmented admission and canonical projections."""
import copy
import json
import time
import pytest

from netconfig.manager import Manager
from netconfig.site_collectors import Sites
from netconfig.site_agent import Spool
from netconfig import site_snmp_controller as site, site_snmp, topology
from test_web_ux import _device
from test_site_snmp import FACTS
from test_interface_channels import row

CPU = '1.3.6.1.4.1.12356.101.4.1.3.0'

@pytest.fixture
def setup(tmp_path):
    m=Manager(str(tmp_path/'home'))
    m.settings.update(optional_site_collectors=True,optional_site_snmp=True,snmp_poll_interval=60)
    m.vault.create('fixture-only-password',iters=1000)
    m.unlock_vault('fixture-only-password')
    m.vault.set_secret('branch-snmp',community='fixture-community',username='not-sent',password='not-sent')
    _device(m,'sw','192.0.2.1',snmp_version='v2c',snmp_ref='branch-snmp')
    _device(m,'central','192.0.2.2',snmp_version='v2c',snmp_ref='branch-snmp')
    service=Sites(m)
    config=service.configure('branch','Branch',['sw'],'tester')
    config['instance']='b'*32
    yield m,service,config
    m.close()


def assignment(service,cfg,**kw):
    return {j['target']:j for j in service.assignment(cfg['site'],cfg['token'],cfg['instance'],**kw)['jobs']}


def result(target,evidence):
    return [dict(kind='snmp',target=target,status='observed',value=None,detail='',evidence=evidence)]


def send(service,cfg,samples,**kw):
    return service.ingest(cfg['site'],cfg['token'],cfg['instance'],dict(generation=cfg['generation'],samples=samples),**kw)


def samples(job,rows,ts,seq=1):
    return [dict(seq=seq+i,key=job['key'],observed_at=ts,rows=part) for i,part in enumerate(site.chunks(rows))]


def facts():
    return dict(FACTS,sysobjectid='.1.3.6.1.4.1.12356.101.1',sysname='branch-sw')


def count(m,table):
    return m.db.conn.execute('SELECT COUNT(*) FROM '+table).fetchone()[0]


def test_gate_tls_scope_and_vault_rotation(setup):
    m,s,cfg=setup
    jobs=assignment(s,cfg)
    assert set(jobs)=={'system','interfaces','ip_neighbors','vlan_fdb','lldp','cdp','identity'}
    assert {j['device'] for j in jobs.values()}=={'sw'}
    assert jobs['system']['credential']=={'community':'fixture-community'}
    assert not assignment(s,cfg,allow_snmp=False)
    m._vault_unlocked=False
    assert not assignment(s,cfg)
    m._vault_unlocked=True
    m.vault.set_secret('branch-snmp',community='new-community')
    assert assignment(s,cfg)['system']['key'] != jobs['system']['key']
    m.settings['optional_site_snmp']=False
    assert not assignment(s,cfg)
    assert site.ownership(m,'sw') is None


def test_v3_credential_whitelist(setup):
    m,s,cfg=setup
    m.vault.set_secret('branch-snmp',snmp_user='test-user',snmp_auth_proto='sha256',snmp_auth_pass='fixture-auth',snmp_priv_proto='aes128',snmp_priv_pass='fixture-priv',password='ssh-secret')
    m.inv.upsert(name='sw',snmp_version='v3')
    j=assignment(s,cfg)['system']
    assert j['version']=='v3' and j['credential']['priv_pass']=='fixture-priv'
    assert 'ssh-secret' not in json.dumps(j)


def test_system_vendor_alert_interface_and_replay(setup,monkeypatch):
    m,s,cfg=setup
    monkeypatch.setattr('netconfig.manager._snmp.poll_system',lambda *a,**kw: pytest.fail('central network poll'))
    jobs=assignment(s,cfg)
    t=time.time()-20
    assert send(s,cfg,samples(jobs['system'],result('system',facts()),t))=={'ack':1}
    assert m.inv.get_facts('sw')['last_polled']==t
    assert site.system_state(m,'sw')=='up'
    assert m.snmp_poll('sw')['skipped']=='site-owned'
    jobs=assignment(s,cfg)
    assert 'vendor' in jobs
    # The actual shipped profile is used rather than a new interpretation engine.
    p=m.vendor_profiles.match(facts()['sysobjectid'])
    cpu=next(metric for metric in p.metrics if metric['sensor_type']=='vendor.fortigate.cpu')
    oid=cpu['oid'] if 'oid' in cpu else cpu.get('source_oid')
    assert oid
    t2=t+1
    payload=samples(jobs['vendor'],result('vendor',[[oid.lstrip('.'),'99']]),t2,2)
    assert send(s,cfg,payload)=={'ack':2}
    ch=m.channels.for_device('sw','vendor.fortigate.cpu','')
    assert ch and ch['observed_at']==t2 and ch['observer']=='site:branch'
    assert ch['source_key'].startswith('snmp:site:branch:')
    assert m.snmp_channels.current('sw','vendor.fortigate.cpu','')['state']=='up'
    assert m.db.list_operational_alerts(state='OPEN',device='sw')
    before=count(m,'sensor_channel_samples')
    assert send(s,cfg,payload)=={'ack':2}
    assert count(m,'sensor_channel_samples')==before
    t3=t+2
    r=row(in_hc_octets=2**63+1000,out_hc_octets=2**63+2000)
    assert send(s,cfg,samples(jobs['interfaces'],result('interfaces',[r]),t3,3))=={'ack':3}
    r2=dict(r,in_hc_octets=r['in_hc_octets']+1000,out_hc_octets=r['out_hc_octets']+2000,uptime_ticks=r['uptime_ticks']+100)
    assert send(s,cfg,samples(jobs['interfaces'],result('interfaces',[r2]),t3+2,4))=={'ack':4}
    iface=m.channels.for_device('sw','interface.status','1')
    assert iface['observer']=='site:branch' and iface['observed_at']==t3+2
    assert iface['values']['in_bps']==4000
    assert m.interface_channels.current('sw','interface.status','1')['state']=='up'
    assert m.inv.get_interfaces('sw')[0]['counter_state']['counters']['in_octets']==str(r2['in_hc_octets'])
    assert send(s,cfg,samples(jobs['interfaces'],site_snmp.unknown('interfaces'),t3+3,5))=={'ack':5}
    assert m.inv.get_interfaces('sw')[0]['ts']==t3+2
    assert m.interface_channels.current('sw','interface.status','1')['state']=='unknown'


def test_fragmented_snapshot_is_durable_and_not_projected_early(setup,tmp_path):
    m,s,cfg=setup
    j=assignment(s,cfg)['interfaces']
    rows=[row(ifindex=str(i),descr='long-interface-'+str(i)+'x'*400) for i in range(1,65)]
    value=result('interfaces',rows)
    assert len(site.encode(value))>16000
    spool=Spool(str(tmp_path/'spool.db'),cfg['generation'])
    ts=time.time()-2
    assert spool.append_snapshot(j['key'],value,ts)
    all_parts=spool.batch()
    assert len(all_parts)>1
    assert send(s,cfg,all_parts[:1])=={'ack':all_parts[0]['seq']}
    assert count(m,'site_snmp_assembly')==1 and not m.inv.get_interfaces('sw')
    spool.acknowledge(all_parts[0]['seq'])
    spool.close()
    spool=Spool(str(tmp_path/'spool.db'),cfg['generation'])
    remaining=spool.batch()
    assert send(s,cfg,remaining)=={'ack':remaining[-1]['seq']}
    assert len(m.inv.get_interfaces('sw'))==len(rows)
    assert count(m,'site_snmp_assembly')==0
    before=count(m,'sensor_channel_samples')
    assert send(s,cfg,remaining)=={'ack':remaining[-1]['seq']}
    assert count(m,'sensor_channel_samples')==before
    assert 'fixture-community' not in str(m.db.conn.execute('SELECT body FROM site_snmp_observations').fetchone()['body'])
    spool.close()


def test_bad_digest_missing_part_and_insecure_ingest_fail_closed(setup):
    m,s,cfg=setup
    job=assignment(s,cfg)['interfaces']
    data=result('interfaces',[row(ifindex=str(i),descr='x'*500) for i in range(1,30)])
    payload=samples(job,data,time.time()-2)
    assert len(payload)>=2
    with pytest.raises(ValueError,match='continuation'):
        send(s,cfg,payload[1:])
    assert count(m,'site_snmp_observations')==0
    with pytest.raises(PermissionError,match='HTTPS'):
        send(s,cfg,payload,allow_snmp=False)
    corrupt=copy.deepcopy(payload)
    for item in corrupt:
        item['rows'][0]['digest']='0'*64
    with pytest.raises(ValueError,match='digest'):
        send(s,cfg,corrupt)
    assert count(m,'site_snmp_observations')==0 and not m.inv.get_interfaces('sw')
    assert s.all()[0]['last_seq']==0


def test_topology_and_original_timestamps(setup):
    m,s,cfg=setup
    jobs=assignment(s,cfg)
    t=time.time()-2
    values={
        'ip_neighbors':[dict(ip='192.0.2.9',address_family='ipv4',mac='aa:bb:cc:dd:ee:ff',ifindex='1',ifdescr='',neighbor_type='dynamic',state='reachable',source='ipNetToPhysicalTable')],
        'vlan_fdb':[dict(vlan_id='10',fdb_id='10',mac='aa:bb:cc:dd:ee:ff',bridge_port='1',ifindex='1',ifdescr='',status='learned',source='Q-BRIDGE-MIB')],
        'lldp':{'remote':[[topology.LLDP_COLUMNS['sys_name']+'.0.1.1','neighbor'],[topology.LLDP_COLUMNS['port_id']+'.0.1.1','port1']],'local':[]},
        'cdp':[[topology.CDP_CACHE_BASE+'.6.1.1','neighbor2'],[topology.CDP_CACHE_BASE+'.7.1.1','port2']],
        'identity':{'local':[[topology.LLDP_LOCAL_IDENTITY['sys_name'].lstrip('.'),'branch-sw']],'entity':[[topology.ENTITY_COLUMNS['class'].lstrip('.')+'.1','3'],[topology.ENTITY_COLUMNS['serial'].lstrip('.')+'.1','serial123']]},
    }
    for i,(category,data) in enumerate(values.items(),1):
        assert send(s,cfg,samples(jobs[category],result(category,data),t,i))=={'ack':i}
    assert m.db.get_ip_neighbors('sw')[0]['ts']==t
    assert m.db.get_vlan_fdb('sw')[0]['ts']==t
    assert {r['protocol'] for r in m.db.get_neighbors('sw')}=={'lldp','cdp'}
    assert all(r['ts']==t for r in m.db.get_neighbors('sw'))
    assert m.db.get_topology_device_identities('sw')[0]['chassis_serial']=='serial123'


def test_revoked_source_and_stale_snapshot_do_not_override(setup):
    m,s,cfg=setup
    j=assignment(s,cfg)['system']
    t=time.time()-2
    assert send(s,cfg,samples(j,result('system',facts()),t))=={'ack':1}
    assert send(s,cfg,samples(j,result('system',dict(facts(),sysname='stale')),t-500,2))=={'ack':2}
    assert m.inv.get_facts('sw')['sysname']=='branch-sw'
    s.set_enabled('branch',False,'tester')
    with pytest.raises(PermissionError):
        send(s,cfg,samples(j,result('system',facts()),t+1,3))
    assert site.system_state(m,'sw')=='unknown'
    new=s.configure('branch','Branch',['sw'],'tester')
    new['instance']='c'*32
    assert assignment(s,new)['system']['key']!=j['key']
    assert site.system_state(m,'sw')=='unknown'


def test_projection_failure_rolls_back_even_after_pending_delete(setup,monkeypatch):
    m,s,cfg=setup
    t=time.time()-5
    send(s,cfg,samples(assignment(s,cfg)['system'],result('system',facts()),t))
    j=assignment(s,cfg)['vendor']
    payload=samples(j,result('vendor',[[CPU,'99']]),t+1,2)
    tables=['site_snmp_history','site_snmp_observations','mib_values','sensor_channel_samples']
    before={table:count(m,table) for table in tables}
    alerts=m.db.list_operational_alerts(state='OPEN',device='sw')
    finish=site._finish
    def fail(*args,**kwargs):
        finish(*args,**kwargs)
        raise RuntimeError('injected after pending delete')
    monkeypatch.setattr(site,'_finish',fail)
    with pytest.raises(RuntimeError,match='injected'):
        send(s,cfg,payload)
    assert s.all()[0]['last_seq']==2 and count(m,'site_snmp_pending')==1
    assert {table:count(m,table) for table in tables}==before
    assert m.db.list_operational_alerts(state='OPEN',device='sw')==alerts
    monkeypatch.setattr(site,'_finish',finish)
    assert send(s,cfg,payload)=={'ack':2}
    assert count(m,'site_snmp_pending')==0
    assert count(m,'site_snmp_history')==before['site_snmp_history']+1
    assert m.channels.for_device('sw','vendor.fortigate.cpu','')['observed_at']==t+1
    assert m.db.list_operational_alerts(state='OPEN',device='sw')
    before=count(m,'sensor_channel_samples')
    send(s,cfg,payload)
    assert count(m,'sensor_channel_samples')==before


def test_channel_insert_failure_rolls_back_canonical_interface(setup):
    m,s,cfg=setup
    j=assignment(s,cfg)['interfaces']
    payload=samples(j,result('interfaces',[row()]),time.time()-2)
    m.db.conn.execute("CREATE TRIGGER reject_history BEFORE INSERT ON sensor_channel_samples BEGIN SELECT RAISE(ABORT,'injected history failure'); END")
    m.db.conn.commit()
    with pytest.raises(Exception,match='injected history failure'):
        send(s,cfg,payload)
    assert not m.inv.get_interfaces('sw')
    assert count(m,'site_snmp_pending')==1 and count(m,'site_snmp_history')==0
    assert count(m,'site_snmp_observations')==0
    m.db.conn.execute('DROP TRIGGER reject_history'); m.db.conn.commit()
    assert send(s,cfg,payload)=={'ack':1}
    assert m.inv.get_interfaces('sw') and count(m,'site_snmp_pending')==0


def test_offline_vendor_history_never_advances_alerts(setup):
    m,s,cfg=setup
    t=time.time()-10
    j=assignment(s,cfg)['system']
    send(s,cfg,samples(j,result('system',facts()),t))
    v=assignment(s,cfg)['vendor']
    send(s,cfg,samples(v,result('vendor',[[CPU,'10']]),t+1,2))
    current=m.channels.for_device('sw','vendor.fortigate.cpu','')
    alerts=m.db.list_operational_alerts(state='OPEN',device='sw')
    send(s,cfg,samples(j,result('system',facts()),t-500,3))
    old=samples(v,result('vendor',[[CPU,'99']]),t-480,4)
    send(s,cfg,old)
    assert m.channels.for_device('sw','vendor.fortigate.cpu','')==current
    assert m.db.list_operational_alerts(state='OPEN',device='sw')==alerts
    n=m.db.conn.execute("SELECT COUNT(*) AS n FROM sensor_channel_samples WHERE device='sw' AND sensor_type='vendor.fortigate.cpu' AND observed_at=?",(t-480,)).fetchone()['n']
    assert n==1
    before=count(m,'sensor_channel_samples')
    send(s,cfg,old)
    assert count(m,'sensor_channel_samples')==before


def test_offline_interface_counter_and_unknown_break(setup):
    m,s,cfg=setup
    j=assignment(s,cfg)['interfaces']
    t=time.time()-600
    r=row(in_hc_octets=2**63+1000,out_hc_octets=2**63+2000)
    r2=dict(r,in_hc_octets=r['in_hc_octets']+1000,out_hc_octets=r['out_hc_octets']+1000,uptime_ticks=r['uptime_ticks']+1000)
    send(s,cfg,samples(j,result('interfaces',[r]),t))
    send(s,cfg,samples(j,result('interfaces',[r2]),t+10,2))
    assert not m.inv.get_interfaces('sw')
    def payload(ts):
        return json.loads(m.db.conn.execute("SELECT payload FROM sensor_channel_samples WHERE sensor_type='interface.status' AND observed_at=?",(ts,)).fetchone()['payload'])
    assert payload(t+10)['values']['in_bps']==800
    send(s,cfg,samples(j,site_snmp.unknown('interfaces'),t+20,3))
    r3=dict(r2,in_hc_octets=r2['in_hc_octets']+1000,uptime_ticks=r2['uptime_ticks']+2000)
    send(s,cfg,samples(j,result('interfaces',[r3]),t+30,4))
    assert payload(t+30)['values']['in_bps'] is None
    assert not m.inv.get_interfaces('sw')
    assert count(m,'site_snmp_history')==4


def test_archive_capacity_and_age_cleanup(setup,monkeypatch):
    m,s,cfg=setup
    monkeypatch.setattr(site,'ARCHIVE_ROWS',2)
    j=assignment(s,cfg)['system']; t=time.time()-30
    for i in range(3):
        send(s,cfg,samples(j,result('system',facts()),t+i,i+1))
    assert count(m,'site_snmp_history')==2
    assert m.db.conn.execute('SELECT capacity_evicted FROM site_snmp_history_stats WHERE site=?',('branch',)).fetchone()['capacity_evicted']==1
    assert site.prune_history(m,now=t+8*86400)==2
    assert count(m,'site_snmp_history')==0
    assert m.inv.get_facts('sw')['last_polled']==t+2


def test_locked_vault_does_not_ack_or_retire_pending(setup,monkeypatch):
    m,s,cfg=setup
    j=assignment(s,cfg)['system']; payload=samples(j,result('system',facts()),time.time()-2)
    m._vault_unlocked=False
    with pytest.raises(site.SiteSNMPUnavailable):
        send(s,cfg,payload)
    assert s.all()[0]['last_seq']==0
    m._vault_unlocked=True
    project=site._project_one
    def fail(*args):
        raise RuntimeError('retry me')
    monkeypatch.setattr(site,'_project_one',fail)
    with pytest.raises(RuntimeError,match='retry me'):
        send(s,cfg,payload)
    m._vault_unlocked=False
    monkeypatch.setattr(site,'_project_one',project)
    s.project('branch')
    assert count(m,'site_snmp_pending')==1
    m._vault_unlocked=True
    s.project('branch')
    assert count(m,'site_snmp_pending')==0
    assert count(m,'site_snmp_history')==1


def test_disk_reserve_keeps_complete_pending_without_current_change(setup,monkeypatch):
    m,s,cfg=setup
    j=assignment(s,cfg)['system']; payload=samples(j,result('system',facts()),time.time()-2)
    monkeypatch.setattr('netconfig.history_policy.history_space_available',lambda conn:False)
    with pytest.raises(site.SiteSNMPUnavailable,match='disk reserve'):
        send(s,cfg,payload)
    assert not m.inv.get_facts('sw') and count(m,'site_snmp_pending')==1
    monkeypatch.setattr('netconfig.history_policy.history_space_available',lambda conn:True)
    assert send(s,cfg,payload)=={'ack':1}
    assert m.inv.get_facts('sw') and count(m,'site_snmp_pending')==0


def test_rotation_retires_pending_without_new_epoch_projection(setup,monkeypatch):
    m,s,cfg=setup
    j=assignment(s,cfg)['system']; payload=samples(j,result('system',facts()),time.time()-2)
    run=site._project_one
    def fail(*a):
        raise RuntimeError('injected')
    monkeypatch.setattr(site,'_project_one',fail)
    with pytest.raises(RuntimeError,match='injected'):
        send(s,cfg,payload)
    assert count(m,'site_snmp_pending')==1
    new=s.configure('branch','Branch',['sw'],'test'); new['instance']='c'*32
    monkeypatch.setattr(site,'_project_one',run)
    assert count(m,'site_snmp_pending')==0 and not m.inv.get_facts('sw')
    archived=m.db.conn.execute('SELECT disposition,generation FROM site_snmp_history').fetchone()
    assert archived['disposition']=='retired' and archived['generation']==cfg['generation']
    assert assignment(s,new)['system']['key']!=j['key']


def historical_payload(m, kind, ts):
    return json.loads(m.db.conn.execute("SELECT payload FROM sensor_channel_samples WHERE device='sw' AND sensor_type=? AND observed_at=?", (kind,ts)).fetchone()['payload'])


def test_late_interface_history_revises_only_successor_and_unknown_gap(setup):
    m,s,cfg=setup
    j=assignment(s,cfg)['interfaces']; t=time.time()-600
    first=row(in_hc_octets=2**63+1000,out_hc_octets=2**63+1000)
    def r(delta, seconds):
        return dict(first,in_hc_octets=first['in_hc_octets']+delta,out_hc_octets=first['out_hc_octets']+delta,uptime_ticks=first['uptime_ticks']+seconds*100)
    send(s,cfg,samples(j,result('interfaces',[first]),t))
    send(s,cfg,samples(j,result('interfaces',[r(3000,30)]),t+30,2))
    assert historical_payload(m,'interface.status',t+30)['values']['in_bps']==800
    send(s,cfg,samples(j,result('interfaces',[r(500,10)]),t+10,3))
    assert historical_payload(m,'interface.status',t+10)['values']['in_bps']==400
    assert historical_payload(m,'interface.status',t+30)['values']['in_bps']==1000
    send(s,cfg,samples(j,site_snmp.unknown('interfaces'),t+20,4))
    gap=historical_payload(m,'interface.status',t+20)
    assert all(v is None for v in gap['values'].values())
    assert historical_payload(m,'interface.status',t+30)['values']['in_bps'] is None
    assert not m.inv.get_interfaces('sw')
    assert not m.db.list_operational_alerts(state='OPEN',device='sw')
    assert count(m,'sensor_channel_samples')==4
    send(s,cfg,samples(j,site_snmp.unknown('interfaces'),t+20,4))
    assert count(m,'sensor_channel_samples')==4


def test_offline_vendor_unknown_preserves_current_and_uses_prior_schema(setup):
    m,s,cfg=setup
    t=time.time()-600
    j=assignment(s,cfg)['system']
    send(s,cfg,samples(j,result('system',facts()),time.time()-10))
    v=assignment(s,cfg)['vendor']
    send(s,cfg,samples(j,result('system',facts()),t,2))
    send(s,cfg,samples(v,result('vendor',[[CPU,'10']]),t+1,3))
    send(s,cfg,samples(v,result('vendor',[[CPU,'99']]),time.time()-5,4))
    before=m.channels.for_device('sw','vendor.fortigate.cpu','')
    alerts=m.db.list_operational_alerts(state='OPEN',device='sw')
    send(s,cfg,samples(v,site_snmp.unknown('vendor'),t+2,5))
    assert historical_payload(m,'vendor.fortigate.cpu',t+2)['values']['value'] is None
    assert m.channels.for_device('sw','vendor.fortigate.cpu','')==before
    assert m.db.list_operational_alerts(state='OPEN',device='sw')==alerts


def test_late_unknown_does_not_rewrite_live_history(setup):
    m,s,cfg=setup
    t=time.time()-30
    j=assignment(s,cfg)['interfaces']; a=row(in_hc_octets=1000,out_hc_octets=1000)
    send(s,cfg,samples(j,result('interfaces',[a]),t))
    b=dict(a,in_hc_octets=3000,out_hc_octets=3000,uptime_ticks=a['uptime_ticks']+2000)
    send(s,cfg,samples(j,result('interfaces',[b]),t+20,2))
    before=historical_payload(m,'interface.status',t+20)
    current=m.channels.for_device('sw','interface.status','1')
    send(s,cfg,samples(j,site_snmp.unknown('interfaces'),t+10,3))
    assert historical_payload(m,'interface.status',t+20)==before
    assert m.channels.for_device('sw','interface.status','1')==current


def test_authoritative_zero_interface_snapshot_clears_only_interface_tables(setup):
    m,s,cfg=setup
    j=assignment(s,cfg)['interfaces']; t=time.time()-10
    send(s,cfg,samples(j,result('interfaces',[row()]),t))
    assert m.inv.get_interfaces('sw') and m.db.get_topology_interfaces('sw')
    send(s,cfg,samples(j,site_snmp.unknown('interfaces'),t+1,2))
    assert m.inv.get_interfaces('sw') and m.db.get_topology_interfaces('sw')
    empty=result('interfaces',[])
    with pytest.raises(ValueError):
        site_snmp.validate_result(j,empty)
    empty[0]['empty_proof']=dict(if_number_before=0,if_number_after=0,uptime_before=6000,uptime_after=6100)
    send(s,cfg,samples(j,empty,t+2,3))
    assert not m.inv.get_interfaces('sw') and not m.db.get_topology_interfaces('sw')
    assert site.marker(m,'sw','interfaces')['observed_at']==t+2
    assert site._canonical_latest(m,'sw','interfaces')==t+2
    send(s,cfg,samples(j,result('interfaces',[row()]),t+1.5,4))
    assert not m.inv.get_interfaces('sw') and not m.db.get_topology_interfaces('sw')
    assert m.interface_channels.current('sw','interface.status','1')['state']=='paused'


def test_duplicate_timestamp_predecessor_breaks_retained_history_rate(setup):
    m,s,cfg=setup
    j=assignment(s,cfg)['interfaces']; t=time.time()-500
    a=row(in_hc_octets=1000,out_hc_octets=1000)
    b=dict(a,in_hc_octets=2000,out_hc_octets=2000,uptime_ticks=a['uptime_ticks']+1000)
    send(s,cfg,samples(j,result('interfaces',[a]),t))
    send(s,cfg,samples(j,result('interfaces',[b]),t+10,2))
    assert historical_payload(m,'interface.status',t+10)['values']['in_bps']==800
    send(s,cfg,samples(j,result('interfaces',[dict(a,in_hc_octets=1500)]),t,3))
    assert historical_payload(m,'interface.status',t+10)['values']['in_bps'] is None
    assert count(m,'sensor_channel_samples')==2


def test_manual_primary_transfer_refuses_wrong_vault_and_fences_owner(setup,monkeypatch,tmp_path):
    """Actual SQLite transaction/real encrypted Vault; PG policy is simulated."""
    from types import SimpleNamespace
    from pathlib import Path
    from netconfig.vault import Vault
    import shutil
    m,s,cfg=setup
    root=Path(m.paths.home)/'.ha-storage';root.mkdir(exist_ok=True)
    storage_id='1'*64;(root/'identity').write_text(storage_id)
    runtime=SimpleNamespace(status={'ready':True,'last_heartbeat':time.monotonic()},verified_storage=True,storage_id=storage_id)
    m.ha_runtime=runtime
    proof=site.authority_proof(m)
    assert proof and len(proof[1])==64
    conn=m.db.conn
    conn.execute('CREATE TABLE optional_ha_owner(id INTEGER PRIMARY KEY,primary_node TEXT NOT NULL)')
    conn.execute('INSERT INTO optional_ha_owner VALUES(1,?)',('primary',))
    conn.execute('CREATE TABLE optional_feature_controls(feature TEXT PRIMARY KEY,enabled INTEGER NOT NULL)')
    conn.execute("INSERT INTO optional_feature_controls VALUES('site_snmp',1)")
    conn.commit()
    # Keep real SQLite transaction mechanics; exercise PostgreSQL policy SQL.
    m.db.dialect='postgres'
    m.cluster_owner_id='primary'
    from netconfig.site_contract import CONTRACT
    monkeypatch.setattr("netconfig.site_contract.fence_ready",lambda conn:True)  # Native catalog/trigger qualification is separate.
    m.cluster_node_id='primary';m.cluster_instance_id='primary-instance'
    conn.execute('DELETE FROM cluster_nodes')
    conn.execute('CREATE TABLE site_controller_contracts(node_id TEXT PRIMARY KEY,instance_id TEXT NOT NULL,contract TEXT NOT NULL)')
    for node in ('primary','secondary'):
        m.db.register_cluster_node(node,node,1,time.time(),instance_id=node+'-instance')
        conn.execute('INSERT INTO site_controller_contracts VALUES(?,?,?)',(node,node+'-instance',CONTRACT))
    conn.commit()
    with site.write_transaction(conn):
        site.publish_authority_proof(m,conn,proof)
    other_vault=Vault(str(tmp_path/'other-vault'));other_vault.create('different-test-password',iters=1000)
    other=SimpleNamespace(db=m.db,cluster_owner_id='secondary',cluster_node_id='secondary',cluster_instance_id='secondary-instance',_vault_unlocked=True,vault=other_vault,ha_runtime=runtime,paths=m.paths)
    with pytest.raises(ValueError,match='transfer refused'):
        site.select_primary(other)
    assert site.is_authority(m) and not site.is_authority(other)
    shutil.copyfile(m.vault.path,other_vault.path)
    other_vault.unlock('fixture-only-password')
    assert site.authority_proof(other)==proof
    runtime.storage_id='2'*64
    with pytest.raises(ValueError,match='transfer refused'):
        site.select_primary(other)
    runtime.storage_id=storage_id
    # Rotation after the old witness makes a different Vault revision ineligible.
    other_vault.set_secret('different-ref',community='different-test-value')
    with pytest.raises(ValueError,match='transfer refused'):
        site.select_primary(other)
    shutil.copyfile(m.vault.path,other_vault.path);other_vault.unlock('fixture-only-password')
    site.select_primary(other)
    assert site.is_authority(other) and not site.is_authority(m)
    assert conn.execute('SELECT owner FROM site_snmp_authority_witness WHERE id=1').fetchone()['owner']=='secondary'
    with pytest.raises(site.SiteSNMPUnavailable):
        site.require_authority(m)
    m.db.dialect='sqlite'


def test_late_history_repair_failure_rolls_back_and_retries(setup):
    m,s,cfg=setup
    j=assignment(s,cfg)['interfaces']; t=time.time()-600
    a=row(in_hc_octets=1000,out_hc_octets=1000)
    b=dict(a,in_hc_octets=3000,out_hc_octets=3000,uptime_ticks=a['uptime_ticks']+2000)
    send(s,cfg,samples(j,result('interfaces',[a]),t))
    send(s,cfg,samples(j,result('interfaces',[b]),t+20,2))
    before=historical_payload(m,'interface.status',t+20)
    m.db.conn.execute("CREATE TRIGGER reject_revision BEFORE UPDATE ON sensor_channel_samples BEGIN SELECT RAISE(ABORT,'injected revision failure'); END")
    m.db.conn.commit()
    late=samples(j,site_snmp.unknown('interfaces'),t+10,3)
    with pytest.raises(Exception,match='injected revision failure'):
        send(s,cfg,late)
    assert count(m,'site_snmp_pending')==1 and count(m,'site_snmp_history')==2
    assert count(m,'sensor_channel_samples')==2
    assert historical_payload(m,'interface.status',t+20)==before
    m.db.conn.execute('DROP TRIGGER reject_revision');m.db.conn.commit()
    assert send(s,cfg,late)=={'ack':3}
    assert count(m,'site_snmp_pending')==0 and count(m,'site_snmp_history')==3
    assert historical_payload(m,'interface.status',t+20)['values']['in_bps'] is None


@pytest.mark.parametrize('category,legacy,modern,getter',[
    ('ip_neighbors','ipNetToMediaTable','ipNetToPhysicalTable','get_ip_neighbors'),
    ('vlan_fdb','BRIDGE-MIB','Q-BRIDGE-MIB','get_vlan_fdb'),
])
def test_legacy_fallback_does_not_erase_richer_snapshot(setup,category,legacy,modern,getter):
    m,s,cfg=setup
    j=assignment(s,cfg)[category]
    t=time.time()-10
    if category=='ip_neighbors':
        original=dict(ip='2001:db8::1',address_family='ipv6',mac='aa:bb:cc:dd:ee:ff',ifindex='1',ifdescr='',neighbor_type='dynamic',state='reachable',source=modern)
        fallback=dict(original,ip='192.0.2.9',address_family='ipv4',source=legacy)
    else:
        original=dict(vlan_id='10',fdb_id='10',mac='aa:bb:cc:dd:ee:ff',bridge_port='1',ifindex='1',ifdescr='',status='learned',source=modern)
        fallback=dict(original,vlan_id='',fdb_id='',source=legacy)
    assert send(s,cfg,samples(j,result(category,[original]),t))=={'ack':1}
    old=getattr(m.db,getter)('sw')
    assert send(s,cfg,samples(j,result(category,[fallback]),t+1,2))=={'ack':2}
    assert getattr(m.db,getter)('sw')==old
    latest=m.db.conn.execute('SELECT status,projected FROM site_snmp_observations WHERE category=?',(category,)).fetchone()
    assert latest['status']=='observed' and latest['projected']==-1
    assert m.db.conn.execute('SELECT disposition FROM site_snmp_history WHERE seq=2').fetchone()['disposition']=='lower_fidelity'
    assert site.observation_source(m,{'name':'sw'},category,t) is None
    assert count(m,'site_snmp_pending')==0
    assert send(s,cfg,samples(j,result(category,[original]),t+2,3))=={'ack':3}
    assert getattr(m.db,getter)('sw')[0]['ts']==t+2


@pytest.mark.parametrize('category',['lldp','cdp'])
def test_partial_neighbor_parse_preserves_prior_protocol_rows(setup,category):
    m,s,cfg=setup
    j=assignment(s,cfg)[category]
    t=time.time()-10
    if category=='lldp':
        good={'remote':[[topology.LLDP_COLUMNS['sys_name']+'.0.1.1','old-name'],[topology.LLDP_COLUMNS['port_id']+'.0.1.1','port1']],'local':[]}
        partial=copy.deepcopy(good)
        partial['remote'].append([topology.LLDP_COLUMNS['port_desc']+'.0.2.1','no identity'])
    else:
        good=[[topology.CDP_CACHE_BASE+'.6.1.1','old-name'],[topology.CDP_CACHE_BASE+'.7.1.1','port1']]
        partial=copy.deepcopy(good)+[[topology.CDP_CACHE_BASE+'.7.2.1','no identity']]
    send(s,cfg,samples(j,result(category,good),t))
    old=m.db.get_neighbors('sw')
    assert len(old)==1
    assert send(s,cfg,samples(j,result(category,partial),t+1,2))=={'ack':2}
    assert m.db.get_neighbors('sw')==old
    assert m.db.conn.execute('SELECT disposition FROM site_snmp_history WHERE seq=2').fetchone()['disposition']=='unparseable'
    anchor=site.topology_history_detail(m,'branch',cfg['generation'],2)
    assert next(x for x in site.historical_adjacency(m,anchor) if x['category']==category)['edges']==[]


def test_historical_adjacency_epoch_cutoff_and_unknown(setup):
    m,s,cfg=setup
    jobs=assignment(s,cfg)
    t=time.time()-20
    lldp={'remote':[[topology.LLDP_COLUMNS['sys_name']+'.0.1.1','historical-name'],[topology.LLDP_COLUMNS['port_id']+'.0.1.1','port1']],'local':[]}
    cdp=[[topology.CDP_CACHE_BASE+'.6.1.1','cdp-name'],[topology.CDP_CACHE_BASE+'.7.1.1','port2']]
    send(s,cfg,samples(jobs['lldp'],result('lldp',lldp),t))
    send(s,cfg,samples(jobs['cdp'],result('cdp',cdp),t+1,2))
    send(s,cfg,samples(jobs['lldp'],site_snmp.unknown('lldp'),t+2,3))
    a=site.topology_history_detail(m,'branch',cfg['generation'],2)
    edges=site.historical_adjacency(m,a)
    assert [x['state'] for x in edges]==['observed','observed']
    assert edges[0]['edges'][0]['sys_name']=='historical-name'
    assert edges[0]['observed_at']==t and edges[1]['observed_at']==t+1
    a=site.topology_history_detail(m,'branch',cfg['generation'],3)
    edges=site.historical_adjacency(m,a)
    assert edges[0]['state']=='unavailable' and not edges[0]['edges']
    assert edges[1]['state']=='observed'
    assert [x['state'] for x in site.historical_adjacency(m,dict(a,instance='wrong'))]==['missing','missing']
    # Equal-time samples are ambiguous, including repeats with another sequence.
    m.db.conn.execute('INSERT INTO site_snmp_history(site,generation,instance,device,category,job_key,observed_at,seq,body,status,disposition) SELECT site,generation,instance,device,category,job_key,observed_at,99,body,status,disposition FROM site_snmp_history WHERE seq=2')
    m.db.conn.commit()
    assert site.historical_adjacency(m,a)[1]['state']=='conflicting'
