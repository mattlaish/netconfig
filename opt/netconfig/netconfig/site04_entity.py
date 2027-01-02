"""Bounded ENTITY-MIB reported component history, not hardware removal authority."""
import json
import re
from collections import Counter
from . import snmp, topology, site_snmp_quality as quality
from . import site04_adjacency as shared, site04_route_complete as boundary
from . import site04_disappearance as identity, site04_vendor_identity as vendor

FLAG = 'entity_lifecycle'
FIELD = 'entity_component_evidence'
ENV = 'NETCONFIG_SITE04_ENTITY_LIFECYCLE'
UUID_FLAG = 'entity_uuid'
UUID_ENV = 'NETCONFIG_SITE04_ENTITY_UUID'
UUID_FIELD = 'uuid_evidence'
ROOT = '1.3.6.1.2.1.47.1.1.1.1'
COLUMNS = dict(topology.ENTITY_COLUMNS, parent='.'+ROOT+'.4', position='.'+ROOT+'.6', manufacturer='.'+ROOT+'.12', fru='.'+ROOT+'.16')
LAST_CHANGE = '.1.3.6.1.2.1.47.1.4.1.0'
UUID_ROOT = ROOT + '.19'  # RFC 6933 entPhysicalUUID (UUIDorZero)
LIMIT = 128
LIVE_DISPOSITIONS = frozenset({'live','identity_resource_only'})
CLASS_LABELS = {1:'other',2:'unknown',3:'chassis',4:'backplane',5:'container',6:'power supply',7:'fan',8:'sensor',9:'module',10:'port',11:'stack',12:'CPU',13:'energy object',14:'battery'}


def validate_job(job):
    if UUID_FLAG in job and (job[UUID_FLAG] is not True or job.get(FLAG) is not True):
        raise ValueError('ENTITY UUID requires negotiated authenticated lifecycle assignment')
    if FLAG in job and (job[FLAG] is not True or job.get('target')!='identity'
            or job.get(vendor.FLAG) is not True or job.get('chunked') is not True
            or job.get('version')!='v3' or 'route_scope' in job
            or not snmp.V3Params(**job['credential']).auth_proto):
        raise ValueError('ENTITY lifecycle requires authenticated positive identity assignment')


def _decode(name, val):
    if name=='position':
        if not isinstance(val,list) or len(val)!=2 or val[0]!='int' or type(val[1]) is not int or not -1<=val[1]<2**31:
            raise ValueError('Invalid parent relative position')
        return val[1]
    v=shared._value(val)
    if name in {'parent','class','fru'}:
        if type(v) is not int or (name=='parent' and not 0<=v<2**31) or (name=='class' and not 1<=v<=14) or (name=='fru' and v not in (1,2)):
            raise ValueError('Invalid ENTITY numeric field')
    elif not isinstance(v,bytes) or len(v)>255:
        raise ValueError('Invalid ENTITY string')
    return v


def _rows(columns):
    if not isinstance(columns,dict) or set(columns)!=set(COLUMNS):
        raise ValueError('Incomplete ENTITY columns')
    out={}; indices=None
    for name in COLUMNS:
        values=columns[name]
        if not isinstance(values,list) or not 1<=len(values)<=LIMIT:
            raise ValueError('Missing or oversized ENTITY column')
        seen=set(); previous=0
        for item in values:
            if not isinstance(item,list) or len(item)!=2:
                raise ValueError('Invalid ENTITY row')
            idx,val=item
            if not isinstance(idx,str) or not re.fullmatch('[1-9][0-9]{0,9}',idx) or not previous<int(idx)<2**31:
                raise ValueError('Invalid or duplicate ENTITY index')
            previous=int(idx); seen.add(idx)
            out.setdefault(idx,{})[name]=_decode(name,val)
        if indices is not None and seen!=indices:
            raise ValueError('Incomplete ENTITY row join')
        indices=seen
    for idx,r in out.items():
        parent=str(r['parent']); chain={idx}
        while parent!='0':
            if parent in chain or parent not in out:
                raise ValueError('Orphan or cyclic ENTITY hierarchy')
            chain.add(parent); parent=str(out[parent]['parent'])
    return out


