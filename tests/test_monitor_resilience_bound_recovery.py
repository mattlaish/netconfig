"""Local defensive monitoring recovery; controlled fixtures and real SQLite/process boundaries."""
import copy
import json
import os
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

import pytest

from netconfig import monitor, monitor_persistence as p, monitor_schedule as sched, snmp_recovery as recovery
from netconfig.manager import Manager
from netconfig.stop_checks import SNMP_BUNDLE_KEY
from test_monitor_resilience import m, count
from test_web_ux import _device, console

FLAGS=(False,False,True)


def fill_receipts(m,monkeypatch):
    monkeypatch.setattr(p,'MAX_COMPACT_RECEIPTS',1)
    m.db.conn.execute('INSERT INTO monitor_skipped_receipts VALUES(?,?,?)',('old-receipt','old-digest',time.time()-5))
    m.db.conn.commit()


def test_bound_service_saturation_preserves_current_alerts_and_refuses_stale(m,monkeypatch):
    fill_receipts(m,monkeypatch)
    _device(m,'app','192.0.2.1',device_type='system',monitor_ports='tcp/25');dev=m.inv.get('app')
    monkeypatch.setattr(p,'history_space_available',lambda _:False)
    stamp=time.time()-10
    from netconfig import service_channels
    rows=[]
    for n,state in enumerate(('open','closed','open')):
        row=dict(kind='port',target='tcp/25',status=state,value=1 if state=='open' else None,observed_at=stamp+n)
        monitor.persist_results(m,dev,[row]);rows.append(row)
        assert row['sample_token'].startswith(p.BOUND_PREFIX) and row['sample_disposition']=='saved'
        assert service_channels.current(m,'app','service.port_state','tcp/25')['state']==('up' if state=='open' else 'down')
        if state=='closed':
            assert any(a['state']=='OPEN' for a in m.alert_lifecycle.list())
    assert all(a['state']=='RESOLVED' for a in m.alert_lifecycle.list())
    assert count(m,'monitor_skipped_receipts')==1 and count(m,'monitor_results')==0
    assert m.db.conn.execute('SELECT omitted FROM monitor_receipt_overflow').fetchone()[0]==3
    assert monitor.persist_results(m,dev,[copy.deepcopy(rows[-1])])==[]
    with pytest.raises(ValueError,match='Older'):
        monitor.persist_results(m,dev,[copy.deepcopy(rows[0])])
    with pytest.raises(ValueError,match='Conflicting'):
        monitor.persist_results(m,dev,[dict(rows[0],observed_at=time.time())])
    assert m.db.conn.execute('SELECT omitted FROM monitor_receipt_overflow').fetchone()[0]==3
    assert m.db.conn.execute('SELECT sample_id FROM monitor_skipped_receipts').fetchone()[0]=='old-receipt'


def test_bound_ping_saturation(m,monkeypatch):
    from netconfig import icmp
    from test_sensor_channels_ping import WIN, DOWN
    fill_receipts(m,monkeypatch);m.settings['optional_icmp_checks']=True
    _device(m,'router','192.0.2.1');m.ping.configure('router',enabled=True)
    dev=m.inv.get('router');job=m.ping.jobs()[0]
    monkeypatch.setattr(p,'history_space_available',lambda _:False)
    rows=[]
    for output,code in ((WIN,0),(DOWN,1),(WIN,0)):
        result=icmp.parse_output(output,code,4);p.persist_ping(m,dev,job,result);rows.append(result)
        assert m.ping.current('router')['state']==('up' if code==0 else 'down')
    assert count(m,'monitor_skipped_receipts')==1
    assert p.persist_ping(m,dev,job,copy.deepcopy(rows[-1]))==[]
    with pytest.raises(ValueError,match='Older'):
        p.persist_ping(m,dev,job,copy.deepcopy(rows[0]))
    with pytest.raises(ValueError,match='Conflicting'):
        p.persist_ping(m,dev,job,dict(rows[0],observed_at=time.time()))


def snapshots(m,dev,stamp=None):
    stamp=time.time()-1 if stamp is None else stamp
    proof=p.central_credential_proof(m,dev,('snmp_ref',))
    return [p.bound_snmp_snapshot(m,dev,'system',{'reachable':True,'sysname':'captured','sysdescr':'fixture','uptime':'1'},stamp,proof),
            p.bound_snmp_snapshot(m,dev,'topology',{'identity':{'sys_name':'captured'},'interfaces':None},stamp,proof)]


