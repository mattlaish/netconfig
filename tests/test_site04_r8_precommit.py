"""Predecessor custody, actual protected endpoint files, simulated etcd/nft only."""
import copy
import json
import os
from pathlib import Path
import tempfile

import pytest
from netconfig import r8_precommit as pre, r8_publish as pub, r8_custody as c
from netconfig import r8_retirement_distribution as d, r8_collector_retirement as l
from netconfig import r8_gateway_retirement as g, r8_transfer as t, r8_ocf as ocf
from test_site04_r8_custody import HIGH, REC, BOOT
from test_site04_r8_publication import SimulatedEtcd, arguments
from test_site04_r8_retirement_distribution import INVENTORY, put, admit
from test_site04_approved_nxapi import tls_fixture


@pytest.fixture
def lab(monkeypatch):
    if os.geteuid()!=0:
        pytest.skip('Root-owned protected scratch required')
    with tempfile.TemporaryDirectory(prefix='nc-precommit-',dir='/var/lib') as tmp:
        root=Path(tmp); root.chmod(0o755)
        state=root/'custody'; state.mkdir(); state.chmod(0o700)
        policy=root/'policy'; policy.mkdir(); policy.chmod(0o755)
        raw=pub.canonical(INVENTORY); pin=d.sha(raw)
        successor=REC|{'epoch':9,'previous_epoch':8,'owner':'node-b'}
        for name,field in pub.EVIDENCE.items():
            evidence=raw if name==d.SOURCE else ('fixture '+name).encode()
            put(state/name,evidence); successor[field]=d.sha(evidence)
        put(state/d.INCOMING,raw); put(state/pub.CHECKPOINT,HIGH); put(state/'successor.json',successor)
        for k in ('ca','cert','key'):
            put(root/k,b'fixture')
        args=arguments((state,successor,None))
        cfg={k:args[k] for k in ('host','port','pin')}|{k:str(root/k) for k in ('ca','cert','key')}|{k:REC[k] for k in ('owner','database_identity','storage_identity','recovery_plan_sha256')}
        put(state/ocf.CONFIG,cfg)
        put(policy/'enrolled',l.DISTRIBUTED_PREFIX+pin.encode()+b'\n',0o644)
        model=SimulatedEtcd(state)
        orig=model.request
        def request(payload):
            if payload.get('key')==pub.b64(pub.audit_key(8).encode()):
                return 200,dict(header=dict(model.reply['header']),count='1',kvs=[dict(key=payload['key'],value=pub.b64(pub.canonical(REC)),create_revision='50',mod_revision='50',version='1')])
            return orig(payload)
        model.request=request
        monkeypatch.setattr(pub,'post',model.post)
        monkeypatch.setattr(l,'POLICY',policy); monkeypatch.setattr(l,'machine_id',lambda:'1'*32)
        monkeypatch.setattr(pre,'boot_id',lambda:BOOT)
        yield dict(root=root,state=state,policy=policy,raw=raw,pin=pin,successor=successor,args=args,cfg=cfg,model=model)


def endpoint(lab):
    return pre.endpoint(lab['state'],lab['args']['confirm'])


def gateway(lab, monkeypatch):
    monkeypatch.setattr(l,'machine_id',lambda:'3'*32)
    monkeypatch.setattr(g,'local_interfaces',lambda _: [10,11])
    monkeypatch.setattr(pre,'same_namespace_as_pid1',lambda: True)   # host namespace is not part of the lab
    current=[]; mutations=[]
    def nft(*args,data=None):
        if args==('list','ruleset'):
            return pub.canonical({'nftables':current})
        assert args==('-f','-')
        assert (lab['state']/pre.GATEWAY).exists()
        assert (lab['state']/pre.boot_name(pre.boot_id())).exists()
        mutations.append(data)
        current.extend(copy.deepcopy(next(iter(x.values()))) for x in json.loads(data)['nftables'])
        return b''
    monkeypatch.setattr(g,'nft',nft)
    return current,mutations


def all_receipts(lab,monkeypatch):
    first=endpoint(lab)
    policy2=lab['root']/'policy2'; policy2.mkdir(); policy2.chmod(0o755)
    put(policy2/'enrolled',l.DISTRIBUTED_PREFIX+lab['pin'].encode()+b'\n',0o644)
    monkeypatch.setattr(l,'POLICY',policy2); monkeypatch.setattr(l,'machine_id',lambda:'2'*32)
    second=endpoint(lab)
    current,mutations=gateway(lab,monkeypatch)
    third=pre.gateway(lab['state'],lab['args']['confirm'])
    return [first,second,third],current,mutations


