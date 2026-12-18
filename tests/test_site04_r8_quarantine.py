"""Stale-host local quarantine: synthetic cluster/LVM/systemd, real scratch custody.
Never execute any native platform command or touch the host service manager.
"""
import hashlib
import json
from pathlib import Path
import subprocess

import pytest
from netconfig import r8_quarantine as q, r8_publish as pub, r8_transfer as tr, r8_ocf as ocf
from netconfig import r8_custody as custody
from test_site04_r8_distribution import distributed, provision, receive, put

VG='aaaaaa-bbbb-cccc-dddd-eeee-ffff-gggggg'
LV='111111-2222-3333-4444-5555-6666-777777'
BOOT='01234567-0123-0123-0123-0123456789ab'
NODE='retired-node'
MOUNT='1 0 8:1 / / rw - ext4 /dev/sda1 rw\n'
PLAN={'schema':1,'node':NODE,'active_owner':'active-node','boot_id':BOOT,'checkpoint_sha256':'a'*64,
      'postgres_unit':'postgresql-17.service','vg_uuid':VG,'lv_uuid':LV,'mountpoint':'/srv/netconfig'}
XML=b'''<pacemaker-result api-version="2.12"><crm_mon><summary><current_dc present="true" with_quorum="true"/><cluster_options stonith-enabled="true" no-quorum-policy="stop" maintenance-mode="false"/></summary><nodes><node name="retired-node" type="member" online="true" standby="true" standby_onfail="false" maintenance="false" pending="false" unclean="false" shutdown="false" resources_running="0"/></nodes><resources/></crm_mon><status code="0"/></pacemaker-result>'''


def lv_report(**change):
    return pub.canonical({'report':[{'lv':[{'vg_uuid':VG,'lv_uuid':LV,'lv_active':'inactive','vg_sysid':PLAN['active_owner']}|change]}]})


def props(unit, masked=True):
    d={'Id':unit,'LoadState':'masked' if masked else 'loaded','UnitFileState':'masked' if masked else 'enabled',
       'ActiveState':'inactive' if masked else 'active','SubState':'dead' if masked else 'running',
       'ControlGroup':'' if masked else '/system.slice/'+unit,'Job':'0'}
    if unit.endswith('.service'):
        d.update(MainPID='0' if masked else '99',ControlPID='0')
    return d


def raw_props(d):
    return ''.join(f'{k}={v}\n' for k,v in d.items()).encode()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


@pytest.mark.parametrize('change',[{'schema':True},{'schema':2},{'node':'--bad space'},{'active_owner':'bad space'},{'boot_id':'other'},{'checkpoint_sha256':'z'*64},{'postgres_unit':'sshd.service'},{'postgres_unit':'postgresql.service;evil'},{'vg_uuid':'short'},{'lv_uuid':'short'},{'mountpoint':'/'},{'mountpoint':'/srv/../x'},{'mountpoint':'/srv/./x'},{'mountpoint':'relative'},{'mountpoint':'/srv/a b'},{'extra':True}])
def test_invalid_plan(change):
    raw=pub.canonical(PLAN|change)
    with pytest.raises(ValueError):
        q.plan(raw,digest(raw))


def test_plan_digest_and_canonical():
    raw=pub.canonical(PLAN)
    assert q.plan(raw,digest(raw))==PLAN
    with pytest.raises(ValueError):
        q.plan(raw,'0'*64)
    with pytest.raises(ValueError):
        q.plan(raw+b'\n',digest(raw+b'\n'))


@pytest.mark.parametrize('old,new',[(b'with_quorum="true"',b'with_quorum="false"'),(b'stonith-enabled="true"',b'stonith-enabled="false"'),(b'no-quorum-policy="stop"',b'no-quorum-policy="ignore"'),(b'standby="true"',b'standby="false"'),(b'resources_running="0"',b'resources_running="1"'),(b'unclean="false"',b'unclean="true"'),(b'pending="false"',b'pending="true"'),(b'online="true"',b'online="false"'),(b'maintenance-mode="false"',b'maintenance-mode="true"'),(b'<resources/>',b'<resources><resource><node name="retired-node"/></resource></resources>'),(b'code="0"',b'code="1"'),(b'<nodes>',b'<nodes/><nodes>')])
def test_cluster_hold(old,new):
    assert old in XML
    with pytest.raises(ValueError):
        q.cluster_state(XML.replace(old,new),NODE)


def test_cluster_positive_and_unknown():
    assert q.cluster_state(XML,NODE)['resources_running']==0
    with pytest.raises(ValueError):
        q.cluster_state(XML,'unknown')
    with pytest.raises(ValueError):
        q.cluster_state(b'<!DOCTYPE x>'+XML,NODE)


