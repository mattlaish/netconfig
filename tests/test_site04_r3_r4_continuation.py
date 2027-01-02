"""Bounded positive paged RIB samples and documented Instant AP telemetry.
SNMP transport is synthetic; admission and projections use actual SQLite.
"""
import copy
import time
from pathlib import Path
import pytest
from netconfig import site_route_evidence as route, site_snmp as site, snmp, site_snmp_quality as quality
from netconfig import site04_disappearance as identity, site04_route_projection as projection, site04_durable_inventory as inventory
from netconfig import historical_topology as history
from netconfig.vendor_profiles import load_profile_file, normalize
from test_site04_r3_r5 import large_job, SCOPE
from test_site04_route_history import V4, mock_walk
from test_site04_multivrf_path import scopes
from test_site_snmp_controller import setup, assignment, send, samples, result, facts, count
from test_site04_vendor_identity_projection import vendor_wire
from test_web_ux import console, _device

ROOT=f'{route.BASE}.17'
AP='1.3.6.1.4.1.14823.2.3.3.1.2.1.1'
AP_ID='1.3.6.1.4.1.14823.1.2.48'
MAC='2.0.0.0.0.1'
PROFILE=Path(__file__).resolve().parents[1]/'usr/share/netconfig/snmp-profiles/aruba.instant-ap.json'


def paged_job(**kwargs):
    return large_job(route_large_pages=True,**kwargs)


def paged_wire(monkeypatch, *, n=130, reported=None, mode='ok', inactive=(), engine=b'fixture-engine', start_ticks=100, boot_count=1):
    indexes=[V4.rsplit('.',1)[0]+'.'+str(i) for i in range(1, min(n,255)+1)]
    if n>255:
        indexes += [V4.rsplit('.',2)[0]+'.3.'+str(i) for i in range(1,n-254)]
    cursor=ROOT; ticks=start_ticks; counts=0; successors=0; reads=0; epochs=0
    def get(host,oids,**kw):
        nonlocal ticks,counts,reads,epochs
        assert kw['v3'].context_name==SCOPE['context_name'].encode()
        ticks+=1
        if route.COUNT in oids:
            counts+=1
            value=reported if reported is not None else n
            if mode=='count' and counts==3:
                value+=1
            return list(zip(oids,[value,ticks if mode!='uptime' or counts!=3 else 10], strict=False))
        if identity.ENGINE_ID in oids:
            epochs+=1
            boots=boot_count+1 if mode=='boot' and epochs>=3 else boot_count
            e=b'other-engine' if mode=='engine' and epochs>=3 else engine
            kw['v3']._engines[(host,kw['port'])]=(e,boots,ticks)
            return list(zip(oids,[e,boots,ticks], strict=False))
        reads+=1
        return [(oid,{7:1,8:4,9:2,17:2 if mode=='status' and reads==33 else 1}[int(oid.lstrip('.').split('.')[len(route.BASE.split('.'))])]) for oid in oids]
    def nxt(host,params,oids,engine,*args):
        nonlocal successors,cursor
        assert oids==['.'+cursor]
        successors+=1
        if mode=='replay' and successors==33:
            return [(cursor,1)]
        if mode=='timeout' and successors==33:
            raise TimeoutError('fixture')
        if mode=='null' and successors==33:
            return [(ROOT+'.'+indexes[32],None)]
        if successors>len(indexes):
            return [(f'{route.BASE}.18.0',1)]
        cursor=ROOT+'.'+indexes[successors-1]
        return [(cursor,2 if successors in inactive else 1)]
    monkeypatch.setattr(snmp,'get_oids',get)
    monkeypatch.setattr(snmp,'getnext_v3',nxt)
    monkeypatch.setattr(snmp,'_engine_for',lambda *a:(engine,boot_count,start_ticks))
    monkeypatch.setattr(snmp,'walk_subtree',lambda *a,**k:pytest.fail('paged large scan must not poll optional MIBs'))


