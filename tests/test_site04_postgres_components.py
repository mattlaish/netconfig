"""V9 source contracts and real SQLite transactions through a PG adapter substitute.
No native PostgreSQL SQL, locks, DDL, concurrency or HA is exercised here.
"""
import time
from types import SimpleNamespace
import pytest
from netconfig import site_contract as contract, site_roster as roster
from netconfig import site04_durable_inventory as inv, site04_durable_components as dc
from netconfig import site_snmp_controller as ctrl
from test_site04_postgres_inventory import PgAdapter, catalog
from test_site04_durable_components import configure, emit, adj_report, ent_report, view
from test_site_snmp_controller import setup, assignment


@pytest.mark.parametrize('category',sorted(dc.CATEGORIES))
@pytest.mark.parametrize('version',[contract.CONTRACT,contract.ROUTE_INVENTORY_CONTRACT,contract.PREVIOUS_CONTRACT,contract.LEGACY_CONTRACT])
def test_components_require_exact_v9_and_flags(monkeypatch,category,version):
    monkeypatch.setenv(dc.FLAG,'1')
    flags=(dc.entity.ENV,'NETCONFIG_SITE04_POSITIVE_VENDOR_IDENTITY') if category=='identity' else (dc.adjacency.ENV,'NETCONFIG_SITE04_POSITIVE_NETWORK_RESOURCES')
    for k in flags:
        monkeypatch.setenv(k,'1')
    tables=contract.GUARDED_TABLES if version==contract.CONTRACT else contract.INVENTORY_GUARDED_TABLES if version in (contract.COMPONENT_INVENTORY_CONTRACT,contract.ROUTE_INVENTORY_CONTRACT) else contract.PREVIOUS_GUARDED_TABLES
    monkeypatch.setattr(contract,'_guards',lambda c:catalog(version,tables))
    conn=SimpleNamespace(dialect='postgres')
    assert dc.enabled(conn,category)==(version==contract.CONTRACT)
    for k in (*flags,dc.FLAG):
        with monkeypatch.context() as m:
            m.delenv(k)
            assert not dc.enabled(conn,category)


@pytest.mark.parametrize('case',['success','no_approval','active_peer','live_peer','tampered','changed_after_lock','post_verify_failure'])
def test_v8_upgrade_preserves_inventory_table_and_existing_triggers(monkeypatch,case):
    calls=[]; upgraded=[False]; locked=[False]
    def execute(sql,params=()):
        calls.append(sql)
        if sql.startswith('SELECT node_id'):
            return SimpleNamespace(fetchall=lambda:[dict(node_id='old',state='ACTIVE' if case=='active_peer' else 'DRAINED')])
        if sql.startswith('SELECT pg_try'):
            return SimpleNamespace(fetchone=lambda:dict(locked=case!='live_peer'))
        if sql.startswith('LOCK TABLE'):
            locked[0]=True
        if sql.startswith('CREATE OR REPLACE FUNCTION'):
            upgraded[0]=True
    def guards(c):
        rows=catalog(contract.CONTRACT if upgraded[0] else contract.ROUTE_INVENTORY_CONTRACT,contract.GUARDED_TABLES if upgraded[0] else contract.INVENTORY_GUARDED_TABLES)
        if case=='tampered' or (case=='changed_after_lock' and locked[0]) or (case=='post_verify_failure' and upgraded[0]):
            rows[-1]['enabled']='D'
        return rows
    conn=SimpleNamespace(dialect='postgres',_transaction_depth=1,execute=execute)
    manager=SimpleNamespace(db=SimpleNamespace(conn=conn,_lock_key=lambda x:42),cluster_node_id='new')
    monkeypatch.setattr(contract,'_guards',guards)
    monkeypatch.setenv('NETCONFIG_SITE04_DB_FENCE_UPGRADE','0' if case=='no_approval' else '1')
    if case=='success':
        contract.upgrade_previous_fence(manager)
        assert contract.fence_ready(conn) and not contract.fence_ready(conn,contract.ROUTE_INVENTORY_CONTRACT)
        assert inv.TABLE in next(s for s in calls if s.startswith('LOCK TABLE'))
        assert calls.index(next(s for s in calls if s.startswith('LOCK TABLE')))<calls.index(next(s for s in calls if s.startswith('CREATE OR REPLACE FUNCTION')))
    else:
        with pytest.raises(RuntimeError):
            contract.upgrade_previous_fence(manager)
        assert upgraded[0]==(case=='post_verify_failure')
    assert not any(s.startswith(('CREATE TABLE','CREATE TRIGGER','DROP','DELETE','TRUNCATE','ALTER TABLE')) and contract.LEDGER_TABLE not in s for s in calls)