@pytest.mark.parametrize('change',[{'Id':'other.service'},{'Job':'45'},{'LoadState':'not-found'},{'UnitFileState':'masked-runtime'},{'ActiveState':'active'},{'ControlGroup':'/system.slice/something'},{'MainPID':'123'},{'ControlPID':'123'}])
def test_systemd_exclusion_hold(change):
    unit=q.UNITS[1]
    with pytest.raises(ValueError):
        q.unit_state(q.unit_values(raw_props(props(unit)|change),unit),unit)


def test_systemd_valid_timer_and_service():
    for unit in q.UNITS:
        assert q.unit_state(q.unit_values(raw_props(props(unit)),unit),unit)['UnitFileState']=='masked'
    with pytest.raises(ValueError):
        q.unit_values(raw_props(props(unit))+b'Id=duplicate\n',unit)


@pytest.mark.parametrize('which',['active','missing','duplicate','mounted','child_mount','mapped','empty_mountinfo','wrong_vg_owner'])
def test_storage_hold(which):
    raw=lv_report(); mounts=MOUNT; dm=[]
    if which=='active':
        raw=lv_report(lv_active='active')
    if which=='missing':
        raw=lv_report(lv_uuid='other')
    if which=='duplicate':
        val=json.loads(raw); val['report'][0]['lv']*=2; raw=pub.canonical(val)
    if which=='mounted':
        mounts+='2 1 253:0 / /srv/netconfig rw - xfs /dev/dm-0 rw\n'
    if which=='child_mount':
        mounts+='2 1 253:0 / /srv/netconfig/pg rw - xfs /dev/dm-0 rw\n'
    if which=='mapped':
        dm=['LVM-'+(VG+LV).replace('-','')+'-real']
    if which=='empty_mountinfo':
        mounts=''
    if which=='wrong_vg_owner':
        raw=lv_report(vg_sysid=NODE)
    with pytest.raises(ValueError):
        q.storage_state(raw,PLAN,mounts,dm)


def test_storage_observation_not_exclusive_authority():
    assert q.storage_state(lv_report(),PLAN,MOUNT,[])['lv_active']=='inactive'


@pytest.fixture
def setup(distributed,monkeypatch):
    d=distributed; receive(d)
    # Real publisher/transfer fixtures and simulated etcd; no command can reach OS.
    receiver=d['receiver']; connection=d['connection']; owner=d['successor']['owner']
    from netconfig import r8_hold
    monkeypatch.setattr(r8_hold, 'HOLD_PATH', receiver/'test-host-hold')
    cfg=connection|{k:'/fixture/'+k for k in ('ca','cert','key')}|{'owner':owner,'database_identity':d['successor']['database_identity'],
                   'storage_identity':d['successor']['storage_identity'],'recovery_plan_sha256':d['successor']['recovery_plan_sha256']}
    put(receiver,ocf.CONFIG,cfg)
    monkeypatch.setattr(ocf,'check_tls_files',lambda cfg:None)
    p=PLAN|{'checkpoint_sha256':d['high']['record_sha256'],'active_owner':owner,'boot_id':Path('/proc/sys/kernel/random/boot_id').read_text().strip()}
    raw=pub.canonical(p); put(receiver,q.PLAN,raw)
    states={unit:props(unit,False) for unit in q.UNITS}; states[p['postgres_unit']]=props(p['postgres_unit'])
    calls=[]; behavior={'cluster':XML,'node':NODE,'fail':None,'storage':lv_report(vg_sysid=p['active_owner'])}
    def run(tool,*args):
        calls.append((tool,args))
        if tool=='crm_node':
            return behavior['node'].encode()
        if tool=='crm_mon':
            return behavior['cluster']
        if tool=='lvs':
            return behavior['storage']
        assert tool=='systemctl' and args[:2]==('--system','--no-pager')
        unit=args[-1]
        if args[2]=='show':
            return raw_props(states[unit])
        assert args[2:4]==('mask','--now') and unit in q.UNITS
        if behavior['fail']==unit:
            raise subprocess.CalledProcessError(1,unit)
        states[unit]=props(unit)
        return b''
    monkeypatch.setattr(q,'run',run)
    # The storage parser still runs; use explicit scratch-only mount/DM fixture.
    monkeypatch.setattr(q,'read_storage',lambda p:q.storage_state(run('lvs','--foreign','--reportformat','json','-o','vg_uuid,lv_uuid,lv_active,vg_sysid'),p,MOUNT,[]))
    return d|{'plan':p,'confirm_plan':digest(raw),'calls':calls,'states':states,'behavior':behavior}


def execute(d):
    return q.quarantine(str(d['receiver']),d['confirm_plan'])


def masks(d):
    return [args[-1] for tool,args in d['calls'] if tool=='systemctl' and args[2]=='mask']


