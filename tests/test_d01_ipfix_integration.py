"""D01 source/isolated contracts; no actual exporter or deployment.

The SQL bridge exercises the application's transactions against SQLite. It is
not PostgreSQL DDL, driver, permissions, concurrency or native qualification.
"""
import csv
import io
import ipaddress
import json
import os
import stat
import struct
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from netconfig import config, netflow as nf, netflow_history as nh
from netconfig import ipfix_runtime as rt
from netconfig import web_ipfix, web_traffic, web_history
from netconfig.manager import Manager
from netconfig.web import Console
from test_flw02_offline_ipfix import message, template, set_
from test_netflow_history import SqlBridge, flow
from test_web_ux import _device, console  # existing local HTTP fixture

SOURCE = ('192.0.2.10', 40000)
FIELDS = [(8, 4), (12, 4), (1, 8), (2, 8), (4, 1), (7, 2), (11, 2)]
V6_FIELDS = [(27, 16), (28, 16), *FIELDS[2:]]


def draft(**changes):
    return dict(device='fixture-router', source_port=SOURCE[1], domain=4,
                evidence_ref='synthetic-review-01', unsampled=True, controlled_udp=True) | changes


@pytest.fixture
def manager(tmp_path):
    m = Manager(str(tmp_path / 'core'))
    try:
        _device(m, 'fixture-router', SOURCE[0], netflow=True)
        m.settings['netflow_enabled'] = True
        yield m
    finally:
        m.close()


def replace(store, drafts):
    return store.replace('synthetic-admin', store.read()['revision'], json.dumps(drafts))


def configured(manager, history=None):
    store = rt.store_for(manager)
    policy = replace(store, [draft()])
    gate = rt.Admission(store)
    col = nf.Collector(ipfix=gate, history=history, max_flows=64)
    return store, policy, gate, col, rt.source_key(policy['profiles'][0])


def raw(*, ipv6=False, byte_count=1500, packet_count=2, sport=50000, dport=443, times=None):
    src, dst = (('2001:db8::1', '2001:db8::2') if ipv6 else ('10.0.0.2', '198.51.100.2'))
    data = (ipaddress.ip_address(src).packed + ipaddress.ip_address(dst).packed +
            struct.pack('!QQBHH', byte_count, packet_count, 6, sport, dport))
    return data + (struct.pack('!II', *times) if times is not None else b'')


def ingest(col, *sets, seq=0, now=None, clock=1, domain=4, addr=SOURCE, export_time=None):
    now = int(time.time()) if now is None else now
    packet = message(*sets, domain=domain, sequence=seq,
                     time=int(now) if export_time is None else export_time)
    return col.accept_datagram(packet, addr, now=now, monotonic=clock)


def test_default_off_never_reads_core_for_unadmitted_datagram(manager, monkeypatch):
    store = rt.store_for(manager)
    gate = rt.Admission(store)
    col = nf.Collector(ipfix=gate)
    def unexpected(*a, **k):
        raise AssertionError('unadmitted datagram queried authority')
    monkeypatch.setattr(store, 'read', unexpected)
    monkeypatch.setattr(manager.inv, 'all', unexpected)
    assert not ingest(col, template(FIELDS), set_(256, raw()))
    assert gate.counts['disabled'] == 1
    assert gate.sessions == {} and col.exporters() == {} and col._parser.templates == {}
    assert not store.path.exists()


@pytest.mark.parametrize('changes', [
    {'unsampled': False}, {'unsampled': 'true'}, {'controlled_udp': False},
    {'domain': True}, {'domain': 2**32}, {'source_port': 0}, {'source_port': True},
    {'evidence_ref': ''}, {'evidence_ref': 'https://example.test/private'},
    {'source': SOURCE[0]}, {'device': 'not-enrolled'},
])
def test_policy_requires_exact_explicit_attestations_and_inventory(manager, changes):
    store = rt.store_for(manager)
    before = manager.db.recent_audit()
    with pytest.raises(rt.PolicyError):
        replace(store, [draft(**changes)])
    assert not store.path.exists() and manager.db.recent_audit() == before


