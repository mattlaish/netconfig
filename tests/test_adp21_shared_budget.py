"""Local durable budget integration, controlled worker launch only."""
import time
import pytest
from netconfig import cloud_read_adapter as c, azure_health_adapter as az, monitor_schedule
from test_adp21_cloud_read import manager, setup as cloud_setup
from test_parity04_azure_health import setup as health_setup, DEVICE


def test_shared_microsoft_identity(manager,monkeypatch):
    a=cloud_setup(manager,monkeypatch,'azure','azure-cpu')
    b=cloud_setup(manager,monkeypatch,'m365','m365-suite')
    c.reserve(manager,a)
    with pytest.raises(c.BudgetExhausted):
        c.reserve(manager,b)
    assert {r['provider'] for r in manager.db.conn.execute('SELECT * FROM cloud_read_budget')}=={'azure','microsoft_identity'}
    manager.db.conn.execute("UPDATE cloud_read_budget SET next_ts=0 WHERE provider='microsoft_identity'");manager.db.conn.commit()
    c.reserve(manager,b)
    assert {r['provider'] for r in manager.db.conn.execute('SELECT * FROM cloud_read_budget')}=={'azure','m365','microsoft_identity'}


@pytest.mark.parametrize('first',['legacy','metrics'])
def test_shared_azure_budget(manager,monkeypatch,first):
    health_setup(manager,monkeypatch)
    h=monitor_schedule.jobs_for(manager.inv.get(DEVICE))[0]
    a=cloud_setup(manager,monkeypatch,'azure','azure-cpu')
    if first=='legacy':
        az.reserve(manager,h)
        with pytest.raises(c.BudgetExhausted):
            c.reserve(manager,a)
    else:
        c.reserve(manager,a)
        with pytest.raises(c.BudgetExhausted):
            az.reserve(manager,h)


def test_legacy_scheduler_and_manual_budget(manager,monkeypatch):
    health_setup(manager,monkeypatch);calls=[]
    class Process:
        expired=False
        def __init__(self,job):
            calls.append(job);self.rows=[az.unknown(job['target'])]
        def done(self):
            return True
        def result(self):
            return self.rows
        def stop(self):
            pass
    monkeypatch.setattr(monitor_schedule,'CheckProcess',Process)
    sched=monitor_schedule.MonitorSchedule(manager,60,process_factory=Process)
    try:
        sched.tick();assert len(calls)==1 and calls[0]['kind']==az.KIND
        sched.tick()
        deferred=az.manual(manager,manager.inv.get(DEVICE))
        assert len(deferred)==1 and deferred[0]['quality']=='not_executed' and deferred[0]['retry_at']>time.time() and len(calls)==1
    finally:
        sched.close()
    manager.db.conn.execute('UPDATE cloud_read_budget SET next_ts=0');manager.db.conn.commit()
    assert az.manual(manager,manager.inv.get(DEVICE))==[az.unknown(calls[0]['target'])] and len(calls)==2


def new_profile(manager,mp,provider,resource,alias):
    import json
    from test_adp21_cloud_read import CREDS
    from test_web_ux import _device
    profile=alias+'@'+provider+'@'+resource+'@R1'
    ident=c.identity(profile);assert ident
    mp.setenv('NETCONFIG_CLOUD_READ_BINDINGS',json.dumps({alias:profile}))
    _device(manager,'new-cloud',c.host_for(ident),device_type='system',monitor_ports=c.PREFIX+profile)
    manager.vault.set_cloud_monitor_credential('cloud-monitor-'+alias,profile,CREDS['azure' if provider=='azure-health' else provider])
    return monitor_schedule.jobs_for(manager.inv.get('new-cloud'))[0]


def test_vault_backed_resource_health(manager,monkeypatch):
    import json
    import time
    from netconfig import monitor, service_channels, availability_reports
    from test_adp21_cloud_read import ARM, fake_http, json_response, oauth, stamp, CREDS
    j=new_profile(manager,monkeypatch,'azure-health',ARM,'H1')
    manager.db.conn.execute('UPDATE devices SET created=?,updated=? WHERE name=?',(time.time()-3600,time.time()-3600,j['device']));manager.db.conn.commit()
    material=c.reserve(manager,j);monkeypatch.setenv(c.ENV,material)
    report={'id':ARM+az.SUFFIX,'properties':{'availabilityState':'Degraded','reportedTime':stamp()}}
    calls=fake_http(monkeypatch,[json_response(oauth()),json_response(report)])
    row=c.collect(j);assert row['status']=='abnormal' and row['value'] is None
    assert calls[1][:3]==(az.HOST,'GET',ARM+az.SUFFIX+'?api-version='+az.API_VERSION)
    assert 'fixture' not in json.dumps(row)
    monitor.persist_results(manager,manager.inv.get(j['device']),[row])
    assert service_channels.current(manager,j['device'],c.SENSOR,j['target'])['state']=='down'
    assert c.SENSOR not in availability_reports.SUPPORTED
    manager.vault.set_cloud_monitor_credential('cloud-monitor-H1',j['expected'],CREDS['azure'])
    assert service_channels.current(manager,j['device'],c.SENSOR,j['target'])['state']=='unknown'
    with pytest.raises(ValueError,match='authority changed'):
        monitor.persist_results(manager,manager.inv.get(j['device']),[dict(row,sample_token='replay',observed_at=time.time())])


@pytest.mark.parametrize('wrong',['identity','state','stale'])
def test_health_rejects_invalid_provider_evidence(manager,monkeypatch,wrong):
    from test_adp21_cloud_read import ARM, fake_http, json_response, oauth, stamp
    import time
    j=new_profile(manager,monkeypatch,'azure-health',ARM,'H1')
    monkeypatch.setenv(c.ENV,c.reserve(manager,j))
    report={'id':ARM+az.SUFFIX,'properties':{'availabilityState':'Available','reportedTime':stamp()}}
    if wrong=='identity':
        report['id']='/wrong'
    elif wrong=='state':
        report['properties']['availabilityState']='Unknown'
    else:
        report['properties']['reportedTime']=stamp(time.time()-700)
    fake_http(monkeypatch,[json_response(oauth()),json_response(report)])
    assert c.collect(j)==c.unknown(j['target'],{'identity':'IDENTITY_MISMATCH','state':'RESPONSE_INVALID','stale':'SAMPLE_STALE'}[wrong])


@pytest.mark.parametrize('wrong',[False,True])
def test_exchange_service_specific(manager,monkeypatch,wrong):
    from test_adp21_cloud_read import TENANT, fake_http, json_response, oauth
    j=new_profile(manager,monkeypatch,'m365',TENANT+'/Exchange','EX1')
    monkeypatch.setenv(c.ENV,c.reserve(manager,j))
    calls=fake_http(monkeypatch,[json_response(oauth()),json_response({'id':'OSDPPlatform' if wrong else 'Exchange','service':'Exchange Online','status':'ServiceOperational'})])
    row=c.collect(j);assert row['status']==('unknown' if wrong else 'normal')
    assert calls[0][2]=='/'+TENANT+'/oauth2/v2.0/token' and calls[1][2].endswith('/Exchange%20Online')
    assert not c.identity('EX1@m365@'+TENANT+'/Unapproved@R1')
