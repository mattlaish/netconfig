"""Certificate chain diagnosis and revocation status for HTTPS checks.

Revocation runs only on a chain the TLS handshake already verified against the
system trust store. The OCSP and CRL addresses and the issuer therefore come
from CA-signed certificates, not from whatever the server chooses to send.
The ``openssl`` command (a package requirement) verifies every answer with the
verified issuer as its only anchor: an OCSP response must be signed by the
issuer or by a responder the issuer delegated (OCSPSigning usage), and a CRL
must carry the issuer's signature. Unverified, stale or unreadable answers are
``unknown``; they never count as good and never count as revoked.

Results are cached on disk per (leaf, issuer) so a 60-second check cadence
does not hit the CA's responder every minute: good until the responder's next
update (at most 12 hours), revoked for 12 hours, failures for 15 minutes.
"""
import hashlib
import json
import os
import re
import shutil
import ssl
import subprocess
import tempfile
import time
import urllib.request

TIMEOUT = 4.0
BUDGET = 6.0          # whole revocation step, inside the worker deadline
MAX_URLS = 2
MAX_CRL_BYTES = 10 * 1024 * 1024
MAX_OCSP_OUTPUT = 64 * 1024
GOOD_TTL_MAX = 12 * 3600
REVOKED_TTL = 12 * 3600
FAIL_TTL = 15 * 60
CRL_TTL_MAX = 6 * 3600
ENV_DISABLE = "NETCONFIG_TLS_REVOCATION"

# Fixed vocabulary; never remote text.
DETAILS = {
    "REVOCATION_GOOD_OCSP": "Revocation: good (OCSP).",
    "REVOCATION_GOOD_CRL": "Revocation: good (CRL).",
    "REVOCATION_REVOKED_OCSP": "Revocation: revoked (OCSP).",
    "REVOCATION_REVOKED_CRL": "Revocation: revoked (CRL).",
    "REVOCATION_NO_LOCATION": "Revocation not checked: the certificate lists no OCSP or CRL address.",
    "REVOCATION_TRUSTED_ANCHOR": "Revocation not checked: the server certificate is itself a trusted CA.",
    "REVOCATION_DISABLED": "Revocation not checked: disabled on this server.",
    "REVOCATION_UNREACHABLE": "Revocation unknown: the OCSP/CRL server could not be reached.",
    "REVOCATION_UNVERIFIED": "Revocation unknown: the answer could not be verified or is out of date.",
    "REVOCATION_UNKNOWN_CERT": "Revocation unknown: the OCSP server does not know this certificate.",
    "REVOCATION_CRL_TOO_LARGE": "Revocation unknown: the CRL exceeds the 10 MB limit.",
    "REVOCATION_TOOL_MISSING": "Revocation unknown: the openssl command is not installed.",
}
STATUSES = ("good", "revoked", "unknown", "not_checked")


def _result(status, code, method="", next_update=None):
    out = {"status": status, "code": code, "method": method, "detail": DETAILS[code]}
    if next_update is not None:
        out["next_update"] = int(next_update)
    return out


def disabled():
    return str(os.environ.get(ENV_DISABLE, "")).strip().lower() in {"0", "off", "false", "no", "disabled"}


def _urls(values):
    out = []
    for url in values or ():
        if (isinstance(url, str) and url.lower().startswith("http://") and len(url) <= 2048
                and not any(c.isspace() or ord(c) < 32 for c in url) and url not in out):
            out.append(url)
        if len(out) >= MAX_URLS:
            break
    return out


# -- verified chain access ---------------------------------------------------

def _der_list(chain):
    out = []
    for item in chain or ():
        if isinstance(item, (bytes, bytearray)):
            out.append(bytes(item))
        else:
            import _ssl
            out.append(item.public_bytes(_ssl.ENCODING_DER))
    return out


def verified_chain(sock):
    """DER certificates OpenSSL verified for this handshake, leaf first."""
    fn = getattr(sock, "get_verified_chain", None) or getattr(getattr(sock, "_sslobj", None), "get_verified_chain", None)
    return _der_list(fn()) if fn else []


def presented_chain(sock):
    """DER certificates the server sent (unverified), leaf first."""
    fn = getattr(sock, "get_unverified_chain", None) or getattr(getattr(sock, "_sslobj", None), "get_unverified_chain", None)
    return _der_list(fn()) if fn else []


# -- chain diagnosis -----------------------------------------------------------

def _names(der):
    """(subject DER, issuer DER) of a certificate, parsed from its TBS fields."""
    def tlv(buf, i):
        tag = buf[i]
        n = buf[i + 1]
        j = i + 2
        if n & 0x80:
            k = n & 0x7F
            n = int.from_bytes(buf[j:j + k], "big")
            j += k
        return tag, j, j + n
    _, s, _ = tlv(der, 0)            # Certificate SEQUENCE
    _, t, _ = tlv(der, s)            # tbsCertificate SEQUENCE
    i = t
    fields = []
    while len(fields) < 6:
        tag, a, b = tlv(der, i)
        if not fields and tag == 0xA0:   # [0] version
            i = b
            continue
        fields.append(der[i:b])
        i = b
    # serial, signature alg, issuer, validity, subject, spki
    return fields[4], fields[2]


