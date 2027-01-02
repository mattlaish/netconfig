"""Bounded SQLite and guarded PostgreSQL resource evidence, never routing authority.

One compact, transactionally replaced checkpoint per site. Optional bounded
prior versions share its storage budget. No archive replay or backfill: an
admitted receipt is the only source of evidence.
"""
import copy
import hashlib
import math
import json
import os
import re
import time

from . import site04_route_withdrawal as withdrawal, site04_route_complete as complete_scope, site04_neighbor_negative as neighbor_negative

from . import site04_route_projection as projection, site_snmp_quality as quality, site_roster
from .site_route_evidence import archived_scope
from .restore_fence import pair_current
from .topology_snapshot import atomic_read
from . import site04_durable_components as components

FLAG = 'NETCONFIG_SITE04_DURABLE_ROUTE_INVENTORY'
VERSION_FLAG = 'NETCONFIG_SITE04_RETAINED_CHECKPOINT_VERSIONS'
MAX_VERSIONS = 4
TABLE = 'site04_route_inventory'
RETENTION_SECONDS = 30 * 86400
MAX_SITES = 100
MAX_SCOPES = 128
MAX_RESOURCES = 4096
MAX_SITE_BYTES = 8 * 1024 * 1024
MAX_TOTAL_BYTES = 64 * 1024 * 1024
MAX_DISPLAY = 128
CATEGORIES = {'routes', 'route_neighbors'}


def _postgres(conn):
    return getattr(conn, 'dialect', 'sqlite') == 'postgres'


def enabled(conn):
    if (os.environ.get(FLAG) != '1'
            or os.environ.get('NETCONFIG_SITE04_POSITIVE_ROUTE_RESOURCES') != '1'):
        return False
    if _postgres(conn):
        from .site_contract import fence_ready
        return fence_ready(conn)
    return getattr(conn, 'dialect', 'sqlite') == 'sqlite'


def _schema(if_missing):
    return (f'CREATE TABLE {"IF NOT EXISTS " if if_missing else ""}{TABLE} (site TEXT PRIMARY KEY, '
            'updated_at DOUBLE PRECISION NOT NULL, state TEXT NOT NULL, '
            'body TEXT NOT NULL, digest TEXT NOT NULL)')


def ensure_schema(conn):
    if getattr(conn, 'dialect', 'sqlite') == 'sqlite':
        conn.execute(_schema(True))
    # PostgreSQL DDL belongs exclusively to the atomic V10 guard installation
    # or coordinated upgrade, never ordinary lazy schema initialization.


def create_guarded_postgres_schema(conn):
    if not _postgres(conn) or not conn._transaction_depth:
        raise RuntimeError('Inventory schema requires owning PostgreSQL guard transaction')
    # No IF NOT EXISTS: never adopt a preexisting unguarded table or its data.
    conn.execute(_schema(False))


def _present(conn):
    from .site_snmp_controller import table_present
    if _postgres(conn):
        from .site_contract import fence_ready
        if fence_ready(conn):
            return True
        if table_present(conn, TABLE):
            raise RuntimeError('Inventory storage lacks exact V10 guard; explicit repair required')
        return False
    return getattr(conn, 'dialect', 'sqlite') == 'sqlite' and table_present(conn, TABLE)


def _write_ready(conn):
    if not conn._transaction_depth:
        raise RuntimeError('Inventory mutation requires owning transaction')
    if _postgres(conn):
        # The shared fence must be held before reading the checkpoint or
        # global capacity totals, not merely by the eventual write trigger.
        from .site_snmp_controller import pg_fence
        pg_fence(conn)
        if not _present(conn):
            return False
        # A snapshot taken before waiting for the lock could miss another
        # site's committed checkpoint. Read committed is required for caps.
        if conn.execute('SHOW transaction_isolation').fetchone()['transaction_isolation'] != 'read committed':
            raise RuntimeError('Inventory mutation requires PostgreSQL read committed isolation')
        return True
    return _present(conn)


def _now(conn):
    if _postgres(conn):
        return float(conn.execute('SELECT EXTRACT(EPOCH FROM clock_timestamp()) AS now').fetchone()['now'])
    return time.time()


def _dump(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(',', ':'), allow_nan=False)


def _digest(body):
    return hashlib.sha256(body.encode('utf-8')).hexdigest()


def _load(conn, site):
    # Bound the read before materializing the body. Hash detects accidental
    # damage, not a malicious database writer or whole-home rollback.
    row = conn.execute(f'SELECT updated_at,state,digest,CASE WHEN LENGTH(body)<=? THEN body ELSE NULL END AS body FROM {TABLE} WHERE site=?',
                       (MAX_SITE_BYTES, site)).fetchone()
    if row is None:
        return None, []
    if row['body'] is None or _digest(row['body']) != row['digest']:
        raise ValueError('Invalid retained checkpoint')
    data = json.loads(row['body'])
    if not isinstance(data, list) or len(data) > MAX_SCOPES or sum(len(s['resources']) for s in data) > MAX_RESOURCES:
        raise ValueError('Invalid retained checkpoint')
    if _resource_total(data) > MAX_RESOURCES:
        raise ValueError('Invalid retained version budget')
    for scope in data:
        _versions(scope)
    return row, data


def _receipt(raw):
    return dict(seq=raw['seq'], observed_at=raw['observed_at'], status=raw['status'], sha256=_digest(raw['body']))


def _scope_key(device, category, scope):
    return device, category, scope.get('context_name', '')


def _key(category, row):
    if category == 'routes':
        return row['index']
    return (row['address_family'], row['ip'], row['ifindex'], row['mac'], row['source'])


