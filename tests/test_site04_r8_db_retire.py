"""R8 isolated DB login retirement: real durable scratch intent/receipt, command doubles only."""
from contextlib import contextmanager
import hashlib
from pathlib import Path
import subprocess
from types import SimpleNamespace
import pytest
from netconfig import r8_db_retire as r, r8_publish as pub, r8_layout as layout
from netconfig import r8_quarantine as q, r8_cluster_plan as cluster
from test_site04_r8_layout_hold import PLAN as LAYOUT, CRAW
from test_site04_r8_fence_cluster_plan import CLUSTER_PLAN
from test_site04_r8_quarantine import PLAN as OWNER, props

LRAW=pub.canonical(LAYOUT)
ORAW=pub.canonical(OWNER | {'node':'active-node','mountpoint':CLUSTER_PLAN['mountpoint']})
PLAN={'schema':1,'layout_plan_sha256':layout.digest(LRAW),'owner_plan_sha256':layout.digest(ORAW),
      'checkpoint_sha256':OWNER['checkpoint_sha256'],'system_identifier':'12345678901234567890',
      'timeline_id':1,'database_oid':16384,'role_oid':16385}
HIGH={'epoch':2,'record_sha256':PLAN['checkpoint_sha256'],'cluster_id':1,'min_revision':10}
OBS={'checkpoint':HIGH,'cluster':{'node':'active-node'},'storage':{'device':'253:1'},'hold_sha256':'c'*64}


def parse(value=PLAN):
    raw=pub.canonical(value)
    return r.parse(raw,layout.digest(raw),LRAW,CRAW,ORAW)


@pytest.mark.parametrize('change',[{'schema':True},{'system_identifier':'0'},{'system_identifier':str(2**64)},
    {'system_identifier':"1';SELECT"},{'database_oid':True},{'role_oid':0},{'timeline_id':2**32},
    {'layout_plan_sha256':'0'*64},{'owner_plan_sha256':'0'*64},{'checkpoint_sha256':'0'*64},{'extra':1}])
def test_plan_refused(change):
    with pytest.raises(ValueError):
        parse(PLAN|change)


def test_plan_exact_and_fixed_sql():
    p,l,c,o=parse();assert p==PLAN
    probe=r.sql(p,l,c);write=r.sql(p,l,c,retire=True)
    assert probe.startswith('BEGIN READ ONLY;') and 'ALTER ROLE' not in probe
    assert write.startswith('BEGIN READ WRITE;') and write.count('ALTER ROLE "netconfig_app" NOLOGIN;')==1
    assert write.count('RAISE EXCEPTION')==2 and write.index('ALTER ROLE')<write.rindex('RAISE EXCEPTION')<write.index('COMMIT;')
    for expr in ('pg_stat_activity','pg_prepared_xacts','pg_auth_members','pg_replication_slots','pg_subscription',
                 'pg_control_system()','pg_control_checkpoint()','pg_hba_file_rules','pg_file_settings',
                 'max_prepared_transactions','inet_server_addr() IS NULL','rolbypassrls','stats_fetch_consistency'):
        assert expr in probe and expr in write
    assert 'TERMINATE_BACKEND' not in write.upper() and 'GRANT ' not in write.upper()
    assert r.login_predicate(p,False) in probe and r.login_predicate(p,False) in write
    raw=pub.canonical(PLAN)
    with pytest.raises(ValueError):
        r.parse(raw,'0'*64,LRAW,CRAW,ORAW)


@pytest.fixture
def prepared(tmp_path,monkeypatch):
    state=tmp_path/'custody';state.mkdir(mode=0o700);state.chmod(0o700)
    for name,raw in [(r.PLAN,pub.canonical(PLAN)),(layout.PLAN,LRAW),(cluster.PLAN,CRAW),(q.OWNER_PLAN,ORAW)]:
        f=state/name;f.write_bytes(raw);f.chmod(0o600)
    actual=pub.locked_state
    @contextmanager
    def locked(path):
        assert str(path)==CLUSTER_PLAN['state_dir']
        with actual(state) as fd:
            yield fd
    monkeypatch.setattr(pub,'locked_state',locked)
    monkeypatch.setattr(r,'owner_check',lambda *args:OBS)
    return state,layout.digest(pub.canonical(PLAN))


def action(prepared,*,reconcile=False):
    return r.retire(CLUSTER_PLAN['state_dir'],prepared[1],reconcile=reconcile)


def model(monkeypatch,values):
    calls=[];it=iter(values)
    def fake(l,sql):
        calls.append(sql);result=next(it)
        if isinstance(result,Exception):
            raise result
        return result
    monkeypatch.setattr(r,'run_psql',fake)
    return calls