def test_local_quarantine_end_to_end_and_exact_retry(setup):
    d=setup; result=execute(d)
    assert result['state']=='local_quarantine_observed'
    assert all(result[k] is False for k in (*tr.FALSE_AUTHORITY,'all_writer_exclusion'))
    assert masks(d)==list(q.UNITS)
    epoch=d['high']['epoch']; receiver=d['receiver']
    assert json.loads((receiver/f'quarantine-receipt-{epoch}.json').read_text())==result
    assert execute(d)==result and masks(d)==list(q.UNITS)
    assert all(c[0]=='/v3/kv/range' for c in d['model'].calls[-18:])


@pytest.mark.parametrize('cause',['quorum','wrong_node','storage','postgres','bad_digest','pending','unexpected_unit','unit_job','wrong_custody'])
def test_precondition_refusal_no_masks(setup,cause):
    d=setup; b=d['behavior']; receiver=d['receiver']
    if cause=='quorum':
        b['cluster']=XML.replace(b'with_quorum="true"',b'with_quorum="false"')
    if cause=='wrong_node':
        b['node']='another'
    if cause=='storage':
        b['storage']=lv_report(lv_active='active')
    if cause=='postgres':
        d['states'][d['plan']['postgres_unit']]=props(d['plan']['postgres_unit'],False)
    if cause=='bad_digest':
        d['confirm_plan']='0'*64
    if cause=='pending':
        put(receiver,pub.PENDING,{'pending':True})
    if cause=='unexpected_unit':
        d['states'][q.UNITS[0]]['Id']='another.timer'
    if cause=='unit_job':
        d['states'][q.UNITS[0]]['Job']='4'
    if cause=='wrong_custody':
        put(receiver,pub.CHECKPOINT,d['high']|{'record_sha256':'0'*64})
    with pytest.raises(ValueError):
        execute(d)
    assert masks(d)==[] and not list(receiver.glob('quarantine-receipt-*'))


def test_partial_mask_failure_preserves_intent_and_resumes(setup):
    d=setup; d['behavior']['fail']=q.UNITS[2]
    with pytest.raises(subprocess.CalledProcessError):
        execute(d)
    assert masks(d)==list(q.UNITS[:3])
    assert list(d['receiver'].glob('quarantine-intent-*')) and not list(d['receiver'].glob('quarantine-receipt-*'))
    d['behavior']['fail']=None
    assert execute(d)['state']=='local_quarantine_observed'
    assert masks(d)==list(q.UNITS[:3])+list(q.UNITS[2:])


def test_remote_owner_refusal(setup,monkeypatch):
    d=setup; original=tr.verify_remote
    def same_owner(*args,**kwargs):
        result=original(*args,**kwargs)
        return result|{'record':result['record']|{'owner':NODE}}
    monkeypatch.setattr(tr,'verify_remote',same_owner)
    with pytest.raises(ValueError):
        execute(d)
    assert masks(d)==[]


def test_mid_operation_loss_of_standby_never_rolls_back(setup,monkeypatch):
    d=setup; original=q.run
    def run(tool,*args):
        out=original(tool,*args)
        if tool=='systemctl' and args[2]=='mask':
            d['behavior']['cluster']=XML.replace(b'standby="true"',b'standby="false"')
        return out
    monkeypatch.setattr(q,'run',run)
    with pytest.raises(ValueError):
        execute(d)
    assert masks(d)==[q.UNITS[0]] and not list(d['receiver'].glob('quarantine-receipt-*'))

OWNER_MOUNT=MOUNT+'2 1 253:4 / /srv/netconfig rw - xfs /dev/dm-4 rw\n'


def active_report(p,**changes):
    return lv_report(lv_active='active',vg_sysid=p['node'],lv_kernel_major='253',lv_kernel_minor='4',**changes)


def test_owner_storage_local_match():
    p=PLAN|{'active_owner':NODE}
    result=q.owner_storage_state(active_report(p),p,OWNER_MOUNT,NODE,lambda dev:q.dm_id(p))
    assert result['device']=='253:4' and result['vg_system_id']==NODE and result['mounted_rw'] is True


@pytest.mark.parametrize('cause',['foreign_system','foreign_vg','inactive','kernel_id','ro','wrong_fstype','wrong_device','alias_mount','child_mount','subroot','bad_major','missing_mount'])
def test_owner_storage_mismatch(cause):
    p=PLAN|{'active_owner':NODE}; raw=active_report(p); mount=OWNER_MOUNT; system=NODE; dm=q.dm_id(p)
    if cause in ('foreign_vg','inactive','bad_major'):
        val=json.loads(raw); val['report'][0]['lv'][0].update({'foreign_vg':{'vg_sysid':'foreign'},'inactive':{'lv_active':'inactive'},'bad_major':{'lv_kernel_major':'-1'}}[cause]);raw=pub.canonical(val)
    if cause=='foreign_system':
        system='foreign'
    if cause=='kernel_id':
        dm+='-wrong'
    if cause=='ro':
        mount=mount.replace('netconfig rw','netconfig ro')
    if cause=='wrong_fstype':
        mount=mount.replace('xfs','ext4')
    if cause=='wrong_device':
        mount=mount.replace('253:4','253:5')
    if cause=='alias_mount':
        mount+='3 1 253:4 / /srv/alias rw - xfs /dev/dm-4 rw\n'
    if cause=='child_mount':
        mount+='3 1 253:5 / /srv/netconfig/pg rw - xfs /dev/dm-5 rw\n'
    if cause=='subroot':
        mount=mount.replace('253:4 / ','253:4 /sub ')
    if cause=='missing_mount':
        mount=MOUNT
    with pytest.raises(ValueError):
        q.owner_storage_state(raw,p,mount,system,lambda dev:dm)


