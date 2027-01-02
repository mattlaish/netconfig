"""Bounded, identity-linked reliability fragments retained with daily SLA.

An edge belongs to the calendar day of its right observation. Same-state
edges are compressed only when their exact endpoints match. No raw values,
credentials, or synthetic observations are retained. Missing/legacy days
break continuity rather than reconstructing failures from daily seconds.
"""
import hashlib
import json

from . import availability_reports as detail

MAX_RUNS = 512
STATES = ('UP', 'DOWN')


def endpoint(stamp, meta):
    digest = hashlib.sha256(json.dumps([stamp, {k:meta[k] for k in ('sample_id','previous','identity','device_binding','max_gap','state')}], sort_keys=True,
                                       separators=(',', ':'), allow_nan=False).encode()).hexdigest()
    return [stamp, digest, meta['state']]


def build(rows, start, end, pauses):
    """Return compressed linked edges or None when the evidence budget fails."""
    groups = detail._groups(rows)
    ordered = sorted(pauses)
    pos = 0
    runs = []
    for (a, x), (b, y) in zip(groups, groups[1:], strict=False):
        if not start <= b < end:
            continue
        while pos < len(ordered) and ordered[pos][1] <= a:
            pos += 1
        if (not detail._linked(a, x, b, y) or x['state'] not in STATES or
                y['state'] not in STATES or (pos < len(ordered) and ordered[pos][0] < b)):
            continue
        left, right = endpoint(a, x), endpoint(b, y)
        if (runs and runs[-1][1] == left and
                runs[-1][0][2] == left[2] == right[2]):
            runs[-1][1] = right
        else:
            runs.append([left, right])
            if len(runs) > MAX_RUNS:
                return None
    return runs


def validate(runs, start, end):
    if runs is None:
        return None
    if not isinstance(runs, list) or len(runs) > MAX_RUNS:
        raise ValueError('Invalid archived reliability fragments.')
    previous = None
    for run in runs:
        if not isinstance(run, list) or len(run) != 2:
            raise ValueError('Invalid archived reliability fragments.')
        for point in run:
            if (not isinstance(point, list) or len(point) != 3 or
                    not detail._number(point[0]) or point[0] < 0 or
                    not isinstance(point[1], str) or len(point[1]) != 64 or
                    any(c not in '0123456789abcdef' for c in point[1]) or
                    point[2] not in STATES):
                raise ValueError('Invalid archived reliability endpoint.')
        left, right = run
        if (not left[0] < right[0] or not start <= right[0] < end or
                left[0] < start - 259200 or
                (previous is not None and (left[0] < previous[0] or
                 (left[0] == previous[0] and left != previous)))):
            raise ValueError('Invalid archived reliability interval.')
        if left[2] != right[2] and right[0] - left[0] > 259200:
            raise ValueError('Invalid archived reliability transition.')
        previous = right
    return runs


def summarize(days, start, end):
    """Stitch exact endpoints, not adjacent days or equal state labels.

    A completed repair and its preceding operating interval are committed only
    on an observed recovery. Censored, missing and paused chains contribute
    neither a failure count nor an invented duration.
    """
    last = failed = recovered = prior_up = None
    repairs = []
    operating = []
    evidence_days = 0
    for day in days:
        runs = validate(day.get('reliability_fragments'), day['day'], day['end'])
        if runs is None:
            last = failed = recovered = prior_up = None
            continue
        evidence_days += 1
        for left, right in runs:
            a, _, x = left
            b, _, y = right
            if left != last:
                failed = recovered = prior_up = None
            last = right
            if a < start or b > end:
                failed = recovered = prior_up = None
                continue
            if x == 'UP' and y == 'DOWN':
                failed = b
                prior_up = b - recovered if recovered is not None else None
            elif x == 'DOWN' and y == 'UP':
                if failed is not None:
                    repairs.append(b - failed)
                    if prior_up is not None:
                        operating.append(prior_up)
                    recovered = b
                else:
                    recovered = None
                failed = prior_up = None
    return {'completed_failures':len(repairs),
            'completed_operating_intervals':len(operating),
            'mttr_seconds':sum(repairs)/len(repairs) if repairs else None,
            'mtbf_seconds':sum(operating)/len(operating) if operating else None,
            'repair_seconds':sum(repairs), 'operating_seconds':sum(operating),
            'fragment_days':evidence_days, 'missing_fragment_days':len(days)-evidence_days,
            'method':'linked detection-to-detection estimates; incomplete, paused and legacy chains excluded'}
