"""Independent local scheduler observations, not policy-duration inference."""
import json
import time

import pytest
from test_web_ux import console
from test_monitor_schedule import schedule
from test_parity04_availability_cadence import setup, check
from test_parity02_sensor_dependencies import fleet, setrule, port
from netconfig import availability_policy_time as policy, availability_daily as daily, stop_checks as stop
from netconfig.monitor_schedule import jobs_for
from netconfig.history_rollup import day_start, expire_daily

DAY=86400


def _jobs(m):
    return {j['key']:j for d in m.inv.all(only_enabled=True) for j in jobs_for(d)}


def test_actual_scheduler_held_observations_independent_of_child_samples(console,monkeypatch):
    m=setup(console.m);base=time.time();item=check(m,base-1)
    batch=stop.pause(m,stop.preview(m,'a'),5,'change','admin',now=base)
    # No evidence/credit merely from a configured hold.
    assert daily.report(m,item['id'],1,now=base)['observed_policy_adjusted']['excluded']['STOP_CHECK']==0
    s,_=schedule(console);clock=[(base,100)]
    monkeypatch.setattr(policy,'clock',lambda:clock[0])
    try:
        s.tick();assert not s.active
        clock[0]=(base+10,110);s.tick();assert not s.active
        r=daily.report(m,item['id'],1,now=base+10)
        assert r['seconds']['PAUSED']==0 and r['seconds']['UNKNOWN']>10
        adj=r['observed_policy_adjusted']
        assert adj['excluded']['STOP_CHECK']==10 and adj['seconds']['UNKNOWN']==pytest.approx(r['seconds']['UNKNOWN']-10)
        assert adj['eligible_seconds']==pytest.approx(r['eligible_seconds']-10)
        stored=policy._saved(m.db.conn,item['id'],day_start(base))
        assert stored['spans'][0][2:4]==['STOP_CHECK',batch]
        s.close();clock[0]=(base+20,120);s.tick()
        assert daily.report(m,item['id'],1,now=base+20)['observed_policy_adjusted']['excluded']['STOP_CHECK']==10
        # Resume, then check with an intentionally stale filtered set; recheck refuses.
        stop.resume(m,'a',batch,'admin',now=base+21)
        all_jobs=_jobs(m)
        result=policy.capture(m,all_jobs,set(all_jobs),s._policy_time_observation,now=base+30,monotonic=130)
        assert result[2]=={}
    finally:
        s.close()


def test_actual_dependency_phase_and_current_master_without_new_child_sample(console):
    m,ids=fleet(console);m.settings.update(optional_availability_reports=True,monitor_poll_interval=60)
    rule=setrule(m,ids,masters=('a',));port(m,'a','closed');port(m,'c','closed')
    assert m.sensor_dependencies.get(ids['c'])['phase']=='BLOCKED'
    before=m.channels.get(ids['c'])['observed_at'];base=time.time();jobs=_jobs(m)
    x=policy.capture(m,jobs,set(),None,now=base,monotonic=100)
    y=policy.capture(m,jobs,set(),x,now=base+10,monotonic=110)
    assert y[2][(ids['c'],'DEPENDENCY')][1]==rule['revision']
    assert m.channels.get(ids['c'])['observed_at']==before
    r=daily.report(m,ids['c'],1,now=base+10)
    assert r['observed_policy_adjusted']['excluded']['DEPENDENCY']==10
    port(m,'a','open')
    z=policy.capture(m,jobs,set(),y,now=base+20,monotonic=120)
    assert (ids['c'],'DEPENDENCY') not in z[2]
    assert daily.report(m,ids['c'],1,now=base+20)['observed_policy_adjusted']['excluded']['DEPENDENCY']==10
    # Later rule mutation cannot rewrite a previously captured interval.
    m.sensor_dependencies.delete(ids['c'],rule['revision'],'admin')
    assert daily.report(m,ids['c'],1,now=base+20)['observed_policy_adjusted']['excluded']['DEPENDENCY']==10


