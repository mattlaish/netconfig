"""Immutable evidence-derived UTC+8 day snapshots before detail retirement.

Uses the existing thirty-calendar-day history table, separate kind. No sample
counts are converted to availability. A missing or budget-refused day remains
Unknown. The reader never adds archived and raw seconds for the same date.
"""
import json
import math
import time

from . import availability_reports as detail
from . import availability_continuity as continuity
from . import availability_windows as windows
from .history_policy import HISTORY_SECONDS
from .history_rollup import day_start, summary_since, execute, mapping
from .optional_features import enabled
from .topology_snapshot import snapshot

KIND = 'availability_time_v1'
DAY = 86400
MAX_NEW_DAYS = 4
STATES = ('UP','DOWN','UNKNOWN','PAUSED')


def _saved(conn, ident, day, dialect='sqlite'):
    c=execute(conn,'SELECT stats_json FROM history_daily WHERE kind=? AND series_key=? AND day=?',
              (KIND,ident,day),dialect)
    row=c.fetchone()
    if not row:
        return None
    value=validate_archive(mapping(c,row)['stats_json'])
    if value['reason'] != 'archived_evidence' and value.get('reliability_fragments') is not None:
        raise ValueError('Invalid archived reliability evidence for an unknown day.')
    continuity.validate(value.get('reliability_fragments'),day,day+DAY)
    windows.validate(value.get('state_intervals'),day,day+DAY,value['seconds'])
    return value


def validate_archive(raw):
    try:
        value=json.loads(raw)
        seconds=value['seconds']
        count=value['sample_count']
        if (type(value['schema']) is not int or value['schema']!=1 or set(seconds)!=set(STATES) or
                any(not detail._number(v) or v<0 for v in seconds.values()) or
                not math.isclose(sum(seconds.values()),DAY,abs_tol=1e-5,rel_tol=0) or
                not detail._number(value['finalized_at']) or
                value['reason'] not in ('archived_evidence','sample_budget_exceeded','maintenance_budget_exceeded') or
                (count is not None and (type(count) is not int or count<0))):
            raise ValueError('invalid')
        if value['reason']!='archived_evidence' and (seconds['UNKNOWN']!=DAY or count is not None):
            raise ValueError('invalid')
        if value['reason']=='archived_evidence' and count is None:
            raise ValueError('invalid')
        return value
    except (TypeError,ValueError,AttributeError,KeyError) as exc:
        raise ValueError('Invalid archived availability summary.') from exc


def _unknown(start,end,reason):
    return {'seconds':{'UP':0.,'DOWN':0.,'UNKNOWN':end-start,'PAUSED':0.},
            'sample_count':None,'reason':reason}


def _build(conn,ident,day,now,dialect):
    end=day+DAY
    cols='sample_id,observed_at,payload'
    cur=execute(conn,f'SELECT {cols} FROM sensor_channel_samples WHERE sensor_key=? AND observed_at>=? AND observed_at<=? ORDER BY observed_at,sample_id LIMIT ?',
                (ident,day,end,detail.MAX_SAMPLES+1),dialect)
    rows=[mapping(cur,r) for r in cur.fetchall()]
    if len(rows)>detail.MAX_SAMPLES:
        return _unknown(day,end,'sample_budget_exceeded')
    for op,bound,order in (('<',day,'DESC'),('>',end,'ASC')):
        cur=execute(conn,f'SELECT {cols} FROM sensor_channel_samples WHERE sensor_key=? AND observed_at{op}? AND observed_at>=? AND observed_at<=? ORDER BY observed_at {order},sample_id {order} LIMIT 2',
                    (ident,bound,day-3*DAY,min(now,end+3*DAY)),dialect)
        rows.extend(mapping(cur,r) for r in cur.fetchall())
    try:
        pauses=detail.historical_pauses(conn,rows,day,end,dialect=dialect)
    except ValueError:
        return _unknown(day,end,'maintenance_budget_exceeded')
    result=detail.calculate(rows,day,end,pauses)
    # Keep the existing availability budget separate from boundary reliability.
    earliest=min([day]+[r['observed_at'] for r in rows])
    try:
        full_pauses=detail.historical_pauses(conn,rows,earliest,end,dialect=dialect)
        fragments=continuity.build(rows,day,end,full_pauses)
    except ValueError:
        fragments=None
    return {'seconds':result['seconds'], 'sample_count':sum(day<=r['observed_at']<end for r in rows),
            'reason':'archived_evidence', 'method':'bounded-agreeing-pairs-v1',
            'reliability_fragments':fragments,
            'state_intervals':windows.freeze(result['intervals'],day,end,result['seconds'])}


