"""SLA-09: narrower weekly cadence using only existing local report authority."""
import sqlite3
import time
from datetime import datetime, timezone, timedelta
from types import SimpleNamespace

import pytest
from netconfig import site_sla_schedule as s, site_sla_export as export
from netconfig.history_rollup import day_start
from test_parity04_site_sla_contracts import console, _start, _save

DAY=86400
TPE=timezone(timedelta(hours=8))


def _day_of_week(t):
    return datetime.fromtimestamp(t,TPE).weekday()


def _configure_next(m, *, days=7, fmt='csv'):
    now=time.time(); tomorrow=day_start(now)+DAY
    s.configure(m,'branch',days,fmt,'tester',now=now,weekday=_day_of_week(tomorrow))
    return now,tomorrow


def test_weekly_exact_artifact_once_no_backfill(console):
    m,*_,ident=_start(console); _save(m,ident)
    now,first=_configure_next(m)
    assert s.status(m,'branch',now=now)['start_day']==first
    assert not s.run_due(m,now=now)
    assert s.run_due(m,now=first+1)==[('branch','GENERATED')]
    from netconfig import site_sla_contracts as c
    body,fmt=s.download(m,'branch',now=first+1)
    assert (body,fmt)==(export.render('branch',c.history(m,'branch',first-7*DAY,first,now=first+1),format='csv')[0],'csv')
    assert not s.run_due(m,now=first+2)
    assert not s.run_due(m,now=first+DAY+1)
    # Miss a whole selected day: do not catch up on the next day.
    assert not s.run_due(m,now=first+8*DAY+1)
    assert s.run_due(m,now=first+14*DAY+1)==[('branch','GENERATED')]
    assert s.status(m,'branch',now=first+14*DAY+1)['report_end']==first+14*DAY
    assert not s.run_due(m,now=first+7*DAY+1)
    assert m.db.conn.execute("SELECT COUNT(*) FROM audit WHERE action='site_sla_report_generated'").fetchone()[0]==2


def test_weekly_today_is_prospective_and_legacy_form_cannot_expand(console):
    m,*_,ident=_start(console); _save(m,ident)
    now=time.time(); today=day_start(now); weekday=_day_of_week(now)
    s.configure(m,'branch',1,'html','tester',now=now,weekday=weekday)
    before=s.status(m,'branch',now=now)
    assert before['start_day']==today+7*DAY
    with pytest.raises(ValueError,match='choose its cadence explicitly'):
        s.configure(m,'branch',1,'html','tester',now=now)
    assert s.status(m,'branch',now=now)==before
    assert not s.run_due(m,now=today+DAY+1)
    assert s.run_due(m,now=today+7*DAY+1)==[('branch','GENERATED')]
    s.configure(m,'branch',1,'html','tester',now=today+7*DAY+1,weekday=s.DAILY)
    assert s.status(m,'branch',now=today+7*DAY+1)['start_day']==today+8*DAY
    assert not s.run_due(m,now=today+7*DAY+2)


def test_weekly_expiration_not_extended_until_next_run(console):
    m,*_,ident=_start(console); _save(m,ident)
    _,first=_configure_next(m,days=29,fmt='html')
    assert s.run_due(m,now=first+1)==[('branch','GENERATED')]
    assert s.status(m,'branch',now=first+1)['expires_at']==first+DAY
    with pytest.raises(ValueError,match='No retained'):
        s.download(m,'branch',now=first+DAY)
    assert not s.run_due(m,now=first+DAY)
    row=m.db.conn.execute('SELECT status,content,digest FROM site_sla_report_schedules').fetchone()
    assert tuple(row)==('EXPIRED',None,None)
    assert not s.run_due(m,now=first+2*DAY)
    assert s.run_due(m,now=first+7*DAY+1)==[('branch','GENERATED')]