def diagnose_chain(verify_code, presented):
    """Refine an OpenSSL trust-path failure using the chain the server sent.

    Only OpenSSL's own verify code and certificate fields are used. Returns
    one of TLS_SELF_SIGNED, TLS_UNTRUSTED_ROOT, TLS_CHAIN_INCOMPLETE, or
    TLS_TRUST_PATH_FAILED when the presented chain is unavailable.
    """
    if verify_code == 18:
        return "TLS_SELF_SIGNED"
    if verify_code == 19:
        return "TLS_UNTRUSTED_ROOT"
    if verify_code not in (2, 20) or not presented:
        return "TLS_TRUST_PATH_FAILED"
    try:
        names = [_names(der) for der in presented[:10]]
    except Exception:
        return "TLS_TRUST_PATH_FAILED"
    subject, issuer = names[-1]
    if subject == issuer:
        # The chain ends in a self-issued CA the monitor does not trust.
        return "TLS_UNTRUSTED_ROOT"
    if len(names) == 1:
        return "TLS_CHAIN_INCOMPLETE"
    return "TLS_UNTRUSTED_ROOT"


# -- cache ---------------------------------------------------------------------

def _cache_dir():
    home = os.environ.get("NETCONFIG_HOME")
    if not home or not os.path.isabs(home):
        return None
    return os.path.join(home, "cache", "tls-revocation")


def _cache_key(leaf, issuer):
    return hashlib.sha256(b"netconfig-revocation-v1\0" + leaf + b"\0" + issuer).hexdigest()


def _cache_get(key, now):
    base = _cache_dir()
    if not base:
        return None
    try:
        with open(os.path.join(base, key + ".json"), "rb") as fh:
            data = json.loads(fh.read(4096))
    except (OSError, ValueError):
        return None
    if (not isinstance(data, dict) or data.get("status") not in STATUSES
            or data.get("code") not in DETAILS or not isinstance(data.get("expires"), (int, float))
            or data["expires"] <= now or data["expires"] > now + GOOD_TTL_MAX + 60):
        return None
    out = _result(data["status"], data["code"], str(data.get("method") or "")[:8],
                  data.get("next_update") if isinstance(data.get("next_update"), (int, float)) else None)
    out["cached"] = True
    return out


def _cache_put(key, result, ttl, now):
    base = _cache_dir()
    if not base or ttl <= 0:
        return
    try:
        os.makedirs(base, mode=0o700, exist_ok=True)
        body = json.dumps({k: result[k] for k in ("status", "code", "method", "next_update") if k in result}
                          | {"expires": int(now + ttl)}).encode()
        fd, tmp = tempfile.mkstemp(dir=base, prefix=".tmp-")
        try:
            os.fchmod(fd, 0o600)
            os.write(fd, body)
        finally:
            os.close(fd)
        os.replace(tmp, os.path.join(base, key + ".json"))
    except OSError:
        pass


# -- OCSP / CRL ----------------------------------------------------------------

def _openssl():
    return shutil.which("openssl")


def _run(cmd, timeout):
    return subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          timeout=timeout, check=False, env=_tool_env())


def _tool_env():
    # Proxies may be needed to reach the CA; nothing else from the service.
    keep = {"PATH", "http_proxy", "HTTP_PROXY", "no_proxy", "NO_PROXY", "LANG", "LC_ALL"}
    return {k: v for k, v in os.environ.items() if k in keep}


_STATUS_LINE = re.compile(r"^(?P<path>.+): (?P<status>good|revoked|unknown)$")


def _ocsp(tool, work, url, timeout):
    leaf, issuer = os.path.join(work, "leaf.pem"), os.path.join(work, "issuer.pem")
    cmd = [tool, "ocsp", "-issuer", issuer, "-cert", leaf, "-url", url, "-timeout", str(max(1, int(timeout) - 1)),
           "-CAfile", issuer, "-no-CApath", "-no-CAstore", "-partial_chain"]
    try:
        proc = _run(cmd, timeout)
    except (OSError, subprocess.SubprocessError):
        return None, "REVOCATION_UNREACHABLE"
    out = proc.stdout[:MAX_OCSP_OUTPUT].decode("utf-8", "replace").splitlines()
    err = proc.stderr[:MAX_OCSP_OUTPUT].decode("utf-8", "replace")
    if not out:
        return None, "REVOCATION_UNREACHABLE"
    m = _STATUS_LINE.match(out[0])
    # A stale response prints a warning in place of the status on this line;
    # a signature failure exits non-zero. Both are unverified.
    if proc.returncode != 0 or "Response verify OK" not in err.splitlines() or not m or m.group("path") != leaf:
        return None, "REVOCATION_UNVERIFIED"
    next_update = None
    for line in out[1:6]:
        line = line.strip()
        if line.startswith("Next Update: "):
            try:
                next_update = ssl.cert_time_to_seconds(line[len("Next Update: "):])
            except ValueError:
                return None, "REVOCATION_UNVERIFIED"
    status = m.group("status")
    if status == "good":
        return _result("good", "REVOCATION_GOOD_OCSP", "ocsp", next_update), None
    if status == "revoked":
        return _result("revoked", "REVOCATION_REVOKED_OCSP", "ocsp"), None
    return None, "REVOCATION_UNKNOWN_CERT"


