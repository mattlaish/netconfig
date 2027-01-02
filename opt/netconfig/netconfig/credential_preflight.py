"""DSC-09: unsaved credential and permission preflight classification.

Tests operator-supplied, *unsaved* connection and credential values without
writing them to the Vault, inventory or audit trail, and classifies failures
into four explicit categories:

* ``auth_error``       — authentication failed (bad password, key, community, 401)
* ``permission_error`` — authenticated but denied authorization (403, privilege)
* ``protocol_error``   — transport/protocol failure (timeout, refused, TLS, SNMP)
* ``unsupported``      — unsupported protocol, version or malformed input

Secrets are never echoed in the returned result.
"""
from __future__ import annotations

import ipaddress
import re

SUPPORTED_PROTOCOLS = ("ssh", "snmpv2c", "snmpv3", "http", "https")
CATEGORIES = ("ok", "auth_error", "permission_error", "protocol_error", "unsupported")

_AUTH_RE = re.compile(
    r"(authentication failed|auth(?:entication)? error|invalid (?:password|credentials|token|community|key)|"
    r"wrong password|bad username|usmstatswrongdigests|usmstatsunknownusernames|\b401\b|unauthorized)",
    re.I,
)
_PERM_RE = re.compile(
    r"(permission denied|access denied|forbidden|insufficient privilege|not authorized|"
    r"authorization failed|\b403\b|read[- ]only|enable password required)",
    re.I,
)
_PROTO_RE = re.compile(
    r"(timed out|timeout|connection refused|unreachable|reset by peer|handshake|"
    r"certificate|ssl|tls|protocol error|banner|eof|no response|socket)",
    re.I,
)
_SECRET_FIELDS = ("password", "secret", "passphrase", "community", "auth_pass", "priv_pass", "token", "private_key")


def _scrub(text: str, credentials: dict | None) -> str:
    cleaned = str(text or "").strip()
    if credentials:
        for key in _SECRET_FIELDS:
            val = credentials.get(key)
            if isinstance(val, str) and len(val) >= 3:
                cleaned = cleaned.replace(val, "***")
    return cleaned[:240]


def classify_error(err, protocol: str = "") -> str:
    """Map an exception or message into DSC-09's closed category set."""
    text = f"{type(err).__name__}: {err}" if isinstance(err, BaseException) else str(err or "")
    low = text.lower()
    if "unsupported" in low or "not supported" in low or "unknown protocol" in low:
        return "unsupported"
    if _PERM_RE.search(text) and "authentication failed" not in low:
        return "permission_error"
    if _AUTH_RE.search(text):
        return "auth_error"
    if _PROTO_RE.search(text):
        return "protocol_error"
    return "protocol_error" if protocol in SUPPORTED_PROTOCOLS else "unsupported"


def _validate_target(target: str) -> str:
    host = str(target or "").strip()
    if not host or len(host) > 253 or any(c.isspace() for c in host):
        raise ValueError("Provide a valid host address or hostname.")
    try:
        ipaddress.ip_address(host)
    except ValueError:
        if not re.match(r"^[A-Za-z0-9._-]+$", host):
            raise ValueError("Provide a valid host address or hostname.") from None
    return host


def _validate_inputs(protocol: str, credentials: dict) -> str | None:
    if protocol not in SUPPORTED_PROTOCOLS:
        return f"Unsupported protocol '{protocol}'. Supported: {', '.join(SUPPORTED_PROTOCOLS)}."
    if protocol == "snmpv2c" and not str(credentials.get("community") or "").strip():
        return "SNMPv2c requires an unsaved community string."
    if protocol == "snmpv3" and not str(credentials.get("username") or "").strip():
        return "SNMPv3 requires an unsaved username."
    if protocol == "ssh" and not str(credentials.get("username") or "").strip():
        return "SSH requires an unsaved username."
    return None


def _check_allowed_ranges(host: str, allowed_ranges) -> str | None:
    """Enforce DSC-01 approved literal IPv4 discovery ranges when supplied."""
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return "Target must be a literal IPv4 address inside an active approved discovery range."
    if ip.version != 4:
        return "Target must be an IPv4 address inside an active approved discovery range."
    in_range = False
    for rng in allowed_ranges:
        try:
            net = ipaddress.IPv4Network(rng["cidr"])
            excludes = [ipaddress.IPv4Network(x) for x in (rng.get("excludes") or ())]
        except (KeyError, TypeError, ValueError):
            continue
        if any(ip in ex for ex in excludes):
            return "Target is excluded by an active approved discovery range (DSC-01)."
        if ip in net:
            in_range = True
    if not in_range:
        return "Target is outside active approved discovery ranges (DSC-01)."
    return None


