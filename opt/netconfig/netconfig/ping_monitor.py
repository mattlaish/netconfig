"""Opt-in ICMP checks; configuration and status reads never contact a device."""

import hashlib
import json
import time

from . import optional_features
from .icmp import target_host


def job_for(dev, profile):
    job = dict(
        device=dev["name"],
        host=dev["host"],
        kind="ping",
        target="icmp",
        packets=profile["packets"],
        interval_seconds=profile["interval_seconds"],
        timeout_ms=profile["timeout_ms"],
    )
    job["key"] = hashlib.sha256(json.dumps(job, sort_keys=True).encode()).hexdigest()
    return job


class PingMonitor:
    def __init__(self, manager):
        self.manager, self.conn = manager, manager.db.conn

    def config(self, device):
        row = self.conn.execute("SELECT * FROM ping_checks WHERE device=?", (device,)).fetchone()
        return (
            dict(row)
            if row
            else dict(device=device, enabled=0, packets=4, interval_seconds=60, timeout_ms=1000)
        )

    def active(self, device):
        if not optional_features.enabled(self.manager, "icmp_checks"):
            return False
        dev = self.manager.inv.get(device)
        if not dev or not dev.get("enabled") or not self.config(device)["enabled"]:
            return False
        from .site_collectors import assigned_devices
        if device not in assigned_devices(self.manager):
            return True
        # Assigned devices are never probed centrally.  Their Ping is active
        # only while the site feature and the current site ownership are active.
        if not optional_features.enabled(self.manager, "site_collectors"):
            return False
        owner = self.conn.execute(
            "SELECT s.enabled FROM site_collectors s "
            "JOIN site_device_assignments a ON a.site=s.site WHERE a.device=?",
            (device,),
        ).fetchone()
        return bool(owner and owner["enabled"])

    def configure(self, device, *, enabled, packets=4, interval_seconds=60, timeout_ms=1000, actor="admin"):
        optional_features.require(self.manager, "icmp_checks")
        dev = self.manager.inv.get(device)
        if not dev:
            raise ValueError("Device not found")
        if type(enabled) is not bool or type(packets) is not int or not 1 <= packets <= 10:
            raise ValueError("Use 1–10 packets per check")
        if type(interval_seconds) is not int or not 10 <= interval_seconds <= 86400:
            raise ValueError("Check interval must be 10–86400 seconds")
        if type(timeout_ms) is not int or not 100 <= timeout_ms <= 5000:
            raise ValueError("Reply timeout must be 100–5000 milliseconds")
        target_host(dev["host"])
        from .site_collectors import assigned_devices

        if enabled and device in assigned_devices(self.manager):
            owner = self.conn.execute(
                "SELECT site FROM site_device_assignments WHERE device=?", (device,)
            ).fetchone()
            if owner:
                from .monitor_schedule import jobs_for

                names = [row["device"] for row in self.conn.execute(
                    "SELECT device FROM site_device_assignments WHERE site=?", (owner["site"],)
                ).fetchall()]
                count = 0
                for name in names:
                    assigned_dev = self.manager.inv.get(name)
                    if not assigned_dev or not assigned_dev.get("enabled"):
                        continue
                    count += len(jobs_for(assigned_dev, central=False))
                    profile_enabled = enabled if name == device else bool(self.config(name)["enabled"])
                    count += int(profile_enabled)
                if count > 500:
                    raise ValueError("A site can own at most 500 combined service and Ping checks.")
        from .storage_transactions import write_transaction
        from .ping_observers import revoke_device
        with write_transaction(self.conn):
            before = self.config(device)
            if (bool(before['enabled']),before['packets'],before['interval_seconds'],before['timeout_ms']) != (enabled,packets,interval_seconds,timeout_ms):
                revoke_device(self.conn,device)
            self.conn.execute(
                "INSERT INTO ping_checks(device,enabled,packets,interval_seconds,timeout_ms) VALUES(?,?,?,?,?) "
                "ON CONFLICT(device) DO UPDATE SET enabled=excluded.enabled,packets=excluded.packets,"
                "interval_seconds=excluded.interval_seconds,timeout_ms=excluded.timeout_ms",
                (device, int(enabled), packets, interval_seconds, timeout_ms),
            )
            self.conn.commit()
            # A saved setup is not a new measurement, even if the target is unchanged.
            self.pause(device)
            self.manager.db.audit(
                actor,
                "ping.configure",
                device,
                f"enabled={enabled}; packets={packets}; interval={interval_seconds}; timeout_ms={timeout_ms}",
            )
        return self.config(device)

    def jobs(self):
        if not optional_features.enabled(self.manager, "icmp_checks"):
            return []
        from .site_collectors import assigned_devices

        remote = assigned_devices(self.manager)
        profiles = {
            r["device"]: dict(r)
            for r in self.conn.execute("SELECT * FROM ping_checks WHERE enabled=1").fetchall()
        }
        return [
            job_for(dev, profiles[dev["name"]])
            for dev in self.manager.inv.all(only_enabled=True)
            if dev["name"] in profiles and dev["name"] not in remote
        ]

    def current(self, device, now=None):
        item = self.manager.channels.for_device(device)
        if not self.active(device):
            return dict(state="paused", observed_at=item["observed_at"] if item else 0, item=item)
        now = time.time() if now is None else now
        profile = self.config(device)
        dev = self.manager.inv.get(device)
        job = job_for(dev, profile)
        from .site_collectors import assigned_devices

        remote = device in assigned_devices(self.manager)
        if not remote:
            from .stop_checks import presentation
            held=presentation(self.manager,device,item["observed_at"] if item else 0,now,key=job["key"])
            if held:
                return dict(state=held, observed_at=item["observed_at"] if item else 0,item=item)
        if remote:
            owner = self.conn.execute(
                "SELECT s.site,s.enabled,s.generation,s.instance,s.heartbeat FROM site_collectors s "
                "JOIN site_device_assignments a ON a.site=s.site WHERE a.device=?",
                (device,),
            ).fetchone()
            if not owner or not owner["enabled"]:
                return dict(state="paused", observed_at=item["observed_at"] if item else 0, item=item)
            from .site_stop_checks import current_gate
            gate = current_gate(self.manager, device, item["observed_at"] if item else 0, now)
            if gate:
                return dict(state=gate["state"], observed_at=item["observed_at"] if item else 0,
                            item=item, reason=gate["reason"])
            expected_source = (
                f"site:{owner['site']}:{owner['generation']}:{owner['instance']}"
            )
            # The collector lease is refreshed independently of Ping cadence.
            # A daily Ping profile must not become Unknown after two minutes
            # while its site agent is still renewing its 120-second lease.
            site_alive = 0 <= now - float(owner["heartbeat"] or 0) <= 120
            freshness = max(30, profile["interval_seconds"] * 3)
        else:
            expected_source = str(getattr(self.manager, "cluster_owner_id", "controller"))[:256]
            freshness = max(30, profile["interval_seconds"] * 3)
            site_alive = True
        fresh = (
            item
            and site_alive
            and item["result_revision"] == item["revision"]
            and item["context_key"] == job["key"]
            and (not remote or item.get("source_key") == expected_source)
            and 0 <= now - item["observed_at"] <= freshness
        )
        if not fresh:
            state = "unknown"
        elif item["values"].get("reachable") is True:
            state = "up"
        elif item["values"].get("reachable") is False:
            state = "down"
        else:
            state = "unknown"
        return dict(state=state, observed_at=item["observed_at"] if item else 0, item=item)

    def run_now(self, device):
        if getattr(self.manager.db,"dialect","sqlite")=="postgres":
            # The manual claim cannot substitute for poller leadership. Do
            # not start an unqualified worker whose result cannot publish.
            raise ValueError("Central manual Ping requires local SQLite until PostgreSQL authority is qualified.")
        from .monitor_schedule import CheckProcess, claim_check, release_check, MonitorSchedule, worker_job
        from .site_collectors import assigned_devices

        if device in assigned_devices(self.manager):
            raise ValueError(
                "This device is assigned to a site collector. Ping runs from that collector on its saved schedule."
            )

        job = next((j for j in self.jobs() if j["device"] == device), None)
        if job is None:
            raise ValueError("Enable Ping for this device first")
        if not self.manager.scheduler_leader("monitor-manual"):
            raise ValueError("This node is not the active monitoring controller")
        from .stop_checks import active
        if active(self.manager, device,key=job["key"]):
            raise ValueError("Central Ping/Service Stop-check hold is active.")
        if not claim_check(self.manager, device, "*",admission_key=job["key"]):
            raise ValueError("A check is already running for this device")
        process = None
        try:
            process = CheckProcess(worker_job(self.manager,{**job, "hard_deadline": 35},"*"))
            end = time.monotonic() + 36
            while not process.done() and time.monotonic() < end:
                time.sleep(0.05)
            # Reuse assignment validation without replacing live scheduling diagnostics.
            schedule = MonitorSchedule(self.manager, 60, publish_status=False)
            if not process.done() or getattr(process, "expired", False):
                process.stop()
                from .icmp import unknown

                schedule._save(job, [unknown("Ping exceeded its execution deadline; result is unknown.")])
            else:
                schedule._save(job, process.result())
            return self.current(device)
        finally:
            if process:
                process.stop()
            release_check(self.manager, device, "*")

    def pause(self, device=None):
        """Stop a condition without claiming an unobserved recovery."""
        clause, args = (" AND device=?", (device,)) if device else ("", ())
        self.conn.execute(
            "UPDATE channel_sensors SET status='UNKNOWN',result_revision='',"
            "message='Ping monitoring paused' WHERE sensor_type='network.ping'" + clause,
            args,
        )
        self.conn.execute("DELETE FROM channel_conditions WHERE sensor_id IN "
                          "(SELECT id FROM channel_sensors WHERE sensor_type='network.ping'"+clause+")",args)
        self.conn.execute(
            "UPDATE sensors SET status='UNKNOWN',message='Ping monitoring paused' "
            "WHERE sensor_type='network.ping'" + clause,
            args,
        )
        self.conn.execute(
            "UPDATE operational_alerts SET state='RESOLVED',resolved_ts=?,"
            "resolved_by='monitor-disabled',resolution_note='Monitoring disabled; recovery was not observed' "
            "WHERE correlation_key LIKE ? AND state IN ('OPEN','ACKNOWLEDGED')" + clause,
            (time.time(), "sensor:network.ping|%", *args),
        )
        self.conn.commit()
