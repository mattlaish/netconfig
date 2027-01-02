"""Database contract checks: SQLite real, explicit PostgreSQL protocol doubles."""
import copy
import multiprocessing as mp
import time
from contextlib import contextmanager
from types import SimpleNamespace

import pytest

from netconfig import monitor, monitor_persistence as persistence, notification_receipts as receipts
from netconfig.cloud_read_adapter import reserve_budget, BudgetExhausted
from netconfig.db import Database
from netconfig.manager import Manager
from netconfig.postgres_core import PostgresConn, postgres_schema_statements, migrate_sqlite_to_postgres
from netconfig.storage_transactions import write_transaction, projection_transaction, pg_fence, WRITE_FENCE
from test_r62_postgres_hardening import Raw, Cursor
from test_web_ux import _device


def test_shared_fence_and_strict_scope_preserve_site_contract():
    from netconfig import site_snmp_controller as site, site_contract
    assert site.WRITE_FENCE == WRITE_FENCE
    assert site.write_transaction is write_transaction
    assert site.projection_transaction is projection_transaction
    raw=Raw(); conn=PostgresConn(raw)
    with pytest.raises(RuntimeError):
        pg_fence(conn)
    with projection_transaction(conn):
        assert conn.strict_site_projection
        with pytest.raises(ValueError):
            with projection_transaction(conn):
                raise ValueError('rollback')
        assert conn.strict_site_projection
    assert not conn.strict_site_projection and conn._transaction_depth==0
    assert raw.calls==[
        ('SELECT pg_advisory_xact_lock(%s)',(WRITE_FENCE,)),
        ('SELECT set_config(%s,%s,true)',(site_contract.SETTING,site_contract.CONTRACT)),
    ]*2


@pytest.mark.parametrize('table,key', [('notification_policy_revisions','revision'),('cloud_budget_waiters','seq')])
def test_postgres_generated_keys_do_not_assume_id(table,key):
    class Generated(Raw):
        def execute(self,sql,params=()):
            self.calls.append((sql,tuple(params)))
            return Cursor([{key:19}],[(key,)],1)
    raw=Generated();conn=PostgresConn(raw)
    result=conn.execute(f'INSERT INTO {table}(dummy) VALUES(?)',('fixture',))
    assert result.lastrowid==19 and result.rowcount==1
    assert raw.calls[0][0].endswith('RETURNING '+key)


def test_shared_schema_has_receipt_overflow_but_not_local_recovery_payload(tmp_path):
    schema='\n'.join(postgres_schema_statements())
    assert 'CREATE TABLE IF NOT EXISTS monitor_receipt_overflow' in schema
    assert 'CREATE TABLE IF NOT EXISTS monitor_snmp_staged' not in schema
    assert 'revision BIGSERIAL PRIMARY KEY' in schema and 'seq BIGSERIAL PRIMARY KEY' in schema
    db=Database(str(tmp_path/'core.db'))
    try:
        assert db.conn.execute("SELECT 1 FROM sqlite_master WHERE name='monitor_receipt_overflow'").fetchone()
        assert db.conn.execute("SELECT 1 FROM sqlite_master WHERE name='monitor_snmp_staged'").fetchone()
    finally:
        db.close()


def _budget_process(path,stamp,row,barrier,queue):
    db=Database(path)
    try:
        barrier.wait(timeout=10)
        try:
            reserve_budget(db.conn,['azure','microsoft_identity'],stamp)
        except BudgetExhausted:
            budget='deferred'
        else:
            budget='admitted'
        admitted,_=receipts.claim_legacy(_legacy_context(db),row,stamp)
        queue.put((budget,bool(admitted)))
    finally:
        db.close()


