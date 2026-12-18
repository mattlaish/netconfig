"""Protected checkpoint transfer + OCF action lifecycle; synthetic etcd, no cluster changes."""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET

import pytest
from netconfig import r8_custody as r8, r8_publish as pub, r8_transfer as tr, r8_ocf as ocf
from netconfig.manager import Manager
from test_site04_r8_custody import HIGH, REC
from test_site04_r8_publication import provision, SimulatedEtcd, arguments
from test_site04_approved_nxapi import tls_fixture, Server


def private_dir(path):
    path.mkdir(); path.chmod(0o700)
    return path


def put(directory, name, value):
    path = directory/name
    path.write_bytes(value if isinstance(value, bytes) else pub.canonical(value))
    path.chmod(0o600)
    return path


@pytest.fixture
def distributed(provision, tmp_path, monkeypatch):
    state, successor, write = provision
    # Bind to real current boot for the local resource test (synthetic owner).
    successor['boot_id'] = Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    write('successor.json', successor)
    model = SimulatedEtcd(state)
    monkeypatch.setattr(pub, 'post', model.post)
    args = arguments(provision)
    result = pub.publish(**args)
    connection = {k: args[k] for k in ('host','port','pin','ca','cert','key')}
    raw = tr.export_bundle(state=str(state), **connection)
    receiver = private_dir(tmp_path/'receiver')
    put(receiver, pub.CHECKPOINT, HIGH)
    put(receiver, 'transfer.json', raw)
    return dict(custodian=state, receiver=receiver, successor=successor, model=model,
                high=result['committed_checkpoint'], raw=raw, connection=connection,
                confirm=hashlib.sha256(raw).hexdigest())


def receive(d, **overrides):
    return tr.import_bundle(**(dict(state=str(d['receiver']),confirm=d['confirm'],**d['connection'])|overrides))


def test_export_import_and_idempotent_retry(distributed):
    d=distributed; model=d['model']; assert model.commits==1
    assert json.loads(d['raw'])['committed_checkpoint']==d['high']
    before=len(model.calls)
    result=receive(d)
    assert result['checkpoint']==d['high']
    assert all(result[k] is False for k in tr.FALSE_AUTHORITY)
    assert r8.read_checkpoint(d['receiver']/pub.CHECKPOINT)==d['high']
    assert not (d['receiver']/tr.STAGED).exists()
    assert receive(d)==result
    assert model.commits==1 and len(model.calls)==before+6
    assert all(c[0]=='/v3/kv/range' for c in model.calls[before:])
    assert json.loads((d['receiver']/'transfer-receipt-9.json').read_text())['transfer_sha256']==d['confirm']


@pytest.mark.parametrize('change',['digest','missing_checkpoint','wrong_prior','skip_epoch','foreign_cluster','bad_record','grant','wrong_state','noncanonical','symlink','mode','existing_receipt','staged_without_receipt'])
def test_reject_bad_transfer_before_mutation(distributed,change):
    d=distributed; target=d['receiver']; raw=d['raw']; data=json.loads(raw)
    if change=='digest':
        d['confirm']='0'*64
    elif change=='missing_checkpoint':
        (target/pub.CHECKPOINT).unlink()
    elif change=='wrong_prior':
        put(target,pub.CHECKPOINT,HIGH|{'record_sha256':'0'*64})
    elif change=='skip_epoch':
        data['successor']['epoch']=10
    elif change=='foreign_cluster':
        data['committed_checkpoint']['cluster_id']=1
    elif change=='bad_record':
        data['successor']['owner']='foreign'
    elif change=='grant':
        data['writer_admission']=True
    elif change=='wrong_state':
        data['state']='custody_published'
    elif change=='noncanonical':
        raw+=b'\n'
    elif change=='symlink':
        (target/'transfer.json').unlink(); (target/'transfer.json').symlink_to(d['custodian']/'receipt-9.json')
    elif change=='mode':
        (target/'transfer.json').chmod(0o666)
    elif change=='existing_receipt':
        put(target,'transfer-receipt-9.json',{'bad':True})
    elif change=='staged_without_receipt':
        put(target,tr.STAGED,d['high'])
    if change in {'skip_epoch','foreign_cluster','bad_record','grant','wrong_state'}:
        raw=pub.canonical(data)
    if change in {'skip_epoch','foreign_cluster','bad_record','grant','wrong_state','noncanonical'}:
        put(target,'transfer.json',raw);d['confirm']=hashlib.sha256(raw).hexdigest()
    before={p.name:p.read_bytes() for p in target.iterdir() if p.is_file()}
    calls=len(d['model'].calls)
    with pytest.raises((ValueError,OSError)):
        receive(d)
    assert {p.name:p.read_bytes() for p in target.iterdir() if p.is_file()}==before
    assert len(d['model'].calls)==calls


