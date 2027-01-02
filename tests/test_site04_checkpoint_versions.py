"""Opt-in historical checkpoint intervals through the existing durable store."""
import copy
import json
import time
from urllib.parse import urlencode

import pytest
from netconfig import site04_durable_inventory as inv, site_snmp_controller as ctrl, site_snmp
from netconfig import site04_inventory_reconstruction as reconstruction
from test_site_snmp_controller import setup, send, samples, count
from test_site04_durable_components import configure, emit, adj_report, ent_report
from test_site04_durable_inventory import start, V4, V6, proof, positive, observed
from test_site_collectors import console


def stored(m):
    return json.loads(m.db.conn.execute(f'SELECT body FROM {inv.TABLE}').fetchone()['body'])


def overwrite(m, scopes):
    body=inv._dump(scopes)
    with m.db.conn.transaction():
        m.db.conn.execute(f'UPDATE {inv.TABLE} SET body=?,digest=?',(body,inv._digest(body)))


def read(m, ts, component=False, **kwargs):
    return inv.view(m,'branch',as_of=ts,component_view=component,**kwargs)


def advance_clock(monkeypatch,t):
    monkeypatch.setattr(inv.time,'time',lambda:t)


@pytest.mark.parametrize('category',['routes','lldp','cdp','identity'])
def test_prior_checkpoint_survives_raw_eviction(setup,monkeypatch,category):
    monkeypatch.setenv(inv.VERSION_FLAG,'1')
    monkeypatch.setattr(ctrl,'ARCHIVE_ROWS',1)
    if category=='routes':
        m,s,cfg,j=start(setup,monkeypatch)
        first=positive(proof([V4])); second=positive(proof([V6]))
        def emit_route(r,n,t):
            return send(s,cfg,samples(j,r,t,n))
    else:
        m,s,cfg,j=configure(setup,monkeypatch)
        first=ent_report() if category=='identity' else adj_report(category,((1,1,'a'),(2,2,'b')))
        second=ent_report(up=120) if category=='identity' else adj_report(category,((1,1,'a'),),up=120)
        def emit_route(r,n,t):
            return emit(s,cfg,j[category],r,n,t)
    t=time.time(); emit_route(first,1,t)
    before=stored(m)[0]; advance_clock(monkeypatch,t+2); emit_route(second,2,t+1)
    assert count(m,'site_snmp_history')==1
    saved=stored(m)[0]
    assert saved['versions'][0]['checkpoint']==before
    assert saved['versions'][0]['successor']==saved['receipt']
    a=read(m,t,category!='routes'); assert a['state']=='retained_evidence_only' and a['versioned_scopes']==1
    r=a['scopes'][0];assert r['checkpoint_version']=='captured_prior' and r['receipt']==before['receipt']
    assert 'versions' not in r and all(x['resource_state']=='retained_unknown' for x in r['resources'])
    assert read(m,t+0.5,category!='routes')['scopes'][0]['receipt']['seq']==1
    b=read(m,t+1,category!='routes');assert b['versioned_scopes']==0 and b['scopes'][0]['receipt']['seq']==2
    assert read(m,t-0.001,category!='routes')['state']=='checkpoint_not_reconstructable_at_cutoff'
    # Eight-day archive expiry does not manufacture a missing checkpoint; the
    # version still has its exact admitted receipt and current roster fences.
    advance_clock(monkeypatch,t+8*86400);ctrl.prune_history(m,t+8*86400)
    data=reconstruction.reconstruct(m,'branch',t)
    assert data['archive']['state']=='outside_archive_window' and not data['complete_inventory']
    assert data['durable_routes' if category=='routes' else 'durable_components']['versioned_scopes']==1


def test_unknown_version_preserves_old_metric_provenance(setup,monkeypatch):
    monkeypatch.setenv(inv.VERSION_FLAG,'1');m,s,cfg,j=start(setup,monkeypatch,True)
    t=time.time();send(s,cfg,samples(j,observed([V4],[[1,2,3,4,5]]),t))
    advance_clock(monkeypatch,t+1);send(s,cfg,samples(j,site_snmp.unknown('routes',job=j,reason='timeout'),t+1,2))
    advance_clock(monkeypatch,t+2);send(s,cfg,samples(j,observed([V4],[[10,20,30,40,50]],uptime=102),t+2,3))
    prior=read(m,t+1)['scopes'][0]
    assert prior['receipt']['status']=='unknown'
    r=prior['resources'][0];assert r['latest_reason']=='timeout' and r['observed_at']==t
    assert r['metric_observations'][0]['value']==1 and r['metric_observations'][0]['freshness_receipt']['seq']==2
    assert read(m,t)['scopes'][0]['resources'][0]['latest_reason'] is None
    assert inv.view(m,'branch')['scopes'][0]['resources'][0]['metric_observations'][0]['value']==10


