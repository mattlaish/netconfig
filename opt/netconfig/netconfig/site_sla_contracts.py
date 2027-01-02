"""Explicit, prospective Site SLA contracts over existing scope-bound evidence.

A contract fixes an agreed denominator, not a reconstruction of actual historic
membership. No new acquisition, stop or notification authority. UTC windows are
resolved at review and stored, not recalculated under future timezone rules.
"""
import hashlib
import json
import re
import secrets
import time
import unicodedata

from . import site_availability as sla, site_business_calendar as calendar
from .availability_daily import saved_target, target_result
from .availability_reports import _number
from .history_rollup import day_start, summary_since
from .optional_features import enabled
from .restore_fence import pair_current
from .site_snmp_controller import table_present, write_transaction
from .topology_snapshot import snapshot

DAY = 86400
MAX_REVISIONS = 128
MAX_SHIFTS = 4
MAX_NAMED_SERVICES = 8
MAX_BODY = 131072


def _ready(manager):
    if not enabled(manager, 'site_collectors') or not enabled(manager, 'availability_reports'):
        raise ValueError('Site collectors and availability reports must be on.')
    if getattr(manager.db.conn, 'dialect', 'sqlite') != 'sqlite':
        raise ValueError('Saved Site SLA contracts currently require local SQLite.')


def _canonical(obj):
    return json.dumps(obj, ensure_ascii=True, sort_keys=True, separators=(',', ':'), allow_nan=False)


def _digest(raw):
    return hashlib.sha256(raw.encode('utf-8')).hexdigest()


def _rows(conn, site):
    rows = conn.execute('SELECT id,site,effective_at,expires_at,actor,digest FROM site_sla_contracts '
                        'WHERE site=? ORDER BY effective_at DESC LIMIT ?', (site, MAX_REVISIONS+1)).fetchall()
    if len(rows)>MAX_REVISIONS:
        raise ValueError('Saved contract revision budget exceeded.')
    return [dict(r) for r in rows]


def revisions(manager, site):
    _ready(manager)
    with snapshot(manager.db.conn):
        return _rows(manager.db.conn, site)


def _calendar(start, end, rule):
    if not isinstance(rule, dict) or set(rule) != {'shifts','weekdays','holidays','makeup','zone'}:
        raise ValueError('Invalid saved calendar.')
    shifts=rule['shifts']
    if not isinstance(shifts,list) or not 1<=len(shifts)<=MAX_SHIFTS:
        raise ValueError('Choose one to four shifts.')
    if any(not isinstance(s,str) or not re.fullmatch(r'[0-9]{2}:[0-9]{2}-[0-9]{2}:[0-9]{2}',s) for s in shifts):
        raise ValueError('Use HH:MM-HH:MM for each shift.')
    if len(set(shifts))!=len(shifts):
        raise ValueError('Duplicate shift.')
    # Reject overlap in a weekly pattern, including cross-midnight carry.
    # Holidays/make-up dates may only remove or add whole anchored shifts.
    minutes=[]
    for s in shifts:
        a,b=map(calendar._minutes,s.split('-'))
        if a==b:
            raise ValueError('Shift start and end must differ.')
        minutes.extend([(a,b)] if a<b else [(a,1440),(0,b)])
    ordered=sorted((a,b) for a,b in minutes if a<b)
    if any(b>c for (_,b),(c,_) in zip(ordered,ordered[1:], strict=False)):
        raise ValueError('Overlapping shifts.')
    spans=[]
    for s in shifts:
        a,b=s.split('-')
        spans.extend(calendar.windows(start,end,a,b,weekdays=rule['weekdays'],holidays=rule['holidays'],
                                      makeup=rule['makeup'],zone=rule['zone'],overnight=b<a))
    out=[]
    for a,b in sorted(spans):
        if out and a<=out[-1][1]:
            out[-1][1]=max(b,out[-1][1])
        else:
            out.append([a,b])
    return out


