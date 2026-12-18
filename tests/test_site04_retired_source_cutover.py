"""R8 same-cluster retired-source cutover, local files and fake PG boundary.

No server, TLS session, credential grant, or multi-host qualification is claimed.
"""
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import subprocess

import pytest

from netconfig import lifecycle as lc, postgres_core as pg, restore_fence as fence
from netconfig import postgres_backup as backup

CONF = fence.OFFLINE_CONFIRM
SWITCH = 'SWITCH_POSTGRES_ROLLBACK'
SETTINGS = dict(core_db_backend='postgres', pg_host='db.example.test', pg_port=5432,
                pg_dbname='source', pg_user='netconfig', pg_sslmode='verify-full')
PARAMS = pg.postgres_params(dict(SETTINGS, pg_dbname='target'), password='fixture-password')
ROW = dict(source_database='source', source_oid=17001, target_database='target', target_oid=17002,
           source_open=False, target_open=True, source_template=False, target_template=False,
           in_recovery=False, read_only='off', cluster_id='7390123456789012345', source_sessions=0,
           source_prepared=0, target_sessions=0, target_prepared=0)


class Cursor:
    def __init__(self, rows):
        self.rows = list(rows)
    def fetchone(self):
        return self.rows.pop(0) if self.rows else None


class Raw:
    def __init__(self, row=ROW, *, fail=False, extra=False):
        self.row = row
        self.fail = fail
        self.extra = extra
        self.closed = False
        self.calls = []
        self.depth = 0
    @contextmanager
    def transaction(self):
        self.depth += 1
        try:
            yield
        finally:
            self.depth -= 1
    def execute(self, sql, params=()):
        self.calls.append((sql, params))
        assert self.depth == 1
        if sql.startswith('SET LOCAL'):
            assert not params
            return Cursor([])
        assert sql == pg._FENCE_QUERY and params == ('source',)
        if self.fail:
            raise RuntimeError('fixture private server error')
        return Cursor([] if self.row is None else [dict(self.row)] * (2 if self.extra else 1))
    def close(self):
        self.closed = True


class Driver:
    def __init__(self, *raws):
        self.raws = list(raws)
        self.calls = []
    def connect(self, *args, **kwargs):
        assert not args
        self.calls.append(kwargs)
        return self.raws.pop(0)


def observed(raw=None):
    return pg.check_retired_source(raw or Raw(), PARAMS, 'source', cutover=True)


def home_fixture(tmp_path):
    home = tmp_path / 'home'; home.mkdir()
    (home / 'settings.json').write_text(json.dumps(SETTINGS))
    return home


def switch(home, *, verify=True, confirm=CONF):
    return lc.switch_postgres_database(str(home), 'target', confirm=SWITCH,
                                       offline_confirm=confirm, verify_source_fence=verify)


def install_probe(monkeypatch, driver):
    original = pg.capture_retired_source
    monkeypatch.setattr('netconfig.credentials.postgres_core_password', lambda: ('fixture-password','fixture'))
    monkeypatch.setattr(pg, 'capture_retired_source', lambda *args: original(*args, driver=driver))


def test_capture_uses_fixed_read_only_catalog_query_and_verified_tls():
    raw = Raw(); driver = Driver(raw)
    proof = pg.capture_retired_source(SETTINGS, 'fixture-password', 'target', driver=driver)
    assert proof == observed() and raw.closed
    assert set(proof) == pg._FENCE_FIELDS and 'fixture-password' not in json.dumps(proof)
    assert driver.calls[0]['sslmode'] == 'verify-full' and driver.calls[0]['gssencmode'] == 'disable'
    assert driver.calls[0]['dbname'] == 'target' and driver.calls[0]['autocommit'] is True
    assert len(raw.calls) == 2 and 'pg_catalog.pg_stat_activity' in raw.calls[1][0]
    assert 'pg_catalog.pg_prepared_xacts' in raw.calls[1][0]
    assert 'pg_catalog.pg_control_system' in raw.calls[1][0]


@pytest.mark.parametrize('field,value', [
    ('source_open', True), ('target_open', False), ('source_template', True), ('target_template', True),
    ('source_sessions', 1), ('source_prepared', 1), ('target_sessions', 1), ('target_prepared', 1),
    ('source_sessions', None), ('source_sessions', False), ('in_recovery', True), ('read_only', 'on'),
    ('source_database', 'other'), ('target_database', 'other'), ('source_oid', 17002),
    ('target_oid', 0), ('cluster_id', 'invalid'), ('source_open', 0),
])
def test_catalog_refusal(field,value):
    with pytest.raises(RuntimeError, match='Retired-source fence'):
        observed(Raw(dict(ROW, **{field:value})))


