"""Explicit central Service cadence and Link notification quiet period inheritance; no credential or Site authority.

Ordinary groups may overlap. A device has at most one chosen policy parent.
A reviewed edit never changes existing group membership or device credentials.
"""
from __future__ import annotations

import hashlib
import json
from .optional_features import enabled, require
from .site_snmp_controller import write_transaction

MAX_GROUPS = 250
MAX_DEVICES = 2000
MAX_DEPTH = 8
MAX_CHANGES = 100
_UNCHANGED = object()

def _delay(value):
    if value is not None and (type(value) is not int or not 0 <= value <= 300):
        raise ValueError("Link quiet period must be blank (inherit) or 0–300 seconds.")
    return value


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode()).hexdigest()


def _interval(value):
    if value is not None and (type(value) is not int or not 10 <= value <= 86400):
        raise ValueError('Interval must be blank (inherit) or 10–86400 seconds.')
    return value


def _snapshot(manager):
    conn = manager.db.conn
    groups = {r['name']:r['created'] for r in conn.execute('SELECT name,created FROM groups LIMIT 251').fetchall()}
    devices = {r['name']:dict(host=r['host'],created=r['created'],enabled=bool(r['enabled'])) for r in conn.execute('SELECT name,host,created,enabled FROM devices LIMIT 2001').fetchall()}
    if len(groups) > MAX_GROUPS or len(devices) > MAX_DEVICES:
        raise ValueError('Policy inheritance inventory exceeds supported budget.')
    members = {(r['group_name'], r['device_name']) for r in conn.execute('SELECT group_name,device_name FROM group_members LIMIT 20001').fetchall()}
    if len(members)>20000:
        raise ValueError('Policy membership budget exceeded.')
    from .site_snmp_controller import table_present
    remote = sorted(r['device'] for r in conn.execute('SELECT device FROM site_device_assignments').fetchall()) if table_present(conn,'site_device_assignments') else []
    gp = {r['name']: [r['parent_name'], r['interval_seconds'], r['link_delay_seconds']] for r in conn.execute('SELECT * FROM monitor_group_policies').fetchall()}
    dp = {r['device']: [r['group_name'], r['interval_seconds'], r['link_delay_seconds']] for r in conn.execute('SELECT * FROM monitor_device_policies').fetchall()}
    return {'groups': sorted(groups), 'devices': sorted(devices), 'members': sorted(members),
            'gp': gp, 'dp': dp, 'remote': remote, 'group_identity':groups, 'device_identity':devices, 'default': int(manager.settings.get('monitor_poll_interval') or 0),
            'link_default': max(0,min(300,int(manager.settings.get('interface_flap_notification_delay_seconds') or 0)))}


def _validate(state):
    groups, devices, members = set(state['groups']), set(state['devices']), set(map(tuple,state['members']))
    gp, dp = state['gp'], state['dp']
    for name, (parent, seconds, delay) in gp.items():
        _interval(seconds)
        _delay(delay)
        if name not in groups or parent and parent not in groups:
            raise ValueError('Policy group or parent no longer exists.')
        seen = {name}
        while parent:
            if parent in seen or len(seen) >= MAX_DEPTH:
                raise ValueError('Policy hierarchy cycle or depth limit.')
            seen.add(parent)
            parent = gp.get(parent, ['', None, None])[0]
    for device, (group, seconds, delay) in dp.items():
        _interval(seconds)
        _delay(delay)
        if device not in devices or group and (group not in groups or (group,device) not in members):
            raise ValueError('Device policy parent must be an existing direct group membership.')


def _resolve(state, device, *, dormant=False):
    default = state['default']
    if device in state['remote']:
        return {'seconds':default, 'source':'site-managed (not inherited)'}
    if default <= 0 and not dormant:
        return {'seconds': 0, 'source': 'global (background off)'}
    group, seconds, _ = state['dp'].get(device, ['',None,None])
    if seconds is not None:
        return {'seconds': seconds, 'source': 'device:'+device}
    while group:
        parent, seconds, _ = state['gp'].get(group, ['', None, None])
        if seconds is not None:
            return {'seconds': seconds, 'source': 'group:'+group}
        group = parent
    return {'seconds': default, 'source': 'global'}


