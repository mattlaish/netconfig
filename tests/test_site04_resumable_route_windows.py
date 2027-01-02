"""Persistent positive-only route windows, using real spool and controller storage."""
import bisect
import copy
import hashlib
import json
import sqlite3
import time

import pytest
from netconfig import site_route_evidence as route, site_snmp as site, snmp
from netconfig import site04_disappearance as identity, site04_durable_inventory as inv
from netconfig import site04_route_projection as projection, historical_topology as history
from netconfig import site04_route_complete as complete, site04_route_withdrawal as withdrawal
from netconfig import site_agent as agent
from test_site04_r3_r5 import large_job, SCOPE
from test_site04_multivrf_path import scopes
from test_site_snmp_controller import setup, send, count
from test_site04_route_history import V4

ROOT=route.BASE+'.17'


def job(**kw):
    return large_job(route_large_pages=True,route_resume_pages=True,**kw)


def wire(monkeypatch, n=600, *, start_ticks=100, engine=b'engine-fixture', boots=1, fail=False):
    # Distinct valid RFC 4292 indexes in lexicographic OID order.
    base=V4.rsplit('.',2)[0]
    indexes=[f'{base}.{i//256}.{i%256}' for i in range(1,n+1)]
    oids=[tuple(map(int,(ROOT+'.'+x).split('.'))) for x in indexes]
    calls=[];ticks=start_ticks
    def get(host,ids,**kw):
        nonlocal ticks
        ticks+=1
        if route.COUNT in ids:
            return list(zip(ids,[n,ticks], strict=False))
        if identity.ENGINE_ID in ids:
            kw['v3']._engines[(host,kw['port'])]=(engine,boots,ticks)
            return list(zip(ids,[engine,boots,ticks], strict=False))
        return [(oid,{7:1,8:4,9:2,17:1}[int(oid.lstrip('.').split('.')[len(route.BASE.split('.'))])]) for oid in ids]
    def nxt(host,params,ids,e,*a):
        calls.append(ids[0].lstrip('.'))
        if fail:
            raise TimeoutError('fixture')
        i=bisect.bisect_right(oids,tuple(map(int,calls[-1].split('.'))))
        return [(ROOT+'.'+indexes[i],1)] if i<len(indexes) else [(route.BASE+'.18.0',1)]
    monkeypatch.setattr(snmp,'get_oids',get)
    monkeypatch.setattr(snmp,'getnext_v3',nxt)
    monkeypatch.setattr(snmp,'_engine_for',lambda *a:(engine,boots,start_ticks))
    monkeypatch.setattr(snmp,'walk_subtree',lambda *a,**kw:pytest.fail('oversize resume must not use optional MIBs'))
    return indexes,calls


def collect(j):
    rows=site.collect(j)
    assert rows[0]['status']=='observed',rows[0]
    return rows


def indexes(rows):
    return [r['index'] for r in rows[0]['evidence']['rows']]


def drain(spool, service, cfg):
    while spool.pending() or spool.route_confirmation_requests():
        samples=spool.batch()
        refs=spool.route_confirmation_requests()
        reply=service.ingest(cfg['site'],cfg['token'],cfg['instance'],dict(generation=cfg['generation'],samples=samples,route_confirmations=refs))
        ack=reply['ack']
        if samples:
            assert ack==samples[-1]['seq']
        spool.acknowledge(ack,requested=refs,confirmed=reply.get('route_confirmations',[]))


def confirm_fixture(spool):
    # Local transaction-only tests; synthetic matching controller reply.
    refs=spool.route_confirmation_requests()
    assert refs
    spool.acknowledge(max(r['seq'] for r in refs),requested=refs,confirmed=refs)


