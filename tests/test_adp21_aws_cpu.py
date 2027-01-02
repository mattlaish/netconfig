"""AWS CloudWatch fixed account/instance CPU observations; no live calls."""
import json
import time
import xml.etree.ElementTree as ET
import pytest
from netconfig import cloud_read_adapter as c, monitor_schedule, monitor, availability_reports
from test_adp21_cloud_read import manager,CREDS,PROFILES,STS,EPOCH,stamp
from test_web_ux import _device

PROFILE='C1@aws-cpu@us-east-1/123456789012/i-0123456789abcdef0@R1'

def metric(ts,value='21.5',unit='Percent',label='CPUUtilization'):
    return ET.fromstring(f'<GetMetricStatisticsResponse xmlns="http://monitoring.amazonaws.com/doc/2010-08-01/"><GetMetricStatisticsResult><Label>{label}</Label><Datapoints><member><Timestamp>{stamp(ts)}</Timestamp><Average>{value}</Average><Unit>{unit}</Unit></member></Datapoints></GetMetricStatisticsResult></GetMetricStatisticsResponse>')

def job(mp,creds=None):
    mp.setenv('NETCONFIG_CLOUD_READ_BINDINGS',json.dumps({'C1':PROFILE}))
    mp.setenv(c.ENV,json.dumps({'profile':PROFILE,'credential':creds or CREDS['aws'],'epoch':EPOCH}))
    ident=c.identity(PROFILE)
    return {'kind':c.KIND,'expected':PROFILE,'host':c.host_for(ident),'target':c.target_for(ident)}

@pytest.mark.parametrize('bad',[None,'unit','label','range','stale','future','account','expiry'])
def test_cpu_contract(monkeypatch,bad):
    ts=int(time.time()//300)*300-300
    creds=json.loads(CREDS['aws'])
    if bad=='expiry':
        creds['expires_at']=time.time()-1
    j=job(monkeypatch,json.dumps(creds));seen=[]
    def xml(host,region,service,params,creds):
        seen.append((host,params))
        if service=='sts':
            return ET.fromstring(STS.replace(b'123456789012',b'000000000000') if bad=='account' else STS)
        assert service=='monitoring' and host=='monitoring.us-east-1.amazonaws.com'
        assert params['Action']=='GetMetricStatistics' and params['Dimensions.member.1.Value']=='i-0123456789abcdef0'
        assert params['Period']=='300' and params['Namespace']=='AWS/EC2'
        return metric(ts-900 if bad=='stale' else ts+600 if bad=='future' else ts,'101' if bad=='range' else '21.5','Count' if bad=='unit' else 'Percent','Other' if bad=='label' else 'CPUUtilization')
    monkeypatch.setattr(c,'_aws_xml',xml)
    row=c.collect(j)
    if bad:
        assert row==c.unknown(j['target'],{'account':'IDENTITY_MISMATCH','expiry':'AUTH_FAILED'}.get(bad,'RESPONSE_INVALID'))
    else:
        assert c.validate(row,PROFILE)['cpu_percent']==21.5 and len(seen)==2
    if bad=='account':
        assert len(seen)==1
    if bad=='expiry':
        assert not seen


def test_shared_budget_and_projection(manager,monkeypatch):
    profiles={'C1':PROFILE,'A1':PROFILES['aws']};monkeypatch.setenv('NETCONFIG_CLOUD_READ_BINDINGS',json.dumps(profiles))
    jobs=[]
    for alias,expected in profiles.items():
        ident=c.identity(expected);host=c.host_for(ident)
        _device(manager,alias,host,device_type='system',monitor_ports=c.PREFIX+expected)
        manager.db.conn.execute('UPDATE devices SET created=?,updated=? WHERE name=?',(time.time()-3600,time.time()-3600,alias));manager.db.conn.commit()
        manager.vault.set_cloud_monitor_credential('cloud-monitor-'+alias,expected,CREDS['aws'])
        jobs.append(monitor_schedule.jobs_for(manager.inv.get(alias))[0])
    j=jobs[0];material=c.reserve(manager,j)
    with pytest.raises(c.BudgetExhausted):
        c.reserve(manager,jobs[1])
    monkeypatch.setenv(c.ENV,material)
    ts=int(time.time()//300)*300-300
    monkeypatch.setattr(c,'_aws_xml',lambda host,region,service,*a: ET.fromstring(STS) if service=='sts' else metric(ts))
    row=c.collect(j);assert row['status']=='normal'
    dev=manager.inv.get('C1');monitor.persist_results(manager,dev,[row]);item=manager.channels.for_device('C1',c.SENSOR,j['target']);assert item['values']['cpu_percent']==21.5
    assert c.SENSOR not in availability_reports.SUPPORTED
    before=manager.db.conn.execute('SELECT COUNT(*) AS n FROM monitor_results').fetchone()['n']
    repeated=dict(row,sample_token='new-token',observed_at=time.time())
    assert monitor.persist_results(manager,dev,[repeated])==[] and repeated['sample_disposition']=='unchanged'
    assert manager.channels.for_device('C1',c.SENSOR,j['target'])['observed_at']==item['observed_at']
    assert manager.db.conn.execute('SELECT COUNT(*) AS n FROM monitor_results').fetchone()['n']==before
