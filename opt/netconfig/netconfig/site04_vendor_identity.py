"""Positive-only vendor OIDs and observation-scoped identity resources.

Raw OIDs/entPhysicalIndex are not permanent hardware IDs. A partial identity
receipt never replaces the single-row canonical chassis identity. No negative
or full-table authority is introduced.
"""
from . import snmp, topology, site_snmp_quality as quality

FLAG = 'positive_vendor_identity'
CATEGORIES = frozenset({'vendor', 'identity'})
POLL_PARTIAL = 'positive-only vendor resources; unobserved resources are Unknown'
CAPACITY = 4096
DISPLAY_LIMIT = 128


def enabled(job):
    return job.get(FLAG) is True and job.get('target') in CATEGORIES


def validate_job(job):
    if FLAG in job and not enabled(job):
        raise ValueError('Invalid vendor/identity positive assignment')


def collect(job, kwargs, walk):
    """Only completed individual reads contribute. Isolate ordinary device errors;
    budget, malformed responses and internal errors fail the whole observation.
    """
    host = job['host']
    failures = (snmp.SNMPNoResponse, snmp.SNMPAccessError, TimeoutError)
    if job['target'] == 'vendor':
        evidence = []
        for spec in job['roots']:
            try:
                evidence.extend(walk(host, spec['root'], spec['max_values'], kwargs))
            except failures:
                # _walk has already recorded the exact failed root.
                continue
        return evidence
    local = []
    expected = {oid.lstrip('.') for oid in topology.LLDP_LOCAL_IDENTITY.values()}
    try:
        pairs = snmp.get_oids(host, list(topology.LLDP_LOCAL_IDENTITY.values()), **kwargs)
        seen = set()
        for oid, value in pairs:
            oid = oid.lstrip('.')
            if oid not in expected or oid in seen:
                raise ValueError('Invalid local identity scalar')
            seen.add(oid)
            if value is not None:
                local.append([oid, snmp._fmt_value(value)])
        quality.record('lldp_local_identity', 'walk_values_returned' if len(local)==len(expected)
                       else 'partial_columns' if local else 'empty_unproven')
    except failures as exc:
        quality.record('lldp_local_identity', quality.failure_reason(exc))
    entity = []
    for oid in topology.ENTITY_COLUMNS.values():
        try:
            entity.extend(walk(host, oid.lstrip('.'), 256, kwargs))
        except failures:
            continue
    # Column groups sharing an index are not automatically a complete row.
    groups = entity_groups(entity)
    missing = False
    for idx, row in groups.items():
        if set(row) != set(topology.ENTITY_COLUMNS.values()) or not entity_class(row):
            quality.record_resource('entity_physical', idx, 'partial_columns')
            missing = True
    if missing:
        # Preserve failed/denied state if any column failed. The tracker already
        # records partial coverage for differing completed column states.
        quality.record('entity_physical', 'partial_columns')
    for oid in expected - {o for o, _ in local}:
        quality.record_resource('lldp_local_identity', oid, 'partial_columns')
    return {'local': local, 'entity': entity}


def entity_groups(pairs):
    groups = {}
    for oid, value in pairs:
        for base in topology.ENTITY_COLUMNS.values():
            prefix = base.lstrip('.') + '.'
            if oid.startswith(prefix):
                idx = oid[len(prefix):]
                if not idx.isascii() or not idx.isdigit() or not 0 < int(idx) < 2**31 or str(int(idx)) != idx:
                    raise ValueError('Invalid ENTITY-MIB index')
                groups.setdefault(idx, {})[base] = value
                break
        else:
            raise ValueError('ENTITY-MIB evidence must identify a row')
    return groups


def entity_class(row):
    value = row.get(topology.ENTITY_COLUMNS['class'], '')
    return int(value) if value in {str(i) for i in range(1, 15)} else None


def pairs(category, evidence):
    return evidence if category == 'vendor' else evidence['local'] + evidence['entity']


def validate_coverage(job, row, diagnostic, *, preliminary=False):
    """Check positive receipts against the assigned roots and reported states.

    An OID returned in a completed read cannot simultaneously belong to a
    failed/empty root. ENTITY columns share a table state, so partial reads may
    coexist with a failed column; the raw evidence is not a joined chassis.
    """
    target = job['target']
    evidence = row['evidence']
    tables = diagnostic.get('tables', {})
    if target == 'identity':
        allowed = {o.lstrip('.') for o in topology.LLDP_LOCAL_IDENTITY.values()}
        if any(o not in allowed for o, _ in evidence['local']):
            raise ValueError('Invalid identity scalar instance')
        groups = entity_groups(evidence['entity'])
        if not pairs(target, evidence):
            raise ValueError('No positive identity resource')
    if preliminary:
        return
    expected = set(quality.allowed_tables(job))
    if tables and set(tables) != expected:
        raise ValueError('Incomplete vendor/identity coverage report')
    # Empty detail is the legacy convention for all returned roots/columns.
    if not tables:
        tables = dict.fromkeys(expected, 'walk_values_returned')
    if target == 'vendor':
        for i, spec in enumerate(job['roots']):
            root = spec['root']
            returned = any(o == root or o.startswith(root+'.') for o, _ in evidence)
            if returned != (tables[quality.TABLES['vendor'][i]] == 'walk_values_returned'):
                raise ValueError('Vendor positive evidence contradicts root coverage')
    else:
        local, entity = evidence['local'], evidence['entity']
        ls, es = tables['lldp_local_identity'], tables['entity_physical']
        if (ls == 'walk_values_returned') != (len(local) == len(allowed)):
            raise ValueError('Identity local coverage contradicts scalar evidence')
        if local and ls not in {'walk_values_returned','partial_columns'}:
            raise ValueError('Identity local read not completed')
        if es == 'walk_values_returned' and (not groups or any(set(r)!=set(topology.ENTITY_COLUMNS.values()) or not entity_class(r) for r in groups.values())):
            raise ValueError('Identity ENTITY coverage contradicts rows')
        if entity and es in {'empty_unproven','not_collected'}:
            raise ValueError('Identity ENTITY evidence contradicts coverage')
        for table, idx, _ in diagnostic.get('resources', []):
            if table == 'lldp_local_identity' and (idx not in allowed or idx in {o for o,_ in local}):
                raise ValueError('Identity scalar gap contradicts evidence')
            if table == 'entity_physical' and (idx not in groups or (set(groups[idx])==set(topology.ENTITY_COLUMNS.values()) and entity_class(groups[idx]))):
                raise ValueError('Identity row gap contradicts evidence')


