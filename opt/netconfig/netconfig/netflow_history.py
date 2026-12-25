"""seven-day detailed PostgreSQL flow history, with bounded asynchronous write buffering.

Uses the existing History PostgreSQL connection, not the Core Database. Each row
keeps the flow end time (exporter time when trusted, else receive time), its
start time and sampling interval (FLW-06), with counters already scaled to
estimated totals. Not lossless UDP capture. No credentials appear in status/errors.
"""
from collections import deque
import math
from decimal import Decimal
import json
import threading
import time
import uuid

from . import ifhistory
from .history_policy import HISTORY_SECONDS, HISTORY_HOURS
from .history_diagnostics import failure_verdict, verdict_text

RETENTION_SECONDS = HISTORY_SECONDS
QUERY_LIMIT = 200000
COLUMNS = ("record_id", "ts", "exporter", "src", "dst", "sport", "dport",
           "proto", "packets", "bytes")
TABLE = "netconfig_flow_history"
PROVENANCE = "ipfix_provenance"
# FLW-06 additive columns; older tables without them stay readable.
TIMING = ("start_ts", "sampling")
# FLW-09 additive classification columns (exporter-reported; NULL when absent).
CLASS = ("dscp", "src_as", "dst_as", "app")
_CLASS_TYPES = (("dscp", "smallint"), ("src_as", "bigint"), ("dst_as", "bigint"), ("app", "text"))


def _classification(flow):
    """Validated exporter classification fields of one record ({} when none)."""
    out = {}
    dscp = flow.get("dscp")
    if dscp is not None:
        if type(dscp) is not int or not 0 <= dscp <= 63:
            raise ValueError("invalid DSCP")
        out["dscp"] = dscp
    for key in ("src_as", "dst_as"):
        value = flow.get(key)
        if value is not None:
            if type(value) is not int or not 0 < value < 1 << 32:
                raise ValueError("invalid AS number")
            out[key] = value
    app = flow.get("app")
    if app is not None and flow.get("app_source") == "exporter":
        if not isinstance(app, str) or not 0 < len(app) <= 64 or not app.isprintable():
            raise ValueError("invalid application name")
        out["app"] = app
    return out
MAX_SAMPLING = 1 << 24


def _timing(flow, ts):
    start = flow.get("start", ts)
    start = float(ts if start is None else start)
    if not math.isfinite(start) or not ts - 86400 <= start <= ts:
        start = ts
    sampling = flow.get("sampling", 1)
    sampling = 1 if sampling is None else int(sampling)
    if not 1 <= sampling <= MAX_SAMPLING:
        raise ValueError("invalid sampling interval")
    return start, sampling


def _provenance(flow):
    from .ipfix_runtime import validated_provenance
    value = flow.get(PROVENANCE)
    if value is not None:
        return validated_provenance(value, flow["exporter"])
    if str(flow["exporter"]).startswith("ipfix:"):
        raise ValueError("IPFIX source lacks provenance")
    return None


def _ipfix_integer(value, maximum):
    """Never coerce rounded, fractional or string values into IPFIX counts."""
    if type(value) is int:
        number = value
    elif isinstance(value, Decimal) and value.is_finite() and value == value.to_integral_value():
        number = int(value)
    else:
        raise ValueError("IPFIX counter/port is not an exact integer")
    if not 0 <= number <= maximum:
        raise ValueError("IPFIX counter/port out of range")
    return number


def _ipfix_numbers(flow):
    return {key: _ipfix_integer(flow[key], 65535 if key in ("sport", "dport") else (1 << 64) - 1)
            for key in ("sport", "dport", "packets", "bytes")}


