"""ADP-10 fixed-query SQL Server health checks; no live database connection."""
import sys
import time
from types import SimpleNamespace
import pytest
from netconfig import sql_health_adapter as sql, monitor, monitor_worker, monitor_schedule
from netconfig import service_channels as svc, stop_checks as stop, notification_pauses as notify
from netconfig import availability_reports as sla, availability_policy_time as policy, service_cadence
from netconfig import operational_alerts as oa
from test_web_ux import console, _device

KIND="application.sql_health"
TARGET=sql.TARGET
KEY="sensor:application.sql_health|sql-test|sql/health"
DSN="NC_HEALTH_TEST"


@pytest.fixture(autouse=True)
def operator_binding(monkeypatch):
    monkeypatch.setenv("NETCONFIG_SQL_HEALTH_BINDINGS", '{"NC_HEALTH_TEST":"192.0.2.7"}')


def setup(m):
    m.settings.update(optional_availability_reports=True, optional_policy_inheritance=True,
                      monitor_poll_interval=60, operational_notifications_enabled=True)
    _device(m,"sql-test","192.0.2.7",device_type="system",monitor_ports="sql-health="+DSN)
    m.db.conn.execute("UPDATE devices SET created=?,updated=? WHERE name='sql-test'",(time.time()-3600,time.time()-3600))
    m.db.conn.commit()
    return m


def job():
    return {"kind":"sql_health","target":TARGET,"host":"192.0.2.7","expected":DSN}


def result(status="normal",t=None):
    row={"kind":"sql_health","target":TARGET,"status":status,"value":None if status=="unknown" else 20.0,"detail":""}
    if t is not None:
        row["observed_at"]=t
    return row


def record(m,status="normal",t=None):
    monitor.persist_results(m,m.inv.get("sql-test"),[result(status,t)])
    return m.channels.for_device("sql-test",KIND,TARGET)


def test_explicit_configuration_and_no_site_dispatch():
    dev={"host":"192.0.2.7","name":"sql-test","device_type":"system","monitor_ports":"tcp/25,sql-health="+DSN}
    assert monitor.saved_check_targets(dev)=={("port","tcp/25"):None,("sql_health",TARGET):DSN}
    assert [j["kind"] for j in monitor_schedule.jobs_for(dev)]==["port","sql_health"]
    assert [j["kind"] for j in monitor_schedule.jobs_for(dev,central=False)]==["port"]
    for bad in ("sql-health=prod","sql-health=NC_HEALTH_X;UID=admin","sql-health=NC_HEALTH_X sql-health=NC_HEALTH_Y","sql-health="):
        with pytest.raises(ValueError):
            sql.configured(dict(dev,monitor_ports=bad),strict=True)
    with pytest.raises(ValueError):
        monitor_worker.collect(dict(job(),_r8_collector_site="fixture"))


def fixture(monkeypatch,rows,*,label="is_abnormal",fail=None):
    calls=[]
    class Cursor:
        description=[(label,)]
        def execute(self,query):
            calls.append(query)
            if fail=="execute":
                raise RuntimeError("SECRET diagnostic")
        def fetchone(self):
            return next(self.rows,None)
        def close(self):
            calls.append("cursor-close")
    class Conn:
        timeout=None
        def getinfo(self,key):
            assert key==17
            return "Other DBMS" if fail=="dbms" else "Microsoft SQL Server"
        def cursor(self):
            c=Cursor();c.rows=iter(rows);return c
        def rollback(self):
            calls.append("rollback")
            if fail=="rollback":
                raise RuntimeError("SECRET diagnostic")
        def close(self):
            calls.append("close")
    def connect(spec,**kwargs):
        calls.append((spec,kwargs))
        if fail=="connect":
            raise RuntimeError("SECRET diagnostic")
        return Conn()
    monkeypatch.setitem(sys.modules,"pyodbc",SimpleNamespace(connect=connect,SQL_DBMS_NAME=17))
    return calls


@pytest.mark.parametrize("flag,status",[(0,"normal"),(1,"abnormal"),(True,"abnormal")])
def test_fixed_read_only_query(monkeypatch,flag,status):
    calls=fixture(monkeypatch,[(flag,)])
    row=monitor_worker.collect(job())[0]
    assert row["status"]==status
    assert sql.validate(row,DSN)["is_abnormal"]==bool(flag)
    spec,kwargs=calls[0]
    assert spec=="DSN="+DSN+";Encrypt=yes;TrustServerCertificate=no;ApplicationIntent=ReadOnly;"
    assert kwargs=={"timeout":3,"autocommit":False,"attrs_before":{101:1}}
    assert calls[1:]==[sql.QUERY,"cursor-close","rollback","close"]


