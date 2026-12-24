"""NTF-05 transient administrative date-override review, not a routing grant.

Only a single active local team can be compared to the existing global SMTP
policy. Explicit, request-local roster-label selections never bind identities.
Public projections contain no policy body or approval stamp. Explicit review
handoff uses the existing policy reviewer; no write or transport.
"""
from datetime import date, timedelta
import json
import os
import time

from . import notification_policy as policy, mailer
from .duty_planning_local import LocalDutyPlanning, _TABLE as _DUTY_TABLE, _day, _rev, _slot, supported
from .local_storage import DB_ERRORS, serialize

MAX_DAYS = 31  # bounded review input, not retention or planning capacity


def _require_local(manager):
    if not supported(manager.db):
        raise ValueError('Draft review requires SQLite or PostgreSQL.')


def _context(manager, actor):
    # Caller owns the root read transaction. Both database authorities are read
    # in that snapshot; environment/settings are copied and checked separately.
    _require_local(manager)
    planner = LocalDutyPlanning(manager.db)
    planner._authorize(actor)
    if not policy.web_enabled():
        raise ValueError('OS administrator has not delegated Web policy management.')
    revision, state = planner._latest()
    settings = dict(manager.settings)
    seed = os.environ.get(policy.ENV)
    try:
        raw, authority = policy._stored_authority(settings, manager.db.conn, seed)
        parsed = policy.parse(settings, raw)
        original = json.loads(raw, object_pairs_hook=policy._unique)
        allowed = sorted(set(mailer._recipients(mailer.smtp_config(settings))))
    except (ValueError, TypeError, KeyError, RuntimeError, OverflowError, RecursionError, *DB_ERRORS):
        raise ValueError('Current notification policy is unavailable or invalid.') from None
    if original.get('scope_overrides'):
        raise ValueError('Scoped policy overrides are not supported by this global-only review.')
    if state['timezone'] != parsed['timezone']:
        raise ValueError('Planning and policy time zones must match exactly.')
    teams = [k for k, t in state['teams'].items() if t['active']]
    if len(teams) != 1:
        raise ValueError('Global review requires exactly one active local team; no team-to-scope binding is inferred.')
    team = teams[0]
    people = {k: p['label'] for k, p in state['people'].items() if p['active'] and p['team'] == team}
    catalog = original.get('roster_catalog', {})
    if not people or not catalog:
        raise ValueError('Active local people and an existing approved roster catalog are required.')
    identity = policy.digest(policy.canonical([actor, revision, authority, policy.digest(seed), allowed, policy.digest(policy.canonical(state))]))
    public = {'revision': revision, 'authority': authority, 'base': identity, 'timezone': state['timezone'],
              'team': state['teams'][team]['label'], 'people': people, 'roster': sorted(catalog)}
    return public, state, team, original, parsed, settings, seed, allowed


def _check(manager, seed, allowed):
    try:
        policy._check_review_authority(manager, seed, allowed)
    except (ValueError, TypeError, KeyError, OverflowError):
        raise ValueError('Policy delegation, seed or recipient allow-list changed; reopen the review.') from None
    _require_local(manager)


def form_context(manager, actor):
    _require_local(manager)
    with manager.db.conn.read_transaction():
        public, _, _, _, _, _, seed, allowed = _context(manager, actor)
        _check(manager, seed, allowed)
        return public


