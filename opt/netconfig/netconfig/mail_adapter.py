"""ADP-18 central mail service checks: SMTP, submission, IMAP, POP3 (plain or implicit TLS).

Protocol semantics, not just an open port: the server greeting must be the
protocol's positive reply (SMTP 220, IMAP "* OK"/"* PREAUTH", POP3 "+OK").
Plain sessions then ask for capabilities (EHLO / CAPABILITY / CAPA) to record
whether STARTTLS is offered; implicit-TLS ports verify the certificate for the
device host. No login, no credentials, and no message is ever sent; the
session ends with QUIT/LOGOUT. One opt-in token per check, central only.
"""
import re
import socket
import ssl
import time

from .monitor_diagnostics import exception_code

PREFIX = "mail-check="
PROTOCOLS = {"smtp": ("smtp", False), "submission": ("smtp", False), "smtps": ("smtp", True),
             "imap": ("imap", False), "imaps": ("imap", True), "pop3": ("pop3", False), "pop3s": ("pop3", True)}
MAX_CHECKS = 8
MAX_REPLY = 8192
TIMEOUT = 5.0
STATUSES = {"ok", "tls_unverified", "rejected", "invalid_response", "unreachable", "unknown"}
_DETAIL = re.compile(r"starttls=(yes|no|n/a); tls=(verified|unverified|revoked|n/a)"
                     r"(?:; rev=(good|revoked|unknown|not_checked))?")


def configured(dev, *, strict=False):
    """{('mail', 'smtp/25'): 'smtp', ...} from ``mail-check=PROTOCOL:PORT`` tokens."""
    tokens = [t[len(PREFIX):].lower() for t in re.split(r"[,\s]+", str(dev.get("monitor_ports") or ""))
              if t.lower().startswith(PREFIX)]
    out = {}
    try:
        for token in tokens:
            m = re.fullmatch(r"([a-z0-9]+):([0-9]{1,5})", token)
            if not m or m.group(1) not in PROTOCOLS or not 1 <= int(m.group(2)) <= 65535:
                raise ValueError
            key = ("mail", f"{m.group(1)}/{int(m.group(2))}")
            if key in out:
                raise ValueError
            out[key] = m.group(1)
        if len(out) > MAX_CHECKS or (out and not str(dev.get("host") or "").strip()):
            raise ValueError
    except ValueError:
        if strict:
            raise ValueError("Use mail-check=PROTOCOL:PORT (smtp, submission, smtps, imap, imaps, pop3, pop3s), "
                             f"each once, at most {MAX_CHECKS}.") from None
        return {}
    return out


def result(target, status, value=None, starttls="n/a", tls="n/a", code="", *, rev=None):
    if status in {"unknown", "unreachable"}:
        return {"kind": "mail", "target": target, "status": status, "value": None, "detail": str(code)[:64]}
    return {"kind": "mail", "target": target, "status": status, "value": round(value, 1),
            "detail": f"starttls={starttls}; tls={tls}" + (f"; rev={rev}" if rev else "")}


def validate(row, expected):
    """Strict canonical result, used before saving and projecting."""
    status, value, detail = row.get("status"), row.get("value"), row.get("detail") or ""
    target = str(row.get("target") or "")
    if status not in STATUSES or expected not in PROTOCOLS or not target.startswith(expected + "/"):
        raise ValueError("Invalid mail check result.")
    if status in {"unknown", "unreachable"}:
        if value is not None or not isinstance(detail, str) or len(detail) > 64:
            raise ValueError("Invalid mail non-measurement.")
        return {"latency_ms": None, "starttls": None, "tls_verified": None}
    if type(value) not in (int, float) or not 0 <= value <= 60000:
        raise ValueError("Invalid mail response time.")
    m = _DETAIL.fullmatch(detail)
    if not m:
        raise ValueError("Invalid mail check detail.")
    tls_port = PROTOCOLS[expected][1]
    tls, rev = m.group(2), m.group(3)
    if ((tls != "n/a") != tls_port or (status == "tls_unverified" and tls not in ("unverified", "revoked"))
            or (status == "ok" and tls in ("unverified", "revoked")) or (tls_port and m.group(1) != "n/a")
            or (rev is not None and tls not in ("verified", "revoked")) or ((tls == "revoked") != (rev == "revoked"))):
        raise ValueError("Mail TLS evidence contradicts the protocol.")
    return {"latency_ms": float(value),
            "starttls": {"yes": True, "no": False}.get(m.group(1)),
            "tls_verified": {"verified": True, "unverified": False, "revoked": False}.get(m.group(2))}


def availability(status):
    return "up" if status in {"ok", "tls_unverified"} else "down" if status in {"rejected", "invalid_response", "unreachable"} else "unknown"


