"""Actual local file locks and SQLite authority regression; no native HA claim."""
import multiprocessing as mp
import os
import stat
import time
from pathlib import Path

import pytest
from netconfig.vault import Vault
from netconfig import vault as module, site_snmp_controller as site
from test_site_snmp_controller import setup, assignment, send, samples, result, facts, count

PASSWORD = 'fixture-password'


def _writer(path, name, start, ready, output):
    try:
        v=Vault(path); v.unlock(PASSWORD)
        ready.put(name)
        if not start.wait(10):
            raise RuntimeError('start timeout')
        for i in range(4):
            v.set_secret(name, community=f'{name}-{i}')
        output.put((name,'ok'))
    except BaseException as exc:
        output.put((name,type(exc).__name__))


def _hold_lock(path, ready, release):
    v=Vault(path)
    with v.guard():
        ready.set()
        release.wait(10)


@pytest.fixture
def vault_pair(tmp_path):
    v=Vault(tmp_path/'credentials.vault'); v.create(PASSWORD,iters=1000)
    v.set_secret('a',community='original')
    w=Vault(v.path); w.unlock(PASSWORD)
    return v,w


def test_concurrent_process_writers_preserve_both(tmp_path):
    v=Vault(tmp_path/'vault'); v.create(PASSWORD,iters=1000)
    ctx=mp.get_context('spawn'); start=ctx.Event(); ready=ctx.Queue(); output=ctx.Queue()
    workers=[ctx.Process(target=_writer,args=(v.path,name,start,ready,output)) for name in ('a','b')]
    for w in workers:
        w.start()
    try:
        assert {ready.get(timeout=10) for _ in workers}=={'a','b'}
        start.set()
        assert {output.get(timeout=10) for _ in workers}=={('a','ok'),('b','ok')}
        for w in workers:
            w.join(10); assert w.exitcode==0
        assert v.get_secret('a')=={'community':'a-3'}
        assert v.get_secret('b')=={'community':'b-3'}
    finally:
        for w in workers:
            if w.is_alive():
                w.terminate()
            w.join(5)


def test_lock_timeout_never_publishes(vault_pair,monkeypatch):
    v,w=vault_pair; before=Path(v.path).read_bytes()
    ctx=mp.get_context('spawn'); ready=ctx.Event(); release=ctx.Event()
    proc=ctx.Process(target=_hold_lock,args=(v.path,ready,release)); proc.start()
    try:
        assert ready.wait(10)
        monkeypatch.setattr(module,'_LOCK_SECONDS',0.15)
        t=time.monotonic()
        with pytest.raises(RuntimeError,match='busy'):
            w.set_secret('a',community='bad')
        assert time.monotonic()-t<2
        assert Path(v.path).read_bytes()==before
    finally:
        release.set(); proc.join(5)
        if proc.is_alive():
            proc.terminate(); proc.join(5)
    assert proc.exitcode==0
    w.set_secret('a',community='after'); assert v.get_secret('a')['community']=='after'


def test_master_change_fences_stale_reader_and_writer(vault_pair):
    v,w=vault_pair
    v.set_secret('b',password='retained')
    w.change_master('new-password',iters=1000)
    before=Path(v.path).read_bytes()
    with pytest.raises(RuntimeError,match='unlock again'):
        v.get_secret('a')
    assert not v.is_unlocked()
    with pytest.raises(RuntimeError):
        v.set_secret('a',community='old-writer')
    with pytest.raises(RuntimeError):
        v.change_master('third-password')
    assert Path(v.path).read_bytes()==before
    v.unlock('new-password'); assert v.get_secret('b')['password']=='retained'


@pytest.mark.parametrize('mode',['deleted','corrupt','same_mtime'])
def test_file_revision_fail_closed(vault_pair,mode):
    v,w=vault_pair; path=Path(v.path); old=path.stat()
    if mode=='deleted':
        path.unlink()
    elif mode=='corrupt':
        path.write_bytes(b'not a vault')
    else:
        w.set_secret('a',community='changed')
        os.utime(path,ns=(old.st_atime_ns,old.st_mtime_ns))
        assert v.get_secret('a')['community']=='changed'
        return
    with pytest.raises(RuntimeError,match='unlock again'):
        v.get_secret('a')
    assert not v.is_unlocked()


