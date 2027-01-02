"""Version-compatible, bounded SNMP Unknown diagnostics.

The existing detail field carries a reserved canonical token, not exception text.
Older readers still see Unknown. No diagnostic authorizes canonical deletion.
"""
import json
import re
from contextlib import contextmanager
from contextvars import ContextVar

PREFIX = 'SITE04_QUALITY_V1:'
LEGACY = 'SNMP collection failed or exceeded its bounded snapshot budget.'
REASONS = frozenset({'empty_unproven', 'missing_identity', 'invalid_snapshot',
                     'snmp_failure', 'timeout', 'budget_exceeded', 'worker_failure',
                     'worker_deadline', 'internal_failure', 'dynamic_fdb_zero_reported',
                     'no_response', 'reported_access_denied', 'missing_count_proof', 'unstable_snapshot'})
FDB_COUNT = '1.3.6.1.2.1.17.7.1.2.1.1.2'
MAX_FDB_IDS = 16


def uint(value):
    return type(value) is int and 0 <= value < 2**32


def encode(reason, proof=None):
    if not isinstance(reason, str) or reason not in REASONS:
        raise ValueError('Invalid Unknown reason')
    payload = {'reason': reason}
    if reason == 'dynamic_fdb_zero_reported':
        if (not isinstance(proof, dict) or set(proof) != {'ids', 'uptime_before', 'uptime_after'}
                or not isinstance(proof['ids'], list) or not 1 <= len(proof['ids']) <= MAX_FDB_IDS
                or not all(uint(i) for i in proof['ids']) or sorted(set(proof['ids'])) != proof['ids']
                or not uint(proof['uptime_before']) or not uint(proof['uptime_after'])
                or proof['uptime_before'] > proof['uptime_after']):
            raise ValueError('Invalid scoped FDB count report')
        payload['proof'] = proof
    elif proof is not None:
        raise ValueError('Unexpected Unknown proof')
    return PREFIX + json.dumps(payload, sort_keys=True, separators=(',', ':'))


def decode(detail):
    """Legacy detail is unclassified; reserved malformed claims fail closed."""
    if not isinstance(detail, str) or not detail.startswith((PREFIX, TABLE_PREFIX, RESOURCE_PREFIX)):
        return {'reason': 'legacy_unclassified'}
    if len(detail) > 1500:
        raise ValueError('Unknown diagnostic too large')
    prefix = next(p for p in (RESOURCE_PREFIX, TABLE_PREFIX, PREFIX) if detail.startswith(p))
    payload = json.loads(detail[len(prefix):])
    if not isinstance(payload, dict):
        raise ValueError("Invalid diagnostic object")
    canonical = (encode_resources(payload.get("reason"), payload.get("tables"), payload.get("resources"), payload.get("resources_truncated"), payload.get("proof"))
                 if prefix == RESOURCE_PREFIX else encode_tables(payload.get("reason"), payload.get("tables"), payload.get("proof"))
                 if prefix == TABLE_PREFIX else encode(payload.get("reason"), payload.get("proof")))
    if canonical != detail:
        raise ValueError('Noncanonical Unknown diagnostic')
    return payload


def fdb_zero_report(host, kwargs, walk, poll):
    """Two positive zero-count samples for reported FDB IDs, not full FDB emptiness."""
    from . import snmp
    if kwargs.get('version') != 'v3' or not getattr(kwargs.get('v3'), 'auth_proto', None):
        return None
    def uptime():
        oid = snmp.SYS['sysUpTime']
        pairs = snmp.get_oids(host, [oid], **kwargs)
        if len(pairs) != 1 or pairs[0][0].lstrip('.') != oid.lstrip('.') or not uint(pairs[0][1]):
            return None
        return pairs[0][1]
    def ids():
        pairs = walk(host, FDB_COUNT, MAX_FDB_IDS, kwargs, raw_values=True)
        result = []
        for oid, count in pairs:
            suffix = oid[len(FDB_COUNT)+1:]
            if not oid.startswith(FDB_COUNT + '.') or not re.fullmatch(r'0|[1-9][0-9]{0,9}', suffix) or not uint(int(suffix)) or type(count) is not int or count != 0:
                return None
            result.append(int(suffix))
        return sorted(result) if result and len(result) <= MAX_FDB_IDS and len(set(result)) == len(result) else None
    up1 = uptime()
    first = ids()
    if up1 is None or not first or poll(host, **kwargs):
        return None
    second = ids()
    up2 = uptime()
    if first != second or up2 is None or up2 < up1:
        return None
    return dict(ids=first, uptime_before=up1, uptime_after=up2)


