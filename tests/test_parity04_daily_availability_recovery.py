"""Actual SQLite retirement/restart and existing report/maintenance journeys."""
import json
import sqlite3
import time
import urllib.parse

import pytest
from test_web_ux import console
from test_parity04_availability_cadence import setup, check, row
from test_seven_day_retention import rebuild_tool
from netconfig import availability_reports as detail, availability_daily as daily
from netconfig.history_rollup import retire_batch, expire_daily, day_start
from netconfig.manager import Manager

DAY=86400


def seed(m,ident,t,name,prev='',state='UP',legacy=False):
    binding=detail._binding('a',m.inv.get('a')['host'],m.inv.get('a')['created'])
    sample=row(t,name,prev,state,binding=binding)
    payload=json.loads(sample['payload'])
    payload['values']={'latency_ms':1}
    if legacy:
        payload.pop('availability_evidence')
    m.db.conn.execute('INSERT INTO sensor_channel_samples(sample_id,sensor_key,schema_key,device,sensor_type,resource,observed_at,status,payload) VALUES(?,?,?,?,?,?,?,?,?)',
                      (name,ident,'schema','a','service.port_state','tcp/25',t,'OK',json.dumps(payload)))
    m.db.conn.commit()


def retire(m,now,limit=1000):
    with m.db.conn.transaction():
        return retire_batch(m.db.conn,'sensor_channel_samples',now=now,limit=limit)


def get_day(result,day):
    return next(r for r in result['daily'] if r['day']==day)


def test_real_samples_retire_and_restart_without_double_count(tmp_path):
    path=str(tmp_path/'instance');m=setup(Manager(path));t=time.time()-30
    ident=check(m,t)['id'];check(m,t+10);check(m,t+20,'closed');check(m,t+25,'closed')
    now=t+8*DAY
    try:
        assert retire(m,now,limit=1)==1
        expected=daily._saved(m.db.conn,ident,day_start(t))
        assert expected['seconds']['UP']==10
        assert expected['seconds']['DOWN']==5
        assert retire(m,now)==3
        assert daily._saved(m.db.conn,ident,day_start(t))==expected
        assert retire(m,now)==0
        r=daily.report(m,ident,30,now=now)
        assert r['seconds']['UP']==10 and r['seconds']['DOWN']==5
        assert r['seconds']['UNKNOWN']==pytest.approx(r['end']-r['start']-15)
        assert r['availability']==pytest.approx(100*10/15)
    finally:
        m.close()
    m=Manager(path)
    try:
        m.settings['optional_availability_reports']=True
        assert daily.report(m,ident,30,now=now)['seconds']==r['seconds']
    finally:
        m.close()


def test_midnight_boundary_retired_before_successor(console):
    m=setup(console.m);t=time.time()-20;ident=check(m,t)['id'];day=day_start(t)-8*DAY
    seed(m,ident,day+DAY-10,'a');seed(m,ident,day+DAY+10,'b','a');seed(m,ident,day+DAY+20,'c','b')
    now=day+8*DAY+5
    assert retire(m,now,limit=1)==1
    assert daily._saved(m.db.conn,ident,day)['seconds']['UP']==10
    assert daily._saved(m.db.conn,ident,day+DAY)['seconds']['UP']==20
    r=daily.report(m,ident,30,now=now)
    assert get_day(r,day+DAY)['seconds']['UP']==20
    # Even if the next day's raw samples are still present, they are not added twice.
    assert r['seconds']['UP']==30


def test_duplicate_legacy_timestamp_preserved_before_delete(console):
    m=setup(console.m);t=time.time()-20;ident=check(m,t)['id'];day=day_start(t)-8*DAY
    seed(m,ident,day+DAY-10,'first-legacy',legacy=True)
    seed(m,ident,day+DAY-10,'first');seed(m,ident,day+DAY+10,'second','first')
    now=day+8*DAY+5
    assert retire(m,now,limit=1)==1
    assert daily._saved(m.db.conn,ident,day)['seconds']['UP']==0
    assert daily._saved(m.db.conn,ident,day+DAY)['seconds']['UP']==0
    assert daily.report(m,ident,30,now=now)['seconds']['UP']==0