def owner_setup(d,monkeypatch):
    p=d['plan']|{'node':d['successor']['owner']}; raw=pub.canonical(p); put(d['receiver'],q.OWNER_PLAN,raw)
    d['behavior']['node']=p['node']; d['behavior']['cluster']=XML.replace(NODE.encode(),p['node'].encode()).replace(b'standby="true"',b'standby="false"').replace(b'resources_running="0"',b'resources_running="2"')
    monkeypatch.setattr(q,'read_owner_storage',lambda p:q.owner_storage_state(active_report(p),p,OWNER_MOUNT,p['node'],lambda dev:q.dm_id(p)))
    return p,digest(raw)


def test_owner_observation_reads_only(setup,monkeypatch):
    d=setup; p,confirm=owner_setup(d,monkeypatch)
    result=q.observe_owner(str(d['receiver']),confirm)
    assert result['state']=='local_owner_storage_observed' and result['cluster']['standby'] is False
    assert all(result[k] is False for k in (*tr.FALSE_AUTHORITY,'all_writer_exclusion'))
    assert not masks(d)
    assert not list(d['receiver'].glob('quarantine-intent-*')) and not list(d['receiver'].glob('quarantine-receipt-*'))
    assert all(c[0]=='/v3/kv/range' for c in d['model'].calls[-6:])


def test_owner_observation_refuses_changed_storage(setup,monkeypatch):
    d=setup;p,confirm=owner_setup(d,monkeypatch); original=q.read_owner_storage; seen=[]
    def changing(p):
        val=original(p); seen.append(1)
        return val if len(seen)==1 else val|{'device':'253:5'}
    monkeypatch.setattr(q,'read_owner_storage',changing)
    with pytest.raises(ValueError):
        q.observe_owner(str(d['receiver']),confirm)
    assert not masks(d)


def test_owner_observation_wrong_role(setup):
    d=setup;raw=pub.canonical(d['plan']);put(d['receiver'],q.OWNER_PLAN,raw)
    with pytest.raises(ValueError):
        q.observe_owner(str(d['receiver']),digest(raw))
    assert not masks(d)


def test_fixed_runner_uses_clean_environment(monkeypatch):
    def command(argv,**kwargs):
        assert argv==['/usr/sbin/crm_mon','--one-shot','--inactive','--output-as=xml']
        assert kwargs['env']=={'PATH':'/usr/sbin:/usr/bin','LANG':'C','LC_ALL':'C'} and kwargs['check'] is True and kwargs['timeout']==10
        assert 'shell' not in kwargs
        return subprocess.CompletedProcess(argv,0,XML,b'')
    monkeypatch.setenv('CIB_file','/fake/cib.xml');monkeypatch.setattr(subprocess,'run',command)
    assert q.run('crm_mon','--one-shot','--inactive','--output-as=xml')==XML


def test_preprovisioned_layout_hold_survives_quarantine(setup):
    from netconfig import r8_hold
    marker=r8_hold.HOLD_PATH
    raw=pub.canonical({'schema':1,'state':'prepared_profile_hold','layout_plan_sha256':'a'*64})
    marker.write_bytes(raw);marker.chmod(0o600)
    result=execute(setup)
    assert result['writer_hold_sha256']==digest(raw) and marker.read_bytes()==raw
    assert execute(setup)==result and masks(setup)==list(q.UNITS)


def test_marker_change_during_mask_withholds_quarantine_receipt(setup,monkeypatch):
    from netconfig import r8_hold
    orig=q.run
    def run(tool,*args):
        result=orig(tool,*args)
        if tool=='systemctl' and args[2]=='mask' and args[-1]==q.UNITS[-1]:
            r8_hold.HOLD_PATH.write_bytes(b'changed')
        return result
    monkeypatch.setattr(q,'run',run)
    with pytest.raises(ValueError):
        execute(setup)
    assert not list(setup['receiver'].glob('quarantine-receipt-*'))
    with pytest.raises(RuntimeError,match='HOLD'):
        r8_hold.require_unheld()
