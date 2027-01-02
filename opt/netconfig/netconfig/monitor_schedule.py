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
import tempfile

from . import appmon, monitor, portmon



_CLAIM_INIT = threading.Lock()
_TREE_KILL_POPEN = subprocess.Popen


def _claims(manager):
    with _CLAIM_INIT:
        if not hasattr(manager, "_monitor_claims"):
            manager._monitor_claims = (threading.Lock(), set())
    return manager._monitor_claims


def _require_node_authority(manager, generation):
    # Real Managers carry cluster identity; lightweight protocol fixtures
    # may omit it. Do not reacquire a node identity while publishing work.
    if not hasattr(manager,"cluster_node_id"):
        return
    db=manager.db
    db.require_advisory_generation(manager.cluster_identity_lock,generation)
    if db.conn._transaction_depth:
        # Prevent a concurrent drain/instance replacement from crossing the
        # final publication check before the owning transaction commits.
        node=db.conn.execute("SELECT state,instance_id FROM cluster_nodes WHERE node_id=? FOR SHARE",(manager.cluster_node_id,)).fetchone()
    else:
        node=db.get_cluster_node(manager.cluster_node_id)
    if (not node or node.get("state")!="ACTIVE"
            or node.get("instance_id")!=manager.cluster_instance_id):
        raise RuntimeError("PostgreSQL monitor node authority changed; discard stale work")
    db.require_advisory_generation(manager.cluster_identity_lock,generation)


def claim_check(manager, device, key, *, admission_key=None):
    lock, claims = _claims(manager)
    with lock:
        from .stop_checks import active
        from . import monitor_claims
        db=manager.db
        postgres=getattr(db,"dialect","sqlite")=="postgres"
        if postgres:
            # Same-process recovery only: retire a retained claim after all
            # exact process handles confirm exit. Never adopt old results.
            for (d,k),workers in list(getattr(manager,"_monitor_undrained",{}).items()):
                if d==device and all(process.done() for process in workers):
                    _release_check_locked(manager,d,k,claims)
        if any(d == device and (k == "*" or key == "*" or k == key) for d, k in claims):
            return False
        fds=monitor_claims.acquire(manager,device,key)
        if fds is None:
            return False
        receipt=None
        accepted=False
        try:
            # PG conservatively serializes even different targets for one
            # device; never reuse a session-scoped claim for another caller.
            if postgres:
                receipt=db.acquire_monitor_device(device)
                if receipt is None:
                    return False
            # Recheck after taking the interprocess lock.
            if active(manager, device, key=key if admission_key is None else admission_key):
                return False
            if not hasattr(manager,"_monitor_file_claims"):
                manager._monitor_file_claims={}
            if not hasattr(manager,"_monitor_pg_claims"):
                manager._monitor_pg_claims={}
            manager._monitor_file_claims[(device,key)]=fds
            if receipt is not None:
                with db.conn.lock:
                    db.require_monitor_device(receipt)
                    _require_node_authority(manager,receipt[1])
                    manager._monitor_pg_claims[(device,key)]=receipt
            claims.add((device, key))
            accepted=True
            return True
        finally:
            if not accepted:
                getattr(manager,"_monitor_file_claims",{}).pop((device,key),None)
                try:
                    if receipt is not None:
                        db.release_monitor_device(receipt)
                finally:
                    monitor_claims.release(fds)


def release_check(manager, device, key):
    lock, claims = _claims(manager)
    with lock:
        _release_check_locked(manager,device,key,claims)


def _release_check_locked(manager,device,key,claims):
    from .monitor_claims import release
    db=manager.db
    if getattr(db,"dialect","sqlite")=="postgres":
        pending=getattr(manager,"_monitor_undrained",{})
        workers=pending.get((device,key),())
        if any(not process.done() for process in workers):
            raise RuntimeError("PostgreSQL manual worker drain incomplete; claim retained")
        pending.pop((device,key),None)
    try:
        if getattr(db,"dialect","sqlite")=="postgres":
            with db.conn.lock:
                receipts=getattr(manager,"_monitor_pg_claims",{})
                receipt=receipts.pop((device,key),None)
                if receipt is not None:
                    db.release_monitor_device(receipt)
    finally:
        # The DB retains ambiguous session-lock custody. The local file
        # claim must not survive an already drained worker indefinitely.
        claims.discard((device, key))
        release(getattr(manager,"_monitor_file_claims",{}).pop((device,key),()))

def require_work_claim(manager, device, key):
    """Recheck the exact already-admitted PG work; never reacquire on save."""
    db=manager.db
    if getattr(db,"dialect","sqlite")!="postgres":
        return
    with db.conn.lock:
        receipt=getattr(manager,"_monitor_pg_claims",{}).get((device,key))
        if receipt is None:
            raise RuntimeError("PostgreSQL monitor work ownership changed; discard stale work")
        db.require_monitor_device(receipt)
        _require_node_authority(manager,receipt[1])


