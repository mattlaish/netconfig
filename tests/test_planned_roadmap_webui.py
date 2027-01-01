"""Tests for NET-09 (/wireless) and SITE-05/08/14 (/site-operations) Web UI modules."""
from __future__ import annotations

import re
import sqlite3
import sys
import types

import pytest

from netconfig import web_site_ops, web_wireless

BANNED_UI_RE = re.compile(
    r"\b(canonical|persisted|bounded|durable|provenance|preflight|bootstrap)\b",
    re.IGNORECASE,
)


class _FakeDB:
    def __init__(self):
        self.conn = sqlite3.connect(":memory:")
        self.audits: list[tuple] = []

    def audit(self, user, action, target, detail=""):
        self.audits.append((user, action, target, detail))


class _FakeManager:
    def __init__(self):
        self.db = _FakeDB()


class _FakeHandler:
    def __init__(self):
        self.manager = _FakeManager()

    def _csrf_field(self):
        return '<input type="hidden" name="csrf" value="tok">'

    def _page(self, title, body, sess):
        return f"<html><head><title>{title}</title></head><body>{body}</body></html>"

    def _send(self, html, status=200, headers=None):
        return {"html": html, "status": status, "headers": headers or []}


def _install_fake_web(monkeypatch):
    fake_web = types.ModuleType("netconfig.web")
    fake_web._can = lambda role, cap: role in ("admin", "operator")
    monkeypatch.setitem(sys.modules, "netconfig.web", fake_web)


def _visible_text(html: str) -> str:
    return re.sub(r"<[^>]+>", " ", html)


def test_wireless_page_and_roaming_and_escaping(monkeypatch):
    _install_fake_web(monkeypatch)
    h = _FakeHandler()
    admin = {"username": "alice", "role": "admin"}
    viewer = {"username": "bob", "role": "viewer"}

    # Initial GET renders cleanly without banned wording
    r0 = web_wireless.page(h, {}, admin)
    assert r0["status"] == 200
    assert "No wireless observations recorded yet." in r0["html"]
    assert not BANNED_UI_RE.search(_visible_text(r0["html"]))

    # Viewer POST is rejected with 403
    rv = web_wireless.action(
        h,
        {
            "source_kind": ["snmp"],
            "controller": ["eh-wlc1"],
            "source_ref": ["snmp:1"],
            "ap_name": ["eh-ap-1"],
        },
        viewer,
    )
    assert rv["status"] == 403

    # Invalid source_kind returns 400
    rbad = web_wireless.action(
        h,
        {
            "source_kind": ["bogus"],
            "controller": ["eh-wlc1"],
            "source_ref": ["ref:1"],
            "ap_name": ["eh-ap-1"],
        },
        admin,
    )
    assert rbad["status"] == 400

    # Admin saves two observations across APs for same client MAC (with XSS payload in SSID)
    r1 = web_wireless.action(
        h,
        {
            "source_kind": ["controller_api"],
            "controller": ["eh-wlc1"],
            "source_ref": ["api:/obs/1"],
            "ap_name": ["eh-ap-2f-01"],
            "band": ["5GHz"],
            "channel": ["36"],
            "client_mac": ["aa:bb:cc:dd:ee:01"],
            "ssid": ["<script>alert(1)</script>"],
            "rssi_dbm": ["-62"],
        },
        admin,
    )
    assert r1["status"] == 200
    assert "<script>" not in r1["html"]
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in r1["html"]

    r2 = web_wireless.action(
        h,
        {
            "source_kind": ["controller_api"],
            "controller": ["eh-wlc1"],
            "source_ref": ["api:/obs/2"],
            "ap_name": ["eh-ap-3f-02"],
            "band": ["5GHz"],
            "channel": ["149"],
            "client_mac": ["aa:bb:cc:dd:ee:01"],
            "ssid": ["EH-STAFF"],
            "rssi_dbm": ["-58"],
        },
        admin,
    )
    assert r2["status"] == 200
    assert "eh-ap-2f-01 → eh-ap-3f-02" in r2["html"]
    assert "api:/obs/1" in r2["html"]
    assert "api:/obs/2" in r2["html"]
    assert not BANNED_UI_RE.search(_visible_text(r2["html"]))
    assert len(h.manager.db.audits) == 2


