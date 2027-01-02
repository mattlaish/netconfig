"""Real SQLite ingestion with synthetic SNMP; historical authority only."""
import json
import time
import pytest
from netconfig import site04_permanent_ledger as ledger, site04_durable_inventory as inv
from netconfig import site_snmp_controller as ctrl, site_snmp as site
from test_site_snmp_controller import setup, send, samples, count
from test_site04_permanent_ledger import on, records
from test_site04_durable_components import configure, emit, ent_report, fixture_rows
import test_site04_tombstones as prior

MAPPING_RETURN='historical_applied_mapping_return_after_eviction'
ENTITY_RETURN='historical_reported_identity_return_after_slot_change'


def events(m, authority):
    return [event for record in records(m) for event in record['events'] if event['authority']==authority]


def mapping_gap(setup, monkeypatch, category):
    on(monkeypatch)
    m,s,cfg,jobs,t=prior.cfg_extended(setup,monkeypatch)
    j=jobs[category]
    t=time.time()
    monkeypatch.setattr(inv.time,'time',lambda:t+10)
    if category=='ip_neighbors':
        initial=prior.positive(monkeypatch,j,prior.ipvalues([prior.IP1,prior.IP2]))
        gap=prior.invalid(monkeypatch,j)
    else:
        initial=prior.positive(monkeypatch,j,prior.fdbvalues([prior.FDB1,prior.FDB2]))
        gap=prior.neg_fdb(monkeypatch,j)
    send(s,cfg,samples(j,initial,t))
    # Retain the initial raw row until the existing removal authority has used it.
    # The subsequent cap evicts both raw receipts atomically, not by hand deletion.
    monkeypatch.setattr(ctrl,'ARCHIVE_ROWS',0)
    send(s,cfg,samples(j,gap,t+2,2))
    assert count(m,'site_snmp_history')==0
    assert len(records(m))==1
    monkeypatch.setattr(ctrl,'ARCHIVE_ROWS',1)
    return m,s,cfg,j,t


def mapping_positive(monkeypatch,j,category,*,changed=False,boots=3):
    if category=='ip_neighbors':
        r=prior.IP1 if not changed else (*prior.IP1[:2],'020000000099',prior.IP1[3])
        return prior.positive(monkeypatch,j,prior.ipvalues([r]),ticks=1500,boots=boots)
    r=prior.FDB1 if not changed else (*prior.FDB1[:2],7,prior.FDB1[3])
    return prior.positive(monkeypatch,j,prior.fdbvalues([r]),ticks=1500,boots=boots)


@pytest.mark.parametrize('category',['ip_neighbors','vlan_fdb'])
def test_mapping_return_after_raw_eviction(setup,monkeypatch,category):
    m,s,cfg,j,t=mapping_gap(setup,monkeypatch,category)
    gap=records(m)[0]
    anchor=gap['events'][0]['positive_receipt']
    assert anchor['seq']==1 and len(anchor['sha256'])==64
    send(s,cfg,samples(j,mapping_positive(monkeypatch,j,category),t+3,3))
    result=events(m,MAPPING_RETURN)
    assert len(result)==1
    assert [result[0]['evidence'][k]['seq'] for k in ('prior','gap','receipt')]==[1,2,3]
    assert result[0]['evidence']['prior']==anchor
    assert result[0]['evidence']['gap']['sha256']==gap['sha256']
    assert count(m,'site_snmp_history')==1
    assert records(m)[1]==gap


@pytest.mark.parametrize('fault',['unknown','changed','epoch','nonadjacent','missing_anchor','digest','disabled'])
def test_mapping_return_refuses_unqualified_gap(setup,monkeypatch,fault):
    m,s,cfg,j,t=mapping_gap(setup,monkeypatch,'vlan_fdb')
    seq=3
    if fault=='unknown':
        send(s,cfg,samples(j,site.unknown('vlan_fdb',reason='timeout'),t+3,3)); seq=4
    if fault=='nonadjacent':
        seq=4
    if fault in {'missing_anchor','digest'}:
        conn=m.db.conn
        raw=records(m)[0]
        if fault=='missing_anchor':
            raw['events'][0].pop('positive_receipt',None)
        body=ledger._dump(raw)
        with conn.transaction():
            conn.execute(f'UPDATE {ledger.TABLE} SET body=?,digest=?',(body,ledger._digest(body) if fault=='missing_anchor' else '0'*64))
    if fault=='disabled':
        monkeypatch.delenv(ledger.FLAG)
    send(s,cfg,samples(j,mapping_positive(monkeypatch,j,'vlan_fdb',changed=fault=='changed',boots=4 if fault=='epoch' else 3),t+4,seq))
    if fault=='digest':
        assert ledger.view(m,'branch')['state']=='invalid_receipt'
    else:
        assert not events(m,MAPPING_RETURN)


