"""Reviewed local Channel batch history and exact, whole-batch recovery.

No device operations. Store only policy values and identity digests, never
resource targets, connection settings, observations or credential material.
"""
from datetime import datetime, timezone
import hashlib
import json
import re
import uuid

from .sensor_channels import LIMITS, numeric, validate_definitions, validate_limits
from .users import can
from .storage_transactions import write_transaction
from .local_storage import copy_rows, is_postgres, pg_initialize, pg_verify, supported

_TABLE = 'local_channel_policy_batches'
_KEY = 'local_channel_policy_batch_schema'
_ACTION = 'local_channel_policy_batch'
_LINK = 'local_channel_policy_batch_restore_link'
_DDL = '''CREATE TABLE local_channel_policy_batches (
    id TEXT PRIMARY KEY, restored_from TEXT UNIQUE REFERENCES local_channel_policy_batches(id),
    actor TEXT NOT NULL, saved_at TEXT NOT NULL, payload TEXT NOT NULL)'''


def _json(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False)


def _digest(value):
    return hashlib.sha256(_json(value).encode()).hexdigest()


def _schema(conn):
    if is_postgres(conn):
        return pg_verify(conn, key=_KEY, version='1', tables=(_TABLE,), actions=(_ACTION, _LINK), message='Local Channel batch storage incomplete; verified recovery required.')
    marker = conn.execute('SELECT value FROM storage_meta WHERE key=?', (_KEY,)).fetchone() if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='storage_meta'").fetchone() else None
    objects = conn.execute('SELECT type,sql FROM sqlite_master WHERE name=? COLLATE NOCASE', (_TABLE,)).fetchall()
    retained = conn.execute('SELECT 1 FROM audit WHERE action IN (?,?) LIMIT 1', (_ACTION,_LINK)).fetchone() if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='audit'").fetchone() else None
    if not marker and not objects and not retained:
        return False
    if not marker or marker[0] != '1' or len(objects) != 1 or tuple(objects[0]) != ('table', _DDL):
        raise RuntimeError('Local Channel batch storage incomplete; verified recovery required.')
    return True


def initialize(db):
    if db.dialect == 'postgres':
        return pg_initialize(db, key=_KEY, version='1', tables=(_TABLE,), ddls=(_DDL,), actions=(_ACTION, _LINK), message='Local Channel batch storage incomplete; verified recovery required.')
    if db.dialect != 'sqlite':
        return
    with db.conn.transaction():
        if not _schema(db.conn):
            db.conn.execute(_DDL)
            db.conn.execute('INSERT INTO storage_meta(key,value,updated_ts) VALUES(?,?,?)', (_KEY, '1', datetime.now(timezone.utc).timestamp()))


def migrate(source, target):
    """Copy a verified SQLite journal; the PostgreSQL side is re-verified on use."""
    return copy_rows(source, target, _TABLE) if _schema(source) else 0


def contains_local_data(conn):
    return bool(_schema(conn) and (conn.execute('SELECT 1 FROM '+_TABLE+' LIMIT 1').fetchone() or conn.execute('SELECT 1 FROM audit WHERE action IN (?,?) LIMIT 1', (_ACTION,_LINK)).fetchone()))


def authorize(manager, actor):
    from .optional_features import require
    if not supported(manager.db):
        raise ValueError('Local Channel batch recovery requires SQLite or PostgreSQL.')
    conn = manager.db.conn
    row = conn.execute('SELECT role,disabled FROM users WHERE username=?', (actor,)).fetchone()
    if not row or row['disabled'] or not can(row['role'], 'settings'):
        raise ValueError('Administrator required.')
    require(manager, 'policy_inheritance')
    if not _schema(conn):
        raise ValueError('Local Channel batch storage unavailable.')


def _id(value, length=32):
    return isinstance(value, str) and re.fullmatch('[0-9a-f]{%d}' % length, value) is not None


def _policy(primary, limits, revision):
    return dict(primary=primary, limits=limits, revision=revision)


def _identity(device, kind, resource, context):
    return _digest([device, kind, resource, context])


def _detail(row):
    return _digest([row[k] for k in ('id', 'restored_from', 'actor', 'saved_at', 'payload')])


