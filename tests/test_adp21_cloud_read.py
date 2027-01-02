"""Fixed cloud API contracts, local Vault and scheduler/persistence integration.
No live provider credentials or requests; HTTP and provider responses controlled.
"""
import json
import os
import time
from datetime import datetime,timezone, UTC
from urllib.parse import parse_qs,urlsplit
import pytest
from netconfig import cloud_read_adapter as c, monitor, monitor_worker, monitor_schedule, service_channels, availability_reports
from netconfig.manager import Manager
from test_web_ux import _device
from test_web_ux import console

TENANT='11111111-2222-3333-4444-555555555555'
CLIENT='22222222-3333-4444-5555-666666666666'
ARM='/subscriptions/'+TENANT+'/resourceGroups/lab/providers/Microsoft.Compute/virtualMachines/vm'
PROFILES={'azure':'AZ1@azure@'+ARM+'@R1','m365':'M1@m365@'+TENANT+'@R1','aws':'A1@aws@us-east-1/123456789012/i-0123456789abcdef0@R1'}
CREDS={'azure':json.dumps({'tenant':TENANT,'client_id':CLIENT,'client_secret':'fixture-secret'}),'m365':json.dumps({'client_id':CLIENT,'client_secret':'fixture-secret'}),'aws':json.dumps({'access_key':'ASIA'+'A'*16,'secret_key':'B'*40,'session_token':'fixture-session-token'})}
EPOCH='a'*64

def job(provider):
    ident=c.identity(PROFILES[provider]);return {'kind':c.KIND,'host':c.host_for(ident),'target':c.target_for(ident),'expected':PROFILES[provider]}

def bind(monkeypatch,provider=None):
    monkeypatch.setenv('NETCONFIG_CLOUD_READ_BINDINGS',json.dumps({p.split('@')[0]:p for p in PROFILES.values()}))
    if provider:
        monkeypatch.setenv(c.ENV,json.dumps({'profile':PROFILES[provider],'credential':CREDS[provider],'epoch':EPOCH}))

def stamp(t=None):
    return datetime.fromtimestamp(t if t is not None else time.time()-5,UTC).isoformat()
def metric(value=21.5,t=None):
    return {'value':[{'id':ARM+'/providers/Microsoft.Insights/metrics/Percentage CPU','name':{'value':'Percentage CPU'},'unit':'Percent','timeseries':[{'metadatavalues':[],'data':[{'timeStamp':stamp(t),'average':value}]}]}]}

def oauth():
    return {'access_token':'fixture-access-token','expires_in':3600,'token_type':'Bearer'}

def fake_http(monkeypatch, responses):
    calls=[]
    class Conn:
        def __init__(self,host,port,timeout,context):
            self.host=host; assert port==443 and timeout==3 and context.check_hostname
        def request(self,method,path,body=None,headers=None):
            calls.append((self.host,method,path,body,headers))
        def getresponse(self):
            assert responses,'unexpected request'
            status,ct,body=responses.pop(0)
            class R:
                def getheader(self,k,default):
                    return ct
                def read(self,n):
                    assert n==c.MAX_BODY+1; return body if isinstance(body,bytes) else json.dumps(body).encode()
            r=R();r.status=status;return r
        def close(self):
            pass
    monkeypatch.setattr(c.http.client,'HTTPSConnection',Conn)
    return calls

def json_response(body,status=200):
    return status,'application/json',body

@pytest.mark.parametrize('provider',['azure','m365'])
def test_microsoft_fixed_auth_and_read(monkeypatch,provider):
    bind(monkeypatch,provider)
    responses=[json_response(oauth()),json_response(metric() if provider=='azure' else {'id':'OSDPPlatform','service':'Microsoft 365 suite','status':'ServiceOperational'})]
    calls=fake_http(monkeypatch,responses);row=c.collect(job(provider))
    assert row['status']=='normal' and not responses and len(calls)==2
    assert calls[0][:3]==('login.microsoftonline.com','POST','/'+TENANT+'/oauth2/v2.0/token')
    assert parse_qs(calls[0][3].decode())['scope']==['https://'+('management.azure.com' if provider=='azure' else 'graph.microsoft.com')+'/.default']
    assert calls[1][0]==job(provider)['host'] and calls[1][1]=='GET' and calls[1][3] is None
    assert calls[1][4]['Authorization']=='Bearer fixture-access-token'
    assert 'fixture' not in json.dumps(row) and c.ENV not in os.environ
    assert c.validate(row,PROFILES[provider])['cpu_percent']==(21.5 if provider=='azure' else None)
    if provider=='azure':
        assert parse_qs(urlsplit(calls[1][2]).query)['metricnames']==['Percentage CPU']

