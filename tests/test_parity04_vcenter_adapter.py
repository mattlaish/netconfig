"""Explicit vCenter read-only adapter; controlled HTTP substitutes, no external I/O."""
import json
import time
import pytest
from netconfig import vcenter_adapter as vc, monitor, monitor_worker, monitor_schedule
from netconfig import service_channels as svc, stop_checks as stop, notification_pauses as notify
from netconfig import availability_reports as sla, availability_policy_time as policy, service_cadence
from netconfig import operational_alerts as oa
from test_web_ux import console, _device

HOST="vc.example.test"
VM_UUID="11111111-2222-3333-4444-555555555555"
KIND="virtualization.vcenter_resource"
TARGET="vcenter/vm/vm-12"
KEY="sensor:"+KIND+"|vc-test|"+TARGET
PROFILES={"vm":f"VC1@vm@vm-12@R1@{VM_UUID}",
          "host":"VC1@host@host-13@R1@esx.example.test",
          "datastore":"VC1@datastore@datastore-14@R1@ds1"}

def bind(monkeypatch, kind="vm", expected=None):
    expected=expected or PROFILES[kind]
    monkeypatch.setenv("NETCONFIG_VCENTER_BINDINGS",json.dumps({"VC1":{"host":HOST,"profile":expected}}))
    monkeypatch.setenv("NETCONFIG_VCENTER_SESSION_VC1","fixture-session")
    return expected

def job(expected):
    return {"kind":"vcenter","target":vc.target_for(vc.identity(expected)),"host":HOST,"expected":expected}

def vm(state="POWERED_ON"):
    return {"identity":{"instance_uuid":VM_UUID},"power_state":state,"cpu":{"count":4},"memory":{"size_mib":8192},"ignored":"fixture-private"}

def mock_http(monkeypatch,payload,*,status=200,ct="application/json",error=False):
    calls=[]
    class Response:
        def getheader(self,k,default):
            return ct
        def read(self,n):
            calls.append(("read",n))
            return payload if isinstance(payload,bytes) else json.dumps(payload).encode()
    Response.status=status
    class Conn:
        def __init__(self,host,port,timeout,context):
            assert context.check_hostname and context.verify_mode==2
            calls.append((host,port,timeout))
        def request(self,method,path,headers):
            calls.append((method,path,headers))
            if error:
                raise OSError("fixture-private")
        def getresponse(self):
            return Response()
        def close(self):
            calls.append("close")
    monkeypatch.setattr(vc.http.client,"HTTPSConnection",Conn)
    return calls

@pytest.mark.parametrize("kind,payload,status,path,field,value",[
    ("vm",vm(),"normal","/api/vcenter/vm/vm-12","cpu_count",4),
    ("vm",vm("POWERED_OFF"),"abnormal","/api/vcenter/vm/vm-12","memory_mib",8192),
    ("host",[{"host":"host-13","name":"esx.example.test","connection_state":"CONNECTED","power_state":"POWERED_ON"}],"normal","/api/vcenter/host?hosts=host-13","resource_state","CONNECTED_ON"),
    ("host",[{"host":"host-13","name":"esx.example.test","connection_state":"NOT_RESPONDING"}],"abnormal","/api/vcenter/host?hosts=host-13","resource_state","NOT_RESPONDING"),
    ("datastore",{"name":"ds1","accessible":True,"free_space":2**40},"normal","/api/vcenter/datastore/datastore-14","free_gib",1024),
    ("datastore",{"name":"ds1","accessible":False,"free_space":2**40},"abnormal","/api/vcenter/datastore/datastore-14","free_gib",None)])
def test_fixed_read_only(monkeypatch,kind,payload,status,path,field,value):
    expected=bind(monkeypatch,kind)
    calls=mock_http(monkeypatch,payload)
    row=monitor_worker.collect(job(expected))[0]
    assert row["status"]==status
    assert vc.validate(row,expected)[field]==value
    assert calls==[(HOST,443,3),("GET",path,{"Accept":"application/json","vmware-api-session-id":"fixture-session"}),("read",vc.MAX_BODY+1),"close"]
    assert "fixture" not in json.dumps(row)

