"""INV-06: read-only DHCP lease import (ISC, Kea, dnsmasq, Windows) and comparison with observed use."""
import json
import time

import pytest

from netconfig import dhcp_leases as dl, dns_reconcile
from test_web_ux import _device, console  # noqa: F401

NOW = time.time()


def isc_time(ts):
    return time.strftime("%w %Y/%m/%d %H:%M:%S", time.gmtime(ts))


ISC = f"""# The format of this file is documented in the dhcpd.leases(5) manual page.
lease 192.0.2.10 {{
  starts {isc_time(NOW - 7200)};
  ends {isc_time(NOW - 3600)};
  binding state free;
  hardware ethernet 00:11:22:33:44:10;
}}
lease 192.0.2.10 {{
  starts {isc_time(NOW - 600)};
  ends {isc_time(NOW + 3000)};
  binding state active;
  hardware ethernet 00:11:22:33:44:10;
  client-hostname "laptop10";
}}
lease 192.0.2.11 {{
  starts {isc_time(NOW - 7200)};
  ends {isc_time(NOW - 3600)};
  binding state free;
  hardware ethernet 00:11:22:33:44:11;
}}
lease 192.0.2.12 {{
  starts {isc_time(NOW - 60)};
  ends never;
  binding state active;
  hardware ethernet 00:11:22:33:44:12;
  client-hostname "printer";
}}
"""
KEA = ("address,hwaddr,client_id,valid_lifetime,expire,subnet_id,fqdn_fwd,fqdn_rev,hostname,state,user_context\n"
       f"192.0.2.20,00:11:22:33:44:20,,3600,{int(NOW + 1800)},1,0,0,cam20,0,\n"
       f"192.0.2.21,00:11:22:33:44:10,,3600,{int(NOW + 1800)},1,0,0,laptop10b,0,\n"
       f"192.0.2.22,00:11:22:33:44:22,,3600,{int(NOW + 1800)},1,0,0,,1,\n")
DNSMASQ = f"{int(NOW + 600)} 00:11:22:33:44:30 192.0.2.30 phone30 01:00:11:22:33:44:30\n0 00:11:22:33:44:31 192.0.2.31 * *\n"
WINDOWS = ('#TYPE Microsoft.Management.Infrastructure.CimInstance\n'
           '"IPAddress","ScopeId","ClientId","HostName","AddressState","LeaseExpiryTime"\n'
           '"192.0.2.40","192.0.2.0","00-11-22-33-44-40","pc40.corp.example","Active","12/27/2026 10:00:00 AM"\n'
           '"192.0.2.41","192.0.2.0","00-11-22-33-44-41","srv41.corp.example","ActiveReservation",""\n')


@pytest.fixture
def leases(console, tmp_path, monkeypatch):  # noqa: F811
    d = tmp_path / "dhcp"
    d.mkdir()
    for name, body in (("dhcpd.leases", ISC), ("kea-leases4.csv", KEA), ("dnsmasq.leases", DNSMASQ), ("win.csv", WINDOWS)):
        (d / name).write_text(body)
    monkeypatch.setenv("NETCONFIG_DHCP_DIR", str(d))
    return console, d


def test_formats_detected_and_parsed(leases):
    _, d = leases
    fmt, parser = dl.detect(ISC)
    isc = {x["ip"]: x for x in parser(ISC)}
    assert fmt == "isc" and isc["192.0.2.10"]["state"] == "active" and isc["192.0.2.10"]["hostname"] == "laptop10"
    assert isc["192.0.2.12"]["ends"] is None and isc["192.0.2.11"]["state"] == "free"
    fmt, parser = dl.detect(KEA)
    kea = {x["ip"]: x for x in parser(KEA)}
    assert fmt == "kea" and kea["192.0.2.22"]["state"] == "declined" and kea["192.0.2.20"]["ends"] == int(NOW + 1800)
    fmt, parser = dl.detect(DNSMASQ)
    dm = {x["ip"]: x for x in parser(DNSMASQ)}
    assert fmt == "dnsmasq" and dm["192.0.2.31"]["ends"] is None and dm["192.0.2.31"]["hostname"] == ""
    fmt, parser = dl.detect(WINDOWS)
    win = {x["ip"]: x for x in parser(WINDOWS)}
    assert fmt == "windows" and win["192.0.2.40"]["mac"] == "00:11:22:33:44:40" and win["192.0.2.41"]["state"] == "reserved"
    with pytest.raises(ValueError, match="not an ISC"):
        dl.detect("hello world\n")
    assert dl.mac("0011.2233.4455") == "" and dl.mac("00-11-22-33-44-55") == "00:11:22:33:44:55"


