"""Reviewed central Ping/Service and shared SNMP poll admission holds.

Local SQLite controller only. No claim of cross-process/remote quiescence.
Existing claims must drain before approval. No data or alert-state deletion.
"""
import json
from contextlib import contextmanager
import math
import time
import uuid

from . import notification_pauses as notification
from .availability_reports import recovery_binding, _binding
from .site_roster import owner
from .storage_transactions import write_transaction


def local(manager):
    from .db import Database
    return isinstance(getattr(manager, 'db', None), Database) and manager.db.dialect == 'sqlite'


def central(manager):
    """Central Stop-check storage: SQLite, or PostgreSQL with a cluster-wide drain.

    Site Stop-check and other callers of local() stay SQLite-only.
    """
    from .db import Database
    return isinstance(getattr(manager, 'db', None), Database) and manager.db.dialect in {'sqlite', 'postgres'}


@contextmanager
def _drained(manager, devices):
    """On PostgreSQL hold every device's cluster-wide monitor claim.

    Every running central check holds this claim on any node, so failing to
    take it means a check has not drained. A check admitted later re-reads
    holds after taking the claim, so it sees the new hold.
    """
    receipts = []
    try:
        if getattr(manager.db, 'dialect', 'sqlite') == 'postgres':
            for device in sorted(set(devices)):
                receipt = manager.db.acquire_monitor_device(device)
                if receipt is None:
                    raise ValueError('Existing check has not drained; retry after completion.')
                receipts.append(receipt)
        yield
    finally:
        for receipt in receipts:
            try:
                manager.db.release_monitor_device(receipt)
            except Exception:
                pass


def _device(manager, device):
    dev = manager.inv.get(device)
    if not dev or not dev['enabled'] or owner(manager.db.conn, device):
        return None
    return dev


def _clock(now):
    now = time.time() if now is None else now
    if type(now) not in (float,int) or not math.isfinite(now) or now < 0:
        raise ValueError('Invalid hold clock.')
    return now


# Existing central SNMP polling is one indivisible System/Interface/Vendor
# acquisition, including the derived topology work. No credential or new probe.
SNMP_BUNDLE_KEY = 'central-snmp-bundle'


def snmp_bundle(dev):
    if dev.get('snmp_version'):
        return {'key': SNMP_BUNDLE_KEY, 'kind': 'snmp-bundle',
                'target': 'System / Interface / Vendor / derived topology (shared poll)'}
    return None


def preview(manager, device):
    if not central(manager):
        raise ValueError('Stop-check requires SQLite or PostgreSQL storage.')
    dev = _device(manager,device)
    if not dev:
        raise ValueError('Choose an enabled central device.')
    jobs = saved_jobs(manager,dev)
    if not jobs:
        raise ValueError('No enabled saved central monitoring jobs.')
    # Stop-check is independent of materialized notification Sensor identities.
    # Preserve the previous review for devices with Ping/Service Sensors; a
    # SNMP-only device may have no such Sensor yet. The bundle itself is reviewed.
    if snmp_bundle(dev):
        from .workspaces import enabled
        if not enabled(manager.settings,'alerts'):
            raise ValueError('Alerts workspace is off.')
        types=tuple(sorted(notification.SUPPORTED))
        count=manager.db.conn.execute(
            'SELECT COUNT(*) AS n FROM channel_sensors WHERE device=? AND sensor_type IN ('+
            ','.join('?' for _ in types)+')',(device,*types)).fetchone()['n']
        members=notification.preview(manager,'device',device,legacy=True)['members'] if count else []
    else:
        members=notification.preview(manager,'device',device,legacy=True)['members']
    return {'device':device,'binding':recovery_binding(device,dev),
            'incarnation':_binding(device,dev['host'],dev['created']),
            'members':members,
            'jobs':sorted(({'key':j['key'],'kind':j['kind'],'target':j['target']} for j in jobs),key=lambda j:j['key'])}


def active(manager, device, now=None, *, key=None):
    if not central(manager):
        return None
    now = _clock(now)
    rows = manager.db.conn.execute(
        'SELECT batch,binding,end_ts,incarnation FROM monitor_stop_holds WHERE device=? AND start_ts<=? AND end_ts>? AND (cancelled_ts IS NULL OR cancelled_ts>?) ORDER BY end_ts DESC,batch',
        (device,now,now,now)).fetchall()
    scoped=[] if key is None else _scoped_rows(manager,device,now,key)
    if not rows and not scoped:
        return None
    dev=_device(manager,device)
    if not dev:
        return None
    incarnation=_binding(device,dev['host'],dev['created'])
    # A replacement or reassigned remote target must never inherit a hold.
    held=next((dict(row) for row in rows if row['incarnation']==incarnation),None)
    if held or key is None:
        return held
    binding=recovery_binding(device,dev)
    keys={j['key'] for j in saved_jobs(manager,dev)} if key=='*' else {key}
    return next((dict(r) for r in scoped if r['binding']==binding and r['job_key'] in keys),None)


