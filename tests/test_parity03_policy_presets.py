"""Selected hierarchy policies and safe reviewed enrollment, using only local fixtures."""
import json
import re
import time
import sqlite3
import pytest
from test_web_ux import console, _device
from test_parity03_inheritance_discovery import setup, apply, discovery_setup
from test_interface_channels import setup as interface_setup, row, save
from test_parity02_poll_flap_policy import select
from netconfig import monitor_inheritance as policy, manual_discovery as discovery
from netconfig.device_templates import DeviceTemplates, PRESETS


def set_delay(m, kind, name, parent='', seconds=None, delay=None):
    return policy.apply(m, policy.preview(m,kind,name,parent,seconds,link_delay=delay),'tester')


def test_link_policy_independent_values_nearest_parent_and_zero(console):
    m=setup(console)
    m.settings['interface_flap_notification_delay_seconds']=15
    set_delay(m,'group','root',seconds=120,delay=90)
    apply(m,'group','leaf','root')
    apply(m,'device','a','leaf')
    assert policy.effective(m,'a')['seconds']==120
    assert policy.effective_link_delay(m,'a')=={'seconds':90,'source':'group:root'}
    set_delay(m,'group','leaf','root',delay=30)
    assert policy.effective_link_delay(m,'a')=={'seconds':30,'source':'group:leaf'}
    p=set_delay(m,'device','a','leaf',delay=0)
    assert p['link_changes'][0]['after']['seconds']==0
    assert policy.effective_link_delay(m,'a')=={'seconds':0,'source':'device:a'}
    apply(m,'device','a','leaf',180)  # legacy interval caller preserves quiet policy
    assert policy.effective_link_delay(m,'a')['seconds']==0
    assert policy.effective_map(m,include_link=True)['a']['link']==policy.effective_link_delay(m,'a')
    set_delay(m,'device','a','leaf',180,None)
    assert policy.effective_link_delay(m,'a')['seconds']==30
    assert policy.effective(m,'a')['seconds']==180
    m.settings['monitor_poll_interval']=0
    assert policy.effective(m,'a')['seconds']==0 and policy.effective_link_delay(m,'a')['seconds']==30
    m.settings['optional_policy_inheritance']=False
    assert policy.effective_link_delay(m,'a')=={'seconds':15,'source':'global'}


@pytest.mark.parametrize('delay', [-1,301,True,1.5,'10'])
def test_invalid_delay_refused(console,delay):
    m=setup(console)
    with pytest.raises(ValueError,match='quiet period'):
        policy.preview(m,'group','root',link_delay=delay)


def test_policy_preview_rechecks_host_and_global_delay(console):
    m=setup(console)
    apply(m,'device','a','leaf')
    p=policy.preview(m,'group','leaf',link_delay=60)
    m.inv.upsert(name='a',host='192.0.2.9')
    with pytest.raises(ValueError,match='changed'):
        policy.apply(m,p,'tester')
    p=policy.preview(m,'group','leaf',link_delay=60)
    m.settings['interface_flap_notification_delay_seconds']=20
    with pytest.raises(ValueError,match='changed'):
        policy.apply(m,p,'tester')


def test_real_link_queue_inherits_delay_without_changing_alert_identity(console):
    m=interface_setup(console);m.settings.update(optional_policy_inheritance=True,operational_notifications_enabled=True)
    m.inv.add_group('switches');m.inv.set_group_members('switches',['sw'])
    set_delay(m,'group','switches',delay=90);apply(m,'device','sw','switches')
    now=time.time();save(m,[row()],now-5);select(m);save(m,[row(oper='down')],now-3)
    alert=m.db.list_operational_alerts(state='OPEN')[0]
    queued=m.db.list_notifications()[0]
    assert queued['alert_id']==alert['id'] and queued['kind']=='ALERT_OPEN'
    assert 85<=queued['next_attempt_ts']-now<=100
    # Future edits do not retroactively change the existing outbox deadline.
    set_delay(m,'device','sw','switches',delay=0)
    assert m.db.list_notifications()[0]['next_attempt_ts']==queued['next_attempt_ts']
    save(m,[row()],now-1)
    assert m.db.get_operational_alert(alert['id'])['state']=='RESOLVED'
    assert {r['state'] for r in m.db.list_notifications()}=={'SUPPRESSED'}