@pytest.mark.parametrize('change',['rollback','revision','audit','cluster','leased','missing','concurrent_successor'])
def test_remote_mismatch_never_installs(distributed,monkeypatch,change):
    d=distributed; model=d['model']; original=model.post
    if change=='rollback':
        model.reply['kvs'][0]['value']=pub.b64(pub.canonical(REC))
    elif change=='revision':
        model.reply['kvs'][0]['mod_revision']='57';model.reply['header']['revision']='57'
    elif change=='audit':
        model.audit['kvs'][0]['version']='2'
    elif change=='cluster':
        model.reply['header']['cluster_id']='1'
    elif change=='leased':
        model.reply['kvs'][0]['lease']='1'
    elif change=='missing':
        model.reply['count']='0';model.reply['kvs']=[]
    elif change=='concurrent_successor':
        def changed(*args,**kw):
            result=original(*args,**kw)
            if args[3]['key']==pub.b64(pub.audit_key(9).encode()):
                model.reply['kvs'][0]['value']=pub.b64(pub.canonical(REC))
            return result
        monkeypatch.setattr(pub,'post',changed)
    with pytest.raises((ValueError,OSError,KeyError)):
        receive(d)
    assert r8.read_checkpoint(d['receiver']/pub.CHECKPOINT)==r8.checkpoint(HIGH)
    assert not (d['receiver']/tr.STAGED).exists() and not (d['receiver']/'transfer-receipt-9.json').exists()


def test_export_refuses_pending_or_stale_receipt(distributed):
    d=distributed; args=dict(state=str(d['custodian']),**d['connection'])
    pending=put(d['custodian'],pub.PENDING,b'pending')
    with pytest.raises(ValueError):
        tr.export_bundle(**args)
    pending.unlink()
    put(d['custodian'],'receipt-9.json',{'bad':True})
    with pytest.raises(ValueError):
        tr.export_bundle(**args)


@pytest.mark.parametrize('failure',['receipt','stage','replace','directory_sync'])
def test_interruption_and_exact_resume(distributed,monkeypatch,failure):
    d=distributed; target=d['receiver']
    with monkeypatch.context() as m:
        if failure in {'receipt','stage'}:
            original=pub.create
            def broken(fd,name,value):
                if name==('transfer-receipt-9.json' if failure=='receipt' else tr.STAGED):
                    raise OSError('synthetic disk error')
                return original(fd,name,value)
            m.setattr(pub,'create',broken)
        elif failure=='replace':
            m.setattr(tr.os,'replace',lambda *a,**k:(_ for _ in ()).throw(OSError('synthetic rename failure')))
        else:
            original=tr.os.fsync
            def broken(fd):
                if json.loads((target/pub.CHECKPOINT).read_text())['epoch']==9:
                    raise OSError('synthetic post-rename sync failure')
                return original(fd)
            m.setattr(tr.os,'fsync',broken)
        with pytest.raises(OSError):
            receive(d)
    assert json.loads((target/pub.CHECKPOINT).read_text())['epoch']==(9 if failure=='directory_sync' else 8)
    assert receive(d)['checkpoint']==d['high']
    assert d['model'].commits==1
    assert not (target/tr.STAGED).exists()


