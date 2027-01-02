"""Bounded IP-FORWARD-MIB observation, not an authoritative VRF inventory.
RFC 4292 inetCidrRouteTable. Count and uptime bracket the walk; the proof
covers only the exposed SNMP view, not hidden contexts or atomic device state.
"""
import ipaddress
import re
from . import snmp
from .site_snmp_quality import EvidenceError
from collections import defaultdict

COUNT = ".1.3.6.1.2.1.4.24.6.0"
BASE = "1.3.6.1.2.1.4.24.7.1"
COLUMNS = {"ifindex":7,"type":8,"protocol":9,"status":17}
METRIC_COLUMNS = tuple(range(12,17))
METRIC_STATES = frozenset({'observed','not_returned','empty_unproven','invalid_snapshot',
                           'reported_access_denied','no_response','snmp_failure'})
ROW_FIELDS = {'index','ifindex','type','protocol','status','destination_prefix','next_hop','policy_oid'}
MAX_ROUTES = 128
MAX_LARGE_SAMPLE = 32
LARGE_SAMPLE_FLAG = "route_large_sample"
LARGE_SAMPLE_ENV = "NETCONFIG_SITE04_LARGE_ROUTE_SAMPLE"
LARGE_PAGES_FLAG = "route_large_pages"
LARGE_PAGES_ENV = "NETCONFIG_SITE04_LARGE_ROUTE_PAGES"
LARGE_PAGES_FIELD = "large_page_scan"
MAX_LARGE_PAGES = 8
RESUME_FLAG = 'route_resume_pages'
RESUME_ENV = 'NETCONFIG_SITE04_ROUTE_RESUME_PAGES'
RESUME_CURSOR = 'route_resume_cursor'  # collector-local, never in controller assignment
MAX_WINDOW_ROWS = MAX_LARGE_SAMPLE * MAX_LARGE_PAGES


def validate_large_sample_job(job):
    if RESUME_FLAG in job and (job[RESUME_FLAG] is not True or job.get(LARGE_PAGES_FLAG) is not True):
        raise ValueError('Resumable scan requires paged route negotiation')
    if RESUME_CURSOR in job:
        if job.get(RESUME_FLAG) is not True:
            raise ValueError('Unassigned local route cursor')
        validate_resume_cursor(job[RESUME_CURSOR])
    if LARGE_PAGES_FLAG in job and (job[LARGE_PAGES_FLAG] is not True or job.get(LARGE_SAMPLE_FLAG) is not True):
        raise ValueError('Paged route scan requires large sample negotiation')
    if LARGE_SAMPLE_FLAG in job:
        if (job[LARGE_SAMPLE_FLAG] is not True or job.get('target') != 'routes'
                or job.get('positive_route_resources') is not True or job.get('chunked') is not True
                or job.get('version') != 'v3' or 'route_scope' not in job):
            raise ValueError('Large route sample requires mapped authenticated positive assignment')
        job_scope(job)

CONTEXT = "unidentified_snmp_view"
MAPPED_CONTEXT = "operator_mapped_snmpv3_context"
MAX_CONTEXTS = 8
MAX_EXPANDED_CONTEXTS = 16
EXPANDED_CONTEXT_ENV = 'NETCONFIG_SITE04_EXPANDED_ROUTE_CONTEXTS'


def route_context_limit():
    import os
    return MAX_EXPANDED_CONTEXTS if os.environ.get(EXPANDED_CONTEXT_ENV)=='1' else MAX_CONTEXTS


def mapped_scope(context_name, vrf_label):
    if (not isinstance(context_name,str) or not re.fullmatch(r"[A-Za-z0-9_.:/-]{1,32}",context_name)
            or not isinstance(vrf_label,str) or not re.fullmatch(r"[A-Za-z0-9_.:/-]{1,64}",vrf_label)):
        raise ValueError("Invalid explicit SNMPv3 route context or VRF label")
    return dict(context=MAPPED_CONTEXT,context_name=context_name,vrf_label=vrf_label)


def configured_scopes(secret, *, limit=MAX_CONTEXTS):
    """Explicit replacement list; no automatic discovery or policy-OID inference."""
    if limit not in (MAX_CONTEXTS,MAX_EXPANDED_CONTEXTS):
        raise ValueError('Invalid route context budget')
    if "snmp_route_contexts" in secret:
        scopes=secret["snmp_route_contexts"]
        if (secret.get("snmp_route_context") or secret.get("snmp_route_vrf")
                or not isinstance(scopes,list) or not 1 <= len(scopes) <= limit):
            raise ValueError("Invalid or ambiguous route context list")
    elif secret.get("snmp_route_context") or secret.get("snmp_route_vrf"):
        scopes=[dict(context_name=secret.get("snmp_route_context"),vrf_label=secret.get("snmp_route_vrf"))]
    else:
        return [{}]
    normalized=[]
    for scope in scopes:
        if not isinstance(scope,dict) or set(scope)!={"context_name","vrf_label"}:
            raise ValueError("Invalid route context entry")
        mapped_scope(**scope)
        normalized.append(dict(scope))
    if any(len({s[k] for s in normalized})!=len(normalized) for k in ("context_name","vrf_label")):
        raise ValueError("Duplicate route context or VRF label")
    return sorted(normalized,key=lambda s:s["context_name"])


