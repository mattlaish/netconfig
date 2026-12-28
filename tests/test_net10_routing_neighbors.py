"""NET-10 BGP/OSPF neighbour sessions: collection, durable save, alerts, page."""
import time

import pytest

from netconfig import monitor_persistence as p, snmp
from netconfig.routing_neighbors import record_transitions, transitions
from test_interface_channels import row as iface_row
from test_monitor_resilience import m  # noqa: F401
from test_web_ux import _device, console  # noqa: F401

BGP, OSPF = '.1.3.6.1.2.1.15.3.1', '.1.3.6.1.2.1.14.10.1'


def peer(neighbor='10.0.0.2', state='established', protocol='bgp', **kw):
    base = dict(protocol=protocol, neighbor=neighbor, remote_as='65001' if protocol == 'bgp' else '',
                router_id='' if protocol == 'bgp' else '1.1.1.1', state=state, admin_state='start' if protocol == 'bgp' else '',
                established_seconds='3600' if state == 'established' else '', transitions='2')
    return dict(base, **kw)


def test_walk_parses_bgp_and_ospf_tables(monkeypatch):
    def walk(host, columns, **kw):
        if columns[0].startswith(BGP):
            return {'10.0.0.2': {BGP + '.2': 6, BGP + '.3': 2, BGP + '.9': 65001, BGP + '.15': 3, BGP + '.16': 7200},
                    '10.0.0.3': {BGP + '.2': 1, BGP + '.3': 1, BGP + '.9': 65002},
                    'bogus': {BGP + '.2': 6}}
        return {'10.1.0.2.0': {OSPF + '.3': b'\x01\x01\x01\x01', OSPF + '.6': 8, OSPF + '.7': 5},
                '0.0.0.0.12': {OSPF + '.3': '2.2.2.2', OSPF + '.6': 4}}
    monkeypatch.setattr(snmp, 'walk_table', walk)
    rows = {(r['protocol'], r['neighbor']): r for r in snmp.poll_routing_neighbors('192.0.2.1')}
    assert rows[('bgp', '10.0.0.2')] == dict(protocol='bgp', neighbor='10.0.0.2', remote_as='65001', router_id='',
                                             state='established', admin_state='start', established_seconds='7200',
                                             transitions='3')
    assert rows[('bgp', '10.0.0.3')]['state'] == 'idle' and rows[('bgp', '10.0.0.3')]['admin_state'] == 'stop'
    assert rows[('ospf', '10.1.0.2')]['router_id'] == '1.1.1.1' and rows[('ospf', '10.1.0.2')]['state'] == 'full'
    assert rows[('ospf', 'ifindex:12')]['state'] == 'twoWay'
    assert len(rows) == 4


def test_transitions_only_for_sessions_that_were_up():
    before = [peer(), peer('10.0.0.9', 'idle'), peer('10.1.0.2', 'full', 'ospf'), peer('10.0.0.5')]
    after = [peer(state='active'), peer('10.0.0.9', 'established'), peer('10.0.0.5', 'idle', admin_state='stop')]
    kinds = {(t[0], t[1]): t[4] for t in transitions(before, after)}
    assert kinds == {('bgp', '10.0.0.2'): 'down', ('bgp', '10.0.0.9'): 'up', ('ospf', '10.1.0.2'): 'down'}
    assert transitions([], [peer('10.0.0.7', 'idle')]) == []   # first poll never alerts


def save(m, dev, payload, stamp, token):
    return p.persist_snmp_raw(m, dev, 'network_tables', payload, observed_at=stamp, sample_token=token)


def tables(routing=None):
    base = {'ip_neighbors': [{'ip': '192.0.2.10', 'mac': '00:11:22:33:44:55', 'address_family': 'ipv4', 'ifindex': '1', 'source': 'fixture'}],
            'vlan_fdb': [{'mac': '00:11:22:33:44:55', 'vlan_id': '10', 'fdb_id': '10', 'bridge_port': '1', 'ifindex': '1', 'ifdescr': 'eth1', 'source': 'fixture'}]}
    if routing is not None:
        base['routing_neighbors'] = routing
    return base