def test_success_durable_intent_then_receipt(prepared,monkeypatch):
    state,_=prepared;calls=model(monkeypatch,['login','retired','nologin','nologin'])
    out=action(prepared)
    assert out['state']=='application_login_retired_observed' and out['all_writer_exclusion'] is False
    assert not out['writer_admission'] and not out['fencing_verified'] and not out['ha_rejoin_authorized']
    assert (state/'database-retirement-receipt-2.json').read_bytes()==pub.canonical(out)
    assert (state/'database-retirement-intent-2.json').is_file()
    assert (state/'database-retirement-receipt-2.json').stat().st_mode&0o777==0o600
    assert sum('ALTER ROLE' in c for c in calls)==1
    with pytest.raises(ValueError):
        action(prepared)
    assert len(calls)==4


@pytest.mark.parametrize('before',['hold','nologin','retired'])
def test_bad_initial_observation_no_intent(prepared,monkeypatch,before):
    state,_=prepared;calls=model(monkeypatch,[before])
    with pytest.raises(ValueError):
        action(prepared)
    assert len(calls)==1 and 'ALTER ROLE' not in calls[0]
    assert not list(state.glob('database-retirement-*-2.json'))


def test_lost_result_reconcile_read_only(prepared,monkeypatch):
    state,_=prepared;calls=model(monkeypatch,['login',TimeoutError('uncertain commit')])
    with pytest.raises(TimeoutError):
        action(prepared)
    assert (state/'database-retirement-intent-2.json').is_file() and not (state/'database-retirement-receipt-2.json').exists()
    with pytest.raises(ValueError):
        action(prepared)
    assert len(calls)==2
    calls=model(monkeypatch,['nologin','nologin'])
    out=action(prepared,reconcile=True)
    assert out['state']=='application_login_retired_observed'
    assert len(calls)==2 and all('ALTER ROLE' not in c for c in calls)


@pytest.mark.parametrize('after',['hold','login'])
def test_postcommit_uncertainty_holds(prepared,monkeypatch,after):
    state,_=prepared;calls=model(monkeypatch,['login','retired',after])
    with pytest.raises(ValueError):
        action(prepared)
    assert (state/'database-retirement-intent-2.json').exists() and not (state/'database-retirement-receipt-2.json').exists()
    calls=model(monkeypatch,[after])
    with pytest.raises(ValueError):
        action(prepared,reconcile=True)
    assert 'ALTER ROLE' not in calls[0]


def test_changed_owner_refuses_before_mutation(prepared,monkeypatch):
    it=iter([OBS,OBS|{'hold_sha256':'d'*64}]);monkeypatch.setattr(r,'owner_check',lambda *a:next(it))
    calls=model(monkeypatch,['login'])
    with pytest.raises(ValueError):
        action(prepared)
    assert len(calls)==1 and not list(prepared[0].glob('database-retirement-*-2.json'))


def test_changed_owner_after_mutation_retains_intent(prepared,monkeypatch):
    it=iter([OBS,OBS,OBS|{'hold_sha256':'d'*64}]);monkeypatch.setattr(r,'owner_check',lambda *a:next(it))
    calls=model(monkeypatch,['login','retired'])
    with pytest.raises(ValueError):
        action(prepared)
    assert len(calls)==2 and (prepared[0]/'database-retirement-intent-2.json').exists()
    assert not (prepared[0]/'database-retirement-receipt-2.json').exists()


def test_reconcile_missing_or_tampered_intent(prepared,monkeypatch):
    calls=model(monkeypatch,[])
    with pytest.raises(FileNotFoundError):
        action(prepared,reconcile=True)
    path=prepared[0]/'database-retirement-intent-2.json';path.write_bytes(b'{}');path.chmod(0o600)
    with pytest.raises(ValueError):
        action(prepared,reconcile=True)
    assert calls==[]


@pytest.mark.parametrize('stdout,ok',[(b'\nlogin\n',True),(b'\nretired\n',True),(b'login\nnologin\n',False),(b'garbage\n',False),(b'x'*4097,False)])
def test_psql_command_is_fixed(monkeypatch,stdout,ok):
    _,l,_,_=parse()
    def fake(cmd,**kw):
        assert cmd[:4]==['/usr/sbin/runuser','-u','postgres','--']
        assert cmd[4]=='/usr/pgsql-17/bin/psql' and '--host=/run/postgresql' in cmd
        assert '-X' in cmd and '--no-password' in cmd and '--set=ON_ERROR_STOP=1' in cmd
        assert set(kw['env'])=={'PATH','LANG','LC_ALL','PGCONNECT_TIMEOUT'}
        assert kw['input']==b'synthetic SQL' and kw['check'] and kw['timeout']==30
        return SimpleNamespace(stdout=stdout,stderr=b'')
    monkeypatch.setattr(r.subprocess,'run',fake)
    if ok:
        assert r.run_psql(l,'synthetic SQL') in ('login','retired')
    else:
        with pytest.raises(ValueError):
            r.run_psql(l,'synthetic SQL')


