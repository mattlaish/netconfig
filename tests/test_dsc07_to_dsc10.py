"""DSC-07, DSC-08, DSC-09 and DSC-10 unit verification."""
import json
import time
import types

import pytest

from netconfig import credential_preflight as cp
from netconfig import discovery_ranges as dr
from netconfig import manual_discovery as discovery
from netconfig import template_catalog as tc
from netconfig.db import Database


def test_dsc07_dsc08_family_mapping_and_field_isolation():
    assert tc.device_type_for("router") == "network"
    assert tc.device_type_for("switch") == "network"
    assert tc.device_type_for("firewall") == "network"
    assert tc.device_type_for("linux") == "system"
    assert tc.device_type_for("windows") == "system"
    assert tc.device_type_for("application") == "application"

    assert tc.check_field_isolation("application", ["http", "tls"]) is True
    with pytest.raises(ValueError, match="not allowed for application"):
        tc.check_field_isolation("application", ["http", "snmp_version", "vpn"])
    with pytest.raises(ValueError, match="not allowed for linux"):
        tc.check_field_isolation("linux", ["cpu", "vpn"])

    pack = tc.describe_pack("firewall", ["vpn", "cpu", "interfaces", "interface_alerts"])
    assert pack["device_type"] == "network"
    assert [i["id"] for i in pack["items"]] == ["cpu", "interfaces", "interface_alerts", "vpn"]


def test_dsc09_preflight_categories_and_secret_redaction():
    # Unsupported protocol & missing fields
    assert cp.preflight("192.0.2.1", protocol="telnet")["category"] == "unsupported"
    assert cp.preflight("192.0.2.1", protocol="snmpv2c", credentials={})["category"] == "unsupported"
    assert cp.preflight("192.0.2.1", protocol="ssh", credentials={"username": "admin"})["category"] == "unsupported"

    # Auth error with secret scrubbed
    def auth_fail(host, proto, creds):
        raise RuntimeError(f"Authentication failed for {creds['password']}")

    r_auth = cp.preflight("192.0.2.1", protocol="ssh", credentials={"username": "admin", "password": "SuperSecret!"}, runner=auth_fail)
    assert not r_auth["ok"] and r_auth["category"] == "auth_error" and r_auth["stored"] is False
    assert "SuperSecret!" not in r_auth["detail"] and "***" in r_auth["detail"]

    # Permission error
    r_perm = cp.preflight(
        "192.0.2.1",
        protocol="https",
        credentials={"token": "tok-12345"},
        runner=lambda h, p, c: {"ok": False, "detail": "HTTP 403 Forbidden"},
    )
    assert not r_perm["ok"] and r_perm["category"] == "permission_error"

    # Protocol error
    r_proto = cp.preflight(
        "192.0.2.1",
        protocol="snmpv2c",
        credentials={"community": "public123"},
        runner=lambda h, p, c: (_ for _ in ()).throw(TimeoutError("SNMP timed out")),
    )
    assert not r_proto["ok"] and r_proto["category"] == "protocol_error"

    # Success
    r_ok = cp.preflight(
        "192.0.2.1",
        protocol="snmpv3",
        credentials={"username": "netmon", "auth_pass": "authsecret"},
        runner=lambda h, p, c: {"ok": True, "detail": "sysObjectID read ok"},
    )
    assert r_ok["ok"] and r_ok["category"] == "ok" and r_ok["stored"] is False


def test_dsc10_due_scheduled_ranges(tmp_path):
    db = Database(str(tmp_path / "sched.db"))
    try:
        m = types.SimpleNamespace(db=db, settings={"optional_discovery_enrollment": True})
        now = time.time()
        rid = dr.approve(
            m, "admin", name="core-lan", cidr="192.0.2.0/28", excludes=[],
            max_hosts=14, rate=2, parallelism=1, days=30, reason="periodic review", now=now - 7200,
        )
        # Manual-only (interval=0) -> never due
        assert discovery.due_scheduled_ranges(m, {rid: 0}, now=now) == []
        # Never scanned yet + 1h interval -> due
        due = discovery.due_scheduled_ranges(m, {rid: 1}, now=now)
        assert len(due) == 1 and due[0]["range_id"] == rid and due[0]["last_run_ts"] is None

        # Record a recent run inside that range -> no longer due for 1h interval
        plan = json.dumps({"range": {"id": rid, "name": "core-lan"}, "scopes": ["192.0.2.0/28"], "hosts": ["192.0.2.1"]})
        db.conn.execute(
            "INSERT INTO manual_discovery_runs (id, created, completed, state, actor, plan_json, results_json) "
            "VALUES ('recent', ?, ?, 'REVIEWED', 'admin', ?, '[]')",
            (now - 300, now - 290, plan),
        )
        db.conn.commit()
        assert discovery.due_scheduled_ranges(m, {rid: 1}, now=now) == []
        # Advance clock past 1h -> due again
        assert len(discovery.due_scheduled_ranges(m, {rid: 1}, now=now + 3400)) == 1
    finally:
        db.close()


