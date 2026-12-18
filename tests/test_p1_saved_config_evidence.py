"""Saved management evidence only; never execute a new audit or collect a device."""
import json
import time
from pathlib import Path
import pytest
from netconfig import compliance
from test_web_ux import console, _device


def _deny_io(console, monkeypatch):
    def denied(*a, **kw):
        pytest.fail('saved evidence GET must not collect or evaluate')
    monkeypatch.setattr(console.m, '_connect', denied)
    monkeypatch.setattr(compliance, 'evaluate_fleet', denied)
    monkeypatch.setattr(compliance, 'evaluate_device', denied)
    monkeypatch.setattr(compliance, 'evaluate_system', denied)
    monkeypatch.setattr(compliance, 'evaluate_application', denied)


def _report(console, devices, totals):
    db = console.m.db.conn
    db.execute('INSERT INTO compliance_runs(ts,standard,run_by,total,passed,failed,report) VALUES(?,?,?,?,?,?,?)',
               (time.time(), 'all', 'fixture', totals['checks'], totals['pass'], totals['fail'],
                json.dumps({'devices': devices, 'totals': totals})))
    db.commit()
    return [tuple(r) for r in db.execute('SELECT * FROM compliance_runs')]


def _result(status, scored=True):
    return dict(id='fixture-check', title='Saved fixture', standard='fixture', severity='low',
                status=status, evidence='synthetic evidence', remediation='Review evidence', refs='fixture', scored=scored)


def _dr(name, results, p=0, f=0, u=0, skipped=False):
    return dict(device=name, platform='generic', results=results, passed=p, failed=f, unknown=u, skipped=skipped)


def _get(console, path):
    status, _, page = console.request('GET', path, token=console.session('viewer'))
    assert status == 200
    return page


def _card(page, name):
    return page.split('>'+name+'</div>', 1)[1].split('</a>', 1)[0]


@pytest.mark.parametrize('kind', ['unscored', 'not_applicable', 'empty'])
def test_zero_scored_checks_not_passed(console, monkeypatch, kind):
    _deny_io(console, monkeypatch)
    results = [_result('pass', False)] if kind == 'unscored' else [_result('not_applicable')] if kind == 'not_applicable' else []
    before = _report(console, [_dr('fixture', results)], dict(checks=0, **{'pass':0, 'fail':0}, compliant_devices=1, device_count=1))
    page = _get(console, '/compliance')
    assert 'Not evaluated' in _card(page, 'fixture')
    assert 'Passing saved checks: <b>0/1</b>' in page
    detail = _get(console, '/compliance?device=fixture')
    assert 'Not evaluated' in detail
    dash = _get(console, '/dashboard')
    assert 'Not evaluated' in dash and '0 failed' not in dash.split('>Compliance</div>',1)[1].split('</div>',1)[0]
    assert before == [tuple(r) for r in console.m.db.conn.execute('SELECT * FROM compliance_runs')]


def test_saved_result_mixed_and_legacy_counts(console, monkeypatch):
    _deny_io(console, monkeypatch)
    legacy = _result('pass'); del legacy['scored']
    devices = [_dr('good', [legacy], p=1), _dr('bad', [_result('fail')], f=1),
               _dr('unknown', [_result('unknown')], u=1), _dr('inconsistent', [_result('pass')]),
               _dr('skipped', [], skipped=True)]
    before = _report(console, devices, dict(checks=3, **{'pass':1,'fail':1}, unknown=1, compliant_devices=2, device_count=4))
    page = _get(console, '/compliance')
    assert 'Passed' in _card(page, 'good')
    assert 'Needs attention' in _card(page, 'bad')
    assert 'Not fully evaluated' in _card(page, 'unknown')
    assert 'Not fully evaluated' in _card(page, 'inconsistent')
    assert 'No config' in _card(page, 'skipped')
    assert 'Passing saved checks: <b>1/5</b>' in page
    assert 'Historical recorded totals' in page
    assert before == [tuple(r) for r in console.m.db.conn.execute('SELECT * FROM compliance_runs')]


def _archive_snapshot(store):
    return {str(p.relative_to(store.root)): p.read_bytes() for p in Path(store.root).rglob('*') if p.is_file()}


