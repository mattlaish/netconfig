"""ADP-08 HTTP content / JSON checks against a local server; token never leaks."""
import http.server
import json
import os
import ssl
import threading
import time

import pytest

from netconfig import http_content_adapter as hc
from netconfig import monitor, service_channels as svc
from test_adp18_mail_checks import certs  # noqa: F401
from test_web_ux import _device, console  # noqa: F401

KIND = "application.http_content"
TOKEN = "tok-fixture-9f3a"
root_only = pytest.mark.skipif(os.geteuid() != 0, reason="profile rules need root-owned files")


class Server:
    def __init__(self, tls=None):
        self.status, self.body, self.seen, self.location = 200, b"{}", [], None
        srv = self

        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                srv.seen.append((self.command, self.path, dict(self.headers)))
                self.send_response(srv.status)
                if srv.location:
                    self.send_header("Location", srv.location)
                self.send_header("Content-Length", str(len(srv.body)))
                self.end_headers()
                self.wfile.write(srv.body)
        self.http = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        if tls is not None:
            self.http.socket = tls.wrap_socket(self.http.socket, server_side=True)
        self.port = self.http.server_address[1]
        threading.Thread(target=self.http.serve_forever, daemon=True).start()

    def close(self):
        self.http.shutdown()
        self.http.server_close()


@pytest.fixture
def server():
    s = Server()
    yield s
    s.close()


@pytest.fixture
def profiles(tmp_path, monkeypatch):
    base = tmp_path / "http.d"
    base.mkdir()
    os.chmod(base, 0o755)
    monkeypatch.setenv("NETCONFIG_HTTP_CHECK_DIR", str(base))

    def add(name, mode=0o640, **data):
        path = base / f"{name}.json"
        path.write_text(json.dumps(data))
        os.chmod(path, mode)
        return path
    return add


def run(name="app"):
    row = hc.collect({"kind": "http_content", "target": name, "host": "127.0.0.1"})
    hc.validate(row, name)
    return row


HEALTH = {"status": "ok", "queue": {"depth": 12}, "workers": [{"busy": True}, {"busy": False}], "version": "2.4"}


@root_only
def test_json_assertions_extraction_and_auth_header(server, profiles):
    server.body = json.dumps(HEALTH).encode()
    profiles("app", path="/api/health?full=1", scheme="http", port=server.port, auth={"bearer": TOKEN},
             contains=['"status"'], not_contains=["maintenance"],
             json=[{"path": "status", "op": "eq", "value": "ok"}, {"path": "queue.depth", "op": "lt", "value": 100},
                   {"path": "workers.0.busy", "op": "eq", "value": True}, {"path": "version", "op": "exists"}],
             extract=[{"path": "queue.depth"}, {"path": "workers.0.busy"}])
    row = run()
    assert row["status"] == "match" and row["detail"] == "http=200; failed=-; v1=12.0; v2=1.0"
    method, path, headers = server.seen[0]
    assert method == "GET" and path == "/api/health?full=1" and headers["Authorization"] == "Bearer " + TOKEN
    assert TOKEN not in json.dumps(row)
    assert hc.validate(row, "app")["value_1"] == 12.0


@root_only
@pytest.mark.parametrize("change, failed", [
    ({"status": "degraded"}, "json#1"),
    ({"queue": {"depth": 500}}, "json#2"),
    ({"queue": {"depth": "12"}}, "json#2"),     # text is not a number
    ({"queue": {}}, "json#2"),                  # missing path
])
def test_failing_assertion_is_a_mismatch_with_its_index(server, profiles, change, failed):
    server.body = json.dumps({**HEALTH, **change}).encode()
    profiles("app", path="/h", scheme="http", port=server.port,
             json=[{"path": "status", "op": "eq", "value": "ok"}, {"path": "queue.depth", "op": "lt", "value": 100}])
    row = run()
    assert row["status"] == "mismatch" and f"failed={failed}" in row["detail"]
    assert hc.availability(row["status"]) == "down"
    assert hc.failure_text(row["detail"]).startswith("JSON assertion #")


