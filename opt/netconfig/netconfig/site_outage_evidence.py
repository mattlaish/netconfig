"""Independent Site detection/recovery evidence, not SLA time or alert authority.

Linked observations only. Day ownership follows the right endpoint. A missing,
ambiguous, out-of-scope or legacy chain cannot prove a completed outage.
"""
from . import availability_reports as detail
from . import availability_continuity as continuity

MAX_RUNS = continuity.MAX_RUNS
MAX_EVENTS = 200
STATES = ('UP', 'DOWN')


def build(groups, start, end):
    runs = []
    for (a, x), (b, y) in zip(groups, groups[1:], strict=False):
        if (not start <= b < end or not detail._linked(a, x, b, y) or
                x['site_scope'] != y['site_scope'] or
                x['state'] not in STATES or y['state'] not in STATES):
            continue
        scope = x['site_scope']
        left, right = continuity.endpoint(a, x), continuity.endpoint(b, y)
        if (runs and runs[-1][0] == scope and runs[-1][2] == left and
                runs[-1][1][2] == left[2] == right[2]):
            runs[-1][2] = right
        else:
            runs.append([scope, left, right])
            if len(runs) > MAX_RUNS:
                return None
    return runs


def validate(runs, start, end):
    if runs is None:
        return None
    if not isinstance(runs, list) or len(runs) > MAX_RUNS:
        raise ValueError('Invalid Site outage evidence.')
    previous = None
    for run in runs:
        if (not isinstance(run, list) or len(run) != 3 or
                not isinstance(run[0], str) or len(run[0]) != 64 or
                any(c not in '0123456789abcdef' for c in run[0])):
            raise ValueError('Invalid Site outage evidence.')
        scope, left, right = run
        continuity.validate([[left, right]], start, end)
        if (left[0] < start - 120 or
                (left[2] != right[2] and right[0]-left[0] > 120) or
                (previous is not None and
                 (left[0] < previous[2][0] or
                  (left[0] == previous[2][0] and
                   (scope != previous[0] or left != previous[2]))))):
            raise ValueError('Invalid Site outage evidence order.')
        previous = run
    return runs


def summarize(days, binding, start, end):
    """Return detection-to-detection events only for exact connected edges.

    A complete event is an observed UP->DOWN and DOWN->UP linked by the
    same endpoint chain, not a continuous physical outage. A censored chain
    records known detection points without asserting a start/end or duration.
    Baseline agreeing-pair SLA seconds are never adjusted here.
    """
    last = None
    episode = None
    events = []
    count = complete = 0
    detection_seconds = 0.
    evidence_days = missing_days = 0

    def finish(reason, recovery=None):
        nonlocal episode, count, complete, detection_seconds
        if episode is None:
            return
        event = {**episode, 'recovery_observed_at': recovery, 'boundary': reason,
                 'detection_seconds': None}
        if episode['failure_observed_at'] is not None and recovery is not None:
            event['detection_seconds'] = recovery - episode['failure_observed_at']
            event['boundary'] = 'linked_detection_recovery'
            complete += 1
            detection_seconds += event['detection_seconds']
        count += 1
        if len(events) < MAX_EVENTS:
            events.append(event)
        episode = None

    for day in days:
        runs = validate(day['runs'], day['day'], day['end'])
        if runs is None:
            missing_days += 1
            finish('missing_evidence')
            last = None
            continue
        evidence_days += 1
        for scope, left, right in runs:
            a, _, x = left
            b, _, y = right
            if (not binding or scope != binding[0] or a < binding[1] or
                    a < start or b >= end):
                # Never infer a clipped transition or stitch past an identity.
                finish('scope_or_period_boundary')
                last = None
                continue
            if last != (scope, left):
                finish('disconnected_evidence')
            if x == 'UP' and y == 'DOWN':
                finish('disconnected_evidence')
                episode = {'event_id': right[1], 'failure_observed_at': b, 'last_up_at': a,
                           'first_down_at': b, 'last_down_at': b}
            elif x == 'DOWN':
                if episode is None:
                    episode = {'event_id': None, 'failure_observed_at': None, 'last_up_at': None,
                               'first_down_at': a, 'last_down_at': a}
                if y == 'DOWN':
                    episode['last_down_at'] = b
                else:
                    episode['last_down_at'] = a
                    finish('left_censored', b)
            last = (scope, right)
    finish('right_censored')
    return {'events': events, 'event_count': count, 'completed_count': complete,
            'incomplete_count': count-complete, 'events_truncated': count>len(events),
            'detection_seconds': detection_seconds,
            'mean_detection_recovery_seconds': detection_seconds/complete if complete else None,
            'evidence_days': evidence_days, 'missing_evidence_days': missing_days,
            'method': 'exact linked Site detection-to-detection estimates; not physical proof'}
