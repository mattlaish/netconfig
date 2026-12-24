"""Dialect-neutral storage contract for the local administrative journals.

SQLite keeps each tool's exact stored-DDL comparison. PostgreSQL has no stored
DDL text, so the contract is the catalog description (columns, constraints,
indexes, triggers) the tool's own DDL produces: at bootstrap it is derived from
the code by creating the DDL as temporary tables inside a rolled-back
savepoint, compared with the live tables and recorded; every later check
compares the live catalog with that record. Drift fails closed in both cases.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import time

try:  # PostgreSQL is optional; SQLite-only installs have no driver.
    import psycopg as _psycopg
    DB_ERRORS = (sqlite3.Error, _psycopg.Error)
except ModuleNotFoundError:  # pragma: no cover - driver absent
    DB_ERRORS = (sqlite3.Error,)


class _Rollback(Exception):
    pass


def is_postgres(conn):
    return getattr(conn, 'dialect', None) == 'postgres'


def supported(db):
    return getattr(db, 'dialect', None) in ('sqlite', 'postgres')


def table_present(conn, name):
    if is_postgres(conn):
        row = conn.execute(
            "SELECT 1 AS present FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace "
            "WHERE n.nspname=current_schema() AND c.relname=? AND c.relkind='r'", (name,)).fetchone()
        return bool(row)
    return bool(conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone())


def marker(conn, key):
    if not table_present(conn, 'storage_meta'):
        return None
    row = conn.execute('SELECT value FROM storage_meta WHERE key=?', (key,)).fetchone()
    return None if row is None else row['value'] if is_postgres(conn) else row[0]


def retained_audit(conn, actions):
    if not table_present(conn, 'audit'):
        return False
    marks = ','.join('?' for _ in actions)
    return bool(conn.execute(f'SELECT 1 AS present FROM audit WHERE action IN ({marks}) LIMIT 1', tuple(actions)).fetchone())


def serialize(conn, name):
    """Serialize one tool's writers on PostgreSQL; SQLite already holds its writer lock."""
    if is_postgres(conn):
        conn.execute('SELECT pg_advisory_xact_lock(hashtextextended(?,0)) AS locked', ('netconfig.local.' + name,))


def _strip_schema(text):
    return re.sub(r'\bON\s+(?:ONLY\s+)?[A-Za-z_][A-Za-z0-9_$]*\.', 'ON ', text)


def _describe(conn, tables, *, temporary):
    out = []
    for table in tables:
        row = conn.execute(
            "SELECT c.oid AS oid, c.relpersistence AS persistence, c.relkind AS kind, n.nspname AS nsp "
            "FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE c.oid=to_regclass(?)",
            (table,)).fetchone()
        if not row or row['kind'] != 'r' or (row['persistence'] == 't') != temporary:
            return None
        if not temporary and row['nsp'] != conn.execute('SELECT current_schema() AS s').fetchone()['s']:
            return None
        oid = row['oid']
        columns = [[r['name'], r['type'], bool(r['notnull']), r['dflt']] for r in conn.execute(
            "SELECT a.attname AS name, format_type(a.atttypid,a.atttypmod) AS type, a.attnotnull AS notnull, "
            "pg_get_expr(d.adbin,d.adrelid) AS dflt FROM pg_attribute a "
            "LEFT JOIN pg_attrdef d ON d.adrelid=a.attrelid AND d.adnum=a.attnum "
            "WHERE a.attrelid=? AND a.attnum>0 AND NOT a.attisdropped ORDER BY a.attnum", (oid,)).fetchall()]
        constraints = [[r['name'], r['kind'], r['def']] for r in conn.execute(
            "SELECT conname AS name, contype AS kind, pg_get_constraintdef(oid) AS def "
            "FROM pg_constraint WHERE conrelid=? ORDER BY conname", (oid,)).fetchall()]
        indexes = [[r['name'], _strip_schema(r['def'])] for r in conn.execute(
            "SELECT c.relname AS name, pg_get_indexdef(i.indexrelid) AS def FROM pg_index i "
            "JOIN pg_class c ON c.oid=i.indexrelid WHERE i.indrelid=? ORDER BY c.relname", (oid,)).fetchall()]
        triggers = conn.execute(
            "SELECT COUNT(*) AS n FROM pg_trigger WHERE tgrelid=? AND NOT tgisinternal", (oid,)).fetchone()['n']
        policies = conn.execute("SELECT COUNT(*) AS n FROM pg_policy WHERE polrelid=?", (oid,)).fetchone()['n']
        out.append([table, columns, constraints, indexes, int(triggers), int(policies)])
    return out


