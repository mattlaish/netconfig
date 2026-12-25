"""ADP-17 RADIUS health by Status-Server (RFC 5997), central only.

No user credentials are ever sent: Status-Server asks the server to prove it
is alive, authenticated with the shared secret. The secret lives in an OS-admin
profile ``/etc/netconfig/radius.d/NAME.json`` (``NETCONFIG_RADIUS_DIR``
override): {"secret": "...", "port": 1812, "type": "auth"|"acct"}. Directory
and file root-owned and not group/other writable; the file not readable by
others; no symlinks. The probe goes to the device address only.

Every reply is verified: the Response Authenticator (and a Message-Authenticator
when present) must match the secret, so a spoofed or misconfigured reply is
never healthy. The server must have Status-Server enabled (FreeRADIUS
``status_server = yes``; Windows NPS does not support it).
"""
import hashlib
import hmac
import json
import os
import re
import secrets
import socket
import stat
import struct
import time

from .monitor_diagnostics import exception_code

PREFIX = "radius-check="
DEFAULT_DIR = "/etc/netconfig/radius.d"
MAX_CHECKS = 4
TRIES = 3
WAIT = 1.5
TIMEOUT = TRIES * WAIT
STATUS_SERVER, ACCESS_ACCEPT, ACCOUNTING_RESPONSE = 12, 2, 5
MESSAGE_AUTHENTICATOR, NAS_IDENTIFIER = 80, 32
STATUSES = {"ok", "unexpected_reply", "unreachable", "unknown"}
_NAME = re.compile(r"[a-z0-9][a-z0-9._-]{0,63}")


def profile_dir():
    return os.environ.get("NETCONFIG_RADIUS_DIR") or DEFAULT_DIR


def load_profile(name):
    if not isinstance(name, str) or not _NAME.fullmatch(name):
        raise ValueError("Profile names use lowercase letters, digits, '.', '_' or '-'.")
    base = profile_dir()
    try:
        st = os.lstat(base)
        if not stat.S_ISDIR(st.st_mode) or st.st_uid != 0 or st.st_mode & (stat.S_IWGRP | stat.S_IWOTH):
            raise ValueError(f"{base} must be a root-owned directory not writable by group or others.")
        path = os.path.join(base, name + ".json")
        st = os.lstat(path)
    except FileNotFoundError:
        raise ValueError(f"No RADIUS profile {name!r} in {base}.") from None
    if (not stat.S_ISREG(st.st_mode) or st.st_uid != 0
            or st.st_mode & (stat.S_IWGRP | stat.S_IWOTH | stat.S_IROTH | stat.S_IXOTH) or st.st_size > 4096):
        raise ValueError(f"{name}.json must be a small root-owned file, not a symlink, with no access for others.")
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict) or set(data) - {"secret", "port", "type"}:
        raise ValueError("RADIUS profile has unsupported fields.")
    secret, kind = data.get("secret"), data.get("type", "auth")
    port = data.get("port", 1813 if kind == "acct" else 1812)
    if not isinstance(secret, str) or not 1 <= len(secret.encode()) <= 128:
        raise ValueError("secret must be 1-128 bytes.")
    if kind not in ("auth", "acct") or type(port) is not int or not 1 <= port <= 65535:
        raise ValueError("type must be auth or acct, port 1-65535.")
    return {"secret": secret.encode(), "port": port, "type": kind}


def configured(dev, *, strict=False):
    names = [t[len(PREFIX):] for t in re.split(r"[,\s]+", str(dev.get("monitor_ports") or ""))
             if t.lower().startswith(PREFIX)]
    out = {}
    try:
        for name in names:
            if not _NAME.fullmatch(name) or ("radius", name) in out:
                raise ValueError("Use radius-check=NAME once per RADIUS profile.")
            if strict:
                load_profile(name)
            out[("radius", name)] = name
        if len(out) > MAX_CHECKS:
            raise ValueError(f"At most {MAX_CHECKS} RADIUS checks per device.")
    except ValueError:
        if strict:
            raise
        return {}
    return out


def _message_authenticator(packet, secret):
    return hmac.new(secret, packet, hashlib.md5).digest()


def status_server(secret, identifier, authenticator):
    """A Status-Server packet with NAS-Identifier and a Message-Authenticator (required by RFC 5997)."""
    nas = b"netconfig"
    attrs = bytes([NAS_IDENTIFIER, 2 + len(nas)]) + nas + bytes([MESSAGE_AUTHENTICATOR, 18]) + bytes(16)
    length = 20 + len(attrs)
    packet = struct.pack("!BBH", STATUS_SERVER, identifier, length) + authenticator + attrs
    mac = _message_authenticator(packet, secret)
    return packet[:-16] + mac


def _attributes(data):
    out, pos = [], 20
    while pos < len(data):
        if pos + 2 > len(data) or data[pos + 1] < 2 or pos + data[pos + 1] > len(data):
            raise ValueError("Malformed attribute")
        out.append((pos, data[pos], data[pos + 2:pos + data[pos + 1]]))
        pos += data[pos + 1]
    return out


