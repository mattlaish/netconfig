"""OPS-08: syslog/CEF forwarding of audit events and alerts to an existing SIEM."""
import shutil
import socket
import ssl
import subprocess
import threading
import time

import pytest

from netconfig import siem_forward as sf
from test_web_ux import console  # noqa: F401


class TcpCollector:
    """Octet-counted (RFC 6587) TCP or TLS syslog listener."""

    def __init__(self, tls_ctx=None):
        self.sock = socket.socket()
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(5)
        self.port = self.sock.getsockname()[1]
        self.messages, self.tls_ctx = [], tls_ctx
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def run(self):
        while True:
            try:
                conn, _ = self.sock.accept()
            except OSError:
                return
            try:
                if self.tls_ctx:
                    conn = self.tls_ctx.wrap_socket(conn, server_side=True)
                data = b""
                while True:
                    try:
                        chunk = conn.recv(65536)
                    except (OSError, ssl.SSLError):
                        break               # keep what arrived before an abrupt close
                    if not chunk:
                        break
                    data += chunk
                while data:
                    size, _, rest = data.partition(b" ")
                    self.messages.append(rest[:int(size)].decode())
                    data = rest[int(size):]
            except (OSError, ssl.SSLError, ValueError):
                pass
            finally:
                conn.close()

    def wait(self, count, timeout=3):
        end = time.time() + timeout
        while len(self.messages) < count and time.time() < end:
            time.sleep(0.02)
        return self.messages

    def close(self):
        try:
            self.sock.shutdown(socket.SHUT_RDWR)      # wakes the blocked accept() so the port really closes
        except OSError:
            pass
        self.sock.close()
        self.thread.join(2)


def enable(m, **kw):
    cfg = dict(enabled=True, host="127.0.0.1", port=514, transport="tcp", format="rfc5424",
               sources=["alerts", "audit"], ca_file="")
    cfg.update(kw)
    m.settings[sf.SETTING] = cfg
    sf.start_positions(m, cfg["sources"])


def test_formats_escape_and_validate():
    audit = {"id": 7, "ts": 1798300000.25, "actor": 'ad"min', "action": "device_save", "target": "sw]1",
             "detail": "line1\nline2 = x | y"}
    msg = sf.format_message(sf.event("audit", audit), "rfc5424", "nc1").decode()
    assert msg.startswith("<165>1 2026-12-") and " nc1 netconfig - AUDIT [netconfig@32473 " in msg
    assert 'actor="ad\\"min"' in msg and 'target="sw\\]1"' in msg and msg.endswith("line1 line2 = x | y")
    alert = {"id": 3, "first_ts": 1798300000.0, "severity": "CRITICAL", "device": "core", "event_type": "DEVICE_DOWN",
             "state": "OPEN", "event_count": 2, "message": "down"}
    cef = sf.format_message(sf.event("alerts", alert), "cef", "nc1").decode()
    assert cef.startswith("<162>1 ") and "CEF:0|NetConfig|NetConfig|2.0|alert:DEVICE_DOWN|DEVICE_DOWN|10|" in cef
    assert "dvchost=core" in cef and "cnt=2" in cef and "msg=down" in cef
    cef = sf.format_message(sf.event("audit", audit), "cef", "nc1").decode()
    assert "msg=line1 line2 \\= x | y" in cef and "suser=ad\"min" in cef
    assert len(sf.format_message(sf.event("audit", dict(audit, detail="x" * 5000)), "rfc5424", "h")) <= sf.MAX_MESSAGE
    base = {"host": "siem.example.net", "port": "6514", "transport": "tls", "format": "cef", "sources": ["audit"]}
    assert sf.validate(dict(base, enabled="1"))["port"] == 6514
    for bad, match in ((dict(host="bad host"), "host"), (dict(port="0"), "Port"), (dict(transport="http"), "transport"),
                       (dict(sources=[]), "source"), (dict(transport="udp", ca_file="/x.pem"), "CA file")):
        with pytest.raises(ValueError, match=match):
            sf.validate(dict(base, **bad))