def test_duplicate_json_and_source_ambiguity_rejected(manager):
    store = rt.store_for(manager)
    with pytest.raises(rt.PolicyError):
        store.replace('admin', '', '[{"device":"x","device":"y"}]')
    _device(manager, 'other', SOURCE[0], netflow=True)
    with pytest.raises(rt.PolicyError):
        replace(store, [draft()])
    assert not store.path.exists()


def test_disabled_device_or_legacy_flow_not_selected(manager):
    store = rt.store_for(manager)
    manager.inv.upsert(name='fixture-router', enabled=False)
    with pytest.raises(rt.PolicyError):
        replace(store, [draft()])
    manager.inv.upsert(name='fixture-router', enabled=True, netflow=False)
    with pytest.raises(rt.PolicyError):
        replace(store, [draft()])


def test_stale_policy_revision_and_audited_digest(manager):
    store, policy, gate, _, key = configured(manager)
    assert len(key) <= 64 and key != SOURCE[0]
    assert stat.S_IMODE(store.path.stat().st_mode) == 0o600
    confirmed, intent = manager.db.recent_audit()[:2]
    assert confirmed['action'] == 'ipfix_policy_publication_confirmed'
    assert intent['action'] == 'ipfix_policy_change_intent'
    assert all(a['target'] == policy['revision'] and a['detail'] == rt._intent_detail(policy) for a in (confirmed, intent))
    with pytest.raises(rt.PolicyError, match='changed'):
        store.replace('admin', '', '[]')
    assert store.read() == policy and gate.status()['enabled']


def test_unauthorized_source_port_domain_and_short_header_do_not_allocate_state(manager, monkeypatch):
    store, _, gate, col, _ = configured(manager)
    monkeypatch.setattr(store, 'authorized_snapshot', lambda: pytest.fail('unauthorized query'))
    for addr, domain in [(('192.0.2.11', 40000), 4), ((SOURCE[0], 40001), 4), (SOURCE, 5)]:
        assert not ingest(col, template(FIELDS), set_(256, raw()), addr=addr, domain=domain)
    assert not col.accept_datagram(b'\0\x0a', SOURCE)
    assert gate.counts['unauthorized'] == 4 and gate.sessions == {} and col.exporters() == {}


def test_canonical_ipv4_and_ipv6_exact_integer_zero_and_time_provenance(manager):
    _, policy, gate, col, key = configured(manager)
    now = int(time.time())
    assert ingest(col, template(FIELDS), set_(256, raw(byte_count=2**64-1, packet_count=0, sport=0)), now=now)
    assert ingest(col, template(V6_FIELDS + [(150,4),(151,4)], 257),
                  set_(257, raw(ipv6=True, times=(now-20, now-1))), seq=1, now=now, clock=2)
    first, second = reversed(col.flows_for(key))
    assert first['bytes'] == 2**64-1 and first['packets'] == first['sport'] == 0
    assert first['ts'] == second['ts'] == now and second['src'] == '2001:db8::1'
    p = second['ipfix_provenance']
    assert p['flow_start_seconds'] == now-20 and p['flow_end_seconds'] == now-1
    assert p['policy_revision'] == policy['revision'] and p['profile_id'] == policy['profiles'][0]['profile_id']
    assert p['sampling'] == 'operator_attested_unsampled' and p['sequence'] == 1 and p['template_id'] == 257
    assert first['ipfix_provenance']['flow_start_seconds'] is None
    assert col.flows_for(SOURCE[0]) == [] and gate.status()['accepted_records'] == 2


def test_multiple_profiles_have_independent_template_state(manager):
    _device(manager, 'second-router', '192.0.2.11', netflow=True)
    store = rt.store_for(manager)
    policy = replace(store, [draft(), draft(device='second-router')])
    gate = rt.Admission(store); col = nf.Collector(ipfix=gate)
    assert ingest(col, template(FIELDS))
    assert not ingest(col, set_(256, raw()), addr=('192.0.2.11', 40000))
    assert ingest(col, set_(256, raw()), clock=2)
    assert gate.counts['format_rejected'] == 1
    assert col.packet_count(rt.source_key(policy['profiles'][0])) == 2
    assert col.flows_for(rt.source_key(policy['profiles'][1])) == []


