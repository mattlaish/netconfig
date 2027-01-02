"""Tests for v12 small Web UI wiring: web_firmware, web_advisories, web_dns_reconcile."""
from __future__ import annotations

import json
import re
import sqlite3
import sys
import types

from netconfig import web_advisories, web_dns_reconcile, web_firmware

BANNED_UI_RE = re.compile(
    r"\b(canonical|persisted|bounded|durable|provenance|preflight|bootstrap)\b",
    re.IGNORECASE,
)


class _DB:
    def __init__(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.audits = []

    def audit(self, user, action, target, detail=""):
        self.audits.append((user, action, target, detail))


class _Handler:
    def __init__(self, manager):
        self.manager = manager

    def _csrf_field(self):
        return '<input type="hidden" name="csrf" value="tok">'

    def _page(self, title, body, sess):
        return f"<html><head><title>{title}</title></head><body>{body}</body></html>"

    def _send(self, html, status=200, content_type="text/html", headers=None):
        return {"html": html, "status": status, "headers": headers or []}


def _install_fake_web(monkeypatch):
    fake_web = types.ModuleType("netconfig.web")
    fake_web._can = lambda role, cap: role in ("admin", "approver", "operator")
    monkeypatch.setitem(sys.modules, "netconfig.web", fake_web)


def _visible(html: str) -> str:
    return re.sub(r"<[^>]+>", " ", html)


def test_web_firmware_approval_and_rollback_preview(monkeypatch):
    _install_fake_web(monkeypatch)
    db = _DB()
    db.conn.execute(
        "CREATE TABLE firmware_images (id INTEGER PRIMARY KEY, vendor TEXT, model_pattern TEXT, "
        "version TEXT, filename TEXT, size INTEGER, sha256 TEXT, published_algorithm TEXT, "
        "published_checksum TEXT, notes TEXT, added_by TEXT, added_ts REAL)"
    )
    db.conn.execute(
        "CREATE TABLE firmware_plans (id INTEGER PRIMARY KEY, device TEXT, image_id INTEGER, "
        "created_by TEXT, created_ts REAL, ready INTEGER, checks TEXT)"
    )
    from netconfig import db as dbmod
    db.conn.execute(re.search(r"CREATE TABLE IF NOT EXISTS firmware_plan_approvals \(.*?\);", dbmod._SCHEMA, re.S).group(0))
    db.conn.execute(
        "INSERT INTO firmware_images VALUES (1,'Cisco','C9300-*','17.12.4','c9300.bin',100,?,'sha256',?,'','admin',100.0)",
        ("a" * 64, "a" * 64),
    )
    db.conn.execute(
        "INSERT INTO firmware_plans VALUES (10,'core-sw1',1,'alice',100.0,1,?)",
        (json.dumps([{"id": "image", "label": "Image", "state": "pass", "detail": "ok"}]),),
    )
    db.conn.commit()
    mgr = types.SimpleNamespace(
        db=db,
        inv=types.SimpleNamespace(all=lambda: [{"name": "core-sw1"}]),
        paths=types.SimpleNamespace(home="/tmp"),
    )
    monkeypatch.setattr(web_firmware.advisories, "evaluate", lambda m: {"findings": []})
    h = _Handler(mgr)

    # Viewer cannot approve
    rv = web_firmware.check(h, {"action": ["approve"], "plan_id": ["10"]}, {"username": "bob", "role": "viewer"})
    assert rv["status"] == 400

    # The plan creator cannot approve their own plan
    rv = web_firmware.check(h, {"action": ["approve"], "plan_id": ["10"]}, {"username": "alice", "role": "admin"})
    assert rv["status"] == 400

    # First approver: recorded, not yet approved; no way to name a second person
    first = web_firmware.check(h, {"action": ["approve"], "plan_id": ["10"]}, {"username": "bob", "role": "approver"})
    assert first["status"] == 200
    assert "1/2 approvals recorded" in first["html"]
    assert "secondary_approver" not in first["html"]
    assert not BANNED_UI_RE.search(_visible(first["html"]))

    # Same person again is refused; a different signed-in approver completes it
    again = web_firmware.check(h, {"action": ["approve"], "plan_id": ["10"]}, {"username": "bob", "role": "approver"})
    assert again["status"] == 400
    ok = web_firmware.check(h, {"action": ["approve"], "plan_id": ["10"]}, {"username": "carol", "role": "admin"})
    assert ok["status"] == 200
    assert "Plan approval &amp; rollback checklist" in ok["html"]
    assert "Approved by two independent people." in ok["html"]
    assert "Approval ID:" in ok["html"]
    assert not BANNED_UI_RE.search(_visible(ok["html"]))


def test_web_advisories_csv_conversion_preview(monkeypatch):
    _install_fake_web(monkeypatch)
    mgr = types.SimpleNamespace(db=_DB(), paths=types.SimpleNamespace(home="/tmp"))
    monkeypatch.setattr(
        web_advisories.advisories,
        "evaluate",
        lambda m: {"sources": [], "findings": [], "lifecycle": [], "unchecked": []},
    )
    h = _Handler(mgr)
    admin = {"username": "alice", "role": "admin"}

    # Invalid CSV returns 400
    bad = web_advisories.do_import(
        h,
        {"action": ["convert_csv"], "source": ["Bad"], "retrieved": ["2026-12-20"], "csv_text": ["id\n"]},
        admin,
    )
    assert bad["status"] == 400

    csv_text = (
        "id,vendor,models,affected,fixed,severity,title,url\n"
        "CVE-2026-2001,Cisco,C9300-*,<17.12.4,17.12.4,high,Test CVE,https://example.com/cve\n"
    )
    ok = web_advisories.do_import(
        h,
        {
            "action": ["convert_csv"],
            "source": ["Cisco CSV"],
            "retrieved": ["2026-12-20"],
            "source_url": ["https://example.com/feed.csv"],
            "csv_text": [csv_text],
        },
        admin,
    )
    assert ok["status"] == 200
    assert "CVE-2026-2001" in ok["html"]
    assert "netconfig-advisories-1" in ok["html"]
    assert not BANNED_UI_RE.search(_visible(ok["html"]))


def test_web_dns_reconcile_change_draft(monkeypatch):
    _install_fake_web(monkeypatch)
    db = _DB()
    db.conn.execute(
        "CREATE TABLE dns_reconcile_runs (id INTEGER PRIMARY KEY, created_ts REAL, actor TEXT, "
        "scope TEXT, summary TEXT, results TEXT)"
    )
    sample_rows = [
        {"device": "eh-sw1", "host": "10.1.1.10", "address": "10.1.1.10", "ptr": "", "state": "no_ptr", "note": ""},
    ]
    db.conn.execute(
        "INSERT INTO dns_reconcile_runs VALUES (1, 100.0, 'alice', '', ?, ?)",
        (json.dumps({"no_ptr": 1}), json.dumps(sample_rows)),
    )
    db.conn.commit()
    mgr = types.SimpleNamespace(db=db)
    h = _Handler(mgr)

    ok = web_dns_reconcile.do_run(
        h,
        {"action": ["draft"], "domain": ["hosp.local"]},
        {"username": "alice", "role": "admin"},
    )
    assert ok["status"] == 200
    assert "DNS change draft (not applied)" in ok["html"]
    assert "eh-sw1.hosp.local" in ok["html"]
    assert any(a[1] == "dns_change_draft_created" for a in db.audits)
    assert not BANNED_UI_RE.search(_visible(ok["html"]))
