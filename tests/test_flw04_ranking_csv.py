"""CSV exports the existing ranked result, never triggers a second read."""
import copy
import csv
import io
import json
from html.parser import HTMLParser
from types import SimpleNamespace

import pytest
from netconfig import web_traffic as web
from test_p1_flw040509_report_scope import fixture_data, NOW
from test_netflow_traffic_analytics import traffic_console


class Payload(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.payloads = []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'button' and 'data-nf-ranking-csv' in attrs:
            self.payloads.append(json.loads(attrs['data-nf-ranking-csv']))


def render(monkeypatch, data, view='sources', query='', exporter='', window='604800'):
    calls = []
    monkeypatch.setattr(web.time, 'time', lambda: NOW)
    monkeypatch.setattr(web.REVERSE_DNS, 'cached_name', lambda *a, **k: None)
    handler = SimpleNamespace(manager=SimpleNamespace(settings={'netflow_enabled': True},
        operations_console=SimpleNamespace(traffic=lambda *a, **k: calls.append(k) or data)))
    body = web.render_traffic_body(handler, {'view': [view], 'q': [query], 'exporter': [exporter], 'window': [window]})
    assert len(calls) == 1
    assert calls[0]['query'] == query and calls[0]['exporter'] == (exporter or None)
    return body


def decoded(body):
    payload = Payload(body).payloads
    assert len(payload) == 1
    return list(csv.DictReader(io.StringIO(payload[0], newline='')))


@pytest.mark.parametrize('view,key,fields', [
    ('sources', 'sources', ('ip', 'sent', 'received', 'sessions')),
    ('destinations', 'destinations', ('ip', 'sent', 'received', 'peer_count')),
    ('services', 'services', ('name', 'bytes', 'sessions')),
    ('connections', 'conversations', ('local', 'remote', 'service', 'sent', 'received', 'sessions')),
])
def test_exact_rank_and_scope(monkeypatch, view, key, fields):
    data = fixture_data(query='https', storage={'source': 'postgres', 'truncated': True, 'query_limit': 200000,
                                               'status': {'read_error': 'private diagnostic'}})
    data['analysis']['ring_full_exporters'] = ['fixture']
    before = copy.deepcopy(data)
    body = render(monkeypatch, data, view, 'https', 'fixture')
    rows = decoded(body)
    assert len(rows) == len(data['analysis'][key])
    for i, (row, actual) in enumerate(zip(rows, data['analysis'][key], strict=False), 1):
        assert row['row_kind'] == 'rank' and row['rank'] == str(i)
        assert all(row[field] == str(actual[field]) for field in fields)
        assert row['filter'] == 'https' and row['exporter_filter'] == 'fixture'
        assert row['requested_seconds'] == '604800' and row['analyzed_seconds'] == '86400'
        assert row['window_end_epoch'] == str(NOW) and row['window_limited'] == 'yes'
        assert row['saved_query_truncated'] == 'yes' and row['saved_query_limit'] == '200000'
        assert row['memory_ring_incomplete'] == 'yes' and row['history_issue_flags'] == 'read_error'
        assert row['capture_completeness'].startswith('Unknown') and 'inferred' in row['role_basis']
    assert 'private diagnostic' not in Payload(body).payloads[0]
    assert data == before or (view == 'destinations' and data['analysis']['identities'] == {r['ip']: {} for r in data['analysis'][key]})


def test_empty_scope_not_zero_rank(monkeypatch):
    rows = decoded(render(monkeypatch, fixture_data(0)))
    assert len(rows) == 1 and rows[0]['row_kind'] == 'scope_only'
    assert rows[0]['rank_rows'] == '0' and rows[0]['rank'] == '' and rows[0]['sent'] == ''


def test_bound_order_integer_precision_and_formula_safety(monkeypatch):
    data = fixture_data()
    row = data['analysis']['sources'][0]
    data['analysis']['sources'] = [dict(row, ip=f'host-{i}', sent=2**53+1) for i in range(52)]
    # Control prefix, quotes, newlines and markup remain inert as CSV text and HTML.
    data['analysis']['sources'][0]['ip'] = ' ="<img src=x>"\n,測試'
    body = render(monkeypatch, data, query='@formula', exporter='-formula')
    rows = decoded(body)
    assert len(rows) == 50 and rows[-1]['ip'] == 'host-49'
    assert rows[0]['ip'] == "' =\"<img src=x>\"\n,測試"
    assert rows[0]['filter'] == "'@formula" and rows[0]['exporter_filter'] == "'-formula"
    assert rows[0]['sent'] == str(2**53+1)
    assert '<img src=x>' not in body and 'host-50' not in body


@pytest.mark.parametrize('view,query', [('exporters',''), ('raw','https')])
def test_excluded_views(monkeypatch, view, query):
    assert not Payload(render(monkeypatch, fixture_data(query=query), view, query)).payloads


def test_authenticated_viewer_and_refresh(traffic_console):
    _m, get = traffic_console
    for headers in ({}, {'X-NetConfig-Traffic': 'refresh'}):
        status, body = get('/traffic?view=services&q=HTTPS&exporter=192.0.2.1&window=3600', headers)
        assert status == 200
        rows = decoded(body)
        assert [r['name'] for r in rows] == ['HTTPS']
        assert rows[0]['bytes'] == '10000' and rows[0]['exporter_filter'] == '192.0.2.1'
    status, body = get('/traffic?view=services', {'Cookie': 'ncsid=invalid'})
    assert status in (302, 303, 401, 403) and not Payload(body).payloads
