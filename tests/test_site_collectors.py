"""Site ownership, replay, expiry and finite offline collection."""
import time
import pytest
from test_web_ux import console as console_fixture, _device
from netconfig.site_collectors import Sites, assigned_devices
from netconfig.site_agent import Spool, Agent, validate_config, _exchange
from netconfig.monitor_schedule import MonitorSchedule
from netconfig import icmp
from test_monitor_schedule import Process

console=console_fixture


def setup(console):
    console.m.settings["optional_site_collectors"]=True
    _device(console.m,"remote","127.0.0.1",device_type="system",monitor_ports="tcp/25")
    site=Sites(console.m)
    config=site.configure("branch","Branch",["remote"],"tester")
    return site,{**config,"instance":"a"*32,"controller":"http://127.0.0.1"}


def sample(job,seq=1,ts=None):
    return {"seq":seq,"key":job["key"],"observed_at":time.time() if ts is None else ts,
            "rows":[{"kind":"port","target":"tcp/25","status":"open","value":1,"detail":""}]}


def ping_setup(console, host="192.0.2.25", *, service=True, packets=4, interval=10, timeout_ms=1000):
    m=console.m
    m.settings["optional_site_collectors"]=True
    m.settings["optional_icmp_checks"]=True
    _device(m,"remote",host,device_type="system",monitor_ports="tcp/25" if service else "")
    m.ping.configure("remote",enabled=True,packets=packets,interval_seconds=interval,timeout_ms=timeout_ms)
    site=Sites(m)
    config=site.configure("branch","Branch",["remote"],"tester")
    cfg={**config,"instance":"a"*32,"controller":"http://127.0.0.1"}
    assignment=site.assignment(cfg["site"],cfg["token"],cfg["instance"])
    ping=next(job for job in assignment["jobs"] if job["kind"]=="ping")
    return site,cfg,ping


def ping_sample(job, seq=1, ts=None, text=None, code=1):
    row=icmp.parse_output(text or (
        "64 bytes from 192.0.2.25: icmp_seq=1 ttl=64 time=2.0 ms\n"
        "64 bytes from 192.0.2.25: icmp_seq=2 ttl=64 time=4.0 ms\n"
        "4 packets transmitted, 2 received, 50% packet loss, time 600ms\n"
        "rtt min/avg/max/mdev = 2.000/3.000/4.000/1.000 ms"
    ),code,job["packets"])
    return {"seq":seq,"key":job["key"],"observed_at":time.time() if ts is None else ts,"rows":[row]}


def test_default_off_does_not_create_site_tables_and_api_refuses(console):
    assert console.request("GET","/api/v1/site-collector/assignment")[0]==403
    with pytest.raises(ValueError,match="is off"):
        Sites(console.m).all()
    assert not assigned_devices(console.m)


def test_assignment_scope_pairing_and_central_poller_ownership(console):
    site,cfg=setup(console)
    assignment=site.assignment(cfg["site"],cfg["token"],cfg["instance"])
    assert len(assignment["jobs"])==1 and assignment["jobs"][0]["device"]=="remote"
    assert not {"secret_ref","snmp_ref"} & assignment["jobs"][0].keys()
    with pytest.raises(PermissionError):
        site.assignment(cfg["site"],cfg["token"],"b"*32)
    with pytest.raises(PermissionError):
        site.assignment(cfg["site"],"wrong",cfg["instance"])
    schedule=MonitorSchedule(console.m,60,process_factory=Process)
    schedule.tick()
    assert not schedule.active
    console.m.settings["optional_site_collectors"]=False
    assert assigned_devices(console.m)=={"remote"}
    schedule.close()


@pytest.mark.parametrize("host",["192.0.2.25","2001:db8::25"])
def test_site_assignment_includes_ipv4_and_ipv6_ping_and_never_central_probe(console,host):
    site,cfg,job=ping_setup(console,host)
    assert job["host"]==host and job["target"]=="icmp" and job["packets"]==4
    assert console.m.ping.active("remote")
    assert console.m.ping.jobs()==[]
    assert console.m.ping.current("remote")["state"]=="unknown"
    with pytest.raises(ValueError,match="site collector"):
        console.m.ping.run_now("remote")


