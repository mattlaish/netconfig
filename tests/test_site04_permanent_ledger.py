"""Actual SQLite receipt capture via existing controller; simulated SNMP."""
import json
import time
import pytest
from netconfig import site04_permanent_ledger as ledger, site04_durable_inventory as inv
from netconfig import site_snmp_controller as ctrl, site_snmp as site
from test_site_snmp_controller import setup, send, samples, count
from test_site_collectors import console
from test_site04_durable_components import configure, emit, adj_report, ent_report, fixture_rows
import test_site04_route_withdrawal as route
import test_site04_neighbor_negative as neighbor
import test_site04_tombstones as prior


def on(monkeypatch):
    monkeypatch.setenv(ledger.FLAG,'1')
def records(m):
    return ledger.view(m,'branch')['records']

@pytest.mark.parametrize('cat',['lldp','cdp','identity'])
def test_components_survive_both_retention_windows(setup,monkeypatch,cat):
    on(monkeypatch);m,s,cfg,j=configure(setup,monkeypatch);t=time.time()
    if cat=='identity':
        emit(s,cfg,j[cat],ent_report(),ts=t)
        rows=fixture_rows();rows[2]['serial']=b'NEW'
        emit(s,cfg,j[cat],ent_report(rows,120,110),2)
        expected='reported_identity_changed_at_slot'
    else:
        emit(s,cfg,j[cat],adj_report(cat,((1,1,'a'),(2,2,'b'))),ts=t)
        emit(s,cfg,j[cat],adj_report(cat,((1,1,'a'),),up=120),2)
        expected='not_reobserved_in_complete_view'
    before=records(m);assert len(before)==1 and before[0]['category']==cat
    assert any(e['evidence']['event']['state']==expected for e in before[0]['events'])
    assert all(e['authority']=='lifecycle_observation' for e in before[0]['events'])
    now=t+31*86400;monkeypatch.setattr(inv.time,'time',lambda:now);ctrl.prune_history(m,now)
    assert count(m,inv.TABLE)==0 and count(m,'site_snmp_history')==0
    assert records(m)==before


def test_route_explicit_not_unknown(setup,monkeypatch):
    on(monkeypatch);m,s,cfg,j=route.start(setup,monkeypatch);t=time.time()
    send(s,cfg,samples(j,route.report([route.V4,route.V6]),t))
    assert records(m)==[]
    monkeypatch.setattr(inv.time,'time',lambda:t+4)
    send(s,cfg,samples(j,route.report([route.V6],[route.V4],up=104),t+1,2))
    before=records(m);assert len(before)==1
    e=before[0]['events'][0];assert e['authority']=='withdrawal_observation' and e['resource']==route.V4 and e['evidence']['prior_seq']==1
    send(s,cfg,samples(j,site.unknown('routes',job=j,reason='timeout'),t+2,3))
    assert records(m)==before
    assert count(m,'site_snmp_projection')==0


def test_neighbor_invalidation_not_empty(setup,monkeypatch):
    on(monkeypatch);m,s,cfg,ns=neighbor.enable(setup,monkeypatch);j=ns['ctx-red'];t=time.time()
    send(s,cfg,samples(j,neighbor.report(j,[neighbor.A,neighbor.B]),t))
    monkeypatch.setattr(inv.time,'time',lambda:t+10)
    send(s,cfg,samples(j,neighbor.report(j,[neighbor.B],[neighbor.A],up=104),t+1,2))
    before=records(m);assert len(before)==1 and before[0]['events'][0]['authority']=='neighbor_invalidation_observation'
    send(s,cfg,samples(j,neighbor.report(j,empty=True,up=108),t+2,3))
    assert records(m)==before


def test_applied_fdb_and_reobservation(setup,monkeypatch):
    on(monkeypatch);m,s,cfg,jobs,t=prior.cfg_extended(setup,monkeypatch);j=jobs['vlan_fdb']
    send(s,cfg,samples(j,prior.positive(monkeypatch,j,prior.fdbvalues([prior.FDB1])),t))
    send(s,cfg,samples(j,prior.neg_fdb(monkeypatch,j),t+2,2))
    r=records(m);assert len(r)==1 and r[0]['events'][0]['evidence']['reason']=='fdb_invalid'
    send(s,cfg,samples(j,prior.positive(monkeypatch,j,prior.fdbvalues([prior.FDB1]),ticks=1500),t+3,3))
    assert records(m)[0]['events'][0]['evidence']['event']=='reobserved'
    assert records(m)[1]==r[0]