@pytest.mark.parametrize('kind',['late','equal','reboot','disabled'])
def test_boundary_invalidates_closed_intervals(setup,monkeypatch,kind):
    monkeypatch.setenv(inv.VERSION_FLAG,'1');m,s,cfg,j=configure(setup,monkeypatch)
    t=time.time();emit(s,cfg,j['lldp'],adj_report('lldp'),1,t)
    advance_clock(monkeypatch,t+2);emit(s,cfg,j['lldp'],adj_report('lldp',up=120),2,t+1)
    assert read(m,t,True)['versioned_scopes']==1
    r=adj_report('lldp',up=130);ts=t+2
    if kind=='late':
        ts=t+0.5
    if kind=='equal':
        ts=t+1
    if kind=='reboot':
        r[inv.components.adjacency.FIELD]['identity']['boots']=2
    if kind=='disabled':
        monkeypatch.delenv(inv.components.FLAG)
    emit(s,cfg,j['lldp'],r,3,ts)
    if kind=='disabled':
        monkeypatch.setenv(inv.components.FLAG,'1')
    assert 'versions' not in stored(m)[0]
    assert read(m,t,True)['versioned_scopes']==0
    assert not read(m,t,True)['scopes']


def test_disabled_gap_never_filled(setup,monkeypatch):
    monkeypatch.setenv(inv.VERSION_FLAG,'1');m,s,cfg,j=start(setup,monkeypatch)
    t=time.time()
    for i in range(1,5):
        advance_clock(monkeypatch,t+i)
        if i==3:
            monkeypatch.delenv(inv.VERSION_FLAG)
        if i==4:
            monkeypatch.setenv(inv.VERSION_FLAG,'1')
        send(s,cfg,samples(j,positive(proof([V4])),t+i,i))
    assert read(m,t+1)['versioned_scopes']==1
    assert read(m,t+2)['state']=='checkpoint_not_reconstructable_at_cutoff'
    assert read(m,t+3)['versioned_scopes']==1
    monkeypatch.delenv(inv.VERSION_FLAG)
    assert not read(m,t+1)['scopes']
    assert inv.view(m,'branch')['count']==1


def test_bounded_versions_and_resource_budget_preserve_current(setup,monkeypatch):
    monkeypatch.setenv(inv.VERSION_FLAG,'1');monkeypatch.setattr(inv,'MAX_VERSIONS',2);monkeypatch.setattr(inv,'MAX_RESOURCES',3)
    m,s,cfg,j=start(setup,monkeypatch);t=time.time()
    for i in range(1,5):
        advance_clock(monkeypatch,t+i);send(s,cfg,samples(j,positive(proof([V4])),t+i,i))
    assert len(stored(m)[0]['versions'])==2
    assert not read(m,t+1)['scopes']
    assert read(m,t+2)['versioned_scopes']==1
    advance_clock(monkeypatch,t+5);send(s,cfg,samples(j,positive(proof([V4,V6])),t+5,5))
    assert len(stored(m)[0]['versions'])==1
    assert inv.view(m,'branch')['count']==2
    assert not read(m,t+3)['scopes'] and read(m,t+4)['count']==1


@pytest.mark.parametrize('bad',['future_reference','nested','wrong_binding','overlap','successor_hash','excess'])
def test_corrupt_versions_refuse_view(setup,monkeypatch,bad):
    monkeypatch.setenv(inv.VERSION_FLAG,'1');m,s,cfg,j=start(setup,monkeypatch);t=time.time()
    for i in range(1,4):
        advance_clock(monkeypatch,t+i);send(s,cfg,samples(j,positive(proof([V4])),t+i,i))
    scopes=stored(m);vs=scopes[0]['versions'];prior=vs[0]['checkpoint']
    if bad=='future_reference':
        prior['resources'][0]['observed_at']=t+100
    if bad=='nested':
        prior['versions']=[]
    if bad=='wrong_binding':
        prior['binding']['job_key']='other'
    if bad=='overlap':
        vs[1]['checkpoint']['receipt']['observed_at']=t+1.5
    if bad=='successor_hash':
        vs[-1]['successor']['sha256']='0'*64
    if bad=='excess':
        vs.extend(copy.deepcopy(vs)*2)
    overwrite(m,scopes)
    assert read(m,t+1)['state']=='invalid_checkpoint'
    assert inv.view(m,'branch')['state']=='invalid_checkpoint'


