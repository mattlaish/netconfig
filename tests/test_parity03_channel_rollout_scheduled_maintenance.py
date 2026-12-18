"""Local-only typed policy propagation and explicitly reviewed time windows."""
import json
import re
import time
from datetime import datetime, timezone
import pytest
from test_web_ux import console, _device
from test_parity03_inheritance_discovery import setup, apply
from netconfig import monitor_inheritance as policy, monitor
from netconfig.site_collectors import Sites


def hierarchy(console):
    m=setup(console)
    apply(m,'group','leaf','root')
    for d in ('a','b'):
        apply(m,'device',d,'leaf')
    return m


def sample(m,d,latency=10):
    monitor.normalize_results(m,m.inv.get(d),[{'kind':'port','target':'tcp/25','status':'open','value':latency}])
    return m.channels.for_device(d,'service.port_state','tcp/25')


def rollout_setup(console):
    m=hierarchy(console)
    a=sample(m,'a'); b=sample(m,'b')
    m.channels.save_policy(a['id'],a['revision'],'latency_ms',{'latency_ms':{'warning_above':20}},'tester')
    return m,a,b


def test_rollout_changes_actual_next_sample_not_old_history(console):
    m,a,b=rollout_setup(console)
    before=m.channels.history(b['id'])
    p=policy.preview_channel_rollout(m,'root',a['id'])
    assert [t['id'] for t in p['targets']]==[b['id']]
    assert p['definitions'][1]['unit']=='ms'
    assert m.channels.get(b['id'])['primary_channel']=='state'
    assert policy.apply_channel_rollout(m,p,'tester')==1
    after=m.channels.get(b['id'])
    assert after['revision']!=b['revision'] and after['result_revision']==b['result_revision']
    assert after['primary_channel']=='latency_ms'
    assert m.channels.presentation(after)['primary_result']['value'] is None
    assert m.channels.history(b['id'])==before
    updated=sample(m,'b',30)
    assert updated['id']==b['id'] and updated['status']=='WARNING'
    assert updated['limits']=={'latency_ms':{'warning_above':20}}
    assert m.channels.presentation(updated)['primary_result']['value']==30
    with pytest.raises(ValueError):
        policy.apply_channel_rollout(m,p,'tester')


def test_rollout_refuses_unit_mismatch(console):
    m,a,b=rollout_setup(console)
    defs=b['channels'];defs[1]['unit']='s'
    m.db.conn.execute('UPDATE channel_sensors SET definitions=? WHERE id=?',(json.dumps(defs),b['id']))
    m.db.conn.commit()
    with pytest.raises(ValueError,match='units differ'):
        policy.preview_channel_rollout(m,'root',a['id'])


@pytest.mark.parametrize('change',['source-policy','target-policy','host','scope','target-removed','off'])
def test_rollout_stale_review(console,change):
    m,a,b=rollout_setup(console);p=policy.preview_channel_rollout(m,'root',a['id'])
    if change=='source-policy':
        current=m.channels.get(a['id']);m.channels.save_policy(a['id'],current['revision'],'state',{},'tester')
    elif change=='target-policy':
        m.channels.save_policy(b['id'],b['revision'],'state',{'latency_ms':{'critical_above':40}},'tester')
    elif change=='host':
        m.inv.upsert(name='b',host='192.0.2.9')
    elif change=='scope':
        apply(m,'device','b')
    elif change=='target-removed':
        m.inv.upsert(name='b',monitor_ports='tcp/26')
    else:m.settings['optional_policy_inheritance']=False
    with pytest.raises(ValueError):
        policy.apply_channel_rollout(m,p,'tester')
    assert m.channels.get(b['id'])['primary_channel']=='state'


def test_rollout_remote_excluded_and_no_missing_auto_creation(console):
    m,a,b=rollout_setup(console)
    _device(m,'c','192.0.2.3',device_type='system',monitor_ports='tcp/25')
    m.inv.set_group_members('leaf',['a','b','c']);apply(m,'device','c','leaf')
    p=policy.preview_channel_rollout(m,'root',a['id'])
    assert p['skipped']==[{'device':'c','reason':'No matching existing Sensor'}]
    m.settings['optional_site_collectors']=True
    Sites(m).configure('remote','Remote',['b'],'tester')
    with pytest.raises(ValueError):
        policy.apply_channel_rollout(m,p,'tester')
    assert m.channels.get(b['id'])['revision']==b['revision']
    assert m.channels.for_device('c','service.port_state','tcp/25') is None


