"""Bounded central service result transaction and retained raw replay identity."""
from __future__ import annotations

import hashlib
import json
import time
import uuid

from . import monitor, service_channels
from .history_policy import HISTORY_SECONDS, history_space_available as filesystem_history_available
from .sensor_channels import numeric
from .storage_transactions import projection_transaction, write_transaction, table_present
from .adapter_kinds import ADAPTER_KINDS
from contextlib import contextmanager, ExitStack

# Existing configured maxima: 64 ports + 32 HTTP targets with optional TLS.
MAX_ROWS = 128
MAX_BYTES = 1024 * 1024
# Global logical row budgets for the new compact evidence, not a disk quota.
# Never evict still-admissible replay identities or closed gaps to make room.
MAX_COMPACT_RECEIPTS = 1_048_576
MAX_CLOSED_GAPS = 65_536
MAX_PROJECTION_GAPS = 65_536


HISTORY_RESERVE_BYTES = 2 * 1024**3


# Durable central SNMP evidence cycle storage backends. On PostgreSQL each
# save runs in the shared write fence (advisory lock), nested as savepoints.
CENTRAL_SNMP_BACKENDS = frozenset({"sqlite", "postgres"})

# Portable on SQLite and PostgreSQL (no two-argument MIN/MAX).
GAP_OVERFLOW_UPSERT=(
    "INSERT INTO monitor_projection_gap_overflow(id,first_ts,last_ts,scalar_skipped,channel_skipped) VALUES(1,?,?,?,?) "
    "ON CONFLICT(id) DO UPDATE SET "
    "first_ts=CASE WHEN excluded.first_ts<monitor_projection_gap_overflow.first_ts THEN excluded.first_ts ELSE monitor_projection_gap_overflow.first_ts END,"
    "last_ts=CASE WHEN excluded.last_ts>monitor_projection_gap_overflow.last_ts THEN excluded.last_ts ELSE monitor_projection_gap_overflow.last_ts END,"
    "scalar_skipped=monitor_projection_gap_overflow.scalar_skipped+excluded.scalar_skipped,"
    "channel_skipped=monitor_projection_gap_overflow.channel_skipped+excluded.channel_skipped")


def sqlite_history_capacity(conn):
    """Read-only page headroom, separate from OS free bytes. No quota mutation."""
    if getattr(conn,"dialect","sqlite")!="sqlite" or not hasattr(conn,"history_space_path"):
        return None
    import sqlite3
    try:
        with conn.lock:
            page=int(conn.execute("PRAGMA page_size").fetchone()[0])
            used=int(conn.execute("PRAGMA page_count").fetchone()[0])
            limit=int(conn.execute("PRAGMA max_page_count").fetchone()[0])
            reusable=int(conn.execute("PRAGMA freelist_count").fetchone()[0])
        if page<=0 or not 0<=reusable<=used<=limit:
            raise ValueError("Invalid page accounting")
        headroom=(max(0,limit-used)+reusable)*page
        return {"quality":"valid", "page_size":page, "allocated_bytes":used*page,
                "page_limit_bytes":limit*page,"reusable_bytes":reusable*page,
                "page_headroom_bytes":headroom,"reserve_bytes":HISTORY_RESERVE_BYTES,
                "history_allowed":headroom>=HISTORY_RESERVE_BYTES}
    except (sqlite3.Error,ValueError,TypeError):
        return {"quality":"unknown","history_allowed":False,"reserve_bytes":HISTORY_RESERVE_BYTES}


def history_space_available(conn):
    """Central local history requires both reserves, never a new hard quota."""
    if not filesystem_history_available(conn):
        return False
    capacity=sqlite_history_capacity(conn)
    return capacity is None or capacity["history_allowed"]


BOUND_PREFIX = "nc1:"


def _canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False, separators=(",", ":")).encode("ascii")


def _binding_token(domain, value):
    return BOUND_PREFIX + hashlib.sha256(_canonical([domain,value])).hexdigest()


def _require_bound(token, expected):
    if token.startswith(BOUND_PREFIX):
        import hmac
        if not hmac.compare_digest(token,expected):
            raise ValueError("Conflicting content-bound central sample identity.")
        return True
    return False


def _prepare(dev, results, source, now, *, local=True):
    if not isinstance(results, list) or len(results) > MAX_ROWS:
        raise ValueError("Central monitor result batch exceeds row budget.")
    targets = monitor.saved_check_targets(dev)
    prepared = []
    ids, result_targets = set(), set()
    size = 0
    for result in results:
        if not isinstance(result, dict):
            raise ValueError("Invalid central monitor result.")
        kind, target, status = (result.get(k) for k in ("kind", "target", "status"))
        if local and kind=="port" and status=="error" and "sample_token" not in result:
            # A socket error is not a confirmed refusal. Preserve old explicit
            # sample identities, but classify newly acquired local observations.
            status="unknown"
            result.update(status=status,value=None,detail="NETWORK_ERROR")
        if (not isinstance(kind, str) or kind not in service_channels.PARENTS
                or not isinstance(target, str) or not target or len(target) > 4096
                or not isinstance(status, str) or not status or len(status) > 64
                or ("http" if kind == "tls" else kind, target) not in targets):
            raise ValueError("Central monitor result does not match a configured check.")
        if kind == "cloud_read":
            from .cloud_read_adapter import validate
            validate(result,targets[(kind,target)],now=now)
        if kind == "azure_health":
            from .azure_health_adapter import validate, admitted
            expected=targets[(kind,target)]
            if status!="unknown" and not admitted(dev["host"],expected):
                raise ValueError("Azure operator binding unavailable.")
            validate(result,expected,now=now)
        if kind == "hyperv":
            from .hyperv_adapter import validate, admitted
            expected=targets[(kind,target)]
            if status!="unknown" and not admitted(dev["host"],expected):
                raise ValueError("Hyper-V operator binding unavailable.")
            validate(result,expected,dev["host"],now=now)
        if kind == "vcenter":
            from .vcenter_adapter import validate, admitted
            expected=targets[(kind,target)]
            if status!="unknown" and not admitted(dev["host"],expected):
                raise ValueError("vCenter operator binding unavailable.")
            validate(result,expected)
        if kind == "sql_health":
            from .sql_health_adapter import validate, admitted
            expected=targets[(kind,target)]
            if status!="unknown" and not admitted(dev["host"],expected):
                raise ValueError("SQL operator binding unavailable.")
            validate(result,expected)
        if kind == "ntp":
            from .ntp_adapter import validate
            validate(result,targets[(kind,target)])
        if kind == "mail":
            from .mail_adapter import validate
            validate(result,targets[(kind,target)])
        if kind == "ldap":
            from .ldap_adapter import validate
            validate(result,targets[(kind,target)])
        if kind == "script":
            from .script_adapter import validate
            validate(result,targets[(kind,target)])
        if kind == "k8s":
            from .k8s_adapter import validate
            validate(result,targets[(kind,target)])
        if kind == "http_content":
            from .http_content_adapter import validate
            validate(result,targets[(kind,target)])
        if kind == "radius":
            from .radius_adapter import validate
            validate(result,targets[(kind,target)])
        if kind == "dns":
            if status not in {"match", "mismatch", "not_found", "unknown"}:
                raise ValueError("Unsupported DNS result status.")
            value = result.get("value")
            if ((status in {"match","mismatch"} and (not numeric(value) or value < 0))
                    or (status in {"not_found","unknown"} and value is not None)):
                raise ValueError("Invalid DNS resolver measurement.")
        if (kind, target) in result_targets:
            raise ValueError("Duplicate central monitor target within batch.")
        result_targets.add((kind, target))
        raw = result.get("value")
        if raw is not None and not numeric(raw):
            raise ValueError("Invalid central monitor numeric measurement.")
        result.setdefault("observed_at", now)
        ts = result["observed_at"]
        token = result.get("sample_token", "")
        if "sample_token" not in result:
            token = "pending" if local else uuid.uuid4().hex
        if (not numeric(ts) or not now - HISTORY_SECONDS <= ts <= now
                or not isinstance(token, str) or not token or len(token) > 256):
            raise ValueError("Central monitor sample identity or time is invalid.")
        detail = monitor.safe_check_detail(result.get("detail") or "")
        values = {"kind": kind, "target": target, "status": status,
                  "value": None if raw is None else float(raw), "detail": detail,
                  "observed_at": float(ts), "sample_token": token}
        if "retry_after_seconds" in result:
            delay=result["retry_after_seconds"]
            if (kind not in {"cloud_read","azure_health"} or status!="unknown"
                    or detail!="PROVIDER_THROTTLED" or type(delay) is not int or not 1<=delay<=86400):
                raise ValueError("Invalid provider retry delay.")
            values["retry_after_seconds"]=delay
        expected_token = _binding_token("central-service-v1",[dev["name"],dev.get("created"),dev.get("updated"),
            service_channels.context(dev,kind,target),source,{k:v for k,v in values.items() if k!="sample_token"}])
        if "sample_token" not in result:
            token=expected_token if local else token
            result["sample_token"]=values["sample_token"]=token
        _require_bound(token,expected_token)
        body = json.dumps([dev["name"], service_channels.context(dev, kind, target), source, values],
                          sort_keys=True, ensure_ascii=True, allow_nan=False,
                          separators=(",", ":")).encode("ascii")
        size += len(body)
        if size > MAX_BYTES:
            raise ValueError("Central monitor result batch exceeds byte budget.")
        ident = hashlib.sha256(token.encode()).hexdigest()
        if ident in ids:
            raise ValueError("Duplicate central monitor sample token within batch.")
        ids.add(ident)
        prepared.append((ident, hashlib.sha256(body).hexdigest(), values))
    return prepared


