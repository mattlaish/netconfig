"""ADP-04 NTP with deterministic local fixtures, no external network."""
import socket
import time
import pytest
from netconfig import ntp_adapter as ntp, monitor, monitor_worker, monitor_schedule
from netconfig import service_channels as svc, stop_checks as stop, notification_pauses as notify
from netconfig import availability_reports as sla, availability_policy_time as policy, service_cadence
from netconfig import operational_alerts as oa
from test_web_ux import console, _device

KIND="application.ntp_sync"
TARGET=ntp.TARGET
KEY="sensor:application.ntp_sync|ntp-test|ntp/offset"


def setup(m):
    m.settings.update(optional_availability_reports=True, optional_policy_inheritance=True,
                      monitor_poll_interval=60, operational_notifications_enabled=True)
    _device(m,"ntp-test","192.0.2.7",device_type="system",monitor_ports="ntp-offset-ms=100")
    m.db.conn.execute("UPDATE devices SET created=?,updated=? WHERE name='ntp-test'",(time.time()-3600,time.time()-3600))
    m.db.conn.commit()
    return m


def job():
    return {"kind":"ntp","target":TARGET,"host":"192.0.2.7","expected":100}


def result(value=20.,t=None,status=None):
    status=status or ("within_limit" if abs(value)<=100 else "offset_exceeded")
    detail="delay_ms=10.000; stratum=2; leap=0"
    if status in ("unknown","unsynchronized"):
        value=None
        detail="Server reports unsynchronized." if status=="unsynchronized" else ""
    row={"kind":"ntp","target":TARGET,"status":status,"value":value,"detail":detail}
    if t is not None:
        row["observed_at"]=t
    return row


def record(m,value=20.,t=None,status=None):
    monitor.persist_results(m,m.inv.get("ntp-test"),[result(value,t,status)])
    return m.channels.for_device("ntp-test",KIND,TARGET)


def test_opt_in_literal_and_fixed_job():
    dev={"host":"192.0.2.7","name":"n","device_type":"system","monitor_ports":"tcp/25,ntp-offset-ms=100"}
    assert monitor.saved_check_targets(dev)=={("port","tcp/25"):None,("ntp",TARGET):100}
    assert [j["kind"] for j in monitor_schedule.jobs_for(dev)]==["port","ntp"]
    assert [j["kind"] for j in monitor_schedule.jobs_for(dev,central=False)]==["port"]
    for spec in ("ntp-offset-ms=0","ntp-offset-ms=60001","ntp-offset-ms=100 ntp-offset-ms=100","ntp-offset-ms=1.2"):
        bad=dict(dev,monitor_ports=spec)
        assert ntp.configured(bad)=={}
        with pytest.raises(ValueError):
            ntp.configured(bad,strict=True)
    for host in ("example.test","0.0.0.0","224.0.0.1","fe80::1%eth0","255.255.255.255"):
        with pytest.raises(ValueError):
            ntp.configured(dict(dev,host=host),strict=True)
    assert ntp.configured(dict(dev,host="2001:db8::1"))=={("ntp",TARGET):100}


def fixture(monkeypatch,*,offset=.02,mode=4,leap=0,stratum=2,wrong=False,short=False,wall=.1,elapsed=.1,fail=False,zero=False):
    class Clock:
        def __init__(self):
            self.w=iter([1800000000.,1800000000.+wall]);self.m=iter([10.,10.+elapsed])
        def time(self):
            return next(self.w)
        def monotonic(self):
            return next(self.m)
    calls=[]
    class Sock:
        def __init__(self,family,typ):
            calls.append((family,typ))
        def __enter__(self):
            return self
        def __exit__(self,*a):
            pass
        def settimeout(self,value):
            assert value==3.
        def connect(self,addr):
            calls.append(addr)
        def sendall(self,data):
            self.tx=data;assert len(data)==48
        def recv(self,n):
            if fail:
                raise TimeoutError()
            b=bytearray(48);b[0]=(leap<<6)|(4<<3)|mode;b[1]=stratum
            b[24:32]=bytes(8) if wrong else self.tx[40:48]
            b[32:40]=bytes(8) if zero else ntp._wire_time(1800000000.+.04+offset)
            b[40:48]=ntp._wire_time(1800000000.+.06+offset)
            return bytes(b[:-1] if short else b)
    monkeypatch.setattr(ntp,"time",Clock())
    monkeypatch.setattr(ntp.socket,"socket",Sock)
    return calls