def _binding(conn, raw, scope, now, roster=None):
    """Require exact issued administrative scope and membership, no legacy fallback."""
    if roster is None:
        roster = site_roster.as_of(conn, raw['site'], now)
    if roster['state'] != 'administrative_checkpoint' or not roster['enabled'] or roster['generation'] != raw['generation']:
        return None
    member = next((m for m in roster['members'] if m['name'] == raw['device'] and m['enabled']), None)
    entry = next((e for e in roster.get('route_admission', {}).get(raw['device'], [])
                  if e['target'] == raw['category'] and e['context_name'] == scope.get('context_name', '')
                  and e['vrf_label'] == scope.get('vrf_label', '') and e['job_key'] == raw['job_key']), None)
    if not member or not entry or raw['observed_at'] < max(member['member_since'], entry['since']):
        return None
    return dict(generation=raw['generation'], instance=raw['instance'], job_key=raw['job_key'],
                managed_id=member['managed_id'], member_since=member['member_since'], admission_since=entry['since'])


def _without_versions(scope):
    return {k: v for k, v in scope.items() if k != 'versions'}


def _versionable(scope):
    from .site04_inventory_reconstruction import receipt_times_valid
    r = scope['receipt']
    return (scope.get('boundary') is None
            and scope.get('high_seq', r['seq']) == r['seq']
            and receipt_times_valid(scope, r['observed_at']))


def _valid_version_receipt(r):
    return (isinstance(r, dict) and set(r) == {'seq', 'observed_at', 'status', 'sha256'}
            and type(r['seq']) is int and 0 < r['seq'] < 2**63
            and type(r['observed_at']) in (int, float) and math.isfinite(r['observed_at'])
            and r['observed_at'] >= 0 and r['status'] in ('observed', 'unknown')
            and isinstance(r['sha256'], str) and re.fullmatch('[0-9a-f]{64}', r['sha256']))


# Bound receipt references, not an additional route table or capacity policy.
MAX_TRAVERSAL_WINDOWS = 32


def _route_index_order(index):
    from .site_route_evidence import parse_index
    parse_index(index)
    return tuple(int(x) for x in index.split('.'))


def _validated_traversal(scope):
    """A compact chain of admitted, reported traversal windows, never a snapshot.

    The checkpoint hash detects accidental damage, not a malicious DB writer.
    Exact receipt provenance is checked against the retained rows on read.
    """
    from . import site_route_evidence as route
    chain = scope.get('route_traversal')
    if chain is None:
        return None
    if (scope['category'] != 'routes' or scope.get('boundary')
            or not isinstance(chain, dict) or set(chain) != {'identity','count','windows'}
            or not route._valid_page_identity(chain['identity'])
            or type(chain['count']) is not int or not route.MAX_WINDOW_ROWS < chain['count'] < 2**32
            or not isinstance(chain['windows'], list) or not 1 <= len(chain['windows']) <= MAX_TRAVERSAL_WINDOWS):
        raise ValueError('Invalid retained route traversal')
    prev = None
    for w in chain['windows']:
        if (not isinstance(w, dict) or set(w) != {'receipt','start','end','scanned','positive','positive_indexes_sha256','tail','uptime_before','uptime_after'}
                or not _valid_version_receipt(w['receipt']) or w['receipt']['status'] != 'observed'
                or type(w['scanned']) is not int or not 1 <= w['scanned'] <= min(route.MAX_WINDOW_ROWS, chain['count'])
                or type(w['positive']) is not int or not 1 <= w['positive'] <= w['scanned']
                or not isinstance(w['positive_indexes_sha256'], str) or not re.fullmatch('[0-9a-f]{64}', w['positive_indexes_sha256'])
                or type(w['tail']) is not bool or not w['tail'] and w['scanned'] != route.MAX_WINDOW_ROWS
                or type(w['uptime_before']) is not int or type(w['uptime_after']) is not int
                or not 0 <= w['uptime_before'] <= w['uptime_after'] < 2**32
                or not isinstance(w['end'], str)):
            raise ValueError('Invalid retained route window')
        end = _route_index_order(w['end'])
        if prev is None:
            if w['start'] is not None:
                raise ValueError('Traversal has no root')
        elif (prev['tail'] or w['start'] != prev['end'] or end <= _route_index_order(prev['end'])
                or w['receipt']['seq'] <= prev['receipt']['seq']
                or w['receipt']['observed_at'] <= prev['receipt']['observed_at']
                or w['uptime_before'] < prev['uptime_after']):
            raise ValueError('Discontinuous route traversal')
        prev = w
    if prev['receipt'] != scope['receipt']:
        raise ValueError('Traversal not bound to current receipt')
    return chain


def _advance_traversal(base, old, envelope):
    from . import site_route_evidence as route
    if (os.environ.get(route.RESUME_ENV) != '1' or base['category'] != 'routes'
            or base['boundary'] or envelope.get('status') != 'observed'
            or envelope.get('positive_only') is not True):
        return
    ev = envelope['evidence']
    report = ev.get(route.LARGE_PAGES_FIELD)
    if not report or ev['count_before'] <= route.MAX_WINDOW_ROWS or not ev['rows']:
        return
    # The enclosing archive projection has already validated the full receipt,
    # including exact active status indexes, boundaries, count and epoch.
    entries = [entry for page in report['pages'] for entry in page['scanned']]
    if not entries:
        return
    start = report.get('start_index')
    w = dict(receipt=base['receipt'], start=start, end=entries[-1][0], scanned=len(entries),
             positive=len(ev['rows']), positive_indexes_sha256=_digest(_dump([r['index'] for r in ev['rows']])),
             tail=report['pages'][-1]['boundary'] is not None,
             uptime_before=ev['uptime_before'], uptime_after=ev['uptime_after'])
    if start is None:
        chain = dict(identity=report['identity'], count=ev['count_before'], windows=[w])
    else:
        try:
            prior = _validated_traversal(old) if old else None
        except (ValueError, TypeError, KeyError, AttributeError, IndexError):
            return
        if (not prior or prior['identity'] != report['identity'] or prior['count'] != ev['count_before']
                or len(prior['windows']) >= MAX_TRAVERSAL_WINDOWS):
            return
        chain = dict(prior, windows=prior['windows'] + [w])
    base['route_traversal'] = chain
    try:
        _validated_traversal(base)
    except (ValueError, TypeError, KeyError, AttributeError, IndexError):
        base.pop('route_traversal', None)


