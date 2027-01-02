"""Real retention and cross-day reliability fragment contract."""
import csv
import io
import json
import time
import pytest
from test_web_ux import console
from test_parity04_daily_availability_recovery import setup,check,seed,retire,DAY,day_start
from test_parity04_availability_cadence import row
from netconfig import availability_continuity as c, availability_daily as daily
from netconfig.manager import Manager


def test_compression_matches_detail():
    from netconfig import availability_reports as detail
    rows=[row(10,'a'),row(20,'b','a','DOWN'),row(30,'c','b','DOWN'),row(40,'d','c'),row(50,'e','d','DOWN'),row(60,'f','e')]
    runs=c.build(rows,0,70,[])
    r=c.summarize([{'day':0,'end':70,'reliability_fragments':runs}],0,70)
    expected=detail.reliability(rows,0,70)
    for k in ('completed_failures','completed_operating_intervals','mttr_seconds','mtbf_seconds'):
        assert r[k]==expected[k]


def test_cross_midnight_and_archive_restart(tmp_path):
    path=str(tmp_path/'instance'); m=setup(Manager(path));t=time.time()-20;ident=check(m,t)['id'];d=day_start(t)-9*DAY
    samples=[(d+DAY-30,'a','','UP'),(d+DAY-20,'b','a','DOWN'),(d+DAY-10,'c','b','DOWN'),(d+DAY+10,'d','c','UP'),(d+DAY+20,'e','d','DOWN'),(d+DAY+30,'f','e','UP')]
    for stamp,sid,prev,state in samples:
        seed(m,ident,stamp,sid,prev,state)
    now=d+9*DAY+100
    try:
        assert retire(m,now,limit=1)==1
        while retire(m,now):
            pass
        assert daily._saved(m.db.conn,ident,d)['reliability_fragments']
        assert daily._saved(m.db.conn,ident,d+DAY)['reliability_fragments']
        r=daily.report(m,ident,30,now=now)['reliability']
        assert r['completed_failures']==2 and r['mttr_seconds']==20
        assert r['completed_operating_intervals']==1 and r['mtbf_seconds']==10
    finally:
        m.close()
    m=Manager(path)
    try:
        m.settings['optional_availability_reports']=True
        report=daily.report(m,ident,30,now=now)
        assert report['reliability']==r
        total=list(csv.DictReader(io.StringIO(daily.csv_report(report))))[-1]
        assert total['completed_failures']=='2' and float(total['mttr_seconds'])==20
    finally:
        m.close()


def test_missing_legacy_day_does_not_stitch():
    rows=[row(10,'a'),row(20,'b','a','DOWN'),row(40,'c','b')]
    first=c.build(rows,0,25,[]);last=c.build(rows,35,50,[])
    r=c.summarize([{'day':0,'end':25,'reliability_fragments':first},{'day':25,'end':35},{'day':35,'end':50,'reliability_fragments':last}],0,50)
    assert r['completed_failures']==0 and r['missing_fragment_days']==1


def test_pause_crossing_midnight_invalidates_repair():
    rows=[row(10,'a'),row(20,'b','a','DOWN'),row(40,'c','b')]
    first=c.build(rows,0,30,[]);last=c.build(rows,30,50,[(25,29)])
    r=c.summarize([{'day':0,'end':30,'reliability_fragments':first},{'day':30,'end':50,'reliability_fragments':last}],0,50)
    assert r['completed_failures']==0


def test_budget_refusal_and_malformed_archive(monkeypatch):
    rows=[row(10,'a'),row(20,'b','a','DOWN'),row(30,'c','b')]
    monkeypatch.setattr(c,'MAX_RUNS',1)
    assert c.build(rows,0,40,[]) is None
    with pytest.raises(ValueError):
        c.validate([[[10,'x'*64,'UP'],[20,'a'*64,'DOWN']]],0,40)