@pytest.mark.parametrize('case',['stale','future','bad-value','bool','wrong-id','duplicate','empty','dimensions','oversize','redirect','unauthorized','throttle','bad-oauth','wrong-unit'])
def test_azure_fail_closed(monkeypatch,case):
    bind(monkeypatch,'azure');data=metric();auth=oauth();status=200
    if case=='stale':
        data=metric(t=time.time()-620)
    if case=='future':
        data=metric(t=time.time()+60)
    if case=='bad-value':
        data=metric(101)
    if case=='bool':
        data=metric(True)
    if case=='wrong-id':
        data['value'][0]['id']='/wrong'
    if case=='duplicate':
        data=b'{"value":[],"value":[]}'
    if case=='empty':
        data['value'][0]['timeseries'][0]['data']=[]
    if case=='dimensions':
        data['value'][0]['timeseries'][0]['metadatavalues']=[{'name':'dimension'}]
    if case=='oversize':
        data=b'x'*(c.MAX_BODY+1)
    if case=='redirect':
        status=302
    if case=='unauthorized':
        status=401
    if case=='throttle':
        status=429
    if case=='bad-oauth':
        auth['token_type']='Basic'
    if case=='wrong-unit':
        data['value'][0]['unit']='Count'
    calls=fake_http(monkeypatch,[json_response(auth),json_response(data,status)])
    assert c.collect(job('azure'))==c.unknown('azure/AZ1', {'stale':'SAMPLE_STALE','wrong-id':'IDENTITY_MISMATCH','wrong-unit':'IDENTITY_MISMATCH','unauthorized':'AUTH_FAILED','throttle':'PROVIDER_THROTTLED'}.get(case,'RESPONSE_INVALID'))
    assert len(calls)==(1 if case=='bad-oauth' else 2)

@pytest.mark.parametrize('state,expected',[('ServiceInterruption','abnormal'),('UnknownFutureValue','unknown'),('RestoringService','abnormal')])
def test_graph_status(monkeypatch,state,expected):
    bind(monkeypatch,'m365');fake_http(monkeypatch,[json_response(oauth()),json_response({'id':'OSDPPlatform','service':'Microsoft 365 suite','status':state})]);assert c.collect(job('m365'))['status']==expected

STS=b'<GetCallerIdentityResponse xmlns="https://sts.amazonaws.com/doc/2011-06-15/"><GetCallerIdentityResult><Account>123456789012</Account></GetCallerIdentityResult></GetCallerIdentityResponse>'
EC2=b'<DescribeInstanceStatusResponse xmlns="http://ec2.amazonaws.com/doc/2016-11-15/"><instanceStatusSet><item><instanceId>i-0123456789abcdef0</instanceId><instanceState><name>running</name></instanceState><systemStatus><status>ok</status></systemStatus><instanceStatus><status>ok</status></instanceStatus></item></instanceStatusSet></DescribeInstanceStatusResponse>'
@pytest.mark.parametrize('case,expected,count',[('normal','normal',2),('account','unknown',1),('instance','unknown',2),('impaired','abnormal',2),('unknown','unknown',2),('dtd','unknown',1),('throttle','unknown',1)])
def test_aws_signed_read(monkeypatch,case,expected,count):
    pytest.importorskip('botocore');bind(monkeypatch,'aws');sts,ec2=STS,EC2;status=200
    if case=='account':
        sts=sts.replace(b'123456789012',b'123456789013')
    if case=='instance':
        ec2=ec2.replace(b'i-0123456789abcdef0',b'i-0123456789abcdef1')
    if case=='impaired':
        ec2=ec2.replace(b'<status>ok</status>',b'<status>impaired</status>',1)
    if case=='unknown':
        ec2=ec2.replace(b'<status>ok</status>',b'<status>initializing</status>',1)
    if case=='dtd':
        sts=b'<!DOCTYPE a>'+sts
    if case=='throttle':
        status=429
    calls=fake_http(monkeypatch,[(status,'text/xml',sts),(200,'text/xml',ec2)])
    row=c.collect(job('aws'));assert row['status']==expected and len(calls)==count
    assert calls[0][0]=='sts.us-east-1.amazonaws.com' and 'Action=GetCallerIdentity' in calls[0][2]
    for call in calls:
        assert call[1]=='GET' and 'AWS4-HMAC-SHA256' in call[4]['Authorization'] and call[4]['X-Amz-Security-Token']=='fixture-session-token'
    if len(calls)==2:
        assert 'Action=DescribeInstanceStatus' in calls[1][2] and 'InstanceId.1=i-0123456789abcdef0' in calls[1][2]
    assert 'fixture' not in json.dumps(row)

