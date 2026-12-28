"""INV-04: observed IP use in local IPAM subnets from polled ARP history."""
import time

from netconfig import ipam_local, ipam_observed
from test_monitor_resilience import m  # noqa: F401
from test_web_ux import console  # noqa: F401


def arp(db, device, ip, mac, at):
    db.set_arp(device, [{"ip": ip, "mac": mac, "ifindex": "1"}], observed_at=at, positive_only=True)


def test_utilization_seen_addresses_and_free_candidates(m):  # noqa: F811
    now = time.time()
    arp(m.db, "gw", "192.0.2.10", "00:00:00:00:00:10", now - 60)
    arp(m.db, "gw", "192.0.2.11", "00:00:00:00:00:11", now - 3600)
    arp(m.db, "gw", "198.51.100.5", "00:00:00:00:00:55", now - 60)      # other subnet
    from netconfig.users import Users
    Users(m.db.conn).create("tester", "fixture-password", role="admin")
    svc = ipam_local.LocalIPAM(m.db)
    sid = svc.add_subnet("tester", "192.0.2.0/29", "lab")
    rev = svc.snapshot("tester", sid)["selected"]["revision"]
    svc.add_record("tester", sid, rev, "192.0.2.1", "reservation", "gateway", 30)
    info = ipam_observed.observed(m.db, "192.0.2.0/29", subnet_id=sid, now=now)
    assert info["usable"] == 6 and info["seen_count"] == 0                 # .10/.11 are outside /29
    sid2 = svc.add_subnet("tester", "192.0.2.8/29", "lab2")
    info = ipam_observed.observed(m.db, "192.0.2.8/29", subnet_id=sid2, now=now)
    assert info["seen_count"] == 2 and round(info["utilization"], 1) == 33.3
    assert info["free"] == ["192.0.2.9", "192.0.2.12", "192.0.2.13", "192.0.2.14"]
    assert info["addresses"]["192.0.2.10"]["devices"] == ["gw"]
    assert "Seen" in ipam_observed.use_text(info, "192.0.2.10")
    assert ipam_observed.use_text(info, "192.0.2.12") == "Not seen in ARP for 7 days"
    # Reserved addresses are never offered as free; old sightings age out.
    info = ipam_observed.observed(m.db, "192.0.2.0/29", subnet_id=sid, now=now)
    assert "192.0.2.1" not in info["free"]
    assert ipam_observed.observed(m.db, "192.0.2.8/29", now=now + 8 * 86400)["seen_count"] == 0


def test_large_and_ipv6_subnets_skip_free_list(m):  # noqa: F811
    info = ipam_observed.observed(m.db, "10.0.0.0/8")
    assert info["free_listed"] is False and info["free"] == []
    assert ipam_observed.observed(m.db, "2001:db8::/64")["free_listed"] is False


def test_ipam_page_shows_observed_use(console):  # noqa: F811
    cm = console.m
    cm.settings["optional_ipam"] = True
    now = time.time()
    arp(cm.db, "gw", "192.0.2.10", "00:00:00:00:00:10", now - 60)
    from netconfig.users import Users
    Users(cm.db.conn).create("ipamadmin", "fixture-password", role="admin")
    token = console.session("admin", "ipamadmin")
    svc = ipam_local.LocalIPAM(cm.db)
    sid = svc.add_subnet("ipamadmin", "192.0.2.8/29", "lab")
    rev = svc.snapshot("ipamadmin", sid)["selected"]["revision"]
    svc.add_record("ipamadmin", sid, rev, "192.0.2.10", "reservation", "printer", 30)
    code, _, body = console.request("GET", "/ipam?subnet=" + sid, token=token)
    assert code == 200 and "Observed use (polled ARP, last 7 days)" in body
    assert "1 of 6 usable addresses seen" in body and "Free candidates" in body and "Check before assigning" in body
    assert "Seen " in body and "00:00:00:00:00:10" in body
    code, _, body = console.request("GET", f"/ipam?subnet={sid}&address=192.0.2.12", token=token)
    assert "Actual network use: Not seen in ARP for 7 days" in body