@root_only
def test_status_text_and_body_failures(server, profiles):
    profiles("app", path="/h", scheme="http", port=server.port, contains=["READY"], not_contains=["maintenance"],
             json=[{"path": "a", "op": "exists"}])
    server.status, server.body = 503, b"READY"
    assert "failed=status" in run()["detail"] and hc.failure_text(run()["detail"]) == "Unexpected HTTP status 503."
    server.status, server.body = 200, b"starting"
    assert "failed=contains#1" in run()["detail"]
    server.body = b"READY but in maintenance"
    assert "failed=not_contains#1" in run()["detail"]
    server.body = b"READY <html>"
    assert "failed=body" in run()["detail"]


@root_only
def test_redirect_is_not_followed(server, profiles):
    server.status, server.location, server.body = 302, "http://198.51.100.9/steal", b""
    profiles("app", path="/h", scheme="http", port=server.port, auth={"header": ["X-API-Key", TOKEN]})
    row = run()
    assert row["status"] == "mismatch" and row["detail"].startswith("http=302; failed=status")
    assert len(server.seen) == 1 and server.seen[0][2]["X-API-Key"] == TOKEN
    profiles("app2", path="/h", scheme="http", port=server.port, expect_status=[302])
    assert run("app2")["status"] == "match"


@root_only
def test_unreachable_large_body_and_profile_errors(server, profiles, monkeypatch):
    profiles("down", path="/h", scheme="http", port=1)
    assert run("down")["status"] == "unreachable"
    monkeypatch.setattr(hc, "MAX_BODY", 10)
    server.body = b"x" * 100
    profiles("big", path="/h", scheme="http", port=server.port)
    assert run("big")["detail"] == "BODY_TOO_LARGE"
    assert run("missing")["detail"] == "PROFILE_UNAVAILABLE"


@root_only
def test_tls_verified_or_unknown(certs, profiles, monkeypatch):  # noqa: F811
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(certs / "srv.pem", certs / "srv.key")
    s = Server(tls=ctx)
    try:
        s.body = b'{"status":"ok"}'
        profiles("tls", path="/h", port=s.port, json=[{"path": "status", "op": "eq", "value": "ok"}])
        assert run("tls")["detail"] == "TLS_VERIFY_FAILED" and run("tls")["status"] == "unknown"
        profiles("insecure", path="/h", port=s.port, verify_tls=False)
        assert run("insecure")["status"] == "match"
        monkeypatch.setenv("SSL_CERT_FILE", str(certs / "ca.pem"))
        assert run("tls")["status"] == "match"
    finally:
        s.close()


@root_only
def test_profile_rules(profiles, tmp_path):
    profiles("good", path="/x", auth={"basic": ["u", "p"]})
    assert hc.load_profile("good")["headers"]["Authorization"].startswith("Basic ")
    bad = {
        "readable": dict(mode=0o644, path="/x"),
        "host": dict(path="http://evil/x"),
        "schemeless": dict(path="//evil/x"),
        "extra": dict(path="/x", method="POST"),
        "op": dict(path="/x", json=[{"path": "a", "op": "regex", "value": "."}]),
        "numop": dict(path="/x", json=[{"path": "a", "op": "lt", "value": "5"}]),
        "jsonpath": dict(path="/x", json=[{"path": "a..b", "op": "exists"}]),
        "hostheader": dict(path="/x", auth={"header": ["Host", "evil"]}),
        "extract": dict(path="/x", extract=[{"path": "a"}, {"path": "b"}, {"path": "c"}]),
    }
    for name, data in bad.items():
        profiles(name, **data)
    os.symlink(tmp_path / "http.d" / "good.json", tmp_path / "http.d" / "link.json")
    for name in (*bad, "link", "missing", "../good"):
        with pytest.raises(ValueError):
            hc.load_profile(name)
    with pytest.raises(ValueError):
        hc.configured({"host": "h", "monitor_ports": "http-check=readable"}, strict=True)
    assert hc.configured({"host": "h", "monitor_ports": "tcp/443 http-check=good"}) == {("http_content", "good"): "good"}


