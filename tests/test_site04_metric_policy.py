"""SITE-04 V3 optional metrics, positive RT policy, and PG admission contract."""
import socket
import threading
import time
from types import SimpleNamespace
from urllib.parse import urlencode

import pytest

from netconfig import site_route_evidence as route, site_route_policy as policy, site_contract as contract
from netconfig import site_roster, site_snmp, site_snmp_controller as site, historical_topology as history, snmp
from netconfig.site_agent import _validate_assignment_jobs
from netconfig import monitor_schedule
from test_site_snmp_controller import setup, assignment, send, samples, result, count
from test_site04_route_history import V4, V6, proof
from test_site04_recursive_candidates import evidence
from test_site04_multivrf_path import scopes, mapped
from test_site_snmp import job
from test_historical_topology import archive
from test_site_collectors import console, setup as console_setup


def rt_index(name, direction, index=1):
    return '.'.join(map(str,[len(name),*name.encode('ascii'),index,direction]))


def rt_row(name, direction, value=b'65000:100', status=1, index=1):
    key=rt_index(name,direction,index)
    return dict(index=key,**policy.parse_index(key),target_hex=value.hex(),status=status)


def rt_proof(*rows):
    return dict(state='observed',rows=list(rows))


def metric_proof(specs=None, metrics=None):
    p=evidence(specs or [('203.0.113.0/24','192.0.2.1',1,4),('203.0.113.0/24','192.0.2.2',2,4)])
    for row, vector in zip(p['rows'],metrics or [[10,-1,-1,-1,-1]]*len(p['rows']), strict=False):
        row['metrics']=list(vector)
    return p


def fake_walk(monkeypatch, indexes, *, metric_partial=False, malformed=False, rt_rows=(), rt_partial=False, expected_context=None):
    n=len(indexes)
    def get(host,oids,**kw):
        return [(oids[0],n),(oids[1],100)]
    calls=[]
    def walk(host,root,**kw):
        assert snmp._STRICT_WALKS.get()
        if expected_context is not None:
            assert kw['v3'].context_name==expected_context.encode()
        calls.append(root)
        col=int(root.split('.')[-1])
        if root.startswith(policy.BASE+'.'):
            assert kw['raw_values'] is True
            return [(root+'.'+r['index'],bytes.fromhex(r['target_hex']) if col==4 else r['status']) for i,r in enumerate(rt_rows) if not(rt_partial and col==6 and i==0)]
        if col in route.METRIC_COLUMNS:
            assert kw['raw_values'] is True
            return [(root+'.'+i, 'bad' if malformed else 10 if col==12 else -1) for k,i in enumerate(indexes) if not(metric_partial and col==12 and k==0)]
        return [(root+'.'+i,str({7:1,8:4,9:2,17:1}[col])) for i in indexes]
    monkeypatch.setattr(snmp,'get_oids',get)
    monkeypatch.setattr(snmp,'walk_subtree',walk)
    return calls


def test_metric_negotiation_legacy_and_end_to_end_archive(setup,monkeypatch):
    m,s,cfg=setup
    old=assignment(s,cfg,allow_routes=True)['routes']
    new=assignment(s,cfg,allow_routes=True,allow_route_metrics=True)['routes']
    assert 'route_metrics' not in old and new['route_metrics'] is True and new['key']==old['key']
    assert _validate_assignment_jobs([new])[new['key']]==new
    assert all('route_metrics' not in j for j in assignment(s,cfg,allow_routes=True,allow_route_metrics=True).values() if j['target']!='routes')
    calls=fake_walk(monkeypatch,[V4,V6])
    response=site_snmp.collect(new)
    assert response[0]['status']=='observed'
    assert all(r['metrics']==[10,-1,-1,-1,-1] for r in response[0]['evidence']['rows'])
    assert len(calls)==9 and not any(root.startswith(policy.BASE) for root in calls)
    t=time.time();payload=samples(new,response,t)
    ack=send(s,cfg,payload);assert ack['ack']==len(payload)
    assert send(s,cfg,payload)==ack and count(m,'site_snmp_history')==1
    g=history.graph(m,'branch',time.time())
    assert len(g['routes'])==2 and all(r['hardware_fib']=='unverified' for r in g['routes'])
    assert all(r['metrics'][1]==-1 for r in g['routes'])
    calls.clear();assert 'metrics' not in site_snmp.collect(old)[0]['evidence']['rows'][0] and len(calls)==4


@pytest.mark.parametrize('kwargs,expected',[({'metric_partial':True},None),({},10)])
def test_optional_metric_column_missing_never_partially_filled(monkeypatch,kwargs,expected):
    fake_walk(monkeypatch,[V4,V6],**kwargs)
    response=site_snmp.collect(job('routes',route_metrics=True))
    assert response[0]['status']=='observed'
    assert all(r['metrics']==[expected,-1,-1,-1,-1] for r in response[0]['evidence']['rows'])


