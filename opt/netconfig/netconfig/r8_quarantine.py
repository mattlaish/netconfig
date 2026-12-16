"""Explicit stale-host quarantine, not admission or physical fencing.

Only after an independently approved plan, current external custody and a
quorate Pacemaker standby observation. No CIB mutation, unmask, start, fence,
DB command, LVM activation or rejoin. The trusted operator keeps the node in
standby and excludes concurrent administrative changes throughout the action.
"""
import argparse
import hashlib
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import xml.etree.ElementTree as ET

from . import r8_custody as custody, r8_publish as pub, r8_transfer as transfer, r8_ocf as ocf
from .trusted_https import strict_json

UNITS = ('netconfig-backup.timer', 'netconfig-backup.service', 'netconfig-web.service', 'netconfig-site.service')
PLAN = 'quarantine-plan.json'
OWNER_PLAN = 'owner-observation-plan.json'
FIELDS = {'schema','node','active_owner','boot_id','checkpoint_sha256','postgres_unit','vg_uuid','lv_uuid','mountpoint'}
LVM_ID = re.compile(r'[A-Za-z0-9]{6}(?:-[A-Za-z0-9]{4}){5}-[A-Za-z0-9]{6}')
PG_UNIT = re.compile(r'postgresql(?:-[0-9]{1,3})?\.service')
TOOLS = {'crm_node':'/usr/sbin/crm_node','crm_mon':'/usr/sbin/crm_mon','lvs':'/usr/sbin/lvs','lvm':'/usr/sbin/lvm','systemctl':'/usr/bin/systemctl'}
LIMIT = 1024 * 1024


def plan(raw, confirm):
    if not isinstance(confirm,str) or not custody.HEX.fullmatch(confirm) or hashlib.sha256(raw).hexdigest()!=confirm:
        raise ValueError('Exact independently approved quarantine plan required')
    p = strict_json(raw)
    if (not isinstance(p,dict) or set(p)!=FIELDS or type(p['schema']) is not int or p['schema']!=1
            or pub.canonical(p)!=raw or not all(isinstance(p[k],str) and custody.NAME.fullmatch(p[k]) for k in ('node','active_owner'))
            or not isinstance(p['boot_id'],str) or not custody.BOOT.fullmatch(p['boot_id'])
            or not isinstance(p['checkpoint_sha256'],str) or not custody.HEX.fullmatch(p['checkpoint_sha256'])
            or not isinstance(p['postgres_unit'],str) or not PG_UNIT.fullmatch(p['postgres_unit'])
            or not all(isinstance(p[k],str) and LVM_ID.fullmatch(p[k]) for k in ('vg_uuid','lv_uuid'))
            or not isinstance(p['mountpoint'],str) or not re.fullmatch(r'/[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*',p['mountpoint'])
            or any(x in ('.','..') for x in p['mountpoint'].split('/'))):
        raise ValueError('Invalid quarantine plan')
    return p


def run(tool, *args):
    # Fixed executable locations, no shell, no inherited CIB_file, LVM_SYSTEM_DIR,
    # SYSTEMD_BUS_ADDRESS or other environment overrides. Trusted root installs tools.
    result = subprocess.run([TOOLS[tool],*args],env={'PATH':'/usr/sbin:/usr/bin','LANG':'C','LC_ALL':'C'},
                            stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=10,check=True)
    if len(result.stdout)>LIMIT or len(result.stderr)>LIMIT:
        raise ValueError('Local command output outside budget')
    return result.stdout


