"""Cisco CEF positive evidence; default-off admission, archive and refusal."""
import copy
import time
import pytest
from netconfig import site_vendor_fib as fib, site_snmp, site_route_evidence as route, snmp, historical_topology as history, site_contract
from test_site_snmp_controller import setup, assignment, send, samples, result, facts
from test_site04_multivrf_path import mapped, scopes
from test_site04_route_history import V4
from test_site_snmp import job
from netconfig.site_agent import _validate_assignment_jobs

OID='.1.3.6.1.4.1.9.1.1208'
I4='7.1.4.192.0.2.0.24.1'
I6='8.2.16.32.1.13.184.0.0.0.0.0.0.0.0.0.0.0.0.64.2'


def configure(m):
    m.vault.set_secret('branch-snmp',snmp_user='u',snmp_auth_proto='sha256',snmp_auth_pass='fixture-auth',snmp_route_contexts=[scopes()[0]])
    m.inv.upsert(name='sw',snmp_version='v3')
    m.inv.set_facts('sw',**dict(facts(),sysobjectid=OID,last_polled=time.time()))


def fixture_walk(monkeypatch, *, issue=None):
    calls=[]
    def get(host,oids,**kw):
        assert kw['v3'].context_name==b'ctx-red'
        if oids==[snmp.SYS['sysObjectID']]:
            return [(oids[0],OID if issue!='other_vendor' else '.1.3.6.1.4.1.12356.1')]
        return [(oids[0],1),(oids[1],100)]
    def walk(host,root,**kw):
        assert snmp._STRICT_WALKS.get()
        calls.append(root)
        col=int(root.split('.')[-1])
        if root.startswith(fib.BASE+'.'):
            assert kw['raw_values'] is True
            if issue=='empty':
                return []
            if issue=='timeout':
                raise snmp.SNMPError('private fixture')
            if issue=='partial' and col==3:
                return []
            data={2:5,3:2,4:b'\xc0\x00\x02\x01',5:b'\x00'}
            out=[(root+'.'+I4,data[col])]
            if issue=='duplicate':
                out*=2
            if issue=='overflow':
                out=[(root+'.'+I4.rsplit('.',1)[0]+'.'+str(i+1),data[col]) for i in range(33)]
            if issue=='bad_type' and col==2:
                out=[(root+'.'+I4,'5')]
            return out
        return [(root+'.'+V4,str({7:1,8:4,9:2,17:1}[col]))]
    monkeypatch.setattr(snmp,'get_oids',get);monkeypatch.setattr(snmp,'walk_subtree',walk)
    return calls


def test_default_off_and_negotiation(setup,monkeypatch):
    m,s,cfg=setup;configure(m)
    monkeypatch.delenv('NETCONFIG_SITE04_VENDOR_FIB',raising=False)
    old=assignment(s,cfg,allow_routes=True,allow_route_fib=True)['routes'];assert 'route_fib' not in old
    monkeypatch.setenv('NETCONFIG_SITE04_VENDOR_FIB','1')
    legacy=assignment(s,cfg,allow_routes=True)['routes'];assert 'route_fib' not in legacy
    new=assignment(s,cfg,allow_routes=True,allow_route_fib=True)['routes'];assert new['route_fib'] is True and new['key']==legacy['key']!=old['key']
    assert _validate_assignment_jobs([new])[new['key']]==new
    assert all('route_fib' not in j for j in assignment(s,cfg,allow_routes=True,allow_route_fib=True).values() if j['target']!='routes')
    m.inv.set_facts('sw',**dict(facts(),last_polled=time.time()))
    assert 'route_fib' not in assignment(s,cfg,allow_routes=True,allow_route_fib=True)['routes']


def test_worker_archive_and_latest_unknown(setup,monkeypatch):
    m,s,cfg=setup;configure(m);monkeypatch.setenv('NETCONFIG_SITE04_VENDOR_FIB','1')
    j=assignment(s,cfg,allow_routes=True,allow_route_fib=True)['routes'];calls=fixture_walk(monkeypatch)
    r=site_snmp.collect(j);assert r[0]['status']=='observed';p=r[0]['evidence']['vendor_fib'];assert p['state']=='observed'
    assert len(calls)==8 and p['rows'][0]['next_hop_hex']=='c0000201'
    t=time.time();assert send(s,cfg,samples(j,r,t))=={'ack':1}
    assert send(s,cfg,samples(j,r,t))=={'ack':1}
    g=history.graph(m,'branch',time.time());assert g['vendor_fib_coverage']=='positive_observations_only'
    assert len(g['vendor_fib_rows'])==1 and g['vendor_fib_rows'][0]['context_name']=='ctx-red'
    assert g['routes'][0]['hardware_fib']=='unverified' and 'fixture-auth' not in str(g)
    fixture_walk(monkeypatch,issue='empty');r2=site_snmp.collect(j);assert r2[0]['status']=='observed'
    assert r2[0]['evidence']['vendor_fib']['state']=='unavailable'
    assert send(s,cfg,samples(j,r2,time.time(),2))=={'ack':2}
    assert not history.graph(m,'branch',time.time())['vendor_fib_rows']
    assert len(history.graph(m,'branch',t)['vendor_fib_rows'])==1


