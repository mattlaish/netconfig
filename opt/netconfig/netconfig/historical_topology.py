"""Bounded, evidence-only SITE-04 historical site graph (no live inventory)."""
import math
import hashlib
import json
import time
from collections import defaultdict
from . import topology, site_snmp_controller as site, site_roster
from .topology_snapshot import atomic_read
from .site_snmp_quality import archived_diagnostic, archived_coverage

CATEGORIES = ('system', 'identity', 'interfaces', 'lldp', 'cdp', 'ip_neighbors', 'vlan_fdb', 'routes', 'route_neighbors')
MAX_DEVICES = 100
MAX_ROWS = MAX_DEVICES * len(CATEGORIES) * 2 + site.ARCHIVE_ROWS
MAX_BYTES = 8 * 1024 * 1024
MAX_EDGES = 2048
DEFAULT_AGE = site.HISTORY_TOPOLOGY_MAX_AGE


def valid_mac(value):
    mac = topology._mac(value)
    if not mac or mac == '00:00:00:00:00:00' or int(mac[:2], 16) & 1:
        return ''
    return mac


def receipt(row):
    """Exact stored archive body identity, not a device signature."""
    return dict(seq=row["seq"], observed_at=row["observed_at"], job_key=row["job_key"],
                sha256=hashlib.sha256(row["body"].encode("utf-8")).hexdigest())


def _identity(evidence):
    entries = {}
    for oid, value in evidence['entity']:
        for col in topology.ENTITY_COLUMNS.values():
            base = col.lstrip('.')
            if oid.startswith(base + '.'):
                entries.setdefault(oid[len(base)+1:], {})[col] = value
    return topology.parse_device_identity(evidence['local'], entries)


