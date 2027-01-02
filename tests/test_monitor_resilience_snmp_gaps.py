"""Central-only history downgrade, retained identities and long provider holds."""
import copy
import time
import pytest
from netconfig import cloud_read_adapter as cloud, icmp, monitor, monitor_persistence as p
from netconfig.manager import Manager
from test_monitor_resilience import m, count
from test_sensor_channels_ping import WIN, DOWN
from test_web_ux import _device, console
from test_interface_channels import row, context
from test_snmp_channels import setup as setup_vendor, CPU


def test_normal_ping_old_token_is_exactly_idempotent(m):
    m.settings['optional_icmp_checks']=True
    _device(m,'router','192.0.2.1'); m.ping.configure('router',enabled=True)
    job=m.ping.jobs()[0]; dev=m.inv.get('router'); now=time.time()-5
    old=dict(icmp.parse_output(WIN,0,4),observed_at=now,sample_token='first')
    new=dict(icmp.parse_output(DOWN,1,4),observed_at=now+1,sample_token='second')
    p.persist_ping(m,dev,job,old); p.persist_ping(m,dev,job,new)
    before=[count(m,t) for t in ('sensor_channel_samples','sensor_observations','sensor_transitions')]
    assert p.persist_ping(m,dev,job,copy.deepcopy(old))==[]
    assert [count(m,t) for t in ('sensor_channel_samples','sensor_observations','sensor_transitions')]==before
    assert m.ping.current('router')['state']=='down'
    with pytest.raises(ValueError,match='Conflicting'):
        p.persist_ping(m,dev,job,dict(old,observed_at=now+.5))


def test_two_closed_gaps_retained_with_counts_and_rollback(m,monkeypatch):
    _device(m,'app','192.0.2.1',device_type='system',monitor_ports='tcp/25')
    dev=m.inv.get('app'); now=time.time()-20
    def save(i,available):
        monkeypatch.setattr(p,'history_space_available',lambda _:available)
        return monitor.persist_results(m,dev,[dict(kind='port',target='tcp/25',status='open',value=1,observed_at=now+i,sample_token=f'gap{i}')])
    save(1,True); save(2,False); save(3,False); save(4,True); save(5,False)
    old=m.sensors.upsert
    def fail(*a,**k):
        old(*a,**k); raise OSError('fixture write failure')
    monkeypatch.setattr(m.sensors,'upsert',fail)
    with pytest.raises(OSError):
        save(6,True)
    assert count(m,'monitor_history_gaps')==1
    assert m.db.latest_monitor_results('app',[('port','tcp/25')])[('port','tcp/25')]['history_paused']==1
    monkeypatch.setattr(m.sensors,'upsert',old); save(6,True)
    gaps=m.db.conn.execute('SELECT start_ts,end_ts,skipped FROM monitor_history_gaps ORDER BY start_ts').fetchall()
    assert [tuple(r) for r in gaps]==[(now+2,now+4,2),(now+5,now+6,1)]


def test_long_provider_hold_order_survives_restart(m,tmp_path):
    now=time.time(); dev={'created':1,'updated':1}
    def reserve(manager,key,ts,scheduled=True):
        with manager.db.conn.transaction():
            return cloud.reserve_ordered(manager.db.conn,['aws'],ts,{'key':key},dev,scheduled=scheduled)
    with m.db.conn.transaction():
        m.db.conn.execute('INSERT INTO cloud_read_budget(provider,next_ts) VALUES(?,?)',('aws',now+3600))
    assert reserve(m,'first',now).retry_at==now+3600
    assert reserve(m,'second',now+1).retry_at==now+3600
    other=Manager(str(tmp_path/'home'))
    try:
        assert reserve(other,'second',now+3600) is not None
        assert reserve(other,'manual',now+3600,False) is not None
        assert reserve(other,'first',now+3600) is None
        assert reserve(m,'second',now+3615) is None
    finally:
        other.close()


