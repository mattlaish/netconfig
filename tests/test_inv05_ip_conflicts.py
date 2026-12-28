"""INV-05: IP conflicts from repeated ARP observations (MAC alternation)."""
import time

from netconfig import ip_conflicts, monitor_persistence as p
from test_monitor_resilience import m  # noqa: F401
from test_web_ux import _device, console  # noqa: F401

A, B, C = "00:11:22:33:44:01", "00:11:22:33:44:02", "00:11:22:33:44:03"
VRRP = "00:00:5e:00:01:0a"
IP = "192.0.2.50"


def arp(db, device, seq, *, start=None, step=300, ip=IP, ifindex="7"):
    start = time.time() - step * (len(seq) + 1) if start is None else start
    for i, mac in enumerate(seq):
        db.set_arp(device, [{"ip": ip, "mac": mac, "ifindex": ifindex}], observed_at=start + i * step)
    return start + (len(seq) - 1) * step


def result(db, device="rtr", ip=IP):
    rows = ip_conflicts.analyze(db, device=device, ip=ip)
    return rows[0] if rows else None


def test_history_and_changes_are_recorded(m):  # noqa: F811
    arp(m.db, "rtr", [A, A, B, B, A])
    hist = {h["mac"]: h for h in m.db.ip_mac_history("rtr", IP)}
    assert hist[A]["polls"] == 3 and hist[B]["polls"] == 2
    changes = m.db.ip_mac_changes(0)
    assert [(c["old_mac"], c["new_mac"]) for c in changes] == [(A, B), (B, A)]
    # A repeated write at the same timestamp is one observation, not a change.
    last = changes[-1]["ts"]
    m.db.set_arp("rtr", [{"ip": IP, "mac": A, "ifindex": "7"}], observed_at=last)
    assert m.db.ip_mac_history("rtr", IP)[0]["polls"] == 3 and len(m.db.ip_mac_changes(0)) == 2


def test_alternation_is_a_conflict_one_change_is_not(m):  # noqa: F811
    arp(m.db, "rtr", [A, A, B, B, A, A, B])
    r = result(m.db)
    assert r["kind"] == "conflict" and r["returns"] == 2 and r["ifindexes"] == ["7"]
    assert [x["mac"] for x in r["macs"]] == [A, B] and r["macs"][0]["polls"] == 4
    arp(m.db, "sw", [A, A, C, C, C])
    assert result(m.db, "sw")["kind"] == "changed"
    arp(m.db, "fw", [A, B, A])
    assert result(m.db, "fw")["kind"] == "suspected"


def test_each_mac_must_be_seen_twice(m):  # noqa: F811
    # Returns to A twice, but B and C were each seen once: not yet a conflict.
    m.db.set_arp("r2", [{"ip": IP, "mac": A, "ifindex": "1"}], observed_at=time.time() - 400)
    for i, mac in enumerate([B, A, C, A]):
        m.db.set_arp("r2", [{"ip": IP, "mac": mac, "ifindex": "1"}], observed_at=time.time() - 300 + i * 60)
    assert result(m.db, "r2")["kind"] == "suspected"


def test_first_hop_redundancy_mac_is_never_a_conflict(m):  # noqa: F811
    arp(m.db, "rtr", [VRRP, A, VRRP, A, VRRP])
    r = result(m.db)
    assert r["kind"] == "redundancy" and r["macs"][0]["fhrp"] is True
    assert ip_conflicts.is_fhrp("0000.0c07.ac01") and ip_conflicts.is_fhrp("00-00-0c-9f-f0-01")
    assert not ip_conflicts.is_fhrp(A)


def test_different_routers_are_not_compared(m):  # noqa: F811
    arp(m.db, "r1", [A, A, A])
    arp(m.db, "r2", [B, B, B])
    assert ip_conflicts.analyze(m.db) == []


def test_window_and_retention(m):  # noqa: F811
    old = time.time() - 3 * 86400
    arp(m.db, "rtr", [A, B, A, B], start=old)
    assert ip_conflicts.analyze(m.db) == []                 # outside the 24 h window
    m.db.set_arp("rtr", [{"ip": IP, "mac": B, "ifindex": "7"}], observed_at=time.time() + 8 * 86400)
    assert m.db.ip_mac_changes(0) == [] and len(m.db.ip_mac_history("rtr", IP)) == 1


