"""Deadline-based target scheduling with bounded isolated network workers."""
from __future__ import annotations

import hashlib
import json
import math
import os
import subprocess
import sys
import time
import threading

from . import appmon, monitor, portmon



_CLAIM_INIT = threading.Lock()


def _claims(manager):
    with _CLAIM_INIT:
        if not hasattr(manager, "_monitor_claims"):
            manager._monitor_claims = (threading.Lock(), set())
    return manager._monitor_claims


def claim_check(manager, device, key):
    lock, claims = _claims(manager)
    with lock:
        if any(d == device and (k == "*" or key == "*" or k == key) for d, k in claims):
            return False
        claims.add((device, key))
        return True


def release_check(manager, device, key):
    lock, claims = _claims(manager)
    with lock:
        claims.discard((device, key))


def jobs_for(dev):
    types = monitor._types(dev)
    common = {"device": dev["name"], "host": dev["host"]}
    jobs = []
    if "system" in types:
        for proto, port in portmon.parse_ports(dev.get("monitor_ports")):
            jobs.append({**common, "kind": "port", "proto": proto, "port": port,
                         "target": f"{proto}/{port}", "timeout": 1.5})
    if "application" in types:
        for url, expected in appmon.parse_targets(dev.get("monitor_urls"), dev["host"]):
            if len(url) > 4096:
                continue
            jobs.append({**common, "kind": "http", "target": url,
                         "expected": expected, "timeout": 5.0})
    for job in jobs:
        job["key"] = hashlib.sha256(json.dumps(job, sort_keys=True).encode()).hexdigest()
    return jobs