def cluster_state(raw, node, *, standby=True):
    # Local Pacemaker report, not independent evidence of a fence.
    if len(raw)>LIMIT or b'<!' in raw:
        raise ValueError('Invalid cluster XML')
    root = ET.fromstring(raw)
    if root.tag!='pacemaker-result' or len(root.findall('crm_mon'))!=1:
        raise ValueError('Unsupported cluster status schema')
    tree=root.find('crm_mon')
    if len(tree.findall('summary'))!=1 or len(tree.findall('nodes'))!=1:
        raise ValueError('Ambiguous cluster status')
    status=root.findall('status')
    if len(status)>1 or (status and status[0].get('code')!='0'):
        raise ValueError('Cluster report returned error')
    dc=tree.findall('summary/current_dc'); options=tree.findall('summary/cluster_options')
    nodes=tree.findall('nodes/node'); matched=[n for n in nodes if n.get('name')==node]
    if (len(dc)!=1 or dc[0].get('present')!='true' or dc[0].get('with_quorum')!='true'
            or len(options)!=1 or any(options[0].get(k)!=v for k,v in {'stonith-enabled':'true','no-quorum-policy':'stop','maintenance-mode':'false'}.items())
            or len(matched)!=1 or len({n.get('name') for n in nodes})!=len(nodes)
            or any(matched[0].get(k)!=v for k,v in {'type':'member','online':'true','standby':'true' if standby else 'false','standby_onfail':'false',
                'maintenance':'false','pending':'false','unclean':'false','shutdown':'false'}.items())
            or (standby and (matched[0].get('resources_running')!='0' or any(n.get('name')==node for n in tree.findall('resources//node'))))):
        raise ValueError('Local host is not a clean, drained standby in a quorate cluster')
    count=custody.integer(matched[0].get('resources_running'),0 if standby else 1)
    return {'node':node,'standby':standby,'resources_running':count,'quorum_reported':True,'stonith_configured':True}


def unit_values(raw, unit):
    values={}
    for line in raw.decode('utf-8','strict').splitlines():
        k, sep, v=line.partition('=')
        if not sep or k in values:
            raise ValueError('Invalid systemd report')
        values[k]=v
    required={'Id','LoadState','UnitFileState','ActiveState','SubState','ControlGroup','Job'}
    if unit.endswith('.service'):
        required.update(('MainPID','ControlPID'))
    if set(values)!=required or values['Id']!=unit or values['Job'] not in ('','0'):
        raise ValueError('Unexpected unit identity, properties or pending job')
    return values


def unit_state(values, unit):
    expected={'Id':unit,'LoadState':'masked','UnitFileState':'masked','ActiveState':'inactive','SubState':'dead','ControlGroup':''}
    if unit.endswith('.service'):
        expected.update(MainPID='0',ControlPID='0')
    if any(values.get(k)!=v for k,v in expected.items()) or values.get('Job') not in ('','0'):
        raise ValueError('Unit is not persistently masked and inactive')
    return expected | {'Job':'0'}


def read_unit_values(unit):
    properties='Id,LoadState,UnitFileState,ActiveState,SubState,ControlGroup,Job'
    if unit.endswith('.service'):
        properties+=',MainPID,ControlPID'
    return unit_values(run('systemctl','--system','--no-pager','show','--all','--property='+properties,unit),unit)


def read_unit(unit):
    return unit_state(read_unit_values(unit),unit)


def exact_lv(raw,p):
    value=strict_json(raw)
    if not isinstance(value,dict) or not isinstance(value.get('report'),list) or len(value['report'])!=1:
        raise ValueError('Invalid LVM report')
    rows=value['report'][0].get('lv')
    if not isinstance(rows,list) or not all(isinstance(row,dict) for row in rows):
        raise ValueError('Invalid LVM rows')
    matches=[row for row in rows if row.get('vg_uuid')==p['vg_uuid'] and row.get('lv_uuid')==p['lv_uuid']]
    if len(matches)!=1:
        raise ValueError('Exact enrolled LV is missing or ambiguous')
    return matches[0]


def dm_id(p):
    return 'LVM-'+(p['vg_uuid']+p['lv_uuid']).replace('-','')


