"""Original Group 3 native contracts, only in the existing disposable PG tier."""
import copy
import json
import multiprocessing as mp
import os
import time
from types import SimpleNamespace

import pytest
from test_postgres_core_live import isolated_schema, _db_in_schema  # noqa: F401

pytestmark = pytest.mark.skipif(os.environ.get('NETCONFIG_INTEGRATION')!='1',reason='explicit existing disposable PostgreSQL integration tier required')


def _compete(params,schema,stamp,row,barrier,queue):
    import psycopg
    from psycopg.rows import dict_row
    from netconfig.postgres_core import PostgresConn
    from netconfig.db import Database
    from netconfig.cloud_read_adapter import reserve_budget,BudgetExhausted
    from netconfig.notification_receipts import claim_legacy
    raw=psycopg.connect(**params,options=f'-c search_path={schema}',autocommit=True,row_factory=dict_row)
    db=object.__new__(Database);db.conn=PostgresConn(raw)
    try:
        raw.execute("SET statement_timeout='5s'")
        barrier.wait(timeout=10)
        try:
            reserve_budget(db.conn,['azure','microsoft_identity'],stamp)
        except BudgetExhausted:
            budget='deferred'
        else:
            budget='admitted'
        admitted,_=claim_legacy(SimpleNamespace(db=db,manager=SimpleNamespace(settings={})),row,stamp)
        queue.put((budget,bool(admitted)))
    finally:
        raw.close()


def test_two_native_processes_budget_and_legacy_smtp_claim(isolated_schema):
    params,schema=isolated_schema;db=_db_in_schema(params,schema);stamp=time.time()
    ctx=mp.get_context('spawn');barrier=ctx.Barrier(2);queue=ctx.Queue()
    row=db.enqueue_notification('REPORT',stamp,report_run_id=1)
    children=[ctx.Process(target=_compete,args=(params,schema,stamp,row,barrier,queue)) for _ in range(2)]
    try:
        for p in children:
            p.start()
        results=[queue.get(timeout=20) for _ in children]
        assert sorted(r[0] for r in results)==['admitted','deferred']
        assert sum(r[1] for r in results)==1
        for p in children:
            p.join(5);assert p.exitcode==0
        assert db.due_notifications(stamp+1)==[]
        from netconfig.notification_receipts import LEGACY_ADMITTED
        assert db.list_notifications()[0]['last_error']==LEGACY_ADMITTED
        # DB-only FIFO and exact distributed claim on two real connections.
        from test_problem3_shared_authority import _fifo
        db.conn.execute('DELETE FROM cloud_read_budget')
        _fifo(db.conn, stamp+100)
        peer=_db_in_schema(params,schema)
        try:
            task=db.enqueue_distributed_task('problem3-native','fixture','{}',stamp)
            claim=db.claim_distributed_task('problem3-native','a',stamp,5,instance_id='a1')
            assert claim['id']==task['id'] and claim['claim_token'] and claim['claim_generation']==1
            assert peer.claim_distributed_task('problem3-native','b',stamp,5) is None
            renewed=db.renew_distributed_task(task['id'],'a',claim['claim_token'],claim['claim_generation'],stamp+1,5)
            assert renewed['lease_until']>=stamp+6
            assert peer.acquire_monitor_device('fixture-device') is not None
            assert db.acquire_monitor_device('fixture-device') is None
            recovered=peer.recover_expired_distributed_tasks(stamp+7)
            assert any(r['id']==task['id'] and r['state']=='RECOVERY_REQUIRED' for r in recovered)
            with pytest.raises(ValueError):
                db.finish_distributed_task(task['id'],'a',stamp+7,claim_token=claim['claim_token'],claim_generation=claim['claim_generation'])
        finally:
            peer.close()
    finally:
        for p in children:
            if p.is_alive():
                p.terminate();p.join(3)
        queue.close();db.close()


def test_native_central_current_raw_and_rollback(isolated_schema,tmp_path,monkeypatch):
    from netconfig.manager import Manager
    from netconfig import monitor
    from test_web_ux import _device
    params,schema=isolated_schema
    monkeypatch.setattr('netconfig.postgres_core.build_core_database',lambda *a,**k:_db_in_schema(params,schema))
    monkeypatch.setenv('NETCONFIG_NODE_ID','group3-contract-fixture')
    m=Manager(str(tmp_path/'home'))
    try:
        _device(m,'app','192.0.2.1',device_type='system',monitor_ports='tcp/25')
        dev=m.inv.get('app');stamp=time.time()-5
        row=dict(kind='port',target='tcp/25',status='open',value=1,observed_at=stamp)
        monitor.persist_results(m,dev,[row]);assert row['sample_disposition']=='saved'
        before=m.db.latest_monitor_results('app',[('port','tcp/25')])[('port','tcp/25')]
        assert before['quality']=='valid' and before['sample_id']
        assert monitor.persist_results(m,dev,[copy.deepcopy(row)])==[]
        with pytest.raises(ValueError):
            monitor.persist_results(m,dev,[dict(row,status='closed')])
        original=m.sensors.upsert
        def fail(*a,**kw):
            original(*a,**kw);raise RuntimeError('projection failure')
        monkeypatch.setattr(m.sensors,'upsert',fail)
        with pytest.raises(RuntimeError,match='projection failure'):
            monitor.persist_results(m,dev,[dict(kind='port',target='tcp/25',status='closed',value=None,observed_at=stamp+1)])
        assert m.db.latest_monitor_results('app',[('port','tcp/25')])[('port','tcp/25')]==before
        assert m.db.conn.execute('SELECT COUNT(*) AS n FROM monitor_results').fetchone()['n']==1
        # Restore fixture fault injection before the internal adapter storage path.
        monkeypatch.setattr(m.sensors,'upsert',original)
        from netconfig import monitor_persistence as persistence
        from test_parity04_dns_system_resolver import setup,result
        setup(m); dnsdev=m.inv.get('dns-test'); dnsrow=result(t=time.time()-5)
        # DNS is verified on PostgreSQL: the public path saves it.
        monitor.persist_results(m,dnsdev,[dnsrow])
        assert dnsrow['sample_disposition']=='saved'
        assert persistence._persist_storage(m,dnsdev,[copy.deepcopy(dnsrow)])==[]
        assert m.db.latest_monitor_results('dns-test',[('dns','dns/a')])[('dns','dns/a')]['status']=='match'
        assert m.channels.for_device('dns-test','application.dns_answer','dns/a')['values']['availability']=='up'
        from netconfig import service_channels
        assert service_channels.current(m,'dns-test','application.dns_answer','dns/a')['state']=='up'
    finally:
        m.close()


def test_native_migration_non_id_sequence_and_overflow(isolated_schema,tmp_path):
    from netconfig.db import Database
    from netconfig.postgres_core import migrate_sqlite_to_postgres
    path=str(tmp_path/'source.db');source=Database(path)
    try:
        source.conn.execute("INSERT INTO notification_policy_revisions(revision,seed_digest,body,body_digest,actor,created_ts) VALUES(99,'s','{}','b','fixture',1)")
        source.conn.execute('DELETE FROM notification_policy_revisions')
        source.conn.execute("INSERT INTO cloud_budget_waiters(seq,job_id,buckets,first_ts,expires_ts) VALUES(87,'j','[]',1,2)")
        source.conn.execute('DELETE FROM cloud_budget_waiters')
        source.conn.execute('INSERT INTO monitor_receipt_overflow VALUES(1,1,2,3)');source.conn.commit()
    finally:
        source.close()
    db=_db_in_schema(*isolated_schema)
    try:
        result=migrate_sqlite_to_postgres(path,db)
        assert result['tables']['monitor_receipt_overflow']==1
        assert db.conn.execute('SELECT omitted FROM monitor_receipt_overflow').fetchone()['omitted']==3
        revision=db.conn.execute("INSERT INTO notification_policy_revisions(seed_digest,body,body_digest,actor,created_ts) VALUES('s','{}','b','fixture',1)").lastrowid
        seq=db.conn.execute("INSERT INTO cloud_budget_waiters(job_id,buckets,first_ts,expires_ts) VALUES('j','[]',1,2)").lastrowid
        assert revision>99 and seq>87
    finally:
        db.close()


def test_native_legacy_delivery_interrupted_after_admission(isolated_schema,tmp_path,monkeypatch):
    from netconfig.manager import Manager
    from netconfig import mailer, notification_receipts as receipts
    params,schema=isolated_schema
    monkeypatch.setattr('netconfig.postgres_core.build_core_database',lambda *a,**k:_db_in_schema(params,schema))
    monkeypatch.setenv('NETCONFIG_NODE_ID','group3-smtp-fixture')
    m=Manager(str(tmp_path/'home'))
    try:
        now=time.time();m.settings['operational_notifications_enabled']=True
        # No real SMTP submission; check admission is committed before the fake transport.
        report=m.db.create_report_run(None,now,now,'DONE',now-60,now,'{}')
        row=m.db.enqueue_notification('REPORT',now,report_run_id=report['id'])
        m.db.set_report_delivery(report['id'],row['id'])
        monkeypatch.setattr(mailer,'resolve_auth',lambda _:('fixture',None))
        calls=[]
        def transport(*a,**kw):
            assert m.db.conn._transaction_depth==0
            assert m.db.due_notifications(now+1)==[]
            calls.append(True);return True,''
        monkeypatch.setattr(mailer,'send_mail',transport)
        __import__('pg_mail').route_outcome_through_send_mail(monkeypatch)
        def interrupted(*a,**kw):
            raise RuntimeError('completion interrupted')
        monkeypatch.setattr(receipts,'complete_legacy',interrupted)
        with pytest.raises(RuntimeError,match='completion interrupted'):
            m.alert_lifecycle.process_notifications(now+1)
        assert m.alert_lifecycle.process_notifications(now+2)==[] and calls==[True]
        assert m.db.list_notifications()[0]['last_error']==receipts.LEGACY_ADMITTED
        from netconfig import notification_policy as policy
        from test_problem3_shared_authority import _policy_config
        raw,settings=_policy_config(monkeypatch)
        m.settings.update(settings)
        body,stamp,*_=policy.review(m,raw)
        assert policy.save(m,body,stamp,'fixture')>0
        with pytest.raises(ValueError,match='review changed'):
            policy.save(m,body,stamp,'fixture')
        assert policy.read(m.settings,m.db.conn)==policy.parse(m.settings,body)
    finally:
        m.close()


