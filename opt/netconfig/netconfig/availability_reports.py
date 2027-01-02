"""Conservative time-weighted reports from retained authoritative observations.

No probes, current-state extrapolation, severity-to-availability conversion or
count-based reconstruction of expired detail. Unknown is never credited as Up.
"""
from __future__ import annotations

import hashlib
import bisect
import json
import math
import time

from .history_policy import HISTORY_SECONDS
from .topology_snapshot import snapshot
from .optional_features import enabled

SUPPORTED = {'network.ping', 'service.port_state', 'application.http_status', 'application.tls_valid', 'application.dns_answer', 'application.ntp_sync','application.sql_health','virtualization.vcenter_resource','virtualization.hyperv_resource','cloud.azure_resource_health','application.mail_service','application.ldap_service','application.custom_program','container.kubernetes_cluster','application.radius_service','application.http_content'}
MAX_SAMPLES = 12000
MAX_WINDOWS = 2000
SCHEMA = 1


def _number(value):
    try:
        return type(value) in (int, float) and math.isfinite(value)
    except OverflowError:
        return False


def _binding(name, host, created):
    return hashlib.sha256(json.dumps([name,host,created],separators=(',', ':')).encode()).hexdigest()


def recovery_binding(name,device):
    return hashlib.sha256(json.dumps([name,device['host'],device['created'],device['updated'],device['availability_epoch']],separators=(',',':')).encode()).hexdigest()


def recovery_wait(manager,key,device,now):
    """Named central Ping/Service only; require a post-deadline current sample.

    No expansion to new device incarnations, changed inventory or Site owners.
    Explicit cancellation ends the wait; grace itself is not SLA exclusion.
    """
    from . import service_channels
    from .site_roster import owner
    key=str(key or '').removeprefix('sensor:')
    kind=key.split('|',1)[0];prefix=kind+'|'+device+'|'
    if kind!='network.ping' and kind not in service_channels.ALIASES:
        return None
    if not key.startswith(prefix):
        return None
    dev=manager.inv.get(device)
    if not dev or not dev['enabled'] or owner(manager.db.conn,device):
        return None
    binding=recovery_binding(device,dev)
    row=manager.db.conn.execute("SELECT id,end_ts,recovery_seconds FROM maintenance_windows WHERE device=? AND recovery_identity=? AND recovery_seconds>0 AND cancelled_ts IS NULL AND end_ts<=? ORDER BY end_ts+recovery_seconds DESC,id DESC LIMIT 1",(device,binding,now)).fetchone()
    if not row:
        return None
    deadline=row['end_ts']+row['recovery_seconds']
    current=manager.ping.current(device,now) if kind=='network.ping' else service_channels.current(manager,device,kind,key[len(prefix):],now)
    if (not current or current['state'] not in ('up','down') or not current.get('item') or
            current['item'].get('source_key') != str(getattr(manager,'cluster_owner_id','controller'))[:256]):
        return None
    if now<deadline or current['observed_at']<deadline:
        return {'id':row['id'],'ready_after':deadline}
    # Missing/Unknown is handled by the existing current-state gate, never
    # considered a successful recovery. Do not extend authority indefinitely
    # to an unsupported or removed target.
    return None


