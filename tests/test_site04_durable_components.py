"""Actual SQLite controller ingestion and shared durability/retention checks."""
import time
import hashlib
import pytest
from netconfig import site04_durable_inventory as inv, site04_durable_components as dc
from netconfig import site_snmp_controller as ctrl, site_snmp as site
from test_site_snmp_controller import setup, assignment, send, samples, count
from test_site04_adjacency import report as adj_report
from test_site04_entity import report as ent_report, fixture_rows
from test_site_collectors import console


def configure(setup, monkeypatch, enable=True):
    m,s,cfg=setup
    m.vault.set_secret('branch-snmp',snmp_user='fixture',snmp_auth_proto='sha256',snmp_auth_pass='fixture-auth')
    m.inv.upsert(name='sw',snmp_version='v3',snmp_ref='branch-snmp')
    for k in ('NETCONFIG_SITE04_POSITIVE_NETWORK_RESOURCES','NETCONFIG_SITE04_ADJACENCY_LIFECYCLE','NETCONFIG_SITE04_POSITIVE_VENDOR_IDENTITY','NETCONFIG_SITE04_ENTITY_LIFECYCLE'):
        monkeypatch.setenv(k,'1')
    if enable:
        monkeypatch.setenv(dc.FLAG,'1')
    else:
        monkeypatch.delenv(dc.FLAG,raising=False)
    jobs=assignment(s,cfg,allow_adjacency_lifecycle=True,allow_entity_lifecycle=True)
    return m,s,cfg,jobs


def view(m):
    return inv.view(m,'branch',component_view=True)

def scope(m,cat):
    return next(s for s in view(m)['scopes'] if s['category']==cat)

def emit(s,cfg,j,r,seq=1,ts=None):
    return send(s,cfg,samples(j,[r],time.time() if ts is None else ts,seq))


@pytest.mark.parametrize('cat',['lldp','cdp','identity'])
def test_retention_after_archive_expiration(setup,monkeypatch,cat):
    m,s,cfg,j=configure(setup,monkeypatch)
    t=time.time(); r=ent_report() if cat=='identity' else adj_report(cat)
    emit(s,cfg,j[cat],r,ts=t)
    raw=m.db.conn.execute('SELECT body FROM site_snmp_history').fetchone()['body']
    assert view(m)['state']=='retained_evidence_only',view(m)
    assert all(x['observed_sha256']==hashlib.sha256(raw.encode()).hexdigest() for x in scope(m,cat)['resources'])
    assert inv.view(m,'branch')['state']=='disabled_or_unsupported'
    later=t+8*86400; monkeypatch.setattr(inv.time,'time',lambda:later)
    ctrl.prune_history(m,later)
    assert count(m,'site_snmp_history')==0
    assert all(x['observed_at']==t and x['resource_state']=='retained_unknown' for x in scope(m,cat)['resources'])
    later=t+31*86400;ctrl.prune_history(m,later)
    assert count(m,inv.TABLE)==0 and view(m)['state']=='not_captured'


@pytest.mark.parametrize('cat',['lldp','cdp'])
def test_omission_keeps_exact_timestamp_and_event(setup,monkeypatch,cat):
    m,s,cfg,j=configure(setup,monkeypatch);monkeypatch.setattr(ctrl,'ARCHIVE_ROWS',1)
    t=time.time();emit(s,cfg,j[cat],adj_report(cat,((1,1,'a'),(2,2,'b'))),ts=t)
    old={r['port']:r for r in scope(m,cat)['resources']};t2=time.time()
    emit(s,cfg,j[cat],adj_report(cat,((1,3,'a'),),up=120),2,t2)
    rows={r['port']:r for r in scope(m,cat)['resources']}
    assert count(m,'site_snmp_history')==1
    assert rows['1']['resource_key']==old['1']['resource_key'] and rows['1']['observed_at']==t2
    assert rows['2']['observed_at']==t and rows['2']['latest_reason']=='not_reobserved_in_complete_view'
    assert rows['2']['lifecycle_observation']['prior']['seq']==1
    assert rows['1']['lifecycle_observation']['event']['state']=='reobserved_reindexed'


