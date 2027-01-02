"""PH-2 PostgreSQL core storage backend and distributed coordination.

SQLite remains the zero-dependency development/default backend. PostgreSQL is an
explicit production opt-in. The adapter preserves the existing qmark SQL surface
used by NetConfig while translating it to psycopg safely, bootstraps the same
core schema, and provides PostgreSQL-only SKIP LOCKED worker claiming and
advisory-lock scheduler leadership.
"""
from __future__ import annotations

import hashlib
import math
import re
import threading
import time
from contextlib import contextmanager

from .r8_hold import require_unheld

from .db import (Database, _MIGRATIONS, _Result, _SCHEMA, _schema_statements,
                 backfill_operational_alert_correlation_keys)

SERIAL_ID_TABLES = {
    "path_traces", "ip_mac_changes", "endpoint_moves", "firmware_images", "firmware_plans", "firmware_plan_approvals", "advisory_sources", "advisory_entries", "discovery_ranges", "dns_reconcile_runs", "dhcp_lease_sources", "dhcp_leases", "compliance_exceptions", "device_merges", "wireless_observations", "runs", "scripts", "change_requests", "jobs", "job_results", "compliance_runs",
    "audit", "monitor_results", "alert_rules", "alerts", "syslog_events", "api_tokens",
    "digest_runs", "operational_events", "operational_suppressions", "operational_alerts",
    "maintenance_windows", "notification_deliveries", "report_schedules", "report_runs",
    "incidents", "incident_evidence_links", "incident_case_exports", "protocol_trace_sessions",
    "change_events", "external_events",
    "protocol_trace_events", "distributed_tasks",
    "structured_change_transactions", "telemetry_subscriptions", "telemetry_samples", "telemetry_points",
    "desired_states", "desired_state_runs", "fleet_campaigns", "fleet_campaign_targets",
    "recovery_drills", "network_insights", "analytics_jobs", "l3_route_observations",
    "service_entities", "service_dependencies", "l3_interface_observations", "correlation_hypotheses",
    "external_sources", "external_ingest_receipts", "correlation_runs",
    "change_planning_evidence", "change_plans",
}

# Some shared monitoring tables have generated keys other than "id".
SERIAL_KEYS = {**{table: "id" for table in SERIAL_ID_TABLES},
               "notification_policy_revisions": "revision", "cloud_budget_waiters": "seq"}

CONFLICT_KEYS = {
    "groups": ("name",),
    "group_members": ("group_name", "device_name"),
    "device_facts": ("device",),
    "arp_entries": ("device", "ip"),
    "mac_table": ("device", "mac"),
    "ip_neighbors": ("device", "ip", "ifindex", "mac"),
    "vlan_fdb": ("device", "fdb_id", "mac", "ifindex", "bridge_port"),
    "l2_neighbors": ("device", "protocol", "local_port", "sys_name", "chassis_id", "port_id"),
    "topology_device_identity": ("device",),
    "topology_interface_identity": ("device", "ifindex"),
    "mib_values": ("device", "oid"),
    "mib_poll_status": ("device",),
    "storage_meta": ("key",),
    "protocol_profiles": ("device",),
    "vendor_model_packs": ("name",),
    "device_model_bindings": ("device",),
    "external_events": ("source_system", "source_event_id"),
}


def _qmark(sql: str) -> str:
    """Translate DB-API qmark placeholders without touching quoted literals."""
    out = []
    quote = None
    i = 0
    while i < len(sql):
        ch = sql[i]
        if quote:
            out.append(ch)
            if ch == quote:
                if i + 1 < len(sql) and sql[i + 1] == quote:
                    out.append(sql[i + 1]); i += 1
                else:
                    quote = None
        elif ch in ("'", '"'):
            quote = ch; out.append(ch)
        elif ch == "?":
            out.append("%s")
        else:
            out.append(ch)
        i += 1
    return "".join(out)


def _portable_type(text: str) -> str:
    text = re.sub(r"\bINTEGER\s+PRIMARY\s+KEY\s+AUTOINCREMENT\b", "BIGSERIAL PRIMARY KEY", text,
                  flags=re.I)
    if re.match(r"\s*CREATE TABLE IF NOT EXISTS interface_stats\s*\(",text,re.I):
        for col in ("speed","in_octets","out_octets","in_errors","out_errors"):
            text=re.sub(r"\b"+col+r"\s+INTEGER\b",col+" BIGINT",text,flags=re.I)
    text = re.sub(r"\bBLOB\b", "BYTEA", text, flags=re.I)
    text = re.sub(r"\bREAL\b", "DOUBLE PRECISION", text, flags=re.I)
    return text


def _rewrite_insert(sql: str) -> str:
    m = re.match(r"\s*INSERT\s+OR\s+(IGNORE|REPLACE)\s+INTO\s+([A-Za-z_][A-Za-z0-9_]*)\s*"
                 r"\(([^)]*)\)\s*(.*)$", sql, flags=re.I | re.S)
    if not m:
        return sql
    mode, table, cols_raw, rest = m.groups()
    cols = [c.strip() for c in cols_raw.split(",")]
    base = f"INSERT INTO {table} ({cols_raw}) {rest}"
    if mode.upper() == "IGNORE":
        return base + " ON CONFLICT DO NOTHING"
    keys = CONFLICT_KEYS.get(table.lower())
    if not keys:
        raise RuntimeError(f"PostgreSQL compatibility has no conflict key for {table}")
    update_cols = [c for c in cols if c.lower() not in {k.lower() for k in keys}]
    if not update_cols:
        return base + f" ON CONFLICT ({','.join(keys)}) DO NOTHING"
    sets = ",".join(f"{c}=EXCLUDED.{c}" for c in update_cols)
    return base + f" ON CONFLICT ({','.join(keys)}) DO UPDATE SET {sets}"


def translate_sql(sql: str) -> str:
    return _qmark(_rewrite_insert(sql.strip()))


def postgres_schema_statements(*, indexes=None):
    return [_portable_type(stmt) for stmt in _schema_statements(indexes=indexes)]


class PostgresConnectionLost(RuntimeError):
    """Connection failed. Writes are never replayed because commit outcome may be unknown."""


class PostgresTransactionBusy(RuntimeError):
    """Bounded transaction concurrency budget was exhausted."""


def _sqlstate(exc):
    state = getattr(exc, "sqlstate", None)
    if not state:
        state = getattr(getattr(exc, "diag", None), "sqlstate", None)
    return str(state or "")


