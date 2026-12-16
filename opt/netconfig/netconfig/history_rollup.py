"""Transactional daily monitoring summaries; raw seven days, summaries thirty days.

Days use fixed UTC+8 boundaries. No synthetic samples or inferred downtime.
Every batch merges its summary and deletes its source rows in ONE transaction.
"""
import hashlib
import json
import math
import time

from .history_policy import HISTORY_SECONDS, SUMMARY_DAYS

SCHEMA = """CREATE TABLE IF NOT EXISTS history_daily (
    kind TEXT NOT NULL, series_key TEXT NOT NULL, day REAL NOT NULL,
    device TEXT NOT NULL DEFAULT '', subject TEXT NOT NULL DEFAULT '', identity_json TEXT NOT NULL,
    stats_json TEXT NOT NULL,
    PRIMARY KEY(kind,series_key,day)
);
CREATE INDEX IF NOT EXISTS idx_history_daily_time ON history_daily(day);
CREATE INDEX IF NOT EXISTS idx_history_daily_device ON history_daily(device,kind,day);
CREATE INDEX IF NOT EXISTS idx_history_daily_subject ON history_daily(kind,subject,day);
"""
# Identity and numeric columns only; arbitrary messages/config/payloads are excluded.
SPECS = {
    "sensor_channel_samples": ("observed_at", ("sensor_key","schema_key","device","sensor_type","resource","observer"), (), "status"),
    "sensor_observations": ("observed_at", ("sensor_key","sensor_type","device","resource","unit"), ("value",), "status"),
    "sensor_transitions": ("observed_at", ("sensor_key","sensor_type","device","resource"), (), "new_status"),
    "interface_samples": ("ts", ("device","ifindex"), ("in_bps","out_bps"), ""),
    "monitor_results": ("ts", ("device","kind","target"), ("value",), "status"),
    "ping_observer_samples": ("observed_at", ("site","generation","grant_id","sensor_id","device"), (), "status"),
    "telemetry_samples": ("observed_ts", ("subscription_id","device","path"), (), ""),
    "telemetry_points": ("observed_ts", ("subscription_id","device","path","value_path"), ("numeric_value",), ""),
    "netconfig_if_history": ("ts", ("device","ifindex"), ("in_bps","out_bps"), ""),
    # A daily exporter total is deliberately not a fabricated connection record.
    "netconfig_flow_history": ("ts", ("exporter",), ("bytes","packets"), ""),
}

def execute(conn, sql, args=(), dialect="sqlite"):
    return conn.execute(sql.replace("?", "%s") if dialect == "postgres" else sql, args)

def ensure_schema(conn, dialect="sqlite"):
    for statement in SCHEMA.split(";"):
        if statement.strip():
            execute(conn, statement, dialect=dialect)

def day_start(ts):
    return math.floor((float(ts) + 28800) / 86400) * 86400 - 28800

def summary_since(now):
    # Thirty UTC+8 calendar days INCLUDING today; never retain a 31st bucket.
    return day_start(now) - (SUMMARY_DAYS-1)*86400

def mapping(cursor, row):
    if hasattr(row, "keys"):
        return dict(row)
    return dict(zip((d[0] for d in cursor.description), row, strict=True))

def empty_stats():
    return {"count":0, "first_ts":None, "last_ts":None, "statuses":{}, "values":{}, "last_value":None, "last_status":None, "metrics":{}}