def bundle(lab,rows):
    raw=pub.canonical(dict(schema=1,receipts=rows)); put(lab['state']/pre.BUNDLE,raw)
    return d.sha(raw)


def test_precommit_end_to_end(lab,monkeypatch):
    with pytest.raises((ValueError,OSError)):
        pub.publish(**lab['args'])
    assert not (lab['state']/pub.PENDING).exists() and lab['model'].commits==0
    rows,current,mutations=all_receipts(lab,monkeypatch)
    assert len(mutations)==1 and current==g.objects(lab['pin'],INVENTORY['gateways'][0]['interfaces'])
    assert all(all(r[k] is False for k in pre.FLAGS) for r in rows)
    assert not (lab['policy']/d.INSTALLED).exists()
    approved=bundle(lab,rows)
    result=pub.publish(**lab['args'],confirm_precommit=approved)
    assert result['precommit_sha256']==approved and lab['model'].commits==1
    assert t.validate_bundle(result|{'state':'remote_commit_observed'})[2]==lab['successor']
    put(lab['state']/ocf.CONFIG,lab['cfg']|{k:lab['successor'][k] for k in ('owner','database_identity','storage_identity','recovery_plan_sha256')})
    assert g.isolate(lab['state'],lab['pin'])['state']=='gateway_deny_observed'
    assert len(mutations)==1  # postcommit observes, never issues a second mutation
    monkeypatch.setattr(l,'POLICY',lab['policy']); monkeypatch.setattr(l,'machine_id',lambda:'1'*32)
    d.install(lab['state'],lab['pin'])
    with pytest.raises(PermissionError):
        admit('branch')
    assert admit('unrelated')


@pytest.mark.parametrize('change',['missing','duplicate','stale','future','scope','boot','digest','prior','bool','authority','order','unapproved'])
def test_bundle_refuses_before_publication(lab,monkeypatch,change):
    rows,_,_=all_receipts(lab,monkeypatch)
    if change=='missing':
        rows.pop()
    elif change=='duplicate':
        rows[1]=rows[0]
    elif change=='stale':
        rows[0]['observed_ns']-=pre.MAX_AGE_NS+1
    elif change=='future':
        rows[0]['observed_ns']+=pre.MAX_AGE_NS
    elif change=='scope':
        rows[0]['scope']=['wrong']
    elif change=='boot':
        rows[0]['boot_id']='bad'
    elif change=='digest':
        rows[0]['successor_sha256']='0'*64
    elif change=='prior':
        rows[0]['predecessor']['epoch']=7
    elif change=='bool':
        rows[0]['schema']=True
    elif change=='authority':
        rows[0]['writer_admission']=True
    elif change=='order':
        rows.reverse()
    approved=bundle(lab,rows)
    if change=='unapproved':
        approved='0'*64
    with pytest.raises((ValueError,OSError)):
        pub.publish(**lab['args'],confirm_precommit=approved)
    assert lab['model'].commits==0 and not (lab['state']/pub.PENDING).exists()


def test_endpoint_is_held_and_lock_drains(lab):
    with l.policy():
        with pytest.raises(PermissionError):
            endpoint(lab)
    assert not (lab['policy']/l.marker('branch')).exists()
    endpoint(lab)
    assert (lab['policy']/l.marker('branch')).exists()
    for site in ('branch','unrelated'):
        with pytest.raises(PermissionError):
            admit(site)
    assert not (lab['policy']/d.INSTALLED).exists()


@pytest.mark.parametrize('change',['wrong-pin','wrong-machine','wrong-confirm','stale','wrong-owner','unsafe'])
def test_endpoint_refuses_before_mutation(lab,monkeypatch,change):
    if change=='wrong-pin':
        put(lab['policy']/'enrolled',l.DISTRIBUTED_PREFIX+b'0'*64+b'\n',0o644)
    elif change=='wrong-machine':
        monkeypatch.setattr(l,'machine_id',lambda:'4'*32)
    elif change=='wrong-confirm':
        lab['args']['confirm']='0'*64
    elif change=='stale':
        lab['model'].reply['kvs'][0]['mod_revision']='51'
    elif change=='wrong-owner':
        put(lab['state']/ocf.CONFIG,lab['cfg']|{'owner':'wrong'})
    elif change=='unsafe':
        (lab['state']/d.INCOMING).chmod(0o644)
    with pytest.raises((ValueError,OSError)):
        endpoint(lab)
    assert not (lab['policy']/l.marker('branch')).exists()