def _connection_failure(exc, raw=None):
    state = _sqlstate(exc)
    if state.startswith("08"):
        return True
    closed = getattr(raw, "closed", False)
    return bool(closed)


def _retryable_transaction_failure(exc):
    return _sqlstate(exc) in {"40001", "40P01"}


def _read_only_sql(sql):
    head = str(sql or "").lstrip().split(None, 1)
    # SELECT is not necessarily read-only: session advisory operations and
    # set_config must never be replayed after ambiguous connection failure.
    return bool(head and head[0].upper() in {"SELECT", "SHOW", "VALUES"}
                and not re.search(r"\b(?:pg_(?:try_)?advisory_\w+|set_config|nextval|setval)\s*\(", sql, re.I))


class PostgresConn:
    def __init__(self, raw, reconnect=None):
        self._c = raw
        self._reconnect = reconnect
        self.lock = threading.RLock()
        self.dialect = "postgres"
        self._session_generation = 0
        self._transaction_depth = 0
        self._transaction_lost = False
        self.strict_site_projection = False

    @property
    def session_generation(self):
        return self._session_generation

    @property
    def raw(self):
        return self._c

    def _recover_connection(self):
        if self._reconnect is None:
            return False
        old = self._c
        self._c = self._reconnect()
        self._session_generation += 1
        try:
            old.close()
        except Exception:
            pass
        return True

    def execute(self, sql, params=()):
        # With parameters the driver reads every '%' as a placeholder marker;
        # escape literal ones (e.g. LIKE 'vendor.%') before qmark conversion.
        q = translate_sql(sql.replace("%", "%%") if params else sql)
        table = None
        im = re.match(r"\s*INSERT\s+INTO\s+([A-Za-z_][A-Za-z0-9_]*)", q, re.I)
        if im:
            table = im.group(1).lower()
            if table in SERIAL_KEYS and " RETURNING " not in q.upper():
                q += " RETURNING " + SERIAL_KEYS[table]
        with self.lock:
            require_unheld()
            if self._transaction_lost and self._transaction_depth:
                raise PostgresConnectionLost("PostgreSQL transaction lost; statements are refused until it exits")
            try:
                cur = self._c.execute(q, tuple(params)) if params else self._c.execute(q)
            except Exception as exc:
                if not _connection_failure(exc, self._c):
                    raise
                if self._transaction_depth:
                    self._transaction_lost = True
                    raise PostgresConnectionLost("PostgreSQL connection lost inside transaction; not replayed") from exc
                recovered = self._recover_connection()
                if recovered and _read_only_sql(q):
                    cur = self._c.execute(q, tuple(params)) if params else self._c.execute(q)
                else:
                    raise PostgresConnectionLost(
                        "PostgreSQL connection was lost; write/transaction was not replayed because outcome may be unknown"
                    ) from exc
            try:
                rows = cur.fetchall() if cur.description else []
            except Exception as exc:
                if not _connection_failure(exc, self._c):
                    raise
                # Execution already returned: result retrieval failure cannot
                # establish whether the statement took effect. Never replay it.
                if self._transaction_depth:
                    self._transaction_lost = True
                    raise PostgresConnectionLost(
                        "PostgreSQL connection lost retrieving transaction result; not replayed"
                    ) from exc
                try:
                    self._recover_connection()
                except Exception:
                    pass
                raise PostgresConnectionLost(
                    "PostgreSQL result retrieval lost; statement was not replayed because outcome may be unknown"
                ) from exc
            lastrowid = None
            if table in SERIAL_KEYS and rows:
                first = rows[0]
                key = SERIAL_KEYS[table]
                # Explicit RETURNING may omit the generated key. Never infer
                # it from an unrelated named field.
                if isinstance(first, dict):
                    lastrowid = first.get(key)
                else:
                    lastrowid = first[0]
            return _Result(rows, lastrowid, cur.rowcount, cur.description)

    def executescript(self, sql):
        with self.lock:
            require_unheld()
            for stmt in [_portable_type(x.strip()) for x in sql.split(";") if x.strip()]:
                self._c.execute(stmt)

    def commit(self):
        # Core PostgreSQL connection runs autocommit to avoid idle transactions.
        return None

    def close(self):
        with self.lock:
            self._c.close()

    @contextmanager
    def transaction(self):
        with self.lock:
            require_unheld()
            if self._transaction_lost and self._transaction_depth:
                raise PostgresConnectionLost("Cannot enter a lost PostgreSQL transaction")
            self._transaction_depth += 1
            try:
                with self._c.transaction():
                    yield self
                    require_unheld()
                    if self._transaction_lost:
                        raise PostgresConnectionLost("PostgreSQL transaction lost; not replayed")
            except BaseException as exc:
                if self._transaction_lost or _connection_failure(exc, self._c):
                    self._transaction_lost = True
                    if self._transaction_depth == 1:
                        try:
                            self._recover_connection()
                        except Exception:
                            pass
                    raise PostgresConnectionLost(
                        "PostgreSQL connection was lost inside a transaction; transaction was not replayed"
                    ) from exc
                raise
            finally:
                self._transaction_depth -= 1
                if not self._transaction_depth:
                    self._transaction_lost = False


    @contextmanager
    def read_transaction(self):
        """A root read-only snapshot, like the SQLite one: one consistent view."""
        with self.lock:
            if self._transaction_depth:
                raise RuntimeError("Read snapshot must own its root transaction")
            with self.transaction():
                self.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
                yield self


