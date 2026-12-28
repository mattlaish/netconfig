"""DSC-01: administrator-approved discovery ranges with host, rate and parallelism limits."""
import re
import threading
import time

import pytest

from netconfig import discovery_ranges as ranges, icmp, manual_discovery as discovery
from test_web_ux import _device, console  # noqa: F401


def approve(m, **kw):
    args = dict(name="lab", cidr="198.51.100.0/27", excludes=["198.51.100.8/30"], max_hosts=24, rate=20,
                parallelism=4, days=30, reason="lab onboarding")
    args.update(kw)
    return ranges.approve(m, "admin", **args)


@pytest.fixture
def disc(console, monkeypatch):  # noqa: F811
    m = console.m
    m.settings.update(optional_discovery_enrollment=True, optional_icmp_checks=True)
    seen, lock, flight = [], threading.Lock(), {"now": 0, "max": 0}

    def check(host, **kw):
        with lock:
            seen.append(host)
            flight["now"] += 1
            flight["max"] = max(flight["max"], flight["now"])
        time.sleep(0.2)
        with lock:
            flight["now"] -= 1
        text = "1 packets transmitted, 1 received\nrtt min/avg/max/mdev = 1/1/1/0 ms"
        if host.endswith(".3"):
            text = "1 packets transmitted, 0 received, 100% packet loss"
        return icmp.parse_output(text, 0 if not host.endswith(".3") else 1, 1)
    monkeypatch.setattr(icmp, "check", check)
    return console, seen, flight


def test_approval_limits_overlap_and_audit(disc):
    client, _, _ = disc
    m = client.m
    for bad, match in ((dict(cidr="10.0.0.0/19"), "4096"), (dict(cidr="10.0.0.1/24"), "canonical"),
                       (dict(cidr="224.0.0.0/24"), "unicast"), (dict(excludes=["10.9.9.9"]), "outside"),
                       (dict(max_hosts=257), "Hosts per run"), (dict(rate=0), "starts per second"),
                       (dict(parallelism=9), "in flight"), (dict(days=400), "days"), (dict(reason=" "), "Reason")):
        with pytest.raises(ValueError, match=match):
            approve(m, **bad)
    rid = approve(m)
    with pytest.raises(ValueError, match="overlaps"):
        approve(m, name="dup", cidr="198.51.100.16/28", excludes=[])
    active, = ranges.active(m)
    assert active["id"] == rid and active["excludes"] == ["198.51.100.8/30"]
    assert ranges.revoke(m, "admin", rid) == "lab" and ranges.active(m) == []
    with pytest.raises(ValueError, match="not active"):
        ranges.revoke(m, "admin", rid)
    approve(m, name="again", excludes=[])          # a revoked range no longer blocks the prefix
    assert ranges.active(m, now=time.time() + 31 * 86400) == []
    actions = [r["action"] for r in m.db.conn.execute(
        "SELECT action FROM audit WHERE action LIKE 'discovery_range_%' ORDER BY id")]
    assert actions == ["discovery_range_approve", "discovery_range_revoke", "discovery_range_approve"]


def test_plan_uses_range_limits_and_global_exclusions(disc):
    client, _, _ = disc
    m = client.m
    with pytest.raises(ValueError, match="32 addresses"):
        discovery.plan_for(m, ["198.51.100.0/26"], [])
    approve(m)
    assert ranges.run_seconds(256, 1, 1) == 527
    p = discovery.plan_for(m, ["198.51.100.0/27"], ["198.51.100.20", "198.51.100.21"])
    assert len(p["hosts"]) == 30 - 4 - 2
    with pytest.raises(ValueError, match="limit of range lab"):
        discovery.plan_for(m, ["198.51.100.0/27"], [])
    p = discovery.plan_for(m, ["198.51.100.0/28"], [])
    assert "198.51.100.9" not in p["hosts"] and p["range"]["name"] == "lab" and p["parallelism"] == 4
    assert p["min_start_gap_seconds"] == 0.05 and p["run_seconds"] == ranges.run_seconds(len(p["hosts"]), 20, 4)
    with pytest.raises(ValueError, match="one approved range at a time"):
        discovery.plan_for(m, ["198.51.100.1", "192.0.2.1"], [])
    # Exclusions of an active range also apply to scans that name the address directly.
    with pytest.raises(ValueError, match="1–24"):
        discovery.plan_for(m, ["198.51.100.9"], [])
    adhoc = discovery.plan_for(m, ["192.0.2.0/30"], [])
    assert "range" not in adhoc and adhoc["parallelism"] == 1