def test_site_ops_rbac_and_actions(monkeypatch):
    _install_fake_web(monkeypatch)
    h = _FakeHandler()
    admin = {"username": "alice", "role": "admin"}
    viewer = {"username": "bob", "role": "viewer"}

    # Viewer GET and POST are both rejected with 403 and no-store
    rg_v = web_site_ops.page(h, {}, viewer)
    assert rg_v["status"] == 403
    assert ("Cache-Control", "no-store") in rg_v["headers"]
    rp_v = web_site_ops.action(h, {"action": ["ssh_check"]}, viewer)
    assert rp_v["status"] == 403

    # Admin GET renders cleanly with no banned wording and no-store header
    rg = web_site_ops.page(h, {}, admin)
    assert rg["status"] == 200
    assert ("Cache-Control", "no-store") in rg["headers"]
    assert not BANNED_UI_RE.search(_visible_text(rg["html"]))

    # SITE-05: reject arbitrary shell
    r_rej = web_site_ops.action(
        h,
        {
            "action": ["ssh_check"],
            "platform": ["cisco_ios"],
            "target": ["foc-cisco"],
            "command": ["show ip route; rm -rf /"],
        },
        admin,
    )
    assert r_rej["status"] == 200
    assert "rejected" in r_rej["html"]

    # SITE-05: valid allowlisted command returns unsupported (no live SSH runner)
    r_unsup = web_site_ops.action(
        h,
        {
            "action": ["ssh_check"],
            "platform": ["cisco_ios"],
            "target": ["foc-cisco"],
            "command": ["show ip route"],
        },
        admin,
    )
    assert r_unsup["status"] == 200
    assert "unsupported" in r_unsup["html"]

    # SITE-08: record alert, deduplicate identical alert, then ack synced
    r_q1 = web_site_ops.action(
        h,
        {
            "action": ["outbox_record"],
            "site_id": ["foc"],
            "alert_key": ["wan-down"],
            "state": ["OPEN"],
            "epoch": ["1"],
            "summary": ["HGC Metro link unreachable"],
        },
        admin,
    )
    assert r_q1["status"] == 200
    assert "Queued alert" in r_q1["html"]

    r_q2 = web_site_ops.action(
        h,
        {
            "action": ["outbox_record"],
            "site_id": ["foc"],
            "alert_key": ["wan-down"],
            "state": ["OPEN"],
            "epoch": ["1"],
            "summary": ["HGC Metro link unreachable"],
        },
        admin,
    )
    assert r_q2["status"] == 200
    assert "Duplicate alert ignored" in r_q2["html"]

    m = re.search(r'name=event_ids value="([^"]+)"', r_q2["html"])
    assert m is not None
    r_ack = web_site_ops.action(
        h, {"action": ["outbox_ack"], "event_ids": [m.group(1)]}, admin
    )
    assert r_ack["status"] == 200
    assert "Marked 1 alert(s) synced." in r_ack["html"]
    assert "No unsent local alerts queued." in r_ack["html"]

    # SITE-14: agent_check rejects retired and too-old versions
    r_ret = web_site_ops.action(
        h,
        {
            "action": ["agent_check"],
            "agent_id": ["site-foc-1"],
            "agent_version": ["1.4.0"],
            "agent_state": ["RETIRED"],
            "schema": ["site.v1"],
        },
        admin,
    )
    assert r_ret["status"] == 200
    assert "rejected" in r_ret["html"]

    r_old = web_site_ops.action(
        h,
        {
            "action": ["agent_check"],
            "agent_id": ["site-foc-1"],
            "agent_version": ["0.9.0"],
            "min_version": ["1.0.0"],
            "agent_state": ["ACTIVE"],
            "schema": ["site.v1"],
        },
        admin,
    )
    assert r_old["status"] == 200
    assert "rejected" in r_old["html"]

    # SITE-14: agent_retire validates disposition and returns plan
    r_bad_disp = web_site_ops.action(
        h,
        {
            "action": ["agent_retire"],
            "agent_id": ["site-foc-1"],
            "pending_ids": ["r1,r2"],
            "disposition": ["drop_silently"],
        },
        admin,
    )
    assert r_bad_disp["status"] == 400

    r_plan = web_site_ops.action(
        h,
        {
            "action": ["agent_retire"],
            "agent_id": ["site-foc-1"],
            "pending_ids": ["r1,r2"],
            "disposition": ["drain"],
        },
        admin,
    )
    assert r_plan["status"] == 200
    assert "disposition=<code>drain</code>" in r_plan["html"]
    assert "pending=2" in r_plan["html"]
    assert not BANNED_UI_RE.search(_visible_text(r_plan["html"]))