def test_identity_mismatch_at_day_boundary():
    rows=[row(10,'a'),row(20,'b','a','DOWN'),row(40,'c','b')]
    first=c.build(rows,0,30,[]);last=c.build(rows,30,50,[])
    last[0][0][1]='0'*64
    r=c.summarize([{'day':0,'end':30,'reliability_fragments':first},{'day':30,'end':50,'reliability_fragments':last}],0,50)
    assert r['completed_failures']==0


def test_legacy_daily_archive_preserved_and_ui(console):
    m=setup(console.m);t=time.time()-20;ident=check(m,t)['id'];d=day_start(t)-8*DAY
    seed(m,ident,d+10,'a');seed(m,ident,d+20,'b','a')
    while retire(m,t):
        pass
    old=daily._saved(m.db.conn,ident,d);old.pop('reliability_fragments')
    m.db.conn.execute('UPDATE history_daily SET stats_json=? WHERE kind=? AND series_key=? AND day=?',(json.dumps(old),daily.KIND,ident,d));m.db.conn.commit()
    assert daily.report(m,ident,30,now=t)['reliability']['missing_fragment_days']>0
    code,_,page=console.request('GET','/sensor-channels?id='+ident+'&view=availability&days=30',token=console.session('viewer'))
    assert code==200 and 'Period reliability estimates' in page and 'Missing reliability fragment days' in page


def test_queued_notification_maintenance_hold_no_attempt(console,monkeypatch):
    from netconfig import operational_alerts as oa
    m=console.m;m.settings['operational_notifications_enabled']=True
    m.inv.upsert(name='sw1',host='192.0.2.1',platform='generic')
    calls=[]
    monkeypatch.setattr(oa.mailer,'resolve_auth',lambda _:calls.append('auth') or (None,None))
    monkeypatch.setattr(oa.mailer,'send_mail',lambda *a,**k:calls.append('send') or (True,''))
    m.events.record(source_type='syslog',device='sw1',event_type='AUTH_FAILURE',severity='WARNING',message='test',now=100)
    w=m.alert_lifecycle.add_maintenance('planned','admin',device='sw1',minutes=5,now=101)
    held=m.alert_lifecycle.process_notifications(now=102)[0]
    assert held['state']=='PENDING' and held['attempts']==0 and held['last_attempt_ts'] is None
    assert held['next_attempt_ts']==162 and not calls and 'Maintenance window' in held['last_error']
    m.alert_lifecycle.cancel_maintenance(w['id'],'admin',now=103)
    assert not m.alert_lifecycle.process_notifications(now=161)
    sent=m.alert_lifecycle.process_notifications(now=162)[0]
    assert sent['state']=='SENT' and sent['attempts']==1 and calls==['auth','send']


def test_retry_hold_preserves_transport_failure(console,monkeypatch):
    from netconfig import operational_alerts as oa
    m=console.m;m.settings.update(operational_notifications_enabled=True,operational_notification_backoff_base_seconds=10)
    m.inv.upsert(name='sw1',host='192.0.2.1',platform='generic')
    monkeypatch.setattr(oa.mailer,'resolve_auth',lambda _:(None,None))
    monkeypatch.setattr(oa.mailer,'send_mail',lambda *a,**k:(False,'prior transport failure'))
    m.events.record(source_type='syslog',device='sw1',event_type='AUTH_FAILURE',severity='WARNING',message='test',now=100)
    retry=m.alert_lifecycle.process_notifications(now=100)[0]
    m.alert_lifecycle.add_maintenance('planned','admin',device='sw1',minutes=5,now=101)
    held=m.alert_lifecycle.process_notifications(now=110)[0]
    assert held['state']=='RETRY' and held['attempts']==1 and held['last_attempt_ts']==retry['last_attempt_ts']
    assert held['last_error']=='prior transport failure' and held['next_attempt_ts']==170