def _named_services(services, allowed):
    if services is None:
        return []
    if not isinstance(services,list) or len(services)>MAX_NAMED_SERVICES:
        raise ValueError('Choose up to eight named services.')
    out=[]; names=set(); identities=set()
    for item in services:
        if not isinstance(item,dict) or set(item) not in ({'name','required','target','coverage'}, {'name','required','target','coverage','service_id'}):
            raise ValueError('Invalid named service definition.')
        name=item['name']; ids=item['required']
        if (not isinstance(name,str) or not 1<=len(name)<=64 or name!=name.strip() or '|' in name or
                any(unicodedata.category(ch).startswith('C') for ch in name) or name.casefold() in names):
            raise ValueError('Use distinct nonempty service names of at most 64 characters.')
        if (not isinstance(ids,list) or not 1<=len(ids)<=sla.MAX_SERVICE_SENSORS or
                any(not isinstance(x,str) or x not in allowed for x in ids) or len(set(ids))!=len(ids)):
            raise ValueError('Choose 1–8 distinct configured Site Sensors per named service.')
        if target_result(None,None,item['target'],item['coverage']) is None:
            raise ValueError('Both named service targets are required.')
        names.add(name.casefold())
        definition={'name':name,'required':list(ids),'target':item['target'],'coverage':item['coverage']}
        if 'service_id' in item:
            ident=item['service_id']
            if not isinstance(ident,str) or not (ident=='new' or re.fullmatch(r'[a-f0-9]{32}',ident)):
                raise ValueError('Choose new or a reviewed stable service ID.')
            if ident!='new' and ident in identities:
                raise ValueError('Duplicate stable service ID.')
            identities.add(ident)
            definition['service_id']=ident
        out.append(definition)
    return out


def _draft(manager, site, days, rule, required, target, coverage, now, services=None, *, frozen=None):
    _ready(manager)
    if not isinstance(site,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,64}',site):
        raise ValueError('Choose an existing Site.')
    if type(days) is not int or not 1<=days<=30:
        raise ValueError('Choose 1–30 calendar days for the contract.')
    if not isinstance(required,list) or len(required)>sla.MAX_SERVICE_SENSORS or any(not isinstance(x,str) or not x or len(x)>64 for x in required) or len(set(required))!=len(required):
        raise ValueError('Choose up to eight distinct required Sensor IDs.')
    goal=target_result(None,None,target,coverage)
    if goal is None:
        raise ValueError('Both Site targets are required.')
    start=day_start(now);expires=start+days*DAY
    if frozen is None:
        windows=_calendar(start,expires,rule)
    else:
        start,expires=frozen['calendar_start'],frozen['expires_at']
        if not start<=now<expires:
            raise ValueError('An unexpired Site contract is required.')
        windows=frozen['windows']
    conn=manager.db.conn
    if not table_present(conn,'site_collectors'):
        raise ValueError('Choose an existing Site.')
    row=conn.execute('SELECT * FROM site_collectors WHERE site=?',(site,)).fetchone()
    if not row or not row['enabled'] or not row['instance'] or not pair_current(manager.paths.home,row['token_hash']):
        raise ValueError('A currently enabled and paired Site is required.')
    if not table_present(conn,'site_roster_checkpoints'):
        raise ValueError('Site roster history is unavailable.')
    checkpoint=conn.execute('SELECT revision,recorded_at,body FROM site_roster_checkpoints WHERE site=? ORDER BY revision DESC LIMIT 1',(site,)).fetchone()
    if not checkpoint:
        raise ValueError('Site roster history is unavailable.')
    roster=json.loads(checkpoint['body'])
    members=conn.execute('SELECT device FROM site_device_assignments WHERE site=? ORDER BY device LIMIT ?', (site,sla.MAX_MEMBERS+1)).fetchall()
    if not members or len(members)>sla.MAX_MEMBERS:
        raise ValueError('Site membership unavailable or exceeds budget.')
    roster_members=roster.get('members',[])
    if (roster.get('generation')!=row['generation'] or roster.get('enabled') is not True or
            [x['name'] for x in roster_members]!=[x['device'] for x in members]):
        raise ValueError('Current roster does not match Site membership.')
    candidates=sla._expected(manager,members)
    if not candidates:
        raise ValueError('No supported configured Sensors for the contract.')
    if not set(required)<={x['id'] for x in candidates if x['id']}:
        raise ValueError('Required Sensors must belong to this configured Site.')
    named=_named_services(services,{x['id'] for x in candidates if x['id']})
    for item in candidates:
        binding=sla._scope(manager,site,row,manager.inv.get(item['device']),roster)
        if not binding:
            raise ValueError('Current roster authority is incomplete; review again after synchronization.')
        item['binding']=binding[0]
        item['member_since']=binding[1]
        policy=saved_target(manager,item['id']) if item['id'] else None
        item['target']={k:policy[k] for k in ('target','minimum_coverage')} if policy else None
        if policy:
            target_result(None,None,policy['target'],policy['minimum_coverage'])
    previous=_rows(conn,site)
    if len(previous)>=MAX_REVISIONS:
        raise ValueError('Saved contract revision limit reached; existing history is preserved.')
    if previous and now<=previous[0]['effective_at']:
        raise ValueError('Clock has not advanced beyond the last contract.')
    # Existing four-field definitions stay revision-local. Only an explicitly
    # selected ID from the immediate predecessor may continue an identity.
    lineage=_service_lineage(conn,site,list(reversed(previous)))
    active=lineage['active']
    for item in named:
        ident=item.get('service_id')
        if ident=='new':
            # Deterministic within the reviewed predecessor and name, so save
            # recomputes the same digest without side effects during preview.
            ident=_digest(_canonical(['site-service-v1',site,previous[0]['id'] if previous else None,item['name']]))[:32]
            if ident in lineage['seen']:
                raise ValueError('Stable service identity collision.')
            item['service_id']=ident
        elif ident is not None and ident not in active:
            raise ValueError('Stable service ID is not in the immediate predecessor; create new instead.')
    if len({i['service_id'] for i in named if 'service_id' in i})!=sum('service_id' in i for i in named):
        raise ValueError('Duplicate stable service ID.')
    obj={'schema':1,'site':site,'previous':previous[0]['id'] if previous else None,
         'days':days,'calendar_start':start,'expires_at':expires,'calendar':rule,'windows':windows,
         'members':[x['device'] for x in members],
         'roster_checkpoint':{'revision':checkpoint['revision'],'recorded_at':checkpoint['recorded_at'],
                              'generation':roster['generation'],'members':roster_members},
         'sensors':candidates,'required':required,
         'target':target,'coverage':coverage}
    if named:
        obj['named_services']=named
    raw=_canonical(obj)
    if len(raw.encode())>MAX_BODY:
        raise ValueError('Contract exceeds stored body budget.')
    return obj,_digest(raw)


