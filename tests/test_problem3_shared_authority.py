"""Problem 3 local contracts; no native PostgreSQL or provider qualification."""
import copy
import json
import time
from types import SimpleNamespace

import pytest
from netconfig import cloud_read_adapter as cloud, notification_policy as policy
from netconfig import monitor_persistence as persistence, monitor_schedule
from netconfig.db import Database
from netconfig.manager import Manager
from netconfig.postgres_core import PostgresConn, PostgresConnectionLost, PostgresDatabase
from test_r63_ha_failure_domain import LockRaw, PgError
from test_parity04_dns_system_resolver import setup, result


def _policy_config(monkeypatch):
    raw = json.dumps(dict(repeat_seconds=60, max_repeats=0, escalation_seconds=0,
                          timezone='UTC', shifts=[], fallback=['a@example.test'], escalation_recipients=[]))
    monkeypatch.setenv(policy.ENV, raw)
    monkeypatch.setenv(policy.WEB_ENV, '1')
    return raw, {'smtp_to': 'a@example.test,b@example.test'}


def test_policy_two_connections_cas_and_authority_drift(tmp_path, monkeypatch):
    raw, settings = _policy_config(monkeypatch)
    a = Database(str(tmp_path/'core.db')); b = Database(str(tmp_path/'core.db'))
    try:
        ma = SimpleNamespace(db=a, settings=settings); mb = SimpleNamespace(db=b, settings=settings)
        body, stamp, *_ = policy._review_storage(ma, raw)
        assert policy._review_storage(mb, raw)[1] == stamp
        assert policy._save_storage(ma, body, stamp, 'a') == 1
        with pytest.raises(ValueError, match='review changed'):
            policy._save_storage(mb, body, stamp, 'b')
        body, stamp, *_ = policy._review_storage(mb, raw)
        original = b.audit
        def drift(*args):
            original(*args)
            monkeypatch.setenv(policy.ENV, raw+' ')
        monkeypatch.setattr(b, 'audit', drift)
        with pytest.raises(ValueError, match='review changed'):
            policy._save_storage(mb, body, stamp, 'b')
        assert a.conn.execute('SELECT COUNT(*) AS n FROM notification_policy_revisions').fetchone()['n'] == 1
        assert len(a.recent_audit()) == 1
    finally:
        a.close(); b.close()


def _fifo(conn, now):
    dev = {'created': 1, 'updated': 2}
    a, b, independent = ({'key': x} for x in ('a','b','independent'))
    keys = ['azure','microsoft_identity']
    cloud.reserve_budget(conn, keys, now)
    assert isinstance(cloud.reserve_ordered(conn, keys, now+1, a, dev, scheduled=True), cloud.BudgetExhausted)
    assert isinstance(cloud.reserve_ordered(conn, ['microsoft_identity'], now+2, b, dev, scheduled=True), cloud.BudgetExhausted)
    assert cloud.reserve_ordered(conn, ['aws'], now+2, independent, dev, scheduled=True) is None
    assert isinstance(cloud.reserve_ordered(conn, ['microsoft_identity'], now+16, b, dev, scheduled=True), cloud.BudgetExhausted)
    assert cloud.reserve_ordered(conn, keys, now+16, a, dev, scheduled=True) is None
    assert isinstance(cloud.reserve_ordered(conn, ['microsoft_identity'], now+17, b, dev, scheduled=True), cloud.BudgetExhausted)
    assert cloud.reserve_ordered(conn, ['microsoft_identity'], now+32, b, dev, scheduled=True) is None
    assert not conn.execute('SELECT * FROM cloud_budget_waiters').fetchall()


def test_fifo_atomic_and_stale_credential(tmp_path):
    db = Database(str(tmp_path/'core.db'))
    try:
        _fifo(db.conn, 100)
        dev = {'created': 1, 'updated': 2}; job = {'key': 'a'}
        assert isinstance(cloud.reserve_ordered(db.conn, ['azure'], 120, job, dev, scheduled=True, credential_revision='a'*64), cloud.BudgetExhausted)
        before = db.conn.execute('SELECT next_ts FROM cloud_read_budget WHERE provider=?', ('azure',)).fetchone()['next_ts']
        assert isinstance(cloud.reserve_ordered(db.conn, ['azure'], 121, job, dev, scheduled=True, credential_revision='b'*64), cloud.ManualIntentGone)
        assert not db.conn.execute('SELECT * FROM cloud_budget_waiters').fetchall()
        assert db.conn.execute('SELECT next_ts FROM cloud_read_budget WHERE provider=?', ('azure',)).fetchone()['next_ts'] == before
    finally:
        db.close()


def test_adapter_storage_replays_and_rejects_changed_device_snapshot(tmp_path):
    m = Manager(str(tmp_path/'home'))
    try:
        setup(m); dev = m.inv.get('dns-test'); row = result(t=time.time()-5)
        persistence._persist_storage(m, dev, [row])
        assert row['sample_disposition'] == 'saved'
        assert persistence._persist_storage(m, dev, [copy.deepcopy(row)]) == []
        m.db.conn.execute('UPDATE devices SET updated=updated+1 WHERE name=?', ('dns-test',)); m.db.conn.commit()
        with pytest.raises(ValueError, match='configuration or ownership changed'):
            persistence._persist_storage(m, dev, [dict(result(t=time.time()-1),sample_token='legacy-token')])
        assert m.db.conn.execute('SELECT COUNT(*) AS n FROM monitor_results').fetchone()['n'] == 1
    finally:
        m.close()


def test_postgres_scheduler_stale_generation_does_not_publish(monkeypatch):
    first = LockRaw(); second = LockRaw()
    db = object.__new__(PostgresDatabase); db.conn = PostgresConn(first, reconnect=lambda: second); db._held_advisory = {}
    name = 'netconfig:scheduler:monitor-poller'
    assert db.try_advisory_lock(name)
    manager = SimpleNamespace(db=db)
    schedule = monitor_schedule.MonitorSchedule(manager, 60)
    schedule.bind_postgres_leadership()
    called = []
    monkeypatch.setattr(schedule, '_save_current', lambda *args: called.append(True))
    schedule._save({}, []); assert called == [True]
    first.fail_health = True
    assert db.try_advisory_lock(name)
    assert db.conn.session_generation == 1
    with pytest.raises(RuntimeError, match='ownership changed'):
        schedule._save({}, [])
    assert called == [True]
    schedule.bind_postgres_leadership()
    schedule._save({}, []); assert called == [True, True]


def test_postgres_advisory_select_not_replayed_on_connection_loss():
    class Broken(LockRaw):
        def execute(self, sql, params=()):
            self.calls.append((sql,params)); self.closed=True; raise PgError()
    fresh = LockRaw(); conn = PostgresConn(Broken(), reconnect=lambda: fresh)
    with pytest.raises(PostgresConnectionLost, match='not replayed'):
        conn.execute('SELECT pg_try_advisory_lock(?) AS locked', (1,))
    assert not fresh.calls


def test_postgres_task_claim_refuses_nested_uncommitted_admission():
    db = object.__new__(PostgresDatabase); db.conn = PostgresConn(LockRaw())
    with db.conn.transaction():
        with pytest.raises(RuntimeError, match='commit before work admission'):
            db.claim_distributed_task('fixture', 'worker', 100)
        with pytest.raises(RuntimeError, match='commit before reconciliation'):
            db.recover_expired_distributed_tasks(100)


def test_pg_exact_monitor_receipt_reentrancy_and_stale_release():
    first, second = LockRaw(), LockRaw()
    db = object.__new__(PostgresDatabase); db.conn = PostgresConn(first,reconnect=lambda:second); db._held_advisory = {}
    a = db.acquire_monitor_device('fixture')
    assert a and db.acquire_monitor_device('fixture') is None
    db.require_monitor_device(a)
    assert db.release_monitor_device(a)
    b = db.acquire_monitor_device('fixture')
    assert b != a and not db.release_monitor_device(a)
    with pytest.raises(RuntimeError,match='ownership changed'):
        db.require_monitor_device(a)
    db.require_monitor_device(b)
    first.fail_health=True
    with pytest.raises(RuntimeError,match='ownership changed'):
        db.require_monitor_device(b)
    c=db.acquire_monitor_device('fixture')
    assert c[1]!=b[1] and not db.release_monitor_device(b)
    db.require_monitor_device(c)
    assert db.release_monitor_device(c)


def test_pg_manual_and_scheduled_device_claim_share_authority():
    db=object.__new__(PostgresDatabase);db.conn=PostgresConn(LockRaw());db._held_advisory={}
    a,b=SimpleNamespace(db=db),SimpleNamespace(db=db)
    assert monitor_schedule.claim_check(a,'fixture','*')
    assert not monitor_schedule.claim_check(b,'fixture','job')
    monitor_schedule.require_work_claim(a,'fixture','*')
    with pytest.raises(RuntimeError,match='ownership changed'):
        monitor_schedule.require_work_claim(b,'fixture','job')
    monitor_schedule.release_check(a,'fixture','*')
    assert monitor_schedule.claim_check(b,'fixture','job')
    assert not monitor_schedule.claim_check(a,'fixture','*')
    monitor_schedule.release_check(b,'fixture','job')


