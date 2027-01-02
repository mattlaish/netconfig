"""Actual spool/controller progress confirmation; synthetic device observations."""
import copy
import json
import sqlite3
import time
from urllib.parse import urlencode

import pytest
from netconfig import site_agent as agent, site_route_evidence as route
from netconfig import site04_durable_inventory as inv, site_snmp_controller as ctrl
from netconfig import site04_permanent_ledger as ledger
from test_site04_resumable_route_windows import assigned, collect, wire, job
from test_site_snmp_controller import setup, count, assignment
from test_site04_durable_components import configure, emit, adj_report
from test_site_collectors import console
from test_web_ux import _device


def request(s,cfg,samples,refs):
    return s.ingest(cfg['site'],cfg['token'],cfg['instance'],dict(generation=cfg['generation'],samples=samples,route_confirmations=refs))


def queued(setup,monkeypatch,tmp_path):
    spool=agent.Spool(tmp_path/'spool.db',setup[2]['generation'])
    m,s,cfg,j=assigned(setup,monkeypatch,spool)
    wire(monkeypatch,n=600);rows=collect(j)
    assert spool.append_snapshot(j['key'],rows,time.time(),resume=True)
    return spool,m,s,cfg,j,rows


def upload_all(spool,s,cfg,refs):
    # A real sequence ACK may be returned for the first fragment only.
    while spool.pending():
        samples=spool.batch(); assert samples
        reply=request(s,cfg,samples,refs)
        if reply['ack'] < refs[0]['seq']:
            assert reply['route_confirmations']==[]
        spool.acknowledge(reply['ack'])  # transport ack only; do not publish a cursor
    return reply


def test_partial_ack_restart_and_lost_final_reply(setup,monkeypatch,tmp_path):
    spool,m,s,cfg,j,rows=queued(setup,monkeypatch,tmp_path)
    key=j['key']; refs=spool.route_confirmation_requests(); assert len(refs)==1 and refs[0]['seq']>1
    first=spool.batch()[0]; reply=request(s,cfg,[first],refs)
    assert reply=={'ack':first['seq'],'route_confirmations':[]}
    spool.acknowledge(reply['ack'],requested=refs,confirmed=[])
    assert spool.route_waiting(key) and spool.route_cursor(key) is None
    with pytest.raises(ValueError,match='awaiting controller'):
        spool.append_snapshot(key,rows,time.time(),resume=True)
    reply=upload_all(spool,s,cfg,refs)
    assert reply['route_confirmations']==refs
    # Simulate lost final confirmation: even a later assignment ACK and a
    # process restart cannot publish progress until the exact proof is retried.
    spool.close();spool=agent.Spool(tmp_path/'spool.db',cfg['generation'])
    try:
        a=s.assignment(cfg['site'],cfg['token'],cfg['instance'],allow_routes=True,allow_positive_routes=True,allow_route_large_sample=True,allow_route_large_pages=True,allow_route_resume_pages=True)
        assert a['route_resume_confirmation']==1
        spool.acknowledge(a['last_seq'])
        assert spool.pending()==0 and spool.route_confirmation_requests()==refs and spool.route_cursor(key) is None
        retry=request(s,cfg,[],refs)
        assert retry['route_confirmations']==refs and count(m,'site_snmp_history')==1
        spool.acknowledge(retry['ack'],requested=refs,confirmed=retry['route_confirmations'])
        assert spool.route_cursor(key)==route.next_resume_cursor(rows) and not spool.route_waiting(key)
        # No second archive or state transition from duplicate acknowledgement.
        spool.acknowledge(retry['ack'],requested=refs,confirmed=refs)
        assert spool.route_cursor(key)==route.next_resume_cursor(rows)
    finally:
        spool.close()


