"""CFG-04: compliance exceptions with reason, approver, expiry, report snapshot and impact."""
import json
import time

import pytest

from netconfig import compliance, compliance_exceptions as cx
from test_web_ux import _device, console  # noqa: F401

CONFIG = "hostname sw\nno ip http server\n"
GOOD = "hostname sw\nno ip http server\nlogging host 192.0.2.250\n"


def run(c, mode="", role="operator"):
    code, _, _ = c.request("POST", "/compliance-run", {"csrf": "ux-csrf", "mode": mode}, token=c.session(role))
    assert code == 303
    return cx.latest_report(c.m)


def row(report, device, rule):
    dev = next(d for d in report["devices"] if d["device"] == device)
    return dev, next(r for r in dev["results"] if r["id"] == rule)


@pytest.fixture
def audited(console):  # noqa: F811
    m = console.m
    for name, ip in (("sw1", "192.0.2.11"), ("sw2", "192.0.2.12")):
        _device(m, name, ip)
        m.store.save(name, CONFIG)
    report = run(console)
    failing = sorted({r["id"] for d in report["devices"] for r in d["results"] if r["status"] == "fail"})
    assert failing, "fixture must produce failing controls"
    return console, failing


def test_add_validation_and_permissions(audited):
    c, failing = audited
    m = c.m
    rule = failing[0]
    passing = next(r["id"] for d in cx.latest_report(m)["devices"] for r in d["results"] if r["status"] == "pass")
    with pytest.raises(ValueError, match="did not report"):
        cx.add(m, "appr", rule_id=passing, device="sw1", reason="x", days=30)
    with pytest.raises(ValueError, match="did not evaluate"):
        cx.add(m, "appr", rule_id="NO-SUCH-RULE", device="", reason="x", days=30)
    for bad, match in ((dict(days=0), "1-365"), (dict(days=366), "1-365"), (dict(reason=" "), "Reason")):
        with pytest.raises(ValueError, match=match):
            cx.add(m, "appr", **dict(dict(rule_id=rule, device="sw1", reason="lab", days=30), **bad))
    cx.add(m, "appr", rule_id=rule, device="sw1", reason="lab switch", days=30, compensating="ACL", ticket="CHG-1")
    with pytest.raises(ValueError, match="already covers"):
        cx.add(m, "appr", rule_id=rule, device="sw1", reason="again", days=30)
    form = {"csrf": "ux-csrf", "action": "add", "target": f"sw2|{rule}", "scope": "device", "reason": "r", "days": "10"}
    assert c.request("POST", "/compliance-exception", form, token=c.session("operator"))[0] == 403
    code, _, body = c.request("POST", "/compliance-exception", form, token=c.session("approver"))
    assert code == 200 and "accepted; it applies from the next audit" in body
    assert [(e["device"], e["approved_by"]) for e in cx.active(m)] == [("sw1", "appr"), ("sw2", "tester")]


def test_run_marks_excepted_results_and_recounts(audited):
    c, failing = audited
    m = c.m
    rule = failing[0]
    before, _ = row(cx.latest_report(m), "sw1", rule)
    fails_before = before["failed"]
    exc_id = cx.add(m, "appr", rule_id=rule, device="sw1", reason="lab switch", days=30, ticket="CHG-1")
    report = run(c)
    dev, r = row(report, "sw1", rule)
    assert r["status"] == "fail" and r["scored"] is False and r["excepted_status"] == "fail"
    assert r["exception"]["id"] == exc_id and r["exception"]["ticket"] == "CHG-1"
    assert dev["failed"] == fails_before - 1 and report["exceptions_applied"] == 1
    assert not compliance.saved_device_summary(dev)["inconsistent"]
    assert row(report, "sw2", rule)[1].get("exception") is None
    assert report["totals"]["fail"] == sum(d["failed"] for d in report["devices"])
    assert cx.coverage(report) == {exc_id: 1}
    viewer = c.session("viewer")
    code, _, body = c.request("GET", "/compliance?device=sw1", token=viewer)
    assert code == 200 and "excepted (fail)" in body and "accepted exception #" in body and "lab switch" in body
    code, _, body = c.request("GET", "/compliance", token=viewer)
    assert "Exceptions (accepted risk)" in body and "Accept exception" not in body
    # The saved-configuration audit applies exceptions the same way.
    report = run(c, mode="saved-config")
    assert row(report, "sw1", rule)[1]["exception"]["id"] == exc_id
    # Revoked or expired exceptions stop applying at the next run.
    cx.revoke(m, "appr", exc_id)
    report = run(c)
    assert row(report, "sw1", rule)[1].get("exception") is None and row(report, "sw1", rule)[0]["failed"] == fails_before
    all_id = cx.add(m, "appr", rule_id=rule, device="", reason="fleet-wide", days=1)
    fresh = cx.apply(m, compliance.evaluate_fleet(m.store, m.inv.all()))
    assert {d["device"] for d in fresh["devices"] for r in d["results"] if r.get("exception", {}).get("id") == all_id} == {"sw1", "sw2"}
    later = cx.apply(m, compliance.evaluate_fleet(m.store, m.inv.all()), now=time.time() + 2 * 86400)
    assert later["exceptions_applied"] == 0


def test_unneeded_exception_rename_and_delete(audited):
    c, failing = audited
    m = c.m
    logging_rule = next((r for r in failing if "LOG" in r), None)
    if logging_rule is None:
        pytest.skip("no logging rule failing in this rule pack")
    exc_id = cx.add(m, "appr", rule_id=logging_rule, device="sw1", reason="awaiting syslog", days=30)
    m.store.save("sw1", GOOD)
    report = run(c)
    _, r = row(report, "sw1", logging_rule)
    assert r["status"] == "pass" and r["exception_unneeded"]["id"] == exc_id and r.get("scored", True)
    code, _, body = c.request("GET", "/compliance?device=sw1", token=c.session("viewer"))
    assert "is no longer needed" in body
    m.inv.rename("sw1", "sw1-new")
    assert cx.active(m)[0]["device"] == "sw1-new"
    m.inv.delete("sw1-new")
    assert cx.active(m) == [] and cx.listing(m)[0]["revoked_by"] == "device deleted"
    actions = [x["action"] for x in m.db.conn.execute("SELECT action FROM audit WHERE action LIKE 'compliance_exception_%'")]
    assert actions == ["compliance_exception_add"]
    assert json.loads(json.dumps(report))["exceptions_applied"] == 0