@pytest.mark.parametrize('issue',['empty','other_vendor','timeout','partial','duplicate','overflow','bad_type'])
def test_optional_failure_never_erases_rib(monkeypatch,issue):
    fixture_walk(monkeypatch,issue=issue)
    j=job('routes',version='v3',credential=dict(username='u',auth_proto='sha256',auth_pass='fixture-auth'),route_scope=scopes()[0],route_fib=True)
    r=site_snmp.collect(j);assert r[0]['status']=='observed'
    assert r[0]['evidence']['vendor_fib']['state']=='unavailable' and len(r[0]['evidence']['rows'])==1


@pytest.mark.parametrize('index',[I4,I6])
def test_index(index):
    parsed=fib.parse_index(index);assert parsed['module_index'] in (7,8)


@pytest.mark.parametrize('index',['7.1.4.192.0.2.1.24.1','0.1.4.192.0.2.0.24.1','7.1.4.192.0.2.0.24.0','7.2.4.192.0.2.0.24.1','7.1.4.192.0.2.0.33.1','7.1.4.256.0.2.0.24.1'])
def test_malformed_index(index):
    with pytest.raises(ValueError):
        fib.parse_index(index)


@pytest.mark.parametrize('mutate',[lambda p:p['rows'][0].update(path_type=True),lambda p:p['rows'][0].update(module_index=8),lambda p:p['rows'][0].update(next_hop_hex='abcd'),lambda p:p['rows'].append(copy.deepcopy(p['rows'][0])),lambda p:p.update(sysobjectid='.1.3.6.1.4.1.12356.1'),lambda p:p.update(state='unavailable')])
def test_invalid_proof(monkeypatch,mutate):
    fixture_walk(monkeypatch);j=job('routes',version='v3',credential=dict(username='u',auth_proto='sha256',auth_pass='fixture-auth'),route_scope=scopes()[0],route_fib=True)
    p=site_snmp.collect(j)[0]['evidence'];mutate(p['vendor_fib'])
    with pytest.raises(ValueError):
        site_snmp.validate_result(j,result('routes',p))


def test_unassigned_proof_refused(monkeypatch):
    fixture_walk(monkeypatch);j=job('routes',version='v3',credential=dict(username='u',auth_proto='sha256',auth_pass='fixture-auth'),route_scope=scopes()[0],route_fib=True)
    r=site_snmp.collect(j);j.pop('route_fib')
    with pytest.raises(ValueError):
        site_snmp.validate_result(j,r)
    with pytest.raises(ValueError):
        site_snmp.validate_job(job('routes',route_fib=True))
    assert site_contract.LEGACY_CONTRACT=='site04-vault-epoch-v6'
    assert site_contract.PREVIOUS_CONTRACT=='site04-offline-restore-v7'
    assert site_contract.ROUTE_INVENTORY_CONTRACT=='site04-durable-route-inventory-v8'
    assert site_contract.CONTRACT=='site04-permanent-resource-ledger-v10'


from test_site_collectors import console, setup as console_setup
from test_historical_topology import archive
from urllib.parse import urlencode


def test_history_http_has_separate_cef_evidence(console,monkeypatch):
    _,cfg=console_setup(console);m=console.m;m.settings['optional_site_snmp']=True
    fixture_walk(monkeypatch)
    j=job('routes',version='v3',credential=dict(username='u',auth_proto='sha256',auth_pass='fixture-auth'),route_scope=scopes()[0],route_fib=True)
    p=site_snmp.collect(j)[0]['evidence'];t=time.time()-10
    archive(m,cfg,1,'a','routes',t,p)
    q=urlencode(dict(site='branch',view='graph',as_of=t+1))
    status,_,body=console.request('GET','/site-snmp-history?'+q,token=console.session())
    assert status==200 and 'Vendor FIB evidence (Cisco CEF)' in body and 'c0000201' in body
    assert 'ASIC installation, actual ECMP and traffic forwarding are unverified' in body
    assert 'fixture-auth' not in body


def test_context_and_retirement_no_cross_view_merge(setup,monkeypatch):
    m,s,cfg=setup;t=time.time()-20
    fixture_walk(monkeypatch)
    j=job('routes',version='v3',credential=dict(username='u',auth_proto='sha256',auth_pass='fixture-auth'),route_scope=scopes()[0],route_fib=True)
    p=site_snmp.collect(j)[0]['evidence']
    archive(m,cfg,1,'a','routes',t,p)
    archive(m,cfg,2,'a','routes',t+1,mapped([V4],scopes()[1]))
    assert [r['context_name'] for r in history.graph(m,'branch',t+2)['vendor_fib_rows']]==['ctx-red']
    archive(m,cfg,3,'a','routes',t+3,p,disposition='retired')
    assert not history.graph(m,'branch',t+4)['vendor_fib_rows']


def test_v4_rejects_v2_guard(monkeypatch):
    from types import SimpleNamespace
    conn=SimpleNamespace(dialect='postgres',_transaction_depth=1)
    rows=[dict(table_name=t,enabled='A',kind=62,function_name=site_contract.FUNCTION,body=site_contract.function_body('site04-route-context-v2'),function_schema='nc',table_schema='nc') for t in site_contract.GUARDED_TABLES]
    monkeypatch.setattr(site_contract,'_guards',lambda c:rows)
    monkeypatch.setenv('NETCONFIG_SITE04_DB_FENCE_UPGRADE','1')
    with pytest.raises(RuntimeError,match='unknown or incomplete'):
        site_contract.upgrade_previous_fence(SimpleNamespace(db=SimpleNamespace(conn=conn)))