def test_gateway_uncertain_result_never_repeats(lab,monkeypatch):
    current,mutations=gateway(lab,monkeypatch); original=g.nft
    def lost(*args,**kw):
        result=original(*args,**kw)
        if args==('-f','-'):
            raise OSError('lost reply')
        return result
    monkeypatch.setattr(g,'nft',lost)
    with pytest.raises(OSError):
        pre.gateway(lab['state'],lab['args']['confirm'])
    with pytest.raises(ValueError):
        pre.gateway(lab['state'],lab['args']['confirm'])
    assert pre.gateway(lab['state'],lab['args']['confirm'],reconcile=True)['state']=='precommit_deny_observed'
    assert len(mutations)==1


def test_new_boot_restores_deny_without_network_and_same_boot_never_retries(lab,monkeypatch):
    current,mutations=gateway(lab,monkeypatch)
    pre.gateway(lab['state'],lab['args']['confirm'])
    monkeypatch.setattr(pub,'post',lambda *_a,**_kw: pytest.fail('boot replay must not contact custody'))
    assert pre.boot_restore(lab['state'])['boot_id']==BOOT
    current.clear()
    with pytest.raises(ValueError):
        pre.boot_restore(lab['state'])
    assert len(mutations)==1
    monkeypatch.setattr(pre,'boot_id',lambda:'12345678-1234-1234-1234-123456789abd')
    pre.boot_restore(lab['state']); pre.boot_restore(lab['state'])
    assert len(mutations)==2
    assert current==g.objects(lab['pin'],INVENTORY['gateways'][0]['interfaces'])


@pytest.mark.parametrize('change',['tamper','flowtable','namespace','wrong-machine'])
def test_boot_refuses_conflicting_state(lab,monkeypatch,change):
    current,mutations=gateway(lab,monkeypatch); pre.gateway(lab['state'],lab['args']['confirm'])
    monkeypatch.setattr(pre,'boot_id',lambda:'12345678-1234-1234-1234-123456789abd')
    if change=='tamper':
        put(lab['state']/d.INCOMING,b'wrong')
    elif change=='flowtable':
        current.append({'flowtable':{'name':'unexpected'}})
    elif change=='namespace':
        monkeypatch.setattr(pre,'same_namespace_as_pid1',lambda: False)
    elif change=='wrong-machine':
        monkeypatch.setattr(l,'machine_id',lambda:'4'*32)
    with pytest.raises(ValueError):
        pre.boot_restore(lab['state'])
    assert len(mutations)==1


def test_uncertain_commit_keeps_exact_bundle_and_reconciles_read_only(lab,monkeypatch):
    rows,_,_=all_receipts(lab,monkeypatch); approved=bundle(lab,rows)
    lab['model'].mode='lost_reply'
    with pytest.raises(OSError):
        pub.publish(**lab['args'],confirm_precommit=approved)
    assert json.loads((lab['state']/pub.PENDING).read_text())['precommit_sha256']==approved
    raw=(lab['state']/pre.BUNDLE).read_bytes(); put(lab['state']/pre.BUNDLE,b'changed')
    with pytest.raises(ValueError):
        pub.reconcile_committed(**lab['args'])
    put(lab['state']/pre.BUNDLE,raw)
    result=pub.reconcile_committed(**lab['args'])
    assert result['precommit_sha256']==approved and lab['model'].commits==1


def test_required_profile_refuses_opaque_legacy_downgrade(lab):
    raw=b'opaque evidence'; put(lab['state']/d.SOURCE,raw)
    successor=lab['successor']|{'writer_exclusion_sha256':d.sha(raw)}
    put(lab['state']/'successor.json',successor)
    put(lab['state']/pre.REQUIRED,dict(schema=1,required=True))
    with pytest.raises((ValueError,OSError)):
        pub.publish(**(lab['args']|{'confirm':c.digest(successor)}))
    assert lab['model'].commits==0 and not (lab['state']/pub.PENDING).exists()


def test_publisher_checks_prior_audit_after_collecting_receipts(lab,monkeypatch):
    rows,_,_=all_receipts(lab,monkeypatch); approved=bundle(lab,rows)
    original=lab['model'].request
    def wrong(payload):
        status,value=original(payload)
        if payload.get('key')==pub.b64(pub.audit_key(8).encode()):
            value['kvs'][0]['version']='2'
        return status,value
    lab['model'].request=wrong
    with pytest.raises(ValueError):
        pub.publish(**lab['args'],confirm_precommit=approved)
    assert not (lab['state']/pub.PENDING).exists()
    assert lab['model'].commits==0


