"""Independent BMC evidence + stopped CIB fragment, no live platform actions.

Native IPMI is a command double; the secret descriptor is a real sealed Linux
memfd. Local files, mTLS and publisher integration exercise the actual paths.
"""
import copy
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

import pytest
from netconfig import r8_fence_observation as fence, r8_cluster_plan as cluster
from netconfig import r8_publish as pub, r8_custody as custody, r8_transfer as tr
from netconfig.manager import Manager
from test_site04_r8_custody import HIGH, REC, response
from test_site04_r8_publication import provision, SimulatedEtcd, arguments
from test_site04_approved_nxapi import tls_fixture, Server
from test_site04_r8_quarantine import VG, LV

SECRET=b'syntheticSecret17\n'
CUSTODIAN_BOOT='aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee'
NEXT_BOOT='bbbbbbbb-cccc-dddd-eeee-ffffffffffff'
CLUSTER_PLAN={'schema':1,'vg_name':'ha_vg','lv_name':'ha_lv','vg_uuid':VG,'lv_uuid':LV,
              'mountpoint':'/srv/netconfig-ha','postgres_unit':'postgresql-17.service',
              'state_dir':'/var/lib/netconfig-custody','runtime_dir':'/run/netconfig-custody'}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def plan_for(successor):
    return {'schema':1,'checkpoint':custody.checkpoint(HIGH),'retired_owner':REC['owner'],
            'retired_boot_id':REC['boot_id'],'authority_id':REC['authority_id'],
            'custodian_node':'independent-custodian','custodian_boot_id':CUSTODIAN_BOOT,
            'bmc_ipv4':'192.0.2.19','bmc_user':'readonly',
            'target':{k:successor[k] for k in fence.TARGET_FIELDS}}


@pytest.fixture
def prepared(provision,monkeypatch):
    state,successor,write=provision
    (state/'fencing-evidence.bin').unlink()
    successor['boot_id']=NEXT_BOOT
    write('successor.json',successor)
    p=plan_for(successor); raw=pub.canonical(p); write(fence.PLAN,raw)
    write(fence.PASSWORD,SECRET)
    args=arguments(provision)
    config={k:args[k] for k in ('host','port','pin','ca','cert','key')}
    config.update({k:'/fixture/'+k for k in ('ca','cert','key')})
    write(fence.CONNECTION,config)
    monkeypatch.setattr(fence.ocf,'check_tls_files',lambda c:None)
    monkeypatch.setattr(fence,'local_identity',lambda p:None)
    model=SimulatedEtcd(state)
    monkeypatch.setattr(pub,'post',model.post)
    calls=[]
    def sample(p,password):
        calls.append((p,password)); assert password==SECRET
        return 'off'
    monkeypatch.setattr(fence,'sample_power',sample)
    return dict(state=state,successor=successor,write=write,plan=p,confirm=digest(raw),args=args,model=model,calls=calls)


def observe(d):
    return fence.observe(str(d['state']),d['confirm'])


def bind(d):
    d['successor']['fencing_evidence_sha256']=digest((d['state']/'fencing-evidence.bin').read_bytes())
    d['write']('successor.json',d['successor'])
    return d['args']|{'confirm':custody.digest(d['successor']),'require_bmc_observation':True}


def test_observation_bound_to_real_publisher(prepared):
    d=prepared; result=observe(d)
    raw=(d['state']/'fencing-evidence.bin').read_bytes()
    assert raw==pub.canonical(result) and len(d['calls'])==2
    assert result['state']=='bmc_reported_off_twice' and all(result[k] is False for k in fence.FLAGS)
    assert SECRET not in raw and (d['state']/'fencing-evidence.bin').stat().st_mode&0o777==0o600
    assert d['model'].commits==0 and len(d['model'].calls)==3
    with pytest.raises(ValueError):
        observe(d)
    out=pub.publish(**bind(d))
    assert out['state']=='custody_published' and out['successor']==d['successor']
    assert all(out[k] is False for k in tr.FALSE_AUTHORITY) and d['model'].commits==1


@pytest.mark.parametrize('change',[{'schema':True},{'retired_owner':'--bad'},{'custodian_node':'node-a'},
    {'custodian_boot_id':REC['boot_id']},{'authority_id':'bad space'},{'bmc_user':'--password'},
    {'bmc_ipv4':'127.0.0.1'},{'bmc_ipv4':'224.0.0.1'},{'bmc_ipv4':'169.254.1.1'},
    {'bmc_ipv4':'0.0.0.0'},{'bmc_ipv4':'255.255.255.255'},{'bmc_ipv4':'localhost'},
    {'bmc_ipv4':'2001:db8::1'},{'bmc_ipv4':'192.000.2.19'},{'extra':True}])
