"""Time evidence, reviewed single-target cadence and retained discovery review."""
import json
import re
import time
import urllib.parse

import pytest
from test_web_ux import console, _device
from test_monitor_schedule import schedule
from netconfig import availability_reports as sla, service_cadence as cadence, monitor, manual_discovery as discovery
from netconfig.manager import Manager


def row(t, name, previous='', state='UP', identity='a'*64, gap=60, binding='b'*64):
    return {'observed_at':t,'sample_id':name,'payload':json.dumps({'availability_evidence':{
        'schema':1,'sample_id':name,'previous':previous,'state':state,'identity':identity,'device_binding':binding,'max_gap':gap}})}


def test_weighted_states_and_incomplete_down():
    rows=[row(10,'a'),row(20,'b','a'),row(30,'c','b','DOWN'),row(55,'d','c','DOWN'),row(60,'e','d')]
    r=sla.calculate(rows,0,80,[(35,40),(38,45)])
    assert r['seconds']=={'UP':10,'DOWN':15,'UNKNOWN':45,'PAUSED':10}
    assert r['availability']==40 and r['coverage']==pytest.approx(100*25/70)
    assert [(x['start'],x['end']) for x in r['downtime']]==[(30,35),(45,55)]
    assert all(x['incomplete'] for x in r['downtime'])


@pytest.mark.parametrize('changed', ['gap','identity','unlinked','unknown','legacy','duplicate','binding','malformed'])
def test_gap_or_untrusted_data_not_up(changed):
    a,b=row(10,'a'),row(20,'b','a')
    if changed=='gap':
        b['observed_at']=100
    if changed=='identity':
        b=row(20,'b','a',identity='c'*64)
    if changed=='unlinked':
        b=row(20,'b','missing')
    if changed=='unknown':
        b=row(20,'b','a','UNKNOWN')
    if changed=='legacy':
        b['payload']='{"values":{"reachable":true}}'
    if changed=='malformed':
        b['payload']='[]'
    if changed=='binding':
        b=row(20,'b','a',binding='d'*64)
    rows=[a,b]
    if changed=='duplicate':
        rows.append(row(20,'other','a','DOWN'))
    r=sla.calculate(rows,0,110)
    assert r['seconds']['UNKNOWN']==110 and r['availability'] is None and r['coverage']==0


def test_report_boundary_and_all_paused():
    rows=[row(10,'a',state='DOWN'),row(30,'b','a','DOWN')]
    result=sla.calculate(rows,15,25)
    assert result['seconds']['DOWN']==10 and result['downtime'][0]['start_clipped'] and result['downtime'][0]['end_clipped']
    result=sla.calculate(rows,15,25,[(10,40)])
    assert result['seconds']['PAUSED']==10 and result['availability'] is None and result['coverage'] is None


def setup(m):
    m.settings.update(optional_availability_reports=True,optional_policy_inheritance=True,monitor_poll_interval=60)
    _device(m,'a','192.0.2.1',device_type='system',monitor_ports='tcp/25,tcp/26')
    # Test fixture represents an existing device before the synthetic retained
    # observations. Never grant a sample a pre-inventory timestamp.
    m.db.conn.execute("UPDATE devices SET created=?,updated=? WHERE name='a'",(time.time()-3600,time.time()-3600));m.db.conn.commit()
    return m


def check(m,stamp,status='open',target='tcp/25'):
    monitor.normalize_results(m,m.inv.get('a'),[{'kind':'port','target':target,'status':status,'value':1}],observed_at=stamp)
    return m.channels.for_device('a','service.port_state',target)


def test_actual_history_restart_and_named_maintenance(tmp_path):
    path=str(tmp_path/'home'); m=setup(Manager(path));start=time.time()+.1
    # Use actual acquisition timestamps in the recent past of the simulated report;
    # record permits up to 30s future for clock skew but the report has explicit now.
    item=check(m,start);check(m,start+10)
    w=m.db.add_maintenance_window('planned','a',start+2,start+8,'reason','admin',start+1)
    assert w['policy_host']=='192.0.2.1'
    m.db.cancel_maintenance_window(w['id'],'admin',start+5)
    r=sla.report(m,item['id'],start,start+10,now=start+10)
    assert r['seconds']==pytest.approx({'UP':7,'DOWN':0,'UNKNOWN':0,'PAUSED':3})
    m.close(); m=Manager(path)
    try:
        m.settings['optional_availability_reports']=True
        assert sla.report(m,item['id'],start,start+10,now=start+10)['seconds']==r['seconds']
    finally:
        m.close()