def test_no_global_notification_enablement_or_site_override(console):
    from netconfig.site_collectors import Sites
    m=setup(console);set_delay(m,'group','root',delay=50);apply(m,'group','leaf','root');apply(m,'device','a','leaf')
    m.settings['operational_notifications_enabled']=False
    m.settings['smtp_enabled']=False
    m.events.record(source_type='syslog',device='a',event_type='FAULT',severity='CRITICAL',message='fault')
    assert m.db.list_operational_alerts() and not m.db.list_notifications()
    m.settings['optional_site_collectors']=True
    Sites(m).configure('remote','Remote',['a'],'tester')
    assert policy.effective_link_delay(m,'a')=={'seconds':0,'source':'site-managed (not inherited)'}


def test_http_delay_preview_and_exact_apply(console):
    m=setup(console);apply(m,'device','a','leaf')
    form={'csrf':'ux-csrf','action':'preview','kind':'group','name':'leaf','parent':'','seconds':'','link_delay':'50'}
    assert console.request('POST','/monitor-inheritance',form,token=console.session('viewer'))[0]==403
    admin=console.session()
    code,_,body=console.request('POST','/monitor-inheritance',form,token=admin)
    assert code==200 and 'Link quiet period changes' in body
    assert policy.effective_link_delay(m,'a')['seconds']==0
    token=re.search(r'name=token value="([^"]+)"',body)[1]
    assert 'Reviewed interval policy applied' in console.request('POST','/monitor-inheritance',{'csrf':'ux-csrf','action':'apply','token':token},token=admin)[2]
    assert policy.effective_link_delay(m,'a')['seconds']==50


def group_setup(console):
    m=setup(console);apply(m,'group','leaf','root');apply(m,'device','a','leaf')
    return m


def group_preview(m):
    return policy.preview_maintenance(m,'root','Planned maintenance',30,'Approved service work')


def test_group_maintenance_actual_event_and_dependency_scope(console):
    m=group_setup(console)
    p=group_preview(m);assert [t['device'] for t in p['targets']]==['a']
    assert m.db.list_maintenance_windows()==[]
    ids=policy.apply_maintenance(m,p,'tester')
    a=m.events.record(source_type='syslog',device='a',event_type='FAULT',severity='MAJOR',message='a')
    b=m.events.record(source_type='syslog',device='b',event_type='FAULT',severity='MAJOR',message='b')
    assert a['maintenance_window_id']==ids[0] and a.get('alert_id') is None
    assert b['alert_id'] is not None
    # New group members are not silently added to a previously approved window.
    apply(m,'device','b','leaf')
    assert m.db.active_maintenance_window('b',time.time()) is None
    w=m.db.active_maintenance_window('a',time.time());assert w['policy_group']=='root' and w['policy_batch']==p['batch']
    assert m.db.active_maintenance_window('a',w['end_ts']) is None


def test_group_maintenance_replay_stale_and_cancel(console):
    m=group_setup(console);p=group_preview(m)
    apply(m,'device','b','leaf')
    with pytest.raises(ValueError,match='changed'):
        policy.apply_maintenance(m,p,'tester')
    p=group_preview(m);ids=policy.apply_maintenance(m,p,'tester')
    assert len(ids)==2
    with pytest.raises(ValueError,match='already applied'):
        policy.apply_maintenance(m,p,'tester')
    m.alert_lifecycle.cancel_maintenance(ids[0],'tester')
    assert not m.db.active_maintenance_window('a',time.time())
    assert m.db.active_maintenance_window('b',time.time())


@pytest.mark.parametrize('change',['host','rename','disable','delete'])
def test_group_scope_identity_invalidation_is_not_revived(console,change):
    m=group_setup(console);ids=policy.apply_maintenance(m,group_preview(m),'tester')
    if change=='host':
        m.inv.upsert(name='a',host='192.0.2.9');m.inv.upsert(name='a',host='192.0.2.1')
    elif change=='rename':
        m.inv.rename('a','renamed');m.inv.rename('renamed','a')
    elif change=='disable':
        m.inv.upsert(name='a',enabled=False);m.inv.upsert(name='a',enabled=True)
    else:
        m.inv.delete('a');_device(m,'a','192.0.2.1')
    assert m.db.active_maintenance_window('a',time.time()) is None
    w=m.db.conn.execute('SELECT * FROM maintenance_windows WHERE id=?',(ids[0],)).fetchone()
    assert w['cancelled_by']=='inventory-change'


