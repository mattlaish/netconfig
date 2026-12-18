"""Planned, stop-only retirement through the existing Pacemaker fencing authority.

No emergency fencing, power-on, CIB edit or writer admission. Independent
custodian must control the complete CIB, fence mapping, and repower capability.
A request/cluster report is not physical fencing; separate BMC evidence is needed.
"""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import time

from . import r8_cluster_stop as stop, r8_cluster_plan as cluster
from . import r8_custody as c, r8_publish as p, r8_quarantine as q
from . import r8_fence_observation as bmc, r8_transfer as transfer
from .r8_precommit import protected_publication_state
from .trusted_https import strict_json

PLAN = 'cluster-fence-plan.json'
IMPORTED = 'cluster-fence-execution.json'
FIELDS = {'schema', 'observation_plan_sha256', 'cluster_plan_sha256', 'configuration_sha256'}
FLAGS = bmc.FLAGS


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def plan(raw, confirm):
    obj = strict_json(raw)
    if (not isinstance(confirm, str) or digest(raw) != confirm or not isinstance(obj, dict)
            or set(obj) != FIELDS or type(obj['schema']) is not int or obj['schema'] != 1
            or p.canonical(obj) != raw or not all(isinstance(obj[k], str) and c.HEX.fullmatch(obj[k])
                                                  for k in FIELDS - {'schema'})):
        raise ValueError('Exact approved fencing plan required')
    return obj


def identity(obs):
    target = obs['target']
    if (q.run('crm_node', '--name') != (target['owner']+'\n').encode()
            or os.uname().nodename != target['owner']
            or Path('/proc/sys/kernel/random/boot_id').read_text().strip() != target['boot_id']):
        raise ValueError('Executor must be the approved replacement node and boot')


def cluster_status(raw, obs, *, offline, fence_ids=()):
    root = stop.xml(raw)
    if root.tag != 'pacemaker-result' or len(root.findall('status')) != 1 or root.find('status').get('code') != '0' or len(root.findall('crm_mon')) != 1:
        raise ValueError('Invalid cluster status')
    tree = root.find('crm_mon')
    if any(len(tree.findall(x)) != 1 for x in ('summary','nodes','resources')):
        raise ValueError('Ambiguous cluster status')
    dc=tree.findall('summary/current_dc'); opts=tree.findall('summary/cluster_options')
    if (len(dc)!=1 or any(dc[0].get(k)!='true' for k in ('present','with_quorum'))
            or len(opts)!=1 or any(opts[0].get(k)!=v for k,v in {'stonith-enabled':'true','no-quorum-policy':'stop','maintenance-mode':'false'}.items())):
        raise ValueError('Cluster not quorate and fencing-enabled')
    nodes=tree.findall('nodes/node'); target=obs['retired_owner']; executor=obs['target']['owner']
    if len(nodes)!=2 or {n.get('name') for n in nodes}!={target,executor}:
        raise ValueError('Only exact two-member planned retirement profile supported')
    for n in nodes:
        if (n.get('type')!='member' or (n.get('name')==target and n.get('resources_running')!='0')
                or any(n.get(k)!='false' for k in ('standby_onfail','maintenance','pending','unclean','shutdown'))):
            raise ValueError('Member not clean and drained')
        if n.get('name')==executor:
            if n.get('online')!='true' or n.get('standby')!='false':
                raise ValueError('Replacement executor unavailable')
        elif n.get('online')!=('false' if offline else 'true') or (not offline and n.get('standby')!='true'):
            raise ValueError('Retired node not in expected state')
    groups=[g for g in tree.findall('resources/group') if g.get('id')==stop.GROUP]
    if len(groups)!=1 or groups[0].get('managed','true')!='true':
        raise ValueError('Missing enrolled group')
    rows=groups[0].findall('resource')
    if len(rows)!=len(groups[0]) or [r.get('id') for r in rows]!=list(stop.IDS):
        raise ValueError('Unexpected group membership')
    for r in rows:
        if (sum(x.get('id')==r.get('id') for x in tree.findall('resources//resource'))!=1
                or any(r.get(k)!=v for k,v in {'managed':'true','failed':'false','orphaned':'false','blocked':'false','role':'Stopped','active':'false','nodes_running_on':'0'}.items())
                or r.findall('node')):
            raise ValueError('Enrolled writer group not stopped')
    # Only explicitly approved top-level STONITH primitives may be active on
    # the replacement. Never permit an unrelated managed writer to be active.
    others=[r for r in tree.find('resources') if r is not groups[0]]
    if (any(r.tag!='resource' for r in others) or sorted(r.get('id') or '' for r in others)!=sorted(fence_ids)):
        raise ValueError('Unexpected resource outside enrolled group')
    active=0
    for r in others:
        if any(r.get(k)!='true' if k=='managed' else r.get(k)!='false' for k in ('managed','failed','orphaned','blocked')):
            raise ValueError('Unhealthy fencing resource')
        if r.get('role')=='Started' and r.get('active')=='true' and r.get('nodes_running_on')=='1' and len(r.findall('node'))==1 and r.find('node').get('name')==executor:
            active+=1
        elif not (r.get('role')=='Stopped' and r.get('active')=='false' and r.get('nodes_running_on')=='0' and not r.findall('node')):
            raise ValueError('Unexpected fencing resource placement')
    if next(n for n in nodes if n.get('name')==executor).get('resources_running')!=str(active):
        raise ValueError('Replacement resource count differs')


