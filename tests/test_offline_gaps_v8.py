"""Offline tests for v8 gap closures: ADP-14 perf, SITE-14 retire hook, SITE-08 batch sync, DSC-10 tick."""
from __future__ import annotations

import sqlite3

import pytest

from netconfig import manual_discovery, site_agent_lifecycle, site_local_health, windows_services


def test_adp14_configured_perf_and_measurements():
    dev = {
        "monitor_ports": "winservice=Spooler winperf=cpu_pct:70:90 winperf=mem_pct:80:95 winperf=disk_pct:85"
    }
    checks = windows_services.configured_perf(dev, strict=True)
    assert list(checks.keys()) == ["cpu_pct", "mem_pct", "disk_pct"]
    assert checks["cpu_pct"]["unit"] == "%" and checks["disk_pct"]["crit"] is None

    for bad in ("winperf=cpu_pct:95:80", "winperf=cpu_pct:abc:90", "winperf=disk_queue:2:5",
                "winperf=net_kbps:100", "winperf=cpu_pct:150"):
        with pytest.raises(ValueError):
            windows_services.configured_perf({"monitor_ports": bad}, strict=True)
    assert windows_services.configured_perf({"monitor_ports": "winperf=disk_queue:2:5"}) == {}

    rows = windows_services.perf_measurements(
        {"cpu_pct": 92.4, "mem_pct": 82.0, "disk_pct": 10.0},
        checks,
        observed_at=1000.0,
    )
    by_res = {r["resource"]: r for r in rows}
    assert by_res["cpu_pct"]["status"] == "CRITICAL"
    assert by_res["mem_pct"]["status"] == "WARNING"
    assert by_res["disk_pct"]["status"] == "OK"
    assert by_res["cpu_pct"]["sensor_type"] == "host.windows_perf"

    miss = windows_services.perf_measurements({"cpu_pct": float("nan")}, {"cpu_pct": checks["cpu_pct"]})
    assert miss[0]["status"] == "UNKNOWN"


def test_site14_apply_retirement_enforces_disposition_and_delegates():
    calls = []

    def fake_retire(state, confirm):
        calls.append((state, confirm))
        return {"state": "local_collector_retirement_persisted", "plan_sha256": confirm}

    # drain / export blocked while pending results remain
    with pytest.raises(ValueError, match="Cannot retire"):
        site_agent_lifecycle.apply_retirement(
            "/tmp/state",
            "abc123",
            "site-foc-1",
            [{"id": "r1"}],
            disposition="drain",
            retire_fn=fake_retire,
        )
    assert calls == []

    # drain succeeds once pending results are cleared
    res = site_agent_lifecycle.apply_retirement(
        "/tmp/state",
        "abc123",
        "site-foc-1",
        [],
        disposition="drain",
        retire_fn=fake_retire,
    )
    assert res["applied"] is True
    assert res["outcome"]["state"] == "local_collector_retirement_persisted"
    assert calls == [("/tmp/state", "abc123")]

    # discard_with_audit allowed with pending results, marks requires_audit=True
    res2 = site_agent_lifecycle.apply_retirement(
        "/tmp/state",
        "def456",
        "site-foc-1",
        [{"id": "r2"}],
        disposition="discard_with_audit",
        retire_fn=fake_retire,
    )
    assert res2["plan"]["requires_audit"] is True
    assert res2["applied"] is True
    assert len(calls) == 2


def test_site08_outbox_export_batch_and_summary():
    conn = sqlite3.connect(":memory:")
    outbox = site_local_health.LocalAlertOutbox(conn)

    e1, ok1 = outbox.record("foc", "wan-1", "OPEN", "first", epoch=1, now=100.0)
    e2, ok2 = outbox.record("foc", "wan-2", "OPEN", "second", epoch=1, now=110.0)
    e3, ok3 = outbox.record("eh", "wan-3", "OPEN", "other site", epoch=1, now=105.0)
    assert (ok1, ok2, ok3) == (True, True, True)

    batch = outbox.export_unsent_batch("foc", limit=1)
    assert len(batch) == 1
    assert batch[0]["event_id"] == e1

    outbox.acknowledge_synced([e1], now=120.0)
    s_foc = outbox.sync_status_summary("foc")
    assert s_foc == {
        "site_id": "foc",
        "pending_count": 1,
        "synced_count": 1,
        "oldest_pending_ts": 110.0,
    }
    s_all = outbox.sync_status_summary()
    assert s_all["pending_count"] == 2
    assert s_all["synced_count"] == 1
    assert s_all["oldest_pending_ts"] == 105.0


