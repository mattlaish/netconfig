"""Opt-in, authenticated, scoped negative evidence. Never enumerate hidden views.

Only the exact prior live positive snapshot may be reconciled. Neither a gap,
absence from a walk, nor an unanchored report is a deletion credential.
"""
import hashlib
import json
import re

from . import site04_positive_network as positive, site_snmp_quality as quality

CATEGORIES = frozenset({'ip_neighbors', 'vlan_fdb'})
FLAG = 'scoped_disappearance'
FIELD = 'resource_authority'
EXTENDED = 'extended_negative_authority'
INVALID_FDB = 'invalid_fdb_indexes'
FDB_STATUS = '.1.3.6.1.2.1.17.7.1.2.2.1.3'
ENGINE_ID = '.1.3.6.1.6.3.10.2.1.1.0'
ENGINE_BOOTS = '.1.3.6.1.6.3.10.2.1.2.0'
IP_BASE = '.1.3.6.1.2.1.4.35.1.'
MAX_SCOPES = quality.RESOURCE_LIMIT


def enabled(job):
    return job.get(FLAG) is True


def validate_job(job):
    if EXTENDED in job and (job[EXTENDED] is not True or job.get(FLAG) is not True or job['target'] != 'vlan_fdb'):
        raise ValueError('Invalid extended negative assignment')
    if FLAG not in job:
        return
    from . import snmp
    if (job[FLAG] is not True or job['target'] not in CATEGORIES
            or job.get('positive_network_resources') is not True or job.get('version') != 'v3'
            or 'route_scope' in job or not snmp.V3Params(**job['credential']).auth_proto):
        raise ValueError('Invalid scoped disappearance assignment')


def _exact_get(host, oids, kwargs):
    from . import snmp
    pairs = snmp.get_oids(host, oids, **kwargs)
    names = [o.lstrip('.') for o in oids]
    values = {o.lstrip('.'): v for o, v in pairs}
    if len(pairs) != len(names) or set(values) != set(names):
        raise ValueError('Incomplete exact SNMP read')
    return [values[o] for o in names]


def identity_sample(job, kwargs):
    """Explicit authenticated engine epoch and optional bridge identity.

    The USM engine cache is discovery data; match it to the authenticated
    scalar response rather than trusting unauthenticated discovery alone.
    """
    from . import snmp
    oids = [ENGINE_ID, ENGINE_BOOTS, snmp.SYS['sysUpTime']]
    if job['target'] == 'vlan_fdb':
        oids.append(quality.BRIDGE_ADDRESS)
    values = _exact_get(job['host'], oids, kwargs)
    engine, boots, ticks = values[:3]
    cached = kwargs['v3']._engines.get((str(job['host']), int(job['port'])))
    if (not isinstance(engine, bytes) or not 5 <= len(engine) <= 32
            or not any(engine) or all(b == 255 for b in engine)
            or type(boots) is not int or not 1 <= boots < 2147483647
            or not quality.uint(ticks) or not cached or cached[:2] != (engine, boots)):
        raise ValueError('Unproven SNMP engine epoch')
    identity = dict(engine=hashlib.sha256(engine).hexdigest(), boots=boots)
    if job['target'] == 'vlan_fdb':
        address = values[3]
        if not isinstance(address, bytes) or not quality.valid_bridge_mac(address.hex()):
            raise ValueError('Unproven bridge identity')
        identity['bridge_mac'] = address.hex()
    return identity, ticks


def index_scope(index):
    return positive.modern_neighbor_index(index)


def _invalid_mapping(job, kwargs, index):
    index_scope(index)
    # RFC 4293 not-accessible index objects are encoded in this exact OID.
    # Only explicit type invalid(2), not NUD state or absence, is accepted.
    typ = _exact_get(job['host'], [IP_BASE+'6.'+index], kwargs)[0]
    return type(typ) is int and typ == 2


def neighbor_candidates(diagnostic):
    """Qualified bounded modern row hints; truncation is not authority.

    Missing MAC/identity may be legitimate for an invalidated mapping. Exact
    authenticated address/type reads are still required by the caller.
    """
    tables=diagnostic.get('tables',{})
    if (diagnostic.get('resources_truncated') or diagnostic.get('reason')!='missing_identity'
            or set(tables)!=set(quality.TABLES['ip_neighbors'])
            or tables.get('ip_net_to_physical')!='invalid_or_incomplete'
            or tables.get('ip_net_to_media')!='not_collected'
            or any(table!='ip_net_to_physical' for table,_,_ in diagnostic.get('resources',[]))):
        return set()
    gaps={}
    for table,index,reason in diagnostic.get('resources',[]):
        if table=='ip_net_to_physical':
            try:
                index_scope(index)
            except (ValueError,TypeError,OverflowError):
                continue
            gaps.setdefault(index,set()).add(reason)
    return {index for index,reasons in gaps.items() if reasons<={'missing_identity','invalid_snapshot'}}


