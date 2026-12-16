"""INV-06 transient comparison of administrator-supplied normalized records.
No provider access, persistence, discovery, allocation or update authority.
"""
import csv
import io
import ipaddress
import re
from datetime import datetime, timezone

MAX_BYTES = 16384
MAX_ROWS = 100
HEADER = ['kind', 'address', 'hostname']


def parse_review(text, captured, source, now):
    if not isinstance(text, str) or len(text.encode('utf-8')) > MAX_BYTES:
        raise ValueError('Review input exceeds the permitted size.')
    if not isinstance(source, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9 ._-]{0,79}', source):
        raise ValueError('Enter a non-secret source label (1–80 characters).')
    if not isinstance(captured, str) or not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z', captured):
        raise ValueError('Enter the reported capture time in UTC (YYYY-MM-DDTHH:MM:SSZ).')
    try:
        stamp = datetime.strptime(captured, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)
    except ValueError:
        raise ValueError('Invalid reported capture time.') from None
    if stamp.timestamp() > now or stamp.year < 2000:
        raise ValueError('Reported capture time must not be future or before 2000.')
    if any(ord(c) < 32 and c not in '\r\n' for c in text) or '\x7f' in text:
        raise ValueError('Invalid control character in review input.')
    rows = []
    seen = set()
    try:
        reader = csv.reader(io.StringIO(text, newline=''), strict=True)
        if next(reader, None) != HEADER:
            raise ValueError('Expected exact CSV header: kind,address,hostname.')
        for index, fields in enumerate(reader, 1):
            if index > MAX_ROWS:
                raise ValueError('At most 100 input rows per review.')
            if len(fields) != 3:
                raise ValueError(f'Invalid review row {index}.')
            kind, address, hostname = fields
            if kind not in ('DHCP', 'A', 'AAAA') or len(address) > 64 or '%' in address:
                raise ValueError(f'Invalid kind or address at row {index}.')
            try:
                addr = ipaddress.ip_address(address)
            except ValueError:
                raise ValueError(f'Invalid address at row {index}.') from None
            if addr.is_multicast or addr.is_unspecified or getattr(addr, 'ipv4_mapped', None) or (kind == 'A' and addr.version != 4) or (kind == 'AAAA' and addr.version != 6):
                raise ValueError(f'Invalid address family or address at row {index}.')
            name = hostname.removesuffix('.').lower()
            if len(name) > 253 or not all(re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?', part) for part in name.split('.')):
                raise ValueError(f'Invalid hostname at row {index}.')
            key = (kind, str(addr), name)
            if key in seen:
                raise ValueError(f'Duplicate normalized row {index}.')
            seen.add(key)
            rows.append(key)
    except csv.Error:
        raise ValueError('Invalid CSV input.') from None
    if not rows:
        raise ValueError('Supply at least one data row.')
    return rows


def compare_rows(rows, current, history, state):
    """Compare supplied rows only. No absent-address or live-usage inference."""
    grouped = {}
    for kind, address, name in rows:
        entry = grouped.setdefault(address, {'DHCP': set(), 'A': set(), 'AAAA': set()})
        entry[kind].add(name)
    result = []
    for address, names in grouped.items():
        dhcp = names['DHCP']
        dns = names['A'] | names['AAAA']
        if len(dhcp) > 1:
            relationship = 'Multiple supplied DHCP names — review'
        elif not dhcp or not dns:
            relationship = 'One source type only — Unknown'
        elif dhcp == dns:
            relationship = 'Supplied names agree — not live verification'
        else:
            relationship = 'Supplied names differ — review'
        record = current.get(address)
        result.append({'address': address, 'dhcp': sorted(dhcp), 'dns': sorted(dns),
                       'relationship': relationship, 'local_state': state(record) if record else ('Cancelled history only' if address in history else 'Unknown (no local record)'),
                       'actual_use': 'Unknown'})
    return result