@pytest.mark.parametrize('cat',['lldp','cdp','identity'])
def test_unknown_and_epoch_fence(setup,monkeypatch,cat):
    m,s,cfg,j=configure(setup,monkeypatch);r=ent_report() if cat=='identity' else adj_report(cat)
    t=time.time();emit(s,cfg,j[cat],r,ts=t)
    emit(s,cfg,j[cat],site.unknown(cat,reason='timeout')[0],2)
    assert all(x['observed_at']==t and x['latest_reason']=='timeout' for x in scope(m,cat)['resources'])
    r=ent_report(up=120) if cat=='identity' else adj_report(cat,up=120)
    field=dc.entity.FIELD if cat=='identity' else dc.adjacency.FIELD
    r[field]['identity']['boots']=2
    emit(s,cfg,j[cat],r,3)
    assert scope(m,cat)['boundary']=='authenticated_epoch_discontinuity'
    assert all(x['observed_seq']==3 and 'lifecycle_observation' not in x for x in scope(m,cat)['resources'])


def test_entity_slot_replacement_and_reindex(setup,monkeypatch):
    m,s,cfg,j=configure(setup,monkeypatch);t=time.time();emit(s,cfg,j['identity'],ent_report(),ts=t)
    rows=fixture_rows();rows[2]['serial']=b'NEW';rows[8]=rows.pop(3)
    emit(s,cfg,j['identity'],ent_report(rows,120,110),2)
    data=scope(m,'identity')['resources'];assert len(data)==6
    old=next(r for r in data if r['component']['serial']==b'PSU'.hex())
    assert old['observed_at']==t and old['latest_reason']=='reported_identity_changed_at_slot'
    fan=next(r for r in data if r['component']['serial']==b'FAN'.hex())
    assert fan['index']=='8' and fan['lifecycle_observation']['event']['state']=='reported_identity_reindexed'


def test_entity_ambiguous_receipt_local(setup,monkeypatch):
    m,s,cfg,j=configure(setup,monkeypatch);rows=fixture_rows();rows[2]['serial']=b''
    emit(s,cfg,j['identity'],ent_report(rows));emit(s,cfg,j['identity'],ent_report(rows,120,20),2)
    unknown=[r for r in scope(m,'identity')['resources'] if r['identity_state']=='identity_unproven']
    assert len(unknown)==2 and {r['observed_seq'] for r in unknown}=={1,2}


def test_default_off_no_backfill_and_capability_revocation(setup,monkeypatch):
    m,s,cfg,j=configure(setup,monkeypatch,False)
    emit(s,cfg,j['lldp'],adj_report('lldp'))
    assert count(m,inv.TABLE)==0
    monkeypatch.setenv(dc.FLAG,'1')
    assert view(m)['state']=='not_captured'
    j=assignment(s,cfg,allow_adjacency_lifecycle=True)
    emit(s,cfg,j['lldp'],adj_report('lldp',up=120),2)
    assert view(m)['count']==1
    assignment(s,cfg)
    assert view(m)['count']==0
    j=assignment(s,cfg,allow_adjacency_lifecycle=True)
    assert view(m)['count']==0
    emit(s,cfg,j['lldp'],adj_report('lldp',up=140),3)
    assert scope(m,'lldp')['boundary']=='assignment_or_membership_boundary'


def test_capacity_freezes_checkpoint_not_canonical(setup,monkeypatch):
    m,s,cfg,j=configure(setup,monkeypatch);monkeypatch.setattr(inv,'MAX_RESOURCES',1)
    emit(s,cfg,j['lldp'],adj_report('lldp'))
    before=m.db.conn.execute(f'SELECT body FROM {inv.TABLE}').fetchone()['body']
    emit(s,cfg,j['identity'],ent_report(),2)
    assert view(m)['state']=='capacity_exceeded'
    assert m.db.conn.execute(f'SELECT body FROM {inv.TABLE}').fetchone()['body']==before
    assert count(m,'site_snmp_history')==2


def test_transaction_rollback_and_retry(setup,monkeypatch):
    m,s,cfg,j=configure(setup,monkeypatch);real=inv._save
    def fail(*a,**kw):
        real(*a,**kw);raise RuntimeError('fixture rollback')
    monkeypatch.setattr(inv,'_save',fail)
    with pytest.raises(RuntimeError):
        emit(s,cfg,j['lldp'],adj_report('lldp'))
    assert count(m,inv.TABLE)==0 and count(m,'site_snmp_history')==0 and count(m,'site_snmp_pending')==1
    monkeypatch.setattr(inv,'_save',real);ctrl.project(m,'branch')
    assert view(m)['count']==1 and count(m,'site_snmp_pending')==0