class CheckProcess:
    def __init__(self, job):
        env = dict(os.environ)
        env["PYTHONPATH"] = os.path.dirname(os.path.dirname(__file__)) + os.pathsep + env.get("PYTHONPATH", "")
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        self.process = subprocess.Popen(
            [sys.executable, "-B", "-m", "netconfig.monitor_worker"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            env=env, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        try:
            self.process.stdin.write(json.dumps(job).encode("utf-8"))
            self.process.stdin.close()
            self.process.stdin = None
            self.expired=False
            self.timer=threading.Timer(float(job.get("hard_deadline") or 20),self._expire)
            self.timer.daemon=True
            self.timer.start()
        except Exception:
            self.stop()
            raise

    def _expire(self):
        if self.process.poll() is None:
            self.expired=True
            try:
                self.process.kill()
            except OSError:
                pass

    def done(self):
        return self.process.poll() is not None

    def result(self):
        self.timer.cancel()
        body, _ = self.process.communicate(timeout=1)
        if self.process.returncode or len(body) > 16000:
            raise ValueError("Network worker did not return a valid result")
        rows = json.loads(body)
        if not isinstance(rows, list) or not rows or len(rows) > 2:
            raise ValueError("Invalid network result")
        return rows

    def stop(self):
        if hasattr(self,"timer"):
            self.timer.cancel()
        if self.process.poll() is None:
            self.process.kill()
        self.process.communicate(timeout=2)


class MonitorSchedule:
    def __init__(self, manager, interval, *, clock=time.monotonic, process_factory=CheckProcess):
        self.manager, self.interval = manager, max(1, int(interval))
        self.clock, self.process_factory = clock, process_factory
        self.due, self.active = {}, {}
        self.status = {"running": True, "inflight": 0, "due": 0, "completed": 0,
                       "failed": 0, "expired": 0, "skipped_intervals": 0,
                       "last_success": None, "max_lag_seconds": 0.0, "errors": {}}
        manager.monitor_schedule_status = self.status

    def _settings(self):
        workers = max(1, min(32, int(self.manager.settings.get("monitor_workers") or 8)))
        deadline = max(5, min(120, int(self.manager.settings.get("monitor_check_deadline") or 20)))
        return workers, deadline

    def _save(self, job, rows):
        dev = self.manager.inv.get(job["device"])
        if not dev or not dev.get("enabled"):
            return
        from .site_collectors import assigned_devices
        if dev["name"] in assigned_devices(self.manager) or job["key"] not in {j["key"] for j in jobs_for(dev)}:
            return
        for row in rows:
            if row.get("target") != job["target"] or row.get("kind") not in (
                    {"port"} if job["kind"] == "port" else {"http", "tls"}):
                raise ValueError("Network result does not match its assignment")
        # All network work is finished. Only this scheduler thread writes results.
        for row in rows:
            self.manager.db.record_result(dev["name"], row["kind"], row["target"],
                                          row["status"], row.get("value"),
                                          detail=monitor.safe_check_detail(row.get("detail") or ""))
        monitor.normalize_results(self.manager, dev, rows)

    def _failure(self, job, message):
        self.status["failed"] += 1
        # One diagnostic per device, bounded independently of persisted history.
        errors = self.status["errors"]
        if len(errors) >= 100 and job["device"] not in errors:
            errors.pop(next(iter(errors)))
        errors[job["device"]] = {"message": message, "at": time.time()}
        self._save(job, [{"kind": job["kind"], "target": job["target"],
                         "status": "unknown", "value": None, "detail": message}])

    def tick(self):
        now = self.clock()
        self.status["running"] = True
        self.interval = max(1, int(self.manager.settings.get("monitor_poll_interval") or self.interval))
        workers, deadline = self._settings()
        from .site_collectors import assigned_devices
        remote=assigned_devices(self.manager)
        current = {job["key"]: job for dev in self.manager.inv.all(only_enabled=True) if dev["name"] not in remote
                   for job in jobs_for(dev)}
        for key in list(self.due):
            if key not in current:
                self.due.pop(key)
        for key, (job, process, started) in list(self.active.items()):
            try:
                if key not in current:
                    process.stop()
                elif getattr(process,"expired",False):
                    process.stop()
                    self.status["expired"]+=1
                    self._failure(job,"Check exceeded its execution deadline; result is unknown.")
                elif process.done():
                    self._save(job, process.result())
                    self.status["completed"] += 1
                    self.status["last_success"] = time.time()
                    self.status["errors"].pop(job["device"], None)
                elif now - started >= deadline:
                    process.stop()
                    self.status["expired"] += 1
                    self._failure(job, "Check exceeded its execution deadline; result is unknown.")
                else:
                    continue
            except Exception:
                self._failure(job, "Check failed before a valid result could be saved.")
            finally:
                # A running process retains its slot; no hidden executor backlog.
                if process.done():
                    self.active.pop(key, None)
                    release_check(self.manager, job["device"], key)
        for key in current:
            self.due.setdefault(key, now)
        waiting = sorted((when, key) for key, when in self.due.items()
                         if when <= now and key not in self.active)
        self.status["due"] = len(waiting)
        self.status["max_lag_seconds"] = max((now - when for when, _ in waiting), default=0.0)
        for when, key in waiting[:max(0, workers - len(self.active))]:
            job = current[key]
            if not claim_check(self.manager, job["device"], key):
                continue
            # Advance to the next future deadline. Never replay missed intervals.
            steps = max(1, int(math.floor((now - when) / self.interval)) + 1)
            self.due[key] = when + steps * self.interval
            self.status["skipped_intervals"] += steps - 1
            try:
                self.active[key] = (job, self.process_factory({**job,"hard_deadline":deadline}), now)
            except Exception:
                release_check(self.manager, job["device"], key)
                self._failure(job, "Network worker could not be started.")
        self.status["inflight"] = len(self.active)
        return self.status

    def close(self):
        for key, (job, process, _) in list(self.active.items()):
            try:
                process.stop()
            finally:
                release_check(self.manager, job["device"], key)
        self.active.clear()
        self.status.update(running=False, inflight=0, due=0)


def poller(manager, interval, stop):
    schedule = MonitorSchedule(manager, interval)
    try:
        while not stop.is_set():
            try:
                enabled = int(manager.settings.get("monitor_poll_interval") or 0) > 0
                if enabled and manager.scheduler_leader("monitor-poller"):
                    schedule.tick()
                else:
                    schedule.close()
            except Exception:
                schedule.status["errors"]["scheduler"] = {
                    "message": "Monitoring scheduling failed; review service diagnostics.",
                    "at": time.time()}
            stop.wait(0.25 if schedule.active else 1.0)
    finally:
        schedule.close()