@pytest.mark.parametrize('kind',['dns','ntp','sql_health','vcenter','hyperv','azure_health','mail','ldap','script','k8s','radius','http_content'])
def test_native_verified_adapter_saves_replays_and_goes_down(isolated_schema,tmp_path,monkeypatch,kind):
    """Verified adapters use the normal save path and Channel state on PostgreSQL."""
    from netconfig.manager import Manager
    from netconfig import monitor, service_channels
    params,schema=isolated_schema
    monkeypatch.setattr('netconfig.postgres_core.build_core_database',lambda *a,**k:_db_in_schema(params,schema))
    monkeypatch.setenv('NETCONFIG_NODE_ID','adapter-contract-fixture')
    monkeypatch.setenv('NETCONFIG_SQL_HEALTH_BINDINGS','{"NC_HEALTH_TEST":"192.0.2.7"}')
    m=Manager(str(tmp_path/'home'))
    try:
        stamp=time.time()-10
        if kind=='dns':
            import test_parity04_dns_system_resolver as fx; fx.setup(m); name='dns-test'
            up,down=fx.result('match',stamp),fx.result('mismatch',stamp+5)
        elif kind=='ntp':
            import test_parity04_ntp_adapter as fx; fx.setup(m); name='ntp-test'
            up,down=fx.result(20.,stamp),fx.result(500.,stamp+5)
        elif kind=='sql_health':
            import test_parity04_sql_health_adapter as fx; fx.setup(m); name='sql-test'
            up,down=fx.result('normal',stamp),fx.result('abnormal',stamp+5)
        elif kind=='vcenter':
            import test_parity04_vcenter_adapter as fx; fx.setup(m,monkeypatch); name='vc-test'
            up,down=fx.result('POWERED_ON',stamp),fx.result('POWERED_OFF',stamp+5)
        elif kind=='http_content':
            import test_adp08_http_content as fx; fx.setup(m); name='http-test'
            up,down=fx.result('match',stamp),fx.result('mismatch',stamp+5)
        elif kind=='radius':
            import test_adp17_radius_checks as fx; fx.setup(m); name='radius-test'
            up,down=fx.result('ok',stamp),fx.result('unreachable',stamp+5)
        elif kind=='k8s':
            import test_adp22_k8s_checks as fx; fx.setup(m); name='k8s-test'
            up,down=fx.result('normal',stamp),fx.result('abnormal',stamp+5)
        elif kind=='script':
            import test_adp24_script_sensors as fx; fx.setup(m); name='script-test'
            up,down=fx.result('ok',stamp),fx.result('critical',stamp+5)
        elif kind=='ldap':
            import test_adp17_ldap_checks as fx; fx.setup(m); name='ldap-test'
            up,down=fx.result('ok',stamp),fx.result('invalid_response',stamp+5)
        elif kind=='mail':
            import test_adp18_mail_checks as fx; fx.setup(m); name='mail-test'
            up,down=fx.result('ok',stamp),fx.result('rejected',stamp+5)
        elif kind=='azure_health':
            import test_parity04_azure_health as fx; fx.setup(m,monkeypatch); name=fx.DEVICE
            up,down=fx.result('Available',stamp),fx.result('Unavailable',stamp+5)
        else:
            import test_parity04_hyperv_snapshot as fx
            from netconfig import hyperv_adapter as hv
            snapdir=tmp_path/'snapshots'; snapdir.mkdir(mode=0o700)
            _,path=fx.setup(m,monkeypatch,snapdir); name='hv-test'
            # Real snapshot reader, not a hand-built result.
            fx.publish(path,fx.snapshot(state='Running',stamp=stamp)); up=hv.collect(fx.job())
            fx.publish(path,fx.snapshot(state='Off',stamp=stamp+5)); down=hv.collect(fx.job())
            assert up['status']=='normal' and down['status']=='abnormal'
        dev=m.inv.get(name)
        parent=service_channels.PARENTS[kind]; target=up['target']
        monitor.persist_results(m,dev,[up])
        assert up['sample_disposition']=='saved'
        assert service_channels.current(m,name,parent,target)['state']=='up'
        assert monitor.persist_results(m,dev,[copy.deepcopy(up)])==[]
        def raw():
            return m.db.conn.execute('SELECT COUNT(*) AS n FROM monitor_results WHERE device=?',(name,)).fetchone()['n']
        assert raw()==1
        monitor.persist_results(m,dev,[down])
        assert down['sample_disposition']=='saved' and raw()==2
        assert service_channels.current(m,name,parent,target)['state']=='down'
        assert m.db.latest_monitor_results(name,[(kind,target)])[(kind,target)]['status']==down['status']
    finally:
        m.close()


def test_native_scheduler_dispatches_and_saves_verified_adapter(isolated_schema,tmp_path,monkeypatch):
    """A PostgreSQL scheduler round runs a DNS check and saves its result."""
    from netconfig.manager import Manager
    from netconfig import monitor_schedule, service_channels
    import test_parity04_dns_system_resolver as fx
    params,schema=isolated_schema
    monkeypatch.setattr('netconfig.postgres_core.build_core_database',lambda *a,**k:_db_in_schema(params,schema))
    monkeypatch.setenv('NETCONFIG_NODE_ID','adapter-scheduler-fixture')
    m=Manager(str(tmp_path/'home'))
    calls=[]
    class Worker:
        expired=False
        def __init__(self,job):
            self.job=job;self.finished=False;calls.append(job)
        def done(self):
            return self.finished
        def result(self):
            return [fx.result('match')]
        def stop(self):
            self.finished=True
    try:
        fx.setup(m)
        assert m.scheduler_leader('monitor-poller')
        schedule=monitor_schedule.MonitorSchedule(m,60,process_factory=Worker)
        try:
            schedule.bind_postgres_leadership()
            schedule.tick()
            assert [c['kind'] for c in calls]==['dns'], schedule.status
            next(iter(schedule.active.values()))[1].finished=True
            schedule.tick()
            assert schedule.status['completed']==1, schedule.status
        finally:
            schedule.close()
        assert service_channels.current(m,'dns-test',fx.KIND,fx.TARGET)['state']=='up'
    finally:
        m.close()


def test_native_cloud_manual_intent_survives_restart_and_runs_once(isolated_schema,tmp_path,monkeypatch):
    """Queued manual cloud read on PostgreSQL: restart, one dispatch, saved, queue cleared."""
    from netconfig.manager import Manager
    from netconfig import cloud_read_adapter as cloud, monitor_schedule as sched
    from test_monitor_resilience_manual_claims import configured, queue, open_budget, FakeProcess
    params,schema=isolated_schema
    monkeypatch.setattr('netconfig.postgres_core.build_core_database',lambda *a,**k:_db_in_schema(params,schema))
    monkeypatch.setenv('NETCONFIG_NODE_ID','cloud-intent-fixture')
    def count(mgr,table):
        return mgr.db.conn.execute('SELECT COUNT(*) AS n FROM '+table).fetchone()['n']
    m=Manager(str(tmp_path/'home'))
    try:
        job=configured(m,monkeypatch); cloud.reserve(m,job); queue(m,job)
        row=m.db.conn.execute('SELECT * FROM cloud_budget_waiters').fetchone()
        assert row['manual_requested']==1
    finally:
        m.close()
    other=Manager(str(tmp_path/'home'));other.unlock_vault('fixture-master-password')
    other.settings['monitor_poll_interval']=0;open_budget(other)
    FakeProcess.calls=[]
    assert other.scheduler_leader('monitor-poller')
    s=sched.MonitorSchedule(other,60,clock=lambda:0,process_factory=FakeProcess)
    try:
        s.bind_postgres_leadership()
        s.tick(legacy=False);assert FakeProcess.calls==[job['key']], s.status
        s.tick(legacy=False);assert count(other,'monitor_results')==1 and not s.active, s.status
        s.tick(legacy=False);assert FakeProcess.calls==[job['key']] and count(other,'cloud_budget_waiters')==0
    finally:
        s.close();other.close()


def test_native_cloud_expired_intent_is_cancelled(isolated_schema,tmp_path,monkeypatch):
    from netconfig.manager import Manager
    from netconfig import cloud_read_adapter as cloud
    from test_monitor_resilience_manual_claims import configured, queue
    params,schema=isolated_schema
    monkeypatch.setattr('netconfig.postgres_core.build_core_database',lambda *a,**k:_db_in_schema(params,schema))
    monkeypatch.setenv('NETCONFIG_NODE_ID','cloud-expiry-fixture')
    m=Manager(str(tmp_path/'home'))
    try:
        job=configured(m,monkeypatch); cloud.reserve(m,job); queue(m,job)
        row=m.db.conn.execute('SELECT first_ts,expires_ts FROM cloud_budget_waiters').fetchone()
        assert cloud.reconcile_waiters(m,set(),now=row['expires_ts']+1)=={}
        assert m.db.conn.execute('SELECT COUNT(*) AS n FROM cloud_budget_waiters').fetchone()['n']==0
        assert m.db.conn.execute('SELECT COUNT(*) AS n FROM monitor_results').fetchone()['n']==0
    finally:
        m.close()


def _policy_save_race(params,schema,seed,body,settings,stamp,barrier,queue):
    import os
    from netconfig import notification_policy as policy
    from netconfig.postgres_core import PostgresConn
    from netconfig.db import Database
    import psycopg
    from psycopg.rows import dict_row
    os.environ[policy.ENV]=seed; os.environ[policy.WEB_ENV]='1'
    conn=psycopg.connect(**params,options=f'-c search_path={schema}',autocommit=True,row_factory=dict_row)
    db=object.__new__(Database);db.conn=PostgresConn(conn)
    try:
        barrier.wait(timeout=10)
        try:
            queue.put(('saved',policy.save(SimpleNamespace(db=db,settings=settings),body,stamp,'racer')))
        except ValueError as exc:
            queue.put(('refused',str(exc)))
    finally:
        conn.close()


def test_native_policy_two_processes_same_review_one_save(isolated_schema,monkeypatch):
    """Compare-and-save across two PostgreSQL connections: exactly one revision."""
    from netconfig import notification_policy as policy
    from test_problem3_shared_authority import _policy_config
    params,schema=isolated_schema
    raw,settings=_policy_config(monkeypatch)
    db=_db_in_schema(params,schema)
    try:
        body,stamp,*_=policy.review(SimpleNamespace(db=db,settings=settings),raw)
    finally:
        db.close()
    ctx=mp.get_context('spawn'); barrier=ctx.Barrier(2); queue=ctx.Queue()
    procs=[ctx.Process(target=_policy_save_race,args=(params,schema,raw,body,settings,stamp,barrier,queue)) for _ in range(2)]
    for p in procs:
        p.start()
    results=[queue.get(timeout=30) for _ in procs]
    for p in procs:
        p.join(timeout=30)
    assert sorted(r[0] for r in results)==['refused','saved'], results
    assert 'review changed' in next(r[1] for r in results if r[0]=='refused')
    db=_db_in_schema(params,schema)
    try:
        assert db.conn.execute('SELECT COUNT(*) AS n FROM notification_policy_revisions').fetchone()['n']==1
    finally:
        db.close()


