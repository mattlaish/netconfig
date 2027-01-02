"""ADP-16 local Windows snapshot handoff; no remote commands or discovery.

Trusted OS publisher, explicit resource binding and bounded observation age.
The controller can pause ingestion, not an independent Windows producer.
"""
import hashlib
import json
import math
import os
import re
import stat
import time
import uuid
from .monitor_diagnostics import accepted_unknown_detail, exception_code

KIND = "hyperv"
PREFIX = "hyperv-read="
MAX_AGE = 120
MAX_BODY = 8192
ALIAS = re.compile(r"[A-Z][A-Z0-9_]{0,31}", re.ASCII)
REV = re.compile(r"[A-Z0-9_]{1,24}", re.ASCII)
NAME = re.compile(r"[a-z0-9][a-z0-9.-]{0,127}", re.ASCII)
STATES = {"vm": {"Running": "normal", "Off": "abnormal", "Paused": "abnormal",
                 "Saved": "abnormal", "Critical": "abnormal"},
          "host": {"Available": "normal"},
          "node": {"Up": "normal", "Down": "abnormal", "Paused": "abnormal"}}
FIELDS = ("resource_state", "cpu_percent", "cpu_count", "memory_mib")


def identity(value):
    if not isinstance(value, str):
        return None
    parts = value.split("@")
    if len(parts) != 4:
        return None
    alias, kind, resource, revision = parts
    if not ALIAS.fullmatch(alias) or kind not in STATES or not REV.fullmatch(revision):
        return None
    if kind == "vm":
        try:
            if str(uuid.UUID(resource)) != resource:
                return None
        except ValueError:
            return None
    elif not NAME.fullmatch(resource):
        return None
    return tuple(parts)

def target_for(ident):
    return "hyperv/" + ident[1] + "/" + ident[2]

def configured(dev, *, strict=False):
    values = [t[len(PREFIX):] for t in re.split(r"[,\s]+", str(dev.get("monitor_ports") or ""))
              if t.lower().startswith(PREFIX)]
    if not values:
        return {}
    ids = [identity(v) for v in values]
    if (len(values) > 16 or not all(ids) or not NAME.fullmatch(str(dev.get("host") or ""))
            or len({i[0] for i in ids}) != len(ids)
            or len({target_for(i) for i in ids}) != len(ids)
            or any(i[1] in {"host","node"} and i[2] != dev["host"] for i in ids)):
        if strict:
            raise ValueError("Hyper-V requires a host and 1..16 distinct hyperv-read=ALIAS@vm|host|node@identity@REVISION profiles.")
        return {}
    return {(KIND,target_for(i)): v for i,v in zip(ids,values, strict=False)}

def _unique(pairs):
    result = {}
    for key,value in pairs:
        if key in result:
            raise ValueError("Duplicate key.")
        result[key] = value
    return result

def _binding(host, expected):
    ident = identity(expected)
    raw = os.environ.get("NETCONFIG_HYPERV_BINDINGS","")
    directory = os.environ.get("NETCONFIG_HYPERV_SNAPSHOT_DIR","")
    if (not ident or not isinstance(host,str) or not NAME.fullmatch(host) or len(raw)>16384
            or not directory.startswith("/") or len(directory)>4096 or os.name!="posix"
            or not hasattr(os,"O_NOFOLLOW") or not hasattr(os,"O_DIRECTORY")):
        return None
    if ident[1] in {"host","node"} and ident[2] != host:
        return None
    try:
        bindings=json.loads(raw,object_pairs_hook=_unique)
        if not isinstance(bindings,dict) or len(bindings)>64:
            return None
        for alias,b in bindings.items():
            if (not ALIAS.fullmatch(alias) or not isinstance(b,dict) or set(b)!={"host","profile"}
                    or not isinstance(b["host"],str) or not NAME.fullmatch(b["host"])
                    or not identity(b["profile"]) or identity(b["profile"])[0]!=alias):
                return None
        if bindings.get(ident[0])!={"host":host,"profile":expected}:
            return None
        return directory, ident[0]+".json"
    except (ValueError,TypeError,RecursionError):
        return None

def admitted(host, expected):
    return _binding(host, expected) is not None

def unknown(target, code=""):
    return {"kind":KIND,"target":target,"status":"unknown","value":None,"detail":code}

def _trusted(st, directory=False):
    return ((stat.S_ISDIR(st.st_mode) if directory else stat.S_ISREG(st.st_mode))
            and st.st_uid in (0,os.geteuid()) and not st.st_mode & 0o022
            and (directory or st.st_nlink==1))

def _read(binding):
    directory,name=binding
    # Open every component by fd, never follow symlinks. Root-owned sticky
    # ancestors (e.g. /tmp in a lab) may contain a trusted final directory.
    parts=directory.split("/")[1:]
    if not parts or any(part in ("",".","..") for part in parts):
        raise ValueError("Invalid snapshot directory.")
    flags=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC
    dfd=os.open("/",flags)
    try:
        for index,part in enumerate(parts):
            child=os.open(part,flags,dir_fd=dfd)
            os.close(dfd)
            dfd=child
            st=os.fstat(dfd)
            sticky_ancestor=(index<len(parts)-1 and st.st_uid==0 and
                             bool(st.st_mode & stat.S_ISVTX))
            if not _trusted(st,True) and not sticky_ancestor:
                raise ValueError("Untrusted snapshot directory.")
        fd=os.open(name,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=dfd)
        try:
            before=os.fstat(fd)
            if not _trusted(before) or not 0<before.st_size<=MAX_BODY:
                raise ValueError("Untrusted snapshot file.")
            with os.fdopen(os.dup(fd),"rb") as stream:
                body=stream.read(MAX_BODY+1)
            after=os.fstat(fd)
            if ((before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns)
                != (after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns)
                or not _trusted(after) or len(body)!=before.st_size):
                raise ValueError("Snapshot changed during read.")
            return json.loads(body,object_pairs_hook=_unique)
        finally:
            os.close(fd)
    finally:
        os.close(dfd)

