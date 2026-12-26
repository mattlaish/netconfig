"""ADP-17 LDAP/LDAPS root DSE checks against local fake servers; anonymous, no bind."""
import socket
import ssl
import threading
import time

import pytest

from netconfig import ldap_adapter as ldap, monitor
from netconfig import service_channels as svc
from netconfig.ldap_adapter import _children, _int, _octets, _read_tlv, _tlv
from test_adp18_mail_checks import certs, tls_server  # noqa: F401
from test_web_ux import _device, console  # noqa: F401

KIND = "application.ldap_service"


def entry(versions=("3",), contexts=("DC=example,DC=com", "CN=Configuration,DC=example,DC=com"), starttls=True):
    def attr(name, values):
        return _tlv(0x30, _octets(name) + _tlv(0x31, b"".join(_octets(v) for v in values)))
    exts = ["1.2.840.113556.1.4.1781"] + ([ldap.STARTTLS_OID] if starttls else [])
    attrs = attr("supportedLDAPVersion", versions) + attr("namingContexts", contexts) + attr("supportedExtension", exts)
    return _tlv(0x30, _int(1) + _tlv(0x64, _octets("") + _tlv(0x30, attrs)))


def done(code=0):
    return _tlv(0x30, _int(1) + _tlv(0x65, _tlv(0x0A, bytes([code])) + _octets("") + _octets("")))


def serve(reply, *, tls=None, connections=1, split=False):
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(2)
    seen = []

    def run():
        for _ in range(connections - 1):
            first, _ = listener.accept()
            try:
                tls.wrap_socket(first, server_side=True)
            except (OSError, ssl.SSLError):
                pass
            first.close()
        conn, _ = listener.accept()
        try:
            if tls:
                conn = tls.wrap_socket(conn, server_side=True)
            seen.append(conn.recv(4096))
            if split:
                conn.sendall(reply[:7]); time.sleep(.05); conn.sendall(reply[7:])
            else:
                conn.sendall(reply)
            conn.settimeout(1)
            try:
                seen.append(conn.recv(4096))
            except OSError:
                pass
        except (OSError, ssl.SSLError):
            pass
        finally:
            conn.close()
            listener.close()
    threading.Thread(target=run, daemon=True).start()
    return listener.getsockname()[1], seen


def check(proto, port):
    row = ldap.collect({"kind": "ldap", "host": "127.0.0.1", "target": f"{proto}/{port}", "expected": proto})
    if row["status"] not in {"unknown", "unreachable"}:
        ldap.validate(row, proto)
    return row


def test_request_is_an_anonymous_root_dse_search():
    tag, body, _ = _read_tlv(ldap.search_request(), 0)
    message_id, op = _children(body)
    assert tag == 0x30 and op[0] == 0x63                     # SearchRequest, never BindRequest (0x60)
    base, scope, *_rest = _children(op[1])
    assert base == (0x04, b"") and scope == (0x0A, b"\x00")   # root DSE, baseObject
    assert (0x87, b"objectClass") in _children(op[1])        # (objectClass=*)
    assert _children(_read_tlv(ldap.unbind_request(), 0)[1])[1][0] == 0x42


def test_directory_answer_is_recorded_and_unbinds():
    port, seen = serve(entry() + done())
    row = check("ldap", port)
    assert row["status"] == "ok" and row["detail"] == "result=0; versions=3; contexts=2; starttls=yes; tls=n/a"
    time.sleep(.05)
    assert seen[0] == ldap.search_request() and seen[1] == ldap.unbind_request()


def test_split_reply_and_refused_root_dse_still_mean_the_service_answers():
    port, _ = serve(entry(starttls=False) + done(), split=True)
    assert check("ldap", port)["detail"].endswith("starttls=no; tls=n/a")
    port, _ = serve(done(50))                                # insufficientAccessRights, no entry
    row = check("ldap", port)
    assert row["status"] == "ok" and row["detail"].startswith("result=50; versions=; contexts=0")