def scopes(job, kwargs, row):
    """Use existing bounded diagnostics as candidate discovery, never authority."""
    diagnostic = quality.decode(row['detail'])
    tables = diagnostic.get('tables', {})
    if job['target'] == 'vlan_fdb':
        # The existing count probe repeats the complete collection. Require
        # actual empty raw FDB walks as well; a normalized empty is insufficient.
        if (row['status'] == 'unknown' and diagnostic['reason'] == 'dynamic_fdb_zero_reported'
                and tables.get('q_bridge_fdb') == tables.get('bridge_fdb') == 'empty_unproven'
                and not diagnostic.get('resources') and not diagnostic.get('resources_truncated')
                and all(v in {'empty_unproven','walk_values_returned'} for v in tables.values())):
            return diagnostic['proof']['ids']
        return []
    candidates=sorted(neighbor_candidates(diagnostic))
    out = []
    for idx in candidates:
        try:
            if _invalid_mapping(job, kwargs, idx) and _invalid_mapping(job, kwargs, idx):
                out.append(idx)
        except (ValueError, TypeError, OverflowError):
            continue
    return out


def fdb_index_scope(index):
    if not isinstance(index, str):
        raise ValueError('Invalid FDB index')
    parts = index.split('.')
    if (len(parts) != 7 or not positive.canonical_uint(parts[0], 2**32-1)
            or not all(positive.canonical_uint(p, 255) for p in parts[1:])):
        raise ValueError('Invalid FDB index')
    mac = bytes(int(p) for p in parts[1:])
    if not any(mac) or mac[0] & 1:
        raise ValueError('Invalid unicast FDB index')
    return parts[0], mac.hex(':')


def fdb_invalid_candidates(diagnostic):
    """Require a coherent, complete diagnostic before any exact FDB read."""
    tables = diagnostic.get('tables', {})
    if (set(tables) != set(quality.TABLES['vlan_fdb'])
            or diagnostic['reason'] != 'missing_identity'
            or tables.get('q_bridge_fdb') != 'invalid_or_incomplete'
            or diagnostic.get('resources_truncated')
            or any(v not in {'walk_values_returned','partial_columns','invalid_or_incomplete','empty_unproven','not_collected'} for v in tables.values())
            or tables.get('vlan_fdb_mapping') != 'walk_values_returned'
            or tables.get('bridge_ports') != 'walk_values_returned'):
        return set()
    gaps = {}
    for table, idx, reason in diagnostic.get('resources', []):
        if table == 'q_bridge_fdb':
            try:
                fdb_index_scope(idx)
            except ValueError:
                continue
            gaps.setdefault(idx, set()).add(reason)
    return {idx for idx, reasons in gaps.items() if reasons == {'invalid_snapshot'}}


def invalid_fdb_scopes(job, kwargs, row):
    """Explicit invalid(2) status, never absence or inferred age-out."""
    if job.get(EXTENDED) is not True:
        return []
    candidates = sorted(fdb_invalid_candidates(quality.decode(row['detail'])))
    found = []
    for idx in candidates:
        try:
            fdb_index_scope(idx)
            oid = FDB_STATUS + '.' + idx
            first = _exact_get(job['host'], [oid], kwargs)[0]
            second = _exact_get(job['host'], [oid], kwargs)[0]
            if type(first) is int and type(second) is int and first == second == 2:
                found.append(idx)
        except (ValueError, TypeError, OverflowError):
            continue
    return found


def has_negative(report):
    return bool(report.get('scopes') or report.get(INVALID_FDB))


