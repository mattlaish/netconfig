"""Actual heartbeat files and fail-closed participation; live PostgreSQL is separate."""
from pathlib import Path
from types import SimpleNamespace
import time
from test_web_ux import console as console_fixture
from netconfig import ha_runtime
from netconfig.ha_runtime import HASupervisor, scheduler_allowed

console=console_fixture


def test_new_ha_page_is_opt_in_and_explains_external_requirements(console):
    assert console.request("GET","/ha-management",token=console.session())[0]==403
    console.m.settings["optional_high_availability"]=True
    code,_,body=console.request("GET","/ha-management",token=console.session())
    assert code==200 and "PostgreSQL Core database" in body and "load balancer" in body
    assert console.request("GET","/ha-management",token=console.session("viewer"))[0]==403


def nodes(tmp_path,monkeypatch,shared=True):
    monkeypatch.setattr(ha_runtime,"enabled",lambda m,f:m.settings["optional_high_availability"])
    managers=[]
    rows=[]
    for index in (0,1):
        path=tmp_path/("shared" if shared else str(index))
        path.mkdir(exist_ok=True)
        node=SimpleNamespace(
            settings={"optional_high_availability":True},db=SimpleNamespace(dialect="postgres",distributed_capable=True),
            cluster_node_id=f"node-{index}",cluster_instance_id=f"instance-{index}",cluster_failure_domain=f"site-{index}",
            paths=SimpleNamespace(home=path))
        row={"node_id":node.cluster_node_id,"instance_id":node.cluster_instance_id,
             "failure_domain":node.cluster_failure_domain}
        rows.append(row)
        node.ha=SimpleNamespace(heartbeat=lambda:True,nodes=lambda age:rows)
        managers.append(node)
    return managers,rows


def test_two_nodes_must_prove_shared_storage_before_they_can_schedule(tmp_path,monkeypatch):
    managers,rows=nodes(tmp_path,monkeypatch)
    a,b=map(HASupervisor,managers)
    assert not a.tick()["ready"]
    assert b.tick()["ready"] and a.tick()["ready"]
    assert scheduler_allowed(managers[0]) and scheduler_allowed(managers[1])
    # Once storage was proven, a surviving node remains eligible after its peer dies.
    rows.pop()
    assert a.tick()["ready"]
    managers[0].ha.heartbeat=lambda:False
    assert not a.tick()["ready"] and not scheduler_allowed(managers[0])


def test_separate_data_directories_cannot_pass_the_storage_check(tmp_path,monkeypatch):
    managers,_=nodes(tmp_path,monkeypatch,shared=False)
    a,b=map(HASupervisor,managers)
    a.tick()
    b.tick()
    assert not a.tick()["ready"] and not b.status["ready"]


def test_lost_storage_identity_and_expired_heartbeat_block_work(tmp_path,monkeypatch):
    managers,_=nodes(tmp_path,monkeypatch)
    a,b=map(HASupervisor,managers)
    a.tick()
    b.tick()
    a.tick()
    a.status["last_heartbeat"]=time.monotonic()-31
    assert not scheduler_allowed(managers[0])
    (Path(managers[0].paths.home)/".ha-storage"/"identity").unlink()
    assert not a.tick()["ready"]


def test_off_stops_standby_participation_without_stopping_existing_single_node_monitoring(monkeypatch):
    manager=SimpleNamespace(settings={"optional_high_availability":False},db=SimpleNamespace(dialect="sqlite"))
    monkeypatch.delenv("NETCONFIG_HA_STANDBY",raising=False)
    assert scheduler_allowed(manager)
    monkeypatch.setenv("NETCONFIG_HA_STANDBY","1")
    assert not scheduler_allowed(manager)


