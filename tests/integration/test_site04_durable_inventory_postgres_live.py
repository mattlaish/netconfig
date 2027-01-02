"""Opt-in native V10 acceptance (includes V6/V7/V8/V9 migration cases). Each test uses a disposable PostgreSQL schema.

No test contacts physical network equipment. Do not point this suite at a
production database. Full DB backup/restore, native HA and scale remain separate.
"""
import concurrent.futures
import os
import threading
import time

import pytest
from test_postgres_core_live import isolated_schema, _db_in_schema  # noqa: F401
from netconfig import site04_durable_inventory as inv, site_contract as contract
from netconfig import site_snmp_controller as controller, site_route_evidence as route
from netconfig import optional_features, site_snmp, restore_fence
from netconfig.manager import Manager
from netconfig.site_collectors import Sites
from netconfig.postgres_core import PostgresConn

pytestmark=pytest.mark.skipif(os.environ.get('NETCONFIG_SITE04_DURABLE_INVENTORY_LIVE_POSTGRES')!='1',
    reason='explicit disposable PostgreSQL V10 qualification required')


V4='1.4.192.0.2.0.24.2.0.0.1.4.192.0.2.1'
V6='2.16.32.1.13.184.0.0.0.0.0.0.0.0.0.0.0.0.64.2.0.0.0.0'


def raw_connection(isolated_schema):
    import psycopg
    from psycopg.rows import dict_row
    params,schema=isolated_schema
    return PostgresConn(psycopg.connect(**params,options=f'-c search_path={schema} -c statement_timeout=10000',
                                        autocommit=True,row_factory=dict_row))


@pytest.fixture
def primary(isolated_schema,tmp_path,monkeypatch):
    params,schema=isolated_schema
    monkeypatch.setattr('netconfig.postgres_core.build_core_database',lambda *a,**kw:_db_in_schema(params,schema))
    monkeypatch.setenv('NETCONFIG_NODE_ID','v8-primary')
    monkeypatch.setenv('NETCONFIG_SITE04_DB_FENCE','1')
    monkeypatch.delenv('NETCONFIG_SITE04_DB_FENCE_UPGRADE',raising=False)
    monkeypatch.setenv('NETCONFIG_SITE04_POSITIVE_ROUTE_RESOURCES','1')
    monkeypatch.setenv(inv.FLAG,'1')
    monkeypatch.delenv('NETCONFIG_SITE04_ROUTE_METRIC_RESOURCES',raising=False)
    m=Manager(str(tmp_path/'primary'))
    try:
        m.settings.update(optional_site_collectors=True,optional_site_snmp=True,snmp_poll_interval=60)
        optional_features.publish(m,m.settings)
        m.vault.create('fixture-only-password',iters=1000)
        m.unlock_vault('fixture-only-password')
        m.vault.set_secret('test-snmp',community='fixture-community')
        m.inv.upsert(name='sw',host='192.0.2.1',platform='generic',port=22,device_type='network',enabled=True,
                     snmp_version='v2c',snmp_ref='test-snmp',secret_ref='',enable_ref='',tags=[],notes='')
        service=Sites(m); cfg=service.configure('branch','Branch',['sw'],'fixture')
        cfg['instance']='b'*32
        assert contract.fence_ready(m.db.conn)
        yield m,service,cfg
    finally:
        m.close()


def assignment(service,cfg):
    return next(j for j in service.assignment(cfg['site'],cfg['token'],cfg['instance'],
                       allow_routes=True,allow_positive_routes=True)['jobs'] if j['target']=='routes')


def positive(indexes,uptime=100):
    evidence=dict(context=route.CONTEXT,count_before=len(indexes),count_after=len(indexes),
                  uptime_before=uptime,uptime_after=uptime+1,projection='positive_resources_v1',
                  rows=[dict(index=i,**route.parse_index(i),ifindex=1,type=4 if i==V4 else 3,protocol=2,status=1) for i in indexes])
    return [dict(kind='snmp',target='routes',status='observed',value=None,detail='',evidence=evidence,positive_only=True)]


def send(service,cfg,j,rows,ts,seq):
    payload=dict(generation=cfg['generation'],samples=[dict(seq=seq+i,key=j['key'],observed_at=ts,rows=part)
                                                        for i,part in enumerate(controller.chunks(rows))])
    return service.ingest(cfg['site'],cfg['token'],cfg['instance'],payload)