def test_template_refresh_expiry_and_blocked_session(manager):
    _, _, gate, col, key = configured(manager)
    now = int(time.time())
    assert ingest(col, template(FIELDS), now=now, clock=0)
    assert ingest(col, template(FIELDS), now=now, clock=299)
    assert ingest(col, set_(256, raw()), now=now, clock=598)
    assert not ingest(col, set_(256, raw()), seq=1, now=now, clock=599)
    assert not ingest(col, template(FIELDS), set_(256, raw()), seq=1, now=now, clock=600)
    assert len(col.flows_for(key)) == 1 and gate.counts['format_rejected'] == 1
    assert gate.counts['session_blocked'] == 1 and not gate.status()['enabled']


@pytest.mark.parametrize('second_seq', [0, 2, 0xffffffff])
def test_gap_duplicate_or_backward_sequence_latches(manager, second_seq):
    _, _, gate, col, key = configured(manager)
    assert ingest(col, template(FIELDS), set_(256, raw()), seq=0)
    assert not ingest(col, set_(256, raw()), seq=second_seq, clock=2)
    assert not ingest(col, template(FIELDS), set_(256, raw()), seq=1, clock=3)
    assert len(col.flows_for(key)) == 1 and gate.counts['sequence_anomaly'] == 1


def test_sequence_wrap_and_export_time_not_receive_time(manager):
    _, _, gate, col, key = configured(manager)
    now = int(time.time())
    assert ingest(col, template(FIELDS), set_(256, raw()), seq=0xffffffff, now=now, export_time=now-1)
    assert ingest(col, set_(256, raw()), seq=0, now=now+1, clock=2, export_time=now)
    assert col.flows_for(key)[0]['ts'] == now+1
    assert col.flows_for(key)[0]['ipfix_provenance']['export_time'] == now
    assert not ingest(col, set_(256, raw()), seq=1, now=now+2, clock=3, export_time=now-1)
    assert gate.counts['sequence_anomaly'] == 1


def test_missing_fields_reject_whole_message_no_partial_ring_or_queue(manager):
    history = nh.FlowHistory(lambda: None)
    _, _, gate, col, key = configured(manager, history)
    assert not ingest(col, template(FIELDS), set_(256, raw()), template([(1,8)], 257), set_(257, b'\0'*8))
    assert not col.flows_for(key) and history.status()['pending'] == 0
    assert gate.counts['format_rejected'] == 1


@pytest.mark.parametrize('case', ['options', 'template-change', 'future', 'time-order', 'empty'])
def test_unsupported_semantics_never_enter_analysis(manager, case):
    _, _, gate, col, key = configured(manager)
    now = int(time.time())
    if case == 'options':
        ok = ingest(col, set_(3,b'12345678'))
    elif case == 'template-change':
        assert ingest(col, template(FIELDS))
        ok = ingest(col, template(V6_FIELDS), clock=2)
    elif case == 'future':
        ok = ingest(col, template(FIELDS), set_(256,raw()), now=now, export_time=now+301)
    elif case == 'time-order':
        ok = ingest(col, template(FIELDS+[(150,4),(151,4)]), set_(256,raw(times=(now,now+1))), now=now)
    else:
        ok = ingest(col)
    assert not ok and not col.flows_for(key)
    assert gate.counts['format_rejected'] + gate.counts['sequence_anomaly'] == 1


def test_inventory_revision_change_fails_closed_without_rebinding(manager):
    _, _, gate, col, key = configured(manager)
    assert ingest(col, template(FIELDS), set_(256,raw()))
    manager.inv.upsert(name='fixture-router', notes='operator changed saved device')
    assert not ingest(col, set_(256,raw()), seq=1, clock=2)
    assert gate.counts['binding_changed'] == 1 and gate.sessions == {} and len(col.flows_for(key)) == 1
    assert not rt.current_links(manager, manager.inv.get('fixture-router'))


