"""Opt-in non-expiring historical receipt retention (SQLite and guarded PostgreSQL development).

No new observation, removal, identity or resurrection authority. The existing
controller is the sole producer; the transaction must own the archived receipt.
No automatic eviction: capacity refusal rolls back the event-bearing operation.
"""
import hashlib
import json
import math
import os
import re
from .topology_snapshot import atomic_read

FLAG = 'NETCONFIG_SITE04_PERMANENT_RESOURCE_LEDGER'
TABLE = 'site04_permanent_resource_ledger'
MAX_BATCH_BYTES = 1024 * 1024
MAX_TOTAL_BYTES = 64 * 1024 * 1024
MAX_BATCHES = 100000
MAX_DISPLAY = 20
MAX_DISPLAY_BYTES = 2 * 1024 * 1024
MAX_INTERVENING_RECEIPTS = 32


def enabled(conn):
    if os.environ.get(FLAG) != '1':
        return False
    if getattr(conn,'dialect','sqlite')=='postgres':
        from .site_contract import fence_ready
        return fence_ready(conn)
    return getattr(conn,'dialect','sqlite')=='sqlite'


def _dump(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False)


def _digest(value):
    return hashlib.sha256(value.encode('utf-8')).hexdigest()


def _present(conn):
    from .site_snmp_controller import table_present
    return table_present(conn, TABLE)


def _schema(if_missing=False):
    return f'''CREATE TABLE {"IF NOT EXISTS " if if_missing else ""}{TABLE} (
        site TEXT NOT NULL, generation TEXT NOT NULL, seq BIGINT NOT NULL,
        device TEXT NOT NULL, observed_at DOUBLE PRECISION NOT NULL,
        body TEXT NOT NULL, digest TEXT NOT NULL, PRIMARY KEY(site,generation,seq))'''


def create_guarded_postgres_schema(conn):
    if getattr(conn,'dialect','sqlite')!='postgres' or not conn._transaction_depth:
        raise RuntimeError('Permanent ledger schema requires owning PostgreSQL guard transaction')
    conn.execute(_schema())  # Never adopt an unguarded preexisting table.


def _append(conn, raw, events):
    if not events or not enabled(conn):
        return
    if not conn._transaction_depth:
        raise RuntimeError('Permanent ledger requires owning archive transaction')
    # No independent writer, commit, or maintenance deletion path.
    if getattr(conn,'dialect','sqlite')=='postgres':
        from .site_snmp_controller import pg_fence
        from .site_contract import fence_ready
        pg_fence(conn)
        if not fence_ready(conn) or not _present(conn):
            raise RuntimeError('Permanent ledger lacks exact V10 guard')
        if conn.execute('SHOW transaction_isolation').fetchone()['transaction_isolation']!='read committed':
            raise RuntimeError('Permanent ledger requires PostgreSQL read committed isolation')
    else:
        conn.execute(_schema(True))
    record = {k: raw[k] for k in ('site','generation','instance','device','category','job_key','observed_at','seq','status')}
    record.update(version=1, sha256=_digest(raw['body']), events=events,
                  managed_identity=_captured_managed_identity(conn, raw, events))
    body = _dump(record)
    totals = conn.execute(f'SELECT COUNT(*) AS n,COALESCE(SUM(LENGTH(body)),0) AS size FROM {TABLE}').fetchone()
    if len(body) > MAX_BATCH_BYTES or totals['n'] >= MAX_BATCHES or totals['size'] + len(body) > MAX_TOTAL_BYTES:
        raise RuntimeError('Permanent resource ledger capacity exceeded; event transaction rolled back')
    # No upsert: a conflicting receipt must fail, not rewrite history.
    conn.execute(f'INSERT INTO {TABLE}(site,generation,seq,device,observed_at,body,digest) VALUES(?,?,?,?,?,?,?)',
                 (raw['site'],raw['generation'],raw['seq'],raw['device'],raw['observed_at'],body,_digest(body)))


def _mapping_binding(conn, raw):
    from .site_roster import job_membership
    member = job_membership(conn, raw['site'], raw['generation'], raw['device'])
    if not member or raw['observed_at'] < member['member_since']:
        return None
    return dict(managed_id=member['managed_id'], member_since=member['member_since'])


