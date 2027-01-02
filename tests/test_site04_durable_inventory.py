"""Durable route evidence through actual controller ingestion and SQLite maintenance."""
import hashlib
import time
from urllib.parse import urlencode
import pytest
from netconfig import site04_durable_inventory as inv, site_snmp_controller as controller, site_snmp
from netconfig import historical_topology as history
from test_site_snmp_controller import setup, send, samples, count, assignment
from test_site04_route_history import V4, V6, proof
from test_site04_route_projection import configure, positive, neighbor, neighbor_result
from test_site04_route_continuity import scoped_jobs
from test_site04_independent_metrics import enable, observed
from test_site_collectors import console


def start(setup, monkeypatch, metrics=False):
    monkeypatch.setenv(inv.FLAG, '1')
    return (enable if metrics else configure)(setup, monkeypatch)


def view(m):
    return inv.view(m, 'branch')


def resources(m):
    return {r['index']:r for s in view(m)['scopes'] for r in s['resources']}


def test_default_off_no_backfill(setup, monkeypatch):
    monkeypatch.delenv(inv.FLAG, raising=False)
    m,s,cfg,j=configure(setup,monkeypatch)
    send(s,cfg,samples(j,positive(proof([V4])),time.time()))
    assert count(m,inv.TABLE)==0
    assert view(m)['state']=='disabled_or_unsupported'
    monkeypatch.setenv(inv.FLAG,'1')
    assert view(m)['state']=='not_captured'
    send(s,cfg,samples(j,positive(proof([V6])),time.time(),2))
    assert set(resources(m))=={V6}


def test_archive_capacity_eviction_keeps_last_positive_evidence(setup, monkeypatch):
    m,s,cfg,j=start(setup,monkeypatch,True)
    monkeypatch.setattr(controller,'ARCHIVE_ROWS',1)
    t=time.time();send(s,cfg,samples(j,observed([V4,V6],[[10,11,12,13,14],[20,21,22,23,24]]),t))
    raw=m.db.conn.execute('SELECT body FROM site_snmp_history').fetchone()['body'];digest=hashlib.sha256(raw.encode()).hexdigest()
    t2=time.time();send(s,cfg,samples(j,observed([V4],[[None,31,32,33,34]],uptime=102),t2,2))
    assert count(m,'site_snmp_history')==1
    rows=resources(m);a=rows[V4];b=rows[V6]
    assert b['observed_at']==t and b['observed_seq']==1 and b['observed_sha256']==digest
    assert b['resource_state']=='retained_unknown' and b['latest_reason']=='resource_not_observed'
    assert a['observed_at']==t2 and a['metrics'][0] is None
    c=a['metric_observations'][0];assert c['value']==10 and c['observed_at']==t and c['observed_sha256']==digest and c['state']=='retained_unknown'
    assert a['metric_observations'][1]['observed_at']==t2
    g=history.graph(m,'branch',time.time());assert g['routes']==[]
    assert V6 not in {r['index'] for r in g['nodes'][0]['route_views'][0]['resources']}
    assert count(m,'site_snmp_projection')==0


def test_age_prune_and_expiration(setup, monkeypatch):
    m,s,cfg,j=start(setup,monkeypatch)
    t=time.time();send(s,cfg,samples(j,positive(proof([V4])),t))
    later=t+8*86400;monkeypatch.setattr(inv.time,'time',lambda:later)
    assert controller.prune_history(m,later)==1
    assert count(m,'site_snmp_history')==0
    assert resources(m)[V4]['observed_at']==t
    later=t+31*86400
    assert view(m)['state']=='retention_expired'
    controller.prune_history(m,later)
    assert count(m,inv.TABLE)==0
    assert view(m)['state']=='not_captured'


def test_individual_metric_expiration_without_core_refresh(setup, monkeypatch):
    m,s,cfg,j=start(setup,monkeypatch,True)
    t=time.time();send(s,cfg,samples(j,observed([V4,V6],[[10,11,12,13,14],[20,21,22,23,24]]),t))
    later=t+8*86400;monkeypatch.setattr(inv.time,'time',lambda:later)
    send(s,cfg,samples(j,observed([V4],[[None,31,32,33,34]],uptime=102),later,2))
    later=t+31*86400
    row=resources(m)[V4]
    assert V6 not in resources(m)
    assert row['metric_observations'][0]['value'] is None and row['metric_observations'][0]['observed_at'] is None
    assert row['metric_observations'][0]['unknown_reason']=='retention_expired'
    assert row['metric_observations'][1]['value']==31
    controller.prune_history(m,later)
    raw=m.db.conn.execute(f'SELECT body FROM {inv.TABLE}').fetchone()['body']
    assert V6 not in raw and 'retention_expired' in raw