def preview(manager, site, days, rule, required, target, coverage, *, services=None):
    with snapshot(manager.db.conn):
        return _draft(manager,site,days,rule,required,target,coverage,time.time(),services)


def save(manager, site, days, rule, required, target, coverage, review, actor, *, services=None):
    _ready(manager)
    if not isinstance(review,str) or not re.fullmatch(r'[a-f0-9]{64}',review):
        raise ValueError('Review the contract before saving.')
    conn=manager.db.conn
    with write_transaction(conn):
        now=time.time()
        obj,digest=_draft(manager,site,days,rule,required,target,coverage,now,services)
        if not secrets.compare_digest(digest,review):
            raise ValueError('Reviewed Site contract changed; preview again.')
        ident=secrets.token_hex(16)
        actor=str(actor)[:128]
        record=_canonical({'definition':obj,'effective_at':now,'actor':actor,'id':ident,'review_digest':digest})
        if len(record)>MAX_BODY:
            raise ValueError('Contract exceeds stored body budget.')
        record_digest=_digest(record)
        conn.execute('INSERT INTO site_sla_contracts(id,site,effective_at,expires_at,actor,body,digest) VALUES(?,?,?,?,?,?,?)',
                     (ident,site,now,obj['expires_at'],actor,record,record_digest))
        manager.db.audit(actor,'site_sla_contract_save',site,_canonical({'id':ident,'digest':record_digest,'review_digest':digest,'previous':obj['previous']}))
    return ident