def _uuid_values(proof, indices):
    """Validate an independently repeated, complete visible UUID column.

    RFC 6933 UUIDorZero is an octet string, not a display string. Neither
    zero-length nor nil UUID can establish a reported identity. A duplicate
    identifier remains ambiguous, including across distinct component classes.
    """
    import uuid
    if not isinstance(proof, dict) or set(proof) != {'rows', 'boundaries'}:
        raise ValueError('Invalid ENTITY UUID evidence')
    rows = proof['rows']; bounds = proof['boundaries']
    if not isinstance(rows, list) or len(rows) != len(indices) or not 1 <= len(rows) <= LIMIT:
        raise ValueError('Incomplete ENTITY UUID column')
    values = {}; previous = 0
    for item in rows:
        if not isinstance(item, list) or len(item) != 2:
            raise ValueError('Invalid ENTITY UUID row')
        idx, encoded = item
        if (not isinstance(idx, str) or idx not in indices or not re.fullmatch('[1-9][0-9]{0,9}', idx)
                or not previous < int(idx) < 2**31):
            raise ValueError('Invalid ENTITY UUID index')
        previous = int(idx)
        val = shared._value(encoded)
        if not isinstance(val, bytes) or len(val) not in (0, 16):
            raise ValueError('Invalid ENTITY UUIDorZero encoding')
        values[idx] = str(uuid.UUID(bytes=val)) if len(val) == 16 and any(val) else None
    if not isinstance(bounds, list) or len(bounds) != 2:
        raise ValueError('Missing ENTITY UUID boundaries')
    for end in bounds:
        boundary._outside(UUID_ROOT, UUID_ROOT+'.'+rows[-1][0], end)
    return values


def reported_uuids(proof, rows):
    """Observation-local reported IDs only. No physical or global merge authority."""
    if UUID_FIELD not in proof:
        return {idx: dict(reported_uuid=None, reported_uuid_state='not_collected_or_unproven') for idx in rows}
    values = _uuid_values(proof[UUID_FIELD], rows)
    counts = Counter(values.values())
    return {idx: dict(reported_uuid=value if value is not None and counts[value] == 1 else None,
                      reported_uuid_state='reported_unique_in_view' if value is not None and counts[value] == 1
                      else 'ambiguous_duplicate' if value is not None else 'unknown_not_reported')
            for idx, value in values.items()}


def validate(row):
    p=row[FIELD]
    if row.get('target')!='identity' or row.get('status')!='observed' or row.get('positive_only') is not True or not isinstance(p,dict) or set(p)-{UUID_FIELD}!={'identity','uptime_before','uptime_after','last_change','columns','boundaries'}:
        raise ValueError('Invalid ENTITY evidence envelope')
    ident=p['identity']
    if (not isinstance(ident,dict) or set(ident)!={'engine','boots'} or not isinstance(ident['engine'],str)
            or not re.fullmatch('[0-9a-f]{64}',ident['engine']) or type(ident['boots']) is not int or not 1<=ident['boots']<2147483647
            or not all(quality.uint(p[k]) for k in ('uptime_before','uptime_after','last_change'))
            or not p['last_change']<=p['uptime_before']<=p['uptime_after']):
        raise ValueError('Invalid ENTITY epoch bracket')
    rows=_rows(p['columns']); bs=p['boundaries']
    if UUID_FIELD in p:
        _uuid_values(p[UUID_FIELD], rows)
    if not isinstance(bs,list) or len(bs)!=2 or any(not isinstance(b,dict) or set(b)!=set(COLUMNS) for b in bs):
        raise ValueError('Missing ENTITY boundaries')
    for b in bs:
        for name,base in COLUMNS.items():
            root=base.lstrip('.'); boundary._outside(root,root+'.'+p['columns'][name][-1][0],b[name])
    # Bind the new typed evidence to the existing admitted base ENTITY columns.
    # LLDP scalar gaps do not by themselves invalidate an independent ENTITY view.
    diag=quality.decode(row['detail']); tables=diag.get('tables',{})
    if (diag.get('resources_truncated') or any(x[0]=='entity_physical' for x in diag.get('resources',[]))
            or (tables and tables.get('entity_physical')!='walk_values_returned')):
        raise ValueError('Incomplete base ENTITY coverage')
    formatted=[[base.lstrip('.')+'.'+idx,snmp._fmt_value(r[name])] for idx,r in rows.items() for name,base in topology.ENTITY_COLUMNS.items()]
    if sorted(formatted)!=sorted(row['evidence']['entity']):
        raise ValueError('ENTITY view differs from admitted base')
    return p,rows


