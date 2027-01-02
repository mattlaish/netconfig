"""Historical adjacency proof: synthetic authenticated responses, real controller/SQLite."""
import copy
import time
import pytest
from netconfig import site04_adjacency as a, site_snmp as site, snmp, site_snmp_quality as q
from netconfig import site_snmp_controller as ctrl
from test_site_snmp import job
from test_site_snmp_controller import setup, assignment, send, samples
from test_site_collectors import console

IDENT={'engine':'a'*64,'boots':1}

def assigned(cat):
    return job(cat,version='v3',credential={'username':'fixture','auth_proto':'sha256','auth_pass':'fixture-auth'},chunked=True,positive_network_resources=True,adjacency_lifecycle=True)

def raw(cat,entries):
    out=[]
    for port,idx,name in entries:
        index=f'0.{port}.{idx}' if cat=='lldp' else f'{port}.{idx}'
        cols={4:7,5:name.encode(),6:5,7:b'Gi1'} if cat=='lldp' else {6:name.encode(),7:b'Gi1'}
        out.extend([[f'{a.BASE[cat]}.{c}.{index}',a._typed(v)] for c,v in cols.items()])
    return sorted(out,key=lambda r:a.boundary._oid(r[0]))

def report(cat, entries=((1,1,'remote'),), up=100, mode=None, ports=None, local=None):
    values=raw(cat,entries)
    formatted=[[oid,snmp._fmt_value(a._value(v))] for oid,v in values]
    if values:
        r=dict(kind='snmp',target=cat,status='observed',value=None,detail='',positive_only=True,evidence={'remote':formatted,'local':[]} if cat=='lldp' else formatted)
    else:
        r=site.unknown(cat,reason='empty_unproven')[0]
        r['detail']=q.encode_tables('empty_unproven',{'lldp_remote':'empty_unproven','lldp_local_ports':'empty_unproven'} if cat=='lldp' else {'cdp_cache':'empty_unproven'})
    if ports is None:
        ports=[[str(i),mode if mode is not None else 3 if cat=='lldp' else 1,5 if cat=='lldp' else None,('Gi'+str(i)).encode().hex()] for i in (1,2)]
    if local is None:
        local=[7,'7377'] if cat=='lldp' else [1,'7377']
    root=a.TABLE[cat]; pr=a.PORT_ROOT[cat]
    def successor(r):
        return r.rsplit('.',1)[0]+'.'+str(int(r.rsplit('.',1)[1])+1)
    r[a.FIELD]=dict(identity=IDENT.copy(),uptime_before=up,uptime_after=up+1,raw=values,ports=ports,local=local,boundaries=[successor(root),successor(pr)]*2)
    return r

@pytest.mark.parametrize('cat',['lldp','cdp'])
@pytest.mark.parametrize('empty',[False,True])
def test_wire_valid(cat,empty):
    r=report(cat,() if empty else ((1,1,'remote'),)); assert site.validate_result(assigned(cat),[r])==[r]

@pytest.mark.parametrize('change',['unassigned','v2c','noauth','nochunk','no_positive','false_flag','wrong_target','bad_engine','bad_boot','reversed','missing_boundary','inside','null','raw_mismatch','duplicate','missing_port','duplicate_port','bad_mode','bad_octets','bad_local','gap'])
def test_wire_refusal(change):
    cat='lldp'; j=assigned(cat);r=report(cat);p=r[a.FIELD]
    if change=='unassigned':
        j.pop(a.FLAG)
    elif change=='v2c':
        j.update(version='v2c',credential={'community':'fixture'})
    elif change=='noauth':
        j['credential']={'username':'fixture'}
    elif change=='nochunk':
        j.pop('chunked')
    elif change=='no_positive':
        j.pop('positive_network_resources')
    elif change=='false_flag':
        j[a.FLAG]=False
    elif change=='wrong_target':
        j['target']='cdp'
    elif change=='bad_engine':
        p['identity']['engine']='bad'
    elif change=='bad_boot':
        p['identity']['boots']=True
    elif change=='reversed':
        p['uptime_after']=99
    elif change=='missing_boundary':
        p['boundaries'].pop()
    elif change=='inside':
        p['boundaries'][0]=a.BASE[cat]+'.99.1.1.1'
    elif change=='null':
        p['boundaries'][0]=None
    elif change=='raw_mismatch':
        p['raw'][1][1]=['bytes','6161']
    elif change=='duplicate':
        p['raw'].insert(0,copy.deepcopy(p['raw'][0]))
    elif change=='missing_port':
        p['ports'].pop(0)
    elif change=='duplicate_port':
        p['ports'][1][3]=p['ports'][0][3]
    elif change=='bad_mode':
        p['ports'][0][1]=5
    elif change=='bad_octets':
        p['ports'][0][3]='abc'
    elif change=='bad_local':
        p['local']=[7,'00']
    elif change=='gap':
        r['detail']=q.encode_resources('missing_identity',{'lldp_remote':'invalid_or_incomplete','lldp_local_ports':'empty_unproven'},[['lldp_remote','0.1.2','missing_identity']],False)
    with pytest.raises(ValueError):
        site.validate_job(j);site.validate_result(j,[r])

