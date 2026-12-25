"""ADP-22 read-only Kubernetes cluster health (central only).

Access is configured by the OS administrator, never in the web console: a
profile ``/etc/netconfig/kubernetes.d/NAME.json`` (overridable with
``NETCONFIG_K8S_DIR``) holding {"server": "https://host:6443", "token": "...",
"ca_file": optional path, "namespace": optional}. The directory and file must
be root-owned and not writable by group or others; the file must not be
readable by others. A device references it with ``k8s-check=NAME`` and the
server host must equal the device address, so a profile cannot be pointed at
another device. Only GET requests; only counts are kept (nodes Ready, unavailable
Deployments, problem pods) so a large cluster cannot create unbounded sensors.
"""
import ipaddress
import json
import os
import re
import ssl
import stat
import time
import urllib.error
import urllib.parse
import urllib.request

from .monitor_diagnostics import exception_code

PREFIX = "k8s-check="
DEFAULT_DIR = "/etc/netconfig/kubernetes.d"
MAX_CHECKS = 4
TIMEOUT = 5.0
PAGE = 500
MAX_BODY = 8 * 1024 * 1024
STATUSES = {"normal", "degraded", "abnormal", "unreachable", "unknown"}
_NAME = re.compile(r"[a-z0-9][a-z0-9._-]{0,63}")
_DETAIL = re.compile(r"nodes=([0-9]{1,5})/([0-9]{1,5}); deployments_unavailable=([0-9]{1,5})/([0-9]{1,5}); "
                     r"problem_pods=([0-9]{1,5}); truncated=(yes|no)")


def profile_dir():
    return os.environ.get("NETCONFIG_K8S_DIR") or DEFAULT_DIR


def _host(value):
    value = str(value or "").strip().strip("[]").lower()
    try:
        return str(ipaddress.ip_address(value))
    except ValueError:
        return value.rstrip(".")


def load_profile(name, device_host):
    """Validated profile dict, or ValueError saying why it cannot be used."""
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
        raise ValueError(f"No Kubernetes profile {name!r} in {base}.") from None
    if (not stat.S_ISREG(st.st_mode) or st.st_uid != 0
            or st.st_mode & (stat.S_IWGRP | stat.S_IWOTH | stat.S_IROTH | stat.S_IXOTH)):
        raise ValueError(f"{name}.json must be a root-owned file, not a symlink, with no access for others.")
    if st.st_size > 65536:
        raise ValueError("Kubernetes profile too large.")
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict) or set(data) - {"server", "token", "ca_file", "namespace"}:
        raise ValueError("Kubernetes profile has unsupported fields.")
    url = urllib.parse.urlsplit(str(data.get("server") or ""))
    token = data.get("token")
    if url.scheme != "https" or not url.hostname or url.path not in ("", "/") or url.query or url.username:
        raise ValueError("server must be https://HOST[:PORT].")
    if not isinstance(token, str) or not 8 <= len(token) <= 8192 or any(c.isspace() for c in token):
        raise ValueError("token must be a single bearer token.")
    if _host(url.hostname) != _host(device_host):
        raise ValueError("The profile's server host must equal the device address.")
    namespace = data.get("namespace")
    if namespace is not None and (not isinstance(namespace, str) or not re.fullmatch(r"[a-z0-9]([-a-z0-9]{0,61}[a-z0-9])?", namespace)):
        raise ValueError("namespace must be a Kubernetes namespace name.")
    ca = data.get("ca_file")
    if ca is not None and (not isinstance(ca, str) or not os.path.isabs(ca)):
        raise ValueError("ca_file must be an absolute path.")
    return {"server": f"https://{url.netloc}", "token": token, "ca_file": ca, "namespace": namespace}


def configured(dev, *, strict=False):
    names = [t[len(PREFIX):] for t in re.split(r"[,\s]+", str(dev.get("monitor_ports") or ""))
             if t.lower().startswith(PREFIX)]
    out = {}
    try:
        for name in names:
            if not _NAME.fullmatch(name) or ("k8s", name) in out:
                raise ValueError("Use k8s-check=NAME once per Kubernetes profile.")
            if strict:
                load_profile(name, dev.get("host"))
            out[("k8s", name)] = name
        if len(out) > MAX_CHECKS:
            raise ValueError(f"At most {MAX_CHECKS} Kubernetes checks per device.")
    except ValueError:
        if strict:
            raise
        return {}
    return out


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect could carry the bearer token to another host: refuse it."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, "redirect refused", headers, fp)


def _opener(context):
    # No proxy (the token must go straight to the API server) and no redirects.
    return urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect(),
                                       urllib.request.HTTPSHandler(context=context))


def _get(profile, path, opener):
    req = urllib.request.Request(profile["server"] + path, method="GET",
                                 headers={"Authorization": "Bearer " + profile["token"], "Accept": "application/json"})
    with opener.open(req, timeout=TIMEOUT) as resp:
        body = resp.read(MAX_BODY + 1)
    if len(body) > MAX_BODY:
        raise ValueError("Kubernetes response too large")
    data = json.loads(body)
    if not isinstance(data, dict) or not isinstance(data.get("items"), list):
        raise ValueError("Not a Kubernetes list")
    return data["items"], bool((data.get("metadata") or {}).get("continue"))


def _ready(node):
    return any(c.get("type") == "Ready" and c.get("status") == "True"
               for c in ((node.get("status") or {}).get("conditions") or []) if isinstance(c, dict))