def test_tcp_forwarding_resumes_and_resends_after_failure(console):  # noqa: F811
    m = console.m
    m.db.audit("before", "old_event", "", "not forwarded")
    collector = TcpCollector()
    try:
        enable(m, port=collector.port)
        assert sf.tick(m, hostname="nc1") == {"alerts": 0, "audit": 0}
        m.db.audit("alice", "device_save", "sw1", "saved")
        m.db.audit("bob", "device_delete", "sw2", "deleted")
        assert sf.tick(m, hostname="nc1")["audit"] == 2
        got = collector.wait(2)
        assert len(got) == 2 and 'action="device_save"' in got[0] and 'action="device_delete"' in got[1]
        assert not any("old_event" in g for g in got)
        st = {s["source"]: s for s in sf.status(m)}
        assert st["audit"]["pending"] == 0 and st["audit"]["sent_count"] == 2 and not st["audit"]["last_error"]
    finally:
        collector.close()
    # Collector down: nothing is marked sent; the batch is resent when it is back.
    m.db.audit("carol", "vault_unlock", "", "")
    m.settings[sf.SETTING]["port"] = collector.port
    assert sf.tick(m, hostname="nc1")["audit"] == 0
    st = {s["source"]: s for s in sf.status(m)}
    assert st["audit"]["pending"] >= 1 and "Error" in st["audit"]["last_error"]
    again = TcpCollector()
    try:
        m.settings[sf.SETTING]["port"] = again.port
        assert sf.tick(m, hostname="nc1")["audit"] >= 1
        assert any('action="vault_unlock"' in g for g in again.wait(1))
        assert {s["source"]: s for s in sf.status(m)}["audit"]["pending"] == 0
    finally:
        again.close()
    m.settings[sf.SETTING]["enabled"] = False
    m.db.audit("dave", "x", "", "")
    assert sf.tick(m) == {}


def test_udp_and_tls(console, tmp_path):  # noqa: F811
    m = console.m
    udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp.bind(("127.0.0.1", 0))
    udp.settimeout(2)
    try:
        enable(m, transport="udp", port=udp.getsockname()[1], format="cef", sources=["audit"])
        m.db.audit("alice", "settings_save", "", "")
        assert sf.tick(m, hostname="nc1")["audit"] >= 1
        assert "CEF:0|NetConfig|NetConfig|2.0|audit:settings_save" in udp.recv(4096).decode()
    finally:
        udp.close()
    if not shutil.which("openssl"):
        pytest.skip("openssl not available")
    cert, key = tmp_path / "c.pem", tmp_path / "k.pem"
    subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", str(key), "-out", str(cert),
                    "-days", "1", "-subj", "/CN=localhost", "-addext", "subjectAltName=DNS:localhost"],
                   check=True, capture_output=True)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(str(cert), str(key))
    collector = TcpCollector(tls_ctx=ctx)
    try:
        enable(m, transport="tls", host="localhost", port=collector.port, sources=["audit"], ca_file="")
        m.db.audit("bob", "tls_event", "", "")
        assert sf.tick(m, hostname="nc1")["audit"] == 0          # self-signed: not trusted by default
        assert "SSL" in {s["source"]: s for s in sf.status(m)}["audit"]["last_error"]
        m.settings[sf.SETTING]["ca_file"] = str(cert)
        assert sf.tick(m, hostname="nc1")["audit"] >= 1
        assert any('action="tls_event"' in g for g in collector.wait(1))
    finally:
        collector.close()


def test_page_save_test_and_permissions(console):  # noqa: F811
    m = console.m
    collector = TcpCollector()
    try:
        admin, oper = console.session("admin"), console.session("operator")
        assert console.request("GET", "/siem-forwarding", token=oper)[0] == 403
        form = {"csrf": "ux-csrf", "action": "save", "enabled": "1", "host": "127.0.0.1", "port": str(collector.port),
                "transport": "tcp", "format": "rfc5424", "sources": "audit"}
        assert console.request("POST", "/siem-forwarding", form, token=oper)[0] == 403
        code, _, body = console.request("POST", "/siem-forwarding", form, token=admin)
        assert code == 200 and "SIEM forwarding enabled" in body and sf.config(m.settings)["sources"] == ["audit"]
        code, _, body = console.request("POST", "/siem-forwarding", {"csrf": "ux-csrf", "action": "test"}, token=admin)
        assert code == 200 and "Test message sent" in body
        assert any("forwarding test message" in g for g in collector.wait(1))
        code, _, body = console.request("POST", "/siem-forwarding", dict(form, port="70000"), token=admin)
        assert code == 400 and "Port must be" in body
        code, _, body = console.request("GET", "/siem-forwarding", token=admin)
        assert "Delivery status" in body and "Forwarding is <b>on</b>" in body
        actions = [r["action"] for r in m.db.conn.execute("SELECT action FROM audit WHERE action LIKE 'siem_forward_%' ORDER BY id")]
        assert actions == ["siem_forward_save", "siem_forward_test"]
    finally:
        collector.close()
