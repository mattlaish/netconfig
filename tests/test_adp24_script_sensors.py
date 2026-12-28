"""ADP-24 custom program sensors: file-system registration, strict output, hard limits."""
import os
import time

import pytest

from netconfig import monitor, script_adapter as script
from netconfig import service_channels as svc
from test_web_ux import _device, console  # noqa: F401

KIND = "application.custom_program"
root_only = pytest.mark.skipif(os.geteuid() != 0, reason="registration rules need root-owned files")


@pytest.fixture
def sensors(tmp_path, monkeypatch):
    base = tmp_path / "sensors.d"
    base.mkdir(mode=0o755)
    os.chmod(base, 0o755)
    monkeypatch.setenv("NETCONFIG_SENSOR_DIR", str(base))

    def add(name, body, mode=0o755):
        path = base / name
        path.write_text("#!/bin/sh\n" + body + "\n")
        os.chmod(path, mode)
        return path
    return add


def run(name, host="192.0.2.5"):
    row = script.collect({"kind": "script", "target": name, "host": host})
    script.validate(row, name)
    return row


@root_only
@pytest.mark.parametrize("body,status,value,detail", [
    ('echo \'{"status":"ok","value":12.5,"message":"queue fine"}\'', "ok", 12.5, "queue fine"),
    ('echo \'{"status":"warning","value":80}\'', "warning", 80.0, ""),
    ('echo \'{"status":"critical","value":null,"message":"down"}\'; exit 2', "critical", None, "down"),
])
def test_verdicts(sensors, body, status, value, detail):
    sensors("probe", body)
    row = run("probe")
    assert (row["status"], row["value"], row["detail"]) == (status, value, detail)


@root_only
@pytest.mark.parametrize("body", [
    'echo \'{"status":"ok"}\'; echo \'{"status":"ok"}\'',            # two lines
    'echo \'{"status":"ok","value":NaN}\'',                          # NaN
    'echo \'{"status":"ok","extra":1}\'',                            # unknown key
    'echo \'{"status":"fine"}\'',                                    # unknown status
    'echo \'{"status":"ok","value":true}\'',                         # boolean value
    'echo "OK 12"',                                                  # not JSON
    'printf \'{"status":"ok","message":"%s"}\' "$(printf "x%.0s" $(seq 300))"',  # message too long
])
def test_anything_but_strict_json_is_invalid_never_healthy(sensors, body):
    sensors("probe", body)
    row = run("probe")
    assert row["status"] == "invalid_output" and script.availability(row["status"]) == "unknown"


@root_only
def test_time_output_and_write_limits(sensors, monkeypatch, tmp_path):
    monkeypatch.setattr(script, "TIMEOUT", 1.0)
    sensors("slow", "sleep 30")
    started = time.monotonic()
    assert run("slow")["detail"] == "TIMEOUT" and time.monotonic() - started < 5
    sensors("chatty", "yes x | head -c 200000")
    assert run("chatty")["detail"] == "OUTPUT_TOO_LARGE"
    target = tmp_path / "written"
    sensors("writer", f'echo data > {target}; echo \'{{"status":"ok"}}\'')
    run("writer")
    assert not target.exists() or target.stat().st_size == 0     # RLIMIT_FSIZE=0


@root_only
def test_minimal_environment_and_host_argument(sensors):
    sensors("env", 'printf \'{"status":"ok","message":"%s %s %s"}\' "$1" "$PATH" "$(env | wc -l | tr -d " ")"')
    host, path, count = run("env", host="198.51.100.4")["detail"].split()
    assert host == "198.51.100.4" and path == "/usr/bin:/bin" and int(count) <= 4


