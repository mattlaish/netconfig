"""Real scratch credential removal; existing custody/cluster fixture; no live commands."""
from contextlib import contextmanager
import os
from pathlib import Path
import pytest
from netconfig import r8_stale_deprovision as s, r8_quarantine as q, r8_layout as l
from netconfig import r8_publish as p, r8_cluster_plan as c, r8_hold as h, r8_transfer as tr
from test_site04_r8_quarantine import setup, execute, MOUNT, props, distributed, provision, put
from test_site04_r8_fence_cluster_plan import CLUSTER_PLAN


@pytest.fixture(params=[False, True])
def lab(setup, tmp_path, monkeypatch, request):
    d = setup
    execute(d)
    state = d['receiver']; epoch = d['high']['epoch']
    craw = p.canonical(CLUSTER_PLAN | {k:d['plan'][k] for k in ('vg_uuid','lv_uuid','mountpoint','postgres_unit')})
    lp = {'schema':1,'cluster_plan_sha256':l.digest(craw),'postgres_major':17,
          'dbname':'netconfig','dbuser':'netconfig_app','port':5432,'evidence_signing':request.param}
    raw = p.canonical(lp)
    put(state,c.PLAN,craw);put(state,l.PLAN,raw)
    pin = {'schema':1,'quarantine_plan_sha256':d['confirm_plan'],
           'quarantine_receipt_sha256':l.digest((state/f'quarantine-receipt-{epoch}.json').read_bytes()),
           'layout_plan_sha256':l.digest(raw)}
    put(state,s.PLAN,pin)
    root = tmp_path/'node-local';root.mkdir(mode=0o700)
    secrets = root/'netconfig-r8-secrets';secrets.mkdir(mode=0o700)
    for name in l.credentials(lp):
        f=secrets/name; f.write_bytes(b'synthetic-not-a-secret'); f.chmod(0o600)
    # Fixture scratch path lives under pytest's temporary root; only replace
    # production ancestor-walk, not fd/no-follow/ownership/device verification.
    @contextmanager
    def scratch_parent(path):
        assert Path(path) in (root,state)
        fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        try:
            yield fd
        finally:
            os.close(fd)
    monkeypatch.setattr(l,'SECRET_DIR',secrets)
    monkeypatch.setattr(l,'root_directory',scratch_parent)
    monkeypatch.setattr(q,'host_mountinfo',lambda:MOUNT)
    return d|{'state':state,'secrets':secrets,'pin':l.digest(p.canonical(pin)),
              'intent':state/f'stale-deprovision-intent-{epoch}.json',
              'receipt':state/f'stale-deprovision-receipt-{epoch}.json','names':l.credentials(lp)}


def run(d, **kw):
    return s.deprovision(str(d['state']), d['pin'], **kw)


def test_real_deprovision_and_readonly_retry(lab):
    before=(h.HOLD_PATH).read_bytes()
    result=run(lab)
    assert not list(lab['secrets'].iterdir()) and result['credential_names']==sorted(lab['names'])
    assert result['state']=='node_local_writer_credentials_absent'
    assert all(result[k] is False for k in (*tr.FALSE_AUTHORITY,'all_writer_exclusion','credential_revocation_verified'))
    assert lab['intent'].is_file() and lab['receipt'].is_file()
    assert b'synthetic-not-a-secret' not in lab['intent'].read_bytes()+lab['receipt'].read_bytes()
    assert run(lab)==result and h.HOLD_PATH.read_bytes()==before
    with pytest.raises(RuntimeError,match='HOLD'):
        h.require_unheld()


@pytest.mark.parametrize('cause',['digest','missing_receipt','receipt_drift','quorum','storage','postgres','service','hold','extra','missing','symlink','hardlink','mode','dir_mode','mount','pending','layout'])
def test_preflight_no_removal(lab,monkeypatch,cause):
    d=lab; path=d['secrets']/d['names'][0]
    if cause=='digest':
        d['pin']='0'*64
    elif cause=='missing_receipt':
        (d['state']/f'quarantine-receipt-{d["high"]["epoch"]}.json').unlink()
    elif cause=='receipt_drift':
        put(d['state'],f'quarantine-receipt-{d["high"]["epoch"]}.json',{'bad':True})
    elif cause=='quorum':
        d['behavior']['cluster']=d['behavior']['cluster'].replace(b'with_quorum="true"',b'with_quorum="false"')
    elif cause=='storage':
        d['behavior']['storage']=d['behavior']['storage'].replace(b'inactive',b'active')
    elif cause=='postgres':
        d['states'][d['plan']['postgres_unit']]=props(d['plan']['postgres_unit'],False)
    elif cause=='service':
        d['states'][q.UNITS[1]]=props(q.UNITS[1],False)
    elif cause=='hold':
        h.HOLD_PATH.unlink()
    elif cause=='extra':
        (d['secrets']/'unknown').touch()
    elif cause=='missing':
        path.unlink()
    elif cause=='symlink':
        path.unlink();path.symlink_to(d['state']/q.PLAN)
    elif cause=='hardlink':
        os.link(path,d['secrets'].parent/'alias')
    elif cause=='mode':
        path.chmod(0o644)
    elif cause=='dir_mode':
        d['secrets'].chmod(0o755)
    elif cause=='mount':
        monkeypatch.setattr(q,'host_mountinfo',lambda:MOUNT+f'2 1 8:1 / {d["secrets"]} rw - ext4 /dev/sda1 rw\n')
    elif cause=='pending':
        put(d['state'],p.PENDING,{'pending':True})
    elif cause=='layout':
        put(d['state'],l.PLAN,{'schema':1})
    before=set(os.listdir(d['secrets']))
    with pytest.raises((ValueError,OSError)):
        run(d)
    assert set(os.listdir(d['secrets']))==before and not d['intent'].exists() and not d['receipt'].exists()


