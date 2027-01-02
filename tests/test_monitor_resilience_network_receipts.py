"""Central stored evidence only: no live SNMP, SSH or external network calls."""
import copy
import time
import pytest
from netconfig import monitor_persistence as p, monitor_schedule, snmp, topology
from netconfig.stop_checks import SNMP_BUNDLE_KEY
from test_monitor_resilience import m, count
from test_web_ux import _device, console


def pair(ip='192.0.2.10', mac='00:11:22:33:44:55'):
    return {'ip_neighbors':[{'ip':ip,'mac':mac,'address_family':'ipv4','ifindex':'1','source':'fixture'}],
            'vlan_fdb':[{'mac':mac,'vlan_id':'10','fdb_id':'10','bridge_port':'1','ifindex':'1','ifdescr':'eth1','source':'fixture'}]}


def neighbor(protocol, name='fixture'):
    return [{'protocol':protocol,'local_port':'eth1','local_port_num':'1','sys_name':name,'port_id':'p1'}]


def current(m,category):
    return m.db.latest_monitor_results('sw',[('snmp_raw',category)])[('snmp_raw',category)]


def save(m,dev,category,payload,stamp,token,proof=None):
    return p.persist_snmp_raw(m,dev,category,payload,observed_at=stamp,sample_token=token,credential_proof=proof)


def test_pair_receipt_and_legacy_views_atomic(m,monkeypatch):
    _device(m,'sw','192.0.2.1',snmp_version='v2c');dev=m.inv.get('sw');stamp=time.time()-20
    assert save(m,dev,'network_tables',pair(),stamp,'one') is True
    assert m.db.get_arp('sw')[0]['ts']==m.db.get_ip_neighbors('sw')[0]['ts']==stamp
    assert m.db.get_mac_table('sw')[0]['ts']==m.db.get_vlan_fdb('sw')[0]['ts']==stamp
    assert save(m,dev,'network_tables',copy.deepcopy(pair()),stamp,'one') is None
    assert count(m,'monitor_skipped_receipts')==1
    with pytest.raises(ValueError,match='Conflicting'):
        save(m,dev,'network_tables',pair('192.0.2.20'),stamp,'one')
    prior=[m.db.get_ip_neighbors('sw'),m.db.get_vlan_fdb('sw'),m.db.get_arp('sw'),m.db.get_mac_table('sw'),current(m,'network_tables')]
    orig=m.db.set_mac_table
    def fail(*args,**kwargs):
        orig(*args,**kwargs);raise OSError('fixture write failure')
    monkeypatch.setattr(m.db,'set_mac_table',fail)
    with pytest.raises(OSError):
        save(m,dev,'network_tables',pair('192.0.2.20'),stamp+1,'two')
    assert prior==[m.db.get_ip_neighbors('sw'),m.db.get_vlan_fdb('sw'),m.db.get_arp('sw'),m.db.get_mac_table('sw'),current(m,'network_tables')]
    assert count(m,'monitor_skipped_receipts')==1
    monkeypatch.setattr(m.db,'set_mac_table',orig)
    assert save(m,dev,'network_tables',pair('192.0.2.20'),stamp+1,'two') is True
    assert m.db.get_arp('sw')[0]['ip']=='192.0.2.20'


def test_empty_pair_preserves_rows_and_fences_older(m):
    _device(m,'sw','192.0.2.1',snmp_version='v2c');dev=m.inv.get('sw');stamp=time.time()-20
    save(m,dev,'network_tables',pair(),stamp,'one')
    prior=[m.db.get_ip_neighbors('sw'),m.db.get_vlan_fdb('sw')]
    empty={'ip_neighbors':[],'vlan_fdb':[]}
    save(m,dev,'network_tables',empty,stamp+2,'empty')
    assert prior==[m.db.get_ip_neighbors('sw'),m.db.get_vlan_fdb('sw')]
    assert current(m,'network_tables')['quality']=='unknown'
    assert current(m,'network_tables')['last_valid_ts']==stamp
    assert save(m,dev,'network_tables',empty,stamp+2,'empty') is None
    with pytest.raises(ValueError,match='Older'):
        save(m,dev,'network_tables',pair(),stamp+1,'late')