def test_unknown_does_not_refresh(setup, monkeypatch):
    m,s,cfg,j=start(setup,monkeypatch,True)
    t=time.time();send(s,cfg,samples(j,observed([V4],[[1,2,3,4,5]]),t))
    t2=time.time();send(s,cfg,samples(j,site_snmp.unknown('routes',job=j,reason='timeout'),t2,2))
    r=resources(m)[V4];assert r['observed_at']==t and r['latest_reason']=='timeout'
    assert all(c['observed_at']==t and c['latest_reason']=='timeout' and c['freshness_receipt']['seq']==2 for c in r['metric_observations'])
    assert view(m)['scopes'][0]['receipt']['observed_at']==t2


@pytest.mark.parametrize('kind',['late','equal','uptime','core','assignment','disabled'])
def test_continuity_fences(setup,monkeypatch,kind):
    m,s,cfg,j=start(setup,monkeypatch,True)
    t=time.time();send(s,cfg,samples(j,observed([V4],[[10,11,12,13,14]],uptime=500),t))
    if kind in {'late','equal'}:
        if kind=='late':
            t2=time.time();send(s,cfg,samples(j,observed([V4],[[10,11,12,13,14]],uptime=502),t2,2))
        seq=3 if kind=='late' else 2
        send(s,cfg,samples(j,observed([V6],[[20,21,22,23,24]],uptime=100),t,seq))
        assert not resources(m)
        assert view(m)['scopes'][0]['boundary']=='late_or_conflicting_receipt'
        send(s,cfg,samples(j,observed([V6],[[20,21,22,23,24]],uptime=101),time.time(),seq+1))
        assert set(resources(m))=={V6};return
    if kind=='assignment':
        m.vault.set_secret('branch-snmp',community='rotated')
        _,_,_,j=enable((m,s,cfg),monkeypatch)
        assert not resources(m)
    if kind=='disabled':
        monkeypatch.delenv(inv.FLAG)
        send(s,cfg,samples(j,site_snmp.unknown('routes',job=j,reason='timeout'),time.time(),2))
        assert view(m)['state']=='disabled_or_unsupported'
        monkeypatch.setenv(inv.FLAG,'1')
        assert not resources(m)
    seq=3 if kind=='disabled' else 2
    send(s,cfg,samples(j,observed([V4],[[None,2,3,4,5]],uptime=100 if kind=='uptime' else 502,ifindex=2 if kind=='core' else 1),time.time(),seq))
    assert resources(m)[V4]['metric_observations'][0]['value'] is None


def test_scoped_neighbors_never_merge_vrf_or_mapping(setup,monkeypatch):
    monkeypatch.setenv(inv.FLAG,'1');m,s,cfg,ns=scoped_jobs(setup,monkeypatch)
    a=neighbor('192.0.2.1','02:00:00:00:00:01');b=dict(a,mac='02:00:00:00:00:02')
    send(s,cfg,samples(ns['ctx-red'],neighbor_result(ns['ctx-red'],[a]),time.time()))
    send(s,cfg,samples(ns['ctx-blue'],neighbor_result(ns['ctx-blue'],[a]),time.time(),2))
    send(s,cfg,samples(ns['ctx-red'],neighbor_result(ns['ctx-red'],[b]),time.time(),3))
    by={v['scope']['context_name']:v for v in view(m)['scopes']}
    assert len(by['ctx-red']['resources'])==2 and len(by['ctx-blue']['resources'])==1
    assert next(r for r in by['ctx-red']['resources'] if r['mac']==a['mac'])['latest_reason']=='mapping_changed'
    assert by['ctx-blue']['resources'][0]['latest_reason'] is None


def test_capacity_refuses_without_evicting_or_affecting_archive(setup,monkeypatch):
    m,s,cfg,j=start(setup,monkeypatch);monkeypatch.setattr(inv,'MAX_RESOURCES',1)
    send(s,cfg,samples(j,positive(proof([V4])),time.time()))
    before=m.db.conn.execute(f'SELECT body FROM {inv.TABLE}').fetchone()['body']
    send(s,cfg,samples(j,positive(proof([V6])),time.time(),2))
    assert view(m)['state']=='capacity_exceeded' and not view(m)['scopes']
    assert m.db.conn.execute(f'SELECT body FROM {inv.TABLE}').fetchone()['body']==before
    assert count(m,'site_snmp_history')==2
    send(s,cfg,samples(j,positive(proof([V4])),time.time(),3))
    assert view(m)['state']=='capacity_exceeded' and count(m,'site_snmp_history')==3


