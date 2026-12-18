"""Central admitted Worker verdicts; Site wire shape remains unchanged."""
import ssl
import socket
import urllib.error

import pytest
from netconfig import appmon, monitor, monitor_worker, service_channels
from netconfig.monitor_diagnostics import fields
from test_monitor_resilience import m
from test_web_ux import _device

TARGET="https://app.example/health"
JOB={"kind":"http","target":TARGET,"expected":200,"timeout":1}

@pytest.mark.parametrize("error,reason,verdict",[
    (urllib.error.URLError(socket.gaierror(-2,"fixture-sensitive")), "NETWORK_ERROR","unknown"),
    (urllib.error.URLError(TimeoutError("fixture-sensitive")), "NETWORK_TIMEOUT","unknown"),
    (urllib.error.URLError(ConnectionRefusedError("fixture-sensitive")), "CONNECTION_REFUSED","down"),
    (ValueError("fixture-sensitive"), "RESPONSE_INVALID","unknown"),
])
def test_central_http_error_typed(monkeypatch,error,reason,verdict):
    def fail(*a,**k):
        raise error
    monkeypatch.setattr(appmon.urllib.request,"urlopen",fail)
    monkeypatch.setattr(appmon,"check_tls",lambda *a,**k:{"valid":False,"reason_code":"NETWORK_TIMEOUT","error":"fixture-sensitive"})
    rows=monitor_worker.collect(JOB,central_local=True)
    assert rows[0]["status"]==verdict and rows[0]["detail"]==reason and rows[0]["value"] is None
    assert rows[1]["status"]=="unknown" and rows[1]["detail"]=="NETWORK_TIMEOUT"
    assert "fixture-sensitive" not in str(rows)
    # Preserve legacy worker's verdict and wire shape.
    legacy=monitor_worker.collect(JOB)
    assert legacy[0]["status"]=="down" and legacy[1]["status"]=="invalid"
    assert set(legacy[0])==set(rows[0])

@pytest.mark.parametrize("error,verdict,reason",[
    (ssl.SSLCertVerificationError("fixture-sensitive"),"invalid","TLS_VERIFY_FAILED"),
    (TimeoutError("fixture-sensitive"),"unknown","NETWORK_TIMEOUT"),
    (ConnectionRefusedError("fixture-sensitive"),"unknown","CONNECTION_REFUSED"),
])
def test_central_tls_verified_failure_distinct(monkeypatch,error,verdict,reason):
    def fail(*a,**k):
        raise error
    monkeypatch.setattr(appmon.socket,"create_connection",fail)
    tls=appmon.check_tls("app.example")
    assert tls["reason_code"]==reason
    monkeypatch.setattr(appmon,"check_http",lambda *a,**k:{"status":503,"ok":False,"ms":4,"tls":tls})
    rows=monitor_worker.collect(JOB,central_local=True)
    assert rows[0]["status"]=="503" and rows[0]["value"]==4
    assert rows[1]["status"]==verdict and rows[1]["detail"]==reason
    assert "fixture-sensitive" not in str(rows)
    assert fields(verdict,reason)["reason_code"]==reason

def test_actual_central_persistence_preserves_unknown_and_confirmed_verdict(m,monkeypatch):
    _device(m,"app","192.0.2.1",device_type="application",monitor_urls=TARGET+" 200")
    dev=m.inv.get("app")
    monkeypatch.setattr(appmon,"check_http",lambda *a,**k:{"status":None,"ok":False,"error":"fixture-sensitive","reason_code":"NETWORK_TIMEOUT","tls":{"valid":False,"reason_code":"NETWORK_TIMEOUT"}})
    rows=monitor_worker.collect(JOB,central_local=True)
    monitor.persist_results(m,dev,rows)
    assert service_channels.current(m,"app","application.http_status",TARGET)["state"]=="unknown"
    assert service_channels.current(m,"app","application.tls_valid",TARGET)["state"]=="unknown"
    assert not m.alert_lifecycle.list()
    assert all(row["quality"]=="unknown" for row in m.db.latest_monitor_results("app",[("http",TARGET),("tls",TARGET)]).values())
    monkeypatch.setattr(appmon,"check_http",lambda *a,**k:{"status":503,"ms":2,"ok":False,"tls":{"valid":False,"reason_code":"TLS_VERIFY_FAILED","error":"fixture-sensitive"}})
    monitor.persist_results(m,dev,monitor_worker.collect(JOB,central_local=True))
    assert service_channels.current(m,"app","application.http_status",TARGET)["state"]=="down"
    assert service_channels.current(m,"app","application.tls_valid",TARGET)["state"]=="down"
    assert any(a["state"]=="OPEN" for a in m.alert_lifecycle.list())
    assert "fixture-sensitive" not in str(m.db.result_history("app"))


def test_admitted_worker_real_loopback_refusal(m,monkeypatch):
    # Keep the local port reserved but not listening, so refusal is deterministic.
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        target=f"https://127.0.0.1:{sock.getsockname()[1]}/health"
        monkeypatch.setenv("NO_PROXY","127.0.0.1")
        monkeypatch.setenv("no_proxy","127.0.0.1")
        _device(m,"loop","127.0.0.1",device_type="application",monitor_urls=target+" 200")
        rows=monitor.run_device_checks(m,m.inv.get("loop"))
        assert [(row["kind"],row["status"],row["reason_code"]) for row in rows]==[
            ("http","down","CONNECTION_REFUSED"),("tls","unknown","CONNECTION_REFUSED")]
        assert service_channels.current(m,"loop","application.http_status",target)["state"]=="down"
        assert service_channels.current(m,"loop","application.tls_valid",target)["state"]=="unknown"
        assert not getattr(m,"_monitor_file_claims",{})


@pytest.mark.parametrize("state",["OK","CRITICAL"])
def test_non_unknown_service_public_export_preserves_verdict(m,capsys,state):
    from netconfig.monitor_diagnostics import public_sensor_diagnostic,public_sensor_event,public_alerts
    from netconfig.cli import cmd_events
    from types import SimpleNamespace
    _device(m,"app","192.0.2.1",device_type="application",monitor_urls=TARGET+" 200")
    m.sensors.upsert("application.http_status",device="app",resource=TARGET,status=state,
                     source="monitor_results",message="fixture-sensitive",status_normalized=True)
    row=m.sensors.list(device="app")[0]
    safe=public_sensor_diagnostic(row)
    assert safe["id"]==row["id"] and safe["status"]==state
    assert "fixture-sensitive" not in str(safe) and row["message"]=="fixture-sensitive"
    event=m.events.record(source_type="sensor_transition",source="monitor_results",device="app",
                          resource=TARGET,event_type="application.http_status.fixture",
                          severity="CRITICAL",status=state,message="fixture-sensitive",
                          metadata={"sensor_type":"application.http_status","new_status":state,"other":"fixture-sensitive"})
    original=m.events.get(event["id"])
    view=public_sensor_event(original)
    assert view["status"]==state and view["id"]==original["id"] and "fixture-sensitive" not in str(view)
    cmd_events(m,SimpleNamespace(limit=100,device=None,unsuppressed_only=False,json=True))
    assert "fixture-sensitive" not in capsys.readouterr().out
    alert=m.db.operational_alert_for_event(event["id"])
    if alert:
        copy=dict(alert,acknowledge_note="operator-authored-note")
        safe=public_alerts(m,[copy])[0]
        assert safe["acknowledge_note"]=="operator-authored-note" and "fixture-sensitive" not in safe["message"]
    assert m.events.get(event["id"])["message"]=="fixture-sensitive"
