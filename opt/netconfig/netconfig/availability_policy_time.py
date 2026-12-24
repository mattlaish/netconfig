"""Independent, bounded *observed policy* accounting for the local controller.

Never infer a whole interval from a configured hold or an old phase transition.
The existing scheduler and dependency authority are the only producers. A pair
of consecutive matching observations supports a bounded estimate, not proof of
physical quiescence or continuous upstream failure. Baseline SLA is unchanged.
"""
import hashlib
import json
import time
from urllib.parse import urlparse

from . import availability_reports as detail
from .history_rollup import day_start
from .optional_features import enabled
from .availability_windows import MAX_INTERVALS, validate as validate_states

KIND = 'availability_policy_time_v1'
PERIOD = 10
MAX_GAP = 20
MAX_ENTRIES = 64
EXCLUSIONS = ('STOP_CHECK', 'DEPENDENCY')
WAIT_REASONS = ('DEPENDENCY_WAIT', 'MAINTENANCE_WAIT', 'STOP_RECOVERY_WAIT')
# These are process-local admission observations for the shared SNMP poll.
# They are deliberately never denominator credits, even if a future SLA
# adapter begins reading this history kind.
SNMP_ADVISORY_REASONS = ('SNMP_STOP_OBSERVED', 'SNMP_RECOVERY_WAIT')
SITE_ADVISORY_REASONS = ('SITE_DRAIN_VIEW', 'SITE_RECOVERY_WAIT')
HYPERV_ADVISORY_REASONS = ('HYPERV_INGEST_STOP',)
REASONS = EXCLUSIONS + WAIT_REASONS + SNMP_ADVISORY_REASONS + SITE_ADVISORY_REASONS + HYPERV_ADVISORY_REASONS
DAY = 86400


def clock():
    return time.time(), time.monotonic()


def _hex(value, size):
    return isinstance(value, str) and len(value) == size and all(c in '0123456789abcdef' for c in value)


def _fingerprint(parts):
    return hashlib.sha256(json.dumps(parts, separators=(',', ':'), sort_keys=True).encode()).hexdigest()


def validate(raw, day):
    try:
        obj = json.loads(raw)
        spans = obj['spans']
        if type(obj['schema']) is not int or obj['schema'] != 1 or not isinstance(spans, list) or len(spans) > MAX_INTERVALS:
            raise ValueError('invalid')
        last = dict.fromkeys(REASONS, day)
        for row in spans:
            if (not isinstance(row, list) or len(row) != 5 or row[2] not in REASONS or
                    not all(detail._number(x) for x in row[:2]) or
                    not last[row[2]] <= row[0] < row[1] <= day+DAY or
                    not _hex(row[3], 32) or not _hex(row[4], 64)):
                raise ValueError('invalid')
            last[row[2]] = row[1]
        return obj
    except (TypeError, ValueError, KeyError, AttributeError) as exc:
        raise ValueError('Invalid observed policy time evidence.') from exc


def _saved(conn, ident, day):
    row = conn.execute('SELECT stats_json FROM history_daily WHERE kind=? AND series_key=? AND day=?',
                       (KIND, ident, day)).fetchone()
    return validate(row['stats_json'], day) if row else None


def _append(conn, ident, device, start, end, reason, receipt, proof):
    for day in range(int(day_start(start)), int(day_start(end))+1, DAY):
        left, right = max(start, day), min(end, day+DAY)
        if left >= right:
            continue
        obj = _saved(conn, ident, day) or {'schema': 1, 'spans': []}
        spans = obj['spans']
        prior = next((row for row in reversed(spans) if row[2] == reason), None)
        # An overlapping writer, backward clock or conflicting receipt must not
        # rewrite evidence. Fail the entire capture transaction.
        if prior and prior[1] > left:
            raise ValueError('Observed policy time overlaps prior evidence.')
        if prior and prior[1] == left and prior[3:] == [receipt, proof]:
            prior[1] = right
        else:
            if len(spans) >= MAX_INTERVALS:
                raise ValueError('Observed policy time interval budget exceeded.')
            spans.append([left,right,reason,receipt,proof])
        spans.sort(key=lambda x:(x[0],x[2],x[1]))
        encoded = json.dumps(obj, allow_nan=False)
        validate(encoded, day)
        conn.execute('INSERT INTO history_daily(kind,series_key,day,device,subject,identity_json,stats_json) '
                     'VALUES(?,?,?,?,?,?,?) ON CONFLICT(kind,series_key,day) DO UPDATE SET stats_json=excluded.stats_json',
                     (KIND,ident,day,device,ident,json.dumps({'sensor_id':ident}),encoded))