def preserve_before_retire(read_conn,write_conn,rows,*,now,dialect='sqlite',max_new_days=MAX_NEW_DAYS):
    """Return a prefix safe to retire. Caller owns atomic transaction.

    A retiring observation can affect its own day and later days up to its
    captured gap. Freeze each affected whole day once, while both boundaries
    still exist. All these days end at least three days before retirement's
    clock, after the maximum admitted evidence delay. This is a snapshot, not
    an assertion that late legacy/imported observations cannot exist.
    """
    cache=set(); new_count=0; accepted=[]
    for row in rows:
        meta=None
        if (row.get('sensor_type') in detail.SUPPORTED and row['observed_at']+3*DAY>=summary_since(now)):
            meta=detail._meta(row)
            # A legacy/conflicting row with the same timestamp must not be
            # removed before its annotated peer has frozen the ambiguity.
            if meta is None:
                cur=execute(read_conn,'SELECT sample_id,observed_at,payload FROM sensor_channel_samples WHERE sensor_key=? AND observed_at=? AND sample_id<>? LIMIT 2',
                            (row['sensor_key'],row['observed_at'],row['sample_id']),dialect)
                peers=[detail._meta(mapping(cur,r)) for r in cur.fetchall()]
                meta=next((p for p in peers if p),None)
                if meta:
                    meta=dict(meta,max_gap=3*DAY)
                elif len(peers)==2:
                    # More than one peer may hide a valid annotation. Freeze
                    # conservatively before deleting any ambiguous timestamp.
                    meta={'max_gap':3*DAY}
        if not meta:
            accepted.append(row);continue
        ident=row['sensor_key']; first=max(day_start(row['observed_at']),summary_since(now))
        last=day_start(row['observed_at']+meta['max_gap'])
        # A single already-complete day needs no future-day credit when
        # the next timestamp is absent or beyond the evidence gap. For an
        # annotated row, include the actual possible successor span only.
        if last>day_start(row['observed_at']):
            cur=execute(read_conn,'SELECT MIN(observed_at) AS next_at FROM sensor_channel_samples WHERE sensor_key=? AND observed_at>?',
                        (ident,row['observed_at']),dialect)
            successor=mapping(cur,cur.fetchone())['next_at']
            if successor is None or successor>row['observed_at']+meta['max_gap']:
                last=day_start(row['observed_at'])
            else:
                last=day_start(successor)
        pending=[]
        for day in range(int(first),int(last)+1,DAY):
            key=(ident,day)
            if key in cache:
                continue
            if _saved(write_conn,ident,day,dialect) is not None:
                cache.add(key);continue
            pending.append(day)
        if max_new_days is not None and new_count+len(pending)>max_new_days:
            break
        for day in pending:
            value=_build(read_conn,ident,day,now,dialect)
            value.update(schema=1,finalized_at=now)
            execute(write_conn,'INSERT INTO history_daily(kind,series_key,day,device,subject,identity_json,stats_json) VALUES(?,?,?,?,?,?,?) ON CONFLICT(kind,series_key,day) DO NOTHING',
                    (KIND,ident,day,row['device'],ident,json.dumps({'sensor_id':ident}),json.dumps(value,allow_nan=False)),dialect)
            cache.add((ident,day));new_count+=1
        accepted.append(row)
    return accepted


def target_result(availability,coverage,target=None,minimum_coverage=None):
    if target is None and minimum_coverage is None:
        return None
    if (not detail._number(target) or not 0<target<=100 or
            not detail._number(minimum_coverage) or not 0<minimum_coverage<=100):
        raise ValueError('Provide both availability and coverage targets above 0 and at most 100%.')
    status='INDETERMINATE' if availability is None or coverage is None or coverage<minimum_coverage else ('MET' if availability>=target else 'NOT_MET')
    return {'status':status,'availability_target':target,'minimum_coverage':minimum_coverage}


def saved_target(manager,ident):
    row=manager.db.conn.execute('SELECT * FROM availability_targets WHERE sensor_id=?',(ident,)).fetchone()
    return dict(row) if row else None


