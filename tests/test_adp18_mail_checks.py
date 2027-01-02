"""ADP-18 mail service checks against local fake servers; no external network, no mail sent."""
import socket
import ssl
import subprocess
import threading
import time

import pytest

from netconfig import mail_adapter as mail, monitor
from netconfig import service_channels as svc
from test_web_ux import _device, console  # noqa: F401

KIND = "application.mail_service"


def serve(script, *, tls=None, connections=1):
    """Fake server: script is [(expect_prefix_or_None, reply)] per connection; returns port and received lines."""
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(2)
    seen = []

    def run():
        for _ in range(connections - 1):
            first, _ = listener.accept()     # e.g. the failed certificate-verification attempt
            try:
                tls.wrap_socket(first, server_side=True) if tls else None
            except (OSError, ssl.SSLError):
                pass
            first.close()
        conn, _ = listener.accept()
        try:
            if tls:
                conn = tls.wrap_socket(conn, server_side=True)
            buf = b""
            for expect, reply in script:
                if expect is not None:
                    while b"\n" not in buf:
                        chunk = conn.recv(1024)
                        if not chunk:
                            return
                        buf += chunk
                    line, _, buf = buf.partition(b"\n")
                    seen.append(line.decode().strip())
                if reply:
                    conn.sendall(reply.encode())
        except (OSError, ssl.SSLError):
            pass
        finally:
            conn.close()
            listener.close()
    threading.Thread(target=run, daemon=True).start()
    return listener.getsockname()[1], seen


def check(proto, port, host="127.0.0.1"):
    row = mail.collect({"kind": "mail", "host": host, "target": f"{proto}/{port}", "expected": proto})
    if row["status"] not in {"unknown", "unreachable"}:
        mail.validate(row, proto)
    return row


SMTP_OK = [(None, "220 mx.example ESMTP\r\n"), ("EHLO", "250-mx.example\r\n250-STARTTLS\r\n250 SIZE 1000\r\n"),
           ("QUIT", "221 bye\r\n")]


def test_smtp_greeting_starttls_and_never_authenticates():
    port, seen = serve(SMTP_OK)
    row = check("smtp", port)
    assert row["status"] == "ok" and row["detail"] == "starttls=yes; tls=n/a" and row["value"] >= 0
    time.sleep(.05)
    assert seen == ["EHLO netconfig.invalid", "QUIT"]   # no AUTH, MAIL FROM or DATA


@pytest.mark.parametrize("proto,script,status,detail", [
    ("smtp", [(None, "554 no service\r\n")], "rejected", "starttls=n/a; tls=n/a"),
    ("submission", [(None, "220 mx\r\n"), ("EHLO", "250 mx\r\n"), ("QUIT", "221\r\n")], "ok", "starttls=no; tls=n/a"),
    ("imap", [(None, "* OK ready\r\n"), ("a1", "* CAPABILITY IMAP4rev1 STARTTLS\r\na1 OK done\r\n"), ("a2", "* BYE\r\n")],
     "ok", "starttls=yes; tls=n/a"),
    ("imap", [(None, "* BYE shutting down\r\n")], "rejected", "starttls=n/a; tls=n/a"),
    ("pop3", [(None, "+OK ready\r\n"), ("CAPA", "+OK\r\nUSER\r\nSTLS\r\n.\r\n"), ("QUIT", "+OK\r\n")], "ok", "starttls=yes; tls=n/a"),
    ("pop3", [(None, "-ERR busy\r\n")], "rejected", "starttls=n/a; tls=n/a"),
    ("smtp", [(None, "HTTP/1.1 400 Bad Request\r\n")], "invalid_response", "starttls=n/a; tls=n/a"),
])
def test_protocol_semantics(proto, script, status, detail):
    port, _ = serve(script)
    row = check(proto, port)
    assert (row["status"], row["detail"]) == (status, detail)
    assert mail.availability(row["status"]) == ("up" if status == "ok" else "down")


def test_nothing_listening_is_unreachable_not_unknown():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    row = check("smtp", port)
    assert row["status"] == "unreachable" and row["value"] is None and mail.availability("unreachable") == "down"


@pytest.fixture(scope="module")
def certs(tmp_path_factory):
    d = tmp_path_factory.mktemp("mailtls")
    def run(*a):
        return subprocess.run(a, cwd=d, check=True, capture_output=True)
    # RFC 5280 CA and server extensions, as real CAs issue them; Python 3.13 verifies
    # with VERIFY_X509_STRICT and rejects certificates without key identifiers / usage.
    run("openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", "ca.key", "-out", "ca.pem",
        "-days", "2", "-subj", "/CN=Test CA", "-addext", "basicConstraints=critical,CA:TRUE",
        "-addext", "keyUsage=critical,keyCertSign,cRLSign")
    run("openssl", "req", "-newkey", "rsa:2048", "-nodes", "-keyout", "srv.key", "-out", "srv.csr", "-subj", "/CN=127.0.0.1")
    (d / "ext").write_text("subjectAltName=IP:127.0.0.1\nbasicConstraints=CA:FALSE\n"
                           "keyUsage=critical,digitalSignature,keyEncipherment\nextendedKeyUsage=serverAuth\n"
                           "subjectKeyIdentifier=hash\nauthorityKeyIdentifier=keyid,issuer\n")
    run("openssl", "x509", "-req", "-in", "srv.csr", "-CA", "ca.pem", "-CAkey", "ca.key", "-CAcreateserial",
        "-out", "srv.pem", "-days", "2", "-extfile", "ext")
    return d


def tls_server(certs):
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(certs / "srv.pem", certs / "srv.key")
    return ctx