class EvidenceError(ValueError):
    """A fixed, non-sensitive reason raised while collecting count proof."""
    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


def archived_diagnostic(row, category):
    """Display only: never re-admit an old report or infer its authenticity."""
    try:
        if row.get('status') != 'unknown' or row.get('target') != category:
            raise ValueError('Diagnostic category/status mismatch')
        diagnostic = decode(row['detail'])
        if diagnostic['reason'] in {'dynamic_fdb_zero_reported', BRIDGE_ZERO} and category != 'vlan_fdb':
            raise ValueError('FDB diagnostic category mismatch')
        if diagnostic.get('reason') == 'partial_coverage' or not set(diagnostic.get('tables', {})) <= set(TABLES[category]):
            raise ValueError('Diagnostic table/status mismatch')
        return diagnostic
    except (ValueError, TypeError, KeyError, AttributeError, RecursionError):
        return {'reason': 'legacy_unclassified'}


# Table coverage uses a new detail prefix: older controllers treat it as legacy detail,
# not as an expanded V1 claim. No new envelope field or clearance authority.
TABLE_PREFIX = 'SITE04_TABLES_V1:'
RESOURCE_PREFIX = 'SITE04_RESOURCES_V1:'
TABLE_PREFIXES = (TABLE_PREFIX, RESOURCE_PREFIX)
RESOURCE_TABLES = frozenset({'route_rows','if_table','ifx_table','ip_net_to_physical','ip_net_to_media','q_bridge_fdb','bridge_fdb','lldp_remote','cdp_cache','lldp_local_identity','entity_physical'})
RESOURCE_STATES = frozenset({'partial_columns','optional_ifx_missing','orphan_ifx','missing_identity','missing_join','invalid_snapshot'})
RESOURCE_LIMIT = 12
BRIDGE_COUNT = '.1.3.6.1.2.1.17.1.2.0'
BRIDGE_ADDRESS = '.1.3.6.1.2.1.17.1.1.0'
BRIDGE_PORTS = '1.3.6.1.2.1.17.1.4.1.2'
BRIDGE_ZERO = 'bridge_ports_zero_reported'
TABLE_STATES = (REASONS - {'dynamic_fdb_zero_reported'}) | {
    'walk_values_returned', 'partial_columns', 'not_collected',
    'invalid_or_incomplete', 'counted_zero_view'}
TABLES = {
    'system': ('system_identity',),
    'interfaces': ('if_table', 'ifx_table'),
    'ip_neighbors': ('ip_net_to_physical', 'ip_net_to_media'),
    'route_neighbors': ('ip_net_to_physical', 'ip_net_to_media'),
    'vlan_fdb': ('q_bridge_fdb', 'bridge_fdb', 'vlan_fdb_mapping', 'bridge_ports'),
    'lldp': ('lldp_remote', 'lldp_local_ports'),
    'cdp': ('cdp_cache',),
    'identity': ('lldp_local_identity', 'entity_physical'),
    'routes': ('route_rows', 'route_metrics', 'route_targets', 'cisco_cef',
               'cisco_fib_tcam_v1', 'arista_fib_summary_v1', 'arista_hardware_capacity_v1'),
    'vendor': tuple(f'vendor_root_{i:02d}' for i in range(1, 13)),
}
_ROOTS = {
    '1.3.6.1.2.1.2.2.1': 'if_table', '1.3.6.1.2.1.31.1.1.1': 'ifx_table',
    '1.3.6.1.2.1.4.35.1': 'ip_net_to_physical', '1.3.6.1.2.1.4.22.1': 'ip_net_to_media',
    '1.3.6.1.2.1.17.7.1.2.2.1': 'q_bridge_fdb', '1.3.6.1.2.1.17.4.3.1': 'bridge_fdb',
    '1.3.6.1.2.1.17.7.1.4.2.1': 'vlan_fdb_mapping', BRIDGE_PORTS: 'bridge_ports',
    '1.0.8802.1.1.2.1.4.1.1': 'lldp_remote', '1.0.8802.1.1.2.1.3.7.1': 'lldp_local_ports',
    '1.3.6.1.4.1.9.9.23.1.2.1.1': 'cdp_cache', '1.3.6.1.2.1.47.1.1.1.1': 'entity_physical',
    '1.3.6.1.2.1.10.166.11.1.2.3.1': 'route_targets', '1.3.6.1.4.1.9.9.492.1.1.5.1': 'cisco_cef',
    '1.3.6.1.4.1.9.9.663.1.1.2.2.1': 'cisco_fib_tcam_v1',
    '1.3.6.1.4.1.30065.3.23.1.1.1': 'arista_fib_summary_v1',
    '1.3.6.1.4.1.30065.3.22.1.1.1': 'arista_hardware_capacity_v1',
    '1.3.6.1.2.1.4.24.7.1': 'route_rows',
}
_TRACKER = ContextVar('site04_table_coverage', default=None)


