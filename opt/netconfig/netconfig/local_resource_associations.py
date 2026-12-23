"""Administrative associations to exact saved channel policies, never executable bindings."""
from datetime import datetime, timezone
import hashlib
import re

from .local_policy_drafts import Drafts, _decode, _json, _ref, _rev, _TYPES, saved_comparison
from .template_policy_draft import fields, _parse
from .local_storage import copy_rows, is_postgres, pg_initialize, pg_verify, serialize

_KEY = 'local_resource_association_schema'
_ACTION = 'local_resource_association_revision'
_TABLE = 'local_resource_association_revisions'
_DDL = '''CREATE TABLE local_resource_association_revisions (
    pack_name TEXT NOT NULL, pack_revision TEXT NOT NULL, revision INTEGER NOT NULL CHECK(revision>0),
    actor TEXT NOT NULL, saved_at TEXT NOT NULL, action TEXT NOT NULL, capability TEXT NOT NULL,
    draft_revision INTEGER NOT NULL, sensor_id TEXT NOT NULL, sensor_revision TEXT NOT NULL,
    sensor_digest TEXT NOT NULL, PRIMARY KEY(pack_name,pack_revision,revision))'''


def _hash(value):
    return hashlib.sha256(_json(value).encode()).hexdigest()


def _schema(conn):
    if is_postgres(conn):
        return pg_verify(conn, key=_KEY, version='1', tables=(_TABLE,), actions=(_ACTION,), message='Local resource association storage incomplete; verified recovery required.')
    marker=conn.execute('SELECT value FROM storage_meta WHERE key=?',(_KEY,)).fetchone() if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='storage_meta'").fetchone() else None
    objects=conn.execute('SELECT type,sql FROM sqlite_master WHERE name=? COLLATE NOCASE',(_TABLE,)).fetchall()
    retained=conn.execute('SELECT 1 FROM audit WHERE action=? LIMIT 1',(_ACTION,)).fetchone() if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='audit'").fetchone() else None
    if not marker and not objects and not retained:
        return False
    if not marker or marker[0]!='1' or len(objects)!=1 or tuple(objects[0])!=('table',_DDL):
        raise RuntimeError('Local resource association storage incomplete; verified recovery required.')
    return True


def initialize(db):
    if db.dialect == 'postgres':
        return pg_initialize(db, key=_KEY, version='1', tables=(_TABLE,), ddls=(_DDL,), actions=(_ACTION,), message='Local resource association storage incomplete; verified recovery required.')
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
    return bool(_schema(conn) and (conn.execute('SELECT 1 FROM '+_TABLE+' LIMIT 1').fetchone() or conn.execute('SELECT 1 FROM audit WHERE action=? LIMIT 1',(_ACTION,)).fetchone()))


def _identity(name,rev,version):
    return _json([name,rev,version])


def _detail(row):
    return _hash({k:row[k] for k in ('pack_name','pack_revision','revision','actor','saved_at','action','capability','draft_revision','sensor_id','sensor_revision','sensor_digest')})


def _binding(row):
    return {k:row[k] for k in ('capability','draft_revision','sensor_id','sensor_revision','sensor_digest')}