@pytest.mark.parametrize("payload,status,ct,error",[
    (vm(),302,"application/json",False),(vm(),401,"application/json",False),
    (vm(),200,"text/html",False),(vm(),200,"application/json",True),
    (b"x"*(vc.MAX_BODY+1),200,"application/json",False),
    (b'{"identity":{},"identity":{}}',200,"application/json",False),
    (dict(vm(),identity={"instance_uuid":"other"}),200,"application/json",False),
    (dict(vm(),cpu={"count":True}),200,"application/json",False),
    (dict(vm(),power_state="INVALID"),200,"application/json",False)])
def test_unknown_fail_closed(monkeypatch,payload,status,ct,error):
    expected=bind(monkeypatch)
    mock_http(monkeypatch,payload,status=status,ct=ct,error=error)
    assert _classified_unknown(vc.collect(job(expected)),vc.unknown(TARGET))

def test_binding_and_configuration(monkeypatch):
    expected=bind(monkeypatch)
    dev={"host":HOST,"name":"vc-test","device_type":"system","monitor_ports":"vcenter-read="+expected}
    assert monitor.saved_check_targets(dev)=={("vcenter",TARGET):expected}
    assert len(monitor_schedule.jobs_for(dev))==1 and not monitor_schedule.jobs_for(dev,central=False)
    with pytest.raises(ValueError):
        monitor_worker.collect(dict(job(expected),_r8_collector_site="fixture"))
    for bad in [expected.replace("vm-12","../vm-12"),expected+"@extra",expected+" vcenter-read="+expected]:
        with pytest.raises(ValueError):
            vc.configured(dict(dev,monitor_ports="vcenter-read="+bad),strict=True)
    calls=mock_http(monkeypatch,vm())
    assert _classified_unknown(vc.collect(dict(job(expected),host="other.example.test")),vc.unknown(TARGET))
    monkeypatch.setenv("NETCONFIG_VCENTER_BINDINGS",'{"VC1":{},"VC1":{}}')
    assert _classified_unknown(vc.collect(job(expected)),vc.unknown(TARGET))
    assert not calls

def setup(m,monkeypatch):
    expected=bind(monkeypatch)
    m.settings.update(optional_availability_reports=True,optional_policy_inheritance=True,
                      monitor_poll_interval=60,operational_notifications_enabled=True)
    _device(m,"vc-test",HOST,device_type="system",monitor_ports="vcenter-read="+expected)
    m.db.conn.execute("UPDATE devices SET created=?,updated=? WHERE name='vc-test'",(time.time()-3600,time.time()-3600))
    m.db.conn.commit()
    return m

def result(state="POWERED_ON",t=None):
    data=vc._measure(vm(state),vc.identity(PROFILES["vm"]))
    row={"kind":"vcenter","target":TARGET,"status":vc._status("vm",state),"value":20.0,
         "detail":json.dumps(data,sort_keys=True,separators=(",",":"))}
    if t is not None:
        row["observed_at"]=t
    return row

def record(m,state="POWERED_ON",t=None):
    monitor.persist_results(m,m.inv.get("vc-test"),[result(state,t)])
    return m.channels.for_device("vc-test",KIND,TARGET)

def test_lifecycle(console,monkeypatch):
    m=setup(console.m,monkeypatch);t=time.time()-55
    item=record(m,t=t)
    assert item["values"]["cpu_count"]==4 and item["values"]["memory_mib"]==8192
    record(m,"POWERED_OFF",t+10);record(m,"POWERED_OFF",t+20)
    assert svc.current(m,"vc-test",KIND,TARGET)["state"]=="down"
    assert m.db.active_operational_alert_for_correlation(KEY)
    assert sla.report(m,item["id"],t,t+20,now=t+20)["seconds"]["DOWN"]==10
    record(m,t=t+30)
    assert svc.current(m,"vc-test",KIND,TARGET)["state"]=="up"
    assert not m.db.active_operational_alert_for_correlation(KEY)

