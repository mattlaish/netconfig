"""Custodian transaction and local durability tests; no native etcd/fencing."""
import copy
import hashlib
import json
import os
import subprocess
import sys
import threading

import pytest
from netconfig import r8_custody as r8, r8_publish as pub, trusted_https as https
from netconfig.manager import Manager
from test_site04_r8_custody import REC, HIGH, response
from test_site04_approved_nxapi import tls_fixture, Server


@pytest.fixture
def provision(tmp_path):
    if os.geteuid() != 0:
        pytest.skip('Real root-owned custodian state required')
    state = tmp_path/'custodian'
    state.mkdir(mode=0o700)
    state.chmod(0o700)  # clear inherited setgid on the scratch filesystem
    def write(name, value):
        p = state/name
        p.write_bytes(value if isinstance(value, bytes) else pub.canonical(value))
        p.chmod(0o600)
    successor = REC | {'epoch': 9, 'previous_epoch': 8, 'owner': 'node-b'}
    for name, field in pub.EVIDENCE.items():
        raw = ('SYNTHETIC custody evidence: '+name).encode()
        write(name, raw)
        successor[field] = hashlib.sha256(raw).hexdigest()
    write(pub.CHECKPOINT, HIGH)
    write('successor.json', successor)
    return state, successor, write


class SimulatedEtcd:
    """Wire-format transaction model; not proof of etcd native behavior."""
    def __init__(self, state, mode='success'):
        self.state = state
        self.mode = mode
        self.calls = []
        self.reply = response()
        self.audit = None
        self.commits = 0

    def request(self, payload):
        if 'compare' not in payload:
            if payload['key'] == pub.b64(r8.KEY.encode()):
                result = copy.deepcopy(self.reply)
                if self.mode == 'bad_readback' and self.commits:
                    result['kvs'][0]['mod_revision'] = '57'
                    result['header']['revision'] = '57'
                return 200, result
            assert payload['key'] == pub.b64(pub.audit_key(9).encode())
            result = copy.deepcopy(self.audit)
            if self.mode == 'bad_audit':
                result['kvs'][0]['version'] = '2'
            return 200, result
        assert (self.state/pub.PENDING).is_file(), 'durable intent precedes request'
        assert payload['failure'] == []
        assert payload['compare'] == [
            {'key': pub.b64(r8.KEY.encode()), 'target': 'MOD', 'result': 'EQUAL', 'mod_revision': '50'},
            {'key': pub.b64(r8.KEY.encode()), 'target': 'VALUE', 'result': 'EQUAL', 'value': self.reply['kvs'][0]['value']},
            {'key': pub.b64(pub.audit_key(9).encode()), 'target': 'VERSION', 'result': 'EQUAL', 'version': '0'},
        ]
        if self.mode == 'cas_conflict':
            return 200, {'header': self.reply['header'], 'succeeded': False}
        puts = [op['request_put'] for op in payload['success']]
        assert len(puts) == 2 and puts[0]['key'] == pub.b64(r8.KEY.encode())
        assert puts[1]['key'] == pub.b64(pub.audit_key(9).encode()) and puts[0]['value'] == puts[1]['value']
        assert set(puts[0]) == set(puts[1]) == {'key','value'}
        self.commits += 1
        self.reply['header']['revision'] = '56'
        self.reply['kvs'][0].update(value=puts[0]['value'], mod_revision='56', version='9')
        self.audit = dict(header=dict(self.reply['header']),count='1',kvs=[dict(puts[1],create_revision='56',mod_revision='56',version='1')])
        if self.mode == 'lost_reply':
            raise OSError('synthetic lost response after commit')
        txn = dict(header=dict(self.reply['header']),succeeded=True,responses=[{'response_put':{'header':{'revision':'56'}}}]*2)
        if self.mode == 'wrong_cluster':
            txn['header']['cluster_id'] = '1'
        if self.mode == 'bad_txn_receipt':
            txn['responses'] = txn['responses'][:1]
        return 200, txn

    def post(self, host, port, path, payload, **kwargs):
        assert kwargs['custodian_write'] == (path == '/v3/kv/txn')
        self.calls.append((path, copy.deepcopy(payload)))
        status, reply = self.request(payload)
        assert status == 200
        return reply, '0'*64


