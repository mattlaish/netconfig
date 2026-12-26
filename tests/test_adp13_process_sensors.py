"""ADP-13: process sensors from HOST-RESOURCES-MIB hrSWRunTable."""
import time

import pytest

from netconfig import host_processes as hp, manager as mm, portmon
from netconfig.snmp_channels import definition
from test_snmp_channels import console, save  # noqa: F401
from test_web_ux import _device

N, S = hp.NAME_ROOT + ".", hp.STATUS_ROOT + "."


def table(*procs):
    out = []
    for index, (name, status) in enumerate(procs, 100):
        out += [(N + str(index), name), (S + str(index), status)]
    return out


def rows(pairs, ts=1000.0):
    return [{"oid": o, "value": str(v), "ts": ts} for o, v in pairs]


def test_tokens_and_ports_do_not_mix():
    dev = {"monitor_ports": "tcp/22 process=sshd process=nginx:4 PROCESS=SSHD.exe udp/161"}
    assert hp.configured(dev) == {"sshd": 1, "nginx": 4, "sshd.exe": 1}
    assert portmon.parse_ports(dev["monitor_ports"]) == [("tcp", 22), ("udp", 161)]
    for bad in ("process=a:0", "process=a/b", "process=x:5000", "process=a process=A"):
        with pytest.raises(ValueError):
            hp.configured({"monitor_ports": bad}, strict=True)
    assert hp.configured({"monitor_ports": "process=a:0"}) == {}


def test_counts_running_and_runnable_only():
    pairs = table(("sshd", 1), ("sshd", 2), ("sshd", 3), ("nginx", 1), ("SSHD", 4))
    out = {s["resource"]: s for s in hp.process_measurements(rows(pairs), {"sshd": 2, "nginx": 4, "cron": 1})}
    assert (out["sshd"]["value"], out["sshd"]["status"]) == ("2", "OK")
    assert (out["nginx"]["value"], out["nginx"]["status"]) == ("1", "CRITICAL")
    assert (out["cron"]["value"], out["cron"]["status"]) == ("0", "CRITICAL")
    assert all(definition(s) for s in out.values())


def test_no_table_is_unknown_not_zero():
    out, = hp.process_measurements(rows([("1.3.6.1.2.1.1.5.0", "x")]), {"sshd": 1})
    assert out["status"] == "UNKNOWN" and out["value"] == ""


def test_poll_walks_process_table_only_when_configured(console, monkeypatch):  # noqa: F811
    m = console.m
    _device(m, "web1", "192.0.2.70", device_type="system", snmp_version="v2c", monitor_ports="process=nginx:2")
    _device(m, "sw1", "192.0.2.71", device_type="network", snmp_version="v2c")
    for name in ("web1", "sw1"):
        m.inv.set_facts(name, reachable=True, sysobjectid="1.3.6.1.4.1.8072.3.2.10")
    data = dict(table(("nginx", 1), ("nginx", 2), ("bash", 1)))
    walked = []

    def walk(host, root, **kw):
        walked.append((host, root))
        return [(o, v) for o, v in data.items() if o.startswith(root + ".")]
    monkeypatch.setattr(mm._snmp, "walk_subtree", walk)
    for name in ("web1", "sw1"):
        m._poll_vendor_mibs(name, m.inv.get(name), m.inv.get_facts(name), "v2c", "public", None, 161, force=True)
    assert ("192.0.2.70", hp.NAME_ROOT) in walked and ("192.0.2.71", hp.NAME_ROOT) not in walked
    m._refresh_sensors_and_bridge_events("web1")
    sensor, = m.sensors.list(device="web1", sensor_type="host.process")
    assert (sensor["resource"], sensor["value"], sensor["status"]) == ("nginx", "2", "OK")
    # Fewer than expected: critical; directive removed: the sensor goes away.
    data.pop(S + "101")
    data[S + "101"] = "3"
    m._poll_vendor_mibs("web1", m.inv.get("web1"), m.inv.get_facts("web1"), "v2c", "public", None, 161, force=True)
    m._refresh_sensors_and_bridge_events("web1")
    assert m.sensors.list(device="web1", sensor_type="host.process")[0]["status"] == "CRITICAL"
    m.inv.upsert(**dict(m.inv.get("web1"), monitor_ports=""))
    save(m, table(("nginx", 1)), at=time.time(), name="web1")
    assert m.sensors.list(device="web1", sensor_type="host.process") == []
