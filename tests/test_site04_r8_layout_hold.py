"""Offline layout source + cooperative host HOLD; no live host operations.
Actual files, SQLite and subprocesses; external owner/PG response fixtures.
"""
from contextlib import contextmanager
import io
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import zipfile
import xml.etree.ElementTree as ET

import pytest

from netconfig import r8_layout as layout, r8_hold as hold, r8_publish as pub, r8_cluster_plan as cluster
from netconfig import r8_quarantine as quarantine
from netconfig import config, lifecycle, postgres_backup, postgres_core, site_agent
from netconfig.db import Database
from netconfig.manager import Manager
from netconfig.vault import Vault
from test_site04_r8_fence_cluster_plan import CLUSTER_PLAN

CRAW=pub.canonical(CLUSTER_PLAN)
PLAN={'schema':1,'cluster_plan_sha256':layout.digest(CRAW),'postgres_major':17,
      'dbname':'netconfig','dbuser':'netconfig_app','port':5432,'evidence_signing':False}


def inputs(**change):
    raw=pub.canonical(PLAN|change)
    return raw,layout.digest(raw),CRAW


@pytest.fixture
def marker(tmp_path,monkeypatch):
    monkeypatch.delenv('NETCONFIG_R8_EXTERNAL_PROFILE',raising=False)
    monkeypatch.setattr(hold,'HOLD_PATH',tmp_path/'writer-hold')
    return hold.HOLD_PATH


def test_no_hold_is_standalone(marker):
    hold.require_unheld()
    db=Database(str(marker.parent/'core.db'))
    try:
        assert db.conn.execute('SELECT 1').fetchone()[0]==1
    finally:
        db.close()


@pytest.mark.parametrize('kind',['empty','corrupt','directory','broken_symlink','fifo'])
def test_any_marker_is_hold(marker,kind):
    if kind=='empty':
        marker.touch()
    elif kind=='corrupt':
        marker.write_text('bad')
    elif kind=='directory':
        marker.mkdir()
    elif kind=='broken_symlink':
        marker.symlink_to(marker.parent/'missing')
    elif kind=='fifo':
        os.mkfifo(marker)
    with pytest.raises(RuntimeError,match='HOLD'):
        hold.require_unheld()


def test_cannot_establish_absence(monkeypatch,marker):
    def denied(*a):
        raise PermissionError('synthetic')
    monkeypatch.setattr(hold.os,'lstat',denied)
    with pytest.raises(RuntimeError,match='absence'):
        hold.require_unheld()
    monkeypatch.undo()


@pytest.mark.parametrize('value',['1','yes','false','invalid'])
def test_external_env_always_hold(marker,monkeypatch,value):
    monkeypatch.setenv('NETCONFIG_R8_EXTERNAL_PROFILE',value)
    with pytest.raises(RuntimeError,match='not admitted'):
        hold.require_unheld()


def test_durable_hold_exact_retry(marker):
    v={'schema':1,'state':'test_hold'}
    hold.establish(v); assert marker.read_bytes()==pub.canonical(v)
    assert stat.S_IMODE(marker.stat().st_mode)==0o600
    hold.establish(v)
    with pytest.raises(ValueError):
        hold.establish({'schema':1,'state':'changed'})
    assert marker.read_bytes()==pub.canonical(v)


def test_corrupt_hold_never_replaced(marker):
    marker.write_bytes(b'');marker.chmod(0o600)
    with pytest.raises(ValueError):
        hold.establish({'schema':1})
    assert marker.read_bytes()==b''


