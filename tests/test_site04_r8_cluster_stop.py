"""Real scratch journal and HOLD, synthetic Pacemaker and platform only."""
from pathlib import Path
from contextlib import contextmanager
import xml.etree.ElementTree as ET
import pytest
from netconfig import r8_cluster_stop as s, r8_publish as pub, r8_cluster_plan as cluster
from netconfig import r8_quarantine as q, r8_layout as layout, r8_hold as hold
from test_site04_r8_fence_cluster_plan import CLUSTER_PLAN, CUSTODIAN_BOOT
from test_site04_r8_layout_hold import PLAN as LAYOUT, CRAW
from test_site04_r8_quarantine import PLAN as OWNER, XML, props, lv_report, MOUNT

OWNER = OWNER | {'node':'active-node','boot_id':CUSTODIAN_BOOT,'mountpoint':CLUSTER_PLAN['mountpoint']}
ORAW = pub.canonical(OWNER)
LRAW = pub.canonical(LAYOUT)
HIGH = {'epoch':2,'record_sha256':OWNER['checkpoint_sha256'],'cluster_id':1,'min_revision':10}


def config(role='Started', child='Started'):
    group = ET.fromstring(cluster.render(CRAW,s.digest(CRAW)))
    group.find('meta_attributes/nvpair').set('value',role)
    for p in group.findall('primitive'):
        p.find("meta_attributes/nvpair[@name='target-role']").set('value',child)
    root = ET.Element('configuration'); ET.SubElement(root,'resources').append(group)
    return ET.tostring(root)


PLAN = {'schema':1,'cluster_plan_sha256':s.digest(CRAW),'owner_plan_sha256':s.digest(ORAW),
        'layout_plan_sha256':s.digest(LRAW),'configuration_sha256':s.fingerprint(ET.fromstring(config()))}
RAW = pub.canonical(PLAN)
CONFIRM = s.digest(RAW)


def status(count=5, node='active-node'):
    root = ET.fromstring(XML); tree=root.find('crm_mon')
    n=tree.find('nodes/node');n.set('name','active-node');n.set('standby','false');n.set('resources_running',str(count))
    group=ET.SubElement(tree.find('resources'),'group',{'id':s.GROUP,'managed':'true'})
    for idx,ident in enumerate(s.IDS):
        active=idx<count
        r=ET.SubElement(group,'resource',{'id':ident,'managed':'true','failed':'false','blocked':'false','orphaned':'false',
            'role':'Started' if active else 'Stopped','active':'true' if active else 'false','nodes_running_on':'1' if active else '0'})
        if active:
            ET.SubElement(r,'node',{'name':node})
    return ET.tostring(root)


@pytest.mark.parametrize('change',[{'schema':True},{'owner_plan_sha256':'0'*64},{'layout_plan_sha256':'0'*64},{'cluster_plan_sha256':'0'*64},{'configuration_sha256':'z'*64},{'extra':1}])
def test_bad_plan(change):
    raw=pub.canonical(PLAN|change)
    with pytest.raises(ValueError):
        s.parse(raw,s.digest(raw),CRAW,ORAW,LRAW)


def test_config_exact():
    assert s.parse(RAW,CONFIRM,CRAW,ORAW,LRAW)[0]==PLAN
    old,new,role=s.configuration(config(),CRAW,PLAN)
    assert old==PLAN['configuration_sha256'] and old!=new and role=='Started'
    assert s.configuration(config('Stopped'),CRAW,PLAN)==(new,new,'Stopped')
    assert s.configuration(config('Stopped','Stopped'),CRAW,PLAN)[0]!=new


@pytest.mark.parametrize('old,new',[(b'netconfig-web',b'netconfig-site'),(b'fstype',b'other'),(b'requires',b'unexpected'),(b'heartbeat',b'other'),(b'<resources>',b'<resources/><resources>')])
def test_group_drift(old,new):
    with pytest.raises(ValueError):
        s.configuration(config().replace(old,new),CRAW,PLAN)


@pytest.mark.parametrize('count',range(6))
def test_status_prefix(count):
    assert s.status(status(count),'active-node')==list(s.IDS[:count])


@pytest.mark.parametrize('old,new',[(b'with_quorum="true"',b'with_quorum="false"'),(b'managed="true"',b'managed="false"'),(b'blocked="false"',b'blocked="true"'),(b'failed="false"',b'failed="true"'),(b'unclean="false"',b'unclean="true"'),(b'no-quorum-policy="stop"',b'no-quorum-policy="ignore"'),(b'code="0"',b'code="1"')])
def test_status_refusal(old,new):
    with pytest.raises(ValueError):
        s.status(status().replace(old,new),'active-node')


def test_wrong_owner():
    with pytest.raises(ValueError):
        s.status(status(node='retired-node'),'active-node')