def worker_job(manager,job,claim_key):
    """Private in-process launch metadata, stripped before worker JSON."""
    require_work_claim(manager,job["device"],claim_key)
    fds=getattr(manager,"_monitor_file_claims",{}).get((job["device"],claim_key),())
    return dict(job,_local_claim_fds=fds) if fds else job


def jobs_for(dev, *, central=True):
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
    if central and "system" in types:
        from .dns_adapter import configured
        for (_, target), expected in configured(dev).items():
            jobs.append({**common, "kind":"dns", "target":target,
                         "expected":expected, "timeout":5.0})
    if central and "system" in types:
        from .ntp_adapter import configured as ntp_configured
        for (_,target),expected in ntp_configured(dev).items():
            jobs.append({**common,"kind":"ntp","target":target,"expected":expected,"timeout":3.0})
    if central and "system" in types:
        from .sql_health_adapter import configured as sql_configured
        for (_,target),expected in sql_configured(dev).items():
            jobs.append({**common,"kind":"sql_health","target":target,"expected":expected,"timeout":3.0})
    if central and "system" in types:
        from .vcenter_adapter import configured as vc_configured
        for (_,target),expected in vc_configured(dev).items():
            jobs.append({**common,"kind":"vcenter","target":target,"expected":expected,"timeout":3.0})
    if central and "system" in types:
        from .hyperv_adapter import configured as hv_configured
        for (_,target),expected in hv_configured(dev).items():
            jobs.append({**common,"kind":"hyperv","target":target,"expected":expected,"timeout":3.0})
    if central and "system" in types:
        from .azure_health_adapter import configured as az_configured
        for (_,target),expected in az_configured(dev).items():
            jobs.append({**common,"kind":"azure_health","target":target,"expected":expected,"timeout":3.0})
    if central and "system" in types:
        from .cloud_read_adapter import configured as cloud_configured
        for (_,target),expected in cloud_configured(dev).items():
            jobs.append({**common,"kind":"cloud_read","target":target,"expected":expected,"timeout":3.0})
    if central and "system" in types:
        from .mail_adapter import configured as mail_configured, TIMEOUT as MAIL_TIMEOUT
        for (_,target),expected in mail_configured(dev).items():
            jobs.append({**common,"kind":"mail","target":target,"expected":expected,"timeout":MAIL_TIMEOUT})
    if central and "system" in types:
        from .ldap_adapter import configured as ldap_configured, TIMEOUT as LDAP_TIMEOUT
        for (_,target),expected in ldap_configured(dev).items():
            jobs.append({**common,"kind":"ldap","target":target,"expected":expected,"timeout":LDAP_TIMEOUT})
    if central and "system" in types:
        from .script_adapter import configured as script_configured, TIMEOUT as SCRIPT_TIMEOUT
        for (_,target),expected in script_configured(dev).items():
            jobs.append({**common,"kind":"script","target":target,"expected":expected,"timeout":SCRIPT_TIMEOUT})
    if central and "system" in types:
        from .k8s_adapter import configured as k8s_configured, TIMEOUT as K8S_TIMEOUT
        for (_,target),expected in k8s_configured(dev).items():
            jobs.append({**common,"kind":"k8s","target":target,"expected":expected,"timeout":3*K8S_TIMEOUT})
    if central and "system" in types:
        from .radius_adapter import configured as radius_configured, TIMEOUT as RADIUS_TIMEOUT
        for (_,target),expected in radius_configured(dev).items():
            jobs.append({**common,"kind":"radius","target":target,"expected":expected,"timeout":RADIUS_TIMEOUT})
    if central and "system" in types:
        from .http_content_adapter import configured as http_content_configured, TIMEOUT as HTTP_CONTENT_TIMEOUT
        for (_,target),expected in http_content_configured(dev).items():
            jobs.append({**common,"kind":"http_content","target":target,"expected":expected,"timeout":HTTP_CONTENT_TIMEOUT})
    for job in jobs:
        job["key"] = hashlib.sha256(json.dumps(job, sort_keys=True).encode()).hexdigest()
    return jobs