def arguments(provision):
    state, successor, _ = provision
    return dict(state=str(state),host='127.0.0.1',port=2379,pin='a'*64,ca='fixture-ca',cert='fixture-cert',key='fixture-key',confirm=r8.digest(successor))


def test_publication_real_mutual_tls(provision, tls_fixture):
    state, successor, _ = provision
    root,pin = tls_fixture
    server_model = SimulatedEtcd(state)
    with Server(tls_fixture, server_model.request, mtls=True) as server:
        args = arguments(provision) | dict(port=server.port,pin=pin,ca=str(root/'ca.pem'),cert=str(root/'client.pem'),key=str(root/'client.key'))
        result = pub.publish(**args)
        assert [c[0] for c in server.calls] == ['/v3/kv/range','/v3/kv/txn','/v3/kv/range','/v3/kv/range']
        assert all(c[2] is None and c[3] for c in server.calls)
        assert result['successor'] == successor and result['committed_checkpoint']['min_revision'] == 56
        assert result['writer_admission'] is result['fencing_verified'] is result['ha_rejoin_authorized'] is False
        assert r8.read_checkpoint(state/pub.CHECKPOINT) == result['committed_checkpoint']
        assert json.loads((state/'receipt-9.json').read_text()) == result | {'state':'remote_commit_observed'}
        assert not (state/pub.PENDING).exists() and not (state/pub.NEXT).exists()
        assert server_model.commits == 1
        # Exact prior epoch prevents repeating the same successor.
        with pytest.raises(ValueError):
            pub.publish(**args)
        assert len(server.calls) == 4
        assert r8.read_custody(host=args['host'],port=args['port'],pin=pin,ca=args['ca'],cert=args['cert'],key=args['key'],highwater=result['committed_checkpoint'])['record'] == successor


@pytest.mark.parametrize('mode,commits',[('cas_conflict',0),('lost_reply',1),('wrong_cluster',1),('bad_txn_receipt',1),('bad_readback',1),('bad_audit',1)])
def test_uncertain_or_refused_publication_holds(provision, monkeypatch, mode, commits):
    state, successor, _ = provision
    model = SimulatedEtcd(state,mode)
    monkeypatch.setattr(pub,'post',model.post)
    with pytest.raises((ValueError,OSError)):
        pub.publish(**arguments(provision))
    assert model.commits == commits
    assert r8.checkpoint(json.loads((state/pub.CHECKPOINT).read_text())) == r8.checkpoint(HIGH)
    assert (state/pub.PENDING).exists()
    assert not (state/'receipt-9.json').exists()
    n = len(model.calls)
    with pytest.raises(ValueError,match='Unresolved'):
        pub.publish(**arguments(provision))
    assert len(model.calls) == n


@pytest.mark.parametrize('target',[pub.PENDING,pub.NEXT,'receipt-9.json'])
def test_preexisting_marker_refuses_before_network(provision,monkeypatch,target):
    state,_,write=provision
    write(target,b'partial')
    monkeypatch.setattr(pub,'post',lambda *a,**k:pytest.fail('network called'))
    with pytest.raises(ValueError):
        pub.publish(**arguments(provision))


@pytest.mark.parametrize('change',['digest','skip_epoch','authority','evidence','duplicate_json','symlink','hardlink','permissions','wrong_checkpoint'])
def test_invalid_inputs(provision,monkeypatch,change):
    state,successor,write=provision
    args=arguments(provision)
    model=SimulatedEtcd(state)
    monkeypatch.setattr(pub,'post',model.post)
    if change=='digest':
        args['confirm']='0'*64
    elif change=='skip_epoch':
        successor.update(epoch=10,previous_epoch=9);write('successor.json',successor);args['confirm']=r8.digest(successor)
    elif change=='authority':
        successor['authority_id']='foreign';write('successor.json',successor);args['confirm']=r8.digest(successor)
    elif change=='evidence':
        write('fencing-evidence.bin',b'changed')
    elif change=='duplicate_json':
        write('successor.json',b'{"schema":1,"schema":1}')
    elif change=='symlink':
        p=state/'fencing-evidence.bin';p.unlink();p.symlink_to(state/'writer-exclusion.bin')
    elif change=='hardlink':
        os.link(state/'fencing-evidence.bin',state/'extra')
    elif change=='permissions':
        (state/'fencing-evidence.bin').chmod(0o644)
    elif change=='wrong_checkpoint':
        write(pub.CHECKPOINT,HIGH|{'record_sha256':'0'*64})
    with pytest.raises((ValueError,OSError)):
        pub.publish(**args)
    assert model.commits==0 and not (state/pub.PENDING).exists()
    assert len(model.calls)==(1 if change in {'authority','wrong_checkpoint'} else 0)