def request_off(node):
    if not isinstance(node,str) or not bmc.HOST.fullmatch(node):
        raise ValueError('Invalid target node')
    # Fixed power-off operation, never reboot, unfence, force or arbitrary args.
    subprocess.run(['/usr/sbin/pcs','stonith','fence',node,'--off'],
                   env={'PATH':'/usr/sbin:/usr/bin','LANG':'C','LC_ALL':'C'},
                   stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                   timeout=90,check=True)


def validate_execution(value, obs, obs_sha):
    fields={'schema','state','plan','plan_sha256','observation_plan_sha256','intent_ns','observed_ns',*FLAGS}
    if (not isinstance(value,dict) or set(value)!=fields or type(value['schema']) is not int or value['schema']!=1
            or value['state']!='cluster_power_off_observed' or any(value[k] is not False for k in FLAGS)
            or value['observation_plan_sha256']!=obs_sha
            or plan(p.canonical(value['plan']),value['plan_sha256'])['observation_plan_sha256']!=obs_sha
            or any(type(value[k]) is not int for k in ('intent_ns','observed_ns'))
            or not 0<value['intent_ns']<=value['observed_ns']):
        raise ValueError('Invalid exact cluster execution receipt')
    bmc.plan(p.canonical(obs),obs_sha)
    return value


def execute(state, confirm, *, reconcile=False):
    with p.locked_state(state) as fd:
        protected_publication_state(fd,state)
        if any(p.exists(fd,n) for n in (p.PENDING,p.NEXT,transfer.STAGED)):
            raise ValueError('Unresolved custody operation')
        fp=plan(p.read_file(fd,PLAN),confirm)
        obs_sha=fp['observation_plan_sha256']; obs=bmc.plan(p.read_file(fd,bmc.PLAN),obs_sha)
        high=obs['checkpoint']
        if c.checkpoint(strict_json(p.read_file(fd,p.CHECKPOINT)))!=high:
            raise ValueError('Protected predecessor mismatch')
        craw=p.read_file(fd,cluster.PLAN); cp=cluster.parse_plan(craw,fp['cluster_plan_sha256'])
        if state!=cp['state_dir']:
            raise ValueError('Exact independent enrolled state directory required')
        cfg=bmc.connection(p.read_file(fd,bmc.CONNECTION))
        from .r8_layout import root_directory
        for k in ('ca','cert','key'):
            with root_directory(Path(cfg[k]).parent):
                pass
        _,read=p.transport(**cfg)
        intent_name=f'cluster-fence-intent-{high["epoch"]}.json'; receipt_name=f'cluster-fence-receipt-{high["epoch"]}.json'
        if p.exists(fd,receipt_name):
            raise ValueError('Existing completion; no repeat action')
        def observe(offline):
            identity(obs)
            a=transfer.verify_remote(read,high); r=a['record']
            if (r['owner'],r['boot_id'],r['authority_id'])!=(obs['retired_owner'],obs['retired_boot_id'],obs['authority_id']):
                raise ValueError('Current predecessor differs')
            config_raw=stop.run('cibadmin','--query','--scope','configuration')
            actual=stop.configuration(config_raw,craw,fp)
            if actual!=(fp['configuration_sha256'],fp['configuration_sha256'],'Stopped'):
                raise ValueError('Exact stopped CIB required')
            resources=list(stop.xml(config_raw).find('resources'))
            fence_ids=tuple(x.get('id') for x in resources if x.tag=='primitive' and x.get('class')=='stonith')
            if (not fence_ids or None in fence_ids or len(resources)!=len(fence_ids)+1):
                raise ValueError('No approved top-level fencing primitive')
            cluster_status(q.run('crm_mon','--one-shot','--inactive','--output-as=xml'),obs,offline=offline,fence_ids=fence_ids)
            return a['record'],a['mod_revision']
        base={'schema':1,'plan':fp,'plan_sha256':confirm,'observation_plan_sha256':obs_sha}
        if reconcile:
            raw=p.read_file(fd,intent_name,16384,sync=True); intent=strict_json(raw)
            if (not isinstance(intent,dict) or set(intent)!=set(base)|{'state','intent_ns'} or p.canonical(intent)!=raw
                    or any(intent[k]!=v for k,v in base.items()) or intent['state']!='cluster_power_off_intent'
                    or type(intent['intent_ns']) is not int or not 0<intent['intent_ns']<=time.time_ns()):
                raise ValueError('Exact durable intent required')
        else:
            if p.exists(fd,intent_name):
                raise ValueError('Uncertain operation; read-only reconciliation only')
            before=observe(False)
            intent=base|{'state':'cluster_power_off_intent','intent_ns':time.time_ns()}
            p.create(fd,intent_name,intent)
            if observe(False)!=before:
                raise ValueError('Custody changed before power-off request')
            request_off(obs['retired_owner'])
        first=observe(True)
        if observe(True)!=first:
            raise ValueError('Custody changed after power-off request')
        result=base|{'state':'cluster_power_off_observed','intent_ns':intent['intent_ns'],'observed_ns':time.time_ns(),**FLAGS}
        validate_execution(result,obs,obs_sha)
        p.create(fd,receipt_name,result)
        return result


