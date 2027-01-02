"""Bounded archive-only positive route/neighbor resource projection.
No canonical RIB/FIB mutation, negative authority or path consumers.
"""
from . import site_snmp_quality as quality

MAX_RESOURCES = 4096


def independent_metric_gaps(evidence):
    return any(any(state!='observed' for state in row.get('metric_states',[])) for row in evidence['rows'])


def validate_route_report(evidence, diagnostic):
    tables=diagnostic.get('tables',{})
    state=tables.get('route_rows')
    if (diagnostic.get('reason') not in {'partial_coverage','missing_identity'}
            or state not in {'walk_values_returned','partial_columns','invalid_or_incomplete'}
            or not set(tables)<=set(quality.TABLES['routes'])
            or len(evidence['rows'])<evidence['count_before'] and state=='walk_values_returned'):
        raise ValueError('Positive routes contradict required walk coverage')
    if any('metric_states' in row for row in evidence['rows']):
        expected='partial_columns' if independent_metric_gaps(evidence) else 'walk_values_returned'
        if tables.get('route_metrics')!=expected:
            raise ValueError('Independent metric coverage contradicts cell evidence')
    if diagnostic['reason']=='missing_identity' and 'invalid_or_incomplete' not in tables.values():
        raise ValueError('Missing route gap evidence')
    from .site_route_evidence import parse_index, MAX_ROUTES
    if evidence['count_before']>MAX_ROUTES and (state!='partial_columns' or diagnostic['reason']!='partial_coverage' or diagnostic.get('resources') or diagnostic.get('resources_truncated')):
        raise ValueError('Bounded large sample cannot assert individual gaps')
    indexes={row['index'] for row in evidence['rows']}
    gaps=set()
    for table,idx,_ in diagnostic.get('resources',[]):
        if table=='route_rows':
            parse_index(idx)
            if idx in indexes or state=='walk_values_returned':
                raise ValueError('Positive route contradicts a row gap')
            gaps.add(idx)
    if len(indexes|gaps)>evidence['count_before']:
        raise ValueError('Route gap indexes exceed bracketed count')
    quality.validate_optional_route_coverage(evidence, diagnostic)


def validate_archived(row):
    from . import site_route_evidence as route, site_snmp, site04_route_withdrawal as withdrawal
    from . import site04_route_complete as complete_scope
    from . import site04_neighbor_negative as neighbor_negative
    if neighbor_negative.FIELD in row:
        neighbor_negative.validate(row)
        row={k:v for k,v in row.items() if k!=neighbor_negative.FIELD}
    if complete_scope.FIELD in row:
        complete_scope.validate(row)
        row={k:v for k,v in row.items() if k!=complete_scope.FIELD}
    if withdrawal.FIELD in row:
        withdrawal.validate(row)
        row={k:v for k,v in row.items() if k!=withdrawal.FIELD}
    if row.get('positive_only') is not True or row.get('status')!='observed' or row.get('kind')!='snmp' or row.get('value') is not None or set(row)!={'kind','target','status','value','detail','evidence','positive_only'}:
        raise ValueError('Invalid positive archive')
    if row['target']=='routes':
        route.validate(row['evidence'],positive_only=True)
        if row['detail']:
            validate_route_report(row['evidence'],quality.decode(row['detail']))
        elif row['evidence']['count_before']>route.MAX_ROUTES or len(row['evidence']['rows'])!=row['evidence']['count_before'] or independent_metric_gaps(row['evidence']):
            raise ValueError('Missing partial route report')
    elif row['target']=='route_neighbors':
        scope=row['evidence']['scope']
        if set(row['evidence'])!={'scope','rows'} or scope!=route.mapped_scope(scope.get('context_name'),scope.get('vrf_label')):
            raise ValueError('Invalid neighbor scope')
        site_snmp.validate_result(dict(target='ip_neighbors',chunked=True,positive_network_resources=True),
                                  [dict(row,target='ip_neighbors',evidence=row['evidence']['rows'])])
    else:
        raise ValueError('Invalid positive route category')