def _sample(job,kwargs):
    cols={}; ends={}
    for name,base in COLUMNS.items():
        root=base.lstrip('.'); cursor=root; values=[]
        for _ in range(LIMIT+1):
            oid,value=boundary._next(job,kwargs,cursor)
            if not oid.startswith(root+'.'):
                boundary._outside(root,cursor,oid); ends[name]=oid; break
            if len(values)>=LIMIT:
                raise ValueError('ENTITY scan budget exceeded')
            typed=['int',value] if name=='position' and type(value) is int else shared._typed(value)
            values.append([oid[len(root)+1:],typed]); cursor=oid
        else:
            raise ValueError('ENTITY scan incomplete')
        cols[name]=values
    _rows(cols)
    return cols,ends


def _uuid_sample(job, kwargs, indices):
    cursor = UUID_ROOT; rows = []
    for _ in range(LIMIT+1):
        oid, value = boundary._next(job, kwargs, cursor)
        if not oid.startswith(UUID_ROOT+'.'):
            proof = dict(rows=rows, boundaries=[oid, oid])
            _uuid_values(proof, indices)
            return rows, oid
        if len(rows) >= LIMIT:
            raise ValueError('ENTITY UUID scan budget exceeded')
        rows.append([oid[len(UUID_ROOT)+1:], shared._typed(value)])
        cursor = oid
    raise ValueError('ENTITY UUID scan incomplete')


def _optional_uuid_sample(job, kwargs, columns):
    if job.get(UUID_FLAG) is not True:
        return None
    try:
        return _uuid_sample(job, kwargs, _rows(columns))
    except shared.FAILURES:
        return None  # never discard independently valid base component evidence


def _last_change(job,kwargs):
    v=identity._exact_get(job['host'],[LAST_CHANGE],kwargs)[0]
    if not quality.uint(v):
        raise ValueError('Invalid entLastChangeTime')
    return v


def collect(job, collect_quality):
    from . import site_snmp
    kwargs=site_snmp._collection_kwargs(job)
    with snmp.strict_walks():
        try:
            ident,up1=identity.identity_sample(job,kwargs); change=_last_change(job,kwargs)
        except shared.FAILURES:
            return collect_quality(job,kwargs)
        rows=collect_quality(job,kwargs)
        if rows[0]['status']!='observed':
            return rows
        try:
            first,b1=_sample(job,kwargs); uuid1=_optional_uuid_sample(job,kwargs,first)
            second,b2=_sample(job,kwargs); uuid2=_optional_uuid_sample(job,kwargs,second)
            end_change=_last_change(job,kwargs); after,up2=identity.identity_sample(job,kwargs)
            if first!=second or ident!=after or change!=end_change or not change<=up1<=up2:
                return rows
            report=dict(identity=ident,uptime_before=up1,uptime_after=up2,last_change=change,columns=first,boundaries=[b1,b2])
            if uuid1 is not None and uuid2 is not None and uuid1[0]==uuid2[0]:
                report[UUID_FIELD]=dict(rows=uuid1[0],boundaries=[uuid1[1],uuid2[1]])
            return site_snmp.validate_result(job,[dict(rows[0],**{FIELD:report})])
        except shared.FAILURES:
            return rows


# Reported values are mutable and can be duplicated or administratively set.
# A unique token is a conservative comparison candidate, never a hardware UID.
def _token(r):
    fields=tuple(r[k] for k in ('manufacturer','model','serial'))
    if any(not x.strip() or x.strip().lower() in {b'unknown',b'n/a',b'none',b'0',b'not available'} or not any(x) for x in fields):
        return None
    return (r['class'],*fields)


def _tokens(rows):
    keys={idx:_token(r) for idx,r in rows.items()}; counts=Counter(keys.values())
    return {idx:k if k is not None and counts[k]==1 else None for idx,k in keys.items()}