def test_report_feature_off_and_old_history(console):
    m=setup(console.m);m.settings['optional_availability_reports']=False
    t=time.time()-25;item=check(m,t);check(m,t+10)
    with pytest.raises(ValueError,match='off'):
        sla.report(m,item['id'],t,t+20)
    m.settings['optional_availability_reports']=True
    check(m,t+20)
    assert sla.report(m,item['id'],t,t+20)['seconds']['UNKNOWN']==20


def test_saved_missing_history_link(console,monkeypatch):
    m=setup(console.m);t=time.time()-20;item=check(m,t)
    import netconfig.sensor_channels as sc
    with monkeypatch.context() as mp:
        mp.setattr(sc,'history_space_available',lambda conn:False)
        check(m,t+5)
    check(m,t+10)
    assert sla.report(m,item['id'],t,t+10)['seconds']['UNKNOWN']==10


def test_policy_and_inventory_change_break_continuity(console):
    m=setup(console.m);t=time.time()-20;item=check(m,t)
    m.inv.upsert(name='a',notes='reviewed')
    check(m,t+5)
    cadence.apply(m,cadence.preview(m,item['id'],120),'tester')
    check(m,t+10)
    assert sla.report(m,item['id'],t,t+10)['seconds']['UNKNOWN']==10


def test_latency_alert_is_not_availability_down(console):
    m=setup(console.m);t=time.time()-20;item=check(m,t)
    m.channels.save_policy(item['id'],item['revision'],'latency_ms',{'latency_ms':{'critical_above':.5}},'tester')
    a=check(m,t+5);check(m,t+10)
    assert a['status']=='CRITICAL'
    r=sla.report(m,item['id'],t,t+10)
    assert r['seconds']['UP']==5 and r['seconds']['UNKNOWN']==5


def test_http_report_auth_and_read_only(console):
    m=setup(console.m);t=time.time()-20;item=check(m,t);check(m,t+10)
    url='/sensor-channels?'+urllib.parse.urlencode({'id':item['id'],'view':'availability','hours':1})
    code,_,html=console.request('GET',url,token=console.session('viewer'))
    assert code==200 and 'Availability:' in html and 'Coverage:' in html and 'incomplete' in html
    m.settings['optional_availability_reports']=False
    assert console.request('GET',url,token=console.session('viewer'))[0]==403


def test_cadence_scheduler_existing_targets_only(console):
    m=setup(console.m);a=check(m,time.time()-1);check(m,time.time()-1,target='tcp/26')
    p=cadence.preview(m,a['id'],120);cadence.apply(m,p,'tester')
    assert cadence.effective_target(m,'a','port','tcp/25')['seconds']==120
    assert cadence.effective_target(m,'a','port','tcp/26')['seconds']==60
    with pytest.raises(ValueError):
        cadence.apply(m,p,'tester')
    s,now=schedule(console)
    try:
        s.tick(); assert sorted(s.due.values())==[60,120] and len(s.active)==2
        m.settings['monitor_poll_interval']=0;s.tick();assert not s.due and not s.active
    finally:
        s.close()


def test_cadence_stale_and_site_release(console):
    m=setup(console.m);a=check(m,time.time()-1);p=cadence.preview(m,a['id'],120)
    m.inv.upsert(name='a',notes='changed')
    with pytest.raises(ValueError):
        cadence.apply(m,p,'tester')
    cadence.apply(m,cadence.preview(m,a['id'],120),'tester')
    m.settings['optional_site_collectors']=True
    from netconfig.site_collectors import Sites
    sites=Sites(m);sites.configure('remote','Remote',['a'],'tester')
    with pytest.raises(ValueError):
        cadence.preview(m,a['id'],120)
    sites.release('remote','tester')
    assert cadence.effective_target(m,'a','port','tcp/25')['seconds']==60
    assert m.db.conn.execute('SELECT COUNT(*) AS n FROM monitor_service_cadence').fetchone()['n']==0