def test_rollout_transaction_on_audit_failure(console,monkeypatch):
    m,a,b=rollout_setup(console)
    p=policy.preview_channel_rollout(m,'root',a['id'])
    original=m.db.audit
    def fail(actor,action,*args):
        if action=='sensor_channel_policy_rollout':
            raise RuntimeError('injected audit failure')
        return original(actor,action,*args)
    monkeypatch.setattr(m.db,'audit',fail)
    with pytest.raises(RuntimeError,match='injected'):
        policy.apply_channel_rollout(m,p,'tester')
    assert m.channels.get(b['id'])['revision']==b['revision']


def test_rollout_http_rbac_csrf_review_replay(console):
    m,a,b=rollout_setup(console);admin=console.session()
    form={'csrf':'ux-csrf','action':'channel-preview','name':'root','source_id':a['id']}
    assert console.request('POST','/monitor-inheritance',form,token=console.session('viewer'))[0]==403
    assert console.request('POST','/monitor-inheritance',{**form,'csrf':'bad'},token=admin)[0]==403
    code,_,body=console.request('POST','/monitor-inheritance',form,token=admin)
    assert code==200 and 'Review exact Channel rollout' in body
    token=re.search(r'name=token value="([^"]+)"><button name=action value=channel-apply',body)[1]
    form={'csrf':'ux-csrf','action':'channel-apply','token':token}
    assert 'applied to 1 Sensors' in console.request('POST','/monitor-inheritance',form,token=admin)[2]
    assert 'Preview the Channel rollout again' in console.request('POST','/monitor-inheritance',form,token=admin)[2]


def test_future_maintenance_actual_lifecycle(console):
    m=hierarchy(console);start=time.time()+600
    p=policy.preview_maintenance(m,'root','Future',10,'reviewed',start_ts=start)
    ids=policy.apply_maintenance(m,p,'tester')
    assert len(ids)==2 and m.db.active_maintenance_window('a',start-1) is None
    assert m.db.active_maintenance_window('a',start)['start_ts']==start
    assert m.db.active_maintenance_window('a',start+599)['end_ts']==start+600
    assert m.db.active_maintenance_window('a',start+600) is None
    before=m.events.record(source_type='syslog',device='a',event_type='FAULT',severity='MAJOR',message='before',now=start-1)
    assert before.get('alert_id') is not None
    within=m.events.record(source_type='syslog',device='a',event_type='OTHER_FAULT',severity='MAJOR',message='during',now=start)
    assert within.get('maintenance_window_id')==ids[0] and within.get('alert_id') is None


@pytest.mark.parametrize('value',[True,float('nan'),float('inf'),0,1e15,'tomorrow'])
def test_scheduled_maintenance_invalid_time(console,value):
    m=hierarchy(console)
    with pytest.raises(ValueError):
        policy.preview_maintenance(m,'root','Future',10,'reviewed',start_ts=value)


def test_schedule_refuses_crossed_start(console,monkeypatch):
    m=hierarchy(console);now=time.time();start=now+1
    p=policy.preview_maintenance(m,'root','Future',10,'reviewed',start_ts=start)
    monkeypatch.setattr(time,'time',lambda:start+1)
    with pytest.raises(ValueError,match='future'):
        policy.apply_maintenance(m,p,'tester')
    assert not m.db.list_maintenance_windows()


def test_scheduled_scope_revoked_on_authority_change(console):
    m=hierarchy(console);start=time.time()+600
    p=policy.preview_maintenance(m,'root','Future',10,'reviewed',start_ts=start)
    policy.apply_maintenance(m,p,'tester')
    m.settings['optional_site_collectors']=True
    Sites(m).configure('remote','Remote',['a'],'tester')
    assert not m.db.active_maintenance_window('a',start)
    assert m.db.active_maintenance_window('b',start)