def complete(lab,monkeypatch):
    rows,current,mutations=all_receipts(lab,monkeypatch)
    approved=bundle(lab,rows)
    pub.publish(**lab['args'],confirm_precommit=approved)
    put(lab['state']/ocf.CONFIG,lab['cfg']|{k:lab['successor'][k] for k in ('owner','database_identity','storage_identity','recovery_plan_sha256')})
    post_gateway=pre.post_observe(lab['state'],lab['pin'],'gateways')
    result=[]
    for policy,identity in ((lab['policy'],'1'*32),(lab['root']/'policy2','2'*32)):
        monkeypatch.setattr(l,'POLICY',policy); monkeypatch.setattr(l,'machine_id',lambda identity=identity:identity)
        d.install(lab['state'],lab['pin'])
        result.append(pre.post_observe(lab['state'],lab['pin'],'endpoints'))
    result.append(post_gateway)
    return result,current,mutations


def post_bundle(lab,rows):
    raw=pub.canonical(dict(schema=1,receipts=rows));put(lab['state']/pre.POST_BUNDLE,raw)
    return d.sha(raw)


def test_postcommit_review_never_grants_authority(lab,monkeypatch):
    rows,_,mutations=complete(lab,monkeypatch)
    approved=post_bundle(lab,rows)
    n=len(lab['model'].calls)
    result=pre.admission_review(lab['state'],approved)
    assert result['state']=='retirement_prerequisites_observed' and all(result[k] is False for k in pre.FLAGS)
    assert all(x[0]=='/v3/kv/range' for x in lab['model'].calls[n:])
    assert len(mutations)==1 and lab['model'].commits==1


@pytest.mark.parametrize('change',['old-receipt','missing','stale','wrong-commit','wrong-bundle','changed-precommit'])
def test_postcommit_review_refuses_bad_evidence(lab,monkeypatch,change):
    rows,_,_=complete(lab,monkeypatch)
    if change=='old-receipt':
        rows[0]=json.loads((lab['state']/pre.BUNDLE).read_bytes())['receipts'][0]
    elif change=='missing':
        rows.pop()
    elif change=='stale':
        rows[0]['observed_ns']-=pre.MAX_AGE_NS+1
    elif change=='wrong-commit':
        rows[0]['committed_checkpoint']['epoch']=8
    elif change=='changed-precommit':
        put(lab['state']/pre.BUNDLE,b'changed')
    approved=post_bundle(lab,rows)
    if change=='wrong-bundle':
        approved='0'*64
    with pytest.raises((ValueError,OSError)):
        pre.admission_review(lab['state'],approved)
    assert lab['model'].commits==1


def test_postcommit_readback_requires_current_deny_not_receipt(lab,monkeypatch):
    _,current,mutations=complete(lab,monkeypatch)
    monkeypatch.setattr(l,'machine_id',lambda:'3'*32)
    current.clear()
    with pytest.raises(ValueError):
        pre.post_observe(lab['state'],lab['pin'],'gateways')
    assert len(mutations)==1
    monkeypatch.setattr(l,'machine_id',lambda:'2'*32)
    (lab['root']/'policy2'/l.marker(None)).unlink()
    with pytest.raises(OSError):
        pre.post_observe(lab['state'],lab['pin'],'endpoints')


def test_required_profile_requires_bmc_before_commit(lab,monkeypatch):
    put(lab['state']/pre.REQUIRED,dict(schema=1,required=True))
    rows,_,_=all_receipts(lab,monkeypatch); approved=bundle(lab,rows)
    with pytest.raises(ValueError):
        pub.publish(**lab['args'],confirm_precommit=approved)
    assert not (lab['state']/pub.PENDING).exists() and lab['model'].commits==0


def test_required_profile_integrates_existing_bmc_observer(lab,monkeypatch):
    from netconfig import r8_fence_observation as fence
    from test_site04_r8_fence_cluster_plan import plan_for, NEXT_BOOT, SECRET
    state=lab['state']; put(state/pre.REQUIRED,dict(schema=1,required=True))
    (state/'fencing-evidence.bin').unlink()
    successor=lab['successor']; successor['boot_id']=NEXT_BOOT
    plan=plan_for(successor); raw=pub.canonical(plan)
    put(state/fence.PLAN,raw); put(state/fence.PASSWORD,SECRET)
    put(state/fence.CONNECTION,{k:lab['cfg'][k] for k in ('host','port','pin','ca','cert','key')})
    monkeypatch.setattr(fence,'local_identity',lambda _:None)
    samples=[]
    def off(_p,secret):
        assert secret==SECRET; samples.append('off'); return 'off'
    monkeypatch.setattr(fence,'sample_power',off)
    fence.observe(str(state),d.sha(raw))
    assert samples==['off','off']
    successor['fencing_evidence_sha256']=d.sha((state/'fencing-evidence.bin').read_bytes())
    put(state/'successor.json',successor);lab['args']['confirm']=c.digest(successor)
    rows,_,_=all_receipts(lab,monkeypatch); approved=bundle(lab,rows)
    result=pub.publish(**lab['args'],confirm_precommit=approved)
    assert result['precommit_sha256']==approved and result['fencing_verified'] is False
    assert lab['model'].commits==1


