"""Offline review packs: fixed choices, persisted metadata, no monitoring authority."""
import json

import pytest
from test_web_ux import console as console_fixture
from netconfig import template_catalog as catalog
from netconfig.device_templates import DeviceTemplates, PRESETS, starter_data, validated_review_pack

console = console_fixture


def service(console):
    console.m.settings['optional_device_templates'] = True
    return DeviceTemplates(console.m)


@pytest.mark.parametrize('family', list(PRESETS))
def test_family_selection_saved_and_reopened_without_runtime_configuration(console, family, monkeypatch):
    s = service(console)
    m = console.m
    def forbidden(*args, **kwargs):
        pytest.fail('review save/preview must not write inventory, configure Ping or read credential values')
    monkeypatch.setattr(m.inv, 'upsert', forbidden)
    monkeypatch.setattr(m.ping, 'configure', forbidden)
    readiness = []
    monkeypatch.setattr(m, 'vault_ready', lambda: readiness.append('existing status check') or False)
    monkeypatch.setattr(m.vault, 'get_secret', forbidden)
    monkeypatch.setattr(m.vault, 'list_secrets', forbidden)
    selected = list(reversed(catalog.FAMILIES[family]))
    s.save_preset('pack', family, 'tester', capabilities=selected)
    assert readiness == []
    data = json.loads(DeviceTemplates(m).get('pack')['data'])
    expected = catalog.selection(family, selected)
    assert data == dict(starter_data(family), review_pack=expected)
    assert expected['selected'] == list(catalog.FAMILIES[family])
    p = s.preview('pack', 'name,host\nexample,192.0.2.10')
    assert readiness == ['existing status check']
    assert p['review_pack'] == expected
    assert not p['rows'][0]['errors']
    row = p['rows'][0]
    assert row['values']['enabled'] is False
    assert not row['values']['monitor_ports'] and not row['values']['monitor_urls']
    assert 'ping_profile' not in row and 'review_pack' not in row['values']
    assert not m.inv.all()


@pytest.mark.parametrize('family,chosen', [
    ('router', ['http']), ('switch', ['disk']), ('firewall', ['service']),
    ('linux', ['vpn']), ('windows', ['interfaces']), ('application', ['cpu']),
    ('application', ['service']), ('router', ['vpn']), ('switch', ['interface_alerts']),
    ('application', ['tls']), ('linux', ['cpu', 'cpu']), ('linux', []),
    ('linux', 'cpu'), ('linux', [None]), ('linux', [{'id':'cpu'}]),
    ('unknown', ['cpu']), ('linux', ['<script>']),
])
def test_incompatible_or_malformed_choices_refused(family, chosen):
    with pytest.raises(ValueError):
        catalog.selection(family, chosen)


@pytest.mark.parametrize('field,bad', [
    ('enabled', True), ('enabled', 0), ('secret_ref', 'sentinel'),
    ('monitor_urls', 'sentinel'), ('monitor_ports', 'sentinel'),
    ('netflow', True), ('device_type', 'application'),
    ('tags', ['windows']), ('ping_profile', {'enabled':False}),
    ('extra', 'unrecognized'),
])
def test_saved_pack_rejects_configuration_drift(field, bad):
    data = dict(starter_data('linux'), review_pack=catalog.selection('linux', ['cpu']))
    data[field] = bad
    with pytest.raises(ValueError):
        validated_review_pack(data)


@pytest.mark.parametrize('metadata', [None, {}, {'version': True, 'preset':'linux','selected':['cpu']},
    {'version':2,'preset':'linux','selected':['cpu']}, {'version':1,'preset':'linux','selected':['vpn']},
    {'version':1,'preset':'linux','selected':['memory','cpu']},
    {'version':1,'preset':'linux','selected':['cpu'],'extra':'sentinel'}])
def test_saved_pack_schema_strict(metadata):
    data = dict(starter_data('linux'), review_pack=metadata)
    with pytest.raises(ValueError):
        validated_review_pack(data)


def test_explicit_review_apply_still_only_disabled_starter(console, monkeypatch):
    s = service(console)
    s.save_preset('pack', 'firewall', 'tester', capabilities=['vpn','interfaces','interface_alerts'])
    m = console.m
    monkeypatch.setattr(m.ping,'configure',lambda *a,**k:pytest.fail('review metadata must not configure Ping'))
    p = s.preview('pack','name,host\nexample,192.0.2.10')
    assert s.apply(p,'tester')['saved'] == ['example']
    d = m.inv.get('example')
    assert not d['enabled'] and not d['snmp_version'] and not d['snmp_ref']
    assert not d['monitor_ports'] and not d['monitor_urls'] and not d['netflow']
    assert 'review_pack' not in d


def test_preview_digest_rechecks_changed_review_pack(console):
    s = service(console)
    s.save_preset('pack','linux','tester',capabilities=['cpu'])
    p = s.preview('pack','name,host\nexample,192.0.2.10')
    data = json.loads(s.get('pack')['data'])
    data['review_pack'] = catalog.selection('linux',['memory'])
    s.conn.execute('UPDATE device_setup_templates SET data=? WHERE name=?',(json.dumps(data),'pack'))
    s.conn.commit()
    with pytest.raises(ValueError, match='changed'):
        s.apply(p,'tester')
    assert not console.m.inv.all()