def effective_map(manager, *, include_link=False):
    """Read once per central scheduler tick. Disabled means legacy behavior."""
    if not enabled(manager,'policy_inheritance'):
        return {}
    from .topology_snapshot import snapshot
    with snapshot(manager.db.conn):
        state = _snapshot(manager)
        _validate(state)
        return {d:dict(_resolve(state,d), link=_resolve_delay(state,d)) if include_link else _resolve(state,d) for d in state['devices']}


def effective(manager, device):
    return _effective_field(manager, device, field='interval_seconds')


def effective_link_delay(manager, device):
    return _effective_field(manager, device, field='link_delay_seconds')


def _effective_field(manager, device, *, field):
    is_interval = field == 'interval_seconds'
    default = (int(manager.settings.get('monitor_poll_interval') or 0) if is_interval else
               max(0,min(300,int(manager.settings.get('interface_flap_notification_delay_seconds') or 0))))
    validate = _interval if is_interval else _delay
    # Site service cadence and Ping profiles keep their original authority.
    from .site_roster import owner
    if not enabled(manager,'policy_inheritance'):
        return {'seconds':default,'source':'global'}
    # Hot read path: at most one device and eight group rows, not a fleet scan.
    from .topology_snapshot import snapshot
    conn = manager.db.conn
    with snapshot(conn):
        if owner(conn, device):
            return {'seconds':default,'source':'site-managed (not inherited)'}
        if is_interval and default <= 0:
            return {'seconds':0,'source':'global (background off)'}
        row = conn.execute('SELECT * FROM monitor_device_policies WHERE device=?',(device,)).fetchone()
        if not row:
            return {'seconds':default,'source':'global'}
        group,seconds = row['group_name'],validate(row[field])
        if group and not conn.execute('SELECT 1 FROM group_members WHERE group_name=? AND device_name=?',(group,device)).fetchone():
            raise ValueError('Missing policy membership.')
        if seconds is not None:
            return {'seconds':seconds,'source':'device:'+device}
        seen = set()
        while group:
            if group in seen or len(seen)>=MAX_DEPTH or not conn.execute('SELECT 1 FROM groups WHERE name=?',(group,)).fetchone():
                raise ValueError('Invalid policy hierarchy.')
            seen.add(group)
            row=conn.execute('SELECT * FROM monitor_group_policies WHERE name=?',(group,)).fetchone()
            if not row:
                break
            seconds=validate(row[field])
            if seconds is not None:
                return {'seconds':seconds,'source':'group:'+group}
            group=row['parent_name']
        return {'seconds':default,'source':'global'}


def _resolve_delay(state, device):
    if device in state['remote']:
        return {'seconds':state['link_default'], 'source':'site-managed (not inherited)'}
    group, _, value = state['dp'].get(device, ['',None,None])
    if value is not None:
        return {'seconds':value, 'source':'device:'+device}
    while group:
        group_name = group
        group, _, value = state['gp'].get(group, ['',None,None])
        if value is not None:
            return {'seconds':value,'source':'group:'+group_name}
    return {'seconds':state['link_default'],'source':'global'}


