"""Scoped disappearance: simulated strict SNMP, real SQLite admission/projection."""
import hashlib
import ipaddress
import json
import time
import pytest
from netconfig import site_snmp as site, site_snmp_controller as controller, site_snmp_quality as q, snmp, historical_topology
from netconfig import site04_disappearance as d
from test_site_snmp import job
from test_site_snmp_controller import setup, assignment, send, samples
from test_site04_row_coverage import FDB_PORT, FDB_STATUS, VLAN, BP

ENGINE=b'\x80\x00\x01\x02\x03\x04'; BRIDGE=bytes.fromhex('020000000099')
CRED=dict(username='fixture',auth_proto='sha256',auth_pass='fixture-auth')

def spec(category, **overrides):
    return job(category, **dict(dict(version='v3',credential=CRED,positive_network_resources=True,scoped_disappearance=True),**overrides))

def configure(setup, monkeypatch):
    m,s,cfg=setup
    m.vault.set_secret('branch-snmp',snmp_user='fixture',snmp_auth_proto='sha256',snmp_auth_pass='fixture-auth')
    m.inv.upsert(name='sw',snmp_version='v3')
    monkeypatch.setenv('NETCONFIG_SITE04_POSITIVE_NETWORK_RESOURCES','1')
    old=assignment(s,cfg)
    monkeypatch.setenv('NETCONFIG_SITE04_SCOPED_DISAPPEARANCE','1')
    jobs=assignment(s,cfg)
    for k in old:
        if k in d.CATEGORIES:
            assert jobs[k][d.FLAG] is True and jobs[k]['key']!=old[k]['key']
        else:
            assert jobs[k]==old[k]
    return m,s,cfg,jobs,time.time()-20

def wire(monkeypatch, values, *, ticks=1000, boots=3, engine=ENGINE, bridge=BRIDGE, exact_override=None, fail_walk=False):
    data=dict(values); scalars={d.ENGINE_ID:engine,d.ENGINE_BOOTS:boots,snmp.SYS['sysUpTime']:ticks,q.BRIDGE_ADDRESS:bridge}
    def order(oid):
        return tuple(map(int,oid.lstrip('.').split('.')))
    ordered=sorted(data.items(),key=lambda p:order(p[0]))
    def getnext(host,v3,oids,eng,*args):
        assert snmp._STRICT_WALKS.get() and v3.auth_proto
        if fail_walk:
            raise snmp.SNMPNoResponse('fixture')
        return [next(((oid,v) for oid,v in ordered if order(oid)>order(cur)),(cur,None)) for cur in oids]
    def get(host,oids,**kwargs):
        assert snmp._STRICT_WALKS.get() and kwargs['v3'].auth_proto
        snmp._engine_for(kwargs['v3'],host,kwargs['port'],kwargs['timeout'],kwargs['retries'])
        if exact_override:
            reply=exact_override(oids,scalars,data)
            if reply is not None:
                return reply
        return [(o,scalars.get(o,data.get(o))) for o in oids]
    monkeypatch.setattr(snmp,'_discover_engine',lambda *a:(engine,boots,100))
    monkeypatch.setattr(snmp,'getnext_v3',getnext)
    monkeypatch.setattr(snmp,'get_oids',get)

def ipvalues(entries):
    values={}
    for idx,ip,mac,kind in entries:
        addr=ipaddress.ip_address(ip)
        tail='.'.join([str(idx),'1' if addr.version==4 else '2',str(len(addr.packed)),*[str(x) for x in addr.packed]])
        for c,v in {2:1 if addr.version==4 else 2,3:addr.packed,4:bytes.fromhex(mac),6:kind,7:5 if kind==2 else 1}.items():
            values[d.IP_BASE+str(c)+'.'+tail]=v
    return values

def fdbvalues(entries, counts=None):
    values={}
    for fid,mac,port,status in entries:
        tail=str(fid)+'.'+'.'.join(str(x) for x in bytes.fromhex(mac))
        values[FDB_PORT+'.'+tail]=port;values[FDB_STATUS+'.'+tail]=status
        values[VLAN+'.0.'+str(fid)]=fid;values[BP+'.'+str(port)]=port+100
    for fid,count in (counts or {}).items():
        values['.'+q.FDB_COUNT+'.'+str(fid)]=count
    return values

IP1=(1,'192.0.2.10','020000000001',3);IP2=(2,'192.0.2.20','020000000002',3);IP3=(3,'2001:db8::3','020000000003',3)
FDB1=(10,'020000000001',1,3);FDB2=(20,'020000000002',2,3);FDBSTATIC=(10,'020000000003',3,5)