def test_guard_new_manager_db_settings_and_restore(marker):
    marker.touch(); target=marker.parent/'does-not-exist'
    with pytest.raises(RuntimeError,match='HOLD'):
        Manager(str(target))
    assert not target.exists()
    with pytest.raises(RuntimeError,match='HOLD'):
        Database(str(target))
    assert not target.exists()
    class P:
        settings_file=str(target)
    with pytest.raises(RuntimeError,match='HOLD'):
        config.save_settings(P(),{})
    assert not target.exists()
    with pytest.raises(RuntimeError,match='HOLD'):
        lifecycle.restore_local_snapshot(str(target),confirm='RESTORE_LOCAL_STATE')
    with pytest.raises(RuntimeError,match='HOLD'):
        lifecycle.switch_postgres_database(str(target),'netconfig_old',confirm='SWITCH_POSTGRES_ROLLBACK')
    with pytest.raises(RuntimeError,match='HOLD'):
        lifecycle.create_local_snapshot(str(target),str(target/'snapshot'))
    with pytest.raises(RuntimeError,match='HOLD'):
        postgres_backup.restore_core_database({'core_db_backend':'postgres'},None,str(target),target_dbname='newdb',confirm='RESTORE_DATABASE')
    with pytest.raises(RuntimeError,match='HOLD'):
        postgres_backup.backup_core_database({'core_db_backend':'postgres'},None,str(target))
    assert not target.exists()


def test_existing_sqlite_transaction_rolls_back_on_hold(marker):
    db=Database(str(marker.parent/'existing.db'))
    try:
        db.conn.execute('CREATE TABLE hold_test (value TEXT)');db.conn.commit()
        with pytest.raises(RuntimeError,match='HOLD'):
            with db.conn.transaction():
                db.conn.execute('INSERT INTO hold_test VALUES (?)',('not committed',))
                marker.touch()
        with pytest.raises(RuntimeError,match='HOLD'):
            db.conn.execute('SELECT * FROM hold_test')
        # Scratch-only removal to inspect rollback; no product unhold path exists.
        marker.unlink()
        assert db.conn.execute('SELECT * FROM hold_test').fetchall()==[]
    finally:
        db.close()


def test_manual_sqlite_commit_refused_and_rolled_back(marker):
    db=Database(str(marker.parent/'existing.db'))
    try:
        db.conn.execute('CREATE TABLE hold_test (value TEXT)');db.conn.commit()
        db.conn.execute('INSERT INTO hold_test VALUES (?)',('not committed',))
        marker.touch()
        with pytest.raises(RuntimeError,match='HOLD'):
            db.conn.commit()
        marker.unlink()
        assert db.conn.execute('SELECT * FROM hold_test').fetchall()==[]
    finally:
        db.close()


def test_pg_new_connection_never_reaches_driver(marker):
    class Driver:
        def connect(self,*a,**kw):
            pytest.fail('driver called under HOLD')
    marker.touch()
    with pytest.raises(RuntimeError,match='HOLD'):
        postgres_core.PostgresDatabase(params={},driver=Driver())


def test_pg_existing_transaction_rolls_back(marker):
    class Raw:
        committed=False;rolled_back=False
        @contextmanager
        def transaction(self):
            try:
                yield
            except BaseException:
                self.rolled_back=True;raise
            else:
                self.committed=True
        def execute(self,*a):
            pytest.fail('driver called under HOLD')
    raw=Raw();conn=postgres_core.PostgresConn(raw)
    with pytest.raises(RuntimeError,match='HOLD'):
        with conn.transaction():
            marker.touch()
    assert raw.rolled_back and not raw.committed
    with pytest.raises(RuntimeError,match='HOLD'):
        conn.execute('SELECT 1')


def test_vault_guard_refuses_even_existing_instance(marker):
    vault=Vault(str(marker.parent/'vault'))
    marker.touch()
    with pytest.raises(RuntimeError,match='HOLD'):
        vault.create('synthetic-test')
    assert not (marker.parent/'vault').exists() and not (marker.parent/'vault.lock').exists()


