"""Independent Ping observations must never become canonical health."""
import json
import time
import pytest
from test_site_collectors import console, ping_setup, ping_sample
from test_web_ux import _device
from netconfig.site_agent import _validate_assignment_jobs
from netconfig import ping_observers


def fleet(console):
    site,owner,ping=ping_setup(console,service=False)
    site.ingest(owner['site'],owner['token'],owner['instance'],{'generation':owner['generation'],'samples':[ping_sample(ping)]})
    m=console.m;item=m.channels.for_device('remote')
    peers=[]
    for i in range(2):
        name=f'observer{i}'
        _device(m,name,f'192.0.2.{30+i}',device_type='system',monitor_ports='tcp/25')
        cfg=site.configure(name,name,[name],'admin');cfg['instance']=str(i+1)*32
        site.set_ping_observer(name,item['id'],True,'admin');peers.append(cfg)
    return site,m,item,owner,peers


def assignment(site,cfg,allow=True):
    return site.assignment(cfg['site'],cfg['token'],cfg['instance'],allow_snmp=False,allow_observers=allow)['jobs']


def observer(site,cfg):
    return next(j for j in assignment(site,cfg) if j.get('observer_grant'))


def ingest(site,cfg,samples,allow=True):
    return site.ingest(cfg['site'],cfg['token'],cfg['instance'],{'generation':cfg['generation'],'samples':samples},allow_snmp=False,allow_observers=allow)


def counts(m):
    return tuple(m.db.conn.execute('SELECT COUNT(*) AS n FROM '+t).fetchone()['n'] for t in ('monitor_results','sensor_channel_samples','sensor_transitions','operational_events','operational_alerts'))


def samples(m):
    return [dict(r) for r in m.db.conn.execute('SELECT * FROM ping_observer_samples ORDER BY site,seq').fetchall()]


def test_two_sites_independent_history_never_changes_authority(console):
    site,m,item,owner,peers=fleet(console);before=counts(m)
    jobs=[observer(site,c) for c in peers];assert jobs[0]['key']!=jobs[1]['key']
    for cfg,job in zip(peers,jobs, strict=False):
        assert not any(j.get('observer_grant') for j in assignment(site,cfg,False))
        assert _validate_assignment_jobs([job],site=cfg['site'],generation=cfg['generation'])[job['key']]==job
        data=ping_sample(job,text='4 packets transmitted, 0 received, 100% packet loss, time 3000ms',code=1)
        assert ingest(site,cfg,[data])=={'ack':1}
        assert ingest(site,cfg,[data])=={'ack':1}
    assert len(samples(m))==2 and all(x['status']=='down' and x['sensor_id']==item['id'] for x in samples(m))
    assert counts(m)==before and m.channels.get(item['id'])==item
    assert m.db.conn.execute('SELECT site FROM site_device_assignments WHERE device=?',('remote',)).fetchone()['site']==owner['site']


def test_scopes_capability_and_pairing_refuse(console):
    site,m,item,owner,peers=fleet(console);a,b=peers;job=observer(site,a)
    with pytest.raises(ValueError,match='canonical owner'):
        site.set_ping_observer(owner['site'],item['id'],True,'admin')
    with pytest.raises(ValueError,match='identity'):
        _validate_assignment_jobs([job],site=b['site'],generation=b['generation'])
    with pytest.raises(PermissionError):
        site.assignment(a['site'],b['token'],a['instance'],allow_observers=True)
    # Stale/foreign job follows existing ack-discard protocol, never saved.
    assert ingest(site,b,[ping_sample(job)])=={'ack':1}
    assert ingest(site,a,[ping_sample(job)],False)=={'ack':1}
    assert not samples(m)


def test_revoke_and_replace_never_accept_old_grant(console):
    site,m,item,owner,peers=fleet(console);cfg=peers[0];old=observer(site,cfg)
    ingest(site,cfg,[ping_sample(old)])
    site.set_ping_observer(cfg['site'],item['id'],False,'admin')
    assert not any(j.get('observer_grant') for j in assignment(site,cfg))
    site.set_ping_observer(cfg['site'],item['id'],True,'admin');new=observer(site,cfg)
    assert new['key']!=old['key']
    ingest(site,cfg,[ping_sample(old,seq=2),ping_sample(new,seq=3)])
    assert [x['seq'] for x in samples(m)]==[1,3]


