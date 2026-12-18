"""Real protected files and custody protocol, firewall command doubles only."""
import copy
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import pytest
from netconfig import r8_collector_retirement as local, r8_retirement_distribution as d
from netconfig import r8_gateway_retirement as g, r8_publish as pub, r8_custody as custody
from netconfig import r8_ocf as ocf
from test_site04_r8_custody import HIGH, REC
from test_site04_r8_publication import SimulatedEtcd, arguments
from test_site04_approved_nxapi import tls_fixture, Server
from test_site_collectors import setup as setup_site
from test_web_ux import console

INVENTORY = dict(schema=1,authority_id=REC['authority_id'],epoch=9,
                 endpoints=[{'machine_id':'1'*32,'sites':['branch']},{'machine_id':'2'*32,'sites':[None]}],
                 gateways=[{'machine_id':'3'*32,'interfaces':['retired0','retired1']}])


def put(path,value,mode=0o600):
    path.write_bytes(value if isinstance(value,bytes) else pub.canonical(value)); path.chmod(mode)


def admit(site):
    with local.admission(site):
        return True


@pytest.fixture
def lab(monkeypatch):
    if os.geteuid()!=0:
        pytest.skip('Root-owned protected scratch required')
    with tempfile.TemporaryDirectory(prefix='nc-distribution-',dir='/var/lib') as tmp:
        root=Path(tmp);root.chmod(0o755)
        state=root/'state';state.mkdir();state.chmod(0o700)
        policy=root/'policy';policy.mkdir();policy.chmod(0o755)
        raw=pub.canonical(INVENTORY);pin=d.sha(raw)
        successor=REC|{'epoch':9,'previous_epoch':8,'owner':'node-b'}
        for name,field in pub.EVIDENCE.items():
            evidence=raw if name==d.SOURCE else ('test '+name).encode()
            put(state/name,evidence);successor[field]=d.sha(evidence)
        put(state/pub.CHECKPOINT,HIGH);put(state/'successor.json',successor)
        model=SimulatedEtcd(state);monkeypatch.setattr(pub,'post',model.post)
        original_request=model.request
        def request(payload):
            if payload.get('key')==pub.b64(pub.audit_key(8).encode()):
                return 200,dict(header=dict(model.reply['header']),count='1',kvs=[dict(key=payload['key'],value=pub.b64(pub.canonical(REC)),create_revision='50',mod_revision='50',version='1')])
            return original_request(payload)
        model.request=request
        args=arguments((state,successor,None))
        # Model a historically committed inventory without exercising precommit
        # actions in this postcommit-specific fixture. Dedicated precommit tests
        # below the new module exercise the actual gate and actions end to end.
        from netconfig import r8_precommit as pre
        rows=[pre.receipt(pre.common(INVENTORY,custody.checkpoint(HIGH),successor,group,row['machine_id']),REC['boot_id'])
              for group in ('endpoints','gateways') for row in INVENTORY[group]]
        bundle=pub.canonical(dict(schema=1,receipts=rows));put(state/pre.BUNDLE,bundle)
        result=pub.publish(**args,confirm_precommit=d.sha(bundle))
        for k in ('ca','cert','key'):
            put(root/k,b'fixture')
        cfg={k:args[k] for k in ('host','port','pin')}|{k:str(root/k) for k in ('ca','cert','key')}|{k:successor[k] for k in ('owner','database_identity','storage_identity','recovery_plan_sha256')}
        put(state/ocf.CONFIG,cfg);put(state/d.INCOMING,raw)
        put(policy/'enrolled',local.DISTRIBUTED_PREFIX+pin.encode()+b'\n',0o644)
        monkeypatch.setattr(local,'POLICY',policy);monkeypatch.setattr(local,'machine_id',lambda:'1'*32)
        yield dict(root=root,state=state,policy=policy,raw=raw,pin=pin,model=model,high=result['committed_checkpoint'],cfg=cfg,successor=successor)


def install(lab):
    return d.install(lab['state'],lab['pin'])


def test_two_endpoints_and_no_new_authority(lab,monkeypatch):
    assert d.export(lab['state'],lab['pin'])==lab['raw']
    for site in ('branch','unrelated'):
        with pytest.raises(PermissionError):
            admit(site)
    result=install(lab)
    assert all(result[k] is False for k in d.FALSE_AUTHORITY)
    assert result==install(lab)
    assert (lab['policy']/d.INSTALLED).read_bytes()==lab['raw']
    assert (lab['policy']/local.marker('branch')).exists()
    with pytest.raises(PermissionError):
        admit('branch')
    assert admit('unrelated')
    second=lab['root']/'policy2';second.mkdir();second.chmod(0o755)
    put(second/'enrolled',local.DISTRIBUTED_PREFIX+lab['pin'].encode()+b'\n',0o644)
    monkeypatch.setattr(local,'POLICY',second);monkeypatch.setattr(local,'machine_id',lambda:'2'*32)
    assert install(lab)['sites']==[None]
    for site in ('branch','unrelated','new'):
        with pytest.raises(PermissionError):
            admit(site)
    assert lab['model'].commits==1
    assert sum(c[0]=='/v3/kv/txn' for c in lab['model'].calls)==1


