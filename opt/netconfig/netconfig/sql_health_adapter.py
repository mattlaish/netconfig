"""ADP-10/11 opt-in fixed database health views, central only.

The OS administrator provisions an NC_HEALTH_* DSN with an isolated,
least-privilege principal, TLS verification and no write permissions.
The DSN is an operator-managed identity, not proof of device host identity.
No arbitrary SQL, credentials, discovery, or database administration.
"""
import json
from decimal import Decimal
import math
import os
import re
import time

PREFIX = "sql-health="
TARGET = "sql/health"
QUERY = "SELECT TOP (2) is_abnormal FROM dbo.netconfig_health"
DSN = re.compile(r"NC_HEALTH_[A-Z0-9_]{1,40}", re.ASCII)
REVISION = re.compile(r"[A-Z0-9_]{1,24}", re.ASCII)
DBMS = {"sqlserver": "Microsoft SQL Server", "postgresql": "PostgreSQL",
        "mysql": "MySQL", "oracle": "Oracle"}
# Fixed queries only. OS administrators provision dedicated views with exactly
# one explicit 0/1 flag. No identifiers or SQL from the device configuration.
QUERIES = {
    "sqlserver": {"health": QUERY, "sync": "SELECT TOP (2) is_abnormal FROM dbo.netconfig_sync_health"},
    "postgresql": {"health": "SELECT is_abnormal FROM netconfig_health LIMIT 2",
                   "sync": "SELECT is_abnormal FROM netconfig_sync_health LIMIT 2"},
    "mysql": {"health": "SELECT is_abnormal FROM netconfig_health LIMIT 2",
              "sync": "SELECT is_abnormal FROM netconfig_sync_health LIMIT 2"},
    "oracle": {"health": "SELECT is_abnormal FROM netconfig_health WHERE ROWNUM <= 2",
               "sync": "SELECT is_abnormal FROM netconfig_sync_health WHERE ROWNUM <= 2"},
}


from .monitor_diagnostics import exception_code

def identity(value):
    if not isinstance(value, str):
        return None
    if DSN.fullmatch(value):
        return (value, "sqlserver", "health", None)
    parts = value.split("@")
    if (len(parts) == 4 and DSN.fullmatch(parts[0]) and parts[1] in DBMS
            and parts[2] in {"health", "sync"} and REVISION.fullmatch(parts[3])):
        return tuple(parts)
    return None


def configured(dev, *, strict=False):
    values = [t[len(PREFIX):] for t in re.split(r"[,\s]+", str(dev.get("monitor_ports") or ""))
              if t.lower().startswith(PREFIX)]
    if not values:
        return {}
    if len(values) != 1 or not identity(values[0]):
        if strict:
            raise ValueError("SQL health requires one operator DSN or DSN@engine@profile@REVISION.")
        return {}
    return {("sql_health", TARGET): values[0]}


def admitted(host, expected):
    """Explicit OS-admin binding; profile/revision is part of sensor context."""
    ident = identity(expected)
    raw = os.environ.get("NETCONFIG_SQL_HEALTH_BINDINGS", "")
    if not ident or not isinstance(host, str) or not raw or len(raw) > 16384:
        return False

    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate SQL operator binding.")
            result[key] = value
        return result

    def valid_host(value):
        return (isinstance(value, str) and 1 <= len(value) <= 253
                and all(33 <= ord(c) <= 126 for c in value))

    def valid_binding(key, value):
        if not DSN.fullmatch(key):
            return False
        if isinstance(value, str):
            return valid_host(value)
        return (isinstance(value, dict)
                and set(value) == {"host", "engine", "profile", "revision"}
                and valid_host(value["host"])
                and isinstance(value["engine"], str) and value["engine"] in DBMS
                and isinstance(value["profile"], str) and value["profile"] in {"health", "sync"}
                and isinstance(value["revision"], str) and REVISION.fullmatch(value["revision"]))

    try:
        values = json.loads(raw, object_pairs_hook=unique)
        if not isinstance(values, dict) or len(values) > 64 or not all(
                valid_binding(k, v) for k, v in values.items()):
            return False
    except (ValueError, TypeError, RecursionError):
        return False
    dsn, engine, profile, revision = ident
    if revision is None:
        return values.get(dsn) == host
    return values.get(dsn) == {"host": host, "engine": engine,
                               "profile": profile, "revision": revision}