@pytest.mark.parametrize("rows,label,fail",[
    ([],"is_abnormal",None), ([(0,),(1,)],"is_abnormal",None),
    ([(None,)],"is_abnormal",None), ([("0",)],"is_abnormal",None),
    ([(2,)],"is_abnormal",None), ([(0,)],"other",None),
    ([(0,)],"is_abnormal","connect"), ([(0,)],"is_abnormal","execute"),
    ([(0,)],"is_abnormal","rollback"), ([(0,)],"is_abnormal","dbms")])
def test_unknown_not_guessed(monkeypatch,rows,label,fail):
    fixture(monkeypatch,rows,label=label,fail=fail)
    assert _classified_unknown(monitor_worker.collect(job())[0],sql.unknown())


def test_canonical_channels_history_alert_recovery(console):
    m=setup(console.m);t=time.time()-50
    item=record(m,"normal",t)
    assert item["values"]["availability"]=="up"
    assert item["values"]["is_abnormal"] is False and item["values"]["latency_ms"]==20
    record(m,"abnormal",t+10);record(m,"abnormal",t+20)
    assert svc.current(m,"sql-test",KIND,TARGET)["state"]=="down"
    assert m.db.active_operational_alert_for_correlation(KEY)
    assert sla.report(m,item["id"],t,t+20,now=t+20)["seconds"]["DOWN"]==10
    record(m,"normal",t+30)
    assert svc.current(m,"sql-test",KIND,TARGET)["state"]=="up"
    assert not m.db.active_operational_alert_for_correlation(KEY)


def test_stop_cadence_and_independent_wait(console):
    m=setup(console.m);t=time.time()-40;item=record(m,"normal",t)
    service_cadence.apply(m,service_cadence.preview(m,item["id"],120),"admin")
    assert service_cadence.effective_target(m,"sql-test","sql_health",TARGET)["seconds"]==120
    jobs={j["key"]:j for j in stop.saved_jobs(m,m.inv.get("sql-test"))}
    key=next(iter(jobs))
    batch=stop.scoped_pause(m,stop.scoped_preview(m,"sensor",item["id"]),5,"fixture","admin",now=t+1)
    assert svc.current(m,"sql-test",KIND,TARGET,now=t+2)["state"]=="paused"
    a=policy.capture(m,jobs,{key},None,now=t+2,monotonic=100)
    b=policy.capture(m,jobs,{key},a,now=t+12,monotonic=110)
    assert (item["id"],"STOP_CHECK") in b[2]
    stop.scoped_resume(m,"sensor",item["id"],batch,"admin",now=t+13)
    assert svc.current(m,"sql-test",KIND,TARGET,now=t+14)["state"]=="unknown"
    a=policy.capture(m,jobs,set(),b,now=t+14,monotonic=112)
    b=policy.capture(m,jobs,set(),a,now=t+24,monotonic=122)
    assert (item["id"],"STOP_RECOVERY_WAIT") in b[2]
    record(m,"normal",t+25)
    assert svc.current(m,"sql-test",KIND,TARGET)["state"]=="up"


def test_notification_hold_and_queue(console,monkeypatch):
    m=setup(console.m);t=time.time()-20;item=record(m,"normal",t)
    batch=notify.pause(m,notify.preview(m,"sensor",item["id"]),5,"fixture","admin",now=t+1)
    record(m,"abnormal",t+2)
    calls=[]
    monkeypatch.setattr(oa.mailer,"resolve_auth",lambda *_:calls.append("auth") or (None,None))
    monkeypatch.setattr(oa.mailer,"send_mail",lambda *a,**k:calls.append("send") or (True,""))
    rows=m.alert_lifecycle.process_notifications(now=t+3)
    assert rows and rows[0]["attempts"]==0 and not calls
    notify.resume(m,batch,"admin",now=t+4)
    rows=m.alert_lifecycle.process_notifications(now=t+65)
    assert rows[0]["state"]=="SENT" and calls==["auth","send"]