def archived_scope(envelope):
    if not isinstance(envelope,list) or len(envelope)!=1:
        raise ValueError("Invalid route archive")
    row=envelope[0]
    if row.get("target") not in {"routes","route_neighbors"}:
        raise ValueError("Invalid route category")
    if row.get("status")=="observed":
        if row['target']=='route_neighbors':
            proof=row['evidence']
            scope=proof['scope']
            if scope!=mapped_scope(scope.get('context_name'),scope.get('vrf_label')):
                raise ValueError('Invalid neighbor scope')
            return scope
        proof=validate(row["evidence"],positive_only=row.get("positive_only") is True)
        from . import site_snmp_quality as quality
        if isinstance(row.get('detail'), str) and row['detail'].startswith(quality.TABLE_PREFIXES):
            diagnostic = quality.decode(row['detail'])
            if (not set(diagnostic['tables']) <= set(quality.TABLES['routes'])
                    or diagnostic['reason'] != 'partial_coverage' and not (
                        row.get('positive_only') is True and diagnostic['reason']=='missing_identity'
                        and 'invalid_or_incomplete' in diagnostic['tables'].values())):
                raise ValueError('Archived route diagnostic outside category or status')
            quality.validate_optional_route_coverage(proof, diagnostic)
        if proof['count_before']>MAX_ROUTES:
            from .site04_route_projection import validate_route_report
            validate_route_report(proof,quality.decode(row['detail']))
        return {k:proof[k] for k in ("context","context_name","vrf_label") if k in proof}
    if row.get("status")!="unknown":
        raise ValueError("Invalid route status")
    scope=row.get("route_scope",dict(context=CONTEXT))
    if scope==dict(context=CONTEXT):
        return scope
    if scope!=mapped_scope(scope.get("context_name"),scope.get("vrf_label")):
        raise ValueError("Invalid archived route scope")
    return scope


def job_scope(job):
    if "route_scope" not in job:
        return dict(context=CONTEXT)
    scope=job["route_scope"]
    if (job["target"] not in {"routes","route_neighbors"} or job["version"]!="v3" or not snmp.V3Params(**job["credential"]).auth_proto
            or not isinstance(scope,dict) or set(scope)!={"context_name","vrf_label"}):
        raise ValueError("Mapped route context requires an authenticated SNMPv3 route job")
    return mapped_scope(**scope)


def parse_index(index):
    if not isinstance(index,str) or len(index)>512 or not re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*))*",index):
        raise ValueError("Invalid route index")
    parts = [int(v) for v in index.split(".")]
    if any(v>2**32-1 for v in parts):
        raise ValueError("Invalid route subidentifier")
    def take():
        if not parts:
            raise ValueError("Truncated route index")
        return parts.pop(0)
    def vector(maximum):
        n=take()
        if n>maximum or n>len(parts):
            raise ValueError("Invalid route index length")
        out=parts[:n]; del parts[:n]
        return out
    def address(kind, *, hop=False):
        octets=vector(16)
        if hop and kind==0 and not octets:
            return ""
        if kind not in (1,2) or len(octets)!={1:4,2:16}[kind] or any(v>255 for v in octets):
            raise ValueError("Unsupported route address type")
        return str(ipaddress.ip_address(bytes(octets)))
    dest=address(take()); prefix=take()
    network=ipaddress.ip_network(f"{dest}/{prefix}",strict=True)
    policy=vector(32)
    if len(policy)<2 or policy[0]>2 or (policy[0]<2 and policy[1]>39):
        raise ValueError("Invalid route policy OID")
    hop=address(take(),hop=True)
    if parts:
        raise ValueError("Unexpected route index suffix")
    return {"destination_prefix":str(network),"next_hop":hop,"policy_oid":".".join(map(str,policy))}


def _uint(value, upper):
    if type(value) is not int or not 0<=value<=upper:
        raise ValueError("Invalid route integer")
    return value


def _fib_identity_conflict(evidence):
    """A receipt cannot identify its two positive adapters as different devices."""
    cef = evidence.get('vendor_fib', {})
    resources = evidence.get('fib_resources', {})
    return bool(cef.get('sysobjectid') and resources.get('sysobjectid')
                and cef['sysobjectid'].lstrip('.') != resources['sysobjectid'].lstrip('.'))