@pytest.mark.parametrize('mode',['capacity','disabled','evicted','changed_digest','wrong_provenance','retired','superseded','future_clock'])
def test_ack_without_exact_retained_window_restarts_root(setup,monkeypatch,tmp_path,mode):
    spool,m,s,cfg,j,rows=queued(setup,monkeypatch,tmp_path);key=j['key'];refs=spool.route_confirmation_requests()
    try:
        if mode=='capacity':
            monkeypatch.setattr(inv,'MAX_RESOURCES',1)
        if mode=='disabled':
            monkeypatch.delenv(inv.FLAG)
        if mode=='retired':
            m.vault.set_secret('branch-snmp',snmp_user='changed',snmp_auth_proto='sha256',snmp_auth_pass='changed',snmp_route_contexts=[{'context_name':'ctx-red','vrf_label':'red'}])
        if mode=='future_clock':
            t=time.time();monkeypatch.setattr(inv.time,'time',lambda:t-10)
        # Transport receipt can be acknowledged even if the window is not retained.
        reply=upload_all(spool,s,cfg,refs)
        if mode in {'evicted','changed_digest','wrong_provenance','superseded'}:
            assert reply['route_confirmations']==refs
            if mode=='evicted':
                with m.db.conn.transaction():
                    m.db.conn.execute('DELETE FROM site_snmp_history')
            elif mode=='changed_digest':
                refs=copy.deepcopy(refs);refs[0]['sha256']='0'*64
            elif mode=='wrong_provenance':
                scopes=json.loads(m.db.conn.execute(f'SELECT body FROM {inv.TABLE}').fetchone()['body'])
                scopes[0]['resources'][0]['observed_sha256']='0'*64
                body=inv._dump(scopes)
                with m.db.conn.transaction():
                    m.db.conn.execute(f'UPDATE {inv.TABLE} SET body=?,digest=?',(body,inv._digest(body)))
            else:
                wire(monkeypatch,n=600,start_ticks=10000)
                other=collect(j); start=refs[0]['seq']+1; ts=time.time()
                samples=[dict(key=key,seq=start+i,observed_at=ts,rows=p) for i,p in enumerate(ctrl.chunks(other))]
                request(s,cfg,samples,[])
            reply=request(s,cfg,[],refs)
        assert reply['route_confirmations']==[]
        original=spool.route_confirmation_requests()
        spool.acknowledge(reply['ack'],requested=original,confirmed=[])
        assert not spool.route_waiting(key) and spool.route_cursor(key) is None
    finally:
        spool.close()


@pytest.mark.parametrize('bad',['bool_seq','bad_digest','extra','duplicate','oversize','foreign','not_list'])
def test_request_shape_or_wrong_scope_never_confirms(setup,monkeypatch,tmp_path,bad):
    spool,m,s,cfg,j,rows=queued(setup,monkeypatch,tmp_path);refs=spool.route_confirmation_requests()
    try:
        if bad=='foreign':
            upload_all(spool,s,cfg,refs);wrong=copy.deepcopy(refs);wrong[0]['key']='0'*64
            assert request(s,cfg,[],wrong)['route_confirmations']==[]
            return
        if bad=='bool_seq':
            refs[0]['seq']=True
        if bad=='bad_digest':
            refs[0]['sha256']='a'*63
        if bad=='extra':
            refs[0]['unexpected']=True
        if bad=='duplicate':
            refs*=2
        if bad=='oversize':
            refs*=33
        if bad=='not_list':
            refs=refs[0]
        with pytest.raises(ValueError,match='route confirmation'):
            request(s,cfg,spool.batch(),refs)
        assert count(m,'site_snmp_history')==0 and count(m,'site_snmp_pending')==0
    finally:
        spool.close()