def pause(manager, approved, minutes, reason, actor, *, now=None):
    if (type(minutes) is not int or minutes not in notification.DURATIONS or
            not isinstance(reason,str) or not reason.strip() or len(reason)>500 or '\\x00' in reason):
        raise ValueError('Choose a quick duration and a nonempty reason (max 500 characters).')
    if not central(manager):
        raise ValueError('Stop-check requires SQLite or PostgreSQL storage.')
    from .monitor_schedule import _claims
    lock, claims = _claims(manager)
    from .monitor_claims import guard
    with lock, guard(manager,approved["device"],"*"), _drained(manager,[approved["device"]]):
        if any(d==approved['device'] for d,k in claims):
            raise ValueError('Existing check has not drained; retry after completion.')
        now = _clock(now)
        with write_transaction(manager.db.conn):
            if preview(manager,approved['device']) != approved:
                raise ValueError('Scope changed; review again.')
            if active(manager,approved['device'],now,key='*'):
                raise ValueError('Resume the existing hold before creating another.')
            count=manager.db.conn.execute(
                'SELECT COUNT(*) AS n FROM monitor_stop_holds WHERE start_ts<=? AND end_ts>? AND cancelled_ts IS NULL',
                (now,now)).fetchone()['n']
            if count>=notification.MAX_ACTIVE:
                raise ValueError('Active Stop-check hold budget exceeded.')
            batch=uuid.uuid4().hex
            manager.db.conn.execute(
                'INSERT INTO monitor_stop_holds(batch,device,binding,incarnation,start_ts,end_ts,reason,actor) VALUES(?,?,?,?,?,?,?,?)',
                (batch,approved['device'],approved['binding'],approved['incarnation'],now,now+minutes*60,reason.strip(),str(actor)[:128]))
            manager.db.audit(actor,'monitor_stop_hold',batch,json.dumps({
                'device':approved['device'],'binding':approved['binding'],'incarnation':approved['incarnation'],
                'members':[m['id'] for m in approved['members']],
                'job_keys':[j['key'] for j in approved['jobs']],
                'start':now,'end':now+minutes*60,'reason':reason.strip()
            },sort_keys=True))
            return batch


def resume(manager, device, batch, actor, *, now=None):
    if not central(manager):
        raise ValueError('Stop-check requires SQLite or PostgreSQL storage.')
    now=_clock(now)
    from .monitor_schedule import _claims
    lock,_ = _claims(manager)
    with lock, write_transaction(manager.db.conn):
        cur=manager.db.conn.execute(
            'UPDATE monitor_stop_holds SET cancelled_ts=?,cancelled_by=? WHERE device=? AND batch=? AND start_ts<=? AND end_ts>? AND cancelled_ts IS NULL',
            (now,str(actor)[:128],device,batch,now,now))
        if cur.rowcount!=1:
            raise ValueError('No matching active stop-check hold.')
        manager.db.audit(actor,'monitor_stop_resume',batch,device)


def history(manager, device):
    if not central(manager):
        return []
    return [dict(r) for r in manager.db.conn.execute(
        'SELECT * FROM monitor_stop_holds WHERE device=? ORDER BY CASE WHEN cancelled_ts IS NULL AND end_ts>? THEN 0 ELSE 1 END,start_ts DESC,batch LIMIT 101',
        (device,time.time())).fetchall()]


def continuity_marker(manager, device, binding, observed_at, *, key=None):
    """Separate agreeing-pair identity across a recorded hold, not SLA credit.

    A scheduled hold alone is not proof of uninterrupted absence of checks.
    Historical periods are left Unknown rather than excluded.
    """
    if not central(manager):
        return ''
    row=manager.db.conn.execute(
        'SELECT batch FROM monitor_stop_holds WHERE device=? AND binding=? AND start_ts<=? ORDER BY start_ts DESC,batch LIMIT 1',
        (device,binding,observed_at)).fetchone()
    marker=row['batch'] if row else ''
    if key is not None:
        scoped=manager.db.conn.execute('SELECT batch FROM monitor_scoped_stop_holds WHERE device=? AND job_key=? AND binding=? AND start_ts<=? ORDER BY start_ts DESC,batch LIMIT 1', (device,key,binding,observed_at)).fetchone()
        if scoped:
            marker += ':'+scoped['batch']
    return marker


