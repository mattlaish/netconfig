"""Bounded Cisco CEF path observations (not ASIC or packet-path proof).

CISCO-CEF-MIB cefPathEntry: entPhysicalIndex, cefPrefixType, cefPrefixAddr,
cefPrefixLen, cefPathId. Preserve raw next-hop and recursive VRF octets:
MIB revisions/platforms can disagree on the meaning of path-type values.
No SET, active consistency checker, inferred VRF identity or authoritative RIB join.
"""
import ipaddress
import re
from . import snmp, site_snmp_quality as quality

ADAPTER = 'cisco_cef_path_v1'
BASE = '1.3.6.1.4.1.9.9.492.1.1.5.1'
MAX_ROWS = 32
COLUMNS = {2: 'path_type', 3: 'ifindex', 4: 'next_hop_hex', 5: 'recursive_vrf_hex'}


def cisco_oid(value):
    return isinstance(value, str) and bool(re.fullmatch(r'\.?1\.3\.6\.1\.4\.1\.9(?:\.(?:0|[1-9][0-9]{0,9})){1,32}', value)) and all(int(v) <= 2**32-1 for v in value.lstrip('.').split('.'))


def parse_index(index):
    if not isinstance(index, str) or len(index) > 160 or not re.fullmatch(r'(?:0|[1-9][0-9]{0,9})(?:\.(?:0|[1-9][0-9]{0,9}))*', index):
        raise ValueError('Invalid CEF index')
    parts = list(map(int, index.split('.')))
    if len(parts) < 5:
        raise ValueError('Truncated CEF index')
    module, family, n = parts[:3]
    if family not in (1, 2) or n != {1: 4, 2: 16}[family] or len(parts) != n+5 or not 1 <= module < 2**31:
        raise ValueError('Invalid CEF prefix index')
    octets = parts[3:3+n]
    prefix, path_id = parts[-2:]
    if any(v > 255 for v in octets) or not 1 <= path_id < 2**31:
        raise ValueError('Invalid CEF index components')
    net = ipaddress.ip_network(f'{ipaddress.ip_address(bytes(octets))}/{prefix}', strict=True)
    return dict(module_index=module, destination_prefix=str(net), path_id=path_id)


def _integer(v, low, high):
    if type(v) is not int or not low <= v <= high:
        raise ValueError('Invalid CEF integer')
    return v


def _hex(v, limit):
    if not isinstance(v, str) or len(v) > limit*2 or not re.fullmatch(r'(?:[0-9a-f]{2})*', v):
        raise ValueError('Invalid CEF octets')
    return bytes.fromhex(v)