def _valid_managed_identity(identity, observed_at):
    return (isinstance(identity,dict) and set(identity)=={'managed_id','member_since'}
            and isinstance(identity['managed_id'],str) and re.fullmatch('[0-9a-f]{32}',identity['managed_id'])
            and type(identity['member_since']) in (int,float) and math.isfinite(identity['member_since'])
            and 0 <= identity['member_since'] <= observed_at)


def _event_identity_matches(events, identity):
    for event in events:
        for field in ('binding','mapping_binding'):
            if field in event:
                b = event[field]
                if not isinstance(b,dict) or any(b.get(k)!=v for k,v in identity.items()):
                    return False
    return True


def _captured_managed_identity(conn, raw, events):
    """Capture the existing administrative identity, never infer a physical UID.

    The observation-time roster and current membership must agree. Missing or
    conflicting evidence cannot attach an event to a later device of the same
    name. The record remains historical evidence even without this annotation.
    """
    from .site_roster import as_of
    try:
        identity = _mapping_binding(conn,raw)
        if not _valid_managed_identity(identity,raw['observed_at']):
            return None
        roster = as_of(conn,raw['site'],raw['observed_at'])
        if (roster['state']!='administrative_checkpoint' or not roster['enabled']
                or roster['generation']!=raw['generation']):
            return None
        member = next((m for m in roster['members'] if m['name']==raw['device'] and m['enabled']),None)
        if (member is None or any(member.get(k)!=v for k,v in identity.items())
                or not _event_identity_matches(events,identity)):
            return None
        return identity
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError, RecursionError):
        return None


def _same_mapping_stream(raw, previous):
    return (previous is not None and previous['projected']==1
            and all(previous[k]==raw[k] for k in ('site','generation','instance','device','category','job_key'))
            and previous['seq']<raw['seq'] and previous['observed_at']<raw['observed_at'])


def _intervening_receipts(conn, raw, previous):
    """Prove the bounded, entirely retained sequence interval is disjoint.

    A chunk, ping, missing or unprojected receipt is not implicitly unrelated.
    Never bridge incomplete history or a same-device/category observation even
    if that observation had a different assignment key. No live-state authority.
    """
    n=raw['seq']-previous['seq']-1
    if n==0:
        return []
    if not 0<n<=MAX_INTERVENING_RECEIPTS:
        return None
    args=(raw['site'],raw['generation'],previous['seq'],raw['seq'])
    if conn.execute('SELECT 1 FROM site_snmp_pending WHERE site=? AND generation=? AND seq>? AND seq<? LIMIT 1',args).fetchone():
        return None
    rows=conn.execute("""SELECT seq,instance,device,category,job_key,observed_at,status,disposition,
                         CASE WHEN LENGTH(body)<=? THEN body ELSE NULL END AS body
                         FROM site_snmp_history WHERE site=? AND generation=? AND seq>? AND seq<?
                         ORDER BY seq LIMIT ?""",(MAX_BATCH_BYTES,*args,MAX_INTERVENING_RECEIPTS+1)).fetchall()
    if len(rows)!=n:
        return None
    if conn.execute("""SELECT 1 FROM site_snmp_history WHERE site=? AND generation=? AND instance=?
                       AND device=? AND category=? AND observed_at>=? AND observed_at<=?
                       AND seq NOT IN (?,?) LIMIT 1""",(raw['site'],raw['generation'],raw['instance'],raw['device'],raw['category'],previous['observed_at'],raw['observed_at'],previous['seq'],raw['seq'])).fetchone():
        return None
    proof=[]; last=previous['observed_at']
    for seq,row in enumerate(rows,previous['seq']+1):
        if (row['seq']!=seq or row['instance']!=raw['instance'] or row['body'] is None
                or row['status']!='observed' or row['disposition'] not in ('live','history')
                or (row['device'],row['category'])==(raw['device'],raw['category'])
                or not last<row['observed_at']<raw['observed_at']):
            return None
        proof.append(dict(seq=seq,device=row['device'],category=row['category'],job_key=row['job_key'],
                          observed_at=row['observed_at'],sha256=_digest(row['body'])))
        last=row['observed_at']
    return proof