def validate(evidence, expected_scope=None, *, positive_only=False):
    if not isinstance(evidence,dict):
        raise ValueError("Invalid route proof")
    if evidence.get("context")==MAPPED_CONTEXT:
        scope=mapped_scope(evidence.get("context_name"),evidence.get("vrf_label"))
    elif evidence.get("context")==CONTEXT:
        scope=dict(context=CONTEXT)
    else:
        raise ValueError("Invalid route scope")
    fields=set(scope)|{"count_before","count_after","uptime_before","uptime_after","rows"}
    if positive_only:
        if evidence.get("projection") != "positive_resources_v1":
            raise ValueError("Missing positive route proof mode")
        fields.add("projection")
    if "route_targets" in evidence:
        if scope.get("context")!=MAPPED_CONTEXT:
            raise ValueError("RT evidence requires authenticated mapped view")
        from .site_route_policy import validate as validate_policy
        validate_policy(evidence["route_targets"])
        fields.add("route_targets")
    if "vendor_fib" in evidence:
        if scope.get("context") != MAPPED_CONTEXT:
            raise ValueError("Vendor FIB requires authenticated mapped view")
        from .site_vendor_fib import validate as validate_fib
        validate_fib(evidence["vendor_fib"])
        fields.add("vendor_fib")
    if "fib_resources" in evidence:
        if scope.get("context") != MAPPED_CONTEXT:
            raise ValueError("FIB resources require authenticated mapped view")
        from .site_fib_resources import validate as validate_resources
        validate_resources(evidence["fib_resources"])
        fields.add("fib_resources")
    if LARGE_PAGES_FIELD in evidence:
        fields.add(LARGE_PAGES_FIELD)
    if _fib_identity_conflict(evidence):
        raise ValueError("Conflicting optional FIB identities")
    if set(evidence)!=fields or (expected_scope is not None and scope!=expected_scope):
        raise ValueError("Invalid route proof or assignment scope")
    # Oversize receipts are explicitly partial positive samples only. Never
    # relax the old whole-view or negative-proof row/count bound.
    large = type(evidence['count_before']) is int and evidence['count_before'] > MAX_ROUTES
    if large and (not positive_only or scope['context'] != MAPPED_CONTEXT
                  or any(k in evidence for k in ('route_targets','vendor_fib','fib_resources'))):
        raise ValueError('Oversize route evidence requires mapped positive sample')
    limit = 2**32-1 if large else MAX_ROUTES
    n=_uint(evidence["count_before"],limit)
    if _uint(evidence["count_after"],limit)!=n or _uint(evidence["uptime_before"],2**32-1)>_uint(evidence["uptime_after"],2**32-1):
        raise ValueError("Unstable route count or uptime")
    rows=evidence["rows"]
    if not isinstance(rows,list) or (not 0 < len(rows) <= n if positive_only else len(rows)!=n):
        raise ValueError("Incomplete route snapshot")
    paged = LARGE_PAGES_FIELD in evidence
    if paged and not large:
        raise ValueError('Paged route scan requires oversize mapped positive evidence')
    if large and len(rows)>MAX_LARGE_SAMPLE*(MAX_LARGE_PAGES if paged else 1):
        raise ValueError('Large route sample row budget exceeded')
    seen=set()
    enriched=any(isinstance(row,dict) and 'metrics' in row for row in rows)
    independent=any(isinstance(row,dict) and 'metric_states' in row for row in rows)
    if independent and (not positive_only or not enriched):
        raise ValueError('Independent metrics require positive route evidence')
    for row in rows:
        if not isinstance(row,dict) or set(row)!=(ROW_FIELDS|({'metrics'} if enriched else set())|({'metric_states'} if independent else set())):
            raise ValueError("Invalid route row")
        if enriched:
            vector=row['metrics']
            if not isinstance(vector,list) or len(vector)!=5 or any(v is not None and (type(v) is not int or not -2**31<=v<2**31) for v in vector):
                raise ValueError('Invalid route metric vector')
            if independent:
                states=row['metric_states']
                if (not isinstance(states,list) or len(states)!=5 or
                        any(not isinstance(state,str) or state not in METRIC_STATES or
                            (state=='observed')!=(value is not None) for state,value in zip(states,vector, strict=False))):
                    raise ValueError('Invalid independent route metric evidence')
        if large and (any(v is not None for v in row.get('metrics', []))
                      or any(v != 'not_returned' for v in row.get('metric_states', []))):
            raise ValueError('Oversize sample cannot carry optional metric authority')
        parsed=parse_index(row["index"])
        if row["index"] in seen or any(row[k]!=v for k,v in parsed.items()):
            raise ValueError("Conflicting route index")
        seen.add(row["index"])
        _uint(row["ifindex"],2**31-1)
        if _uint(row["type"],5)<1 or _uint(row["protocol"],2**31-1)<1 or _uint(row["status"],6)!=1:
            raise ValueError("Unsupported or inactive route row")
    if independent:
        for i in range(5):
            states={row['metric_states'][i] for row in rows}
            # A column-wide failure or empty walk cannot also report a cell.
            if states-{'observed','not_returned'} and len(states)!=1:
                raise ValueError('Conflicting independent metric column state')
    if enriched and not independent and any(any(row['metrics'][i] is None for row in rows) and any(row['metrics'][i] is not None for row in rows) for i in range(5)):
        raise ValueError('Partial metric column')
    if paged:
        _validate_large_pages(evidence)
    return evidence


def _valid_page_identity(ident):
    return (isinstance(ident, dict) and set(ident) == {'engine', 'boots'}
            and isinstance(ident['engine'], str) and re.fullmatch('[0-9a-f]{64}', ident['engine'])
            and type(ident['boots']) is int and 1 <= ident['boots'] < 2147483647)