def validate_report(category, row):
    """Syntax and contradictions only. Archived reports are not reauthorized."""
    if (category not in CATEGORIES or row.get('target') != category
            or row.get('status') not in {'observed','unknown'}):
        raise ValueError('Unassigned resource authority category/status')
    report = row[FIELD]
    if not isinstance(report, dict) or set(report) not in ({'identity','uptime_before','uptime_after','scopes'}, {'identity','uptime_before','uptime_after','scopes',INVALID_FDB}):
        raise ValueError('Invalid resource authority report')
    ident = report['identity']
    expected = {'engine','boots'} | ({'bridge_mac'} if category == 'vlan_fdb' else set())
    if (not isinstance(ident, dict) or set(ident) != expected
            or not isinstance(ident['engine'], str) or not re.fullmatch(r'[0-9a-f]{64}', ident['engine'])
            or type(ident['boots']) is not int or not 1 <= ident['boots'] < 2147483647
            or category == 'vlan_fdb' and not quality.valid_bridge_mac(ident['bridge_mac'])
            or not quality.uint(report['uptime_before']) or not quality.uint(report['uptime_after'])
            or report['uptime_after'] < report['uptime_before']):
        raise ValueError('Invalid resource authority identity or uptime')
    ids = report['scopes']
    if not isinstance(ids, list) or len(ids) > (quality.MAX_FDB_IDS if category == 'vlan_fdb' else MAX_SCOPES):
        raise ValueError('Invalid resource authority scope budget')
    if INVALID_FDB in report:
        indexes = report[INVALID_FDB]
        if (category != 'vlan_fdb' or ids or not isinstance(indexes,list) or not 1 <= len(indexes) <= MAX_SCOPES
                or not all(isinstance(i,str) and quality.valid_resource_index(i) for i in indexes) or indexes != sorted(set(indexes))):
            raise ValueError('Invalid exact FDB scope')
        keys = {fdb_index_scope(i) for i in indexes}
        diagnostic = quality.decode(row['detail'])
        tables = diagnostic.get('tables',{})
        reported = fdb_invalid_candidates(diagnostic)
        if (set(tables) != set(quality.TABLES[category]) or diagnostic['reason'] != 'missing_identity'
                or tables.get('q_bridge_fdb') != 'invalid_or_incomplete' or diagnostic.get('resources_truncated')
                or tables.get('vlan_fdb_mapping') != 'walk_values_returned' or tables.get('bridge_ports') != 'walk_values_returned'
                or not set(indexes) <= reported
                or any(v not in {'walk_values_returned','partial_columns','invalid_or_incomplete','empty_unproven','not_collected'} for v in tables.values())
                or any(r['source'] != 'Q-BRIDGE-MIB' or (r['fdb_id'],r['mac']) in keys for r in row.get('evidence',[]))):
            raise ValueError('Contradictory exact FDB invalidation')
        return report
    if not ids:
        if row['status'] != 'observed' or row.get('positive_only') is not True:
            raise ValueError('Empty negative claim')
        return report
    diagnostic = quality.decode(row['detail'])
    tables = diagnostic.get('tables', {})
    if set(tables) != set(quality.TABLES[category]):
        raise ValueError('Incomplete scoped negative table report')
    if category == 'vlan_fdb':
        if (not all(quality.uint(i) for i in ids) or ids != sorted(set(ids))
                or row['status'] != 'unknown' or diagnostic['reason'] != 'dynamic_fdb_zero_reported'
                or tables.get('q_bridge_fdb') != 'empty_unproven' or tables.get('bridge_fdb') != 'empty_unproven'
                or diagnostic.get('resources') or diagnostic.get('resources_truncated')
                or any(v not in {'empty_unproven','walk_values_returned'} for v in tables.values())
                or ids != diagnostic['proof']['ids']
                or not report['uptime_before'] <= diagnostic['proof']['uptime_before'] <= diagnostic['proof']['uptime_after'] <= report['uptime_after']):
            raise ValueError('Unproven scoped dynamic FDB zero')
    else:
        if not all(isinstance(i, str) and quality.valid_resource_index(i) for i in ids) or ids != sorted(set(ids)):
            raise ValueError('Invalid neighbor disappearance scope')
        keys = {index_scope(i) for i in ids}
        reported = neighbor_candidates(diagnostic)
        if (diagnostic['reason'] != 'missing_identity' or tables.get('ip_net_to_physical') != 'invalid_or_incomplete'
                or not set(ids) <= reported or any(v not in {'walk_values_returned','partial_columns','invalid_or_incomplete','empty_unproven','not_collected'} for v in tables.values())
                or any((r['ifindex'],r['ip']) in keys for r in row.get('evidence',[]))):
            raise ValueError('Contradictory neighbor disappearance scope')
    return report


def archived(category, row):
    if not isinstance(row,dict) or FIELD not in row:
        return None
    try:
        return validate_report(category, row)
    except (ValueError, TypeError, KeyError, OverflowError, AttributeError):
        return None