def test_configuration_binding_and_no_remote_projection(console):
    m=setup(console.m);item=record(m)
    monitor.normalize_results(m,m.inv.get("sql-test"),[result("abnormal")],source_key="site:fixture")
    assert m.channels.for_device("sql-test",KIND,TARGET)["observed_at"]==item["observed_at"]
    with pytest.raises(ValueError):
        monitor.persist_results(m,m.inv.get("sql-test"),[dict(result(),value=-1)])
    m.inv.upsert(name="sql-test",monitor_ports="sql-health=NC_HEALTH_NEW")
    assert svc.current(m,"sql-test",KIND,TARGET)["state"]=="unknown"
    with pytest.raises(ValueError):
        notify.preview(m,"sensor",item["id"])


def test_manual_and_scheduler_actual_admission(console,monkeypatch):
    m=setup(console.m);record(m)
    calls=[]
    class Worker:
        expired=False
        def __init__(self,job):
            self.job=job;self.finished=True;calls.append(job)
        def done(self):
            return self.finished
        def result(self):
            return [result()]
        def stop(self):
            self.finished=True
    monkeypatch.setattr(monitor_schedule,"CheckProcess",Worker)
    rows=monitor.run_device_checks(m,m.inv.get("sql-test"))
    assert len(rows)==1 and rows[0]["status"]=="normal" and calls[0]["hard_deadline"]==10
    calls.clear()
    now=[0.]
    schedule=monitor_schedule.MonitorSchedule(m,60,clock=lambda:now[0],process_factory=Worker)
    try:
        schedule.tick()
        assert len(calls)==1 and calls[0]["kind"]=="sql_health"
        schedule.tick()
        assert not schedule.active
        batch=stop.pause(m,stop.preview(m,"sql-test"),5,"fixture","admin")
        now[0]=70;schedule.tick()
        assert len(calls)==1
        with pytest.raises(ValueError):
            monitor.run_device_checks(m,m.inv.get("sql-test"))
        stop.resume(m,"sql-test",batch,"admin")
        schedule.tick()
        assert len(calls)==2
    finally:
        schedule.close()


def test_web_channels_and_unknown(console,monkeypatch):
    m=setup(console.m);t=time.time()-30
    item=record(m,"normal",t)
    record(m,"unknown",t+20)
    assert svc.current(m,"sql-test",KIND,TARGET)["state"]=="unknown"
    monkeypatch.setattr(sql,"collect",lambda *_:pytest.fail("GET must not poll"))
    token=console.session()
    status, headers, page=console.request("GET","/service-channel-fragment?name=sql-test",token=token)
    assert status==200 and headers["Cache-Control"]=="no-store"
    for label in ("SQL Server fixed health view","SQL check duration"):
        assert label in page
    code,_,details=console.request("GET","/sensor-channels?id="+item["id"],token=token)
    assert code==200 and "Explicit abnormal flag" in details


def test_operator_binding_required_before_driver(monkeypatch):
    calls=fixture(monkeypatch,[(0,)])
    monkeypatch.delenv("NETCONFIG_SQL_HEALTH_BINDINGS")
    assert _classified_unknown(sql.collect(job()),sql.unknown()) and not calls
    monkeypatch.setenv("NETCONFIG_SQL_HEALTH_BINDINGS",'{"NC_HEALTH_TEST":"192.0.2.8"}')
    assert _classified_unknown(sql.collect(job()),sql.unknown()) and not calls


def test_operator_binding_revocation(console,monkeypatch):
    m=setup(console.m);item=record(m)
    monkeypatch.delenv("NETCONFIG_SQL_HEALTH_BINDINGS")
    assert svc.current(m,"sql-test",KIND,TARGET)["state"]=="unknown"
    with pytest.raises(ValueError):
        monitor.persist_results(m,m.inv.get("sql-test"),[result()])
    with pytest.raises(ValueError):
        notify.preview(m,"sensor",item["id"])

def test_duplicate_operator_bindings_refused(monkeypatch):
    calls=fixture(monkeypatch,[(0,)])
    monkeypatch.setenv("NETCONFIG_SQL_HEALTH_BINDINGS",'{"NC_HEALTH_TEST":"192.0.2.7","NC_HEALTH_TEST":"192.0.2.7"}')
    assert _classified_unknown(sql.collect(job()),sql.unknown()) and not calls


def _classified_unknown(row, expected):
    from netconfig.monitor_diagnostics import REASONS
    assert row["detail"] in REASONS and row["detail"] != "DEFERRED_QUOTA"
    return dict(row, detail="")==expected
