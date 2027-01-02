"""Local trusted Hyper-V handoff; no remote connections or Windows cmdlet claims."""
import json
import os
import time
import pytest
from netconfig import hyperv_adapter as hv, monitor, monitor_worker, monitor_schedule
from netconfig import service_channels as svc, stop_checks as stop, notification_pauses as notify
from netconfig import availability_reports as sla, availability_policy_time as policy, service_cadence
from netconfig import operational_alerts as oa
from netconfig.history_rollup import day_start
from test_web_ux import console, _device

HOST="hyperv-fixture"
VM="11111111-2222-3333-4444-555555555555"
KIND="virtualization.hyperv_resource"
PROFILE="HV1@vm@"+VM+"@R1"
TARGET="hyperv/vm/"+VM
KEY="sensor:"+KIND+"|hv-test|"+TARGET

def bind(monkeypatch,tmp_path,expected=PROFILE):
    monkeypatch.setenv("NETCONFIG_HYPERV_BINDINGS",json.dumps({expected.split("@")[0]:{"host":HOST,"profile":expected}}))
    monkeypatch.setenv("NETCONFIG_HYPERV_SNAPSHOT_DIR",str(tmp_path))
    return tmp_path/(expected.split("@")[0]+".json")

def job(expected=PROFILE):
    return {"kind":"hyperv","target":hv.target_for(hv.identity(expected)),"host":HOST,"expected":expected}

def snapshot(expected=PROFILE, state="Running",stamp=None):
    kind=hv.identity(expected)[1]
    return {"host":HOST,"profile":expected,"observed_at":time.time()-1 if stamp is None else stamp,
            "duration_ms":12.5,"values":{"resource_state":state,
             "cpu_percent":15 if kind=="vm" and state=="Running" else None,
             "cpu_count":4 if kind=="vm" else 16 if kind=="host" else None,
             "memory_mib":4096 if kind=="vm" else 65536 if kind=="host" else None}}

def publish(path,data):
    temp=path.with_suffix(".tmp")
    temp.write_text(json.dumps(data)); temp.chmod(0o600);os.replace(temp,path)

@pytest.mark.parametrize("expected,state,status",[
    (PROFILE,"Running","normal"),(PROFILE,"Off","abnormal"),(PROFILE,"Paused","abnormal"),
    ("HV1@host@"+HOST+"@R1","Available","normal"),
    ("HV1@node@"+HOST+"@R1","Up","normal"),("HV1@node@"+HOST+"@R1","Down","abnormal"),
    ("HV1@node@"+HOST+"@R1","Paused","abnormal")])
def test_real_file(monkeypatch,tmp_path,expected,state,status):
    path=bind(monkeypatch,tmp_path,expected);data=snapshot(expected,state);publish(path,data)
    row=monitor_worker.collect(job(expected))[0]
    assert row["status"]==status and row["observed_at"]==data["observed_at"]
    assert hv.validate(row,expected,HOST)["resource_state"]==state
    assert row==hv.collect(job(expected))

@pytest.mark.parametrize("change",["future","stale","host","profile","state","cpu","bool","missing","duplicate","oversized","symlink","writable","hardlink","fifo"])
def test_refuse(monkeypatch,tmp_path,change):
    path=bind(monkeypatch,tmp_path);data=snapshot()
    if change=="future":
        data["observed_at"]=time.time()+30
    if change=="stale":
        data["observed_at"]=time.time()-121
    if change=="host":
        data["host"]="other"
    if change=="profile":
        data["profile"]=PROFILE.replace("@R1","@R2")
    if change=="state":
        data["values"]["resource_state"]="Starting"
    if change=="cpu":
        data["values"]["cpu_percent"]=101
    if change=="bool":
        data["values"]["cpu_count"]=True
    if change=="missing":
        data["values"].pop("memory_mib")
    publish(path,data)
    if change=="duplicate":
        path.write_text('{"host":"x","host":"y"}')
    if change=="oversized":
        path.write_text("x"*(hv.MAX_BODY+1))
    if change=="symlink":
        path.rename(tmp_path/"other");path.symlink_to(tmp_path/"other")
    if change=="writable":
        path.chmod(0o666)
    if change=="hardlink":
        os.link(path,tmp_path/"other")
    if change=="fifo":
        path.unlink();os.mkfifo(path)
    assert _classified_unknown(hv.collect(job()),hv.unknown(TARGET))