@pytest.mark.parametrize('change',['wrong-pin','wrong-machine','legacy','stale','audit','unbound','pending','unsafe-input','wrong-owner'])
def test_import_refusal_before_local_mutation(lab,monkeypatch,change):
    if change=='wrong-pin':
        lab['pin']='a'*64
    elif change=='wrong-machine':
        monkeypatch.setattr(local,'machine_id',lambda:'4'*32)
    elif change=='legacy':
        put(lab['policy']/'enrolled',local.ENROLLMENT,0o644)
    elif change=='stale':
        lab['model'].reply['kvs'][0]['value']=pub.b64(pub.canonical(REC))
    elif change=='audit':
        lab['model'].audit['kvs'][0]['version']='2'
    elif change=='unbound':
        m=copy.deepcopy(INVENTORY);m['endpoints'][0]['sites']=['another'];raw=pub.canonical(m);lab['pin']=d.sha(raw);put(lab['state']/d.INCOMING,raw)
    elif change=='pending':
        put(lab['state']/pub.PENDING,b'partial')
    elif change=='unsafe-input':
        (lab['state']/d.INCOMING).chmod(0o644)
    elif change=='wrong-owner':
        put(lab['state']/ocf.CONFIG,lab['cfg']|{'owner':'wrong'})
    with pytest.raises((ValueError,OSError)):
        install(lab)
    assert sorted(p.name for p in lab['policy'].iterdir())==['enrolled']


@pytest.mark.parametrize('change',['duplicate-id','duplicate-site','mixed-global','empty','injection','lo','boolean','extra','order','duplicate-interface','noncanonical'])
def test_inventory_validation(change):
    m=copy.deepcopy(INVENTORY)
    if change=='duplicate-id':
        m['gateways'][0]['machine_id']='1'*32
    elif change=='duplicate-site':
        m['endpoints'][0]['sites']=['branch','branch']
    elif change=='mixed-global':
        m['endpoints'][0]['sites']=[None,'branch']
    elif change=='empty':
        m['gateways']=[]
    elif change=='injection':
        m['gateways'][0]['interfaces']=['eth0;flush']
    elif change=='lo':
        m['gateways'][0]['interfaces']=['lo']
    elif change=='boolean':
        m['epoch']=True
    elif change=='extra':
        m['writer_admission']=True
    elif change=='order':
        m['endpoints'].reverse()
    elif change=='duplicate-interface':
        m['gateways'][0]['interfaces']=['eth0','eth0']
    raw=pub.canonical(m)+(b'\n' if change=='noncanonical' else b'')
    with pytest.raises(ValueError):
        d.manifest(raw,d.sha(raw))


@pytest.mark.parametrize('kind',['missing','partial','wrong-mode','symlink','wrong-machine'])
def test_runtime_distribution_damage_holds_all(lab,monkeypatch,kind):
    install(lab);path=lab['policy']/d.INSTALLED
    if kind=='missing':
        path.unlink()
    elif kind=='partial':
        path.write_bytes(b'partial')
    elif kind=='wrong-mode':
        path.chmod(0o666)
    elif kind=='symlink':
        path.unlink();path.symlink_to(lab['state']/d.INCOMING)
    elif kind=='wrong-machine':
        monkeypatch.setattr(local,'machine_id',lambda:'4'*32)
    for site in ('branch','other'):
        with pytest.raises(PermissionError):
            admit(site)


def test_import_busy_and_interrupted(lab,monkeypatch):
    with local.policy():
        with pytest.raises(PermissionError):
            install(lab)
    original=d.publish_manifest
    monkeypatch.setattr(d,'publish_manifest',lambda *_: (_ for _ in ()).throw(OSError('interrupted before manifest')))
    with pytest.raises(OSError):
        install(lab)
    assert (lab['policy']/local.marker('branch')).exists()
    with pytest.raises(PermissionError):
        admit('other')
    monkeypatch.setattr(d,'publish_manifest',original)
    install(lab);assert admit('other')


