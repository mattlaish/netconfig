"""Explicit cluster-managed retirement of the enrolled central resource group.

No start, standby change, force-stop, unmask, fencing, or rejoin. The trusted
platform custodian must exclude concurrent CIB/host administration throughout.
This is a stop request and repeated observation, not independent all-writer
exclusion. Native Pacemaker compatibility is unqualified.
"""
import argparse
import hashlib
from pathlib import Path
import signal
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

from . import r8_cluster_plan as cluster, r8_custody as custody
from . import r8_publish as pub, r8_quarantine as q, r8_transfer as transfer, r8_hold as hold, r8_layout as layout
from .trusted_https import strict_json

PLAN = 'cluster-stop-plan.json'
GROUP = cluster.GROUP
SET_ID = GROUP + '-meta_attributes'
PAIR_ID = SET_ID + '-target-role'
IDS = tuple(GROUP + '-' + s for s in ('custody', 'lvm', 'xfs', 'postgres', 'web'))
FLAGS = transfer.FALSE_AUTHORITY | {'all_writer_exclusion': False}
FIELDS = {'schema', 'cluster_plan_sha256', 'owner_plan_sha256', 'configuration_sha256', 'layout_plan_sha256'}
TOOLS = {'cibadmin': '/usr/sbin/cibadmin', 'crm_resource': '/usr/sbin/crm_resource'}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def parse(raw, confirm, cluster_raw, owner_raw, layout_raw):
    p = strict_json(raw)
    if (not isinstance(confirm, str) or digest(raw) != confirm or not isinstance(p, dict)
            or set(p) != FIELDS or type(p['schema']) is not int or p['schema'] != 1
            or pub.canonical(p) != raw or not all(isinstance(p[k], str) and custody.HEX.fullmatch(p[k])
                       for k in FIELDS - {'schema'})):
        raise ValueError('Exact independently approved cluster stop plan required')
    _, c = layout.parse(layout_raw,p['layout_plan_sha256'],cluster_raw)
    if digest(cluster_raw) != p['cluster_plan_sha256']:
        raise ValueError('Cluster plan differs from approved layout')
    o = q.plan(owner_raw, p['owner_plan_sha256'])
    if o['node'] != o['active_owner'] or any(o[k] != c[k] for k in ('vg_uuid','lv_uuid','mountpoint','postgres_unit')):
        raise ValueError('Stop plan differs from committed owner or cluster plan')
    return p, c, o


def xml(raw):
    if len(raw) > q.LIMIT or b'<!' in raw:
        raise ValueError('Unsupported cluster XML')
    return ET.fromstring(raw)


def fingerprint(element):
    # Canonical parsed configuration, ignoring formatting only; ordering and
    # every attribute/text value remain bound. Reject namespaces/extra group data
    # through the exact group comparison below.
    return digest(ET.canonicalize(ET.tostring(element, encoding='unicode'), strip_text=True).encode())


def configuration(raw, cluster_raw, p):
    """Return (current hash, intended stopped hash, current group target role)."""
    root = xml(raw)
    if root.tag != 'configuration' or len(root.findall('resources')) != 1:
        raise ValueError('Unexpected CIB configuration')
    groups = root.findall('resources/group')
    matches = [g for g in groups if g.get('id') == GROUP]
    if len(matches) != 1:
        raise ValueError('Enrolled group not uniquely present at top level')
    group = matches[0]
    # No ID aliasing, id-ref, alternate rules or duplicate target-role pair.
    ids = [e.get('id') for e in root.iter() if e.get('id') is not None]
    if len(set(ids)) != len(ids):
        raise ValueError('Ambiguous configuration IDs')
    expected = xml(cluster.render(cluster_raw, p['cluster_plan_sha256']))
    pairs = group.findall('meta_attributes/nvpair')
    if len(pairs) != 1 or pairs[0].get('id') != PAIR_ID or pairs[0].get('value') not in ('Started','Stopped'):
        raise ValueError('Unexpected group target role')
    pair = pairs[0]
    role = pair.get('value')
    current = fingerprint(root)
    pair.set('value','Stopped')
    stopped = fingerprint(root)
    # The originally rendered children are Stopped. A future lab profile may
    # have individually set Started; allow only those exact value differences.
    # The independent approval binds the entire original configuration.
    for child in group.findall('primitive'):
        for item in child.findall('meta_attributes/nvpair'):
            if item.get('name') == 'target-role' and item.get('value') in ('Started','Stopped'):
                item.set('value','Stopped')
    if fingerprint(group) != fingerprint(expected):
        raise ValueError('Enrolled group structure or resource parameters differ')
    return current, stopped, role