def identity_decision(row):
    """Conservative canonical replacement only from one complete observation.

    No cached sysName, borrowed fields, first-of-many chassis selection or
    fallback to an older entity row. Raw positive resources remain useful even
    when this function refuses to build a topology identity.
    """
    evidence = row['evidence']
    diag = quality.decode(row['detail'])
    if diag.get('tables'):
        return None, 'incomplete_coverage'
    local = {o: v for o,v in evidence['local']}
    names = {k: o.lstrip('.') for k,o in topology.LLDP_LOCAL_IDENTITY.items()}
    if set(local)!=set(names.values()) or len(local)!=len(evidence['local']) or any(not v.strip() for v in local.values()):
        return None, 'missing_identity_field'
    subtype = local[names['chassis_id_subtype']]
    if subtype not in set(map(str, range(1,8))):
        return None, 'invalid_chassis_subtype'
    if subtype == '4':
        mac = topology._mac(local[names['chassis_id']])
        if not mac or not quality.valid_bridge_mac(mac.replace(':','')):
            return None, 'invalid_chassis_mac'
    groups = entity_groups(evidence['entity'])
    if sum(len(r) for r in groups.values()) != len(evidence['entity']) or any(set(r)!=set(topology.ENTITY_COLUMNS.values()) or not entity_class(r) for r in groups.values()):
        return None, 'incomplete_entity_row'
    chassis = [r for r in groups.values() if entity_class(r)==3]
    if len(chassis)!=1:
        return None, 'no_unique_chassis'
    r = chassis[0]
    cols = topology.ENTITY_COLUMNS
    if not all(r.get(cols[k],'').strip() for k in ('serial','model')) or not (r.get(cols['name'],'').strip() or r.get(cols['descr'],'').strip()):
        return None, 'incomplete_chassis_row'
    return topology.parse_device_identity(evidence['local'],groups,{}), 'coherent_receipt'


def coherent_identity(row):
    return identity_decision(row)[0]


def unique_specs(specs):
    """Multiple raw mappings to the same typed key have no unique authority."""
    from collections import Counter
    counts=Counter((r['sensor_type'],r.get('resource','')) for r in specs)
    return [r for r in specs if counts[(r['sensor_type'],r.get('resource',''))]==1]


def resource_view(current, prior=None):
    """Bounded observation-local OID diff; omission means Unknown, not removal."""
    category = current['target']
    observed = {o for o,_ in pairs(category,current['evidence'])} if current.get('status')=='observed' else set()
    previous = {o for o,_ in pairs(category,prior['evidence'])} if prior and prior.get('status')=='observed' else set()
    entries = [(o,'not_observed_unknown') for o in sorted(previous-observed)] + [(o,'returned') for o in sorted(observed)]
    return {'entries':entries[:DISPLAY_LIMIT], 'returned':len(observed), 'known_omitted':len(previous-observed),
            'truncated':len(entries)>DISPLAY_LIMIT, 'prior_available':prior is not None}


def omitted_measurement_reason(job, diagnostic, required_oids, returned_oids):
    """Use an admitted root failure only when every missing dependency maps
    to a known failure. Mixed known failures are distinct from unmapped absence.
    Never turn an empty or failed walk into zero, disappearance or health.
    """
    missing = set(required_oids) - set(returned_oids)
    if not missing:
        return 'resource_not_observed'
    tables = diagnostic.get('tables', {})
    reasons = set()
    for oid in missing:
        matches = [i for i,spec in enumerate(job.get('roots', []))
                   if oid==spec['root'] or oid.startswith(spec['root']+'.')]
        if len(matches)!=1:
            return 'resource_not_observed'
        reason = tables.get(quality.TABLES['vendor'][matches[0]])
        if reason not in {'reported_access_denied','no_response','timeout','snmp_failure','budget_exceeded','worker_deadline','invalid_snapshot','unstable_snapshot'}:
            return 'resource_not_observed'
        reasons.add(reason)
    return next(iter(reasons)) if len(reasons)==1 else 'mixed_collection_failure'
