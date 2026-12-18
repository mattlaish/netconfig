"""Original NTF-02/04/05: actual retained evidence and approved scoped routes."""
import json
from datetime import datetime,timezone
import pytest
from netconfig import notification_policy as np, monitor_inheritance as inheritance
from test_parity05_notification_policy import active_case, config, transport, A, B, E
from test_parity04_azure_health import record, DEVICE, KIND, TARGET
from test_web_ux import console

def test_down_delay_requires_observed_duration(console,monkeypatch):
    m,t,item,alert=active_case(console,monkeypatch,down_delay_seconds=60)
    calls=transport(monkeypatch)
    rows=m.alert_lifecycle.process_notifications(now=t+1)
    assert rows[0]["state"]=="PENDING" and rows[0]["attempts"]==0
    assert "linked Down" in rows[0]["last_error"]
    rows=m.alert_lifecycle.process_notifications(now=t+61)
    assert rows[0]["attempts"]==0 and not calls
    record(m,"Unavailable",t+30)
    record(m,"Unavailable",t+60)
    rows=m.alert_lifecycle.process_notifications(now=t+121)
    assert rows[0]["state"]=="SENT" and len(calls)==1

def test_missing_history_breaks_chain(console,monkeypatch):
    m,t,item,alert=active_case(console,monkeypatch,down_delay_seconds=60)
    record(m,"Unavailable",t+30)
    record(m,"Unavailable",t+60)
    assert np.down_delay(m.alert_lifecycle,alert,t+61,60)=="ready"
    m.db.conn.execute("DELETE FROM sensor_channel_samples WHERE sensor_key=? AND observed_at=?",(item["id"],t+30))
    m.db.conn.commit()
    assert np.down_delay(m.alert_lifecycle,alert,t+61,60)=="wait"

def test_unknown_breaks_chain(console,monkeypatch):
    m,t,item,alert=active_case(console,monkeypatch,down_delay_seconds=60)
    # A history observation with missing authoritative evidence cannot be bridged.
    record(m,"Unavailable",t+30)
    record(m,"Unavailable",t+60)
    m.db.conn.execute("UPDATE sensor_channel_samples SET payload='{}' WHERE sensor_key=? AND observed_at=?",(item["id"],t+30))
    m.db.conn.commit()
    assert np.down_delay(m.alert_lifecycle,alert,t+61,60)=="wait"

def test_resolved_delayed_open_suppressed(console,monkeypatch):
    m,t,item,alert=active_case(console,monkeypatch,down_delay_seconds=60)
    calls=transport(monkeypatch)
    m.alert_lifecycle.process_notifications(now=t+1)
    record(m,t=t+15)
    rows=m.alert_lifecycle.process_notifications(now=t+61)
    openings=[row for row in rows if row["kind"]=="ALERT_OPEN"]
    assert openings and openings[0]["state"]=="SUPPRESSED"
    assert not any("Opened" in subject for _,subject,_ in calls)

def test_new_open_boundary(console,monkeypatch):
    m,t,item,alert=active_case(console,monkeypatch,down_delay_seconds=60)
    record(m,"Unavailable",t+30)
    record(m,"Unavailable",t+60)
    assert np.down_delay(m.alert_lifecycle,alert,t+61,60,since=t+1)=="wait"
    assert np.down_delay(m.alert_lifecycle,alert,t+61,60,since=t)=="ready"

def test_holiday_local_date_and_escalation(console,monkeypatch):
    p=config(console.m,monkeypatch,holidays={"2026-12-07":[B],"2026-12-08":[]})
    p=np.read(console.m.settings)
    stamp=datetime(2026,12,6,16,tzinfo=timezone.utc).timestamp()
    assert np.route(p,"ALERT_OPEN",stamp-1)==([A],"on-call")
    assert np.route(p,"ALERT_OPEN",stamp)==([B],"holiday")
    assert np.route(p,"ALERT_OPEN",stamp+86400)==([],"no matching holiday route")
    assert np.route(p,"ALERT_ESCALATION",stamp+86400)==([E],"escalation")

def test_scope_priority_and_stale_binding(console,monkeypatch):
    m,t,item,alert=active_case(console,monkeypatch,shifts=[])
    for group in ("root","leaf","unselected"):
        m.inv.add_group(group)
    m.inv.set_group_members("leaf",[DEVICE])
    m.inv.set_group_members("unselected",[DEVICE])
    for kind,name,parent in [("group","root",""),("group","leaf","root"),("device",DEVICE,"leaf")]:
        inheritance.apply(m,inheritance.preview(m,kind,name,parent,None),"fixture")
    dev=m.inv.get(DEVICE)
    dbind=np.scope_binding("device",DEVICE,dev["host"],dev["created"])
    def group(name):
        return np.scope_binding("group",name,m.db.conn.execute("SELECT created FROM groups WHERE name=?",(name,)).fetchone()[0])
    entries=[
        dict(scope="group",target="root",binding=group("root"),fallback=[E],down_delay_seconds=120),
        dict(scope="group",target="leaf",binding=group("leaf"),fallback=[A]),
        dict(scope="group",target="unselected",binding=group("unselected"),fallback=[]),
        dict(scope="device",target=DEVICE,binding=dbind,down_delay_seconds=30),
        dict(scope="sensor",target=item["id"],binding=np.scope_binding("sensor",item["id"],dbind,item["revision"]),fallback=[B])]
    config(m,monkeypatch,shifts=[],scope_overrides=entries)
    effective=np.effective(m,np.read(m.settings),alert)
    assert effective["fallback"]==[B] and effective["down_delay_seconds"]==30
    assert effective["scope_sources"]=={"fallback":"sensor:"+item["id"],"down_delay_seconds":"device:"+DEVICE}
    entries[-1]["binding"]="0"*64
    config(m,monkeypatch,shifts=[],scope_overrides=entries)
    effective=np.effective(m,np.read(m.settings),alert)
    assert effective["fallback"]==[A]
    assert effective["scope_sources"]["fallback"]=="group:leaf"
    # The chosen parent is authoritative, not all ordinary memberships.
    assert np.route(effective,"ALERT_OPEN",t)==([A],"fallback")

