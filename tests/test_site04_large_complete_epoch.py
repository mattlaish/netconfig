"""Large exposed route completeness, mixed proof epochs and Junos profile.

Wire responses are synthetic; admission, retained inventory, channels and
historical queries use the actual local SQLite implementation.
"""
import bisect
import copy
import hashlib
import time
from pathlib import Path

import pytest
from netconfig import (site_route_evidence as route, site04_route_complete as complete,
                       site04_route_withdrawal as withdrawal, site04_durable_inventory as inv,
                       site04_route_projection as projection, site04_disappearance as disappearance,
                       site04_neighbor_negative as neighbor_negative, site_snmp as site,
                       site_snmp_quality as quality, snmp, historical_topology as history)
from netconfig.vendor_profiles import load_profile_file, normalize, VendorProfileRegistry
from test_site04_route_complete import complete as small_complete
from test_site04_route_withdrawal import report as small_report
from test_site04_r3_r5 import large_job, SCOPE
from test_site04_route_history import V4, V6
from test_site04_multivrf_path import scopes
from test_site_snmp_controller import setup, samples, send, count, assignment, facts, result
from test_site04_vendor_identity_projection import vendor_wire
from test_site04_neighbor_negative import assigned as neighbor_job, report as neighbor_report, A, B

ROOT=route.BASE+'.17'
OUT='1.3.6.1.2.1.4.25.0'
ENGINE=b'fixture-engine'
IDENT=dict(engine=hashlib.sha256(ENGINE).hexdigest(),boots=1)
JNX_ROOT='1.3.6.1.4.1.2636.3.1.13.1'
JNX_ID='1.3.6.1.4.1.2636.1.1.1.2.10'
PROFILE=Path(__file__).resolve().parents[1]/'usr/share/netconfig/snmp-profiles/juniper.junos-chassis.json'


def job():
    return large_job(route_large_pages=True, route_withdrawal=True, route_complete_scope=True)


def wire(monkeypatch, n=130, mode='ok', start=100, engine=ENGINE, boot=1):
    # Exact n legal IPv4 next-hop indexes, in numeric OID order.
    indexes=[V4.rsplit('.',2)[0]+f'.{i//255+2}.{i%255+1}' for i in range(n)]
    indexes.sort(key=lambda x:tuple(map(int,x.split('.'))))
    keys=[tuple(map(int,x.split('.'))) for x in indexes]
    counts=0; ticks=start; repeats=0; values={7:1,8:4,9:2,17:1}; calls=[]
    def get(host,oids,**kw):
        nonlocal ticks,counts
        ticks+=1; names=[x.lstrip('.') for x in oids]
        assert kw['v3'].context_name==SCOPE['context_name'].encode()
        if disappearance.ENGINE_ID.lstrip('.') in names:
            current=boot+1 if mode=='outer_boot' and repeats else boot
            kw['v3']._engines[(host,kw['port'])]=(engine,current,ticks)
            vals=[engine,current,ticks]
        elif route.COUNT.lstrip('.') in names:
            counts+=1
            vals=[n+(1 if mode=='outer_count' and repeats else 0)]+([ticks] if len(names)==2 else [])
        else:
            vals=[values[int(x.split('.')[len(route.BASE.split('.'))])] for x in names]
        return list(zip(oids,vals, strict=False))
    def nxt(host,params,oids,eng,*args):
        nonlocal repeats
        batch=len(oids)>1; out=[]
        if batch:
            repeats+=1
            if mode=='timeout' and repeats==2:
                raise TimeoutError('fixture')
        for oid in oids:
            cursor=oid.lstrip('.'); root='.'.join(cursor.split('.')[:len(route.BASE.split('.'))+1]); col=int(root.split('.')[-1]); suffix=cursor[len(root):].lstrip('.')
            i=bisect.bisect_right(keys,tuple(map(int,suffix.split('.')))) if suffix else 0
            if i>=len(indexes):
                if batch and mode=='extra':
                    out.append((root+'.'+V6,values[col]));continue
                out.append((OUT,None if batch and mode=='null' else 1));continue
            val=values[col]
            if not batch and mode=='inactive' and i==1:
                val=2
            if batch and mode=='changed' and repeats==2 and col==7:
                val=99
            out.append((root+'.'+indexes[i],val))
        if batch and mode=='reordered' and repeats==1:
            out.reverse()
        if batch and mode=='short' and repeats==1:
            out.pop()
        calls.append(len(oids)); return out
    monkeypatch.setattr(snmp,'get_oids',get);monkeypatch.setattr(snmp,'getnext_v3',nxt)
    monkeypatch.setattr(snmp,'_engine_for',lambda *a:(engine,boot,start))
    monkeypatch.setattr(snmp,'walk_subtree',lambda *a,**k:pytest.fail('large route path must not use normal or optional walks'))
    return calls,indexes