@pytest.fixture
def manager(tmp_path):
    m=Manager(str(tmp_path/'home'));m.vault.create('fixture-master-password',iters=10000);m.unlock_vault('fixture-master-password')
    try:
        yield m
    finally:
        m.close()

def setup(m,monkeypatch,provider='azure',device='cloud-vm'):
    bind(monkeypatch);j=job(provider);ident=c.identity(j['expected'])
    _device(m,device,j['host'],device_type='system',monitor_ports=c.PREFIX+j['expected'])
    m.db.conn.execute('UPDATE devices SET created=?,updated=? WHERE name=?',(time.time()-3600,time.time()-3600,device));m.db.conn.commit()
    m.vault.set_secret('cloud-monitor-'+ident[0],cloud_profile=j['expected'],cloud_credential=CREDS[provider])
    return monitor_schedule.jobs_for(m.inv.get(device))[0]

def test_exact_profile_and_site_exclusion(manager,monkeypatch):
    j=setup(manager,monkeypatch);dev=manager.inv.get(j['device'])
    assert monitor.saved_check_targets(dev)=={(c.KIND,j['target']):j['expected']}
    assert monitor_schedule.jobs_for(dev,central=False)==[]
    with pytest.raises(ValueError):
        monitor_worker.collect(dict(j,_r8_collector_site='fixture'))
    for bad in [j['expected']+'@extra',j['expected'].replace('/vm','/../vm'),j['expected']+' '+c.PREFIX+j['expected']]:
        with pytest.raises(ValueError):
            c.configured(dict(dev,monitor_ports=c.PREFIX+bad),strict=True)
    assert not c.configured(dict(dev,host='unapproved.example.test'))

def test_budget_and_vault_revision(manager,monkeypatch):
    j=setup(manager,monkeypatch);material=json.loads(c.reserve(manager,j));assert material['credential']==CREDS['azure']
    assert 'credential' not in j and 'fixture' not in str(manager.db.conn.execute('SELECT * FROM cloud_read_budget').fetchall())
    with pytest.raises(ValueError,match='budget'):
        c.reserve(manager,j)
    manager.db.conn.execute('UPDATE cloud_read_budget SET next_ts=0');manager.db.conn.commit()
    manager.vault.set_secret('cloud-monitor-AZ1',cloud_profile=j['expected'],cloud_credential=CREDS['azure'])
    assert json.loads(c.reserve(manager,j))['epoch']!=material['epoch']
    from netconfig.vault import Vault
    manager.vault=Vault(manager.vault.path)
    with pytest.raises((ValueError,RuntimeError)):
        c.reserve(manager,j)

