"""Local authority regressions, controlled responses; no external provider I/O."""
import json
import os
import time
import pytest
from netconfig import azure_health_adapter as az, cloud_read_adapter as cloud, monitor, monitor_persistence as p, monitor_schedule as sched, service_channels as svc
from netconfig.manager import Manager
from test_monitor_resilience import m, count
from test_monitor_resilience_network_receipts import projection, projection_gaps
from test_monitor_resilience_cycle_authority import bundle
from test_parity04_azure_health import PROFILE, ARM, DEVICE, KIND, TARGET, setup, result, payload
from test_adp21_cloud_read import CREDS, fake_http, json_response, oauth
from test_web_ux import _device, console

VAULT_PROFILE='AZ1@azure-health@'+ARM+'@R1'


def opt_in(m,monkeypatch):
    setup(m,monkeypatch)
    monkeypatch.setenv('NETCONFIG_AZURE_HEALTH_VAULT_BINDINGS',json.dumps({'AZ1':PROFILE}))
    monkeypatch.setenv('NETCONFIG_CLOUD_READ_BINDINGS',json.dumps({'AZ1':VAULT_PROFILE}))
    m.vault.create('fixture-master-password',iters=10000)
    m.unlock_vault('fixture-master-password')
    m.vault.set_secret('cloud-monitor-AZ1',cloud_profile=VAULT_PROFILE,cloud_credential=CREDS['azure'])
    return next(j for j in sched.jobs_for(m.inv.get(DEVICE)) if j['kind']==az.KIND)


def open_budget(m):
    m.db.conn.execute('UPDATE cloud_read_budget SET next_ts=0');m.db.conn.commit()


def test_legacy_vault_profile_worker_and_epoch(m,monkeypatch):
    job=opt_in(m,monkeypatch)
    material=az.reserve(m,job)
    assert set(r['provider'] for r in m.db.conn.execute('SELECT provider FROM cloud_read_budget'))=={'azure','microsoft_identity'}
    env=dict(os.environ);az.isolate_worker_env(env,job)
    assert 'NETCONFIG_AZURE_HEALTH_TOKEN_AZ1' not in env
    monkeypatch.setenv(cloud.ENV,material)
    calls=fake_http(monkeypatch,[json_response(oauth()),json_response(payload())])
    row=az.collect(job)
    assert row['status']=='normal' and len(calls)==2
    assert [c[0] for c in calls]==['login.microsoftonline.com','management.azure.com']
    assert calls[1][4]['Authorization']=='Bearer fixture-access-token'
    assert 'fixture-token' not in str(calls)
    assert 'fixture-secret' not in str(row) and 'fixture-access-token' not in str(row)
    assert json.loads(row['detail'])['epoch']==json.loads(material)['epoch']
    monitor.persist_results(m,m.inv.get(DEVICE),[row])
    original=m.channels.for_device(DEVICE,KIND,TARGET)
    assert svc.current(m,DEVICE,KIND,TARGET)['state']=='up'
    assert original['id']==m.channels.for_device(DEVICE,KIND,TARGET)['id']
    m.vault.set_secret('cloud-monitor-AZ1',cloud_profile=VAULT_PROFILE,cloud_credential=CREDS['azure'])
    assert svc.current(m,DEVICE,KIND,TARGET)['state']=='unknown'
    with pytest.raises(ValueError,match='credential authority changed'):
        monitor.persist_results(m,m.inv.get(DEVICE),[dict(row,sample_token='old-epoch-replay')])
    assert m.channels.for_device(DEVICE,KIND,TARGET)['id']==original['id']


def test_legacy_opt_in_refuses_old_token_and_old_observation(m,monkeypatch):
    setup(m,monkeypatch);monitor.persist_results(m,m.inv.get(DEVICE),[result()])
    old=m.channels.for_device(DEVICE,KIND,TARGET)
    assert svc.current(m,DEVICE,KIND,TARGET)['state']=='up'
    job=opt_in_existing(m,monkeypatch)
    assert svc.current(m,DEVICE,KIND,TARGET)['state']=='unknown'
    calls=fake_http(monkeypatch,[])
    assert az.collect(job)['detail']=='AUTH_FAILED' and not calls
    with pytest.raises(ValueError,match='credential authority changed'):
        monitor.persist_results(m,m.inv.get(DEVICE),[result()])
    monkeypatch.setenv('NETCONFIG_CLOUD_READ_BINDINGS','{}')
    assert not az.admitted(az.HOST,PROFILE)
    assert az.collect(job)['status']=='unknown' and not calls
    assert m.channels.for_device(DEVICE,KIND,TARGET)['id']==old['id']