def test_site_tick_cancels_active_workers(marker):
    class Worker:
        stopped=False
        def stop(self):
            self.stopped=True
    worker=Worker();a=object.__new__(site_agent.Agent)
    a.config={'site':'branch'}  # existing Collector admission wrapper requires configuration
    a.active={'job':(worker,0)};a.jobs={'job':{}};a.due={'job':0}
    marker.touch()
    with pytest.raises(RuntimeError,match='HOLD'):
        a.tick()
    assert worker.stopped and not a.active and not a.jobs and not a.due
    with pytest.raises(RuntimeError,match='HOLD'):
        site_agent._exchange({'config':{'site':'branch'}})


def test_read_only_lifecycle_verification_remains_available(marker):
    marker.touch()
    assert lifecycle.retention_candidates(str(marker.parent),keep=1)==[]


@pytest.mark.parametrize('change',[{'schema':True},{'schema':2},{'cluster_plan_sha256':'0'*64},
    {'postgres_major':18},{'postgres_major':16},{'port':True},{'port':0},{'port':65536},
    {'evidence_signing':1},{'dbname':'all'},{'dbuser':'postgres'},{'dbuser':'pg_monitor'},
    {'dbname':'template1'},{'dbname':'bad name'},{'dbuser':'user\nlocal all all trust'},
    {'dbuser':'bad,role'},{'extra':True}])
def test_invalid_layout(change):
    with pytest.raises(ValueError):
        layout.parse(*inputs(**change))


def test_exact_plan_and_bundle():
    raw,confirm,cr=inputs();p,c=layout.parse(raw,confirm,cr)
    assert p==PLAN and c==CLUSTER_PLAN
    payload=layout.bundle(raw,confirm,cr);assert payload==layout.bundle(raw,confirm,cr)
    with zipfile.ZipFile(io.BytesIO(payload)) as z:
        assert z.testzip() is None
        m=json.loads(z.read('review/manifest.json'))
        assert set(z.namelist())=={'review/manifest.json',*('review/'+name for name in m['files'])}
        for name,h in m['files'].items():
            assert layout.digest(z.read('review/'+name))==h
        assert m['writer_admission'] is False and m['ha_rejoin_authorized'] is False
        assert m['shared_app_home']==CLUSTER_PLAN['mountpoint']+'/netconfig'
        assert m['shared_pgdata']==CLUSTER_PLAN['mountpoint']+'/postgresql'
        for f in z.infolist():
            assert stat.S_IMODE(f.external_attr>>16)==0o600
        for name in m['files']:
            if name.endswith('service.d/'+layout.DROPIN):
                text=z.read('review/'+name)
                assert b'ExecStartPre=\nExecStartPre=/usr/bin/false' in text and b'RefuseManualStart=yes' in text
        web=z.read('review/etc/systemd/system/netconfig-web.service.d/'+layout.DROPIN)
        assert b'EnvironmentFile=\nEnvironment=NETCONFIG_HOME=' in web
        assert b'NETCONFIG_R8_EXTERNAL_PROFILE=1' in web and b'StateDirectory=\nReadWritePaths=\n' in web
        assert b'LoadCredential=vault-master:/etc/netconfig-r8-secrets/vault-master' in web
        assert b'LoadCredential=postgres-core-password:/etc/netconfig-r8-secrets/postgres-core-password' in web
        assert b'RequiresMountsFor=' not in web
        pg=z.read('review/postgresql/postgresql.conf');assert b"listen_addresses = ''" in pg
        hba=z.read('review/postgresql/pg_hba.conf');assert b'local netconfig netconfig_app scram-sha-256' in hba and b'trust' not in hba
        settings=json.loads(z.read('review/settings-overlay.json'));assert settings['pg_host']=='/run/postgresql' and settings['core_db_backend']=='postgres'
        assert 'evidence_signing_required' not in settings  # do not turn off signing by overlay
        g=ET.fromstring(z.read('review/cluster-group.xml')); assert all(x.get('value')=='Stopped' for x in g.findall(".//nvpair[@name='target-role']"))


