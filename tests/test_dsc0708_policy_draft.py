"""Pure policy proposals and existing authenticated template-console path."""
import re
import pytest
from test_web_ux import console as console_fixture
from netconfig import template_catalog as catalog
from netconfig.template_policy_draft import fields, review, channel_summary
from netconfig.device_templates import DeviceTemplates

console = console_fixture


def pack(family, selected=None):
    return catalog.selection(family, list(catalog.FAMILIES[family]) if selected is None else selected)


def blank(p):
    return {f['key']: '' for f in fields(p)}


@pytest.mark.parametrize('family', list(catalog.FAMILIES))
def test_full_family_proposals_are_unbound(family):
    p = pack(family)
    rows = review(p, blank(p))
    assert [r['capability'] for r in rows] == p['selected']
    assert all(r['status'] in {'Unresolved profile', 'Unbound — not deployable'} for r in rows)
    assert all(f['proposed'] is None and f['saved'] == 'Not recorded' for r in rows for f in r['fields'])
    assert all(not r['fields'] for r in rows if r['capability'] in ('hardware','vpn'))
    assert not any(k in str(rows) for k in ('secret_ref', 'monitor_urls', 'config_collect_command'))


def test_numeric_diff_and_explicit_zero():
    p = pack('linux', ['cpu'])
    data = blank(p)
    data.update({'cpu.value.warning_above':'75.5', 'cpu.value.critical_above':'90',
                 'cpu.value.hysteresis':'5', 'cpu.value.trigger_seconds':'0'})
    rows = {f['rule']:f for f in review(p,data)[0]['fields']}
    assert rows['warning_above']['proposed'] == 75.5
    assert rows['trigger_seconds']['proposed'] == 0
    assert rows['trigger_seconds']['change'] == 'Proposal only'
    assert rows['recovery_seconds']['change'] == 'Unspecified'


@pytest.mark.parametrize('bad', ['NaN','Infinity','-1','1e3',' 5','101','1.1234567','<script>','１２'])
def test_percent_values_rejected(bad):
    p = pack('linux',['memory']); data = blank(p); data['memory.value.warning_above'] = bad
    with pytest.raises(ValueError):
        review(p,data)


@pytest.mark.parametrize('values', [
    {'cpu.value.warning_above':'90','cpu.value.critical_above':'80'},
    {'cpu.value.trigger_seconds':'86401'}, {'cpu.value.trigger_seconds':'1.5'},
    {'cpu.value.hysteresis':'5'}, {'disk.value.warning_above':'20'},
])
def test_invalid_policy_values_and_cross_family(values):
    p = pack('linux',['cpu']); data = blank(p); data.update(values)
    with pytest.raises(ValueError):
        review(p,data)


def test_tls_lower_bound_order_and_dependencies():
    p = pack('application'); data=blank(p)
    data.update({'tls.expiry_days.warning_below':'30','tls.expiry_days.critical_below':'7'})
    assert review(p,data)[1]['fields']
    data['tls.expiry_days.critical_below']='40'
    with pytest.raises(ValueError):
        review(p,data)
    with pytest.raises(ValueError):
        pack('application',['tls'])


def test_interface_alerts_use_lookup_only():
    p=pack('switch',['interfaces','interface_alerts']); data=blank(p)
    assert {f['rule'] for f in fields(p) if f['capability']=='interface_alerts'} == {'trigger_seconds','recovery_seconds'}
    data['interface_alerts.oper.warning_above']='2'
    with pytest.raises(ValueError):
        review(p,data)


def test_missing_fields_rejected():
    p=pack('linux',['cpu']); data=blank(p); data.pop(next(iter(data)))
    with pytest.raises(ValueError):
        review(p,data)


def setup(console, family='linux', selected=None):
    console.m.settings['optional_device_templates']=True
    s=DeviceTemplates(console.m)
    p=pack(family,selected)
    revision=s.save_preset('pack',family,'tester',capabilities=p['selected'])
    form={'csrf':'ux-csrf','action':'draft_open','name':'pack','revision':revision}
    return s,p,form