def positive(monkeypatch,j,values,**kwargs):
    wire(monkeypatch,values,**kwargs);r=site.collect(j)
    assert r[0]['status']=='observed' and r[0]['positive_only'] is True,r
    assert r[0][d.FIELD]['scopes']==[],r
    return r

def invalid(monkeypatch,j,entry=IP1,other=(),**kwargs):
    wire(monkeypatch,ipvalues([(*entry[:3],2),*other]),ticks=1200,**kwargs)
    return site.collect(j)

def zero(monkeypatch,j,ids=(10,),**kwargs):
    wire(monkeypatch,fdbvalues([],dict.fromkeys(ids,0)),ticks=1200,**kwargs)
    return site.collect(j)

@pytest.mark.parametrize('category',['ip_neighbors','vlan_fdb'])
def test_anchor_collector(category,monkeypatch):
    j=spec(category);r=positive(monkeypatch,j,ipvalues([IP1]) if category=='ip_neighbors' else fdbvalues([FDB1]))
    a=r[0][d.FIELD];assert a['identity']['engine']==hashlib.sha256(ENGINE).hexdigest() and a['identity']['boots']==3
    assert a['uptime_before']==a['uptime_after']==1000 and site.validate_result(j,r)==r
    assert 'fixture-auth' not in json.dumps(r)
    with pytest.raises(ValueError):
        site.validate_result(dict(j,scoped_disappearance=False),r)

@pytest.mark.parametrize('category',['lldp','cdp','route_neighbors','identity','routes','interfaces','system'])
def test_assignment_category_fence(category):
    with pytest.raises(ValueError):
        site.validate_job(spec(category))

@pytest.mark.parametrize('overrides',[{'positive_network_resources':False},{'scoped_disappearance':False},{'scoped_disappearance':1},{'version':'v2c','credential':{'community':'x'}},{'credential':{'username':'u'}}])
def test_assignment_auth_and_negotiation(overrides):
    with pytest.raises(ValueError):
        site.validate_job(spec('ip_neighbors',**overrides))

@pytest.mark.parametrize('entry',[IP1,IP3])
@pytest.mark.parametrize('with_sibling',[False,True])
def test_explicit_invalid_ip_removes_only_prior_mapping(setup,monkeypatch,entry,with_sibling):
    m,s,cfg,jobs,t=configure(setup,monkeypatch);j=jobs['ip_neighbors']
    alternate=(9,entry[1],'020000000009',3);static=(5,'192.0.2.50','020000000005',4)
    first=positive(monkeypatch,j,ipvalues([entry,IP2,alternate,static]))
    assert send(s,cfg,samples(j,first,t))=={'ack':1}
    before=m.db.get_ip_neighbors('sw');assert len(before)==4
    neg=invalid(monkeypatch,j,entry,[IP2] if with_sibling else [])
    assert neg[0][d.FIELD]['scopes'] and neg[0]['status']==('observed' if with_sibling else 'unknown'),neg
    assert send(s,cfg,samples(j,neg,t+2,2))=={'ack':2}
    after=m.db.get_ip_neighbors('sw');assert len(after)==3 and not any(r['ifindex']==str(entry[0]) for r in after)
    for idx in ('9','5'):
        assert next(r for r in after if r['ifindex']==idx)==next(r for r in before if r['ifindex']==idx)
    assert len(controller.current_topology_rows(m,after,'ip_neighbors'))==int(with_sibling)
    detail=controller.topology_history_detail(m,'branch',cfg['generation'],2)
    assert detail['scoped_disappearance_applied'] and detail['disposition']=='scoped_disappearance'
    assert controller.topology_history_detail(m,'branch',cfg['generation'],1)['body']==first
    obs=historical_topology.graph(m,'branch',t+3)['nodes'][0]['observations']['ip_neighbors']
    assert obs['scoped_disappearance_applied'] and obs['state']==('observed' if with_sibling else 'unavailable')
    assert send(s,cfg,samples(j,first,t-1,3))=={'ack':3} and m.db.get_ip_neighbors('sw')==after
    again=positive(monkeypatch,j,ipvalues([entry]),ticks=1500)
    assert send(s,cfg,samples(j,again,t+4,4))=={'ack':4}
    assert len(controller.current_topology_rows(m,m.db.get_ip_neighbors('sw'),'ip_neighbors'))==1