def validate_resume_cursor(cursor):
    if (not isinstance(cursor, dict) or set(cursor) != {'index', 'identity', 'count', 'uptime_after'}
            or not _valid_page_identity(cursor['identity'])
            or type(cursor['count']) is not int or not MAX_WINDOW_ROWS < cursor['count'] < 2**32):
        raise ValueError('Invalid local route continuation')
    parse_index(cursor['index'])
    _uint(cursor['uptime_after'], 2**32-1)
    return cursor


MAX_RESUME_CONFIRMATIONS = 32


def validate_resume_receipts(receipts):
    """Bounded exact transport receipt references, not caller-supplied authority."""
    if not isinstance(receipts, list) or len(receipts) > MAX_RESUME_CONFIRMATIONS:
        raise ValueError('Invalid route confirmation request')
    keys = set()
    for ref in receipts:
        if (not isinstance(ref, dict) or set(ref) != {'key', 'seq', 'sha256'}
                or not isinstance(ref['key'], str) or not re.fullmatch('[0-9a-f]{64}', ref['key'])
                or not isinstance(ref['sha256'], str) or not re.fullmatch('[0-9a-f]{64}', ref['sha256'])
                or type(ref['seq']) is not int or not 1 <= ref['seq'] < 2**63
                or ref['key'] in keys):
            raise ValueError('Invalid route confirmation reference')
        keys.add(ref['key'])
    return receipts


def next_resume_cursor(rows):
    """After validated positive receipt; no continuation on Unknown or end.

    This is local collection progress only. A new window is still independent
    positive evidence, not a complete table or a claim about earlier rows.
    """
    if len(rows) != 1 or rows[0]['target'] != 'routes' or rows[0]['status'] != 'observed':
        return None
    if rows[0].get('positive_only') is not True:
        return None
    evidence = rows[0]['evidence']
    validate(evidence, positive_only=True)
    report = evidence.get(LARGE_PAGES_FIELD)
    if (evidence['count_before'] <= MAX_WINDOW_ROWS or report is None
            or report['pages'][-1]['boundary'] is not None):
        return None
    return validate_resume_cursor(dict(index=report['pages'][-1]['scanned'][-1][0],
                                       identity=report['identity'], count=evidence['count_before'],
                                       uptime_after=evidence['uptime_after']))


def _validate_large_pages(evidence):
    """Validate the reported scan window, not equipment completeness or atomicity."""
    from .site04_route_complete import _oid, _outside
    report=evidence[LARGE_PAGES_FIELD]
    if not isinstance(report,dict) or set(report) not in ({'identity','pages'}, {'identity','pages','start_index'}):
        raise ValueError('Invalid large page scan')
    ident=report['identity']
    if not _valid_page_identity(ident):
        raise ValueError('Invalid page engine epoch')
    pages=report['pages']
    if not isinstance(pages,list) or not 1<=len(pages)<=MAX_LARGE_PAGES:
        raise ValueError('Invalid large page count')
    root=f'{BASE}.{COLUMNS["status"]}'
    cursor=root
    if 'start_index' in report:
        if evidence['count_before'] <= MAX_WINDOW_ROWS:
            raise ValueError('Resumed window requires oversize table')
        parse_index(report['start_index'])
        cursor=root+'.'+report['start_index']
    previous=evidence['uptime_before']
    active=[]
    scanned=0
    for i,page in enumerate(pages):
        if not isinstance(page,dict) or set(page)!={'scanned','uptime_before','uptime_after','boundary'}:
            raise ValueError('Invalid route page')
        start=_uint(page['uptime_before'],2**32-1)
        end=_uint(page['uptime_after'],2**32-1)
        if not previous<=start<=end<=evidence['uptime_after']:
            raise ValueError('Nonmonotonic page bracket')
        previous=end
        entries=page['scanned']; boundary=page['boundary']
        if not isinstance(entries,list) or len(entries)>MAX_LARGE_SAMPLE:
            raise ValueError('Invalid page scan length')
        if boundary is None:
            if len(entries)!=MAX_LARGE_SAMPLE or (i==len(pages)-1 and len(pages)!=MAX_LARGE_PAGES):
                raise ValueError('Unfinished route page')
        elif i!=len(pages)-1 or len(entries)>=MAX_LARGE_SAMPLE:
            raise ValueError('Unexpected early page boundary')
        for entry in entries:
            if not isinstance(entry,list) or len(entry)!=2:
                raise ValueError('Invalid page status entry')
            index,status=entry
            parse_index(index)
            oid=root+'.'+index
            if _oid(oid)<=_oid(cursor) or type(status) is not int or not 1<=status<=6:
                raise ValueError('Invalid page status or cursor order')
            cursor=oid
            scanned+=1
            if status==1:
                active.append(index)
        if boundary is not None:
            _outside(root,cursor,boundary)
    if previous!=evidence['uptime_after'] or scanned>evidence['count_before'] or active!=[r['index'] for r in evidence['rows']]:
        raise ValueError('Page scan contradicts positive rows or count')