def test_garbage_and_nothing_listening_are_down():
    port, _ = serve(b"HTTP/1.1 400 Bad Request\r\n\r\n")
    row = check("ldap", port)
    assert row["status"] == "invalid_response" and ldap.availability(row["status"]) == "down"
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    assert check("ldap", port)["status"] == "unreachable"


def test_ldaps_certificate_verified_or_flagged(certs, monkeypatch):  # noqa: F811
    port, _ = serve(entry() + done(), tls=tls_server(certs), connections=2)
    row = check("ldaps", port)
    assert row["status"] == "tls_unverified" and row["detail"].endswith("starttls=n/a; tls=unverified")
    monkeypatch.setenv("SSL_CERT_FILE", str(certs / "ca.pem"))
    port, _ = serve(entry() + done(), tls=tls_server(certs))
    assert check("ldaps", port)["detail"].endswith("tls=verified; rev=not_checked")


def test_configuration_and_validation():
    assert ldap.configured({"host": "dc1", "monitor_ports": "ldap-check=ldap:389 ldap-check=LDAPS:636"}) == {
        ("ldap", "ldap/389"): "ldap", ("ldap", "ldaps/636"): "ldaps"}
    for bad in ("ldap-check=ldapx:389", "ldap-check=ldap:389 ldap-check=ldap:389", "ldap-check=ldap:99999"):
        assert ldap.configured({"host": "dc1", "monitor_ports": bad}) == {}
    with pytest.raises(ValueError):
        ldap.validate({"kind": "ldap", "target": "ldap/389", "status": "ok", "value": 3.0,
                       "detail": "result=0; versions=3; contexts=1; starttls=yes; tls=verified"}, "ldap")


def test_channels_alert_and_recovery(console):
    m = console.m
    m.settings.update(optional_availability_reports=True, optional_policy_inheritance=True,
                      monitor_poll_interval=60, operational_notifications_enabled=True)
    setup(m)
    t = time.time() - 60

    def record(status, at):
        monitor.persist_results(m, m.inv.get("ldap-test"), [result(status, at)])
        return m.channels.for_device("ldap-test", KIND, "ldap/389")
    item = record("ok", t)
    assert item["values"]["naming_contexts"] == 2 and item["values"]["starttls"] is True
    assert svc.current(m, "ldap-test", KIND, "ldap/389")["state"] == "up"
    record("invalid_response", t + 10)
    record("invalid_response", t + 20)
    key = "sensor:application.ldap_service|ldap-test|ldap/389"
    assert svc.current(m, "ldap-test", KIND, "ldap/389")["state"] == "down" and m.db.active_operational_alert_for_correlation(key)
    record("ok", t + 30)
    assert not m.db.active_operational_alert_for_correlation(key)


# Shared fixtures for the native PostgreSQL adapter contract test.
def setup(m):
    m.settings.update(optional_availability_reports=True, optional_policy_inheritance=True, monitor_poll_interval=60)
    _device(m, "ldap-test", "192.0.2.38", device_type="system", monitor_ports="ldap-check=ldap:389")
    m.db.conn.execute("UPDATE devices SET created=?,updated=? WHERE name='ldap-test'", (time.time() - 3600, time.time() - 3600))
    m.db.conn.commit()
    return m


def result(status, t):
    up = status == "ok"
    return {"kind": "ldap", "target": "ldap/389", "status": status, "value": 8.0,
            "detail": ("result=0; versions=3; contexts=2; starttls=yes; tls=n/a" if up
                       else "result=0; versions=; contexts=0; starttls=n/a; tls=n/a"), "observed_at": t}


def test_manual_run_uses_the_worker_process(console):
    m = console.m
    m.settings.update(optional_availability_reports=True, optional_policy_inheritance=True, monitor_poll_interval=60)
    port, _ = serve(entry() + done())
    _device(m, "dc1", "127.0.0.1", device_type="system", monitor_ports=f"ldap-check=ldap:{port}")
    row = next(r for r in monitor.run_device_checks(m, m.inv.get("dc1")) if r["kind"] == "ldap")
    assert row["status"] == "ok", row
    assert svc.current(m, "dc1", KIND, f"ldap/{port}")["state"] == "up"