@pytest.mark.parametrize("offset,expected",[(.02,"within_limit"),(-.2,"offset_exceeded")])
def test_signed_measurement_and_delay(monkeypatch,offset,expected):
    calls=fixture(monkeypatch,offset=offset)
    row=monitor_worker.collect(job())[0]
    assert row["status"]==expected
    assert row["value"]==pytest.approx(offset*1000,abs=.002)
    values=ntp.validate(row,100)
    assert values["delay_ms"]==pytest.approx(80.,abs=.002)
    assert values["stratum"]==2 and values["synchronized"] is True
    assert calls==[(socket.AF_INET,socket.SOCK_DGRAM),("192.0.2.7",123)]


@pytest.mark.parametrize("params",[{"wrong":True},{"short":True},{"mode":3},{"stratum":0},{"wall":.3},{"fail":True},{"zero":True}])
def test_invalid_or_unavailable_is_unknown(monkeypatch,params):
    fixture(monkeypatch,**params)
    assert _classified_unknown(monitor_worker.collect(job())[0],ntp.unknown())


def test_unsynchronized_not_offset_and_era(monkeypatch):
    fixture(monkeypatch,leap=3,stratum=16)
    row=monitor_worker.collect(job())[0]
    assert row["status"]=="unsynchronized" and row["value"] is None
    assert ntp.validate(row,100)["synchronized"] is False
    t=2200000000.25
    assert ntp._unix_time(ntp._wire_time(t),t)==pytest.approx(t,abs=.000001)


def test_canonical_channels_history_alert_recovery(console):
    m=setup(console.m);t=time.time()-50
    item=record(m,20,t)
    assert item["values"]["availability"]=="up"
    assert item["values"]["offset_ms"]==20 and item["values"]["delay_ms"]==10
    assert item["values"]["stratum"]==2 and item["values"]["synchronized"] is True
    record(m,-200,t+10);record(m,-200,t+20)
    assert svc.current(m,"ntp-test",KIND,TARGET)["state"]=="down"
    assert m.db.active_operational_alert_for_correlation(KEY)
    assert sla.report(m,item["id"],t,t+20,now=t+20)["seconds"]["DOWN"]==10
    record(m,20,t+30)
    assert svc.current(m,"ntp-test",KIND,TARGET)["state"]=="up"
    assert not m.db.active_operational_alert_for_correlation(KEY)


def test_stop_cadence_and_independent_wait(console):
    m=setup(console.m);t=time.time()-40;item=record(m,20,t)
    service_cadence.apply(m,service_cadence.preview(m,item["id"],120),"admin")
    assert service_cadence.effective_target(m,"ntp-test","ntp",TARGET)["seconds"]==120
    jobs={j["key"]:j for j in stop.saved_jobs(m,m.inv.get("ntp-test"))}
    key=next(iter(jobs))
    batch=stop.scoped_pause(m,stop.scoped_preview(m,"sensor",item["id"]),5,"fixture","admin",now=t+1)
    assert svc.current(m,"ntp-test",KIND,TARGET,now=t+2)["state"]=="paused"
    a=policy.capture(m,jobs,{key},None,now=t+2,monotonic=100)
    b=policy.capture(m,jobs,{key},a,now=t+12,monotonic=110)
    assert (item["id"],"STOP_CHECK") in b[2]
    stop.scoped_resume(m,"sensor",item["id"],batch,"admin",now=t+13)
    assert svc.current(m,"ntp-test",KIND,TARGET,now=t+14)["state"]=="unknown"
    a=policy.capture(m,jobs,set(),b,now=t+14,monotonic=112)
    b=policy.capture(m,jobs,set(),a,now=t+24,monotonic=122)
    assert (item["id"],"STOP_RECOVERY_WAIT") in b[2]
    record(m,20,t+25)
    assert svc.current(m,"ntp-test",KIND,TARGET)["state"]=="up"