def status(raw, owner):
    root = xml(raw)
    if root.tag != 'pacemaker-result' or len(root.findall('crm_mon')) != 1:
        raise ValueError('Unexpected cluster status')
    if len(root.findall('status')) != 1 or root.find('status').get('code') != '0':
        raise ValueError('Cluster status failed')
    tree = root.find('crm_mon')
    for name in ('summary','nodes','resources'):
        if len(tree.findall(name)) != 1:
            raise ValueError('Ambiguous cluster status')
    dc = tree.findall('summary/current_dc'); opts = tree.findall('summary/cluster_options')
    if (len(dc) != 1 or any(dc[0].get(k) != 'true' for k in ('present','with_quorum'))
            or len(opts) != 1 or any(opts[0].get(k) != v for k,v in
              {'stonith-enabled':'true','no-quorum-policy':'stop','maintenance-mode':'false'}.items())):
        raise ValueError('Cluster quorum or safety options not established')
    nodes = tree.findall('nodes/node')
    names = [n.get('name') for n in nodes]
    if (not names or None in names or len(set(names)) != len(names) or owner not in names
            or any(any(n.get(k) != v for k,v in {'type':'member','online':'true','standby_onfail':'false',
                     'maintenance':'false','pending':'false','unclean':'false','shutdown':'false'}.items()) for n in nodes)):
        raise ValueError('Require clean online cluster members for stop profile')
    if next(n for n in nodes if n.get('name') == owner).get('standby') != 'false':
        raise ValueError('Committed owner must not be in standby')
    groups = tree.findall('resources/group')
    matched = [g for g in groups if g.get('id') == GROUP]
    if len(matched) != 1 or matched[0].get('managed','true') != 'true':
        raise ValueError('Managed enrolled group status missing')
    resources = matched[0].findall('resource')
    if (len(resources) != len(matched[0]) or [r.get('id') for r in resources] != list(IDS)
            or any(sum(e.get('id') == i for e in tree.findall('resources//resource')) != 1 for i in IDS)):
        raise ValueError('Enrolled resource membership ambiguous')
    running = []
    for r in resources:
        if any(r.get(k) != v for k,v in {'managed':'true','failed':'false','orphaned':'false','blocked':'false'}.items()):
            raise ValueError('Unmanaged, failed or blocked resource')
        if r.get('role') == 'Stopped' and r.get('active') == 'false' and r.get('nodes_running_on') == '0' and not r.findall('node'):
            continue
        if (r.get('role') == 'Started' and r.get('active') == 'true' and r.get('nodes_running_on') == '1'
                and len(r.findall('node')) == 1 and r.find('node').get('name') == owner):
            running.append(r.get('id')); continue
        raise ValueError('Unexpected resource placement or state')
    # Ordered group prefix only. Never assume an inconsistent partially stopped
    # resource chain is safe or try to repair it with direct systemd calls.
    if running != list(IDS[:len(running)]):
        raise ValueError('Unexpected group ordering')
    return running


def run(tool, *args):
    result = subprocess.run([TOOLS[tool], *args], env={'PATH':'/usr/sbin:/usr/bin','LANG':'C','LC_ALL':'C'},
                            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            timeout=15, check=True)
    if len(result.stdout) > q.LIMIT or len(result.stderr) > q.LIMIT:
        raise ValueError('Cluster output exceeds budget')
    return result.stdout


def request_stop():
    # Existing exact group meta nvpair, no --recursive, --force or direct RA.
    run('crm_resource','--resource',GROUP,'--set-parameter','target-role','--meta',
        '--set-name',SET_ID,'--nvpair',PAIR_ID,'--parameter-value','Stopped')


def stopped_units(units):
    for unit in units:
        v = q.read_unit_values(unit)
        if (v.get('Id') != unit or v.get('LoadState') not in ('loaded','masked')
                or v.get('ActiveState') != 'inactive' or v.get('SubState') != 'dead'
                or v.get('ControlGroup') != '' or v.get('Job') not in ('','0')
                or (unit.endswith('.service') and any(v.get(k) != '0' for k in ('MainPID','ControlPID')))):
            raise ValueError('Shipped service is not observed stopped')


def stopped_local(o, *, retired_owner=None):
    # Group status does not prove actual local shutdown. Check shipped services
    # (including unmanaged backup/site) and enrolled LV/mount in PID1 namespace.
    stopped_units((*q.UNITS,o['postgres_unit']))
    q.local_system_id(o)
    lv = q.exact_lv(q.run('lvs','--foreign','--reportformat','json','-o','vg_uuid,lv_uuid,lv_active,vg_sysid'),o)
    allowed=('',o['node']) if retired_owner is None else ('',o['node'],retired_owner)
    if lv.get('lv_active') != 'inactive' or lv.get('vg_sysid') not in allowed:
        raise ValueError('Enrolled LV not inactive on current owner')
    if any((path/'dm/uuid').read_text().strip().startswith(q.dm_id(o)) for path in Path('/sys/block').glob('dm-*')):
        raise ValueError('Enrolled LV still mapped')
    if any(m['target'] == o['mountpoint'] or m['target'].startswith(o['mountpoint']+'/') for m in q.mounts(q.host_mountinfo())):
        raise ValueError('Enrolled mount still present')