def test_lock_and_temp_permissions_and_symlink_rejection(vault_pair,tmp_path):
    v,w=vault_pair; path=Path(v.path); lock=Path(v.path+'.lock')
    assert stat.S_IMODE(path.stat().st_mode)==stat.S_IMODE(lock.stat().st_mode)==0o600
    assert not list(path.parent.glob('.vault-write-*'))
    lock.unlink(); target=tmp_path/'target'; target.write_text('unchanged'); lock.symlink_to(target)
    with pytest.raises(OSError):
        v.set_secret('a',community='bad')
    assert target.read_text()=='unchanged'


def test_patch_merges_current_fields_and_nested_data_is_detached(vault_pair):
    v,w=vault_pair; v.merge_secret('a',{'password':'one','nested':[{'value':1}]})
    w.merge_secret('a',{'username':'two'})
    read=v.get_secret('a'); read['nested'][0]['value']=999
    assert v.get_secret('a')=={'community':'original','password':'one','username':'two','nested':[{'value':1}]}
    w.merge_secret('a',{'password':'three'},clear=('community',))
    assert 'community' not in v.get_secret('a')


def test_failed_master_write_preserves_existing_revision(vault_pair,monkeypatch):
    v,w=vault_pair; before=Path(v.path).read_bytes()
    with monkeypatch.context() as patch:
        def fail(*args):
            raise OSError('injected')
        patch.setattr(v,'_flush',fail)
        with pytest.raises(OSError):
            v.change_master('new-password')
    assert Path(v.path).read_bytes()==before
    assert v.get_secret('a')['community']=='original'
    v.set_secret('a',community='after'); assert w.get_secret('a')['community']=='after'


def test_epoch_changes_only_for_written_reference(vault_pair):
    v,w=vault_pair; payload=b'fixture-job'
    old=v.site_snmp_assignment_digest(payload,reference='a')
    w.set_secret('unrelated',password='x')
    assert v.site_snmp_assignment_digest(payload,reference='a')==old
    w.set_secret('a',community='original')
    assert v.site_snmp_assignment_digest(payload,reference='a')!=old
    assert 'credential_epochs' not in v.list_secrets()
    assert b'credential_epochs' not in Path(v.path).read_bytes()


@pytest.mark.parametrize('mode',['rotate_back','delete_recreate','same_save','master'])
def test_old_job_not_resurrected_and_history_retained(setup,mode):
    m,s,cfg=setup; original=assignment(s,cfg)['system']; t=time.time()-10
    assert send(s,cfg,samples(original,result('system',facts()),t))=={'ack':1}
    assert site.system_state(m,'sw')=='up'
    history=count(m,'site_snmp_history'); previous=m.vault.get_secret('branch-snmp')
    if mode=='rotate_back':
        m.vault.set_secret('branch-snmp',community='other')
    if mode=='delete_recreate':
        m.vault.delete_secret('branch-snmp')
    if mode=='master':
        m.vault.change_master('new-password',iters=1000)
    else:
        m.vault.set_secret('branch-snmp',**previous)
    assert site.system_state(m,'sw')=='unknown'
    new=assignment(s,cfg)['system']; assert original['key']!=new['key']
    assert send(s,cfg,samples(original,result('system',facts()),t+1,2))=={'ack':2}
    assert count(m,'site_snmp_history')==history
    assert m.inv.get_facts('sw')['last_polled']==t
    assert send(s,cfg,samples(new,result('system',facts()),t+2,3))=={'ack':3}
    assert site.system_state(m,'sw')=='up'
    assert count(m,'site_snmp_history')==history+1


def test_legacy_vault_epoch_migration(vault_pair):
    v,w=vault_pair
    # Construct a legacy-format authenticated fixture without credential_epochs.
    with v.guard():
        v._data.pop('credential_epochs'); v._flush()
    w.unlock(PASSWORD); first=w.site_snmp_assignment_digest(b'job',reference='a')
    assert w.get_secret('a')=={'community':'original'}
    v.merge_secret('a',{'community':'original'})
    assert w.site_snmp_assignment_digest(b'job',reference='a')!=first


