"""Daily retention correctness, failure atomicity and restart-safe batches."""
import json
import sqlite3
from types import SimpleNamespace

import pytest

from netconfig.db import Database
from netconfig.history_maintenance import HistoryMaintenance
from netconfig.history_policy import HISTORY_SECONDS, SUMMARY_SECONDS
from netconfig.history_rollup import day_start, ensure_schema, read_daily, retire_batch
from netconfig.sensor import SensorEngine

NOW = 2000000000.0

def seed(c):
    c.executemany(
        "INSERT INTO sensor_observations(sensor_key,sensor_type,device,resource,observed_at,value,status) "
        "VALUES('cpu|r1|0','cpu','r1','0',?,?,?)",
        [(NOW-8*86400, "10","OK"),(NOW-8*86400+10, "90","CRITICAL"),
         (NOW-8*86400+20,"unavailable","UNKNOWN"),
         (NOW-SUMMARY_SECONDS-1,"999","CRITICAL"),(NOW-HISTORY_SECONDS,"30","OK")])
    c.commit()

def test_weighted_summary_extrema_statuses_and_restart_idempotence(tmp_path):
    path=tmp_path/"inventory.db"
    db=Database(str(path))
    seed(db.conn)
    db.close()
    m=SimpleNamespace(paths=SimpleNamespace(inventory_db=str(path)),
                      db=SimpleNamespace(dialect="sqlite"), settings={}, _pg_password=lambda:"")
    worker=HistoryMaintenance(m)
    for _ in range(3):
        worker.run_once(NOW)
    c=sqlite3.connect(path)
    try:
        rows=read_daily(c,"sensor_observations",device="r1",now=NOW)
        assert len(rows)==1
        assert rows[0]["count"]==3
        assert rows[0]["statuses"]=={"OK":1,"CRITICAL":1,"UNKNOWN":1}
        assert rows[0]["metrics"]["value"]=={"count":2,"sum":100.0,"min":10.0,"max":90.0,"avg":50.0}
        assert c.execute("SELECT count(*) FROM sensor_observations").fetchone()[0]==1
        assert rows[0]["timezone"]=="UTC+8"
    finally:
        c.close()

def test_summary_failure_never_deletes_source_rows():
    db=Database(":memory:")
    seed(db.conn)
    db.conn.execute("CREATE TRIGGER reject_summary BEFORE INSERT ON history_daily "
                    "BEGIN SELECT RAISE(ABORT,'fixture failure'); END")
    try:
        with pytest.raises(sqlite3.IntegrityError):
            retire_batch(db.conn,"sensor_observations",now=NOW)
        db.conn.rollback()
        assert db.conn.execute("SELECT COUNT(*) FROM sensor_observations").fetchone()[0]==5
        assert not db.conn.execute("SELECT * FROM history_daily").fetchall()
    finally:
        db.close()

def test_delete_failure_rolls_back_summary_too():
    db=Database(":memory:")
    seed(db.conn)
    db.conn.execute("CREATE TRIGGER reject_retirement BEFORE DELETE ON sensor_observations "
                    "BEGIN SELECT RAISE(ABORT,'fixture failure'); END")
    try:
        with pytest.raises(sqlite3.IntegrityError):
            retire_batch(db.conn,"sensor_observations",now=NOW)
        db.conn.rollback()
        assert db.conn.execute("SELECT COUNT(*) FROM sensor_observations").fetchone()[0]==5
        assert not db.conn.execute("SELECT * FROM history_daily").fetchall()
    finally:
        db.close()

@pytest.mark.parametrize("kind,columns,rows,metric",[
    ("interface_samples","device,ifindex,ts,in_bps,out_bps",
     [("r1","1",NOW-9*86400,10,20),("r1","1",NOW-9*86400+1,30,None)],"in_bps"),
    ("monitor_results","device,kind,target,ts,status,value",
     [("r1","port","tcp/25",NOW-9*86400,"open",10),("r1","port","tcp/25",NOW-9*86400+1,"closed",30)],"value"),
    ("telemetry_points","subscription_id,device,path,value_path,observed_ts,value_type,numeric_value",
     [(1,"r1","/cpu","usage",NOW-9*86400,"float",10),(1,"r1","/cpu","usage",NOW-9*86400+1,"float",30)],"numeric_value"),
])
def test_other_series_preserve_real_metrics_and_separate_identity(kind,columns,rows,metric):
    db=Database(":memory:")
    # FK only required for this realistic subscription fixture.
    db.conn.execute("PRAGMA foreign_keys=OFF")
    try:
        db.conn.executemany(f"INSERT INTO {kind}({columns}) VALUES("+",".join("?" for _ in rows[0])+")",rows)
        db.conn.commit()
        assert retire_batch(db.conn,kind,now=NOW)==2
        db.conn.commit()
        daily=read_daily(db.conn,kind,now=NOW)
        assert len(daily)==1 and daily[0]["count"]==2
        assert daily[0]["metrics"][metric]["avg"]==20
        assert daily[0]["metrics"][metric]["max"]==30
    finally:
        db.close()

