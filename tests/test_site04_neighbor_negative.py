"""Scoped neighbor invalidation and empty MIB evidence; local SQLite, synthetic SNMP."""
import copy
import ipaddress
import time
import pytest
from netconfig import site04_neighbor_negative as n, site04_durable_inventory as inv, site_snmp, site_snmp_quality as q, site_route_evidence as route, snmp, historical_topology as history
from netconfig.site04_positive_network import raw_key
from test_site_snmp import job
from test_site_snmp_controller import setup,send,samples,count
from test_site04_route_projection import neighbor,neighbor_result
from test_site04_multivrf_path import scopes
from test_site_collectors import console

A=neighbor('192.0.2.1','02:00:00:00:00:01')
B=dict(neighbor('2001:db8::1','02:00:00:00:00:02'),address_family='ipv6',ifindex='2')
IDENT=dict(engine='a'*64,boots=1)
OUT='1.3.6.1.2.1.5.1.0'


def assigned(scope=None):
    return job('route_neighbors',version='v3',credential=dict(username='u',auth_proto='sha256',auth_pass='fixture-auth'),route_scope=scope or scopes()[0],chunked=True,positive_route_resources=True,route_neighbor_negative=True)


def report(j, rows=(), invalid=(), empty=False, up=100):
    if rows:
        r=neighbor_result(j,list(rows))
    else:
        r=site_snmp.unknown('route_neighbors',job=j,reason='empty_unproven' if empty else 'missing_identity')
    if invalid:
        r[0]['detail']=q.encode_resources('missing_identity',{'ip_net_to_physical':'invalid_or_incomplete','ip_net_to_media':'not_collected'},[['ip_net_to_physical',raw_key('ip_neighbors',x)[1],'invalid_snapshot'] for x in invalid],False)
    if empty:
        r[0]['detail']=q.encode_tables('empty_unproven',{'ip_net_to_physical':'empty_unproven','ip_net_to_media':'empty_unproven'})
    r[0][n.FIELD]=dict(identity=IDENT.copy(),uptime_before=up,uptime_after=up+3,invalid=[dict(index=raw_key('ip_neighbors',x)[1],mac=x['mac'],type=2) for x in invalid],empty_boundaries=[OUT]*(2*len(n.EMPTY_ROOTS)) if empty else [])
    return r


@pytest.mark.parametrize('rows,invalid,empty',[([A,B],[],False),([B],[A],False),([],[B],False),([],[],True)])
def test_valid(rows,invalid,empty):
    j=assigned(); r=report(j,rows,invalid,empty); assert site_snmp.validate_result(j,r)==r


@pytest.mark.parametrize('change',['unassigned','wrong_scope','wrong_target','v2c','false_flag','no_positive','no_chunk','no_auth','bad_boot','reversed_uptime','bad_index','bad_mac','zero_mac','multicast_mac','state_only','duplicate','active_conflict','not_gap','truncated','denied','legacy_positive'])
def test_wire_refusal(change):
    j=assigned();r=report(j,[B],[A]);p=r[0][n.FIELD]
    if change=='unassigned':
        j.pop(n.FLAG)
    elif change=='wrong_scope':
        j['route_scope']=scopes()[1]
    elif change=='wrong_target':
        j['target']='ip_neighbors'
    elif change=='v2c':
        j['version']='v2c'
    elif change=='false_flag':
        j[n.FLAG]=False
    elif change=='no_positive':
        j.pop('positive_route_resources')
    elif change=='no_chunk':
        j.pop('chunked')
    elif change=='no_auth':
        j['credential']=dict(username='u')
    elif change=='bad_boot':
        p['identity']['boots']=True
    elif change=='reversed_uptime':
        p['uptime_after']=99
    elif change=='bad_index':
        p['invalid'][0]['index']='1.1.4.192.0.2.256'
    elif change=='bad_mac':
        p['invalid'][0]['mac']='bad'
    elif change=='zero_mac':
        p['invalid'][0]['mac']='00:00:00:00:00:00'
    elif change=='multicast_mac':
        p['invalid'][0]['mac']='01:00:00:00:00:01'
    elif change=='state_only':
        p['invalid'][0]['type']=5
    elif change=='duplicate':
        p['invalid']*=2
    elif change=='active_conflict':
        p['invalid'][0]['index']=raw_key('ip_neighbors',B)[1]
    elif change=='not_gap':
        r[0]['detail']=neighbor_result(j,[B])[0]['detail']
    elif change=='truncated':
        r[0]['detail']=q.encode_resources('missing_identity',{'ip_net_to_physical':'invalid_or_incomplete','ip_net_to_media':'not_collected'},[['ip_net_to_physical',raw_key('ip_neighbors',A)[1],'invalid_snapshot']],True)
    elif change=='denied':
        r[0]['detail']=q.encode_tables('missing_identity',{'ip_net_to_physical':'invalid_or_incomplete','ip_net_to_media':'reported_access_denied'})
    elif change=='legacy_positive':
        r=neighbor_result(j,[dict(A,source='ipNetToMediaTable',neighbor_type='',state='')]);r[0]['detail']=q.encode_tables('partial_coverage',{'ip_net_to_physical':'empty_unproven','ip_net_to_media':'walk_values_returned'});r[0][n.FIELD]=p
    with pytest.raises(ValueError):
        site_snmp.validate_result(j,r)