def assigned(setup,monkeypatch,spool):
    m,s,cfg=setup;cfg['instance']=spool.instance
    m.vault.set_secret('branch-snmp',snmp_user='u',snmp_auth_proto='sha256',snmp_auth_pass='fixture-auth',snmp_route_contexts=scopes())
    m.inv.upsert(name='sw',snmp_version='v3')
    for flag in (route.LARGE_SAMPLE_ENV,route.LARGE_PAGES_ENV,route.RESUME_ENV,'NETCONFIG_SITE04_POSITIVE_ROUTE_RESOURCES',inv.FLAG):
        monkeypatch.setenv(flag,'1')
    args=dict(allow_routes=True,allow_positive_routes=True,allow_route_large_sample=True,allow_route_large_pages=True)
    assert not any(j['target']=='routes' for j in s.assignment(cfg['site'],cfg['token'],cfg['instance'],**args)['jobs'])
    jobs=s.assignment(cfg['site'],cfg['token'],cfg['instance'],allow_route_resume_pages=True,**args)['jobs']
    j=next(j for j in jobs if j['target']=='routes' and j['route_scope']==SCOPE)
    assert j[route.RESUME_FLAG] is True
    return m,s,cfg,j


def test_three_windows_restart_spool_controller_and_durable_read(setup,monkeypatch,tmp_path):
    spool=agent.Spool(tmp_path/'route-spool.db',setup[2]['generation'])
    m,s,cfg,j=assigned(setup,monkeypatch,spool)
    all_indexes, calls=wire(monkeypatch); first=collect(j)
    assert indexes(first)==all_indexes[:256] and calls[0]==ROOT
    t=time.time();assert spool.append_snapshot(j['key'],first,t,resume=True)
    cursor=route.next_resume_cursor(first);assert spool.route_cursor(j['key']) is None and spool.route_waiting(j['key'])
    assert spool.pending()>1
    # Restart before upload: progress and all chunks survived together.
    spool.close();spool=agent.Spool(tmp_path/'route-spool.db',cfg['generation'])
    try:
        assert spool.instance==cfg['instance'] and spool.route_cursor(j['key']) is None and spool.route_waiting(j['key'])
        drain(spool,s,cfg)
        assert spool.route_cursor(j['key'])==cursor
        traversal=inv.view(m,'branch')['scopes'][0]['traversal_evidence']
        assert (traversal['state'],traversal['window_count'],traversal['retained_positive_rows'])==('root_prefix_reported',1,256)
        _,calls=wire(monkeypatch,start_ticks=10000);second=collect(dict(j,route_resume_cursor=cursor))
        assert calls[0]==ROOT+'.'+cursor['index'] and indexes(second)==all_indexes[256:512]
        assert second[0]['evidence'][route.LARGE_PAGES_FIELD]['start_index']==cursor['index']
        assert site.validate_result(j,second)==second and projection.validate_archived(second[0]) is None
        assert spool.append_snapshot(j['key'],second,time.time(),resume=True);drain(spool,s,cfg)
        cursor=spool.route_cursor(j['key']);assert cursor['index']==all_indexes[511]
        traversal=inv.view(m,'branch')['scopes'][0]['traversal_evidence']
        assert (traversal['state'],traversal['window_count'],traversal['retained_positive_rows'])==('root_prefix_reported',2,512)
        _,calls=wire(monkeypatch,start_ticks=20000);third=collect(dict(j,route_resume_cursor=cursor))
        assert indexes(third)==all_indexes[512:] and third[0]['evidence'][route.LARGE_PAGES_FIELD]['pages'][-1]['boundary']
        assert spool.append_snapshot(j['key'],third,time.time(),resume=True);drain(spool,s,cfg)
        assert spool.route_cursor(j['key']) is None
        assert count(m,'site_snmp_history')==3
        result=inv.view(m,'branch');assert result['count']==600
        traversal=result['scopes'][0]['traversal_evidence']
        assert (traversal['state'],traversal['window_count'],traversal['scanned_status_rows'],traversal['retained_positive_rows'],traversal['reported_count'])==('root_to_tail_count_matches',3,600,600,600)
        assert traversal['complete'] is False and traversal['authority']=='historical_reported_traversal_only'
        rows=[]
        while True:
            assert result['scopes'][0]['traversal_evidence']==traversal
            rows.extend(r['index'] for scope in result['scopes'] for r in scope['resources'])
            if not result['next_cursor']:
                break
            result=inv.view(m,'branch',cursor=result['next_cursor'])
        assert sorted(rows)==sorted(all_indexes)
        assert not history.graph(m,'branch',time.time())['routes']
        assert all(complete.FIELD not in x[0] and withdrawal.FIELD not in x[0] for x in (first,second,third))
        assert b'fixture-auth' not in (tmp_path/'route-spool.db').read_bytes()
    finally:
        spool.close()


