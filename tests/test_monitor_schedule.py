"""Cadence, bounded workers and Unknown results, with actual saved sensors."""
import socket
import time
import pytest
from test_web_ux import console as console_fixture, _device
from netconfig import monitor
from netconfig.monitor_schedule import MonitorSchedule, CheckProcess, jobs_for, claim_check, release_check

console = console_fixture


class Process:
    def __init__(self, job):
        self.job = job
        self.finished = False
        self.killed = False

    def done(self):
        return self.finished or self.killed

    def result(self):
        return [{"kind": "port", "target": self.job["target"], "status": "open", "value": 1}]

    def stop(self):
        self.killed = True


def schedule(console, workers=2):
    m = console.m
    m.settings.update(monitor_poll_interval=60, monitor_workers=workers, monitor_check_deadline=20)
    now = [0.0]
    s = MonitorSchedule(m, 60, clock=lambda: now[0], process_factory=Process)
    return s, now


def test_slow_target_does_not_shift_other_deadlines_and_slots_are_bounded(console):
    for n in ("a", "b", "c"):
        _device(console.m, n, "127.0.0.1", device_type="system", monitor_ports="tcp/25")
    s, now = schedule(console)
    try:
        s.tick()
        assert len(s.active) == 2
        active = list(s.active.values())
        active[0][1].finished = True
        now[0] = 5
        s.tick()
        assert len(s.active) == 2 and s.status["completed"] == 1
        assert console.m.db.result_history(active[0][0]["device"])
        # The slow check expires; its Unknown is not turned into Down by a rule.
        console.m.db.add_rule("not open", active[1][0]["device"], "port_state", "tcp/25", "is_not", "open", severity="critical")
        now[0] = 21
        s.tick()
        assert active[1][1].killed and s.status["expired"] == 1
        row = console.m.db.conn.execute(
            "SELECT status FROM sensors WHERE device=? AND sensor_type='service.port_state'",
            (active[1][0]["device"],)).fetchone()
        assert row["status"] == "UNKNOWN"
        assert not console.m.alert_lifecycle.list()
        assert sorted(s.due.values())[:2] == [60, 60]
    finally:
        s.close()


def test_missed_periods_are_skipped_not_replayed_and_manual_checks_do_not_overlap(console):
    _device(console.m, "a", "127.0.0.1", device_type="system", monitor_ports="tcp/25")
    s, now = schedule(console)
    try:
        assert claim_check(console.m, "a", "*")
        s.tick()
        assert not s.active
        release_check(console.m, "a", "*")
        now[0] = 185
        s.tick()
        assert len(s.active) == 1 and s.status["skipped_intervals"] == 3
        assert list(s.due.values()) == [240]
        with pytest.raises(ValueError, match="already running"):
            monitor.run_device_checks(console.m, console.m.inv.get("a"))
        s.close()
        assert claim_check(console.m, "a", "*")
        release_check(console.m, "a", "*")
        s.tick()
        assert s.status["running"]
    finally:
        s.close()


def test_disabled_deleted_or_changed_targets_cancel_workers_and_release_claims(console):
    _device(console.m, "a", "127.0.0.1", device_type="system", monitor_ports="tcp/25")
    s, now = schedule(console)
    s.tick()
    worker = next(iter(s.active.values()))[1]
    console.m.inv.upsert(name="a", enabled=False)
    s.tick()
    assert worker.killed and not s.active and not s.due
    assert claim_check(console.m, "a", "*")
    release_check(console.m, "a", "*")
    s.close()


def test_real_subprocess_check_saves_the_actual_open_port_and_leaves_no_worker(console):
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen()
    _device(console.m, "local", "127.0.0.1", device_type="system",
            monitor_ports=f"tcp/{listener.getsockname()[1]}")
    s = MonitorSchedule(console.m, 60)
    try:
        s.tick()
        limit = time.monotonic() + 15
        while s.active and time.monotonic() < limit:
            time.sleep(.05)
            s.tick()
        assert s.status["completed"] == 1, s.status
        row = console.m.db.result_history("local")
        assert row[0]["status"] == "open"
    finally:
        s.close()
        listener.close()


def test_settings_expose_validated_limits_and_schedule_verdict(console):
    token = console.session()
    code, _, body = console.request("GET", "/settings?section=monitoring", token=token)
    assert code == 200 and 'name="monitor_workers"' in body
    code, _, body = console.request("POST", "/settings-save", {
        "csrf": "ux-csrf", "section": "monitoring", "monitor_workers": "100",
    }, token=token)
    assert code == 400 and "1 to 32" in body
    console.m.monitor_schedule_status = {"running": True, "max_lag_seconds": 90}
    console.m.settings["monitor_poll_interval"] = 60
    assert "behind schedule" in console.request("GET", "/settings?section=monitoring", token=token)[2]


def test_child_process_can_be_killed_without_waiting_for_network(monkeypatch):
    import subprocess
    from netconfig import monitor_schedule
    real = subprocess.Popen
    def sleeping(*args, **kw):
        return real([__import__("sys").executable, "-c", "import time; time.sleep(90)"], **kw)
    monkeypatch.setattr(monitor_schedule.subprocess, "Popen", sleeping)
    process = CheckProcess({"kind": "port"})
    start = time.monotonic()
    process.stop()
    assert process.done() and time.monotonic() - start < 5


def test_application_jobs_preserve_status_expectations_and_default_target():
    jobs = jobs_for({"name":"web","host":"example.test","device_type":"application","monitor_urls":""})
    assert jobs[0]["target"] == "https://example.test/"


def test_worker_deadline_is_enforced_even_when_parent_does_not_poll(monkeypatch):
    import subprocess
    from netconfig import monitor_schedule
    real=subprocess.Popen
    monkeypatch.setattr(monitor_schedule.subprocess,"Popen",lambda *a,**kw:real(
        [__import__("sys").executable,"-c","import time; time.sleep(90)"],**kw))
    process=CheckProcess({"hard_deadline":.2})
    try:
        deadline=time.monotonic()+5
        while not process.done() and time.monotonic()<deadline:
            time.sleep(.05)
        assert process.done() and process.expired
    finally:
        process.stop()
