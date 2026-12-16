"""Existing local TLS verification diagnostics; no network or new probe authority."""
import ssl
from unittest.mock import Mock

import pytest
from netconfig import appmon, monitor, monitor_worker, service_channels
from netconfig.monitor_diagnostics import fields, tls_verification_reason
from test_monitor_resilience import m
from test_web_ux import _device

TARGET = "https://app.example/health"
JOB = {"kind": "http", "target": TARGET, "expected": 200, "timeout": 1}


def verification_error(code):
    exc = ssl.SSLCertVerificationError("synthetic private diagnostic")
    if code is not None:
        exc.verify_code = code
    return exc


@pytest.mark.parametrize("code, expected", [
    (2, "TLS_TRUST_PATH_FAILED"), (9, "TLS_CERT_NOT_YET_VALID"),
    (10, "TLS_CERT_EXPIRED"), (18, "TLS_TRUST_PATH_FAILED"),
    (19, "TLS_TRUST_PATH_FAILED"), (20, "TLS_TRUST_PATH_FAILED"),
    (21, "TLS_TRUST_PATH_FAILED"), (23, "TLS_CERT_REVOKED"),
    (62, "TLS_NAME_MISMATCH"), (64, "TLS_NAME_MISMATCH"),
    (999, "TLS_VERIFY_FAILED"), (None, "TLS_VERIFY_FAILED"),
    (True, "TLS_VERIFY_FAILED"), ("10", "TLS_VERIFY_FAILED"),
])
def test_existing_verification_result_is_classified_without_extra_probes(monkeypatch, code, expected):
    exc = verification_error(code)
    connect = Mock(side_effect=exc)
    monkeypatch.setattr(appmon.socket, "create_connection", connect)
    tls = appmon.check_tls("app.example")
    # Existing detail, legacy protocol and verified handshakes only.
    assert connect.call_count <= 4
    assert tls["valid"] is False and tls["reason_code"] == expected
    monkeypatch.setattr(appmon, "check_http", lambda *a, **k: {"status": 200, "ms": 4, "ok": True, "tls": tls})
    rows = monitor_worker.collect(JOB, central_local=True)
    assert rows[1] == {"kind": "tls", "target": TARGET, "status": "invalid", "value": None, "detail": expected}
    assert fields("invalid", expected)["reason_code"] == expected
    assert "synthetic private" not in str(rows)
    legacy = monitor_worker.collect(JOB)
    assert legacy[1]["status"] == "invalid" and set(legacy[1]) == set(rows[1])
    assert legacy[1]["detail"] == monitor.endpoint_detail({"tls": tls}, tls=True)


def test_unverified_text_cannot_establish_a_verification_reason():
    with pytest.raises(TypeError):
        tls_verification_reason(TimeoutError("certificate expired"))
    assert tls_verification_reason(ssl.SSLCertVerificationError("certificate expired")) == "TLS_VERIFY_FAILED"
    assert fields("valid", "TLS_CERT_REVOKED")["reason_code"] == ""


def test_saved_verification_reason_and_existing_alert_lifecycle(m, monkeypatch):
    _device(m, "app", "192.0.2.1", device_type="application", monitor_urls=TARGET + " 200")
    dev = m.inv.get("app")
    tls = {"valid": False, "reason_code": "TLS_NAME_MISMATCH", "error": "synthetic private diagnostic"}
    monkeypatch.setattr(appmon, "check_http", lambda *a, **k: {"status": 200, "ms": 4, "ok": True, "tls": tls})
    monitor.persist_results(m, dev, monitor_worker.collect(JOB, central_local=True))
    raw = m.db.latest_monitor_results("app", [("tls", TARGET)])["tls", TARGET]
    assert raw["status"] == "invalid" and raw["reason_code"] == "TLS_NAME_MISMATCH"
    assert raw["value"] is None and raw["quality"] == "valid"
    assert service_channels.current(m, "app", "application.tls_valid", TARGET)["state"] == "down"
    assert any(a["state"] == "OPEN" for a in m.alert_lifecycle.list())
    assert "synthetic private" not in str(m.db.result_history("app"))
    tls.update(valid=True, expires_days=42, reason_code="", error="")
    monitor.persist_results(m, dev, monitor_worker.collect(JOB, central_local=True))
    assert service_channels.current(m, "app", "application.tls_valid", TARGET)["state"] == "up"
    assert not any(a["state"] == "OPEN" for a in m.alert_lifecycle.list())
    assert "TLS_NAME_MISMATCH" in str(m.db.result_history("app"))