class PostgresDatabase(Database):
    dialect = "postgres"
    distributed_capable = True

    def __init__(self, params=None, conninfo=None, driver=None, *,
                 max_concurrent_transactions=8, transaction_acquire_timeout=5.0,
                 transaction_retry_attempts=3, recovery_fence=None):
        self.path = "postgresql"
        self._recovery_fence = recovery_fence
        if driver is None:
            import psycopg as driver  # optional dependency, loaded only when selected
        self._driver = driver
        self._conninfo = conninfo
        self._connect_kwargs = dict(params or {})
        self._connect_kwargs.setdefault("connect_timeout", 5)
        self._connect_kwargs["autocommit"] = True
        try:
            from psycopg.rows import dict_row
            self._connect_kwargs["row_factory"] = dict_row
        except Exception:
            pass
        self._max_concurrent_transactions = max(1, min(int(max_concurrent_transactions), 64))
        self._transaction_acquire_timeout = max(0.05, min(float(transaction_acquire_timeout), 60.0))
        self._transaction_retry_attempts = max(1, min(int(transaction_retry_attempts), 8))
        self._transaction_budget = threading.BoundedSemaphore(self._max_concurrent_transactions)
        raw = self._connect_raw()
        self._lock = threading.RLock()
        # PostgresConn offers the same interface as the SQLite _LockedConn it replaces here.
        self.conn = PostgresConn(raw, reconnect=self._connect_raw)  # type: ignore[assignment]
        # As with SQLite, migrate additive columns before creating indexes that
        # may reference those newer columns. This is essential for upgrades.
        for stmt in postgres_schema_statements(indexes=False):
            raw.execute(stmt)
        self._migrate_postgres()
        for stmt in postgres_schema_statements(indexes=True):
            raw.execute(stmt)
        self._stamp_schema_revision()
        self._held_advisory = {}
        # Saved monitor-check catalog, then the local administrative journals,
        # each under its own verified contract.
        from .local_storage import initialize_all
        from .monitor_checks import migrate_config
        try:
            migrate_config(self.conn)
            initialize_all(self)
        except BaseException:
            self.conn.close()
            raise

    def _connect_raw(self):
        require_unheld()
        kwargs = dict(self._connect_kwargs)
        witness = getattr(self, '_recovery_fence', None)
        if witness is not None:
            if self._conninfo:
                raise RuntimeError('Retired-source fence requires exact configured PostgreSQL endpoint')
            _validate_fence_endpoint(kwargs, witness)
            # libpq normally prefers GSS encryption to TLS when available.
            kwargs['gssencmode'] = 'disable'
        try:
            raw = (self._driver.connect(self._conninfo, **kwargs) if self._conninfo
                   else self._driver.connect(**kwargs))
        except Exception:
            if witness is not None:
                raise RuntimeError('Retired-source fence target connection unavailable') from None
            raise
        if witness is not None:
            try:
                check_retired_source(raw, kwargs, witness['source_database'], expected=witness)
            except BaseException:
                raw.close()
                raise
        return raw

    def run_retryable_transaction(self, callback, *, max_attempts=None):
        """Run a database-only callback in a dedicated transaction with bounded retries.

        Only serialization failures (40001) and deadlocks (40P01) are retried.
        Connection failures are never replayed because the commit outcome may be
        unknown. Callers must keep network/device side effects outside callback.
        """
        attempts = self._transaction_retry_attempts if max_attempts is None else max(1, min(int(max_attempts), 8))
        if not self._transaction_budget.acquire(timeout=self._transaction_acquire_timeout):
            raise PostgresTransactionBusy("PostgreSQL transaction concurrency budget exhausted")
        try:
            last = None
            for attempt in range(1, attempts + 1):
                raw = self._connect_raw()
                conn = PostgresConn(raw)
                try:
                    with conn.transaction():
                        result = callback(conn)
                        require_unheld()
                        return result
                except Exception as exc:
                    last = exc
                    if _connection_failure(exc, raw):
                        raise PostgresConnectionLost(
                            "PostgreSQL connection lost during dedicated transaction; transaction not replayed"
                        ) from exc
                    if not _retryable_transaction_failure(exc) or attempt >= attempts:
                        raise
                    time.sleep(min(0.05 * (2 ** (attempt - 1)), 0.5))
                finally:
                    try:
                        raw.close()
                    except Exception:
                        pass
            if last is None:
                raise RuntimeError("PostgreSQL transaction failed without a recorded error")
            raise last
        finally:
            self._transaction_budget.release()

    def resilience_status(self):
        return {
            "backend": "postgres",
            "max_concurrent_transactions": self._max_concurrent_transactions,
            "transaction_acquire_timeout_seconds": self._transaction_acquire_timeout,
            "transaction_retry_attempts": self._transaction_retry_attempts,
            "retryable_sqlstates": ["40001", "40P01"],
            "connection_failure_write_replay": False,
        }

    def _migrate_postgres(self):
        # Only the small current-state table is widened, never history tables.
        columns=self.conn.execute(
            "SELECT column_name FROM information_schema.columns WHERE table_schema=current_schema() "
            "AND table_name='interface_stats' AND data_type='integer'").fetchall()
        for row in columns:
            col=row["column_name"]
            if col in {"speed","in_octets","out_octets","in_errors","out_errors"}:
                self.conn.execute(f"ALTER TABLE interface_stats ALTER COLUMN {col} TYPE BIGINT")
        for table, col, coldef in _MIGRATIONS:
            row = self.conn.execute(
                "SELECT column_name FROM information_schema.columns "
                "WHERE table_schema=current_schema() AND table_name=? AND column_name=?",
                (table, col)).fetchone()
            if not row:
                self.conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {_portable_type(coldef)}")
        # MC-3 normalized evidence indexes/backfill mirror the SQLite additive migration.
        self.conn.execute("UPDATE operational_events SET observed_at=last_ts WHERE observed_at=0")
        self.conn.execute("UPDATE operational_events SET domain='NETWORK' WHERE source_type IN ('snmp_trap','snmp_poll') AND domain='SYSTEM'")
        self.conn.execute("UPDATE operational_events SET domain='CONFIGURATION' WHERE event_type IN ('CONFIG_CHANGE','CONFIGURATION_CHANGE')")
        self.conn.execute("UPDATE operational_events SET domain='SECURITY' WHERE (UPPER(event_type) LIKE '%AUTH%' OR UPPER(event_type) LIKE '%LOGIN%')")
        self.conn.execute("UPDATE operational_events SET entity_type='interface', entity_id=CASE WHEN interface<>'' THEN interface ELSE ifindex END, resource=CASE WHEN resource='' THEN CASE WHEN interface<>'' THEN interface ELSE ifindex END ELSE resource END WHERE entity_type='unknown' AND (interface<>'' OR ifindex<>'')")
        self.conn.execute("UPDATE operational_events SET entity_type='device', entity_id=device WHERE entity_type='unknown' AND device<>''")
        self.conn.execute("UPDATE operational_events SET entity_type='source', entity_id=source WHERE entity_type='unknown' AND source<>''")
        self.conn.execute("CREATE INDEX IF NOT EXISTS idx_operational_events_domain_time ON operational_events(domain, observed_at DESC)")
        self.conn.execute("CREATE INDEX IF NOT EXISTS idx_operational_events_entity_time ON operational_events(entity_type, entity_id, observed_at DESC)")
        self.conn.execute("CREATE INDEX IF NOT EXISTS idx_operational_events_evidence_ref ON operational_events(evidence_ref)")
        self.conn.execute("UPDATE operational_alerts SET last_event_id=event_id WHERE last_event_id IS NULL")
        backfill_operational_alert_correlation_keys(self.conn)
        self.conn.execute("CREATE INDEX IF NOT EXISTS idx_operational_alert_correlation ON operational_alerts(correlation_key, state, last_ts DESC)")
        self.conn.execute("CREATE INDEX IF NOT EXISTS idx_external_events_tenant_source_time ON external_events(tenant_id, source_key, received_ts, id)")
        self._backfill_incident_evidence_timing()

    @staticmethod
    def _task_clock(conn, now):
        # Existing explicit timestamps remain available for deterministic
        # callers. Operational callers use the shared database clock.
        if not conn._transaction_depth:
            raise RuntimeError("Distributed task clock requires an owning transaction")
        if now is None:
            row=conn.execute("SELECT EXTRACT(EPOCH FROM clock_timestamp()) AS stamp").fetchone()
            now=row["stamp"] if row else None
        if now is None or not math.isfinite(float(now)) or float(now)<=0:
            raise ValueError("Distributed task clock unavailable")
        return float(now)

    def enqueue_distributed_task(self, queue, kind, payload, now=None, available_ts=None, replay_safe=False):
        with self._task_transaction() as conn:
            stamp=self._task_clock(conn,now)
            available=stamp if available_ts is None else float(available_ts)
            if not math.isfinite(available):
                raise ValueError("Distributed task availability clock unavailable")
            row=conn.execute("INSERT INTO distributed_tasks(queue,kind,payload,state,available_ts,replay_safe,created_ts,updated_ts) "
                             "VALUES(?,?,?,'PENDING',?,?,?,?) RETURNING *",
                             (queue or "default",kind,payload or "{}",available,int(bool(replay_safe)),stamp,stamp)).fetchone()
            if not row:
                raise RuntimeError("Distributed task enqueue receipt unavailable")
            receipt=dict(row)
            if type(receipt.get("id")) is not int or receipt["id"] <= 0:
                raise RuntimeError("Distributed task enqueue receipt inconsistent")
            self._require_task_receipt(
                receipt, queue=queue or "default", kind=kind, payload=payload or "{}",
                state="PENDING", available_ts=available, replay_safe=int(bool(replay_safe)),
                created_ts=stamp, updated_ts=stamp, claimed_by="", claimed_instance="",
                claim_token="", claim_generation=0, attempts=0, claim_ts=None,
                lease_until=None, result="", error="", recovery_reason="")
        return receipt

    def claim_distributed_task(self, queue, worker_id, now=None, lease_seconds=60, instance_id=""):
        token = self._claim_token()
        with self.conn.lock:
            if self.conn._transaction_depth:
                raise RuntimeError("Distributed task claim must commit before work admission")
            raw = self.conn.raw
            require_unheld()
            with self.conn.transaction():
                now=self._task_clock(self.conn,now)
                lease_until=now+max(5,int(lease_seconds))
                if not math.isfinite(lease_until):
                    raise ValueError("Distributed task lease unavailable")
                cur = raw.execute(
                    "SELECT * FROM distributed_tasks WHERE queue=%s AND available_ts<=%s AND updated_ts<=%s "
                    "AND state='PENDING' ORDER BY id FOR UPDATE SKIP LOCKED LIMIT 1",
                    (queue or "default", now, now))
                row = cur.fetchone()
                if not row:
                    return None
                row = dict(row)
                task_id = row["id"]
                attempts = int(row.get("attempts", 0) if isinstance(row, dict) else row[8]) + 1
                generation = int(row.get("claim_generation", 0) if isinstance(row, dict) else 0) + 1
                mutation = raw.execute(
                    "UPDATE distributed_tasks SET state='CLAIMED',claimed_by=%s,claimed_instance=%s,"
                    "claim_ts=%s,lease_until=%s,attempts=%s,claim_generation=%s,claim_token=%s,"
                    "recovery_reason='',updated_ts=%s WHERE id=%s AND state='PENDING'",
                    (worker_id, str(instance_id or "")[:128], float(now), lease_until, int(attempts),
                     int(generation), token, float(now), int(task_id)))
                if mutation.rowcount != 1:
                    raise RuntimeError("Distributed task claim receipt inconsistent")
                out = raw.execute("SELECT * FROM distributed_tasks WHERE id=%s", (int(task_id),)).fetchone()
                if not out:
                    raise RuntimeError("Distributed task claim receipt changed; no work admitted")
                receipt = dict(out)
                self._require_task_receipt(
                    receipt, id=int(task_id), state="CLAIMED", claimed_by=worker_id,
                    claimed_instance=str(instance_id or "")[:128], claim_ts=float(now),
                    lease_until=lease_until, attempts=int(attempts), claim_generation=int(generation),
                    claim_token=token, recovery_reason="", updated_ts=float(now))
                # Preserve the locked input fields which this mutation does not change.
                for key in ("queue", "kind", "payload", "available_ts", "replay_safe", "created_ts", "result", "error"):
                    if key not in row or key not in receipt or row[key] != receipt[key]:
                        raise RuntimeError("Distributed task claim receipt inconsistent")
                require_unheld()
        return receipt

    @contextmanager
    def _task_transaction(self):
        """Own the durable commit; a returned receipt is never a later read."""
        with self.conn.lock:
            if self.conn._transaction_depth:
                raise RuntimeError("Distributed task mutation requires an owning transaction")
            with self.conn.transaction():
                yield self.conn

    @staticmethod
    def _require_task_receipt(receipt, **expected):
        # A row returned by the mutation is evidence only if all expected
        # fields are present and match. Refuse before the owning commit.
        if any(key not in receipt or receipt[key] != value for key, value in expected.items()):
            raise RuntimeError("Distributed task mutation receipt inconsistent")

    def renew_distributed_task(self, task_id, worker_id, claim_token, claim_generation, now, lease_seconds=60):
        if not claim_token or claim_generation is None:
            raise ValueError("claim_token and claim_generation are required to renew a distributed task")
        with self._task_transaction() as conn:
            stamp=self._task_clock(conn,now)
            lease_until=stamp+max(5,int(lease_seconds))
            if not math.isfinite(lease_until):
                raise ValueError("Distributed task lease unavailable")
            row = conn.execute(
                "UPDATE distributed_tasks SET lease_until=GREATEST(lease_until,?),updated_ts=? "
                "WHERE id=? AND state='CLAIMED' AND claimed_by=? AND claim_token=? "
                "AND claim_generation=? AND lease_until>=? AND updated_ts<=? RETURNING *",
                (lease_until, stamp, int(task_id), str(worker_id), str(claim_token),
                 int(claim_generation), stamp, stamp)).fetchone()
            if not row:
                raise ValueError("distributed task lease is stale or no longer owned by this worker")
            receipt = dict(row)
            self._require_task_receipt(receipt, id=int(task_id), state="CLAIMED",
                                       claimed_by=str(worker_id), claim_token=str(claim_token),
                                       claim_generation=int(claim_generation), updated_ts=stamp)
            lease = receipt.get("lease_until")
            if lease is None or not math.isfinite(float(lease)) or float(lease) < lease_until:
                raise RuntimeError("Distributed task renewal receipt inconsistent")
        return receipt

    def finish_distributed_task(self, task_id, worker_id, now, ok=True, result="", error="",
                                claim_token=None, claim_generation=None):
        if not claim_token or claim_generation is None:
            raise ValueError("claim_token and claim_generation are required to finish a distributed task")
        with self._task_transaction() as conn:
            stamp=self._task_clock(conn,now)
            row = conn.execute(
                "UPDATE distributed_tasks SET state=?,result=?,error=?,lease_until=NULL,updated_ts=? "
                "WHERE id=? AND state='CLAIMED' AND claimed_by=? AND claim_token=? "
                "AND claim_generation=? AND lease_until>=? AND updated_ts<=? RETURNING *",
                ("DONE" if ok else "FAILED", result or "", error or "", stamp, int(task_id),
                 str(worker_id), str(claim_token), int(claim_generation), stamp, stamp)).fetchone()
            if not row:
                raise ValueError("distributed task finish rejected: stale/expired fencing token")
            receipt = dict(row)
            self._require_task_receipt(receipt, id=int(task_id), state="DONE" if ok else "FAILED",
                                       claimed_by=str(worker_id), claim_token=str(claim_token),
                                       claim_generation=int(claim_generation), updated_ts=stamp,
                                       lease_until=None, result=result or "", error=error or "")
        return receipt

    def requeue_distributed_task(self, task_id, now, reason=""):
        with self._task_transaction() as conn:
            stamp=self._task_clock(conn,now)
            row = conn.execute("SELECT * FROM distributed_tasks WHERE id=? FOR UPDATE", (int(task_id),)).fetchone()
            if not row:
                raise ValueError("unknown distributed task")
            if row["state"] != "RECOVERY_REQUIRED":
                raise ValueError("only RECOVERY_REQUIRED distributed tasks can be requeued")
            if row["replay_safe"] != 1:
                raise ValueError("distributed task is not declared replay-safe; manual recovery is required")
            out = conn.execute(
                "UPDATE distributed_tasks SET state='PENDING',claimed_by='',claimed_instance='',claim_ts=NULL,"
                "lease_until=NULL,claim_token='',available_ts=?,recovery_reason=?,updated_ts=? "
                "WHERE id=? AND state='RECOVERY_REQUIRED' AND replay_safe=1 AND claim_generation=? "
                "AND claim_token=? AND updated_ts<=? RETURNING *",
                (stamp, str(reason or "explicit replay approved")[:500], stamp, int(task_id),
                 row["claim_generation"], row["claim_token"], stamp)).fetchone()
            if not out:
                raise ValueError("distributed task recovery state changed concurrently")
            receipt = dict(out)
            self._require_task_receipt(receipt, id=int(task_id), state="PENDING", claimed_by="",
                                       claimed_instance="", claim_token="", claim_ts=None, lease_until=None,
                                       claim_generation=row["claim_generation"], replay_safe=1,
                                       available_ts=stamp, updated_ts=stamp,
                                       recovery_reason=str(reason or "explicit replay approved")[:500])
        return receipt

    def recover_expired_distributed_tasks(self, now=None, limit=100):
        limit = min(5000, max(1, int(limit)))
        recovered = []
        with self.conn.lock:
            if self.conn._transaction_depth:
                raise RuntimeError("Distributed task recovery must commit before reconciliation")
            raw = self.conn.raw
            require_unheld()
            with self.conn.transaction():
                now=self._task_clock(self.conn,now)
                cur = raw.execute(
                    "SELECT * FROM distributed_tasks WHERE state='CLAIMED' AND lease_until<%s AND updated_ts<=%s "
                    "ORDER BY id FOR UPDATE SKIP LOCKED LIMIT %s", (now, now, limit))
                rows = cur.fetchall()
                snapshots = [dict(row) for row in rows]
                for before in snapshots:
                    task_id = int(before["id"])
                    reason = "worker lease expired; automatic replay disabled"
                    mutation = raw.execute(
                        "UPDATE distributed_tasks SET state='RECOVERY_REQUIRED',lease_until=NULL,"
                        "recovery_reason=%s,updated_ts=%s WHERE id=%s AND state='CLAIMED' AND lease_until<%s AND updated_ts<=%s",
                        (reason, now, task_id, now, now))
                    if mutation.rowcount != 1:
                        raise RuntimeError("Distributed recovery receipt inconsistent")
                    receipt = raw.execute("SELECT * FROM distributed_tasks WHERE id=%s", (task_id,)).fetchone()
                    recovered.append(self._validate_recovery_receipt(before, receipt, now, reason))
                for receipt in recovered:
                    current = raw.execute("SELECT * FROM distributed_tasks WHERE id=%s", (receipt["id"],)).fetchone()
                    if current is None or dict(current) != receipt:
                        raise RuntimeError("Distributed recovery receipt inconsistent")
                require_unheld()
        return recovered

    @staticmethod
    def _lock_key(name):
        raw = hashlib.sha256(str(name).encode("utf-8")).digest()[:8]
        value = int.from_bytes(raw, "big", signed=False)
        return value - (1 << 64) if value >= (1 << 63) else value

    def try_advisory_lock(self, name):
        with self.conn.lock:
            key = self._lock_key(name)
            generation = int(getattr(self.conn, "session_generation", 0))
            held_generation = self._held_advisory.get(key)
            if held_generation == generation:
                # Force a round trip before trusting a session-scoped lock. A read
                # reconnect increments session_generation; the old lock is then known
                # to be gone and must be reacquired/fenced against peer nodes.
                try:
                    self.conn.execute("SELECT 1 AS ok").fetchone()
                except Exception:
                    return False
                generation = int(getattr(self.conn, "session_generation", 0))
                if held_generation == generation:
                    return True
                self._held_advisory.pop(key, None)
            elif held_generation is not None:
                # The PostgreSQL session changed; all session-scoped locks from the
                # prior generation are gone. Never trust stale in-process lock state.
                self._held_advisory.pop(key, None)
            row = self.conn.execute("SELECT pg_try_advisory_lock(?) AS locked", (key,)).fetchone()
            generation = int(getattr(self.conn, "session_generation", 0))
            ok = bool(row and row["locked"])
            if ok:
                self._held_advisory[key] = generation
            return ok

    def acquire_monitor_device(self, device):
        """Conservative per-device exclusion for existing central PG checks.

        Unlike the singleton poller lock, a second caller on this session
        cannot reenter a device claim. This is session authority, not proof
        that an external worker has stopped after session loss.
        """
        name = "netconfig:monitor:device:" + str(device)
        with self.conn.lock:
            key = self._lock_key(name)
            if self._held_advisory.get(key) == self.conn.session_generation:
                return None
            if not self.try_advisory_lock(name):
                return None
            generation = self.conn.session_generation
            receipt = (name, generation, self._claim_token())
            if not hasattr(self, "_monitor_device_receipts"):
                self._monitor_device_receipts: dict = {}
            # Retire obsolete local receipts when a new session is admitted.
            self._monitor_device_receipts = {n:r for n,r in self._monitor_device_receipts.items()
                                             if r[1] == generation}
            self._monitor_device_receipts[name] = receipt
            return receipt

    def require_monitor_device(self, receipt):
        name, generation, _ = receipt
        with self.conn.lock:
            if getattr(self, "_monitor_device_receipts", {}).get(name) != receipt:
                raise RuntimeError("PostgreSQL monitor work ownership changed; discard stale work")
            self.require_advisory_generation(name, generation)

    def release_monitor_device(self, receipt):
        name, generation, _ = receipt
        with self.conn.lock:
            receipts = getattr(self, "_monitor_device_receipts", {})
            if receipts.get(name) != receipt:
                return False
            if (self.conn.session_generation != generation or
                    self._held_advisory.get(self._lock_key(name)) != generation):
                receipts.pop(name, None)
                return False
            released = self.advisory_unlock(name)
            receipts.pop(name, None)
            return released

    def require_advisory_generation(self, name, generation):
        """Verify an already-held lock without taking or renewing authority.

        The generation is captured at admission; a reconnect invalidates it.
        Callers requiring atomic publication must hold conn.transaction().
        """
        with self.conn.lock:
            key = self._lock_key(name)
            if (generation is None or self.conn.session_generation != generation
                    or self._held_advisory.get(key) != generation):
                raise RuntimeError("PostgreSQL scheduler ownership changed; discard stale work")
            self.conn.execute("SELECT 1 AS ok").fetchone()
            if self.conn.session_generation != generation or self._held_advisory.get(key) != generation:
                raise RuntimeError("PostgreSQL scheduler ownership changed; discard stale work")

    def advisory_unlock(self, name):
        with self.conn.lock:
            key = self._lock_key(name)
            generation = int(getattr(self.conn, "session_generation", 0))
            held_generation = self._held_advisory.get(key)
            if held_generation is None:
                return True
            if held_generation != generation:
                self._held_advisory.pop(key, None)
                return True
            row = self.conn.execute("SELECT pg_advisory_unlock(?) AS unlocked", (key,)).fetchone()
            self._held_advisory.pop(key, None)
            return bool(row and row["unlocked"])

    def close(self):
        generation = int(getattr(self.conn, "session_generation", 0))
        for key, held_generation in list(getattr(self, "_held_advisory", {}).items()):
            if held_generation != generation:
                continue
            try:
                self.conn.execute("SELECT pg_advisory_unlock(?) AS unlocked", (key,))
            except Exception:
                pass
        self._held_advisory.clear()
        self.conn.close()


