"""Bounded central saving and explicit, fresh link alarm authority."""
import time
import pytest
from test_interface_channels import console, setup, save, row, count
from test_monitor_schedule import schedule, claim_check, release_check
from test_web_ux import _device
from test_network_intelligence_ni3 import _trap
from netconfig import snmp, snmp_trap, topology, monitor
from netconfig.monitor_persistence import central_snmp_projection
from netconfig.monitor_schedule import MAX_TICK_SAVE_ATTEMPTS
from netconfig.l3topology import L3TopologyService


@pytest.mark.parametrize('expire', [False, True])
def test_tick_budget_keeps_slots_and_observation_time(console, monkeypatch, expire):
    m = console.m
    for i in range(20):
        _device(m, f'd{i:02}', '127.0.0.1', device_type='system', monitor_ports='tcp/25')
    s, now = schedule(console, workers=32)
    saved = []
    monkeypatch.setattr(s, '_save', lambda job, rows: saved.append((job['key'], rows[0]['observed_at'])))
    try:
        for _ in range(3):
            s.tick()
        assert len(s.active) == 20
        if expire:
            now[0] = 21
        else:
            for _, process, _ in s.active.values():
                process.finished = True
        processes = [p for _, p, _ in s.active.values()]
        s.tick()
        assert s.status['save_attempts'] == MAX_TICK_SAVE_ATTEMPTS == 8
        assert s.status['deferred_saves'] == len(s.active) == 12
        if expire:
            assert all(p.killed for p in processes)
        ready = dict(s.ready_at)
        key, (job, _, _) = next(iter(s.active.items()))
        assert not claim_check(m, job['device'], key)
        s.tick()
        assert s.status['save_attempts'] == 8 and len(s.active) == 4
        s.tick()
        assert s.status['save_attempts'] == 4 and not s.active
        assert len({k for k, _ in saved}) == len(saved) == 20
        assert all(ready[k] == at for k, at in saved if k in ready)
        assert claim_check(m, job['device'], key)
        release_check(m, job['device'], key)
    finally:
        s.close()


def test_default_collect_only_explicit_link_selection_and_recovery(console):
    m = setup(console)
    at = time.time() - 40
    save(m, [row()], at)
    save(m, [row(oper='down')], at + 10)
    assert not m.alert_lifecycle.list(state='OPEN')
    assert any(e['device']=='sw' for e in m.events.list())
    item = m.channels.for_device('sw', 'interface.status', '1')
    assert 'oper' not in item['limits']
    m.channels.save_policy(item['id'], item['revision'], 'oper', {**item['limits'], 'oper': {}}, 'test')
    save(m, [row(oper='down')], at + 20)
    active = m.alert_lifecycle.list(state='OPEN')
    assert len(active) == 1 and active[0]['correlation_key'] == 'sensor:interface.status|sw|1'
    save(m, [row()], at + 30)
    assert m.db.get_operational_alert(active[0]['id'])['state'] == 'RESOLVED'


@pytest.mark.parametrize('ifindex,selected', [(1, False), (99, True), (1, True)])
def test_wire_link_trap_without_fresh_selected_poll_never_authorizes(console, monkeypatch, ifindex, selected):
    m = setup(console)
    _device(m, 'child', '192.0.2.2')
    m.db.set_topology_interfaces('sw', [{'ifindex':'1','name':'Gi1','descr':'Gi1'}])
    m.db.set_neighbors('sw', [{'protocol':'lldp','local_port':'Gi1','neighbor_device':'child',
        'sys_name':'child','managed_neighbor':True,'resolution_state':'RESOLVED','port_id':'Gi24'}])
    save(m, [row(oper='down')], time.time()-20)
    if selected:
        item = m.channels.for_device('sw', 'interface.status', '1')
        m.channels.save_policy(item['id'], item['revision'], 'oper', {**item['limits'],'oper':{}}, 'test')
    monkeypatch.setattr(m, 'snmp_poll', lambda name: {'ok':True})
    c = snmp_trap.Collector(m)
    c._handle(time.time(), '192.0.2.1', 40000, _trap(ifindex=ifindex))
    assert m.events.suppressions(True) == []
    assert not m.alert_lifecycle.list(state='OPEN')
    assert any(e['event_type']=='LINK_DOWN' for e in m.events.list())