def preflight(target: str, *, protocol: str, credentials: dict | None = None, runner=None, allowed_ranges=None) -> dict:
    """Test unsaved credentials against *target* without storing any secret.

    When *runner* is supplied it is invoked as ``runner(host, protocol, creds)``
    and may return ``{"ok": bool, "category": str, "detail": str}`` or raise.
    Without *runner*, only validation is performed and execution reports
    ``unsupported`` so callers never mistake validation for a live test.
    """
    creds = dict(credentials or {})
    proto = str(protocol or "").strip().lower()
    try:
        host = _validate_target(target)
    except ValueError as exc:
        return {
            "ok": False,
            "category": "unsupported",
            "protocol": proto,
            "target": "",
            "detail": _scrub(str(exc), creds),
            "stored": False,
        }

    if allowed_ranges is not None:
        range_err = _check_allowed_ranges(host, allowed_ranges)
        if range_err:
            return {
                "ok": False,
                "category": "permission_error",
                "protocol": proto,
                "target": host,
                "detail": range_err,
                "stored": False,
            }

    input_err = _validate_inputs(proto, creds)
    if input_err:
        return {
            "ok": False,
            "category": "unsupported",
            "protocol": proto,
            "target": host,
            "detail": _scrub(input_err, creds),
            "stored": False,
        }

    if runner is None:
        return {
            "ok": False,
            "category": "unsupported",
            "protocol": proto,
            "target": host,
            "detail": "Live preflight runner is not attached for this protocol.",
            "stored": False,
        }

    try:
        res = runner(host, proto, creds)
    except Exception as exc:
        cat = classify_error(exc, proto)
        return {
            "ok": False,
            "category": cat,
            "protocol": proto,
            "target": host,
            "detail": _scrub(str(exc), creds),
            "stored": False,
        }

    if isinstance(res, dict):
        ok = bool(res.get("ok"))
        cat = "ok" if ok else res.get("category") or classify_error(res.get("detail", ""), proto)
        if cat not in CATEGORIES:
            cat = "protocol_error"
        detail = _scrub(res.get("detail") or ("Preflight passed." if ok else "Preflight failed."), creds)
    else:
        ok = bool(res)
        cat = "ok" if ok else "protocol_error"
        detail = "Preflight passed." if ok else "Preflight failed."

    return {
        "ok": ok,
        "category": cat,
        "protocol": proto,
        "target": host,
        "detail": detail,
        "stored": False,
    }


def _parse_port(raw, default: int) -> int:
    if raw is None or str(raw).strip() == "":
        return default
    try:
        port = int(str(raw).strip())
    except (TypeError, ValueError) as exc:
        raise ValueError("Port must be an integer between 1 and 65535.") from exc
    if not (1 <= port <= 65535):
        raise ValueError("Port must be between 1 and 65535.")
    return port


def _parse_timeout(raw, default: float) -> float:
    import math
    if raw is None or str(raw).strip() == "":
        return default
    try:
        val = float(str(raw).strip())
    except (TypeError, ValueError) as exc:
        raise ValueError("Timeout must be a positive number.") from exc
    if not math.isfinite(val) or val <= 0:
        raise ValueError("Timeout must be a finite positive number.")
    return max(1.0, min(10.0, val))


def _run_http(host: str, proto: str, creds: dict) -> dict:
    """Zero-dependency HTTP/HTTPS preflight using unsaved token/basic credentials."""
    import base64
    import http.client
    import ssl

    try:
        port = _parse_port(creds.get("port"), 443 if proto == "https" else 80)
        timeout = _parse_timeout(creds.get("timeout"), 5.0)
    except ValueError as exc:
        return {"ok": False, "category": "unsupported", "detail": str(exc)}
    req_path = str(creds.get("path") or "/")
    if not req_path.startswith("/") or "\r" in req_path or "\n" in req_path:
        return {"ok": False, "category": "unsupported", "detail": "Request path must start with '/' and contain no line breaks."}
    headers = {"User-Agent": "NetConfig-Preflight/1.0"}
    token = str(creds.get("token") or "").strip()
    user = str(creds.get("username") or "").strip()
    pw = str(creds.get("password") or "")
    if proto == "http" and (token or user or pw) and creds.get("allow_insecure_http") is not True:
        return {"ok": False, "category": "unsupported", "detail": "Refusing to send credentials over unencrypted HTTP; use HTTPS."}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    elif user:
        raw = f"{user}:{pw}".encode()
        headers["Authorization"] = "Basic " + base64.b64encode(raw).decode("ascii")
    conn = None
    try:
        if proto == "https":
            ctx = ssl.create_default_context()
            conn = http.client.HTTPSConnection(host, port=port, timeout=timeout, context=ctx)
        else:
            conn = http.client.HTTPConnection(host, port=port, timeout=timeout)
        conn.request("GET", req_path, headers=headers)
        resp = conn.getresponse()
        status = int(resp.status)
        resp.read(256)
        if status == 401:
            return {"ok": False, "category": "auth_error", "detail": f"HTTP {status} Unauthorized"}
        if status == 403:
            return {"ok": False, "category": "permission_error", "detail": f"HTTP {status} Forbidden"}
        if 200 <= status < 300:
            return {"ok": True, "category": "ok", "detail": f"HTTP {status} OK"}
        if 300 <= status < 400:
            return {"ok": False, "category": "auth_error", "detail": f"HTTP {status} redirect (e.g. login page); credentials not confirmed"}
        if status == 404:
            return {"ok": False, "category": "protocol_error", "detail": "HTTP 404 Not Found; endpoint not confirmed"}
        return {"ok": False, "category": "protocol_error", "detail": f"HTTP {status} unexpected response"}
    except Exception as exc:
        return {"ok": False, "category": classify_error(exc, proto), "detail": _scrub(str(exc), creds)}
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


