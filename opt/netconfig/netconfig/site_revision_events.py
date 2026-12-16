"""Read-only historical episode grouping over existing saved contract evidence.

No change to SLA denominators, policy authority, monitoring or alert delivery.
Sensor detection chains may cross only contiguous revisions of the same bound
identity. Composite intervals are observed Down coverage, not detection or
physical recovery attestations.
"""
from . import site_outage_evidence as linked

MAX_DISPLAY_EVENTS = 200


def _append_group(groups, key, revision, start, end, value):
    series = groups.setdefault(key, [])
    if series and series[-1]['end'] == start:
        group = series[-1]
        group['end'] = end
    else:
        group = {'start': start, 'end': end, 'revisions': [], 'parts': []}
        series.append(group)
    group['revisions'].append(revision)
    group['parts'].append(value)


def record_sensor(groups, revision, item, binding, start, end, days):
    if not item['id'] or not binding[0]:
        return
    key = (item['id'], binding[0], binding[1], item['device'],
           item['sensor_type'], item['resource'])
    _append_group(groups, key, revision, start, end, days)


def _days(parts):
    # An archived full-day record can be returned by multiple revisions.
    # Reuse identical records exactly once. A missing or conflicting copy
    # is not proof; do not silently choose the more favorable copy.
    by_range = {}
    for part in parts:
        for day in part:
            key = (day['day'], day['end'])
            if key in by_range and by_range[key] != day['runs']:
                by_range[key] = None
            elif key not in by_range:
                by_range[key] = day['runs']
    return [{'day': a, 'end': b, 'runs': runs}
            for (a, b), runs in sorted(by_range.items())]


def sensor_history(groups):
    remaining = MAX_DISPLAY_EVENTS
    result = []
    for key, series in groups.items():
        ident, scope, since, device, kind, resource = key
        for group in series:
            days = _days(group['parts'])
            evidence = linked.summarize(days, (scope, since),
                                        group['start'], group['end'])
            # Day fragments depend on raw/archive representation. Expose
            # missing evidence, not a count of implementation partitions.
            missing = evidence.pop('missing_evidence_days') > 0
            evidence.pop('evidence_days')
            evidence['missing_evidence'] = missing
            evidence['events'] = evidence['events'][:remaining]
            remaining -= len(evidence['events'])
            evidence['events_truncated'] = evidence['event_count'] > len(evidence['events'])
            result.append({'id': ident, 'device': device, 'sensor_type': kind,
                           'resource': resource, 'binding': scope, 'member_since': since,
                           'start': group['start'], 'end': group['end'],
                           'revisions': group['revisions'], 'outage_evidence': evidence})
    return result


def record_service(groups, revision, service_id, members, start, end, spans):
    # A stable service ID alone is insufficient: its required member set
    # and each exact evidence binding must remain the same.
    key = (service_id, tuple(sorted(members)))
    _append_group(groups, key, revision, start, end, spans)


def service_history(groups):
    remaining = MAX_DISPLAY_EVENTS
    result = {}
    for (service_id, members), series in groups.items():
        entry = result.setdefault(service_id, {'groups': [], 'observed_down_seconds': 0.,
                                                'event_count': 0, 'events': [],
                                                'events_truncated': False})
        for group in series:
            spans = []
            cursor = group['start']
            for part in group['parts']:
                for a, b, state in part:
                    if a != cursor or not a < b <= group['end'] or state not in ('UP','DOWN','UNKNOWN','PAUSED'):
                        raise ValueError('Invalid composite episode partition.')
                    if spans and spans[-1][2] == state:
                        spans[-1] = (spans[-1][0], b, state)
                    else:
                        spans.append((a, b, state))
                    cursor = b
            if cursor != group['end']:
                raise ValueError('Incomplete composite episode partition.')
            meta = {'start': group['start'], 'end': group['end'],
                    'revisions': group['revisions'], 'required_sensors': [x[0] for x in members]}
            entry['groups'].append(meta)
            for i, (a, b, state) in enumerate(spans):
                if state != 'DOWN':
                    continue
                entry['observed_down_seconds'] += b-a
                entry['event_count'] += 1
                if remaining:
                    entry['events'].append({'start': a, 'end': b, 'seconds': b-a,
                        'left_state': spans[i-1][2] if i else 'SCOPE_BOUNDARY',
                        'right_state': spans[i+1][2] if i+1<len(spans) else 'SCOPE_BOUNDARY',
                        'revisions': group['revisions'], 'incomplete': True})
                    remaining -= 1
            entry['events_truncated'] = entry['event_count'] > len(entry['events'])
    return result
