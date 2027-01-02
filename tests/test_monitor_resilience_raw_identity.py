"""Central raw-category receipts, evidence admission and manual child custody."""
import copy
import time
import sys
import subprocess
import pytest
from netconfig import monitor_persistence as p, monitor_schedule as sched, monitor
from netconfig.manager import Manager
from test_monitor_resilience import m, count
from test_web_ux import _device, console
from test_interface_channels import row


def test_system_receipt_old_replay_conflict_and_rollback(m, monkeypatch):
    _device(m,'sw','192.0.2.1',snmp_version='v2c'); dev=m.inv.get('sw'); stamp=time.time()-10
    def save(token,ts,name):
        return p.persist_snmp_raw(m,dev,'system',{'reachable':True,'sysname':name},observed_at=ts,sample_token=token)
    assert save('one',stamp,'one') is True
    assert save('two',stamp+1,'two') is True
    assert save('one',stamp,'one') is None
    assert m.inv.get_facts('sw')['sysname']=='two'
    with pytest.raises(ValueError,match='Conflicting'):
        save('one',stamp,'changed')
    with pytest.raises(ValueError,match='Older'):
        save('old',stamp,'one')
    original=m.inv.set_facts
    def fail(*a,**k):
        original(*a,**k);raise OSError('fixture write failure')
    monkeypatch.setattr(m.inv,'set_facts',fail)
    with pytest.raises(OSError):
        save('three',stamp+2,'three')
    assert count(m,'monitor_skipped_receipts')==2 and m.inv.get_facts('sw')['sysname']=='two'
    monkeypatch.setattr(m.inv,'set_facts',original)
    assert save('three',stamp+2,'three') is True


def test_interface_receipt_exact_and_atomic_with_topology(m,monkeypatch):
    _device(m,'sw','192.0.2.1',snmp_version='v2c'); dev=m.inv.get('sw'); stamp=time.time()-10
    a=[row()]; b=[row(in_hc_octets=2000,uptime_ticks=100100)]
    def save(token,ts,rows):
        return p.persist_snmp_raw(m,dev,'interfaces',rows,observed_at=ts,sample_token=token)
    save('a',stamp,a);save('b',stamp+1,b)
    assert save('a',stamp,copy.deepcopy(a)) is None
    assert count(m,'interface_samples')==1
    with pytest.raises(ValueError,match='Conflicting'):
        save('a',stamp,b)
    with pytest.raises(ValueError,match='Older'):
        save('new-old',stamp,a)
    before=m.inv.get_interfaces('sw'); topology=m.db.get_topology_interfaces('sw')
    original=m.db.set_topology_interfaces
    def fail(*a,**k):
        original(*a,**k);raise OSError('fixture')
    monkeypatch.setattr(m.db,'set_topology_interfaces',fail)
    with pytest.raises(OSError):
        save('c',stamp+2,a)
    assert m.inv.get_interfaces('sw')==before and m.db.get_topology_interfaces('sw')==topology
    assert count(m,'monitor_skipped_receipts')==2
    monkeypatch.setattr(m.db,'set_topology_interfaces',original)
    save('c',stamp+2,a)
    assert count(m,'monitor_skipped_receipts')==3


def test_raw_config_change_rejects_without_receipt(m):
    _device(m,'sw','192.0.2.1',snmp_version='v2c'); dev=m.inv.get('sw')
    m.inv.upsert(name='sw',notes='changed')
    with pytest.raises(ValueError,match='configuration changed'):
        p.persist_snmp_raw(m,dev,'system',{'reachable':True},observed_at=time.time()-1,sample_token='stale')
    assert count(m,'monitor_skipped_receipts')==0 and not m.inv.get_facts('sw')


def test_global_receipt_cap_fails_closed_and_expiry_recovers(m,monkeypatch):
    _device(m,'one','192.0.2.1',snmp_version='v2c');_device(m,'two','192.0.2.2',snmp_version='v2c')
    monkeypatch.setattr(p,'MAX_COMPACT_RECEIPTS',1)
    stamp=time.time()-10
    def save(name,token):
        return p.persist_snmp_raw(m,m.inv.get(name),'system',{'reachable':True},observed_at=stamp,sample_token=token)
    save('one','one');assert save('one','one') is None
    with pytest.raises(p.EvidenceCapacityExceeded):
        save('two','two')
    assert count(m,'monitor_skipped_receipts')==1 and not m.inv.get_facts('two')
    m.db.conn.execute('UPDATE monitor_skipped_receipts SET ts=?',(time.time()-p.HISTORY_SECONDS-1,));m.db.conn.commit()
    assert save('two','two') is True and count(m,'monitor_skipped_receipts')==1


