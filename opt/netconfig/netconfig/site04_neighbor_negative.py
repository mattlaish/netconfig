"""Scoped cache evidence only. No physical disappearance or forwarding authority.

IP-MIB has no independent neighbor cardinality scalar used here. Empty proof is
limited to twice-observed accessible modern and legacy MIB boundaries.
"""
import ipaddress
import re
from . import site04_disappearance as identity, site04_positive_network as positive
from . import site04_route_complete as boundary, site_route_evidence as route, site_snmp_quality as quality, snmp

FLAG = 'route_neighbor_negative'
FIELD = 'route_neighbor_negative_evidence'
ENV = 'NETCONFIG_SITE04_ROUTE_NEIGHBOR_NEGATIVE'
LEGACY_FLAG = 'route_legacy_neighbor_negative'
LEGACY_ENV = 'NETCONFIG_SITE04_ROUTE_LEGACY_NEIGHBOR_NEGATIVE'
MAX_AGE = 120
MODERN = '1.3.6.1.2.1.4.35'
LEGACY = '1.3.6.1.2.1.4.22'
EMPTY_ROOTS = ((MODERN, MODERN), *((MODERN, MODERN+'.1.'+str(c)) for c in (2,3,4,6,7)),
               (LEGACY, LEGACY), *((LEGACY, LEGACY+'.1.'+str(c)) for c in (2,3)))
TYPED_EMPTY_ROOTS = EMPTY_ROOTS + ((LEGACY, LEGACY+'.1.4'),)
FAILURES = (snmp.SNMPError, TimeoutError, ValueError, TypeError, KeyError, OSError, OverflowError)


def validate_job(job):
    if LEGACY_FLAG in job and (job[LEGACY_FLAG] is not True or job.get(FLAG) is not True):
        raise ValueError('Legacy invalidation requires scoped negative assignment')
    if FLAG in job:
        if (job[FLAG] is not True or job.get('target') != 'route_neighbors'
                or job.get('positive_route_resources') is not True or job.get('chunked') is not True
                or job.get('version') != 'v3' or 'route_scope' not in job):
            raise ValueError('Scoped neighbor negative proof requires authenticated mapped assignment')
        route.job_scope(job)


def _index(index):
    if not isinstance(index,str) or len(index)>128:
        raise ValueError('Invalid neighbor index')
    try:
        return identity.index_scope(index)
    except (TypeError, OverflowError, AttributeError) as exc:
        raise ValueError('Invalid neighbor index') from exc


def _mac(mac):
    if (not isinstance(mac,str) or not re.fullmatch(r'[0-9a-f]{2}(?::[0-9a-f]{2}){5}',mac)
            or not quality.valid_bridge_mac(mac.replace(':',''))):
        raise ValueError('Invalid neighbor MAC')
    return mac


def _empty_base(row, d):
    return (row['status']=='unknown' and d.get('reason')=='empty_unproven'
            and d.get('tables')=={'ip_net_to_physical':'empty_unproven','ip_net_to_media':'empty_unproven'}
            and not d.get('resources') and not d.get('resources_truncated'))


def _candidates(row,d):
    # Modern and legacy walks are mutually exclusive in this collector.
    return identity.neighbor_candidates(d)


def _legacy_index(index):
    try:
        ifindex, *octets = index.split('.')
        ip = ipaddress.IPv4Address('.'.join(octets))
        if not positive.inet_index_matches(index,str(ip),ifindex,legacy=True) or ip.is_unspecified or ip.is_multicast:
            raise ValueError('Invalid legacy neighbor index')
        return ip
    except (AttributeError, TypeError, ValueError):
        raise ValueError('Invalid legacy neighbor index') from None


def _legacy_candidates(d):
    if (d.get('resources_truncated') or d.get('reason')!='missing_identity'
            or d.get('tables')!={'ip_net_to_physical':'empty_unproven','ip_net_to_media':'invalid_or_incomplete'}
            or any(table!='ip_net_to_media' for table,_,_ in d.get('resources',[]))):
        return set()
    gaps={}
    for table,idx,why in d.get('resources',[]):
        if table=='ip_net_to_media':
            _legacy_index(idx)
            gaps.setdefault(idx,set()).add(why)
    return {idx for idx,reasons in gaps.items() if reasons=={'invalid_snapshot'}}