def paged_epoch(row):
    """Read an already-validated positive sample's explicit epoch, not authority."""
    from .site_route_evidence import LARGE_PAGES_FIELD
    evidence = row.get('evidence', {})
    report = evidence.get(LARGE_PAGES_FIELD)
    if report is None:
        return None
    return dict(identity=report['identity'], uptime_before=evidence['uptime_before'],
                uptime_after=evidence['uptime_after'])


def authenticated_epoch(row):
    """One continuity view across existing authenticated route contracts.

    The outer complete/withdrawal bracket covers the inner paged scan when
    present. This is a fence only; never an inactive/complete proof by itself.
    """
    from . import site04_route_complete as complete, site04_route_withdrawal as withdrawal
    if row.get('target')!='routes':
        return None
    if complete.FIELD in row:
        proof=complete.validate(row)
    elif withdrawal.FIELD in row:
        proof=withdrawal.validate(row)
    else:
        epoch=paged_epoch(row) if row.get('status')=='observed' else None
        return dict(epoch,kind='page') if epoch else None
    return dict(identity=proof['identity'],uptime_before=proof['uptime_before'],
                uptime_after=proof['uptime_after'],kind='bracket')


def epoch_boundary(older, newer):
    if older and newer and (older['identity']!=newer['identity']
            or older['uptime_after']>newer['uptime_before']):
        return ('authenticated_page_epoch_discontinuity' if older.get('kind')==newer.get('kind')=='page'
                else 'authenticated_epoch_discontinuity')
    return None


def _receipt(raw):
    return dict(seq=raw['seq'], observed_at=raw['observed_at'], status=raw['status'])


def _resource_slot(target, resource):
    if target=='routes':
        return ('route_rows', resource['index'])
    from .site04_positive_network import raw_key
    return raw_key('ip_neighbors', resource)


def _metric_signature(resource):
    return tuple(resource[k] for k in ('ifindex','type','protocol','status'))


def _initial_metrics(resource, raw, fence, latest_row, omitted_reason, as_of, max_age):
    out=[]
    for n,(value,state) in enumerate(zip(resource['metrics'],resource['metric_states'], strict=False),1):
        latest_reason=(None if state=='observed' else state) if latest_row else omitted_reason
        reason='stale' if as_of-raw['observed_at']>max_age else latest_reason
        # Retain the reason from the latest admitted receipt; an older missing
        # cell does not diagnose a later omitted resource.
        out.append(dict(metric=n,value=value,state='observed_at_view' if reason is None else
                        'retained_unknown' if value is not None else 'unavailable',
                        unknown_reason=reason,latest_reason=latest_reason,
                        observed_at=raw['observed_at'] if value is not None else None,
                        observed_seq=raw['seq'] if value is not None else None,
                        freshness_receipt=fence))
    return out


def _retain_metrics(resource, evidence, raw, as_of, max_age):
    for cell,value in zip(evidence['metric_observations'],resource['metrics'], strict=False):
        if cell['value'] is None and value is not None:
            cell.update(value=value,state='retained_unknown',observed_at=raw['observed_at'],observed_seq=raw['seq'])
            if as_of-raw['observed_at']>max_age:
                cell['unknown_reason']='stale'