def opt_in_existing(m,monkeypatch):
    monkeypatch.setenv('NETCONFIG_AZURE_HEALTH_VAULT_BINDINGS',json.dumps({'AZ1':PROFILE}))
    monkeypatch.setenv('NETCONFIG_CLOUD_READ_BINDINGS',json.dumps({'AZ1':VAULT_PROFILE}))
    m.vault.create('fixture-master-password',iters=10000);m.unlock_vault('fixture-master-password')
    m.vault.set_secret('cloud-monitor-AZ1',cloud_profile=VAULT_PROFILE,cloud_credential=CREDS['azure'])
    return next(j for j in sched.jobs_for(m.inv.get(DEVICE)) if j['kind']==az.KIND)


def test_legacy_vault_waiter_restart_and_rotation(m,monkeypatch,tmp_path):
    job=opt_in(m,monkeypatch);az.reserve(m,job)
    with pytest.raises(cloud.BudgetExhausted):
        az.reserve(m,job,enqueue_manual=True)
    old=dict(m.db.conn.execute('SELECT * FROM cloud_budget_waiters').fetchone())
    assert json.loads(old['buckets'])==['azure','microsoft_identity']
    assert old['credential_revision'] and old['manual_requested']==1
    other=Manager(str(tmp_path/'home'))
    try:
        open_budget(other)
        queued=cloud.reconcile_waiters(other,set(),now=time.time())[job['key']]
        with pytest.raises(cloud.VaultWait):
            az.reserve(other,queued,scheduled=True)
        assert dict(other.db.conn.execute('SELECT * FROM cloud_budget_waiters').fetchone())==old
        assert all(r[0]==0 for r in other.db.conn.execute('SELECT next_ts FROM cloud_read_budget'))
        other.unlock_vault('fixture-master-password')
        other.vault.set_secret('cloud-monitor-AZ1',cloud_profile=VAULT_PROFILE,cloud_credential=CREDS['azure'])
        with pytest.raises(cloud.ManualIntentGone):
            az.reserve(other,queued,scheduled=True)
        assert count(other,'cloud_budget_waiters')==0
        assert all(r[0]==0 for r in other.db.conn.execute('SELECT next_ts FROM cloud_read_budget'))
        assert json.loads(az.reserve(other,job))['profile']==VAULT_PROFILE
    finally:
        other.close()


def test_legacy_vault_waiter_bucket_mismatch_refused(m,monkeypatch):
    job=opt_in(m,monkeypatch);az.reserve(m,job)
    with pytest.raises(cloud.BudgetExhausted):
        az.reserve(m,job,enqueue_manual=True)
    queued=cloud.reconcile_waiters(m,set(),now=time.time())[job['key']]
    m.db.conn.execute('UPDATE cloud_budget_waiters SET buckets=?',(json.dumps(['azure']),));m.db.conn.commit()
    open_budget(m)
    with pytest.raises(cloud.ManualIntentGone):
        az.reserve(m,queued,scheduled=True)
    assert count(m,'cloud_budget_waiters')==0
    assert all(r[0]==0 for r in m.db.conn.execute('SELECT next_ts FROM cloud_read_budget'))


def test_legacy_vault_manual_waiter_resumes_after_unlock(m,monkeypatch,tmp_path):
    job=opt_in(m,monkeypatch);az.reserve(m,job)
    with pytest.raises(cloud.BudgetExhausted):
        az.reserve(m,job,enqueue_manual=True)
    other=Manager(str(tmp_path/'home'));other.settings['monitor_poll_interval']=0;open_budget(other)
    calls=[];clock=[0]
    class Process:
        expired=False
        def __init__(self,j,*,cloud_material=None):
            self.job=j;self.material=json.loads(cloud_material);calls.append(j['key'])
        def done(self):
            return True
        def result(self):
            row=result();d=json.loads(row['detail']);d['epoch']=self.material['epoch'];row['detail']=json.dumps(d,sort_keys=True,separators=(',',':'));return [row]
        def stop(self):
            pass
    s=sched.MonitorSchedule(other,60,clock=lambda:clock[0],process_factory=Process)
    try:
        s.tick(legacy=False)
        assert s.status['quota_waiting'][job['key']]['reason_code']=='DEFERRED_VAULT'
        assert not calls and count(other,'monitor_results')==0
        other.unlock_vault('fixture-master-password');clock[0]=31
        s.tick(legacy=False);s.tick(legacy=False)
        assert calls==[job['key']] and count(other,'monitor_results')==1
        assert count(other,'cloud_budget_waiters')==0
    finally:
        s.close();other.close()


