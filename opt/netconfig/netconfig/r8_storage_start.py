"""Explicit, one-shot, bounded Pacemaker custody/LVM/XFS startup while writers HOLD.

Optional schema 2 starts isolated PostgreSQL maintenance, never Web/unhold/rejoin.
Explicit renewal extends a still-live held startup with fresh approved evidence.
Trusted independent administrators must maintain physical/network exclusion and
exclusive CIB administration. The OCF monitor is a bounded cooperative guard,
not a physical fencing or hard expiry guarantee.
"""
import argparse
from contextlib import contextmanager
import fcntl
import os
import pwd
from pathlib import Path
import signal
import stat
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

from . import r8_cluster_plan as cluster, r8_cluster_stop as stop
from . import r8_cluster_fence as fence, r8_fence_observation as bmc
from . import r8_custody as custody, r8_publish as pub, r8_transfer as transfer
from . import r8_quarantine as q, r8_layout as layout, r8_precommit as pre
from . import r8_retirement_distribution as distribution, r8_db_retire as db
from .trusted_https import strict_json

PLAN = 'cluster-storage-start-plan.json'
REVIEW = 'storage-start-review.json'
RENEW_INCOMING = 'storage-renewal-incoming.json'
RENEW_LIMIT = pre.LIMIT + 32768
MAX_RENEWALS = 32
FIELDS = {'schema','cluster_plan_sha256','layout_plan_sha256','owner_plan_sha256',
          'configuration_sha256','review_sha256','transfer_sha256','retired_owner'}
PREFIX = stop.IDS[:3]
FLAGS = pre.FLAGS


def parse(raw, confirm, craw, lraw, oraw):
    p = strict_json(raw)
    if (not isinstance(p,dict) or type(p.get('schema')) is not int or p['schema'] not in (1,2)
            or set(p)!=(FIELDS if p['schema']==1 else FIELDS|{'database_plan_sha256'})
            or pub.canonical(p)!=raw or stop.digest(raw)!=confirm
            or not all(isinstance(p[k],str) and custody.HEX.fullmatch(p[k]) for k in set(p)-{'schema','retired_owner'})
            or not isinstance(p['retired_owner'],str) or not bmc.HOST.fullmatch(p['retired_owner'])):
        raise ValueError('Exact independently approved storage startup plan required')
    l,c = layout.parse(lraw,p['layout_plan_sha256'],craw)
    o = q.plan(oraw,p['owner_plan_sha256'])
    if (stop.digest(craw)!=p['cluster_plan_sha256'] or o['node']!=o['active_owner']
            or o['node']==p['retired_owner'] or not bmc.HOST.fullmatch(o['node'])
            or any(c[k]!=o[k] for k in ('vg_uuid','lv_uuid','mountpoint','postgres_unit'))):
        raise ValueError('Storage startup owner or layout differs')
    if p['schema']==2 and c['postgres_unit']!=f'postgresql-{l["postgres_major"]}.service':
        raise ValueError('Held PostgreSQL profile requires exact PGDG versioned unit')
    return p,l,c,o


def prefix(p):
    return stop.IDS[:4] if p['schema']==2 else PREFIX


def held_group(craw, pin, *, maintenance=False):
    """Offline fragment, still group Stopped; Only storage or isolated maintenance children eligible."""
    group = stop.xml(cluster.render(craw,pin))
    for child in group.findall('primitive')[:4 if maintenance else 3]:
        child.find("meta_attributes/nvpair[@name='target-role']").set('value','Started')
    # An expired guard asks the cluster to stop, not to restart or migrate it.
    group.find('primitive/operations/op').set('on-fail','stop')
    params=group.find('primitive/instance_attributes')
    ET.SubElement(params,'nvpair',{'id':stop.IDS[0]+'-instance_attributes-storage_start_required',
                                  'name':'storage_start_required','value':'1'})
    return group