def save_target(manager,ident,target,minimum_coverage,actor):
    """Explicit current per-Sensor evaluation policy; never rewrite history."""
    if not enabled(manager,'availability_reports'):
        raise ValueError('Availability reports are off.')
    from .site_snmp_controller import write_transaction
    conn=manager.db.conn
    if target is not None or minimum_coverage is not None:
        target_result(None,None,target,minimum_coverage)
    with write_transaction(conn):
        item=manager.channels.get(ident)
        if not item or item['sensor_type'] not in detail.SUPPORTED:
            raise ValueError('Choose a supported availability Sensor.')
        previous=saved_target(manager,ident)
        effective_at=time.time()
        from .site_policy_history import target_context
        context=target_context(manager,item,effective_at)
        if target is None and minimum_coverage is None:
            conn.execute('DELETE FROM availability_targets WHERE sensor_id=?',(ident,))
        else:
            conn.execute('INSERT INTO availability_targets(sensor_id,target,minimum_coverage,updated_at,actor) VALUES(?,?,?,?,?) ON CONFLICT(sensor_id) DO UPDATE SET target=excluded.target,minimum_coverage=excluded.minimum_coverage,updated_at=excluded.updated_at,actor=excluded.actor',
                         (ident,target,minimum_coverage,effective_at,str(actor)[:128]))
        manager.db.audit(actor,'availability_target_update',ident,json.dumps({'previous':previous,'target':target,'minimum_coverage':minimum_coverage,'effective_at':effective_at,'site_context':context},allow_nan=False))
    return saved_target(manager,ident)


def report(manager,ident,days=30,*,now=None,target=None,minimum_coverage=None):
    now=time.time() if now is None else now
    if not enabled(manager,'availability_reports'):
        raise ValueError('Availability reports are off.')
    if type(days) is not int or not 1<=days<=30 or not detail._number(now) or now<30*DAY:
        raise ValueError('Choose 1–30 calendar days.')
    start=day_start(now)-(days-1)*DAY; cutoff=now-HISTORY_SECONDS
    totals={s:0. for s in STATES}; daily=[]
    conn=manager.db.conn
    with snapshot(conn):
        item=manager.channels.get(ident)
        if not item or item['sensor_type'] not in detail.SUPPORTED:
            raise ValueError('Choose a supported availability Sensor.')
        policy=saved_target(manager,ident)
        if policy is not None and target is None and minimum_coverage is None:
            target,minimum_coverage=policy['target'],policy['minimum_coverage']
        for day in range(int(start),int(day_start(now))+1,DAY):
            end=min(day+DAY,now)
            if end<=day:
                continue
            saved=_saved(conn,ident,day) if end==day+DAY else None
            if saved is not None:
                value=dict(saved)
            elif end<=cutoff:
                value=_unknown(day,end,'no_archived_evidence')
            else:
                left=max(day,cutoff)
                try:
                    r=detail.report(manager,ident,left,end,now=now,include_fragments=True)
                    value={'seconds':dict(r['seconds']),'sample_count':r['sample_count_half_open'],'reason':'retained_detail'}
                    value['seconds']['UNKNOWN']+=left-day
                    value['reliability_fragments']=r['reliability_fragments']
                    intervals=([{'start':day,'end':left,'state':'UNKNOWN'}] if left>day else [])+r['intervals']
                    value['state_intervals']=windows.freeze(intervals,day,end,value['seconds'])
                except ValueError as exc:
                    if 'budget' not in str(exc):
                        raise
                    value=_unknown(day,end,'detail_budget_exceeded')
            for key,v in value['seconds'].items():
                totals[key]+=v
            daily.append({'day':day,'end':end,**value})
        from .availability_policy_time import adjusted
        try:
            policy_adjusted=adjusted(conn,ident,daily,totals)
        except ValueError:
            # Corrupt optional policy evidence must not silently change or
            # suppress the existing base report. No adjusted credit is shown.
            policy_adjusted=None
    known=totals['UP']+totals['DOWN'];eligible=now-start-totals['PAUSED']
    availability=100*totals['UP']/known if known else None;coverage=100*known/eligible if eligible>0 else None
    return {'start':start,'end':now,'seconds':totals,'known_seconds':known,'eligible_seconds':eligible,
            'availability':availability,'coverage':coverage,'daily':daily,
            'target':target_result(availability,coverage,target,minimum_coverage),'saved_target':policy,
            'reliability':continuity.summarize(daily,start,now),'observed_policy_adjusted':policy_adjusted}


