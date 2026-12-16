"""Bounded retained-evidence comparison. No current-state or forwarding authority."""
from collections import defaultdict
from .topology_snapshot import atomic_read

MAX_EVENTS = 2048
MAX_PATH_SKEW = 60


def path_authority(hops, graph):
    """Trace the provenance of each candidate, not its traffic selection.

    The 60-second window is a review threshold, never atomicity proof.
    Legacy/synthetic graphs without receipt anchors remain explicitly unknown.
    """
    anchors = []
    cef_matches = []
    missing = False
    for hop in hops:
        row = hop.get('route')
        if row is None:
            missing = True
            continue
        receipt = row.get('receipt')
        if receipt is None:
            missing = True
        else:
            anchors.append(dict(device=hop['device'], category='routes', **receipt))
            for fib in graph.get('vendor_fib_rows', []):
                match=fib.get('rib_coobservation', {})
                if (fib.get('device')==hop['device'] and fib.get('context_name','')==row.get('context_name','')
                        and fib.get('vrf_label','')==row.get('vrf_label','') and fib.get('receipt')==receipt
                        and match.get('state')=='exact_tuple_coobserved_not_forwarding_proof' and match.get('rib_index')==row.get('index')):
                    cef_matches.append(dict(device=hop['device'], context_name=row.get('context_name',''),
                                            rib_index=row['index'], cef_index=fib['index'], receipt=receipt))
        for step in row.get('recursive_resolution', {}).get('chain', []):
            if not step.get('receipt'):
                missing = True
            else:
                anchors.append(dict(device=hop['device'], category='recursive_route', **step['receipt']))
        if row.get('next_device'):
            identity = row.get('next_identity', {})
            if not identity.get('neighbor_receipt') or not identity.get('target_identity_receipts'):
                missing = True
            else:
                anchors.append(dict(device=hop['device'], category='neighbor', **identity['neighbor_receipt']))
                anchors.extend(dict(device=row['next_device'], **r) for r in identity['target_identity_receipts'])
    unique = {(a['device'], a['category'], a['seq'], a['sha256']): a for a in anchors}
    anchors = list(unique.values())
    times = [a['observed_at'] for a in anchors]
    skew = max(times)-min(times) if times else None
    state = ('receipt_coverage_incomplete' if missing or not anchors else
             'observation_skew_exceeded' if skew > MAX_PATH_SKEW else 'bounded_retained_receipts_not_atomic')
    return dict(state=state, observation_skew=skew, max_review_skew=MAX_PATH_SKEW,
                site=graph.get('site',''), generation=graph.get('generation',''), instance=graph.get('instance',''),
                receipts=anchors, cef_tuple_coobservations=cef_matches, hardware_fib='unverified', packet_forwarding='unverified',
                route_leak='unverified', ecmp_selection='unverified')


def _items(graph):
    """Do not compare historical identity inferred from names or live inventory."""
    out = defaultdict(list)
    for row in graph['routes']:
        key = ('routes', row['device'], row.get('context_name',''), row.get('vrf_label',''), row['index'])
        out[key].append(row)
    for row in graph['edges']:
        # These are reported graph observations, not durable physical links.
        key = (row['protocol'], row['source'], str(row['local_port']), str(row['remote_identity']),
               str(row['remote_port']), str(row['vlan']))
        out[key].append(row)
    return out


def _view(nodes, key):
    node = nodes.get(key[1], {})
    if key[0] == 'routes':
        views = [v for v in node.get('route_views', []) if v['scope'].get('context_name','')==key[2]
                 and v['scope'].get('vrf_label','')==key[3]]
        return views[0] if len(views)==1 else {}
    return node.get('observations', {}).get(key[0], {})