def test_actual_mtls_precommit_and_publication(lab,monkeypatch,tls_fixture):
    import shutil
    from netconfig.trusted_https import post
    from test_site04_approved_nxapi import Server
    src,pin=tls_fixture
    for key,name in (('ca','ca.pem'),('cert','client.pem'),('key','client.key')):
        shutil.copyfile(src/name,lab['root']/key);(lab['root']/key).chmod(0o600)
    monkeypatch.setattr(pub,'post',post)
    with Server(tls_fixture,lab['model'].request,mtls=True) as server:
        cfg=lab['cfg']|{'port':server.port,'pin':pin}
        put(lab['state']/ocf.CONFIG,cfg); lab['args'].update({k:cfg[k] for k in ('host','port','pin','ca','cert','key')})
        rows,_,_=all_receipts(lab,monkeypatch);approved=bundle(lab,rows)
        result=pub.publish(**lab['args'],confirm_precommit=approved)
        assert result['precommit_sha256']==approved
        assert sum(call[0]=='/v3/kv/txn' for call in server.calls)==1
        assert all(call[3] for call in server.calls)


def test_power_execution_profile_requires_import(lab):
    put(lab['state']/pre.REQUIRED,dict(schema=2,required=True))
    with pytest.raises((ValueError,OSError)):
        pub.publish(**lab['args'])
    assert not (lab['state']/pub.PENDING).exists() and lab['model'].commits==0


def test_power_execution_profile_end_to_end(lab,monkeypatch):
    import time
    from netconfig import r8_fence_observation as fence, r8_cluster_fence as cf
    from test_site04_r8_fence_cluster_plan import plan_for, NEXT_BOOT, SECRET
    state=lab['state']; put(state/pre.REQUIRED,dict(schema=2,required=True))
    (state/'fencing-evidence.bin').unlink()
    successor=lab['successor']; successor['boot_id']=NEXT_BOOT
    plan=plan_for(successor); raw=pub.canonical(plan); pin=d.sha(raw)
    put(state/fence.PLAN,raw); put(state/fence.PASSWORD,SECRET)
    put(state/fence.CONNECTION,{k:lab['cfg'][k] for k in ('host','port','pin','ca','cert','key')})
    monkeypatch.setattr(fence,'local_identity',lambda _:None)
    fp={'schema':1,'observation_plan_sha256':pin,'cluster_plan_sha256':'a'*64,'configuration_sha256':'b'*64}
    now=time.time_ns()
    execution={'schema':1,'plan':fp,'plan_sha256':d.sha(pub.canonical(fp)),
               'observation_plan_sha256':pin,'state':'cluster_power_off_observed',
               'intent_ns':now,'observed_ns':now,**cf.FLAGS}
    put(state/cf.IMPORTED,execution)
    samples=[]
    def off(_p,secret):
        assert secret==SECRET; samples.append('off'); return 'off'
    monkeypatch.setattr(fence,'sample_power',off)
    fence.observe(str(state),pin,confirm_execution=d.sha(pub.canonical(execution)))
    successor['fencing_evidence_sha256']=d.sha((state/'fencing-evidence.bin').read_bytes())
    put(state/'successor.json',successor);lab['args']['confirm']=c.digest(successor)
    rows,_,_=complete(lab,monkeypatch); approved=post_bundle(lab,rows)
    assert samples==['off','off']
    result=pre.admission_review(state,approved)
    assert samples==['off']*4 and result['retired_owner_power']['state']=='bmc_reported_off_twice'
    assert all(result[k] is False for k in pre.FLAGS)
    monkeypatch.setattr(fence,'sample_power',lambda *a:'on')
    with pytest.raises(ValueError):
        pre.admission_review(state,approved)
    monkeypatch.setattr(fence,'sample_power',off)
    (state/cf.IMPORTED).unlink()
    with pytest.raises((OSError,ValueError)):
        pre.admission_review(state,approved)
    assert lab['model'].commits==1