def test_bad_metric_wire_type_is_unknown(monkeypatch):
    fake_walk(monkeypatch,[V4],malformed=True)
    response=site_snmp.collect(job('routes',route_metrics=True))
    expected=site_snmp.unknown('routes',reason='invalid_snapshot')
    from netconfig import site_snmp_quality as quality
    assert quality.decode(response[0]['detail'])['reason']=='invalid_snapshot'
    assert 'route_metrics' in quality.decode(response[0]['detail'])['tables']
    assert [dict(response[0],detail=expected[0]['detail'])]==expected


@pytest.mark.parametrize('bad',[True,2**31,-2**31-1,'10',[],[1]])
def test_metric_validation_rejects_invalid_vector(bad):
    p=metric_proof();p['rows'][0]['metrics'][0]=bad
    with pytest.raises(ValueError):
        route.validate(p)


def test_metric_validation_rejects_mixed_columns_and_legacy_rows():
    p=metric_proof();p['rows'][0]['metrics'][0]=None
    with pytest.raises(ValueError):
        route.validate(p)
    p=metric_proof();p['rows'][0].pop('metrics')
    with pytest.raises(ValueError):
        route.validate(p)


@pytest.mark.parametrize('case,expected',[('equal','equal_reported_metrics_ecmp_candidate'),('different','different_reported_metrics_no_selection'),('unused','metric_evidence_unavailable'),('different_protocol','incomparable_or_duplicate_routes'),('legacy','metric_evidence_unavailable'),('different_policy','incomparable_or_duplicate_routes')])
def test_historical_metric_assessment_does_not_select_paths(setup,case,expected):
    m,s,cfg=setup;t=time.time()-20;p=metric_proof()
    if case=='different':
        p['rows'][1]['metrics'][0]=11
    elif case=='unused':
        for row in p['rows']:
            row['metrics'][0]=-1
    elif case=='different_protocol':
        p['rows'][1]['protocol']=13
    elif case=='legacy':
        for row in p['rows']:
            row.pop('metrics')
    elif case=='different_policy':
        r=p['rows'][1];r['index']=r['index'].replace('.24.2.0.0.','.24.2.0.1.');r.update(route.parse_index(r['index']))
    archive(m,cfg,1,'a','routes',t,p)
    g=history.graph(m,'branch',t+1)
    assert {r['multipath_assessment'] for r in g['routes']}=={expected}
    path=route.historical_path(g,'a','203.0.113.1')
    assert len(path['candidate_paths'])==2 and path['state']=='ambiguous_equal_prefix'
    assert all(x['hops'][0]['route']['hardware_fib']=='unverified' for x in path['candidate_paths'])


def test_named_route_targets_worker_and_ingest_with_scope(setup,monkeypatch):
    m,s,cfg=setup
    m.vault.set_secret('branch-snmp',snmp_user='u',snmp_auth_proto='sha256',snmp_auth_pass='fixture-auth',snmp_route_context='ctx-blue',snmp_route_vrf='DISPLAY-ALIAS')
    m.inv.upsert(name='sw',snmp_version='v3')
    j=assignment(s,cfg,allow_routes=True,allow_route_metrics=True)['routes']
    rt_rows=[rt_row('NATIVE-RED',2),rt_row('NATIVE-BLUE',1),rt_row('OTHER',1,status=2)]
    calls=fake_walk(monkeypatch,[V4],rt_rows=rt_rows,expected_context='ctx-blue')
    response=site_snmp.collect(j);assert response[0]['status']=='observed'
    assert len(calls)==11 and len(response[0]['evidence']['route_targets']['rows'])==3
    ts=time.time();ack=send(s,cfg,samples(j,response,ts));assert ack['ack']==1
    g=history.graph(m,'branch',time.time())
    rel=g['route_policy_matches'];assert len(rel)==1 and rel[0]['source_native_vrf']=='NATIVE-RED' and rel[0]['destination_native_vrf']=='NATIVE-BLUE'
    assert rel[0]['context_name']=='ctx-blue' and rel[0]['state']=='reported_rt_policy_match_not_leak_proof'
    assert 'DISPLAY-ALIAS' not in str(rel) and 'fixture-auth' not in str(g)
    # No cross-context path inference even with configured RT policy evidence.
    path=route.historical_path(g,'sw','192.0.2.10','ctx-blue')
    assert path['state']=='named_vrf_next_hop_unresolved'
    fake_walk(monkeypatch,[V4],rt_rows=rt_rows,rt_partial=True,expected_context='ctx-blue')
    response=site_snmp.collect(j);assert response[0]['evidence']['route_targets']==dict(state='unavailable',rows=[])
    assert send(s,cfg,samples(j,response,time.time(),2))=={'ack':2}
    new=history.graph(m,'branch',time.time());assert not new['route_policy_matches'] and new['route_policy_coverage']=='no_evidence'
    assert len(history.graph(m,'branch',ts)['route_policy_matches'])==1


