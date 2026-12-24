"""INV-03/05 local administrative review, not endpoint observation or identity.

Only an explicitly selected registered subnet and exact canonical address are
reviewed. No discovery, hostname resolution, endpoint evidence or device calls.
"""
from __future__ import annotations

import hashlib
import ipaddress
import json
import re
import time

from .ipam_local import (
    _address, _label, _saved_time, record_state, validate_saved_registry,
    PAGE_SIZE,
)

ACTION = 'ipam_local_asset_review'
DECISIONS = ('follow_up', 'reviewed')
REVIEW_LIMIT = 20
MATCH_LIMIT = 100


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False)


def _digest(value):
    return hashlib.sha256(_canonical(value).encode('ascii')).hexdigest()


def _retained_review(row):
    try:
        detail = row['detail']
        if not isinstance(detail, str) or len(detail) > 2048:
            raise ValueError('Invalid review record.')
        data = json.loads(detail)
        if not isinstance(data, dict) or set(data) != {'version', 'basis', 'decision', 'reason', 'configured_count', 'record_count'}:
            raise ValueError('Invalid review fields.')
        if (type(data['version']) is not int or data['version'] != 1
                or not isinstance(data['basis'], str) or not re.fullmatch(r'[0-9a-f]{64}', data['basis'])
                or data['decision'] not in DECISIONS or _label(data['reason']) != data['reason']
                or type(data['configured_count']) is not int or not 0 <= data['configured_count'] <= MATCH_LIMIT
                or type(data['record_count']) is not int or data['record_count'] < 0
                or _canonical(data) != detail or not isinstance(row['actor'], str) or not row['actor']
                or type(row['id']) is not int or row['id'] <= 0):
            raise ValueError('Invalid review record.')
        _saved_time(row['ts'])
        return dict(data, id=row['id'], actor=row['actor'], ts=row['ts'])
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError) as exc:
        raise ValueError('Retained administrative review is unavailable; preserve the record for recovery.') from exc


def snapshot(service, actor, sid, revision, address):
    """Caller owns a consistent authorized read or write transaction."""
    service._authorize(actor)
    validate_saved_registry(service.conn)
    subnet = service._subnet(sid)
    service._current(subnet, revision)
    addr = _address(address, ipaddress.ip_network(subnet['cidr']))
    now = time.time()
    # This is an exact literal match of saved configuration only. No DNS,
    # alternate-form expansion, enumeration, site/VRF or endpoint joining.
    configured = [dict(r) for r in service.conn.execute(
        'SELECT name,device_type,enabled,created,updated FROM devices WHERE host=? ORDER BY name LIMIT ?',
        (addr, MATCH_LIMIT + 1)).fetchall()]
    if len(configured) > MATCH_LIMIT:
        raise ValueError('Too many exact configured matches to review safely; no conclusion returned.')
    for row in configured:
        if (not isinstance(row['name'], str) or not row['name'] or len(row['name']) > 256
                or not isinstance(row['device_type'], str) or len(row['device_type']) > 64
                or type(row['enabled']) is not int or row['enabled'] not in (0, 1)):
            raise ValueError('Saved inventory metadata unavailable.')
        for key in ('created', 'updated'):
            if row[key] is not None:
                _saved_time(row[key])
    records = [dict(r) for r in service.conn.execute(
        'SELECT * FROM ipam_local_records WHERE subnet_id=? AND address=? ORDER BY created,id',
        (sid, addr)).fetchall()]
    states = [dict(r, administrative_state=record_state(r, now)) for r in records]
    basis = _digest({'subnet': subnet, 'address': addr, 'configured': configured, 'records': states})
    target = f'{sid}/{addr}'
    rows = service.conn.execute('SELECT id,ts,actor,detail FROM audit WHERE action=? AND target=? ORDER BY id DESC LIMIT ?',
                                (ACTION, target, REVIEW_LIMIT + 1)).fetchall()
    reviews = [_retained_review(row) for row in rows[:REVIEW_LIMIT]]
    latest = reviews[0] if reviews else None
    token = _digest({'basis': basis, 'latest_review': latest['id'] if latest else None})
    return {'subnet': subnet, 'address': addr, 'configured': configured,
            'record_count': len(states), 'first_recorded': records[0]['created'] if records else None,
            'last_recorded': records[-1]['created'] if records else None,
            'records': list(reversed(states[-PAGE_SIZE:])), 'basis': basis, 'token': token,
            'review_history': reviews, 'more_reviews': len(rows) > REVIEW_LIMIT,
            'latest_matches': bool(latest and latest['basis'] == basis),
            'configured_duplicate': len(configured) > 1, 'actual_use': 'Unknown',
            'actual_conflict': 'Unknown', 'endpoint_movement': 'Unknown'}


def save(service, actor, sid, revision, address, token, decision, reason):
    if decision not in DECISIONS:
        raise ValueError('Choose a valid administrative review disposition.')
    reason = _label(reason)
    with service.conn.transaction():
        from .local_storage import serialize
        serialize(service.conn, 'ipam_local')
        data = snapshot(service, actor, sid, revision, address)
        if data['subnet']['archived'] is not None:
            raise ValueError('Archived subnet is read-only.')
        if not isinstance(token, str) or token != data['token']:
            raise ValueError('Review data changed. Reload and review the current records.')
        detail = _canonical({'version': 1, 'basis': data['basis'], 'decision': decision,
                             'reason': reason, 'configured_count': len(data['configured']),
                             'record_count': data['record_count']})
        service.db.audit(actor, ACTION, f'{sid}/{data["address"]}', detail)
        # Return only after the owning transaction commits. Any failed audit or
        # invalid new review record rolls back; never edit inventory or IPAM.
        return snapshot(service, actor, sid, revision, address)
