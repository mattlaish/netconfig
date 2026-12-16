"""Transient review of administrator-supplied product support dates.

No device identity or data retrieval, catalog storage, advisory lookup, version
range inference, or assertion of actual support status. Exact text only.
"""
import csv
import io
from datetime import date

MAX_BYTES = 16384
MAX_ROWS = 100
PRODUCT_HEADER = ('vendor', 'model', 'release')
REFERENCE_HEADER = (*PRODUCT_HEADER, 'source', 'reported_date', 'review_until', 'support_end')


def _text(value, limit=80):
    if (not value or len(value) > limit or value != value.strip()
            or not value[0].isalnum()
            or not all(c.isalnum() or c in ' ._()+-' for c in value)):
        raise ValueError('Invalid product descriptor or source label.')
    return value


def _date(value):
    try:
        parsed = date.fromisoformat(value)
        if parsed.isoformat() != value:
            raise ValueError
        return parsed
    except (ValueError, TypeError):
        raise ValueError('Dates must use YYYY-MM-DD.') from None


def _rows(text, header, *, allow_empty=False):
    if not isinstance(text, str) or not text or len(text.encode('utf-8')) > MAX_BYTES:
        raise ValueError('CSV input exceeds the allowed size or is empty.')
    try:
        reader = csv.reader(io.StringIO(text.removeprefix('\ufeff'), newline=''), strict=True)
        if tuple(next(reader, ())) != header:
            raise ValueError('Unexpected CSV header.')
        count = 0
        for row in reader:
            count += 1
            if count > MAX_ROWS:
                raise ValueError('Each CSV may contain at most 100 data rows.')
            if len(row) != len(header):
                raise ValueError('Unexpected CSV column count.')
            yield row
        if not count and not allow_empty:
            raise ValueError('At least one data row is required.')
    except csv.Error:
        raise ValueError('Malformed CSV input.') from None


def review(products, references, today):
    """Return an exact-key comparison using the supplied UTC review date.

    All inputs are unverified statements, not device or vendor authority.
    A date is the reported *last* supported day. Never infer from silence.
    Conflicting, missing or stale matching references suppress conclusions.
    """
    if type(today) is not date:
        raise ValueError('Invalid review date.')
    keys = []
    seen_products = set()
    for row in _rows(products, PRODUCT_HEADER):
        key = tuple(_text(value) for value in row)
        if key in seen_products:
            raise ValueError('Duplicate product descriptor.')
        seen_products.add(key)
        keys.append(key)
    groups = {}
    seen_refs = set()
    for row in _rows(references, REFERENCE_HEADER, allow_empty=True):
        key = tuple(_text(value) for value in row[:3])
        source = _text(row[3])
        reported = _date(row[4])
        review_until = _date(row[5])
        end = _date(row[6]) if row[6] else None
        if reported > today or review_until < reported:
            raise ValueError('Invalid reported date or review window.')
        identity = (key, source, reported, review_until, end)
        if identity in seen_refs:
            raise ValueError('Duplicate reference row.')
        seen_refs.add(identity)
        groups.setdefault(key, []).append({'source': source, 'reported_date': reported.isoformat(),
            'review_until': review_until.isoformat(), 'support_end': end.isoformat() if end else None,
            'stale': today > review_until})
    result = []
    for key in keys:
        refs = groups.get(key, [])
        dates = {r['support_end'] for r in refs if r['support_end'] is not None}
        end = None
        days = None
        if not refs:
            state = 'No exact supplied reference'
        elif len(dates) > 1:
            state = 'Supplied dates disagree'
        elif any(r['stale'] for r in refs):
            state = 'Supplied review window expired'
        elif any(r['support_end'] is None for r in refs):
            state = 'Supplied support date missing'
        else:
            end = next(iter(dates))
            days = (_date(end) - today).days
            state = ('Past supplied support date' if days < 0 else
                     'On supplied last supported date' if days == 0 else 'Before supplied support date')
        result.append({'vendor': key[0], 'model': key[1], 'release': key[2],
                       'references': refs, 'comparison': state, 'support_end': end,
                       'days_to_supplied_end': days, 'actual_support': 'Unknown'})
    return {'as_of_utc': today.isoformat(), 'rows': result,
            'unmatched_reference_rows': sum(len(v) for k, v in groups.items() if k not in seen_products),
            'reference_count': len(seen_refs)}