def _preview(manager, kind, name, parent, seconds, link_delay=_UNCHANGED):
    require(manager,'policy_inheritance')
    before = _snapshot(manager)
    _validate(before)
    after = json.loads(json.dumps(before))
    if kind not in {'group','device'}:
        raise ValueError('Invalid policy scope.')
    key = 'gp' if kind == 'group' else 'dp'
    if name not in after['groups' if kind=='group' else 'devices']:
        raise ValueError('Policy target no longer exists.')
    prior = before[key].get(name, ['',None,None])
    if parent is _UNCHANGED:
        parent = prior[0]
    if seconds is _UNCHANGED:
        seconds = prior[1]
    if link_delay is _UNCHANGED:
        link_delay = prior[2]
    _interval(seconds)
    _delay(link_delay)
    if parent or seconds is not None or link_delay is not None:
        after[key][name] = [parent, seconds, link_delay]
    else:
        after[key].pop(name,None)
    _validate(after)
    dormant = before['default']<=0
    changes = [{'device':d,'before':_resolve(before,d,dormant=dormant),'after':_resolve(after,d,dormant=dormant), 'dormant':dormant} for d in before['devices']
               if _resolve(before,d,dormant=dormant)!=_resolve(after,d,dormant=dormant)]
    link_changes = [{'device':d,'before':_resolve_delay(before,d),'after':_resolve_delay(after,d)}
                    for d in before['devices'] if _resolve_delay(before,d)!=_resolve_delay(after,d)]
    if len({x['device'] for x in changes+link_changes})>MAX_CHANGES:
        raise ValueError('Edit would affect more than 100 devices; split the change.')
    return {'kind':kind,'name':name,'parent':parent,'seconds':seconds,'changes':changes,
            'link_delay':link_delay,'link_changes':link_changes,'revision':_digest(before)}


def preview(manager, kind, name, parent='', seconds=None, link_delay=_UNCHANGED):
    with write_transaction(manager.db.conn):
        return _preview(manager,kind,name,parent,seconds,link_delay)


def preview_fields(manager, kind, name, fields):
    """Explicitly selected fields only; omitted fields keep their stored policy."""
    if not isinstance(fields,dict) or not fields or set(fields)-{'parent','seconds','link_delay'}:
        raise ValueError('Select at least one supported policy field.')
    return preview(manager,kind,name,fields.get('parent',_UNCHANGED),
                   fields.get('seconds',_UNCHANGED),fields.get('link_delay',_UNCHANGED))


def latest_revision(manager):
    """Most recent reviewed policy mutation; never resurrect an older revision."""
    require(manager, 'policy_inheritance')
    row = manager.db.conn.execute(
        "SELECT id,ts,actor,target,detail FROM audit WHERE action='monitor_inheritance_revision' ORDER BY id DESC LIMIT 1"
    ).fetchone()
    if not row:
        return None
    return dict(row)


def _preview_restore(manager, revision):
    row = latest_revision(manager)
    if type(revision) is not int or not row or row['id'] != revision:
        raise ValueError('Only the latest retained policy revision can be restored.')
    try:
        evidence = json.loads(row['detail'])
        if set(evidence) != {'kind','name','before','after_revision'}:
            raise ValueError('Invalid revision evidence.')
        if evidence['kind'] not in ('group','device') or evidence['name'] != row['target']:
            raise ValueError('Invalid revision target.')
        previous = evidence['before']
        if not isinstance(previous,list) or len(previous) != 3 or not isinstance(previous[0],str):
            raise ValueError('Invalid prior policy.')
        _interval(previous[1]); _delay(previous[2])
    except (TypeError, KeyError, ValueError) as exc:
        raise ValueError('Policy revision evidence unavailable or invalid.') from exc
    if _digest(_snapshot(manager)) != evidence['after_revision']:
        raise ValueError('Policy or inventory changed since this revision; use a new policy edit.')
    fresh = _preview(manager,evidence['kind'],evidence['name'],*previous)
    return dict(fresh, restore_revision=revision)


def preview_restore(manager, revision):
    with write_transaction(manager.db.conn):
        return _preview_restore(manager,revision)