def count(conn,table):
    return conn.execute('SELECT COUNT(*) AS n FROM '+table).fetchone()['n']


def test_native_capture_archive_eviction_atomic_retry_and_server_clock(primary,monkeypatch):
    m,service,cfg=primary; conn=m.db.conn; j=assignment(service,cfg)
    monkeypatch.setattr(controller,'ARCHIVE_ROWS',1)
    t=inv._now(conn)
    assert send(service,cfg,j,positive([V4,V6]),t,1)=={'ack':1}
    before=dict(conn.execute(f'SELECT * FROM {inv.TABLE}').fetchone())
    assert count(conn,'site_snmp_history')==1
    finish=controller._finish
    def fail(*a,**kw):
        finish(*a,**kw)
        raise RuntimeError('fixture projection rollback')
    monkeypatch.setattr(controller,'_finish',fail)
    t2=inv._now(conn)
    with pytest.raises(RuntimeError,match='fixture projection rollback'):
        send(service,cfg,j,positive([V4],102),t2,2)
    assert count(conn,'site_snmp_pending')==1
    assert count(conn,'site_snmp_history')==1
    assert dict(conn.execute(f'SELECT * FROM {inv.TABLE}').fetchone())==before
    monkeypatch.setattr(controller,'_finish',finish)
    assert send(service,cfg,j,positive([V4],102),t2,2)=={'ack':2}
    assert count(conn,'site_snmp_history')==1
    data=inv.view(m,'branch')
    assert data['state']=='retained_evidence_only'
    resources={r['index']:r for s in data['scopes'] for r in s['resources']}
    assert resources[V6]['observed_at']==t and resources[V4]['observed_at']==t2
    assert resources[V6]['resource_state']=='retained_unknown'
    assert count(conn,'site_snmp_projection')==0
    # The caller's clock can be deliberately wrong; the durable TTL uses DB time.
    controller.prune_history(m,t+90*86400)
    assert count(conn,'site_snmp_history')==0 and inv.view(m,'branch')['count']==2
    # Deliberately age only this disposable fixture to verify actual SQL expiry.
    with controller.write_transaction(conn):
        conn.execute(f'UPDATE {inv.TABLE} SET updated_at=? WHERE site=?',(t-31*86400,'branch'))
    assert inv.view(m,'branch')['state']=='retention_expired'
    controller.prune_history(m,t)
    assert count(conn,inv.TABLE)==0


def test_native_guard_refuses_v7_unset_and_tampered_guard(primary,isolated_schema):
    m,_,_=primary; conn=m.db.conn; other=raw_connection(isolated_schema)
    try:
        statements=(f"INSERT INTO {inv.TABLE} VALUES('unauthorized',0,'available','[]','digest')",
                    f"UPDATE {inv.TABLE} SET updated_at=0",f"DELETE FROM {inv.TABLE}",f"TRUNCATE TABLE {inv.TABLE}",
                    "UPDATE site_collectors SET last_seq=123 WHERE site='branch'")
        for version in (None,contract.COMPONENT_INVENTORY_CONTRACT,contract.ROUTE_INVENTORY_CONTRACT,contract.PREVIOUS_CONTRACT,contract.LEGACY_CONTRACT):
            for sql in statements:
                with pytest.raises(Exception,match='incompatible writer') as failure:
                    with other.transaction():
                        if version:
                            other.execute('SELECT set_config(?,?,true)',(contract.SETTING,version))
                        other.execute(sql)
                assert getattr(failure.value,'sqlstate',None)=='55000'
        assert count(conn,inv.TABLE)==0
        with pytest.raises(RuntimeError,match='lacks exact V10 guard'):
            with controller.write_transaction(conn):
                conn.execute(f'ALTER TABLE {inv.TABLE} DISABLE TRIGGER {contract.TRIGGER}')
                inv.prune(conn,0)
        assert contract.fence_ready(conn)
    finally:
        other.close()


