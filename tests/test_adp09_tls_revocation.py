"""ADP-09: chain diagnosis and verified OCSP/CRL revocation for HTTPS checks.

A real local PKI (root -> intermediate -> leaf), a real TLS server, and a real
OCSP responder / CRL endpoint. The openssl command does the verification.
"""
import datetime as dt
import http.server
import shutil
import socket
import ssl
import threading
import time

import pytest

x509 = pytest.importorskip("cryptography.x509")
from cryptography.hazmat.primitives import hashes, serialization  # noqa: E402
from cryptography.hazmat.primitives.asymmetric import ec  # noqa: E402
from cryptography.x509 import ocsp  # noqa: E402
from cryptography.x509.oid import AuthorityInformationAccessOID, ExtendedKeyUsageOID, NameOID  # noqa: E402

from netconfig import appmon, monitor, monitor_worker, service_channels, tls_revocation  # noqa: E402
from test_monitor_resilience import m  # noqa: E402,F401
from test_web_ux import _device  # noqa: E402

pytestmark = pytest.mark.skipif(not shutil.which("openssl"), reason="openssl command required")
NOW = dt.datetime.now(dt.timezone.utc)


def _key():
    return ec.generate_private_key(ec.SECP256R1())


def _name(cn):
    return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, cn)])


def _cert(subject, key, issuer, ikey, ca, exts=()):
    b = (x509.CertificateBuilder().subject_name(_name(subject)).issuer_name(_name(issuer))
         .public_key(key.public_key()).serial_number(x509.random_serial_number())
         .not_valid_before(NOW - dt.timedelta(days=1)).not_valid_after(NOW + dt.timedelta(days=90))
         .add_extension(x509.BasicConstraints(ca=ca, path_length=None), True)
         # RFC 5280 identifiers and key usage, as real CAs issue them; Python 3.13
         # verifies with VERIFY_X509_STRICT and rejects certificates without them.
         .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), False)
         .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ikey.public_key()), False)
         .add_extension(x509.KeyUsage(digital_signature=True, content_commitment=False, key_encipherment=False,
                                      data_encipherment=False, key_agreement=False, key_cert_sign=ca,
                                      crl_sign=ca, encipher_only=False, decipher_only=False), True))
    for ext in exts:
        b = b.add_extension(ext, False)
    return b.sign(ikey, hashes.SHA256())


def _pem(c):
    return c.public_bytes(serialization.Encoding.PEM)


