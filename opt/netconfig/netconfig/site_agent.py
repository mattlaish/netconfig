"""Read-only site port/HTTP/TLS collector with a bounded durable local spool."""
from __future__ import annotations
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import secrets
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


@contextmanager
def spool_lock(path):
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
        self.conn.execute("UPDATE state SET value=CAST(value AS BIGINT)+? WHERE key='dropped'",(int(count),))
        self.conn.commit()

    def append(self,key,rows,observed_at):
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
        except sqlite3.OperationalError as error:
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

    def acknowledge(self,sequence):
        if not isinstance(sequence,int) or sequence<0:
            raise ValueError("Invalid acknowledgement.")
        cur=self.conn.execute("DELETE FROM samples WHERE seq<=?",(sequence,))
        self.conn.commit()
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
    config=request["config"]
    validate_config(config)
    method=request["method"]
    path="/api/v1/site-collector/"+("assignment" if method=="GET" else "results")
    query=urllib.parse.urlencode({"site":config["site"],"instance":config["instance"]})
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
        self.status={"pending":spool.pending(),"last_contact":None,"state":"Not connected"}

    def _cancel(self):
        for process,_ in self.active.values():
            process.stop()
        self.active.clear()
        self.jobs.clear()
        self.due.clear()

    def tick(self):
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
                new={job["key"]:job for job in assignment["jobs"]}
                if len(new)>500:
                    raise ValueError("Too many assigned checks")
                for key in list(self.active):
                    if key not in new:
                        self.active.pop(key)[0].stop()
                self.jobs=new
                self.interval=max(10,int(assignment["interval"]))
                self.lease_until=now+min(120,max(1,int(assignment["lease_seconds"])))
                self.spool.acknowledge(int(assignment["last_seq"]))
                self.status.update(last_contact=time.time(),state="Connected")
            except Exception:
                self.status["state"]="Connection lost; pending results kept locally"
        now=self.clock()
        if self.jobs and now<self.lease_until and now>=self.next_send:
            self.next_send=now+5
            try:
                reply=self.transport(self.config,"POST",{
                    "generation":self.config["generation"],"samples":self.spool.batch(),
                    "dropped":int(self.spool.get("dropped"))})
                if reply.get("http_error"):
                    self._cancel()
                    self.lease_until=0
                    self.status["state"]="Access refused; check site setup"
                elif "ack" in reply:
                    self.spool.acknowledge(reply["ack"])
                    self.next_send=now+(1 if self.spool.pending() else 30)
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
                rows=[{"kind":self.jobs[key]["kind"],"target":self.jobs[key]["target"],
                       "status":"unknown","value":None,"detail":"Site check exceeded its execution deadline."}]
            elif process.done():
                try:
                    rows=process.result()
                except Exception:
                    rows=[{"kind":self.jobs[key]["kind"],"target":self.jobs[key]["target"],
                           "status":"unknown","value":None,"detail":"Site check returned no valid result."}]
            elif now-started>=20:
                process.stop()
                rows=[{"kind":self.jobs[key]["kind"],"target":self.jobs[key]["target"],
                       "status":"unknown","value":None,"detail":"Site check exceeded its execution deadline."}]
            if rows is not None:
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
                    steps=int((now-self.due[key])//self.interval)+1
                    missed+=steps
                    self.due[key]+=steps*self.interval
            if missed:
                self.spool.drop(missed)
                self.status["state"]="Local result limit reached; checks paused"
        else:
            for key in sorted(self.jobs,key=lambda key:self.due[key]):
                if len(self.active)>=8:
                    break
                if key in self.active or self.due[key]>now:
                    continue
                steps=int((now-self.due[key])//self.interval)+1
                self.due[key]+=steps*self.interval
                if steps>1:
                    self.spool.drop(steps-1)
                try:
                    self.active[key]=(self.factory(self.jobs[key]),now)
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