def _retained_receipt(conn, ident, digest):
    found=False
    for table in ("monitor_results", "monitor_current_results", "monitor_skipped_receipts"):
        saved=conn.execute(f"SELECT sample_digest FROM {table} WHERE sample_id=?",(ident,)).fetchone()
        if saved:
            if saved["sample_digest"]!=digest:
                raise ValueError("Conflicting retained central monitor sample identity.")
            found=True
    return found


def prune_receipts_and_closed_gaps(conn, now, *, staged=False):
    # Bounded expiry under caller-owned transaction. The active gap/current
    # row is never pruned here. No measurement or per-sample gap event stored.
    receipts=conn.execute("DELETE FROM monitor_skipped_receipts WHERE sample_id IN (SELECT sample_id FROM monitor_skipped_receipts WHERE ts<? ORDER BY ts LIMIT 128)",(now-HISTORY_SECONDS,)).rowcount
    gaps=conn.execute("DELETE FROM monitor_history_gaps WHERE (device,kind,target,start_ts) IN (SELECT device,kind,target,start_ts FROM monitor_history_gaps WHERE end_ts<? ORDER BY end_ts LIMIT 128)",(now-HISTORY_SECONDS,)).rowcount
    retired={"monitor_skipped_receipts":receipts,"monitor_history_gaps":gaps}
    if table_present(conn,"monitor_projection_history_gaps"):
        retired["monitor_projection_history_gaps"]=conn.execute(
            "DELETE FROM monitor_projection_history_gaps WHERE (scope,start_ts) IN (SELECT scope,start_ts FROM monitor_projection_history_gaps WHERE end_ts<? ORDER BY end_ts LIMIT 128)",
            (now-HISTORY_SECONDS,)).rowcount
    if table_present(conn,"monitor_projection_gap_overflow"):
        retired["monitor_projection_gap_overflow"]=conn.execute(
            "DELETE FROM monitor_projection_gap_overflow WHERE last_ts<?",(now-HISTORY_SECONDS,)).rowcount
    if table_present(conn,"monitor_receipt_overflow"):
        retired["monitor_receipt_overflow"]=conn.execute("DELETE FROM monitor_receipt_overflow WHERE last_ts<?",(now-HISTORY_SECONDS,)).rowcount
    if staged and table_present(conn,"monitor_snmp_staged"):
        retired["monitor_snmp_staged"]=conn.execute("DELETE FROM monitor_snmp_staged WHERE device IN (SELECT device FROM monitor_snmp_staged WHERE expires_ts<? ORDER BY expires_ts LIMIT 16)",(now,)).rowcount
    return retired


class EvidenceCapacityExceeded(RuntimeError):
    """Cannot retain required evidence without losing existing identity."""


def _capacity(conn, table, limit):
    # Fixed internal tables only. The bounded probe uses an existing index;
    # pre-upgrade over-capacity databases are not destructively trimmed.
    if table not in {"monitor_skipped_receipts", "monitor_history_gaps", "monitor_projection_history_gaps"}:
        raise ValueError("Invalid evidence capacity table")
    if conn.execute(f"SELECT 1 FROM {table} LIMIT 1 OFFSET ?", (limit-1,)).fetchone():
        raise EvidenceCapacityExceeded("Monitoring evidence capacity exhausted; result was not saved.")


def history_resume_allowed(conn, keys):
    """Keep existing open gaps active if their closed ledger has no room.

    Called under the owning SQLite transaction before any history append.
    An exact replay receipt is still mandatory; never evict retained identity.
    """
    needed=sum(bool(conn.execute("SELECT 1 FROM monitor_current_results WHERE device=? AND kind=? AND target=? AND history_paused=1",key).fetchone()) for key in set(keys))
    if not needed:
        return True
    if needed>MAX_CLOSED_GAPS:
        return False
    return not bool(conn.execute("SELECT 1 FROM monitor_history_gaps LIMIT 1 OFFSET ?",(MAX_CLOSED_GAPS-needed,)).fetchone())


def _compact_receipt(conn, ident, digest, stamp, *, bound=False):
    try:
        _capacity(conn, "monitor_skipped_receipts", MAX_COMPACT_RECEIPTS)
    except EvidenceCapacityExceeded:
        if not bound:
            raise
        # A content-bound ID cannot be reused with modified content/time or
        # incarnation. Its latest exact receipt remains in the current row;
        # a superseded omitted ID is refused by the monotonic scope fence,
        # not acknowledged as an exact historical replay. No old receipt is evicted.
        conn.execute("INSERT INTO monitor_receipt_overflow(id,first_ts,last_ts,omitted) VALUES(1,?,?,1) "
                     "ON CONFLICT(id) DO UPDATE SET first_ts=CASE WHEN monitor_receipt_overflow.first_ts < excluded.first_ts THEN monitor_receipt_overflow.first_ts ELSE excluded.first_ts END,"
                     "last_ts=CASE WHEN monitor_receipt_overflow.last_ts > excluded.last_ts THEN monitor_receipt_overflow.last_ts ELSE excluded.last_ts END,omitted=monitor_receipt_overflow.omitted+1",(stamp,stamp))
        return
    conn.execute("INSERT INTO monitor_skipped_receipts(sample_id,sample_digest,ts) VALUES(?,?,?)", (ident,digest,stamp))


def _store_current(conn, key, row, ident, digest, source, available, *, skipped_count=1, bound=False):
    from .monitor_diagnostics import fields
    prior = conn.execute("SELECT * FROM monitor_current_results WHERE device=? AND kind=? AND target=?",key).fetchone()
    historical = conn.execute("SELECT ts FROM monitor_results WHERE device=? AND kind=? AND target=? ORDER BY ts DESC,id DESC LIMIT 1",key).fetchone()
    if ((prior and row["observed_at"] <= prior["ts"]) or
            (historical and row["observed_at"] <= historical["ts"])):
        raise ValueError("Older or ambiguous central observation cannot overwrite current result.")
    paused=not available
    start=prior["gap_start"] if prior else None
    end=prior["gap_end"] if prior else None
    skipped=prior["gap_skipped"] if prior else 0
    if paused:
        if not prior or not prior["history_paused"]:
            start,skipped=row["observed_at"],0
        end,skipped=None,skipped+skipped_count
    elif prior and prior["history_paused"]:
        end=row["observed_at"]
        _capacity(conn, "monitor_history_gaps", MAX_CLOSED_GAPS)
        conn.execute("INSERT INTO monitor_history_gaps(device,kind,target,start_ts,end_ts,skipped) VALUES(?,?,?,?,?,?)",
                     (*key,start,end,skipped))
    from .monitor_diagnostics import ping_reason
    diagnostic=fields(row["status"],ping_reason(row["detail"]) if row["kind"]=="ping" else row["detail"])
    if "retry_after_seconds" in row:
        diagnostic["retry_at"]=row["observed_at"]+row["retry_after_seconds"]
    last_valid=row["observed_at"] if diagnostic["quality"]=="valid" else prior["last_valid_ts"] if prior else None
    conn.execute("INSERT INTO monitor_current_results(device,kind,target,ts,status,value,detail,source,sample_id,sample_digest,last_valid_ts,quality,reason_code,reason_summary,retry_at,history_paused,gap_start,gap_end,gap_skipped) "
        "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(device,kind,target) DO UPDATE SET "
        "ts=excluded.ts,status=excluded.status,value=excluded.value,detail=excluded.detail,source=excluded.source,"
        "sample_id=excluded.sample_id,sample_digest=excluded.sample_digest,history_paused=excluded.history_paused,"
        "last_valid_ts=excluded.last_valid_ts,quality=excluded.quality,reason_code=excluded.reason_code,reason_summary=excluded.reason_summary,retry_at=excluded.retry_at,"
        "gap_start=excluded.gap_start,gap_end=excluded.gap_end,gap_skipped=excluded.gap_skipped",
        (*key,row["observed_at"],row["status"],row["value"],row["detail"],source,ident,digest,last_valid,diagnostic["quality"],diagnostic["reason_code"],diagnostic["reason_summary"],diagnostic["retry_at"],int(paused),start,end,skipped))
    if paused or row["kind"] == "ping":
        _compact_receipt(conn,ident,digest,row["observed_at"],bound=bound)