def test_maintenance_frozen_clipped_and_not_recomputed(console):
    m=setup(console.m);t=time.time()-30;ident=check(m,t)['id'];day=day_start(t)-8*DAY
    seed(m,ident,day+10,'a');seed(m,ident,day+50,'b','a')
    w=m.db.add_maintenance_window('window','a',day+15,day+45,'reason','admin',day+20)
    m.db.cancel_maintenance_window(w['id'],'admin',day+30)
    now=day+9*DAY
    retire(m,now)
    old=daily._saved(m.db.conn,ident,day)
    assert old['seconds']['PAUSED']==10 and old['seconds']['UP']==30
    # A later policy mutation may not alter already frozen seconds.
    m.db.conn.execute('UPDATE maintenance_windows SET cancelled_ts=? WHERE id=?',(day+40,w['id']));m.db.conn.commit()
    assert get_day(daily.report(m,ident,30,now=now),day)['seconds']==old['seconds']


@pytest.mark.parametrize('trigger', ['BEFORE INSERT ON history_daily','BEFORE DELETE ON sensor_channel_samples'])
def test_archive_and_raw_retirement_rollback(console,trigger):
    m=setup(console.m);t=time.time()-20;ident=check(m,t)['id'];check(m,t+10)
    m.db.conn.execute('CREATE TRIGGER fail_archive '+trigger+" BEGIN SELECT RAISE(ABORT,'fixture'); END");m.db.conn.commit()
    with pytest.raises(sqlite3.IntegrityError):
        retire(m,t+8*DAY)
    assert m.db.conn.execute('SELECT count(*) FROM sensor_channel_samples WHERE sensor_key=?',(ident,)).fetchone()[0]==2
    assert not daily._saved(m.db.conn,ident,day_start(t))


def test_legacy_missing_days_are_not_up_and_expire(console):
    m=setup(console.m);t=time.time()-20;ident=check(m,t)['id'];day=day_start(t)-8*DAY
    seed(m,ident,day+5,'legacy',legacy=True)
    retire(m,t+8*DAY)
    r=daily.report(m,ident,30,now=t+8*DAY)
    assert r['availability'] is None and r['coverage']==0
    assert get_day(r,day)['reason']=='no_archived_evidence'
    assert daily._saved(m.db.conn,ident,day_start(t)) is not None
    with m.db.conn.transaction():
        expire_daily(m.db.conn,t+31*DAY)
    assert daily._saved(m.db.conn,ident,day_start(t)) is None


def test_budget_day_is_explicit_unknown(console,monkeypatch):
    m=setup(console.m);t=time.time()-20;ident=check(m,t)['id'];check(m,t+10)
    monkeypatch.setattr(detail,'MAX_SAMPLES',1)
    assert retire(m,t+8*DAY)==2
    result=daily._saved(m.db.conn,ident,day_start(t))
    assert result['reason']=='sample_budget_exceeded' and result['seconds']['UNKNOWN']==DAY


def test_offline_rebuild_matches_online_and_keeps_source(tmp_path):
    path=str(tmp_path/'instance');m=setup(Manager(path));t=time.time()-30;ident=check(m,t)['id'];check(m,t+10)
    now=t+8*DAY;m.close()
    source=tmp_path/'instance'/'inventory.db';before=source.read_bytes();dest=tmp_path/'compact.db'
    rebuild_tool().rebuild(source,dest,now=now,reserve=0,require_idle=False)
    assert source.read_bytes()==before
    c=sqlite3.connect(dest)
    try:
        result=daily._saved(c,ident,day_start(t))
        assert result['seconds']['UP']==10
    finally:
        c.close()
    m=Manager(path)
    try:
        retire(m,now)
        assert daily._saved(m.db.conn,ident,day_start(t))==result
    finally:
        m.close()