def postgres_params(settings, password=None):
    host = str(settings.get("pg_host") or "").strip()
    dbname = str(settings.get("pg_dbname") or "").strip()
    if not host or not dbname:
        raise RuntimeError("PostgreSQL core requires pg_host and pg_dbname")
    out = {"host": host, "dbname": dbname, "port": int(settings.get("pg_port") or 5432)}
    user = str(settings.get("pg_user") or "").strip()
    sslmode = str(settings.get("pg_sslmode") or "").strip()
    if user:
        out["user"] = user
    if sslmode:
        out["sslmode"] = sslmode
    if password:
        out["password"] = password
    out["application_name"] = str(settings.get("core_db_application_name") or "netconfig")[:63]
    return out



# The operator/DBA retains exclusive custody of the single writable PostgreSQL
# cluster and keeps the retired source database closed to connections. These
# checks are NOT a lease between independent primaries or a HA rejoin grant.
RETIRED_SOURCE_FENCE = 'pg_retired_source_fence'
_FENCE_FORMAT = 'netconfig-pg-retired-source-v1'
_FENCE_NAME = re.compile(r'[A-Za-z_][A-Za-z0-9_$.-]{0,62}')
_FENCE_FIELDS = frozenset({'format', 'host', 'port', 'cluster_id', 'source_database',
                           'source_oid', 'target_database', 'target_oid'})
