"""Immutable scope-bound Site state intervals in the existing history transaction.

Only linked, agreeing Site projections contribute. No historical roster inference,
central evidence, or proof of continuous physical availability. Missing days and
unrepresented scopes remain Unknown. The same preservation path serves rebuild.
"""
import json
from . import availability_reports as detail
from .history_rollup import day_start, summary_since, execute, mapping
from .availability_windows import MAX_INTERVALS

KIND = 'site_availability_time_v1'
DAY = 86400
GAP = 120
MAX_NEW_DAYS = 4


def _scope(value):
    return isinstance(value, str) and len(value) == 64 and all(c in '0123456789abcdef' for c in value)


def site_meta(row):
    try:
        obj = json.loads(row['payload']).get('site_availability_evidence')
        if not isinstance(obj, dict) or not _scope(obj.get('site_scope')):
            return None
        normalized = {**dict(row), 'payload': json.dumps({'availability_evidence': obj})}
        meta = detail._meta(normalized)
        if not meta or meta['max_gap'] > GAP:
            return None
        return meta
    except (ValueError, TypeError, AttributeError, KeyError):
        return None


def groups_for(rows):
    """Preserve ambiguity at equal timestamps and all unmatched observations."""
    groups = []
    for row in sorted((r for r in rows if detail._number(r['observed_at'])), key=lambda r: (r['observed_at'], r['sample_id'])):
        t = row['observed_at']
        if not detail._number(t):
            continue
        if groups and groups[-1][0] == t:
            groups[-1] = (t, None)
        else:
            groups.append((t, site_meta(row)))
    return groups


def spans(rows, start, end):
    return _spans(groups_for(rows), start, end)


def _spans(groups, start, end):
    out = []
    for (a, x), (b, y) in zip(groups, groups[1:], strict=False):
        left, right = max(a, start), min(b, end)
        if (left >= right or not detail._linked(a, x, b, y) or
                x['site_scope'] != y['site_scope'] or x['state'] != y['state'] or
                x['state'] not in ('UP', 'DOWN')):
            continue
        state, scope = x['state'], x['site_scope']
        if out and out[-1][1] == left and out[-1][2:] == [state, scope]:
            out[-1][1] = right
        else:
            out.append([left, right, state, scope])
        if len(out) > MAX_INTERVALS:
            return None
    return out


def validate(raw, day):
    try:
        obj = json.loads(raw)
        rows = obj['spans']
        if (type(obj['schema']) is not int or obj['schema'] not in (1, 2) or
                not detail._number(obj['finalized_at']) or obj['finalized_at'] < day + DAY or
                obj['reason'] not in ('archived_evidence', 'sample_budget_exceeded', 'interval_budget_exceeded') or
                not isinstance(rows, list) or len(rows) > MAX_INTERVALS or
                (obj['reason'] != 'archived_evidence' and rows)):
            raise ValueError('invalid')
        cursor = day
        for row in rows:
            if (not isinstance(row, list) or len(row) != 4 or
                    not all(detail._number(v) for v in row[:2]) or
                    not cursor <= row[0] < row[1] <= day + DAY or
                    row[2] not in ('UP', 'DOWN') or not _scope(row[3])):
                raise ValueError('invalid')
            cursor = row[1]
        if obj['schema'] == 2:
            from .site_outage_evidence import validate as validate_edges
            if obj['reason'] != 'archived_evidence' and obj['outage_runs'] is not None:
                raise ValueError('invalid')
            validate_edges(obj['outage_runs'], day, day+DAY)
        return obj
    except (TypeError, ValueError, KeyError, AttributeError) as exc:
        raise ValueError('Invalid archived Site availability summary.') from exc


def saved(conn, ident, day, dialect='sqlite'):
    cur = execute(conn, 'SELECT stats_json FROM history_daily WHERE kind=? AND series_key=? AND day=?',
                  (KIND, ident, day), dialect)
    row = cur.fetchone()
    return validate(mapping(cur, row)['stats_json'], day) if row else None


