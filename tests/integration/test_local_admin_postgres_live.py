"""Native PostgreSQL checks for the local administrative journals.

Real PostgreSQL only (integration tier); every test runs in its own schema.
"""
import concurrent.futures
from datetime import datetime, timedelta, timezone
import os
import time

import pytest

from test_postgres_core_live import _db_in_schema, isolated_schema  # noqa: F401

pytestmark = pytest.mark.skipif(
    os.environ.get("NETCONFIG_INTEGRATION") != "1",
    reason="set NETCONFIG_INTEGRATION=1 with PostgreSQL service running",
)

PRODUCTS = 'vendor,model,release\nExample,Model A,1.0'
HEADER = 'vendor,model,release,source,reported_date,review_until,support_end'


def _refs(days=10):
    today = datetime.now(timezone.utc).date()
    return HEADER + '\n' + ','.join(['Example', 'Model A', '1.0', 'Bulletin A', today.isoformat(),
                                     (today + timedelta(days=30)).isoformat(),
                                     (today + timedelta(days=days)).isoformat()])


def _admin(db, name='tester'):
    db.conn.execute(
        "INSERT INTO users (username,pw_salt,pw_hash,iters,role,fullname,disabled,created) VALUES (?,?,?,?,?,?,0,?)",
        (name, b'salt', b'hash', 1, 'admin', '', time.time()))


def _save(svc, rev='0', days=10):
    return svc.change('tester', rev, 'catalog', products=PRODUCTS, references=_refs(days))


def test_lifecycle_bootstrap_history_and_cross_node(isolated_schema):
    from netconfig.local_support_lifecycle import Lifecycle
    params, schema = isolated_schema
    a = _db_in_schema(params, schema)
    try:
        _admin(a)
        meta = {r['key']: r['value'] for r in a.conn.execute(
            "SELECT key,value FROM storage_meta WHERE key LIKE 'local_support_lifecycle_schema%'").fetchall()}
        assert meta['local_support_lifecycle_schema'] == '1' and len(meta['local_support_lifecycle_schema_pg_catalog']) == 64
        svc = Lifecycle(a)
        assert _save(svc) == 1 and _save(svc, '1', 20) == 2
        assert svc.change('tester', '2', 'restore', origin='1') == 3
        b = _db_in_schema(params, schema)  # a second node re-verifies the contract at startup
        try:
            snap = Lifecycle(b).snapshot('tester')
            assert snap['revision'] == 3 and snap['history'][-1]['restored_from'] == 1
            assert snap['state']['references'] == snap['history'][0]['state']['references']
        finally:
            b.close()
    finally:
        a.close()


def test_lifecycle_concurrent_writers_serialize(isolated_schema):
    from netconfig.local_support_lifecycle import Lifecycle
    params, schema = isolated_schema
    seed = _db_in_schema(params, schema)
    try:
        _admin(seed)
        _save(Lifecycle(seed))
    finally:
        seed.close()

    def writer(days):
        db = _db_in_schema(params, schema)
        try:
            try:
                return _save(Lifecycle(db), '1', days)
            except ValueError:
                return 'stale'
        finally:
            db.close()
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        results = list(pool.map(writer, [20, 25]))
    assert sorted(map(str, results)) == ['2', 'stale']


def test_lifecycle_catalog_drift_fails_closed(isolated_schema):
    from netconfig.local_support_lifecycle import Lifecycle
    params, schema = isolated_schema
    db = _db_in_schema(params, schema)
    try:
        _admin(db)
        _save(Lifecycle(db))
        db.conn.execute('ALTER TABLE local_support_lifecycle_revisions ADD COLUMN note TEXT')
        with pytest.raises(RuntimeError, match='verified recovery'):
            Lifecycle(db).snapshot('tester')
    finally:
        db.close()
    with pytest.raises(RuntimeError, match='verified recovery'):
        _db_in_schema(params, schema)


def test_lifecycle_migrates_from_sqlite(tmp_path, isolated_schema):
    from netconfig.db import Database
    from netconfig.local_support_lifecycle import Lifecycle
    from netconfig.postgres_core import migrate_sqlite_to_postgres
    params, schema = isolated_schema
    source = Database(str(tmp_path / 'source.db'))
    try:
        _admin(source)
        source.conn.commit()
        svc = Lifecycle(source)
        _save(svc)
        _save(svc, '1', 20)
        expected = svc.snapshot('tester')
    finally:
        source.close()
    target = _db_in_schema(params, schema)
    try:
        result = migrate_sqlite_to_postgres(str(tmp_path / 'source.db'), target)
        assert result['tables']['local_support_lifecycle_revisions'] == 2
        moved = Lifecycle(target)
        snap = moved.snapshot('tester')
        assert snap['revision'] == 2 and snap['state'] == expected['state']
        assert [r['payload'] for r in snap['history']] == [r['payload'] for r in expected['history']]
        assert _save(moved, '2', 30) == 3  # the migrated journal keeps growing on PostgreSQL
    finally:
        target.close()