def test_derived_projection_rollback_keeps_raw_interface(console, monkeypatch):
    m = setup(console)
    at = time.time()-10
    m.inv.set_interfaces('sw', [row(oper='down')], observed_at=at)
    before = count(m, 'sensor_channel_samples')
    original = m.events.record
    def fail(**kw):
        raise RuntimeError('injected event failure')
    monkeypatch.setattr(m.events, 'record', fail)
    with pytest.raises(RuntimeError):
        central_snmp_projection(m, 'sw', lambda: m._refresh_sensors_and_bridge_events('sw'))
    assert count(m, 'sensor_channel_samples') == before
    assert m.inv.get_interfaces('sw')[0]['oper'] == 'down'
    monkeypatch.setattr(m.events, 'record', original)
    central_snmp_projection(m, 'sw', lambda: m._refresh_sensors_and_bridge_events('sw'))
    assert count(m, 'sensor_channel_samples') == before+1


def test_bulk_snmp_aggregate_once(console, monkeypatch):
    m = setup(console)
    _device(m, 'sw2', '192.0.2.2', snmp_version='v2c')
    calls = []
    monkeypatch.setattr(m, 'snmp_poll', lambda name, **kw: calls.append((name,kw)) or {'ok':True})
    aggregates = []
    monkeypatch.setattr(m.sensors, 'refresh_endpoint_evidence', lambda device: aggregates.append(device))
    assert set(m.snmp_poll_all()) == {'sw','sw2'}
    assert len(calls) == 2 and all(not kw['refresh_aggregate'] for _,kw in calls)
    assert aggregates == [''] and not m.snmp_aggregate_error


@pytest.mark.parametrize('value', [None, '', 'None', '0:1:2:3:4:5', b'\x00', 'zzzzzzzzzzzz'])
def test_missing_invalid_mac_never_becomes_identifier(value):
    assert snmp._mac_from_octets(value) == ''


@pytest.mark.parametrize('value', ['00:11:22:33:44:55','00-11-22-33-44-55','0011.2233.4455','001122334455',b'\x00\x11\x22\x33\x44\x55'])
def test_valid_central_mac_encodings(value):
    assert snmp._mac_from_octets(value) == '00:11:22:33:44:55'


def test_arp_walk_with_missing_mac(console, monkeypatch):
    phys = '.1.3.6.1.2.1.4.22.1.2'
    monkeypatch.setattr(snmp, 'walk_table', lambda *a, **kw: {
        '1.192.0.2.3': {phys:None}, '1.192.0.2.4':{phys:'00:11:22:33:44:55'}})
    assert [r['ip'] for r in snmp.poll_arp('192.0.2.1')] == ['192.0.2.4']


@pytest.mark.parametrize('tail', ['1.2.3.4.5.256','1.2.3.4.5.-1','1.2.3.4.5.x','1.2.3.4.5.6.7'])
def test_invalid_fdb_tail_not_truncated_into_other_mac(tail):
    assert snmp._mac_from_oid_tail(tail) == ''


def test_suppression_rejects_stale_unscoped_and_truncated_graph(console, monkeypatch):
    m = setup(console)
    at = time.time()
    def edge(dst, ts):
        return {'device':'sw','neighbor_device':dst,'local_port':'Gi1','ts':ts,
                'managed_neighbor':True,'resolution_state':'RESOLVED'}
    monkeypatch.setattr(m, 'topology', lambda: [edge('child', at-7200)])
    assert m.events.suppress_downstream('sw','Gi1',1,now=at) == []
    monkeypatch.setattr(m, 'topology', lambda: [edge('child', at)])
    assert m.events.suppress_downstream('sw','',1,now=at) == []
    graph = [edge(f'child{i}',at) for i in range(260)]
    assert topology.downstream_impact(graph,'sw','Gi1')['truncated']
    monkeypatch.setattr(m, 'topology', lambda: graph)
    assert m.events.suppress_downstream('sw','Gi1',1,now=at) == []


@pytest.mark.parametrize('ts,ttl,source,expected', [(90,20,'SNMP',True),(60,20,'SNMP',False),
    (101,20,'SNMP',False),(90,0,'SNMP',False),(90,0,'MANUAL',True),(float('nan'),20,'SNMP',False)])
def test_route_freshness(ts,ttl,source,expected):
    assert L3TopologyService._fresh({'observed_ts':ts,'max_age_seconds':ttl,'source_kind':source},100)==expected