def test_partial_pair_does_not_erase_or_refresh_missing_family(m):
    _device(m,'sw','192.0.2.1',snmp_version='v2c');dev=m.inv.get('sw');stamp=time.time()-20
    save(m,dev,'network_tables',pair(),stamp,'one')
    new=pair('192.0.2.20');new['vlan_fdb']=[]
    save(m,dev,'network_tables',new,stamp+1,'partial')
    assert m.db.get_ip_neighbors('sw')[0]['ts']==stamp+1
    assert m.db.get_vlan_fdb('sw')[0]['ts']==stamp
    assert m.db.get_mac_table('sw')[0]['ts']==stamp
    assert current(m,'network_tables')['quality']=='unknown'


def test_protocol_receipts_and_empty_preserve_other_protocol(m):
    _device(m,'sw','192.0.2.1',snmp_version='v2c');dev=m.inv.get('sw');stamp=time.time()-20
    save(m,dev,'lldp',neighbor('lldp'),stamp,'lldp-1')
    save(m,dev,'cdp',neighbor('cdp'),stamp,'cdp-1')
    assert {r['protocol'] for r in m.db.get_neighbors('sw')}=={'lldp','cdp'}
    save(m,dev,'lldp',[],stamp+2,'empty')
    assert len(m.db.get_neighbors('sw'))==2
    assert current(m,'lldp')['quality']=='unknown'
    assert current(m,'cdp')['quality']=='valid'
    with pytest.raises(ValueError,match='Older'):
        save(m,dev,'lldp',neighbor('lldp'),stamp+1,'late')
    with pytest.raises(ValueError,match='Invalid central adjacency'):
        save(m,dev,'lldp',neighbor('cdp'),stamp+3,'wrong')


def test_network_capacity_refusal_is_atomic(m,monkeypatch):
    _device(m,'sw','192.0.2.1',snmp_version='v2c');dev=m.inv.get('sw');stamp=time.time()-20
    save(m,dev,'network_tables',pair(),stamp,'one');monkeypatch.setattr(p,'MAX_COMPACT_RECEIPTS',1)
    with pytest.raises(p.EvidenceCapacityExceeded):
        save(m,dev,'network_tables',pair('192.0.2.20'),stamp+1,'two')
    assert count(m,'monitor_skipped_receipts')==1 and m.db.get_arp('sw')[0]['ip']=='192.0.2.10'
    assert current(m,'network_tables')['ts']==stamp


def test_credential_rotation_and_aba_refused(m):
    m.vault.create('fixture-master-password',iters=10000);m.unlock_vault('fixture-master-password')
    m.vault.set_secret('snmp-fixture',community='fixture-one')
    _device(m,'sw','192.0.2.1',snmp_version='v2c',snmp_ref='snmp-fixture')
    dev=m.inv.get('sw');stamp=time.time()-20; proof=p.central_credential_proof(m,dev,('snmp_ref',))
    with pytest.raises(ValueError,match='proof required'):
        save(m,dev,'network_tables',pair(),stamp,'absent')
    save(m,dev,'network_tables',pair(),stamp,'one',proof)
    m.vault.set_secret('snmp-fixture',community='fixture-two')
    m.vault.set_secret('snmp-fixture',community='fixture-one')
    with pytest.raises(ValueError,match='credential changed'):
        save(m,dev,'network_tables',pair('192.0.2.20'),stamp+1,'two',proof)
    assert m.db.get_arp('sw')[0]['ip']=='192.0.2.10'
    fresh=p.central_credential_proof(m,dev,('snmp_ref',)); assert fresh!=proof
    save(m,dev,'network_tables',pair('192.0.2.20'),stamp+1,'two',fresh)
    for table in ('monitor_current_results','monitor_skipped_receipts'):
        text=str([dict(r) for r in m.db.conn.execute('SELECT * FROM '+table)])
        assert 'fixture-one' not in text and 'fixture-two' not in text and proof[0][1] not in text and fresh[0][1] not in text