_FENCE_QUERY = """SELECT src.datname::text AS source_database, src.oid::bigint AS source_oid,
    dst.datname::text AS target_database, dst.oid::bigint AS target_oid,
    src.datallowconn AS source_open, dst.datallowconn AS target_open,
    src.datistemplate AS source_template, dst.datistemplate AS target_template,
    pg_catalog.pg_is_in_recovery() AS in_recovery,
    pg_catalog.current_setting('transaction_read_only') AS read_only,
    (SELECT system_identifier::text FROM pg_catalog.pg_control_system()) AS cluster_id,
    (SELECT count(*) FROM pg_catalog.pg_stat_activity WHERE datid=src.oid) AS source_sessions,
    (SELECT count(*) FROM pg_catalog.pg_stat_activity WHERE datid=dst.oid
        AND pid<>pg_catalog.pg_backend_pid()) AS target_sessions,
    (SELECT count(*) FROM pg_catalog.pg_prepared_xacts WHERE database=src.datname) AS source_prepared,
    (SELECT count(*) FROM pg_catalog.pg_prepared_xacts WHERE database=dst.datname) AS target_prepared
    FROM pg_catalog.pg_database src CROSS JOIN pg_catalog.pg_database dst
    WHERE src.datname=%s AND dst.datname=pg_catalog.current_database()"""