def test_central_snmp_low_space_current_and_alarm(console,monkeypatch):
    from netconfig import sensor_channels, sensor
    m,_=setup_vendor(console); now=time.time()-20
    def save(val,ts):
        m.db.set_mib_values('fg',[dict(oid=CPU,value=str(val),name=CPU,mib_source='test')],roots=1)
        m.db.conn.execute('UPDATE mib_values SET ts=? WHERE device=?',(ts,'fg'))
        m.db.conn.execute('UPDATE mib_poll_status SET ts=? WHERE device=?',(ts,'fg'))
        m.db.conn.commit()
        p.central_snmp_projection(m,'fg',lambda:m._refresh_sensors_and_bridge_events('fg'))
    save(10,now)
    item=m.channels.for_device('fg','vendor.fortigate.cpu','')
    m.channels.save_policy(item['id'],item['revision'],'value',{'value':{'critical_above':50}},'fixture')
    before=[count(m,t) for t in ('sensor_channel_samples','sensor_observations')]
    for mod in (p,sensor_channels,sensor):
        monkeypatch.setattr(mod,'history_space_available',lambda _:False)
    save(99,now+1)
    assert m.channels.for_device('fg','vendor.fortigate.cpu','')['id']==item['id']
    assert m.db.list_operational_alerts(state='OPEN')
    save(10,now+2)
    assert not m.db.list_operational_alerts(state='OPEN')
    assert [count(m,t) for t in ('sensor_channel_samples','sensor_observations')]==before
    assert not m.db.conn.central_history_paused and not m.db.conn.strict_site_projection


def test_snmp_interface_low_space_never_exports_skipped_rates(m,monkeypatch):
    from netconfig import inventory
    _device(m,'sw','192.0.2.1',snmp_version='v2c'); now=time.time()-20; source=context(m.inv.get('sw'))
    m.inv.set_interfaces('sw',[row()],observed_at=now,source_identity=source)
    before=count(m,'interface_samples')
    monkeypatch.setattr(inventory,'history_space_available',lambda _:False)
    exported=m.inv.set_interfaces('sw',[row(in_hc_octets=1100,out_hc_octets=2100,uptime_ticks=100100)],observed_at=now+1,source_identity=source)
    assert exported==[] and count(m,'interface_samples')==before
    assert m.inv.get_interfaces('sw')[0]['ts']==now+1
    assert m.inv.get_interfaces('sw')[0]['in_bps']==800


def test_manual_waiter_is_durable_and_scheduler_picks_up_before_periodic_due(m,monkeypatch,tmp_path):
    import json
    from types import SimpleNamespace
    from netconfig import monitor_schedule as sched
    from test_adp21_cloud_read import setup
    m.vault.create('fixture-master-password',iters=10000);m.unlock_vault('fixture-master-password')
    job=setup(m,monkeypatch,'aws'); dev=m.inv.get(job['device'])
    cloud.reserve(m,job)
    result=monitor.run_device_checks(m,dev)
    assert len(result)==1 and result[0]['quality']=='not_executed'
    assert count(m,'cloud_budget_waiters')==1 and count(m,'monitor_results')==0
    # Repeated explicit request coalesces, preserving its existing sequence.
    seq=m.db.conn.execute('SELECT seq FROM cloud_budget_waiters').fetchone()['seq']
    monitor.run_device_checks(m,dev)
    assert m.db.conn.execute('SELECT seq FROM cloud_budget_waiters').fetchone()['seq']==seq
    other=Manager(str(tmp_path/'home'))
    try:
        other.unlock_vault('fixture-master-password')
        assert count(other,'cloud_budget_waiters')==1
        other.db.conn.execute('UPDATE cloud_read_budget SET next_ts=0');other.db.conn.commit()
        calls=[]
        class Process:
            expired=False
            def __init__(self,job,**kw):
                self.job=job; self.material=json.loads(kw['cloud_material']);calls.append(job['key'])
            def done(self):
                return True
            def result(self):
                stamp=time.time()
                detail=json.dumps(dict(provider='aws',state='ok',sample_ts=stamp,epoch=self.material['epoch']),sort_keys=True,separators=(',',':'))
                return [dict(kind=cloud.KIND,target=self.job['target'],status='normal',value=None,detail=detail,observed_at=stamp)]
            def stop(self):
                pass
        s=sched.MonitorSchedule(other,60,clock=lambda:0,process_factory=Process)
        s.due[job['key']]=60;s.cadence[job['key']]=60
        other.settings['monitor_poll_interval']=60
        try:
            s.due[job['key']]=60;s.cadence[job['key']]=60
            s.tick();assert calls==[job['key']] and s.due[job['key']]==60
            s.tick();assert count(other,'monitor_results')==1 and count(other,'cloud_budget_waiters')==0
            assert s.due[job['key']]==60 and calls==[job['key']]
        finally:
            s.close()
    finally:
        other.close()