@pytest.mark.parametrize('change',['short','null','inside_modern','inside_legacy','nonadvancing','legacy_not_collected','timeout','gap','mixed'])
def test_empty_refusal(change):
    j=assigned();r=report(j,empty=True);p=r[0][n.FIELD]
    if change=='short':
        p['empty_boundaries'].pop()
    elif change=='null':
        p['empty_boundaries'][0]=None
    elif change=='inside_modern':
        p['empty_boundaries'][0]=n.MODERN+'.1.4.1'
    elif change=='inside_legacy':
        p['empty_boundaries'][6]=n.LEGACY+'.1.2.1'
    elif change=='nonadvancing':
        p['empty_boundaries'][0]='1.3.6.1.2.1.4.1'
    elif change=='legacy_not_collected':
        r[0]['detail']=q.encode_tables('empty_unproven',{'ip_net_to_physical':'empty_unproven','ip_net_to_media':'not_collected'})
    elif change=='timeout':
        r[0]['detail']=q.encode_tables('timeout',{'ip_net_to_physical':'empty_unproven','ip_net_to_media':'no_response'})
    elif change=='gap':
        r[0]['detail']=q.encode_resources('empty_unproven',{'ip_net_to_physical':'empty_unproven','ip_net_to_media':'empty_unproven'},[['ip_net_to_physical',raw_key('ip_neighbors',A)[1],'missing_identity']],False)
    elif change=='mixed':
        p['invalid']=[dict(index=raw_key('ip_neighbors',A)[1],mac=A['mac'],type=2)]
    with pytest.raises(ValueError):
        site_snmp.validate_result(j,r)


