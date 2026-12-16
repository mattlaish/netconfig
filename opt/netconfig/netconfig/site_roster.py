"""Administrative site roster checkpoints, not proof of physical identity.

Capture complete membership under the SITE-04 write fence. No credentials,
current inventory fallback, or synthetic pre-upgrade history.
"""
import json
import time
import uuid
from . import site_snmp_controller as site

MAX_CHECKPOINTS = 4096
MAX_BODY = 256 * 1024
MAX_SITE_BYTES = 64 * 1024 * 1024


def ensure_schema(conn):
    conn.execute('CREATE TABLE IF NOT EXISTS site_roster_ids (device TEXT PRIMARY KEY, managed_id TEXT NOT NULL UNIQUE)')
    conn.execute('CREATE TABLE IF NOT EXISTS site_roster_checkpoints (site TEXT NOT NULL, revision BIGINT NOT NULL, recorded_at DOUBLE PRECISION NOT NULL, reason TEXT NOT NULL, body TEXT NOT NULL, PRIMARY KEY(site,revision))')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_site_roster_time ON site_roster_checkpoints(site,recorded_at,revision)')


def ready(conn):
    return site.table_present(conn, 'site_roster_checkpoints')


def owner(conn, name):
    if not site.table_present(conn, 'site_device_assignments'):
        return None
    row = conn.execute('SELECT site FROM site_device_assignments WHERE device=?', (name,)).fetchone()
    return row['site'] if row else None


def managed_id(conn, name):
    row = conn.execute('SELECT managed_id FROM site_roster_ids WHERE device=?', (name,)).fetchone()
    if row:
        return row['managed_id']
    value = uuid.uuid4().hex
    conn.execute('INSERT INTO site_roster_ids(device,managed_id) VALUES(?,?)', (name,value))
    return value


def recording_enabled(conn):
    if not ready(conn):
        return False
    if getattr(conn,'dialect','sqlite')!='postgres':
        return True
    from .site_contract import fence_ready
    if fence_ready(conn):
        return True
    if conn.execute('SELECT 1 FROM site_roster_checkpoints LIMIT 1').fetchone():
        raise RuntimeError('SITE-04 roster guard is missing or changed; refuse lifecycle mutation')
    return False


def capture(conn, site_id, reason):
    if not recording_enabled(conn):
        return
    if not conn._transaction_depth:
        raise RuntimeError('Roster capture requires the owning transaction')
    rows = conn.execute('SELECT d.name,d.host,d.platform,d.device_type,d.enabled FROM site_device_assignments a JOIN devices d ON d.name=a.device WHERE a.site=? ORDER BY d.name', (site_id,)).fetchall()
    members = [dict(name=r['name'],host=r['host'],platform=r['platform'],device_type=r['device_type'],enabled=bool(r['enabled']),managed_id=managed_id(conn,r['name'])) for r in rows]
    if len(members)>100:
        raise ValueError('Site roster exceeds membership limit')
    collector=conn.execute('SELECT generation,enabled FROM site_collectors WHERE site=?',(site_id,)).fetchone()
    if not collector:
        return
    previous=conn.execute('SELECT revision,recorded_at,body FROM site_roster_checkpoints WHERE site=? ORDER BY revision DESC LIMIT 1',(site_id,)).fetchone()
    prior=json.loads(previous['body']) if previous else {}
    base=dict(members=members,generation=collector['generation'],enabled=bool(collector['enabled']))
    def without_since(member):
        return {k:v for k,v in member.items() if k!='member_since'}
    comparable={k:prior.get(k) for k in ('generation','enabled')}
    comparable['members']=[without_since(m) for m in prior.get('members',[])]
    if previous and comparable==base:
        return
    now=float(conn.execute('SELECT EXTRACT(EPOCH FROM clock_timestamp()) AS now').fetchone()['now']) if getattr(conn,'dialect','sqlite')=='postgres' else time.time()
    if previous and now<=previous['recorded_at']:
        raise RuntimeError('Roster clock did not advance; retry without changing membership')
    earlier={m['managed_id']:m for m in prior.get('members',[])}
    for member in members:
        old=earlier.get(member['managed_id'],{})
        continuity=(reason!='baseline' and prior.get('generation')==base['generation'] and prior.get('enabled')==base['enabled'] and without_since(old)==member)
        member['member_since']=old.get('member_since',now) if continuity else now
    # Route admission is separate from administrative membership continuity.
    if 'route_admission' in prior:
        base['route_admission']={m['name']:prior['route_admission'][m['name']] for m in members
            if m['name'] in prior['route_admission'] and m['member_since']!=now}
    if 'component_admission' in prior:
        base['component_admission']={m['name']:prior['component_admission'][m['name']] for m in members
            if m['name'] in prior['component_admission'] and m['member_since']!=now}
    store_checkpoint(conn,site_id,reason,previous,base,now)

def store_checkpoint(conn,site_id,reason,previous,base,now):
    body=json.dumps(base,ensure_ascii=True,sort_keys=True,separators=(',',':'))
    if len(body.encode('utf-8'))>MAX_BODY:
        raise ValueError('Site roster checkpoint exceeds size limit')
    rev=previous['revision']+1 if previous else 1
    conn.execute('INSERT INTO site_roster_checkpoints(site,revision,recorded_at,reason,body) VALUES(?,?,?,?,?)',(site_id,rev,now,reason,body))
    # Preserve the most recent checkpoint; a missing earlier checkpoint is
    # explicitly unavailable, not an empty or reconstructed roster.
    conn.execute('DELETE FROM site_roster_checkpoints WHERE site=? AND revision<=?',(site_id,rev-MAX_CHECKPOINTS))
    for row in conn.execute('SELECT revision,total FROM (SELECT revision,SUM(LENGTH(body)) OVER (ORDER BY revision DESC ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS total FROM site_roster_checkpoints WHERE site=?) bounded WHERE total>?',(site_id,MAX_SITE_BYTES)).fetchall():
        if row['revision']!=rev:
            conn.execute('DELETE FROM site_roster_checkpoints WHERE site=? AND revision=?',(site_id,row['revision']))