def _traversal_view(scope):
    """Read the whole retained scope before row pagination. No completion authority."""
    from . import site_route_evidence as route
    if os.environ.get(route.RESUME_ENV) != '1' or 'route_traversal' not in scope:
        return None
    try:
        chain = _validated_traversal(scope)
        windows = chain['windows']
        refs = {(w['receipt']['seq'], w['receipt']['sha256'], w['receipt']['observed_at']): w for w in windows}
        indexes = {ref: [] for ref in refs}
        seen = set()
        for row in scope['resources']:
            ref = (row['observed_seq'], row['observed_sha256'], row['observed_at'])
            if ref not in refs:
                continue
            w = refs[ref]
            idx = _route_index_order(row['index'])
            if row['index'] in seen or idx > _route_index_order(w['end']) or (w['start'] is not None and idx <= _route_index_order(w['start'])):
                raise ValueError('Traversal row provenance inconsistent')
            seen.add(row['index'])
            indexes[ref].append(row['index'])
        scanned = sum(w['scanned'] for w in windows)
        positive = sum(w['positive'] for w in windows)
        retained = len(seen)
        exact = all(len(indexes[ref]) == w['positive']
                    and _digest(_dump(sorted(indexes[ref], key=_route_index_order))) == w['positive_indexes_sha256']
                    for ref,w in refs.items())
        state = ('positive_provenance_gap' if not exact else
                 'root_to_tail_count_matches' if windows[-1]['tail'] and scanned == chain['count'] else
                 'root_to_tail_count_differs' if windows[-1]['tail'] else 'root_prefix_reported')
        return dict(state=state, reported_count=chain['count'], scanned_status_rows=scanned,
                    reported_positive_rows=positive, retained_positive_rows=retained,
                    window_count=len(windows), first_receipt=windows[0]['receipt'], last_receipt=windows[-1]['receipt'],
                    tail_reported=windows[-1]['tail'], complete=False, authority='historical_reported_traversal_only')
    except (ValueError, TypeError, KeyError, AttributeError, IndexError):
        return dict(state='invalid_traversal_metadata', complete=False, authority='none')


def _versions(scope):
    """Validate closed, nonoverlapping prior checkpoint intervals.

    Hashes identify stored receipt bodies. This is not device authentication or
    tamper protection against a database writer. Never fill an interval gap.
    """
    versions = scope.get('versions', [])
    if not isinstance(versions, list) or len(versions) > MAX_VERSIONS:
        raise ValueError('Invalid retained checkpoint versions')
    previous = None
    current = scope['receipt']
    if versions and (not _valid_version_receipt(current) or not _versionable(_without_versions(scope))):
        raise ValueError('Invalid current checkpoint version boundary')
    for item in versions:
        if not isinstance(item, dict) or set(item) != {'checkpoint', 'successor'}:
            raise ValueError('Invalid retained checkpoint version')
        snap, end = item['checkpoint'], item['successor']
        if (not isinstance(snap, dict) or 'versions' in snap
                or not isinstance(snap.get('resources'), list)
                or any(snap.get(k) != scope.get(k) for k in ('device', 'category', 'scope', 'binding'))
                or not _valid_version_receipt(snap.get('receipt')) or not _valid_version_receipt(end)
                or not _versionable(snap)):
            raise ValueError('Invalid retained checkpoint version binding')
        r = snap['receipt']
        if (not r['observed_at'] < end['observed_at'] <= current['observed_at']
                or not r['seq'] < end['seq'] <= current['seq']
                or (end['observed_at'] == current['observed_at'] or end['seq'] == current['seq']) and end != current
                or previous and (r['observed_at'] < previous['observed_at'] or r['seq'] < previous['seq']
                                 or (r['observed_at'] == previous['observed_at'] or r['seq'] == previous['seq']) and r != previous)):
            raise ValueError('Overlapping or inconsistent checkpoint intervals')
        previous = end
    return versions


def _retain_versions(old, new):
    # A late/conflicting, retired, reassigned or epoch-boundary receipt can
    # make prior observation intervals ambiguous. Withhold rather than replay.
    if (old is None or not _versionable(_without_versions(old)) or not _versionable(new)
            or any(old[k] != new[k] for k in ('device', 'category', 'scope', 'binding'))
            or old['receipt']['seq'] >= new['receipt']['seq']
            or old['receipt']['observed_at'] >= new['receipt']['observed_at']):
        new.pop('versions', None)
        return
    versions = list(_versions(old))
    if os.environ.get(VERSION_FLAG) == '1':
        versions.append(dict(checkpoint=_without_versions(old), successor=new['receipt']))
    if versions:
        new['versions'] = versions[-MAX_VERSIONS:]


def _resource_total(scopes):
    return sum(len(s['resources']) + sum(len(v['checkpoint']['resources']) for v in s.get('versions', [])) for s in scopes)


def _trim_versions(scopes, byte_limit):
    """Use existing site/global budgets; never suppress current rows for history.

    Drop oldest closed versions first. Recompute exact JSON once after trim;
    subtracting only each item's serialized length is a conservative bound.
    """
    if not any(s.get('versions') for s in scopes):
        return
    size, count = len(_dump(scopes)), _resource_total(scopes)
    entries = sorted((v['checkpoint']['receipt']['observed_at'], n, i, v)
                     for n, s in enumerate(scopes) for i, v in enumerate(s.get('versions', [])))
    for _, n, _, v in entries:
        if size <= byte_limit and count <= MAX_RESOURCES:
            break
        versions = scopes[n]['versions']
        versions.remove(v)
        if not versions:
            scopes[n].pop('versions')
        size -= len(_dump(v))
        count -= len(v['checkpoint']['resources'])