def _load(conn,site,ident):
    row=conn.execute('SELECT * FROM site_sla_contracts WHERE site=? AND id=?',(site,ident)).fetchone()
    if not row:
        raise ValueError('Saved contract not found.')
    row=dict(row)
    raw=row['body']
    if not isinstance(raw,str) or len(raw)>MAX_BODY or _digest(raw)!=row['digest']:
        raise ValueError('Invalid stored contract digest.')
    try:
        record=json.loads(raw)
        obj=record['definition']
        if (record['id']!=row['id'] or record['actor']!=row['actor'] or record['effective_at']!=row['effective_at'] or
                record['review_digest']!=_digest(_canonical(obj)) or obj.get('schema')!=1 or obj.get('site')!=site or
                obj.get('expires_at')!=row['expires_at'] or not obj['calendar_start']<=row['effective_at']<row['expires_at'] or
                not 1<=len(obj['sensors'])<=sla.MAX_SENSORS):
            raise ValueError('invalid')
        named=_named_services(obj.get('named_services'),{item['id'] for item in obj['sensors'] if item['id']})
        if any(item.get('service_id')=='new' for item in named):
            raise ValueError('Unresolved stable service ID.')
    except (TypeError,KeyError,AttributeError,ValueError) as exc:
        raise ValueError('Invalid stored contract.') from exc
    successor=conn.execute('SELECT effective_at FROM site_sla_contracts WHERE site=? AND effective_at>? ORDER BY effective_at LIMIT 1',
                           (site,row['effective_at'])).fetchone()
    row['valid_until']=min(row['expires_at'],successor['effective_at']) if successor else row['expires_at']
    return row,obj


def _service_lineage(conn,site,rows):
    """Reconstruct explicit stable IDs from immutable, complete revision chain.

    Expiry ends coverage, not identity. An omitted ID is retired permanently;
    a later same-name service must acquire a new ID. Legacy names never link.
    """
    seen={}; active={}; previous=None; last_effective=None
    for meta in rows:
        row,obj=_load(conn,site,meta['id'])
        if obj['previous']!=previous or (last_effective is not None and row['effective_at']<=last_effective):
            raise ValueError('Invalid saved contract revision chain.')
        current={item['service_id']:item for item in obj.get('named_services',[]) if 'service_id' in item}
        for ident in active.keys()-current.keys():
            seen[ident]['retired_at']=row['effective_at']
        for ident,item in current.items():
            if ident in seen and ident not in active:
                raise ValueError('Retired stable service ID reused.')
            if ident not in seen:
                expected=_digest(_canonical(['site-service-v1',site,previous,item['name']]))[:32]
                if ident!=expected:
                    raise ValueError('Invalid stable service origin.')
                seen[ident]={'service_id':ident,'created_at':row['effective_at'],'retired_at':None}
            seen[ident].update(name=item['name'],last_revision=row['id'],valid_until=row['valid_until'])
        active=current;previous=row['id'];last_effective=row['effective_at']
    return {'seen':seen,'active':active}


def service_catalog(manager,site,*,now=None):
    _ready(manager)
    now=time.time() if now is None else now
    if not _number(now):
        raise ValueError('Invalid catalog time.')
    conn=manager.db.conn
    with snapshot(conn):
        lineage=_service_lineage(conn,site,list(reversed(_rows(conn,site))))
        return [{**item,'state':('RETIRED' if item['retired_at'] is not None else
                 'EXPIRED' if now>=item['valid_until'] else 'ACTIVE')}
                for item in lineage['seen'].values()]



