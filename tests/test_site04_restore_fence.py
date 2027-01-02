"""Exact local SQLite restore/rollback fence; no live or multi-host qualification."""
import os
import json
from pathlib import Path
import subprocess
import sys
import time
import pytest

from netconfig import lifecycle as lc, restore_fence as fence, site_snmp_controller as snmp
from netconfig.manager import Manager
from netconfig.site_collectors import Sites
from netconfig.vault import Vault
from test_web_ux import _device
from test_site_snmp_controller import assignment, facts, result, samples, send, setup

PW='fixture-only-password'
CONF=fence.OFFLINE_CONFIRM


def manager(home):
    m=Manager(str(home))
    m.settings.update(optional_site_collectors=True,optional_site_snmp=True,snmp_poll_interval=60)
    return m


def create_fixture(home):
    m=manager(home)
    m.vault.create(PW,iters=1000);m.unlock_vault(PW)
    m.vault.set_secret('ref',community='fixture-original')
    _device(m,'sw','192.0.2.1',snmp_version='v2c',snmp_ref='ref',monitor_ports='tcp/25')
    service=Sites(m)
    cfg=service.configure('branch','Branch',['sw'],'test');cfg['instance']='a'*32
    return m,service,cfg


def snapshot(home, dest):
    return lc.create_local_snapshot(str(home),str(dest),config_path=str(home.parent/'not-config'),min_free_bytes=0)


def restore(home, src):
    return lc.restore_local_snapshot(str(src),home=str(home),confirm=lc.CONFIRM_RESTORE,offline_confirm=CONF)


def test_real_full_sqlite_vault_restore_retires_old_and_new_tokens(tmp_path):
    home=tmp_path/'home';snap=tmp_path/'snap'
    m,s,cfg=create_fixture(home)
    try:
        jobs=assignment(s,cfg); old=jobs['system']; t=time.time()-2
        assert send(s,cfg,samples(old,result('system',facts()),t))=={'ack':1}
        assert snmp.system_state(m,'sw')=='up'
    finally:
        m.close()
    assert snapshot(home,snap)['verified']
    # Prove the exact old database and ciphertext survive the restore.
    previous_blob=(home/'credentials.vault').read_bytes()
    m=manager(home)
    try:
        m.unlock_vault(PW);m.vault.set_secret('ref',community='rotated')
        recent=Sites(m).configure('branch','Branch',['sw'],'test');recent['instance']='b'*32
        assert assignment(Sites(m),recent)['system']['key']!=old['key']
    finally:
        m.close()
    out=restore(home,snap);assert out['collector_repair_required']
    assert (home/'credentials.vault').read_bytes()==previous_blob
    assert lc.verify_live_state(str(snap),home=str(home))['verified']
    first=fence.current(home); assert len(first)==64
    m=manager(home)
    try:
        m.unlock_vault(PW);s=Sites(m)
        for retired in (cfg,recent):
            with pytest.raises(PermissionError):
                assignment(s,retired)
            with pytest.raises(PermissionError):
                send(s,retired,samples(old,result('system',facts()),time.time(),2))
        assert s.all()[0]['status']=='Re-pair required'
        assert snmp.system_state(m,'sw')=='unknown'
        assert m.inv.get_facts('sw')['last_polled']==t  # retain historical observation
        fresh=s.configure('branch','Branch',['sw'],'test');fresh['instance']='c'*32
        jobs=assignment(s,fresh);assert jobs['system']['key']!=old['key']
        assert jobs['system']['credential']['community']=='fixture-original'
        assert send(s,fresh,samples(jobs['system'],result('system',facts()),time.time()))=={'ack':1}
    finally:
        m.close()
    assert restore(home,snap)['restored'];assert fence.current(home)!=first
    m=manager(home)
    try:
        m.unlock_vault(PW);s=Sites(m)
        for retired in (cfg,recent,fresh):
            with pytest.raises(PermissionError):
                assignment(s,retired)
    finally:
        m.close()


