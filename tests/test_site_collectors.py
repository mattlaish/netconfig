"""Site ownership, replay, expiry and finite offline collection."""
import time
import pytest
from test_web_ux import console as console_fixture, _device
from netconfig.site_collectors import Sites, assigned_devices
from netconfig.site_agent import Spool, Agent, validate_config, _exchange
from netconfig.monitor_schedule import MonitorSchedule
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