# ---- all journals on a PostgreSQL Manager, and a full SQLite -> PostgreSQL copy ----

def _pg_manager(isolated_schema, tmp_path, monkeypatch, node='local-admin-fixture'):
    from netconfig.manager import Manager
    params, schema = isolated_schema
    monkeypatch.setattr('netconfig.postgres_core.build_core_database', lambda *a, **k: _db_in_schema(params, schema))
    monkeypatch.setenv('NETCONFIG_NODE_ID', node)
    return Manager(str(tmp_path / node))


def _features(m, **flags):
    from netconfig import optional_features
    m.settings.update(flags)
    optional_features.publish(m, m.settings)


def _populate(m):
    """One record in every local journal, through each tool's own API."""
    from types import SimpleNamespace
    import json
    from netconfig.duty_planning_local import LocalDutyPlanning
    from netconfig.ipam_local import LocalIPAM
    from netconfig.local_policy_drafts import Drafts, _TYPES
    from netconfig.local_resource_associations import Associations
    from netconfig.local_support_lifecycle import Lifecycle
    from netconfig.template_policy_draft import _specs
    from test_dsc0708_policy_draft import setup, blank
    from test_hie0608_local_channel_batches import saved
    from test_web_ux import _device
    console = SimpleNamespace(m=m)
    _features(m, optional_device_templates=True, optional_policy_inheritance=True)
    svc, pack, form = setup(console, 'linux', ['cpu'])
    rev = form['revision']
    values = blank(pack)
    values['cpu.value.warning_above'] = '80'
    Drafts(m.db).save('tester', 'pack', rev, '0', values)
    _device(m, 'fixture', '192.0.2.10', enabled=False)
    m.db.conn.execute(
        'INSERT INTO channel_sensors(id,sensor_type,device,resource,primary_channel,definitions,limits_json,revision) VALUES(?,?,?,?,?,?,?,?)',
        ('a' * 32, _TYPES['cpu'], 'fixture', 'private-resource-cpu', 'value', json.dumps(_specs('cpu')[0]),
         json.dumps({'value': {'warning_above': 80}}), 'd' * 32))
    m.db.conn.commit()
    assoc = Associations(m.db)
    args = ('tester', 'pack', rev, '0', '1', 'cpu', 'a' * 32)
    assoc.confirm(*args, assoc.preview(*args)[1])
    _save(Lifecycle(m.db))
    LocalDutyPlanning(m.db).change('tester', 0, 'team-add', label='Team')
    ipam = LocalIPAM(m.db)
    sid = ipam.add_subnet('tester', '192.0.2.0/24', 'fixture')
    subnet = ipam.snapshot('tester', sid)['selected']
    rid = ipam.add_record('tester', sid, subnet['revision'], '192.0.2.20', 'reservation', 'printer', 30)
    record = ipam.snapshot('tester', sid)['records'][0]
    ipam.cancel_record('tester', rid, record['revision'])
    cancelled = [r for r in ipam.snapshot('tester', sid)['records'] if r['id'] == rid][0]
    ipam.restore_record('tester', rid, cancelled['revision'], 30)
    _, _, batch = saved(console)
    return {'rev': rev, 'sid': sid, 'batch': batch}


def _views(m, keys):
    from netconfig import local_channel_batches as batches
    from netconfig.duty_planning_local import LocalDutyPlanning
    from netconfig.ipam_local import LocalIPAM
    from netconfig.local_policy_drafts import Drafts
    from netconfig.local_resource_associations import Associations
    from netconfig.local_support_lifecycle import Lifecycle
    duty = LocalDutyPlanning(m.db).snapshot('tester')
    ipam = LocalIPAM(m.db).snapshot('tester', keys['sid'])
    return {
        'templates': [(t['name'], t['revision'], t['data']) for t in __import__('netconfig.device_templates', fromlist=['x']).DeviceTemplates(m).all()],
        'drafts': [(r['revision'], r['payload']) for r in Drafts(m.db).snapshot('tester', 'pack', keys['rev'])['history']],
        'associations': Associations(m.db).snapshot('tester', 'pack', keys['rev']),
        'lifecycle': Lifecycle(m.db).snapshot('tester')['state'],
        'duty': (duty['revision'], duty['state']),
        'ipam': sorted((r['id'], r['address'], r['cancelled'] is None, r['restored_from']) for r in ipam['records']),
        'batch': batches.history(m, 'tester', keys['batch'])['payload'],
    }


