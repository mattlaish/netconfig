"""NTF-05 local administrative planning only; never a notification policy input.

A bounded SQLite snapshot journal gives atomic revision checks and recovery without
rewriting past administrative attestations. No account/person identity binding.
"""
from __future__ import annotations

import calendar
from datetime import date, datetime, timezone
import json
from pathlib import Path
import re
import sqlite3
import uuid
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .local_storage import copy_rows, is_postgres, pg_initialize, pg_verify, serialize

MAX_REVISIONS = 512
MAX_BYTES = 262144
MAX_PEOPLE = 128
MAX_TEAMS = 32
MAX_SLOTS = 1024
MAX_HOLIDAYS = 366
MAX_EXCHANGES = 128
_TABLE = 'duty_local_revisions'
_KEY = 'duty_local_schema'
_VERSION = '1'
_DDL = '''CREATE TABLE duty_local_revisions (
    revision INTEGER PRIMARY KEY CHECK(revision>0),
    saved_at TEXT NOT NULL, actor TEXT NOT NULL, action TEXT NOT NULL,
    payload TEXT NOT NULL, restored_from INTEGER REFERENCES duty_local_revisions(revision) ON DELETE RESTRICT)'''


_MESSAGE = 'Local duty planning schema incomplete or unsupported; recover before use.'


def supported(db):
    return getattr(db, 'dialect', None) in ('sqlite', 'postgres')


def _audit_actions():
    return tuple('duty_local_' + action for action in ACTIONS)


def _schema(conn):
    if is_postgres(conn):
        return pg_verify(conn, key=_KEY, version=_VERSION, tables=(_TABLE,), actions=_audit_actions(), message=_MESSAGE)
    names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
    mark = conn.execute('SELECT value FROM storage_meta WHERE key=?', (_KEY,)).fetchone() if 'storage_meta' in names else None
    objects = {r[0] for r in conn.execute("SELECT sql FROM sqlite_master WHERE name GLOB 'duty_local_*'").fetchall()}
    if not mark and not objects and _TABLE not in names:
        return False
    if not mark or mark[0] != _VERSION or objects != {_DDL} or _TABLE not in names:
        raise RuntimeError(_MESSAGE)
    return True


def initialize(db):
    if getattr(db, 'dialect', None) == 'postgres':
        return pg_initialize(db, key=_KEY, version=_VERSION, tables=(_TABLE,), ddls=(_DDL,), actions=_audit_actions(), message=_MESSAGE)
    if not supported(db):
        return
    with db.conn.transaction():
        if not _schema(db.conn):
            db.conn.execute(_DDL)
            db.conn.execute('INSERT INTO storage_meta(key,value,updated_ts) VALUES(?,?,?)', (_KEY, _VERSION, datetime.now(timezone.utc).timestamp()))


def contains_local_data(conn):
    return bool(_schema(conn) and conn.execute('SELECT 1 FROM duty_local_revisions LIMIT 1').fetchone())


def migrate(source, target):
    """Copy a verified SQLite journal; the PostgreSQL side is re-verified on use."""
    return copy_rows(source, target, _TABLE) if _schema(source) else 0


def file_contains_local_data(path):
    path = Path(path)
    if not path.exists():
        return False
    try:
        conn = sqlite3.connect(path.resolve().as_uri()+'?mode=ro', uri=True, timeout=2)
        try:
            return contains_local_data(conn)
        finally:
            conn.close()
    except sqlite3.Error as exc:
        raise RuntimeError('Local duty planning storage could not be verified.') from exc


def _id(value):
    if not isinstance(value, str) or not re.fullmatch(r'[0-9a-f]{32}', value):
        raise ValueError('Invalid local identity.')
    return value


def _label(value):
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= 100 or len(value)>100 or any(ord(c)<32 or ord(c)==127 for c in value):
        raise ValueError('Enter a 1–100 character label; do not include credentials or contact details.')
    return value.strip()


