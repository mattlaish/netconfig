"""Bounded central reliability source repairs, not native qualification."""
import json
import os
import signal
import subprocess
import sys
import time
from dataclasses import replace
from types import SimpleNamespace

import pytest

from netconfig import monitor_persistence as p, snmp_recovery as recovery, monitor_schedule as sched
from netconfig.monitor_diagnostics import public_sensor_diagnostic, public_sensor_event, public_alerts, REASONS
from test_monitor_resilience import m, count
from test_monitor_resilience_bound_recovery import FLAGS, snapshots, stage
from test_web_ux import _device


@pytest.mark.parametrize('change',['profile','mib','network_setting'])
def test_staged_loaded_definitions_change_refuses_replay(m,monkeypatch,change):
    _device(m,'sw','192.0.2.1',snmp_version='v2c')
    dev=m.inv.get('sw'); assert stage(m,dev)
    if change=='profile':
        profile=m.vendor_profiles.list()[0]
        m.vendor_profiles.profiles[profile.id]=replace(profile,product=profile.product+' revised')
    elif change=='mib':
        m.mibindex.oid_to_name['1.3.6.1.4.1.999999.1']='fixture-revised'
    else:
        m.settings['network_intelligence_max_age_seconds']=313
    from netconfig import snmp
    monkeypatch.setattr(snmp,'poll_system',lambda *a,**k:pytest.fail('invalid replay must not collect'))
    result=m.snmp_poll('sw',interfaces=False)
    assert not result['ok'] and result['reason_code']=='DEFERRED_AUTHORITY'
    assert count(m,'monitor_snmp_staged')==0 and not m.inv.get_facts('sw')


@pytest.mark.parametrize('stage_allowed',[True,False])
def test_definition_change_during_collection_never_mints_new_authority(m,monkeypatch,stage_allowed):
    _device(m,'sw','192.0.2.1',snmp_version='v2c');dev=m.inv.get('sw')
    expected=recovery._request(m,dev,FLAGS); captured=snapshots(m,dev)
    monkeypatch.setattr(p,'history_space_available',lambda conn:stage_allowed)
    m.settings['snmp_timeout']=11
    from netconfig.stop_checks import SNMP_BUNDLE_KEY
    assert sched.claim_check(m,'sw',SNMP_BUNDLE_KEY)
    try:
        with pytest.raises(recovery.StageInvalid):
            recovery.stage(m,dev,captured,FLAGS,False,expected_request=expected)
    finally:
        sched.release_check(m,'sw',SNMP_BUNDLE_KEY)
    assert not count(m,'monitor_snmp_staged') and not m.inv.get_facts('sw')


def test_sqlite_page_capacity_diagnostic_matches_real_limit(m):
    conn=m.db.conn
    original=conn.execute('PRAGMA max_page_count').fetchone()[0]
    pages=conn.execute('PRAGMA page_count').fetchone()[0]
    conn.execute(f'PRAGMA max_page_count={pages}')
    try:
        cap=p.sqlite_history_capacity(conn)
        assert cap['quality']=='valid' and not cap['history_allowed']
        assert cap['allocated_bytes']==cap['page_limit_bytes']
        assert cap['page_headroom_bytes']==cap['reusable_bytes']
        assert not p.history_space_available(conn)
        snap=m.supportability.snapshot()
        assert snap['disk']['sqlite_history_capacity']==cap
        assert 'SQLite history page reserve unavailable' in snap['issues']
        assert snap['disk']['history_filesystem_free_bytes'] is not None
        assert conn.execute('PRAGMA max_page_count').fetchone()[0]==pages
    finally:
        conn.execute(f'PRAGMA max_page_count={original}')