def _run_ssh(host: str, proto: str, creds: dict) -> dict:
    """SSH check with unsaved values: a real login when a password is given.

    The login uses the controller's own known_hosts file and host-key policy
    (passed by the caller as ``known_hosts`` / ``host_key_policy``), so the
    device's host key is verified exactly as normal collection verifies it.
    The password goes to the SSH client through its prompt, never on argv or
    in the environment, and is not stored. Without a password only the SSH
    banner is checked.
    """
    import socket
    from .transport import AuthError, SSHTransport, TransportError

    try:
        port = _parse_port(creds.get("port"), 22)
        timeout = _parse_timeout(creds.get("timeout"), 5.0)
    except ValueError as exc:
        return {"ok": False, "category": "unsupported", "detail": str(exc)}
    password = str(creds.get("password") or "")
    if not password:
        try:
            with socket.create_connection((host, port), timeout=timeout) as sock:
                sock.settimeout(timeout)
                banner = sock.recv(128).decode("ascii", errors="replace").strip()
        except Exception as exc:
            return {"ok": False, "category": classify_error(exc, proto), "detail": _scrub(str(exc), creds)}
        if not banner.startswith("SSH-"):
            return {"ok": False, "category": "protocol_error", "detail": f"Unexpected banner on port {port}."}
        return {"ok": False, "category": "unsupported",
                "detail": f"SSH reachable ({banner[:48]}); enter a password to test the login."}
    known_hosts = creds.get("known_hosts") or None
    tp = SSHTransport(host, str(creds.get("username") or ""), port=port, password=password,
                      connect_timeout=int(timeout), command_timeout=int(timeout),
                      known_hosts=known_hosts, host_key_policy=str(creds.get("host_key_policy") or "accept-new"))
    try:
        tp.connect()
        return {"ok": True, "category": "ok", "detail": f"SSH login succeeded on port {port}."}
    except AuthError as exc:
        return {"ok": False, "category": "auth_error", "detail": _scrub(str(exc), creds)}
    except TransportError as exc:
        return {"ok": False, "category": classify_error(exc, proto), "detail": _scrub(str(exc), creds)}
    except Exception as exc:
        return {"ok": False, "category": classify_error(exc, proto), "detail": _scrub(str(exc), creds)}
    finally:
        try:
            tp.close()
        except Exception:
            pass


def _run_snmp(host: str, proto: str, creds: dict) -> dict:
    """Read-only SNMP sysObjectID probe using unsaved community/v3 settings."""
    try:
        from . import snmp as snmp_mod
    except Exception as exc:
        return {"ok": False, "category": "unsupported", "detail": f"SNMP module unavailable: {exc}"}
    try:
        port = _parse_port(creds.get("port"), 161)
        timeout = _parse_timeout(creds.get("timeout"), 3.0)
    except ValueError as exc:
        return {"ok": False, "category": "unsupported", "detail": str(exc)}
    try:
        oid = "1.3.6.1.2.1.1.2.0"
        if proto == "snmpv2c":
            community = str(creds.get("community") or "")
            vbs = snmp_mod.get_oids(host, [oid], port=port, version="v2c", community=community, timeout=timeout, retries=0)
        elif proto == "snmpv3":
            v3_params = {
                "user": str(creds.get("username") or ""),
                "auth_proto": str(creds.get("auth_proto") or ""),
                "auth_pass": str(creds.get("auth_pass") or ""),
                "priv_proto": str(creds.get("priv_proto") or ""),
                "priv_pass": str(creds.get("priv_pass") or ""),
            }
            vbs = snmp_mod.get_oids(host, [oid], port=port, version="v3", v3=v3_params, timeout=timeout, retries=0)
        else:
            return {"ok": False, "category": "unsupported", "detail": f"Unsupported SNMP protocol: {proto}."}
        val = dict(vbs).get(oid) if vbs else None
        if val is None:
            return {"ok": False, "category": "protocol_error", "detail": "SNMP response did not include sysObjectID."}
        return {"ok": True, "category": "ok", "detail": f"Read sysObjectID: {val}"}
    except Exception as exc:
        return {"ok": False, "category": classify_error(exc, proto), "detail": _scrub(str(exc), creds)}


def live_runner(host: str, proto: str, creds: dict) -> dict:
    """Dispatch unsaved preflight checks to built-in zero-dependency protocol runners."""
    if proto in ("http", "https"):
        return _run_http(host, proto, creds)
    if proto == "ssh":
        return _run_ssh(host, proto, creds)
    if proto in ("snmpv2c", "snmpv3"):
        return _run_snmp(host, proto, creds)
    return {"ok": False, "category": "unsupported", "detail": f"Unsupported protocol '{proto}'."}