def validate(proof):
    if not isinstance(proof, dict) or set(proof) != {'adapter', 'state', 'rows', 'sysobjectid'} or proof['adapter'] != ADAPTER:
        raise ValueError('Invalid FIB proof')
    rows = proof['rows']
    if not isinstance(rows, list) or len(rows) > MAX_ROWS:
        raise ValueError('Invalid CEF row budget')
    if proof['state'] == 'unavailable':
        if rows or proof['sysobjectid'] != '':
            raise ValueError('Unavailable CEF proof cannot assert rows')
        return proof
    if proof['state'] != 'observed' or not rows or not cisco_oid(proof['sysobjectid']):
        raise ValueError('Missing positive Cisco evidence')
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or set(row) != {'index', 'module_index', 'destination_prefix', 'path_id', *COLUMNS.values()}:
            raise ValueError('Invalid CEF row')
        parsed = parse_index(row['index'])
        if row['index'] in seen or any(type(row[k]) is not type(v) or row[k] != v for k, v in parsed.items()):
            raise ValueError('Conflicting CEF index')
        seen.add(row['index'])
        _integer(row['path_type'], 1, 9)
        _integer(row['ifindex'], 0, 2**31-1)
        hop = _hex(row['next_hop_hex'], 16)
        if len(hop) not in (0, ipaddress.ip_network(row['destination_prefix']).max_prefixlen//8) and hop != b'\x00':
            raise ValueError('Invalid CEF next-hop length')
        _hex(row['recursive_vrf_hex'], 31)
    return proof


def collect(host, kwargs, walk):
    """Only fixed read-only columns in the caller's authenticated view.

    Equal row sets are a positive bounded observation, not atomicity or a
    complete FIB inventory; empty, overflow and inconsistent rows are Unknown.
    """
    unavailable = dict(adapter=ADAPTER, state='unavailable', rows=[], sysobjectid='')
    try:
        oid = snmp.SYS['sysObjectID']
        pairs = snmp.get_oids(host, [oid], **kwargs)
        if len(pairs) != 1 or pairs[0][0].lstrip('.') != oid.lstrip('.') or not cisco_oid(pairs[0][1]):
            quality.record('cisco_cef','missing_identity',replace=True)
            return unavailable
        sysobjectid = pairs[0][1]
        columns = {}
        for col, name in COLUMNS.items():
            root = f'{BASE}.{col}'
            values = {}
            for key, value in walk(host, root, MAX_ROWS, kwargs, raw_values=True):
                if not key.startswith(root+'.'):
                    raise ValueError('Out-of-scope CEF column')
                idx = key[len(root)+1:]
                parse_index(idx)
                if idx in values:
                    raise ValueError('Duplicate CEF column')
                if col in (4, 5):
                    if not isinstance(value, bytes):
                        raise ValueError('CEF address/VRF must be octets')
                    value = value.hex()
                values[idx] = value
            columns[name] = values
        indexes = set(columns['path_type'])
        if not indexes or any(set(v) != indexes for v in columns.values()):
            quality.record('cisco_cef','empty_unproven' if not any(columns.values()) else 'invalid_or_incomplete',replace=True)
            return unavailable
        rows = [dict(index=i, **parse_index(i), **{k: v[i] for k, v in columns.items()}) for i in sorted(indexes)]
        return validate(dict(adapter=ADAPTER, state='observed', rows=rows, sysobjectid=sysobjectid))
    except (ValueError, TypeError, KeyError, OverflowError, snmp.SNMPError, OSError) as exc:
        quality.record('cisco_cef',quality.failure_reason(exc),replace=True)
        return unavailable


def rib_tuple_coobservations(evidence):
    """Compare raw tuples within ONE already validated, mapped route receipt.

    A matching tuple is not a native-VRF binding, route selection, verified
    ASIC installation or packet trace. Multiple reported RIB rows with the
    same tuple (e.g. different policy OIDs) are explicitly ambiguous.
    """
    from . import site_route_evidence as route
    route.validate(evidence, positive_only=evidence.get('projection')=='positive_resources_v1')
    proof=evidence.get('vendor_fib')
    if not proof or proof['state']!='observed':
        return {}
    from collections import defaultdict
    by_tuple=defaultdict(list)
    for row in evidence['rows']:
        if row['type']==4 and row['next_hop'] and row['ifindex']>0:
            by_tuple[(row['destination_prefix'], row['next_hop'], row['ifindex'])].append(row['index'])
    result={}
    for row in proof['rows']:
        result[row['index']]=entry=dict(state='tuple_not_comparable', matching_rib_rows=None, rib_index='')
        raw=bytes.fromhex(row['next_hop_hex'])
        net=ipaddress.ip_network(row['destination_prefix'])
        if len(raw)!=net.max_prefixlen//8 or row['ifindex']==0:
            continue
        hop=ipaddress.ip_address(raw)
        if hop.is_unspecified:
            continue
        matches=by_tuple.get((str(net),str(hop),row['ifindex']), [])
        entry['matching_rib_rows']=len(matches)
        if len(matches)==1:
            entry.update(state='exact_tuple_coobserved_not_forwarding_proof',rib_index=matches[0])
        elif matches:
            entry['state']='ambiguous_reported_rib_tuple'
        else:
            entry['state']='no_matching_tuple_in_returned_rib_rows'
    return result