def test_site_heartbeat_lease_and_ping_profile_interval_are_independent(console):
    site,cfg,job=ping_setup(console,service=False,interval=300)
    observed=time.time()-1
    site.ingest(cfg["site"],cfg["token"],cfg["instance"],
                {"generation":cfg["generation"],"samples":[ping_sample(job,ts=observed)]})
    later=observed+180
    console.m.db.conn.execute(
        "UPDATE site_collectors SET heartbeat=? WHERE site=?",(later,cfg["site"])
    )
    console.m.db.conn.commit()
    assert console.m.ping.current("remote",now=later)["state"]=="up"
    assert console.m.ping.current("remote",now=later+121)["state"]=="unknown"


def test_ping_only_device_can_be_assigned_and_site_result_uses_shared_channel_identity(console):
    site,cfg,job=ping_setup(console,service=False)
    assert job["kind"]=="ping"
    observed=time.time()-2
    payload={"generation":cfg["generation"],"samples":[ping_sample(job,ts=observed)]}
    assert site.ingest(cfg["site"],cfg["token"],cfg["instance"],payload)=={"ack":1}
    item=console.m.channels.for_device("remote")
    assert item["sensor_type"]=="network.ping" and item["resource"]=="icmp"
    assert item["observed_at"]==observed
    assert item["context_key"]==job["key"]
    assert item["source_key"]==f"site:branch:{cfg['generation']}:{cfg['instance']}"
    assert item["observer"]=="site:branch"
    assert item["values"]["sent"]==4 and item["values"]["received"]==2
    assert item["values"]["loss"]==50 and item["values"]["latency"]==3
    assert console.m.ping.current("remote")["state"]=="up"
    history=console.m.channels.history(item["id"])
    assert len(history["samples"])==1
    assert history["samples"][0]["observed_at"]==observed
    assert history["samples"][0]["observer"]=="site:branch"
    sensor=console.m.db.conn.execute(
        "SELECT status,updated_at FROM sensors WHERE sensor_type='network.ping' AND device='remote'"
    ).fetchone()
    assert sensor and sensor["status"]=="WARNING" and sensor["updated_at"]==observed
    alerts=console.m.alert_lifecycle.list(device="remote")
    assert len(alerts)==1 and alerts[0]["severity"]=="WARNING" and alerts[0]["state"]=="OPEN"


def test_ping_replay_is_idempotent_and_projection_retry_keeps_original_source(console,monkeypatch):
    site,cfg,job=ping_setup(console,service=False)
    observed=time.time()-2
    payload={"generation":cfg["generation"],"samples":[ping_sample(job,ts=observed)]}
    original=__import__("netconfig.monitor",fromlist=["normalize_results"]).normalize_results
    attempts=[0]
    def interrupted(*args,**kwargs):
        original(*args,**kwargs)
        attempts[0]+=1
        if attempts[0]==1:
            raise RuntimeError("simulated crash after Channel commit")
    monkeypatch.setattr("netconfig.site_collectors.monitor.normalize_results",interrupted)
    with pytest.raises(RuntimeError,match="simulated crash"):
        site.ingest(cfg["site"],cfg["token"],cfg["instance"],payload)
    # Raw receipt is durable, but every derived write and pending clear rolls back.
    assert console.m.db.conn.execute("SELECT COUNT(*) FROM sensor_channel_samples").fetchone()[0]==0
    assert len(console.m.db.result_history("remote"))==1
    assert console.m.db.conn.execute("SELECT projection FROM site_collectors WHERE site='branch'").fetchone()[0]!='{}'
    monkeypatch.setattr("netconfig.site_collectors.monitor.normalize_results",original)
    site.project("branch")
    assert console.m.db.conn.execute("SELECT COUNT(*) FROM sensor_channel_samples").fetchone()[0]==1
    assert console.m.channels.for_device("remote")["observed_at"]==observed
    assert site.ingest(cfg["site"],cfg["token"],cfg["instance"],payload)=={"ack":1}
    assert console.m.db.conn.execute("SELECT COUNT(*) FROM sensor_channel_samples").fetchone()[0]==1
    assert len(console.m.alert_lifecycle.list(device="remote"))==1