def apply(manager, approved, actor):
    conn = manager.db.conn
    with write_transaction(conn):
        fresh = (_preview_restore(manager,approved['restore_revision']) if 'restore_revision' in approved else
                 _preview(manager,approved['kind'],approved['name'],approved['parent'],approved['seconds'],approved['link_delay']))
        if fresh != approved:
            raise ValueError('Inventory, hierarchy or global policy changed; preview again.')
        name,parent,seconds,delay = fresh['name'],fresh['parent'],fresh['seconds'],fresh['link_delay']
        prior = _snapshot(manager)['gp' if fresh['kind']=='group' else 'dp'].get(name,['',None,None])
        if fresh['kind']=='group':
            if parent or seconds is not None or delay is not None:
                conn.execute('INSERT INTO monitor_group_policies(name,parent_name,interval_seconds,link_delay_seconds) VALUES(?,?,?,?) '
                             'ON CONFLICT(name) DO UPDATE SET parent_name=excluded.parent_name,interval_seconds=excluded.interval_seconds,link_delay_seconds=excluded.link_delay_seconds',(name,parent,seconds,delay))
            else:
                conn.execute('DELETE FROM monitor_group_policies WHERE name=?',(name,))
        elif parent or seconds is not None or delay is not None:
            conn.execute('INSERT INTO monitor_device_policies(device,group_name,interval_seconds,link_delay_seconds) VALUES(?,?,?,?) '
                         'ON CONFLICT(device) DO UPDATE SET group_name=excluded.group_name,interval_seconds=excluded.interval_seconds,link_delay_seconds=excluded.link_delay_seconds',(name,parent,seconds,delay))
        else:
            conn.execute('DELETE FROM monitor_device_policies WHERE device=?',(name,))
        manager.db.audit(actor,'monitor_inheritance_apply',name,f"scope={fresh['kind']};effective_changes={len(fresh['changes'])};link_changes={len(fresh['link_changes'])};review={fresh['revision']}")
        manager.db.audit(actor,'monitor_inheritance_revision',name,json.dumps({'kind':fresh['kind'],'name':name,'before':prior,'after_revision':_digest(_snapshot(manager))},sort_keys=True))
        return fresh



def _maintenance_preview(manager, group, name, minutes, reason, start_ts=None, schedule=None):
    require(manager, 'policy_inheritance')
    if not isinstance(name,str) or not name.strip() or len(name)>160 or any(ord(c)<32 for c in name):
        raise ValueError('Enter a maintenance name up to 160 characters.')
    if not isinstance(reason,str) or not reason.strip() or len(reason)>1024 or any(ord(c)<32 for c in reason):
        raise ValueError('Enter a maintenance reason up to 1024 characters.')
    if type(minutes) is not int or not 1<=minutes<=1440:
        raise ValueError('Group maintenance duration must be 1–1440 minutes.')
    if start_ts is not None:
        import math
        if type(start_ts) not in (int,float) or not math.isfinite(start_ts):
            raise ValueError('Invalid maintenance start time.')
    state=_snapshot(manager)
    _validate(state)
    if group not in state['groups']:
        raise ValueError('Choose an existing policy group.')
    targets=[]
    for d in state['devices']:
        if d in state['remote']:
            continue
        parent=state['dp'].get(d,['',None,None])[0]
        while parent and parent!=group:
            parent=state['gp'].get(parent,['',None,None])[0]
        if parent!=group:
            continue
        row=state['device_identity'][d]
        if not row['enabled']:
            continue
        if row['created'] is None:
            raise ValueError('Device identity lacks creation evidence; use explicit device maintenance.')
        targets.append({'device':d,'host':row['host'],'created':row['created']})
    if not 1<=len(targets)<=MAX_CHANGES:
        raise ValueError('Group maintenance requires 1–100 enabled central devices with selected policy ancestry.')
    if schedule is not None:
        if start_ts is not None:
            raise ValueError('Choose either a single UTC start or a local calendar schedule.')
        starts = _schedule_starts(schedule)
        if len(targets)*len(starts)>MAX_CHANGES:
            raise ValueError('Scheduled maintenance exceeds 100 total device windows.')
    else:
        starts = [start_ts]
    return {'group':group,'name':name.strip(),'minutes':minutes,'reason':reason.strip(),
            'targets':targets,'revision':_digest(state),'start_ts':start_ts,
            'schedule':schedule,'starts':starts}


def preview_maintenance(manager, group, name, minutes, reason, start_ts=None, *, schedule=None):
    import time
    import uuid
    with write_transaction(manager.db.conn):
        now=time.time()
        approved=_maintenance_preview(manager,group,name,minutes,reason,start_ts,schedule)
        for start in approved['starts']:
            _validate_start(start,now)
        return dict(approved, batch=uuid.uuid4().hex, reviewed_at=now)


