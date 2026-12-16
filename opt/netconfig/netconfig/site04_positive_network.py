"""Bounded positive-only network resource evidence, not enumeration authority.

Existing physical table keys remain storage identities. They are not permanent
resource identifiers. No negative authority, eviction or cross-category writes.
"""
import ipaddress
import re
from collections import Counter

CATEGORIES = frozenset({'ip_neighbors', 'vlan_fdb', 'lldp', 'cdp'})
RETAINED_LIMIT = 4096
COMPLETED = frozenset({'walk_values_returned', 'partial_columns', 'invalid_or_incomplete'})
KEYS = {
    'ip_neighbors': ('ip', 'ifindex', 'mac'),
    'vlan_fdb': ('fdb_id', 'mac', 'ifindex', 'bridge_port'),
    'l2_neighbors': ('protocol', 'local_port', 'sys_name', 'chassis_id', 'port_id'),
    'arp_entries': ('ip',),
    'mac_table': ('mac',),
}


def canonical_uint(value, maximum):
    return (isinstance(value, str) and bool(re.fullmatch(r'0|[1-9][0-9]{0,9}', value))
            and int(value) <= maximum)


def inet_index_matches(index, ip, ifindex, addr_type=None, legacy=False):
    """Require exact supported IPv4/IPv6 indexed address in negotiated mode."""
    try:
        parts = index.split('.')
        if not all(canonical_uint(p, 2**32-1) for p in parts):
            return False
        address = ipaddress.ip_address(ip)
        expected = [ifindex] if legacy else [ifindex, str(1 if address.version == 4 else 2), str(len(address.packed))]
        if legacy and address.version != 4:
            return False
        if addr_type is not None and (type(addr_type) is not int or addr_type != (1 if address.version == 4 else 2)):
            return False
        return parts == expected + [str(b) for b in address.packed] and canonical_uint(ifindex, 2**31-1) and ifindex != '0'
    except (TypeError, ValueError, AttributeError):
        return False


def modern_neighbor_index(index):
    """Decode the exact RFC 4293 non-accessible index objects from the OID."""
    if not isinstance(index, str) or len(index) > 128:
        raise ValueError('Invalid neighbor index')
    parts = index.split('.')
    if len(parts) not in (7, 19) or not all(canonical_uint(p, 2**32-1) for p in parts):
        raise ValueError('Invalid neighbor index')
    if not all(canonical_uint(p, 255) for p in parts[3:]):
        raise ValueError('Invalid neighbor address octet')
    address = ipaddress.ip_address(bytes(int(p) for p in parts[3:]))
    if (address.is_unspecified or address.is_multicast
            or not inet_index_matches(index, str(address), parts[0])):
        raise ValueError('Invalid neighbor index')
    return parts[0], str(address)


def raw_key(category, row):
    if category == 'ip_neighbors':
        addr = ipaddress.ip_address(row['ip'])
        legacy = row['source'] == 'ipNetToMediaTable'
        parts = [row['ifindex']] if legacy else [row['ifindex'], '1' if addr.version == 4 else '2', str(len(addr.packed))]
        return ('ip_net_to_media' if legacy else 'ip_net_to_physical', '.'.join(parts + [str(x) for x in addr.packed]))
    if category == 'vlan_fdb':
        legacy = row['source'] == 'BRIDGE-MIB'
        parts = [] if legacy else [row['fdb_id']]
        return ('bridge_fdb' if legacy else 'q_bridge_fdb', '.'.join(parts + [str(int(x,16)) for x in row['mac'].split(':')]))
    return ('lldp_remote' if category == 'lldp' else 'cdp_cache', row['raw_index'])


def storage_key(table, row):
    return tuple(row.get(k, '') for k in KEYS[table])


def validate_rows(category, rows):
    """Validate independently at admission; refuse ambiguous simultaneous keys."""
    from . import snmp
    if not rows:
        raise ValueError('Positive network evidence requires resources')
    identities = set()
    keys = set()
    for r in rows:
        if category == 'ip_neighbors':
            ip = ipaddress.ip_address(r['ip'])
            if (str(ip) != r['ip'] or ip.is_unspecified or ip.is_multicast or '%' in r['ip'] or r['mac'] != r['mac'].lower()
                    or r['mac'] == '00:00:00:00:00:00' or int(r['mac'][:2],16) & 1):
                raise ValueError('Noncanonical positive neighbor address')
            if r['source'] == 'ipNetToMediaTable' and ip.version != 4:
                raise ValueError('Legacy neighbor must be IPv4')
            if r['state'] in {'invalid','incomplete','5','7'} or r['neighbor_type'] in {'invalid','2'}:
                raise ValueError('Invalid neighbor is not positive evidence')
            identity = (r['ip'], r['ifindex'])
            key = storage_key(category, r)
        elif category == 'vlan_fdb':
            if (r['mac'] != r['mac'].lower() or not snmp._valid_bridge_join(r['bridge_port'],r['ifindex'])
                    or r['bridge_port'] == '0' and r['ifindex'] != '' or r['status'] in {'invalid','2'}):
                raise ValueError('Invalid positive FDB resource')
            if r['source'] == 'Q-BRIDGE-MIB':
                if not canonical_uint(r['fdb_id'],2**32-1) or (r['vlan_id'] and not canonical_uint(r['vlan_id'],4094)):
                    raise ValueError('Noncanonical FDB mapping identity')
            elif r['fdb_id'] or r['vlan_id']:
                raise ValueError('Legacy FDB has no VLAN context')
            identity = (r['fdb_id'],r['mac'])
            key = storage_key(category,r)
        else:
            if not (r.get('sys_name') or r.get('chassis_id')) or not str(r.get('port_id','')).strip():
                raise ValueError('Incomplete remote neighbor identity')
            identity = (r['local_port_num'], r.get('sys_name',''), r.get('chassis_id',''), r['port_id'])
            key = storage_key('l2_neighbors',r)
        if identity in identities or key in keys:
            raise ValueError('Ambiguous positive resource identity')
        identities.add(identity)
        keys.add(key)
    if category in {'ip_neighbors','vlan_fdb'} and len({r['source'] for r in rows}) != 1:
        raise ValueError('Mixed source positive resource evidence')