class CheckProcess:
    def __init__(self, job, *, cloud_material=None):
        job=dict(job)
        fds=job.pop("_local_claim_fds",())
        job.pop("manual_intent",None)
        job.pop("manual_seq",None)
        env = dict(os.environ)
        env.pop("NETCONFIG_LOCAL_WORKER_DEADLINE",None)
        if fds and sys.platform.startswith("linux"):
            local_deadline=float(job.get("hard_deadline") or 20)
            if not math.isfinite(local_deadline) or not 0<local_deadline<=120:
                raise ValueError("Invalid local worker deadline")
            local_expires=time.monotonic()+local_deadline
            env["NETCONFIG_LOCAL_WORKER_DEADLINE"]=str(local_expires)
        else:
            local_expires=None
        from .cloud_read_adapter import ENV
        env.pop(ENV,None)
        if job.get("kind") in {"cloud_read","azure_health"} and cloud_material is not None:
            env[ENV]=cloud_material
        from .vcenter_adapter import isolate_worker_env
        isolate_worker_env(env, job)
        from .azure_health_adapter import isolate_worker_env as isolate_azure_env
        isolate_azure_env(env, job)
        env["PYTHONPATH"] = os.path.dirname(os.path.dirname(__file__)) + os.pathsep + env.get("PYTHONPATH", "")
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        # SNMP snapshots may exceed an OS pipe buffer before the child exits.
        # Use an anonymous bounded-by-worker output file only for this new path.
        self._result_limit = 512 * 1024 if job.get("kind") == "snmp" and job.get("chunked") else 16000
        self._snapshot_output = tempfile.TemporaryFile() if job.get("kind") == "snmp" else None
        try:
            self.process = subprocess.Popen(
                [sys.executable, "-B", "-m", "netconfig.monitor_worker"],
                stdin=subprocess.PIPE, stdout=self._snapshot_output if self._snapshot_output is not None else subprocess.PIPE,
                stderr=subprocess.DEVNULL, env=env, start_new_session=os.name != "nt",
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                **({"pass_fds":fds} if fds else {}))
        except Exception:
            self._close_snapshot_output()
            raise
        try:
            self.process.stdin.write(json.dumps(job).encode("utf-8"))
            self.process.stdin.close()
            self.process.stdin = None
            self.expired=False
            delay=(max(0,local_expires-time.monotonic()) if local_expires is not None
                   else float(job.get("hard_deadline") or 20))
            self.timer=threading.Timer(delay,self._expire)
            self.timer.daemon=True
            self.timer.start()
        except Exception:
            self.stop()
            raise

    def _expire(self):
        if self.process.poll() is None:
            self.expired=True
            try:
                self._kill()
            except OSError:
                pass

    def _kill(self):
        if os.name != "nt":
            import signal
            try:
                os.killpg(self.process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        else:
            # Kill both the isolated worker and its bounded ping subprocess.
            helper = _TREE_KILL_POPEN(["taskkill", "/PID", str(self.process.pid), "/T", "/F"],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                     creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            try:
                helper.wait(timeout=1)
            except subprocess.TimeoutExpired:
                helper.kill()
                helper.wait(timeout=1)
            finally:
                if self.process.poll() is None:
                    self.process.kill()

    def done(self):
        return self.process.poll() is not None

    def result(self):
        self.timer.cancel()
        try:
            body, _ = self.process.communicate(timeout=1)
            if self._snapshot_output is not None:
                self._snapshot_output.seek(0)
                body = self._snapshot_output.read(self._result_limit + 1)
        finally:
            self._close_snapshot_output()
        if self.process.returncode or len(body) > self._result_limit:
            raise ValueError("Network worker did not return a valid result")
        rows = json.loads(body)
        if not isinstance(rows, list) or not rows or len(rows) > 2:
            raise ValueError("Invalid network result")
        return rows

    def _close_snapshot_output(self):
        if self._snapshot_output is not None:
            self._snapshot_output.close()
            self._snapshot_output = None

    def stop(self):
        if hasattr(self,"timer"):
            self.timer.cancel()
        try:
            if self.process.poll() is None:
                self._kill()
            self.process.communicate(timeout=2)
        finally:
            self._close_snapshot_output()


def manual_service_checks(manager, dev, kind):
    """Run saved central port/HTTP targets with existing Worker custody.

    Caller already owns the device-wide claim. Keep bounded parallel slots;
    no new scheduling authority, no implicit tests of unsaved form targets.
    """
    if kind not in {"port","http"}:
        raise ValueError("Unsupported central manual service kind")
    if (dev["name"],"*") not in _claims(manager)[1]:
        raise ValueError("Manual service execution requires an admitted device claim")
    from .monitor_diagnostics import exception_code
    jobs=[job for job in jobs_for(dev) if job["kind"]==kind]
    workers=max(1,min(32,int(manager.settings.get("monitor_workers") or 8)))
    deadline=max(5,min(120,int(manager.settings.get("monitor_check_deadline") or 20)))
    out=[]
    def failed(job,code):
        return {"kind":job["kind"],"target":job["target"],"status":"unknown","value":None,"detail":code}
    for start in range(0,len(jobs),workers):
        active=[]
        try:
            for job in jobs[start:start+workers]:
                try:
                    launch=worker_job(manager,dict(job,hard_deadline=deadline),"*")
                    expires=time.monotonic()+deadline+1
                    active.append((job,CheckProcess(launch),expires))
                except (OSError,ValueError,TimeoutError) as exc:
                    out.append(failed(job,exception_code(exc)))
            next_authority_check=0.0
            while active:
                if time.monotonic() >= next_authority_check:
                    require_work_claim(manager,dev["name"],"*")
                    next_authority_check=time.monotonic()+0.25
                for item in list(active):
                    job,process,expires=item
                    if not process.done() and time.monotonic()<expires:
                        continue
                    complete=False
                    try:
                        if not process.done() or process.expired:
                            raise TimeoutError("Manual service worker deadline")
                        require_work_claim(manager,dev["name"],"*")
                        rows=process.result()
                        require_work_claim(manager,dev["name"],"*")
                        if not isinstance(rows,list) or any(not isinstance(row,dict) for row in rows):
                            raise ValueError("Invalid manual worker result")
                        kinds=[row.get("kind") for row in rows]
                        if (not rows or any(not isinstance(k,str) for k in kinds)
                                or kinds[0]!=kind or len(kinds)!=len(set(kinds))
                                or any(row.get("target")!=job["target"] or row.get("kind") not in
                                       ({"port"} if kind=="port" else {"http","tls"}) for row in rows)):
                            raise ValueError("Manual service worker identity mismatch")
                        if kind=="port" and rows[0].get("status")=="open|filtered":
                            rows[0]["detail"]=f'{job["target"]}: no UDP reply; the port may be open or filtered. Use an application-level check to confirm.'
                        out.extend(rows)
                        complete=True
                    except (OSError,ValueError,TimeoutError,subprocess.TimeoutExpired) as exc:
                        out.append(failed(job,"NETWORK_TIMEOUT" if isinstance(exc,subprocess.TimeoutExpired) else exception_code(exc)))
                    finally:
                        if not complete:
                            process.stop()
                            if getattr(manager.db,"dialect","sqlite")=="postgres" and not process.done():
                                raise RuntimeError("PostgreSQL manual worker drain not confirmed")
                        active.remove(item)
                if active:
                    time.sleep(.02)
        finally:
            if getattr(manager.db,"dialect","sqlite")=="postgres":
                undrained=[]
                for _,process,_ in active:
                    try:
                        process.stop()
                        if not process.done():
                            undrained.append(process)
                    except Exception:
                        undrained.append(process)
                if undrained:
                    lock,_=_claims(manager)
                    with lock:
                        if not hasattr(manager,"_monitor_undrained"):
                            manager._monitor_undrained={}
                        manager._monitor_undrained[(dev["name"],"*")]=tuple(undrained)
                    raise RuntimeError("PostgreSQL manual worker drain incomplete; claim retained")
            else:
                for _,process,_ in active:
                    process.stop()
    # Stable existing kind/target order independent of completion time.
    order={job["target"]:i for i,job in enumerate(jobs)}
    return sorted(out,key=lambda row:(order[row["target"]],row["kind"]!="http"))


MAX_TICK_SAVE_ATTEMPTS = 8


class MonitorSchedule:
    def __init__(self, manager, interval, *, clock=time.monotonic, process_factory=CheckProcess, publish_status=True):
        self.manager, self.interval = manager, max(1, int(interval))
        self.clock, self.process_factory = clock, process_factory
        self.due, self.active = {}, {}
        self.ready_at = {}
        self.cadence = {}
        self.quota_retry = {}  # monotonic deadline; original due time stays intact
        self._policy_time_observation = None
        self._pg_generation = None
        self.status = {"running": True, "inflight": 0, "due": 0, "completed": 0,
                       "failed": 0, "expired": 0, "skipped_intervals": 0, "unchanged": 0,
                       "last_success": None, "max_lag_seconds": 0.0, "errors": {},
                       "save_attempts": 0, "deferred_saves": 0, "quota_waiting": {}}
        if publish_status:
            manager.monitor_schedule_status = self.status

    def _settings(self):
        workers = max(1, min(32, int(self.manager.settings.get("monitor_workers") or 8)))
        deadline = max(5, min(120, int(self.manager.settings.get("monitor_check_deadline") or 20)))
        return workers, deadline

    def bind_postgres_leadership(self):
        """Called only after the existing singleton poller acquired leadership."""
        db = self.manager.db
        if getattr(db, "dialect", "sqlite") != "postgres":
            return
        with db.conn.lock:
            generation = db.conn.session_generation
            db.require_advisory_generation("netconfig:scheduler:monitor-poller", generation)
            if self._pg_generation != generation:
                # Never adopt work launched by a previous database session.
                self.close()
                self._pg_generation = generation

    def _require_postgres_leadership(self):
        db = self.manager.db
        if getattr(db, "dialect", "sqlite") == "postgres":
            db.require_advisory_generation("netconfig:scheduler:monitor-poller", self._pg_generation)

    def _save(self, job, rows):
        db = self.manager.db
        if getattr(db, "dialect", "sqlite") == "postgres":
            # One owning transaction: a lost session cannot reconnect and
            # publish stale results, even if another node takes leadership.
            with db.conn.transaction():
                self._require_postgres_leadership()
                saved=self._save_current(job, rows)
                self._require_postgres_leadership()
                if "device" in job and "key" in job:
                    require_work_claim(self.manager,job["device"],job["key"])
                return saved
        return self._save_current(job, rows)

    def save_manual(self, job, rows, claim_key):
        """Save a manual run under its own device claim, not poller leadership.

        On PostgreSQL the claim (cluster-wide device lock plus node authority)
        is re-checked inside the owning transaction before and after writing.
        """
        db = self.manager.db
        if getattr(db, "dialect", "sqlite") == "postgres":
            with db.conn.transaction():
                require_work_claim(self.manager,job["device"],claim_key)
                saved=self._save_current(job, rows, claim_key=claim_key)
                require_work_claim(self.manager,job["device"],claim_key)
                return saved
        return self._save_current(job, rows, claim_key=claim_key)

    def _save_current(self, job, rows, *, claim_key=None):
        require_work_claim(self.manager,job["device"],job["key"] if claim_key is None else claim_key)
        dev = self.manager.inv.get(job["device"])
        if not dev or not dev.get("enabled"):
            return
        incarnation=job.get("_launch_incarnation")
        if incarnation is not None and incarnation!=(dev.get("created"),dev.get("updated")):
            raise ValueError("Monitor device configuration changed since admission; discard result")
        from .site_collectors import assigned_devices
        if job["kind"] == "ping":
            from .ping_monitor import job_for
            available = [job_for(dev,self.manager.ping.config(dev["name"]))] if self.manager.ping.active(dev["name"]) else []
        else:
            available = jobs_for(dev)
        from .service_channels import adapter_backend_allowed
        if not adapter_backend_allowed(self.manager, job["kind"]):
            return
        if dev["name"] in assigned_devices(self.manager) or job["key"] not in {j["key"] for j in available}:
            return
        for row in rows:
            if row.get("target") != job["target"] or row.get("kind") not in (
                    {"ping"} if job["kind"] == "ping" else {job["kind"]} if job["kind"] in {"port","dns","ntp","sql_health","vcenter","hyperv","azure_health","cloud_read","mail","ldap","script","k8s","radius","http_content"} else {"http", "tls"}):
                raise ValueError("Network result does not match its assignment")
        if job["kind"] == "ping":
            if len(rows) != 1 or rows[0].get("status") not in {"up","down","unknown"}:
                raise ValueError("Invalid Ping result")
            from .monitor_persistence import persist_ping
            persist_ping(self.manager, dev, job, rows[0])
            return
        # All network work is finished. Only this scheduler thread writes results.
        if job.get("manual_intent"):
            from .cloud_read_adapter import waiter_identity
            from .storage_transactions import write_transaction
            from contextlib import ExitStack
            with self.manager.db.conn.lock, ExitStack() as stack:
                if job["kind"]=="cloud_read" and self.manager.vault.exists():
                    stack.enter_context(self.manager.vault.guard())
                stack.enter_context(write_transaction(self.manager.db.conn))
                exact=self.manager.inv.get(job["device"])
                if not exact or waiter_identity(job,exact)!=job["manual_intent"]:
                    return False
                monitor.persist_results(self.manager,exact,rows)
        else:
            monitor.persist_results(self.manager, dev, rows)
        return not all(r.get("sample_disposition") in {"unchanged","replayed"} for r in rows)

    def _failure(self, job, message, *, save_unknown=True, observed_at=None, reason_code="WORKER_FAILED"):
        self.status["failed"] += 1
        # One diagnostic per device, bounded independently of persisted history.
        errors = self.status["errors"]
        if len(errors) >= 100 and job["device"] not in errors:
            errors.pop(next(iter(errors)))
        errors[job["device"]] = {"message": message, "at": time.time()}
        if not save_unknown:
            return
        try:
            if job["kind"] == "ping":
                from .icmp import unknown
                self._save(job, [dict(unknown(message), observed_at=observed_at if observed_at is not None else time.time())])
            else:
                self._save(job, [{"kind": job["kind"], "target": job["target"],
                                 "status": "unknown", "value": None, "detail": reason_code,
                                 "observed_at": observed_at if observed_at is not None else time.time()}])
        except Exception:
            errors[job["device"]]["message"] += " Unknown result could not be persisted."

    def tick(self, legacy=True):
        self._require_postgres_leadership()
        now = self.clock()
        self.status["running"] = True
        self.interval = max(1, int(self.manager.settings.get("monitor_poll_interval") or self.interval))
        workers, deadline = self._settings()
        from .site_collectors import assigned_devices
        from .service_channels import adapter_backend_allowed
        remote=assigned_devices(self.manager)
        from .monitor_inheritance import effective_map
        policies = effective_map(self.manager) if legacy else {}
        devices={dev["name"]:dev for dev in self.manager.inv.all(only_enabled=True) if dev["name"] not in remote}
        from .service_cadence import overrides
        target_cadence=overrides(self.manager,devices) if legacy and policies else {}
        current = {job["key"]: dict(job, interval_seconds=target_cadence.get((dev["name"],job["kind"],job["target"]),policies[dev["name"]]["seconds"]))
                   if dev["name"] in policies else job
                   for dev in devices.values()
                   if (dev["name"] not in policies or policies[dev["name"]]["seconds"]>0)
                   for job in (jobs_for(dev) if legacy else [])
                   if adapter_backend_allowed(self.manager, job["kind"])}
        # One explicit Azure resource per configured device, scheduled no faster than 60s.
        for job in current.values():
            if job["kind"] in {"azure_health","cloud_read"}:
                job["interval_seconds"]=max(60,job.get("interval_seconds",self.interval))
        current.update({job["key"]:job for job in self.manager.ping.jobs()})
        from .stop_checks import blocked_keys
        by_device={}
        for key,job in current.items():
            by_device.setdefault(job['device'],[]).append(key)
        held=set()
        for device,keys in by_device.items():
            held.update(blocked_keys(self.manager,device,keys))
        # Independent evidence of this actual scheduler filtering pass. Reporting
        # failure cannot change admission or prevent unrelated checks.
        from . import availability_policy_time as policy_time
        try:
            wall,mono=policy_time.clock()
            self._policy_time_observation=policy_time.capture(self.manager,current,held,self._policy_time_observation,now=wall,monotonic=mono)
            self.status['errors'].pop('policy_time',None)
        except Exception:
            self._policy_time_observation=None
            self.status['errors']['policy_time']={'message':'Observed policy time unavailable; no additional exclusion credit.','at':time.time()}
        current = {key:job for key,job in current.items() if key not in held}
        periodic=set(current)
        manual_keys=set()
        # Durable cloud intents live in the shared database on both backends.
        if adapter_backend_allowed(self.manager,"cloud_read") or adapter_backend_allowed(self.manager,"azure_health"):
            from .cloud_read_adapter import reconcile_waiters, waiter_identity
            manual_jobs={key:job for key,job in reconcile_waiters(self.manager,periodic,now=time.time()).items()
                         if job["device"] in devices and waiter_identity(job,devices[job["device"]])==job["manual_intent"]}
            manual_keys=set(manual_jobs)
            # Preserve an admitted manual-only worker until its result is saved.
            for key,(job,_process,_started) in self.active.items():
                if key in periodic or not job.get("manual_intent"):
                    continue
                dev=devices.get(job["device"])
                if (dev and waiter_identity(job,dev)==job["manual_intent"]
                        and key in {j["key"] for j in jobs_for(dev)}
                        and key not in blocked_keys(self.manager,job["device"],[key])):
                    manual_jobs[key]=job
            for key,job in manual_jobs.items():
                if key not in periodic:
                    current[key]=dict(job,interval_seconds=max(60,self.interval))
        for key in list(self.due):
            if key not in current:
                self.due.pop(key)
                self.cadence.pop(key,None)
                self.quota_retry.pop(key,None)
                self.status["quota_waiting"].pop(key,None)
        for key,job in current.items():
            interval = job.get("interval_seconds", self.interval)
            old_interval = self.cadence.get(key)
            if key in self.due and old_interval is not None and old_interval != interval:
                # Rebase from last scheduled deadline; no extra job or replay.
                self.due[key] = max(now, self.due[key] - old_interval + interval)
            self.cadence[key] = interval
        attempts = 0
        deferred = 0
        for key, (job, process, started) in list(self.active.items()):
            reserved = False
            retain = False
            try:
                try:
                    require_work_claim(self.manager,job["device"],key)
                except Exception:
                    process.stop()
                    self._failure(job,"Monitor work ownership lost; result discarded.",save_unknown=False)
                    continue
                admitted=devices.get(job["device"],{})
                incarnation=job.get("_launch_incarnation")
                if (key not in current or (incarnation is not None and incarnation!=(admitted.get("created"),admitted.get("updated"))) or (job.get("manual_intent") and
                        waiter_identity(job,devices[job["device"]])!=job["manual_intent"])):
                    process.stop()
                    continue
                # Enforce deadlines even when the persistence budget is full.
                if not process.done() and now - started >= deadline:
                    process.expired = True
                    process.stop()
                if not process.done() and not getattr(process, "expired", False):
                    continue
                self.ready_at.setdefault(key, time.time())
                if attempts >= MAX_TICK_SAVE_ATTEMPTS:
                    # Keep the original slot and claim, not a second queue.
                    retain = True
                    deferred += 1
                    continue
                attempts += 1
                reserved = True
                if getattr(process, "expired", False):
                    process.stop()
                    self.status["expired"] += 1
                    self._failure(job, "Check exceeded its execution deadline; result is unknown.",
                                  observed_at=self.ready_at[key],reason_code="NETWORK_TIMEOUT")
                else:
                    rows = process.result()
                    for row in rows:
                        row.setdefault("observed_at", self.ready_at[key])
                    try:
                        saved = self._save(job, rows)
                    except Exception:
                        self._failure(job, "Completed check result was refused or could not be persisted.", save_unknown=False)
                    else:
                        if saved is False:
                            self.status["unchanged"] += 1
                        else:
                            self.status["completed"] += 1
                            self.status["last_success"] = time.time()
                        self.status["errors"].pop(job["device"], None)
            except Exception:
                # An unexpected worker error may use one attempt, never bypass
                # the budget or save Unknown for a removed assignment.
                if not reserved and key in current and attempts < MAX_TICK_SAVE_ATTEMPTS:
                    attempts += 1
                    reserved = True
                self._failure(job, "Check failed before a valid result could be saved.",
                              save_unknown=reserved and key in current,
                              observed_at=self.ready_at.get(key))
            finally:
                if not retain and process.done():
                    self.active.pop(key, None)
                    self.ready_at.pop(key, None)
                    release_check(self.manager, job["device"], key)
        for key in current:
            self.due.setdefault(key, now)
        queued=set()
        if any(job["kind"] in {"cloud_read","azure_health"} for job in current.values()):
            from .cloud_read_adapter import pending_waiter_keys
            queued=pending_waiter_keys(self.manager.db.conn,current,devices,time.time())
        waiting = sorted((min(when,now), key) for key, when in self.due.items()
                         if ((key in periodic and when <= now) or key in queued or key in manual_keys) and key not in self.active)
        self.status["due"] = len(waiting)
        self.status["max_lag_seconds"] = max((now - when for when, _ in waiting), default=0.0)
        # Keep the oldest original due job first, even across multiple periods.
        # Deferred reservations release claims and do not consume worker slots.
        admissions = 0
        for when, key in waiting:
            if len(self.active) >= workers or attempts >= MAX_TICK_SAVE_ATTEMPTS or admissions >= MAX_TICK_SAVE_ATTEMPTS:
                break
            if now < self.quota_retry.get(key, now):
                continue
            job = current[key]
            if key in manual_keys:
                job=dict(job,manual_intent=manual_jobs[key]["manual_intent"],manual_seq=manual_jobs[key]["manual_seq"])
            self._require_postgres_leadership()
            if not claim_check(self.manager, job["device"], key):
                continue
            # Advance to the next future deadline. Never replay missed intervals.
            interval = job.get("interval_seconds",self.interval)
            steps = max(1, int(math.floor((now - when) / interval)) + 1)
            admissions += 1
            try:
                launch_incarnation=None
                if getattr(self.manager.db,"dialect","sqlite")=="postgres":
                    admitted=devices[job["device"]]
                    launch_incarnation=(admitted.get("created"),admitted.get("updated"))
                if job["kind"]=="cloud_read":
                    from .cloud_read_adapter import reserve
                    material=reserve(self.manager,job,scheduled=True)
                    process=self.process_factory(worker_job(self.manager,{**job,"hard_deadline":min(15,deadline)},key),cloud_material=material)
                else:
                    material=None
                    if job["kind"]=="azure_health":
                        from .azure_health_adapter import reserve
                        material=reserve(self.manager,job,scheduled=True)
                    process=self.process_factory(worker_job(self.manager,{**job,"hard_deadline":min(15,deadline) if material is not None else deadline},key),**({'cloud_material':material} if material is not None else {}))
                if launch_incarnation is not None:
                    job=dict(job,_launch_incarnation=launch_incarnation)
                self.active[key] = (job,process,now)
            except Exception as exc:
                from .cloud_read_adapter import BudgetExhausted, ManualIntentGone, cancel_manual_intent
                try:
                    if job.get("manual_intent") and not isinstance(exc,(BudgetExhausted,ManualIntentGone)):
                        cancel_manual_intent(self.manager,job)
                finally:
                    release_check(self.manager, job["device"], key)
                if isinstance(exc, ManualIntentGone):
                    self.quota_retry.pop(key,None)
                    self.status["quota_waiting"].pop(key,None)
                    continue
                if isinstance(exc, BudgetExhausted):
                    wall = time.time()
                    retry = exc.retry_at if exc.retry_at is not None else wall + 15
                    self.quota_retry[key] = now + min(30, max(0.25, retry - wall))
                    from .monitor_diagnostics import REASONS
                    code=getattr(exc,"reason_code","DEFERRED_QUOTA")
                    self.status["quota_waiting"][key] = {
                        "device": job["device"], "target": job["target"], "quality": "not_executed",
                        "reason_code": code, "reason_summary": REASONS[code],
                        "retry_at": retry, "buckets": list(exc.blocked_buckets)}
                    continue
                attempts += 1
                from .monitor_diagnostics import exception_code
                self._failure(job, "Network worker could not be started.",
                              reason_code=exception_code(exc),save_unknown=not job.get("manual_intent"))
            self.quota_retry.pop(key,None)
            self.status["quota_waiting"].pop(key,None)
            # A queued on-demand check may run before the next periodic due
            # time. Do not move that independent deadline or count a missed interval.
            if self.due[key] <= now:
                self.due[key] = when + steps * interval
                self.status["skipped_intervals"] += steps - 1
        self.status.update(save_attempts=attempts, deferred_saves=deferred)
        self.status["inflight"] = len(self.active)
        return self.status

    def close(self):
        failure=None
        postgres=getattr(self.manager.db,"dialect","sqlite")=="postgres"
        for key, (job, process, _) in list(self.active.items()):
            try:
                process.stop()
                if postgres and not process.done():
                    raise RuntimeError("Monitor worker drain not confirmed")
            except Exception as exc:
                if postgres:
                    # Never release an unconfirmed live worker's claim. Keep
                    # trying other slots; no publication while draining.
                    failure=exc
                    continue
                raise
            finally:
                if not postgres:
                    release_check(self.manager,job["device"],key)
            if postgres:
                self.active.pop(key,None)
                self.ready_at.pop(key,None)
                try:
                    release_check(self.manager,job["device"],key)
                except Exception as exc:
                    failure=exc
        if failure is not None:
            self._pg_generation=None
            self.status.update(running=False,inflight=len(self.active),due=0)
            raise RuntimeError("PostgreSQL monitor drain incomplete; work remains unadmitted") from failure
        self.active.clear()
        self.ready_at.clear()
        self.cadence.clear()
        self.quota_retry.clear()
        self.status["quota_waiting"].clear()
        self._policy_time_observation=None
        self._pg_generation=None
        self.status.update(running=False, inflight=0, due=0)


def poller(manager, interval, stop):
    schedule = MonitorSchedule(manager, interval)
    try:
        while not stop.is_set():
            try:
                enabled = int(manager.settings.get("monitor_poll_interval") or 0) > 0
                from .optional_features import enabled as feature_enabled
                observe_snmp = (int(manager.settings.get("snmp_poll_interval") or 0)>0
                                and feature_enabled(manager,"availability_reports"))
                observe_site = (feature_enabled(manager,"site_collectors") and
                                feature_enabled(manager,"availability_reports"))
                # Explicit durable manual work may run with periodic checks off.
                queued_work = (getattr(getattr(manager,"db",None),"dialect",None) in {"sqlite","postgres"}
                               and manager.db.conn.execute("SELECT 1 FROM cloud_budget_waiters LIMIT 1").fetchone() is not None)
                if (enabled or feature_enabled(manager,"icmp_checks") or observe_snmp or observe_site or queued_work or schedule.active) and manager.scheduler_leader("monitor-poller"):
                    schedule.bind_postgres_leadership()
                    if enabled:
                        schedule.tick()
                    else:
                        schedule.tick(legacy=False)
                else:
                    schedule.close()
            except Exception:
                if getattr(manager.db, "dialect", "sqlite") == "postgres":
                    # No Unknown observation for work with unproven ownership.
                    # An incomplete drain retains its slots; a later pass must
                    # complete the drain before bind can admit fresh work.
                    try:
                        schedule.close()
                    except Exception:
                        schedule.status["errors"]["drain"]={"message":"Monitor drain remains unconfirmed; admission refused.","at":time.time()}
                schedule.status["errors"]["scheduler"] = {
                    "message": "Monitoring scheduling failed; review service diagnostics.",
                    "at": time.time()}
            stop.wait(0.25 if schedule.active else 1.0)
    finally:
        schedule.close()
