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
        def count():
            return b.db.conn.execute('SELECT COUNT(*) AS n FROM monitor_results').fetchone()['n']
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


def test_stop_check_drain_is_cluster_wide(isolated_schema, tmp_path, monkeypatch):
    """A check running on node A blocks a Stop-check from node B; a hold blocks A."""
    from netconfig import stop_checks as stop
    from netconfig.monitor_schedule import claim_check, release_check
    import test_parity04_availability_cadence as fx
    params, schema = isolated_schema
    a = _node(tmp_path, monkeypatch, params, schema, 'node-a')
    b = None
    try:
        fx.setup(a); fx.check(a, time.time() - 1)
        b = _node(tmp_path, monkeypatch, params, schema, 'node-b')
        b.settings.update(dict(a.settings))
        approved = stop.preview(b, 'a')
        assert len(approved['jobs']) == 2
        assert claim_check(a, 'a', '*')                    # a check in flight on node A
        try:
            with pytest.raises(ValueError, match='drained'):
                stop.pause(b, approved, 5, 'change', 'admin')
            assert not stop.history(b, 'a')
        finally:
            release_check(a, 'a', '*')
        batch = stop.pause(b, approved, 5, 'change', 'admin')
        assert stop.active(a, 'a', key='*')                # node A sees the hold
        assert not claim_check(a, 'a', '*')                # and cannot start a check
        stop.resume(b, 'a', batch, 'admin')
        assert claim_check(a, 'a', '*')
        release_check(a, 'a', '*')
    finally:
        for node in (b, a):
            if node is not None:
                node.close()


def _ping_node(tmp_path, monkeypatch, params, schema, name):
    from netconfig import optional_features
    from test_web_ux import _device
    node = _node(tmp_path, monkeypatch, params, schema, name)
    node.settings['optional_icmp_checks'] = True
    optional_features.publish(node, node.settings)
    return node, _device


class _FakePing:
    expired = False
    def __init__(self, job):
        self.job = job
    def done(self):
        return True
    def result(self):
        from netconfig import icmp
        from test_sensor_channels_ping import WIN
        return [icmp.parse_output(WIN, 0, 4)]
    def stop(self):
        pass


def test_manual_ping_now_saves_and_releases_claim(isolated_schema, tmp_path, monkeypatch):
    from netconfig import monitor_schedule
    from netconfig.monitor_schedule import claim_check, release_check
    params, schema = isolated_schema
    a, _device = _ping_node(tmp_path, monkeypatch, params, schema, 'node-a')
    try:
        _device(a, 'router', '192.0.2.1')
        a.ping.configure('router', enabled=True)
        monkeypatch.setattr(monitor_schedule, 'CheckProcess', _FakePing)
        result = a.ping.run_now('router')
        assert result['state'] == 'up', result
        assert len(a.channels.history(result['item']['id'])['samples']) == 1
        assert claim_check(a, 'router', '*')            # manual claim was released
        release_check(a, 'router', '*')
    finally:
        a.close()


def test_manual_ping_now_refused_while_other_node_checks(isolated_schema, tmp_path, monkeypatch):
    from netconfig import monitor_schedule
    from netconfig.monitor_schedule import claim_check, release_check
    params, schema = isolated_schema
    a, _device = _ping_node(tmp_path, monkeypatch, params, schema, 'node-a')
    b = None
    try:
        _device(a, 'router', '192.0.2.1')
        a.ping.configure('router', enabled=True)
        b = _node(tmp_path, monkeypatch, params, schema, 'node-b')
        b.settings.update(dict(a.settings))
        assert claim_check(b, 'router', '*')            # node B is checking the device
        try:
            monkeypatch.setattr(monitor_schedule, 'CheckProcess', lambda job: pytest.fail('worker started'))
            with pytest.raises(ValueError, match='already running'):
                a.ping.run_now('router')
        finally:
            release_check(b, 'router', '*')
    finally:
        for node in (b, a):
            if node is not None:
                node.close()


def _bundle(stamp, proof=None):
    return [('system', {'reachable': True, 'sysname': 'fixture'}, stamp, 'sys-a', proof),
            ('topology', {'identity': {'sys_name': 'fixture'}, 'interfaces': None}, stamp, 'top-a', proof)]