def test_cadence_http_review(console):
    m=setup(console.m);a=check(m,time.time()-1);ident=a['id'];admin=console.session()
    form={'id':ident,'action':'preview','seconds':'120','csrf':'ux-csrf'}
    assert console.request('POST','/service-cadence',form,console.session('viewer'))[0]==403
    code,_,html=console.request('POST','/service-cadence',form,admin)
    assert code==200 and 'Confirm exact reviewed target' in html
    token=re.search(r'name=token value="([^"]+)"',html).group(1)
    form.update(action='apply',token=token)
    assert console.request('POST','/service-cadence',form,admin)[0]==303
    assert cadence.effective_target(m,'a','port','tcp/25')['seconds']==120
    assert console.request('POST','/service-cadence',form,admin)[0]==409


def test_discovery_dismissal_preserves_original_and_blocks_enrollment(console):
    m=setup(console.m);m.settings.update(optional_discovery_enrollment=True,optional_icmp_checks=True)
    stamp=time.time();plan='{"hosts":["192.0.2.5"]}';results='[{"host":"192.0.2.5"}]'
    m.db.conn.execute('INSERT INTO manual_discovery_runs(id,created,completed,state,actor,plan_json,results_json) VALUES(?,?,?,?,?,?,?)',('run',stamp,stamp,'REVIEWED','tester',plan,results));m.db.conn.commit()
    discovery.dismiss(m,'run','Duplicate identity needs review','tester')
    r=m.db.conn.execute('SELECT * FROM manual_discovery_runs WHERE id=?',('run',)).fetchone()
    assert r['state']=='DISMISSED' and r['plan_json']==plan and r['results_json']==results
    with pytest.raises(ValueError):
        discovery.validate_template_rows(m,'run',[])
    with pytest.raises(ValueError):
        discovery.dismiss(m,'run','again','tester')


def test_template_disabled_ping_profile_is_opt_in_and_atomic(console,monkeypatch):
    from netconfig.device_templates import DeviceTemplates
    m=setup(console.m);m.settings.update(optional_icmp_checks=True,optional_device_templates=True)
    m.ping.configure('a',enabled=True,packets=3,interval_seconds=90,timeout_ms=500,actor='tester')
    t=DeviceTemplates(m);t.save_from_device('plain','a','tester')
    assert 'ping_profile' not in json.loads(t.get('plain')['data'])
    t.save_from_device('combined','a','tester',include_ping=True)
    p=t.preview('combined','name,host\nb,192.0.2.2\nc,192.0.2.3')
    assert p['rows'][0]['ping_profile']=={'enabled':False,'packets':3,'interval_seconds':90,'timeout_ms':500}
    original=m.ping.configure
    def fail(name,**kw):
        if name=='c':
            raise RuntimeError('injected configuration failure')
        return original(name,**kw)
    with monkeypatch.context() as mp:
        mp.setattr(m.ping,'configure',fail)
        with pytest.raises(ValueError,match='no reviewed devices'):
            t.apply(p,'tester')
        assert m.inv.get('b') is None and m.inv.get('c') is None
        assert m.db.conn.execute("SELECT 1 FROM ping_checks WHERE device='b'").fetchone() is None
    assert t.apply(p,'tester')['saved']==['b','c']
    assert m.ping.config('b')['enabled']==0 and m.ping.config('b')['interval_seconds']==90
    assert {job['device'] for job in m.ping.jobs()}=={'a'}