def test_all_journals_work_natively_on_postgres(isolated_schema, tmp_path, monkeypatch):
    m = _pg_manager(isolated_schema, tmp_path, monkeypatch)
    try:
        m.users.create('tester', 'tester-password-1', role='admin')
        keys = _populate(m)
        view = _views(m, keys)
        assert view['duty'][0] == 1 and len(view['ipam']) == 2 and view['drafts'][0][0] == 1
        assert {g['capability']: g['status'] for g in view['associations']['groups']}['cpu'] != 'Unbound'
    finally:
        m.close()
    other = _pg_manager(isolated_schema, tmp_path, monkeypatch, node='local-admin-peer')
    try:
        assert _views(other, keys) == view  # a second node sees the same verified journals
    finally:
        other.close()


def test_all_journals_migrate_from_sqlite_and_keep_working(isolated_schema, tmp_path, monkeypatch):
    from netconfig.manager import Manager
    from netconfig.postgres_core import migrate_sqlite_to_postgres
    from netconfig.duty_planning_local import LocalDutyPlanning
    from netconfig.local_support_lifecycle import Lifecycle
    params, schema = isolated_schema
    source = Manager(str(tmp_path / 'source'))
    try:
        source.users.create('tester', 'tester-password-1', role='admin')
        keys = _populate(source)
        expected = _views(source, keys)
        path = source.db.path
        catalog = sorted(tuple(r) for r in source.db.conn.execute(
            'SELECT id,device,kind,target,expected_json,host_digest,revision FROM monitor_checks').fetchall())
        assert catalog  # Channel batches always come with saved checks
    finally:
        source.close()
    target = _db_in_schema(params, schema)
    try:
        result = migrate_sqlite_to_postgres(path, target)
        for table, n in {'device_setup_templates': 1, 'local_policy_draft_revisions': 1,
                         'local_resource_association_revisions': 1, 'local_support_lifecycle_revisions': 1,
                         'duty_local_revisions': 1, 'ipam_local_subnets': 1, 'ipam_local_records': 2,
                         'local_channel_policy_batches': 1}.items():
            assert result['tables'][table] == n, (table, result['tables'].get(table))
        assert result['tables']['monitor_checks'] == len(catalog)
        moved = sorted(tuple(r.values()) for r in target.conn.execute(
            'SELECT id,device,kind,target,expected_json,host_digest,revision FROM monitor_checks').fetchall())
        assert moved == catalog  # stable configuration IDs preserved
    finally:
        target.close()
    m = _pg_manager(isolated_schema, tmp_path, monkeypatch)
    try:
        _features(m, optional_device_templates=True, optional_policy_inheritance=True)
        assert _views(m, keys) == expected
        assert _save(Lifecycle(m.db), '1', 40) == 2
        assert LocalDutyPlanning(m.db).change('tester', 1, 'team-add', label='Second') == 2
    finally:
        m.close()


def test_migration_refuses_damaged_source_journal(isolated_schema, tmp_path):
    import sqlite3
    from netconfig.db import Database
    from netconfig.postgres_core import migrate_sqlite_to_postgres
    params, schema = isolated_schema
    source = Database(str(tmp_path / 'damaged.db'))
    try:
        source.conn.execute("UPDATE storage_meta SET value='9' WHERE key='duty_local_schema'")
        source.conn.commit()
    finally:
        source.close()
    target = _db_in_schema(params, schema)
    try:
        with pytest.raises(RuntimeError, match='duty planning'):
            migrate_sqlite_to_postgres(str(tmp_path / 'damaged.db'), target)
        assert target.conn.execute('SELECT COUNT(*) AS n FROM duty_local_revisions').fetchone()['n'] == 0
    finally:
        target.close()
    assert sqlite3.connect(tmp_path / 'damaged.db').execute('SELECT 1').fetchone()


def test_ipam_concurrent_capacity_serializes(isolated_schema):
    from netconfig.ipam_local import LocalIPAM
    params, schema = isolated_schema
    seed = _db_in_schema(params, schema)
    try:
        _admin(seed)
    finally:
        seed.close()

    def add(cidr):
        db = _db_in_schema(params, schema)
        try:
            try:
                return LocalIPAM(db).add_subnet('tester', cidr, 'race')
            except ValueError:
                return 'refused'
        finally:
            db.close()
    # Overlapping subnets: only one may be saved even when submitted at once.
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        results = list(pool.map(add, ['198.51.100.0/24', '198.51.100.0/25']))
    assert sorted(r == 'refused' for r in results) == [False, True]


# ---- saved monitor-check catalog (Problem 6) ----

def _rows(db, device):
    return {(r['kind'], r['target']): (r['id'], r['revision']) for r in db.conn.execute(
        'SELECT id,kind,target,revision FROM monitor_checks WHERE device=?', (device,)).fetchall()}