@pytest.mark.parametrize('cat',['lldp','cdp'])
@pytest.mark.parametrize('scenario,expected',[('missing','not_reobserved_in_complete_view'),('same','reobserved'),('reindex','reobserved_reindexed'),('moved','remote_seen_other_port'),('changed','remote_identity_changed'),('disabled','discovery_disabled_or_not_receiving'),('port_changed','local_identity_changed_or_unknown'),('epoch',None),('uptime',None)])
def test_compare(cat,scenario,expected):
    prior=report(cat); new=report(cat,(),up=110)
    if scenario=='same':
        new=report(cat,up=110)
    elif scenario=='reindex':
        new=report(cat,((1,2,'remote'),),up=110)
    elif scenario=='moved':
        new=report(cat,((2,1,'remote'),),up=110)
    elif scenario=='changed':
        new=report(cat,((1,1,'other'),),up=110)
    elif scenario=='disabled':
        new[a.FIELD]['ports'][0][1]=4 if cat=='lldp' else 2
    elif scenario=='port_changed':
        new[a.FIELD]['ports'][0][3]='6f74686572'
    elif scenario=='epoch':
        new[a.FIELD]['identity']['boots']=2
    elif scenario=='uptime':
        new[a.FIELD]['uptime_before']=99
    events=a.compare(cat,prior,new)
    assert ([e['state'] for e in events] if events else None)==([expected] if expected else None)

@pytest.mark.parametrize('cat',['lldp','cdp'])
@pytest.mark.parametrize('mode',['positive','empty','second_changed','boundary_null','epoch','port_denied'])
def test_actual_collect(monkeypatch,cat,mode):
    j=assigned(cat); expected=report(cat,() if mode=='empty' else ((1,1,'remote'),));p=expected[a.FIELD]; engine=b'fixture-engine'; ids=[]; scans=[]
    remote=[(oid,a._value(v)) for oid,v in p['raw']]; configs=[(a.PORT_ROOT[cat]+'.'+row[0],row[1]) for row in p['ports']]
    def get(host,oids,**kw):
        if a.identity.ENGINE_ID in oids:
            ids.append(1);boot=2 if mode=='epoch' and len(ids)>1 else 1;kw['v3']._engines[(host,j['port'])]=(engine,boot,100)
            return list(zip(oids,[engine,boot,100+len(ids)], strict=False))
        if mode=='port_denied':
            raise snmp.SNMPAccessError('fixture')
        if cat=='lldp' and oids[0]==a.topology.LLDP_LOCAL_IDENTITY['chassis_id_subtype']:
            return list(zip(oids,[7,b'sw'], strict=False))
        if cat=='cdp' and oids==[a.CDP_GLOBAL,a.CDP_DEVICE_ID]:
            return list(zip(oids,[1,b'sw'], strict=False))
        idx=oids[0].rsplit('.',1)[1]; return list(zip(oids,[5,('Gi'+idx).encode()] if cat=='lldp' else [('Gi'+idx).encode()], strict=False))
    def next_(host,params,oids,*args):
        cursor=oids[0].lstrip('.');root=a.TABLE[cat] if cursor.startswith(a.TABLE[cat]) else a.PORT_ROOT[cat]
        if cursor==a.TABLE[cat]:
            scans.append(1)
        pool=remote if root==a.TABLE[cat] else configs
        for oid,val in pool:
            if a.boundary._oid(oid)>a.boundary._oid(cursor):
                if mode=='second_changed' and len(scans)>1 and isinstance(val,bytes):
                    val=b'changed'
                return [('.'+oid,val)]
        if mode=='boundary_null':
            return [(oids[0],None)]
        return [('.'+root.rsplit('.',1)[0]+'.'+str(int(root.rsplit('.',1)[1])+1),1)]
    monkeypatch.setattr(snmp,'get_oids',get);monkeypatch.setattr(snmp,'_engine_for',lambda *a,**k:engine);monkeypatch.setattr(snmp,'getnext_v3',next_)
    # Ordinary base walk is independent of the explicit proof scans.
    monkeypatch.setattr(snmp,'walk_subtree',lambda h,root,**kw:[[oid,snmp._fmt_value(v)] for oid,v in remote] if root==a.BASE[cat] else [])
    r=site.collect(j)[0]
    assert (a.FIELD in r)==(mode in {'positive','empty'}),r