def _service_change(manager, site, predecessor, operation, service_id, definition, now):
    """Review exactly one stable service change against an unexpired contract.

    A service edit cannot extend the contract or change its Site denominator,
    calendar, other services or frozen goals. Current authority must still
    match; a full contract review is required otherwise.
    """
    _ready(manager)
    conn=manager.db.conn
    rows=_rows(conn,site)
    if not rows or rows[0]['id']!=predecessor:
        raise ValueError('Latest contract changed; reload the service catalog.')
    row,old=_load(conn,site,predecessor)
    if not row['effective_at']<now<row['valid_until']:
        raise ValueError('An unexpired Site contract is required.')
    items=old.get('named_services',[])[:]
    if definition is not None and (not isinstance(definition,dict) or set(definition)!={'name','required','target','coverage'}):
        raise ValueError('Invalid service definition fields.')
    if operation=='create':
        if service_id or not isinstance(definition,dict):
            raise ValueError('Choose a new service definition.')
        items.append({**definition,'service_id':'new'})
    elif operation in ('update','retire'):
        indexes=[i for i,item in enumerate(items) if item.get('service_id')==service_id and 'service_id' in item]
        if len(indexes)!=1:
            raise ValueError('Choose an active stable service ID.')
        index=indexes[0]
        if operation=='retire':
            if definition is not None:
                raise ValueError('Retirement cannot change a service definition.')
            items.pop(index)
        else:
            if not isinstance(definition,dict):
                raise ValueError('Choose a service definition.')
            item={**definition,'service_id':service_id}
            if item==items[index]:
                raise ValueError('No service changes to save.')
            items[index]=item
    else:
        raise ValueError('Choose create, update or retire.')
    # Existing full contract validation supplies current authority and identity
    # allocation. Reuse the saved calendar, not current time-zone rules.
    obj,digest=_draft(manager,site,old['days'],old['calendar'],old['required'],
                     old['target'],old['coverage'],now,items,frozen=old)
    protected=set(old)|set(obj)
    protected-={'previous','named_services'}
    if any(old.get(k)!=obj.get(k) for k in protected):
        raise ValueError('Site scope or goals changed; review a full Site contract first.')
    return obj,digest


def preview_service_change(manager,site,predecessor,operation,service_id,definition):
    with snapshot(manager.db.conn):
        return _service_change(manager,site,predecessor,operation,service_id,definition,time.time())


def save_service_change(manager,site,predecessor,operation,service_id,definition,review,actor):
    if not isinstance(review,str) or not re.fullmatch(r'[a-f0-9]{64}',review):
        raise ValueError('Review the service change before saving.')
    conn=manager.db.conn
    with write_transaction(conn):
        now=time.time()
        obj,digest=_service_change(manager,site,predecessor,operation,service_id,definition,now)
        if not secrets.compare_digest(digest,review):
            raise ValueError('Reviewed service change changed; preview again.')
        ident=secrets.token_hex(16)
        actor=str(actor)[:128]
        record=_canonical({'definition':obj,'effective_at':now,'actor':actor,'id':ident,'review_digest':digest})
        if len(record)>MAX_BODY:
            raise ValueError('Contract exceeds stored body budget.')
        record_digest=_digest(record)
        conn.execute('INSERT INTO site_sla_contracts(id,site,effective_at,expires_at,actor,body,digest) VALUES(?,?,?,?,?,?,?)',
                     (ident,site,now,obj['expires_at'],actor,record,record_digest))
        manager.db.audit(actor,'site_sla_contract_save',site,_canonical({'id':ident,'digest':record_digest,'review_digest':digest,'previous':predecessor,
                                                                        'service_operation':operation,'service_id':service_id}))
    return ident


def report(manager,site,ident,*,now=None):
    """One explicit revision, clipped to its effective lifetime and existing retention.

    Unknown evidence remains unknown, including unmaterialized at save time.
    Missing historical contract time is not given a made-up denominator.
    """
    _ready(manager)
    now=time.time() if now is None else now
    if not _number(now):
        raise ValueError('Invalid report time.')
    conn=manager.db.conn
    with snapshot(conn):
        row,obj=_load(conn,site,ident)
        start=max(row['effective_at'],summary_since(now));end=min(now,row['valid_until'])
        if start>=end:
            raise ValueError('No retained time within this contract revision.')
        return _report_range(conn,row,obj,start,end,now,{'raw':sla.MAX_ROWS,'archive':sla.MAX_ARCHIVED_SPANS})


