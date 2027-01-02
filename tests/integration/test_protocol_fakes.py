import os

import pytest

pytestmark = pytest.mark.skipif(
    os.environ.get("NETCONFIG_INTEGRATION") != "1",
    reason="set NETCONFIG_INTEGRATION=1 with CI protocol services running",
)


def test_real_openssh_transport_against_scripted_network_shell(tmp_path):
    from netconfig.transport import SSHTransport
    from netconfig.drivers import get_driver

    tp = SSHTransport(
        "127.0.0.1", "netops", port=2222, password="netconfig",
        known_hosts=str(tmp_path / "known_hosts"), host_key_policy="accept-new",
        connect_timeout=5, command_timeout=5,
    )
    try:
        tp.connect()
        driver = get_driver("generic")
        driver.initialize(tp)
        cfg = driver.fetch_config(tp)
        assert "hostname R1" in cfg
        assert "switchport access vlan 10" in cfg
    finally:
        tp.close()


def test_real_net_snmp_agent():
    from netconfig import snmp

    facts = snmp.poll_system(
        "127.0.0.1", port=1161, version="v2c", community="public", timeout=3.0
    )
    assert facts["reachable"] is True
    assert facts.get("sysdescr")


def test_real_postgres_history_roundtrip():
    from netconfig.ifhistory import PgHistory

    pg = PgHistory(
        params={
            "host": "127.0.0.1",
            "port": 5432,
            "dbname": "netconfig_test",
            "user": "netconfig",
            "password": "netconfig",
            "sslmode": "disable",
        },
        retention_hours=1,
    )
    ready = pg.ensure_ready()
    assert ready["ok"], ready
    import time
    now = time.time()
    pg.write("ci-device", [("1", "eth0", 100.0, 200.0, now)])
    data = pg.read("ci-device", hours=1, bucket_seconds=1)
    assert "1" in data
    assert data["1"]["points"]


def test_credential_check_ssh_login_against_scripted_device(tmp_path):
    """DSC-09: unsaved SSH values are tested with a real login, host keys verified."""
    from netconfig import credential_preflight as cp

    kh = str(tmp_path / "known_hosts")
    base = {"username": "netops", "port": "2222", "known_hosts": kh, "host_key_policy": "accept-new"}
    ok = cp.preflight("127.0.0.1", protocol="ssh", credentials=dict(base, password="netconfig"), runner=cp.live_runner)
    assert ok["ok"] and ok["category"] == "ok" and ok["stored"] is False, ok
    bad = cp.preflight("127.0.0.1", protocol="ssh", credentials=dict(base, password="wrong-pass"), runner=cp.live_runner)
    assert not bad["ok"] and bad["category"] == "auth_error", bad
    assert "wrong-pass" not in bad["detail"]
    banner = cp.preflight("127.0.0.1", protocol="ssh", credentials=base, runner=cp.live_runner)
    assert banner["category"] == "unsupported" and "enter a password" in banner["detail"]
    # A different key pinned for this host is refused, never overwritten.
    with open(kh) as fh:
        pinned = fh.read()
    with open(kh, "w") as fh:
        fh.write(pinned.split(" ")[0] + " ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIB9dxMHuVH5lQ4i0xm0iV9ZkK1+6E9cOq8i3I0o5KkJb\n")
    changed = cp.preflight("127.0.0.1", protocol="ssh", credentials=dict(base, password="netconfig"),
                           runner=cp.live_runner)
    assert not changed["ok"] and changed["category"] == "protocol_error", changed


def test_site_readonly_command_runs_on_managed_device(tmp_path):
    """SITE-05: an allowed read-only command runs over the normal SSH path; output is scrubbed."""
    from netconfig.manager import Manager
    from netconfig import site_readonly_ssh as srs
    from test_web_ux import _device

    m = Manager(str(tmp_path / "home"))
    try:
        m.vault.create("vault-master-123")
        m.unlock_vault("vault-master-123")
        m.vault.set_secret("fake-ssh", username="netops", password="netconfig")
        _device(m, "lab-r1", "127.0.0.1", port=2222, platform="cisco_ios", secret_ref="fake-ssh")
        ok = srs.run_on_device(m, "lab-r1", "show running-config")
        assert ok["status"] == "ok" and ok["platform"] == "cisco_ios", ok
        assert "hostname R1" in ok["output"] and "netconfig" not in ok["output"].split("hostname")[0]
        for cmd, reason in (("configure terminal", "command_not_allowlisted"), ("show run ; reload", "shell_metacharacter_rejected"),
                            ("show version | include uptime", "shell_metacharacter_rejected")):
            res = srs.run_on_device(m, "lab-r1", cmd)
            assert res["status"] == "rejected" and res["error"].startswith(reason), res
        assert srs.run_on_device(m, "nope", "show version")["error"] == "unknown_device"
        m._vault_unlocked = False
        assert srs.run_on_device(m, "lab-r1", "show version")["error"] == "vault_locked"
    finally:
        m.close()