class _Session:
    def __init__(self, sock):
        self.sock, self.buffer = sock, b""

    def line(self):
        while b"\n" not in self.buffer:
            if len(self.buffer) > MAX_REPLY:
                raise ValueError("Reply too long")
            chunk = self.sock.recv(1024)
            if not chunk:
                raise ConnectionError("Connection closed")
            self.buffer += chunk
        line, _, self.buffer = self.buffer.partition(b"\n")
        return line.rstrip(b"\r").decode("latin-1")

    def send(self, text):
        self.sock.sendall(text.encode("ascii") + b"\r\n")


def _smtp_reply(session):
    lines = []
    while True:
        line = session.line()
        if not re.fullmatch(r"[0-9]{3}[ -].*|[0-9]{3}", line):
            raise ValueError("Not an SMTP reply")
        lines.append(line)
        if len(line) == 3 or line[3] == " ":
            return int(line[:3]), lines
        if len(lines) > 100:
            raise ValueError("SMTP reply too long")


def _converse(session, family, tls_port):
    """(status, starttls) after the greeting and a capability query."""
    if family == "smtp":
        code, _ = _smtp_reply(session)
        if code != 220:
            return ("rejected" if 400 <= code < 600 else "invalid_response"), "n/a"
        session.send("EHLO netconfig.invalid")
        code, lines = _smtp_reply(session)
        starttls = "n/a" if tls_port else ("yes" if code == 250 and any(
            ln[4:].strip().upper().startswith("STARTTLS") for ln in lines) else "no")
        session.send("QUIT")
        return "ok", starttls
    greeting = session.line()
    if family == "imap":
        upper = greeting.upper()
        if upper.startswith("* BYE"):
            return "rejected", "n/a"
        if not upper.startswith(("* OK", "* PREAUTH")):
            return "invalid_response", "n/a"
        starttls = "n/a"
        if not tls_port:
            session.send("a1 CAPABILITY")
            caps = ""
            for _ in range(50):
                line = session.line()
                if line.upper().startswith("* CAPABILITY"):
                    caps = line.upper() + " "
                if line.startswith("a1 "):
                    break
            starttls = "yes" if " STARTTLS " in caps else "no"
        session.send("a2 LOGOUT")
        return "ok", starttls
    if greeting.startswith("-ERR"):
        return "rejected", "n/a"
    if not greeting.startswith("+OK"):
        return "invalid_response", "n/a"
    starttls = "n/a"
    if not tls_port:
        session.send("CAPA")
        first = session.line()
        found = False
        if first.startswith("+OK"):
            for _ in range(100):
                line = session.line()
                if line == ".":
                    break
                found = found or line.strip().upper() == "STLS"
        starttls = "yes" if found else "no"
    session.send("QUIT")
    return "ok", starttls


def _connect(host, port, tls_port):
    """(socket, tls state); an unverifiable certificate still lets the protocol be checked."""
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
        raise ValueError("Invalid mail job.")
    port = int(target.split("/", 1)[1])
    family, tls_port = PROTOCOLS[expected]
    host = str(job["host"])
    start = time.monotonic()
    try:
        sock, tls, rev = _connect(host, port, tls_port)
    except (OSError, ValueError) as exc:     # refused, timeout, TLS failure
        return result(target, "unreachable", code=exception_code(exc))
    try:
        try:
            status, starttls = _converse(_Session(sock), family, tls_port)
        except (ValueError, UnicodeError):
            status, starttls = "invalid_response", "n/a"
        except OSError as exc:              # closed, reset or timed out mid-session
            return result(target, "unreachable", code=exception_code(exc))
        if status == "ok" and tls in ("unverified", "revoked"):
            status = "tls_unverified"
        return result(target, status, (time.monotonic() - start) * 1000, starttls, tls, rev=rev)
    finally:
        try:
            sock.close()
        except OSError:
            pass


def manual(dev, *, manager=None):
    from .monitor_schedule import CheckProcess, jobs_for
    rows = []
    for job in jobs_for(dev):
        if job["kind"] != "mail":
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
                raise TimeoutError("Mail worker deadline")
            out = process.result()
            if len(out) != 1 or out[0].get("kind") != "mail" or out[0].get("target") != job["target"]:
                raise ValueError("Mail worker identity mismatch")
            validate(out[0], job["expected"])
            rows.extend(out)
            complete = True
        except (OSError, ValueError, TimeoutError) as exc:
            rows.append({"kind": "mail", "target": job["target"], "status": "unknown", "value": None,
                         "detail": exception_code(exc)})
        finally:
            if process is not None and not complete:
                process.stop()
    return rows