def _count(m, table):
    return m.db.conn.execute('SELECT COUNT(*) AS n FROM ' + table).fetchone()['n']


def test_snmp_bundle_atomic_replay_and_partial_conflict(isolated_schema, tmp_path, monkeypatch):
    """Stage 2: a failed bundle leaves no marker; replay no-op; partial refused."""
    from netconfig import monitor_persistence as mp
    from test_web_ux import _device
    params, schema = isolated_schema
    m = _node(tmp_path, monkeypatch, params, schema, 'node-a')
    try:
        _device(m, 'sw', '192.0.2.1', snmp_version='v2c'); dev = m.inv.get('sw'); stamp = time.time() - 10
        original = m.db.set_topology_device_identity
        def fail(*a, **k):
            original(*a, **k); raise OSError('fixture write failure')
        monkeypatch.setattr(m.db, 'set_topology_device_identity', fail)
        with pytest.raises(OSError):
            mp.persist_snmp_bundle(m, dev, _bundle(stamp), begin_cycle=True)
        assert not m.inv.get_facts('sw') and _count(m, 'monitor_skipped_receipts') == 0 and _count(m, 'monitor_snmp_pending') == 0
        monkeypatch.setattr(m.db, 'set_topology_device_identity', original)
        assert mp.persist_snmp_bundle(m, dev, _bundle(stamp), begin_cycle=True) == [True, True]
        assert mp.persist_snmp_bundle(m, dev, _bundle(stamp), begin_cycle=True) == [None, None]
        mixed = _bundle(stamp); mixed[1] = ('topology', {'identity': {'sys_name': 'changed'}, 'interfaces': None}, stamp + 1, 'top-b', None)
        with pytest.raises(ValueError, match='Partial'):
            mp.persist_snmp_bundle(m, dev, mixed, begin_cycle=True)
        assert _count(m, 'monitor_skipped_receipts') == 2 and _count(m, 'monitor_snmp_pending') == 1
    finally:
        m.close()


def test_snmp_pending_cycle_survives_crash_and_completes_on_other_node(isolated_schema, tmp_path, monkeypatch):
    """Stage 2: node A's interrupted cycle is visible to node B, never silently completed."""
    from netconfig import monitor_persistence as mp
    from test_web_ux import _device
    params, schema = isolated_schema
    a = _node(tmp_path, monkeypatch, params, schema, 'node-a')
    try:
        _device(a, 'sw', '192.0.2.1', snmp_version='v2c'); dev = a.inv.get('sw')
        stamp = time.time() - 10
        mp.persist_snmp_bundle(a, dev, _bundle(stamp), begin_cycle=True)
    finally:
        a.close()                                         # node A "crashes" before projection
    b = _node(tmp_path, monkeypatch, params, schema, 'node-b')
    try:
        pending = mp.pending_snmp_cycle(b, 'sw')
        assert pending['reason_code'] == 'PERSISTENCE_PENDING' and 'cycle_id' not in pending
        def failure():
            b.sensors.upsert('fixture.projection', device='sw', value='99', status='OK'); raise OSError('fixture')
        with pytest.raises(OSError):
            mp.complete_snmp_cycle(b, dev, 'sys-a', failure)
        assert not b.sensors.list(sensor_type='fixture.projection') and mp.pending_snmp_cycle(b, 'sw')
        with pytest.raises(ValueError):
            mp.complete_snmp_cycle(b, dev, 'wrong', lambda: None)
        # A replay of the same samples cannot stand in for the missing projection.
        with pytest.raises(ValueError, match='fresh acquisition'):
            mp.persist_complete_snmp_cycle(b, dev, _bundle(stamp), lambda: None)
        mp.complete_snmp_cycle(b, dev, 'sys-a', lambda: b.sensors.upsert('fixture.projection', device='sw', value='99', status='OK'))
        assert b.sensors.list(sensor_type='fixture.projection') and not mp.pending_snmp_cycle(b, 'sw')
        # A second completion of the same cycle (e.g. by another node) is refused.
        with pytest.raises(ValueError, match='identity changed'):
            mp.complete_snmp_cycle(b, dev, 'sys-a', lambda: pytest.fail('projected twice'))
    finally:
        b.close()