def test_rt_proof_requires_named_authenticated_view():
    p=proof([V4]);p['route_targets']=rt_proof(rt_row('RED',2))
    with pytest.raises(ValueError):
        site_snmp.validate_result(job('routes'),result('routes',p))
    p.update(route.mapped_scope('ctx','BLUE'))
    with pytest.raises(ValueError):
        site_snmp.validate_result(job('routes'),result('routes',p))


@pytest.mark.parametrize('mutator',[lambda r:r.update(direction=2),lambda r:r.update(native_vrf='OTHER'),lambda r:r.update(status=True),lambda r:r.update(target_hex='ff'),lambda r:r.update(index='01.65.1.1')])
def test_rt_validation_rejects_bad_identity_or_type(mutator):
    row=rt_row('BLUE',1);mutator(row)
    with pytest.raises(ValueError):
        policy.validate(rt_proof(row))


def test_rt_exact_octets_and_relation_budget(monkeypatch):
    binary=bytes.fromhex('0002fde800000064')
    p=rt_proof(rt_row('RED',2,binary),rt_row('BLUE',1,b'65000:100'))
    assert not policy.relations(p)['relations']
    p['rows'].append(rt_row('BLUE',1,binary,index=2))
    assert len(policy.relations(p)['relations'])==1
    monkeypatch.setattr(policy,'MAX_RELATIONS',1)
    p['rows'].append(rt_row('GREEN',1,binary))
    assert policy.relations(p)==dict(state='budget_exceeded',relations=[])


def test_rt_never_combines_different_views_or_reuses_unknown(setup):
    m,s,cfg=setup;t=time.time()-20
    a=mapped([V4],scopes()[0]);a['route_targets']=rt_proof(rt_row('NATIVE-A',2))
    b=mapped([V4],scopes()[1]);b['route_targets']=rt_proof(rt_row('NATIVE-B',1))
    archive(m,cfg,1,'a','routes',t,a);archive(m,cfg,2,'a','routes',t+1,b)
    assert not history.graph(m,'branch',t+2)['route_policy_matches']
    a['route_targets']['rows'].append(rt_row('NATIVE-B',1))
    archive(m,cfg,3,'a','routes',t+3,a)
    assert len(history.graph(m,'branch',t+4)['route_policy_matches'])==1
    j=job('routes',version='v3',credential=dict(username='u',auth_proto='sha256',auth_pass='fixture-auth'),route_scope=scopes()[0])
    import json
    archive(m,cfg,4,'a','routes',t+5,None,status='unknown',body=json.dumps(site_snmp.unknown('routes',job=j)))
    assert not history.graph(m,'branch',t+6)['route_policy_matches']


def test_metric_and_rt_http(console):
    _,cfg=console_setup(console);m=console.m;m.settings['optional_site_snmp']=True;t=time.time()-10
    p=metric_proof();p.update(route.mapped_scope('ctx-blue','ALIAS'));p['route_targets']=rt_proof(rt_row('NATIVE-RED',2),rt_row('NATIVE-BLUE',1))
    archive(m,cfg,1,'a','routes',t,p)
    q=urlencode(dict(site='branch',view='graph',as_of=t+1,source='a',destination='203.0.113.1',context='ctx-blue'))
    status,_,body=console.request('GET','/site-snmp-history?'+q,token=console.session())
    assert status==200 and '10, -1, -1, -1, -1' in body and 'equal_reported_metrics_ecmp_candidate' in body
    assert 'hardware FIB unverified' in body and 'NATIVE-RED' in body and 'NATIVE-BLUE' in body and 'not proof of a leaked route' in body