def test_spool_confirmation_rollback_stale_response_and_legacy_cursor(monkeypatch,tmp_path):
    wire(monkeypatch,n=600);j=job();rows=collect(j);key=j['key'];p=tmp_path/'local.db'
    spool=agent.Spool(p,'generation')
    try:
        # A pre-upgrade local-only cursor cannot grant new confirmed progress.
        spool.conn.execute('INSERT INTO state VALUES(?,?)',('route-resume:'+key,json.dumps(route.next_resume_cursor(rows))))
        spool.conn.commit();assert spool.route_cursor(key) is None
        spool.prune_route_cursors({key:j});assert not spool.conn.execute("SELECT 1 FROM state WHERE key LIKE 'route-resume:%'").fetchone()
        spool.append_snapshot(key,rows,time.time(),resume=True);refs=spool.route_confirmation_requests();n=spool.pending()
        with pytest.raises(ValueError,match='Unexpected'):
            spool.acknowledge(refs[0]['seq']-1,requested=refs,confirmed=refs)
        wrong=copy.deepcopy(refs);wrong[0]['sha256']='0'*64
        with pytest.raises(ValueError,match='Unexpected'):
            spool.acknowledge(refs[0]['seq'],requested=refs,confirmed=wrong)
        spool.conn.execute("CREATE TRIGGER fail_confirm BEFORE INSERT ON state WHEN NEW.key LIKE 'route-confirmed:%' BEGIN SELECT RAISE(ABORT,'fixture'); END");spool.conn.commit()
        with pytest.raises(sqlite3.IntegrityError):
            spool.acknowledge(refs[0]['seq'],requested=refs,confirmed=refs)
        assert spool.pending()==n and spool.route_confirmation_requests()==refs and spool.route_cursor(key) is None
        spool.conn.execute('DROP TRIGGER fail_confirm');spool.conn.commit()
        spool.prune_route_cursors({})
        spool.acknowledge(refs[0]['seq'],requested=refs,confirmed=refs)
        assert not spool.route_waiting(key) and spool.route_cursor(key) is None
    finally:
        spool.close()


def test_old_controller_assignment_is_not_resumed(monkeypatch,tmp_path):
    wire(monkeypatch,n=600);j=job();spool=agent.Spool(tmp_path/'local.db','g');works=[]
    def transport(cfg,method,payload=None):
        if method=='GET':
            return dict(generation='g',jobs=[j],last_seq=0,lease_seconds=120,interval=60)
        return {'ack':0}
    a=agent.Agent(dict(generation='g'),spool,clock=lambda:0,transport=transport,process_factory=lambda work:works.append(work))
    try:
        a.tick();assert not works and not a.jobs
    finally:
        a.close();spool.close()


def test_http_capability_and_confirmation(console,monkeypatch,tmp_path):
    # Real local HTTP handler with TLS-required branch enabled as a fixture.
    # This is not native TLS or device qualification.
    from netconfig.site_collectors import Sites
    m=console.m;m.settings.update(optional_site_collectors=True,optional_site_snmp=True,snmp_poll_interval=60)
    m.vault.create('fixture-only-password',iters=1000);m.unlock_vault('fixture-only-password')
    m.vault.set_secret('branch-snmp',community='fixture-community');_device(m,'sw','192.0.2.1',snmp_version='v2c',snmp_ref='branch-snmp')
    s=Sites(m);cfg=s.configure('branch','Branch',['sw'],'tester');spool=agent.Spool(tmp_path/'http.db',cfg['generation'])
    try:
        m,s,cfg,j=assigned((m,s,cfg),monkeypatch,spool)
        q=dict(site=cfg['site'],instance=cfg['instance'],snmp_chunks='1',snmp_routes='1',snmp_positive_routes='1',snmp_route_large_sample='1',snmp_route_large_pages='1',snmp_route_resume_pages='1')
        headers={'Authorization':'Bearer '+cfg['token']}
        monkeypatch.setattr(console.server.RequestHandlerClass,'tls_enabled',True)
        path='/api/v1/site-collector/assignment?'
        status,_,body=console.request('GET',path+urlencode(q),headers=headers)
        assert status==200 and not any(x.get('route_resume_pages') for x in json.loads(body)['jobs'])
        q['snmp_route_resume_confirmed']='1'
        status,_,body=console.request('GET',path+urlencode(q),headers=headers)
        assert status==200 and json.loads(body)['route_resume_confirmation']==1 and any(x['key']==j['key'] for x in json.loads(body)['jobs'])
        wire(monkeypatch,n=600);rows=collect(j);spool.append_snapshot(j['key'],rows,time.time(),resume=True)
        refs=spool.route_confirmation_requests()
        while spool.pending():
            status,_,body=console.request('POST','/api/v1/site-collector/results?'+urlencode(q),form=dict(generation=cfg['generation'],samples=json.dumps(spool.batch()),route_confirmations=json.dumps(refs)),headers=headers)
            assert status==200,body
            reply=json.loads(body);spool.acknowledge(reply['ack'],requested=refs,confirmed=reply.get('route_confirmations',[]))
        assert spool.route_cursor(j['key'])==route.next_resume_cursor(rows)
        monkeypatch.setattr(console.server.RequestHandlerClass,'tls_enabled',False)
        status,_,_=console.request('POST','/api/v1/site-collector/results?'+urlencode(q),form=dict(generation=cfg['generation'],samples='[]',route_confirmations=json.dumps(refs)),headers=headers)
        assert status==403
    finally:
        spool.close()


