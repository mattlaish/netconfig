"""ADP-17 central directory (LDAP / LDAPS) service checks.

Protocol semantics without credentials: one anonymous base-object search of
the root DSE (RFC 4512 requires it to be readable), then Unbind. A valid LDAP
SearchResultDone proves the directory service answers; supportedLDAPVersion,
the number of namingContexts and whether StartTLS (1.3.6.1.4.1.1466.20037) is
offered are recorded. LDAPS verifies the certificate for the device host.
No bind, no credentials, no writes. One opt-in token per check, central only.
"""
import re
import socket
import ssl
import time

from .monitor_diagnostics import exception_code

PREFIX = "ldap-check="
PROTOCOLS = {"ldap": False, "ldaps": True}
MAX_CHECKS = 4
MAX_REPLY = 65536
TIMEOUT = 5.0
STARTTLS_OID = "1.3.6.1.4.1.1466.20037"
STATUSES = {"ok", "tls_unverified", "invalid_response", "unreachable", "unknown"}
_DETAIL = re.compile(r"result=([0-9]{1,3}); versions=([0-9,]{0,16}); contexts=([0-9]{1,4}); "
                     r"starttls=(yes|no|n/a); tls=(verified|unverified|revoked|n/a)"
                     r"(?:; rev=(good|revoked|unknown|not_checked))?")


def configured(dev, *, strict=False):
    tokens = [t[len(PREFIX):].lower() for t in re.split(r"[,\s]+", str(dev.get("monitor_ports") or ""))
              if t.lower().startswith(PREFIX)]
    out = {}
    try:
        for token in tokens:
            m = re.fullmatch(r"([a-z]+):([0-9]{1,5})", token)
            if not m or m.group(1) not in PROTOCOLS or not 1 <= int(m.group(2)) <= 65535:
                raise ValueError
            key = ("ldap", f"{m.group(1)}/{int(m.group(2))}")
            if key in out:
                raise ValueError
            out[key] = m.group(1)
        if len(out) > MAX_CHECKS or (out and not str(dev.get("host") or "").strip()):
            raise ValueError
    except ValueError:
        if strict:
            raise ValueError(f"Use ldap-check=ldap:PORT or ldap-check=ldaps:PORT, each once, at most {MAX_CHECKS}.") from None
        return {}
    return out


# ---- minimal BER ----------------------------------------------------------

