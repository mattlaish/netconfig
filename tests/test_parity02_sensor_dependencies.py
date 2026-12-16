"""Explicit dependency behavior through actual saved checks, events and forms."""
import json
import time

import pytest

from netconfig import monitor
from netconfig.sensor_dependencies import condition, validate_graph, MAX_DEPTH, MAX_RULES
from netconfig.postgres_core import postgres_schema_statements
from test_web_ux import console, _device
from test_interface_channels import row, save, setup


def port(m, name, status='open', at=None):
    sample = {'kind':'port','target':'tcp/25','status':status,'value':1 if status=='open' else None}
    if at is not None:
        sample['observed_at'] = at
    monitor.persist_results(m, m.inv.get(name), [sample])
    return m.channels.for_device(name, 'service.port_state', 'tcp/25')


def fleet(console):
    m = console.m
    for i, name in enumerate(('a','b','c')):
        _device(m, name, f'192.0.2.{i+1}', device_type='system', monitor_ports='tcp/25')
        port(m,name)
    return m, {name:m.channels.for_device(name,'service.port_state','tcp/25')['id'] for name in ('a','b','c')}


def setrule(m, ids, mode='OR', recovery=0, masters=('a','b'), child='c', revision=''):
    return m.sensor_dependencies.save(ids[child], [ids[x] for x in masters], mode, recovery, revision, 'test')


def alert(m, name):
    return m.db.active_operational_alert_for_correlation(f'sensor:service.port_state|{name}|tcp/25')


def evidence(m, name):
    return [r for r in m.events.list(device=name) if r['source_type']=='sensor_transition' and r['status']=='CRITICAL']


@pytest.mark.parametrize('mode,states,expected', [
    ('AND',['DOWN','DOWN'],'DOWN'), ('AND',['DOWN','UP'],'UP'),
    ('AND',['DOWN','UNKNOWN'],'UNKNOWN'), ('AND',['DOWN','PAUSED'],'UNKNOWN'),
    ('AND',['UP','PAUSED'],'UP'), ('OR',['DOWN','UNKNOWN'],'DOWN'),
    ('OR',['UP','UP'],'UP'), ('OR',['UP','PAUSED'],'UNKNOWN'),
    ('OR',['UNKNOWN','UNKNOWN'],'UNKNOWN'), ('OR',['PAUSED','PAUSED'],'UNKNOWN')])
def test_truth(mode, states, expected):
    assert condition(mode,states)==expected


@pytest.mark.parametrize('mode,master_b,blocked', [('OR','open',True),('AND','open',False),
    ('AND','closed',True),('OR','unknown',True),('AND','unknown',False)])
def test_actual_event_and_alert_admission(console,mode,master_b,blocked):
    m,ids=fleet(console)
    rule=setrule(m,ids,mode)
    port(m,'a','closed');port(m,'b',master_b);port(m,'c','closed')
    assert bool(alert(m,'c')) is not blocked
    event=evidence(m,'c')[0]
    assert bool(event['suppressed']) is blocked
    if blocked:
        assert json.loads(event['metadata'])['dependency_reason'].endswith(rule['revision'])
    assert alert(m,'a')  # upstream alert remains independent
    assert m.channels.get(ids['c'])['status']=='CRITICAL'  # no collection pause


def test_paused_and_stale_distinct_no_false_down(console):
    m,ids=fleet(console);rule=setrule(m,ids,masters=('a',))
    port(m,'a','closed')
    assert m.sensor_dependencies.master_states(rule)[0][ids['a']]=='DOWN'
    now=time.time()
    assert m.sensor_dependencies.master_states(rule,now+monitor.status_max_age(m.settings.get("monitor_poll_interval"))+1)[0][ids['a']]=='UNKNOWN'
    m.alert_lifecycle.add_maintenance('pause','test',minutes=1,device='a',now=now)
    assert m.sensor_dependencies.master_states(rule)[0][ids['a']]=='PAUSED'
    port(m,'c','closed')
    assert alert(m,'c') and not evidence(m,'c')[0]['suppressed']


def test_recovery_wait_requires_new_sample_and_retains_old_evidence(console):
    m,ids=fleet(console);rule=setrule(m,ids,recovery=1,masters=('a',))
    port(m,'a','closed');port(m,'c','closed')
    old=evidence(m,'c')[0];assert old['suppressed']==1 and not alert(m,'c')
    port(m,'a','open');port(m,'c','closed')
    saved=m.sensor_dependencies.get(ids['c']);assert saved['phase']=='WAIT'
    assert m.alert_lifecycle.reconcile_sensor_conditions('c',now=saved['ready_after']+0.01)==[]
    assert not alert(m,'c')
    time.sleep(max(0,saved['ready_after']-time.time())+0.03)
    port(m,'c','closed');assert alert(m,'c')
    assert m.sensor_dependencies.get(ids['c'])['phase']=='CLEAR'
    assert m.events.get(old['id'])['suppressed']==1
    assert len(evidence(m,'c'))==1


def test_unknown_releases_block_without_inventing_recovery(console):
    m,ids=fleet(console);setrule(m,ids,recovery=600,masters=('a',))
    port(m,'a','closed');port(m,'c','closed');assert not alert(m,'c')
    port(m,'a','unknown');port(m,'c','closed')
    assert alert(m,'c') and m.sensor_dependencies.get(ids['c'])['phase']=='CLEAR'


def test_active_alert_not_auto_closed_and_recovery_not_blocked(console):
    m,ids=fleet(console);port(m,'c','closed');original=alert(m,'c')
    setrule(m,ids,masters=('a',));port(m,'a','closed');port(m,'c','closed')
    assert alert(m,'c')['id']==original['id']
    port(m,'c','open');assert not alert(m,'c')
    assert m.db.get_operational_alert(original['id'])['state']=='RESOLVED'