def test_cdp_enable_credential_revocation(m):
    m.vault.create('fixture-master-password',iters=10000);m.unlock_vault('fixture-master-password')
    m.vault.set_secret('login',username='fixture',password='fixture-login');m.vault.set_secret('enable',password='fixture-enable')
    _device(m,'sw','192.0.2.1',secret_ref='login',enable_ref='enable');dev=m.inv.get('sw');stamp=time.time()-20
    proof=p.central_credential_proof(m,dev,('secret_ref','enable_ref'))
    save(m,dev,'cdp',neighbor('cdp'),stamp,'one',proof)
    m.vault.set_secret('enable',password='changed')
    with pytest.raises(ValueError,match='credential changed'):
        save(m,dev,'cdp',neighbor('cdp','changed'),stamp+1,'two',proof)
    assert m.db.get_neighbors('sw')[0]['sys_name']=='fixture'


def test_public_discovery_respects_same_bundle_claim_and_empty(m,monkeypatch):
    _device(m,'sw','192.0.2.1',snmp_version='v2c');dev=m.inv.get('sw');stamp=time.time()-20
    save(m,dev,'lldp',neighbor('lldp'),stamp,'old')
    calls=[]
    monkeypatch.setattr(snmp,'walk_subtree',lambda *a,**k:calls.append(a) or [])
    monkeypatch.setattr(m,'_refresh_topology_identity',lambda *a,**k:None)
    assert monitor_schedule.claim_check(m,'sw',SNMP_BUNDLE_KEY)
    try:
        assert m.discover_neighbors('sw')==[] and not calls
    finally:
        monitor_schedule.release_check(m,'sw',SNMP_BUNDLE_KEY)
    assert m.discover_neighbors('sw')==[] and len(calls)==2
    assert m.db.get_neighbors('sw')[0]['ts']==stamp and current(m,'lldp')['quality']=='unknown'


def test_system_inflight_credential_change_refuses_raw_write(m,monkeypatch):
    m.vault.create('fixture-master-password',iters=10000);m.unlock_vault('fixture-master-password')
    m.vault.set_secret('snmp-fixture',community='fixture-one')
    _device(m,'sw','192.0.2.1',snmp_version='v2c',snmp_ref='snmp-fixture')
    def poll(*a,**k):
        m.vault.set_secret('snmp-fixture',community='fixture-two')
        return {'reachable':True,'sysname':'fixture'}
    monkeypatch.setattr(snmp,'poll_system',poll)
    result=m.snmp_poll('sw',interfaces=False)
    assert not result['ok'] and not result['raw_system_saved'] and count(m,'monitor_skipped_receipts')==0
    assert not m.inv.get_facts('sw')


def test_safe_vendor_and_network_collection_ui(console):
    m=console.m;_device(m,'sw','192.0.2.1',snmp_version='v2c');dev=m.inv.get('sw');stamp=time.time()-20
    m.db.set_mib_values('sw',[],roots=1,error='legacy-sensitive-fixture')
    save(m,dev,'network_tables',{'ip_neighbors':[],'vlan_fdb':[]},stamp,'empty')
    code,_,body=console.request('GET','/snmp?device=sw',token=console.session())
    assert code==200 and 'legacy-sensitive-fixture' not in body and 'Legacy vendor diagnostic is unclassified' in body
    assert 'Network evidence collection' in body and 'Inconclusive' in body


def test_retained_empty_rows_not_current_after_new_watermark(m):
    _device(m,'sw','192.0.2.1',snmp_version='v2c');dev=m.inv.get('sw');stamp=time.time()-20
    save(m,dev,'network_tables',pair(),stamp,'one')
    save(m,dev,'lldp',neighbor('lldp'),stamp,'lldp')
    save(m,dev,'cdp',neighbor('cdp'),stamp,'cdp')
    assert m.current_arp('sw') and len(m.topology('sw'))==2
    new=pair('192.0.2.20');new['vlan_fdb']=[]
    save(m,dev,'network_tables',new,stamp+1,'partial')
    save(m,dev,'lldp',[],stamp+1,'empty')
    assert m.db.get_mac_table('sw') and len(m.db.get_neighbors('sw'))==2
    assert m.current_arp('sw')[0]['ip']=='192.0.2.20'
    assert m.current_evidence(m.db.get_mac_table('sw'),'vlan_fdb')==[]
    assert {r['protocol'] for r in m.topology('sw')}=={'cdp'}