@pytest.fixture
def prepared(tmp_path,monkeypatch):
    state=tmp_path/'custody';state.mkdir(mode=0o700);state.chmod(0o700)
    for name,raw in [(s.PLAN,RAW),(cluster.PLAN,CRAW),(q.OWNER_PLAN,ORAW),(layout.PLAN,LRAW)]:
        f=state/name;f.write_bytes(raw);f.chmod(0o600)
    real_lock=pub.locked_state
    @contextmanager
    def locked(path):
        assert path==CLUSTER_PLAN['state_dir']
        with real_lock(state) as fd:
            yield fd
    monkeypatch.setattr(pub,'locked_state',locked)
    monkeypatch.setattr(hold,'HOLD_PATH',tmp_path/'hold')
    monkeypatch.setattr(q,'local_node',lambda o:None)
    monkeypatch.setattr(q,'local_system_id',lambda o:o['node'])
    monkeypatch.setattr(q,'read_owner_storage',lambda o:{'mounted_rw':True})
    monkeypatch.setattr(q,'read_unit_values',lambda unit:props(unit))
    monkeypatch.setattr(q,'verify_authority',lambda *a,**kw:HIGH)
    monkeypatch.setattr(s.time,'sleep',lambda sec:None)
    model={'role':'Started','count':5,'calls':[],'local':0,'error':None,'drain':True,'extra_config':False}
    def run(tool,*args):
        if tool=='cibadmin':
            assert args==('--query','--scope','configuration')
            raw=config(model['role'])
            return raw.replace(b'</configuration>',b'<constraints/></configuration>') if model['extra_config'] else raw
        assert tool=='crm_resource'
        assert args==('--resource',s.GROUP,'--set-parameter','target-role','--meta','--set-name',s.SET_ID,'--nvpair',s.PAIR_ID,'--parameter-value','Stopped')
        assert (state/'cluster-stop-intent-2.json').is_file() and hold.HOLD_PATH.is_file()
        model['calls'].append(args);model['role']='Stopped'
        if model['drain']:
            model['count']=0
        if model['error']:
            raise model['error']
        return b''
    monkeypatch.setattr(s,'run',run)
    def crm(tool,*args):
        assert tool=='crm_mon';return status(model['count'])
    monkeypatch.setattr(q,'run',crm)
    def local(o):
        model['local']+=1
    monkeypatch.setattr(s,'stopped_local',local)
    return state,model


def action(reconcile=False):
    return s.stop(CLUSTER_PLAN['state_dir'],CONFIRM,reconcile=reconcile)


def test_actual_stop_request_once(prepared):
    state,m=prepared;out=action()
    assert out['state']=='cluster_group_stopped_observed' and all(out[k] is False for k in s.FLAGS)
    assert m['local']==2 and len(m['calls'])==1
    assert (state/'cluster-stop-receipt-2.json').read_bytes()==pub.canonical(out)
    assert out['writer_hold_sha256']==hold.observed_sha256()
    with pytest.raises(ValueError):
        action()
    assert len(m['calls'])==1


def test_lost_reply_reconcile_never_mutates(prepared):
    state,m=prepared;m['error']=TimeoutError('lost reply')
    with pytest.raises(TimeoutError):
        action()
    assert not (state/'cluster-stop-receipt-2.json').exists()
    with pytest.raises(ValueError):
        action()
    assert action(True)['state']=='cluster_group_stopped_observed' and len(m['calls'])==1


def test_incomplete_drain(prepared):
    state,m=prepared;m['drain']=False
    with pytest.raises(ValueError):
        action()
    with pytest.raises(ValueError):
        action(True)
    assert len(m['calls'])==1 and m['local']==0
    m['count']=0;assert action(True)['state']=='cluster_group_stopped_observed'


def test_configuration_drift_refuses(prepared):
    state,m=prepared;m['extra_config']=True
    with pytest.raises(ValueError):
        action()
    assert not m['calls'] and not hold.HOLD_PATH.exists()


def test_prepared_hold_retained(prepared):
    hold.establish({'schema':1,'state':'prepared_profile_hold','layout_plan_sha256':s.digest(LRAW)})
    old=hold.HOLD_PATH.read_bytes();out=action()
    assert hold.HOLD_PATH.read_bytes()==old and out['writer_hold_sha256']==s.digest(old)


def test_wrong_hold_refuses(prepared):
    hold.establish({'schema':1,'state':'unrelated'})
    with pytest.raises(ValueError):
        action()
    assert not prepared[1]['calls']


def test_missing_hold_reconcile_refuses(prepared):
    state,m=prepared;m['error']=TimeoutError()
    with pytest.raises(TimeoutError):
        action()
    hold.HOLD_PATH.unlink()
    with pytest.raises(FileNotFoundError):
        action(True)
    assert len(m['calls'])==1 and not hold.HOLD_PATH.exists()