def test_ping_result_validation_rejects_mismatched_counts_before_any_write(console):
    site,cfg,job=ping_setup(console,service=False)
    bad=ping_sample(job)
    bad["rows"][0]["values"]["sent"]=3
    with pytest.raises(ValueError,match="packet count"):
        site.ingest(cfg["site"],cfg["token"],cfg["instance"],
                    {"generation":cfg["generation"],"samples":[bad]})
    assert not console.m.db.result_history("remote")
    assert console.m.db.conn.execute("SELECT COUNT(*) FROM sensor_channel_samples").fetchone()[0]==0


def test_offline_ping_replay_is_saved_as_history_only_without_becoming_current_or_alerting(console):
    site,cfg,job=ping_setup(console,service=False)
    now=time.time()
    payload={"generation":cfg["generation"],"samples":[
        ping_sample(job,seq=1,ts=now-300),
        ping_sample(job,seq=2,ts=now-240),
    ]}
    assert site.ingest(cfg["site"],cfg["token"],cfg["instance"],payload)=={"ack":2}
    item=console.m.channels.for_device("remote")
    assert item and item["status"]=="UNKNOWN" and item["observed_at"]==now-240
    assert console.m.ping.current("remote")["state"]=="unknown"
    history=console.m.channels.history(item["id"])
    assert len(history["samples"])==2
    assert all(sample["status"]=="UNKNOWN" and sample["history_only"] for sample in history["samples"])
    assert [sample["observed_at"] for sample in history["samples"]]==[now-300,now-240]
    assert not console.m.db.conn.execute(
        "SELECT 1 FROM sensors WHERE sensor_type='network.ping' AND device='remote'"
    ).fetchone()
    assert not console.m.alert_lifecycle.list(device="remote")
    assert site.ingest(cfg["site"],cfg["token"],cfg["instance"],payload)=={"ack":2}
    assert console.m.db.conn.execute("SELECT COUNT(*) FROM sensor_channel_samples").fetchone()[0]==2


def test_expired_pending_ping_projection_is_preserved_as_history_only(console):
    import json

    site,cfg,job=ping_setup(console,service=False)
    observed=time.time()-300
    item={"device":"remote","at":observed,"rows":[icmp.parse_output(
        "4 packets transmitted, 0 received, 100% packet loss, time 600ms",1,4)],
        "token":cfg["generation"]+":9"}
    console.m.db.conn.execute(
        "UPDATE site_collectors SET projection=? WHERE site=?",
        (json.dumps({job["key"]:item}),cfg["site"]),
    )
    console.m.db.conn.commit()
    site.project(cfg["site"])
    channel=console.m.channels.for_device("remote")
    assert channel and channel["status"]=="UNKNOWN"
    assert console.m.ping.current("remote")["state"]=="unknown"
    history=console.m.channels.history(channel["id"])["samples"]
    assert len(history)==1 and history[0]["history_only"]
    assert history[0]["observed_at"]==observed


def test_pending_ping_from_old_profile_cannot_become_current_after_reconfiguration(console):
    import json

    site,cfg,job=ping_setup(console,service=False)
    observed=time.time()-1
    item={"device":"remote","at":observed,"rows":[ping_sample(job)["rows"][0]],
          "token":cfg["generation"]+":10"}
    console.m.ping.configure("remote",enabled=True,packets=5,interval_seconds=10)
    console.m.db.conn.execute(
        "UPDATE site_collectors SET projection=? WHERE site=?",
        (json.dumps({job["key"]:item}),cfg["site"]),
    )
    console.m.db.conn.commit()
    site.project(cfg["site"])
    channel=console.m.channels.for_device("remote")
    assert channel and channel["status"]=="UNKNOWN"
    assert console.m.ping.current("remote")["state"]=="unknown"
    history=console.m.channels.history(channel["id"])["samples"]
    assert len(history)==1 and history[0]["history_only"]
    assert not console.m.db.conn.execute(
        "SELECT 1 FROM sensors WHERE sensor_type='network.ping' AND device='remote'"
    ).fetchone()