def test_native_policy_revisions_pruned_past_window(isolated_schema,monkeypatch):
    """PostgreSQL no longer stops at 128 revisions; old unpinned ones are pruned."""
    from netconfig import notification_policy as policy
    from test_problem3_shared_authority import _policy_config
    params,schema=isolated_schema
    raw,settings=_policy_config(monkeypatch)
    db=_db_in_schema(params,schema)
    try:
        m=SimpleNamespace(db=db,settings=settings)
        base=json.loads(raw)
        for i in range(policy.REVISION_WINDOW+3):
            body,stamp,*_=policy.review(m,json.dumps(dict(base,repeat_seconds=60+i)))
            policy.save(m,body,stamp,'fixture')
        n=db.conn.execute('SELECT COUNT(*) AS n FROM notification_policy_revisions').fetchone()['n']
        assert n<=policy.REVISION_WINDOW, n
        assert db.conn.execute("SELECT COUNT(*) AS n FROM audit WHERE action='notification_policy_prune'").fetchone()['n']>=1
        assert policy.read(settings,db.conn)['repeat_seconds']==60+policy.REVISION_WINDOW+2
    finally:
        db.close()


def test_native_policy_routed_reminder_escalation_and_ack(isolated_schema,tmp_path,monkeypatch):
    """On-call email, reminder, escalation and acknowledgement on PostgreSQL."""
    from netconfig.manager import Manager
    import test_parity05_notification_policy as fx
    import test_parity04_azure_health as az
    params,schema=isolated_schema
    monkeypatch.setattr('netconfig.postgres_core.build_core_database',lambda *a,**k:_db_in_schema(params,schema))
    monkeypatch.setenv('NETCONFIG_NODE_ID','policy-followup-fixture')
    m=Manager(str(tmp_path/'home'))
    try:
        az.setup(m,monkeypatch); fx.config(m,monkeypatch)
        t=time.time()-300
        az.record(m,t=t-10); az.record(m,'Unavailable',t)
        alert=m.db.active_operational_alert_for_correlation(az.KEY)
        assert alert
        calls=fx.transport(monkeypatch)
        __import__('pg_mail').route_outcome_through_send_mail(monkeypatch)
        # The PostgreSQL send path stamps completion with the wall clock; drive
        # it from the same simulated clock as the delivery ticks.
        from netconfig import operational_alerts as oa
        clock=[0.0]
        monkeypatch.setattr(oa,'time',SimpleNamespace(time=lambda: clock[0]))
        def tick(offset):
            clock[0]=t+offset
            return m.alert_lifecycle.process_notifications(now=t+offset)
        rows=tick(1)
        assert rows[0]['state']=='SENT' and calls[0][0]==fx.A, rows
        assert not tick(60)
        rows=tick(61)
        assert rows[0]['kind']=='ALERT_REMINDER' and rows[0]['state']=='SENT', rows
        assert not tick(61)
        rows=tick(121)
        assert rows[0]['kind']=='ALERT_ESCALATION' and rows[0]['state']=='SENT', rows
        assert [x[0] for x in calls]==[fx.A,fx.A,fx.E]
        m.alert_lifecycle.acknowledge(alert['id'],'admin',now=t+122)
        assert not tick(240)
        assert len(calls)==3
        # Every sent attempt has its route intent, so revision cleanup is not blocked.
        intents=m.db.conn.execute("SELECT target,detail FROM audit WHERE action='notification_legacy_route_intent' ORDER BY id").fetchall()
        sent=m.db.conn.execute("SELECT id FROM notification_deliveries WHERE state='SENT' ORDER BY id").fetchall()
        assert [i['target'] for i in intents]==[str(r['id']) for r in sent]
        assert all(json.loads(i['detail'])['attempt']==1 for i in intents)
        from netconfig import notification_policy as policy
        assert policy._retention_references(m.db.conn)==set()
    finally:
        m.close()


def test_native_policy_change_before_admission_is_not_sent(isolated_schema,tmp_path,monkeypatch):
    """A route chosen under an older policy revision is re-evaluated, not sent."""
    from netconfig.manager import Manager
    from netconfig import notification_receipts as receipts
    import test_parity05_notification_policy as fx
    import test_parity04_azure_health as az
    params,schema=isolated_schema
    monkeypatch.setattr('netconfig.postgres_core.build_core_database',lambda *a,**k:_db_in_schema(params,schema))
    monkeypatch.setenv('NETCONFIG_NODE_ID','policy-race-fixture')
    m=Manager(str(tmp_path/'home'))
    try:
        az.setup(m,monkeypatch); data=fx.config(m,monkeypatch)
        t=time.time()-300
        az.record(m,t=t-10); az.record(m,'Unavailable',t)
        calls=fx.transport(monkeypatch)
        __import__('pg_mail').route_outcome_through_send_mail(monkeypatch)
        original=receipts.claim_legacy
        def changed(lifecycle,row,now,**kw):
            # Another administrator's OS seed change lands after routing.
            monkeypatch.setenv(fx.np.ENV,json.dumps(dict(data,fallback=[fx.E])))
            return original(lifecycle,row,now,**kw)
        monkeypatch.setattr(receipts,'claim_legacy',changed)
        m.alert_lifecycle.process_notifications(now=t+1)
        assert calls==[]
        assert m.db.conn.execute("SELECT COUNT(*) AS n FROM audit WHERE action='notification_legacy_route_intent'").fetchone()['n']==0
        assert m.db.conn.execute("SELECT state,attempts FROM notification_deliveries WHERE kind='ALERT_OPEN'").fetchone()['attempts']==0
    finally:
        m.close()


def _retry_case(isolated_schema,tmp_path,monkeypatch,outcomes,max_attempts=5):
    """Alert email on PostgreSQL with a scripted sequence of classified outcomes."""
    from netconfig.manager import Manager
    from netconfig import mailer, operational_alerts as oa
    import test_parity04_azure_health as az
    params,schema=isolated_schema
    monkeypatch.setattr('netconfig.postgres_core.build_core_database',lambda *a,**k:_db_in_schema(params,schema))
    monkeypatch.setenv('NETCONFIG_NODE_ID','retry-fixture')
    m=Manager(str(tmp_path/'home'))
    try:
        az.setup(m,monkeypatch)
        m.settings.update(smtp_to='ops@example.test',operational_notifications_enabled=True,
                          operational_notification_max_attempts=max_attempts,
                          operational_notification_backoff_base_seconds=60)
        t=time.time()-300
        az.record(m,t=t-10); az.record(m,'Unavailable',t)
    except BaseException:
        m.close(); raise
    monkeypatch.setattr(mailer,'resolve_auth',lambda *_:(None,None))
    sent=[]
    script=list(outcomes)
    def outcome(settings,subject,body,**kw):
        sent.append(settings['smtp_to'])
        return script.pop(0)
    monkeypatch.setattr(mailer,'send_mail_outcome',outcome)
    clock=[0.0]
    monkeypatch.setattr(oa,'time',SimpleNamespace(time=lambda: clock[0]))
    def tick(offset):
        clock[0]=t+offset
        return m.alert_lifecycle.process_notifications(now=t+offset)
    def row():
        return dict(m.db.conn.execute("SELECT state,attempts,next_attempt_ts,last_error FROM notification_deliveries WHERE kind='ALERT_OPEN'").fetchone())
    return m,t,tick,row,sent


def test_native_not_submitted_email_is_retried_then_sent(isolated_schema,tmp_path,monkeypatch):
    from netconfig import mailer, notification_receipts as receipts
    m,t,tick,row,sent=_retry_case(isolated_schema,tmp_path,monkeypatch,
        [(mailer.NOT_SENT,'ConnectionRefusedError: refused'),(mailer.ACCEPTED,'sent')])
    try:
        tick(1)
        r=row(); assert r['state']=='RETRY' and r['attempts']==1 and r['last_error'].startswith(receipts.LEGACY_NOT_SENT), r
        assert r['next_attempt_ts']==t+1+60
        assert not tick(30) and len(sent)==1          # backoff respected
        tick(61)
        r=row(); assert r['state']=='SENT' and r['attempts']==2 and len(sent)==2, r
        assert not tick(200) and len(sent)==2         # never resent after success
        intents=[json.loads(x['detail'])['attempt'] for x in m.db.conn.execute(
            "SELECT detail FROM audit WHERE action='notification_legacy_route_intent' ORDER BY id")]
        assert intents==[1,2]
        from netconfig import notification_policy as policy
        assert policy._retention_references(m.db.conn)==set()
    finally:
        m.close()


def test_native_unknown_outcome_is_never_retried(isolated_schema,tmp_path,monkeypatch):
    from netconfig import mailer, notification_receipts as receipts
    m,t,tick,row,sent=_retry_case(isolated_schema,tmp_path,monkeypatch,[(mailer.UNKNOWN,'SMTPServerDisconnected')])
    try:
        tick(1)
        r=row(); assert r['state']=='FAILED' and r['attempts']==1 and r['last_error']==receipts.LEGACY_UNKNOWN, r
        assert not tick(600) and len(sent)==1
    finally:
        m.close()


def test_native_not_submitted_retries_stop_at_limit(isolated_schema,tmp_path,monkeypatch):
    from netconfig import mailer
    m,t,tick,row,sent=_retry_case(isolated_schema,tmp_path,monkeypatch,
        [(mailer.NOT_SENT,'TimeoutError'),(mailer.NOT_SENT,'TimeoutError')],max_attempts=2)
    try:
        tick(1); tick(61)
        r=row(); assert r['state']=='FAILED' and r['attempts']==2 and 'exhausted' in r['last_error'], r
        assert not tick(1000) and len(sent)==2
    finally:
        m.close()


def _pg_receipt_case(isolated_schema,tmp_path,monkeypatch):
    from netconfig.manager import Manager
    from netconfig import mailer
    import test_parity05_notification_policy as fx
    import test_parity04_azure_health as az
    params,schema=isolated_schema
    monkeypatch.setattr('netconfig.postgres_core.build_core_database',lambda *a,**k:_db_in_schema(params,schema))
    monkeypatch.setenv('NETCONFIG_NODE_ID','receipt-fixture')
    m=Manager(str(tmp_path/'home'))
    try:
        az.setup(m,monkeypatch)
        fx.config(m,monkeypatch,recipient_receipts=True,shifts=[],fallback=[fx.A,fx.B])
        t=time.time()-300
        az.record(m,t=t-10); az.record(m,'Unavailable',t)
        monkeypatch.setattr(mailer,'resolve_auth',lambda *_:(None,None))
    except BaseException:
        m.close(); raise
    return m,t,fx