def _prior_at(scope, as_of):
    if os.environ.get(VERSION_FLAG) != '1':
        return None
    return next((v['checkpoint'] for v in _versions(scope)
                 if v['checkpoint']['receipt']['observed_at'] <= as_of < v['successor']['observed_at']), None)


def _expire(scopes, cutoff):
    """Age out evidence, not resources on the equipment. Never refresh a cell."""
    result = []
    for scope in scopes:
        if scope['receipt']['observed_at'] < cutoff:
            continue
        versions = []
        for v in scope.pop('versions', []):
            snap = v['checkpoint']
            # Preserve an exact prior version or none, never a partially
            # pruned historical snapshot presented as its original contents.
            retained = _expire([copy.deepcopy(snap)], cutoff)
            if retained and retained[0] == snap:
                versions.append(v)
        if versions:
            scope['versions'] = versions
        scope['resources'] = [r for r in scope['resources'] if r['observed_at'] >= cutoff]
        if 'route_traversal' in scope:
            try:
                chain = _validated_traversal(scope)
                if chain['windows'][0]['receipt']['observed_at'] < cutoff:
                    scope.pop('route_traversal')
            except (ValueError, TypeError, KeyError, AttributeError, IndexError):
                scope.pop('route_traversal', None)
        for key in ('page_epoch','route_epoch'):
            if scope.get(key,{}).get('receipt',{}).get('observed_at',cutoff) < cutoff:
                scope.pop(key,None)
        if scope.get('component_epoch',{}).get('observed_at',cutoff) < cutoff:
            scope.pop('component_epoch',None)
        if scope.get('component_anchor',{}).get('receipt',{}).get('observed_at',cutoff) < cutoff:
            scope.pop('component_anchor',None)
        for row in scope['resources']:
            event = row.get('lifecycle_observation')
            if event and min(event['prior']['observed_at'], event['receipt']['observed_at']) < cutoff:
                row.pop('lifecycle_observation', None)
            for cell in row.get('metric_observations', []):
                if cell['observed_at'] is not None and cell['observed_at'] < cutoff:
                    cell.update(value=None, observed_at=None, observed_seq=None, observed_sha256=None,
                                state='unavailable', unknown_reason='retention_expired')
        result.append(scope)
    return result


def _save(conn, site, scopes, ts, previous):
    totals = conn.execute(f'SELECT COUNT(*) AS n,COALESCE(SUM(LENGTH(body)),0) AS size FROM {TABLE} WHERE site<>?', (site,)).fetchone()
    _trim_versions(scopes, min(MAX_SITE_BYTES, MAX_TOTAL_BYTES - totals['size']))
    body = _dump(scopes)
    over = (len(scopes) > MAX_SCOPES or _resource_total(scopes) > MAX_RESOURCES
            or len(body) > MAX_SITE_BYTES or totals['size'] + len(body) > MAX_TOTAL_BYTES)
    if previous is None and totals['n'] >= MAX_SITES:
        # Never silently evict another site's evidence. A missing checkpoint
        # is explicitly not captured; it is not an empty inventory.
        return False
    if over:
        # Keep the last accepted bounded checkpoint intact; suppress its view
        # until retention expires. No further accumulation or hidden eviction.
        if previous is not None:
            conn.execute(f"UPDATE {TABLE} SET state='capacity_exceeded' WHERE site=?", (site,))
            return False
        body = '[]'
        if totals['size'] + len(body) > MAX_TOTAL_BYTES:
            return False
    conn.execute(f'INSERT INTO {TABLE}(site,updated_at,state,body,digest) VALUES(?,?,?,?,?) '
                 'ON CONFLICT(site) DO UPDATE SET updated_at=excluded.updated_at,state=excluded.state,body=excluded.body,digest=excluded.digest',
                 (site, ts, 'capacity_exceeded' if over else 'available', body, _digest(body)))
    return not over