def test_notification_hold_and_queue(console,monkeypatch):
    m=setup(console.m);t=time.time()-20;item=record(m,20,t)
    batch=notify.pause(m,notify.preview(m,"sensor",item["id"]),5,"fixture","admin",now=t+1)
    record(m,200,t+2)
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
    with pytest.raises(ValueError):
        monitor_worker.collect(dict(job(),_r8_collector_site="fixture"))
    monitor.normalize_results(m,m.inv.get("ntp-test"),[result(200)],source_key="site:fixture")
    assert m.channels.for_device("ntp-test",KIND,TARGET)["observed_at"]==item["observed_at"]
    with pytest.raises(ValueError):
        monitor.persist_results(m,m.inv.get("ntp-test"),[dict(result(20),status="offset_exceeded")])
    with pytest.raises(ValueError):
        monitor.persist_results(m,m.inv.get("ntp-test"),[dict(result(20),detail="delay_ms=1.000; stratum=0; leap=0")])
    m.inv.upsert(name="ntp-test",monitor_ports="ntp-offset-ms=50")
    assert svc.current(m,"ntp-test",KIND,TARGET)["state"]=="unknown"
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
    rows=monitor.run_device_checks(m,m.inv.get("ntp-test"))
    assert len(rows)==1 and rows[0]["status"]=="within_limit" and calls[0]["hard_deadline"]==5
    calls.clear()
    now=[0.]
    schedule=monitor_schedule.MonitorSchedule(m,60,clock=lambda:now[0],process_factory=Worker)
    try:
        schedule.tick()
        assert len(calls)==1 and calls[0]["kind"]=="ntp"
        schedule.tick()
        assert not schedule.active
        batch=stop.pause(m,stop.preview(m,"ntp-test"),5,"fixture","admin")
        now[0]=70;schedule.tick()
        assert len(calls)==1
        with pytest.raises(ValueError):
            monitor.run_device_checks(m,m.inv.get("ntp-test"))
        stop.resume(m,"ntp-test",batch,"admin")
        schedule.tick()
        assert len(calls)==2
    finally:
        schedule.close()


def test_web_channels_and_unsynchronized_unknown(console,monkeypatch):
    m=setup(console.m);t=time.time()-30
    item=record(m,20,t)
    record(m,t=t+10,status="unsynchronized")
    item=m.channels.for_device("ntp-test",KIND,TARGET)
    assert item["values"]["synchronized"] is False and item["values"]["offset_ms"] is None
    assert svc.current(m,"ntp-test",KIND,TARGET)["state"]=="down"
    record(m,t=t+20,status="unknown")
    assert svc.current(m,"ntp-test",KIND,TARGET)["state"]=="unknown"
    monkeypatch.setattr(ntp,"collect",lambda *_:pytest.fail("GET must not poll"))
    token=console.session()
    status, headers, page=console.request("GET","/service-channel-fragment?name=ntp-test",token=token)
    assert status==200 and headers["Cache-Control"]=="no-store"
    for label in ("NTP synchronization","Signed clock offset","Round trip delay","Server stratum"):
        assert label in page
    code,_,details=console.request("GET","/sensor-channels?id="+item["id"],token=token)
    assert code==200 and "Server synchronization claim" in details
    from netconfig.apitokens import ApiTokens
    import json
    reader=ApiTokens(m.db.conn).create("ntp-reader",{"analytics:read"},created_by="test",role="viewer")[1]
    code,_,body=console.request("GET","/api/v1/sensor-channels/"+item["id"],headers={"Authorization":"Bearer "+reader})
    assert code==200
    payload=json.loads(body)
    assert payload["availability"]=="unknown" and payload["status"]=="UNKNOWN"
    assert payload["values"]["availability"] is None


def _classified_unknown(row, expected):
    from netconfig.monitor_diagnostics import REASONS
    assert row["detail"] in REASONS and row["detail"] != "DEFERRED_QUOTA"
    return dict(row, detail="")==expected