def _digest(description):
    return hashlib.sha256(json.dumps(description, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def _pg_statement(ddl, *, temporary):
    from .postgres_core import _portable_type
    statement = _portable_type(ddl)
    if temporary:
        statement = re.sub(r'^\s*CREATE\s+TABLE\s+', 'CREATE TEMPORARY TABLE ', statement, count=1, flags=re.I)
    return statement


def _expected(conn, tables, ddls, shadow=()):
    """Catalog the code's own DDL produces, without leaving any object behind.

    A temporary table may only reference temporary tables, so each core table
    named in ``shadow`` is first copied (structure only) as a temporary table.
    """
    result = {}
    try:
        with conn.transaction():
            for name in shadow:
                conn.execute(f'CREATE TEMPORARY TABLE {name} (LIKE {name} INCLUDING ALL)')
            for ddl in ddls:
                conn.execute(_pg_statement(ddl, temporary=True))
            result['description'] = _describe(conn, tables, temporary=True)
            raise _Rollback
    except _Rollback:
        pass
    if not result.get('description'):
        raise RuntimeError('Local storage contract could not be derived on PostgreSQL.')
    return result['description']


def _catalog_key(key):
    return key + '_pg_catalog'


def pg_verify(conn, *, key, version, tables, actions, message):
    """Per-use PostgreSQL check: marker, recorded catalog and live catalog agree."""
    mark = marker(conn, key)
    present = [t for t in tables if table_present(conn, t)]
    if mark is None and not present and not retained_audit(conn, actions):
        return False
    recorded = marker(conn, _catalog_key(key))
    live = _describe(conn, tables, temporary=False) if len(present) == len(tables) else None
    if mark != version or recorded is None or live is None or _digest(live) != recorded:
        raise RuntimeError(message)
    return True


def pg_initialize(db, *, key, version, tables, ddls, actions, message, shadow=(), on_create=None):
    """Create, or re-verify against the code, one tool's PostgreSQL tables.

    ``on_create`` runs once, in the same transaction, right after creation.
    """
    conn = db.conn
    with conn.transaction():
        serialize(conn, 'schema')
        expected = _expected(conn, tables, ddls, shadow)
        mark = marker(conn, key)
        present = [t for t in tables if table_present(conn, t)]
        if mark is None and not present:
            if retained_audit(conn, actions):
                raise RuntimeError(message)
            for ddl in ddls:
                conn.execute(_pg_statement(ddl, temporary=False))
            now = time.time()
            conn.execute('INSERT INTO storage_meta(key,value,updated_ts) VALUES(?,?,?)', (key, version, now))
            conn.execute('INSERT INTO storage_meta(key,value,updated_ts) VALUES(?,?,?)',
                         (_catalog_key(key), _digest(expected), now))
            if on_create is not None:
                on_create(conn)
        live = _describe(conn, tables, temporary=False) if len([t for t in tables if table_present(conn, t)]) == len(tables) else None
        if (marker(conn, key) != version or live != expected
                or marker(conn, _catalog_key(key)) != _digest(expected)):
            raise RuntimeError(message)


def copy_rows(source, target, table):
    """Copy one local journal table verbatim from a SQLite source (FK order is the caller's)."""
    rows = source.execute(f'SELECT * FROM {table} ORDER BY rowid').fetchall()
    if not rows:
        return 0
    cols = list(rows[0].keys())
    sql = f"INSERT INTO {table} ({','.join(cols)}) VALUES ({','.join('?' for _ in cols)})"
    for row in rows:
        target.conn.execute(sql, tuple(row[c] for c in cols))
    return len(rows)


def initialize_all(db):
    """Bootstrap every local journal on SQLite or PostgreSQL, in FK-safe order."""
    from .ipam_local import initialize as ipam
    from .duty_planning_local import initialize as duty
    from .local_policy_drafts import initialize as drafts
    from .local_support_lifecycle import initialize as lifecycle
    from .local_resource_associations import initialize as associations
    from .local_channel_batches import initialize as batches
    for step in (ipam, duty, drafts, lifecycle, associations, batches):
        step(db)


# Journals whose SQLite rows migrate verbatim, in FK-safe order.
def migratable():
    from . import device_templates, duty_planning_local, ipam_local, local_channel_batches, local_policy_drafts
    from . import monitor_checks
    from . import local_resource_associations, local_support_lifecycle
    return (monitor_checks, device_templates, local_policy_drafts, local_resource_associations,
            local_support_lifecycle, local_channel_batches, duty_planning_local, ipam_local)


def verify_sources(source):
    for module in migratable():
        module.contains_local_data(source)


def verify_source_file(path):
    """Read-only check of every journal contract in a SQLite file (never creates it)."""
    from pathlib import Path
    path = Path(path)
    if not path.exists():
        return
    try:
        source = sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True, timeout=2)
        try:
            source.row_factory = sqlite3.Row
            verify_sources(source)
        finally:
            source.close()
    except sqlite3.Error as exc:
        raise RuntimeError('Local administrative storage could not be verified.') from exc


def migrate_all(source, target):
    """Verify every SQLite journal, then copy it into the bootstrapped PostgreSQL tables."""
    out = {}
    for module in migratable():
        moved = module.migrate(source, target)
        out.update(moved if isinstance(moved, dict) else {module._TABLE: moved})
    return out


def target_dirty(target):
    out = []
    for module in migratable():
        for table in getattr(module, '_TABLES', None) or (module._TABLE,):
            if not table_present(target.conn, table):
                continue
            row = target.conn.execute(f'SELECT COUNT(*) AS n FROM {table}').fetchone()
            if row and int(row['n'] or 0):
                out.append(table)
    return out