def test_r3_paged_scan_past_128_and_no_authority(monkeypatch):
    paged_wire(monkeypatch,n=130,inactive=(2,33));j=paged_job(route_metrics=True,route_metric_resources=True)
    r=site.collect(j)[0];assert r['status']=='observed',r
    e=r['evidence']; assert e['count_before']==130 and len(e['rows'])==128
    pages=e[route.LARGE_PAGES_FIELD]['pages'];assert [len(p['scanned']) for p in pages]==[32,32,32,32,2]
    assert pages[-1]['boundary']==f'{route.BASE}.18.0'
    assert all(x['metrics']==[None]*5 and x['metric_states']==['not_returned']*5 for x in e['rows'])
    assert quality.decode(r['detail'])['tables']['route_rows']=='partial_columns'
    assert site.validate_result(j,[r])==[r]
    projection.validate_archived(r)


def test_r3_paged_exact_count_still_partial(monkeypatch):
    paged_wire(monkeypatch,n=129);j=paged_job();r=site.collect(j)[0]
    assert r['status']=='observed' and len(r['evidence']['rows'])==129
    assert r['detail'] and quality.decode(r['detail'])['tables']['route_rows']=='partial_columns'
    r['detail']=''
    with pytest.raises(ValueError):
        site.validate_result(j,[r])
    with pytest.raises(ValueError):
        projection.validate_archived(r)
    with pytest.raises(ValueError):
        route.archived_scope([r])


def test_r3_paged_hard_cap(monkeypatch):
    paged_wire(monkeypatch,n=300);r=site.collect(paged_job())[0];assert r['status']=='observed',r
    e=r['evidence']; assert len(e['rows'])==256 and e['count_before']==300
    assert len(e[route.LARGE_PAGES_FIELD]['pages'])==8 and e[route.LARGE_PAGES_FIELD]['pages'][-1]['boundary'] is None


@pytest.mark.parametrize('mode',['count','uptime','boot','engine','status','replay','timeout','null'])
def test_r3_paged_second_page_failure_discards_whole_receipt(monkeypatch,mode):
    paged_wire(monkeypatch,mode=mode);r=site.collect(paged_job())[0]
    assert r['status']=='unknown' and 'evidence' not in r


@pytest.mark.parametrize('change',['unassigned','missing','reorder','skip','count','identity','boundary','uptime','status','short','extra'])
def test_r3_paged_receipt_tamper_refused(monkeypatch,change):
    paged_wire(monkeypatch);j=paged_job();r=site.collect(j)[0];assert r['status']=='observed'
    e=r['evidence'];p=e[route.LARGE_PAGES_FIELD];pages=p['pages']
    if change=='unassigned':
        j.pop(route.LARGE_PAGES_FLAG)
    elif change=='missing':
        e.pop(route.LARGE_PAGES_FIELD)
    elif change=='reorder':
        pages[0],pages[1]=pages[1],pages[0]
    elif change=='skip':
        pages[1]['scanned'].pop()
    elif change=='count':
        e.update(count_before=129,count_after=129)
    elif change=='identity':
        p['identity']['boots']=0
    elif change=='boundary':
        pages[-1]['boundary']=ROOT+'.'+V4
    elif change=='uptime':
        pages[1]['uptime_before']=0
    elif change=='status':
        pages[1]['scanned'][0][1]=2
    elif change=='short':
        pages.pop()
    elif change=='extra':
        pages.append(copy.deepcopy(pages[-1]))
    with pytest.raises(ValueError):
        site.validate_result(j,[r])


