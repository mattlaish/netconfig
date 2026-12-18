"""Only local saved administrative records; RFC documentation addresses."""
import concurrent.futures
import json
import re

import pytest

from netconfig import ipam_local
from netconfig.db import Database
from netconfig.inventory import Inventory
from netconfig.ipam_asset_review import ACTION, MATCH_LIMIT, REVIEW_LIMIT
from netconfig.users import Users
from test_inv04_local_ipam import local, sub, record, row
from test_web_ux import console as _ux_console, _device


@pytest.fixture
def console(_ux_console):
    """Local IPAM is an optional feature (default off); these tests exercise it on."""
    _ux_console.m.settings["optional_ipam"] = True
    return _ux_console

ADDR = '192.0.2.1'


def view(svc, sid, rev, address=ADDR, actor='admin'):
    return svc.asset_review(actor, sid, rev, address)


def save(svc, sid, rev, data, decision='follow_up', reason='Compare administrative records', actor='admin'):
    return svc.save_asset_review(actor, sid, rev, data['address'], data['token'], decision, reason)


def add_device(db, name, host, **kw):
    Inventory(db.conn).upsert(name=name, host=host, **kw)


def test_empty_and_scope(local):
    db, svc = local; sid, rev = sub(svc)
    add_device(db, 'other', '192.0.2.2')
    record(svc, sid, rev, '192.0.2.2')
    before = db.conn.total_changes
    data = view(svc, sid, rev)
    assert data['configured'] == data['records'] == data['review_history'] == []
    assert data['first_recorded'] is data['last_recorded'] is None
    assert not data['configured_duplicate'] and not data['latest_matches']
    assert data['actual_use'] == data['actual_conflict'] == data['endpoint_movement'] == 'Unknown'
    assert db.conn.total_changes == before


def test_local_record_history_and_restore(local):
    db, svc = local; sid, rev = sub(svc)
    rid = record(svc, sid, rev)
    first = row(svc, sid, rid)
    svc.cancel_record('admin', rid, first['revision'])
    svc.restore_record('admin', rid, row(svc, sid, rid)['revision'], 2)
    data = view(svc, sid, rev)
    assert data['record_count'] == 2 and data['first_recorded'] == first['created']
    assert data['records'][0]['restored_from'] == rid
    assert data['records'][1]['administrative_state'] == 'Cancelled'
    assert data['last_recorded'] == data['records'][0]['created']
    assert not data['configured_duplicate'] and data['endpoint_movement'] == 'Unknown'


def test_literal_duplicate_only_no_secrets(local):
    db, svc = local; sid, rev = sub(svc)
    add_device(db, 'one', ADDR, secret_ref='synthetic-secret-ref')
    add_device(db, 'two', ADDR, enabled=False, notes='synthetic-private-note')
    add_device(db, 'other', 'example.invalid')
    record(svc, sid, rev)
    result = view(svc, sid, rev)
    assert result['configured_duplicate'] and [x['name'] for x in result['configured']] == ['one', 'two']
    assert result['configured'][1]['enabled'] == 0
    assert result['record_count'] == 1 and result['actual_conflict'] == 'Unknown'
    serialized = json.dumps(result)
    assert 'synthetic-secret-ref' not in serialized and 'synthetic-private-note' not in serialized


def test_ipv6_exact_literal_limit(local):
    db, svc = local; sid, rev = sub(svc, '2001:db8::/64')
    add_device(db, 'canonical', '2001:db8::1')
    add_device(db, 'other-spelling', '2001:0db8:0:0:0:0:0:1')
    result = view(svc, sid, rev, '2001:0db8::1')
    assert result['address'] == '2001:db8::1'
    assert [x['name'] for x in result['configured']] == ['canonical']
    assert not result['configured_duplicate'] and result['actual_conflict'] == 'Unknown'


def test_review_append_only_and_stale_token(local):
    db, svc = local; sid, rev = sub(svc); rid = record(svc, sid, rev)
    add_device(db, 'one', ADDR); add_device(db, 'two', ADDR)
    old_record = row(svc, sid, rid)
    old_inventory = Inventory(db.conn).all()
    before = view(svc, sid, rev)
    after = save(svc, sid, rev, before)
    assert after['latest_matches'] and after['basis'] == before['basis'] and after['token'] != before['token']
    assert after['review_history'][0]['decision'] == 'follow_up'
    with pytest.raises(ValueError, match='changed'):
        save(svc, sid, rev, before)
    done = save(svc, sid, rev, after, decision='reviewed')
    assert [x['decision'] for x in done['review_history']] == ['reviewed', 'follow_up']
    assert done['configured_duplicate'] and done['actual_conflict'] == 'Unknown'
    assert row(svc, sid, rid) == old_record and Inventory(db.conn).all() == old_inventory
    assert len([r for r in db.recent_audit() if r['action'] == ACTION]) == 2


