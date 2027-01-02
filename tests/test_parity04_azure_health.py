"""ADP-21 fixed Azure Resource Health, controlled HTTP and actual local lifecycle."""
import json
import time
import os
from datetime import datetime, timezone, UTC
import pytest
from netconfig import azure_health_adapter as az, monitor, monitor_worker, monitor_schedule
from netconfig import service_channels as svc, stop_checks as stop, notification_pauses as notify
from netconfig import availability_reports as sla, availability_policy_time as policy
from netconfig import operational_alerts as oa
from test_web_ux import console, _device

ARM="/subscriptions/11111111-2222-3333-4444-555555555555/resourceGroups/lab-rg/providers/Microsoft.Compute/virtualMachines/lab-vm"
PROFILE="AZ1@"+ARM+"@R1"
KIND="cloud.azure_resource_health"
TARGET="azure/vm/AZ1"
DEVICE="az-test"
KEY="sensor:"+KIND+"|"+DEVICE+"|"+TARGET

def bind(monkeypatch,profile=PROFILE):
    monkeypatch.setenv("NETCONFIG_AZURE_HEALTH_BINDINGS",json.dumps({"AZ1":profile}))
    monkeypatch.setenv("NETCONFIG_AZURE_HEALTH_TOKEN_AZ1","fixture-token")
    return profile

def job(profile=PROFILE):
    return {"kind":az.KIND,"target":TARGET,"host":az.HOST,"expected":profile}

def payload(state="Available",stamp=None):
    return {"id":ARM+az.SUFFIX,"properties":{"availabilityState":state,
        "reportedTime":datetime.fromtimestamp(time.time() if stamp is None else stamp,UTC).isoformat(),
        "summary":"fixture-private"}}

def http(monkeypatch,body,status=200,ct="application/json"):
    calls=[]
    class Response:
        def getheader(self,k,default):
            return ct
        def read(self,n):
            calls.append(("read",n))
            return body if isinstance(body,bytes) else json.dumps(body).encode()
    Response.status=status
    class Conn:
        def __init__(self,host,port,timeout,context):
            assert context.check_hostname and context.verify_mode==2
            calls.append((host,port,timeout))
        def request(self,method,path,headers):
            calls.append((method,path,headers))
        def getresponse(self):
            return Response()
        def close(self):
            calls.append("close")
    monkeypatch.setattr(az.http.client,"HTTPSConnection",Conn)
    return calls

@pytest.mark.parametrize("state,status",[("Available","normal"),("Unavailable","abnormal"),("Degraded","abnormal")])
def test_real_contract_fields(monkeypatch,state,status):
    bind(monkeypatch);calls=http(monkeypatch,payload(state))
    row=monitor_worker.collect(job())[0]
    assert row["status"]==status
    assert az.validate(row,PROFILE)["resource_state"]==state
    assert calls==[(az.HOST,443,3),("GET",ARM+az.SUFFIX+"?api-version="+az.API_VERSION,
            {"Accept":"application/json","Authorization":"Bearer fixture-token"}),("read",az.MAX_BODY+1),"close"]
    assert "fixture" not in json.dumps(row)

@pytest.mark.parametrize("case",["unknown","stale","future","wrong-id","duplicate","oversize","redirect","unauthorized","throttle","content-type","missing-time"])
def test_fail_closed(monkeypatch,case):
    bind(monkeypatch);body=payload();status=200;ct="application/json"
    if case=="unknown":
        body=payload("Unknown")
    if case=="stale":
        body=payload(stamp=time.time()-601)
    if case=="future":
        body=payload(stamp=time.time()+60)
    if case=="wrong-id":
        body["id"]="/other"
    if case=="duplicate":
        body=b'{"id":"one","id":"two"}'
    if case=="oversize":
        body=b"x"*(az.MAX_BODY+1)
    if case=="redirect":
        status=302
    if case=="unauthorized":
        status=401
    if case=="throttle":
        status=429
    if case=="content-type":
        ct="text/html"
    if case=="missing-time":
        del body["properties"]["reportedTime"]
    http(monkeypatch,body,status,ct)
    assert _classified_unknown(az.collect(job()),az.unknown(TARGET))

