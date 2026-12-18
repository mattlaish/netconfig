"""Bounded observation-time reconstruction against actual local controller storage."""
import copy
import json
import time
from urllib.parse import urlencode

import pytest
from netconfig import historical_topology as history
from netconfig import site04_inventory_reconstruction as reconstruction
from netconfig import site04_durable_inventory as inventory
from netconfig import site04_permanent_ledger as ledger
from netconfig import site_snmp_controller as ctrl, site_snmp
from test_site_snmp_controller import setup, send, samples, count
from test_site04_durable_components import configure, emit, adj_report, ent_report, fixture_rows
from test_site_collectors import console
import test_site04_route_withdrawal as route


def collect(m, cutoff, device=''):
    return reconstruction.reconstruct(m,'branch',cutoff,device=device)


def archive_components(data):
    return data['archive']['inventory_components']


@pytest.mark.parametrize('cat',['lldp','cdp','identity'])
def test_exact_archived_component_view_uses_cutoff_not_current_checkpoint(setup,monkeypatch,cat):
    m,s,cfg,j=configure(setup,monkeypatch)
    first=ent_report() if cat=='identity' else adj_report(cat,((1,1,'a'),(2,2,'b')))
    t=time.time();emit(s,cfg,j[cat],first,ts=t)
    # The later checkpoint must not be used to reconstruct the earlier view.
    rows=fixture_rows();rows[2]['serial']=b'NEW'
    second=ent_report(rows,120,110) if cat=='identity' else adj_report(cat,((1,1,'a'),),up=120)
    emit(s,cfg,j[cat],second,2)
    before=collect(m,t)
    arc=archive_components(before)
    item=next(x for x in arc['scopes'] if x['category']==cat)
    assert item['state']=='reported_view_at_cutoff',item
    assert item['receipt']['seq']==1 and item['receipt']['observed_at']==t
    assert item['resource_count']==(5 if cat=='identity' else 2)
    assert item['binding']['job_key']==j[cat]['key']
    assert item['engine_epoch']['boots']==1
    assert before['durable_components']['state']=='checkpoint_not_reconstructable_at_cutoff'
    assert before['durable_components']['withheld_scopes']==1
    assert before['durable_components']['scopes']==[]
    after=collect(m,time.time())
    assert after['durable_components']['state']=='retained_evidence_only'
    assert all(r['resource_state']=='retained_unknown' for x in after['durable_components']['scopes'] for r in x['resources'])
    assert after['complete_inventory'] is False and after['physical_topology']=='unverified'


def test_unknown_does_not_fallback_to_older_positive_archive(setup,monkeypatch):
    m,s,cfg,j=configure(setup,monkeypatch);emit(s,cfg,j['lldp'],adj_report('lldp'))
    emit(s,cfg,j['lldp'],site_snmp.unknown('lldp',reason='timeout')[0],2)
    out=collect(m,time.time());item=archive_components(out)['scopes'][0]
    assert item['receipt']['seq']==2 and item['state'] in {'complete_evidence_unavailable','outside_admitted_disposition'}
    assert item['resources']==[] and item['resource_count'] is None
    assert out['durable_components']['count']>0
    assert all(r['latest_reason']=='timeout' for x in out['durable_components']['scopes'] for r in x['resources'])