def test_stop_cadence_and_wait(console,monkeypatch):
    m=setup(console.m,monkeypatch);t=time.time()-40;item=record(m,t=t)
    service_cadence.apply(m,service_cadence.preview(m,item["id"],120),"admin")
    assert service_cadence.effective_target(m,"vc-test","vcenter",TARGET)["seconds"]==120
    jobs={j["key"]:j for j in stop.saved_jobs(m,m.inv.get("vc-test"))}
    key=next(iter(jobs))
    batch=stop.scoped_pause(m,stop.scoped_preview(m,"sensor",item["id"]),5,"fixture","admin",now=t+1)
    assert svc.current(m,"vc-test",KIND,TARGET,now=t+2)["state"]=="paused"
    a=policy.capture(m,jobs,{key},None,now=t+2,monotonic=100)
    b=policy.capture(m,jobs,{key},a,now=t+12,monotonic=110)
    assert (item["id"],"STOP_CHECK") in b[2]
    stop.scoped_resume(m,"sensor",item["id"],batch,"admin",now=t+13)
    assert svc.current(m,"vc-test",KIND,TARGET,now=t+14)["state"]=="unknown"
    a=policy.capture(m,jobs,set(),b,now=t+14,monotonic=112)
    b=policy.capture(m,jobs,set(),a,now=t+24,monotonic=122)
    assert (item["id"],"STOP_RECOVERY_WAIT") in b[2]
    record(m,t=t+25)
    assert svc.current(m,"vc-test",KIND,TARGET)["state"]=="up"

def test_notification(console,monkeypatch):
    m=setup(console.m,monkeypatch);t=time.time()-20;item=record(m,t=t)
    batch=notify.pause(m,notify.preview(m,"sensor",item["id"]),5,"fixture","admin",now=t+1)
    record(m,"POWERED_OFF",t+2)
    calls=[]
    monkeypatch.setattr(oa.mailer,"resolve_auth",lambda *_:calls.append("auth") or (None,None))
    monkeypatch.setattr(oa.mailer,"send_mail",lambda *a,**k:calls.append("send") or (True,""))
    rows=m.alert_lifecycle.process_notifications(now=t+3)
    assert rows and rows[0]["attempts"]==0 and not calls
    notify.resume(m,batch,"admin",now=t+4)
    rows=m.alert_lifecycle.process_notifications(now=t+65)
    assert rows[0]["state"]=="SENT" and calls==["auth","send"]

def test_binding_and_revision_fence(console,monkeypatch):
    m=setup(console.m,monkeypatch);item=record(m)
    old=monitor_schedule.jobs_for(m.inv.get("vc-test"))[0]
    new=PROFILES["vm"].replace("@R1@","@R2@")
    bind(monkeypatch,expected=new)
    assert svc.current(m,"vc-test",KIND,TARGET)["state"]=="unknown"
    with pytest.raises(ValueError):
        monitor.persist_results(m,m.inv.get("vc-test"),[result()])
    with pytest.raises(ValueError):
        notify.preview(m,"sensor",item["id"])
    m.inv.upsert(name="vc-test",monitor_ports="vcenter-read="+new)
    monitor_schedule.MonitorSchedule(m,60)._save(old,[result("POWERED_OFF")])
    assert svc.current(m,"vc-test",KIND,TARGET)["state"]=="unknown"
    record(m)
    assert svc.current(m,"vc-test",KIND,TARGET)["state"]=="up"

