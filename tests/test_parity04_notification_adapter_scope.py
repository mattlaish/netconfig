"""Exact materialized notification identities; offline SMTP test double only."""
import time
import re
import pytest
from netconfig import notification_pauses as p, operational_alerts as oa
from test_web_ux import console
from test_snmp_channels import setup as vendor_setup, save as vendor_save, CPU
from test_interface_channels import save as interface_save, row
from test_site_collectors import ping_setup, ping_sample, sample
from test_parity04_remote_site_stop import _assignment
from test_site_snmp_controller import setup as snmp_setup, assignment, result, send, samples, facts

def test_central_vendor_and_interface_snapshot(console):
    m,_=vendor_setup(console)
    t=time.time()-20
    vendor_save(m,[(CPU,20)],t)
    interface_save(m,[row()],t,'fg')
    review=p.preview(m,'device','fg')
    assert {x['key'] for x in review['members']}=={'vendor.fortigate.cpu|fg|','interface.status|fg|1'}
    batch=p.pause(m,review,5,'fixture','tester',now=t+1)
    vendor_save(m,[(CPU,25)],t+2)
    interface_save(m,[row(uptime_ticks=100200)],t+2,'fg')
    assert p.active(m,'sensor:vendor.fortigate.cpu|fg|','fg',t+3)['batch']==batch
    assert p.active(m,'sensor:interface.status|fg|1','fg',t+3)['batch']==batch
    assert p.active(m,'sensor:interface.errors|fg|1','fg',t+3) is None
    assert p.active(m,'syslog:fixture','fg',t+3) is None
    p.resume(m,batch,'tester',now=t+4)
    assert p.active(m,'sensor:vendor.fortigate.cpu|fg|','fg',t+5) is None

def test_vendor_queue_defers_without_consuming_attempts(console,monkeypatch):
    m,_=vendor_setup(console);t=time.time()-20
    m.settings['operational_notifications_enabled']=True
    vendor_save(m,[(CPU,10)],t)
    item=m.channels.for_device('fg','vendor.fortigate.cpu','')
    m.channels.save_policy(item['id'],item['revision'],'value',{'value':{'warning_above':20}},'tester')
    vendor_save(m,[(CPU,10)],t+1)
    batch=p.pause(m,p.preview(m,'sensor',item['id']),5,'fixture','tester',now=t+2)
    vendor_save(m,[(CPU,90)],t+3)
    key='sensor:vendor.fortigate.cpu|fg|'
    alert=m.db.active_operational_alert_for_correlation(key)
    assert alert
    calls=[]
    monkeypatch.setattr(oa.mailer,'resolve_auth',lambda _:calls.append('auth') or (None,None))
    monkeypatch.setattr(oa.mailer,'send_mail',lambda *a,**k:calls.append('send') or (True,''))
    deferred=m.alert_lifecycle.process_notifications(now=t+4)
    assert len(deferred)==1 and deferred[0]['attempts']==0 and not calls
    assert p.active(m,key,'fg',t+4)['batch']==batch
    p.resume(m,batch,'tester',now=t+5)
    sent=m.alert_lifecycle.process_notifications(now=t+65)
    assert sent[0]['state']=='SENT' and sent[0]['attempts']==1 and calls==['auth','send']

def test_site_snapshot_and_pair_rotation(console):
    site,cfg,ping=ping_setup(console)
    m=console.m
    jobs=_assignment(site,cfg)['jobs']
    port=next(j for j in jobs if j['kind']=='port')
    site.ingest(cfg['site'],cfg['token'],cfg['instance'],{'generation':cfg['generation'],'samples':[ping_sample(ping,1),sample(port,2)]})
    review=p.preview(m,'site','branch')
    assert {x['key'] for x in review['members']}=={'network.ping|remote|icmp','service.port_state|remote|tcp/25'}
    batch=p.pause(m,review,5,'fixture','tester')
    assert p.active(m,'sensor:network.ping|remote|icmp','remote',time.time())['batch']==batch
    assert _assignment(site,cfg)['jobs'] # Notification-only never stops assignment.
    assert p.active(m,'sensor:service.port_state|remote|tcp/25','remote',time.time())['batch']==batch
    new={**cfg,**site.configure('branch','Branch',['remote'],'tester')}
    assert _assignment(site,new)['jobs']
    assert p.active(m,'sensor:network.ping|remote|icmp','remote',time.time()) is None
    assert p.active(m,'sensor:service.port_state|remote|tcp/25','remote',time.time()) is None