def test_bound_raw_categories_at_cap(m,monkeypatch):
    fill_receipts(m,monkeypatch);_device(m,'sw','192.0.2.1',snmp_version='v2c');dev=m.inv.get('sw')
    old=snapshots(m,dev,time.time()-10);new=snapshots(m,dev,time.time()-1)
    for batch in (old,new):
        p.persist_complete_snmp_cycle(m,dev,batch,lambda:None)
    assert count(m,'monitor_skipped_receipts')==1
    assert m.db.conn.execute('SELECT omitted FROM monitor_receipt_overflow').fetchone()[0]==4
    assert p.persist_complete_snmp_cycle(m,dev,new,lambda:pytest.fail('duplicate projection'))==[None,None]
    with pytest.raises(ValueError,match='Older'):
        p.persist_complete_snmp_cycle(m,dev,old,lambda:None)
    a,b,c,d,e=old[0]
    with pytest.raises(ValueError,match='Conflicting'):
        p.persist_snmp_raw(m,dev,a,b,observed_at=time.time()-0.01,sample_token=d,credential_proof=e)
    assert m.inv.get_facts('sw')['last_polled']==new[0][2]


def stage(m,dev,rows=None,flags=FLAGS):
    assert sched.claim_check(m,dev['name'],SNMP_BUNDLE_KEY)
    try:
        return recovery.stage(m,dev,rows or snapshots(m,dev),flags,False)
    finally:
        sched.release_check(m,dev['name'],SNMP_BUNDLE_KEY)


def test_staged_actual_process_exit_resume_original_samples(m,tmp_path,monkeypatch):
    _device(m,'sw','192.0.2.1',snmp_version='v2c')
    script='''import os,sys,time
from netconfig.manager import Manager
from netconfig import monitor_persistence as p, snmp_recovery as r, monitor_schedule as s
from netconfig.stop_checks import SNMP_BUNDLE_KEY
m=Manager(sys.argv[1]);d=m.inv.get('sw');stamp=time.time()-1
assert s.claim_check(m,'sw',SNMP_BUNDLE_KEY)
rows=[p.bound_snmp_snapshot(m,d,'system',{'reachable':True,'sysname':'recovered','sysdescr':'fixture','uptime':'1'},stamp,None)]
assert r.stage(m,d,rows,(False,False,True),False)
m._refresh_sensors_and_bridge_events=lambda *a,**k:os._exit(79)
r.apply(m,d,(False,False,True))
'''
    proc=subprocess.run([sys.executable,'-B','-c',script,str(tmp_path/'home')],capture_output=True,timeout=15)
    assert proc.returncode==79,proc.stderr.decode()
    assert count(m,'monitor_snmp_staged')==1 and not m.inv.get_facts('sw') and not count(m,'monitor_skipped_receipts')
    text=m.db.conn.execute('SELECT payload FROM monitor_snmp_staged').fetchone()[0]
    stamp=json.loads(text)['samples'][0][2]
    from netconfig import snmp
    monkeypatch.setattr(snmp,'poll_system',lambda *a,**k:pytest.fail('recovery may not acquire again'))
    result=m.snmp_poll('sw',interfaces=False)
    assert result['ok'] and result['recovered'] and result['sysname']=='recovered'
    assert m.inv.get_facts('sw')['last_polled']==stamp and not count(m,'monitor_snmp_staged')
    assert count(m,'monitor_skipped_receipts')==1


def test_staged_vault_lock_and_rotation(m,tmp_path,monkeypatch):
    m.vault.create('fixture-master-password',iters=10000);m.unlock_vault('fixture-master-password')
    m.vault.set_secret('fixture-snmp',snmp_community='fixture-private-one')
    _device(m,'sw','192.0.2.1',snmp_version='v2c',snmp_ref='fixture-snmp');dev=m.inv.get('sw')
    rows=snapshots(m,dev)
    assert stage(m,dev,rows)
    text=m.db.conn.execute('SELECT payload FROM monitor_snmp_staged').fetchone()[0]
    assert 'fixture-private-one' not in text and rows[0][4][0][1] not in text
    other=Manager(str(tmp_path/'home'))
    try:
        from netconfig import snmp
        monkeypatch.setattr(snmp,'poll_system',lambda *a,**k:pytest.fail('staged recovery may not reacquire'))
        assert not other.snmp_poll('sw',interfaces=False)['ok'] and count(other,'monitor_snmp_staged')==1
        other.unlock_vault('fixture-master-password')
        assert other.snmp_poll('sw',interfaces=False)['recovered'] and not count(other,'monitor_snmp_staged')
        assert stage(other,other.inv.get('sw'),snapshots(other,other.inv.get('sw'),time.time()-0.001))
        other.vault.set_secret('fixture-snmp',snmp_community='fixture-private-two')
        result=other.snmp_poll('sw',interfaces=False)
        assert not result['ok'] and result['reason_code']=='DEFERRED_AUTHORITY' and not count(other,'monitor_snmp_staged')
    finally:
        other.close()