def test_template_ping_feature_change_and_invalid_enabled(console):
    from netconfig.device_templates import DeviceTemplates
    m=setup(console.m);m.settings.update(optional_icmp_checks=True,optional_device_templates=True)
    t=DeviceTemplates(m)
    with pytest.raises(ValueError,match='explicit Ping profile'):
        t.save_from_device('missing','a','tester',include_ping=True)
    m.ping.configure('a',enabled=False,packets=1,interval_seconds=120,timeout_ms=500)
    t.save_from_device('combined','a','tester',include_ping=True)
    p=t.preview('combined','name,host\nb,192.0.2.2')
    m.settings['optional_icmp_checks']=False
    with pytest.raises(ValueError,match='is off'):
        t.apply(p,'tester')
    m.settings['optional_icmp_checks']=True
    data=json.loads(t.get('combined')['data']);data['ping_profile']['enabled']=True
    m.db.conn.execute('UPDATE device_setup_templates SET data=? WHERE name=?',(json.dumps(data),'combined'));m.db.conn.commit()
    with pytest.raises(ValueError,match='Invalid disabled'):
        t.preview('combined','name,host\nb,192.0.2.2')
    assert m.inv.get('b') is None


def test_cadence_changes_sla_gap_and_clear_restores_group(console):
    from netconfig import monitor_inheritance as policy
    m=setup(console.m);t=time.time()-25;a=check(m,t)
    m.inv.add_group('g');m.inv.set_group_members('g',['a'])
    policy.apply(m,policy.preview(m,'group','g',seconds=120),'tester')
    policy.apply(m,policy.preview(m,'device','a','g'),'tester')
    cadence.apply(m,cadence.preview(m,a['id'],10),'tester')
    check(m,t+5);check(m,t+15)
    result=sla.report(m,a['id'],t,t+15)
    assert result['seconds']['UP']==10 and result['seconds']['UNKNOWN']==5
    data=m.channels.history(a['id'])['samples'][-1]['availability_evidence']
    assert data['max_gap']==30
    cadence.apply(m,cadence.preview(m,a['id'],None),'tester')
    assert cadence.effective_target(m,'a','port','tcp/25')=={'seconds':120,'source':'group:g'}


def test_site_roundtrip_does_not_bridge_sla_history(console):
    from netconfig.site_collectors import Sites
    m=setup(console.m);m.settings['optional_site_collectors']=True;t=time.time()-20;a=check(m,t)
    Sites(m).configure('remote','Remote',['a'],'tester');Sites(m).release('remote','tester')
    check(m,t+10)
    assert sla.report(m,a['id'],t,t+10)['seconds']['UNKNOWN']==10


def test_named_maintenance_report_does_not_rebind_after_rename(console):
    m=setup(console.m);t=time.time()-20;a=check(m,t);check(m,t+10)
    m.db.add_maintenance_window('planned','a',t+2,t+7,'reason','tester',t+1)
    before=sla.report(m,a['id'],t,t+10)['seconds']
    assert before['PAUSED']==5
    m.inv.rename('a','b')
    assert sla.report(m,a['id'],t,t+10)['seconds']==before


def test_global_maintenance_does_not_cover_unlinked_gap(console):
    m=setup(console.m);t=time.time()-20;a=check(m,t)
    m.db.add_maintenance_window('planned','',t,t+10,'reason','tester',t)
    m.inv.upsert(name='a',notes='new identity revision');check(m,t+10)
    assert sla.report(m,a['id'],t,t+10)['seconds']=={'UP':0,'DOWN':0,'UNKNOWN':10,'PAUSED':0}


def test_real_central_ping_history_loss_is_distinct_from_unknown(console):
    from netconfig import icmp
    from netconfig.monitor_persistence import persist_ping
    from test_sensor_channels_ping import WIN, DOWN
    m=setup(console.m);m.settings['optional_icmp_checks']=True
    m.ping.configure('a',enabled=True)
    job=m.ping.jobs()[0];t=time.time()-50
    for offset,text,code in ((0,WIN,0),(10,WIN,0),(20,DOWN,1),(30,DOWN,1),(40,'Operation not permitted',2)):
        r=icmp.parse_output(text,code,4);r['observed_at']=t+offset
        persist_ping(m,m.inv.get('a'),job,r)
    item=m.channels.for_device('a');result=sla.report(m,item['id'],t,t+40)
    assert result['seconds']=={'UP':10,'DOWN':10,'UNKNOWN':20,'PAUSED':0}
    assert result['availability']==50 and result['coverage']==50