def test_signing_config_included_only_when_selected():
    p,c=layout.parse(*inputs(evidence_signing=True));assert layout.overlay(p)['evidence_signing_required'] is True
    assert 'evidence-signing-key.pem' in layout.credentials(p)
    assert b'LoadCredential=evidence-signing-key.pem:' in layout.dropins(p,c)['etc/systemd/system/netconfig-web.service.d/'+layout.DROPIN]


def test_wrong_plan_digest():
    raw,_,cr=inputs()
    with pytest.raises(ValueError):
        layout.bundle(raw,'0'*64,cr)
    with pytest.raises(ValueError):
        layout.bundle(raw+b'\n',layout.digest(raw+b'\n'),cr)


def test_offline_cli_bundle(tmp_path):
    tmp_path.chmod(0o700);raw,confirm,cr=inputs()
    for name,data in ((layout.PLAN,raw),(cluster.PLAN,cr)):
        f=tmp_path/name;f.write_bytes(data);f.chmod(0o600)
    cmd=[sys.executable,'-m','netconfig.r8_layout','--state',str(tmp_path),'--confirm-plan-sha256',confirm]
    r=subprocess.run(cmd,capture_output=True,check=True);assert r.stdout==layout.bundle(raw,confirm,cr) and not r.stderr
    r=subprocess.run(cmd[:-1]+['0'*64],capture_output=True);assert r.returncode==2 and b'HOLD' in r.stderr and not r.stdout


@pytest.fixture
def prepared(tmp_path):
    """Real scratch files on separate devices. No credentials from the host."""
    import tempfile
    # The inherited test harness may already use /dev/shm. Use an independent
    # device for the synthetic root-only credential directory.
    other='/tmp' if os.stat(tmp_path).st_dev==os.stat('/dev/shm').st_dev else '/dev/shm'
    with tempfile.TemporaryDirectory(prefix='nc-r8-layout-',dir=other) as secret:
        secret=Path(secret);secret.chmod(0o700)
        p,c=layout.parse(*inputs());root=tmp_path/'shared';root.mkdir();app=root/'netconfig';pg=root/'postgresql'
        app.mkdir();app.chmod(0o750);pg.mkdir();pg.chmod(0o700)
        def put(path,data,mode=0o600):
            path.write_bytes(data);path.chmod(mode)
        put(app/'settings.json',pub.canonical(layout.overlay(p)|{'keep_versions':17}));put(app/'credentials.vault',b'synthetic encrypted blob')
        for n,data in {'PG_VERSION':b'17\n','postgresql.conf':layout.pg_config(p,c),'pg_hba.conf':layout.pg_hba(p),'pg_ident.conf':b'# No user maps in this profile\n','postgresql.auto.conf':b'# empty\n'}.items():
            put(pg/n,data)
        for n in ('base','pg_wal','pg_tblspc','global'):
            (pg/n).mkdir(mode=0o700)
        put(pg/'global/pg_control',b'synthetic control file')
        for n in layout.credentials(p):
            put(secret/n,b'synthetic credential')
        yield p,c,root,secret,put


def check(prepared):
    p,c,root,secret,_=prepared
    a=os.open(root,os.O_RDONLY|os.O_DIRECTORY);b=os.open(secret,os.O_RDONLY|os.O_DIRECTORY)
    try:
        return layout.verify_files(p,c,a,b,(os.getuid(),os.getgid()),(os.getuid(),os.getgid()))
    finally:
        os.close(a);os.close(b)


def test_real_prepared_files_observed_without_secrets(prepared,monkeypatch):
    # Ensure the credential files are never read into Python via regular(read=True).
    orig=layout.regular
    def checked(*a,**kw):
        if a[1] in ('credentials.vault','vault-master','postgres-core-password'):
            assert not kw.get('read')
        return orig(*a,**kw)
    monkeypatch.setattr(layout,'regular',checked)
    result=check(prepared);assert result['state']=='prepared_layout_observed' and not result['secrets_read'] and not result['writer_admission']