@pytest.mark.parametrize('kwargs', [dict(row=None),dict(fail=True),dict(extra=True)])
def test_missing_ambiguous_or_inaccessible_catalog_refused_without_private_error(kwargs):
    with pytest.raises(RuntimeError, match='catalog check unavailable') as e:
        observed(Raw(**kwargs))
    assert 'fixture private' not in str(e.value)


@pytest.mark.parametrize('change', [dict(sslmode='require'),dict(host='a,b'),dict(host='/run/postgres'),
    dict(host=''),dict(user=''),dict(password=None),dict(dbname='host=x dbname=y'),dict(port=0)])
def test_unsafe_endpoint_refuses_before_any_sql(change):
    raw = Raw()
    with pytest.raises(RuntimeError, match='endpoint'):
        pg.check_retired_source(raw, dict(PARAMS, **change), 'source', cutover=True)
    assert not raw.calls


def test_real_local_cutover_binds_fence_to_exact_ready_epoch_and_refuses_old_switch(tmp_path,monkeypatch):
    home=home_fixture(tmp_path); raw=Raw(); install_probe(monkeypatch,Driver(raw))
    assert not fence.marker_path(home).exists()
    result=switch(home)
    assert result['switched'] and not result['ha_rejoin_authorized'] and result['collector_repair_required']
    saved=json.loads((home/'settings.json').read_text()); record=saved[pg.RETIRED_SOURCE_FENCE]
    assert record==result['retired_source_fence'] and saved['pg_dbname']=='target'
    assert record['local_epoch']==fence.current(home) and not fence.ha_rejoin_allowed(home)
    assert pg.configured_recovery_fence(saved,home=home)==observed()
    assert (home/'settings.json').stat().st_mode & 0o777 == 0o600
    assert raw.closed and 'fixture-password' not in json.dumps(saved)
    for verify in (True,False):
        with pytest.raises(lc.LifecycleError,match='Existing retired-source'):
            switch(home,verify=verify)
    with pytest.raises(lc.LifecycleError,match='Existing retired-source'):
        lc.switch_postgres_database(str(home),'source',confirm=SWITCH,offline_confirm=CONF)


def test_failed_catalog_preserves_settings_and_never_publishes_epoch(tmp_path,monkeypatch):
    home=home_fixture(tmp_path); raw=Raw(dict(ROW,source_sessions=1)); install_probe(monkeypatch,Driver(raw))
    before=(home/'settings.json').read_bytes()
    with pytest.raises(lc.LifecycleError,match='not verified'):
        switch(home)
    assert (home/'settings.json').read_bytes()==before and not fence.marker_path(home).exists()
    assert raw.closed


def test_recovery_lock_and_explicit_confirmation_precede_catalog(tmp_path,monkeypatch):
    home=home_fixture(tmp_path); driver=Driver(Raw()); install_probe(monkeypatch,driver)
    with pytest.raises(lc.LifecycleError,match='ALL_NETCONFIG_WRITERS_STOPPED'):
        switch(home,confirm='NO')
    with fence.offline_recovery(home,CONF):
        with pytest.raises(lc.LifecycleError,match='Another offline recovery'):
            switch(home)
    assert not driver.calls


def test_pending_cutover_epoch_refuses_db_bootstrap_before_connection(tmp_path,monkeypatch):
    home=home_fixture(tmp_path); install_probe(monkeypatch,Driver(Raw()))
    original=fence._publish
    def fail_ready(path,value):
        if value.startswith('ready:'):
            raise OSError('fixture ready publication failure')
        original(path,value)
    monkeypatch.setattr(fence,'_publish',fail_ready)
    with pytest.raises(lc.LifecycleError,match='fixture ready'):
        switch(home)
    saved=json.loads((home/'settings.json').read_text()); assert saved['pg_dbname']=='target'
    assert fence.marker_path(home).read_text().startswith('pending:')
    driver=Driver()
    with pytest.raises(RuntimeError,match='Offline recovery incomplete'):
        pg.build_core_database(saved,str(home/'inventory.db'),password='fixture-password',driver=driver)
    assert not driver.calls


@pytest.mark.parametrize('mutation', ['missing','different','sqlite','malformed','no_home'])
def test_custody_epoch_and_backend_required_before_bootstrap(tmp_path,monkeypatch,mutation):
    home=home_fixture(tmp_path); install_probe(monkeypatch,Driver(Raw())); switch(home)
    saved=json.loads((home/'settings.json').read_text()); driver=Driver()
    if mutation=='missing':
        fence.marker_path(home).unlink()
    elif mutation=='different':
        fence.marker_path(home).write_text('ready:'+'f'*64+'\n')
    elif mutation=='sqlite':
        saved['core_db_backend']='sqlite'
    elif mutation=='malformed':
        saved[pg.RETIRED_SOURCE_FENCE]=None
    if mutation=='no_home':
        report=pg.preflight_core_postgres(saved,password='fixture-password',driver=driver)
        assert not report['ok'] and 'ready local recovery epoch' in report['error']
    else:
        with pytest.raises(RuntimeError,match='Retired-source'):
            pg.build_core_database(saved,str(home/'inventory.db'),password='fixture-password',driver=driver)
    assert not driver.calls and not (home/'inventory.db').exists()