def test_capacity_rollback_and_retry(setup,monkeypatch):
    on(monkeypatch);m,s,cfg,j=configure(setup,monkeypatch);t=time.time()
    emit(s,cfg,j['lldp'],adj_report('lldp',((1,1,'a'),(2,2,'b'))),ts=t)
    monkeypatch.setattr(inv.time,'time',lambda:t+2)
    monkeypatch.setattr(ledger,'MAX_TOTAL_BYTES',1)
    report=adj_report('lldp',((1,1,'a'),),up=120)
    with pytest.raises(RuntimeError,match='capacity exceeded'):
        emit(s,cfg,j['lldp'],report,2,t+1)
    assert records(m)==[] and count(m,'site_snmp_history')==1
    assert count(m,'site_snmp_pending')==1
    monkeypatch.setattr(ledger,'MAX_TOTAL_BYTES',64*1024*1024)
    ctrl.project(m,'branch')
    assert len(records(m))==1 and count(m,'site_snmp_pending')==0


def test_default_off_no_backfill(setup,monkeypatch):
    monkeypatch.delenv(ledger.FLAG,raising=False);m,s,cfg,j=configure(setup,monkeypatch)
    emit(s,cfg,j['lldp'],adj_report('lldp',((1,1,'a'),(2,2,'b'))))
    emit(s,cfg,j['lldp'],adj_report('lldp',((1,1,'a'),),up=120),2)
    assert not ledger._present(m.db.conn);on(monkeypatch)
    emit(s,cfg,j['lldp'],site.unknown('lldp',reason='timeout')[0],3)
    assert records(m)==[]


def test_postgres_incompatible_guard(monkeypatch):
    from netconfig import site_contract
    on(monkeypatch)
    class PG:
        dialect='postgres'
    monkeypatch.setattr(site_contract,'fence_ready',lambda c:False)
    assert not ledger.enabled(PG())


def test_no_ordinary_unknown_or_epoch_tombstone(setup,monkeypatch):
    on(monkeypatch);m,s,cfg,j=configure(setup,monkeypatch)
    emit(s,cfg,j['identity'],ent_report());emit(s,cfg,j['identity'],site.unknown('identity',reason='timeout')[0],2)
    assert records(m)==[]
    r=ent_report(up=120);r[inv.components.entity.FIELD]['identity']['boots']=2
    emit(s,cfg,j['identity'],r,3);assert records(m)==[]


def test_web_scope_digest_and_cursor(console,monkeypatch):
    from netconfig.site_collectors import Sites
    from test_web_ux import _device
    on(monkeypatch);m=console.m;m.settings.update(optional_site_collectors=True,optional_site_snmp=True,snmp_poll_interval=60)
    m.vault.create('fixture-only-password',iters=1000);m.unlock_vault('fixture-only-password')
    m.vault.set_secret('branch-snmp',community='fixture-community');_device(m,'sw','192.0.2.1',snmp_version='v2c',snmp_ref='branch-snmp')
    s=Sites(m);cfg=s.configure('branch','Branch',['sw'],'tester');cfg['instance']='b'*32
    m,s,cfg,j=configure((m,s,cfg),monkeypatch)
    emit(s,cfg,j['lldp'],adj_report('lldp',((1,1,'a'),(2,2,'b'))))
    emit(s,cfg,j['lldp'],adj_report('lldp',((1,1,'a'),),up=120),2)
    path='/site-snmp-history?site=branch&view=permanent-ledger'
    status,headers,body=console.request('GET',path,token=console.session())
    assert status==200 and headers['Cache-Control']=='no-store' and 'not_reobserved_in_complete_view' in body
    assert 'fixture-auth' not in body and console.request('GET',path,token=console.session('viewer'))[0]==403
    assert ledger.view(m,'other')['records']==[] and ledger.view(m,'branch','other')['records']==[]
    assert console.request('GET',path+'&ledger_before=bad',token=console.session())[0]==400
    m.db.conn.execute(f"UPDATE {ledger.TABLE} SET digest='bad'");m.db.conn.commit()
    assert ledger.view(m,'branch')['state']=='invalid_receipt'