def configuration(raw, craw, p, o):
    root = stop.xml(raw)
    if root.tag!='configuration' or len(root.findall('resources'))!=1 or len(root.findall('constraints'))!=1:
        raise ValueError('Expected exact enrolled CIB')
    ids=[e.get('id') for e in root.iter() if e.get('id') is not None]
    if len(ids)!=len(set(ids)):
        raise ValueError('Ambiguous CIB IDs')
    rs=list(root.find('resources')); groups=[x for x in rs if x.tag=='group' and x.get('id')==stop.GROUP]
    fences=[x.get('id') for x in rs if x.tag=='primitive' and x.get('class')=='stonith']
    if len(groups)!=1 or not fences or None in fences or len(rs)!=len(fences)+1:
        raise ValueError('Unexpected resources outside storage group')
    group=groups[0]; pair=group.find('meta_attributes/nvpair')
    if pair is None or pair.get('value') not in ('Stopped','Started'):
        raise ValueError('Unexpected group target role')
    role=pair.get('value'); actual=stop.fingerprint(root)
    pair.set('value','Stopped')
    if (stop.fingerprint(root)!=p['configuration_sha256']
            or stop.fingerprint(group)!=stop.fingerprint(held_group(craw,p['cluster_plan_sha256'],maintenance=p['schema']==2))):
        raise ValueError('CIB differs from exact held startup profile')
    # Require explicit owner placement and retired-host ban in the approved CIB.
    locations=[x for x in root.find('constraints') if x.tag=='rsc_location' and x.get('rsc')==stop.GROUP]
    if (len(locations)!=2 or any(set(x.attrib)!={'id','rsc','node','score'} or len(x) for x in locations)
            or {(x.get('node'),x.get('score')) for x in locations}!={(o['node'],'INFINITY'),(p['retired_owner'],'-INFINITY')}):
        raise ValueError('Missing exact group placement constraints')
    pair.set('value','Started'); started=stop.fingerprint(root)
    if actual!=(started if role=='Started' else p['configuration_sha256']):
        raise ValueError('Unexpected CIB role transition')
    return role,tuple(fences)


def status(raw,p,o,fences):
    # Reuse the existing two-member fenced status parser. Normalize ONLY the
    # independently validated active storage prefix for its stopped-group check.
    root=stop.xml(raw); tree=root.find('crm_mon')
    if tree is None:
        raise ValueError('Missing cluster report')
    groups=[g for g in tree.findall('resources/group') if g.get('id')==stop.GROUP]
    if len(groups)!=1:
        raise ValueError('Missing storage group')
    rows=groups[0].findall('resource')
    if len(rows)!=len(groups[0]) or [r.get('id') for r in rows]!=list(stop.IDS):
        raise ValueError('Unexpected resource membership')
    active=[]
    for r in rows:
        if r.get('role')=='Stopped':
            continue  # fence parser validates stopped row
        if (r.get('id') not in prefix(p) or r.get('role')!='Started' or r.get('active')!='true'
                or r.get('nodes_running_on')!='1' or len(r)!=1 or r[0].tag!='node' or r[0].get('name')!=o['node']):
            raise ValueError('Writer resource running or invalid storage placement')
        active.append(r.get('id')); r.remove(r[0]); r.attrib.update(role='Stopped',active='false',nodes_running_on='0')
    if active!=list(prefix(p)[:len(active)]):
        raise ValueError('Unexpected group ordering')
    nodes=[n for n in tree.findall('nodes/node') if n.get('name')==o['node']]
    if len(nodes)!=1:
        raise ValueError('Missing owner')
    n=nodes[0]; n.set('resources_running',str(custody.integer(n.get('resources_running'),len(active))-len(active)))
    fence.cluster_status(ET.tostring(root),{'retired_owner':p['retired_owner'],'target':{'owner':o['node']}},offline=True,fence_ids=fences)
    return active