def test_group_batch_transaction_rolls_back(console,monkeypatch):
    m=group_setup(console);apply(m,'device','b','leaf')
    original=m.db.add_maintenance_window
    def fail(name,device,*args):
        if device=='b':
            raise RuntimeError('injected second-window fault')
        return original(name,device,*args)
    monkeypatch.setattr(m.db,'add_maintenance_window',fail)
    with pytest.raises(RuntimeError,match='injected'):
        policy.apply_maintenance(m,group_preview(m),'tester')
    assert not m.db.list_maintenance_windows()


def test_group_maintenance_site_scope_and_expiry(console):
    from netconfig.site_collectors import Sites
    m=group_setup(console);p=group_preview(m)
    p['reviewed_at']-=601
    with pytest.raises(ValueError,match='expired'):
        policy.apply_maintenance(m,p,'tester')
    policy.apply_maintenance(m,group_preview(m),'tester')
    m.settings['optional_site_collectors']=True
    Sites(m).configure('remote','Remote',['a'],'tester')
    assert not m.db.active_maintenance_window('a',time.time())
    with pytest.raises(ValueError,match='1–100'):
        group_preview(m)
    # Ordinary explicitly approved direct maintenance remains valid for remote devices.
    m.alert_lifecycle.add_maintenance('direct','tester',device='a',minutes=10)
    assert m.db.active_maintenance_window('a',time.time())['name']=='direct'


def test_group_http_preview_role_csrf_and_replay(console):
    m=group_setup(console);admin=console.session()
    form={'csrf':'ux-csrf','action':'group-preview','group':'root','name':'Planned','reason':'Reviewed','minutes':'20'}
    assert console.request('POST','/maintenance-add',form,token=console.session('operator'))[0]==403
    assert console.request('POST','/maintenance-add',{**form,'csrf':'bad'},token=admin)[0]==403
    code,_,body=console.request('POST','/maintenance-add',form,token=admin)
    assert code==200 and 'Review group maintenance' in body and not m.db.list_maintenance_windows()
    token=re.search(r'name=token value="([^"]+)"',body)[1]
    applyform={'csrf':'ux-csrf','action':'group-apply','token':token}
    assert console.request('POST','/maintenance-add',applyform,token=admin)[0] in (302,303)
    assert len(m.db.list_maintenance_windows())==1
    assert 'Preview group maintenance again' in console.request('POST','/maintenance-add',applyform,token=admin)[2]
    assert len(m.db.list_maintenance_windows())==1


def test_legacy_sqlite_additive_policy_migration(tmp_path):
    from netconfig.db import Database
    path=tmp_path/'old.db'
    with sqlite3.connect(path) as c:
        c.executescript("""CREATE TABLE monitor_group_policies(name TEXT PRIMARY KEY,parent_name TEXT NOT NULL DEFAULT '',interval_seconds INTEGER);
        CREATE TABLE monitor_device_policies(device TEXT PRIMARY KEY,group_name TEXT NOT NULL DEFAULT '',interval_seconds INTEGER);
        CREATE TABLE maintenance_windows(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL,device TEXT NOT NULL DEFAULT '',start_ts REAL NOT NULL,end_ts REAL NOT NULL,reason TEXT NOT NULL DEFAULT '',created_by TEXT NOT NULL DEFAULT '',created_ts REAL NOT NULL,cancelled_by TEXT NOT NULL DEFAULT '',cancelled_ts REAL);
        INSERT INTO monitor_group_policies VALUES('legacy','',120);
        INSERT INTO maintenance_windows(name,device,start_ts,end_ts,created_ts) VALUES('legacy','',1,1000,1);""")
    db=Database(path)
    try:
        r=db.conn.execute('SELECT * FROM monitor_group_policies').fetchone()
        assert r['interval_seconds']==120 and r['link_delay_seconds'] is None
        w=db.active_maintenance_window('x',50)
        assert w['name']=='legacy' and w['policy_batch']==''
    finally:
        db.close()


@pytest.mark.parametrize('preset',list(PRESETS))
def test_safe_presets_enroll_disabled_without_credentials(console,preset):
    m=console.m;m.settings['optional_device_templates']=True
    s=DeviceTemplates(m);s.save_preset('starter',preset,'tester')
    p=s.preview('starter','name,host\nnew,192.0.2.12')
    assert not p['rows'][0]['errors'] and p['rows'][0]['values']['enabled'] is False
    assert s.apply(p,'tester')['saved']==['new']
    d=m.inv.get('new')
    assert not d['enabled'] and not d['secret_ref'] and not d['snmp_ref'] and not d['monitor_ports'] and not d['monitor_urls']
    assert d['device_type']==PRESETS[preset][0] and preset in d['tags']
    with pytest.raises(ValueError,match='already exists'):
        s.save_preset('starter',preset,'tester')


