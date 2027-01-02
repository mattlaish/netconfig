"""SITE-04 route evidence / empty proof and Unknown history contract."""
import time
import pytest
from netconfig import site_route_evidence as route, site_snmp, snmp, historical_topology as history, site_snmp_controller as site
from test_site_snmp import job
from test_site_snmp_controller import setup, assignment, send, samples, result, count
from test_interface_channels import row
from test_site_collectors import console, setup as console_setup
from urllib.parse import urlencode

V4='1.4.192.0.2.0.24.2.0.0.1.4.192.0.2.1'
V6='2.16.32.1.13.184.0.0.0.0.0.0.0.0.0.0.0.0.64.2.0.0.0.0'


def proof(indexes):
    return dict(context=route.CONTEXT,count_before=len(indexes),count_after=len(indexes),uptime_before=100,uptime_after=101,
                rows=[dict(index=i,**route.parse_index(i),ifindex=1,type=4 if i==V4 else 3,protocol=2,status=1) for i in indexes])


def mock_walk(monkeypatch, indexes, *, count_after=None, uptime_after=101, missing=False):
    n=len(indexes); values=iter([(n,100),(n if count_after is None else count_after,uptime_after)])
    def get(host,oids,**kwargs):
        assert snmp._STRICT_WALKS.get()
        a,b=next(values)
        return [(oids[0],a),(oids[1],b)]
    def walk(host,root,**kwargs):
        assert snmp._STRICT_WALKS.get()
        col=int(root.split('.')[-1]); nums={7:1,8:4,9:2,17:1}
        return [(root+'.'+i,str(nums[col])) for i in indexes if not (missing and col==9)]
    monkeypatch.setattr(snmp,'get_oids',get)
    monkeypatch.setattr(snmp,'walk_subtree',walk)


@pytest.mark.parametrize('indexes',[[V4],[V6],[V4,V6],[]])
def test_worker_positive_count_and_ipv4_ipv6(monkeypatch,indexes):
    mock_walk(monkeypatch,indexes)
    r=site_snmp.collect(job('routes'))
    assert r[0]['status']=='observed'
    assert r[0]['evidence']['count_before']==len(indexes)
    assert r[0]['evidence']['context']==route.CONTEXT
    assert {x['index'] for x in r[0]['evidence']['rows']}==set(indexes)
    assert site_snmp.validate_result(job('routes'),r)==r


@pytest.mark.parametrize('opts',[dict(count_after=0),dict(uptime_after=99),dict(missing=True)])
def test_unstable_incomplete_view_unknown(monkeypatch,opts):
    mock_walk(monkeypatch,[V4],**opts)
    response=site_snmp.collect(job('routes'))
    reason='invalid_snapshot' if opts.get('missing') else 'unstable_snapshot'
    expected=site_snmp.unknown('routes',reason=reason)
    from netconfig import site_snmp_quality as quality
    diagnostic=quality.decode(response[0]['detail'])
    assert diagnostic['reason']==reason and 'route_rows' in diagnostic['tables']
    assert [dict(response[0],detail=expected[0]['detail'])]==expected


@pytest.mark.parametrize('mutator',[lambda p:p.update(count_after=0),lambda p:p.update(context='default'),lambda p:p['rows'][0].update(destination_prefix='0.0.0.0/0'),lambda p:p['rows'][0].update(status=2),lambda p:p['rows'].append(p['rows'][0]),lambda p:p['rows'][0].update(index='01'+V4[1:])])
def test_bad_proof_rejected(mutator):
    p=proof([V4]);mutator(p)
    with pytest.raises(ValueError):
        site_snmp.validate_result(job('routes'),result('routes',p))


def test_missing_count_never_empty(monkeypatch):
    monkeypatch.setattr(snmp,'get_oids',lambda *a,**kw:[])
    assert site_snmp.collect(job('routes'))==site_snmp.unknown('routes',job=job('routes'),reason='missing_count_proof',unreturned=True)


