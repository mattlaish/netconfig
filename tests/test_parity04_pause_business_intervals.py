"""Actual local persistence, report and notification-hold integration."""
import json
import re
import time
from datetime import datetime, timedelta, timezone
import pytest
from netconfig import availability_daily as daily, availability_windows as w
from netconfig import notification_pauses as p
from netconfig import operational_alerts as oa
from netconfig.manager import Manager
from test_web_ux import console
from test_parity04_daily_availability_recovery import setup, check, seed, retire, DAY, day_start
from test_parity02_sensor_dependencies import fleet, setrule, port


def test_business_hours_and_gaps():
    day=datetime(2026,12,7,tzinfo=w.ZONE).timestamp()
    intervals=[[day,day+9*3600,'UNKNOWN'],[day+9*3600,day+10*3600,'UP'],[day+10*3600,day+11*3600,'DOWN'],[day+11*3600,day+12*3600,'PAUSED'],[day+12*3600,day+DAY,'UNKNOWN']]
    row={'day':day,'end':day+DAY,'seconds':{'UP':3600,'DOWN':3600,'PAUSED':3600,'UNKNOWN':21*3600},'state_intervals':intervals}
    legacy={'day':day+DAY,'end':day+2*DAY,'seconds':dict(row['seconds'])}
    r=w.business_report({'daily':[row,legacy]},'09:00','12:00')
    assert r['seconds']=={'UP':3600,'DOWN':3600,'PAUSED':3600,'UNKNOWN':10800}
    assert r['availability']==50 and r['coverage']==40 and r['missing_interval_days']==1
    with pytest.raises(ValueError):
        w.business_report({'daily':[row]},'17:00','09:00')
    with pytest.raises(ValueError):
        w.business_report({'daily':[row]},'09:0x','17:00')
    row['state_intervals'][1][2]='DOWN'
    with pytest.raises(ValueError):
        w.business_report({'daily':[row]},'09:00','17:00')


def test_archived_down_intervals_and_restart(tmp_path):
    path=str(tmp_path/'instance');m=setup(Manager(path));t=time.time()-20;ident=check(m,t)['id'];day=day_start(t)-9*DAY
    seed(m,ident,day+DAY-10,'a',state='DOWN');seed(m,ident,day+DAY+10,'b','a','DOWN');seed(m,ident,day+DAY+20,'c','b','DOWN')
    now=day+9*DAY+100
    try:
        while retire(m,now):
            pass
        r=daily.report(m,ident,30,now=now)
        result=w.down_intervals(r)
        assert {'start':day+DAY-10,'end':day+DAY+20,'seconds':30,'incomplete':True} in result['intervals']
        assert daily._saved(m.db.conn,ident,day)['state_intervals']
    finally:
        m.close()
    m=Manager(path)
    try:
        m.settings['optional_availability_reports']=True
        assert w.down_intervals(daily.report(m,ident,30,now=now))==result
    finally:
        m.close()


def test_legacy_and_budget_not_reinterpreted(monkeypatch):
    monkeypatch.setattr(w,'MAX_INTERVALS',1)
    assert w.freeze([{'start':0,'end':1,'state':'UP'},{'start':1,'end':2,'state':'DOWN'}],0,2,{'UP':1,'DOWN':1,'UNKNOWN':0,'PAUSED':0}) is None
    assert w.down_intervals({'daily':[{'day':0,'end':2,'seconds':{'UP':0,'DOWN':2,'UNKNOWN':0,'PAUSED':0}}]})=={'intervals':[],'missing_interval_days':1}


def test_notification_hold_real_queue_and_resume(console,monkeypatch):
    m=setup(console.m);m.settings['operational_notifications_enabled']=True
    t=time.time(); item=check(m,t-1); key='sensor:service.port_state|a|tcp/25'
    approved=p.preview(m,'sensor',item['id']);batch=p.pause(m,approved,5,'change', 'admin',now=t)
    check(m,t+1,'closed');alert=m.db.active_operational_alert_for_correlation(key)
    assert alert and m.channels.get(item['id'])['status']=='CRITICAL'
    calls=[];monkeypatch.setattr(oa.mailer,'resolve_auth',lambda _:calls.append('auth') or (None,None))
    monkeypatch.setattr(oa.mailer,'send_mail',lambda *a,**k:calls.append('send') or (True,''))
    held=m.alert_lifecycle.process_notifications(now=t+2)
    assert held and held[0]['attempts']==0 and held[0]['state']=='PENDING' and not calls
    assert 'Notification-only' in held[0]['last_error']
    assert p.active(m,key,'a',t+2)['batch']==batch
    p.resume(m,batch,'admin',now=t+3)
    assert not p.active(m,key,'a',t+4)
    sent=m.alert_lifecycle.process_notifications(now=t+62)
    assert sent[0]['state']=='SENT' and sent[0]['attempts']==1 and calls==['auth','send']
    assert p.history(m,'sensor',item['id'])[0]['cancelled_by']=='admin'