def test_r3_paged_negotiation_and_controller_projection(setup,monkeypatch):
    m,s,cfg=setup
    for flag in (route.LARGE_SAMPLE_ENV,route.LARGE_PAGES_ENV,'NETCONFIG_SITE04_POSITIVE_ROUTE_RESOURCES',inventory.FLAG):
        monkeypatch.setenv(flag,'1')
    m.vault.set_secret('branch-snmp',snmp_user='u',snmp_auth_proto='sha256',snmp_auth_pass='fixture-auth',snmp_route_contexts=scopes());m.inv.upsert(name='sw',snmp_version='v3')
    args=dict(allow_routes=True,allow_positive_routes=True,allow_route_large_sample=True)
    assert not any(j['target']=='routes' for j in s.assignment(cfg['site'],cfg['token'],cfg['instance'],**args)['jobs'])
    jobs=s.assignment(cfg['site'],cfg['token'],cfg['instance'],allow_route_large_pages=True,**args)['jobs']
    j=next(j for j in jobs if j['target']=='routes' and j['route_scope']==SCOPE)
    assert j[route.LARGE_PAGES_FLAG] is True
    paged_wire(monkeypatch,n=130);r=site.collect(j);assert r[0]['status']=='observed'
    t=time.time();parts=samples(j,r,t);assert send(s,cfg,parts)=={'ack':len(parts)}
    cp=next(x for x in inventory.view(m,'branch')['scopes'] if x['category']=='routes')
    assert cp['resource_count']==130 and len(cp['resources'])==inventory.MAX_DISPLAY and 'complete_observation' not in cp
    _, stored=inventory._load(m.db.conn,'branch')
    assert len(next(x for x in stored if x['category']=='routes')['resources'])==130
    assert not history.graph(m,'branch',time.time())['routes'] and count(m,'site_snmp_projection')==0
    monkeypatch.delenv(route.LARGE_PAGES_ENV)
    old=next(j for j in s.assignment(cfg['site'],cfg['token'],cfg['instance'],**args)['jobs'] if j['target']=='routes' and j['route_scope']==SCOPE)
    assert route.LARGE_PAGES_FLAG not in old and old['key']!=j['key']


def test_r3_paged_small_tables_unchanged(monkeypatch):
    mock_walk(monkeypatch,[V4]);r=site.collect(paged_job())[0]
    assert r['status']=='observed' and route.LARGE_PAGES_FIELD not in r['evidence']


@pytest.mark.parametrize('suffix,valid',[(MAC,True),('0.0.0.0.0.1',True),('2.255.0.0.0.255',True),('6.'+MAC,False),('2.0.0.0.0',False),('2.0.0.0.0.256',False),('02.0.0.0.0.1',False),('0.0.0.0.0.0',False),('1.0.0.0.0.1',False),('255.255.255.255.255.255',False)])
def test_r4_ap_index(suffix,valid):
    p=load_profile_file(PROFILE);rows=normalize(p,[dict(oid=f'{AP}.7.{suffix}',value='17',ts=20)])
    assert bool(rows)==valid
    if rows:
        assert rows[0]['resource']==f'ap-{suffix}' and rows[0]['status']=='UNKNOWN'


def test_r4_ap_profile_family_and_measurements():
    p=load_profile_file(PROFILE)
    assert p.matches(AP_ID) and p.matches('1.3.6.1.4.1.14823.1.2.134')
    assert not p.matches('1.3.6.1.4.1.14823.1.1.39') and not p.matches('1.3.6.1.4.1.14823.1.20.1')
    values={7:'42',8:'1000',10:'2000',11:'2'}
    specs=normalize(p,[dict(oid=f'{AP}.{k}.{MAC}',value=v,ts=20) for k,v in values.items()])
    assert len(specs)==4 and all(s['unit']=='' and s['status']=='UNKNOWN' for s in specs)
    assert {s['value'] for s in specs}==set(values.values())


@pytest.mark.parametrize('column,value',[(7,'-1'),(7,'1.5'),(8,'2147483648'),(10,'NaN'),(11,'0'),(11,'3')])
def test_r4_ap_invalid_values_unknown(column,value):
    p=load_profile_file(PROFILE);s=normalize(p,[dict(oid=f'{AP}.{column}.{MAC}',value=value,ts=20)])[0]
    assert s['status']=='UNKNOWN' and s['value']==''


