"""Local durable on-demand intent, cooperative Linux claims and SNMP verdicts."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path
import pytest
from netconfig import cloud_read_adapter as cloud, monitor_schedule as sched, monitor, monitor_persistence as p, snmp
from netconfig.manager import Manager
from test_monitor_resilience import m, count
from test_adp21_cloud_read import setup
from test_web_ux import _device, console


def configured(m,monkeypatch):
    m.vault.create('fixture-master-password',iters=10000);m.unlock_vault('fixture-master-password')
    return setup(m,monkeypatch,'aws')


def queue(m,job,*,manual=True):
    with pytest.raises(cloud.BudgetExhausted):
        cloud.reserve(m,job,scheduled=not manual,enqueue_manual=manual)


def open_budget(m):
    m.db.conn.execute('UPDATE cloud_read_budget SET next_ts=0');m.db.conn.commit()


class FakeProcess:
    calls=[]
    expired=False
    def __init__(self,job,*,cloud_material=None):
        self.job=job;self.material=json.loads(cloud_material);self.calls.append(job['key'])
    def done(self):
        return True
    def result(self):
        stamp=time.time();detail=json.dumps(dict(provider='aws',state='ok',sample_ts=stamp,epoch=self.material['epoch']),sort_keys=True,separators=(',',':'))
        return [dict(kind=cloud.KIND,target=self.job['target'],status='normal',value=None,detail=detail,observed_at=stamp)]
    def stop(self):
        pass


def test_explicit_manual_only_restart_and_no_periodic_replay(m,monkeypatch,tmp_path):
    job=configured(m,monkeypatch); cloud.reserve(m,job);queue(m,job)
    row=m.db.conn.execute('SELECT * FROM cloud_budget_waiters').fetchone();assert row['manual_requested']==1
    other=Manager(str(tmp_path/'home'));other.unlock_vault('fixture-master-password')
    other.settings['monitor_poll_interval']=0;open_budget(other)
    FakeProcess.calls=[]
    s=sched.MonitorSchedule(other,60,clock=lambda:0,process_factory=FakeProcess)
    try:
        s.tick(legacy=False);assert FakeProcess.calls==[job['key']]
        s.tick(legacy=False);assert count(other,'monitor_results')==1 and not s.active
        s.tick(legacy=False);assert FakeProcess.calls==[job['key']] and count(other,'cloud_budget_waiters')==0
    finally:
        s.close();other.close()


@pytest.mark.parametrize('action',['disable','replace','schedule_off','binding_removed'])
def test_stale_waiter_cancelled_without_sample(m,monkeypatch,action):
    job=configured(m,monkeypatch);cloud.reserve(m,job);queue(m,job,manual=action!='schedule_off')
    if action=='disable':
        m.inv.update_operator_fields(job['device'],enabled=False)
    elif action=='replace':
        m.inv.upsert(name=job['device'],notes='changed incarnation')
    elif action=='binding_removed':
        monkeypatch.delenv('NETCONFIG_CLOUD_READ_BINDINGS')
    assert cloud.reconcile_waiters(m,set(),now=time.time())=={}
    assert count(m,'cloud_budget_waiters')==0 and count(m,'monitor_results')==0


def test_stale_manual_snapshot_cannot_consume_newer_sequence(m,monkeypatch):
    job=configured(m,monkeypatch);cloud.reserve(m,job);queue(m,job)
    snapshot=cloud.reconcile_waiters(m,set(),now=time.time())[job['key']]
    open_budget(m);cloud.reserve(m,snapshot,scheduled=True)
    queue(m,job)
    assert cloud.reconcile_waiters(m,set(),now=time.time())[job['key']]['manual_seq']!=snapshot['manual_seq']
    open_budget(m)
    with pytest.raises(cloud.ManualIntentGone):
        cloud.reserve(m,snapshot,scheduled=True)
    assert count(m,'cloud_budget_waiters')==1
    cloud.cancel_manual_intent(m,snapshot)
    assert count(m,'cloud_budget_waiters')==1


@pytest.mark.skipif(not sys.platform.startswith('linux'),reason='Linux flock contract')
def test_independent_process_excludes_same_job_and_wildcard(m):
    _device(m,'router','192.0.2.1',device_type='system',monitor_ports='tcp/25')
    key=sched.jobs_for(m.inv.get('router'))[0]['key']
    assert sched.claim_check(m,'router',key)
    code='''from netconfig.manager import Manager
from netconfig.monitor_schedule import claim_check,release_check
import sys,json
m=Manager(sys.argv[1]); out=[]
for key in (sys.argv[2], '*', 'distinct-job'):
    ok=claim_check(m,'router',key);out.append(ok)
    if ok:release_check(m,'router',key)
print(json.dumps(out));m.close()
'''
    try:
        out=subprocess.check_output([sys.executable,'-B','-c',code,str(m.paths.home),key],timeout=10)
        assert json.loads(out)==[False,False,True]
    finally:
        sched.release_check(m,'router',key)
    out=subprocess.check_output([sys.executable,'-B','-c',code,str(m.paths.home),key],timeout=10)
    assert json.loads(out)==[True,True,True]


@pytest.mark.skipif(not sys.platform.startswith('linux'),reason='Linux flock contract')
def test_worker_inherits_claim_until_child_exit(m,monkeypatch,tmp_path):
    _device(m,'router','192.0.2.1',device_type='system',monitor_ports='tcp/25')
    job=sched.jobs_for(m.inv.get('router'))[0];key=job['key']
    assert sched.claim_check(m,'router',key)
    real=subprocess.Popen
    monkeypatch.setattr(sched.subprocess,'Popen',lambda *a,**kw:real([sys.executable,'-c','import time;time.sleep(30)'],**kw))
    process=sched.CheckProcess(sched.worker_job(m,job,key))
    other=Manager(str(tmp_path/'home'))
    try:
        sched.release_check(m,'router',key)
        assert not sched.claim_check(other,'router',key)
        process.stop()
        assert sched.claim_check(other,'router',key)
        sched.release_check(other,'router',key)
    finally:
        process.stop();other.close()


@pytest.mark.parametrize('exc,code',[(snmp.SNMPAccessError('sensitive reply'),'AUTH_FAILED'),(snmp.SNMPNoResponse('sensitive reply'),'NETWORK_TIMEOUT')])
def test_snmp_collector_failure_unknown_not_device_down(console,monkeypatch,exc,code):
    m=console.m;_device(m,'sw','192.0.2.1',snmp_version='v2c')
    monkeypatch.setattr(m,'_refresh_topology_identity',lambda *a,**k:None)
    monkeypatch.setattr(m,'_poll_vendor_mibs',lambda *a,**k:{})
    monkeypatch.setattr(snmp,'poll_system',lambda *a,**k:dict(reachable=True,sysname='test'))
    assert m.snmp_poll('sw',interfaces=False)['ok']
    monkeypatch.setattr(snmp,'poll_system',lambda *a,**k:(_ for _ in ()).throw(exc))
    result=m.snmp_poll('sw',interfaces=False)
    assert not result['ok'] and result['reason_code']==code and 'sensitive' not in str(result)
    facts=m.inv.get_facts('sw');assert facts['error']==code
    assert monitor.snmp_availability(facts,m.settings,manager=m,device='sw')=='unknown'
    assert m.sensors.list(device='sw',sensor_type='device.reachability')[0]['status']=='UNKNOWN'
    status,_,body=console.request('GET','/snmp?device=sw',token=console.session())
    assert status==200 and code in body and 'sensitive reply' not in body
    monkeypatch.setattr(snmp,'poll_system',lambda *a,**k:dict(reachable=True,sysname='test'))
    assert m.snmp_poll('sw',interfaces=False)['ok']
    assert monitor.snmp_availability(m.inv.get_facts('sw'),m.settings)=='up'


def test_global_aggregate_current_without_history_and_rollback(m,monkeypatch):
    _device(m,'sw','192.0.2.1',snmp_version='v2c')
    monkeypatch.setattr(m,'snmp_poll',lambda *a,**k:{'ok':True,'reachable':True})
    monkeypatch.setattr(p,'history_space_available',lambda _:False)
    before=count(m,'sensor_observations');m.snmp_poll_all()
    assert not m.snmp_aggregate_error and count(m,'sensor_observations')==before
    assert m.sensors.list(sensor_type='endpoint.arp_evidence')
    assert not m.db.conn.central_history_paused
    def fail():
        m.sensors.upsert('fixture.aggregate',value='99',status='OK')
        raise OSError('injected write failure')
    with pytest.raises(OSError):
        p.central_aggregate_projection(m,fail)
    assert not m.sensors.list(sensor_type='fixture.aggregate')


def test_raw_vendor_transaction_rolls_back_partial_replacement(m):
    _device(m,'sw','192.0.2.1',snmp_version='v2c')
    m.db.set_mib_values('sw',[dict(oid='1.2.3',name='old',value='1')])
    before=m.db.get_mib_values('sw')
    with pytest.raises(OSError):
        with p.central_raw_write(m,'sw'):
            m.db.set_mib_values('sw',[dict(oid='1.2.4',name='new',value='2')]);raise OSError('fixture')
    assert m.db.get_mib_values('sw')==before