def test_manual_scheduler_admission(console,monkeypatch):
    m=setup(console.m,monkeypatch);record(m)
    calls=[]
    class Worker:
        expired=False
        def __init__(self,job):
            calls.append(job)
        def done(self):
            return True
        def result(self):
            return [result()]
        def stop(self):
            pass
    monkeypatch.setattr(monitor_schedule,"CheckProcess",Worker)
    assert monitor.run_device_checks(m,m.inv.get("vc-test"))[0]["status"]=="normal"
    calls.clear()
    now=[0.]
    schedule=monitor_schedule.MonitorSchedule(m,60,clock=lambda:now[0],process_factory=Worker)
    try:
        schedule.tick();schedule.tick()
        assert len(calls)==1
        batch=stop.pause(m,stop.preview(m,"vc-test"),5,"fixture","admin")
        now[0]=70;schedule.tick()
        assert len(calls)==1
        with pytest.raises(ValueError):
            monitor.run_device_checks(m,m.inv.get("vc-test"))
        stop.resume(m,"vc-test",batch,"admin")
        schedule.tick()
        assert len(calls)==2
    finally:
        schedule.close()

def test_web_channels(console,monkeypatch):
    m=setup(console.m,monkeypatch);item=record(m)
    token=console.session()
    monkeypatch.setattr(vc,"collect",lambda *_:pytest.fail("GET must not poll"))
    status,headers,page=console.request("GET","/service-channel-fragment?name=vc-test",token=token)
    assert status==200 and headers["Cache-Control"]=="no-store"
    assert "vCenter resource" in page
    status,_,page=console.request("GET","/sensor-channels?id="+item["id"],token=token)
    assert status==200 and "Configured VM memory" in page and "fixture-session" not in page

def test_multiple_resources_and_isolated_worker_env(monkeypatch):
    vm_profile=PROFILES["vm"]
    host_profile=PROFILES["host"].replace("VC1@","VC2@")
    ds_profile=PROFILES["datastore"].replace("VC1@","VC3@")
    monkeypatch.setenv("NETCONFIG_VCENTER_BINDINGS",json.dumps({
        f"VC{i}":{"host":HOST,"profile":profile}
        for i,profile in enumerate((vm_profile,host_profile,ds_profile),1)}))
    for i in range(1,4):
        monkeypatch.setenv(f"NETCONFIG_VCENTER_SESSION_VC{i}",f"fixture-{i}")
    dev={"host":HOST,"name":"vc-test","device_type":"system","monitor_ports":
         " ".join("vcenter-read="+p for p in (vm_profile,host_profile,ds_profile))}
    jobs=monitor_schedule.jobs_for(dev)
    assert len(jobs)==3 and len({j["key"] for j in jobs})==3
    assert not monitor_schedule.jobs_for(dev,central=False)
    assert all("fixture-" not in json.dumps(j) for j in jobs)
    import os
    for i,j in enumerate(jobs,1):
        e=dict(os.environ);vc.isolate_worker_env(e,j)
        assert {k for k in e if k.startswith("NETCONFIG_VCENTER_SESSION_")}=={f"NETCONFIG_VCENTER_SESSION_VC{i}"}
    e=dict(os.environ);vc.isolate_worker_env(e,{"kind":"ping"})
    assert not any(k.startswith("NETCONFIG_VCENTER_SESSION_") for k in e)
    e=dict(os.environ);vc.isolate_worker_env(e,dict(jobs[0],host="other.example.test"))
    assert not any(k.startswith("NETCONFIG_VCENTER_SESSION_") for k in e)
    with pytest.raises(ValueError):
        vc.configured(dict(dev,monitor_ports=dev["monitor_ports"]+" vcenter-read="+vm_profile.replace("VC1@","VC4@")),strict=True)


def _classified_unknown(row, expected):
    from netconfig.monitor_diagnostics import REASONS
    assert row["detail"] in REASONS and row["detail"] != "DEFERRED_QUOTA"
    return dict(row, detail="")==expected
