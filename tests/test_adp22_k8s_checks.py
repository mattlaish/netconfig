"""ADP-22 read-only Kubernetes health against a fake HTTPS API; counts only, GET only."""
import http.server
import json
import os
import threading
import time

import pytest

from netconfig import k8s_adapter as k8s, monitor
from netconfig import service_channels as svc
from test_adp18_mail_checks import certs, tls_server  # noqa: F401
from test_web_ux import _device, console  # noqa: F401

KIND = "container.kubernetes_cluster"
root_only = pytest.mark.skipif(os.geteuid() != 0, reason="profile rules need root-owned files")
TOKEN = "fixture-token-1234"


def node(ready=True):
    return {"status": {"conditions": [{"type": "Ready", "status": "True" if ready else "False"}]}}


def dep(want=2, have=2):
    return {"spec": {"replicas": want}, "status": {"availableReplicas": have}}


class Api:
    def __init__(self, certs, nodes, deployments, pods, *, status=200, cont=False, redirect=None):
        self.requests = []
        api = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                api.requests.append((self.command, self.path, self.headers.get("Authorization")))
                if redirect:
                    self.send_response(302); self.send_header("Location", redirect); self.end_headers(); return
                if status != 200:
                    self.send_response(status); self.end_headers(); return
                items = nodes if "/nodes" in self.path else deployments if "/deployments" in self.path else pods
                body = json.dumps({"items": items, "metadata": {"continue": "x"} if cont else {}}).encode()
                self.send_response(200); self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.socket = tls_server(certs).wrap_socket(self.server.socket, server_side=True)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.port = self.server.server_address[1]

    def close(self):
        self.server.shutdown()


@pytest.fixture
def profiles(tmp_path, monkeypatch, certs):  # noqa: F811
    base = tmp_path / "kubernetes.d"
    base.mkdir()
    os.chmod(base, 0o755)
    monkeypatch.setenv("NETCONFIG_K8S_DIR", str(base))

    def add(name, port, mode=0o640, **extra):
        data = {"server": f"https://127.0.0.1:{port}", "token": TOKEN, "ca_file": str(certs / "ca.pem"), **extra}
        path = base / f"{name}.json"
        path.write_text(json.dumps({k: v for k, v in data.items() if v is not None}))
        os.chmod(path, mode)
        return path
    return add


def run(name="prod"):
    row = k8s.collect({"kind": "k8s", "target": name, "host": "127.0.0.1"})
    k8s.validate(row, name)
    return row


@root_only
@pytest.mark.parametrize("nodes,deps,pods,status", [
    ([node(), node(), node()], [dep(), dep(3, 3)], [], "normal"),
    ([node(), node(False)], [dep()], [], "abnormal"),
    ([node()], [dep(3, 1)], [], "abnormal"),
    ([node()], [dep()], [{"status": {"phase": "Pending"}}], "degraded"),
])
def test_verdict_from_counts(certs, profiles, nodes, deps, pods, status):  # noqa: F811
    api = Api(certs, nodes, deps, pods)
    try:
        profiles("prod", api.port)
        row = run()
        assert row["status"] == status and row["value"] >= 0
        assert k8s.availability(status) == ("down" if status == "abnormal" else "up")
        methods = {m for m, _, _ in api.requests}
        assert methods == {"GET"} and all(auth == "Bearer " + TOKEN for _, _, auth in api.requests)
        assert any("fieldSelector=status.phase!%3DRunning" in p or "fieldSelector=status.phase!=Running" in p for _, p, _ in api.requests)
    finally:
        api.close()


@root_only
def test_namespace_scope_truncation_and_auth_failure(certs, profiles):  # noqa: F811
    api = Api(certs, [node()], [dep()], [], cont=True)
    try:
        profiles("prod", api.port, namespace="shop")
        assert run()["detail"].endswith("truncated=yes")
        assert any(p.startswith("/apis/apps/v1/namespaces/shop/deployments") for _, p, _ in api.requests)
    finally:
        api.close()
    api = Api(certs, [], [], [], status=403)
    try:
        profiles("prod", api.port)
        assert run()["detail"] == "AUTH_FAILED" and run()["status"] == "unknown"
    finally:
        api.close()


@root_only
def test_token_never_follows_a_redirect_or_a_proxy(certs, profiles, monkeypatch):  # noqa: F811
    other = Api(certs, [node()], [dep()], [])
    api = Api(certs, [], [], [], redirect=f"https://127.0.0.1:{other.port}/api/v1/nodes")
    try:
        profiles("prod", api.port)
        assert run()["detail"] == "HTTP_302" and other.requests == []
        monkeypatch.setenv("HTTPS_PROXY", "http://127.0.0.1:9")       # would fail if honoured
        profiles("prod", other.port)
        assert run()["status"] == "normal"
    finally:
        api.close()
        other.close()


