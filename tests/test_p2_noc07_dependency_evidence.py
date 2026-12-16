"""Bounded saved-evidence presentation; local synthetic data only."""
import copy
import time

import pytest

from netconfig.web_dependencies import dependency_evidence_cells
from test_web_ux import console


def test_saved_time_source_age_and_limit_without_recalculation():
    row = dict(provenance='fixture & source', observed_ts=1700000000,
               age_seconds=123.25, max_age_seconds=1800, evidence_state='DISCOVERED',
               freshness='STALE', metadata={'private': 'not-for-render'})
    before = copy.deepcopy(row)
    assert dependency_evidence_cells(row) == (
        '<td>fixture &amp; source</td><td>2023-11-14 22:13:20 UTC</td>'
        '<td>123.25</td><td>1800</td>')
    assert row == before


@pytest.mark.parametrize('stamp', [None, 0, -1, True, '1700000000', float('nan'), float('inf'), 10**100])
def test_invalid_timestamp_is_unknown(stamp):
    assert dependency_evidence_cells(dict(observed_ts=stamp, age_seconds=1)) == '<td>Unknown</td>' * 4


@pytest.mark.parametrize('age', [None, -1, True, '1', float('inf'), float('nan'), 10**400])
def test_invalid_age_is_unknown(age):
    result = dependency_evidence_cells(dict(observed_ts=1700000000, age_seconds=age, max_age_seconds=60))
    assert result.endswith('<td>Unknown</td><td>60</td>')


def test_configured_zero_and_unknown_zero_are_distinct():
    row = dict(provenance='operator', observed_ts=1700000000, age_seconds=0, max_age_seconds=0,
               evidence_state='CONFIGURED')
    assert dependency_evidence_cells(row).endswith('UTC (configured record)</td><td>0</td><td>Not applicable (configured)</td>')
    row['evidence_state'] = 'UNKNOWN'
    assert dependency_evidence_cells(row).endswith('UTC</td><td>0</td><td>Unknown</td>')


def test_missing_and_invalid_limits_do_not_guess():
    for v in [None, -1, 0, True, 3.5, '60']:
        assert dependency_evidence_cells({'max_age_seconds': v, 'provenance': '  '}) == '<td>Unknown</td>' * 4


def test_untrusted_source_is_escaped_and_extra_fields_not_serialized():
    result = dependency_evidence_cells({'provenance': '<fixture>"&', 'evidence_ref': 'unused-ref', 'metadata': 'unused-meta'})
    assert '&lt;fixture&gt;&quot;&amp;' in result
    assert '<fixture>' not in result and 'unused-' not in result


def test_saved_paths_dashboard_and_passive_refresh_reuse_evidence(console, monkeypatch):
    m = console.m
    m.settings['netflow_enabled'] = False
    for key in ('svc:a', 'svc:b', 'svc:c'):
        m.dependencies.put_entity(key, 'SERVICE', key, actor='fixture')
    m.dependencies.put_dependency('svc:a', 'svc:b', 'DEPENDS_ON', evidence_state='DISCOVERED',
        provenance='fixture <source>', evidence_ref='fixture-reference', observed_ts=1700000000,
        max_age_seconds=60, actor='fixture')
    m.dependencies.put_dependency('svc:a', 'svc:c', 'DEPENDS_ON', evidence_state='CONFIGURED',
        provenance='configured-fixture', observed_ts=1700000000, actor='fixture')
    monkeypatch.setattr(m, '_connect', lambda *a, **k: pytest.fail('read-only page must not contact equipment'))
    calls = []
    original = m.dependencies.dependencies
    def read(*args, **kw):
        calls.append((args, kw.copy()))
        return original(*args, **kw)
    monkeypatch.setattr(m.dependencies, 'dependencies', read)
    before = m.db.conn.total_changes
    assert console.request('GET', '/dependencies')[0] == 303
    assert console.request('GET', '/dashboard')[0] == 303
    assert calls == []
    token = console.session('viewer')
    status, _, body = console.request('GET', '/dependencies?root=svc%3Aa', token=token)
    assert status == 200
    assert 'fixture &lt;source&gt;' in body and '<fixture>' not in body
    assert body.count('2023-11-14 22:13:20 UTC') == 4
    assert 'STALE' in body and 'CONFIGURED' in body and 'Not applicable (configured)' in body
    assert 'fixture-reference' in body
    assert 'action="/dependency-edge-save"' not in body
    assert len(calls) >= 2 and calls[0] == ((), {'limit': 1000})
    calls.clear()
    for headers in ({}, {'X-NetConfig-Dashboard': 'refresh'}):
        status, h, body = console.request('GET', '/dashboard', token=token, headers=headers)
        assert status == 200 and h['Cache-Control'] == 'no-store'
        assert 'Unhealthy dependency evidence' in body and 'fixture &lt;source&gt;' in body
        assert '2023-11-14 22:13:20 UTC' in body and 'Maximum age (s)' in body
        assert 'STALE' in body and 'fixture-reference' not in body and 'configured-fixture' not in body
        assert calls == [((), {'include_inactive': True, 'limit': 500})]
        calls.clear()
    assert m.db.conn.total_changes == before


def test_empty_tables_have_matching_colspan(console):
    token = console.session('viewer')
    status, _, body = console.request('GET', '/dependencies', token=token)
    assert status == 200 and 'colspan=8 class=muted>No dependency evidence configured.' in body
    console.m.dependencies.put_entity('svc:a', 'SERVICE', 'fixture', actor='fixture')
    status, _, body = console.request('GET', '/dependencies?root=svc%3Aa', token=token)
    assert status == 200 and 'colspan=11 class=muted>No outgoing dependency evidence.' in body