def recovery_boundary(manager, device, observed_at, now=None, *, key=None):
    """Most recent applicable completed hold still awaiting a newer sample."""
    if not central(manager):
        return None
    now=_clock(now)
    if active(manager,device,now,key=key):
        return None
    dev=_device(manager,device)
    if not dev:
        return None
    conn=manager.db.conn
    row=conn.execute(
        'SELECT batch,start_ts,end_ts,cancelled_ts FROM monitor_stop_holds WHERE device=? AND incarnation=? AND start_ts<=? ORDER BY start_ts DESC,batch LIMIT 1',
        (device,_binding(device,dev['host'],dev['created']),now)).fetchone()
    scoped=None
    if key is not None:
        scoped=conn.execute('SELECT batch,start_ts,end_ts,cancelled_ts FROM monitor_scoped_stop_holds WHERE device=? AND job_key=? AND binding=? AND start_ts<=? ORDER BY start_ts DESC,batch LIMIT 1',(device,key,recovery_binding(device,dev),now)).fetchone()
    boundaries=[]
    for entry in (row,scoped):
        if entry:
            end=min(entry['end_ts'],entry['cancelled_ts'] if entry['cancelled_ts'] is not None else entry['end_ts'])
            if end<=now and observed_at<=end:
                boundaries.append((end,entry['batch']))
    if boundaries:
        end,batch=max(boundaries)
        return {'batch':batch,'recovery_after':end}
    return None


def presentation(manager, device, observed_at, now=None, *, key=None):
    """Central current-state overlay; no historical observation is mutated."""
    if not central(manager):
        return None
    now=_clock(now)
    if active(manager,device,now,key=key):
        return 'paused'
    if recovery_boundary(manager,device,observed_at,now,key=key):
        return 'unknown'
    return None


# Exact saved acquisition snapshots. The HTTP/TLS pair is one indivisible job.
# No remote authority or automatic Group membership expansion.
def saved_jobs(manager, dev):
    from .monitor_schedule import jobs_for
    from .ping_monitor import job_for
    jobs=jobs_for(dev)
    if manager.ping.active(dev['name']):
        jobs.append(job_for(dev,manager.ping.config(dev['name'])))
    bundle=snmp_bundle(dev)
    if bundle:
        jobs.append(bundle)
    return jobs


def sensor_job(manager, dev, kind, resource):
    from .service_channels import PARENTS, ALIASES
    if kind=='network.ping':
        target=('ping','icmp')
    else:
        parent=ALIASES.get(kind)
        adapter=next((k for k,v in PARENTS.items() if v==parent),None)
        target=('http' if adapter=='tls' else adapter,resource)
    return next((j for j in saved_jobs(manager,dev) if (j['kind'],j['target'])==target),None)


def scoped_preview(manager, scope, target):
    if not central(manager):
        raise ValueError('Stop-check requires SQLite or PostgreSQL storage.')
    if scope=='sensor':
        item=manager.channels.get(target)
        dev=_device(manager,item['device']) if item else None
        job=sensor_job(manager,dev,item['sensor_type'],item['resource']) if dev else None
        if not job:
            # Checked first so a Site-assigned or unsupported Sensor gets this
            # reason rather than a generic alert-identity refusal.
            raise ValueError('Choose a Sensor with a saved central Ping/Service job.')
        notification.preview(manager,scope,target,legacy=True)
        pairs=[(dev,job)]
    elif scope=='group':
        devices=manager.inv.group_members(target)
        if not devices or len(devices)>notification.MAX_MEMBERS:
            raise ValueError('Choose a nonempty group of at most 128 enabled central devices.')
        pairs=[]
        for name in devices:
            dev=_device(manager,name)
            jobs=saved_jobs(manager,dev) if dev else []
            if not jobs:
                raise ValueError('All group members must have enabled saved central monitoring jobs; remote and unsupported members are refused.')
            pairs.extend((dev,j) for j in jobs)
            if len(pairs)>notification.MAX_MEMBERS:
                raise ValueError('Group Stop-check exceeds 128 saved jobs.')
    else:
        raise ValueError('Choose Sensor or Group.')
    jobs=[{'device':d['name'],'key':j['key'],'kind':j['kind'],'target':j['target'],
           'binding':recovery_binding(d['name'],d)} for d,j in pairs]
    return {'scope':scope,'target':target,'jobs':sorted(jobs,key=lambda j:(j['device'],j['key']))}