def observation(manager, kind, device, resource, values, quality, context, source, previous, sample_id, observed_at, *, sample_token=""):
    """Capture canonical central or admitted fresh Site acquisition, never offline replay.

    The link is to the immediately preceding acquisition, not merely the last
    retained row: a skipped history write cannot silently bridge a gap.
    """
    if not enabled(manager, 'availability_reports') or kind not in SUPPORTED:
        return None
    from .site_roster import owner
    dev = manager.inv.get(device)
    if not dev or not dev['enabled']:
        return None
    site=owner(manager.db.conn,device)
    if not site and source != str(getattr(manager, 'cluster_owner_id', 'controller'))[:256]:
        return None
    if kind == 'network.ping':
        from .ping_monitor import job_for
        if not manager.ping.active(device) or context != job_for(dev, manager.ping.config(device))['key']:
            return None
        seconds = manager.ping.config(device)['interval_seconds']
        value = values.get('reachable')
        state = 'UP' if value is True else 'DOWN' if value is False else 'UNKNOWN'
    else:
        from . import service_channels, monitor
        from .service_cadence import effective_target
        adapter = next(k for k, v in service_channels.PARENTS.items() if v == kind)
        target = ('http' if adapter == 'tls' else adapter, resource)
        if target not in monitor.saved_check_targets(dev) or context != service_channels.observation_context(manager,dev, adapter, resource):
            return None
        seconds = max(10,int(manager.settings.get('monitor_poll_interval') or 60)) if site else effective_target(manager, device, adapter, resource)['seconds']
        if kind in {'application.dns_answer','application.ntp_sync','application.sql_health','virtualization.vcenter_resource','virtualization.hyperv_resource','cloud.azure_resource_health','application.mail_service','application.ldap_service','application.custom_program','container.kubernetes_cluster','application.radius_service','application.http_content'}:
            if kind=='cloud.azure_resource_health':
                from .azure_health_adapter import admitted
                if not admitted(dev['host'],monitor.saved_check_targets(dev)[target],manager=manager):
                    return None
            if kind=='virtualization.hyperv_resource':
                from .hyperv_adapter import admitted
                if not admitted(dev['host'],monitor.saved_check_targets(dev)[target]):
                    return None
            if kind=='virtualization.vcenter_resource':
                from .vcenter_adapter import admitted
                if not admitted(dev['host'],monitor.saved_check_targets(dev)[target]):
                    return None
            if kind=='application.sql_health':
                from .sql_health_adapter import admitted
                if not admitted(dev['host'],monitor.saved_check_targets(dev)[target]):
                    return None
            if site:
                return None
            value = values.get('availability')
            state = 'UP' if value == 'up' else 'DOWN' if value == 'down' else 'UNKNOWN'
        elif kind == 'service.port_state':
            state = monitor.check_availability('port', values.get('state')).upper()
        elif kind == 'application.http_status':
            value = values.get('availability')
            state = 'UP' if value == 'up' else 'DOWN' if value in ('down', 'unexpected') else 'UNKNOWN'
        else:
            value = values.get('valid')
            state = 'UP' if value is True else 'DOWN' if value is False else 'UNKNOWN'
    # Manual checks with the background Service scheduler off are point
    # observations only; never grant a multi-hour validity interval.
    if not _number(seconds) or not 10 <= seconds <= 86400:
        return None
    if not _number(dev.get('created')) or not _number(dev.get('updated')):
        return None
    # Never rebind a delayed result to an inventory incarnation or authority
    # change that occurred after its observation. Cadence is a conservative
    # report policy captured at projection, not a claim of old scheduler state.
    if observed_at < max(dev['created'],dev['updated']):
        return None
    epoch=dev.get('availability_epoch','')
    if epoch:
        try:
            if observed_at < float(epoch.split(':',1)[0]):
                return None
        except (ValueError,TypeError,AttributeError):
            return None
    if time.time()-observed_at > min(259200,3*seconds):
        return None
    # No host or credential is copied to the report metadata. Any inventory
    # edit, cadence change or acquisition-context change breaks continuity.
    identity_fields = [dev['created'], dev['updated'], dev.get('availability_epoch',''), context, source, seconds]
    from .stop_checks import continuity_marker, active as stop_held, sensor_job
    job=sensor_job(manager,dev,kind,resource)
    key=job["key"] if job else None
    site_scope=None
    if site:
        from .site_availability import projection_scope
        site_scope=projection_scope(manager,dev,job,'ping' if kind=='network.ping' else adapter,resource,source,sample_token,observed_at)
        if not site_scope:
            return None
        identity_fields.append(site_scope)
        from .site_stop_checks import sample_continuity
        held, marker=sample_continuity(manager,site,source,observed_at)
        if held:
            return None
        if marker:
            identity_fields.append(marker)
    else:
        if stop_held(manager,device,observed_at,key=key):
            return None
        marker = continuity_marker(manager,device,recovery_binding(device,dev),observed_at,key=key)
        if marker:
            identity_fields.append(marker)
    identity = hashlib.sha256(json.dumps(identity_fields,separators=(',', ':')).encode()).hexdigest()
    max_gap=min(120 if kind=='virtualization.hyperv_resource' else 259200, 3 * seconds)
    if kind=='cloud.azure_resource_health':
        age=values.get('provider_age_seconds')
        if not _number(age) or not 0<=age<=570:
            return None
        max_gap=min(max_gap,600-age)
    return {'schema': SCHEMA, 'state': state if quality == 'valid' else 'UNKNOWN',
            'identity': identity, 'device_binding': _binding(device,dev['host'],dev['created']), 'max_gap': max_gap,
            'previous': previous or '', 'sample_id': sample_id, 'projected_at': time.time(),
            **({'site_scope':site_scope,'max_gap':min(120,3*seconds)} if site_scope else {})}


