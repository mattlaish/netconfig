"""Observe existing Recovery Wait gates without granting SLA exclusion."""
import time

import pytest
from test_web_ux import console
from test_parity02_sensor_dependencies import fleet, setrule, port
from test_parity04_availability_cadence import setup, check
from test_parity04_observed_policy_time import _jobs
from netconfig import availability_daily as daily, availability_policy_time as policy


def test_dependency_wait_observed_not_excluded(console):
    m,ids=fleet(console)
    m.settings.update(optional_availability_reports=True,monitor_poll_interval=60)
    rule=setrule(m,ids,recovery=60,masters=('a',))
    port(m,'a','closed');port(m,'c','closed')
    port(m,'a','open');port(m,'c','closed')
    assert m.sensor_dependencies.get(ids['c'])['phase']=='WAIT'
    base=time.time();jobs=_jobs(m)
    x=policy.capture(m,jobs,set(),None,now=base,monotonic=100)
    y=policy.capture(m,jobs,set(),x,now=base+10,monotonic=110)
    assert y[2][(ids['c'],'DEPENDENCY_WAIT')][1]==rule['revision']
    report=daily.report(m,ids['c'],1,now=base+10)
    adjusted=report['observed_policy_adjusted']
    assert adjusted['recovery_wait_observed']['DEPENDENCY_WAIT']==10
    assert adjusted['seconds']==report['seconds']
    assert adjusted['excluded']=={'STOP_CHECK':0,'DEPENDENCY':0}
    # Existing alert authority is untouched by observations.
    assert m.sensor_dependencies.get(ids['c'])['phase']=='WAIT'
    port(m,'a','unknown')
    z=policy.capture(m,jobs,set(),y,now=base+20,monotonic=120)
    assert (ids['c'],'DEPENDENCY_WAIT') not in z[2]
    assert daily.report(m,ids['c'],1,now=base+20)['observed_policy_adjusted']['recovery_wait_observed']['DEPENDENCY_WAIT']==10


def test_maintenance_wait_observed_cancel_does_not_rewrite(console):
    m=setup(console.m);base=time.time();start=base-80
    window=m.alert_lifecycle.add_maintenance('deploy','admin',device='a',minutes=1,now=start,recovery_seconds=60)
    item=check(m,base-5,'closed')
    jobs=_jobs(m)
    x=policy.capture(m,jobs,set(),None,now=base,monotonic=100)
    y=policy.capture(m,jobs,set(),x,now=base+10,monotonic=110)
    assert (item['id'],'MAINTENANCE_WAIT') in y[2]
    report=daily.report(m,item['id'],1,now=base+10)
    adj=report['observed_policy_adjusted']
    assert adj['recovery_wait_observed']['MAINTENANCE_WAIT']==10
    assert adj['seconds']==report['seconds'] and adj['excluded']=={'STOP_CHECK':0,'DEPENDENCY':0}
    m.alert_lifecycle.cancel_maintenance(window['id'],'admin',now=base+11)
    z=policy.capture(m,jobs,set(),y,now=base+20,monotonic=120)
    assert (item['id'],'MAINTENANCE_WAIT') not in z[2]
    assert daily.report(m,item['id'],1,now=base+20)['observed_policy_adjusted']['recovery_wait_observed']['MAINTENANCE_WAIT']==10


def test_wait_only_preserved_without_detailed_base_and_overlap(console):
    from netconfig.history_rollup import day_start
    m=setup(console.m);item=check(m,time.time()-1);day=day_start(time.time())
    ident=item['id']
    with m.db.conn.transaction():
        policy._append(m.db.conn,ident,'a',day+10,day+30,'DEPENDENCY_WAIT','a'*32,'b'*64)
        policy._append(m.db.conn,ident,'a',day+15,day+40,'MAINTENANCE_WAIT','c'*32,'d'*64)
    totals={'UP':10,'DOWN':10,'UNKNOWN':20,'PAUSED':10}
    data={'day':day,'end':day+50,'seconds':totals,'state_intervals':None}
    report=policy.adjusted(m.db.conn,ident,[data],totals)
    assert report['seconds']==totals
    assert report['excluded']=={'STOP_CHECK':0,'DEPENDENCY':0}
    assert report['recovery_wait_observed']=={'DEPENDENCY_WAIT':20,'MAINTENANCE_WAIT':25}
    assert report['daily'][0]['recovery_wait_observed']==report['recovery_wait_observed']
