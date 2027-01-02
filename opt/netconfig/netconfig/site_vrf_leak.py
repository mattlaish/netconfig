"""Bounded VRF comparison and offline NX-OS next-hop VRF report analysis.

No native-name inference, persisted mapping, admission, SSH, or forwarding claim.
An explicit caller mapping is a hypothesis, never a historical Vault record.
"""
import hashlib
import ipaddress
import re
from .site_route_evidence import historical_path, mapped_scope

MAX_BYTES = 65536
MAX_ROWS = 32
MAX_SKEW = 60
MAX_RESOLUTION_HOPS = 8
NAME = r'[A-Za-z0-9_.:-]{1,64}'
LEGEND = ("'*' denotes best ucast next-hop", "'**' denotes best mcast next-hop",
          "'[x/y]' denotes [preference/metric]", "'%<string>' in via output denotes VRF <string>")
ROW = re.compile(r'\*via ([0-9.]+)%('+NAME+r'), ([A-Za-z][A-Za-z0-9/.-]{0,63}), '
                 r'\[([0-9]{1,3})/([0-9]{1,10})\], ([0-9]{2}:[0-9]{2}:[0-9]{2}), '
                 r'(bgp-[0-9]{1,10}), (internal|external)(?:, tag ([0-9]{1,10}))?,?')


def decode(raw, *, prefix, importing_vrf):
    """One exact IPv4 prefix, documented NX-OS best BGP next-hop VRF rows.

    A referenced next-hop VRF is NOT proof of the original exporter or a
    particular RT import. The raw text is unauthenticated and undated.
    """
    if not isinstance(raw, bytes) or not 0 < len(raw) <= MAX_BYTES:
        raise ValueError('Invalid report size')
    if any(b not in (9,10,13) and not 32 <= b <= 126 for b in raw):
        raise ValueError('Invalid report character')
    if not isinstance(prefix,str) or len(prefix)>32 or str(ipaddress.IPv4Network(prefix,strict=True))!=prefix:
        raise ValueError('Invalid exact IPv4 prefix')
    if not isinstance(importing_vrf,str) or not re.fullmatch(NAME,importing_vrf):
        raise ValueError('Invalid native VRF')
    text=raw.decode('ascii').replace('\r\n','\n')
    if '\r' in text:
        raise ValueError('Invalid line ending')
    lines=[s.strip() for s in text.split('\n') if s.strip()]
    if len(lines)<7 or lines[0]!=f'IP Route Table for VRF "{importing_vrf}"' or tuple(lines[1:5])!=LEGEND:
        raise ValueError('Unsupported VRF report header')
    header=re.fullmatch(re.escape(prefix)+r', ubest/mbest: ([1-9][0-9]{0,2})/0',lines[5])
    if not header or not 1<=int(header[1])<=MAX_ROWS or len(lines)!=6+int(header[1]):
        raise ValueError('Incomplete or unsupported route report')
    rows=[]; seen=set()
    for line in lines[6:]:
        match=ROW.fullmatch(line)
        if not match:
            raise ValueError('Unsupported next-hop row')
        hop,vrf,interface,pref,metric,age,protocol,kind,tag=match.groups()
        address=ipaddress.IPv4Address(hop)
        if str(address)!=hop or address.is_unspecified or address.is_multicast or vrf==importing_vrf:
            raise ValueError('Invalid cross-VRF next hop')
        if int(pref)>255 or int(metric)>2**32-1 or int(protocol[4:])>2**32-1 or (tag is not None and int(tag)>2**32-1):
            raise ValueError('Invalid route integer')
        if any(int(v)>59 for v in age.split(':')[1:]):
            raise ValueError('Invalid route age')
        key=(hop,vrf,interface)
        if key in seen:
            raise ValueError('Duplicate next hop')
        seen.add(key)
        rows.append(dict(next_hop=hop,next_hop_native_vrf=vrf,interface=interface,preference=int(pref),metric=int(metric),age=age,protocol=protocol,path_kind=kind,tag=None if tag is None else int(tag)))
    return dict(adapter='cisco_nxos_vrf_next_hop_offline_v1',prefix=prefix,importing_native_vrf=importing_vrf,rows=rows,sha256=hashlib.sha256(raw).hexdigest(),source_authentication='not_verified',observation_time='not_verified',import_origin='unverified',hardware_fib='unverified',packet_forwarding='unverified')