def test_gap_clock_jump_and_notification_only_do_not_grant_credit(console):
    from netconfig import notification_pauses
    m=setup(console.m);base=time.time();item=check(m,base-1)
    stop.pause(m,stop.preview(m,'a'),5,'change','admin',now=base)
    jobs=_jobs(m);held=set(jobs)
    x=policy.capture(m,jobs,held,None,now=base,monotonic=100)
    y=policy.capture(m,jobs,held,x,now=base+40,monotonic=140)
    z=policy.capture(m,jobs,held,y,now=base+60,monotonic=150)
    assert policy._saved(m.db.conn,item['id'],day_start(base)) is None
    assert policy.capture(m,jobs,held,z,now=base+61,monotonic=150.1) is not None
    # Feature disabled clears in-memory chain and cannot produce evidence.
    m.settings['optional_availability_reports']=False
    assert policy.capture(m,jobs,held,z,now=base+70,monotonic=160) is None


def test_overlap_and_missing_base_intervals_are_not_double_subtracted(console):
    m=setup(console.m);base=time.time();item=check(m,base-1);day=day_start(base);ident=item['id']
    with m.db.conn.transaction():
        policy._append(m.db.conn,ident,'a',day+10,day+30,'STOP_CHECK','a'*32,'b'*64)
        policy._append(m.db.conn,ident,'a',day+20,day+40,'DEPENDENCY','c'*32,'d'*64)
    states=[[day,day+15,'UNKNOWN'],[day+15,day+25,'PAUSED'],[day+25,day+50,'DOWN']]
    totals={'UP':0,'DOWN':25,'UNKNOWN':15,'PAUSED':10}
    data={'day':day,'end':day+50,'seconds':totals,'state_intervals':states}
    r=policy.adjusted(m.db.conn,ident,[data],totals)
    assert r['excluded']=={'STOP_CHECK':10,'DEPENDENCY':10}
    assert r['seconds']=={'UP':0,'DOWN':10,'UNKNOWN':10,'PAUSED':10}
    assert r['eligible_seconds']==20
    missing=policy.adjusted(m.db.conn,ident,[dict(data,state_intervals=None)],totals)
    assert missing['excluded']=={'STOP_CHECK':0,'DEPENDENCY':0} and missing['missing_base_interval_days']==1
    with m.db.conn.transaction():
        expire_daily(m.db.conn,day+31*DAY)
    assert policy._saved(m.db.conn,ident,day) is None


def test_overlap_write_and_corrupt_evidence_preserve_base_report(console):
    m=setup(console.m);base=time.time();ident=check(m,base-1)['id'];day=day_start(base)
    with m.db.conn.transaction():
        policy._append(m.db.conn,ident,'a',day+10,day+20,'STOP_CHECK','a'*32,'b'*64)
    old=policy._saved(m.db.conn,ident,day)
    with pytest.raises(ValueError,match='overlaps'):
        with m.db.conn.transaction():
            policy._append(m.db.conn,ident,'a',day+15,day+25,'STOP_CHECK','c'*32,'d'*64)
    assert policy._saved(m.db.conn,ident,day)==old
    m.db.conn.execute('UPDATE history_daily SET stats_json=? WHERE kind=? AND series_key=?',('invalid',policy.KIND,ident));m.db.conn.commit()
    r=daily.report(m,ident,1,now=base)
    assert r['observed_policy_adjusted'] is None and r['seconds']['UNKNOWN']>0


def test_notification_only_and_paused_master_grant_no_exclusion(console):
    from netconfig import notification_pauses
    m,ids=fleet(console);m.settings.update(optional_availability_reports=True,monitor_poll_interval=60)
    setrule(m,ids,masters=('a',));port(m,'a','closed');port(m,'c','closed')
    base=time.time();jobs=_jobs(m)
    notification_pauses.pause(m,notification_pauses.preview(m,'sensor',ids['c']),5,'notify only','admin',now=base)
    m.alert_lifecycle.add_maintenance('master paused','admin',minutes=1,device='a',now=base)
    x=policy.capture(m,jobs,set(),None,now=base,monotonic=100)
    y=policy.capture(m,jobs,set(),x,now=base+10,monotonic=110)
    assert y[2]=={}
    r=daily.report(m,ids['c'],1,now=base+10)
    assert r['observed_policy_adjusted']['excluded']=={'STOP_CHECK':0,'DEPENDENCY':0}
