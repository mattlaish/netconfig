"""Saved-only interface policy and event context presentation."""
import time

from test_interface_channels import console, setup, row, save, count


def fragment(console, token):
    status, headers, body = console.request('GET', '/interface-channel-fragment?device=sw&interface=1', token=token)
    assert status == 200 and headers['Cache-Control'] == 'no-store'
    return body


def test_collect_only_and_first_rate_unknown(console):
    m = setup(console)
    save(m, [row()], time.time()-10)
    before = [count(m, t) for t in ('sensor_channel_samples', 'operational_events', 'operational_alerts')]
    body = fragment(console, console.session('viewer'))
    assert 'Link-state: Collect only' in body
    assert 'Error rate: Collect only' in body
    assert 'Discard rate: Collect only' in body
    assert 'Incoming errors: Unknown' in body
    assert 'Incoming discards: Unknown' in body
    assert before == [count(m, t) for t in ('sensor_channel_samples', 'operational_events', 'operational_alerts')]


def test_independent_rate_policy_and_freshness(console):
    m = setup(console)
    at = time.time()-20
    save(m, [row()], at)
    item = m.channels.for_device('sw', 'interface.status', '1')
    m.channels.save_policy(item['id'], item['revision'], 'oper', {'in_errors_ps': {'warning_above': 0}}, 'test')
    token = console.session()
    body = fragment(console, token)
    assert 'Incoming errors: Unknown' in body
    save(m, [row(in_errors=15, uptime_ticks=101000)], at+10)
    body = fragment(console, token)
    assert 'Link-state: Collect only' in body
    assert 'Error rate: Selected' in body
    assert 'Discard rate: Collect only' in body
    assert 'Incoming errors: 0.5 /s' in body
    assert 'Incoming discards: 0 /s' in body
    status, _, detail = console.request('GET', '/sensor-channels?id='+item['id'], token=token)
    assert status == 200 and 'Current configured interface policy' in detail
    latest = m.channels.get(item['id'])
    m.channels.save_policy(item['id'], latest['revision'], 'oper', {'oper': {}}, 'test')
    body = fragment(console, token)
    assert 'Link-state: Selected' in body and 'Error rate: Collect only' in body
    assert 'Incoming errors: Unknown' in body


def test_legacy_cumulative_counter_not_called_measurement_alert(console):
    m = setup(console)
    at = time.time()-20
    save(m, [row()], at)
    save(m, [row(uptime_ticks=101000)], at+10)
    m.sensors.upsert('interface.errors', device='sw', resource='1', value='30', unit='count',
                     status='WARNING', message='legacy cumulative count', source='interface_stats')
    assert m.sensors.list(device='sw', sensor_type='interface.errors')[0]['status'] == 'WARNING'
    status, _, body = console.request('GET', '/snmp?device=sw', token=console.session())
    assert status == 200
    assert 'legacy counter observation(s); rate not established' in body
    assert '1 interface(s) with measurement alerts' not in body


def test_saved_wire_event_distinguishes_observation_and_alert(console):
    m = setup(console)
    event = m.events.record(source_type='snmp_trap', source='fixture', device='sw', event_type='LINK_DOWN',
                            severity='MAJOR', interface='Gi1', ifindex='1', metadata={'protocol':'snmp-trap'},
                            allow_suppression=False)
    before = dict(m.events.get(event['id']))
    status, _, body = console.request('GET', '/events?id='+str(event['id']), token=console.session())
    assert status == 200
    assert 'Saved wire trap is observation evidence, not a confirmed link alert.' in body
    assert 'Recorded suppression: Not marked suppressed' in body
    assert 'not proof of notification delivery' in body
    assert dict(m.events.get(event['id'])) == before


def test_saved_counter_event_does_not_attribute_current_policy(console):
    m = setup(console)
    at = time.time()-20
    save(m, [row()], at)
    item = m.channels.for_device('sw', 'interface.status', '1')
    m.channels.save_policy(item['id'], item['revision'], 'oper', {'in_errors_ps': {'warning_above': 0}}, 'test')
    save(m, [row(in_errors=15, uptime_ticks=101000)], at+10)
    event = next(e for e in m.events.list(device='sw') if e['event_type']=='interface.errors.warning')
    before = dict(m.events.get(event['id']))
    status, _, body = console.request('GET', '/events?id='+str(event['id']), token=console.session())
    assert status == 200
    assert 'Saved cumulative count is not the evaluated rate.' in body
    assert 'Current related Sensor is not proof of the historical policy or interface identity.' in body
    assert dict(m.events.get(event['id'])) == before


def test_timing_only_rule_is_not_numeric_threshold_and_counter_reset_is_unknown(console):
    m = setup(console)
    at = time.time()-30
    save(m, [row()], at)
    item = m.channels.for_device('sw', 'interface.status', '1')
    m.channels.save_policy(item['id'], item['revision'], 'oper', {'in_errors_ps': {'trigger_seconds': 2}}, 'test')
    save(m, [row(in_errors=15, uptime_ticks=101000)], at+10)
    token = console.session()
    body = fragment(console, token)
    assert 'Error rate: Collect only' in body and 'Incoming errors: 0.5 /s' in body
    save(m, [row(in_errors=1, uptime_ticks=10)], at+20)
    body = fragment(console, token)
    assert 'Incoming errors: Unknown' in body and 'Outgoing discards: Unknown' in body


def test_legacy_link_event_is_not_claimed_to_be_wire_evidence(console):
    m = setup(console)
    event = m.events.record(source_type='snmp_trap', source='fixture', device='sw', event_type='LINK_UP',
                            severity='INFO', interface='Gi1', ifindex='1', metadata={},
                            allow_suppression=False)
    m.db.conn.execute('UPDATE operational_events SET suppressed=1 WHERE id=?', (event['id'],))
    m.db.conn.commit()
    before = dict(m.events.get(event['id']))
    status, _, body = console.request('GET', '/events?id='+str(event['id']), token=console.session())
    assert status == 200
    assert 'Recorded suppression: Marked suppressed' in body
    assert 'Saved wire trap is observation evidence' not in body
    assert dict(m.events.get(event['id'])) == before