def test_scoped_fallback_real_outbox(console,monkeypatch):
    m,t,item,alert=active_case(console,monkeypatch,shifts=[])
    dev=m.inv.get(DEVICE)
    config(m,monkeypatch,shifts=[],scope_overrides=[dict(scope="device",target=DEVICE,
        binding=np.scope_binding("device",DEVICE,dev["host"],dev["created"]),fallback=[E])])
    calls=transport(monkeypatch)
    assert m.alert_lifecycle.process_notifications(now=t+1)[0]["state"]=="SENT"
    assert calls[0][0]==E

@pytest.mark.parametrize("change",[
    {"down_delay_seconds":-1},
    {"holidays":{"2026-02-30":[A]}},
    {"holidays":{"2026-12-07":["unapproved@example.test"]}},
    {"scope_overrides":[{"scope":"device","target":"a","binding":"0"*64,"fallback":["unapproved@example.test"]}]},
])
def test_invalid_extension(console,monkeypatch,change):
    config(console.m,monkeypatch,**change)
    with pytest.raises(ValueError):
        np.read(console.m.settings)

def test_web_preview_admin_read_only(console,monkeypatch):
    m,t,item,alert=active_case(console,monkeypatch,down_delay_seconds=60)
    calls=transport(monkeypatch)
    before=m.db.list_notifications()
    assert console.request("GET","/notification-policy",token=console.session("viewer"))[0]==403
    assert console.request("GET","/notification-policy")[0]==303
    code,headers,body=console.request("GET","/notification-policy?id="+str(alert["id"]),token=console.session())
    assert code==200 and headers["Cache-Control"]=="no-store"
    assert "Effective policy now" in body and "Down delay: 60 seconds" in body
    assert A in body and "evidence: wait" in body
    assert m.db.list_notifications()==before and not calls
    assert console.request("POST","/notification-policy",{"csrf":"ux-csrf"},token=console.session())[0] in {400,404,405}
    assert console.request("GET","/notification-policy?id=abc",token=console.session())[0]==400

def test_duplicate_latest_timestamp_rejected(console,monkeypatch):
    m,t,item,alert=active_case(console,monkeypatch,down_delay_seconds=60)
    record(m,"Unavailable",t+30)
    record(m,"Unavailable",t+60)
    assert np.down_delay(m.alert_lifecycle,alert,t+61,60)=="ready"
    m.db.conn.execute("INSERT INTO sensor_channel_samples(sample_id,sensor_key,schema_key,device,sensor_type,resource,observed_at,status,payload,observer) SELECT 'duplicate-fixture',sensor_key,schema_key,device,sensor_type,resource,observed_at,status,payload,observer FROM sensor_channel_samples WHERE sensor_key=? AND observed_at=?",(item["id"],t+60))
    m.db.conn.commit()
    assert np.down_delay(m.alert_lifecycle,alert,t+61,60)=="wait"

def test_holiday_deferral_does_not_attempt(console,monkeypatch):
    m,t,item,alert=active_case(console,monkeypatch)
    from zoneinfo import ZoneInfo
    day=datetime.fromtimestamp(t+1,ZoneInfo("Asia/Taipei")).date().isoformat()
    config(m,monkeypatch,holidays={day:[]})
    calls=transport(monkeypatch)
    row=m.alert_lifecycle.process_notifications(now=t+1)[0]
    assert row["state"]=="PENDING" and row["attempts"]==0 and "holiday" in row["last_error"]
    assert not calls
    day=datetime.fromtimestamp(t+61,ZoneInfo("Asia/Taipei")).date().isoformat()
    config(m,monkeypatch,holidays={day:[B]})
    assert m.alert_lifecycle.process_notifications(now=t+61)[0]["state"]=="SENT"
    assert calls[0][0]==B

def test_missing_current_anchor_fails_closed(console,monkeypatch):
    m,t,item,alert=active_case(console,monkeypatch,down_delay_seconds=60)
    record(m,"Unavailable",t+30)
    record(m,"Unavailable",t+60)
    m.db.conn.execute("DELETE FROM sensor_channel_samples WHERE sensor_key=? AND observed_at=?",(item["id"],t+60))
    m.db.conn.commit()
    assert np.down_delay(m.alert_lifecycle,alert,t+61,60)=="wait"

def test_no_availability_evidence_does_not_count_alert_age(console,monkeypatch):
    m,t,item,alert=active_case(console,monkeypatch,down_delay_seconds=60)
    m.settings["optional_availability_reports"]=False
    record(m,"Unavailable",t+30)
    record(m,"Unavailable",t+60)
    assert np.down_delay(m.alert_lifecycle,alert,t+61,60)=="wait"