def test_restore_after_fence_already_in_use(tmp_path):
    home=tmp_path/'home';home.mkdir()
    with fence.offline_recovery(home,CONF):
        pass
    m,s,cfg=create_fixture(home)
    try:
        old=assignment(s,cfg)['system']['key']
    finally:
        m.close()
    snap=tmp_path/'snap';snapshot(home,snap)
    assert not any('site-restore-epoch' in x['path'] for x in json.loads((snap/'manifest.json').read_text())['files'])
    old_epoch=fence.current(home);restore(home,snap);assert fence.current(home)!=old_epoch
    m=manager(home)
    try:
        m.unlock_vault(PW);s=Sites(m)
        with pytest.raises(PermissionError):
            assignment(s,cfg)
        new=s.configure('branch','Branch',['sw'],'test');new['instance']='b'*32
        assert assignment(s,new)['system']['key']!=old
    finally:
        m.close()


def test_restore_requires_offline_attestation_before_mutation(tmp_path):
    home=tmp_path/'home';home.mkdir();(home/'file').write_text('old')
    snap=tmp_path/'snap';snapshot(home,snap);(home/'file').write_text('new')
    with pytest.raises(lc.LifecycleError,match='offline-confirm'):
        lc.restore_local_snapshot(str(snap),home=str(home),confirm=lc.CONFIRM_RESTORE)
    assert (home/'file').read_text()=='new' and not fence.marker_path(home).exists()


def test_failed_restore_retains_pending_and_prior_files(tmp_path,monkeypatch):
    home=tmp_path/'home';home.mkdir();(home/'file').write_text('old')
    v=Vault(home/'credentials.vault');v.create(PW,iters=1000);v.set_secret('a',community='fixture')
    snap=tmp_path/'snap';snapshot(home,snap);(home/'file').write_text('new')
    old_apply=lc._apply_record_metadata
    def fail(*a):
        raise OSError('fixture copy failure')
    monkeypatch.setattr(lc,'_apply_record_metadata',fail)
    with pytest.raises(lc.LifecycleError,match='fixture copy failure'):
        restore(home,snap)
    assert (home/'file').read_text()=='new'
    assert fence.marker_path(home).read_text().startswith('pending:')
    with pytest.raises(RuntimeError,match='incomplete'):
        v.get_secret('a')
    assert not fence.pair_current(home,'a'*64)
    monkeypatch.setattr(lc,'_apply_record_metadata',old_apply)
    assert restore(home,snap)['restored'];assert (home/'file').read_text()=='old'
    v.unlock(PW);assert v.get_secret('a')['community']=='fixture'


def test_process_death_after_pending_is_fail_closed(tmp_path):
    home=tmp_path/'home';home.mkdir()
    script='from netconfig.restore_fence import offline_recovery, OFFLINE_CONFIRM; import os,sys\nwith offline_recovery(sys.argv[1],OFFLINE_CONFIRM): os._exit(71)'
    cp=subprocess.run([sys.executable,'-c',script,str(home)],timeout=10)
    assert cp.returncode==71
    assert fence.marker_path(home).read_text().startswith('pending:')
    with pytest.raises(RuntimeError,match='incomplete'):
        fence.current(home)
    with fence.offline_recovery(home,CONF):
        pass
    assert len(fence.current(home))==64


def test_refuse_concurrent_offline_or_active_vault(tmp_path):
    home=tmp_path/'home';home.mkdir();v=Vault(home/'credentials.vault');v.create(PW,iters=1000)
    with v.guard():
        with pytest.raises(RuntimeError,match='Active Vault'):
            with fence.offline_recovery(home,CONF):
                pytest.fail('active writer')
    assert not fence.marker_path(home).exists()
    with fence.offline_recovery(home,CONF):
        pending=fence.marker_path(home).read_bytes()
        with pytest.raises(RuntimeError,match='Another offline'):
            with fence.offline_recovery(home,CONF):
                pytest.fail('parallel restore')
        assert fence.marker_path(home).read_bytes()==pending