def test_scheduled_http_utc_preview_and_apply(console):
    m=hierarchy(console);admin=console.session()
    start=datetime.fromtimestamp(time.time()+600,timezone.utc).strftime('%Y-%m-%dT%H:%M')
    form={'csrf':'ux-csrf','action':'group-preview','group':'root','name':'Future','minutes':'20','reason':'reviewed','start_utc':start}
    code,_,body=console.request('POST','/maintenance-add',form,token=admin)
    assert code==200 and 'Review group maintenance' in body and 'UTC' in body
    token=re.search(r'name=token value="([^"]+)"',body)[1]
    assert console.request('POST','/maintenance-add',{'csrf':'ux-csrf','action':'group-apply','token':token},token=admin)[0] in (302,303)
    rows=m.db.list_maintenance_windows()
    assert len(rows)==2 and all(r['start_ts']==datetime.strptime(start,'%Y-%m-%dT%H:%M').replace(tzinfo=timezone.utc).timestamp() for r in rows)


def test_weekly_local_schedule_materialized_fixed_scope(console):
    from zoneinfo import ZoneInfo
    m=hierarchy(console)
    start=datetime.fromtimestamp(time.time()+900,ZoneInfo('Asia/Taipei')).strftime('%Y-%m-%dT%H:%M')
    schedule={'local_start':start,'zone':'Asia/Taipei','weeks':3}
    p=policy.preview_maintenance(m,'root','Weekly',20,'reviewed',schedule=schedule)
    assert len(p['starts'])==3 and p['starts'][1]-p['starts'][0]==7*86400
    ids=policy.apply_maintenance(m,p,'tester')
    assert len(ids)==6
    rows=m.db.list_maintenance_windows()
    assert len({w['policy_batch'] for w in rows})==1 and {w['start_ts'] for w in rows}==set(p['starts'])
    for ts in p['starts']:
        assert m.db.active_maintenance_window('a',ts)
        assert not m.db.active_maintenance_window('a',ts+1200)
    with pytest.raises(ValueError,match='already applied'):
        policy.apply_maintenance(m,p,'tester')
    m.inv.upsert(name='a',host='192.0.2.9')
    assert all(not m.db.active_maintenance_window('a',ts) for ts in p['starts'])
    assert all(m.db.active_maintenance_window('b',ts) for ts in p['starts'])


@pytest.mark.parametrize('local',['2026-03-08T02:30','2026-11-01T01:30'])
def test_dst_gap_and_fold_refused(local):
    with pytest.raises(ValueError,match='Ambiguous or nonexistent'):
        policy._schedule_starts({'local_start':local,'zone':'America/New_York','weeks':1})


def test_dst_crossing_preserves_local_wall_time():
    stamps=policy._schedule_starts({'local_start':'2026-03-01T09:00','zone':'America/New_York','weeks':2})
    assert stamps[1]-stamps[0]==7*86400-3600


def test_recurring_schedule_stale_review_no_partial_windows(console,monkeypatch):
    from zoneinfo import ZoneInfo
    m=hierarchy(console)
    schedule={'local_start':datetime.fromtimestamp(time.time()+900,ZoneInfo('Asia/Taipei')).strftime('%Y-%m-%dT%H:%M'),'zone':'Asia/Taipei','weeks':2}
    p=policy.preview_maintenance(m,'root','Weekly',20,'reviewed',schedule=schedule)
    original=m.db.add_maintenance_window
    def fail(name,device,start,*args):
        if start==p['starts'][1]:
            raise RuntimeError('second occurrence failure')
        return original(name,device,start,*args)
    monkeypatch.setattr(m.db,'add_maintenance_window',fail)
    with pytest.raises(RuntimeError,match='second occurrence'):
        policy.apply_maintenance(m,p,'tester')
    assert not m.db.list_maintenance_windows()