def _advance(old, raw, envelope, scope, binding, now):
    fence = _receipt(raw)
    report = withdrawal.validate(envelope) if withdrawal.FIELD in envelope else None
    coverage = complete_scope.validate(envelope) if complete_scope.FIELD in envelope else None
    neighbor_report = neighbor_negative.validate(envelope) if neighbor_negative.FIELD in envelope else None
    positive = raw['status'] == 'observed' and envelope.get('positive_only') is True
    uptime = None
    if positive:
        projection.validate_archived(envelope)
        if raw['category'] == 'routes':
            uptime = [envelope['evidence']['uptime_before'], envelope['evidence']['uptime_after']]
    base = dict(device=raw['device'], category=raw['category'], scope=scope, binding=binding,
                receipt=fence, uptime=uptime, resources=[], boundary=None)
    if old:
        # Sequence must also increase within the same exact assignment.
        if old['binding']==binding and fence['seq']<=old['receipt']['seq']:
            return dict({k:v for k,v in old.items() if k not in {'complete_observation','neighbor_empty_observation','neighbor_anchor','route_traversal'}}, resources=[], boundary='late_or_conflicting_receipt')
        # A late receipt may introduce a previously unseen continuity boundary.
        # Refuse the whole scope until a strictly later receipt, never backfill.
        if fence['observed_at'] <= old['receipt']['observed_at']:
            return dict({k:v for k,v in old.items() if k not in {'complete_observation','neighbor_empty_observation','neighbor_anchor','route_traversal'}}, resources=[], boundary='late_or_conflicting_receipt')
        if old['binding'] != binding or old['scope'] != scope:
            base['boundary'] = 'assignment_or_membership_boundary'
            old = None
        elif uptime and old['uptime'] and any(a < b for a, b in zip(uptime, old['uptime'], strict=False)):
            base['boundary'] = 'uptime_discontinuity'
            old = None
        elif old['boundary'] in {'late_or_conflicting_receipt', 'retired_or_disabled', 'legacy_receipt'}:
            old = None
    # A single continuity fence covers paged, complete and withdrawal
    # observations, including known epochs carried across Unknown receipts.
    # Older checkpoints have either marker; neither grants new authority.
    epoch=projection.authenticated_epoch(envelope) if raw['category']=='routes' else None
    previous_epoch=None
    if old:
        previous_epoch=old.get('route_epoch')
        if previous_epoch is None and old.get('page_epoch'):
            previous_epoch=dict(old['page_epoch'],kind='page')
        if previous_epoch is None and old.get('withdrawal_anchor'):
            previous_epoch=dict(old['withdrawal_anchor'],kind='bracket',receipt=old['receipt'])
    reason=projection.epoch_boundary(previous_epoch,epoch)
    if reason:
        base['boundary']=reason
        old=None
    if epoch:
        base['route_epoch']=dict(epoch,receipt=fence)
    elif old and previous_epoch:
        base['route_epoch']=previous_epoch
    continuity=coverage or report
    fresh=0<=now-fence['observed_at']<=neighbor_negative.MAX_AGE
    if old and neighbor_report and fresh and old.get('neighbor_anchor') and (old['neighbor_anchor']['identity']!=neighbor_report['identity'] or old['neighbor_anchor']['uptime_after']>neighbor_report['uptime_before']):
        base['boundary']='authenticated_neighbor_epoch_discontinuity'
        old=None
    neighbor_events=neighbor_negative.reconcile(old,neighbor_report,fence) if fresh else {}
    if neighbor_report and fresh:
        base['neighbor_anchor']=dict(receipt=fence,identity=neighbor_report['identity'],uptime_after=neighbor_report['uptime_after'])
        if neighbor_report['empty_boundaries']:
            base['neighbor_empty_observation']=dict(receipt=fence,**neighbor_report)
    elif old and old.get('neighbor_anchor'):
        # Keep the last known bracket for epoch boundaries only. Reconciliation
        # requires its exact receipt to be the immediately prior positive one.
        base['neighbor_anchor']=old['neighbor_anchor']
    events=withdrawal.reconcile(old,report,fence) if 0<=now-fence["observed_at"]<=withdrawal.MAX_AGE else {}
    # Large complete views are never withdrawal anchors.
    if continuity and continuity['count']<=complete_scope.route.MAX_ROUTES and (positive or coverage):
        base['withdrawal_anchor']={k:continuity[k] for k in ('identity','uptime_after')}
    if coverage and 0<=now-fence['observed_at']<=withdrawal.MAX_AGE and (not old or fence['seq']>old['receipt']['seq']):
        base['complete_observation']=dict(receipt=fence,**coverage)
    if raw['status'] == 'observed' and not positive:
        return dict(base, boundary='legacy_receipt')
    if old and uptime is None:
        base['uptime'] = old['uptime']
    prior = {_key(raw['category'], r): r for r in old['resources']} if old else {}
    diagnostic = quality.archived_diagnostic(envelope, raw['category']) if raw['status'] == 'unknown' else {}
    reason = ('scoped_empty_neighbor_mib_observed' if base.get('neighbor_empty_observation') else
              'scoped_empty_observed' if base.get('complete_observation',{}).get('count')==0 else
              diagnostic.get('reason') or 'resource_not_observed')
    gaps = {}
    for table, index, why in quality.archived_resources(envelope, raw['category']).get('entries', []):
        gaps.setdefault((table, index), set()).add(why)
    # New validated row supersedes its exact identity; independent cells may
    # retain earlier positive provenance only under identical core signature.
    slots = {}
    for resource in envelope['evidence']['rows'] if positive else []:
        key = _key(raw['category'], resource)
        previous = prior.pop(key, None)
        row = dict(resource, observed_at=fence['observed_at'], observed_seq=fence['seq'],
                   observed_sha256=fence['sha256'], latest_reason=None)
        if 'metric_states' in resource:
            cells = projection._initial_metrics(resource, raw, fence, True, None, raw['observed_at'], 0)
            for cell in cells:
                cell['observed_sha256'] = fence['sha256'] if cell['value'] is not None else None
            if previous and 'metric_observations' in previous and projection._metric_signature(previous) == projection._metric_signature(resource):
                for cell, earlier in zip(cells, previous['metric_observations'], strict=False):
                    if cell['value'] is None and earlier['value'] is not None:
                        cell.update(value=earlier['value'], observed_at=earlier['observed_at'], observed_seq=earlier['observed_seq'],
                                    observed_sha256=earlier['observed_sha256'], state='retained_unknown')
            row['metric_observations'] = cells
        base['resources'].append(row)
        if raw['category'] == 'route_neighbors':
            slots[projection._resource_slot(raw['category'], row)] = row['mac']
    for row in prior.values():
        slot = projection._resource_slot(raw['category'], row)
        hints = gaps.get(slot, set())
        why = next(iter(hints)) if len(hints) == 1 else 'mixed_resource_coverage' if hints else reason
        if not hints and slot in slots and slots[slot] != row.get('mac'):
            why = 'mapping_changed'
        event=events.get(row.get('index'))
        if event:
            row['withdrawal_observation']=event
            why='explicit_not_in_service'
        if raw['category']=='route_neighbors':
            neighbor_event=neighbor_events.get((slot[1],row['mac']))
            if neighbor_event:
                row['neighbor_invalidation_observation']=neighbor_event
                why='explicit_invalidated_neighbor_mapping'
        row['latest_reason'] = why
        for cell in row.get('metric_observations', []):
            cell.update(latest_reason=why, unknown_reason=why, freshness_receipt=fence,
                        state='retained_unknown' if cell['value'] is not None else 'unavailable')
        base['resources'].append(row)
    _advance_traversal(base, old, envelope)
    return base


