"""Seven-day expiry, bounded history reads, SNMP scope and offline recovery."""
import importlib.util
import json
from pathlib import Path
import sqlite3
from types import SimpleNamespace

import pytest

from netconfig import config, snmp
from netconfig.db import Database
from netconfig.history_maintenance import HistoryMaintenance, delete_one
from netconfig.history_policy import CORE_HISTORY, HISTORY_SECONDS, HISTORY_HOURS
from netconfig.manager import Manager
from netconfig.sensor import SensorEngine

ROOT = Path(__file__).resolve().parents[1]

def add_device(m, name):
    m.inv.upsert(name=name, host="192.0.2.1", port=22, platform="generic",
        device_type="network", secret_ref="", enable_ref="", snmp_ref="",
        snmp_version="v2c", use_key=False, legacy=False, scrub=True,
        enabled=True, tags=[], notes="")
    m.inv.set_interfaces(name, [{"ifindex":"1","descr":"port1","admin":"up","oper":"up",
        "speed":1000000000,"in_octets":100,"out_octets":200,"in_errors":0,"out_errors":0}])

@pytest.mark.parametrize("failed", [False, True])
def test_one_poll_never_rewrites_other_device_history(tmp_path, monkeypatch, failed):
    m = Manager(str(tmp_path / "home"))
    try:
        for name in ("a", "b", "c"):
            add_device(m, name)
        m.sensors.refresh_inventory_health(m.inv)
        before = m.sensors.latest_transition_id()
        maximum = m.db.conn.execute("SELECT MAX(id) FROM sensor_observations").fetchone()[0]
        other = m.sensors.list(device="b")
        monkeypatch.setattr(m, "_snmp_params_for", lambda dev: ("v2c", "test", None, 161))
        monkeypatch.setattr(m, "_refresh_topology_identity", lambda *a, **k: None)
        monkeypatch.setattr(m, "_poll_vendor_mibs", lambda *a, **k: {})
        def system(*a, **kw):
            if failed:
                raise TimeoutError("fixture timeout")
            return {"reachable": True, "sysname": "fixture", "sysobjectid": "1.3.6.1.4.1.99999"}
        monkeypatch.setattr(snmp, "poll_system", system)
        result = m.snmp_poll("a", interfaces=False)
        assert result["ok"] is (not failed)
        rows = m.db.conn.execute(
            "SELECT device FROM sensor_observations WHERE id>?", (maximum,)).fetchall()
        assert {r["device"] for r in rows} == {"a", ""}
        assert sum(r["device"] == "" for r in rows) == 2
        assert m.sensors.list(device="b") == other
        assert all(t["device"] == "a" for t in m.sensors.transitions_after_id(before))
    finally:
        m.close()

def test_legacy_settings_cannot_extend_retention(tmp_path):
    paths = config.Paths(str(tmp_path))
    Path(paths.settings_file).write_text(json.dumps({
        "monitor_history_days":365,"if_history_hours":1000000,
        "snmp_history_seconds":31536000}))
    settings = config.load_settings(paths)
    assert settings["monitor_history_days"] == 7
    assert settings["if_history_hours"] == 168
    assert settings["snmp_history_seconds"] == HISTORY_SECONDS
    config.save_settings(paths, {"monitor_history_days":365,"if_history_hours":24})
    assert config.load_settings(paths)["if_history_hours"] == HISTORY_HOURS

def history_fixture(path, now):
    c = sqlite3.connect(path)
    for table, stamp, keys in CORE_HISTORY:
        if len(keys) == 1:
            c.execute(f"CREATE TABLE {table}(id INTEGER PRIMARY KEY, {stamp} REAL)")
        else:
            c.execute(f"CREATE TABLE {table}(device TEXT,ifindex TEXT,ts REAL)")
        c.execute(f"CREATE INDEX time_{table} ON {table}({stamp})")
        for stamp_value in (now-HISTORY_SECONDS-1, now-HISTORY_SECONDS, now):
            if len(keys) == 1:
                c.execute(f"INSERT INTO {table}({stamp}) VALUES(?)", (stamp_value,))
            else:
                c.execute(f"INSERT INTO {table} VALUES('device','1',?)", (stamp_value,))
    c.execute("CREATE TABLE users(name TEXT, created REAL)")
    c.execute("INSERT INTO users VALUES('admin',0)")
    c.commit()
    c.close()

def test_idle_cleanup_covers_all_histories_and_keeps_cutoff_and_users(tmp_path):
    now = 2000000000.0
    path = tmp_path / "inventory.db"
    history_fixture(path, now)
    m = SimpleNamespace(paths=SimpleNamespace(inventory_db=str(path)),
        db=SimpleNamespace(dialect="sqlite"),settings={},_pg_password=lambda:"")
    worker = HistoryMaintenance(m)
    counts = worker.run_once(now)
    assert all(counts[table] == 1 for table, _, _ in CORE_HISTORY)
    c = sqlite3.connect(path)
    try:
        for table, _, _ in CORE_HISTORY:
            assert c.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 2
        assert c.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 1
    finally:
        c.close()