def project(candidates, admitted, as_of, max_age):
    """Replay only within admitted scope and observed continuity boundaries.

    The latest receipt is the freshness fence, not the last positive row.
    Uptime regression is a discontinuity (including wrap), not proof of reboot.
    A mapping change is comparison of two positive observations of the same
    MIB slot, not deletion, continuous identity or physical disappearance.
    """
    latest,scope,envelope=candidates[0]
    if (latest['disposition'] not in {'live','history'} or not admitted(latest,scope)
            or len(candidates)>1 and candidates[1][0]['observed_at']==latest['observed_at']):
        return None
    if latest['status']=='observed' and envelope.get('positive_only') is not True:
        return None
    target=envelope['target']
    fence=_receipt(latest)
    latest_diag=quality.archived_diagnostic(envelope,target) if latest['status']=='unknown' else {}
    # Multiple reported reasons for an index are not a unique diagnosis.
    hints=quality.archived_resources(envelope,target)
    gaps={}
    for table,index,reason in hints.get('entries',[]):
        gaps.setdefault((table,index),set()).add(reason)
    seen={}
    slots={}
    metric_open={}
    previous_time=None
    newer_uptime=None
    newer_epoch=None
    boundary=None
    mode=False
    for i,(raw,other,row) in enumerate(candidates):
        ts=raw['observed_at']
        reason=None
        if raw['job_key']!=latest['job_key'] or other!=scope or not admitted(raw,other):
            reason='assignment_or_scope_boundary'
        elif raw['disposition'] not in {'live','history'}:
            reason='retired_receipt'
        elif previous_time==ts or i+1<len(candidates) and candidates[i+1][0]['observed_at']==ts:
            reason='conflicting_time'
        elif raw['status']=='observed' and row.get('positive_only') is not True:
            reason='legacy_receipt'
        if reason:
            boundary=dict(reason=reason, observed_at=ts, seq=raw['seq'])
            break
        previous_time=ts
        if raw['status']=='observed':
            validate_archived(row)
        if target=='routes' and raw['status']=='observed':
            uptime=(row['evidence']['uptime_before'],row['evidence']['uptime_after'])
            if newer_uptime is not None and any(old>new for old,new in zip(uptime,newer_uptime, strict=False)):
                boundary=dict(reason='uptime_discontinuity',observed_at=ts,seq=raw['seq'])
                break
            newer_uptime=uptime
        if target=='routes':
            epoch=authenticated_epoch(row)
            if epoch:
                reason=epoch_boundary(epoch,newer_epoch)
                if reason:
                    boundary=dict(reason=reason,observed_at=ts,seq=raw['seq'])
                    break
                newer_epoch=epoch
        if raw['status']=='unknown':
            continue
        mode=True
        for resource in row['evidence']['rows']:
            slot=_resource_slot(target,resource)
            key=resource['index'] if target=='routes' else (resource['address_family'],resource['ip'],resource['ifindex'],resource['mac'],resource['source'])
            if key in seen:
                if key in metric_open:
                    # Do not bridge an intervening change in core route fields
                    # or a legacy/non-independent observation of this index.
                    if 'metric_states' not in resource or _metric_signature(resource)!=metric_open[key]:
                        del metric_open[key]
                    else:
                        _retain_metrics(resource,seen[key],raw,as_of,max_age)
                continue
            if len(seen)>=MAX_RESOURCES:
                return dict(state='budget_exceeded',resources=[],current_count=None,retained_count=None,
                            freshness_receipt=fence,replay_boundary=None)
            current=i==0 and 0<=as_of-ts<=max_age
            evidence=dict(resource,observed_at=ts,observed_seq=raw['seq'],resource_state='observed_at_view' if current else 'retained_unknown',unknown_reason=None)
            gap=gaps.get(slot,set()) if i>0 else set()
            gap_reason=(next(iter(gap)) if len(gap)==1 else 'mixed_resource_coverage' if gap else None)
            if not current:
                if len(gap)==1:
                    evidence['resource_gap']=dict(table=slot[0],index=slot[1],reason=gap_reason,seq=fence['seq'],observed_at=fence['observed_at'])
                mapping=slots.get(slot)
                if mapping and target=='route_neighbors' and mapping['mac']!=resource['mac']:
                    evidence['mapping_observation']=mapping
                evidence['unknown_reason']=('stale' if as_of-ts>max_age else
                    gap_reason or latest_diag.get('reason') or
                    ('mapping_changed' if 'mapping_observation' in evidence else 'resource_not_observed'))
            if target=='routes' and 'metric_states' in resource:
                omitted_reason=gap_reason or latest_diag.get('reason') or 'resource_not_observed'
                evidence['metric_observations']=_initial_metrics(resource,raw,fence,i==0,omitted_reason,as_of,max_age)
                metric_open[key]=_metric_signature(resource)
            seen[key]=evidence
            if target=='route_neighbors':
                slots.setdefault(slot,dict(mac=resource['mac'],seq=raw['seq'],observed_at=ts))
    if not mode:
        return None
    resources=list(seen.values())
    current=sum(row['resource_state']=='observed_at_view' for row in resources)
    return dict(state='positive_only' if current else 'stale' if as_of-latest['observed_at']>max_age else 'unavailable',
                resources=resources,current_count=current,retained_count=len(resources)-current,
                freshness_receipt=fence,replay_boundary=boundary)