def test_validate_rejects_inconsistent_rows():
    ok = {"kind": "http_content", "target": "a", "status": "match", "value": 3.0, "detail": "http=200; failed=-; v1=-; v2=-"}
    assert hc.validate(ok, "a")["status_code"] == 200
    for change in ({"status": "mismatch"}, {"detail": "http=200; failed=json#1; v1=-; v2=-"},
                   {"value": None}, {"detail": "token=abc"}, {"target": "b"}, {"detail": "http=200; failed=-; v1=nan; v2=-"}):
        with pytest.raises(ValueError):
            hc.validate({**ok, **change}, "a")


def test_comparison_semantics():
    assert hc.holds(True, "eq", True) and not hc.holds(1, "eq", True) and not hc.holds(True, "eq", 1)
    assert hc.holds(5, "lt", 6) and not hc.holds(True, "lt", 6) and not hc.holds(hc._MISSING, "exists", None)
    assert hc.holds(None, "eq", None) and hc.holds("abc", "contains", "b") and hc.holds("x", "ne", "y")
    assert hc.lookup({"a": [{"b": 2}]}, ["a", "0", "b"]) == 2 and hc.lookup({"a": []}, ["a", "0"]) is hc._MISSING


@root_only
def test_channels_alert_and_manual_run(console, server, profiles):  # noqa: F811
    m = console.m
    m.settings.update(optional_availability_reports=True, optional_policy_inheritance=True,
                      monitor_poll_interval=60, operational_notifications_enabled=True)
    server.body = json.dumps(HEALTH).encode()
    profiles("app", path="/h", scheme="http", port=server.port, json=[{"path": "status", "op": "eq", "value": "ok"}],
             extract=[{"path": "queue.depth"}])
    _device(m, "app1", "127.0.0.1", device_type="system", monitor_ports="http-check=app")
    row = next(r for r in monitor.run_device_checks(m, m.inv.get("app1")) if r["kind"] == "http_content")
    assert row["status"] == "match", row
    cur = svc.current(m, "app1", KIND, "app")
    assert cur["state"] == "up"
    key = "sensor:application.http_content|app1|app"
    for _ in range(2):
        time.sleep(.02)
        monitor.persist_results(m, m.inv.get("app1"), [result("mismatch", time.time(), target="app")])
    alert = m.db.active_operational_alert_for_correlation(key)
    assert svc.current(m, "app1", KIND, "app")["state"] == "down" and alert
    assert "http=" not in alert["message"]
    time.sleep(.02)
    monitor.persist_results(m, m.inv.get("app1"), [result("match", time.time(), target="app")])
    assert not m.db.active_operational_alert_for_correlation(key)


# Shared fixtures for the native PostgreSQL adapter contract test.
def setup(m):
    m.settings.update(optional_availability_reports=True, optional_policy_inheritance=True, monitor_poll_interval=60)
    _device(m, "http-test", "192.0.2.48", device_type="system", monitor_ports="http-check=app")
    m.db.conn.execute("UPDATE devices SET created=?,updated=? WHERE name='http-test'", (time.time() - 3600, time.time() - 3600))
    m.db.conn.commit()
    return m


def result(status, t, target="app"):
    if status == "match":
        return {"kind": "http_content", "target": target, "status": "match", "value": 4.0,
                "detail": "http=200; failed=-; v1=12.0; v2=-", "observed_at": t}
    if status == "mismatch":
        return {"kind": "http_content", "target": target, "status": "mismatch", "value": 4.0,
                "detail": "http=200; failed=json#1; v1=-; v2=-", "observed_at": t}
    return {"kind": "http_content", "target": target, "status": status, "value": None, "detail": "NETWORK_TIMEOUT",
            "observed_at": t}
