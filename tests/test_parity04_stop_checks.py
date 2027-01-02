"""Local controller Stop-check admission and evidence boundaries."""
import re
import time
import pytest
from test_web_ux import console, _device
from test_monitor_schedule import schedule
from test_parity04_availability_cadence import setup, check
from netconfig import stop_checks as stop, monitor, availability_reports as sla
from netconfig.manager import Manager
from netconfig.monitor_schedule import claim_check, release_check


def test_drain_required_and_scope_drift(console):
    m=setup(console.m)
    check(m,time.time()-1)
    approved=stop.preview(m,'a')
    assert len(approved['jobs'])==2
    assert claim_check(m,'a','*')
    try:
        with pytest.raises(ValueError,match='drained'):
            stop.pause(m,approved,5,'change','admin')
        assert not stop.history(m,'a')
    finally:
        release_check(m,'a','*')
    m.inv.upsert(name='a',monitor_ports='tcp/25,tcp/26,tcp/27')
    with pytest.raises(ValueError,match='Scope changed'):
        stop.pause(m,approved,5,'change','admin')
    assert not stop.history(m,'a')


def test_scheduler_and_manual_admission_resume(console,monkeypatch):
    m=setup(console.m)
    check(m,time.time()-1)
    _device(m,'b','127.0.0.1',device_type='system',monitor_ports='tcp/25')
    batch=stop.pause(m,stop.preview(m,'a'),5,'change','admin')
    s,clock=schedule(console)
    try:
        s.tick()
        assert {j['device'] for j,p,t in s.active.values()}=={'b'}
        with pytest.raises(ValueError,match='Stop-check'):
            monitor.run_device_checks(m,m.inv.get('a'))
        assert not claim_check(m,'a','*')
        with pytest.raises(ValueError,match='Resume'):
            stop.pause(m,stop.preview(m,'a'),5,'again','admin')
        with pytest.raises(ValueError,match='matching'):
            stop.resume(m,'b',batch,'admin')
        stop.resume(m,'a',batch,'admin')
        clock[0]=1
        s.tick()
        assert 'a' in {j['device'] for j,p,t in s.active.values()}
        assert stop.history(m,'a')[0]['cancelled_by']=='admin'
    finally:
        s.close()


def test_expiry_restart_and_named_identity_change(tmp_path):
    path=str(tmp_path/'instance')
    m=setup(Manager(path))
    now=time.time()
    check(m,now-1)
    batch=stop.pause(m,stop.preview(m,'a'),5,'change','admin',now=now)
    m.close()
    m=Manager(path)
    try:
        assert stop.active(m,'a',now+1)['batch']==batch
        assert not claim_check(m,'a','*')
        m.inv.upsert(name='a',monitor_ports='tcp/25')
        assert stop.active(m,'a',now+2)['batch']==batch
        assert stop.active(m,'a',now+300) is None
    finally:
        m.close()


def test_continuity_break_not_sla_exclusion(console):
    m=setup(console.m)
    now=time.time()-20
    item=check(m,now)
    check(m,now+2)
    batch=stop.pause(m,stop.preview(m,'a'),5,'change','admin',now=now+3)
    stop.resume(m,'a',batch,'admin',now=now+5)
    check(m,now+6)
    check(m,now+8)
    result=sla.report(m,item['id'],now,now+8,now=now+9)
    assert result['seconds']==pytest.approx({'UP':4,'DOWN':0,'UNKNOWN':4,'PAUSED':0})


def test_web_review_admin_csrf_and_separate_timeline(console):
    m=setup(console.m)
    check(m,time.time()-1)
    url='/notification-pause?scope=device&target=a'
    viewer=console.session('viewer');admin=console.session('admin')
    code,_,page=console.request('GET',url,token=viewer)
    assert code==200 and 'Stop reviewed device checks' not in page
    code,_,page=console.request('GET',url,token=admin)
    assert code==200 and 'Stop reviewed device checks' in page
    token=re.findall(r'name=token value="([^"]+)"',page)[-1]
    form={'scope':'device','target':'a','action':'stop','minutes':5,'reason':'change','token':token,'csrf':'ux-csrf'}
    assert console.request('POST','/notification-pause',form,token=viewer)[0]==403
    assert console.request('POST','/notification-pause',dict(form,csrf='wrong'),token=admin)[0]==403
    assert console.request('POST','/notification-pause',form,token=admin)[0]==303
    assert not claim_check(m,'a','*')
    code,_,page=console.request('GET',url,token=admin)
    assert code==200 and 'Recorded Stop-check timeline' in page and 'Resume checks' in page
    batch=stop.history(m,'a')[0]['batch']
    assert console.request('POST','/notification-pause',dict(form,action='stop_resume',batch=batch),token=admin)[0]==303
    assert claim_check(m,'a','*')
    release_check(m,'a','*')


def test_additive_schema_and_postgres_refusal(tmp_path):
    import sqlite3
    from netconfig.db import Database
    from netconfig.postgres_core import postgres_schema_statements
    from types import SimpleNamespace
    path=str(tmp_path/'legacy.db')
    db=Database(path);db.close()
    with sqlite3.connect(path) as conn:
        conn.execute('DROP TABLE monitor_stop_holds')
    db=Database(path)
    try:
        assert db.conn.execute('SELECT COUNT(*) AS n FROM monitor_stop_holds').fetchone()['n']==0
    finally:
        db.close()
    assert 'CREATE TABLE IF NOT EXISTS monitor_stop_holds' in '\\n'.join(postgres_schema_statements())
    with pytest.raises(ValueError,match='SQLite'):
        stop.preview(SimpleNamespace(db=SimpleNamespace(dialect='postgres')),'a')


def test_paused_master_and_fresh_after_resume(console):
    from netconfig import service_channels
    m=setup(console.m)
    t=time.time()-15
    item=check(m,t,'closed')
    assert service_channels.current(m,'a','service.port_state','tcp/25',t+1)['state']=='down'
    batch=stop.pause(m,stop.preview(m,'a'),5,'change','admin',now=t+2)
    assert service_channels.current(m,'a','service.port_state','tcp/25',t+3)['state']=='paused'
    assert m.sensor_dependencies._health(m.channels.get(item['id']),t+3)=='PAUSED'
    stop.resume(m,'a',batch,'admin',now=t+4)
    assert service_channels.current(m,'a','service.port_state','tcp/25',t+5)['state']=='unknown'
    assert m.sensor_dependencies._health(m.channels.get(item['id']),t+5)=='UNKNOWN'
    check(m,t+6,'open')
    assert service_channels.current(m,'a','service.port_state','tcp/25',t+7)['state']=='up'


def test_replacement_host_does_not_inherit_hold(console):
    m=setup(console.m)
    check(m,time.time()-1)
    batch=stop.pause(m,stop.preview(m,'a'),5,'change','admin')
    assert stop.active(m,'a')['batch']==batch
    m.inv.upsert(name='a',host='192.0.2.2')
    assert stop.active(m,'a') is None
    assert claim_check(m,'a','*')
    release_check(m,'a','*')
    assert stop.history(m,'a')[0]['batch']==batch