def test_snmp_cycle_completion_revalidates_credential(isolated_schema, tmp_path, monkeypatch):
    from netconfig import monitor_persistence as mp
    from test_web_ux import _device
    params, schema = isolated_schema
    m = _node(tmp_path, monkeypatch, params, schema, 'node-a')
    try:
        m.vault.create('fixture-master-password', iters=10000); m.unlock_vault('fixture-master-password')
        m.vault.set_secret('fixture-snmp', snmp_community='fixture-one')
        _device(m, 'sw', '192.0.2.1', snmp_version='v2c', snmp_ref='fixture-snmp'); dev = m.inv.get('sw')
        proof = mp.central_credential_proof(m, dev, ('snmp_ref',))
        mp.persist_snmp_bundle(m, dev, _bundle(time.time() - 10, proof), begin_cycle=True)
        m.vault.set_secret('fixture-snmp', snmp_community='fixture-two')
        with pytest.raises(ValueError, match='credential changed'):
            mp.complete_snmp_cycle(m, dev, 'sys-a', lambda: pytest.fail('must not project'), credential_proof=proof)
        assert mp.pending_snmp_cycle(m, 'sw')
    finally:
        m.close()


FLAGS = (False, False, True)


def _system_rows(m, dev, stamp, name='recovered'):
    from netconfig import monitor_persistence as mp
    return [mp.bound_snmp_snapshot(m, dev, 'system', {'reachable': True, 'sysname': name, 'sysdescr': 'fixture', 'uptime': '1'}, stamp, None)]


def _stage_on(node, dev, rows):
    from netconfig import snmp_recovery as recovery, monitor_schedule as sched
    from netconfig.stop_checks import SNMP_BUNDLE_KEY
    assert sched.claim_check(node, dev['name'], SNMP_BUNDLE_KEY)
    try:
        return recovery.stage(node, dev, rows, FLAGS, False)
    finally:
        sched.release_check(node, dev['name'], SNMP_BUNDLE_KEY)


def test_snmp_staging_is_local_only_on_postgres(isolated_schema, tmp_path, monkeypatch):
    """Stage 3: raw acquisitions are never staged in shared storage on PostgreSQL."""
    from netconfig import snmp_recovery as recovery
    from test_web_ux import _device
    params, schema = isolated_schema
    m = _node(tmp_path, monkeypatch, params, schema, 'node-a')
    try:
        _device(m, 'sw', '192.0.2.1', snmp_version='v2c'); dev = m.inv.get('sw')
        assert _stage_on(m, dev, _system_rows(m, dev, time.time() - 1)) is False
        assert recovery.apply(m, dev, FLAGS) is None and recovery.summary(m, 'sw') is None
        exists = m.db.conn.execute("SELECT to_regclass('monitor_snmp_staged') AS t").fetchone()['t']
        assert exists is None                              # not part of the shared schema
    finally:
        m.close()


def test_snmp_crash_recovery_is_fresh_acquisition_on_other_node(isolated_schema, tmp_path, monkeypatch):
    """Stage 3: after node A dies mid-cycle, node B's fresh poll commits and clears the marker."""
    from netconfig import monitor_persistence as mp
    from test_web_ux import _device
    params, schema = isolated_schema
    a = _node(tmp_path, monkeypatch, params, schema, 'node-a')
    try:
        _device(a, 'sw', '192.0.2.1', snmp_version='v2c'); dev = a.inv.get('sw')
        mp.persist_snmp_bundle(a, dev, _bundle(time.time() - 10), begin_cycle=True)
    finally:
        a.close()                                         # dies before projection
    b = _node(tmp_path, monkeypatch, params, schema, 'node-b')
    try:
        assert mp.pending_snmp_cycle(b, 'sw')['reason_code'] == 'PERSISTENCE_PENDING'
        fresh = _system_rows(b, dev, time.time() - 1, name='fresh')
        projected = []
        mp.persist_complete_snmp_cycle(b, dev, fresh, lambda: projected.append(1))
        assert projected == [1] and mp.pending_snmp_cycle(b, 'sw') is None
        assert b.inv.get_facts('sw')['sysname'] == 'fresh'
    finally:
        b.close()