def test_ping_feature_gate_and_release_return_ownership_to_central(console):
    m=console.m
    m.settings["optional_site_collectors"]=True
    _device(m,"remote","192.0.2.25",device_type="system",monitor_ports="tcp/25")
    site=Sites(m)
    cfg=site.configure("branch","Branch",["remote"],"tester")
    assert not any(job["kind"]=="ping" for job in site.assignment(cfg["site"],cfg["token"],"a"*32)["jobs"])
    m.settings["optional_icmp_checks"]=True
    m.ping.configure("remote",enabled=True)
    assignment=site.assignment(cfg["site"],cfg["token"],"a"*32)
    assert any(job["kind"]=="ping" for job in assignment["jobs"])
    site.configure("branch","Branch",["remote"],"tester")
    with pytest.raises(PermissionError):
        site.assignment(cfg["site"],cfg["token"],"a"*32)
    new=site.all()[0]
    assert new["generation"]!=cfg["generation"]
    site.release("branch","tester")
    assert "remote" not in assigned_devices(m)
    assert any(job["device"]=="remote" for job in m.ping.jobs())


def test_disabling_icmp_stops_assignment_but_drains_already_queued_ping_as_history(console):
    site,cfg,job=ping_setup(console,service=False)
    m=console.m
    m.settings["optional_icmp_checks"]=False
    assert not any(item["kind"]=="ping" for item in site.assignment(
        cfg["site"],cfg["token"],cfg["instance"])["jobs"])
    observed=time.time()-1
    payload={"generation":cfg["generation"],"samples":[ping_sample(job,ts=observed)]}
    assert site.ingest(cfg["site"],cfg["token"],cfg["instance"],payload)=={"ack":1}
    item=m.channels.for_device("remote")
    assert item and item["status"]=="UNKNOWN"
    assert m.ping.current("remote")["state"]=="paused"
    history=m.channels.history(item["id"])["samples"]
    assert len(history)==1 and history[0]["history_only"]
    assert not m.alert_lifecycle.list(device="remote")


def test_ping_worker_passes_ipv4_and_ipv6_to_the_existing_icmp_adapter(monkeypatch):
    from netconfig.monitor_worker import collect

    seen=[]
    def check(host,**kwargs):
        seen.append((host,kwargs))
        return icmp.parse_output(
            "4 packets transmitted, 0 received, 100% packet loss, time 600ms",1,kwargs["count"]
        )
    monkeypatch.setattr(icmp,"check",check)
    for host in ("192.0.2.25","2001:db8::25"):
        job={"kind":"ping","host":host,"target":"icmp","packets":4,"timeout_ms":1000,"hard_deadline":20}
        rows=collect(job)
        assert rows[0]["kind"]=="ping" and rows[0]["status"]=="down"
    assert [host for host,_ in seen]==["192.0.2.25","2001:db8::25"]


def test_ping_agent_uses_profile_interval_and_extended_bounded_deadline(tmp_path):
    from netconfig.site_agent import _job_deadline,_job_interval,_validate_assignment_jobs
    from netconfig.ping_monitor import job_for

    job=job_for({"name":"remote","host":"2001:db8::25"},
                {"packets":10,"interval_seconds":300,"timeout_ms":5000})
    assert _job_interval(job,60)==300
    assert _job_deadline(job)==67
    assert _validate_assignment_jobs([job])=={job["key"]:job}
    bad=dict(job,timeout_ms=5001)
    with pytest.raises(ValueError):
        _validate_assignment_jobs([bad])