@pytest.mark.parametrize('change',['profile','host','rename','owner','pair','disable'])
def test_change_retires_grant_even_after_revert(console,change):
    site,m,item,owner,peers=fleet(console);cfg=peers[0];job=observer(site,cfg)
    if change=='profile':
        m.ping.configure('remote',enabled=True,packets=5,interval_seconds=10)
        m.ping.configure('remote',enabled=True,packets=4,interval_seconds=10)
    elif change=='host':
        m.inv.upsert(name='remote',host='192.0.2.111');m.inv.upsert(name='remote',host='192.0.2.25')
    elif change=='rename':
        m.inv.rename('remote','renamed');m.inv.rename('renamed','remote')
    elif change=='owner':
        site.release(owner['site'],'admin');site.configure(owner['site'],'Branch',['remote'],'admin')
    elif change=='disable':
        m.inv.update_operator_fields('remote',enabled=False);m.inv.update_operator_fields('remote',enabled=True)
    else:
        cfg=site.configure(cfg['site'],cfg['site'],[cfg['site']],'admin');cfg['instance']='9'*32
    assert not any(j.get('observer_grant') for j in assignment(site,cfg))
    ingest(site,cfg,[ping_sample(job)])
    assert not samples(m)


def test_bad_data_and_space_failure_leave_ack_unchanged(console,monkeypatch):
    site,m,item,owner,peers=fleet(console);cfg=peers[0];job=observer(site,cfg)
    bad=ping_sample(job);bad['rows'][0]['values']['sent']=99
    with pytest.raises(ValueError):
        ingest(site,cfg,[bad])
    monkeypatch.setattr(ping_observers,'history_space_available',lambda c:False)
    with pytest.raises(ValueError,match='reserve'):
        ingest(site,cfg,[ping_sample(job)])
    assert not samples(m)
    assert m.db.conn.execute('SELECT last_seq FROM site_collectors WHERE site=?',(cfg['site'],)).fetchone()['last_seq']==0


def test_bounded_history_and_feature_gate(console,monkeypatch):
    site,m,item,owner,peers=fleet(console);cfg=peers[0];job=observer(site,cfg)
    monkeypatch.setattr(ping_observers,'MAX_SITE_SAMPLES',2)
    at=time.time()-60
    ingest(site,cfg,[ping_sample(job,seq=i,ts=at+i) for i in range(1,5)])
    assert [x['seq'] for x in samples(m)]==[3,4]
    m.settings['optional_icmp_checks']=False
    assert not any(j.get('observer_grant') for j in assignment(site,cfg))
    ingest(site,cfg,[ping_sample(job,seq=5)])
    assert [x['seq'] for x in samples(m)]==[3,4]


def test_admin_ui_grant_and_cleartext_capability_refusal(console):
    site,m,item,owner,peers=fleet(console);cfg=peers[0]
    from urllib.parse import urlencode
    admin=console.session();viewer=console.session('viewer')
    form={'csrf':'ux-csrf','site':cfg['site'],'sensor_id':item['id'],'action':'ping-observer-revoke'}
    assert console.request('POST','/site-action',form,viewer)[0]==403
    assert console.request('POST','/site-action',form,admin)[0]==200
    assert console.request('POST','/site-action',dict(form,action='ping-observer-grant'),admin)[0]==200
    status,_,html=console.request('GET','/sites',token=admin)
    assert status==200 and 'Independent Ping observers' in html and item['id'] in html


def test_expired_observer_history_compacts_only_into_separate_series(console):
    site,m,item,owner,peers=fleet(console);cfg=peers[0];job=observer(site,cfg);at=time.time()-60
    ingest(site,cfg,[ping_sample(job,ts=at)])
    from netconfig.history_rollup import retire_batch, read_daily
    with m.db.conn.transaction():
        assert retire_batch(m.db.conn,'ping_observer_samples',now=at+8*86400)==1
    assert not samples(m)
    daily=read_daily(m.db.conn,'ping_observer_samples',now=at+8*86400)
    assert len(daily)==1 and daily[0]['identity']['site']==cfg['site']
    assert daily[0]['identity']['grant_id']==job['observer_grant']
    assert daily[0]['metrics']['channel:latency']['avg']==3
    assert not read_daily(m.db.conn,'monitor_results',now=at+8*86400)