@root_only
def test_registration_rules(sensors, tmp_path):
    sensors("good", 'echo \'{"status":"ok"}\'')
    assert script.registered("good").endswith("/good")
    sensors("groupwrite", 'echo \'{"status":"ok"}\'', mode=0o775)
    noexec = sensors("noexec", 'echo \'{"status":"ok"}\'', mode=0o644)
    other = sensors("other", 'echo \'{"status":"ok"}\'')
    os.chown(other, 65534, 65534)
    elsewhere = tmp_path / "elsewhere"
    elsewhere.write_text("#!/bin/sh\necho '{\"status\":\"ok\"}'\n")
    os.chmod(elsewhere, 0o755)
    os.symlink(elsewhere, noexec.parent / "link")
    for name in ("groupwrite", "noexec", "other", "link", "missing", "../good", "Bad"):
        with pytest.raises(ValueError):
            script.registered(name)
        assert script.collect({"kind": "script", "target": name, "host": "h"})["detail"] == "NOT_REGISTERED"
    os.chmod(noexec.parent, 0o777)                                   # an unsafe directory voids everything
    with pytest.raises(ValueError, match="directory"):
        script.registered("good")


@root_only
def test_configuration_strict_mode_checks_registration(sensors):
    sensors("good", 'echo \'{"status":"ok"}\'')
    dev = {"host": "h", "monitor_ports": "script-check=good"}
    assert script.configured(dev, strict=True) == {("script", "good"): "good"}
    with pytest.raises(ValueError, match="No program"):
        script.configured({"host": "h", "monitor_ports": "script-check=missing"}, strict=True)
    assert script.configured({"host": "h", "monitor_ports": "script-check=missing"}) == {("script", "missing"): "missing"}
    assert script.configured({"host": "h", "monitor_ports": " ".join(f"script-check=p{n}" for n in range(5))}) == {}


def test_validate_rejects_contradictions():
    for row in ({"status": "ok", "value": float("nan"), "detail": ""}, {"status": "invalid_output", "value": 1.0, "detail": ""},
                {"status": "done", "value": None, "detail": ""}, {"status": "ok", "value": None, "detail": "x" * 300}):
        with pytest.raises(ValueError):
            script.validate(dict(row, kind="script", target="p"), "p")


@root_only
def test_channels_warning_alert_and_manual_run(console, sensors):
    m = console.m
    m.settings.update(optional_availability_reports=True, optional_policy_inheritance=True,
                      monitor_poll_interval=60, operational_notifications_enabled=True)
    sensors("queue", 'echo \'{"status":"warning","value":81,"message":"queue deep"}\'')
    _device(m, "app1", "127.0.0.1", device_type="system", monitor_ports="script-check=queue")
    row = next(r for r in monitor.run_device_checks(m, m.inv.get("app1")) if r["kind"] == "script")
    assert row["status"] == "warning", row
    item = m.channels.for_device("app1", KIND, "queue")
    assert item["values"]["result"] == "warning" and item["values"]["value"] == 81
    assert svc.current(m, "app1", KIND, "queue")["state"] == "up"
    for _ in range(2):                    # newer than the manual run's observation
        time.sleep(.02)
        monitor.persist_results(m, m.inv.get("app1"), [result("critical", time.time(), target="queue")])
    key = "sensor:application.custom_program|app1|queue"
    assert svc.current(m, "app1", KIND, "queue")["state"] == "down" and m.db.active_operational_alert_for_correlation(key)
    time.sleep(.02)
    monitor.persist_results(m, m.inv.get("app1"), [result("ok", time.time(), target="queue")])
    assert not m.db.active_operational_alert_for_correlation(key)


# Shared fixtures for the native PostgreSQL adapter contract test (no program is run there).
def setup(m):
    m.settings.update(optional_availability_reports=True, optional_policy_inheritance=True, monitor_poll_interval=60)
    _device(m, "script-test", "192.0.2.44", device_type="system", monitor_ports="script-check=probe")
    m.db.conn.execute("UPDATE devices SET created=?,updated=? WHERE name='script-test'", (time.time() - 3600, time.time() - 3600))
    m.db.conn.commit()
    return m


def result(status, t, target="probe"):
    return {"kind": "script", "target": target, "status": status, "value": 5.0, "detail": status, "observed_at": t}
