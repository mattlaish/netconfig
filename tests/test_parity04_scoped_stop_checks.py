"""Local exact acquisition scope: no network contact or remote authority."""
import re
import time
import pytest
from test_web_ux import console, _device
from test_monitor_schedule import schedule
from test_parity04_availability_cadence import setup, check
from netconfig import stop_checks as stop, monitor, availability_reports as sla, service_channels
from netconfig.monitor_schedule import claim_check, release_check
from netconfig.manager import Manager


def test_sensor_admission_and_freshness(console):
    m=setup(console.m); t=time.time()-20
    a=check(m,t,'closed'); b=check(m,t,'open',target='tcp/26')
    approved=stop.scoped_preview(m,'sensor',a['id']); key=approved['jobs'][0]['key']
    batch=stop.scoped_pause(m,approved,5,'change','admin',now=t+1)
    assert not claim_check(m,'a',key)
    assert not claim_check(m,'a','*')
    with pytest.raises(ValueError,match='Stop-check'):
        monitor.run_device_checks(m,m.inv.get('a'))
    assert service_channels.current(m,'a','service.port_state','tcp/25',t+2)['state']=='paused'
    assert service_channels.current(m,'a','service.port_state','tcp/26',t+2)['state']=='up'
    s,_=schedule(console)
    try:
        s.tick(); assert {job['target'] for job,_,_ in s.active.values()}=={'tcp/26'}
    finally:
        s.close()
    stop.scoped_resume(m,'sensor',a['id'],batch,'admin',now=t+3)
    assert service_channels.current(m,'a','service.port_state','tcp/25',t+4)['state']=='unknown'
    check(m,t+5,'open'); check(m,t+6,'open'); check(m,t+6,'open',target='tcp/26')
    assert service_channels.current(m,'a','service.port_state','tcp/25',t+7)['state']=='up'
    assert sla.report(m,a['id'],t,t+6,now=t+7)['seconds']['UNKNOWN']==5
    assert sla.report(m,b['id'],t,t+6,now=t+7)['seconds']['UP']==6


def test_group_atomic_drain_and_snapshot(console):
    m=setup(console.m);check(m,time.time()-1)
    _device(m,'b','127.0.0.1',device_type='system',monitor_ports='tcp/25')
    _device(m,'c','127.0.0.2',device_type='system',monitor_ports='tcp/25')
    m.inv.add_group('g');m.inv.set_group_members('g',['a','b'])
    preview=stop.scoped_preview(m,'group','g'); assert len(preview['jobs'])==3
    assert claim_check(m,'b','*')
    try:
        with pytest.raises(ValueError,match='drained'):
            stop.scoped_pause(m,preview,5,'change','admin')
        assert stop.scoped_history(m,'group','g')==[]
    finally:
        release_check(m,'b','*')
    m.inv.set_group_members('g',['a','b','c'])
    with pytest.raises(ValueError,match='Scope changed'):
        stop.scoped_pause(m,preview,5,'change','admin')
    m.inv.set_group_members('g',['a','b'])
    batch=stop.scoped_pause(m,preview,5,'change','admin')
    m.inv.set_group_members('g',['a','b','c'])
    assert not claim_check(m,'a','*') and not claim_check(m,'b','*')
    assert claim_check(m,'c','*');release_check(m,'c','*')
    with pytest.raises(ValueError,match='matching'):
        stop.scoped_resume(m,'group','other',batch,'admin')
    stop.scoped_resume(m,'group','g',batch,'admin')
    assert claim_check(m,'a','*');release_check(m,'a','*')


def test_restart_binding_and_expiry(tmp_path):
    path=str(tmp_path/'home');m=setup(Manager(path));a=check(m,time.time()-1);now=time.time()
    approved=stop.scoped_preview(m,'sensor',a['id']);key=approved['jobs'][0]['key']
    batch=stop.scoped_pause(m,approved,5,'change','admin',now=now);m.close()
    m=Manager(path)
    try:
        assert stop.active(m,'a',now+1,key=key)['batch']==batch
        assert stop.active(m,'a',now+300,key=key) is None
        m.inv.upsert(name='a',host='192.0.2.2')
        assert stop.active(m,'a',now+1,key=key) is None
    finally:
        m.close()