class PKI:
    def __init__(self, tmp, ocsp_url=True, crl_url=True):
        self.requests = {"ocsp": 0, "crl": 0}
        self.revoked = False
        self.stale = False
        self.hang = False
        self.crl_body = None
        self.ocsp_down = False
        self._serve()
        self.rk, self.ik, self.lk = _key(), _key(), _key()
        self.root = _cert("Test Root", self.rk, "Test Root", self.rk, True)
        self.inter = _cert("Test Inter", self.ik, "Test Root", self.rk, True)
        exts = [x509.SubjectAlternativeName([x509.DNSName("localhost")])]
        if ocsp_url:
            exts.append(x509.AuthorityInformationAccess([x509.AccessDescription(
                AuthorityInformationAccessOID.OCSP, x509.UniformResourceIdentifier(f"http://127.0.0.1:{self.port}/ocsp"))]))
        if crl_url:
            exts.append(x509.CRLDistributionPoints([x509.DistributionPoint(
                [x509.UniformResourceIdentifier(f"http://127.0.0.1:{self.port}/crl")], None, None, None)]))
        self.leaf = _cert("localhost", self.lk, "Test Inter", self.ik, False, exts)
        self.signer = (self.inter, self.ik)
        self.tmp = tmp
        (tmp / "root.pem").write_bytes(_pem(self.root))

    def ocsp_der(self, body):
        ocsp.load_der_ocsp_request(body)
        status = ocsp.OCSPCertStatus.REVOKED if self.revoked else ocsp.OCSPCertStatus.GOOD
        nxt = NOW - dt.timedelta(minutes=30) if self.stale else NOW + dt.timedelta(hours=6)
        b = (ocsp.OCSPResponseBuilder().add_response(
            cert=self.leaf, issuer=self.inter, algorithm=hashes.SHA1(), cert_status=status,
            this_update=NOW - dt.timedelta(hours=1), next_update=nxt,
            revocation_time=NOW - dt.timedelta(hours=2) if self.revoked else None, revocation_reason=None)
            .responder_id(ocsp.OCSPResponderEncoding.HASH, self.signer[0]))
        if self.signer[0] is not self.inter:
            b = b.certificates([self.signer[0]])
        return b.sign(self.signer[1], hashes.SHA256()).public_bytes(serialization.Encoding.DER)

    def crl_der(self):
        if self.crl_body is not None:
            return self.crl_body
        b = (x509.CertificateRevocationListBuilder().issuer_name(_name("Test Inter"))
             .last_update(NOW - dt.timedelta(hours=1)).next_update(NOW + dt.timedelta(days=1)))
        if self.revoked:
            b = b.add_revoked_certificate(x509.RevokedCertificateBuilder().serial_number(
                self.leaf.serial_number).revocation_date(NOW - dt.timedelta(hours=2)).build())
        return b.sign(self.ik, hashes.SHA256()).public_bytes(serialization.Encoding.DER)

    def _serve(self):
        pki = self

        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _send(self, out, ctype):
                self.send_response(200)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(out)))
                self.end_headers()
                self.wfile.write(out)

            def do_POST(self):
                pki.requests["ocsp"] += 1
                body = self.rfile.read(int(self.headers["Content-Length"]))
                if pki.hang:
                    time.sleep(8)
                if pki.ocsp_down:
                    self.send_response(503)
                    self.end_headers()
                    return
                self._send(pki.ocsp_der(body), "application/ocsp-response")

            def do_GET(self):
                pki.requests["crl"] += 1
                self._send(pki.crl_der(), "application/pkix-crl")
        self.http = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.http.daemon_threads = True
        self.port = self.http.server_address[1]
        threading.Thread(target=self.http.serve_forever, daemon=True).start()

    def tls_server(self, chain=None, leaf=None, key=None):
        chain = [self.leaf, self.inter] if chain is None else chain
        cert_file = self.tmp / f"chain-{id(chain)}.pem"
        cert_file.write_bytes(b"".join(_pem(c) for c in chain))
        key_file = self.tmp / f"key-{id(chain)}.pem"
        key_file.write_bytes((key or self.lk).private_bytes(
            serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(cert_file, key_file)
        sock = socket.socket()
        sock.bind(("127.0.0.1", 0))
        sock.listen(16)
        sock.settimeout(0.2)
        stop = threading.Event()

        def loop():
            while not stop.is_set():
                try:
                    conn, _ = sock.accept()
                except OSError:
                    continue
                try:
                    with ctx.wrap_socket(conn, server_side=True) as tls:
                        tls.settimeout(1)
                        try:
                            tls.recv(1)
                        except OSError:
                            pass
                except (OSError, ssl.SSLError):
                    pass
        threading.Thread(target=loop, daemon=True).start()
        self._stops = getattr(self, "_stops", []) + [(stop, sock)]
        return sock.getsockname()[1]

    def close(self):
        for stop, sock in getattr(self, "_stops", []):
            stop.set()
            sock.close()
        self.http.shutdown()


@pytest.fixture
def pki(tmp_path, monkeypatch):
    p = PKI(tmp_path)
    monkeypatch.setenv("SSL_CERT_FILE", str(tmp_path / "root.pem"))
    monkeypatch.setenv("SSL_CERT_DIR", str(tmp_path / "no-dir"))
    monkeypatch.setenv("NETCONFIG_HOME", str(tmp_path / "home"))
    monkeypatch.delenv(tls_revocation.ENV_DISABLE, raising=False)
    monkeypatch.delenv("http_proxy", raising=False)
    monkeypatch.delenv("HTTP_PROXY", raising=False)
    yield p
    p.close()


def tls_check(port, revocation=True):
    return appmon.check_tls("localhost", port, timeout=3, revocation=revocation)


def test_good_ocsp_answer_is_reported_and_cached(pki):
    port = pki.tls_server()
    tls = tls_check(port)
    assert tls["valid"] is True and tls["chain_presented"] == 2 and tls["chain_verified"] == 3
    rev = tls["revocation"]
    assert rev["status"] == "good" and rev["method"] == "ocsp" and rev["next_update"] > time.time()
    assert pki.requests == {"ocsp": 1, "crl": 0}
    again = tls_check(port)
    assert again["revocation"]["status"] == "good" and again["revocation"].get("cached") is True
    assert pki.requests["ocsp"] == 1
    files = list((pki.tmp / "home" / "cache" / "tls-revocation").iterdir())
    assert len(files) == 1 and (files[0].stat().st_mode & 0o777) == 0o600


def test_revoked_by_ocsp_makes_the_certificate_invalid(pki):
    pki.revoked = True
    tls = tls_check(pki.tls_server())
    assert tls["valid"] is False and tls["reason_code"] == "TLS_CERT_REVOKED"
    assert tls["revocation"]["status"] == "revoked" and tls["revocation"]["method"] == "ocsp"
    assert "revoked" in monitor.endpoint_detail({"tls": tls}, tls=True)


@pytest.mark.parametrize("attack", ["rogue_signer", "delegate_without_eku", "stale"])
def test_unverified_ocsp_answer_is_unknown_never_good_or_revoked(pki, attack):
    if attack == "rogue_signer":
        rk = _key()
        pki.signer = (_cert("Test Inter", rk, "Test Inter", rk, True), rk)
    elif attack == "delegate_without_eku":
        dk = _key()
        pki.signer = (_cert("Responder", dk, "Test Inter", pki.ik, False), dk)
    else:
        pki.stale = True
    pki.revoked = attack != "stale"
    pki.crl_body = b"not a crl"
    tls = tls_check(pki.tls_server())
    assert tls["valid"] is True
    assert tls["revocation"]["status"] == "unknown"
    assert tls["revocation"]["code"] == "REVOCATION_UNVERIFIED"


def test_delegated_responder_with_ocsp_signing_is_accepted(pki):
    dk = _key()
    pki.signer = (_cert("Responder", dk, "Test Inter", pki.ik, False,
                        [x509.ExtendedKeyUsage([ExtendedKeyUsageOID.OCSP_SIGNING])]), dk)
    pki.revoked = True
    tls = tls_check(pki.tls_server())
    assert tls["reason_code"] == "TLS_CERT_REVOKED"


def test_crl_is_used_when_ocsp_fails(pki):
    pki.ocsp_down = True
    port = pki.tls_server()
    rev = tls_check(port)["revocation"]
    assert rev["status"] == "good" and rev["method"] == "crl"
    assert pki.requests == {"ocsp": 1, "crl": 1}


def test_crl_revocation_and_crl_signature(pki, tmp_path):
    pki.ocsp_down = True
    pki.revoked = True
    tls = tls_check(pki.tls_server())
    assert tls["reason_code"] == "TLS_CERT_REVOKED" and tls["revocation"]["method"] == "crl"
    # A CRL listing the leaf but signed by another key is not believed.
    shutil.rmtree(tmp_path / "home")
    rk = _key()
    pki.crl_body = (x509.CertificateRevocationListBuilder().issuer_name(_name("Test Inter"))
                    .last_update(NOW).next_update(NOW + dt.timedelta(days=1))
                    .add_revoked_certificate(x509.RevokedCertificateBuilder().serial_number(
                        pki.leaf.serial_number).revocation_date(NOW).build())
                    .sign(rk, hashes.SHA256()).public_bytes(serialization.Encoding.DER))
    tls = tls_check(pki.tls_server())
    assert tls["valid"] is True and tls["revocation"]["code"] == "REVOCATION_UNVERIFIED"


def test_oversized_crl_is_refused(pki, monkeypatch):
    pki.ocsp_down = True
    monkeypatch.setattr(tls_revocation, "MAX_CRL_BYTES", 64)
    rev = tls_check(pki.tls_server())["revocation"]
    assert rev["status"] == "unknown" and rev["code"] == "REVOCATION_CRL_TOO_LARGE"


def test_failure_is_cached_briefly_and_never_as_good(pki):
    pki.ocsp_down = True
    pki.crl_body = b"garbage"
    port = pki.tls_server()
    assert tls_check(port)["revocation"]["status"] == "unknown"
    second = tls_check(port)["revocation"]
    assert second["status"] == "unknown" and second.get("cached")
    assert pki.requests == {"ocsp": 1, "crl": 1}
    # The failure entry expires after the short failure window.
    entry = next((pki.tmp / "home" / "cache" / "tls-revocation").iterdir())
    import json
    expires = json.loads(entry.read_text())["expires"]
    assert expires <= time.time() + tls_revocation.FAIL_TTL + 1


def test_tampered_cache_is_ignored(pki):
    port = pki.tls_server()
    tls_check(port)
    base = pki.tmp / "home" / "cache" / "tls-revocation"
    path = next(base.iterdir())
    path.write_text('{"status":"good","code":"REVOCATION_GOOD_OCSP","method":"ocsp","expires":%d}'
                    % (time.time() + 400 * 86400))
    pki.revoked = True
    assert tls_check(port)["reason_code"] == "TLS_CERT_REVOKED"


def test_no_location_and_disabled_are_not_checked(pki, monkeypatch, tmp_path):
    (tmp_path / "b").mkdir()
    bare = PKI(tmp_path / "b", ocsp_url=False, crl_url=False)
    monkeypatch.setenv("SSL_CERT_FILE", str(tmp_path / "b" / "root.pem"))
    try:
        rev = tls_check(bare.tls_server())["revocation"]
        assert rev["status"] == "not_checked" and rev["code"] == "REVOCATION_NO_LOCATION"
    finally:
        bare.close()
    monkeypatch.setenv("SSL_CERT_FILE", str(pki.tmp / "root.pem"))
    monkeypatch.setenv(tls_revocation.ENV_DISABLE, "off")
    rev = tls_check(pki.tls_server())["revocation"]
    assert rev["code"] == "REVOCATION_DISABLED" and pki.requests == {"ocsp": 0, "crl": 0}


def test_hung_responder_stays_inside_the_budget(pki, monkeypatch):
    pki.hang = True
    pki.crl_body = b"garbage"
    monkeypatch.setattr(tls_revocation, "BUDGET", 3.0)
    port = pki.tls_server()
    started = time.monotonic()
    rev = tls_check(port)["revocation"]
    assert time.monotonic() - started < 7
    assert rev["status"] == "unknown"


def test_without_revocation_flag_nothing_is_contacted(pki):
    tls = tls_check(pki.tls_server(), revocation=False)
    assert tls["valid"] is True and "revocation" not in tls and pki.requests == {"ocsp": 0, "crl": 0}


def test_missing_intermediate_untrusted_root_and_self_signed(pki, monkeypatch, tmp_path):
    leaf_only = tls_check(pki.tls_server(chain=[pki.leaf]))
    assert leaf_only["valid"] is False and leaf_only["reason_code"] == "TLS_CHAIN_INCOMPLETE"
    assert leaf_only["chain_presented"] == 1
    other = tmp_path / "other-root.pem"
    k = _key()
    other.write_bytes(_pem(_cert("Other Root", k, "Other Root", k, True)))
    monkeypatch.setenv("SSL_CERT_FILE", str(other))
    full = tls_check(pki.tls_server())
    assert full["reason_code"] == "TLS_UNTRUSTED_ROOT"
    with_root = tls_check(pki.tls_server(chain=[pki.leaf, pki.inter, pki.root]))
    assert with_root["reason_code"] == "TLS_UNTRUSTED_ROOT"
    sk = _key()
    own = _cert("localhost", sk, "localhost", sk, False, [x509.SubjectAlternativeName([x509.DNSName("localhost")])])
    assert tls_check(pki.tls_server(chain=[own], key=sk))["reason_code"] == "TLS_SELF_SIGNED"
    assert pki.requests == {"ocsp": 0, "crl": 0}


def test_central_worker_checks_revocation_and_site_jobs_do_not(monkeypatch):
    seen = []
    monkeypatch.setattr(appmon, "check_http", lambda *a, **k: seen.append(k.get("revocation")) or
                        {"status": 200, "ms": 3, "ok": True, "tls": {"valid": True, "expires_days": 30}})
    job = {"kind": "http", "target": "https://app.example/", "expected": 200, "timeout": 1}
    monitor_worker.collect(job, central_local=True)
    monitor_worker._collect(job)
    assert seen == [True, False]


def test_revoked_certificate_raises_the_channel_and_alert(m, monkeypatch):  # noqa: F811
    target = "https://app.example/health"
    _device(m, "app", "192.0.2.1", device_type="application", monitor_urls=target + " 200")
    dev = m.inv.get("app")
    tls = {"valid": True, "expires_days": 40,
           "revocation": {"status": "good", "code": "REVOCATION_GOOD_OCSP", "method": "ocsp",
                          "detail": tls_revocation.DETAILS["REVOCATION_GOOD_OCSP"]}}
    monkeypatch.setattr(appmon, "check_http", lambda *a, **k: {"status": 200, "ms": 4, "ok": True, "tls": tls})
    job = {"kind": "http", "target": target, "expected": 200, "timeout": 1}
    monitor.persist_results(m, dev, monitor_worker.collect(job, central_local=True))
    raw = m.db.latest_monitor_results("app", [("tls", target)])["tls", target]
    assert raw["status"] == "valid" and raw["detail"] == "Revocation: good (OCSP)."
    assert service_channels.current(m, "app", "application.tls_valid", target)["state"] == "up"
    tls.clear()
    tls.update(valid=False, reason_code="TLS_CERT_REVOKED", error="certificate revoked",
               revocation={"status": "revoked", "code": "REVOCATION_REVOKED_OCSP", "method": "ocsp",
                           "detail": tls_revocation.DETAILS["REVOCATION_REVOKED_OCSP"]})
    monitor.persist_results(m, dev, monitor_worker.collect(job, central_local=True))
    raw = m.db.latest_monitor_results("app", [("tls", target)])["tls", target]
    assert raw["status"] == "invalid" and raw["reason_code"] == "TLS_CERT_REVOKED"
    assert service_channels.current(m, "app", "application.tls_valid", target)["state"] == "down"
    assert any(a["state"] == "OPEN" for a in m.alert_lifecycle.list())


def test_unknown_revocation_does_not_fail_the_certificate(monkeypatch):
    tls = {"valid": True, "expires_days": 10,
           "revocation": {"status": "unknown", "code": "REVOCATION_UNREACHABLE", "method": "",
                          "detail": tls_revocation.DETAILS["REVOCATION_UNREACHABLE"]}}
    monkeypatch.setattr(appmon, "check_http", lambda *a, **k: {"status": 200, "ms": 4, "ok": True, "tls": tls})
    job = {"kind": "http", "target": "https://app.example/", "expected": 200, "timeout": 1}
    rows = monitor_worker.collect(job, central_local=True)
    assert rows[1]["status"] == "valid" and rows[1]["value"] == 10
    assert rows[1]["detail"] == tls_revocation.DETAILS["REVOCATION_UNREACHABLE"]
    legacy = monitor_worker.collect(job)
    assert legacy[1]["detail"] == rows[1]["detail"]


def test_only_plain_http_ca_addresses_are_used():
    assert tls_revocation._urls(["https://x/ocsp", "ldap://x", "http://a/1", "http://a/1",
                                 "http://b/ x", "http://c/2", "http://d/3"]) == ["http://a/1", "http://c/2"]
