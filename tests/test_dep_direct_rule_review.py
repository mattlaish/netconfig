"""Read-only exact UUID review of existing saved dependency rules."""
from datetime import datetime, timezone
from urllib.parse import urlencode

import pytest

from test_web_ux import console, _device
from test_parity02_sensor_dependencies import fleet, port, setrule


def read(console, query=None, role='viewer'):
    path = '/dependencies' + ('?' + urlencode(query, doseq=True) if query else '')
    status, headers, body = console.request('GET', path, token=console.session(role))
    assert status == 200
    assert headers['Cache-Control'] == 'no-store'
    return body


def table(body):
    return body.split('id="sensor-dependency"', 1)[1].split('</table>', 1)[0]


def test_exact_direct_rules_both_roles_no_transitive(console, monkeypatch):
    m, ids = fleet(console)
    _device(m, 'd', '192.0.2.4', device_type='system', monitor_ports='tcp/25')
    ids['d'] = port(m, 'd')['id']
    c = setrule(m, ids, masters=('a',), child='c')
    a = setrule(m, ids, masters=('b',), child='a')
    d = setrule(m, ids, masters=('c',), child='d')
    service = m.sensor_dependencies
    original = service.list
    calls = []
    monkeypatch.setattr(service, 'list', lambda: (calls.append(1), original())[1])
    monkeypatch.setattr(service, 'decision', lambda *a, **k: pytest.fail('GET evaluated an alert decision'))
    monkeypatch.setattr(m, '_connect', lambda *a, **k: pytest.fail('GET contacted equipment'))
    before = m.db.conn.total_changes
    body = read(console, {'sensor_rule_uuid': ids['a']})
    rules = table(body)
    assert '1 as dependent, 1 as master' in rules
    assert c['revision'] in rules and a['revision'] in rules and d['revision'] not in rules
    assert 'Find direct rules' in body and 'sensor_rule_uuid=' + ids['a'] in body
    assert 'Save Sensor dependency' not in body and 'Remove rule' not in body
    assert calls == [1] and m.db.conn.total_changes == before
    assert original() == service.list()


def test_wait_saved_deadline_not_current_recovery(console, monkeypatch):
    m, ids = fleet(console)
    rule = setrule(m, ids, recovery=60, masters=('a',))
    port(m, 'a', 'closed'); port(m, 'c', 'closed')
    port(m, 'a', 'open'); port(m, 'c', 'closed')
    saved = m.sensor_dependencies.get(ids['c'])
    assert saved['phase'] == 'WAIT'
    # Current master evidence may change independently of the persisted phase.
    port(m, 'a', 'unknown')
    assert m.sensor_dependencies.get(ids['c']) == saved
    monkeypatch.setattr(m.sensor_dependencies, 'decision', lambda *a, **k: pytest.fail('GET changed decision'))
    before = m.db.conn.total_changes
    rules = table(read(console, {'sensor_rule_uuid': ids['c']}))
    assert rule['revision'] in rules
    assert 'WAIT · current expression' in rules and '>UNKNOWN</span>' in rules
    assert 'Saved phase transition (UTC): ' + datetime.fromtimestamp(saved['changed_at'], timezone.utc).isoformat() in rules
    assert 'Saved recovery deadline (UTC): ' + datetime.fromtimestamp(saved['ready_after'], timezone.utc).isoformat() in rules
    assert 'not proof of recovery or permission to alert' in rules
    assert m.sensor_dependencies.get(ids['c']) == saved and m.db.conn.total_changes == before


def test_new_revision_has_no_saved_transition(console):
    m, ids = fleet(console)
    first = setrule(m, ids, masters=('a',))
    port(m, 'a', 'closed'); port(m, 'c', 'closed')
    changed = setrule(m, ids, masters=('b',), revision=first['revision'])
    rules = table(read(console, {'sensor_rule_uuid': ids['c']}, role='admin'))
    assert changed['revision'] in rules and first['revision'] not in rules
    assert 'No saved transition for this revision' in rules
    assert 'Saved recovery deadline (UTC): Not applicable' in rules
    assert 'Remove rule' in rules


@pytest.mark.parametrize('kind', ['prefix', 'missing', 'overlong', 'duplicate', 'escaped', 'nul'])
def test_exact_or_rejected_filter(console, kind):
    m, ids = fleet(console)
    rule = setrule(m, ids, masters=('a',))
    value = {'prefix': ids['a'][:8], 'missing': 'missing', 'overlong': 'x'*65,
             'duplicate': [ids['a'], ids['c']], 'escaped': '<unknown>"', 'nul': '\x00'}[kind]
    rules = table(read(console, {'sensor_rule_uuid': value}))
    assert rule['revision'] not in rules and 'No matching direct rules.' in rules
    if kind in {'overlong', 'duplicate', 'nul'}:
        assert 'Invalid Sensor UUID filter' in rules
    if kind == 'escaped':
        assert '&lt;unknown&gt;&quot;' in rules and '<unknown>' not in rules


def test_retired_master_uuid_still_findable_without_rebinding(console):
    m, ids = fleet(console)
    rule = setrule(m, ids, masters=('a',))
    m.inv.delete('a')
    _device(m, 'a', '192.0.2.1', device_type='system', monitor_ports='tcp/25')
    replacement = port(m, 'a')['id']
    assert replacement != ids['a']
    old = table(read(console, {'sensor_rule_uuid': ids['a']}))
    assert rule['revision'] in old and 'Missing Sensor' in old and '>MISSING</span>' in old
    new = table(read(console, {'sensor_rule_uuid': replacement}))
    assert rule['revision'] not in new and 'No matching direct rules.' in new


@pytest.mark.parametrize('phase,changed,ready', [('WAIT', float('nan'), float('inf')),
    ('BLOCKED', -1, 1700000000), ('WAIT', True, 10**400), ('WAIT', '1700000000', None)])
def test_invalid_saved_timestamps_do_not_invent_dates(phase, changed, ready):
    from netconfig.web_dependencies import sensor_dependency_phase_details
    result = sensor_dependency_phase_details(dict(phase=phase, changed_at=changed,
                                                   ready_after=ready, revision='<old>'))
    assert '&lt;old&gt;' in result and '<old>' not in result
    assert 'Saved phase transition (UTC): Unknown' in result
    assert 'Saved recovery deadline (UTC): ' + ('Unknown' if phase == 'WAIT' else 'Not applicable') in result