@pytest.mark.parametrize('mode',['empty','positive','invalid','ipv6_invalid','changed_mac','changed_type','incomplete','zero_mac','no_instance','boot','uptime','second_sweep','legacy_inside','timeout','denied','null'])
def test_actual_collector(monkeypatch,mode):
    j=assigned(); calls=[]; exact_calls=[]; id_calls=[]; engine=b'fixture-engine'; a=B if mode=='ipv6_invalid' else A; idx=raw_key('ip_neighbors',a)[1]; addr=ipaddress.ip_address(a['ip']); mac=bytes.fromhex(a['mac'].replace(':',''))
    empty=mode in {'empty','second_sweep','legacy_inside','timeout','denied','null'}
    def get(host,oids,**kw):
        assert kw['v3'].context_name==j['route_scope']['context_name'].encode()
        names=[o.lstrip('.') for o in oids]
        if n.identity.ENGINE_ID.lstrip('.') in names:
            id_calls.append(1);boot=2 if mode=='boot' and len(id_calls)>1 else 1; tick=99 if mode=='uptime' and len(id_calls)>1 else 100+len(id_calls)
            kw['v3']._engines[(host,j['port'])]=(engine,boot,tick)
            return list(zip(oids,[engine,boot,tick], strict=False))
        exact_calls.append(names)
        assert all(o.endswith('.'+idx) for o in names)
        assert [o.split('.')[-len(idx.split('.'))-1] for o in names]==['4','6']
        return list(zip(oids,[b'\x02\x00\x00\x00\x00\x09' if mode=='changed_mac' and len(exact_calls)>1 else b'\0'*6 if mode=='zero_mac' else mac,3 if mode=='changed_type' and len(exact_calls)>1 or mode=='incomplete' else None if mode=='no_instance' else 2], strict=False))
    def walk(host,columns,**kw):
        assert kw['v3'].context_name==j['route_scope']['context_name'].encode()
        if empty:
            return {}
        values={2:1 if addr.version==4 else 2,3:addr.packed,4:mac,6:3 if mode in {'positive','incomplete'} else 2,7:7 if mode=='incomplete' else 1}
        return {idx:{col:values[int(col.split('.')[-1])] for col in columns}}
    def nxt(host,params,oids,eng,*args):
        assert snmp._STRICT_WALKS.get();cursor=oids[0].lstrip('.');calls.append(cursor)
        if mode=='second_sweep' and len(calls)>len(n.EMPTY_ROOTS):
            return [(n.MODERN+'.1.4.'+idx,1)]
        if mode=='legacy_inside' and cursor==n.LEGACY:
            return [(n.LEGACY+'.1.2.1',1)]
        if mode=='timeout':
            raise snmp.SNMPNoResponse('fixture')
        if mode=='denied':
            raise snmp.SNMPAccessError('fixture')
        return [(OUT,None if mode=='null' else 1)]
    monkeypatch.setattr(snmp,'get_oids',get);monkeypatch.setattr(snmp,'_walk_table_impl',walk);monkeypatch.setattr(snmp,'getnext_v3',nxt)
    r=site_snmp.collect(j)[0]
    assert (n.FIELD in r)==(mode in {'empty','positive','invalid','ipv6_invalid'}),r
    if mode=='empty':
        assert calls==[c for _,c in n.EMPTY_ROOTS*2] and r['status']=='unknown'
    if mode in {'invalid','ipv6_invalid'}:
        assert len(exact_calls)==2 and r[n.FIELD]['invalid'][0]['index']==idx


def enable(setup,monkeypatch):
    m,s,cfg=setup;monkeypatch.setenv(inv.FLAG,'1');monkeypatch.setenv(n.ENV,'1');monkeypatch.setenv('NETCONFIG_SITE04_POSITIVE_ROUTE_RESOURCES','1')
    m.vault.set_secret('branch-snmp',snmp_user='u',snmp_auth_proto='sha256',snmp_auth_pass='fixture-auth',snmp_route_contexts=scopes());m.inv.upsert(name='sw',snmp_version='v3')
    def jobs(**kw):
        return s.assignment(cfg['site'],cfg['token'],cfg['instance'],allow_routes=True,allow_route_neighbors=True,allow_positive_routes=True,**kw)['jobs']
    assert not any(j['target']=='route_neighbors' for j in jobs())
    return m,s,cfg,{j['route_scope']['context_name']:j for j in jobs(allow_route_neighbor_negative=True) if j['target']=='route_neighbors'}


def checkpoint(m,j):
    return next(s for s in inv.view(m,'branch')['scopes'] if s['category']=='route_neighbors' and s['scope']==route.job_scope(j))


def rows(m,j):
    return {(r['ip'],r['ifindex'],r['mac']):r for r in checkpoint(m,j)['resources']}


def test_durable_empty_and_invalid(setup,monkeypatch):
    m,s,cfg,ns=enable(setup,monkeypatch);j=ns['ctx-red'];t=time.time();send(s,cfg,samples(j,report(j,[A,B]),t))
    monkeypatch.setattr(inv.time,'time',lambda:t+10)
    send(s,cfg,samples(j,report(j,[B],[A],up=104),t+1,2));a=rows(m,j)[(A['ip'],A['ifindex'],A['mac'])]
    assert a['observed_at']==t and a['neighbor_invalidation_observation']['receipt']['seq']==2 and a['latest_reason']=='explicit_invalidated_neighbor_mapping'
    send(s,cfg,samples(j,report(j,empty=True,up=108),t+2,3));cp=checkpoint(m,j)
    assert cp['neighbor_empty_observation']['receipt']['seq']==3 and len(cp['resources'])==2
    assert all(x['latest_reason']=='scoped_empty_neighbor_mib_observed' for x in cp['resources'])
    assert count(m,'site_snmp_projection')==0 and history.graph(m,'branch',time.time())['routes']==[]
    send(s,cfg,samples(j,site_snmp.unknown('route_neighbors',job=j,reason='timeout'),t+3,4));assert 'neighbor_empty_observation' not in checkpoint(m,j)
    send(s,cfg,samples(j,report(j,[A],up=112),t+4,5));assert 'neighbor_invalidation_observation' not in rows(m,j)[(A['ip'],A['ifindex'],A['mac'])]