def _validate_payload(payload):
    from .monitor_inheritance import MAX_CHANGES
    if not isinstance(payload, dict) or set(payload) != {'scope', 'group', 'source_id', 'targets'} or not _id(payload['scope'], 64) or not _id(payload['source_id']) or not isinstance(payload['group'],str) or not payload['group']:
        raise ValueError('Invalid saved Channel batch.')
    targets = payload['targets']
    if not isinstance(targets, list) or not 1 <= len(targets) <= MAX_CHANGES:
        raise ValueError('Invalid saved Channel batch targets.')
    seen = set()
    for target in targets:
        if not isinstance(target, dict) or set(target) != {'id','device','identity','definitions','before','after'}:
            raise ValueError('Invalid saved Channel batch target.')
        if not isinstance(target['device'],str) or not target['device'] or not _id(target['id']) or target['id'] in seen or not _id(target['identity'],64) or not _id(target['definitions'],64):
            raise ValueError('Invalid saved Channel batch identity.')
        seen.add(target['id'])
        for key in ('before', 'after'):
            p = target[key]
            if not isinstance(p,dict) or set(p) != {'primary','limits','revision'} or not _id(p['revision']) or not isinstance(p['primary'], str) or not re.fullmatch(r'[a-z][a-z0-9_]{0,31}',p['primary']) or not isinstance(p['limits'],dict) or len(p['limits'])>32:
                raise ValueError('Invalid saved Channel policy.')
            for channel,rules in p['limits'].items():
                if not re.fullmatch(r'[a-z][a-z0-9_]{0,31}',channel) or not isinstance(rules,dict) or set(rules)-LIMITS or any(not numeric(v) for v in rules.values()):
                    raise ValueError('Invalid saved Channel limits.')
        if target['before']['revision'] == target['after']['revision']:
            raise ValueError('Invalid saved Channel revision transition.')
    return payload


def _append(manager, actor, batch, payload, restored_from=None):
    _validate_payload(payload)
    row = dict(id=batch, restored_from=restored_from, actor=actor,
               saved_at=datetime.now(timezone.utc).isoformat(), payload=_json(payload))
    manager.db.conn.execute('INSERT INTO '+_TABLE+'(id,restored_from,actor,saved_at,payload) VALUES(?,?,?,?,?)', tuple(row.values()))
    manager.db.audit(actor, _ACTION, batch, _detail(row))
    if restored_from:
        manager.db.audit(actor, _LINK, restored_from, batch)


def record_rollout(manager, fresh, revisions, actor):
    """Called by existing rollout within its transaction after revision CAS."""
    targets = []
    for t in fresh['targets']:
        targets.append(dict(id=t['id'], device=t['device'], identity=_identity(t['device'], fresh['sensor_type'], fresh['resource'], t['context']),
                            definitions=_digest(fresh['definitions']),
                            before=_policy(t['primary'],t['limits'],t['revision']),
                            after=_policy(fresh['primary'],fresh['limits'],revisions[t['id']])))
    _append(manager, actor, uuid.uuid4().hex, dict(scope=fresh['revision'], group=fresh['group'], source_id=fresh['source_id'], targets=targets))


def _load(conn, batch):
    if not _id(batch):
        raise ValueError('Invalid Channel batch ID.')
    r = conn.execute('SELECT * FROM '+_TABLE+' WHERE id=?', (batch,)).fetchone()
    if not r:
        raise ValueError('No complete saved Channel batch; legacy audit cannot reconstruct prior settings.')
    row = dict(r)
    audit = conn.execute('SELECT actor,detail FROM audit WHERE action=? AND target=? LIMIT 2', (_ACTION,batch)).fetchall()
    if len(audit) != 1 or (audit[0]['actor'], audit[0]['detail']) != (row['actor'], _detail(row)):
        raise ValueError('Channel batch audit missing or inconsistent.')
    try:
        payload = json.loads(row['payload'])
        if _json(payload) != row['payload']:
            raise ValueError('Noncanonical saved Channel batch.')
        row['payload'] = _validate_payload(payload)
        if row['restored_from'] is not None and not _id(row['restored_from']):
            raise ValueError('Invalid Channel batch lineage.')
    except (ValueError,TypeError,RecursionError) as exc:
        raise ValueError('Invalid saved Channel batch.') from exc
    return row


def _history_item(conn, batch):
    row = _load(conn, batch)
    if row['restored_from']:
        parent = _load(conn, row['restored_from'])
        link = conn.execute('SELECT actor,detail FROM audit WHERE action=? AND target=? LIMIT 2', (_LINK,parent['id'])).fetchall()
        if len(link)!=1 or (link[0]['actor'],link[0]['detail'])!=(row['actor'],row['id']):
            raise ValueError('Channel batch restore link missing or inconsistent.')
        if parent['restored_from'] or any(row['payload'][k] != parent['payload'][k] for k in ('scope','group','source_id')):
            raise ValueError('Invalid Channel batch restore lineage.')
        expected = parent['payload']['targets']
        actual = row['payload']['targets']
        if len(expected) != len(actual):
            raise ValueError('Invalid Channel batch restore lineage.')
        for a,b in zip(expected,actual):
            if any(a[k] != b[k] for k in ('id','device','identity','definitions')) or b['before'] != a['after'] or any(b['after'][k] != a['before'][k] for k in ('primary','limits')):
                raise ValueError('Invalid Channel batch restore lineage.')
    child = conn.execute('SELECT id FROM '+_TABLE+' WHERE restored_from=?', (batch,)).fetchone()
    row['restored_by'] = child['id'] if child else None
    links = conn.execute('SELECT actor,detail FROM audit WHERE action=? AND target=? LIMIT 2', (_LINK,batch)).fetchall()
    if child:
        restored = _load(conn, child['id'])
        if len(links) != 1 or (links[0]['actor'], links[0]['detail']) != (restored['actor'], child['id']):
            raise ValueError('Channel batch restore link missing or inconsistent.')
    elif links:
        raise ValueError('Channel batch restore history missing.')
    return row