@pytest.mark.parametrize('missing', ['baseline', 'current', 'hash_mismatch', 'empty'])
def test_unavailable_comparison_not_in_sync(console, monkeypatch, missing):
    _deny_io(console, monkeypatch)
    m = console.m
    _device(m, 'fixture', '192.0.2.1')
    m.store.save('fixture', 'synthetic config\n' if missing != 'empty' else '')
    b = m.store.set_baseline('fixture')
    d = Path(m.store._dir('fixture'))
    if missing == 'baseline':
        (d / b['stamp']).unlink()
    if missing == 'current':
        (d / 'current.cfg').unlink()
    if missing == 'hash_mismatch':
        (d / b['stamp']).write_text('different synthetic config\n')
    before = _archive_snapshot(m.store)
    page = _get(console, '/device?name=fixture')
    assert 'Unable to compare' in page
    assert '<span class="badge b-ok">in sync</span>' not in page
    assert 'Baseline snapshot:' in page and b['stamp'] in page
    assert 'Unable to compare' in _get(console, '/')
    assert 'Unable to compare' in _get(console, '/dashboard')
    assert before == _archive_snapshot(m.store)


@pytest.mark.parametrize('changed', [False, True])
def test_verified_saved_comparison_preserves_existing_diff(console, monkeypatch, changed):
    _deny_io(console, monkeypatch)
    m = console.m
    _device(m, 'fixture', '192.0.2.1')
    m.store.save('fixture', 'synthetic first\n')
    b = m.store.set_baseline('fixture')
    if changed:
        m.store.save('fixture', 'synthetic second\n')
    before = _archive_snapshot(m.store)
    page = _get(console, '/device?name=fixture')
    assert 'Baseline snapshot:' in page and b['stamp'] in page
    assert ('<span class="badge b-bad">drifted</span>' if changed else '<span class="badge b-ok">in sync</span>') in page
    if changed:
        assert 'synthetic first' in page and 'synthetic second' in page
    assert 'Submit remediation request' not in page
    assert before == _archive_snapshot(m.store)


def test_no_baseline_is_distinct_from_verified_comparison(console, monkeypatch):
    _deny_io(console, monkeypatch)
    m = console.m
    _device(m, 'fixture', '192.0.2.1')
    m.store.save('fixture', 'synthetic config\n')
    before = _archive_snapshot(m.store)
    page = _get(console, '/device?name=fixture')
    assert 'No baseline selected' in page
    assert '<span class="badge b-ok">in sync</span>' not in page
    assert before == _archive_snapshot(m.store)


def test_current_digest_mismatch_is_unavailable(console, monkeypatch):
    _deny_io(console, monkeypatch)
    m = console.m
    _device(m, 'fixture', '192.0.2.1')
    m.store.save('fixture', 'synthetic config\n')
    m.store.set_baseline('fixture')
    (Path(m.store._dir('fixture')) / 'current.cfg').write_text('unrecorded synthetic text\n')
    before = _archive_snapshot(m.store)
    page = _get(console, '/device?name=fixture')
    assert 'Unable to compare' in page and 'digest does not match' in page
    assert 'Submit remediation request' not in page
    assert before == _archive_snapshot(m.store)


def test_unknown_saved_report_stays_incomplete(console, monkeypatch):
    _deny_io(console, monkeypatch)
    before = _report(console, [_dr('fixture', [_result('unknown')], u=1)], dict(checks=1, **{'pass':0,'fail':0}, unknown=1, compliant_devices=0, device_count=1))
    assert 'Not fully evaluated' in _card(_get(console, '/compliance'), 'fixture')
    assert 'Not fully evaluated' in _get(console, '/dashboard').split('>Compliance</div>',1)[1].split('</div>',1)[0]
    assert before == [tuple(r) for r in console.m.db.conn.execute('SELECT * FROM compliance_runs')]


def test_malformed_saved_rows_cannot_be_passed(console, monkeypatch):
    _deny_io(console, monkeypatch)
    before = _report(console, [_dr('fixture', [_result('pass'), None], p=1)], dict(checks=1, **{'pass':1,'fail':0}, compliant_devices=1, device_count=1))
    assert 'Not fully evaluated' in _card(_get(console, '/compliance'), 'fixture')
    assert 'Saved results and counts inconsistent' in _get(console, '/compliance?device=fixture')
    assert before == [tuple(r) for r in console.m.db.conn.execute('SELECT * FROM compliance_runs')]