def test_busy_cleanup_does_not_block_login_database(tmp_path):
    path=tmp_path/"inventory.db";db=Database(str(path));seed(db.conn)
    blocker=sqlite3.connect(path)
    blocker.execute("BEGIN IMMEDIATE")
    m=SimpleNamespace(paths=SimpleNamespace(inventory_db=str(path)), db=SimpleNamespace(dialect="sqlite"),
                      settings={}, _pg_password=lambda:"")
    try:
        worker=HistoryMaintenance(m);worker.run_once(NOW)
        assert worker.status["errors"]
        assert db.conn.execute("SELECT count(*) FROM users").fetchone()[0]==0
        assert db.conn.execute("SELECT count(*) FROM sensor_observations").fetchone()[0]==5
    finally:
        blocker.rollback();blocker.close();db.close()

def test_daily_api_read_does_not_renew_or_fabricate_detail(monkeypatch):
    import netconfig.history_policy as policy
    monkeypatch.setattr(policy.time,"time",lambda:NOW)
    db=Database(":memory:");seed(db.conn)
    try:
        retire_batch(db.conn,"sensor_observations",now=NOW);db.conn.commit()
        result=SensorEngine(db.conn).history_for("cpu|r1|0")
        assert len(result["observations"])==1
        assert len(result["daily"])==1 and result["daily"][0]["count"]==3
        assert result["retention"]=={"detail_days":7,"daily_days":30}
    finally:
        db.close()

def test_daily_midnight_is_taiwan_calendar():
    assert day_start(0)==-28800
    assert day_start(57599)==-28800
    assert day_start(57600)==57600

def test_flow_exporter_totals_keep_large_integer_bytes_exact():
    c=sqlite3.connect(":memory:")
    ensure_schema(c)
    c.execute("CREATE TABLE netconfig_flow_history(ts REAL,exporter TEXT,bytes INTEGER,packets INTEGER)")
    total=2**53+1
    c.executemany("INSERT INTO netconfig_flow_history VALUES(?,?,?,?)",
                  [(NOW-8*86400,"192.0.2.1",total,5),(NOW-8*86400+1,"192.0.2.1",total,6)])
    c.commit()
    retire_batch(c,"netconfig_flow_history",now=NOW);c.commit()
    daily=read_daily(c,"netconfig_flow_history",now=NOW)
    assert daily[0]["metrics"]["bytes"]["sum"]==2*total
    assert daily[0]["metrics"]["packets"]["sum"]==11
    c.close()

def test_offline_rebuild_keeps_daily_and_report_valid(tmp_path):
    from test_seven_day_retention import rebuild_tool
    path=tmp_path/"inventory.db";db=Database(str(path));seed(db.conn);db.close()
    before=path.read_bytes()
    candidate=tmp_path/"compact.db"
    result=rebuild_tool().rebuild(path,candidate,now=NOW,reserve=0,require_idle=False)
    assert path.read_bytes()==before
    c=sqlite3.connect(candidate)
    try:
        daily=read_daily(c,"sensor_observations",now=NOW)
        assert len(daily)==1 and daily[0]["count"]==3
        assert daily[0]["metrics"]["value"]["max"]==90
        assert c.execute("SELECT COUNT(*) FROM sensor_observations").fetchone()[0]==1
        assert result["summaries"]["sensor_observations"]["daily_counts_verified"]
        assert json.loads(candidate.with_suffix(".db.json").read_text())["summary_days"]==30
    finally:
        c.close()