def test_pg_task_mutations_return_only_own_transaction_receipt():
    from contextlib import contextmanager
    from test_r63_ha_failure_domain import Cursor
    class Raw(LockRaw):
        depth=0
        fail_commit=False
        row={'id':7,'state':'CLAIMED','claim_generation':2,'claim_token':'token','replay_safe':1,'claimed_by':'worker','updated_ts':100,'lease_until':160}
        @contextmanager
        def transaction(self):
            self.depth+=1
            try:
                yield
                if self.fail_commit:
                    raise RuntimeError('commit refused')
            finally:
                self.depth-=1
        def execute(self,sql,params=()):
            assert self.depth==1
            self.calls.append((sql,params))
            if sql.startswith("UPDATE distributed_tasks SET state='PENDING'") and self.row:
                self.row=dict(self.row,state='PENDING',claimed_by='',claimed_instance='',claim_token='',claim_ts=None,lease_until=None,available_ts=params[0],updated_ts=params[2],recovery_reason=params[1])
            return Cursor([dict(self.row)] if self.row else [], [('id',)])
    raw=Raw();db=object.__new__(PostgresDatabase);db.conn=PostgresConn(raw)
    assert db.renew_distributed_task(7,'worker','token',2,100)['id']==7
    sql,params=raw.calls[-1];assert 'RETURNING *' in sql and 'GREATEST' in sql and 'claim_token=%s' in sql and 'updated_ts<=%s' in sql
    assert params[-3:]==(2,100,100)
    raw.row=dict(raw.row,state='DONE',updated_ts=101,lease_until=None,result='',error='')
    assert db.finish_distributed_task(7,'worker',101,claim_token='token',claim_generation=2)['state']=='DONE'
    assert 'RETURNING *' in raw.calls[-1][0]
    raw.row=dict(raw.row,state='RECOVERY_REQUIRED')
    db.requeue_distributed_task(7,102,'reviewed')
    assert 'FOR UPDATE' in raw.calls[-2][0] and 'replay_safe=1' in raw.calls[-1][0]
    raw.row={}
    with pytest.raises(ValueError,match='stale'):
        db.finish_distributed_task(7,'worker',103,claim_token='token',claim_generation=2)
    raw.row={'id':7,'state':'CLAIMED','claim_generation':2,'claim_token':'token','claimed_by':'worker','updated_ts':103,'lease_until':163};raw.fail_commit=True
    with pytest.raises(RuntimeError,match='commit refused'):
        db.renew_distributed_task(7,'worker','token',2,103)
    raw.fail_commit=False
    with db.conn.transaction():
        with pytest.raises(RuntimeError,match='owning transaction'):
            db.renew_distributed_task(7,'worker','token',2,103)


def test_cloud_clock_rewind_cannot_remove_expired_waiter(tmp_path):
    db=Database(str(tmp_path/'core.db'))
    try:
        db.conn.execute("INSERT INTO cloud_budget_waiters(job_id,buckets,first_ts,expires_ts) VALUES('old','[\"azure\"]',10,20)")
        db.conn.execute("INSERT INTO cloud_budget_waiters(job_id,buckets,first_ts,expires_ts) VALUES('future','[\"aws\"]',200,300)")
        db.conn.commit()
        before=[dict(x) for x in db.conn.execute('SELECT * FROM cloud_budget_waiters ORDER BY seq')]
        assert isinstance(cloud.reserve_ordered(db.conn,['azure'],100,{'key':'fixture'},{'created':1,'updated':2},scheduled=True),cloud.BudgetExhausted)
        assert [dict(x) for x in db.conn.execute('SELECT * FROM cloud_budget_waiters ORDER BY seq')]==before
    finally:
        db.close()


def test_advanced_adapter_projection_config_drift_rolls_back(tmp_path,monkeypatch):
    from netconfig import monitor
    m=Manager(str(tmp_path/'home'))
    try:
        setup(m);dev=m.inv.get('dns-test');row=result(t=time.time()-5)
        original=monitor.normalize_results
        def drift(*a,**kw):
            out=original(*a,**kw)
            m.db.conn.execute('UPDATE devices SET updated=updated+1 WHERE name=?',('dns-test',))
            return out
        monkeypatch.setattr(monitor,'normalize_results',drift)
        with pytest.raises(ValueError,match='configuration or ownership changed'):
            persistence._persist_storage(m,dev,[row])
        assert m.db.conn.execute('SELECT COUNT(*) AS n FROM monitor_results').fetchone()['n']==0
        assert m.inv.get('dns-test')['updated']==dev['updated']
        assert 'sample_disposition' not in row
    finally:
        m.close()


def test_pg_task_server_clock_and_atomic_enqueue():
    from contextlib import contextmanager
    from test_r63_ha_failure_domain import Cursor
    class Raw(LockRaw):
        depth=0
        stamp=123.25
        fail_commit=False
        @contextmanager
        def transaction(self):
            self.depth+=1
            try:
                yield
                if self.fail_commit:
                    raise RuntimeError('commit refused')
            finally:
                self.depth-=1
        def execute(self,sql,params=()):
            assert self.depth==1
            self.calls.append((sql,params))
            if 'clock_timestamp()' in sql:
                return Cursor([{'stamp':self.stamp}],[('stamp',)])
            if 'INSERT INTO distributed_tasks' in sql:
                return Cursor([_pending_receipt(8, params)], [('id',)])
            return Cursor([{'id':8,'state':'CLAIMED','claimed_by':'worker','claim_token':'token','claim_generation':1,'updated_ts':self.stamp,'lease_until':params[0]}],[('id',)])
    raw=Raw();db=object.__new__(PostgresDatabase);db.conn=PostgresConn(raw)
    assert db.enqueue_distributed_task('fixture','read','{}')['created_ts']==123.25
    assert 'RETURNING *' in raw.calls[-1][0]
    assert raw.calls[-1][1][-2:]==(123.25,123.25)
    db.renew_distributed_task(8,'worker','token',1,None,10)
    assert raw.calls[-1][1][0]==133.25 and raw.calls[-1][1][-2:]==(123.25,123.25)
    raw.stamp=float('nan')
    with pytest.raises(ValueError,match='clock unavailable'):
        db.finish_distributed_task(8,'worker',None,claim_token='token',claim_generation=1)
    assert 'clock_timestamp()' in raw.calls[-1][0]
    raw.stamp=125;raw.fail_commit=True
    with pytest.raises(RuntimeError,match='commit refused'):
        db.enqueue_distributed_task('fixture','read','{}')


def test_pg_manual_wait_discards_active_batch_on_authority_loss(monkeypatch):
    db=object.__new__(PostgresDatabase);db.conn=PostgresConn(LockRaw());db._held_advisory={}
    manager=SimpleNamespace(db=db,settings={'monitor_workers':2})
    assert monitor_schedule.claim_check(manager,'fixture','*')
    jobs=[dict(device='fixture',kind='port',target=t,key=t) for t in ('tcp/25','tcp/80')]
    stopped=[];launched=[]
    class Process:
        def __init__(self,job):
            self.job=job;self.exited=False;launched.append(job['target'])
        def done(self):
            return self.exited
        def result(self):
            pytest.fail('lost ownership must not read results')
        def stop(self):
            self.exited=True;stopped.append(self.job['target'])
    original=monitor_schedule.require_work_claim
    calls=[]
    def check(*args):
        calls.append(True)
        if len(calls)>2:
            raise RuntimeError('ownership changed')
        return original(*args)
    monkeypatch.setattr(monitor_schedule,'jobs_for',lambda dev:jobs)
    monkeypatch.setattr(monitor_schedule,'CheckProcess',Process)
    monkeypatch.setattr(monitor_schedule,'require_work_claim',check)
    try:
        with pytest.raises(RuntimeError,match='ownership changed'):
            monitor_schedule.manual_service_checks(manager,{'name':'fixture'},'port')
        assert stopped==launched==['tcp/25','tcp/80']
    finally:
        monitor_schedule.release_check(manager,'fixture','*')


def test_pg_node_drain_and_instance_change_refuse_existing_claim(monkeypatch):
    db=object.__new__(PostgresDatabase);db.conn=PostgresConn(LockRaw());db._held_advisory={}
    manager=SimpleNamespace(db=db,cluster_node_id='node-a',cluster_instance_id='instance-a',cluster_identity_lock='netconfig:cluster-node:node-a')
    node={'state':'ACTIVE','instance_id':'instance-a'}
    monkeypatch.setattr(db,'get_cluster_node',lambda key:dict(node))
    assert db.try_advisory_lock(manager.cluster_identity_lock)
    assert monitor_schedule.claim_check(manager,'fixture','*')
    try:
        monitor_schedule.require_work_claim(manager,'fixture','*')
        node['state']='DRAINING'
        with pytest.raises(RuntimeError,match='node authority changed'):
            monitor_schedule.require_work_claim(manager,'fixture','*')
        node.update(state='ACTIVE',instance_id='new-instance')
        with pytest.raises(RuntimeError,match='node authority changed'):
            monitor_schedule.require_work_claim(manager,'fixture','*')
    finally:
        monitor_schedule.release_check(manager,'fixture','*')


def test_pg_drain_retains_unconfirmed_worker_and_drains_other_slots(monkeypatch):
    db=object.__new__(PostgresDatabase);db.conn=PostgresConn(LockRaw());db._held_advisory={}
    manager=SimpleNamespace(db=db)
    schedule=monitor_schedule.MonitorSchedule(manager,60)
    class Process:
        def __init__(self,drain):
            self.drain=drain;self.stopped=False
        def stop(self):
            self.stopped=self.drain
        def done(self):
            return self.stopped
    a,b=Process(False),Process(True)
    for device,process in [('first',a),('second',b)]:
        assert monitor_schedule.claim_check(manager,device,device)
        schedule.active[device]=({'device':device,'key':device},process,0)
    with pytest.raises(RuntimeError,match='drain incomplete'):
        schedule.close()
    assert set(schedule.active)=={'first'} and b.stopped
    assert not monitor_schedule.claim_check(manager,'first','*')
    assert monitor_schedule.claim_check(manager,'second','*')
    monitor_schedule.release_check(manager,'second','*')
    a.drain=True;schedule.close();assert not schedule.active


def test_pg_ambiguous_release_does_not_reopen_same_session(monkeypatch):
    db=object.__new__(PostgresDatabase);db.conn=PostgresConn(LockRaw());db._held_advisory={}
    manager=SimpleNamespace(db=db)
    assert monitor_schedule.claim_check(manager,'fixture','*')
    receipt=manager._monitor_pg_claims[('fixture','*')]
    original=db.release_monitor_device
    def refused(_):
        raise RuntimeError('ambiguous unlock')
    monkeypatch.setattr(db,'release_monitor_device',refused)
    with pytest.raises(RuntimeError,match='ambiguous unlock'):
        monitor_schedule.release_check(manager,'fixture','*')
    assert not manager._monitor_claims[1] and not manager._monitor_file_claims
    assert not monitor_schedule.claim_check(manager,'fixture','*')
    monkeypatch.setattr(db,'release_monitor_device',original)
    assert db.release_monitor_device(receipt)