def unknown(code=""):
    return {"kind":"sql_health","target":TARGET,"status":"unknown","value":None,"detail":code}


def validate(result, expected):
    if not identity(expected):
        raise ValueError("Invalid SQL health identity.")
    status,value = result.get("status"),result.get("value")
    if status == "unknown" and value is None:
        return {"latency_ms":None,"is_abnormal":None}
    if (status not in {"normal","abnormal"} or type(value) not in (int,float)
            or not math.isfinite(value) or not 0<=value<=10000
            or result.get("detail") != ""):
        raise ValueError("Invalid SQL health evidence.")
    return {"latency_ms":value,"is_abnormal":status=="abnormal"}


def collect(job):
    expected=job.get("expected")
    ident=identity(expected)
    if job.get("target")!=TARGET or not ident:
        raise ValueError("Invalid SQL health job.")
    if not admitted(job.get("host"),expected):
        return unknown("BINDING_UNAVAILABLE")
    dsn, engine, profile, revision = ident
    conn=None
    cursor=None
    result=unknown("RESPONSE_INVALID")
    try:
        import pyodbc
        start=time.monotonic()
        # Read-only access attribute is advisory for some drivers; the OS
        # DSN must have a dedicated read-only principal. Never fall back.
        # Other drivers use administrator-configured TLS verification in
        # the DSN; do not append SQL Server-specific connection attributes.
        spec = "DSN="+dsn+";"
        if engine == "sqlserver":
            spec += "Encrypt=yes;TrustServerCertificate=no;ApplicationIntent=ReadOnly;"
        conn=pyodbc.connect(spec, timeout=3,autocommit=False,attrs_before={101:1})
        if conn.getinfo(pyodbc.SQL_DBMS_NAME)!=DBMS[engine]:
            return unknown("IDENTITY_MISMATCH")
        conn.timeout=3
        cursor=conn.cursor()
        cursor.execute(QUERIES[engine][profile])
        if len(cursor.description or ())!=1:
            return unknown("RESPONSE_INVALID")
        label=cursor.description[0][0]
        if not isinstance(label,str) or (label if revision is None else label.lower())!="is_abnormal":
            return unknown("RESPONSE_INVALID")
        first=cursor.fetchone()
        second=cursor.fetchone()
        elapsed=(time.monotonic()-start)*1000
        if (first is not None and len(first)==1 and second is None
                and (type(first[0]) in (bool,int) or (revision is not None and type(first[0]) is Decimal and first[0].is_finite()))
                and first[0] in (0,1)
                and 0<=elapsed<=10000):
            result={"kind":"sql_health","target":TARGET,
                    "status":"abnormal" if first[0] else "normal",
                    "value":round(elapsed,3),"detail":""}
    except Exception as exc:
        # Only a fixed SQLSTATE classification; never disclose driver diagnostics.
        code = exception_code(exc)
        state = exc.args[0] if exc.args and isinstance(exc.args[0],str) else None
        code = {"28000":"AUTH_FAILED", "HYT00":"NETWORK_TIMEOUT", "HYT01":"NETWORK_TIMEOUT",
                "IM002":"BINDING_UNAVAILABLE", "IM003":"DEPENDENCY_MISSING"}.get(state,code)
        return unknown(code)
    finally:
        failed=False
        if cursor is not None:
            try:
                cursor.close()
            except Exception:
                failed=True
        if conn is not None:
            try:
                conn.rollback()
            except Exception:
                failed=True
            try:
                conn.close()
            except Exception:
                failed=True
        if failed:
            result=unknown("WORKER_FAILED")
    return result


def manual(dev, *, manager=None):
    from .monitor_schedule import CheckProcess, jobs_for
    rows=[]
    for job in jobs_for(dev):
        if job["kind"]!="sql_health":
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
                raise TimeoutError("SQL health worker deadline")
            result=process.result()
            if len(result)!=1 or result[0].get("kind")!="sql_health" or result[0].get("target")!=TARGET:
                raise ValueError("SQL health worker identity mismatch")
            validate(result[0],job["expected"])
            rows.extend(result)
            complete=True
        except (OSError,ValueError,TimeoutError) as exc:
            rows.append(unknown(exception_code(exc)))
        finally:
            if process is not None and not complete:
                process.stop()
    return rows
