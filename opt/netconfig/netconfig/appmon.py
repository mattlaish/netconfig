"""Zero-dependency HTTP(S) / REST API + TLS status checks for 'application' devices.

For each configured endpoint we do an HTTP GET (status code + latency) and, for
HTTPS URLs, a TLS check reporting certificate validity and days-to-expiry.

Only the Python standard library is used (urllib + ssl + socket).
"""
import re
import socket
import ssl
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse


def _name(seq):
    try:
        d = {}
        for rdn in seq or ():
            for k, v in rdn:
                d[k] = v
        return d.get("commonName") or d.get("organizationName") or ""
    except Exception:
        return ""


def _collection_reason(exc):
    """Classify by exception type, never by remote or exception text."""
    from .monitor_diagnostics import exception_code
    if isinstance(exc, urllib.error.URLError):
        exc = exc.reason
    if isinstance(exc, ConnectionRefusedError):
        return "CONNECTION_REFUSED"
    return exception_code(exc)


def check_tls(host, port=443, timeout=5.0, revocation=False):
    """TLS handshake with verification. Reports validity, days-to-expiry, issuer.

    With ``revocation`` the verified leaf is also checked by OCSP/CRL
    (``tls_revocation``); a verified revocation makes the certificate invalid.
    A trust-path failure is refined with the chain the server presented.
    """
    from . import tls_revocation
    out = {"checked": True, "valid": False}
    presented = []
    # First collect protocol/cipher details without verification.  Verification
    # is performed separately below so a broken chain does not hide the other
    # TLS posture evidence.
    try:
        detail_ctx = ssl._create_unverified_context()
        with socket.create_connection((host, port), timeout=timeout) as sock:
            with detail_ctx.wrap_socket(sock, server_hostname=host) as ss:
                out["version"] = ss.version()
                cipher = ss.cipher()
                if cipher:
                    out["cipher"] = cipher[0]
                    out["cipher_bits"] = cipher[2]
                try:
                    presented = tls_revocation.presented_chain(ss)
                except Exception:
                    presented = []
    except Exception as e:
        out["handshake_error"] = str(e)

    legacy = {}
    for label, attr in (("TLSv1", "TLSv1"), ("TLSv1.1", "TLSv1_1")):
        ver = getattr(getattr(ssl, "TLSVersion", object()), attr, None)
        if ver is None:
            legacy[label] = None
            continue
        try:
            probe = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            probe.check_hostname = False
            probe.verify_mode = ssl.CERT_NONE
            probe.minimum_version = ver
            probe.maximum_version = ver
            try:
                probe.set_ciphers("DEFAULT:@SECLEVEL=0")
            except ssl.SSLError:
                pass
            with socket.create_connection((host, port), timeout=timeout) as sock:
                with probe.wrap_socket(sock, server_hostname=host):
                    legacy[label] = True
        except ssl.SSLError:
            legacy[label] = False
        except Exception:
            legacy[label] = None
    out["legacy_protocols"] = legacy

    ctx = ssl.create_default_context()
    try:
        with socket.create_connection((host, port), timeout=timeout) as sock:
            with ctx.wrap_socket(sock, server_hostname=host) as ss:
                cert = ss.getpeercert() or {}
                out["valid"] = True
                out["version"] = ss.version()
                na = cert.get("notAfter")
                if na:
                    exp = ssl.cert_time_to_seconds(na)
                    out["expires_days"] = int((exp - time.time()) // 86400)
                    out["expires"] = na
                out["issuer"] = _name(cert.get("issuer"))
                if presented:
                    out["chain_presented"] = len(presented)
                if revocation:
                    try:
                        chain = tls_revocation.verified_chain(ss)
                    except Exception:
                        chain = []
                    if chain:
                        out["chain_verified"] = len(chain)
                    rev = tls_revocation.check(chain, cert) if chain else {
                        "status": "unknown", "code": "REVOCATION_UNVERIFIED", "method": "",
                        "detail": tls_revocation.DETAILS["REVOCATION_UNVERIFIED"]}
                    out["revocation"] = rev
                    if rev["status"] == "revoked":
                        out["valid"] = False
                        out["error"] = "certificate revoked"
                        out["reason_code"] = "TLS_CERT_REVOKED"
    except ssl.SSLCertVerificationError as e:
        out["error"] = getattr(e, "verify_message", None) or str(e)
        from .monitor_diagnostics import tls_verification_reason
        out["reason_code"] = tls_verification_reason(e)
        if presented:
            out["chain_presented"] = len(presented)
        if out["reason_code"] == "TLS_TRUST_PATH_FAILED":
            out["reason_code"] = tls_revocation.diagnose_chain(getattr(e, "verify_code", None), presented)
    except Exception as e:
        out["error"] = str(e)
        out["reason_code"] = _collection_reason(e)
    return out


def check_http(url, timeout=5.0, expect=None, revocation=False):
    """HTTP GET; returns status, latency, ok. For https also runs a TLS check.
    Uses an unverified context for the GET so the HTTP status is still reported
    when the certificate is invalid (cert validity is reported separately)."""
    if "://" not in url:
        url = "https://" + url
    out = {"url": url, "expect": expect}
    ctx = ssl._create_unverified_context()
    req = urllib.request.Request(url, method="GET",
                                 headers={"User-Agent": "netconfig-appmon"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
            out["status"] = getattr(r, "status", r.getcode())
            out["ms"] = round((time.time() - t0) * 1000)
            out["final_url"] = r.geturl()
            out["headers"] = {k.lower(): v for k, v in r.headers.items()}
            out["set_cookies"] = r.headers.get_all("Set-Cookie") or []
    except urllib.error.HTTPError as e:
        out["status"] = e.code
        out["ms"] = round((time.time() - t0) * 1000)
        out["final_url"] = e.geturl()
        out["headers"] = {k.lower(): v for k, v in e.headers.items()}
        out["set_cookies"] = e.headers.get_all("Set-Cookie") or []
    except Exception as e:
        out["status"] = None
        out["ms"] = round((time.time() - t0) * 1000)
        out["error"] = str(e)
        out["reason_code"] = _collection_reason(e)
    if out.get("status") is not None:
        out["ok"] = (out["status"] == expect) if expect else (200 <= out["status"] < 400)
    else:
        out["ok"] = False
    p = urlparse(url)
    if p.scheme == "https" and p.hostname:
        out["tls"] = check_tls(p.hostname, p.port or 443, timeout, revocation=revocation)
    return out


def parse_targets(spec, host=""):
    """One URL per line/comma, optional trailing expected-status code. Bare host
    -> https://host/. Defaults to https://host/ when nothing is configured."""
    targets = []
    for line in re.split(r"[\n,]+", spec or ""):
        line = line.strip()
        if not line:
            continue
        parts = line.split()
        url = parts[0]
        expect = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else None
        if "://" not in url:
            url = "https://" + url
        targets.append((url, expect))
        if len(targets) >= 32:
            break
    if not targets and host:
        targets.append((f"https://{host}/", None))
    return targets


def check_all(spec, host="", timeout=5.0, workers=8, revocation=False):
    targets = parse_targets(spec, host)
    if not targets:
        return []
    results = []
    with ThreadPoolExecutor(max_workers=min(workers, len(targets))) as ex:
        futs = {ex.submit(check_http, u, timeout, e, revocation): (u, e) for u, e in targets}
        for fut, (u, e) in futs.items():
            try:
                r = fut.result()
            except Exception as ex2:
                r = {"url": u, "status": None, "error": str(ex2), "ok": False, "expect": e}
            results.append(r)
    results.sort(key=lambda x: x["url"])
    return results