@pytest.mark.parametrize('case',['wrong_pg_version','wrong_pg_hba','pg_override','tablespace','pid','wal_symlink','vault_link','secret_link','secret_permissions','settings_remote','history_remote','signing_required','missing_vault','app_perms','pg_perms','control_missing','vault_perms','settings_bool_port'])
def test_prepared_layout_refusals(prepared,case):
    p,c,root,secret,put=prepared;app=root/'netconfig';pg=root/'postgresql'
    if case=='wrong_pg_version':
        put(pg/'PG_VERSION',b'16\n')
    elif case=='wrong_pg_hba':
        put(pg/'pg_hba.conf',b'local all all trust\n')
    elif case=='pg_override':
        put(pg/'postgresql.auto.conf',b"listen_addresses='*'\n")
    elif case=='tablespace':
        (pg/'pg_tblspc/123').symlink_to(root)
    elif case=='pid':
        put(pg/'postmaster.pid',b'1\n')
    elif case=='wal_symlink':
        (pg/'pg_wal').rmdir();(pg/'pg_wal').symlink_to(root)
    elif case=='vault_link':
        os.link(app/'credentials.vault',app/'extra')
    elif case=='secret_link':
        (secret/'vault-master').unlink();(secret/'vault-master').symlink_to(app/'credentials.vault')
    elif case=='secret_permissions':
        (secret/'vault-master').chmod(0o644)
    elif case=='settings_remote':
        put(app/'settings.json',pub.canonical(layout.overlay(p)|{'pg_host':'10.0.0.1'}))
    elif case=='history_remote':
        put(app/'settings.json',pub.canonical(layout.overlay(p)|{'if_history_pg_host':'10.0.0.1'}))
    elif case=='signing_required':
        put(app/'settings.json',pub.canonical(layout.overlay(p)|{'evidence_signing_required':True}))
    elif case=='missing_vault':
        (app/'credentials.vault').unlink()
    elif case=='app_perms':
        app.chmod(0o777)
    elif case=='pg_perms':
        pg.chmod(0o755)
    elif case=='control_missing':
        (pg/'global/pg_control').unlink()
    elif case=='vault_perms':
        (app/'credentials.vault').chmod(0o644)
    elif case=='settings_bool_port':
        put(app/'settings.json',pub.canonical(layout.overlay(p)|{'pg_port':True}))
    with pytest.raises((OSError,ValueError)):
        check(prepared)


def test_shared_secret_filesystem_refused(prepared):
    p,c,root,_,_=prepared;a=os.open(root,os.O_RDONLY|os.O_DIRECTORY)
    try:
        with pytest.raises(ValueError):
            layout.verify_files(p,c,a,a,(0,0),(0,0))
    finally:
        os.close(a)


def test_raw_scheduler_paths_refuse_before_dispatch(marker):
    import threading
    class Raw:
        def transaction(self):
            pytest.fail('raw scheduler transaction started')
    db=object.__new__(postgres_core.PostgresDatabase)
    db.conn=postgres_core.PostgresConn(Raw())
    marker.touch()
    with pytest.raises(RuntimeError,match='HOLD'):
        db.claim_distributed_task('queue','worker',1)
    with pytest.raises(RuntimeError,match='HOLD'):
        db.recover_expired_distributed_tasks(1)


