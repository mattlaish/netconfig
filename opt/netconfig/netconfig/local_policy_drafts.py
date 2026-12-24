"""Non-executable proposal journal (SQLite or PostgreSQL); never a configuration source."""
from datetime import datetime, timezone
import hashlib
import json
import re

from .template_catalog import saved_selection
from .template_policy_draft import fields, review, _specs
from .sensor_channels import validate_limits
from .local_storage import copy_rows, is_postgres, pg_initialize, pg_verify, serialize, supported

_KEY = 'local_policy_draft_schema'
_DDL = '''CREATE TABLE local_policy_draft_revisions (
    pack_name TEXT NOT NULL, pack_revision TEXT NOT NULL, revision INTEGER NOT NULL CHECK(revision>0),
    actor TEXT NOT NULL, saved_at TEXT NOT NULL, restored_from INTEGER,
    payload TEXT NOT NULL, PRIMARY KEY(pack_name,pack_revision,revision))'''
_TABLE = 'local_policy_draft_revisions'
_ACTION = 'local_policy_draft_revision'
_TYPES = {'cpu':'snmp.host.cpu', 'memory':'snmp.host.memory', 'disk':'snmp.host.disk',
          'interfaces':'interface.status', 'interface_alerts':'interface.status',
          'service':'service.port_state', 'http':'application.http_status',
          'tls':'application.tls_valid', 'ping':'network.ping'}


def _json(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False)


def _decode(text):
    def unique(pairs):
        result = {}
        for k,v in pairs:
            if k in result:
                raise ValueError('Duplicate saved draft field.')
            result[k] = v
        return result
    def invalid(_):
        raise ValueError('Invalid saved draft constant.')
    if not isinstance(text,str) or len(text.encode('utf-8')) > 65536:
        raise ValueError('Invalid saved draft payload.')
    try:
        return json.loads(text,object_pairs_hook=unique,parse_constant=invalid)
    except (ValueError,RecursionError,TypeError) as exc:
        raise ValueError('Invalid saved draft payload.') from exc


def _schema(conn):
    if is_postgres(conn):
        return pg_verify(conn, key=_KEY, version='1', tables=(_TABLE,), actions=(_ACTION,), message='Local policy draft storage incomplete; verified recovery required.')
    marker = conn.execute('SELECT value FROM storage_meta WHERE key=?',(_KEY,)).fetchone() if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='storage_meta'").fetchone() else None
    objects = conn.execute("SELECT type,sql FROM sqlite_master WHERE name='local_policy_draft_revisions' COLLATE NOCASE").fetchall()
    retained = conn.execute('SELECT 1 FROM audit WHERE action=? LIMIT 1',(_ACTION,)).fetchone() if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='audit'").fetchone() else None
    if not marker and not objects and not retained:
        return False
    if not marker or marker[0] != '1' or len(objects)!=1 or tuple(objects[0])!=('table',_DDL):
        raise RuntimeError('Local policy draft storage incomplete; verified recovery required.')
    return True


def initialize(db):
    if db.dialect == 'postgres':
        return pg_initialize(db, key=_KEY, version='1', tables=(_TABLE,), ddls=(_DDL,), actions=(_ACTION,), message='Local policy draft storage incomplete; verified recovery required.')
    if db.dialect != 'sqlite':
        return
    with db.conn.transaction():
        if not _schema(db.conn):
            db.conn.execute(_DDL)
            db.conn.execute('INSERT INTO storage_meta(key,value,updated_ts) VALUES(?,?,?)',(_KEY,'1',datetime.now(timezone.utc).timestamp()))


def migrate(source, target):
    """Copy a verified SQLite journal; the PostgreSQL side is re-verified on use."""
    return copy_rows(source, target, _TABLE) if _schema(source) else 0


def contains_local_data(conn):
    return bool(_schema(conn) and (conn.execute('SELECT 1 FROM local_policy_draft_revisions LIMIT 1').fetchone() or conn.execute('SELECT 1 FROM audit WHERE action=? LIMIT 1',(_ACTION,)).fetchone()))


