"""Historical LLDP/CDP visible-cache lifecycle, never a link deletion authority."""
import json
import re
from . import snmp, topology, site_snmp_quality as quality
from . import site04_disappearance as identity, site04_route_complete as boundary
from . import site04_positive_network as positive

FLAG = 'adjacency_lifecycle'
FIELD = 'adjacency_view_evidence'
ENV = 'NETCONFIG_SITE04_ADJACENCY_LIFECYCLE'
STATS_FLAG = 'lldp_cache_stats'
STATS_ENV = 'NETCONFIG_SITE04_LLDP_CACHE_STATS'
STATS_FIELD = 'cache_statistics'
PORT_AGEOUT_ROOT = '.1.0.8802.1.1.2.1.2.7.1.7'
# LLDP-MIB read-only scalars: TimeTicks and four Counter32 values.
STATS_OIDS = {name: f'.1.0.8802.1.1.2.1.2.{i}.0' for i, name in enumerate(
    ('last_change_ticks', 'inserts', 'deletes', 'drops', 'ageouts'), 1)}
CATEGORIES = frozenset({'lldp','cdp'})
MAX_PORTS = 128
MAX_AGE = 900
CDP_DEVICE_ID = ".1.3.6.1.4.1.9.9.23.1.3.4.0"
CDP_GLOBAL = '.1.3.6.1.4.1.9.9.23.1.3.1.0'
PORT_ROOT = {'lldp':'1.0.8802.1.1.2.1.1.6.1.2', 'cdp':'1.3.6.1.4.1.9.9.23.1.1.1.1.2'}
PORT_IDS = {'lldp':('1.0.8802.1.1.2.1.3.7.1.2','1.0.8802.1.1.2.1.3.7.1.3'),
            'cdp':('1.3.6.1.2.1.31.1.1.1.1',)}
BASE = {'lldp':topology.LLDP_REM_BASE,'cdp':topology.CDP_CACHE_BASE}
TABLE = {k:v.rsplit('.',1)[0] for k,v in BASE.items()}
FAILURES = (snmp.SNMPError, TimeoutError, ValueError, TypeError, KeyError, OSError, OverflowError)


def validate_job(job):
    if STATS_FLAG in job and (job[STATS_FLAG] is not True or job.get(FLAG) is not True
                              or job.get('target') != 'lldp'):
        raise ValueError('LLDP statistics require negotiated LLDP lifecycle assignment')
    if FLAG in job and (job[FLAG] is not True or job.get('target') not in CATEGORIES
            or job.get('positive_network_resources') is not True or job.get('chunked') is not True
            or job.get('version')!='v3' or 'route_scope' in job
            or not snmp.V3Params(**job['credential']).auth_proto):
        raise ValueError('Adjacency evidence requires authenticated positive-only assignment')


def _octets(v):
    if not isinstance(v,bytes) or not 1<=len(v)<=255 or not any(v):
        raise ValueError('Invalid identity octets')
    return v.hex()


def _unhex(v):
    if not isinstance(v,str) or not re.fullmatch(r'(?:[0-9a-f]{2}){1,255}',v):
        raise ValueError('Invalid identity encoding')
    b=bytes.fromhex(v)
    _octets(b)
    return b


def _typed(v):
    if type(v) is int and 0<=v<2**32:
        return ['int',v]
    if isinstance(v,bytes) and len(v)<=4096:
        return ['bytes',v.hex()]
    # Other SNMP syntaxes may be valid for display but cannot grant completeness.
    raise ValueError('Unsupported adjacency raw value')


def _value(v):
    if not isinstance(v,list) or len(v)!=2:
        raise ValueError('Invalid typed value')
    kind,val=v
    if kind=='int' and quality.uint(val):
        return val
    if kind=='bytes' and isinstance(val,str) and re.fullmatch(r'(?:[0-9a-f]{2}){0,4096}',val):
        return bytes.fromhex(val)
    raise ValueError('Invalid raw value')


def _scan(job,kwargs,root,limit):
    """Explicit non-exception boundary, unlike the ordinary positive walk."""
    cursor=root; rows=[]
    for _ in range(limit+1):
        oid,value=boundary._next(job,kwargs,cursor)
        if not oid.startswith(root+'.'):
            boundary._outside(root,cursor,oid)
            return rows,oid
        if len(rows)>=limit:
            raise ValueError('Adjacency scan budget exceeded')
        rows.append([oid,_typed(value)]); cursor=oid
    raise ValueError('Adjacency scan incomplete')


