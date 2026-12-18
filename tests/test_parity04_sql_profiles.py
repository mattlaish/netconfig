"""ADP-10/11 fixed profiles, driver substitutes only; no database connection."""
from decimal import Decimal
import json
import sys
from types import SimpleNamespace
import time

import pytest
from netconfig import sql_health_adapter as sql, monitor_worker, monitor_schedule
from netconfig import service_channels as svc, stop_checks as stop, notification_pauses as notify
from netconfig import availability_reports as sla, availability_policy_time as policy
from netconfig import operational_alerts as oa
from test_web_ux import console
from test_parity04_sql_health_adapter import setup, record, result, KIND, TARGET, DSN, KEY

HOST = "192.0.2.7"


def bind(monkeypatch, engine="postgresql", profile="health", revision="R1"):
    monkeypatch.setenv("NETCONFIG_SQL_HEALTH_BINDINGS", json.dumps({
        DSN: {"host": HOST, "engine": engine, "profile": profile, "revision": revision}}))
    return f"{DSN}@{engine}@{profile}@{revision}"


def job(expected):
    return {"kind": "sql_health", "target": TARGET, "host": HOST, "expected": expected}


def fake_driver(monkeypatch, dbms, rows, label="is_abnormal", fail=None):
    calls = []
    class Cursor:
        description = [(label,)]
        def execute(self, query):
            calls.append(query)
        def fetchone(self):
            return next(self.rows, None)
        def close(self):
            calls.append("cursor-close")
    class Conn:
        timeout = None
        def getinfo(self, key):
            assert key == 17
            return dbms
        def cursor(self):
            c = Cursor()
            c.rows = iter(rows)
            return c
        def rollback(self):
            calls.append("rollback")
            if fail == "rollback":
                raise RuntimeError("driver diagnostic")
        def close(self):
            calls.append("close")
    def connect(spec, **kwargs):
        calls.append((spec, kwargs))
        return Conn()
    monkeypatch.setitem(sys.modules, "pyodbc", SimpleNamespace(connect=connect, SQL_DBMS_NAME=17))
    return calls


@pytest.mark.parametrize("engine,dbms", [
    ("sqlserver", "Microsoft SQL Server"), ("postgresql", "PostgreSQL"),
    ("mysql", "MySQL"), ("oracle", "Oracle")])
@pytest.mark.parametrize("profile", ["health", "sync"])
def test_fixed_profiles(monkeypatch, engine, dbms, profile):
    expected = bind(monkeypatch, engine, profile)
    calls = fake_driver(monkeypatch, dbms, [(Decimal("1") if engine == "oracle" else 1,)],
                        "IS_ABNORMAL" if engine == "oracle" else "is_abnormal")
    row = monitor_worker.collect(job(expected))[0]
    assert row["status"] == "abnormal"
    assert sql.validate(row, expected)["is_abnormal"] is True
    table = "netconfig_health" if profile == "health" else "netconfig_sync_health"
    query = {"sqlserver": f"SELECT TOP (2) is_abnormal FROM dbo.{table}",
             "postgresql": f"SELECT is_abnormal FROM {table} LIMIT 2",
             "mysql": f"SELECT is_abnormal FROM {table} LIMIT 2",
             "oracle": f"SELECT is_abnormal FROM {table} WHERE ROWNUM <= 2"}[engine]
    spec, kwargs = calls[0]
    assert spec == "DSN=" + DSN + ";" + (
        "Encrypt=yes;TrustServerCertificate=no;ApplicationIntent=ReadOnly;" if engine == "sqlserver" else "")
    assert kwargs == {"timeout": 3, "autocommit": False, "attrs_before": {101: 1}}
    assert calls[1:] == [query, "cursor-close", "rollback", "close"]


@pytest.mark.parametrize("suffix", ["@mysql@arbitrary@R1", "@other@health@R1",
                                   "@oracle@health@", "@postgresql@sync@R1;UID=x",
                                   "@postgresql@sync@R1@extra"])
def test_invalid_configuration(suffix):
    dev = {"monitor_ports": "sql-health=" + DSN + suffix}
    assert sql.configured(dev) == {}
    with pytest.raises(ValueError):
        sql.configured(dev, strict=True)


def is_unknown(result, *codes):
    """Unknown result with no value; detail is a fixed reason code, never driver text."""
    return ({k: v for k, v in result.items() if k != "detail"}
            == {k: v for k, v in sql.unknown().items() if k != "detail"}
            and result["detail"] in codes)


def test_exact_binding_and_driver_mismatch(monkeypatch):
    expected = bind(monkeypatch)
    calls = fake_driver(monkeypatch, "MySQL", [(0,)])
    assert is_unknown(sql.collect(job(expected)), "IDENTITY_MISMATCH")
    assert len(calls) == 3 and calls[1:] == ["rollback", "close"]
    calls.clear()
    for altered in (DSN, expected.replace("postgresql", "mysql"),
                    expected.replace("@health@", "@sync@"), expected.replace("R1", "R2")):
        assert is_unknown(sql.collect(job(altered)), "BINDING_UNAVAILABLE")
    assert not calls
    monkeypatch.setenv("NETCONFIG_SQL_HEALTH_BINDINGS",
                       '{"NC_HEALTH_TEST":{"host":"192.0.2.7","engine":"postgresql","profile":"health","revision":"R1","revision":"R1"}}')
    assert is_unknown(sql.collect(job(expected)), "BINDING_UNAVAILABLE")
    assert not calls


