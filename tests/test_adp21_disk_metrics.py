"""Azure one-minute read/write byte totals through fixed Vault-backed profiles."""
import json
import time
from urllib.parse import parse_qs,urlsplit
import pytest
from netconfig import cloud_read_adapter as c, monitor, monitor_schedule, service_channels, availability_reports
from test_adp21_cloud_read import manager, ARM, CREDS, fake_http, json_response, oauth, stamp, setup
from test_web_ux import _device


def profile(manager,mp,direction):
    provider='azure-disk-'+direction
    expected='D1@'+provider+'@'+ARM+'@R1'
    mp.setenv('NETCONFIG_CLOUD_READ_BINDINGS',json.dumps({'D1':expected}))
    _device(manager,'disk-vm','management.azure.com',device_type='system',monitor_ports=c.PREFIX+expected)
    manager.db.conn.execute('UPDATE devices SET created=?,updated=? WHERE name=?',(time.time()-3600,time.time()-3600,'disk-vm'));manager.db.conn.commit()
    manager.vault.set_cloud_monitor_credential('cloud-monitor-D1',expected,CREDS['azure'])
    return monitor_schedule.jobs_for(manager.inv.get('disk-vm'))[0]


def response(direction,value=4096,ts=None):
    name='Disk '+direction.title()+' Bytes'
    return {'value':[{'id':ARM+'/providers/Microsoft.Insights/metrics/'+name,'name':{'value':name},'unit':'Bytes','timeseries':[{'metadatavalues':[],'data':[{'timeStamp':stamp(ts),'total':value}]}]}]}


@pytest.mark.parametrize('direction',['read','write'])
def test_disk_metric_identity_projection_and_budget(manager,monkeypatch,direction):
    j=profile(manager,monkeypatch,direction)
    material=c.reserve(manager,j);monkeypatch.setenv(c.ENV,material)
    ts=time.time()-5
    calls=fake_http(monkeypatch,[json_response(oauth()),json_response(response(direction,ts=ts))])
    row=c.collect(j);assert row['status']=='normal' and row['value']==4096
    query=parse_qs(urlsplit(calls[1][2]).query)
    assert query['metricnames']==['Disk '+direction.title()+' Bytes'] and query['aggregation']==['Total'] and query['interval']==['PT1M']
    assert {r['provider'] for r in manager.db.conn.execute('SELECT * FROM cloud_read_budget')}=={'azure','microsoft_identity'}
    with pytest.raises(c.BudgetExhausted):
        c.reserve(manager,j)
    dev=manager.inv.get(j['device']);monitor.persist_results(manager,dev,[row])
    item=manager.channels.for_device(j['device'],c.SENSOR,j['target'])
    assert item['values']['disk_'+direction+'_bytes']==4096 and 'cpu_percent' not in item['values']
    assert service_channels.current(manager,j['device'],c.SENSOR,j['target'])['state']=='up'
    assert c.SENSOR not in availability_reports.SUPPORTED
    assert monitor.saved_availability(manager,dev,time.time())=={'up':0,'down':0,'unknown':0}
    repeated=dict(row,sample_token='repeat',observed_at=time.time())
    assert monitor.persist_results(manager,dev,[repeated])==[] and repeated['sample_disposition']=='unchanged'
    assert manager.channels.for_device(j['device'],c.SENSOR,j['target'])['observed_at']==item['observed_at']
    manager.vault.set_cloud_monitor_credential('cloud-monitor-D1',j['expected'],CREDS['azure'])
    assert service_channels.current(manager,j['device'],c.SENSOR,j['target'])['state']=='unknown'


@pytest.mark.parametrize('bad',['unit','other-metric','negative','bool','stale','average','dimension','large'])
def test_disk_metric_refuses_invalid_samples(manager,monkeypatch,bad):
    j=profile(manager,monkeypatch,'read');monkeypatch.setenv(c.ENV,c.reserve(manager,j))
    data=response('read');metric=data['value'][0];point=metric['timeseries'][0]['data'][0]
    if bad=='unit':
        metric['unit']='Percent'
    elif bad=='other-metric':
        data=response('write')
    elif bad=='negative':
        point['total']=-1
    elif bad=='bool':
        point['total']=True
    elif bad=='stale':
        point['timeStamp']=stamp(time.time()-620)
    elif bad=='average':
        point['average']=point.pop('total')
    elif bad=='dimension':
        metric['timeseries'][0]['metadatavalues']=[{'name':'LUN'}]
    elif bad=='large':
        point['total']=2**53
    fake_http(monkeypatch,[json_response(oauth()),json_response(data)])
    assert c.collect(j)==c.unknown(j['target'],{'unit':'IDENTITY_MISMATCH','other-metric':'IDENTITY_MISMATCH','stale':'SAMPLE_STALE'}.get(bad,'RESPONSE_INVALID'))