def _report_range(conn,row,obj,start,end,now,budgets,*,revision_evidence=None):
    """Evaluate one non-overlapping slice with a caller-owned report budget."""
    windows=[(max(start,a),min(end,b)) for a,b in obj['windows'] if max(start,a)<min(end,b)]
    all_seconds=dict.fromkeys(('UP','DOWN','UNKNOWN','PAUSED'),0.)
    business=dict.fromkeys(all_seconds,0.); selected={}; sensors=[]; outages=[]; business_outages=[]
    required_ids=set(obj['required'])
    for definition in obj.get('named_services',[]):
        required_ids.update(definition['required'])
    for item in obj['sensors']:
        days=[]
        binding=(item['binding'],item['member_since'])
        spans,sources=sla._intervals(conn,item['id'],binding,start,end,now,budgets,episode_days=days)
        from .site_outage_evidence import summarize
        evidence=summarize(days,binding,start,end)
        if revision_evidence is not None:
            from .site_revision_events import record_sensor
            record_sensor(revision_evidence['sensors'],row['id'],item,binding,start,end,days)
        if item['id'] in required_ids:
            selected[item['id']]=spans
        result=sla.service_metrics(spans,[item['id']]); bs=sla.service_metrics(calendar.clip(spans,windows),[item['id']])
        for k in all_seconds:
            all_seconds[k]+=result['seconds'][k];business[k]+=bs['seconds'][k]
        policy=item['target']; target=target_result(result['availability'],result['coverage'],policy['target'],policy['minimum_coverage']) if policy else None
        sensors.append({**item,'metrics':result,'business':bs,'evaluation':target,'outage_evidence':evidence,**sources})
        outages.extend({**d,'device':item['device'],'sensor_type':item['sensor_type'],'resource':item['resource']} for d in result['downtime'])
        business_outages.extend({**d,'device':item['device'],'sensor_type':item['sensor_type'],'resource':item['resource']} for d in bs['downtime'])
    result=sla._metrics(all_seconds); bt=sla._metrics(business)
    for r in (result,bt):
        r['target']=target_result(r['availability'],r['coverage'],obj['target'],obj['coverage'])
    def evaluate_service(ids,target,coverage,service_id=None):
        spans=sla.required_service([selected[x] for x in ids],start,end)
        if revision_evidence is not None and service_id:
            from .site_revision_events import record_service
            members=[(x['id'],x['binding'],x['member_since']) for x in obj['sensors'] if x['id'] in ids]
            record_service(revision_evidence['services'],row['id'],service_id,members,start,end,spans)
        result=sla.service_metrics(spans,ids)
        result['business']=sla.service_metrics(calendar.clip(spans,windows),ids)
        for r in (result,result['business']):
            r['target']=target_result(r['availability'],r['coverage'],target,coverage)
        return result
    service=evaluate_service(obj['required'],obj['target'],obj['coverage']) if obj['required'] else None
    named=[{'name':definition['name'],**({'service_id':definition['service_id']} if 'service_id' in definition else {}),**evaluate_service(definition['required'],definition['target'],definition['coverage'],definition.get('service_id'))}
           for definition in obj.get('named_services',[])]
    for r,ds,key in ((result,outages,'metrics'),(bt,business_outages,'business')):
        ds.sort(key=lambda x:(-x['seconds'],x['start'],x['device'],x['resource']))
        r['downtime']=ds[:sla.MAX_OUTAGES]
        r['downtime_count']=sum(x[key]['downtime_count'] for x in sensors)
        r['downtime_truncated']=r['downtime_count']>sla.MAX_OUTAGES
    return {'contract':{k:v for k,v in row.items() if k!='body'},'definition':obj,'start':start,'end':end,
            'retention_clipped':start>row['effective_at'],'site':result,'business':bt,'service':service,'named_services':named,'sensors':sensors}


