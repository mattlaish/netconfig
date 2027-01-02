"""R3–R5 and R7 bounded additions: real controller SQLite, synthetic SNMP, no native claims."""
import copy
import time
from pathlib import Path
import pytest
from netconfig import site_route_evidence as route, site_snmp as site, site_snmp_quality as q, snmp, historical_topology as history
from netconfig import site04_neighbor_negative as n, site04_durable_inventory as inv
from netconfig.vendor_profiles import load_profile_file, normalize
from test_site_snmp import job
from test_site_snmp_controller import setup, assignment, send, samples, facts, result, count
from test_site04_multivrf_path import scopes, mapped
from test_site04_route_history import V4
from test_site04_route_projection import positive, route_wire, neighbor_result
from test_site04_neighbor_negative import assigned as neighbor_assigned, A, rows as neighbor_rows
from test_site04_vendor_identity_projection import vendor_wire

SCOPE=scopes()[0]
CX='1.3.6.1.4.1.47196.4.1.1.3.22.1.0.1.1'
CX_ID='1.3.6.1.4.1.47196.4.1.1.1.70'
IDX='2.109.109.3.49.47.49'
PROFILE=Path(__file__).resolve().parents[1]/'usr/share/netconfig/snmp-profiles/aruba.aos-cx-systeminfo.json'


def large_job(**kw):
    return job('routes',version='v3',credential=dict(username='u',auth_proto='sha256',auth_pass='fixture-auth'),route_scope=SCOPE,chunked=True,positive_route_resources=True,route_large_sample=True,**kw)


def large_wire(monkeypatch,mode='ok'):
    root=route.BASE+'.17'; indices=[V4.rsplit('.',1)[0]+'.'+str(i) for i in range(1,65)]
    calls=[]; gets=[]; brackets=[]
    def get(host,oids,**kw):
        assert kw['v3'].context_name==SCOPE['context_name'].encode()
        if route.COUNT in oids:
            brackets.append(1);return list(zip(oids,[129 if mode!='changed_count' or len(brackets)==1 else 130,100+len(brackets)], strict=False))
        gets.append(oids)
        return [(oid,{7:1,8:4,9:2,17:2 if mode=='changed_status' else 1}[int(oid.lstrip('.').split('.')[len(route.BASE.split('.'))])]) for oid in oids]
    def nxt(host,params,oids,engine,*args):
        cursor=oids[0].lstrip('.');calls.append(cursor)
        if mode=='nonadvancing':
            return [(cursor,1)]
        if mode=='null':
            return [(root+'.'+indices[0],None)]
        return [(root+'.'+indices[len(calls)-1],2 if mode=='inactive' else 1)]
    monkeypatch.setattr(snmp,'get_oids',get);monkeypatch.setattr(snmp,'getnext_v3',nxt)
    monkeypatch.setattr(snmp,'_engine_for',lambda *a:(b'engine',1,100))
    monkeypatch.setattr(snmp,'walk_subtree',lambda *a,**k:pytest.fail('large sample must not run normal or optional walk'))
    return calls,gets,brackets


def test_large_sample_bounded(monkeypatch):
    calls,gets,brackets=large_wire(monkeypatch);j=large_job(route_metrics=True,route_metric_resources=True)
    r=site.collect(j)[0];assert r['status']=='observed',r
    assert r['positive_only'] and len(r['evidence']['rows'])==32 and r['evidence']['count_before']==129
    assert len(calls)==len(gets)==32 and len(brackets)==2
    assert all(x['metrics']==[None]*5 and x['metric_states']==['not_returned']*5 for x in r['evidence']['rows'])
    assert q.decode(r['detail'])['tables']['route_rows']=='partial_columns'
    assert not set(r['evidence']) & {'route_targets','vendor_fib','fib_resources'}
    assert site.validate_result(j,[r])==[r]

@pytest.mark.parametrize('mode',['changed_count','changed_status','nonadvancing','null','inactive'])
def test_large_sample_fail_closed(monkeypatch,mode):
    large_wire(monkeypatch,mode);r=site.collect(large_job())[0]
    assert r['status']=='unknown' and 'evidence' not in r


