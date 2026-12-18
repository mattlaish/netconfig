"""Current-scope Site SLA for fresh accepted canonical Site projections.

No replay promotion, agent changes, historical roster reconstruction or Site
Stop-check authority. Site evidence is separate from central daily evidence.
"""
import hashlib
import json
import time
from . import availability_reports as detail
from .history_policy import HISTORY_SECONDS
from .optional_features import enabled
from .topology_snapshot import snapshot
from .site_snmp_controller import table_present
from .restore_fence import pair_current

MAX_SENSORS=32
MAX_ROWS=24000
MAX_ARCHIVED_SPANS=24000
MAX_MEMBERS=128
MAX_OUTAGES=200
MAX_SERVICE_SENSORS=8


def _scope(manager, site, row, dev, roster):
    member=next((m for m in roster.get('members',[]) if m['name']==dev['name']),None)
    if (not row['enabled'] or not row['instance'] or not dev['enabled'] or not member or
            not member['enabled'] or member['host']!=dev['host'] or
            roster.get('generation')!=row['generation'] or roster.get('enabled') is not True or
            not detail._number(member.get('member_since'))):
        return None
    identity=[site,row['generation'],row['instance'],member['managed_id'],member['member_since'],detail.recovery_binding(dev['name'],dev)]
    return hashlib.sha256(json.dumps(identity,separators=(',',':')).encode()).hexdigest(),member['member_since']


def _roster(conn,site):
    if not table_present(conn,'site_roster_checkpoints'):
        return {}
    row=conn.execute('SELECT body FROM site_roster_checkpoints WHERE site=? ORDER BY revision DESC LIMIT 1',(site,)).fetchone()
    return json.loads(row['body']) if row else {}


def projection_scope(manager,dev,job,kind,resource,source,token,observed_at):
    """Bind to the existing transaction's still-pending canonical projection.

    A source label alone or an offline historical sample is not admission.
    The existing Site ingest/project path already authenticates and validates
    the pending results; this does not confer independent physical truth.
    """
    conn=manager.db.conn
    if (not enabled(manager,'site_collectors') or not conn._transaction_depth or not token or
            not job or not -30<=time.time()-observed_at<=120 or
            not table_present(conn,'site_device_assignments')):
        return None
    row=conn.execute('SELECT s.* FROM site_collectors s JOIN site_device_assignments a ON a.site=s.site WHERE a.device=?',(dev['name'],)).fetchone()
    if not row or source!=f"site:{row['site']}:{row['generation']}:{row['instance']}":
        return None
    if not pair_current(manager.paths.home,row['token_hash']):
        return None
    scope=_scope(manager,row['site'],row,dev,_roster(conn,row['site']))
    if not scope or observed_at<scope[1]:
        return None
    pending=json.loads(row['projection']).get(job['key'])
    if (not pending or pending['device']!=dev['name'] or pending['at']!=observed_at or
            token!=row['site']+':'+str(pending.get('token') or pending['at'])+':'+kind):
        return None
    if not any(r['kind']==kind and r['target']==resource for r in pending['rows']):
        return None
    return scope[0]


def business_seconds(intervals,start,end,opening,closing):
    from datetime import datetime
    from .availability_windows import business_minutes,ZONE,STATES
    from .history_rollup import day_start
    a,b=business_minutes(opening,closing)
    totals=dict.fromkeys(STATES,0.)
    for day in range(int(day_start(start)),int(day_start(end))+1,86400):
        if datetime.fromtimestamp(day,ZONE).weekday()>=5:
            continue
        left=max(start,day+a*60);right=min(end,day+b*60)
        if left>=right:
            continue
        for x in intervals:
            totals[x['state']]+=max(0,min(right,x['end'])-max(left,x['start']))
    return totals


def _metrics(totals):
    known=totals['UP']+totals['DOWN'];eligible=known+totals['UNKNOWN']
    return {'seconds':totals,'availability':100*totals['UP']/known if known else None,'coverage':100*known/eligible if eligible else None}