def test_ping_agent_spools_offline_result_then_retries_to_the_same_channel_once(console,tmp_path):
    site,cfg,_job=ping_setup(console,service=False)
    # Rotate the pairing so the new agent's persistent installation identity is
    # the first identity admitted for this generation.
    rotated=site.configure("branch","Branch",["remote"],"tester")
    cfg={**rotated,"controller":"http://127.0.0.1"}
    spool=Spool(tmp_path/"ping-spool.db",cfg["generation"])
    now=[0.0]
    offline=[False]

    class PingProcess:
        def __init__(self,job):
            self.job=job
            self.finished=False
            self.killed=False
        def done(self):
            return self.finished or self.killed
        def result(self):
            return [icmp.parse_output(
                "64 bytes from 192.0.2.25: icmp_seq=1 ttl=64 time=2.0 ms\n"
                "64 bytes from 192.0.2.25: icmp_seq=2 ttl=64 time=4.0 ms\n"
                "4 packets transmitted, 2 received, 50% packet loss, time 600ms\n"
                "rtt min/avg/max/mdev = 2.000/3.000/4.000/1.000 ms",1,4)]
        def stop(self):
            self.killed=True

    def transport(config,method,payload=None):
        if offline[0]:
            raise OSError("offline")
        if method=="GET":
            return site.assignment(config["site"],config["token"],config["instance"])
        return site.ingest(config["site"],config["token"],config["instance"],payload)

    agent=Agent(cfg,spool,clock=lambda:now[0],transport=transport,process_factory=PingProcess)
    try:
        agent.tick()
        key=next(iter(agent.active))
        process=agent.active[key][0]
        assert process.job["hard_deadline"]==20
        assert agent.due[key]==10
        process.finished=True
        now[0]=1
        agent.tick()
        assert spool.pending()==1
        offline[0]=True
        now[0]=31
        agent.tick()
        assert spool.pending()==1
        offline[0]=False
        now[0]=36
        agent.tick()
        assert spool.pending()==0
        item=console.m.channels.for_device("remote")
        assert item and item["observer"]=="site:branch"
        assert len(console.m.channels.history(item["id"])["samples"])==1
        assert console.m.ping.current("remote")["state"]=="up"
    finally:
        agent.close()
        spool.close()


def test_site_pages_identify_remote_ping_and_do_not_offer_central_check(console):
    site,cfg,job=ping_setup(console,service=False)
    status,_,page=console.request("GET","/device?name=remote",token=console.session())
    assert status==200
    assert "Checks run from the assigned site collector" in page
    assert "Check Ping now" not in page
    status,_,page=console.request("GET","/sites",token=console.session())
    assert status==200 and "remote" in page and "IPv4/IPv6 Ping" in page


def test_replay_is_idempotent_and_saved_history_uses_original_timestamp(console):
    site,cfg=setup(console)
    job=site.assignment(cfg["site"],cfg["token"],cfg["instance"])["jobs"][0]
    observed=time.time()-2
    payload={"generation":cfg["generation"],"samples":[sample(job,ts=observed)]}
    assert site.ingest(cfg["site"],cfg["token"],cfg["instance"],payload)=={"ack":1}
    assert site.ingest(cfg["site"],cfg["token"],cfg["instance"],payload)=={"ack":1}
    rows=console.m.db.result_history("remote")
    assert len(rows)==1 and rows[0]["ts"]==observed
    row=console.m.db.conn.execute("SELECT status FROM sensors WHERE device='remote'").fetchone()
    assert row["status"]=="OK"


def test_offline_old_results_do_not_turn_current_state_up_and_expired_samples_are_not_kept(console):
    site,cfg=setup(console)
    job=site.assignment(cfg["site"],cfg["token"],cfg["instance"])["jobs"][0]
    payload={"generation":cfg["generation"],"samples":[sample(job,1,time.time()-3600),
                                                    sample(job,2,time.time()-8*86400)]}
    site.ingest(cfg["site"],cfg["token"],cfg["instance"],payload)
    assert len(console.m.db.result_history("remote"))==1
    assert not console.m.db.conn.execute("SELECT * FROM sensors WHERE device='remote'").fetchone()