def test_old_marker_never_replaced(lab):
    old=dict(schema=1,site='branch',machine_id='1'*32,epoch=8,custody_sha256='a'*64)
    path=lab['policy']/local.marker('branch');put(path,old)
    install(lab);assert path.read_bytes()==pub.canonical(old)
    with pytest.raises(PermissionError):
        admit('branch')


def test_real_http_distribution(console,lab):
    # Provision legacy test site before v2 enrollment, then activate new policy.
    enroll=lab['policy']/'enrolled';put(enroll,local.ENROLLMENT,0o644)
    service,cfg=setup_site(console)
    path='/api/v1/site-collector/assignment?site=branch&instance='+cfg['instance']
    headers={'Authorization':'Bearer '+cfg['token']}
    assert console.request('GET',path,headers=headers)[0]==200
    put(enroll,local.DISTRIBUTED_PREFIX+lab['pin'].encode()+b'\n',0o644)
    assert console.request('GET',path,headers=headers)[0]==403
    install(lab)
    assert console.request('GET',path,headers=headers)[0]==403
    assert console.request('POST',path.replace('/assignment?','/results?'),form={'generation':cfg['generation'],'samples':'[]'},headers=headers)[0]==403


def test_real_mtls_distribution(lab,monkeypatch,tls_fixture):
    from netconfig.trusted_https import post
    monkeypatch.setattr(pub,'post',post)
    source,pin=tls_fixture
    for key,name in [('ca','ca.pem'),('cert','client.pem'),('key','client.key')]:
        shutil.copyfile(source/name,lab['root']/key);(lab['root']/key).chmod(0o600)
    with Server(tls_fixture,lab['model'].request,mtls=True) as server:
        put(lab['state']/ocf.CONFIG,lab['cfg']|{'port':server.port,'pin':pin})
        assert d.export(lab['state'],lab['pin'])==lab['raw']
        install(lab)
        assert len(server.calls)==12
        assert all(c[0]=='/v3/kv/range' and c[3] for c in server.calls)


@pytest.fixture
def gateway(lab,monkeypatch):
    monkeypatch.setattr(local,'machine_id',lambda:'3'*32)
    monkeypatch.setattr(g,'local_interfaces',lambda interfaces:[10,11])
    current=[];calls=[]
    def nft(*args,data=None):
        calls.append((args,data))
        if args==('list','ruleset'):
            return pub.canonical({'nftables':[{'metainfo':{'json_schema_version':1}}]+current})
        assert args==('-f','-')
        assert (lab['state']/('gateway-intent-'+lab['pin']+'.json')).is_file()
        payload=json.loads(data)['nftables']
        assert all(set(x) in ({'create'},{'add'}) for x in payload)
        current.extend(copy.deepcopy(next(iter(x.values()))) for x in payload)
        return b''
    monkeypatch.setattr(g,'nft',nft)
    return lab,current,calls,nft


def test_gateway_denies_both_directions_without_unrelated_changes(gateway):
    lab,current,calls,_=gateway
    other={'table':{'family':'inet','name':'existing'}};current.append(other)
    result=g.isolate(lab['state'],lab['pin'])
    assert result['state']=='gateway_deny_observed' and all(result[k] is False for k in d.FALSE_AUTHORITY)
    assert current[0]==other
    rules=[x['rule'] for x in current if 'rule' in x]
    assert len(rules)==8
    assert {r['chain'] for r in rules}=={'input','output','forward'}
    assert all(r['expr'][-1]=={'drop':None} for r in rules)
    assert g.isolate(lab['state'],lab['pin'],reconcile=True)==result
    with pytest.raises(ValueError):
        g.isolate(lab['state'],lab['pin'])
    assert sum(a==('-f','-') for a,_ in calls)==1


@pytest.mark.parametrize('change',['flowtable','existing','wrong-machine','bad-custody'])
def test_gateway_preflight_refuses(gateway,monkeypatch,change):
    lab,current,calls,_=gateway
    if change=='flowtable':
        current.append({'flowtable':{'family':'inet','table':'other','name':'fast'}})
    elif change=='existing':
        current.extend(g.objects(lab['pin'],['retired0','retired1']))
    elif change=='wrong-machine':
        monkeypatch.setattr(local,'machine_id',lambda:'1'*32)
    elif change=='bad-custody':
        lab['model'].audit['kvs'][0]['version']='2'
    with pytest.raises(ValueError):
        g.isolate(lab['state'],lab['pin'])
    assert not any(a==('-f','-') for a,_ in calls)
    assert not list(lab['state'].glob('gateway-intent-*'))