def _expected(manager, members):
    """Current configured canonical Ping/Service denominator, not a historic roster."""
    from urllib.parse import urlparse
    from .monitor_schedule import jobs_for
    from .ping_monitor import job_for
    from .service_channels import PARENTS
    result = []
    for member in members:
        dev = manager.inv.get(member['device'])
        if not dev or not dev['enabled']:
            continue
        targets = set()
        jobs=jobs_for(dev, central=False)
        profile=manager.ping.config(dev['name'])
        if enabled(manager,'icmp_checks') and profile['enabled']:
            jobs.append(job_for(dev,profile))
        for job in jobs:
            kind, resource = job['kind'], job['target']
            if kind == 'ping':
                targets.add(('network.ping', resource))
            elif kind in ('port', 'http'):
                targets.add((PARENTS[kind], resource))
                if kind == 'http' and urlparse(resource).scheme == 'https':
                    targets.add((PARENTS['tls'], resource))
        for kind, resource in sorted(targets):
            item = manager.channels.for_device(dev['name'], kind, resource)
            result.append({'id': item['id'] if item else None, 'device': dev['name'],
                           'sensor_type': kind, 'resource': resource})
            if len(result) > MAX_SENSORS:
                raise ValueError('Site exceeds the configured Sensor budget (32).')
    return result


def _intervals(conn, ident, binding, start, end, now, budgets, *, episode_days=None):
    from . import site_availability_archive as archive
    from .history_rollup import day_start
    cutoff = now-HISTORY_SECONDS
    out = []
    def remember(day, end_day, runs):
        if episode_days is None:
            return
        remaining = budgets.setdefault('outage', MAX_ARCHIVED_SPANS)
        if runs is not None:
            if len(runs) > remaining:
                # Never silently truncate a chain or award completed events.
                runs = None
                budgets['outage'] = 0
            else:
                budgets['outage'] -= len(runs)
        episode_days.append({'day': day, 'end': end_day, 'runs': runs})
    sources = {'archived_days': 0, 'missing_archive_days': 0, 'budget_refused_archive_days': 0}
    for day in range(int(day_start(start)), int(day_start(end))+1, 86400):
        left, right = max(start, day), min(end, day+86400)
        if left >= right:
            continue
        saved = archive.saved(conn, ident, day) if ident and binding and day+86400 <= now else None
        if saved is not None:
            budgets['archive'] -= len(saved['spans'])
            if budgets['archive'] < 0:
                raise ValueError('Site exceeds archived interval budget; choose a shorter period.')
            sources['archived_days'] += 1
            if saved['reason'] != 'archived_evidence':
                sources['budget_refused_archive_days'] += 1
            out.extend(archive.intervals(saved['spans'], left, right, binding))
            remember(day, day+86400, saved.get('outage_runs') if saved['schema']==2 else None)
            continue
        if left < cutoff:
            out.append((left, min(right, cutoff), 'UNKNOWN'))
            sources['missing_archive_days'] += 1
            remember(left, min(right, cutoff), None)
            left = max(left, cutoff)
        if left >= right:
            continue
        if not ident or not binding:
            out.append((left, right, 'UNKNOWN'))
            remember(left, right, None)
            continue
        limit = min(budgets['raw'], detail.MAX_SAMPLES)
        rows = conn.execute('SELECT sample_id,observed_at,payload FROM sensor_channel_samples WHERE sensor_key=? '
                            'AND observed_at>=? AND observed_at<=? ORDER BY observed_at,sample_id LIMIT ?',
                            (ident, max(cutoff, left-archive.GAP), min(now,right+archive.GAP), limit+1)).fetchall()
        if len(rows) > limit:
            raise ValueError('Site exceeds retained-detail sample budget; choose a shorter period.')
        budgets['raw'] -= len(rows)
        groups = archive.groups_for(rows)
        spans = archive._spans(groups, left, right)
        if spans is None:
            raise ValueError('Site exceeds retained-detail interval budget; choose a shorter period.')
        out.extend(archive.intervals(spans, left, right, binding))
        if episode_days is not None:
            from .site_outage_evidence import build
            remember(left, right, build(groups, left, right))
    return detail._merge(out), sources