class Associations:
    def __init__(self,db):
        self.drafts=Drafts(db);self.db=db;self.conn=db.conn

    def _state(self,actor,name,rev):
        self.drafts._authorize(actor)
        if not _schema(self.conn):
            raise ValueError('Local resource association storage unavailable.')
        drafts=self.drafts._history(name,rev)
        if not drafts:
            raise ValueError('Save a disabled draft first.')
        pack=drafts[-1]['pack']
        try:
            editable=self.drafts._pack(name,rev)==pack
        except ValueError:
            editable=False
        rows=[dict(r) for r in self.conn.execute('SELECT * FROM '+_TABLE+' WHERE pack_name=? AND pack_revision=? ORDER BY revision',(name,rev))]
        audit={}
        for r in self.conn.execute('SELECT actor,target,detail FROM audit WHERE action=?',(_ACTION,)):
            t=_decode(r['target'])
            if type(t) is not list or len(t)!=3 or type(t[2]) is not int or t[2]<1:
                raise ValueError('Invalid retained association audit.')
            _ref(t[0],t[1])
            if t[:2]==[name,rev]:
                if t[2] in audit:
                    raise ValueError('Duplicate association audit.')
                audit[t[2]]=(r['actor'],r['detail'])
        if len(audit)!=len(rows):
            raise ValueError('Association history or audit incomplete.')
        active={}
        for n,r in enumerate(rows,1):
            if r['revision']!=n or audit.get(n)!=(r['actor'],_detail(r)):
                raise ValueError('Association history or audit mismatch.')
            cap=r['capability'];v=r['draft_revision']
            if (cap not in _TYPES or cap not in pack['selected'] or type(v) is not int or not 1<=v<=len(drafts)
                or not all(type(r[k]) is str and re.fullmatch('[0-9a-f]{32}',r[k]) for k in ('sensor_id','sensor_revision'))
                or type(r['sensor_digest']) is not str or not re.fullmatch('[0-9a-f]{64}',r['sensor_digest'])):
                raise ValueError('Invalid retained resource association.')
            try:
                saved=datetime.fromisoformat(r['saved_at'])
                if saved.utcoffset()!=timezone.utc.utcoffset(saved) or not r['actor']:
                    raise ValueError()
            except (TypeError,ValueError):
                raise ValueError('Invalid association history metadata.') from None
            binding=_binding(r)
            if r['action']=='bind' and active.get(cap)!=binding:
                active[cap]=binding
            elif r['action']=='cancel' and active.get(cap)==binding:
                del active[cap]
            else: raise ValueError('Invalid association lifecycle history.')
        return drafts,editable,rows,active

    def _proposal(self,actor,name,rev,expected,draft_revision,cap,sensor_id):
        drafts,editable,rows,active=self._state(actor,name,rev)
        if not editable:
            raise ValueError('Original saved pack changed; no new association permitted.')
        if _rev(expected)!=len(rows) or _rev(draft_revision)!=len(drafts):
            raise ValueError('Association or draft revision changed. Reopen and review.')
        saved,differences=saved_comparison(self.conn,drafts[-1],cap,sensor_id)
        binding=dict(capability=cap,draft_revision=len(drafts),sensor_id=sensor_id,
                     sensor_revision=saved['revision'],sensor_digest=_hash(saved))
        if active.get(cap)==binding:
            raise ValueError('Association already confirmed for these revisions.')
        # Digest is a staleness check, not an authorization or publication token.
        token=_hash([actor,name,rev,len(rows),drafts[-1]['payload'],binding])
        return binding,token,differences

    def preview(self,actor,name,rev,expected,draft_revision,cap,sensor_id):
        with self.conn.read_transaction():
            return self._proposal(actor,name,rev,expected,draft_revision,cap,sensor_id)

    def _append(self,actor,name,rev,n,action,binding):
        row=dict(pack_name=name,pack_revision=rev,revision=n,actor=actor,
                 saved_at=datetime.now(timezone.utc).isoformat(),action=action,**binding)
        self.conn.execute('INSERT INTO '+_TABLE+'(pack_name,pack_revision,revision,actor,saved_at,action,capability,draft_revision,sensor_id,sensor_revision,sensor_digest) VALUES(?,?,?,?,?,?,?,?,?,?,?)',tuple(row.values()))
        self.db.audit(actor,_ACTION,_identity(name,rev,n),_detail(row))
        return n

    def confirm(self,actor,name,rev,expected,draft_revision,cap,sensor_id,confirmation):
        with self.conn.transaction():
            serialize(self.conn,'local_policy_draft_revisions')  # one lock with draft saves
            binding,token,_=self._proposal(actor,name,rev,expected,draft_revision,cap,sensor_id)
            if type(confirmation) is not str or confirmation!=token:
                raise ValueError('Reviewed association changed. Review again.')
            return self._append(actor,name,rev,_rev(expected)+1,'bind',binding)

    def cancel(self,actor,name,rev,expected,cap):
        with self.conn.transaction():
            serialize(self.conn,'local_policy_draft_revisions')  # one lock with draft saves
            _,_,rows,active=self._state(actor,name,rev)
            if _rev(expected)!=len(rows) or cap not in active:
                raise ValueError('Association changed or unavailable. Reopen and review.')
            return self._append(actor,name,rev,len(rows)+1,'cancel',active[cap])

    def snapshot(self,actor,name,rev):
        with self.conn.read_transaction():
            drafts,editable,rows,active=self._state(actor,name,rev)
            draft=drafts[-1];groups=[];schema={f['key']:f for f in fields(draft['pack'])}
            for cap in draft['pack']['selected']:
                binding=active.get(cap)
                group=dict(capability=cap,binding=binding,fields=[],status='Unbound')
                if cap not in _TYPES:
                    group['status']='Unresolved profile'
                elif binding:
                    if not editable or binding['draft_revision']!=len(drafts):
                        group['status']='Reconfirmation required'
                    else:
                        try:
                            saved,differences=saved_comparison(self.conn,draft,cap,binding['sensor_id'])
                        except ValueError:
                            group['status']='Unavailable or incompatible'
                        else:
                            if saved['revision']!=binding['sensor_revision'] or _hash(saved)!=binding['sensor_digest']:
                                group['status']='Reconfirmation required'
                            else:
                                group['status']='Compared saved settings'
                                for key,value,proposed in differences:
                                    numeric=_parse(proposed,schema[key])
                                    group['fields'].append((key,value,proposed,'Unspecified' if numeric is None else 'Match' if value==numeric else 'Difference'))
                groups.append(group)
            return dict(draft_revision=len(drafts),revision=len(rows),editable=editable,history=rows,groups=groups)
