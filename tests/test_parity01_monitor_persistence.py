"""Actual central monitor transaction, replay and additive legacy migration."""
import copy
import sqlite3
import time

import pytest

from netconfig import monitor
from netconfig.db import Database, _schema_statements
from netconfig.manager import Manager
from netconfig.monitor_persistence import MAX_ROWS
from netconfig.postgres_core import postgres_schema_statements
from test_web_ux import _device


@pytest.fixture
def manager(tmp_path):
    m = Manager(str(tmp_path / 'home'))
    _device(m, 'app', '192.0.2.1', device_type='system,application',
            monitor_ports='tcp/25', monitor_urls='https://example.com/')
    yield m
    m.close()


def rows():
    return [dict(kind='http', target='https://example.com/', status='503', value=0),
            dict(kind='tls', target='https://example.com/', status='invalid', value=-1)]


def save(m, samples):
    return monitor.persist_results(m, m.inv.get('app'), samples)


TABLES = ('monitor_results', 'channel_sensors', 'channel_conditions', 'sensor_channel_samples',
          'sensors', 'sensor_observations', 'sensor_transitions', 'operational_events',
          'operational_alerts', 'notification_deliveries')


def state(m):
    return {table: [dict(r) for r in m.db.conn.execute('SELECT * FROM '+table).fetchall()]
            for table in TABLES}


def test_atomic_replay_same_content(manager):
    m = manager
    batch = rows()
    save(m, batch)
    before = state(m)
    assert len(before['monitor_results']) == 2
    assert len(before['sensor_channel_samples']) == 2
    assert len(before['sensors']) == 4
    assert before['operational_alerts']
    assert all(r['sample_id'] and r['sample_digest'] for r in before['monitor_results'])
    assert save(m, copy.deepcopy(batch)) == []
    assert state(m) == before


@pytest.mark.parametrize('field,value', [('status','200'), ('value',1), ('detail','changed'),
                                         ('observed_at',None), ('target','https://other.example/')])
def test_conflicting_replay_refused(manager, field, value):
    m=manager
    batch=rows();save(m,batch)
    before=state(m)
    new=copy.deepcopy(batch)
    new[0][field] = new[0]['observed_at'] - 1 if field == 'observed_at' else value
    with pytest.raises(ValueError):
        save(m,new)
    assert state(m)==before


def test_mixed_new_and_previous_rolls_back(manager):
    # Local sample identity is derived from content: a resent sample without its
    # token is the same sample (replay, no write); a changed one makes the batch mixed.
    batch=rows();save(manager,batch)
    before=state(manager)
    replay=copy.deepcopy(batch); replay[1].pop('sample_token')
    assert save(manager,replay)==[] and state(manager)==before
    assert [r['sample_disposition'] for r in replay]==['replayed','replayed']
    batch[1].pop('sample_token'); batch[1]['status']='valid'
    with pytest.raises(ValueError,match='Mixed new'):
        save(manager,batch)
    assert state(manager)==before


@pytest.mark.parametrize('phase', ['channel','scalar','event'])
def test_full_transaction_rolls_back(manager, monkeypatch, phase):
    m=manager;before=state(m);batch=rows()
    obj, method = {'channel':(m.channels,'record'), 'scalar':(m.sensors,'upsert'),
                   'event':(m.events,'record')}[phase]
    original=getattr(obj,method)
    def fail(*args,**kwargs):
        original(*args,**kwargs)
        raise RuntimeError('injected after mutation')
    with monkeypatch.context() as patch:
        patch.setattr(obj,method,fail)
        with pytest.raises(RuntimeError,match='injected'):
            save(m,batch)
    assert state(m)==before
    assert not m.db.conn.strict_site_projection
    save(m,batch)
    assert len(state(m)['monitor_results'])==2


def test_reserve_refusal_and_no_partial_write(manager, monkeypatch):
    from netconfig import monitor_persistence
    before=state(manager)
    monkeypatch.setattr(monitor_persistence,'history_space_available',lambda conn:False)
    save(manager,rows())
    after=state(manager)
    for table in ('monitor_results','sensor_channel_samples','sensor_observations'):
        assert after[table]==before[table]
    assert after['operational_alerts']
    assert manager.db.conn.execute('SELECT COUNT(*) AS n FROM monitor_current_results WHERE history_paused=1').fetchone()['n']==2


@pytest.mark.parametrize('field,value', [('value', True),('value',float('nan')),
    ('value',10**400),('sample_token',''),('sample_token',True),('sample_token','x'*257),
    ('observed_at',float('inf')),('status',False)])
def test_bad_result_rejected(manager,field,value):
    batch=rows();batch[0][field]=value
    before=state(manager)
    with pytest.raises(ValueError):
        save(manager,batch)
    assert state(manager)==before


