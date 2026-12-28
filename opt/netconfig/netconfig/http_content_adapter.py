"""ADP-08 HTTP content and JSON checks, central only.

A status code alone says the web server answered; it does not say the
application works. ``http-check=NAME`` fetches a path on the device and
asserts on what came back: expected status, text that must or must not
appear, and JSON values (``status == "ok"``, ``queue.depth < 100``). Up to two
numeric JSON values can be extracted as channels.

The request is defined in an OS-admin profile
``/etc/netconfig/http.d/NAME.json`` (``NETCONFIG_HTTP_CHECK_DIR`` override),
root-owned like the other adapter profiles and not readable by others,
because it may hold an API token. The token is sent as a header and never
appears in results, details or logs. The request always goes to the device
address (the profile holds a path, not a host), uses GET only, and never
follows redirects, so the token cannot be sent anywhere else.

Profile::

    {"path": "/api/health", "scheme": "https", "port": 8443,
     "verify_tls": true,
     "auth": {"bearer": "..."} | {"basic": ["user", "pass"]} | {"header": ["X-API-Key", "..."]},
     "expect_status": [200],        # default: any 2xx; redirects are not followed
     "contains": ["\\"db\\":\\"up\\""], "not_contains": ["maintenance"],
     "json": [{"path": "status", "op": "eq", "value": "ok"},
              {"path": "queue.depth", "op": "lt", "value": 100}],
     "extract": [{"path": "queue.depth"}, {"path": "workers.0.busy"}]}
"""
import base64
import http.client
import json
import math
import os
import re
import socket
import ssl
import stat
import time

from .monitor_diagnostics import exception_code

PREFIX = "http-check="
DEFAULT_DIR = "/etc/netconfig/http.d"
MAX_CHECKS = 8
TIMEOUT = 10.0
MAX_BODY = 1024 * 1024
MAX_ASSERTIONS = 8
MAX_EXTRACT = 2
STATUSES = {"match", "mismatch", "unreachable", "unknown"}
OPS = ("eq", "ne", "lt", "le", "gt", "ge", "exists", "contains")
_NAME = re.compile(r"[a-z0-9][a-z0-9._-]{0,63}")
_PATH_PART = re.compile(r"[A-Za-z0-9_$@:-]{1,64}")
_HEADER = re.compile(r"[A-Za-z0-9-]{1,64}")
_DETAIL = re.compile(r"http=(\d{3}); failed=(-|status|contains#\d|not_contains#\d|json#\d|body); "
                     r"v1=(-|-?\d+(?:\.\d+)?(?:e[+-]?\d+)?); v2=(-|-?\d+(?:\.\d+)?(?:e[+-]?\d+)?)")


def profile_dir():
    return os.environ.get("NETCONFIG_HTTP_CHECK_DIR") or DEFAULT_DIR


def _strings(value, field):
    if value is None:
        return []
    if (not isinstance(value, list) or len(value) > MAX_ASSERTIONS
            or not all(isinstance(v, str) and 1 <= len(v) <= 256 for v in value)):
        raise ValueError(f"{field} must be a list of up to {MAX_ASSERTIONS} strings (1-256 characters).")
    return value