def test_device_delete_and_rename_follow_history(m):  # noqa: F811
    _device(m, "edge", "192.0.2.9")
    arp(m.db, "edge", [A, B, A])
    m.inv.rename("edge", "edge2")
    assert result(m.db, "edge2")["kind"] == "suspected" and result(m.db, "edge") is None
    m.inv.delete("edge2")
    assert m.db.ip_mac_changes(0) == [] and m.db.ip_mac_history("edge2", IP) == []


def save(m, dev, mac, stamp, token):  # noqa: F811
    payload = {"ip_neighbors": [{"ip": IP, "mac": mac, "address_family": "ipv4", "ifindex": "7", "source": "fixture"}],
               "vlan_fdb": [{"mac": mac, "vlan_id": "10", "fdb_id": "10", "bridge_port": "1", "ifindex": "1",
                             "ifdescr": "eth1", "source": "fixture"}]}
    return p.persist_snmp_raw(m, dev, "network_tables", payload, observed_at=stamp, sample_token=token)


def test_snmp_save_raises_and_resolves_the_conflict_alert(m, monkeypatch):  # noqa: F811
    m.settings["workspace_alerts"] = "on"
    _device(m, "core", "192.0.2.3", snmp_version="v2c", device_type="network")
    dev = m.inv.get("core")
    start = time.time() - 3000
    for i, mac in enumerate([A, A, B, B, A, A]):
        assert save(m, dev, mac, start + i * 300, f"t{i}") is True
        assert m.db.list_operational_alerts(state="OPEN") == []
    save(m, dev, B, start + 1800, "t6")                           # second return: conflict
    alerts = m.db.list_operational_alerts(state="OPEN")
    assert len(alerts) == 1 and alerts[0]["event_type"] == "IP_CONFLICT"
    assert IP in alerts[0]["message"] and A in alerts[0]["message"] and B in alerts[0]["message"]
    save(m, dev, A, start + 2100, "t7")                           # still conflicting: one alert
    assert len(m.db.list_operational_alerts(state="OPEN")) == 1
    # Stable for longer than the quiet period: resolved.
    monkeypatch.setattr(ip_conflicts, "QUIET_SECONDS", 200)
    save(m, dev, A, start + 2400, "t8")
    assert m.db.list_operational_alerts(state="OPEN") == []


def test_page_ipam_and_endpoints_link(console):  # noqa: F811
    m = console.m
    arp(m.db, "rtr", [A, A, B, B, A, A, B])
    arp(m.db, "sw", [C, C, A])
    token = console.session()
    code, _, body = console.request("GET", "/ip-conflicts", token=token)
    assert code == 200 and "1</b> conflict(s)" in body and IP in body and A in body and B in body
    assert "Changed MAC" not in body.split("<table>")[1] if "<table>" in body else True
    _, _, everything = console.request("GET", "/ip-conflicts?all=1", token=token)
    assert "Changed MAC" in everything
    assert 'href="/ip-conflicts"' in console.request("GET", "/endpoints", token=token)[2]
    assert 'href="/ip-conflicts"' in console.request("GET", "/", token=token)[2]


def test_ipam_review_reports_observed_conflict(console):  # noqa: F811
    import re
    from netconfig import ipam_local
    m = console.m
    m.settings["optional_ipam"] = True
    svc = ipam_local.LocalIPAM(m.db)
    sid = svc.add_subnet("tester", "192.0.2.0/24", "fixture")
    rev = svc.snapshot("tester", sid)["selected"]["revision"]
    token = console.session()
    form = {"action": "asset-review", "csrf": "ux-csrf", "subnet": sid, "revision": rev, "address": IP}
    body = console.request("POST", "/ipam", form, token=token)[2]
    assert "Actual network conflict: Unknown" in body and "not seen in polled ARP" in body
    arp(m.db, "rtr", [A, A, B, B, A, A, B])
    body = console.request("POST", "/ipam", form, token=token)[2]
    assert "Actual network conflict: observed" in body and re.search(r"alternating on rtr", body)