def allowed_tables(job):
    target = job['target']
    if target == 'vendor':
        return TABLES[target][:len(job.get('roots', []))]
    if target == 'routes':
        result = ['route_rows']
        if job.get('route_metrics'):
            result.append('route_metrics')
            if job.get('route_scope', {}).get('context_name'):
                result.append('route_targets')
        if job.get('route_fib'):
            result.append('cisco_cef')
        if job.get('route_fib_resources') == 'cisco':
            result.append('cisco_fib_tcam_v1')
        elif job.get('route_fib_resources') == 'arista':
            result.extend(('arista_fib_summary_v1', 'arista_hardware_capacity_v1'))
        return result
    return TABLES[target]


@contextmanager
def capture(job, resources=None):
    tracker = (job, {}, resources if resources is not None else {"entries": set(), "truncated": False})
    token = _TRACKER.set(tracker)
    try:
        yield tracker[1]
    finally:
        _TRACKER.reset(token)


def positive_interfaces():
    tracker = _TRACKER.get()
    return bool(tracker and tracker[0].get('positive_interfaces') is True)


def positive_network():
    from .site04_positive_network import CATEGORIES
    tracker = _TRACKER.get()
    return bool(tracker and ((tracker[0].get('positive_network_resources') is True and tracker[0]['target'] in CATEGORIES) or (tracker[0].get('positive_route_resources') is True and tracker[0]['target']=='route_neighbors')))


def typed_legacy_neighbors():
    tracker = _TRACKER.get()
    return bool(tracker and tracker[0].get('target')=='route_neighbors'
                and tracker[0].get('route_legacy_neighbor_negative') is True)


def table_name(root):
    tracker = _TRACKER.get()
    if tracker is None:
        return None
    job = tracker[0]
    root = root.lstrip('.')
    if job['target'] == 'vendor':
        return next((TABLES['vendor'][i] for i, spec in enumerate(job.get('roots', [])) if root == spec['root']), None)
    route_base = '1.3.6.1.2.1.4.24.7.1.'
    if root.startswith(route_base) and root[len(route_base):] in ('12','13','14','15','16'):
        return 'route_metrics'
    return next((name for base, name in _ROOTS.items() if root == base or root.startswith(base+'.')), None)


def record(name, state, *, replace=False):
    tracker = _TRACKER.get()
    if tracker is None or name not in allowed_tables(tracker[0]):
        return
    states = tracker[1]
    old = states.get(name)
    if replace or old is None or old == state:
        states[name] = state
    elif old in {'walk_values_returned', 'empty_unproven', 'partial_columns'} and state in {'walk_values_returned', 'empty_unproven', 'partial_columns'}:
        states[name] = 'partial_columns'
    elif state not in {'walk_values_returned', 'empty_unproven', 'partial_columns'}:
        states[name] = state


def interface_identity(row):
    return (any(isinstance(row.get(k), str) and row[k].strip() for k in ('name','descr'))
            and row.get('admin') in ('up','down','testing')
            and row.get('oper') in ('up','down','testing','unknown','dormant','notPresent','lowerLayerDown'))


def interface_core(row):
    # Legacy interface_stats stores absent base counters as zero. A new
    # resource-tagged view must not reach that projection with a missing base
    # measurement. IF-X remains optional (typed counters retain their own rules).
    return (interface_identity(row) and all(isinstance(row.get(k), str) for k in ('descr','phys'))
            and all(uint(row.get(k)) for k in ('type','speed','in_octets','out_octets',
                                            'in_errors','out_errors','in_discards','out_discards')))


def valid_resource_index(index):
    return (isinstance(index, str) and len(index) <= 128
            and bool(re.fullmatch(r'(?:0|[1-9][0-9]{0,9})(?:\.(?:0|[1-9][0-9]{0,9})){0,31}', index))
            and all(int(part) < 2**32 for part in index.split('.')))