def test_vault_bound_projection_and_revocation(manager,monkeypatch):
    j=setup(manager,monkeypatch);material=c.reserve(manager,j);monkeypatch.setenv(c.ENV,material)
    fake_http(monkeypatch,[json_response(oauth()),json_response(metric())]);row=c.collect(j);assert row['status']=='normal'
    dev=manager.inv.get(j['device']);monitor.persist_results(manager,dev,[row])
    item=manager.channels.for_device(j['device'],c.SENSOR,j['target']);assert item['values']['cpu_percent']==21.5
    assert service_channels.current(manager,j['device'],c.SENSOR,j['target'])['state']=='up'
    assert c.SENSOR not in availability_reports.SUPPORTED
    assert monitor.saved_availability(manager,dev,time.time())=={'up':0,'down':0,'unknown':0}
    manager.vault.set_secret('cloud-monitor-AZ1',cloud_profile=j['expected'],cloud_credential=CREDS['azure'])
    assert service_channels.current(manager,j['device'],c.SENSOR,j['target'])['state']=='unknown'
    stale=dict(row,sample_token='new-replay-token',observed_at=time.time())
    with pytest.raises(ValueError,match='authority changed'):
        monitor.persist_results(manager,dev,[stale])

def test_missing_binding_or_credential_no_request(monkeypatch):
    calls=fake_http(monkeypatch,[]);bind(monkeypatch)
    assert c.collect(job('azure'))==c.unknown('azure/AZ1','AUTH_FAILED') and not calls
    bind(monkeypatch,'azure');assert c.collect(dict(job('azure'),host='evil.example.test'))==c.unknown('azure/AZ1','BINDING_UNAVAILABLE') and not calls