def mounts(mountinfo):
    if not mountinfo.strip():
        raise ValueError('Mountinfo unavailable')
    for line in mountinfo.splitlines():
        fields=line.split()
        if len(fields)<10 or '-' not in fields[6:]:
            raise ValueError('Invalid mountinfo')
        split=fields.index('-',6)
        if len(fields)!=split+4 or not re.fullmatch(r'[0-9]+:[0-9]+',fields[2]):
            raise ValueError('Invalid mountinfo fields')
        target=re.sub(r'\\([0-7]{3})',lambda m:chr(int(m[1],8)),fields[4])
        yield dict(target=target,device=fields[2],root=fields[3],options=fields[5].split(','),
                   fstype=fields[split+1],super_options=fields[split+3].split(','))


def storage_state(raw, p, mountinfo, dm_uuids):
    lv=exact_lv(raw,p)
    if p['node']==p['active_owner'] or lv.get('vg_sysid')!=p['active_owner'] or lv.get('lv_active')!='inactive':
        raise ValueError('Exact enrolled LV is not reported inactive')
    # Kernel DM UUIDs use concatenated VG/LV IDs. Reject internal-layer suffixes too.
    if any(uuid.startswith(dm_id(p)) for uuid in dm_uuids):
        raise ValueError('Enrolled LV still mapped by kernel')
    for m in mounts(mountinfo):
        if m['target']==p['mountpoint'] or m['target'].startswith(p['mountpoint']+'/'):
            raise ValueError('Enrolled mountpoint still mounted')
    return {'vg_uuid':p['vg_uuid'],'lv_uuid':p['lv_uuid'],'lv_active':'inactive','vg_system_id':p['active_owner'],'kernel_dm_mapping':False,'mountpoint':p['mountpoint'],'mounted_in_local_namespace':False}


def host_mountinfo():
    if not Path('/sys/block').is_dir() or not os.path.samefile('/proc/self/ns/mnt','/proc/1/ns/mnt'):
        raise ValueError('Host storage observation namespace unavailable')
    return Path('/proc/self/mountinfo').read_text()


def owner_storage_state(raw,p,mountinfo,system_id,read_dm_uuid):
    lv=exact_lv(raw,p)
    if (system_id!=p['node'] or system_id!=p['active_owner'] or lv.get('vg_sysid')!=system_id or lv.get('lv_active')!='active'):
        raise ValueError('Local active LV and system ID do not match approved owner')
    major=custody.integer(lv.get('lv_kernel_major'),1,2**20-1)
    minor=custody.integer(lv.get('lv_kernel_minor'),0,2**20-1)
    device=f'{major}:{minor}'
    if read_dm_uuid(device)!=dm_id(p):
        raise ValueError('Kernel device identity mismatch')
    candidates=[m for m in mounts(mountinfo) if m['device']==device or m['target']==p['mountpoint'] or m['target'].startswith(p['mountpoint']+'/')]
    if (len(candidates)!=1 or candidates[0]['device']!=device or candidates[0]['target']!=p['mountpoint']
            or candidates[0]['root']!='/' or candidates[0]['fstype']!='xfs'
            or any('rw' not in candidates[0][k] or 'ro' in candidates[0][k] for k in ('options','super_options'))):
        raise ValueError('Expected one writable full XFS mount of enrolled device')
    return {'vg_uuid':p['vg_uuid'],'lv_uuid':p['lv_uuid'],'vg_system_id':system_id,'device':device,
            'dm_uuid':dm_id(p),'mountpoint':p['mountpoint'],'fstype':'xfs','mounted_rw':True}


def local_system_id(p):
    systemid=run('lvm','systemid').decode('ascii','strict').strip()
    match=re.fullmatch(r'(?i:system id):[ \t]*([A-Za-z0-9_.:-]{1,128})',systemid)
    if not match or match[1]!=os.uname().nodename or match[1]!=p['node']:
        raise ValueError('Unexpected effective LVM system ID (uname profile required)')
    return match[1]