def _kinds(job):
    from .service_channels import PARENTS
    if job['kind']=='cloud_read':
        return []
    if job['kind']=='ping':
        return ['network.ping']
    if job['kind']=='http' and urlparse(job['target']).scheme=='https':
        return [PARENTS['http'],PARENTS['tls']]
    return [PARENTS[job['kind']]] if job['kind'] in PARENTS else []


def _observations(manager, jobs, held, claims, now):
    from .stop_checks import active, sensor_job, recovery_boundary
    from .site_roster import owner
    conn=manager.db.conn
    entries={}
    waits={}
    def add(item, reason, receipt, parts):
        dev=manager.inv.get(item['device'])
        if not dev or not dev['enabled'] or owner(conn,item['device']):
            return
        if not _hex(receipt,32):
            return
        proof=_fingerprint([item['id'],item['revision'],detail.recovery_binding(dev['name'],dev),*parts])
        dest=waits if reason in WAIT_REASONS else entries
        dest[(item['id'],reason)]=(item['device'],receipt,proof)
        if len(entries)>MAX_ENTRIES:
            raise ValueError('Observed policy time Sensor budget exceeded.')
    # Capture the actual scheduler's filtered set, not an inferred configured
    # duration. Recheck exact hold + saved job + claim drain under its lock.
    for key in sorted(held):
        job=jobs[key]; device=job['device']
        if any(d==device and k in ('*',key) for d,k in claims):
            continue
        hold=active(manager,device,now,key=key)
        dev=manager.inv.get(device)
        if not hold or not dev:
            continue
        for kind in _kinds(job):
            item=manager.channels.for_device(device,kind,job['target'])
            saved=sensor_job(manager,dev,kind,job['target'])
            if item and saved and saved['key']==key:
                add(item,'HYPERV_INGEST_STOP' if job['kind']=='hyperv' else 'STOP_CHECK',hold['batch'],[key,hold['batch']])
    # A completed, applicable Stop-check still requires a newer sample.
    # Record only materialized Sensor identities from saved central jobs;
    # this advisory wait is never exclusion credit.
    ended_devices={row['device'] for row in conn.execute(
        "SELECT device FROM monitor_stop_holds WHERE start_ts<=? AND (end_ts<=? OR cancelled_ts<=?) "
        "UNION SELECT device FROM monitor_scoped_stop_holds WHERE start_ts<=? AND (end_ts<=? OR cancelled_ts<=?)",
        (now,now,now,now,now,now)).fetchall()}
    for key,job in sorted(jobs.items()):
        if key in held or job['device'] not in ended_devices:
            continue
        device=job['device']
        dev=manager.inv.get(device)
        if not dev or not dev['enabled'] or owner(conn,device):
            continue
        for kind in _kinds(job):
            item=manager.channels.for_device(device,kind,job['target'])
            saved=sensor_job(manager,dev,kind,job['target'])
            if not item or not saved or saved['key']!=key:
                continue
            boundary=recovery_boundary(manager,device,item['observed_at'],now,key=key)
            if boundary:
                add(item,'STOP_RECOVERY_WAIT',boundary['batch'],[key,boundary['recovery_after']])
    # Observe an existing named maintenance recovery gate; grace is recorded
    # separately and does not change the SLA denominator.
    wait_devices=conn.execute("SELECT DISTINCT device FROM maintenance_windows WHERE recovery_seconds>0 "
                              "AND cancelled_ts IS NULL AND end_ts<=? ORDER BY device LIMIT ?",
                              (now,MAX_ENTRIES+1)).fetchall()
    # Refuse this advisory branch as a whole if its independent budget is
    # exceeded; never interfere with existing Stop-check/dependency capture.
    waiting={row['device'] for row in wait_devices} if len(wait_devices)<=MAX_ENTRIES else set()
    for key,job in sorted(jobs.items()):
        device=job['device']
        if device not in waiting:
            continue
        dev=manager.inv.get(device)
        if not dev or not dev['enabled'] or owner(conn,device):
            continue
        if manager.db.active_maintenance_window(device,now):
            continue
        for kind in _kinds(job):
            item=manager.channels.for_device(device,kind,job['target'])
            saved=sensor_job(manager,dev,kind,job['target'])
            if not item or not saved or saved['key']!=key:
                continue
            sensor_key=manager.sensors.sensor_key(kind,device,item['resource'])
            wait=detail.recovery_wait(manager,sensor_key,device,now)
            if wait:
                receipt=_fingerprint(['maintenance',wait['id']])[:32]
                add(item,'MAINTENANCE_WAIT',receipt,[key,wait['id'],wait['ready_after']])
    # Observe only existing BLOCKED/WAIT phases from the suppression authority.
    # No new decision(), recovery timer, or state transition is introduced.
    from .sensor_dependencies import MAX_RULES
    service=manager.sensor_dependencies
    rules=conn.execute("SELECT child_id FROM sensor_dependency_rules WHERE phase IN ('BLOCKED','WAIT') AND scope_key='central' ORDER BY child_id LIMIT ?", (MAX_RULES+1,)).fetchall()
    if len(rules)>MAX_RULES:
        raise ValueError('Observed policy time dependency budget exceeded.')
    for row in rules:
        rule=service.get(row['child_id']); item=manager.channels.get(row['child_id'])
        if not rule or not item or item['sensor_type'] not in detail.SUPPORTED or rule['changed_at']>now:
            continue
        dev=manager.inv.get(item['device'])
        if not dev or not dev['enabled'] or owner(conn,item['device']):
            continue
        job=sensor_job(manager,dev,item['sensor_type'],item['resource'])
        if not job or job['key'] not in jobs:
            continue
        states,result=service.master_states(rule,now)
        if rule['phase']=='BLOCKED' and result=='DOWN':
            reason='DEPENDENCY'
        elif rule['phase']=='WAIT' and result=='UP':
            # Match the existing decision() predicate without mutating phase.
            p=service._current(item,now)
            ready=rule['ready_after']
            if not detail._number(ready) or ready<rule['changed_at']:
                continue
            if (now>=ready and item['observed_at']>=ready and
                    p.get('availability') in {'up','down'} and item['result_revision']==item['revision']):
                continue
            reason='DEPENDENCY_WAIT'
        else:
            continue
        identities=[]
        for ident in rule['masters']:
            master=manager.channels.get(ident)
            master_dev=manager.inv.get(master['device']) if master else None
            if not master or not master_dev:
                break
            identities.append([ident,master['revision'],master['result_revision'],master['context_key'],master.get('source_key'),
                               detail.recovery_binding(master_dev['name'],master_dev),states.get(ident)])
        else:
            parts=[job['key'],rule['changed_at'],rule['mode'],identities]
            if reason=='DEPENDENCY_WAIT':
                parts.append(rule['ready_after'])
            add(item,reason,rule['revision'],parts)
    if len(waits)<=MAX_ENTRIES:
        entries.update(waits)
    # This independent branch observes the *actual* central SNMP admission
    # gate under the same claim lock, not a presumed poll or an SLA sample.
    # Missing, remote, disabled, unmaterialized or over-budget identities
    # earn no interval. It uses a separate budget so no existing observation
    # is displaced.
    entries.update(_snmp_observations(manager, claims, now))
    entries.update(_site_observations(manager, now))
    return entries