@pytest.mark.parametrize('change',['count','engine','boot','uptime','same'])
def test_resume_fences_and_reset(monkeypatch,change):
    all_indexes,_=wire(monkeypatch,n=300);first=collect(job());cursor=route.next_resume_cursor(first)
    settings=dict(n=300,start_ticks=10000)
    if change=='count':
        settings['n']=301
    if change=='engine':
        settings['engine']=b'other-engine'
    if change=='boot':
        settings['boots']=2
    if change=='uptime':
        settings['start_ticks']=1
    _,calls=wire(monkeypatch,**settings);second=collect(job(route_resume_cursor=cursor))
    report=second[0]['evidence'][route.LARGE_PAGES_FIELD]
    if change=='same':
        assert calls[0]==ROOT+'.'+cursor['index'] and report['start_index']==cursor['index']
        assert indexes(second)==all_indexes[256:] and route.next_resume_cursor(second) is None
    else:
        assert calls[0]==ROOT and 'start_index' not in report and len(indexes(second))==256


@pytest.mark.parametrize('change',['unassigned','malformed','nonadvancing','small','extra'])
def test_resumed_receipt_refusals(monkeypatch,change):
    wire(monkeypatch,n=300);j=job();first=collect(j);cursor=route.next_resume_cursor(first)
    wire(monkeypatch,n=300,start_ticks=10000);rows=collect(dict(j,route_resume_cursor=cursor));e=rows[0]['evidence'];p=e[route.LARGE_PAGES_FIELD]
    if change=='unassigned':
        j.pop(route.RESUME_FLAG)
    if change=='malformed':
        p['start_index']='1.2.3'
    if change=='nonadvancing':
        p['start_index']=p['pages'][0]['scanned'][0][0]
    if change=='small':
        e.update(count_before=256,count_after=256)
    if change=='extra':
        p['cursor']='unexpected'
    with pytest.raises(ValueError):
        site.validate_result(j,rows)


@pytest.mark.parametrize('change',['unnegotiated','no_pages','bad_index','bad_count','bad_identity','bad_uptime','extra','server_cursor'])
def test_local_cursor_validation(monkeypatch,change):
    wire(monkeypatch,n=300);j=job();cursor=route.next_resume_cursor(collect(j));j[route.RESUME_CURSOR]=cursor
    if change=='unnegotiated':
        j.pop(route.RESUME_FLAG)
    if change=='no_pages':
        j.pop(route.LARGE_PAGES_FLAG)
    if change=='bad_index':
        cursor['index']='not-an-index'
    if change=='bad_count':
        cursor['count']=256
    if change=='bad_identity':
        cursor['identity']['boots']=False
    if change=='bad_uptime':
        cursor['uptime_after']=-1
    if change=='extra':
        cursor['credential']='no'
    if change=='server_cursor':
        with pytest.raises(ValueError):
            agent._validate_assignment_jobs([j])
    else:
        with pytest.raises(ValueError):
            site.validate_job(j)


