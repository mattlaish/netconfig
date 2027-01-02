"""ADP-03 central system-resolver adapter. No external DNS traffic."""
import socket
import time
import pytest

from netconfig import dns_adapter as dns, monitor, service_channels as svc, stop_checks as stop
from netconfig import notification_pauses as notify, availability_reports as sla
from netconfig import availability_policy_time as policy, availability_daily as daily
from netconfig import monitor_worker, monitor_persistence, monitor_schedule, portmon, operational_alerts as oa
from test_web_ux import console, _device

KIND="application.dns_answer"
TARGET="dns/a"
KEY="sensor:application.dns_answer|dns-test|dns/a"


def setup(m, spec="dns-a=192.0.2.7"):
    m.settings.update(optional_availability_reports=True, optional_policy_inheritance=True,
                      monitor_poll_interval=60, operational_notifications_enabled=True)
    _device(m, "dns-test", "service.example.test", device_type="system", monitor_ports=spec)
    m.db.conn.execute("UPDATE devices SET created=?,updated=? WHERE name='dns-test'",(time.time()-3600,time.time()-3600))
    m.db.conn.commit()
    return m


def result(status="match", t=None):
    row={"kind":"dns","target":TARGET,"status":status,"value":1.25 if status in ("match","mismatch") else None}
    if t is not None:
        row["observed_at"]=t
    return row


def record(m, status="match", t=None):
    monitor.persist_results(m,m.inv.get("dns-test"),[result(status,t)])
    return m.channels.for_device("dns-test",KIND,TARGET)


def job():
    return {"kind":"dns","target":TARGET,"host":"Service.example.test","expected":"192.0.2.7"}


def test_config_is_opt_in_and_does_not_change_existing_port_semantics():
    dev={"host":"Service.example.test","name":"a","device_type":"system","monitor_ports":"tcp/25,dns-a=192.0.2.7 dns-aaaa=2001:db8::7"}
    assert set(monitor.saved_check_targets(dev))=={("port","tcp/25"),("dns","dns/a"),("dns","dns/aaaa")}
    jobs=monitor_schedule.jobs_for(dev)
    assert [j["kind"] for j in jobs]==["port","dns","dns"]
    assert [j["kind"] for j in monitor_schedule.jobs_for(dev,central=False)]==["port"]
    assert portmon.parse_ports("dns-a=bad:123,tcp/25")==[("tcp",25)]
    for spec in ("dns-a=::1","dns-a=192.0.2.7 dns-a=192.0.2.7","dns-aaaa=fe80::1%eth0"):
        assert not dns.configured(dict(dev,monitor_ports=spec))
        with pytest.raises(ValueError):
            dns.configured(dict(dev,monitor_ports=spec),strict=True)
    with pytest.raises(ValueError):
        dns.configured(dict(dev,host="192.0.2.1"),strict=True)


def test_resolver_exact_name_family_and_status(monkeypatch):
    calls=[]
    def answers(name, port, family, st):
        calls.append((name,port,family,st))
        return [(family,st,6,"",("192.0.2.7",0))]
    monkeypatch.setattr(socket,"getaddrinfo",answers)
    r=monitor_worker.collect(job())[0]
    assert r["status"]=="match" and r["value"]>=0
    assert calls==[("service.example.test.",None,socket.AF_INET,socket.SOCK_STREAM)]
    assert monitor_worker.collect(dict(job(),expected="192.0.2.8"))[0]["status"]=="mismatch"
    with pytest.raises(ValueError):
        monitor_worker.collect(dict(job(),_r8_collector_site="branch"))
    assert len(calls)==2


def test_ipv6_and_resolver_failure_are_not_fake_up(monkeypatch):
    monkeypatch.setattr(socket,"getaddrinfo",lambda *a:[(socket.AF_INET6,socket.SOCK_STREAM,6,"",("2001:db8::7",0,0,0))])
    assert dns.collect(dict(job(),target="dns/aaaa",expected="2001:0db8::7"))["status"]=="match"
    def failure(code):
        def fail(*a):
            raise socket.gaierror(code,"fixture")
        return fail
    monkeypatch.setattr(socket,"getaddrinfo",failure(socket.EAI_NONAME))
    assert dns.collect(job())["status"]=="not_found"
    monkeypatch.setattr(socket,"getaddrinfo",failure(socket.EAI_AGAIN))
    assert dns.collect(job())["status"]=="unknown"
    monkeypatch.setattr(socket,"getaddrinfo",lambda *a:[])
    assert dns.collect(job())["status"]=="unknown"


def test_canonical_alert_history_and_recovery(console):
    m=setup(console.m); t=time.time()-40
    item=record(m,"match",t)
    assert item["values"]["availability"]=="up"
    record(m,"mismatch",t+10)
    assert svc.current(m,"dns-test",KIND,TARGET)["state"]=="down"
    assert m.db.active_operational_alert_for_correlation(KEY)
    record(m,"mismatch",t+20)
    r=sla.report(m,item["id"],t,t+20,now=t+20)
    assert r["seconds"]["DOWN"]==10
    record(m,"match",t+30)
    assert svc.current(m,"dns-test",KIND,TARGET)["state"]=="up"
    assert m.db.active_operational_alert_for_correlation(KEY) is None