def add_row(stats, row, spec):
    stamp, _identity, numbers, status = spec
    ts = float(row[stamp])
    stats["count"] += 1
    if stats["last_ts"] is None or ts >= stats["last_ts"]:
        last = row.get("value", row.get("text_value", row.get("new_value")))
        stats["last_value"] = str(last)[:512] if last is not None else None
        stats["last_status"] = str(row.get(status) or "UNKNOWN") if status else None
    text = str(row.get("value") or "").lower()
    if text in {"up","down","open","closed","valid","invalid","reachable","unreachable","true","false"}:
        stats["values"][text] = stats["values"].get(text,0)+1
    stats["first_ts"] = ts if stats["first_ts"] is None else min(ts, stats["first_ts"])
    stats["last_ts"] = ts if stats["last_ts"] is None else max(ts, stats["last_ts"])
    if status:
        label = str(row.get(status) or "UNKNOWN")
        stats["statuses"][label] = stats["statuses"].get(label,0) + 1
    channel_values = {}
    if "schema_key" in row or "grant_id" in row:
        channel_values = json.loads(row["payload"]).get("values", {})
    for name in (*numbers, *("channel:" + key for key in channel_values)):
        raw = channel_values.get(name[8:]) if name.startswith("channel:") else row.get(name)
        # Channel JSON distinguishes numeric values from booleans and text
        # lookups. Never turn True or a numeric-looking label into a measurement.
        if name.startswith("channel:") and (isinstance(raw, bool) or not isinstance(raw, (int, float))):
            continue
        if name == "value" and str(row.get("sensor_type","")).endswith(".vpn_tunnel") and text in {"up","down"}:
            raw = 1.0 if text == "up" else 0.0
        try:
            # Keep packet/byte integer totals exact, including large PostgreSQL NUMERICs.
            value = int(raw) if name in ("bytes","packets") else float(raw)
            if not math.isfinite(value):
                continue
        except (TypeError, ValueError, OverflowError):
            continue
        m = stats["metrics"].setdefault(name, {"count":0,"sum":0,"min":value,"max":value})
        m["count"] += 1
        m["sum"] += value
        m["min"], m["max"] = min(m["min"], value), max(m["max"], value)

def merge_stats(left, right):
    if left["last_ts"] is None or (right["last_ts"] is not None and right["last_ts"] >= left["last_ts"]):
        left["last_value"],left["last_status"] = right.get("last_value"),right.get("last_status")
    values=left.setdefault("values",{})
    for key,count in right.get("values",{}).items():
        values[key]=values.get(key,0)+count
    left["count"] += right["count"]
    left["first_ts"] = min(x for x in (left["first_ts"],right["first_ts"]) if x is not None)
    left["last_ts"] = max(x for x in (left["last_ts"],right["last_ts"]) if x is not None)
    for key,count in right["statuses"].items():
        left["statuses"][key] = left["statuses"].get(key,0) + count
    for key, value in right["metrics"].items():
        m = left["metrics"].setdefault(key, {"count":0,"sum":0,"min":value["min"],"max":value["max"]})
        m["count"] += value["count"]
        m["sum"] += value["sum"]
        m["min"], m["max"] = min(m["min"],value["min"]), max(m["max"],value["max"])
    return left

def summarize_rows(conn, kind, rows, *, now=None, dialect="sqlite"):
    """Caller owns the source-row deletion and commit. Safe to use offline too."""
    now = time.time() if now is None else float(now)
    spec = SPECS[kind]
    stamp, identity_columns, _numbers, _status = spec
    grouped = {}
    for row in rows:
        if float(row[stamp]) < summary_since(now):
            continue
        identity = {key:row.get(key,"") for key in identity_columns}
        encoded = json.dumps(identity,sort_keys=True,separators=(",",":"),ensure_ascii=True)
        key = hashlib.sha256(encoded.encode()).hexdigest()
        day = day_start(row[stamp])
        group = grouped.setdefault((key,day), (identity,empty_stats()))
        add_row(group[1],row,spec)
    for (key,day),(identity,stats) in grouped.items():
        old = execute(conn,"SELECT stats_json FROM history_daily WHERE kind=? AND series_key=? AND day=?",
                      (kind,key,day),dialect).fetchone()
        if old:
            stats = merge_stats(json.loads(old["stats_json"] if hasattr(old, "keys") else old[0]),stats)
        execute(conn,"INSERT INTO history_daily(kind,series_key,day,device,subject,identity_json,stats_json) "
                "VALUES(?,?,?,?,?,?,?) ON CONFLICT(kind,series_key,day) DO UPDATE SET stats_json=excluded.stats_json",
                (kind,key,day,str(identity.get("device") or identity.get("exporter") or ""),
                 str(identity.get("sensor_key", identity.get("subscription_id", ""))),
                 json.dumps(identity,sort_keys=True),json.dumps(stats,allow_nan=False)),dialect)
    return len(grouped)