def _mapping_return(conn, raw, previous, binding):
    """Exact immediately preceding applied gap, not a search of old tombstones.

    Adjacent global sequences remain valid. A nonadjacent interval is accepted
    only with every intervening completed receipt retained and disjoint.
    Historical evidence only.
    """
    from . import site04_tombstones as existing, site04_disappearance as d
    from .site04_durable_inventory import _now
    if not binding or not _same_mapping_stream(raw,previous):
        return []
    if raw['status']!='observed' or not 0<=_now(conn)-raw['observed_at']<=120 or not 0<raw['observed_at']-previous['observed_at']<=120:
        return []
    if not _present(conn):
        return []
    intervening=_intervening_receipts(conn,raw,previous)
    if intervening is None:
        return []
    # This extension is needed only when the original raw gap was evicted.
    if conn.execute('SELECT 1 FROM site_snmp_history WHERE site=? AND generation=? AND seq=?',
                    (raw['site'],raw['generation'],previous['seq'])).fetchone():
        return []
    row=conn.execute(f'SELECT device,observed_at,digest,CASE WHEN LENGTH(body)<=? THEN body ELSE NULL END AS body FROM {TABLE} WHERE site=? AND generation=? AND seq=?',
                     (MAX_BATCH_BYTES,raw['site'],raw['generation'],previous['seq'])).fetchone()
    if not row or row['body'] is None or _digest(row['body'])!=row['digest']:
        return []
    try:
        gap=json.loads(row['body']); result=json.loads(raw['body'])[0]
        if (gap['version']!=1 or any(gap[k]!=previous[k] for k in ('site','generation','instance','device','category','job_key','observed_at','seq','status'))
                or row['device']!=previous['device'] or row['observed_at']!=previous['observed_at'] or gap['sha256']!=_digest(previous['body'])
                or result.get('positive_only') is not True or d.FIELD not in result):
            return []
        cat=raw['category']; proof=d.validate_report(cat,result)
        current={existing.key(cat,r):existing.mapping(cat,r) for r in result['evidence']}
        events=[]
        for event in gap['events']:
            if event.get('authority')!='existing_applied_mapping_ledger' or event.get('mapping_binding')!=binding:
                continue
            e=event['evidence']; anchor=event.get('positive_receipt')
            if e['event']!='removed' or not anchor or event['identity']!=proof['identity'] or event['uptime_after']>proof['uptime_before']:
                continue
            if anchor['seq']!=e['prior_seq'] or anchor['observed_at']!=e['prior_observed_at'] or not anchor['seq']<gap['seq'] or not anchor['observed_at']<gap['observed_at']:
                continue
            digest=anchor['sha256']
            if not isinstance(digest,str) or len(digest)!=64 or any(c not in '0123456789abcdef' for c in digest):
                continue
            if not existing.read(_dump(dict(version=1,identity=event['identity'],uptime_after=event['uptime_after'],events=[e])),cat,disposition='scoped_disappearance',seq=gap['seq'],observed_at=gap['observed_at']):
                continue
            if current.get(existing.key(cat,e['mapping']))!=e['mapping']:
                continue
            events.append(dict(authority='historical_applied_mapping_return_after_eviction',mapping_binding=binding,
                               resource=e['mapping'],evidence=dict(prior=anchor,gap={k:gap[k] for k in ('seq','observed_at','sha256')},
                               receipt=dict(seq=raw['seq'],observed_at=raw['observed_at'],sha256=_digest(raw['body'])),gap_evidence=e)))
            if intervening:
                events[-1]['evidence']['intervening']=intervening
        return events
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError,RecursionError):
        return []


