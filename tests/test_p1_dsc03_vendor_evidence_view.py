"""Synthetic saved-state rendering only; no runtime collection or matching changes."""
from types import SimpleNamespace
import pytest
from netconfig import web_evidence as web


@pytest.fixture
def render_only(monkeypatch):
    monkeypatch.setattr(web, '_history_for_chart_sensors', lambda *a, **k: ({}, {}))
    monkeypatch.setattr(web, '_chart_groups', lambda *a, **k: [])
    monkeypatch.setattr(web, '_render_status_groups', lambda rows: '<p>retained status</p>')
    monkeypatch.setattr(web, '_measurement_detail_table', lambda *a: '')
    monkeypatch.setattr(web, 'daily_measurement_panel', lambda *a: '')


def handler(facts, profile=None, rows=()):
    calls = []
    m = SimpleNamespace(
        inv=SimpleNamespace(get_facts=lambda d: calls.append(('facts', d)) or facts),
        vendor_profiles=SimpleNamespace(match=lambda oid: calls.append(('match', oid)) or profile),
        sensors=SimpleNamespace(list=lambda **kw: calls.append(('sensors', kw)) or list(rows)),
    )
    return SimpleNamespace(manager=m), calls


@pytest.mark.parametrize('facts,label', [
    (None, 'Unknown — no saved sysObjectID.'),
    ({'sysobjectid': ''}, 'Unknown — no saved sysObjectID.'),
    ({'sysobjectid': '   '}, 'Unknown — no saved sysObjectID.'),
    ({'sysobjectid': 'synthetic-unmatched', 'sysdescr': '<private>'}, 'Unknown — no profile matches the saved sysObjectID.'),
])
def test_unknown_saved_evidence(facts, label, render_only):
    h, calls = handler(facts)
    body = web.vendor_measurements_panel(h, 'fixture')
    assert label in body and '<private>' not in body and 'synthetic-unmatched' not in body
    assert calls == [('facts', 'fixture'), ('match', (facts or {}).get('sysobjectid', '')), ('sensors', {'device': 'fixture', 'limit': 2000})]


def test_no_registry_is_unavailable():
    body = web.vendor_measurements_panel(SimpleNamespace(manager=SimpleNamespace()), 'fixture')
    assert 'Unknown — profile evidence unavailable.' in body


@pytest.mark.parametrize('oid', ['', 'synthetic-unmatched'])
def test_standard_measurements_do_not_prove_vendor_match(oid, render_only):
    h, calls = handler({'sysobjectid': oid}, rows=[{'source': 'snmp-host-mib'}])
    body = web.vendor_measurements_panel(h, 'fixture')
    assert 'Standard SNMP Host resources' in body and 'retained status' in body
    assert 'Unknown —' in body and 'Standard Host Resources measurements are not a vendor profile match.' in body
    assert len(calls) == 3


@pytest.mark.parametrize('profile_id', ['fixture-profile', 'host-resources'])
def test_real_match_not_confused_with_standard_fallback(profile_id, render_only):
    p = SimpleNamespace(id=profile_id, vendor='<fixture>', product='Example')
    h, calls = handler({'sysobjectid': 'saved-fixture'}, p)
    body = web.vendor_measurements_panel(h, 'fixture')
    assert 'Profile matched against saved sysObjectID; not live identity verification.' in body
    assert '&lt;fixture&gt;' in body and '<fixture>' not in body
    assert 'not a vendor profile match' not in body and 'No mapped measurements collected yet.' in body
    assert len(calls) == 3


def test_overview_keeps_empty_behavior(render_only):
    h, calls = handler({'sysobjectid': ''})
    assert web.vendor_measurements_overview_content(h, 'fixture') == ''
    assert len(calls) == 3