@pytest.mark.parametrize('expire_observation', [False, True])
def test_expired_dependency_rechecks_current_condition_without_rewriting_event(console, expire_observation):
    m = setup(console)
    at = time.time()-40
    save(m, [row()], at)
    item = m.channels.for_device('sw', 'interface.status', '1')
    m.channels.save_policy(item['id'], item['revision'], 'oper', {**item['limits'],'oper':{}}, 'test')
    parent = m.events.record(source_type='test', device='root', now=at, severity='INFO')
    until = time.time()+10
    m.db.add_operational_suppression(at, until, 'root','1','sw',parent['id'],'upstream_link_down')
    save(m, [row(oper='down')], at+10)
    events = [e for e in m.events.list() if e['event_type']=='interface.down']
    assert len(events)==1 and events[0]['suppressed']==1
    assert not m.alert_lifecycle.list(state='OPEN')
    now = until+10000 if expire_observation else until+1
    changed = m.alert_lifecycle.reconcile_sensor_conditions(device='sw', now=now)
    assert bool(changed) is not expire_observation
    assert len(m.alert_lifecycle.list(state='OPEN')) == (0 if expire_observation else 1)
    assert m.events.get(events[0]['id'])['suppressed']==1
    assert not m.alert_lifecycle.reconcile_sensor_conditions(device='sw', now=now)


def test_link_policy_web_form_persists_explicit_selection(console):
    m = setup(console)
    save(m, [row()], time.time()-10)
    item = m.channels.for_device('sw','interface.status','1')
    token = console.session()
    code, _, body = console.request('GET', '/sensor-channels?id='+item['id'], token=token)
    assert code==200 and 'name="link_alert"' in body
    assert 'name="link_alert" value="1" checked' not in body
    form = {'csrf':'ux-csrf','id':item['id'],'revision':item['revision'],'primary':'oper','link_alert':'1'}
    code,_,_ = console.request('POST','/channel-policy',form,token=token)
    assert code in (302,303)
    selected = m.channels.for_device('sw','interface.status','1')
    assert 'oper' in selected['limits']
    form.pop('link_alert'); form['revision']=selected['revision']
    code,_,_ = console.request('POST','/channel-policy',form,token=token)
    assert code in (302,303)
    assert 'oper' not in m.channels.for_device('sw','interface.status','1')['limits']


def test_tick_launch_failures_count_against_save_budget(console, monkeypatch):
    m = console.m
    for i in range(12):
        _device(m, f'd{i:02}', '127.0.0.1', device_type='system', monitor_ports='tcp/25')
    s, _ = schedule(console, workers=32)
    saved=[]
    def fail(job):
        raise RuntimeError('worker unavailable')
    s.process_factory=fail
    monkeypatch.setattr(s, '_save', lambda job, rows: saved.append(job['key']))
    try:
        s.tick()
        assert s.status['save_attempts']==8 and len(saved)==8 and not s.active
        s.tick()
        assert s.status['save_attempts']==4 and len(set(saved))==12
    finally:
        s.close()


@pytest.mark.parametrize('failure', ['raw_topology', 'projection'])
def test_actual_central_snmp_pipeline_rolls_back_all_acquired_categories(console, monkeypatch, failure):
    m=setup(console)
    m.inv.upsert(name='sw',device_type='system')
    save(m,[row()],time.time()-30)
    before=m.inv.get_interfaces('sw')[0]['ts']
    previous=m.inv.get_facts('sw')
    receipts=count(m,'monitor_skipped_receipts')
    n=count(m,'sensor_channel_samples')
    monkeypatch.setattr(snmp,'poll_system',lambda *a,**kw:{'reachable':True,'sysobjectid':'1.3.6.1.4.1.9','uptime_ticks':103000})
    monkeypatch.setattr(snmp,'poll_interfaces',lambda *a,**kw:[row(oper='down')])
    monkeypatch.setattr(m,'_refresh_topology_identity',lambda *a,**kw:None)
    monkeypatch.setattr(m,'_poll_vendor_mibs',lambda *a,**kw:{'objects':0})
    def fail(*a,**kw):
        raise RuntimeError('injected transaction error')
    if failure=='raw_topology':
        monkeypatch.setattr(m.db,'set_topology_interfaces',fail)
    else:
        monkeypatch.setattr(m.events,'record',fail)
    result=m.snmp_poll('sw')
    assert not result['ok'] and not result['raw_system_saved'] and result['reason_code']=='PERSISTENCE_FAILED'
    assert m.inv.get_facts('sw')==previous
    assert count(m,'sensor_channel_samples')==n
    assert count(m,'monitor_skipped_receipts')==receipts
    assert result['projection_error']
    assert m.inv.get_interfaces('sw')[0]['ts']==before
    assert m.inv.get_interfaces('sw')[0]['oper']=='up'
    assert not m.db.conn.execute('SELECT 1 FROM monitor_snmp_pending').fetchone()