def _snmp_observations(manager, claims, now):
    from .stop_checks import active, recovery_boundary, SNMP_BUNDLE_KEY, snmp_bundle
    from .site_roster import owner
    conn = manager.db.conn
    rows = conn.execute(
        "SELECT s.id FROM channel_sensors s JOIN channel_conditions c ON c.sensor_id=s.id "
        "WHERE (c.source_key LIKE 'snmp:%' OR c.source_key LIKE 'interface:%') "
        "AND (EXISTS (SELECT 1 FROM monitor_stop_holds h WHERE h.device=s.device AND h.start_ts<=? "
        "AND (CASE WHEN h.cancelled_ts IS NOT NULL AND h.cancelled_ts<h.end_ts THEN h.cancelled_ts ELSE h.end_ts END>? OR "
        "CASE WHEN h.cancelled_ts IS NOT NULL AND h.cancelled_ts<h.end_ts THEN h.cancelled_ts ELSE h.end_ts END>=s.observed_at)) "
        "OR EXISTS (SELECT 1 FROM monitor_scoped_stop_holds h WHERE h.device=s.device "
        "AND h.job_key=? AND h.start_ts<=? AND "
        "(CASE WHEN h.cancelled_ts IS NOT NULL AND h.cancelled_ts<h.end_ts THEN h.cancelled_ts ELSE h.end_ts END>? OR "
        "CASE WHEN h.cancelled_ts IS NOT NULL AND h.cancelled_ts<h.end_ts THEN h.cancelled_ts ELSE h.end_ts END>=s.observed_at))) "
        "ORDER BY s.id LIMIT ?",
        (now,now,SNMP_BUNDLE_KEY,now,now,MAX_ENTRIES+1)).fetchall()
    if len(rows)>MAX_ENTRIES:
        return {}
    out={}
    for row in rows:
        item=manager.channels.get(row['id'])
        dev=manager.inv.get(item['device']) if item else None
        if not dev or not dev['enabled'] or not snmp_bundle(dev) or owner(conn,dev['name']):
            continue
        if item['result_revision']!=item['revision'] or not detail._number(item['observed_at']):
            continue
        source=item.get('source_key') or ''
        if source.startswith('snmp:'):
            if source!='snmp:'+dev['host']:
                continue
        elif source.startswith('interface:'):
            # A central interface source is its exact saved context; a remote
            # source includes a Site epoch and must never be relabelled.
            if source!='interface:'+item['context_key']:
                continue
        else:
            continue
        hold=active(manager,dev['name'],now,key=SNMP_BUNDLE_KEY)
        if hold:
            if any(d==dev['name'] and k in ('*',SNMP_BUNDLE_KEY) for d,k in claims):
                continue
            reason,receipt,boundary='SNMP_STOP_OBSERVED',hold['batch'],None
        else:
            wait=recovery_boundary(manager,dev['name'],item['observed_at'],now,key=SNMP_BUNDLE_KEY)
            if not wait:
                continue
            reason,receipt,boundary='SNMP_RECOVERY_WAIT',wait['batch'],wait['recovery_after']
        if not _hex(receipt,32):
            continue
        proof=_fingerprint([item['id'],item['revision'],item['context_key'],source,
                            detail.recovery_binding(dev['name'],dev),SNMP_BUNDLE_KEY,receipt,boundary])
        out[(item['id'],reason)]=(dev['name'],receipt,proof)
    return out