def review(fd,p,o,high,*,fresh=True,details=False):
    if pre.required_profile(fd)!=2:
        raise ValueError('Strict execution-bound profile v2 required')
    raw=pub.read_file(fd,f'transfer-receipt-{high["epoch"]}.json',transfer.LIMIT*2)
    tr=strict_json(raw)
    if (not isinstance(tr,dict) or set(tr)!={'schema','transfer_sha256','bundle'} or type(tr['schema']) is not int or tr['schema']!=1
            or pub.canonical(tr)!=raw or tr['transfer_sha256']!=p['transfer_sha256']
            or stop.digest(pub.canonical(tr['bundle']))!=p['transfer_sha256']):
        raise ValueError('Exact imported checkpoint receipt required')
    prior,committed,successor=transfer.validate_bundle(tr['bundle'])
    if committed!=high or successor['owner']!=o['node'] or successor['boot_id']!=o['boot_id']:
        raise ValueError('Review targets a different successor')
    eraw=pub.read_file(fd,'fencing-evidence.bin',16384)
    if stop.digest(eraw)!=successor['fencing_evidence_sha256']:
        raise ValueError('Fence evidence digest differs')
    e=strict_json(eraw)
    if (not isinstance(e,dict) or set(e)!={'kind','plan','plan_sha256','observations','elapsed_ns','state','cluster_execution',*bmc.FLAGS}
            or pub.canonical(e)!=eraw or any(e[k] is not False for k in bmc.FLAGS)):
        raise ValueError('Invalid exact historical fence evidence')
    obs=bmc.plan(pub.canonical(e['plan']),e['plan_sha256'])
    if (e.get('kind')!=bmc.KIND or e.get('state')!='bmc_reported_off_twice' or obs['checkpoint']!=prior
            or obs['retired_owner']!=p['retired_owner'] or obs['authority_id']!=successor['authority_id']
            or any(obs['target'][k]!=successor[k] for k in bmc.TARGET_FIELDS)):
        raise ValueError('Historical fence differs from approved startup')
    execution=fence.validate_execution(e['cluster_execution'],obs,e['plan_sha256'])
    samples=e['observations']
    if (execution['plan']['cluster_plan_sha256']!=p['cluster_plan_sha256']
            or not isinstance(samples,list) or len(samples)!=2
            or any(not isinstance(r,dict) or set(r)!={'power','utc_ns'} or r['power']!='off' or type(r['utc_ns']) is not int for r in samples)
            or not 0<execution['observed_ns']<=samples[0]['utc_ns']<=samples[1]['utc_ns']<=time.time_ns()
            or type(e['elapsed_ns']) is not int or not 0<=e['elapsed_ns']<=bmc.MAX_SAMPLE_SECONDS*10**9
            or samples[1]['utc_ns']-samples[0]['utc_ns']>bmc.MAX_SAMPLE_SECONDS*10**9):
        raise ValueError('Historical execution or power samples differ')
    raw=pub.read_file(fd,REVIEW,16384); r=strict_json(raw)
    if stop.digest(raw)!=p['review_sha256']:
        raise ValueError('Original approved review differs')
    inventory=distribution.manifest(pub.read_file(fd,distribution.SOURCE,distribution.LIMIT),successor['writer_exclusion_sha256'])
    if inventory['authority_id']!=successor['authority_id'] or inventory['epoch']!=high['epoch']:
        raise ValueError('Exclusion inventory differs from successor')
    expected=[pre.post_base(inventory,high,group,row['machine_id']) for group in ('endpoints','gateways') for row in inventory[group]]
    post=pub.read_file(fd,pre.POST_BUNDLE,pre.LIMIT)
    now=time.time_ns()
    observations=review_samples(r,post,high,tr['bundle']['precommit_sha256'],execution,expected,now,fresh=False)
    last=r; last_pin=stop.digest(raw); deadline=min(observations[0])+pre.MAX_AGE_NS
    mono_deadline=None
    names_prefix=f'storage-renewal-{high["epoch"]}-'
    intents_prefix=f'storage-renewal-intent-{high["epoch"]}-'
    entries=os.listdir(fd)
    journal=sorted(n for n in entries if n.startswith(names_prefix))
    intents=sorted(n for n in entries if n.startswith(intents_prefix))
    if (len(journal)>MAX_RENEWALS or journal!=[f'{names_prefix}{i:04d}.json' for i in range(1,len(journal)+1)]
            or intents!=[f'{intents_prefix}{i:04d}.json' for i in range(1,len(journal)+1)]):
        raise ValueError('Missing or unexpected renewal journal entry')
    accepted_previous=0; monotonic_previous=-1
    for i,name in enumerate(journal,1):
        item_raw=pub.read_file(fd,name,RENEW_LIMIT,sync=True); item=strict_json(item_raw)
        if (not isinstance(item,dict) or set(item)!={'proposal','accepted_ns','accepted_monotonic_ns'}
                or pub.canonical(item)!=item_raw or type(item['accepted_ns']) is not int
                or type(item['accepted_monotonic_ns']) is not int
                or not accepted_previous<item['accepted_ns']<=min(now,deadline)
                or not monotonic_previous<item['accepted_monotonic_ns']<=time.monotonic_ns()
                or (mono_deadline is not None and item['accepted_monotonic_ns']>mono_deadline)):
            raise ValueError('Invalid or expired renewal journal')
        proposal=item['proposal']
        intent_raw=pub.read_file(fd,intents[i-1],16384,sync=True)
        if intent_raw!=pub.canonical(renewal_intent(item)):
            raise ValueError('Renewal intent and receipt differ')
        observations=renewal_samples(proposal,p,high,i,last_pin,observations,tr['bundle']['precommit_sha256'],execution,expected,item['accepted_ns'])
        deadline=min(observations[0])+pre.MAX_AGE_NS
        mono_deadline=item['accepted_monotonic_ns']+deadline-item['accepted_ns']
        accepted_previous=item['accepted_ns']; monotonic_previous=item['accepted_monotonic_ns']; last=proposal['review']; last_pin=stop.digest(item_raw)
    if fresh and (time.time_ns()>deadline or (mono_deadline is not None and time.monotonic_ns()>mono_deadline)):
        raise ValueError('Independent exclusion review expired')
    if details:
        return last, last_pin, observations, len(journal), tr['bundle']['precommit_sha256'], execution, expected, deadline, mono_deadline
    return last