def persist(manager, dev, results):
    if not results:
        return []
    if not isinstance(results,list):
        raise ValueError("Invalid central monitor result batch.")
    from .service_channels import adapter_backend_allowed
    if any(isinstance(row,dict) and not adapter_backend_allowed(manager,row.get("kind")) for row in results):
        raise ValueError("Adapter observations are not supported on this storage backend.")
    return _persist_storage(manager, dev, results)


def _persist_storage(manager, dev, results):
    """Internal completed-observation transaction, not acquisition admission.

    Native isolated qualification exercises adapter validation and the shared
    current/raw/projection writes here. Runtime callers must use persist();
    unqualified PostgreSQL adapters remain denied there.
    """
    if not results:
        return []
    if not isinstance(results, list):
        raise ValueError("Invalid central monitor result batch.")
    if getattr(manager.db.conn, "dialect", "sqlite") not in {"sqlite", "postgres"}:
        raise ValueError("Unsupported central storage backend.")
    now = time.time()
    source = str(getattr(manager, "cluster_owner_id", "controller"))
    for result in results:
        if isinstance(result,dict):
            result.pop("sample_disposition",None)
    prepared = _prepare(dev, results, source, now, local=True)
    from .site_collectors import assigned_devices
    conn = manager.db.conn
    # Existing strict projection transaction prevents swallowed history writes
    # or independent commits; it also retains the existing PG/HOLD fence.
    with conn.lock, ExitStack() as stack:
        from .azure_health_adapter import vault_profile as azure_vault_profile
        if any(row["kind"]=="cloud_read" or (row["kind"]=="azure_health" and azure_vault_profile(dev['host'],monitor.saved_check_targets(dev)[(row['kind'],row['target'])])) for _,_,row in prepared) and manager.vault.exists():
            stack.enter_context(manager.vault.guard())
        stack.enter_context(projection_transaction(conn))
        advanced = any(row["kind"] in ADAPTER_KINDS
                       for _,_,row in prepared)
        if advanced and getattr(conn,"dialect","sqlite")=="postgres":
            # Serialize with inventory updates that may not take the shared
            # projection fence. No provider call or public adapter admission.
            if not conn.execute("SELECT name FROM devices WHERE name=? FOR UPDATE", (dev["name"],)).fetchone():
                raise ValueError("Central monitor configuration or ownership changed; check again.")
        current = manager.inv.get(dev["name"])
        if (not current or not current["enabled"] or current["host"] != dev["host"]
                or monitor.saved_check_targets(current) != monitor.saved_check_targets(dev)
                or current.get("created") != dev.get("created")
                or (any(row["sample_token"].startswith(BOUND_PREFIX) or row["kind"] in ADAPTER_KINDS
                        for _,_,row in prepared) and current.get("updated")!=dev.get("updated"))
                or dev["name"] in assigned_devices(manager)):
            raise ValueError("Central monitor configuration or ownership changed; check again.")
        repeated = set()
        for ident,digest,row in prepared:
            if row["kind"]=="cloud_read":
                from .cloud_read_adapter import require_current_scope, ProviderSampleNotAdvanced
                try:
                    require_current_scope(manager,current,row,now=now)
                except ProviderSampleNotAdvanced:
                    _retained_receipt(conn,ident,digest)
                    repeated.add((row["kind"],row["target"]))
            if row["kind"]=="azure_health":
                from .azure_health_adapter import require_current_scope
                require_current_scope(manager,current,row,now=now)
            if row["kind"]=="hyperv":
                from .hyperv_adapter import require_current_scope
                require_current_scope(manager,current,row,now=now)
        if repeated:
            prepared=[entry for entry in prepared if (entry[2]["kind"],entry[2]["target"]) not in repeated]
            if not prepared:
                for result in results:
                    result["sample_disposition"]="unchanged"
                return []
        # PostgreSQL uses the same current/raw/receipt transaction as SQLite.
        # OS/page capacity is local-only; remote capacity is not attested here.
        available = history_space_available(conn)
        # Determine replay status before writing anything. The latest current
        # receipt remains a replay anchor even if its raw history was skipped.
        duplicates=sum(_retained_receipt(conn,ident,digest) for ident,digest,row in prepared)
        if duplicates == len(prepared):
            for result in results:
                result["sample_disposition"]=("unchanged" if (result["kind"],result["target"]) in repeated else "replayed")
            return []
        if duplicates:
            raise ValueError("Mixed new and previously committed central monitor samples; batch refused.")
        prune_receipts_and_closed_gaps(conn,now)
        # A saturated closed-gap ledger must not itself force loss of the
        # current state. Continue an open interval until it can be closed.
        if available:
            available=history_resume_allowed(conn,[(dev["name"],row["kind"],row["target"]) for _,_,row in prepared])
        for ident, digest, row in sorted(prepared, key=lambda item: item[0]):
            key=(dev["name"],row["kind"],row["target"])
            _store_current(conn,key,row,ident,digest,source,available,bound=row["sample_token"].startswith(BOUND_PREFIX))
            if "retry_after_seconds" in row:
                # Only the currently configured cloud profile determines buckets.
                from .cloud_read_adapter import budget_keys, identity
                from .azure_health_adapter import budget_keys as azure_budget_keys
                expected=monitor.saved_check_targets(current)[(row['kind'],row['target'])]
                keys=azure_budget_keys(current['host'],expected) if row["kind"]=="azure_health" else budget_keys(identity(expected))
                deadline=row["observed_at"]+row["retry_after_seconds"]
                for bucket in keys:
                    conn.execute("INSERT INTO cloud_read_budget(provider,next_ts) VALUES(?,?) ON CONFLICT(provider) DO UPDATE SET next_ts=CASE WHEN cloud_read_budget.next_ts > excluded.next_ts THEN cloud_read_budget.next_ts ELSE excluded.next_ts END",(bucket,deadline))
            if available:
                conn.execute("INSERT INTO monitor_results(ts,device,kind,target,status,value,detail,sample_id,sample_digest) "
                    "VALUES(?,?,?,?,?,?,?,?,?)",(row["observed_at"],*key,row["status"],row["value"],row["detail"],ident,digest))
        # Retain exact observation evidence across the existing projection.
        # This is bounded by the prepared batch, not a new history scan.
        def observation_snapshot():
            snapshots=[]
            for ident,digest,row in prepared:
                key=(dev["name"],row["kind"],row["target"])
                current_row=conn.execute("SELECT * FROM monitor_current_results WHERE device=? AND kind=? AND target=?",key).fetchone()
                raw_rows=conn.execute("SELECT * FROM monitor_results WHERE sample_id=? LIMIT 2",(ident,)).fetchall()
                expected=dict(ts=row["observed_at"],status=row["status"],value=row["value"],detail=row["detail"],sample_id=ident,sample_digest=digest)
                if (not current_row or any(current_row[k]!=v for k,v in expected.items())
                        or current_row["source"]!=source or current_row["history_paused"]!=int(not available)
                        or len(raw_rows)!=int(available)
                        or any(any(raw[k]!=v for k,v in expected.items()) or
                               (raw["device"],raw["kind"],raw["target"])!=key for raw in raw_rows)):
                    raise ValueError("Central adapter observation evidence changed.")
                gap_rows=conn.execute("SELECT * FROM monitor_history_gaps WHERE device=? AND kind=? AND target=? AND start_ts=?",(*key,current_row["gap_start"])).fetchall() if current_row["gap_start"] is not None else []
                if current_row["gap_end"]==row["observed_at"] and (len(gap_rows)!=1 or gap_rows[0]["end_ts"]!=current_row["gap_end"] or gap_rows[0]["skipped"]!=current_row["gap_skipped"]):
                    raise ValueError("Central adapter gap evidence changed.")
                receipt=conn.execute("SELECT * FROM monitor_skipped_receipts WHERE sample_id=?",(ident,)).fetchone()
                snapshots.append((dict(current_row),[dict(raw) for raw in raw_rows],
                                  [dict(gap) for gap in gap_rows],dict(receipt) if receipt else None))
            if table_present(conn,"monitor_receipt_overflow"):
                overflow=conn.execute("SELECT * FROM monitor_receipt_overflow WHERE id=1").fetchone()
                snapshots.append(dict(overflow) if overflow else None)
            return snapshots
        evidence=observation_snapshot() if advanced else None
        # Only this central transaction may deliberately skip sample history.
        # Keep strict rollback for every current-state, transition and alert write.
        before = getattr(conn, "central_history_paused", False)
        conn.central_history_paused = not available
        try:
            rows = [row for _, _, row in prepared]
            if getattr(conn, "dialect", "sqlite") == "postgres" and any(
                    row["kind"] in ADAPTER_KINDS for row in rows):
                # Complete storage path inside this strict transaction. Public
                # persist() and normalize_results() refuse adapters not yet
                # verified on PostgreSQL (service_channels.POSTGRES_ADAPTER_KINDS).
                events = monitor._normalize_results(manager, current, rows, source_key=source,
                                                    target_only=True, projector=service_channels._project_storage)
            else:
                events = monitor.normalize_results(manager, current, rows, source_key=source, target_only=True)
        finally:
            conn.central_history_paused = before
        if advanced:
            if observation_snapshot()!=evidence:
                raise ValueError("Central adapter observation evidence changed.")
            latest = manager.inv.get(dev["name"])
            if (not latest or not latest["enabled"] or latest["host"] != current["host"]
                    or latest.get("created") != current.get("created")
                    or latest.get("updated") != current.get("updated")
                    or monitor.saved_check_targets(latest) != monitor.saved_check_targets(current)
                    or dev["name"] in assigned_devices(manager)):
                raise ValueError("Central monitor configuration or ownership changed; check again.")
    for result in results:
        result["sample_disposition"]=("unchanged" if (result["kind"],result["target"]) in repeated else "saved")
    return events


