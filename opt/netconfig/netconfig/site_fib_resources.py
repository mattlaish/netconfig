"""Vendor-specific bounded FIB statistics and hardware capacity observations.

These are aggregate counters/gauges, not per-prefix ASIC installation proof.
Never sum shared resources, infer VRF-specific hardware capacity, or derive
packet-path/ECMP truth. Fixed read-only OIDs; independent table failure.
"""
import re
from . import snmp, site_snmp_quality as quality
from .site_vendor_fib import cisco_oid

MAX_ROWS = 32
CISCO = 'cisco_fib_tcam_v1'
ARISTA_FIB = 'arista_fib_summary_v1'
ARISTA_HW = 'arista_hardware_capacity_v1'
TABLES = {
    CISCO: ('1.3.6.1.4.1.9.9.663.1.1.2.2.1', {2: 'used', 3: 'total'}),
    ARISTA_FIB: ('1.3.6.1.4.1.30065.3.23.1.1.1', {2: 'active_routes'}),
    ARISTA_HW: ('1.3.6.1.4.1.30065.3.22.1.1.1', {4: 'in_use', 5: 'free', 6: 'committed', 7: 'max_entries'}),
}
VENDORS = {'cisco': (CISCO,), 'arista': (ARISTA_FIB, ARISTA_HW)}


def vendor(value):
    if cisco_oid(value):
        return 'cisco'
    if isinstance(value, str) and re.fullmatch(r'\.?1\.3\.6\.1\.4\.1\.30065(?:\.(?:0|[1-9][0-9]{0,9})){1,32}', value) and all(int(v)<=2**32-1 for v in value.lstrip('.').split('.')):
        return 'arista'
    return None


def parse_index(adapter, index):
    if not isinstance(index, str) or len(index)>440 or not re.fullmatch(r'(?:0|[1-9][0-9]{0,9})(?:\.(?:0|[1-9][0-9]{0,9}))*', index):
        raise ValueError('Invalid resource index')
    p = list(map(int, index.split('.')))
    if adapter == CISCO and len(p)==2 and 1<=p[0]<2**31 and 1<=p[1]<=14:
        return dict(module_index=p[0], protocol=p[1])
    if adapter == ARISTA_FIB and p in ([1], [2]):
        return dict(address_family=p[0])
    if adapter == ARISTA_HW:
        out = {}
        for name in ('resource_hex', 'feature_hex', 'forwarding_element_hex'):
            if not p or not 0<=p[0]<=35 or len(p)<p[0]+1:
                raise ValueError('Invalid Arista resource index length')
            n=p.pop(0)
            data,p=p[:n],p[n:]
            if any(v>255 for v in data):
                raise ValueError('Invalid resource octet')
            out[name]=bytes(data).hex()
        if not p and out['resource_hex']:
            return out
    raise ValueError('Invalid resource index components')


def validate(proof, expected_vendor=None):
    if not isinstance(proof, dict) or set(proof)!={'vendor','sysobjectid','tables'} or not isinstance(proof['vendor'],str) or proof['vendor'] not in VENDORS:
        raise ValueError('Invalid FIB resource proof')
    v=proof['vendor']
    if expected_vendor is not None and v!=expected_vendor:
        raise ValueError('FIB resource vendor differs from assignment')
    tables=proof['tables']
    if not isinstance(tables,list) or len(tables)!=len(VENDORS[v]):
        raise ValueError('Invalid FIB resource table set')
    observed=False
    for adapter, table in zip(VENDORS[v], tables, strict=False):
        if not isinstance(table,dict) or set(table)!={'adapter','state','rows'} or table['adapter']!=adapter:
            raise ValueError('Invalid resource table')
        rows=table['rows']
        if not isinstance(rows,list) or len(rows)>MAX_ROWS:
            raise ValueError('Invalid resource row budget')
        if table['state']=='unavailable' and not rows:
            continue
        if table['state']!='observed' or not rows:
            raise ValueError('Invalid resource state')
        observed=True
        seen=set()
        for row in rows:
            if not isinstance(row,dict):
                raise ValueError('Invalid resource row')
            parsed=parse_index(adapter,row.get('index'))
            fields=TABLES[adapter][1].values()
            if set(row)!={'index',*parsed,*fields} or row['index'] in seen or any(type(row[k]) is not type(val) or row[k]!=val for k,val in parsed.items()):
                raise ValueError('Conflicting resource index')
            seen.add(row['index'])
            if any(type(row[k]) is not int or not 0<=row[k]<2**32 for k in fields):
                raise ValueError('Invalid resource value')
    if (observed and vendor(proof['sysobjectid'])!=v) or (not observed and proof['sysobjectid']!=''):
        raise ValueError('Invalid resource identity')
    return proof


def collect(host, kwargs, walk, expected_vendor):
    proof=dict(vendor=expected_vendor,sysobjectid='',tables=[dict(adapter=a,state='unavailable',rows=[]) for a in VENDORS[expected_vendor]])
    errors=(ValueError,TypeError,KeyError,OverflowError,snmp.SNMPError,OSError)
    try:
        oid=snmp.SYS['sysObjectID']
        pairs=snmp.get_oids(host,[oid],**kwargs)
        if len(pairs)!=1 or pairs[0][0].lstrip('.')!=oid.lstrip('.') or vendor(pairs[0][1])!=expected_vendor:
            for adapter in VENDORS[expected_vendor]:
                quality.record(adapter,'missing_identity',replace=True)
            return proof
        identity=pairs[0][1]
    except errors as exc:
        for adapter in VENDORS[expected_vendor]:
            quality.record(adapter,quality.failure_reason(exc),replace=True)
        return proof
    for table in proof['tables']:
        adapter=table['adapter']
        base, spec=TABLES[adapter]
        try:
            columns={}
            for col,name in spec.items():
                root=f'{base}.{col}'
                values={}
                for key,value in walk(host,root,MAX_ROWS,kwargs,raw_values=True,**({"extended_index":True} if adapter==ARISTA_HW else {})):
                    if not key.startswith(root+'.') or type(value) is not int or not 0<=value<2**32:
                        raise ValueError('Invalid resource column')
                    idx=key[len(root)+1:]
                    parse_index(adapter,idx)
                    if idx in values:
                        raise ValueError('Duplicate resource column')
                    values[idx]=value
                columns[name]=values
            indexes=set(next(iter(columns.values())))
            if not indexes or len(indexes)>MAX_ROWS or any(set(c)!=indexes for c in columns.values()):
                quality.record(adapter,'empty_unproven' if not any(columns.values()) else 'invalid_or_incomplete',replace=True)
                continue
            table.update(state='observed',rows=[dict(index=i,**parse_index(adapter,i),**{k:c[i] for k,c in columns.items()}) for i in sorted(indexes)])
        except errors as exc:
            quality.record(adapter,quality.failure_reason(exc),replace=True)
            continue
    if any(t['state']=='observed' for t in proof['tables']):
        proof['sysobjectid']=identity
    return validate(proof,expected_vendor)