def test_native_global_capacity_serialized_across_connections(primary,isolated_schema,monkeypatch):
    m,_,_=primary; conn=m.db.conn; other=raw_connection(isolated_schema)
    monkeypatch.setattr(inv,'MAX_SITES',1)
    entered=threading.Event()
    def competing():
        with other.transaction():
            entered.set()
            assert inv._write_ready(other)
            inv._save(other,'second',[],inv._now(other),None)
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            with conn.transaction():
                assert inv._write_ready(conn)
                inv._save(conn,'first',[],inv._now(conn),None)
                future=pool.submit(competing)
                assert entered.wait(5)
                time.sleep(.1)
                assert not future.done()
            future.result(timeout=10)
        assert [r['site'] for r in conn.execute(f'SELECT site FROM {inv.TABLE}').fetchall()]==['first']
        with pytest.raises(RuntimeError,match='read committed'):
            with other.transaction():
                other.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ')
                inv.prune(other,0)
        assert count(conn,inv.TABLE)==1
    finally:
        other.close()


@pytest.mark.parametrize('previous',[contract.PREVIOUS_CONTRACT,contract.LEGACY_CONTRACT])
def test_native_previous_upgrade_atomic_ddl_and_registration(primary,isolated_schema,tmp_path,monkeypatch,previous):
    m,_,_=primary; conn=m.db.conn; other=raw_connection(isolated_schema)
    # Create the exact known v7/v6 catalog in a disposable schema only. No real
    # product downgrade is supported or performed by runtime code.
    with controller.write_transaction(conn):
        conn.execute(f'DROP TABLE {contract.LEDGER_TABLE}')
        conn.execute(f'DROP TABLE {inv.TABLE}')
        conn.execute('UPDATE site_controller_contracts SET contract=?',(previous,))
        conn.execute('CREATE OR REPLACE FUNCTION '+contract.FUNCTION+'() RETURNS trigger LANGUAGE plpgsql AS $$'+contract.function_body(previous)+'$$')
    assert contract.fence_ready(conn,previous)
    old=dict(conn.execute("SELECT * FROM cluster_nodes WHERE node_id='v8-primary'").fetchone())
    collector=dict(conn.execute("SELECT * FROM site_collectors WHERE site='branch'").fetchone())
    m.close()
    # The fixture closes this connection again in teardown; psycopg close is idempotent.
    try:
        with pytest.raises(RuntimeError,match='explicit coordinated upgrade'):
            Manager(str(tmp_path/'primary'))
        assert dict(other.execute("SELECT * FROM cluster_nodes WHERE node_id='v8-primary'").fetchone())==old
        assert contract.fence_ready(other,previous)
        monkeypatch.setenv('NETCONFIG_SITE04_DB_FENCE_UPGRADE','1')
        install=contract._install_table_trigger
        def fail(c,table):
            install(c,table)
            raise RuntimeError('fixture DDL rollback')
        monkeypatch.setattr(contract,'_install_table_trigger',fail)
        with pytest.raises(RuntimeError,match='fixture DDL rollback'):
            Manager(str(tmp_path/'primary'))
        assert contract.fence_ready(other,previous)
        assert not controller.table_present(other,inv.TABLE)
        assert dict(other.execute("SELECT * FROM cluster_nodes WHERE node_id='v8-primary'").fetchone())==old
        monkeypatch.setattr(contract,'_install_table_trigger',install)
        upgraded=Manager(str(tmp_path/'primary'))
        try:
            assert contract.fence_ready(upgraded.db.conn)
            assert count(upgraded.db.conn,inv.TABLE)==0
            assert dict(other.execute("SELECT * FROM site_collectors WHERE site='branch'").fetchone())==collector
            assert other.execute("SELECT contract FROM site_controller_contracts WHERE node_id='v8-primary'").fetchone()['contract']==contract.CONTRACT
        finally:
            upgraded.close()
    finally:
        other.close()


def test_native_secondary_and_local_recovery_epoch_hide_evidence(primary,tmp_path,monkeypatch):
    m,service,cfg=primary; j=assignment(service,cfg)
    assert send(service,cfg,j,positive([V4]),inv._now(m.db.conn),1)=={'ack':1}
    assert inv.view(m,'branch')['count']==1
    monkeypatch.setenv('NETCONFIG_NODE_ID','v8-secondary')
    other=Manager(str(tmp_path/'secondary'))
    try:
        assert inv.view(other,'branch')['state']=='outside_controller_authority'
        with pytest.raises(controller.SiteSNMPUnavailable):
            Sites(other).assignment(cfg['site'],cfg['token'],cfg['instance'],allow_routes=True,allow_positive_routes=True)
    finally:
        other.close()
    # Only local external epoch fencing, not a native database restore or HA switch.
    m.close()
    with restore_fence.offline_recovery(str(tmp_path/'primary'),restore_fence.OFFLINE_CONFIRM):
        pass
    monkeypatch.setenv('NETCONFIG_NODE_ID','v8-primary')
    reopened=Manager(str(tmp_path/'primary'))
    try:
        assert inv.view(reopened,'branch')['state']=='outside_pairing'
        with pytest.raises(PermissionError):
            Sites(reopened).assignment(cfg['site'],cfg['token'],cfg['instance'],allow_routes=True,allow_positive_routes=True)
    finally:
        reopened.close()