def review_samples(r,post,high,precommit_pin,execution,expected,now,*,fresh):
    if (not isinstance(r,dict)
            or set(r)!={'state','checkpoint','precommit_sha256','postcommit_sha256','retired_owner_power',*FLAGS}
            or r['state']!='retirement_prerequisites_observed' or r['checkpoint']!=high
            or r['precommit_sha256']!=precommit_pin
            or not all(isinstance(r[k],str) and custody.HEX.fullmatch(r[k]) for k in ('precommit_sha256','postcommit_sha256'))
            or any(r[k] is not False for k in FLAGS) or stop.digest(post)!=r['postcommit_sha256']):
        raise ValueError('Exact independent postcommit review required')
    rows=pre.validate_rows(post,expected,'postcommit',fresh=fresh,now=now)['receipts']
    power=r['retired_owner_power']; samples=power.get('observed_ns') if isinstance(power,dict) else None
    if (not isinstance(power,dict) or set(power)!={'state','execution_sha256','observed_ns'}
            or power['state']!='bmc_reported_off_twice' or power['execution_sha256']!=stop.digest(pub.canonical(execution))
            or not isinstance(samples,list) or len(samples)!=2 or any(type(t) is not int for t in samples)
            or not 0<execution['observed_ns']<=samples[0]<=samples[1]<=now
            or samples[1]-samples[0]>bmc.MAX_SAMPLE_SECONDS*10**9
            or any(not execution['observed_ns']<=row['observed_ns']<=now for row in rows)
            or (fresh and now-samples[0]>pre.MAX_AGE_NS)):
        raise ValueError('Stale or mismatched independent power review')
    return tuple(samples+[row['observed_ns'] for row in rows]),tuple(row['boot_id'] for row in rows)


def renewal_samples(proposal,p,high,seq,previous_pin,previous,precommit_pin,execution,expected,now):
    if (not isinstance(proposal,dict) or set(proposal)!={'schema','sequence','plan_sha256','checkpoint','previous_sha256','review','postcommit'}
            or type(proposal['schema']) is not int or proposal['schema']!=1
            or type(proposal['sequence']) is not int or proposal['sequence']!=seq
            or proposal['plan_sha256']!=stop.digest(pub.canonical(p)) or proposal['checkpoint']!=high
            or proposal['previous_sha256']!=previous_pin):
        raise ValueError('Renewal does not bind exact running plan and previous evidence')
    post=pub.canonical(proposal['postcommit'])
    if len(post)>pre.LIMIT or len(pub.canonical(proposal['review']))>16384:
        raise ValueError('Oversized renewal evidence')
    observed=review_samples(proposal['review'],post,high,precommit_pin,execution,expected,now,fresh=True)
    if observed[1]!=previous[1] or any(n<=old for n,old in zip(observed[0],previous[0], strict=False)):
        raise ValueError('Renewal requires strictly newer observations of identical participant boots')
    return observed


def renewal_intent(item):
    return {'schema':1,'state':'held_renewal_intent','proposal_sha256':stop.digest(pub.canonical(item['proposal'])),
            'accepted_ns':item['accepted_ns'],'accepted_monotonic_ns':item['accepted_monotonic_ns']}