def test_dsc09_live_http_runner_loopback():
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            auth = self.headers.get("Authorization", "")
            if auth == "Bearer good-token":
                code = 200
            elif auth == "Bearer readonly-token":
                code = 403
            else:
                code = 401
            self.send_response(code)
            self.end_headers()
            self.wfile.write(b"ok")

    srv = HTTPServer(("127.0.0.1", 0), Handler)
    port = srv.server_port
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        # Plain HTTP with credentials must be refused unless explicitly opted in.
        r_refused = cp.preflight("127.0.0.1", protocol="http", credentials={"port": port, "token": "good-token"}, runner=cp.live_runner)
        assert not r_refused["ok"] and r_refused["category"] == "unsupported"

        r_ok = cp.preflight("127.0.0.1", protocol="http", credentials={"port": port, "token": "good-token", "allow_insecure_http": True}, runner=cp.live_runner)
        assert r_ok["ok"] and r_ok["category"] == "ok" and r_ok["stored"] is False

        r_403 = cp.preflight("127.0.0.1", protocol="http", credentials={"port": port, "token": "readonly-token", "allow_insecure_http": True}, runner=cp.live_runner)
        assert not r_403["ok"] and r_403["category"] == "permission_error"

        r_401 = cp.preflight("127.0.0.1", protocol="http", credentials={"port": port, "token": "bad-token", "allow_insecure_http": True}, runner=cp.live_runner)
        assert not r_401["ok"] and r_401["category"] == "auth_error"
    finally:
        srv.shutdown()
        srv.server_close()


def test_dsc10_run_due_rescans_opt_in(tmp_path, monkeypatch):
    db = Database(str(tmp_path / "optin.db"))
    try:
        now = time.time()
        m = types.SimpleNamespace(
            db=db,
            settings={"optional_discovery_enrollment": True, "optional_icmp_checks": True},
        )
        rid = dr.approve(
            m, "admin", name="optin-lan", cidr="192.0.2.0/29", excludes=[],
            max_hosts=6, rate=2, parallelism=1, days=30, reason="scheduled opt-in", now=now - 7200,
        )
        # Disabled by default -> never starts
        assert discovery.run_due_rescans(m, now=now)["reason"] == "disabled"

        # Enable explicitly with 1h interval -> calls scan() once for the due range
        m.settings["discovery_rescan_enabled"] = True
        m.settings["discovery_rescan_intervals"] = {str(rid): 1}
        calls = []
        monkeypatch.setattr(discovery, "scan", lambda mgr, plan, actor, background=False: (calls.append((plan, actor, background)) or "run-123"))
        out = discovery.run_due_rescans(m, actor="scheduler", now=now)
        assert out["started"] == "run-123" and out["range_id"] == rid
        assert len(calls) == 1 and calls[0][1] == "scheduler" and calls[0][2] is True
    finally:
        db.close()


def test_dsc09_http_redirect_and_404_not_ok():
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            if self.path == "/redir":
                self.send_response(302)
                self.send_header("Location", "/login")
                self.end_headers()
            else:
                self.send_response(404)
                self.end_headers()

    srv = HTTPServer(("127.0.0.1", 0), Handler)
    port = srv.server_port
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        r_302 = cp.preflight("127.0.0.1", protocol="http", credentials={"port": port, "path": "/redir"}, runner=cp.live_runner)
        assert not r_302["ok"] and r_302["category"] == "auth_error"
        r_404 = cp.preflight("127.0.0.1", protocol="http", credentials={"port": port, "path": "/missing"}, runner=cp.live_runner)
        assert not r_404["ok"] and r_404["category"] == "protocol_error"
    finally:
        srv.shutdown()
        srv.server_close()


def test_dsc09_allowed_ranges_and_snmp_get_oids(monkeypatch):
    ranges = [{"cidr": "192.0.2.0/24", "excludes": ["192.0.2.99/32"]}]
    r_out = cp.preflight("10.0.0.1", protocol="https", allowed_ranges=ranges, runner=cp.live_runner)
    assert not r_out["ok"] and r_out["category"] == "permission_error"
    r_excl = cp.preflight("192.0.2.99", protocol="https", allowed_ranges=ranges, runner=cp.live_runner)
    assert not r_excl["ok"] and r_excl["category"] == "permission_error"
    r_host = cp.preflight("internal.local", protocol="https", allowed_ranges=ranges, runner=cp.live_runner)
    assert not r_host["ok"] and r_host["category"] == "permission_error"

    import netconfig.snmp as snmp_mod
    seen = {}
    def fake_get_oids(host, oids, **kw):
        seen.update(host=host, oids=oids, kw=kw)
        return [(oids[0], "1.3.6.1.4.1.9.1.1")]
    monkeypatch.setattr(snmp_mod, "get_oids", fake_get_oids)
    r_snmp = cp.preflight("192.0.2.10", protocol="snmpv2c", credentials={"community": "ro"}, allowed_ranges=ranges, runner=cp.live_runner)
    assert r_snmp["ok"] and r_snmp["category"] == "ok" and "1.3.6.1.4.1.9.1.1" in r_snmp["detail"]
    assert seen["host"] == "192.0.2.10" and seen["oids"] == ["1.3.6.1.2.1.1.2.0"]


def test_dsc10_run_due_rescans_larger_than_max_hosts(tmp_path, monkeypatch):
    db = Database(str(tmp_path / "bigrange.db"))
    try:
        now = time.time()
        m = types.SimpleNamespace(
            db=db,
            settings={
                "optional_discovery_enrollment": True,
                "optional_icmp_checks": True,
                "discovery_rescan_enabled": True,
            },
        )
        # /26 has 62 usable hosts, but max_hosts=8
        rid = dr.approve(
            m, "admin", name="wide-lan", cidr="192.0.2.0/26", excludes=["192.0.2.1/32"],
            max_hosts=8, rate=2, parallelism=1, days=30, reason="wide range cap test", now=now - 7200,
        )
        m.settings["discovery_rescan_intervals"] = {str(rid): 1}
        calls = []
        monkeypatch.setattr(discovery, "scan", lambda mgr, plan, actor, background=False: (calls.append(plan) or "run-wide"))
        out = discovery.run_due_rescans(m, actor="scheduler", now=now)
        assert out["started"] == "run-wide" and out["hosts"] == 8
        assert "192.0.2.1" not in calls[0]["hosts"]
        assert len(calls[0]["hosts"]) == 8
    finally:
        db.close()