def test_fdb_scoped_zero_removes_learned_only(setup,monkeypatch):
    m,s,cfg,jobs,t=configure(setup,monkeypatch);j=jobs['vlan_fdb']
    first=positive(monkeypatch,j,fdbvalues([FDB1,FDB2,FDBSTATIC]));assert send(s,cfg,samples(j,first,t))=={'ack':1}
    before=m.db.get_vlan_fdb('sw');assert len(before)==3
    neg=zero(monkeypatch,j);assert neg[0]['status']=='unknown' and neg[0][d.FIELD]['scopes']==[10],neg
    assert send(s,cfg,samples(j,neg,t+2,2))=={'ack':2}
    assert m.db.get_vlan_fdb('sw')==[r for r in before if r['mac']!='02:00:00:00:00:01']
    assert len(m.db.get_mac_table('sw'))==2 and controller.current_topology_rows(m,m.db.get_vlan_fdb('sw'),'vlan_fdb')==[]
    detail=controller.topology_history_detail(m,'branch',cfg['generation'],2)
    assert detail['scoped_disappearance_applied'] and detail['unknown_diagnostic']['reason']=='dynamic_fdb_zero_reported'
    assert controller.marker(m,'sw','vlan_fdb')['observed_at']==t+2
    obs=historical_topology.graph(m,'branch',t+3)['nodes'][0]['observations']['vlan_fdb']
    assert obs['state']=='unavailable' and obs['scoped_negative_report']==[10] and 'empty_scope' not in obs
    assert send(s,cfg,samples(j,first,t-1,3))=={'ack':3} and len(m.db.get_vlan_fdb('sw'))==2

@pytest.mark.parametrize('condition',['missing_anchor','changed_engine','changed_boots','changed_bridge','older_uptime','prior_unknown','evicted_archive','same_time_conflict','late','unmatched_scope','ordinary_empty','legacy_diagnostic'])
def test_fdb_refuses_unanchored_disappearance(setup,monkeypatch,condition):
    m,s,cfg,jobs,t=configure(setup,monkeypatch);j=jobs['vlan_fdb']
    first=positive(monkeypatch,j,fdbvalues([FDB1,FDB2]))
    if condition=='missing_anchor':
        del first[0][d.FIELD]
    assert send(s,cfg,samples(j,first,t))=={'ack':1}
    before=m.db.get_vlan_fdb('sw');seq=2;ts=t+3
    if condition=='prior_unknown':
        assert send(s,cfg,samples(j,site.unknown('vlan_fdb',job=j),t+1,seq))=={'ack':seq};seq+=1
    if condition=='evicted_archive':
        m.db.conn.execute('DELETE FROM site_snmp_history WHERE site=? AND seq=?',('branch',1));m.db.conn.commit()
    if condition=='same_time_conflict':
        assert send(s,cfg,samples(j,first,t,seq))=={'ack':seq};seq+=1
    kw={}
    if condition=='changed_engine':
        kw['engine']=b'\x80\x00\x00\x00\x00\x09'
    if condition=='changed_boots':
        kw['boots']=4
    if condition=='changed_bridge':
        kw['bridge']=bytes.fromhex('020000000088')
    neg=zero(monkeypatch,j,ids=(99,) if condition=='unmatched_scope' else (10,),**kw)
    if condition=='older_uptime':
        neg[0][d.FIELD]['uptime_before']=100;neg[0][d.FIELD]['uptime_after']=101
        report=q.decode(neg[0]['detail']);report['proof'].update(uptime_before=100,uptime_after=101)
        neg[0]['detail']=q.encode_tables(report['reason'],report['tables'],report['proof'])
    if condition=='late':
        ts=t-1
    if condition=='ordinary_empty':
        wire(monkeypatch,{});neg=site.collect(j);assert d.FIELD not in neg[0]
    if condition=='legacy_diagnostic':
        del neg[0][d.FIELD]
    assert send(s,cfg,samples(j,neg,ts,seq))=={'ack':seq}
    assert m.db.get_vlan_fdb('sw')==before
    assert controller.topology_history_detail(m,'branch',cfg['generation'],seq)['disposition']!='scoped_disappearance'