@pytest.mark.parametrize('kind',['bad','symlink','hardlink','permissions','directory','fifo'])
def test_unsafe_marker_fails_closed(tmp_path,kind):
    home=tmp_path/'home';home.mkdir();p=fence.marker_path(home)
    if kind=='symlink':
        p.symlink_to(tmp_path/'absent')
    elif kind=='hardlink':
        other=tmp_path/'other';other.write_text('ready:'+'a'*64+'\n');os.link(other,p)
    elif kind=='directory':
        p.mkdir()
    elif kind=='fifo':
        os.mkfifo(p)
    else:
        p.write_text('bad' if kind=='bad' else 'ready:'+'a'*64+'\n')
        if kind=='permissions':
            p.chmod(0o666)
    assert not fence.pair_current(home,'a'*64)
    with pytest.raises((OSError,RuntimeError)):
        with fence.offline_recovery(home,CONF):
            pytest.fail('unsafe')


def test_postgres_switch_rotates_epoch_without_connecting(tmp_path):
    home=tmp_path/'home';home.mkdir();p=home/'settings.json'
    p.write_text(json.dumps({'core_db_backend':'postgres','pg_dbname':'prod'}))
    original=p.read_bytes()
    with pytest.raises(lc.LifecycleError,match='offline-confirm'):
        lc.switch_postgres_database(str(home),'backup',confirm='SWITCH_POSTGRES_ROLLBACK')
    assert p.read_bytes()==original and not fence.marker_path(home).exists()
    kwargs=dict(confirm='SWITCH_POSTGRES_ROLLBACK',offline_confirm=CONF)
    assert lc.switch_postgres_database(str(home),'backup',**kwargs)['collector_repair_required']
    epoch=fence.current(home);token_hash=fence.pair_hash(home,'fixture')
    assert not lc.switch_postgres_database(str(home),'backup',**kwargs)['switched']
    assert fence.current(home)==epoch
    assert lc.switch_postgres_database(str(home),'prod',**kwargs)['switched']
    assert not fence.pair_current(home,token_hash)


def test_no_snapshot_nested_in_target(tmp_path):
    home=tmp_path/'home';home.mkdir();(home/'file').write_text('keep')
    snap=home/'snap';snapshot(home,snap)
    with pytest.raises(lc.LifecycleError,match='outside restored home'):
        restore(home,snap)
    assert (home/'file').read_text()=='keep' and snap.exists()
    assert not fence.marker_path(home).exists()


def test_hmac_and_authority_proof_change_after_restoring_identical_ciphertext(tmp_path):
    home=tmp_path/'home';home.mkdir();v=Vault(home/'credentials.vault');v.create(PW,iters=1000);v.set_secret('ref',community='fixture')
    before=v.site_snmp_assignment_digest(b'job',reference='ref'); proof=v.site_snmp_authority_proof()
    snap=tmp_path/'snap';snapshot(home,snap);restore(home,snap)
    v.unlock(PW)
    assert v.site_snmp_assignment_digest(b'job',reference='ref')!=before
    assert v.site_snmp_authority_proof()!=proof


def test_known_ha_restore_and_switch_refused_before_epoch_change(tmp_path):
    home=tmp_path/'home';home.mkdir();settings=home/'settings.json'
    settings.write_text(json.dumps({'optional_high_availability':True,'core_db_backend':'postgres','pg_dbname':'prod'}))
    snap=tmp_path/'snap';snapshot(home,snap)
    with pytest.raises(lc.LifecycleError,match='HA recovery'):
        lc.switch_postgres_database(str(home),'backup',confirm='SWITCH_POSTGRES_ROLLBACK',offline_confirm=CONF)
    settings.write_text(json.dumps({'optional_high_availability':False,'core_db_backend':'postgres','pg_dbname':'prod'}))
    with pytest.raises(lc.LifecycleError,match='HA recovery'):
        restore(home,snap)
    assert not fence.marker_path(home).exists()


def test_relocation_refused_before_mutation(tmp_path):
    home=tmp_path/'home';home.mkdir();(home/'file').write_text('keep')
    snap=tmp_path/'snap';snapshot(home,snap)
    other=tmp_path/'other';other.mkdir();(other/'file').write_text('do-not-touch')
    with pytest.raises(lc.LifecycleError,match='in-place'):
        restore(other,snap)
    assert (other/'file').read_text()=='do-not-touch' and not fence.marker_path(other).exists()