def _slot(idx, rows, tokens, sibling_counts):
    r=rows[idx]; pos=r['position']; parent=str(r['parent']); chain=[]
    if parent=='0' or pos<0 or sibling_counts[(r['parent'],r['class'],pos)]!=1:
        return None
    # Slot identity is scoped by all uniquely reported ancestors and their positions.
    while parent!='0':
        p=rows[parent]; t=tokens[parent]
        if t is None or (p['parent'] and (p['position']<0 or sibling_counts[(p['parent'],p['class'],p['position'])]!=1)):
            return None
        chain.append((t,p['position'])); parent=str(p['parent'])
    return tuple(reversed(chain)),r['class'],pos


def _unique_slots(rows,tokens):
    siblings=Counter((r['parent'],r['class'],r['position']) for r in rows.values())
    slots={idx:_slot(idx,rows,tokens,siblings) for idx in rows}; counts=Counter(slots.values())
    return {idx:s if s is not None and counts[s]==1 else None for idx,s in slots.items()}


def compare(prior,current):
    a,old=validate(prior); b,new=validate(current)
    if a['identity']!=b['identity'] or a['uptime_after']>b['uptime_before'] or a['last_change']>b['last_change']:
        return []
    if old!=new and (b['last_change']<=a['last_change'] or b['last_change']<a['uptime_after']):
        return []
    ot,nt=_tokens(old),_tokens(new); os,ns=_unique_slots(old,ot),_unique_slots(new,nt)
    new_keys={v:i for i,v in nt.items() if v is not None}
    new_slots={v:i for i,v in ns.items() if v is not None}; events=[]
    old_reported={_token(r) for r in old.values()}; new_reported={_token(r) for r in new.values()}
    for idx,r in old.items():
        key=ot[idx]; slot=os[idx]; dest=new_keys.get(key) if key else None
        if key is None:
            state='reported_identity_unproven'
        elif dest is not None:
            if r['parent']==0 and new[dest]['parent']==0:
                state='reported_identity_reobserved' if idx==dest else 'reported_identity_reindexed'
            elif slot is not None and slot==ns[dest]:
                state='reported_identity_reobserved' if idx==dest else 'reported_identity_reindexed'
            else:
                state='reported_identity_location_changed_or_unknown'
        elif slot is not None and slot in new_slots:
            dest=new_slots[slot]; other=nt[dest]
            state='reported_identity_changed_at_slot' if other is not None and other not in old_reported and key not in new_reported else 'slot_identity_changed_or_unknown'
        else:
            state='not_reobserved_identity_unknown'
        events.append(dict(prior_index=idx,current_index=dest,component_class=r['class'],state=state))
    return events


def historical_view(conn,record,cutoff):
    try:
        p,components=validate(record['body'][0])
        if record['disposition'] not in LIVE_DISPOSITIONS:
            return None
        args=(record['site'],record['generation'],record['instance'],record['device'],record['category'],record['observed_at'],cutoff)
        rows=conn.execute('SELECT body,observed_at,seq,disposition,job_key FROM site_snmp_history WHERE site=? AND generation=? AND instance=? AND device=? AND category=? AND observed_at<=? AND observed_at>=? ORDER BY observed_at DESC,seq DESC LIMIT 3',args).fetchall()
        if not rows or rows[0]['seq']!=record['seq']:
            return None
        uuids=reported_uuids(p,components)
        view=dict(prior_seq=None,components=[dict(index=i,parent=str(r['parent']),position=r['position'],component_class=r['class'],class_label=CLASS_LABELS[r['class']],fru=r['fru'],**uuids[i]) for i,r in components.items()],events=[])
        if len(rows)<2 or not shared._adjacent(conn,args,rows[1],rows[0],dispositions=LIVE_DISPOSITIONS) or (len(rows)>2 and rows[2]['observed_at']==rows[1]['observed_at']):
            return view
        prior=json.loads(rows[1]['body'])[0]
        if FIELD not in prior:
            return view
        events=compare(prior,record['body'][0])
        if events:
            view.update(prior_seq=rows[1]['seq'],events=events)
        return view
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError):
        return None