def test_invalid_observation_plan(change):
    p=plan_for(REC|{'owner':'node-b','boot_id':NEXT_BOOT})|change
    raw=pub.canonical(p)
    with pytest.raises(ValueError):
        fence.plan(raw,digest(raw))


@pytest.mark.parametrize('change',['wrong_digest','wrong_checkpoint','wrong_owner','wrong_boot','bad_secret','public_secret','symlink_secret','pending','changed_plan_input','existing_evidence','on','changed_epoch','decreasing_revision','changed_local_identity'])
def test_observation_refusal(prepared,monkeypatch,change):
    d=prepared; state=d['state']; p=d['plan']
    if change=='wrong_digest':
        d['confirm']='0'*64
    elif change=='wrong_checkpoint':
        d['write'](pub.CHECKPOINT,custody.checkpoint(HIGH)|{'record_sha256':'0'*64})
    elif change in {'wrong_owner','wrong_boot'}:
        key,val=('retired_owner','other') if change=='wrong_owner' else ('retired_boot_id','cccccccc-cccc-cccc-cccc-cccccccccccc')
        raw=pub.canonical(p|{key:val}); d['write'](fence.PLAN,raw);d['confirm']=digest(raw)
    elif change=='bad_secret':
        d['write'](fence.PASSWORD,b'bad\nsecret')
    elif change=='public_secret':
        (state/fence.PASSWORD).chmod(0o644)
    elif change=='symlink_secret':
        (state/fence.PASSWORD).unlink();(state/fence.PASSWORD).symlink_to(state/'recovery-plan.bin')
    elif change=='pending':
        d['write'](pub.PENDING,b'pending')
    elif change=='changed_plan_input':
        d['write']('writer-exclusion.bin',b'different')
    elif change=='existing_evidence':
        d['write']('fencing-evidence.bin',b'keep')
    elif change=='on':
        monkeypatch.setattr(fence,'sample_power',lambda *a:'on')
    elif change in {'changed_epoch','decreasing_revision'}:
        def sample(*a):
            if change=='changed_epoch':
                d['model'].reply['kvs'][0]['value']=pub.b64(pub.canonical(REC|{'owner':'other'}))
            else:
                d['model'].reply['header']['revision']='54'
            return 'off'
        monkeypatch.setattr(fence,'sample_power',sample)
    elif change=='changed_local_identity':
        calls=[]
        def identity(p):
            calls.append(p)
            if len(calls)>1:
                raise ValueError('changed')
        monkeypatch.setattr(fence,'local_identity',identity)
    before=(state/'fencing-evidence.bin').read_bytes() if (state/'fencing-evidence.bin').exists() else None
    with pytest.raises((OSError,ValueError)):
        observe(d)
    assert d['model'].commits==0
    assert ((state/'fencing-evidence.bin').read_bytes() if (state/'fencing-evidence.bin').exists() else None)==before


@pytest.mark.parametrize('change',['wrong_target','wrong_retired','stale','future','clock_backwards','forged_authority','opaque','bad_digest','bool_time','overlong_duration','wrong_cluster','wrong_plan_hash','invalid_sample'])
def test_typed_publication_refusal(prepared,change):
    d=prepared; value=observe(d)
    if change=='wrong_target':
        d['successor']['owner']='other'
    elif change=='wrong_retired':
        value['plan']['retired_owner']='other'
    elif change=='stale':
        for s in value['observations']:
            s['utc_ns']-=301*10**9
    elif change=='future':
        value['observations'][1]['utc_ns']+=60*10**9
    elif change=='clock_backwards':
        value['observations'][1]['utc_ns']=value['observations'][0]['utc_ns']-1
    elif change=='forged_authority':
        value['fencing_verified']=True
    elif change=='bool_time':
        value['observations'][0]['utc_ns']=True
    elif change=='overlong_duration':
        value['elapsed_ns']=61*10**9
    elif change=='wrong_cluster':
        value['plan']['checkpoint']['cluster_id']=1
    elif change=='wrong_plan_hash':
        value['plan_sha256']='0'*64
    elif change=='invalid_sample':
        value['observations'][1]['power']='on'
    if change in {'wrong_retired','wrong_cluster'}:
        value['plan_sha256']=digest(pub.canonical(value['plan']))
    d['write']('fencing-evidence.bin',b'opaque legacy bytes' if change=='opaque' else value)
    args=bind(d)
    if change=='bad_digest':
        d['write']('fencing-evidence.bin',b'changed')
    with pytest.raises((ValueError,OSError)):
        pub.publish(**args)
    assert d['model'].commits==0 and not (d['state']/pub.PENDING).exists()


