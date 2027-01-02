"""Bounded completeness of an exposed authenticated MIB view, not a RIB.
An explicit non-exception GETNEXT successor is required for each boundary.
"""
import hashlib
import json
import re
from . import site_route_evidence as route, site_snmp_quality as quality, snmp

FLAG = 'route_complete_scope'
FIELD = 'route_complete_evidence'
ENV = 'NETCONFIG_SITE04_ROUTE_COMPLETE_SCOPE'
ROOTS = tuple(f'{route.BASE}.{c}' for c in route.COLUMNS.values())
TABLE = route.BASE.rsplit('.', 1)[0]
MAX_COMPLETE_ROWS = route.MAX_LARGE_SAMPLE * route.MAX_LARGE_PAGES


def validate_job(job):
    if FLAG in job:
        from . import site04_route_withdrawal as withdrawal
        if job[FLAG] is not True or job.get(withdrawal.FLAG) is not True:
            raise ValueError('Complete scope requires assigned authenticated withdrawal mode')
        withdrawal.validate_job(job)


def _oid(value):
    if not isinstance(value,str) or len(value)>512 or not re.fullmatch(r'1(?:\.(?:0|[1-9][0-9]{0,9})){1,127}',value):
        raise ValueError('Invalid successor OID')
    parts=tuple(map(int,value.split('.')))
    if parts[1]>39 or any(x>2**32-1 for x in parts):
        raise ValueError('Invalid successor arc')
    return parts


def _outside(root, cursor, successor):
    if _oid(successor)<=_oid(cursor) or successor==root or successor.startswith(root+'.'):
        raise ValueError('Unproven lexicographic boundary')


def _core(rows):
    return [{k:r[k] for k in ('index',*route.COLUMNS)} for r in sorted(rows,key=lambda r:_oid(f'{ROOTS[0]}.{r["index"]}'))]


def _digest(rows):
    return hashlib.sha256(json.dumps(_core(rows),sort_keys=True,separators=(',',':')).encode()).hexdigest()


def _base(row,count):
    if row.get('target')!='routes' or route.archived_scope([row])['context']!=route.MAPPED_CONTEXT:
        raise ValueError('Unmapped complete scope')
    if count==0:
        d=quality.decode(row['detail'])
        if (row['status']!='unknown' or d.get('reason')!='empty_unproven' or d.get('resources') or d.get('resources_truncated')
                or d.get('tables',{}).get('route_rows')!='empty_unproven'):
            raise ValueError('Unproven empty base')
        return []
    if row['status']!='observed' or row.get('positive_only') is not True:
        raise ValueError('Incomplete positive base')
    e=route.validate(row['evidence'],positive_only=True)
    if e['count_before']!=count or len(e['rows'])!=count:
        raise ValueError('Incomplete core rows')
    large = count > route.MAX_ROUTES
    if large and route.LARGE_PAGES_FIELD not in e:
        raise ValueError('Large completeness requires paged positive evidence')
    if row['detail']:
        d=quality.decode(row['detail'])
        if d.get('tables',{}).get('route_rows')!=('partial_columns' if large else 'walk_values_returned') or any(x[0]=='route_rows' for x in d.get('resources',[])) or d.get('resources_truncated'):
            raise ValueError('Contradictory core coverage')
    if large:
        from .site04_route_projection import validate_route_report
        validate_route_report(e, quality.decode(row['detail']))
    return _core(e['rows'])


