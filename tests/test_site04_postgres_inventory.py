"""V8 source/SQL contract and SQLite-backed adapter tests, NOT native PostgreSQL."""
import time
from types import SimpleNamespace

import pytest
from netconfig import site04_durable_inventory as inv, site_contract as contract
from netconfig import site_snmp_controller as controller
from test_site04_durable_inventory import start
from test_site_snmp_controller import setup, send, samples
from test_site04_route_history import V4, proof
from test_site04_route_projection import positive


def catalog(version, tables):
    return [dict(table_name=t, enabled='A', kind=62, function_name=contract.FUNCTION,
                 function_schema='nc', table_schema='nc', body=contract.function_body(version))
            for t in tables]


@pytest.mark.parametrize('previous',[contract.PREVIOUS_CONTRACT, contract.LEGACY_CONTRACT])
def test_exact_previous_contract_upgrade_adds_inventory_guard(monkeypatch, previous):
    calls=[]
    current=[False]
    def execute(sql, params=()):
        calls.append(sql)
        if sql.startswith('SELECT node_id'):
            return SimpleNamespace(fetchall=lambda:[])
        if sql.startswith('CREATE OR REPLACE FUNCTION'):
            current[0]=True
    conn=SimpleNamespace(dialect='postgres',_transaction_depth=1,execute=execute)
    manager=SimpleNamespace(db=SimpleNamespace(conn=conn),cluster_node_id='new')
    monkeypatch.setattr(contract,'_guards',lambda c:catalog(contract.CONTRACT,contract.GUARDED_TABLES)
                        if current[0] else catalog(previous,contract.PREVIOUS_GUARDED_TABLES))
    monkeypatch.setenv('NETCONFIG_SITE04_DB_FENCE_UPGRADE','1')
    assert contract.fence_ready(conn,previous) and not contract.fence_ready(conn)
    contract.upgrade_previous_fence(manager)
    assert contract.fence_ready(conn) and not contract.fence_ready(conn,previous)
    lock=next(i for i,s in enumerate(calls) if s.startswith('LOCK TABLE'))
    create=next(i for i,s in enumerate(calls) if s.startswith('CREATE TABLE'))
    function=next(i for i,s in enumerate(calls) if s.startswith('CREATE OR REPLACE FUNCTION'))
    trigger=next(i for i,s in enumerate(calls) if s.startswith('CREATE TRIGGER'))
    always=next(i for i,s in enumerate(calls) if 'ENABLE ALWAYS TRIGGER' in s)
    assert lock < create < function < trigger < always
    assert inv.TABLE not in calls[lock] and inv.TABLE in calls[create]
    assert 'IF NOT EXISTS' not in calls[create]
    assert inv.TABLE in calls[trigger] and 'INSERT OR UPDATE OR DELETE OR TRUNCATE' in calls[trigger]
    assert inv.TABLE in calls[always]
    assert 'DROP' not in '\n'.join(calls) and 'DISABLE TRIGGER' not in '\n'.join(calls)


@pytest.mark.parametrize('fault',['missing','disabled','wrong_function','v7_body','foreign_schema','extra'])
def test_inventory_guard_catalog_exactness(monkeypatch,fault):
    rows=catalog(contract.CONTRACT,contract.GUARDED_TABLES)
    row=next(r for r in rows if r['table_name']==inv.TABLE)
    if fault=='missing':
        rows.remove(row)
    elif fault=='disabled':
        row['enabled']='D'
    elif fault=='wrong_function':
        row['function_name']='other'
    elif fault=='v7_body':
        row['body']=contract.function_body(contract.PREVIOUS_CONTRACT)
    elif fault=='foreign_schema':
        row['function_schema']='foreign'
    elif fault=='extra':
        rows.append(dict(row,table_name='extra'))
    monkeypatch.setattr(contract,'_guards',lambda conn:rows)
    conn=SimpleNamespace(dialect='postgres')
    assert not contract.fence_ready(conn)
    monkeypatch.setenv(inv.FLAG,'1');monkeypatch.setenv('NETCONFIG_SITE04_POSITIVE_ROUTE_RESOURCES','1')
    assert not inv.enabled(conn)


