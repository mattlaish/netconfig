"""Central shared SNMP bundle admission, no network contact in tests."""
import re
import time
import pytest
from test_web_ux import console, _device
from test_interface_channels import row, save as save_interface
from test_snmp_channels import setup as setup_vendor, save as save_vendor, CPU
from netconfig import stop_checks as stop, site_snmp_controller
from netconfig.monitor_schedule import claim_check, release_check


def test_snmp_only_device_hold_refuses_actual_monitor_entry(console, monkeypatch):
    m = console.m
    _device(m, 'sw', '192.0.2.1', snmp_version='v2c')
    approved = stop.preview(m, 'sw')
    assert approved['jobs'] == [stop.snmp_bundle(m.inv.get('sw'))]
    calls = []
    monkeypatch.setattr(m, '_snmp_poll_admitted', lambda *a, **k: calls.append(a) or {'ok': True})
    batch = stop.pause(m, approved, 5, 'reviewed', 'admin')
    assert m.snmp_poll('sw')['skipped'] == 'monitor-admission'
    assert m.snmp_poll_all()['sw']['skipped'] == 'monitor-admission'
    assert not calls
    stop.resume(m, 'sw', batch, 'admin')
    assert m.snmp_poll('sw')['ok'] and len(calls) == 1


def test_inflight_bundle_refuses_device_and_group_hold(console, monkeypatch):
    m = console.m
    _device(m, 'sw', '192.0.2.1', snmp_version='v2c')
    m.inv.add_group('g')
    m.inv.set_group_members('g', ['sw'])
    approved = stop.preview(m, 'sw')
    group = stop.scoped_preview(m, 'group', 'g')
    def in_flight(*args, **kw):
        with pytest.raises(ValueError, match='drained'):
            stop.pause(m, approved, 5, 'reviewed', 'admin')
        with pytest.raises(ValueError, match='drained'):
            stop.scoped_pause(m, group, 5, 'reviewed', 'admin')
        raise RuntimeError('fixture')
    monkeypatch.setattr(m, '_snmp_poll_admitted', in_flight)
    with pytest.raises(RuntimeError, match='fixture'):
        m.snmp_poll('sw')
    assert not stop.history(m, 'sw') and not stop.scoped_history(m, 'group', 'g')
    batch = stop.scoped_pause(m, group, 5, 'reviewed', 'admin')
    assert m.snmp_poll('sw')['skipped'] == 'monitor-admission'
    stop.scoped_resume(m, 'group', 'g', batch, 'admin')
    assert claim_check(m, 'sw', stop.SNMP_BUNDLE_KEY)
    release_check(m, 'sw', stop.SNMP_BUNDLE_KEY)


def test_vendor_interface_pause_recovery_without_history_mutation(console):
    m, _ = setup_vendor(console)
    t = time.time() - 20
    save_vendor(m, [(CPU, 20)], t)
    save_interface(m, [row()], t, 'fg')
    def states(now):
        return (m.snmp_channels.current('fg','vendor.fortigate.cpu','',now)['state'],
                m.interface_channels.current('fg','interface.status','1',now)['state'])
    assert states(t+1) == ('up','up')
    def count():
        return m.db.conn.execute('SELECT COUNT(*) FROM sensor_channel_samples').fetchone()[0]
    before = count()
    batch = stop.pause(m, stop.preview(m,'fg'), 5,'reviewed','admin',now=t+2)
    assert states(t+3) == ('paused','paused')
    stop.resume(m,'fg',batch,'admin',now=t+4)
    assert states(t+5) == ('unknown','unknown')
    assert count() == before
    assert stop.presentation(m,'fg',t+4,t+5,key=stop.SNMP_BUNDLE_KEY)=='unknown'
    save_vendor(m, [(CPU, 20)], t+6)
    save_interface(m, [row()], t+6, 'fg')
    assert states(t+7)==('up','up')