def test_saved_with_network_tables_and_kept_when_not_walked(m):
    _device(m, 'sw', '192.0.2.1', snmp_version='v2c')
    dev = m.inv.get('sw')
    stamp = time.time() - 30
    assert save(m, dev, tables([peer(), peer('10.1.0.2', 'full', 'ospf')]), stamp, 'one') is True
    saved = m.db.get_routing_neighbors('sw')
    assert [(r['protocol'], r['neighbor'], r['state'], r['ts']) for r in saved] == [
        ('bgp', '10.0.0.2', 'established', stamp), ('ospf', '10.1.0.2', 'full', stamp)]
    save(m, dev, tables(), stamp + 5, 'two')                  # walk failed: no key, rows kept
    assert m.db.get_routing_neighbors('sw') == saved
    save(m, dev, tables([]), stamp + 10, 'three')             # complete empty walk replaces
    assert m.db.get_routing_neighbors('sw') == []
    with pytest.raises(ValueError):
        save(m, dev, dict(tables([peer()]), extra=[]), stamp + 15, 'four')


def test_alert_opens_on_drop_and_resolves_on_return(m):
    m.settings['workspace_alerts'] = 'on'
    _device(m, 'rtr', '192.0.2.2', snmp_version='v2c')
    record_transitions(m, 'rtr', [peer()], [peer(state='idle')])
    alerts = m.db.list_operational_alerts(state='OPEN')
    assert len(alerts) == 1 and 'left Established: now idle' in alerts[0]['message']
    record_transitions(m, 'rtr', [peer(state='idle')], [peer(state='active')])     # still down: no new alert
    assert len(m.db.list_operational_alerts(state='OPEN')) == 1
    record_transitions(m, 'rtr', [peer(state='active')], [peer()])
    assert m.db.list_operational_alerts(state='OPEN') == []
    # An OSPF adjacency that disappears, then comes back.
    record_transitions(m, 'rtr', [peer('10.1.0.2', 'full', 'ospf')], [])
    assert 'no longer listed' in m.db.list_operational_alerts(state='OPEN')[0]['message']
    record_transitions(m, 'rtr', [], [peer('10.1.0.2', 'full', 'ospf')])
    assert m.db.list_operational_alerts(state='OPEN') == []


def test_full_poll_saves_neighbors_raises_alert_and_shows_them(console, monkeypatch):
    from netconfig import manager as module
    m = console.m
    m.settings['workspace_alerts'] = 'on'
    _device(m, 'core', '192.0.2.3', snmp_version='v2c', device_type='network')
    state = {'peer': 'established'}
    monkeypatch.setattr(module._snmp, 'poll_system', lambda *a, **k: {'reachable': True, 'sysobjectid': '1.3.6.1.4.1.9', 'uptime_ticks': 1000})
    monkeypatch.setattr(module._snmp, 'poll_interfaces', lambda *a, **k: [iface_row()])
    monkeypatch.setattr(module._snmp, 'poll_ip_neighbors', lambda *a, **k: tables()['ip_neighbors'])
    monkeypatch.setattr(module._snmp, 'poll_vlan_fdb', lambda *a, **k: tables()['vlan_fdb'])
    monkeypatch.setattr(module._snmp, 'poll_routing_neighbors', lambda *a, **k: [peer(state=state['peer'])])
    monkeypatch.setattr(m, '_refresh_topology_identity', lambda *a, **k: None)
    monkeypatch.setattr(m, '_poll_vendor_mibs', lambda *a, **k: {'objects': 0})
    monkeypatch.setattr(m, '_discover_neighbors_admitted', lambda *a, **k: [])
    assert m.snmp_poll('core')['ok']
    assert m.db.get_routing_neighbors('core')[0]['state'] == 'established'
    assert m.db.list_operational_alerts(state='OPEN') == []
    state['peer'] = 'idle'
    assert m.snmp_poll('core')['ok']
    assert m.db.get_routing_neighbors('core')[0]['state'] == 'idle'
    assert len(m.db.list_operational_alerts(state='OPEN')) == 1
    # A failed routing walk keeps the saved view and raises nothing new.
    def broken(*a, **k):
        raise snmp.SNMPError('timeout')
    monkeypatch.setattr(module._snmp, 'poll_routing_neighbors', broken)
    assert m.snmp_poll('core')['ok'] and m.db.get_routing_neighbors('core')[0]['state'] == 'idle'
    status, _, body = console.request('GET', '/device?name=core', token=console.session('viewer'))
    assert status == 200 and 'Routing neighbors' in body and '10.0.0.2' in body and 'AS 65001' in body
    m.inv.delete('core')
    assert m.db.get_routing_neighbors('core') == []