def verify_reply(data, secret, identifier, authenticator, expected_code):
    """'ok', 'unexpected_reply', or ValueError when the reply cannot be trusted."""
    if len(data) < 20:
        raise ValueError("Short reply")
    code, ident, length = struct.unpack("!BBH", data[:4])
    if ident != identifier or length != len(data) or length > 4096:
        raise ValueError("Not a reply to this request")
    expected = hashlib.md5(data[:4] + authenticator + data[20:] + secret).digest()
    if not hmac.compare_digest(expected, data[4:20]):
        raise ValueError("Response Authenticator does not match the secret")
    for pos, kind, value in _attributes(data):
        if kind == MESSAGE_AUTHENTICATOR:
            if len(value) != 16:
                raise ValueError("Bad Message-Authenticator")
            check = data[:4] + authenticator + data[20:pos + 2] + bytes(16) + data[pos + 18:]
            if not hmac.compare_digest(_message_authenticator(check, secret), value):
                raise ValueError("Message-Authenticator does not match the secret")
    return "ok" if code == expected_code else "unexpected_reply"


def collect(job):
    name, host = job.get("target"), str(job.get("host") or "")
    try:
        profile = load_profile(name)
    except (ValueError, OSError):
        return {"kind": "radius", "target": name, "status": "unknown", "value": None, "detail": "PROFILE_UNAVAILABLE"}
    expected_code = ACCOUNTING_RESPONSE if profile["type"] == "acct" else ACCESS_ACCEPT
    identifier, authenticator = secrets.randbelow(256), secrets.token_bytes(16)
    packet = status_server(profile["secret"], identifier, authenticator)
    try:
        family = socket.getaddrinfo(host, profile["port"], type=socket.SOCK_DGRAM)[0]
    except (OSError, UnicodeError) as exc:
        return {"kind": "radius", "target": name, "status": "unreachable", "value": None, "detail": exception_code(exc)}
    distrusted = False
    with socket.socket(family[0], socket.SOCK_DGRAM) as sock:
        sock.connect(family[4])
        for _ in range(TRIES):
            start = time.monotonic()
            try:
                sock.send(packet)
                deadline = start + WAIT
                while (left := deadline - time.monotonic()) > 0:
                    sock.settimeout(left)
                    data = sock.recv(4096)
                    try:
                        verdict = verify_reply(data, profile["secret"], identifier, authenticator, expected_code)
                    except ValueError:
                        distrusted = True       # spoofed, stale or wrong secret: keep waiting
                        continue
                    detail = f"type={profile['type']}; code={data[0]}"
                    return {"kind": "radius", "target": name, "status": verdict,
                            "value": round((time.monotonic() - start) * 1000, 1), "detail": detail}
            except socket.timeout:
                continue
            except OSError as exc:      # e.g. ICMP port unreachable
                return {"kind": "radius", "target": name, "status": "unreachable", "value": None,
                        "detail": exception_code(exc)}
    if distrusted:
        return {"kind": "radius", "target": name, "status": "unknown", "value": None, "detail": "REPLY_NOT_AUTHENTIC"}
    return {"kind": "radius", "target": name, "status": "unreachable", "value": None, "detail": "NO_REPLY"}


def validate(row, expected):
    status, value, detail = row.get("status"), row.get("value"), row.get("detail") or ""
    if status not in STATUSES or row.get("target") != expected or not isinstance(detail, str) or len(detail) > 64:
        raise ValueError("Invalid RADIUS check result.")
    if status in {"unknown", "unreachable"}:
        if value is not None:
            raise ValueError("Invalid RADIUS non-measurement.")
        return {"latency_ms": None}
    if type(value) not in (int, float) or not 0 <= value <= 60000 or not re.fullmatch(r"type=(auth|acct); code=[0-9]{1,3}", detail):
        raise ValueError("Invalid RADIUS measurement.")
    return {"latency_ms": float(value)}


def availability(status):
    return "up" if status == "ok" else "down" if status in {"unexpected_reply", "unreachable"} else "unknown"


def manual(dev, *, manager=None):
    from .monitor_schedule import CheckProcess, jobs_for
    rows = []
    for job in jobs_for(dev):
        if job["kind"] != "radius":
            continue
        process, complete = None, False
        try:
            launch = dict(job, hard_deadline=10)
            if manager is not None:
                from .monitor_schedule import worker_job
                launch = worker_job(manager, launch, "*")
            process = CheckProcess(launch)
            deadline = time.monotonic() + 11
            while not process.done() and time.monotonic() < deadline:
                time.sleep(.02)
            if not process.done() or process.expired:
                raise TimeoutError("RADIUS worker deadline")
            out = process.result()
            if len(out) != 1 or out[0].get("kind") != "radius" or out[0].get("target") != job["target"]:
                raise ValueError("RADIUS worker identity mismatch")
            validate(out[0], job["expected"])
            rows.extend(out)
            complete = True
        except (OSError, ValueError, TimeoutError):
            rows.append({"kind": "radius", "target": job["target"], "status": "unknown", "value": None,
                         "detail": "WORKER_FAILED"})
        finally:
            if process is not None and not complete:
                process.stop()
    return rows