def record_route_admission(conn, site_id, jobs, *, update_routes=True):
    """Checkpoint the actual issued route scope set, not Vault edits.

    No credentials, no synthetic earlier history. A capability/budget-limited
    assignment is evidence of admission only, not the full configured VRF set.
    """
    if not conn._transaction_depth:
        raise RuntimeError('Route admission requires the owning transaction')
    if getattr(conn,'dialect','sqlite')=='postgres':
        # Admission and the shared inventory use the same lock before reading.
        site.pg_fence(conn)
        if conn.execute('SHOW transaction_isolation').fetchone()['transaction_isolation'] != 'read committed':
            raise RuntimeError('Resource admission requires PostgreSQL read committed isolation')
    if not recording_enabled(conn):
        return
    previous=conn.execute('SELECT revision,recorded_at,body FROM site_roster_checkpoints WHERE site=? ORDER BY revision DESC LIMIT 1',(site_id,)).fetchone()
    if not previous:
        return
    body=json.loads(previous['body']); prior=body.get('route_admission',{})
    now=float(conn.execute('SELECT EXTRACT(EPOCH FROM clock_timestamp()) AS now').fetchone()['now']) if getattr(conn,'dialect','sqlite')=='postgres' else time.time()
    admitted={m['name']:[] for m in body['members'] if m['enabled']}
    for job in jobs:
        if job.get('kind')!='snmp' or job.get('target') not in {'routes','route_neighbors'} or job['device'] not in admitted:
            continue
        scope=job.get('route_scope',{})
        entry=dict(target=job['target'],context_name=scope.get('context_name',''),vrf_label=scope.get('vrf_label',''),job_key=job['key'])
        old=next((x for x in prior.get(job['device'],[]) if all(x.get(k)==v for k,v in entry.items())),None)
        entry['since']=old['since'] if old else now
        admitted[job['device']].append(entry)
    for entries in admitted.values():
        entries.sort(key=lambda x:(x['target'],x['context_name']))
    from . import site04_durable_components as components
    component_prior=body.get('component_admission',{})
    component_jobs={m['name']:[] for m in body['members'] if m['enabled']}
    track=bool(component_prior) or any(components.enabled(conn,c) for c in components.CATEGORIES)
    if track:
        for job in jobs:
            cat=job.get('target')
            if cat not in components.CATEGORIES or job.get('kind')!='snmp' or job['device'] not in component_jobs or not components.enabled(conn,cat) or job.get(components.flag(cat)) is not True:
                continue
            entry=dict(target=cat,job_key=job['key'])
            old=next((x for x in component_prior.get(job['device'],[]) if all(x.get(k)==v for k,v in entry.items())),None)
            entry['since']=old['since'] if old else now
            component_jobs[job['device']].append(entry)
        for entries in component_jobs.values():
            entries.sort(key=lambda x:x['target'])
    route_changed=update_routes and ('route_admission' not in body or prior!=admitted)
    if not route_changed and (not track or component_prior==component_jobs):
        return
    if now<=previous['recorded_at']:
        raise RuntimeError('Route admission clock did not advance')
    if update_routes:
        body['route_admission']=admitted
    if track:
        body['component_admission']=component_jobs
    store_checkpoint(conn,site_id,'route_admission',previous,body,now)


def as_of(conn, site_id, when):
    if not ready(conn):
        return dict(state='missing',members=[])
    if getattr(conn,'dialect','sqlite')=='postgres':
        from .site_contract import fence_ready
        if not fence_ready(conn):
            return dict(state='contract_unavailable',members=[])
    row=conn.execute('SELECT revision,recorded_at,reason,body FROM site_roster_checkpoints WHERE site=? AND recorded_at<=? ORDER BY revision DESC LIMIT 1',(site_id,when)).fetchone()
    if not row:
        return dict(state='missing',members=[])
    result=json.loads(row['body'])
    return dict(result,state='administrative_checkpoint',revision=row['revision'],recorded_at=row['recorded_at'],reason=row['reason'])


def inventory_changed(conn, method, old_name, new_name, prior_site):
    if method=='rename':
        conn.execute('UPDATE site_roster_ids SET device=? WHERE device=?',(new_name,old_name))
    elif method=='delete':
        conn.execute('DELETE FROM site_roster_ids WHERE device=?',(old_name,))
        if prior_site:
            # Do not leave a deleted name implicitly assigned on re-creation.
            conn.execute('DELETE FROM site_device_assignments WHERE device=?',(old_name,))
    if prior_site:
        capture(conn,prior_site,method)
    current=owner(conn,new_name)
    if current and current!=prior_site:
        capture(conn,current,method)


def job_membership(conn, site_id, generation, name):
    """Only a complete committed roster checkpoint can authorize a new job."""
    row=conn.execute('SELECT body FROM site_roster_checkpoints WHERE site=? ORDER BY revision DESC LIMIT 1',(site_id,)).fetchone() if ready(conn) else None
    if not row:
        return None
    roster=json.loads(row['body'])
    if not roster['enabled'] or roster['generation']!=generation:
        return None
    return next((m for m in roster['members'] if m['name']==name and m['enabled']),None)
