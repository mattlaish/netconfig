"""PARITY-01 actual shared persistence, typed data and admission regressions."""
import json
import time
from decimal import Decimal
from types import SimpleNamespace
import pytest
from netconfig.db import Database
from netconfig.inventory import Inventory
from netconfig.sensor import SensorEngine
from netconfig.sensor_channels import SensorChannels, evaluate, primary_result, numeric
from netconfig.interface_counters import integer, derive
from netconfig.history_rollup import empty_stats, add_row, SPECS, retire_batch
from netconfig import monitor
from test_web_ux import _device, console as console_fixture
from test_service_channels import setup, rows, save
from test_interface_channels import row
console = console_fixture

DEFS = [{'id':'value','label':'Value','type':'number','unit':'ms','required':True},
        {'id':'flag','type':'boolean','label':'Flag','unit':''}]

@pytest.fixture
def local():
    db=Database(':memory:')
    m=SimpleNamespace(db=db, inv=Inventory(db.conn))
    m.sensors=SensorEngine(db.conn)
    m.channels=SensorChannels(m)
    _device(m,'sw','192.0.2.1')
    yield m
    db.close()

def records(m, table):
    return [dict(r) for r in m.db.conn.execute('SELECT * FROM '+table).fetchall()]

def collect(m, ts, **changes):
    args=dict(sensor_type='test.number',device='sw',resource='x',definitions=DEFS,
              values={'value':0,'flag':False},primary='value',observed_at=ts,
              context_key='ctx',source_key='controller',observer='controller',sample_token='one')
    args.update(changes)
    return m.channels.record(**args)

@pytest.mark.parametrize('changes',[{'values':{'value':1,'flag':False}}, {'context_key':'other'},
    {'source_key':'other'}, {'quality':'unknown'}, {'sample_token':True}, {'sample_token':'x'*257}])
def test_token_conflict_refused_without_projection(local,changes):
    t=time.time()-2
    collect(local,t)
    before=[records(local,x) for x in ('channel_sensors','channel_conditions','sensor_channel_samples')]
    with pytest.raises(ValueError):
        collect(local,t,**changes)
    assert before==[records(local,x) for x in ('channel_sensors','channel_conditions','sensor_channel_samples')]

def test_exact_replay_and_stale_policy(local):
    t=time.time()-2
    first=collect(local,t)
    assert not first['replayed']
    assert collect(local,t)['replayed']
    assert len(records(local,'sensor_channel_samples'))==1
    item=local.channels.get(first['bundle_id'])
    local.channels.save_policy(item['id'],item['revision'],'flag',{},'tester')
    assert not collect(local,t)['projection_allowed']
    item=local.channels.get(item['id'])
    assert primary_result(item,current=True)['value'] is None
    collect(local,t+1,sample_token='two')
    assert primary_result(local.channels.get(item['id']),current=True)['value'] is False
    with pytest.raises(ValueError):
        collect(local,t+1.5)
    assert len(records(local,'sensor_channel_samples'))==2

@pytest.mark.parametrize('value',[True,10**400,float('inf'),float('nan')])
def test_invalid_numeric(value):
    assert not numeric(value)
    with pytest.raises(ValueError):
        evaluate(DEFS,{'value':value},{})

@pytest.mark.parametrize('key,value',[('label',1),('unit',False),('required','yes'),('type',[])])
def test_invalid_definition(key,value):
    with pytest.raises(ValueError):
        evaluate([dict(DEFS[0],**{key:value})],{}, {})

def test_unmapped_lookup_is_unknown():
    d=[{'id':'state','type':'lookup','required':True,'lookup':{'up':'OK'}}]
    assert evaluate(d,{'state':'other'},{})[2]=='UNKNOWN'

def test_rollup_does_not_coerce_typed_labels():
    stats=empty_stats()
    add_row(stats,{'observed_at':1,'schema_key':'s','status':'OK','payload':json.dumps({'values':{'n':0,'b':True,'s':'123','unknown':None}})},SPECS['sensor_channel_samples'])
    assert stats['metrics']=={'channel:n':{'count':1,'sum':0,'min':0,'max':0}}