def required_service(series,start,end):
    """All-required, explicitly selected current members; no guessed dependency.

    Any evidenced Down is Down, all Up is Up, otherwise Unknown.
    Paused is not a proven service success. Inputs must cover the full period.
    """
    if not 1<=len(series)<=MAX_SERVICE_SENSORS:
        raise ValueError('Choose 1–8 required Sensors.')
    events={}
    for spans in series:
        cursor=start
        for a,b,state in spans:
            if a!=cursor or not a<b<=end or state not in ('UP','DOWN','UNKNOWN','PAUSED'):
                raise ValueError('Incomplete or invalid service interval partition.')
            events.setdefault(a,[]).append((state,1))
            events.setdefault(b,[]).append((state,-1))
            cursor=b
        if cursor!=end:
            raise ValueError('Incomplete service interval partition.')
    counts=dict.fromkeys(('UP','DOWN','UNKNOWN','PAUSED'),0)
    out=[]; last=start
    for stamp,changes in sorted(events.items()):
        if last<stamp:
            if sum(counts.values())!=len(series) or min(counts.values())<0:
                raise ValueError('Invalid service interval coverage.')
            state='DOWN' if counts['DOWN'] else ('UP' if counts['UP']==len(series) else 'UNKNOWN')
            out.append((last,stamp,state))
        for state,delta in changes:
            counts[state]+=delta
        last=stamp
    return detail._merge(out)


def service_metrics(spans,selection):
    seconds=dict.fromkeys(('UP','DOWN','UNKNOWN','PAUSED'),0.)
    for a,b,state in spans:
        seconds[state]+=b-a
    outages=[{'start':a,'end':b,'seconds':b-a,'incomplete':True} for a,b,state in spans if state=='DOWN']
    outages.sort(key=lambda x:(-x['seconds'],x['start']))
    return {'required_sensors':list(selection),**_metrics(seconds),
            'downtime_count':len(outages),'downtime':outages[:MAX_OUTAGES],
            'downtime_truncated':len(outages)>MAX_OUTAGES}