def projection_scope(manager, device):
    if not device:
        return "central-global"
    dev=manager.inv.get(device)
    if not dev:
        # A derived projection without an inventory incarnation has no scope
        # authority. It cannot create a gap for a future device of that name.
        raise ValueError("Central projection device identity unavailable.")
    return hashlib.sha256(json.dumps(["central-projection-v1",device,dev["created"]],separators=(",",":")).encode()).hexdigest()


def count_projection_history(conn, device, stream, *, skipped):
    """Count actual append decisions only inside a central projection transaction."""
    counts=getattr(conn,"central_projection_history_counts",None)
    if counts is not None:
        if stream not in {"scalar","channel"}:
            raise ValueError("Invalid projection history stream")
        row=counts.setdefault(device,{"scalar":0,"channel":0,"saved":0})
        row[stream if skipped else "saved"]+=1


def _save_projection_gaps(manager, counts, stamp):
    conn=manager.db.conn
    pruned=False
    written=[]
    overflow_expected=None
    for device,counts_for_device in counts.items():
        scope=projection_scope(manager,device)
        prior=conn.execute("SELECT * FROM monitor_projection_history_gaps WHERE scope=? AND end_ts IS NULL",(scope,)).fetchone()
        expected=dict(prior) if prior else None
        scalar=counts_for_device["scalar"]; channel=counts_for_device["channel"]
        if prior and stamp<prior["start_ts"]:
            raise ValueError("Central projection gap clock moved backwards.")
        if scalar or channel:
            if prior:
                conn.execute("UPDATE monitor_projection_history_gaps SET scalar_skipped=scalar_skipped+?,channel_skipped=channel_skipped+? WHERE scope=? AND end_ts IS NULL",
                             (scalar,channel,scope))
                expected["scalar_skipped"]+=scalar
                expected["channel_skipped"]+=channel
            else:
                # Only closed expired summaries may be pruned. If full, retain
                # current state with the bounded controller-wide omission summary.
                if not pruned:
                    prune_receipts_and_closed_gaps(conn,stamp)
                    pruned=True
                try:
                    _capacity(conn,"monitor_projection_history_gaps",MAX_PROJECTION_GAPS)
                except EvidenceCapacityExceeded:
                    # Retain exact existing intervals. One separate bounded
                    # aggregate preserves counts but not scope or continuity.
                    # Failure to save this summary still rolls back projection.
                    previous=conn.execute("SELECT * FROM monitor_projection_gap_overflow WHERE id=1").fetchone()
                    overflow_expected=dict(id=1,first_ts=min(previous["first_ts"],stamp) if previous else stamp,
                        last_ts=max(previous["last_ts"],stamp) if previous else stamp,
                        scalar_skipped=(previous["scalar_skipped"] if previous else 0)+scalar,
                        channel_skipped=(previous["channel_skipped"] if previous else 0)+channel)
                    conn.execute(GAP_OVERFLOW_UPSERT,(stamp,stamp,scalar,channel))
                    actual=conn.execute("SELECT * FROM monitor_projection_gap_overflow WHERE id=1").fetchone()
                    if not actual or dict(actual)!=overflow_expected:
                        raise ValueError("Central projection overflow evidence changed.") from None
                else:
                    conn.execute("INSERT INTO monitor_projection_history_gaps(scope,device,start_ts,end_ts,scalar_skipped,channel_skipped) VALUES(?,?,?,NULL,?,?)",
                                 (scope,device,stamp,scalar,channel))
                    expected=dict(scope=scope,device=device,start_ts=stamp,end_ts=None,scalar_skipped=scalar,channel_skipped=channel)
        elif prior and counts_for_device["saved"]:
            conn.execute("UPDATE monitor_projection_history_gaps SET end_ts=? WHERE scope=? AND end_ts IS NULL",(stamp,scope))
            expected["end_ts"]=stamp
        if expected is not None:
            actual=conn.execute("SELECT * FROM monitor_projection_history_gaps WHERE scope=? AND start_ts=?",(scope,expected["start_ts"])).fetchone()
            if not actual or dict(actual)!=expected:
                raise ValueError("Central projection gap evidence changed.")
            written.append(expected)
        elif conn.execute("SELECT 1 FROM monitor_projection_history_gaps WHERE scope=? AND end_ts IS NULL",(scope,)).fetchone():
            raise ValueError("Central projection gap evidence changed.")
    for expected in written:
        actual=conn.execute("SELECT * FROM monitor_projection_history_gaps WHERE scope=? AND start_ts=?",(expected["scope"],expected["start_ts"])).fetchone()
        if not actual or dict(actual)!=expected:
            raise ValueError("Central projection gap evidence changed.")
    if overflow_expected is not None:
        actual=conn.execute("SELECT * FROM monitor_projection_gap_overflow WHERE id=1").fetchone()
        if not actual or dict(actual)!=overflow_expected:
            raise ValueError("Central projection overflow evidence changed.")


def central_aggregate_projection(manager, callback, *, device=None):
    """Strict central projection with optional history; not a Site admission."""
    from .site_snmp_controller import ownership, SiteOwnershipChanged
    conn=manager.db.conn
    with projection_transaction(conn):
        if device is not None and ownership(manager,device):
            raise SiteOwnershipChanged("SNMP is assigned to a site collector")
        before=getattr(conn,"central_history_paused",False)
        prior_counts=getattr(conn,"central_projection_history_counts",None)
        local=getattr(manager.db,"dialect","sqlite")=="sqlite"
        if local:
            conn.central_history_paused=before or not history_space_available(conn)
            conn.central_projection_history_counts={}
        try:
            result=callback()
            if local:
                _save_projection_gaps(manager,conn.central_projection_history_counts,time.time())
            return result
        finally:
            conn.central_history_paused=before
            conn.central_projection_history_counts=prior_counts

def central_snmp_projection(manager, device, callback):
    return central_aggregate_projection(manager,callback,device=device)



@contextmanager
def central_raw_write(manager,device):
    """One local raw-category write transaction; leave remote fences intact."""
    from .site_snmp_controller import central_write
    from contextlib import nullcontext
    scope=write_transaction(manager.db.conn) if getattr(manager.db,"dialect","sqlite")=="sqlite" else nullcontext()
    with scope, central_write(manager,device):
        yield


def central_credential_proof(manager, dev, fields):
    """Opaque in-memory acquisition proof for the named Vault references.

    Reuse the existing authenticated credential epoch and restore fence, with
    a distinct domain in its payload. Never serialize credential material or
    the proof itself into monitoring history. Caller captures before I/O.
    """
    if tuple(fields) not in (("snmp_ref",), ("secret_ref", "enable_ref")):
        raise ValueError("Invalid central credential scope.")
    with ExitStack() as stack:
        if any(dev.get(field) for field in fields):
            stack.enter_context(manager.vault.guard())
        result=[]
        for field in fields:
            ref=dev.get(field)
            proof=manager.vault.site_snmp_assignment_digest(
                json.dumps(["central-raw-credential-v1",dev["name"],field,ref],separators=(",",":")).encode(),
                reference=ref) if ref else None
            result.append((field,proof))
        return tuple(result)