# V9 opt-in component qualification. This module uses the same explicitly
# disposable schema fixture; no production DB or real SNMP agent is involved.

def component_setup(primary, monkeypatch, *, routes=False):
    from netconfig import site04_durable_components as dc
    m, service, cfg = primary
    m.vault.set_secret('test-snmp',snmp_user='fixture',snmp_auth_proto='sha256',snmp_auth_pass='fixture-auth')
    m.inv.upsert(name='sw',snmp_version='v3',snmp_ref='test-snmp')
    for flag in (dc.FLAG,dc.adjacency.ENV,dc.entity.ENV,'NETCONFIG_SITE04_POSITIVE_NETWORK_RESOURCES','NETCONFIG_SITE04_POSITIVE_VENDOR_IDENTITY'):
        monkeypatch.setenv(flag,'1')
    jobs={j['target']:j for j in service.assignment(cfg['site'],cfg['token'],cfg['instance'],allow_routes=routes,
             allow_positive_routes=routes,allow_adjacency_lifecycle=True,allow_entity_lifecycle=True)['jobs']}
    return m,service,cfg,jobs


@pytest.mark.parametrize('category',['lldp','cdp','identity'])
def test_native_v9_component_only_admission_capture_rollback_and_archive_eviction(primary,monkeypatch,category):
    from netconfig import site_roster
    from test_site04_adjacency import report as adj_report
    from test_site04_entity import report as ent_report
    m,service,cfg,jobs=component_setup(primary,monkeypatch)
    conn=m.db.conn
    roster=site_roster.as_of(conn,'branch',inv._now(conn))
    assert {e['target'] for e in roster['component_admission']['sw']}=={'lldp','cdp','identity'}
    assert 'routes' not in jobs
    first=ent_report() if category=='identity' else adj_report(category)
    t=inv._now(conn)
    ack=send(service,cfg,jobs[category],[first],t,1)['ack']
    assert inv.view(m,'branch',component_view=True)['count']>0
    before=dict(conn.execute(f'SELECT * FROM {inv.TABLE}').fetchone())
    finish=controller._finish
    def fail(*a,**kw):
        finish(*a,**kw)
        raise RuntimeError('fixture component rollback')
    monkeypatch.setattr(controller,'_finish',fail)
    monkeypatch.setattr(controller,'ARCHIVE_ROWS',1)
    t2=inv._now(conn)
    unknown=site_snmp.unknown(category,reason='timeout')
    with pytest.raises(RuntimeError,match='fixture component rollback'):
        send(service,cfg,jobs[category],unknown,t2,ack+1)
    assert dict(conn.execute(f'SELECT * FROM {inv.TABLE}').fetchone())==before
    assert count(conn,'site_snmp_history')==1
    monkeypatch.setattr(controller,'_finish',finish)
    send(service,cfg,jobs[category],unknown,t2,ack+1)
    result=inv.view(m,'branch',component_view=True)
    assert all(r['observed_at']==t for s in result['scopes'] for r in s['resources'])
    assert count(conn,'site_snmp_history')==1
    controller.prune_history(m,t+90*86400)
    assert count(conn,'site_snmp_history')==0
    assert inv.view(m,'branch',component_view=True)['count']==result['count']
    service.assignment(cfg['site'],cfg['token'],cfg['instance'])
    assert inv.view(m,'branch',component_view=True)['count']==0