@pytest.mark.parametrize('cat',['lldp','cdp'])
def test_three_receipt_reappearance_without_archive(setup,monkeypatch,cat):
    on(monkeypatch);m,s,cfg,j=configure(setup,monkeypatch);t=time.time()
    monkeypatch.setattr(ctrl,'ARCHIVE_ROWS',1)
    emit(s,cfg,j[cat],adj_report(cat,((1,1,'a'),(2,2,'b'))),ts=t)
    emit(s,cfg,j[cat],adj_report(cat,((1,1,'a'),),up=120),2)
    emit(s,cfg,j[cat],adj_report(cat,((1,1,'a'),(2,4,'b')),up=140),3)
    assert count(m,'site_snmp_history')==1
    r=records(m);assert len(r)==2
    evidence=[x['evidence'] for x in r[0]['events'] if x['authority']=='historical_reobservation_after_qualified_gap']
    assert len(evidence)==1 and [evidence[0][k]['seq'] for k in ('prior','gap','receipt')]==[1,2,3]


def test_route_reappearance_without_archive(setup,monkeypatch):
    on(monkeypatch);m,s,cfg,j=route.start(setup,monkeypatch);t=time.time()
    monkeypatch.setattr(ctrl,'ARCHIVE_ROWS',1);monkeypatch.setattr(inv.time,'time',lambda:t+4)
    # Admission must precede first observation; both are within the receive window.
    send(s,cfg,samples(j,route.report([route.V4]),t))
    send(s,cfg,samples(j,route.report([],[route.V4],up=104),t+1,2))
    send(s,cfg,samples(j,route.report([route.V4],up=108),t+2,3))
    assert count(m,'site_snmp_history')==1
    r=records(m);assert r[0]['events'][0]['authority']=='historical_reobservation_after_qualified_gap'
    assert [r[0]['events'][0]['evidence'][k]['seq'] for k in ('prior','gap','receipt')]==[1,2,3]


def test_neighbor_reappearance_without_archive(setup,monkeypatch):
    on(monkeypatch);m,s,cfg,ns=neighbor.enable(setup,monkeypatch);j=ns['ctx-red'];t=time.time()
    monkeypatch.setattr(ctrl,'ARCHIVE_ROWS',1);monkeypatch.setattr(inv.time,'time',lambda:t+4)
    send(s,cfg,samples(j,neighbor.report(j,[neighbor.A,neighbor.B]),t))
    send(s,cfg,samples(j,neighbor.report(j,[neighbor.B],[neighbor.A],up=104),t+1,2))
    send(s,cfg,samples(j,neighbor.report(j,[neighbor.A],up=108),t+2,3))
    r=records(m);assert r[0]['events'][0]['authority']=='historical_reobservation_after_qualified_gap'
    assert [r[0]['events'][0]['evidence'][k]['seq'] for k in ('prior','gap','receipt')]==[1,2,3]


def test_unknown_breaks_three_receipt_chain(setup,monkeypatch):
    on(monkeypatch);m,s,cfg,j=configure(setup,monkeypatch);t=time.time()
    emit(s,cfg,j['lldp'],adj_report('lldp',((1,1,'a'),(2,2,'b'))),ts=t)
    emit(s,cfg,j['lldp'],adj_report('lldp',((1,1,'a'),),up=120),2)
    emit(s,cfg,j['lldp'],site.unknown('lldp',reason='timeout')[0],3)
    emit(s,cfg,j['lldp'],adj_report('lldp',((1,1,'a'),(2,4,'b')),up=140),4)
    assert len(records(m))==1