def _schedule_starts(schedule):
    """Materialize reviewed finite weekly windows, never guess a DST fold/gap."""
    from datetime import datetime, timedelta
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
    if (not isinstance(schedule,dict) or set(schedule)!={'local_start','zone','weeks'}
            or type(schedule['weeks']) is not int or not 1<=schedule['weeks']<=4
            or not isinstance(schedule['local_start'],str) or len(schedule['local_start'])!=16
            or not isinstance(schedule['zone'],str) or not 1<=len(schedule['zone'])<=100):
        raise ValueError('Use an exact local minute, IANA time zone and 1–4 weekly occurrences.')
    try:
        local = datetime.strptime(schedule['local_start'],'%Y-%m-%dT%H:%M')
        zone = ZoneInfo(schedule['zone'])
        starts=[]
        for n in range(schedule['weeks']):
            value=local+timedelta(days=7*n)
            candidates={value.replace(tzinfo=zone,fold=fold).timestamp() for fold in (0,1)}
            candidates={ts for ts in candidates if datetime.fromtimestamp(ts,zone).replace(tzinfo=None)==value}
            if len(candidates)!=1:
                raise ValueError('Ambiguous or nonexistent local time; choose another start or UTC.')
            starts.append(candidates.pop())
        return starts
    except (ZoneInfoNotFoundError,OverflowError,OSError) as exc:
        raise ValueError('Invalid or unavailable maintenance time zone/date.') from exc


def _validate_start(start_ts, now):
    if start_ts is not None and not now < start_ts <= now+30*86400:
        raise ValueError('Scheduled maintenance must start in the future, within 30 days; preview again.')


def apply_maintenance(manager, approved, actor):
    import time
    import re
    conn=manager.db.conn
    with write_transaction(conn):
        now=time.time()
        batch=approved['batch']
        if not isinstance(batch,str) or not re.fullmatch(r'[0-9a-f]{32}',batch) or not 0<=now-approved['reviewed_at']<=600:
            raise ValueError('Maintenance preview expired or invalid.')
        fresh=_maintenance_preview(manager,approved['group'],approved['name'],approved['minutes'],approved['reason'],approved.get('start_ts'),approved.get('schedule'))
        for start in fresh['starts']:
            _validate_start(start,now)
        if fresh!={k:v for k,v in approved.items() if k not in {'batch','reviewed_at'}}:
            raise ValueError('Hierarchy, device identity or scope changed; preview again.')
        if conn.execute('SELECT 1 FROM maintenance_windows WHERE policy_batch=? LIMIT 1',(batch,)).fetchone():
            raise ValueError('Group maintenance already applied.')
        ids=[]
        for stamp in fresh['starts']:
            start=now if stamp is None else stamp
            for target in fresh['targets']:
                window=manager.db.add_maintenance_window(fresh['name'],target['device'],start,start+fresh['minutes']*60,
                                                         fresh['reason'],str(actor)[:128],now)
                conn.execute('UPDATE maintenance_windows SET policy_group=?,policy_batch=?,policy_host=?,policy_device_created=? WHERE id=?',
                             (fresh['group'],batch,target['host'],target['created'],window['id']))
                ids.append(window['id'])
        manager.db.audit(actor,'group_maintenance_apply',batch,f"group={fresh['group']};targets={len(ids)};review={fresh['revision']}")
        return ids