@pytest.mark.parametrize('condition',['no_type','incomplete','wrong_address','flapping','denied','changed_epoch','bad_scalar'])
def test_ip_gaps_never_infer_invalidation(monkeypatch,condition):
    j=spec('ip_neighbors');hits=[0]
    def override(oids,scalars,data):
        if d.ENGINE_ID in oids:
            hits[0]+=1
            if condition=='changed_epoch' and hits[0]>1:
                return [(o,scalars[o] if o!=d.ENGINE_BOOTS else 99) for o in oids]
            if condition=='bad_scalar':
                return [(o,scalars[o] if o!=d.ENGINE_ID else 'string') for o in oids]
        if oids[0].startswith(d.IP_BASE):
            hits[0]+=1
            if condition=='denied':
                raise snmp.SNMPAccessError('fixture')
            vals=[(o,data.get(o)) for o in oids]
            if condition=='no_type':
                vals[-1]=(oids[-1],None)
            if condition=='incomplete':
                vals[-1]=(oids[-1],3)
            if condition=='wrong_address':
                vals[0]=(oids[0].rsplit('.',1)[0]+'.255',vals[0][1])
            if condition=='flapping' and hits[0]>2:
                vals[-1]=(oids[-1],3)
            return vals
    r=invalid(monkeypatch,j,exact_override=override);assert r[0]['status']=='unknown' and d.FIELD not in r[0],r

@pytest.mark.parametrize('mutation',['scope_mismatch','bool_count','unproven_tables','bad_boots','bad_uptime','extra','unassigned'])
def test_fdb_admission_rejects_invalid_negative(monkeypatch,mutation):
    j=spec('vlan_fdb');r=zero(monkeypatch,j);a=r[0][d.FIELD]
    if mutation=='scope_mismatch':
        a['scopes']=[20]
    if mutation=='bool_count':
        a['scopes']=[True]
    if mutation=='bad_boots':
        a['identity']['boots']=True
    if mutation=='bad_uptime':
        a['uptime_before']=a['uptime_after']+1
    if mutation=='extra':
        a['x']=1
    if mutation=='unassigned':
        j.pop(d.FLAG)
    if mutation=='unproven_tables':
        p=q.decode(r[0]['detail']);p['tables']['q_bridge_fdb']='not_collected';r[0]['detail']=q.encode_tables(p['reason'],p['tables'],p['proof'])
    with pytest.raises(ValueError):
        site.validate_result(j,r)

def test_mixed_positive_negative_conflict_refused(monkeypatch):
    j=spec('ip_neighbors');r=invalid(monkeypatch,j,IP1,[IP2]);assert r[0]['status']=='observed'
    good=positive(monkeypatch,j,ipvalues([IP1]));r[0]['evidence']=good[0]['evidence']
    with pytest.raises(ValueError):
        site.validate_result(j,r)

def test_atomic_removal_failure_rollback(setup,monkeypatch):
    m,s,cfg,jobs,t=configure(setup,monkeypatch);j=jobs['vlan_fdb']
    first=positive(monkeypatch,j,fdbvalues([FDB1,FDB2]));assert send(s,cfg,samples(j,first,t))=={'ack':1}
    before=m.db.get_vlan_fdb('sw');oldmirror=m.db.get_mac_table('sw');oldmarker=controller.marker(m,'sw','vlan_fdb')
    neg=zero(monkeypatch,j);original=d.apply
    def broken(*args):
        assert original(*args)==1
        raise RuntimeError('injected after removal')
    monkeypatch.setattr(d,'apply',broken)
    try:
        send(s,cfg,samples(j,neg,t+2,2))
    except RuntimeError:
        pass
    assert m.db.get_vlan_fdb('sw')==before and m.db.get_mac_table('sw')==oldmirror
    assert controller.marker(m,'sw','vlan_fdb')==oldmarker
    assert m.db.conn.execute('SELECT COUNT(*) AS n FROM site_snmp_pending').fetchone()['n']==1
    monkeypatch.setattr(d,'apply',original);controller.project(m,'branch')
    assert len(m.db.get_vlan_fdb('sw'))==1

def test_default_off_and_noauth_never_negotiate(setup,monkeypatch):
    m,s,cfg=setup;monkeypatch.setenv('NETCONFIG_SITE04_SCOPED_DISAPPEARANCE','1')
    assert all(d.FLAG not in j for j in assignment(s,cfg).values())
    monkeypatch.setenv('NETCONFIG_SITE04_POSITIVE_NETWORK_RESOURCES','1')
    assert all(d.FLAG not in j for j in assignment(s,cfg).values())
    m.vault.set_secret('branch-snmp',snmp_user='fixture');m.inv.upsert(name='sw',snmp_version='v3')
    assert all(d.FLAG not in j for j in assignment(s,cfg).values())


