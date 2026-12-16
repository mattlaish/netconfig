"""Synthetic cross-category read-only presentation; no live policy changes."""
from types import SimpleNamespace
import pytest
from netconfig import web_channels as web, notification_pauses, stop_checks

NOW = 1700000000


def record(name='fixture', device='a', **kw):
    return dict(id=1, name=name, device=device, start_ts=NOW-60, end_ts=NOW+60,
                created_by='creator', reason='reason', cancelled_ts=None,
                cancelled_by=None, policy_group='') | kw


def test_exact_named_and_global_records_only():
    rows = [record('exact'), record('global', ''), record('unrelated', 'b'), record('unknown-scope', None)]
    html = web.recorded_device_maintenance(rows, 'a', NOW)
    assert 'exact' in html and 'global' in html and 'All devices' in html
    assert 'unrelated' not in html and 'unknown-scope' not in html
    assert 'not proof of current device identity, effective policy' in html
    assert 'No group, Sensor or Site expansion' in html
    assert '<form' not in html and 'href="/alerts?view=maintenance"' in html


@pytest.mark.parametrize('kw,label', [
    ({}, 'Within recorded window'),
    ({'start_ts': NOW}, 'Within recorded window'),
    ({'start_ts': NOW+1}, 'Scheduled'),
    ({'end_ts': NOW}, 'Window elapsed'),
    ({'cancelled_ts': NOW, 'cancelled_by': 'revoker'}, 'Cancelled'),
])
def test_recorded_window_state_not_policy_authority(kw, label):
    html = web.recorded_device_maintenance([record(**kw)], 'a', NOW)
    assert label in html and 'creator' in html and 'reason' in html
    if 'cancelled_by' in kw:
        assert 'revoker' in html and web.stamp(NOW) in html


def test_escaping_and_policy_source():
    html = web.recorded_device_maintenance([record('<name>', '<device>', policy_group='<group>',
        created_by='<actor>', reason='<reason>', cancelled_by='<cancel>', cancelled_ts=NOW)], '<device>', NOW)
    for text in ('name', 'device', 'group', 'actor', 'reason', 'cancel'):
        assert '&lt;' + text + '&gt;' in html and '<' + text + '>' not in html
    assert 'Reviewed group:' in html


def test_existing_list_bound_and_no_false_absence():
    html = web.recorded_device_maintenance([record('other', 'b')]*200+[record('hidden')], 'a', NOW)
    assert 'hidden' not in html and 'No matching records in the displayed subset.' in html
    assert 'absence is not proof of no maintenance' in html


@pytest.fixture
def page(monkeypatch):
    calls = []
    monkeypatch.setattr(notification_pauses, 'preview', lambda *a: {'members': []})
    monkeypatch.setattr(notification_pauses, 'history', lambda *a: [])
    monkeypatch.setattr(stop_checks, 'preview', lambda *a: {'jobs': []})
    monkeypatch.setattr(stop_checks, 'scoped_preview', lambda *a: {'jobs': []})
    monkeypatch.setattr(stop_checks, 'history', lambda *a: [])
    monkeypatch.setattr(stop_checks, 'scoped_history', lambda *a: [])
    m = SimpleNamespace(settings={}, alert_lifecycle=SimpleNamespace(
        maintenance=lambda *a: calls.append(a) or [record()]))
    h = SimpleNamespace(manager=m, _csrf_field=lambda: '<input name=csrf>',
                        _page=lambda title, body, sess: body,
                        _send=lambda body, status=200, *a, **k: (body, status, k))
    return h, calls


@pytest.mark.parametrize('role', ['viewer', 'operator', 'approver', 'admin'])
def test_existing_device_page_same_view_boundary(page, role):
    h, calls = page
    body, status, meta = web.WebChannelsMixin._notification_pause_page(h, {'scope':['device'], 'target':['a']}, {'role':role})
    assert status == 200 and calls == [(False,)]
    assert 'Recorded maintenance' in body and 'Recorded pause timeline' in body and 'Recorded Stop-check timeline' in body
    assert ('<form' in body) == (role == 'admin')
    assert ('Cache-Control', 'no-store') in meta['headers']


@pytest.mark.parametrize('scope', ['site', 'group', 'sensor'])
def test_no_scope_expansion(page, scope):
    h, calls = page
    body, status, _ = web.WebChannelsMixin._notification_pause_page(h, {'scope':[scope], 'target':['a']}, {'role':'viewer'})
    assert status == 200 and calls == [] and 'Recorded maintenance' not in body


def test_disabled_workspace_and_invalid_scope_do_not_read(page):
    h, calls = page
    h.manager.settings['workspace_alerts'] = 'off'
    assert web.WebChannelsMixin._notification_pause_page(h, {'scope':['device'], 'target':['a']}, {'role':'admin'})[1] == 403
    h.manager.settings.clear()
    assert web.WebChannelsMixin._notification_pause_page(h, {'scope':['invalid'], 'target':['a']}, {'role':'admin'})[1] == 400
    assert not calls


def test_unavailable_summary_preserves_existing_page(page):
    h, calls = page
    def fail(*args):
        raise RuntimeError('private diagnostic')
    h.manager.alert_lifecycle.maintenance = fail
    body, status, _ = web.WebChannelsMixin._notification_pause_page(h, {'scope':['device'], 'target':['a']}, {'role':'viewer'})
    assert status == 200 and 'Maintenance evidence unavailable' in body
    assert 'private diagnostic' not in body and 'Recorded Stop-check timeline' in body
    assert 'No matching records' not in body


def test_actual_sqlite_saved_records_remain_unchanged(tmp_path):
    from netconfig.db import Database
    from netconfig.operational_alerts import OperationalAlertLifecycle
    db = Database(str(tmp_path / 'synthetic.db'))
    try:
        for name, device in [('fixture-device', 'a'), ('fixture-global', ''), ('fixture-other', 'b')]:
            db.add_maintenance_window(name, device, NOW-60, NOW+60, 'saved reason', 'saved actor', NOW-60)
        before = db.list_maintenance_windows()
        changes = db.conn.total_changes
        lifecycle = OperationalAlertLifecycle(SimpleNamespace(db=db))
        html = web.recorded_device_maintenance(lifecycle.maintenance(False), 'a', NOW)
        assert 'fixture-device' in html and 'fixture-global' in html and 'fixture-other' not in html
        assert db.conn.total_changes == changes and db.list_maintenance_windows() == before
    finally:
        db.close()