def test_budget_and_duplicate_token(manager, monkeypatch):
    before=state(manager)
    with pytest.raises(ValueError,match='row budget'):
        save(manager,rows()*(MAX_ROWS//2+1))
    batch=rows()
    for r in batch:
        r['sample_token']='same'
    with pytest.raises(ValueError,match='Duplicate'):
        save(manager,batch)
    from netconfig import monitor_persistence
    monkeypatch.setattr(monitor_persistence,'MAX_BYTES',10)
    with pytest.raises(ValueError,match='byte budget'):
        save(manager,rows())
    assert state(manager)==before


def test_config_change_refusal(manager):
    original=manager.inv.get('app')
    manager.inv.upsert(name='app',host='192.0.2.2')
    before=state(manager)
    with pytest.raises(ValueError,match='configuration'):
        monitor.persist_results(manager,original,rows())
    assert state(manager)==before


def test_restart_replay(tmp_path):
    home=str(tmp_path/'home')
    m=Manager(home)
    batch=rows()
    try:
        _device(m,'app','192.0.2.1',device_type='application',monitor_urls='https://example.com/')
        save(m,batch)
        before=state(m)
    finally:
        m.close()
    m=Manager(home)
    try:
        assert save(m,copy.deepcopy(batch))==[]
        assert state(m)==before
    finally:
        m.close()


def test_legacy_migration_preserves_raw_rows(tmp_path):
    path=str(tmp_path/'legacy.db')
    with sqlite3.connect(path) as raw:
        raw.execute('CREATE TABLE monitor_results(id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL NOT NULL, device TEXT NOT NULL, kind TEXT NOT NULL, target TEXT NOT NULL, status TEXT NOT NULL, value REAL, detail TEXT NOT NULL DEFAULT \'\')')
        raw.execute("INSERT INTO monitor_results(ts,device,kind,target,status,value) VALUES(1,'old','port','tcp/25','open',0)")
    for _ in range(2):
        db=Database(path)
        try:
            row=dict(db.conn.execute('SELECT * FROM monitor_results').fetchone())
            assert (row['id'],row['value'],row['sample_id'],row['sample_digest'])==(1,0,None,None)
            assert any(r['name']=='idx_mr_sample_id' and r['unique'] for r in db.conn.execute('PRAGMA index_list(monitor_results)').fetchall())
        finally:
            db.close()
    for statements in (_schema_statements,postgres_schema_statements):
        assert not any('idx_mr_sample_id' in s for s in statements(indexes=False))
        assert any('CREATE UNIQUE INDEX' in s and 'idx_mr_sample_id' in s for s in statements(indexes=True))


def test_notification_uses_selected_primary_without_rewriting_alert(manager):
    m=manager;batch=rows();save(m,batch)
    alert=next(a for a in m.alert_lifecycle.list() if a['correlation_key'].startswith('sensor:application.http_status|'))
    delivery={'kind':'ALERT_OPEN','alert_id':alert['id']}
    _,body=m.alert_lifecycle._delivery_message(delivery)
    assert 'Current primary at delivery: HTTP status: 503' in body
    item=m.channels.for_device('app','application.http_status','https://example.com/')
    m.channels.save_policy(item['id'],item['revision'],'latency_ms',{},'tester')
    _,body=m.alert_lifecycle._delivery_message(delivery)
    assert 'Response time: Unknown' in body
    save(m,rows())
    _,body=m.alert_lifecycle._delivery_message(delivery)
    assert 'Response time: 0.0 ms' in body
    assert m.alert_lifecycle.get(alert['id'])['message']==alert['message']


def test_manual_run_and_scheduler_share_atomic_path(manager,monkeypatch):
    m=manager
    monkeypatch.setattr(monitor,'_run_device_checks',lambda *args:rows())
    batch=monitor.run_device_checks(m,m.inv.get('app'))
    assert len(batch)==2 and all('sample_token' in row for row in batch)
    assert len(state(m)['monitor_results'])==2
    assert save(m,batch)==[]
    from netconfig.monitor_schedule import MonitorSchedule,jobs_for
    job=next(j for j in jobs_for(m.inv.get('app')) if j['kind']=='http')
    scheduler=MonitorSchedule(m,60)
    batch=rows();scheduler._save(job,batch);scheduler._save(job,batch)
    assert len(state(m)['monitor_results'])==4


def test_duplicate_target_and_expired_raw_receipt(manager):
    from netconfig.history_policy import HISTORY_SECONDS
    before=state(manager)
    with pytest.raises(ValueError,match='Duplicate central monitor target'):
        save(manager,[rows()[0],rows()[0]])
    batch=rows();batch[0]['observed_at']=time.time()-HISTORY_SECONDS-1
    with pytest.raises(ValueError,match='identity or time'):
        save(manager,batch)
    assert state(manager)==before


def test_ping_replay_shared_validator_and_exact_current(manager):
    from netconfig import icmp
    from netconfig.monitor_schedule import MonitorSchedule
    from test_sensor_channels_ping import LINUX
    m=manager;m.settings['optional_icmp_checks']=True
    m.ping.configure('app',enabled=True)
    job=m.ping.jobs()[0]
    result=icmp.parse_output(LINUX,1,4)
    scheduler=MonitorSchedule(m,60)
    scheduler._save(job,[result]);before=state(m)
    scheduler._save(job,[copy.deepcopy(result)])
    assert state(m)==before
    changed=copy.deepcopy(result);changed['values']['loss']=1
    with pytest.raises(ValueError,match='packet loss'):
        scheduler._save(job,[changed])
    assert state(m)==before


@pytest.mark.parametrize('mutation', ['duplicate','quantized','too_many','non_reply'])
def test_ping_jitter_uses_only_unambiguous_reply_pairs(mutation):
    from netconfig import icmp
    from test_sensor_channels_ping import LINUX, WIN
    text=LINUX
    if mutation=='duplicate':
        text=text.replace('icmp_seq=2','icmp_seq=1')
    if mutation=='quantized':
        text=WIN.replace('time=2ms','time<1ms')
    if mutation=='too_many':
        text='64 bytes: icmp_seq=3 time=2 ms\n'+text
    if mutation=='non_reply':
        text='unrelated process time=99 ms\n'+text
    row=icmp.parse_output(text,1,4)
    assert row['status']=='up'
    assert row['values']['jitter']==(2 if mutation=='non_reply' else None)
    icmp.validate_result(row,{'packets':4})


def test_ping_inconsistent_rtt_summary_refused():
    from netconfig import icmp
    from test_sensor_channels_ping import LINUX
    assert icmp.parse_output(LINUX.replace('2.000/3.000/4.000','4.000/3.000/2.000'),1,4)['status']=='unknown'


@pytest.mark.parametrize('value',['1_2','1e-999','1e999','1'*200,10**5000,True],ids=['separator','tiny','huge-exponent','long','huge-int','bool'])
def test_vendor_unbounded_or_ambiguous_numeric_refused(value):
    from netconfig.vendor_measurements import reading
    assert reading({'numeric':{'scale':.1,'warning_above':80}},value,'OK')[1]=='UNKNOWN'


def test_vendor_conversion_ignores_ambient_precision():
    from decimal import localcontext
    from netconfig.vendor_measurements import reading
    with localcontext() as ctx:
        ctx.prec=2
        result=reading({'numeric':{'scale':.1,'warning_above':99.9}},999,'OK')
    assert result[:2]==('99.9','WARNING')


def test_group_chart_distinct_cpu_resources_gap_and_keyboard_points():
    from netconfig.web_evidence import _chart_groups,_render_telemetry_chart
    from netconfig.sensor import SensorEngine
    base={'sensor_type':'vendor.test.cpu','unit':'%','status':'OK','value':'10','updated_at':100}
    sensors=[dict(base,resource='1'),dict(base,resource='2'),dict(base,resource='3',unit='MHz')]
    histories={SensorEngine.sensor_key(row['sensor_type'],'app',row['resource']):[
        {'value':'30','observed_at':90,'unit':row['unit'],'status':'OK'},
        {'value':'0','observed_at':80,'unit':row['unit'],'status':'UNKNOWN'},
        {'value':'20','observed_at':70,'unit':row['unit'],'status':'OK'}] for row in sensors}
    groups=_chart_groups('app',sensors,histories)
    assert len(groups)==2
    group=next(g for g in groups if g['key']=='cpu')
    assert [s['label'] for s in group['series']]==['1','2']
    assert group['series'][0]['segments']==[[(70.,20.)],[(90.,30.)]]
    html=_render_telemetry_chart(group)
    # Four keyboard-reachable points (one per plotted sample, gap excluded)
    # plus the scrollable value table region.
    assert html.count('telemetry-point" ')==4 and html.count('tabindex="0"')==5
    assert 'role="region" aria-label="Plotted values"' in html and 'aria-label="1: 20 %' in html
    assert not _chart_groups('app',sensors,{},allow_current=False)


def test_scheduler_storage_failure_not_fabricated_as_network_unknown(manager,monkeypatch):
    from netconfig.monitor_schedule import MonitorSchedule
    from test_monitor_schedule import Process
    s=MonitorSchedule(manager,60,clock=lambda:0.,process_factory=Process)
    calls=[]
    def refused(job,rows):
        calls.append(rows);raise RuntimeError('storage refusal')
    monkeypatch.setattr(s,'_save',refused)
    try:
        s.tick();next(iter(s.active.values()))[1].finished=True;s.tick()
        assert len(calls)==1 and s.status['failed']==1 and s.status['completed']==0
        assert 'persisted' in s.status['errors']['app']['message']
        assert not state(manager)['monitor_results']
    finally:
        s.close()


def test_unrelated_target_not_reconciled_as_new_sample(manager):
    m=manager
    save(m,rows())
    alert=next(a for a in m.alert_lifecycle.list() if a['correlation_key'].startswith('sensor:application.http_status|'))
    m.alert_lifecycle.resolve(alert['id'],'tester')
    assert m.alert_lifecycle.get(alert['id'])['state']=='RESOLVED'
    save(m,[{'kind':'port','target':'tcp/25','status':'open','value':1}])
    assert m.alert_lifecycle.get(alert['id'])['state']=='RESOLVED'
    save(m,rows())
    assert m.alert_lifecycle.get(alert['id'])['state']!='RESOLVED'


def test_ping_overlarge_packet_summary_is_unknown():
    from netconfig import icmp
    assert icmp.parse_output('9'*5000+' packets transmitted, 0 received',1,4)['status']=='unknown'