def test_inventory_change_requires_review_again(local):
    db, svc = local; sid, rev = sub(svc)
    add_device(db, 'one', ADDR)
    reviewed = save(svc, sid, rev, view(svc, sid, rev))
    add_device(db, 'two', ADDR)
    changed = view(svc, sid, rev)
    assert not changed['latest_matches'] and changed['configured_duplicate']
    assert changed['review_history'][0]['configured_count'] == 1
    with pytest.raises(ValueError, match='changed'):
        save(svc, sid, rev, reviewed)


def test_ipam_and_expiry_change_basis(local, monkeypatch):
    _, svc = local; sid, rev = sub(svc)
    clock = [1800000000.0]
    monkeypatch.setattr(ipam_local.time, 'time', lambda: clock[0])
    before = view(svc, sid, rev)
    rid = record(svc, sid, rev)
    with pytest.raises(ValueError, match='changed'):
        save(svc, sid, rev, before)
    reviewed = save(svc, sid, rev, view(svc, sid, rev))
    clock[0] += 86400
    expired = view(svc, sid, rev)
    assert not expired['latest_matches'] and expired['records'][0]['administrative_state'] == 'Reservation expired'
    assert expired['actual_use'] == 'Unknown'
    with pytest.raises(ValueError, match='changed'):
        save(svc, sid, rev, reviewed)
    svc.cancel_record('admin', rid, row(svc, sid, rid)['revision'])
    assert view(svc, sid, rev)['records'][0]['administrative_state'] == 'Cancelled'


@pytest.mark.parametrize('addr', ['192.0.3.1', '192.0.2.0', '192.0.2.255', 'example.invalid', '2001:db8::1'])
def test_invalid_scope(local, addr):
    _, svc = local; sid, rev = sub(svc)
    with pytest.raises(ValueError):
        view(svc, sid, rev, addr)


@pytest.mark.parametrize('decision,reason', [('resolved','x'), ('reviewed',''), ('reviewed','x'*101), ('reviewed','bad\nline')])
def test_invalid_disposition(local, decision, reason):
    db, svc = local; sid, rev = sub(svc); data = view(svc, sid, rev)
    before = db.recent_audit()
    with pytest.raises(ValueError):
        save(svc, sid, rev, data, decision, reason)
    assert db.recent_audit() == before


@pytest.mark.parametrize('role', ['viewer', 'operator', 'approver', 'disabled', 'missing'])
def test_authorization(local, role):
    db, svc = local; sid, rev = sub(svc); data = view(svc, sid, rev)
    if role != 'missing':
        Users(db.conn).create('other', 'fixture', role='admin' if role == 'disabled' else role)
        if role == 'disabled':
            Users(db.conn).set_disabled('other', True)
    with pytest.raises(PermissionError):
        view(svc, sid, rev, actor='other')
    with pytest.raises(PermissionError):
        save(svc, sid, rev, data, actor='other')
    assert view(svc, sid, rev)['review_history'] == []


def test_archived_and_stale_revision(local):
    _, svc = local; sid, rev = sub(svc)
    svc.subnet_lifecycle('admin', sid, rev, True)
    with pytest.raises(ValueError):
        view(svc, sid, rev)
    current = svc.snapshot('admin', sid)['selected']
    data = view(svc, sid, current['revision'])
    assert data['subnet']['archived'] is not None
    with pytest.raises(ValueError, match='Archived'):
        save(svc, sid, current['revision'], data)


def test_integrity_and_corrupt_audit(local):
    db, svc = local; sid, rev = sub(svc)
    data = save(svc, sid, rev, view(svc, sid, rev))
    db.conn.execute('UPDATE audit SET detail=? WHERE action=?', ('{"version":1,"version":1}', ACTION)); db.conn.commit()
    with pytest.raises(ValueError, match='Retained administrative review'):
        view(svc, sid, rev)
    with pytest.raises(ValueError, match='Retained administrative review'):
        save(svc, sid, rev, data)
    db.conn.execute('DROP INDEX ipam_local_one_current'); db.conn.commit()
    with pytest.raises(ValueError, match='integrity'):
        view(svc, sid, rev)