def test_native_receipts_retry_only_transient_recipient(isolated_schema,tmp_path,monkeypatch):
    from netconfig import mailer, notification_receipts as nr
    m,t,fx=_pg_receipt_case(isolated_schema,tmp_path,monkeypatch)
    try:
        calls=[]
        def submit(settings,*a,**kw):
            calls.append(settings['smtp_to'])
            return {fx.A:('ACCEPTED',None),fx.B:('RETRY',450)} if len(calls)==1 else {fx.B:('ACCEPTED',None)}
        monkeypatch.setattr(mailer,'send_mail_receipts',submit)
        row=m.alert_lifecycle.process_notifications(now=t+1)[0]
        assert row['state']=='RETRY'
        assert [(r['recipient'],r['state'],r['attempts']) for r in nr.records(m.db.conn,row['id'])]==[(fx.A,'ACCEPTED',1),(fx.B,'RETRY',1)]
        row=m.alert_lifecycle.process_notifications(now=t+61)[0]
        assert row['state']=='SENT' and calls==[fx.A+','+fx.B,fx.B]
        attempts=m.db.conn.execute('SELECT recipient,attempt,state,smtp_code FROM notification_recipient_attempts WHERE delivery_id=? ORDER BY attempt,recipient',(row['id'],)).fetchall()
        assert [(r['recipient'],r['attempt'],r['state'],r['smtp_code']) for r in attempts]==[(fx.B,1,'RETRY',450),(fx.A,1,'ACCEPTED',None),(fx.B,2,'ACCEPTED',None)]
        from netconfig import notification_policy as policy
        assert policy._retention_references(m.db.conn)==set()
    finally:
        m.close()


def test_native_receipts_uncertain_envelope_terminal(isolated_schema,tmp_path,monkeypatch):
    from netconfig import mailer, notification_receipts as nr
    m,t,fx=_pg_receipt_case(isolated_schema,tmp_path,monkeypatch)
    try:
        calls=[]
        monkeypatch.setattr(mailer,'send_mail_receipts',lambda settings,*a,**kw:calls.append(settings['smtp_to']) or {fx.A:('UNKNOWN',None),fx.B:('RETRY',450)})
        row=m.alert_lifecycle.process_notifications(now=t+1)[0]
        assert row['state']=='FAILED'
        assert [r['state'] for r in nr.records(m.db.conn,row['id'])]==['UNKNOWN','SUPPRESSED']
        assert not m.alert_lifecycle.process_notifications(now=t+300) and len(calls)==1
    finally:
        m.close()


def test_native_receipts_route_change_never_retargets(isolated_schema,tmp_path,monkeypatch):
    from netconfig import mailer, notification_receipts as nr
    m,t,fx=_pg_receipt_case(isolated_schema,tmp_path,monkeypatch)
    try:
        calls=[]
        monkeypatch.setattr(mailer,'send_mail_receipts',lambda settings,*a,**kw:calls.append(settings['smtp_to']) or {fx.A:('ACCEPTED',None),fx.B:('RETRY',450)})
        m.alert_lifecycle.process_notifications(now=t+1)
        fx.config(m,monkeypatch,recipient_receipts=True,shifts=[],fallback=[fx.E])
        row=m.alert_lifecycle.process_notifications(now=t+61)[0]
        assert row['state']=='FAILED' and len(calls)==1
        assert [r['state'] for r in nr.records(m.db.conn,row['id'])]==['ACCEPTED','SUPPRESSED']
    finally:
        m.close()


def test_native_receipts_crash_after_claim_not_replayed(isolated_schema,tmp_path,monkeypatch):
    from netconfig import notification_receipts as nr
    m,t,fx=_pg_receipt_case(isolated_schema,tmp_path,monkeypatch)
    try:
        row=m.db.due_notifications(t+1)[0]
        pending,admitted=nr.claim(m.alert_lifecycle,row,dict(m.settings,smtp_to=fx.A+','+fx.B),t+1,True)
        assert pending==[fx.A,fx.B] and admitted['state']=='FAILED'
        assert nr.claim(m.alert_lifecycle,row,dict(m.settings,smtp_to=fx.A+','+fx.B),t+2,True)==([],None)
        calls=fx.transport(monkeypatch)
        __import__('pg_mail').route_outcome_through_send_mail(monkeypatch)
        assert not m.alert_lifecycle.process_notifications(now=t+300) and not calls
        assert [r['state'] for r in nr.records(m.db.conn,row['id'])]==['UNKNOWN','UNKNOWN']
    finally:
        m.close()


def _pg_https_case(isolated_schema,tmp_path,monkeypatch,aliases=('S',),actions=False):
    """PostgreSQL version of test_parity05_https_email.case."""
    from netconfig.manager import Manager
    from netconfig import mailer, notification_https as nh, notification_email_actions as ea
    import test_parity05_notification_policy as fx
    import test_parity04_azure_health as az
    from test_parity05_https_email import ROUTES, URLS
    params,schema=isolated_schema
    monkeypatch.setattr('netconfig.postgres_core.build_core_database',lambda *a,**k:_db_in_schema(params,schema))
    monkeypatch.setenv('NETCONFIG_NODE_ID','https-fixture')
    m=Manager(str(tmp_path/'home'))
    try:
        az.setup(m,monkeypatch)
        fx.config(m,monkeypatch,recipient_receipts=True,max_repeats=0,escalation_seconds=0,escalation_recipients=[])
        t=time.time()-300
        az.record(m,t=t-10); az.record(m,'Unavailable',t)
        m.vault.create('fixture-master-password',iters=10000);m.unlock_vault('fixture-master-password')
        monkeypatch.setenv(nh.ENV,json.dumps({a:ROUTES[a] for a in aliases}))
        for a in aliases:
            m.vault.set_notification_endpoint(a,URLS[a])
        if actions:
            monkeypatch.setenv(ea.ENV,'https://netconfig.example.test');m.settings['cookie_secure']=True
        mail=[]
        monkeypatch.setattr(mailer,'resolve_auth',lambda *_:(None,None))
        monkeypatch.setattr(mailer,'send_mail_receipts',lambda settings,subject,body,**kw:mail.append(body) or {fx.A:('ACCEPTED',None)})
        alert=m.db.active_operational_alert_for_correlation(az.KEY)
    except BaseException:
        m.close(); raise
    return m,t,alert,mail


def _https_rows(m):
    return [dict(r) for r in m.db.conn.execute('SELECT * FROM notification_https_deliveries ORDER BY alias').fetchall()]


def test_native_https_companion_sent_once(isolated_schema,tmp_path,monkeypatch):
    from netconfig import notification_https as nh
    m,t,alert,mail=_pg_https_case(isolated_schema,tmp_path,monkeypatch,('S','W'))
    try:
        calls=[]
        monkeypatch.setattr(nh,'send',lambda *a:calls.append(a) or ('ACCEPTED',200,None))
        out=m.alert_lifecycle.process_notifications(now=t+1)
        assert out[0]['state']=='SENT' and len(mail)==1 and len(calls)==2, out
        assert {r['state'] for r in _https_rows(m)}=={'ACCEPTED'}
        m.alert_lifecycle.process_notifications(now=t+2)
        assert len(calls)==2
    finally:
        m.close()


def test_native_https_unknown_never_replayed(isolated_schema,tmp_path,monkeypatch):
    from netconfig import notification_https as nh
    m,t,alert,mail=_pg_https_case(isolated_schema,tmp_path,monkeypatch)
    try:
        calls=[]
        monkeypatch.setattr(nh,'send',lambda *a:calls.append(a) or ('UNKNOWN',None,None))
        m.alert_lifecycle.process_notifications(now=t+1)
        assert _https_rows(m)[0]['state']=='UNKNOWN'
        m.alert_lifecycle.process_notifications(now=t+120)
        assert len(calls)==1
    finally:
        m.close()


def test_native_https_independent_route_without_smtp(isolated_schema,tmp_path,monkeypatch):
    from netconfig import mailer, notification_https as nh, notification_policy as policy
    m,t,alert,mail=_pg_https_case(isolated_schema,tmp_path,monkeypatch,('S','W'))
    try:
        monkeypatch.setenv(nh.INDEPENDENT_ENV,'S')
        monkeypatch.setattr(mailer,'resolve_auth',lambda *_:pytest.fail('SMTP auth invoked'))
        monkeypatch.setattr(mailer,'send_mail_receipts',lambda *a,**k:pytest.fail('SMTP receipts invoked'))
        monkeypatch.setattr(mailer,'send_mail_outcome',lambda *a,**k:pytest.fail('SMTP invoked'))
        calls=[]
        monkeypatch.setattr(nh,'send',lambda *a:calls.append(a) or ('ACCEPTED',200,None))
        out=m.alert_lifecycle.process_notifications(now=t+1)
        assert out[0]['state']=='SENT' and len(calls)==1 and calls[0][0]=='slack', out
        assert nh.independent_marker(m.db.conn,out[0]['id'])['alias']=='S'
        assert not policy._tracked_sent(m.db.conn,out[0])
        m.alert_lifecycle.process_notifications(now=t+2)
        assert len(calls)==1
    finally:
        m.close()


def test_native_email_action_ack_once_and_revoke(isolated_schema,tmp_path,monkeypatch):
    import re
    from netconfig import notification_email_actions as ea
    m,t,alert,mail=_pg_https_case(isolated_schema,tmp_path,monkeypatch,(),actions=True)
    try:
        m.users.create('tester','tester-password-1',role='admin')
        sess={'username':'tester','role':'admin'}
        m.alert_lifecycle.process_notifications(now=t+1)
        tokens=re.findall(r'/email-action#([0-9a-f]{64})',mail[-1])
        assert len(tokens)==2, mail
        ack,pause=tokens
        assert ea.inspect(m,ack,sess)[0]['action']=='ack'
        assert m.alert_lifecycle.get(alert['id'])['state']=='OPEN'      # inspecting changes nothing
        assert ea.execute(m,ack,sess)=='ack'
        assert m.alert_lifecycle.get(alert['id'])['state']=='ACKNOWLEDGED'
        with pytest.raises(ValueError):
            ea.execute(m,ack,sess)                                    # single use
        delivery=m.db.conn.execute("SELECT delivery_id FROM notification_email_actions LIMIT 1").fetchone()['delivery_id']
        ea.revoke(m,delivery,sess)
        assert m.db.conn.execute('SELECT COUNT(*) AS n FROM notification_email_actions WHERE revoked_ts IS NULL AND consumed_ts IS NULL').fetchone()['n']==0
    finally:
        m.close()


def test_native_email_action_pause_exact_sensor(isolated_schema,tmp_path,monkeypatch):
    import re
    from netconfig import notification_email_actions as ea
    m,t,alert,mail=_pg_https_case(isolated_schema,tmp_path,monkeypatch,(),actions=True)
    try:
        m.users.create('tester','tester-password-1',role='admin')
        m.alert_lifecycle.process_notifications(now=t+1)
        _,pause=re.findall(r'/email-action#([0-9a-f]{64})',mail[-1])
        assert ea.execute(m,pause,{'username':'tester','role':'admin'})=='pause'
        row=m.db.conn.execute('SELECT sensor_key,start_ts,end_ts FROM monitor_notification_pauses').fetchone()
        assert row['sensor_key']==alert['correlation_key'][7:] and row['end_ts']-row['start_ts']==300
        assert m.alert_lifecycle.get(alert['id'])['state']=='OPEN'
    finally:
        m.close()


