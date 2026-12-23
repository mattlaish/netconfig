"""INV-04 local administrative registry. No device/network or address assignment authority.

Bounded namespace on SQLite or PostgreSQL; no inference from discovery, silence or expiry.
All mutations and their existing core audit records share one transaction.
"""
from __future__ import annotations

import ipaddress
import math
import re
import sqlite3
from pathlib import Path
import time
import uuid

from .local_storage import (DB_ERRORS, copy_rows, is_postgres, marker, pg_initialize, pg_verify,
                            retained_audit, serialize, supported)

MAX_SUBNETS = 128
MAX_RECORDS = 2048  # includes history; no automatic purge
PAGE_SIZE = 50
MAX_LIFETIME = 365 * 86400
_SCHEMA_KEY = 'ipam_local_schema'
_SCHEMA_VERSION = '1'
_TABLES = ('ipam_local_subnets', 'ipam_local_records')
_DDL = (
    '''CREATE TABLE ipam_local_subnets (
        id TEXT PRIMARY KEY, cidr TEXT NOT NULL UNIQUE, label TEXT NOT NULL,
        created REAL NOT NULL, actor TEXT NOT NULL, revision TEXT NOT NULL,
        archived REAL)''',
    '''CREATE TABLE ipam_local_records (
        id TEXT PRIMARY KEY, subnet_id TEXT NOT NULL REFERENCES ipam_local_subnets(id) ON DELETE RESTRICT,
        address TEXT NOT NULL, kind TEXT NOT NULL CHECK(kind IN ('reservation','reported_use')),
        label TEXT NOT NULL, created REAL NOT NULL, expires REAL NOT NULL CHECK(expires>created),
        actor TEXT NOT NULL, revision TEXT NOT NULL, cancelled REAL, cancelled_by TEXT,
        restored_from TEXT REFERENCES ipam_local_records(id) ON DELETE RESTRICT)''',
    '''CREATE UNIQUE INDEX ipam_local_one_current ON ipam_local_records(subnet_id,address) WHERE cancelled IS NULL''',
    '''CREATE INDEX ipam_local_records_page ON ipam_local_records(subnet_id,created,id)''',
    '''CREATE UNIQUE INDEX ipam_local_restore_once ON ipam_local_records(restored_from) WHERE restored_from IS NOT NULL''',
)


_ACTIONS = ('ipam_local_subnet_create', 'ipam_local_subnet_archive', 'ipam_local_subnet_restore',
            'ipam_local_record_create', 'ipam_local_record_restore', 'ipam_local_record_cancel')
_MESSAGE = 'Local IPAM storage contract missing or changed; recover the database before use.'


