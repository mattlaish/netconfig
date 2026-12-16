"""Durable daily local Site report schedules and retention."""
import csv
import io
import sqlite3
import time
from types import SimpleNamespace

import pytest

from netconfig import site_sla_schedule as s, site_sla_contracts as c
from netconfig import site_sla_export as export
from netconfig.history_rollup import day_start
from test_parity04_site_sla_contracts import console, _start, _save, _observations


def test_daily_schedule_exact_export_once_per_day_and_no_backfill(console):
    m,site,cfg,job,ident=_start(console)
    rid,_=_save(m,ident);_observations(site,cfg,job)
    now=time.time();midnight=day_start(now)+86400
    s.configure(m,'branch',2,'csv','tester',now=now)
    assert not s.run_due(m,now=now)
    assert s.status(m,'branch',now=now)['status']=='SCHEDULED'
    assert s.run_due(m,now=midnight+1)==[('branch','GENERATED')]
    before=s.status(m,'branch',now=midnight+1)
    assert before['report_start']==midnight-2*86400 and before['report_end']==midnight
    assert before['available']
    body,fmt=s.download(m,'branch',now=midnight+1)
    expected=c.history(m,'branch',before['report_start'],midnight,now=midnight+1)
    assert (body,fmt)==(export.render('branch',expected,format='csv')[0],'csv')
    assert any(x['revision']==rid for x in csv.DictReader(io.StringIO(body)))
    assert not s.run_due(m,now=midnight+30)
    assert not s.run_due(m,now=now)
    assert s.run_due(m,now=midnight+3*86400+1)==[('branch','GENERATED')]
    assert m.db.conn.execute("SELECT count(*) FROM audit WHERE action='site_sla_report_generated'").fetchone()[0]==2


def test_schedule_expiry_and_feature_disable(console):
    m,site,cfg,job,ident=_start(console)
    _save(m,ident);now=time.time();midnight=day_start(now)+86400
    s.configure(m,'branch',29,'html','tester',now=now)
    assert s.run_due(m,now=midnight+1)==[('branch','GENERATED')]
    expires=s.status(m,'branch',now=midnight+1)['expires_at']
    assert expires==midnight+86400
    assert not s.status(m,'branch',now=expires)['available']
    with pytest.raises(ValueError,match='No retained'):
        s.download(m,'branch',now=expires)
    m.settings['optional_availability_reports']=False
    assert not s.run_due(m,now=expires)
    row=m.db.conn.execute('SELECT status,content,digest FROM site_sla_report_schedules').fetchone()
    assert tuple(row)==('EXPIRED',None,None)


def test_schedule_failure_never_claims_success_and_tamper_refused(console,monkeypatch):
    m,site,cfg,job,ident=_start(console)
    _save(m,ident);now=time.time();midnight=day_start(now)+86400
    s.configure(m,'branch',1,'csv','tester',now=now)
    with monkeypatch.context() as patch:
        patch.setattr(export,'MAX_ROWS',1)
        assert s.run_due(m,now=midnight+1)==[('branch','FAILED')]
        assert not s.run_due(m,now=midnight+2)
        assert not s.status(m,'branch',now=midnight+2)['available']
    assert s.run_due(m,now=midnight+86401)==[('branch','GENERATED')]
    m.db.conn.execute("UPDATE site_sla_report_schedules SET content='corrupt'");m.db.conn.commit()
    with pytest.raises(ValueError,match='integrity'):
        s.download(m,'branch',now=midnight+86401)


def test_web_admin_csrf_and_read_only_download(console,monkeypatch):
    from netconfig import site_sla_contract_web as web
    m,site,cfg,job,ident=_start(console)
    _save(m,ident);now=time.time();midnight=day_start(now)+86400
    path='/site-sla-contracts';form=dict(site='branch',action='report_schedule_save',report_days='1',report_format='html',csrf='ux-csrf')
    assert console.request('POST',path,form,token=console.session('viewer'))[0]==403
    token=console.session()
    assert console.request('POST',path,{**form,'csrf':'bad'},token=token)[0]==403
    assert console.request('POST',path,{**form,'report_days':'30'},token=token)[0]==400
    assert console.request('POST',path,form,token=token)[0] in (302,303)
    assert s.run_due(m,now=midnight+1)==[('branch','GENERATED')]
    monkeypatch.setattr(s,'time',SimpleNamespace(time=lambda:midnight+1))
    url=path+'?site=branch&scheduled_export=1'
    assert console.request('GET',url,token=console.session('viewer'))[0]==403
    code,h,body=console.request('GET',url,token=token)
    assert code==200 and h['Content-Disposition']=='attachment; filename="site-sla-scheduled.html"'
    assert body==s.download(m,'branch',now=midnight+1)[0]
    assert console.request('GET',url+'&scheduled_export=1',token=token)[0]==400
    assert console.request('POST',path,dict(site='branch',action='report_schedule_remove',csrf='ux-csrf'),token=token)[0] in (302,303)
    assert console.request('GET',url,token=token)[0]==400