def _meta(row):
    try:
        obj = json.loads(row['payload']).get('availability_evidence')
        if (not isinstance(obj, dict) or type(obj.get('schema')) is not int or obj.get('schema') != SCHEMA
                or obj.get('sample_id') != row['sample_id'] or obj.get('state') not in ('UP','DOWN','UNKNOWN')
                or not isinstance(obj.get('identity'), str) or len(obj['identity']) != 64
                or not _number(obj.get('max_gap')) or not 30 <= obj['max_gap'] <= 259200
                or not isinstance(obj.get('device_binding'), str) or len(obj['device_binding']) != 64
                or not isinstance(obj.get('previous'), str)):
            return None
        return obj
    except (ValueError, TypeError, AttributeError, KeyError):
        return None


def _merge(intervals):
    out = []
    for left, right, state in intervals:
        if left >= right:
            continue
        if out and out[-1][1] == left and out[-1][2] == state:
            out[-1] = (out[-1][0], right, state)
        else:
            out.append((left, right, state))
    return out


def _groups(rows):
    valid = sorted((dict(r) for r in rows if _number(r['observed_at'])),
                   key=lambda r: (r['observed_at'], r['sample_id']))
    # A timestamp with multiple acquisitions is ambiguous, including a
    # matching observation plus a conflicting or historical replay row.
    groups = []
    for row in valid:
        stamp = row['observed_at']
        if groups and groups[-1][0] == stamp:
            groups[-1] = (stamp, None)
        else:
            groups.append((stamp, _meta(row)))
    return groups


def _linked(a,x,b,y):
    return (x and y and y['previous']==x['sample_id'] and x['identity']==y['identity']
            and x['device_binding']==y['device_binding'] and b-a<=min(x['max_gap'],y['max_gap']))


def calculate(rows, start, end, pauses=()):
    """Credit only pairs of agreeing, linked, bounded observations.

    The interval of a change, missing predecessor, replay, or excessive gap
    stays Unknown. This is an evidence-derived estimate, not continuous proof.
    Maintenance overlays explicitly saved intervals, never current pause flags.
    """
    if not _number(start) or not _number(end) or not 0 <= start < end:
        raise ValueError('Invalid report period.')
    groups = _groups(rows)
    intervals = []
    cursor = start
    for (a, x), (b, y) in zip(groups, groups[1:], strict=False):
        left, right = max(start, a), min(end, b)
        if left >= right:
            continue
        if left > cursor:
            intervals.append((cursor, left, 'UNKNOWN'))
        state = 'UNKNOWN'
        if _linked(a,x,b,y) and x['state']==y['state']:
            state = x['state']
        intervals.append((left, right, state))
        cursor = right
    if cursor < end:
        intervals.append((cursor, end, 'UNKNOWN'))
    # Merge pause ranges before a linear overlay; overlapping maintenance is
    # counted once, and an end/cancel timestamp is a half-open boundary.
    windows = []
    for a,b in sorted((max(start,a),min(end,b)) for a,b in pauses if _number(a) and _number(b)):
        if a >= b:
            continue
        if windows and a <= windows[-1][1]:
            windows[-1] = (windows[-1][0],max(b,windows[-1][1]))
        else:
            windows.append((a,b))
    out=[]; pos=0
    for a,b,state in intervals:
        while pos<len(windows) and windows[pos][1]<=a:
            pos+=1
        cur=a; i=pos
        while i<len(windows) and windows[i][0]<b:
            left,right=windows[i]
            if cur<left:
                out.append((cur,left,state))
            out.append((max(cur,left),min(b,right),'PAUSED'))
            cur=min(b,right)
            if right>=b:
                break
            i+=1
        if cur<b:
            out.append((cur,b,state))
    intervals=_merge(out)
    totals={k:0.0 for k in ('UP','DOWN','UNKNOWN','PAUSED')}
    for a,b,s in intervals:
        totals[s]+=b-a
    known=totals['UP']+totals['DOWN']; eligible=end-start-totals['PAUSED']
    outages=[{'start':a,'end':b,'seconds':b-a,'start_clipped':a==start,'end_clipped':b==end,
              'incomplete':True} for a,b,s in intervals if s=='DOWN']
    return {'start':start,'end':end,'seconds':totals,'known_seconds':known,'eligible_seconds':eligible,
            'availability':100*totals['UP']/known if known else None,
            'coverage':100*known/eligible if eligible>0 else None,
            'intervals':[{'start':a,'end':b,'state':s} for a,b,s in intervals], 'downtime':outages}