def test_monitor_leadership_is_checked_again_before_each_iteration(monkeypatch):
    from netconfig import monitor_schedule
    calls=[]
    class Schedule:
        active={}
        status={"errors":{}}
        def __init__(self,*args):
            pass
        def bind_postgres_leadership(self):
            calls.append("bind")
        def tick(self,legacy=True):
            calls.append("tick")
        def close(self):
            calls.append("close")
    class Stop:
        round=0
        def is_set(self):
            return self.round>=3
        def wait(self,seconds):
            self.round+=1
    stop=Stop()
    manager=SimpleNamespace(settings={"monitor_poll_interval":60},
        scheduler_leader=lambda name: (calls.append(name) or stop.round!=1))
    monkeypatch.setattr(monitor_schedule,"MonitorSchedule",Schedule)
    monitor_schedule.poller(manager,60,stop)
    assert calls.count("monitor-poller")==3 and calls.count("tick")==2 and calls.count("close")==2
    assert calls.count("bind")==2 and not Schedule.status["errors"]


def test_postgres_feature_switches_are_shared_and_connection_failure_disables_work(console,monkeypatch):
    from contextlib import contextmanager
    from netconfig import optional_features
    class Connection:
        def execute(self,*args):
            return console.m.db.conn.execute(*args)
        @contextmanager
        def transaction(self):
            yield self
            console.m.db.conn.commit()
    conn=Connection()
    first=SimpleNamespace(db=SimpleNamespace(dialect="postgres",conn=conn),settings={},cluster_node_id="primary")
    second=SimpleNamespace(db=first.db,settings={},cluster_node_id="standby")
    clock=[0.0]
    monkeypatch.setattr(optional_features.time,"monotonic",lambda:clock[0])
    optional_features.publish(first,{"optional_site_collectors":True})
    assert optional_features.enabled(second,"site_collectors")
    optional_features.publish(first,{})
    clock[0]=2
    assert not optional_features.enabled(second,"site_collectors")
    monkeypatch.delenv("NETCONFIG_HA_STANDBY",raising=False)
    assert scheduler_allowed(first)
    assert not scheduler_allowed(second)
    class PolicyOutage:
        def execute(self,sql,args=()):
            if "SELECT enabled" in sql:
                raise OSError("policy unavailable")
            return conn.execute(sql,args)
    first._optional_switch_cache={}
    first.db=SimpleNamespace(dialect="postgres",conn=PolicyOutage())
    assert not scheduler_allowed(first)
    first.db=second.db
    first._optional_switch_cache={}

    # A source-default process ID can change without changing the designated server.
    first.cluster_owner_id="primary"
    first.cluster_node_id="new-process-id"
    assert scheduler_allowed(first)
    optional_features.publish(first,{"optional_site_collectors":True})
    clock[0]=4
    assert optional_features.enabled(second,"site_collectors")
    second.db=SimpleNamespace(dialect="postgres",conn=None)
    clock[0]=6
    assert not optional_features.enabled(second,"site_collectors")


def test_postgres_switch_lookup_before_table_exists_keeps_transaction_usable():
    # On PostgreSQL a failed read aborts the caller's open transaction, so a
    # missing optional_feature_controls table must be detected, not queried.
    from netconfig import optional_features
    issued = []

    class Conn:
        dialect = "postgres"
        def execute(self, sql, params=()):
            issued.append(sql)
            if "to_regclass" in sql:
                return SimpleNamespace(fetchone=lambda: {"present": None})
            raise AssertionError("would abort the transaction: " + sql)

    manager = SimpleNamespace(db=SimpleNamespace(dialect="postgres", conn=Conn()))
    assert optional_features.enabled(manager, "ipam") is False
    assert manager._optional_policy_lookup_failed is False
    assert not any("FROM optional_feature_controls" in sql for sql in issued)


def test_foreign_source_wait_never_applies_on_sqlite():
    # SQLite is single-node: an unconfirmed result is still suppressed as before.
    from netconfig.operational_alerts import OperationalAlertLifecycle
    lifecycle = object.__new__(OperationalAlertLifecycle)
    lifecycle.db = SimpleNamespace(conn=SimpleNamespace(dialect="sqlite"))
    assert lifecycle._awaiting_own_observation("sensor:x|dev|r", "dev", {"created_ts": 0}, 1.0) is False