def test_actual_sigkill_during_full_restore_retains_pending_and_quarantine(tmp_path):
    home=tmp_path/'home';home.mkdir();(home/'file').write_text('old')
    snap=tmp_path/'snap';snapshot(home,snap);(home/'file').write_text('new')
    script='''import os,signal,sys
from netconfig import lifecycle as lc,restore_fence as f
lc._apply_record_metadata=lambda *a:os.kill(os.getpid(),signal.SIGKILL)
lc.restore_local_snapshot(sys.argv[2],home=sys.argv[1],confirm=lc.CONFIRM_RESTORE,offline_confirm=f.OFFLINE_CONFIRM)
'''
    cp=subprocess.run([sys.executable,'-c',script,str(home),str(snap)],timeout=10)
    import signal
    assert cp.returncode==-signal.SIGKILL
    assert fence.marker_path(home).read_text().startswith('pending:')
    assert any((p/'file').read_text()=='new' for p in tmp_path.glob('home.pre-r60-restore-*'))
    with pytest.raises(RuntimeError,match='incomplete'):
        fence.current(home)
    assert restore(home,snap)['restored'] and (home/'file').read_text()=='old'


def test_service_only_pair_rejected_during_recovery_and_after_epoch(tmp_path):
    home=tmp_path/'home';m=manager(home)
    try:
        m.settings['optional_site_snmp']=False
        _device(m,'sw','192.0.2.1',device_type='system',monitor_ports='tcp/25')
        s=Sites(m);cfg=s.configure('branch','Branch',['sw'],'test');cfg['instance']='a'*32
        assert assignment(s,cfg)
        with fence.offline_recovery(home,CONF):
            with pytest.raises(PermissionError):
                assignment(s,cfg)
            with pytest.raises(ValueError,match='recovery'):
                s.configure('branch','Branch',['sw'],'test')
        with pytest.raises(PermissionError):
            assignment(s,cfg)
        fresh=s.configure('branch','Branch',['sw'],'test');fresh['instance']='b'*32
        assert assignment(s,fresh)
    finally:
        m.close()


def test_mismatched_snapshot_config_refused(tmp_path):
    home=tmp_path/'home';home.mkdir();(home/'file').write_text('old')
    cfg=tmp_path/'default';cfg.write_text('NETCONFIG_HOME=/other-home\n')
    snap=tmp_path/'snap';lc.create_local_snapshot(str(home),str(snap),config_path=str(cfg),min_free_bytes=0)
    with pytest.raises(lc.LifecycleError,match='different recovery home'):
        restore(home,snap)
    assert not fence.marker_path(home).exists()


def test_noop_pg_switch_does_not_clear_pending(tmp_path):
    home=tmp_path/'home';home.mkdir();(home/'settings.json').write_text(json.dumps({'core_db_backend':'postgres','pg_dbname':'prod'}))
    with pytest.raises(RuntimeError,match='simulated'):
        with fence.offline_recovery(home,CONF):
            raise RuntimeError('simulated')
    pending=fence.marker_path(home).read_bytes()
    with pytest.raises(lc.LifecycleError,match='incomplete'):
        lc.switch_postgres_database(str(home),'prod',confirm='SWITCH_POSTGRES_ROLLBACK',offline_confirm=CONF)
    assert fence.marker_path(home).read_bytes()==pending


def test_ambiguous_ready_publication_returns_to_pending(tmp_path,monkeypatch):
    home=tmp_path/'home';home.mkdir();publish=fence._publish
    def failure(path,value):
        publish(path,value)
        if value.startswith('ready:'):
            raise OSError('simulated post-replace error')
    monkeypatch.setattr(fence,'_publish',failure)
    with pytest.raises(OSError,match='post-replace'):
        with fence.offline_recovery(home,CONF):
            pass
    assert fence.marker_path(home).read_text().startswith('pending:')
    with pytest.raises(RuntimeError,match='incomplete'):
        fence.current(home)