def test_web_open_review_without_write_or_authority(console, monkeypatch):
    s,p,form=setup(console,'firewall')
    admin=console.session()
    before=s.all(); changes=console.m.db.conn.total_changes
    def forbidden(*a,**kw):
        pytest.fail('draft must not access runtime authority')
    monkeypatch.setattr(console.m.inv,'upsert',forbidden)
    monkeypatch.setattr(console.m.vault,'get_secret',forbidden)
    monkeypatch.setattr(console.m.vault,'list_secrets',forbidden)
    readiness = []
    monkeypatch.setattr(console.m,'vault_ready',lambda: readiness.append('existing shell status') or False)
    monkeypatch.setattr(console.m.ping,'configure',forbidden)
    code,h,body=console.request('POST','/device-template-action',form,token=admin)
    assert code==200 and h['Cache-Control']=='no-store' and 'Unresolved profile' in body
    assert 'name=action value=apply' not in body and 'Actual compatibility: Unknown' in body
    assert set(re.findall(r'<input name="([a-z_.]+)" maxlength=24',body))==set(blank(p))
    proposal={**form,'action':'draft_review',**blank(p),'cpu.value.warning_above':'80'}
    code,h,body=console.request('POST','/device-template-action',proposal,token=admin)
    assert code==200 and 'Draft difference review' in body and '80 %' in body and 'No data was saved' in body
    assert h['Cache-Control']=='no-store' and console.m.db.conn.total_changes==changes and s.all()==before
    assert not console.m.inv.all()
    assert readiness == ['existing shell status'] * 4  # _topright checks twice per response


def test_web_template_list_and_stale_revision(console):
    s,p,form=setup(console,'linux',['cpu'])
    admin=console.session()
    code,_,body=console.request('GET','/device-templates',token=admin)
    assert code==200 and 'Review disabled policy draft' in body
    s.delete('pack',form['revision'],'tester')
    s.save_preset('pack','linux','tester',capabilities=['cpu'])
    assert console.request('POST','/device-template-action',form,token=admin)[0]==400


@pytest.mark.parametrize('override',[{'revision':'bad'},{'name':['pack','other']},{'enabled':'true'},{'action':['draft_open','apply']}])
def test_web_rejects_bad_open(console,override):
    s,p,form=setup(console)
    assert console.request('POST','/device-template-action',{**form,**override},token=console.session())[0]==400


def test_web_access_and_feature_gates(console):
    s,p,form=setup(console)
    admin=console.session()
    assert console.request('POST','/device-template-action',form,token=console.session('viewer'))[0]==403
    assert console.request('POST','/device-template-action',{**form,'csrf':'bad'},token=admin)[0]==403
    console.m.settings['optional_device_templates']=False
    assert console.request('POST','/device-template-action',form,token=admin)[0]==403


def test_web_corrupt_and_ordinary_pack_rejected(console):
    s,p,form=setup(console)
    console.m.db.conn.execute("UPDATE device_setup_templates SET data='{}' WHERE name='pack'")
    console.m.db.conn.commit()
    assert console.request('POST','/device-template-action',form,token=console.session())[0]==400


def test_web_invalid_value_is_not_reflected(console):
    s,p,form=setup(console,'linux',['cpu'])
    code,_,body=console.request('POST','/device-template-action',{**form,'action':'draft_review',**blank(p),
        'cpu.value.warning_above':'<script>alert(123)</script>'},token=console.session())
    assert code==400 and '<script>alert(123)</script>' not in body
    assert 'Draft difference review' not in body


def test_reference_channels_include_noneditable_measurements():
    p=pack('application')
    summary=channel_summary(p)
    assert any(c['label']=='HTTP status' and not c['editable'] for c in summary[0]['channels'])
    assert all(c['label']!='HTTP status' for c in fields(p))


def test_review_does_not_touch_existing_preview_session(console):
    from netconfig import web
    s,p,form=setup(console,'linux',['cpu'])
    admin=console.session()
    prior={'token':'unrelated-existing-preview','preview':{'sentinel':True}}
    web._SESSIONS[admin]['template_preview']=prior
    code,_,body=console.request('POST','/device-template-action',{**form,'action':'draft_review',**blank(p)},token=admin)
    assert code==200 and web._SESSIONS[admin]['template_preview']==prior


def test_corrupt_saved_json_rejected_without_reflecting_content(console):
    s,p,form=setup(console)
    console.m.db.conn.execute("UPDATE device_setup_templates SET data=? WHERE name='pack'", ('<script>invalid</script>',))
    console.m.db.conn.commit()
    code,_,body=console.request('POST','/device-template-action',form,token=console.session())
    assert code==400 and '<script>invalid</script>' not in body