def test_pg_ping_projection_rechecks_device_incarnation(monkeypatch):
    from netconfig import monitor,icmp,site_collectors
    from netconfig.ping_monitor import job_for
    raw=LockRaw();db=object.__new__(PostgresDatabase);db.conn=PostgresConn(raw)
    dev={'name':'fixture','host':'192.0.2.1','created':10,'updated':20,'enabled':1}
    current=dict(dev);profile={'packets':4,'interval_seconds':60,'timeout_ms':1000}
    manager=SimpleNamespace(db=db,inv=SimpleNamespace(get=lambda name:dict(current)),
                            ping=SimpleNamespace(active=lambda _:True,config=lambda _:profile))
    monkeypatch.setattr(site_collectors,'assigned_devices',lambda manager:set())
    calls=[]
    def project(*args,**kwargs):
        assert db.conn._transaction_depth
        calls.append(True);current['updated']=21;return []
    monkeypatch.setattr(monitor,'normalize_results',project)
    with pytest.raises(ValueError,match='during projection'):
        persistence.persist_ping(manager,dev,job_for(dev,profile),icmp.unknown('fixture'))
    assert calls==[True]
    assert any('FROM devices' in sql and 'FOR UPDATE' in sql for sql,_ in raw.calls)
    with pytest.raises(ValueError,match='configuration or ownership changed'):
        persistence.persist_ping(manager,dev,job_for(dev,profile),icmp.unknown('fixture'))
    assert calls==[True]


def test_cloud_reconcile_rewind_preserves_queue_without_replay(tmp_path):
    m=Manager(str(tmp_path/'home'))
    try:
        m.db.conn.execute("INSERT INTO cloud_budget_waiters(job_id,buckets,first_ts,expires_ts) VALUES('old','[\"azure\"]',10,20)")
        m.db.conn.execute("INSERT INTO cloud_budget_waiters(job_id,buckets,first_ts,expires_ts) VALUES('future','[\"aws\"]',200,300)")
        m.db.conn.commit()
        before=[dict(x) for x in m.db.conn.execute('SELECT * FROM cloud_budget_waiters ORDER BY seq')]
        assert cloud.reconcile_waiters(m,set(),now=100)=={}
        assert [dict(x) for x in m.db.conn.execute('SELECT * FROM cloud_budget_waiters ORDER BY seq')]==before
    finally:
        m.close()


def test_snmp_cycle_projection_credential_drift_rolls_back(tmp_path):
    from test_web_ux import _device
    from test_monitor_resilience_cycle_authority import bundle
    m=Manager(str(tmp_path/'home'))
    try:
        m.vault.create('fixture-master-password',iters=10000);m.unlock_vault('fixture-master-password')
        m.vault.set_secret('fixture-snmp',snmp_community='fixture-one')
        _device(m,'sw','192.0.2.1',snmp_version='v2c',snmp_ref='fixture-snmp');dev=m.inv.get('sw')
        proof=persistence.central_credential_proof(m,dev,('snmp_ref',))
        persistence.persist_snmp_bundle(m,dev,bundle(time.time()-10,proof),begin_cycle=True)
        def project():
            m.sensors.upsert('fixture.projection',device='sw',value='99',status='OK')
            m.vault.set_secret('fixture-snmp',snmp_community='fixture-two')
        with pytest.raises(ValueError,match='credential changed'):
            persistence.complete_snmp_cycle(m,dev,'sys-a',project,credential_proof=proof)
        assert persistence.pending_snmp_cycle(m,'sw') and not m.sensors.list(sensor_type='fixture.projection')
    finally:
        m.close()


def test_legacy_smtp_completion_rejects_rewind_and_stale_receipt(tmp_path):
    from netconfig import notification_receipts as receipts
    db=Database(str(tmp_path/'core.db'))
    try:
        row=db.enqueue_notification('REPORT',100,report_run_id=1)
        lifecycle=SimpleNamespace(db=db,manager=SimpleNamespace(settings={}))
        with pytest.raises(ValueError,match='clock unavailable'):
            receipts.claim_legacy(lifecycle,row,float('nan'))
        admitted,_=receipts.claim_legacy(lifecycle,row,101)
        assert admitted and admitted['last_error']==receipts.LEGACY_ADMITTED
        with pytest.raises(ValueError,match='clock unavailable'):
            receipts.complete_legacy(db,admitted,True,100)
        assert db.list_notifications()[0]['state']=='FAILED'
        db.conn.execute('UPDATE notification_deliveries SET next_attempt_ts=102 WHERE id=?',(admitted['id'],));db.conn.commit()
        assert receipts.complete_legacy(db,admitted,True,103) is None
        assert db.list_notifications()[0]['state']=='FAILED' and not db.due_notifications(104)
        fresh=db.enqueue_notification('REPORT',105,report_run_id=2)
        own,_=receipts.claim_legacy(lifecycle,fresh,106)
        assert receipts.complete_legacy(db,own,True,107)['state']=='SENT'
    finally:
        db.close()


def test_pg_existing_manual_service_uses_shared_worker_without_advanced_admission(monkeypatch):
    from netconfig import monitor
    manager=SimpleNamespace(db=SimpleNamespace(dialect='postgres'))
    dev={'name':'fixture','host':'192.0.2.1','enabled':True,'device_type':'system application','monitor_ports':'tcp/25'}
    called=[]
    def shared(m,d,kind):
        assert m is manager and d is dev
        called.append(kind);return [{'kind':kind}]
    monkeypatch.setattr(monitor_schedule,'manual_service_checks',shared)
    assert monitor._run_device_checks(manager,dev)==[{'kind':'port'},{'kind':'http'}]
    assert called==['port','http']


def test_pg_manual_undrained_worker_retains_claim(monkeypatch):
    db=object.__new__(PostgresDatabase);db.conn=PostgresConn(LockRaw());db._held_advisory={}
    manager=SimpleNamespace(db=db,settings={'monitor_workers':1})
    assert monitor_schedule.claim_check(manager,'fixture','*')
    class Process:
        exited=False
        def done(self):
            return self.exited
        def stop(self):
            pass
    worker=Process()
    original=monitor_schedule.require_work_claim
    calls=[]
    def check(*args):
        calls.append(True)
        if len(calls)>1:
            raise RuntimeError('ownership changed')
        return original(*args)
    monkeypatch.setattr(monitor_schedule,'jobs_for',lambda dev:[dict(device='fixture',kind='port',target='tcp/25',key='job')])
    monkeypatch.setattr(monitor_schedule,'CheckProcess',lambda job:worker)
    monkeypatch.setattr(monitor_schedule,'require_work_claim',check)
    with pytest.raises(RuntimeError,match='drain incomplete'):
        monitor_schedule.manual_service_checks(manager,{'name':'fixture'},'port')
    with pytest.raises(RuntimeError,match='claim retained'):
        monitor_schedule.release_check(manager,'fixture','*')
    assert not monitor_schedule.claim_check(manager,'fixture','*')
    worker.exited=True
    # New explicit request may retire only the already confirmed old exit.
    assert monitor_schedule.claim_check(manager,'fixture','*')
    monitor_schedule.release_check(manager,'fixture','*')


def test_pg_manual_ping_not_refused_for_backend():
    # Manual Ping is verified on native PostgreSQL (tests/integration); a stand-in
    # manager fails later for other reasons, never with a backend refusal.
    from netconfig.ping_monitor import PingMonitor
    manager=SimpleNamespace(db=SimpleNamespace(dialect='postgres',conn=None))
    with pytest.raises(Exception) as failure:
        PingMonitor(manager).run_now('fixture')
    assert 'SQLite' not in str(failure.value)


@pytest.mark.parametrize('drift', ['delivery','journal','projection','extra','empty','rewind','nan','nested'])
def test_recipient_completion_refuses_changed_evidence(tmp_path, drift):
    from netconfig import notification_receipts as receipts
    db=Database(str(tmp_path/'receipt.db'))
    try:
        row=db.enqueue_notification('REPORT',100,report_run_id=1)
        ident=row['id']; address='fixture@example.test'
        admitted=db.update_notification(ident,'FAILED',1,101,error='SMTP attempt admitted; submission outcome unknown until receipt')
        db.conn.execute("INSERT INTO notification_recipient_receipts(delivery_id,recipient,ordinal,route_digest,state,attempts,attempted_ts) VALUES(?,?,0,'fixture','UNKNOWN',1,101)",(ident,address))
        db.conn.execute("INSERT INTO notification_recipient_attempts(delivery_id,recipient,attempt,admitted_ts,state) VALUES(?,?,1,101,'UNKNOWN')",(ident,address))
        if drift=='delivery':
            db.conn.execute('UPDATE notification_deliveries SET report_run_id=2 WHERE id=?',(ident,))
        if drift=='journal':
            db.conn.execute('UPDATE notification_recipient_attempts SET admitted_ts=102 WHERE delivery_id=?',(ident,))
        if drift=='projection':
            db.conn.execute('UPDATE notification_recipient_receipts SET attempted_ts=102 WHERE delivery_id=?',(ident,))
        if drift=='extra':
            db.conn.execute("INSERT INTO notification_recipient_attempts(delivery_id,recipient,attempt,admitted_ts,state) VALUES(?,'other@example.test',1,101,'UNKNOWN')",(ident,))
        db.conn.commit()
        def snapshot():
            return [list(map(dict,db.conn.execute('SELECT * FROM '+table).fetchall())) for table in ('notification_deliveries','notification_recipient_receipts','notification_recipient_attempts')]
        before=snapshot(); lifecycle=SimpleNamespace(db=db)
        def complete():
            return receipts.complete(lifecycle,admitted,[] if drift=='empty' else [address],{address:('ACCEPTED',None)},100 if drift=='rewind' else float('nan') if drift=='nan' else 103,5,60,3600)
        if drift=='nested':
            with db.conn.transaction():
                with pytest.raises(RuntimeError,match='own its transaction'):
                    complete()
        else:
            with pytest.raises(ValueError):
                complete()
        assert snapshot()==before
        assert not db.due_notifications(200)
    finally:
        db.close()