def _table(category, raw):
    if not isinstance(raw,list) or len(raw)>512:
        raise ValueError('Invalid adjacency table')
    root=BASE[category]; width=3 if category=='lldp' else 2
    grouped={}; previous=boundary._oid(root); formatted=[]
    for item in raw:
        if not isinstance(item,list) or len(item)!=2:
            raise ValueError('Invalid raw row')
        oid,value=item; order=boundary._oid(oid)
        if order<=previous or not oid.startswith(root+'.'):
            raise ValueError('Invalid raw order')
        previous=order; suffix=oid[len(root)+1:].split('.')
        if len(suffix)!=width+1 or not all(positive.canonical_uint(p,2**32-1) for p in suffix):
            raise ValueError('Invalid adjacency index')
        col,*index=suffix; port=index[-2]
        if not 0<int(port)<2**31 or not 0<int(index[-1])<2**31:
            raise ValueError('Invalid port or remote index')
        val=_value(value); grouped.setdefault(tuple(index),{})[col]=val
        formatted.append([oid,snmp._fmt_value(val)])
    entries={}
    for idx,cols in grouped.items():
        if category=='lldp':
            cs,ps=cols.get('4'),cols.get('6')
            if type(cs) is not int or type(ps) is not int or not 1<=cs<=7 or not 1<=ps<=7:
                raise ValueError('Unproved LLDP subtype')
            remote=(str(cs),_octets(cols.get('5')),str(ps),_octets(cols.get('7')))
        else:
            remote=(_octets(cols.get('6')),_octets(cols.get('7')))
        key=(idx[-2],*remote)
        if key in entries:
            raise ValueError('Ambiguous remote identity')
        entries[key]='.'.join(idx)
    return entries,formatted


def _ports(category, ports):
    if not isinstance(ports,list) or not 1<=len(ports)<=MAX_PORTS:
        raise ValueError('Missing or oversized local ports')
    out={}; ids=set(); prev=0
    for p in ports:
        if not isinstance(p,list) or len(p)!=4:
            raise ValueError('Invalid port evidence')
        idx,mode,subtype,ident=p
        if not positive.canonical_uint(idx,2**31-1) or int(idx)<=prev or type(mode) is not int:
            raise ValueError('Invalid local index')
        prev=int(idx); _unhex(ident)
        if category=='lldp':
            if mode not in (1,2,3,4) or type(subtype) is not int or not 1<=subtype<=7:
                raise ValueError('Invalid LLDP port mode')
        elif mode not in (1,2) or subtype is not None:
            raise ValueError('Invalid CDP port mode')
        if (subtype,ident) in ids:
            raise ValueError('Ambiguous local port identity')
        ids.add((subtype,ident)); out[idx]=(mode,subtype,ident)
    return out


def _local(category, local):
    if category=='lldp':
        if not isinstance(local,list) or len(local)!=2 or type(local[0]) is not int or not 1<=local[0]<=7:
            raise ValueError('Invalid local chassis')
        _unhex(local[1])
    else:
        if not isinstance(local,list) or len(local)!=2 or type(local[0]) is not int or local[0] not in (1,2):
            raise ValueError('Unknown global CDP mode')
        _unhex(local[1])