def test_local_lock_refuses_second_writer(provision,monkeypatch):
    monkeypatch.setattr(pub,'post',lambda *a,**k:pytest.fail('network called'))
    with pub.locked_state(provision[0]):
        with pytest.raises(BlockingIOError):
            pub.publish(**arguments(provision))


@pytest.mark.parametrize('failure',['receipt','checkpoint','replace','unlink'])
def test_local_io_failure_after_remote_commit(provision,monkeypatch,failure):
    state,_,_=provision
    model=SimulatedEtcd(state)
    monkeypatch.setattr(pub,'post',model.post)
    orig=pub.create
    if failure in {'receipt','checkpoint'}:
        def broken(fd,name,value):
            if name==('receipt-9.json' if failure=='receipt' else pub.NEXT):
                raise OSError('fixture disk error')
            return orig(fd,name,value)
        monkeypatch.setattr(pub,'create',broken)
    else:
        monkeypatch.setattr(pub.os,failure,lambda *a,**k:(_ for _ in ()).throw(OSError('fixture disk error')))
    with pytest.raises(OSError):
        pub.publish(**arguments(provision))
    assert model.commits==1 and (state/pub.PENDING).exists()
    assert json.loads((state/pub.CHECKPOINT).read_text())['epoch']==(9 if failure=='unlink' else 8)
    n=len(model.calls)
    with pytest.raises(ValueError,match='Unresolved'):
        pub.publish(**arguments(provision))
    assert len(model.calls)==n


def test_reader_transport_disallows_transactions():
    with pytest.raises(ValueError,match='Invalid trusted HTTPS endpoint'):
        https.post('127.0.0.1',2379,'/v3/kv/txn',{},pin='a'*64)


def test_external_profile_still_blocked_after_publication(provision,monkeypatch,tmp_path):
    model=SimulatedEtcd(provision[0]);monkeypatch.setattr(pub,'post',model.post)
    assert pub.publish(**arguments(provision))['writer_admission'] is False
    monkeypatch.setenv('NETCONFIG_R8_EXTERNAL_PROFILE','1')
    with pytest.raises(RuntimeError,match='not admitted'):
        Manager(str(tmp_path/'never-start'))
    assert not (tmp_path/'never-start').exists()


def test_explicit_reconcile_after_lost_reply(provision,monkeypatch):
    state,successor,_=provision
    model=SimulatedEtcd(state,'lost_reply');monkeypatch.setattr(pub,'post',model.post)
    with pytest.raises(OSError):
        pub.publish(**arguments(provision))
    assert model.commits==1 and (state/pub.PENDING).exists()
    # A fresh invocation can only finish local state; it never issues txn.
    model.mode='success';before=len(model.calls)
    result=pub.reconcile_committed(**arguments(provision))
    assert result['reconciled'] and result['successor']==successor
    assert result['writer_admission'] is False and result['ha_rejoin_authorized'] is False
    assert [x[0] for x in model.calls[before:]]==['/v3/kv/range','/v3/kv/range']
    assert model.commits==1 and not (state/pub.PENDING).exists()
    assert r8.read_checkpoint(state/pub.CHECKPOINT)['epoch']==9
    with pytest.raises(OSError):
        pub.reconcile_committed(**arguments(provision))


@pytest.mark.parametrize('mode',['cas_conflict','bad_audit','bad_readback','wrong_cluster'])
def test_reconcile_does_not_invent_commit(provision,monkeypatch,mode):
    state,_,_=provision
    model=SimulatedEtcd(state,mode);monkeypatch.setattr(pub,'post',model.post)
    with pytest.raises(ValueError):
        pub.publish(**arguments(provision))
    if mode=='wrong_cluster':
        model.reply['header']['cluster_id']='1'
    before=len(model.calls)
    with pytest.raises(ValueError):
        pub.reconcile_committed(**arguments(provision))
    assert all(x[0]=='/v3/kv/range' for x in model.calls[before:])
    assert (state/pub.PENDING).exists() and r8.read_checkpoint(state/pub.CHECKPOINT)['epoch']==8


