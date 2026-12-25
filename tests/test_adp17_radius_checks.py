"""ADP-17 RADIUS Status-Server (RFC 5997) against a local fake server; no user credentials."""
import hashlib
import hmac
import json
import os
import socket
import struct
import threading
import time

import pytest

from netconfig import monitor, radius_adapter as radius
from netconfig import service_channels as svc
from test_web_ux import _device, console  # noqa: F401

KIND = "application.radius_service"
SECRET = b"s3cret-fixture"
root_only = pytest.mark.skipif(os.geteuid() != 0, reason="profile rules need root-owned files")


def reply(request, code, secret=SECRET, with_ma=True):
    ident, req_auth = request[1], request[4:20]
    attrs = bytes([radius.MESSAGE_AUTHENTICATOR, 18]) + bytes(16) if with_ma else b""
    length = 20 + len(attrs)
    header = struct.pack("!BBH", code, ident, length)
    if with_ma:
        mac = hmac.new(secret, header + req_auth + attrs, hashlib.md5).digest()
        attrs = attrs[:2] + mac
    auth = hashlib.md5(header + req_auth + attrs + secret).digest()
    return header + auth + attrs


def serve(behaviour):
    """UDP server answering each request with behaviour(request) -> list of datagrams."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("127.0.0.1", 0))
    sock.settimeout(5)
    seen = []

    def run():
        try:
            while True:
                data, addr = sock.recvfrom(4096)
                seen.append(data)
                for out in behaviour(data):
                    sock.sendto(out, addr)
        except OSError:
            pass
    threading.Thread(target=run, daemon=True).start()
    return sock, seen


@pytest.fixture
def profiles(tmp_path, monkeypatch):
    base = tmp_path / "radius.d"
    base.mkdir()
    os.chmod(base, 0o755)
    monkeypatch.setenv("NETCONFIG_RADIUS_DIR", str(base))

    def add(name, port, mode=0o640, **extra):
        path = base / f"{name}.json"
        path.write_text(json.dumps({"secret": SECRET.decode(), "port": port, **extra}))
        os.chmod(path, mode)
        return path
    return add


def run(name="aaa"):
    row = radius.collect({"kind": "radius", "target": name, "host": "127.0.0.1"})
    radius.validate(row, name)
    return row


def test_request_is_status_server_with_valid_message_authenticator_and_no_user_data():
    packet = radius.status_server(SECRET, 7, bytes(range(16)))
    code, ident, length = struct.unpack("!BBH", packet[:4])
    assert (code, ident, length) == (12, 7, len(packet))
    attrs = {kind: value for _, kind, value in radius._attributes(packet)}
    assert attrs[radius.NAS_IDENTIFIER] == b"netconfig" and 1 not in attrs and 2 not in attrs   # no User-Name / Password
    zeroed = packet[:-16] + bytes(16)
    assert hmac.new(SECRET, zeroed, hashlib.md5).digest() == attrs[radius.MESSAGE_AUTHENTICATOR]


@root_only
@pytest.mark.parametrize("kind,code", [("auth", 2), ("acct", 5)])
def test_authenticated_reply_is_ok(profiles, kind, code):
    sock, seen = serve(lambda req: [reply(req, code)])
    try:
        profiles("aaa", sock.getsockname()[1], type=kind)
        row = run()
        assert row["status"] == "ok" and row["detail"] == f"type={kind}; code={code}"
    finally:
        sock.close()


@root_only
def test_spoofed_reply_is_ignored_until_the_real_one(profiles):
    sock, _ = serve(lambda req: [reply(req, 2, secret=b"attacker"), reply(req, 2)])
    try:
        profiles("aaa", sock.getsockname()[1])
        assert run()["status"] == "ok"
    finally:
        sock.close()


@root_only
def test_wrong_secret_is_never_healthy_and_reject_is_down(profiles, monkeypatch):
    monkeypatch.setattr(radius, "WAIT", 0.2)
    sock, seen = serve(lambda req: [reply(req, 2, secret=b"other-secret")])
    try:
        profiles("aaa", sock.getsockname()[1])
        row = run()
        assert (row["status"], row["detail"]) == ("unknown", "REPLY_NOT_AUTHENTIC") and len(seen) == radius.TRIES
    finally:
        sock.close()
    sock, _ = serve(lambda req: [reply(req, 3)])   # Access-Reject
    try:
        profiles("aaa", sock.getsockname()[1])
        row = run()
        assert row["status"] == "unexpected_reply" and radius.availability(row["status"]) == "down"
    finally:
        sock.close()


@root_only
def test_silence_and_nothing_listening_are_unreachable(profiles, monkeypatch):
    monkeypatch.setattr(radius, "WAIT", 0.2)
    sock, seen = serve(lambda req: [])
    try:
        profiles("aaa", sock.getsockname()[1])
        assert run()["detail"] == "NO_REPLY" and len(seen) == radius.TRIES
    finally:
        sock.close()
    free = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); free.bind(("127.0.0.1", 0)); port = free.getsockname()[1]; free.close()
    profiles("aaa", port)
    assert run()["status"] == "unreachable"


@root_only
def test_profile_rules(profiles, tmp_path):
    profiles("good", 1812)
    assert radius.load_profile("good") == {"secret": SECRET, "port": 1812, "type": "auth"}
    profiles("readable", 1812, mode=0o644)
    profiles("extra", 1812, user="bob")
    profiles("badtype", 1812, type="coa")
    os.symlink(tmp_path / "radius.d" / "good.json", tmp_path / "radius.d" / "link.json")
    for name in ("readable", "extra", "badtype", "link", "missing", "../good"):
        with pytest.raises(ValueError):
            radius.load_profile(name)
        assert radius.collect({"kind": "radius", "target": name, "host": "127.0.0.1"})["detail"] == "PROFILE_UNAVAILABLE"
    with pytest.raises(ValueError):
        radius.configured({"host": "h", "monitor_ports": "radius-check=readable"}, strict=True)


@root_only
def test_channels_alert_and_manual_run(console, profiles):
    m = console.m
    m.settings.update(optional_availability_reports=True, optional_policy_inheritance=True,
                      monitor_poll_interval=60, operational_notifications_enabled=True)
    sock, _ = serve(lambda req: [reply(req, 2)])
    try:
        profiles("aaa", sock.getsockname()[1])
        _device(m, "aaa1", "127.0.0.1", device_type="system", monitor_ports="radius-check=aaa")
        row = next(r for r in monitor.run_device_checks(m, m.inv.get("aaa1")) if r["kind"] == "radius")
        assert row["status"] == "ok", row
    finally:
        sock.close()
    assert svc.current(m, "aaa1", KIND, "aaa")["state"] == "up"
    key = "sensor:application.radius_service|aaa1|aaa"
    for _ in range(2):
        time.sleep(.02)
        monitor.persist_results(m, m.inv.get("aaa1"), [result("unreachable", time.time(), target="aaa")])
    assert svc.current(m, "aaa1", KIND, "aaa")["state"] == "down" and m.db.active_operational_alert_for_correlation(key)
    time.sleep(.02)
    monitor.persist_results(m, m.inv.get("aaa1"), [result("ok", time.time(), target="aaa")])
    assert not m.db.active_operational_alert_for_correlation(key)


# Shared fixtures for the native PostgreSQL adapter contract test.
def setup(m):
    m.settings.update(optional_availability_reports=True, optional_policy_inheritance=True, monitor_poll_interval=60)
    _device(m, "radius-test", "192.0.2.47", device_type="system", monitor_ports="radius-check=aaa")
    m.db.conn.execute("UPDATE devices SET created=?,updated=? WHERE name='radius-test'", (time.time() - 3600, time.time() - 3600))
    m.db.conn.commit()
    return m


def result(status, t, target="aaa"):
    if status == "ok":
        return {"kind": "radius", "target": target, "status": "ok", "value": 2.0, "detail": "type=auth; code=2", "observed_at": t}
    return {"kind": "radius", "target": target, "status": status, "value": None, "detail": "NO_REPLY", "observed_at": t}
