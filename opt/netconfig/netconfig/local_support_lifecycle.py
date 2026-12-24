"""Local administrative reference journal, not firmware/identity authority."""
import hashlib
import json
import math
import re
from datetime import datetime, timezone

from .local_storage import copy_rows, is_postgres, pg_initialize, pg_verify, serialize, supported
from .support_lifecycle_review import review, MAX_ROWS, PRODUCT_HEADER, REFERENCE_HEADER

_KEY = 'local_support_lifecycle_schema'
_ACTION = 'local_support_lifecycle_revision'
_DDL = '''CREATE TABLE local_support_lifecycle_revisions (
    revision INTEGER PRIMARY KEY CHECK(revision>0), actor TEXT NOT NULL,
    saved_at TEXT NOT NULL, operation TEXT NOT NULL, restored_from INTEGER,
    payload TEXT NOT NULL)'''
_MAX_PAYLOAD = 256 * 1024


def _json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)


def _sha(value):
    return hashlib.sha256(_json(value).encode()).hexdigest()


def _decode(value):
    def unique(pairs):
        d = {}
        for k, v in pairs:
            if k in d:
                raise ValueError('Duplicate lifecycle field.')
            d[k] = v
        return d
    def invalid(_):
        raise ValueError('Invalid lifecycle constant.')
    if type(value) is not str or len(value.encode()) > _MAX_PAYLOAD:
        raise ValueError('Invalid lifecycle payload.')
    try:
        return json.loads(value, object_pairs_hook=unique, parse_constant=invalid)
    except (ValueError, TypeError, RecursionError) as exc:
        raise ValueError('Invalid lifecycle payload.') from exc


_TABLE = 'local_support_lifecycle_revisions'
_MESSAGE = 'Local lifecycle storage incomplete; verified recovery required.'


def _schema(conn):
    if is_postgres(conn):
        return pg_verify(conn, key=_KEY, version='1', tables=(_TABLE,), actions=(_ACTION,), message=_MESSAGE)
    marker = conn.execute('SELECT value FROM storage_meta WHERE key=?', (_KEY,)).fetchone() if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='storage_meta'").fetchone() else None
    objects = conn.execute("SELECT type,sql FROM sqlite_master WHERE name='local_support_lifecycle_revisions' COLLATE NOCASE").fetchall()
    retained = conn.execute('SELECT 1 FROM audit WHERE action=? LIMIT 1', (_ACTION,)).fetchone() if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='audit'").fetchone() else None
    if not marker and not objects and not retained:
        return False
    if not marker or marker[0] != '1' or len(objects) != 1 or tuple(objects[0]) != ('table', _DDL):
        raise RuntimeError(_MESSAGE)
    return True


def initialize(db):
    if db.dialect == 'postgres':
        pg_initialize(db, key=_KEY, version='1', tables=(_TABLE,), ddls=(_DDL,), actions=(_ACTION,), message=_MESSAGE)
    elif db.dialect == 'sqlite':
        with db.conn.transaction():
            if not _schema(db.conn):
                db.conn.execute(_DDL)
                db.conn.execute('INSERT INTO storage_meta(key,value,updated_ts) VALUES(?,?,?)',
                                (_KEY, '1', datetime.now(timezone.utc).timestamp()))


def contains_local_data(conn):
    return bool(_schema(conn) and (conn.execute('SELECT 1 FROM local_support_lifecycle_revisions LIMIT 1').fetchone()
                or conn.execute('SELECT 1 FROM audit WHERE action=? LIMIT 1', (_ACTION,)).fetchone()))


def migrate(source, target):
    """Copy a verified SQLite journal; the PostgreSQL side is re-verified on use."""
    return copy_rows(source, target, _TABLE) if _schema(source) else 0


def _rev(value):
    if type(value) is not str or not re.fullmatch(r'0|[1-9][0-9]{0,14}', value):
        raise ValueError('Invalid lifecycle revision.')
    return int(value)


def _name(value):
    if type(value) is not str or not 1 <= len(value) <= 128 or value != value.strip() or not all(c.isprintable() for c in value):
        raise ValueError('Enter an exact saved asset name.')
    return value


def _empty():
    return {'products': ','.join(PRODUCT_HEADER), 'references': ','.join(REFERENCE_HEADER),
            'catalog_revision': 0, 'links': {}}


def _report(state, day):
    if state['catalog_revision'] == 0:
        if state != _empty():
            raise ValueError('Invalid empty lifecycle state.')
        return {'as_of_utc': day.isoformat(), 'rows': [], 'reference_count': 0, 'unmatched_reference_rows': 0}
    result = review(state['products'], state['references'], day)
    if result['unmatched_reference_rows']:
        raise ValueError('Every reference must have an exact catalog product.')
    return result