def record_resource(table, index, state):
    """Record only a bounded raw index, never device text or inferred identity."""
    tracker = _TRACKER.get()
    if tracker is None or table not in RESOURCE_TABLES or table not in allowed_tables(tracker[0]):
        return
    report = tracker[2]
    if not valid_resource_index(index):
        report['truncated'] = True
        return
    if state not in RESOURCE_STATES:
        raise ValueError('Invalid resource state')
    item = (table, index, state)
    entries = report['entries']
    if item not in entries:
        entries.add(item)
        if len(entries) > RESOURCE_LIMIT:
            entries.remove(max(entries))
            report['truncated'] = True


def encode_resources(reason, tables, resources, truncated, proof=None):
    base = encode_tables(reason, tables, proof)
    payload = json.loads(base[len(TABLE_PREFIX):])
    if type(truncated) is not bool or not isinstance(resources, list) or len(resources) > RESOURCE_LIMIT or not (resources or truncated):
        raise ValueError('Invalid resource diagnostic')
    if not RESOURCE_TABLES.intersection(tables):
        raise ValueError('Invalid resource table scope')
    keys = []
    for item in resources:
        if (not isinstance(item, list) or len(item) != 3 or not all(isinstance(v,str) for v in item)
                or item[0] not in RESOURCE_TABLES or item[0] not in tables
                or not valid_resource_index(item[1]) or item[2] not in RESOURCE_STATES):
            raise ValueError('Invalid resource entry')
        if reason == 'partial_coverage':
            if item[2] not in {'partial_columns','optional_ifx_missing'}:
                raise ValueError('Critical resource gap cannot be observed')
            if tables[item[0]] not in {'partial_columns','empty_unproven'} and not (item[0] in {'lldp_local_identity','entity_physical'} and tables[item[0]] in {'no_response','reported_access_denied','timeout','snmp_failure'}):
                raise ValueError('Observed resource gap contradicts table coverage')
        keys.append(tuple(item))
    if any(item[2] in {'optional_ifx_missing','orphan_ifx'} and item[0] != 'ifx_table' for item in resources):
        raise ValueError('Invalid IF-X resource scope')
    if keys != sorted(set(keys)):
        raise ValueError('Noncanonical resource entries')
    payload.update(resources=resources, resources_truncated=truncated)
    detail = RESOURCE_PREFIX + json.dumps(payload, sort_keys=True, separators=(',', ':'))
    if len(detail) > 1500:
        raise ValueError('Resource diagnostic too large')
    return detail


def resource_detail(reason, tables, report, proof=None):
    entries = [list(e) for e in sorted(report['entries']) if e[0] in tables]
    truncated = report['truncated']
    if not entries and not truncated:
        return encode_tables(reason, tables, proof)
    # Preserve the complete table/zero-proof metadata before bounded row hints.
    while True:
        try:
            return encode_resources(reason, tables, entries, truncated, proof)
        except ValueError as exc:
            if str(exc) != 'Resource diagnostic too large' or not entries:
                raise
            entries.pop()
            truncated = True


def failure_reason(exc):
    from . import snmp
    if isinstance(exc, EvidenceError):
        return exc.reason
    if isinstance(exc, snmp.SNMPNoResponse):
        return 'no_response'
    if isinstance(exc, snmp.SNMPAccessError):
        return 'reported_access_denied'
    if isinstance(exc, snmp.SNMPBudgetError):
        return 'budget_exceeded'
    if isinstance(exc, TimeoutError):
        return 'timeout'
    if isinstance(exc, snmp.SNMPError):
        return 'snmp_failure'
    if isinstance(exc, (ValueError, TypeError, KeyError, OverflowError)):
        return 'invalid_snapshot'
    return 'internal_failure'


def record_columns(columns, rows=None, error=None):
    if _TRACKER.get() is None:
        return
    groups = {}
    for column in columns:
        name = table_name(column)
        if name:
            groups.setdefault(name, []).append(column)
    for name, cols in groups.items():
        if error is not None:
            record(name, failure_reason(error))
        else:
            # Column presence across disjoint indexes is not row coverage.
            # Optional columns may be sparse: diagnose, do not infer absence.
            table_rows = [row for row in rows.values() if any(col in row for col in cols)]
            required = cols
            if name == 'ip_net_to_physical' and positive_network():
                # RFC 4293 index columns .2/.3 are not-accessible. Their
                # absence cannot downgrade readable-column coverage. Keep
                # index-only returned rows as incomplete rather than empty.
                required = [c for c in cols if c.lstrip('.') not in {
                    '1.3.6.1.2.1.4.35.1.2', '1.3.6.1.2.1.4.35.1.3'}]
            def covered(row, required=required):
                return bool(required) and all(col in row and row[col] is not None for col in required)
            state = ('empty_unproven' if not table_rows else
                     'walk_values_returned' if all(covered(row) for row in table_rows)
                     else 'partial_columns')
            # A successful single-column fallback supersedes the empty first walk.
            record(name, state, replace=True)
            if name in RESOURCE_TABLES and state == 'partial_columns':
                for idx, row in rows.items():
                    if any(col in row for col in cols) and not covered(row):
                        record_resource(name, idx, 'partial_columns')


