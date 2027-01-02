"""Local transaction and authority regressions; no live provider/target I/O."""
import json
import time
import pytest
from netconfig import cloud_read_adapter as cloud, monitor_persistence as p, monitor_schedule as sched
from netconfig.manager import Manager
from test_monitor_resilience import m, count
from test_monitor_resilience_manual_claims import configured, queue, open_budget, FakeProcess
from test_adp21_cloud_read import CREDS
from test_web_ux import _device


def test_locked_vault_restart_retains_exact_manual_intent(m,monkeypatch,tmp_path):
    job=configured(m,monkeypatch); material=json.loads(cloud.reserve(m,job));queue(m,job)
    old=dict(m.db.conn.execute('SELECT * FROM cloud_budget_waiters').fetchone())
    assert old['credential_revision']==cloud.waiter_revision(material['epoch'])
    assert old['credential_revision']!=material['epoch']
    other=Manager(str(tmp_path/'home'));other.settings['monitor_poll_interval']=0;open_budget(other)
    FakeProcess.calls=[];clock=[0];s=sched.MonitorSchedule(other,60,clock=lambda:clock[0],process_factory=FakeProcess)
    try:
        snapshot=cloud.reconcile_waiters(other,set(),now=time.time())[job['key']]
        assert snapshot['manual_seq']==old['seq']
        with pytest.raises(cloud.VaultWait):
            cloud.reserve(other,snapshot,scheduled=True)
        s.tick(legacy=False)
        assert s.status['quota_waiting'][job['key']]['reason_code']=='DEFERRED_VAULT'
        assert not FakeProcess.calls and count(other,'monitor_results')==0
        assert dict(other.db.conn.execute('SELECT * FROM cloud_budget_waiters').fetchone())==old
        assert other.db.conn.execute('SELECT next_ts FROM cloud_read_budget').fetchone()[0]==0
        other.unlock_vault('fixture-master-password');clock[0]=31
        s.tick(legacy=False);s.tick(legacy=False)
        assert FakeProcess.calls==[job['key']] and count(other,'monitor_results')==1
        assert count(other,'cloud_budget_waiters')==0
    finally:
        s.close();other.close()


def test_queued_credential_rotation_cannot_rebind_manual_snapshot(m,monkeypatch):
    job=configured(m,monkeypatch);cloud.reserve(m,job);queue(m,job)
    snapshot=cloud.reconcile_waiters(m,set(),now=time.time())[job['key']]
    ref='cloud-monitor-'+cloud.identity(job['expected'])[0]
    # Even replacement by the same material changes its authenticated revision.
    m.vault.set_secret(ref,cloud_profile=job['expected'],cloud_credential=CREDS['aws'])
    open_budget(m)
    with pytest.raises(cloud.ManualIntentGone):
        cloud.reserve(m,snapshot,scheduled=True)
    assert count(m,'cloud_budget_waiters')==0 and count(m,'monitor_results')==0
    assert m.db.conn.execute('SELECT next_ts FROM cloud_read_budget').fetchone()[0]==0
    assert json.loads(cloud.reserve(m,job))['credential']==CREDS['aws']


@pytest.mark.parametrize('field,value',[('credential_revision',None),('expires_ts',0)])
def test_old_or_expired_waiter_cannot_dispatch(m,monkeypatch,field,value):
    job=configured(m,monkeypatch);cloud.reserve(m,job);queue(m,job)
    m.db.conn.execute('UPDATE cloud_budget_waiters SET '+field+'=?',(value,));m.db.conn.commit()
    assert cloud.reconcile_waiters(m,set(),now=time.time())=={}
    # An old credential revision is cancelled. A malformed expiry (before the
    # intent was created) is unknown time: the queue is retained unchanged,
    # matching test_cloud_recovery_invalid_expiry_retains_complete_queue.
    assert count(m,'cloud_budget_waiters')==(1 if field=='expires_ts' else 0)
    assert count(m,'monitor_results')==0


@pytest.mark.parametrize('now_offset',[float('nan'),-10**9])
def test_unknown_or_backward_clock_keeps_waiter(m,monkeypatch,now_offset):
    # Unknown time is not evidence of expiry: nothing is cancelled or replayed.
    job=configured(m,monkeypatch);cloud.reserve(m,job);queue(m,job)
    before=[dict(r) for r in m.db.conn.execute('SELECT * FROM cloud_budget_waiters')]
    now=now_offset if now_offset!=now_offset else time.time()+now_offset
    assert cloud.reconcile_waiters(m,set(),now=now)=={}
    assert [dict(r) for r in m.db.conn.execute('SELECT * FROM cloud_budget_waiters')]==before
    assert count(m,'monitor_results')==0


def bundle(stamp,proof=None):
    return [('system',{'reachable':True,'sysname':'fixture'},stamp,'sys-a',proof),
            ('topology',{'identity':{'sys_name':'fixture'},'interfaces':None},stamp,'top-a',proof)]


