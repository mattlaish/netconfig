"""Opt-in original NTF-03/05/09: bounded outbox follow-up and on-call routing."""
import json,time
from datetime import datetime,timezone
import pytest
from netconfig import notification_policy as np, operational_alerts as oa, mailer
from netconfig import notification_pauses as notify
from test_parity04_azure_health import setup, record, DEVICE, KIND, TARGET, KEY
from test_web_ux import console

A="oncall@example.test"; B="backup@example.test"; E="escalation@example.test"

def config(m,monkeypatch,**overrides):
    m.settings.update(smtp_to=",".join([A,B,E]),monitor_poll_interval=600,
                      operational_notifications_enabled=True)
    data={"repeat_seconds":60,"max_repeats":2,"escalation_seconds":120,
          "timezone":"Asia/Taipei","shifts":[{"days":list(range(1,8)),
          "start":"00:00","end":"24:00","recipients":[A]}],
          "fallback":[B],"escalation_recipients":[E]}
    data.update(overrides)
    monkeypatch.setenv(np.ENV,json.dumps(data))
    return data

def transport(monkeypatch):
    calls=[]
    monkeypatch.setattr(oa.mailer,"resolve_auth",lambda *_:(None,None))
    monkeypatch.setattr(oa.mailer,"send_mail",lambda settings,subject,body,**kwargs:
                        calls.append((settings["smtp_to"],subject,body)) or (True,""))
    return calls

def active_case(console,monkeypatch,**overrides):
    m=setup(console.m,monkeypatch)
    config(m,monkeypatch,**overrides)
    t=time.time()-300
    record(m,t=t-10);item=record(m,"Unavailable",t)
    alert=m.db.active_operational_alert_for_correlation(KEY)
    assert alert
    return m,t,item,alert

def test_oncall_repeat_escalation_and_ack(console,monkeypatch):
    m,t,item,alert=active_case(console,monkeypatch)
    calls=transport(monkeypatch)
    rows=m.alert_lifecycle.process_notifications(now=t+1)
    assert rows[0]["state"]=="SENT" and calls[0][0]==A
    assert not m.alert_lifecycle.process_notifications(now=t+60)
    rows=m.alert_lifecycle.process_notifications(now=t+61)
    assert rows[0]["kind"]=="ALERT_REMINDER" and rows[0]["state"]=="SENT"
    assert not m.alert_lifecycle.process_notifications(now=t+61)
    rows=m.alert_lifecycle.process_notifications(now=t+121)
    assert rows[0]["kind"]=="ALERT_ESCALATION" and rows[0]["state"]=="SENT"
    assert [x[0] for x in calls]==[A,A,E]
    m.alert_lifecycle.acknowledge(alert["id"],"admin",now=t+122)
    assert not m.alert_lifecycle.process_notifications(now=t+240)
    assert len(calls)==3
    assert len(m.alert_lifecycle.list())==1

def test_followup_bounded_and_recovery(console,monkeypatch):
    m,t,item,alert=active_case(console,monkeypatch,escalation_seconds=0,escalation_recipients=[])
    calls=transport(monkeypatch)
    for off in (1,61,121,181,241):
        m.alert_lifecycle.process_notifications(now=t+off)
    assert len(calls)==3
    assert sum(r["kind"]=="ALERT_REMINDER" for r in m.db.list_notifications())==2
    record(m,t=t+250)
    m.alert_lifecycle.process_notifications(now=t+251)
    assert calls[-1][0]==A and "Resolved" in calls[-1][1]
    assert not m.db.active_operational_alert_for_correlation(KEY)

def test_pending_ack_is_suppressed(console,monkeypatch):
    m,t,item,alert=active_case(console,monkeypatch)
    calls=transport(monkeypatch)
    m.alert_lifecycle.process_notifications(now=t+1)
    p=np.read(m.settings)
    queued=np.queue_due(m.alert_lifecycle,p,t+61)
    assert len(queued)==1 and not np.queue_due(m.alert_lifecycle,p,t+61)
    m.alert_lifecycle.acknowledge(alert["id"],"admin",now=t+62)
    rows=m.alert_lifecycle.process_notifications(now=t+63)
    assert rows[0]["state"]=="SUPPRESSED" and rows[0]["attempts"]==0
    assert len(calls)==1

def test_pause_and_resume_do_not_consume_attempts(console,monkeypatch):
    m,t,item,alert=active_case(console,monkeypatch)
    calls=transport(monkeypatch)
    m.alert_lifecycle.process_notifications(now=t+1)
    queued=np.queue_due(m.alert_lifecycle,np.read(m.settings),t+61)
    batch=notify.pause(m,notify.preview(m,"sensor",item["id"]),5,"fixture","admin",now=t+62)
    rows=m.alert_lifecycle.process_notifications(now=t+63)
    assert rows[0]["state"]=="PENDING" and rows[0]["attempts"]==0
    assert len(calls)==1
    notify.resume(m,batch,"admin",now=t+64)
    rows=m.alert_lifecycle.process_notifications(now=t+123)
    assert rows[0]["state"]=="SENT" and len(calls)==2