def test_native_v9_route_and_component_share_capacity_and_separate_admission(primary,monkeypatch):
    from netconfig import site_roster
    from test_site04_adjacency import report
    m,service,cfg,jobs=component_setup(primary,monkeypatch,routes=True)
    conn=m.db.conn
    monkeypatch.setattr(inv,'MAX_RESOURCES',1)
    ack=send(service,cfg,jobs['routes'],positive([V4]),inv._now(conn),1)['ack']
    before=dict(conn.execute(f'SELECT * FROM {inv.TABLE}').fetchone())
    admission=site_roster.as_of(conn,'branch',inv._now(conn))['route_admission']
    jobs={j['target']:j for j in service.assignment(cfg['site'],cfg['token'],cfg['instance'],allow_adjacency_lifecycle=True)['jobs']}
    assert 'routes' not in jobs
    assert site_roster.as_of(conn,'branch',inv._now(conn))['route_admission']==admission
    send(service,cfg,jobs['lldp'],[report('lldp')],inv._now(conn),ack+1)
    row=dict(conn.execute(f'SELECT * FROM {inv.TABLE}').fetchone())
    assert row['state']=='capacity_exceeded' and row['body']==before['body'] and row['digest']==before['digest']
    assert count(conn,'site_snmp_history')==2
    assert inv.view(m,'branch',component_view=True)['state']=='capacity_exceeded'


def test_native_v8_to_v9_preserves_table_and_data_and_rolls_back_on_refusal(primary,isolated_schema,tmp_path,monkeypatch):
    _native_inventory_guard_upgrade(primary,isolated_schema,tmp_path,monkeypatch,contract.ROUTE_INVENTORY_CONTRACT)


def test_native_v9_to_v10_preserves_table_and_data_and_rolls_back_on_refusal(primary,isolated_schema,tmp_path,monkeypatch):
    _native_inventory_guard_upgrade(primary,isolated_schema,tmp_path,monkeypatch,contract.COMPONENT_INVENTORY_CONTRACT)


def _native_inventory_guard_upgrade(primary,isolated_schema,tmp_path,monkeypatch,previous):
    m,service,cfg=primary;conn=m.db.conn;other=raw_connection(isolated_schema)
    j=assignment(service,cfg)
    send(service,cfg,j,positive([V4]),inv._now(conn),1)
    before=dict(conn.execute(f'SELECT * FROM {inv.TABLE}').fetchone())
    oid=conn.execute('SELECT to_regclass(?)::oid AS oid',(inv.TABLE,)).fetchone()['oid']
    # Test-only recreation of the exact old guard in a disposable schema. No
    # production downgrade path is introduced or exercised.
    with controller.write_transaction(conn):
        conn.execute(f'DROP TABLE {contract.LEDGER_TABLE}')
        conn.execute('UPDATE site_controller_contracts SET contract=?',(previous,))
        conn.execute('CREATE OR REPLACE FUNCTION '+contract.FUNCTION+'() RETURNS trigger LANGUAGE plpgsql AS $$'+contract.function_body(previous)+'$$')
    assert contract.fence_ready(conn,previous)
    m.close()
    old=dict(other.execute("SELECT * FROM cluster_nodes WHERE node_id='v8-primary'").fetchone())
    try:
        with pytest.raises(RuntimeError,match='explicit coordinated upgrade'):
            Manager(str(tmp_path/'primary'))
        assert contract.fence_ready(other,previous)
        assert not controller.table_present(other,contract.LEDGER_TABLE)
        assert dict(other.execute(f'SELECT * FROM {inv.TABLE}').fetchone())==before
        monkeypatch.setenv('NETCONFIG_SITE04_DB_FENCE_UPGRADE','1')
        real=contract.fence_ready
        def refuse_after_replace(c,version=contract.CONTRACT):
            ok=real(c,version)
            if version==contract.CONTRACT and ok:
                raise RuntimeError('fixture V10 post replacement rollback')
            return ok
        with monkeypatch.context() as p:
            p.setattr(contract,'fence_ready',refuse_after_replace)
            with pytest.raises(RuntimeError,match='fixture V10 post replacement rollback'):
                Manager(str(tmp_path/'primary'))
        assert contract.fence_ready(other,previous)
        assert not controller.table_present(other,contract.LEDGER_TABLE)
        assert dict(other.execute(f'SELECT * FROM {inv.TABLE}').fetchone())==before
        assert dict(other.execute("SELECT * FROM cluster_nodes WHERE node_id='v8-primary'").fetchone())==old
        upgraded=Manager(str(tmp_path/'primary'))
        try:
            assert contract.fence_ready(upgraded.db.conn)
            assert count(upgraded.db.conn,contract.LEDGER_TABLE)==0
            assert other.execute('SELECT to_regclass(?)::oid AS oid',(inv.TABLE,)).fetchone()['oid']==oid
            assert dict(other.execute(f'SELECT * FROM {inv.TABLE}').fetchone())==before
            with pytest.raises(Exception,match='incompatible writer') as failure:
                with other.transaction():
                    other.execute('SELECT set_config(?,?,true)',(contract.SETTING,previous))
                    other.execute(f'UPDATE {inv.TABLE} SET updated_at=0 WHERE FALSE')
            assert getattr(failure.value,'sqlstate',None)=='55000'
        finally:
            upgraded.close()
    finally:
        other.close()