@pytest.mark.skipif(not sys.platform.startswith('linux'),reason='local Linux process custody')
def test_worker_past_absolute_deadline_never_collects(tmp_path):
    # Start a real independent session; after an already elapsed deadline it
    # must terminate before reading or dispatching the synthetic job.
    marker=tmp_path/'executed'
    env=dict(os.environ,NETCONFIG_LOCAL_WORKER_DEADLINE=str(time.monotonic()-1))
    code='''import sys,pathlib
from netconfig import monitor_worker as w
w.collect=lambda job,**kwargs:pathlib.Path(sys.argv[1]).write_text('executed')
w.main()
'''
    proc=subprocess.run([sys.executable,'-B','-c',code,str(marker)],input=b'{}',env=env,
                        start_new_session=True,capture_output=True,timeout=5)
    assert proc.returncode==-signal.SIGKILL and not marker.exists()


def test_safe_legacy_service_unknown_sensor_event_and_cli(m,capsys):
    from netconfig.cli import cmd_events,cmd_alerts
    from netconfig.apitokens import ApiTokens
    from test_sensor_api import _start_api,_api
    _device(m,'app','192.0.2.1',device_type='system',monitor_ports='tcp/25')
    m.sensors.upsert('service.port_state',device='app',resource='tcp/25',status='UNKNOWN',
                    source='monitor_results',message='fixture-unclassified-private',status_normalized=True)
    row=m.sensors.list(device='app')[0]
    assert row['message']=='fixture-unclassified-private'
    safe=public_sensor_diagnostic(row)
    assert safe['id']==row['id'] and safe['status']=='UNKNOWN' and safe['message']==REASONS['COLLECTION_UNKNOWN']
    assert public_sensor_diagnostic(dict(row,message='unknown for target: NETWORK_TIMEOUT'))['message'].startswith('NETWORK_TIMEOUT: ')
    event=m.events.record(source_type='sensor_transition',source='monitor_results',device='app',
                         resource='tcp/25',event_type='service.port_state.evidence_unavailable',severity='CRITICAL',status='UNKNOWN',
                         message='fixture-unclassified-private',metadata={'sensor_type':'service.port_state','new_status':'UNKNOWN','reason':'fixture-unclassified-private'})
    original=m.events.get(event['id'])
    assert 'fixture-unclassified-private' in str(original)
    assert 'fixture-unclassified-private' not in str(public_sensor_event(original))
    alert=m.db.operational_alert_for_event(event['id']);assert alert
    m.alert_lifecycle.acknowledge(alert['id'],'operator','operator-authored-note')
    for func,args in ((cmd_events,SimpleNamespace(limit=100,device=None,unsuppressed_only=False,json=True)),
                      (cmd_alerts,SimpleNamespace(action='list',state=None,device=None,limit=100,json=True))):
        func(m,args); exported=capsys.readouterr().out
        assert 'fixture-unclassified-private' not in exported
        assert str(event['id']) in exported
    assert m.events.get(event['id'])['message']==original['message']
    token=ApiTokens(m.db.conn).create('fixture-reader',{'inventory:read','events:read','alerts:read'},created_by='test',role='viewer')[1]
    server,thread=_start_api(m)
    try:
        for path in ('/api/v1/sensors','/api/v1/events','/api/v1/alerts'):
            status,data=_api(server,token,path)
            assert status==200 and 'fixture-unclassified-private' not in str(data)
    finally:
        server.shutdown();server.server_close();thread.join(timeout=5)


def test_orphaned_alert_safe_copy_preserves_operator_note(m):
    row={'id':17,'event_id':999999,'last_event_id':999999,'message':'fixture-unclassified-private',
         'state':'ACKNOWLEDGED','acknowledge_note':'operator note','resolved_by':'operator','resolution_note':'operator resolution'}
    safe=public_alerts(m,[row])[0]
    assert 'source is unavailable' in safe['message'] and safe['acknowledge_note']==row['acknowledge_note']
    assert safe['resolution_note']==row['resolution_note'] and safe['state']==row['state']
    assert row['message']=='fixture-unclassified-private'