def test_pause_snapshot_drift_expiry_and_restart(tmp_path):
    path=str(tmp_path/'instance');m=setup(Manager(path));t=time.time();check(m,t-1);key='sensor:service.port_state|a|tcp/25'
    try:
        m.inv.add_group('g');m.inv.set_group_members('g',['a']);old=p.preview(m,'group','g')
        check(m,t-1,target='tcp/26')
        with pytest.raises(ValueError,match='Scope changed'):
            p.pause(m,old,60,'reason','admin',now=t)
        reviewed=p.preview(m,'group','g');batch=p.pause(m,reviewed,60,'reason','admin',now=t)
        assert len(reviewed['members'])==2
    finally:
        m.close()
    m=Manager(path)
    try:
        assert p.active(m,key,'a',t+10)['batch']==batch
        assert p.active(m,'sensor:service.port_state|a|tcp/27','a',t+10) is None
        assert p.active(m,key,'a',t+3600) is None
        assert p.history(m,'group','g')[0]['members']==2
        m.db.conn.execute('UPDATE devices SET availability_epoch=? WHERE name=?',(str(t+20)+':new','a'));m.db.conn.commit()
        assert p.active(m,key,'a',t+30) is None
    finally:
        m.close()


def test_pause_web_permissions_and_csrf(console):
    m=setup(console.m);item=check(m,time.time()-1);target=item['id'];url='/notification-pause?scope=sensor&target='+target
    viewer=console.session('viewer');admin=console.session('admin')
    code,_,page=console.request('GET',url,token=viewer);assert code==200 and 'Pause reviewed notifications' not in page
    form={'scope':'sensor','target':target,'action':'pause','minutes':5,'reason':'test','csrf':'ux-csrf'}
    assert console.request('POST','/notification-pause',form,token=viewer)[0]==403
    code,_,page=console.request('GET',url,token=admin);assert code==200 and 'Exact current eligible members' in page
    form['token']=re.search(r'name=token value="([^"]+)"',page)[1]
    invalid=dict(form,csrf='invalid');assert console.request('POST','/notification-pause',invalid,token=admin)[0]==403
    assert console.request('POST','/notification-pause',form,token=admin)[0]==303
    code,_,page=console.request('GET',url,token=admin);assert code==200 and 'Resume batch' in page
    batch=p.history(m,'sensor',target)[0]['batch']
    assert console.request('POST','/notification-pause',dict(form,action='resume',batch=batch),token=admin)[0]==303
    assert p.history(m,'sensor',target)[0]['cancelled_ts'] is not None


def test_dependency_phase_audit(console):
    m,ids=fleet(console);rule=setrule(m,ids,masters=('a',))
    port(m,'a','closed');port(m,'c','closed');port(m,'a','open');port(m,'c','closed')
    events=[json.loads(r['detail']) for r in m.db.conn.execute("SELECT detail FROM audit WHERE action='sensor_dependency_phase' AND target=? ORDER BY id",(ids['c'],)).fetchall()]
    assert events[0]['from']=='CLEAR' and events[0]['to']=='BLOCKED' and events[0]['revision']==rule['revision']
    assert any(x['to']=='WAIT' for x in events)
    code,_,page=console.request('GET','/dependencies',token=console.session('viewer'))
    assert code==200 and 'Observed dependency phase transitions' in page and rule['revision'] in page


def test_daily_web_business_and_outage(console):
    m=setup(console.m);ident=check(m,time.time()-10)['id'];check(m,time.time()-1,'closed')
    code,_,page=console.request('GET','/sensor-channels?id='+ident+'&view=availability&days=30',token=console.session('viewer'))
    assert code==200 and 'Business hours (Monday–Friday, UTC+8)' in page and 'Long-period observed Down intervals' in page


def test_sqlite_upgrade_and_postgres_ddl(tmp_path):
    from netconfig.db import Database
    from netconfig.postgres_core import postgres_schema_statements
    import sqlite3
    path=str(tmp_path/'legacy.db');db=Database(path);db.close()
    with sqlite3.connect(path) as conn:
        conn.execute('DROP TABLE monitor_notification_pauses')
    db=Database(path)
    try:
        assert db.conn.execute('SELECT COUNT(*) AS n FROM monitor_notification_pauses').fetchone()['n']==0
    finally:
        db.close()
    sql='\n'.join(postgres_schema_statements())
    assert 'CREATE TABLE IF NOT EXISTS monitor_notification_pauses' in sql
    assert 'idx_notification_pause_sensor' in sql


def test_wrong_scope_resume_refused(console):
    m=setup(console.m);item=check(m,time.time()-1);now=time.time()
    batch=p.pause(m,p.preview(m,'device','a'),5,'planned','admin',now=now)
    with pytest.raises(ValueError):
        p.resume(m,batch,'admin',now=now+1,scope='sensor',target=item['id'])
    assert p.active(m,'sensor:service.port_state|a|tcp/25','a',now+2)['batch']==batch
    p.resume(m,batch,'admin',now=now+3,scope='device',target='a')
    assert not p.active(m,'sensor:service.port_state|a|tcp/25','a',now+4)