class PgFlowHistory(ifhistory.PgHistory):
    """Separate raw-flow table. All variable values use bound parameters."""

    def _create(self, c):
        from .history_rollup import ensure_schema
        ensure_schema(c, "postgres")
        c.execute(f"CREATE TABLE IF NOT EXISTS {TABLE} ("
                  "record_id text PRIMARY KEY, ts double precision NOT NULL, "
                  "exporter text NOT NULL, src text NOT NULL, dst text NOT NULL, "
                  "sport integer NOT NULL, dport integer NOT NULL, proto text NOT NULL, "
                  "packets numeric(20,0) NOT NULL, bytes numeric(20,0) NOT NULL)")
        present = [d[0] for d in c.execute(f"SELECT * FROM {TABLE} LIMIT 0").description]
        for column, kind in (("start_ts", "double precision"), ("sampling", "integer"), *_CLASS_TYPES):
            if column not in present:
                c.execute(f"ALTER TABLE {TABLE} ADD COLUMN {column} {kind}")
        c.execute(f"CREATE INDEX IF NOT EXISTS idx_{TABLE}_ts ON {TABLE} (ts)")
        c.execute(f"CREATE INDEX IF NOT EXISTS idx_{TABLE}_exporter_ts "
                  f"ON {TABLE} (exporter, ts)")

    def _connect(self):
        c = super()._connect()
        try:
            c.execute("SET statement_timeout = '5000ms'")
            c.execute("SET lock_timeout = '2000ms'")
            return c
        except Exception:
            c.close()
            raise

    def write(self, flows):
        self.ensure_schema()
        with self._connect() as c:
            self._insert(c, flows)
            c.commit()

    @staticmethod
    def _insert(c, flows):
        legacy, ipfix = [], []
        timed = any(k in f for f in flows for k in TIMING)
        classified = any(k in f for f in flows for k in CLASS)
        present = ([d[0] for d in c.execute(f"SELECT * FROM {TABLE} LIMIT 0").description]
                   if timed or classified else [])
        timed = timed and all(k in present for k in TIMING)
        names = ((*COLUMNS, *TIMING) if timed else COLUMNS) + tuple(
            k for k in CLASS if classified and k in present)
        for f in flows:
            row = tuple(f.get(k) for k in names)
            provenance = _provenance(f)
            if provenance is None:
                legacy.append(row)
            else:
                checked = dict(f, **_ipfix_numbers(f))
                ipfix.append((*(checked.get(k) for k in names), json.dumps(provenance, sort_keys=True, allow_nan=False)))
        # D01 schema increment is lazy, only on an accepted IPFIX write; no
        # read-path DDL or change to legacy rows/retention/queue policy.
        if ipfix:
            columns = [d[0] for d in c.execute(f"SELECT * FROM {TABLE} LIMIT 0").description]
            if PROVENANCE not in columns:
                c.execute(f"ALTER TABLE {TABLE} ADD COLUMN IF NOT EXISTS {PROVENANCE} text")
        with c.cursor() as cur:
            marks = ",".join(["%s"] * len(names))
            if legacy:
                cur.executemany(
                    f"INSERT INTO {TABLE} ({','.join(names)}) "
                    f"VALUES ({marks}) "
                    "ON CONFLICT (record_id) DO NOTHING", legacy)
            if ipfix:
                cur.executemany(
                    f"INSERT INTO {TABLE} ({','.join(names)},{PROVENANCE}) "
                    f"VALUES ({marks},%s) "
                    "ON CONFLICT (record_id) DO NOTHING", ipfix)

    def check_flow_ready(self):
        """Verify the actual flow table permissions without leaving test traffic."""
        stage = "prepare flow table"
        try:
            self.ensure_schema()
            with self._connect() as c:
                # The normal insert path and real table are used. All probe DML
                # is rolled back, including if read/delete checks fail.
                probe = dict(zip(COLUMNS, (
                    "probe-" + uuid.uuid4().hex, 0.0, "netconfig-check", "192.0.2.1",
                    "192.0.2.2", 0, 0, "TEST", 0, 0), strict=True))
                stage = "write flow record"
                self._insert(c, [probe])
                stage = "read flow record"
                row = c.execute(f"SELECT {','.join(COLUMNS)} FROM {TABLE} WHERE record_id=%s",
                                (probe["record_id"],)).fetchone()
                if row is None or tuple(row) != tuple(probe[k] for k in COLUMNS):
                    raise ValueError("flow probe roundtrip mismatch")
                stage = "remove flow record"
                c.execute(f"DELETE FROM {TABLE} WHERE record_id=%s", (probe["record_id"],))
                from .history_rollup import summarize_rows, read_daily
                now = time.time()
                sample = {**probe, "ts": now-8*86400,
                          "exporter": "probe-"+uuid.uuid4().hex}
                stage = "write daily traffic summary"
                summarize_rows(c, TABLE, [sample], now=now, dialect="postgres")
                summarize_rows(c, TABLE, [sample], now=now, dialect="postgres")
                stage = "read daily traffic summary"
                daily = read_daily(c, TABLE, device=sample["exporter"], now=now, dialect="postgres")
                if len(daily) != 1 or daily[0]["count"] != 2:
                    raise ValueError("daily traffic summary probe mismatch")
                stage = "remove daily traffic summary"
                c.execute("DELETE FROM history_daily WHERE kind=%s AND device=%s",
                          (TABLE, sample["exporter"]))
                c.rollback()
            return {"ok": True, "stage": "complete",
                    "message": "Saved History connection passed NetFlow table setup, write, read and cleanup checks."}
        except Exception as exc:
            verdict = failure_verdict(exc, stage,
                                      credential_state=getattr(self, "credential_state", ""))
            return {"ok": False, "stage": stage, "verdict": verdict,
                    "message": verdict_text(verdict)}

    def prune(self, now=None, limit=10000):
        """Summarize then retire a bounded batch in one transaction."""
        from .history_rollup import ensure_schema, retire_batch, expire_daily
        with self._connect() as c:
            c.execute("SET LOCAL statement_timeout = '2000ms'")
            c.execute("SET LOCAL lock_timeout = '100ms'")
            if not c.execute("SELECT to_regclass(%s)", (TABLE,)).fetchone()[0]:
                return 0
            ensure_schema(c, "postgres")
            count = retire_batch(c, TABLE, now=now, limit=limit, dialect="postgres")
            expire_daily(c, now, "postgres")
            c.commit()
            return count

    def daily(self, device=None, since=None, before=None):
        from .history_rollup import read_daily
        with self._connect() as c:
            return read_daily(c, TABLE, device=device, since=since, before=before,
                              dialect="postgres")

    def read(self, since, until, exporter=None, limit=QUERY_LIMIT):
        # Read-only: schema provisioning belongs to the background worker.
        limit = max(1, min(int(limit), QUERY_LIMIT))
        since = max(float(since), float(until) - RETENTION_SECONDS)
        where = "ts >= %s AND ts <= %s"
        args = [since, float(until)]
        if exporter:
            where += " AND exporter = %s"
            args.append(str(exporter))
        args.append(limit + 1)
        with self._connect() as c:
            # Old tables without D01's optional column remain readable. The
            # fixed table schema is inspected without DDL or external data.
            columns = [d[0] for d in c.execute(f"SELECT * FROM {TABLE} LIMIT 0").description]
            selected = (*COLUMNS, *(k for k in TIMING if k in columns), *(k for k in CLASS if k in columns),
                        *((PROVENANCE,) if PROVENANCE in columns else ()))
            rows = c.execute(f"SELECT {','.join(selected)} FROM {TABLE} WHERE {where} "
                             "ORDER BY ts DESC, record_id DESC LIMIT %s", args).fetchall()
        flows = [dict(zip(selected, row, strict=True)) for row in rows[:limit]]
        for f in flows:
            f["ts"] = float(f["ts"])
            start = f.pop("start_ts", None)
            f["start"] = f["ts"] if start is None else float(start)
            sampling = f.pop("sampling", None)
            f["sampling"] = 1 if sampling is None else int(sampling)
            for key in CLASS:
                value = f.pop(key, None)
                if value is not None:
                    f[key] = value if key == "app" else int(value)
            if "app" in f:
                f["app_source"] = "exporter"
            raw = f.pop(PROVENANCE, None)
            if raw is not None:
                f[PROVENANCE] = json.loads(raw)
            provenance = _provenance(f)
            if provenance is not None:
                f.update(_ipfix_numbers(f))
                f[PROVENANCE] = provenance
            else:
                f["packets"], f["bytes"] = int(f["packets"]), int(f["bytes"])
        return flows, len(rows) > limit


    def exporters(self, since, until):
        """All saved senders in the period, independent of the analysis row cap."""
        since = max(float(since), float(until) - RETENTION_SECONDS)
        with self._connect() as c:
            rows = c.execute(f"SELECT DISTINCT exporter FROM {TABLE} "
                             "WHERE ts >= %s AND ts <= %s ORDER BY exporter", (since, float(until))).fetchall()
        return [str(row[0]) for row in rows]