def validate(row):
    category=row['target']; p=row[FIELD]
    required = {'identity','uptime_before','uptime_after','raw','ports','local','boundaries'}
    if category not in CATEGORIES or not isinstance(p,dict) or set(p)-{STATS_FIELD} != required:
        raise ValueError('Invalid adjacency report')
    if STATS_FIELD in p and category != 'lldp':
        raise ValueError('LLDP statistics on non-LLDP report')
    ident=p['identity']
    if (not isinstance(ident,dict) or set(ident)!={'engine','boots'} or not isinstance(ident['engine'],str)
            or not re.fullmatch('[0-9a-f]{64}',ident['engine']) or type(ident['boots']) is not int or not 1<=ident['boots']<2147483647
            or not quality.uint(p['uptime_before']) or not quality.uint(p['uptime_after']) or p['uptime_before']>p['uptime_after']):
        raise ValueError('Invalid epoch bracket')
    if STATS_FIELD in p:
        stats = p[STATS_FIELD]
        if not isinstance(stats,dict) or set(stats)-{'port_ageouts'} != {'before','after'}:
            raise ValueError('Invalid LLDP statistics bracket')
        for sample in (stats['before'],stats['after']):
            if (not isinstance(sample,dict) or set(sample) != set(STATS_OIDS)
                    or not all(quality.uint(v) for v in sample.values())
                    or sample['last_change_ticks'] > p['uptime_before']):
                raise ValueError('Invalid LLDP statistics sample')
        if stats['before'] != stats['after']:
            raise ValueError('LLDP cache changed during observation')
    entries,formatted=_table(category,p['raw']); ports=_ports(category,p['ports']); _local(category,p['local'])
    if STATS_FIELD in p and 'port_ageouts' in p[STATS_FIELD]:
        counters = p[STATS_FIELD]['port_ageouts']
        if not isinstance(counters,dict) or set(counters) != {'before','after'}:
            raise ValueError('Invalid per-port age-out bracket')
        for sample in counters.values():
            if (not isinstance(sample,dict) or set(sample)!=set(ports)
                    or not all(quality.uint(v) for v in sample.values())):
                raise ValueError('Unanchored or invalid per-port age-out counters')
        if counters['before'] != counters['after']:
            raise ValueError('Unstable per-port age-out counters')
    if any(k[0] not in ports for k in entries):
        raise ValueError('Unanchored local port')
    d=quality.decode(row['detail']); table='lldp_remote' if category=='lldp' else 'cdp_cache'
    if d.get('resources') or d.get('resources_truncated'):
        raise ValueError('Incomplete resource view')
    if entries:
        if row['status']!='observed' or row.get('positive_only') is not True or (row['detail'] and d.get('tables',{}).get(table)!='walk_values_returned'):
            raise ValueError('Incomplete positive base')
        pairs=row['evidence']['remote'] if category=='lldp' else row['evidence']
        if sorted(pairs)!=sorted(formatted):
            raise ValueError('Raw view differs from admitted positive base')
    elif row['status']!='unknown' or d.get('reason')!='empty_unproven' or d.get('tables',{}).get(table)!='empty_unproven':
        raise ValueError('Unproved empty view')
    # Both sweeps end explicitly outside the table and local admin column.
    bs=p['boundaries']; root=TABLE[category]; portroot=PORT_ROOT[category]
    if not isinstance(bs,list) or len(bs)!=4:
        raise ValueError('Missing scan boundaries')
    for i in (0,2):
        boundary._outside(root,p['raw'][-1][0] if p['raw'] else root,bs[i])
        boundary._outside(portroot,portroot+'.'+p['ports'][-1][0],bs[i+1])
    return p


def _sample(job,kwargs):
    cat=job['target']; raw,rb=_scan(job,kwargs,TABLE[cat],512)
    configs,pb=_scan(job,kwargs,PORT_ROOT[cat],MAX_PORTS); ports=[]
    for oid,value in configs:
        idx=oid[len(PORT_ROOT[cat])+1:]
        if not positive.canonical_uint(idx,2**31-1) or idx=='0':
            raise ValueError('Invalid port index')
        vals=identity._exact_get(job['host'],['.'+r+'.'+idx for r in PORT_IDS[cat]],kwargs)
        ports.append([idx,_value(value),vals[0] if cat=='lldp' else None,_octets(vals[-1])])
    if cat=='lldp':
        vals=identity._exact_get(job['host'],[topology.LLDP_LOCAL_IDENTITY[k] for k in ('chassis_id_subtype','chassis_id')],kwargs)
        local=[vals[0],_octets(vals[1])]
    else:
        vals=identity._exact_get(job['host'],[CDP_GLOBAL,CDP_DEVICE_ID],kwargs)
        local=[vals[0],_octets(vals[1])]
    return dict(raw=raw,ports=ports,local=local),[rb,pb]


def _cache_sample(job, kwargs):
    values = identity._exact_get(job['host'], list(STATS_OIDS.values()), kwargs)
    if not all(quality.uint(v) for v in values):
        raise ValueError('Unavailable LLDP statistics')
    return dict(zip(STATS_OIDS, values, strict=False))


def _port_ageouts(job, kwargs, ports):
    """Optional all-local-port sample, at most eight exact 16-varbind GETs."""
    try:
        indices = list(_ports('lldp', ports))
        values = []
        for start in range(0,len(indices),16):
            values.extend(identity._exact_get(job['host'],
                [PORT_AGEOUT_ROOT+'.'+idx for idx in indices[start:start+16]],kwargs))
        if len(values)!=len(indices) or not all(quality.uint(v) for v in values):
            return None
        return dict(zip(indices,values, strict=False))
    except FAILURES:
        return None


