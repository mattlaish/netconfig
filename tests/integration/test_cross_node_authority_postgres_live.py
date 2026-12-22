"""Cross-node work authority on one shared PostgreSQL schema (two managers).

Each manager has its own home, Vault and database session, as two servers
would. Exercises the application-level singletons, not just the primitives.
"""
import time

import pytest
from test_postgres_core_live import isolated_schema, _db_in_schema  # noqa: F401

import os
pytestmark = pytest.mark.skipif(os.environ.get('NETCONFIG_INTEGRATION')!='1',
                                reason='explicit existing disposable PostgreSQL integration tier required')


def _node(tmp_path, monkeypatch, params, schema, name):
    from netconfig.manager import Manager
    monkeypatch.setattr('netconfig.postgres_core.build_core_database', lambda *a, **k: _db_in_schema(params, schema))
    monkeypatch.setenv('NETCONFIG_NODE_ID', name)
    return Manager(str(tmp_path / name))


def _kill_session(params, manager):
    import psycopg
    pid = manager.db.conn.execute('SELECT pg_backend_pid() AS pid').fetchone()['pid']
    admin = psycopg.connect(**params, autocommit=True)
    try:
        admin.execute('SELECT pg_terminate_backend(%s)', (pid,))
    finally:
        admin.close()


def test_only_primary_sends_and_duplicate_node_session_refused(isolated_schema, tmp_path, monkeypatch):
    """Designated primary owns the sender; a second live session of it cannot start."""
    from netconfig import optional_features
    from netconfig.manager import Manager
    import test_parity05_notification_policy as fx
    import test_parity04_azure_health as az
    params, schema = isolated_schema
    a = _node(tmp_path, monkeypatch, params, schema, 'node-a')
    b = None
    try:
        az.setup(a, monkeypatch); fx.config(a, monkeypatch)
        optional_features.publish(a, a.settings)          # node-a becomes the primary
        # Two live sessions with one node identity are refused outright.
        monkeypatch.setenv('NETCONFIG_NODE_ID', 'node-a')
        with pytest.raises(RuntimeError, match='already owned by another live PostgreSQL session'):
            Manager(str(tmp_path / 'node-a-restart')).close()
        b = _node(tmp_path, monkeypatch, params, schema, 'node-b')
        b.settings.update(dict(a.settings))               # nodes share configuration
        assert optional_features.primary_node(b) == 'node-a'
        assert not b.scheduler_leader('operational-lifecycle')   # not the primary
        assert a.scheduler_leader('operational-lifecycle')
        t = time.time() - 300
        az.record(a, t=t - 10); az.record(a, 'Unavailable', t)
        calls = fx.transport(monkeypatch)
        __import__('pg_mail').route_outcome_through_send_mail(monkeypatch)
        a.alert_lifecycle.process_notifications(now=t + 1)
        assert not a.alert_lifecycle.process_notifications(now=t + 2)
        rows = [dict(r) for r in a.db.conn.execute('SELECT state,attempts FROM notification_deliveries')]
        assert len(calls) == 1 and calls[0][0] == fx.A, (calls, rows)
        assert rows == [{'state': 'SENT', 'attempts': 1}]
    finally:
        for node in (b, a):
            if node is not None:
                node.close()


def test_scheduler_failover_fences_old_leader(isolated_schema, tmp_path, monkeypatch):
    """Old leader's in-flight result is refused after its session dies; the new leader runs the check."""
    from netconfig import monitor_schedule, service_channels
    import test_parity04_dns_system_resolver as fx
    params, schema = isolated_schema
    a = _node(tmp_path, monkeypatch, params, schema, 'node-a')
    b = _node(tmp_path, monkeypatch, params, schema, 'node-b')
    launched = []
    class Worker:
        expired = False
        def __init__(self, job):
            self.job = job; self.finished = False; launched.append(self)
        def done(self):
            return self.finished
        def result(self):
            return [fx.result('match')]
        def stop(self):
            self.finished = True
    try:
        fx.setup(a)
        b.settings.update({k: a.settings[k] for k in ('monitor_poll_interval', 'optional_availability_reports', 'optional_policy_inheritance')})
        assert a.scheduler_leader('monitor-poller') and not b.scheduler_leader('monitor-poller')
        sa = monitor_schedule.MonitorSchedule(a, 60, process_factory=Worker)
        sa.bind_postgres_leadership(); sa.tick()
        assert len(launched) == 1
        _kill_session(params, a)
        deadline = time.time() + 10
        while not b.scheduler_leader('monitor-poller') and time.time() < deadline:
            time.sleep(0.1)
        assert b.scheduler_leader('monitor-poller')
        launched[0].finished = True
        try:
            sa.tick()
        except Exception:
            pass
        count = lambda: b.db.conn.execute('SELECT COUNT(*) AS n FROM monitor_results').fetchone()['n']
        assert count() == 0, 'old leader published a result after losing leadership'
        sb = monitor_schedule.MonitorSchedule(b, 60, process_factory=Worker)
        try:
            sb.bind_postgres_leadership(); sb.tick()
            assert len(launched) == 2
            launched[1].finished = True; sb.tick()
            assert count() == 1, sb.status
        finally:
            sb.close()
        assert service_channels.current(b, 'dns-test', fx.KIND, fx.TARGET)['state'] == 'up'
        try:
            sa.close()
        except Exception:
            pass
    finally:
        b.close()
        try:
            a.close()
        except Exception:
            pass