def test_expired_archive_and_checkpoint_remain_independent_of_ledger(setup,monkeypatch):
    monkeypatch.setenv(ledger.FLAG,'1');m,s,cfg,j=configure(setup,monkeypatch)
    t=time.time();emit(s,cfg,j['lldp'],adj_report('lldp',((1,1,'a'),(2,2,'b'))),ts=t)
    emit(s,cfg,j['lldp'],adj_report('lldp',((1,1,'a'),),up=120),2)
    assert count(m,ledger.TABLE)==1
    later=t+8*86400;monkeypatch.setattr(inventory.time,'time',lambda:later);ctrl.prune_history(m,later)
    assert count(m,'site_snmp_history')==0
    a=collect(m,later);assert a['archive']['state']=='missing' and a['durable_components']['count']==2
    assert a['lifecycle']['records'][0]['seq']==2
    # A cutoff before the gap cannot see the later ledger receipt or rewind the checkpoint.
    a=collect(m,t);assert a['archive']['state']=='outside_archive_window'
    assert a['durable_components']['state']=='checkpoint_not_reconstructable_at_cutoff'
    assert a['lifecycle']['records']==[]
    later=t+31*86400;ctrl.prune_history(m,later)
    a=collect(m,later);assert a['durable_components']['state']=='not_captured'
    assert a['lifecycle']['records'][0]['seq']==2
    assert a['complete_inventory'] is False and not a['archive']['edges']


def test_route_checkpoint_not_rewound_and_archive_retains_original_rows(setup,monkeypatch):
    m,s,cfg,j=route.start(setup,monkeypatch);t=time.time()
    send(s,cfg,samples(j,route.report([route.V4,route.V6]),t))
    monkeypatch.setattr(inventory.time,'time',lambda:t+4)
    send(s,cfg,samples(j,route.report([route.V6],[route.V4],up=104),t+1,2))
    a=collect(m,t)
    assert a['durable_routes']['state']=='checkpoint_not_reconstructable_at_cutoff'
    g=a['archive'];assert g['state']=='available'
    views=g['nodes'][0]['route_views'];assert views[0]['freshness_receipt']['seq']==1
    assert {r['index'] for r in views[0]['resources']}=={route.V4,route.V6}
    assert not g['routes']  # positive-only rows remain outside path authority
    b=collect(m,t+4);assert b['durable_routes']['count']==2
    assert any('withdrawal_observation' in r for x in b['durable_routes']['scopes'] for r in x['resources'])


def test_cutoff_projection_does_not_mutate_storage(setup,monkeypatch):
    m,s,cfg,j=configure(setup,monkeypatch);emit(s,cfg,j['identity'],ent_report())
    before=m.db.conn.execute(f'SELECT body,digest,updated_at FROM {inventory.TABLE}').fetchone()
    raw=m.db.conn.execute('SELECT body FROM site_snmp_history').fetchone()['body']
    out=collect(m,time.time());assert out['durable_components']['count']>0
    after=m.db.conn.execute(f'SELECT body,digest,updated_at FROM {inventory.TABLE}').fetchone()
    assert dict(before)==dict(after) and raw==m.db.conn.execute('SELECT body FROM site_snmp_history').fetchone()['body']
    assert 'inventory_components' not in history.graph(m,'branch',time.time())


def test_future_reference_refuses_entire_checkpoint_scope(setup,monkeypatch):
    m,s,cfg,j=configure(setup,monkeypatch);emit(s,cfg,j['identity'],ent_report())
    raw=m.db.conn.execute(f'SELECT body FROM {inventory.TABLE}').fetchone()['body']
    scopes=json.loads(raw);scopes[0]['resources'][0]['observed_at']=time.time()+100
    body=inventory._dump(scopes)
    with m.db.conn.transaction():
        m.db.conn.execute(f'UPDATE {inventory.TABLE} SET body=?,digest=?',(body,inventory._digest(body)))
    a=collect(m,time.time());assert a['durable_components']['withheld_scopes']==1 and not a['durable_components']['scopes']


def test_boundary_checkpoint_cannot_be_rewound(setup,monkeypatch):
    m,s,cfg,j=configure(setup,monkeypatch);emit(s,cfg,j['lldp'],adj_report('lldp'))
    raw=m.db.conn.execute(f'SELECT body FROM {inventory.TABLE}').fetchone()['body']
    scopes=json.loads(raw);scopes[0]['boundary']='late_or_conflicting_receipt';scopes[0]['high_seq']=99
    body=inventory._dump(scopes)
    with m.db.conn.transaction():
        m.db.conn.execute(f'UPDATE {inventory.TABLE} SET body=?,digest=?',(body,inventory._digest(body)))
    assert collect(m,time.time())['durable_components']['state']=='checkpoint_not_reconstructable_at_cutoff'