def test_rebuild_expires_export_but_preserves_schedule(tmp_path):
    from netconfig.manager import Manager
    from test_seven_day_retention import rebuild_tool
    home=tmp_path/'home';m=Manager(str(home))
    try:
        m,site,cfg,job,ident=_start(SimpleNamespace(m=m))
        _save(m,ident);now=time.time();midnight=day_start(now)+86400
        s.configure(m,'branch',29,'csv','tester',now=now)
        assert s.run_due(m,now=midnight+1)==[('branch','GENERATED')]
        assert s.status(m,'branch',now=midnight+1)['available']
    finally:
        m.close()
    source=home/'inventory.db';raw=source.read_bytes();dest=tmp_path/'rebuild.db'
    rebuild_tool().rebuild(source,dest,now=midnight+86400,reserve=0,require_idle=False)
    assert source.read_bytes()==raw
    with sqlite3.connect(dest) as db:
        assert db.execute('SELECT site,days,attempted_day,status,content,digest FROM site_sla_report_schedules').fetchone()==('branch',29,midnight,'EXPIRED',None,None)


def test_schema_migration_and_portable_ddl(tmp_path):
    from netconfig.db import Database
    from netconfig.postgres_core import postgres_schema_statements
    path=tmp_path/'legacy.db';db=Database(str(path));db.close()
    with sqlite3.connect(path) as conn:
        conn.execute('DROP TABLE site_sla_report_schedules')
    db=Database(str(path))
    try:
        assert db.conn.execute('SELECT COUNT(*) FROM site_sla_report_schedules').fetchone()[0]==0
    finally:
        db.close()
    assert 'CREATE TABLE IF NOT EXISTS site_sla_report_schedules' in '\n'.join(postgres_schema_statements())


def test_scheduler_loop_invokes_daily_run_and_persists_atomic_audit(console,monkeypatch):
    import threading
    from netconfig.history_maintenance import HistoryMaintenance
    m,site,cfg,job,ident=_start(console)
    _save(m,ident);now=time.time();midnight=day_start(now)+86400
    s.configure(m,'branch',1,'csv','tester',now=now)
    monkeypatch.setattr(s,'time',SimpleNamespace(time=lambda:midnight+1))
    m.db.conn.execute("CREATE TRIGGER reject_report BEFORE INSERT ON audit WHEN NEW.action='site_sla_report_generated' BEGIN SELECT RAISE(ABORT,'fixture'); END")
    m.db.conn.commit()
    with pytest.raises(sqlite3.IntegrityError):
        s.run_due(m)
    assert s.status(m,'branch')['status']=='SCHEDULED'
    m.db.conn.execute('DROP TRIGGER reject_report');m.db.conn.commit()
    stop=threading.Event()
    maintenance=HistoryMaintenance(m,stop)
    monkeypatch.setattr(maintenance,'run_once',lambda:{})
    actual=s.run_due
    def one_due(*args,**kwargs):
        result=actual(*args,**kwargs)
        stop.set()
        return result
    monkeypatch.setattr(s,'run_due',one_due)
    maintenance._loop()
    assert s.status(m,'branch')['status']=='GENERATED'
    assert s.download(m,'branch')[1]=='csv'
    assert m.db.conn.execute("SELECT COUNT(*) FROM audit WHERE action='site_sla_report_generated'").fetchone()[0]==1


def test_reconfigure_audit_failure_preserves_current_schedule(console):
    m,site,cfg,job,ident=_start(console)
    _save(m,ident);now=time.time();midnight=day_start(now)+86400
    s.configure(m,'branch',1,'csv','tester',now=now)
    assert s.run_due(m,now=midnight+1)==[('branch','GENERATED')]
    before=s.status(m,'branch',now=midnight+1)
    m.db.conn.execute("CREATE TRIGGER reject_schedule BEFORE INSERT ON audit WHEN NEW.action='site_sla_report_schedule_save' BEGIN SELECT RAISE(ABORT,'fixture'); END")
    m.db.conn.commit()
    with pytest.raises(sqlite3.IntegrityError):
        s.configure(m,'branch',2,'html','tester',now=midnight+1)
    assert s.status(m,'branch',now=midnight+1)==before

def test_shutdown_refuses_new_schedule_and_unpublished_result(console,monkeypatch):
    import threading
    from netconfig.history_maintenance import HistoryMaintenance
    m,site,cfg,job,ident=_start(console)
    _save(m,ident);now=time.time();midnight=day_start(now)+86400
    s.configure(m,'branch',1,'csv','tester',now=now)
    stop=threading.Event()
    stop.set()
    assert s.run_due(m,now=midnight+1,stop=stop)==[]
    assert s.status(m,'branch',now=midnight+1)['status']=='SCHEDULED'
    stop.clear()
    actual=export.render
    def render_then_stop(*a,**kw):
        result=actual(*a,**kw)
        stop.set()
        return result
    with monkeypatch.context() as patch:
        patch.setattr(export,'render',render_then_stop)
        assert s.run_due(m,now=midnight+1,stop=stop)==[]
    assert s.status(m,'branch',now=midnight+1)['status']=='SCHEDULED'
    assert m.db.conn.execute("SELECT COUNT(*) FROM audit WHERE action='site_sla_report_generated'").fetchone()[0]==0
    stop.clear()
    maintenance=HistoryMaintenance(m,stop)
    def interrupted_cycle():
        stop.set()
        return {}
    def forbidden(*a,**kw):
        raise AssertionError('No report work after shutdown observed')
    monkeypatch.setattr(maintenance,'run_once',interrupted_cycle)
    monkeypatch.setattr(s,'run_due',forbidden)
    maintenance._loop()
    assert 'site_sla_report_schedule' not in maintenance.status['errors']
