"""D07 explicit local administrative renewal; no network acquisition."""
import concurrent.futures

import pytest

from netconfig import ipam_local as ipam
from netconfig.db import Database
from netconfig.users import Users
from test_inv04_local_ipam import local, sub, record, row
from test_web_ux import console as _ux_console


@pytest.fixture
def console(_ux_console):
    """Local IPAM is an optional feature (default off); these tests exercise it on."""
    _ux_console.m.settings["optional_ipam"] = True
    return _ux_console


def test_renew_preserves_lineage_and_audit(local):
    db, svc = local
    sid, rev = sub(svc)
    rid = record(svc, sid, rev)
    old = row(svc, sid, rid)
    assert svc.renew_reservation('admin', rid, old['revision'], 30) == sid
    data = svc.snapshot('admin', sid, address=old['address'])
    new = data['current']
    assert len(data['records']) == 2 and new['id'] != rid
    assert new['restored_from'] == rid and new['expires'] > old['expires']
    assert new['expires'] - new['created'] == pytest.approx(30 * 86400)
    assert all(new[k] == old[k] for k in ('address', 'label', 'kind', 'subnet_id'))
    cancelled = row(svc, sid, rid)
    assert cancelled['cancelled'] == new['created'] and cancelled['cancelled_by'] == 'admin'
    assert cancelled['expires'] == old['expires'] and cancelled['revision'] != old['revision']
    actions = {(a['action'], a['target']) for a in db.recent_audit()}
    assert ('ipam_local_record_cancel', rid) in actions
    assert ('ipam_local_record_restore', new['id']) in actions
    with pytest.raises(ValueError):
        svc.restore_record('admin', rid, cancelled['revision'], 30)


def test_expired_reservation_explicit_renewal(local, monkeypatch):
    _, svc = local
    sid, rev = sub(svc)
    clock = [1000000.0]
    monkeypatch.setattr(ipam.time, 'time', lambda: clock[0])
    rid = record(svc, sid, rev)
    original = row(svc, sid, rid)
    clock[0] = original['expires'] + 1
    assert ipam.record_state(original, clock[0]) == 'Reservation expired'
    svc.renew_reservation('admin', rid, original['revision'], 2)
    data = svc.snapshot('admin', sid, address=original['address'])
    assert ipam.record_state(data['current'], clock[0]) == 'Reserved'
    assert data['current']['created'] == clock[0]
    assert data['current']['expires'] == clock[0] + 2 * 86400


def test_no_shortening_stale_or_invalid_validity(local):
    db, svc = local
    sid, rev = sub(svc)
    rid = record(svc, sid, rev, days=30)
    original = row(svc, sid, rid)
    before = db.recent_audit()
    for revision, days in [(original['revision'], 1), (original['revision'], 366), ('0'*32, 60)]:
        with pytest.raises(ValueError):
            svc.renew_reservation('admin', rid, revision, days)
    assert row(svc, sid, rid) == original and db.recent_audit() == before


def test_reported_use_cancelled_and_unauthorized_rejected(local):
    db, svc = local
    sid, rev = sub(svc)
    use = record(svc, sid, rev, kind='reported_use')
    rid = record(svc, sid, rev, '192.0.2.2')
    Users(db.conn).create('viewer', 'fixture', role='viewer')
    with pytest.raises(PermissionError):
        svc.renew_reservation('viewer', rid, row(svc, sid, rid)['revision'], 30)
    with pytest.raises(ValueError):
        svc.renew_reservation('admin', use, row(svc, sid, use)['revision'], 30)
    svc.cancel_record('admin', rid, row(svc, sid, rid)['revision'])
    with pytest.raises(ValueError):
        svc.renew_reservation('admin', rid, row(svc, sid, rid)['revision'], 30)
    assert len(svc.snapshot('admin', sid)['records']) == 2