def test_device_filter_and_budget(setup,monkeypatch):
    m,s,cfg,j=configure(setup,monkeypatch);emit(s,cfg,j['identity'],ent_report())
    assert archive_components(collect(m,time.time(),'other'))['scopes']==[]
    assert collect(m,time.time(),'other')['durable_components']['scopes']==[]
    assert collect(m,time.time(),'sw')['durable_components']['count']==5
    monkeypatch.setattr(reconstruction,'MAX_ARCHIVE_COMPONENTS',1)
    a=archive_components(collect(m,time.time()));assert a['state']=='budget_exceeded' and a['scopes']==[] and a['count'] is None


def test_historical_admission_required_even_when_graph_has_legacy_receipt(setup,monkeypatch):
    m,s,cfg,j=configure(setup,monkeypatch);emit(s,cfg,j['lldp'],adj_report('lldp'))
    monkeypatch.setattr('netconfig.site_roster.as_of',lambda *a:dict(state='missing',members=[]))
    a=collect(m,time.time());item=archive_components(a)['scopes'][0]
    assert item['state']=='outside_historical_admission' and item['resources']==[]
    assert a['durable_components']['scopes']==[]


@pytest.mark.parametrize('value',[-1,float('nan'),float('inf'),True,'100'])
def test_invalid_cutoff(setup,value):
    m,_,_=setup
    with pytest.raises(ValueError):
        collect(m,value)


def test_ledger_cutoff_and_cursor_use_same_bound(setup,monkeypatch):
    monkeypatch.setenv(ledger.FLAG,'1');m,s,cfg,j=configure(setup,monkeypatch);t=time.time()
    raw=dict(site='branch',generation=cfg['generation'],instance=cfg['instance'],device='sw',category='lldp',job_key=j['lldp']['key'],observed_at=t-10,seq=1,status='observed',body='[]')
    with m.db.conn.transaction():
        for n in (1,2,3):
            ledger._append(m.db.conn,dict(raw,seq=n,observed_at=t-10+n),[{'authority':'fixture','evidence':{'observed_at':t-11+n}}])
    monkeypatch.setattr(ledger,'MAX_DISPLAY',1)
    a=ledger.view(m,'branch',as_of=t-8);assert [r['seq'] for r in a['records']]==[2] and a['truncated']
    b=ledger.view(m,'branch',as_of=t-8,before=a['next_before']);assert [r['seq'] for r in b['records']]==[1] and not b['truncated']
    with m.db.conn.transaction():
        ledger._append(m.db.conn,dict(raw,seq=4,observed_at=t-6),[{'authority':'fixture','evidence':{'observed_at':t+10}}])
    bad=ledger.view(m,'branch',as_of=t);assert bad['state']=='invalid_receipt' and bad['records']==[]


def test_reconstruction_http_permissions_and_cutoff_links(console,monkeypatch):
    from netconfig.site_collectors import Sites
    from test_web_ux import _device
    m=console.m;m.settings.update(optional_site_collectors=True,optional_site_snmp=True,snmp_poll_interval=60)
    m.vault.create('fixture-only-password',iters=1000);m.unlock_vault('fixture-only-password')
    m.vault.set_secret('branch-snmp',community='fixture-community');_device(m,'sw','192.0.2.1',snmp_version='v2c',snmp_ref='branch-snmp')
    s=Sites(m);cfg=s.configure('branch','Branch',['sw'],'tester');cfg['instance']='b'*32
    m,s,cfg,j=configure((m,s,cfg),monkeypatch)
    emit(s,cfg,j['lldp'],adj_report('lldp',((1,1,'<script>'),)))
    cutoff=time.time();path='/site-snmp-history?'+urlencode(dict(site='branch',view='reconstruction',inventory_as_of=cutoff))
    code,headers,body=console.request('GET',path,token=console.session())
    assert code==200 and headers['Cache-Control']=='no-store'
    assert '3c7363726970743e' in body and 'fixture-auth' not in body and 'not a complete point-in-time inventory' in body
    assert f'inventory_as_of={cutoff}' in body and 'Long-term lifecycle events' in body
    assert console.request('GET',path,token=console.session('viewer'))[0]==403
    for view in ('reconstruction','inventory','component-inventory','permanent-ledger'):
        assert console.request('GET',f'/site-snmp-history?site=branch&view={view}&inventory_as_of=nan',token=console.session())[0]==400