def test_dsc10_run_scheduled_rescan_tick(monkeypatch):
    class _Mgr:
        def __init__(self, settings):
            self.settings = settings

    # Disabled by default
    r_off = manual_discovery.run_scheduled_rescan_tick(_Mgr({}))
    assert r_off == {"ran": False, "started": None, "reason": "disabled"}

    # Enabled delegates to run_due_rescans
    monkeypatch.setattr(
        manual_discovery,
        "run_due_rescans",
        lambda mgr, actor="scheduler", now=None: {"started": "scan-1", "range_id": 7, "hosts": 4},
    )
    r_on = manual_discovery.run_scheduled_rescan_tick(_Mgr({"discovery_rescan_enabled": True}))
    assert r_on["ran"] is True
    assert r_on["started"] == "scan-1"

    # Exception is caught cleanly
    def _boom(mgr, actor="scheduler", now=None):
        raise RuntimeError("db busy")

    monkeypatch.setattr(manual_discovery, "run_due_rescans", _boom)
    r_err = manual_discovery.run_scheduled_rescan_tick(_Mgr({}), enabled=True)
    assert r_err["ran"] is False
    assert r_err["started"] is None
    assert "db busy" in r_err["reason"]


def test_adp14_monitor_checks_and_row_extraction():
    from netconfig import monitor_checks

    ok_dev = {"host": "10.0.0.1", "monitor_ports": "winperf=cpu_pct:70:90 winservice=Spooler"}
    assert monitor_checks.advanced_checks(ok_dev, strict=True) == {}

    bad_dev = {"host": "10.0.0.1", "monitor_ports": "winperf=cpu_pct:99:50"}
    with pytest.raises(ValueError, match="warning <= critical"):
        monitor_checks.advanced_checks(bad_dev, strict=True)

    cpu, st = "1.3.6.1.2.1.25.3.3.1.2", "1.3.6.1.2.1.25.2.3.1"
    vals, ts = windows_services.perf_values_from_rows([
        {"oid": cpu + ".1", "value": "80", "ts": 200.0},
        {"oid": cpu + ".2", "value": "40", "ts": 210.0},
        # physical memory: 4 KiB units, 1000 of 4000 used
        {"oid": st + ".2.1", "value": "1.3.6.1.2.1.25.2.1.2", "ts": 150.0},
        {"oid": st + ".4.1", "value": "4096", "ts": 150.0},
        {"oid": st + ".5.1", "value": "4000", "ts": 150.0},
        {"oid": st + ".6.1", "value": "1000", "ts": 150.0},
        # two fixed disks: 50 % and 90 %
        {"oid": st + ".2.2", "value": "1.3.6.1.2.1.25.2.1.4", "ts": 160.0},
        {"oid": st + ".4.2", "value": "4096", "ts": 160.0},
        {"oid": st + ".5.2", "value": "100", "ts": 160.0},
        {"oid": st + ".6.2", "value": "50", "ts": 160.0},
        {"oid": st + ".2.3", "value": "1.3.6.1.2.1.25.2.1.4", "ts": 170.0},
        {"oid": st + ".4.3", "value": "512", "ts": 170.0},
        {"oid": st + ".5.3", "value": "10", "ts": 170.0},
        {"oid": st + ".6.3", "value": "9", "ts": 170.0},
        # virtual memory is not physical memory
        {"oid": st + ".2.4", "value": "1.3.6.1.2.1.25.2.1.3", "ts": 100.0},
        {"oid": st + ".4.4", "value": "4096", "ts": 100.0},
        {"oid": st + ".5.4", "value": "10", "ts": 100.0},
        {"oid": st + ".6.4", "value": "10", "ts": 100.0},
    ])
    assert vals == {"cpu_pct": 60.0, "mem_pct": 25.0, "disk_pct": 90.0}
    assert ts == 150.0