def test_import_replace_refusals_and_audit(leases):
    client, d = leases
    m = client.m
    for bad, match in (("../x", "file name"), ("missing.leases", "is not in")):
        with pytest.raises(ValueError, match=match):
            dl.import_file(m, "admin", "srv", bad)
    with pytest.raises(ValueError, match="source name"):
        dl.import_file(m, "admin", " ", "dhcpd.leases")
    (d / "link.leases").symlink_to(d / "dhcpd.leases")
    with pytest.raises(ValueError, match="regular file"):
        dl.import_file(m, "admin", "srv", "link.leases")
    r = dl.import_file(m, "admin", "dhcp1", "dhcpd.leases", now=NOW)
    assert r == {"source": "dhcp1", "format": "isc", "leases": 3, "active": 2, "replaced": False}
    r = dl.import_file(m, "admin", "dhcp1", "kea-leases4.csv", now=NOW)
    assert r["replaced"] and r["format"] == "kea" and len(dl.leases(m)) == 3
    src, = dl.sources(m)
    assert dl.delete_source(m, "admin", src["id"]) == "dhcp1" and dl.leases(m) == []
    actions = [x["action"] for x in m.db.conn.execute("SELECT action FROM audit WHERE action LIKE 'dhcp_lease%' ORDER BY id")]
    assert actions == ["dhcp_lease_import", "dhcp_lease_import", "dhcp_lease_source_delete"]


def test_findings(leases):
    client, _ = leases
    m = client.m
    _device(m, "printer", "192.0.2.12")
    conn = m.db.conn
    for ip, hw, ago in (("192.0.2.10", "00:11:22:33:44:99", 300),      # another MAC on an active lease
                        ("192.0.2.11", "00:11:22:33:44:11", 120),      # used after its lease ended
                        ("192.0.2.20", "00:11:22:33:44:20", 60)):      # matches its lease
        conn.execute("INSERT INTO ip_mac_history (device, ip, mac, first_seen, last_seen, polls) VALUES (?,?,?,?,?,1)",
                     ("core", ip, hw, NOW - ago, NOW - ago))
    conn.execute("INSERT INTO dns_reconcile_runs (created_ts, actor, scope, summary, results) VALUES (?,?,?,?,?)",
                 (NOW, "oper", "", "{}", json.dumps([{"address": "192.0.2.20", "device": "", "host": "",
                                                      "ptr": "camera-lobby.example.net", "state": "ok", "note": ""}])))
    conn.commit()
    dl.import_file(m, "admin", "isc", "dhcpd.leases", now=NOW)
    dl.import_file(m, "admin", "kea", "kea-leases4.csv", now=NOW)
    dl.import_file(m, "admin", "win", "win.csv", now=NOW)
    found = {(f["kind"], f["ip"]) for f in dl.evaluate(m, now=NOW)}
    assert found == {("mac_mismatch", "192.0.2.10"), ("used_after_expiry", "192.0.2.11"),
                     ("managed_on_lease", "192.0.2.12"), ("mac_multiple_leases", "192.0.2.10"),
                     ("hostname_differs", "192.0.2.20")}
    assert dns_reconcile.runs(m)[0]["results"][0]["ptr"] == "camera-lobby.example.net"
    multi = next(f for f in dl.evaluate(m, now=NOW) if f["kind"] == "mac_multiple_leases")
    assert "192.0.2.10, 192.0.2.21" in multi["detail"] and "isc, kea" in multi["detail"]


def test_pages_csv_search_and_permissions(leases):
    client, _ = leases
    m = client.m
    viewer, admin = client.session("viewer"), client.session("admin")
    form = {"csrf": "ux-csrf", "source": "dhcp1", "filename": "dnsmasq.leases"}
    assert client.request("POST", "/dhcp-lease-import", form, token=viewer)[0] == 403
    code, _, body = client.request("POST", "/dhcp-lease-import", form, token=admin)
    assert code == 200 and "Imported dhcp1 (dnsmasq): 2 leases, 2 active" in body
    code, _, body = client.request("GET", "/dhcp-leases?q=phone30", token=viewer)
    assert code == 200 and "192.0.2.30" in body and "Import leases" not in body
    code, _, body = client.request("GET", "/dhcp-leases?format=csv", token=viewer)
    assert code == 200 and body.startswith("finding,ip,mac,hostname,source,detail")
    src = dl.sources(m)[0]["id"]
    code, _, body = client.request("POST", "/dhcp-lease-delete", {"csrf": "ux-csrf", "source": str(src)}, token=admin)
    assert code == 200 and "Removed dhcp1" in body and dl.sources(m) == []