def encode_tables(reason, tables, proof=None):
    if not isinstance(reason, str) or reason not in REASONS | {BRIDGE_ZERO, 'partial_coverage'} or not isinstance(tables, dict) or not 1 <= len(tables) <= 12:
        raise ValueError('Invalid table diagnostic')
    if any(name not in {n for v in TABLES.values() for n in v} or not isinstance(state, str) or state not in TABLE_STATES for name, state in tables.items()):
        raise ValueError('Invalid table diagnostic state')
    payload = dict(reason=reason, tables=tables)
    if reason == BRIDGE_ZERO:
        if (not isinstance(proof, dict) or set(proof) != {'count_before','count_after','uptime_before','uptime_after','bridge_mac'}
                or not all(uint(proof[k]) for k in ('count_before','count_after','uptime_before','uptime_after'))
                or not valid_bridge_mac(proof['bridge_mac']) or proof['count_before'] != 0 or proof['count_after'] != 0
                or proof['uptime_after'] < proof['uptime_before'] or tables.get('bridge_ports') != 'counted_zero_view'):
            raise ValueError('Invalid scoped bridge port zero proof')
        payload['proof'] = proof
    elif reason == 'dynamic_fdb_zero_reported':
        encode(reason, proof)
        payload['proof'] = proof
    elif proof is not None:
        raise ValueError('Unexpected table proof')
    if reason == 'partial_coverage' and all(v == 'walk_values_returned' for v in tables.values()):
        raise ValueError('No partial coverage')
    if any(v == 'counted_zero_view' for v in tables.values()) and (reason != BRIDGE_ZERO or any(k != 'bridge_ports' and v == 'counted_zero_view' for k,v in tables.items())):
        raise ValueError('Unproved table zero')
    detail = TABLE_PREFIX + json.dumps(payload, sort_keys=True, separators=(',', ':'))
    if len(detail) > 1500:
        raise ValueError('Table diagnostic too large')
    return detail


def validate_tables(diagnostic, job, status):
    if 'tables' not in diagnostic:
        return
    allowed = set(allowed_tables(job))
    # The existing metric negotiation is not in the reconstructed job HMAC.
    # Its positive route evidence is already admitted by the old contract;
    # diagnostic-only metric/RT names follow that same scope, not new authority.
    if job['target'] == 'routes':
        allowed.add('route_metrics')
        if job.get('route_scope', {}).get('context_name'):
            allowed.add('route_targets')
    if not set(diagnostic['tables']) <= allowed:
        raise ValueError('Table diagnostic outside assigned scope')
    if (diagnostic['reason'] == 'partial_coverage') != (status == 'observed'):
        raise ValueError('Table diagnostic status mismatch')
    if diagnostic['reason'] == BRIDGE_ZERO:
        from . import snmp
        if job['target'] != 'vlan_fdb' or job.get('version') != 'v3' or not snmp.V3Params(**job['credential']).auth_proto:
            raise ValueError('Bridge port proof requires authenticated FDB assignment')


def validate_optional_route_coverage(evidence, diagnostic):
    """Validate explicit optional-table claims, not the authenticity of MIB data.

    Older receipts may omit coverage entirely. A supplied positive table claim
    must agree with the normalized adapter output; unavailable/absent evidence
    cannot masquerade as returned rows, and a reported failure cannot coexist
    with a positive adapter result. No new forwarding or deletion authority.
    """
    tables = diagnostic.get('tables', {})
    reports = {'route_targets': evidence.get('route_targets'),
               'cisco_cef': evidence.get('vendor_fib')}
    reports.update({t['adapter']: t for t in evidence.get('fib_resources', {}).get('tables', [])})
    for name in ('route_targets', 'cisco_cef', 'cisco_fib_tcam_v1',
                 'arista_fib_summary_v1', 'arista_hardware_capacity_v1'):
        if name not in tables:
            continue
        report = reports.get(name)
        observed = report is not None and report['state'] == 'observed'
        if observed != (tables[name] == 'walk_values_returned'):
            raise ValueError('Optional route coverage contradicts normalized evidence')