def _scoped_rows(manager,device,now,key='*'):
    query='SELECT batch,binding,end_ts,job_key FROM monitor_scoped_stop_holds WHERE device=? AND start_ts<=? AND end_ts>? AND (cancelled_ts IS NULL OR cancelled_ts>?)'
    args=(device,now,now,now)
    if key!='*':
        query+=' AND job_key=?';args+=(key,)
    return manager.db.conn.execute(query+' ORDER BY end_ts DESC,batch',args).fetchall()


def blocked_keys(manager,device,keys,now=None):
    """Read once per device for scheduler filtering; admission is rechecked."""
    if not central(manager):
        return set()
    now=_clock(now)
    if active(manager,device,now):
        return set(keys)
    rows=_scoped_rows(manager,device,now)
    if not rows:
        return set()
    dev=_device(manager,device)
    if not dev:
        return set()
    binding=recovery_binding(device,dev)
    return set(keys)&{r['job_key'] for r in rows if r['binding']==binding}


def scoped_pause(manager, approved, minutes, reason, actor, *, now=None):
    if not central(manager):
        raise ValueError('Stop-check requires SQLite or PostgreSQL storage.')
    if type(minutes) is not int or minutes not in notification.DURATIONS or not isinstance(reason,str) or not reason.strip() or len(reason)>500 or '\x00' in reason:
        raise ValueError('Choose a quick duration and a nonempty reason (max 500 characters).')
    from .monitor_schedule import _claims
    lock,claims=_claims(manager)
    from contextlib import ExitStack
    from .monitor_claims import guard
    with lock, ExitStack() as stack, _drained(manager,[j['device'] for j in approved.get('jobs',())]), write_transaction(manager.db.conn):
        now=_clock(now)
        current=scoped_preview(manager,approved['scope'],approved['target'])
        if current!=approved:
            raise ValueError('Scope changed; review again.')
        for j in current['jobs']:
            if any(d==j['device'] and k in ('*',j['key']) for d,k in claims):
                raise ValueError('Existing check has not drained; retry after completion.')
            stack.enter_context(guard(manager,j['device'],j['key']))
            if active(manager,j['device'],now,key=j['key']):
                raise ValueError('Resume existing overlapping holds first.')
        count=manager.db.conn.execute('SELECT COUNT(*) AS n FROM monitor_scoped_stop_holds WHERE start_ts<=? AND end_ts>? AND cancelled_ts IS NULL',(now,now)).fetchone()['n']
        if count+len(current['jobs'])>notification.MAX_ACTIVE:
            raise ValueError('Active scoped Stop-check budget exceeded.')
        batch=uuid.uuid4().hex
        for j in current['jobs']:
            manager.db.conn.execute('INSERT INTO monitor_scoped_stop_holds(batch,scope,target,device,job_key,binding,start_ts,end_ts,reason,actor) VALUES(?,?,?,?,?,?,?,?,?,?)',(batch,current['scope'],current['target'],j['device'],j['key'],j['binding'],now,now+minutes*60,reason.strip(),str(actor)[:128]))
        manager.db.audit(actor,'monitor_scoped_stop_hold',batch,json.dumps({**current,'start':now,'end':now+minutes*60,'reason':reason.strip()},sort_keys=True))
        return batch


def scoped_resume(manager,scope,target,batch,actor,*,now=None):
    if not central(manager):
        raise ValueError('Stop-check requires SQLite or PostgreSQL storage.')
    from .monitor_schedule import _claims
    lock,_=_claims(manager)
    with lock,write_transaction(manager.db.conn):
        now=_clock(now)
        cur=manager.db.conn.execute('UPDATE monitor_scoped_stop_holds SET cancelled_ts=?,cancelled_by=? WHERE scope=? AND target=? AND batch=? AND start_ts<=? AND end_ts>? AND cancelled_ts IS NULL',(now,str(actor)[:128],scope,target,batch,now,now))
        if not cur.rowcount:
            raise ValueError('No matching active scoped Stop-check batch.')
        manager.db.audit(actor,'monitor_scoped_stop_resume',batch,json.dumps({'scope':scope,'target':target}))


def scoped_history(manager,scope,target):
    if not central(manager):
        return []
    return [dict(r) for r in manager.db.conn.execute('SELECT batch,scope,target,start_ts,end_ts,reason,actor,cancelled_ts,cancelled_by,COUNT(*) AS jobs FROM monitor_scoped_stop_holds WHERE scope=? AND target=? GROUP BY batch,scope,target,start_ts,end_ts,reason,actor,cancelled_ts,cancelled_by ORDER BY start_ts DESC,batch LIMIT 101',(scope,target)).fetchall()]