@pytest.mark.parametrize('value',[Decimal('1.5'),Decimal('Infinity'),1.5,'1_0','1e2','9'*21,True])
def test_counter_invalid(value):
    assert integer(value) is None

def test_counter_exact_and_uptime_loss():
    assert integer(Decimal('18446744073709551615'))==2**64-1
    a=derive(row(),None,100)
    b=derive(row(uptime_ticks=None,in_hc_octets=2000),a,102)
    c=derive(row(in_hc_octets=3000),b,104)
    assert b['rates']['in_octets'] is None and c['rates']['in_octets'] is None

def test_rename_preserves_raw_and_rolled_history(local):
    t=time.time()
    local.sensors.upsert('test.number',device='sw',resource='x',value='1',unit='ms',status='OK',observed_at=t-8*86400)
    local.sensors.upsert('test.number',device='sw',resource='x',value='2',unit='ms',status='WARNING',observed_at=t-1)
    with local.db.conn.transaction():
        retire_batch(local.db.conn,'sensor_observations',now=t)
    old=records(local,'sensor_observations'); summaries=records(local,'history_daily'); transitions=records(local,'sensor_transitions')
    assert old and summaries and transitions
    local.inv.rename('sw','new')
    after=records(local,'sensor_observations')
    assert after==[dict(x,device='new',sensor_key='test.number|new|x') for x in old]
    assert records(local,'sensor_transitions')==[dict(x,device='new',sensor_key='test.number|new|x') for x in transitions]
    assert [x['stats_json'] for x in records(local,'history_daily')]==[x['stats_json'] for x in summaries]
    assert local.sensors.history_for('test.number|new|x')
    assert local.sensors.daily_for('test.number|new|x')
    assert not local.sensors.history_for('test.number|sw|x')['observations']
    assert not local.sensors.history_for('test.number|sw|x')['daily']

def test_rename_collision_rolls_back(local):
    for name in ('sw','new'):
        local.sensors.upsert('test.number',device=name,resource='x',value='1',status='OK')
    local.db.conn.execute("DELETE FROM sensors WHERE device='new'"); local.db.conn.commit()
    before=records(local,'sensor_observations')
    with pytest.raises(ValueError):
        local.inv.rename('sw','new')
    assert local.inv.get('sw') and not local.inv.get('new')
    assert records(local,'sensor_observations')==before

def test_primary_same_in_bundle_and_scalar_after_policy(console):
    m=setup(console)
    save(m,rows())
    item=m.channels.for_device('app','application.http_status','https://example.com/')
    m.channels.save_policy(item['id'],item['revision'],'latency_ms',{},'tester')
    for expected in (None,2.0):
        view=m.channels.presentation(m.channels.get(item['id']))['primary_result']
        scalar=m.sensors.list(device='app',sensor_type='application.http_status')[0]['primary_result']
        assert view==scalar and view['value']==expected and view['id']=='latency_ms'
        if expected is None:
            save(m,rows())

def test_monitor_channel_batch_rollback(console,monkeypatch):
    m=setup(console)
    original=m.channels.record
    calls=[]
    def fail_second(**kwargs):
        calls.append(kwargs)
        if len(calls)==2:
            raise ValueError('second result failure')
        return original(**kwargs)
    monkeypatch.setattr(m.channels,'record',fail_second)
    with pytest.raises(ValueError,match='second result failure'):
        save(m,rows())
    assert len(calls)==2
    assert not records(m,'channel_sensors') and not records(m,'sensor_channel_samples')

def test_completed_monitor_result_exact_retry(console):
    m=setup(console)
    results=rows()
    save(m,results)
    before=records(m,'sensor_channel_samples')
    save(m,results)
    assert records(m,'sensor_channel_samples')==before
    results[0]['value']=99
    with pytest.raises(ValueError):
        save(m,results)
    assert records(m,'sensor_channel_samples')==before
