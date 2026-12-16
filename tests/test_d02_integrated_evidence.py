"""D02 existing evidence integration, no external collection or dispatch."""
import json
import time

import pytest

from netconfig import snmp_trap
from netconfig.apitokens import ApiTokens
from netconfig.sensor_channels import primary_result
from test_interface_channels import console, setup, row, save, _device
from test_network_intelligence_ni3 import _trap
from test_parity02_poll_flap_policy import topology, select
from test_parity02_sensor_dependencies import port, alert
from test_site_snmp_controller import setup as site_setup, assignment, send, samples, result, facts


def test_history_first_site_interface_is_collect_only_in_live_flow(site_setup):
    m, s, cfg = site_setup
    t = time.time() - 20
    jobs = assignment(s, cfg)
    send(s, cfg, samples(jobs['interfaces'], result('interfaces', [row()]), t-600))
    item = m.channels.for_device('sw', 'interface.status', '1')
    assert item['limits'] == {} and not item['result_revision']
    assert not m.inv.get_interfaces('sw')
    send(s, cfg, samples(jobs['system'], result('system', facts()), t, 2))
    send(s, cfg, samples(jobs['interfaces'], result('interfaces', [row()]), t+1, 3))
    send(s, cfg, samples(jobs['interfaces'], result('interfaces', [row(in_errors=50, in_discards=80, uptime_ticks=100100)]), t+2, 4))
    current = m.channels.for_device('sw', 'interface.status', '1')
    assert current['id'] == item['id'] and current['limits'] == {}
    assert current['values']['in_errors_ps'] > 0
    assert not m.db.list_operational_alerts(state='OPEN', device='sw')


def test_history_only_preserves_operator_limits(site_setup):
    m, s, cfg = site_setup
    t = time.time()-20
    j = assignment(s,cfg)['interfaces']
    send(s,cfg,samples(j,result('interfaces',[row()]),t-600))
    item=m.channels.for_device('sw','interface.status','1')
    policy={'oper':{},'in_errors_ps':{'warning_above':2}}
    m.channels.save_policy(item['id'],item['revision'],'oper',policy,'test')
    selected=m.channels.get(item['id'])
    send(s,cfg,samples(j,result('interfaces',[row(in_errors=50)]),t-590,2))
    assert m.channels.get(item['id'])==selected
    assert not m.db.list_operational_alerts(state='OPEN')


def test_initial_selected_poll_hold_uses_acquisition_deadline(console):
    m=setup(console); now=time.time();topology(m,now-1)
    save(m,[row()],now-20);select(m); save(m,[row(oper='down')],now-10)
    holds=m.events.suppressions();assert len(holds)==1
    assert holds[0]['expires_ts']==pytest.approx(now-10+300)


def test_already_expired_poll_does_not_start_a_hold(console):
    m=setup(console); now=time.time();topology(m,now-1)
    m.settings['operational_suppression_ttl_seconds']=5
    save(m,[row()],now-20);select(m);save(m,[row(oper='down')],now-10)
    assert not m.events.suppressions()
    assert len(m.db.list_operational_alerts(state='OPEN'))==1


def test_trap_cannot_bypass_ambiguous_poll_port_identity(console, monkeypatch):
    m=setup(console); now=time.time();topology(m,now-1)
    # Both current saved topology rows use the same label. The canonical
    # confirmed Poll path already refuses this ambiguous association.
    m.db.set_topology_interfaces('sw',[row(),row(ifindex='2')],observed_at=now-1)
    save(m,[row()],now-3);select(m)
    def poll(name):
        save(m,[row(oper='down')],time.time());return {'ok':True}
    monkeypatch.setattr(m,'snmp_poll',poll)
    c=snmp_trap.Collector(m)
    c._handle(time.time(),'192.0.2.1',40000,_trap())
    assert not m.events.suppressions()
    assert any(e['event_type']=='LINK_DOWN' for e in m.events.list())
    assert len(m.db.list_operational_alerts(state='OPEN'))==1


def test_hold_refresh_cannot_mix_claim_and_replacement_epoch(console, monkeypatch):
    m=setup(console);now=time.time();topology(m,now-1)
    save(m,[row()],now-10);select(m);save(m,[row(oper='down')],now-8)
    before=m.events.suppressions()[0]
    original=m.events._poll_link
    # A second resolution returns different evidence after the claim. Keep
    # all existing policy and topology, change only the returned revision.
    def changed(device, idx, at, *, require_identity=True):
        value=original(device,idx,at,require_identity=require_identity)
        if value and require_identity:
            item,port_name=value
            return dict(item,revision='replacement-revision'),port_name
        return value
    monkeypatch.setattr(m.events,'_poll_link',changed)
    save(m,[row(oper='down',uptime_ticks=100100)],now-2)
    assert m.events.suppressions()[0]['id']==before['id']
    assert m.events.suppressions()[0]['expires_ts']==before['expires_ts']


def test_missing_primary_same_contract_in_api_and_delivery(console):
    m=setup(console);now=time.time();save(m,[row()],now-10)
    item=m.channels.for_device('sw','interface.status','1')
    m.channels.save_policy(item['id'],item['revision'],'in_errors_ps',{},'test')
    # A changed identity forces a new baseline: a valid bundle is not a
    # measured primary rate. API and existing delivery both say Unknown.
    save(m,[row(name='new-port')],now-5)
    item=m.channels.get(item['id']); expected=m.channels.presentation(item)['primary_result']
    assert expected['value'] is None and not expected['fresh'] and expected['observed_at'] is None
    bearer=ApiTokens(m.db.conn).create('reader',{'analytics:read'},created_by='test',role='viewer')[1]
    code,_,data=console.request('GET','/api/v1/sensors?device=sw&type=interface.status',headers={'Authorization':'Bearer '+bearer})
    assert code==200 and json.loads(data)[0]['primary_result']==expected
    assert m.alert_lifecycle._delivery_primary({'device':'sw','correlation_key':'sensor:interface.errors|sw|1'},time.time())==expected
    save(m,[row(name='new-port',uptime_ticks=100100)],now-4)
    actual=m.channels.presentation(m.channels.get(item['id']))['primary_result']
    assert actual['value']==0 and actual['fresh'] and actual['observed_at']==now-4


def test_exact_existing_interface_master_and_service_recovery(console):
    m=setup(console);now=time.time();save(m,[row()],now-10);select(m)
    _device(m,'child','192.0.2.2',device_type='system',monitor_ports='tcp/25')
    child=port(m,'child','open',now-9)
    master=m.channels.for_device('sw','interface.status','1')
    rule=m.sensor_dependencies.save(child['id'],[master['id']],'AND',0,'','test')
    save(m,[row(oper='down')],now-7)
    port(m,'child','closed',now-6)
    assert not alert(m,'child')
    assert m.sensor_dependencies.get(child['id'])['phase']=='BLOCKED'
    save(m,[row()],now-5)
    # Start recovery wait at the actual decision; a saved child is too old.
    wait=m.sensor_dependencies.decision('service.port_state|child|tcp/25','child')
    assert wait and 'recovery_wait' in wait
    assert not alert(m,'child')
    port(m,'child','closed',time.time())
    assert alert(m,'child') and m.sensor_dependencies.get(child['id'])['phase']=='CLEAR'
    assert m.sensor_dependencies.get(child['id'])['revision']==rule['revision']