def test_real_tls_transfer_and_ocf_subprocess(distributed,tls_fixture,tmp_path):
    d=distributed;root,pin=tls_fixture;model=d['model']; target=d['receiver']
    with Server(tls_fixture,model.request,mtls=True) as server:
        connection=dict(host='127.0.0.1',port=server.port,pin=pin,ca=str(root/'ca.pem'),cert=str(root/'client.pem'),key=str(root/'client.key'))
        raw=tr.export_bundle(state=str(d['custodian']),**connection)
        assert raw==d['raw'];assert receive(d,**connection)['checkpoint']==d['high']
        conf=connection|{k:d['successor'][k] for k in ('owner','database_identity','storage_identity','recovery_plan_sha256')}
        put(target,ocf.CONFIG,conf);run=private_dir(tmp_path/'run')
        env=os.environ|{'OCF_RESKEY_state_dir':str(target),'OCF_RESKEY_runtime_dir':str(run)}
        def execute(name):
            return subprocess.run([sys.executable,'-m','netconfig.r8_ocf',name],env=env,capture_output=True,timeout=25)
        metadata=ET.fromstring(execute('meta-data').stdout);assert {a.attrib['name'] for a in metadata.findall('actions/action')}=={'start','stop','monitor','validate-all','meta-data'}
        assert execute('validate-all').returncode==0
        assert execute('monitor').returncode==7
        assert execute('start').returncode==0 and execute('monitor').returncode==0
        assert execute('start').returncode==0
        assert all(json.loads((run/ocf.MARKER).read_text())[k] is False for k in tr.FALSE_AUTHORITY)
        model.reply['kvs'][0]['value']=pub.b64(pub.canonical(REC))
        assert execute('monitor').returncode==1 and execute('start').returncode==1
        calls=len(server.calls); assert execute('stop').returncode==0 and execute('stop').returncode==0
        assert execute('monitor').returncode==7 and len(server.calls)==calls
        assert all(c[0]=='/v3/kv/range' and c[3] for c in server.calls)


@pytest.fixture
def ready(distributed,tmp_path):
    d=distributed;receive(d); target=d['receiver'];run=private_dir(tmp_path/'run')
    conf=d['connection']|{k:d['successor'][k] for k in ('owner','database_identity','storage_identity','recovery_plan_sha256')}
    conf.update({k:str(put(target,'fixture-'+k,b'synthetic TLS file')) for k in ('ca','cert','key')}); put(target,ocf.CONFIG,conf)
    return d,run,conf


@pytest.mark.parametrize('change',['owner','database_identity','storage_identity','recovery_plan_sha256','boot','pending','checkpoint','audit','config','stale_marker','runtime_permissions','same_directory'])
def test_ocf_start_refuses_wrong_or_uncertain_state(ready,change):
    d,run,conf=ready;target=d['receiver']
    if change in {'owner','database_identity','storage_identity','recovery_plan_sha256'}:
        conf[change]='wrong' if change=='owner' else '0'*64;put(target,ocf.CONFIG,conf)
    elif change=='boot':
        d['model'].reply['kvs'][0]['value']=pub.b64(pub.canonical(d['successor']|{'boot_id':REC['boot_id']}))
    elif change=='pending':
        put(target,pub.PENDING,b'pending')
    elif change=='checkpoint':
        put(target,pub.CHECKPOINT,HIGH)
    elif change=='audit':
        d['model'].audit['kvs'][0]['version']='2'
    elif change=='config':
        put(target,ocf.CONFIG,b'{"host":"x","host":"y"}')
    elif change=='stale_marker':
        put(run,ocf.MARKER,{'bad':True})
    elif change=='runtime_permissions':
        run.chmod(0o777)
    elif change=='same_directory':
        run=target
    assert ocf.action('start',str(target),str(run))!=0
    if change!='stale_marker':
        assert not (run/ocf.MARKER).exists()
    assert d['model'].commits==1


