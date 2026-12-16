"""Current adapter pause/recovery gates; retained samples are not stop proof."""
import time
import pytest
from test_site_collectors import console, ping_setup, ping_sample, sample
from test_parity04_remote_site_stop import _hold, _assignment, _ack
from netconfig import service_channels, site_stop_checks, stop_checks
from netconfig import availability_policy_time as policy, availability_daily as daily
from test_parity04_availability_cadence import setup as central_setup, check
from test_parity04_observed_policy_time import _jobs


def test_site_ping_and_service_pending_ack_resume(console):
    site,cfg,ping=ping_setup(console)
    m=console.m
    port=next(j for j in _assignment(site,cfg)['jobs'] if j['kind']=='port')
    def ingest(*rows):
        return site.ingest(cfg['site'],cfg['token'],cfg['instance'],
                           {'generation':cfg['generation'],'samples':list(rows)})
    def states():
        return (m.ping.current('remote')['state'],
                service_channels.current(m,'remote','service.port_state','tcp/25')['state'])
    ingest(ping_sample(ping,1),sample(port,2))
    assert states()==('up','up')
    hold=_hold(site,cfg)
    assert states()==('unknown','unknown')
    receipt=_assignment(site,cfg)['stop_check']
    _ack(site,cfg,receipt)
    assert states()==('paused','paused')
    # A new dispatch challenge invalidates prior confirmation, not the hold.
    receipt=_assignment(site,cfg)['stop_check']
    assert states()==('unknown','unknown')
    _ack(site,cfg,receipt)
    assert states()==('paused','paused')
    time.sleep(.02)
    ingest(ping_sample(ping,3),sample(port,4))
    assert states()==('paused','paused')
    site.stop_resume('branch',hold,'tester')
    assert states()==('unknown','unknown')
    _assignment(site,cfg)
    time.sleep(.02)
    ingest(ping_sample(ping,5),sample(port,6))
    assert states()==('up','up')


def test_site_expired_receipt_and_expiry_require_new_sample(console):
    site,cfg,ping=ping_setup(console)
    m=console.m
    site.ingest(cfg['site'],cfg['token'],cfg['instance'],
                {'generation':cfg['generation'],'samples':[ping_sample(ping)]})
    hold=_hold(site,cfg,minutes=5)
    receipt=_assignment(site,cfg)['stop_check'];_ack(site,cfg,receipt)
    entry=site_stop_checks.history(m,'branch')[0]
    ts=m.channels.for_device('remote')['observed_at']
    assert site_stop_checks.current_gate(m,'remote',ts,entry['issued_at']+121)['state']=='unknown'
    gate=site_stop_checks.current_gate(m,'remote',ts,entry['end_ts']+1)
    assert gate['recovery_after']==entry['end_ts'] and gate['hold']==hold
    assert site_stop_checks.current_gate(m,'remote',entry['end_ts'],entry['end_ts']+1)
    assert site_stop_checks.current_gate(m,'remote',entry['end_ts']+.5,entry['end_ts']+1) is None


def test_central_stop_recovery_wait_is_independent_not_exclusion(console):
    m=central_setup(console.m);base=time.time()-25
    item=check(m,base,'closed')
    batch=stop_checks.pause(m,stop_checks.preview(m,'a'),5,'fixture','admin',now=base+1)
    stop_checks.resume(m,'a',batch,'admin',now=base+2)
    jobs=_jobs(m)
    a=policy.capture(m,jobs,set(),None,now=base+3,monotonic=100)
    b=policy.capture(m,jobs,set(),a,now=base+13,monotonic=110)
    assert b[2][(item['id'],'STOP_RECOVERY_WAIT')][1]==batch
    report=daily.report(m,item['id'],1,now=base+13)
    adjusted=report['observed_policy_adjusted']
    assert adjusted['recovery_wait_observed']['STOP_RECOVERY_WAIT']==10
    assert adjusted['seconds']==report['seconds']
    assert adjusted['excluded']=={'STOP_CHECK':0,'DEPENDENCY':0}
    check(m,base+14,'open')
    c=policy.capture(m,jobs,set(),b,now=base+23,monotonic=120)
    assert (item['id'],'STOP_RECOVERY_WAIT') not in c[2]
    assert daily.report(m,item['id'],1,now=base+23)['observed_policy_adjusted']['recovery_wait_observed']['STOP_RECOVERY_WAIT']==10


from test_site_snmp_controller import setup as snmp_setup, assignment, result, send, samples, facts
from test_interface_channels import row
from netconfig import site_snmp_controller as snmp_controller