def test_assignments_are_unique_and_rotation_revokes_previous_collector(console):
    site,cfg=setup(console)
    with pytest.raises(ValueError,match="another site"):
        site.configure("another","Another",["remote"],"tester")
    assert len(site.all())==1
    site.configure("branch","Branch",["remote"],"tester")
    with pytest.raises(PermissionError):
        site.assignment(cfg["site"],cfg["token"],cfg["instance"])
    site.release("branch","tester")
    assert assigned_devices(console.m)==set()


def test_invalid_batches_fail_before_writing_any_rows(console):
    site,cfg=setup(console)
    job=site.assignment(cfg["site"],cfg["token"],cfg["instance"])["jobs"][0]
    bad=sample(job,2)
    bad["rows"][0]["value"]=float("nan")
    with pytest.raises(ValueError):
        site.ingest(cfg["site"],cfg["token"],cfg["instance"],
                    {"generation":cfg["generation"],"samples":[sample(job),bad]})
    assert not console.m.db.result_history("remote")


def test_real_loopback_collector_http_protocol_is_scoped_and_off_is_enforced(console):
    site,cfg=setup(console)
    cfg["controller"]="http://127.0.0.1:"+str(console.server.server_address[1])
    response=_exchange({"config":cfg,"method":"GET"})
    assert len(response["jobs"])==1
    reply=_exchange({"config":cfg,"method":"POST","payload":{
        "generation":cfg["generation"],"samples":[sample(response["jobs"][0])],"dropped":4}})
    assert reply=={"ack":1} and site.all()[0]["dropped"]==4
    console.m.settings["optional_site_collectors"]=False
    assert _exchange({"config":cfg,"method":"GET"})=={"http_error":403}
    assert console.request("GET","/sites",token=console.session("viewer"))[0]==403


def test_spool_survives_restart_and_sequences_never_reset_after_ack(tmp_path):
    path=tmp_path/"spool.db"
    spool=Spool(path,"generation")
    instance=spool.instance
    spool.append("job",[{"kind":"port"}],time.time())
    assert spool.batch()[0]["seq"]==1
    spool.close()
    spool=Spool(path,"generation")
    assert spool.instance==instance and spool.pending()==1
    spool.acknowledge(1)
    spool.append("job",[{"kind":"port"}],time.time())
    assert spool.batch()[0]["seq"]==2
    spool.close()
    with pytest.raises(ValueError,match="setup changed"):
        Spool(path,"new")


def test_agent_stops_after_access_expires_and_keeps_unsent_results(console,tmp_path):
    site,cfg=setup(console)
    spool=Spool(tmp_path/"spool.db",cfg["generation"])
    now=[0.0]
    offline=[False]
    def transport(config,method,payload=None):
        if offline[0]:
            raise OSError("offline")
        if method=="GET":
            return site.assignment(config["site"],config["token"],config["instance"])
        return site.ingest(config["site"],config["token"],config["instance"],payload)
    agent=Agent(cfg,spool,clock=lambda:now[0],transport=transport,process_factory=Process)
    try:
        agent.tick()
        assert len(agent.active)==1
        next(iter(agent.active.values()))[0].finished=True
        now[0]=1
        agent.tick()
        assert spool.pending()==1
        offline[0]=True
        now[0]=130
        agent.tick()
        assert not agent.active and spool.pending()==1 and not agent.jobs
        assert "Paused" in agent.status["state"]
    finally:
        agent.close()
        spool.close()


@pytest.mark.parametrize("url",["http://192.0.2.1","https://user:pw@example.test","https://example.test/?q=1"])
def test_agent_refuses_insecure_or_credentialed_controller_urls(url):
    with pytest.raises(ValueError):
        validate_config({"controller":url,"site":"x","token":"x","generation":"x"})