def renew(state,confirm,renewal_pin):
    """Explicit custodian-approved extension of a still-live held start; no restart."""
    with operation(state):
        with pub.locked_state(state) as fd:
            p,l,c,o,craw=load(fd,confirm)
            if Path(state)!=Path(c['state_dir']):
                raise ValueError('Different enrolled state')
            high,role,active=inspect(fd,p,l,c,o,craw,confirm)
            start,started,stopping,stopped=names(high)
            expected=base(p,high,confirm)
            intent=intent_value(fd,start,expected|{'state':'storage_start_intent'})
            receipt_raw=pub.read_file(fd,started,16384,sync=True); receipt=strict_json(receipt_raw)
            if (not isinstance(receipt,dict) or pub.canonical(receipt)!=receipt_raw
                    or any(receipt.get(k)!=v for k,v in expected.items())
                    or receipt.get('writer_hold_sha256')!=layout.prepared_hold_sha(p['layout_plan_sha256'])
                    or (p['schema']==2 and receipt.get('maintenance_application_nologin_observed') is not True)
                    or receipt.get('state')!='storage_start_observed' or receipt.get('resources')!=list(prefix(p))
                    or any(receipt.get(k) is not False for k in FLAGS)
                    or role!='Started' or active!=list(prefix(p)) or conflicts(fd,high)
                    or pub.exists(fd,stopping) or pub.exists(fd,stopped)):
                raise ValueError('Renewal requires completed still-running held startup')
            raw=pub.read_file(fd,RENEW_INCOMING,RENEW_LIMIT)
            proposal=strict_json(raw)
            if stop.digest(raw)!=renewal_pin or pub.canonical(proposal)!=raw:
                raise ValueError('Exact independently approved renewal digest required')
            storage=q.read_owner_storage(o)
            if receipt.get('storage')!=storage:
                raise ValueError('Startup storage identity differs')
            if inspect(fd,p,l,c,o,craw,confirm)!=(high,role,active) or q.read_owner_storage(o)!=storage:
                raise ValueError('Held resources changed during renewal')
            _,pin,previous,count,precommit_pin,execution,expected_rows,deadline,mono_deadline=review(fd,p,o,high,details=True)
            if count>=MAX_RENEWALS:
                raise ValueError('Renewal journal capacity reached')
            if q.verify_authority(fd,o,owner=True)!=high:
                raise ValueError('Custody changed during renewal')
            accepted=time.time_ns(); monotonic=time.monotonic_ns()
            if accepted>deadline or (mono_deadline is not None and monotonic>mono_deadline):
                raise ValueError('Cannot revive expired held startup')
            new=renewal_samples(proposal,p,high,count+1,pin,previous,precommit_pin,execution,expected_rows,accepted)
            if min(new[0])<=intent['intent_ns']:
                raise ValueError('Renewal observations must follow startup intent')
            name=f'storage-renewal-{high["epoch"]}-{count+1:04d}.json'
            item={'proposal':proposal,'accepted_ns':accepted,'accepted_monotonic_ns':monotonic}
            pub.create(fd,f'storage-renewal-intent-{high["epoch"]}-{count+1:04d}.json',renewal_intent(item))
            if time.time_ns()>deadline or (mono_deadline is not None and time.monotonic_ns()>mono_deadline):
                raise ValueError('Previous evidence expired during renewal; preserve intent and stop')
            pub.create(fd,name,item)
            if q.verify_authority(fd,o,owner=True)!=high:
                raise ValueError('Custody changed during renewal publication')
            review(fd,p,o,high)
            return {'state':'held_start_review_renewed','sequence':count+1,'renewal_sha256':stop.digest(pub.canonical(item)),**FLAGS}


def load(fd,confirm):
    craw=pub.read_file(fd,cluster.PLAN)
    p,l,c,o=parse(pub.read_file(fd,PLAN),confirm,craw,pub.read_file(fd,layout.PLAN),pub.read_file(fd,q.OWNER_PLAN))
    if p['schema']==2:
        database_plan(fd,p,l,c,o,craw)
    return p,l,c,o,craw


def conflicts(fd,high):
    return any(pub.exists(fd,f'{op}-{kind}-{high["epoch"]}.json')
               for op in ('cluster-stop','database-retirement','cluster-fence') for kind in ('intent','receipt'))


def names(high):
    return tuple(f'storage-{x}-{high["epoch"]}.json' for x in ('start-intent','start-receipt','stop-intent','stop-receipt'))


def base(p,high,confirm):
    return {'schema':1,'plan_sha256':confirm,'checkpoint':high,'configuration_sha256':p['configuration_sha256']}


def intent_value(fd,name,expected):
    raw=pub.read_file(fd,name,16384,sync=True); v=strict_json(raw)
    if (not isinstance(v,dict) or pub.canonical(v)!=raw or set(v)!=set(expected)|{'intent_ns'}
            or any(v[k]!=val for k,val in expected.items()) or type(v['intent_ns']) is not int
            or not 0<v['intent_ns']<=time.time_ns()):
        raise ValueError('Exact durable storage intent required')
    return v


def database_plan(fd,p,l,c,o,craw):
    raw=pub.read_file(fd,db.PLAN)
    plan,dl,dc,do=db.parse(raw,p['database_plan_sha256'],pub.read_file(fd,layout.PLAN),craw,pub.read_file(fd,q.OWNER_PLAN))
    if (dl,dc,do)!=(l,c,o):
        raise ValueError('Database maintenance identity differs')
    return plan


def maintenance_files(l,c,o,*,running=False):
    # Reuse actual layout checks on the exact mounted device, including
    # peer-only HBA, offline postmaster check, no external tablespace, no
    # unreviewed ALTER SYSTEM, and distinct nonroot service accounts.
    storage=q.read_owner_storage(o)
    app=pwd.getpwnam('netconfig'); pg=pwd.getpwnam('postgres')
    if not app.pw_uid or not pg.pw_uid or app.pw_uid==pg.pw_uid:
        raise ValueError('Expected separate nonroot accounts')
    with layout.root_directory(c['mountpoint']) as mountfd, layout.root_directory(layout.SECRET_DIR) as secretfd:
        dev=os.fstat(mountfd).st_dev
        if f'{os.major(dev)}:{os.minor(dev)}'!=storage['device']:
            raise ValueError('Mounted maintenance device differs')
        layout.verify_files(l,c,mountfd,secretfd,(app.pw_uid,app.pw_gid),(pg.pw_uid,pg.pw_gid),maintenance=True,running=running)
    return storage