def _existing_rule(parsed, day, labels):
    def names(values):
        return ', '.join(labels.get(v, 'Unlabelled approved recipient') for v in values) or 'No matching recipient (hold)'
    key = day.isoformat()
    if key in parsed['holidays']:
        return 'Existing all-day override: ' + names(parsed['holidays'][key])
    rotation = parsed['rotation']
    if rotation:
        elapsed = (day - date.fromisoformat(rotation['anchor'])).days
        if elapsed >= 0:
            return 'Rotation: ' + names([rotation['roster'][(elapsed // rotation['days']) % len(rotation['roster'])]])
    # Describe the existing declared wall-clock rules, not a live routing result.
    def clock(n):
        return f'{n // 60:02d}:{n % 60:02d}'
    intervals = sorted(parsed['intervals'][day.isoweekday()])
    rules = [f'{clock(a)}–{clock(b)}: {names(values)}' for a, b, values in intervals]
    if sum(b - a for a, b, _ in intervals) < 1440:
        rules.append('Otherwise: ' + names(parsed['fallback']))
    return 'Weekly/fallback rules: ' + '; '.join(rules)


def _evaluate(manager, actor, revision, base, start, end, mapping):
    # Private caller owns the root read snapshot. Never expose body/stamp in the
    # public projection or retain them in the handoff ticket.
    first, last = date.fromisoformat(_day(start)), date.fromisoformat(_day(end))
    count = (last - first).days + 1
    if not 1 <= count <= MAX_DAYS:
        raise ValueError('Choose an inclusive range of 1–31 dates.')
    ctx, state, team, original, parsed, settings, seed, allowed = _context(manager, actor)
    if _rev(revision) != ctx['revision'] or base != ctx['base']:
        raise ValueError('Planning or policy authority changed; reopen the review.')
    catalog = original['roster_catalog']
    if not isinstance(mapping, dict) or set(mapping) - set(ctx['people']) or any(
            not isinstance(v, str) or (v and v not in catalog) for v in mapping.values()):
        raise ValueError('Select existing roster labels for active local people only.')
    chosen = [v for v in mapping.values() if v]
    if len(chosen) != len(set(chosen)):
        raise ValueError('A roster label cannot be selected for multiple local people.')
    proposed = dict(original)
    holidays = dict(original.get('holidays', {}))
    labels = {address: label for label, address in catalog.items()}
    pending = {d for x in state['exchanges'].values() if x['team'] == team and x['state'] == 'Pending'
               for d in (x['day_a'], x['day_b'])}
    rows = []
    for offset in range(count):
        day = first + timedelta(days=offset)
        key = day.isoformat()
        person = state['slots'].get(_slot(team, key))
        label = mapping.get(person, '')
        row = {'date': key, 'person': ctx['people'].get(person, 'Unassigned'),
               'holiday_label': state['holidays'].get(key, ''),
               'current': _existing_rule(parsed, day, labels), 'proposed': label or 'Unspecified'}
        if key in pending:
            row['status'] = 'Blocked: pending administrative exchange'
        elif not person:
            row['status'] = 'Blocked: no matching draft assignment'
        elif not label:
            row['status'] = 'Blocked: no explicit roster selection'
        elif key in holidays and holidays[key] != [catalog[label]]:
            row['status'] = 'Blocked: conflicting existing date override'
        elif key in holidays:
            row['status'] = 'Unchanged existing override'
        else:
            holidays[key] = [catalog[label]]
            row['status'] = 'Proposed all-day override'
        rows.append(row)
    blocked = any(r['status'].startswith('Blocked:') for r in rows)
    added = sum(r['status'] == 'Proposed all-day override' for r in rows)
    validation = 'Blocked: resolve all date issues; no validated proposal'
    body = stamp = None
    if not blocked:
        if added:
            proposed['holidays'] = holidays
        # Only the date overrides can differ. Reuse the full existing policy
        # validator, including its recipient and serialized-size limits.
        try:
            candidate = policy.canonical(proposed)
            policy.parse(settings, candidate)
        except (ValueError, TypeError, KeyError, OverflowError, RecursionError):
            blocked = True
            validation = 'Blocked: proposal rejected by existing policy validator'
        else:
            validation = 'Validated unsubmitted draft' if added else 'Validated: no policy changes proposed'
            if added:
                body = candidate
                stamp = policy.digest(policy.canonical([ctx['authority'], policy.digest(seed), allowed, body]))
    _check(manager, seed, allowed)
    # Only the private handoff evaluator receives the body and expected stamp.
    # Public projections never expose raw recipient addresses or approval material.
    return ({'context': ctx, 'rows': rows, 'blocked': blocked,
             'added': added if not blocked else 0, 'validation': validation}, body, stamp)


def review(manager, actor, revision, base, start, end, mapping):
    _require_local(manager)
    with manager.db.conn.read_transaction():
        return _evaluate(manager, actor, revision, base, start, end, mapping)[0]


def preview_handoff(manager, actor, revision, base, start, end, mapping):
    _require_local(manager)
    with manager.db.conn.read_transaction():
        result, body, _ = _evaluate(manager, actor, revision, base, start, end, mapping)
        return result, policy.digest(body) if body is not None else None


def formal_review(manager, actor, inputs, proposal_digest):
    """Re-derive the exact preview inside one root read snapshot, then call the
    existing reviewer. The caller may create its ordinary session review token;
    this function cannot save, publish or dispatch anything.
    """
    _require_local(manager)
    with manager.db.conn.read_transaction():
        result, body, expected_stamp = _evaluate(manager, actor, **inputs)
        if body is None or policy.digest(body) != proposal_digest:
            raise ValueError('Duty proposal changed or is blocked; preview again.')
        reviewed, stamp, revision = policy.review(manager, body)
        if (reviewed != body or stamp != expected_stamp or
                revision != result['context']['authority']):
            raise ValueError('Policy review authority changed; preview again.')
        # Environment/settings are outside SQLite's snapshot. Recheck the
        # original context after the existing reviewer observes its authority.
        ctx, _, _, _, _, _, seed, allowed = _context(manager, actor)
        if ctx['base'] != result['context']['base']:
            raise ValueError('Duty or policy authority changed; preview again.')
        _check(manager, seed, allowed)
        return reviewed, stamp, revision


def save_reviewed_duty(manager, actor, raw, reviewed_stamp, deadline, inputs, proposal_digest):
    """Only the existing, explicitly confirmed Web Save may call this guard.

    Re-evaluate inside an owning SQLite write transaction, then reuse the
    ordinary policy Save (nested savepoint). The source cannot change through
    another database writer between validation and commit. No transport or
    independent publication authority is introduced.
    """
    from . import workspaces
    _require_local(manager)
    conn = manager.db.conn
    try:
        with conn.lock:
            if conn._transaction_depth:
                raise ValueError('Duty policy save requires an owning transaction; review again.')
            with conn.transaction():
                # PostgreSQL: hold the duty writers' lock so the journal cannot
                # change between this evaluation and the commit.
                serialize(conn, _DUTY_TABLE)
                if time.monotonic() >= deadline or not workspaces.visible(manager, 'alerts'):
                    raise ValueError('Duty policy review expired or unavailable; review again.')
                _, body, expected_stamp = _evaluate(manager, actor, **inputs)
                if (body is None or policy.digest(body) != proposal_digest or
                        raw != body or expected_stamp != reviewed_stamp):
                    raise ValueError('Duty proposal or reviewed policy changed; review again.')
                if time.monotonic() >= deadline or not workspaces.visible(manager, 'alerts'):
                    raise ValueError('Duty policy review expired or unavailable; review again.')
                return policy.save(manager, raw, reviewed_stamp, actor)
    except (PermissionError, RuntimeError, *DB_ERRORS) as exc:
        raise ValueError('Duty policy save unavailable; review again.') from exc