def test_cycle_and_optimistic_mutation_and_stable_rename(console):
    m,ids=fleet(console);rule=setrule(m,ids,masters=('a',))
    with pytest.raises(ValueError,match='cycle'):
        setrule(m,ids,child='a',masters=('c',))
    with pytest.raises(ValueError,match='changed'):
        setrule(m,ids,masters=('b',))
    with pytest.raises(ValueError,match='Invalid'):
        setrule(m,ids,masters=('c',),revision=rule['revision'])
    m.inv.rename('c','renamed');assert m.channels.get(ids['c'])['device']=='renamed'
    port(m,'a','closed');port(m,'renamed','closed');assert not alert(m,'renamed')
    assert evidence(m,'renamed')[0]['suppressed']==1
    m.sensor_dependencies.delete(ids['c'],rule['revision'],'test')
    port(m,'renamed','closed');assert alert(m,'renamed')


def test_missing_master_does_not_rebind_same_name(console):
    m,ids=fleet(console);rule=setrule(m,ids,masters=('a',));m.inv.delete('a')
    _device(m,'a','192.0.2.1',device_type='system',monitor_ports='tcp/25');new=port(m,'a','closed')
    assert new['id']!=ids['a']
    assert m.sensor_dependencies.master_states(rule)[0][ids['a']]=='MISSING'
    port(m,'c','closed');assert alert(m,'c')


def test_cross_site_refusal_and_scope_drift(console):
    m,ids=fleet(console);rule=setrule(m,ids,masters=('a',))
    m.settings['optional_site_collectors']=True
    from netconfig.site_collectors import Sites
    Sites(m).configure('remote','Remote',['a'],'test')
    assert m.sensor_dependencies.master_states(rule)[0][ids['a']]=='OUT_OF_SCOPE'
    with pytest.raises(ValueError,match='Cross-site'):
        setrule(m,ids,masters=('a',),revision=rule['revision'])
    port(m,'c','closed');assert alert(m,'c')


def test_graph_depth_and_size_refusal():
    validate_graph({str(i):[str(i+1)] for i in range(MAX_DEPTH)})
    with pytest.raises(ValueError,match='depth'):
        validate_graph({str(i):[str(i+1)] for i in range(MAX_DEPTH+1)})
    with pytest.raises(ValueError,match='budget'):
        validate_graph({str(i):['master'] for i in range(MAX_RULES+1)})


def test_http_permission_csrf_and_rule_lookup(console):
    m,ids=fleet(console);admin=console.session();viewer=console.session('viewer')
    data={'csrf':'ux-csrf','child_id':ids['c'],'masters':ids['a']+'\n'+ids['b'],'mode':'OR','recovery_seconds':'60','revision':''}
    assert console.request('POST','/sensor-dependency-save',data,viewer)[0]==403
    assert console.request('POST','/sensor-dependency-save',dict(data,csrf='bad'),admin)[0]==403
    assert console.request('POST','/sensor-dependency-save',data,admin)[0]==303
    status,_,text=console.request('GET','/dependencies',token=admin)
    assert status==200 and 'Explicit Sensor alert dependencies' in text and ids['c'] in text and ids['a'] in text
    assert 'Master Sensor UUIDs' in text
    status,_,text=console.request('GET','/dependencies',token=viewer)
    assert status==200 and 'Save Sensor dependency' not in text
    assert 'create table if not exists sensor_dependency_rules' in '\n'.join(postgres_schema_statements()).lower()


def test_pure_poll_and_flap_evidence(console):
    m=setup(console);_device(m,'child','192.0.2.2')
    now=time.time();base=int(now//300)*300-300+100
    # Deliberately use the previous flap bucket, which can be almost 500s old.
    # Keep that observation within the configured acquisition-based hold TTL.
    m.settings['operational_suppression_ttl_seconds']=600
    m.db.set_topology_interfaces('sw',[row()])
    m.db.set_neighbors('sw',[{'protocol':'lldp','local_port':'Gi1','neighbor_device':'child',
        'sys_name':'child','managed_neighbor':True,'resolution_state':'RESOLVED','port_id':'Gi24'}])
    save(m,[row()],base)
    item=m.channels.for_device('sw','interface.status','1')
    m.channels.save_policy(item['id'],item['revision'],'oper',{**item['limits'],'oper':{}},'test')
    save(m,[row(oper='down')],base+1)
    assert len(m.events.suppressions())==1
    save(m,[row()],base+2);assert not m.events.suppressions()
    for i in range(3,7):
        save(m,[row(oper='down' if i%2 else 'up')],base+i)
    flaps=[r for r in m.events.list() if r['event_type']=='interface.flap']
    assert len(flaps)==1 and flaps[0]['severity']=='INFO'
    assert m.db.operational_alert_for_event(flaps[0]['id']) is None


def test_stale_interface_identity_cannot_grant_poll_suppression(console):
    m=setup(console);_device(m,'child','192.0.2.2');now=time.time()
    m.db.set_topology_interfaces('sw',[row()],observed_at=now-86400)
    m.db.set_neighbors('sw',[{'protocol':'lldp','local_port':'Gi1','neighbor_device':'child',
        'sys_name':'child','managed_neighbor':True,'resolution_state':'RESOLVED','port_id':'Gi24'}])
    save(m,[row()],now-2);item=m.channels.for_device('sw','interface.status','1')
    m.channels.save_policy(item['id'],item['revision'],'oper',{**item['limits'],'oper':{}},'test')
    save(m,[row(oper='down')],now-1)
    assert not m.events.suppressions()