def compare(graph, device, destination, ingress_context, peer_context):
    """Read-only pair of historical L3 reconstructions; never splice paths.

    Caller explicitly chooses distinct named contexts on ONE archived device.
    Exact longest-prefix coexistence is not evidence of route leaking.
    """
    if not isinstance(device,str) or not device or len(device)>128:
        raise ValueError('Invalid archived device')
    for ctx in (ingress_context,peer_context):
        mapped_scope(ctx,'comparison')
    if ingress_context==peer_context:
        raise ValueError('Distinct contexts required')
    address=ipaddress.ip_address(destination)
    result=dict(state='unavailable',device=device,destination=str(address),ingress_context=ingress_context,peer_context=peer_context,import_origin='unverified',packet_forwarding='unverified',prefix='',paths=[],observation_skew=None)
    if graph['state']!='available':
        result['state']=graph['state']; return result
    node=next((n for n in graph['nodes'] if n['device']==device),{})
    views=[]; selected=[]
    for ctx in (ingress_context,peer_context):
        matches=[v for v in node.get('route_views',[]) if v['scope'].get('context_name')==ctx]
        if len(matches)!=1 or matches[0]['state']!='observed':
            result['state']='view_unavailable';return result
        v=matches[0];views.append(v)
        rows=[]
        for row in graph['routes']:
            if row['device']!=device or row.get('context_name')!=ctx or row['observed_at']!=v['observed_at']:
                continue
            net=ipaddress.ip_network(row['destination_prefix'])
            if net.version==address.version and address in net:
                rows.append((net.prefixlen,row))
        if not rows:
            result['state']='no_matching_route_in_view';return result
        longest=max(n for n,r in rows)
        selected.append([r for n,r in rows if n==longest])
    skew=abs(views[0]['observed_at']-views[1]['observed_at']);result['observation_skew']=skew
    if skew>MAX_SKEW:
        result['state']='observation_skew_exceeded';return result
    if selected[0][0]['destination_prefix']!=selected[1][0]['destination_prefix']:
        result['state']='different_longest_prefix';return result
    result['prefix']=selected[0][0]['destination_prefix']
    paths=[historical_path(graph,device,str(address),ctx) for ctx in (ingress_context,peer_context)]
    if any(p['candidate_coverage']=='budget_exceeded' for p in paths):
        result['state']='budget_exceeded';return result
    result.update(state='coobserved_prefix_not_leak_proof',paths=paths,archive_scope={k:graph[k] for k in ('site','generation','instance','as_of','max_age')},observations=[dict(context_name=ctx,observed_at=v['observed_at'],seq=v.get('seq'),receipt=v.get('receipt'),rows=[r['index'] for r in rows]) for ctx,v,rows in zip((ingress_context,peer_context),views,selected, strict=False)])
    result['reported_rt_policy_evidence']=[r for r in graph.get('route_policy_matches',[])
        if r['device']==device and any(o['receipt'] is not None and r.get('receipt')==o['receipt']
                                      and r['context_name']==o['context_name'] for o in result['observations'])]
    result['rt_native_mapping']='unverified'
    return result


def correlate_report(graph, raw, *, prefix, importing_vrf, next_hop_vrf, device, destination, ingress_context, peer_context):
    """Compare an untrusted report with two explicitly bound archive views.

    Neither caller native names nor input report identity/time are attested.
    Only exact prefix and hop corroboration are returned; no path stitching.
    """
    report=decode(raw,prefix=prefix,importing_vrf=importing_vrf)
    if not isinstance(next_hop_vrf,str) or not re.fullmatch(NAME,next_hop_vrf) or importing_vrf==next_hop_vrf:
        raise ValueError('Invalid explicit peer native VRF')
    result=compare(graph,device,destination,ingress_context,peer_context)
    result['report']=report
    result['mapping_authentication']='caller_supplied_not_verified'
    result['report_correlation']='not_corroborated'
    result['explicit_native_mapping']={ingress_context:importing_vrf,peer_context:next_hop_vrf}
    result['next_hop_resolution_candidates']=[]
    result['resolution_coverage']='not_evaluated'
    if result['state']!='coobserved_prefix_not_leak_proof' or result['prefix']!=prefix:
        return result
    if any(row['next_hop_native_vrf']!=next_hop_vrf for row in report['rows']):
        return result
    # Match all reported next hops against both archived exact prefix row sets.
    hops={r['next_hop'] for r in report['rows']}
    for ctx in (ingress_context,peer_context):
        observation=next(o for o in result['observations'] if o['context_name']==ctx)
        rows=[r for r in graph['routes'] if r['device']==device and r.get('context_name')==ctx and r['observed_at']==observation['observed_at'] and r['index'] in observation['rows']]
        if any(r['type']!=4 for r in rows) or {r['next_hop'] for r in rows}!=hops:
            return result
    result['report_correlation']='matching_prefix_and_next_hops_untrusted_report'
    # A next-hop VRF reference concerns resolution of the NEXT HOP, not a
    # fresh destination lookup after a proven packet/VRF transition. Keep
    # this hypothetical leg separate from the two destination paths.
    if len(hops)>MAX_RESOLUTION_HOPS:
        result['resolution_coverage']='budget_exceeded';return result
    legs=[]; count=0
    for hop in sorted(hops):
        p=historical_path(graph,device,hop,peer_context)
        count+=len(p['candidate_paths'])
        if p['candidate_coverage']=='budget_exceeded' or count>32:
            result['resolution_coverage']='budget_exceeded';return result
        legs.append(dict(state='untrusted_report_next_hop_vrf_hypothesis',device=device,from_context=ingress_context,to_context=peer_context,next_hop=hop,referenced_native_vrf=next_hop_vrf,path=p))
    result['next_hop_resolution_candidates']=legs
    result['resolution_coverage']='hypothetical_next_hop_lookup_not_packet_path'
    return result


def main():
    import argparse
    import json
    import sys
    parser=argparse.ArgumentParser(description='Decode an unauthenticated NX-OS IPv4 next-hop VRF report; no device access or import')
    parser.add_argument('--prefix',required=True)
    parser.add_argument('--importing-vrf',required=True)
    args=parser.parse_args()
    try:
        report=decode(sys.stdin.buffer.read(MAX_BYTES+1),prefix=args.prefix,importing_vrf=args.importing_vrf)
    except ValueError as exc:
        parser.exit(2,f'Invalid report: {exc}\n')
    print(json.dumps(report,sort_keys=True))


if __name__=='__main__':
    main()
