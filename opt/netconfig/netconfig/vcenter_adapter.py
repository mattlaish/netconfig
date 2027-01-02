"""ADP-15 explicit vCenter read-only resources, central controller only (SQLite or PostgreSQL).

OS-admin session credential and exact resource binding; no login, discovery,
redirects, arbitrary URL or management operations. API observation only.
"""
import http.client
import json
import math
import os
import re
import ssl
import time
import uuid
from .monitor_diagnostics import accepted_unknown_detail, exception_code, http_reason

PREFIX = "vcenter-read="
KIND = "vcenter"
MAX_BODY = 262144
ALIAS = re.compile(r"[A-Z][A-Z0-9_]{0,31}", re.ASCII)
REV = re.compile(r"[A-Z0-9_]{1,24}", re.ASCII)
NAME = re.compile(r"[A-Za-z0-9_.-]{1,128}", re.ASCII)
HOST = re.compile(r"[A-Za-z0-9][A-Za-z0-9.-]{0,252}", re.ASCII)
IDS = {"vm": r"vm-[0-9]{1,20}", "host": r"host-[0-9]{1,20}",
       "datastore": r"datastore-[0-9]{1,20}"}
POWER = {"POWERED_ON", "POWERED_OFF", "SUSPENDED"}
CONNECTION = {"CONNECTED", "DISCONNECTED", "NOT_RESPONDING"}
FIELDS = ("resource_state", "cpu_count", "memory_mib", "free_gib")


def identity(value):
    if not isinstance(value, str):
        return None
    parts = value.split("@")
    if len(parts) != 5:
        return None
    alias, kind, resource, revision, pin = parts
    if not ALIAS.fullmatch(alias) or kind not in IDS or not re.fullmatch(IDS[kind], resource) or not REV.fullmatch(revision):
        return None
    if kind == "vm":
        try:
            if str(uuid.UUID(pin)) != pin:
                return None
        except ValueError:
            return None
    elif not NAME.fullmatch(pin):
        return None
    return tuple(parts)

def target_for(ident):
    return "vcenter/" + ident[1] + "/" + ident[2]

def configured(dev, *, strict=False):
    values = [t[len(PREFIX):] for t in re.split(r"[,\s]+", str(dev.get("monitor_ports") or ""))
              if t.lower().startswith(PREFIX)]
    if not values:
        return {}
    identities = [identity(value) for value in values]
    if (len(values) > 16 or not all(identities)
            or not HOST.fullmatch(str(dev.get("host") or ""))
            or len({ident[0] for ident in identities}) != len(values)
            or len({target_for(ident) for ident in identities}) != len(values)):
        if strict:
            raise ValueError("vCenter requires a hostname and 1..16 distinct vcenter-read=ALIAS@kind@resource@REVISION@identity settings.")
        return {}
    return {(KIND, target_for(ident)): value for ident,value in zip(identities,values, strict=False)}

def isolate_worker_env(env, job):
    """Only the exact admitted vCenter worker inherits its new session secret."""
    ident = identity(job.get("expected")) if job.get("kind") == KIND else None
    allowed = ("NETCONFIG_VCENTER_SESSION_" + ident[0]
               if ident and job.get("target") == target_for(ident)
               and admitted(job.get("host"),job["expected"]) else None)
    for key in tuple(env):
        if key.startswith("NETCONFIG_VCENTER_SESSION_") and key != allowed:
            del env[key]

def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate key.")
        result[key] = value
    return result

