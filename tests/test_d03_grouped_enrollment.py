"""Local administrative grouping of disabled setup snapshots; no real probes."""
import json
import re
import pytest
from test_web_ux import console, _device
from test_optional_templates import setup as ordinary_setup
from test_parity03_inheritance_discovery import discovery_setup
from netconfig.device_templates import DeviceTemplates
from netconfig import manual_discovery as discovery


def configured(console):
    m=console.m
    m.settings.update(optional_device_templates=True, optional_policy_inheritance=True)
    m.inv.add_group('branch')
    _device(m,'existing','192.0.2.10',device_type='system',enabled=True,monitor_ports='tcp/25')
    m.inv.add_to_group('branch','existing')
    s=DeviceTemplates(m)
    s.save_preset('switch','switch','tester',capabilities=['interfaces'])
    return m,s


def grouped(s, text='name,host\na,192.0.2.1\nb,192.0.2.2'):
    return s.preview('switch',text,classification_group='branch')


def configure_site_fixture(m):
    from netconfig.site_collectors import Sites
    m.settings['optional_site_collectors']=True
    Sites(m).configure('retained','Retained Site',['existing'],'tester',active=False)


def assert_no_assignment(m, name):
    assert not m.db.conn.execute('SELECT 1 FROM monitor_device_policies WHERE device=?',(name,)).fetchone()
    assert [tuple(r) for r in m.db.conn.execute('SELECT device,site FROM site_device_assignments').fetchall()]==[('existing','retained')]
    assert not m.db.conn.execute('SELECT 1 FROM channel_sensors WHERE device=?',(name,)).fetchone()


def test_grouped_creation_is_atomic_disabled_and_classification_only(console):
    m,s=configured(console); configure_site_fixture(m)
    from netconfig import monitor_inheritance as policy
    policy.apply(m,policy.preview(m,'group','branch',seconds=180),'tester')
    p=grouped(s)
    assert p['classification']['member_count']==1 and m.inv.group_members('branch')==['existing']
    assert not m.inv.get('a') and not m.inv.get('b')
    assert s.apply(p,'tester')=={'saved':['a','b'],'failed':[]}
    assert m.inv.group_members('branch')==['a','b','existing']
    for name in ('a','b'):
        assert not m.inv.get(name)['enabled']
        assert_no_assignment(m,name)
        assert not m.inv.get(name)['netflow']
    record=m.db.conn.execute("SELECT target,detail FROM audit WHERE action='device_template_group_apply'").fetchone()
    assert record['target']=='branch'
    detail=json.loads(record['detail'])
    assert detail=={'template':'switch','template_revision':p['revision'],'group_review':p['classification']['digest'],'created':['a','b']}
    with pytest.raises(ValueError):
        s.apply(p,'tester')


@pytest.mark.parametrize('change',['membership','recreated','description'])
def test_changed_group_rejects_entire_batch(console,change):
    m,s=configured(console); p=grouped(s)
    if change=='membership':
        m.inv.set_group_members('branch',[])
    elif change=='recreated':
        m.inv.delete_group('branch');m.inv.add_group('branch');m.inv.add_to_group('branch','existing')
    else:
        m.inv.add_group('branch','new description')
    with pytest.raises(ValueError,match='changed'):
        s.apply(p,'tester')
    assert not m.inv.get('a') and not m.inv.get('b')
    assert not m.db.conn.execute("SELECT 1 FROM audit WHERE action='device_template_group_apply'").fetchone()


def test_membership_failure_rolls_back_new_devices_and_audit(console,monkeypatch):
    m,s=configured(console); p=grouped(s); orig=m.inv.add_to_group
    def fail(group, device):
        if device=='b':
            raise RuntimeError('synthetic persistence failure')
        return orig(group,device)
    monkeypatch.setattr(m.inv,'add_to_group',fail)
    with pytest.raises(ValueError,match='no reviewed'):
        s.apply(p,'tester')
    assert m.inv.group_members('branch')==['existing']
    assert not m.inv.get('a') and not m.inv.get('b')
    assert not m.db.conn.execute("SELECT 1 FROM audit WHERE action IN ('device_template_apply','device_template_group_apply')").fetchone()