def test_lost_gateway_reply_reconcile_only(gateway,monkeypatch):
    lab,current,calls,nft=gateway
    def lost(*args,data=None):
        result=nft(*args,data=data)
        if args==('-f','-'):
            raise subprocess.TimeoutExpired('nft',10)
        return result
    monkeypatch.setattr(g,'nft',lost)
    with pytest.raises(subprocess.TimeoutExpired):
        g.isolate(lab['state'],lab['pin'])
    assert not list(lab['state'].glob('gateway-receipt-*'))
    with pytest.raises(ValueError):
        g.isolate(lab['state'],lab['pin'])
    assert g.isolate(lab['state'],lab['pin'],reconcile=True)['state']=='gateway_deny_observed'
    assert sum(a==('-f','-') for a,_ in calls)==1


@pytest.mark.parametrize('change',['missing-rule','accept','priority','unexpected-chain','changed-interface','lost-table'])
def test_gateway_drift_not_accepted(gateway,monkeypatch,change):
    lab,current,calls,_=gateway
    g.isolate(lab['state'],lab['pin'])
    if change=='missing-rule':
        current.pop()
    elif change=='accept':
        current[-1]['rule']['expr'][-1]={'accept':None}
    elif change=='priority':
        current[1]['chain']['prio']=100
    elif change=='unexpected-chain':
        current.append({'chain':{'family':'inet','table':g.table_name(lab['pin']),'name':'unexpected'}})
    elif change=='changed-interface':
        monkeypatch.setattr(g,'local_interfaces',lambda _:[10,12])
    elif change=='lost-table':
        current.clear()
    with pytest.raises(ValueError):
        g.isolate(lab['state'],lab['pin'],reconcile=True)
    assert sum(a==('-f','-') for a,_ in calls)==1


def test_custody_change_after_markers_keeps_unpublished_hold(lab,monkeypatch):
    original=local.persist_marker
    def persist(fd,p):
        original(fd,p)
        lab['model'].reply['kvs'][0]['value']=pub.b64(pub.canonical(REC))
    monkeypatch.setattr(local,'persist_marker',persist)
    with pytest.raises(ValueError):
        install(lab)
    assert (lab['policy']/local.marker('branch')).exists()
    assert not (lab['policy']/d.INSTALLED).exists()
    with pytest.raises(PermissionError):
        admit('other')


def test_distributed_guard_still_denies_if_individual_marker_missing(lab):
    install(lab);(lab['policy']/local.marker('branch')).unlink()
    with pytest.raises(PermissionError):
        admit('branch')
    assert admit('other')


def test_nonroot_distributed_reader(lab):
    install(lab)
    code=('from pathlib import Path; from netconfig import r8_collector_retirement as r; '
          'import sys; r.POLICY=Path(sys.argv[1]); r.machine_id=lambda:"1"*32; '
          'exec("with r.admission(sys.argv[2]):\\n pass")')
    for site,allowed in [('branch',False),('other',True)]:
        result=subprocess.run([sys.executable,'-B','-c',code,str(lab['policy']),site],user=65534,group=65534,extra_groups=[],capture_output=True,timeout=10)
        assert (result.returncode==0)==allowed,result.stderr


def test_gateway_custody_change_after_apply(gateway,monkeypatch):
    lab,current,calls,nft=gateway
    def drift(*args,data=None):
        result=nft(*args,data=data)
        if args==('-f','-'):
            lab['model'].reply['kvs'][0]['value']=pub.b64(pub.canonical(REC))
        return result
    monkeypatch.setattr(g,'nft',drift)
    with pytest.raises(ValueError):
        g.isolate(lab['state'],lab['pin'])
    assert current and list(lab['state'].glob('gateway-intent-*')) and not list(lab['state'].glob('gateway-receipt-*'))
    with pytest.raises(ValueError):
        g.isolate(lab['state'],lab['pin'],reconcile=True)
    assert sum(a==('-f','-') for a,_ in calls)==1


def test_gateway_fixed_command_and_no_shell(monkeypatch):
    calls=[]
    def run(args,**kwargs):
        calls.append((args,kwargs));return subprocess.CompletedProcess(args,0,b'{}',b'')
    monkeypatch.setattr(g.subprocess,'run',run)
    data=g.batch('a'*64,['retired0']);g.nft('-f','-',data=data)
    assert calls[0][0]==['/usr/sbin/nft','-j','-f','-']
    assert calls[0][1]['input']==data and calls[0][1]['timeout']==10
    assert 'shell' not in calls[0][1] and calls[0][1]['env']=={'PATH':'/usr/sbin:/usr/bin','LANG':'C','LC_ALL':'C'}