def test_old_count_refusal_and_small_table(monkeypatch):
    calls,gets,_=large_wire(monkeypatch);j=large_job();j.pop('route_large_sample')
    assert q.decode(site.collect(j)[0]['detail'])['reason']=='budget_exceeded' and not calls and not gets
    route_wire(monkeypatch,[V4]);r=site.collect(large_job())[0];assert r['status']=='observed' and r['evidence']['count_before']==1

@pytest.mark.parametrize('case',['unmapped','nonpositive','unchunked','noauth','wrongtarget','false'])
def test_large_assignment_refusal(case):
    j=large_job()
    if case=='unmapped':
        j.pop('route_scope')
    elif case=='nonpositive':
        j.pop('positive_route_resources')
    elif case=='unchunked':
        j.pop('chunked')
    elif case=='noauth':
        j['credential']={'username':'u'}
    elif case=='wrongtarget':
        j['target']='route_neighbors'
    else:
        j['route_large_sample']=False
    with pytest.raises(ValueError):
        site.validate_job(j)

@pytest.mark.parametrize('case',['unassigned','optional','count','coverage','gap','rows','metric'])
def test_large_receipt_refusal(case):
    j=large_job();p=mapped([V4],SCOPE);p.update(count_before=129,count_after=129);r=positive(p)[0]
    r['detail']=q.encode_tables('partial_coverage',{'route_rows':'partial_columns'})
    assert site.validate_result(j,[r])==[r]
    if case=='unassigned':
        j.pop('route_large_sample')
    elif case=='optional':
        r['evidence']['vendor_fib']={}
    elif case=='count':
        r['evidence']['count_after']=130
    elif case=='coverage':
        r['detail']=q.encode_tables('partial_coverage',{'route_rows':'walk_values_returned','route_metrics':'not_collected'})
    elif case=='gap':
        r['detail']=q.encode_resources('partial_coverage',{'route_rows':'partial_columns'},[['route_rows',V4[:-1]+'2','partial_columns']],False)
    elif case=='rows':
        r['evidence']['rows']*=33
    else:
        r['evidence']['rows'][0]['metrics']=[1,None,None,None,None]
    with pytest.raises(ValueError):
        site.validate_result(j,[r])


def configure_routes(setup,monkeypatch,legacy=False):
    m,s,cfg=setup
    monkeypatch.setenv('NETCONFIG_SITE04_POSITIVE_ROUTE_RESOURCES','1');monkeypatch.setenv(inv.FLAG,'1')
    monkeypatch.setenv('NETCONFIG_SITE04_ROUTE_NEIGHBOR_NEGATIVE' if legacy else 'NETCONFIG_SITE04_LARGE_ROUTE_SAMPLE','1')
    if legacy:
        monkeypatch.setenv('NETCONFIG_SITE04_ROUTE_LEGACY_NEIGHBOR_NEGATIVE','1')
    m.vault.set_secret('branch-snmp',snmp_user='u',snmp_auth_proto='sha256',snmp_auth_pass='fixture-auth',snmp_route_contexts=scopes());m.inv.upsert(name='sw',snmp_version='v3')
    def dispatch(**kw):
        return s.assignment(cfg['site'],cfg['token'],cfg['instance'],allow_routes=True,allow_route_neighbors=True,allow_positive_routes=True,allow_route_neighbor_negative=True,**kw)['jobs']
    target='route_neighbors' if legacy else 'routes'
    assert not any(j['target']==target for j in dispatch())
    jobs=dispatch(**({'allow_route_legacy_neighbor_negative':True} if legacy else {'allow_route_large_sample':True}))
    return m,s,cfg,next(j for j in jobs if j['target']==target and j['route_scope']==SCOPE)


def test_large_real_admission_projection(setup,monkeypatch):
    m,s,cfg,j=configure_routes(setup,monkeypatch);large_wire(monkeypatch);r=site.collect(j);t=time.time()
    assert send(s,cfg,samples(j,r,t))=={'ack':1}
    g=history.graph(m,'branch',time.time())
    assert not g['routes'] and count(m,'site_snmp_projection')==0
    cp=next(x for x in inv.view(m,'branch')['scopes'] if x['category']=='routes')
    assert len(cp['resources'])==32 and 'complete_observation' not in cp