def test_real_sqlite_two_process_budget_and_smtp_single_admission(tmp_path):
    path=str(tmp_path/'budget.db');db=Database(path);stamp=time.time()
    row=db.enqueue_notification('REPORT',stamp,report_run_id=1);db.close()
    ctx=mp.get_context('spawn');barrier=ctx.Barrier(2);queue=ctx.Queue()
    children=[ctx.Process(target=_budget_process,args=(path,stamp,row,barrier,queue)) for _ in range(2)]
    try:
        for child in children:
            child.start()
        results=[queue.get(timeout=15) for _ in children]
        assert sorted(r[0] for r in results)==['admitted','deferred'] and sum(r[1] for r in results)==1
        for child in children:
            child.join(5);assert child.exitcode==0
        db=Database(path)
        try:
            assert {r['provider'] for r in db.conn.execute('SELECT * FROM cloud_read_budget')}=={'azure','microsoft_identity'}
            assert db.due_notifications(stamp+1)==[] and db.list_notifications()[0]['last_error']==receipts.LEGACY_ADMITTED
        finally:
            db.close()
    finally:
        for child in children:
            if child.is_alive():
                child.terminate();child.join(3)
        queue.close()


def test_common_current_raw_identity_and_projection_rollback(tmp_path,monkeypatch):
    m=Manager(str(tmp_path/'home'))
    try:
        _device(m,'app','192.0.2.1',device_type='system',monitor_ports='tcp/25')
        dev=m.inv.get('app'); stamp=time.time()-5
        row=dict(kind='port',target='tcp/25',status='open',value=1,observed_at=stamp)
        monitor.persist_results(m,dev,[row]); assert row['sample_disposition']=='saved'
        current=m.db.latest_monitor_results('app',[('port','tcp/25')])[('port','tcp/25')]
        assert current['sample_id'] and current['quality']=='valid'
        assert monitor.persist_results(m,dev,[copy.deepcopy(row)])==[]
        with pytest.raises(ValueError):
            monitor.persist_results(m,dev,[dict(row,status='closed')])
        original=m.sensors.upsert
        def fail(*a,**kw):
            original(*a,**kw);raise RuntimeError('projection failure')
        monkeypatch.setattr(m.sensors,'upsert',fail)
        with pytest.raises(RuntimeError,match='projection failure'):
            monitor.persist_results(m,dev,[dict(kind='port',target='tcp/25',status='closed',value=None,observed_at=stamp+1)])
        assert m.db.latest_monitor_results('app',[('port','tcp/25')])[('port','tcp/25')]==current
        assert m.db.conn.execute('SELECT COUNT(*) AS n FROM monitor_results').fetchone()['n']==1
    finally:
        m.close()


def test_unsupported_pg_adapter_guard_remains():
    kinds=('dns','ntp','sql_health','vcenter','hyperv','azure_health','cloud_read')
    # A backend other than SQLite/PostgreSQL is refused before any storage work.
    other=SimpleNamespace(db=SimpleNamespace(dialect='mysql'))
    for kind in kinds:
        with pytest.raises(ValueError,match='not supported on this storage backend'):
            persistence.persist(other,{},[{'kind':kind}])
    # All adapters are verified on native PostgreSQL (tests/integration): they
    # pass the guard and reach storage, which this stand-in cannot provide.
    pg=SimpleNamespace(db=SimpleNamespace(dialect='postgres'))
    for kind in kinds:
        with pytest.raises(AttributeError):
            persistence.persist(pg,{},[{'kind':kind}])


def test_adapter_backend_rule():
    from netconfig import service_channels as svc
    pg=SimpleNamespace(db=SimpleNamespace(dialect='postgres'))
    lite=SimpleNamespace(db=SimpleNamespace(dialect='sqlite'))
    other=SimpleNamespace(db=SimpleNamespace(dialect='mysql'))
    assert svc.POSTGRES_ADAPTER_KINDS <= svc.ADAPTER_KINDS
    for kind in svc.ADAPTER_KINDS:
        assert svc.adapter_backend_allowed(lite,kind)
        assert svc.adapter_backend_allowed(pg,kind)
        assert not svc.adapter_backend_allowed(other,kind)
    assert svc.adapter_backend_allowed(pg,'port') and svc.adapter_backend_allowed(pg,'http')