def test_route_assignment_archive_empty_unknown_and_replay(setup):
    m,s,cfg=setup
    assert 'routes' not in assignment(s,cfg)
    assert 'routes' not in assignment(s,cfg,allow_routes=True,allow_snmp=False)
    j=assignment(s,cfg,allow_routes=True)['routes']; t=time.time()-20
    payload=samples(j,result('routes',proof([V4,V6])),t)
    assert send(s,cfg,payload)=={'ack':1}
    assert send(s,cfg,payload)=={'ack':1}
    g=history.graph(m,'branch',t+1)
    assert len(g['routes'])==2 and not g['edges']
    assert {x['destination_prefix'] for x in g['routes']}=={'192.0.2.0/24','2001:db8::/64'}
    assert count(m,'site_snmp_projection')==0
    assert send(s,cfg,samples(j,result('routes',proof([])),t+2,2))=={'ack':2}
    g=history.graph(m,'branch',t+3)
    assert not g['routes'] and g['nodes'][0]['observations']['routes']['state']=='observed'
    assert send(s,cfg,samples(j,site_snmp.unknown('routes'),t+4,3))=={'ack':3}
    g=history.graph(m,'branch',t+5)
    assert not g['routes'] and g['nodes'][0]['observations']['routes']['state']=='unavailable'
    assert count(m,'site_snmp_history')==3
    assert len(site.topology_history(m,'branch'))==3
    assert site.topology_history_detail(m,'branch',cfg['generation'],3)['status']=='unknown'
    assert len(history.graph(m,'branch',t+1)['routes'])==2


def test_no_typed_unknown_without_resource_or_with_conflict(setup):
    m,s,cfg=setup; j=assignment(s,cfg)['interfaces']; t=time.time()-600
    send(s,cfg,samples(j,site_snmp.unknown('interfaces'),t))
    assert count(m,'sensor_channel_samples')==0
    assert count(m,'site_snmp_history')==1
    send(s,cfg,samples(j,result('interfaces',[row()]),t+1,2))
    send(s,cfg,samples(j,result('interfaces',[row()]),t+1,3))
    before=count(m,'sensor_channel_samples')
    send(s,cfg,samples(j,site_snmp.unknown('interfaces'),t+2,4))
    assert count(m,'sensor_channel_samples')==before
    assert count(m,'site_snmp_history')==4


def test_explicit_v3_scope_and_rotation(setup,monkeypatch):
    m,s,cfg=setup
    secret=dict(snmp_user='route-user',snmp_auth_proto='sha256',snmp_auth_pass='fixture-auth',snmp_route_context='vrf-blue',snmp_route_vrf='BLUE')
    m.vault.set_secret('branch-snmp',**secret)
    m.inv.upsert(name='sw',snmp_version='v3')
    jobs=assignment(s,cfg,allow_routes=True); j=jobs['routes']; t=time.time()-10
    assert 'route_scope' not in jobs['interfaces']
    assert j['route_scope']=={'context_name':'vrf-blue','vrf_label':'BLUE'}
    with pytest.raises(ValueError):
        site_snmp.validate_result(j,result('routes',proof([V4])))
    with pytest.raises(ValueError):
        site_snmp.validate_result(j,site_snmp.unknown('routes'))
    evidence=proof([V4]);evidence.update(route.mapped_scope('vrf-blue','BLUE'))
    assert send(s,cfg,samples(j,result('routes',evidence),t))=={'ack':1}
    assert history.graph(m,'branch',t+1)['routes'][0]['vrf_label']=='BLUE'
    unknown=site_snmp.unknown('routes',job=j)
    assert send(s,cfg,samples(j,unknown,t+2,2))=={'ack':2}
    node=history.graph(m,'branch',t+3)['nodes'][0]
    assert node['observations']['routes']['scope']['vrf_label']=='BLUE'
    secret.update(snmp_route_context='vrf-red',snmp_route_vrf='RED')
    m.vault.set_secret('branch-snmp',**secret)
    newer=assignment(s,cfg,allow_routes=True)
    assert newer['routes']['key']!=j['key']
    # Old assignment cannot be reinterpreted as a new scope.
    assert send(s,cfg,samples(j,result('routes',evidence),t+4,3))=={'ack':3}
    assert count(m,'site_snmp_history')==2
    assert 'routes' not in assignment(s,cfg,allow_routes=False)
    m.settings['optional_site_snmp']=False
    assert not assignment(s,cfg,allow_routes=True)