def cx_specs(values):
    p=load_profile_file(PROFILE);return normalize(p,[dict(oid=k,value=v,ts=20) for k,v in values.items()])

@pytest.mark.parametrize('idx,ok',[(IDX,True),('1.65.1.66',True),('0.1.65',False),('2.65.1.66',False),('1.31.1.66',False),('1.65.1.66.0',False),('01.65.1.66',False)])
def test_cx_index(idx,ok):
    specs=cx_specs({CX+'.3.'+idx:'42'});assert bool(specs)==ok
    if ok:
        assert specs[0]['resource']=='module-'+idx and specs[0]['status']=='UNKNOWN'


def test_cx_family_and_bounds():
    p=load_profile_file(PROFILE);assert p.matches(CX_ID) and not p.matches('1.3.6.1.4.1.14823.1.1.39')
    assert not p.matches('1.3.6.1.4.1.47196.4.1.1.2.70')
    s=cx_specs({CX+'.3.'+IDX:'0',CX+'.4.'+IDX:'101',CX+'.10.'+IDX:'20',CX+'.11.'+IDX:'100'})
    assert {x['sensor_type']:x['value'] for x in s}=={'vendor.aruba.cx_cpu':'0','vendor.aruba.cx_memory':'','vendor.aruba.cx_cpu_one_minute':'20','vendor.aruba.cx_cpu_five_minutes':'100'}


def test_cx_real_site_projection(setup,monkeypatch):
    m,s,cfg=setup;monkeypatch.setenv('NETCONFIG_SITE04_POSITIVE_VENDOR_IDENTITY','1');j=assignment(s,cfg);t=time.time()-25
    assert send(s,cfg,samples(j['system'],result('system',dict(facts(),sysobjectid=CX_ID)),t))=={'ack':1}
    v=assignment(s,cfg)['vendor'];assert len(v['roots'])==4 and sum(r['max_values'] for r in v['roots'])==128
    vendor_wire(monkeypatch,{CX+'.3.'+IDX:'42',CX+'.4.'+IDX:'30'})
    assert send(s,cfg,samples(v,site.collect(v),t+1,2))=={'ack':2}
    assert m.channels.for_device('sw','vendor.aruba.cx_cpu','module-'+IDX)['values']['value']==42


def legacy_job():
    return dict(neighbor_assigned(),route_legacy_neighbor_negative=True)
LEGACY=dict(A,source='ipNetToMediaTable',neighbor_type='dynamic',state='')
LEG_IDX='1.192.0.2.1'


def legacy_wire(monkeypatch,typ=3,mode='ok',up=100):
    reads=[];ident=[];mac=bytes.fromhex(LEGACY['mac'].replace(':',''));engine=b'fixture-engine'
    def walk(host,columns,**kw):
        assert kw['v3'].context_name==SCOPE['context_name'].encode()
        if n.MODERN in columns[0]:
            return {}
        vals={2:mac,3:LEGACY['ip'],4:typ}
        return {LEG_IDX:{c:vals[int(c.split('.')[-1])] for c in columns if vals[int(c.split('.')[-1])] is not None}}
    def get(host,oids,**kw):
        if n.identity.ENGINE_ID in oids:
            ident.append(1);boot=2 if mode=='boot' and len(ident)>1 else 1;tick=up+len(ident)
            kw['v3']._engines[(host,161)]=(engine,boot,tick);return list(zip(oids,[engine,boot,tick], strict=False))
        reads.append(oids);return list(zip(oids,[mac,'192.0.2.9' if mode=='wrong_ip' else LEGACY['ip'],3 if mode=='changed' and len(reads)>1 else typ], strict=False))
    monkeypatch.setattr(snmp,'_walk_table_impl',walk);monkeypatch.setattr(snmp,'get_oids',get)
    return reads