def test_notification_suppression_stale_snapshot_preserves_new_decision(tmp_path):
    from netconfig import notification_receipts as receipts
    db=Database(str(tmp_path/'suppression.db'))
    try:
        row=db.enqueue_notification('REPORT',100,report_run_id=1)
        live=db.defer_notification(row['id'],101,200,'newer decision')
        assert receipts.suppress(SimpleNamespace(db=db),row,102,error='stale decision')==live
        assert db.list_notifications()==[live]
    finally:
        db.close()


@pytest.mark.parametrize('operation', ['enqueue', 'claim', 'renew', 'finish', 'recover', 'requeue'])
def test_local_task_nested_receipt_refused(tmp_path, operation):
    db = Database(str(tmp_path/'task.db'))
    try:
        task = db.enqueue_distributed_task('fixture', 'record', '{}', 100, replay_safe=True)
        claim = db.claim_distributed_task('fixture', 'fixture-owner', 101, 5)
        args = (task['id'], 'fixture-owner', claim['claim_token'], claim['claim_generation'])
        calls = {
            'enqueue': lambda: db.enqueue_distributed_task('fixture', 'record', '{}', 102),
            'claim': lambda: db.claim_distributed_task('fixture', 'fixture-owner', 102),
            'renew': lambda: db.renew_distributed_task(*args, 102),
            'finish': lambda: db.finish_distributed_task(task['id'], 'fixture-owner', 102, claim_token=args[2], claim_generation=args[3]),
            'recover': lambda: db.recover_expired_distributed_tasks(107),
            'requeue': lambda: db.requeue_distributed_task(task['id'], 108),
        }
        before = db.list_distributed_tasks()
        with db.conn.transaction():
            with pytest.raises(RuntimeError, match='owning transaction'):
                calls[operation]()
            assert db.list_distributed_tasks() == before
        assert db.list_distributed_tasks() == before
    finally:
        db.close()


def test_local_task_rewind_and_nonshrinking_lease(tmp_path):
    db = Database(str(tmp_path/'task.db'))
    try:
        task = db.enqueue_distributed_task('fixture','record','{}',100)
        assert db.claim_distributed_task('fixture','fixture-owner',99) is None
        claim = db.claim_distributed_task('fixture','fixture-owner',101,60)
        args = (task['id'], 'fixture-owner', claim['claim_token'], claim['claim_generation'])
        renewed = db.renew_distributed_task(*args,105,5)
        assert renewed['lease_until'] == 161
        for stamp in (104, float('nan'), float('inf')):
            with pytest.raises(ValueError):
                db.renew_distributed_task(*args,stamp)
            with pytest.raises(ValueError):
                db.finish_distributed_task(task['id'],'fixture-owner',stamp,claim_token=args[2],claim_generation=args[3])
            assert db.list_distributed_tasks() == [renewed]
    finally:
        db.close()


def test_local_task_recovery_rewind_preserves_receipt(tmp_path):
    db = Database(str(tmp_path/'task.db'))
    try:
        task = db.enqueue_distributed_task('fixture','record','{}',100,replay_safe=True)
        db.claim_distributed_task('fixture','fixture-owner',101,5)
        receipt, = db.recover_expired_distributed_tasks(107)
        with pytest.raises(ValueError,match='changed concurrently'):
            db.requeue_distributed_task(task['id'],106)
        assert db.list_distributed_tasks() == [receipt]
        assert db.recover_expired_distributed_tasks(108) == []
    finally:
        db.close()


def test_local_task_commit_receipt_not_later_read(tmp_path, monkeypatch):
    from contextlib import contextmanager
    a = Database(str(tmp_path/'task.db')); b = Database(str(tmp_path/'task.db'))
    try:
        task = a.enqueue_distributed_task('fixture','record','{}',100)
        original = a.conn.transaction
        @contextmanager
        def later_change():
            with original() as conn:
                yield conn
            # Simulate an independent local writer immediately after commit.
            with b.conn.transaction() as conn:
                conn.execute('UPDATE distributed_tasks SET result=? WHERE id=?', ('later',task['id']))
        monkeypatch.setattr(a.conn,'transaction',later_change)
        claim = a.claim_distributed_task('fixture','fixture-owner',101,5)
        assert claim['result'] != 'later'
        assert b.list_distributed_tasks()[0]['result'] == 'later'
    finally:
        a.close(); b.close()


def test_local_task_unrelated_transaction_not_adopted(tmp_path):
    a = Database(str(tmp_path/'task.db')); b = Database(str(tmp_path/'task.db'))
    try:
        a.conn.execute("INSERT INTO distributed_tasks(queue,kind,payload,state,available_ts,created_ts,updated_ts) VALUES('fixture','record','{}','PENDING',100,100,100)")
        with pytest.raises(RuntimeError, match='unrelated SQLite transaction'):
            a.claim_distributed_task('fixture','fixture-owner',101)
        assert b.list_distributed_tasks() == []
        a.conn.rollback()
        assert a.list_distributed_tasks() == []
    finally:
        a.close(); b.close()


@pytest.mark.parametrize('field,bad', [('id',9),('state','DONE'),('claim_token','different'),('claim_generation',3),('updated_ts',99),('lease_until',float('nan')),('lease_until',104)])
def test_pg_renew_refuses_inconsistent_returned_receipt(field,bad):
    from contextlib import contextmanager
    from test_r63_ha_failure_domain import Cursor
    class Raw(LockRaw):
        committed = False
        rolled_back = False
        @contextmanager
        def transaction(self):
            try:
                yield
            except BaseException:
                self.rolled_back=True
                raise
            else:
                self.committed=True
        def execute(self,sql,params=()):
            row={'id':7,'state':'CLAIMED','claimed_by':'fixture-owner','claim_token':'fixture-token','claim_generation':2,'updated_ts':100,'lease_until':160}
            row[field]=bad
            return Cursor([row],[('id',)])
    raw=Raw();db=object.__new__(PostgresDatabase);db.conn=PostgresConn(raw)
    with pytest.raises(RuntimeError,match='receipt inconsistent'):
        db.renew_distributed_task(7,'fixture-owner','fixture-token',2,100,60)
    assert raw.rolled_back and not raw.committed


@pytest.mark.parametrize('operation', ['finish','requeue'])
def test_pg_terminal_receipt_mismatch_refuses_commit(operation):
    from contextlib import contextmanager
    from test_r63_ha_failure_domain import Cursor
    class Raw(LockRaw):
        committed=False
        rolled_back=False
        @contextmanager
        def transaction(self):
            try:
                yield
            except BaseException:
                self.rolled_back=True
                raise
            else:
                self.committed=True
        def execute(self,sql,params=()):
            if 'FOR UPDATE' in sql:
                row={'id':7,'state':'RECOVERY_REQUIRED','replay_safe':1,'claim_token':'fixture-token','claim_generation':2}
            elif operation=='finish':
                row={'id':7,'state':'DONE','claimed_by':'fixture-owner','claim_token':'fixture-token','claim_generation':2,'updated_ts':100,'lease_until':None,'result':'different','error':''}
            else:
                row={'id':7,'state':'PENDING','claimed_by':'','claimed_instance':'','claim_token':'fixture-token','claim_ts':None,'lease_until':None,'claim_generation':2,'replay_safe':1,'available_ts':100,'updated_ts':100,'recovery_reason':'reviewed'}
            return Cursor([row],[('id',)])
    raw=Raw();db=object.__new__(PostgresDatabase);db.conn=PostgresConn(raw)
    with pytest.raises(RuntimeError,match='receipt inconsistent'):
        if operation=='finish':
            db.finish_distributed_task(7,'fixture-owner',100,result='expected',claim_token='fixture-token',claim_generation=2)
        else:
            db.requeue_distributed_task(7,100,'reviewed')
    assert raw.rolled_back and not raw.committed


def test_local_task_recovery_batch_rolls_back_on_second_row_error(tmp_path):
    import sqlite3
    db=Database(str(tmp_path/'task.db'))
    try:
        for _ in range(2):
            db.enqueue_distributed_task('fixture','record','{}',100)
            db.claim_distributed_task('fixture','fixture-owner',101,5)
        before=db.list_distributed_tasks()
        with db.conn.transaction() as conn:
            conn.execute("CREATE TRIGGER fixture_reject_recovery BEFORE UPDATE ON distributed_tasks WHEN NEW.id=2 AND NEW.state='RECOVERY_REQUIRED' BEGIN SELECT RAISE(ABORT,'fixture rejected'); END")
        with pytest.raises(sqlite3.IntegrityError,match='fixture rejected'):
            db.recover_expired_distributed_tasks(107)
        assert db.list_distributed_tasks()==before
    finally:
        db.close()


def _pending_receipt(task_id, params):
    queue, kind, payload, available, replay, created, updated = params
    return dict(id=task_id, queue=queue, kind=kind, payload=payload, state='PENDING',
                available_ts=available, replay_safe=replay, created_ts=created, updated_ts=updated,
                claimed_by='', claimed_instance='', claim_token='', claim_generation=0,
                attempts=0, claim_ts=None, lease_until=None, result='', error='', recovery_reason='')


@pytest.mark.parametrize('field,bad', [('id',0), ('payload','other'), ('replay_safe',1),
                                      ('claim_token','foreign'), ('updated_ts',99)])
def test_pg_enqueue_rejects_inconsistent_snapshot(field,bad):
    from contextlib import contextmanager
    from test_r63_ha_failure_domain import Cursor
    class Raw(LockRaw):
        committed=False
        rolled_back=False
        @contextmanager
        def transaction(self):
            try:
                yield
            except BaseException:
                self.rolled_back=True
                raise
            else:
                self.committed=True
        def execute(self,sql,params=()):
            row=_pending_receipt(7,params); row[field]=bad
            return Cursor([row],[('id',)])
    raw=Raw(); db=object.__new__(PostgresDatabase); db.conn=PostgresConn(raw)
    with pytest.raises(RuntimeError,match='receipt inconsistent'):
        db.enqueue_distributed_task('fixture','record','{}',100)
    assert raw.rolled_back and not raw.committed