@pytest.mark.parametrize('flags',[(False,False),(False,True),(True,False),(True,True)])
def test_pg_flags_and_exact_guard(monkeypatch,flags):
    conn=SimpleNamespace(dialect='postgres')
    for name,flag in zip((inv.FLAG,'NETCONFIG_SITE04_POSITIVE_ROUTE_RESOURCES'),flags, strict=False):
        monkeypatch.setenv(name,'1' if flag else '0')
    monkeypatch.setattr(contract,'_guards',lambda conn:catalog(contract.CONTRACT,contract.GUARDED_TABLES))
    assert inv.enabled(conn)==all(flags)
    monkeypatch.setattr(contract,'_guards',lambda conn:catalog(contract.PREVIOUS_CONTRACT,contract.PREVIOUS_GUARDED_TABLES))
    assert not inv.enabled(conn)


class PgAdapter:
    """Real SQLite storage, only PG lock/catalog/clock/isolation are substitutes."""
    dialect='postgres'
    def __init__(self,conn,now,isolation='read committed'):
        self.conn=conn; self.now=now; self.isolation=isolation; self.calls=[]
        self.lock=conn.lock
    @property
    def _transaction_depth(self):
        return self.conn._transaction_depth
    def transaction(self):
        return self.conn.transaction()
    def execute(self,sql,params=()):
        self.calls.append((sql,params))
        if sql.startswith(('SELECT pg_advisory_xact_lock','SELECT set_config','SET TRANSACTION ISOLATION LEVEL')):
            return None
        if sql.startswith('SELECT EXTRACT(EPOCH FROM clock_timestamp())'):
            return SimpleNamespace(fetchone=lambda:dict(now=self.now))
        if sql=='SHOW transaction_isolation':
            return SimpleNamespace(fetchone=lambda:dict(transaction_isolation=self.isolation))
        if sql.startswith('SELECT to_regclass'):
            return SimpleNamespace(fetchone=lambda:dict(present=params[0] if controller.table_present(self.conn,params[0]) else None))
        return self.conn.execute(sql,params)


def test_pg_capture_fence_precedes_capacity_and_body_reads(setup,monkeypatch):
    m,s,cfg,j=start(setup,monkeypatch)
    t=time.time();send(s,cfg,samples(j,positive(proof([V4])),t))
    conn=m.db.conn
    raw=dict(conn.execute('SELECT * FROM site_snmp_history').fetchone())
    with conn.transaction():
        conn.execute(f'DELETE FROM {inv.TABLE}')
    proxy=PgAdapter(conn,t+1)
    monkeypatch.setattr(contract,'fence_ready',lambda c:True)
    with conn.transaction():
        inv.record(proxy,raw,'history')
    row,scopes=inv._load(conn,'branch')
    assert row['state']=='available' and scopes[0]['resources'][0]['observed_at']==t
    sql=[x[0] for x in proxy.calls]
    assert sql[0]=='SELECT pg_advisory_xact_lock(?)'
    assert proxy.calls[1][1]==(contract.SETTING,contract.CONTRACT)
    assert sql.index('SHOW transaction_isolation')<next(i for i,x in enumerate(sql) if f'FROM {inv.TABLE}' in x)
    assert any('clock_timestamp()' in x for x in sql)
    assert any(f'INSERT INTO {inv.TABLE}' in x for x in sql)


@pytest.mark.parametrize('isolation',['repeatable read','serializable','read uncommitted'])
def test_pg_stale_snapshot_mutation_refused(setup,monkeypatch,isolation):
    m,s,cfg,j=start(setup,monkeypatch);t=time.time()
    send(s,cfg,samples(j,positive(proof([V4])),t))
    conn=m.db.conn; before=dict(conn.execute(f'SELECT * FROM {inv.TABLE}').fetchone())
    proxy=PgAdapter(conn,t+31*86400,isolation)
    monkeypatch.setattr(contract,'fence_ready',lambda c:True)
    with pytest.raises(RuntimeError,match='read committed'):
        with conn.transaction():
            inv.prune(proxy,0)
    assert dict(conn.execute(f'SELECT * FROM {inv.TABLE}').fetchone())==before
    assert not any(inv.TABLE in sql for sql,_ in proxy.calls)


def test_pg_transaction_required_and_unguarded_existing_table_refused(setup,monkeypatch):
    m,s,cfg,j=start(setup,monkeypatch);t=time.time();send(s,cfg,samples(j,positive(proof([V4])),t))
    conn=m.db.conn; before=dict(conn.execute(f'SELECT * FROM {inv.TABLE}').fetchone());proxy=PgAdapter(conn,t)
    monkeypatch.setattr(contract,'fence_ready',lambda c:False)
    with pytest.raises(RuntimeError,match='owning transaction'):
        inv.prune(proxy,0)
    assert proxy.calls==[]
    with pytest.raises(RuntimeError,match='lacks exact V10 guard'):
        with conn.transaction():
            inv.prune(proxy,0)
    assert dict(conn.execute(f'SELECT * FROM {inv.TABLE}').fetchone())==before
    assert not any(sql.startswith(('DELETE','UPDATE','INSERT')) for sql,_ in proxy.calls)