def initialize(db):
    """Additive bootstrap at database open, never create tables from GET or POST."""
    if getattr(db, 'dialect', None) == 'postgres':
        return pg_initialize(db, key=_SCHEMA_KEY, version=_SCHEMA_VERSION, tables=_TABLES, ddls=_DDL,
                             actions=_ACTIONS, message=_MESSAGE)
    if getattr(db, 'dialect', None) != 'sqlite':
        return
    conn = db.conn
    with conn.transaction():
        mark = conn.execute('SELECT value FROM storage_meta WHERE key=?', (_SCHEMA_KEY,)).fetchone()
        present = {r['name'] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name IN (?,?)", _TABLES).fetchall()}
        if mark is None and not present:
            if _retained_audit(conn):
                raise RuntimeError('Retained local IPAM audit without registry; verified recovery required.')
            for statement in _DDL:
                conn.execute(statement)
            conn.execute('INSERT INTO storage_meta(key,value,updated_ts) VALUES(?,?,?)', (_SCHEMA_KEY, _SCHEMA_VERSION, time.time()))
        elif mark is None or mark['value'] != _SCHEMA_VERSION or present != set(_TABLES):
            raise RuntimeError('Incomplete or unsupported local IPAM schema; recover the database before use')
        # Refuse partial or altered schema instead of silently repairing it.
        stored = {r['sql'] for r in conn.execute("SELECT sql FROM sqlite_master WHERE name GLOB 'ipam_local_*'").fetchall()}
        if stored != set(_DDL):
            raise RuntimeError('Local IPAM schema contract missing or changed')


def _retained_audit(conn):
    return retained_audit(conn, _ACTIONS)


def contains_local_data(conn):
    """Verify the registry contract; True when registry rows or its audit exist."""
    if is_postgres(conn):
        if not pg_verify(conn, key=_SCHEMA_KEY, version=_SCHEMA_VERSION, tables=_TABLES, actions=_ACTIONS, message=_MESSAGE):
            return False
        return any(conn.execute('SELECT 1 AS present FROM '+table+' LIMIT 1').fetchone() for table in _TABLES) or _retained_audit(conn)
    names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
    present = names.intersection(_TABLES)
    if not present:
        if 'storage_meta' in names and conn.execute('SELECT 1 FROM storage_meta WHERE key=?',(_SCHEMA_KEY,)).fetchone():
            raise RuntimeError('Incomplete local IPAM data; recover before changing backend.')
        if _retained_audit(conn):
            raise RuntimeError('Retained local IPAM audit without registry; verified recovery required.')
        return False
    if present != set(_TABLES) or 'storage_meta' not in names:
        raise RuntimeError('Incomplete local IPAM data; recover before changing backend.')
    marker = conn.execute('SELECT value FROM storage_meta WHERE key=?',(_SCHEMA_KEY,)).fetchone()
    stored = {r[0] for r in conn.execute("SELECT sql FROM sqlite_master WHERE name GLOB 'ipam_local_*'").fetchall()}
    if not marker or marker[0] != _SCHEMA_VERSION or stored != set(_DDL):
        raise RuntimeError('Local IPAM storage contract missing or changed; recover before changing backend.')
    return any(conn.execute('SELECT 1 FROM '+table+' LIMIT 1').fetchone() for table in _TABLES) or _retained_audit(conn)


def migrate(source, target):
    """Copy a verified SQLite registry (subnets before records) into PostgreSQL."""
    if not contains_local_data(source):
        return {table: 0 for table in _TABLES}
    return {table: copy_rows(source, target, table) for table in _TABLES}


def file_contains_local_data(path):
    path = Path(path)
    if not path.exists():
        return False
    # Never create or write a source database while checking portability.
    try:
        conn = sqlite3.connect(path.resolve().as_uri()+'?mode=ro', uri=True, timeout=2)
        try:
            conn.execute('BEGIN')
            return contains_local_data(conn)
        finally:
            conn.close()
    except sqlite3.Error as exc:
        raise RuntimeError('Local IPAM storage could not be verified.') from exc


def _id(value):
    if not isinstance(value, str) or not re.fullmatch(r'[0-9a-f]{32}', value):
        raise ValueError('Invalid record identity.')
    return value


def _label(value):
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= 100 or len(value) > 100 or any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise ValueError('Enter a label of 1–100 printable characters; do not include secrets.')
    return value.strip()


def _network(value):
    if not isinstance(value, str) or len(value) > 80 or '%' in value or '/' not in value or not re.fullmatch(r'[0-9]{1,3}', value.rsplit('/',1)[1]):
        raise ValueError('Enter a canonical IPv4 or IPv6 CIDR with a prefix length.')
    try:
        net = ipaddress.ip_network(value, strict=True)
    except ValueError:
        raise ValueError('Invalid CIDR or host bits set.') from None
    if net.version == 6 and net.overlaps(ipaddress.ip_network('::ffff:0:0/96')):
        raise ValueError('IPv4-mapped IPv6 ranges are not supported.')
    # Very broad ranges are not useful in this bounded local registry.
    if net.prefixlen < (8 if net.version == 4 else 32):
        raise ValueError('Use IPv4 prefixes /8 or longer, IPv6 /32 or longer.')
    return net


def _address(value, net):
    if not isinstance(value, str) or len(value) > 64 or '%' in value:
        raise ValueError('Invalid IP address.')
    try:
        addr = ipaddress.ip_address(value)
    except ValueError:
        raise ValueError('Invalid IP address.') from None
    if addr.version != net.version or addr not in net:
        raise ValueError('Address is outside the selected subnet.')
    if addr.is_multicast or addr.is_unspecified or (addr.version == 4 and net.prefixlen <= 30 and addr in (net.network_address, net.broadcast_address)):
        raise ValueError('Address is not an eligible unicast host record.')
    return str(addr)


def _expiry(days, now):
    # Explicit finite TTL; no client-provided clock, no automatic release.
    if isinstance(days, bool) or not re.fullmatch(r'[0-9]{1,3}', str(days)) or not 1 <= int(days) <= 365:
        raise ValueError('Choose an expiry of 1–365 days from now.')
    end = now + int(days)*86400
    if not math.isfinite(end):
        raise ValueError('Invalid expiry.')
    return end


def _saved_time(value):
    if type(value) not in (float, int) or not math.isfinite(value) or not 0 <= value < 253402300799:
        raise ValueError('Invalid saved timestamp.')
    return value


def validate_saved_registry(conn):
    """Validate the bounded registry inside the caller's consistent transaction."""
    try:
        contains_local_data(conn)
        if marker(conn, _SCHEMA_KEY) != _SCHEMA_VERSION:
            raise ValueError('Schema unavailable.')
        subnets = [dict(r) for r in conn.execute('SELECT * FROM ipam_local_subnets LIMIT ?', (MAX_SUBNETS+1,)).fetchall()]
        records = [dict(r) for r in conn.execute('SELECT * FROM ipam_local_records LIMIT ?', (MAX_RECORDS+1,)).fetchall()]
        if len(subnets)>MAX_SUBNETS or len(records)>MAX_RECORDS:
            raise ValueError('Registry capacity exceeded.')
        networks = {}
        sub_by_id = {r['id']:r for r in subnets}
        rec_by_id = {r['id']:r for r in records}
        current = set(); restored = set()
        # Retained audit corroborates operations; it is not an independent signature.
        audit_rows=conn.execute(
            "SELECT actor,action,target,detail FROM audit WHERE action IN ('ipam_local_subnet_create','ipam_local_record_create','ipam_local_record_restore','ipam_local_record_cancel') LIMIT ?", (MAX_SUBNETS+2*MAX_RECORDS+1,)).fetchall()
        audit = {(r['actor'],r['action'],r['target'],r['detail']) for r in audit_rows}
        expected_audit=set()
        for row in subnets:
            sid = _id(row['id']); _id(row['revision']); _saved_time(row['created'])
            net = _network(row['cidr'])
            if str(net)!=row['cidr'] or _label(row['label'])!=row['label'] or not isinstance(row['actor'],str) or not row['actor']:
                raise ValueError('Invalid saved subnet.')
            if row['archived'] is not None:
                _saved_time(row['archived'])
            if any(net.version==other.version and net.overlaps(other) for other in networks.values()):
                raise ValueError('Overlapping saved subnet.')
            expected_audit.add((row['actor'],'ipam_local_subnet_create',sid,row['cidr']))
            if (row['actor'],'ipam_local_subnet_create',sid,row['cidr']) not in audit:
                raise ValueError('Subnet creation audit unavailable.')
            networks[sid]=net
        lifecycle = conn.execute("SELECT a.target,a.action,a.detail FROM audit a JOIN (SELECT target,MAX(id) AS last_id FROM audit WHERE action IN ('ipam_local_subnet_archive','ipam_local_subnet_restore') GROUP BY target) last ON a.id=last.last_id LIMIT ?",(MAX_SUBNETS+1,)).fetchall()
        last_by_id={r['target']:r for r in lifecycle}
        if any(r['target'] not in sub_by_id or r['detail']!=sub_by_id[r['target']]['cidr'] for r in lifecycle):
            raise ValueError('Invalid subnet lifecycle audit.')
        for sid,row in sub_by_id.items():
            last=last_by_id.get(sid)
            if (row['archived'] is not None) != bool(last and last['action']=='ipam_local_subnet_archive'):
                raise ValueError('Subnet lifecycle audit mismatch.')
        for row in records:
            rid=_id(row['id']); _id(row['revision']); sid=_id(row['subnet_id'])
            created=_saved_time(row['created']); expires=_saved_time(row['expires'])
            if sid not in networks or _address(row['address'],networks[sid])!=row['address'] or row['kind'] not in ('reservation','reported_use') or _label(row['label'])!=row['label'] or not isinstance(row['actor'],str) or not row['actor'] or not 86399.999999<=expires-created<=MAX_LIFETIME+0.000001:
                raise ValueError('Invalid saved address record.')
            key=(sid,row['address'])
            if row['cancelled'] is None:
                if row['cancelled_by'] is not None or sub_by_id[sid]['archived'] is not None or key in current:
                    raise ValueError('Invalid current address record.')
                current.add(key)
            else:
                _saved_time(row['cancelled'])
                if not isinstance(row['cancelled_by'],str) or not row['cancelled_by'] or (row['cancelled_by'],'ipam_local_record_cancel',rid,row['address']) not in audit:
                    raise ValueError('Cancellation audit unavailable.')
                expected_audit.add((row['cancelled_by'],'ipam_local_record_cancel',rid,row['address']))
            origin=row['restored_from']
            action='ipam_local_record_restore' if origin is not None else 'ipam_local_record_create'
            detail=f'{sid} {row["address"]} {row["kind"]}' + (f' from {origin}' if origin is not None else '')
            expected_audit.add((row['actor'],action,rid,detail))
            if (row['actor'],action,rid,detail) not in audit:
                raise ValueError('Address creation audit unavailable.')
            if origin is not None:
                _id(origin); old=rec_by_id.get(origin)
                if not old or origin==rid or origin in restored or old['cancelled'] is None or any(row[k]!=old[k] for k in ('subnet_id','address','kind','label')):
                    raise ValueError('Invalid recovery lineage.')
                restored.add(origin)
        if len(audit_rows)!=len(expected_audit) or audit!=expected_audit:
            raise ValueError('Registry audit and records differ.')
        checked=set()
        for rid in rec_by_id:
            chain=set(); node=rid
            while node is not None and node not in checked:
                if node in chain:
                    raise ValueError('Cyclic recovery lineage.')
                chain.add(node); node=rec_by_id[node]['restored_from']
            checked.update(chain)
    except (ValueError, RuntimeError, *DB_ERRORS, KeyError, TypeError, OverflowError) as exc:
        raise ValueError('Local IPAM data integrity unavailable; recover from verified backup.') from exc


def record_state(row, now):
    if row['cancelled'] is not None:
        return 'Cancelled'
    if row['expires'] <= now:
        return 'Reservation expired' if row['kind'] == 'reservation' else 'Use record expired'
    return 'Reserved' if row['kind'] == 'reservation' else 'Recorded use (administrative)'


class LocalIPAM:
    def __init__(self, db):
        self.db = db
        self.conn = db.conn
        if not supported(db):
            raise ValueError('Local IPAM is unavailable on this storage backend.')

    def _authorize(self, actor):
        # No independent role or credential authority. Only existing current admin.
        row = self.conn.execute('SELECT role,disabled FROM users WHERE username=?', (actor,)).fetchone()
        if not row or row['disabled'] or row['role'] != 'admin':
            raise PermissionError('Administrator required.')

    def _subnet(self, sid):
        row = self.conn.execute('SELECT * FROM ipam_local_subnets WHERE id=?', (_id(sid),)).fetchone()
        if not row:
            raise ValueError('Subnet no longer exists.')
        return dict(row)

    def _record(self, rid):
        row = self.conn.execute('SELECT * FROM ipam_local_records WHERE id=?', (_id(rid),)).fetchone()
        if not row:
            raise ValueError('Record no longer exists.')
        return dict(row)

    def _current(self, row, revision):
        if row['revision'] != _id(revision):
            raise ValueError('Record changed. Reload before continuing.')

    def _audit(self, actor, action, target, detail):
        # Audit is part of this existing write transaction, not a second commit.
        before = self.conn.execute('SELECT COALESCE(MAX(id),0) AS n FROM audit').fetchone()['n']
        action = 'ipam_local_'+action
        self.db.audit(actor, action, target, detail)
        received = self.conn.execute('SELECT actor,action,target,detail FROM audit WHERE id>? ORDER BY id LIMIT 2', (before,)).fetchall()
        if [(r['actor'],r['action'],r['target'],r['detail']) for r in received] != [(actor,action,target,detail)]:
            raise ValueError('Local IPAM audit publication not confirmed; rolled back.')

    def snapshot(self, actor, subnet_id='', page=1, address=''):
        if type(page) is not int or not 1 <= page <= MAX_RECORDS//PAGE_SIZE+1:
            raise ValueError('Invalid page.')
        with self.conn.read_transaction():
            self._authorize(actor)
            validate_saved_registry(self.conn)
            subnets = [dict(r) for r in self.conn.execute('SELECT * FROM ipam_local_subnets ORDER BY cidr LIMIT ?', (MAX_SUBNETS+1,)).fetchall()]
            if len(subnets)>MAX_SUBNETS:
                raise ValueError('Subnet capacity exceeded.')
            selected = self._subnet(subnet_id) if subnet_id else None
            records = []
            current = None
            if address and not selected:
                raise ValueError('Select a subnet first.')
            if selected:
                if address:
                    address = _address(address, ipaddress.ip_network(selected['cidr']))
                    params = (selected['id'],address)
                    query = 'SELECT * FROM ipam_local_records WHERE subnet_id=? AND address=?'
                    current = self.conn.execute(query+' AND cancelled IS NULL',params).fetchone()
                else:
                    query = 'SELECT * FROM ipam_local_records WHERE subnet_id=?'
                    params = (selected['id'],)
                records = [dict(r) for r in self.conn.execute(query+' ORDER BY created DESC,id DESC LIMIT ? OFFSET ?', (*params,PAGE_SIZE+1,(page-1)*PAGE_SIZE)).fetchall()]
            now = time.time()
            return {'subnets':subnets,'selected':selected,'records':records[:PAGE_SIZE], 'has_more':len(records)>PAGE_SIZE,'now':now,'address':address, 'current':dict(current) if current else None}

    def offline_review(self, actor, subnet_id, revision, text, captured, source):
        """One consistent read, only the selected subnet and supplied addresses."""
        from .ipam_offline_review import parse_review, compare_rows
        with self.conn.read_transaction():
            self._authorize(actor)
            validate_saved_registry(self.conn)
            subnet = self._subnet(subnet_id)
            self._current(subnet, revision)
            if subnet['archived'] is not None:
                raise ValueError('Archived subnet cannot be reviewed.')
            now = time.time()
            rows = parse_review(text, captured, source, now)
            net = ipaddress.ip_network(subnet['cidr'])
            for _, address, _ in rows:
                _address(address, net)
            addresses = sorted({address for _, address, _ in rows})
            current, history = {}, set()
            for address in addresses:
                for row in self.conn.execute('SELECT * FROM ipam_local_records WHERE subnet_id=? AND address=?', (subnet_id, address)).fetchall():
                    if row['cancelled'] is None:
                        current[address] = dict(row)
                    else:
                        history.add(address)
            return {'subnet': subnet['cidr'], 'source': source, 'captured': captured,
                    'rows': compare_rows(rows, current, history, lambda row: record_state(row, now))}

    def asset_review(self, actor, subnet_id, revision, address):
        from .ipam_asset_review import snapshot
        with self.conn.read_transaction():
            return snapshot(self, actor, subnet_id, revision, address)

    def save_asset_review(self, actor, subnet_id, revision, address, token, decision, reason):
        from .ipam_asset_review import save
        return save(self, actor, subnet_id, revision, address, token, decision, reason)

    def add_subnet(self, actor, cidr, label):
        net, label = _network(cidr), _label(label)
        with self.conn.transaction():
            serialize(self.conn, 'ipam_local')
            self._authorize(actor)
            validate_saved_registry(self.conn)
            rows = self.conn.execute('SELECT cidr FROM ipam_local_subnets LIMIT ?', (MAX_SUBNETS+1,)).fetchall()
            if len(rows)>=MAX_SUBNETS:
                raise ValueError('Subnet capacity reached; history is not purged.')
            for row in rows:
                other = ipaddress.ip_network(row['cidr'])
                if net.version==other.version and net.overlaps(other):
                    raise ValueError('Subnet overlaps an existing or archived local subnet.')
            sid, rev, now = uuid.uuid4().hex, uuid.uuid4().hex, time.time()
            result = self.conn.execute('INSERT INTO ipam_local_subnets(id,cidr,label,created,actor,revision) VALUES(?,?,?,?,?,?)',(sid,str(net),label,now,actor,rev))
            if result.rowcount != 1:
                raise ValueError('Subnet publication not confirmed.')
            self._audit(actor,'subnet_create',sid,str(net))
            validate_saved_registry(self.conn)
            return sid

    def subnet_lifecycle(self, actor, sid, revision, archive):
        with self.conn.transaction():
            serialize(self.conn, 'ipam_local')
            self._authorize(actor)
            validate_saved_registry(self.conn)
            row=self._subnet(sid); self._current(row,revision)
            if archive != (row['archived'] is None):
                raise ValueError('Subnet already has that state.')
            if archive and self.conn.execute('SELECT 1 FROM ipam_local_records WHERE subnet_id=? AND cancelled IS NULL LIMIT 1',(sid,)).fetchone():
                raise ValueError('Cancel all current records, including expired records, before archiving.')
            result = self.conn.execute('UPDATE ipam_local_subnets SET archived=?,revision=? WHERE id=? AND revision=?',(time.time() if archive else None,uuid.uuid4().hex,sid,revision))
            if result.rowcount != 1:
                raise ValueError('Subnet lifecycle publication not confirmed.')
            self._audit(actor,'subnet_archive' if archive else 'subnet_restore',sid,row['cidr'])
            validate_saved_registry(self.conn)
            return sid

    def _insert(self, actor, subnet, address, kind, label, days, now, restored_from=None):
        if subnet['archived'] is not None:
            raise ValueError('Archived subnet is read-only.')
        address = _address(address, ipaddress.ip_network(subnet['cidr']))
        if restored_from and self.conn.execute('SELECT 1 FROM ipam_local_records WHERE restored_from=?',(restored_from,)).fetchone():
            raise ValueError('This record has already been restored. Select the latest cancelled record.')
        if kind not in ('reservation','reported_use'):
            raise ValueError('Choose reservation or administrative use.')
        label, end = _label(label), _expiry(days, now)
        if self.conn.execute('SELECT 1 FROM ipam_local_records WHERE subnet_id=? AND address=? AND cancelled IS NULL',(subnet['id'],address)).fetchone():
            raise ValueError('A current local record already exists, including expired records. Explicitly cancel it first.')
        if self.conn.execute('SELECT COUNT(*) AS n FROM ipam_local_records').fetchone()['n'] >= MAX_RECORDS:
            raise ValueError('Record capacity reached; history is not purged.')
        rid, rev = uuid.uuid4().hex, uuid.uuid4().hex
        result = self.conn.execute('INSERT INTO ipam_local_records(id,subnet_id,address,kind,label,created,expires,actor,revision,restored_from) VALUES(?,?,?,?,?,?,?,?,?,?)',(rid,subnet['id'],address,kind,label,now,end,actor,rev,restored_from))
        if result.rowcount != 1:
            raise ValueError('Address publication not confirmed.')
        self._audit(actor,'record_restore' if restored_from else 'record_create',rid,f'{subnet["id"]} {address} {kind}' + (f' from {restored_from}' if restored_from else ''))
        return rid

    def add_record(self, actor, sid, revision, address, kind, label, days):
        with self.conn.transaction():
            serialize(self.conn, 'ipam_local')
            self._authorize(actor)
            validate_saved_registry(self.conn)
            subnet=self._subnet(sid); self._current(subnet,revision)
            rid = self._insert(actor,subnet,address,kind,label,days,time.time())
            validate_saved_registry(self.conn)
            return rid

    def cancel_record(self, actor, rid, revision):
        with self.conn.transaction():
            serialize(self.conn, 'ipam_local')
            self._authorize(actor)
            validate_saved_registry(self.conn)
            row=self._record(rid); self._current(row,revision)
            if row['cancelled'] is not None:
                raise ValueError('Record is already cancelled.')
            result = self.conn.execute('UPDATE ipam_local_records SET cancelled=?,cancelled_by=?,revision=? WHERE id=? AND revision=?',(time.time(),actor,uuid.uuid4().hex,rid,revision))
            if result.rowcount != 1:
                raise ValueError('Cancellation publication not confirmed.')
            self._audit(actor,'record_cancel',rid,row['address'])
            validate_saved_registry(self.conn)
            return row['subnet_id']

    def renew_reservation(self, actor, rid, revision, days):
        """Explicit administrative renewal: cancel and restore in one transaction.

        Existing reservation and recovery authority only; no network assignment.
        A replacement retains the exact address, label, kind and lineage.
        """
        with self.conn.transaction():
            serialize(self.conn, 'ipam_local')
            self._authorize(actor)
            validate_saved_registry(self.conn)
            row = self._record(rid)
            self._current(row, revision)
            if row['cancelled'] is not None or row['kind'] != 'reservation':
                raise ValueError('Only a current local reservation may be renewed.')
            subnet = self._subnet(row['subnet_id'])
            now = time.time()
            end = _expiry(days, now)
            if now < row['created'] or end <= row['expires']:
                raise ValueError('New expiry must extend the existing reservation using the current clock.')
            result = self.conn.execute('UPDATE ipam_local_records SET cancelled=?,cancelled_by=?,revision=? WHERE id=? AND revision=?',
                              (now,actor,uuid.uuid4().hex,rid,revision))
            if result.rowcount != 1:
                raise ValueError('Renewal cancellation publication not confirmed.')
            self._audit(actor,'record_cancel',rid,row['address'])
            self._insert(actor,subnet,row['address'],row['kind'],row['label'],days,now,restored_from=rid)
            # Verify both retained records and their existing audit receipts before commit.
            validate_saved_registry(self.conn)
            return subnet['id']

    def restore_record(self, actor, rid, revision, days):
        """Explicit recovery creates a new record, never erases cancelled history."""
        with self.conn.transaction():
            serialize(self.conn, 'ipam_local')
            self._authorize(actor)
            validate_saved_registry(self.conn)
            row=self._record(rid); self._current(row,revision)
            if row['cancelled'] is None:
                raise ValueError('Only a cancelled record can be restored.')
            subnet=self._subnet(row['subnet_id'])
            self._insert(actor,subnet,row['address'],row['kind'],row['label'],days,time.time(),restored_from=rid)
            validate_saved_registry(self.conn)
            return subnet['id']