def test_capture_rollback_with_archive(setup,monkeypatch):
    m,s,cfg,j=start(setup,monkeypatch)
    real=inv._save
    def fail(*a,**kw):
        real(*a,**kw);raise RuntimeError('fixture rollback')
    monkeypatch.setattr(inv,'_save',fail)
    try:
        send(s,cfg,samples(j,positive(proof([V4])),time.time()))
    except RuntimeError:
        pass
    assert count(m,inv.TABLE)==0 and count(m,'site_snmp_history')==0 and count(m,'site_snmp_pending')==1
    monkeypatch.setattr(inv,'_save',real);controller.project(m,'branch')
    assert set(resources(m))=={V4} and count(m,'site_snmp_pending')==0


def test_corrupt_checkpoint_refused_and_no_archive_fallback(setup,monkeypatch):
    m,s,cfg,j=start(setup,monkeypatch);send(s,cfg,samples(j,positive(proof([V4])),time.time()))
    with controller.write_transaction(m.db.conn):
        m.db.conn.execute(f"UPDATE {inv.TABLE} SET body='[]'")
    assert view(m)['state']=='invalid_checkpoint'
    send(s,cfg,samples(j,positive(proof([V6])),time.time(),2))
    assert count(m,'site_snmp_history')==2 and view(m)['state']=='invalid_checkpoint'


def test_web_admin_no_store(console,monkeypatch):
    from netconfig.site_collectors import Sites
    from test_web_ux import _device
    m=console.m;m.settings.update(optional_site_collectors=True,optional_site_snmp=True,snmp_poll_interval=60)
    m.vault.create('fixture-only-password',iters=1000);m.unlock_vault('fixture-only-password')
    m.vault.set_secret('branch-snmp',community='fixture-community')
    _device(m,'sw','192.0.2.1',snmp_version='v2c',snmp_ref='branch-snmp')
    s=Sites(m);cfg=s.configure('branch','Branch',['sw'],'tester');cfg['instance']='b'*32
    m,s,cfg,j=start((m,s,cfg),monkeypatch,True)
    send(s,cfg,samples(j,observed([V4],[[1,2,3,4,5]]),time.time()))
    path='/site-snmp-history?'+urlencode(dict(site='branch',view='inventory'))
    status,headers,body=console.request('GET',path,token=console.session())
    assert status==200 and headers['Cache-Control']=='no-store'
    assert 'retained_evidence_only' in body and 'retained Unknown' in body and 'Metric 1: 1' in body
    assert 'fixture-community' not in body
    assert console.request('GET',path,token=console.session('viewer'))[0]==403


def test_reopen_sqlite_and_restore_epoch_refusal(tmp_path,monkeypatch):
    from test_site04_restore_fence import create_fixture, manager, snapshot, restore, PW
    home=tmp_path/'home';m,s,cfg=create_fixture(home)
    try:
        m,s,cfg,j=start((m,s,cfg),monkeypatch,True)
        t=time.time();send(s,cfg,samples(j,observed([V4],[[10,11,12,13,14]]),t))
        later=t+8*86400;monkeypatch.setattr(inv.time,'time',lambda:later)
        controller.prune_history(m,later)
    finally:
        m.close()
    snap=tmp_path/'snap';assert snapshot(home,snap)['verified']
    m=manager(home)
    try:
        assert resources(m)[V4]['observed_at']==t and count(m,'site_snmp_history')==0
        assert resources(m)[V4]['unknown_reason']=='stale'
    finally:
        m.close()
    assert restore(home,snap)['collector_repair_required']
    m=manager(home)
    try:
        assert view(m)['state']=='outside_pairing' and not view(m)['scopes']
    finally:
        m.close()


def test_future_receipt_hidden_until_timestamp(setup,monkeypatch):
    m,s,cfg,j=start(setup,monkeypatch)
    t=time.time()+10;send(s,cfg,samples(j,positive(proof([V4])),t))
    assert view(m)['state']=='clock_ahead' and not resources(m)
    monkeypatch.setattr(inv.time,'time',lambda:t+1)
    assert resources(m)[V4]['observed_at']==t