def offline_lineage(l,c,plan):
    # Fixed native read-only control-file inspection before permitting PG to
    # write its first WAL record. Only a clean stopped primary is in scope.
    _,pg=layout.paths(c)
    result=subprocess.run(['/usr/sbin/runuser','-u','postgres','--',
                           f'/usr/pgsql-{l["postgres_major"]}/bin/pg_controldata',str(pg)],
                          stdin=subprocess.DEVNULL,capture_output=True,env={'PATH':'/usr/sbin:/usr/bin','LANG':'C','LC_ALL':'C'},timeout=10,check=True)
    if len(result.stdout)>65536 or result.stderr:
        raise ValueError('Control data outside budget')
    fields={}
    for line in result.stdout.decode('ascii','strict').splitlines():
        k,sep,v=line.partition(':')
        if not sep or k in fields:
            raise ValueError('Malformed PostgreSQL control data')
        fields[k]=v.strip()
    if (fields.get('Database cluster state')!='shut down'
            or fields.get('Database system identifier')!=plan['system_identifier']
            or fields.get("Latest checkpoint's TimeLineID")!=str(plan['timeline_id'])):
        raise ValueError('Expected exact clean primary system identifier and timeline')


def running_postgres(c):
    unit=c['postgres_unit']; v=q.read_unit_values(unit)
    if (v.get('Id')!=unit or v.get('LoadState')!='loaded' or v.get('ActiveState')!='active'
            or v.get('SubState')!='running' or v.get('ControlPID')!='0'
            or not v.get('ControlGroup') or custody.integer(v.get('MainPID'),1)<1):
        raise ValueError('Exact managed PostgreSQL service not observed running')
    sock=os.lstat(layout.SOCKET_DIR); pg=pwd.getpwnam('postgres')
    if not stat.S_ISDIR(sock.st_mode) or sock.st_uid not in (0,pg.pw_uid) or sock.st_mode&0o022:
        raise ValueError('Unsafe maintenance socket directory')
    return v


def pg_permit(high):
    return f'storage-postgres-permit-{high["epoch"]}.json'


def maintenance_database(fd,p,l,c,o,craw,high,confirm):
    intent_value(fd,pg_permit(high),base(p,high,confirm)|{'state':'postgres_prestart_consumed'})
    plan=database_plan(fd,p,l,c,o,craw)
    units=running_postgres(c)
    storage=maintenance_files(l,c,o,running=True)
    if db.run_psql(l,db.sql(plan,l,c))!='nologin':
        raise ValueError('Database application role retirement or lineage not established')
    if maintenance_files(l,c,o,running=True)!=storage or running_postgres(c)!=units:
        raise ValueError('Maintenance files changed during SQL observation')
    return storage


def inspect(fd,p,l,c,o,craw,confirm,*,fresh=True):
    q.local_node(o); high=q.verify_authority(fd,o,owner=True)
    review(fd,p,o,high,fresh=fresh)
    maintenance=p['schema']==2
    if maintenance:
        layout.verify_service_files(l,c,p['layout_plan_sha256'],maintenance=True)
    else:
        layout.verify_service_files(l,c,p['layout_plan_sha256'])
    stop.stopped_units(q.UNITS if maintenance else (*q.UNITS,c['postgres_unit']))
    role,fences=configuration(stop.run('cibadmin','--query','--scope','configuration'),craw,p,o)
    active=status(q.run('crm_mon','--one-shot','--inactive','--output-as=xml'),p,o,fences)
    if maintenance and stop.IDS[3] in active:
        maintenance_database(fd,p,l,c,o,craw,high,confirm)
    if q.verify_authority(fd,o,owner=True)!=high:
        raise ValueError('Custody changed during startup')
    return high,role,active


def shutdown_context(fd,p,o,craw):
    q.local_node(o)
    high=custody.checkpoint(strict_json(pub.read_file(fd,pub.CHECKPOINT)))
    if high['record_sha256']!=o['checkpoint_sha256']:
        raise ValueError('Local approved checkpoint differs')
    role,fences=configuration(stop.run('cibadmin','--query','--scope','configuration'),craw,p,o)
    return high,role,fences


