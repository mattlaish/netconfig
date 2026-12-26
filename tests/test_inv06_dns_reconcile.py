"""INV-06: read-only DNS reconciliation (PTR, forward confirmation, device names)."""
import time

import pytest

from netconfig import dns_reconcile as dr
from test_web_ux import _device, console  # noqa: F401

PTR = {"192.0.2.1": "core1.example.net", "192.0.2.2": "old-name.example.net", "192.0.2.3": "gone.example.net",
       "192.0.2.5": "printer.example.net", "192.0.2.6": None}
A = {"core1.example.net": {"192.0.2.1"}, "old-name.example.net": {"192.0.2.99"}, "gone.example.net": dr._NOT_FOUND,
     "edge.example.net": {"192.0.2.1"}, "missing.example.net": dr._NOT_FOUND, "printer.example.net": {"192.0.2.5"}}


@pytest.fixture
def dns(console, monkeypatch):  # noqa: F811
    monkeypatch.setattr(dr, "forward", lambda name: A.get(name, None))
    monkeypatch.setattr(dr, "reverse", lambda addr: PTR.get(addr, dr._NOT_FOUND))
    m = console.m
    _device(m, "core1", "192.0.2.1")
    _device(m, "sw2", "192.0.2.2")
    _device(m, "sw3", "192.0.2.3")
    _device(m, "sw4", "192.0.2.4")
    _device(m, "edge", "edge.example.net")
    _device(m, "lost", "missing.example.net")
    _device(m, "flaky", "192.0.2.6")
    _device(m, "other", "192.0.2.5")
    return console


def states(rows):
    return {(r["device"], r["address"]): (r["state"], r["note"]) for r in rows}


def test_states_cover_each_case(dns):
    rows = dr.check_all(dr.targets(dns.m))
    s = states(rows)
    assert s[("core1", "192.0.2.1")] == ("ok", "")
    assert s[("sw2", "192.0.2.2")] == ("ptr_mismatch", "resolves to 192.0.2.99")
    assert s[("sw3", "192.0.2.3")][0] == "ptr_name_missing" and s[("sw4", "192.0.2.4")][0] == "no_ptr"
    assert s[("edge", "192.0.2.1")] == ("ok", "")          # resolved name, then PTR confirmed
    assert s[("lost", "")][0] == "name_not_found" and s[("flaky", "192.0.2.6")] == ("unknown", "PTR lookup failed")
    assert s[("other", "192.0.2.5")] == ("ok", "PTR name differs from the device name")
    assert [r["state"] for r in rows][:2] == ["ptr_mismatch", "ptr_name_missing"]   # problems first


def test_deadline_marks_unfinished_unknown(monkeypatch):
    monkeypatch.setattr(dr, "reverse", lambda addr: time.sleep(1) or dr._NOT_FOUND)
    rows = dr.check_all([("192.0.2.9", "slow", "192.0.2.9")], deadline=0.1)
    assert rows == [{"address": "192.0.2.9", "device": "slow", "host": "192.0.2.9", "ptr": "", "state": "unknown",
                     "note": "not finished before the deadline"}]


def test_runs_saved_pruned_changes_and_observed_subnet(dns, monkeypatch):
    m = dns.m
    now = time.time()
    m.db.conn.execute("INSERT INTO ip_mac_history (device, ip, mac, first_seen, last_seen, polls) VALUES (?,?,?,?,?,?)",
                      ("core1", "192.0.2.50", "00:11:22:33:44:55", now - 60, now - 60, 1))
    m.db.conn.commit()
    first = dr.run(m, "oper", "192.0.2.0/24")
    latest = dr.runs(m)[0]
    assert latest["id"] == first and latest["scope"] == "192.0.2.0/24"
    observed, = [r for r in latest["results"] if not r["device"]]
    assert observed["address"] == "192.0.2.50" and observed["state"] == "no_ptr"
    assert latest["summary"]["ok"] == 3
    PTR["192.0.2.4"] = "sw4.example.net"
    A["sw4.example.net"] = {"192.0.2.4"}
    try:
        dr.run(m, "oper")
        newer, older = dr.runs(m)[:2]
        assert dr.changes(newer, older) == [{"device": "sw4", "address": "192.0.2.4", "was": "no_ptr", "now": "ok",
                                             "ptr_was": "", "ptr_now": "sw4.example.net"}]
    finally:
        del PTR["192.0.2.4"], A["sw4.example.net"]
    for _ in range(dr.KEEP + 3):
        dr.run(m, "oper")
    assert len(dr.runs(m, limit=100)) == dr.KEEP
    with pytest.raises(ValueError, match="subnet"):
        dr.run(m, "oper", "not-a-subnet")
    monkeypatch.setattr(dr, "MAX_ADDRESSES", 3)
    with pytest.raises(ValueError, match="At most 3"):
        dr.run(m, "oper")
    audit = m.db.conn.execute("SELECT COUNT(*) AS n FROM audit WHERE action='dns_reconcile_run'").fetchone()["n"]
    assert audit == dr.KEEP + 5


def test_page_csv_and_permissions(dns):
    viewer, oper = dns.session("viewer"), dns.session("operator")
    code, _, body = dns.request("GET", "/dns-check", token=viewer)
    assert code == 200 and "No DNS check has been run" in body and "Run DNS check" not in body
    assert dns.request("POST", "/dns-check", {"csrf": "ux-csrf"}, token=viewer)[0] == 403
    code, _, body = dns.request("POST", "/dns-check", {"csrf": "ux-csrf", "cidr": ""}, token=oper)
    assert code == 200 and "DNS check finished" in body and "PTR name points elsewhere" in body and "old-name.example.net" in body
    code, _, body = dns.request("GET", "/dns-check?format=csv", token=viewer)
    assert code == 200 and body.startswith("device,host,address,ptr,state,note") and "ptr_mismatch" in body


def test_real_resolver_functions_on_localhost():
    found = dr.forward("localhost")
    assert found is None or found == dr._NOT_FOUND or found & {"127.0.0.1", "::1"}
    assert dr.forward("no-such-host.invalid") in (dr._NOT_FOUND, None)
    assert dr.reverse("127.0.0.1") in (dr._NOT_FOUND, None) or isinstance(dr.reverse("127.0.0.1"), str)