def record(conn, raw, disposition):
    """Called only after successful raw archive insertion, in owning transaction."""
    if raw['category'] not in CATEGORIES | components.CATEGORIES or not _write_ready(conn):
        return
    try:
        row, scopes = _load(conn, raw['site'])
    except (ValueError, TypeError, KeyError, RecursionError, OverflowError, AttributeError, IndexError):
        conn.execute(f"UPDATE {TABLE} SET state='invalid_checkpoint' WHERE site=?", (raw['site'],))
        return
    if row is not None and row['state'] != 'available':
        return
    is_component = raw['category'] in components.CATEGORIES
    active = components.enabled(conn,raw['category']) if is_component else enabled(conn)
    if not active and row is None:
        return
    now = _now(conn)
    scopes = _expire(scopes, now - RETENTION_SECONDS)
    try:
        envelope = json.loads(raw['body'])
        scope = {} if is_component else archived_scope(envelope)
    except (ValueError, TypeError, KeyError, IndexError, AttributeError, RecursionError):
        # Invalid/retired raw evidence must not stall the existing archive.
        if row is not None:
            conn.execute(f"UPDATE {TABLE} SET state='invalid_checkpoint' WHERE site=?", (raw['site'],))
        return
    key = _scope_key(raw['device'], raw['category'], scope)
    old = next((s for s in scopes if _scope_key(s['device'], s['category'], s['scope']) == key), None)
    prior_scope = old
    prior_version = copy.deepcopy(old) if old is not None and (old.get('versions') or os.environ.get(VERSION_FLAG) == '1') else None
    if old is not None and 'versions' in old:
        old = _without_versions(old)
    binding = (components.binding(conn, raw, now) if active and (components.disposition_ok(raw['category'],disposition) or disposition=='history') else None) if is_component else (_binding(conn, raw, scope, now) if active and disposition == 'history' else None)
    if binding is None:
        if old is None:
            return
        # A different old generation/job cannot poison an admitted current scope.
        if is_component and any(raw[k]!=old['binding'][k] for k in ('generation','instance','job_key')):
            return
        # Keep the high-water fence; older receipts cannot resurrect the view.
        newer = _receipt(raw) if raw['observed_at'] > old['receipt']['observed_at'] else old['receipt']
        new = dict({k:v for k,v in old.items() if k not in {'complete_observation','neighbor_empty_observation','neighbor_anchor','component_anchor','component_epoch','route_traversal'}}, resources=[], receipt=newer, boundary='retired_or_disabled')
        if is_component:
            new['high_seq'] = max(old.get('high_seq',old['receipt']['seq']),raw['seq'])
    else:
        if is_component:
            try:
                new = components.advance(old, raw, envelope[0], binding, now, live=components.disposition_ok(raw['category'],disposition))
            except (ValueError, TypeError, KeyError, IndexError, AttributeError, RecursionError, OverflowError):
                if row is not None:
                    conn.execute(f"UPDATE {TABLE} SET state='invalid_checkpoint' WHERE site=?", (raw['site'],))
                return
        else:
            new = _advance(old, raw, envelope[0], scope, binding, now)
    if is_component and raw['category']=='identity':
        from . import site04_permanent_ledger as ledger
        # Mark whether the exact new complete UUID-bearing observation will
        # be considered by the owning ledger transaction. An append refusal
        # rolls back this marker and the checkpoint together.
        if ledger.uuid_capture_ready(raw,new,envelope[0]) and ledger.enabled(conn):
            new['uuid_capture_considered'] = True
        else:
            new.pop('uuid_capture_considered',None)
    if prior_version is not None:
        _retain_versions(prior_version, new)
    if prior_scope is not None:
        scopes.remove(prior_scope)
    scopes.append(new)
    if _save(conn, raw['site'], scopes, max(raw['observed_at'], row['updated_at'] if row else 0), row):
        from . import site04_permanent_ledger
        site04_permanent_ledger.checkpoint(conn, raw, new, old, envelope[0], now)


def confirm_route_windows(conn, site, collector, jobs, refs, ack):
    """Confirm only exact, still-retained positive windows under current admission.

    Read under the existing credential/write fence. No route completeness,
    forwarding, deletion or cross-window device consistency authority.
    """
    from .site_route_evidence import next_resume_cursor
    from .site_snmp import validate_result
    from .site_snmp_controller import MAX_SNAPSHOT
    if not enabled(conn) or not _write_ready(conn):
        return []
    try:
        stored, scopes = _load(conn, site)
        if stored is None or stored['state'] != 'available':
            return []
        now = _now(conn)
        scopes = _expire(scopes, now - RETENTION_SECONDS)
        roster = site_roster.as_of(conn,site,now)
        confirmed = []
        for ref in refs:
            job = jobs.get(ref['key'])
            if ref['seq'] > ack or not job or job.get('route_resume_pages') is not True:
                continue
            raw = conn.execute("SELECT site,generation,instance,device,category,job_key,observed_at,seq,status,disposition,"
                               "CASE WHEN LENGTH(body)<=? THEN body ELSE NULL END AS body "
                               "FROM site_snmp_history WHERE site=? AND generation=? AND seq=?",
                               (MAX_SNAPSHOT,site,collector['generation'],ref['seq'])).fetchone()
            if (not raw or raw['instance'] != collector['instance'] or raw['job_key'] != ref['key']
                    or raw['device'] != job['device'] or raw['category'] != 'routes'
                    or raw['status'] != 'observed' or raw['disposition'] != 'history'
                    or not now-RETENTION_SECONDS <= raw['observed_at'] <= now
                    or raw['body'] is None or _digest(raw['body']) != ref['sha256']):
                continue
            envelope = json.loads(raw['body'])
            validate_result(job,envelope)
            if next_resume_cursor(envelope) is None:
                continue
            scope = archived_scope(envelope)
            binding = _binding(conn,raw,scope,now,roster)
            receipt = _receipt(raw)
            current = next((s for s in scopes if s['device']==raw['device'] and s['category']=='routes'
                            and s['scope']==scope and s['binding']==binding and s['receipt']==receipt),None)
            if not binding or current is None or current.get('boundary'):
                continue
            # The durable budget may refuse a window even after raw archival.
            # Verify every positive resource was retained with exact provenance.
            retained = {r['index']:r for r in current['resources']}
            if len(retained) != len(current['resources']):
                continue
            if all(r['index'] in retained and retained[r['index']]['observed_seq']==receipt['seq']
                   and retained[r['index']]['observed_sha256']==receipt['sha256']
                   and retained[r['index']]['observed_at']==receipt['observed_at']
                   and retained[r['index']]['latest_reason'] is None
                   and all(retained[r['index']].get(k)==v for k,v in r.items())
                   for r in envelope[0]['evidence']['rows']):
                confirmed.append(ref)
        return confirmed
    except (ValueError, TypeError, KeyError, IndexError, AttributeError, RecursionError, OverflowError):
        return []