def stop(state, confirm, *, reconcile=False):
    if not Path(state).is_absolute():
        raise ValueError('Absolute independent custody directory required')
    with pub.locked_state(state) as fd:
        raw = pub.read_file(fd,PLAN); craw = pub.read_file(fd,cluster.PLAN)
        p,c,o = parse(raw,confirm,craw,pub.read_file(fd,q.OWNER_PLAN),pub.read_file(fd,layout.PLAN))
        if Path(state) != Path(c['state_dir']):
            raise ValueError('Custody directory differs from enrolled plan')
        def observe():
            q.local_node(o)
            high = q.verify_authority(fd,o,owner=True)
            config = configuration(run('cibadmin','--query','--scope','configuration'),craw,p)
            running = status(q.run('crm_mon','--one-shot','--inactive','--output-as=xml'),o['node'])
            if q.verify_authority(fd,o,owner=True) != high:
                raise ValueError('Custody changed during cluster observation')
            return high,config,running
        high,config,running = observe()
        epoch = high['epoch']
        intent_name = f'cluster-stop-intent-{epoch}.json'
        receipt_name = f'cluster-stop-receipt-{epoch}.json'
        if pub.exists(fd,receipt_name):
            raise ValueError('Stop receipt already exists; no new action')
        if any(pub.exists(fd,f'database-retirement-{kind}-{epoch}.json') for kind in ('intent','receipt')):
            raise ValueError('Database retirement already initiated in this custody epoch')
        hold_value = {'schema':1,'state':'prepared_profile_hold','layout_plan_sha256':p['layout_plan_sha256']}
        expected_hold_sha = layout.prepared_hold_sha(p['layout_plan_sha256'])
        if reconcile:
            intent = strict_json(pub.read_file(fd,intent_name,16384,sync=True))
            if (not isinstance(intent,dict) or set(intent) != {'schema','plan_sha256','checkpoint','stopped_configuration_sha256','state','hold_value','hold_sha256'}
                    or type(intent['schema']) is not int or intent['schema'] != 1 or intent['state'] != 'cluster_stop_intent'
                    or intent['plan_sha256'] != confirm or intent['checkpoint'] != high or intent['hold_value'] != hold_value
                    or intent['hold_sha256'] != expected_hold_sha
                    or not isinstance(intent['stopped_configuration_sha256'],str)
                    or not custody.HEX.fullmatch(intent['stopped_configuration_sha256'])):
                raise ValueError('Stop intent differs')
        else:
            if pub.exists(fd,intent_name) or config[0] != p['configuration_sha256'] or config[2] != 'Started' or not running:
                raise ValueError('Expected exact running group; unresolved intent requires read-only reconciliation')
            try:
                hold_sha = hold.observed_sha256()
            except FileNotFoundError:
                hold_sha = expected_hold_sha
            if hold_sha != expected_hold_sha:
                raise ValueError('Unrelated existing writer HOLD')
            intent = {'schema':1,'state':'cluster_stop_intent','plan_sha256':confirm,'checkpoint':high,
                      'stopped_configuration_sha256':config[1],'hold_value':hold_value,'hold_sha256':hold_sha}
            # Non-group shipped writers must be stopped before requesting
            # cluster-managed PostgreSQL/storage teardown. No direct stop.
            stopped_units(tuple(u for u in q.UNITS if u != 'netconfig-web.service'))
            q.local_system_id(o)
            if IDS[2] in running:
                q.read_owner_storage(o)
            if observe() != (high,config,running):
                raise ValueError('Cluster changed before intent')
            pub.create(fd,intent_name,intent)
            if hold.establish(hold_value) != hold_sha or hold.observed_sha256() != hold_sha:
                raise ValueError('Persistent writer HOLD differs before stop')
            if observe() != (high,config,running):
                raise ValueError('Cluster changed before stop request')
            stopped_units(tuple(u for u in q.UNITS if u != 'netconfig-web.service'))
            if hold.observed_sha256() != hold_sha:
                raise ValueError('Persistent writer HOLD changed before stop')
            request_stop()
        # Reuse the existing exact prepared-profile marker; reconciliation
        # must not create or change it.
        hold_sha = intent['hold_sha256']
        if hold.observed_sha256() != hold_sha:
            raise ValueError('Persistent writer HOLD differs')
        target = intent['stopped_configuration_sha256']
        # Bounded wait for native scheduling; no retry of the mutation. A lost
        # reply or incomplete drain retains intent, and explicit reconciliation
        # only observes the exact stopped configuration and stopped resources.
        for _ in range(6):
            now, current, active = observe()
            if now != high or current != (target,target,'Stopped'):
                raise ValueError('Unexpected CIB/custody after stop request')
            if not active:
                stopped_local(o)
                if observe() != (high,current,[]):
                    raise ValueError('Cluster changed after shutdown observation')
                stopped_local(o)
                if observe() != (high,current,[]):
                    raise ValueError('Cluster changed before receipt')
                receipt = {'schema':1,'state':'cluster_group_stopped_observed','plan_sha256':confirm,
                           'checkpoint':high,'configuration_sha256':target,'resources':list(IDS),
                           'local_services_and_storage_stopped_observed':True,**FLAGS}
                if hold.observed_sha256() != hold_sha:
                    raise ValueError('Persistent writer HOLD changed')
                receipt['writer_hold_sha256'] = hold_sha
                pub.create(fd,receipt_name,receipt)
                return receipt
            time.sleep(2)
        raise ValueError('Cluster drain incomplete; preserve intent')