@pytest.mark.parametrize('cred',[{'username':'u'}, {'community':'c'}])
def test_context_requires_v3_auth(cred):
    j=job('routes',version='v3' if 'username' in cred else 'v2c',credential=cred,route_scope={'context_name':'ctx','vrf_label':'blue'})
    with pytest.raises(ValueError):
        site_snmp.validate_job(j)


@pytest.mark.parametrize('privacy',[False,True])
@pytest.mark.parametrize('wrong_context',[False,True])
def test_v3_context_wire_identity(monkeypatch,privacy,wrong_context):
    import struct
    import hashlib
    import hmac
    from test_site_snmp import response_pdu
    oid=snmp.SYS['sysUpTime']; engine=(b'engine-test',5,200); auth_key=b'a'*20; priv_key=b'b'*16
    params=snmp.V3Params('test','sha1','fixture-auth','aes128' if privacy else None,'fixture-priv' if privacy else None,context_name='vrf-blue')
    monkeypatch.setattr(snmp,'_localized_for',lambda *a:(hashlib.sha1,12,auth_key,priv_key))
    def exchange(host,port,payload,timeout,retries):
        _,top,_=snmp.decode(payload); mid=top[1][1][0][1]
        if privacy:
            _,sec,_=snmp.decode(top[2][1]); salt=sec[5][1]
            _,scope,_=snmp.decode(snmp.aes.cfb128_decrypt(priv_key,struct.pack('>II',engine[1],engine[2])+salt,top[3][1]))
        else:
            scope=top[3][1]
        assert scope[1][1]==b'vrf-blue'
        scoped=snmp.enc_seq(snmp.enc_octet(engine[0]),snmp.enc_octet(b'vrf-red' if wrong_context else b'vrf-blue'),response_pdu(mid,oid))
        salt=b'p'*8 if privacy else b''
        if privacy:
            scoped=snmp.aes.cfb128_encrypt(priv_key,struct.pack('>II',engine[1],engine[2])+salt,scoped)
        sec=snmp._usm_params(engine[0],engine[1],engine[2],b'test',bytes(12),salt)
        body=snmp._v3_message(mid,bytes([3 if privacy else 1]),sec,scoped,privacy)
        _,fields=snmp._strict_v3_header(body,mid,encrypted=privacy); start,end=fields[4]
        return body[:start]+hmac.new(auth_key,body,hashlib.sha1).digest()[:12]+body[end:]
    monkeypatch.setattr(snmp,'_udp_exchange',exchange)
    with snmp.strict_walks():
        if wrong_context:
            with pytest.raises(snmp.SNMPError,match='scoped response identity'):
                snmp._v3_request('x',params,[oid],snmp.GET_REQUEST,engine)
        else:
            assert snmp._v3_request('x',params,[oid],snmp.GET_REQUEST,engine)==[(oid,60)]


def test_http_route_history_and_unknown_scope(console):
    _,cfg=console_setup(console);m=console.m;m.settings['optional_site_snmp']=True
    from test_historical_topology import archive
    t=time.time()-10
    e=proof([V4]); e.update(route.mapped_scope('ctx','BLUE'))
    archive(m,cfg,1,'remote','routes',t,e)
    archive(m,cfg,2,'remote','vendor',t+1,None,status='unknown')
    token=console.session(); base='/site-snmp-history?'+urlencode(dict(site='branch'))
    status,_,body=console.request('GET',base+'&'+urlencode(dict(view='graph',as_of=t+2)),token=token)
    assert status==200 and 'Historical route evidence' in body and '192.0.2.0/24' in body and 'BLUE' in body
    status,_,body=console.request('GET',base+'&scope=all',token=token)
    assert status==200 and 'vendor' in body and 'unknown' in body
    detail=base+'&'+urlencode(dict(scope='all',generation=cfg['generation'],seq=2))
    status,_,body=console.request('GET',detail,token=token)
    assert status==200 and 'Collection Unknown is retained' in body
    assert console.request('GET',detail,token=console.session('viewer'))[0]==403