def test_actual_web_scope_and_resume(console):
    m=setup(console.m);a=check(m,time.time()-1);sid=a['id'];admin=console.session('admin');viewer=console.session('viewer')
    url='/notification-pause?scope=sensor&target='+sid
    code,_,page=console.request('GET',url,token=admin)
    assert code==200 and 'Stop reviewed sensor checks' in page
    token=re.findall(r'name=token value="([^"]+)"',page)[-1]
    form={'scope':'sensor','target':sid,'action':'stop','minutes':5,'reason':'change','token':token,'csrf':'ux-csrf'}
    assert console.request('POST','/notification-pause',form,token=viewer)[0]==403
    assert console.request('POST','/notification-pause',dict(form,csrf='wrong'),token=admin)[0]==403
    assert console.request('POST','/notification-pause',form,token=admin)[0]==303
    assert console.request('POST','/notification-pause',form,token=admin)[0]==409
    batch=stop.scoped_history(m,'sensor',sid)[0]['batch']
    assert console.request('POST','/notification-pause',dict(form,action='stop_resume',batch=batch),token=admin)[0]==303
    assert stop.scoped_history(m,'sensor',sid)[0]['cancelled_by']=='tester'


def test_http_tls_pair_is_one_job_and_both_current_states_pause(console):
    from test_service_channels import setup as app_setup,save,rows
    m=app_setup(console);m.settings['optional_availability_reports']=True
    items=save(m,rows());tls=next(x for x in items if x['sensor_type']=='application.tls_valid')
    preview=stop.scoped_preview(m,'sensor',tls['id'])
    assert len(preview['jobs'])==1 and preview['jobs'][0]['kind']=='http'
    batch=stop.scoped_pause(m,preview,5,'certificate work','admin')
    for kind in ('application.http_status','application.tls_valid'):
        assert service_channels.current(m,'app',kind,'https://example.com/')['state']=='paused'
    s,_=schedule(console)
    try:
        s.tick()
        assert s.active and all(job['kind']=='port' for job,_,_ in s.active.values())
    finally:
        s.close()
    stop.scoped_resume(m,'sensor',tls['id'],batch,'admin')
    assert service_channels.current(m,'app','application.http_status','https://example.com/')['state']=='unknown'


def test_ping_scope_manual_refusal_and_unrelated_service_admission(console):
    from test_sensor_channels_ping import setup as ping_setup,save
    m=ping_setup(console);item=save(m)
    m.inv.upsert(name='router',device_type='system',monitor_ports='tcp/25')
    preview=stop.scoped_preview(m,'sensor',item['id'])
    assert preview['jobs'][0]['kind']=='ping'
    stop.scoped_pause(m,preview,5,'pause Ping','admin')
    assert m.ping.current('router')['state']=='paused'
    with pytest.raises(ValueError,match='Stop-check'):
        m.ping.run_now('router')
    service=next(j for j in stop.saved_jobs(m,m.inv.get('router')) if j['kind']=='port')
    assert claim_check(m,'router',service['key']);release_check(m,'router',service['key'])


def test_group_remote_member_refused_without_any_hold(console):
    from test_site_collectors import setup as site_setup
    m=setup(console.m);check(m,time.time()-1);site_setup(console)
    m.inv.add_group('mixed');m.inv.set_group_members('mixed',['a','remote'])
    with pytest.raises(ValueError,match='remote'):
        stop.scoped_preview(m,'group','mixed')
    assert stop.scoped_history(m,'group','mixed')==[]
    assert claim_check(m,'a','*');release_check(m,'a','*')


def test_additive_scoped_schema_upgrade_and_postgres_contract(tmp_path):
    import sqlite3
    from netconfig.db import Database
    from netconfig.postgres_core import postgres_schema_statements
    path=str(tmp_path/'db');db=Database(path);db.close()
    with sqlite3.connect(path) as c:
        c.execute('DROP TABLE monitor_scoped_stop_holds')
    db=Database(path)
    try:
        assert db.conn.execute('SELECT COUNT(*) FROM monitor_scoped_stop_holds').fetchone()[0]==0
    finally:
        db.close()
    assert 'CREATE TABLE IF NOT EXISTS monitor_scoped_stop_holds' in '\n'.join(postgres_schema_statements())