def test_interrupted_removal_exact_resume(lab,monkeypatch):
    real=os.unlink; calls=[]
    def interrupted(name,*,dir_fd=None):
        if name in lab['names'] and dir_fd is not None:
            calls.append(name)
            if len(calls)==2:
                raise OSError('injected interruption')
        return real(name,dir_fd=dir_fd)
    with monkeypatch.context() as m:
        m.setattr(s.os,'unlink',interrupted)
        with pytest.raises(OSError):
            run(lab)
    assert lab['intent'].exists() and not lab['receipt'].exists()
    assert len(list(lab['secrets'].iterdir()))==len(lab['names'])-1
    with pytest.raises(ValueError,match='resume'):
        run(lab)
    assert run(lab,resume=True)['state']=='node_local_writer_credentials_absent'
    assert not list(lab['secrets'].iterdir())


def test_replacement_not_removed_on_resume(lab,monkeypatch):
    real=p.create
    def interrupted(fd,name,value):
        real(fd,name,value)
        if name.startswith('stale-deprovision-intent-'):
            raise OSError('after intent')
    with monkeypatch.context() as m:
        m.setattr(p,'create',interrupted)
        with pytest.raises(OSError):
            run(lab)
    f=lab['secrets']/lab['names'][0];f.unlink();f.write_bytes(b'new credential');f.chmod(0o600)
    with pytest.raises(ValueError):
        run(lab,resume=True)
    assert f.read_bytes()==b'new credential' and not lab['receipt'].exists()


def test_completed_never_deletes_reintroduced_credentials(lab):
    run(lab);f=lab['secrets']/lab['names'][0];f.write_bytes(b'new');f.chmod(0o600)
    with pytest.raises(ValueError):
        run(lab,resume=True)
    assert f.read_bytes()==b'new'


def test_after_intent_authority_loss_stops_removal(lab,monkeypatch):
    real=p.create
    def interrupted(fd,name,value):
        real(fd,name,value)
        if name.startswith('stale-deprovision-intent-'):
            lab['behavior']['cluster']=lab['behavior']['cluster'].replace(b'with_quorum="true"',b'with_quorum="false"')
    monkeypatch.setattr(p,'create',interrupted)
    with pytest.raises(ValueError):
        run(lab)
    assert lab['intent'].exists() and not lab['receipt'].exists() and set(os.listdir(lab['secrets']))==set(lab['names'])


def test_no_resume_without_intent(lab):
    with pytest.raises(ValueError):
        run(lab,resume=True)
    assert not lab['intent'].exists() and set(os.listdir(lab['secrets']))==set(lab['names'])


def test_secret_contents_never_opened(lab,monkeypatch):
    real=os.open
    def no_secret_open(name,*args,**kw):
        if isinstance(name,(str,Path)) and Path(name).name in lab['names']:
            raise AssertionError('credential must not be opened')
        return real(name,*args,**kw)
    monkeypatch.setattr(s.os,'open',no_secret_open)
    assert run(lab)['state']=='node_local_writer_credentials_absent'


def test_missing_host_root_mount_refuses(lab,monkeypatch):
    monkeypatch.setattr(q,'host_mountinfo',lambda:'2 1 8:1 / /boot rw - ext4 /dev/sda1 rw\n')
    with pytest.raises(ValueError):
        run(lab)
    assert not lab['intent'].exists()


def test_receipt_publication_failure_exact_resume(lab,monkeypatch):
    real=p.create
    def fail(fd,name,value):
        if name.startswith('stale-deprovision-receipt-'):
            raise OSError('injected receipt failure')
        real(fd,name,value)
    with monkeypatch.context() as m:
        m.setattr(p,'create',fail)
        with pytest.raises(OSError):
            run(lab)
    assert lab['intent'].exists() and not lab['receipt'].exists() and not list(lab['secrets'].iterdir())
    assert run(lab,resume=True)['state']=='node_local_writer_credentials_absent'


def test_nonlocal_root_profile_refuses(lab,monkeypatch):
    monkeypatch.setattr(q,'host_mountinfo',lambda:MOUNT.replace('ext4','nfs'))
    with pytest.raises(ValueError):
        run(lab)
    assert not lab['intent'].exists()
