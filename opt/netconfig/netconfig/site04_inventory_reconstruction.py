"""Read-only, bounded historical inventory evidence, never an as-of state oracle.

Archive observations, current retained checkpoints and historical events have
independent coverage. Never replay events into a graph or resurrect a scope.
"""
import math
import time
import json
from .topology_snapshot import atomic_read

MAX_ARCHIVE_COMPONENTS = 2048
MAX_ARCHIVE_DISPLAY = 128


def cutoff_time(value, now):
    if (type(value) not in (int, float) or not 0 <= value <= now
            or not math.isfinite(value)):
        raise ValueError('Invalid historical inventory cutoff')
    return float(value)


def receipt_times_valid(value, ceiling):
    """Defensive bound on retained evidence references, not a signature check."""
    if isinstance(value, dict):
        for key, item in value.items():
            if key in {'observed_at', 'prior_observed_at', 'member_since', 'admission_since'}:
                # Optional metric observations have no positive timestamp.
                if item is None and key == 'observed_at':
                    continue
                if type(item) not in (int, float) or not 0 <= item <= ceiling or not math.isfinite(item):
                    return False
            elif not receipt_times_valid(item, ceiling):
                return False
    elif isinstance(value, list):
        return all(receipt_times_valid(item, ceiling) for item in value)
    return True


def archived_components(conn, grouped, roster, as_of, max_age, device_filter=""):
    """Use exactly the graph's selected epoch and ranked archive receipts.

    No backfill from earlier positive rows when a later receipt is Unknown,
    retired, stale, conflicted or outside the historical issued assignment.
    """
    from . import site04_durable_components as components
    from .site04_durable_inventory import _receipt
    result = dict(state='retained_component_reports_only', scopes=[], count=0, truncated=False)
    for (device, category), candidates in sorted(grouped.items()):
        if category not in components.CATEGORIES or (device_filter and device != device_filter):
            continue
        raw = candidates[0]
        ts = raw['observed_at']
        scope = dict(device=device, category=category, generation=raw['generation'],
                     instance=raw['instance'], receipt=_receipt(raw), job_key=raw['job_key'],
                     state='unavailable', resources=[], resource_count=None)
        result['scopes'].append(scope)
        if len(candidates)>1 and candidates[1]['observed_at']==ts:
            scope['state']='conflicting_receipts'
            continue
        if not components.disposition_ok(category, raw['disposition']):
            scope['state']='outside_admitted_disposition'
            continue
        if as_of-ts>max_age:
            scope['state']='stale'
            continue
        binding = components.binding(conn, raw, as_of, roster)
        if binding is None:
            scope['state']='outside_historical_admission'
            continue
        try:
            envelope=json.loads(raw['body'])
            if (not isinstance(envelope,list) or len(envelope)!=1
                    or envelope[0]['target']!=category or envelope[0]['status']!=raw['status']):
                raise ValueError('Mismatched receipt')
            field=components.entity.FIELD if category=='identity' else components.adjacency.FIELD
            if field not in envelope[0]:
                scope['state']='complete_evidence_unavailable'
                continue
            proof, resources=components._rows(category,envelope[0],scope['receipt'])
        except (ValueError, TypeError, KeyError, IndexError, AttributeError, OverflowError, RecursionError):
            scope['state']='invalid_receipt'
            continue
        if result['count']+len(resources)>MAX_ARCHIVE_COMPONENTS:
            return dict(result,state='budget_exceeded',scopes=[],count=None,truncated=False)
        remaining=max(0,MAX_ARCHIVE_DISPLAY-result['count'])
        scope.update(state='reported_view_at_cutoff' if resources else 'empty_visible_cache_only',
                     resource_count=len(resources), binding=binding,
                     engine_epoch=proof['identity'], resources=resources[:remaining])
        result['count']+=len(resources)
    result['truncated']=result['count']>MAX_ARCHIVE_DISPLAY
    return result


@atomic_read
def reconstruct(manager, site, as_of, max_age=900, device=''):
    """Three independent evidence lanes under one existing database snapshot.

    Cutoff is observation time, not a claim about what was known at that time.
    Current durable visibility fences still apply. Events span generations but
    remain separately labelled; they never fill missing snapshot rows.
    """
    from . import historical_topology as history, site04_durable_inventory as inv
    from . import site04_permanent_ledger as ledger
    now=time.time()
    cutoff=cutoff_time(as_of,now)
    if type(max_age) is not int or not 60<=max_age<=3600:
        raise ValueError('Invalid historical freshness window')
    archive=dict(state='outside_archive_window',generation='',instance='',nodes=[],edges=[],routes=[],
                 inventory_components=dict(state='unavailable',scopes=[],count=None,truncated=False))
    if cutoff>=now-history.site.ARCHIVE_SECONDS:
        # At the exact boundary a few microseconds may elapse in the nested
        # graph call. Do not convert unrelated invalid graph errors to absence.
        try:
            archive=history.graph(manager,site,cutoff,max_age,include_inventory=True,inventory_device=device)
        except ValueError:
            if cutoff>=time.time()-history.site.ARCHIVE_SECONDS:
                raise
    return dict(site=site,device_filter=device,as_of=cutoff,max_age=max_age,
                state='bounded_retained_evidence_only',complete_inventory=False,
                physical_topology='unverified',packet_forwarding='unverified',
                archive=archive,
                durable_routes=inv.view(manager,site,device,as_of=cutoff),
                durable_components=inv.view(manager,site,device,component_view=True,as_of=cutoff),
                lifecycle=ledger.view(manager,site,device,as_of=cutoff))