@pytest.mark.parametrize('failure', ['exception', 'missing_receipt', 'capacity'])
def test_renewal_rollback(local, monkeypatch, failure):
    db, svc = local
    sid, rev = sub(svc)
    rid = record(svc, sid, rev)
    original = row(svc, sid, rid)
    before = db.recent_audit()
    audit = db.audit
    def reject_restore(actor, action, target='', detail=''):
        if action == 'ipam_local_record_restore':
            if failure == 'exception':
                raise RuntimeError('synthetic audit failure')
            return None
        return audit(actor, action, target, detail)
    with monkeypatch.context() as mp:
        if failure == 'capacity':
            mp.setattr(ipam, 'MAX_RECORDS', 1)
        else:
            mp.setattr(db, 'audit', reject_restore)
        with pytest.raises((ValueError, RuntimeError)):
            svc.renew_reservation('admin', rid, original['revision'], 30)
    assert svc.snapshot('admin', sid)['records'] == [original]
    assert db.recent_audit() == before


def test_concurrent_renewals_one_success(local):
    db, svc = local
    sid, rev = sub(svc)
    rid = record(svc, sid, rev)
    revision = row(svc, sid, rid)['revision']
    second = Database(db.path)
    try:
        def attempt(service):
            try:
                service.renew_reservation('admin', rid, revision, 30)
                return 'renewed'
            except ValueError:
                return 'stale'
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(attempt, [svc, ipam.LocalIPAM(second)]))
        assert sorted(results) == ['renewed', 'stale']
        assert len(svc.snapshot('admin', sid)['records']) == 2
    finally:
        second.close()


def test_existing_review_token_stale_and_offline_comparison(local):
    _, svc = local
    sid, rev = sub(svc)
    rid = record(svc, sid, rev)
    old = svc.asset_review('admin', sid, rev, '192.0.2.1')
    svc.renew_reservation('admin', rid, row(svc, sid, rid)['revision'], 30)
    with pytest.raises(ValueError, match='Review data changed'):
        svc.save_asset_review('admin', sid, rev, '192.0.2.1', old['token'], 'reviewed', 'fixture')
    new = svc.asset_review('admin', sid, rev, '192.0.2.1')
    assert new['record_count'] == 2 and new['actual_use'] == new['actual_conflict'] == new['endpoint_movement'] == 'Unknown'
    offline = svc.offline_review('admin', sid, rev, 'kind,address,hostname\nA,192.0.2.1,host.example', '2026-01-01T00:00:00Z', 'fixture')
    assert offline['rows'][0]['actual_use'] == 'Unknown' and offline['rows'][0]['local_state'] == 'Reserved'


def test_web_renewal_existing_admin_csrf_and_backend_fence(console, monkeypatch):
    svc = ipam.LocalIPAM(console.m.db)
    sid = svc.add_subnet('tester', '192.0.2.0/24', 'fixture')
    rev = svc.snapshot('tester', sid)['selected']['revision']
    rid = svc.add_record('tester', sid, rev, '192.0.2.1', 'reservation', 'fixture', 1)
    old = svc.snapshot('tester', sid)['records'][0]
    monkeypatch.setattr(console.m, '_connect', lambda *a, **k: pytest.fail('No device connection'))
    form = {'action':'record-renew', 'csrf':'ux-csrf', 'record':rid, 'revision':old['revision'], 'days':'30'}
    token = console.session('admin')
    status, _, body = console.request('GET', '/ipam?subnet='+sid, token=token)
    assert status == 200 and 'Renew reservation as new record' in body and 'Actual network use' in body
    assert console.request('POST', '/ipam', dict(form, csrf='bad'), token=token)[0] == 403
    assert console.request('POST', '/ipam', dict(form, address='192.0.2.2'), token=token)[0] == 400
    console.m.settings['core_db_backend'] = 'postgres'
    try:
        assert console.request('POST', '/ipam', form, token=token)[0] == 403
    finally:
        console.m.settings['core_db_backend'] = 'sqlite'
    assert console.request('POST', '/ipam', form, token=token)[0] == 303
    assert console.request('POST', '/ipam', form, token=token)[0] == 400
    assert len(svc.snapshot('tester', sid)['records']) == 2
    console.m.users.set_role('tester', 'viewer')
    assert console.request('POST', '/ipam', form, token=token)[0] in (303,403)