def test_web_snmp_only_review_is_explicit_and_admin_only(console):
    m=console.m
    _device(m,'sw','192.0.2.1',snmp_version='v2c')
    admin=console.session('admin');viewer=console.session('viewer')
    code,_,page=console.request('GET','/notification-pause?scope=device&target=sw',token=admin)
    assert code==200 and 'snmp-bundle' in page and 'Stop reviewed device checks' in page
    token=re.findall(r'name=token value="([^"]+)"',page)[-1]
    form={'scope':'device','target':'sw','action':'stop','minutes':5,'reason':'reviewed','token':token,'csrf':'ux-csrf'}
    assert console.request('POST','/notification-pause',form,token=viewer)[0]==403
    assert console.request('POST','/notification-pause',dict(form,csrf='wrong'),token=admin)[0]==403
    assert console.request('POST','/notification-pause',form,token=admin)[0]==303
    assert stop.active(m,'sw')


def test_group_hold_only_reviewed_members_and_config_drift(console,monkeypatch):
    m=console.m
    for name in ('a','b'):
        _device(m,name,'192.0.2.1',snmp_version='v2c')
    m.inv.add_group('g');m.inv.set_group_members('g',['a'])
    approved=stop.scoped_preview(m,'group','g')
    m.inv.set_group_members('g',['a','b'])
    with pytest.raises(ValueError, match='Scope changed'):
        stop.scoped_pause(m,approved,5,'reviewed','admin')
    m.inv.set_group_members('g',['a'])
    batch=stop.scoped_pause(m,approved,5,'reviewed','admin')
    m.inv.set_group_members('g',['a','b'])
    monkeypatch.setattr(m,'_snmp_poll_admitted',lambda *a,**k:{'ok':True})
    assert m.snmp_poll('a')['skipped']=='monitor-admission'
    assert m.snmp_poll('b')['ok']
    stop.scoped_resume(m,'group','g',batch,'admin')
    assert m.snmp_poll('a')['ok']


def test_actual_poll_boundary_and_recovery(console, monkeypatch):
    from netconfig import snmp
    m=console.m
    _device(m,'sw','192.0.2.1',snmp_version='v2c')
    calls=[]
    monkeypatch.setattr(m,'_snmp_params_for',lambda dev:('v2c','fixture',None,161))
    monkeypatch.setattr(m,'_refresh_topology_identity',lambda *a,**kw:None)
    monkeypatch.setattr(m,'_poll_vendor_mibs',lambda *a,**kw:{})
    def poll_system(*a,**kw):
        calls.append('system')
        return {'reachable':True,'sysname':'fixture','sysobjectid':'1.3.6.1.4.1.99999'}
    monkeypatch.setattr(snmp,'poll_system',poll_system)
    assert m.snmp_poll('sw',interfaces=False)['ok']
    before=m.inv.get_facts('sw')['last_polled']
    batch=stop.pause(m,stop.preview(m,'sw'),5,'reviewed','admin')
    assert site_snmp_controller.system_state(m,'sw')=='unknown'
    assert m.snmp_poll('sw',interfaces=False)['skipped']=='monitor-admission'
    assert calls==['system'] and m.inv.get_facts('sw')['last_polled']==before
    stop.resume(m,'sw',batch,'admin')
    assert site_snmp_controller.system_state(m,'sw')=='unknown'
    assert m.snmp_poll('sw',interfaces=False)['ok']
    assert calls==['system','system'] and m.inv.get_facts('sw')['last_polled']>before
    assert site_snmp_controller.system_state(m,'sw') is None