def test_site_web_review_permissions(console):
    site,cfg,ping=ping_setup(console)
    m=console.m
    site.ingest(cfg['site'],cfg['token'],cfg['instance'],{'generation':cfg['generation'],'samples':[ping_sample(ping)]})
    url='/notification-pause?scope=site&target=branch'
    viewer=console.session('viewer');admin=console.session('admin')
    code,_,page=console.request('GET',url,token=viewer)
    assert code==200 and 'Pause reviewed notifications' not in page
    code,_,page=console.request('GET',url,token=admin)
    assert code==200 and 'Pause reviewed notifications' in page
    form={'scope':'site','target':'branch','action':'pause','minutes':5,'reason':'fixture','csrf':'ux-csrf','token':re.search(r'name=token value="([^"]+)"',page)[1]}
    assert console.request('POST','/notification-pause',form,token=viewer)[0]==403
    assert console.request('POST','/notification-pause',dict(form,csrf='bad'),token=admin)[0]==403
    assert console.request('POST','/notification-pause',form,token=admin)[0]==303
    assert p.history(m,'site','branch')[0]['members']==1

def test_site_snmp_interface_and_vendor_exact_sources(snmp_setup):
    m,site,cfg=snmp_setup;t=time.time()-10
    jobs=assignment(site,cfg)
    send(site,cfg,samples(jobs['system'],result('system',facts()),t,1))
    jobs=assignment(site,cfg)
    profile=m.vendor_profiles.match(facts()['sysobjectid'])
    cpu=next(metric for metric in profile.metrics if metric['sensor_type']=='vendor.fortigate.cpu')
    oid=cpu.get('oid') or cpu['source_oid']
    send(site,cfg,samples(jobs['vendor'],result('vendor',[[oid.lstrip('.'),'20']]),t+1,2))
    send(site,cfg,samples(jobs['interfaces'],result('interfaces',[row()]),t+2,3))
    review=p.preview(m,'site','branch')
    assert {x['key'] for x in review['members']}=={'vendor.fortigate.cpu|sw|','interface.status|sw|1'}
    batch=p.pause(m,review,5,'fixture','tester')
    assert p.active(m,'sensor:vendor.fortigate.cpu|sw|','sw',time.time())['batch']==batch
    assert p.active(m,'sensor:interface.status|sw|1','sw',time.time())['batch']==batch
    assert assignment(site,cfg)


def test_policy_revision_and_site_review_drift(console):
    m,_=vendor_setup(console);t=time.time()-10
    vendor_save(m,[(CPU,20)],t)
    item=m.channels.for_device('fg','vendor.fortigate.cpu','')
    approved=p.preview(m,'sensor',item['id'])
    batch=p.pause(m,approved,5,'fixture','tester',now=t+1)
    m.channels.save_policy(item['id'],item['revision'],'value',{'value':{'warning_above':30}},'tester')
    assert p.active(m,'sensor:vendor.fortigate.cpu|fg|','fg',t+2) is None
    with pytest.raises(ValueError,match='Scope changed'):
        p.pause(m,approved,5,'stale','tester',now=t+2)
    assert p.history(m,'sensor',item['id'])[0]['batch']==batch
    site,cfg,ping=ping_setup(console)
    site.ingest(cfg['site'],cfg['token'],cfg['instance'],{'generation':cfg['generation'],'samples':[ping_sample(ping)]})
    approved=p.preview(m,'site','branch')
    jobs=_assignment(site,cfg)['jobs']
    port=next(j for j in jobs if j['kind']=='port')
    site.ingest(cfg['site'],cfg['token'],cfg['instance'],{'generation':cfg['generation'],'samples':[sample(port,2)]})
    with pytest.raises(ValueError,match='Scope changed'):
        p.pause(m,approved,5,'stale','tester')