def applied(conn, raw, disposition, encoded, *, previous=None):
    if not enabled(conn):
        return
    from . import site04_tombstones as existing, site04_disappearance as d
    if raw['category'] not in d.CATEGORIES or disposition not in {'live','scoped_disappearance'}:
        if encoded:
            raise RuntimeError('Invalid applied lifecycle disposition')
        return
    data = existing.read(encoded, raw['category'], disposition=disposition, seq=raw['seq'], observed_at=raw['observed_at']) if encoded else None
    if encoded and data is None:
        raise RuntimeError('Invalid applied lifecycle receipt')
    binding = _mapping_binding(conn,raw) if previous is not None else None
    events=[]
    for e in data['events'] if data else []:
        event=dict(authority='existing_applied_mapping_ledger', identity=data['identity'],uptime_after=data['uptime_after'], evidence=e)
        if (e['event']=='removed' and binding and _same_mapping_stream(raw,previous) and previous['status']=='observed'
                and previous['observed_at']>=binding['member_since'] and previous['seq']==e['prior_seq'] and previous['observed_at']==e['prior_observed_at']):
            event.update(mapping_binding=binding,positive_receipt=dict(seq=previous['seq'],observed_at=previous['observed_at'],sha256=_digest(previous['body'])))
        events.append(event)
    events.extend(_mapping_return(conn,raw,previous,binding))
    _append(conn, raw, events)


# Ordinary re-observation, Unknown and retention expiry are not tombstones.
# A complete-view gap is explicitly historical; it is never a removal.
COMPONENT_STATES = frozenset({'reobserved_reindexed','remote_seen_other_port','remote_identity_changed',
    'not_reobserved_in_complete_view','reported_identity_reindexed','reported_identity_changed_at_slot',
    'reported_identity_location_changed_or_unknown'})


def _reappearances(old, scope, envelope, now):
    """Only the immediately previous accepted scoped gap can be linked.

    This is not a lookup of arbitrary permanent history. An intervening Unknown,
    changed assignment, epoch, mode or stale observation breaks the chain.
    """
    from . import site04_durable_inventory as inv
    from . import site04_adjacency as adjacency, site04_entity as entity, site04_route_withdrawal as withdrawal, site04_neighbor_negative as neighbor
    if not old or old['binding']!=scope['binding'] or old['scope']!=scope['scope'] or old.get('boundary') or scope.get('boundary'):
        return []
    receipt, gap = scope['receipt'], old['receipt']
    cat=scope['category']
    if not gap['seq']<receipt['seq'] or not 0<=now-receipt['observed_at']<=120:
        return []
    if not 0<receipt['observed_at']-gap['observed_at']<=(adjacency.MAX_AGE if cat in {'lldp','cdp','identity'} else 120):
        return []
    if cat=='identity':
        if entity.FIELD not in envelope or not old.get('component_anchor') or old['component_anchor']['receipt']!=gap or not scope.get('component_anchor'):
            return []
        prior_envelope=old['component_anchor']['envelope']
        proof,_=entity.validate(envelope)
        prior_proof,_=entity.validate(prior_envelope)
        if proof['identity']!=prior_proof['identity'] or prior_proof['uptime_after']>proof['uptime_before']:
            return []
        compared={e['prior_index']:e for e in entity.compare(prior_envelope,envelope)}
        def key(row):
            return row['resource_key']
    elif cat in {'lldp','cdp'}:
        if adjacency.FIELD not in envelope or not old.get('component_anchor') or old['component_anchor']['receipt']!=gap or not scope.get('component_anchor'):
            return []
        proof=adjacency.validate(envelope)
        prior_proof=adjacency.validate(old['component_anchor']['envelope'])
        if proof['identity']!=prior_proof['identity'] or prior_proof['uptime_after']>proof['uptime_before']:
            return []
        if cat=='cdp' and proof['local'][0]!=1:
            return []
        def key(row):
            return row['resource_key']
    else:
        mod=withdrawal if cat=='routes' else neighbor
        if mod.FIELD not in envelope or receipt['status']!='observed' or envelope.get('positive_only') is not True:
            return []
        proof=mod.validate(envelope)
        def key(row):
            return inv._key(cat,row)
    prior={key(row):row for row in old['resources']}
    events=[]
    for row in scope['resources']:
        if row['observed_seq']!=receipt['seq'] or row['observed_sha256']!=receipt['sha256']:
            continue
        earlier=prior.get(key(row))
        if earlier is None:
            continue
        if cat=='identity':
            event=earlier.get('lifecycle_observation')
            if not event or event['receipt']!=gap or event['event']['state']!='reported_identity_changed_at_slot' or row['identity_state']!='reported_identity_candidate':
                continue
            reverse=compared.get(event['event']['current_index'])
            if not reverse or reverse['state']!='reported_identity_changed_at_slot' or reverse['current_index']!=row['index']:
                continue
            anchor=event['prior']
        elif cat in {'lldp','cdp'}:
            event=earlier.get('lifecycle_observation')
            if not event or event['receipt']!=gap or event['event']['state']!='not_reobserved_in_complete_view' or earlier['mode']!=row['mode']:
                continue
            if row['mode'] not in ((2,3) if cat=='lldp' else (1,)):
                continue
            anchor=event['prior']
        else:
            event=earlier.get('withdrawal_observation' if cat=='routes' else 'neighbor_invalidation_observation')
            if not event or event['receipt']!=gap or event['identity']!=proof['identity'] or event['uptime_after']>proof['uptime_before']:
                continue
            if cat=='routes' and any(earlier[k]!=row[k] for k in withdrawal.CORE):
                continue
            anchor=dict(seq=event['prior_seq'],observed_at=event['prior_observed_at'],sha256=event['prior_sha256'])
        if (anchor['seq']!=earlier['observed_seq'] or anchor['observed_at']!=earlier['observed_at'] or anchor['sha256']!=earlier['observed_sha256']
                or not anchor['seq']<gap['seq'] or not anchor['observed_at']<gap['observed_at']):
            continue
        events.append(dict(authority='historical_reported_identity_return_after_slot_change' if cat=='identity' else 'historical_reobservation_after_qualified_gap',resource=key(row),binding=scope['binding'],scope=scope['scope'],
                           evidence=dict(prior=anchor,gap=gap,receipt=receipt,gap_evidence=event)))
    return events


