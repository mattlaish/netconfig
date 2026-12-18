"""Persistent administrative roster, atomic read scope and cooperative version admission."""
import json
import time
import pytest
from netconfig import site_roster as roster, historical_topology as history, site_contract as contract, site_snmp_controller as site
from netconfig.topology_snapshot import snapshot
from test_site_snmp_controller import setup, assignment
from test_historical_topology import archive, identity, lldp
from test_site_collectors import console, setup as console_setup
from urllib.parse import urlencode


def latest(m):
    return roster.as_of(m.db.conn,'branch',time.time())


def test_roster_create_rename_disable_delete_recreate_and_history(setup):
    m,s,cfg=setup
    initial=latest(m); member=initial['members'][0]; assert member['name']=='sw'
    assert roster.as_of(m.db.conn,'branch',initial['recorded_at']-1)['state']=='missing'
    assert 'fixture-community' not in json.dumps(initial) and 'snmp_ref' not in json.dumps(initial)
    m.inv.rename('sw','renamed'); rename=latest(m)
    assert rename['reason']=='rename' and rename['members'][0]['managed_id']==member['managed_id']
    assert rename['members'][0]['name']=='renamed'
    m.inv.update_operator_fields('renamed',enabled=False); disabled=latest(m)
    assert not disabled['members'][0]['enabled']
    m.inv.delete('renamed'); removed=latest(m)
    assert removed['reason']=='delete' and removed['members']==[]
    m.inv.upsert(name='renamed',host='192.0.2.1',snmp_version='v2c',snmp_ref='branch-snmp')
    assert not roster.owner(m.db.conn,'renamed')
    s.configure('branch','Branch',['renamed'],'tester'); recreated=latest(m)
    assert recreated['members'][0]['managed_id']!=member['managed_id']
    assert roster.as_of(m.db.conn,'branch',initial['recorded_at'])==initial
    assert roster.as_of(m.db.conn,'branch',rename['recorded_at'])==rename
    assert roster.as_of(m.db.conn,'branch',disabled['recorded_at'])==disabled


def test_roster_checkpoint_rollback_and_noop(setup,monkeypatch):
    m,s,cfg=setup; first=latest(m)
    m.inv.upsert(name='sw',notes='unrelated')
    assert latest(m)==first
    capture=roster.capture
    def fail(*args):
        capture(*args)
        raise RuntimeError('injected roster failure')
    monkeypatch.setattr(roster,'capture',fail)
    with pytest.raises(RuntimeError,match='injected'):
        m.inv.upsert(name='sw',host='192.0.2.7')
    assert latest(m)==first and m.inv.get('sw')['host']=='192.0.2.1'
    with pytest.raises(RuntimeError,match='injected'):
        s.release('branch','tester')
    assert roster.owner(m.db.conn,'sw')=='branch' and latest(m)==first


def test_roster_generation_release_and_bound(setup,monkeypatch):
    m,s,cfg=setup; first=latest(m)
    monkeypatch.setattr(roster,'MAX_CHECKPOINTS',2)
    s.set_enabled('branch',False,'tester'); assert not latest(m)['enabled']
    s.set_enabled('branch',True,'tester'); assert latest(m)['enabled']
    assert roster.as_of(m.db.conn,'branch',first['recorded_at'])['state']=='missing'
    s.release('branch','tester'); assert latest(m)['members']==[]
    assert not latest(m)['enabled'] and latest(m)['reason']=='release'


def test_historical_graph_does_not_join_old_name_to_recreated_roster(setup):
    m,s,cfg=setup
    # Observe after the original administrative checkpoint, then rotate.
    t=time.time();archive(m,cfg,1,'sw','identity',t,identity('02:00:00:00:00:01','sw'))
    m.inv.delete('sw');m.inv.upsert(name='sw',host='192.0.2.1',snmp_version='v2c',snmp_ref='branch-snmp')
    s.configure('branch','Branch',['sw'],'tester')
    g=history.graph(m,'branch',time.time())
    assert g['roster']['members'][0]['name']=='sw'
    assert g['nodes'][0]['observations']['identity']['state']=='outside_roster_epoch'
    assert not g['edges'] and not g['nodes'][0]['identity']