@pytest.mark.parametrize('field,bad', [('id',9), ('lease_until',99), ('claimed_instance','other'),
                                      ('payload','other'), ('rowcount',0)])
def test_pg_claim_rejects_inconsistent_snapshot(field,bad):
    from contextlib import contextmanager
    from test_r63_ha_failure_domain import Cursor
    class Raw(LockRaw):
        committed=False
        rolled_back=False
        row=_pending_receipt(7,('fixture','record','{}',100,0,100,100))
        @contextmanager
        def transaction(self):
            try:
                yield
            except BaseException:
                self.rolled_back=True
                raise
            else:
                self.committed=True
        def execute(self,sql,params=()):
            if 'SKIP LOCKED' in sql:
                return Cursor([dict(self.row)],[('id',)])
            if sql.startswith('UPDATE'):
                worker,instance,stamp,lease,attempts,generation,token,updated,task_id=params
                self.row.update(state='CLAIMED',claimed_by=worker,claimed_instance=instance,
                                claim_ts=stamp,lease_until=lease,attempts=attempts,
                                claim_generation=generation,claim_token=token,updated_ts=updated)
                return Cursor(rowcount=bad if field=='rowcount' else 1)
            out=dict(self.row); out[field]=bad
            return Cursor([out],[('id',)])
    raw=Raw(); db=object.__new__(PostgresDatabase); db.conn=PostgresConn(raw)
    with pytest.raises(RuntimeError,match='receipt inconsistent'):
        db.claim_distributed_task('fixture','fixture-owner',101,5,instance_id='fixture-instance')
    assert raw.rolled_back and not raw.committed


@pytest.mark.parametrize('fault',['none','owner','rowcount','prior_row'])
def test_pg_recovery_preserves_exact_evidence(fault):
    from contextlib import contextmanager
    from test_r63_ha_failure_domain import Cursor
    class Raw(LockRaw):
        committed=False
        rolled_back=False
        def __init__(self):
            super().__init__(); self.rows={}
            for i in (1,2):
                row=_pending_receipt(i,('fixture','record','{}',100,0,100,100))
                row.update(state='CLAIMED',claimed_by='fixture-owner',claimed_instance='fixture-instance',
                           claim_token=f'fixture-{i}',claim_generation=1,attempts=1,claim_ts=101,lease_until=106,updated_ts=101)
                self.rows[i]=row
        @contextmanager
        def transaction(self):
            before=copy.deepcopy(self.rows)
            try:
                yield
            except BaseException:
                self.rows=before; self.rolled_back=True
                raise
            else:
                self.committed=True
        def execute(self,sql,params=()):
            if 'SKIP LOCKED' in sql:
                return Cursor([dict(r) for r in self.rows.values()],[('id',)])
            if sql.startswith('UPDATE'):
                reason,stamp,i,*_=params
                if i==2 and fault=='rowcount':
                    return Cursor(rowcount=0)
                self.rows[i].update(state='RECOVERY_REQUIRED',lease_until=None,recovery_reason=reason,updated_ts=stamp)
                if i==2 and fault=='owner':
                    self.rows[i]['claimed_by']='other'
                if i==2 and fault=='prior_row':
                    self.rows[1]['result']='other'
                return Cursor(rowcount=1)
            return Cursor([dict(self.rows[params[0]])],[('id',)])
    raw=Raw(); db=object.__new__(PostgresDatabase); db.conn=PostgresConn(raw)
    before=copy.deepcopy(raw.rows)
    if fault=='none':
        out=db.recover_expired_distributed_tasks(107)
        assert raw.committed and len(out)==2
        for r in out:
            expected=dict(before[r['id']],state='RECOVERY_REQUIRED',lease_until=None,
                          recovery_reason='worker lease expired; automatic replay disabled',updated_ts=107)
            assert r==expected
    else:
        with pytest.raises(RuntimeError,match='receipt inconsistent'):
            db.recover_expired_distributed_tasks(107)
        assert raw.rolled_back and not raw.committed and raw.rows==before


@pytest.mark.parametrize('target',[1,2])
def test_local_recovery_rolls_back_unexpected_evidence_mutation(tmp_path,target):
    db=Database(str(tmp_path/'task.db'))
    try:
        for _ in range(2):
            db.enqueue_distributed_task('fixture','record','{}',100)
            db.claim_distributed_task('fixture','fixture-owner',101,5)
        before=db.list_distributed_tasks()
        with db.conn.transaction() as conn:
            conn.execute(f"CREATE TRIGGER fixture_change_recovery AFTER UPDATE OF state ON distributed_tasks WHEN NEW.id=2 AND NEW.state='RECOVERY_REQUIRED' BEGIN UPDATE distributed_tasks SET result='other' WHERE id={target}; END")
        with pytest.raises(RuntimeError,match='receipt inconsistent'):
            db.recover_expired_distributed_tasks(107)
        assert db.list_distributed_tasks()==before
    finally:
        db.close()


@pytest.mark.parametrize('table', ['monitor_current_results', 'monitor_results'])
def test_adapter_projection_refuses_changed_observation_evidence(tmp_path, monkeypatch, table):
    from netconfig import monitor
    m=Manager(str(tmp_path/'home'))
    try:
        setup(m);dev=m.inv.get('dns-test');row=result(t=time.time()-5)
        original=monitor.normalize_results
        def drift(*args,**kwargs):
            events=original(*args,**kwargs)
            m.db.conn.execute('UPDATE '+table+' SET value=99 WHERE device=?',('dns-test',))
            return events
        monkeypatch.setattr(monitor,'normalize_results',drift)
        with pytest.raises(ValueError,match='observation evidence changed'):
            persistence._persist_storage(m,dev,[row])
        for name in ('monitor_current_results','monitor_results'):
            assert not m.db.conn.execute('SELECT * FROM '+name).fetchall()
        assert 'sample_disposition' not in row
    finally:
        m.close()


@pytest.mark.parametrize('expires', [float('inf'), 5, 10])
def test_cloud_recovery_invalid_expiry_retains_complete_queue(tmp_path,expires):
    m=Manager(str(tmp_path/'home'))
    try:
        m.db.conn.execute("INSERT INTO cloud_budget_waiters(job_id,buckets,first_ts,expires_ts) VALUES('old','[\"azure\"]',1,2)")
        m.db.conn.execute("INSERT INTO cloud_budget_waiters(job_id,buckets,first_ts,expires_ts) VALUES('invalid','[\"aws\"]',10,?)",(expires,))
        m.db.conn.commit()
        def snapshot():
            return [dict(r) for r in m.db.conn.execute('SELECT * FROM cloud_budget_waiters ORDER BY seq')]
        before=snapshot()
        assert cloud.reconcile_waiters(m,set(),now=100)=={}
        assert snapshot()==before
    finally:
        m.close()


def test_cloud_recovery_cross_row_mutation_rolls_back(tmp_path):
    m=Manager(str(tmp_path/'home'))
    try:
        for name in ('old','other'):
            m.db.conn.execute("INSERT INTO cloud_budget_waiters(job_id,buckets,first_ts,expires_ts) VALUES(?,'[\"azure\"]',1,2)",(name,))
        m.db.conn.execute("CREATE TRIGGER fixture_cloud_delete AFTER DELETE ON cloud_budget_waiters WHEN OLD.job_id='old' BEGIN DELETE FROM cloud_budget_waiters WHERE job_id='other'; END")
        m.db.conn.commit()
        def snapshot():
            return [dict(r) for r in m.db.conn.execute('SELECT * FROM cloud_budget_waiters ORDER BY seq')]
        before=snapshot()
        with pytest.raises(ValueError,match='Cloud recovery evidence changed'):
            cloud.reconcile_waiters(m,set(),now=100)
        assert snapshot()==before
    finally:
        m.close()


def test_legacy_completion_refuses_mutated_delivery_snapshot(tmp_path):
    from netconfig import notification_receipts as receipts
    db=Database(str(tmp_path/'core.db'))
    try:
        row=db.enqueue_notification('REPORT',100,report_run_id=1)
        lifecycle=SimpleNamespace(db=db,manager=SimpleNamespace(settings={}))
        admitted,_=receipts.claim_legacy(lifecycle,row,101)
        db.conn.execute("CREATE TRIGGER fixture_legacy_complete AFTER UPDATE ON notification_deliveries WHEN NEW.state='SENT' BEGIN UPDATE notification_deliveries SET report_run_id=2 WHERE id=NEW.id; END")
        db.conn.commit()
        with pytest.raises(ValueError,match='completion evidence changed'):
            receipts.complete_legacy(db,admitted,True,103)
        assert db.list_notifications()==[admitted]
        assert not db.due_notifications(200)
    finally:
        db.close()


@pytest.mark.parametrize('drift', ['projection','journal','delivery'])
def test_recipient_completion_refuses_post_write_drift(tmp_path,monkeypatch,drift):
    from netconfig import notification_receipts as receipts
    db=Database(str(tmp_path/'receipt.db'))
    try:
        row=db.enqueue_notification('REPORT',100,report_run_id=1)
        ident=row['id'];address='fixture@example.test'
        admitted=db.update_notification(ident,'FAILED',1,101,error='SMTP attempt admitted; submission outcome unknown until receipt')
        db.conn.execute("INSERT INTO notification_recipient_receipts(delivery_id,recipient,ordinal,route_digest,state,attempts,attempted_ts) VALUES(?,?,0,'fixture','UNKNOWN',1,101)",(ident,address))
        db.conn.execute("INSERT INTO notification_recipient_attempts(delivery_id,recipient,attempt,admitted_ts,state) VALUES(?,?,1,101,'UNKNOWN')",(ident,address))
        db.conn.commit()
        tables=('notification_deliveries','notification_recipient_receipts','notification_recipient_attempts','audit')
        def snapshot():
            return [[dict(r) for r in db.conn.execute('SELECT * FROM '+t)] for t in tables]
        before=snapshot();original=db.audit
        def corrupt(*args,**kwargs):
            original(*args,**kwargs)
            sql={'projection':"UPDATE notification_recipient_receipts SET route_digest='changed' WHERE delivery_id=?",'journal':"UPDATE notification_recipient_attempts SET state='UNKNOWN' WHERE delivery_id=?",'delivery':"UPDATE notification_deliveries SET report_run_id=2 WHERE id=?"}[drift]
            db.conn.execute(sql,(ident,))
        monkeypatch.setattr(db,'audit',corrupt)
        with pytest.raises(ValueError,match='completion evidence changed'):
            receipts.complete(SimpleNamespace(db=db),admitted,[address],{address:('ACCEPTED',None)},103,5,60,3600)
        assert snapshot()==before
        assert not db.due_notifications(200)
    finally:
        db.close()