def test_budget_persistent_across_managers(manager,monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    j=setup(manager,monkeypatch)
    other=Manager(os.path.dirname(manager.vault.path));other.unlock_vault('fixture-master-password')
    try:
        def attempt(m):
            try:
                c.reserve(m,j);return 'admitted'
            except c.BudgetExhausted:
                return 'refused'
        with ThreadPoolExecutor(max_workers=2) as pool:
            assert sorted(pool.map(attempt,[manager,other]))==['admitted','refused']
    finally:
        other.close()
    reopened=Manager(os.path.dirname(manager.vault.path));reopened.unlock_vault('fixture-master-password')
    try:
        with pytest.raises(c.BudgetExhausted):
            c.reserve(reopened,j)
    finally:
        reopened.close()

def test_budget_shared_by_provider_aliases(manager,monkeypatch):
    j=setup(manager,monkeypatch);p=j['expected'].replace('AZ1@','AZ2@',1)
    bindings=json.loads(os.environ['NETCONFIG_CLOUD_READ_BINDINGS']);bindings['AZ2']=p
    monkeypatch.setenv('NETCONFIG_CLOUD_READ_BINDINGS',json.dumps(bindings))
    _device(manager,'second-vm',j['host'],device_type='system',monitor_ports=c.PREFIX+p)
    manager.vault.set_secret('cloud-monitor-AZ2',cloud_profile=p,cloud_credential=CREDS['azure'])
    second=monitor_schedule.jobs_for(manager.inv.get('second-vm'))[0]
    c.reserve(manager,j)
    with pytest.raises(c.BudgetExhausted):
        c.reserve(manager,second)

def test_repeated_cpu_provider_sample_no_fresh_credit(manager,monkeypatch):
    j=setup(manager,monkeypatch);material=c.reserve(manager,j);monkeypatch.setenv(c.ENV,material)
    fake_http(monkeypatch,[json_response(oauth()),json_response(metric())]);row=c.collect(j)
    dev=manager.inv.get(j['device']);monitor.persist_results(manager,dev,[row]);stored=manager.channels.for_device(j['device'],c.SENSOR,j['target'])
    # Exact existing sample replay remains idempotent, but a new token for the
    # same provider datapoint must not refresh threshold-confirmation time.
    assert monitor.persist_results(manager,dev,[row])==[]
    repeated=dict(row,sample_token='new-token',observed_at=time.time())
    assert monitor.persist_results(manager,dev,[repeated])==[] and repeated['sample_disposition']=='unchanged'
    assert manager.channels.for_device(j['device'],c.SENSOR,j['target'])['observed_at']==stored['observed_at']

def test_scheduled_and_manual_share_reservation(manager,monkeypatch):
    j=setup(manager,monkeypatch,'m365');calls=[]
    class Process:
        expired=False
        def __init__(self,job,*,cloud_material=None):
            calls.append((job,cloud_material));self.rows=[c.unknown(job['target'])]
        def done(self):
            return True
        def result(self):
            return self.rows
        def stop(self):
            pass
    monkeypatch.setattr(monitor_schedule,'CheckProcess',Process)
    manager.settings.update(monitor_poll_interval=60)
    sched=monitor_schedule.MonitorSchedule(manager,60,process_factory=Process)
    try:
        sched.tick();assert len(calls)==1 and calls[0][0]['kind']==c.KIND
        assert 'credential' not in calls[0][0] and json.loads(calls[0][1])['profile']==j['expected']
        sched.tick()
        deferred=c.manual(manager,manager.inv.get(j['device']))
        assert len(deferred)==1 and deferred[0]['quality']=='not_executed' and deferred[0]['retry_at']>time.time() and len(calls)==1
    finally:
        sched.close()
    manager.db.conn.execute('UPDATE cloud_read_budget SET next_ts=0');manager.db.conn.commit()
    assert c.manual(manager,manager.inv.get(j['device']))==[c.unknown(j['target'])] and len(calls)==2

def test_actual_child_without_projected_credential_never_calls_provider(manager,monkeypatch):
    j=setup(manager,monkeypatch);monkeypatch.setenv(c.ENV,'ambient-secret-must-not-reach-worker')
    proc=monitor_schedule.CheckProcess(dict(j,hard_deadline=5))
    try:
        deadline=time.monotonic()+5
        while not proc.done() and time.monotonic()<deadline:
            time.sleep(.02)
        assert proc.done() and proc.result()==[c.unknown(j['target'],'AUTH_FAILED')]
    finally:
        proc.stop()

def test_dedicated_vault_entry_not_generic_device_secret(manager,monkeypatch):
    j=setup(manager,monkeypatch)
    with pytest.raises(KeyError):
        manager.vault.get_secret('cloud-monitor-AZ1')
    assert manager.vault.read_secrets_once('fixture-master-password',['cloud-monitor-AZ1'])=={'cloud-monitor-AZ1':{}}
    manager.vault.set_secret('cloud-monitor-M1',username='legacy-user',password='legacy-secret')
    with pytest.raises(ValueError,match='conflicts'):
        manager.vault.set_cloud_monitor_credential('cloud-monitor-M1',PROFILES['m365'],CREDS['m365'])
    assert manager.vault.get_secret('cloud-monitor-M1')['password']=='legacy-secret'
    manager.vault.set_cloud_monitor_credential('cloud-monitor-AZ1',j['expected'],CREDS['azure'])
    assert manager.vault.cloud_monitor_credential('cloud-monitor-AZ1',j['expected'])[0]==CREDS['azure']

# Use actual loopback console auth/CSRF; no external connections.

def test_cloud_vault_web_authority(console,monkeypatch):
    bind(monkeypatch);m=console.m;m.vault.create('fixture-master-password',iters=10000);m.unlock_vault('fixture-master-password')
    form={'csrf':'ux-csrf','name':'cloud-monitor-M1','cloud_profile':PROFILES['m365'],'cloud_credential':CREDS['m365']}
    denied=console.request('POST','/vault-secret-save',form,token=console.session('approver'))
    assert 'cloud-monitor-M1' not in m.vault.list_secrets() and 'fixture-secret' not in denied[2]
    result=console.request('POST','/vault-secret-save',form,token=console.session('admin'))
    assert result[0] in (302,303) and m.vault.cloud_monitor_credential('cloud-monitor-M1',PROFILES['m365'])[0]==CREDS['m365']
    result=console.request('GET','/vault?edit=cloud-monitor-M1',token=console.session('admin'))
    assert result[0]==200 and 'fixture-secret' not in result[2] and 'name=cloud_credential' in result[2]
    denied=console.request('POST','/vault-secret-delete',{'csrf':'ux-csrf','name':'cloud-monitor-M1'},token=console.session('approver'))
    assert denied[0]==403 and 'cloud-monitor-M1' in m.vault.list_secrets()