def test_preset_http_and_feature_gating(console):
    m=console.m;admin=console.session();p={'csrf':'ux-csrf','action':'preset','name':'starter','preset':'linux'}
    assert console.request('POST','/device-template-action',p,token=admin)[0]==403
    m.settings['optional_device_templates']=True
    assert console.request('POST','/device-template-action',p,token=console.session('viewer'))[0]==403
    assert console.request('POST','/device-template-action',{**p,'csrf':'bad'},token=admin)[0]==403
    assert 'Disabled credential-free starter preset saved' in console.request('POST','/device-template-action',p,token=admin)[2]
    assert not m.inv.all()


def test_reference_preflight_no_secret_values_and_recheck(console,monkeypatch):
    m=console.m;m.settings['optional_device_templates']=True
    _device(m,'source','192.0.2.10',secret_ref='ssh',snmp_version='v3',snmp_ref='snmp')
    s=DeviceTemplates(m);s.save_from_device('snapshot','source','tester')
    metadata={'ssh':['password'],'snmp':['snmp_user','snmp_auth_proto','snmp_auth_pass']}
    monkeypatch.setattr(m,'vault_ready',lambda:True)
    monkeypatch.setattr(m.vault,'list_secrets',lambda:metadata)
    monkeypatch.setattr(m.vault,'get_secret',lambda *a:pytest.fail('must not read credential values'))
    p=s.preview('snapshot','name,host\nnew,192.0.2.12');assert not p['rows'][0]['errors']
    metadata['snmp'].remove('snmp_auth_pass')
    with pytest.raises(ValueError,match='changed'):
        s.apply(p,'tester')
    assert not m.inv.get('new')
    q=s.preview('snapshot','name,host\nnew,192.0.2.12');assert 'incomplete' in ' '.join(q['rows'][0]['errors'])
    monkeypatch.setattr(m,'vault_ready',lambda:False)
    assert 'preflight unavailable' in ' '.join(s.preview('snapshot','name,host\nnew,192.0.2.12')['rows'][0]['errors'])


def test_no_implicit_snmp_community_in_template_preflight(console):
    m=console.m;m.settings['optional_device_templates']=True
    _device(m,'source','192.0.2.10',snmp_version='v2c')
    s=DeviceTemplates(m);s.save_from_device('snapshot','source','tester')
    p=s.preview('snapshot','name,host\nnew,192.0.2.12')
    assert 'explicit SNMP Vault reference' in ' '.join(p['rows'][0]['errors'])


def test_reviewed_addresses_shared_mac_refuses_enrollment(console,monkeypatch):
    m,_=discovery_setup(console,monkeypatch);m.settings['optional_device_templates']=True
    _device(m,'router','192.0.2.10',snmp_version='v2c')
    m.inv.set_facts('router',reachable=True,sysobjectid='1.3.6.1.4.1.9')
    m.db.set_arp('router',[{'ip':'192.0.2.1','mac':'00:11:22:33:44:55','ifindex':'1'},
                           {'ip':'192.0.2.2','mac':'00:11:22:33:44:55','ifindex':'1'}])
    ident=discovery.scan(m,discovery.plan(['192.0.2.0/30'],[]),'tester')
    discovery.review(m,ident,'tester')
    s=DeviceTemplates(m);s.save_preset('starter','linux','tester')
    p=s.preview('starter','name,host\nnew,192.0.2.1');p['discovery_run_id']=ident
    with pytest.raises(ValueError,match='shares reviewed MAC'):
        s.apply(p,'tester')
    assert not m.inv.get('new')


def test_reviewed_policy_restore_and_replay(console):
    m=setup(console)
    apply(m,'device','a','leaf',180)
    set_delay(m,'device','a','leaf',180,45)
    current=policy.latest_revision(m)['id']
    p=policy.preview_restore(m,current)
    assert p['seconds']==180 and p['link_delay'] is None
    assert policy.effective_link_delay(m,'a')['seconds']==45
    policy.apply(m,p,'tester')
    assert policy.effective(m,'a')['seconds']==180
    assert policy.effective_link_delay(m,'a')['seconds']==0
    with pytest.raises(ValueError):
        policy.apply(m,p,'tester')