def test_pending_old_credential_cannot_be_replaced_by_fresh_proof(m):
    m.vault.create('fixture-master-password',iters=10000);m.unlock_vault('fixture-master-password')
    m.vault.set_secret('fixture-snmp',snmp_community='fixture-one')
    _device(m,'sw','192.0.2.1',snmp_version='v2c',snmp_ref='fixture-snmp');dev=m.inv.get('sw')
    first=p.central_credential_proof(m,dev,('snmp_ref',))
    p.persist_snmp_bundle(m,dev,bundle(time.time()-10,first),begin_cycle=True)
    stored=m.db.conn.execute('SELECT credential_revision FROM monitor_snmp_pending').fetchone()[0]
    assert stored==p._pending_credential_revision(first) and stored!=first[0][1]
    m.vault.set_secret('fixture-snmp',snmp_community='fixture-two')
    fresh=p.central_credential_proof(m,dev,('snmp_ref',))
    with pytest.raises(ValueError,match='Pending SNMP acquisition credential changed'):
        p.complete_snmp_cycle(m,dev,'sys-a',lambda:pytest.fail('old cycle must not project'),credential_proof=fresh)
    assert p.pending_snmp_cycle(m,'sw')


def test_pre_upgrade_unbound_pending_requires_fresh_acquisition(m):
    _device(m,'sw','192.0.2.1',snmp_version='v2c');dev=m.inv.get('sw')
    p.persist_snmp_bundle(m,dev,bundle(time.time()-10),begin_cycle=True)
    m.db.conn.execute('UPDATE monitor_snmp_pending SET credential_revision=NULL');m.db.conn.commit()
    with pytest.raises(ValueError,match='unbound'):
        p.complete_snmp_cycle(m,dev,'sys-a',lambda:pytest.fail('must not project'))
    sample=bundle(time.time()-1);sample=[(a,b,c,d+'-new',e) for a,b,c,d,e in sample]
    p.persist_snmp_bundle(m,dev,sample,begin_cycle=True)
    p.complete_snmp_cycle(m,dev,'sys-a-new',lambda:None)
    assert not p.pending_snmp_cycle(m,'sw')


def test_projection_overflow_summary_accumulates_and_expires(console,monkeypatch):
    m=console.m;_device(m,'sw','192.0.2.1',snmp_version='v2c')
    monkeypatch.setattr(p,'history_space_available',lambda _:False)
    monkeypatch.setattr(p,'MAX_PROJECTION_GAPS',1)
    before=(count(m,'sensor_observations'),count(m,'sensor_channel_samples'))
    for value in (1,2):
        p.central_aggregate_projection(m,lambda value=value:projection(m,value))
    assert before==(count(m,'sensor_observations'),count(m,'sensor_channel_samples'))
    assert len(projection_gaps(m))==1
    row=dict(m.db.conn.execute('SELECT * FROM monitor_projection_gap_overflow').fetchone())
    assert row['scalar_skipped']+row['channel_skipped']==2 and row['first_ts']<=row['last_ts']
    code,_,body=console.request('GET','/snmp?device=sw',token=console.session())
    assert code==200 and 'Controller-wide omitted detail' in body and 'not continuous downtime or per-device coverage' in body
    monkeypatch.setattr(p,'history_space_available',lambda _:True)
    p.central_aggregate_projection(m,lambda:projection(m,3))
    assert projection_gaps(m)[0]['end_ts'] is not None
    assert count(m,'sensor_channel_samples')==before[1]+1
    with m.db.conn.transaction():
        p.prune_receipts_and_closed_gaps(m.db.conn,row['last_ts']+p.HISTORY_SECONDS+1)
    assert count(m,'monitor_projection_gap_overflow')==0


def test_projection_overflow_write_failure_rolls_back(m,monkeypatch):
    _device(m,'sw','192.0.2.1',snmp_version='v2c')
    monkeypatch.setattr(p,'history_space_available',lambda _:False);monkeypatch.setattr(p,'MAX_PROJECTION_GAPS',1)
    m.db.conn.execute("CREATE TRIGGER overflow_fail BEFORE INSERT ON monitor_projection_gap_overflow BEGIN SELECT RAISE(ABORT,'fixture write failure'); END")
    m.db.conn.commit()
    with pytest.raises(Exception,match='fixture write failure'):
        p.central_aggregate_projection(m,lambda:projection(m,1))
    assert not projection_gaps(m) and not m.sensors.list(sensor_type='fixture.aggregate')
    assert count(m,'channel_sensors')==0 and count(m,'monitor_projection_gap_overflow')==0


