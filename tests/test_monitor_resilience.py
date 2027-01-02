"""Central service reserve and cloud admission correction: local DB, synthetic inputs."""
import copy
import json
import time
from types import SimpleNamespace
import pytest
from netconfig import monitor, monitor_persistence, monitor_schedule, cloud_read_adapter as c
from netconfig.manager import Manager
from test_web_ux import _device
from test_adp21_cloud_read import setup, bind, job, fake_http, json_response, oauth
from test_web_ux import console

@pytest.fixture
def m(tmp_path):
    x=Manager(str(tmp_path/'home'))
    try:
        yield x
    finally:
        x.close()

def count(m,table):
    return m.db.conn.execute('SELECT COUNT(*) AS n FROM '+table).fetchone()['n']

def test_low_space_current_alert_and_gap(m,monkeypatch):
    _device(m,'app','192.0.2.1',device_type='system',monitor_ports='tcp/25')
    dev=m.inv.get('app'); target='tcp/25'
    def save(state):
        row=dict(kind='port',target=target,status=state,value=1 if state=='open' else None)
        monitor.persist_results(m,dev,[row]);return row
    save('open')
    tables=('monitor_results','sensor_channel_samples','sensor_observations')
    before=[count(m,t) for t in tables]
    ident=m.channels.for_device('app','service.port_state',target)['id']
    monkeypatch.setattr(monitor_persistence,'history_space_available',lambda conn:False)
    down=save('closed')
    from netconfig import service_channels
    assert service_channels.current(m,'app','service.port_state',target)['state']=='down'
    alerts=m.alert_lifecycle.list(); assert any(a['state']=='OPEN' for a in alerts),alerts
    assert [count(m,t) for t in tables]==before
    current=m.db.latest_monitor_results('app',[('port',target)])[('port',target)]
    assert current['status']=='closed' and current['gap_skipped']==1 and current['history_paused']==1
    assert monitor.persist_results(m,dev,[copy.deepcopy(down)])==[]
    bad=dict(down,status='open')
    with pytest.raises(ValueError,match='Conflicting'):
        monitor.persist_results(m,dev,[bad])
    save('open')
    assert service_channels.current(m,'app','service.port_state',target)['state']=='up'
    assert all(a['state']=='RESOLVED' for a in m.alert_lifecycle.list())
    assert m.channels.for_device('app','service.port_state',target)['id']==ident
    assert [count(m,t) for t in tables]==before
    current=m.db.latest_monitor_results('app',[('port',target)])[('port',target)]
    assert current['gap_skipped']==2 and current['gap_start']==down['observed_at']
    assert monitor.persist_results(m,dev,[down])==[]
    assert count(m,'monitor_skipped_receipts')==2
    with pytest.raises(ValueError,match='Conflicting'):
        monitor.persist_results(m,dev,[dict(down,observed_at=time.time())])
    monkeypatch.setattr(monitor_persistence,'history_space_available',lambda conn:True)
    final=save('open')
    current=m.db.latest_monitor_results('app',[('port',target)])[('port',target)]
    assert not current['history_paused'] and current['gap_end']==final['observed_at'] and current['gap_skipped']==2
    assert count(m,'monitor_results')==before[0]+1

def test_low_space_failed_current_commit_is_rolled_back(m,monkeypatch):
    _device(m,'app','192.0.2.1',device_type='system',monitor_ports='tcp/25')
    monkeypatch.setattr(monitor_persistence,'history_space_available',lambda conn:False)
    original=m.sensors.upsert
    def fail(*a,**kw):
        original(*a,**kw);raise OSError('synthetic disk write failure')
    monkeypatch.setattr(m.sensors,'upsert',fail)
    with pytest.raises(OSError):
        monitor.persist_results(m,m.inv.get('app'),[dict(kind='port',target='tcp/25',status='closed',value=None)])
    assert count(m,'monitor_current_results')==0 and count(m,'monitor_results')==0
    assert not getattr(m.db.conn,'central_history_paused',False)
    assert not m.db.conn.strict_site_projection