@root_only
def test_profile_rules(profiles, tmp_path):
    profiles("good", 6443)
    assert k8s.load_profile("good", "127.0.0.1")["server"] == "https://127.0.0.1:6443"
    with pytest.raises(ValueError, match="device address"):
        k8s.load_profile("good", "192.0.2.9")
    profiles("readable", 6443, mode=0o644)
    profiles("plain", 6443, server="http://127.0.0.1:6443")
    profiles("extra", 6443, kubeconfig="x")
    good = tmp_path / "kubernetes.d" / "good.json"
    os.symlink(good, tmp_path / "kubernetes.d" / "link.json")
    for name in ("readable", "plain", "extra", "link", "missing", "../good", "Bad"):
        with pytest.raises(ValueError):
            k8s.load_profile(name, "127.0.0.1")
        assert k8s.collect({"kind": "k8s", "target": name, "host": "127.0.0.1"})["detail"] == "PROFILE_UNAVAILABLE"
    assert k8s.configured({"host": "127.0.0.1", "monitor_ports": "k8s-check=good"}, strict=True) == {("k8s", "good"): "good"}
    with pytest.raises(ValueError):
        k8s.configured({"host": "127.0.0.1", "monitor_ports": "k8s-check=readable"}, strict=True)


def test_validate_rejects_verdicts_that_contradict_counts():
    for status, detail in (("normal", "nodes=2/3; deployments_unavailable=0/4; problem_pods=0; truncated=no"),
                           ("degraded", "nodes=3/3; deployments_unavailable=0/4; problem_pods=0; truncated=no"),
                           ("normal", "nodes=4/3; deployments_unavailable=0/4; problem_pods=0; truncated=no")):
        with pytest.raises(ValueError):
            k8s.validate({"kind": "k8s", "target": "p", "status": status, "value": 3.0, "detail": detail}, "p")


@root_only
def test_channels_warning_alert_and_manual_run(console, certs, profiles):  # noqa: F811
    m = console.m
    m.settings.update(optional_availability_reports=True, optional_policy_inheritance=True,
                      monitor_poll_interval=60, operational_notifications_enabled=True)
    api = Api(certs, [node(), node()], [dep()], [{"status": {"phase": "Pending"}}])
    try:
        profiles("prod", api.port)
        _device(m, "k8s-api", "127.0.0.1", device_type="system", monitor_ports="k8s-check=prod")
        row = next(r for r in monitor.run_device_checks(m, m.inv.get("k8s-api")) if r["kind"] == "k8s")
        assert row["status"] == "degraded", row
    finally:
        api.close()
    item = m.channels.for_device("k8s-api", KIND, "prod")
    assert item["values"]["problem_pods"] == 1 and item["values"]["nodes_ready"] == 2
    assert svc.current(m, "k8s-api", KIND, "prod")["state"] == "up"
    key = "sensor:container.kubernetes_cluster|k8s-api|prod"
    for _ in range(2):
        time.sleep(.02)
        monitor.persist_results(m, m.inv.get("k8s-api"), [result("abnormal", time.time(), target="prod")])
    assert svc.current(m, "k8s-api", KIND, "prod")["state"] == "down" and m.db.active_operational_alert_for_correlation(key)
    time.sleep(.02)
    monitor.persist_results(m, m.inv.get("k8s-api"), [result("normal", time.time(), target="prod")])
    assert not m.db.active_operational_alert_for_correlation(key)


# Shared fixtures for the native PostgreSQL adapter contract test (no API is contacted there).
def setup(m):
    m.settings.update(optional_availability_reports=True, optional_policy_inheritance=True, monitor_poll_interval=60)
    _device(m, "k8s-test", "192.0.2.46", device_type="system", monitor_ports="k8s-check=prod")
    m.db.conn.execute("UPDATE devices SET created=?,updated=? WHERE name='k8s-test'", (time.time() - 3600, time.time() - 3600))
    m.db.conn.commit()
    return m


def result(status, t, target="prod"):
    detail = {"normal": "nodes=3/3; deployments_unavailable=0/5; problem_pods=0; truncated=no",
              "abnormal": "nodes=2/3; deployments_unavailable=1/5; problem_pods=0; truncated=no"}[status]
    return {"kind": "k8s", "target": target, "status": status, "value": 40.0, "detail": detail, "observed_at": t}