def history(manager, actor, batch=None):
    """Latest 50 summaries or explicit historical batch, no target settings read."""
    if not supported(manager.db):
        raise ValueError('Local Channel batch recovery requires SQLite or PostgreSQL.')
    conn = manager.db.conn
    with conn.read_transaction():
        authorize(manager, actor)
        if batch is not None:
            return _history_item(conn, batch)
        ids = conn.execute('SELECT id FROM '+_TABLE+' ORDER BY saved_at DESC,id DESC LIMIT 50').fetchall()
        return [dict(id=r['id'], actor=r['actor'], saved_at=r['saved_at'], restored_from=r['restored_from'], restored_by=r['restored_by'], group=r['payload']['group'], count=len(r['payload']['targets'])) for r in (_history_item(conn,i['id']) for i in ids)]


def _proposal(manager, actor, batch):
    from .monitor_inheritance import _snapshot, _validate, _digest as scope_digest
    from .service_channels import PARENTS, context
    from .monitor import saved_check_targets
    conn = manager.db.conn
    authorize(manager, actor)
    row = _history_item(conn, batch)
    if row['restored_from'] or row['restored_by']:
        raise ValueError('Only an original, not previously restored batch can be restored.')
    payload = row['payload']
    state = _snapshot(manager)
    _validate(state)
    if scope_digest(state) != payload['scope']:
        raise ValueError('Policy hierarchy or inventory changed; batch restore refused.')
    for t in payload['targets']:
        saved = conn.execute('SELECT id,sensor_type,device,resource,definitions,primary_channel,limits_json,revision FROM channel_sensors WHERE id=?', (t['id'],)).fetchone()
        if not saved or saved['sensor_type'] not in PARENTS.values() or saved['device'] in state['remote'] or not state['device_identity'].get(saved['device'],{}).get('enabled'):
            raise ValueError('Original central Sensor no longer available; batch restore refused.')
        kind = next(k for k,v in PARENTS.items() if v == saved['sensor_type'])
        dev = manager.inv.get(saved['device'])
        if not dev or ('http' if kind=='tls' else kind,saved['resource']) not in saved_check_targets(dev):
            raise ValueError('Original Service target no longer configured; batch restore refused.')
        if saved['device'] != t['device'] or _identity(saved['device'],saved['sensor_type'],saved['resource'],context(dev,kind,saved['resource'])) != t['identity']:
            raise ValueError('Sensor binding changed; batch restore refused.')
        definitions = json.loads(saved['definitions'])
        by_id = validate_definitions(definitions)
        if _digest(definitions) != t['definitions']:
            raise ValueError('Channel definitions or units changed; batch restore refused.')
        for p in (t['before'],t['after']):
            if p['primary'] not in by_id:
                raise ValueError('Saved primary Channel invalid; batch restore refused.')
            validate_limits(definitions,p['limits'])
        current = _policy(saved['primary_channel'],validate_limits(definitions,json.loads(saved['limits_json'])),saved['revision'])
        if _json(current) != _json(t['after']):
            raise ValueError('Sensor policy changed; batch restore refused.')
    return dict(batch=batch, actor=actor, payload=payload, receipt=_digest(row))


def preview_restore(manager, actor, batch):
    if not supported(manager.db):
        raise ValueError('Local Channel batch recovery requires SQLite or PostgreSQL.')
    with manager.db.conn.read_transaction():
        return _proposal(manager, actor, batch)


def restore(manager, actor, approved):
    if not supported(manager.db):
        raise ValueError('Local Channel batch recovery requires SQLite or PostgreSQL.')
    conn = manager.db.conn
    with write_transaction(conn):
        fresh = _proposal(manager, actor, approved['batch'])
        if _json(fresh) != _json(approved):
            raise ValueError('Channel batch review changed; preview again.')
        targets = []
        batch = uuid.uuid4().hex
        for t in fresh['payload']['targets']:
            after = _policy(t['before']['primary'], t['before']['limits'], uuid.uuid4().hex)
            cur = conn.execute('UPDATE channel_sensors SET primary_channel=?,limits_json=?,revision=? WHERE id=? AND revision=?', (after['primary'],_json(after['limits']),after['revision'],t['id'],t['after']['revision']))
            if cur.rowcount != 1:
                raise ValueError('Sensor policy changed; batch restore refused.')
            manager.db.audit(actor,'sensor_channel_policy_batch_restore',t['id'],f"batch={batch};before={t['after']['revision']};after={after['revision']}")
            targets.append(dict(id=t['id'], device=t['device'], identity=t['identity'], definitions=t['definitions'], before=t['after'], after=after))
        _append(manager,actor,batch,dict(fresh['payload'],targets=targets),fresh['batch'])
        return len(targets)