def test_post_mutation_config_drift(prepared):
    state,m=prepared;m['error']=TimeoutError()
    with pytest.raises(TimeoutError):
        action()
    m['extra_config']=True
    with pytest.raises(ValueError):
        action(True)
    assert len(m['calls'])==1 and not (state/'cluster-stop-receipt-2.json').exists()


def test_local_stopped(monkeypatch,tmp_path):
    # Real local path traversal for synthetic sysfs only; no native command.
    monkeypatch.setattr(q,'read_unit_values',lambda unit:props(unit))
    monkeypatch.setattr(q,'local_system_id',lambda o:o['node'])
    monkeypatch.setattr(q,'run',lambda *a:lv_report(vg_sysid=OWNER['node']))
    monkeypatch.setattr(q,'host_mountinfo',lambda:MOUNT)
    monkeypatch.setattr(s,'Path',lambda p:tmp_path if p=='/sys/block' else Path(p))
    s.stopped_local(OWNER)
    monkeypatch.setattr(q,'read_unit_values',lambda unit:props(unit,False))
    with pytest.raises(ValueError):
        s.stopped_local(OWNER)


def test_unmanaged_writer_active_refuses_before_intent(prepared,monkeypatch):
    state,m=prepared
    monkeypatch.setattr(q,'read_unit_values',lambda unit:props(unit,unit!='netconfig-site.service'))
    with pytest.raises(ValueError):
        action()
    assert not m['calls'] and not hold.HOLD_PATH.exists() and not list(state.glob('cluster-stop-*2.json'))


def test_active_storage_mismatch_refuses_before_intent(prepared,monkeypatch):
    state,m=prepared
    def refuse(o):
        raise ValueError('wrong storage')
    monkeypatch.setattr(q,'read_owner_storage',refuse)
    with pytest.raises(ValueError):
        action()
    assert not m['calls'] and not hold.HOLD_PATH.exists()


def test_stop_hold_compatible_with_existing_layout(prepared):
    result=action()
    assert result['writer_hold_sha256']==layout.prepared_hold_sha(s.digest(LRAW))
    assert hold.HOLD_PATH.read_bytes()==pub.canonical({'schema':1,'state':'prepared_profile_hold','layout_plan_sha256':s.digest(LRAW)})
    with pytest.raises(RuntimeError):
        hold.require_unheld()


@pytest.mark.parametrize('kind',['intent','receipt'])
def test_existing_db_retirement_blocks_group_stop(prepared,kind):
    state,m=prepared
    f=state/f'database-retirement-{kind}-2.json';f.write_bytes(b'{}');f.chmod(0o600)
    with pytest.raises(ValueError):
        action()
    assert not m['calls'] and not hold.HOLD_PATH.exists()


def interlock(state):
    # Directly exercise the shared journal interlock on the same protected
    # directory, exactly as DB retirement calls it with the custody lock held.
    with pub.locked_state(CLUSTER_PLAN['state_dir']) as fd:
        s.ensure_maintenance_compatible(fd,HIGH,PLAN,PLAN['cluster_plan_sha256'])


def test_interlock_absent_and_complete(prepared):
    state,m=prepared;interlock(state)
    action();interlock(state)
    assert len(m['calls'])==1


def test_interlock_unresolved(prepared):
    state,m=prepared;m['error']=TimeoutError()
    with pytest.raises(TimeoutError):
        action()
    with pytest.raises(ValueError):
        interlock(state)
    action(True);interlock(state)


@pytest.mark.parametrize('name',['cluster-stop-intent-2.json','cluster-stop-receipt-2.json'])
def test_interlock_corrupt_journal(prepared,name):
    state,m=prepared;action()
    f=state/name;f.write_bytes(b'{}')
    with pytest.raises(ValueError):
        interlock(state)


def test_interlock_changed_plan(prepared):
    state,m=prepared;action()
    f=state/s.PLAN;f.write_bytes(pub.canonical(PLAN|{'configuration_sha256':'0'*64}))
    with pytest.raises(ValueError):
        interlock(state)


def test_runner_fixed_env_and_no_force(monkeypatch):
    from types import SimpleNamespace
    monkeypatch.setenv('CIB_file','/untrusted')
    calls=[]
    def capture(argv,**kwargs):
        calls.append((argv,kwargs));return SimpleNamespace(stdout=b'',stderr=b'')
    monkeypatch.setattr(s.subprocess,'run',capture)
    s.request_stop();argv,kwargs=calls[0]
    assert argv[0]=='/usr/sbin/crm_resource' and argv[-1]=='Stopped'
    assert '--force' not in argv and '--recursive' not in argv
    assert kwargs['env']=={'PATH':'/usr/sbin:/usr/bin','LANG':'C','LC_ALL':'C'}
    assert kwargs['check'] is True and kwargs['timeout']==15