def _keys(result):
    return [[row[k] for k in PRODUCT_HEADER] for row in result['rows']]


def _validate(state, day, revision):
    if type(state) is not dict or set(state) != set(_empty()) or type(state['catalog_revision']) is not int or not 0 <= state['catalog_revision'] <= revision or type(state['links']) is not dict or len(state['links']) > MAX_ROWS:
        raise ValueError('Invalid lifecycle state.')
    report = _report(state, day)
    for name, link in state['links'].items():
        _name(name)
        if (type(link) is not dict or set(link) != {'key', 'catalog_revision', 'stamp'}
                or type(link['key']) is not list or len(link['key']) != 3
                or any(type(v) is not str or not v or len(v) > 80 for v in link['key'])
                or type(link['catalog_revision']) is not int or not 1 <= link['catalog_revision'] <= state['catalog_revision']
                or type(link['stamp']) is not str or not re.fullmatch('[0-9a-f]{64}', link['stamp'])):
            raise ValueError('Invalid saved administrative association.')
        if link['catalog_revision'] == state['catalog_revision'] and link['key'] not in _keys(report):
            raise ValueError('Association does not match the confirmed catalog.')
    return report


def _detail(row):
    return _sha([row[k] for k in ('revision', 'actor', 'saved_at', 'operation', 'restored_from', 'payload')])