def test_historical_roster_http(console):
    _,cfg=console_setup(console);m=console.m;m.settings['optional_site_snmp']=True
    path='/site-snmp-history?'+urlencode(dict(site='branch',view='graph',as_of=time.time()))
    code,headers,body=console.request('GET',path,token=console.session())
    assert code==200 and 'Historical administrative roster' in body and 'Managed ID' in body
    assert 'fixture-community' not in body
    assert console.request('GET',path,token=console.session('viewer'))[0]==403


def test_roster_read_snapshot_owns_one_transaction_and_rolls_back(setup,monkeypatch):
    m,s,cfg=setup;conn=m.db.conn
    original=conn.execute; seen=[]
    def checked(sql,args=()):
        if 'site_roster_checkpoints' in sql or 'WITH eligible' in sql:
            seen.append(conn._transaction_depth)
        return original(sql,args)
    monkeypatch.setattr(conn,'execute',checked)
    history.graph(m,'branch',time.time())
    assert seen and set(seen)=={1} and not conn._transaction_depth
    with snapshot(conn):
        m.combined_topology_graph()
        assert conn._transaction_depth==1
    assert not conn._transaction_depth


def test_postgres_snapshot_sets_read_only_before_query():
    from test_r62_postgres_hardening import Raw
    from netconfig.postgres_core import PostgresConn
    raw=Raw();conn=PostgresConn(raw)
    with snapshot(conn):
        conn.execute('SELECT 1')
        with snapshot(conn):
            conn.execute('SELECT 2')
    assert [x[0] for x in raw.calls]==['SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY','SELECT 1','SELECT 2']


def test_contract_missing_stale_and_wrong_instance_block_authority(setup):
    m,s,cfg=setup; conn=m.db.conn
    contract.register(m)
    assert contract.compatible(m)
    m.db.register_cluster_node('peer','peer',1,time.time()-1000,instance_id='legacy')
    assert not contract.compatible(m)
    conn.execute('INSERT INTO site_controller_contracts VALUES(?,?,?)',('peer','legacy','old-contract'));conn.commit()
    assert not contract.compatible(m)
    conn.execute('UPDATE site_controller_contracts SET contract=? WHERE node_id=?',(contract.CONTRACT,'peer'));conn.commit()
    assert contract.compatible(m)
    m.db.register_cluster_node('peer','peer',1,time.time(),instance_id='restarted')
    assert not contract.compatible(m)
    m.db.dialect='postgres'
    try:
        with pytest.raises(site.SiteSNMPUnavailable,match='contract mismatch'):
            site.require_authority(m)
    finally:
        m.db.dialect='sqlite'


def test_reenabled_roster_fences_old_jobs_and_current_projection(setup):
    from test_site_snmp_controller import send,samples,result,facts
    m,s,cfg=setup; old=assignment(s,cfg)['system']; t=time.time()-2
    send(s,cfg,samples(old,result('system',facts()),t))
    assert site.system_state(m,'sw')=='up'
    m.inv.update_operator_fields('sw',enabled=False)
    m.inv.update_operator_fields('sw',enabled=True)
    assert site.system_state(m,'sw')=='unknown'
    new=assignment(s,cfg)['system']; assert new['key']!=old['key']
    send(s,cfg,samples(old,result('system',facts()),t+0.1,2))
    assert site.system_state(m,'sw')=='unknown'
    send(s,cfg,samples(new,result('system',facts()),time.time(),3))
    assert site.system_state(m,'sw')=='up'