def _fence_name(value):
    return isinstance(value, str) and bool(_FENCE_NAME.fullmatch(value))


def _validate_fence_endpoint(params, expected=None):
    host = params.get('host')
    port = params.get('port')
    if (not isinstance(host, str) or not host or any(c.isspace() or c in ',/\\' for c in host)
            or type(port) is not int or not 0 < port <= 65535
            or params.get('sslmode') != 'verify-full' or not _fence_name(params.get('dbname'))
            or not params.get('user') or not params.get('password')):
        raise RuntimeError('Retired-source fence requires one explicit TLS verify-full PostgreSQL endpoint and credential')
    if expected is None:
        return
    if (not isinstance(expected, dict) or set(expected) != _FENCE_FIELDS
            or expected['format'] != _FENCE_FORMAT or expected['host'] != host
            or type(expected['port']) is not int or expected['port'] != port
            or expected['target_database'] != params['dbname']
            or not _fence_name(expected['source_database'])
            or expected['source_database'] == expected['target_database']
            or not isinstance(expected['cluster_id'], str)
            or not re.fullmatch(r'[1-9][0-9]{0,19}', expected['cluster_id'])
            or any(type(expected[k]) is not int or not 0 < expected[k] < 2**32
                   for k in ('source_oid', 'target_oid'))
            or expected['source_oid'] == expected['target_oid']):
        raise RuntimeError('Retired-source fence identity/configuration changed or malformed')