def _ref(name, pack_revision):
    if type(name) is not str or not name or len(name)>100 or any(ord(c)<32 for c in name) or type(pack_revision) is not str or not re.fullmatch('[0-9a-f]{32}',pack_revision):
        raise ValueError('Invalid saved pack reference.')


def _rev(value):
    if type(value) is not str or not re.fullmatch('0|[1-9][0-9]{0,14}',value):
        raise ValueError('Invalid draft revision.')
    return int(value)


def _identity(name,pack_revision,revision):
    return _json([name,pack_revision,revision])


def _detail(row):
    return hashlib.sha256(_json([row[k] for k in ('pack_name','pack_revision','revision','actor','saved_at','restored_from','payload')]).encode()).hexdigest()


def _payload(pack,values):
    pack=saved_selection(pack)
    review(pack,values)
    return _json({'pack':pack,'proposal':values})


class Drafts:
    def __init__(self,db):
        if not supported(db):
            raise ValueError('Local policy drafts require SQLite or PostgreSQL.')
        self.db=db;self.conn=db.conn

    def _authorize(self,actor):
        row=self.conn.execute('SELECT role,disabled FROM users WHERE username=?',(actor,)).fetchone()
        if not row or row['disabled'] or row['role']!='admin':
            raise PermissionError('Administrator required.')
        if not _schema(self.conn):
            raise ValueError('Local policy draft storage unavailable.')

    def _pack(self,name,pack_revision):
        from .device_templates import decode_saved_template,validated_review_pack
        row=self.conn.execute('SELECT data FROM device_setup_templates WHERE name=? AND revision=?',(name,pack_revision)).fetchone()
        if not row:
            raise ValueError('Original saved pack no longer available; history is read-only.')
        pack=validated_review_pack(decode_saved_template(row['data']))
        if pack is None:
            raise ValueError('Choose a valid saved review pack.')
        return pack

    def _history(self,name,pack_revision):
        _ref(name,pack_revision)
        rows=[dict(r) for r in self.conn.execute('SELECT * FROM local_policy_draft_revisions WHERE pack_name=? AND pack_revision=? ORDER BY revision',(name,pack_revision))]
        # Compare exact per-series audit identities, including missing rows; no silent repair.
        audit={}
        for r in self.conn.execute('SELECT actor,target,detail FROM audit WHERE action=?',(_ACTION,)):
            try:
                target=_decode(r['target'])
                if type(target) is not list or len(target)!=3 or type(target[2]) is not int or target[2]<1:
                    raise ValueError('Invalid draft audit identity.')
                _ref(target[0],target[1])
            except (ValueError,TypeError):
                raise ValueError('Invalid retained draft audit; verified recovery required.') from None
            if target[:2]==[name,pack_revision]:
                if target[2] in audit:
                    raise ValueError('Duplicate draft audit.')
                audit[target[2]]=(r['actor'],r['detail'])
        if len(audit)!=len(rows):
            raise ValueError('Draft history or audit incomplete; verified recovery required.')
        pack=None
        for i,row in enumerate(rows,1):
            if row['revision']!=i or audit.get(i)!=(row['actor'],_detail(row)):
                raise ValueError('Draft history or audit mismatch.')
            payload=_decode(row['payload'])
            if type(payload) is not dict or set(payload)!={'pack','proposal'} or _payload(payload['pack'],payload['proposal'])!=row['payload']:
                raise ValueError('Invalid saved draft payload.')
            if pack is not None and payload['pack']!=pack:
                raise ValueError('Saved pack history mismatch.')
            pack=payload['pack']
            origin=row['restored_from']
            if origin is not None and (type(origin) is not int or not 1<=origin<i or row['payload']!=rows[origin-1]['payload']):
                raise ValueError('Invalid draft recovery history.')
            row['proposal']=payload['proposal'];row['pack']=pack
        return rows

    def series(self,actor):
        with self.conn.read_transaction():
            self._authorize(actor)
            # Include retained audit identities even if a whole series was lost.
            refs={(r['pack_name'],r['pack_revision']) for r in self.conn.execute('SELECT DISTINCT pack_name,pack_revision FROM local_policy_draft_revisions')}
            for r in self.conn.execute('SELECT target FROM audit WHERE action=?',(_ACTION,)):
                t=_decode(r['target'])
                if type(t) is not list or len(t)!=3:
                    raise ValueError('Invalid retained draft audit.')
                _ref(t[0],t[1]);refs.add(tuple(t[:2]))
            return sorted(refs)

    def snapshot(self,actor,name,pack_revision):
        with self.conn.read_transaction():
            self._authorize(actor)
            rows=self._history(name,pack_revision)
            try:
                pack=self._pack(name,pack_revision)
                editable=not rows or rows[-1]['pack']==pack
            except ValueError:
                if not rows:
                    raise
                pack=rows[-1]['pack'];editable=False
            return {'pack':pack,'history':rows,'editable':editable}

    def save(self,actor,name,pack_revision,expected,values=None,restore=None):
        with self.conn.transaction():
            serialize(self.conn,_TABLE)
            self._authorize(actor)
            rows=self._history(name,pack_revision)
            if _rev(expected)!=len(rows):
                raise ValueError('Draft revision changed. Reopen before saving.')
            pack=self._pack(name,pack_revision)
            if rows and rows[-1]['pack']!=pack:
                raise ValueError('Original saved pack changed.')
            if restore is not None:
                origin=_rev(restore)
                if values is not None or not 1<=origin<len(rows):
                    raise ValueError('Choose an earlier revision for recovery.')
                values=rows[origin-1]['proposal']
            else:
                origin=None
            payload=_payload(pack,values)
            if rows and rows[-1]['payload']==payload:
                raise ValueError('No draft change.')
            row=dict(pack_name=name,pack_revision=pack_revision,revision=len(rows)+1,actor=actor,
                     saved_at=datetime.now(timezone.utc).isoformat(),restored_from=origin,payload=payload)
            self.conn.execute('INSERT INTO local_policy_draft_revisions(pack_name,pack_revision,revision,actor,saved_at,restored_from,payload) VALUES(?,?,?,?,?,?,?)',tuple(row.values()))
            self.db.audit(actor,_ACTION,_identity(name,pack_revision,row['revision']),_detail(row))
            confirmed = self._history(name,pack_revision)
            if (len(confirmed) != row['revision'] or confirmed[:-1] != rows
                    or any(confirmed[-1][key] != value for key, value in row.items())):
                raise ValueError('Draft revision publication not confirmed; rolled back.')
            return row['revision']

    def compare(self,actor,name,pack_revision,revision,capability,sensor_id):
        with self.conn.read_transaction():
            self._authorize(actor)
            history=self._history(name,pack_revision);v=_rev(revision)
            if not 1<=v<=len(history):
                raise ValueError('Draft revision unavailable.')
            saved,differences=saved_comparison(self.conn,history[v-1],capability,sensor_id)
            return saved['revision'],differences


def saved_comparison(conn,row,capability,sensor_id):
    """Caller owns the transaction. Read only the existing policy projection."""
    if type(sensor_id) is not str or not re.fullmatch('[0-9a-f]{32}',sensor_id):
        raise ValueError('Enter an exact saved channel sensor ID.')
    pack=row['pack']
    if capability not in pack['selected'] or capability not in _TYPES:
        raise ValueError('Select a comparable capability.')
    saved=conn.execute('SELECT sensor_type,revision,definitions,limits_json FROM channel_sensors WHERE id=?',(sensor_id,)).fetchone()
    definitions,_=_specs(capability)
    if (not saved or saved['sensor_type']!=_TYPES[capability]
            or type(saved['revision']) is not str or not re.fullmatch('[0-9a-f]{32}',saved['revision'])
            or _json(_decode(saved['definitions']))!=_json(definitions)):
        raise ValueError('Saved channel type or definition is not an exact match.')
    limits=_decode(saved['limits_json']);validate_limits(definitions,limits)
    result=[]
    for f in fields(pack):
        if f['capability']!=capability:
            continue
        val=limits.get(f['channel'],{}).get(f['rule'])
        result.append((f['key'],val,row['proposal'][f['key']]))
    return dict(saved),result
