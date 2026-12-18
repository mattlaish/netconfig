"""DEP-08 saved link policy review; no inference or new selection authority."""
import time
import pytest
from test_interface_channels import console, setup, row, save
from test_web_ux import _device


def review(console, role='viewer', path='/snmp?device=sw'):
    code, _, body = console.request('GET', path, token=console.session(role))
    assert code == 200
    return body.split('Saved interface link policy review</summary>', 1)[1].split('</details>', 1)[0]


def seed(console):
    m = setup(console)
    save(m, [row(), row(ifindex='2', name='Gi2', descr='WAN')], time.time()-10)
    return m


def test_exact_saved_selection_and_revision(console):
    m = seed(console)
    a = m.channels.for_device('sw','interface.status','1')
    b = m.channels.for_device('sw','interface.status','2')
    m.channels.save_policy(a['id'], a['revision'], 'oper', {'oper': {}}, 'test')
    a = m.channels.get(a['id'])
    out = review(console)
    assert 'Displayed link policies: 2; Selected: 1; Collect only: 1.' in out
    assert f'<td>1</td><td>Selected</td><td><code>{a["revision"]}</code>' in out
    assert f'<td>2</td><td>Collect only</td><td><code>{b["revision"]}</code>' in out
    assert f'/sensor-channels?id={a["id"]}' in out and f'/sensor-channels?id={b["id"]}' in out
    assert 'Not an inventory of current physical interfaces' in out
    assert '<form' not in out and 'WAN' not in out


def test_numeric_policy_not_link_selection(console):
    m = seed(console)
    a = m.channels.for_device('sw','interface.status','1')
    m.channels.save_policy(a['id'],a['revision'],'oper',{'in_errors_ps':{'warning_above':0}},'test')
    assert 'Selected: 0; Collect only: 2.' in review(console)


def test_existing_manual_form_and_revision(console):
    m = seed(console)
    a = m.channels.for_device('sw','interface.status','1')
    form = {'csrf':'ux-csrf','id':a['id'],'revision':a['revision'],'primary':'oper','link_alert':'1'}
    assert console.request('POST','/channel-policy',form,token=console.session('viewer'))[0] == 403
    assert 'Selected: 0; Collect only: 2.' in review(console)
    assert console.request('POST','/channel-policy',form,token=console.session())[0] in (302,303)
    assert 'Selected: 1; Collect only: 1.' in review(console)
    assert console.request('POST','/channel-policy',form,token=console.session())[0] == 409
    form.pop('link_alert'); form['revision']=m.channels.get(a['id'])['revision']
    assert console.request('POST','/channel-policy',form,token=console.session())[0] in (302,303)
    assert 'Selected: 0; Collect only: 2.' in review(console)


def test_no_inventory_saved_sensor_is_not_rebound(console):
    m = seed(console)
    a = m.channels.for_device('sw','interface.status','1')
    m.channels.save_policy(a['id'],a['revision'],'oper',{'oper':{}},'test')
    m.db.conn.execute('DELETE FROM interface_stats WHERE device=?',('sw',))
    m.db.conn.commit()
    out = review(console)
    assert 'Selected: 1; Collect only: 1.' in out
    assert f'/sensor-channels?id={a["id"]}' in out
    assert 'Not an inventory of current physical interfaces' in out


def test_scope_and_empty(console):
    m = seed(console)
    _device(m,'other','192.0.2.2',snmp_version='v2c')
    assert 'No saved interface policy in this subset.' in review(console,path='/snmp?device=other')
    assert 'Displayed link policies: 0; Selected: 0; Collect only: 0.' in review(console,path='/snmp?device=other')
    assert console.request('GET','/snmp?device=sw')[0] == 303


def test_get_does_not_write_policy_or_measurements(console, monkeypatch):
    m = seed(console)
    tables=('channel_sensors','sensor_channel_samples','channel_conditions','operational_events','operational_alerts','audit')
    def snapshot():
        return {t:[tuple(r) for r in m.db.conn.execute('SELECT * FROM '+t).fetchall()] for t in tables}
    before = snapshot()
    def refuse(*a,**kw):
        pytest.fail('GET must not collect or change policy')
    monkeypatch.setattr(m.channels,'save_policy',refuse)
    monkeypatch.setattr('netconfig.manager._snmp.poll_interfaces',refuse)
    assert 'Selected: 0; Collect only: 2.' in review(console)
    assert snapshot() == before


def test_bounded_mixed_list_and_escaping():
    from netconfig.web_channels import interface_link_policy_review
    def item(i,typ='network.ping',limits=None):
        return {'id':str(i),'sensor_type':typ,'resource':'<script>','revision':'<rev>','limits':limits or {}}
    items=[item(i) for i in range(499)]+[item('a&b','interface.status',{'oper':{}}),item('outside','interface.status')]
    out=interface_link_policy_review(items)
    assert 'Displayed link policies: 1; Selected: 1; Collect only: 0.' in out
    assert 'List limit reached' in out and 'id=outside' not in out
    assert '&lt;script&gt;' in out and '&lt;rev&gt;' in out and '/sensor-channels?id=a%26b' in out
    assert '<script>' not in out and '<rev>' not in out


def test_device_page_same_review(console):
    seed(console)
    assert 'Selected: 0; Collect only: 2.' in review(console,path='/device?name=sw')


def test_raw_inventory_without_sensor_not_collect_only(console):
    from netconfig.interface_channels import context
    m = setup(console)
    m.inv.set_interfaces('sw',[row()],observed_at=time.time()-10,source_identity=context(m.inv.get('sw')))
    assert m.channels.for_device('sw','interface.status','1') is None
    out = review(console)
    assert 'Displayed link policies: 0; Selected: 0; Collect only: 0.' in out
    assert 'A missing Sensor is not a collect-only decision.' in out


def test_review_links_use_existing_viewer_permission(console):
    m = seed(console)
    a = m.channels.for_device('sw','interface.status','1')
    assert f'/sensor-channels?id={a["id"]}' in review(console)
    code,_,body=console.request('GET','/sensor-channels?id='+a['id'],token=console.session('viewer'))
    assert code == 200 and 'Current configured interface policy' in body
    assert 'action="/channel-policy"' not in body
