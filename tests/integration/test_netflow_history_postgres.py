"""Opt-in real PostgreSQL history gate; always uses a new isolated schema."""
import os
import time
import uuid

import pytest

from netconfig.netflow_history import PgFlowHistory, RETENTION_SECONDS


@pytest.mark.integration
def test_real_postgres_history_restart_retention_and_unsigned_counters():
    dsn = os.environ.get("NETCONFIG_TEST_FLOW_PG_DSN")
    if not dsn:
        pytest.skip("NETCONFIG_TEST_FLOW_PG_DSN required for isolated-schema PostgreSQL qualification")
    psycopg = pytest.importorskip("psycopg")
    from psycopg import sql
    from psycopg.conninfo import make_conninfo
    schema = "flow_test_" + uuid.uuid4().hex
    with psycopg.connect(dsn, connect_timeout=5, autocommit=True) as admin:
        admin.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
        try:
            backend = PgFlowHistory(conninfo=make_conninfo(dsn, options=f"-c search_path={schema}"))
            now = time.time()
            row = {"record_id": uuid.uuid4().hex, "ts": now - 10, "exporter": "192.0.2.1",
                   "src": "2001:db8::1", "dst": "2606:4700::1111", "sport": 50000,
                   "dport": 443, "proto": "TCP", "packets": 2, "bytes": (1 << 64) - 1}
            assert backend.check_flow_ready()["ok"]
            assert backend.read(now - 86400, now)[0] == []
            backend.write([row, dict(row, record_id=uuid.uuid4().hex, ts=now - RETENTION_SECONDS - 1)])
            backend.write([row])  # retry must not duplicate
            restarted = PgFlowHistory(conninfo=backend.conninfo)
            rows, truncated = restarted.read(now - 86400, now, exporter="192.0.2.1")
            assert not truncated and len(rows) == 1 and rows[0]["bytes"] == (1 << 64) - 1
            assert restarted.prune(now) == 1
            daily = restarted.daily("192.0.2.1")
            assert len(daily) == 1 and daily[0]["count"] == 1
            assert daily[0]["metrics"]["bytes"]["sum"] == (1 << 64) - 1
            assert restarted.prune(now) == 0
            assert restarted.daily("192.0.2.1")[0]["count"] == 1
            assert restarted.read(now - 86400, now, exporter="other")[0] == []
        finally:
            admin.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))


@pytest.mark.integration
def test_real_postgres_history_keeps_flow_start_and_sampling_and_upgrades_old_tables():
    dsn = os.environ.get("NETCONFIG_TEST_FLOW_PG_DSN")
    if not dsn:
        pytest.skip("NETCONFIG_TEST_FLOW_PG_DSN required for isolated-schema PostgreSQL qualification")
    psycopg = pytest.importorskip("psycopg")
    from psycopg import sql
    from psycopg.conninfo import make_conninfo
    from netconfig.netflow_history import TABLE
    schema = "flow_test_" + uuid.uuid4().hex
    with psycopg.connect(dsn, connect_timeout=5, autocommit=True) as admin:
        admin.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
        try:
            conninfo = make_conninfo(dsn, options=f"-c search_path={schema}")
            # A table from before FLW-06, with one saved row.
            with psycopg.connect(conninfo, autocommit=True) as old:
                old.execute(f"CREATE TABLE {TABLE} (record_id text PRIMARY KEY, ts double precision NOT NULL, "
                            "exporter text NOT NULL, src text NOT NULL, dst text NOT NULL, sport integer NOT NULL, "
                            "dport integer NOT NULL, proto text NOT NULL, packets numeric(20,0) NOT NULL, "
                            "bytes numeric(20,0) NOT NULL)")
                now = time.time()
                old.execute(f"INSERT INTO {TABLE} VALUES ('old',%s,'192.0.2.1','10.0.0.1','203.0.113.1',1,2,'TCP',1,100)",
                            (now - 30,))
            backend = PgFlowHistory(conninfo=conninfo)
            assert backend.check_flow_ready()["ok"]  # adds the new columns
            row = {"record_id": uuid.uuid4().hex, "ts": now - 10, "start_ts": now - 610, "sampling": 100,
                   "exporter": "192.0.2.1", "src": "10.0.0.2", "dst": "203.0.113.2", "sport": 50000,
                   "dport": 443, "proto": "TCP", "packets": 300, "bytes": 40000}
            backend.write([row])
            rows = {r["record_id"]: r for r in backend.read(now - 3600, now)[0]}
            assert rows[row["record_id"]]["start"] == now - 610 and rows[row["record_id"]]["sampling"] == 100
            assert rows["old"]["start"] == now - 30 and rows["old"]["sampling"] == 1  # old rows: point, unsampled
        finally:
            admin.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))


def test_real_postgres_history_keeps_exporter_classification():
    """FLW-09: DSCP, AS and exporter application survive a PostgreSQL round trip; old rows stay readable."""
    dsn = os.environ.get("NETCONFIG_TEST_FLOW_PG_DSN")
    if not dsn:
        pytest.skip("NETCONFIG_TEST_FLOW_PG_DSN required for isolated-schema PostgreSQL qualification")
    psycopg = pytest.importorskip("psycopg")
    from psycopg import sql
    from psycopg.conninfo import make_conninfo
    from netconfig.netflow_history import FlowHistory
    schema = "flow_test_" + uuid.uuid4().hex
    with psycopg.connect(dsn, connect_timeout=5, autocommit=True) as admin:
        admin.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
        try:
            backend = PgFlowHistory(conninfo=make_conninfo(dsn, options=f"-c search_path={schema}"))
            assert backend.check_flow_ready()["ok"]
            worker = FlowHistory(lambda: backend)
            now = time.time()
            base = {"exporter": "192.0.2.1", "src": "10.0.0.2", "dst": "203.0.113.2", "sport": 50000,
                    "dport": 443, "proto": "TCP", "packets": 3, "bytes": 400}
            worker.submit([dict(base, ts=now - 10, dscp=46, src_as=64512, dst_as=15169, app="ms-teams",
                                app_source="exporter"),
                           dict(base, ts=now - 9),
                           dict(base, ts=now - 8, app="guess", app_source="port")])
            assert worker.flush_once(now) and worker.status()["pending"] == 0
            rows = sorted(backend.read(now - 3600, now)[0], key=lambda r: r["ts"])
            assert (rows[0]["dscp"], rows[0]["src_as"], rows[0]["dst_as"], rows[0]["app"], rows[0]["app_source"]) == \
                (46, 64512, 15169, "ms-teams", "exporter")
            assert not {"dscp", "src_as", "dst_as", "app"} & set(rows[1])
            assert "app" not in rows[2]          # only exporter classification is stored
        finally:
            admin.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))