def postgres_prestart(state):
    # Invoked by the exact optional PGDG drop-in under root. No user-supplied
    # SQL or commands. The plan must already be bound by durable start intent.
    with pub.locked_state(state) as fd:
        pre.protected_publication_state(fd,state)
        confirm=stop.digest(pub.read_file(fd,PLAN)); p,l,c,o,craw=load(fd,confirm)
        if p['schema']!=2 or Path(state)!=Path(c['state_dir']):
            raise ValueError('No held PostgreSQL profile')
        high,role,active=inspect(fd,p,l,c,o,craw,confirm)
        start,_,stopping,_=names(high)
        intent_value(fd,start,base(p,high,confirm)|{'state':'storage_start_intent'})
        if role!='Started' or active!=list(PREFIX) or pub.exists(fd,stopping) or pub.exists(fd,pg_permit(high)) or conflicts(fd,high):
            raise ValueError('Expected exact started storage prefix before PostgreSQL')
        plan=database_plan(fd,p,l,c,o,craw)
        storage=maintenance_files(l,c,o)
        offline_lineage(l,c,plan)
        if inspect(fd,p,l,c,o,craw,confirm)!=(high,role,active) or maintenance_files(l,c,o)!=storage:
            raise ValueError('Maintenance prestart observation changed')
        offline_lineage(l,c,plan)
        if q.verify_authority(fd,o,owner=True)!=high:
            raise ValueError('Custody changed before PostgreSQL permit')
        review(fd,p,o,high)
        # Never permit a second database start in this epoch, even if the first
        # ExecStart did not run or returned an uncertain result.
        pub.create(fd,pg_permit(high),base(p,high,confirm)|{'state':'postgres_prestart_consumed','intent_ns':time.time_ns()})


def guard(fd,state,marker,*,required=False):
    """Optional OCF interlock on each start/monitor. No BMC secret on owner."""
    if not pub.exists(fd,PLAN):
        if required:
            raise ValueError('Required held startup plan missing')
        return
    pre.protected_publication_state(fd,state)
    confirm=stop.digest(pub.read_file(fd,PLAN)); p,l,c,o,craw=load(fd,confirm)
    if Path(state)!=Path(c['state_dir']):
        raise ValueError('Different enrolled state')
    high,role,_=inspect(fd,p,l,c,o,craw,confirm)
    if marker['checkpoint']!=high:
        raise ValueError('Different OCF custody')
    start,_,stopping,_=names(high)
    intent_value(fd,start,base(p,high,confirm)|{'state':'storage_start_intent'})
    if role!='Started' or pub.exists(fd,stopping) or conflicts(fd,high):
        raise ValueError('Storage not authorized to start/continue')


@contextmanager
def operation(state):
    # Separate lock: do not hold the checkpoint lock while Pacemaker invokes
    # custody-ready. That resource itself requires the checkpoint lock.
    with pub.locked_state(state) as fd:
        pre.protected_publication_state(fd,state)
        lock=os.open('storage-operation.lock',os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW|os.O_CLOEXEC,0o600,dir_fd=fd)
        try:
            st=os.fstat(lock)
            if not stat.S_ISREG(st.st_mode) or st.st_uid!=0 or st.st_nlink!=1 or stat.S_IMODE(st.st_mode)!=0o600:
                raise ValueError('Unsafe storage operation lock')
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BaseException:
            os.close(lock); raise
    try:
        yield
    finally:
        os.close(lock)


def request_start():
    stop.run('crm_resource','--resource',stop.GROUP,'--set-parameter','target-role','--meta',
             '--set-name',stop.SET_ID,'--nvpair',stop.PAIR_ID,'--parameter-value','Started')


