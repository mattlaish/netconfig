"""Positive RFC 4382 route-target policy observations, never leak proof.

Keep exact native VRF indexes and RT octets; do not map operator labels to
native VRFs or equate binary and text encodings. Only active import/export
rows in one authenticated SNMP view can form a policy candidate. An absent
or incomplete table has no negative authority.
"""
import re
import ipaddress
from . import snmp, site_snmp_quality as quality
from collections import defaultdict

BASE = '1.3.6.1.2.1.10.166.11.1.2.3.1'
MAX_ROWS = 64
MAX_RELATIONS = 256


def parse_index(index):
    if not isinstance(index, str) or len(index) > 160 or not re.fullmatch(r'(?:0|[1-9][0-9]{0,9})(?:\.(?:0|[1-9][0-9]{0,9}))*', index):
        raise ValueError('Invalid RT index')
    parts = list(map(int, index.split('.')))
    n = parts[0]
    if not 1 <= n <= 31 or len(parts) != n + 3 or any(v > 255 for v in parts[1:n+1]) or not 1 <= parts[-2] <= 2**32-1 or parts[-1] not in (1, 2, 3):
        raise ValueError('Invalid RT index fields')
    name = bytes(parts[1:n+1])
    # Limited, unambiguous native identifiers. No lossy decoding or aliasing.
    if not re.fullmatch(rb'[A-Za-z0-9_.:/-]{1,31}', name):
        raise ValueError('Unsupported native VRF identifier')
    return dict(native_vrf=name.decode('ascii'), rt_index=parts[-2], direction=parts[-1])


def target_octets(value):
    if not isinstance(value, bytes):
        raise ValueError('RT must retain OCTET STRING bytes')
    if len(value) == 8 and value[0] in (0, 1, 2) and value[1] == 2:
        return value.hex()
    # RFC 4382 examples use text. Preserve exactly, never normalize to an
    # extended-community encoding or infer AS2/AS4 type from the string.
    if 1 <= len(value) <= 64 and re.fullmatch(rb'[0-9.]{1,15}:[0-9]{1,10}', value):
        administrator, number = value.decode('ascii').split(':')
        assigned = int(number)
        if '.' in administrator:
            ipaddress.IPv4Address(administrator)
            if assigned > 65535:
                raise ValueError('Invalid textual RT local administrator')
        else:
            if int(administrator) > 2**32-1 or assigned > (65535 if int(administrator)>65535 else 2**32-1):
                raise ValueError('Invalid textual RT administrator')
        return value.hex()
    raise ValueError('Unsupported RT encoding')


def validate(proof):
    if not isinstance(proof, dict) or set(proof) != {'state', 'rows'} or proof['state'] not in {'observed', 'unavailable'}:
        raise ValueError('Invalid RT proof')
    rows = proof['rows']
    if not isinstance(rows, list) or len(rows) > MAX_ROWS or bool(rows) != (proof['state'] == 'observed'):
        raise ValueError('Invalid RT rows')
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or set(row) != {'index', 'native_vrf', 'rt_index', 'direction', 'target_hex', 'status'}:
            raise ValueError('Invalid RT row')
        parsed = parse_index(row['index'])
        if row['index'] in seen or any(type(row[k]) is not type(v) or row[k] != v for k, v in parsed.items()):
            raise ValueError('Conflicting RT index')
        seen.add(row['index'])
        if type(row['status']) is not int or not 1 <= row['status'] <= 6:
            raise ValueError('Invalid RT status')
        raw = row['target_hex']
        if not isinstance(raw, str) or not re.fullmatch(r'(?:[0-9a-f]{2}){1,64}', raw) or target_octets(bytes.fromhex(raw)) != raw:
            raise ValueError('Invalid RT octets')
    return proof


def collect(host, kwargs, walk):
    """Read only fixed columns, preserving raw bytes. No authoritative empty."""
    unavailable = dict(state='unavailable', rows=[])
    try:
        columns = []
        for col in (4, 6):
            root = f'{BASE}.{col}'
            values = {}
            for oid, value in walk(host, root, MAX_ROWS, kwargs, raw_values=True):
                if not oid.startswith(root + '.'):
                    raise ValueError('Out-of-scope RT column')
                idx = oid[len(root)+1:]
                parse_index(idx)
                if idx in values:
                    raise ValueError('Duplicate RT column')
                values[idx] = target_octets(value) if col == 4 else value
            columns.append(values)
        targets, statuses = columns
        if not targets or set(targets) != set(statuses):
            quality.record('route_targets','empty_unproven' if not targets and not statuses else 'invalid_or_incomplete',replace=True)
            return unavailable
        return validate(dict(state='observed', rows=[dict(index=i, **parse_index(i), target_hex=targets[i], status=statuses[i]) for i in sorted(targets)]))
    except (ValueError, TypeError, KeyError, OverflowError, snmp.SNMPError, OSError) as exc:
        quality.record('route_targets',quality.failure_reason(exc),replace=True)
        # Optional unsupported or timed-out MIB: no fabricated negative result.
        return unavailable


def relations(proof):
    """Bounded directional policy matches within one view/sample, not routes."""
    validate(proof)
    exports, imports = defaultdict(set), defaultdict(set)
    for row in proof['rows']:
        if row['status'] != 1:
            continue
        if row['direction'] in (2, 3):
            exports[row['target_hex']].add(row['native_vrf'])
        if row['direction'] in (1, 3):
            imports[row['target_hex']].add(row['native_vrf'])
    result = []
    for target in sorted(set(exports) & set(imports)):
        for origin in sorted(exports[target]):
            for destination in sorted(imports[target]):
                if origin == destination:
                    continue
                if len(result) >= MAX_RELATIONS:
                    return dict(state='budget_exceeded', relations=[])
                result.append(dict(source_native_vrf=origin, destination_native_vrf=destination, target_hex=target, state='reported_rt_policy_match_not_leak_proof'))
    return dict(state=proof['state'], relations=result)