def plan(conn, raw, job, result, latest, marker):
    """Select exact prior live keys, never retained unrelated keys.

    Must run inside existing projection transaction and before latest changes.
    The prior body and canonical timestamps are checked independently.
    """
    if not enabled(job) or FIELD not in result or not latest or not marker:
        return []
    from . import site_snmp
    report = validate_report(raw['category'], result)
    if not has_negative(report):
        return []
    category = raw['category']
    epoch = f"site:{raw['site']}:{raw['generation']}:{raw['instance']}"
    if (latest['generation'] != raw['generation'] or latest['instance'] != raw['instance']
            or latest['job_key'] != raw['job_key'] or latest['status'] != 'observed' or latest['projected'] != 1
            or marker['epoch'] != epoch or marker['job_key'] != raw['job_key']
            or marker['observed_at'] != latest['observed_at'] or not 0 < raw['observed_at']-latest['observed_at'] <= 3600):
        return []
    rows = conn.execute("SELECT * FROM site_snmp_history WHERE site=? AND generation=? AND instance=? AND device=? AND category=? AND observed_at=? LIMIT 2",
                        (raw['site'],raw['generation'],raw['instance'],raw['device'],category,latest['observed_at'])).fetchall()
    if len(rows) != 1 or rows[0]['seq'] != latest['seq'] or rows[0]['job_key'] != raw['job_key'] or rows[0]['disposition'] not in {'live','scoped_disappearance'} or rows[0]['status'] != 'observed' or rows[0]['body'] != latest['body']:
        return []
    try:
        prior = site_snmp.validate_result(job,json.loads(rows[0]['body']))[0]
        anchor = prior[FIELD]
        if (prior.get('positive_only') is not True or anchor['identity'] != report['identity']
                or anchor['uptime_after'] > report['uptime_before']):
            return []
    except (ValueError,TypeError,KeyError,IndexError,OverflowError):
        return []
    # Preserve static/local/legacy rows, all other FDB IDs, and unanchored rows.
    ids = {index_scope(i) for i in report['scopes']} if category == 'ip_neighbors' else {str(i) for i in report['scopes']}
    exact_fdb = {fdb_index_scope(i) for i in report.get(INVALID_FDB,[])}
    selected = []
    for r in prior['evidence']:
        if category == 'ip_neighbors':
            match = r['source']=='ipNetToPhysicalTable' and r['neighbor_type']=='dynamic' and (r['ifindex'],r['ip']) in ids
        else:
            match = r['source']=='Q-BRIDGE-MIB' and r['status']=='learned' and (r['fdb_id'] in ids or (r['fdb_id'],r['mac']) in exact_fdb)
        if match:
            selected.append(dict(r, ts=latest['observed_at'], prior_seq=latest['seq'],
                                 reason=('ip_invalid' if category=='ip_neighbors' else 'fdb_invalid' if exact_fdb else 'fdb_dynamic_zero')))
    # Require every selected key to still be the precise projected evidence.
    # Otherwise preserve the entire proposed removal. The raw prior and current
    # receipts then describe the applied set without silently dropping a key.
    for r in selected:
        sql,args = _primary_match(raw['device'],category,r)
        if conn.execute('SELECT 1 FROM '+sql,args).fetchone() is None:
            return []
    return selected


def _primary_match(device,category,r):
    if category == 'ip_neighbors':
        return ('ip_neighbors WHERE device=? AND ip=? AND ifindex=? AND mac=? AND ts=? AND source=? AND neighbor_type=? AND state=? AND address_family=?',
                (device,r['ip'],r['ifindex'],r['mac'],r['ts'],r['source'],r['neighbor_type'],r['state'],r['address_family']))
    return ('vlan_fdb WHERE device=? AND fdb_id=? AND mac=? AND ifindex=? AND bridge_port=? AND ts=? AND source=? AND status=? AND vlan_id=?',
            (device,r['fdb_id'],r['mac'],r['ifindex'],r['bridge_port'],r['ts'],r['source'],r['status'],r['vlan_id']))


def apply(conn, device, category, rows):
    """Conditional exact-key removal; mirror only if it still matches the old row.

    No DELETE by category, unbounded scope, MAC alone, or IP alone. The caller
    owns atomicity. Return actual removal count; original archive is immutable.
    """
    removed = 0
    for r in rows:
        sql,args = _primary_match(device,category,r)
        # SQL fragments are fixed internal constants, never supplied by evidence.
        if conn.execute('DELETE FROM '+sql,args).rowcount != 1:
            raise RuntimeError('Scoped removal lost exact prior key; transaction must roll back')
        removed += 1
        if category == 'ip_neighbors':
            if not conn.execute('SELECT 1 FROM ip_neighbors WHERE device=? AND ip=? LIMIT 1',(device,r['ip'])).fetchone():
                conn.execute('DELETE FROM arp_entries WHERE device=? AND ip=? AND ifindex=? AND mac=? AND ts=?',(device,r['ip'],r['ifindex'],r['mac'],r['ts']))
        else:
            # Mirror has no FDB ID. Never remove it if any alternate scope remains.
            if not conn.execute('SELECT 1 FROM vlan_fdb WHERE device=? AND mac=? LIMIT 1',(device,r['mac'])).fetchone():
                conn.execute('DELETE FROM mac_table WHERE device=? AND mac=? AND ifindex=? AND port=? AND ts=?',(device,r['mac'],r['ifindex'],r['bridge_port'],r['ts']))
    return removed