@pytest.mark.parametrize('case',['mac','ifindex','family','boot','uptime','no_anchor','timeout_between','delayed','late'])
def test_no_false_invalidation(setup,monkeypatch,case):
    m,s,cfg,ns=enable(setup,monkeypatch);j=ns['ctx-red'];t=time.time();r=report(j,[A])
    if case=='no_anchor':
        r[0].pop(n.FIELD)
    send(s,cfg,samples(j,r,t));monkeypatch.setattr(inv.time,'time',lambda:t+(200 if case=='delayed' else 10))
    other=dict(A)
    if case=='mac':
        other['mac']='02:00:00:00:00:09'
    elif case=='ifindex':
        other['ifindex']='9'
    elif case=='family':
        other=B
    r=report(j,invalid=[other],up=104)
    if case=='boot':
        r[0][n.FIELD]['identity']['boots']=2
    elif case=='uptime':
        r[0][n.FIELD]['uptime_before']=99
    seq=2
    if case=='timeout_between':
        send(s,cfg,samples(j,site_snmp.unknown('route_neighbors',job=j,reason='timeout'),t+1,2));seq=3
    send(s,cfg,samples(j,r,t-1 if case=='late' else t+2,seq))
    assert all('neighbor_invalidation_observation' not in x for x in checkpoint(m,j)['resources'])


def test_scope_and_rollback(setup,monkeypatch):
    from netconfig import site_snmp_controller as controller
    m,s,cfg,ns=enable(setup,monkeypatch);red=ns['ctx-red'];blue=ns['ctx-blue'];t=time.time();send(s,cfg,samples(red,report(red,[A]),t));send(s,cfg,samples(blue,report(blue,[A]),t+0.1,2))
    monkeypatch.setattr(inv.time,'time',lambda:t+5);real=inv._save
    def fail(*a,**kw):
        real(*a,**kw);raise RuntimeError('fixture rollback')
    monkeypatch.setattr(inv,'_save',fail)
    with pytest.raises(RuntimeError):
        send(s,cfg,samples(red,report(red,empty=True,up=104),t+1,3))
    assert 'neighbor_empty_observation' not in checkpoint(m,red)
    monkeypatch.setattr(inv,'_save',real);monkeypatch.setattr(controller,'ARCHIVE_ROWS',1);controller.project(m,'branch')
    assert checkpoint(m,red)['neighbor_empty_observation']['receipt']['seq']==3 and 'neighbor_empty_observation' not in checkpoint(m,blue)
    assert count(m,'site_snmp_history')==1


def test_admin_view(console,monkeypatch):
    from netconfig.site_collectors import Sites
    from test_web_ux import _device
    m=console.m;m.settings.update(optional_site_collectors=True,optional_site_snmp=True,snmp_poll_interval=60);m.vault.create('fixture-only-password',iters=1000);m.unlock_vault('fixture-only-password');m.vault.set_secret('branch-snmp',community='fixture-community');_device(m,'sw','192.0.2.1',snmp_version='v2c',snmp_ref='branch-snmp');s=Sites(m);cfg=s.configure('branch','Branch',['sw'],'tester');cfg['instance']='b'*32
    m,s,cfg,ns=enable((m,s,cfg),monkeypatch);j=ns['ctx-red'];t=time.time();send(s,cfg,samples(j,report(j,[A]),t));send(s,cfg,samples(j,report(j,invalid=[A],up=104),time.time(),2));send(s,cfg,samples(j,report(j,empty=True,up=108),time.time(),3))
    path='/site-snmp-history?site=branch&view=inventory';status,headers,body=console.request('GET',path,token=console.session())
    assert status==200 and headers['Cache-Control']=='no-store' and 'Scoped empty neighbor MIB views' in body and 'historical explicit invalidated cache mapping receipt' in body
    assert 'fixture-auth' not in body and console.request('GET',path,token=console.session('viewer'))[0]==403