def test_monitor_catalog_follows_inventory_on_postgres(isolated_schema):
    from netconfig import monitor_checks
    from netconfig.inventory import Inventory
    params, schema = isolated_schema
    db = _db_in_schema(params, schema)
    try:
        inv = Inventory(db.conn)
        inv.upsert(name='srv', host='192.0.2.30', device_type='system', monitor_ports='tcp/22,tcp/443')
        first = _rows(db, 'srv')
        assert set(first) == {('port', 'tcp/22'), ('port', 'tcp/443')}
        inv.upsert(name='srv', host='192.0.2.30', device_type='system', monitor_ports='tcp/443,tcp/8443')
        second = _rows(db, 'srv')
        assert second[('port', 'tcp/443')] == first[('port', 'tcp/443')]  # unchanged check keeps its ID
        assert ('port', 'tcp/22') not in second and ('port', 'tcp/8443') in second
        summary = monitor_checks.stored_config_summary(db.conn, 'srv')
        assert summary['state'] == 'CONSISTENT' and summary['groups']['port']['configured'] == 2
        inv.rename('srv', 'srv2')
        assert _rows(db, 'srv2') == second and _rows(db, 'srv') == {}
        transitions = [r['detail'] for r in db.conn.execute(
            "SELECT detail FROM audit WHERE action='monitor_config_identity' ORDER BY id").fetchall()]
        assert any('"renamed"' in t for t in transitions) and any('"retired"' in t for t in transitions)
        inv.delete('srv2')
        assert db.conn.execute('SELECT COUNT(*) AS n FROM monitor_checks').fetchone()['n'] == 0
    finally:
        db.close()


def test_monitor_catalog_editor_guard_on_postgres(isolated_schema):
    from netconfig import monitor_checks
    from netconfig.inventory import Inventory
    params, schema = isolated_schema
    a = _db_in_schema(params, schema)
    b = _db_in_schema(params, schema)
    try:
        Inventory(a.conn).upsert(name='srv', host='192.0.2.31', device_type='system', monitor_ports='tcp/22')
        token, original = monitor_checks.editor_snapshot(a.conn, 'srv', 'k' * 64, validate=True)
        assert original['host'] == '192.0.2.31'
        # Another node changes the saved checks; the stale editor must be refused.
        Inventory(b.conn).upsert(name='srv', host='192.0.2.31', device_type='system', monitor_ports='tcp/23')
        with pytest.raises(monitor_checks.EditorConflict):
            Inventory(a.conn).upsert(name='srv', host='192.0.2.31', device_type='system', monitor_ports='tcp/24',
                                     _editor_guard=('srv', 'k' * 64, token))
        assert set(_rows(a, 'srv')) == {('port', 'tcp/23')}
    finally:
        a.close()
        b.close()


def test_monitor_catalog_refuses_lost_table_with_retained_audit(isolated_schema):
    from netconfig.inventory import Inventory
    params, schema = isolated_schema
    db = _db_in_schema(params, schema)
    try:
        Inventory(db.conn).upsert(name='kept', host='192.0.2.33', device_type='system', monitor_ports='tcp/22')
        db.conn.execute('DROP TABLE monitor_checks')
        db.conn.execute("DELETE FROM storage_meta WHERE key LIKE 'monitor_checks_config_migration%'")
    finally:
        db.close()
    with pytest.raises(RuntimeError, match='inconsistent'):
        _db_in_schema(params, schema)  # audit proves the catalog existed: no silent rebuild


def test_monitor_catalog_backfills_on_upgrade_and_refuses_drift(isolated_schema):
    from netconfig.inventory import Inventory
    params, schema = isolated_schema
    db = _db_in_schema(params, schema)
    try:
        Inventory(db.conn).upsert(name='old', host='192.0.2.32', device_type='system', monitor_ports='tcp/22')
        # Simulate an install from before the catalog existed on PostgreSQL.
        db.conn.execute('DROP TABLE monitor_checks')
        db.conn.execute("DELETE FROM storage_meta WHERE key LIKE 'monitor_checks_config_migration%'")
        # Older PostgreSQL installs never wrote catalog identity audit either.
        db.conn.execute("DELETE FROM audit WHERE action='monitor_config_identity'")
    finally:
        db.close()
    db = _db_in_schema(params, schema)
    try:
        assert set(_rows(db, 'old')) == {('port', 'tcp/22')}  # backfilled at open
        db.conn.execute('ALTER TABLE monitor_checks ADD COLUMN note TEXT')
    finally:
        db.close()
    with pytest.raises(RuntimeError, match='inconsistent'):
        _db_in_schema(params, schema)