def _build(conn, ident, day, now, dialect):
    # Bounded indexed preflight; a text match only selects candidates and
    # confers no evidence authority. Over-budget days freeze Unknown before
    # removal, even if the first bounded rows contain no Site annotation.
    args = (ident, day-GAP, day+DAY+GAP)
    base = ' FROM sensor_channel_samples WHERE sensor_key=? AND observed_at>=? AND observed_at<=?'
    pre = execute(conn, 'SELECT COUNT(*) AS n,MAX(CASE WHEN payload LIKE ? THEN 1 ELSE 0 END) AS candidate '
                  'FROM (SELECT payload'+base+' ORDER BY observed_at,sample_id LIMIT ?) bounded',
                  ('%site_availability_evidence%', *args, detail.MAX_SAMPLES+1), dialect)
    summary = mapping(pre, pre.fetchone())
    reason = 'archived_evidence'
    outage_runs = None
    if summary['n'] > detail.MAX_SAMPLES:
        result, reason = [], 'sample_budget_exceeded'
    elif not summary['candidate']:
        return None
    else:
        cur = execute(conn, 'SELECT sample_id,observed_at,payload'+base+
                      ' ORDER BY observed_at,sample_id LIMIT ?', (*args, detail.MAX_SAMPLES+1), dialect)
        rows = [mapping(cur, row) for row in cur.fetchall()]
        if len(rows) > detail.MAX_SAMPLES:
            result, reason = [], 'sample_budget_exceeded'
        else:
            groups = groups_for(rows)
            result = _spans(groups, day, day+DAY)
            if result is None:
                result, reason = [], 'interval_budget_exceeded'
            else:
                from .site_outage_evidence import build
                outage_runs = build(groups, day, day+DAY)
    return {'schema': 2, 'finalized_at': now, 'reason': reason,
            'spans': result, 'outage_runs': outage_runs}


def preserve_before_retire(read_conn, write_conn, rows, *, now, dialect='sqlite', max_new_days=MAX_NEW_DAYS):
    """Freeze before *any* affected supported row disappears, not only Site rows.

    A duplicate or unannotated observation can break Site continuity. A retiring
    pre-midnight row can affect the next day by at most GAP. Freeze the latter
    before deleting the former. Return a bounded prefix for online retirement.
    """
    cache = set()
    accepted = []
    count = 0
    cutoff = summary_since(now)
    for row in rows:
        stamp = row['observed_at']
        if row.get('sensor_type') not in detail.SUPPORTED or stamp+GAP < cutoff:
            accepted.append(row)
            continue
        ident = row['sensor_key']
        pending = []
        for day in range(int(max(day_start(stamp), cutoff)), int(day_start(stamp+GAP))+1, DAY):
            key = (ident, day)
            if key in cache:
                continue
            if saved(write_conn, ident, day, dialect) is not None:
                cache.add(key)
                continue
            value = _build(read_conn, ident, day, now, dialect)
            if value is None:
                cache.add(key)
                continue
            pending.append((day, value))
        if max_new_days is not None and count+len(pending) > max_new_days:
            break
        for day, value in pending:
            execute(write_conn, 'INSERT INTO history_daily(kind,series_key,day,device,subject,identity_json,stats_json) '
                    'VALUES(?,?,?,?,?,?,?) ON CONFLICT(kind,series_key,day) DO NOTHING',
                    (KIND, ident, day, row['device'], ident, json.dumps({'sensor_id': ident}),
                     json.dumps(value, allow_nan=False)), dialect)
            cache.add((ident, day))
            count += 1
        accepted.append(row)
    return accepted


def intervals(spans, start, end, binding):
    """Clip to requested range and current exact scope, filling all gaps Unknown."""
    out = []
    cursor = start
    for a, b, state, scope in spans:
        if not binding or scope != binding[0] or a < binding[1]:
            continue
        left, right = max(a, start, binding[1]), min(b, end)
        if left >= right:
            continue
        if cursor < left:
            out.append((cursor, left, 'UNKNOWN'))
        out.append((left, right, state))
        cursor = right
    if cursor < end:
        out.append((cursor, end, 'UNKNOWN'))
    return out