def test_spool_capacity_and_atomic_failure_do_not_advance(monkeypatch,tmp_path):
    wire(monkeypatch,n=600);j=job();rows=collect(j);spool=agent.Spool(tmp_path/'spool.db','g')
    try:
        assert spool.append_snapshot(j['key'],rows,time.time(),resume=True)
        confirm_fixture(spool);cursor=spool.route_cursor(j['key']);n=spool.pending()
        wire(monkeypatch,n=600,start_ticks=10000);second=collect(dict(j,route_resume_cursor=cursor))
        monkeypatch.setattr(agent,'MAX_ROWS',n)
        assert not spool.append_snapshot(j['key'],second,time.time(),resume=True)
        assert spool.pending()==n and spool.route_cursor(j['key'])==cursor
        monkeypatch.setattr(agent,'MAX_ROWS',10000)
        spool.conn.execute("CREATE TRIGGER reject_progress BEFORE INSERT ON state WHEN NEW.key LIKE 'route-pending:%' BEGIN SELECT RAISE(ABORT,'fixture'); END")
        spool.conn.commit()
        with pytest.raises(sqlite3.IntegrityError):
            spool.append_snapshot(j['key'],second,time.time(),resume=True)
        assert spool.pending()==n and spool.route_cursor(j['key'])==cursor
        spool.conn.execute('DROP TRIGGER reject_progress');spool.conn.commit()
        wire(monkeypatch,n=600,start_ticks=10000,fail=True)
        unknown=site.collect(dict(j,route_resume_cursor=cursor));assert unknown[0]['status']=='unknown'
        assert spool.append_snapshot(j['key'],unknown,time.time(),resume=True)
        assert spool.route_cursor(j['key']) is None
    finally:
        spool.close()


def test_assignment_pruning_and_invalid_state(monkeypatch,tmp_path):
    wire(monkeypatch,n=300);j=job();rows=collect(j);spool=agent.Spool(tmp_path/'spool.db','g')
    try:
        spool.append_snapshot(j['key'],rows,time.time(),resume=True)
        confirm_fixture(spool)
        assert spool.route_cursor(j['key'])
        spool.prune_route_cursors({j['key']:j});assert spool.route_cursor(j['key'])
        spool.conn.execute('UPDATE state SET value=? WHERE key=?',('invalid',spool._route_cursor_key(j['key'])));spool.conn.commit()
        assert spool.route_cursor(j['key']) is None
        spool.prune_route_cursors({});assert spool.conn.execute("SELECT COUNT(*) FROM state WHERE key LIKE 'route-confirmed:%' OR key LIKE 'route-pending:%'").fetchone()[0]==0
    finally:
        spool.close()


def test_agent_loads_local_progress_after_restart(monkeypatch,tmp_path):
    wire(monkeypatch,n=300);j=job();rows=collect(j);p=tmp_path/'spool.db'
    spool=agent.Spool(p,'g');spool.append_snapshot(j['key'],rows,time.time(),resume=True);confirm_fixture(spool);cursor=spool.route_cursor(j['key']);spool.close()
    spool=agent.Spool(p,'g');works=[];now=[0.0]
    class Worker:
        def __init__(self,assigned):
            works.append(assigned);self.assigned=assigned
        def done(self):
            return True
        def result(self):
            return site.collect(self.assigned)
        def stop(self):
            pass
    def transport(cfg,method,payload=None):
        if method=='GET':
            return dict(generation='g',jobs=[j],last_seq=0,lease_seconds=120,interval=60,route_resume_confirmation=1)
        return {'ack':max((p['seq'] for p in payload['samples']),default=0)}
    wire(monkeypatch,n=300,start_ticks=10000)
    a=agent.Agent(dict(generation='g'),spool,clock=lambda:now[0],transport=transport,process_factory=Worker)
    try:
        a.tick();assert works[0][route.RESUME_CURSOR]==cursor
        now[0]=1;a.tick();assert spool.route_cursor(j['key']) is None
        assert 'route_resume_cursor' not in j
    finally:
        a.close();spool.close()