def _credential(host, expected):
    ident = identity(expected)
    raw = os.environ.get("NETCONFIG_VCENTER_BINDINGS", "")
    if not ident or not isinstance(host, str) or not HOST.fullmatch(host) or len(raw) > 16384:
        return None
    try:
        bindings = json.loads(raw, object_pairs_hook=_unique)
        if not isinstance(bindings, dict) or len(bindings) > 64:
            return None
        for alias, binding in bindings.items():
            if (not ALIAS.fullmatch(alias) or not isinstance(binding, dict)
                    or set(binding) != {"host", "profile"}
                    or not isinstance(binding["host"], str) or not HOST.fullmatch(binding["host"])
                    or not identity(binding["profile"]) or identity(binding["profile"])[0] != alias):
                return None
        if bindings.get(ident[0]) != {"host": host, "profile": expected}:
            return None
        token = os.environ.get("NETCONFIG_VCENTER_SESSION_" + ident[0], "")
        if not re.fullmatch(r"[A-Za-z0-9._~-]{1,2048}", token, re.ASCII):
            return None
        return token
    except (ValueError, TypeError, RecursionError):
        return None

def admitted(host, expected):
    return _credential(host, expected) is not None

def unknown(target, code=""):
    return {"kind": KIND, "target": target, "status": "unknown", "value": None, "detail": code}

def _integer(value, maximum):
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError("Invalid resource measurement.")
    return value

def _nullable_int(value, maximum):
    return None if value is None else _integer(value, maximum)

def _measure(payload, ident):
    _, kind, resource, _, pin = ident
    if kind == "host":
        if not isinstance(payload, list) or len(payload) != 1 or not isinstance(payload[0], dict):
            raise ValueError("Invalid host response.")
        row = payload[0]
        if row.get("host") != resource or row.get("name") != pin or row.get("connection_state") not in CONNECTION:
            raise ValueError("Host identity or state mismatch.")
        state = row["connection_state"]
        if state == "CONNECTED":
            power = row.get("power_state")
            if power not in {"POWERED_ON", "POWERED_OFF", "STANDBY", "UNKNOWN"}:
                raise ValueError("Invalid host power state.")
            state = "CONNECTED_ON" if power == "POWERED_ON" else "CONNECTED_OFF" if power in {"POWERED_OFF", "STANDBY"} else "UNKNOWN"
        return {"resource_state": state, "cpu_count": None, "memory_mib": None, "free_gib": None}
    if not isinstance(payload, dict):
        raise ValueError("Invalid resource response.")
    if kind == "vm":
        if payload.get("identity", {}).get("instance_uuid") != pin or payload.get("power_state") not in POWER:
            raise ValueError("VM identity or power mismatch.")
        cpu = _nullable_int(payload.get("cpu", {}).get("count"), 65536)
        memory = _nullable_int(payload.get("memory", {}).get("size_mib"), 10**12)
        return {"resource_state": payload["power_state"], "cpu_count": cpu,
                "memory_mib": memory, "free_gib": None}
    if payload.get("name") != pin or type(payload.get("accessible")) is not bool:
        raise ValueError("Datastore identity or accessibility mismatch.")
    free = _nullable_int(payload.get("free_space"), 2**63-1)
    return {"resource_state": "ACCESSIBLE" if payload["accessible"] else "INACCESSIBLE",
            "cpu_count": None, "memory_mib": None, "free_gib": None if free is None or not payload["accessible"] else round(free/2**30, 6)}

def _status(kind, state):
    allowed = {"vm": POWER, "host": {"CONNECTED_ON", "CONNECTED_OFF", "DISCONNECTED", "NOT_RESPONDING", "UNKNOWN"},
               "datastore": {"ACCESSIBLE", "INACCESSIBLE"}}[kind]
    if state not in allowed:
        raise ValueError("Invalid resource state.")
    return "unknown" if state == "UNKNOWN" else "normal" if state in {"POWERED_ON", "CONNECTED_ON", "ACCESSIBLE"} else "abnormal"