def test_revoke_preserves_pending_and_history_old_policy_cannot_revive(manager):
    worker = nh.FlowHistory(lambda: None)
    store, old, gate, col, key = configured(manager, worker)
    old_bytes = store.path.read_bytes()
    assert ingest(col, template(FIELDS), set_(256, raw()))
    assert worker.status()['pending'] == 1
    replace(store, [])
    assert not ingest(col, set_(256,raw()), seq=1, clock=2)
    assert gate.sessions == {} and not gate.status()['enabled'] and worker.status()['pending'] == 1
    assert len(col.flows_for(key)) == 1
    # A stale protected-file restore cannot overrule the latest audited intent.
    store.path.write_bytes(old_bytes)
    restarted = nf.Collector(ipfix=rt.Admission(store))
    assert not ingest(restarted, template(FIELDS),set_(256,raw()))
    new = replace(store, [draft()]); new_key = rt.source_key(new['profiles'][0])
    assert new_key != key and new['revision'] != old['revision']
    assert not ingest(col, template(FIELDS),set_(256,raw()))  # original runtime stays revoked
    assert ingest(nf.Collector(ipfix=rt.Admission(store)), template(FIELDS),set_(256,raw()))


def test_unmatched_audit_or_unsafe_file_prevents_activation(manager):
    store, old, _, _, _ = configured(manager)
    changed = json.loads(store.path.read_text()); changed['profiles'][0]['evidence_ref'] = 'different'
    store.path.write_text(json.dumps(changed))
    assert not rt.Admission(store).status()['enabled']
    store.path.write_text(json.dumps(old)); store.path.chmod(0o644)
    assert not rt.Admission(store).status()['enabled']
    store.path.chmod(0o600)
    assert rt.Admission(store).status()['enabled']


def test_failed_file_publish_after_audit_revokes_old_policy(manager, monkeypatch):
    store, _, gate, col, key = configured(manager)
    assert ingest(col,template(FIELDS),set_(256,raw()))
    monkeypatch.setattr(rt.os,'replace', lambda *a: (_ for _ in ()).throw(OSError('private')))
    with pytest.raises(OSError):
        replace(store, [])
    assert not ingest(col,set_(256,raw()),seq=1,clock=2)
    assert len(col.flows_for(key)) == 1 and not gate.status()['enabled']
    assert not rt.Admission(store).status()['enabled']


def test_audit_failure_cannot_publish_new_policy(manager, monkeypatch):
    store = rt.store_for(manager)
    monkeypatch.setattr(manager.db,'audit',lambda *a: (_ for _ in ()).throw(OSError('private')))
    with pytest.raises(OSError):
        replace(store,[draft()])
    assert not store.path.exists()


def test_hold_and_site_or_global_disable_fail_closed(manager, monkeypatch):
    store, _, gate, col, _ = configured(manager)
    manager.settings['optional_site_collectors'] = True
    assert not ingest(col,template(FIELDS),set_(256,raw()))
    with pytest.raises(rt.PolicyError):
        replace(store,[])
    manager.settings['optional_site_collectors'] = False
    col = nf.Collector(ipfix=rt.Admission(store))
    manager.settings['netflow_enabled'] = False
    assert not ingest(col,template(FIELDS),set_(256,raw()))
    manager.settings['netflow_enabled'] = True
    assert not ingest(col,template(FIELDS),set_(256,raw()))
    monkeypatch.setattr(rt,'require_unheld',lambda: (_ for _ in ()).throw(RuntimeError('HOLD')))
    assert not rt.Admission(store).status()['enabled']
    with pytest.raises(RuntimeError):
        replace(store,[])


def test_existing_v5_path_remains_independent_of_ipfix_policy(manager):
    _, _, gate, col, key = configured(manager)
    packet=bytearray(72);struct.pack_into('>HH',packet,0,5,1)
    struct.pack_into('>II',packet,24,0x0a000002,0xc6336402)
    struct.pack_into('>II',packet,40,2,1500);struct.pack_into('>HH',packet,56,50000,443);packet[62]=6
    assert col.accept_datagram(bytes(packet),SOURCE)
    assert ingest(col,template(FIELDS),set_(256,raw()))
    assert col.flows_for(SOURCE[0])[0]['bytes'] == 1500
    assert 'ipfix_provenance' not in col.flows_for(SOURCE[0])[0]
    assert col.flows_for(key)[0]['ipfix_provenance']['version'] == 10
    assert gate.counts['accepted_messages'] == 1