def _same_reported_identity(nodes1,nodes2,device,r1,r2,max_age):
    from .historical_topology import valid_mac
    a,b=nodes1.get(device,{}),nodes2.get(device,{})
    x,y=a.get('identity',{}),b.get('identity',{})
    mac=valid_mac(x.get('chassis_mac'))
    if not mac or mac!=valid_mac(y.get('chassis_mac')):
        return False
    if x.get('chassis_serial') and y.get('chassis_serial') and x['chassis_serial']!=y['chassis_serial']:
        return False
    i1=a.get('observations',{}).get('identity',{}).get('receipt')
    i2=b.get('observations',{}).get('identity',{}).get('receipt')
    return bool(i1 and i2 and i1['job_key']==i2['job_key'] and
                0<=r1['observed_at']-i1['observed_at']<=max_age and
                0<=r2['observed_at']-i2['observed_at']<=max_age and
                all(sum(valid_mac(n.get('identity',{}).get('chassis_mac'))==mac for n in nodes.values())==1
                    for nodes in (nodes1,nodes2)))


def _same_membership(before,after,device):
    rosters=[g.get('roster',{}) for g in (before,after)]
    known=[r.get('state')=='administrative_checkpoint' for r in rosters]
    if not any(known):
        return True  # archived report comparison only; not a membership proof
    if not all(known):
        return False
    members=[next((m for m in r['members'] if m['name']==device),None) for r in rosters]
    return bool(all(r.get('enabled') for r in rosters) and all(m and m.get('enabled') for m in members)
                and members[0]['member_since']==members[1]['member_since'])


def compare_graphs(before, after):
    """Compare two retained cutoffs without asserting removal or continuity."""
    result=dict(state='unavailable', before=before['as_of'], after=after['as_of'], events=[],
                authority='retained_observation_comparison_not_physical_lifecycle')
    if before['as_of']>=after['as_of']:
        raise ValueError('Historical cutoffs must be strictly increasing')
    if before['state']!='available' or after['state']!='available':
        return result
    if any(before.get(k)!=after.get(k) for k in ('site','generation','instance','max_age')):
        result['state']='scope_or_epoch_changed';return result
    left,right=_items(before),_items(after)
    if len(set(left)|set(right))>MAX_EVENTS:
        result['state']='budget_exceeded';return result
    nodes1={n['device']:n for n in before['nodes']};nodes2={n['device']:n for n in after['nodes']}
    for key in sorted(set(left)|set(right)):
        a,b=left.get(key,[]),right.get(key,[])
        v1,v2=_view(nodes1,key),_view(nodes2,key)
        r1,r2=v1.get('receipt'),v2.get('receipt')
        comparable=(r1 and r2 and r1['job_key']==r2['job_key'] and
                    v1.get('state')==v2.get('state')=='observed' and
                    _same_reported_identity(nodes1,nodes2,key[1],r1,r2,before['max_age'])
                    and _same_membership(before,after,key[1]))
        comparable = comparable and (r1==r2 or (r1['observed_at']<r2['observed_at'] and r1['seq']<r2['seq']))
        # Positive-only rows may be compared as reports, but never as full absence evidence.
        comparable = comparable and (bool(a) and bool(b) or
                      all(v.get('coverage_scope')!='positive_resources_only' for v in (v1,v2)))
        if len(a)>1 or len(b)>1:
            state='ambiguous_resource'
        elif not comparable:
            state='comparison_unknown'
        elif r1==r2:
            state='same_retained_receipt'
        elif not a:
            state='observed_only_at_later_cutoff'
        elif not b:
            state='not_reobserved_at_later_cutoff'
        else:
            fields=('ifindex','type','protocol','status','metrics') if key[0]=='routes' else ('target','state','remote_name')
            state='reported_fields_changed' if any(a[0].get(k)!=b[0].get(k) for k in fields) else 'matching_reported_observations'
        result['events'].append(dict(resource=list(key),state=state,before_receipt=r1,after_receipt=r2,
                                     before_present=bool(a),after_present=bool(b)))
    result['state']='compared_retained_observations'
    return result


@atomic_read
def compare_at(manager, site, earlier, later, max_age):
    """Both cutoffs read under one existing coherent database snapshot."""
    from .historical_topology import graph
    if earlier>=later:
        raise ValueError('Historical cutoffs must be strictly increasing')
    before=graph(manager,site,earlier,max_age)
    after=graph(manager,site,later,max_age)
    return after, compare_graphs(before,after)
