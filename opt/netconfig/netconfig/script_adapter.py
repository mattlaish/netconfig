"""ADP-24 controlled custom program sensors (central only).

Registration is a file-system act by the OS administrator, never a web action:
a program counts as registered only when it is a regular file (not a symlink)
directly inside the sensor directory, and both are owned by root and not
writable by group or others. The web console can only reference a registered
program by name with ``script-check=NAME``.

Each run: no shell, a minimal environment, the device address as the only
argument, cwd "/", stdin closed, its own process group, and limits of 10 s
wall time, 10 s CPU, 256 MiB address space, 64 open files, no file writes,
no core dump and 64 KiB of output (anything beyond ends the run). The program
must print one JSON object: {"status": "ok"|"warning"|"critical",
"value": number or null, "message": text}. Anything else is "invalid_output",
never healthy. No credentials are passed.
"""
import json
import math
import os
import re
import selectors
import signal
import stat
import subprocess
import time

PREFIX = "script-check="
DEFAULT_DIR = "/etc/netconfig/sensors.d"
MAX_CHECKS = 4
TIMEOUT = 10.0
MAX_OUTPUT = 65536
MAX_MESSAGE = 200
STATUSES = {"ok", "warning", "critical", "invalid_output", "unknown"}
_NAME = re.compile(r"[a-z0-9][a-z0-9._-]{0,63}")


def sensor_dir():
    return os.environ.get("NETCONFIG_SENSOR_DIR") or DEFAULT_DIR


def _trusted(st, *, directory):
    kind_ok = stat.S_ISDIR(st.st_mode) if directory else stat.S_ISREG(st.st_mode)
    return kind_ok and st.st_uid == 0 and not st.st_mode & (stat.S_IWGRP | stat.S_IWOTH)


def registered(name):
    """Absolute path of a registered program, or ValueError saying why not."""
    if not isinstance(name, str) or not _NAME.fullmatch(name):
        raise ValueError("Program names use lowercase letters, digits, '.', '_' or '-'.")
    base = sensor_dir()
    try:
        if not _trusted(os.lstat(base), directory=True):
            raise ValueError(f"{base} must be a root-owned directory not writable by group or others.")
        path = os.path.join(base, name)
        st = os.lstat(path)
    except FileNotFoundError:
        raise ValueError(f"No program named {name!r} is registered in {base}.") from None
    if not _trusted(st, directory=False) or not st.st_mode & stat.S_IXUSR:
        raise ValueError(f"{name!r} must be a root-owned executable file (not a symlink) not writable by group or others.")
    return path


def configured(dev, *, strict=False):
    names = [t[len(PREFIX):] for t in re.split(r"[,\s]+", str(dev.get("monitor_ports") or ""))
             if t.lower().startswith(PREFIX)]
    out = {}
    try:
        for name in names:
            if not _NAME.fullmatch(name) or ("script", name) in out:
                raise ValueError("Use script-check=NAME once per registered program.")
            if strict:
                registered(name)
            out[("script", name)] = name
        if len(out) > MAX_CHECKS:
            raise ValueError(f"At most {MAX_CHECKS} custom program sensors per device.")
    except ValueError:
        if strict:
            raise
        return {}
    return out


def _limits():
    import resource
    for name, value in (("RLIMIT_CPU", int(TIMEOUT)), ("RLIMIT_AS", 256 * 1024 * 1024), ("RLIMIT_NOFILE", 64),
                        ("RLIMIT_FSIZE", 0), ("RLIMIT_CORE", 0)):
        limit = getattr(resource, name, None)
        if limit is not None:
            resource.setrlimit(limit, (value, value))


def _no_constants(_):
    raise ValueError("NaN and Infinity are not allowed.")


def parse_output(text):
    """(status, value, message) from the program's JSON line; ValueError if not strict."""
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if len(lines) != 1:
        raise ValueError("Print exactly one JSON line.")
    data = json.loads(lines[0], parse_constant=_no_constants)
    if not isinstance(data, dict) or set(data) - {"status", "value", "message"} or data.get("status") not in {"ok", "warning", "critical"}:
        raise ValueError("Use status ok, warning or critical.")
    value = data.get("value")
    if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float))
                              or not math.isfinite(value) or abs(value) > 1e15):
        raise ValueError("value must be a finite number or null.")
    message = data.get("message", "")
    if not isinstance(message, str) or len(message) > MAX_MESSAGE or any(ord(c) < 32 for c in message):
        raise ValueError(f"message must be at most {MAX_MESSAGE} printable characters.")
    return data["status"], value, message