def test_related_sensor_safe_read_preserves_raw(m):
    _device(m,'sw','192.0.2.1',snmp_version='v2c')
    m.sensors.upsert('device.polling',device='sw',status='WARNING',message='fixture-private-diagnostic',source='device_facts')
    event={'device':'sw','metadata':json.dumps({'sensor_type':'device.polling'})}
    safe=m.events.related_sensor(event)
    assert safe and 'fixture-private-diagnostic' not in str(safe)
    assert 'fixture-private-diagnostic' in str(m.sensors.list(device='sw',sensor_type='device.polling'))


def test_atomic_full_snmp_manager_acquisition_and_postcommit_feed(m,monkeypatch):
    from netconfig import snmp, topology
    from test_interface_channels import row
    _device(m,'sw','192.0.2.1',snmp_version='v2c',device_type='network')
    from netconfig.interface_channels import context
    m.inv.set_interfaces('sw',[row()],observed_at=time.time()-30,source_identity=context(m.inv.get('sw')))
    calls=[];feed=[]
    def observed(name,value):
        def acquire(*a,**k):
            assert m.db.conn._transaction_depth==0
            calls.append(name)
            return value() if callable(value) else value
        return acquire
    monkeypatch.setattr(snmp,'poll_system',observed('system',{'reachable':True,'sysname':'fixture-sw','sysobjectid':'1.3.6.1.4.1.99999','uptime_ticks':103000}))
    monkeypatch.setattr(snmp,'get_oids',observed('identity',[]))
    monkeypatch.setattr(snmp,'walk_table',observed('entity',{}))
    monkeypatch.setattr(snmp,'walk_subtree',observed('walk',[]))
    monkeypatch.setattr(snmp,'poll_interfaces',observed('interfaces',lambda:[row(in_hc_octets=2000+1000*len(feed))]))
    monkeypatch.setattr(snmp,'poll_ip_neighbors',observed('neighbor',[]))
    monkeypatch.setattr(snmp,'poll_vlan_fdb',observed('fdb',[]))
    # Existing parser's empty LLDP result remains inconclusive. No SSH fallback.
    monkeypatch.setattr(topology,'parse_lldp_walk',lambda *a:[])
    class Backend:
        def write(self,device,samples):
            assert m.db.conn._transaction_depth==0
            assert m.inv.get_facts(device)['sysname']=='fixture-sw'
            assert not p.pending_snmp_cycle(m,device)
            feed.append(samples)
    monkeypatch.setattr(m,'_history_backend',lambda:Backend())
    first=m.snmp_poll('sw',vendor_force=True)
    assert first['ok'] and not p.pending_snmp_cycle(m,'sw')
    assert count(m,'monitor_skipped_receipts')==6
    assert calls.count('identity')==1
    assert len(feed)==1 and feed[0][0][2] is not None
    before=[count(m,t) for t in ('monitor_skipped_receipts','sensor_observations','sensor_channel_samples')]
    old=m.inv.get_facts('sw');old_if=m.inv.get_interfaces('sw')
    # Inject at final projection after all raw categories were written.
    def fail(*a,**k):
        raise RuntimeError('fixture projection error')
    original=m._refresh_sensors_and_bridge_events
    monkeypatch.setattr(m,'_refresh_sensors_and_bridge_events',fail)
    second=m.snmp_poll('sw',vendor_force=True)
    assert not second['ok'] and not second['raw_system_saved']
    assert m.inv.get_facts('sw')==old and m.inv.get_interfaces('sw')==old_if
    assert [count(m,t) for t in ('monitor_skipped_receipts','sensor_observations','sensor_channel_samples')]==before
    assert len(feed)==1 and not p.pending_snmp_cycle(m,'sw')
    monkeypatch.setattr(m,'_refresh_sensors_and_bridge_events',original)
    assert m.snmp_poll('sw',vendor_force=True)['ok']
    assert count(m,'monitor_skipped_receipts')==before[0]+6
    assert not p.pending_snmp_cycle(m,'sw')