def check_retired_source(raw, params, source_database, *, expected=None, cutover=False):
    """Read server-native fencing evidence on the exact target connection.

    No DDL, session termination, privilege grant or source connection. One
    bounded catalog query in a fresh transaction; no cached success or replay.
    Source closure is an operator-maintained invariant, not enforced by this
    read. The caller must not use this as physical/independent-primary fencing.
    """
    _validate_fence_endpoint(params, expected)
    if (not _fence_name(source_database) or source_database == params['dbname']
            or (expected is not None and source_database != expected['source_database'])):
        raise RuntimeError('Retired-source fence requires distinct exact database names')
    try:
        with raw.transaction():
            raw.execute("SET LOCAL statement_timeout = '5s'")
            cur = raw.execute(_FENCE_QUERY, (source_database,))
            row = cur.fetchone()
            if row is not None and not isinstance(row, dict):
                row = dict(zip([c.name for c in cur.description], row, strict=False))
            if row is None or cur.fetchone() is not None:
                raise ValueError('Missing or ambiguous catalog identity')
    except Exception:
        # Never surface connection details or driver query errors (credentials
        # may appear in external diagnostics). Missing permission is refusal.
        raise RuntimeError('Retired-source fence catalog check unavailable; verify database access and custody') from None
    if (row.get('source_database') != source_database or row.get('target_database') != params['dbname']
            or row.get('source_open') is not False or row.get('target_open') is not True
            or row.get('source_template') is not False or row.get('target_template') is not False
            or row.get('in_recovery') is not False or row.get('read_only') != 'off'
            or any(type(row.get(k)) is not int or row[k] != 0
                   for k in ('source_sessions', 'source_prepared'))
            or (cutover and any(type(row.get(k)) is not int or row[k] != 0
                                for k in ('target_sessions', 'target_prepared')))):
        raise RuntimeError('Retired-source fence refused: source not closed/drained or target not writable/quiescent')
    observed = {'format': _FENCE_FORMAT, 'host': params['host'], 'port': params['port'],
                **{k: row.get(k) for k in ('cluster_id', 'source_database', 'source_oid',
                                            'target_database', 'target_oid')}}
    _validate_fence_endpoint(params, observed)
    if expected is not None and observed != expected:
        raise RuntimeError('Retired-source fence identity changed; do not reconnect')
    return observed


def capture_retired_source(settings, password, target_database, *, driver=None):
    """Read-only pre-mutation verification for the existing offline cutover."""
    params = postgres_params(dict(settings, pg_dbname=target_database), password=password)
    _validate_fence_endpoint(params)
    try:
        if driver is None:
            import psycopg as driver
        raw = driver.connect(**params, connect_timeout=5, autocommit=True, gssencmode='disable')
    except Exception:
        raise RuntimeError('Retired-source fence target connection unavailable') from None
    try:
        return check_retired_source(raw, params, settings.get('pg_dbname'), cutover=True)
    finally:
        raw.close()


def configured_recovery_fence(settings, *, home=None):
    if RETIRED_SOURCE_FENCE not in settings:
        return None
    witness = settings[RETIRED_SOURCE_FENCE]
    if not isinstance(witness, dict) or set(witness) != _FENCE_FIELDS | {'local_epoch'}:
        raise RuntimeError('Retired-source fence missing or malformed')
    if str(settings.get('core_db_backend') or 'sqlite').strip().lower() != 'postgres':
        raise RuntimeError('Retired-source fence cannot be used with another core backend')
    from .restore_fence import current
    if not home or not isinstance(witness['local_epoch'], str) or not re.fullmatch(r'[0-9a-f]{64}', witness['local_epoch']):
        raise RuntimeError('Retired-source fence requires the exact ready local recovery epoch')
    if current(home) != witness['local_epoch']:
        raise RuntimeError('Retired-source local recovery epoch changed or missing')
    return {k: v for k, v in witness.items() if k != 'local_epoch'}