def test_current_job_rotation_hides_prior(setup,monkeypatch):
    m,s,cfg,j=configure(setup,monkeypatch);emit(s,cfg,j['lldp'],adj_report('lldp'))
    m.vault.set_secret('branch-snmp',snmp_user='fixture',snmp_auth_proto='sha256',snmp_auth_pass='different-fixture-auth')
    assert view(m)['count']==0


def test_postgres_disabled(monkeypatch):
    # Opt-in alone without category flags or exact V9 guard is insufficient.
    monkeypatch.setenv(dc.FLAG,'1')
    class PG:
        dialect='postgres'
    assert all(not dc.enabled(PG(),c) for c in dc.CATEGORIES)

@pytest.mark.parametrize('cat',['lldp','cdp'])
def test_empty_scope_keeps_historical_positive(setup,monkeypatch,cat):
    m,s,cfg,j=configure(setup,monkeypatch);t=time.time();emit(s,cfg,j[cat],adj_report(cat),ts=t)
    emit(s,cfg,j[cat],adj_report(cat,(),up=120),2)
    a=scope(m,cat);assert a['component_observation']['kind']=='empty_visible_cache' and a['component_observation']['observed_count']==0
    assert a['resources'][0]['observed_at']==t and a['resources'][0]['latest_reason']=='not_reobserved_in_complete_view'
    assert 'component_anchor' not in a
    emit(s,cfg,j[cat],site.unknown(cat,reason='timeout')[0],3)
    a=scope(m,cat);assert 'component_observation' not in a and a['resources'][0]['observed_at']==t
    assert 'lifecycle_observation' not in a['resources'][0]


def test_late_receipt_retains_positive_and_fences_comparison(setup,monkeypatch):
    m,s,cfg,j=configure(setup,monkeypatch);t=time.time();emit(s,cfg,j['lldp'],adj_report('lldp'),ts=t)
    emit(s,cfg,j['lldp'],site.unknown('lldp',reason='timeout')[0],2,t-0.000001)
    a=scope(m,'lldp');assert a['resources'][0]['observed_at']==t and a['boundary']=='late_or_conflicting_receipt'
    emit(s,cfg,j['lldp'],adj_report('lldp',(),up=120),3)
    a=scope(m,'lldp');assert a['resources'][0]['latest_reason']=='not_reobserved_comparison_unproven'
    assert 'lifecycle_observation' not in a['resources'][0]


def test_entity_change_contradiction_preserves_old_clock(setup,monkeypatch):
    m,s,cfg,j=configure(setup,monkeypatch);t=time.time();emit(s,cfg,j['identity'],ent_report(),ts=t)
    rows=fixture_rows();rows[2]['serial']=b'NEW'
    emit(s,cfg,j['identity'],ent_report(rows,120,20),2)
    a=scope(m,'identity');assert a['boundary']=='entity_change_continuity_unproven'
    assert all(x['observed_at']==t for x in a['resources']) and 'component_observation' not in a


def test_route_and_component_share_checkpoint_not_view(setup,monkeypatch):
    from test_site04_route_projection import configure as route_config, positive
    from test_site04_route_history import V4,proof
    m,s,cfg,j=configure(setup,monkeypatch);emit(s,cfg,j['lldp'],adj_report('lldp'))
    monkeypatch.setenv(inv.FLAG,'1')
    m,s,cfg,rj=route_config((m,s,cfg),monkeypatch)
    # route-only issuance revokes omitted component jobs by design; reissue both.
    jobs=assignment(s,cfg,allow_routes=True,allow_positive_routes=True,allow_adjacency_lifecycle=True,allow_entity_lifecycle=True)
    emit(s,cfg,jobs['routes'],positive(proof([V4]))[0],2)
    emit(s,cfg,jobs['lldp'],adj_report('lldp',up=120),3)
    assert {x['category'] for x in view(m)['scopes']}=={'lldp'}
    assert {x['category'] for x in inv.view(m,'branch')['scopes']}=={'routes'}
    assert count(m,inv.TABLE)==1


def test_reopen_and_restore(tmp_path,monkeypatch):
    from test_site04_restore_fence import create_fixture, manager, snapshot, restore, PW
    home=tmp_path/'home';m,s,cfg=create_fixture(home)
    try:
        m,s,cfg,j=configure((m,s,cfg),monkeypatch);t=time.time();emit(s,cfg,j['identity'],ent_report(),ts=t)
        later=t+8*86400;monkeypatch.setattr(inv.time,'time',lambda:later);ctrl.prune_history(m,later)
    finally:
        m.close()
    snap=tmp_path/'snap';assert snapshot(home,snap)['verified'];m=manager(home)
    try:
        assert view(m)['count']==0 # locked Vault cannot verify current assignment
        m.unlock_vault(PW)
        assert all(r['observed_at']==t for r in scope(m,'identity')['resources']) and count(m,'site_snmp_history')==0
    finally:
        m.close()
    assert restore(home,snap)['collector_repair_required'];m=manager(home)
    try:
        assert view(m)['state']=='outside_pairing'
    finally:
        m.close()