def test_agent_drains_backlog_promptly_instead_of_limiting_saves_to_one_batch_each_30_seconds(tmp_path):
    cfg={"site":"branch","token":"token","generation":"generation","controller":"http://127.0.0.1"}
    spool=Spool(tmp_path/"spool.db","generation")
    for _index in range(100):
        spool.append("job",[{"kind":"port","target":"tcp/25","status":"open"}],time.time())
    now=[0.0]
    gets=[]
    def transport(config,method,payload=None):
        if method=="GET":
            gets.append(now[0])
            return {"generation":"generation","last_seq":0,"interval":60,"lease_seconds":120,
                    "jobs":[{"key":"job","kind":"port","target":"tcp/25"}]}
        return {"ack":max((r["seq"] for r in payload["samples"]),default=0)}
    agent=Agent(cfg,spool,clock=lambda:now[0],transport=transport,process_factory=Process)
    try:
        agent.tick()
        assert spool.pending()==50
        now[0]=1
        agent.tick()
        assert spool.pending()==0 and gets==[0]
    finally:
        agent.close()
        spool.close()


def test_full_spool_pauses_new_checks_and_counts_missed_intervals(tmp_path,monkeypatch):
    from netconfig import site_agent
    monkeypatch.setattr(site_agent,"MAX_ROWS",3)
    cfg={"site":"branch","token":"token","generation":"generation","controller":"http://127.0.0.1"}
    spool=Spool(tmp_path/"spool.db","generation")
    for _index in range(3):
        assert spool.append("job",[{"kind":"port"}],time.time())
    now=[0.0]
    def transport(config,method,payload=None):
        if method=="GET":
            return {"generation":"generation","last_seq":0,"interval":60,"lease_seconds":120,
                    "jobs":[{"key":"job","kind":"port","target":"tcp/25"}]}
        return {"ack":0}
    agent=Agent(cfg,spool,clock=lambda:now[0],transport=transport,process_factory=Process)
    try:
        agent.tick()
        assert not agent.active and int(spool.get("dropped"))==1
        now[0]=61
        agent.tick()
        assert not agent.active and int(spool.get("dropped"))==2 and spool.pending()==3
        page_limit=spool.conn.execute("PRAGMA max_page_count").fetchone()[0]
        assert page_limit*spool.conn.execute("PRAGMA page_size").fetchone()[0] <= site_agent.MAX_BYTES
    finally:
        agent.close()
        spool.close()


def test_sqlite_page_limit_pauses_spooling_instead_of_crashing_and_restarting(tmp_path):
    spool=Spool(tmp_path/"spool.db","generation")
    try:
        pages=spool.conn.execute("PRAGMA page_count").fetchone()[0]
        spool.conn.execute(f"PRAGMA max_page_count={pages}")
        assert not spool.append("job",[{"detail":"x"*15000}],time.time())
        assert spool.storage_full and int(spool.get("dropped"))==1
        assert spool.pending()==0
    finally:
        spool.close()


def test_real_expendable_https_transport_process_can_read_local_assignment(console):
    from netconfig.site_agent import exchange
    site,cfg=setup(console)
    cfg["controller"]="http://127.0.0.1:"+str(console.server.server_address[1])
    response=exchange(cfg,"GET")
    assert response["generation"]==cfg["generation"] and len(response["jobs"])==1