def test_ledger_managed_identity_survives_rename_and_separates_recreation(setup,monkeypatch):
    monkeypatch.setenv(ledger.FLAG,'1');m,s,cfg,j=configure(setup,monkeypatch)
    emit(s,cfg,j['lldp'],adj_report('lldp',((1,1,'a'),(2,2,'b'))))
    emit(s,cfg,j['lldp'],adj_report('lldp',((1,1,'a'),),up=120),2)
    first=ledger.view(m,'branch')['records'][0];original=first['managed_identity']['managed_id']
    assert first['managed_identity_state']=='captured_administrative_identity'
    m.inv.rename('sw','renamed')
    j=assignment(s,cfg,allow_adjacency_lifecycle=True,allow_entity_lifecycle=True)
    emit(s,cfg,j['lldp'],adj_report('lldp',((1,1,'a'),(2,2,'b'))),3)
    emit(s,cfg,j['lldp'],adj_report('lldp',((1,1,'a'),),up=120),4)
    renamed=ledger.view(m,'branch')['records'][0]
    assert renamed['device']=='renamed' and renamed['managed_identity']['managed_id']==original
    m.inv.delete('renamed');_device(m,'sw','192.0.2.1',snmp_version='v3',snmp_ref='branch-snmp')
    cfg=s.configure('branch','Branch',['sw'],'tester');cfg['instance']='c'*32
    j=assignment(s,cfg,allow_adjacency_lifecycle=True,allow_entity_lifecycle=True)
    emit(s,cfg,j['lldp'],adj_report('lldp',((1,1,'a'),(2,2,'b'))),1)
    emit(s,cfg,j['lldp'],adj_report('lldp',((1,1,'a'),),up=120),2)
    records=ledger.view(m,'branch')['records'];assert len(records)==3
    assert records[0]['device']=='sw' and records[0]['managed_identity']['managed_id']!=original
    assert records[-1]==first and records[1]==renamed
    # No mutation/backfill for a legacy record without a captured identity.
    row=m.db.conn.execute(f'SELECT body FROM {ledger.TABLE} WHERE generation=? AND seq=?',(first['generation'],first['seq'])).fetchone()
    data=json.loads(row['body']);data.pop('managed_identity');body=ledger._dump(data)
    with m.db.conn.transaction():
        m.db.conn.execute(f'UPDATE {ledger.TABLE} SET body=?,digest=? WHERE generation=? AND seq=?',(body,ledger._digest(body),first['generation'],first['seq']))
    legacy=ledger.view(m,'branch')['records'][-1];assert legacy['managed_identity_state']=='unknown_not_captured' and 'managed_identity' not in legacy
    assert m.db.conn.execute(f'SELECT body FROM {ledger.TABLE} WHERE generation=? AND seq=?',(first['generation'],first['seq'])).fetchone()['body']==body