def test_audit_failure_rollback(local, monkeypatch):
    db, svc = local; sid, rev = sub(svc); data = view(svc, sid, rev)
    original = db.audit
    def fail_after_insert(*args):
        original(*args)
        raise RuntimeError('synthetic audit failure')
    with monkeypatch.context() as mp:
        mp.setattr(db, 'audit', fail_after_insert)
        with pytest.raises(RuntimeError):
            save(svc, sid, rev, data)
    assert view(svc, sid, rev)['review_history'] == []


def test_parallel_review_token(local):
    db, svc = local; sid, rev = sub(svc); data = view(svc, sid, rev)
    second = Database(db.path)
    try:
        def attempt(service):
            try:
                save(service, sid, rev, data); return 'saved'
            except ValueError:
                return 'stale'
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            assert sorted(pool.map(attempt, (svc, ipam_local.LocalIPAM(second)))) == ['saved', 'stale']
        assert len(view(svc, sid, rev)['review_history']) == 1
    finally: second.close()


def test_review_history_bound_not_deleted(local):
    db, svc = local; sid, rev = sub(svc); data = view(svc, sid, rev)
    for i in range(REVIEW_LIMIT + 1):
        data = save(svc, sid, rev, data, reason=f'Review {i}')
    assert len(data['review_history']) == REVIEW_LIMIT and data['more_reviews']
    assert db.conn.execute('SELECT COUNT(*) FROM audit WHERE action=?',(ACTION,)).fetchone()[0] == REVIEW_LIMIT + 1


def test_configured_match_limit(local):
    db, svc = local; sid, rev = sub(svc)
    with db.conn.transaction():
        db.conn.executemany('INSERT INTO devices(name,host) VALUES(?,?)', [(f'd{i}', ADDR) for i in range(MATCH_LIMIT+1)])
    with pytest.raises(ValueError, match='Too many'):
        view(svc, sid, rev)


def test_web_admin_csrf_escaped_audit_only(console, monkeypatch):
    svc = ipam_local.LocalIPAM(console.m.db); sid = svc.add_subnet('tester','192.0.2.0/24','fixture')
    rev = svc.snapshot('tester',sid)['selected']['revision']
    _device(console.m, 'example-one', ADDR)
    _device(console.m, 'example-two', ADDR, notes='synthetic-hidden-note')
    monkeypatch.setattr(console.m, '_connect', lambda *a, **k: pytest.fail('Unexpected device access'))
    token = console.session(); form = {'action':'asset-review','csrf':'ux-csrf','subnet':sid,'revision':rev,'address':ADDR}
    assert 'Administrative asset history' in console.request('GET','/ipam?subnet='+sid,token=token)[2]
    assert console.request('POST','/ipam',form)[0] == 303
    assert console.request('POST','/ipam',dict(form,csrf='bad'),token=token)[0] == 403
    assert console.request('POST','/ipam',dict(form,address=[ADDR,ADDR]),token=token)[0] == 400
    db = console.m.db; before = db.conn.total_changes
    code, headers, body = console.request('POST','/ipam',form,token=token)
    assert code == 200 and headers['Cache-Control'] == 'no-store' and 'Multiple configured records' in body
    assert 'synthetic-hidden-note' not in body and 'Actual network conflict: Unknown' in body
    assert db.conn.total_changes == before
    review_token = re.search(r'name="token" value="([0-9a-f]{64})"',body).group(1)
    save_form = dict(form,action='asset-review-save',token=review_token,decision='reviewed',reason='<script>example</script>')
    assert console.request('POST','/ipam',dict(save_form,csrf='bad'),token=token)[0] == 403
    code, headers, body = console.request('POST','/ipam',save_form,token=token)
    assert code == 200 and headers['Cache-Control'] == 'no-store'
    assert '&lt;script&gt;example&lt;/script&gt;' in body and '<script>example</script>' not in body
    assert db.conn.total_changes == before + 1
    assert console.request('POST','/ipam',save_form,token=token)[0] == 400
    console.m.settings['core_db_backend']='postgres'
    try:
        assert console.request('POST','/ipam',form,token=token)[0] == 403
    finally: console.m.settings['core_db_backend']='sqlite'
    console.m.users.set_role('tester','viewer')
    assert console.request('POST','/ipam',form,token=token)[0] in (303,403)
