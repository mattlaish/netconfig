"""User-initiated print of the existing authorized viewport; no new data path."""
import pytest
from test_web_ux import console, _device


@pytest.mark.parametrize('view', ['physical', 'l3', 'combined'])
def test_existing_topology_has_scoped_print_action(console, monkeypatch, view):
    m = console.m
    _device(m, 'fixture-a', '192.0.2.10')
    _device(m, 'fixture-b', '192.0.2.11')
    # The existing inventory-only view is sufficient for the print contract.
    monkeypatch.setattr(m, '_connect', lambda *a, **k: pytest.fail('GET must not connect'))
    before = [tuple(r) for r in m.db.conn.execute('SELECT * FROM devices')]
    code, headers, body = console.request('GET', '/topology?view='+view+'&show_unconnected=1', token=console.session('viewer'))
    assert code == 200 and headers['Cache-Control'] == 'no-store'
    assert body.count('id="topology-print"') == 1
    assert body.count('class="panel topology-print-panel"') == 1
    assert 'Print visible diagram' in body
    assert 'Current visible diagram only' in body
    assert 'class="topology-print-caption"' in body
    assert 'action="/topology-discover"' not in body
    assert 'fixture-a' in body and 'fixture-b' in body
    assert before == [tuple(r) for r in m.db.conn.execute('SELECT * FROM devices')]


def test_print_action_not_on_unrelated_page(console):
    code, _, body = console.request('GET', '/', token=console.session('viewer'))
    assert code == 200
    assert 'id="topology-print"' not in body
    assert 'class="panel topology-print-panel"' not in body