def test_other_history_and_archive_entries_refuse(marker):
    from netconfig.ifhistory import PgHistory
    from netconfig.netflow_history import PgFlowHistory
    from netconfig.store import ConfigStore
    from netconfig.session import SessionRecorder
    from netconfig.history_maintenance import HistoryMaintenance
    root=marker.parent
    store=ConfigStore(str(root/'configs')); rec=SessionRecorder(str(root/'sessions'))
    marker.touch()
    for cls in (PgHistory,PgFlowHistory):
        history=cls(params={})
        with pytest.raises(RuntimeError,match='HOLD'):
            history._connect()
    with pytest.raises(RuntimeError,match='HOLD'):
        store.save('device','synthetic config')
    with pytest.raises(RuntimeError,match='HOLD'):
        store.rename('a','b')
    with pytest.raises(RuntimeError,match='HOLD'):
        rec.write('device',b'data')
    maintenance=object.__new__(HistoryMaintenance)
    with pytest.raises(RuntimeError,match='HOLD'):
        maintenance.run_once()
    assert not list((root/'configs').iterdir()) and not list((root/'sessions').iterdir())


def test_existing_spool_held_without_deleting_evidence(marker):
    path=marker.parent/'spool.db';spool=site_agent.Spool(path,'generation')
    try:
        spool.append('job',[],1);assert spool.pending()==1
        marker.touch()
        with pytest.raises(RuntimeError,match='HOLD'):
            spool.append('job',[],2)
        with pytest.raises(RuntimeError,match='HOLD'):
            spool.drop(1)
        with pytest.raises(RuntimeError,match='HOLD'):
            spool.acknowledge(1)
        with pytest.raises(RuntimeError,match='HOLD'):
            spool.prune_route_cursors({})
        with pytest.raises(RuntimeError,match='HOLD'):
            spool.append_snapshot('job',[],1)
        assert spool.pending()==1
    finally:
        spool.close()
    with pytest.raises(RuntimeError,match='HOLD'):
        site_agent.Spool(path,'generation')
    with pytest.raises(RuntimeError,match='HOLD'):
        with site_agent.spool_lock(path):
            pytest.fail('held spool lock opened')


def test_prepared_hold_and_service_files_exact(prepared,marker,monkeypatch):
    p,c,root,_,put=prepared;raw,confirm,cr=inputs()
    put(marker,pub.canonical({'schema':1,'state':'prepared_profile_hold','layout_plan_sha256':confirm}))
    # Read exact generated files from scratch instead of host /etc.
    for name,contents in layout.dropins(p,c).items():
        target=root/name;target.parent.mkdir(parents=True,exist_ok=True);put(target,contents)
    @contextmanager
    def scratch_directory(path):
        fd=os.open(root/str(path).lstrip('/'),os.O_RDONLY|os.O_DIRECTORY)
        try:
            yield fd
        finally:
            os.close(fd)
    monkeypatch.setattr(layout,'root_directory',scratch_directory)
    assert layout.verify_service_files(p,c,confirm)==layout.prepared_hold_sha(confirm)
    target=root/next(iter(layout.dropins(p,c)));target.write_bytes(b'[Service]\n')
    with pytest.raises(ValueError):
        layout.verify_service_files(p,c,confirm)
    with pytest.raises(ValueError):
        layout.verify_service_files(p,c,'0'*64)


def test_direct_offline_recovery_helper_refuses_hold(marker):
    from netconfig.restore_fence import offline_recovery,OFFLINE_CONFIRM
    marker.touch()
    with pytest.raises(RuntimeError,match='HOLD'):
        with offline_recovery(str(marker.parent/'unused'),OFFLINE_CONFIRM):
            pytest.fail('offline recovery began')


def test_offline_recovery_cannot_publish_ready_after_hold(marker):
    from netconfig.restore_fence import offline_recovery,OFFLINE_CONFIRM,marker_path
    home=marker.parent/'home';home.mkdir()
    with pytest.raises(RuntimeError,match='HOLD'):
        with offline_recovery(str(home),OFFLINE_CONFIRM) as epoch:
            marker.touch()
    assert marker_path(str(home)).read_text().strip()=='pending:'+epoch