def test_web_permission_and_escaping(console,monkeypatch):
    from netconfig.site_collectors import Sites
    from test_web_ux import _device
    m=console.m;m.settings.update(optional_site_collectors=True,optional_site_snmp=True,snmp_poll_interval=60)
    m.vault.create('fixture-only-password',iters=1000);m.unlock_vault('fixture-only-password')
    m.vault.set_secret('branch-snmp',community='fixture-community');_device(m,'sw','192.0.2.1',snmp_version='v2c',snmp_ref='branch-snmp')
    s=Sites(m);cfg=s.configure('branch','Branch',['sw'],'tester');cfg['instance']='b'*32
    m,s,cfg,j=configure((m,s,cfg),monkeypatch);emit(s,cfg,j['lldp'],adj_report('lldp',((1,1,'<script>'),)))
    path='/site-snmp-history?site=branch&view=component-inventory'
    status,headers,body=console.request('GET',path,token=console.session())
    assert status==200 and headers['Cache-Control']=='no-store' and 'retained Unknown' in body
    assert '3c7363726970743e' in body and 'fixture-auth' not in body
    assert console.request('GET',path,token=console.session('viewer'))[0]==403


def test_duplicate_ack_no_refresh(setup,monkeypatch):
    m,s,cfg,j=configure(setup,monkeypatch);t=time.time();r=adj_report('lldp');emit(s,cfg,j['lldp'],r,ts=t)
    before=m.db.conn.execute(f'SELECT body FROM {inv.TABLE}').fetchone()['body']
    assert emit(s,cfg,j['lldp'],r,ts=t)['ack']==1
    assert m.db.conn.execute(f'SELECT body FROM {inv.TABLE}').fetchone()['body']==before


def test_entity_change_watermark_across_unknown_and_repeated_contradiction(setup,monkeypatch):
    m,s,cfg,j=configure(setup,monkeypatch);t=time.time();emit(s,cfg,j['identity'],ent_report(),ts=t)
    emit(s,cfg,j['identity'],site.unknown('identity',reason='timeout')[0],2)
    rows=fixture_rows();rows[2]['serial']=b'NEW'
    for seq,up in ((3,120),(4,140)):
        emit(s,cfg,j['identity'],ent_report(rows,up,20),seq)
        a=scope(m,'identity');assert a['boundary']=='entity_change_continuity_unproven'
        assert all(x['observed_at']==t for x in a['resources'])
    emit(s,cfg,j['identity'],ent_report(rows,160,150),5)
    a=scope(m,'identity');assert any(x['observed_seq']==5 for x in a['resources'])
    assert all('lifecycle_observation' not in x for x in a['resources'])


@pytest.mark.parametrize('cat',['lldp','cdp','identity'])
def test_expiration_independent_of_newer_scope_receipt(setup,monkeypatch,cat):
    m,s,cfg,j=configure(setup,monkeypatch);t=time.time();r=ent_report() if cat=='identity' else adj_report(cat)
    emit(s,cfg,j[cat],r,ts=t)
    later=t+8*86400;monkeypatch.setattr(inv.time,'time',lambda:later)
    emit(s,cfg,j[cat],site.unknown(cat,reason='timeout')[0],2,later)
    later=t+31*86400
    a=scope(m,cat);assert a['resources']==[] and 'component_epoch' not in a
    ctrl.prune_history(m,later)
    a=scope(m,cat);assert a['resources']==[] and 'component_epoch' not in a


def test_corrupt_shared_checkpoint_refuses_without_backfill(setup,monkeypatch):
    m,s,cfg,j=configure(setup,monkeypatch);emit(s,cfg,j['identity'],ent_report())
    with ctrl.write_transaction(m.db.conn):
        m.db.conn.execute(f"UPDATE {inv.TABLE} SET body='[]'")
    assert view(m)['state']=='invalid_checkpoint'
    emit(s,cfg,j['identity'],ent_report(up=120),2)
    assert view(m)['state']=='invalid_checkpoint' and count(m,'site_snmp_history')==2