def _sample_status_page(job, kwargs, cursor, *, metrics, independent_metrics):
    """The original bounded exact-core scan, shared by both sample modes."""
    from . import site04_disappearance as exact, site04_route_complete as boundary
    root=f'{BASE}.{COLUMNS["status"]}'
    rows=[]; entries=[]; outside=None
    for _ in range(MAX_LARGE_SAMPLE):
        oid,status=boundary._next(job,kwargs,cursor)
        if not oid.startswith(root+'.'):
            outside=oid
            break
        idx=oid[len(root)+1:]; parsed=parse_index(idx); cursor=oid
        if type(status) is not int or not 1<=status<=6:
            raise ValueError('Invalid sampled status')
        entries.append([idx,status])
        if status!=1:
            continue
        names=list(COLUMNS)
        values=exact._exact_get(job['host'],[f'.{BASE}.{COLUMNS[k]}.{idx}' for k in names],kwargs)
        if any(type(v) is not int for v in values) or values[-1]!=status:
            raise EvidenceError('unstable_snapshot')
        row=dict(index=idx,**parsed,**dict(zip(names,values, strict=False)))
        if metrics:
            row['metrics']=[None]*5
        if independent_metrics:
            row['metric_states']=['not_returned']*5
        rows.append(row)
    return cursor,rows,entries,outside


def _sample_result(scope,before,up1,after,up2,rows,*,metrics,pages=None):
    from . import site_snmp_quality as quality
    if before!=after or up2<up1:
        raise EvidenceError('unstable_snapshot')
    if not rows:
        raise EvidenceError('empty_unproven')
    quality.record('route_rows','partial_columns',replace=True)
    if metrics:
        quality.record('route_metrics','partial_columns',replace=True)
    result=dict(scope,count_before=before,count_after=after,uptime_before=up1,uptime_after=up2,
                rows=rows,projection='positive_resources_v1')
    if pages is not None:
        result[LARGE_PAGES_FIELD]=pages
    return validate(result,scope,positive_only=True)


def _paged_large_sample(host, kwargs, scope, before, up1, proof, *, metrics, independent_metrics, resume_cursor=None):
    """Bounded pages within one receipt; count/epoch checks are not atomicity."""
    from . import site04_disappearance as exact
    job=dict(host=host,port=kwargs['port'],target='routes')
    cursor=f'{BASE}.{COLUMNS["status"]}'; rows=[]; pages=[]; identity=None; previous=up1
    start_index = None
    # An exact scoped HMAC assignment and persisted epoch/count/uptime fence
    # are necessary, not sufficient for continuity of table membership.
    # Read the authenticated epoch before using any persisted start index.
    if resume_cursor is not None:
        validate_resume_cursor(resume_cursor)
        if before > MAX_WINDOW_ROWS and before == resume_cursor['count']:
            ident, start = exact.identity_sample(job, kwargs)
            if start < up1:
                raise EvidenceError('unstable_snapshot')
            identity, previous = ident, start
            if ident == resume_cursor['identity'] and up1 >= resume_cursor['uptime_after']:
                start_index = resume_cursor['index']
                cursor += '.' + start_index
    for _ in range(MAX_LARGE_PAGES):
        ident,start=exact.identity_sample(job,kwargs)
        if (identity is not None and identity!=ident) or start<previous:
            raise EvidenceError('unstable_snapshot')
        identity=ident
        cursor,window,entries,outside=_sample_status_page(job,kwargs,cursor,metrics=metrics,independent_metrics=independent_metrics)
        rows.extend(window)
        after_ident,after_ticks=exact.identity_sample(job,kwargs)
        after,end=proof()
        if ident!=after_ident or before!=after or not start<=after_ticks<=end:
            raise EvidenceError('unstable_snapshot')
        pages.append(dict(scanned=entries,uptime_before=start,uptime_after=end,boundary=outside))
        previous=end
        if outside is not None:
            break
    report = dict(identity=identity,pages=pages)
    if start_index is not None:
        report['start_index'] = start_index
    return _sample_result(scope,before,up1,after,previous,rows,metrics=metrics,pages=report)


def _large_sample(host, kwargs, scope, before, up1, proof, *, metrics, independent_metrics):
    """Original first bounded status window; no optional MIBs or completeness."""
    _,rows,_,_=_sample_status_page({'host':host},kwargs,f'{BASE}.{COLUMNS["status"]}',metrics=metrics,independent_metrics=independent_metrics)
    after,up2=proof()
    return _sample_result(scope,before,up1,after,up2,rows,metrics=metrics)