def postcommit_power(fd, previous, high, successor):
    """Read-only fresh BMC check from the independent custodian during review.

    The historical evidence is bound to the exact already committed successor;
    its precommit samples are not reused as fresh power status.
    """
    raw=p.evidence_check(fd,successor)
    evidence=strict_json(raw)
    obs=bmc.plan(p.canonical(evidence['plan']),evidence['plan_sha256'])
    if (obs['checkpoint']!=previous or obs['authority_id']!=successor['authority_id']
            or any(obs['target'][k]!=successor[k] for k in bmc.TARGET_FIELDS)):
        raise ValueError('Historical power evidence differs from published custody')
    execution=validate_execution(evidence['cluster_execution'],obs,evidence['plan_sha256'])
    if execution['observed_ns']>time.time_ns():
        raise ValueError('Historical execution receipt from future')
    cfg=bmc.connection(p.read_file(fd,bmc.CONNECTION))
    from .r8_layout import root_directory
    for k in ('ca','cert','key'):
        with root_directory(Path(cfg[k]).parent):
            pass
    _,read=p.transport(**cfg); secret=bmc.password_bytes(fd)
    start=time.monotonic_ns(); samples=[]
    for _ in range(2):
        bmc.local_identity(obs)
        transfer.verify_remote(read,high,successor)
        if bmc.sample_power(obs,secret)!='off':
            raise ValueError('Retired owner is not independently reported off')
        samples.append(time.time_ns())
    transfer.verify_remote(read,high,successor); bmc.local_identity(obs)
    if (not 0<=time.monotonic_ns()-start<=bmc.MAX_SAMPLE_SECONDS*10**9
            or not execution['observed_ns']<=samples[0]<=samples[1]<=time.time_ns()
            or samples[1]-samples[0]>bmc.MAX_SAMPLE_SECONDS*10**9):
        raise ValueError('Invalid postcommit power interval')
    return {'state':'bmc_reported_off_twice','execution_sha256':digest(p.canonical(execution)),
            'observed_ns':samples}


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state',required=True); parser.add_argument('--confirm-plan-sha256',required=True)
    parser.add_argument('--reconcile',action='store_true')
    args=parser.parse_args(argv)
    try:
        result=execute(args.state,args.confirm_plan_sha256,reconcile=args.reconcile)
        print(p.canonical(result).decode('ascii')); return 0
    except Exception:
        print('HOLD: fence request refused or uncertain; preserve intent; no automatic retry',file=sys.stderr); return 2


if __name__=='__main__':
    sys.exit(main())