def test_applied_ip_and_fdb_count_and_pagination(setup,monkeypatch):
    on(monkeypatch);m,s,cfg,jobs,t=prior.configure(setup,monkeypatch)
    j=jobs['ip_neighbors'];send(s,cfg,samples(j,prior.positive(monkeypatch,j,prior.ipvalues([prior.IP1,prior.IP2])),t))
    send(s,cfg,samples(j,prior.invalid(monkeypatch,j),t+2,2))
    j=jobs['vlan_fdb'];send(s,cfg,samples(j,prior.positive(monkeypatch,j,prior.fdbvalues([prior.FDB1,prior.FDB2])),t+3,3))
    send(s,cfg,samples(j,prior.zero(monkeypatch,j),t+4,4))
    before=records(m);assert [x['events'][0]['evidence']['reason'] for x in before]==['fdb_dynamic_zero','ip_invalid']
    monkeypatch.setattr(ledger,'MAX_DISPLAY',1);page=ledger.view(m,'branch');assert page['truncated'] and page['records']==before[:1]
    assert ledger.view(m,'branch',before=page['next_before'])['records']==before[1:]
    monkeypatch.delenv(ledger.FLAG);assert not ledger.view(m,'branch')['capture_enabled'] and ledger.view(m,'branch')['records']==before[:1]


def test_applied_capacity_preserves_canonical_mapping(setup,monkeypatch):
    on(monkeypatch);m,s,cfg,jobs,t=prior.cfg_extended(setup,monkeypatch);j=jobs['vlan_fdb']
    send(s,cfg,samples(j,prior.positive(monkeypatch,j,prior.fdbvalues([prior.FDB1,prior.FDB2])),t))
    old=m.db.get_vlan_fdb('sw');monkeypatch.setattr(ledger,'MAX_BATCHES',0)
    with pytest.raises(RuntimeError,match='capacity exceeded'):
        send(s,cfg,samples(j,prior.neg_fdb(monkeypatch,j),t+2,2))
    assert m.db.get_vlan_fdb('sw')==old and count(m,'site_snmp_pending')==1 and records(m)==[]
    monkeypatch.setattr(ledger,'MAX_BATCHES',100000);ctrl.project(m,'branch');assert len(records(m))==1

@pytest.mark.parametrize('case',['success','no_approval','active','live_lock','tampered','post_verify_failure'])
def test_v9_to_v10_guard(monkeypatch,case):
    from types import SimpleNamespace
    from netconfig import site_contract as c
    from test_site04_postgres_inventory import catalog
    calls=[];new=[False]
    def execute(sql,params=()):
        calls.append(sql)
        if sql.startswith('SELECT node_id'):
            return SimpleNamespace(fetchall=lambda:[dict(node_id='old',state='ACTIVE' if case=='active' else 'DRAINED')])
        if sql.startswith('SELECT pg_try'):
            return SimpleNamespace(fetchone=lambda:dict(locked=case!='live_lock'))
        if sql.startswith('CREATE OR REPLACE FUNCTION'):
            new[0]=True
    def guards(conn):
        rows=catalog(c.CONTRACT,c.GUARDED_TABLES) if new[0] else catalog(c.COMPONENT_INVENTORY_CONTRACT,c.INVENTORY_GUARDED_TABLES)
        if case=='tampered' or case=='post_verify_failure' and new[0]:
            rows[-1]['enabled']='D'
        return rows
    conn=SimpleNamespace(dialect='postgres',_transaction_depth=1,execute=execute)
    manager=SimpleNamespace(db=SimpleNamespace(conn=conn,_lock_key=lambda n:42),cluster_node_id='new')
    monkeypatch.setattr(c,'_guards',guards);monkeypatch.setenv('NETCONFIG_SITE04_DB_FENCE_UPGRADE','0' if case=='no_approval' else '1')
    if case=='success':
        c.upgrade_previous_fence(manager)
        assert c.fence_ready(conn) and not c.fence_ready(conn,c.COMPONENT_INVENTORY_CONTRACT)
        lock=next(i for i,x in enumerate(calls) if x.startswith('LOCK TABLE'))
        create=next(i for i,x in enumerate(calls) if x.startswith('CREATE TABLE'))
        function=next(i for i,x in enumerate(calls) if x.startswith('CREATE OR REPLACE FUNCTION'))
        assert lock<create<function and inv.TABLE in calls[lock] and ledger.TABLE not in calls[lock]
        assert ledger.TABLE in calls[create] and 'IF NOT EXISTS' not in calls[create]
        assert len([x for x in calls if x.startswith('CREATE TABLE')])==1
    else:
        with pytest.raises(RuntimeError):
            c.upgrade_previous_fence(manager)
        assert new[0]==(case=='post_verify_failure')