def validate(row):
    p=row[FIELD]
    if not isinstance(p,dict) or set(p)!={'identity','uptime_before','uptime_after','count','core_sha256','boundaries'}:
        raise ValueError('Invalid complete observation')
    ident=p['identity']; count=p['count']
    if (not isinstance(ident,dict) or set(ident)!={'engine','boots'} or not isinstance(ident['engine'],str)
            or not re.fullmatch('[0-9a-f]{64}',ident['engine']) or type(ident['boots']) is not int or not 1<=ident['boots']<2147483647
            or not quality.uint(p['uptime_before']) or not quality.uint(p['uptime_after']) or p['uptime_before']>p['uptime_after']
            or type(count) is not int or not 0<=count<=MAX_COMPLETE_ROWS):
        raise ValueError('Invalid complete observation bracket')
    rows=_base(row,count)
    if p['core_sha256']!=_digest(rows):
        raise ValueError('Core read mismatch')
    if count and not p['uptime_before']<=row['evidence']['uptime_before']<=row['evidence']['uptime_after']<=p['uptime_after']:
        raise ValueError('Core bracket mismatch')
    from . import site04_route_withdrawal as w
    if count>route.MAX_ROUTES:
        if w.FIELD in row or row['evidence'][route.LARGE_PAGES_FIELD]['identity']!=ident:
            raise ValueError('Large complete scope cannot grant withdrawal or mix epochs')
    if w.FIELD in row:
        prior=w.validate(row)
        if prior['inactive'] or any(prior[k]!=p[k] for k in ('identity','count','uptime_before','uptime_after')):
            raise ValueError('Contradictory inactive or bracket evidence')
    boundaries=p['boundaries']
    expected=ROOTS if count else (TABLE,*ROOTS)*2
    if not isinstance(boundaries,list) or len(boundaries)!=len(expected):
        raise ValueError('Missing explicit boundaries')
    for root, successor in zip(expected,boundaries, strict=False):
        if count:
            _outside(root,root+'.'+rows[-1]['index'],successor)
        else:
            _outside(TABLE,root,successor)
    return p


def _next_many(job,kwargs,cursors):
    host=job['host']; params=kwargs['v3']; port=kwargs['port']; timeout=kwargs['timeout']; retries=kwargs['retries']
    engine=snmp._engine_for(params,host,port,timeout,retries)
    pairs=snmp.getnext_v3(host,params,['.'+cursor for cursor in cursors],engine,port,timeout,retries)
    if len(pairs)!=len(cursors):
        raise ValueError('Incomplete successor')
    out=[]
    for cursor,(oid,val) in zip(cursors,pairs, strict=False):
        if not isinstance(oid,str) or val is None:
            raise ValueError('Exception successor is not a boundary')
        oid=oid.lstrip('.')
        if _oid(oid)<=_oid(cursor):
            raise ValueError('Non-advancing successor')
        out.append((oid,val))
    return out


def _next(job,kwargs,cursor):
    return _next_many(job,kwargs,[cursor])[0]


def probe(job,kwargs,row,count):
    """Second complete core scan, or two explicit empty boundary sweeps."""
    rows=_base(row,count); boundaries=[]
    if not count:
        for root in (TABLE,*ROOTS)*2:
            oid,_=_next(job,kwargs,root)
            _outside(TABLE,root,oid)
            boundaries.append(oid)
    elif count>route.MAX_ROUTES:
        # Four core columns in one authenticated GETNEXT per row. This uses
        # the same repeated-scan contract without quadrupling round trips.
        cursors=list(ROOTS)
        for item in rows:
            pairs=_next_many(job,kwargs,cursors)
            expected=[root+'.'+item['index'] for root in ROOTS]
            if [oid for oid,_ in pairs]!=expected or any(type(val) is not int or val!=item[name] for (oid,val),name in zip(pairs,route.COLUMNS, strict=False)):
                raise ValueError('Repeated core scan differs')
            cursors=expected
        for root,cursor,(oid,_) in zip(ROOTS,cursors,_next_many(job,kwargs,cursors), strict=False):
            _outside(root,cursor,oid)
            boundaries.append(oid)
    else:
        for name,root in zip(route.COLUMNS,ROOTS, strict=False):
            cursor=root
            for item in rows:
                oid,val=_next(job,kwargs,cursor)
                if oid!=root+'.'+item['index'] or type(val) is not int or val!=item[name]:
                    raise ValueError('Repeated core scan differs')
                cursor=oid
            oid,_=_next(job,kwargs,cursor)
            _outside(root,cursor,oid)
            boundaries.append(oid)
    return dict(core_sha256=_digest(rows),boundaries=boundaries)