def _num(value, maximum, integer=False):
    if value is None:
        return None
    if (type(value) not in ((int,) if integer else (int,float))
            or not 0<=value<=maximum or not math.isfinite(value)):
        raise ValueError("Invalid Hyper-V measurement.")
    return value

def _values(data, kind):
    if not isinstance(data,dict) or set(data)!=set(FIELDS):
        raise ValueError("Invalid Hyper-V fields.")
    if data["resource_state"] not in STATES[kind]:
        raise ValueError("Unknown Hyper-V state.")
    _num(data["cpu_percent"],100)
    _num(data["cpu_count"],65536,True)
    _num(data["memory_mib"],10**9)
    if (kind!="vm" or data["resource_state"]!="Running") and data["cpu_percent"] is not None:
        raise ValueError("Unexpected CPU utilization.")
    if data["cpu_count"] is not None and data["cpu_count"]<1:
        raise ValueError("Invalid processor count.")
    if kind=="node" and any(data[k] is not None for k in FIELDS[1:]):
        raise ValueError("Unexpected cluster metrics.")
    return data

def _token(host, expected, stamp):
    return "hyperv:"+hashlib.sha256(json.dumps([host,expected,float(stamp)],separators=(",",":")).encode()).hexdigest()

def validate(row, expected, host, *, now=None):
    ident=identity(expected)
    if not ident or row.get("kind")!=KIND or row.get("target")!=target_for(ident):
        raise ValueError("Invalid Hyper-V identity.")
    if row.get("status")=="unknown" and row.get("value") is None and accepted_unknown_detail(row.get("detail")):
        return dict.fromkeys(("latency_ms",)+FIELDS)
    stamp=row.get("observed_at")
    now=time.time() if now is None else now
    if (type(stamp) not in (int,float) or not 0<=now-stamp<=MAX_AGE
            or row.get("sample_token")!=_token(host,expected,stamp)
            or row.get("status") not in {"normal","abnormal"}
            or _num(row.get("value"),10000) is None):
        raise ValueError("Invalid Hyper-V time or identity.")
    data=_values(json.loads(row["detail"],object_pairs_hook=_unique),ident[1])
    if (STATES[ident[1]][data["resource_state"]]!=row["status"]
            or row["detail"]!=json.dumps(data,sort_keys=True,separators=(",",":"),allow_nan=False)):
        raise ValueError("Invalid Hyper-V evidence.")
    return {"latency_ms":row["value"],**data}

def collect(job):
    ident=identity(job.get("expected"))
    if not ident or job.get("target")!=target_for(ident):
        raise ValueError("Invalid Hyper-V job.")
    target=job["target"]
    binding=_binding(job.get("host"),job["expected"])
    if binding is None:
        return unknown(target,"BINDING_UNAVAILABLE")
    try:
        data=_read(binding)
        if (not isinstance(data,dict) or set(data)!={"host","profile","observed_at","duration_ms","values"}
                or data["host"]!=job["host"] or data["profile"]!=job["expected"]):
            return unknown(target,"IDENTITY_MISMATCH")
        stamp=data["observed_at"]
        if type(stamp) in (int,float) and math.isfinite(stamp) and time.time()-stamp>MAX_AGE:
            return unknown(target,"SAMPLE_STALE")
        values=_values(data["values"],ident[1])
        row={"kind":KIND,"target":target,"status":STATES[ident[1]][values["resource_state"]],
             "value":data["duration_ms"],"detail":json.dumps(values,sort_keys=True,separators=(",",":"),allow_nan=False),
             "observed_at":stamp,"sample_token":_token(job["host"],job["expected"],stamp)}
        validate(row,job["expected"],job["host"])
        return row
    except OSError:
        return unknown(target,"SNAPSHOT_UNAVAILABLE")
    except (ValueError,TypeError,KeyError,OverflowError,RecursionError):
        return unknown(target,"RESPONSE_INVALID")

def require_current_scope(manager, dev, result, *, now=None):
    """Delayed external snapshots must not cross a hold or inventory boundary.

    Use existing Stop-check authority; no publisher stop or time credit claim.
    Applies before any raw or alert projection of a valid snapshot.
    """
    if result.get("status")=="unknown":
        return
    from .stop_checks import presentation, sensor_job
    stamp=result["observed_at"]
    epoch=dev.get("availability_epoch","")
    boundary=max(dev["created"],dev["updated"])
    if epoch:
        boundary=max(boundary,float(epoch.split(":",1)[0]))
    j=sensor_job(manager,dev,"virtualization.hyperv_resource",result["target"])
    if (not j or stamp<boundary or
            presentation(manager,dev["name"],stamp,now,key=j["key"])):
        raise ValueError("Hyper-V snapshot predates current acquisition authority or recovery.")

def manual(dev, *, manager=None):
    from .monitor_schedule import CheckProcess,jobs_for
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
                raise TimeoutError("Hyper-V snapshot worker deadline")
            result=process.result()
            if len(result)!=1:
                raise ValueError("Hyper-V result count")
            validate(result[0],job["expected"],job["host"])
            rows.extend(result)
            complete=True
        except (OSError,ValueError,TimeoutError) as exc:
            rows.append(unknown(job["target"],exception_code(exc)))
        finally:
            if process is not None and not complete:
                process.stop()
    return rows