def collect(job, collect_quality):
    from . import site_snmp
    kwargs=site_snmp._collection_kwargs(job)
    with snmp.strict_walks():
        try:
            ident,up1=identity.identity_sample(job,kwargs)
        except FAILURES:
            return collect_quality(job,kwargs)
        stats_before = None
        if job.get(STATS_FLAG) is True:
            try:
                stats_before = _cache_sample(job,kwargs)
            except FAILURES:
                return collect_quality(job,kwargs)
        rows=collect_quality(job,kwargs)
        try:
            # Extra probes cannot turn a failed or incomplete base into proof.
            d=quality.decode(rows[0]['detail'])
            if (rows[0]['status']=='unknown' and d.get('reason')!='empty_unproven') or d.get('resources') or d.get('resources_truncated'):
                return rows
            first,b1=_sample(job,kwargs)
            port_before = _port_ageouts(job,kwargs,first['ports']) if stats_before is not None else None
            second,b2=_sample(job,kwargs)
            port_after = _port_ageouts(job,kwargs,second['ports']) if port_before is not None else None
            if port_before is not None and port_after is not None and port_before!=port_after:
                return rows
            stats_after = _cache_sample(job,kwargs) if stats_before is not None else None
            after,up2=identity.identity_sample(job,kwargs)
            if first!=second or ident!=after or up2<up1:
                return rows
            report=dict(first,identity=ident,uptime_before=up1,uptime_after=up2,boundaries=b1+b2)
            if stats_before is not None:
                report[STATS_FIELD] = {'before':stats_before,'after':stats_after}
                if port_before is not None and port_before==port_after:
                    report[STATS_FIELD]['port_ageouts'] = {'before':port_before,'after':port_after}
            return site_snmp.validate_result(job,[dict(rows[0],**{FIELD:report})])
        except FAILURES:
            return rows


def compare(category, prior, current):
    """Compare exact protocol identities, ignoring LLDP timeMark/index changes."""
    a=validate(prior); b=validate(current)
    if a['identity']!=b['identity'] or a['uptime_after']>b['uptime_before']:
        return []
    old,_=_table(category,a['raw']); new,_=_table(category,b['raw']); ap=_ports(category,a['ports']); bp=_ports(category,b['ports'])
    events=[]
    for k,idx in old.items():
        port=k[0]; before=ap.get(port); after=bp.get(port)
        if before is None or after is None or before[1:]!=after[1:] or (a['local']!=b['local'] if category=='lldp' else a['local'][1]!=b['local'][1]):
            state='local_identity_changed_or_unknown'
        elif (category=='lldp' and (before[0] not in (2,3) or after[0] not in (2,3)) or category=='cdp' and (a['local'][0]!=1 or b['local'][0]!=1 or before[0]!=1 or after[0]!=1)):
            state='discovery_disabled_or_not_receiving'
        elif before!=after:
            state='discovery_mode_changed'
        elif k in new:
            state='reobserved' if new[k]==idx else 'reobserved_reindexed'
        elif any(n[1:]==k[1:] for n in new):
            state='remote_seen_other_port'
        elif any(n[0]==port and n not in old for n in new):
            state='remote_identity_changed'
        else:
            state='not_reobserved_in_complete_view'
        events.append(dict(port=port,prior_index=idx,remote_identity=list(k[1:]),state=state))
    return events


def _adjacent(conn, args, older, newer, *, dispositions=frozenset({'live'})):
    if (older['disposition'] not in dispositions or newer['disposition'] not in dispositions or older['job_key']!=newer['job_key']
            or older['seq']>=newer['seq'] or not 0<newer['observed_at']-older['observed_at']<=MAX_AGE):
        return False
    # Do not skip a late receipt between the two sequence numbers.
    return not conn.execute('SELECT 1 FROM site_snmp_history WHERE site=? AND generation=? AND instance=? AND device=? AND category=? AND seq>? AND seq<? LIMIT 1',(*args[:5],older['seq'],newer['seq'])).fetchone()