def bare_db(driver,witness):
    db=object.__new__(pg.PostgresDatabase);db._driver=driver;db._conninfo=None
    db._connect_kwargs=dict(PARAMS,autocommit=True);db._recovery_fence=witness
    return db


@pytest.mark.parametrize('change', [dict(source_open=True),dict(source_sessions=1),dict(source_prepared=1),
    dict(cluster_id='7390123456789012346'),dict(source_oid=17003),dict(target_oid=17004),dict(in_recovery=True)])
def test_every_new_raw_connection_checks_exact_source_and_target_before_use(change):
    old=Raw();replacement=Raw(dict(ROW,**change)); driver=Driver(old,replacement)
    db=bare_db(driver,observed()); assert db._connect_raw() is old
    with pytest.raises(RuntimeError,match='Retired-source fence'):
        db._connect_raw()
    assert replacement.closed and not old.closed
    assert all(c['sslmode']=='verify-full' and c['gssencmode']=='disable' for c in driver.calls)


def test_runtime_connections_allow_other_target_sessions_but_not_changed_endpoint():
    raw=Raw(dict(ROW,target_sessions=3)); driver=Driver(raw); db=bare_db(driver,observed())
    assert db._connect_raw() is raw
    db._connect_kwargs['host']='changed.example.test'
    with pytest.raises(RuntimeError,match='identity/configuration'):
        db._connect_raw()
    assert len(driver.calls)==1


def test_new_bootstrap_refuses_changed_fence_before_schema_ddl(tmp_path,monkeypatch):
    home=home_fixture(tmp_path); install_probe(monkeypatch,Driver(Raw())); switch(home)
    saved=json.loads((home/'settings.json').read_text()); raw=Raw(dict(ROW,source_open=True))
    with pytest.raises(RuntimeError,match='source not closed'):
        pg.build_core_database(saved,str(home/'inventory.db'),password='fixture-password',driver=Driver(raw))
    assert raw.closed and len(raw.calls)==2


def test_atomic_restore_uses_single_transaction_and_rejects_conninfo_targets(tmp_path,monkeypatch):
    dump=tmp_path/'fixture.dump';dump.write_bytes(b'fixture');digest=hashlib.sha256(dump.read_bytes()).hexdigest()
    monkeypatch.setattr(backup,'_tool',lambda name:'/fixture/'+name)
    calls=[]
    def runner(argv,**kwargs):
        calls.append(argv);return subprocess.CompletedProcess(argv,0,'','')
    for target in ('dbname=source','postgresql://db.example.test/source','postgres://db.example.test/source'):
        with pytest.raises(backup.PostgresBackupError,match='literal'):
            backup.restore_core_database(SETTINGS,'fixture-password',str(dump),target_dbname=target,
                                         confirm='RESTORE_DATABASE',expected_sha256=digest,runner=runner)
    assert not calls
    result=backup.restore_core_database(SETTINGS,'fixture-password',str(dump),target_dbname='target',
                                       confirm='RESTORE_DATABASE',expected_sha256=digest,runner=runner)
    assert result['restored'] and '--single-transaction' in calls[0] and '--exit-on-error' in calls[0]
    assert calls[0][calls[0].index('--dbname')+1]=='target'


def test_default_tuple_cursor_supported():
    from types import SimpleNamespace
    class TupleRaw(Raw):
        def execute(self,sql,params=()):
            cur=super().execute(sql,params)
            if sql == pg._FENCE_QUERY:
                cur.description=[SimpleNamespace(name=k) for k in ROW]
                cur.rows=[tuple(r.values()) for r in cur.rows]
            return cur
    assert observed(TupleRaw())==observed()


def test_existing_snapshot_cannot_discard_new_custody_record(tmp_path,monkeypatch):
    home=home_fixture(tmp_path); cfg=tmp_path/'missing.default'; snap=tmp_path/'snapshot'
    lc.create_local_snapshot(str(home),str(snap),config_path=str(cfg),min_free_bytes=0)
    install_probe(monkeypatch,Driver(Raw())); switch(home)
    before=(home/'settings.json').read_bytes(); ready=fence.marker_path(home).read_bytes()
    with pytest.raises(lc.LifecycleError,match='cannot replace a retired-source'):
        lc.restore_local_snapshot(str(snap),home=str(home),config_path=str(cfg),confirm=lc.CONFIRM_RESTORE,offline_confirm=CONF)
    assert (home/'settings.json').read_bytes()==before and fence.marker_path(home).read_bytes()==ready