def test_postgres_flag_never_creates_or_reads_new_table(monkeypatch):
    """An unguarded/old PostgreSQL schema never receives inventory DDL or DML."""
    from types import SimpleNamespace
    from netconfig import site_contract
    class NoInventorySQL:
        dialect='postgres'
        _transaction_depth=1
        def execute(self,sql,params=()):
            if sql.startswith('SELECT pg_advisory_xact_lock') or sql.startswith('SELECT set_config'):
                return None
            if sql.startswith('SELECT to_regclass'):
                return SimpleNamespace(fetchone=lambda:dict(present=None))
            pytest.fail('unsupported DB must not execute inventory SQL: '+sql)
    monkeypatch.setattr(site_contract,'fence_ready',lambda conn:False)
    monkeypatch.setenv(inv.FLAG,'1');monkeypatch.setenv('NETCONFIG_SITE04_POSITIVE_ROUTE_RESOURCES','1')
    conn=NoInventorySQL();assert not inv.enabled(conn)
    inv.ensure_schema(conn);inv.prune(conn,time.time());inv.record(conn,{'category':'routes'},'history')


def test_display_bound_without_resource_queries(setup,monkeypatch):
    m,s,cfg,j=start(setup,monkeypatch)
    send(s,cfg,samples(j,positive(proof([V4,V6])),time.time()))
    monkeypatch.setattr(inv,'MAX_DISPLAY',1)
    v=view(m);assert v['count']==2 and v['truncated'] and len(v['scopes'][0]['resources'])==1


def test_features_disabled_hide_inventory(setup,monkeypatch):
    m,s,cfg,j=start(setup,monkeypatch)
    send(s,cfg,samples(j,positive(proof([V4])),time.time()))
    m.settings['optional_site_snmp']=False
    assert view(m)['state']=='disabled_or_unsupported'


def test_duplicate_ack_does_not_replace_checkpoint(setup,monkeypatch):
    m,s,cfg,j=start(setup,monkeypatch)
    parts=samples(j,positive(proof([V4])),time.time())
    assert send(s,cfg,parts)=={'ack':1}
    before=dict(m.db.conn.execute(f'SELECT * FROM {inv.TABLE}').fetchone())
    assert send(s,cfg,parts)=={'ack':1}
    assert dict(m.db.conn.execute(f'SELECT * FROM {inv.TABLE}').fetchone())==before


def test_global_capacity_visible_without_evicting_other_site(setup,monkeypatch):
    m,s,cfg,j=start(setup,monkeypatch)
    with controller.write_transaction(m.db.conn):
        m.db.conn.execute(f'INSERT INTO {inv.TABLE} VALUES(?,?,?,?,?)',('other',time.time(),'available','[]',inv._digest('[]')))
    monkeypatch.setattr(inv,'MAX_SITES',1)
    send(s,cfg,samples(j,positive(proof([V4])),time.time()))
    assert view(m)['state']=='capacity_exceeded' and count(m,'site_snmp_history')==1
    assert count(m,inv.TABLE)==1
    assert m.db.conn.execute(f'SELECT site FROM {inv.TABLE}').fetchone()['site']=='other'


def test_capacity_expiry_does_not_reactivate_old_checkpoint(setup,monkeypatch):
    m,s,cfg,j=start(setup,monkeypatch)
    monkeypatch.setattr(inv,'MAX_RESOURCES',1)
    t=time.time();send(s,cfg,samples(j,positive(proof([V4])),t))
    send(s,cfg,samples(j,positive(proof([V6])),time.time(),2))
    assert view(m)['state']=='capacity_exceeded'
    later=t+31*86400;monkeypatch.setattr(inv.time,'time',lambda:later)
    controller.prune_history(m,later)
    assert count(m,inv.TABLE)==0
    send(s,cfg,samples(j,positive(proof([V6])),later,3))
    assert set(resources(m))=={V6}


def test_membership_reconfigure_hides_old_scope(setup,monkeypatch):
    m,s,cfg,j=start(setup,monkeypatch)
    send(s,cfg,samples(j,positive(proof([V4])),time.time()))
    new=s.configure('branch','Branch',['sw'],'tester');new['instance']='c'*32
    assert not resources(m)
    j2=assignment(s,new,allow_routes=True,allow_positive_routes=True)['routes']
    send(s,new,samples(j2,positive(proof([V6])),time.time()))
    assert set(resources(m))=={V6}


def test_additive_schema_existing_sqlite_archive_preserved(setup,monkeypatch):
    m,s,cfg,j=configure(setup,monkeypatch)
    send(s,cfg,samples(j,positive(proof([V4])),time.time()))
    prior=dict(m.db.conn.execute('SELECT * FROM site_snmp_history').fetchone())
    with controller.write_transaction(m.db.conn):
        m.db.conn.execute(f'DROP TABLE {inv.TABLE}')
        controller.ensure_schema(m.db.conn)
        controller.ensure_schema(m.db.conn)
    assert count(m,inv.TABLE)==0 and dict(m.db.conn.execute('SELECT * FROM site_snmp_history').fetchone())==prior
    monkeypatch.setenv(inv.FLAG,'1')
    assert view(m)['state']=='not_captured'