def test_range_scan_parallel_background_and_revocation(disc, monkeypatch):
    client, seen, flight = disc
    m = client.m
    _device(m, "known", "198.51.100.1")
    approve(m, excludes=[])
    p = discovery.plan_for(m, ["198.51.100.0/28"], [])
    ident = discovery.scan(m, p, "oper", background=True)
    for _ in range(200):
        if discovery.runs(m)[0]["state"] != "RUNNING":
            break
        time.sleep(0.02)
    run = discovery.runs(m)[0]
    assert run["id"] == ident and run["state"] == "PENDING_REVIEW" and len(run["results"]) == 14
    states = {r["host"]: r["state"] for r in run["results"]}
    assert states["198.51.100.1"] == "ALREADY_MANAGED" and states["198.51.100.3"] == "NO_ICMP_REPLY"
    assert "198.51.100.1" not in seen and 1 < flight["max"] <= 4 and not m.inv.get("198.51.100.2")
    # Revoking the range stops a running scan at its next probe, keeping what was observed.
    rid = ranges.active(m)[0]["id"]
    discovery.review(m, ident, "oper")
    p = discovery.plan_for(m, ["198.51.100.0/28"], [])
    original = discovery._probe

    def probe(host):
        if host == "198.51.100.6":
            ranges.revoke(m, "admin", rid)
        return original(host)
    monkeypatch.setattr(discovery, "_probe", probe)
    discovery.scan(m, p, "oper")
    run = discovery.runs(m)[0]
    assert run["state"] == "INTERRUPTED" and 0 < len(run["results"]) < 14
    with pytest.raises(ValueError, match="changed"):
        discovery.scan(m, p, "oper")       # the preview named a range that is no longer active


def test_pages_permissions_and_background_flash(disc):
    client, seen, _ = disc
    m = client.m
    admin, oper = client.session("admin"), client.session("operator")
    form = {"csrf": "ux-csrf", "action": "approve-range", "name": "lab", "cidr": "198.51.100.0/28", "excludes": "198.51.100.9",
            "max_hosts": "16", "rate": "20", "parallelism": "2", "days": "7", "reason": "onboarding"}
    code, _, body = client.request("POST", "/discovery-action", form, token=oper)
    assert code == 403 and ranges.active(m) == []
    code, _, body = client.request("POST", "/discovery-action", form, token=admin)
    assert code == 200 and "Range lab approved" in body and "198.51.100.0/28" in body
    code, _, body = client.request("POST", "/discovery-action", {"csrf": "ux-csrf", "action": "preview",
                                                                 "scopes": "198.51.100.0/28"}, token=admin)
    assert code == 200 and "Inside approved range lab" in body and "198.51.100.9" not in body.split("Review exact")[1]
    token = re.search(r'name=token value="([^"]+)"', body)[1]
    code, _, body = client.request("POST", "/discovery-action", {"csrf": "ux-csrf", "action": "scan", "token": token}, token=admin)
    assert code == 200 and "started in the background" in body
    for _ in range(200):
        if discovery.runs(m)[0]["state"] != "RUNNING":
            break
        time.sleep(0.02)
    assert discovery.runs(m)[0]["state"] == "PENDING_REVIEW" and len(seen) == 13
    rid = ranges.active(m)[0]["id"]
    code, _, body = client.request("POST", "/discovery-action", {"csrf": "ux-csrf", "action": "revoke-range", "range": str(rid)}, token=admin)
    assert code == 200 and "revoked" in body and ranges.active(m) == []
