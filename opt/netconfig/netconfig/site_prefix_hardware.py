"""Offline Cisco NX-OS line-card forwarding report decoder.

Only the bounded IPv4 `show forwarding route` table format documented in
Cisco document 213908 is supported. Input bytes are NOT authenticated. This
module never sends a command, imports evidence into the live store, or changes
hardware_fib. A report is a candidate for future trusted collection, not proof.
"""
import argparse
import hashlib
import ipaddress
import json
import re
import sys

MAX_BYTES = 65536
MAX_ROWS = 128
MAX_SLOTS = 32
_ADAPTER = 'cisco_nxos_linecard_ipv4_offline_v1'
_NAME = re.compile(r'[A-Za-z0-9_.:-]{1,64}')
_SEPARATOR = re.compile(r'-{3,}\+-{3,}\+-{3,}\+-{3,}')
_HEADER = re.compile(r'Prefix\s*\|\s*Next-hop\s*\|\s*Interface\s*\|\s*Labels')
_ROW = re.compile(r'(\S+)\s+(\S+)\s+([A-Za-z][A-Za-z0-9/.-]{0,63})')


def decode(raw, *, prefix, vrf):
    """Decode exact-prefix, exact-VRF, positive per-slot rows only.

    Reject a different prefix (including longest-prefix matches), missing
    context, unsupported labels/recursive paths, incomplete tables, duplicates,
    control sequences and overflow. No negative evidence or all-slot coverage.
    Caller must supply command body without prompt/echo. No trust in caller VRF.
    """
    if not isinstance(raw, bytes) or not 0 < len(raw) <= MAX_BYTES:
        raise ValueError('Invalid report size')
    if not isinstance(prefix, str) or len(prefix) > 32:
        raise ValueError('Invalid requested IPv4 prefix')
    network = ipaddress.IPv4Network(prefix, strict=True)
    if str(network) != prefix or not isinstance(vrf, str) or not _NAME.fullmatch(vrf):
        raise ValueError('Invalid requested prefix or VRF')
    if any(b not in (9, 10, 13) and not 32 <= b <= 126 for b in raw):
        raise ValueError('Invalid report character')
    text = raw.decode('ascii').replace('\r\n', '\n')
    if '\r' in text:
        raise ValueError('Invalid line ending')
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    rows, slots, seen = [], set(), set()
    i = 0
    while i < len(lines):
        slot_match = re.fullmatch(r'slot\s+([1-9][0-9]{0,3})', lines[i])
        if not slot_match or i+6 >= len(lines):
            raise ValueError('Missing complete line-card table')
        slot = int(slot_match[1])
        if slot in slots or len(slots) >= MAX_SLOTS:
            raise ValueError('Duplicate slot or slot budget exceeded')
        slots.add(slot)
        if (not re.fullmatch(r'={3,}', lines[i+1])
                or lines[i+2] != f'IPv4 routes for table {vrf}/base'
                or lines[i+3] != "'*' denotes recursive route"
                or not _SEPARATOR.fullmatch(lines[i+4])
                or not _HEADER.fullmatch(lines[i+5])
                or not _SEPARATOR.fullmatch(lines[i+6])):
            raise ValueError('Unexpected VRF or line-card table header')
        i += 7
        start = len(rows)
        while i < len(lines) and not lines[i].startswith('slot '):
            match = _ROW.fullmatch(lines[i])
            if not match or match[1] != prefix:
                raise ValueError('Unexpected row or non-exact prefix')
            hop = match[2]
            if hop != 'Attached' and str(ipaddress.IPv4Address(hop)) != hop:
                raise ValueError('Invalid next hop')
            iface = match[3]
            # Restrict v1 to physical Ethernet paths; other interface types,
            # drops, recursive markers and label columns are not interpreted.
            if not re.fullmatch(r'(?:Ethernet|Eth)[1-9][0-9]*(?:/[0-9]+){1,3}(?:\.[0-9]+)?', iface):
                raise ValueError('Unsupported interface')
            key = (slot, hop, iface)
            if key in seen or len(rows) >= MAX_ROWS:
                raise ValueError('Duplicate row or row budget exceeded')
            seen.add(key)
            rows.append(dict(slot=slot, destination_prefix=prefix, next_hop=hop, interface=iface))
            i += 1
        if len(rows) == start:
            raise ValueError('Empty slot is not negative evidence')
    if not rows:
        raise ValueError('No positive rows')
    return dict(adapter=_ADAPTER, requested_prefix=prefix, reported_vrf=vrf,
                report_sha256=hashlib.sha256(raw).hexdigest(),
                report_state='positive_linecard_report', source_authentication='not_verified',
                coverage='reported_slots_only', hardware_fib='unverified',
                packet_forwarding='unverified', rows=rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description='Offline NX-OS report decoder; no authenticated hardware proof.')
    parser.add_argument('--prefix', required=True)
    parser.add_argument('--vrf', required=True)
    args = parser.parse_args(argv)
    try:
        result = decode(sys.stdin.buffer.read(MAX_BYTES+1), prefix=args.prefix, vrf=args.vrf)
    except ValueError:
        print('Unsupported, incomplete, or mismatched report; no hardware assertion.', file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == '__main__':
    sys.exit(main())