def _json_path(text):
    if not isinstance(text, str) or not text or len(text) > 256:
        raise ValueError("JSON paths are dot-separated keys or list indexes, e.g. checks.0.state.")
    parts = text.split(".")
    if len(parts) > 16 or not all(_PATH_PART.fullmatch(p) for p in parts):
        raise ValueError("JSON paths are dot-separated keys or list indexes, e.g. checks.0.state.")
    return parts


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
        raise ValueError(f"No HTTP check profile {name!r} in {base}.") from None
    if (not stat.S_ISREG(st.st_mode) or st.st_uid != 0
            or st.st_mode & (stat.S_IWGRP | stat.S_IWOTH | stat.S_IROTH | stat.S_IXOTH) or st.st_size > 16384):
        raise ValueError(f"{name}.json must be a small root-owned file, not a symlink, with no access for others.")
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    allowed = {"path", "scheme", "port", "verify_tls", "auth", "expect_status", "contains", "not_contains", "json", "extract"}
    if not isinstance(data, dict) or set(data) - allowed:
        raise ValueError("HTTP check profile has unsupported fields.")
    req_path = data.get("path")
    if (not isinstance(req_path, str) or not req_path.startswith("/") or len(req_path) > 1024
            or any(c.isspace() or ord(c) < 32 for c in req_path) or req_path.startswith("//")):
        raise ValueError("path must start with / and contain no spaces (the host is always the device).")
    scheme = data.get("scheme", "https")
    if scheme not in ("http", "https"):
        raise ValueError("scheme must be http or https.")
    port = data.get("port", 443 if scheme == "https" else 80)
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError("port must be 1-65535.")
    verify = data.get("verify_tls", True)
    if type(verify) is not bool:
        raise ValueError("verify_tls must be true or false.")
    headers = {}
    auth = data.get("auth")
    if auth is not None:
        if not isinstance(auth, dict) or len(auth) != 1:
            raise ValueError("auth must be one of bearer, basic or header.")
        (kind, value), = auth.items()
        if kind == "bearer" and isinstance(value, str) and 1 <= len(value) <= 4096 and value.isprintable():
            headers["Authorization"] = "Bearer " + value
        elif (kind == "basic" and isinstance(value, list) and len(value) == 2
              and all(isinstance(v, str) and len(v) <= 256 and v.isprintable() for v in value) and ":" not in value[0]):
            headers["Authorization"] = "Basic " + base64.b64encode(f"{value[0]}:{value[1]}".encode()).decode()
        elif (kind == "header" and isinstance(value, list) and len(value) == 2 and isinstance(value[0], str)
              and _HEADER.fullmatch(value[0]) and value[0].lower() not in {"host", "content-length", "transfer-encoding", "connection"}
              and isinstance(value[1], str) and 1 <= len(value[1]) <= 4096 and value[1].isprintable()):
            headers[value[0]] = value[1]
        else:
            raise ValueError("auth must be {\"bearer\": TOKEN}, {\"basic\": [USER, PASSWORD]} or {\"header\": [NAME, VALUE]}.")
    expect = data.get("expect_status")
    if expect is not None:
        if isinstance(expect, int) and not isinstance(expect, bool):
            expect = [expect]
        if (not isinstance(expect, list) or not 1 <= len(expect) <= 8
                or not all(type(c) is int and 100 <= c <= 599 for c in expect)):
            raise ValueError("expect_status must be a status code or a list of up to 8 codes.")
    assertions = data.get("json") or []
    if not isinstance(assertions, list) or len(assertions) > MAX_ASSERTIONS:
        raise ValueError(f"json must be a list of up to {MAX_ASSERTIONS} assertions.")
    checks = []
    for a in assertions:
        if not isinstance(a, dict) or set(a) - {"path", "op", "value"} or a.get("op", "eq") not in OPS:
            raise ValueError("Each json assertion is {path, op, value}; op is one of " + ", ".join(OPS) + ".")
        op = a.get("op", "eq")
        if op != "exists" and "value" not in a:
            raise ValueError(f"json assertion {a.get('path')!r} needs a value.")
        value = a.get("value")
        if op in ("lt", "le", "gt", "ge") and (type(value) not in (int, float) or not math.isfinite(value)):
            raise ValueError("lt/le/gt/ge compare numbers.")
        if op == "contains" and not isinstance(value, str):
            raise ValueError("contains compares text.")
        if isinstance(value, (dict, list)) or (isinstance(value, str) and len(value) > 256):
            raise ValueError("json assertion values are short text, numbers, true/false or null.")
        checks.append((_json_path(a.get("path")), op, value))
    extract = data.get("extract") or []
    if not isinstance(extract, list) or len(extract) > MAX_EXTRACT or not all(
            isinstance(e, dict) and set(e) == {"path"} for e in extract):
        raise ValueError(f"extract is a list of up to {MAX_EXTRACT} {{\"path\": ...}} entries.")
    return {"path": req_path, "scheme": scheme, "port": port, "verify_tls": verify, "headers": headers,
            "expect_status": expect, "contains": _strings(data.get("contains"), "contains"),
            "not_contains": _strings(data.get("not_contains"), "not_contains"), "json": checks,
            "extract": [_json_path(e["path"]) for e in extract]}


