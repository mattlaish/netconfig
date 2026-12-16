"""D08 saved configuration evaluation uses local archive evidence only."""
import json
from pathlib import Path

import pytest

from netconfig import compliance
from test_web_ux import console, _device


def _deny_live(console, monkeypatch):
    def denied(*args, **kwargs):
        pytest.fail("Saved-only workflow must not contact devices")
    for name in ("evaluate_fleet", "evaluate_system", "evaluate_application"):
        monkeypatch.setattr(compliance, name, denied)
    monkeypatch.setattr(console.m, "_connect", denied)


def _post(console, mode="saved-config", role="admin", standard=""):
    return console.request("POST", "/compliance-run",
                           {"csrf": "ux-csrf", "mode": mode, "standard": standard},
                           token=console.session(role))


def _latest(console):
    row = console.m.db.conn.execute(
        "SELECT report FROM compliance_runs ORDER BY id DESC LIMIT 1").fetchone()
    return json.loads(row["report"]) if row else None


def _snapshot(store):
    return {str(p.relative_to(store.root)): p.read_bytes()
            for p in Path(store.root).rglob("*") if p.is_file()}


def test_saved_only_http_publishes_digest_without_raw_evidence(console, monkeypatch):
    _deny_live(console, monkeypatch)
    m = console.m
    _device(m, "fixture", "192.0.2.1")
    meta = m.store.save("fixture", "logging host synthetic-private-label\nip ssh version 2\n")
    before = _snapshot(m.store)
    status, _, _ = _post(console, standard="ISO 27001")
    assert status == 303
    report = _latest(console)
    assert report["mode"] == "saved-config"
    row = report["devices"][0]
    assert row["saved_config"] == {"sha256": meta["hash"], "version": meta["version"]}
    assert any(r["id"] == "ISO-A12.4-LOGGING" and r["status"] == "pass" for r in row["results"])
    assert "synthetic-private-label" not in json.dumps(report)
    assert _snapshot(m.store) == before
    audit = m.db.conn.execute("SELECT action FROM audit WHERE action='compliance_saved_config_run'").fetchall()
    assert len(audit) == 1
    status, _, page = console.request("GET", "/compliance?device=fixture",
                                      token=console.session("viewer"))
    assert status == 200 and "Saved configuration audit only" in page
    assert meta["hash"] in page and "synthetic-private-label" not in page


@pytest.mark.parametrize("defect", ["missing", "empty", "mismatch", "version_missing", "wrong_identity"])
def test_unverified_saved_archive_unknown(console, monkeypatch, defect):
    _deny_live(console, monkeypatch)
    m = console.m
    _device(m, "fixture", "192.0.2.1")
    if defect != "missing":
        meta = m.store.save("fixture", "" if defect == "empty" else "ip ssh version 2\n")
        directory = Path(m.store.root) / "fixture"
        if defect == "mismatch":
            (directory / "current.cfg").write_text("different\n")
        elif defect == "version_missing":
            (directory / meta["version"]).unlink()
        elif defect == "wrong_identity":
            path = directory / "meta.json"
            data = json.loads(path.read_text())
            data["device"] = "other"
            path.write_text(json.dumps(data))
    before = _snapshot(m.store)
    assert _post(console)[0] == 303
    row = _latest(console)["devices"][0]
    assert row["unknown"] == 1 and row["passed"] == 0 and row["saved_config"] is None
    assert compliance.saved_device_summary(row)["state"] == "dim"
    assert _snapshot(m.store) == before
    if defect == "missing":
        assert not (Path(m.store.root) / "fixture").exists()


def test_mixed_and_non_network_never_fully_evaluated(console, monkeypatch):
    _deny_live(console, monkeypatch)
    m = console.m
    _device(m, "mixed", "192.0.2.1", device_type="network,system")
    _device(m, "system", "192.0.2.2", device_type="system")
    m.store.save("mixed", "banner login\nip ssh version 2\nlogging host example\nntp server example\n")
    assert _post(console, standard="ISO 27001")[0] == 303
    rows = {d["device"]: d for d in _latest(console)["devices"]}
    assert rows["mixed"]["passed"] == 5 and rows["mixed"]["unknown"] == 1
    assert rows["system"]["unknown"] == 1
    assert _latest(console)["totals"]["compliant_devices"] == 0


def test_aliasing_archive_not_adopted(console, monkeypatch):
    _deny_live(console, monkeypatch)
    m = console.m
    m.store.save("a b", "ip ssh version 2\n")
    devices = [dict(name="a b", platform="generic", device_type="network"),
               dict(name="a_b", platform="generic", device_type="network")]
    report = compliance.evaluate_saved_config_fleet(m.store, devices)
    assert all(d["unknown"] == 1 and d["passed"] == 0 for d in report["devices"])


def test_viewer_and_invalid_mode_denied(console, monkeypatch):
    _deny_live(console, monkeypatch)
    assert _post(console, role="viewer")[0] == 403
    assert _post(console, mode="bad")[0] == 400
    assert _post(console, standard="bad")[0] == 400
    assert _latest(console) is None


@pytest.mark.parametrize("action", ["ABORT", "IGNORE"])
def test_audit_failure_rolls_back_report(console, monkeypatch, action):
    _deny_live(console, monkeypatch)
    db = console.m.db.conn
    db.execute("CREATE TRIGGER reject_saved_audit BEFORE INSERT ON audit "
               "WHEN NEW.action='compliance_saved_config_run' BEGIN "
               + ("SELECT RAISE(ABORT,'fixture');" if action == "ABORT" else "SELECT RAISE(IGNORE);")
               + " END")
    db.commit()
    assert _post(console)[0] == 503
    assert _latest(console) is None


def test_unsupported_platform_not_passed(console, monkeypatch):
    _deny_live(console, monkeypatch)
    m = console.m
    m.store.save("fixture", "ip ssh version 2\n")
    report = compliance.evaluate_saved_config_fleet(
        m.store, [dict(name="fixture", platform="unsupported", device_type="network")])
    assert report["devices"][0]["unknown"] == 1
    assert report["totals"]["compliant_devices"] == 0