@pytest.mark.parametrize('failure',['receipt','checkpoint','replace','unlink'])
def test_explicit_reconcile_local_commit_interruption(provision,monkeypatch,failure):
    state,_,_=provision
    model=SimulatedEtcd(state);monkeypatch.setattr(pub,'post',model.post)
    with monkeypatch.context() as m:
        orig=pub.create
        if failure in {'receipt','checkpoint'}:
            def broken(fd,name,value):
                if name==('receipt-9.json' if failure=='receipt' else pub.NEXT):
                    raise OSError('fixture disk error')
                return orig(fd,name,value)
            m.setattr(pub,'create',broken)
        else:
            m.setattr(pub.os,failure,lambda *a,**k:(_ for _ in ()).throw(OSError('fixture disk error')))
        with pytest.raises(OSError):
            pub.publish(**arguments(provision))
    result=pub.reconcile_committed(**arguments(provision))
    assert result['reconciled'] and model.commits==1
    assert not (state/pub.PENDING).exists() and r8.read_checkpoint(state/pub.CHECKPOINT)['epoch']==9


@pytest.mark.parametrize('tamper',['evidence','receipt','next','input','approval','local'])
def test_reconcile_conflicts_hold(provision,monkeypatch,tamper):
    state,successor,write=provision
    model=SimulatedEtcd(state,'lost_reply');monkeypatch.setattr(pub,'post',model.post)
    with pytest.raises(OSError):
        pub.publish(**arguments(provision))
    args=arguments(provision)
    if tamper=='evidence':
        write('fencing-evidence.bin',b'changed')
    elif tamper=='receipt':
        write('receipt-9.json',{'unexpected':True})
    elif tamper=='next':
        write(pub.NEXT,HIGH)
    elif tamper=='input':
        write('successor.json',successor|{'owner':'node-c'})
    elif tamper=='approval':
        args['confirm']='0'*64
    elif tamper=='local':
        write(pub.CHECKPOINT,HIGH|{'record_sha256':'0'*64})
    before=len(model.calls)
    with pytest.raises(ValueError):
        pub.reconcile_committed(**args)
    assert (state/pub.PENDING).exists() and model.commits==1
    assert all(x[0]=='/v3/kv/range' for x in model.calls[before:])


def test_actual_process_death_after_remote_commit(provision,tls_fixture):
    """Kill only the scratch publisher process, after simulated server commit."""
    state,successor,_=provision
    root,pin=tls_fixture
    model=SimulatedEtcd(state)
    committed=threading.Event();release=threading.Event()
    def wire(payload):
        status,body=model.request(payload)
        if 'compare' in payload:
            committed.set()
            release.wait(10)
        return status,body
    with Server(tls_fixture,wire,mtls=True) as server:
        args=arguments(provision)|dict(port=server.port,pin=pin,ca=str(root/'ca.pem'),cert=str(root/'client.pem'),key=str(root/'client.key'))
        cmd=[sys.executable,'-m','netconfig.r8_publish','--state',str(state),'--host','127.0.0.1','--port',str(server.port),
             '--pin',pin,'--ca',args['ca'],'--cert',args['cert'],'--key',args['key'],'--confirm-record-sha256',args['confirm']]
        child=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        try:
            assert committed.wait(10), 'fixture child did not commit'
            child.kill()
            child.communicate(timeout=5)
            assert child.returncode==-9
        finally:
            if child.poll() is None:
                child.kill();child.communicate(timeout=5)
            release.set()
        assert model.commits==1 and (state/pub.PENDING).exists()
        assert r8.read_checkpoint(state/pub.CHECKPOINT)['epoch']==8
        before=len(server.calls)
        result=pub.reconcile_committed(**args)
        assert result['reconciled'] and result['successor']==successor
        assert [x[0] for x in server.calls[before:]]==['/v3/kv/range','/v3/kv/range']
        assert model.commits==1 and r8.read_checkpoint(state/pub.CHECKPOINT)['epoch']==9
        assert not (state/pub.PENDING).exists()