def test_native_v9_component_secondary_and_restore_epoch(primary,tmp_path,monkeypatch):
    from test_site04_adjacency import report
    m,service,cfg,jobs=component_setup(primary,monkeypatch)
    send(service,cfg,jobs['lldp'],[report('lldp')],inv._now(m.db.conn),1)
    assert inv.view(m,'branch',component_view=True)['count']==1
    monkeypatch.setenv('NETCONFIG_NODE_ID','v9-secondary')
    other=Manager(str(tmp_path/'secondary'))
    try:
        assert inv.view(other,'branch',component_view=True)['state']=='outside_controller_authority'
        with pytest.raises(controller.SiteSNMPUnavailable):
            Sites(other).assignment(cfg['site'],cfg['token'],cfg['instance'],allow_adjacency_lifecycle=True)
    finally:
        other.close()
    m.close()
    with restore_fence.offline_recovery(str(tmp_path/'primary'),restore_fence.OFFLINE_CONFIRM):
        pass
    monkeypatch.setenv('NETCONFIG_NODE_ID','v8-primary')
    reopened=Manager(str(tmp_path/'primary'))
    try:
        assert inv.view(reopened,'branch',component_view=True)['state']=='outside_pairing'
    finally:
        reopened.close()


def test_native_v10_ledger_capture_capacity_retry_and_no_retention_delete(primary,isolated_schema,monkeypatch):
    from netconfig import site04_permanent_ledger as ledger
    from test_site04_adjacency import report
    m,service,cfg,jobs=component_setup(primary,monkeypatch)
    conn=m.db.conn;j=jobs['lldp'];monkeypatch.setenv(ledger.FLAG,'1')
    monkeypatch.setattr(controller,'ARCHIVE_ROWS',1)
    ack=send(service,cfg,j,[report('lldp',((1,1,'a'),(2,2,'b')))],inv._now(conn),1)['ack']
    second=report('lldp',((1,1,'a'),),up=120)
    monkeypatch.setattr(ledger,'MAX_TOTAL_BYTES',1)
    with pytest.raises(RuntimeError,match='capacity exceeded'):
        send(service,cfg,j,[second],inv._now(conn),ack+1)
    assert count(conn,ledger.TABLE)==0 and count(conn,'site_snmp_pending')==1
    monkeypatch.setattr(ledger,'MAX_TOTAL_BYTES',64*1024*1024)
    controller.project(m,'branch')
    assert count(conn,ledger.TABLE)==1 and count(conn,'site_snmp_pending')==0
    ack=conn.execute("SELECT last_seq FROM site_collectors WHERE site='branch'").fetchone()['last_seq']
    send(service,cfg,j,[report('lldp',((1,1,'a'),(2,4,'b')),up=140)],inv._now(conn),ack+1)
    before=ledger.view(m,'branch')['records'];assert len(before)==2
    assert any(e['authority']=='historical_reobservation_after_qualified_gap' for e in before[0]['events'])
    controller.prune_history(m,inv._now(conn)+90*86400)
    assert count(conn,'site_snmp_history')==0 and ledger.view(m,'branch')['records']==before
    other=raw_connection(isolated_schema)
    try:
        with pytest.raises(Exception,match='incompatible writer') as failure:
            with other.transaction():
                other.execute('SELECT set_config(?,?,true)',(contract.SETTING,contract.COMPONENT_INVENTORY_CONTRACT))
                other.execute(f'DELETE FROM {ledger.TABLE} WHERE FALSE')
        assert getattr(failure.value,'sqlstate',None)=='55000'
    finally:
        other.close()