def test_pending_negative_retired_after_vault_rotation(setup,monkeypatch):
    m,s,cfg,jobs,t=configure(setup,monkeypatch);j=jobs['vlan_fdb']
    first=positive(monkeypatch,j,fdbvalues([FDB1,FDB2]));assert send(s,cfg,samples(j,first,t))=={'ack':1}
    before=m.db.get_vlan_fdb('sw');neg=zero(monkeypatch,j)
    with monkeypatch.context() as patch:
        def interrupt(*args):
            raise RuntimeError('pending fixture')
        patch.setattr(controller,'_project_one',interrupt)
        with pytest.raises(RuntimeError,match='pending fixture'):
            send(s,cfg,samples(j,neg,t+2,2))
    m.vault.set_secret('branch-snmp',**m.vault.get_secret('branch-snmp'))
    controller.project(m,'branch')
    assert m.db.get_vlan_fdb('sw')==before
    assert controller.topology_history_detail(m,'branch',cfg['generation'],2)['disposition']=='retired'
    new=assignment(s,cfg)['vlan_fdb'];assert new['key']!=j['key']
    neg=zero(monkeypatch,new)
    assert send(s,cfg,samples(new,neg,t+3,3))=={'ack':3}
    assert m.db.get_vlan_fdb('sw')==before
    assert not controller.topology_history_detail(m,'branch',cfg['generation'],3)['scoped_disappearance_applied']


def test_exact_prior_canonical_key_required(setup,monkeypatch):
    m,s,cfg,jobs,t=configure(setup,monkeypatch);j=jobs['vlan_fdb']
    first=positive(monkeypatch,j,fdbvalues([FDB1,FDB2]));assert send(s,cfg,samples(j,first,t))=={'ack':1}
    m.db.conn.execute("UPDATE vlan_fdb SET status='mgmt' WHERE device=? AND fdb_id=?",('sw','10'));m.db.conn.commit()
    before=m.db.get_vlan_fdb('sw');neg=zero(monkeypatch,j)
    assert send(s,cfg,samples(j,neg,t+2,2))=={'ack':2}
    assert m.db.get_vlan_fdb('sw')==before
    assert not controller.topology_history_detail(m,'branch',cfg['generation'],2)['scoped_disappearance_applied']


def test_older_retained_resource_cannot_be_deleted_by_current_scope(setup,monkeypatch):
    m,s,cfg,jobs,t=configure(setup,monkeypatch);j=jobs['vlan_fdb']
    first=positive(monkeypatch,j,fdbvalues([FDB1,FDB2]));assert send(s,cfg,samples(j,first,t))=={'ack':1}
    second=positive(monkeypatch,j,fdbvalues([FDB2]),ticks=1100)
    assert send(s,cfg,samples(j,second,t+1,2))=={'ack':2}
    before=m.db.get_vlan_fdb('sw');neg=zero(monkeypatch,j)
    assert send(s,cfg,samples(j,neg,t+2,3))=={'ack':3}
    assert m.db.get_vlan_fdb('sw')==before
    assert not controller.topology_history_detail(m,'branch',cfg['generation'],3)['scoped_disappearance_applied']


def test_positive_capacity_refusal_prevents_negative_mutation(setup,monkeypatch):
    from netconfig import site04_positive_network
    m,s,cfg,jobs,t=configure(setup,monkeypatch);j=jobs['ip_neighbors']
    first=positive(monkeypatch,j,ipvalues([IP1,IP2]));assert send(s,cfg,samples(j,first,t))=={'ack':1}
    before=m.db.get_ip_neighbors('sw');neg=invalid(monkeypatch,j,IP1,[IP2])
    monkeypatch.setattr(site04_positive_network,'capacity_ok',lambda *a:False)
    assert send(s,cfg,samples(j,neg,t+2,2))=={'ack':2}
    assert m.db.get_ip_neighbors('sw')==before
    assert controller.topology_history_detail(m,'branch',cfg['generation'],2)['disposition']=='resource_capacity'


def test_missing_table_receipt_cannot_authorize_disappearance(monkeypatch):
    j=spec('ip_neighbors');r=invalid(monkeypatch,j);assert r[0][d.FIELD]['scopes']
    detail=q.decode(r[0]['detail']);detail['tables'].pop('ip_net_to_media')
    r[0]['detail']=q.encode_resources(detail['reason'],detail['tables'],detail['resources'],truncated=detail.get('resources_truncated',False))
    with pytest.raises(ValueError):
        site.validate_result(j,r)