def _length(n):
    if n < 0x80:
        return bytes([n])
    body = n.to_bytes((n.bit_length() + 7) // 8, "big")
    return bytes([0x80 | len(body)]) + body


def _tlv(tag, value):
    return bytes([tag]) + _length(len(value)) + value


def _int(n):
    return _tlv(0x02, n.to_bytes(max(1, (n.bit_length() + 8) // 8), "big", signed=True))


def _octets(text):
    return _tlv(0x04, text.encode())


def search_request(message_id=1):
    attrs = b"".join(_octets(a) for a in ("supportedLDAPVersion", "namingContexts", "supportedExtension"))
    body = (_octets("") + _tlv(0x0A, b"\x00") + _tlv(0x0A, b"\x00") + _int(0) + _int(int(TIMEOUT))
            + _tlv(0x01, b"\x00") + _tlv(0x87, b"objectClass") + _tlv(0x30, attrs))
    return _tlv(0x30, _int(message_id) + _tlv(0x63, body))


def unbind_request(message_id=2):
    return _tlv(0x30, _int(message_id) + _tlv(0x42, b""))


def _read_tlv(data, pos):
    """(tag, value, next position); ValueError when malformed or truncated."""
    if pos + 2 > len(data):
        raise ValueError("Truncated BER")
    tag, first = data[pos], data[pos + 1]
    pos += 2
    if first & 0x80:
        count = first & 0x7F
        if not 1 <= count <= 4 or pos + count > len(data):
            raise ValueError("Bad BER length")
        size, pos = int.from_bytes(data[pos:pos + count], "big"), pos + count
    else:
        size = first
    if pos + size > len(data):
        raise ValueError("Truncated BER")
    return tag, data[pos:pos + size], pos + size


def _children(value):
    out, pos = [], 0
    while pos < len(value):
        tag, child, pos = _read_tlv(value, pos)
        out.append((tag, child))
    return out


def parse_messages(data):
    """Complete LDAPMessages in ``data`` -> (list of (protocolOp tag, op value), bytes consumed)."""
    out, pos = [], 0
    while pos < len(data):
        if data[pos] != 0x30:                         # not even the start of an LDAPMessage
            raise ValueError("Not an LDAPMessage")
        try:
            tag, body, end = _read_tlv(data, pos)
        except ValueError:
            if len(data) - pos > MAX_REPLY:
                raise
            break                                    # wait for more bytes
        if tag != 0x30:
            raise ValueError("Not an LDAPMessage")
        parts = _children(body)
        if len(parts) < 2 or parts[0][0] != 0x02:
            raise ValueError("Bad LDAPMessage")
        out.append(parts[1])
        pos = end
    return out, pos


def summarize(ops):
    """(result code, versions, contexts, starttls) or None while SearchResultDone is missing."""
    versions, contexts, starttls = [], 0, False
    for tag, value in ops:
        if tag == 0x64:                               # SearchResultEntry
            parts = _children(value)
            for _, attr in _children(parts[1][1]) if len(parts) > 1 else []:
                pieces = _children(attr)
                if len(pieces) < 2:
                    continue
                name = pieces[0][1].decode("latin-1").lower()
                values = [v.decode("latin-1") for _, v in _children(pieces[1][1])]
                if name == "supportedldapversion":
                    versions = [v for v in values if v.isdigit()][:4]
                elif name == "namingcontexts":
                    contexts = min(len(values), 9999)
                elif name == "supportedextension":
                    starttls = STARTTLS_OID in values
        elif tag == 0x65:                             # SearchResultDone
            parts = _children(value)
            if not parts or parts[0][0] != 0x0A:
                raise ValueError("Bad SearchResultDone")
            return int.from_bytes(parts[0][1], "big"), versions, contexts, starttls
    return None


def result(target, status, value=None, *, code="", rc=0, versions=(), contexts=0, starttls="n/a", tls="n/a", rev=None):
    if status in {"unknown", "unreachable"}:
        return {"kind": "ldap", "target": target, "status": status, "value": None, "detail": str(code)[:64]}
    return {"kind": "ldap", "target": target, "status": status, "value": round(value, 1),
            "detail": f"result={rc}; versions={','.join(versions)}; contexts={contexts}; starttls={starttls}; tls={tls}"
                      + (f"; rev={rev}" if rev else "")}


def validate(row, expected):
    status, value, detail = row.get("status"), row.get("value"), row.get("detail") or ""
    target = str(row.get("target") or "")
    if status not in STATUSES or expected not in PROTOCOLS or not target.startswith(expected + "/"):
        raise ValueError("Invalid LDAP check result.")
    if status in {"unknown", "unreachable"}:
        if value is not None or not isinstance(detail, str) or len(detail) > 64:
            raise ValueError("Invalid LDAP non-measurement.")
        return {"latency_ms": None, "naming_contexts": None, "starttls": None, "tls_verified": None}
    if type(value) not in (int, float) or not 0 <= value <= 60000:
        raise ValueError("Invalid LDAP response time.")
    m = _DETAIL.fullmatch(detail)
    if not m:
        raise ValueError("Invalid LDAP check detail.")
    tls_port = PROTOCOLS[expected]
    tls, rev = m.group(5), m.group(6)
    if ((tls != "n/a") != tls_port or (tls_port and m.group(4) != "n/a")
            or (status == "tls_unverified" and tls not in ("unverified", "revoked"))
            or (status == "ok" and tls in ("unverified", "revoked"))
            or (rev is not None and tls not in ("verified", "revoked")) or ((tls == "revoked") != (rev == "revoked"))):
        raise ValueError("LDAP TLS evidence contradicts the protocol.")
    return {"latency_ms": float(value), "naming_contexts": int(m.group(3)),
            "starttls": {"yes": True, "no": False}.get(m.group(4)),
            "tls_verified": {"verified": True, "unverified": False, "revoked": False}.get(m.group(5))}


def availability(status):
    return "up" if status in {"ok", "tls_unverified"} else "down" if status in {"invalid_response", "unreachable"} else "unknown"


def _connect(host, port, tls_port):
    raw = socket.create_connection((host, port), timeout=TIMEOUT)
    raw.settimeout(TIMEOUT)
    if not tls_port:
        return raw, "n/a", None
    try:
        verified = ssl.create_default_context().wrap_socket(raw, server_hostname=host)
    except ssl.SSLCertVerificationError:
        raw.close()
    else:
        # ADP-09: a verified chain is also checked against the CA's OCSP/CRL.
        from .tls_revocation import socket_revocation
        rev = socket_revocation(verified)
        return verified, ("revoked" if rev == "revoked" else "verified"), rev
    raw = socket.create_connection((host, port), timeout=TIMEOUT)
    raw.settimeout(TIMEOUT)
    insecure = ssl.create_default_context()
    insecure.check_hostname = False
    insecure.verify_mode = ssl.CERT_NONE
    return insecure.wrap_socket(raw, server_hostname=host), "unverified", None


def collect(job):
    target, expected = job.get("target"), job.get("expected")
    if expected not in PROTOCOLS or not isinstance(target, str) or not target.startswith(expected + "/"):
        raise ValueError("Invalid LDAP job.")
    port, tls_port, host = int(target.split("/", 1)[1]), PROTOCOLS[expected], str(job["host"])
    start = time.monotonic()
    try:
        sock, tls, rev = _connect(host, port, tls_port)
    except (OSError, ValueError) as exc:
        return result(target, "unreachable", code=exception_code(exc))
    try:
        sock.sendall(search_request())
        data, summary = b"", None
        while summary is None:
            chunk = sock.recv(4096)
            if not chunk:
                raise ConnectionError("Connection closed")
            data += chunk
            if len(data) > MAX_REPLY:
                raise ValueError("Reply too long")
            summary = summarize(parse_messages(data)[0])
        try:
            sock.sendall(unbind_request())
        except OSError:
            pass
        rc, versions, contexts, starttls = summary
        elapsed = (time.monotonic() - start) * 1000
        status = "tls_unverified" if tls in ("unverified", "revoked") else "ok"
        return result(target, status, elapsed, rc=rc, versions=versions, contexts=contexts,
                      starttls="n/a" if tls_port else ("yes" if starttls else "no"), tls=tls, rev=rev)
    except (ValueError, IndexError):
        return result(target, "invalid_response", (time.monotonic() - start) * 1000, tls=tls, rev=rev)
    except OSError as exc:
        return result(target, "unreachable", code=exception_code(exc))
    finally:
        try:
            sock.close()
        except OSError:
            pass


def manual(dev, *, manager=None):
    from .monitor_schedule import CheckProcess, jobs_for
    rows = []
    for job in jobs_for(dev):
        if job["kind"] != "ldap":
            continue
        process, complete = None, False
        try:
            launch = dict(job, hard_deadline=12)
            if manager is not None:
                from .monitor_schedule import worker_job
                launch = worker_job(manager, launch, "*")
            process = CheckProcess(launch)
            deadline = time.monotonic() + 13
            while not process.done() and time.monotonic() < deadline:
                time.sleep(.02)
            if not process.done() or process.expired:
                raise TimeoutError("LDAP worker deadline")
            out = process.result()
            if len(out) != 1 or out[0].get("kind") != "ldap" or out[0].get("target") != job["target"]:
                raise ValueError("LDAP worker identity mismatch")
            validate(out[0], job["expected"])
            rows.extend(out)
            complete = True
        except (OSError, ValueError, TimeoutError) as exc:
            rows.append({"kind": "ldap", "target": job["target"], "status": "unknown", "value": None,
                         "detail": exception_code(exc)})
        finally:
            if process is not None and not complete:
                process.stop()
    return rows
