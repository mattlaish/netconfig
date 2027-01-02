"""Mock tests for v11 injectable transport adapters: SITE-05, DSC-09, NET-09."""
from __future__ import annotations

from netconfig import site_readonly_ssh as srs
from netconfig import wireless_inventory as wi


def test_site05_parse_route_summary_cisco_and_fortigate():
    cisco_out = """
    C        10.1.1.4/30 is directly connected, GigabitEthernet0/1
    S*       0.0.0.0/0 [1/0] via 192.168.0.206
    S        10.20.40.0/24 [1/0] via 192.168.0.207
    S        10.20.40.0/24 [1/0] via 192.168.0.207
    """
    routes = srs.parse_route_summary("cisco_ios", cisco_out)
    assert [(r["prefix"], r["via"]) for r in routes] == [
        ("10.1.1.4/30", "connected"),
        ("0.0.0.0/0", "192.168.0.206"),
        ("10.20.40.0/24", "192.168.0.207"),
    ]

    fgt_out = """
    S*      0.0.0.0/0 [10/0] via 10.1.1.5, port1
    C       10.1.1.4/30 is directly connected, port1
    """
    froutes = srs.parse_route_summary("fortigate", fgt_out)
    assert [(r["prefix"], r["via"]) for r in froutes] == [
        ("0.0.0.0/0", "10.1.1.5"),
        ("10.1.1.4/30", "connected"),
    ]


def test_site05_collect_bundle_with_mock_runner():
    # No runner -> unsupported
    r_none = srs.collect_bundle("cisco_ios", "foc-r1")
    assert r_none["status"] == "unsupported"
    assert r_none["parsed_routes"] == []

    # Mock runner returns route + version output
    def mock_runner(plat, cmd):
        if cmd == "show ip route":
            return "S* 0.0.0.0/0 [1/0] via 192.168.0.206\n"
        return f"mock output for {plat}: {cmd}"

    r_ok = srs.collect_bundle(
        "cisco_ios",
        "foc-r1",
        runner=mock_runner,
        commands=["show version", "show ip route"],
    )
    assert r_ok["status"] == "ok"
    assert len(r_ok["results"]) == 2
    assert r_ok["parsed_routes"][0]["prefix"] == "0.0.0.0/0"
    assert r_ok["parsed_routes"][0]["via"] == "192.168.0.206"

    # Partial failure when one command raises
    def flaky_runner(plat, cmd):
        if cmd == "show version":
            raise RuntimeError("boom")
        return "S 10.0.0.0/8 [1/0] via 192.168.0.1\n"

    r_part = srs.collect_bundle(
        "cisco_ios",
        "foc-r1",
        runner=flaky_runner,
        commands=["show version", "show ip route"],
    )
    assert r_part["status"] == "partial"

    # Shell injection rejected before reaching runner
    called = []
    r_rej = srs.collect_bundle(
        "cisco_ios",
        "foc-r1",
        runner=lambda p, c: called.append(c) or "nope",
        commands=["show ip route; id"],
    )
    assert r_rej["status"] == "rejected"
    assert called == []


def test_dsc09_check_ssh_credential_categories_and_redaction():
    secret = "SuperSecret!99"

    assert srs.check_ssh_credential("10.1.1.5", username="netops", secret=secret)["status"] == "unsupported"
    assert srs.check_ssh_credential("", username="netops")["category"] == "invalid_target"

    ok = srs.check_ssh_credential("10.1.1.5", username="netops", secret=secret, verifier=lambda t, u, s: True)
    assert ok["status"] == "ok"
    assert ok["category"] == "ok"

    bad = srs.check_ssh_credential("10.1.1.5", username="netops", secret=secret, verifier=lambda t, u, s: False)
    assert bad["category"] == "auth_failed"

    def raise_perm(t, u, s):
        raise PermissionError(f"bad login with {s}")

    perm = srs.check_ssh_credential("10.1.1.5", username="netops", secret=secret, verifier=raise_perm)
    assert perm["category"] == "auth_failed"
    assert secret not in perm["error"]
    assert "[REDACTED]" in perm["error"]

    def raise_to(t, u, s):
        raise TimeoutError(f"timed out {s}")

    to = srs.check_ssh_credential("10.1.1.5", username="netops", secret=secret, verifier=raise_to)
    assert to["category"] == "timeout"
    assert secret not in to["error"]

    def raise_os(t, u, s):
        raise OSError("no route to host")

    unreach = srs.check_ssh_credential("10.1.1.5", username="netops", secret=secret, verifier=raise_os)
    assert unreach["category"] == "unreachable"


def test_net09_poll_controller_adapter_dedup_and_roaming():
    assert wi.poll_controller("eh-wlc1")["status"] == "unsupported"

    def mock_fetcher(ctrl):
        return [
            {
                "source_ref": "api:/1",
                "ap_name": "eh-ap-1",
                "client_mac": "AA-BB-CC-DD-EE-01",
                "ssid": "EH-STAFF",
                "rssi_dbm": -62,
                "observed_ts": 100.0,
            },
            # Duplicate of first record
            {
                "source_ref": "api:/1",
                "ap_name": "eh-ap-1",
                "client_mac": "aa:bb:cc:dd:ee:01",
                "ssid": "EH-STAFF",
                "rssi_dbm": -62,
                "observed_ts": 100.0,
            },
            # Invalid record (missing source_ref)
            {
                "ap_name": "eh-ap-2",
                "client_mac": "aa:bb:cc:dd:ee:02",
            },
            # Non-dict record
            "bad-entry",
        ]

    poll1 = wi.poll_controller("eh-wlc1", fetcher=mock_fetcher, now=100.0)
    assert poll1["status"] == "ok"
    assert len(poll1["observations"]) == 1
    assert poll1["observations"][0]["client_mac"] == "aa:bb:cc:dd:ee:01"
    assert poll1["duplicates"] == 1
    assert poll1["skipped"] == 2

    poll2 = wi.poll_controller(
        "eh-wlc1",
        fetcher=lambda c: [
            {
                "source_ref": "api:/2",
                "ap_name": "eh-ap-2",
                "client_mac": "aa:bb:cc:dd:ee:01",
                "ssid": "EH-STAFF",
                "rssi_dbm": -58,
                "observed_ts": 130.0,
            }
        ],
    )
    roam = wi.detect_roaming_events(poll1["observations"], poll2["observations"])
    assert len(roam) == 1
    assert roam[0]["from_ap"] == "eh-ap-1"
    assert roam[0]["to_ap"] == "eh-ap-2"