def _site_observations(manager, now):
    """Controller-view advisory only, never an attestation of remote silence.

    Do not bridge different receipt challenges, expired leases, roster changes,
    source replacements or a missing observed recovery gate. Keep the Site
    branch independent of central budgets.
    """
    from .site_snmp_controller import table_present
    from .site_stop_checks import current_gate, _current, LEASE
    from .site_roster import job_membership
    from .notification_pauses import _binding as sensor_binding
    conn=manager.db.conn
    if not enabled(manager,'site_collectors') or not table_present(conn,'site_stop_holds'):
        return {}
    rows=conn.execute(
        "SELECT DISTINCT s.id FROM channel_sensors s "
        "JOIN site_device_assignments a ON a.device=s.device "
        "JOIN site_collectors c ON c.site=a.site "
        "JOIN site_stop_holds h ON h.site=c.site AND h.generation=c.generation AND h.instance=c.instance "
        "WHERE h.start_ts<=? AND (CASE WHEN h.cancelled_ts IS NOT NULL AND h.cancelled_ts<h.end_ts THEN h.cancelled_ts ELSE h.end_ts END>? "
        "OR CASE WHEN h.cancelled_ts IS NOT NULL AND h.cancelled_ts<h.end_ts THEN h.cancelled_ts ELSE h.end_ts END>=s.observed_at) "
        "ORDER BY s.id LIMIT ?",(now,now,MAX_ENTRIES+1)).fetchall()
    if len(rows)>MAX_ENTRIES:
        return {}
    out={}
    for row in rows:
        item=manager.channels.get(row['id'])
        if not item or item['result_revision']!=item['revision'] or not detail._number(item['observed_at']):
            continue
        device=item['device']
        state=conn.execute('SELECT c.* FROM site_collectors c JOIN site_device_assignments a ON a.site=c.site WHERE a.device=?',(device,)).fetchone()
        if not _current(manager,state) or not 0<=now-float(state['heartbeat'] or 0)<=LEASE:
            continue
        member=job_membership(conn,state['site'],state['generation'],device)
        binding=sensor_binding(manager,item)
        if not member or not binding or not binding.startswith('v2:'):
            continue
        gate=current_gate(manager,device,item['observed_at'],now)
        if not gate or not _hex(gate['hold'],32):
            continue
        receipt=gate['hold']
        hold=conn.execute('SELECT * FROM site_stop_holds WHERE id=?',(receipt,)).fetchone()
        if not hold:
            continue
        if gate['state']=='paused':
            reason='SITE_DRAIN_VIEW'
            # Same still-current controller receipt only. Do not join across
            # challenge rotation, even if both separate receipts were valid.
            marker=[hold['ack_challenge'],hold['confirmed_at'],hold['issued_at']]
        elif gate.get('recovery_after') is not None:
            reason='SITE_RECOVERY_WAIT'
            marker=[gate['recovery_after']]
        else:
            continue
        proof=_fingerprint([binding,member['managed_id'],member['member_since'],receipt,*marker])
        out[(item['id'],reason)]=(device,receipt,proof)
    return out