def test_daily_device_page_shows_saved_summary_and_escapes_labels(tmp_path):
    import time
    from test_ui1_web_console import _manager, _start_console, _request, _stop
    m=_manager(tmp_path)
    now=time.time()
    m.db.conn.execute(
        "INSERT INTO sensor_observations(sensor_key,sensor_type,device,resource,observed_at,value,status) "
        "VALUES(?,?,?,?,?,?,?)",("cpu|sw1|0","cpu","sw1","<img src=x onerror=bad()>",now-8*86400,"95","CRITICAL"))
    m.db.conn.commit()
    retire_batch(m.db.conn,"sensor_observations",now=now);m.db.conn.commit()
    server,thread,token,_csrf=_start_console(m,"viewer")
    try:
        status,_headers,body=_request(server,token,"GET","/device-history?name=sw1")
        text=body.decode()
        assert status==200 and "Daily history" in text and "95.0" in text
        assert "&lt;img" in text and "<img src=x" not in text
        assert "UTC+8" in text and "not measured downtime" in text
        assert _request(server,"","GET","/device-history?name=sw1")[0] in (302,303)
    finally:
        _stop(server,thread,m)


def test_traffic_daily_view_uses_exporter_totals_not_raw_flow_analysis(tmp_path,monkeypatch):
    from test_ui1_web_console import _manager, _start_console, _request, _stop
    import netconfig.netflow_history as flow
    m=_manager(tmp_path)
    rows=[{"day":day_start(NOW-8*86400),"identity":{"exporter":"192.0.2.1"},
           "metrics":{"bytes":{"sum":123456},"packets":{"sum":123}},"count":42}]
    monkeypatch.setattr(flow,"backend_for",lambda manager:SimpleNamespace(daily=lambda dev:rows))
    def forbidden(*a,**k):
        raise AssertionError("daily history must not query raw connections")
    monkeypatch.setattr(m.operations_console,"traffic",forbidden)
    server,thread,token,_csrf=_start_console(m,"viewer")
    try:
        status,_headers,body=_request(server,token,"GET","/traffic?view=daily")
        assert status==200
        text=body.decode()
        assert "123456" in text and "192.0.2.1" in text
        assert 'class="nf-toolbar"' in text and "data-nf-pause" in text
        assert "cannot reconstruct" in text and "Missing days are not filled" in text
    finally:
        _stop(server,thread,m)


def test_offline_source_changed_during_copy_is_never_replaced(tmp_path,monkeypatch):
    from test_seven_day_retention import rebuild_tool
    tool=rebuild_tool()
    path=tmp_path/"inventory.db";db=Database(str(path));seed(db.conn);db.close()
    # WAL allows an unwanted second writer while the tool holds its snapshot.
    writer=sqlite3.connect(path);writer.execute("PRAGMA journal_mode=WAL")
    original=tool.row_hash
    changed=[]
    def change(row):
        if not changed:
            changed.append(True)
            writer.execute("INSERT INTO users(username,pw_hash,pw_salt,iters) VALUES('unexpected-writer',X'01',X'02',1)")
            writer.commit()
        return original(row)
    monkeypatch.setattr(tool,"row_hash",change)
    try:
        with pytest.raises(RuntimeError,match="Source changed"):
            tool.rebuild(path,tmp_path/"new.db",now=NOW,apply=True,reserve=0,require_idle=False)
        assert writer.execute("SELECT username FROM users WHERE username='unexpected-writer'").fetchone()[0]=="unexpected-writer"
        assert writer.execute("SELECT COUNT(*) FROM sensor_observations").fetchone()[0]==5
    finally:
        writer.close()


def test_summary_older_than_thirty_days_expires_even_without_new_poll(tmp_path):
    path=tmp_path/"inventory.db";db=Database(str(path));seed(db.conn);db.close()
    manager=SimpleNamespace(paths=SimpleNamespace(inventory_db=str(path)),
                            db=SimpleNamespace(dialect="sqlite"),settings={},_pg_password=lambda:"")
    worker=HistoryMaintenance(manager)
    worker.run_once(NOW)
    worker.run_once(NOW+31*86400)
    c=sqlite3.connect(path)
    try:
        assert c.execute("SELECT COUNT(*) FROM history_daily").fetchone()[0]==0
        assert c.execute("SELECT COUNT(*) FROM sensor_observations").fetchone()[0]==0
    finally:
        c.close()