def test_atomic_full_cycle_process_death_preserves_old_snapshot(m,tmp_path):
    import subprocess
    import sys
    from pathlib import Path
    _device(m,'sw','192.0.2.1',snmp_version='v2c');dev=m.inv.get('sw')
    old=bundle(time.time()-20)
    p.persist_complete_snmp_cycle(m,dev,old,lambda:m.sensors.upsert('fixture.atomic',device='sw',value=1,status='OK'))
    before=(m.inv.get_facts('sw'),count(m,'monitor_skipped_receipts'),m.sensors.list(sensor_type='fixture.atomic'))
    script='''
import os,sys,time
from netconfig.manager import Manager
from netconfig.monitor_persistence import persist_complete_snmp_cycle
m=Manager(sys.argv[1]);dev=m.inv.get('sw');stamp=time.time()-1
samples=[('system',{'reachable':True,'sysname':'uncommitted'},stamp,'sys-child',None),('topology',{'identity':{'sys_name':'uncommitted'},'interfaces':None},stamp,'top-child',None)]
def interrupted():
    m.sensors.upsert('fixture.atomic',device='sw',value=2,status='CRITICAL')
    os._exit(79)
persist_complete_snmp_cycle(m,dev,samples,interrupted)
'''
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONPATH=str(Path(__file__).resolve().parents[1]/'opt/netconfig'))
    child=subprocess.run([sys.executable,'-c',script,str(tmp_path/'home')],env=env,capture_output=True,timeout=15)
    assert child.returncode==79,child.stderr.decode()
    assert (m.inv.get_facts('sw'),count(m,'monitor_skipped_receipts'),m.sensors.list(sensor_type='fixture.atomic'))==before
    assert not p.pending_snmp_cycle(m,'sw')
    fresh=[(a,b,time.time()-0.01,d+'-fresh',e) for a,b,c,d,e in old]
    p.persist_complete_snmp_cycle(m,dev,fresh,lambda:m.sensors.upsert('fixture.atomic',device='sw',value=3,status='OK'))
    assert count(m,'monitor_skipped_receipts')==before[1]+2
    assert not p.pending_snmp_cycle(m,'sw')


def test_legacy_sensor_event_public_api_cli_export_preserves_evidence(m,capsys):
    from netconfig.apitokens import ApiTokens
    from netconfig.cli import cmd_events
    from types import SimpleNamespace
    from test_sensor_api import _start_api,_api
    _device(m,'sw','192.0.2.1',snmp_version='v2c')
    event=m.events.record(source_type='sensor_transition',source='device_facts',device='sw',event_type='SENSOR_STATUS_CHANGED',severity='INFO',message='fixture-legacy-private',metadata={'sensor_type':'device.polling','previous_status':'OK','new_status':'UNKNOWN','reason':'fixture-legacy-private'})
    original=m.events.get(event['id'])
    token=ApiTokens(m.db.conn).create('fixture-event-reader',{'events:read'},created_by='test',role='viewer')[1]
    server,thread=_start_api(m)
    try:
        for path in ('/api/v1/events','/api/v1/events/'+str(event['id'])):
            status,data=_api(server,token,path)
            assert status==200 and 'fixture-legacy-private' not in str(data)
            assert 'device.polling' in str(data)
        cmd_events(m,SimpleNamespace(limit=100,device=None,unsuppressed_only=False,json=True))
        exported=json.loads(capsys.readouterr().out)
        assert len(exported['events'])==1 and exported['events'][0]['id']==event['id']
        assert 'fixture-legacy-private' not in str(exported)
        assert m.events.get(event['id'])==original and 'fixture-legacy-private' in str(original)
    finally:
        server.shutdown();server.server_close();thread.join(timeout=5)


def test_new_device_facts_transition_never_bridges_raw_diagnostic(m):
    _device(m,'sw','192.0.2.1',snmp_version='v2c')
    row={'id':100,'source':'device_facts','sensor_type':'device.polling','sensor_key':'device.polling|sw|',
         'device':'sw','resource':'','previous_status':'OK','new_status':'UNKNOWN','observed_at':time.time(),
         'metadata_json':json.dumps({'generator':'SensorEngine','reason':'evidence_lost','observation_message':'fixture-private'})}
    event=m.events.record_sensor_transition(row)
    assert event and 'fixture-private' not in str(event)
    assert 'fixture-private' in row['metadata_json']


def test_malformed_legacy_event_metadata_is_safe():
    from netconfig.monitor_diagnostics import public_sensor_event
    for metadata in ('not-json', {'sensor_type':['fixture-private']}, {'sensor_type':'device.polling','sensor_key':'fixture-private','transition_id':'fixture-private'}):
        row={'source_type':'sensor_transition','source':'device_facts','message':'fixture-private','metadata':metadata,'device':'sw'}
        safe=public_sensor_event(row)
        assert 'fixture-private' not in str(safe)
        assert row['message']=='fixture-private'