def test_stop_admission_resume_and_independent_wait(console):
    m=setup(console.m);t=time.time()-40; item=record(m,"match",t)
    jobs={j["key"]:j for j in stop.saved_jobs(m,m.inv.get("dns-test"))}
    key=next(iter(jobs))
    approved=stop.preview(m,"dns-test")
    batch=stop.pause(m,approved,5,"fixture","admin",now=t+1)
    assert svc.current(m,"dns-test",KIND,TARGET,now=t+2)["state"]=="paused"
    a=policy.capture(m,jobs,{key},None,now=t+2,monotonic=100)
    b=policy.capture(m,jobs,{key},a,now=t+12,monotonic=110)
    assert (item["id"],"STOP_CHECK") in b[2]
    stop.resume(m,"dns-test",batch,"admin",now=t+13)
    assert svc.current(m,"dns-test",KIND,TARGET,now=t+14)["state"]=="unknown"
    a=policy.capture(m,jobs,set(),b,now=t+14,monotonic=112)
    b=policy.capture(m,jobs,set(),a,now=t+24,monotonic=122)
    assert (item["id"],"STOP_RECOVERY_WAIT") in b[2]
    record(m,"match",t+25)
    assert svc.current(m,"dns-test",KIND,TARGET)["state"]=="up"


def test_notification_hold_uses_exact_identity_and_queue(console,monkeypatch):
    m=setup(console.m);t=time.time()-20
    item=record(m,"match",t)
    batch=notify.pause(m,notify.preview(m,"sensor",item["id"]),5,"fixture","admin",now=t+1)
    record(m,"mismatch",t+2)
    calls=[]
    monkeypatch.setattr(oa.mailer,"resolve_auth",lambda *_:calls.append("auth") or (None,None))
    monkeypatch.setattr(oa.mailer,"send_mail",lambda *a,**k:calls.append("send") or (True,""))
    rows=m.alert_lifecycle.process_notifications(now=t+3)
    assert rows and rows[0]["attempts"]==0 and not calls
    assert notify.active(m,KEY,"dns-test",t+3)["batch"]==batch
    notify.resume(m,batch,"admin",now=t+4)
    rows=m.alert_lifecycle.process_notifications(now=t+65)
    assert rows[0]["state"]=="SENT" and calls==["auth","send"]


def test_context_change_and_unconfigured_or_remote_projection(console):
    m=setup(console.m);t=time.time()-10; item=record(m,"match",t)
    m.inv.upsert(name="dns-test",monitor_ports="dns-a=192.0.2.8")
    assert svc.current(m,"dns-test",KIND,TARGET)["state"]=="unknown"
    with pytest.raises(ValueError):
        notify.preview(m,"sensor",item["id"])
    with pytest.raises(ValueError):
        monitor.persist_results(m,m.inv.get("dns-test"),[result("bogus")])
    # Never create a new canonical DNS observation from an unsupported Site source.
    monitor.normalize_results(m,m.inv.get("dns-test"),[result("match")],source_key="site:fixture")
    assert m.channels.for_device("dns-test",KIND,TARGET)["observed_at"]==item["observed_at"]
    m.inv.upsert(name="dns-test",monitor_ports="")
    assert svc.current(m,"dns-test",KIND,TARGET)["state"]=="paused"


def test_scheduler_drain_and_hold(console):
    m=setup(console.m); record(m)
    calls=[]
    class Worker:
        expired=False
        def __init__(self,job):
            self.job=job;self.finished=False;calls.append(job)
        def done(self):
            return self.finished
        def result(self):
            return [result()]
        def stop(self):
            self.finished=True
    now=[0.]
    schedule=monitor_schedule.MonitorSchedule(m,60,clock=lambda:now[0],process_factory=Worker)
    try:
        schedule.tick()
        assert len(calls)==1 and calls[0]["kind"]=="dns"
        with pytest.raises(ValueError,match="drain"):
            stop.pause(m,stop.preview(m,"dns-test"),5,"fixture","admin")
        next(iter(schedule.active.values()))[1].finished=True
        schedule.tick()
        assert not schedule.active and schedule.status["completed"]==1
        batch=stop.pause(m,stop.preview(m,"dns-test"),5,"fixture","admin")
        now[0]=70;schedule.tick()
        assert len(calls)==1 and not schedule.active
        stop.resume(m,"dns-test",batch,"admin")
        schedule.tick()
        assert len(calls)==2
    finally:
        schedule.close()


def test_dns_scoped_stop_and_cadence_review(console):
    from netconfig import service_cadence
    m=setup(console.m); item=record(m)
    approved=service_cadence.preview(m,item["id"],120)
    service_cadence.apply(m,approved,"admin")
    assert service_cadence.effective_target(m,"dns-test","dns",TARGET)["seconds"]==120
    p=stop.scoped_preview(m,"sensor",item["id"])
    batch=stop.scoped_pause(m,p,5,"fixture","admin")
    assert svc.current(m,"dns-test",KIND,TARGET)["state"]=="paused"
    stop.scoped_resume(m,"sensor",item["id"],batch,"admin")
    assert svc.current(m,"dns-test",KIND,TARGET)["state"]=="unknown"


def test_manual_uses_existing_isolated_worker_contract(console,monkeypatch):
    m=setup(console.m)
    calls=[]
    class Worker:
        expired=False
        def __init__(self, job):
            calls.append(job)
        def done(self):
            return True
        def result(self):
            return [result()]
        def stop(self):
            raise AssertionError("Successful completed process should not be stopped again")
    monkeypatch.setattr(monitor_schedule,"CheckProcess",Worker)
    rows=monitor.run_device_checks(m,m.inv.get("dns-test"))
    assert len(rows)==1 and rows[0]["status"]=="match"
    assert calls[0]["hard_deadline"]==5
    assert svc.current(m,"dns-test",KIND,TARGET)["state"]=="up"
    batch=stop.pause(m,stop.preview(m,"dns-test"),5,"fixture","admin")
    with pytest.raises(ValueError):
        monitor.run_device_checks(m,m.inv.get("dns-test"))
    assert len(calls)==1
    stop.resume(m,"dns-test",batch,"admin")