def entity_gap(setup,monkeypatch):
    on(monkeypatch);m,s,cfg,j=configure(setup,monkeypatch);t=time.time()
    monkeypatch.setattr(inv.time,'time',lambda:t+4)
    monkeypatch.setattr(ctrl,'ARCHIVE_ROWS',1)
    emit(s,cfg,j['identity'],ent_report(),ts=t)
    rows=fixture_rows();rows[2]['serial']=b'REPLACEMENT'
    emit(s,cfg,j['identity'],ent_report(rows,120,110),2,t+1)
    assert count(m,'site_snmp_history')==1
    return m,s,cfg,j['identity'],t


def test_entity_reported_identity_return_across_eviction(setup,monkeypatch):
    m,s,cfg,j,t=entity_gap(setup,monkeypatch)
    emit(s,cfg,j,ent_report(fixture_rows(),140,130),3,t+2)
    result=events(m,ENTITY_RETURN)
    assert len(result)==1
    assert [result[0]['evidence'][k]['seq'] for k in ('prior','gap','receipt')]==[1,2,3]
    assert count(m,'site_snmp_history')==1


@pytest.mark.parametrize('fault',['unknown','epoch','last_change','other_identity','duplicate'])
def test_entity_return_requires_exact_reported_slot_identity(setup,monkeypatch,fault):
    m,s,cfg,j,t=entity_gap(setup,monkeypatch);seq=3
    if fault=='unknown':
        emit(s,cfg,j,site.unknown('identity',reason='timeout')[0],3,t+2);seq=4
    rows=fixture_rows()
    if fault=='other_identity':
        rows[2]['serial']=b'OTHER'
    if fault=='duplicate':
        copy=dict(rows[2]);copy['position']=8;rows[7]=copy
    report=ent_report(rows,140,110 if fault=='last_change' else 130)
    if fault=='epoch':
        report[inv.components.entity.FIELD]['identity']['boots']=99
    emit(s,cfg,j,report,seq,t+3)
    assert not events(m,ENTITY_RETURN)


def test_mapping_return_rolls_back_and_retries(setup,monkeypatch):
    m,s,cfg,j,t=mapping_gap(setup,monkeypatch,'vlan_fdb')
    old=m.db.get_vlan_fdb('sw')
    monkeypatch.setattr(ledger,'MAX_BATCHES',1)
    with pytest.raises(RuntimeError,match='capacity exceeded'):
        send(s,cfg,samples(j,mapping_positive(monkeypatch,j,'vlan_fdb'),t+3,3))
    assert m.db.get_vlan_fdb('sw')==old and count(m,'site_snmp_pending')==1
    assert not events(m,MAPPING_RETURN)
    monkeypatch.setattr(ledger,'MAX_BATCHES',100000)
    ctrl.project(m,'branch')
    assert count(m,'site_snmp_pending')==0 and len(events(m,MAPPING_RETURN))==1


def test_archive_present_preserves_legacy_event_only(setup,monkeypatch):
    on(monkeypatch);m,s,cfg,jobs,t=prior.cfg_extended(setup,monkeypatch);j=jobs['vlan_fdb']
    t=time.time();monkeypatch.setattr(inv.time,'time',lambda:t+10)
    send(s,cfg,samples(j,prior.positive(monkeypatch,j,prior.fdbvalues([prior.FDB1])),t))
    send(s,cfg,samples(j,prior.neg_fdb(monkeypatch,j),t+2,2))
    send(s,cfg,samples(j,mapping_positive(monkeypatch,j,'vlan_fdb'),t+3,3))
    assert not events(m,MAPPING_RETURN)
    assert records(m)[0]['events'][0]['evidence']['event']=='reobserved'


def test_entity_plain_absence_is_not_slot_change(setup,monkeypatch):
    on(monkeypatch);m,s,cfg,j=configure(setup,monkeypatch);t=time.time()
    monkeypatch.setattr(inv.time,'time',lambda:t+4);monkeypatch.setattr(ctrl,'ARCHIVE_ROWS',1)
    emit(s,cfg,j['identity'],ent_report(),ts=t)
    rows=fixture_rows();del rows[2]
    emit(s,cfg,j['identity'],ent_report(rows,120,110),2,t+1)
    emit(s,cfg,j['identity'],ent_report(fixture_rows(),140,130),3,t+2)
    assert not events(m,ENTITY_RETURN)