def test_cloud_recovery_normal_expired_cleanup_commits(tmp_path):
    m=Manager(str(tmp_path/'home'))
    try:
        m.db.conn.execute("INSERT INTO cloud_budget_waiters(job_id,buckets,first_ts,expires_ts) VALUES('old','[\"azure\"]',1,2)")
        m.db.conn.commit()
        assert cloud.reconcile_waiters(m,set(),now=100)=={}
        assert not m.db.conn.execute('SELECT * FROM cloud_budget_waiters').fetchall()
    finally:
        m.close()


@pytest.mark.parametrize('fault',['marker_update','marker_reinsert','device_update'])
def test_pending_cycle_exact_evidence_rollback(tmp_path,fault):
    from test_web_ux import _device
    from test_monitor_resilience_cycle_authority import bundle
    m=Manager(str(tmp_path/'home'))
    try:
        _device(m,'sw','192.0.2.1',snmp_version='v2c');dev=m.inv.get('sw')
        persistence.persist_snmp_bundle(m,dev,bundle(time.time()-10),begin_cycle=True)
        if fault=='marker_reinsert':
            m.db.conn.execute('CREATE TRIGGER fixture_pending AFTER DELETE ON monitor_snmp_pending BEGIN INSERT INTO monitor_snmp_pending VALUES(OLD.device,OLD.cycle_id,OLD.started_ts,OLD.device_created,OLD.device_updated,OLD.credential_revision); END')
            m.db.conn.commit()
        before=dict(m.db.conn.execute('SELECT * FROM monitor_snmp_pending').fetchone())
        def project():
            m.sensors.upsert('fixture.projection',device='sw',value='99',status='OK')
            if fault=='marker_update':
                m.db.conn.execute('UPDATE monitor_snmp_pending SET started_ts=started_ts+1')
            if fault=='device_update':
                m.db.conn.execute('UPDATE devices SET updated=updated+1 WHERE name=?',('sw',))
        with pytest.raises(ValueError,match='pending evidence changed'):
            persistence.complete_snmp_cycle(m,dev,'sys-a',project)
        assert dict(m.db.conn.execute('SELECT * FROM monitor_snmp_pending').fetchone())==before
        assert not m.sensors.list(sensor_type='fixture.projection')
        assert m.inv.get('sw')['updated']==dev['updated']
    finally:
        m.close()


def test_pending_cycle_insert_drift_rolls_back(tmp_path):
    from test_web_ux import _device
    from test_monitor_resilience_cycle_authority import bundle
    m=Manager(str(tmp_path/'home'))
    try:
        _device(m,'sw','192.0.2.1',snmp_version='v2c');dev=m.inv.get('sw')
        m.db.conn.execute('CREATE TRIGGER fixture_pending AFTER INSERT ON monitor_snmp_pending BEGIN UPDATE monitor_snmp_pending SET started_ts=started_ts+1; END');m.db.conn.commit()
        with pytest.raises(ValueError,match='pending evidence changed'):
            persistence.persist_snmp_bundle(m,dev,bundle(time.time()-10),begin_cycle=True)
        assert not m.db.conn.execute('SELECT * FROM monitor_snmp_pending').fetchall()
        assert not m.db.conn.execute('SELECT * FROM monitor_skipped_receipts').fetchall()
    finally:
        m.close()


@pytest.mark.parametrize('overflow',[False,True])
def test_projection_gap_written_evidence_rollback(tmp_path,monkeypatch,overflow):
    from test_web_ux import _device
    from test_monitor_resilience_network_receipts import projection
    m=Manager(str(tmp_path/'home'))
    try:
        _device(m,'sw','192.0.2.1',snmp_version='v2c')
        monkeypatch.setattr(persistence,'history_space_available',lambda _:False)
        table='monitor_projection_gap_overflow' if overflow else 'monitor_projection_history_gaps'
        if overflow:
            monkeypatch.setattr(persistence,'MAX_PROJECTION_GAPS',1)
        m.db.conn.execute(f'CREATE TRIGGER fixture_gap AFTER INSERT ON {table} BEGIN UPDATE {table} SET scalar_skipped=scalar_skipped+1; END');m.db.conn.commit()
        with pytest.raises(ValueError,match='projection (gap|overflow) evidence changed'):
            persistence.central_aggregate_projection(m,lambda:projection(m,1))
        for t in ('monitor_projection_history_gaps','monitor_projection_gap_overflow','channel_sensors'):
            assert not m.db.conn.execute('SELECT * FROM '+t).fetchall()
        assert not m.sensors.list(sensor_type='fixture.aggregate')
    finally:
        m.close()


def test_notification_completion_retains_previous_attempts(tmp_path,monkeypatch):
    from netconfig import notification_receipts as receipts
    db=Database(str(tmp_path/'receipt.db'))
    try:
        row=db.enqueue_notification('REPORT',100,report_run_id=1);ident=row['id'];address='fixture@example.test'
        admitted=db.update_notification(ident,'FAILED',2,103,error='SMTP attempt admitted; submission outcome unknown until receipt')
        db.conn.execute("INSERT INTO notification_recipient_receipts(delivery_id,recipient,ordinal,route_digest,state,attempts,attempted_ts) VALUES(?,?,0,'fixture','UNKNOWN',2,103)",(ident,address))
        db.conn.execute("INSERT INTO notification_recipient_attempts(delivery_id,recipient,attempt,admitted_ts,state,completed_ts,smtp_code) VALUES(?,?,1,101,'RETRY',102,450)",(ident,address))
        db.conn.execute("INSERT INTO notification_recipient_attempts(delivery_id,recipient,attempt,admitted_ts,state) VALUES(?,?,2,103,'UNKNOWN')",(ident,address));db.conn.commit()
        tables=('notification_deliveries','notification_recipient_receipts','notification_recipient_attempts','audit')
        def snap():
            return [[dict(r) for r in db.conn.execute('SELECT * FROM '+t)] for t in tables]
        before=snap();original=db.audit
        def corrupt(*args,**kwargs):
            original(*args,**kwargs);db.conn.execute('UPDATE notification_recipient_attempts SET smtp_code=451 WHERE delivery_id=? AND attempt=1',(ident,))
        monkeypatch.setattr(db,'audit',corrupt)
        with pytest.raises(ValueError,match='completion evidence changed'):
            receipts.complete(SimpleNamespace(db=db),admitted,[address],{address:('ACCEPTED',None)},105,5,60,3600)
        assert snap()==before
    finally:
        db.close()


@pytest.mark.parametrize('fault',['receipt','closed_gap'])
def test_adapter_projection_preserves_gap_receipt(tmp_path,monkeypatch,fault):
    from netconfig import monitor
    m=Manager(str(tmp_path/'home'))
    try:
        setup(m);dev=m.inv.get('dns-test');stamp=time.time()-10
        monkeypatch.setattr(persistence,'history_space_available',lambda _:False)
        if fault=='closed_gap':
            persistence._persist_storage(m,dev,[result(t=stamp)])
            monkeypatch.setattr(persistence,'history_space_available',lambda _:True)
        tables=('monitor_current_results','monitor_results','monitor_history_gaps','monitor_skipped_receipts')
        def snap():
            return [[dict(r) for r in m.db.conn.execute('SELECT * FROM '+t)] for t in tables]
        before=snap();original=monitor.normalize_results
        def drift(*args,**kwargs):
            events=original(*args,**kwargs)
            if fault=='receipt':
                m.db.conn.execute("UPDATE monitor_skipped_receipts SET ts=ts+1")
            else:
                m.db.conn.execute("UPDATE monitor_history_gaps SET skipped=skipped+1")
            return events
        monkeypatch.setattr(monitor,'normalize_results',drift)
        with pytest.raises(ValueError,match='evidence changed'):
            persistence._persist_storage(m,dev,[result(t=stamp+1)])
        assert snap()==before
    finally:
        m.close()


def test_projection_gap_cross_row_drift_rolls_back(tmp_path,monkeypatch):
    from test_web_ux import _device
    from test_monitor_resilience_network_receipts import projection
    m=Manager(str(tmp_path/'home'))
    try:
        _device(m,'sw','192.0.2.1',snmp_version='v2c')
        monkeypatch.setattr(persistence,'history_space_available',lambda _:False)
        m.db.conn.execute("CREATE TRIGGER fixture_cross_gap AFTER INSERT ON monitor_projection_history_gaps WHEN NEW.device='sw' BEGIN UPDATE monitor_projection_history_gaps SET scalar_skipped=scalar_skipped+1 WHERE device=''; END");m.db.conn.commit()
        with pytest.raises(ValueError,match='projection gap evidence changed'):
            persistence.central_aggregate_projection(m,lambda:projection(m,1))
        assert not m.db.conn.execute('SELECT * FROM monitor_projection_history_gaps').fetchall()
        assert not m.sensors.list(sensor_type='fixture.aggregate')
    finally:
        m.close()

@pytest.mark.parametrize('field,value',[('sysname','wrong'),('last_polled',1)])
def test_snmp_raw_facts_atomic_integrity(tmp_path,field,value):
    from test_web_ux import _device
    from test_monitor_resilience_cycle_authority import bundle
    m=Manager(str(tmp_path/'home'))
    try:
        _device(m,'sw','192.0.2.1',snmp_version='v2c');dev=m.inv.get('sw')
        # Fixed fixture columns; no external acquisition.
        m.db.conn.execute(f"CREATE TRIGGER fixture_facts AFTER INSERT ON device_facts BEGIN UPDATE device_facts SET {field}={repr(value)}; END")
        m.db.conn.commit()
        with pytest.raises(ValueError,match='raw evidence changed'):
            persistence.persist_snmp_bundle(m,dev,bundle(time.time()-10))
        assert m.inv.get_facts('sw') is None
        assert not m.db.conn.execute('SELECT * FROM monitor_current_results').fetchall()
    finally:
        m.close()


