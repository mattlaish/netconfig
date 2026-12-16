"""Read-only site port/HTTP/TLS collector with a bounded durable local spool."""
from __future__ import annotations
import argparse
from contextlib import contextmanager, ExitStack
import json
import math
import os
from pathlib import Path
import secrets
import re
import sqlite3
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import ssl
from .monitor_schedule import CheckProcess

MAX_ROWS=10000
MAX_BYTES=100*1024*1024


def _job_interval(job, fallback):
    if job.get("kind") in {"ping", "snmp", "nxapi"}:
        return max(10, min(86400, int(job.get("interval_seconds") or fallback)))
    return max(10, int(fallback))


def _job_deadline(job):
    if job.get("kind") == "nxapi":
        from .site_nxapi import DEADLINE
        return DEADLINE
    if job.get("kind") == "snmp":
        from .site_snmp import DEADLINE
        return DEADLINE
    if job.get("kind") != "ping":
        return 20
    packets = job.get("packets")
    timeout_ms = job.get("timeout_ms")
    if type(packets) is not int or not 1 <= packets <= 10 or type(timeout_ms) is not int or not 100 <= timeout_ms <= 5000:
        raise ValueError("Invalid assigned Ping limits.")
    # Covers the platform ping utility's bounded timeout plus worker teardown.
    return max(20, min(90, math.ceil(packets * (timeout_ms / 1000 + 1)) + 7))


def _validate_assignment_jobs(jobs, *, site=None, generation=None):
    if not isinstance(jobs, list) or len(jobs) > 500:
        raise ValueError("Invalid site assignment job list.")
    from .ping_monitor import job_for
    from .icmp import target_host

    validated = {}
    for job in jobs:
        if not isinstance(job, dict) or not isinstance(job.get("key"), str):
            raise ValueError("Invalid site assignment job.")
        key = job["key"]
        if not key or len(key) > 128 or key in validated:
            raise ValueError("Invalid or duplicate site assignment key.")
        if job.get("kind") == "ping":
            profile = {
                "packets": job.get("packets"),
                "interval_seconds": job.get("interval_seconds"),
                "timeout_ms": job.get("timeout_ms"),
            }
            if type(profile["interval_seconds"]) is not int or not 10 <= profile["interval_seconds"] <= 86400:
                raise ValueError("Invalid assigned Ping interval.")
            if len(key) != 64 or any(char not in "0123456789abcdef" for char in key):
                raise ValueError("Invalid assigned Ping identity.")
            target_host(job.get("host"))
            expected = job_for({"name": job.get("device"), "host": job.get("host")}, profile)
            if "observer_grant" in job:
                from .ping_observers import observer_job
                expected = observer_job(expected, site, generation, job["observer_grant"])
            if job != expected:
                raise ValueError("Assigned Ping job identity or limits are invalid.")
        elif job.get("kind") == "snmp":
            from .site_snmp import validate_job
            from .site_route_evidence import RESUME_CURSOR
            if RESUME_CURSOR in job:
                raise ValueError('Controller assignment cannot supply a local route cursor.')
            validate_job(job)
        elif job.get("kind") == "nxapi":
            from .site_nxapi import validate_job
            validate_job(job)
        elif job.get("kind") not in {"port", "http"}:
            raise ValueError("Unsupported site assignment job type.")
        validated[key] = job
    return validated


@contextmanager
def spool_lock(path):
    from .r8_hold import require_unheld
    require_unheld()
    lock=open(str(path)+".lock","a+b")
    try:
        if os.name=="nt":
            import msvcrt
            if lock.seek(0,2)==0:
                lock.write(b"\0")
                lock.flush()
            lock.seek(0)
            msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield
    finally:
        lock.close()