def collect(host,kwargs,walk,scope,*,metrics=False,vendor_fib=False,fib_resources=None,positive_only=False, independent_metrics=False,large_sample=False,large_pages=False,resume_cursor=None):
    if independent_metrics and not (positive_only and metrics):
        raise ValueError("Independent metrics require positive route collection")
    sample_allowed = (large_sample is True and positive_only and scope['context']==MAPPED_CONTEXT
                      and kwargs.get('version')=='v3' and getattr(kwargs.get('v3'),'auth_proto',None))
    if resume_cursor is not None and not large_pages:
        raise ValueError('Local continuation requires paged route collection')
    if large_pages and not sample_allowed:
        raise ValueError('Paged route collection requires mapped authenticated positive sample')
    uptime=snmp.SYS["sysUpTime"]
    def proof():
        pairs=snmp.get_oids(host,[COUNT,uptime],**kwargs)
        values={oid.lstrip("."):v for oid,v in pairs}
        if len(pairs)!=2 or set(values)!={COUNT.lstrip("."),uptime.lstrip(".")}:
            raise EvidenceError("missing_count_proof")
        count, ticks = values[COUNT.lstrip(".")], values[uptime.lstrip(".")]
        if type(count) is int and MAX_ROUTES < count < 2**32 and not sample_allowed:
            raise snmp.SNMPBudgetError("Route count exceeds collection budget")
        try:
            return _uint(count,2**32-1 if sample_allowed else MAX_ROUTES),_uint(ticks,2**32-1)
        except ValueError:
            raise EvidenceError("missing_count_proof") from None
    before,up1=proof()
    if before>MAX_ROUTES:
        if large_pages:
            return _paged_large_sample(host,kwargs,scope,before,up1,proof,metrics=metrics,independent_metrics=independent_metrics,resume_cursor=resume_cursor)
        return _large_sample(host,kwargs,scope,before,up1,proof,metrics=metrics,independent_metrics=independent_metrics)
    columns={}
    for name,col in COLUMNS.items():
        root=f"{BASE}.{col}"
        entries=walk(host,root,MAX_ROUTES,kwargs)
        values={}
        for oid,value in entries:
            if not oid.startswith(root+".") or not isinstance(value,str) or not re.fullmatch(r"[0-9]{1,10}",value):
                raise ValueError("Invalid route column")
            idx=oid[len(root)+1:]
            if idx in values:
                raise ValueError("Duplicate route column")
            values[idx]=int(value)
        columns[name]=values
    indexes=set(columns["status"])
    all_indexes=set().union(*(set(c) for c in columns.values()))
    if positive_only:
        from . import site_snmp_quality as quality
        if len(all_indexes)>before:
            raise EvidenceError("unstable_snapshot")
        # Validate even unjoined indexes; a malformed index is not a bounded gap.
        for idx in all_indexes:
            parse_index(idx)
        indexes=set.intersection(*(set(c) for c in columns.values()))
        active={idx for idx in indexes if columns['status'][idx]==1}
        if active != all_indexes or len(active)!=before:
            quality.record('route_rows','invalid_or_incomplete',replace=True)
            for idx in all_indexes-active:
                quality.record_resource('route_rows',idx,'missing_identity')
        indexes=active
        if not indexes:
            raise EvidenceError('empty_unproven')
    elif len(indexes)!=before or any(set(c)!=indexes for c in columns.values()):
        raise ValueError("Incomplete route columns")
    rows=[dict(index=idx,**parse_index(idx),**{name:values[idx] for name,values in columns.items()}) for idx in sorted(indexes)]
    if independent_metrics:
        # A successful optional walk can provide individual positive cells.
        # A failed/malformed column contributes no values, never inferred zero.
        from . import site_snmp_quality as quality
        for row in rows:
            row['metrics']=[]
            row['metric_states']=[]
        for col in METRIC_COLUMNS:
            root=f'{BASE}.{col}'
            values={}
            failure=None
            try:
                for oid,value in walk(host,root,MAX_ROUTES,kwargs,raw_values=True):
                    if not isinstance(oid,str) or not oid.startswith(root+'.') or type(value) is not int:
                        raise ValueError('Invalid metric column')
                    idx=oid[len(root)+1:]
                    if idx not in all_indexes or idx in values or not -2**31<=value<2**31:
                        raise ValueError('Conflicting metric row')
                    values[idx]=value
            except (snmp.SNMPBudgetError, TimeoutError):
                raise  # Preserve whole-job budget/deadline refusal.
            except (snmp.SNMPError, ValueError, TypeError, KeyError, OverflowError) as exc:
                failure=quality.failure_reason(exc)
                if failure not in METRIC_STATES:
                    raise
                values={}
            for row in rows:
                value=values.get(row['index'])
                row['metrics'].append(value)
                row['metric_states'].append('observed' if value is not None else
                    failure or ('not_returned' if values else 'empty_unproven'))
    elif metrics and rows:
        metric_columns=[]
        for col in METRIC_COLUMNS:
            root=f'{BASE}.{col}'
            values={}
            for oid,value in walk(host,root,MAX_ROUTES,kwargs,raw_values=True):
                if not oid.startswith(root+'.') or type(value) is not int:
                    raise ValueError('Invalid metric column')
                idx=oid[len(root)+1:]
                number=value
                if idx not in (all_indexes if positive_only else indexes) or idx in values or not -2**31<=number<2**31:
                    raise ValueError('Conflicting metric row')
                values[idx]=number
            # Missing/partial optional column is unavailable for every row.
            # Never attach a value to an incompletely observed metric column.
            metric_columns.append(values if indexes <= set(values) else {})
        for row in rows:
            row['metrics']=[values.get(row['index']) for values in metric_columns]
    extra={"projection":"positive_resources_v1"} if positive_only else {}
    if metrics and scope.get("context")==MAPPED_CONTEXT:
        from .site_route_policy import collect as collect_policy
        extra["route_targets"]=collect_policy(host,kwargs,walk)
    if vendor_fib and scope.get("context")==MAPPED_CONTEXT:
        from .site_vendor_fib import collect as collect_fib
        extra["vendor_fib"]=collect_fib(host,kwargs,walk)
    if fib_resources and scope.get("context")==MAPPED_CONTEXT:
        from .site_fib_resources import collect as collect_resources
        extra["fib_resources"]=collect_resources(host,kwargs,walk,fib_resources)
    if _fib_identity_conflict(extra):
        # Do not bind contradictory vendor reports to one receipt. The RIB
        # still has to pass its independent closing count/uptime bracket.
        from . import site_snmp_quality as quality
        quality.record('cisco_cef','unstable_snapshot',replace=True)
        extra['vendor_fib'].update(state='unavailable', rows=[], sysobjectid='')
        extra['fib_resources']['sysobjectid']=''
        for table in extra['fib_resources']['tables']:
            quality.record(table['adapter'],'unstable_snapshot',replace=True)
            table.update(state='unavailable',rows=[])
    after,up2=proof()
    if before != after or up2 < up1:
        raise EvidenceError("unstable_snapshot")
    return validate(dict(scope,count_before=before,count_after=after,uptime_before=up1,uptime_after=up2,rows=rows,**extra),scope,positive_only=positive_only)