def run(path, host):
    """(returncode or None, stdout text, reason) under the documented limits."""
    proc = subprocess.Popen([path, str(host)], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, cwd="/", env={"PATH": "/usr/bin:/bin", "LANG": "C"},
                            start_new_session=True, preexec_fn=_limits, close_fds=True)
    out, reason = bytearray(), ""
    deadline = time.monotonic() + TIMEOUT
    with selectors.DefaultSelector() as sel:
        sel.register(proc.stdout, selectors.EVENT_READ)
        while True:
            left = deadline - time.monotonic()
            if left <= 0:
                reason = "TIMEOUT"
                break
            if not sel.select(left):
                continue
            chunk = os.read(proc.stdout.fileno(), 8192)
            if not chunk:
                break
            out += chunk
            if len(out) > MAX_OUTPUT:
                reason = "OUTPUT_TOO_LARGE"
                break
    if reason:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    try:
        code = proc.wait(timeout=2)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        code = proc.wait()
    proc.stdout.close()
    return (None if reason else code), bytes(out[:MAX_OUTPUT]).decode("utf-8", "replace"), reason


def collect(job):
    name = job.get("target")
    try:
        path = registered(name)
    except ValueError:
        return {"kind": "script", "target": name, "status": "unknown", "value": None, "detail": "NOT_REGISTERED"}
    try:
        code, text, reason = run(path, job["host"])
    except OSError:
        return {"kind": "script", "target": name, "status": "unknown", "value": None, "detail": "SCRIPT_START_FAILED"}
    if reason:
        return {"kind": "script", "target": name, "status": "unknown", "value": None, "detail": reason}
    try:
        status, value, message = parse_output(text)
    except (ValueError, TypeError):
        return {"kind": "script", "target": name, "status": "invalid_output", "value": None,
                "detail": f"exit={code}; invalid output"}
    return {"kind": "script", "target": name, "status": status,
            "value": None if value is None else float(value), "detail": message}


def validate(row, expected):
    status, value, detail = row.get("status"), row.get("value"), row.get("detail")
    if status not in STATUSES or row.get("target") != expected or not isinstance(detail, str) or len(detail) > MAX_MESSAGE:
        raise ValueError("Invalid custom program result.")
    if value is not None and (type(value) not in (int, float) or not math.isfinite(value) or abs(value) > 1e15):
        raise ValueError("Invalid custom program value.")
    if status in {"invalid_output", "unknown"} and value is not None:
        raise ValueError("Invalid custom program non-measurement.")
    return {"result": status, "value": None if value is None else float(value)}


def availability(status):
    return "up" if status in {"ok", "warning"} else "down" if status == "critical" else "unknown"


def manual(dev, *, manager=None):
    from .monitor_schedule import CheckProcess, jobs_for
    rows = []
    for job in jobs_for(dev):
        if job["kind"] != "script":
            continue
        process, complete = None, False
        try:
            launch = dict(job, hard_deadline=15)
            if manager is not None:
                from .monitor_schedule import worker_job
                launch = worker_job(manager, launch, "*")
            process = CheckProcess(launch)
            deadline = time.monotonic() + 16
            while not process.done() and time.monotonic() < deadline:
                time.sleep(.02)
            if not process.done() or process.expired:
                raise TimeoutError("Custom program worker deadline")
            out = process.result()
            if len(out) != 1 or out[0].get("kind") != "script" or out[0].get("target") != job["target"]:
                raise ValueError("Custom program worker identity mismatch")
            validate(out[0], job["expected"])
            rows.extend(out)
            complete = True
        except (OSError, ValueError, TimeoutError):
            rows.append({"kind": "script", "target": job["target"], "status": "unknown", "value": None,
                         "detail": "WORKER_FAILED"})
        finally:
            if process is not None and not complete:
                process.stop()
    return rows