def test_dsc10_scheduler_leader_guard(monkeypatch):
    class _LeaderMgr:
        def __init__(self, is_leader):
            self.settings = {"discovery_rescan_enabled": True}
            self._is_leader = is_leader

        def scheduler_leader(self, name):
            assert name == "discovery-rescan"
            return self._is_leader

    r_standby = manual_discovery.run_scheduled_rescan_tick(_LeaderMgr(False))
    assert r_standby == {"ran": False, "started": None, "reason": "not_leader"}

    monkeypatch.setattr(
        manual_discovery,
        "run_due_rescans",
        lambda mgr, actor="scheduler", now=None: {"started": "scan-2", "range_id": 1, "hosts": 2},
    )
    r_lead = manual_discovery.run_scheduled_rescan_tick(_LeaderMgr(True))
    assert r_lead["ran"] is True
    assert r_lead["started"] == "scan-2"


def test_web_site_ops_export_and_retire_apply_guards(monkeypatch):
    import re
    import sys
    import types
    from netconfig import web_site_ops

    fake_web = types.ModuleType("netconfig.web")
    fake_web._can = lambda role, cap: role in ("admin", "operator")
    monkeypatch.setitem(sys.modules, "netconfig.web", fake_web)

    class _DB:
        def __init__(self):
            self.conn = sqlite3.connect(":memory:")
            self.audits = []

        def audit(self, user, action, target, detail=""):
            self.audits.append((user, action, target, detail))

    class _Handler:
        def __init__(self):
            self.manager = types.SimpleNamespace(db=_DB())

        def _csrf_field(self):
            return '<input type="hidden" name="csrf" value="t">'

        def _page(self, title, body, sess):
            return f"<html><body>{body}</body></html>"

        def _send(self, html, status=200, headers=None):
            return {"html": html, "status": status, "headers": headers or []}

    h = _Handler()
    admin = {"username": "alice", "role": "admin"}

    web_site_ops.action(
        h,
        {
            "action": ["outbox_record"],
            "site_id": ["foc"],
            "alert_key": ["wan-down"],
            "state": ["OPEN"],
            "epoch": ["1"],
            "summary": ["link lost"],
        },
        admin,
    )
    r_exp = web_site_ops.action(h, {"action": ["outbox_export"]}, admin)
    assert r_exp["status"] == 200
    assert "Exported 1 unsent alert(s)." in r_exp["html"]
    assert "Pending: <strong>1</strong>" in r_exp["html"]
    assert "wan-down" in r_exp["html"]
    assert any(a[1] == "site_local_alert_export" for a in h.manager.db.audits)

    # Incomplete apply args return 400
    r_inc = web_site_ops.action(
        h,
        {
            "action": ["agent_retire"],
            "agent_id": ["site-foc-1"],
            "disposition": ["drain"],
            "state_dir": ["/var/lib/netconfig/site"],
        },
        admin,
    )
    assert r_inc["status"] == 400

    # Apply with drain + pending items returns 400
    r_blk = web_site_ops.action(
        h,
        {
            "action": ["agent_retire"],
            "agent_id": ["site-foc-1"],
            "disposition": ["drain"],
            "pending_ids": ["r1"],
            "state_dir": ["/var/lib/netconfig/site"],
            "confirm_plan_sha256": ["a" * 64],
        },
        admin,
    )
    assert r_blk["status"] == 400
    assert "root command" in r_blk["html"] and "not from the Web console" in r_blk["html"]
    assert not any(a[1] == "site_agent_retire_apply" for a in h.manager.db.audits)

    banned = re.compile(r"\b(canonical|persisted|bounded|durable|provenance|preflight|bootstrap)\b", re.IGNORECASE)
    visible = re.sub(r"<[^>]+>", " ", r_exp["html"])
    assert not banned.search(visible)
