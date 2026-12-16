"""Bounded saved-identity presentation; no device acquisition or identity matching."""
import re
from html import unescape

import pytest

from netconfig.topology import identity_view
from netconfig.web_ui import _managed_identity_table
from test_web_ux import console, _device


def cells(body):
    return [[unescape(c) for c in re.findall(r'<td>(.*?)</td>', row)]
            for row in re.findall(r'<tr>(.*?)</tr>', body)]


def test_projection_source_opt_in_only():
    inventory = [{'name': 'fixture'}, {'name': 'missing'}]
    records = [{'device': 'fixture', 'source': 'saved-fixture', 'ts': 1,
                'chassis_id': 'id', 'chassis_serial': 'serial'}]
    before = [dict(r) for r in records]
    legacy = identity_view(inventory, records, [])
    ui = identity_view(inventory, records, [], include_source=True)
    assert [r.pop('source') for r in ui] == ['saved-fixture', '']
    assert ui == legacy and records == before
    assert all('source' not in r for r in legacy)


def test_separate_fields_and_record_provenance():
    row = {'device': 'fixture', 'sys_name': 'system', 'chassis_serial': 'SER',
           'chassis_mac': 'MAC', 'chassis_id': 'ID', 'chassis_model': 'MODEL',
           'sys_cap_enabled': 'cap', 'source': 'saved-source', 'ts': 1,
           'interfaces': [{'ts': 999}]}
    body = _managed_identity_table([row])
    assert cells(body)[1] == ['fixture', 'system', 'SER', 'MAC', 'ID', 'MODEL',
                              'cap', 'saved-source', '1970-01-01 00:00:01 UTC', '1']
    assert 'not independent per-field verification' in body
    assert 'OS and module coverage are not established' in body
    assert 'not a complete hardware inventory' in body


def test_missing_values_not_inferred_from_other_fields():
    row = {'device': 'fixture', 'chassis_id': 'ID', 'chassis_mac': 'MAC',
           'chassis_serial': ' ', 'chassis_model': None, 'sys_descr': 'not a model',
           'source': None, 'interfaces': [{'ts': 99}]}
    body = _managed_identity_table([row])
    assert cells(body)[1] == ['fixture', 'Unknown', 'Unknown', 'MAC', 'ID',
                              'Unknown', 'Unknown', 'Unknown', 'Unknown', '1']
    assert 'not a model' not in body


@pytest.mark.parametrize('ts', [None, 0, -1, True, float('nan'), float('inf'), '2026-12-12', 10**100])
def test_invalid_observation_time_is_unknown(ts):
    assert cells(_managed_identity_table([{'ts': ts}]))[1][-2] == 'Unknown'


def test_all_display_values_escaped():
    fields = ('device', 'sys_name', 'chassis_serial', 'chassis_mac', 'chassis_id',
              'chassis_model', 'sys_cap_enabled', 'source')
    body = _managed_identity_table([{k: '<fixture>&' for k in fields}])
    assert '<fixture>' not in body
    assert body.count('&lt;fixture&gt;&amp;') == len(fields)


def test_empty_table():
    assert 'colspan="10"' in _managed_identity_table([])
    assert 'No saved managed identity rows available' in _managed_identity_table([])


def test_existing_authorized_page_preserves_saved_rows(console, monkeypatch):
    m = console.m
    _device(m, 'fixture', '192.0.2.10')
    _device(m, 'missing', '192.0.2.11')
    m.db.set_topology_device_identity('fixture', {'chassis_serial': 'SER-ONE',
        'chassis_mac': 'MAC-ONE', 'chassis_id': 'ID-ONE', 'chassis_model': 'MODEL-ONE',
        'source': 'saved-fixture'}, observed_at=1)
    before = m.db.get_topology_device_identities()
    monkeypatch.setattr(m, '_connect', lambda *a, **k: pytest.fail('GET must not connect'))
    assert all('source' not in r for r in m.topology_identities())
    code, headers, body = console.request('GET', '/topology', token=console.session('viewer'))
    assert code == 200 and headers['Cache-Control'] == 'no-store'
    panel = body.split('<h3>Managed identity</h3>', 1)[1].split('</table>', 1)[0]
    assert cells(panel)[1] == ['fixture', 'Unknown', 'SER-ONE', 'MAC-ONE', 'ID-ONE',
                               'MODEL-ONE', 'Unknown', 'saved-fixture', '1970-01-01 00:00:01 UTC', '0']
    assert cells(panel)[2] == ['missing'] + ['Unknown'] * 8 + ['0']
    assert 'action="/topology-discover"' not in body
    assert m.db.get_topology_device_identities() == before
    code, _, body = console.request('GET', '/topology')
    assert 'SER-ONE' not in body and 'saved-fixture' not in body