@atomic_read
def graph(manager, site_id, as_of, max_age=DEFAULT_AGE, *, include_inventory=False, inventory_device=""):
    """Single-statement snapshot, one source epoch, explicit coverage limits.

    An archived device label is not a durable physical identity. Only a unique
    typed LLDP chassis MAC with contemporaneous local identity establishes a
    resolved adjacency. Names alone remain candidates. No live roster or
    current inventory fallback, and no assertion of continuous connectivity.
    """
    now = time.time()
    as_of = float(as_of)
    if not math.isfinite(as_of) or not now-site.ARCHIVE_SECONDS <= as_of <= now or type(max_age) is not int or not 60 <= max_age <= 3600:
        raise ValueError('Invalid historical time or freshness window (60–3600 seconds).')
    result = dict(site=site_id, as_of=as_of, max_age=max_age, state='missing', generation='', instance='', nodes=[], edges=[], routes=[], route_policy_matches=[], route_policy_coverage='no_evidence', vendor_fib_rows=[], vendor_fib_coverage='no_evidence', fib_resource_rows=[], fib_resource_coverage='no_evidence', coverage='Retained observation graph and separate administrative roster checkpoint; neither proves continuous connectivity or physical identity. Route contexts represent retained observations; issued-scope checkpoints are not a complete historical Vault configuration or VRF inventory.')
    conn = manager.db.conn
    result["roster"] = site_roster.as_of(conn, site_id, as_of)
    if not site.table_present(conn, 'site_snmp_history'):
        return result
    # All ranking and selection share one statement snapshot, including under
    # PostgreSQL READ COMMITTED. A late retired sample cannot resurrect links.
    sql = '''WITH eligible AS (
        SELECT site,generation,instance,device,category,job_key,observed_at,seq,body,status,disposition FROM site_snmp_history WHERE site=? AND observed_at>=? AND observed_at<=?
        AND category IN (?,?,?,?,?,?,?,?,?)
      ), epoch_candidates AS (
        SELECT DISTINCT generation,instance FROM eligible WHERE observed_at=(SELECT MAX(observed_at) FROM eligible)
      ), ranked AS (
        SELECT e.*, ROW_NUMBER() OVER (PARTITION BY device,category ORDER BY observed_at DESC,seq DESC) AS rn
        FROM eligible e JOIN epoch_candidates c ON e.generation=c.generation AND e.instance=c.instance
        WHERE (SELECT COUNT(*) FROM epoch_candidates)=1
      ), picked AS (SELECT * FROM ranked WHERE rn<=2 OR category IN ('routes','route_neighbors') LIMIT ?),
      budget AS (SELECT COUNT(*) AS n, COALESCE(SUM(LENGTH(body)),0) AS bytes FROM picked)
      SELECT p.site,p.generation,p.instance,p.device,p.category,p.observed_at,p.seq,p.job_key,p.status,p.disposition,p.rn,
        CASE WHEN b.n<=? AND b.bytes<=? THEN p.body ELSE NULL END AS body,
        b.n AS row_count,b.bytes AS byte_count,(SELECT COUNT(*) FROM epoch_candidates) AS epoch_count,
        (SELECT COUNT(*) FROM eligible WHERE disposition='retired' AND category NOT IN ('routes','route_neighbors') AND observed_at=(SELECT MAX(observed_at) FROM eligible)) AS retired_latest
      FROM budget b LEFT JOIN picked p ON 1=1
      ORDER BY p.device,p.category,p.rn'''
    rows = [dict(r) for r in conn.execute(sql,(site_id,now-site.ARCHIVE_SECONDS,as_of,*CATEGORIES,MAX_ROWS+1,MAX_ROWS,MAX_BYTES)).fetchall()]
    if not rows or not rows[0]['epoch_count']:
        return result
    if rows[0]['epoch_count'] != 1:
        result['state'] = 'conflicting_epoch'
        return result
    if rows[0]['retired_latest']:
        result['state']='retired_epoch'
        return result
    if rows[0]['row_count'] > MAX_ROWS or rows[0]['byte_count'] > MAX_BYTES:
        result['state'] = 'budget_exceeded'
        return result
    result.update(generation=rows[0]['generation'], instance=rows[0]['instance'], state='available')
    roster=result['roster']
    members={m['name']:m for m in roster['members']}
    roster_known=roster['state']=='administrative_checkpoint'
    def belongs(name,ts):
        member=members.get(name)
        return (not roster_known or (roster['enabled'] and roster['generation']==result['generation']
                and member is not None and member['enabled'] and ts>=member['member_since']))

    admission=roster.get('route_admission',{})
    def admitted(device, category, scope, raw):
        if device not in admission:
            return True  # legacy archive only; no historical admission proof
        return any(e['target']==category and e['context_name']==scope.get('context_name','')
                   and e['vrf_label']==scope.get('vrf_label','') and e['job_key']==raw['job_key']
                   and raw['observed_at']>=e['since'] for e in admission[device])

    grouped = defaultdict(list)
    for r in rows:
        grouped[(r['device'],r['category'])].append(r)
    devices = sorted({d for d,c in grouped})
    if len(devices)>MAX_DEVICES:
        result['state']='budget_exceeded'
        return result
    values = {}
    scoped_neighbors = {}
    resource_count = 0
    for device in devices:
        node = dict(device=device, identity={}, observations={}, route_admission=admission.get(device))
        result['nodes'].append(node)
        for category in CATEGORIES:
            if category in {'routes','route_neighbors'}:
                continue
            candidates = grouped.get((device,category),[])
            observation = dict(state='missing', observed_at=None, seq=None, count=0)
            node['observations'][category] = observation
            if not candidates:
                continue
            row=candidates[0]; ts=row['observed_at']
            observation.update(observed_at=ts,seq=row['seq'],state='unavailable')
            if len(candidates)>1 and candidates[1]['observed_at']==ts:
                observation['state']='conflicting'
                continue
            if row['disposition'] not in {'live','history','scoped_disappearance'} and not (category=='identity' and row['disposition']=='identity_resource_only'):
                continue
            if not belongs(device,ts):
                observation['state']='outside_roster_epoch'
                continue
            if row['status']=='unknown':
                envelope = None
                try:
                    envelope=json.loads(row['body'])
                    diagnostic=archived_diagnostic(envelope[0] if isinstance(envelope,list) and len(envelope)==1 else {},category)
                except (ValueError,TypeError,RecursionError):
                    diagnostic={'reason':'legacy_unclassified'}
                observation['unknown_reason']=diagnostic['reason']
                from .site04_disappearance import archived
                authority = archived(category,envelope[0]) if isinstance(envelope,list) and len(envelope)==1 and isinstance(envelope[0],dict) else None
                if authority and (authority['scopes'] or authority.get('invalid_fdb_indexes')):
                    observation['scoped_negative_report'] = authority['scopes']
                    if authority.get('invalid_fdb_indexes'):
                        observation['invalid_fdb_indexes']=authority['invalid_fdb_indexes']
                    observation['scoped_disappearance_applied'] = row['disposition']=='scoped_disappearance'
                if diagnostic.get('tables'):
                    observation['table_coverage']=diagnostic['tables']
            if as_of-ts>max_age:
                observation['state']='stale'
                continue
            if row['status']!='observed':
                continue
            try:
                envelope=json.loads(row['body'])
                if len(envelope)!=1 or envelope[0]['target']!=category or envelope[0]['status']!='observed':
                    raise ValueError('Mismatched archive envelope')
                evidence=envelope[0]['evidence']
                coverage=archived_coverage(envelope[0],category)
                if coverage:
                    observation['table_coverage']=coverage
                if category in {'lldp','cdp'}:
                    evidence=site.neighbor_evidence(category,evidence)
                    if not evidence:
                        raise ValueError('Unparseable neighbors')
                elif category=='identity':
                    if envelope[0].get('positive_only') is True:
                        from .site04_vendor_identity import identity_decision
                        evidence,reason=identity_decision(envelope[0])
                        if evidence is None or row['disposition']=='identity_resource_only':
                            observation['unknown_reason']=reason if evidence is None else 'identity_resource_only'
                            continue
                    else:
                        evidence=_identity(evidence)
                elif category=='system':
                    if not isinstance(evidence,dict) or evidence.get('reachable') is not True:
                        raise ValueError('Unparseable system')
                elif not isinstance(evidence,list) or any(not isinstance(row,dict) for row in evidence):
                    raise ValueError('Unparseable table')
                if category=='interfaces' and not evidence:
                    proof=envelope[0].get('empty_proof',{})
                    if (not isinstance(proof,dict) or proof.get('if_number_before')!=0 or proof.get('if_number_after')!=0
                            or type(proof.get('uptime_before')) is not int or type(proof.get('uptime_after')) is not int
                            or not 0<=proof['uptime_before']<=proof['uptime_after']<2**32):
                        raise ValueError('Unproven empty interface table')
                if category=='interfaces':
                    from . import site_snmp
                    # Archive was already admitted; reconstruct only the syntax
                    # of the positive-only mode, not current authorization.
                    archived_job = dict(target='interfaces',chunked=True)
                    if envelope[0].get('positive_only') is True:
                        archived_job['positive_interfaces'] = True
                    site_snmp.validate_result(archived_job,envelope)
                if category in {'ip_neighbors','vlan_fdb','lldp','cdp'} and envelope[0].get('positive_only') is True:
                    from . import site_snmp
                    from . import site04_disappearance as disappearance
                    # Historical syntax only; the exact live job is not reconstructed.
                    original=envelope[0]
                    if disappearance.FIELD in original:
                        authority=disappearance.validate_report(category,original)
                        if authority['scopes'] or authority.get('invalid_fdb_indexes'):
                            observation['scoped_negative_report']=authority['scopes']
                            if authority.get('invalid_fdb_indexes'):
                                observation['invalid_fdb_indexes']=authority['invalid_fdb_indexes']
                            observation['scoped_disappearance_applied']=row['disposition']=='scoped_disappearance'
                        original={k:v for k,v in original.items() if k!=disappearance.FIELD}
                    site_snmp.validate_result(dict(target=category,chunked=True,positive_network_resources=True),[original])
                if category not in {'identity','system','interfaces','routes'} and not evidence:
                    raise ValueError('Non-authoritative empty table')
            except (ValueError,TypeError,KeyError,IndexError,AttributeError):
                observation['state']='unparseable'
                continue
            observation.update(state='observed',count=len(evidence),receipt=receipt(row))
            if category=='interfaces' and not evidence:
                observation['empty_scope']='if_mib_view'
            elif category in {'interfaces','ip_neighbors','vlan_fdb','lldp','cdp'} and envelope[0].get('positive_only') is True:
                observation['count_scope']='returned_validated_resources'
                observation['coverage_scope']='positive_resources_only'
            values[(device,category)]=(ts,evidence)
        from .site_route_evidence import archived_scope
        from . import site04_route_projection as route_projection
        def project_resources(candidates, device=device):
            if device not in admission:
                return None
            return route_projection.project(
                candidates, lambda item, item_scope: admitted(device, item["category"], item_scope, item), as_of, max_age)
        route_groups=defaultdict(list)
        malformed=False
        for raw in grouped.get((device,'routes'),[]):
            if not belongs(device,raw['observed_at']):
                continue
            try:
                envelope=json.loads(raw['body'])
                scope=archived_scope(envelope)
                if envelope[0]['target']!='routes' or envelope[0]['status']!=raw['status']:
                    raise ValueError('Mismatched route status')
                if 'positive_only' in envelope[0]:
                    route_projection.validate_archived(envelope[0])
                # Validate authenticated Unknown brackets before replay as well.
                route_projection.authenticated_epoch(envelope[0])
                # A context renamed to a different VRF label supersedes its
                # earlier label; separate contexts never supersede each other.
                key=scope.get('context_name','')
                route_groups[key].append((raw,scope,envelope[0]))
            except (ValueError,TypeError,KeyError,IndexError,AttributeError):
                malformed=True
        node['route_views']=[]
        if malformed:
            node['observations']['routes']=dict(state='unparseable',observed_at=None,seq=None,count=0)
        else:
            for key, candidates in sorted(route_groups.items()):
                candidates.sort(key=lambda item:(item[0]['observed_at'],item[0]['seq']),reverse=True)
                raw,scope,envelope=candidates[0]; ts=raw['observed_at']
                obs=dict(scope=scope,observed_at=ts,seq=raw['seq'],state='unavailable',count=0)
                node['route_views'].append(obs)
                if len(candidates)>1 and candidates[1][0]['observed_at']==ts:
                    obs['state']='conflicting'
                elif raw['disposition'] not in {'live','history'}:
                    obs['state']='retired'
                elif not admitted(device,raw['category'],scope,raw):
                    obs['state']='outside_route_admission'
                elif (projection:=project_resources(candidates)) is not None:
                    resource_count += len(projection['resources'])
                    if resource_count > route_projection.MAX_RESOURCES:
                        result.update(state='budget_exceeded',nodes=[],edges=[],routes=[],route_policy_matches=[],vendor_fib_rows=[],fib_resource_rows=[])
                        return result
                    obs.update(projection)
                    obs['count']=projection['current_count'] or 0  # summary count only
                    obs['coverage_scope']='positive_resources_only'
                    coverage=archived_coverage(envelope,raw['category'])
                    if coverage:
                        obs['table_coverage']=coverage
                    if raw['status']=='unknown':
                        obs['unknown_reason']=archived_diagnostic(envelope,raw['category'])['reason']
                elif envelope.get('positive_only') is True:
                    obs['state']='outside_route_admission'
                elif raw['status']!='observed':
                    diagnostic=archived_diagnostic(envelope,raw['category'])
                    obs['unknown_reason']=diagnostic['reason']
                    if diagnostic.get('tables'):
                        obs['table_coverage']=diagnostic['tables']
                    if as_of-ts>max_age:
                        obs['state']='stale'
                elif as_of-ts>max_age:
                    obs['state']='stale'
                else:
                    coverage=archived_coverage(envelope,raw['category'])
                    if coverage:
                        obs['table_coverage']=coverage
                    evidence=envelope['evidence']['rows']
                    obs.update(state='observed',count=len(evidence),receipt=receipt(raw))
                    if not evidence:
                        obs['empty_scope']='ip_forward_mib_view'
                    if len(result['routes'])+len(evidence)>MAX_EDGES:
                        result.update(state='budget_exceeded',nodes=[],edges=[],routes=[],route_policy_matches=[],route_policy_coverage='budget_exceeded',vendor_fib_rows=[],vendor_fib_coverage='budget_exceeded',fib_resource_rows=[],fib_resource_coverage='budget_exceeded')
                        return result
                    result['routes'].extend(dict(r,device=device,observed_at=ts,receipt=obs["receipt"],**scope) for r in evidence)
                if obs['state'] in {'observed','positive_only'}:
                    evidence_receipt=receipt(raw)
                    fib=envelope['evidence'].get('vendor_fib')
                    if fib is not None:
                        obs['vendor_fib_state']=fib['state']
                        obs['vendor_fib_count']=len(fib['rows'])
                        if len(result['vendor_fib_rows'])+len(fib['rows'])>MAX_EDGES:
                            result['vendor_fib_rows']=[]
                            result['vendor_fib_coverage']='budget_exceeded'
                        elif result['vendor_fib_coverage']!='budget_exceeded' and fib['state']=='observed':
                            result['vendor_fib_coverage']='positive_observations_only'
                            from .site_vendor_fib import rib_tuple_coobservations
                            tuples=rib_tuple_coobservations(envelope['evidence'])
                            result['vendor_fib_rows'].extend(dict(r,device=device,observed_at=ts,context_name=key,vrf_label=scope.get("vrf_label",""),receipt=evidence_receipt,sysobjectid=fib['sysobjectid'],adapter=fib['adapter'],rib_coobservation=tuples[r['index']]) for r in fib['rows'])
                    resources=envelope['evidence'].get('fib_resources')
                    if resources is not None:
                        obs['fib_resource_states']={t['adapter']:t['state'] for t in resources['tables']}
                        resource_rows=[dict(r,adapter=t['adapter'],device=device,observed_at=ts,context_name=key,vrf_label=scope.get("vrf_label",""),receipt=evidence_receipt,sysobjectid=resources['sysobjectid']) for t in resources['tables'] if t['state']=='observed' for r in t['rows']]
                        if len(result['fib_resource_rows'])+len(resource_rows)>MAX_EDGES:
                            result['fib_resource_rows']=[]
                            result['fib_resource_coverage']='budget_exceeded'
                        elif resource_rows and result['fib_resource_coverage']!='budget_exceeded':
                            result['fib_resource_rows'].extend(resource_rows)
                            result['fib_resource_coverage']='positive_observations_only'
                    policy=envelope['evidence'].get('route_targets')
                    if policy is not None:
                        from .site_route_policy import relations
                        matches=relations(policy)
                        obs['route_target_state']=matches['state']
                        obs['route_target_rows']=len(policy['rows'])
                        if (matches['state']=='budget_exceeded' or
                                len(result['route_policy_matches'])+len(matches['relations'])>MAX_EDGES):
                            result['route_policy_matches']=[]
                            result['route_policy_coverage']='budget_exceeded'
                        elif result['route_policy_coverage']!='budget_exceeded' and matches['state']=='observed':
                            result['route_policy_coverage']='positive_observations_only'
                            result['route_policy_matches'].extend(dict(r,device=device,observed_at=ts,context_name=key,receipt=evidence_receipt) for r in matches['relations'])
            views=node['route_views']
            if len(views)==1:
                node['observations']['routes']=dict(views[0])
            elif views:
                node['observations']['routes']=dict(state='multiple_views',observed_at=max(v['observed_at'] for v in views),seq=None,count=sum(v['count'] for v in views))
                if any(v.get('coverage_scope')=='positive_resources_only' for v in views):
                    node['observations']['routes']['coverage_scope']='positive_resources_only'
            else:
                node['observations']['routes']=dict(state='missing',observed_at=None,seq=None,count=0)
        neighbor_groups=defaultdict(list)
        malformed_neighbors=False
        for raw in grouped.get((device,'route_neighbors'),[]):
            if not belongs(device,raw['observed_at']):
                continue
            try:
                envelope=json.loads(raw['body']); scope=archived_scope(envelope)
                if not scope.get('context_name') or envelope[0]['target']!='route_neighbors' or envelope[0]['status']!=raw['status']:
                    raise ValueError('Invalid scoped neighbor archive')
                if 'positive_only' in envelope[0]:
                    route_projection.validate_archived(envelope[0])
                elif raw['status']=='observed':
                    from . import site_snmp
                    site_snmp.validate_result(dict(target='ip_neighbors',chunked=True),[dict(envelope[0],target='ip_neighbors',evidence=envelope[0]['evidence']['rows'])])
                neighbor_groups[scope['context_name']].append((raw,scope,envelope[0]))
            except (ValueError,TypeError,KeyError,IndexError,AttributeError):
                malformed_neighbors=True
        node['route_neighbor_views']=[]
        if not malformed_neighbors:
            for key, candidates in sorted(neighbor_groups.items()):
                candidates.sort(key=lambda item:(item[0]['observed_at'],item[0]['seq']),reverse=True)
                raw,scope,envelope=candidates[0];ts=raw['observed_at']
                obs=dict(scope=scope,observed_at=ts,seq=raw['seq'],state='unavailable',count=0)
                node['route_neighbor_views'].append(obs)
                if len(candidates)>1 and candidates[1][0]['observed_at']==ts:
                    obs['state']='conflicting'
                elif raw['disposition'] not in {'live','history'}:
                    obs['state']='retired'
                elif not admitted(device,raw['category'],scope,raw):
                    obs['state']='outside_route_admission'
                elif (projection:=project_resources(candidates)) is not None:
                    resource_count += len(projection['resources'])
                    if resource_count > route_projection.MAX_RESOURCES:
                        result.update(state='budget_exceeded',nodes=[],edges=[],routes=[],route_policy_matches=[],vendor_fib_rows=[],fib_resource_rows=[])
                        return result
                    obs.update(projection)
                    obs['count']=projection['current_count'] or 0  # summary count only
                    obs['coverage_scope']='positive_resources_only'
                    coverage=archived_coverage(envelope,raw['category'])
                    if coverage:
                        obs['table_coverage']=coverage
                    if raw['status']=='unknown':
                        obs['unknown_reason']=archived_diagnostic(envelope,raw['category'])['reason']
                elif envelope.get('positive_only') is True:
                    obs['state']='outside_route_admission'
                elif raw['status']!='observed':
                    diagnostic=archived_diagnostic(envelope,raw['category'])
                    obs['unknown_reason']=diagnostic['reason']
                    if diagnostic.get('tables'):
                        obs['table_coverage']=diagnostic['tables']
                    if as_of-ts>max_age:
                        obs['state']='stale'
                elif as_of-ts>max_age:
                    obs['state']='stale'
                else:
                    coverage=archived_coverage(envelope,raw['category'])
                    if coverage:
                        obs['table_coverage']=coverage
                    evidence=envelope['evidence']['rows']
                    obs.update(state='observed',count=len(evidence),receipt=receipt(raw))
                    scoped_neighbors[(device,key,scope['vrf_label'])]=(ts,evidence)
        node['observations']['route_neighbors']=dict(state='unparseable' if malformed_neighbors else 'multiple_views' if node['route_neighbor_views'] else 'missing',observed_at=max((v['observed_at'] for v in node['route_neighbor_views']),default=None),seq=None,count=sum(v['count'] for v in node['route_neighbor_views']))
        if any(v.get('coverage_scope')=='positive_resources_only' for v in node['route_neighbor_views']):
            node['observations']['route_neighbors']['coverage_scope']='positive_resources_only'
        ident=values.get((device,'identity'))
        system=values.get((device,'system'))
        # Distinguish two retained identity observations from a continuous
        # device lifecycle. Never infer creation/deletion from archive gaps.
        node['identity_lifecycle'] = dict(state='unknown', previous_at=None,
                                          current_at=node['observations']['identity']['observed_at'])
        if ident:
            node['identity']=dict(ident[1],observed_at=ident[0])
            lifecycle = node['identity_lifecycle']
            lifecycle['state'] = 'single_observation'
            prior = grouped.get((device,'identity'),[])
            if len(prior) > 1:
                old = prior[1]
                lifecycle['previous_at'] = old['observed_at']
                try:
                    if (old['status']!='observed' or old['disposition'] not in {'live','history'}
                            or not belongs(device,old['observed_at'])
                            or not 0 < ident[0]-old['observed_at'] <= max_age):
                        raise ValueError('identity gap')
                    envelope=json.loads(old['body'])
                    if len(envelope)!=1 or envelope[0]['target']!='identity' or envelope[0]['status']!='observed':
                        raise ValueError('invalid identity envelope')
                    current_receipt=json.loads(prior[0]['body'])[0]
                    if (envelope[0].get('positive_only') is True or current_receipt.get('positive_only') is True) and old['job_key']!=prior[0]['job_key']:
                        raise ValueError('identity assignment changed')
                    if envelope[0].get('positive_only') is True:
                        from .site04_vendor_identity import coherent_identity
                        previous=coherent_identity(envelope[0])
                        if previous is None:
                            raise ValueError('identity gap')
                    else:
                        previous=_identity(envelope[0]['evidence'])
                    current=ident[1]
                    old_mac,new_mac=valid_mac(previous.get('chassis_mac')),valid_mac(current.get('chassis_mac'))
                    old_serial,new_serial=previous.get('chassis_serial'),current.get('chassis_serial')
                    if (old_mac and new_mac and old_mac!=new_mac) or (old_serial and new_serial and old_serial!=new_serial):
                        lifecycle['state']='identity_changed'
                    elif old_mac and old_mac==new_mac:
                        lifecycle['state']='matching_observations'
                    else:
                        lifecycle['state']='insufficient_identity'
                except (ValueError,TypeError,KeyError,IndexError,AttributeError):
                    lifecycle['state']='identity_gap'
        if system:
            node['system_name']=system[1].get('sysname','')
    # No name matching against the present inventory. A future relative to the
    # edge identity cannot resolve it, even when it precedes the graph cutoff.
    def resolve(src, ts, mac, name, *, interfaces=False):
        mac_matches=set(); name_matches=set()
        token=topology.normalize_identity_token(name)
        for node in result['nodes']:
            dst=node['device']
            ident=values.get((dst,'identity')); facts=values.get((dst,'system'))
            if ident and 0<=ts-ident[0]<=max_age:
                if mac and valid_mac(ident[1].get('chassis_mac'))==mac:
                    mac_matches.add(dst)
                if token and topology.normalize_identity_token(ident[1].get('sys_name'))==token:
                    name_matches.add(dst)
            if interfaces and mac:
                sample=values.get((dst,'interfaces'))
                if sample and 0<=ts-sample[0]<=max_age and any(valid_mac(r.get('phys'))==mac for r in sample[1]):
                    mac_matches.add(dst)
            if facts and 0<=ts-facts[0]<=max_age and token and topology.normalize_identity_token(facts[1].get('sysname'))==token:
                name_matches.add(dst)
        if len(mac_matches)>1 or len(name_matches)>1 or (mac_matches and name_matches and mac_matches!=name_matches) or src in mac_matches:
            return '', 'conflicting', sorted(mac_matches|name_matches)
        if len(mac_matches)==1:
            dst=next(iter(mac_matches))
            # If the remote advertises a name and the archived target also has
            # a name, a mismatch is not silently resolved using the MAC.
            known=values.get((dst,'identity'),(None,{}))[1].get('sys_name')
            if token and known and topology.normalize_identity_token(known)!=token:
                return '', 'conflicting', [dst]
            return dst,'resolved',[dst]
        return '', 'name_candidate' if name_matches else 'unresolved', sorted(name_matches)
    nodes_by_device={n["device"]:n for n in result["nodes"]}
    for device in devices:
        for category in ('lldp','cdp','vlan_fdb'):
            sample=values.get((device,category))
            if not sample:
                continue
            ts, entries=sample
            for row in entries:
                if category=='vlan_fdb':
                    mac=valid_mac(row.get('mac')); name=''
                    if not mac:
                        continue
                else:
                    mac=valid_mac(row.get('chassis_id')) if row.get('chassis_id_subtype')=='macAddress' else ''
                    name=row.get('sys_name','')
                dst,state,candidates=resolve(device,ts,mac,name)
                if category=='vlan_fdb' and not dst and not candidates:
                    continue # ordinary endpoint MACs are not managed graph links
                edge=dict(source=device,target=dst,protocol=category,observed_at=ts,state=state,candidates=candidates,
                          receipt=nodes_by_device[device]['observations'][category]['receipt'],
                          evidence_kind='INFERRED' if category=='vlan_fdb' else 'OBSERVED',
                          remote_name=name,remote_identity=mac or row.get('chassis_id',''),
                          local_port=row.get('local_port') or row.get('ifdescr') or row.get('local_port_num') or row.get('ifindex') or row.get('bridge_port',''),
                          remote_port=row.get('port_id',''),vlan=row.get('vlan_id',''))
                result['edges'].append(edge)
                if len(result['edges'])>MAX_EDGES:
                    result.update(state='budget_exceeded',nodes=[],edges=[],routes=[],route_policy_matches=[],route_policy_coverage='budget_exceeded',vendor_fib_rows=[],vendor_fib_coverage='budget_exceeded',fib_resource_rows=[],fib_resource_coverage='budget_exceeded')
                    return result
    # Resolve a next hop against the same scoped, fresh neighbor snapshot.
    # Interface MAC evidence supplements chassis identity, not physical links.
    from ipaddress import ip_address, ip_network
    def adjacency(route, hop, index):
        if route.get('context_name'):
            sample=scoped_neighbors.get((route['device'],route['context_name'],route['vrf_label']))
            if not sample:
                return '', 'scoped_neighbor_unavailable', {}
        else:
            sample=values.get((route['device'],'ip_neighbors'))
        if not index or not sample or not 0<=route['observed_at']-sample[0]<=max_age:
            return '', 'unresolved', {}
        matches={valid_mac(r.get('mac')) for r in sample[1] if r.get('ip')==hop and str(r.get('ifindex'))==str(index) and r.get('source')=='ipNetToPhysicalTable' and r.get('state')=='reachable' and r.get('neighbor_type') in {'dynamic','static'}}
        matches.discard('')
        if len(matches)!=1:
            return '', 'conflicting' if matches else 'unresolved', {}
        mac=next(iter(matches))
        dst,state,_=resolve(route['device'],sample[0],mac,'',interfaces=True)
        if not dst:
            # A known adjacent address with unresolved identity is not absence
            # of adjacency; do not substitute a recursive route for it.
            return '', 'neighbor_identity_unresolved' if state=='unresolved' else state, {}
        identity=dict(neighbor_ip=hop,neighbor_mac=mac,local_ifindex=index,neighbor_at=sample[0],remote_interface_state='unavailable')
        source_node=nodes_by_device[route['device']]
        target_node=nodes_by_device[dst]
        if route.get('context_name'):
            neighbor_view=next(v for v in source_node['route_neighbor_views'] if v['scope'].get('context_name')==route['context_name'] and v['scope'].get('vrf_label')==route['vrf_label'])
        else:
            neighbor_view=source_node['observations']['ip_neighbors']
        identity['neighbor_receipt']=neighbor_view['receipt']
        identity['target_identity_receipts']=[dict(category=c,**target_node['observations'][c]['receipt']) for c in ('identity','interfaces')
            if c in target_node['observations'] and 'receipt' in target_node['observations'][c]
            and 0<=sample[0]-target_node['observations'][c]['observed_at']<=max_age
            and ((c=='identity' and valid_mac(values[(dst,c)][1].get('chassis_mac'))==mac)
                 or (c=='interfaces' and any(valid_mac(r.get('phys'))==mac for r in values[(dst,c)][1])))]
        remote=values.get((dst,'interfaces'))
        if remote and 0<=sample[0]-remote[0]<=max_age:
            ports=[r for r in remote[1] if valid_mac(r.get('phys'))==mac]
            if len(ports)==1:
                identity.update(remote_interface_state='candidate',remote_ifindex=ports[0]['ifindex'],remote_ifname=ports[0].get('name') or ports[0].get('descr',''),remote_interface_at=remote[0])
            elif len(ports)>1:
                identity.update(remote_interface_state='ambiguous',remote_interface_at=remote[0])
        return dst,'identity_candidate',identity

    by_view=defaultdict(list)
    for row in result['routes']:
        by_view[(row['device'],row.get('context_name',''))].append(row)
    class RecursiveBudget(Exception):
        pass

    def recursive(route, hop, seen, depth, expected_index, budget):
        # Each root has a hard branch/decision budget; never return a truncated
        # set as if it were a complete candidate enumeration.
        budget[0]+=1
        if budget[0]>32:
            raise RecursiveBudget()
        def outcome(state, chain=(), target='', identity=None):
            return [dict(state=state,chain=list(chain),next_device=target,next_identity=identity or {})]
        if depth>=8 or hop in seen:
            return outcome('recursive_loop_or_budget')
        ip=ip_address(hop)
        rows=[]
        for candidate in by_view[(route['device'],route.get('context_name',''))]:
            net=ip_network(candidate['destination_prefix'])
            if ip.version==net.version and ip in net:
                rows.append((net.prefixlen,candidate))
        if not rows:
            return outcome('recursive_no_route')
        longest=max(n for n,r in rows)
        candidates=[r for n,r in rows if n==longest]
        if len(candidates)>16:
            raise RecursiveBudget()
        outcomes=[]
        for r in candidates:
            step=dict(prefix=r['destination_prefix'],next_hop=r['next_hop'],ifindex=r['ifindex'],type=r['type'],receipt=r['receipt'])
            if r['type']==3 and r['ifindex'] and (not expected_index or expected_index==r['ifindex']):
                dst,state,identity=adjacency(route,hop,r['ifindex'])
                outcomes.extend(outcome(state,[step],dst,identity))
            elif r['type']==4 and r['next_hop'] and (not expected_index or not r['ifindex'] or expected_index==r['ifindex']):
                tail=recursive(route,r['next_hop'],seen|{hop},depth+1,expected_index or r['ifindex'],budget)
                outcomes.extend(dict(item,chain=[step]+item['chain']) for item in tail)
            else:
                outcomes.extend(outcome('recursive_unsupported_or_interface_conflict',[step]))
            if len(outcomes)>16:
                raise RecursiveBudget()
        return outcomes

    for route in result['routes']:
        hop=route.get('next_hop'); route['next_device']=''; route['next_state']='no_next_hop' if not hop else 'unresolved'
        if not hop or route['type']!=4:
            continue
        dst,state,identity=adjacency(route,hop,route['ifindex'])
        if not dst and state=='unresolved':
            try:
                outcomes=recursive(route,hop,set(),0,route['ifindex'],[0])
            except RecursiveBudget:
                outcomes=[]
                route['recursive_resolution']=dict(state='recursive_candidate_budget_exceeded',chain=[])
            if len(outcomes)>1:
                route['recursive_candidates']=outcomes
                route['recursive_resolution']=dict(state='recursive_ambiguous_prefix',chain=[])
            elif outcomes:
                item=outcomes[0];why,chain=item['state'],item['chain']
                if chain or why=='recursive_loop_or_budget':
                    route['recursive_resolution']=dict(state=why,chain=chain)
                if item['next_device']:
                    dst,state,identity=item['next_device'],why,item['next_identity']
        if identity:
            route['next_identity']=identity
        route['next_device']=dst; route['next_state']=state
    from .site_route_evidence import annotate_forwarding
    annotate_forwarding(result['routes'])
    if include_inventory:
        from .site04_inventory_reconstruction import archived_components
        result['inventory_components'] = archived_components(conn, grouped, roster, as_of, max_age, inventory_device)
    return result