def test_site_snmp_topology_timeline_http_scope_pagination_and_escape(console):
    from netconfig import site_snmp_controller as snmp_site
    from urllib.parse import urlencode
    import json
    service,cfg=setup(console)
    m=console.m
    m.settings['optional_site_snmp']=True
    now=time.time()-5
    generation=cfg['generation']; instance=cfg['instance']
    body=json.dumps([{'kind':'snmp','target':'lldp','status':'observed','value':None,'detail':'','evidence':{'remote':[['1.0','<script>not executable</script>']],'local':[]}}])
    with m.db.conn.transaction():
        for i in range(1,53):
            m.db.conn.execute('INSERT INTO site_snmp_history(site,generation,instance,device,category,job_key,observed_at,seq,body,status,disposition) VALUES(?,?,?,?,?,?,?,?,?,?,?)',('branch',generation,instance,'remote','lldp','a'*64,now,i,body,'observed','history'))
        m.db.conn.execute('INSERT INTO site_snmp_history(site,generation,instance,device,category,job_key,observed_at,seq,body,status,disposition) VALUES(?,?,?,?,?,?,?,?,?,?,?)',('other',generation,instance,'other-device','lldp','a'*64,now,100,body,'observed','history'))
        m.db.conn.execute('INSERT INTO site_snmp_history(site,generation,instance,device,category,job_key,observed_at,seq,body,status,disposition) VALUES(?,?,?,?,?,?,?,?,?,?,?)',('branch',generation,instance,'remote','vendor','a'*64,now,101,'[]','observed','history'))
    rows=snmp_site.topology_history(m,'branch',device='remote',limit=51)
    assert [r['seq'] for r in rows]==list(range(52,1,-1))
    assert all('body' not in r for r in rows)
    remaining=snmp_site.topology_history(m,'branch',before=(now,generation,3))
    assert [r['seq'] for r in remaining]==[2,1]
    path='/site-snmp-history?site=branch'
    token=console.session()
    status,headers,text=console.request('GET',path,token=token)
    assert status==200 and 'Older observations' in text and text.count('View snapshot')==50
    assert 'other-device' not in text and '<script>not executable</script>' not in text
    assert headers.get('Cache-Control')=='no-store'
    detail=path+'&'+urlencode({'generation':generation,'seq':52})
    status,_,text=console.request('GET',detail,token=token)
    assert status==200 and '&lt;script&gt;not executable&lt;/script&gt;' in text
    assert 'Historical neighbor observations at this time' in text and 'LLDP: conflicting' in text
    assert '<script>not executable</script>' not in text
    assert console.request('GET',path+'&'+urlencode({'generation':generation,'seq':100}),token=token)[0]==404
    assert console.request('GET',path+'&'+urlencode({'generation':generation,'seq':101}),token=token)[0]==404
    assert console.request('GET',detail+'&device=other-device',token=token)[0]==404
    assert console.request('GET',path+'&before_ts=nan',token=token)[0]==400
    assert console.request('GET',path,token=console.session('viewer'))[0]==403
    m.settings['optional_site_snmp']=False
    assert console.request('GET',path,token=token)[0]==403


def test_historical_neighbor_http_uses_archived_identity_not_current_inventory(console):
    from netconfig import topology
    from urllib.parse import urlencode
    import json
    _,cfg=setup(console)
    m=console.m
    m.settings['optional_site_snmp']=True
    now=time.time()-5
    name='<script>historical</script>'
    evidence={'remote':[[topology.LLDP_COLUMNS['sys_name']+'.0.1.1',name],
                        [topology.LLDP_COLUMNS['port_id']+'.0.1.1','Gi1']],
              'local':[[topology.LLDP_LOC_PORT_DESC+'.1','old-local-port']]}
    body=json.dumps([{'kind':'snmp','target':'lldp','status':'observed','value':None,'detail':'','evidence':evidence}])
    with m.db.conn.transaction():
        m.db.conn.execute('INSERT INTO site_snmp_history(site,generation,instance,device,category,job_key,observed_at,seq,body,status,disposition) VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                          ('branch',cfg['generation'],cfg['instance'],'remote','lldp','a'*64,now,1,body,'observed','history'))
    m.db.set_neighbors('remote',[{'protocol':'lldp','local_port':'current-local-port','sys_name':'current-neighbor'}])
    path='/site-snmp-history?'+urlencode({'site':'branch','generation':cfg['generation'],'seq':1})
    status,headers,text=console.request('GET',path,token=console.session())
    assert status==200 and headers.get('Cache-Control')=='no-store'
    assert 'LLDP: observed' in text and 'CDP: missing' in text
    assert 'remote / old-local-port' in text and '&lt;script&gt;historical&lt;/script&gt;' in text
    assert name not in text and 'current-local-port' not in text and 'current-neighbor' not in text