class D01SqlBridge(SqlBridge):
    """Only adapt the PostgreSQL additive DDL syntax for SQLite test storage."""
    def execute(self, sql, args=()):
        if sql.startswith(f'ALTER TABLE {nh.TABLE} ADD COLUMN IF NOT EXISTS '):
            sql = sql.replace('ADD COLUMN IF NOT EXISTS','ADD COLUMN')
        return super().execute(sql,args)


@pytest.fixture
def backend(tmp_path, monkeypatch):
    path = str(tmp_path / 'flow-history.sqlite')
    monkeypatch.setattr(nh.PgFlowHistory,'_connect',lambda self: D01SqlBridge(path))
    b = nh.PgFlowHistory(); b.ensure_schema()
    return b


def test_full_pipeline_ring_pending_history_restart_analysis_csv_daily(manager, backend, monkeypatch):
    now = int(time.time())
    worker = nh.FlowHistory(lambda: backend)
    store, policy, gate, col, key = configured(manager, worker)
    legacy = flow(now-1,exporter=SOURCE[0],bytes=100)
    backend.write([legacy])
    with backend._connect() as c:
        assert nh.PROVENANCE not in [d[0] for d in c.execute(f'SELECT * FROM {nh.TABLE} LIMIT 0').description]
    assert ingest(col,template(FIELDS),set_(256,raw(byte_count=2**53+1)), now=now)
    assert worker.status()['pending'] == 1
    pending = worker.read_window(now-10,now+1,exporter=key)['flows']
    assert len(pending)==1 and pending[0]['ipfix_provenance']['policy_revision']==policy['revision']
    assert worker.flush_once(now=now+1)
    assert worker.status()['written'] == 1 and worker.status()['pending'] == 0
    stored = nh.PgFlowHistory().read(now-10,now+1,exporter=key)[0]
    assert stored == pending and stored[0]['bytes'] == 2**53+1
    # FLW-06: rows saved without timing read back as unsampled point flows.
    assert nh.PgFlowHistory().read(now-10,now+1,exporter=SOURCE[0])[0] == [dict(legacy, start=legacy['ts'], sampling=1)]
    replace(store, [])  # saved records remain after admission revoked
    restarted = nf.Collector(history=nh.FlowHistory(lambda: nh.PgFlowHistory()))
    report = manager.operations_console.traffic(restarted,now=now+1,exporter=key,query='HTTPS')
    assert report['analysis']['totals']['bytes'] == 2**53+1 and report['analysis']['totals']['records'] == 1
    assert report['raw_flows'][0]['ipfix_provenance']['device'] == 'fixture-router'
    params = {'view':'services','q':'HTTPS','exporter':key,'window':'3600'}
    rows = list(csv.DictReader(io.StringIO(web_traffic.ranking_csv(report,params,now+1))))
    assert rows[0]['bytes'] == str(2**53+1) and rows[0]['exporter_filter']==key
    assert 'no cross-observation deduplication' in rows[0]['role_basis']
    html = web_ipfix.raw_provenance(report['raw_flows'][0]); assert 'IPFIX v10' in html and 'synthetic-review-01' not in html
    # The existing rollup remains untouched: scope is encoded by the stable
    # exporter key, details (including provenance) expire at the old boundary.
    assert backend.prune(now=now+8*86400)==2
    daily=backend.daily(key)
    assert len(daily)==1 and daily[0]['identity']['exporter']==key
    assert daily[0]['metrics']['bytes']['sum']==2**53+1
    assert backend.daily(SOURCE[0])[0]['metrics']['bytes']['sum']==100
    monkeypatch.setattr(nh,'backend_for',lambda m:backend)
    assert key in web_history.traffic_daily(SimpleNamespace(manager=manager),key)