def _channel_rollout_preview(manager, group, source_id):
    """Explicit snapshot propagation, not dynamic inheritance or unit conversion."""
    from .sensor_channels import validate_limits, validate_definitions
    from .service_channels import PARENTS, context
    from .monitor import saved_check_targets
    from .site_snmp_controller import feature_enabled
    require(manager, 'policy_inheritance')
    state = _snapshot(manager)
    _validate(state)
    if not feature_enabled(manager, 'policy_inheritance'):
        raise ValueError('Policy inheritance is off.')
    if group not in state['groups']:
        raise ValueError('Choose an existing policy group.')
    conn = manager.db.conn
    source = conn.execute('SELECT * FROM channel_sensors WHERE id=?', (source_id,)).fetchone()
    if not source or source['sensor_type'] not in PARENTS.values():
        raise ValueError('Choose an existing central Service Sensor as policy source.')
    def selected(device):
        if device in state['remote'] or not state['device_identity'].get(device, {}).get('enabled'):
            return False
        parent = state['dp'].get(device, ['', None, None])[0]
        while parent:
            if parent == group:
                return True
            parent = state['gp'].get(parent, ['', None, None])[0]
        return False
    if not selected(source['device']):
        raise ValueError('Source Sensor must belong to the selected central policy ancestry.')
    selected_devices = [d for d in state['devices'] if selected(d)]
    if len(selected_devices)>MAX_CHANGES:
        raise ValueError('Rollout scope exceeds 100 devices.')
    kind = next(k for k,v in PARENTS.items() if v == source['sensor_type'])
    resource = source['resource']
    def configured_context(device):
        dev = manager.inv.get(device)
        if not dev or ('http' if kind=='tls' else kind,resource) not in saved_check_targets(dev):
            raise ValueError('Service target is no longer configured; preview again.')
        return context(dev,kind,resource)
    source_context = configured_context(source['device'])
    definitions = json.loads(source['definitions'])
    limits = validate_limits(definitions, json.loads(source['limits_json']))
    primary = source['primary_channel']
    if primary not in validate_definitions(definitions):
        raise ValueError('Invalid source primary Channel.')
    targets, skipped = [], []
    for device in selected_devices:
        if device == source['device']:
            continue
        row = conn.execute('SELECT * FROM channel_sensors WHERE device=? AND sensor_type=? AND resource=?',
                           (device,source['sensor_type'],source['resource'])).fetchone()
        if row is None:
            skipped.append({'device':device,'reason':'No matching existing Sensor'})
            continue
        target_context = configured_context(device)
        if json.loads(row['definitions']) != definitions:
            raise ValueError('Channel definitions or units differ; review individual policies.')
        prior = validate_limits(definitions, json.loads(row['limits_json']))
        if row['primary_channel'] == primary and prior == limits:
            continue
        targets.append({'device':device,'id':row['id'],'revision':row['revision'],
                        'primary':row['primary_channel'],'limits':prior,'context':target_context})
    if not 1 <= len(targets) <= MAX_CHANGES:
        raise ValueError('Rollout requires 1–100 changed existing Sensors.')
    if len(targets)+len(skipped)>MAX_CHANGES:
        raise ValueError('Rollout scope exceeds 100 devices.')
    return {'group':group,'source_id':source_id,'source_revision':source['revision'],'source_context':source_context,
            'sensor_type':source['sensor_type'],'resource':source['resource'],
            'definitions':definitions,'primary':primary,'limits':limits,'targets':targets,
            'skipped':skipped,'revision':_digest(state)}


def preview_channel_rollout(manager, group, source_id):
    with write_transaction(manager.db.conn):
        return _channel_rollout_preview(manager, group, source_id)


def apply_channel_rollout(manager, approved, actor):
    import uuid
    conn = manager.db.conn
    with write_transaction(conn):
        from . import local_channel_batches as batches
        local = batches.supported(manager.db)
        if local:
            batches.authorize(manager, actor)
        fresh = _channel_rollout_preview(manager, approved['group'], approved['source_id'])
        if fresh != approved:
            raise ValueError('Channel policy or inventory changed; preview again.')
        revisions = {}
        for target in fresh['targets']:
            revision = uuid.uuid4().hex
            revisions[target['id']] = revision
            cur = conn.execute('UPDATE channel_sensors SET primary_channel=?,limits_json=?,revision=? WHERE id=? AND revision=?',
                               (fresh['primary'],json.dumps(fresh['limits'],allow_nan=False),revision,target['id'],target['revision']))
            if cur.rowcount != 1:
                raise ValueError('Sensor policy changed; preview again.')
            manager.db.audit(actor,'sensor_channel_policy_rollout',target['id'],
                             f"group={fresh['group']};source={fresh['source_id']};before={target['revision']};after={revision};review={_digest(fresh)}")
        if local:
            batches.record_rollout(manager, fresh, revisions, actor)
        return len(fresh['targets'])