@pytest.mark.parametrize('table,column',['device_facts:sysname'.split(':'),'monitor_current_results:detail'.split(':')])
def test_snmp_projection_raw_evidence_rollback(tmp_path,table,column):
    from test_web_ux import _device
    from test_monitor_resilience_cycle_authority import bundle
    m=Manager(str(tmp_path/'home'))
    try:
        _device(m,'sw','192.0.2.1',snmp_version='v2c');dev=m.inv.get('sw')
        persistence.persist_snmp_bundle(m,dev,bundle(time.time()-10),begin_cycle=True)
        before=[dict(r) for r in m.db.conn.execute(f'SELECT * FROM {table}')]
        def project():
            m.db.conn.execute(f"UPDATE {table} SET {column}='changed' WHERE device='sw'")
        with pytest.raises(ValueError,match='projection raw evidence changed'):
            persistence.complete_snmp_cycle(m,dev,'sys-a',project)
        assert [dict(r) for r in m.db.conn.execute(f'SELECT * FROM {table}')]==before
        assert persistence.pending_snmp_cycle(m,'sw')
    finally:
        m.close()


def test_notification_suppression_preserves_history(tmp_path):
    from netconfig import notification_receipts as receipts
    db=Database(str(tmp_path/'receipt.db'))
    try:
        row=db.enqueue_notification('REPORT',100,report_run_id=1);ident=row['id'];address='fixture@example.test'
        row=db.update_notification(ident,'RETRY',1,102,next_attempt_ts=200,error='fixture')
        db.conn.execute("INSERT INTO notification_recipient_receipts(delivery_id,recipient,ordinal,route_digest,state,attempts,attempted_ts) VALUES(?,?,0,'fixture','RETRY',1,101)",(ident,address))
        db.conn.execute("INSERT INTO notification_recipient_attempts(delivery_id,recipient,attempt,admitted_ts,state,completed_ts,smtp_code) VALUES(?,?,1,101,'RETRY',102,450)",(ident,address));db.conn.commit()
        db.conn.execute("CREATE TRIGGER fixture_history AFTER UPDATE ON notification_deliveries BEGIN UPDATE notification_recipient_attempts SET smtp_code=451; END");db.conn.commit()
        with pytest.raises(ValueError,match='suppression evidence changed'):
            receipts.suppress(SimpleNamespace(db=db),row,103,error='fixture suppression')
        assert db.conn.execute('SELECT state FROM notification_recipient_receipts').fetchone()[0]=='RETRY'
        assert db.conn.execute('SELECT smtp_code FROM notification_recipient_attempts').fetchone()[0]==450
        assert dict(db.conn.execute('SELECT * FROM notification_deliveries').fetchone())==row
        db.conn.execute('DROP TRIGGER fixture_history');db.conn.commit()
        assert receipts.suppress(SimpleNamespace(db=db),row,103,error='fixture suppression')['state']=='SUPPRESSED'
        assert db.conn.execute('SELECT state FROM notification_recipient_receipts').fetchone()[0]=='SUPPRESSED'
        assert db.conn.execute('SELECT smtp_code FROM notification_recipient_attempts').fetchone()[0]==450
    finally:
        db.close()


def test_cloud_recovery_preserves_cooldown_evidence(tmp_path):
    m=Manager(str(tmp_path/'home'))
    try:
        m.db.conn.execute("INSERT INTO cloud_read_budget(provider,next_ts) VALUES('azure',500)")
        m.db.conn.execute("INSERT INTO cloud_budget_waiters(job_id,buckets,first_ts,expires_ts) VALUES('old','[\"azure\"]',1,2)")
        m.db.conn.execute("CREATE TRIGGER fixture_cooldown AFTER DELETE ON cloud_budget_waiters BEGIN UPDATE cloud_read_budget SET next_ts=0; END");m.db.conn.commit()
        with pytest.raises(ValueError,match='Cloud recovery evidence changed'):
            cloud.reconcile_waiters(m,set(),now=100)
        assert m.db.conn.execute('SELECT next_ts FROM cloud_read_budget').fetchone()[0]==500
        assert m.db.conn.execute('SELECT job_id FROM cloud_budget_waiters').fetchone()[0]=='old'
    finally:
        m.close()


@pytest.mark.parametrize('category,table,column',[
    ('vendor','mib_values','value'),
    ('network_tables','arp_entries','mac'),
    ('network_tables','vlan_fdb','status'),
    ('lldp','l2_neighbors','port_desc'),
])
def test_extra_raw_write_drift_rollback(tmp_path,category,table,column):
    from test_web_ux import _device
    from test_monitor_resilience_network_receipts import pair,neighbor
    m=Manager(str(tmp_path/'home'))
    try:
        _device(m,'sw','192.0.2.1',snmp_version='v2c');dev=m.inv.get('sw')
        payload={'vendor':{'entries':[{'oid':'fixture','name':'fixture','value':'7'}],'roots':1,'error':''},
                 'network_tables':pair(),'lldp':neighbor('lldp')}[category]
        m.db.conn.execute(f"CREATE TRIGGER fixture_raw AFTER INSERT ON {table} BEGIN UPDATE {table} SET {column}='changed'; END");m.db.conn.commit()
        with pytest.raises(ValueError,match='raw evidence changed'):
            persistence.persist_snmp_raw(m,dev,category,payload,observed_at=time.time()-10,sample_token='fixture')
        for name in (table,'monitor_current_results','monitor_skipped_receipts'):
            assert not m.db.conn.execute('SELECT * FROM '+name).fetchall()
        m.db.conn.execute('DROP TRIGGER fixture_raw');m.db.conn.commit()
        assert persistence.persist_snmp_raw(m,dev,category,payload,observed_at=time.time()-9,sample_token='fixture') is True
    finally:
        m.close()


@pytest.mark.parametrize('table,column',[('mib_values','value'),('ip_neighbors','mac'),('l2_neighbors','port_desc')])
def test_extra_raw_projection_drift_rollback(tmp_path,table,column):
    from test_web_ux import _device
    from test_monitor_resilience_cycle_authority import bundle
    from test_monitor_resilience_network_receipts import pair,neighbor
    m=Manager(str(tmp_path/'home'))
    try:
        _device(m,'sw','192.0.2.1',snmp_version='v2c');dev=m.inv.get('sw');stamp=time.time()-10
        samples=bundle(stamp)+[('vendor',{'entries':[{'oid':'fixture','value':'7'}],'roots':1,'error':''},stamp,'vendor-a',None),
                              ('network_tables',pair(),stamp,'network-a',None),('lldp',neighbor('lldp'),stamp,'lldp-a',None)]
        persistence.persist_snmp_bundle(m,dev,samples,begin_cycle=True)
        before=[dict(r) for r in m.db.conn.execute('SELECT * FROM '+table)]
        def project():
            m.db.conn.execute(f"UPDATE {table} SET {column}='changed' WHERE device='sw'")
        with pytest.raises(ValueError,match='projection raw evidence changed'):
            persistence.complete_snmp_cycle(m,dev,'sys-a',project)
        assert [dict(r) for r in m.db.conn.execute('SELECT * FROM '+table)]==before
        assert persistence.pending_snmp_cycle(m,'sw')
        persistence.complete_snmp_cycle(m,dev,'sys-a',lambda:None)
        assert not persistence.pending_snmp_cycle(m,'sw')
    finally:
        m.close()


def test_notification_suppression_refuses_older_clock(tmp_path):
    from netconfig import notification_receipts as receipts
    db=Database(str(tmp_path/'receipt.db'))
    try:
        row=db.enqueue_notification('REPORT',100,report_run_id=1)
        row=db.update_notification(row['id'],'RETRY',1,105,next_attempt_ts=200,error='fixture')
        with pytest.raises(ValueError,match='suppression clock'):
            receipts.suppress(SimpleNamespace(db=db),row,104,error='fixture suppression')
        assert dict(db.conn.execute('SELECT * FROM notification_deliveries').fetchone())==row
        assert receipts.suppress(SimpleNamespace(db=db),row,106,error='fixture suppression')['state']=='SUPPRESSED'
    finally:
        db.close()


def test_notification_suppression_rechecks_live_delivery(tmp_path,monkeypatch):
    from netconfig import notification_receipts as receipts
    db=Database(str(tmp_path/'receipt.db'))
    try:
        row=db.enqueue_notification('REPORT',100,report_run_id=1)
        original=db.update_notification
        def drift(*args,**kwargs):
            saved=original(*args,**kwargs)
            db.conn.execute("UPDATE notification_deliveries SET last_error='changed' WHERE id=?",(row['id'],))
            return saved
        monkeypatch.setattr(db,'update_notification',drift)
        with pytest.raises(ValueError,match='suppression evidence changed'):
            receipts.suppress(SimpleNamespace(db=db),row,101,error='fixture suppression')
        assert dict(db.conn.execute('SELECT * FROM notification_deliveries').fetchone())==row
    finally:
        db.close()