def test_schedule_invalid_zone_and_mixed_start(console):
    m=hierarchy(console)
    p={'local_start':'2026-12-20T09:00','zone':'Invalid/Zone','weeks':1}
    with pytest.raises(ValueError,match='time zone'):
        policy.preview_maintenance(m,'root','Weekly',20,'reviewed',schedule=p)
    with pytest.raises(ValueError,match='either'):
        policy.preview_maintenance(m,'root','Weekly',20,'reviewed',time.time()+900,schedule=p)


def identity_setup(console,monkeypatch):
    from test_parity03_inheritance_discovery import discovery_setup
    from netconfig.device_templates import DeviceTemplates
    m,seen=discovery_setup(console,monkeypatch)
    m.settings['optional_device_templates']=True
    _device(m,'router','192.0.2.10',snmp_version='v2c')
    m.db.set_arp('router',[{'ip':'192.0.2.2','mac':'00:11:22:33:44:55','ifindex':'1'}])
    s=DeviceTemplates(m);s.save_preset('starter','linux','tester')
    return m,seen,s


def test_existing_chassis_alias_conflict_blocks_reviewed_creation(console,monkeypatch):
    from netconfig import manual_discovery as d
    m,seen,s=identity_setup(console,monkeypatch)
    m.db.set_topology_device_identity('router',{'chassis_mac':'00:11:22:33:44:55','chassis_serial':'SN1','chassis_model':'M1'})
    ident=d.scan(m,d.plan(['192.0.2.2'],[]),'tester')
    hints=d.runs(m)[0]['results'][0]['hints']
    assert hints['conflict'] and hints['managed_identity_matches'][0]['chassis_serial']=='SN1'
    assert len(seen)==1
    d.review(m,ident,'tester');p=s.preview('starter','name,host\nnew,192.0.2.2');p['discovery_run_id']=ident
    with pytest.raises(ValueError,match='conflicting'):
        s.apply(p,'tester')
    assert not m.inv.get('new')


def test_new_chassis_evidence_refuses_stale_enrollment(console,monkeypatch):
    from netconfig import manual_discovery as d
    m,seen,s=identity_setup(console,monkeypatch)
    m.db.set_topology_device_identity('router',{'chassis_mac':'00:11:22:33:44:55'},observed_at=time.time()-7200)
    ident=d.scan(m,d.plan(['192.0.2.2'],[]),'tester')
    assert not d.runs(m)[0]['results'][0]['hints']['conflict']
    d.review(m,ident,'tester');p=s.preview('starter','name,host\nnew,192.0.2.2');p['discovery_run_id']=ident
    m.db.set_topology_device_identity('router',{'chassis_mac':'00:11:22:33:44:55'})
    with pytest.raises(ValueError,match='identity changed'):
        s.apply(p,'tester')
    assert not m.inv.get('new') and len(seen)==1


def test_invalid_mac_is_not_positive_identity_evidence(console,monkeypatch):
    from netconfig import manual_discovery as d
    m,seen,s=identity_setup(console,monkeypatch)
    m.db.set_arp('router',[{'ip':'192.0.2.2','mac':'00:00:00:00:00:00','ifindex':'1'}])
    hints=d._hints(m,'192.0.2.2',time.time())
    assert not hints['arp'] and not hints['managed_identity_matches'] and not seen


def test_recurring_http_exact_local_dates(console):
    from zoneinfo import ZoneInfo
    m=hierarchy(console);admin=console.session()
    local=datetime.fromtimestamp(time.time()+900,ZoneInfo('Asia/Taipei')).strftime('%Y-%m-%dT%H:%M')
    form={'csrf':'ux-csrf','action':'group-preview','group':'root','name':'Weekly','minutes':'20','reason':'reviewed','start_local':local,'schedule_zone':'Asia/Taipei','weeks':'2'}
    code,_,body=console.request('POST','/maintenance-add',form,token=admin)
    assert code==200 and 'Asia/Taipei' in body and 'UTC to ' in body
    token=re.search(r'name=token value="([^"]+)"',body)[1]
    assert console.request('POST','/maintenance-add',{'csrf':'ux-csrf','action':'group-apply','token':token},token=admin)[0] in (302,303)
    assert len(m.db.list_maintenance_windows())==4
