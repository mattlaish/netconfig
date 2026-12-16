"""Local synthetic presentation tests: no collection or new query authority."""
from types import SimpleNamespace
import copy
import pytest
from netconfig import web_traffic as web
from netconfig.netflow import analyze_traffic

NOW = 1700000030


def fixture_data(n=2, storage=None, query=''):
    rows = [dict(ts=NOW-1, exporter='fixture', src='192.0.2.10', dst='192.0.2.20',
                 sport=40000, dport=443, proto='TCP', packets=1, bytes=100) for _ in range(n)]
    a = analyze_traffic(rows, window_seconds=86400, now=NOW, bucket_seconds=3600, query=query)
    return dict(window_seconds=86400, analysis=a, storage=storage or {'source':'memory'},
                raw_flows=rows[:200] if query else [], exporter_choices=[], exporters=[],
                collector_status={'running':True})


def render(monkeypatch, data, view='sources', query='', window='604800'):
    calls=[]
    monkeypatch.setattr(web.time, 'time', lambda: NOW)
    handler=SimpleNamespace(manager=SimpleNamespace(settings={'netflow_enabled':True},
        operations_console=SimpleNamespace(traffic=lambda *a, **k: calls.append(k) or data)))
    body=web.render_traffic_body(handler, {'view':[view], 'window':[window], 'q':[query]})
    assert len(calls)==1 and calls[0]['window_seconds']==int(window) and calls[0]['view_limit']==50
    assert calls[0]['query']==query
    return body


@pytest.mark.parametrize('view',['sources','services','connections','exporters'])
def test_scope_and_inferred_semantics(monkeypatch, view):
    data=fixture_data(); before=copy.deepcopy(data)
    body=render(monkeypatch,data,view)
    assert 'Requested range: 604,800 s' in body and 'Analyzed range: 86,400 s' in body
    assert 'Requested range is limited' in body and 'not DPI or NBAR' in body
    assert 'not verified interface ingress/egress' in body and 'not proof of zero network traffic' in body
    assert data==before


@pytest.mark.parametrize('count,shown',[(0,0),(1,1),(100,100),(101,100),(200,100)])
def test_raw_existing_display_limit(monkeypatch,count,shown):
    body=render(monkeypatch,fixture_data(count,query='https'),'raw','https')
    assert 'Raw records · up to 100 latest matches' in body
    assert f'Showing {shown:,} of {count:,} returned matches' in body
    assert 'total matching records may be larger' in body
    assert body.count('<tr><td>')==shown


def test_storage_truncation_separate_from_memory(monkeypatch):
    data=fixture_data(storage={'source':'postgres','truncated':True,'query_limit':200000})
    body=render(monkeypatch,data)
    assert 'limit 200,000 saved records' in body and 'Results are incomplete' in body
    assert 'memory ring does not cover' not in body
    data['storage']={'source':'memory'}; data['analysis']['ring_full_exporters']=['fixture']
    body=render(monkeypatch,data)
    assert 'memory ring does not cover' in body and 'Saved-record query was truncated' not in body


def test_exporter_filter_scope_not_claimed(monkeypatch):
    body=render(monkeypatch,fixture_data(query='https'),'exporters','https')
    assert 'before the IP/service filter' in body and 'KPI scopes may differ' in body


def test_exact_interval_denominator_and_missing_data(monkeypatch):
    a=fixture_data()['analysis']; a['coverage_seconds']=86401
    assert '86,401 s interval grid' in web.kpi_tiles(a)
    a['first_bucket_ts']=None
    assert 'No matching traffic records are available' in web.throughput_chart(a,NOW)


def test_storage_notice_does_not_guarantee_retention():
    body=web.history_notice({'source':'postgres','truncated':True,'query_limit':200000})
    assert 'Older records may remain stored' in body and 'subject to retention' in body


def test_device_uses_same_basis_without_new_read(monkeypatch):
    from netconfig import operations_correlation as oc
    monkeypatch.setattr(oc,'traffic_host_context',lambda m: ({},{}))
    monkeypatch.setattr(oc,'traffic_identities',lambda *a,**k: {})
    handler=SimpleNamespace(manager=SimpleNamespace(settings={}))
    data=fixture_data(query='https'); rows=data['raw_flows']; before=copy.deepcopy(rows)
    body=web.render_device_traffic(handler,{'host':'fixture'},rows,now=NOW)
    assert 'Full seven-day coverage is not established' in body and 'up to eight entries' in body
    assert 'not DPI or NBAR' in body and rows==before


def test_chart_accessible_label_matches_rate_denominator():
    rows=fixture_data(query='https')['raw_flows']; rows[0]['ts']=NOW-7200
    a=analyze_traffic(rows,window_seconds=86400,now=NOW,bucket_seconds=3600)
    chart=web.throughput_chart(a,NOW)
    assert f'{a["coverage_seconds"]:,} seconds of interval grid' in chart
    assert f'{a["coverage_seconds"]:,} s interval grid' in web.kpi_tiles(a)