def validate(row):
    p=row[FIELD]
    if (row.get('target')!='route_neighbors' or route.archived_scope([row])['context']!=route.MAPPED_CONTEXT
            or not isinstance(p,dict) or set(p)-{'legacy_invalid'}!={'identity','uptime_before','uptime_after','invalid','empty_boundaries'}):
        raise ValueError('Invalid scoped neighbor report')
    ident=p['identity']
    if (not isinstance(ident,dict) or set(ident)!={'engine','boots'} or not isinstance(ident['engine'],str)
            or not re.fullmatch('[0-9a-f]{64}',ident['engine']) or type(ident['boots']) is not int or not 1<=ident['boots']<2147483647
            or not quality.uint(p['uptime_before']) or not quality.uint(p['uptime_after']) or p['uptime_after']<p['uptime_before']):
        raise ValueError('Invalid authenticated neighbor bracket')
    d=quality.decode(row['detail']); active=set()
    if row['status']=='observed':
        sources={r['source'] for r in row['evidence']['rows']}
        legacy_rows=('legacy_invalid' in p and sources=={'ipNetToMediaTable'}
                     and d.get('tables',{}).get('ip_net_to_physical')=='empty_unproven'
                     and all(r['neighbor_type'] in ('dynamic','static') and not r['state'] for r in row['evidence']['rows']))
        if row.get('positive_only') is not True or not row['evidence']['rows'] or not (sources=={'ipNetToPhysicalTable'} or legacy_rows):
            raise ValueError('Neighbor anchor requires scoped typed positive rows')
        active={positive.raw_key('ip_neighbors',r)[1] for r in row['evidence']['rows']}
    elif row['status']!='unknown':
        raise ValueError('Invalid neighbor report base')
    invalid=p['invalid']; empty=p['empty_boundaries']
    if not isinstance(invalid,list) or len(invalid)>quality.RESOURCE_LIMIT or not isinstance(empty,list):
        raise ValueError('Invalid neighbor proof bounds')
    gaps=_candidates(row,d); seen=set()
    for item in invalid:
        if not isinstance(item,dict) or set(item)!={'index','mac','type'} or type(item['type']) is not int or item['type']!=2:
            raise ValueError('Invalid explicit invalidated mapping')
        idx=item['index']; _index(idx); _mac(item['mac'])
        if idx not in gaps or idx in active or idx in seen:
            raise ValueError('Invalidated mapping contradicts coverage')
        seen.add(idx)
    legacy=p.get('legacy_invalid',[])
    if not isinstance(legacy,list) or len(invalid)+len(legacy)>quality.RESOURCE_LIMIT or (legacy and invalid):
        raise ValueError('Invalid legacy proof bounds')
    if legacy and row['status']=='observed' and sources!={'ipNetToMediaTable'}:
        raise ValueError('Mixed neighbor table proof')
    legacy_gaps=_legacy_candidates(d) if 'legacy_invalid' in p else set()
    for item in legacy:
        if not isinstance(item,dict) or set(item)!={'index','mac','type'} or type(item['type']) is not int or item['type']!=2:
            raise ValueError('Invalid explicit legacy invalidation')
        idx=item['index']; _legacy_index(idx); _mac(item['mac'])
        if idx not in legacy_gaps or idx in active or idx in seen:
            raise ValueError('Legacy invalidation contradicts coverage')
        seen.add(idx)
    if empty:
        roots=TYPED_EMPTY_ROOTS if 'legacy_invalid' in p else EMPTY_ROOTS
        if invalid or legacy or not _empty_base(row,d) or len(empty)!=2*len(roots):
            raise ValueError('Unproved scoped empty neighbor view')
        for (root,cursor),successor in zip(roots*2,empty, strict=False):
            boundary._outside(root,cursor,successor)
    if row['status']=='unknown' and not (invalid or legacy or empty):
        raise ValueError('Empty negative report')
    return p


def _read_invalid(job,kwargs,index):
    _index(index)
    # Address identity is carried by the exact RFC 4293 instance suffix.
    # Retain exact MAC and type checks for the scoped historical mapping.
    oids=[f'.{MODERN}.1.{c}.{index}' for c in (4,6)]
    mac,typ=identity._exact_get(job['host'],oids,kwargs)
    if not isinstance(mac,bytes) or len(mac)!=6 or type(typ) is not int or typ!=2:
        raise ValueError('No exact invalidated mapping')
    return dict(index=index,mac=_mac(mac.hex(':')),type=typ)