def test_migration_copies_shared_summary_and_non_id_highwater(tmp_path):
    path=str(tmp_path/'source.db');db=Database(path)
    try:
        db.conn.execute("INSERT INTO notification_policy_revisions(revision,seed_digest,body,body_digest,actor,created_ts) VALUES(99,'s','{}','b','fixture',1)")
        db.conn.execute('DELETE FROM notification_policy_revisions')
        db.conn.execute("INSERT INTO cloud_budget_waiters(seq,job_id,buckets,first_ts,expires_ts) VALUES(87,'j','[]',1,2)")
        db.conn.execute('DELETE FROM cloud_budget_waiters')
        db.conn.execute('INSERT INTO monitor_receipt_overflow VALUES(1,1,2,3)');db.conn.commit()
    finally:
        db.close()
    # Recording SQL double only, never a native migration claim.
    class Target:
        def __init__(self):
            self.raw=self;self.calls=[]
        def execute(self,sql,params=()):
            self.calls.append((sql,tuple(params)))
            return CursorResult()
        @contextmanager
        def transaction(self):
            yield self
        def commit(self):
            pass
    class CursorResult:
        def fetchone(self):
            return {'n':0}
        def fetchall(self):
            return []
    target=Target();result=migrate_sqlite_to_postgres(path,SimpleNamespace(conn=target))
    assert result['tables']['monitor_receipt_overflow']==1
    assert 'monitor_snmp_staged' not in result['tables']
    for table,key,seq in [('notification_policy_revisions','revision',99),('cloud_budget_waiters','seq',87)]:
        sql,args=next((sql,args) for sql,args in target.calls if f"pg_get_serial_sequence('{table}','{key}')" in sql)
        assert args==(seq,seq) and 'pg_sequence_last_value' in sql


def _legacy_context(db):
    return SimpleNamespace(db=db,manager=SimpleNamespace(settings={}))


def test_legacy_claim_is_durable_before_submission_and_never_replayed(tmp_path):
    path=str(tmp_path/'legacy.db');a=Database(path);b=Database(path);now=time.time()
    try:
        row=a.enqueue_notification('REPORT',now,report_run_id=1)
        admitted,terminal=receipts.claim_legacy(_legacy_context(a),row,now)
        assert admitted and not terminal and admitted['last_error']==receipts.LEGACY_ADMITTED
        assert b.due_notifications(now+1)==[]
        assert receipts.claim_legacy(_legacy_context(b),row,now+1)==(None,None)
        # A stale suppression decision may not erase the durable unknown claim.
        assert receipts.suppress(_legacy_context(b),row,now+1,error='stale decision')['last_error']==receipts.LEGACY_ADMITTED
        assert receipts.complete_legacy(b,admitted,False,now+1)['last_error']==receipts.LEGACY_UNKNOWN
        assert receipts.complete_legacy(a,admitted,True,now+2) is None
        assert b.due_notifications(now+2)==[]
    finally:
        a.close();b.close()


def test_legacy_claim_refuses_nested_and_migrated_fixed_transport(tmp_path):
    db=Database(str(tmp_path/'legacy.db'));now=time.time()
    try:
        row=db.enqueue_notification('REPORT',now,report_run_id=1)
        with db.conn.transaction():
            with pytest.raises(RuntimeError,match='commit before'):
                receipts.claim_legacy(_legacy_context(db),row,now)
        db.conn.execute("INSERT INTO notification_https_independent VALUES(?,'fixture','proof')",(row['id'],));db.conn.commit()
        admitted,terminal=receipts.claim_legacy(_legacy_context(db),row,now)
        assert admitted is None and terminal['state']=='PENDING' and terminal['attempts']==0
        assert 'Fixed transport evidence' in terminal['last_error']
    finally:
        db.close()


def test_legacy_prior_retry_refused_and_success_only_once(tmp_path):
    db=Database(str(tmp_path/'legacy.db'));now=time.time()
    try:
        prior=db.enqueue_notification('REPORT',now,report_run_id=1)
        prior=db.update_notification(prior['id'],'RETRY',1,now)
        admitted,terminal=receipts.claim_legacy(_legacy_context(db),prior,now)
        assert admitted is None and terminal['state']=='FAILED' and terminal['last_error']==receipts.LEGACY_UNKNOWN
        row=db.enqueue_notification('REPORT',now,report_run_id=2)
        admitted,_=receipts.claim_legacy(_legacy_context(db),row,now)
        assert receipts.complete_legacy(db,admitted,True,now+1)['state']=='SENT'
        assert receipts.complete_legacy(db,admitted,False,now+2) is None
    finally:
        db.close()