def annotate_forwarding(rows):
    """Classify reported active MIB rows; never select a hardware FIB path.

    Same-prefix comparisons are confined to one device, context and sample.
    The policy OID is opaque; do not compare different policy rows or route
    protocols. Even identical complete vectors only establish equality of
    reported numbers, not actual ECMP installation or traffic selection.
    """
    groups=defaultdict(list)
    for row in rows:
        groups[(row['device'],row.get('context_name',''),row['observed_at'],row['destination_prefix'])].append(row)
    for group in groups.values():
        if len(group)==1:
            state='single_active_row'
        elif (any(r['type']!=4 or not r['next_hop'] for r in group)
                or len({(r['protocol'],r['policy_oid']) for r in group})!=1
                or len({(r['next_hop'],r['ifindex']) for r in group})!=len(group)):
            state='incomparable_or_duplicate_routes'
        elif any('metrics' not in r or any(v is None or v < -1 for v in r['metrics']) or r['metrics'][0]<0 for r in group):
            state='metric_evidence_unavailable'
        elif len({tuple(r['metrics']) for r in group})==1:
            state='equal_reported_metrics_ecmp_candidate'
        else:
            state='different_reported_metrics_no_selection'
        for row in group:
            row['forwarding_evidence']='active_ip_forward_mib_row'
            row['hardware_fib']='unverified'
            row['multipath_assessment']=state


def _single_historical_path(graph, source, destination, context_name=""):
    """Bounded evidence-based longest-prefix decisions, not a forwarding trace.

    Never assume equivalence of unscoped SNMP views, or infer a named VRF's
    next hop from an unscoped ARP table. A same-label mapped context on another
    device is only an operator-declared candidate, not proof of VRF equivalence. Even resolved identity candidates
    do not prove actual packet forwarding.
    """
    dst=ipaddress.ip_address(destination)
    if not isinstance(source,str) or not source or len(source)>128:
        raise ValueError('Invalid source device')
    if context_name and not re.fullmatch(r'[A-Za-z0-9_.:/-]{1,32}',context_name):
        raise ValueError('Invalid source context')
    result=dict(source=source,destination=str(dst),context_name=context_name,state='missing',hops=[])
    if graph['state']!='available':
        result['state']=graph['state']; return result
    nodes={n['device']:n for n in graph['nodes']}
    seen=set(); device=source; current_context=context_name
    for _ in range(16):
        if (device,current_context) in seen:
            result['state']='candidate_loop'; return result
        seen.add((device,current_context))
        node=nodes.get(device,{})
        views=[v for v in node.get('route_views',[]) if v['scope'].get('context_name','')==current_context]
        if len(views)!=1 or views[0]['state']!='observed':
            result['state']=views[0]['state'] if len(views)==1 else 'missing_view'; return result
        routes=[]
        for row in graph['routes']:
            if row['device']!=device or row.get('context_name','')!=current_context:
                continue
            net=ipaddress.ip_network(row['destination_prefix'])
            if dst.version==net.version and dst in net:
                routes.append((net.prefixlen,row))
        if not routes:
            result['state']='no_matching_route_in_view'; return result
        longest=max(n for n,_ in routes)
        matches=[r for n,r in routes if n==longest]
        if len(matches)!=1:
            result['hops'].append(dict(device=device,state='ambiguous_equal_prefix',candidates=matches))
            result['state']='ambiguous_equal_prefix'; return result
        row=matches[0]
        result['hops'].append(dict(device=device,state='route_observation',route=row))
        if row['type']==3:
            result['state']='connected_route_observed'; return result
        if row['type']==2 or row['type']==5:
            result['state']='reject_or_discard_route'; return result
        if row['type']!=4 or not row['next_hop']:
            result['state']='unsupported_forwarding_semantics'; return result
        if row.get('next_state')!='identity_candidate' or not row.get('next_device'):
            result['state']='named_vrf_next_hop_unresolved' if current_context else 'next_hop_unresolved'; return result
        if current_context:
            target=nodes.get(row['next_device'],{})
            mapped=[v for v in target.get('route_views',[]) if v['scope'].get('vrf_label')==row.get('vrf_label') and v['scope'].get('context_name')]
            if len(mapped)!=1 or mapped[0]['state']!='observed':
                result['state']='target_vrf_mapping_unavailable'; return result
            current_context=mapped[0]['scope']['context_name']
        # No claim of cross-device VRF equivalence for unidentified SNMP views.
        # The following hop is an explicitly labelled candidate, not a proof.
        device=row['next_device']
    result['state']='hop_budget_exceeded'
    return result