@pytest.mark.parametrize('a,c,expected',[(100,100,'MET'),(98,100,'NOT_MET'),(100,50,'INDETERMINATE'),(None,0,'INDETERMINATE')])
def test_target_coverage_gate(a,c,expected):
    assert daily.target_result(a,c,99,95)['status']==expected


@pytest.mark.parametrize('a,c',[(0,95),(101,95),(99,None),(float('nan'),90),(99,0)])
def test_invalid_targets(a,c):
    with pytest.raises(ValueError):
        daily.target_result(None,None,a,c)


def test_saved_target_and_http_auth(console):
    m=setup(console.m);t=time.time()-20;ident=check(m,t)['id'];check(m,t+10)
    admin=console.session();viewer=console.session('viewer')
    form={'id':ident,'target':'99.9','coverage':'95','csrf':'ux-csrf'}
    assert console.request('POST','/availability-target',form,token=viewer)[0]==403
    assert console.request('POST','/availability-target',{**form,'csrf':'wrong'},token=admin)[0]==403
    assert console.request('POST','/availability-target',form,token=admin)[0] in (302,303)
    assert daily.saved_target(m,ident)['target']==99.9
    assert daily.report(m,ident,30)['target']['status']=='INDETERMINATE'
    url='/sensor-channels?'+urllib.parse.urlencode({'id':ident,'view':'availability','days':30})
    code,_,page=console.request('GET',url,token=viewer)
    assert code==200 and 'INDETERMINATE' in page and 'Day (UTC+8)' in page and 'historical SLA contract' in page
    assert 'Save current evaluation targets' not in page
    assert console.request('POST','/availability-target',{**form,'target':'','coverage':''},token=admin)[0] in (302,303)
    assert daily.saved_target(m,ident) is None
    assert any(r['action']=='availability_target_update' for r in m.db.recent_audit())


def test_reliability_only_completed_linked_episodes():
    rows=[row(10,'a'),row(20,'b','a','DOWN'),row(30,'c','b','DOWN'),row(40,'d','c'),row(50,'e','d','DOWN'),row(60,'f','e')]
    r=detail.reliability(rows,0,70)
    assert r['completed_failures']==2 and r['mttr_seconds']==15 and r['mtbf_seconds']==10
    r=detail.reliability(rows,25,70)
    assert r['completed_failures']==1 and r['mtbf_seconds'] is None
    r=detail.reliability(rows,0,70,[(31,32)])
    assert r['completed_failures']==1 and r['mttr_seconds']==10 and r['mtbf_seconds'] is None


def test_recovery_wait_uses_fresh_sample_and_preserves_events(console):
    m=setup(console.m);t=time.time()-120;key='service.port_state|a|tcp/25'
    w=m.alert_lifecycle.add_maintenance('deploy','admin',device='a',reason='planned',minutes=1,now=t,recovery_seconds=30)
    check(m,t+10,'closed');assert not m.alert_lifecycle.list(state='OPEN')
    check(m,t+65,'closed');assert not m.alert_lifecycle.list(state='OPEN')
    assert detail.recovery_wait(m,key,'a',t+65)['ready_after']==t+90
    m.alert_lifecycle.reconcile_sensor_conditions('a',now=t+95)
    assert not m.alert_lifecycle.list(state='OPEN')
    check(m,t+100,'closed')
    assert m.alert_lifecycle.list(state='OPEN')
    assert detail.recovery_wait(m,key,'a',t+100) is None
    assert w['recovery_seconds']==30


def test_recovery_binding_and_explicit_cancel(console):
    m=setup(console.m);t=time.time()-120;key='service.port_state|a|tcp/25'
    w=m.alert_lifecycle.add_maintenance('deploy','admin',device='a',minutes=1,now=t,recovery_seconds=100)
    check(m,t+70,'closed')
    assert detail.recovery_wait(m,key,'a',t+70)
    m.alert_lifecycle.cancel_maintenance(w['id'],'admin',now=t+75)
    assert detail.recovery_wait(m,key,'a',t+75) is None
    with pytest.raises(ValueError):
        m.alert_lifecycle.add_maintenance('global','admin',recovery_seconds=10)
    with pytest.raises(ValueError):
        m.alert_lifecycle.add_maintenance('bad','admin',device='a',recovery_seconds=3601)