def test_real_loopback_cleartext_cannot_negotiate_observer(console):
    from netconfig.site_agent import _exchange
    site,m,item,owner,peers=fleet(console);cfg=peers[0]
    cfg['controller']='http://127.0.0.1:'+str(console.server.server_address[1])
    result=_exchange({'config':cfg,'method':'GET'})
    assert result['generation']==cfg['generation'] and not any(j.get('observer_grant') for j in result['jobs'])


def test_canonical_site_projection_retry_is_atomic(console,monkeypatch):
    from test_site_collectors import setup,sample
    from netconfig import monitor
    site,cfg=setup(console);m=console.m;job=assignment(site,cfg)[0];original=monitor.normalize_results
    bad=sample(job);bad['rows'][0]['status']='closed';bad['rows'][0]['value']=None
    def interrupted(*args,**kwargs):
        original(*args,**kwargs)
        raise RuntimeError('fault after all derived writes')
    monkeypatch.setattr(monitor,'normalize_results',interrupted)
    with pytest.raises(RuntimeError,match='fault'):
        ingest(site,cfg,[bad])
    assert len(m.db.result_history('remote'))==1
    assert not m.channels.for_device('remote','service.port_state','tcp/25')
    assert not m.alert_lifecycle.list(device='remote')
    assert m.db.conn.execute("SELECT projection FROM site_collectors WHERE site='branch'").fetchone()[0]!='{}'
    monkeypatch.setattr(monitor,'normalize_results',original)
    site.project('branch')
    assert m.channels.for_device('remote','service.port_state','tcp/25')['status']=='CRITICAL'
    assert len(m.alert_lifecycle.list(device='remote'))==1
    assert ingest(site,cfg,[bad])=={'ack':1} and len(m.db.result_history('remote'))==1


def test_pending_service_target_change_preserves_raw_not_live(console,monkeypatch):
    from test_site_collectors import setup,sample
    from netconfig import monitor
    site,cfg=setup(console);m=console.m;job=assignment(site,cfg)[0];original=monitor.normalize_results
    def interrupted(*args,**kwargs):
        raise RuntimeError('projection delayed')
    monkeypatch.setattr(monitor,'normalize_results',interrupted)
    with pytest.raises(RuntimeError):
        ingest(site,cfg,[sample(job)])
    m.inv.upsert(name='remote',monitor_ports='tcp/26')
    monkeypatch.setattr(monitor,'normalize_results',original)
    site.project('branch')
    assert len(m.db.result_history('remote'))==1
    assert not m.channels.for_device('remote','service.port_state','tcp/25')
    assert m.db.conn.execute("SELECT projection FROM site_collectors WHERE site='branch'").fetchone()[0]=='{}'


def test_offline_rebuild_preserves_grants_and_compacts_separate_history(console,tmp_path):
    import sqlite3
    from test_seven_day_retention import rebuild_tool
    from netconfig.history_rollup import read_daily
    site,m,item,owner,peers=fleet(console);cfg=peers[0];job=observer(site,cfg);at=time.time()-60
    ingest(site,cfg,[ping_sample(job,ts=at)])
    old=tmp_path/'observer-copy.db';new=tmp_path/'observer-rebuilt.db'
    with sqlite3.connect(old) as dst:
        m.db.conn._c.backup(dst)
    original=old.read_bytes()
    result=rebuild_tool().rebuild(old,new,now=at+8*86400,reserve=0,require_idle=False)
    assert not result['applied'] and old.read_bytes()==original
    with sqlite3.connect(new) as c:
        c.row_factory=sqlite3.Row
        assert c.execute('SELECT COUNT(*) FROM ping_observer_grants').fetchone()[0]==2
        assert c.execute('SELECT COUNT(*) FROM ping_observer_samples').fetchone()[0]==0
        daily=read_daily(c,'ping_observer_samples',now=at+8*86400)
        assert len(daily)==1 and daily[0]['identity']['grant_id']==job['observer_grant']
        assert daily[0]['metrics']['channel:latency']['avg']==3