def historical_path(graph, source, destination, context_name=""):
    """Expose bounded equal-prefix alternatives without asserting ECMP.

    The legacy summary keeps its explicit ambiguity state. Reported metrics
    do not prove forwarding installation, so every branch remains a
    candidate, not a load-sharing or actual packet path claim.
    """
    result=_single_historical_path(graph,source,destination,context_name)
    result['candidate_paths']=[]
    result['candidate_coverage']='not_evaluated'
    from .site04_historical_authority import path_authority
    result['authority']=path_authority(result['hops'],graph)
    if graph['state']!='available':
        return result
    dst=ipaddress.ip_address(destination)
    nodes={n['device']:n for n in graph['nodes']}
    pending=[(source,context_name,[],frozenset())]
    decisions=0
    paths=result['candidate_paths']
    while pending:
        if len(paths)+len(pending)>32 or decisions>=256:
            result['candidate_paths']=[]
            result['candidate_coverage']='budget_exceeded'
            return result
        device,ctx,hops,seen=pending.pop()
        decisions+=1
        def finish(state, trail=hops):
            paths.append(dict(state=state,hops=trail))
        if len(hops)>=16:
            finish('hop_budget_exceeded');continue
        if (device,ctx) in seen:
            finish('candidate_loop');continue
        views=[v for v in nodes.get(device,{}).get('route_views',[]) if v['scope'].get('context_name','')==ctx]
        if len(views)!=1 or views[0]['state']!='observed':
            finish(views[0]['state'] if len(views)==1 else 'missing_view');continue
        matches=[]
        for row in graph['routes']:
            if row['device']!=device or row.get('context_name','')!=ctx:
                continue
            net=ipaddress.ip_network(row['destination_prefix'])
            if net.version==dst.version and dst in net:
                matches.append((net.prefixlen,row))
        if not matches:
            finish('no_matching_route_in_view');continue
        longest=max(n for n,r in matches)
        alternatives=[r for n,r in matches if n==longest]
        if len(paths)+len(pending)+len(alternatives)>32:
            result['candidate_paths']=[];result['candidate_coverage']='budget_exceeded';return result
        expanded=[]
        for row in alternatives:
            if row.get('recursive_resolution',{}).get('state')=='recursive_candidate_budget_exceeded':
                result['candidate_paths']=[];result['candidate_coverage']='budget_exceeded';return result
            recursive=row.get('recursive_candidates',[])
            if recursive:
                for item in recursive:
                    # A branch is a hypothesis, never a resolved top-level route.
                    branch={k:v for k,v in row.items() if k!='recursive_candidates'}
                    branch.update(next_device=item['next_device'],next_state=item['state'],next_identity=item['next_identity'],recursive_resolution=dict(state=item['state'],chain=item['chain']))
                    expanded.append(branch)
            else:
                expanded.append(row)
            if len(paths)+len(pending)+len(expanded)>32:
                result['candidate_paths']=[];result['candidate_coverage']='budget_exceeded';return result
        for row in expanded:
            trail=hops+[dict(device=device,state='route_observation',route=row)]
            if row['type']==3:
                finish('connected_route_observed',trail);continue
            if row['type'] in {2,5}:
                finish('reject_or_discard_route',trail);continue
            if row['type']!=4 or not row['next_hop']:
                finish('unsupported_forwarding_semantics',trail);continue
            target=row.get('next_device')
            if row.get('next_state')!='identity_candidate' or not target:
                finish('named_vrf_next_hop_unresolved' if ctx else 'next_hop_unresolved',trail);continue
            next_ctx=ctx
            if ctx:
                mapped=[v for v in nodes.get(target,{}).get('route_views',[]) if v['scope'].get('vrf_label')==row.get('vrf_label') and v['scope'].get('context_name')]
                if len(mapped)!=1 or mapped[0]['state']!='observed':
                    finish('target_vrf_mapping_unavailable',trail);continue
                next_ctx=mapped[0]['scope']['context_name']
            pending.append((target,next_ctx,trail,seen|{(device,ctx)}))
    for candidate in paths:
        candidate['authority']=path_authority(candidate['hops'],graph)
    result['candidate_coverage']='enumerated_observed_prefix_alternatives_not_ecmp_proof'
    return result