def _pg_stop_case(isolated_schema,tmp_path,monkeypatch):
    from netconfig.manager import Manager
    import test_parity04_availability_cadence as fx
    params,schema=isolated_schema
    monkeypatch.setattr('netconfig.postgres_core.build_core_database',lambda *a,**k:_db_in_schema(params,schema))
    monkeypatch.setenv('NETCONFIG_NODE_ID','stop-fixture')
    m=Manager(str(tmp_path/'home'))
    try:
        fx.setup(m)
    except BaseException:
        m.close(); raise
    return m,fx


def test_native_scheduler_skips_held_device(isolated_schema,tmp_path,monkeypatch):
    from netconfig import stop_checks as stop, monitor_schedule
    from test_web_ux import _device
    m,fx=_pg_stop_case(isolated_schema,tmp_path,monkeypatch)
    launched=[]
    class Worker:
        expired=False
        def __init__(self,job):
            self.job=job;self.finished=False;launched.append(job)
        def done(self):
            return self.finished
        def result(self):
            return []
        def stop(self):
            self.finished=True
    try:
        _device(m,'b','192.0.2.9',device_type='system',monitor_ports='tcp/25')
        fx.check(m,time.time()-1)
        batch=stop.pause(m,stop.preview(m,'a'),5,'change','admin')
        assert m.scheduler_leader('monitor-poller')
        s=monitor_schedule.MonitorSchedule(m,60,process_factory=Worker)
        try:
            s.bind_postgres_leadership(); s.tick()
            assert {j['device'] for j in launched}=={'b'}, launched
            stop.resume(m,'a',batch,'admin')
            for p in [x[1] for x in s.active.values()]:
                p.finished=True
            s.tick(); s.tick()
            assert 'a' in {j['device'] for j in launched}
        finally:
            s.close()
    finally:
        m.close()


def test_native_snmp_poll_respects_hold(isolated_schema,tmp_path,monkeypatch):
    from netconfig import stop_checks as stop
    m,fx=_pg_stop_case(isolated_schema,tmp_path,monkeypatch)
    try:
        m.inv.upsert(name='a',snmp_version='v2c')
        m.db.conn.execute("UPDATE devices SET created=?,updated=? WHERE name='a'",(time.time()-3600,time.time()-3600))
        batch=stop.pause(m,stop.preview(m,'a'),5,'change','admin')
        monkeypatch.setattr(m,'_snmp_poll_admitted',lambda *a,**k:pytest.fail('held device was polled'))
        result=m.snmp_poll('a')
        assert result.get('skipped')=='monitor-admission', result
        stop.resume(m,'a',batch,'admin')
    finally:
        m.close()


def test_native_scoped_sensor_hold(isolated_schema,tmp_path,monkeypatch):
    from netconfig import stop_checks as stop, service_channels as svc
    m,fx=_pg_stop_case(isolated_schema,tmp_path,monkeypatch)
    try:
        item=fx.check(m,time.time()-1)
        approved=stop.scoped_preview(m,'sensor',item['id'])
        batch=stop.scoped_pause(m,approved,5,'change','admin')
        assert svc.current(m,'a','service.port_state','tcp/25')['state']=='paused'
        assert stop.blocked_keys(m,'a',[j['key'] for j in approved['jobs']])=={j['key'] for j in approved['jobs']}
        stop.scoped_resume(m,'sensor',item['id'],batch,'admin')
        assert svc.current(m,'a','service.port_state','tcp/25')['state']=='unknown'
    finally:
        m.close()


def test_native_site_stop_check_lease_receipt_resume(isolated_schema,tmp_path,monkeypatch):
    """Paired Site hold on PostgreSQL: no work dispatched, challenge receipt, resume."""
    from netconfig.manager import Manager
    from netconfig import optional_features, site_stop_checks as stop
    from netconfig.site_collectors import Sites, assigned_devices
    from test_web_ux import _device
    params,schema=isolated_schema
    monkeypatch.setattr('netconfig.postgres_core.build_core_database',lambda *a,**k:_db_in_schema(params,schema))
    monkeypatch.setenv('NETCONFIG_NODE_ID','site-stop-fixture')
    monkeypatch.setenv('NETCONFIG_SITE04_DB_FENCE','1')   # PostgreSQL Site guard, as deployed
    m=Manager(str(tmp_path/'home'))
    try:
        m.settings['optional_site_collectors']=True
        optional_features.publish(m,m.settings)
        _device(m,'remote','127.0.0.1',device_type='system',monitor_ports='tcp/25')
        site=Sites(m)
        cfg={**site.configure('branch','Branch',['remote'],'tester'),'instance':'a'*32,'controller':'http://127.0.0.1'}
        def assignment():
            return site.assignment(cfg['site'],cfg['token'],cfg['instance'])
        def ack(receipt):
            return site.ingest(cfg['site'],cfg['token'],cfg['instance'],
                               {'generation':cfg['generation'],'samples':[],'stop_check_ack':receipt})
        assert len(assignment()['jobs'])==1
        _,digest=site.stop_preview('branch',5,'maintenance')
        hold=site.stop_pause('branch',5,'maintenance',digest,'tester')
        assert stop.history(m,'branch')[0]['state']=='WAITING_CONFIRMATION'
        assert assigned_devices(m)=={'remote'}
        first=assignment()
        assert first['jobs']==[] and first['stop_check']['id']==hold
        with pytest.raises(ValueError,match='Stale or unissued'):
            ack(dict(first['stop_check'],challenge='a'*64))
        assert ack(first['stop_check'])['stop_check_ack']==first['stop_check']
        assert stop.history(m,'branch')[0]['state']=='DRAIN_REPORTED'
        gate=stop.current_gate(m,'remote',time.time()-1)
        assert gate['state']=='paused', gate
        second=assignment()
        assert second['stop_check']!=first['stop_check']
        with pytest.raises(ValueError,match='Stale or unissued'):
            ack(first['stop_check'])
        site.stop_resume('branch',hold,'tester')
        assert stop.history(m,'branch')[0]['state']=='RESUMED'
        assert len(assignment()['jobs'])==1
        assert stop.current_gate(m,'remote',time.time()-1)['state']=='unknown'   # needs a fresh post-hold sample
        with pytest.raises(ValueError,match='Stale or unissued'):
            ack(second['stop_check'])
    finally:
        m.close()


def _pg_manager(isolated_schema,tmp_path,monkeypatch,node,*,site_fence=False):
    from netconfig.manager import Manager
    params,schema=isolated_schema
    monkeypatch.setattr('netconfig.postgres_core.build_core_database',lambda *a,**k:_db_in_schema(params,schema))
    monkeypatch.setenv('NETCONFIG_NODE_ID',node)
    if site_fence:
        monkeypatch.setenv('NETCONFIG_SITE04_DB_FENCE','1')
    return Manager(str(tmp_path/'home'))


def test_native_pause_central_vendor_and_interface(isolated_schema,tmp_path,monkeypatch):
    from netconfig import notification_pauses as p
    from test_snmp_channels import setup as vendor_setup, save as vendor_save, CPU
    from test_interface_channels import save as interface_save, row
    m=_pg_manager(isolated_schema,tmp_path,monkeypatch,'pause-snmp-fixture')
    try:
        vendor_setup(SimpleNamespace(m=m))
        t=time.time()-20
        vendor_save(m,[(CPU,20)],t)
        interface_save(m,[row()],t,'fg')
        review=p.preview(m,'device','fg')
        assert {x['key'] for x in review['members']}=={'vendor.fortigate.cpu|fg|','interface.status|fg|1'}, review
        batch=p.pause(m,review,5,'fixture','tester',now=t+1)
        assert p.active(m,'sensor:vendor.fortigate.cpu|fg|','fg',t+3)['batch']==batch
        assert p.active(m,'sensor:interface.status|fg|1','fg',t+3)['batch']==batch
        assert p.active(m,'sensor:interface.errors|fg|1','fg',t+3) is None
        p.resume(m,batch,'tester',now=t+4)
        assert p.active(m,'sensor:vendor.fortigate.cpu|fg|','fg',t+5) is None
    finally:
        m.close()


def test_native_pause_site_sensors_ends_on_repair(isolated_schema,tmp_path,monkeypatch):
    from netconfig import notification_pauses as p, optional_features
    from netconfig.site_collectors import Sites
    from test_web_ux import _device
    from test_site_collectors import ping_sample, sample
    m=_pg_manager(isolated_schema,tmp_path,monkeypatch,'pause-site-fixture',site_fence=True)
    try:
        m.settings.update(optional_site_collectors=True,optional_icmp_checks=True)
        optional_features.publish(m,m.settings)
        _device(m,'remote','192.0.2.25',device_type='system',monitor_ports='tcp/25')
        m.ping.configure('remote',enabled=True,packets=4,interval_seconds=10,timeout_ms=1000)
        site=Sites(m)
        cfg={**site.configure('branch','Branch',['remote'],'tester'),'instance':'a'*32,'controller':'http://127.0.0.1'}
        jobs=site.assignment(cfg['site'],cfg['token'],cfg['instance'])['jobs']
        ping=next(j for j in jobs if j['kind']=='ping'); port=next(j for j in jobs if j['kind']=='port')
        site.ingest(cfg['site'],cfg['token'],cfg['instance'],{'generation':cfg['generation'],'samples':[ping_sample(ping,1),sample(port,2)]})
        review=p.preview(m,'site','branch')
        assert {x['key'] for x in review['members']}=={'network.ping|remote|icmp','service.port_state|remote|tcp/25'}, review
        batch=p.pause(m,review,5,'fixture','tester')
        assert p.active(m,'sensor:network.ping|remote|icmp','remote',time.time())['batch']==batch
        assert site.assignment(cfg['site'],cfg['token'],cfg['instance'])['jobs']   # notification-only
        new={**cfg,**site.configure('branch','Branch',['remote'],'tester')}
        assert site.assignment(new['site'],new['token'],new['instance'])['jobs']
        assert p.active(m,'sensor:network.ping|remote|icmp','remote',time.time()) is None
    finally:
        m.close()