def test_implicit_tls_certificate_verified_or_flagged(certs, monkeypatch):
    script = [(None, "* OK imaps ready\r\n"), ("a2", "* BYE\r\n")]
    # Untrusted CA: the protocol is still checked (on a second connection), the certificate is flagged.
    port, _ = serve(script, tls=tls_server(certs), connections=2)
    row = check("imaps", port)
    assert row["status"] == "tls_unverified" and row["detail"] == "starttls=n/a; tls=unverified"
    assert mail.availability(row["status"]) == "up"
    # Trusted CA and matching address: verified.
    monkeypatch.setenv("SSL_CERT_FILE", str(certs / "ca.pem"))
    port, _ = serve(script, tls=tls_server(certs))
    # The test CA lists no OCSP/CRL address, so revocation is "not checked" (ADP-09).
    assert check("imaps", port)["detail"] == "starttls=n/a; tls=verified; rev=not_checked"


def test_configuration_tokens():
    dev = {"host": "mx.example", "monitor_ports": "tcp/25, mail-check=smtp:25 mail-check=IMAPS:993"}
    assert mail.configured(dev) == {("mail", "smtp/25"): "smtp", ("mail", "imaps/993"): "imaps"}
    for bad in ("mail-check=gopher:70", "mail-check=smtp:0", "mail-check=smtp:25 mail-check=smtp:25",
                " ".join(f"mail-check=smtp:{p}" for p in range(1, 10))):
        assert mail.configured({"host": "mx", "monitor_ports": bad}) == {}
        with pytest.raises(ValueError):
            mail.configured({"host": "mx", "monitor_ports": bad}, strict=True)
    from netconfig.portmon import parse_ports
    assert parse_ports(dev["monitor_ports"]) == [("tcp", 25)]   # tokens are not ports


@pytest.mark.parametrize("row,expected", [
    (dict(status="ok", value=5.0, detail="starttls=yes; tls=verified"), "smtp"),   # TLS on a plain port
    (dict(status="ok", value=5.0, detail="starttls=n/a; tls=unverified"), "smtps"),  # ok but unverified
    (dict(status="ok", value=None, detail="starttls=no; tls=n/a"), "smtp"),
    (dict(status="sent", value=1.0, detail="starttls=no; tls=n/a"), "smtp"),
])
def test_validate_rejects_contradictions(row, expected):
    with pytest.raises(ValueError):
        mail.validate(dict(row, kind="mail", target=f"{expected}/25"), expected)


def test_channels_alert_and_recovery(console):
    m = console.m
    m.settings.update(optional_availability_reports=True, optional_policy_inheritance=True,
                      monitor_poll_interval=60, operational_notifications_enabled=True)
    _device(m, "mx", "192.0.2.25", device_type="system", monitor_ports="mail-check=smtp:25")
    m.db.conn.execute("UPDATE devices SET created=?,updated=? WHERE name='mx'", (time.time() - 3600, time.time() - 3600))
    m.db.conn.commit()
    t = time.time() - 60

    def record(status, value, detail, at):
        monitor.persist_results(m, m.inv.get("mx"), [dict(kind="mail", target="smtp/25", status=status, value=value,
                                                         detail=detail, observed_at=at)])
        return m.channels.for_device("mx", KIND, "smtp/25")
    item = record("ok", 12.0, "starttls=yes; tls=n/a", t)
    assert item["values"]["availability"] == "up" and item["values"]["starttls"] is True
    assert svc.current(m, "mx", KIND, "smtp/25")["state"] == "up"
    record("rejected", 3.0, "starttls=n/a; tls=n/a", t + 10)
    record("rejected", 3.0, "starttls=n/a; tls=n/a", t + 20)
    assert svc.current(m, "mx", KIND, "smtp/25")["state"] == "down"
    assert m.db.active_operational_alert_for_correlation("sensor:application.mail_service|mx|smtp/25")
    record("ok", 9.0, "starttls=yes; tls=n/a", t + 30)
    assert not m.db.active_operational_alert_for_correlation("sensor:application.mail_service|mx|smtp/25")


def test_manual_run_uses_the_worker_process_and_saves_channels(console):
    from netconfig import monitor_schedule
    m = console.m
    m.settings.update(optional_availability_reports=True, optional_policy_inheritance=True, monitor_poll_interval=60)
    port, seen = serve(SMTP_OK)
    _device(m, "mx", "127.0.0.1", device_type="system", monitor_ports=f"mail-check=smtp:{port}")
    jobs = [j for j in monitor_schedule.jobs_for(m.inv.get("mx")) if j["kind"] == "mail"]
    assert [(j["target"], j["expected"]) for j in jobs] == [(f"smtp/{port}", "smtp")]
    rows = monitor.run_device_checks(m, m.inv.get("mx"))
    row = next(r for r in rows if r["kind"] == "mail")
    assert row["status"] == "ok", row
    item = m.channels.for_device("mx", KIND, f"smtp/{port}")
    assert item["values"]["availability"] == "up" and item["values"]["starttls"] is True
    assert svc.current(m, "mx", KIND, f"smtp/{port}")["state"] == "up"


# Shared fixtures for the native PostgreSQL adapter contract test.
def setup(m):
    m.settings.update(optional_availability_reports=True, optional_policy_inheritance=True, monitor_poll_interval=60)
    _device(m, "mail-test", "192.0.2.25", device_type="system", monitor_ports="mail-check=smtp:25")
    m.db.conn.execute("UPDATE devices SET created=?,updated=? WHERE name='mail-test'", (time.time() - 3600, time.time() - 3600))
    m.db.conn.commit()
    return m


def result(status, t):
    up = status == "ok"
    return {"kind": "mail", "target": "smtp/25", "status": status, "value": 12.0 if up else 3.0,
            "detail": "starttls=yes; tls=n/a" if up else "starttls=n/a; tls=n/a", "observed_at": t}