class Lifecycle:
    def __init__(self, db):
        if not supported(db):
            raise ValueError('Local lifecycle management requires SQLite or PostgreSQL.')
        self.db = db
        self.conn = db.conn

    def _authorize(self, actor):
        user = self.conn.execute('SELECT role,disabled FROM users WHERE username=?', (actor,)).fetchone()
        if not user or user['disabled'] or user['role'] != 'admin':
            raise PermissionError('Administrator required.')
        if not _schema(self.conn):
            raise ValueError('Local lifecycle storage unavailable.')

    def _history(self):
        rows = [dict(r) for r in self.conn.execute('SELECT * FROM local_support_lifecycle_revisions ORDER BY revision')]
        audit = {}
        for r in self.conn.execute('SELECT actor,target,detail FROM audit WHERE action=?', (_ACTION,)):
            n = _rev(r['target'])
            if n in audit or n < 1:
                raise ValueError('Invalid lifecycle audit history.')
            audit[n] = (r['actor'], r['detail'])
        if len(audit) != len(rows):
            raise ValueError('Lifecycle history or audit incomplete.')
        previous = _empty()
        for i, row in enumerate(rows, 1):
            if row['revision'] != i or audit.get(i) != (row['actor'], _detail(row)):
                raise ValueError('Lifecycle history or audit mismatch.')
            try:
                at = datetime.fromisoformat(row['saved_at'])
                if at.utcoffset() != timezone.utc.utcoffset(None) or at.isoformat() != row['saved_at']:
                    raise ValueError
            except (ValueError, TypeError):
                raise ValueError('Invalid lifecycle history time.') from None
            state = _decode(row['payload'])
            _validate(state, at.date(), i)
            if _json(state) != row['payload']:
                raise ValueError('Noncanonical lifecycle history.')
            operation, origin = row['operation'], row['restored_from']
            if operation in ('catalog', 'restore'):
                if state['links'] != previous['links'] or state['catalog_revision'] != i:
                    raise ValueError('Invalid catalog history transition.')
                if operation == 'restore':
                    if type(origin) is not int or not 1 <= origin < i or any(state[k] != rows[origin-1]['state'][k] for k in ('products', 'references')):
                        raise ValueError('Invalid catalog recovery history.')
                elif origin is not None:
                    raise ValueError('Invalid catalog history origin.')
            elif operation in ('link', 'unlink'):
                if origin is not None or any(state[k] != previous[k] for k in ('products', 'references', 'catalog_revision')):
                    raise ValueError('Invalid association history transition.')
                names = set(state['links']) | set(previous['links'])
                changed = [n for n in names if state['links'].get(n) != previous['links'].get(n)]
                if len(changed) != 1 or (operation == 'link' and (changed[0] not in state['links'] or state['links'][changed[0]]['catalog_revision'] != state['catalog_revision'])) or (operation == 'unlink' and changed[0] in state['links']):
                    raise ValueError('Invalid association history change.')
            else:
                raise ValueError('Invalid lifecycle operation.')
            row['state'] = state
            previous = state
        return rows

    def _asset(self, name):
        _name(name)
        row = self.conn.execute('SELECT name,created,updated,availability_epoch FROM devices WHERE name=?', (name,)).fetchone()
        if not row or any(type(row[k]) not in (int,float) or not math.isfinite(row[k]) or row[k] <= 0 for k in ('created','updated')) or type(row['availability_epoch']) is not str:
            raise ValueError('Exact saved asset record unavailable or lacks revision metadata.')
        # Only administrative metadata; never read host, secret refs or samples.
        return _sha(dict(row))

    def _state(self, rows):
        return _decode(rows[-1]['payload']) if rows else _empty()

    def snapshot(self, actor):
        with self.conn.read_transaction():
            self._authorize(actor)
            rows = self._history(); state = self._state(rows)
            report = _report(state, datetime.now(timezone.utc).date())
            links = []
            for name, link in sorted(state['links'].items()):
                try:
                    current = self._asset(name) == link['stamp']
                except ValueError:
                    current = False
                valid = current and link['catalog_revision'] == state['catalog_revision']
                links.append({'name': name, 'key': link['key'], 'confirmed_revision': link['catalog_revision'],
                              'status': 'Administrative association' if valid else 'Reconfirmation required',
                              'comparison': next((r['comparison'] for r in report['rows'] if [r[k] for k in PRODUCT_HEADER] == link['key']), 'Unknown') if valid else 'Unknown'})
            return {'revision': len(rows), 'state': state, 'history': rows, 'report': report, 'links': links}

    def select_asset(self, actor, expected, name, index):
        with self.conn.read_transaction():
            self._authorize(actor); rows = self._history()
            if _rev(expected) != len(rows):
                raise ValueError('Lifecycle revision changed; reopen review.')
            state = self._state(rows); keys = _keys(_report(state, datetime.now(timezone.utc).date()))
            i = _rev(index)
            if i >= len(keys):
                raise ValueError('Choose an exact catalog product.')
            return {'name': name, 'key': keys[i], 'stamp': _sha([name, keys[i], len(rows), self._asset(name)])}

    def change(self, actor, expected, operation, *, products=None, references=None, origin=None, name=None, index=None, stamp=None):
        with self.conn.transaction():
            serialize(self.conn, _TABLE)
            self._authorize(actor); rows = self._history()
            if _rev(expected) != len(rows):
                raise ValueError('Lifecycle revision changed; reopen review.')
            state = self._state(rows); before = _json(state); n = len(rows) + 1
            now = datetime.now(timezone.utc); restored = None
            if operation == 'catalog':
                state.update(products=products, references=references, catalog_revision=n)
                if rows and all(state[k] == rows[-1]['state'][k] for k in ('products','references')):
                    raise ValueError('No catalog change.')
            elif operation == 'restore':
                restored = _rev(origin)
                if not 1 <= restored < n or not rows[restored-1]['state']['catalog_revision']:
                    raise ValueError('Choose an existing historical catalog.')
                old = rows[restored-1]['state']
                if all(state[k] == old[k] for k in ('products','references')):
                    raise ValueError('No catalog change.')
                state.update(products=old['products'], references=old['references'], catalog_revision=n)
            elif operation == 'link':
                keys = _keys(_report(state, now.date())); i = _rev(index)
                asset_stamp = self._asset(name)
                if i >= len(keys) or _sha([name, keys[i], len(rows), asset_stamp]) != stamp:
                    raise ValueError('Saved asset or product changed; reopen review.')
                state['links'][name] = {'key': keys[i], 'catalog_revision': state['catalog_revision'], 'stamp': asset_stamp}
            elif operation == 'unlink':
                _name(name)
                if name not in state['links']:
                    raise ValueError('Administrative association unavailable.')
                del state['links'][name]
            else:
                raise ValueError('Unknown lifecycle operation.')
            _validate(state, now.date(), n)
            payload = _json(state)
            if payload == before or len(payload.encode()) > _MAX_PAYLOAD:
                raise ValueError('No change or lifecycle payload exceeds input boundary.')
            row = dict(revision=n, actor=actor, saved_at=now.isoformat(), operation=operation, restored_from=restored, payload=payload)
            self.conn.execute('INSERT INTO local_support_lifecycle_revisions(revision,actor,saved_at,operation,restored_from,payload) VALUES(?,?,?,?,?,?)', tuple(row.values()))
            self.db.audit(actor, _ACTION, str(n), _detail(row))
            confirmed = self._history()
            if (len(confirmed) != n or confirmed[:-1] != rows
                    or any(confirmed[-1][key] != value for key, value in row.items())):
                raise ValueError('Lifecycle revision publication not confirmed; rolled back.')
            return n