def test_history_pending_retry_and_provenance_does_not_become_missing(manager, backend, monkeypatch):
    worker=nh.FlowHistory(lambda:backend); _,_,_,col,key=configured(manager,worker)
    assert ingest(col,template(FIELDS),set_(256,raw()))
    original = backend.write; calls=[]
    def uncertain(rows):
        original(rows); calls.append(1)
        if len(calls)==1:
            raise OSError('private')
    monkeypatch.setattr(backend,'write',uncertain)
    assert not worker.flush_once() and worker.status()['pending']==1
    assert worker.flush_once() and worker.status()['pending']==0
    got=backend.read(time.time()-60,time.time(),exporter=key)[0]
    assert len(got)==1 and got[0]['ipfix_provenance']['version']==10
    bad=dict(got[0]);bad.pop('ipfix_provenance')
    worker.submit([bad]);assert worker.status()['dropped']==1
    with pytest.raises(ValueError):
        backend.write([bad])


def test_ipfix_uint64_bound_to_db_without_float_conversion(manager):
    _,_,_,col,key=configured(manager)
    assert ingest(col,template(FIELDS),set_(256,raw(byte_count=2**64-1,packet_count=2**64-1)))
    row=dict(col.flows_for(key)[0],record_id='fixture')
    from contextlib import nullcontext
    class Capture:
        calls=[]
        def execute(self,sql,args=()):
            self.calls.append((sql,args));return SimpleNamespace(description=[(k,) for k in nh.COLUMNS])
        def executemany(self,sql,rows):
            self.calls.append((sql,rows))
        def cursor(self):
            return nullcontext(self)
    c=Capture();nh.PgFlowHistory._insert(c,[row])
    vals=c.calls[-1][1][0]
    assert vals[-3:-1]==(2**64-1,2**64-1) and all(type(x) is int for x in vals[-3:-1])
    assert json.loads(vals[-1])['profile_id']==row['ipfix_provenance']['profile_id']


def test_existing_admin_http_policy_and_device_link_with_csrf(console, monkeypatch):
    m=console.m;_device(m,'fixture-router',SOURCE[0],netflow=True);m.settings['netflow_enabled']=True
    monkeypatch.setattr(Console,'netflow',None,raising=False)
    token=console.session(); store=rt.store_for(m)
    status,_,body=console.request('GET','/settings?section=netflow',token=token)
    assert status==200 and 'IPFIX source policy' in body and not store.path.exists()
    form=dict(section='ipfix',ipfix_revision='',ipfix_profiles=json.dumps([draft()]),csrf='ux-csrf')
    viewer=console.session('viewer')
    code,_,_=console.request('POST','/settings-save',form,token=viewer)
    assert code in (200,403) and not store.path.exists()
    code,_,_=console.request('POST','/settings-save',dict(form,csrf='wrong'),token=token)
    assert code==403 and not store.path.exists()
    code,_,body=console.request('POST','/settings-save',form,token=token)
    assert code==200 and 'IPFIX policy saved.' in body
    policy=store.read(); key=rt.source_key(policy['profiles'][0])
    assert key in body and 'restart' in body
    code,_,body=console.request('POST','/settings-save',form,token=token)
    assert code==400 and 'changed' in body and store.read()==policy
    assert key in web_ipfix.device_links(m,m.inv.get('fixture-router'))
    # A legacy settings save does not overwrite this separate, scoped authority.
    config.save_settings(m.paths,m.settings)
    assert store.read()==policy
    gate=rt.Admission(store);col=nf.Collector(ipfix=gate);monkeypatch.setattr(Console,'netflow',col)
    assert ingest(col,template(FIELDS),set_(256,raw()))
    code,_,body=console.request('GET','/traffic?view=raw&q=HTTPS&exporter='+key,token=viewer)
    assert code==200 and 'IPFIX v10' in body and 'synthetic-review-01' not in body
    code,_,body=console.request('POST','/settings-save',dict(form,ipfix_revision=policy['revision'],ipfix_profiles='[]'),token=token)
    assert code==200 and not ingest(col,set_(256,raw()),seq=1,clock=2)
    assert not gate.status()['enabled']