UUID_AUTHORITY = 'reported_entity_uuid_observation'


def _valid_reported_uuid(value):
    return (isinstance(value,str) and re.fullmatch('[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}',value) is not None
            and value != '00000000-0000-0000-0000-000000000000')


def uuid_capture_ready(raw, scope, envelope):
    from . import site04_entity as entity
    from .site04_durable_inventory import _receipt
    # Positive observation capture is allowed across a new assignment or
    # engine epoch, but never asserts continuity across that boundary.
    return (raw['category']=='identity' and envelope is not None
            and entity.UUID_FIELD in envelope.get(entity.FIELD,{})
            and scope.get('boundary') in (None,'assignment_or_membership_boundary','authenticated_epoch_discontinuity')
            and scope.get('receipt')==_receipt(raw)
            and scope.get('component_anchor',{}).get('receipt')==scope['receipt']
            and scope['receipt']['status']=='observed')


def _uuid_observations(raw, scope, old, envelope):
    """Retain first/changed qualified positive UUID reports in the existing ledger.

    Never promote UUIDs to removal, physical identity, topology or matching
    authority. Avoid capturing every unchanged poll. Resume capture after a
    gap, changed binding/engine or disabled capture, not by inferring history.
    """
    from . import site04_entity as entity
    if not scope.get('uuid_capture_considered') or not uuid_capture_ready(raw,scope,envelope):
        return []
    proof, rows = entity.validate(envelope)
    uuids = entity.reported_uuids(proof,rows)
    fence = scope['receipt']; prior = set()
    if (old and old.get('uuid_capture_considered') and scope.get('boundary') is None
            and old.get('binding')==scope['binding'] and old.get('component_anchor',{}).get('receipt')==old['receipt']
            and old.get('component_epoch',{}).get('identity')==proof['identity']):
        prior = {(r['reported_uuid'],r['index'],r['component']['class']) for r in old['resources']
                 if r.get('reported_uuid_state')=='reported_unique_in_view' and r.get('reported_uuid')
                 and r['observed_seq']==old['receipt']['seq'] and r['observed_sha256']==old['receipt']['sha256']}
    events=[]
    for row in scope['resources']:
        if (row.get('reported_uuid_state')!='reported_unique_in_view' or row['observed_seq']!=fence['seq']
                or row['observed_sha256']!=fence['sha256']):
            continue
        idx=row['index']; value=row['reported_uuid']; klass=row['component']['class']
        if uuids.get(idx,{}).get('reported_uuid')!=value or rows[idx]['class']!=klass:
            raise RuntimeError('UUID observation differs from owning receipt')
        if (value,idx,klass) in prior:
            continue
        events.append(dict(authority=UUID_AUTHORITY,resource=row['resource_key'],binding=scope['binding'],scope=scope['scope'],
                           evidence=dict(reported_uuid=value,index=idx,component_class=klass,identity=proof['identity'],receipt=fence)))
    return events


