"""Bounded last-positive adjacency/ENTITY evidence, never canonical authority."""
import os
from . import site04_adjacency as adjacency, site04_entity as entity, site_snmp_quality as quality

FLAG = 'NETCONFIG_SITE04_DURABLE_ADJACENCY_ENTITY'
CATEGORIES = frozenset({'lldp', 'cdp', 'identity'})


def flag(category):
    return entity.FLAG if category == 'identity' else adjacency.FLAG


def enabled(conn, category):
    if category not in CATEGORIES or os.environ.get(FLAG) != '1':
        return False
    requirements = (entity.ENV, 'NETCONFIG_SITE04_POSITIVE_VENDOR_IDENTITY') if category == 'identity' else (adjacency.ENV, 'NETCONFIG_SITE04_POSITIVE_NETWORK_RESOURCES')
    if not all(os.environ.get(k) == '1' for k in requirements):
        return False
    dialect = getattr(conn, 'dialect', 'sqlite')
    if dialect == 'postgres':
        from .site_contract import fence_ready
        return fence_ready(conn)
    return dialect == 'sqlite'


def binding(conn, raw, now, roster=None):
    from . import site_roster
    roster = roster if roster is not None else site_roster.as_of(conn, raw['site'], now)
    if roster['state'] != 'administrative_checkpoint' or not roster['enabled'] or roster['generation'] != raw['generation']:
        return None
    member = next((m for m in roster['members'] if m['name'] == raw['device'] and m['enabled']), None)
    entry = next((e for e in roster.get('component_admission', {}).get(raw['device'], []) if e['target'] == raw['category'] and e['job_key'] == raw['job_key']), None)
    if not member or not entry or raw['observed_at'] < max(member['member_since'], entry['since']):
        return None
    return dict(generation=raw['generation'], instance=raw['instance'], job_key=raw['job_key'],
                managed_id=member['managed_id'], member_since=member['member_since'], admission_since=entry['since'])


def disposition_ok(category, disposition):
    return disposition in (entity.LIVE_DISPOSITIONS if category == 'identity' else {'live'})


def _serializable(value):
    if isinstance(value, bytes):
        return value.hex()
    if isinstance(value, (tuple, list)):
        return [_serializable(v) for v in value]
    if isinstance(value, dict):
        return {k: _serializable(v) for k, v in value.items()}
    return value


def _rows(category, envelope, receipt):
    from .site04_durable_inventory import _dump, _digest
    if category == 'identity':
        p, rows = entity.validate(envelope)
        uuids = entity.reported_uuids(p, rows)
        tokens = entity._tokens(rows)
        slots = entity._unique_slots(rows, tokens)
        out = []
        for idx, row in rows.items():
            token, slot = tokens[idx], slots[idx]
            qualified = token is not None and (row['parent'] == 0 or slot is not None)
            key = ['reported', token, slot] if qualified else ['receipt_local', receipt['seq'], idx]
            out.append(dict(resource_key=_digest(_dump(_serializable(key))), index=idx,
                            identity_state='reported_identity_candidate' if qualified else 'identity_unproven', component=_serializable(row), **uuids[idx]))
        return p, out
    p = adjacency.validate(envelope)
    entries, _ = adjacency._table(category, p['raw'])
    ports = adjacency._ports(category, p['ports'])
    out = []
    for key, idx in entries.items():
        port = ports[key[0]]
        local = p['local'] if category == 'lldp' else p['local'][1:]
        identity = [local, port[1:], key]
        out.append(dict(resource_key=_digest(_dump(_serializable(identity))), index=idx, port=key[0],
                        remote_identity=list(key[1:]), local_port_identity=list(port[1:]),
                        local_identity=local, mode=port[0], identity_state='reported_adjacency_candidate'))
    return p, out