@pytest.mark.parametrize('change',['expired','payload','configuration','request'])
def test_staged_invalid_is_not_replayed(m,monkeypatch,change):
    _device(m,'sw','192.0.2.1',snmp_version='v2c');dev=m.inv.get('sw');assert stage(m,dev)
    if change=='expired':
        m.db.conn.execute('UPDATE monitor_snmp_staged SET expires_ts=0')
    if change=='payload':
        m.db.conn.execute("UPDATE monitor_snmp_staged SET payload='{}'")
    if change=='configuration':
        m.inv.upsert(name='sw',notes='changed')
    m.db.conn.commit()
    from netconfig import snmp
    monkeypatch.setattr(snmp,'poll_system',lambda *a,**k:pytest.fail('invalid stage may not be promoted or silently reacquired'))
    result=m.snmp_poll('sw',interfaces=change=='request')
    assert not result['ok'] and result['reason_code']=='DEFERRED_AUTHORITY'
    assert not count(m,'monitor_snmp_staged') and not m.inv.get_facts('sw')


def test_stage_low_reserve_and_byte_budget_do_not_block_direct_commit(m,monkeypatch):
    _device(m,'sw','192.0.2.1',snmp_version='v2c');dev=m.inv.get('sw');rows=snapshots(m,dev)
    monkeypatch.setattr(p,'history_space_available',lambda _:False)
    assert not stage(m,dev,rows)
    monkeypatch.setattr(p,'history_space_available',lambda _:True)
    monkeypatch.setattr(recovery,'MAX_TOTAL_BYTES',1)
    assert not stage(m,dev,rows) and not count(m,'monitor_snmp_staged')
    p.persist_complete_snmp_cycle(m,dev,rows,lambda:None)
    assert m.inv.get_facts('sw')['sysname']=='captured'


def test_real_sqlite_full_aborts_root_and_blocks_caught_error_writes(m):
    conn=m.db.conn
    conn.execute('CREATE TABLE fixture_full(id INTEGER PRIMARY KEY,body BLOB)');conn.commit()
    prior=conn.execute('PRAGMA max_page_count').fetchone()[0]
    pages=conn.execute('PRAGMA page_count').fetchone()[0]
    conn.execute(f'PRAGMA max_page_count={pages}')
    assert not p.history_space_available(conn)
    try:
        with pytest.raises(RuntimeError,match='aborted'):
            with conn.transaction():
                conn.execute("INSERT INTO fixture_full VALUES(1,'prior')")
                try:
                    with conn.transaction():
                        conn.execute('INSERT INTO fixture_full VALUES(2,zeroblob(8388608))')
                except sqlite3.Error as exc:
                    assert exc.sqlite_errorcode==sqlite3.SQLITE_FULL
                else:
                    pytest.fail('SQLite full not reproduced')
                assert not conn.in_transaction
                with pytest.raises(RuntimeError,match='aborted'):
                    conn.execute("INSERT INTO fixture_full VALUES(3,'must not commit')")
        assert count(m,'fixture_full')==0
    finally:
        conn.execute(f'PRAGMA max_page_count={prior}')
    with conn.transaction():
        conn.execute("INSERT INTO fixture_full VALUES(4,'recovered')")
    assert count(m,'fixture_full')==1