class Spool:
    def __init__(self,path,generation):
        from .r8_hold import require_unheld
        require_unheld()
        if Path(path).exists() and Path(path).stat().st_size > MAX_BYTES:
            raise ValueError("Collector spool exceeds 100 MiB. Preserve it and review before restarting.")
        target=Path(path)
        if target.is_symlink():
            raise ValueError("Use a regular private spool file, not a symbolic link.")
        if not target.exists():
            fd=os.open(target,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
            os.close(fd)
        if os.name!="nt" and target.stat().st_mode & 0o077:
            raise ValueError("Restrict the collector spool file to its owner (mode 600).")
        self.conn=sqlite3.connect(path,timeout=2)
        self.conn.row_factory=sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=DELETE")
        size=self.conn.execute("PRAGMA page_size").fetchone()[0]
        self.conn.execute(f"PRAGMA max_page_count={MAX_BYTES//size}")
        self.conn.execute("CREATE TABLE IF NOT EXISTS state(key TEXT PRIMARY KEY,value TEXT NOT NULL)")
        self.conn.execute("CREATE TABLE IF NOT EXISTS samples(seq INTEGER PRIMARY KEY AUTOINCREMENT,body TEXT NOT NULL)")
        self.conn.execute("INSERT OR IGNORE INTO state VALUES('instance',?)",(secrets.token_hex(16),))
        self.conn.execute("INSERT OR IGNORE INTO state VALUES('generation',?)",(generation,))
        self.conn.execute("INSERT OR IGNORE INTO state VALUES('dropped','0')")
        self.conn.commit()
        if self.get("generation") != generation:
            self.conn.close()
            raise ValueError("Collector setup changed. Preserve the old spool and choose a new spool path.")
        self.instance=self.get("instance")
        self.storage_full=False

    def get(self,key):
        return self.conn.execute("SELECT value FROM state WHERE key=?",(key,)).fetchone()[0]

    def pending(self):
        return self.conn.execute("SELECT COUNT(*) FROM samples").fetchone()[0]

    def drop(self,count):
        from .r8_hold import require_unheld
        require_unheld()
        self.conn.execute("UPDATE state SET value=CAST(value AS BIGINT)+? WHERE key='dropped'",(int(count),))
        self.conn.commit()

    def append(self,key,rows,observed_at):
        from .r8_hold import require_unheld
        require_unheld()
        body=json.dumps({"key":key,"rows":rows,"observed_at":observed_at},allow_nan=False)
        if len(body.encode())>16000:
            raise ValueError("Check result exceeds spool limit.")
        if self.pending() >= MAX_ROWS:
            self.conn.execute("UPDATE state SET value=CAST(value AS BIGINT)+1 WHERE key='dropped'")
            self.conn.commit()
            return False
        try:
            self.conn.execute("INSERT INTO samples(body) VALUES(?)",(body,))
            self.conn.commit()
        except sqlite3.Error as error:
            self.conn.rollback()
            if getattr(error,"sqlite_errorcode",None)!=sqlite3.SQLITE_FULL:
                raise
            self.storage_full=True
            self.drop(1)
            return False
        return True

    @staticmethod
    def _route_cursor_key(key):
        if not isinstance(key, str) or not re.fullmatch('[a-f0-9]{64}', key):
            raise ValueError('Invalid route continuation assignment')
        return 'route-confirmed:' + key

    def route_cursor(self, key):
        from .site_route_evidence import validate_resume_cursor
        record = self.conn.execute('SELECT value FROM state WHERE key=?', (self._route_cursor_key(key),)).fetchone()
        if record is None:
            return None
        try:
            if not isinstance(record['value'], str) or len(record['value']) > 1024:
                raise ValueError('Oversized route continuation')
            return validate_resume_cursor(json.loads(record['value']))
        except (ValueError, TypeError, KeyError, RecursionError, OverflowError):
            # Invalid progress is not evidence. Restart from the root.
            return None

    def _pending_route_key(self, key):
        self._route_cursor_key(key)
        return 'route-pending:' + key

    def _pending_route(self, key):
        from .site_route_evidence import validate_resume_cursor, validate_resume_receipts
        record = self.conn.execute('SELECT value FROM state WHERE key=?', (self._pending_route_key(key),)).fetchone()
        if record is None:
            return None
        try:
            if len(record['value']) > 2048:
                raise ValueError('Oversized pending route receipt')
            value = json.loads(record['value'])
            if set(value) != {'receipt', 'cursor'} or value['receipt']['key'] != key:
                raise ValueError('Invalid pending route receipt')
            validate_resume_receipts([value['receipt']])
            validate_resume_cursor(value['cursor'])
            return value
        except (ValueError, TypeError, KeyError, RecursionError, OverflowError, AttributeError):
            return None

    def route_waiting(self, key):
        return self._pending_route(key) is not None

    def route_confirmation_requests(self):
        from .site_route_evidence import MAX_RESUME_CONFIRMATIONS
        refs = []
        for row in self.conn.execute("SELECT key FROM state WHERE key LIKE 'route-pending:%'"):
            key = row['key'].removeprefix('route-pending:')
            if not re.fullmatch('[a-f0-9]{64}', key):
                continue
            value = self._pending_route(key)
            if value is not None:
                refs.append(value['receipt'])
        return sorted(refs, key=lambda ref: ref['seq'])[:MAX_RESUME_CONFIRMATIONS]

    def prune_route_cursors(self, jobs):
        from .r8_hold import require_unheld
        require_unheld()
        from .site_route_evidence import RESUME_FLAG
        allowed = {k for k,j in jobs.items() if j.get(RESUME_FLAG) is True}
        keep = {state for k in allowed for state in (self._route_cursor_key(k), self._pending_route_key(k))}
        # Pre-confirmation local-only cursors cannot establish admitted progress.
        for row in self.conn.execute("SELECT key FROM state WHERE key LIKE 'route-resume:%' OR key LIKE 'route-confirmed:%' OR key LIKE 'route-pending:%'").fetchall():
            if row['key'] not in keep:
                self.conn.execute('DELETE FROM state WHERE key=?', (row['key'],))
        self.conn.commit()

    def append_snapshot(self, key, rows, observed_at, *, resume=False):
        from .r8_hold import require_unheld
        require_unheld()
        from .site_snmp_controller import chunks
        if resume:
            from .site_route_evidence import next_resume_cursor
            state_key = self._route_cursor_key(key)
            cursor = next_resume_cursor(rows)
            if self.route_waiting(key):
                raise ValueError('Route window is awaiting controller confirmation')
        bodies = [json.dumps({"key":key,"rows":part,"observed_at":observed_at},allow_nan=False)
                  for part in chunks(rows)]
        if any(len(body.encode()) > 16000 for body in bodies):
            raise ValueError("SNMP chunk exceeds spool limit.")
        if self.pending() + len(bodies) > MAX_ROWS:
            self.drop(1)
            return False
        try:
            self.conn.executemany("INSERT INTO samples(body) VALUES(?)", [(body,) for body in bodies])
            # Pending progress and the complete chunk group are one local
            # transaction. Only a subsequent exact controller confirmation
            # can publish a new continuation. Unknown/end restarts at root.
            if resume:
                self.conn.execute('DELETE FROM state WHERE key IN (?,?)', (state_key, self._pending_route_key(key)))
                if cursor is not None:
                    seq = self.conn.execute('SELECT MAX(seq) FROM samples').fetchone()[0]
                    digest = json.loads(bodies[-1])['rows'][0]['digest']
                    pending = dict(receipt=dict(key=key,seq=seq,sha256=digest),cursor=cursor)
                    self.conn.execute('INSERT INTO state(key,value) VALUES(?,?)',
                                      (self._pending_route_key(key),json.dumps(pending,sort_keys=True,allow_nan=False)))
            self.conn.commit()
        except sqlite3.Error as error:
            self.conn.rollback()
            if getattr(error,"sqlite_errorcode",None)!=sqlite3.SQLITE_FULL:
                raise
            self.storage_full=True
            self.drop(1)
            return False
        return True

    def batch(self):
        out=[]
        size=0
        for row in self.conn.execute("SELECT seq,body FROM samples ORDER BY seq LIMIT 50").fetchall():
            if size+len(row["body"].encode())>90000:
                break
            out.append({**json.loads(row["body"]),"seq":row["seq"]})
            size+=len(row["body"].encode())
        return out

    def acknowledge(self,sequence, *, requested=None, confirmed=None):
        from .r8_hold import require_unheld
        require_unheld()
        from .site_route_evidence import validate_resume_receipts
        if type(sequence) is not int or not 0 <= sequence < 2**63:
            raise ValueError("Invalid acknowledgement.")
        requested = validate_resume_receipts([] if requested is None else requested)
        confirmed = validate_resume_receipts([] if confirmed is None else confirmed)
        if any(ref not in requested or ref['seq'] > sequence for ref in confirmed):
            raise ValueError('Unexpected route confirmation')
        try:
            for ref in requested:
                if ref['seq'] > sequence:
                    continue  # not yet acknowledged, including a partial chunk upload
                pending = self._pending_route(ref['key'])
                if pending is None or pending['receipt'] != ref:
                    continue  # stale response or retired job
                self.conn.execute('DELETE FROM state WHERE key IN (?,?)',
                                  (self._pending_route_key(ref['key']), self._route_cursor_key(ref['key'])))
                if ref in confirmed:
                    self.conn.execute('INSERT INTO state(key,value) VALUES(?,?)',
                                      (self._route_cursor_key(ref['key']),json.dumps(pending['cursor'],sort_keys=True,allow_nan=False)))
            cur=self.conn.execute("DELETE FROM samples WHERE seq<=?",(sequence,))
            self.conn.commit()
        except BaseException:
            self.conn.rollback()
            raise
        if cur.rowcount:
            self.storage_full=False

    def close(self):
        self.conn.close()


def validate_config(config):
    parts=urllib.parse.urlsplit(str(config.get("controller") or ""))
    if parts.scheme != "https" and not (
            parts.scheme=="http" and parts.hostname in {"127.0.0.1","::1","localhost"}):
        raise ValueError("Use an HTTPS controller address. HTTP is allowed only on loopback.")
    if parts.username or parts.password or parts.query or parts.fragment or parts.path not in {"","/"}:
        raise ValueError("Use the controller base address without credentials, paths or query parameters.")
    if not config.get("token") or not config.get("site") or not config.get("generation"):
        raise ValueError("Install the complete collector setup generated by NetConfig.")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None


def exchange(config,method,payload=None):
    # An expendable process bounds DNS lookup and the complete HTTPS exchange too.
    request={"config":config,"method":method,"payload":payload}
    env=dict(os.environ)
    env["PYTHONPATH"]=str(Path(__file__).resolve().parent.parent)+os.pathsep+env.get("PYTHONPATH","")
    env["PYTHONDONTWRITEBYTECODE"]="1"
    result=subprocess.run([sys.executable,"-B","-m","netconfig.site_agent","--exchange"],
        input=json.dumps(request).encode(),stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
        env=env,timeout=12,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    if result.returncode or len(result.stdout)>4*1024*1024:
        raise ValueError("Controller exchange failed.")
    return json.loads(result.stdout)


def _exchange(request):
    from .r8_collector_retirement import admission
    with admission(request["config"].get("site")):
        return _exchange_admitted(request)


def _exchange_admitted(request):
    from .r8_hold import require_unheld
    require_unheld()
    config=request["config"]
    validate_config(config)
    method=request["method"]
    path="/api/v1/site-collector/"+("assignment" if method=="GET" else "results")
    query=urllib.parse.urlencode({"site":config["site"],"instance":config["instance"],"snmp_chunks":"1","snmp_routes":"1","snmp_route_neighbors":"1","snmp_route_metrics":"1","snmp_route_fib":"1","snmp_fib_resources":"1","snmp_positive_routes":"1","snmp_route_metric_resources":"1","snmp_route_withdrawal":"1","snmp_route_complete_scope":"1","snmp_route_neighbor_negative":"1","snmp_adjacency_lifecycle":"1","snmp_lldp_cache_stats":"1","snmp_entity_lifecycle":"1","snmp_entity_uuid":"1","snmp_route_large_sample":"1","snmp_route_large_pages":"1","snmp_route_resume_pages":"1","snmp_route_resume_confirmed":"1","snmp_route_legacy_neighbor_negative":"1","nxapi_reports":"1","ping_observers":"1"})
    body=json.dumps(request["payload"]).encode() if method!="GET" else None
    req=urllib.request.Request(config["controller"].rstrip("/")+path+"?"+query,data=body,method=method,
        headers={"Authorization":"Bearer "+config["token"],"Content-Type":"application/json"})
    context=ssl.create_default_context(cafile=config.get("ca_file") or None)
    opener=urllib.request.build_opener(NoRedirect(),urllib.request.HTTPSHandler(context=context))
    try:
        with opener.open(req,timeout=5) as response:
            data=response.read(4*1024*1024+1)
            if len(data)>4*1024*1024:
                raise ValueError("Controller response exceeds its limit.")
            return json.loads(data)
    except urllib.error.HTTPError as error:
        return {"http_error":error.code}


class Agent:
    def __init__(self,config,spool,*,clock=time.monotonic,transport=exchange,process_factory=CheckProcess):
        self.config={**config,"instance":spool.instance}
        self.spool,self.clock,self.transport,self.factory=spool,clock,transport,process_factory
        self.jobs,self.active,self.due={},{},{}
        self.next_contact,self.lease_until,self.next_send=0.0,0.0,0.0
        self.interval=60
        self.stop_pending=False
        self.status={"pending":spool.pending(),"last_contact":None,"state":"Not connected"}

    def _cancel(self):
        for process,_ in self.active.values():
            process.stop()
        self.active.clear()
        self.jobs.clear()
        self.due.clear()

    def _drain_stop(self):
        # Keep failed/uncertain handles for the next attempt. Never report a
        # drain just because a key disappeared from the assignment.
        self.jobs.clear()
        self.due.clear()
        for key,(process,_) in list(self.active.items()):
            try:
                process.stop()
                if not process.done():
                    continue
            except Exception:
                continue
            self.active.pop(key)
        return not self.active

    def _apply_site_stop(self,assignment):
        self.stop_pending=True
        self.lease_until=0
        drained=self._drain_stop()
        receipt=assignment['stop_check']
        if (assignment['jobs']!=[] or not isinstance(receipt,dict)
                or set(receipt)!={'id','challenge'} or not isinstance(receipt['id'],str)
                or not re.fullmatch(r'[a-f0-9]{32}',receipt['id'])
                or not isinstance(receipt['challenge'],str)
                or not re.fullmatch(r'[a-f0-9]{64}',receipt['challenge'])):
            raise ValueError('Invalid Site Stop-check assignment.')
        self.status.update(last_contact=time.time(),state="Site Stop-check waiting for tracked workers")
        if not drained:
            return
        self.spool.acknowledge(int(assignment['last_seq']))
        # The ordinary authenticated result channel carries a separate empty
        # receipt. The durable spool and route cursors are not cleared.
        reply=self.transport(self.config,"POST",{"generation":self.config["generation"],"samples":[],
                             "dropped":int(self.spool.get("dropped")),"stop_check_ack":receipt})
        if reply.get("stop_check_ack")==receipt and not reply.get("http_error"):
            self.status["state"]="Site Stop-check: tracked workers drained; receipt accepted"
        else:
            self.status["state"]="Site Stop-check: receipt not confirmed"

    def tick(self):
        from .r8_collector_retirement import admission
        with ExitStack() as stack:
            try:
                stack.enter_context(admission(self.config.get("site")))
            except PermissionError:
                self._cancel()
                self.lease_until=0
                self.status["state"]="Collector retirement HOLD"
                return self.status
            return self._tick_admitted()

    def _tick_admitted(self):
        from .r8_hold import require_unheld
        try:
            require_unheld()
        except RuntimeError:
            self._cancel()
            raise
        now=self.clock()
        if now>=self.next_contact:
            self.next_contact=now+30
            try:
                assignment=self.transport(self.config,"GET")
                if assignment.get("http_error"):
                    self._cancel()
                    self.lease_until=0
                    self.status["state"]="Access refused; check site setup"
                    return self.status
                if assignment["generation"] != self.config["generation"]:
                    raise ValueError("Setup changed")
                if "stop_check" in assignment:
                    self._apply_site_stop(assignment)
                    self.status["pending"]=self.spool.pending()
                    return self.status
                if self.stop_pending and not self._drain_stop():
                    self.status["state"]="Site Stop-check: prior tracked workers not drained"
                    return self.status
                new=_validate_assignment_jobs(assignment["jobs"],site=self.config.get("site"),generation=self.config.get("generation"))
                if assignment.get('route_resume_confirmation') != 1:
                    new = {key: job for key,job in new.items() if job.get('route_resume_pages') is not True}
                if any(j["kind"]=="nxapi" and (j["site"],j["generation"],j["instance"])!=(self.config["site"],self.config["generation"],self.config["instance"]) for j in new.values()):
                    raise ValueError("NX-API assignment scope changed")
                for key in list(self.active):
                    if key not in new or (self.jobs[key].get("kind") in {"snmp","nxapi"} and self.jobs[key] != new[key]):
                        self.active.pop(key)[0].stop()
                self.spool.prune_route_cursors(new)
                self.jobs=new
                self.interval=max(10,int(assignment["interval"]))
                self.lease_until=now+min(120,max(1,int(assignment["lease_seconds"])))
                self.spool.acknowledge(int(assignment["last_seq"]))
                self.stop_pending=False
                self.status.update(last_contact=time.time(),state="Connected")
            except Exception:
                self.status["state"]="Connection lost; pending results kept locally"
        now=self.clock()
        if self.stop_pending:
            # Never resume from an old lease or a failed/malformed refresh.
            self.status["pending"]=self.spool.pending()
            return self.status
        if (self.jobs or self.spool.pending()) and now<self.lease_until and now>=self.next_send:
            self.next_send=now+5
            try:
                requested = self.spool.route_confirmation_requests()
                payload = {"generation":self.config["generation"],"samples":self.spool.batch(),
                           "dropped":int(self.spool.get("dropped"))}
                if requested:
                    payload['route_confirmations'] = requested
                reply=self.transport(self.config,"POST",payload)
                if reply.get("http_error"):
                    self._cancel()
                    self.lease_until=0
                    self.status["state"]="Access refused; check site setup"
                elif "ack" in reply:
                    self.spool.acknowledge(reply["ack"],requested=requested,confirmed=reply.get('route_confirmations', []))
                    self.next_send=now+(1 if self.spool.pending() or self.spool.route_confirmation_requests() else 30)
            except Exception:
                self.status["state"]="Connection lost; pending results kept locally"
        now=self.clock()
        if now>=self.lease_until:
            self._cancel()
            self.status["state"]="Paused until controller connection returns"
        for key,(process,started) in list(self.active.items()):
            rows=None
            if getattr(process,"expired",False):
                process.stop()
                if self.jobs[key]["kind"] == "ping":
                    from .icmp import unknown
                    rows=[unknown("Site Ping exceeded its execution deadline.")]
                elif self.jobs[key]["kind"] == "snmp":
                    from .site_snmp import unknown
                    rows=unknown(self.jobs[key]["target"],job=self.jobs[key],reason="worker_deadline",unreturned=True)
                else:
                    rows=[{"kind":self.jobs[key]["kind"],"target":self.jobs[key]["target"],
                           "status":"unknown","value":None,"detail":"Site check exceeded its execution deadline."}]
            elif process.done():
                try:
                    rows=process.result()
                    if rows is None and self.jobs[key]["kind"] == "nxapi":
                        from .site_nxapi import unknown
                        rows=unknown(self.jobs[key])
                    if rows is None and self.jobs[key]["kind"] == "snmp":
                        from .site_snmp import unknown
                        rows=unknown(self.jobs[key]["target"],job=self.jobs[key],reason="invalid_snapshot",unreturned=True)
                except Exception:
                    if self.jobs[key]["kind"] == "ping":
                        from .icmp import unknown
                        rows=[unknown("Site Ping returned no valid result.")]
                    elif self.jobs[key]["kind"] == "snmp":
                        from .site_snmp import unknown
                        rows=unknown(self.jobs[key]["target"],job=self.jobs[key],reason="worker_failure",unreturned=True)
                    else:
                        rows=[{"kind":self.jobs[key]["kind"],"target":self.jobs[key]["target"],
                               "status":"unknown","value":None,"detail":"Site check returned no valid result."}]
            elif now-started>=_job_deadline(self.jobs[key]):
                process.stop()
                if self.jobs[key]["kind"] == "ping":
                    from .icmp import unknown
                    rows=[unknown("Site Ping exceeded its execution deadline.")]
                elif self.jobs[key]["kind"] == "snmp":
                    from .site_snmp import unknown
                    rows=unknown(self.jobs[key]["target"],job=self.jobs[key],reason="worker_deadline",unreturned=True)
                else:
                    rows=[{"kind":self.jobs[key]["kind"],"target":self.jobs[key]["target"],
                           "status":"unknown","value":None,"detail":"Site check exceeded its execution deadline."}]
            if rows is not None:
                if self.jobs[key]["kind"] == "snmp":
                    from .site_snmp import validate_result, unknown
                    try:
                        validate_result(self.jobs[key], rows)
                    except (ValueError, TypeError, KeyError, OverflowError):
                        rows = unknown(self.jobs[key]["target"],job=self.jobs[key],reason="invalid_snapshot",unreturned=True)
                if self.jobs[key]["kind"] == "nxapi":
                    from .site_nxapi import validate_result, unknown
                    try:
                        validate_result(self.jobs[key],rows)
                    except (ValueError,TypeError,KeyError,AttributeError):
                        rows=unknown(self.jobs[key])
                if self.jobs[key].get("chunked") and self.jobs[key]["kind"] == "snmp":
                    self.spool.append_snapshot(key,rows,time.time(),resume=self.jobs[key].get("route_resume_pages") is True)
                else:
                    self.spool.append(key,rows,time.time())
                self.active.pop(key)
        for key in list(self.due):
            if key not in self.jobs:
                self.due.pop(key)
        for key in self.jobs:
            self.due.setdefault(key,now)
        if self.spool.pending()>=MAX_ROWS or self.spool.storage_full:
            missed=0
            for key in self.jobs:
                if key not in self.active and self.due[key]<=now:
                    interval = _job_interval(self.jobs[key], self.interval)
                    steps=int((now-self.due[key])//interval)+1
                    missed+=steps
                    self.due[key]+=steps*interval
            if missed:
                self.spool.drop(missed)
                self.status["state"]="Local result limit reached; checks paused"
        else:
            for key in sorted(self.jobs,key=lambda key:self.due[key]):
                if len(self.active)>=8:
                    break
                if key in self.active or self.due[key]>now:
                    continue
                if self.jobs[key].get('route_resume_pages') is True and self.spool.route_waiting(key):
                    continue
                interval = _job_interval(self.jobs[key], self.interval)
                steps=int((now-self.due[key])//interval)+1
                self.due[key]+=steps*interval
                if steps>1:
                    self.spool.drop(steps-1)
                try:
                    work = dict(self.jobs[key])
                    if "site" in self.config:
                        work["_r8_collector_site"] = self.config["site"]
                    if work.get('route_resume_pages') is True:
                        from .site_route_evidence import RESUME_CURSOR
                        cursor = self.spool.route_cursor(key)
                        if cursor is not None:
                            work[RESUME_CURSOR] = cursor
                    if work["kind"] in {"ping", "snmp", "nxapi"}:
                        work["hard_deadline"] = _job_deadline(work)
                    self.active[key]=(self.factory(work),now)
                except Exception:
                    self.status["state"]="A site check could not start"
        self.status["pending"]=self.spool.pending()
        return self.status

    def close(self):
        self._cancel()


def main(argv=None):
    parser=argparse.ArgumentParser(description="NetConfig read-only site service checks")
    parser.add_argument("--config")
    parser.add_argument("--spool")
    parser.add_argument("--exchange",action="store_true",help=argparse.SUPPRESS)
    args=parser.parse_args(argv)
    from .r8_hold import require_unheld
    require_unheld()
    if args.exchange:
        request=json.loads(sys.stdin.buffer.read(200000))
        sys.stdout.write(json.dumps(_exchange(request),allow_nan=False))
        return
    if not args.config or not args.spool:
        parser.error("--config and --spool are required")
    source=Path(args.config)
    if os.name!="nt" and source.stat().st_mode & 0o077:
        raise ValueError("Collector setup contains a token. Restrict the file to its owner (mode 600).")
    config=json.loads(source.read_text(encoding="utf-8"))
    if config.get("enabled") is not True:
        print("Site collector is off.")
        return
    validate_config(config)
    with spool_lock(args.spool):
        spool=Spool(args.spool,config["generation"])
        agent=Agent(config,spool)
        previous=None
        try:
            while True:
                status=agent.tick()
                if status["state"]!=previous:
                    print(f'Site collector: {status["state"]}; pending {status["pending"]}',flush=True)
                    previous=status["state"]
                time.sleep(.25)
        finally:
            agent.close()
            spool.close()


if __name__=="__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