def test_gap_cap_defers_history_recovery_without_dropping_current(m,monkeypatch):
    _device(m,'app','192.0.2.1',device_type='system',monitor_ports='tcp/25'); dev=m.inv.get('app'); stamp=time.time()-20
    monkeypatch.setattr(p,'MAX_CLOSED_GAPS',1)
    def save(n,available):
        monkeypatch.setattr(p,'history_space_available',lambda _:available)
        return monitor.persist_results(m,dev,[dict(kind='port',target='tcp/25',status='open',value=1,observed_at=stamp+n,sample_token=f'cap{n}')])
    save(1,False);save(2,True);save(3,False)
    save(4,True)
    assert count(m,'monitor_history_gaps')==1
    current=m.db.latest_monitor_results('app',[('port','tcp/25')])[('port','tcp/25')]
    assert current['ts']==stamp+4 and current['history_paused'] and current['gap_skipped']==2
    assert count(m,'monitor_results')==1
    m.db.conn.execute("UPDATE monitor_history_gaps SET end_ts=?",(time.time()-p.HISTORY_SECONDS-1,));m.db.conn.commit()
    save(5,True)
    gap=m.db.conn.execute("SELECT * FROM monitor_history_gaps").fetchone()
    assert gap['start_ts']==stamp+3 and gap['end_ts']==stamp+5 and gap['skipped']==2
    assert count(m,'monitor_results')==2


@pytest.mark.parametrize('module,kind', [('dns_adapter','dns'),('ntp_adapter','ntp'),('sql_health_adapter','sql_health'),('vcenter_adapter','vcenter'),('hyperv_adapter','hyperv')])
def test_legacy_manual_adapter_carries_exact_parent_claim(m,monkeypatch,module,kind):
    import importlib
    adapter=importlib.import_module('netconfig.'+module)
    _device(m,'sw','192.0.2.1',device_type='system',monitor_ports='tcp/25')
    dev=m.inv.get('sw'); assert sched.claim_check(m,'sw','*')
    fds=m._monitor_file_claims[('sw','*')]
    seen=[]
    monkeypatch.setattr(sched,'jobs_for',lambda dev:[dict(device='sw',kind=kind,target='fixture',expected='fixture',host=dev['host'])])
    class FakeProcess:
        expired=False
        def __init__(self,job):
            seen.append(job.get('_local_claim_fds'))
        def done(self):
            return True
        def result(self):
            raise ValueError('sensitive fixture')
        def stop(self):
            pass
    monkeypatch.setattr(sched,'CheckProcess',FakeProcess)
    try:
        result=adapter.manual(dev,manager=m)
        assert seen==[fds] and result[0]['status']=='unknown' and 'sensitive' not in str(result)
    finally:
        sched.release_check(m,'sw','*')


def test_legacy_error_readers_mask_unclassified_detail(console):
    m=console.m;_device(m,'sw','192.0.2.1',snmp_version='v2c')
    m.inv.set_facts('sw',reachable=False,error='fixture-sensitive-credential')
    for url in ('/snmp?device=sw','/dashboard','/device?name=sw'):
        status,_,body=console.request('GET',url,token=console.session())
        assert status==200 and 'fixture-sensitive-credential' not in body
    m.sensors._refresh_device_state('sw')
    assert 'fixture-sensitive-credential' not in str(m.sensors.list(device='sw'))
    assert m.inv.get_facts('sw')['error']=='fixture-sensitive-credential'


