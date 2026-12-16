"""Scoped read-only site checks, durable ownership and ordered idempotent ingest."""
from __future__ import annotations
from contextlib import contextmanager
import json
import math
import os
import re
import secrets
import time
from . import monitor, site_snmp_controller as snmp_site, site_roster
from .monitor_schedule import jobs_for
from .optional_features import enabled, require
from .restore_fence import pair_hash, pair_current
from .r8_collector_retirement import guarded, admission


@contextmanager
def atomic(manager):
    conn = manager.db.conn
    with conn.transaction():
        yield conn


class Sites:
    def __init__(self, manager):
        self.manager, self.conn = manager, manager.db.conn

    def _ready(self):
        require(self.manager, "site_collectors")
        if getattr(self.manager,"_site_schema_ready",False):
            return
        with snmp_site.write_transaction(self.conn):
            self._create_schema()
        self.manager._site_schema_ready=True
        self.manager._site_tables_present=True

    def _create_schema(self):
        self.conn.execute(
            "CREATE TABLE IF NOT EXISTS site_collectors (site TEXT PRIMARY KEY, label TEXT NOT NULL,"
            "token_hash TEXT NOT NULL, generation TEXT NOT NULL, enabled INTEGER NOT NULL,"
            "instance TEXT NOT NULL DEFAULT '', last_seq BIGINT NOT NULL DEFAULT 0,"
            "heartbeat DOUBLE PRECISION NOT NULL DEFAULT 0, dropped BIGINT NOT NULL DEFAULT 0,"
            "projection TEXT NOT NULL DEFAULT '{}')")
        self.conn.execute(
            "CREATE TABLE IF NOT EXISTS site_device_assignments (device TEXT PRIMARY KEY, site TEXT NOT NULL)")
        snmp_site.ensure_schema(self.conn)
        site_roster.ensure_schema(self.conn)
        if getattr(self.conn,"dialect","sqlite")=="postgres" and os.environ.get("NETCONFIG_SITE04_DB_FENCE")=="1":
            from .site_contract import install_fence
            install_fence(self.manager)
        for row in self.conn.execute("SELECT site FROM site_collectors").fetchall():
            site_roster.capture(self.conn,row["site"],"baseline")
        self.conn.commit()

    def all(self):
        self._ready()
        rows = [dict(r) for r in self.conn.execute(
            "SELECT site,label,generation,enabled,instance,last_seq,heartbeat,dropped,token_hash FROM site_collectors ORDER BY site").fetchall()]
        for row in rows:
            row["devices"] = [r["device"] for r in self.conn.execute(
                "SELECT device FROM site_device_assignments WHERE site=? ORDER BY device", (row["site"],)).fetchall()]
            current = pair_current(self.manager.paths.home, row.pop("token_hash"))
            row["status"] = ("Re-pair required" if not current else "Off" if not row["enabled"] else "Not connected" if not row["heartbeat"] else
                             "Up" if time.time() - row["heartbeat"] < 120 else "Site connection lost")
            try:
                with admission(row["site"]):
                    pass
            except PermissionError:
                row["status"] = "Retirement HOLD"
        return rows

    @guarded(admin=True)
    def configure(self, site, label, devices, actor, active=True):
        self._ready()
        if not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", site):
            raise ValueError("Use a site ID of 1–64 letters, digits, hyphens or underscores.")
        devices = list(dict.fromkeys(devices))
        if not devices or len(devices) > 100:
            raise ValueError("Assign between 1 and 100 devices to this site.")
        token, generation = secrets.token_urlsafe(32), secrets.token_hex(16)
        with snmp_site.write_transaction(self.conn) as conn:
            if len(self.all()) >= 100 and not any(r["site"] == site for r in self.all()):
                raise ValueError("Keep at most 100 sites.")
            check_count = 0
            for name in devices:
                dev = self.manager.inv.get(name)
                if not dev:
                    raise ValueError("Each assigned device must exist: " + name)
                service_jobs = jobs_for(dev, central=False)
                ping_job = self._ping_job(dev)
                snmp_count = (9 if getattr(self.manager.db,"dialect","sqlite")=="sqlite" else 8) if (snmp_site.feature_enabled(self.manager, "site_snmp") and dev.get("snmp_ref") and dev.get("snmp_version") in {"v2c", "v3"}) else 0
                if not service_jobs and not ping_job and not snmp_count:
                    raise ValueError(
                        "Each assigned device needs a TCP/UDP port, application URL, enabled ICMP Ping or explicit SNMP credential: " + name
                    )
                check_count += len(service_jobs) + int(ping_job is not None) + snmp_count
            if check_count > 500:
                raise ValueError("Assign at most 500 combined checks to each site.")
            for name in devices:
                owner = conn.execute("SELECT site FROM site_device_assignments WHERE device=?", (name,)).fetchone()
                if owner and owner["site"] != site:
                    raise ValueError(name + " already belongs to another site.")
            try:
                token_digest = pair_hash(self.manager.paths.home, token)
            except (OSError, RuntimeError):
                raise ValueError("Offline recovery incomplete or unavailable; collector setup refused.") from None
            conn.execute(
                "INSERT INTO site_collectors(site,label,token_hash,generation,enabled) VALUES(?,?,?,?,?) "
                "ON CONFLICT(site) DO UPDATE SET label=excluded.label,token_hash=excluded.token_hash,"
                "generation=excluded.generation,enabled=excluded.enabled,instance='',last_seq=0,heartbeat=0,projection='{}'",
                (site,str(label)[:100],token_digest,generation,int(bool(active))))
            snmp_site.retire_pending(conn,site)
            conn.execute("DELETE FROM site_snmp_assembly WHERE site=?", (site,))
            from .ping_observers import revoke_device
            before = {r['device'] for r in conn.execute('SELECT device FROM site_device_assignments WHERE site=?',(site,)).fetchall()}
            for name in before.symmetric_difference(devices):
                revoke_device(conn,name)
                conn.execute("UPDATE devices SET availability_epoch=? WHERE name=?",(f"{time.time():.9f}:{secrets.token_hex(16)}",name))
                conn.execute("DELETE FROM monitor_service_cadence WHERE sensor_id IN (SELECT id FROM channel_sensors WHERE device=?)",(name,))
                conn.execute("UPDATE maintenance_windows SET cancelled_by='site-authority-change',cancelled_ts=? "
                             "WHERE device=? AND policy_batch<>'' AND cancelled_ts IS NULL",(time.time(),name))
            conn.execute('DELETE FROM ping_observer_grants WHERE site=?',(site,))
            conn.execute("DELETE FROM site_device_assignments WHERE site=?", (site,))
            for name in devices:
                conn.execute("INSERT INTO site_device_assignments(device,site) VALUES(?,?)", (name,site))
            site_roster.capture(conn,site,"configure")
        self.manager.db.audit(actor,"site_setup",site,f"devices={len(devices)};token rotated;read-only port/HTTP/TLS")
        return {"site":site,"generation":generation,"token":token,"enabled":True}

    @guarded(admin=True)
    def set_enabled(self, site, active, actor):
        self._ready()
        with snmp_site.write_transaction(self.conn) as conn:
            conn.execute("UPDATE site_collectors SET enabled=? WHERE site=?", (int(bool(active)),site))
            site_roster.capture(conn,site,"site_enabled")
        self.manager.db.audit(actor,"site_enabled",site,str(bool(active)))

    @guarded(admin=True)
    def stop_preview(self,site,minutes,reason):
        self._ready()
        from .site_stop_checks import preview
        return preview(self.manager,site,minutes,reason)

    @guarded(admin=True)
    def stop_pause(self,site,minutes,reason,review,actor):
        self._ready()
        from .site_stop_checks import pause
        return pause(self.manager,site,minutes,reason,review,actor)

    @guarded(admin=True)
    def stop_resume(self,site,ident,actor):
        self._ready()
        from .site_stop_checks import resume
        return resume(self.manager,site,ident,actor)

    @guarded()
    def authenticate(self, site, token, instance):
        self._ready()
        if not re.fullmatch(r"[a-f0-9]{32}", str(instance)):
            raise ValueError("Invalid collector installation ID.")
        with snmp_site.write_transaction(self.conn) as conn:
            suffix=" FOR UPDATE" if getattr(self.manager.db,"dialect","sqlite")=="postgres" else ""
            row=conn.execute("SELECT * FROM site_collectors WHERE site=?"+suffix,(site,)).fetchone()
            try:
                expected = pair_hash(self.manager.paths.home, token)
            except (OSError, RuntimeError):
                raise PermissionError("Collector access refused during offline recovery.") from None
            if not row or not row["enabled"] or not secrets.compare_digest(
                    row["token_hash"],expected):
                raise PermissionError("Collector access refused.")
            row=dict(row)
            if row["instance"] and row["instance"]!=instance:
                raise PermissionError("This site is already paired with another collector. Rotate setup to replace it.")
            if not row["instance"]:
                conn.execute("UPDATE site_collectors SET instance=? WHERE site=?",(instance,site))
                row["instance"]=instance
        return row

    @guarded()
    def assignment(self, site, token, instance, *, allow_snmp=True, allow_routes=False, allow_route_neighbors=False, allow_route_metrics=False, allow_route_fib=False, allow_fib_resources=False, allow_positive_routes=False, allow_route_metric_resources=False, allow_route_withdrawal=False, allow_route_complete_scope=False, allow_route_neighbor_negative=False, allow_adjacency_lifecycle=False, allow_lldp_cache_stats=False, allow_entity_lifecycle=False, allow_entity_uuid=False, allow_route_large_sample=False, allow_route_legacy_neighbor_negative=False, allow_route_large_pages=False, allow_route_resume_pages=False, allow_nxapi=False, allow_observers=False):
        row = self.authenticate(site,token,instance)
        self.project(site)
        with snmp_site.credential_transaction(self.manager, guarded=allow_snmp) as conn:
            suffix = " FOR UPDATE" if getattr(self.manager.db,"dialect","sqlite")=="postgres" else ""
            state = dict(conn.execute("SELECT * FROM site_collectors WHERE site=?"+suffix,(site,)).fetchone())
            if not pair_current(self.manager.paths.home, state["token_hash"]) or state["generation"] != row["generation"] or not state["enabled"] or state["instance"] != instance:
                raise PermissionError("Collector setup changed or was disabled.")
            from .site_stop_checks import issue
            stopped=issue(self.manager,conn,state)
            if stopped is not None:
                # Do not publish a false empty route admission or retire any
                # scope. Preserve pairing and history; issue zero check work.
                conn.execute("UPDATE site_collectors SET heartbeat=? WHERE site=?",(time.time(),site))
                return {"generation":state["generation"],"jobs":[],"lease_seconds":120,
                        "interval":max(10,int(self.manager.settings.get("monitor_poll_interval") or 60)),
                        "last_seq":state["last_seq"],"stop_check":stopped,
                        "snmp_assignment":{"assigned":0,"state":"not_assigned","reasons":{"site_stop_check":1}}}
            proof=None
            snmp_authorized=False
            if (allow_snmp and snmp_site.feature_enabled(self.manager,"site_snmp")
                    and getattr(self.manager.db,"dialect","sqlite")=="postgres"
                    and snmp_site.has_snmp_devices(self.manager,site)):
                snmp_site.require_authority(self.manager)
                snmp_authorized=True
                proof=snmp_site.authority_proof(self.manager)
            diagnostics = {}
            if not allow_snmp:
                snmp_site.dispatch_note(diagnostics, 'transport_or_capability_unavailable')
            jobs = self._jobs(site, snmp_state=state if allow_snmp else None, include_routes=allow_routes,
                              include_route_neighbors=allow_route_neighbors, diagnostics=diagnostics, allow_nxapi=allow_nxapi and allow_snmp, observer_state=state if allow_observers else None)
            before_capabilities = len(jobs)
            if not allow_positive_routes:
                jobs = {key: j for key, j in jobs.items() if not j.get("positive_route_resources")}
            if not allow_route_legacy_neighbor_negative:
                jobs = {key:j for key,j in jobs.items() if not j.get('route_legacy_neighbor_negative')}
            if not allow_route_resume_pages:
                jobs = {key:j for key,j in jobs.items() if not j.get('route_resume_pages')}
            if not allow_route_large_pages:
                jobs = {key:j for key,j in jobs.items() if not j.get('route_large_pages')}
            if not allow_route_large_sample:
                jobs = {key:j for key,j in jobs.items() if not j.get('route_large_sample')}
            if not allow_entity_uuid:
                jobs = {key:j for key,j in jobs.items() if not j.get('entity_uuid')}
            if not allow_entity_lifecycle:
                jobs = {key:j for key,j in jobs.items() if not j.get('entity_lifecycle')}
            if not allow_lldp_cache_stats:
                jobs = {key:j for key,j in jobs.items() if not j.get('lldp_cache_stats')}
            if not allow_adjacency_lifecycle:
                jobs = {key:j for key,j in jobs.items() if not j.get('adjacency_lifecycle')}
            if not allow_route_neighbor_negative:
                jobs = {key:j for key,j in jobs.items() if not j.get('route_neighbor_negative')}
            if not allow_route_complete_scope:
                jobs = {key:j for key,j in jobs.items() if not j.get("route_complete_scope")}
            if not allow_route_withdrawal:
                jobs = {key:j for key,j in jobs.items() if not j.get("route_withdrawal")}
            if not (allow_route_metric_resources and allow_route_metrics):
                jobs = {key:j for key,j in jobs.items() if not j.get('route_metric_resources')}
            snmp_site.dispatch_note(diagnostics, "collector_capability_missing", before_capabilities-len(jobs))
            if proof is not None:
                if snmp_site.authority_proof(self.manager)!=proof:
                    raise snmp_site.SiteSNMPUnavailable("Site SNMP authority changed; retry assignment.")
                snmp_site.publish_authority_proof(self.manager,conn,proof)
            elif snmp_authorized:
                # Do not retain an older handoff witness after successfully
                # issuing new assignments without current shared-storage proof.
                conn.execute("DELETE FROM site_snmp_authority_witness WHERE id=1 AND owner=?", (self.manager.cluster_owner_id,))
            # A non-authority or unavailable Vault cannot publish an empty
            # admission checkpoint that would retire another node's route evidence.
            if (allow_snmp and snmp_site.feature_enabled(self.manager,"site_snmp")
                    and snmp_site.vault_ready(self.manager)
                    and (getattr(self.manager.db,"dialect","sqlite")!="postgres" or snmp_authorized)):
                site_roster.record_route_admission(conn,site,list(jobs.values()),update_routes=allow_routes)
            conn.execute("UPDATE site_collectors SET heartbeat=? WHERE site=?",(time.time(),site))
        issued=[dict(j,route_metrics=True) if allow_route_metrics and j['kind']=='snmp' and j['target']=='routes' else j for j in jobs.values()]
        if not allow_route_fib:
            issued=[{k:v for k,v in j.items() if k!="route_fib"} for j in issued]
        if not allow_fib_resources:
            issued=[{k:v for k,v in j.items() if k!="route_fib_resources"} for j in issued]
        response={"generation":state["generation"],"jobs":issued,"lease_seconds":120,
                  "interval":max(10,int(self.manager.settings.get("monitor_poll_interval") or 60)),
                  "last_seq":state["last_seq"]}
        if allow_route_resume_pages:
            response['route_resume_confirmation'] = 1
        assigned = sum(j['kind']=='snmp' for j in issued)
        if not assigned and not diagnostics:
            snmp_site.dispatch_note(diagnostics, 'no_eligible_device')
        response['snmp_assignment'] = {
            'assigned': assigned,
            'state': ('partially_assigned' if diagnostics else 'assigned') if assigned else 'not_assigned',
            'reasons': diagnostics,
        }
        if allow_routes:
            n=sum(j["target"]=="routes" and j["kind"]=="snmp" for j in jobs.values())
            response["route_history"]={"assigned":n,"state":"assigned" if n else
                "no_eligible_job_or_budget"}
            if allow_route_neighbors:
                response["route_history"]["scoped_neighbors_assigned"]=sum(j["kind"]=="snmp" and j["target"]=="route_neighbors" for j in jobs.values())
        return response

    def _jobs(self, site, *, include_paused_ping=False, snmp_state=None, include_routes=True, include_route_neighbors=True, diagnostics=None, allow_nxapi=False, observer_state=None):
        names = [r["device"] for r in self.conn.execute(
            "SELECT device FROM site_device_assignments WHERE site=?",(site,)).fetchall()]
        jobs = {}
        route_jobs = {}
        nxapi_jobs = {}
        neighbor_jobs = {}
        for name in names:
            dev = self.manager.inv.get(name)
            if not dev or not dev.get("enabled"):
                if snmp_state:
                    snmp_site.dispatch_note(diagnostics, 'device_disabled_or_missing')
                continue
            for job in jobs_for(dev, central=False):
                jobs[job["key"]] = job
            ping = self._ping_job(dev, require_feature=not include_paused_ping)
            if ping:
                jobs[ping["key"]] = ping
            if snmp_state:
                if allow_nxapi:
                    from .site_nxapi import jobs as nxapi_for
                    nxapi_jobs.update({j["key"]:j for j in nxapi_for(self.manager,dev,snmp_state)})
                for job in snmp_site.credential_jobs(self.manager, dev, snmp_state, include_routes=include_routes, include_route_neighbors=include_route_neighbors, diagnostics=diagnostics):
                    if job["target"]=="routes":
                        route_jobs[job["key"]]=job
                    elif job["target"]=="route_neighbors":
                        neighbor_jobs[job["key"]]=job
                    else:
                        jobs[job["key"]] = job
        if len(jobs)+len(route_jobs)<=500:
            jobs.update(route_jobs)
            if len(jobs)+len(neighbor_jobs)<=500:
                jobs.update(neighbor_jobs)
            else:
                snmp_site.dispatch_note(diagnostics, 'route_neighbor_job_budget_exceeded', len(neighbor_jobs))
        else:
            snmp_site.dispatch_note(diagnostics, 'route_job_budget_exceeded', len(route_jobs))
            snmp_site.dispatch_note(diagnostics, 'route_neighbor_job_budget_exceeded', len(neighbor_jobs))
        if len(jobs)+len(nxapi_jobs)<=500:
            jobs.update(nxapi_jobs)
        else:
            snmp_site.dispatch_note(diagnostics,"nxapi_job_budget_exceeded",len(nxapi_jobs))
        if observer_state is not None:
            from .ping_observers import jobs as observer_jobs
            observers = observer_jobs(self.manager, site, observer_state)
            if len(jobs)+len(observers)<=500:
                jobs.update({j["key"]:j for j in observers})
        if len(jobs) > 500:
            raise ValueError("A site can own at most 500 combined checks.")
        return jobs

    def _ping_job(self, dev, *, require_feature=True):
        """Return a Ping assignment only when both default-off gates permit it."""
        if require_feature and not enabled(self.manager, "icmp_checks"):
            return None
        profile = self.manager.ping.config(dev["name"])
        if not profile["enabled"]:
            return None
        from .ping_monitor import job_for

        return job_for(dev, profile)

    @guarded(admin=True)
    def set_ping_observer(self, site, sensor_id, enabled, actor):
        self._ready()
        from .ping_observers import set_grant
        return set_grant(self.manager, site, sensor_id, enabled, actor)

    @staticmethod
    def _validate_ping_result(result, job):
        from .icmp import validate_result
        return validate_result(result, job)

    def _save_ping_replay_history(self, conn, site, state, job_key, item):
        rows = item.get("rows") or []
        if len(rows) != 1 or rows[0].get("kind") != "ping":
            return
        from .icmp import DEFINITIONS, DEFAULT_LIMITS

        result = rows[0]
        token = site + ":" + str(item.get("token") or item["at"]) + ":ping"
        self.manager.channels.append_history_only(
            conn=conn,
            sensor_type="network.ping",
            device=item["device"],
            resource="icmp",
            definitions=DEFINITIONS,
            values=result["values"],
            primary="latency",
            default_limits=DEFAULT_LIMITS,
            quality="unknown" if result["status"] == "unknown" else "valid",
            message=result.get("detail") or "",
            observed_at=item["at"],
            context_key=job_key,
            observer="site:" + site,
            source_key=f"site:{site}:{state['generation']}:{state['instance']}",
            sample_token=token,
        )

    @guarded()
    def ingest(self, site, token, instance, payload, *, allow_snmp=True, allow_nxapi=False, allow_observers=False):
        row = self.authenticate(site,token,instance)
        if payload.get("generation") != row["generation"]:
            raise ValueError("Collector setup changed. Install the new setup before sending results.")
        if 'stop_check_ack' in payload:
            if payload.get('samples')!=[] or payload.get('route_confirmations'):
                raise ValueError('Site stop receipt must not contain results or route confirmations.')
            from .site_stop_checks import acknowledge
            return acknowledge(self.manager,row,payload['stop_check_ack'])
        from .site_route_evidence import validate_resume_receipts
        confirmations = validate_resume_receipts(payload.get('route_confirmations', []))
        if confirmations and not allow_snmp:
            raise PermissionError('Route confirmations require HTTPS.')
        samples = payload.get("samples")
        if not isinstance(samples,list) or len(samples) > 200:
            raise ValueError("Send at most 200 ordered check results.")
        dropped = payload.get("dropped",0)
        if not isinstance(dropped,int) or not 0 <= dropped <= 2**63-1:
            raise ValueError("Invalid dropped count.")
        # The disabled feature receives no new Ping assignments, but results
        # already queued under its prior lease may still be retained as history.
        now = time.time()
        jobs = self._jobs(site, include_paused_ping=True, observer_state=row if allow_observers else None)
        prepared, previous = [], 0
        for item in samples:
            seq = item.get("seq")
            if not isinstance(seq,int) or not 1 <= seq < 2**63 or seq <= previous:
                raise ValueError("Results must have increasing sequence numbers.")
            previous = seq
            ts = float(item["observed_at"])
            if not math.isfinite(ts) or ts < 0 or ts > now+30:
                raise ValueError("Collector clock is ahead. Check time synchronization.")
            job, rows = jobs.get(item.get("key")), item.get("rows")
            if not isinstance(rows,list) or not 1 <= len(rows) <= 2:
                raise ValueError("Invalid check results.")
            if any(isinstance(r,dict) and r.get("kind")=="nxapi" for r in rows) and not (allow_snmp and allow_nxapi):
                raise PermissionError("NX-API results require negotiated HTTPS.")
            if not allow_snmp and any(isinstance(r,dict) and r.get("kind")=="snmp_chunk" for r in rows):
                raise PermissionError("SNMP results require HTTPS and the chunked protocol.")
            if job and job["kind"] == "snmp":
                snmp_site.validate_chunk(job, rows)
            elif job:
                allowed = {"ping"} if job["kind"] == "ping" else {"port"} if job["kind"]=="port" else {"http","tls"}
                if len({r.get("kind") for r in rows}) != len(rows):
                    raise ValueError("Duplicate result kinds.")
                for result in rows:
                    if not isinstance(result, dict):
                        raise ValueError("Invalid check result row.")
                    if result.get("kind") not in allowed or result.get("target") != job["target"]:
                        raise ValueError("Result does not match the assigned target.")
                    status=str(result.get("status") or "")
                    allowed_status=({"up","down","unknown"} if result["kind"] == "ping" else
                                    {"open","closed","filtered","open|filtered","error","unknown"} if result["kind"]=="port" else
                                    {"valid","invalid","unknown"} if result["kind"]=="tls" else {"down","unknown"})
                    if not (status in allowed_status or
                            (result["kind"]=="http" and status.isdigit() and 100 <= int(status) <= 599)):
                        raise ValueError("Invalid result status.")
                    result["status"]=status
                    val=result.get("value")
                    if val is not None and (not isinstance(val,(int,float)) or not math.isfinite(val) or
                                            abs(val)>1e12 or (result["kind"]!="tls" and val<0)):
                        raise ValueError("Invalid result value.")
                    if result["kind"] == "ping":
                        self._validate_ping_result(result, job)
                    result["detail"]=monitor.safe_check_detail(str(result.get("detail") or "")[:1500])
            prepared.append((seq,ts,item.get("key"),rows))
        with snmp_site.credential_transaction(self.manager, guarded=allow_snmp) as conn:
            # Serializes simultaneous submissions across PostgreSQL controller nodes too.
            suffix=" FOR UPDATE" if getattr(self.manager.db,"dialect","sqlite")=="postgres" else ""
            state=dict(conn.execute("SELECT * FROM site_collectors WHERE site=?"+suffix,(site,)).fetchone())
            if (not pair_current(self.manager.paths.home, state["token_hash"])
                    or state["token_hash"] != row["token_hash"] or state["generation"] != row["generation"]
                    or state["instance"] != instance or not state["enabled"]):
                raise PermissionError("Collector setup changed or was disabled.")
            last=state["last_seq"]
            projection=json.loads(state["projection"])
            live_age = min(120,max(20,int(self.manager.settings.get("monitor_poll_interval") or 60)*2))
            has_snmp = any(isinstance(r,dict) and r.get("kind") in {"snmp_chunk","nxapi"} for seq,ts,key,rows in prepared if seq>last for r in rows)
            if has_snmp and snmp_site.feature_enabled(self.manager,"site_snmp"):
                snmp_site.require_authority(self.manager)
            current_jobs = self._jobs(site, include_paused_ping=True, snmp_state=state if allow_snmp else None, allow_nxapi=allow_nxapi and allow_snmp, observer_state=state if allow_observers else None)
            observer_saved = False
            if has_snmp and snmp_site.feature_enabled(self.manager,"site_snmp"):
                snmp_site.require_authority(self.manager)
            for seq,ts,key,rows in prepared:
                job = current_jobs.get(key)
                if seq <= last:
                    continue
                last=seq
                if not job or (job["kind"] not in {"snmp","nxapi"} and key not in jobs) or ts < now-7*86400:
                    continue  # old assignments / expired detail are acknowledged, never misattributed
                if job.get("observer_grant"):
                    from .ping_observers import archive
                    archive(conn,site,state,job,seq,ts,rows)
                    observer_saved = True
                    continue
                if job["kind"] == "nxapi":
                    from .site_nxapi import archive
                    archive(conn,site,state,job,seq,ts,rows)
                    continue
                if job["kind"] == "snmp":
                    # Revalidate current ownership/configuration and credentials at admission.
                    dev = self.manager.inv.get(job["device"])
                    owner = conn.execute("SELECT site FROM site_device_assignments WHERE device=?", (job["device"],)).fetchone()
                    if (owner and owner["site"] == site and dev and any(j["key"] == job["key"] for j in snmp_site.credential_jobs(self.manager, dev, state))):
                        snmp_site.accept(conn, site, state, job, seq, ts, rows)
                    continue
                for result in rows:
                    conn.execute("INSERT INTO monitor_results(ts,device,kind,target,status,value,detail) VALUES(?,?,?,?,?,?,?)",
                        (ts,job["device"],result["kind"],result["target"],result["status"],
                         result.get("value"),result.get("detail") or ""))
                # Offline Ping replay keeps every accepted sample in the shared
                # Channel history. Only the newest fresh observation can become
                # current health; older rows never advance alerts or freshness.
                if job["kind"] == "ping":
                    newest=conn.execute("SELECT MAX(ts) AS newest FROM monitor_results WHERE device=? AND kind=? AND target=?",
                        (job["device"],job["kind"],job["target"])).fetchone()["newest"]
                    previous_projection = projection.get(job["key"])
                    newest_projection_at = float((previous_projection or {}).get("at",0))
                    current_candidate = (
                        enabled(self.manager, "icmp_checks")
                        and now-ts <= live_age
                        and ts >= float(newest or 0)
                        and ts >= newest_projection_at
                    )
                    if current_candidate:
                        if previous_projection:
                            self._save_ping_replay_history(conn,site,state,job["key"],previous_projection)
                        projection[job["key"]]={"device":job["device"],"at":ts,"rows":rows,"token":f'{state["generation"]}:{seq}'}
                    else:
                        if previous_projection and now-float(previous_projection.get("at",0)) > 120:
                            self._save_ping_replay_history(conn,site,state,job["key"],previous_projection)
                        self._save_ping_replay_history(
                            conn,site,state,job["key"],
                            {"device":job["device"],"at":ts,"rows":rows,"token":f'{state["generation"]}:{seq}'},
                        )
                elif now-ts <= live_age:
                    newest=conn.execute("SELECT MAX(ts) AS newest FROM monitor_results WHERE device=? AND kind=? AND target=?",
                        (job["device"],job["kind"],job["target"])).fetchone()["newest"]
                    if ts>=float(newest or 0) and ts>=float(projection.get(job["key"],{}).get("at",0)):
                        projection[job["key"]]={"device":job["device"],"at":ts,"rows":rows,"token":f'{state["generation"]}:{seq}'}
            if observer_saved:
                from .ping_observers import prune
                prune(conn,site,now)
            conn.execute("UPDATE site_collectors SET last_seq=?,heartbeat=?,dropped=?,projection=? WHERE site=?",
                (last,now,dropped,json.dumps(projection),site))
        self.project(site)
        reply = {"ack":last}
        if confirmations:
            # Re-check current pairing, assignment and durable admission after
            # projection. A transport ack alone includes discarded receipts.
            from .site04_durable_inventory import confirm_route_windows
            with snmp_site.credential_transaction(self.manager, guarded=True) as conn:
                suffix = " FOR UPDATE" if getattr(self.manager.db,"dialect","sqlite")=="postgres" else ""
                current = conn.execute("SELECT * FROM site_collectors WHERE site=?"+suffix,(site,)).fetchone()
                if (not current or not current['enabled'] or current['generation'] != row['generation']
                        or current['instance'] != instance or current['token_hash'] != row['token_hash']
                        or not pair_current(self.manager.paths.home,current['token_hash'])):
                    raise PermissionError('Collector setup changed or was disabled.')
                if snmp_site.feature_enabled(self.manager,'site_snmp'):
                    snmp_site.require_authority(self.manager)
                    jobs = self._jobs(site,snmp_state=dict(current))
                    reply['route_confirmations'] = confirm_route_windows(conn,site,current,jobs,confirmations,last)
                else:
                    reply['route_confirmations'] = []
        return reply

    @guarded(projection=True)
    def project(self, site):
        # Raw ingest is already durable. Project the complete pending batch
        # and clear it atomically through the existing strict write scope.
        # Nested Channel savepoints and legacy commit calls cannot commit root.
        with snmp_site.projection_transaction(self.conn):
            conn=self.conn
            suffix=" FOR UPDATE" if getattr(self.manager.db,"dialect","sqlite")=="postgres" else ""
            row=conn.execute("SELECT * FROM site_collectors WHERE site=?"+suffix,(site,)).fetchone()
            if not row or not row["enabled"] or not snmp_site.feature_enabled(self.manager,"site_collectors") or not pair_current(self.manager.paths.home, row["token_hash"]):
                return
            pending=json.loads(row["projection"])
            current_jobs=self._jobs(site,include_paused_ping=True) if pending else {}
            for job_key, item in pending.items():
                dev=self.manager.inv.get(item["device"])
                if not dev or not dev.get("enabled") or site_roster.owner(conn, item["device"]) != site:
                    continue
                age = time.time()-item["at"]
                is_ping = len(item.get("rows") or []) == 1 and item["rows"][0].get("kind") == "ping"
                current = self.manager.channels.for_device(item["device"]) if is_ping else None
                older_than_current = bool(current and float(item["at"]) < float(current["observed_at"]))
                assignment_matches = False
                if is_ping:
                    profile = self.manager.ping.config(item["device"])
                    if profile["enabled"]:
                        from .ping_monitor import job_for

                        assignment_matches = job_for(dev, profile)["key"] == job_key
                if is_ping and (
                    not enabled(self.manager, "icmp_checks")
                    or not assignment_matches
                    or age > 120
                    or older_than_current
                ):
                    if age <= 7*86400:
                        self._save_ping_replay_history(conn,site,row,job_key,item)
                elif 0 <= age+30 and age <= 120 and job_key in current_jobs:
                    for result in item["rows"]:
                        result["sample_token"]=site+":"+str(item.get("token") or item["at"])+":"+result["kind"]
                        result["observer"]="site:"+site
                        if result.get("kind") == "ping":
                            result["assignment_key"] = job_key
                    monitor.normalize_results(self.manager,dev,item["rows"],observed_at=item["at"],source_key=f'site:{site}:{row["generation"]}:{row["instance"]}',target_only=True)
            conn.execute("UPDATE site_collectors SET projection='{}' WHERE site=?",(site,))
            conn.commit()
        snmp_site.project(self.manager, site)



    @guarded(admin=True)
    def release(self,site,actor):
        self._ready()
        with snmp_site.write_transaction(self.conn) as conn:
            snmp_site.retire_pending(conn,site)
            from .ping_observers import revoke_device
            for item in conn.execute('SELECT device FROM site_device_assignments WHERE site=?',(site,)).fetchall():
                revoke_device(conn,item['device'])
                conn.execute("UPDATE devices SET availability_epoch=? WHERE name=?",(f"{time.time():.9f}:{secrets.token_hex(16)}",item['device']))
                conn.execute("DELETE FROM monitor_service_cadence WHERE sensor_id IN (SELECT id FROM channel_sensors WHERE device=?)",(item['device'],))
                conn.execute("UPDATE maintenance_windows SET cancelled_by='site-authority-change',cancelled_ts=? "
                             "WHERE device=? AND policy_batch<>'' AND cancelled_ts IS NULL",(time.time(),item['device']))
            conn.execute('DELETE FROM ping_observer_grants WHERE site=?',(site,))
            conn.execute("DELETE FROM site_device_assignments WHERE site=?",(site,))
            conn.execute("DELETE FROM site_snmp_assembly WHERE site=?",(site,))
            conn.execute("UPDATE site_collectors SET enabled=0 WHERE site=?",(site,))
            site_roster.capture(conn,site,"release")
        self.manager.db.audit(actor,"site_release",site,"Service checks return to the central server.")


def assigned_devices(manager):
    conn=manager.db.conn
    if not getattr(manager,"_site_schema_ready",False):
        if enabled(manager,"site_collectors"):
            Sites(manager)._ready()
        else:
            # A previous assignment remains paused when Off. First installs have no site tables.
            if getattr(manager.db,"dialect","sqlite") != "postgres" and getattr(manager,"_site_tables_present",None) is False:
                return set()
            if getattr(manager.db,"dialect","sqlite")=="postgres":
                exists=conn.execute("SELECT to_regclass('site_device_assignments') AS present").fetchone()["present"]
            else:
                exists=conn.execute("SELECT name FROM sqlite_master WHERE name='site_device_assignments'").fetchone()
            manager._site_tables_present=bool(exists)
            if not exists:
                return set()
    return {r["device"] for r in conn.execute("SELECT device FROM site_device_assignments").fetchall()}