def _read_legacy_invalid(job,kwargs,index):
    ip=_legacy_index(index)
    mac,net,typ=identity._exact_get(job['host'],[f'.{LEGACY}.1.{c}.{index}' for c in (2,3,4)],kwargs)
    # SNMP's IPADDRESS decoder returns dotted IPv4 text, OCTET STRING bytes.
    if (net!=str(ip) or not isinstance(net,str) or not isinstance(mac,bytes)
            or len(mac)!=6 or type(typ) is not int or typ!=2):
        raise ValueError('No exact legacy invalidated mapping')
    return dict(index=index,mac=_mac(mac.hex(':')),type=typ)


def collect(job, collect_quality):
    from . import site_snmp
    kwargs=site_snmp._collection_kwargs(job)
    with snmp.strict_walks():
        try:
            ident,up1=identity.identity_sample(job,kwargs)
        except FAILURES:
            return collect_quality(job,kwargs)
        rows=collect_quality(job,kwargs); row=rows[0]
        try:
            d=quality.decode(row['detail']); invalid=[]; empty=[]
            for idx in sorted(_candidates(row,d)):
                try:
                    a=_read_invalid(job,kwargs,idx); b=_read_invalid(job,kwargs,idx)
                    if a==b:
                        invalid.append(a)
                except FAILURES:
                    continue
            legacy=[]
            if job.get(LEGACY_FLAG):
                for idx in sorted(_legacy_candidates(d)):
                    try:
                        a=_read_legacy_invalid(job,kwargs,idx); b=_read_legacy_invalid(job,kwargs,idx)
                        if a==b:
                            legacy.append(a)
                    except FAILURES:
                        continue
            if _empty_base(row,d):
                for root,cursor in (TYPED_EMPTY_ROOTS if job.get(LEGACY_FLAG) else EMPTY_ROOTS)*2:
                    oid,_=boundary._next(job,kwargs,cursor)
                    boundary._outside(root,cursor,oid)
                    empty.append(oid)
            after,up2=identity.identity_sample(job,kwargs)
            if ident!=after or up2<up1:
                return rows
            extended=dict(row,**{FIELD:dict(identity=ident,uptime_before=up1,uptime_after=up2,invalid=invalid,empty_boundaries=empty)})
            if job.get(LEGACY_FLAG):
                extended[FIELD]['legacy_invalid']=legacy
            return site_snmp.validate_result(job,[extended])
        except FAILURES:
            return rows


def reconcile(old,report,fence):
    """Only immediately preceding exact typed scoped positive mapping, no deletion."""
    if (not old or not report or not old.get('neighbor_anchor') or old['receipt']['status']!='observed'
            or old['neighbor_anchor'].get('receipt')!=old['receipt']
            or not 0<fence['observed_at']-old['receipt']['observed_at']<=MAX_AGE
            or fence['seq']<=old['receipt']['seq'] or old['neighbor_anchor']['identity']!=report['identity']
            or old['neighbor_anchor']['uptime_after']>report['uptime_before']):
        return {}
    prior={(positive.raw_key('ip_neighbors',r)[1],r['mac']):r for r in old['resources']
           if (r['source']=='ipNetToPhysicalTable' or ('legacy_invalid' in report and r['source']=='ipNetToMediaTable'
               and r['neighbor_type'] in ('dynamic','static'))) and r['observed_seq']==old['receipt']['seq']
           and r['observed_at']==old['receipt']['observed_at'] and r['observed_sha256']==old['receipt']['sha256']}
    out={}
    for item in report['invalid']+report.get('legacy_invalid',[]):
        key=(item['index'],item['mac']); r=prior.get(key)
        if r is not None:
            out[key]=dict(reason='explicit_invalidated_neighbor_mapping',prior_seq=r['observed_seq'],prior_observed_at=r['observed_at'],
                          prior_sha256=r['observed_sha256'],receipt=fence,identity=report['identity'],
                          uptime_before=report['uptime_before'],uptime_after=report['uptime_after'])
    return out