def site_observed(conn, ident, day):
    """Advisory controller-view seconds, not remote SLA exclusion credit."""
    value=_saved(conn,ident,day)
    if value is None:
        return None
    return {reason:sum(b-a for a,b,r,*_ in value['spans'] if r==reason)
            for reason in SITE_ADVISORY_REASONS}


def hyperv_observed(conn, ident, day):
    """Controller ingestion-stop observation only; no Windows acquisition proof."""
    value=_saved(conn,ident,day)
    if value is None:
        return None
    return {reason:sum(b-a for a,b,r,*_ in value['spans'] if r==reason)
            for reason in HYPERV_ADVISORY_REASONS}


def snmp_observed(conn, ident, day):
    """Validated independent advisory seconds for a retained local day.

    No baseline/exclusion calculation and no interpolation of missing days.
    """
    value=_saved(conn,ident,day)
    if value is None:
        return None
    return {reason:sum(b-a for a,b,r,*_ in value['spans'] if r==reason)
            for reason in SNMP_ADVISORY_REASONS}


def capture(manager,jobs,held,previous,*,now,monotonic):
    """One independent local scheduler observation; no network or alert mutation."""
    from .stop_checks import central
    from .monitor_schedule import _claims
    from .site_snmp_controller import write_transaction
    # On PostgreSQL this runs in the leader's scheduler; holds are only created
    # after a cluster-wide drain, so the leader's claims suffice here.
    if not central(manager) or not enabled(manager,'availability_reports'):
        return None
    if not all(detail._number(x) for x in (now,monotonic)) or now<0 or monotonic<0:
        raise ValueError('Invalid observed policy time clock.')
    if previous and 0<=monotonic-previous[1]<PERIOD:
        # Wall clock movement cannot be bridged by a throttled observation.
        if abs((now-previous[0])-(monotonic-previous[1]))>1:
            return None
        # Keep the write cadence, but never bridge an interruption that was
        # actually seen by a throttled scheduler tick. Empty prior sets
        # cannot earn credit until the next full observation.
        if not previous[2]:
            return previous
        lock,claims=_claims(manager)
        with lock,write_transaction(manager.db.conn):
            entries=_observations(manager,jobs,held,claims,now)
            return (previous[0],previous[1],{key:value for key,value in previous[2].items()
                    if entries.get(key)==value})
    lock,claims=_claims(manager)
    conn=manager.db.conn
    with lock,write_transaction(conn):
        entries=_observations(manager,jobs,held,claims,now)
        if previous:
            dt=now-previous[0]; mt=monotonic-previous[1]
            if 0<dt<=MAX_GAP and PERIOD<=mt<=MAX_GAP and abs(dt-mt)<=1:
                for key,entry in entries.items():
                    if previous[2].get(key)==entry:
                        _append(conn,key[0],entry[0],previous[0],now,key[1],entry[1],entry[2])
    return (now,monotonic,entries)