def advance(old, raw, envelope, admitted, now, *, live=True):
    from .site04_durable_inventory import _receipt, _dump, _digest
    receipt = _receipt(raw)
    category = raw['category']
    base = dict(device=raw['device'], category=category, scope={}, binding=admitted, receipt=receipt,
                resources=[], boundary=None, uptime=None, high_seq=receipt['seq'])
    if old and old['binding'] == admitted:
        if receipt['seq'] <= old.get('high_seq', old['receipt']['seq']) or receipt['observed_at'] <= old['receipt']['observed_at']:
            retained = []
            for r in old['resources']:
                retained.append(dict({k:v for k,v in r.items() if k!='lifecycle_observation'}, latest_reason='late_or_conflicting_receipt'))
            return dict({k:v for k,v in old.items() if k!='component_anchor'},
                        resources=retained, high_seq=max(receipt['seq'],old.get('high_seq',old['receipt']['seq'])), boundary='late_or_conflicting_receipt')
    elif old:
        base['boundary'] = 'assignment_or_membership_boundary'
        old = None
    prior = {r['resource_key']:r for r in old['resources']} if old else {}
    field = entity.FIELD if category == 'identity' else adjacency.FIELD
    report = None
    if live and field in envelope and 0 <= now-receipt['observed_at'] <= 120:
        report, rows = _rows(category, envelope, receipt)
    # Keep a compact content watermark across intervening Unknowns, so an
    # unchanged or decreasing entLastChangeTime cannot refresh changed rows.
    column_digest = _digest(_dump(report['columns'])) if report and category=='identity' else None
    if report and category=='identity' and old and old.get('component_epoch'):
        previous_epoch=old['component_epoch']
        if previous_epoch['identity']==report['identity'] and previous_epoch['uptime_after']<=report['uptime_before']:
            if (report['last_change']<previous_epoch['last_change']
                    or (column_digest!=previous_epoch['column_digest'] and
                        (report['last_change']<=previous_epoch['last_change'] or report['last_change']<previous_epoch['uptime_after']))):
                report=None
                base['boundary']='entity_change_continuity_unproven'
    if report:
        epoch = dict(identity=report['identity'], uptime_after=report['uptime_after'], observed_at=receipt['observed_at'])
        if category=='identity':
            epoch.update(last_change=report['last_change'],column_digest=column_digest)
        earlier_epoch = old.get('component_epoch') if old else None
        if earlier_epoch and (earlier_epoch['identity'] != epoch['identity'] or earlier_epoch['uptime_after'] > report['uptime_before']):
            base['boundary'] = 'authenticated_epoch_discontinuity'
            old = None
            prior = {}
        if category == 'identity':
            # UUID is an independent optional column: keep its last accepted
            # content watermark across missing/ambiguous reads, without
            # withholding otherwise valid base component evidence.
            previous_uuid = old.get('component_epoch', {}).get('uuid_watermark') if old else None
            if previous_uuid is not None:
                epoch['uuid_watermark'] = previous_uuid
            if entity.UUID_FIELD in report:
                digest = _digest(_dump(report[entity.UUID_FIELD]['rows']))
                if (previous_uuid and digest != previous_uuid['digest'] and
                        (report['last_change'] <= previous_uuid['last_change'] or
                         report['last_change'] < previous_uuid['uptime_after'])):
                    for resource in rows:
                        resource.update(reported_uuid=None, reported_uuid_state='uuid_change_continuity_unproven')
                else:
                    epoch['uuid_watermark'] = dict(digest=digest,last_change=report['last_change'],uptime_after=report['uptime_after'])
        base['component_epoch'] = epoch
        base['component_anchor'] = dict(receipt=receipt, envelope=envelope, kind='complete_component_view' if category=='identity' else 'complete_visible_cache' if rows else 'empty_visible_cache', observed_count=len(rows))
        anchor = old.get('component_anchor') if old else None
        events = {}
        if anchor and 0 < receipt['observed_at']-anchor['receipt']['observed_at'] <= adjacency.MAX_AGE:
            previous = anchor['envelope']
            compared = entity.compare(previous,envelope) if category == 'identity' else adjacency.compare(category,previous,envelope)
            events = {e['prior_index']:e for e in compared}
        for resource in rows:
            previous = prior.pop(resource['resource_key'], None)
            row = dict(resource, observed_at=receipt['observed_at'], observed_seq=receipt['seq'],
                       observed_sha256=receipt['sha256'], latest_reason=None)
            if previous and anchor and previous['observed_seq']==anchor['receipt']['seq'] and previous['index'] in events:
                row['lifecycle_observation'] = dict(event=events[previous['index']], prior=anchor['receipt'], receipt=receipt)
            base['resources'].append(row)
        reason = 'not_reobserved_comparison_unproven'
    else:
        if old and old.get('component_epoch'):
            base['component_epoch'] = old['component_epoch']
        anchor = None
        events = {}
        reason = 'non_live_receipt' if not live else (quality.archived_diagnostic(envelope, category).get('reason') or 'complete_evidence_unavailable') if envelope.get('status')=='unknown' else 'complete_evidence_unavailable'
    for row in prior.values():
        event = events.get(row['index']) if anchor and row['observed_seq']==anchor['receipt']['seq'] else None
        row['latest_reason'] = event['state'] if event else reason
        if event:
            row['lifecycle_observation'] = dict(event=event, prior=anchor['receipt'], receipt=receipt)
        else:
            row.pop('lifecycle_observation', None)
        base['resources'].append(row)
    return base