def validate(result, expected):
    ident = identity(expected)
    if not ident or result.get("target") != target_for(ident) or result.get("kind") != KIND:
        raise ValueError("Invalid vCenter identity.")
    status, value, detail = result.get("status"), result.get("value"), result.get("detail")
    if status == "unknown" and value is None and accepted_unknown_detail(detail):
        return {"latency_ms": None, **dict.fromkeys(FIELDS)}
    if status not in {"normal", "abnormal"} or type(value) not in (int,float) or not math.isfinite(value) or not 0 <= value <= 10000:
        raise ValueError("Invalid vCenter measurement.")
    try:
        data = json.loads(detail, object_pairs_hook=_unique)
        if not isinstance(data, dict) or set(data) != set(FIELDS) or _status(ident[1], data["resource_state"]) != status:
            raise ValueError
        _nullable_int(data["cpu_count"],65536)
        _nullable_int(data["memory_mib"],10**12)
        free=data["free_gib"]
        if free is not None and (type(free) not in (int,float) or not math.isfinite(free) or not 0 <= free <= 2**33):
            raise ValueError
        if (ident[1] != "vm" and (data["cpu_count"] is not None or data["memory_mib"] is not None)) or (ident[1] != "datastore" and free is not None) or (data["resource_state"]=="INACCESSIBLE" and free is not None):
            raise ValueError
        if detail != json.dumps(data,sort_keys=True,separators=(",",":"),allow_nan=False):
            raise ValueError
    except (TypeError, ValueError, KeyError, RecursionError):
        raise ValueError("Invalid vCenter evidence.") from None
    return {"latency_ms":value, **data}

def collect(job):
    ident = identity(job.get("expected"))
    if not ident or job.get("target") != target_for(ident):
        raise ValueError("Invalid vCenter job.")
    target = job["target"]
    token = _credential(job.get("host"), job["expected"])
    if token is None:
        return unknown(target,"AUTH_FAILED")
    _, kind, resource, _, _ = ident
    path = "/api/vcenter/host?hosts=" + resource if kind == "host" else "/api/vcenter/" + kind + "/" + resource
    conn = None
    try:
        start = time.monotonic()
        ctx = ssl.create_default_context()
        conn = http.client.HTTPSConnection(job["host"], 443, timeout=3, context=ctx)
        conn.request("GET", path, headers={"Accept":"application/json","vmware-api-session-id":token})
        response = conn.getresponse()
        if response.status != 200 or response.getheader("Content-Type","").split(";")[0].strip().lower() != "application/json":
            return unknown(target,http_reason(response.status))
        body = response.read(MAX_BODY+1)
        elapsed = (time.monotonic()-start)*1000
        if len(body)>MAX_BODY or not 0<=elapsed<=10000:
            return unknown(target,"RESPONSE_INVALID")
        data = _measure(json.loads(body,object_pairs_hook=_unique), ident)
        status = _status(kind, data["resource_state"])
        if status == "unknown":
            return unknown(target,"RESPONSE_INVALID")
        row = {"kind":KIND,"target":target,"status":status,"value":round(elapsed,3),
               "detail":json.dumps(data,sort_keys=True,separators=(",",":"),allow_nan=False)}
        validate(row,job["expected"])
        return row
    except (OSError, ValueError, TypeError, AttributeError, KeyError, RecursionError, http.client.HTTPException) as exc:
        return unknown(target,exception_code(exc))
    finally:
        if conn is not None:
            conn.close()

def manual(dev, *, manager=None):
    from .monitor_schedule import CheckProcess, jobs_for
    rows=[]
    for job in jobs_for(dev):
        if job["kind"]!=KIND:
            continue
        process=None
        complete=False
        try:
            launch = dict(job, hard_deadline=10)
            if manager is not None:
                from .monitor_schedule import worker_job
                launch = worker_job(manager, launch, "*")
            process = CheckProcess(launch)
            deadline=time.monotonic()+11
            while not process.done() and time.monotonic()<deadline:
                time.sleep(.02)
            if not process.done() or process.expired:
                raise TimeoutError("vCenter worker deadline")
            result=process.result()
            if len(result)!=1:
                raise ValueError("vCenter worker result count")
            validate(result[0],job["expected"])
            rows.extend(result)
            complete=True
        except (OSError,ValueError,TimeoutError) as exc:
            rows.append(unknown(job["target"],exception_code(exc)))
        finally:
            if process is not None and not complete:
                process.stop()
    return rows