@pytest.mark.parametrize('n',[129,130,256])
def test_repeat_full_large_core(monkeypatch,n):
    calls,indexes=wire(monkeypatch,n); r=site.collect(job())[0]
    assert r['status']=='observed',r
    assert complete.FIELD in r and withdrawal.FIELD not in r
    p=complete.validate(r); assert p['count']==n and p['identity']==IDENT
    assert len(r['evidence']['rows'])==n and p['boundaries']==[OUT]*4
    assert calls.count(4)==n+1
    assert quality.decode(r['detail'])['tables']['route_rows']=='partial_columns'
    projection.validate_archived(r)


@pytest.mark.parametrize('mode',['changed','extra','null','reordered','short','timeout','outer_count','outer_boot'])
def test_failed_repeat_never_grants_complete_or_withdrawal(monkeypatch,mode):
    wire(monkeypatch,130,mode);r=site.collect(job())[0]
    assert r['status']=='observed',r
    assert complete.FIELD not in r and withdrawal.FIELD not in r
    assert r['evidence']['count_before']==130


def test_oversized_table_keeps_bounded_positive_only(monkeypatch):
    calls,_=wire(monkeypatch,257);r=site.collect(job())[0]
    assert r['status']=='observed' and len(r['evidence']['rows'])==256
    assert complete.FIELD not in r and withdrawal.FIELD not in r and 4 not in calls


@pytest.mark.parametrize('change',['identity','outer_uptime','digest','boundary','count','negative','unassigned','unpaged'])
def test_large_complete_wire_refusal(monkeypatch,change):
    wire(monkeypatch);j=job();r=site.collect(j);p=r[0][complete.FIELD]
    if change=='identity':
        p['identity']['boots']=2
    elif change=='outer_uptime':
        p['uptime_after']=r[0]['evidence']['uptime_after']-1
    elif change=='digest':
        p['core_sha256']='0'*64
    elif change=='boundary':
        p['boundaries'][0]=complete.ROOTS[0]+'.'+r[0]['evidence']['rows'][-1]['index']
    elif change=='count':
        p['count']=129
    elif change=='negative':
        r[0][withdrawal.FIELD]=dict(identity=p['identity'],uptime_before=p['uptime_before'],uptime_after=p['uptime_after'],count=130,inactive=[])
    elif change=='unassigned':
        j.pop(complete.FLAG)
    elif change=='unpaged':
        r[0]['evidence'].pop(route.LARGE_PAGES_FIELD)
    with pytest.raises(ValueError):
        site.validate_result(j,r)


def configure(setup,monkeypatch):
    m,s,cfg=setup
    for flag in ('NETCONFIG_SITE04_POSITIVE_ROUTE_RESOURCES',route.LARGE_SAMPLE_ENV,route.LARGE_PAGES_ENV,withdrawal.ENV,complete.ENV,inv.FLAG):
        monkeypatch.setenv(flag,'1')
    m.vault.set_secret('branch-snmp',snmp_user='u',snmp_auth_proto='sha256',snmp_auth_pass='fixture-auth',snmp_route_contexts=scopes())
    m.inv.upsert(name='sw',snmp_version='v3')
    jobs=s.assignment(cfg['site'],cfg['token'],cfg['instance'],allow_routes=True,allow_positive_routes=True,allow_route_large_sample=True,allow_route_large_pages=True,allow_route_withdrawal=True,allow_route_complete_scope=True)['jobs']
    return m,s,cfg,next(j for j in jobs if j['target']=='routes' and j['route_scope']==SCOPE)


def emit(s,cfg,j,r,seq):
    p=samples(j,r,time.time(),seq);assert send(s,cfg,p)=={'ack':seq+len(p)-1};return seq+len(p)


def checkpoint(m):
    return next(x for x in inv.view(m,'branch')['scopes'] if x['category']=='routes')


def archive(m):
    g=history.graph(m,'branch',time.time());assert g['routes']==[]
    return next(v for n in g['nodes'] for v in n.get('route_views',[]) if v['scope']==route.mapped_scope(**SCOPE))


def test_complete_large_actual_admission_not_withdrawal(setup,monkeypatch):
    m,s,cfg,j=configure(setup,monkeypatch);wire(monkeypatch,130)
    r=site.collect(j);seq=emit(s,cfg,j,r,1);cp=checkpoint(m)
    assert cp['complete_observation']['count']==130 and cp['resource_count']==130
    assert 'withdrawal_anchor' not in cp and count(m,'site_snmp_projection')==0
    assert len(archive(m)['resources'])==130
    # A subsequent small partial observation cannot infer withdrawal of the
    # formerly complete large scope, even under the same authenticated epoch.
    idx=r[0]['evidence']['rows'][0]['index']
    seq=emit(s,cfg,j,small_report([V6],[idx],up=2000,ident=IDENT.copy()),seq)
    assert not any('withdrawal_observation' in x for x in checkpoint(m)['resources'])