@pytest.mark.parametrize('cat',['lldp','cdp'])
def test_controller_history(setup,monkeypatch,cat):
    m,s,cfg=setup
    m.vault.set_secret('branch-snmp',snmp_user='test-user',snmp_auth_proto='sha256',snmp_auth_pass='fixture-auth')
    m.inv.upsert(name='sw',snmp_version='v3')
    monkeypatch.setenv('NETCONFIG_SITE04_POSITIVE_NETWORK_RESOURCES','1');monkeypatch.setenv(a.ENV,'1')
    assert cat not in assignment(s,cfg)
    j=assignment(s,cfg,allow_adjacency_lifecycle=True)[cat];assert j[a.FLAG]
    t=time.time()-25
    assert send(s,cfg,samples(j,[report(cat)],t))['ack']==1
    old=m.db.get_neighbors('sw'); assert old
    assert send(s,cfg,samples(j,[report(cat,(),up=110)],t+1,2))['ack']==2
    r=ctrl.topology_history_detail(m,cfg['site'],cfg['generation'],2)
    assert r['adjacency_lifecycle']['events'][0]['state']=='not_reobserved_in_complete_view'
    assert r['adjacency_lifecycle']['prior_seq']==1
    assert m.db.get_neighbors('sw')==old
    # A subsequent incomplete receipt fences historical comparison.
    assert send(s,cfg,samples(j,site.unknown(cat,reason='timeout'),t+2,3))['ack']==3
    assert send(s,cfg,samples(j,[report(cat,(),up=120)],t+3,4))['ack']==4
    assert ctrl.topology_history_detail(m,cfg['site'],cfg['generation'],4)['adjacency_lifecycle']['events']==[]

@pytest.mark.parametrize('cat',['lldp','cdp'])
@pytest.mark.parametrize('scenario',['gap','unknown','late','job_change','epoch','port_change','disabled'])
def test_reobservation_history(setup,monkeypatch,cat,scenario):
    m,s,cfg=setup
    m.vault.set_secret('branch-snmp',snmp_user='fixture',snmp_auth_proto='sha256',snmp_auth_pass='fixture-auth')
    m.inv.upsert(name='sw',snmp_version='v3')
    monkeypatch.setenv('NETCONFIG_SITE04_POSITIVE_NETWORK_RESOURCES','1');monkeypatch.setenv(a.ENV,'1')
    j=assignment(s,cfg,allow_adjacency_lifecycle=True)[cat];t=time.time()-25
    assert send(s,cfg,samples(j,[report(cat)],t))['ack']==1
    middle=report(cat,(),up=110)
    if scenario=='unknown':
        middle=site.unknown(cat,reason='timeout')[0]
    if scenario=='disabled':
        middle[a.FIELD]['ports'][0][1]=4 if cat=='lldp' else 2
    if scenario=='port_change':
        middle[a.FIELD]['ports'][0][3]='6e6577'
    assert send(s,cfg,samples(j,[middle],t+2,2))['ack']==2
    seq=3
    if scenario=='late':
        assert send(s,cfg,samples(j,site.unknown(cat,reason='timeout'),t+1,seq))['ack']==seq
        seq+=1
    if scenario=='job_change':
        m.vault.set_secret('branch-snmp',snmp_user='fixture',snmp_auth_proto='sha256',snmp_auth_pass='changed-auth')
        j=assignment(s,cfg,allow_adjacency_lifecycle=True)[cat]
    current=report(cat,up=120)
    if scenario=='epoch':
        current[a.FIELD]['identity']['boots']=2
    assert send(s,cfg,samples(j,[current],t+3,seq))['ack']==seq
    view=ctrl.topology_history_detail(m,cfg['site'],cfg['generation'],seq)['adjacency_lifecycle']
    assert any(e['state']=='reobserved_after_visible_gap' for e in view['events'])==(scenario=='gap')
    if scenario=='gap':
        assert view['events'][0]['earliest_seq']==1 and view['prior_seq']==2