def test_pending_retired_after_rotation_not_projected(setup,monkeypatch):
    m,s,cfg=setup; j=assignment(s,cfg)['system']; t=time.time()-10
    original=site._project_one
    with monkeypatch.context() as patch:
        patch.setattr(site,'_project_one',lambda *a: (_ for _ in ()).throw(RuntimeError('injected')))
        with pytest.raises(RuntimeError,match='injected'):
            send(s,cfg,samples(j,result('system',facts()),t))
    assert count(m,'site_snmp_pending')==1
    m.vault.set_secret('branch-snmp',**m.vault.get_secret('branch-snmp'))
    s.project('branch')
    assert count(m,'site_snmp_pending')==0
    row=m.db.conn.execute('SELECT disposition,job_key FROM site_snmp_history').fetchone()
    assert row['disposition']=='retired' and row['job_key']==j['key']
    assert not m.inv.get_facts('sw')
    assert site._project_one==original


def test_fragmented_old_epoch_never_assembles_after_rotation(setup):
    from test_interface_channels import row
    m,s,cfg=setup; j=assignment(s,cfg)['interfaces']; t=time.time()-10
    payload=samples(j,result('interfaces',[row(ifindex=str(i),descr='fixture-'+'x'*400) for i in range(1,65)]),t)
    assert len(payload)>1
    assert send(s,cfg,payload[:1])=={'ack':1}
    assert count(m,'site_snmp_assembly')==1
    m.vault.set_secret('branch-snmp',**m.vault.get_secret('branch-snmp'))
    assert send(s,cfg,payload[1:])=={'ack':payload[-1]['seq']}
    assert count(m,'site_snmp_pending')==count(m,'site_snmp_history')==0
    new=assignment(s,cfg)['interfaces']
    assert new['key']!=j['key']
    assert send(s,cfg,samples(new,result('interfaces',[row()]),t+1,payload[-1]['seq']+1))=={'ack':payload[-1]['seq']+1}
    assert count(m,'site_snmp_history')==1


def test_lock_unavailable_no_ack_or_projection(setup,monkeypatch):
    from contextlib import contextmanager
    m,s,cfg=setup; j=assignment(s,cfg)['system']; t=time.time()-10
    @contextmanager
    def unavailable():
        raise OSError('private-path-marker')
        yield
    with monkeypatch.context() as patch:
        patch.setattr(m.vault,'guard',unavailable)
        with pytest.raises(site.SiteSNMPUnavailable) as err:
            send(s,cfg,samples(j,result('system',facts()),t))
        assert 'private-path-marker' not in str(err.value)
    assert s.all()[0]['last_seq']==0
    assert count(m,'site_snmp_pending')==count(m,'site_snmp_history')==0


def test_default_off_does_not_require_vault_lock(setup,monkeypatch):
    from contextlib import contextmanager
    m,s,cfg=setup; m.settings['optional_site_snmp']=False
    @contextmanager
    def unavailable():
        pytest.fail('disabled Site SNMP acquired Vault lock')
        yield
    monkeypatch.setattr(m.vault,'guard',unavailable)
    assert not assignment(s,cfg)
    assert send(s,cfg,[])=={'ack':0}


def test_projection_holds_vault_lock_through_db_commit(setup,monkeypatch):
    import threading
    m,s,cfg=setup; j=assignment(s,cfg)['system']; t=time.time()-10
    other=Vault(m.vault.path); other.unlock('fixture-only-password')
    attempted=threading.Event(); completed=threading.Event(); errors=[]
    real=site._project_one
    threads=[]
    def writer():
        try:
            attempted.set(); other.set_secret('branch-snmp',community='rotated')
        except Exception as exc:
            errors.append(exc)
        finally:
            completed.set()
    def checked(*args):
        th=threading.Thread(target=writer); threads.append(th); th.start()
        assert attempted.wait(2)
        assert not completed.wait(0.08)
        real(*args)
        assert not completed.is_set()
    monkeypatch.setattr(site,'_project_one',checked)
    try:
        assert send(s,cfg,samples(j,result('system',facts()),t))=={'ack':1}
        assert completed.wait(5)
    finally:
        for th in threads:
            th.join(5)
    assert not errors
    assert count(m,'site_snmp_history')==1
    assert site.system_state(m,'sw')=='unknown'