def _fetch_crl(url, timeout):
    req = urllib.request.Request(url, headers={"User-Agent": "netconfig-revocation"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        if resp.status != 200:
            raise OSError("CRL HTTP status")
        body = resp.read(MAX_CRL_BYTES + 1)
    if len(body) > MAX_CRL_BYTES:
        raise OverflowError
    return body


def _crl(tool, work, url, timeout):
    try:
        body = _fetch_crl(url, timeout)
    except OverflowError:
        return None, "REVOCATION_CRL_TOO_LARGE"
    except Exception:
        return None, "REVOCATION_UNREACHABLE"
    path = os.path.join(work, "crl.bin")
    with open(path, "wb") as fh:
        fh.write(body)
    issuer = os.path.join(work, "issuer.pem")
    cmd = [tool, "verify", "-no-CApath", "-no-CAstore", "-partial_chain", "-CAfile", issuer,
           "-crl_check", "-CRLfile", path, os.path.join(work, "leaf.pem")]
    try:
        proc = _run(cmd, 3.0)
    except (OSError, subprocess.SubprocessError):
        return None, "REVOCATION_UNVERIFIED"
    err = proc.stderr[:MAX_OCSP_OUTPUT].decode("utf-8", "replace")
    if proc.returncode == 0:
        return _result("good", "REVOCATION_GOOD_CRL", "crl"), None
    # "error 23 at 0 depth" is OpenSSL X509_V_ERR_CERT_REVOKED for the leaf
    # after the CRL signature and validity were accepted.
    if re.search(r"(?m)^error 23 at 0 depth lookup", err):
        return _result("revoked", "REVOCATION_REVOKED_CRL", "crl"), None
    return None, "REVOCATION_UNVERIFIED"


def check(chain, peercert, *, now=None, budget=None):
    """Revocation status of the leaf in a verified chain (DER, leaf first).

    ``peercert`` is ``getpeercert()`` from that same verified handshake.
    """
    now = time.time() if now is None else now
    if disabled():
        return _result("not_checked", "REVOCATION_DISABLED")
    if len(chain) < 2:
        return _result("not_checked", "REVOCATION_TRUSTED_ANCHOR")
    ocsp_urls = _urls((peercert or {}).get("OCSP"))
    crl_urls = _urls((peercert or {}).get("crlDistributionPoints"))
    if not ocsp_urls and not crl_urls:
        return _result("not_checked", "REVOCATION_NO_LOCATION")
    leaf, issuer = chain[0], chain[1]
    key = _cache_key(leaf, issuer)
    cached = _cache_get(key, now)
    if cached:
        return cached
    tool = _openssl()
    if not tool:
        return _result("unknown", "REVOCATION_TOOL_MISSING")
    failure = "REVOCATION_UNREACHABLE"
    deadline = time.monotonic() + (BUDGET if budget is None else budget)

    def remaining():
        return min(TIMEOUT, deadline - time.monotonic())
    with tempfile.TemporaryDirectory(prefix="netconfig-rev-") as work:
        with open(os.path.join(work, "leaf.pem"), "w") as fh:
            fh.write(ssl.DER_cert_to_PEM_cert(leaf))
        with open(os.path.join(work, "issuer.pem"), "w") as fh:
            fh.write(ssl.DER_cert_to_PEM_cert(issuer))
        for url in ocsp_urls:
            if remaining() < 1.5:
                break
            found, why = _ocsp(tool, work, url, remaining())
            if found:
                ttl = REVOKED_TTL if found["status"] == "revoked" else (
                    min(GOOD_TTL_MAX, found["next_update"] - now) if found.get("next_update") else 3600)
                _cache_put(key, found, ttl, now)
                return found
            failure = why if failure == "REVOCATION_UNREACHABLE" else failure
        for url in crl_urls:
            if remaining() < 1.5:
                break
            found, why = _crl(tool, work, url, remaining())
            if found:
                _cache_put(key, found, REVOKED_TTL if found["status"] == "revoked" else CRL_TTL_MAX, now)
                return found
            failure = why if failure == "REVOCATION_UNREACHABLE" else failure
    result = _result("unknown", failure)
    _cache_put(key, result, FAIL_TTL, now)
    return result


def socket_revocation(sock, *, budget=4.0):
    """'good' | 'revoked' | 'unknown' | 'not_checked' for a verified TLS socket."""
    try:
        chain = verified_chain(sock)
        cert = sock.getpeercert()
    except Exception:
        return "unknown"
    if not chain:
        return "unknown"
    return check(chain, cert, budget=budget)["status"]
