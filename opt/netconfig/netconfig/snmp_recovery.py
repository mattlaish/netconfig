"""Bounded local acquisition custody. Only an already admitted central SNMP poll
may resume; no network I/O, new authorization, Site replay or credential material.
"""
import hashlib
import hmac
import json
import time
from contextlib import ExitStack

from . import monitor_persistence as p
from .stop_checks import SNMP_BUNDLE_KEY, active

MAX_PAYLOAD_BYTES = 8 * 1024 * 1024
MAX_TOTAL_BYTES = 32 * 1024 * 1024
MAX_ROWS = 128
MAX_AGE = 300


class StageInvalid(ValueError):
    pass


def _request(manager, dev, flags):
    from dataclasses import asdict
    from .restore_fence import current
    # Bind the effective loaded acquisition/projection definitions, not just
    # profile version labels. No raw credential, external DSN or file contents
    # are persisted. The loaded catalog is the existing Manager's authority.
    profiles = [asdict(profile) for profile in manager.vendor_profiles.list()]
    index = manager.mibindex
    mappings = [index.oid_to_name, index.name_source, index.collection_objects, index._sorted]
    return hashlib.sha256(p._canonical(["central-snmp-stage-v2",dev["name"],dev["created"],dev["updated"],
        current(manager.paths.home),list(flags),
        {k:manager.settings.get(k) for k in ("snmp_port","snmp_timeout","snmp_poll_interval","network_intelligence_max_age_seconds")},
        profiles,mappings
    ])).hexdigest()


def require_request(manager, dev, flags, expected):
    if not hmac.compare_digest(_request(manager,dev,flags),expected):
        raise StageInvalid("SNMP acquisition definitions changed; run a fresh authorized check.")


def _admitted(manager, dev):
    # Caller owns the existing local claim, which also excludes participating
    # Stop-check writers. Do not turn a stored record into an execution grant.
    if (getattr(manager.db,"dialect",None)!="sqlite" or not getattr(manager,"_monitor_claims",None)
            or (dev["name"],SNMP_BUNDLE_KEY) not in manager._monitor_claims[1]):
        raise ValueError("Central SNMP recovery requires an admitted local poll.")
    exact=manager.inv.get(dev["name"])
    if (not exact or not exact.get("enabled") or not exact.get("snmp_version")
            or exact["created"]!=dev["created"] or exact["updated"]!=dev["updated"]
            or active(manager,dev["name"],key=SNMP_BUNDLE_KEY)):
        raise ValueError("Central SNMP recovery authority changed.")


def _proof_fields(category):
    return ("secret_ref","enable_ref") if category=="cdp" else ("snmp_ref",)


def stage(manager, dev, snapshots, flags, invalidate_interface, *, expected_request=None):
    """Commit a short-lived exact local acquisition before the canonical write.

    If no space/budget remains, use the existing direct atomic path. Only the
    canonical payloads that the existing raw writer accepts are staged; no raw
    Vault proofs, credentials, arbitrary callback, or worker environment.
    """
    if getattr(manager.db,"dialect",None)=="postgres":
        # Staged payloads are local acquisition custody by design and are not
        # in the shared schema. PostgreSQL uses the direct atomic cycle; after
        # a crash the pending marker forces a fresh acquisition instead.
        return False
    if expected_request is None:
        expected_request=_request(manager,dev,flags)
    require_request(manager,dev,flags,expected_request)
    if not p.history_space_available(manager.db.conn):
        return False
    now=time.time()
    if not snapshots or snapshots[0][0]!="system" or len(snapshots)>7:
        raise ValueError("Invalid central SNMP stage.")
    packed=[]
    categories=set()
    for category,payload,stamp,token,proof in snapshots:
        if category in categories or not now-MAX_AGE<=stamp<=now:
            # Long acquisitions retain the existing direct transaction path,
            # but do not create a durable replay window for stale data.
            return False
        categories.add(category)
        normalized,stamp,token,_,digest,_=p._prepare_snmp_raw(manager,dev,category,payload,
            observed_at=stamp,sample_token=token,credential_proof=proof)
        packed.append([category,normalized,stamp,token,digest])
    body=p._canonical({"samples":packed,"invalidate_interface":bool(invalidate_interface)}).decode("ascii")
    if len(body)>MAX_PAYLOAD_BYTES:
        return False
    conn=manager.db.conn
    with conn.lock, ExitStack() as stack:
        if any(dev.get(field) for category,*_ in snapshots for field in _proof_fields(category)):
            stack.enter_context(manager.vault.guard())
        with p.central_raw_write(manager,dev["name"]):
            _admitted(manager,dev)
            require_request(manager,dev,flags,expected_request)
            for (category,_,_,_,proof) in snapshots:
                current=p.central_credential_proof(manager,dev,_proof_fields(category))
                if proof is not None and current!=proof:
                    raise ValueError("Central SNMP credential authority changed.")
                if proof is None and any(value is not None for _,value in current):
                    raise ValueError("Central SNMP credential proof missing.")
            # Expiry is bounded and independent of canonical sample receipts.
            p.prune_receipts_and_closed_gaps(conn,now,staged=True)
            if conn.execute("SELECT 1 FROM monitor_snmp_staged WHERE device=?",(dev["name"],)).fetchone():
                raise ValueError("Existing central SNMP acquisition must be resolved first.")
            capacity=conn.execute("SELECT COUNT(*) AS n,COALESCE(SUM(length(payload)),0) AS bytes FROM monitor_snmp_staged").fetchone()
            if capacity["n"]>=MAX_ROWS or capacity["bytes"]+len(body)>MAX_TOTAL_BYTES:
                return False
            conn.execute("INSERT INTO monitor_snmp_staged(device,created_ts,expires_ts,request_digest,payload,payload_digest) VALUES(?,?,?,?,?,?)",
                (dev["name"],now,min(x[2] for x in packed)+MAX_AGE,expected_request,body,
                 hashlib.sha256(body.encode("ascii")).hexdigest()))
    return True