def test_bundle_atomic_replay_and_partial_conflict(m,monkeypatch):
    _device(m,'sw','192.0.2.1',snmp_version='v2c');dev=m.inv.get('sw');stamp=time.time()-10
    original=m.db.set_topology_device_identity
    def fail(*a,**k):
        original(*a,**k);raise OSError('fixture write failure')
    monkeypatch.setattr(m.db,'set_topology_device_identity',fail)
    with pytest.raises(OSError):
        p.persist_snmp_bundle(m,dev,bundle(stamp),begin_cycle=True)
    assert not m.inv.get_facts('sw') and count(m,'monitor_skipped_receipts')==0 and count(m,'monitor_snmp_pending')==0
    monkeypatch.setattr(m.db,'set_topology_device_identity',original)
    assert p.persist_snmp_bundle(m,dev,bundle(stamp),begin_cycle=True)==[True,True]
    assert p.persist_snmp_bundle(m,dev,bundle(stamp),begin_cycle=True)==[None,None]
    mixed=bundle(stamp);mixed[1]=('topology',{'identity':{'sys_name':'changed'},'interfaces':None},stamp+1,'top-b',None)
    with pytest.raises(ValueError,match='Partial'):
        p.persist_snmp_bundle(m,dev,mixed,begin_cycle=True)
    assert count(m,'monitor_skipped_receipts')==2 and count(m,'monitor_snmp_pending')==1


def test_pending_cycle_survives_restart_and_projection_rollback(m,tmp_path):
    _device(m,'sw','192.0.2.1',snmp_version='v2c');dev=m.inv.get('sw')
    p.persist_snmp_bundle(m,dev,bundle(time.time()-10),begin_cycle=True)
    other=Manager(str(tmp_path/'home'))
    try:
        assert p.pending_snmp_cycle(other,'sw')['reason_code']=='PERSISTENCE_PENDING'
        assert 'cycle_id' not in p.pending_snmp_cycle(other,'sw')
        def failure():
            other.sensors.upsert('fixture.projection',device='sw',value='99',status='OK');raise OSError('fixture')
        with pytest.raises(OSError):
            p.complete_snmp_cycle(other,dev,'sys-a',failure)
        assert not other.sensors.list(sensor_type='fixture.projection') and p.pending_snmp_cycle(other,'sw')
        with pytest.raises(ValueError):
            p.complete_snmp_cycle(other,dev,'wrong',lambda:None)
        p.complete_snmp_cycle(other,dev,'sys-a',lambda:other.sensors.upsert('fixture.projection',device='sw',value='99',status='OK'))
        assert other.sensors.list(sensor_type='fixture.projection') and not p.pending_snmp_cycle(other,'sw')
    finally:
        other.close()


def test_cycle_completion_revalidates_acquisition_credential(m):
    m.vault.create('fixture-master-password',iters=10000);m.unlock_vault('fixture-master-password')
    m.vault.set_secret('fixture-snmp',snmp_community='fixture-one')
    _device(m,'sw','192.0.2.1',snmp_version='v2c',snmp_ref='fixture-snmp');dev=m.inv.get('sw')
    proof=p.central_credential_proof(m,dev,('snmp_ref',))
    p.persist_snmp_bundle(m,dev,bundle(time.time()-10,proof),begin_cycle=True)
    m.vault.set_secret('fixture-snmp',snmp_community='fixture-two')
    with pytest.raises(ValueError,match='credential changed'):
        p.complete_snmp_cycle(m,dev,'sys-a',lambda:pytest.fail('must not project'),credential_proof=proof)
    assert p.pending_snmp_cycle(m,'sw')


def test_public_sensor_diagnostics_preserve_raw_and_identity(m):
    from netconfig.monitor_diagnostics import public_sensor_diagnostic
    _device(m,'sw','192.0.2.1',snmp_version='v2c')
    m.sensors.upsert('device.polling',device='sw',status='WARNING',message='fixture-sensitive-diagnostic',source='device_facts')
    raw=m.sensors.list(device='sw',sensor_type='device.polling')[0]
    safe=public_sensor_diagnostic(raw)
    assert safe['status']==raw['status'] and safe['id']==raw['id']
    assert 'fixture-sensitive' not in str(safe) and 'fixture-sensitive' in str(raw)
    assert public_sensor_diagnostic(dict(raw,metadata_json='{"generator":"SensorEngine","reason":[]}'))['metadata_json']=='{"generator":"SensorEngine"}'
    assert m.sensors.list(device='sw',sensor_type='device.polling')[0]==raw


def test_sensor_api_three_read_paths_do_not_expose_legacy_diagnostics(m):
    from test_sensor_api import _start_api,_api
    from netconfig.apitokens import ApiTokens
    from urllib.parse import urlencode
    _device(m,'sw','192.0.2.1',snmp_version='v2c')
    for status in ('OK','WARNING'):
        m.sensors.upsert('device.polling',device='sw',status=status,message='fixture-sensitive-diagnostic',source='device_facts')
    key=m.sensors.sensor_key('device.polling','sw')
    token=ApiTokens(m.db.conn).create('fixture-reader',{'analytics:read'},created_by='test',role='viewer')[1]
    server,thread=_start_api(m)
    try:
        for path in ('/api/v1/sensors?device=sw','/api/v1/sensor-history?'+urlencode({'sensor_key':key}),'/api/v1/sensor-transitions?device=sw'):
            status,data=_api(server,token,path)
            assert status==200 and data and 'fixture-sensitive' not in str(data)
        assert 'fixture-sensitive' in str(m.sensors.history_for(key)['observations'])
    finally:
        server.shutdown();server.server_close();thread.join(timeout=5)
