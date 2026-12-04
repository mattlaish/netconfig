"""Scoped read-only site checks, durable ownership and ordered idempotent ingest."""
from __future__ import annotations
from contextlib import contextmanager
import hashlib
import json
import math
import re
import secrets
import time
from . import monitor
from .monitor_schedule import jobs_for
from .optional_features import enabled, require


@contextmanager
def atomic(manager):
    conn = manager.db.conn
    with conn.lock:
        if getattr(manager.db, "dialect", "sqlite") == "postgres":
            with conn.transaction():
                yield conn
        else:
            conn.execute("BEGIN IMMEDIATE")
            try:
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise


class Sites:
    def __init__(self, manager):
        self.manager, self.conn = manager, manager.db.conn

    def _ready(self):
        require(self.manager, "site_collectors")
        if getattr(self.manager,"_site_schema_ready",False):
            return
        self.conn.execute(
            "CREATE TABLE IF NOT EXISTS site_collectors (site TEXT PRIMARY KEY, label TEXT NOT NULL,"
            "token_hash TEXT NOT NULL, generation TEXT NOT NULL, enabled INTEGER NOT NULL,"
            "instance TEXT NOT NULL DEFAULT '', last_seq BIGINT NOT NULL DEFAULT 0,"
            "heartbeat DOUBLE PRECISION NOT NULL DEFAULT 0, dropped BIGINT NOT NULL DEFAULT 0,"
            "projection TEXT NOT NULL DEFAULT '{}')")
        self.conn.execute(
            "CREATE TABLE IF NOT EXISTS site_device_assignments (device TEXT PRIMARY KEY, site TEXT NOT NULL)")
        self.conn.commit()
        self.manager._site_schema_ready=True
        self.manager._site_tables_present=True

    def all(self):
        self._ready()
        rows = [dict(r) for r in self.conn.execute(
            "SELECT site,label,generation,enabled,instance,last_seq,heartbeat,dropped FROM site_collectors ORDER BY site").fetchall()]
        for row in rows:
            row["devices"] = [r["device"] for r in self.conn.execute(
                "SELECT device FROM site_device_assignments WHERE site=? ORDER BY device", (row["site"],)).fetchall()]
            row["status"] = ("Off" if not row["enabled"] else "Not connected" if not row["heartbeat"] else
                             "Up" if time.time() - row["heartbeat"] < 120 else "Site connection lost")
        return rows

    def configure(self, site, label, devices, actor, active=True):
        self._ready()
        if not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", site):
            raise ValueError("Use a site ID of 1–64 letters, digits, hyphens or underscores.")
        devices = list(dict.fromkeys(devices))
        if not devices or len(devices) > 100:
            raise ValueError("Assign between 1 and 100 devices to this site.")
        if len(self.all()) >= 100 and not any(r["site"] == site for r in self.all()):
            raise ValueError("Keep at most 100 sites.")
        for name in devices:
            dev = self.manager.inv.get(name)
            if not dev or not jobs_for(dev):
                raise ValueError("Each assigned device needs a TCP/UDP port or application URL check: " + name)
        if sum(len(jobs_for(self.manager.inv.get(name))) for name in devices)>500:
            raise ValueError("Assign at most 500 service checks to each site.")
        token, generation = secrets.token_urlsafe(32), secrets.token_hex(16)
        with atomic(self.manager) as conn:
            for name in devices:
                owner = conn.execute("SELECT site FROM site_device_assignments WHERE device=?", (name,)).fetchone()
                if owner and owner["site"] != site:
                    raise ValueError(name + " already belongs to another site.")
            conn.execute(
                "INSERT INTO site_collectors(site,label,token_hash,generation,enabled) VALUES(?,?,?,?,?) "
                "ON CONFLICT(site) DO UPDATE SET label=excluded.label,token_hash=excluded.token_hash,"
                "generation=excluded.generation,enabled=excluded.enabled,instance='',last_seq=0,heartbeat=0,projection='{}'",
                (site,str(label)[:100],hashlib.sha256(token.encode()).hexdigest(),generation,int(bool(active))))
            conn.execute("DELETE FROM site_device_assignments WHERE site=?", (site,))
            for name in devices:
                conn.execute("INSERT INTO site_device_assignments(device,site) VALUES(?,?)", (name,site))
        self.manager.db.audit(actor,"site_setup",site,f"devices={len(devices)};token rotated;read-only port/HTTP/TLS")
        return {"site":site,"generation":generation,"token":token,"enabled":True}

    def set_enabled(self, site, active, actor):
        self._ready()
        self.conn.execute("UPDATE site_collectors SET enabled=? WHERE site=?", (int(bool(active)),site))
        self.conn.commit()
        self.manager.db.audit(actor,"site_enabled",site,str(bool(active)))

    def authenticate(self, site, token, instance):
        self._ready()
        if not re.fullmatch(r"[a-f0-9]{32}", str(instance)):
            raise ValueError("Invalid collector installation ID.")
        with atomic(self.manager) as conn:
            suffix=" FOR UPDATE" if getattr(self.manager.db,"dialect","sqlite")=="postgres" else ""
            row=conn.execute("SELECT * FROM site_collectors WHERE site=?"+suffix,(site,)).fetchone()
            if not row or not row["enabled"] or not secrets.compare_digest(
                    row["token_hash"],hashlib.sha256(str(token).encode()).hexdigest()):
                raise PermissionError("Collector access refused.")
            row=dict(row)
            if row["instance"] and row["instance"]!=instance:
                raise PermissionError("This site is already paired with another collector. Rotate setup to replace it.")
            if not row["instance"]:
                conn.execute("UPDATE site_collectors SET instance=? WHERE site=?",(instance,site))
                row["instance"]=instance
        return row

    def assignment(self, site, token, instance):
        row = self.authenticate(site,token,instance)
        self.project(site)
        jobs = self._jobs(site)
        self.conn.execute("UPDATE site_collectors SET heartbeat=? WHERE site=?",(time.time(),site))
        self.conn.commit()
        return {"generation":row["generation"],"jobs":list(jobs.values()),"lease_seconds":120,
                "interval":max(10,int(self.manager.settings.get("monitor_poll_interval") or 60)),
                "last_seq":row["last_seq"]}

    def _jobs(self, site):
        names = [r["device"] for r in self.conn.execute(
            "SELECT device FROM site_device_assignments WHERE site=?",(site,)).fetchall()]
        return {job["key"]:job for name in names for dev in [self.manager.inv.get(name)]
                if dev and dev.get("enabled") for job in jobs_for(dev)}

    def ingest(self, site, token, instance, payload):
        row = self.authenticate(site,token,instance)
        if payload.get("generation") != row["generation"]:
            raise ValueError("Collector setup changed. Install the new setup before sending results.")
        samples = payload.get("samples")
        if not isinstance(samples,list) or len(samples) > 200:
            raise ValueError("Send at most 200 ordered check results.")
        dropped = payload.get("dropped",0)
        if not isinstance(dropped,int) or not 0 <= dropped <= 2**63-1:
            raise ValueError("Invalid dropped count.")
        jobs, now = self._jobs(site), time.time()
        prepared, previous = [], 0
        for item in samples:
            seq = item.get("seq")
            if not isinstance(seq,int) or not 1 <= seq < 2**63 or seq <= previous:
                raise ValueError("Results must have increasing sequence numbers.")
            previous = seq
            ts = float(item["observed_at"])
            if not math.isfinite(ts) or ts > now+30:
                raise ValueError("Collector clock is ahead. Check time synchronization.")
            job, rows = jobs.get(item.get("key")), item.get("rows")
            if not isinstance(rows,list) or not 1 <= len(rows) <= 2:
                raise ValueError("Invalid check results.")
            if job:
                allowed = {"port"} if job["kind"]=="port" else {"http","tls"}
                if len({r.get("kind") for r in rows}) != len(rows):
                    raise ValueError("Duplicate result kinds.")
                for result in rows:
                    if result.get("kind") not in allowed or result.get("target") != job["target"]:
                        raise ValueError("Result does not match the assigned target.")
                    status=str(result.get("status") or "")
                    allowed_status=({"open","closed","filtered","open|filtered","error","unknown"} if result["kind"]=="port" else
                                    {"valid","invalid","unknown"} if result["kind"]=="tls" else {"down","unknown"})
                    if not (status in allowed_status or
                            (result["kind"]=="http" and status.isdigit() and 100 <= int(status) <= 599)):
                        raise ValueError("Invalid result status.")
                    result["status"]=status
                    val=result.get("value")
                    if val is not None and (not isinstance(val,(int,float)) or not math.isfinite(val) or
                                            abs(val)>1e12 or (result["kind"]!="tls" and val<0)):
                        raise ValueError("Invalid result value.")
                    result["detail"]=monitor.safe_check_detail(str(result.get("detail") or "")[:1500])
            prepared.append((seq,ts,job,rows))
        with atomic(self.manager) as conn:
            # Serializes simultaneous submissions across PostgreSQL controller nodes too.
            suffix=" FOR UPDATE" if getattr(self.manager.db,"dialect","sqlite")=="postgres" else ""
            state=dict(conn.execute("SELECT * FROM site_collectors WHERE site=?"+suffix,(site,)).fetchone())
            if state["generation"] != row["generation"] or not state["enabled"]:
                raise PermissionError("Collector setup changed or was disabled.")
            last=state["last_seq"]
            projection=json.loads(state["projection"])
            for seq,ts,job,rows in prepared:
                if seq <= last:
                    continue
                last=seq
                if not job or ts < now-7*86400:
                    continue  # old assignments / expired detail are acknowledged, never misattributed
                for result in rows:
                    conn.execute("INSERT INTO monitor_results(ts,device,kind,target,status,value,detail) VALUES(?,?,?,?,?,?,?)",
                        (ts,job["device"],result["kind"],result["target"],result["status"],
                         result.get("value"),result.get("detail") or ""))
                # Offline replay preserves history timestamps; old data never becomes live Up.
                if now-ts <= min(120,max(20,int(self.manager.settings.get("monitor_poll_interval") or 60)*2)):
                    newest=conn.execute("SELECT MAX(ts) AS newest FROM monitor_results WHERE device=? AND kind=? AND target=?",
                        (job["device"],job["kind"],job["target"])).fetchone()["newest"]
                    if ts>=float(newest or 0) and ts>=float(projection.get(job["key"],{}).get("at",0)):
                        projection[job["key"]]={"device":job["device"],"at":ts,"rows":rows}
            conn.execute("UPDATE site_collectors SET last_seq=?,heartbeat=?,dropped=?,projection=? WHERE site=?",
                (last,now,dropped,json.dumps(projection),site))
        self.project(site)
        return {"ack":last}

    def project(self, site):
        # Latest state can be retried after a crash; saved history itself is never replayed twice.
        with atomic(self.manager) as conn:
            suffix=" FOR UPDATE" if getattr(self.manager.db,"dialect","sqlite")=="postgres" else ""
            row=conn.execute("SELECT projection FROM site_collectors WHERE site=?"+suffix,(site,)).fetchone()
            pending=json.loads(row["projection"])
            # normalize_results commits internally on SQLite; use the shared connection lock,
            # then clear only once successful. Any retry reconciles state transitions.
            for item in pending.values():
                dev=self.manager.inv.get(item["device"])
                if dev and dev.get("enabled") and time.time()-item["at"] <= 120:
                    monitor.normalize_results(self.manager,dev,item["rows"])
            conn.execute("UPDATE site_collectors SET projection='{}' WHERE site=?",(site,))



    def release(self,site,actor):
        self._ready()
        with atomic(self.manager) as conn:
            conn.execute("DELETE FROM site_device_assignments WHERE site=?",(site,))
            conn.execute("UPDATE site_collectors SET enabled=0 WHERE site=?",(site,))
        self.manager.db.audit(actor,"site_release",site,"Service checks return to the central server.")


def assigned_devices(manager):
    conn=manager.db.conn
    if not getattr(manager,"_site_schema_ready",False):
        if enabled(manager,"site_collectors"):
            Sites(manager)._ready()
        else:
            # A previous assignment remains paused when Off. First installs have no site tables.
            if getattr(manager,"_site_tables_present",None) is False:
                return set()
            if getattr(manager.db,"dialect","sqlite")=="postgres":
                exists=conn.execute("SELECT to_regclass('site_device_assignments') AS present").fetchone()["present"]
            else:
                exists=conn.execute("SELECT name FROM sqlite_master WHERE name='site_device_assignments'").fetchone()
            manager._site_tables_present=bool(exists)
            if not exists:
                return set()
    return {r["device"] for r in conn.execute("SELECT device FROM site_device_assignments").fetchall()}
