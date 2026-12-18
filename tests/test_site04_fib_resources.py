"""Fixed read-only MIBs, authenticated dispatch, independent table states and history."""
import copy
import time
import pytest
from netconfig import site_fib_resources as f, site_snmp, snmp, historical_topology as history, site_contract
from netconfig.site_agent import _validate_assignment_jobs
from test_site_snmp_controller import setup, assignment, send, samples, result, facts
from test_site04_vendor_fib import configure, fixture_walk
from test_site04_multivrf_path import scopes, mapped
from test_site_snmp import job
from test_site_collectors import console, setup as console_setup
from test_historical_topology import archive
from urllib.parse import urlencode

OID={'cisco':'.1.3.6.1.4.1.9.1.1208','arista':'.1.3.6.1.4.1.30065.1.3011'}
INDEX={f.CISCO:'7.4', f.ARISTA_FIB:'2', f.ARISTA_HW:'4.84.67.65.77.2.76.51.0'}


def fixtures(monkeypatch, vendor='arista', issue=None):
    fixture_walk(monkeypatch)
    old_get,old_walk=snmp.get_oids,snmp.walk_subtree
    calls=[]
    def get(host,oids,**kw):
        if oids==[snmp.SYS['sysObjectID']]:
            assert kw['v3'].context_name==b'ctx-red'
            return [(oids[0],OID[vendor] if issue!='wrong_vendor' else '.1.3.6.1.4.1.12356.1')]
        return old_get(host,oids,**kw)
    def walk(host,root,**kw):
        for adapter,(base,cols) in f.TABLES.items():
            if root.startswith(base+'.'):
                calls.append(root)
                assert snmp._STRICT_WALKS.get() and kw['raw_values'] is True
                idx=INDEX[adapter];col=int(root.rsplit('.',1)[1]);assert col in cols
                if issue=='timeout' and adapter!=f.ARISTA_FIB:
                    raise snmp.SNMPError('private fixture')
                if issue=='empty' or (issue=='partial' and adapter!=f.ARISTA_FIB and col==max(cols)):
                    return []
                if issue=='invalid_index':
                    idx='999.999'
                row=(root+'.'+idx, 0 if col==2 else 100)
                if issue=='negative':
                    row=(row[0],-1)
                if issue=='bool':
                    row=(row[0],True)
                if issue=='outside':
                    row=('1.3.6.1.2.1.1.1.0',100)
                if issue=='duplicate':
                    return [row,row]
                if issue=='overflow':
                    return [(root+'.'+str(i+1)+'.4',100) for i in range(33)]
                return [row]
        return old_walk(host,root,**kw)
    monkeypatch.setattr(snmp,'get_oids',get);monkeypatch.setattr(snmp,'walk_subtree',walk)
    return calls


def resource_job(vendor='arista'):
    return job('routes',version='v3',credential=dict(username='u',auth_proto='sha256',auth_pass='fixture-auth'),route_scope=scopes()[0],route_fib_resources=vendor)


def test_parent_contract_upgrade_only(monkeypatch):
    from types import SimpleNamespace
    c=site_contract;assert c.LEGACY_CONTRACT=='site04-vault-epoch-v6' and c.PREVIOUS_CONTRACT=='site04-offline-restore-v7' and c.ROUTE_INVENTORY_CONTRACT=='site04-durable-route-inventory-v8' and c.CONTRACT=='site04-permanent-resource-ledger-v10'
    conn=SimpleNamespace(dialect='postgres',_transaction_depth=1)
    monkeypatch.setattr(c,'_guards',lambda conn:[dict(table_name=t,enabled='A',kind=62,function_name=c.FUNCTION,body=c.function_body('site04-route-metrics-admission-v3'),function_schema='nc',table_schema='nc') for t in c.GUARDED_TABLES])
    monkeypatch.setenv('NETCONFIG_SITE04_DB_FENCE_UPGRADE','1')
    with pytest.raises(RuntimeError,match='unknown or incomplete'):
        c.upgrade_previous_fence(SimpleNamespace(db=SimpleNamespace(conn=conn)))