def apply(manager, dev, flags):
    """Resume an exact staged acquisition under current authority; atomic removal
    with successful original projection. No replay of ambiguous or stale input.
    A locked Vault leaves the stage intact for a later admitted poll.
    """
    if getattr(manager.db,"dialect",None)=="postgres":
        return None  # nothing is ever staged on PostgreSQL (see stage())
    conn=manager.db.conn
    with conn.lock, ExitStack() as stack:
        row=conn.execute("SELECT * FROM monitor_snmp_staged WHERE device=?",(dev["name"],)).fetchone()
        if not row:
            return None
        if any(dev.get(field) for field in ("snmp_ref","secret_ref","enable_ref")):
            stack.enter_context(manager.vault.guard())
        with p.central_raw_write(manager,dev["name"]):
            _admitted(manager,dev)
            current=conn.execute("SELECT * FROM monitor_snmp_staged WHERE device=?",(dev["name"],)).fetchone()
            if not current or dict(current)!=dict(row):
                raise ValueError("Central SNMP stage changed; retry.")
            now=time.time()
            bad=False
            try:
                text=row["payload"]
                if (not isinstance(text,str) or len(text)>MAX_PAYLOAD_BYTES or not row["created_ts"]<=now<=row["expires_ts"]
                        or row["expires_ts"]>row["created_ts"]+MAX_AGE
                        or row["request_digest"]!=_request(manager,dev,flags)
                        or not hmac.compare_digest(hashlib.sha256(text.encode("ascii")).hexdigest(),row["payload_digest"])):
                    raise StageInvalid("Invalid acquisition identity or expiry")
                envelope=json.loads(text)
                if (not isinstance(envelope,dict) or set(envelope)!={"samples","invalidate_interface"}
                        or type(envelope["invalidate_interface"]) is not bool or not isinstance(envelope["samples"],list)
                        or not 1<=len(envelope["samples"])<=7):
                    raise StageInvalid("Invalid acquisition envelope")
                snapshots=[];categories=set()
                for sample in envelope["samples"]:
                    if not isinstance(sample,list) or len(sample)!=5:
                        raise StageInvalid("Invalid acquisition member")
                    category,payload,stamp,token,digest=sample
                    if (not isinstance(category,str) or category in categories or not p.numeric(stamp)
                            or not now-MAX_AGE<=stamp<=now or not isinstance(digest,str)):
                        raise StageInvalid("Invalid acquisition identity")
                    categories.add(category)
                    # Vault/authority errors are not a reason to discard a
                    # possibly valid acquisition. A changed valid proof is.
                    proof=p.central_credential_proof(manager,dev,_proof_fields(category))
                    try:
                        _,_,_,_,actual,_=p._prepare_snmp_raw(manager,dev,category,payload,
                            observed_at=stamp,sample_token=token,credential_proof=proof)
                    except (ValueError,TypeError,OverflowError,RecursionError) as exc:
                        raise StageInvalid("Invalid acquisition member") from exc
                    if not hmac.compare_digest(digest,actual):
                        raise StageInvalid("Acquisition credential or content changed")
                    snapshots.append((category,payload,stamp,token,proof))
                if snapshots[0][0]!="system":
                    raise StageInvalid("Invalid acquisition ordering")
            except (StageInvalid,json.JSONDecodeError,UnicodeError,RecursionError):
                bad=True
            if bad:
                # A discarded stage is an uncommitted temporary acquisition,
                # not canonical history. Never fill it with new credentials.
                conn.execute("DELETE FROM monitor_snmp_staged WHERE device=?",(dev["name"],))
            else:
                def project():
                    if envelope["invalidate_interface"]:
                        manager.interface_channels.invalidate(dev["name"])
                    return manager._refresh_sensors_and_bridge_events(dev["name"],refresh_aggregate=flags[2])
                saved=p.persist_complete_snmp_cycle(manager,dev,snapshots,project)
                require_request(manager,dev,flags,row["request_digest"])
                if time.time()>row["expires_ts"]:
                    raise RuntimeError("Staged acquisition expired before commit")
                if conn.execute("DELETE FROM monitor_snmp_staged WHERE device=?",(dev["name"],)).rowcount!=1:
                    raise RuntimeError("Central SNMP stage completion lost identity.")
        if bad:
            raise StageInvalid("Stored acquisition expired or authority changed; run a fresh authorized check.")
        return snapshots,saved


def summary(manager,device):
    if getattr(manager.db,"dialect",None)!="sqlite":
        return None
    from .site_snmp_controller import ownership
    if ownership(manager,device):
        return None
    row=manager.db.conn.execute("SELECT created_ts,expires_ts FROM monitor_snmp_staged WHERE device=?",(device,)).fetchone()
    return dict(row) if row else None