class ComponentAdapter(PgAdapter):
    def execute(self,sql,params=()):
        if sql.endswith(' FOR UPDATE'):
            sql=sql[:-11]
        return super().execute(sql,params)


def test_pg_component_only_assignment_and_revocation(setup,monkeypatch):
    m,s,cfg,jobs=configure(setup,monkeypatch,False)
    conn=m.db.conn; proxy=ComponentAdapter(conn,time.time()+1)
    monkeypatch.setenv(dc.FLAG,'1')
    monkeypatch.setattr(contract,'fence_ready',lambda c:True)
    monkeypatch.setattr(contract,'compatible',lambda m:True)
    monkeypatch.setattr(ctrl,'is_authority',lambda m:True)
    monkeypatch.setattr(ctrl,'feature_enabled',lambda *a:True)
    monkeypatch.setattr(s,'_ready',lambda:None)
    monkeypatch.setattr(s,'project',lambda *a:None)
    monkeypatch.setattr(m.db,'dialect','postgres')
    monkeypatch.setattr(m.db,'conn',proxy)
    monkeypatch.setattr(s,'conn',proxy)
    issued=assignment(s,cfg,allow_adjacency_lifecycle=True,allow_entity_lifecycle=True)
    assert 'routes' not in issued
    latest=roster.as_of(proxy,'branch',proxy.now)
    admitted=latest['component_admission']['sw']
    assert {e['target']:e['job_key'] for e in admitted}=={k:issued[k]['key'] for k in dc.CATEGORIES}
    assert {e['since'] for e in admitted}=={proxy.now}
    assert 'route_admission' not in latest
    proxy.now+=1
    assignment(s,cfg)
    assert roster.as_of(proxy,'branch',proxy.now)['component_admission']=={'sw':[]}
    proxy.now+=1
    assignment(s,cfg,allow_adjacency_lifecycle=True,allow_entity_lifecycle=True)
    assert {e['since'] for e in roster.as_of(proxy,'branch',proxy.now)['component_admission']['sw']}=={proxy.now}


@pytest.mark.parametrize('cat',sorted(dc.CATEGORIES))
def test_pg_component_archive_capture_view_and_database_ttl(setup,monkeypatch,cat):
    m,s,cfg,jobs=configure(setup,monkeypatch); t=time.time()
    emit(s,cfg,jobs[cat],ent_report() if cat=='identity' else adj_report(cat),ts=t)
    conn=m.db.conn; raw=dict(conn.execute('SELECT * FROM site_snmp_history').fetchone())
    with conn.transaction():
        conn.execute(f'DELETE FROM {inv.TABLE}')
    proxy=ComponentAdapter(conn,t+1)
    monkeypatch.setattr(contract,'fence_ready',lambda c:True)
    with conn.transaction():
        inv.record(proxy,raw,'identity_resource_only' if cat=='identity' else 'live')
    sql=[x[0] for x in proxy.calls]
    assert sql[0]=='SELECT pg_advisory_xact_lock(?)'
    assert proxy.calls[1][1]==(contract.SETTING,contract.CONTRACT)
    assert sql.index('SHOW transaction_isolation')<next(i for i,x in enumerate(sql) if f'FROM {inv.TABLE}' in x)
    before=dict(conn.execute(f'SELECT * FROM {inv.TABLE}').fetchone())
    assert inv._load(conn,'branch')[1][0]['category']==cat
    with conn.transaction():
        inv.prune(proxy,t+90*86400)
    assert dict(conn.execute(f'SELECT * FROM {inv.TABLE}').fetchone())==before
    monkeypatch.setattr(contract,'compatible',lambda m:True)
    monkeypatch.setattr(ctrl,'is_authority',lambda m:True)
    monkeypatch.setattr(ctrl,'feature_enabled',lambda *a:True)
    with monkeypatch.context() as p:
        p.setattr(m.db,'conn',proxy)
        data=view(m); assert data['state']=='retained_evidence_only' and data['count']>0
        assert all(r['observed_at']==t and r['age_seconds']==1 for r in data['scopes'][0]['resources'])
        p.setattr(ctrl,'is_authority',lambda m:False)
        assert view(m)['state']=='outside_controller_authority'
    proxy.now=t+31*86400
    with pytest.raises(RuntimeError,match='rollback'):
        with conn.transaction():
            inv.prune(proxy,t); raise RuntimeError('rollback')
    assert dict(conn.execute(f'SELECT * FROM {inv.TABLE}').fetchone())==before
    with conn.transaction():
        inv.prune(proxy,t)
    assert conn.execute(f'SELECT * FROM {inv.TABLE}').fetchone() is None