def test_configuration_and_isolation(monkeypatch,tmp_path):
    bind(monkeypatch,tmp_path)
    dev={"name":"hv-test","host":HOST,"device_type":"system","monitor_ports":"hyperv-read="+PROFILE}
    assert monitor.saved_check_targets(dev)=={("hyperv",TARGET):PROFILE}
    assert len(monitor_schedule.jobs_for(dev))==1 and not monitor_schedule.jobs_for(dev,central=False)
    with pytest.raises(ValueError):
        monitor_worker.collect(dict(job(),_r8_collector_site="fixture"))
    for bad in [PROFILE.replace("HV1","../HV1"),PROFILE+"@extra",PROFILE+" hyperv-read="+PROFILE]:
        with pytest.raises(ValueError):
            hv.configured(dict(dev,monitor_ports="hyperv-read="+bad),strict=True)
    monkeypatch.setenv("NETCONFIG_HYPERV_BINDINGS",'{"HV1":{},"HV1":{}}')
    assert _classified_unknown(hv.collect(job()),hv.unknown(TARGET))

def setup(m,monkeypatch,tmp_path):
    path=bind(monkeypatch,tmp_path)
    m.settings.update(optional_availability_reports=True,optional_policy_inheritance=True,
                      monitor_poll_interval=60,operational_notifications_enabled=True)
    _device(m,"hv-test",HOST,device_type="system",monitor_ports="hyperv-read="+PROFILE)
    m.db.conn.execute("UPDATE devices SET created=?,updated=? WHERE name='hv-test'",(time.time()-3600,time.time()-3600));m.db.conn.commit()
    return m,path

def record(m,path,state="Running",t=None):
    publish(path,snapshot(state=state,stamp=t))
    row=hv.collect(job())
    monitor.persist_results(m,m.inv.get("hv-test"),[row])
    return m.channels.for_device("hv-test",KIND,TARGET)

def test_lifecycle_and_replay(console,monkeypatch,tmp_path):
    m,path=setup(console.m,monkeypatch,tmp_path);t=time.time()-55
    item=record(m,path,t=t)
    assert item["values"]["cpu_percent"]==15 and item["values"]["memory_mib"]==4096
    row=hv.collect(job())
    assert monitor.persist_results(m,m.inv.get("hv-test"),[row])==[]
    assert m.channels.for_device("hv-test",KIND,TARGET)["observed_at"]==t
    publish(path,snapshot(state="Off",stamp=t))
    with pytest.raises(ValueError,match="Conflicting"):
        monitor.persist_results(m,m.inv.get("hv-test"),[hv.collect(job())])
    record(m,path,"Off",t+10);record(m,path,"Off",t+20)
    assert svc.current(m,"hv-test",KIND,TARGET)["state"]=="down"
    assert m.db.active_operational_alert_for_correlation(KEY)
    assert sla.report(m,item["id"],t,t+20,now=t+20)["seconds"]["DOWN"]==10
    record(m,path,t=t+30)
    assert svc.current(m,"hv-test",KIND,TARGET)["state"]=="up"
    assert not m.db.active_operational_alert_for_correlation(KEY)

def test_stop_recovery_and_advisory(console,monkeypatch,tmp_path):
    m,path=setup(console.m,monkeypatch,tmp_path);t=time.time()-40;item=record(m,path,t=t)
    service_cadence.apply(m,service_cadence.preview(m,item["id"],120),"admin")
    assert service_cadence.effective_target(m,"hv-test","hyperv",TARGET)["seconds"]==120
    jobs={j["key"]:j for j in stop.saved_jobs(m,m.inv.get("hv-test"))};key=next(iter(jobs))
    batch=stop.scoped_pause(m,stop.scoped_preview(m,"sensor",item["id"]),5,"fixture","admin",now=t+1)
    assert svc.current(m,"hv-test",KIND,TARGET,now=t+2)["state"]=="paused"
    a=policy.capture(m,jobs,{key},None,now=t+2,monotonic=100)
    b=policy.capture(m,jobs,{key},a,now=t+12,monotonic=110)
    assert (item["id"],"HYPERV_INGEST_STOP") in b[2] and (item["id"],"STOP_CHECK") not in b[2]
    assert policy.hyperv_observed(m.db.conn,item["id"],day_start(t+2))["HYPERV_INGEST_STOP"]==10
    assert not policy._partition([[t+2,t+12,"HYPERV_INGEST_STOP","a","b"]],t,t+12)
    stop.scoped_resume(m,"sensor",item["id"],batch,"admin",now=t+13)
    assert svc.current(m,"hv-test",KIND,TARGET,now=t+14)["state"]=="unknown"
    # New read of the original file is not a fresh observation.
    with pytest.raises(ValueError,match="predates"):
        monitor.persist_results(m,m.inv.get("hv-test"),[hv.collect(job())])
    publish(path,snapshot(state="Off",stamp=t+5))
    with pytest.raises(ValueError,match="predates"):
        monitor.persist_results(m,m.inv.get("hv-test"),[hv.collect(job())])
    assert not m.db.active_operational_alert_for_correlation(KEY)
    assert svc.current(m,"hv-test",KIND,TARGET,now=t+14)["state"]=="unknown"
    a=policy.capture(m,jobs,set(),b,now=t+14,monotonic=112)
    b=policy.capture(m,jobs,set(),a,now=t+24,monotonic=122)
    assert (item["id"],"STOP_RECOVERY_WAIT") in b[2]
    record(m,path,t=t+25)
    assert svc.current(m,"hv-test",KIND,TARGET)["state"]=="up"