def historical_pauses(conn, all_rows, start, end, *, device_created=None, dialect="sqlite"):
    from .history_rollup import execute, mapping
    pauses=[]
    if not all_rows:
        return pauses
    clauses="start_ts<? AND end_ts>?"
    args=[end,start]
    if device_created is not None:
        clauses+=" AND (device='' OR policy_device_created=?)"
        args.append(device_created)
    cur=execute(conn,"SELECT device,start_ts,end_ts,created_ts,cancelled_ts,policy_host,policy_device_created FROM maintenance_windows WHERE "+clauses+" ORDER BY start_ts,id LIMIT ?",(*args,MAX_WINDOWS+1),dialect)
    windows=[mapping(cur,w) for w in cur.fetchall()]
    if len(windows)>MAX_WINDOWS:
        raise ValueError('Report exceeds the maintenance budget; choose a shorter period.')
    groups=_groups(all_rows)
    spans={}
    for (a,x),(b,y) in zip(groups,groups[1:], strict=False):
        if not _linked(a,x,b,y):
            continue
        for key in ('',x['device_binding']):
            seq=spans.setdefault(key,[])
            if seq and seq[-1][1]==a:
                seq[-1]=(seq[-1][0],b)
            else:
                seq.append((a,b))
    ends={k:[b for a,b in seq] for k,seq in spans.items()}
    by_binding={}
    for w in windows:
        if not all(_number(w[k]) for k in ('start_ts','end_ts','created_ts')):
            continue
        cancelled=w['cancelled_ts']
        if cancelled is not None and not _number(cancelled):
            continue
        key=_binding(w['device'],w['policy_host'],w['policy_device_created']) if w['device'] else ''
        left=max(start,w['created_ts'],w['start_ts']);right=min(end,w['end_ts'],cancelled if cancelled is not None else end)
        if left>=right or key not in spans:
            continue
        by_binding.setdefault(key,[]).append((left,right))
    for key,ranges in by_binding.items():
        merged=[]
        for left,right in sorted(ranges):
            if merged and left<=merged[-1][1]:
                merged[-1]=(merged[-1][0],max(right,merged[-1][1]))
            else:
                merged.append((left,right))
        for left,right in merged:
            i=bisect.bisect_right(ends[key],left)
            while i<len(spans[key]):
                a,b=spans[key][i]
                if a>=right:
                    break
                pauses.append((max(a,left),min(b,right)))
                i+=1
    return pauses