def test_late_lower_sequence_cannot_rewrite_historical_identity(setup,monkeypatch):
    from test_site04_durable_inventory import start,positive,proof,V4,V6
    from test_site_snmp_controller import send,samples
    monkeypatch.setenv(inv.VERSION_FLAG,'1');m,s,cfg,j=start(setup,monkeypatch)
    t=time.time();send(s,cfg,samples(j,positive(proof([V4])),t,2))
    # Replay a deliberately reordered pending/archive receipt at the owning
    # transaction boundary; the transport normally rejects lower seqs.
    raw=dict(site=cfg['site'],generation=cfg['generation'],instance=cfg['instance'],job_key=j['key'],device=j['device'],category='routes',observed_at=t+1,seq=1,status='observed',body=ctrl.encode(positive(proof([V6]))).decode('ascii'))
    monkeypatch.setattr(inv.time,'time',lambda:t+2)
    with m.db.conn.transaction():
        ctrl._archive(m.db.conn,raw,'history')
    scope=inv.view(m,'branch')['scopes'][0]
    assert scope['receipt']['seq']==2 and scope['boundary']=='late_or_conflicting_receipt' and scope['resources']==[]
    assert not inv.view(m,'branch',as_of=t)['scopes']


def test_actual_local_restore_refuses_old_pending_confirmation(tmp_path,monkeypatch):
    from test_site04_restore_fence import create_fixture, manager, snapshot, restore, PW
    from netconfig.site_collectors import Sites
    home=tmp_path/'home';m,s,cfg=create_fixture(home)
    spool=agent.Spool(tmp_path/'spool.db',cfg['generation'])
    try:
        m.inv.upsert(name='sw',snmp_ref='branch-snmp')
        m,s,cfg,j=assigned((m,s,cfg),monkeypatch,spool)
        wire(monkeypatch,n=600);rows=collect(j);spool.append_snapshot(j['key'],rows,time.time(),resume=True)
        refs=spool.route_confirmation_requests();reply=upload_all(spool,s,cfg,refs)
        assert reply['route_confirmations']==refs and spool.route_waiting(j['key'])
        before=m.db.conn.execute(f'SELECT body,digest FROM {inv.TABLE}').fetchone()
        original=tuple(before)
    finally:
        m.close();spool.close()
    snap=tmp_path/'snap';assert snapshot(home,snap)['verified']
    assert restore(home,snap)['collector_repair_required']
    m=manager(home);spool=agent.Spool(tmp_path/'spool.db',cfg['generation'])
    try:
        assert tuple(m.db.conn.execute(f'SELECT body,digest FROM {inv.TABLE}').fetchone())==original
        m.unlock_vault(PW)
        with pytest.raises(PermissionError):
            request(Sites(m),cfg,[],refs)
        assert spool.route_cursor(j['key']) is None and spool.route_waiting(j['key'])
        assert not inv.view(m,'branch')['scopes']
    finally:
        m.close();spool.close()


def test_pending_waits_for_exact_reply_in_agent_tick(monkeypatch,tmp_path):
    wire(monkeypatch,n=600);j=job();rows=collect(j);key=j['key'];spool=agent.Spool(tmp_path/'local.db','g')
    spool.append_snapshot(key,rows,time.time(),resume=True);refs=spool.route_confirmation_requests();now=[0.0];works=[];accepted=[False]
    class Worker:
        def stop(self):
            pass
        def done(self):
            return False
    def factory(work):
        works.append(work);return Worker()
    def transport(cfg,method,payload=None):
        if method=='GET':
            return dict(generation='g',jobs=[j],last_seq=refs[0]['seq'],lease_seconds=120,interval=60,route_resume_confirmation=1)
        assert payload['route_confirmations']==refs and payload['samples']==[]
        if not accepted[0]:
            raise OSError('lost reply fixture')
        return {'ack':refs[0]['seq'],'route_confirmations':refs}
    a=agent.Agent(dict(generation='g'),spool,clock=lambda:now[0],transport=transport,process_factory=factory)
    try:
        a.tick();assert not works and spool.route_waiting(key) and spool.pending()==0
        now[0]=6;accepted[0]=True;a.tick()
        assert len(works)==1 and works[0][route.RESUME_CURSOR]==route.next_resume_cursor(rows)
    finally:
        a.close();spool.close()