@pytest.mark.parametrize('stdout,stderr,rc',[(b'Chassis Power is on\n',b'',0),(b'Chassis Power is off\n',b'warning',0),(b'Chassis Power is off\nextra',b'',0),(b'Chassis Power is off\r\n',b'',0),(b'',b'error',1)])
def test_status_parser_and_errors(monkeypatch,stdout,stderr,rc):
    p=plan_for(REC|{'owner':'node-b','boot_id':NEXT_BOOT})
    def command(args,**kw):
        if rc:
            raise subprocess.CalledProcessError(rc,args,stdout,stderr)
        return subprocess.CompletedProcess(args,rc,stdout,stderr)
    monkeypatch.setattr(fence.subprocess,'run',command)
    with pytest.raises((ValueError,subprocess.CalledProcessError)):
        fence.sample_power(p,SECRET)


def test_fixed_ipmitool_argv_real_sealed_descriptor(monkeypatch):
    p=plan_for(REC|{'owner':'node-b','boot_id':NEXT_BOOT});fds=[]
    def command(args,**kw):
        fd=kw['pass_fds'][0];fds.append(fd)
        assert args==[fence.IPMITOOL,'-I','lanplus','-C','17','-L','USER','-H','192.0.2.19','-p','623','-U','readonly','-f',f'/proc/self/fd/{fd}','-N','2','-R','1','chassis','power','status']
        assert kw['env']=={'PATH':'/usr/bin:/usr/sbin','LANG':'C','LC_ALL':'C'} and kw['timeout']==10 and kw['check']
        assert SECRET.decode().strip() not in ' '.join(args)
        assert os.read(fd,100)==SECRET
        assert fcntl.fcntl(fd,fence.F_GET_SEALS)&fence.F_SEAL_WRITE
        with pytest.raises(OSError):
            os.write(fd,b'change')
        return subprocess.CompletedProcess(args,0,b'Chassis Power is off\n',b'')
    monkeypatch.setattr(fence.subprocess,'run',command)
    assert fence.sample_power(p,SECRET)=='off'
    with pytest.raises(OSError):
        os.fstat(fds[0])


def test_actual_mtls_observation_then_publish(provision,tls_fixture,monkeypatch):
    state,successor,write=provision;successor['boot_id']=NEXT_BOOT
    (state/'fencing-evidence.bin').unlink()
    p=plan_for(successor);raw=pub.canonical(p);write(fence.PLAN,raw);write(fence.PASSWORD,SECRET)
    # Only independent identity and the BMC command are doubled; actual HTTPS.
    monkeypatch.setattr(fence,'local_identity',lambda p:None)
    monkeypatch.setattr(fence,'sample_power',lambda p,s:'off')
    root,pin=tls_fixture; model=SimulatedEtcd(state)
    with Server(tls_fixture,model.request,mtls=True) as server:
        cfg=dict(host='127.0.0.1',port=server.port,pin=pin,ca=str(root/'ca.pem'),cert=str(root/'client.pem'),key=str(root/'client.key'))
        write(fence.CONNECTION,cfg)
        outcome=fence.observe(str(state),digest(raw))
        successor['fencing_evidence_sha256']=digest(pub.canonical(outcome));write('successor.json',successor)
        published=pub.publish(state=str(state),confirm=custody.digest(successor),require_bmc_observation=True,**cfg)
        assert [c[0] for c in server.calls]==['/v3/kv/range']*4+['/v3/kv/txn','/v3/kv/range','/v3/kv/range']
        assert all(c[3] and c[2] is None for c in server.calls)
        assert model.commits==1 and published['fencing_verified'] is False


def test_exact_lost_response_reconcile_preserves_typed_evidence(prepared):
    d=prepared; observe(d); args=bind(d);d['model'].mode='lost_reply'
    with pytest.raises(OSError):
        pub.publish(**args)
    assert d['model'].commits==1
    out=pub.reconcile_committed(**{k:v for k,v in args.items() if k!='require_bmc_observation'})
    assert out['reconciled'] and not out['writer_admission'] and d['model'].commits==1


def test_cluster_fragment_order_and_no_activation():
    raw=pub.canonical(CLUSTER_PLAN);xml=cluster.render(raw,digest(raw));group=ET.fromstring(xml)
    assert xml==cluster.render(raw,digest(raw)) and group.tag=='group'
    prim=group.findall('primitive')
    assert [p.get('type') for p in prim]==['custody-ready','LVM-activate','Filesystem','postgresql-17','netconfig-web']
    assert all(p.find("meta_attributes/nvpair[@name='target-role']").get('value')=='Stopped' for p in [group,*prim])
    assert all(p.find("meta_attributes/nvpair[@name='requires']").get('value')=='fencing' for p in prim)
    assert prim[1].find("instance_attributes/nvpair[@name='vg_access_mode']").get('value')=='system_id'
    assert prim[2].find("instance_attributes/nvpair[@name='device']").get('value')=='/dev/ha_vg/ha_lv'
    assert prim[2].find("instance_attributes/nvpair[@name='fstype']").get('value')=='xfs'
    ids=[el.get('id') for el in group.iter() if el.get('id')];assert len(ids)==len(set(ids))
    assert b'netconfig-backup' not in xml and b'netconfig-site' not in xml and b'Started' not in xml