@pytest.mark.parametrize('cat',['lldp','cdp'])
def test_no_cross_protocol_mutation(setup,monkeypatch,cat):
    m,s,cfg=setup
    m.vault.set_secret('branch-snmp',snmp_user='fixture',snmp_auth_proto='sha256',snmp_auth_pass='fixture-auth')
    m.inv.upsert(name='sw',snmp_version='v3')
    monkeypatch.setenv('NETCONFIG_SITE04_POSITIVE_NETWORK_RESOURCES','1');monkeypatch.setenv(a.ENV,'1')
    jobs=assignment(s,cfg,allow_adjacency_lifecycle=True);t=time.time()-25;other='cdp' if cat=='lldp' else 'lldp'
    for seq,c in enumerate((cat,other),1):
        assert send(s,cfg,samples(jobs[c],[report(c)],t+seq,seq))['ack']==seq
    original=m.db.get_neighbors('sw'); assert len(original)==2
    assert send(s,cfg,samples(jobs[cat],[report(cat,(),up=110)],t+3,3))['ack']==3
    assert m.db.get_neighbors('sw')==original

@pytest.mark.parametrize('cat',['lldp','cdp'])
def test_partial_sibling_only(cat):
    prior=report(cat,((1,1,'remote'),(2,2,'other')));current=report(cat,((2,2,'other'),),up=110)
    assert {e['port']:e['state'] for e in a.compare(cat,prior,current)}=={'1':'not_reobserved_in_complete_view','2':'reobserved'}


def test_admin_history_view(console,monkeypatch):
    from netconfig.site_collectors import Sites
    from test_web_ux import _device
    m=console.m;m.settings.update(optional_site_collectors=True,optional_site_snmp=True,snmp_poll_interval=60)
    m.vault.create('fixture-only-password',iters=1000);m.unlock_vault('fixture-only-password')
    m.vault.set_secret('branch-snmp',snmp_user='fixture',snmp_auth_proto='sha256',snmp_auth_pass='fixture-auth')
    _device(m,'sw','192.0.2.1',snmp_version='v3',snmp_ref='branch-snmp');s=Sites(m);cfg=s.configure('branch','Branch',['sw'],'tester');cfg['instance']='b'*32
    monkeypatch.setenv('NETCONFIG_SITE04_POSITIVE_NETWORK_RESOURCES','1');monkeypatch.setenv(a.ENV,'1')
    j=assignment(s,cfg,allow_adjacency_lifecycle=True)['lldp'];t=time.time()-25
    for seq,r in enumerate((report('lldp'),report('lldp',(),up=110),report('lldp',up=120)),1):
        assert send(s,cfg,samples(j,[r],t+seq,seq))['ack']==seq
    path=f'/site-snmp-history?site=branch&generation={cfg["generation"]}&seq=3'
    status,headers,body=console.request('GET',path,token=console.session())
    assert status==200 and headers['Cache-Control']=='no-store' and 'Historical adjacency lifecycle' in body
    assert 'reobserved_after_visible_gap' in body and 'Original observation 1' in body and 'fixture-auth' not in body
    assert console.request('GET',path,token=console.session('viewer'))[0]==403

@pytest.mark.parametrize('cat',['lldp','cdp'])
def test_extra_probe_not_called_for_timeout(monkeypatch,cat):
    j=assigned(cat);r=site.unknown(cat,reason='timeout')
    monkeypatch.setattr(a.identity,'identity_sample',lambda *args:(IDENT,100))
    monkeypatch.setattr(a,'_sample',lambda *args:pytest.fail('No extra probes for failed base'))
    assert a.collect(j,lambda *args:copy.deepcopy(r))==r

@pytest.mark.parametrize('cat',['lldp','cdp'])
def test_changed_local_chassis(cat):
    prior=report(cat);new=report(cat,(),up=110)
    new[a.FIELD]['local'][1]='6f74686572'
    assert a.compare(cat,prior,new)[0]['state']=='local_identity_changed_or_unknown'

@pytest.mark.parametrize('cat',['lldp','cdp'])
def test_boundary_inside_table_refused(cat):
    r=report(cat);p=r[a.FIELD];p['boundaries'][0]=a.TABLE[cat]+'.2.1'
    with pytest.raises(ValueError):
        site.validate_result(assigned(cat),[r])