def prune(conn, now):
    """Existing history maintenance transaction; bounded disposable evidence only."""
    if not _write_ready(conn):
        return
    # Shared database time, never a secondary controller's local clock.
    cutoff = (_now(conn) if _postgres(conn) else now) - RETENTION_SECONDS
    conn.execute(f'DELETE FROM {TABLE} WHERE updated_at<?', (cutoff,))
    # At most MAX_SITES bounded checkpoints. Do not refresh their clocks.
    for item in conn.execute(f'SELECT site FROM {TABLE} LIMIT ?', (MAX_SITES,)).fetchall():
        try:
            row, scopes = _load(conn, item['site'])
            before = _dump(scopes)
            scopes = _expire(scopes, cutoff)
            if _dump(scopes) != before:
                body = _dump(scopes)
                conn.execute(f'UPDATE {TABLE} SET body=?,digest=? WHERE site=?', (body, _digest(body), item['site']))
        except (ValueError, TypeError, KeyError, RecursionError, OverflowError, AttributeError, IndexError):
            conn.execute(f"UPDATE {TABLE} SET state='invalid_checkpoint' WHERE site=?", (item['site'],))


def parse_page(cursor):
    """Strict bounded continuation, not an authorization credential."""
    if cursor is None:
        return 0, None
    if not isinstance(cursor, str) or not re.fullmatch(r'(?:0|[1-9][0-9]{0,3}):[0-9a-f]{64}', cursor):
        raise ValueError('Invalid inventory page cursor')
    offset, pin = cursor.split(':')
    offset = int(offset)
    if offset >= MAX_RESOURCES or offset % MAX_DISPLAY:
        raise ValueError('Invalid inventory page offset')
    return offset, pin


