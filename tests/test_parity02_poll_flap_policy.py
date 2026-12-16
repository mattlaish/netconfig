"""Sustained confirmed Poll, collect-only defaults, and optional unsent Link quiet period."""
import time
import pytest
from test_interface_channels import console,setup,row,save,_device


def select(m):
    item=m.channels.for_device('sw','interface.status','1')
    m.channels.save_policy(item['id'],item['revision'],'oper',{'oper':{}},'test')


def topology(m,now=None):
    _device(m,'child','192.0.2.2')
    m.db.set_topology_interfaces('sw',[row()],observed_at=now)
    m.db.set_neighbors('sw',[{'protocol':'lldp','local_port':'Gi1','neighbor_device':'child','sys_name':'child','managed_neighbor':True,'resolution_state':'RESOLVED','port_id':'Gi24'}])


def test_new_ports_collect_all_metrics_without_alarm(console):
    m=setup(console);now=time.time()-20
    save(m,[row()],now)
    b=m.channels.for_device('sw','interface.status','1');assert b['limits']=={}
    save(m,[row(oper='down',in_errors=20,in_discards=20,uptime_ticks=101000)],now+10)
    assert not m.db.list_operational_alerts(state='OPEN')
    assert m.channels.for_device('sw','interface.status','1')['values']['in_errors_ps']>0


def test_selected_error_rule_is_independent_and_retained(console):
    m=setup(console);now=time.time()-30;save(m,[row()],now)
    b=m.channels.for_device('sw','interface.status','1')
    m.channels.save_policy(b['id'],b['revision'],'oper',{'in_errors_ps':{'warning_above':0}},'tester')
    save(m,[row(oper='down',in_errors=20,in_discards=20,uptime_ticks=101000)],now+10)
    assert [a['correlation_key'] for a in m.db.list_operational_alerts(state='OPEN')]==['sensor:interface.errors|sw|1']
    assert m.channels.for_device('sw','interface.status','1')['limits']=={'in_errors_ps':{'warning_above':0}}


def test_new_down_sample_extends_only_once_and_scope_shrink(console):
    m=setup(console);now=time.time();topology(m,now-2)
    save(m,[row()],now-10);select(m);save(m,[row(oper='down')],now-6)
    old=m.events.suppressions()[0];m.db.conn.execute('UPDATE operational_suppressions SET expires_ts=? WHERE id=?',(now+5,old['id']));m.db.conn.commit()
    save(m,[row(oper='down',uptime_ticks=100100)],now-3)
    active=m.events.suppressions();assert len(active)==1 and active[0]['id']!=old['id'] and active[0]['expires_ts']==pytest.approx(now-3+300)
    m._refresh_sensors_and_bridge_events('sw');assert m.events.suppressions()[0]['id']==active[0]['id']
    m.db.set_neighbors('sw',[])
    save(m,[row(oper='down',uptime_ticks=100200)],now-1)
    assert not m.events.suppressions()


def test_unresolved_sample_cannot_gain_authority_from_later_cache_read(console):
    m=setup(console);now=time.time();_device(m,'child','192.0.2.2')
    save(m,[row()],now-5);select(m);save(m,[row(oper='down')],now-4)
    save(m,[row(oper='down',uptime_ticks=100100)],now-3)
    topology(m,now-2);m._refresh_sensors_and_bridge_events('sw')
    assert not m.events.suppressions()
    save(m,[row(oper='down',uptime_ticks=100200)],now-1)
    assert len(m.events.suppressions())==1


def test_flap_window_config_and_unsent_pair_coalesces(console):
    m=setup(console);m.settings.update(operational_notifications_enabled=True,interface_flap_notification_delay_seconds=60,interface_flap_window_seconds=3600,interface_flap_min_transitions=2)
    now=time.time();base=int(now//3600)*3600-20 if now%3600<10 else now-5
    # A recent fixed bucket with both transitions inside it.
    base=int(now//60)*60-50;m.settings['interface_flap_window_seconds']=60
    m.db.set_topology_interfaces("sw",[row()],observed_at=now-1)
    save(m,[row()],base);select(m);save(m,[row(oper='down')],base+1)
    alert=m.db.list_operational_alerts(state='OPEN')[0]
    opening=m.db.conn.execute("SELECT * FROM notification_deliveries WHERE alert_id=? AND kind='ALERT_OPEN'",(alert['id'],)).fetchone()
    assert opening['state']=='PENDING' and opening['next_attempt_ts']>now+30
    save(m,[row()],base+2)
    assert m.db.get_operational_alert(alert['id'])['state']=='RESOLVED'
    assert [r['state'] for r in m.db.conn.execute('SELECT * FROM notification_deliveries WHERE alert_id=? ORDER BY id',(alert['id'],)).fetchall()]==['SUPPRESSED','SUPPRESSED']
    assert len([r for r in m.events.list() if r['event_type']=='interface.flap'])==1


def test_attempted_link_notification_not_coalesced(console):
    m=setup(console);m.settings.update(operational_notifications_enabled=True,interface_flap_notification_delay_seconds=60)
    now=time.time();save(m,[row()],now-4);select(m);save(m,[row(oper='down')],now-3)
    alert=m.db.list_operational_alerts(state='OPEN')[0]
    m.db.conn.execute("UPDATE notification_deliveries SET attempts=1 WHERE alert_id=?",(alert['id'],));m.db.conn.commit()
    save(m,[row()],now-2)
    assert [r['state'] for r in m.db.conn.execute('SELECT * FROM notification_deliveries WHERE alert_id=? ORDER BY id',(alert['id'],)).fetchall()]==['PENDING','PENDING']


def test_cross_site_neighbor_cannot_inherit_poll_suppression(console):
    from netconfig.site_collectors import Sites
    m=setup(console);now=time.time();topology(m,now-1)
    m.settings['optional_site_collectors']=True
    m.inv.upsert(name="child",device_type="system",monitor_ports="tcp/25")
    Sites(m).configure('remote','Remote',['child'],'tester')
    save(m,[row()],now-5);select(m);save(m,[row(oper='down')],now-4)
    save(m,[row(oper='down',uptime_ticks=100100)],now-2)
    assert not m.events.suppressions()


def test_flap_settings_bounds_and_zero_disable(console):
    m=setup(console);admin=console.session()
    p={'csrf':'ux-csrf','section':'monitoring','interface_flap_window_seconds':'30'}
    assert console.request('POST','/settings-save',p,token=admin)[0]==400
    p.update(interface_flap_window_seconds='0',interface_flap_min_transitions='2',interface_flap_notification_delay_seconds='30')
    assert console.request('POST','/settings-save',p,token=admin)[0] in (200,302,303)
    assert m.settings['interface_flap_window_seconds']==0
    now=time.time();m.db.set_topology_interfaces('sw',[row()],observed_at=now-1)
    save(m,[row()],now-5);select(m);save(m,[row(oper='down')],now-4);save(m,[row()],now-3)
    assert not [r for r in m.events.list() if r['event_type']=='interface.flap']