@pytest.mark.parametrize('name,target', [('dns','dns/test'),('ntp','ntp/offset'),('sql_health','sql/health'),('vcenter','vm/example'),('hyperv','vm/example')])
def test_manual_worker_timeout_reports_safe_code(monkeypatch,name,target):
    from importlib import import_module
    from netconfig import monitor_schedule
    mod=import_module('netconfig.'+name+'_adapter')
    monkeypatch.setattr(monitor_schedule,'jobs_for',lambda dev:[dict(kind=name,target=target)])
    def fail(*args,**kwargs):
        raise TimeoutError('secret-value-not-for-display')
    monkeypatch.setattr(monitor_schedule,'CheckProcess',fail)
    results=mod.manual({})
    assert len(results)==1 and results[0]['status']=='unknown' and results[0]['detail']=='NETWORK_TIMEOUT'
    assert 'secret-value' not in str(results)


def test_closed_gap_ui_retains_previous_episodes(console,monkeypatch):
    m=console.m; _device(m,'app','192.0.2.1',device_type='system',monitor_ports='tcp/25')
    dev=m.inv.get('app'); now=time.time()-20
    for i,available in enumerate((False,True,False,True)):
        monkeypatch.setattr(p,'history_space_available',lambda _,a=available:a)
        monitor.persist_results(m,dev,[dict(kind='port',target='tcp/25',status='open',value=1,observed_at=now+i,sample_token=f'ui{i}')])
    status,headers,body=console.request('GET','/service-channel-fragment?name=app',token=console.session())
    assert status==200 and headers['Cache-Control']=='no-store'
    assert 'Last history gap' in body and 'Earlier history gap:' in body
    assert len(m.db.recent_monitor_history_gaps('app','port','tcp/25'))==2


def test_idle_cleanup_prunes_only_expired_receipts_and_closed_gaps(m,monkeypatch):
    from netconfig.history_maintenance import HistoryMaintenance
    from netconfig.history_policy import HISTORY_SECONDS
    now=time.time(); old=now-HISTORY_SECONDS-10
    _device(m,'app','192.0.2.1',device_type='system',monitor_ports='tcp/25')
    dev=m.inv.get('app')
    monkeypatch.setattr(p,'history_space_available',lambda _:False)
    monitor.persist_results(m,dev,[dict(kind='port',target='tcp/25',status='open',value=1,observed_at=now-5,sample_token='active')])
    with m.db.conn.transaction():
        for i in range(130):
            m.db.conn.execute('INSERT INTO monitor_skipped_receipts VALUES(?,?,?)',(f'expired-{i}','digest',old))
        m.db.conn.execute('INSERT INTO monitor_history_gaps VALUES(?,?,?,?,?,?)',('app','port','tcp/25',old-10,old,1))
        m.db.conn.execute('INSERT INTO monitor_history_gaps VALUES(?,?,?,?,?,?)',('app','port','tcp/25',now-100,now-90,1))
    worker=HistoryMaintenance(m)
    result=worker.run_once(now=now,postgres_history=False)
    assert result['monitor_skipped_receipts']==128 and result['monitor_history_gaps']==1,worker.status
    assert count(m,'monitor_skipped_receipts')==3 and count(m,'monitor_history_gaps')==1
    assert m.db.latest_monitor_results('app',[('port','tcp/25')])[('port','tcp/25')]['history_paused']==1
    result=worker.run_once(now=now,postgres_history=False)
    assert result['monitor_skipped_receipts']==2 and result['monitor_history_gaps']==0
    assert count(m,'monitor_skipped_receipts')==1


def test_snmp_strict_failure_rolls_back_projection_and_restores_flag(console,monkeypatch):
    m,_=setup_vendor(console)
    monkeypatch.setattr(p,'history_space_available',lambda _:False)
    def fail():
        m.sensors.upsert('vendor.fixture',device='fg',value=99,status='CRITICAL')
        raise OSError('fixture write failure')
    with pytest.raises(OSError):
        p.central_snmp_projection(m,'fg',fail)
    assert not m.sensors.list(device='fg',sensor_type='vendor.fixture')
    assert not m.db.conn.central_history_paused and not m.db.conn.strict_site_projection


def test_snmp_raw_storage_failure_does_not_fabricate_down(m,monkeypatch):
    from netconfig import snmp
    _device(m,'sw','192.0.2.1',snmp_version='v2c')
    m.inv.set_facts('sw',reachable=True,sysname='old')
    before=m.inv.get_facts('sw')
    monkeypatch.setattr(snmp,'poll_system',lambda *a,**k:dict(reachable=True,sysname='new'))
    orig=m.inv.set_facts
    def fail(*a,**k):
        orig(*a,**k);raise OSError('fixture write failure secret')
    monkeypatch.setattr(m.inv,'set_facts',fail)
    result=m.snmp_poll('sw',interfaces=False)
    assert not result['ok'] and not result['raw_system_saved'] and result['reason_code']=='PERSISTENCE_FAILED'
    assert 'secret' not in str(result) and m.inv.get_facts('sw')==before