def test_native_observed_policy_time_from_leader_scheduler(isolated_schema,tmp_path,monkeypatch):
    """Held time is recorded by the PostgreSQL leader's scheduler, not inferred."""
    from netconfig import (availability_policy_time as policy, availability_daily as daily,
                           stop_checks as stop, monitor_schedule, optional_features)
    from netconfig.history_rollup import day_start
    import test_parity04_availability_cadence as fx
    m=_pg_manager(isolated_schema,tmp_path,monkeypatch,'policy-time-fixture')
    class Worker:
        expired=False
        def __init__(self,job):
            self.job=job;self.finished=True
        def done(self):
            return True
        def result(self):
            return []
        def stop(self):
            pass
    try:
        fx.setup(m); optional_features.publish(m,m.settings)
        base=time.time(); item=fx.check(m,base-1)
        batch=stop.pause(m,stop.preview(m,'a'),5,'change','admin',now=base)
        clock=[(base,100)]
        monkeypatch.setattr(policy,'clock',lambda:clock[0])
        assert m.scheduler_leader('monitor-poller')
        s=monitor_schedule.MonitorSchedule(m,60,clock=lambda:0,process_factory=Worker)
        try:
            s.bind_postgres_leadership()
            s.tick(); assert not s.active
            clock[0]=(base+10,110); s.tick(); assert not s.active
            assert 'policy_time' not in s.status['errors'], s.status['errors']
            r=daily.report(m,item['id'],1,now=base+10)
            assert r['seconds']['PAUSED']==0                                  # raw baseline untouched
            assert r['observed_policy_adjusted']['excluded']['STOP_CHECK']==10, r['observed_policy_adjusted']
            stored=policy._saved(m.db.conn,item['id'],day_start(base))
            assert stored['spans'][0][2:4]==['STOP_CHECK',batch]
            stop.resume(m,'a',batch,'admin',now=base+21)
            jobs={j['key']:j for d in m.inv.all(only_enabled=True) for j in monitor_schedule.jobs_for(d)}
            assert policy.capture(m,jobs,set(jobs),s._policy_time_observation,now=base+30,monotonic=130)[2]=={}
        finally:
            s.close()
    finally:
        m.close()


def _snmp_snapshots(m,dev,stamp):
    from netconfig import monitor_persistence as mp
    proof=mp.central_credential_proof(m,dev,('snmp_ref',))
    return [mp.bound_snmp_snapshot(m,dev,'system',{'reachable':True,'sysname':'captured','sysdescr':'fixture','uptime':'1'},stamp,proof),
            mp.bound_snmp_snapshot(m,dev,'topology',{'identity':{'sys_name':'captured'},'interfaces':None},stamp,proof)]


def test_native_snmp_cycle_commit_replay_and_order(isolated_schema,tmp_path,monkeypatch):
    """Stage 1: a full central SNMP cycle commits atomically on PostgreSQL."""
    from netconfig import monitor_persistence as mp
    from test_web_ux import _device
    m=_pg_manager(isolated_schema,tmp_path,monkeypatch,'snmp-cycle-fixture')
    try:
        _device(m,'sw','192.0.2.1',snmp_version='v2c'); dev=m.inv.get('sw')
        old=_snmp_snapshots(m,dev,time.time()-10); new=_snmp_snapshots(m,dev,time.time()-1)
        projected=[]
        mp.persist_complete_snmp_cycle(m,dev,old,lambda:projected.append('old'))
        result=mp.persist_complete_snmp_cycle(m,dev,new,lambda:projected.append('new'))
        assert projected==['old','new'] and all(r is not None for r in result)
        assert m.inv.get_facts('sw')['last_polled']==new[0][2]
        assert m.db.conn.execute("SELECT COUNT(*) AS n FROM topology_device_identity WHERE device='sw'").fetchone()['n']>=1
        assert mp.pending_snmp_cycle(m,'sw') is None                       # cycle completed, marker cleared
        # Exact replay is a no-op and never reprojects.
        assert mp.persist_complete_snmp_cycle(m,dev,new,lambda:pytest.fail('duplicate projection'))==[None,None]
        # A replay of the earlier committed cycle is also a no-op.
        assert mp.persist_complete_snmp_cycle(m,dev,old,lambda:pytest.fail('stale projection'))==[None,None]
        # A never-saved older cycle cannot overwrite newer evidence.
        older=_snmp_snapshots(m,dev,time.time()-20)
        with pytest.raises(ValueError,match='Older'):
            mp.persist_complete_snmp_cycle(m,dev,older,lambda:pytest.fail('stale projection'))
        assert m.inv.get_facts('sw')['last_polled']==new[0][2]
    finally:
        m.close()


def test_native_snmp_cycle_projection_failure_rolls_back(isolated_schema,tmp_path,monkeypatch):
    from netconfig import monitor_persistence as mp
    from test_web_ux import _device
    m=_pg_manager(isolated_schema,tmp_path,monkeypatch,'snmp-rollback-fixture')
    try:
        _device(m,'sw','192.0.2.1',snmp_version='v2c'); dev=m.inv.get('sw')
        first=_snmp_snapshots(m,dev,time.time()-10)
        mp.persist_complete_snmp_cycle(m,dev,first,lambda:None)
        def count():
            return m.db.conn.execute('SELECT COUNT(*) AS n FROM monitor_skipped_receipts').fetchone()['n']
        before=(m.inv.get_facts('sw')['last_polled'],count())
        second=_snmp_snapshots(m,dev,time.time()-1)
        def fail():
            raise RuntimeError('projection failure')
        with pytest.raises(RuntimeError,match='projection failure'):
            mp.persist_complete_snmp_cycle(m,dev,second,fail)
        assert (m.inv.get_facts('sw')['last_polled'],count())==before   # nothing from the failed cycle
        assert mp.pending_snmp_cycle(m,'sw') is None                       # no half-written marker
        mp.persist_complete_snmp_cycle(m,dev,second,lambda:None)            # a fresh attempt commits
        assert m.inv.get_facts('sw')['last_polled']==second[0][2]
    finally:
        m.close()


def test_native_snmp_cycle_with_interfaces(isolated_schema,tmp_path,monkeypatch):
    from netconfig import monitor_persistence as mp
    from test_web_ux import _device
    from test_interface_channels import row
    m=_pg_manager(isolated_schema,tmp_path,monkeypatch,'snmp-iface-fixture')
    try:
        _device(m,'sw','192.0.2.1',snmp_version='v2c'); dev=m.inv.get('sw')
        stamp=time.time()-1
        proof=mp.central_credential_proof(m,dev,('snmp_ref',))
        system,topology=_snmp_snapshots(m,dev,stamp)
        # Same order as the real poll: interfaces are saved before topology.
        batch=[system,mp.bound_snmp_snapshot(m,dev,'interfaces',[row()],stamp,proof),topology]
        result=mp.persist_complete_snmp_cycle(m,dev,batch,lambda:None)
        assert all(r is not None for r in result), result
        assert m.db.conn.execute("SELECT COUNT(*) AS n FROM interface_counter_state WHERE device='sw'").fetchone()['n']==1
        assert mp.pending_snmp_cycle(m,'sw') is None
    finally:
        m.close()


def _pg_snmp_device(isolated_schema,tmp_path,monkeypatch,node):
    from netconfig import snmp
    from test_web_ux import _device
    from test_interface_channels import row
    m=_pg_manager(isolated_schema,tmp_path,monkeypatch,node)
    _device(m,'sw','192.0.2.1',device_type='system',snmp_version='v2c')
    m.db.conn.execute("UPDATE devices SET created=?,updated=? WHERE name='sw'",(time.time()-3600,time.time()-3600))
    calls=[]
    monkeypatch.setattr(snmp,'poll_system',lambda *a,**kw:calls.append('system') or {'reachable':True,'sysname':'sw-live','sysobjectid':'1.3.6.1.4.1.9','uptime_ticks':103000})
    monkeypatch.setattr(snmp,'poll_interfaces',lambda *a,**kw:calls.append('interfaces') or [row(oper='down')])
    monkeypatch.setattr(m,'_refresh_topology_identity',lambda *a,**kw:None)
    monkeypatch.setattr(m,'_poll_vendor_mibs',lambda *a,**kw:{'objects':0})
    return m,calls


def test_native_live_snmp_poll_uses_durable_cycle(isolated_schema,tmp_path,monkeypatch):
    """Stage 4: a PostgreSQL SNMP poll saves all categories and projects once."""
    from netconfig import monitor_persistence as mp
    m,calls=_pg_snmp_device(isolated_schema,tmp_path,monkeypatch,'snmp-live-fixture')
    try:
        refreshed=[]
        original=m._refresh_sensors_and_bridge_events
        monkeypatch.setattr(m,'_refresh_sensors_and_bridge_events',lambda *a,**k: refreshed.append(1) or original(*a,**k))
        result=m.snmp_poll('sw')
        assert result['ok'] and result['interfaces']==1, result
        assert calls==['system','interfaces'] and refreshed==[1]
        assert m.inv.get_facts('sw')['sysname']=='sw-live'
        assert m.inv.get_interfaces('sw')[0]['oper']=='down'
        assert mp.pending_snmp_cycle(m,'sw') is None
        assert m.db.conn.execute("SELECT COUNT(*) AS n FROM monitor_skipped_receipts").fetchone()['n']>=2   # durable receipts
        assert m.interface_channels.current('sw','interface.status','1') is not None
    finally:
        m.close()


@pytest.mark.parametrize('failure',['raw_topology','projection'])
def test_native_live_snmp_poll_failure_rolls_back(isolated_schema,tmp_path,monkeypatch,failure):
    from netconfig import monitor_persistence as mp
    m,calls=_pg_snmp_device(isolated_schema,tmp_path,monkeypatch,'snmp-fail-fixture')
    try:
        previous=m.inv.get_facts('sw')
        def count(t):
            return m.db.conn.execute('SELECT COUNT(*) AS n FROM '+t).fetchone()['n']
        receipts=count('monitor_skipped_receipts')
        def fail(*a,**kw):
            raise RuntimeError('injected transaction error')
        if failure=='raw_topology':
            monkeypatch.setattr(m.db,'set_topology_interfaces',fail)
        else:
            monkeypatch.setattr(m.events,'record',fail)
        result=m.snmp_poll('sw')
        assert not result['ok'] and result['reason_code']=='PERSISTENCE_FAILED', result
        assert m.inv.get_facts('sw')==previous and not m.inv.get_interfaces('sw')
        assert count('monitor_skipped_receipts')==receipts
        assert mp.pending_snmp_cycle(m,'sw') is None
    finally:
        m.close()