def test_real_sqlite_full_monitor_no_saved_disposition(m):
    _device(m,'app','192.0.2.1',device_type='system',monitor_ports='tcp/25');dev=m.inv.get('app');conn=m.db.conn
    row=dict(kind='port',target='tcp/25',status='open',value=1)
    monitor.persist_results(m,dev,[row]);old=dict(conn.execute('SELECT * FROM monitor_current_results').fetchone())
    conn.execute('CREATE TABLE fixture_full(body BLOB)')
    conn.execute('CREATE TRIGGER fixture_full_trigger AFTER UPDATE ON monitor_current_results BEGIN INSERT INTO fixture_full VALUES(zeroblob(8388608)); END');conn.commit()
    prior=conn.execute('PRAGMA max_page_count').fetchone()[0];pages=conn.execute('PRAGMA page_count').fetchone()[0]
    conn.execute(f'PRAGMA max_page_count={pages}')
    down=dict(kind='port',target='tcp/25',status='closed',value=None)
    try:
        with pytest.raises(sqlite3.Error) as err:
            monitor.persist_results(m,dev,[down])
        assert err.value.sqlite_errorcode==sqlite3.SQLITE_FULL
        assert down.get('sample_disposition')!='saved' and dict(conn.execute('SELECT * FROM monitor_current_results').fetchone())==old
        assert not m.alert_lifecycle.list()
    finally:
        conn.execute(f'PRAGMA max_page_count={prior}')
    conn.execute('DROP TRIGGER fixture_full_trigger');conn.commit()
    monitor.persist_results(m,dev,[down]);assert down['sample_disposition']=='saved'


def test_public_alert_read_uses_source_not_raw_message(console):
    m=console.m
    from netconfig.monitor_diagnostics import public_alerts
    _device(m,'sw','192.0.2.1',snmp_version='v2c')
    event=m.events.record(source_type='sensor_transition',source='device_facts',device='sw',event_type='SENSOR_STATUS_CHANGED',severity='CRITICAL',message='fixture-private-alert')
    alert=m.db.operational_alert_for_event(event['id'])
    safe=public_alerts(m,[alert])[0]
    assert safe['id']==alert['id'] and 'fixture-private-alert' not in str(safe)
    assert 'fixture-private-alert' in str(m.db.get_operational_alert(alert['id']))
    code,_,body=console.request('GET','/alerts?view=active',token=console.session())
    assert code==200 and 'fixture-private-alert' not in body
    from netconfig.apitokens import ApiTokens
    _,raw=ApiTokens(m.db.conn).create('fixture-reader',['alerts:read'],role='viewer')
    code,_,body=console.request('GET','/api/v1/alerts',headers={'Authorization':'Bearer '+raw})
    assert code==200 and 'fixture-private-alert' not in body
    assert json.loads(body)['alerts'][0]['id']==alert['id']


@pytest.mark.skipif(not sys.platform.startswith('linux'),reason='local Linux process custody')
def test_actual_worker_watchdog_survives_manager_death(m,tmp_path):
    _device(m,'sw','192.0.2.1',device_type='system',monitor_ports='tcp/25')
    ready=tmp_path/'worker-ready'
    parent_code='''import sys,subprocess
from netconfig.manager import Manager
from netconfig import monitor_schedule as s
m=Manager(sys.argv[1]);assert s.claim_check(m,'sw','*')
real=subprocess.Popen
worker="""import pathlib,sys,time,subprocess,os
from netconfig import monitor_worker as w
def acquire(job, **kwargs):
    child=subprocess.Popen([sys.executable,'-c','import time;time.sleep(30)'])
    pathlib.Path(sys.argv[1]).write_text(str(os.getpid())+' '+str(child.pid))
    time.sleep(30)
w.collect=acquire;w.main()
"""
s.subprocess.Popen=lambda *a,**kw:real([sys.executable,'-B','-c',worker,sys.argv[2]],**kw)
p=s.CheckProcess(s.worker_job(m,{'device':'sw','kind':'dns','hard_deadline':3},'*'))
p.process.wait()
'''
    proc=subprocess.Popen([sys.executable,'-B','-c',parent_code,str(tmp_path/'home'),str(ready)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    pids=[]
    try:
        end=time.monotonic()+5
        while not ready.exists() and proc.poll() is None and time.monotonic()<end:
            time.sleep(.025)
        assert ready.exists() and proc.poll() is None
        pids=list(map(int,ready.read_text().split()));proc.kill();proc.wait(timeout=3)
        assert not sched.claim_check(m,'sw','*')
        def alive(pid):
            try:
                return Path(f'/proc/{pid}/stat').read_text().split(') ',1)[1][0]!='Z'
            except FileNotFoundError:
                return False
        end=time.monotonic()+6
        while any(alive(pid) for pid in pids) and time.monotonic()<end:
            time.sleep(.05)
        assert not any(alive(pid) for pid in pids)
        assert sched.claim_check(m,'sw','*');sched.release_check(m,'sw','*')
    finally:
        if proc.poll() is None:
            proc.kill();proc.wait(timeout=3)
        if pids:
            try:
                if os.getpgid(pids[0])==pids[0]:
                    os.killpg(pids[0],9)
            except ProcessLookupError:
                pass