def read_owner_storage(p):
    systemid=local_system_id(p)
    raw=run('lvs','--foreign','--reportformat','json','-o','vg_uuid,lv_uuid,lv_active,vg_sysid,lv_kernel_major,lv_kernel_minor')
    result=owner_storage_state(raw,p,host_mountinfo(),systemid,lambda dev:(Path('/sys/dev/block')/dev/'dm/uuid').read_text().strip())
    actual=os.stat(p['mountpoint'],follow_symlinks=False).st_dev
    if f'{os.major(actual)}:{os.minor(actual)}'!=result['device']:
        raise ValueError('Mounted path device changed')
    return result


def read_storage(p):
    local_system_id(p)
    raw=run('lvs','--foreign','--reportformat','json','-o','vg_uuid,lv_uuid,lv_active,vg_sysid')
    return storage_state(raw,p,host_mountinfo(),
                         [(path/'dm/uuid').read_text().strip() for path in Path('/sys/block').glob('dm-*')])


def local_node(p):
    if (Path('/proc/sys/kernel/random/boot_id').read_text().strip()!=p['boot_id']
            or run('crm_node','--name').decode('ascii','strict').strip()!=p['node']):
        raise ValueError('Local boot or node identity differs')


def inspect_host(p):
    local_node(p)
    cluster=cluster_state(run('crm_mon','--one-shot','--inactive','--output-as=xml'),p['node'])
    return {'cluster':cluster,'storage':read_storage(p),'postgres':read_unit(p['postgres_unit'])}


def verify_authority(fd, p, *, owner=False):
    if any(pub.exists(fd,name) for name in (pub.PENDING,pub.NEXT,transfer.STAGED)):
        raise ValueError('Unresolved custody operation')
    high=custody.checkpoint(strict_json(pub.read_file(fd,pub.CHECKPOINT)))
    if high['record_sha256']!=p['checkpoint_sha256']:
        raise ValueError('Approved custody differs')
    cfg=ocf.config(pub.read_file(fd,ocf.CONFIG)); ocf.check_tls_files(cfg)
    _,read=pub.transport(**{k:cfg[k] for k in ('host','port','pin','ca','cert','key')})
    observed=transfer.verify_remote(read,high)
    rec=observed['record']
    if (any(rec[k]!=cfg[k] for k in ('owner','database_identity','storage_identity','recovery_plan_sha256'))
            or rec['owner']!=p['active_owner'] or (rec['owner']==p['node'])!=owner or (owner and rec['boot_id']!=p['boot_id'])):
        raise ValueError('Current custody does not match requested local role')
    return high