def test_exact_binding_and_worker_isolation(monkeypatch):
    bind(monkeypatch)
    dev={"name":DEVICE,"host":az.HOST,"device_type":"system","monitor_ports":"azure-health="+PROFILE}
    assert monitor.saved_check_targets(dev)=={(az.KIND,TARGET):PROFILE}
    jobs=monitor_schedule.jobs_for(dev)
    assert len(jobs)==1 and not monitor_schedule.jobs_for(dev,central=False)
    with pytest.raises(ValueError):
        monitor_worker.collect(dict(job(),_r8_collector_site="lab"))
    calls=http(monkeypatch,payload())
    assert _classified_unknown(az.collect(dict(job(),host="other.example.test")),az.unknown(TARGET))
    assert not calls
    monkeypatch.setenv("NETCONFIG_AZURE_HEALTH_TOKEN_OTHER","other-secret")
    env=dict(os.environ);az.isolate_worker_env(env,jobs[0])
    assert {k for k in env if k.startswith("NETCONFIG_AZURE_HEALTH_TOKEN_")}=={"NETCONFIG_AZURE_HEALTH_TOKEN_AZ1"}
    env=dict(os.environ);az.isolate_worker_env(env,{"kind":"ping"})
    assert not any(k.startswith("NETCONFIG_AZURE_HEALTH_TOKEN_") for k in env)
    for bad in [PROFILE.replace("lab-vm","../lab-vm"),PROFILE+"@extra",PROFILE+" azure-health="+PROFILE]:
        with pytest.raises(ValueError):
            az.configured(dict(dev,monitor_ports="azure-health="+bad),strict=True)

def setup(m,monkeypatch):
    bind(monkeypatch)
    m.settings.update(optional_availability_reports=True,optional_policy_inheritance=True,
        monitor_poll_interval=60,operational_notifications_enabled=True)
    _device(m,DEVICE,az.HOST,device_type="system",monitor_ports="azure-health="+PROFILE)
    m.db.conn.execute("UPDATE devices SET created=?,updated=? WHERE name=?",(time.time()-3600,time.time()-3600,DEVICE))
    m.db.conn.commit()
    return m

def result(state="Available",t=None,stamp=None):
    t=time.time() if t is None else t
    return {"kind":az.KIND,"target":TARGET,"status":az.STATES[state],"value":20.,
        "detail":json.dumps({"provider_reported_ts":t if stamp is None else stamp,"resource_state":state},sort_keys=True,separators=(",",":")),
        "observed_at":t}

def record(m,state="Available",t=None,stamp=None):
    monitor.persist_results(m,m.inv.get(DEVICE),[result(state,t,stamp)])
    return m.channels.for_device(DEVICE,KIND,TARGET)

def test_history_alert_sla(console,monkeypatch):
    m=setup(console.m,monkeypatch);t=time.time()-60
    item=record(m,t=t)
    assert item["values"]["resource_state"]=="Available"
    record(m,"Unavailable",t+10);record(m,"Unavailable",t+20)
    assert svc.current(m,DEVICE,KIND,TARGET)["state"]=="down"
    assert m.db.active_operational_alert_for_correlation(KEY)
    assert sla.report(m,item["id"],t,t+20,now=t+20)["seconds"]["DOWN"]==10
    record(m,t=t+30)
    assert svc.current(m,DEVICE,KIND,TARGET)["state"]=="up"
    assert not m.db.active_operational_alert_for_correlation(KEY)

