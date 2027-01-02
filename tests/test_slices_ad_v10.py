"""Tests for v10 offline slices A-D: CFG-08, CFG-07, INV-06, DSC-10."""
from __future__ import annotations

import json
import re
import sqlite3
import types

import pytest

from netconfig import advisories, dns_reconcile, firmware, manual_discovery


class _FakeDB:
    def __init__(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.audits = []

    def audit(self, user, action, target, detail=""):
        self.audits.append((user, action, target, detail))


def _approvals_ddl():
    from netconfig import db as dbmod
    return re.search(r"CREATE TABLE IF NOT EXISTS firmware_plan_approvals \(.*?\);", dbmod._SCHEMA, re.S).group(0)


def test_slice_a_cfg08_two_person_approval_and_execute_plan(monkeypatch):
    db = _FakeDB()
    db.conn.execute(
        "CREATE TABLE firmware_images (id INTEGER PRIMARY KEY, version TEXT, filename TEXT, sha256 TEXT)"
    )
    db.conn.execute(
        "CREATE TABLE firmware_plans (id INTEGER PRIMARY KEY, device TEXT, image_id INTEGER, created_by TEXT, ready INTEGER)"
    )
    db.conn.execute(_approvals_ddl())
    db.conn.execute(
        "INSERT INTO firmware_images (id, version, filename, sha256) VALUES (1, '17.12.4', 'c9300.bin', ?)",
        ("a" * 64,),
    )
    db.conn.execute(
        "INSERT INTO firmware_plans (id, device, image_id, created_by, ready) VALUES (10, 'core-sw1', 1, 'alice', 1)"
    )
    db.conn.execute(
        "INSERT INTO firmware_plans (id, device, image_id, created_by, ready) VALUES (11, 'core-sw2', 1, 'alice', 0)"
    )
    db.conn.commit()
    mgr = types.SimpleNamespace(db=db)
    ready = {"value": True}
    monkeypatch.setattr(firmware, "readiness", lambda m, device, image_id, now=None: (
        {}, [{"label": "Backup", "state": "pass" if ready["value"] else "fail"}], ready["value"]))

    with pytest.raises(ValueError, match="role"):
        firmware.approve_plan(mgr, "bob", 10, approver_role="viewer")
    with pytest.raises(ValueError, match="creator"):
        firmware.approve_plan(mgr, "alice", 10, approver_role="admin")
    with pytest.raises(ValueError, match="readiness"):
        firmware.approve_plan(mgr, "bob", 11, approver_role="admin")

    first = firmware.approve_plan(mgr, "bob", 10, approver_role="approver", now=1700000000.0)
    assert first["approved"] is False and [a["approver"] for a in first["approvers"]] == ["bob"]
    with pytest.raises(ValueError, match="already approved"):
        firmware.approve_plan(mgr, "BOB", 10, approver_role="admin")
    # One approval is not enough to execute, whatever the caller claims.
    with pytest.raises(ValueError, match="two independent approvals"):
        firmware.execute_plan(mgr, 10)

    second = firmware.approve_plan(mgr, "carol", 10, approver_role="admin", now=1700000100.0)
    assert second["approved"] is True
    assert len(second["approval_id"]) == 24
    assert second["rollback_plan"]["steps"]
    assert [a[1] for a in db.audits].count("firmware_plan_approve") == 2
    # Stored, so a fresh read sees the same state.
    assert firmware.approval_status(mgr, 10)["approved"] is True

    dry = firmware.execute_plan(mgr, 10)
    assert dry["status"] == "unsupported" and dry["executed"] is False
    assert dry["rollback_plan"]["device"] == "core-sw1"

    live = firmware.execute_plan(mgr, 10, transport=lambda a: {"status": "ok", "executed": True, "id": a["approval_id"]})
    assert live["status"] == "ok" and live["executed"] is True
    assert any(a[1] == "firmware_plan_execute" for a in db.audits)

    # Readiness is re-checked at execution time.
    ready["value"] = False
    with pytest.raises(ValueError, match="readiness no longer passes"):
        firmware.execute_plan(mgr, 10)


def test_slice_b_cfg07_csv_feed_and_deduplication():
    csv_data = (
        "id,vendor,models,affected,fixed,severity,title,url\n"
        "CVE-2026-1001,Cisco,C9300-*,<17.12.4,17.12.4,medium,Initial advisory,https://example.com/1\n"
        "CVE-2026-1001,Cisco,C9400-*,>=17.9 <17.9.5,17.9.5,high,,\n"
        "CVE-2026-1002,Fortinet,FGT-*,<7.4.5,7.4.5,critical,SSL-VPN issue,https://example.com/2\n"
    )
    raw = advisories.normalize_csv_feed(
        csv_data,
        source="Vendor CSV Batch",
        retrieved="2026-12-20",
        source_url="https://example.com/feed.csv",
        now=1800000000.0,
    )
    parsed = json.loads(raw.decode("utf-8"))
    assert parsed["format"] == advisories.FORMAT
    assert len(parsed["advisories"]) == 2
    by_id = {a["id"]: a for a in parsed["advisories"]}
    c1 = by_id["CVE-2026-1001"]
    assert c1["severity"] == "high"
    assert c1["models"] == ["C9300-*", "C9400-*"]
    assert c1["affected"] == ["<17.12.4", ">=17.9 <17.9.5"]
    assert c1["title"] == "Initial advisory"


def test_slice_c_inv06_change_draft_and_audit():
    db = _FakeDB()
    mgr = types.SimpleNamespace(db=db)
    rows = [
        {"state": "no_ptr", "device": "eh-sw1", "address": "10.1.1.10", "host": "10.1.1.10", "ptr": ""},
        {"state": "ptr_mismatch", "device": "foc-r1", "address": "10.1.1.5", "host": "10.1.1.5", "ptr": "wrong.local", "note": "mismatch"},
        {"state": "ptr_name_missing", "device": "", "address": "10.1.1.9", "host": "", "ptr": "orphan.hosp.local"},
        {"state": "name_not_found", "device": "lmh-ap1", "address": "", "host": "lmh-ap1.hosp.local", "ptr": ""},
        {"state": "ok", "device": "ok-dev", "address": "10.1.1.20", "host": "10.1.1.20", "ptr": "ok-dev.hosp.local"},
    ]
    draft = dns_reconcile.record_change_draft(mgr, "alice", rows, domain="hosp.local")
    assert draft["applied"] is False
    assert draft["count"] == 4
    assert all(p["requires_approval"] is True for p in draft["proposals"])
    actions = {(p["record_type"], p["action"]) for p in draft["proposals"]}
    assert actions == {("PTR", "add"), ("PTR", "update"), ("A", "add"), ("A/AAAA", "review")}
    assert any(a[1] == "dns_change_draft_created" for a in db.audits)


def test_slice_d_dsc10_last_rescan_status_tracking(monkeypatch):
    class _Mgr:
        def __init__(self, settings, leader=True):
            self.settings = settings
            self._leader = leader

        def scheduler_leader(self, name):
            return self._leader

    manual_discovery.run_scheduled_rescan_tick(_Mgr({}), now=100.0)
    st = manual_discovery.last_rescan_status()
    assert st["reason"] == "disabled"
    assert st["ts"] == 100.0

    manual_discovery.run_scheduled_rescan_tick(_Mgr({"discovery_rescan_enabled": True}, leader=False), now=110.0)
    st = manual_discovery.last_rescan_status()
    assert st["reason"] == "not_leader"
    assert st["ts"] == 110.0

    monkeypatch.setattr(
        manual_discovery,
        "run_due_rescans",
        lambda mgr, actor="scheduler", now=None: {"started": "scan-9", "range_id": 3, "hosts": 5},
    )
    manual_discovery.run_scheduled_rescan_tick(_Mgr({"discovery_rescan_enabled": True}, leader=True), now=120.0)
    st = manual_discovery.last_rescan_status()
    assert st["ran"] is True
    assert st["started"] == "scan-9"
    assert st["ts"] == 120.0