@pytest.mark.parametrize('change',[{'schema':True},{'vg_name':'-bad'},{'lv_name':'x/y'},{'vg_uuid':'bad'},{'lv_uuid':'bad'},
    {'mountpoint':'/'},{'mountpoint':'/etc'},{'mountpoint':'/srv'},{'mountpoint':'/srv/../etc'},
    {'state_dir':'/var/lib/netconfig/custody'},{'state_dir':'/var/lib/pgsql/custody'},{'state_dir':'/var/lib'},
    {'runtime_dir':'/tmp/nonvolatile'},{'runtime_dir':'/run'},{'postgres_unit':'sshd.service'},{'extra':True}])
def test_cluster_bad_plan(change):
    raw=pub.canonical(CLUSTER_PLAN|change)
    with pytest.raises(ValueError):
        cluster.render(raw,digest(raw))


def test_cluster_cli_no_live_commands(provision):
    state,_,write=provision;raw=pub.canonical(CLUSTER_PLAN);write(cluster.PLAN,raw)
    cmd=[sys.executable,'-m','netconfig.r8_cluster_plan','--state',str(state),'--confirm-plan-sha256',digest(raw)]
    out=subprocess.run(cmd,capture_output=True,check=True)
    assert out.stdout==cluster.render(raw,digest(raw)) and not out.stderr
    bad=subprocess.run(cmd[:-1]+['0'*64],capture_output=True)
    assert bad.returncode==2 and not bad.stdout and b'HOLD' in bad.stderr


def test_external_profile_not_unblocked(tmp_path,monkeypatch):
    monkeypatch.setenv('NETCONFIG_R8_EXTERNAL_PROFILE','1')
    with pytest.raises(RuntimeError,match='not admitted'):
        Manager(str(tmp_path/'blocked'))
    assert not (tmp_path/'blocked').exists()


def test_typed_receipt_checked_even_without_strict_option(prepared):
    d=prepared;value=observe(d)
    value['observations'][0]['utc_ns']-=301*10**9
    d['write']('fencing-evidence.bin',value)
    args=bind(d);args.pop('require_bmc_observation')
    with pytest.raises(ValueError):
        pub.publish(**args)
    assert d['model'].commits==0 and not (d['state']/pub.PENDING).exists()


def test_valid_typed_receipt_automatic_recognition(prepared):
    d=prepared;observe(d);args=bind(d);args.pop('require_bmc_observation')
    assert pub.publish(**args)['state']=='custody_published'
    assert d['model'].commits==1


def test_real_child_inherits_only_fixed_credential_descriptor(tmp_path,monkeypatch):
    # Actual scratch subprocess, not native ipmitool and no socket access.
    executable=tmp_path/'synthetic-ipmitool'
    executable.write_text('#!'+sys.executable+'\n'+'''import fcntl, os, sys
args=sys.argv[1:]
assert args[:13]==['-I','lanplus','-C','17','-L','USER','-H','192.0.2.19','-p','623','-U','readonly','-f']
assert args[14:]==['-N','2','-R','1','chassis','power','status']
fd=int(args[13].split('/')[-1])
assert args[13]=='/proc/self/fd/'+str(fd)
assert fcntl.fcntl(fd,getattr(fcntl,'F_GET_SEALS',1034))&getattr(fcntl,'F_SEAL_WRITE',8)
with open(args[13],'rb') as stream:
    assert stream.read()==b'syntheticSecret17\\n'
assert 'IPMI_PASSWORD' not in os.environ
print('Chassis Power is off')
''')
    executable.chmod(0o700)
    monkeypatch.setattr(fence,'IPMITOOL',str(executable))
    p=plan_for(REC|{'owner':'node-b','boot_id':NEXT_BOOT})
    assert fence.sample_power(p,SECRET)=='off'


def test_observation_receipt_creation_failure_not_publish(prepared,monkeypatch):
    d=prepared
    def failed(*args):
        raise OSError('synthetic fsync failure')
    monkeypatch.setattr(pub,'create',failed)
    with pytest.raises(OSError):
        observe(d)
    assert len(d['calls'])==2 and d['model'].commits==0