def test_recovery_provider_boundary_and_time(console,monkeypatch):
    m=setup(console.m,monkeypatch);t=time.time()-60;item=record(m,t=t)
    jobs={j["key"]:j for j in stop.saved_jobs(m,m.inv.get(DEVICE))}
    key=next(iter(jobs))
    batch=stop.scoped_pause(m,stop.scoped_preview(m,"sensor",item["id"]),5,"fixture","admin",now=t+1)
    assert svc.current(m,DEVICE,KIND,TARGET,now=t+2)["state"]=="paused"
    a=policy.capture(m,jobs,{key},None,now=t+2,monotonic=100)
    b=policy.capture(m,jobs,{key},a,now=t+12,monotonic=110)
    assert (item["id"],"STOP_CHECK") in b[2]
    stop.scoped_resume(m,"sensor",item["id"],batch,"admin",now=t+13)
    assert svc.current(m,DEVICE,KIND,TARGET,now=t+14)["state"]=="unknown"
    a=policy.capture(m,jobs,set(),b,now=t+14,monotonic=112)
    b=policy.capture(m,jobs,set(),a,now=t+24,monotonic=122)
    assert (item["id"],"STOP_RECOVERY_WAIT") in b[2]
    with pytest.raises(ValueError):
        record(m,t=t+25,stamp=t+12)
    record(m,t=t+26,stamp=t+25)
    assert svc.current(m,DEVICE,KIND,TARGET)["state"]=="up"

def test_provider_freshness_and_no_stale_sla(console,monkeypatch):
    m=setup(console.m,monkeypatch);t=time.time()-20
    item=record(m,t=t,stamp=t-590)
    assert svc.current(m,DEVICE,KIND,TARGET,now=t+5)["state"]=="up"
    assert svc.current(m,DEVICE,KIND,TARGET,now=t+11)["state"]=="unknown"
    assert sla.report(m,item["id"],t,t+10,now=t+10)["seconds"]["UP"]==0

def test_notification_hold(console,monkeypatch):
    m=setup(console.m,monkeypatch);t=time.time()-20;item=record(m,t=t)
    batch=notify.pause(m,notify.preview(m,"sensor",item["id"]),5,"fixture","admin",now=t+1)
    record(m,"Degraded",t+2)
    calls=[]
    monkeypatch.setattr(oa.mailer,"resolve_auth",lambda *_: (None,None))
    monkeypatch.setattr(oa.mailer,"send_mail",lambda *a,**k:calls.append("send") or (True,""))
    rows=m.alert_lifecycle.process_notifications(now=t+3)
    assert rows and rows[0]["attempts"]==0 and not calls
    notify.resume(m,batch,"admin",now=t+4)
    rows=m.alert_lifecycle.process_notifications(now=t+65)
    assert rows[0]["state"]=="SENT" and calls==["send"]

def test_config_revision_fence(console,monkeypatch):
    m=setup(console.m,monkeypatch);record(m)
    old=monitor_schedule.jobs_for(m.inv.get(DEVICE))[0]
    new=PROFILE.replace("@R1","@R2")
    bind(monkeypatch,new)
    assert svc.current(m,DEVICE,KIND,TARGET)["state"]=="unknown"
    m.inv.upsert(name=DEVICE,monitor_ports="azure-health="+new)
    monitor_schedule.MonitorSchedule(m,60)._save(old,[result("Unavailable")])
    assert svc.current(m,DEVICE,KIND,TARGET)["state"]=="unknown"

def test_web_channels(console,monkeypatch):
    m=setup(console.m,monkeypatch);item=record(m)
    token=console.session()
    monkeypatch.setattr(az,"collect",lambda *_:pytest.fail("GET must not poll"))
    status,headers,page=console.request("GET","/service-channel-fragment?name="+DEVICE,token=token)
    assert status==200 and headers["Cache-Control"]=="no-store"
    assert "Azure Resource Health" in page
    status,_,page=console.request("GET","/sensor-channels?id="+item["id"],token=token)
    assert status==200 and "Provider report age" in page and "fixture-token" not in page


def _classified_unknown(row, expected):
    from netconfig.monitor_diagnostics import REASONS
    assert row["detail"] in REASONS and row["detail"] != "DEFERRED_QUOTA"
    return dict(row, detail="")==expected
