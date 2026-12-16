"""Local synthetic HTTP contracts for selected-diagram SVG, no device I/O."""
import pytest
from test_web_ux import console, _device


@pytest.mark.parametrize('view', ['physical', 'l3', 'combined'])
def test_svg_download_available_in_existing_view(console, monkeypatch, view):
    m=console.m
    _device(m, 'fixture-a', '192.0.2.10')
    _device(m, 'fixture-b', '192.0.2.11')
    monkeypatch.setattr(m, '_connect', lambda *a, **k: pytest.fail('GET must not connect'))
    before=[tuple(r) for r in m.db.conn.execute('SELECT * FROM devices')]
    status, headers, body=console.request('GET', '/topology?view='+view+'&show_unconnected=1', token=console.session('viewer'))
    assert status==200 and headers['Cache-Control']=='no-store'
    assert body.count('id="topology-export-svg"')==1
    assert 'Download selected diagram SVG' in body
    assert 'id="topology-export-status" role="status"' in body
    assert 'id="topology-print"' in body and 'action="/topology-discover"' not in body
    assert 'fixture-a' in body and 'fixture-b' in body
    assert before==[tuple(r) for r in m.db.conn.execute('SELECT * FROM devices')]


def test_svg_control_respects_existing_page_and_authentication(console):
    status, _, _=console.request('GET', '/topology')
    assert status==303
    status, _, body=console.request('GET', '/', token=console.session('viewer'))
    assert status==200 and 'id="topology-export-svg"' not in body