def test_remote_delivery_exact_key(console,monkeypatch):
    site,cfg,ping=ping_setup(console)
    m=console.m;m.settings['operational_notifications_enabled']=True
    port=next(j for j in _assignment(site,cfg)['jobs'] if j['kind']=='port')
    site.ingest(cfg['site'],cfg['token'],cfg['instance'],{'generation':cfg['generation'],'samples':[sample(port,1)]})
    item=m.channels.for_device('remote','service.port_state','tcp/25')
    batch=p.pause(m,p.preview(m,'sensor',item['id']),5,'fixture','tester')
    bad=sample(port,2)
    bad['rows'][0].update(status='closed',value=0)
    site.ingest(cfg['site'],cfg['token'],cfg['instance'],{'generation':cfg['generation'],'samples':[bad]})
    key='sensor:service.port_state|remote|tcp/25'
    assert m.db.active_operational_alert_for_correlation(key)
    now=time.time()
    calls=[]
    monkeypatch.setattr(oa.mailer,'resolve_auth',lambda _:calls.append('auth') or (None,None))
    monkeypatch.setattr(oa.mailer,'send_mail',lambda *a,**k:calls.append('send') or (True,''))
    deferred=m.alert_lifecycle.process_notifications(now=now)
    assert deferred and deferred[0]['attempts']==0 and not calls
    assert p.active(m,key,'remote',time.time())['batch']==batch
    assert p.active(m,'sensor:application.response_time|remote|tcp/25','remote',time.time()) is None
    assert p.active(m,'sensor:service.port_state|other|tcp/25','other',time.time()) is None
    p.resume(m,batch,'tester')
    assert p.active(m,key,'remote',time.time()) is None
    # Use a newly admitted failed check before the existing deferred due time.
    bad=sample(port,3)
    bad['rows'][0].update(status='closed',value=0)
    site.ingest(cfg['site'],cfg['token'],cfg['instance'],{'generation':cfg['generation'],'samples':[bad]})
    sent=m.alert_lifecycle.process_notifications(now=now+61)
    assert sent and sent[0]['state']=='SENT' and calls==['auth','send']


def test_site_controller_advisory_duration_is_not_exclusion(console):
    from netconfig import availability_policy_time as policy, availability_daily as daily
    from test_parity04_remote_site_stop import _hold, _ack
    site,cfg,ping=ping_setup(console)
    m=console.m
    m.settings['optional_availability_reports']=True
    site.ingest(cfg['site'],cfg['token'],cfg['instance'],{'generation':cfg['generation'],'samples':[ping_sample(ping)]})
    item=m.channels.for_device('remote')
    hold=_hold(site,cfg)
    _ack(site,cfg,_assignment(site,cfg)['stop_check'])
    now=time.time()
    first=policy.capture(m,{},set(),None,now=now,monotonic=100)
    assert (item['id'],'SITE_DRAIN_VIEW') in first[2]
    second=policy.capture(m,{},set(),first,now=now+10,monotonic=110)
    assert policy.site_observed(m.db.conn,item['id'],policy.day_start(now))['SITE_DRAIN_VIEW']==10
    # Rotating the challenge invalidates continuity even if immediately ACKed.
    _ack(site,cfg,_assignment(site,cfg)['stop_check'])
    third=policy.capture(m,{},set(),second,now=now+20,monotonic=120)
    assert policy.site_observed(m.db.conn,item['id'],policy.day_start(now))['SITE_DRAIN_VIEW']==10
    site.stop_resume('branch',hold,'tester')
    fourth=policy.capture(m,{},set(),third,now=now+30,monotonic=130)
    assert (item['id'],'SITE_RECOVERY_WAIT') in fourth[2]
    policy.capture(m,{},set(),fourth,now=now+40,monotonic=140)
    data=policy.site_observed(m.db.conn,item['id'],policy.day_start(now))
    assert data=={'SITE_DRAIN_VIEW':10,'SITE_RECOVERY_WAIT':10}
    saved=policy._saved(m.db.conn,item['id'],policy.day_start(now))
    assert not policy._partition(saved['spans'],now,now+40)