def preflight_core_postgres(settings, password=None, driver=None, *, home=None):
    """Fail-closed Core PostgreSQL readiness/bootstrap check.

    This validates required connection fields, a protected pre-vault credential,
    driver availability, connectivity, schema bootstrap/migration and final
    schema revision. It never mutates settings.json.
    """
    if not password:
        return {"ok": False, "stage": "credential",
                "error": "Core PostgreSQL credential is not configured"}
    try:
        params = postgres_params(settings, password=password)
    except Exception as exc:
        return {"ok": False, "stage": "configuration", "error": str(exc)[:300]}
    db = None
    try:
        db = PostgresDatabase(
            params=params, driver=driver, recovery_fence=configured_recovery_fence(settings, home=home),
            max_concurrent_transactions=int(settings.get("pg_max_concurrent_transactions") or 8),
            transaction_acquire_timeout=float(settings.get("pg_transaction_acquire_timeout_seconds") or 5.0),
            transaction_retry_attempts=int(settings.get("pg_transaction_retry_attempts") or 3),
        )
        status = db.readiness()
        if not status.get("ok"):
            return {"ok": False, "stage": "schema",
                    "error": str(status.get("error") or "schema revision mismatch")[:300]}
        return {"ok": True, "stage": "ready",
                "schema_revision": status.get("schema_revision", ""),
                "backend": "postgres"}
    except ModuleNotFoundError:
        return {"ok": False, "stage": "driver",
                "error": "psycopg 3 driver is not installed for the NetConfig Python runtime"}
    except Exception as exc:
        return {"ok": False, "stage": "connection-or-schema", "error": str(exc)[:300]}
    finally:
        if db is not None:
            try:
                db.close()
            except Exception:
                pass


def build_core_database(settings, sqlite_path, password=None, driver=None):
    backend = str(settings.get("core_db_backend") or "sqlite").strip().lower()
    from pathlib import Path
    witness = configured_recovery_fence(settings, home=Path(sqlite_path).parent)
    if backend == "sqlite":
        return Database(sqlite_path)
    if backend != "postgres":
        raise RuntimeError("core_db_backend must be sqlite or postgres")
    # Local journals migrate with the core data; a changed one still refuses.
    from .local_storage import verify_source_file
    verify_source_file(sqlite_path)
    return PostgresDatabase(
        params=postgres_params(settings, password=password), driver=driver, recovery_fence=witness,
        max_concurrent_transactions=int(settings.get("pg_max_concurrent_transactions") or 8),
        transaction_acquire_timeout=float(settings.get("pg_transaction_acquire_timeout_seconds") or 5.0),
        transaction_retry_attempts=int(settings.get("pg_transaction_retry_attempts") or 3),
    )


def migrate_sqlite_to_postgres(sqlite_path, target, *, allow_nonempty=False):
    """Copy the portable core dataset from a SQLite database into PostgreSQL.

    The destination schema must already be bootstrapped. By default the copy
    fails closed when any application table in the destination already contains
    rows. PH-2 deliberately does not merge two live control-plane databases.
    """
    require_unheld()
    import sqlite3
    import time

    source = sqlite3.connect(sqlite_path)
    source.row_factory = sqlite3.Row
    allowed = []
    for m in re.finditer(r"CREATE\s+TABLE\s+IF\s+NOT\s+EXISTS\s+([A-Za-z_][A-Za-z0-9_]*)", _SCHEMA, re.I):
        name = m.group(1)
        if name not in allowed and name not in {"storage_meta", "cluster_nodes", "distributed_tasks"}:
            allowed.append(name)
    existing = {r[0] for r in source.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    # Local administrative journals: verify every source contract before any
    # write; a changed or incomplete journal refuses the whole copy.
    from .local_storage import verify_sources
    try:
        verify_sources(source)
    except BaseException:
        source.close()
        raise
    # Problem 6: the saved monitor-check catalog now migrates with its stable
    # IDs (local_storage.migratable), verified against every copied device.
    tables = [t for t in allowed if t in existing]
    if not allow_nonempty:
        dirty = []
        for table in tables:
            row = target.conn.execute(f"SELECT COUNT(*) AS n FROM {table}").fetchone()
            if row and int(row["n"] or 0):
                dirty.append(table)
        from .local_storage import target_dirty
        dirty += target_dirty(target)
        if dirty:
            raise RuntimeError("PostgreSQL destination is not empty: " + ", ".join(dirty[:10]))
    copied = {}
    # The schema declaration order is FK-safe for NetConfig's current tables.
    with target.conn.transaction():
        for table in tables:
            rows = source.execute(f"SELECT * FROM {table}").fetchall()
            if not rows:
                copied[table] = 0
                continue
            cols = list(rows[0].keys())
            binds = ",".join("?" for _ in cols)
            colsql = ",".join(cols)
            for row in rows:
                target.conn.execute(
                    f"INSERT INTO {table} ({colsql}) VALUES ({binds})",
                    tuple(row[c] for c in cols))
            copied[table] = len(rows)
        # Explicit BIGSERIAL key inserts require sequence repair.
        for table, key in SERIAL_KEYS.items():
            if table not in tables:
                continue
            source_cols = {r[1] for r in source.execute(f"PRAGMA table_info({table})")}
            if key not in source_cols:
                continue
            # AUTOINCREMENT high-water can exceed retained MAX after deletion.
            # Keep policy/queue sequence identities monotonic on empty-target migration.
            highwater = 0
            if table in {"notification_policy_revisions", "cloud_budget_waiters"} and "sqlite_sequence" in existing:
                row = source.execute("SELECT seq FROM sqlite_sequence WHERE name=?", (table,)).fetchone()
                highwater = int(row[0]) if row else 0
            if table in {"notification_policy_revisions", "cloud_budget_waiters"}:
                sequence=f"pg_get_serial_sequence('{table}','{key}')"
                last=f"pg_sequence_last_value(({sequence})::regclass)"
                target.conn.raw.execute(
                    f"SELECT setval({sequence}, GREATEST(COALESCE((SELECT MAX({key}) FROM {table}),1), %s, COALESCE({last},0)), "
                    f"EXISTS(SELECT 1 FROM {table}) OR %s>0 OR {last} IS NOT NULL)", (highwater, highwater))
            else:
                target.conn.raw.execute(
                    f"SELECT setval(pg_get_serial_sequence('{table}','id'), "
                    f"COALESCE((SELECT MAX(id) FROM {table}),1), "
                    f"EXISTS(SELECT 1 FROM {table}))")
        # Local administrative journals: verified on the source, copied after
        # the core rows (their audit evidence) inside the same transaction.
        from .local_storage import migrate_all
        copied.update(migrate_all(source, target))
    target.conn.execute(
        "INSERT OR REPLACE INTO storage_meta(key,value,updated_ts) VALUES(?,?,?)",
        ("sqlite_migration", f"source={sqlite_path};rows={sum(copied.values())}", time.time()))
    target.conn.commit()
    source.close()
    return {"tables": copied, "rows": sum(copied.values())}