def _day(value):
    if not isinstance(value, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', value, flags=re.ASCII):
        raise ValueError('Use a calendar date YYYY-MM-DD.')
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        raise ValueError('Invalid calendar date.') from None
    if not 2000 <= parsed.year <= 2100:
        raise ValueError('Planning dates must be in 2000–2100.')
    return value


def _zone(value):
    if not isinstance(value,str) or len(value)>80 or not re.fullmatch(r'[A-Za-z0-9_+\-/]+',value) or value.startswith('/') or '..' in value.split('/'):
        raise ValueError('Use a valid IANA time zone.')
    # Restrict to named time zones, not filesystem paths or POSIX aliases.
    if value != 'UTC' and '/' not in value:
        raise ValueError('Use UTC or a named IANA time zone.')
    try:
        ZoneInfo(value)
    except (ZoneInfoNotFoundError, ValueError):
        raise ValueError('Unknown IANA time zone.') from None
    return value


def _rev(value):
    if isinstance(value,bool) or not re.fullmatch(r'[0-9]{1,3}',str(value)) or not 0 <= int(value) <= MAX_REVISIONS:
        raise ValueError('Invalid revision.')
    return int(value)


def _now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def _empty():
    return {'timezone':'UTC', 'teams':{}, 'people':{}, 'slots':{}, 'holidays':{}, 'exchanges':{}}


def _slot(team, day):
    return _id(team)+'/'+_day(day)


def _active(items, ident):
    item=items.get(_id(ident))
    if not item or not item['active']:
        raise ValueError('Select an active local record.')
    return item


def _unique_label(items, label, exclude=None):
    label=_label(label)
    if any(k!=exclude and r['label'].casefold()==label.casefold() for k,r in items.items()):
        raise ValueError('Label already exists, including inactive records.')
    return label


def _validate(s):
    """Validate bounded current snapshot, including saved references; no policy calls."""
    if not isinstance(s,dict) or set(s)!=set(_empty()):
        raise ValueError('Invalid saved planning snapshot.')
    _zone(s['timezone'])
    for name, limit in (('teams',MAX_TEAMS),('people',MAX_PEOPLE),('slots',MAX_SLOTS),('holidays',MAX_HOLIDAYS),('exchanges',MAX_EXCHANGES)):
        if not isinstance(s[name],dict) or len(s[name])>limit:
            raise ValueError('Planning capacity exceeded or invalid snapshot; history is not purged.')
    for group, fields in (('teams',{'label','active'}),('people',{'label','active','team'})):
        for k,r in s[group].items():
            _id(k)
            if not isinstance(r,dict) or set(r)!=fields or type(r['active']) is not bool or _unique_label(s[group],r['label'],k)!=r['label']:
                raise ValueError('Invalid local identity record.')
            if group=='people':
                if r['team'] not in s['teams'] or (r['active'] and not s['teams'][r['team']]['active']):
                    raise ValueError('Person requires an existing active team.')
    seen=set()
    for key, person in s['slots'].items():
        team,day=key.split('/',1)
        _slot(team,day); _active(s['teams'],team)
        if _active(s['people'],person)['team']!=team or (person,day) in seen:
            raise ValueError('Assignment conflicts or person is outside the team.')
        seen.add((person,day))
    for day,label in s['holidays'].items():
        _day(day); _label(label)
    locked=set()
    for ident,x in s['exchanges'].items():
        _id(ident)
        if not isinstance(x,dict) or set(x)!={'team','day_a','day_b','person_a','person_b','created','created_by','state','confirm_a','confirm_b','resolved','resolved_by'}:
            raise ValueError('Invalid saved exchange.')
        a,b=_slot(x['team'],x['day_a']),_slot(x['team'],x['day_b'])
        if a==b or x['person_a']==x['person_b'] or x['team'] not in s['teams'] or any(x[k] not in s['people'] for k in ('person_a','person_b')):
            raise ValueError('Invalid exchange references.')
        if x['state'] not in ('Pending','Approved','Rejected','Cancelled'):
            raise ValueError('Invalid exchange state.')
        for key in ('confirm_a','confirm_b'):
            item=x[key]
            if item is not None and (not isinstance(item,dict) or set(item)!={'actor','at'} or not all(isinstance(v,str) and v for v in item.values())):
                raise ValueError('Invalid administrative confirmation.')
        if x['state']=='Pending':
            if locked.intersection((a,b)) or s['slots'].get(a)!=x['person_a'] or s['slots'].get(b)!=x['person_b'] or x['resolved'] is not None or x['resolved_by'] is not None:
                raise ValueError('Pending exchange assignment changed.')
            locked.update((a,b))
        elif not x['resolved'] or not x['resolved_by'] or (x['state']=='Approved' and not (x['confirm_a'] and x['confirm_b'])):
            raise ValueError('Invalid terminal exchange.')
    return s


ACTIONS = {
    'timezone':{'timezone'}, 'team-add':{'label'}, 'team-state':{'team','active'},
    'person-add':{'label','team'}, 'person-state':{'person','active'},
    'assign':{'team','day','person'}, 'unassign':{'team','day'},
    'holiday-set':{'day','label'}, 'holiday-remove':{'day'},
    'exchange-create':{'team','day_a','day_b'}, 'exchange-confirm':{'exchange','side'},
    'exchange-resolve':{'exchange','decision'}, 'restore':{'from_revision'},
}


class LocalDutyPlanning:
    def __init__(self,db):
        if not supported(db):
            raise ValueError('Local duty planning requires SQLite or PostgreSQL.')
        self.db=db; self.conn=db.conn

    def _authorize(self,actor):
        row=self.conn.execute('SELECT role,disabled FROM users WHERE username=?',(actor,)).fetchone()
        if not row or row['disabled'] or row['role']!='admin':
            raise PermissionError('Administrator required.')

    def _decode(self,row):
        if not row:
            return _empty()
        text=row['payload']
        if not isinstance(text,str) or len(text.encode('utf-8'))>MAX_BYTES:
            raise ValueError('Invalid saved planning payload.')
        def unique(pairs):
            obj={}
            for k,v in pairs:
                if k in obj:
                    raise ValueError('Duplicate planning field.')
                obj[k]=v
            return obj
        def invalid_constant(value):
            raise ValueError('Invalid planning constant.')
        try:
            return _validate(json.loads(text,object_pairs_hook=unique,parse_constant=invalid_constant))
        except (KeyError,TypeError,ValueError,AttributeError,OverflowError,RecursionError) as exc:
            raise ValueError('Saved planning data is invalid; recover from verified backup.') from exc

    def _latest(self):
        if not _schema(self.conn):
            raise ValueError('Local duty planning schema unavailable.')
        rows=self.conn.execute('SELECT * FROM duty_local_revisions ORDER BY revision LIMIT ?', (MAX_REVISIONS+1,)).fetchall()
        if len(rows)>MAX_REVISIONS:
            raise ValueError('Saved planning history exceeds capacity.')
        audit_rows=self.conn.execute(
            "SELECT actor,action,target FROM audit WHERE substr(action,1,11)='duty_local_' LIMIT ?", (MAX_REVISIONS+1,)).fetchall()
        audit={(r['actor'],r['action'],r['target']) for r in audit_rows}
        if len(audit_rows)!=len(rows):
            raise ValueError('Saved planning data or history audit is incomplete; recover from verified backup.')
        previous=_empty()
        for expected,row in enumerate(rows,1):
            try:
                action=row['action']; actor=row['actor']; origin=row['restored_from']
                if row['revision']!=expected or action not in ACTIONS or not isinstance(actor,str) or not actor or (actor,'duty_local_'+action,str(expected)) not in audit:
                    raise ValueError('Revision or audit mismatch.')
                stamp=datetime.fromisoformat(row['saved_at'])
                if stamp.tzinfo is None or stamp.utcoffset()!=timezone.utc.utcoffset(stamp):
                    raise ValueError('Invalid revision timestamp.')
                current=self._decode(row)
                if action=='restore':
                    if type(origin) is not int or not 1<=origin<expected-1 or any(x['state']=='Pending' for x in previous['exchanges'].values()):
                        raise ValueError('Invalid restoration origin.')
                    source=self._decode(rows[origin-1])
                    if any(current[k]!=source[k] for k in ('slots','holidays','timezone')) or any(current[k]!=previous[k] for k in ('teams','people','exchanges')):
                        raise ValueError('Invalid restoration projection.')
                elif origin is not None:
                    raise ValueError('Unexpected restoration origin.')
                for group in ('teams','people'):
                    for ident,old in previous[group].items():
                        new=current[group].get(ident)
                        if not new or any(new[k]!=v for k,v in old.items() if k!='active'):
                            raise ValueError('Historical identity changed.')
                for ident,old in previous['exchanges'].items():
                    new=current['exchanges'].get(ident)
                    if not new or (old['state']!='Pending' and old!=new) or any(new[k]!=old[k] for k in ('team','day_a','day_b','person_a','person_b','created','created_by')) or any(old[k] is not None and new[k]!=old[k] for k in ('confirm_a','confirm_b')):
                        raise ValueError('Historical exchange changed.')
                previous=current
            except (ValueError, TypeError, KeyError, OverflowError) as exc:
                raise ValueError('Saved planning data or history is invalid; recover from verified backup.') from exc
        return len(rows),previous

    def snapshot(self,actor,revision=None):
        with self.conn.read_transaction():
            self._authorize(actor)
            current,s=self._latest()
            if revision is not None and _rev(revision)!=current:
                if _rev(revision)==0:
                    s=_empty()
                else:
                    row=self.conn.execute('SELECT * FROM duty_local_revisions WHERE revision=?',(_rev(revision),)).fetchone()
                    if not row:
                        raise ValueError('Revision unavailable.')
                    s=self._decode(row)
            history=[dict(r) for r in self.conn.execute('SELECT revision,saved_at,actor,action,restored_from FROM duty_local_revisions ORDER BY revision DESC LIMIT ?', (MAX_REVISIONS,)).fetchall()]
            return {'revision':current,'view_revision':current if revision is None else _rev(revision),'state':s,'history':history}

    def change(self,actor,revision,action,**fields):
        if action not in ACTIONS or set(fields)!=ACTIONS[action]:
            raise ValueError('Invalid planning action or fields.')
        with self.conn.transaction():
            serialize(self.conn,_TABLE)
            self._authorize(actor)
            current,s=self._latest()
            if current!=_rev(revision):
                raise ValueError('Planning revision changed. Reload before continuing.')
            if current>=MAX_REVISIONS:
                raise ValueError('Planning history capacity reached; no automatic purge.')
            before=json.dumps(s,sort_keys=True,ensure_ascii=False)
            origin=None
            if action=='restore':
                origin=_rev(fields['from_revision'])
                if not 1 <= origin < current or any(x['state']=='Pending' for x in s['exchanges'].values()):
                    raise ValueError('Select a prior revision and resolve pending exchanges first.')
                row=self.conn.execute('SELECT * FROM duty_local_revisions WHERE revision=?',(origin,)).fetchone()
                if origin and not row:
                    raise ValueError('Revision unavailable.')
                old=self._decode(row)
                # Restore planning only, never revert identities or exchange history.
                if s['exchanges'] and old['timezone']!=s['timezone']:
                    raise ValueError('Cannot change the time zone of recorded exchanges.')
                for k in ('slots','holidays','timezone'):
                    s[k]=old[k]
            else:
                self._apply(s,actor,action,fields)
            _validate(s)
            payload=json.dumps(s,sort_keys=True,ensure_ascii=False,separators=(',',':'))
            if json.dumps(s,sort_keys=True,ensure_ascii=False)==before:
                raise ValueError('No planning change.')
            if len(payload.encode('utf-8'))>MAX_BYTES:
                raise ValueError('Planning snapshot capacity reached.')
            self.conn.execute('INSERT INTO duty_local_revisions(revision,saved_at,actor,action,payload,restored_from) VALUES(?,?,?,?,?,?)', (current+1,_now(),actor,action,payload,origin or None))
            self.db.audit(actor,'duty_local_'+action,str(current+1),'Administrative draft only; no notification policy change.')
            return current+1

    def _apply(self,s,actor,action,f):
        if action=='timezone':
            if s['slots'] or s['holidays'] or s['exchanges']:
                raise ValueError('Time zone is fixed once dates or exchanges are recorded.')
            s['timezone']=_zone(f['timezone'])
        elif action=='team-add':
            s['teams'][uuid.uuid4().hex]={'label':_unique_label(s['teams'],f['label']),'active':True}
        elif action=='person-add':
            _active(s['teams'],f['team'])
            s['people'][uuid.uuid4().hex]={'label':_unique_label(s['people'],f['label']),'active':True,'team':f['team']}
        elif action in ('team-state','person-state'):
            kind,key=('teams','team') if action=='team-state' else ('people','person')
            r=s[kind].get(_id(f[key]))
            if not r or f['active'] not in ('yes','no'):
                raise ValueError('Invalid lifecycle action.')
            r['active']=f['active']=='yes'
        elif action in ('assign','unassign'):
            key=_slot(f['team'],f['day']); _active(s['teams'],f['team'])
            if any(x['state']=='Pending' and key in (_slot(x['team'],x['day_a']),_slot(x['team'],x['day_b'])) for x in s['exchanges'].values()):
                raise ValueError('Resolve pending exchange before changing its assignments.')
            if action=='assign':
                _active(s['people'],f['person']); s['slots'][key]=f['person']
            else:
                if key not in s['slots']:
                    raise ValueError('Assignment not found.')
                del s['slots'][key]
        elif action=='holiday-set':
            s['holidays'][_day(f['day'])]=_label(f['label'])
        elif action=='holiday-remove':
            if _day(f['day']) not in s['holidays']:
                raise ValueError('Holiday not found.')
            del s['holidays'][f['day']]
        elif action=='exchange-create':
            a,b=_slot(f['team'],f['day_a']),_slot(f['team'],f['day_b'])
            pa,pb=s['slots'].get(a),s['slots'].get(b)
            if not pa or not pb or pa==pb:
                raise ValueError('Choose two assigned dates with different people in one team.')
            s['exchanges'][uuid.uuid4().hex]={'team':f['team'],'day_a':f['day_a'],'day_b':f['day_b'],'person_a':pa,'person_b':pb,'created':_now(),'created_by':actor,'state':'Pending','confirm_a':None,'confirm_b':None,'resolved':None,'resolved_by':None}
        elif action in ('exchange-confirm','exchange-resolve'):
            x=s['exchanges'].get(_id(f['exchange']))
            if not x or x['state']!='Pending':
                raise ValueError('Pending exchange required.')
            if action=='exchange-confirm':
                if f['side'] not in ('a','b') or x['confirm_'+f['side']] is not None:
                    raise ValueError('Invalid or already recorded administrative confirmation.')
                x['confirm_'+f['side']]={'actor':actor,'at':_now()}
            else:
                decision=f['decision']
                if decision not in ('Approved','Rejected','Cancelled'):
                    raise ValueError('Invalid administrative decision.')
                if decision=='Approved':
                    if not (x['confirm_a'] and x['confirm_b']):
                        raise ValueError('Record both administrative confirmations first.')
                    a,b=_slot(x['team'],x['day_a']),_slot(x['team'],x['day_b'])
                    s['slots'][a],s['slots'][b]=x['person_b'],x['person_a']
                x.update(state=decision,resolved=_now(),resolved_by=actor)


def month_rows(state,month):
    if not isinstance(month,str) or not re.fullmatch(r'[0-9]{4}-[0-9]{2}',month):
        raise ValueError('Choose a calendar month YYYY-MM.')
    _day(month+'-01')
    y,m=map(int,month.split('-'))
    teams=[(k,v) for k,v in state['teams'].items() if v['active']]
    rows=[]
    for d in range(1,calendar.monthrange(y,m)[1]+1):
        day=f'{month}-{d:02d}'
        for tid,t in sorted(teams,key=lambda kv:kv[1]['label'].casefold()):
            pid=state['slots'].get(_slot(tid,day))
            rows.append({'day':day,'team':t['label'],'team_id':tid,'person':state['people'][pid]['label'] if pid else 'Unassigned','person_id':pid,'holiday':state['holidays'].get(day,''),'status':'Assigned draft' if pid else 'Unassigned'})
    return rows