@pytest.mark.parametrize('typ,state',[(3,'dynamic'),(4,'static'),(2,None),(1,None),(None,None),('3',None)])
def test_legacy_typed_collector(monkeypatch,typ,state):
    reads=legacy_wire(monkeypatch,typ);r=site.collect(legacy_job())[0]
    if state:
        assert r['status']=='observed' and r['evidence']['rows'][0]['neighbor_type']==state and r[n.FIELD]['legacy_invalid']==[]
    else:
        assert r['status']=='unknown'
        if typ==2:
            assert r[n.FIELD]['legacy_invalid']==[dict(index=LEG_IDX,mac=LEGACY['mac'],type=2)] and len(reads)==2
        else:
            assert n.FIELD not in r

@pytest.mark.parametrize('mode',['changed','wrong_ip','boot'])
def test_legacy_unstable_refusal(monkeypatch,mode):
    legacy_wire(monkeypatch,2,mode);r=site.collect(legacy_job())[0];assert r['status']=='unknown' and n.FIELD not in r


def test_legacy_proof_and_wire_negotiation(monkeypatch):
    legacy_wire(monkeypatch,2);j=legacy_job();r=site.collect(j)
    old=dict(j);old.pop('route_legacy_neighbor_negative')
    with pytest.raises(ValueError):
        site.validate_result(old,r)
    bad=copy.deepcopy(r);bad[0][n.FIELD]['legacy_invalid'][0]['index']='1.192.0.2.256'
    with pytest.raises(ValueError):
        site.validate_result(j,bad)
    legacy_wire(monkeypatch,3);a=site.collect(j);a[0]['evidence']['rows'][0]['neighbor_type']=''
    with pytest.raises(ValueError):
        site.validate_result(j,a)


def test_legacy_real_invalidation_retains_positive(setup,monkeypatch):
    m,s,cfg,j=configure_routes(setup,monkeypatch,legacy=True);legacy_wire(monkeypatch,3);t=time.time();a=site.collect(j)
    assert send(s,cfg,samples(j,a,t))=={'ack':1}
    legacy_wire(monkeypatch,2,up=104);b=site.collect(j);monkeypatch.setattr(inv.time,'time',lambda:t+4)
    assert send(s,cfg,samples(j,b,t+1,2))=={'ack':2}
    r=neighbor_rows(m,j)[(LEGACY['ip'],LEGACY['ifindex'],LEGACY['mac'])]
    assert r['observed_at']==t and r['neighbor_invalidation_observation']['receipt']['seq']==2 and r['latest_reason']=='explicit_invalidated_neighbor_mapping'
    assert count(m,'site_snmp_projection')==0


def test_expanded_context_budget_admission(setup,monkeypatch):
    m,s,cfg=setup;sc=[dict(context_name=f'ctx-{i:02}',vrf_label=f'VRF-{i:02}') for i in range(16)]
    secret=dict(snmp_user='u',snmp_auth_proto='sha256',snmp_auth_pass='fixture-auth',snmp_route_contexts=sc)
    monkeypatch.delenv('NETCONFIG_SITE04_EXPANDED_ROUTE_CONTEXTS',raising=False)
    m.vault.set_secret('branch-snmp',**secret);m.inv.upsert(name='sw',snmp_version='v3')
    def jobs():
        return s.assignment(cfg['site'],cfg['token'],cfg['instance'],allow_routes=True,allow_route_neighbors=True)['jobs']
    assert not any(j['target'] in ('routes','route_neighbors') for j in jobs())
    monkeypatch.setenv('NETCONFIG_SITE04_EXPANDED_ROUTE_CONTEXTS','1')
    assigned=[j for j in jobs() if j['target'] in ('routes','route_neighbors')]
    assert len(assigned)==32 and len({j['key'] for j in assigned})==32
    assert all(j['version']=='v3' and j['route_scope'] in sc for j in assigned)
    from netconfig.site_agent import _validate_assignment_jobs
    assert len(_validate_assignment_jobs(jobs()))==len(jobs())
    t=time.time();r=next(j for j in assigned if j['target']=='routes' and j['route_scope']==sc[-1])
    assert send(s,cfg,samples(r,result('routes',mapped([V4],sc[-1])),t))=={'ack':1}
    assert history.graph(m,'branch',time.time())['routes'][0]['vrf_label']=='VRF-15'
    monkeypatch.delenv('NETCONFIG_SITE04_EXPANDED_ROUTE_CONTEXTS')
    assert not any(j['target'] in ('routes','route_neighbors') for j in jobs())
    assert m.vault._route_mapping(secret)['scopes']==sc