def configured(dev, *, strict=False):
    names = [t[len(PREFIX):] for t in re.split(r"[,\s]+", str(dev.get("monitor_ports") or ""))
             if t.lower().startswith(PREFIX)]
    out = {}
    try:
        for name in names:
            if not _NAME.fullmatch(name) or ("http_content", name) in out:
                raise ValueError("Use http-check=NAME once per HTTP check profile.")
            if strict:
                load_profile(name)
            out[("http_content", name)] = name
        if len(out) > MAX_CHECKS:
            raise ValueError(f"At most {MAX_CHECKS} HTTP content checks per device.")
    except ValueError:
        if strict:
            raise
        return {}
    return out


_MISSING = object()


def lookup(doc, parts):
    for part in parts:
        if isinstance(doc, dict):
            if part not in doc:
                return _MISSING
            doc = doc[part]
        elif isinstance(doc, list) and part.isdigit():
            index = int(part)
            if index >= len(doc):
                return _MISSING
            doc = doc[index]
        else:
            return _MISSING
    return doc


def _number(value):
    return type(value) in (int, float) and math.isfinite(value)


def holds(actual, op, expected):
    if actual is _MISSING:
        return False
    if op == "exists":
        return True
    if op == "eq":
        if isinstance(actual, bool) or isinstance(expected, bool):
            return actual is expected       # true is not 1
        if _number(actual) and _number(expected):
            return actual == expected       # 12 equals 12.0
        return type(actual) is type(expected) and actual == expected
    if op == "ne":
        return not holds(actual, "eq", expected)
    if op == "contains":
        return isinstance(actual, str) and expected in actual
    if not _number(actual):
        return False
    return {"lt": actual < expected, "le": actual <= expected,
            "gt": actual > expected, "ge": actual >= expected}[op]


def evaluate(profile, status, body):
    """(verdict, failed, extracted) for a received response."""
    failed = "-"
    expect = profile["expect_status"]
    # Default 2xx: a redirect from a health URL is usually a login page.
    if (status not in expect) if expect else not 200 <= status < 300:
        failed = "status"
    text = body.decode("utf-8", "replace")
    if failed == "-":
        for i, needle in enumerate(profile["contains"]):
            if needle not in text:
                failed = f"contains#{i + 1}"
                break
    if failed == "-":
        for i, needle in enumerate(profile["not_contains"]):
            if needle in text:
                failed = f"not_contains#{i + 1}"
                break
    doc = _MISSING
    if profile["json"] or profile["extract"]:
        try:
            doc = json.loads(text)
        except (ValueError, RecursionError):
            doc = _MISSING
    if failed == "-" and profile["json"]:
        if doc is _MISSING:
            failed = "body"
        else:
            for i, (parts, op, value) in enumerate(profile["json"]):
                if not holds(lookup(doc, parts), op, value):
                    failed = f"json#{i + 1}"
                    break
    extracted = []
    for parts in profile["extract"]:
        value = lookup(doc, parts) if doc is not _MISSING else _MISSING
        if isinstance(value, bool):
            value = int(value)
        extracted.append(float(value) if _number(value) and abs(value) <= 1e15 else None)
    return ("match" if failed == "-" else "mismatch"), failed, extracted


def _format(value):
    return "-" if value is None else repr(float(value))


def collect(job):
    name, host = job.get("target"), str(job.get("host") or "")
    try:
        profile = load_profile(name)
    except (ValueError, OSError):
        return {"kind": "http_content", "target": name, "status": "unknown", "value": None, "detail": "PROFILE_UNAVAILABLE"}
    connect = host.strip("[]")
    cls = http.client.HTTPSConnection if profile["scheme"] == "https" else http.client.HTTPConnection
    kwargs = {"timeout": TIMEOUT}
    if profile["scheme"] == "https":
        kwargs["context"] = (ssl.create_default_context() if profile["verify_tls"]
                             else ssl._create_unverified_context())
    start = time.monotonic()
    conn = cls(connect, profile["port"], **kwargs)
    try:
        conn.request("GET", profile["path"], headers={
            **profile["headers"], "User-Agent": "netconfig-http-check", "Accept": "application/json, text/*"})
        resp = conn.getresponse()
        body = resp.read(MAX_BODY + 1)
        status = resp.status
    except ssl.SSLCertVerificationError:
        return {"kind": "http_content", "target": name, "status": "unknown", "value": None, "detail": "TLS_VERIFY_FAILED"}
    except (OSError, http.client.HTTPException, socket.timeout, UnicodeError) as exc:
        return {"kind": "http_content", "target": name, "status": "unreachable", "value": None,
                "detail": exception_code(exc) if isinstance(exc, OSError) else "RESPONSE_INVALID"}
    finally:
        conn.close()
    elapsed = round((time.monotonic() - start) * 1000, 1)
    if len(body) > MAX_BODY:
        return {"kind": "http_content", "target": name, "status": "unknown", "value": None, "detail": "BODY_TOO_LARGE"}
    verdict, failed, extracted = evaluate(profile, status, body)
    v1, v2 = (extracted + [None, None])[:2]
    return {"kind": "http_content", "target": name, "status": verdict, "value": elapsed,
            "detail": f"http={status}; failed={failed}; v1={_format(v1)}; v2={_format(v2)}"}


