"""NOC-08: several devices' saved traffic on one grid; gaps are never zero."""
import pytest

from netconfig.series_compare import compare, parse_series
from test_web_ux import _device, console  # noqa: F401

NOW = 1_800_000_000.0   # aligned to the 1h window's 60 s buckets


def samples(m, device, rows, ifindex='1', descr='uplink'):
    m.db.conn.execute("INSERT OR REPLACE INTO interface_stats (device,ifindex,descr) VALUES (?,?,?)", (device, ifindex, descr))
    for ts, in_bps, out_bps in rows:
        m.db.conn.execute("INSERT INTO interface_samples (device,ifindex,ts,in_bps,out_bps) VALUES (?,?,?,?,?)",
                          (device, ifindex, ts, in_bps, out_bps))
    m.db.conn.commit()


@pytest.fixture
def two(console):
    m = console.m
    _device(m, 'a', '192.0.2.1')
    _device(m, 'b', '192.0.2.2')
    # a: two samples in one bucket (averaged), then nothing for 3 buckets, then one more.
    samples(m, 'a', [(NOW - 300, 100, 10), (NOW - 290, 300, 30), (NOW - 60, 500, 50)])
    samples(m, 'b', [(NOW - 300, 1000, None), (NOW - 240, 2000, None)])
    return m


def test_shared_grid_averages_and_gaps(two):
    result = compare(two, [('a', '1', 'in'), ('b', '1', 'in'), ('b', '1', 'out')], '1h', now=NOW)
    grid = result['grid']
    assert result['bucket'] == 60 and grid[-1] == NOW and len(grid) == 60
    a, b_in, b_out = result['series']
    def tail(s):
        return s['values'][-6:]
    assert tail(a) == [200.0, None, None, None, 500.0, None]
    assert tail(b_in) == [1000.0, 2000.0, None, None, None, None]
    assert b_out['values'] == [None] * 60 and b_out['avg'] is None and b_out['coverage'] == 0
    assert (a['min'], a['max'], a['avg'], a['last']) == (200.0, 500.0, 350.0, 500.0)
    assert a['coverage'] == pytest.approx(2 / 60) and a['label'] == 'a · uplink · in'
    assert result['sources'] == ['local samples']


def test_history_database_is_used_when_configured(two, monkeypatch):
    calls = []

    class Backend:
        def read(self, device, hours, bucket_seconds):
            calls.append((device, hours, bucket_seconds))
            return {'1': {'points': [[NOW - 3600 * 5, 42.0, 7.0]]}}
    monkeypatch.setattr(two, '_history_backend', lambda: Backend())
    result = compare(two, [('a', '1', 'out')], '24h', now=NOW)
    assert calls == [('a', 24.0, 600)] and result['sources'] == ['history database']
    assert [v for v in result['series'][0]['values'] if v is not None] == [7.0]


@pytest.mark.parametrize('values,message', [
    ([], 'at least one'), (['a|1|sideways'], 'direction'), (['a|1'], 'direction'),
    ([f'd{n}|1|in' for n in range(7)], 'at most'),
])
def test_series_validation(values, message):
    with pytest.raises(ValueError, match=message):
        parse_series(values)


def test_parse_keeps_device_names_with_bars_and_drops_duplicates():
    assert parse_series(['core|x|1|in', 'core|x|1|in', '', 'b|2|out']) == [('core|x', '1', 'in'), ('b', '2', 'out')]


def test_unknown_device_and_window_refused(two):
    with pytest.raises(ValueError, match='Unknown device'):
        compare(two, [('zz', '1', 'in')], '1h', now=NOW)
    with pytest.raises(ValueError, match='window'):
        compare(two, [('a', '1', 'in')], '2y', now=NOW)


def test_page_draws_gaps_as_breaks(console, two, monkeypatch):
    import netconfig.series_compare as sc
    original = sc.compare
    monkeypatch.setattr('netconfig.web_compare.compare', lambda m, chosen, window: original(m, chosen, window, now=NOW))
    token = console.session('viewer')
    status, _, body = console.request('GET', '/compare', token=token)
    assert status == 200 and 'a · uplink' in body and '<svg' not in body
    status, _, body = console.request('GET', '/compare?s=a|1&d=in&s=b|1&d=in&window=1h', token=token)
    assert status == 200 and '<svg' in body
    # Series a: one lone point + one lone point (gap between) -> 2 dots; b: one 2-point line.
    assert body.count('<circle') == 2 and body.count('<polyline') == 1
    assert 'a · uplink · in' in body and '3%' in body
    assert console.request('GET', '/compare?s=a|1&d=sideways', token=token)[0] == 400
    assert 'href="/compare"' in console.request('GET', '/', token=token)[2]