def _unavailable(dep):
    want = (dep.get("spec") or {}).get("replicas", 1)
    have = (dep.get("status") or {}).get("availableReplicas") or 0
    return isinstance(want, int) and isinstance(have, int) and have < want


def summarize(nodes, deployments, pods, truncated):
    ready = sum(1 for n in nodes if isinstance(n, dict) and _ready(n))
    unavailable = sum(1 for d in deployments if isinstance(d, dict) and _unavailable(d))
    problems = len(pods)
    status = ("abnormal" if ready < len(nodes) or not nodes or unavailable
              else "degraded" if problems else "normal")
    detail = (f"nodes={ready}/{len(nodes)}; deployments_unavailable={unavailable}/{len(deployments)}; "
              f"problem_pods={problems}; truncated={'yes' if truncated else 'no'}")
    return status, detail


def collect(job):
    name = job.get("target")
    try:
        profile = load_profile(name, job.get("host"))
    except (ValueError, OSError):
        return {"kind": "k8s", "target": name, "status": "unknown", "value": None, "detail": "PROFILE_UNAVAILABLE"}
    try:
        context = ssl.create_default_context(cafile=profile["ca_file"]) if profile["ca_file"] else ssl.create_default_context()
    except (OSError, ssl.SSLError):
        return {"kind": "k8s", "target": name, "status": "unknown", "value": None, "detail": "CA_UNAVAILABLE"}
    opener = _opener(context)
    scope = f"/namespaces/{profile['namespace']}" if profile["namespace"] else ""
    start = time.monotonic()
    try:
        nodes, t1 = _get(profile, f"/api/v1/nodes?limit={PAGE}", opener)
        deployments, t2 = _get(profile, f"/apis/apps/v1{scope}/deployments?limit={PAGE}", opener)
        selector = urllib.parse.quote("status.phase!=Running,status.phase!=Succeeded", safe="=,!")
        pods, t3 = _get(profile, f"/api/v1{scope}/pods?limit={PAGE}&fieldSelector={selector}", opener)
    except urllib.error.HTTPError as exc:
        code = "AUTH_FAILED" if exc.code in (401, 403) else f"HTTP_{exc.code}"
        return {"kind": "k8s", "target": name, "status": "unknown", "value": None, "detail": code}
    except (ValueError, json.JSONDecodeError):
        return {"kind": "k8s", "target": name, "status": "unknown", "value": None, "detail": "RESPONSE_INVALID"}
    except (urllib.error.URLError, OSError) as exc:
        reason = exc.reason if isinstance(getattr(exc, "reason", None), BaseException) else exc
        return {"kind": "k8s", "target": name, "status": "unreachable", "value": None, "detail": exception_code(reason)}
    status, detail = summarize(nodes, deployments, pods, t1 or t2 or t3)
    return {"kind": "k8s", "target": name, "status": status,
            "value": round((time.monotonic() - start) * 1000, 1), "detail": detail}


def validate(row, expected):
    status, value, detail = row.get("status"), row.get("value"), row.get("detail") or ""
    if status not in STATUSES or row.get("target") != expected:
        raise ValueError("Invalid Kubernetes check result.")
    if status in {"unknown", "unreachable"}:
        if value is not None or not isinstance(detail, str) or len(detail) > 64:
            raise ValueError("Invalid Kubernetes non-measurement.")
        return {"latency_ms": None, "nodes_ready": None, "nodes_total": None,
                "deployments_unavailable": None, "problem_pods": None}
    m = _DETAIL.fullmatch(detail)
    if not m or type(value) not in (int, float) or not 0 <= value <= 60000:
        raise ValueError("Invalid Kubernetes measurement.")
    ready, total, unavailable, deployments, problems = (int(m.group(i)) for i in range(1, 6))
    expected_status = ("abnormal" if ready < total or not total or unavailable
                       else "degraded" if problems else "normal")
    if ready > total or unavailable > deployments or status != expected_status:
        raise ValueError("Kubernetes verdict contradicts its counts.")
    return {"latency_ms": float(value), "nodes_ready": ready, "nodes_total": total,
            "deployments_unavailable": unavailable, "problem_pods": problems}


def availability(status):
    return "up" if status in {"normal", "degraded"} else "down" if status in {"abnormal", "unreachable"} else "unknown"


def manual(dev, *, manager=None):
    from .monitor_schedule import CheckProcess, jobs_for
    rows = []
    for job in jobs_for(dev):
        if job["kind"] != "k8s":
            continue
        process, complete = None, False
        try:
            launch = dict(job, hard_deadline=20)
            if manager is not None:
                from .monitor_schedule import worker_job
                launch = worker_job(manager, launch, "*")
            process = CheckProcess(launch)
            deadline = time.monotonic() + 21
            while not process.done() and time.monotonic() < deadline:
                time.sleep(.02)
            if not process.done() or process.expired:
                raise TimeoutError("Kubernetes worker deadline")
            out = process.result()
            if len(out) != 1 or out[0].get("kind") != "k8s" or out[0].get("target") != job["target"]:
                raise ValueError("Kubernetes worker identity mismatch")
            validate(out[0], job["expected"])
            rows.extend(out)
            complete = True
        except (OSError, ValueError, TimeoutError):
            rows.append({"kind": "k8s", "target": job["target"], "status": "unknown", "value": None,
                         "detail": "WORKER_FAILED"})
        finally:
            if process is not None and not complete:
                process.stop()
    return rows