@pytest.mark.parametrize('n_contexts',[0,17,33])
def test_expanded_context_refuses_above_cap(n_contexts,monkeypatch):
    monkeypatch.setenv('NETCONFIG_SITE04_EXPANDED_ROUTE_CONTEXTS','1')
    with pytest.raises(ValueError):
        route.configured_scopes({'snmp_route_contexts':[dict(context_name=f'ctx-{i}',vrf_label=f'VRF-{i}') for i in range(n_contexts)]},limit=route.route_context_limit())


def test_typed_empty_requires_type_column_boundary():
    from test_site04_neighbor_negative import report, OUT
    j=legacy_job();r=report(j,empty=True);r[0][n.FIELD]['legacy_invalid']=[]
    with pytest.raises(ValueError):
        site.validate_result(j,r)
    r[0][n.FIELD]['empty_boundaries']=[OUT]*20
    assert site.validate_result(j,r)==r
    r[0][n.FIELD]['empty_boundaries'][9]=n.LEGACY+'.1.4.1'
    with pytest.raises(ValueError):
        site.validate_result(j,r)

@pytest.mark.parametrize('category',['ip_neighbors','vlan_fdb'])
def test_nonadjacent_exact_disjoint_receipt(setup,monkeypatch,category):
    from test_site04_consolidated_lifecycle import mapping_gap,mapping_positive,events,MAPPING_RETURN
    from netconfig import site04_permanent_ledger as ledger
    m,s,cfg,j,t=mapping_gap(setup,monkeypatch,category)
    system=assignment(s,cfg)['system']
    assert send(s,cfg,samples(system,result('system',facts()),t+3,3))=={'ack':3}
    gap=m.db.conn.execute('SELECT seq,body FROM site_snmp_history WHERE site=?',('branch',)).fetchone()
    assert gap['seq']==3
    assert send(s,cfg,samples(j,mapping_positive(monkeypatch,j,category),t+4,4))=={'ack':4}
    returned=events(m,MAPPING_RETURN);assert len(returned)==1
    event=returned[0]['evidence']
    assert [event[k]['seq'] for k in ('prior','gap','receipt')]==[1,2,4]
    assert event['intervening']==[dict(seq=3,device='sw',category='system',job_key=system['key'],observed_at=t+3,sha256=ledger._digest(gap['body']))]

@pytest.mark.parametrize('mode',['missing','unknown','evicted','same_stream'])
def test_nonadjacent_incomplete_interval_refused(setup,monkeypatch,mode):
    from test_site04_consolidated_lifecycle import mapping_gap,mapping_positive,events,MAPPING_RETURN
    from netconfig import site_snmp_controller as ctrl
    m,s,cfg,j,t=mapping_gap(setup,monkeypatch,'ip_neighbors');system=assignment(s,cfg)['system']
    seq=4
    if mode=='unknown':
        send(s,cfg,samples(system,site.unknown('system',reason='timeout'),t+3,3))
    if mode=='same_stream':
        send(s,cfg,samples(j,site.unknown('ip_neighbors',job=j,reason='timeout'),t+3,3))
    if mode=='evicted':
        monkeypatch.setattr(ctrl,'ARCHIVE_ROWS',0);send(s,cfg,samples(system,result('system',facts()),t+3,3));monkeypatch.setattr(ctrl,'ARCHIVE_ROWS',1)
    assert send(s,cfg,samples(j,mapping_positive(monkeypatch,j,'ip_neighbors'),t+4,seq))=={'ack':seq}
    assert not events(m,MAPPING_RETURN)