def test_r4_ap_actual_site_projection_and_omission(setup,monkeypatch):
    m,s,cfg=setup;monkeypatch.setenv('NETCONFIG_SITE04_POSITIVE_VENDOR_IDENTITY','1')
    j=assignment(s,cfg);t=time.time()-20
    assert send(s,cfg,samples(j['system'],result('system',dict(facts(),sysobjectid=AP_ID)),t))=={'ack':1}
    v=assignment(s,cfg)['vendor'];assert len(v['roots'])==5 and sum(r['max_values'] for r in v['roots'])==160
    vendor_wire(monkeypatch,{f'{AP}.7.{MAC}':'42',f'{AP}.8.{MAC}':'1000',f'{AP}.11.{MAC}':'2'})
    assert send(s,cfg,samples(v,site.collect(v),t+1,2))=={'ack':2}
    cpu=m.channels.for_device('sw','vendor.aruba.instant_cpu',f'ap-{MAC}')
    assert cpu['values']['value']==42
    vendor_wire(monkeypatch,{f'{AP}.7.{MAC}':'45'},{f'{AP}.8':snmp.SNMPAccessError})
    assert send(s,cfg,samples(v,site.collect(v),t+2,3))=={'ack':3}
    assert m.channels.for_device('sw','vendor.aruba.instant_cpu',f'ap-{MAC}')['values']['value']==45
    assert m.snmp_channels.current('sw','vendor.aruba.instant_memory_free',f'ap-{MAC}')['state']=='unknown'
    vendor_wire(monkeypatch,{})
    r=site.collect(v);assert r[0]['status']=='unknown'
    assert send(s,cfg,samples(v,r,t+3,4))=={'ack':4}
    assert m.snmp_channels.current('sw','vendor.aruba.instant_cpu',f'ap-{MAC}')['state']=='unknown'
    assert m.channels.for_device('sw','vendor.aruba.instant_cpu',f'ap-{MAC}')['observed_at']==t+2


def test_r4_ap_actual_http_measurements(console,monkeypatch):
    m=console.m;_device(m,'instant-ap','192.0.2.88',device_type='network',snmp_version='v2c')
    m.inv.set_facts('instant-ap',reachable=True,sysobjectid=AP_ID)
    oid=f'{AP}.7.{MAC}';m.db.set_mib_values('instant-ap',[dict(oid=oid,value='42',name=oid,mib_source='fixture')],roots=1)
    m._refresh_sensors_and_bridge_events('instant-ap')
    monkeypatch.setattr(snmp,'walk_subtree',lambda *a,**k:pytest.fail('GET must not poll'))
    status,_,body=console.request('GET','/snmp?device=instant-ap',token=console.session())
    assert status==200 and 'Aruba Instant virtual-controller reported AP telemetry' in body
    assert 'vendor.aruba.instant_cpu' in body and 'Unknown is not a healthy result' in body


@pytest.mark.parametrize('change',['truncated','contradictory','missing_table'])
def test_r5_unscoped_neighbor_hints_cannot_authorize_invalid_scope(monkeypatch,change):
    from test_site04_disappearance import spec,invalid
    j=spec('ip_neighbors'); r=invalid(monkeypatch,j); assert r[0][identity.FIELD]['scopes']
    d=quality.decode(r[0]['detail']); index=r[0][identity.FIELD]['scopes'][0]
    if change=='truncated':
        d['resources_truncated']=True
    if change=='contradictory':
        d['resources']=sorted(d['resources']+[['ip_net_to_physical',index,'missing_join']])
    if change=='missing_table':
        d['tables'].pop('ip_net_to_media')
    r[0]['detail']=quality.encode_resources(d['reason'],d['tables'],d['resources'],d['resources_truncated'])
    assert identity.scopes(j,{},r[0])==[]  # no wire I/O from unqualified hints
    assert identity.archived('ip_neighbors',r[0]) is None
    with pytest.raises(ValueError):
        site.validate_result(j,r)