def historical_view(conn, record, cutoff):
    """Derived from two exact adjacent admitted archive receipts, no mutation."""
    try:
        current=record['body'][0]; p=validate(current)
        if record['disposition']!='live':
            return None
        key=conn.execute('SELECT job_key FROM site_snmp_history WHERE site=? AND generation=? AND seq=?',(record['site'],record['generation'],record['seq'])).fetchone()
        if not key:
            return None
        # Do not skip an intervening Unknown, retired, changed job or duplicate time.
        args=(record['site'],record['generation'],record['instance'],record['device'],record['category'],record['observed_at'],cutoff)
        rows=conn.execute('SELECT body,observed_at,seq,disposition,job_key FROM site_snmp_history WHERE site=? AND generation=? AND instance=? AND device=? AND category=? AND observed_at<=? AND observed_at>=? ORDER BY observed_at DESC,seq DESC LIMIT 4',args).fetchall()
        if not rows or rows[0]['seq']!=record['seq']:
            return None
        view=dict(kind='empty_visible_view' if not p['raw'] else 'complete_visible_view',prior_seq=None,events=[])
        if STATS_FIELD in p:
            view[STATS_FIELD] = {'reported':p[STATS_FIELD]['after'], 'comparison':'unknown', 'prior_seq':None, 'observed_difference':None}
            if 'port_ageouts' in p[STATS_FIELD]:
                view[STATS_FIELD]['port_ageouts'] = {idx:{'reported':val,'observed_difference':None}
                    for idx,val in p[STATS_FIELD]['port_ageouts']['after'].items()}
        if len(rows)<2:
            return view
        prev=rows[1]
        if (not _adjacent(conn,args,prev,rows[0]) or rows[0]['job_key']!=key['job_key']
                or len(rows)>2 and rows[2]['observed_at']==prev['observed_at']):
            return view
        prior=json.loads(prev['body'])[0]
        if prior.get('target')!=record['category'] or FIELD not in prior:
            return view
        events=compare(record['category'],prior,current)
        if STATS_FIELD in view:
            prior_proof = validate(prior)
            if (STATS_FIELD in prior_proof and prior_proof['identity']==p['identity']
                    and prior_proof['uptime_after']<=p['uptime_before']
                    and prior_proof['local']==p['local']):
                old = prior_proof[STATS_FIELD]['after']; new = p[STATS_FIELD]['after']
                # No guessing wrap, reset, exact event counts or affected rows.
                if all(new[k]>=old[k] for k in STATS_OIDS):
                    view[STATS_FIELD].update(comparison='nondecreasing_reported_samples',prior_seq=prev['seq'],
                        observed_difference={k:new[k]-old[k] for k in STATS_OIDS if k!='last_change_ticks'})
                    old_ports = prior_proof[STATS_FIELD].get('port_ageouts',{}).get('after',{})
                    old_config = _ports('lldp',prior_proof['ports']); new_config = _ports('lldp',p['ports'])
                    for idx,port in view[STATS_FIELD].get('port_ageouts',{}).items():
                        if (idx in old_ports and old_config.get(idx)==new_config[idx]
                                and new_config[idx][0] in (2,3) and port['reported']>=old_ports[idx]):
                            port['observed_difference'] = port['reported']-old_ports[idx]
        if events:
            view.update(prior_seq=prev['seq'],events=events)
        # Three successive complete views can establish reobservation after a
        # visible gap, not the first physical reappearance or a resurrection.
        if len(rows)>2 and (len(rows)<4 or rows[3]['observed_at']!=rows[2]['observed_at']) and _adjacent(conn,args,rows[2],prev):
            earliest=json.loads(rows[2]['body'])[0]
            if earliest.get('target')==record['category'] and FIELD in earliest:
                gap=compare(record['category'],earliest,prior)
                # Require continuity across gap -> current too, even if gap has no rows.
                prior_proof=validate(prior)
                if prior_proof['identity']==p['identity'] and prior_proof['uptime_after']<=p['uptime_before']:
                    candidates={(x['port'],tuple(x['remote_identity'])) for x in gap if x['state']=='not_reobserved_in_complete_view'}
                    for event in compare(record['category'],earliest,current):
                        if (event['port'],tuple(event['remote_identity'])) in candidates and event['state'] in {'reobserved','reobserved_reindexed'}:
                            events.append(dict(event,state='reobserved_after_visible_gap',earliest_seq=rows[2]['seq']))
                    if events:
                        view.update(prior_seq=prev['seq'],events=events)
        return view
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError):
        return None