def test_native_routing_neighbors_poll_save_and_alert(isolated_schema,tmp_path,monkeypatch):
    """NET-10 on PostgreSQL: BGP/OSPF rows saved by the durable cycle; a drop opens an alert, return resolves it."""
    from test_web_ux import _device
    from test_interface_channels import row
    from test_net10_routing_neighbors import peer, tables
    from netconfig import snmp
    m=_pg_manager(isolated_schema,tmp_path,monkeypatch,'routing-fixture')
    try:
        m.settings['workspace_alerts']='on'
        _device(m,'core','192.0.2.3',device_type='network',snmp_version='v2c')
        m.db.conn.execute("UPDATE devices SET created=?,updated=? WHERE name='core'",(time.time()-3600,time.time()-3600))
        state={'peer':'established'}
        monkeypatch.setattr(snmp,'poll_system',lambda *a,**kw:{'reachable':True,'sysobjectid':'1.3.6.1.4.1.9','uptime_ticks':1000})
        monkeypatch.setattr(snmp,'poll_interfaces',lambda *a,**kw:[row()])
        monkeypatch.setattr(snmp,'poll_ip_neighbors',lambda *a,**kw:tables()['ip_neighbors'])
        monkeypatch.setattr(snmp,'poll_vlan_fdb',lambda *a,**kw:tables()['vlan_fdb'])
        monkeypatch.setattr(snmp,'poll_routing_neighbors',lambda *a,**kw:[peer(state=state['peer']),peer('10.1.0.2','full','ospf')])
        monkeypatch.setattr(m,'_refresh_topology_identity',lambda *a,**kw:None)
        monkeypatch.setattr(m,'_poll_vendor_mibs',lambda *a,**kw:{'objects':0})
        monkeypatch.setattr(m,'_discover_neighbors_admitted',lambda *a,**kw:[])
        assert m.snmp_poll('core')['ok']
        assert [(r['protocol'],r['state']) for r in m.db.get_routing_neighbors('core')]==[('bgp','established'),('ospf','full')]
        state['peer']='idle'
        assert m.snmp_poll('core')['ok']
        assert len(m.db.list_operational_alerts(state='OPEN'))==1
        state['peer']='established'
        assert m.snmp_poll('core')['ok']
        assert m.db.list_operational_alerts(state='OPEN')==[]
    finally:
        m.close()


def test_native_ip_conflict_history_alert_and_cleanup(isolated_schema,tmp_path,monkeypatch):
    """INV-05 on PostgreSQL: ARP history and MAC changes saved by the durable cycle; alternation alerts."""
    from test_web_ux import _device
    from test_interface_channels import row
    from test_net10_routing_neighbors import tables
    from netconfig import snmp, ip_conflicts
    m=_pg_manager(isolated_schema,tmp_path,monkeypatch,'conflict-fixture')
    try:
        m.settings['workspace_alerts']='on'
        _device(m,'core','192.0.2.3',device_type='network',snmp_version='v2c')
        m.db.conn.execute("UPDATE devices SET created=?,updated=? WHERE name='core'",(time.time()-3600,time.time()-3600))
        mac={'now':'00:11:22:33:44:01'}
        def ips(*a,**kw):
            return [dict(r,mac=mac['now']) for r in tables()['ip_neighbors']]
        monkeypatch.setattr(snmp,'poll_system',lambda *a,**kw:{'reachable':True,'sysobjectid':'1.3.6.1.4.1.9','uptime_ticks':1000})
        monkeypatch.setattr(snmp,'poll_interfaces',lambda *a,**kw:[row()])
        monkeypatch.setattr(snmp,'poll_ip_neighbors',ips)
        monkeypatch.setattr(snmp,'poll_vlan_fdb',lambda *a,**kw:tables()['vlan_fdb'])
        monkeypatch.setattr(snmp,'poll_routing_neighbors',lambda *a,**kw:[])
        monkeypatch.setattr(m,'_refresh_topology_identity',lambda *a,**kw:None)
        monkeypatch.setattr(m,'_poll_vendor_mibs',lambda *a,**kw:{'objects':0})
        monkeypatch.setattr(m,'_discover_neighbors_admitted',lambda *a,**kw:[])
        for value in ('01','01','02','02','01','01','02'):
            mac['now']='00:11:22:33:44:'+value
            assert m.snmp_poll('core')['ok']
            time.sleep(0.01)
        found=ip_conflicts.analyze(m.db,device='core')
        assert found[0]['kind']=='conflict' and found[0]['ip']=='192.0.2.10' and found[0]['returns']==2
        assert {h['mac']:h['polls'] for h in m.db.ip_mac_history('core','192.0.2.10')}=={'00:11:22:33:44:01':4,'00:11:22:33:44:02':3}
        alerts=m.db.list_operational_alerts(state='OPEN')
        assert len(alerts)==1 and alerts[0]['event_type']=='IP_CONFLICT'
        m.inv.rename('core','core2')
        assert len(m.db.ip_mac_changes(0))==3
        m.inv.delete('core2')
        assert m.db.ip_mac_changes(0)==[] and m.db.ip_mac_history('core2','192.0.2.10')==[]
    finally:
        m.close()


def test_native_endpoint_history_sightings_moves_and_rename(isolated_schema,tmp_path,monkeypatch):
    """INV-03 on PostgreSQL: sightings upsert, moves are serial rows, rename follows, retention prunes."""
    from test_web_ux import _device
    from test_inv03_endpoint_history import row, MAC
    from netconfig import endpoint_history as eh
    m=_pg_manager(isolated_schema,tmp_path,monkeypatch,'endpoint-fixture')
    try:
        t=time.time()-1000
        eh.record(m,now=t,rows=[row()])
        eh.record(m,now=t+300,rows=[row(device='acc2',port='Gi2/0/9',ifindex='9')])
        eh.record(m,now=t+600,rows=[row(status='TRANSIT_ONLY',device='core')])
        assert eh.sightings(m.db,[MAC])[MAC]['device']=='acc2' and eh.move_counts(m.db,[MAC],0)=={MAC:1}
        _device(m,'acc1','192.0.2.5')
        m.inv.rename('acc1','access-1')
        assert eh.recent_moves(m.db,since=0)[0]['from_device']=='access-1'
        eh.record(m,now=t+40*86400,rows=[])
        assert eh.sightings(m.db,[MAC])=={} and eh.recent_moves(m.db,since=0)==[]
    finally:
        m.close()


def test_native_firmware_catalog_and_readiness_plan(isolated_schema,tmp_path,monkeypatch):
    """CFG-08 part 1 on PostgreSQL: verified image registration and a saved readiness plan."""
    import hashlib
    from test_web_ux import _device
    from netconfig import firmware
    d=tmp_path/'firmware'; d.mkdir(); image=b'firmware'*1000
    (d/'img.bin').write_bytes(image)
    monkeypatch.setenv('NETCONFIG_FIRMWARE_DIR',str(d))
    m=_pg_manager(isolated_schema,tmp_path,monkeypatch,'firmware-fixture')
    try:
        image_id=firmware.register(m,'admin',vendor='V',model_pattern='M*',version='2',filename='img.bin',
                                   published_checksum=hashlib.sha256(image).hexdigest())
        assert firmware.images(m)[0]['id']==image_id
        _device(m,'sw','192.0.2.9')
        plan_id,checks,ready=firmware.plan(m,'oper','sw',image_id)
        assert not ready and firmware.plans(m)[0]['id']==plan_id and checks[0]['state']=='pass'
        m.inv.rename('sw','sw-renamed')
        assert firmware.plans(m)[0]['device']=='sw-renamed'
        # Two-person approval is stored in PostgreSQL and survives a fresh read.
        with pytest.raises(ValueError,match='readiness'):
            firmware.approve_plan(m,'bob',plan_id,approver_role='approver')
        m.db.conn.execute('UPDATE firmware_plans SET ready=1 WHERE id=?',(plan_id,)); m.db.conn.commit()
        with pytest.raises(ValueError,match='creator'):
            firmware.approve_plan(m,'oper',plan_id,approver_role='admin')
        assert not firmware.approve_plan(m,'bob',plan_id,approver_role='approver')['approved']
        with pytest.raises(ValueError,match='already approved'):
            firmware.approve_plan(m,'bob',plan_id,approver_role='admin')
        assert firmware.approve_plan(m,'carol',plan_id,approver_role='admin')['approved']
        assert [a['approver'] for a in firmware.approval_status(m,plan_id)['approvers']]==['bob','carol']
    finally:
        m.close()


def test_native_advisory_import_replace_and_match(isolated_schema,tmp_path,monkeypatch):
    """CFG-07 on PostgreSQL: serial advisory tables, same-source replacement in one transaction, matching."""
    from test_web_ux import _device
    from test_snmp_channels import save
    from test_cfg07_advisories import doc
    from netconfig import advisories
    d=tmp_path/'advisories'; d.mkdir()
    monkeypatch.setenv('NETCONFIG_ADVISORY_DIR',str(d))
    m=_pg_manager(isolated_schema,tmp_path,monkeypatch,'advisory-fixture')
    try:
        (d/'a.json').write_text(json.dumps(doc()))
        (d/'b.json').write_text(json.dumps(doc(advisories=doc()['advisories'][:1])))
        (d/'bad.json').write_text(json.dumps(doc(advisories=[dict(doc()['advisories'][0],affected=['soon'])])))
        advisories.import_file(m,'admin','a.json')
        with pytest.raises(ValueError):
            advisories.import_file(m,'admin','bad.json')
        source_id,_,replaced=advisories.import_file(m,'admin','b.json')
        assert replaced and [s['id'] for s in advisories.sources(m)]==[source_id]
        assert m.db.conn.execute("SELECT COUNT(*) AS n FROM advisory_entries").fetchone()['n']==2
        _device(m,'sw','192.0.2.9',device_type='network',snmp_version='v2c')
        E='1.3.6.1.2.1.47.1.1.1.1.'
        save(m,[(E+'5.1',3),(E+'13.1','C9300-48P'),(E+'10.1','17.9.4')],at=time.time()-5,name='sw')
        r=advisories.evaluate(m)
        assert [(f['device'],f['advisory'],f['state']) for f in r['findings']]==[('sw','CVE-2026-0001','affected')]
        assert r['lifecycle'][0]['state']=='soon'
        advisories.delete_source(m,'admin',source_id)
        assert m.db.conn.execute("SELECT COUNT(*) AS n FROM advisory_entries").fetchone()['n']==0
    finally:
        m.close()


def test_native_discovery_range_background_scan(isolated_schema,tmp_path,monkeypatch):
    """DSC-01 on PostgreSQL: serial range rows, overlap refusal, background parallel scan, revocation."""
    from netconfig import discovery_ranges as ranges, manual_discovery as discovery, icmp, optional_features
    m=_pg_manager(isolated_schema,tmp_path,monkeypatch,'discovery-range-fixture')
    try:
        m.settings.update(optional_discovery_enrollment=True,optional_icmp_checks=True)
        optional_features.publish(m,m.settings)
        monkeypatch.setattr(icmp,'check',lambda host,**kw:icmp.parse_output(
            '1 packets transmitted, 1 received\nrtt min/avg/max/mdev = 1/1/1/0 ms',0,1))
        rid=ranges.approve(m,'admin',name='lab',cidr='198.51.100.0/28',excludes=['198.51.100.9'],max_hosts=16,
                           rate=20,parallelism=4,days=7,reason='native')
        with pytest.raises(ValueError,match='overlaps'):
            ranges.approve(m,'admin',name='x',cidr='198.51.100.0/29',excludes=[],max_hosts=8,rate=5,parallelism=1,days=1,reason='x')
        p=discovery.plan_for(m,['198.51.100.0/28'],[])
        assert p['range']['id']==rid and '198.51.100.9' not in p['hosts']
        discovery.scan(m,p,'oper',background=True)
        for _ in range(250):
            if discovery.runs(m)[0]['state']!='RUNNING':
                break
            time.sleep(0.02)
        run=discovery.runs(m)[0]
        assert run['state']=='PENDING_REVIEW' and len(run['results'])==13
        ranges.revoke(m,'admin',rid)
        assert ranges.active(m)==[] and ranges.listing(m)[0]['revoked_by']=='admin'
    finally:
        m.close()