def test_http_tls_cadence_and_availability(console):
    m=setup(console.m)
    m.inv.upsert(name='a',device_type='application',monitor_urls='https://192.0.2.1/health 200')
    target='https://192.0.2.1/health';t=time.time()+.1
    def collect(stamp):
        monitor.normalize_results(m,m.inv.get('a'),[{'kind':'http','target':target,'status':'200','value':1},
            {'kind':'tls','target':target,'status':'valid','value':10}],observed_at=stamp)
    collect(t)
    http=m.channels.for_device('a','application.http_status',target);tls=m.channels.for_device('a','application.tls_valid',target)
    cadence.apply(m,cadence.preview(m,http['id'],30),'tester')
    with pytest.raises(ValueError,match='TLS follows HTTP'):
        cadence.preview(m,tls['id'],60)
    assert cadence.effective_target(m,'a','tls',target)['seconds']==30
    collect(t+10);collect(t+20)
    for item in (http,tls):
        r=sla.report(m,item['id'],t,t+20,now=t+20)
        assert r['seconds']['UP']==10 and r['seconds']['UNKNOWN']==10


def test_report_budget_retention_and_missing_bounds(console,monkeypatch):
    m=setup(console.m);t=time.time()-20;a=check(m,t);check(m,t+10)
    monkeypatch.setattr(sla,'MAX_SAMPLES',1)
    with pytest.raises(ValueError,match='sample budget'):
        sla.report(m,a['id'],t,t+10)
    with pytest.raises(ValueError,match='seven-day'):
        sla.report(m,a['id'],t-8*86400,t+10)
    url='/sensor-channels?'+urllib.parse.urlencode({'id':a['id'],'view':'availability','start':'2026-01-01T10:00'})
    assert console.request('GET',url,token=console.session())[0]==400


def test_discovery_dismissal_http_role_and_csrf(console):
    m=setup(console.m);m.settings['optional_discovery_enrollment']=True
    t=time.time();m.db.conn.execute('INSERT INTO manual_discovery_runs(id,created,completed,state,actor,plan_json,results_json) VALUES(?,?,?,?,?,?,?)',('d',t,t,'PENDING_REVIEW','tester','{}','[]'));m.db.conn.commit()
    form={'action':'dismiss','run':'d','reason':'No enrollment authorized','csrf':'ux-csrf'}
    assert console.request('POST','/discovery-action',form,token=console.session('viewer'))[0]==403
    assert console.request('POST','/discovery-action',{**form,'csrf':'wrong'},token=console.session())[0]==403
    code,_,body=console.request('POST','/discovery-action',form,token=console.session())
    assert code==200 and 'DISMISSED' in body
    assert m.db.conn.execute('SELECT state FROM manual_discovery_runs WHERE id=?',('d',)).fetchone()['state']=='DISMISSED'


def test_delayed_sample_before_inventory_edit_not_bound_to_new_identity(console):
    m=setup(console.m);t=time.time()-20;a=check(m,t)
    m.inv.upsert(name='a',notes='changed after acquisition')
    check(m,t+5)
    history=m.channels.history(a['id'])['samples']
    assert 'availability_evidence' in history[0] and 'availability_evidence' not in history[1]
    assert sla.report(m,a['id'],t,t+10)['seconds']['UNKNOWN']==10


def test_availability_settings_switch_and_manage_link(console):
    admin=console.session()
    url='/settings?section=features'
    code,_,page=console.request('GET',url,token=admin)
    assert code==200 and 'name="optional_availability_reports"' in page
    assert not console.m.settings.get('optional_availability_reports')
    base={'csrf':'ux-csrf','section':'features','workspace_alerts':'on','workspace_changes':'on','workspace_incidents':'on','workspace_security_intake':'on'}
    form={**base,'optional_availability_reports':'1'}
    assert console.request('POST','/settings-save',form,token=admin)[0]==200
    assert console.m.settings['optional_availability_reports'] is True
    code,_,page=console.request('GET',url,token=admin)
    assert code==200 and 'Manage availability and coverage reports' in page
    assert console.request('POST','/settings-save',base,token=admin)[0]==200
    assert not console.m.settings['optional_availability_reports']