def test_archive_conflicting_same_time_receipt_is_not_resolved(setup,monkeypatch):
    m,s,cfg,j=configure(setup,monkeypatch);t=time.time();emit(s,cfg,j['lldp'],adj_report('lldp'),ts=t)
    # Inject conflicting retained row to exercise defensive archive reading.
    with m.db.conn.transaction():
        m.db.conn.execute('''INSERT INTO site_snmp_history(site,generation,instance,device,category,observed_at,seq,job_key,body,status,disposition)
            SELECT site,generation,instance,device,category,observed_at,seq+1,job_key,body,status,disposition FROM site_snmp_history WHERE seq=1''')
    row=archive_components(collect(m,time.time()))['scopes'][0]
    assert row['state']=='conflicting_receipts' and row['resources']==[]


def test_archive_stale_does_not_claim_current_components(setup,monkeypatch):
    m,s,cfg,j=configure(setup,monkeypatch);t=time.time();emit(s,cfg,j['identity'],ent_report(),ts=t)
    monkeypatch.setattr(inventory.time,'time',lambda:t+901)
    a=collect(m,t+901);row=archive_components(a)['scopes'][0]
    assert row['state']=='stale' and row['resources']==[]
    assert a['durable_components']['count']==5
    assert all(r['unknown_reason']=='stale' for x in a['durable_components']['scopes'] for r in x['resources'])


def test_cutoff_respects_historical_and_current_admission(setup,monkeypatch):
    m,s,cfg,j=configure(setup,monkeypatch);t=time.time();emit(s,cfg,j['identity'],ent_report(),ts=t)
    orig=inventory.site_roster.as_of
    monkeypatch.setattr(inventory.site_roster,'as_of',lambda conn,site,when: dict(state='missing',members=[]) if when<=t else orig(conn,site,when))
    a=collect(m,t)
    assert a['durable_components']['withheld_scopes']==1 and a['durable_components']['scopes']==[]
    assert archive_components(a)['scopes'][0]['state']=='outside_historical_admission'


def test_explicit_empty_component_view_is_not_device_empty(setup,monkeypatch):
    m,s,cfg,j=configure(setup,monkeypatch);emit(s,cfg,j['lldp'],adj_report('lldp',()))
    a=collect(m,time.time());item=archive_components(a)['scopes'][0]
    assert item['state']=='empty_visible_cache_only' and item['resource_count']==0
    assert a['complete_inventory'] is False


def test_invalid_archive_component_body_is_not_reconstructed(setup,monkeypatch):
    m,s,cfg,j=configure(setup,monkeypatch);emit(s,cfg,j['identity'],ent_report())
    raw=m.db.conn.execute('SELECT body FROM site_snmp_history').fetchone()['body'];data=json.loads(raw)
    data[0][inventory.components.entity.FIELD]['identity']['boots']=0
    with m.db.conn.transaction():
        m.db.conn.execute('UPDATE site_snmp_history SET body=?',(json.dumps(data),))
    item=archive_components(collect(m,time.time()))['scopes'][0]
    assert item['state']=='invalid_receipt' and item['resources']==[]