def test_native_dns_reconcile_runs_and_pruning(isolated_schema,tmp_path,monkeypatch):
    """INV-06 on PostgreSQL: serial run rows, results saved, oldest runs pruned past KEEP."""
    from test_web_ux import _device
    from netconfig import dns_reconcile as dr
    monkeypatch.setattr(dr,'forward',lambda name:{'192.0.2.1'} if name=='core.example.net' else dr._NOT_FOUND)
    monkeypatch.setattr(dr,'reverse',lambda addr:'core.example.net' if addr=='192.0.2.1' else dr._NOT_FOUND)
    m=_pg_manager(isolated_schema,tmp_path,monkeypatch,'dns-fixture')
    try:
        _device(m,'core','192.0.2.1');_device(m,'sw','192.0.2.2')
        first=dr.run(m,'oper')
        latest=dr.runs(m)[0]
        assert latest['id']==first and latest['summary']['ok']==1 and latest['summary']['no_ptr']==1
        for _ in range(dr.KEEP+2):
            dr.run(m,'oper')
        assert len(dr.runs(m,limit=100))==dr.KEEP and dr.runs(m)[-1]['id']>first
    finally:
        m.close()


def test_native_dhcp_lease_import_replace_and_findings(isolated_schema,tmp_path,monkeypatch):
    """INV-06 on PostgreSQL: serial lease rows, same-source replacement, comparison with ARP history."""
    from test_inv06_dhcp_leases import ISC, KEA, NOW
    from netconfig import dhcp_leases as dl
    d=tmp_path/'dhcp'; d.mkdir()
    (d/'a.leases').write_text(ISC); (d/'b.csv').write_text(KEA)
    monkeypatch.setenv('NETCONFIG_DHCP_DIR',str(d))
    m=_pg_manager(isolated_schema,tmp_path,monkeypatch,'dhcp-fixture')
    try:
        assert dl.import_file(m,'admin','srv','a.leases',now=NOW)['leases']==3
        r=dl.import_file(m,'admin','srv','b.csv',now=NOW)
        assert r['replaced'] and [s['name'] for s in dl.sources(m)]==['srv'] and len(dl.leases(m))==3
        m.db.conn.execute("INSERT INTO ip_mac_history (device, ip, mac, first_seen, last_seen, polls) VALUES (?,?,?,?,?,1)",
                          ('core','192.0.2.20','00:11:22:33:44:77',NOW-60,NOW-60))
        m.db.conn.commit()
        assert [(f['kind'],f['ip']) for f in dl.evaluate(m,now=NOW)]==[('mac_mismatch','192.0.2.20')]
        assert dl.leases(m,'00-11-22-33-44-20')[0]['ip']=='192.0.2.20'
        dl.delete_source(m,'admin',dl.sources(m)[0]['id'])
        assert dl.leases(m)==[]
    finally:
        m.close()


def test_native_topology_layout_save_apply_and_clear(isolated_schema,tmp_path,monkeypatch):
    """NET-11 on PostgreSQL: whole-view layout replaced in one transaction, applied to the export model."""
    import json as _json
    from test_web_ux import _device
    from netconfig import topology_export as tx
    m=_pg_manager(isolated_schema,tmp_path,monkeypatch,'layout-fixture')
    try:
        _device(m,'a','192.0.2.1');_device(m,'b','192.0.2.2')
        assert tx.save_layout(m,'admin','physical',_json.dumps({'a':{'x':10,'y':20},'b':{'x':30,'y':40}}))==2
        assert tx.save_layout(m,'admin','physical',{'a':{'x':11,'y':21}})==1
        assert tx.saved_positions(m,'physical')=={'a':(11.0,21.0)} and tx.layout_info(m,'physical')['nodes']==1
        model=tx.diagram(m,'physical',{'show_unconnected':['1']})
        assert model['positions']['a']==(11.0,21.0) and 'b' in model['positions']
        assert tx.clear_layout(m,'admin','physical')==1 and tx.saved_positions(m,'physical')=={}
    finally:
        m.close()


def test_native_compliance_exception_applied_renamed_and_revoked(isolated_schema,tmp_path,monkeypatch):
    """CFG-04 on PostgreSQL: serial exception rows, application to a fresh report, rename and delete."""
    import json as _json
    from test_web_ux import _device
    from netconfig import compliance, compliance_exceptions as cx
    m=_pg_manager(isolated_schema,tmp_path,monkeypatch,'exception-fixture')
    try:
        _device(m,'sw','192.0.2.9'); m.store.save('sw','hostname sw\nno ip http server\n')
        report=compliance.evaluate_fleet(m.store,m.inv.all())
        m.db.conn.execute("INSERT INTO compliance_runs (ts, standard, run_by, total, passed, failed, report) VALUES (?,?,?,?,?,?,?)",
                          (time.time(),'','t',0,0,0,_json.dumps(report)))
        m.db.conn.commit()
        rule=next(r['id'] for r in report['devices'][0]['results'] if r['status']=='fail')
        exc=cx.add(m,'appr',rule_id=rule,device='sw',reason='native',days=7)
        fresh=cx.apply(m,compliance.evaluate_fleet(m.store,m.inv.all()))
        assert fresh['exceptions_applied']==1 and fresh['devices'][0]['failed']==report['devices'][0]['failed']-1
        m.inv.rename('sw','sw2')
        assert cx.active(m)[0]['device']=='sw2' and cx.active(m)[0]['id']==exc
        m.inv.delete('sw2')
        assert cx.active(m)==[]
    finally:
        m.close()


def test_native_siem_forward_cursor_and_resend(isolated_schema,tmp_path,monkeypatch):
    """OPS-08 on PostgreSQL: start position, octet-framed TCP delivery, saved cursor and pending count."""
    from test_ops08_siem_forward import TcpCollector, enable
    from netconfig import siem_forward as sf
    m=_pg_manager(isolated_schema,tmp_path,monkeypatch,'siem-fixture')
    collector=TcpCollector()
    try:
        m.db.audit('old','before_enable','','')
        enable(m,port=collector.port,sources=['audit'])
        m.db.audit('alice','device_save','sw1','')
        assert sf.tick(m,hostname='pg')=={'audit':1}
        assert 'action="device_save"' in collector.wait(1)[0]
        st={x['source']:x for x in sf.status(m)}
        assert st['audit']['pending']==0 and st['audit']['sent_count']==1
    finally:
        collector.close();m.close()


def test_native_device_merge_and_undo(isolated_schema,tmp_path,monkeypatch):
    """DSC-04 on PostgreSQL: candidates from identity, merge in one transaction, polling skip, undo."""
    from test_web_ux import _device
    from netconfig import device_merge as dm
    m=_pg_manager(isolated_schema,tmp_path,monkeypatch,'merge-fixture')
    try:
        _device(m,'a','192.0.2.1',snmp_version='v2c');_device(m,'b','10.0.0.1',snmp_version='v2c')
        for name in ('a','b'):
            m.db.conn.execute("INSERT INTO topology_device_identity (device, chassis_serial, source, ts) VALUES (?,?,?,?)",
                              (name,'SERIAL-XYZ1','lldp',time.time()))
        m.db.conn.commit()
        assert [g['devices'] for g in dm.candidates(m)]==[['a','b']]
        merge_id=dm.merge(m,'appr','a','b','native')
        assert m.inv.get('b')['enabled']==0 and dm.candidates(m)==[]
        polled=[]
        monkeypatch.setattr(m,'snmp_poll',lambda name,**kw:polled.append(name) or {'ok':True})
        m.snmp_poll_all()
        assert polled==['a']
        dm.undo(m,'appr',merge_id)
        assert m.inv.get('b')['enabled']==1
    finally:
        m.close()


def test_native_site_outbox_and_wireless_observations(isolated_schema,tmp_path,monkeypatch):
    """SITE-08 / NET-09 on PostgreSQL: tables from the shared schema, dict rows read by column."""
    from netconfig import site_local_health as slh, web_wireless as ww
    m=_pg_manager(isolated_schema,tmp_path,monkeypatch,'site-wifi-fixture')
    try:
        box=slh.LocalAlertOutbox(m.db.conn)
        eid,inserted=box.record('foc','wan-down','OPEN','link down',epoch=1)
        assert inserted and box.record('foc','wan-down','OPEN','link down',epoch=1)[1] is False
        row,=box.pending_for_sync()
        assert row['event_id']==eid and row['site_id']=='foc' and row['summary']=='link down'
        assert box.acknowledge_synced([eid])==1 and box.pending_for_sync()==[]
        assert ww._list_observations(m.db.conn)==[]
        m.db.conn.execute("INSERT INTO wireless_observations (source_kind, controller, source_ref, ap_name, band, channel, "
                          "tx_power_dbm, client_mac, ssid, rssi_dbm, observed_ts) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                          ('MANUAL','wlc1','survey','ap-lobby','5GHz',36,None,'00:11:22:33:44:55','corp',-61,time.time()))
        m.db.conn.commit()
        obs,=ww._list_observations(m.db.conn)
        assert obs['ap_name']=='ap-lobby' and obs['channel']==36 and obs['client_mac']=='00:11:22:33:44:55'
    finally:
        m.close()


def test_native_path_traces_save_history_and_cooldown(isolated_schema,tmp_path,monkeypatch):
    """NET-07 on PostgreSQL: a measured path is saved, annotated, compared and rate limited."""
    from test_web_ux import _device
    from netconfig import path_probe
    m=_pg_manager(isolated_schema,tmp_path,monkeypatch,'path-fixture')
    try:
        _device(m,'edge','192.0.2.1');_device(m,'srv','203.0.113.9')
        clock=[time.time()]
        monkeypatch.setattr(path_probe.time,'time',lambda: clock[0])
        paths=[['192.0.2.1','198.51.100.7','203.0.113.9'],['192.0.2.1','198.51.100.99','203.0.113.9']]
        def run(host):
            return {'hops':[{'hop':n+1,'addresses':[a],'rtt_ms':1.0} for n,a in enumerate(paths.pop(0))],'reached':True,'error':''}
        first=path_probe.start(m,'srv','tester',runner=run,background=False)
        with pytest.raises(ValueError,match='less than a minute'):
            path_probe.start(m,'srv','tester',runner=run,background=False)
        clock[0]+=61
        second=path_probe.start(m,'srv','tester',runner=run,background=False)
        assert second>first
        latest,older=path_probe.history(m,'srv')
        assert latest['id']==second and latest['changed_hops']==[2] and latest['hops'][0]['devices']==['edge']
    finally:
        m.close()