def test_history_pruning_no_partial_rewrite(setup,monkeypatch):
    monkeypatch.setenv(inv.VERSION_FLAG,'1');m,s,cfg,j=start(setup,monkeypatch)
    t=time.time();send(s,cfg,samples(j,positive(proof([V4])),t,1))
    later=t+29*86400;advance_clock(monkeypatch,later)
    send(s,cfg,samples(j,positive(proof([V6])),later,2))
    assert read(m,t)['versioned_scopes']==1
    advance_clock(monkeypatch,t+31*86400);ctrl.prune_history(m,t+31*86400)
    assert 'versions' not in stored(m)[0]
    assert read(m,t)['state']=='checkpoint_not_reconstructable_at_cutoff'
    assert inv.view(m,'branch')['count']==1


def test_versioned_http_and_pagination_pin(console,monkeypatch):
    from netconfig.site_collectors import Sites
    from test_web_ux import _device
    m=console.m;m.settings.update(optional_site_collectors=True,optional_site_snmp=True,snmp_poll_interval=60)
    m.vault.create('fixture-only-password',iters=1000);m.unlock_vault('fixture-only-password')
    m.vault.set_secret('branch-snmp',community='fixture-community');_device(m,'sw','192.0.2.1',snmp_version='v2c',snmp_ref='branch-snmp')
    s=Sites(m);cfg=s.configure('branch','Branch',['sw'],'tester');cfg['instance']='b'*32
    m,s,cfg,j=configure((m,s,cfg),monkeypatch);monkeypatch.setenv(inv.VERSION_FLAG,'1');monkeypatch.setattr(inv,'MAX_DISPLAY',1)
    t=time.time();emit(s,cfg,j['lldp'],adj_report('lldp',((1,1,'a'),(2,2,'b'))),1,t)
    advance_clock(monkeypatch,t+2);emit(s,cfg,j['lldp'],adj_report('lldp',up=120),2,t+1)
    fields=dict(site='branch',view='component-inventory',inventory_as_of=t)
    path='/site-snmp-history?'+urlencode(fields)
    code,headers,body=console.request('GET',path,token=console.session())
    assert code==200 and headers['Cache-Control']=='no-store' and 'Captured prior receipt 1' in body and 'Next page' in body
    assert console.request('GET',path,token=console.session('viewer'))[0]==403
    first=read(m,t,True); cursor=first['next_cursor']; assert cursor
    assert read(m,t,True,cursor=cursor)['displayed_count']==1
    advance_clock(monkeypatch,t+3);emit(s,cfg,j['lldp'],adj_report('lldp',up=140),3,t+3)
    assert read(m,t,True,cursor=cursor)['state']=='inventory_page_changed'


def test_version_capture_rollback_and_retry(setup,monkeypatch):
    monkeypatch.setenv(inv.VERSION_FLAG,'1');m,s,cfg,j=start(setup,monkeypatch)
    t=time.time();send(s,cfg,samples(j,positive(proof([V4])),t));before=stored(m)
    advance_clock(monkeypatch,t+2);real=inv._save
    def fail(*a,**kw):
        real(*a,**kw);raise RuntimeError('fixture rollback')
    monkeypatch.setattr(inv,'_save',fail)
    with pytest.raises(RuntimeError,match='fixture rollback'):
        send(s,cfg,samples(j,positive(proof([V6])),t+1,2))
    assert stored(m)==before and count(m,'site_snmp_history')==1 and count(m,'site_snmp_pending')==1
    monkeypatch.setattr(inv,'_save',real);ctrl.project(m,'branch')
    assert stored(m)[0]['versions'][0]['checkpoint']==before[0]
    assert count(m,'site_snmp_pending')==0


def test_local_restore_retains_versions_but_not_admission(tmp_path,monkeypatch):
    from test_site04_restore_fence import create_fixture,manager,snapshot,restore,PW
    from netconfig.site_collectors import Sites
    from test_site_snmp_controller import assignment
    monkeypatch.setenv(inv.VERSION_FLAG,'1');home=tmp_path/'home';m,s,cfg=create_fixture(home)
    try:
        m.inv.upsert(name='sw',snmp_ref='branch-snmp');m,s,cfg,j=configure((m,s,cfg),monkeypatch)
        t=time.time();emit(s,cfg,j['lldp'],adj_report('lldp'),1,t)
        advance_clock(monkeypatch,t+2);emit(s,cfg,j['lldp'],adj_report('lldp',up=120),2,t+1)
        before=stored(m);assert read(m,t,True)['versioned_scopes']==1
    finally:
        m.close()
    snap=tmp_path/'snap';assert snapshot(home,snap)['verified']
    assert restore(home,snap)['collector_repair_required']
    m=manager(home)
    try:
        assert stored(m)==before
        m.unlock_vault(PW)
        with pytest.raises(PermissionError):
            assignment(Sites(m),cfg)
        assert not read(m,t,True)['scopes']
    finally:
        m.close()