def report(manager,site,start,end,*,now=None,opening=None,closing=None,calendar=None,required_sensors=None,report_target=None,report_coverage=None):
    """Up to 30 UTC+8 calendar days, current configured canonical Sensor scope.

    Historical membership and old collector incarnations are not credited.
    A configured but unmaterialized Sensor contributes Unknown, not zero weight.
    """
    from .history_rollup import summary_since
    now=time.time() if now is None else now
    if not enabled(manager,'availability_reports') or not enabled(manager,'site_collectors'):
        raise ValueError('Site collectors and availability reports must be on.')
    if not all(detail._number(x) for x in (start,end,now)) or not 0<=summary_since(now)<=start<end<=now:
        raise ValueError('Choose a past period within thirty UTC+8 calendar days.')
    business=opening is not None or closing is not None or calendar is not None
    calendar_windows=None
    if calendar is not None:
        from .site_business_calendar import windows
        if not isinstance(calendar,dict) or set(calendar)!={'weekdays','holidays','makeup','zone','overnight'}:
            raise ValueError('Invalid Site report calendar.')
        calendar_windows=windows(start,end,opening,closing,**calendar)
    elif business:
        from .availability_windows import business_minutes
        business_minutes(opening,closing)
    conn=manager.db.conn
    from .availability_daily import saved_target,target_result
    requested=required_sensors if required_sensors is not None else []
    if (not isinstance(requested,list) or len(requested)>MAX_SERVICE_SENSORS or
            any(not isinstance(x,str) or not x or len(x)>64 for x in requested) or len(set(requested))!=len(requested)):
        raise ValueError('Choose 1–8 distinct required Sensor IDs.')
    if report_target is not None or report_coverage is not None:
        target_result(None,None,report_target,report_coverage)
    with snapshot(conn):
        if not table_present(conn,'site_collectors'):
            raise ValueError('Choose an existing Site.')
        row=conn.execute('SELECT * FROM site_collectors WHERE site=?',(site,)).fetchone()
        if not row:
            raise ValueError('Choose an existing Site.')
        roster=_roster(conn,site)
        paired=pair_current(manager.paths.home,row['token_hash'])
        members=conn.execute('SELECT device FROM site_device_assignments WHERE site=? ORDER BY device LIMIT ?', (site,MAX_MEMBERS+1)).fetchall()
        if len(members)>MAX_MEMBERS:
            raise ValueError('Site exceeds the member budget (128).')
        candidates=_expected(manager,members)
        if not set(requested)<={x['id'] for x in candidates if x['id']}:
            raise ValueError('Required Sensors must belong to this current configured Site scope.')
        selected={}
        sensors=[];represented=set();configured=set();totals=dict.fromkeys(('UP','DOWN','UNKNOWN','PAUSED'),0.)
        business_total=dict.fromkeys(totals,0.); budgets={'raw':MAX_ROWS,'archive':MAX_ARCHIVED_SPANS}
        source_counts={'archived_days':0,'missing_archive_days':0,'budget_refused_archive_days':0}
        outages=[]; business_outages=[]
        for item in candidates:
            dev=manager.inv.get(item['device'])
            binding=_scope(manager,site,row,dev,roster) if paired else None
            days=[]
            spans,sources=_intervals(conn,item['id'],binding,start,end,now,budgets,episode_days=days)
            from .site_outage_evidence import summarize
            evidence=summarize(days,binding,start,end)
            if item['id'] in requested:
                selected[item['id']]=spans
            seconds=dict.fromkeys(totals,0.)
            for a,b,state in spans:
                seconds[state]+=b-a
            result=_metrics(seconds)
            policy=saved_target(manager,item['id']) if item['id'] else None
            target=target_result(result['availability'],result['coverage'],policy['target'],policy['minimum_coverage']) if policy else None
            downtime=[{'start':a,'end':b,'seconds':b-a,'incomplete':True,'start_clipped':a==start,'end_clipped':b==end} for a,b,state in spans if state=='DOWN']
            for k,v in seconds.items():
                totals[k]+=v
            for k,v in sources.items():
                source_counts[k]+=v
            entry={**item,**result,'target':target,'downtime':downtime,'outage_evidence':evidence,**sources}
            if business:
                if calendar_windows is None:
                    bt=business_seconds([{'start':a,'end':b,'state':state} for a,b,state in spans],start,end,opening,closing)
                else:
                    from .site_business_calendar import clip
                    clipped=clip(spans,calendar_windows)
                    bt=dict.fromkeys(totals,0.)
                    for a,b,state in clipped:
                        bt[state]+=b-a
                        if state=='DOWN':
                            business_outages.append({**item,'start':a,'end':b,'seconds':b-a,'incomplete':True})
                entry['business']=_metrics(bt)
                for k,v in bt.items():
                    business_total[k]+=v
            sensors.append(entry)
            configured.add(item['device'])
            if item['id']:
                represented.add(item['device'])
            outages.extend({**item,**d} for d in downtime)
        outages.sort(key=lambda x:(-x['seconds'], x['start'],x['device'],x['sensor_type'],x['resource']))
        business_outages.sort(key=lambda x:(-x['seconds'],x['start'],x['device'],x['sensor_type'],x['resource']))
        site_metrics=_metrics(totals)
        service=None
        if requested:
            service_spans=required_service([selected[x] for x in requested],start,end)
            service=service_metrics(service_spans,requested)
            service['target']=target_result(service['availability'],service['coverage'],report_target,report_coverage)
            if business:
                if calendar_windows is None:
                    bt=business_seconds([{'start':a,'end':b,'state':state} for a,b,state in service_spans],start,end,opening,closing)
                    service['business']=_metrics(bt)
                else:
                    from .site_business_calendar import clip
                    service['business']=service_metrics(clip(service_spans,calendar_windows),requested)
                service['business']['target']=target_result(service['business']['availability'],service['business']['coverage'],report_target,report_coverage)
        return {'site':site,'start':start,'end':end,'member_count':len(members),'represented_devices':len(represented),
                'excluded_members':len(members)-len(configured),'configured_devices':len(configured),
                'expected_sensors':len(candidates),'unmaterialized_sensors':sum(not x['id'] for x in candidates),
                'sensors':sensors,**site_metrics,**source_counts,
                'report_target':target_result(site_metrics['availability'],site_metrics['coverage'],report_target,report_coverage),
                'required_service':service,'downtime_count':len(outages),
                'downtime':outages[:MAX_OUTAGES],'downtime_truncated':len(outages)>MAX_OUTAGES,
                'business':{'opening':opening,'closing':closing,**_metrics(business_total),
                            **({'calendar':dict(calendar),'calendar_period_seconds':sum(b-a for a,b in calendar_windows),
                                'downtime_count':len(business_outages),'downtime':business_outages[:MAX_OUTAGES],
                                'downtime_truncated':len(business_outages)>MAX_OUTAGES} if calendar_windows is not None else {})} if business else None}