def test_site_snmp_vendor_interface_recovery(snmp_setup):
    m,site,cfg=snmp_setup
    t=time.time()-10
    jobs=assignment(site,cfg)
    send(site,cfg,samples(jobs['system'],result('system',facts()),t,1))
    jobs=assignment(site,cfg)
    profile=m.vendor_profiles.match(facts()['sysobjectid'])
    cpu=next(metric for metric in profile.metrics if metric['sensor_type']=='vendor.fortigate.cpu')
    oid=cpu.get('oid') or cpu['source_oid']
    vendor=result('vendor',[[oid.lstrip('.'),'20']])
    iface=result('interfaces',[row()])
    send(site,cfg,samples(jobs['vendor'],vendor,t+1,2))
    send(site,cfg,samples(jobs['interfaces'],iface,t+2,3))
    def states():
        return (m.snmp_channels.current('sw','vendor.fortigate.cpu','')['state'],
                m.interface_channels.current('sw','interface.status','1')['state'])
    assert states()==('up','up')
    hold=_hold(site,cfg)
    assert states()==('unknown','unknown')
    assert snmp_controller.system_state(m,'sw')=='unknown'
    _ack(site,cfg,_assignment(site,cfg)['stop_check'])
    assert states()==('paused','paused')
    site.stop_resume('branch',hold,'tester')
    assert states()==('unknown','unknown')
    jobs=assignment(site,cfg)
    time.sleep(.02)
    fresh=time.time()
    send(site,cfg,samples(jobs['system'],result('system',facts()),fresh,4))
    assert snmp_controller.system_state(m,'sw')=='up'
    assert states()==('unknown','unknown')
    send(site,cfg,samples(jobs['vendor'],vendor,fresh+.001,5))
    send(site,cfg,samples(jobs['interfaces'],iface,fresh+.002,6))
    assert states()==('up','up')


def test_throttled_observation_does_not_bridge_seen_interruption(console):
    m=central_setup(console.m);base=time.time()-30
    item=check(m,base-1)
    stop_checks.pause(m,stop_checks.preview(m,'a'),5,'fixture','admin',now=base)
    jobs=_jobs(m);held=set(jobs)
    first=policy.capture(m,jobs,held,None,now=base,monotonic=100)
    assert (item['id'],'STOP_CHECK') in first[2]
    interrupted=policy.capture(m,jobs,set(),first,now=base+5,monotonic=105)
    assert (item['id'],'STOP_CHECK') not in interrupted[2]
    resumed=policy.capture(m,jobs,held,interrupted,now=base+10,monotonic=110)
    assert (item['id'],'STOP_CHECK') in resumed[2]
    assert policy._saved(m.db.conn,item['id'],policy.day_start(base)) is None
    policy.capture(m,jobs,held,resumed,now=base+20,monotonic=120)
    assert daily.report(m,item['id'],1,now=base+20)['observed_policy_adjusted']['excluded']['STOP_CHECK']==10


def test_site_topology_current_view_fenced_without_erasing_history(snmp_setup):
    m,site,cfg=snmp_setup
    job=assignment(site,cfg)['ip_neighbors']
    evidence=[dict(ip='192.0.2.9',address_family='ipv4',mac='aa:bb:cc:dd:ee:ff',
                   ifindex='1',ifdescr='',neighbor_type='dynamic',state='reachable',
                   source='ipNetToPhysicalTable')]
    t=time.time()-1
    send(site,cfg,samples(job,result('ip_neighbors',evidence),t,1))
    raw=m.db.get_ip_neighbors('sw')
    assert raw and snmp_controller.current_topology_rows(m,raw,'ip_neighbors')==raw
    hold=_hold(site,cfg)
    assert not snmp_controller.current_topology_rows(m,raw,'ip_neighbors')
    _ack(site,cfg,_assignment(site,cfg)['stop_check'])
    assert not snmp_controller.current_topology_rows(m,raw,'ip_neighbors')
    site.stop_resume('branch',hold,'tester')
    assert not snmp_controller.current_topology_rows(m,raw,'ip_neighbors')
    assert m.db.get_ip_neighbors('sw')==raw
    job=assignment(site,cfg)['ip_neighbors']
    time.sleep(.02)
    send(site,cfg,samples(job,result('ip_neighbors',evidence),time.time(),2))
    assert snmp_controller.current_topology_rows(m,m.db.get_ip_neighbors('sw'),'ip_neighbors')


def test_pair_rotation_does_not_inherit_old_hold(console):
    site,cfg,ping=ping_setup(console)
    m=console.m
    site.ingest(cfg['site'],cfg['token'],cfg['instance'],
                {'generation':cfg['generation'],'samples':[ping_sample(ping)]})
    _hold(site,cfg);_ack(site,cfg,_assignment(site,cfg)['stop_check'])
    assert m.ping.current('remote')['state']=='paused'
    new={**cfg,**site.configure('branch','Branch',['remote'],'tester')}
    jobs=_assignment(site,new)['jobs']
    assert jobs
    assert site_stop_checks.current_gate(m,'remote',0) is None
    assert m.ping.current('remote')['state']=='unknown'