def salvage_links(category, evidence):
    """Keep only independently parseable remote rows after completed walks.

    No salvage on malformed indexes or a failed walk. Revalidate entire output
    (including collisions) before admitting. Local port descriptions are optional.
    """
    from . import topology, site_snmp_quality as quality
    remote = evidence['remote'] if category == 'lldp' else evidence
    base = topology.LLDP_REM_BASE if category == 'lldp' else topology.CDP_CACHE_BASE
    table = 'lldp_remote' if category == 'lldp' else 'cdp_cache'
    width = 3 if category == 'lldp' else 2
    groups = {}
    for oid, value in remote:
        suffix = oid[len(base)+1:].split('.')
        if not oid.startswith(base+'.') or len(suffix) != width+1 or not all(canonical_uint(p,2**32-1) for p in suffix):
            raise quality.EvidenceError('invalid_snapshot')
        idx = '.'.join(suffix[1:])
        groups.setdefault(idx, []).append([oid,value])
    kept = []
    for idx, pairs in groups.items():
        scoped = {'remote':pairs,'local':evidence['local']} if category == 'lldp' else pairs
        parsed = topology.neighbor_evidence(category,scoped)
        if not parsed or not str(parsed[0].get('port_id','')).strip():
            quality.record(table,'invalid_or_incomplete',replace=True)
            quality.record_resource(table,idx,'missing_identity')
            continue
        kept.extend(pairs)
    if not kept:
        raise quality.EvidenceError('missing_identity')
    return {'remote':kept,'local':evidence['local']} if category == 'lldp' else kept


def validate_report(category, rows, diagnostic):
    """A diagnostic cannot contradict returned rows or imply failed walks succeeded."""
    tables = diagnostic['tables']
    from . import site_snmp_quality as q
    if set(tables) != set(q.TABLES[category]):
        raise ValueError('Incomplete positive network table report')
    keys = {raw_key(category,r) for r in rows}
    required = {k[0] for k in keys}
    if category == 'vlan_fdb':
        if any(r['bridge_port'] != '0' for r in rows):
            required.add('bridge_ports')
        if rows[0]['source'] == 'Q-BRIDGE-MIB':
            required.add('vlan_fdb_mapping')
    if any(tables[k] not in COMPLETED for k in required):
        raise ValueError('Positive resource contradicts required table coverage')
    if any(v not in COMPLETED | {'empty_unproven','not_collected'} for v in tables.values()):
        raise ValueError('Positive resource contradicts failed collection')
    for table,index,reason in diagnostic.get('resources',[]):
        if (table,index) in keys and reason != 'partial_columns':
            raise ValueError('Positive resource contradicts critical gap')


def unambiguous_mirror(rows, key, prior, scope):
    """Do not collapse simultaneous or retained unobserved scopes.

    Positive evidence can supersede a previous value within its own scope,
    but cannot establish absence in another previously known scope.
    """
    counts = Counter(r[key] for r in rows)
    scopes = {}
    for r in prior:
        scopes.setdefault(r[key],set()).add(r[scope])
    return [r for r in rows if counts[r[key]] == 1 and scopes.get(r[key],set()) <= {r[scope]}]


def capacity_ok(conn, device, table, rows, protocol=None):
    columns = KEYS[table]
    where = ' WHERE device=?' + (' AND protocol=?' if protocol else '')
    args = (device,protocol) if protocol else (device,)
    # All identifiers come from fixed internal mappings; never from evidence.
    prior = conn.execute('SELECT '+','.join(columns)+' FROM '+table+where+' LIMIT ?',args+(RETAINED_LIMIT+1,)).fetchall()
    if len(prior) > RETAINED_LIMIT:
        return False
    keys = {tuple(r[k] for k in columns) for r in prior}
    keys.update(storage_key(table,r) for r in rows)
    return len(keys) <= RETAINED_LIMIT