def reliability(rows,start,end,pauses=()):
    """Detection-to-detection estimates, only for fully bracketed episodes.

    No censored episode or interval crossing a pause, discontinuity or Unknown
    contributes. MTBF here is estimated operating time from observed recovery
    to the next detected failure, not wall-clock time including repair.
    """
    groups=_groups(rows)
    repairs=[]; between=[]; episode=None; recovered=None
    # Sweep overlapping pause windows once, rather than comparing every
    # observation against every possible maintenance interval.
    ordered=sorted(pauses); pos=0
    for (a,x),(b,y) in zip(groups,groups[1:], strict=False):
        while pos<len(ordered) and ordered[pos][1]<=a:
            pos+=1
        paused=pos<len(ordered) and ordered[pos][0]<b
        if (a<start or b>end or not _linked(a,x,b,y) or
                x['state']=='UNKNOWN' or y['state']=='UNKNOWN' or
                paused):
            episode=recovered=None
            continue
        if x['state']=='UP' and y['state']=='DOWN':
            episode=b
            if recovered is not None:
                # Only commit this interval if the next failure also recovers.
                prior_up=b-recovered
            else:
                prior_up=None
        elif x['state']=='DOWN' and y['state']=='UP':
            if episode is not None:
                repairs.append(b-episode)
                if prior_up is not None:
                    between.append(prior_up)
                recovered=b
            else:
                recovered=None
            episode=None
    return {'completed_failures':len(repairs),'completed_operating_intervals':len(between),
            'mttr_seconds':sum(repairs)/len(repairs) if repairs else None,
            'mtbf_seconds':sum(between)/len(between) if between else None,
            'method':'linked detection-to-detection estimates; censored and paused episodes excluded'}


def report(manager, ident, start, end, *, now=None, include_fragments=False):
    now=time.time() if now is None else now
    if not enabled(manager,'availability_reports'):
        raise ValueError('Availability reports are off.')
    if (not all(_number(v) for v in (start,end,now)) or not 0 <= now-HISTORY_SECONDS <= start < end <= now):
        raise ValueError('Choose a past period within the seven-day detail retention.')
    conn=manager.db.conn
    with snapshot(conn):
        item=manager.channels.get(ident)
        if not item or item['sensor_type'] not in SUPPORTED:
            raise ValueError('Choose a supported availability Sensor.')
        args=(ident, start, end)
        cols='sample_id,observed_at,payload'
        rows=conn.execute(f'SELECT {cols} FROM sensor_channel_samples WHERE sensor_key=? AND observed_at>=? AND observed_at<=? ORDER BY observed_at,sample_id LIMIT ?',(*args,MAX_SAMPLES+1)).fetchall()
        if len(rows)>MAX_SAMPLES:
            raise ValueError('Report exceeds the sample budget; choose a shorter period.')
        before=conn.execute(f'SELECT {cols} FROM sensor_channel_samples WHERE sensor_key=? AND observed_at<? AND observed_at>=? ORDER BY observed_at DESC,sample_id DESC LIMIT 2',(ident,start,now-HISTORY_SECONDS)).fetchall()
        after=conn.execute(f'SELECT {cols} FROM sensor_channel_samples WHERE sensor_key=? AND observed_at>? AND observed_at<=? ORDER BY observed_at,sample_id LIMIT 2',(ident,end,now)).fetchall()
        # Include adjacent observations beyond report boundaries but never
        # count a pruned period or extrapolate from daily sample counts.
        all_rows=[*before,*rows,*after]
        dev=manager.inv.get(item['device'])
        pauses=historical_pauses(conn,all_rows,start,end,device_created=dev['created']) if dev and _number(dev.get('created')) else []
        result=calculate(all_rows,start,end,pauses)
        result["reliability"]=reliability(all_rows,start,end,pauses)
        if include_fragments:
            from . import availability_continuity as continuity
            # Check the whole boundary edge, not just the reported day.
            earliest=min([start]+[r['observed_at'] for r in all_rows])
            try:
                full_pauses=historical_pauses(conn,all_rows,earliest,end) if dev and _number(dev.get('created')) else []
                result['reliability_fragments']=continuity.build(all_rows,start,end,full_pauses)
            except ValueError:
                result['reliability_fragments']=None
        result.update(sensor_id=ident,device=item['device'],sensor_type=item['sensor_type'],resource=item['resource'],sample_count=len(rows),sample_count_half_open=sum(r['observed_at']<end for r in rows),method='bounded-agreeing-pairs-v1')
        return result