def test_pg_retention_uses_database_clock_and_rollback(setup,monkeypatch):
    m,s,cfg,j=start(setup,monkeypatch);t=time.time();send(s,cfg,samples(j,positive(proof([V4])),t))
    conn=m.db.conn; before=dict(conn.execute(f'SELECT * FROM {inv.TABLE}').fetchone());proxy=PgAdapter(conn,t+1)
    monkeypatch.setattr(contract,'fence_ready',lambda c:True)
    with conn.transaction():
        inv.prune(proxy,t+90*86400)
    assert dict(conn.execute(f'SELECT * FROM {inv.TABLE}').fetchone())==before
    proxy.now=t+31*86400
    with pytest.raises(RuntimeError,match='fixture rollback'):
        with conn.transaction():
            inv.prune(proxy,t)
            assert conn.execute(f'SELECT * FROM {inv.TABLE}').fetchone() is None
            raise RuntimeError('fixture rollback')
    assert dict(conn.execute(f'SELECT * FROM {inv.TABLE}').fetchone())==before
    with conn.transaction():
        inv.prune(proxy,t)
    assert conn.execute(f'SELECT * FROM {inv.TABLE}').fetchone() is None


@pytest.mark.parametrize('compatible,primary,expected',[(False,True,'outside_controller_authority'),(True,False,'outside_controller_authority'),(True,True,'retained_evidence_only')])
def test_pg_view_requires_compatible_primary_and_db_clock(setup,monkeypatch,compatible,primary,expected):
    m,s,cfg,j=start(setup,monkeypatch);t=time.time();send(s,cfg,samples(j,positive(proof([V4])),t))
    conn=m.db.conn;proxy=PgAdapter(conn,t+1)
    monkeypatch.setattr(contract,'fence_ready',lambda c:True)
    monkeypatch.setattr(contract,'compatible',lambda m:compatible)
    monkeypatch.setattr(controller,'is_authority',lambda m:primary)
    monkeypatch.setattr(controller,'feature_enabled',lambda *a:True)
    with monkeypatch.context() as p:
        p.setattr(m.db,'conn',proxy)
        data=inv.view(m,'branch')
        assert data['state']==expected
        if compatible and primary:
            assert data['scopes'][0]['resources'][0]['age_seconds']==1
            proxy.now=t+31*86400
            assert inv.view(m,'branch')['state']=='retention_expired'
        else:
            assert not data['scopes']
            assert not any(inv.TABLE in sql for sql,_ in proxy.calls)


def test_startup_refused_upgrade_rolls_back_node_registration_and_closes_db(tmp_path,monkeypatch):
    """Exercise Manager startup using real SQLite transaction as a PG adapter substitute."""
    from netconfig.db import Database
    from netconfig.manager import Manager
    db=Database(str(tmp_path/'fixture.sqlite'))
    conn=db.conn
    db.register_cluster_node('node','old-host',1,10,instance_id='old-instance')
    old=dict(conn.execute('SELECT * FROM cluster_nodes WHERE node_id=?',('node',)).fetchone())
    proxy=PgAdapter(conn,time.time());proxy.commit=conn.commit
    closed=[]
    def refuse(manager):
        assert manager.db.conn._transaction_depth==1
        assert manager.db.conn.execute('SELECT instance_id FROM cluster_nodes WHERE node_id=?',('node',)).fetchone()['instance_id']!='old-instance'
        raise RuntimeError('fixture guard upgrade refusal')
    try:
        monkeypatch.setenv('NETCONFIG_NODE_ID','node')
        monkeypatch.setattr(db,'conn',proxy);monkeypatch.setattr(db,'dialect','postgres')
        monkeypatch.setattr(db,'try_advisory_lock',lambda key:True,raising=False)
        monkeypatch.setattr(db,'close',lambda:closed.append(True))
        monkeypatch.setattr('netconfig.postgres_core.build_core_database',lambda *a,**kw:db)
        monkeypatch.setattr(contract,'register',refuse)
        with pytest.raises(RuntimeError,match='fixture guard upgrade refusal'):
            Manager(str(tmp_path/'home'))
        assert closed==[True]
        assert dict(conn.execute('SELECT * FROM cluster_nodes WHERE node_id=?',('node',)).fetchone())==old
    finally:
        conn.close()