def test_monitor_does_not_silently_refresh_marker(ready):
    d,run,conf=ready;target=d['receiver']
    assert ocf.action('start',str(target),str(run))==0
    old=(run/ocf.MARKER).read_bytes()
    put(target,ocf.CONFIG,pub.canonical(conf)+b'\n')
    assert ocf.action('monitor',str(target),str(run))==1
    assert (run/ocf.MARKER).read_bytes()==old
    assert ocf.action('stop',None,str(run))==0


def test_external_profile_still_blocked_after_transfer_and_readiness(ready,monkeypatch,tmp_path):
    d,run,_=ready
    assert ocf.action('start',str(d['receiver']),str(run))==0
    monkeypatch.setenv('NETCONFIG_R8_EXTERNAL_PROFILE','1')
    with pytest.raises(RuntimeError,match='not admitted'):
        Manager(str(tmp_path/'database'))
    assert not (tmp_path/'database').exists()


@pytest.mark.parametrize('change',['missing','writable','key_permissions','symlink','hardlink'])
def test_ocf_tls_file_protection(ready,change):
    d,run,conf=ready; path=Path(conf['key'] if change=='key_permissions' else conf['ca'])
    if change=='missing':
        path.unlink()
    elif change=='writable':
        path.chmod(0o666)
    elif change=='key_permissions':
        path.chmod(0o644)
    elif change=='symlink':
        path.unlink();path.symlink_to(conf['cert'])
    elif change=='hardlink':
        os.link(path,d['receiver']/'alias')
    before=len(d['model'].calls)
    assert ocf.action('start',str(d['receiver']),str(run))==1
    assert len(d['model'].calls)==before
    assert not (run/ocf.MARKER).exists()


def test_ocf_validate_all_rejects_unparseable_certificates(ready):
    d,run,_=ready
    assert ocf.action('validate-all',str(d['receiver']),str(run))==1


def test_ocf_checkpoint_lock_held_during_marker_publication(ready,monkeypatch):
    d,run,_=ready
    original=pub.create
    def create(fd,name,value):
        if name==ocf.MARKER:
            with pytest.raises(BlockingIOError):
                with pub.locked_state(d['receiver']):
                    pytest.fail('checkpoint lock released')
        return original(fd,name,value)
    monkeypatch.setattr(pub,'create',create)
    assert ocf.action('start',str(d['receiver']),str(run))==0


def test_revalidation_refuses_decreasing_header_revision(distributed,monkeypatch):
    d=distributed;model=d['model'];original=model.post
    model.reply['header']['revision']='70';model.audit['header']['revision']='70'
    def changed(*args,**kwargs):
        result=original(*args,**kwargs)
        if args[3]['key']==pub.b64(pub.audit_key(9).encode()):
            model.reply['header']['revision']='69'
        return result
    monkeypatch.setattr(pub,'post',changed)
    with pytest.raises(ValueError):
        receive(d)
    assert r8.read_checkpoint(d['receiver']/pub.CHECKPOINT)==r8.checkpoint(HIGH)


def test_decreasing_audit_header_refuses_transfer(distributed):
    d=distributed;d['model'].reply['header']['revision']='70'
    with pytest.raises(ValueError):
        receive(d)
    assert r8.read_checkpoint(d['receiver']/pub.CHECKPOINT)==r8.checkpoint(HIGH)


def test_ocf_required_held_start_refuses_missing_plan(ready):
    d,run,_=ready;target=d['receiver']
    assert ocf.action('start',str(target),str(run),'1')==ocf.ERROR
    assert not (run/ocf.MARKER).exists()
    assert ocf.action('start',str(target),str(run),'unknown')==ocf.INVALID
    assert ocf.action('start',str(target),str(run))==ocf.OK
    assert ocf.action('monitor',str(target),str(run),'1')==ocf.ERROR
    assert ocf.action('stop',None,str(run),'1')==ocf.OK