def test_notification(console,monkeypatch,tmp_path):
    m,path=setup(console.m,monkeypatch,tmp_path);t=time.time()-20;item=record(m,path,t=t)
    batch=notify.pause(m,notify.preview(m,"sensor",item["id"]),5,"fixture","admin",now=t+1)
    record(m,path,"Off",t+2)
    calls=[]
    monkeypatch.setattr(oa.mailer,"resolve_auth",lambda *_:calls.append("auth") or (None,None))
    monkeypatch.setattr(oa.mailer,"send_mail",lambda *a,**k:calls.append("send") or (True,""))
    rows=m.alert_lifecycle.process_notifications(now=t+3)
    assert rows and rows[0]["attempts"]==0 and not calls
    notify.resume(m,batch,"admin",now=t+4)
    rows=m.alert_lifecycle.process_notifications(now=t+65)
    assert rows[0]["state"]=="SENT" and calls==["auth","send"]

def test_real_worker_and_web(console,monkeypatch,tmp_path):
    m,path=setup(console.m,monkeypatch,tmp_path)
    data=snapshot();publish(path,data)
    rows=monitor.run_device_checks(m,m.inv.get("hv-test"))
    assert len(rows)==1 and rows[0]["status"]=="normal" and rows[0]["observed_at"]==data["observed_at"]
    item=m.channels.for_device("hv-test",KIND,TARGET)
    token=console.session()
    status,headers,page=console.request("GET","/service-channel-fragment?name=hv-test",token=token)
    assert status==200 and headers["Cache-Control"]=="no-store" and "Hyper-V resource" in page
    status,_,page=console.request("GET","/sensor-channels?id="+item["id"],token=token)
    assert status==200 and "VM reported CPU usage" in page
    new=PROFILE.replace("@R1","@R2")
    bind(monkeypatch,tmp_path,new)
    assert svc.current(m,"hv-test",KIND,TARGET)["state"]=="unknown"
    m.inv.upsert(name="hv-test",monitor_ports="hyperv-read="+new)
    assert _classified_unknown(hv.collect(job(new)),hv.unknown(TARGET))

def test_scheduler_hold_and_resume(console,monkeypatch,tmp_path):
    m,path=setup(console.m,monkeypatch,tmp_path)
    record(m,path,t=time.time()-10)
    calls=[]
    class Worker:
        expired=False
        def __init__(self,j):
            calls.append(j);self.row=hv.collect(j)
        def done(self):
            return True
        def result(self):
            return [self.row]
        def stop(self):
            pass
    clock=[0.]
    schedule=monitor_schedule.MonitorSchedule(m,60,clock=lambda:clock[0],process_factory=Worker)
    try:
        schedule.tick();schedule.tick()
        assert len(calls)==1
        batch=stop.pause(m,stop.preview(m,"hv-test"),5,"fixture","admin")
        clock[0]=70;schedule.tick()
        assert len(calls)==1
        with pytest.raises(ValueError):
            monitor.run_device_checks(m,m.inv.get("hv-test"))
        stop.resume(m,"hv-test",batch,"admin")
        schedule.tick()
        assert len(calls)==2
    finally:
        schedule.close()

def test_untrusted_directory(monkeypatch,tmp_path):
    real=tmp_path/"real";real.mkdir(mode=0o700)
    path=bind(monkeypatch,real);publish(path,snapshot())
    assert hv.collect(job())["status"]=="normal"
    symlink=tmp_path/"link";symlink.symlink_to(real,target_is_directory=True)
    monkeypatch.setenv("NETCONFIG_HYPERV_SNAPSHOT_DIR",str(symlink))
    assert _classified_unknown(hv.collect(job()),hv.unknown(TARGET))
    monkeypatch.setenv("NETCONFIG_HYPERV_SNAPSHOT_DIR",str(real))
    real.chmod(0o777)
    assert _classified_unknown(hv.collect(job()),hv.unknown(TARGET))

def test_new_inventory_scope_refuses_old_snapshot(console,monkeypatch,tmp_path):
    m,path=setup(console.m,monkeypatch,tmp_path)
    t=time.time()-15;publish(path,snapshot(stamp=t))
    m.db.conn.execute("UPDATE devices SET updated=? WHERE name='hv-test'",(t+1,));m.db.conn.commit()
    with pytest.raises(ValueError,match="predates"):
        monitor.persist_results(m,m.inv.get("hv-test"),[hv.collect(job())])
    assert m.channels.for_device("hv-test",KIND,TARGET) is None


def _classified_unknown(row, expected):
    from netconfig.monitor_diagnostics import REASONS
    assert row["detail"] in REASONS and row["detail"] != "DEFERRED_QUOTA"
    return dict(row, detail="")==expected