def test_quick_window_ui_and_audit(console):
    m=setup(console.m);admin=console.session()
    form={'name':'quick','device':'a','reason':'routine','minutes':'60','quick_minutes':'5','recovery_seconds':'10','csrf':'ux-csrf'}
    assert console.request('POST','/maintenance-add',form,token=admin)[0] in (302,303)
    w=next(w for w in m.alert_lifecycle.maintenance() if w['name']=='quick')
    assert w['end_ts']-w['start_ts']==300 and w['created_by']=='tester' and w['reason']=='routine'
    code,_,page=console.request('GET','/alerts?view=maintenance',token=admin)
    assert code==200 and 'Recovery wait: 10 s' in page and 'routine' in page and '24 hours' in page


def test_corrupt_archive_refuses_report_and_retirement(console):
    m=setup(console.m);t=time.time()-20;ident=check(m,t)['id'];check(m,t+10)
    now=t+8*DAY;assert retire(m,now,limit=1)==1
    m.db.conn.execute('UPDATE history_daily SET stats_json=? WHERE kind=?',('[]',daily.KIND));m.db.conn.commit()
    with pytest.raises(ValueError,match='Invalid archived'):
        daily.report(m,ident,30,now=now)
    with pytest.raises(ValueError,match='Invalid archived'):
        retire(m,now)
    assert m.db.conn.execute('SELECT count(*) FROM sensor_channel_samples WHERE sensor_key=?',(ident,)).fetchone()[0]==1


def test_daily_csv_download_and_no_write(console):
    import csv
    import io
    m=setup(console.m);t=time.time()-20;ident=check(m,t)['id'];check(m,t+10)
    daily.save_target(m,ident,99.999,95,'admin')
    url='/sensor-channels?'+urllib.parse.urlencode({'id':ident,'view':'availability','days':30,'format':'csv'})
    before=m.db.conn.execute('SELECT COUNT(*) FROM history_daily').fetchone()[0]
    code,headers,text=console.request('GET',url,token=console.session('viewer'))
    assert code==200 and headers['Content-Type'].startswith('text/csv') and 'attachment' in headers['Content-Disposition']
    rows=list(csv.DictReader(io.StringIO(text)))
    assert len(rows)==31 and rows[-1]['evidence']=='period_total'
    assert rows[-1]['current_target_assessment']=='INDETERMINATE'
    assert rows[-1]['current_availability_target_pct']=='99.999'
    assert m.db.conn.execute('SELECT COUNT(*) FROM history_daily').fetchone()[0]==before


def test_archive_batch_budget_preserves_remaining_raw(console):
    m=setup(console.m);t=time.time()-20;ident=check(m,t)['id'];day=day_start(t)-20*DAY
    for i in range(6):
        seed(m,ident,day+i*DAY+10,f'a{i}');seed(m,ident,day+i*DAY+20,f'b{i}',f'a{i}')
    now=t+8*DAY
    assert retire(m,now)==8
    assert m.db.conn.execute('SELECT count(*) FROM sensor_channel_samples WHERE sensor_key=?',(ident,)).fetchone()[0]==5
    assert retire(m,now)==5 and retire(m,now)==0
    assert daily.report(m,ident,30,now=now)['seconds']['UP']==60


def test_recovery_wait_does_not_follow_changed_device(console):
    m=setup(console.m);t=time.time()-120;key='service.port_state|a|tcp/25'
    m.alert_lifecycle.add_maintenance('deploy','admin',device='a',minutes=1,now=t,recovery_seconds=100)
    check(m,t+70,'closed')
    assert detail.recovery_wait(m,key,'a',t+70)
    m.db.conn.execute('UPDATE devices SET updated=? WHERE name=?',(t+71,'a'));m.db.conn.commit()
    assert detail.recovery_wait(m,key,'a',t+72) is None