def ensure_maintenance_compatible(fd, high, db_plan, cluster_sha):
    """No DB retirement while this epoch's group-stop outcome is unresolved.

    A completed stop is not maintenance admission: existing independent owner,
    layout, PostgreSQL and unit checks remain mandatory. This function only
    validates the local journal interlock, under the existing custody lock.
    """
    epoch = high['epoch']
    intent_name = f'cluster-stop-intent-{epoch}.json'
    receipt_name = f'cluster-stop-receipt-{epoch}.json'
    present = pub.exists(fd,intent_name), pub.exists(fd,receipt_name)
    if present == (False,False):
        return
    if present != (True,True):
        raise ValueError('Unresolved cluster stop; reconcile before database retirement')
    raw = pub.read_file(fd,PLAN)
    p = strict_json(raw)
    confirm = digest(raw)
    _, _, _ = parse(raw,confirm,pub.read_file(fd,cluster.PLAN),
                    pub.read_file(fd,q.OWNER_PLAN),pub.read_file(fd,layout.PLAN))
    if (p['layout_plan_sha256'] != db_plan['layout_plan_sha256']
            or p['owner_plan_sha256'] != db_plan['owner_plan_sha256']
            or p['cluster_plan_sha256'] != cluster_sha):
        raise ValueError('Cluster stop plan differs from database retirement')
    intent_raw = pub.read_file(fd,intent_name,16384,sync=True)
    intent = strict_json(intent_raw)
    if not isinstance(intent,dict):
        raise ValueError('Invalid cluster stop intent')
    target = intent.get('stopped_configuration_sha256')
    if not isinstance(target,str) or not custody.HEX.fullmatch(target):
        raise ValueError('Invalid stopped configuration digest')
    hold_value = {'schema':1,'state':'prepared_profile_hold','layout_plan_sha256':p['layout_plan_sha256']}
    hold_sha = layout.prepared_hold_sha(p['layout_plan_sha256'])
    expected_intent = {'schema':1,'state':'cluster_stop_intent','plan_sha256':confirm,'checkpoint':high,
                       'stopped_configuration_sha256':target,'hold_value':hold_value,'hold_sha256':hold_sha}
    expected_receipt = {'schema':1,'state':'cluster_group_stopped_observed','plan_sha256':confirm,
                        'checkpoint':high,'configuration_sha256':target,'resources':list(IDS),
                        'local_services_and_storage_stopped_observed':True,'writer_hold_sha256':hold_sha,**FLAGS}
    if (intent_raw != pub.canonical(expected_intent)
            or pub.read_file(fd,receipt_name,16384,sync=True) != pub.canonical(expected_receipt)
            or hold.observed_sha256() != hold_sha):
        raise ValueError('Invalid cluster stop journal; refuse database retirement')

def main(argv=None):
    parser = argparse.ArgumentParser(description='Controlled stop-only enrolled central group; never start or rejoin')
    parser.add_argument('--state',required=True); parser.add_argument('--confirm-plan-sha256',required=True)
    actions = parser.add_mutually_exclusive_group(required=True)
    actions.add_argument('--stop-group',action='store_true'); actions.add_argument('--reconcile-stop',action='store_true')
    a = parser.parse_args(argv)
    def deadline(*_):
        raise TimeoutError('Cluster stop deadline')
    signal.signal(signal.SIGALRM,deadline); signal.alarm(180)
    try:
        print(pub.canonical(stop(a.state,a.confirm_plan_sha256,reconcile=a.reconcile_stop)).decode('ascii'))
        return 0
    except Exception:
        print(pub.canonical({'state':'HOLD',**FLAGS,'reason':'Stop incomplete or uncertain; preserve intent; no automatic retry or activation'}).decode('ascii'))
        return 2
    finally:
        signal.alarm(0)


if __name__ == '__main__':
    sys.exit(main())