def _valid_uuid_event(record, event):
    if not isinstance(event,dict):
        return False
    if event.get('authority') != UUID_AUTHORITY:
        return True
    try:
        evidence=event['evidence']; receipt=evidence['receipt']; binding=event['binding']; identity=evidence['identity']
        return (record['category']=='identity' and record['status']=='observed' and event['scope']=={}
                and isinstance(event['resource'],str) and re.fullmatch('[0-9a-f]{64}',event['resource']) is not None
                and set(evidence)=={'reported_uuid','index','component_class','identity','receipt'}
                and _valid_reported_uuid(evidence['reported_uuid'])
                and isinstance(evidence['index'],str) and re.fullmatch('[1-9][0-9]{0,9}',evidence['index']) is not None
                and int(evidence['index'])<2**31 and type(evidence['component_class']) is int and 1<=evidence['component_class']<=14
                and isinstance(identity,dict) and set(identity)=={'engine','boots'}
                and isinstance(identity['engine'],str) and re.fullmatch('[0-9a-f]{64}',identity['engine']) is not None
                and type(identity['boots']) is int and 1<=identity['boots']<2147483647
                and set(receipt)=={'seq','observed_at','status','sha256'}
                and all(receipt[k]==record[k] for k in receipt)
                and all(binding[k]==record[k] for k in ('generation','instance','job_key'))
                and _valid_managed_identity({k:binding[k] for k in ('managed_id','member_since')},record['observed_at'])
                and type(binding['admission_since']) in (int,float) and 0<=binding['admission_since']<=record['observed_at'])
    except (ValueError,TypeError,KeyError,AttributeError,OverflowError):
        return False


def checkpoint(conn, raw, scope, old=None, envelope=None, now=None):
    if not enabled(conn):
        return
    from .site04_durable_inventory import _receipt
    fence = _receipt(raw)
    if scope['receipt'] != fence:
        return
    events = _uuid_observations(raw,scope,old,envelope)
    if scope.get('boundary') is not None:
        _append(conn,raw,events)
        return
    category = raw['category']
    for row in scope['resources']:
        if category == 'routes':
            field, key = 'withdrawal_observation', row['index']
        elif category == 'route_neighbors':
            field, key = 'neighbor_invalidation_observation', {k:row[k] for k in ('address_family','ip','ifindex','mac','source')}
        else:
            field, key = 'lifecycle_observation', row['resource_key']
        event = row.get(field)
        if not event or event['receipt'] != fence:
            continue  # retained events never become newly captured events
        if field == 'lifecycle_observation' and event['event']['state'] not in COMPONENT_STATES:
            continue
        events.append(dict(authority=field, resource=key, binding=scope['binding'], scope=scope['scope'],
                           last_positive=dict(seq=row['observed_seq'], observed_at=row['observed_at'], sha256=row['observed_sha256']),
                           evidence=event))
    if envelope is not None and now is not None:
        events.extend(_reappearances(old, scope, envelope, now))
    _append(conn, raw, events)