def test_snmp_device_hold_survives_restart_and_expires(tmp_path,monkeypatch):
    from netconfig.manager import Manager
    path=str(tmp_path/'home');m=Manager(path)
    _device(m,'sw','192.0.2.1',snmp_version='v2c')
    now=time.time()
    batch=stop.pause(m,stop.preview(m,'sw'),5,'reviewed','admin',now=now)
    m.close()
    m=Manager(path)
    try:
        assert stop.active(m,'sw',now+1,key=stop.SNMP_BUNDLE_KEY)['batch']==batch
        assert m.snmp_poll('sw')['skipped']=='monitor-admission'
        assert stop.active(m,'sw',now+300,key=stop.SNMP_BUNDLE_KEY) is None
        assert stop.presentation(m,'sw',now,now+301,key=stop.SNMP_BUNDLE_KEY)=='unknown'
        assert stop.presentation(m,'sw',now+301,now+302,key=stop.SNMP_BUNDLE_KEY) is None
        m.inv.upsert(name='sw',host='192.0.2.2')
        assert stop.active(m,'sw',now+1,key=stop.SNMP_BUNDLE_KEY) is None
    finally:
        m.close()


def test_snmp_advisory_spans_and_recovery_never_credit_sla(console):
    from netconfig import availability_policy_time as policy
    from netconfig.history_rollup import day_start
    m,_=setup_vendor(console)
    m.settings['optional_availability_reports']=True
    t=time.time()-35
    save_vendor(m,[(CPU,20)],t)
    save_interface(m,[row()],t,'fg')
    vendor=m.channels.for_device('fg','vendor.fortigate.cpu','')
    iface=m.channels.for_device('fg','interface.status','1')
    batch=stop.pause(m,stop.preview(m,'fg'),5,'reviewed','admin',now=t+1)
    a=policy.capture(m,{},set(),None,now=t+2,monotonic=100)
    b=policy.capture(m,{},set(),a,now=t+12,monotonic=110)
    for item in (vendor,iface):
        assert b[2][(item['id'],'SNMP_STOP_OBSERVED')][1]==batch
        assert policy.snmp_observed(m.db.conn,item['id'],int(day_start(t)))['SNMP_STOP_OBSERVED']==10
    stop.resume(m,'fg',batch,'admin',now=t+13)
    c=policy.capture(m,{},set(),b,now=t+14,monotonic=112)
    d=policy.capture(m,{},set(),c,now=t+22,monotonic=120)
    e=policy.capture(m,{},set(),d,now=t+32,monotonic=130)
    assert e[2][(vendor['id'],'SNMP_RECOVERY_WAIT')][1]==batch
    counts=policy.snmp_observed(m.db.conn,vendor['id'],int(day_start(t)))
    assert counts=={'SNMP_STOP_OBSERVED':10,'SNMP_RECOVERY_WAIT':10}
    raw=policy._saved(m.db.conn,vendor['id'],int(day_start(t)))
    assert policy._partition(raw['spans'],t,t+32)==[]
    save_vendor(m,[(CPU,20)],t+33)
    f=policy.capture(m,{},set(),e,now=t+34,monotonic=132)
    assert (vendor['id'],'SNMP_RECOVERY_WAIT') not in f[2]


def test_scheduler_observes_snmp_without_starting_network_worker(console,monkeypatch):
    from netconfig import availability_policy_time as policy
    from netconfig.monitor_schedule import MonitorSchedule
    from netconfig.history_rollup import day_start
    m,_=setup_vendor(console)
    m.settings['optional_availability_reports']=True
    t=time.time()-25
    save_vendor(m,[(CPU,20)],t)
    item=m.channels.for_device('fg','vendor.fortigate.cpu','')
    stop.pause(m,stop.preview(m,'fg'),5,'reviewed','admin',now=t+1)
    readings=iter([(t+2,100),(t+12,110)])
    monkeypatch.setattr(policy,'clock',lambda:next(readings))
    monkeypatch.setattr(m.ping,'jobs',lambda:[])
    def no_probe(*a,**kw):
        pytest.fail('advisory observation must not start a worker')
    s=MonitorSchedule(m,30,process_factory=no_probe)
    try:
        s.tick(legacy=False);s.tick(legacy=False)
        assert policy.snmp_observed(m.db.conn,item['id'],int(day_start(t)))['SNMP_STOP_OBSERVED']==10
        assert not s.active
    finally:
        s.close()