def test_real_udp_worker_retains_signed_metric_and_unsigned_counter():
    # The v2c worker subprocess exchanges actual BER GET/GETNEXT packets.
    sock=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);sock.bind(('127.0.0.1',0));port=sock.getsockname()[1];sock.settimeout(5)
    errors=[]; community='metric-loopback'
    values={f'.{route.BASE}.{col}.{V4}':snmp.enc_int(value) for col,value in [(7,1),(8,4),(9,2),(17,1),(12,10),(13,-1),(14,-1),(15,-1),(16,-1)]}
    ordered=sorted(values,key=snmp._oid_order)
    def responder():
        try:
            for _ in range(20):
                data,addr=sock.recvfrom(65535);_,req,_=snmp.decode(data)
                assert req[1][1]==community.encode();tag,pdu=req[2];pairs=[]
                for oid,_ in snmp._extract_varbinds(pdu):
                    if tag==snmp.GET_REQUEST:
                        out=oid;assert oid in {route.COUNT,snmp.SYS['sysUpTime']}
                        val=snmp._tlv(snmp.GAUGE32,b'\x01') if oid==route.COUNT else snmp._tlv(snmp.TIMETICKS,b'\x64')
                    else:
                        out=next((x for x in ordered if snmp._oid_order(x)>snmp._oid_order(oid)),'.1.3.6.1.2.1.4.24.8.0');val=values.get(out,snmp.enc_int(0))
                    pairs.append(snmp.enc_seq(snmp.enc_oid(out),val))
                reply=snmp._tlv(snmp.GET_RESPONSE,snmp.enc_int(pdu[0][1])+snmp.enc_int(0)+snmp.enc_int(0)+snmp.enc_seq(*pairs))
                sock.sendto(snmp.enc_seq(snmp.enc_int(1),snmp.enc_octet(community),reply),addr)
        except Exception as exc:
            errors.append(exc)
        finally:
            sock.close()
    thread=threading.Thread(target=responder,daemon=True);thread.start()
    proc=monitor_schedule.CheckProcess(job('routes',host='127.0.0.1',port=port,credential={'community':community},route_metrics=True,hard_deadline=90))
    try:
        until=time.monotonic()+6
        while not proc.done() and time.monotonic()<until:
            time.sleep(.01)
        assert proc.done();r=proc.result();assert r[0]['status']=='observed' and r[0]['evidence']['rows'][0]['metrics']==[10,-1,-1,-1,-1]
        assert community not in str(r)
    finally:
        proc.stop();thread.join(timeout=6)
    assert not errors and not thread.is_alive()
    with snmp.strict_walks():
        assert snmp.decode(snmp.enc_int(-1))[1]==-1
        assert snmp.decode(snmp._tlv(snmp.COUNTER64,b'\xff'*8))[1]==2**64-1


def test_pg_admission_checkpoint_uses_db_clock_and_guard_with_sqlite_store(setup,monkeypatch):
    m,s,cfg=setup;conn=m.db.conn
    # Real SQLite persistence/rollback; only PG dialect, clock and catalog are substitutes.
    state=dict(conn.execute('SELECT * FROM site_collectors WHERE site=?',('branch',)).fetchone())
    jobs=site.credential_jobs(m,m.inv.get('sw'),state)
    now=[time.time()+1];calls=[]
    class Proxy:
        dialect='postgres'
        @property
        def _transaction_depth(self):
            return conn._transaction_depth
        def execute(self,sql,params=()):
            calls.append(sql)
            if sql.startswith(('SELECT pg_advisory_xact_lock','SELECT set_config')):
                return None
            if sql=='SHOW transaction_isolation':
                return SimpleNamespace(fetchone=lambda:dict(transaction_isolation='read committed'))
            if sql.startswith('SELECT EXTRACT(EPOCH FROM clock_timestamp())'):
                return SimpleNamespace(fetchone=lambda:dict(now=now[0]))
            if sql.startswith('SELECT to_regclass('):
                return SimpleNamespace(fetchone=lambda:dict(present=params[0] if site.table_present(conn,params[0]) else None))
            return conn.execute(sql,params)
    pg=Proxy();monkeypatch.setattr(contract,'fence_ready',lambda c:False)
    with pytest.raises(RuntimeError,match='guard is missing'):
        with conn.transaction():
            site_roster.record_route_admission(pg,'branch',jobs)
    monkeypatch.setattr(contract,'fence_ready',lambda c:True)
    with pytest.raises(RuntimeError,match='owning transaction'):
        site_roster.record_route_admission(pg,'branch',jobs)
    with conn.transaction():
        site_roster.record_route_admission(pg,'branch',jobs)
    first=site_roster.as_of(pg,'branch',now[0]);assert first['recorded_at']==now[0] and first['route_admission']['sw'][0]['since']==now[0]
    assert any('clock_timestamp()' in sql for sql in calls) and 'fixture-community' not in str(first)
    now[0]+=1
    with conn.transaction():
        site_roster.record_route_admission(pg,'branch',jobs)
    assert site_roster.as_of(pg,'branch',now[0])['revision']==first['revision']
    with pytest.raises(RuntimeError,match='injected'):
        with conn.transaction():
            site_roster.record_route_admission(pg,'branch',[])
            raise RuntimeError('injected')
    assert site_roster.as_of(pg,'branch',now[0])['revision']==first['revision']
    with conn.transaction():
        site_roster.record_route_admission(pg,'branch',[])
    assert site_roster.as_of(pg,'branch',now[0])['route_admission']=={'sw':[]}
    now[0]+=1
    with conn.transaction():
        site_roster.record_route_admission(pg,'branch',jobs)
    assert site_roster.as_of(pg,'branch',now[0])['route_admission']['sw'][0]['since']==now[0]
    assert site_roster.as_of(pg,'branch',first['recorded_at'])==first