@pytest.mark.parametrize('iso',['repeatable read','serializable','read uncommitted'])
def test_component_admission_refuses_stale_snapshot(setup,monkeypatch,iso):
    m,s,cfg,jobs=configure(setup,monkeypatch);conn=m.db.conn
    proxy=ComponentAdapter(conn,time.time()+1,iso)
    monkeypatch.setattr(contract,'fence_ready',lambda c:True)
    with pytest.raises(RuntimeError,match='read committed'):
        with conn.transaction():
            roster.record_route_admission(proxy,'branch',[],update_routes=False)
    assert not any('FROM site_roster_checkpoints' in sql for sql,_ in proxy.calls)


def test_old_v8_guard_refuses_component_record_even_with_flags(setup,monkeypatch):
    m,s,cfg,jobs=configure(setup,monkeypatch);emit(s,cfg,jobs['lldp'],adj_report('lldp'))
    conn=m.db.conn; before=dict(conn.execute(f'SELECT * FROM {inv.TABLE}').fetchone())
    raw=dict(conn.execute('SELECT * FROM site_snmp_history').fetchone())
    proxy=ComponentAdapter(conn,time.time())
    monkeypatch.setattr(contract,'_guards',lambda c:catalog(contract.ROUTE_INVENTORY_CONTRACT,contract.INVENTORY_GUARDED_TABLES))
    with pytest.raises(RuntimeError,match='exact V10 guard'):
        with conn.transaction():
            inv.record(proxy,raw,'live')
    assert dict(conn.execute(f'SELECT * FROM {inv.TABLE}').fetchone())==before


def test_pg_shared_checkpoint_capacity_and_atomic_rollback(setup,monkeypatch):
    from test_site04_route_projection import configure as route_config, positive
    from test_site04_route_history import V4,proof
    m,s,cfg,jobs=configure(setup,monkeypatch)
    monkeypatch.setenv(inv.FLAG,'1')
    m,s,cfg,_=route_config((m,s,cfg),monkeypatch)
    jobs=assignment(s,cfg,allow_routes=True,allow_positive_routes=True,allow_adjacency_lifecycle=True,allow_entity_lifecycle=True)
    emit(s,cfg,jobs['routes'],positive(proof([V4]))[0],1)
    emit(s,cfg,jobs['lldp'],adj_report('lldp'),2)
    conn=m.db.conn
    raws={r['category']:dict(r) for r in conn.execute('SELECT * FROM site_snmp_history').fetchall()}
    with conn.transaction():
        conn.execute(f'DELETE FROM {inv.TABLE}')
    proxy=ComponentAdapter(conn,time.time()+1)
    monkeypatch.setattr(contract,'fence_ready',lambda c:True)
    with conn.transaction():
        inv.record(proxy,raws['routes'],'history')
    before=dict(conn.execute(f'SELECT * FROM {inv.TABLE}').fetchone())
    with pytest.raises(RuntimeError,match='injected'):
        with conn.transaction():
            inv.record(proxy,raws['lldp'],'live')
            assert {s['category'] for s in inv._load(conn,'branch')[1]}=={'routes','lldp'}
            raise RuntimeError('injected')
    assert dict(conn.execute(f'SELECT * FROM {inv.TABLE}').fetchone())==before
    monkeypatch.setattr(inv,'MAX_RESOURCES',1)
    with conn.transaction():
        inv.record(proxy,raws['lldp'],'live')
    after=dict(conn.execute(f'SELECT * FROM {inv.TABLE}').fetchone())
    assert after['state']=='capacity_exceeded' and after['body']==before['body'] and after['digest']==before['digest']


def test_pg_disabled_component_receipt_retires_old_scope_without_refresh(setup,monkeypatch):
    m,s,cfg,jobs=configure(setup,monkeypatch);emit(s,cfg,jobs['lldp'],adj_report('lldp'))
    conn=m.db.conn; raw=dict(conn.execute('SELECT * FROM site_snmp_history').fetchone())
    proxy=ComponentAdapter(conn,time.time()+1)
    monkeypatch.setattr(contract,'fence_ready',lambda c:True)
    monkeypatch.delenv(dc.FLAG)
    with conn.transaction():
        inv.record(proxy,raw,'live')
    scopes=inv._load(conn,'branch')[1]
    assert scopes[0]['boundary']=='retired_or_disabled' and scopes[0]['resources']==[]
    assert not dc.enabled(proxy,'lldp')