def execute(state,confirm,*,reconcile=False,shutdown=False):
    with operation(state):
        with pub.locked_state(state) as fd:
            p,l,c,o,craw=load(fd,confirm)
            if Path(state)!=Path(c['state_dir']):
                raise ValueError('Different enrolled state')
            if shutdown:
                high,role,active=shutdown_context(fd,p,o,craw)
            else:
                high,role,active=inspect(fd,p,l,c,o,craw,confirm)
            start,started,stopping,stopped=names(high); b=base(p,high,confirm)
            action='stop' if shutdown else 'start'; journal=stopping if shutdown else start; receipt=stopped if shutdown else started
            expected=b|{'state':f'storage_{action}_intent'}
            if pub.exists(fd,receipt):
                raise ValueError('Completed operation; no repeated mutation')
            if shutdown:
                intent_value(fd,start,b|{'state':'storage_start_intent'})
            elif pub.exists(fd,stopping) or conflicts(fd,high):
                raise ValueError('Conflicting local maintenance journal; no startup')
            if reconcile:
                intent=intent_value(fd,journal,expected)
            else:
                if pub.exists(fd,journal) or (not shutdown and (role!='Stopped' or active)):
                    raise ValueError('Unexpected role or unresolved journal')
                if not shutdown:
                    stop.stopped_local(o,retired_owner=p['retired_owner'])
                intent=expected|{'intent_ns':time.time_ns()}; pub.create(fd,journal,intent)
                current=shutdown_context(fd,p,o,craw) if shutdown else inspect(fd,p,l,c,o,craw,confirm)
                if current!=(high,role,active):
                    raise ValueError('State changed before cluster request')
                if not shutdown:
                    stop.stopped_local(o,retired_owner=p['retired_owner'])
        # No custody lock across scheduler request/settling. Independent CIB
        # administrators must exclude races; OCF checks current intent and epoch.
        if not reconcile and (not shutdown or role=='Started'):
            (stop.request_stop if shutdown else request_start)()
        target='Stopped' if shutdown else 'Started'; target_rows=[] if shutdown else list(prefix(p))
        for _ in range(12):
            preliminary,fences=configuration(stop.run('cibadmin','--query','--scope','configuration'),craw,p,o)
            if preliminary!=target:
                raise ValueError('Unexpected group role after request')
            if status(q.run('crm_mon','--one-shot','--inactive','--output-as=xml'),p,o,fences)!=target_rows:
                time.sleep(2); continue
            with pub.locked_state(state) as fd:
                if load(fd,confirm)!=(p,l,c,o,craw) or intent_value(fd,journal,expected)!=intent:
                    raise ValueError('Startup plan or journal changed')
                def observe():
                    if not shutdown:
                        return inspect(fd,p,l,c,o,craw,confirm)
                    h,role,ids=shutdown_context(fd,p,o,craw)
                    return h,role,status(q.run('crm_mon','--one-shot','--inactive','--output-as=xml'),p,o,ids)
                now,actual,rows=observe()
                if now!=high or actual!=target:
                    raise ValueError('Unexpected configuration after cluster request')
                if rows==target_rows:
                    if shutdown:
                        stop.stopped_local(o,retired_owner=p['retired_owner']); storage={'stopped':True}
                    else:
                        storage=q.read_owner_storage(o)
                    if observe()!=(high,target,target_rows):
                        raise ValueError('Changed cluster state before receipt')
                    if shutdown:
                        stop.stopped_local(o,retired_owner=p['retired_owner'])
                    elif q.read_owner_storage(o)!=storage:
                        raise ValueError('Changed storage observation')
                    if observe()!=(high,target,target_rows):
                        raise ValueError('Changed cluster state after storage observation')
                    result=b|{'state':f'storage_{action}_observed','resources':target_rows,'storage':storage,**FLAGS}
                    if not shutdown:
                        result['writer_hold_sha256']=layout.prepared_hold_sha(p['layout_plan_sha256'])
                        if p['schema']==2:
                            result['maintenance_application_nologin_observed']=True
                    pub.create(fd,receipt,result); return result
            time.sleep(2)
        raise ValueError('Cluster operation incomplete; preserve intent')


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state',required=True); parser.add_argument('--confirm-plan-sha256'); parser.add_argument('--confirm-renewal-sha256')
    a=parser.add_mutually_exclusive_group(required=True)
    for flag in ('start','reconcile-start','stop','reconcile-stop','verify-postgres-start','renew'):
        a.add_argument('--'+flag,action='store_true')
    args=parser.parse_args(argv)
    def deadline(*_):
        raise TimeoutError('Storage operation deadline')
    signal.signal(signal.SIGALRM,deadline); signal.alarm(180)
    try:
        if args.renew:
            if args.confirm_plan_sha256 is None or args.confirm_renewal_sha256 is None:
                raise ValueError('Exact plan and renewal approvals required')
            print(pub.canonical(renew(args.state,args.confirm_plan_sha256,args.confirm_renewal_sha256)).decode('ascii')); return 0
        if args.confirm_renewal_sha256 is not None:
            raise ValueError('Renewal approval only valid for renewal')
        if args.verify_postgres_start:
            if args.confirm_plan_sha256 is not None:
                raise ValueError('Prestart uses exact durable intent')
            postgres_prestart(args.state); return 0
        if args.confirm_plan_sha256 is None:
            raise ValueError('Exact approval required')
        print(pub.canonical(execute(args.state,args.confirm_plan_sha256,reconcile=args.reconcile_start or args.reconcile_stop,shutdown=args.stop or args.reconcile_stop)).decode('ascii')); return 0
    except Exception:
        print(pub.canonical({'state':'HOLD','reason':'Storage operation refused or incomplete; preserve journal; no writer admission',**FLAGS}).decode('ascii')); return 2
    finally:
        signal.alarm(0)


if __name__=='__main__':
    sys.exit(main())