@pytest.mark.skipif(not sys.platform.startswith('linux'),reason='Linux flock contract')
def test_manual_dns_claim_survives_actual_parent_termination(m,tmp_path):
    import os
    _device(m,'sw','192.0.2.1',device_type='system',monitor_ports='tcp/25')
    ready=tmp_path/'child-ready'
    # No network: the isolated process is replaced with a bounded local sleep.
    # The actual manual launch path and inherited descriptors remain in use.
    code='''import sys, subprocess
from netconfig.manager import Manager
from netconfig import monitor_schedule as sched, dns_adapter
m=Manager(sys.argv[1]);dev=m.inv.get('sw')
assert sched.claim_check(m,'sw','*')
sched.jobs_for=lambda dev:[dict(device='sw',kind='dns',target='fixture',host=dev['host'],expected='fixture')]
real=subprocess.Popen
child="import pathlib,sys,time;pathlib.Path(sys.argv[1]).write_text('ready');time.sleep(5)"
sched.subprocess.Popen=lambda *a,**kw:real([sys.executable,'-B','-c',child,sys.argv[2]],**kw)
dns_adapter.manual(dev,manager=m)
'''
    child=subprocess.Popen([sys.executable,'-B','-c',code,str(m.paths.home),str(ready)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        deadline=time.monotonic()+4
        while not ready.exists() and child.poll() is None and time.monotonic()<deadline:
            time.sleep(.02)
        assert ready.exists() and child.poll() is None
        child.kill();child.wait(timeout=2)
        assert not sched.claim_check(m,'sw','*')
        deadline=time.monotonic()+7
        while time.monotonic()<deadline:
            if sched.claim_check(m,'sw','*'):
                sched.release_check(m,'sw','*');break
            time.sleep(.05)
        else:
            pytest.fail('Child exited but inherited claim did not drain')
    finally:
        if child.poll() is None:
            child.kill()
        child.wait(timeout=2)


def test_vendor_empty_snapshot_has_replay_watermark(m):
    _device(m,'sw','192.0.2.1',snmp_version='v2c');dev=m.inv.get('sw');stamp=time.time()-10
    first={'entries':[{'oid':'1.2.3','name':'sample','value':b'abc','mib_source':'fixture'}],'roots':1,'error':''}
    empty={'entries':[],'roots':1,'error':''}
    def save(token,ts,payload):
        return p.persist_snmp_raw(m,dev,'vendor',payload,observed_at=ts,sample_token=token)
    assert save('v1',stamp,first) is True
    assert m.db.get_mib_values('sw')[0]['value']==str(b'abc')
    assert save('v2',stamp+1,empty) is True and not m.db.get_mib_values('sw')
    assert save('v1',stamp,first) is None and not m.db.get_mib_values('sw')
    with pytest.raises(ValueError,match='Older'):
        save('v3',stamp,first)


def test_topology_receipt_cannot_overwrite_newer_interface_identity(m):
    _device(m,'sw','192.0.2.1',snmp_version='v2c');dev=m.inv.get('sw');stamp=time.time()-10
    topo={'identity':{'sys_name':'old'},'interfaces':[row()]}
    assert p.persist_snmp_raw(m,dev,'topology',topo,observed_at=stamp,sample_token='topo') is True
    p.persist_snmp_raw(m,dev,'interfaces',[row(name='new')],observed_at=stamp+2,sample_token='if')
    assert p.persist_snmp_raw(m,dev,'topology',topo,observed_at=stamp,sample_token='topo') is None
    with pytest.raises(ValueError,match='Older'):
        p.persist_snmp_raw(m,dev,'topology',topo,observed_at=stamp+1,sample_token='stale-topo')
    assert m.db.get_topology_interfaces('sw')[0]['ifname']=='new'


def test_interface_history_gap_counts_actual_skipped_rates(console,monkeypatch):
    from netconfig import inventory
    m=console.m;_device(m,'sw','192.0.2.1',snmp_version='v2c');dev=m.inv.get('sw');stamp=time.time()-20
    def save(i,available):
        monkeypatch.setattr(inventory,'history_space_available',lambda _:available)
        return p.persist_snmp_raw(m,dev,'interfaces',[row(in_hc_octets=1000+i*1000,out_hc_octets=2000+i*1000,uptime_ticks=100000+i*100)],observed_at=stamp+i,sample_token=f'ifgap{i}')
    assert save(1,False)==[]
    cur=m.db.latest_monitor_results('sw',[('snmp_raw','interfaces')])[('snmp_raw','interfaces')]
    assert cur['history_paused'] and cur['gap_skipped']==0
    assert save(2,False)==[] and save(3,False)==[]
    assert count(m,'interface_samples')==0
    cur=m.db.latest_monitor_results('sw',[('snmp_raw','interfaces')])[('snmp_raw','interfaces')]
    assert cur['gap_skipped']==2 and cur['gap_start']==stamp+1
    assert m.inv.get_interfaces('sw')[0]['in_bps']==8000
    status,_,body=console.request('GET','/snmp?device=sw',token=console.session())
    assert status==200 and 'Interface rate history paused' in body and '2 rate rows skipped' in body
    assert len(save(4,True))==1
    assert count(m,'interface_samples')==1
    gap=m.db.recent_monitor_history_gaps('sw','snmp_raw','interfaces')
    assert len(gap)==1 and gap[0]==dict(start_ts=stamp+1,end_ts=stamp+4,skipped=2)
    status,_,body=console.request('GET','/snmp?device=sw',token=console.session())
    assert status==200 and 'Recent interface rate history gaps' in body and '2 rate rows skipped' in body


def test_empty_topology_view_fences_older_interface_collection(m):
    _device(m,'sw','192.0.2.1',snmp_version='v2c');dev=m.inv.get('sw');stamp=time.time()-10
    assert p.persist_snmp_raw(m,dev,'topology',{'identity':{'sys_name':'fixture'},'interfaces':[]},observed_at=stamp+2,sample_token='topo-empty') is True
    with pytest.raises(ValueError,match='Older'):
        p.persist_snmp_raw(m,dev,'interfaces',[row()],observed_at=stamp+1,sample_token='stale-if')
    assert not m.db.get_topology_interfaces('sw') and count(m,'monitor_skipped_receipts')==1