@contextmanager
def central_raw_authority(manager, dev, proof):
    """Hold participating Vault authority through the local DB commit."""
    with manager.db.conn.lock, ExitStack() as stack:
        if proof is not None and any(value is not None for _,value in proof):
            stack.enter_context(manager.vault.guard())
        with central_raw_write(manager,dev["name"]):
            def verify():
                if proof is not None:
                    import hmac
                    current=central_credential_proof(manager,dev,tuple(field for field,_ in proof))
                    if len(current)!=len(proof) or any(a!=b or ((x is None)!=(y is None)) or
                            (x is not None and not hmac.compare_digest(x,y))
                            for (a,x),(b,y) in zip(current,proof, strict=False)):
                        raise ValueError("Central acquisition credential changed; collect again.")
            verify()
            yield
            verify()


def _prepare_snmp_raw(manager, dev, category, payload, *, observed_at, sample_token, credential_proof=None, mint=False):
    """Validate and canonicalize one existing local acquisition; no writes."""
    from .interface_channels import context
    now=time.time()
    if (getattr(manager.db,"dialect",None) not in CENTRAL_SNMP_BACKENDS or category not in {"system","interfaces","vendor","topology","network_tables","lldp","cdp"}
            or not numeric(observed_at) or not now-HISTORY_SECONDS<=observed_at<=now
            or not isinstance(sample_token,str) or not sample_token or len(sample_token)>256
            or (category not in {"interfaces","lldp","cdp"} and not isinstance(payload,dict))
            or (category=="interfaces" and (not isinstance(payload,list) or not payload or len(payload)>4096))):
        raise ValueError("Invalid central SNMP sample identity or time.")
    if category=="vendor":
        entries=payload.get("entries")
        if (set(payload)!={"entries","roots","error"} or not isinstance(entries,list) or len(entries)>8192
                or not all(isinstance(entry,dict) for entry in entries)
                or type(payload.get("roots")) is not int or not 0<=payload["roots"]<=128
                or not isinstance(payload.get("error"),str) or len(payload["error"])>512):
            raise ValueError("Invalid central SNMP vendor sample.")
        # The existing database stores MIB values as text, including bytes.
        # Hash that canonical saved value rather than an unsupported JSON type.
        payload=dict(payload,entries=[dict(entry,value=str(entry.get("value",""))) for entry in entries])
    if category=="topology":
        if (set(payload)!={"identity","interfaces"} or not isinstance(payload.get("identity"),dict)
                or (payload["interfaces"] is not None and (not isinstance(payload["interfaces"],list) or len(payload["interfaces"])>4096))):
            raise ValueError("Invalid central SNMP topology sample.")
    if category=="network_tables":
        # NET-10 routing neighbours are optional, so older staged payloads still validate.
        if set(payload)-{"routing_neighbors"}!={"ip_neighbors","vlan_fdb"} or any(
                not isinstance(rows,list) or len(rows)>8192 or not all(isinstance(row,dict) for row in rows)
                for rows in payload.values()):
            raise ValueError("Invalid central network-table sample.")
    if category in {"lldp","cdp"} and (not isinstance(payload,list) or len(payload)>512
            or any(not isinstance(row,dict) or row.get("protocol")!=category for row in payload)):
        raise ValueError("Invalid central adjacency sample.")
    # These legacy acquisitions have no complete-negative walk authority.
    # A successful positive snapshot may update the prior view, but an empty
    # legacy response must never certify a withdrawal or erase retained rows.
    expected_fields=("secret_ref","enable_ref") if category=="cdp" else ("snmp_ref",)
    preflight_unknown=category=="system" and payload.get("reachable") is False and payload.get("error") in {"AUTH_FAILED","BINDING_UNAVAILABLE"}
    if any(dev.get(field) for field in expected_fields) and credential_proof is None and not preflight_unknown:
        raise ValueError("Central acquisition credential proof required.")
    if credential_proof is not None and tuple(field for field,_ in credential_proof)!=expected_fields:
        raise ValueError("Central acquisition credential scope mismatch.")
    stamp=float(observed_at)
    body=json.dumps(["central-snmp",category,dev["name"],dev.get("created"),dev.get("updated"),context(dev),stamp,payload],
                    sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode("ascii")
    if len(body)>4*MAX_BYTES:
        raise ValueError("Central SNMP sample exceeds byte budget.")
    # Keep the proof out of stored fields; bind its opaque revision into the
    # existing digest only when it is present. No-ref compatibility unchanged.
    if credential_proof is not None and any(value is not None for _,value in credential_proof):
        body+=b"\x00"+json.dumps(credential_proof,separators=(",",":")).encode("ascii")
    digest=hashlib.sha256(body).hexdigest()
    expected_token=BOUND_PREFIX+digest
    if mint:
        sample_token=expected_token
    bound=_require_bound(sample_token,expected_token)
    ident=hashlib.sha256(sample_token.encode()).hexdigest()
    return payload,stamp,sample_token,ident,digest,bound


def bound_snmp_snapshot(manager, dev, category, payload, observed_at, credential_proof):
    payload,stamp,token,_,_,_=_prepare_snmp_raw(manager,dev,category,payload,observed_at=observed_at,
        sample_token="mint",credential_proof=credential_proof,mint=True)
    return category,payload,stamp,token,credential_proof

def _raw_system_detail(payload):
    from .monitor_diagnostics import REASONS, DEFERRED_CODES
    raw=payload.get("error")
    if not raw:
        return ""
    return raw if isinstance(raw,str) and raw in REASONS and raw not in DEFERRED_CODES else "COLLECTION_UNKNOWN"


# Existing acquisition limits, fixed local storage scopes; no collection here.
_SNMP_EXTRA_RAW = {
    "mib_values": ("oid", 8192),
    "ip_neighbors": ("ip,ifindex,mac", 8192),
    "routing_neighbors": ("protocol,neighbor", 1024),
    "vlan_fdb": ("fdb_id,mac,ifindex,bridge_port", 8192),
    "arp_entries": ("ip", 8192),
    "mac_table": ("mac", 8192),
    "l2_neighbors": ("protocol,local_port,sys_name,chassis_id,port_id", 512),
}


def _extra_raw_rows(conn, device, table, protocol=None):
    order, limit = _SNMP_EXTRA_RAW[table]
    where, args = "device=?", [device]
    if table == "l2_neighbors":
        if protocol not in {"lldp", "cdp"}:
            raise ValueError("Invalid local adjacency evidence scope.")
        where += " AND protocol=?"
        args.append(protocol)
    rows = conn.execute(f"SELECT * FROM {table} WHERE {where} ORDER BY {order} LIMIT ?",
                        (*args, limit + 1)).fetchall()
    if len(rows) > limit:
        raise ValueError("Central SNMP raw evidence exceeds existing scope.")
    return tuple(dict(row) for row in rows)


def _expected_raw_rows(device, stamp, entries, fields, key, *, integer=()):
    # Match the existing SQLite TEXT affinity and last-write-wins primary keys.
    expected = {}
    for entry in entries:
        row = {"device": device, "ts": stamp}
        for field in fields.split():
            value = entry.get(field, "")
            row[field] = int(bool(value)) if field in integer else str(value) if value is not None else None
        expected[tuple(row[k] for k in key.split())] = row
    return tuple(expected[k] for k in sorted(expected))


def _snmp_projection_evidence(conn, device):
    """Snapshot local current facts, not historical samples or credential material.

    Interface rows are bounded by the existing per-acquisition limit. This
    guard is local only, and does not establish immutable external evidence.
    """
    rows = {}
    for table, order, limit in (
            ("device_facts", "device", 1),
            ("monitor_current_results", "target", 7),
            ("interface_stats", "ifindex", 4096),
            ("interface_counter_state", "ifindex", 4096),
            ("topology_device_identity", "device", 1),
            ("topology_interface_identity", "ifindex", 4096),
            ("mib_poll_status", "device", 1)):
        where = "device=? AND kind='snmp_raw'" if table == "monitor_current_results" else "device=?"
        values = conn.execute(f"SELECT * FROM {table} WHERE {where} ORDER BY {order} LIMIT ?",
                              (device, limit + 1)).fetchall()
        if len(values) > limit:
            raise ValueError("Central SNMP current evidence exceeds existing scope.")
        if table == "monitor_current_results":
            rows.update({("current", row["target"]): dict(row) for row in values})
        else:
            rows[(table, None)] = tuple(dict(row) for row in values)
    for table in _SNMP_EXTRA_RAW:
        for protocol in ("lldp", "cdp") if table == "l2_neighbors" else (None,):
            rows[(table, protocol)] = _extra_raw_rows(conn, device, table, protocol)
    return rows


def _bundle_changed_scopes(category, payload):
    # Fixed ownership of the existing raw tables; topology and interfaces
    # deliberately share the interface identity view. An empty topology
    # interface value is not a replacement. No new collection authority.
    tables = {
        "system": ("device_facts",),
        "vendor": ("mib_values", "mib_poll_status"),
        "topology": ("topology_device_identity",),
        "interfaces": ("interface_stats", "interface_counter_state", "topology_interface_identity"),
        "network_tables": ("ip_neighbors", "arp_entries", "vlan_fdb", "mac_table"),
        "lldp": (), "cdp": (),
    }[category]
    if category == "network_tables" and "routing_neighbors" in payload:
        tables = (*tables, "routing_neighbors")
    scopes = {(name, None) for name in tables} | {("current", category)}
    if category == "topology" and payload["interfaces"] is not None:
        scopes.add(("topology_interface_identity", None))
    if category in {"lldp", "cdp"}:
        scopes.add(("l2_neighbors", category))
    return scopes


def persist_snmp_raw(manager, dev, category, payload, *, observed_at, sample_token, credential_proof=None):
    """Local raw-category receipt, not whole-SNMP-bundle identity.

    Only caller-owned acquired values, never a network or Site receipt API.
    Exact replays return None; a new system commit returns True, interface
    commit returns the existing history export list. Raw and receipt share
    the existing central write transaction. No external history call here.
    """
    from .interface_channels import context
    now=time.time()
    payload,stamp,sample_token,ident,digest,bound=_prepare_snmp_raw(manager,dev,category,payload,
        observed_at=observed_at,sample_token=sample_token,credential_proof=credential_proof)
    conn=manager.db.conn
    with central_raw_authority(manager,dev,credential_proof):
        current=manager.inv.get(dev["name"])
        if (not current or not current.get("enabled") or context(current)!=context(dev)
                or current.get("created")!=dev.get("created") or current.get("updated")!=dev.get("updated")):
            raise ValueError("Central SNMP configuration changed; collect again.")
        if _retained_receipt(conn,ident,digest):
            return None
        if category=="system":
            prior=manager.inv.get_facts(dev["name"])
            latest=prior.get("last_polled") if prior else None
        elif category=="vendor":
            prior=manager.db.get_mib_poll_status(dev["name"])
            latest=prior.get("ts") if prior else None
        elif category=="topology":
            latest=conn.execute("SELECT MAX(ts) AS ts FROM topology_device_identity WHERE device=?",(dev["name"],)).fetchone()["ts"]
            if payload["interfaces"] is not None:
                it=conn.execute("SELECT MAX(ts) AS ts FROM topology_interface_identity WHERE device=?",(dev["name"],)).fetchone()["ts"]
                latest=max(x for x in (latest,it) if x is not None) if latest is not None or it is not None else None
        elif category in {"network_tables","lldp","cdp"}:
            watermark=conn.execute("SELECT ts FROM monitor_current_results WHERE device=? AND kind='snmp_raw' AND target=?",
                                   (dev["name"],category)).fetchone()
            times=[watermark["ts"]] if watermark else []
            if category=="network_tables":
                for table in ("ip_neighbors","vlan_fdb","arp_entries","mac_table","routing_neighbors"):
                    # Fixed internal table names, never supplied by the caller.
                    times.append(conn.execute(f"SELECT MAX(ts) AS ts FROM {table} WHERE device=?",(dev["name"],)).fetchone()["ts"])
            else:
                times.append(conn.execute("SELECT MAX(ts) AS ts FROM l2_neighbors WHERE device=? AND protocol=?",
                                          (dev["name"],category)).fetchone()["ts"])
            latest=max((x for x in times if x is not None),default=None)
        else:
            latest=conn.execute("SELECT MAX(ts) AS ts FROM interface_counter_state WHERE device=?",(dev["name"],)).fetchone()["ts"]
            it=conn.execute("SELECT MAX(ts) AS ts FROM topology_interface_identity WHERE device=?",(dev["name"],)).fetchone()["ts"]
            # A topology-only acquisition can replace the interface view with
            # an empty set, leaving no interface timestamp. Conservatively
            # fence older interface writes against the device identity too.
            top=conn.execute("SELECT MAX(ts) AS ts FROM topology_device_identity WHERE device=?",(dev["name"],)).fetchone()["ts"]
            latest=max((x for x in (latest,it,top) if x is not None),default=None)
        if latest is not None and stamp<=float(latest):
            raise ValueError("Older or ambiguous central SNMP observation cannot overwrite current result.")
        prune_receipts_and_closed_gaps(conn,now)
        if category!="interfaces":
            _compact_receipt(conn,ident,digest,stamp,bound=bound)
        if category in {"system","vendor","topology"}:
            # All raw categories retain an exact latest identity as a bounded
            # anchor, even when compact detail cannot be appended.
            _store_current(conn,(dev["name"],"snmp_raw",category),
                {"kind":"snmp_raw","status":"unknown" if category=="system" and not payload.get("reachable") else "collected",
                 "observed_at":stamp,"value":None,"detail":_raw_system_detail(payload) if category=="system" else ""},
                ident,digest,"central-snmp",True)
        def checked(result, status="collected", detail=""):
            saved=conn.execute("SELECT * FROM monitor_current_results WHERE device=? AND kind='snmp_raw' AND target=?",
                               (dev["name"],category)).fetchone()
            expected=dict(device=dev["name"],kind="snmp_raw",target=category,ts=stamp,status=status,
                          value=None,detail=detail,source="central-snmp",sample_id=ident,sample_digest=digest)
            if not saved or any(saved[k]!=v for k,v in expected.items()):
                raise ValueError("Central SNMP raw evidence changed.")
            return result
        if category=="system":
            manager.inv.set_facts(dev["name"],**dict(payload,last_polled=stamp))
            expected=dict(device=dev["name"],reachable=int(bool(payload.get("reachable"))),last_polled=stamp)
            for field in ("sysname","sysdescr","sysobjectid","uptime","contact","location","error"):
                value=payload.get(field)
                expected[field]="" if value is None else str(value)
            if manager.inv.get_facts(dev["name"])!=expected:
                raise ValueError("Central SNMP raw evidence changed.")
            return checked(True,"collected" if payload.get("reachable") else "unknown",_raw_system_detail(payload))
        if category=="vendor":
            device=dev["name"]
            expected=_expected_raw_rows(device,stamp,payload["entries"],"oid name value mib_source","oid")
            manager.db.set_mib_values(device,payload["entries"],roots=payload["roots"],error=payload["error"],observed_at=stamp)
            if (_extra_raw_rows(conn,device,"mib_values")!=expected or
                    manager.db.get_mib_poll_status(device)!=dict(device=device,ts=stamp,objects=len(payload["entries"]),roots=payload["roots"],error=payload["error"])):
                raise ValueError("Central SNMP raw evidence changed.")
            return checked(True)
        if category=="topology":
            manager.db.set_topology_device_identity(dev["name"],payload["identity"],observed_at=stamp)
            if payload["interfaces"] is not None:
                manager.db.set_topology_interfaces(dev["name"],payload["interfaces"],observed_at=stamp)
            return checked(True)
        if category in {"network_tables","lldp","cdp"}:
            device=dev["name"]
            expected={}
            pending_routing=None
            if category=="network_tables":
                ips, fdb=payload["ip_neighbors"],payload["vlan_fdb"]
                for table in ("ip_neighbors","arp_entries","vlan_fdb","mac_table"):
                    expected[table]=_extra_raw_rows(conn,device,table)
                if ips:
                    arp=[{"ip":r.get("ip",""),"mac":r.get("mac",""),"ifindex":r.get("ifindex","")}
                         for r in ips if r.get("address_family")=="ipv4"]
                    expected["ip_neighbors"]=_expected_raw_rows(device,stamp,ips,"ip address_family mac ifindex ifdescr neighbor_type state source","ip ifindex mac")
                    expected["arp_entries"]=_expected_raw_rows(device,stamp,arp,"ip mac ifindex","ip")
                    manager.db.set_ip_neighbors(device,ips,observed_at=stamp)
                    manager.db.set_arp(device,arp,observed_at=stamp)
                if "routing_neighbors" in payload:
                    # A complete walk: an empty list means the device has no
                    # BGP/OSPF neighbours (or these MIBs), so it replaces.
                    routing=payload["routing_neighbors"]
                    expected["routing_neighbors"]=_expected_raw_rows(device,stamp,routing,
                        "protocol neighbor remote_as router_id state admin_state established_seconds transitions","protocol neighbor")
                    before=manager.db.get_routing_neighbors(device)
                    manager.db.set_routing_neighbors(device,routing,observed_at=stamp)
                    pending_routing=(before,routing)
                if fdb:
                    mac=[{"mac":r.get("mac",""),"port":r.get("bridge_port",""),
                          "ifindex":r.get("ifindex",""),"ifdescr":r.get("ifdescr","")} for r in fdb]
                    normalized=[dict(r,**{k:str(r.get(k,"") or "") for k in ("vlan_id","fdb_id","bridge_port","ifindex")}) for r in fdb]
                    expected["vlan_fdb"]=_expected_raw_rows(device,stamp,normalized,"vlan_id fdb_id mac bridge_port ifindex ifdescr status source","fdb_id mac ifindex bridge_port")
                    expected["mac_table"]=_expected_raw_rows(device,stamp,mac,"mac port ifindex ifdescr","mac")
                    manager.db.set_vlan_fdb(device,fdb,observed_at=stamp)
                    manager.db.set_mac_table(device,mac,observed_at=stamp)
                conclusive=bool(ips and fdb)
            else:
                for protocol in ("lldp","cdp"):
                    expected[protocol]=_extra_raw_rows(conn,device,"l2_neighbors",protocol)
                if payload:
                    expected[category]=_expected_raw_rows(device,stamp,payload,
                        "protocol local_port local_port_num neighbor_device sys_name chassis_id port_id port_desc sys_desc managed_neighbor chassis_id_subtype port_id_subtype sys_cap_supported sys_cap_enabled resolution_state resolution_evidence",
                        "protocol local_port sys_name chassis_id port_id",integer=("managed_neighbor",))
                    manager.db.set_neighbors(device,payload,observed_at=stamp,protocol=category)
                conclusive=bool(payload)
            # Preserve incomplete observations and the independent protocol.
            _store_current(conn,(device,"snmp_raw",category),
                {"kind":"snmp_raw","status":"collected" if conclusive else "unknown",
                 "observed_at":stamp,"value":None,"detail":"" if conclusive else "RESPONSE_INVALID"},
                ident,digest,"central-snmp",True)
            for name, rows in expected.items():
                actual=(_extra_raw_rows(conn,device,"l2_neighbors",name) if name in {"lldp","cdp"}
                        else _extra_raw_rows(conn,device,name))
                if actual!=rows:
                    raise ValueError("Central SNMP raw evidence changed.")
            if pending_routing is not None:
                # NET-10: session alerts in the same transaction as the verified rows.
                from .routing_neighbors import record_transitions
                record_transitions(manager,device,pending_routing[0],manager.db.get_routing_neighbors(device))
            if category=="network_tables" and payload["ip_neighbors"]:
                # INV-05: conflict alerts from the ARP history just recorded.
                from .ip_conflicts import record_alerts
                record_alerts(manager,device,now=stamp)
            return checked(True,"collected" if conclusive else "unknown","" if conclusive else "RESPONSE_INVALID")
        history={}
        samples=manager.inv.set_interfaces(dev["name"],payload,history_seconds=HISTORY_SECONDS,
                    observed_at=stamp,source_identity=context(dev),history_report=history,
                    history_allowed=history_space_available(conn) and history_resume_allowed(conn,[(dev["name"],"snmp_raw","interfaces")]),
                    max_gap_seconds=max(60,min(3600,3*int(manager.settings.get("snmp_poll_interval") or 300))))
        manager.db.set_topology_interfaces(dev["name"],payload,observed_at=stamp)
        if "available" not in history:
            raise RuntimeError("Interface history disposition unavailable; result was not saved.")
        # Count actual skipped interface rate rows, not all interfaces or
        # collection attempts. A low-space collection with no rate yet may
        # open a gap with count zero. Same transaction as raw + topology.
        _store_current(conn,(dev["name"],"snmp_raw","interfaces"),
                       {"kind":"snmp_raw","status":"collected","observed_at":stamp,"value":None,"detail":""},
                       ident,digest,"central-snmp",history["available"],skipped_count=history["skipped"],bound=bound)
        if history["available"]:
            _compact_receipt(conn,ident,digest,stamp,bound=bound)
        return checked(samples)


def _pending_credential_revision(proof):
    # Store a domain-separated digest, not the acquisition proof or secret.
    # An unnamed SNMP credential uses the same canonical empty scope whether
    # the caller supplies its explicit proof tuple or None.
    canonical = proof if proof is not None else (("snmp_ref", None),)
    return hashlib.sha256(json.dumps(["central-snmp-pending-v1",canonical],separators=(",",":"),ensure_ascii=True).encode("ascii")).hexdigest()


def persist_snmp_bundle(manager, dev, snapshots, *, begin_cycle=False):
    """Atomically save a bounded set of already acquired central categories.

    No network acquisition or external history inside the transaction. The
    caller owns the original tokens. A complete exact replay is a no-op;
    partial replay is refused (never fill an ambiguous previously saved set).
    This is not a durable acquisition spool or a Site snapshot authority.
    """
    if (getattr(manager.db,"dialect",None) not in CENTRAL_SNMP_BACKENDS or not isinstance(snapshots,list)
            or not 1<=len(snapshots)<=7):
        raise ValueError("Invalid central SNMP bundle.")
    categories=set(); tokens=set()
    for sample in snapshots:
        if not isinstance(sample,tuple) or len(sample)!=5:
            raise ValueError("Invalid central SNMP bundle member.")
        category,payload,stamp,token,proof=sample
        if not isinstance(category,str) or not isinstance(token,str) or category in categories or token in tokens:
            raise ValueError("Duplicate central SNMP bundle member.")
        categories.add(category); tokens.add(token)
    # The outer guard must outlive every savepoint and the root DB commit.
    # Per-category validation/receipt code remains the single source of truth.
    with manager.db.conn.lock, ExitStack() as stack:
        if any(any(value is not None for _,value in proof) for _,_,_,_,proof in snapshots if proof is not None):
            stack.enter_context(manager.vault.guard())
        with central_raw_write(manager,dev["name"]):
            conn = manager.db.conn
            evidence = _snmp_projection_evidence(conn, dev["name"])
            results = []
            for category,payload,stamp,token,proof in snapshots:
                result = persist_snmp_raw(manager,dev,category,payload,observed_at=stamp,
                    sample_token=token,credential_proof=proof)
                after = _snmp_projection_evidence(conn, dev["name"])
                allowed = _bundle_changed_scopes(category, payload) if result is not None else set()
                if any(evidence.get(key) != after.get(key)
                       for key in (evidence.keys() | after.keys()) - allowed):
                    raise ValueError("Central SNMP cross-category bundle evidence changed.")
                evidence = after
                results.append(result)
            replayed=sum(result is None for result in results)
            if replayed and replayed!=len(results):
                raise ValueError("Partial central SNMP bundle replay refused.")
            if begin_cycle:
                if snapshots[0][0]!="system":
                    raise ValueError("Central SNMP cycle requires its System observation first.")
                if not replayed:
                    token=hashlib.sha256(snapshots[0][3].encode()).hexdigest()
                    expected=dict(device=dev["name"],cycle_id=token,started_ts=snapshots[0][2],device_created=dev["created"],device_updated=dev["updated"],credential_revision=_pending_credential_revision(snapshots[0][4]))
                    cursor=manager.db.conn.execute("INSERT INTO monitor_snmp_pending(device,cycle_id,started_ts,device_created,device_updated,credential_revision) VALUES(?,?,?,?,?,?) "
                        "ON CONFLICT(device) DO UPDATE SET cycle_id=excluded.cycle_id,started_ts=excluded.started_ts,device_created=excluded.device_created,device_updated=excluded.device_updated,credential_revision=excluded.credential_revision",
                        (dev["name"],token,snapshots[0][2],dev["created"],dev["updated"],expected["credential_revision"]))
                    saved=manager.db.conn.execute("SELECT * FROM monitor_snmp_pending WHERE device=?",(dev["name"],)).fetchone()
                    if cursor.rowcount!=1 or not saved or dict(saved)!=expected:
                        raise ValueError("Central SNMP pending evidence changed.")
            if _snmp_projection_evidence(conn, dev["name"]) != evidence:
                raise ValueError("Central SNMP cross-category bundle evidence changed.")
            return results


def complete_snmp_cycle(manager, dev, sample_token, callback, *, credential_proof=None):
    """Clear only the exact durable pending cycle with successful projection.

    A crash or error retains the marker. An interrupted cycle requires fresh
    acquisition; there is no hidden replay of incomplete old raw data.
    """
    if getattr(manager.db,"dialect",None) not in CENTRAL_SNMP_BACKENDS:
        raise ValueError("Central SNMP cycle requires SQLite or PostgreSQL storage.")
    if dev.get("snmp_ref") and (not credential_proof or tuple(field for field,_ in credential_proof)!=("snmp_ref",)):
        raise ValueError("Central cycle acquisition credential proof required.")
    token=hashlib.sha256(sample_token.encode()).hexdigest()
    conn=manager.db.conn
    with central_raw_authority(manager,dev,credential_proof):
        current=manager.inv.get(dev["name"])
        pending=conn.execute("SELECT * FROM monitor_snmp_pending WHERE device=?",(dev["name"],)).fetchone()
        if (not current or not current["enabled"] or not pending or pending["cycle_id"]!=token
                or pending["device_created"]!=dev["created"] or pending["device_updated"]!=dev["updated"]
                or current["created"]!=dev["created"] or current["updated"]!=dev["updated"]):
            raise ValueError("Central SNMP cycle identity changed; collect again.")
        import hmac
        revision=pending["credential_revision"]
        if not isinstance(revision,str) or not hmac.compare_digest(revision,_pending_credential_revision(credential_proof)):
            raise ValueError("Pending SNMP acquisition credential changed or unbound; collect again.")
        expected=dict(pending)
        raw_evidence=_snmp_projection_evidence(conn,dev["name"])
        result=central_snmp_projection(manager,dev["name"],callback)
        latest=conn.execute("SELECT * FROM monitor_snmp_pending WHERE device=?",(dev["name"],)).fetchone()
        current=manager.inv.get(dev["name"])
        if (not latest or dict(latest)!=expected or not current or not current["enabled"]
                or current["created"]!=dev["created"] or current["updated"]!=dev["updated"]):
            raise ValueError("Central SNMP pending evidence changed.")
        if conn.execute("DELETE FROM monitor_snmp_pending WHERE device=? AND cycle_id=?",(dev["name"],token)).rowcount!=1:
            raise RuntimeError("Central SNMP cycle completion lost its identity.")
        if conn.execute("SELECT 1 FROM monitor_snmp_pending WHERE device=?",(dev["name"],)).fetchone():
            raise ValueError("Central SNMP pending evidence changed.")
        if _snmp_projection_evidence(conn,dev["name"])!=raw_evidence:
            raise ValueError("Central SNMP projection raw evidence changed.")
        return result


def persist_complete_snmp_cycle(manager, dev, snapshots, callback):
    """Commit all acquired central categories and their projection together.

    This is deliberately not a durable spool of acquired network payloads.
    An interrupted root transaction rolls back; the next authorized poll
    reacquires data instead of trying to reconstruct lost sample contents.
    The old pending marker, if any, survives rollback until a fresh commit.
    """
    if (getattr(manager.db,"dialect",None) not in CENTRAL_SNMP_BACKENDS or not snapshots or snapshots[0][0]!="system"):
        raise ValueError("Central SNMP full commit requires a System snapshot and SQLite or PostgreSQL storage.")
    conn=manager.db.conn
    with conn.lock, ExitStack() as stack:
        if any(any(value is not None for _,value in proof) for _,_,_,_,proof in snapshots if proof is not None):
            stack.enter_context(manager.vault.guard())
        with central_raw_write(manager,dev["name"]):
            result=persist_snmp_bundle(manager,dev,snapshots,begin_cycle=True)
            if all(value is None for value in result):
                # Exact retry of a committed set cannot reproject stale data.
                # An old partial cycle is not a committed full sample.
                if pending_snmp_cycle(manager,dev["name"]):
                    raise ValueError("Previous partial central SNMP cycle requires fresh acquisition.")
                return result
            complete_snmp_cycle(manager,dev,snapshots[0][3],callback,credential_proof=snapshots[0][4])
            return result


def pending_snmp_cycle(manager, device):
    """Read-only presentation without token, credential, or inferred verdict."""
    if getattr(manager.db,"dialect",None) not in CENTRAL_SNMP_BACKENDS:
        return None
    from .site_snmp_controller import ownership
    if ownership(manager,device):
        return None
    row=manager.db.conn.execute("SELECT started_ts FROM monitor_snmp_pending WHERE device=?",(device,)).fetchone()
    return {"started_ts":row["started_ts"],"reason_code":"PERSISTENCE_PENDING",
            "reason_summary":"Central SNMP cycle has not committed all required projections. Review collection status or run a fresh authorized check."} if row else None


def central_network_current(manager, rows, category=None):
    """Filter retained raw rows against the newest local collection watermark.

    Called only after the existing Site source gate. Never refresh a row's
    observation time, nor use a central marker to override Site ownership.
    Pre-increment central rows with no watermark retain legacy behavior.
    """
    if getattr(manager.db,"dialect",None) not in CENTRAL_SNMP_BACKENDS:
        return list(rows)
    from .site_snmp_controller import ownership, marker
    scopes={}
    out=[]
    for row in rows:
        device=row.get("device","")
        kind=category or str(row.get("protocol","")).lower()
        target="network_tables" if kind in {"ip_neighbors","vlan_fdb"} else kind
        if target not in {"network_tables","lldp","cdp"}:
            out.append(row);continue
        key=(device,kind)
        if key not in scopes:
            if ownership(manager,device):
                scopes[key]=(True,None,None)
            else:
                retained=marker(manager,device,kind)
                current=manager.db.latest_monitor_results(device,[("snmp_raw",target)]).get(("snmp_raw",target))
                scopes[key]=(False,retained,current)
        site_owned,retained,current=scopes[key]
        if (site_owned or (retained and retained.get("observed_at")==row.get("ts"))
                or current is None or row.get("ts")==current["ts"]):
            out.append(row)
    return out


def persist_ping(manager, dev, job, result):
    """Typed Ping uses the existing full Channel sample as its retained receipt."""
    from .icmp import validate_result
    from .ping_monitor import job_for
    from .site_collectors import assigned_devices
    raw_keys = {"kind", "target", "status", "value", "values", "detail"}
    local_keys = {"assignment_key", "observed_at", "sample_token"}
    if not isinstance(result, dict) or set(result) - raw_keys - local_keys:
        raise ValueError("Unsupported central Ping result fields.")
    validate_result({k:v for k,v in result.items() if k in raw_keys}, job)
    now = time.time()
    result.setdefault("observed_at", now)
    minted="sample_token" not in result
    if minted:
        result["sample_token"]=uuid.uuid4().hex
    ts, token = result["observed_at"], result["sample_token"]
    if (not numeric(ts) or not now - HISTORY_SECONDS <= ts <= now or
            not isinstance(token, str) or not token or len(token) > 256 or
            result.get("assignment_key", job["key"]) != job["key"]):
        raise ValueError("Central Ping identity or time is invalid.")
    result["assignment_key"] = job["key"]
    result["detail"] = monitor.safe_check_detail(result.get("detail") or "")
    source = str(getattr(manager, "cluster_owner_id", "controller"))
    conn = manager.db.conn
    local = getattr(manager.db, "dialect", "sqlite") == "sqlite"
    scope = projection_transaction if local else write_transaction
    expected_token=_binding_token("central-ping-v1",[dev["name"],dev.get("created"),dev.get("updated"),job["key"],source,
        {k:v for k,v in result.items() if k!="sample_token"}])
    if minted and local:
        result["sample_token"]=token=expected_token
    bound=_require_bound(token,expected_token)
    with scope(conn):
        if not local:
            conn.execute("SELECT name FROM devices WHERE name=? FOR UPDATE",(dev["name"],)).fetchone()
        current = manager.inv.get(dev["name"])
        if (not current or not manager.ping.active(dev["name"]) or
                dev["name"] in assigned_devices(manager) or
                job_for(current, manager.ping.config(dev["name"]))["key"] != job["key"] or
                (not local and (current.get("created"),current.get("updated"))!=(dev.get("created"),dev.get("updated")))):
            raise ValueError("Central Ping configuration or ownership changed; check again.")
        # Central Ping must not swallow projection or alert write failures.
        # Preserve its existing identity and Channel schema; remote/PG paths
        # retain their earlier authority and are not promoted here.
        before = getattr(conn, "central_history_paused", False)
        available=history_space_available(conn) if local else True
        if local:
            ident=hashlib.sha256(token.encode()).hexdigest()
            body=json.dumps([current["name"],job["key"],source,result],sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode("ascii")
            digest=hashlib.sha256(body).hexdigest()
            if _retained_receipt(conn,ident,digest):
                return []
            legacy=manager.channels.for_device(current["name"],"network.ping","icmp")
            # A pre-upgrade latest Channel token is already committed. Reuse
            # its existing validator, but never create a new gap on replay.
            if not (legacy and legacy.get("evaluation",{}).get("sample_token")==token):
                prune_receipts_and_closed_gaps(conn,now)
                available=available and history_resume_allowed(conn,[(current["name"],"ping","icmp")])
                if bound and (current.get("created")!=dev.get("created") or current.get("updated")!=dev.get("updated")):
                    raise ValueError("Central Ping configuration changed; check again.")
                _store_current(conn,(current["name"],"ping","icmp"),result,ident,digest,source,available,bound=bound)
        conn.central_history_paused = local and not available
        try:
            events=monitor.normalize_results(manager, current, [result], source_key=source, target_only=True)
            if not local:
                latest=manager.inv.get(dev["name"])
                if (not latest or (latest.get("created"),latest.get("updated"))!=(dev.get("created"),dev.get("updated"))
                        or dev["name"] in assigned_devices(manager) or not manager.ping.active(dev["name"])
                        or job_for(latest,manager.ping.config(dev["name"]))["key"]!=job["key"]):
                    raise ValueError("Central Ping configuration or ownership changed during projection")
            return events
        finally:
            conn.central_history_paused = before