@pytest.mark.parametrize('direction',['page-to-small','small-to-page','empty-to-page'])
@pytest.mark.parametrize('same',[True,False])
def test_cross_contract_epoch_fence(setup,monkeypatch,direction,same):
    m,s,cfg,j=configure(setup,monkeypatch)
    wire(monkeypatch,130); large=site.collect(j);large[0].pop(complete.FIELD)
    small=small_complete([V6] if direction!='empty-to-page' else [],up=2000)
    for key in (complete.FIELD,withdrawal.FIELD):
        if key in small[0]:
            small[0][key]['identity']=dict(IDENT,boots=1 if same else 2)
    if direction=='page-to-small':
        first,second=large,small
    else:
        # Earlier small/empty proof precedes the large positive sample.
        small=small_complete([V6] if direction=='small-to-page' else [],up=100)
        for key in (complete.FIELD,withdrawal.FIELD):
            if key in small[0]:
                small[0][key]['identity']=IDENT.copy()
        wire(monkeypatch,130,start=2000,boot=1 if same else 2);large=site.collect(j);large[0].pop(complete.FIELD)
        first,second=small,large
    seq=emit(s,cfg,j,first,1);seq=emit(s,cfg,j,site.unknown('routes',job=j,reason='timeout'),seq)
    emit(s,cfg,j,second,seq);cp=checkpoint(m)
    assert cp['boundary']==(None if same else 'authenticated_epoch_discontinuity')
    assert (archive(m).get('replay_boundary') or {}).get('reason')==(None if same else 'authenticated_epoch_discontinuity')
    if direction=='page-to-small':
        assert cp['resource_count']==(131 if same else 1)
    elif direction=='small-to-page':
        assert cp['resource_count']==(131 if same else 130)


@pytest.mark.parametrize('state',['walk_values_returned','empty_unproven','partial_columns','invalid_or_incomplete'])
def test_contradictory_neighbor_fallback_rejected(state):
    j=neighbor_job();r=neighbor_report(j,[B],[A]);d=quality.decode(r[0]['detail']);d['tables']['ip_net_to_media']=state
    r[0]['detail']=quality.encode_resources(d['reason'],d['tables'],d['resources'],False)
    assert not disappearance.neighbor_candidates(d) and not neighbor_negative._candidates(r[0],d)
    with pytest.raises(ValueError):
        site.validate_result(j,r)


@pytest.mark.parametrize('idx',['0.1.0.0','1.01.0.0','1.1.0','1.1.0.0.1','1.2147483648.0.0','2147483648.1.0.0','1.0.0.-1'])
def test_juniper_index_refusal(idx):
    p=load_profile_file(PROFILE)
    assert not normalize(p,[dict(oid=f'{JNX_ROOT}.8.{idx}',value='42',ts=10)])


@pytest.mark.parametrize('value,valid',[('0',False),('1',True),('100',True),('101',False),('-1',False),('1.5',False),('NaN',False)])
def test_juniper_utilization_zero_is_unknown(value,valid):
    p=load_profile_file(PROFILE);r=normalize(p,[dict(oid=f'{JNX_ROOT}.8.9.1.0.0',value=value,ts=10)])[0]
    assert r['unit']=='%' and r['status']=='UNKNOWN' and bool(r['value'])==valid


def test_juniper_actual_site_profile_and_receipt_local_unknown(setup,monkeypatch):
    m,s,cfg=setup;monkeypatch.setenv('NETCONFIG_SITE04_POSITIVE_VENDOR_IDENTITY','1')
    jobs=assignment(s,cfg);t=time.time()-10
    assert send(s,cfg,samples(jobs['system'],result('system',dict(facts(),sysobjectid=JNX_ID)),t))=={'ack':1}
    v=assignment(s,cfg)['vendor'];assert len(v['roots'])==3 and sum(r['max_values'] for r in v['roots'])==96
    oid=f'{JNX_ROOT}.8.9.1.0.0';vendor_wire(monkeypatch,{oid:'42',f'{JNX_ROOT}.11.9.1.0.0':'20'})
    assert send(s,cfg,samples(v,site.collect(v),t+1,2))=={'ack':2}
    channel='vendor.juniper.operating_cpu';resource='component-9.1.0.0'
    assert m.channels.for_device('sw',channel,resource)['values']['value']==42
    vendor_wire(monkeypatch,{f'{JNX_ROOT}.11.9.1.0.0':'21'})
    assert send(s,cfg,samples(v,site.collect(v),t+2,3))=={'ack':3}
    assert m.snmp_channels.current('sw',channel,resource)['state']=='unknown'
    assert m.channels.for_device('sw',channel,resource)['observed_at']==t+1