def _value(text):
    return None if text == "-" else float(text)


def validate(row, expected):
    status, value, detail = row.get("status"), row.get("value"), row.get("detail") or ""
    if status not in STATUSES or row.get("target") != expected or not isinstance(detail, str) or len(detail) > 160:
        raise ValueError("Invalid HTTP content check result.")
    empty = {"latency_ms": None, "status_code": None, "value_1": None, "value_2": None}
    if status in {"unknown", "unreachable"}:
        if value is not None or len(detail) > 64:
            raise ValueError("Invalid HTTP content non-measurement.")
        return empty
    m = _DETAIL.fullmatch(detail)
    if not m or type(value) not in (int, float) or not 0 <= value <= 60000:
        raise ValueError("Invalid HTTP content measurement.")
    if (status == "match") != (m.group(2) == "-"):
        raise ValueError("HTTP content verdict contradicts its detail.")
    code = int(m.group(1))
    if not 100 <= code <= 599:
        raise ValueError("Invalid HTTP status.")
    v1, v2 = _value(m.group(3)), _value(m.group(4))
    if any(v is not None and (not math.isfinite(v) or abs(v) > 1e15) for v in (v1, v2)):
        raise ValueError("Invalid extracted value.")
    return {"latency_ms": float(value), "status_code": code, "value_1": v1, "value_2": v2}


def availability(status):
    return "up" if status == "match" else "down" if status in {"mismatch", "unreachable"} else "unknown"


def failure_text(detail):
    """Operator wording for a mismatch; never includes response content."""
    m = _DETAIL.fullmatch(detail or "")
    if not m or m.group(2) == "-":
        return ""
    failed = m.group(2)
    if failed == "status":
        return f"Unexpected HTTP status {m.group(1)}."
    if failed == "body":
        return "Response is not valid JSON."
    kind, _, index = failed.partition("#")
    return {"contains": f"Required text #{index} not found.",
            "not_contains": f"Forbidden text #{index} found.",
            "json": f"JSON assertion #{index} failed."}[kind]


def manual(dev, *, manager=None):
    from .monitor_schedule import CheckProcess, jobs_for
    rows = []
    for job in jobs_for(dev):
        if job["kind"] != "http_content":
            continue
        process, complete = None, False
        try:
            launch = dict(job, hard_deadline=TIMEOUT + 5)
            if manager is not None:
                from .monitor_schedule import worker_job
                launch = worker_job(manager, launch, "*")
            process = CheckProcess(launch)
            deadline = time.monotonic() + TIMEOUT + 6
            while not process.done() and time.monotonic() < deadline:
                time.sleep(.02)
            if not process.done() or process.expired:
                raise TimeoutError("HTTP content worker deadline")
            out = process.result()
            if len(out) != 1 or out[0].get("kind") != "http_content" or out[0].get("target") != job["target"]:
                raise ValueError("HTTP content worker identity mismatch")
            validate(out[0], job["expected"])
            rows.extend(out)
            complete = True
        except (OSError, ValueError, TimeoutError):
            rows.append({"kind": "http_content", "target": job["target"], "status": "unknown", "value": None,
                         "detail": "WORKER_FAILED"})
        finally:
            if process is not None and not complete:
                process.stop()
    return rows