def test_grouping_requires_disabled_template_and_admin(console):
    m,s=configured(console); ordinary_setup(console)
    with pytest.raises(ValueError,match='disabled'):
        s.preview('web','name,host\na,192.0.2.1',classification_group='branch')
    p=grouped(s);m.users.set_disabled('tester',True)
    with pytest.raises(ValueError,match='Administrator'):
        s.apply(p,'tester')
    assert not m.inv.get('a')


def test_csv_extra_or_missing_columns_rejected(console):
    m,s=configured(console)
    for text in ('name,host\na,192.0.2.1,extra','name,host\na'):
        with pytest.raises(ValueError,match='exactly'):
            grouped(s,text)


def reviewed(console,monkeypatch):
    m,s=configured(console);m,seen=discovery_setup(console,monkeypatch)
    ident=discovery.scan(m,discovery.plan(['192.0.2.2'],[]),'tester')
    discovery.review(m,ident,'tester')
    return m,s,ident,seen


def test_discovery_grouped_web_confirmation_records_exact_evidence(console,monkeypatch):
    m,s,ident,seen=reviewed(console,monkeypatch); configure_site_fixture(m)
    admin=console.session()
    form={'csrf':'ux-csrf','action':'template','run':ident,'name':'switch','devices':'name,host\nnew,192.0.2.2','classification_group':'branch'}
    assert console.request('POST','/discovery-action',form,token=console.session('viewer'))[0]==403
    assert console.request('POST','/discovery-action',{**form,'csrf':'bad'},token=admin)[0]==403
    status,_,html=console.request('POST','/discovery-action',form,token=admin)
    assert status==200 and 'Classification group:' in html and ident in html and 'No selected policy parent or Site assignment' in html
    token=re.search(r'name=preview_token value="([^"]+)"',html)[1]
    assert not m.inv.get('new')
    assert console.request('POST','/device-template-action',{'csrf':'ux-csrf','action':'apply','preview_token':token},token=admin)[0]==200
    assert not m.inv.get('new')['enabled'] and m.inv.group_members('branch')==['existing','new']
    assert_no_assignment(m,'new')
    row=m.db.conn.execute("SELECT target,detail FROM audit WHERE action='device_template_discovery_apply'").fetchone()
    assert row['target']==ident and len(json.loads(row['detail'])['review'])==64
    assert len(seen)==1
    assert console.request('POST','/device-template-action',{'csrf':'ux-csrf','action':'apply','preview_token':token},token=admin)[0]==400


def test_changed_review_evidence_rejected_even_if_candidate_still_eligible(console,monkeypatch):
    m,s,ident,seen=reviewed(console,monkeypatch)
    p=s.preview('switch','name,host\nnew,192.0.2.2',classification_group='branch',discovery_run_id=ident)
    row=m.db.conn.execute('SELECT results_json FROM manual_discovery_runs WHERE id=?',(ident,)).fetchone()
    data=json.loads(row[0]);data[0]['observed_at']-=1
    m.db.conn.execute('UPDATE manual_discovery_runs SET results_json=? WHERE id=?',(json.dumps(data),ident));m.db.conn.commit()
    with pytest.raises(ValueError,match='changed'):
        s.apply(p,'tester')
    assert not m.inv.get('new') and m.inv.group_members('branch')==['existing'] and len(seen)==1


def test_dismissed_review_refuses_grouped_apply(console,monkeypatch):
    m,s,ident,seen=reviewed(console,monkeypatch)
    p=s.preview('switch','name,host\nnew,192.0.2.2',classification_group='branch',discovery_run_id=ident)
    discovery.dismiss(m,ident,'not approved','tester')
    with pytest.raises(ValueError,match='Review'):
        s.apply(p,'tester')
    assert not m.inv.get('new') and len(seen)==1