@atomic_read
def view(manager, site, device='', *, before=None, as_of=None, managed_id=None, reported_uuid=None):
    """Historical admin view only, not an as-of inventory or a current-state API."""
    if managed_id is not None and (not isinstance(managed_id,str)
            or not re.fullmatch('[0-9a-f]{32}',managed_id) or device):
        raise ValueError('Use an exact captured managed ID without a device-name filter')
    if reported_uuid is not None and (not _valid_reported_uuid(reported_uuid) or device):
        raise ValueError('Use an exact non-nil reported UUID without a device-name filter')
    identity_filter=managed_id is not None or reported_uuid is not None
    conn = manager.db.conn
    result = dict(state='not_captured', records=[], truncated=False, next_before=None, capture_enabled=enabled(conn))
    if identity_filter:
        result['scanned_count']=0
    if managed_id is not None:
        result['managed_id']=managed_id
    if reported_uuid is not None:
        result['reported_uuid']=reported_uuid
    if as_of is not None:
        import time
        from .site04_inventory_reconstruction import cutoff_time, receipt_times_valid
        as_of=cutoff_time(as_of,time.time())
        result['as_of']=as_of
    if getattr(conn,'dialect','sqlite')=='postgres':
        from .site_contract import fence_ready, compatible
        from .site_snmp_controller import is_authority
        if not fence_ready(conn) or not compatible(manager) or not is_authority(manager):
            return dict(result, state='outside_controller_authority')
    elif getattr(conn,'dialect','sqlite')!='sqlite':
        return dict(result, state='unsupported_backend')
    if not _present(conn):
        return result
    where, args = 'site=?', [site]
    if device:
        where += ' AND device=?'; args.append(device)
    if as_of is not None:
        where += ' AND observed_at<=?'; args.append(as_of)
    if before is not None:
        ts, generation, seq = before
        where += ' AND (observed_at<? OR (observed_at=? AND (generation<? OR (generation=? AND seq<?))))'
        args.extend((ts,ts,generation,generation,seq))
    # Keep the existing bounded query and byte budget even for sparse identities.
    scan_limit = MAX_DISPLAY
    rows = conn.execute(f'''SELECT site,generation,seq,device,observed_at,digest,
        CASE WHEN LENGTH(body)<=? THEN body ELSE NULL END AS body FROM {TABLE}
        WHERE {where} ORDER BY observed_at DESC,generation DESC,seq DESC LIMIT ?''',
        (MAX_BATCH_BYTES,*args,scan_limit+1)).fetchall()
    display_bytes = 0
    displayed = []
    for row in rows[:scan_limit]:
        if len(result['records']) >= MAX_DISPLAY:
            break
        # The first record fits the page by the write-time batch limit.
        if row['body'] is not None and display_bytes + len(row['body']) > MAX_DISPLAY_BYTES and displayed:
            break
        displayed.append(row)
        display_bytes += len(row['body'] or '')
        try:
            body = row['body']
            if body is None or _digest(body)!=row['digest']:
                raise ValueError('invalid ledger digest')
            data = json.loads(body)
            if data['version']!=1 or not isinstance(data['events'],list) or not data['events'] or any(data[k]!=row[k] for k in ('site','generation','seq','device','observed_at')):
                raise ValueError('invalid ledger binding')
            if as_of is not None and not receipt_times_valid(data, row['observed_at']):
                raise ValueError('Invalid cutoff receipt references')
            identity = data.get('managed_identity')
            if identity is not None and (not _valid_managed_identity(identity,row['observed_at'])
                    or not _event_identity_matches(data['events'],identity)):
                raise ValueError('Invalid captured managed identity')
            # Legacy records have no captured identity. Never resolve them
            # against today's device name or rewrite their hashed body.
            data['managed_identity_state'] = ('captured_administrative_identity' if identity is not None
                                              else 'unknown_not_captured')
            if not all(_valid_uuid_event(data,event) for event in data['events']):
                raise ValueError('Invalid captured ENTITY UUID observation')
            if ((managed_id is None or (identity is not None and identity['managed_id']==managed_id))
                    and (reported_uuid is None or any(event.get('authority')==UUID_AUTHORITY and event['evidence']['reported_uuid']==reported_uuid
                                                     for event in data['events']))):
                result['records'].append(data)
        except (ValueError, TypeError, KeyError, RecursionError):
            return dict(result, state='invalid_receipt', records=[])
    if identity_filter:
        result['scanned_count']=len(displayed)
    result['truncated'] = len(rows)>len(displayed)
    if result['truncated']:
        last=displayed[-1]
        result['next_before']=(last['observed_at'],last['generation'],last['seq'])
    result['state'] = ('historical_receipts_only' if result['records'] else
                       'identity_not_found_in_page' if identity_filter else 'not_captured')
    return result