@pytest.mark.parametrize('phase',['later_category','pending_insert'])
def test_bundle_cross_category_atomic_rollback(tmp_path,phase):
    from test_web_ux import _device
    from test_monitor_resilience_cycle_authority import bundle
    m=Manager(str(tmp_path/'home'))
    try:
        _device(m,'sw','192.0.2.1',snmp_version='v2c');dev=m.inv.get('sw')
        stamp=time.time()-10
        samples=bundle(stamp)
        tables=('device_facts','topology_device_identity','monitor_current_results','monitor_skipped_receipts','monitor_snmp_pending')
        def snapshot():
            return [list(map(dict,m.db.conn.execute('SELECT * FROM '+t).fetchall())) for t in tables]
        before=snapshot()
        table='topology_device_identity' if phase=='later_category' else 'monitor_snmp_pending'
        m.db.conn.execute(f"CREATE TRIGGER fixture_bundle AFTER INSERT ON {table} BEGIN UPDATE device_facts SET sysname='changed' WHERE device='sw'; END")
        m.db.conn.commit()
        with pytest.raises(ValueError,match='cross-category bundle evidence changed'):
            persistence.persist_snmp_bundle(m,dev,samples,begin_cycle=True)
        assert snapshot()==before
        m.db.conn.execute('DROP TRIGGER fixture_bundle');m.db.conn.commit()
        assert persistence.persist_snmp_bundle(m,dev,samples,begin_cycle=True)==[True,True]
        assert persistence.persist_snmp_bundle(m,dev,samples,begin_cycle=True)==[None,None]
    finally:
        m.close()


def test_bundle_does_not_change_retained_other_category(tmp_path):
    from test_web_ux import _device
    from test_monitor_resilience_network_receipts import neighbor
    m=Manager(str(tmp_path/'home'))
    try:
        _device(m,'sw','192.0.2.1',snmp_version='v2c');dev=m.inv.get('sw');stamp=time.time()-20
        persistence.persist_snmp_raw(m,dev,'lldp',neighbor('lldp'),observed_at=stamp,sample_token='old-lldp')
        before=persistence._snmp_projection_evidence(m.db.conn,'sw')
        m.db.conn.execute("CREATE TRIGGER fixture_other AFTER INSERT ON device_facts BEGIN UPDATE l2_neighbors SET port_desc='changed'; END");m.db.conn.commit()
        sample=('system',{'reachable':True,'sysname':'fixture'},stamp+1,'sys-new',None)
        with pytest.raises(ValueError,match='cross-category bundle evidence changed'):
            persistence.persist_snmp_bundle(m,dev,[sample])
        assert persistence._snmp_projection_evidence(m.db.conn,'sw')==before
    finally:
        m.close()


def test_bundle_allows_existing_shared_topology_interface_scope(tmp_path):
    from test_web_ux import _device
    m=Manager(str(tmp_path/'home'))
    try:
        _device(m,'sw','192.0.2.1',snmp_version='v2c');dev=m.inv.get('sw');stamp=time.time()-20
        samples=[('system',{'reachable':True,'sysname':'fixture'},stamp,'sys-a',None),
                 ('topology',{'identity':{'sys_name':'fixture'},'interfaces':[{'ifindex':'1','name':'old'}]},stamp+1,'top-a',None),
                 ('interfaces',[{'ifindex':'1','name':'new','descr':'new','speed':1000}],stamp+2,'if-a',None)]
        result=persistence.persist_snmp_bundle(m,dev,samples,begin_cycle=True)
        assert result[:2]==[True,True] and result[2] is not None
        assert m.db.get_topology_interfaces('sw')[0]['ifname']=='new'
        persistence.complete_snmp_cycle(m,dev,'sys-a',lambda:None)
    finally:
        m.close()


@pytest.mark.parametrize('fault',['clock','write'])
def test_legacy_terminal_recovery_integrity(tmp_path,fault):
    from netconfig import notification_receipts as receipts
    db=Database(str(tmp_path/'receipt.db'))
    try:
        row=db.enqueue_notification('REPORT',100,report_run_id=1)
        row=db.update_notification(row['id'],'RETRY',1,105,next_attempt_ts=103,error='fixture')
        lifecycle=SimpleNamespace(db=db,manager=SimpleNamespace(settings={}))
        if fault=='write':
            db.conn.execute("CREATE TRIGGER fixture_recovery AFTER UPDATE ON notification_deliveries BEGIN UPDATE notification_deliveries SET report_run_id=2; END");db.conn.commit()
        with pytest.raises(ValueError,match='SMTP recovery'):
            receipts.claim_legacy(lifecycle,row,104 if fault=='clock' else 106)
        assert dict(db.conn.execute('SELECT * FROM notification_deliveries WHERE id=?',(row['id'],)).fetchone())==row
        if fault=='write':
            db.conn.execute('DROP TRIGGER fixture_recovery');db.conn.commit()
        admitted,terminal=receipts.claim_legacy(lifecycle,row,106)
        assert admitted is None and terminal['state']=='FAILED' and terminal['attempts']==1 and terminal['last_error']==receipts.LEGACY_UNKNOWN
    finally:
        db.close()


@pytest.mark.parametrize('fault',['candidate_queue','candidate_cooldown','later_retired'])
def test_cloud_recovery_batch_evaluation_preserves_evidence(tmp_path,monkeypatch,fault):
    from netconfig import site_collectors
    m=Manager(str(tmp_path/'home'))
    try:
        conn=m.db.conn
        conn.execute("INSERT INTO cloud_read_budget(provider,next_ts) VALUES('azure',500)")
        for name in ('old-a','old-b'):
            conn.execute("INSERT INTO cloud_budget_waiters(job_id,buckets,first_ts,expires_ts) VALUES(?,'[\"azure\"]',1,2)",(name,))
        conn.commit()
        def snapshot():
            return [list(map(dict,conn.execute('SELECT * FROM '+table).fetchall())) for table in ('cloud_budget_waiters','cloud_read_budget')]
        before=snapshot()
        original=site_collectors.assigned_devices
        if fault=='later_retired':
            conn.execute("CREATE TRIGGER fixture_retire AFTER DELETE ON cloud_budget_waiters WHEN OLD.job_id='old-a' BEGIN UPDATE cloud_budget_waiters SET expires_ts=3 WHERE job_id='old-b'; END");conn.commit()
        else:
            def changed(manager):
                answer=original(manager)
                if fault=='candidate_queue':
                    conn.execute("UPDATE cloud_budget_waiters SET expires_ts=3 WHERE job_id='old-b'")
                else:
                    conn.execute("UPDATE cloud_read_budget SET next_ts=0")
                return answer
            monkeypatch.setattr(site_collectors,'assigned_devices',changed)
        with pytest.raises(ValueError,match='Cloud recovery evidence changed'):
            cloud.reconcile_waiters(m,set(),now=100)
        assert snapshot()==before
        monkeypatch.setattr(site_collectors,'assigned_devices',original)
        if fault=='later_retired':
            conn.execute('DROP TRIGGER fixture_retire');conn.commit()
        assert cloud.reconcile_waiters(m,set(),now=100)=={}
        assert not conn.execute('SELECT * FROM cloud_budget_waiters').fetchall()
        assert conn.execute('SELECT next_ts FROM cloud_read_budget').fetchone()[0]==500
    finally:
        m.close()


@pytest.mark.parametrize('branch,projection,terminal',[
    ('revoked','SUPPRESSED','SUPPRESSED'),
    ('invalid','SUPPRESSED','FAILED'),
    ('exhausted','EXHAUSTED','FAILED'),
    ('route','SUPPRESSED','FAILED'),
    ('no_retry','ACCEPTED','FAILED'),
    ('legacy',None,'FAILED'),
])
def test_terminal_receipt_recovery_preserves_history(tmp_path,monkeypatch,branch,projection,terminal):
    from netconfig import notification_receipts as receipts
    raw, settings = _policy_config(monkeypatch)
    monkeypatch.delenv(policy.WEB_ENV)
    monkeypatch.setenv(policy.ENV,json.dumps(dict(json.loads(raw),recipient_receipts=branch!='revoked')))
    db=Database(str(tmp_path/'terminal.db'))
    try:
        row=db.enqueue_notification('REPORT',100,report_run_id=1);ident=row['id']
        row=db.update_notification(ident,'RETRY',1,105,next_attempt_ts=103,error='fixture')
        route=dict(settings,smtp_to='a@example.test')
        address='a@example.test'
        if branch!='legacy':
            db.conn.execute('INSERT INTO notification_recipient_receipts(delivery_id,recipient,ordinal,route_digest,state,attempts,attempted_ts) VALUES(?,?,0,?,?,?,101)',
                            (ident,address,'changed' if branch=='route' else receipts._route(route),'ACCEPTED' if branch=='no_retry' else 'RETRY',2 if branch=='invalid' else 1))
            db.conn.execute("INSERT INTO notification_recipient_attempts(delivery_id,recipient,attempt,admitted_ts,state,completed_ts,smtp_code) VALUES(?,?,1,101,'RETRY',105,450)",(ident,address))
        db.conn.commit()
        lifecycle=SimpleNamespace(db=db,manager=SimpleNamespace(settings=settings))
        tables=('notification_deliveries','notification_recipient_receipts','notification_recipient_attempts')
        def snapshot():
            return [list(map(dict,db.conn.execute('SELECT * FROM '+table).fetchall())) for table in tables]
        before=snapshot()
        # The terminal decision is due but the supplied clock precedes the last attempt.
        with pytest.raises(ValueError,match='terminal recovery clock'):
            receipts.claim(lifecycle,row,route,104,True,max_attempts=1 if branch=='exhausted' else 32)
        assert snapshot()==before
        # A successful SQL statement may still damage prior evidence through a trigger.
        sql="UPDATE notification_deliveries SET report_run_id=2 WHERE id=NEW.id;" if branch=='legacy' else "UPDATE notification_recipient_attempts SET smtp_code=451 WHERE delivery_id=NEW.id;"
        db.conn.execute('CREATE TRIGGER fixture_terminal AFTER UPDATE ON notification_deliveries BEGIN '+sql+' END');db.conn.commit()
        with pytest.raises(ValueError,match='terminal recovery evidence changed'):
            receipts.claim(lifecycle,row,route,106,True,max_attempts=1 if branch=='exhausted' else 32)
        assert snapshot()==before
        db.conn.execute('DROP TRIGGER fixture_terminal');db.conn.commit()
        pending,saved=receipts.claim(lifecycle,row,route,106,True,max_attempts=1 if branch=='exhausted' else 32)
        assert pending==[] and saved['state']==terminal and saved['attempts']==1
        after=snapshot()
        assert after[2]==before[2]
        assert after[1]==([dict(before[1][0],state=projection)] if projection else [])
        assert not db.due_notifications(200)
    finally:
        db.close()