def test_no_matching_shift_visible_defer(console,monkeypatch):
    m,t,item,alert=active_case(console,monkeypatch,shifts=[],fallback=[])
    calls=transport(monkeypatch)
    rows=m.alert_lifecycle.process_notifications(now=t+1)
    assert rows[0]["attempts"]==0 and rows[0]["state"]=="PENDING"
    assert "No matching on-call route" in rows[0]["last_error"] and not calls
    config(m,monkeypatch,shifts=[],fallback=[B])
    rows=m.alert_lifecycle.process_notifications(now=t+61)
    assert rows[0]["state"]=="SENT" and calls[0][0]==B

def test_invalid_policy_fails_closed(console,monkeypatch):
    m,t,item,alert=active_case(console,monkeypatch)
    calls=transport(monkeypatch)
    monkeypatch.setenv(np.ENV,"{bad json")
    rows=m.alert_lifecycle.process_notifications(now=t+1)
    assert rows[0]["attempts"]==0 and rows[0]["state"]=="PENDING"
    assert "policy invalid" in rows[0]["last_error"] and not calls

def test_removed_policy_does_not_send_queued_followup(console,monkeypatch):
    m,t,item,alert=active_case(console,monkeypatch)
    calls=transport(monkeypatch)
    m.alert_lifecycle.process_notifications(now=t+1)
    assert np.queue_due(m.alert_lifecycle,np.read(m.settings),t+61)
    monkeypatch.delenv(np.ENV)
    rows=m.alert_lifecycle.process_notifications(now=t+62)
    assert rows[0]["state"]=="SUPPRESSED" and len(calls)==1

def test_timezone_and_no_new_recipient(console,monkeypatch):
    m=console.m
    data=config(m,monkeypatch,shifts=[{"days":[1],"start":"09:00","end":"17:00","recipients":[A]}])
    p=np.read(m.settings)
    mon=datetime(2026,12,7,1,0,tzinfo=timezone.utc).timestamp()
    assert np.route(p,"ALERT_OPEN",mon)==([A],"on-call")
    assert np.route(p,"ALERT_OPEN",mon-1)==([B],"fallback")
    assert np.route(p,"ALERT_ESCALATION",mon)==([E],"escalation")
    for updates in [
        {"fallback":["not-allowed@example.test"]},
        {"shifts":data["shifts"]*2},
        {"max_repeats":4},
        {"escalation_seconds":1},
        {"timezone":"not/a/zone"},
        {"shifts":[{"days":[1],"start":"22:00","end":"06:00","recipients":[A]}]}]:
        monkeypatch.setenv(np.ENV,json.dumps(dict(data,**updates)))
        with pytest.raises(ValueError):
            np.read(m.settings)

def test_partial_smtp_refusal_is_terminal(console,monkeypatch):
    m,t,item,alert=active_case(console,monkeypatch)
    monkeypatch.setattr(oa.mailer,"resolve_auth",lambda *_:(None,None))
    monkeypatch.setattr(oa.mailer,"send_mail",lambda *a,**k:(False,mailer.PARTIAL_ACCEPTANCE))
    rows=m.alert_lifecycle.process_notifications(now=t+1)
    assert rows[0]["state"]=="FAILED" and rows[0]["attempts"]==1
    assert "partial recipient" in rows[0]["last_error"]
    assert not m.alert_lifecycle.process_notifications(now=t+300)

def test_actual_mailer_partial_response():
    class SMTP:
        def __init__(self,*a,**kw):
            pass
        def ehlo(self):
            pass
        def send_message(self,msg):
            return {B:(550,b"refused")}
        def quit(self):
            pass
    ok,msg=mailer.send_mail({"smtp_host":"localhost","smtp_to":A+","+B,"smtp_starttls":False},"fixture","body",_smtp=SMTP)
    assert not ok and msg==mailer.PARTIAL_ACCEPTANCE

def test_notification_off(console,monkeypatch):
    m,t,item,alert=active_case(console,monkeypatch)
    calls=transport(monkeypatch)
    m.settings["operational_notifications_enabled"]=False
    assert not m.alert_lifecycle.process_notifications(now=t+1) and not calls

def test_changed_policy_rechecks_pending_interval(console,monkeypatch):
    m,t,item,alert=active_case(console,monkeypatch)
    calls=transport(monkeypatch)
    m.alert_lifecycle.process_notifications(now=t+1)
    assert np.queue_due(m.alert_lifecycle,np.read(m.settings),t+61)
    config(m,monkeypatch,repeat_seconds=180)
    rows=m.alert_lifecycle.process_notifications(now=t+62)
    assert rows[0]["state"]=="SUPPRESSED" and len(calls)==1