def test_group_availability_current_scope_and_drilldown(console,monkeypatch):
    m=setup(console.m);t=time.time()-20;ident=check(m,t)['id'];check(m,t+10)
    m.inv.upsert(name='empty',host='192.0.2.2',platform='generic')
    m.inv.add_group('Test & Group');m.inv.set_group_members('Test & Group',['a','empty'])
    result=daily.group_report(m,'Test & Group',1,now=t+15)
    own=daily.report(m,ident,1,now=t+15)
    assert result['seconds']==own['seconds'] and result['availability']==own['availability']
    assert result['member_count']==2 and result['excluded_members']==1
    viewer=console.session('viewer')
    code,_,body=console.request('GET','/groups',token=viewer)
    assert code==200 and 'Availability overview' in body
    code,_,body=console.request('GET','/groups?availability_group=Test%20%26%20Group&days=1',token=viewer)
    assert code==200 and 'Not represented: 1' in body and ident in body and 'not wall-clock' in body
    monkeypatch.setattr(daily,'MAX_GROUP_DETAIL_ROWS',1)
    with pytest.raises(ValueError,match='detail budget'):
        daily.group_report(m,'Test & Group',1,now=t+15)
    monkeypatch.setattr(daily,'MAX_GROUP_SENSORS',0)
    with pytest.raises(ValueError,match='Sensor budget'):
        daily.group_report(m,'Test & Group',1,now=t+15)


def test_over_seven_day_episode_stitches_archive_to_live(console):
    m=setup(console.m);t=time.time()-20;ident=check(m,t)['id'];d=day_start(t)-12*DAY
    # Synthetic observations with an admitted one-day cadence; no network I/O.
    binding=__import__('netconfig.availability_reports',fromlist=['_binding'])._binding('a',m.inv.get('a')['host'],m.inv.get('a')['created'])
    for i in range(11):
        sid='long-'+str(i);stamp=d+i*DAY+10
        value=row(stamp,sid,'long-'+str(i-1) if i else '', 'DOWN' if 1<=i<=9 else 'UP',gap=3*DAY,binding=binding)
        payload=json.loads(value['payload']);payload['values']={'latency_ms':1}
        m.db.conn.execute('INSERT INTO sensor_channel_samples(sample_id,sensor_key,schema_key,device,sensor_type,resource,observed_at,status,payload) VALUES(?,?,?,?,?,?,?,?,?)', (sid,ident,'schema','a','service.port_state','tcp/25',stamp,'OK',json.dumps(payload)))
    m.db.conn.commit()
    for _ in range(20):
        if not retire(m,t):
            break
    else:
        pytest.fail('retention did not converge')
    assert daily._saved(m.db.conn,ident,d+DAY) is not None
    assert m.db.conn.execute('SELECT 1 FROM sensor_channel_samples WHERE sample_id=?',('long-10',)).fetchone()
    r=daily.report(m,ident,30,now=t)['reliability']
    assert r['completed_failures']==1 and r['mttr_seconds']==9*DAY


def test_offline_rebuild_preserves_fragments(tmp_path):
    from test_seven_day_retention import rebuild_tool
    import sqlite3
    path=str(tmp_path/'instance');m=setup(Manager(path));t=time.time()-20;ident=check(m,t)['id'];d=day_start(t)-9*DAY
    for stamp,sid,prev,state in [(d+DAY-20,'a','','UP'),(d+DAY-10,'b','a','DOWN'),(d+DAY+10,'c','b','UP')]:
        seed(m,ident,stamp,sid,prev,state)
    m.close();source=tmp_path/'instance'/'inventory.db';before=source.read_bytes();dest=tmp_path/'compact.db'
    rebuild_tool().rebuild(source,dest,now=t,reserve=0,require_idle=False)
    assert source.read_bytes()==before
    conn=sqlite3.connect(dest)
    try:
        days=[{'day':day,'end':day+DAY,**daily._saved(conn,ident,day)} for day in (d,d+DAY)]
        assert c.summarize(days,d,d+2*DAY)['mttr_seconds']==20
    finally:
        conn.close()