def test_duplicate_interface_samples_still_have_strict_batch_limit():
    c = sqlite3.connect(":memory:")
    try:
        c.execute("CREATE TABLE interface_samples(device TEXT,ifindex TEXT,ts REAL)")
        c.executemany("INSERT INTO interface_samples VALUES('x','1',0)", [()] * 5)
        assert delete_one(c, "interface_samples", "ts", ("device","ifindex","ts"), 1, limit=2) == 2
        assert c.execute("SELECT COUNT(*) FROM interface_samples").fetchone()[0] == 3
    finally:
        c.close()

def test_sensor_latest_points_do_not_scan_all_retained_rows(tmp_path):
    db = Database(str(tmp_path / "inventory.db"))
    try:
        engine = SensorEngine(db.conn)
        import time
        now = time.time()
        db.conn.executemany(
            "INSERT INTO sensor_observations(sensor_key,observed_at,value) VALUES(?,?,?)",
            [("cpu|x|", now-10000+i, str(i)) for i in range(5000)])
        db.conn.commit()
        calls = []
        def budget():
            calls.append(1)
            return len(calls) > 5
        db.conn._c.set_progress_handler(budget, 1000)
        try:
            result = engine.history_for_many(["cpu|x|"], limit=2)
        finally:
            db.conn._c.set_progress_handler(None, 0)
        assert len(result["cpu|x|"]) == 2
        assert result["cpu|x|"][0]["value"] == "4999"
    finally:
        db.close()

def test_expired_sensor_rows_are_hidden_before_cleanup(tmp_path, monkeypatch):
    import netconfig.history_policy as policy
    now = 2000000000.0
    monkeypatch.setattr(policy.time, "time", lambda: now)
    db = Database(":memory:")
    try:
        engine = SensorEngine(db.conn)
        db.conn.executemany(
            "INSERT INTO sensor_observations(sensor_key,observed_at) VALUES('cpu|x|',?)",
            [(now-HISTORY_SECONDS-1,), (now-HISTORY_SECONDS,), (now,)])
        db.conn.commit()
        assert len(engine.history_for("cpu|x|")["observations"]) == 2
        assert len(engine.history_for_many(["cpu|x|"])["cpu|x|"]) == 2
    finally:
        db.close()

def test_low_disk_history_pause_preserves_current_sensor(tmp_path, monkeypatch):
    import netconfig.sensor as sensor
    m = Manager(str(tmp_path / "home"))
    try:
        monkeypatch.setattr(sensor, "history_space_available", lambda conn:False)
        m.sensors.upsert("device.reachability", device="x", status="OK", value="reachable")
        assert m.sensors.list(device="x")[0]["status"] == "OK"
        assert m.db.conn.execute("SELECT COUNT(*) FROM sensor_observations").fetchone()[0] == 0
        assert m.sensors.history.skipped_for_space == 1
    finally:
        m.close()

def rebuild_tool():
    spec = importlib.util.spec_from_file_location("seven_day_rebuild", ROOT/"opt/netconfig/rebuild_history.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def test_rebuild_keeps_recent_history_and_verifies_nonhistory(tmp_path):
    now = 2000000000.0
    source, target = tmp_path/"inventory.db", tmp_path/"new.db"
    history_fixture(source, now)
    before = source.read_bytes()
    result = rebuild_tool().rebuild(source, target, now=now, reserve=0, require_idle=False)
    assert not result["applied"] and source.read_bytes() == before
    c = sqlite3.connect(target)
    try:
        assert c.execute("SELECT * FROM users").fetchall() == [("admin", 0.0)]
        for table, _, _ in CORE_HISTORY:
            assert c.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 2
    finally:
        c.close()

def test_rebuild_apply_releases_old_history_and_keeps_identity(tmp_path):
    now = 2000000000.0
    source, target = tmp_path/"inventory.db", tmp_path/"new.db"
    history_fixture(source, now)
    result = rebuild_tool().rebuild(source, target, now=now, apply=True, reserve=0, require_idle=False)
    assert result["applied"] and not target.exists()
    c = sqlite3.connect(source)
    try:
        assert c.execute("SELECT name FROM users").fetchone()[0] == "admin"
        assert c.execute("SELECT COUNT(*) FROM sensor_observations").fetchone()[0] == 2
    finally:
        c.close()

def test_rebuild_low_space_never_replaces_source(tmp_path, monkeypatch):
    tool = rebuild_tool()
    now = 2000000000.0
    source, target = tmp_path/"inventory.db", tmp_path/"new.db"
    history_fixture(source, now)
    before = source.read_bytes()
    monkeypatch.setattr(tool.shutil, "disk_usage", lambda p:SimpleNamespace(free=0))
    with pytest.raises(RuntimeError, match="GiB"):
        tool.rebuild(source, target, now=now, apply=True, require_idle=False)
    assert source.read_bytes() == before and not target.exists()