@pytest.mark.parametrize('vendor',['cisco','arista'])
def test_negotiation_and_history(setup,monkeypatch,vendor):
    m,s,cfg=setup;configure(m);m.inv.set_facts('sw',**dict(facts(),sysobjectid=OID[vendor],last_polled=time.time()))
    monkeypatch.delenv('NETCONFIG_SITE04_FIB_RESOURCES',raising=False)
    old=assignment(s,cfg,allow_routes=True,allow_fib_resources=True)['routes'];assert 'route_fib_resources' not in old
    monkeypatch.setenv('NETCONFIG_SITE04_FIB_RESOURCES','1')
    legacy=assignment(s,cfg,allow_routes=True)['routes'];assert 'route_fib_resources' not in legacy
    j=assignment(s,cfg,allow_routes=True,allow_fib_resources=True)['routes'];assert j['route_fib_resources']==vendor and j['key']==legacy['key']!=old['key']
    assert _validate_assignment_jobs([j])[j['key']]==j
    calls=fixtures(monkeypatch,vendor);r=site_snmp.collect(j);assert r[0]['status']=='observed';p=r[0]['evidence']['fib_resources']
    assert all(t['state']=='observed' for t in p['tables']) and len(calls)==(2 if vendor=='cisco' else 5)
    t=time.time();assert send(s,cfg,samples(j,r,t))=={'ack':1};assert send(s,cfg,samples(j,r,t))=={'ack':1}
    g=history.graph(m,'branch',time.time());assert g['fib_resource_coverage']=='positive_observations_only' and len(g['fib_resource_rows'])==len(p['tables'])
    assert all(x['context_name']=='ctx-red' for x in g['fib_resource_rows'])
    assert g['routes'][0]['hardware_fib']=='unverified' and 'fixture-auth' not in str(g)
    fixtures(monkeypatch,vendor,issue='empty');r2=site_snmp.collect(j);assert r2[0]['status']=='observed'
    assert send(s,cfg,samples(j,r2,time.time(),2))=={'ack':2}
    assert not history.graph(m,'branch',time.time())['fib_resource_rows'];assert history.graph(m,'branch',t)['fib_resource_rows']

@pytest.mark.parametrize('issue',['wrong_vendor','empty','invalid_index','negative','bool','outside','duplicate','overflow','timeout','partial'])
def test_independent_failure(monkeypatch,issue):
    fixtures(monkeypatch,issue=issue);r=site_snmp.collect(resource_job());assert r[0]['status']=='observed' and r[0]['evidence']['rows']
    tables=r[0]['evidence']['fib_resources']['tables'];assert tables[1]['state']=='unavailable'
    assert tables[0]['state']==('observed' if issue in ('timeout','partial') else 'unavailable')

@pytest.mark.parametrize('mutate',[lambda p:p.update(vendor='cisco'),lambda p:p.update(sysobjectid=OID['cisco']),lambda p:p['tables'].reverse(),lambda p:p['tables'][0]['rows'][0].update(address_family=True),lambda p:p['tables'][0]['rows'][0].update(active_routes=-1),lambda p:p['tables'][0]['rows'].append(copy.deepcopy(p['tables'][0]['rows'][0])),lambda p:p['tables'][0].update(state='unavailable'),lambda p:p['tables'][1]['rows'][0].update(resource_hex='ff'),lambda p:p['tables'][0]['rows'][0].update(hardware_installed=True)])
def test_invalid_proof(monkeypatch,mutate):
    fixtures(monkeypatch);j=resource_job();r=site_snmp.collect(j);p=r[0]['evidence'];mutate(p['fib_resources'])
    with pytest.raises(ValueError):
        site_snmp.validate_result(j,result('routes',p))


def test_unassigned_or_wrong_vendor_refused(monkeypatch):
    fixtures(monkeypatch);j=resource_job();r=site_snmp.collect(j)
    with pytest.raises(ValueError):
        site_snmp.validate_result(dict(j,route_fib_resources='cisco'),r)
    j.pop('route_fib_resources')
    with pytest.raises(ValueError):
        site_snmp.validate_result(j,r)
    with pytest.raises(ValueError):
        site_snmp.validate_job(job('routes',route_fib_resources='arista'))
    with pytest.raises(ValueError):
        site_snmp.validate_job(resource_job('unknown'))

@pytest.mark.parametrize('index',['4.84.67.65.77.2.76.51','1.256.0.0','0.0.0','36.1.0.0','1.65.0.0.1','01.65.0.0'])
def test_bad_resource_index(index):
    with pytest.raises(ValueError):
        f.parse_index(f.ARISTA_HW,index)