def test_named_raw_success_requires_current_proof(m):
    m.vault.create('fixture-master-password',iters=10000);m.unlock_vault('fixture-master-password')
    m.vault.set_secret('snmp-fixture',community='fixture-one')
    _device(m,'sw','192.0.2.1',snmp_version='v2c',snmp_ref='snmp-fixture');dev=m.inv.get('sw');stamp=time.time()-20
    with pytest.raises(ValueError,match='proof required'):
        save(m,dev,'system',{'reachable':True},stamp,'no-proof')
    save(m,dev,'system',{'reachable':False,'error':'AUTH_FAILED'},stamp,'preflight')
    proof=p.central_credential_proof(m,dev,('snmp_ref',))
    save(m,dev,'system',{'reachable':True},stamp+1,'success',proof)
    assert m.inv.get_facts('sw')['reachable']


def projection(m, value):
    m.sensors.upsert('fixture.aggregate',value=value,status='OK')
    m.channels.record(sensor_type='fixture.channel',device='sw',resource='port',
        definitions=[{'id':'value','label':'Value','type':'number','unit':'%','required':True}],
        values={'value':value},primary='value')


def projection_gaps(m):
    return [dict(r) for r in m.db.conn.execute('SELECT * FROM monitor_projection_history_gaps ORDER BY start_ts,scope')]


def test_projection_gap_actual_counts_and_recovery(console,monkeypatch):
    from netconfig import sensor, sensor_channels
    m=console.m;_device(m,'sw','192.0.2.1',snmp_version='v2c')
    for module in (p,sensor,sensor_channels):
        monkeypatch.setattr(module,'history_space_available',lambda _:False)
    before=(count(m,'sensor_observations'),count(m,'sensor_channel_samples'))
    for v in (1,2):
        p.central_aggregate_projection(m,lambda v=v:projection(m,v))
    assert before==(count(m,'sensor_observations'),count(m,'sensor_channel_samples'))
    gaps=projection_gaps(m); assert len(gaps)==2 and all(r['end_ts'] is None for r in gaps)
    assert [(r['device'],r['scalar_skipped'],r['channel_skipped']) for r in sorted(gaps,key=lambda r:r['device'])]==[('',2,0),('sw',0,2)]
    code,_,body=console.request('GET','/snmp?device=sw',token=console.session())
    assert code==200 and 'Derived monitoring history gaps' in body and '2 Channel rows skipped' in body
    for module in (p,sensor,sensor_channels):
        monkeypatch.setattr(module,'history_space_available',lambda _:True)
    p.central_aggregate_projection(m,lambda:projection(m,3))
    assert all(r['end_ts']>=r['start_ts'] for r in projection_gaps(m))
    assert count(m,'sensor_observations')>before[0] and count(m,'sensor_channel_samples')==before[1]+1
    monkeypatch.setattr(p,'history_space_available',lambda _:False)
    p.central_aggregate_projection(m,lambda:projection(m,4))
    assert len(projection_gaps(m))==4


def test_projection_gap_capacity_continues_current_with_overflow(m,monkeypatch):
    _device(m,'sw','192.0.2.1',snmp_version='v2c')
    monkeypatch.setattr(p,'history_space_available',lambda _:False)
    monkeypatch.setattr(p,'MAX_PROJECTION_GAPS',1)
    p.central_aggregate_projection(m,lambda:projection(m,1))
    assert len(projection_gaps(m))==1 and m.sensors.list(sensor_type='fixture.aggregate')
    assert count(m,'channel_sensors')==1
    overflow=dict(m.db.conn.execute('SELECT * FROM monitor_projection_gap_overflow').fetchone())
    assert overflow['scalar_skipped']+overflow['channel_skipped']==1
    assert not m.db.conn.central_history_paused and not m.db.conn.strict_site_projection


def test_projection_gap_idle_retention(m):
    from netconfig.history_maintenance import HistoryMaintenance
    from netconfig.history_policy import HISTORY_SECONDS
    now=time.time();old=now-HISTORY_SECONDS-10
    with m.db.conn.transaction():
        m.db.conn.execute('INSERT INTO monitor_projection_history_gaps VALUES(?,?,?,?,?,?)',('expired','',old-1,old,1,1))
        m.db.conn.execute('INSERT INTO monitor_projection_history_gaps VALUES(?,?,?,?,?,?)',('active','',old-1,None,1,1))
    result=HistoryMaintenance(m).run_once(now=now,postgres_history=False)
    assert result['monitor_projection_history_gaps']==1
    assert [r['scope'] for r in projection_gaps(m)]==['active']