def test_ten_quota_jobs_fair_without_unknown(m,monkeypatch):
    m.vault.create('fixture-master-password',iters=10000);m.unlock_vault('fixture-master-password')
    bind(monkeypatch)
    for i in range(10):
        setup(m,monkeypatch,'aws',device=f'aws-{i}')
    calls=[];clock=[0.0];wall=time.time()
    monkeypatch.setattr(c,'time',SimpleNamespace(time=lambda:wall+clock[0]))
    monkeypatch.setattr(monitor_schedule,'time',SimpleNamespace(time=lambda:wall+clock[0],monotonic=lambda:clock[0]))
    class Process:
        expired=False
        def __init__(self,job,**kw):
            self.job=job;self.material=json.loads(kw["cloud_material"]);calls.append(job["device"])
        def done(self):
            return True
        def result(self):
            stamp=time.time()
            detail=json.dumps(dict(provider='aws',state='ok',sample_ts=stamp,epoch=self.material['epoch']),sort_keys=True,separators=(',',':'))
            return [dict(kind=c.KIND,target=self.job['target'],status='normal',value=None,detail=detail,observed_at=stamp)]
        def stop(self):
            pass
    s=monitor_schedule.MonitorSchedule(m,60,clock=lambda:clock[0],process_factory=Process)
    try:
        for step in range(145):
            clock[0]=float(step);s.tick()
        assert len(set(calls[:10]))==10,calls
        assert len(calls)==10
        assert {r["status"] for r in m.db.conn.execute("SELECT status FROM monitor_results")}=={"normal"}
        assert s.status['failed']==0 and s.status['completed']==10
        assert count(m,'monitor_results')==10
        assert count(m,'monitor_current_results')==10
    finally:
        s.close()

def test_shared_budget_returns_latest_wait_and_does_not_consume(m):
    now=time.time()
    with m.db.conn.transaction():
        c.reserve_budget(m.db.conn,['azure'],now)
    with m.db.conn.transaction():
        c.reserve_budget(m.db.conn,['microsoft_identity'],now+5)
    with pytest.raises(c.BudgetExhausted) as exc:
        with m.db.conn.transaction():
            c.reserve_budget(m.db.conn,['azure','microsoft_identity','m365'],now+6)
    assert exc.value.retry_at==now+20
    assert not m.db.conn.execute("SELECT 1 FROM cloud_read_budget WHERE provider='m365'").fetchone()

@pytest.mark.parametrize('status,code',[(401,'AUTH_FAILED'),(403,'AUTH_FAILED'),(429,'PROVIDER_THROTTLED'),(302,'RESPONSE_INVALID')])
def test_public_diagnostic_no_sensitive_payload(monkeypatch,status,code):
    bind(monkeypatch,'azure');fake_http(monkeypatch,[json_response(oauth()),json_response({'secret':'DO-NOT-STORE'},status)])
    row=c.collect(job('azure'))
    assert row==c.unknown('azure/AZ1',code) and 'DO-NOT-STORE' not in json.dumps(row)

@pytest.mark.parametrize('exc,code',[(ImportError('secret'),'DEPENDENCY_MISSING'),(TimeoutError('secret'),'NETWORK_TIMEOUT'),(OSError('secret'),'NETWORK_ERROR'),(__import__('ssl').SSLCertVerificationError('secret'),'TLS_VERIFY_FAILED')])
def test_typed_collection_failures(monkeypatch,exc,code):
    bind(monkeypatch,'azure')
    def fail(*a,**kw):
        raise exc
    monkeypatch.setattr(c,'_microsoft_token',fail)
    assert c.collect(job('azure'))==c.unknown('azure/AZ1',code)


def test_manual_quota_not_executed_without_persistence(m,monkeypatch):
    m.vault.create('fixture-master-password',iters=10000);m.unlock_vault('fixture-master-password')
    j=setup(m,monkeypatch,'aws');c.reserve(m,j)
    result=monitor.run_device_checks(m,m.inv.get(j['device']))
    assert len(result)==1 and result[0]['quality']=='not_executed'
    assert result[0]['reason_code']=='DEFERRED_QUOTA' and result[0]['retry_at']>time.time()
    assert count(m,'monitor_results')==count(m,'monitor_current_results')==0



def test_current_gap_and_safe_diagnostic_in_console(console,monkeypatch):
    m=console.m
    _device(m,'app','192.0.2.1',device_type='system',monitor_ports='tcp/25')
    monkeypatch.setattr(monitor_persistence,'history_space_available',lambda conn:False)
    monitor.persist_results(m,m.inv.get('app'),[dict(kind='port',target='tcp/25',status='unknown',value=None,detail='NETWORK_TIMEOUT')])
    row=m.db.latest_monitor_results('app',[('port','tcp/25')])[('port','tcp/25')]
    assert row['quality']=='unknown' and row['reason_code']=='NETWORK_TIMEOUT'
    status,headers,body=console.request('GET','/service-channel-fragment?name=app',token=console.session())
    assert status==200 and headers['Cache-Control']=='no-store'
    assert 'history saving paused' in body and 'NETWORK_TIMEOUT' in body