@pytest.fixture
def owner_files(tmp_path,monkeypatch):
    p,l,c,o=parse();mount=tmp_path/'mount';mount.mkdir();pg=mount/'postgresql';pg.mkdir();pg.chmod(0o700)
    uid=12345;gid=12345
    import os
    os.chown(pg,uid,gid)
    for name,value in {'PG_VERSION':b'17\n','postgresql.conf':layout.pg_config(l,c),'pg_hba.conf':layout.pg_hba(l),
                       'pg_ident.conf':b'# No user maps in this profile\n','postgresql.auto.conf':b'# no overrides\n'}.items():
        f=pg/name;f.write_bytes(value);f.chmod(0o600);os.chown(f,uid,gid)
    dev=mount.stat().st_dev
    observation={'device':f'{os.major(dev)}:{os.minor(dev)}'}
    monkeypatch.setattr(q,'verify_authority',lambda *a,**kw:HIGH)
    monkeypatch.setattr(q,'local_node',lambda *a:None)
    monkeypatch.setattr(q,'run',lambda *a:b'synthetic')
    monkeypatch.setattr(q,'cluster_state',lambda *a,**kw:{'node':'active-node'})
    monkeypatch.setattr(q,'read_owner_storage',lambda *a:observation)
    monkeypatch.setattr(q,'read_unit_values',lambda unit:props(unit))
    monkeypatch.setattr(layout,'verify_service_files',lambda *a:'c'*64)
    monkeypatch.setattr(r.pwd,'getpwnam',lambda *a:SimpleNamespace(pw_uid=uid,pw_gid=gid))
    @contextmanager
    def open_mount(path):
        assert path==c['mountpoint'];fd=os.open(mount,os.O_RDONLY|os.O_DIRECTORY)
        try:
            yield fd
        finally:
            os.close(fd)
    monkeypatch.setattr(layout,'root_directory',open_mount)
    real_lstat=os.lstat
    def lstat(path,*a,**kw):
        if path==layout.SOCKET_DIR:
            return SimpleNamespace(st_uid=uid,st_mode=0o40755)
        return real_lstat(path,*a,**kw)
    monkeypatch.setattr(r.os,'lstat',lstat)
    return p,l,c,o,pg,observation


def test_owner_verifies_actual_prepared_pg_files(owner_files):
    p,l,c,o,pg,observation=owner_files
    out=r.owner_check(-1,p,l,c,o)
    assert out=={'checkpoint':HIGH,'cluster':{'node':'active-node'},'storage':observation,'hold_sha256':'c'*64,'units':{unit:props(unit) for unit in (*q.UNITS,c['postgres_unit'])}}


@pytest.mark.parametrize('name,contents',[('pg_hba.conf',b'local all all trust\n'),('postgresql.auto.conf',b"listen_addresses='*'\n"),('PG_VERSION',b'16\n')])
def test_owner_changed_pg_file_refused(owner_files,name,contents):
    p,l,c,o,pg,_=owner_files;(pg/name).write_bytes(contents)
    with pytest.raises(ValueError):
        r.owner_check(-1,p,l,c,o)


def test_owner_mount_device_refused(owner_files,monkeypatch):
    p,l,c,o,_,_=owner_files;monkeypatch.setattr(q,'read_owner_storage',lambda *a:{'device':'0:0'})
    with pytest.raises(ValueError):
        r.owner_check(-1,p,l,c,o)


def test_owner_active_service_refused(owner_files,monkeypatch):
    p,l,c,o,_,_=owner_files
    monkeypatch.setattr(q,'read_unit_values',lambda unit:props(unit,masked=False))
    with pytest.raises(ValueError):
        r.owner_check(-1,p,l,c,o)



def test_unresolved_cluster_stop_blocks_db_mutation(prepared,monkeypatch):
    state,_=prepared
    path=state/'cluster-stop-intent-2.json';path.write_bytes(b'{}');path.chmod(0o600)
    calls=model(monkeypatch,[])
    with pytest.raises(ValueError,match='Unresolved cluster stop'):
        action(prepared)
    assert not calls and not (state/'database-retirement-intent-2.json').exists()


def test_storage_start_journal_blocks_retirement(prepared,monkeypatch):
    state,_=prepared
    path=state/'storage-start-intent-2.json';path.write_bytes(b'{}');path.chmod(0o600)
    calls=model(monkeypatch,[])
    with pytest.raises(ValueError,match='Storage startup journal'):
        action(prepared)
    assert not calls and not list(state.glob('database-retirement-*-2.json'))