def test_pg_adapter_capture_read_committed_and_rollback(setup,monkeypatch):
    from netconfig import site_contract as c
    from test_site04_postgres_inventory import PgAdapter
    on(monkeypatch);m,s,cfg,j=configure(setup,monkeypatch);t=time.time()
    emit(s,cfg,j['lldp'],adj_report('lldp',((1,1,'a'),(2,2,'b'))),ts=t)
    emit(s,cfg,j['lldp'],adj_report('lldp',((1,1,'a'),),up=120),2)
    before=records(m)[0];conn=m.db.conn
    raw=dict(conn.execute('SELECT * FROM site_snmp_history WHERE seq=2').fetchone())
    with conn.transaction():
        conn.execute(f'DELETE FROM {ledger.TABLE}')
    proxy=PgAdapter(conn,t+2)
    monkeypatch.setattr(c,'fence_ready',lambda c:True)
    monkeypatch.setattr(c,'compatible',lambda m:True);monkeypatch.setattr(ctrl,'is_authority',lambda m:True)
    with pytest.raises(RuntimeError,match='injected'):
        with conn.transaction():
            ledger._append(proxy,raw,before['events']);raise RuntimeError('injected')
    assert records(m)==[]
    with conn.transaction():
        ledger._append(proxy,raw,before['events'])
    assert records(m)==[before]
    sql=[x[0] for x in proxy.calls]
    assert sql.index('SELECT pg_advisory_xact_lock(?)')<sql.index('SHOW transaction_isolation')<next(i for i,x in enumerate(sql) if 'SUM(LENGTH(body))' in x)
    proxy.isolation='repeatable read'
    with pytest.raises(RuntimeError,match='read committed'):
        with conn.transaction():
            ledger._append(proxy,raw,before['events'])
    with monkeypatch.context() as p:
        p.setattr(m.db,'conn',proxy)
        assert records(m)==[before]
        p.setattr(ctrl,'is_authority',lambda m:False)
        assert ledger.view(m,'branch')['state']=='outside_controller_authority'


def test_snapshot_restore_historical_not_pairing_authority(tmp_path,monkeypatch):
    from test_site04_restore_fence import create_fixture, manager, snapshot, restore, PW
    from test_site_snmp_controller import assignment
    from netconfig.site_collectors import Sites
    on(monkeypatch);home=tmp_path/'home';m,s,cfg=create_fixture(home)
    try:
        m.inv.upsert(name='sw',snmp_ref='branch-snmp')
        m,s,cfg,j=configure((m,s,cfg),monkeypatch)
        emit(s,cfg,j['lldp'],adj_report('lldp',((1,1,'a'),(2,2,'b'))))
        emit(s,cfg,j['lldp'],adj_report('lldp',((1,1,'a'),),up=120),2)
        before=records(m);assert len(before)==1
    finally:
        m.close()
    snap=tmp_path/'snap';assert snapshot(home,snap)['verified']
    m=manager(home)
    try:
        assert records(m)==before
    finally:
        m.close()
    assert restore(home,snap)['collector_repair_required']
    m=manager(home)
    try:
        assert records(m)==before
        m.unlock_vault(PW)
        with pytest.raises(PermissionError):
            assignment(Sites(m),cfg)
    finally:
        m.close()


@pytest.mark.parametrize('case',['epoch','mode','stale'])
def test_three_receipt_chain_refused(setup,monkeypatch,case):
    on(monkeypatch);m,s,cfg,j=configure(setup,monkeypatch);t=time.time()
    emit(s,cfg,j['lldp'],adj_report('lldp',((1,1,'a'),(2,2,'b'))),ts=t)
    emit(s,cfg,j['lldp'],adj_report('lldp',((1,1,'a'),),up=120),2)
    r=adj_report('lldp',((1,1,'a'),(2,4,'b')),up=140)
    if case=='epoch':
        r[inv.components.adjacency.FIELD]['identity']['boots']=2
    elif case=='mode':
        # Fixture protocol field uses local port metadata in its proof.
        p=r[inv.components.adjacency.FIELD];p['ports'][1][1]=1
    elif case=='stale':
        monkeypatch.setattr(inv.time,'time',lambda:t+1000)
    emit(s,cfg,j['lldp'],r,3,t+2)
    assert all(e['authority']!='historical_reobservation_after_qualified_gap' for x in records(m) for e in x['events'])