def test_history_http(console,monkeypatch):
    _,cfg=console_setup(console);m=console.m;m.settings['optional_site_snmp']=True
    fixtures(monkeypatch);r=site_snmp.collect(resource_job());p=r[0]['evidence'];t=time.time()-10
    archive(m,cfg,1,'a','routes',t,p)
    status,_,body=console.request('GET','/site-snmp-history?'+urlencode(dict(site='branch',view='graph',as_of=t+1)),token=console.session())
    assert status==200 and 'arista_hardware_capacity_v1' in body and 'active_routes=0' in body
    assert 'no per-prefix ASIC installation' in body and 'fixture-auth' not in body


def test_retirement_and_context_isolation(setup,monkeypatch):
    m,s,cfg=setup;t=time.time()-20;fixtures(monkeypatch);p=site_snmp.collect(resource_job())[0]['evidence']
    archive(m,cfg,1,'a','routes',t,p)
    archive(m,cfg,2,'a','routes',t+1,mapped([],scopes()[1]))
    assert {r['context_name'] for r in history.graph(m,'branch',t+2)['fib_resource_rows']}=={'ctx-red'}
    archive(m,cfg,3,'a','routes',t+3,p,disposition='retired')
    assert not history.graph(m,'branch',t+4)['fib_resource_rows']


def test_long_legal_arista_index(monkeypatch):
    fixtures(monkeypatch);old=snmp.walk_subtree
    index='.'.join(['35', *(['65']*35), '35', *(['66']*35), '35', *(['67']*35)])
    def walk(host,root,**kw):
        if root.startswith(f.TABLES[f.ARISTA_HW][0]+'.'):
            return [(root+'.'+index,2**32-1)]
        return old(host,root,**kw)
    monkeypatch.setattr(snmp,'walk_subtree',walk)
    p=site_snmp.collect(resource_job())[0]['evidence']['fib_resources'];row=p['tables'][1]['rows'][0]
    assert row['resource_hex']=='41'*35 and row['max_entries']==2**32-1
    with pytest.raises(ValueError):
        site_snmp._walk('192.0.2.1',f.TABLES[f.ARISTA_HW][0]+'.4',32,{},raw_values=True)


def test_cef_and_tcam_can_coexist(setup,monkeypatch):
    m,s,cfg=setup;configure(m)
    monkeypatch.setenv('NETCONFIG_SITE04_FIB_RESOURCES','1');monkeypatch.setenv('NETCONFIG_SITE04_VENDOR_FIB','1')
    j=assignment(s,cfg,allow_routes=True,allow_route_fib=True,allow_fib_resources=True)['routes']
    assert j['route_fib'] is True and j['route_fib_resources']=='cisco'
    fixtures(monkeypatch,'cisco');r=site_snmp.collect(j);assert r[0]['evidence']['vendor_fib']['state']=='observed'
    assert r[0]['evidence']['fib_resources']['tables'][0]['state']=='observed'
    assert send(s,cfg,samples(j,r,time.time()))=={'ack':1}
    g=history.graph(m,'branch',time.time());assert g['vendor_fib_rows'] and g['fib_resource_rows']
    assert g['routes'][0]['hardware_fib']=='unverified'
    monkeypatch.delenv('NETCONFIG_SITE04_FIB_RESOURCES')
    new=assignment(s,cfg,allow_routes=True,allow_route_fib=True,allow_fib_resources=True)['routes']
    assert new['key']!=j['key'] and new['route_fib'] is True and 'route_fib_resources' not in new
    assert not history.graph(m,'branch',time.time())['fib_resource_rows']


def test_unmapped_evidence_refused(monkeypatch):
    fixtures(monkeypatch);p=site_snmp.collect(resource_job())[0]['evidence']
    from netconfig import site_route_evidence as route
    p.pop('context_name');p.pop('vrf_label');p['context']=route.CONTEXT
    with pytest.raises(ValueError,match='authenticated mapped view'):
        route.validate(p)


def test_wire_integer_decode_is_lossless():
    for tag in (snmp.COUNTER32,snmp.GAUGE32):
        assert snmp.decode(bytes([tag,5,0,255,255,255,255]))[1]==2**32-1