def test_vault_context_mapping_http(console):
    m=console.m
    if not m.vault.exists():
        m.vault.create('fixture-password',iters=1000)
    m.unlock_vault('fixture-password')
    m.vault.set_secret('route-test',snmp_user='route-user',snmp_auth_proto='sha256',snmp_auth_pass='fixture-auth')
    token=console.session(); payload=dict(csrf='ux-csrf',name='route-test',snmp_route_context='ctx-blue',snmp_route_vrf='BLUE')
    status,_,body=console.request('GET','/vault?edit=route-test',token=token)
    assert status==200 and 'snmp_route_context' in body
    status,_,_=console.request('POST','/vault-secret-save',form=payload,token=token)
    assert status in (302,303)
    assert m.vault.get_secret('route-test')['snmp_route_vrf']=='BLUE'
    console.request('POST','/vault-secret-save',form=dict(csrf='ux-csrf',name='route-test',clear_snmp_route_scope='1'),token=token)
    assert 'snmp_route_vrf' not in m.vault.get_secret('route-test')


def test_route_worker_real_loopback_v2c():
    """Real UDP GET/GETNEXT, isolated worker subprocess; no network device."""
    import socket
    import threading
    from netconfig import monitor_schedule
    sock=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
    sock.bind(('127.0.0.1',0));port=sock.getsockname()[1];sock.settimeout(5)
    errors=[]
    community='loopback-route-fixture'
    count_oid=route.COUNT
    uptime_oid=snmp.SYS['sysUpTime']
    values={f'.{route.BASE}.{col}.{V4}':snmp.enc_int(value) for col,value in [(7,1),(8,4),(9,2),(17,1)]}
    sorted_oids=sorted(values,key=snmp._oid_order)
    def responder():
        try:
            # Two scalar requests and four one-row walks with a terminating GETNEXT each.
            for _ in range(10):
                data,addr=sock.recvfrom(65535);_,req,_=snmp.decode(data)
                assert req[1][1]==community.encode()
                tag,pdu=req[2]; pairs=[]
                for oid,_ in snmp._extract_varbinds(pdu):
                    if tag==snmp.GET_REQUEST:
                        out=oid
                        value=snmp._tlv(snmp.GAUGE32,b'\x01') if oid==count_oid else snmp._tlv(snmp.TIMETICKS,b'\x64')
                        assert oid in {count_oid,uptime_oid}
                    else:
                        out=next((x for x in sorted_oids if snmp._oid_order(x)>snmp._oid_order(oid)),'.1.3.6.1.2.1.4.24.8.0')
                        value=values.get(out,snmp.enc_int(0))
                    pairs.append(snmp.enc_seq(snmp.enc_oid(out),value))
                resp=snmp._tlv(snmp.GET_RESPONSE,snmp.enc_int(pdu[0][1])+snmp.enc_int(0)+snmp.enc_int(0)+snmp.enc_seq(*pairs))
                sock.sendto(snmp.enc_seq(snmp.enc_int(1),snmp.enc_octet(community),resp),addr)
        except Exception as exc:
            errors.append(exc)
        finally:
            sock.close()
    thread=threading.Thread(target=responder,daemon=True);thread.start()
    proc=monitor_schedule.CheckProcess(job('routes',host='127.0.0.1',port=port,credential={'community':community},hard_deadline=90))
    try:
        until=time.monotonic()+6
        while not proc.done() and time.monotonic()<until:
            time.sleep(.01)
        assert proc.done()
        r=proc.result();assert r[0]['status']=='observed'
        assert r[0]['evidence']['rows'][0]['destination_prefix']=='192.0.2.0/24'
        assert community not in str(r)
    finally:
        proc.stop();thread.join(timeout=6)
    assert not errors and not thread.is_alive()


def test_pg_route_dispatch_refused_preserves_other_jobs(setup,monkeypatch):
    m,s,cfg=setup
    state=dict(m.db.conn.execute('SELECT * FROM site_collectors WHERE site=?',('branch',)).fetchone())
    monkeypatch.setattr(site,'feature_enabled',lambda *args:True)
    monkeypatch.setattr(site,'is_authority',lambda *args:True)
    monkeypatch.setattr(site,'vault_ready',lambda *args:True)
    monkeypatch.setattr(m.db,'dialect','postgres')
    jobs=site.credential_jobs(m,m.inv.get('sw'),state)
    assert 'routes' not in {j['target'] for j in jobs}
    assert {'interfaces','system'}<={j['target'] for j in jobs}