def retire_batch(conn, kind, *, now=None, limit=1000, dialect="sqlite", before=None):
    """Must run inside an exclusive writer transaction; rollback on any failure."""
    if kind not in SPECS:
        raise ValueError("Unsupported monitoring history")
    now = time.time() if now is None else float(now)
    stamp = SPECS[kind][0]
    pg = dialect in ("postgres","core-postgres")
    # Two maintenance paths can meet (flow worker and global maintenance).
    # Serialise each kind for a single transaction, without waiting behind another.
    if pg:
        lock = int.from_bytes(hashlib.sha256(kind.encode()).digest()[:4],"big")
        locked = execute(conn,"SELECT pg_try_advisory_xact_lock(?) AS acquired",(lock,),dialect).fetchone()
        if not (locked["acquired"] if hasattr(locked, "keys") else locked[0]):
            return 0
    physical = "ctid" if pg else "rowid"
    limit = max(1,min(int(limit),10000))
    cursor = execute(conn,f"SELECT {physical} AS retire_key,* FROM {kind} WHERE {stamp}<? "
                     f"ORDER BY {stamp} LIMIT ?" + (" FOR UPDATE" if pg else ""),
                     (min(now-HISTORY_SECONDS,float(before)) if before is not None else now-HISTORY_SECONDS,limit),dialect)
    rows = [mapping(cursor,r) for r in cursor.fetchall()]
    if not rows:
        return 0
    if kind == "sensor_channel_samples":
        from .availability_daily import preserve_before_retire
        rows=preserve_before_retire(conn,conn,rows,now=now,dialect=dialect)
        from .site_availability_archive import preserve_before_retire as preserve_site
        rows=preserve_site(conn,conn,rows,now=now,dialect=dialect)
    if not rows:
        return 0
    summarize_rows(conn,kind,rows,now=now,dialect=dialect)
    ids = [r["retire_key"] for r in rows]
    execute(conn,f"DELETE FROM {kind} WHERE {physical} IN (" + ",".join("?" for _ in ids)+")",ids,dialect)
    return len(rows)

def expire_daily(conn, now=None, dialect="sqlite", limit=1000):
    cutoff = summary_since(time.time() if now is None else float(now))
    return max(0,execute(conn,"DELETE FROM history_daily WHERE (kind,series_key,day) IN "
                         "(SELECT kind,series_key,day FROM history_daily WHERE day<? ORDER BY day LIMIT ?)",
                         (cutoff,int(limit)),dialect).rowcount)

def read_daily(conn, kind, *, device=None, identity=None, since=None, before=None, now=None,
               dialect="sqlite", limit=4000):
    now = time.time() if now is None else float(now)
    cutoff = max(summary_since(now),float(since or 0))
    clauses,args = ["kind=?","day>=?"],[kind,day_start(cutoff)]
    if device is not None:
        clauses.append("device=?"); args.append(str(device))
    if identity and ("sensor_key" in identity or "subscription_id" in identity):
        clauses.append("subject=?")
        args.append(str(identity.get("sensor_key",identity.get("subscription_id"))))
    if before is not None:
        clauses.append("day<?"); args.append(float(before))
    args.append(max(1,min(int(limit),10000)))
    cursor = execute(conn,"SELECT * FROM history_daily WHERE "+" AND ".join(clauses)+
                     " ORDER BY day DESC,series_key LIMIT ?",args,dialect)
    out = []
    for row in cursor.fetchall():
        item = mapping(cursor,row)
        ident,stats = json.loads(item["identity_json"]),json.loads(item["stats_json"])
        if identity and any(str(ident.get(k,""))!=str(v) for k,v in identity.items()):
            continue
        if stats["last_ts"] < cutoff:
            continue
        for metric in stats["metrics"].values():
            metric["avg"] = metric["sum"]/metric["count"] if metric["count"] else None
        out.append({"day":item["day"],"identity":ident,**stats,"resolution":"daily","timezone":"UTC+8"})
    return out