def backend_for(manager):
    """Refresh credentials lazily, including after a vault unlock/password change.

    Independent of the SNMP history enable flag and retention setting. The same
    protected password and connection details are reused, never duplicated.
    """
    settings = manager.settings
    base = ifhistory.build_backend(settings, password=manager._pg_password())
    if base is None:
        return None
    credential_state = "ready" if base.params.get("password") else (
        "locked" if not manager.vault_ready() else "missing")
    key = (base.conninfo, tuple(sorted(base.params.items())), credential_state)
    cached = getattr(manager, "_flow_history_cache", None)
    if cached is None or cached[0] != key:
        cached = (key, PgFlowHistory(conninfo=base.conninfo, params=base.params))
        cached[1].credential_state = credential_state
        manager._flow_history_cache = cached
    return cached[1]


class FlowHistory:
    """Non-blocking receiver enqueue; one DB worker, retry-safe UUID records.

    Pending includes the in-flight batch until its transaction succeeds, so
    snapshots can merge it with committed rows without a gap or double count.
    The buffer is volatile: hard shutdown or prolonged outage can lose records.
    """

    def __init__(self, provider, *, capacity=20000, batch_size=500):
        self.provider = provider
        self.capacity = max(1, int(capacity))
        self.batch_size = max(1, min(int(batch_size), self.capacity))
        self._pending = deque()
        self._lock = threading.Lock()
        self._wake = threading.Event()
        self._stop = threading.Event()
        self._thread = None
        self._next_prune = 0.0
        # None = not yet known; False = no History database is set, so nothing is
        # buffered and nothing is reported as lost (memory mode is the setup).
        self._configured = None
        self._status = {"enabled": True, "configured": None, "retention_hours": HISTORY_HOURS, "written": 0,
                        "dropped": 0, "rejected": 0, "queue_full": 0, "expired": 0, "last_write_ts": None,
                        "last_maintenance_ts": None, "write_error": "Waiting for database connection.",
                        "read_error": "", "maintenance_error": ""}

    def start(self):
        if self._thread is not None:
            return
        self._thread = threading.Thread(target=self._loop, name="netflow-history", daemon=True)
        self._thread.start()

    def submit(self, flows):
        with self._lock:
            if self._configured is False:
                return
            for f in flows:
                try:
                    row = {k: f[k] for k in COLUMNS if k != "record_id"}
                    provenance = _provenance(f)
                    if provenance is not None:
                        row.update(_ipfix_numbers(row))
                        row[PROVENANCE] = provenance
                    row["ts"] = float(row["ts"])
                    if not math.isfinite(row["ts"]):
                        raise ValueError("invalid timestamp")
                    row["start_ts"], row["sampling"] = _timing(f, row["ts"])
                    row.update(_classification(f))
                    for key in ("sport", "dport", "packets", "bytes"):
                        row[key] = int(row[key])
                        upper = 65535 if key in ("sport", "dport") else (1 << 64) - 1
                        if not 0 <= row[key] <= upper:
                            raise ValueError("invalid counter/port")
                except (KeyError, TypeError, ValueError, OverflowError):
                    self._status["dropped"] += 1
                    self._status["rejected"] += 1
                    continue
                if len(self._pending) >= self.capacity:
                    self._status["dropped"] += 1
                    self._status["queue_full"] += 1
                else:
                    self._pending.append(dict(row, record_id=uuid.uuid4().hex))
            ready = len(self._pending) >= self.batch_size
        if ready:
            self._wake.set()

    def status(self):
        with self._lock:
            return {**self._status, "pending": len(self._pending)}

    def _error(self, key, message, verdict=None):
        with self._lock:
            self._status[key] = message
            self._status[key.replace("_error", "_verdict")] = verdict

    def _failure(self, key, exc, stage, backend=None):
        verdict = failure_verdict(exc, stage,
                                  credential_state=getattr(backend, "credential_state", ""))
        prefix = {"write_error": "Database write failed.",
                  "read_error": "Database history unavailable; showing recent memory only.",
                  "maintenance_error": "History cleanup failed.",
                  "exporter_error": "Saved exporters could not be listed."}[key]
        self._error(key, prefix + " " + verdict_text(verdict), verdict)

    def _set_configured(self, configured):
        with self._lock:
            self._configured = configured
            self._status["configured"] = configured
            if not configured:
                self._pending.clear()
                for key in ("write_error", "read_error", "maintenance_error", "exporter_error"):
                    self._status[key] = ""
                    self._status[key.replace("_error", "_verdict")] = None

    def flush_once(self, now=None):
        """One bounded batch; only the background worker calls this in production."""
        now = time.time() if now is None else float(now)
        with self._lock:
            while self._pending and self._pending[0]["ts"] < now - RETENTION_SECONDS:
                self._pending.popleft()
                self._status["expired"] += 1
            batch = list(self._pending)[:self.batch_size]
        backend = None
        stage = "resolve saved connection"
        try:
            backend = self.provider()
            if backend is None:
                self._set_configured(False)
                return False
            self._set_configured(True)
            stage = "prepare flow table"
            backend.ensure_schema()
            if batch:
                stage = "write flow records"
                backend.write(batch)
                with self._lock:
                    for _ in batch:
                        self._pending.popleft()
                    self._status["written"] += len(batch)
                    self._status["last_write_ts"] = now
            self._error("write_error", "")
        except Exception as exc:
            if backend is not None:
                backend._schema_ready = False
            self._failure("write_error", exc, stage, backend)
            return False
        if now >= self._next_prune:
            try:
                removed = backend.prune(now)
                self._error("maintenance_error", "")
                with self._lock:
                    self._status["last_maintenance_ts"] = now
                self._next_prune = now + (1 if removed >= 10000 else 60)
            except Exception as exc:
                self._failure("maintenance_error", exc, "remove expired records", backend)
                self._next_prune = now + 60
        return True

    def _loop(self):
        while not self._stop.is_set():
            ok = self.flush_once()
            with self._lock:
                more = len(self._pending) >= self.batch_size
            if ok and more:
                continue
            if ok:
                self._wake.wait(2)
            else:
                # New exports must not turn a database outage into a busy retry loop.
                self._stop.wait(5)
            self._wake.clear()
        # Drain on graceful stop within a budget. Hard termination can still
        # lose volatile pending rows; the receive thread has already stopped.
        deadline = time.monotonic() + 2
        while self.status()["pending"] and time.monotonic() < deadline:
            if not self.flush_once():
                break

    def stop(self):
        self._stop.set()
        self._wake.set()
        if self._thread is not None:
            self._thread.join(timeout=3)

    def exporter_choices(self, since, until):
        since = max(float(since), float(until) - RETENTION_SECONDS)
        with self._lock:
            names = {f["exporter"] for f in self._pending if since <= f["ts"] <= until}
        backend = None
        try:
            backend = self.provider()
            if backend is None:
                self._set_configured(False)
                return sorted(names)
            names.update(backend.exporters(since, until))
        except Exception as exc:
            self._failure("exporter_error", exc, "list saved exporters", backend)
        else:
            self._error("exporter_error", "")
        return sorted(names)

    def read_window(self, since, until, exporter=None, limit=QUERY_LIMIT):
        since = max(float(since), float(until) - RETENTION_SECONDS)
        # Snapshot before SELECT: committed in-flight rows have identical UUIDs.
        with self._lock:
            pending = [dict(f) for f in self._pending if since <= f["ts"] <= until
                       and (not exporter or f["exporter"] == exporter)]
        for f in pending:  # same shape as rows read back from PostgreSQL
            f["start"] = f.pop("start_ts", f["ts"])
            if "app" in f:
                f["app_source"] = "exporter"
        backend = None
        try:
            backend = self.provider()
            if backend is None:
                self._set_configured(False)
                return None
            stored, truncated = backend.read(since, until, exporter=exporter, limit=limit)
        except Exception as exc:
            self._failure("read_error", exc, "read flow records", backend)
            return None
        self._error("read_error", "")
        merged = {f["record_id"]: f for f in stored}
        merged.update({f["record_id"]: f for f in pending})
        return {"flows": list(merged.values()), "source": "postgres",
                "truncated": truncated, "query_limit": min(int(limit), QUERY_LIMIT),
                "status": self.status()}