def test_custody_bearing_snapshot_cannot_reinstate_old_epoch(tmp_path,monkeypatch):
    home=home_fixture(tmp_path); install_probe(monkeypatch,Driver(Raw())); switch(home)
    cfg=tmp_path/'missing.default'; snap=tmp_path/'snapshot'
    lc.create_local_snapshot(str(home),str(snap),config_path=str(cfg),min_free_bytes=0)
    (home/'settings.json').write_text(json.dumps(SETTINGS))
    with pytest.raises(lc.LifecycleError,match='cannot replace a retired-source'):
        lc.restore_local_snapshot(str(snap),home=str(home),config_path=str(cfg),confirm=lc.CONFIRM_RESTORE,offline_confirm=CONF)


def test_cli_offline_dispatch_exercises_real_cutover(tmp_path,monkeypatch,capsys):
    from netconfig import cli
    home=home_fixture(tmp_path); install_probe(monkeypatch,Driver(Raw()))
    args=cli.build_parser().parse_args(['--home',str(home),'lifecycle','switch-postgres-rollback',
          '--target-dbname','target','--confirm',SWITCH,'--offline-confirm',CONF,'--verify-source-fence'])
    cli._cmd_lifecycle_offline(args)
    result=json.loads(capsys.readouterr().out)
    assert result['switched'] and not result['ha_rejoin_authorized']
    assert result['retired_source_fence']['local_epoch']==fence.current(home)


def test_core_settings_form_refuses_online_endpoint_change(tmp_path,monkeypatch):
    from netconfig.manager import Manager
    from test_r67_2_fresh_postgres_hardening import _start_web, _request, web
    manager=Manager(str(tmp_path/'fixture')); server,thread,sid,csrf=_start_web(manager)
    manager.settings[pg.RETIRED_SOURCE_FENCE] = dict(observed(), local_epoch='a'*64)
    def unexpected(*args, **kwargs):
        pytest.fail('custody-bound online core save must not reach preflight')
    monkeypatch.setattr(pg,'preflight_core_postgres',unexpected)
    try:
        status, body, _ = _request(server,'GET','/settings?section=db',sid=sid)
        assert status==200 and 'online changes are refused' in body
        status, body, _ = _request(server,'POST','/settings-save',{
            'csrf':csrf,'section':'db','db_scope':'core','core_db_backend':'sqlite',
            'pg_host':'other','pg_dbname':'other'},sid=sid)
        assert status==400 and 'offline retired-source custody record' in body
        assert pg.RETIRED_SOURCE_FENCE in manager.settings and manager.settings['pg_dbname']!='other'
    finally:
        server.shutdown();server.server_close();thread.join(timeout=5);web._SESSIONS.clear();manager.close()


def test_dedicated_transaction_refuses_before_callback_if_fence_changed():
    import threading
    raw=Raw(dict(ROW,source_open=True)); db=bare_db(Driver(raw),observed())
    db._transaction_retry_attempts=3; db._transaction_budget=threading.BoundedSemaphore(1)
    db._transaction_acquire_timeout=.1
    def callback(conn):
        pytest.fail('application transaction entered without custody')
    with pytest.raises(RuntimeError,match='source not closed'):
        db.run_retryable_transaction(callback)
    assert raw.closed and db._transaction_budget.acquire(blocking=False)
    db._transaction_budget.release()


def test_lost_read_is_not_replayed_to_unfenced_replacement():
    from test_r62_postgres_hardening import Raw as BrokenRaw
    broken=BrokenRaw('08006','SELECT'); raw=Raw(dict(ROW,source_open=True))
    db=bare_db(Driver(raw),observed()); conn=pg.PostgresConn(broken,reconnect=db._connect_raw)
    with pytest.raises(RuntimeError,match='source not closed'):
        conn.execute('SELECT 1 AS application_query')
    assert raw.closed and len(raw.calls)==2 and len(broken.calls)==1
    assert all('application_query' not in sql for sql,_ in raw.calls)


def test_capture_connection_errors_are_redacted():
    class Failing:
        @staticmethod
        def connect(**kwargs):
            raise RuntimeError('private fixture credential fixture-password')
    with pytest.raises(RuntimeError, match='target connection unavailable') as e:
        pg.capture_retired_source(SETTINGS,'fixture-password','target',driver=Failing())
    assert 'fixture-password' not in str(e.value)
