"""Explicit inactive-row evidence in an authenticated mapped SNMP view.
No canonical route deletion, device mutation, empty-table or forwarding authority.
"""
import re
from . import site04_disappearance as identity, site_route_evidence as route, site_snmp_quality as quality, snmp

FLAG = 'route_withdrawal'
FIELD = 'route_withdrawal_evidence'
ENV = 'NETCONFIG_SITE04_ROUTE_WITHDRAWAL'
MAX_AGE = 120
CORE = ('ifindex', 'type', 'protocol')


def validate_job(job):
    if FLAG in job and (job[FLAG] is not True or job.get('target') != 'routes'
            or job.get('positive_route_resources') is not True or job.get('chunked') is not True
            or job.get('version') != 'v3' or 'route_scope' not in job
            or not snmp.V3Params(**job['credential']).auth_proto):
        raise ValueError('Withdrawal requires authenticated mapped positive route assignment')


def candidates(row):
    d = quality.decode(row['detail'])
    if (d.get('resources_truncated') or d.get('tables', {}).get('route_rows') != 'invalid_or_incomplete'
            or d.get('reason') not in {'missing_identity', 'empty_unproven'}):
        return set()
    hints={}
    for table,idx,reason in d.get('resources', []):
        if table=='route_rows':
            route.parse_index(idx)
            hints.setdefault(idx,set()).add(reason)
    return {idx for idx,reasons in hints.items() if reasons=={'missing_identity'}}


def validate(row):
    """Wire syntax only; not proof of admission or applied withdrawal."""
    p = row[FIELD]
    if row.get('target') != 'routes' or not isinstance(p, dict) or set(p) != {'identity','uptime_before','uptime_after','count','inactive'}:
        raise ValueError('Invalid route withdrawal report')
    scope = route.archived_scope([row])
    if scope['context'] != route.MAPPED_CONTEXT:
        raise ValueError('Unmapped withdrawal')
    ident = p['identity']
    if (not isinstance(ident, dict) or set(ident) != {'engine','boots'}
            or not isinstance(ident['engine'], str) or not re.fullmatch('[0-9a-f]{64}', ident['engine'])
            or type(ident['boots']) is not int or not 1 <= ident['boots'] < 2147483647
            or not quality.uint(p['uptime_before']) or not quality.uint(p['uptime_after'])
            or p['uptime_before'] > p['uptime_after'] or type(p['count']) is not int
            or not 0 <= p['count'] <= route.MAX_ROUTES):
        raise ValueError('Invalid withdrawal continuity')
    active = set()
    if row['status'] == 'observed':
        e = row['evidence']
        if row.get('positive_only') is not True or e['count_before'] != p['count'] or not p['uptime_before'] <= e['uptime_before'] <= e['uptime_after'] <= p['uptime_after']:
            raise ValueError('Withdrawal bracket mismatch')
        active = {r['index'] for r in e['rows']}
    elif row['status'] != 'unknown' or quality.decode(row['detail']).get('reason') != 'empty_unproven':
        raise ValueError('Unqualified unknown withdrawal')
    inactive = p['inactive']
    if not isinstance(inactive,list) or len(inactive)>quality.RESOURCE_LIMIT or (row['status']=='unknown' and not inactive):
        raise ValueError('Invalid withdrawal list')
    seen=set()
    gaps=candidates(row)
    for item in inactive:
        if not isinstance(item,dict) or set(item)!={'index',*CORE,'status'}:
            raise ValueError('Invalid inactive row')
        idx=item['index']; route.parse_index(idx)
        if idx not in gaps or idx in seen or idx in active or type(item['status']) is not int or item['status'] != 2:
            raise ValueError('Inactive row contradicts scope or coverage')
        for k,limit in [('ifindex',2**31-1),('type',5),('protocol',2**31-1)]:
            if type(item[k]) is not int or not (0 if k=='ifindex' else 1)<=item[k]<=limit:
                raise ValueError('Invalid inactive core')
        seen.add(idx)
    if len(active|seen|gaps)>p['count']:
        raise ValueError('Inactive rows exceed count')
    return p


def _count(job, kwargs, limit=route.MAX_ROUTES):
    value=identity._exact_get(job['host'],[route.COUNT],kwargs)[0]
    return route._uint(value,limit)


def collect(job, collect_quality):
    from . import site_snmp, site04_route_complete as complete_scope
    kwargs=site_snmp._collection_kwargs(job)
    failures=(snmp.SNMPError, TimeoutError, ValueError, TypeError, KeyError, OSError, OverflowError)
    limit=(complete_scope.MAX_COMPLETE_ROWS if job.get(complete_scope.FLAG) is True and job.get(route.LARGE_PAGES_FLAG) is True else route.MAX_ROUTES)
    with snmp.strict_walks():
        try:
            ident, up1=identity.identity_sample(job,kwargs)
            count=_count(job,kwargs,limit)
        except failures:
            return collect_quality(job,kwargs)
        rows=collect_quality(job,kwargs); row=rows[0]
        try:
            inactive=[]
            for idx in sorted(candidates(row)) if count<=route.MAX_ROUTES else ():
                route.parse_index(idx)
                names=(*CORE,'status')
                oids=[f'.{route.BASE}.{route.COLUMNS[k]}.{idx}' for k in names]
                a=identity._exact_get(job['host'],oids,kwargs)
                b=identity._exact_get(job['host'],oids,kwargs)
                if all(type(v) is int for v in a+b) and a==b and a[-1]==2:
                    inactive.append(dict(index=idx,**dict(zip(names,a, strict=False))))
            coverage=None
            if job.get(complete_scope.FLAG) is True and not inactive:
                try:
                    coverage=complete_scope.probe(job,kwargs,row,count)
                except failures:
                    pass
            after_count=_count(job,kwargs,limit)
            after,up2=identity.identity_sample(job,kwargs)
            if ident!=after or count!=after_count or up2<up1:
                return rows
            bracket=dict(identity=ident,uptime_before=up1,uptime_after=up2,count=count)
            extended=dict(row)
            if count<=route.MAX_ROUTES and (row['status']=='observed' or inactive):
                extended[FIELD]=dict(bracket,inactive=inactive)
            if coverage is not None:
                extended[complete_scope.FIELD]=dict(bracket,**coverage)
            return site_snmp.validate_result(job,[extended])
        except failures:
            return rows


def reconcile(old, report, fence):
    """Only immediately prior active anchored exact resources. No deletion."""
    if (not old or not report or not old.get('withdrawal_anchor') or old['receipt']['status']!='observed'
            or not 0 < fence['observed_at']-old['receipt']['observed_at'] <= MAX_AGE
            or not old['receipt']['seq'] < fence['seq']
            or old['withdrawal_anchor']['identity']!=report['identity']
            or old['withdrawal_anchor']['uptime_after']>report['uptime_before']):
        return {}
    prior={r['index']:r for r in old['resources'] if r['observed_seq']==old['receipt']['seq']
           and r['observed_at']==old['receipt']['observed_at'] and r['observed_sha256']==old['receipt']['sha256'] and r['status']==1}
    return {r['index']:dict(reason='explicit_not_in_service',prior_seq=prior[r['index']]['observed_seq'],
                prior_observed_at=prior[r['index']]['observed_at'],prior_sha256=prior[r['index']]['observed_sha256'],
                receipt=fence, identity=report['identity'],uptime_before=report['uptime_before'],uptime_after=report['uptime_after'])
            for r in report['inactive'] if r['index'] in prior and all(r[k]==prior[r['index']][k] for k in CORE)}
