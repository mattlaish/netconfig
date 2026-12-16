"""Independent bounded daily compaction and monitoring-history expiry."""
import logging
from pathlib import Path
import sqlite3
import threading
import time

from .history_policy import CORE_HISTORY, HISTORY_SECONDS
from .history_rollup import ensure_schema, retire_batch, expire_daily

LOG = logging.getLogger(__name__)
BATCH_ROWS = 1000

def delete_one(conn, table, stamp, keys, cutoff, limit=BATCH_ROWS, dialect="sqlite"):
    # Names are internal constants, never operator input. Values remain bound.
    if (table, stamp, keys) not in CORE_HISTORY:
        raise ValueError("Unsupported history table")
    ensure_schema(conn, dialect)
    return retire_batch(conn, table, now=float(cutoff)+HISTORY_SECONDS, limit=limit, dialect=dialect)

class HistoryMaintenance:
    def __init__(self, manager, stop=None):
        self.manager = manager
        self.stop_event = stop or threading.Event()
        self.thread = None
        self._last_log = 0.0
        self._next_pg = 0.0
        self._pg_backlog = False
        self.status = {"retention_days": 7, "summary_days": 30, "last_cleanup": None, "errors": {}}

    def start(self):
        if self.thread is None:
            self.thread = threading.Thread(target=self._loop, name="history-retention", daemon=True)
            self.thread.start()

    def run_once(self, now=None, tables=CORE_HISTORY, postgres_history=True, before=None):
        from .r8_hold import require_unheld
        require_unheld()
        now = time.time() if now is None else float(now)
        counts, errors = {}, {}
        is_pg = getattr(self.manager.db, "dialect", "sqlite") == "postgres"
        raw, shared_lock = None, None
        in_memory = not is_pg and getattr(self.manager.db, "path", None) == ":memory:"
        if in_memory:
            shared = self.manager.db.conn
            shared_lock = shared.lock
            if not shared_lock.acquire(blocking=False):
                self.status["errors"] = {"maintenance":"Busy"}
                return {}
            raw = shared._c
            if raw.in_transaction:
                shared_lock.release()
                self.status["errors"] = {"maintenance":"PendingTransaction"}
                return {}
        elif not is_pg:
            raw = sqlite3.connect(Path(self.manager.paths.inventory_db).resolve().as_uri() +
                                  "?mode=rw", uri=True, timeout=0.05)
        try:
            for table, stamp, keys in tables:
                try:
                    if is_pg:
                        def work(conn, table=table, stamp=stamp, keys=keys):
                            conn.execute("SET LOCAL statement_timeout = '1000ms'")
                            conn.execute("SET LOCAL lock_timeout = '50ms'")
                            ensure_schema(conn, "core-postgres")
                            result = retire_batch(conn, table, now=now, dialect="core-postgres", before=before)
                            expire_daily(conn, now, "core-postgres")
                            return result
                        count = self.manager.db.run_retryable_transaction(work)
                    else:
                        deadline = time.monotonic() + (1.0 if table == "sensor_channel_samples" else 0.25)
                        raw.set_progress_handler(lambda deadline=deadline: time.monotonic() >= deadline, 1000)
                        require_unheld()
                        raw.execute("BEGIN IMMEDIATE")
                        ensure_schema(raw)
                        count = retire_batch(raw, table, now=now, before=before)
                        expire_daily(raw, now)
                        require_unheld()
                        raw.commit()
                    counts[table] = count
                except Exception as exc:
                    if raw is not None:
                        raw.rollback()
                    errors[table] = type(exc).__name__
            # Compact replay identities and closed gap metadata are not
            # availability samples. Expire them separately even when no new
            # check is being saved. Do not change a targeted history prune.
            if is_pg and tables == CORE_HISTORY and before is None:
                try:
                    from .monitor_persistence import prune_receipts_and_closed_gaps
                    from .storage_transactions import write_transaction
                    def prune_shared(conn):
                        conn.execute("SET LOCAL statement_timeout = '1000ms'")
                        conn.execute("SET LOCAL lock_timeout = '50ms'")
                        with write_transaction(conn):
                            return prune_receipts_and_closed_gaps(conn,now)
                    counts.update(self.manager.db.run_retryable_transaction(prune_shared))
                except Exception as exc:
                    errors['monitor_receipts_and_gaps']=type(exc).__name__
            if not is_pg and tables == CORE_HISTORY and before is None:
                try:
                    names={r[0] for r in raw.execute("SELECT name FROM sqlite_master WHERE type='table' AND name IN ('monitor_skipped_receipts','monitor_history_gaps')")}
                    if len(names)==2:
                        from .monitor_persistence import prune_receipts_and_closed_gaps
                        deadline=time.monotonic()+0.25
                        raw.set_progress_handler(lambda: time.monotonic()>=deadline,1000)
                        require_unheld()
                        raw.execute("BEGIN IMMEDIATE")
                        retired=prune_receipts_and_closed_gaps(raw,now,staged=True)
                        require_unheld()
                        raw.commit()
                        counts.update(retired)
                except Exception as exc:
                    raw.rollback()
                    errors['monitor_receipts_and_gaps']=type(exc).__name__
        finally:
            if raw is not None:
                raw.set_progress_handler(None, 0)
                if not in_memory:
                    raw.close()
            if shared_lock is not None:
                shared_lock.release()
        try:
            from .site_snmp_controller import prune_history
            if hasattr(self.manager.db,"conn"):
                counts["site_snmp_history"] = prune_history(self.manager,now)
        except Exception as exc:
            errors["site_snmp_history"] = type(exc).__name__
        self.status = {"retention_days": 7, "summary_days": 30, "last_cleanup": now,
                       "deleted": counts, "errors": errors}
        if errors and time.monotonic() >= self._last_log + 60:
            LOG.warning("History cleanup deferred for %s", ", ".join(sorted(errors)))
            self._last_log = time.monotonic()
        # The saved History connection is independent of the Core DB.
        if postgres_history and time.monotonic() >= self._next_pg:
            self._next_pg = time.monotonic() + 60
            try:
                from .ifhistory import build_backend
                history = build_backend(self.manager.settings, password=self.manager._pg_password())
                if history is not None:
                    counts["postgres_interfaces"] = history.prune(now)
                from .netflow_history import backend_for
                flow = backend_for(self.manager)
                if flow is not None:
                    counts["postgres_flows"] = flow.prune(now)
                self._pg_backlog = any(counts.get(k, 0) >= BATCH_ROWS for k in ("postgres_interfaces", "postgres_flows"))
                if self._pg_backlog:
                    self._next_pg = time.monotonic() + 1
            except Exception as exc:
                self.status["errors"]["history_database"] = type(exc).__name__
        return counts

    def _loop(self):
        while not self.stop_event.is_set():
            try:
                counts = self.run_once()
                try:
                    from .site_sla_schedule import run_due
                    if not self.stop_event.is_set():
                        run_due(self.manager,stop=self.stop_event)
                except Exception as exc:
                    self.status["errors"]["site_sla_report_schedule"] = type(exc).__name__
                    LOG.warning("Site SLA report schedule deferred (%s)", type(exc).__name__)
                delay = (0.25 if any(n >= BATCH_ROWS or (key in {"monitor_skipped_receipts","monitor_history_gaps","monitor_projection_history_gaps"} and n >= 128) for key,n in counts.items()) else
                         1 if self._pg_backlog or counts.get("sensor_channel_samples",0)>0 else 60)
            except Exception as exc:
                self.status["errors"]["maintenance"] = type(exc).__name__
                LOG.warning("History maintenance deferred (%s)", type(exc).__name__)
                delay = 60
            self.stop_event.wait(delay)

    def close(self):
        self.stop_event.set()
        if self.thread is not None:
            self.thread.join(timeout=3)