def csv_report(result):
    import csv
    import io
    from datetime import datetime, timezone, timedelta
    zone=timezone(timedelta(hours=8))
    stream=io.StringIO(newline='')
    writer=csv.writer(stream,lineterminator='\r\n')
    writer.writerow(('start_utc_plus_8','end_utc_plus_8','up_seconds','down_seconds','unknown_seconds','paused_seconds','sample_count','evidence','availability_pct','coverage_pct','current_availability_target_pct','current_minimum_coverage_pct','current_target_assessment','completed_failures','mttr_seconds','completed_operating_intervals','mtbf_seconds','missing_reliability_fragment_days'))
    policy=result['target']
    def emit(start,end,seconds,count,reason,reliability=None):
        known=seconds['UP']+seconds['DOWN'];eligible=end-start-seconds['PAUSED']
        a=100*seconds['UP']/known if known else None
        c=100*known/eligible if eligible>0 else None
        verdict=target_result(a,c,policy['availability_target'],policy['minimum_coverage']) if policy else None
        writer.writerow((datetime.fromtimestamp(start,zone).isoformat(),datetime.fromtimestamp(end,zone).isoformat(),
                         *(seconds[k] for k in STATES),count,reason,a,c,
                         policy['availability_target'] if policy else None,policy['minimum_coverage'] if policy else None,
                         verdict['status'] if verdict else None,
                         *((reliability[k] for k in ('completed_failures','mttr_seconds','completed_operating_intervals','mtbf_seconds','missing_fragment_days')) if reliability else (None,)*5)))
    for row in result['daily']:
        emit(row['day'],row['end'],row['seconds'],row['sample_count'],row['reason'])
    emit(result['start'],result['end'],result['seconds'],None,'period_total',result['reliability'])
    return stream.getvalue()


MAX_GROUP_SENSORS = 8
MAX_GROUP_DETAIL_ROWS = 24000


def group_report(manager, group, days=30, *, now=None):
    """Current ordinary-group membership, supported central Sensor-seconds.

    This is not a historical membership or all-members-up business-service
    assertion. Every admitted Sensor contributes its entire eligible period,
    including Unknown. Refuse over-budget scopes, never truncate membership.
    """
    now=time.time() if now is None else now
    if not enabled(manager,'availability_reports'):
        raise ValueError('Availability reports are off.')
    if type(days) is not int or not 1<=days<=30 or not detail._number(now) or now<30*DAY:
        raise ValueError('Choose 1–30 calendar days.')
    from .site_snmp_controller import table_present
    conn=manager.db.conn
    with snapshot(conn):
        if not conn.execute('SELECT 1 FROM groups WHERE name=?',(group,)).fetchone():
            raise ValueError('Choose an existing group.')
        remote=' AND NOT EXISTS (SELECT 1 FROM site_device_assignments a WHERE a.device=d.name)' if table_present(conn,'site_device_assignments') else ''
        types=sorted(detail.SUPPORTED)
        placeholders=','.join('?' for _ in types)
        # Count all ordinary members, including excluded remote/disabled/no-Sensor members.
        member_count=conn.execute('SELECT COUNT(*) AS n FROM group_members WHERE group_name=?',(group,)).fetchone()['n']
        rows=conn.execute('SELECT s.id,s.device,s.sensor_type,s.resource FROM group_members g JOIN devices d ON d.name=g.device_name JOIN channel_sensors s ON s.device=d.name WHERE g.group_name=? AND d.enabled=1'+remote+' AND s.sensor_type IN ('+placeholders+') ORDER BY s.device,s.sensor_type,s.resource LIMIT ?', (group,*types,MAX_GROUP_SENSORS+1)).fetchall()
        if len(rows)>MAX_GROUP_SENSORS:
            raise ValueError('Group report exceeds the supported Sensor budget; choose a smaller group.')
        if not rows:
            raise ValueError('No supported enabled central Sensors in this group.')
        ids=[r['id'] for r in rows]
        marks=','.join('?' for _ in ids)
        n=conn.execute('SELECT COUNT(*) AS n FROM (SELECT sample_id FROM sensor_channel_samples WHERE sensor_key IN ('+marks+') AND observed_at>=? AND observed_at<=? LIMIT ?) bounded',(*ids,now-HISTORY_SECONDS,now,MAX_GROUP_DETAIL_ROWS+1)).fetchone()['n']
        if n>MAX_GROUP_DETAIL_ROWS:
            raise ValueError('Group report exceeds the retained detail budget; choose a smaller group.')
        totals={s:0. for s in STATES}; sensors=[]; member_devices=set()
        for row in rows:
            result=report(manager,row['id'],days,now=now)
            for state,value in result['seconds'].items():
                totals[state]+=value
            member_devices.add(row['device'])
            sensors.append({**dict(row),'availability':result['availability'],'coverage':result['coverage'],'target':result['target'],'seconds':result['seconds']})
    known=totals['UP']+totals['DOWN'];eligible=known+totals['UNKNOWN']
    return {'group':group,'days':days,'member_count':member_count,'represented_devices':len(member_devices),'excluded_members':member_count-len(member_devices),'sensors':sensors,'seconds':totals,'availability':100*totals['UP']/known if known else None,'coverage':100*known/eligible if eligible else None}