def test_cloud_intent_not_replayed_with_another_nodes_vault(isolated_schema, tmp_path, monkeypatch):
    """A manual cloud intent bound to node A's credential is cancelled on node B, never run."""
    from netconfig import cloud_read_adapter as cloud
    from test_monitor_resilience_manual_claims import configured, queue, open_budget
    from test_adp21_cloud_read import CREDS
    params, schema = isolated_schema
    a = _node(tmp_path, monkeypatch, params, schema, 'node-a')
    try:
        job = configured(a, monkeypatch); cloud.reserve(a, job); queue(a, job)
        assert a.db.conn.execute('SELECT COUNT(*) AS n FROM cloud_budget_waiters').fetchone()['n'] == 1
    finally:
        a.close()
    b = _node(tmp_path, monkeypatch, params, schema, 'node-b')
    try:
        # Same credential material, but B's own Vault: a different authenticated revision.
        b.vault.create('fixture-master-password', iters=10000); b.unlock_vault('fixture-master-password')
        ref = 'cloud-monitor-' + cloud.identity(job['expected'])[0]
        b.vault.set_secret(ref, cloud_profile=job['expected'], cloud_credential=CREDS['aws'])
        open_budget(b)
        assert cloud.reconcile_waiters(b, set(), now=time.time()) == {}
        assert b.db.conn.execute('SELECT COUNT(*) AS n FROM cloud_budget_waiters').fetchone()['n'] == 0
        assert b.db.conn.execute('SELECT COUNT(*) AS n FROM monitor_results').fetchone()['n'] == 0
    finally:
        b.close()


def test_queued_email_waits_for_new_leaders_observation(isolated_schema, tmp_path, monkeypatch):
    """No primary published: after leadership moves, the queued alert email waits
    for the new node's own observation instead of being dropped; then it is sent."""
    import test_parity05_notification_policy as fx
    import test_parity04_azure_health as az
    params, schema = isolated_schema
    a = _node(tmp_path, monkeypatch, params, schema, 'node-a')
    b = None
    try:
        az.setup(a, monkeypatch); fx.config(a, monkeypatch)
        t = time.time() - 300
        az.record(a, t=t - 10); az.record(a, 'Unavailable', t)
        b = _node(tmp_path, monkeypatch, params, schema, 'node-b')
        b.settings.update(dict(a.settings))
        calls = fx.transport(monkeypatch)
        __import__('pg_mail').route_outcome_through_send_mail(monkeypatch)
        b.alert_lifecycle.process_notifications(now=t + 1)
        row = dict(b.db.conn.execute("SELECT state,attempts,last_error FROM notification_deliveries WHERE kind='ALERT_OPEN'").fetchone())
        assert calls == [] and row['state'] != 'SUPPRESSED' and row['attempts'] == 0, row
        assert 'own observation' in row['last_error']
        # Node B observes the device itself; the waiting email is now sent.
        az.record(b, 'Unavailable', t + 30)
        b.alert_lifecycle.process_notifications(now=t + 62)
        row = dict(b.db.conn.execute("SELECT state,attempts FROM notification_deliveries WHERE kind='ALERT_OPEN'").fetchone())
        assert len(calls) == 1 and calls[0][0] == fx.A and row == {'state': 'SENT', 'attempts': 1}, (calls, row)
    finally:
        for node in (b, a):
            if node is not None:
                node.close()


def test_foreign_result_wait_is_bounded(isolated_schema, tmp_path, monkeypatch):
    import test_parity05_notification_policy as fx
    import test_parity04_azure_health as az
    params, schema = isolated_schema
    a = _node(tmp_path, monkeypatch, params, schema, 'node-a')
    b = None
    try:
        az.setup(a, monkeypatch); fx.config(a, monkeypatch)
        t = time.time() - 300
        az.record(a, t=t - 10); az.record(a, 'Unavailable', t)
        b = _node(tmp_path, monkeypatch, params, schema, 'node-b')
        b.settings.update(dict(a.settings))
        calls = fx.transport(monkeypatch)
        __import__('pg_mail').route_outcome_through_send_mail(monkeypatch)
        late = t + b.alert_lifecycle.FOREIGN_SOURCE_WAIT_SECONDS + 600
        b.db.conn.execute("UPDATE notification_deliveries SET next_attempt_ts=? WHERE kind='ALERT_OPEN'", (t,))
        b.alert_lifecycle.process_notifications(now=late)
        row = dict(b.db.conn.execute("SELECT state FROM notification_deliveries WHERE kind='ALERT_OPEN'").fetchone())
        assert calls == [] and row['state'] == 'SUPPRESSED', row
    finally:
        for node in (b, a):
            if node is not None:
                node.close()