def test_non_due_weekly_rows_do_not_consume_daily_tick_budget(console):
    m,*_,ident=_start(console); _save(m,ident)
    now=time.time(); tomorrow=day_start(now)+DAY
    s.configure(m,'branch',1,'csv','tester',now=now)
    # Synthetic non-due entries sort ahead of the genuine scheduled Site.
    for name in ('a','aa'):
        m.db.conn.execute('INSERT INTO site_sla_report_schedules(site,days,format,actor,start_day,status,weekday) VALUES(?,?,?,?,?,?,?)',
            (name,1,'csv','tester',tomorrow-DAY,'SCHEDULED',(_day_of_week(tomorrow)+1)%7))
    m.db.conn.commit()
    assert s.run_due(m,now=tomorrow+1)==[('branch','GENERATED')]
    assert m.db.conn.execute("SELECT COUNT(*) FROM site_sla_report_schedules WHERE site IN ('a','aa') AND attempted_day IS NULL").fetchone()[0]==2


def test_weekly_web_requires_admin_csrf_and_explicit_cadence(console):
    m,*_,ident=_start(console); _save(m,ident)
    path='/site-sla-contracts';token=console.session()
    form=dict(site='branch',action='report_schedule_save',report_days='7',report_format='csv',csrf='ux-csrf',report_weekday='0')
    assert console.request('POST',path,form,token=console.session('viewer'))[0]==403
    assert console.request('POST',path,{**form,'csrf':'bad'},token=token)[0]==403
    assert console.request('POST',path,{**form,'report_weekday':'7'},token=token)[0]==400
    assert console.request('POST',path,form,token=token)[0] in (302,303)
    assert s.status(m,'branch')['weekday']==0
    code,_,body=console.request('GET',path+'?site=branch',token=token)
    assert code==200 and 'Weekly — Monday' in body and 'value="0" selected' in body
    legacy={k:v for k,v in form.items() if k!='report_weekday'}
    assert console.request('POST',path,legacy,token=token)[0]==400
    assert s.status(m,'branch')['weekday']==0
    assert console.request('POST',path,{**form,'report_weekday':'-1'},token=token)[0] in (302,303)
    assert s.status(m,'branch')['weekday']==s.DAILY


def test_legacy_schedule_column_migration_preserves_daily_and_attempt(tmp_path):
    from netconfig.db import Database
    path=tmp_path/'old.db'; db=Database(str(path)); db.close()
    with sqlite3.connect(path) as conn:
        conn.execute('DROP TABLE site_sla_report_schedules')
        conn.execute('CREATE TABLE site_sla_report_schedules(site TEXT PRIMARY KEY,days INTEGER NOT NULL,format TEXT NOT NULL,actor TEXT NOT NULL,start_day REAL NOT NULL,attempted_day REAL,status TEXT NOT NULL,generated_at REAL,report_start REAL,report_end REAL,expires_at REAL,content TEXT,digest TEXT)')
        conn.execute("INSERT INTO site_sla_report_schedules(site,days,format,actor,start_day,attempted_day,status) VALUES('branch',7,'csv','tester',100,200,'FAILED')")
    db=Database(str(path))
    try:
        row=db.conn.execute('SELECT days,start_day,attempted_day,status,weekday FROM site_sla_report_schedules').fetchone()
        assert tuple(row)==(7,100,200,'FAILED',s.DAILY)
        with pytest.raises(sqlite3.IntegrityError):
            db.conn.execute('UPDATE site_sla_report_schedules SET weekday=1.5')
    finally:
        db.close()


def test_weekday_boundary_and_invalid_inputs(console):
    m,*_,ident=_start(console); _save(m,ident)
    # Local midnight Sunday → Monday despite UTC date still being Sunday.
    monday=datetime(2026,12,14,0,0,tzinfo=TPE).timestamp()
    assert s._weekday(day_start(monday-1))==6
    assert s._weekday(day_start(monday))==0
    for v in (True,False,7,-2,1.5,'0'):
        with pytest.raises(ValueError,match='weekday'):
            s.configure(m,'branch',7,'csv','tester',weekday=v)
    assert s.status(m,'branch') is None