def test_corrupted_pack_cannot_preview_or_apply(console):
    s = service(console)
    s.save_preset('pack','linux','tester',capabilities=['cpu'])
    p = s.preview('pack','name,host\nexample,192.0.2.10')
    data = json.loads(s.get('pack')['data']); data['enabled'] = True
    s.conn.execute('UPDATE device_setup_templates SET data=? WHERE name=?',(json.dumps(data),'pack'))
    s.conn.commit()
    for fn,args in [(s.preview,('pack',p['text'])),(s.apply,(p,'tester'))]:
        with pytest.raises(ValueError,match='disabled credential-free'):
            fn(*args)
    assert not console.m.inv.all()


def test_legacy_starter_snapshot_unchanged(console):
    s = service(console)
    s.save_preset('legacy','linux','tester')
    assert json.loads(s.get('legacy')['data']) == starter_data('linux')
    assert 'review_pack' not in s.preview('legacy','name,host\nexample,192.0.2.10')


def test_invalid_selection_does_not_create_or_overwrite(console):
    s = service(console)
    s.save_preset('existing','linux','tester',capabilities=['cpu'])
    before = s.get('existing')
    for name, choice in [('new',['vpn']),('existing',['memory'])]:
        with pytest.raises(ValueError):
            s.save_preset(name,'linux','tester',capabilities=choice)
    assert s.all()==[before]


def test_http_review_pack_gate_save_preview_and_no_apply(console):
    m=console.m;admin=console.session()
    form={'csrf':'ux-csrf','action':'review_preset','name':'pack','preset':'application','capability':['http','tls']}
    assert console.request('POST','/device-template-action',form,token=admin)[0]==403
    m.settings['optional_device_templates']=True
    assert console.request('POST','/device-template-action',form,token=console.session('viewer'))[0]==403
    assert console.request('POST','/device-template-action',{**form,'csrf':'bad'},token=admin)[0]==403
    code,_,body=console.request('GET','/device-templates',token=admin)
    assert code==200 and 'Monitoring review packs' in body and 'Save starter preset' in body
    for family in catalog.FAMILIES:
        assert f'name=preset value="{family}"' in body
    code,_,body=console.request('POST','/device-template-action',form,token=admin)
    assert code==200 and 'Disabled credential-free review pack saved' in body
    assert 'Review-only Application pack' in body and 'device compatibility Unknown' in body
    code,_,body=console.request('POST','/device-template-action',{'csrf':'ux-csrf','action':'preview','name':'pack','devices':'name,host\nexample,192.0.2.10'},token=admin)
    assert code==200 and 'Review new devices' in body and 'Review-only Application pack' in body
    assert not m.inv.all()


@pytest.mark.parametrize('override', [
    {'capability':['cpu','vpn']}, {'capability':['cpu','cpu']},
    {'preset':['linux','windows']}, {'enabled':'yes'}, {'capability':[]},
    {'name':['pack','other']}, {'monitor_ports':'sentinel'},
])
def test_http_review_pack_rejects_mixed_or_unexpected_fields(console, override):
    s=service(console)
    form={'csrf':'ux-csrf','action':'review_preset','name':'pack','preset':'linux','capability':['cpu']}
    code,_,body=console.request('POST','/device-template-action',{**form,**override},token=console.session())
    assert code==400 and not s.all() and not console.m.inv.all()


def test_review_pack_audit_failure_rolls_back(console, monkeypatch):
    s=service(console)
    s.all()  # existing bootstrap, outside the save transaction
    def fail(*args, **kwargs):
        raise RuntimeError('synthetic audit failure')
    monkeypatch.setattr(console.m.db,'audit',fail)
    with pytest.raises(RuntimeError,match='audit failure'):
        s.save_preset('pack','linux','tester',capabilities=['cpu'])
    assert not s.all() and not console.m.inv.all()


def test_review_pack_feature_off_stops_save_and_preview(console):
    s=service(console)
    s.save_preset('pack','linux','tester',capabilities=['disk'])
    console.m.settings['optional_device_templates']=False
    with pytest.raises(ValueError,match='is off'):
        s.save_preset('other','linux','tester',capabilities=['cpu'])
    with pytest.raises(ValueError,match='is off'):
        s.preview('pack','name,host\nexample,192.0.2.10')


def test_catalog_preserves_existing_preset_and_category_boundary():
    assert list(catalog.FAMILIES)==list(PRESETS)
    assert set(catalog.CAPABILITIES)==set().union(*map(set,catalog.FAMILIES.values()))
    for family,kind in PRESETS.items():
        data=starter_data(family)
        assert data['device_type']==kind[0] and data['enabled'] is False
        assert not any(data[k] for k in ('secret_ref','snmp_ref','enable_ref','monitor_ports','monitor_urls','netflow','config_collect_command'))