def test_isolated_loopback_udp_to_saved_history(manager, backend):
    import socket
    _device(manager, 'loopback-fixture', '127.0.0.1', netflow=True)
    worker = nh.FlowHistory(lambda: backend, batch_size=1)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sender:
        sender.bind(('127.0.0.1', 0))
        store = rt.store_for(manager)
        policy = replace(store, [draft(device='loopback-fixture', source_port=sender.getsockname()[1])])
        key = rt.source_key(policy['profiles'][0])
        col = nf.Collector(bind='127.0.0.1', port=0, history=worker, ipfix=rt.Admission(store))
        col.start()
        try:
            packet = message(template(FIELDS), set_(256,raw()),domain=4,sequence=0,time=int(time.time()))
            sender.sendto(packet, ('127.0.0.1', col._sock.getsockname()[1]))
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline and worker.status()['written'] < 1:
                time.sleep(.02)
            assert worker.status()['written'] == 1
            saved = worker.read_window(time.time()-60,time.time(),exporter=key)['flows']
            assert len(saved)==1 and saved[0]['bytes']==1500
            assert saved[0]['ipfix_provenance']['device']=='loopback-fixture'
            assert len(col.flows_for(key))==1
        finally:
            col.stop()
    assert not worker._thread.is_alive()


# Corrective contracts: local publication, current inventory and exact storage.
def test_confirmed_publication_and_restart(manager):
    store, policy, gate, _, _ = configured(manager)
    assert store.authorized_snapshot() == policy
    assert rt.Admission(store).status()['enabled']
    assert gate.status()['enabled']


def test_policy_without_publication_confirmation_requires_review(manager, monkeypatch):
    store = rt.store_for(manager)
    audit = manager.db.audit
    def audit_only_intent(actor, action, target, detail):
        if action == rt._CONFIRM:
            raise OSError('synthetic audit unavailable')
        return audit(actor, action, target, detail)
    monkeypatch.setattr(manager.db, 'audit', audit_only_intent)
    with pytest.raises(OSError):
        replace(store, [draft()])
    assert not rt.Admission(store).status()['enabled']
    monkeypatch.setattr(manager.db, 'audit', audit)
    saved = replace(store, [draft()])
    assert store.authorized_snapshot() == saved
    assert rt.Admission(store).status()['enabled']


def test_current_inventory_status_is_conservative(manager):
    store, _, gate, _, _ = configured(manager)
    manager.inv.upsert(name='fixture-router', notes='normal inventory revision')
    state = gate.status()
    assert not state['enabled'] and state['active_profiles'] == 0
    assert state['restart_required'] and state['binding_changed'] == 1
    assert gate.status()['binding_changed'] == 1
    assert not rt.Admission(store).status()['enabled']


def test_exact_history_counter_contract(manager, backend):
    from decimal import Decimal
    _, _, _, col, key = configured(manager)
    assert ingest(col, template(FIELDS), set_(256, raw(byte_count=1234)))
    row = dict(col.flows_for(key)[0], record_id='exact-fixture')
    assert nh._ipfix_integer(Decimal('18446744073709551615'), 2**64-1) == 2**64-1
    backend.write([dict(row, bytes=Decimal('1234'))])
    rows, _ = backend.read(time.time()-60, time.time(), exporter=key)
    assert len(rows) == 1 and type(rows[0]['bytes']) is int and rows[0]['bytes'] == 1234
    worker = nh.FlowHistory(lambda: backend)
    for value in (1.0, Decimal('1.5'), '1234', True):
        worker.submit([dict(row, bytes=value)])
    assert worker.status()['dropped'] == 4 and worker.status()['pending'] == 0


def test_local_publication_and_policy_replace_are_serialized(manager):
    import threading
    store, _, gate, col, key = configured(manager)
    entered, release, replaced = threading.Event(), threading.Event(), threading.Event()
    outcomes = []
    original = col._publish
    def publish(exporter, rows):
        entered.set()
        assert release.wait(5)
        original(exporter, rows)
    col._publish = publish
    receive = threading.Thread(target=lambda: outcomes.append(ingest(col, template(FIELDS), set_(256, raw()))))
    def revoke():
        replace(store, [])
        replaced.set()
    change = threading.Thread(target=revoke)
    receive.start()
    try:
        assert entered.wait(5)
        change.start()
        assert not replaced.wait(.05)
    finally:
        release.set()
        receive.join(5)
        if change.ident is not None:
            change.join(5)
    assert not receive.is_alive() and not change.is_alive()
    assert outcomes == [True] and replaced.is_set()
    assert len(col.flows_for(key)) == 1 and not gate.status()['enabled']
