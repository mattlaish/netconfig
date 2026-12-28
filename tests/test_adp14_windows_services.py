"""ADP-14: Windows service sensors from the Windows SNMP agent's LanManager MIB."""
import time

import pytest

from netconfig import manager as mm, portmon, windows_services as ws
from netconfig.snmp_channels import definition
from test_snmp_channels import console, save  # noqa: F401
from test_web_ux import _device

N, S = ws.NAME_ROOT + ".", ws.STATE_ROOT + "."


def table(*services):
    out = []
    for index, (name, state) in enumerate(services, 1):
        out += [(N + str(index), name), (S + str(index), state)]
    return out


def rows(pairs):
    return [{"oid": o, "value": str(v), "ts": 1000.0} for o, v in pairs]


def test_tokens_with_spaces_and_ports_kept_apart():
    dev = {"monitor_ports": "tcp/3389 winservice=DHCP%20Client winservice=Spooler"}
    assert ws.configured(dev) == {"dhcp client": "DHCP Client", "spooler": "Spooler"}
    assert portmon.parse_ports(dev["monitor_ports"]) == [("tcp", 3389)]
    with pytest.raises(ValueError):
        ws.configured({"monitor_ports": "winservice=a winservice=A"}, strict=True)


def test_states_and_absence():
    checks = ws.configured({"monitor_ports": "winservice=DHCP%20Client winservice=Spooler winservice=W32Time"})
    out = {s["resource"]: s for s in ws.service_measurements(rows(table(("DHCP Client", 1), ("spooler", 4))), checks)}
    assert (out["DHCP Client"]["value"], out["DHCP Client"]["status"]) == ("active", "OK")
    assert (out["Spooler"]["value"], out["Spooler"]["status"]) == ("paused", "WARNING")
    assert (out["W32Time"]["value"], out["W32Time"]["status"]) == ("not running", "CRITICAL")
    assert all(definition(s) for s in out.values())
    unknown, = ws.service_measurements(rows([]), {"spooler": "Spooler"})
    assert unknown["status"] == "UNKNOWN"


def test_poll_walks_service_table_only_when_configured(console, monkeypatch):  # noqa: F811
    m = console.m
    _device(m, "win1", "192.0.2.80", device_type="system", snmp_version="v2c", monitor_ports="winservice=Spooler")
    m.inv.set_facts("win1", reachable=True, sysobjectid="1.3.6.1.4.1.311.1.1.3.1.2")
    data = dict(table(("Spooler", 1)))
    walked = []
    monkeypatch.setattr(mm._snmp, "walk_subtree", lambda host, root, **kw: walked.append(root) or
                        [(o, v) for o, v in data.items() if o.startswith(root + ".")])
    m._poll_vendor_mibs("win1", m.inv.get("win1"), m.inv.get_facts("win1"), "v2c", "public", None, 161, force=True)
    assert ws.NAME_ROOT in walked
    m._refresh_sensors_and_bridge_events("win1")
    sensor, = m.sensors.list(device="win1", sensor_type="host.windows_service")
    assert (sensor["resource"], sensor["value"], sensor["status"]) == ("Spooler", "active", "OK")
    save(m, table(("Other", 1)), at=time.time(), name="win1")       # stopped: gone from the started list
    assert m.sensors.list(device="win1", sensor_type="host.windows_service")[0]["status"] == "CRITICAL"