def history(manager,site,start,end,*,now=None):
    """Across prospective revisions, with explicit uncovered wall-clock gaps.

    Aggregate sensor-seconds only where a saved contract defines the denominator.
    Never apply today's roster, calendar or targets to an uncontracted interval.
    Target decisions and service definitions remain revision-local.
    """
    _ready(manager)
    now=time.time() if now is None else now
    if not all(_number(x) for x in (start,end,now)) or not 0<=summary_since(now)<=start<end<=now:
        raise ValueError('Choose a past period within thirty UTC+8 calendar days.')
    if not isinstance(site,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,64}',site):
        raise ValueError('Choose an existing Site.')
    conn=manager.db.conn
    with snapshot(conn):
        rows=list(reversed(_rows(conn,site)))
        if not rows and not conn.execute('SELECT 1 FROM site_collectors WHERE site=?',(site,)).fetchone():
            raise ValueError('Choose an existing Site.')
        lineage=_service_lineage(conn,site,rows)
        budgets={'raw':sla.MAX_ROWS,'archive':sla.MAX_ARCHIVED_SPANS}
        totals={k:dict.fromkeys(('UP','DOWN','UNKNOWN','PAUSED'),0.) for k in ('site','business')}
        outages={k:[] for k in totals}; counts=dict.fromkeys(totals,0)
        segments=[]; gaps=[]; cursor=start; previous=None; last_effective=None
        revision_evidence={'sensors':{},'services':{}}
        for meta in rows:
            row,obj=_load(conn,site,meta['id'])
            if obj['previous']!=previous or (last_effective is not None and row['effective_at']<=last_effective):
                raise ValueError('Invalid saved contract revision chain.')
            previous=row['id']; last_effective=row['effective_at']
            a=max(start,row['effective_at']); b=min(end,row['valid_until'])
            if a>=b:
                continue
            if a<cursor:
                raise ValueError('Overlapping saved contract revisions.')
            if cursor<a:
                gaps.append({'start':cursor,'end':a,'seconds':a-cursor})
            r=_report_range(conn,row,obj,a,b,now,budgets,revision_evidence=revision_evidence)
            # Keep revision-local target/service results and denominator for audit.
            segments.append({'id':row['id'],'start':a,'end':b,'sensor_count':len(obj['sensors']),
                             'site':r['site'],'business':r['business'],'service':r['service'],'named_services':r['named_services'],
                             'target':obj['target'],'coverage':obj['coverage']})
            for k in totals:
                for state,value in r[k]['seconds'].items():
                    totals[k][state]+=value
                counts[k]+=r[k]['downtime_count']
                outages[k].extend({**d,'revision':row['id']} for d in r[k]['downtime'])
            cursor=b
        if cursor<end:
            gaps.append({'start':cursor,'end':end,'seconds':end-cursor})
        result={}
        for k in totals:
            ds=sorted(outages[k],key=lambda d:(-d['seconds'],d['start'],d['revision'],d['device'],d['resource']))
            result[k]={**sla._metrics(totals[k]),'downtime_count':counts[k],
                       'downtime':ds[:sla.MAX_OUTAGES],'downtime_truncated':counts[k]>sla.MAX_OUTAGES}
        uncovered=sum(g['seconds'] for g in gaps)
        from .site_revision_events import sensor_history, service_history
        linked_history=sensor_history(revision_evidence['sensors'])
        composite_history=service_history(revision_evidence['services'])
        stable=[]
        for ident,item in lineage['seen'].items():
            slices=[(seg,svc) for seg in segments for svc in seg['named_services'] if svc.get('service_id')==ident]
            if not slices:
                continue
            entry={**item,'segments':[{'revision':seg['id'],'start':seg['start'],'end':seg['end'],
                       'name':svc['name'],'target':svc['target'],'business_target':svc['business']['target']}
                       for seg,svc in slices],
                   'contracted_seconds':sum(seg['end']-seg['start'] for seg,_ in slices)}
            entry['uncontracted_seconds']=end-start-entry['contracted_seconds']
            for key in ('service','business'):
                state=dict.fromkeys(('UP','DOWN','UNKNOWN','PAUSED'),0.)
                ds=[]; count=0
                for seg,svc in slices:
                    m=svc if key=='service' else svc['business']
                    for k,v in m['seconds'].items():
                        state[k]+=v
                    count+=m['downtime_count']
                    ds.extend({**out,'revision':seg['id']} for out in m['downtime'])
                ds.sort(key=lambda out:(-out['seconds'],out['start'],out['revision']))
                entry[key]={**sla._metrics(state),'downtime':ds[:sla.MAX_OUTAGES],
                            'downtime_count':count,'downtime_truncated':count>sla.MAX_OUTAGES}
            entry['observed_outage_episodes']=composite_history[ident]
            stable.append(entry)
        return {'start':start,'end':end,'site':result['site'],'business':result['business'],
                **({'stable_services':stable} if stable else {}),
                'sensor_outage_history':linked_history,
                'segments':segments,'gaps':gaps,'uncontracted_seconds':uncovered,
                'contracted_seconds':(end-start)-uncovered,
                'contract_time_coverage':100*((end-start)-uncovered)/(end-start)}