def test_epoch_boundary_after_intervening_empty_or_unknown(setup,monkeypatch):
    m,s,cfg,ns=enable(setup,monkeypatch);j=ns['ctx-red'];t=time.time();send(s,cfg,samples(j,report(j,[A]),t));monkeypatch.setattr(inv.time,'time',lambda:t+10)
    send(s,cfg,samples(j,report(j,empty=True,up=104),t+1,2))
    send(s,cfg,samples(j,site_snmp.unknown('route_neighbors',job=j,reason='timeout'),t+2,3))
    r=report(j,[B],up=108);r[0][n.FIELD]['identity']['boots']=2
    send(s,cfg,samples(j,r,t+3,4));cp=checkpoint(m,j)
    assert cp['boundary']=='authenticated_neighbor_epoch_discontinuity' and len(cp['resources'])==1 and cp['resources'][0]['ip']==B['ip']


def test_unbracketed_positive_after_anchor_not_eligible(setup,monkeypatch):
    m,s,cfg,ns=enable(setup,monkeypatch);j=ns['ctx-red'];t=time.time();send(s,cfg,samples(j,report(j,[A]),t));monkeypatch.setattr(inv.time,'time',lambda:t+10)
    send(s,cfg,samples(j,neighbor_result(j,[A]),t+1,2));send(s,cfg,samples(j,report(j,invalid=[A],up=104),t+2,3))
    assert not any('neighbor_invalidation_observation' in r for r in checkpoint(m,j)['resources'])


def test_delayed_empty_and_disable(setup,monkeypatch):
    m,s,cfg,ns=enable(setup,monkeypatch);j=ns['ctx-red'];t=time.time();send(s,cfg,samples(j,report(j,[A]),t));monkeypatch.setattr(inv.time,'time',lambda:t+200)
    send(s,cfg,samples(j,report(j,empty=True,up=104),t+1,2));assert 'neighbor_empty_observation' not in checkpoint(m,j)
    assert checkpoint(m,j)['resources'][0]['observed_at']==t
    send(s,cfg,samples(j,report(j,empty=True,up=108),t+199,3));assert 'neighbor_empty_observation' in checkpoint(m,j)
    monkeypatch.delenv(n.ENV);s.assignment(cfg['site'],cfg['token'],cfg['instance'],allow_routes=True,allow_route_neighbors=True,allow_positive_routes=True,allow_route_neighbor_negative=True)
    assert not inv.view(m,'branch')['scopes']


def test_same_index_new_mac_is_not_invalidation(setup,monkeypatch):
    m,s,cfg,ns=enable(setup,monkeypatch);j=ns['ctx-red'];t=time.time();send(s,cfg,samples(j,report(j,[A]),t));monkeypatch.setattr(inv.time,'time',lambda:t+10)
    new=dict(A,mac='02:00:00:00:00:09');send(s,cfg,samples(j,report(j,[new],up=104),t+1,2))
    rr=rows(m,j);assert rr[(A['ip'],A['ifindex'],A['mac'])]['latest_reason']=='mapping_changed'
    assert all('neighbor_invalidation_observation' not in r for r in rr.values())


def test_legacy_positive_not_empty(monkeypatch):
    j=assigned();a=dict(A,source='ipNetToMediaTable',neighbor_type='',state='')
    r=neighbor_result(j,[a]);r[0]['detail']=q.encode_tables('partial_coverage',{'ip_net_to_physical':'empty_unproven','ip_net_to_media':'walk_values_returned'})
    monkeypatch.setattr(n.identity,'identity_sample',lambda *args:(IDENT,100))
    monkeypatch.setattr(n.boundary,'_next',lambda *args:pytest.fail('Legacy positive must not probe empty'))
    assert n.collect(j,lambda *args:copy.deepcopy(r))==r
