"""Read-only saved result presentation; synthetic records and local fixture only."""
import copy
import pytest
from netconfig.web_mc9 import _dashboard_traffic_panel
from netconfig.web import Console
from test_web_ux import console


def fixture_result():
    return {'window_seconds': 3600, 'generated_ts': 1700000000, 'cutoff_ts': 1699996400,
            'summary': {'last_ts': 1699999990}, 'storage': {'source': 'memory'},
            'collector_status': {'running': True},
            'analysis': {'sources': [{'ip': f'192.0.2.{i}', 'bytes': (1000-i)*1000,
                                     'services': ['HTTPS', 'DNS', 'other']}
                                    for i in range(1, 8)],
                         'identities': {'192.0.2.1': {'device': 'fixture'}}}}


def test_existing_order_limit_and_volume_units():
    data = fixture_result()
    before = copy.deepcopy(data)
    body = _dashboard_traffic_panel(data)
    assert 'Requested range: 3,600 s' in body and 'Analyzed range: 3,600 s' in body
    assert '2023-11-14 21:13:20 UTC' in body
    assert '2023-11-14 22:13:20 UTC' in body and '2023-11-14 22:13:10 UTC' in body
    assert '999.00 kB' in body and 'not throughput' in body
    assert 'Available memory ring' in body and 'not DPI or NBAR' in body
    assert 'Complete coverage is not established' in body and 'individual host freshness is not established' in body
    assert 'HTTPS, DNS' in body and 'HTTPS, DNS, other' not in body
    assert body.count('<tr><td>') == 5 and '192.0.2.6' not in body
    assert [body.index(f'>192.0.2.{i}</a>') for i in range(1, 6)] == sorted(body.index(f'>192.0.2.{i}</a>') for i in range(1, 6))
    assert data == before


def test_postgres_and_truncation_are_explicit():
    data = fixture_result()
    data['storage'] = {'source': 'postgres', 'truncated': True}
    body = _dashboard_traffic_panel(data)
    assert 'PostgreSQL history (may include pending records)' in body
    assert 'saved-record query was truncated' in body and 'memory ring does not cover' not in body


def test_memory_ring_and_saved_history_errors_distinct():
    data = fixture_result()
    data['analysis']['ring_full_exporters'] = ['fixture']
    data['storage']['status'] = {'read_error': 'synthetic private diagnostic', 'dropped': 1}
    body = _dashboard_traffic_panel(data)
    assert 'memory ring does not cover' in body and 'saved-record query was truncated' not in body
    assert 'History reports a read' in body and 'records lost before saving' in body
    assert 'synthetic private diagnostic' not in body


@pytest.mark.parametrize('running,expected', [(False, 'Not running'), (None, 'Unknown')])
def test_collector_state_does_not_discard_saved_rows(running, expected):
    data = fixture_result(); data['collector_status']['running'] = running
    body = _dashboard_traffic_panel(data)
    assert f'Collector running state: {expected}' in body and '999.00 kB' in body


def test_missing_window_source_and_freshness_not_guessed():
    data = fixture_result()
    for key in ('window_seconds', 'generated_ts', 'cutoff_ts', 'summary', 'storage'):
        data.pop(key)
    body = _dashboard_traffic_panel(data)
    assert 'Analyzed range: Unknown' in body and 'Window start: Unknown' in body
    assert 'Analysis generated: Unknown' in body and 'Data source: Unknown' in body
    assert 'Latest returned record time (all returned records): Unknown' in body
    assert 'differs from the requested range or is Unknown' in body


@pytest.mark.parametrize('value', [None, -1, True, float('nan'), float('inf'), 10**100])
def test_invalid_time_unknown(value):
    data = fixture_result(); data['summary']['last_ts'] = value
    assert 'Latest returned record time (all returned records): Unknown' in _dashboard_traffic_panel(data)


def test_empty_does_not_imply_zero():
    data = fixture_result(); data['analysis']['sources'] = []; data['summary']['last_ts'] = None
    body = _dashboard_traffic_panel(data)
    assert 'Unknown traffic volume' in body and 'Not proof of zero traffic' in body and '<table>' not in body
    assert 'traffic evidence unavailable' in _dashboard_traffic_panel(None)


def test_known_zero_and_unknown_values_distinct():
    data = fixture_result(); data['analysis']['sources'] = [
        {'ip': '192.0.2.1', 'bytes': 0, 'services': []}, {'ip': '192.0.2.2'}]
    body = _dashboard_traffic_panel(data)
    assert '<td>0 B</td><td>Unknown</td>' in body
    assert '<td>Unknown</td><td>Unknown</td><td>Unknown</td>' in body


def test_labels_are_escaped():
    data = fixture_result(); data['analysis']['sources'] = [{'ip': '<fixture>', 'bytes': 1, 'services': ['<fixture>']}]
    data['analysis']['identities'] = {'<fixture>': {'name': '<fixture>'}}
    body = _dashboard_traffic_panel(data)
    assert '<fixture>' not in body and body.count('&lt;fixture&gt;') == 3


@pytest.mark.parametrize('mode', ['enabled', 'error', 'missing', 'disabled'])
def test_dashboard_uses_same_existing_read_and_admission(console, monkeypatch, mode):
    m = console.m
    monkeypatch.setitem(m.settings, 'netflow_enabled', mode != 'disabled')
    collector = object()
    monkeypatch.setattr(Console, 'netflow', None if mode == 'missing' else collector)
    data = fixture_result(); before = copy.deepcopy(data); calls = []
    def result(*args, **kwargs):
        calls.append((args, kwargs))
        if mode == 'error':
            raise ValueError('synthetic private diagnostic')
        return data
    monkeypatch.setattr(m.operations_console, 'traffic', result)
    monkeypatch.setattr(m, '_connect', lambda *a, **k: pytest.fail('GET must not connect to equipment'))
    code, _, _ = console.request('GET', '/dashboard')
    assert code == 303 and calls == []
    code, headers, body = console.request('GET', '/dashboard', token=console.session('viewer'))
    assert code == 200 and headers['Cache-Control'] == 'no-store'
    assert calls == ([((collector,), {'window_seconds': 3600, 'bucket_seconds': 300, 'view_limit': 5})]
                     if mode in ('enabled', 'error') else [])
    if mode == 'enabled':
        assert '999.00 kB' in body and 'Latest returned record time' in body
    elif mode == 'disabled':
        assert 'Top traffic · available records' not in body
    else:
        assert 'Unknown — traffic evidence unavailable' in body and 'synthetic private diagnostic' not in body
    assert data == before
