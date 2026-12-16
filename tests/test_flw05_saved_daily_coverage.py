"""Saved-only daily traffic totals: no network, history writes, or retention changes."""
import json
import sqlite3
from types import SimpleNamespace

import pytest

from netconfig import netflow_history, web_history
from netconfig.history_rollup import day_start, ensure_schema, read_daily, summarize_rows

NOW = 1797148800.0


def render(monkeypatch, rows, exporter=''):
    calls = []

    def daily(selected):
        calls.append(selected)
        return rows

    monkeypatch.setattr(netflow_history, 'backend_for', lambda manager: SimpleNamespace(daily=daily))
    body = web_history.traffic_daily(SimpleNamespace(manager=object()), exporter)
    assert calls == [exporter or None]
    return body


def test_actual_saved_summary_missing_partial_and_exact_zero(monkeypatch):
    db = sqlite3.connect(':memory:')
    try:
        ensure_schema(db)
        ts = NOW - 8 * 86400
        # Existing rollup accepts absent numeric measurements; no fabricated historical rows.
        summarize_rows(db, 'netconfig_flow_history', [
            {'ts': ts, 'exporter': 'missing', 'bytes': None, 'packets': None},
            {'ts': ts, 'exporter': 'partial', 'bytes': 123, 'packets': 0},
            {'ts': ts + 1, 'exporter': 'partial', 'bytes': None, 'packets': 0},
            {'ts': ts, 'exporter': 'zero', 'bytes': 0, 'packets': 0},
            {'ts': ts, 'exporter': 'exact', 'bytes': 2**53+1, 'packets': 1},
        ], now=NOW)
        db.commit()
        rows = read_daily(db, 'netconfig_flow_history', now=NOW)
        before = db.iterdump()
        snapshot = tuple(before)
        body = render(monkeypatch, rows)
        assert '<td>missing</td><td>Unknown</td><td>Unknown</td><td>1</td>' in body
        assert '<td>partial</td><td>123 (partial: 1/2)</td><td>0 (2/2)</td><td>2</td>' in body
        assert '<td>zero</td><td>0 (1/1)</td><td>0 (1/1)</td><td>1</td>' in body
        assert f'<td>exact</td><td>{2**53+1} (1/1)</td><td>1 (1/1)</td>' in body
        assert '4 saved daily rows' in body
        assert '1 distinct day' in body
        assert 'not proof of complete network capture' in body
        assert tuple(db.iterdump()) == snapshot
    finally:
        db.close()


@pytest.mark.parametrize('metric,expected', [
    ({}, 'Unknown'),
    ({'sum': 0, 'count': 0}, 'Unknown'),
    ({'sum': 10, 'count': 3}, 'Unknown'),
    ({'sum': True, 'count': 2}, 'Unknown'),
    ({'sum': -1, 'count': 2}, 'Unknown'),
    ({'sum': 1.25, 'count': 2}, 'Unknown'),
    ({'sum': 123}, '123 (coverage unknown)'),
    ({'sum': 0, 'count': 1}, '0 (partial: 1/2)'),
    ({'sum': 123, 'count': 2}, '123 (2/2)'),
    ({'sum': 123, 'count': True}, 'Unknown'),
])
def test_saved_metric_states(monkeypatch, metric, expected):
    body = render(monkeypatch, [{'day': day_start(NOW), 'identity': {'exporter': 'one'},
                                'metrics': {'bytes': metric}, 'count': 2}])
    assert f'<td>one</td><td>{expected}</td><td>Unknown</td><td>2</td>' in body


def test_empty_does_not_claim_zero_traffic(monkeypatch):
    body = render(monkeypatch, [])
    assert 'No daily totals yet' in body
    assert '0 saved daily rows' not in body
    assert 'Missing days are not filled' in body


def test_display_bound_and_actual_range(monkeypatch):
    base = day_start(NOW)
    rows = [{'day': base - (i % 2)*86400, 'identity': {'exporter': f'exporter-{i}'},
             'metrics': {'bytes': {'sum': 1, 'count': 1}, 'packets': {'sum': 1, 'count': 1}}, 'count': 1}
            for i in range(4000)]
    body = render(monkeypatch, rows)
    assert '4000 saved daily rows' in body and '2 distinct days' in body
    assert web_history.day_label(base-86400) in body and web_history.day_label(base) in body
    assert 'Showing the newest 4,000 daily totals' in body
    assert 'Older rows may be outside this result' in body


def test_exporter_scope_and_escaping(monkeypatch):
    name = '<img src=x onerror=bad()>'
    body = render(monkeypatch, [{'day': day_start(NOW), 'identity': {'exporter': name},
                                'metrics': {'bytes': {'sum': 1, 'count': 1}}, 'count': 1}], name)
    assert '&lt;img' in body and '<img' not in body
    assert 'selected' in body