def quarantine(state, confirm):
    """Persist intent before local masks; exact retry only, never unmask.

    The separate trusted operator must keep cluster standby and exclude competing
    administrators. Local observations cannot prove physical fencing, remote
    credential revocation, other mount namespaces or absence of unmanaged writers.
    """
    if not Path(state).is_absolute():
        raise ValueError('Absolute protected state directory required')
    with pub.locked_state(state) as fd:
        p=plan(pub.read_file(fd,PLAN),confirm)
        if Path(state).resolve().is_relative_to(Path(p['mountpoint']).resolve()):
            raise ValueError('Custody state must be outside enrolled storage')
        high=verify_authority(fd,p)
        inspect_host(p)
        name='quarantine-intent-'+str(high['epoch'])+'.json'
        intent={'schema':1,'plan_sha256':confirm,'plan':p,'checkpoint':high}
        if pub.exists(fd,name):
            if strict_json(pub.read_file(fd,name,16384,sync=True))!=intent:
                raise ValueError('Different existing quarantine intent')
        else:
            pub.create(fd,name,intent)
        # Persist independent host-local admission refusal before changing units.
        # An interrupted hold remains fail-closed even outside systemd.
        from .r8_hold import establish, observed_sha256
        hold_sha=establish({'schema':1,'state':'local_quarantine_hold','node':p['node'],
                           'boot_id':p['boot_id'],'plan_sha256':confirm,'checkpoint':high},accept_prepared=True)
        # Pacemaker already reports no managed resources on this node. Only
        # shipped NetConfig units are masked; PostgreSQL/LVM/cluster remain untouched.
        for unit in UNITS:
            verify_authority(fd,p); inspect_host(p)
            values=read_unit_values(unit)
            try:
                unit_state(values,unit)
            except ValueError:
                if values['LoadState'] not in ('loaded','masked') or values['ActiveState'] not in ('active','inactive','failed'):
                    raise ValueError('Unexpected unit state; do not mask uncertain target')
                run('systemctl','--system','--no-pager','mask','--now',unit)
                read_unit(unit)
        local=inspect_host(p)
        units={unit:read_unit(unit) for unit in UNITS}
        verify_authority(fd,p); local=inspect_host(p)
        if units!={unit:read_unit(unit) for unit in UNITS} or observed_sha256()!=hold_sha:
            raise ValueError('Local service or writer HOLD observation changed')
        result={'schema':1,'state':'local_quarantine_observed','plan_sha256':confirm,'checkpoint':high,'boot_id':p['boot_id'],
                'local':local,'units':units,'writer_hold_sha256':hold_sha,**transfer.FALSE_AUTHORITY,'all_writer_exclusion':False}
        receipt='quarantine-receipt-'+str(high['epoch'])+'.json'
        if pub.exists(fd,receipt):
            if strict_json(pub.read_file(fd,receipt,16384,sync=True))!=result:
                raise ValueError('Different existing quarantine receipt')
        else:
            pub.create(fd,receipt,result)
        return result


def observe_owner(state,confirm):
    """Read-only local storage evidence on committed owner, not a writer gate."""
    if not Path(state).is_absolute():
        raise ValueError('Absolute protected state directory required')
    with pub.locked_state(state) as fd:
        p=plan(pub.read_file(fd,OWNER_PLAN),confirm)
        if Path(state).resolve().is_relative_to(Path(p['mountpoint']).resolve()):
            raise ValueError('Custody state must be outside enrolled storage')
        high=verify_authority(fd,p,owner=True)
        local_node(p)
        cluster=cluster_state(run('crm_mon','--one-shot','--inactive','--output-as=xml'),p['node'],standby=False)
        storage=read_owner_storage(p)
        verify_authority(fd,p,owner=True); local_node(p)
        if (cluster_state(run('crm_mon','--one-shot','--inactive','--output-as=xml'),p['node'],standby=False)!=cluster
                or read_owner_storage(p)!=storage):
            raise ValueError('Owner observations changed')
        return {'schema':1,'state':'local_owner_storage_observed','plan_sha256':confirm,'checkpoint':high,'boot_id':p['boot_id'],
                'cluster':cluster,'storage':storage,**transfer.FALSE_AUTHORITY,'all_writer_exclusion':False}


def main(argv=None):
    parser=argparse.ArgumentParser(description='Explicit local stale-host quarantine; never rejoin or fence')
    parser.add_argument('--observe-owner',action='store_true',help='Read-only current-owner storage evidence; no service changes')
    parser.add_argument('--state',required=True); parser.add_argument('--confirm-plan-sha256',required=True)
    args=parser.parse_args(argv)
    def deadline(*_):
        raise TimeoutError('Quarantine deadline')
    signal.signal(signal.SIGALRM,deadline); signal.alarm(180)
    try:
        operation=observe_owner if args.observe_owner else quarantine
        print(pub.canonical(operation(args.state,args.confirm_plan_sha256)).decode('ascii'))
        return 0
    except Exception:
        print(pub.canonical({'state':'HOLD',**transfer.FALSE_AUTHORITY,'all_writer_exclusion':False,'reason':'Local operation incomplete or uncertain; inspect state; no automatic reversal'}).decode('ascii'))
        return 2
    finally:
        signal.alarm(0)


if __name__=='__main__':
    sys.exit(main())