def test_owner_inspection_reuses_existing_observation_and_binds_layout(prepared,marker,monkeypatch,tmp_path):
    from types import SimpleNamespace
    p,c,root,secret,put=prepared
    state=tmp_path/'custody';state.mkdir();state.chmod(0o700)
    c=c|{'state_dir':str(state)}
    # Production parser requires /var/lib custody; exercise integration by
    # substituting only the already separately tested plan parsing in scratch.
    raw,confirm,cr=inputs();monkeypatch.setattr(layout,'parse',lambda *args:(p,c))
    op={'schema':1,'node':'owner','active_owner':'owner','boot_id':'01234567-0123-0123-0123-0123456789ab',
        'checkpoint_sha256':'a'*64,**{k:c[k] for k in ('mountpoint','vg_uuid','lv_uuid','postgres_unit')}}
    owner_raw=pub.canonical(op);owner_confirm=layout.digest(owner_raw);put(state/quarantine.OWNER_PLAN,owner_raw)
    # Exact real prepared config fixture; local service observations are separate.
    dev=os.stat(root).st_dev
    observed={'checkpoint':{'epoch':3},'storage':{'device':f'{os.major(dev)}:{os.minor(dev)}'}}
    calls=[]
    def observe(s,d):
        calls.append((s,d));return observed
    monkeypatch.setattr(quarantine,'observe_owner',observe)
    @contextmanager
    def scratch_dirs(path):
        fd=os.open(secret if Path(path)==layout.SECRET_DIR else root,os.O_RDONLY|os.O_DIRECTORY)
        try:
            yield fd
        finally:
            os.close(fd)
    monkeypatch.setattr(layout,'root_directory',scratch_dirs)
    monkeypatch.setattr(layout,'verify_service_files',lambda *a:layout.prepared_hold_sha(confirm))
    # Non-root distinct service IDs in actual code, root-owned synthetic files
    # in this fixture. Observe the expected service ID arguments separately.
    monkeypatch.setattr(layout.pwd,'getpwnam',lambda name:SimpleNamespace(pw_uid=991 if name=='netconfig' else 992,pw_gid=991 if name=='netconfig' else 992))
    orig=layout.verify_files
    def verify(p,c,a,b,app,pg):
        assert app==(991,991) and pg==(992,992)
        return orig(p,c,a,b,(os.getuid(),os.getgid()),(os.getuid(),os.getgid()))
    monkeypatch.setattr(layout,'verify_files',verify)
    result=layout.inspect(str(state),raw,confirm,cr,owner_confirm)
    assert result['checkpoint']=={'epoch':3} and result['exact_held_dropins_observed'] and not result['writer_admission']
    assert calls==[(str(state),owner_confirm)]*2
    def changed(s,d):
        calls.append((s,d));return observed|{'checkpoint':{'epoch':len(calls)}}
    monkeypatch.setattr(quarantine,'observe_owner',changed)
    with pytest.raises(ValueError,match='changed'):
        layout.inspect(str(state),raw,confirm,cr,owner_confirm)


@pytest.mark.parametrize('change',['none','old-hba','standby','recovery','backup','map','pid','running'])
def test_held_maintenance_layout_real_files(prepared,change):
    p,c,root,secret,put=prepared;pg=root/'postgresql'
    if change!='old-hba':
        put(pg/'pg_hba.conf',layout.maintenance_hba())
    names={'standby':'standby.signal','recovery':'recovery.signal','backup':'backup_label','map':'tablespace_map','pid':'postmaster.pid','running':'postmaster.pid'}
    if change in names:
        put(pg/names[change],b'synthetic\n')
    a=os.open(root,os.O_RDONLY|os.O_DIRECTORY);b=os.open(secret,os.O_RDONLY|os.O_DIRECTORY)
    try:
        def verify():
            return layout.verify_files(p,c,a,b,(os.getuid(),os.getgid()),(os.getuid(),os.getgid()),maintenance=True,running=change=='running')
        if change in ('none','running'):
            assert verify()['writer_admission'] is False
        else:
            with pytest.raises((OSError,ValueError)):
                verify()
    finally:
        os.close(a);os.close(b)