def test_policy_restore_rejects_inventory_or_revision_drift(console):
    m=setup(console)
    set_delay(m,'device','a','leaf',120,45)
    rev=policy.latest_revision(m)['id']; p=policy.preview_restore(m,rev)
    m.inv.upsert(name='a',host='192.0.2.55')
    with pytest.raises(ValueError,match='changed'):
        policy.apply(m,p,'tester')
    set_delay(m,'device','a','leaf',150,45)
    with pytest.raises(ValueError,match='latest'):
        policy.preview_restore(m,rev)


def test_policy_restore_http_preview_and_apply(console):
    m=setup(console); set_delay(m,'device','a','leaf',120,45)
    rev=policy.latest_revision(m)['id']; form={'csrf':'ux-csrf','action':'restore-preview','revision':str(rev)}
    assert console.request('POST','/monitor-inheritance',form,token=console.session('viewer'))[0]==403
    admin=console.session()
    code,_,body=console.request('POST','/monitor-inheritance',form,token=admin)
    assert code==200 and 'Review policy edit' in body
    token=re.search(r'name=token value="([^"]+)"',body)[1]
    assert 'Reviewed interval policy applied' in console.request('POST','/monitor-inheritance',{'csrf':'ux-csrf','action':'apply','token':token},token=admin)[2]
    assert policy.effective_link_delay(m,'a')['seconds']==0
    assert not m.db.conn.execute("SELECT 1 FROM monitor_device_policies WHERE device='a'").fetchone()


def test_selected_policy_edit_preserves_other_fields(console):
    m=setup(console); set_delay(m,'device','a','leaf',120,45)
    p=policy.preview_fields(m,'device','a',{'link_delay':0})
    assert (p['parent'],p['seconds'],p['link_delay'])==('leaf',120,0)
    policy.apply(m,p,'tester')
    assert policy.effective(m,'a')['seconds']==120 and policy.effective_link_delay(m,'a')['seconds']==0
    with pytest.raises(ValueError):
        policy.preview_fields(m,'device','a',{})


def test_selected_http_edit_preserves_unselected_inputs(console):
    m=setup(console); set_delay(m,'device','a','leaf',120,45)
    admin=console.session()
    form={'csrf':'ux-csrf','action':'preview-selected','kind':'device','name':'a','parent':'other','seconds':'30','link_delay':'0','change_field':'link_delay'}
    code,_,body=console.request('POST','/monitor-inheritance',form,token=admin)
    assert code==200 and 'Review policy edit' in body
    token=re.search(r'name=token value="([^"]+)"',body)[1]
    assert 'Reviewed interval policy applied' in console.request('POST','/monitor-inheritance',{'csrf':'ux-csrf','action':'apply','token':token},token=admin)[2]
    assert policy.effective(m,'a')['seconds']==120 and policy.effective_link_delay(m,'a')['seconds']==0
    assert m.db.conn.execute("SELECT group_name FROM monitor_device_policies WHERE device='a'").fetchone()[0]=='leaf'


def test_policy_revision_and_change_rollback_together(console,monkeypatch):
    m=setup(console); set_delay(m,'device','a','leaf',120,45)
    old=policy.latest_revision(m)['id']
    p=policy.preview_fields(m,'device','a',{'link_delay':90})
    audit=m.db.audit
    def broken(actor,action,*a):
        if action=='monitor_inheritance_revision':
            raise RuntimeError('injected failure')
        return audit(actor,action,*a)
    monkeypatch.setattr(m.db,'audit',broken)
    with pytest.raises(RuntimeError,match='injected'):
        policy.apply(m,p,'tester')
    assert policy.effective_link_delay(m,'a')['seconds']==45
    assert policy.latest_revision(m)['id']==old


def test_group_maintenance_cannot_revive_after_site_release(console):
    from netconfig.site_collectors import Sites
    m=group_setup(console)
    ident=policy.apply_maintenance(m,group_preview(m),'tester')[0]
    m.settings['optional_site_collectors']=True
    Sites(m).configure('remote','Remote',['a'],'tester')
    assert not m.db.active_maintenance_window('a',time.time())
    Sites(m).release('remote','tester')
    assert not m.db.active_maintenance_window('a',time.time())
    row=m.db.conn.execute('SELECT * FROM maintenance_windows WHERE id=?',(ident,)).fetchone()
    assert row['cancelled_by']=='site-authority-change'