def test_thirty_day_calendar_boundary_never_keeps_thirty_first_bucket():
    from netconfig.history_rollup import summary_since
    now=day_start(NOW)+12*3600
    cutoff=summary_since(now)
    c=sqlite3.connect(":memory:");ensure_schema(c)
    c.execute("CREATE TABLE interface_samples(device TEXT,ifindex TEXT,ts REAL,in_bps REAL,out_bps REAL)")
    c.executemany("INSERT INTO interface_samples VALUES('r1','1',?,1,2)",[(cutoff-1,),(cutoff,)])
    c.commit()
    retire_batch(c,"interface_samples",now=now);c.commit()
    rows=read_daily(c,"interface_samples",now=now)
    assert len(rows)==1 and rows[0]["count"]==1 and rows[0]["day"]==cutoff
    c.close()


def test_low_space_retains_state_changes_for_alert_bridge(tmp_path,monkeypatch):
    import netconfig.sensor as module
    from netconfig.manager import Manager
    m=Manager(str(tmp_path/"home"))
    try:
        m.sensors.upsert("device.reachability",device="r1",status="OK",value="reachable")
        before=m.sensors.latest_transition_id()
        monkeypatch.setattr(module,"history_space_available",lambda conn:False)
        m.sensors.upsert("device.reachability",device="r1",status="CRITICAL",value="unreachable")
        assert m.sensors.list(device="r1")[0]["status"]=="CRITICAL"
        assert len(m.sensors.transitions_after_id(before))==1
        assert m.db.conn.execute("SELECT COUNT(*) FROM sensor_observations").fetchone()[0]==1
    finally:
        m.close()


def test_vpn_daily_summary_preserves_up_down_counts_and_fraction_chart(tmp_path):
    from netconfig.manager import Manager
    from netconfig.web_evidence import daily_measurement_panel
    m=Manager(str(tmp_path/"home"))
    now=__import__("time").time()
    sensor_type="vendor.fortigate.vpn_tunnel"
    m.sensors.upsert(sensor_type,device="r1",resource="tunnel1",unit="state",value="up",status="OK")
    m.db.conn.executemany(
        "INSERT INTO sensor_observations(sensor_key,sensor_type,device,resource,unit,value,status,observed_at) "
        "VALUES(?,?,?,?,?,?,?,?)",
        [("vendor.fortigate.vpn_tunnel|r1|tunnel1",sensor_type,"r1","tunnel1","state",value,status,now-8*86400+i)
         for i,(value,status) in enumerate([("up","OK"),("down","CRITICAL"),("up","OK")])])
    m.db.conn.commit()
    try:
        retire_batch(m.db.conn,"sensor_observations",now=now);m.db.conn.commit()
        daily=read_daily(m.db.conn,"sensor_observations",device="r1")
        assert daily[0]["values"]=={"up":2,"down":1}
        assert daily[0]["last_value"]=="up"
        assert daily[0]["metrics"]["value"]["avg"]==pytest.approx(2/3)
        markup=daily_measurement_panel(m,"r1",m.sensors.list(device="r1"))
        assert "daily average" in markup and "saved daily summary point(s)" in markup
        assert "fraction up" in markup and "up: 2" in markup and "down: 1" in markup
        assert ">OK</small>" not in markup and "Latest 1 saved poll" not in markup
    finally:
        m.close()


def test_legacy_monitor_prune_preserves_daily_in_memory_and_pending_transaction():
    import time
    now=time.time()
    db=Database(":memory:")
    try:
        db.conn.execute("INSERT INTO monitor_results(ts,device,kind,target,status,value) VALUES(?,'r1','port','tcp/25','closed',3)",(now-8*86400,))
        db.conn.commit()
        assert db.prune_results(now)==1
        assert read_daily(db.conn,"monitor_results",device="r1")[0]["count"]==1
        db.conn.execute("INSERT INTO users(username,pw_hash,pw_salt,iters) VALUES('pending',X'01',X'02',1)")
        with pytest.raises(RuntimeError,match="busy"):
            db.prune_results(now)
        db.conn.rollback()
        assert not db.conn.execute("SELECT * FROM users").fetchall()
    finally:
        db.close()


def test_daily_chart_does_not_connect_across_missing_calendar_days():
    from netconfig.web_evidence import _svg_path_segments
    points=[(0,1),(3*86400,2)]
    assert _svg_path_segments(points,lambda ts:ts,lambda value:value,max_gap=129600)==[[(0,1)],[(3*86400,2)]]