@pytest.mark.parametrize("rows,fail", [
    ([(Decimal("0.5"),)], None), ([(Decimal("NaN"),)], None),
    ([(0,), (0,)], None), ([(0,)], "rollback"), ([("0",)], None)])
def test_invalid_result_or_cleanup(monkeypatch, rows, fail):
    expected = bind(monkeypatch, "oracle", "sync")
    fake_driver(monkeypatch, "Oracle", rows, "IS_ABNORMAL", fail)
    assert is_unknown(sql.collect(job(expected)),
                      "WORKER_FAILED" if fail else "RESPONSE_INVALID")


def test_profile_lifecycle_and_revision_fence(console, monkeypatch):
    expected = bind(monkeypatch, "postgresql", "sync")
    m = setup(console.m)
    m.inv.upsert(name="sql-test", monitor_ports="sql-health=" + expected)
    t = time.time() - 60
    # Establish the synthetic inventory change before the synthetic samples;
    # observations earlier than updated are deliberately not SLA evidence.
    m.db.conn.execute("UPDATE devices SET updated=?,availability_epoch='' WHERE name='sql-test'", (t-1,))
    m.db.conn.commit()
    item = record(m, "normal", t)
    record(m, "abnormal", t+10)
    record(m, "abnormal", t+20)
    assert svc.current(m, "sql-test", KIND, TARGET)["state"] == "down"
    assert m.db.active_operational_alert_for_correlation(KEY)
    assert sla.report(m, item["id"], t, t+20, now=t+20)["seconds"]["DOWN"] == 10
    jobs = {j["key"]: j for j in stop.saved_jobs(m, m.inv.get("sql-test"))}
    key = next(iter(jobs))
    hold = stop.scoped_pause(m, stop.scoped_preview(m, "sensor", item["id"]), 5, "fixture", "admin", now=t+21)
    assert svc.current(m, "sql-test", KIND, TARGET, now=t+22)["state"] == "paused"
    a = policy.capture(m, jobs, {key}, None, now=t+22, monotonic=100)
    b = policy.capture(m, jobs, {key}, a, now=t+32, monotonic=110)
    assert (item["id"], "STOP_CHECK") in b[2]
    stop.scoped_resume(m, "sensor", item["id"], hold, "admin", now=t+33)
    assert svc.current(m, "sql-test", KIND, TARGET, now=t+34)["state"] == "unknown"
    a = policy.capture(m, jobs, set(), b, now=t+34, monotonic=112)
    b = policy.capture(m, jobs, set(), a, now=t+44, monotonic=122)
    assert (item["id"], "STOP_RECOVERY_WAIT") in b[2]
    record(m, "normal", t+45)
    assert not m.db.active_operational_alert_for_correlation(KEY)
    assert svc.current(m, "sql-test", KIND, TARGET)["state"] == "up"
    new = bind(monkeypatch, "postgresql", "sync", "R2")
    assert svc.current(m, "sql-test", KIND, TARGET)["state"] == "unknown"
    m.inv.upsert(name="sql-test", monitor_ports="sql-health=" + new)
    assert svc.current(m, "sql-test", KIND, TARGET)["state"] == "unknown"
    assert not monitor_schedule.jobs_for(m.inv.get("sql-test"), central=False)
    # A previous assignment cannot commit under a new profile.
    schedule = monitor_schedule.MonitorSchedule(m, 60)
    schedule._save(next(iter(jobs.values())), [result("abnormal")])
    assert svc.current(m, "sql-test", KIND, TARGET)["state"] == "unknown"
    record(m, "normal", time.time())
    assert svc.current(m, "sql-test", KIND, TARGET)["state"] == "up"


def test_new_profile_notification_queue(console, monkeypatch):
    expected = bind(monkeypatch, "mysql")
    m = setup(console.m)
    m.inv.upsert(name="sql-test", monitor_ports="sql-health=" + expected)
    t = time.time() - 20
    item = record(m, "normal", t)
    batch = notify.pause(m, notify.preview(m, "sensor", item["id"]), 5, "fixture", "admin", now=t+1)
    record(m, "abnormal", t+2)
    calls = []
    monkeypatch.setattr(oa.mailer, "resolve_auth", lambda *_: calls.append("auth") or (None,None))
    monkeypatch.setattr(oa.mailer, "send_mail", lambda *a, **k: calls.append("send") or (True,""))
    rows = m.alert_lifecycle.process_notifications(now=t+3)
    assert rows and rows[0]["attempts"] == 0 and not calls
    notify.resume(m, batch, "admin", now=t+4)
    rows = m.alert_lifecycle.process_notifications(now=t+65)
    assert rows[0]["state"] == "SENT" and calls == ["auth", "send"]
