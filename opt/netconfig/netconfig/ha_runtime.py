"""Opt-in scheduler failover over PostgreSQL fencing and checked shared storage."""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import tempfile
import time
from .optional_features import enabled,primary_node
from .restore_fence import ha_rejoin_allowed


class HASupervisor:
    def __init__(self,manager):
        self.manager=manager
        self.verified_storage=False
        self.storage_id=None
        self.status={"ready":False,"state":"Starting","reason":"Waiting for peer storage verification",
                     "last_heartbeat":0.0,"storage_peers":[]}
        manager.ha_runtime=self

    def tick(self):
        m=self.manager
        self.status["site_snmp_failover"] = "off_or_unready"
        if not enabled(m,"high_availability"):
            self.status.update(ready=False,state="Off",reason="High availability is off.")
            return self.status
        if getattr(m.db,"dialect","sqlite")!="postgres" or not getattr(m.db,"distributed_capable",False):
            self.status.update(ready=False,state="Blocked",reason="High availability requires a PostgreSQL Core database.")
            return self.status
        if not ha_rejoin_allowed(m.paths.home):
            self.verified_storage=False
            self.status.update(ready=False,state="Blocked",reason="Local recovery epoch has no qualified shared HA custody/rejoin contract.")
            return self.status
        if not m.cluster_failure_domain:
            self.status.update(ready=False,state="Blocked",reason="Set a failure domain for this node.")
            return self.status
        try:
            if not m.ha.heartbeat():
                raise ValueError("The database ownership check failed.")
            root=Path(m.paths.home)/".ha-storage"
            root.mkdir(mode=0o700,exist_ok=True)
            identity=root/"identity"
            if not identity.exists():
                if self.storage_id is not None:
                    self.verified_storage=False
                    raise ValueError("Shared storage disappeared.")
                try:
                    with identity.open("x",encoding="utf-8") as stream:
                        stream.write(__import__("secrets").token_hex(32))
                except FileExistsError:
                    pass
            if identity.stat().st_size!=64:
                raise ValueError("Shared storage identity is invalid.")
            current_id=identity.read_text(encoding="utf-8")
            if self.storage_id is not None and self.storage_id!=current_id:
                self.verified_storage=False
                raise ValueError("Shared storage changed.")
            self.storage_id=current_id
            name=hashlib.sha256(m.cluster_node_id.encode()).hexdigest()+".json"
            body=json.dumps({"node":m.cluster_node_id,"instance":m.cluster_instance_id,"at":time.time()})
            fd,temporary=tempfile.mkstemp(dir=root,prefix=".heartbeat-")
            try:
                with os.fdopen(fd,"w",encoding="utf-8") as stream:
                    stream.write(body)
                os.replace(temporary,root/name)
            finally:
                if os.path.exists(temporary):
                    os.unlink(temporary)
            # Re-read our shared file; a lost/unwritable mount fails closed.
            if json.loads((root/name).read_text(encoding="utf-8"))["instance"]!=m.cluster_instance_id:
                raise ValueError("Shared storage identity changed.")
            peers=[]
            nodes=m.ha.nodes(90)
            for node in nodes:
                if node["node_id"]==m.cluster_node_id:
                    continue
                peer=root/(hashlib.sha256(node["node_id"].encode()).hexdigest()+".json")
                try:
                    if peer.stat().st_size>2048:
                        continue
                    proof=json.loads(peer.read_text(encoding="utf-8"))
                    if (proof["instance"]==node.get("instance_id") and time.time()-float(proof["at"])<90 and
                            str(node.get("failure_domain") or "") not in {"",m.cluster_failure_domain}):
                        peers.append(node["node_id"])
                except (OSError,ValueError,KeyError):
                    continue
            if peers:
                self.verified_storage=True
            self.status.update(ready=self.verified_storage,state="Participating" if self.verified_storage else "Waiting for peer",
                               reason="" if self.verified_storage else "A peer in another failure domain must verify the same shared data directory.",
                               last_heartbeat=time.monotonic(),storage_peers=peers)
        except Exception:
            self.status.update(ready=False,state="Blocked",reason="Database ownership or shared storage could not be verified.")
        if self.status.get("ready") and os.environ.get("NETCONFIG_SITE_SNMP_AUTO_FAILOVER") == "1":
            try:
                from .site_snmp_controller import automatic_authority_transfer
                self.status["site_snmp_failover"] = automatic_authority_transfer(m)
            except Exception:
                # An uncertain transaction is never immediately retried or
                # reported as success. The next heartbeat reads actual owner.
                self.status["site_snmp_failover"] = "blocked_or_uncertain"
        else:
            self.status["site_snmp_failover"] = "off_or_unready"
        return self.status


def scheduler_allowed(manager):
    standby=os.environ.get("NETCONFIG_HA_STANDBY","").lower() in {"1","true","yes"}
    if not enabled(manager,"high_availability"):
        owner=primary_node(manager)
        return not standby and (not owner or owner==getattr(manager,"cluster_owner_id",getattr(manager,"cluster_node_id",None)))
    if not ha_rejoin_allowed(manager.paths.home):
        return False
    runtime=getattr(manager,"ha_runtime",None)
    return bool(runtime and runtime.status["ready"] and
                time.monotonic()-runtime.status["last_heartbeat"]<30)


def supervisor(manager,stop):
    runtime=HASupervisor(manager)
    while not stop.is_set():
        runtime.tick()
        stop.wait(10)