def test_old_projection_schema_additive_upgrade_preserves_raw_marker(setup):
    m,s,cfg=setup;conn=m.db.conn
    with site.write_transaction(conn):
        conn.execute('DROP TABLE site_snmp_projection')
        conn.execute('CREATE TABLE site_snmp_projection (device TEXT NOT NULL,category TEXT NOT NULL,epoch TEXT NOT NULL,job_key TEXT NOT NULL,observed_at DOUBLE PRECISION NOT NULL,PRIMARY KEY(device,category))')
        conn.execute('INSERT INTO site_snmp_projection VALUES(?,?,?,?,?)',('sw','system','old','a'*64,100.0))
        site.ensure_schema(conn)
    assert site.marker(m,'sw','system')==dict(device='sw',category='system',epoch='old',job_key='a'*64,observed_at=100.0,managed_id='',member_since=0.0)


def test_guard_catalog_requires_every_exact_enabled_statement_trigger(monkeypatch):
    from types import SimpleNamespace
    conn=SimpleNamespace(dialect='postgres')
    rows=[dict(table_name=t,enabled='A',kind=62,function_name=contract.FUNCTION,body=contract.function_body(),function_schema='nc',table_schema='nc') for t in contract.GUARDED_TABLES]
    monkeypatch.setattr(contract,'_guards',lambda conn:rows)
    assert contract.fence_ready(conn)
    rows[0]['enabled']='D';assert not contract.fence_ready(conn)
    rows[0]['enabled']='A';rows[0]['body']+=' -- changed';assert not contract.fence_ready(conn)
    rows[0]['body']=contract.function_body();rows.pop();assert not contract.fence_ready(conn)


def test_guard_installation_sql_and_refuse_partial_guard(monkeypatch):
    from types import SimpleNamespace
    from test_r62_postgres_hardening import Raw
    from netconfig.postgres_core import PostgresConn
    raw=Raw();conn=PostgresConn(raw)
    m=SimpleNamespace(db=SimpleNamespace(conn=conn))
    monkeypatch.setattr(contract,'compatible',lambda manager:True)
    monkeypatch.setattr(contract,'_guards',lambda conn:[])
    original=conn.execute
    def execute(sql,args=()):
        if sql.startswith('SELECT 1 FROM pg_catalog.pg_proc'):
            return SimpleNamespace(fetchone=lambda:None)
        return original(sql,args)
    monkeypatch.setattr(conn,'execute',execute)
    checks=iter([False,True]);monkeypatch.setattr(contract,'fence_ready',lambda conn:next(checks))
    with conn.transaction():
        contract.install_fence(m)
    sqls=[x[0] for x in raw.calls]
    assert sum(s.startswith('CREATE TRIGGER') for s in sqls)==len(contract.GUARDED_TABLES)
    assert sum('ENABLE ALWAYS TRIGGER' in s for s in sqls)==len(contract.GUARDED_TABLES)
    assert any('current_setting' in s and '55000' in s for s in sqls if s.startswith('CREATE FUNCTION'))
    monkeypatch.setattr(contract,'fence_ready',lambda conn:False)
    monkeypatch.setattr(contract,'_guards',lambda conn:[{}])
    with pytest.raises(RuntimeError,match='explicit repair'):
        with conn.transaction():
            contract.install_fence(m)


def test_sqlite_snapshot_is_read_only_and_wal_writer_does_not_change_view(setup):
    import sqlite3
    m,s,cfg=setup;conn=m.db.conn
    # Use a disposable second WAL connection to prove actual snapshot semantics.
    other=sqlite3.connect(m.db.path,timeout=1)
    try:
        with snapshot(conn):
            assert m.inv.get('sw')['notes']==''
            other.execute("UPDATE devices SET notes='second writer' WHERE name='sw'")
            other.commit()
            assert m.inv.get('sw')['notes']==''
            with pytest.raises(sqlite3.OperationalError,match='readonly'):
                conn.execute("UPDATE devices SET notes='forbidden' WHERE name='sw'")
        assert m.inv.get('sw')['notes']=='second writer'
        m.inv.upsert(name='sw',notes='normal write after snapshot')
        assert m.inv.get('sw')['notes']=='normal write after snapshot'
    finally:
        other.close()