@atomic_read
def view(manager, site, device='', *, component_view=False, as_of=None, cursor=None, traversal_only=False):
    """Latest or explicitly captured bounded prior checkpoint, never replay.

    No route/path consumers. Every value is labelled historical/Unknown even
    if its timestamp is recent. Current roster/pair fence only restricts display.
    """
    if type(traversal_only) is not bool or traversal_only and component_view:
        raise ValueError('Invalid route traversal filter')
    offset, pin = parse_page(cursor)
    conn = manager.db.conn
    result = dict(state='not_captured', scopes=[], count=0, truncated=False,
                  page_offset=offset, displayed_count=0, next_cursor=None, previous_cursor=None)
    if traversal_only:
        result.update(traversal_only=True, withheld_traversal_scopes=0)
    if as_of is not None:
        from .site04_inventory_reconstruction import cutoff_time, receipt_times_valid
        as_of = cutoff_time(as_of, time.time())
        result.update(as_of=as_of, withheld_scopes=0, versioned_scopes=0,
                      authority='bounded_captured_checkpoints_not_replay' if os.environ.get(VERSION_FLAG) == '1' else 'latest_retained_checkpoint_only_not_replay')
    from .site_snmp_controller import feature_enabled, is_authority, HISTORY_TOPOLOGY_MAX_AGE
    active = any(components.enabled(conn,c) for c in components.CATEGORIES) if component_view else enabled(conn)
    if not active or not all(feature_enabled(manager, f) for f in ('site_collectors', 'site_snmp')):
        return dict(result, state='disabled_or_unsupported')
    if _postgres(conn):
        from .site_contract import compatible
        if not compatible(manager) or not is_authority(manager):
            return dict(result, state='outside_controller_authority')
    if not _present(conn):
        return result
    now = _now(conn)
    try:
        row, scopes = _load(conn, site)
        if row is None:
            totals = conn.execute(f'SELECT COUNT(*) AS n,COALESCE(SUM(LENGTH(body)),0) AS size FROM {TABLE}').fetchone()
            if totals['n'] >= MAX_SITES or totals['size'] + 2 > MAX_TOTAL_BYTES:
                return dict(result, state='capacity_exceeded')
            return result
        if row['updated_at'] < now - RETENTION_SECONDS:
            return dict(result, state='retention_expired')
        if row['state'] != 'available':
            return dict(result, state=row['state'])
        collector = conn.execute('SELECT generation,instance,enabled,token_hash FROM site_collectors WHERE site=?', (site,)).fetchone()
        if not collector or not collector['enabled'] or not pair_current(manager.paths.home, collector['token_hash']):
            return dict(result, state='outside_pairing')
        scopes = _expire(scopes, now - RETENTION_SECONDS)
        admitted = []
        roster = site_roster.as_of(conn, site, now)
        clock_ahead = False
        if as_of is not None:
            if as_of > now:
                return dict(result, state='outside_database_clock')
            historical_roster = site_roster.as_of(conn, site, as_of)
        for s in scopes:
            if (s['category'] in components.CATEGORIES) != component_view:
                continue
            b = s['binding']
            raw = dict(site=site, device=s['device'], category=s['category'], generation=b['generation'], instance=b['instance'], job_key=b['job_key'], observed_at=s['receipt']['observed_at'])
            if device and s['device'] != device:
                continue
            if s['receipt']['observed_at'] > now:
                clock_ahead = True
                continue
            if (b['generation'] != collector['generation'] or b['instance'] != collector['instance']
                    or (components.binding(conn,raw,now,roster) if component_view else _binding(conn, raw, s['scope'], now, roster)) != b):
                continue
            if component_view:
                from .site_snmp_controller import credential_jobs, ownership
                owner = ownership(manager,s['device'])
                dev = manager.inv.get(s['device'])
                if not components.enabled(conn,s['category']) or not owner or not dev or owner['site'] != site or not any(j['key']==b['job_key'] and j.get(components.flag(s['category'])) is True for j in credential_jobs(manager,dev,owner)):
                    continue
            retained_version = False
            if as_of is not None and s['receipt']['observed_at'] > as_of:
                prior = _prior_at(s, as_of)
                if prior is not None:
                    s = prior
                    raw = dict(raw, observed_at=s['receipt']['observed_at'])
                    retained_version = True
            s = _without_versions(s)
            if as_of is not None:
                # A checkpoint can be mutated by a later/conflicting arrival
                # even when its receipt timestamp stays unchanged. Do not
                # pretend to rewind those boundaries or newer scopes.
                if (s['receipt']['observed_at'] > as_of or s.get('boundary')
                        or s.get('high_seq',s['receipt']['seq']) != s['receipt']['seq']
                        or not receipt_times_valid(s,s['receipt']['observed_at'])
                        or (components.binding(conn,raw,as_of,historical_roster) if component_view else _binding(conn,raw,s['scope'],as_of,historical_roster)) != b):
                    result['withheld_scopes'] += 1
                    continue
            if retained_version:
                s['checkpoint_version'] = 'captured_prior'
                result['versioned_scopes'] += 1
            traversal = _traversal_view(s)
            if traversal is not None:
                s['traversal_evidence'] = traversal
            if traversal_only:
                # Only the exact linked historical positives, never the older
                # union of rows retained from unrelated collection cycles.
                if s['category'] != 'routes':
                    continue
                if traversal is None or traversal['state'] not in {
                        'root_prefix_reported','root_to_tail_count_matches','root_to_tail_count_differs'}:
                    result['withheld_traversal_scopes'] += 1
                    continue
                refs = {(w['receipt']['seq'],w['receipt']['sha256'],w['receipt']['observed_at'])
                        for w in s['route_traversal']['windows']}
                s['resources'] = sorted((r for r in s['resources']
                                         if (r['observed_seq'],r['observed_sha256'],r['observed_at']) in refs),
                                        key=lambda r:_route_index_order(r['index']))
            admitted.append(s)
        # Pin the *admitted, retention-filtered* view, not just the stored
        # checkpoint. A changed roster, pairing, cutoff, retention boundary,
        # or component assignment must not silently join different pages.
        # Hash is a consistency marker only, never a secret or access token.
        page_pin = _digest(_dump([site, device, component_view, traversal_only, as_of,
                                  row['digest'], admitted]))
        total = sum(len(s['resources']) for s in admitted)
        if pin is not None and (pin != page_pin or offset >= total):
            return dict(result, state='inventory_page_changed')
        result['count'] = total
        skipped = offset
        remaining = MAX_DISPLAY
        for s in admitted:
            count = len(s['resources'])
            start = min(skipped, count)
            skipped -= start
            displayed = s['resources'][start:start + remaining]
            for resource in displayed:
                resource['resource_state'] = 'retained_unknown'
                resource['age_seconds'] = (now if as_of is None else as_of)-resource['observed_at']
                resource['unknown_reason'] = ('stale' if resource['age_seconds'] > HISTORY_TOPOLOGY_MAX_AGE else
                                              resource['latest_reason'] or 'historical_evidence_only')
                for cell in resource.get('metric_observations', []):
                    cell['state'] = 'retained_unknown' if cell['value'] is not None else 'unavailable'
                    if cell['observed_at'] is not None:
                        cell['age_seconds'] = (now if as_of is None else as_of)-cell['observed_at']
                        cell['unknown_reason'] = ('stale' if cell['age_seconds'] > HISTORY_TOPOLOGY_MAX_AGE else
                                                  cell['latest_reason'] or 'historical_evidence_only')
            projected=dict({k:v for k,v in s.items() if k not in {'component_anchor','route_traversal'}}, resources=displayed, resource_count=count)
            if s.get('component_anchor'):
                projected['component_observation']={k:v for k,v in s['component_anchor'].items() if k!='envelope'}
            result['scopes'].append(projected)
            remaining -= len(displayed)
        result['displayed_count'] = MAX_DISPLAY - remaining
        result['truncated'] = result['count'] > MAX_DISPLAY
        if offset + result['displayed_count'] < total:
            result['next_cursor'] = f'{offset + result["displayed_count"]}:{page_pin}'
        if offset:
            result['previous_cursor'] = f'{offset - MAX_DISPLAY}:{page_pin}'
        result['clock_ahead_scope_hidden'] = clock_ahead
        result['state'] = 'retained_evidence_only' if result['scopes'] else 'clock_ahead' if clock_ahead else 'no_admitted_checkpoint'
        if traversal_only and result['state']=='no_admitted_checkpoint':
            result['state']='no_retained_traversal'
        if as_of is not None and result['withheld_scopes'] and not result['scopes']:
            result['state']='checkpoint_not_reconstructable_at_cutoff'
        return result
    except (ValueError, TypeError, KeyError, RecursionError, AttributeError, OverflowError, IndexError):
        return dict(result, state='invalid_checkpoint', scopes=[], count=0, truncated=False,
                    **({'versioned_scopes': 0} if as_of is not None else {}), displayed_count=0, next_cursor=None, previous_cursor=None)