def test_manual_tcp_http_actual_loopback_worker(m,monkeypatch):
    import threading
    from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
    from netconfig import monitor
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200);self.end_headers();self.wfile.write(b'fixture')
        def log_message(self,*args):
            pass
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    port=server.server_address[1];target=f'http://127.0.0.1:{port}/health'
    monkeypatch.setenv('NO_PROXY','127.0.0.1');monkeypatch.setenv('no_proxy','127.0.0.1')
    try:
        _device(m,'app','127.0.0.1',device_type='system,application',monitor_ports=f'tcp/{port}',monitor_urls=target+' 200')
        rows=monitor.run_device_checks(m,m.inv.get('app'))
        assert [(r['kind'],r['status'],r['sample_disposition']) for r in rows]==[('port','open','saved'),('http','200','saved')]
        assert len(m.db.latest_monitor_results('app',[('port',f'tcp/{port}'),('http',target)]))==2
        assert not getattr(m,'_monitor_file_claims',{})
    finally:
        server.shutdown();server.server_close();thread.join(timeout=5)


def test_manual_service_worker_timeout_and_identity_rejected(m,monkeypatch):
    from netconfig import monitor
    _device(m,'app','192.0.2.1',device_type='system',monitor_ports='tcp/25,tcp/26')
    stopped=[]
    class Process:
        def __init__(self,job):
            assert job['_local_claim_fds'] and job['hard_deadline']
            self.job=job;self.expired=job['target']=='tcp/25'
        def done(self):
            return True
        def result(self):
            return [{'kind':'port','target':'tcp/999','status':'closed','value':1}]
        def stop(self):
            stopped.append(self.job['target'])
    monkeypatch.setattr(sched,'CheckProcess',Process)
    rows=monitor.run_device_checks(m,m.inv.get('app'))
    assert [r['status'] for r in rows]==['unknown','unknown']
    assert rows[0]['reason_code']=='NETWORK_TIMEOUT' and rows[1]['reason_code']=='RESPONSE_INVALID'
    assert stopped==['tcp/25','tcp/26']
    assert not m.db.latest_monitor_results('app',[('port','tcp/999')])
    assert not m.alert_lifecycle.list()


def test_new_central_socket_error_not_confirmed_down(m):
    from netconfig import monitor,service_channels
    _device(m,'app','192.0.2.1',device_type='system',monitor_ports='tcp/25');dev=m.inv.get('app')
    row={'kind':'port','target':'tcp/25','status':'error','value':None,'detail':'fixture-unclassified-private'}
    monitor.persist_results(m,dev,[row])
    saved=m.db.latest_monitor_results('app',[('port','tcp/25')])[('port','tcp/25')]
    assert saved['status']=='unknown' and saved['reason_code']=='NETWORK_ERROR' and saved['quality']=='unknown'
    assert 'fixture-unclassified-private' not in str(saved)
    assert service_channels.current(m,'app','service.port_state','tcp/25')['state']=='unknown'
    assert not m.alert_lifecycle.list()
    monitor.persist_results(m,dev,[{'kind':'port','target':'tcp/25','status':'closed','value':None}])
    assert service_channels.current(m,'app','service.port_state','tcp/25')['state']=='down'
    assert any(a['state']=='OPEN' for a in m.alert_lifecycle.list())


@pytest.mark.parametrize('stage_allowed',[True,False])
def test_actual_poll_definition_drift_rolls_back(m,monkeypatch,stage_allowed):
    from netconfig import snmp
    _device(m,'sw','192.0.2.1',snmp_version='v2c')
    def collect(*args,**kw):
        m.settings['snmp_timeout']=19
        return {'reachable':True,'sysname':'captured-before-drift','sysobjectid':'1.3.6.1.4.1.99999'}
    monkeypatch.setattr(snmp,'poll_system',collect)
    monkeypatch.setattr(snmp,'get_oids',lambda *a,**kw:[])
    monkeypatch.setattr(snmp,'walk_table',lambda *a,**kw:{})
    monkeypatch.setattr(snmp,'walk_subtree',lambda *a,**kw:[])
    monkeypatch.setattr(p,'history_space_available',lambda conn:stage_allowed)
    result=m.snmp_poll('sw',interfaces=False)
    assert not result['ok'] and not m.inv.get_facts('sw')
    assert count(m,'monitor_snmp_staged')==0 and count(m,'monitor_skipped_receipts')==0