def _partition(spans,start,end):
    """Union with explicit Stop-check precedence; never double subtract."""
    events={}
    for a,b,reason,*_ in spans:
        if reason not in EXCLUSIONS:
            continue
        left,right=max(a,start),min(b,end)
        if left>=right:
            continue
        events.setdefault(left,[]).append((reason,1));events.setdefault(right,[]).append((reason,-1))
    active=dict.fromkeys(EXCLUSIONS,0); out=[];last=start
    for t,changes in sorted(events.items()):
        reason=next((r for r in EXCLUSIONS if active[r]),None)
        if last<t and reason:
            out.append((last,t,reason))
        for r,n in changes:
            active[r]+=n
        last=t
    return out


def adjusted(conn,ident,daily,totals):
    """Separate observed-policy-adjusted metrics; baseline and archives untouched."""
    seconds=dict(totals); excluded=dict.fromkeys(EXCLUSIONS,0.); unresolved=0; observed=dict.fromkeys(EXCLUSIONS,0.); wait_observed=dict.fromkeys(WAIT_REASONS,0.); per_day=[]
    for day in daily:
        value=_saved(conn,ident,day['day'])
        if not value:
            continue
        left,right=day['day'],day['end']
        spans=_partition(value['spans'],left,right)
        day_wait=dict.fromkeys(WAIT_REASONS,0.)
        for a,b,reason,*_ in value['spans']:
            if reason in WAIT_REASONS:
                amount=max(0,min(b,right)-max(a,left))
                day_wait[reason]+=amount
                wait_observed[reason]+=amount
        for a,b,reason in spans:
            observed[reason]+=b-a
        if not spans:
            if any(day_wait.values()):
                per_day.append({'day':left,'excluded':dict.fromkeys(EXCLUSIONS,0.),'recovery_wait_observed':day_wait})
            continue
        states=validate_states(day.get('state_intervals'),left,right,day['seconds'])
        if states is None:
            # All-Unknown is an exact base state even without interval detail.
            if day['seconds']['UNKNOWN']==right-left:
                states=[[left,right,'UNKNOWN']]
            else:
                unresolved+=1
                if any(day_wait.values()):
                    per_day.append({'day':left,'excluded':dict.fromkeys(EXCLUSIONS,0.),'recovery_wait_observed':day_wait})
                continue
        index=0;day_excluded=dict.fromkeys(EXCLUSIONS,0.)
        for a,b,reason in spans:
            while index<len(states) and states[index][1]<=a:
                index+=1
            j=index
            while j<len(states) and states[j][0]<b:
                x,y,state=states[j]; amount=max(0,min(y,b)-max(x,a))
                if state!='PAUSED' and amount:
                    seconds[state]-=amount;excluded[reason]+=amount;day_excluded[reason]+=amount
                j+=1
        per_day.append({'day':left,'excluded':day_excluded,'recovery_wait_observed':day_wait})
    if not wait_observed['STOP_RECOVERY_WAIT']:
        wait_observed.pop('STOP_RECOVERY_WAIT')
    for row in per_day:
        if not row['recovery_wait_observed']['STOP_RECOVERY_WAIT']:
            row['recovery_wait_observed'].pop('STOP_RECOVERY_WAIT')
    for state,value in seconds.items():
        if value<-1e-5:
            raise ValueError('Observed policy time disagrees with base intervals.')
        if value<0:
            seconds[state]=0.
    known=seconds['UP']+seconds['DOWN']; eligible=known+seconds['UNKNOWN']
    return {'seconds':seconds,'observed':observed,'excluded':excluded,'recovery_wait_observed':wait_observed,'missing_base_interval_days':unresolved,'daily':per_day,
            'known_seconds':known,'eligible_seconds':eligible,
            'availability':100*seconds['UP']/known if known else None,
            'coverage':100*known/eligible if eligible>0 else None}