def valid_bridge_mac(value):
    return (isinstance(value,str) and bool(re.fullmatch(r'[0-9a-f]{12}',value))
            and value != '000000000000' and not int(value[:2],16) & 1)


def bridge_zero_report(host, kwargs, walk):
    """RFC 4188 bridge-port count, not FDB/VLAN/hidden bridge emptiness."""
    from . import snmp
    if kwargs.get('version') != 'v3' or not getattr(kwargs.get('v3'), 'auth_proto', None):
        return None
    tracker = _TRACKER.get()
    if tracker and tracker[1].get('bridge_ports') not in (None, 'empty_unproven'):
        return None
    uptime = snmp.SYS['sysUpTime']
    def sample():
        oids = [BRIDGE_COUNT, uptime, BRIDGE_ADDRESS]
        pairs = snmp.get_oids(host, oids, **kwargs)
        values = {oid.lstrip('.'): value for oid,value in pairs}
        if len(pairs) != 3 or set(values) != {oid.lstrip('.') for oid in oids}:
            record('bridge_ports','missing_count_proof',replace=True)
            return None
        count, ticks, address = (values[oid.lstrip('.')] for oid in oids)
        if not uint(count) or count != 0 or not uint(ticks):
            record('bridge_ports','missing_count_proof',replace=True)
            return None
        if not isinstance(address,bytes) or not valid_bridge_mac(address.hex()):
            record('bridge_ports','missing_identity',replace=True)
            return None
        return ticks,address.hex()
    first = sample()
    if first is None:
        return None
    if walk(host, BRIDGE_PORTS, 1, kwargs, raw_values=True):
        record('bridge_ports','unstable_snapshot',replace=True)
        return None
    second = sample()
    if second is None:
        return None
    if second[0] < first[0] or second[1] != first[1]:
        record('bridge_ports','unstable_snapshot',replace=True)
        return None
    return dict(count_before=0,count_after=0,uptime_before=first[0],uptime_after=second[0],bridge_mac=first[1])


def _archived_observed_diagnostic(row, category):
    if row.get('target') != category or row.get('status') != 'observed':
        return {}
    d = decode(row.get('detail'))
    if not set(d.get('tables', {})) <= set(TABLES[category]):
        return {}
    if d['reason'] == 'partial_coverage' or (
            category in {'interfaces','ip_neighbors','vlan_fdb','lldp','cdp',
                         'routes','route_neighbors','vendor','identity'}
            and row.get('positive_only') is True
            and d['reason'] == 'missing_identity'
            and 'invalid_or_incomplete' in d.get('tables', {}).values()):
        if category == 'routes':
            validate_optional_route_coverage(row['evidence'], d)
        return d
    return {}


def archived_coverage(row, category):
    """Display-only report; archive has no current assignment to reauthenticate."""
    try:
        if row.get('status') == 'unknown':
            return archived_diagnostic(row,category).get('tables', {})
        return _archived_observed_diagnostic(row, category).get('tables', {})
    except (ValueError, TypeError, KeyError, AttributeError, RecursionError):
        return {}


def archived_resources(row, category):
    """Display collector row hints, never authorize a historical identity join."""
    try:
        d = (archived_diagnostic(row, category) if row.get('status') == 'unknown'
             else _archived_observed_diagnostic(row, category))
        if 'resources' in d:
            return {'entries': d['resources'], 'truncated': d['resources_truncated']}
    except (ValueError, TypeError, KeyError, AttributeError, RecursionError):
        pass
    return {}


def omitted_interface_reason(row, index):
    """Describe an omitted, previously admitted ifIndex using only receipt-local hints.

    No table-wide cause is assigned to a missing row; no negative authority.
    Multiple explicit hints need not imply one underlying failure. A truncated
    report cannot prove a unique reason, even when one matching hint survives.
    """
    if row.get('positive_only') is not True or row.get('status') != 'observed':
        return 'resource_not_observed'
    report = archived_resources(row, 'interfaces')
    if report.get('truncated') or not valid_resource_index(index):
        return 'resource_not_observed'
    reasons = {state for table, idx, state in report.get('entries', [])
               if idx == index and (table == 'if_table' or
                                     table == 'ifx_table' and state == 'orphan_ifx')}
    if len(reasons) > 1:
        return 'mixed_resource_coverage'
    return next(iter(reasons)) if reasons else 'resource_not_observed'
