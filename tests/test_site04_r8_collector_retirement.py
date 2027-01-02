"""Scratch protected retirement, actual loopback HTTP/SQLite and worker guard."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

import pytest

from netconfig import r8_collector_retirement as r, r8_publish as pub
from netconfig import monitor_worker, site_snmp_controller as snmp
from netconfig.site_agent import Agent, Spool
from netconfig.site_collectors import Sites, assigned_devices
from test_site_collectors import setup as setup_site, sample
from test_web_ux import console
from test_site_snmp_controller import setup as snmp_setup

PLAN = {'schema': 1, 'site': 'branch', 'machine_id': 'a'*32, 'epoch': 3, 'custody_sha256': 'b'*64}


@pytest.fixture
def protected(monkeypatch):
    if os.geteuid() != 0:
        pytest.skip('Protected root-owned scratch paths required')
    with tempfile.TemporaryDirectory(prefix='nc-retirement-test-', dir='/var/lib') as tmp:
        root = Path(tmp)
        root.chmod(0o755)
        policy = root / 'policy'; policy.mkdir(mode=0o755)
        (policy / 'enrolled').write_bytes(r.ENROLLMENT)
        (policy / 'enrolled').chmod(0o644)
        state = root / 'state'; state.mkdir(mode=0o700); state.chmod(0o700)
        monkeypatch.setattr(r, 'POLICY', policy)
        monkeypatch.setattr(r, 'machine_id', lambda: PLAN['machine_id'])
        monkeypatch.delenv(r.REQUIRED, raising=False)
        yield policy, state


def write_plan(state, **changes):
    raw = pub.canonical(PLAN | changes)
    path = state / 'collector-retirement-plan.json'
    path.write_bytes(raw); path.chmod(0o600)
    return hashlib.sha256(raw).hexdigest()


def retire(protected, **changes):
    _, state = protected
    return r.retire(state, write_plan(state, **changes))


def admitted(site='branch'):
    with r.admission(site):
        return True


@pytest.mark.parametrize('change', [{'schema': True}, {'epoch': True}, {'epoch': 0}, {'epoch': 2**63}, {'site': '../branch'}, {'site': ''}, {'site': 1}, {'machine_id': 'x'*32}, {'custody_sha256': 'x'*64}, {'extra': True}])
def test_invalid_plan(change):
    raw = pub.canonical(PLAN | change)
    with pytest.raises(ValueError):
        r.parse(raw, hashlib.sha256(raw).hexdigest())


def test_exact_retry_and_no_authority(protected):
    policy, state = protected
    assert admitted()
    result = retire(protected)
    assert result['state'] == 'local_collector_retirement_persisted'
    assert all(result[k] is False for k in ('all_writer_exclusion','writer_admission','fencing_verified','ha_rejoin_authorized','device_credentials_revoked'))
    path = policy / r.marker('branch')
    assert path.read_bytes() == pub.canonical(PLAN)
    assert path.stat().st_mode & 0o777 == 0o600
    assert r.retire(state, write_plan(state)) == result
    with pytest.raises(PermissionError):
        admitted()
    assert admitted('other')
    with pytest.raises(ValueError):
        retire(protected, epoch=4)
    assert path.read_bytes() == pub.canonical(PLAN)


def test_wrong_machine_or_digest_no_mutation(protected):
    policy, state = protected
    with pytest.raises(ValueError):
        retire(protected, machine_id='c'*32)
    write_plan(state)
    with pytest.raises(ValueError):
        r.retire(state, '0'*64)
    assert sorted(p.name for p in policy.iterdir()) == ['enrolled']


def test_global_blocks_any_site_even_new_site(protected):
    retire(protected, site=None)
    for site in ('branch', 'other', 'New-site'):
        with pytest.raises(PermissionError):
            admitted(site)


@pytest.mark.parametrize('kind', ['empty','malformed','symlink','directory'])
def test_partial_or_unsafe_marker_always_denies(protected, kind):
    policy, _ = protected
    path = policy / r.marker('branch')
    if kind == 'empty':
        path.touch()
    elif kind == 'malformed':
        path.write_bytes(b'not-json')
    elif kind == 'symlink':
        path.symlink_to('missing')
    else:
        path.mkdir()
    with pytest.raises(PermissionError):
        admitted()
    with pytest.raises((OSError, ValueError)):
        retire(protected)
    assert admitted('other')


@pytest.mark.parametrize('kind', ['wrong','missing','symlink','world-writable','hardlink','directory'])
def test_invalid_enrollment_fails_closed(protected, kind):
    policy, _ = protected; path = policy/'enrolled'
    if kind == 'wrong':
        path.write_bytes(b'wrong')
    elif kind == 'missing':
        path.unlink()
    elif kind == 'symlink':
        path.unlink(); path.symlink_to('missing')
    elif kind == 'world-writable':
        path.chmod(0o666)
    elif kind == 'hardlink':
        os.link(path,policy/'alias')
    else:
        path.unlink(); path.mkdir()
    with pytest.raises(PermissionError):
        admitted()


def test_missing_required_and_legacy(protected, monkeypatch):
    policy, _ = protected
    (policy/'enrolled').unlink(); policy.rmdir()
    assert admitted()
    monkeypatch.setenv(r.REQUIRED, '1')
    with pytest.raises(PermissionError):
        admitted()
    monkeypatch.setenv(r.REQUIRED, 'unexpected')
    with pytest.raises(PermissionError):
        admitted()


def test_directory_symlink_and_unsafe_permissions(protected):
    policy, _ = protected
    policy.chmod(0o777)
    with pytest.raises(PermissionError):
        admitted()
    policy.chmod(0o755)
    other = policy.with_name('other'); policy.rename(other); policy.symlink_to(other)
    with pytest.raises(PermissionError):
        admitted()


def test_exclusive_refuses_inflight_cross_process(protected):
    policy, state = protected
    confirm = write_plan(state)
    program = ('from pathlib import Path\nfrom netconfig import r8_collector_retirement as r\n'
               'import sys\nr.POLICY=Path(sys.argv[1])\nwith r.admission("branch"):\n'
               ' print("ready",flush=True)\n sys.stdin.readline()\n')
    child = subprocess.Popen([sys.executable,'-B','-c',program,str(policy)], stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
    try:
        assert child.stdout.readline().strip() == 'ready'
        with pytest.raises(PermissionError):
            r.retire(state,confirm)
        assert not (policy/r.marker('branch')).exists()
    finally:
        child.communicate('\n',timeout=10)
    assert child.returncode == 0
    r.retire(state,confirm)
    assert subprocess.run([sys.executable,'-B','-c',program,str(policy)],input='\n',text=True,capture_output=True,timeout=10).returncode != 0


def test_readers_refuse_exclusive_operation(protected):
    with r.policy(exclusive=True, required=True):
        with pytest.raises(PermissionError):
            admitted()


def test_nonroot_reader_does_not_need_marker_contents(protected):
    policy, _ = protected
    retire(protected)
    code = ('from pathlib import Path; from netconfig import r8_collector_retirement as r; '
            'import sys; r.POLICY=Path(sys.argv[1]); exec("with r.admission(sys.argv[2]):\\n pass")')
    # /tmp source is accessible to nobody; no real service or user config touched.
    for site, expected in [('other',0), ('branch',1)]:
        completed = subprocess.run([sys.executable,'-B','-c',code,str(policy),site],user=65534,group=65534,extra_groups=[],capture_output=True,timeout=10)
        assert (completed.returncode != 0) == bool(expected), completed.stderr


def test_actual_http_and_restored_pairing_refused(console, protected):
    service,cfg = setup_site(console)
    args=(cfg['site'],cfg['token'],cfg['instance'])
    assignment=service.assignment(*args)
    path='/api/v1/site-collector/assignment?site=branch&instance='+cfg['instance']
    headers={'Authorization':'Bearer '+cfg['token']}
    assert console.request('GET',path,headers=headers)[0] == 200
    before = dict(service.conn.execute('SELECT * FROM site_collectors WHERE site=?',('branch',)).fetchone())
    retire(protected)
    assert console.request('GET',path,headers=headers)[0] == 403
    results=path.replace('/assignment?','/results?')
    assert console.request('POST',results,form={'generation':cfg['generation'],'samples':'[]'},headers=headers)[0] == 403
    for fn, vals in [(service.authenticate,args),(service.assignment,args),
                     (service.ingest,(*args,{'generation':cfg['generation'],'samples':[sample(assignment['jobs'][0])]}))]:
        with pytest.raises(PermissionError):
            fn(*vals)
    for fn, vals in [(service.configure,('branch','Branch',['remote'],'tester')),
                     (service.set_enabled,('branch',True,'tester')),(service.release,('branch','tester'))]:
        with pytest.raises(ValueError):
            fn(*vals)
    # Same old DB/token still enabled, but independent policy wins.
    after = dict(service.conn.execute('SELECT * FROM site_collectors WHERE site=?',('branch',)).fetchone())
    assert before == after
    assert assigned_devices(console.m) == {'remote'}
    assert service.all()[0]['status'] == 'Retirement HOLD'


def test_projection_keeps_pending_and_no_credential_access(console, protected, monkeypatch):
    service,cfg = setup_site(console)
    retire(protected)
    def unexpected(*args, **kwargs):
        pytest.fail('Retired projection accessed database')
    monkeypatch.setattr(service,'conn',None)
    monkeypatch.setattr(snmp,'credential_transaction',unexpected)
    service.project('branch')
    snmp.project(console.m,'branch')


def test_agent_cancels_offline_jobs_and_preserves_spool(protected, tmp_path):
    spool=Spool(tmp_path/'spool.db','generation')
    class Worker:
        stopped=False
        def stop(self):
            self.stopped=True
    worker=Worker()
    def unexpected(*args, **kwargs):
        pytest.fail('Retired collector contacted controller or started worker')
    agent=Agent({'site':'branch','generation':'generation'},spool,transport=unexpected,process_factory=unexpected)
    try:
        agent.active['job']=(worker,0); agent.jobs['job']={'kind':'port'}; agent.lease_until=100
        spool.append('job',[{'kind':'port'}],time.time())
        retire(protected)
        assert agent.tick()['state']=='Collector retirement HOLD'
        assert worker.stopped and not agent.active and not agent.jobs and not agent.lease_until
        assert spool.pending()==1
    finally:
        agent.close(); spool.close()


def test_worker_holds_lock_through_io_and_denies_after_retirement(protected, monkeypatch):
    policy,state = protected; confirm = write_plan(state); called=[]
    def work(job):
        assert '_r8_collector_site' not in job
        with pytest.raises(PermissionError):
            r.retire(state,confirm)
        called.append(job)
        return ['test']
    monkeypatch.setattr(monitor_worker,'_collect',work)
    job={'kind':'port','_r8_collector_site':'branch'}
    assert monitor_worker.collect(job)==['test']
    r.retire(state,confirm)
    with pytest.raises(PermissionError):
        monitor_worker.collect(job)
    assert len(called)==1


def test_exchange_subprocess_boundary(protected, monkeypatch):
    from netconfig import site_agent
    def work(request):
        with pytest.raises(PermissionError):
            retire(protected)
        return {"ack": 1}
    monkeypatch.setattr(site_agent,'_exchange_admitted',work)
    request={'config':{'site':'branch'}}
    assert site_agent._exchange(request)=={'ack':1}
    retire(protected)
    with pytest.raises(PermissionError):
        site_agent._exchange(request)


def test_failed_publication_keeps_partial_deny(protected, monkeypatch):
    policy,state = protected
    confirm = write_plan(state)
    def broken(fd,name,value):
        f=os.open(name,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600,dir_fd=fd)
        os.close(f)
        raise OSError('fixture interrupted publication')
    monkeypatch.setattr(pub,'create',broken)
    with pytest.raises(OSError):
        r.retire(state,confirm)
    assert (policy/r.marker('branch')).exists()
    with pytest.raises(PermissionError):
        admitted()
    with pytest.raises(ValueError):
        r.retire(state,confirm)


def test_snapshot_restore_cannot_reenable_retired_site(protected,tmp_path):
    from test_site04_restore_fence import create_fixture, snapshot, restore, manager
    home=tmp_path/'home'; snap=tmp_path/'snapshot'
    m,s,cfg=create_fixture(home)
    try:
        assert s.assignment(cfg['site'],cfg['token'],cfg['instance'])['jobs']
    finally:
        m.close()
    assert snapshot(home,snap)['verified']
    retire(protected)
    assert restore(home,snap)['restored']
    m=manager(home)
    try:
        s=Sites(m)
        with pytest.raises(PermissionError):
            s.assignment(cfg['site'],cfg['token'],cfg['instance'])
        with pytest.raises(ValueError):
            s.configure('branch','Branch',['sw'],'test')
        assert s.all()[0]['status']=='Retirement HOLD'
        assert assigned_devices(m)=={'sw'}
    finally:
        m.close()


def test_actual_snmp_credential_dispatch_retired(snmp_setup, protected, monkeypatch):
    m,s,cfg=snmp_setup
    args=(cfg['site'],cfg['token'],cfg['instance'])
    jobs=s.assignment(*args)['jobs']
    assert any(j.get('credential') == {'community':'fixture-community'} for j in jobs)
    state=dict(s.conn.execute('SELECT * FROM site_collectors WHERE site=?',('branch',)).fetchone())
    retire(protected)
    def unexpected(*args,**kwargs):
        pytest.fail('Retired credential resolution reached Vault')
    monkeypatch.setattr(m.vault,'guard',unexpected)
    assert snmp.credential_jobs(m,m.inv.get('sw'),state)==[]
    with pytest.raises(PermissionError):
        s.assignment(*args)


def test_external_profile_cannot_downgrade_missing_policy(protected, monkeypatch):
    policy,_=protected
    (policy/'enrolled').unlink(); policy.rmdir()
    monkeypatch.setenv('NETCONFIG_R8_EXTERNAL_PROFILE','1')
    with pytest.raises(PermissionError):
        admitted()


def test_http_guard_covers_response_serialization(console, protected, monkeypatch):
    from netconfig.web import Console
    s,cfg=setup_site(console)
    old=Console._api_json
    observed=[]
    def wrapped(self,*args,**kwargs):
        with pytest.raises(PermissionError):
            retire(protected)
        observed.append(True)
        return old(self,*args,**kwargs)
    monkeypatch.setattr(Console,'_api_json',wrapped)
    path='/api/v1/site-collector/assignment?site=branch&instance='+cfg['instance']
    assert console.request('GET',path,headers={'Authorization':'Bearer '+cfg['token']})[0]==200
    assert observed==[True]
    retire(protected)


def test_enrolled_agent_without_site_fails_closed(protected, tmp_path):
    spool=Spool(tmp_path/'spool.db','generation')
    def unexpected(*args,**kwargs):
        pytest.fail('Unidentified enrolled agent reached network')
    a=Agent({'generation':'generation'},spool,transport=unexpected,process_factory=unexpected)
    try:
        assert a.tick()['state']=='Collector retirement HOLD'
    finally:
        a.close(); spool.close()
