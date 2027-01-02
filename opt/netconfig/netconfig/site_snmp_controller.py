"""Controller-side bounded SITE-04 dispatch and complete-snapshot admission.

Credentials are resolved only from an explicit assigned device Vault reference.
The durable controller staging record contains observation data, never assignments.
"""
import base64
import hashlib
import json
import math
import time
from contextlib import contextmanager, ExitStack

from . import site_snmp, site04_disappearance as disappearance, site04_tombstones as tombstones
from . import site04_vendor_identity as vendor_identity
from . import site_snmp_quality as quality
from . import site04_adjacency as adjacency
from . import site04_entity as entity
from .icmp import target_host
from .optional_features import enabled
from .restore_fence import pair_current, current as recovery_epoch, ha_rejoin_allowed
from .r8_collector_retirement import guarded, admission
# Compatibility re-exports: existing Site/R8 callers retain the exact fence.
from .storage_transactions import (WRITE_FENCE, pg_fence, write_transaction,  # noqa: F401
                                   projection_transaction, table_present)

CHUNK_BYTES = 9000
MAX_SNAPSHOT = 512 * 1024
MAX_PARTS = math.ceil(MAX_SNAPSHOT / CHUNK_BYTES)
ARCHIVE_ROWS = 4096
ARCHIVE_BYTES = 64 * 1024 * 1024
ARCHIVE_SECONDS = 7 * 86400
HISTORY_TOPOLOGY_MAX_AGE = 900


@contextmanager
def credential_transaction(manager, *, guarded=True, projection=False):
    """Serialize participating Vault writes through the database commit.

    Local connection lock precedes the Vault lock; no network work in this scope.
    The existing PostgreSQL transaction fence remains the DB authority.
    """
    conn=manager.db.conn
    with conn.lock, ExitStack() as stack:
        # Do not make a disabled Site SNMP depend on Vault storage/locking.
        lock_vault=guarded and feature_enabled(manager,"site_snmp")
        if lock_vault:
            try:
                stack.enter_context(manager.vault.guard())
            except (OSError,RuntimeError):
                raise SiteSNMPUnavailable("Site SNMP Vault lock unavailable; retry.") from None
        scope=projection_transaction(conn) if projection else write_transaction(conn)
        with scope:
            if guarded and not lock_vault and feature_enabled(manager,"site_snmp"):
                raise SiteSNMPUnavailable("Site SNMP feature changed; retry.")
            yield conn




def feature_enabled(manager, feature):
    """No cached positive/negative policy can authorize a distributed write."""
    if getattr(manager.db, "dialect", "sqlite") != "postgres":
        return enabled(manager, feature)
    conn = manager.db.conn
    if not table_present(conn, "optional_feature_controls"):
        return False
    row = conn.execute("SELECT enabled FROM optional_feature_controls WHERE feature=?", (feature,)).fetchone()
    return bool(row and row["enabled"])


class SiteSNMPUnavailable(RuntimeError):
    """Retryable authority outage; never acknowledge evidence on a wrong node."""


def is_authority(manager):
    if getattr(manager.db, "dialect", "sqlite") != "postgres":
        return True
    conn = manager.db.conn
    # Local recovered state cannot authorize a known HA configuration or
    # retained HA witness; single-controller recovery remains supported.
    try:
        epoch = recovery_epoch(manager.paths.home)
        if epoch:
            from pathlib import Path
            import os
            if (feature_enabled(manager, "high_availability")
                    or os.path.lexists(Path(manager.paths.home) / ".ha-storage")
                    or (table_present(conn, "site_snmp_authority_witness") and
                        conn.execute("SELECT 1 FROM site_snmp_authority_witness WHERE id=1").fetchone())):
                return False
    except (OSError, RuntimeError):
        return False
    if not table_present(conn, "optional_ha_owner"):
        return False
    row = conn.execute("SELECT primary_node FROM optional_ha_owner WHERE id=1").fetchone()
    return bool(row and row["primary_node"] == manager.cluster_owner_id)


def vault_ready(manager):
    if not manager._vault_unlocked:
        return False
    try:
        manager.vault.site_snmp_assignment_digest(b"site-snmp-authority-check")
        return True
    except (ValueError, RuntimeError, OSError, TypeError, KeyError):
        return False


def require_authority(manager):
    from .site_contract import compatible, fence_ready
    if getattr(manager.db,"dialect","sqlite")=="postgres":
        if not compatible(manager):
            raise SiteSNMPUnavailable("SITE-04 controller contract mismatch; stop incompatible nodes and retry.")
        if not fence_ready(manager.db.conn):
            raise SiteSNMPUnavailable("SITE-04 database compatibility fence is missing or changed; retry after approved upgrade.")
    if not is_authority(manager) or not vault_ready(manager):
        raise SiteSNMPUnavailable("Site SNMP authority is unavailable; retain queued results and retry.")



def authority_proof(manager):
    """A fresh verified shared-storage witness and the exact unlocked Vault.

    A missing witness must not enable a transfer. Existing single-authority
    operation does not require an HA storage witness.
    """
    if not ha_rejoin_allowed(manager.paths.home):
        return None
    runtime=getattr(manager,"ha_runtime",None)
    if not runtime or not runtime.status.get("ready") or not runtime.verified_storage or not runtime.storage_id:
        return None
    if not 0 <= time.monotonic()-runtime.status.get("last_heartbeat",0) < 30 or not vault_ready(manager):
        return None
    from pathlib import Path
    try:
        path=Path(manager.paths.home)/".ha-storage"/"identity"
        if path.stat().st_size!=64 or path.read_text(encoding="utf-8")!=runtime.storage_id:
            return None
        return (runtime.storage_id,manager.vault.site_snmp_authority_proof())
    except (ValueError,RuntimeError,OSError,TypeError,KeyError):
        return None


def publish_authority_proof(manager, conn, proof):
    # Caller holds the shared transaction fence and has checked the same proof
    # on both sides of building the authorized jobs.
    if proof is None or not is_authority(manager):
        return
    conn.execute("INSERT INTO site_snmp_authority_witness(id,owner,storage_id,vault_proof) VALUES(1,?,?,?) ON CONFLICT(id) DO UPDATE SET owner=excluded.owner,storage_id=excluded.storage_id,vault_proof=excluded.vault_proof",(manager.cluster_owner_id,*proof))


def select_primary(manager):
    """Explicit operator handoff; never an automatic Vault failover election."""
    if getattr(manager.db,"dialect","sqlite")!="postgres":
        raise ValueError("Select a PostgreSQL Core database first.")
    if not ha_rejoin_allowed(manager.paths.home):
        raise ValueError("Site SNMP authority transfer refused: local recovery epoch has no qualified shared HA custody.")
    with credential_transaction(manager) as conn:
        row=conn.execute("SELECT primary_node FROM optional_ha_owner WHERE id=1").fetchone()
        if not row:
            raise ValueError("No existing primary authority is recorded.")
        old=row["primary_node"]
        target=manager.cluster_owner_id
        if old==target:
            return
        if feature_enabled(manager,"site_snmp"):
            from .site_contract import compatible, fence_ready
            if not compatible(manager,required=(old,)) or not fence_ready(conn):
                raise ValueError("Site SNMP authority transfer refused: incompatible controller contract.")
            proof=authority_proof(manager)
            witness=(conn.execute("SELECT owner,storage_id,vault_proof FROM site_snmp_authority_witness WHERE id=1").fetchone()
                     if table_present(conn,"site_snmp_authority_witness") else None)
            if (not proof or not witness or witness["owner"]!=old
                    or (witness["storage_id"],witness["vault_proof"])!=proof):
                raise ValueError("Site SNMP authority transfer refused: matching fresh shared storage and the previous authorized Vault revision are required.")
            # Recheck inside the same fence before changing ownership. A node
            # with a different Vault must not retire the old owner's pending jobs.
            if authority_proof(manager)!=proof:
                raise ValueError("Site SNMP authority transfer refused: Vault or storage changed.")
            conn.execute("UPDATE site_snmp_authority_witness SET owner=? WHERE id=1",(target,))
        conn.execute("UPDATE optional_ha_owner SET primary_node=? WHERE id=1",(target,))

def automatic_authority_transfer(manager):
    """Opt-in SITE-04 authority handoff, not database or Vault replication.

    Requires explicitly configured stable node IDs and homogeneous, trusted
    controllers. The old node session lock must be free, not merely stale.
    Acquire its transaction-scoped equivalent under the existing write fence;
    both locks are held until the ownership/witness commit. Never auto-failback.
    """
    import os
    if os.environ.get("NETCONFIG_SITE_SNMP_AUTO_FAILOVER") != "1":
        return "off"
    if (getattr(manager.db, "dialect", "sqlite") != "postgres"
            or not getattr(manager.db, "distributed_capable", False)):
        return "blocked_backend"
    target = getattr(manager, "cluster_owner_id", "")
    if (not target or target != manager.cluster_node_id
            or os.environ.get("NETCONFIG_NODE_ID") != target):
        return "blocked_identity"
    proof = authority_proof(manager)
    if not proof or not manager.ha.ensure_node_identity_fence():
        return "blocked_local_proof"
    with credential_transaction(manager) as conn:
        if not all(feature_enabled(manager, f) for f in ("high_availability", "site_collectors", "site_snmp")):
            return "off"
        if not table_present(conn, "optional_ha_owner") or not table_present(conn, "site_snmp_authority_witness"):
            return "blocked_no_witness"
        owner = conn.execute("SELECT primary_node FROM optional_ha_owner WHERE id=1").fetchone()
        if not owner:
            return "blocked_no_owner"
        old = owner["primary_node"]
        from .site_contract import compatible, fence_ready
        if not compatible(manager, required=(old,)):
            return "blocked_controller_contract"
        if not fence_ready(conn):
            return "blocked_database_fence"
        if old == target:
            return "primary"
        # The exact stable node name is also the name used by the existing
        # HA identity session lock. A legacy hostname-only owner has no match.
        previous = conn.execute("SELECT * FROM cluster_nodes WHERE node_id=?", (old,)).fetchone()
        local = conn.execute("SELECT * FROM cluster_nodes WHERE node_id=?", (target,)).fetchone()
        now = float(conn.execute("SELECT EXTRACT(EPOCH FROM clock_timestamp()) AS now").fetchone()["now"])
        if (not previous or not local or not previous["instance_id"]
                or local["instance_id"] != manager.cluster_instance_id or local["state"] != "ACTIVE"
                or not local["failure_domain"] or not previous["failure_domain"]
                or local["failure_domain"] != manager.cluster_failure_domain
                or local["failure_domain"] == previous["failure_domain"]
                or not 0 <= now-float(local["last_heartbeat_ts"]) < 30
                or not 90 <= now-float(previous["last_heartbeat_ts"])):
            return "blocked_node_evidence"
        witness = conn.execute("SELECT owner,storage_id,vault_proof FROM site_snmp_authority_witness WHERE id=1").fetchone()
        if not witness or witness["owner"] != old or (witness["storage_id"], witness["vault_proof"]) != proof:
            return "blocked_vault_revision"
        key = manager.db._lock_key(f"netconfig:cluster-node:{old}")
        lock = conn.execute("SELECT pg_try_advisory_xact_lock(?) AS locked", (key,)).fetchone()
        if not lock or not lock["locked"]:
            return "blocked_old_session"
        # The former node cannot register/reacquire its session fence while
        # this transaction holds the conflicting lock. Recheck proof and the
        # local identity before publishing. No automatic retry on lost commit.
        if authority_proof(manager) != proof or not manager.ha.ensure_node_identity_fence() or not compatible(manager,required=(old,)) or not fence_ready(conn):
            return "blocked_changed_proof"
        conn.execute("UPDATE site_snmp_authority_witness SET owner=? WHERE id=1 AND owner=?", (target,old))
        conn.execute("UPDATE optional_ha_owner SET primary_node=? WHERE id=1 AND primary_node=?", (target,old))
        manager.db.audit("system", "site_snmp_auto_authority", target, "previous=" + old)
        return "transferred"


def has_snmp_devices(manager, site):
    for row in manager.db.conn.execute("SELECT device FROM site_device_assignments WHERE site=?", (site,)).fetchall():
        dev = manager.inv.get(row["device"])
        if dev and dev.get("enabled") and dev.get("snmp_ref") and dev.get("snmp_version") in {"v2c", "v3"}:
            return True
    return False




def encode(rows):
    return json.dumps(rows, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def chunks(rows):
    body = encode(rows)
    if not 0 < len(body) <= MAX_SNAPSHOT:
        raise ValueError("SNMP snapshot exceeds the bounded transport limit.")
    digest = hashlib.sha256(body).hexdigest()
    count = math.ceil(len(body) / CHUNK_BYTES)
    return [[{"kind": "snmp_chunk", "target": rows[0]["target"], "digest": digest,
              "index": i, "count": count, "data": base64.b64encode(body[i*CHUNK_BYTES:(i+1)*CHUNK_BYTES]).decode("ascii")}]
            for i in range(count)]


def validate_chunk(job, rows):
    if not isinstance(rows, list) or len(rows) != 1 or not isinstance(rows[0], dict):
        raise ValueError("Invalid SNMP chunk envelope.")
    part = rows[0]
    if (set(part) != {"kind", "target", "digest", "index", "count", "data"}
            or part["kind"] != "snmp_chunk" or part["target"] != job["target"]
            or not isinstance(part["digest"], str) or len(part["digest"]) != 64
            or any(c not in "0123456789abcdef" for c in part["digest"])
            or type(part["index"]) is not int or type(part["count"]) is not int
            or not 0 <= part["index"] < part["count"] <= MAX_PARTS
            or not isinstance(part["data"], str) or len(part["data"]) > 12000):
        raise ValueError("Invalid SNMP chunk fields.")
    try:
        data = base64.b64decode(part["data"], validate=True)
    except (ValueError, TypeError):
        raise ValueError("Invalid SNMP chunk encoding.") from None
    if not 0 < len(data) <= CHUNK_BYTES or (part["index"] < part["count"]-1 and len(data) != CHUNK_BYTES):
        raise ValueError("Invalid SNMP chunk size.")
    return part, data


def dispatch_note(diagnostics, reason, count=1):
    """Response-local fixed reason counts, never device names, secrets or exceptions."""
    if diagnostics is not None and count:
        diagnostics[reason] = diagnostics.get(reason, 0) + count


def credential_jobs(manager, dev, state, *, include_routes=True, include_route_neighbors=True, diagnostics=None):
    if not feature_enabled(manager,"site_snmp") or not feature_enabled(manager,"site_collectors"):
        dispatch_note(diagnostics, 'feature_disabled')
        return []
    if not dev.get("enabled"):
        dispatch_note(diagnostics, 'device_disabled')
        return []
    if not dev.get("snmp_ref"):
        dispatch_note(diagnostics, 'credential_reference_not_configured')
        return []
    # Secret content, mapping and epoch must come from one authenticated revision.
    try:
        with admission(state["site"]), manager.db.conn.lock, manager.vault.guard():
            return _credential_jobs(manager, dev, state, include_routes=include_routes,
                                    include_route_neighbors=include_route_neighbors, diagnostics=diagnostics)
    except (ValueError, TypeError, KeyError, RuntimeError, OSError):
        dispatch_note(diagnostics, 'assignment_unavailable')
        return []


def _credential_jobs(manager, dev, state, *, include_routes=True, include_route_neighbors=True, diagnostics=None):
    """Return only supported, explicit read-only Vault assignments; no default community."""
    if not feature_enabled(manager, "site_snmp") or not feature_enabled(manager, "site_collectors"):
        dispatch_note(diagnostics, 'feature_disabled')
        return []
    if not dev.get("enabled") or not dev.get("snmp_ref"):
        dispatch_note(diagnostics, 'device_or_reference_unavailable')
        return []
    if dev.get("snmp_version") not in {"v2c", "v3"}:
        dispatch_note(diagnostics, 'unsupported_snmp_version')
        return []
    if not is_authority(manager):
        dispatch_note(diagnostics, 'authority_unavailable')
        return []
    if not vault_ready(manager):
        dispatch_note(diagnostics, 'vault_unavailable')
        return []
    from . import site_roster
    member=site_roster.job_membership(manager.db.conn,state["site"],state["generation"],dev["name"])
    if not member:
        dispatch_note(diagnostics, 'membership_unavailable')
        return []
    try:
        try:
            secret = manager.vault.get_secret(dev["snmp_ref"])
        except KeyError:
            dispatch_note(diagnostics, 'credential_reference_missing')
            return []
        version = dev["snmp_version"]
        if version == "v2c":
            community = secret.get("community") or secret.get("snmp_community")
            if not community:
                dispatch_note(diagnostics, "credential_material_missing")
                return []
            credential = {"community": community}
        else:
            credential = dict(username=secret.get("snmp_user") or secret.get("username") or "",
                              auth_proto=secret.get("snmp_auth_proto"), auth_pass=secret.get("snmp_auth_pass"),
                              priv_proto=secret.get("snmp_priv_proto"), priv_pass=secret.get("snmp_priv_pass"))
        interval = max(10, min(86400, int(manager.settings.get("snmp_poll_interval") or 300)))
        common = dict(kind="snmp", device=dev["name"], host=target_host(dev["host"]),
                      port=int(secret.get("snmp_port") or manager.settings.get("snmp_port", 161)),
                      version=version, credential=credential, timeout=float(manager.settings.get("snmp_timeout", 2)),
                      interval_seconds=interval, chunked=True)
        # Never print or persist the credential when deriving the identity. The
        # generation and secret-dependent HMAC fence changed credential material.
        def build(target, **extra):
            job = dict(common, target=target, **extra)
            # Membership epoch changes on rename, disable/re-enable or reconfiguration.
            identity = [state["generation"], dev["snmp_ref"], job, member["managed_id"], member["member_since"]]
            if target == "vendor" and vendor_identity.enabled(job):
                identity.append(str(facts.get("sysobjectid", "")))
            if target == "vendor" and profile:
                # Mapping changes may keep the same OID roots but change meaning.
                # Bind the job to semantics, not machine-specific profile paths.
                from dataclasses import asdict
                spec = asdict(profile)
                spec.pop("source_path", None)
                identity.append(json.dumps(spec, sort_keys=True, ensure_ascii=True))
            payload = encode(identity)
            job["key"] = manager.vault.site_snmp_assignment_digest(payload, reference=dev["snmp_ref"])
            return site_snmp.validate_job(job)
        import os
        jobs = [build("system"), build("interfaces", **({'positive_interfaces': True}
                if os.environ.get('NETCONFIG_SITE04_POSITIVE_INTERFACES') == '1' else {}))]
        from .manager import _dtypes_m
        if "network" in _dtypes_m(dev):
            for k in ("ip_neighbors", "vlan_fdb", "lldp", "cdp", "identity"):
                extra = {"positive_network_resources": True} if k != "identity" and os.environ.get("NETCONFIG_SITE04_POSITIVE_NETWORK_RESOURCES") == "1" else {}
                if k == "identity" and os.environ.get("NETCONFIG_SITE04_POSITIVE_VENDOR_IDENTITY") == "1":
                    extra[vendor_identity.FLAG] = True
                if (extra and k in disappearance.CATEGORIES and version == 'v3'
                        and os.environ.get('NETCONFIG_SITE04_SCOPED_DISAPPEARANCE') == '1'):
                    from .snmp import V3Params
                    if V3Params(**credential).auth_proto:
                        extra[disappearance.FLAG] = True
                        if k == "vlan_fdb" and os.environ.get("NETCONFIG_SITE04_EXTENDED_NEGATIVE_AUTHORITY") == "1":
                            extra[disappearance.EXTENDED] = True
                if (extra.get('positive_network_resources') and k in adjacency.CATEGORIES and version=='v3'
                        and os.environ.get(adjacency.ENV)=='1'):
                    from .snmp import V3Params
                    if V3Params(**credential).auth_proto:
                        extra[adjacency.FLAG]=True
                        if k=='lldp' and os.environ.get(adjacency.STATS_ENV)=='1':
                            extra[adjacency.STATS_FLAG]=True
                if (k=='identity' and extra.get(vendor_identity.FLAG) and version=='v3'
                        and os.environ.get(entity.ENV)=='1'):
                    from .snmp import V3Params
                    if V3Params(**credential).auth_proto:
                        extra[entity.FLAG]=True
                        if os.environ.get(entity.UUID_ENV)=='1':
                            extra[entity.UUID_FLAG]=True
                jobs.append(build(k, **extra))
            if include_routes:
                try:
                    if getattr(manager.db,"dialect","sqlite")=="postgres":
                        require_authority(manager)
                    from .site_route_evidence import configured_scopes, route_context_limit, LARGE_SAMPLE_FLAG, LARGE_SAMPLE_ENV, LARGE_PAGES_FLAG, LARGE_PAGES_ENV, RESUME_FLAG, RESUME_ENV
                    scopes=configured_scopes(secret,limit=route_context_limit())
                    import os
                    from .site_vendor_fib import cisco_oid
                    fib_enabled=(os.environ.get("NETCONFIG_SITE04_VENDOR_FIB")=="1" and cisco_oid((manager.inv.get_facts(dev["name"]) or {}).get("sysobjectid")))
                    from .site_fib_resources import vendor as resource_vendor
                    resources = resource_vendor((manager.inv.get_facts(dev["name"]) or {}).get("sysobjectid")) if os.environ.get("NETCONFIG_SITE04_FIB_RESOURCES")=="1" else None
                    positive_routes = {"positive_route_resources": True} if os.environ.get("NETCONFIG_SITE04_POSITIVE_ROUTE_RESOURCES") == "1" else {}
                    metric_resources = {'route_metrics':True,'route_metric_resources':True} if positive_routes and os.environ.get('NETCONFIG_SITE04_ROUTE_METRIC_RESOURCES')=='1' else {}
                    from . import site04_route_withdrawal as withdrawal, site04_route_complete as complete_scope
                    from .snmp import V3Params
                    negative = bool(positive_routes and version=="v3" and V3Params(**credential).auth_proto and os.environ.get(withdrawal.ENV)=="1")
                    complete = negative and os.environ.get(complete_scope.ENV)=="1"
                    large_sample=bool(positive_routes and version=='v3' and V3Params(**credential).auth_proto and os.environ.get(LARGE_SAMPLE_ENV)=='1')
                    large_pages=large_sample and os.environ.get(LARGE_PAGES_ENV)=='1'
                    from .site04_durable_inventory import FLAG as durable_route_flag
                    resume=large_pages and os.environ.get(RESUME_ENV)=='1' and os.environ.get(durable_route_flag)=='1'
                    route_jobs=[build("routes",**({RESUME_FLAG:True} if resume and scope else {}),**({LARGE_PAGES_FLAG:True} if large_pages and scope else {}),**({LARGE_SAMPLE_FLAG:True} if large_sample and scope else {}),**({complete_scope.FLAG:True} if complete and scope else {}),**({withdrawal.FLAG:True} if negative and scope else {}),**positive_routes,**metric_resources,**({"route_scope":scope} if scope else {}),**({"route_fib":True} if fib_enabled and scope else {}),**({"route_fib_resources":resources} if resources and scope else {})) for scope in scopes]
                    jobs.extend(route_jobs)
                    if include_route_neighbors:
                        from . import site04_neighbor_negative as neighbor_negative
                        neighbor_mode=bool(positive_routes and version=='v3' and V3Params(**credential).auth_proto and os.environ.get(neighbor_negative.ENV)=='1')
                        legacy_mode=bool(neighbor_mode and os.environ.get(neighbor_negative.LEGACY_ENV)=='1')
                        jobs.extend(build("route_neighbors",route_scope=scope,**positive_routes,**({neighbor_negative.FLAG:True} if neighbor_mode else {}),**({neighbor_negative.LEGACY_FLAG:True} if legacy_mode else {})) for scope in scopes if scope)
                except SiteSNMPUnavailable:
                    dispatch_note(diagnostics, 'route_authority_unavailable')
                except ValueError:
                    dispatch_note(diagnostics, 'route_mapping_or_assignment_invalid')
                    # Invalid mapping or assignment cannot authorize routes.
        facts = manager.inv.get_facts(dev["name"]) or {}
        profile = manager.vendor_profiles.match(facts.get("sysobjectid", ""))
        from .vendor_profiles import collection_specs
        specs = collection_specs(profile) if profile else manager.mibindex.collection_roots(facts.get("sysobjectid", ""), max_roots=12)
        roots = [{"root": str(s["root"]).lstrip("."), "max_values": int(s.get("max_values", 80))} for s in specs]
        if roots:
            # Do not silently truncate a profile that exceeds the supported budget.
            try:
                jobs.append(build("vendor", roots=roots, **({vendor_identity.FLAG: True} if os.environ.get("NETCONFIG_SITE04_POSITIVE_VENDOR_IDENTITY") == "1" else {})))
            except ValueError:
                dispatch_note(diagnostics, 'vendor_profile_or_budget_invalid')
        else:
            dispatch_note(diagnostics, 'vendor_roots_unavailable')
        return jobs
    except (ValueError, TypeError, KeyError, RuntimeError, OSError):
        dispatch_note(diagnostics, 'assignment_invalid_or_unavailable')
        return []


def ensure_schema(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS site_snmp_projection (device TEXT NOT NULL,category TEXT NOT NULL,epoch TEXT NOT NULL,job_key TEXT NOT NULL,observed_at DOUBLE PRECISION NOT NULL,managed_id TEXT NOT NULL DEFAULT '',member_since DOUBLE PRECISION NOT NULL DEFAULT 0,PRIMARY KEY(device,category))")
    # Additive migration: prior markers remain evidence, never guessed to be
    # projections of the newly recorded administrative identity.
    if getattr(conn,"dialect","sqlite")=="postgres":
        columns={r["column_name"] for r in conn.execute("SELECT column_name FROM information_schema.columns WHERE table_schema=current_schema() AND table_name='site_snmp_projection'").fetchall()}
    else:
        columns={r["name"] for r in conn.execute("PRAGMA table_info(site_snmp_projection)").fetchall()}
    for column,definition in (("managed_id","TEXT NOT NULL DEFAULT ''"),("member_since","DOUBLE PRECISION NOT NULL DEFAULT 0")):
        if column not in columns:
            conn.execute(f"ALTER TABLE site_snmp_projection ADD COLUMN {column} {definition}")
    conn.execute("CREATE TABLE IF NOT EXISTS site_snmp_assembly (site TEXT PRIMARY KEY,generation TEXT NOT NULL,"
                 "job_key TEXT NOT NULL,observed_at DOUBLE PRECISION NOT NULL,digest TEXT NOT NULL,"
                 "part_count INTEGER NOT NULL,next_index INTEGER NOT NULL,last_seq BIGINT NOT NULL,body TEXT NOT NULL)")
    conn.execute("CREATE TABLE IF NOT EXISTS site_snmp_pending (site TEXT NOT NULL,generation TEXT NOT NULL,instance TEXT NOT NULL,"
                 "device TEXT NOT NULL,category TEXT NOT NULL,job_key TEXT NOT NULL,observed_at DOUBLE PRECISION NOT NULL,"
                 "seq BIGINT NOT NULL,body TEXT NOT NULL,status TEXT NOT NULL,PRIMARY KEY(site,generation,seq))")
    conn.execute("CREATE TABLE IF NOT EXISTS site_snmp_observations (site TEXT NOT NULL,device TEXT NOT NULL,"
                 "category TEXT NOT NULL,generation TEXT NOT NULL,instance TEXT NOT NULL,job_key TEXT NOT NULL,"
                 "observed_at DOUBLE PRECISION NOT NULL,seq BIGINT NOT NULL,body TEXT NOT NULL,status TEXT NOT NULL,"
                 "projected INTEGER NOT NULL DEFAULT 0,PRIMARY KEY(site,device,category))")
    conn.execute("CREATE TABLE IF NOT EXISTS site_snmp_history (site TEXT NOT NULL,generation TEXT NOT NULL,instance TEXT NOT NULL,"
                 "device TEXT NOT NULL,category TEXT NOT NULL,job_key TEXT NOT NULL,observed_at DOUBLE PRECISION NOT NULL,"
                 "seq BIGINT NOT NULL,body TEXT NOT NULL,status TEXT NOT NULL,disposition TEXT NOT NULL,"
                 "PRIMARY KEY(site,generation,seq))")
    tombstones.ensure_schema(conn)
    from . import site04_durable_inventory
    site04_durable_inventory.ensure_schema(conn)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_site_snmp_history_source ON site_snmp_history(site,generation,instance,device,category,job_key,observed_at)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_site_snmp_history_age ON site_snmp_history(observed_at)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_site_snmp_history_timeline ON site_snmp_history(site,observed_at,generation,seq)")
    conn.execute("CREATE TABLE IF NOT EXISTS site_snmp_history_stats(site TEXT PRIMARY KEY,capacity_evicted BIGINT NOT NULL DEFAULT 0)")
    conn.execute("CREATE TABLE IF NOT EXISTS site_snmp_authority_witness(id INTEGER PRIMARY KEY,owner TEXT NOT NULL,storage_id TEXT NOT NULL,vault_proof TEXT NOT NULL)")


def accept(conn, site, state, job, seq, ts, rows):
    """Inside ordered ingest transaction. No canonical writes until the whole snapshot is valid."""
    part, data = validate_chunk(job, rows)
    key = job["key"]
    record = conn.execute("SELECT * FROM site_snmp_assembly WHERE site=?", (site,)).fetchone()
    if part["index"] == 0:
        body = data
    else:
        if (not record or record["generation"] != state["generation"] or record["job_key"] != key
                or record["observed_at"] != ts or record["digest"] != part["digest"]
                or record["part_count"] != part["count"] or record["next_index"] != part["index"]
                or record["last_seq"] + 1 != seq):
            raise ValueError("SNMP snapshot continuation is missing or out of order.")
        body = base64.b64decode(record["body"], validate=True) + data
    if len(body) > MAX_SNAPSHOT:
        raise ValueError("SNMP snapshot exceeds controller budget.")
    if part["index"] + 1 < part["count"]:
        conn.execute("INSERT INTO site_snmp_assembly(site,generation,job_key,observed_at,digest,part_count,next_index,last_seq,body) "
                     "VALUES(?,?,?,?,?,?,?,?,?) ON CONFLICT(site) DO UPDATE SET generation=excluded.generation,job_key=excluded.job_key,"
                     "observed_at=excluded.observed_at,digest=excluded.digest,part_count=excluded.part_count,next_index=excluded.next_index,"
                     "last_seq=excluded.last_seq,body=excluded.body",
                     (site,state["generation"],key,ts,part["digest"],part["count"],part["index"]+1,seq,base64.b64encode(body).decode("ascii")))
        return
    if hashlib.sha256(body).hexdigest() != part["digest"]:
        raise ValueError("SNMP complete snapshot digest mismatch.")
    try:
        complete = json.loads(body)
        site_snmp.validate_result(job, complete)
    except (ValueError, TypeError, KeyError, OverflowError):
        raise ValueError("Invalid complete SNMP snapshot.") from None
    conn.execute("DELETE FROM site_snmp_assembly WHERE site=?", (site,))
    # Keep every completed sample until it has been projected (or explicitly
    # classified as stale/retired). Do not coalesce multiple live samples in a POST.
    budget=conn.execute("SELECT COUNT(*) AS n,COALESCE(SUM(LENGTH(body)),0) AS size FROM site_snmp_pending WHERE site=?",(site,)).fetchone()
    if budget["n"]>=500 or budget["size"]+len(body)>64*1024*1024:
        raise ValueError("Site SNMP pending snapshot limit reached; results remain queued at collector.")
    conn.execute("INSERT INTO site_snmp_pending(site,device,category,generation,instance,job_key,observed_at,seq,body,status) VALUES(?,?,?,?,?,?,?,?,?,?)",
                 (site,job["device"],job["target"],state["generation"],state["instance"],key,ts,seq,body.decode("ascii"),complete[0]["status"]))


def _save_latest(conn, raw):
    conn.execute("INSERT INTO site_snmp_observations(site,device,category,generation,instance,job_key,observed_at,seq,body,status,projected) "
                 "VALUES(?,?,?,?,?,?,?,?,?,?,0) ON CONFLICT(site,device,category) DO UPDATE SET generation=excluded.generation,"
                 "instance=excluded.instance,job_key=excluded.job_key,observed_at=excluded.observed_at,seq=excluded.seq,body=excluded.body,status=excluded.status,projected=0 "
                 "WHERE site_snmp_observations.observed_at < excluded.observed_at OR "
                 "(site_snmp_observations.generation=excluded.generation AND site_snmp_observations.seq=excluded.seq)",
                 tuple(raw[k] for k in ("site","device","category","generation","instance","job_key","observed_at","seq","body","status")))


def _archive(conn, raw, disposition, ledger="", previous_mapping=None):
    # Keep raw evidence from admitted samples, including historical Unknowns.
    # Expire age first; cap bytes/rows explicitly and count capacity eviction.
    if raw["observed_at"] < time.time() - ARCHIVE_SECONDS:
        return
    written=conn.execute("INSERT INTO site_snmp_history(site,generation,instance,device,category,job_key,observed_at,seq,body,status,disposition,resource_ledger) "
                 "VALUES(?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(site,generation,seq) DO NOTHING",
                 tuple(raw[k] for k in ("site","generation","instance","device","category","job_key","observed_at","seq","body","status"))+(disposition,ledger))
    if ledger and written.rowcount != 1:
        raise RuntimeError("Resource lifecycle archive collision; transaction must roll back")
    if written.rowcount == 1 and (ledger or previous_mapping is not None):
        from . import site04_permanent_ledger
        site04_permanent_ledger.applied(conn, raw, disposition, ledger, previous=previous_mapping)
    if written.rowcount == 1 and raw["category"] in {"routes", "route_neighbors", "lldp", "cdp", "identity"}:
        from . import site04_durable_inventory
        site04_durable_inventory.record(conn, raw, disposition)
    site = raw["site"]
    conn.execute("DELETE FROM site_snmp_history WHERE site=? AND observed_at<?", (site,time.time()-ARCHIVE_SECONDS))
    budget = conn.execute("SELECT COUNT(*) AS n,COALESCE(SUM(LENGTH(body)+LENGTH(resource_ledger)),0) AS size FROM site_snmp_history WHERE site=?",(site,)).fetchone()
    n, size, evicted = budget["n"], budget["size"], 0
    while n > ARCHIVE_ROWS or size > ARCHIVE_BYTES:
        oldest = conn.execute("SELECT generation,seq,LENGTH(body)+LENGTH(resource_ledger) AS size FROM site_snmp_history WHERE site=? ORDER BY observed_at,generation,seq LIMIT 1", (site,)).fetchone()
        conn.execute("DELETE FROM site_snmp_history WHERE site=? AND generation=? AND seq=?",(site,oldest["generation"],oldest["seq"]))
        n -= 1
        size -= oldest["size"]
        evicted += 1
    if evicted:
        conn.execute("INSERT INTO site_snmp_history_stats(site,capacity_evicted) VALUES(?,?) ON CONFLICT(site) DO UPDATE SET capacity_evicted=site_snmp_history_stats.capacity_evicted+excluded.capacity_evicted",(site,evicted))



TOPOLOGY_HISTORY_CATEGORIES = ("interfaces", "ip_neighbors", "vlan_fdb", "lldp", "cdp", "identity", "routes", "route_neighbors")


def topology_history(manager, site, *, device="", before=None, limit=50, all_categories=False, lifecycle_only=False):
    """Retained observation timeline, not a reconstructed historical network graph.

    Metadata only: never load all raw snapshot bodies to render a list page.
    The cursor is a full stable ordering key, including across generations.
    """
    conn = manager.db.conn
    if not table_present(conn, "site_snmp_history"):
        return []
    categories=tuple(sorted(site_snmp.CATEGORIES))+ ("nxapi_report",) if all_categories else TOPOLOGY_HISTORY_CATEGORIES
    where = "site=? AND observed_at>=? AND category IN ("+",".join("?" for _ in categories)+")"
    args = (site,time.time()-ARCHIVE_SECONDS,*categories)
    if lifecycle_only:
        # Include legacy applied-removal receipts, explicitly labelled unavailable
        # in detail; a list filter never fabricates exact tombstone records.
        where += " AND (disposition='scoped_disappearance'" + (" OR resource_ledger<>''" if tombstones.column_present(conn) else "") + ")"
    if device:
        where += " AND device=?"
        args += (device,)
    if before is not None:
        ts, generation, seq = before
        where += " AND (observed_at<? OR (observed_at=? AND (generation<? OR (generation=? AND seq<?))))"
        args += (ts,ts,generation,generation,seq)
    return [dict(r) for r in conn.execute("SELECT site,generation,instance,device,category,observed_at,seq,status,disposition FROM site_snmp_history WHERE "+where+" ORDER BY observed_at DESC,generation DESC,seq DESC LIMIT ?",args+(max(1,min(51,int(limit))),)).fetchall()]


def topology_history_detail(manager, site, generation, seq, *, all_categories=False):
    conn = manager.db.conn
    if not table_present(conn, "site_snmp_history"):
        return None
    categories=tuple(sorted(site_snmp.CATEGORIES))+ ("nxapi_report",) if all_categories else TOPOLOGY_HISTORY_CATEGORIES
    ledger_column="resource_ledger" if tombstones.column_present(conn) else "'' AS resource_ledger"
    row=conn.execute("SELECT site,generation,instance,device,category,observed_at,seq,status,disposition,body,"+ledger_column+" FROM site_snmp_history WHERE site=? AND generation=? AND seq=? AND observed_at>=? AND category IN ("+",".join("?" for _ in categories)+")",(site,generation,seq,time.time()-ARCHIVE_SECONDS,*categories)).fetchone()
    if not row:
        return None
    result=dict(row)
    result["body"]=json.loads(result["body"])
    if result["category"] in vendor_identity.CATEGORIES:
        view = _vendor_identity_history_view(conn,result)
        if view is not None:
            result["vendor_identity_resources"] = view
    if result["category"]=='identity':
        view=entity.historical_view(conn,result,time.time()-ARCHIVE_SECONDS)
        if view is not None:
            result['entity_lifecycle']=view
    if result["category"] in adjacency.CATEGORIES:
        view=adjacency.historical_view(conn,result,time.time()-ARCHIVE_SECONDS)
        if view is not None:
            result["adjacency_lifecycle"]=view
    ledger=tombstones.read(result.pop("resource_ledger"),result["category"],disposition=result["disposition"],seq=result["seq"],observed_at=result["observed_at"])
    if ledger:
        result["resource_lifecycle"]=ledger
    elif result["disposition"] == "scoped_disappearance":
        result["resource_lifecycle_unavailable"]=True
    if result["status"] == "unknown":
        from .site_snmp_quality import archived_diagnostic
        body = result["body"]
        result["unknown_diagnostic"] = archived_diagnostic(body[0] if isinstance(body,list) and len(body)==1 else {},result["category"])
    from .site_snmp_quality import archived_coverage, archived_resources
    body = result['body']
    coverage = archived_coverage(body[0] if isinstance(body,list) and len(body)==1 else {},result['category'])
    if coverage:
        result['table_coverage'] = coverage
    resources = archived_resources(body[0] if isinstance(body,list) and len(body)==1 else {},result['category'])
    if resources:
        result['resource_coverage'] = resources
    if isinstance(body,list) and len(body)==1 and isinstance(body[0],dict) and body[0].get('positive_only') is True:
        result['coverage_scope'] = 'positive_resources_only'
    if isinstance(body,list) and len(body)==1 and isinstance(body[0],dict):
        report = disappearance.archived(result['category'],body[0])
        if report is not None:
            result['resource_authority'] = report
            result['scoped_disappearance_applied'] = result['disposition'] == 'scoped_disappearance'
    return result


def _vendor_identity_history_view(conn, record):
    """Display a bounded OID comparison; never a mutation or absence authority."""
    body = record['body']
    if not isinstance(body,list) or len(body)!=1 or not isinstance(body[0],dict):
        return None
    current=body[0]
    if current.get('positive_only') is not True and current.get('status')!='unknown':
        return None
    # Job key is intentionally not exposed in the UI. Recover it from the
    # exact selected receipt, then compare only the immediate unique predecessor.
    key=conn.execute("SELECT job_key FROM site_snmp_history WHERE site=? AND generation=? AND seq=?",(record['site'],record['generation'],record['seq'])).fetchone()
    if not key:
        return None
    args=(record['site'],record['generation'],record['instance'],record['device'],record['category'],key['job_key'],record['observed_at'],time.time()-ARCHIVE_SECONDS)
    prior_rows=conn.execute("SELECT body,observed_at,disposition FROM site_snmp_history WHERE site=? AND generation=? AND instance=? AND device=? AND category=? AND job_key=? AND observed_at<? AND observed_at>=? ORDER BY observed_at DESC,seq DESC LIMIT 2",args).fetchall()
    prior=None
    try:
        if prior_rows and (len(prior_rows)==1 or prior_rows[0]['observed_at']!=prior_rows[1]['observed_at']) and prior_rows[0]['disposition'] in {'live','history','identity_resource_only'}:
            candidate=json.loads(prior_rows[0]['body'])[0]
            if candidate.get('positive_only') is True and candidate.get('status')=='observed' and candidate.get('target')==record['category']:
                prior=candidate
        if current.get('positive_only') is not True and prior is None:
            return None
        view=vendor_identity.resource_view(current,prior)
        view['disposition']=record['disposition']
        if record['category']=='identity' and current.get('status')=='observed' and current.get('positive_only') is True:
            view['identity_decision']=vendor_identity.identity_decision(current)[1]
        return view
    except (TypeError,ValueError,KeyError,IndexError,AttributeError):
        return None


def vendor_current_rows(manager, device, rows):
    """Filter before normalization; never join a retained column to a new row."""
    cache={}
    for row in rows:
        ts=row.get('ts')
        if ts not in cache:
            source=observation_source(manager,{'name':device},'vendor',ts)
            cache[ts]=(source is not None and (not source or isinstance(ts,(int,float)) and
                        0<=time.time()-ts<=max(900,int(manager.settings.get('snmp_poll_interval') or 0)*30)))
    return [r for r in rows if cache[r.get('ts')]]


def current_identity_resources(manager, record):
    """Archive-backed current read projection, only for the selected live receipt.

    No permanent resource inventory: the lookback is bounded, does not merge
    chassis fields, and never grants topology authority. Older values keep
    their own timestamps and are labelled retained/Unknown.
    """
    if record.get('category')!='identity':
        return None
    device=record['device']
    owner=ownership(manager,device)
    if not owner or owner['site']!=record['site'] or owner['generation']!=record['generation'] or owner['instance']!=record['instance']:
        return None
    conn=manager.db.conn
    def latest():
        return conn.execute("SELECT * FROM site_snmp_observations WHERE site=? AND device=? AND category='identity'",(record['site'],device)).fetchone()
    row=latest()
    if not row or any(row[k]!=record[k] for k in ('generation','instance','seq','observed_at')):
        return None
    dev=manager.inv.get(device)
    if not dev or not any(j['key']==row['job_key'] and vendor_identity.enabled(j) for j in credential_jobs(manager,dev,owner)):
        return None
    ts=row['observed_at']
    fresh=bool(row['projected']==1 and row['status']=='observed' and
               0<=time.time()-ts<=max(60,min(3600,3*int(manager.settings.get('snmp_poll_interval') or 300))) and
               observation_source(manager,dev,'identity',ts))
    values={}
    truncated=False
    def add(body, observed_at, current=False):
        nonlocal truncated
        e=json.loads(body)[0]
        if e.get('target')!='identity' or e.get('status')!='observed' or e.get('positive_only') is not True:
            return
        for oid,value in vendor_identity.pairs('identity',e['evidence']):
            if oid not in values:
                if len(values)>=vendor_identity.CAPACITY:
                    truncated=True
                    continue
                values[oid]={'oid':oid,'value':value,'observed_at':observed_at,
                             'state':'current_raw' if current else 'retained_unknown'}
    try:
        if row['projected']==1 and row['body']:
            add(row['body'],ts,fresh)
        # Use metadata first to limit the actual body bytes loaded. Only live
        # positive receipts (including raw-only identity) supply retained values.
        scope=(record['site'],record['generation'],record['instance'],device,row['job_key'],ts,time.time()-ARCHIVE_SECONDS)
        prior=conn.execute("SELECT seq,observed_at,LENGTH(body) AS bytes FROM site_snmp_history WHERE site=? AND generation=? AND instance=? AND device=? AND category='identity' AND job_key=? AND observed_at<? AND observed_at>=? AND status='observed' AND disposition IN ('live','identity_resource_only') ORDER BY observed_at DESC,seq DESC LIMIT 129",scope).fetchall()
        total=len(row['body'] or '')
        truncated=truncated or len(prior)>128
        # Equal-time receipts do not establish a unique previous value.
        from collections import Counter
        counts=Counter(r['observed_at'] for r in prior)
        for old in prior[:128]:
            if counts[old['observed_at']]!=1:
                truncated=True
                continue
            if total+old['bytes']>2*1024*1024:
                truncated=True
                break
            body=conn.execute("SELECT body FROM site_snmp_history WHERE site=? AND generation=? AND seq=?",(record['site'],record['generation'],old['seq'])).fetchone()
            if not body:
                truncated=True
                continue
            total+=len(body['body'])
            add(body['body'],old['observed_at'])
            if len(values)>=vendor_identity.CAPACITY:
                truncated=True
                break
        # Recheck selected live source after the bounded read; a changed latest
        # receipt or retired assignment must not be shown as current evidence.
        after=latest()
        if not after or dict(after)!=dict(row):
            return None
        if fresh and not observation_source(manager,dev,'identity',ts):
            return None
        entries=sorted(values.values(),key=lambda r:(r['state']!='current_raw',r['oid']))
        return {'entries':entries[:vendor_identity.DISPLAY_LIMIT], 'truncated':truncated or len(entries)>vendor_identity.DISPLAY_LIMIT,
                'current_returned':sum(r['state']=='current_raw' for r in entries),
                'retained_unknown':sum(r['state']=='retained_unknown' for r in entries)}
    except (ValueError,TypeError,KeyError,IndexError,AttributeError):
        return None

def neighbor_evidence(category, evidence):
    from .topology import neighbor_evidence as parse
    return parse(category, evidence)


def historical_adjacency(manager, anchor):
    """Bounded as-of observation view of a single archived device/source epoch.

    Latest retained LLDP and CDP evidence separately; no forward fill past a
    failed observation, no current inventory resolution, no continuity claim.
    """
    conn = manager.db.conn
    result = []
    floor = time.time()-ARCHIVE_SECONDS
    for category in ("lldp", "cdp"):
        rows = conn.execute(
            "SELECT observed_at,seq,status,disposition,body FROM site_snmp_history "
            "WHERE site=? AND generation=? AND instance=? AND device=? AND category=? "
            "AND observed_at>=? AND observed_at<=? ORDER BY observed_at DESC,seq DESC LIMIT 2",
            (anchor["site"],anchor["generation"],anchor["instance"],anchor["device"],category,
             floor,anchor["observed_at"])).fetchall()
        item = {"category":category,"state":"missing","observed_at":None,"seq":None,"edges":[]}
        if rows:
            row = rows[0]
            item.update(observed_at=row["observed_at"],seq=row["seq"],state="unavailable")
            if len(rows)>1 and rows[1]["observed_at"] == row["observed_at"]:
                item["state"] = "conflicting"
            elif row["status"] == "observed" and row["disposition"] in {"live","history"}:
                if anchor["observed_at"]-row["observed_at"]>HISTORY_TOPOLOGY_MAX_AGE:
                    item["state"]="stale"
                    result.append(item)
                    continue
                try:
                    envelope = json.loads(row["body"])[0]
                    evidence = envelope["evidence"]
                    entries = neighbor_evidence(category,evidence)
                    if envelope.get("positive_only") is True:
                        item["coverage_scope"] = "positive_resources_only"
                except (ValueError,TypeError,KeyError,IndexError,AttributeError):
                    entries = None
                if entries:
                    item["state"] = "observed"
                    item["edges"] = [{key:r.get(key, "") for key in (
                        "local_port", "local_port_num", "sys_name", "chassis_id", "port_id", "raw_index")}
                        for r in entries]
        result.append(item)
    return result


def _lower_fidelity_snapshot(manager, device, category, evidence):
    """Legacy fallback cannot authoritatively replace a richer prior table."""
    if category == "ip_neighbors":
        return (any(r["source"] == "ipNetToMediaTable" for r in evidence)
                and manager.db.conn.execute("SELECT 1 FROM ip_neighbors WHERE device=? AND source=? LIMIT 1",(device,"ipNetToPhysicalTable")).fetchone() is not None)
    if category == "vlan_fdb":
        return (any(r["source"] == "BRIDGE-MIB" for r in evidence)
                and manager.db.conn.execute("SELECT 1 FROM vlan_fdb WHERE device=? AND source=? LIMIT 1",(device,"Q-BRIDGE-MIB")).fetchone() is not None)
    return False


def retire_pending(conn, site):
    for raw in conn.execute("SELECT * FROM site_snmp_pending WHERE site=? ORDER BY seq", (site,)).fetchall():
        _finish(conn, raw, -1, "retired")


def prune_history(manager, now=None, limit=500):
    conn = manager.db.conn
    if not table_present(conn, "site_snmp_history"):
        return 0
    cutoff = (time.time() if now is None else now)-ARCHIVE_SECONDS
    with write_transaction(conn):
        from . import site04_durable_inventory
        site04_durable_inventory.prune(conn, cutoff + ARCHIVE_SECONDS)
        rows=conn.execute("SELECT site,generation,seq FROM site_snmp_history WHERE observed_at<? ORDER BY observed_at LIMIT ?", (cutoff,limit)).fetchall()
        for row in rows:
            conn.execute("DELETE FROM site_snmp_history WHERE site=? AND generation=? AND seq=?", (row["site"],row["generation"],row["seq"]))
        # Expired partial and unprojected evidence no longer lies inside the
        # seven-day admission window; keep current-state markers intact.
        conn.execute("DELETE FROM site_snmp_assembly WHERE observed_at<?", (cutoff,))
        expired=conn.execute("SELECT site,generation,seq FROM site_snmp_pending WHERE observed_at<? ORDER BY observed_at LIMIT ?", (cutoff,limit)).fetchall()
        for row in expired:
            conn.execute("DELETE FROM site_snmp_pending WHERE site=? AND generation=? AND seq=?", (row["site"],row["generation"],row["seq"]))
        # Readers need timestamp/status/epoch, not the old raw body.
        latest=conn.execute("SELECT site,device,category FROM site_snmp_observations WHERE observed_at<? AND body<>'' LIMIT ?", (cutoff,limit)).fetchall()
        for row in latest:
            conn.execute("UPDATE site_snmp_observations SET body='' WHERE site=? AND device=? AND category=?", (row["site"],row["device"],row["category"]))
        return len(rows)


def _finish(conn,raw,projected,disposition=None,ledger="",previous_mapping=None):
    _archive(conn,raw,disposition or ("live" if projected == 1 else "unprojected"),ledger,previous_mapping)
    conn.execute("UPDATE site_snmp_observations SET projected=? WHERE site=? AND device=? AND category=? AND generation=? AND seq=?",
                 (projected,raw["site"],raw["device"],raw["category"],raw["generation"],raw["seq"]))
    conn.execute("DELETE FROM site_snmp_pending WHERE site=? AND generation=? AND seq=?",(raw["site"],raw["generation"],raw["seq"]))
    conn.commit()


def ownership(manager, device):
    """Existing site assignment is the owner while the SNMP feature is enabled."""
    if not getattr(manager, "db", None) or not feature_enabled(manager, "site_snmp"):
        return None
    dev = manager.inv.get(device)
    if not dev or not dev.get("snmp_ref") or dev.get("snmp_version") not in {"v2c","v3"}:
        return None
    if not table_present(manager.db.conn, "site_device_assignments"):
        return None
    row = manager.db.conn.execute("SELECT s.site,s.generation,s.instance,s.enabled,s.heartbeat,s.token_hash FROM site_device_assignments a "
                                  "JOIN site_collectors s ON s.site=a.site WHERE a.device=?", (device,)).fetchone()
    if not row:
        return None
    owner = dict(row)
    if not pair_current(manager.paths.home, owner.pop("token_hash")):
        owner["enabled"] = 0
    return owner


def source_epoch(manager, device):
    owner = ownership(manager, device)
    return ("site:" + owner["site"] + ":" + owner["generation"] + ":" + owner["instance"]) if owner else ""


def is_live(manager, device):
    owner = ownership(manager, device)
    return not owner or (feature_enabled(manager, "site_collectors") and owner["enabled"] and bool(owner["instance"])
                         and 0 <= time.time()-owner["heartbeat"] <= 120)


def marker(manager, device, category):
    # Default-off installations need not create or query any site tables.
    if not table_present(manager.db.conn, "site_snmp_projection"):
        return None
    row = manager.db.conn.execute("SELECT * FROM site_snmp_projection WHERE device=? AND category=?", (device,category)).fetchone()
    return dict(row) if row else None


def observation_source(manager, dev, category, ts):
    """Return an epoch-bound source for a canonical timestamp, or None if stale/unowned."""
    owner = ownership(manager, dev["name"])
    saved = marker(manager, dev["name"], category)
    if not owner:
        # An old site observation must never be relabelled as a central sample.
        return None if saved and (saved['observed_at'] == ts or
                                  category in {'interfaces','ip_neighbors','vlan_fdb','lldp','cdp','vendor','identity'} and isinstance(ts,(int,float)) and ts <= saved['observed_at']) else ""
    if not is_live(manager, dev["name"]) or not saved or saved["observed_at"] != ts:
        return None
    epoch = source_epoch(manager, dev["name"])
    if saved["epoch"] != epoch:
        return None
    from .site_roster import job_membership
    member=job_membership(manager.db.conn,owner["site"],owner["generation"],dev["name"])
    if not member or saved.get("managed_id")!=member["managed_id"] or saved.get("member_since")!=member["member_since"]:
        return None
    row = manager.db.conn.execute("SELECT observed_at,status,job_key,projected FROM site_snmp_observations WHERE site=? AND device=? AND category=?", (owner["site"],dev["name"],category)).fetchone()
    if not row or row["observed_at"] != ts or row["job_key"] != saved["job_key"] or row["status"] != "observed" or row["projected"] < 0:
        return None
    # A retained row remains historical evidence, but no longer proves current
    # health/topology after credential deletion, rotation or reassignment.
    current=manager.inv.get(dev["name"])
    if not current or not any(j["target"]==category and j["key"]==saved["job_key"]
                              for j in credential_jobs(manager,current,owner)):
        return None
    return epoch + ":" + saved["job_key"]


def current_interface_zero(manager, device, *, now=None):
    """Existing count-proven empty IF view, subject to the same source fence."""
    saved=marker(manager,device,'interfaces')
    owner=ownership(manager,device)
    now=time.time() if now is None else now
    if not saved or not owner or not 0<=now-saved['observed_at']<=max(60,min(3600,3*int(manager.settings.get('snmp_poll_interval') or 300))):
        return False
    from .site_stop_checks import current_gate
    if current_gate(manager,device,saved['observed_at'],now):
        return False
    if not observation_source(manager,{'name':device},'interfaces',saved['observed_at']):
        return False
    row=manager.db.conn.execute("SELECT body FROM site_snmp_observations WHERE site=? AND device=? AND category='interfaces'",(owner['site'],device)).fetchone()
    try:
        envelope=json.loads(row['body'])
        if envelope[0].get('evidence') != []:
            return False
        site_snmp.validate_result(dict(target='interfaces',chunked=True),envelope)
        return True
    except (TypeError,ValueError,KeyError,IndexError,AttributeError):
        return False


def current_topology_rows(manager, rows, category=None, *, now=None):
    """Current-view source gate; never erase retained canonical evidence.

    Central-only rows retain legacy semantics. Site rows must match the
    current owner/epoch, latest successful projection and a bounded age.
    Cache decisions per observation, not per interface or FDB row.
    """
    now=time.time() if now is None else now
    if not table_present(manager.db.conn,"site_snmp_projection") and not feature_enabled(manager,"site_snmp"):
        return list(rows)
    max_age=max(60,min(3600,3*int(manager.settings.get("snmp_poll_interval") or 300)))
    cache={}
    scopes={}
    output=[]
    for row in rows:
        device=row.get("device", "")
        kind=category or str(row.get("protocol", "")).lower()
        ts=row.get("ts")
        key=(device,kind,ts)
        if key not in cache:
            scope=(device,kind)
            if scope not in scopes:
                scopes[scope]=(ownership(manager,device),marker(manager,device,kind))
            owner,saved=scopes[scope]
            retained = saved and (saved['observed_at'] == ts or
                                  kind in {'interfaces','ip_neighbors','vlan_fdb','lldp','cdp','vendor','identity'} and isinstance(ts,(int,float)) and ts <= saved['observed_at'])
            if not owner and not retained:
                cache[key]=True
            else:
                from .site_stop_checks import current_gate
                cache[key]=(saved is not None and saved["observed_at"] == ts and isinstance(ts,(int,float)) and 0<=now-ts<=max_age
                            and (not owner or not current_gate(manager,device,ts,now))
                            and bool(observation_source(manager,{"name":device},kind,ts)))
        if cache[key]:
            output.append(row)
    return output


def current_neighbors(manager, rows):
    """Resolve site-involved adjacency at read time; stored target is not authority."""
    from .historical_topology import valid_mac
    from .topology import normalize_identity_token
    rows = current_topology_rows(manager, rows)
    if not rows:
        return rows
    if not table_present(manager.db.conn, "site_snmp_projection") and not feature_enabled(manager, "site_snmp"):
        return rows
    identities = current_topology_rows(manager, manager.db.get_topology_device_identities(), "identity")
    by_mac = {}
    by_name = {}
    for identity in identities:
        mac = valid_mac(identity.get("chassis_mac"))
        if mac:
            by_mac.setdefault(mac, []).append(identity)
        token = normalize_identity_token(identity.get("sys_name"))
        if token:
            by_name.setdefault(token, set()).add(identity["device"])
    output = []
    for row in rows:
        src = row.get("device", "")
        dst = row.get("neighbor_device", "")
        # A central-only legacy edge retains its former behavior.
        if not (ownership(manager, src) or marker(manager, src, str(row.get("protocol", "")).lower())
                or (dst and (ownership(manager, dst) or marker(manager, dst, "identity")))):
            output.append(row)
            continue
        item = dict(row, managed_neighbor=False, neighbor_device="", resolution_state="UNRESOLVED", resolution_evidence="current identity proof required", unmanaged=False)
        mac = valid_mac(row.get("chassis_id")) if row.get("chassis_id_subtype") == "macAddress" else ""
        candidates = by_mac.get(mac, [])
        if len(candidates) == 1:
            identity = candidates[0]
            target = identity["device"]
            advertised = normalize_identity_token(row.get("sys_name"))
            known = normalize_identity_token(identity.get("sys_name"))
            if (target != src and manager.inv.get(target) and (not advertised or not known or advertised == known)
                    and (not advertised or not by_name.get(advertised) or by_name[advertised] == {target})):
                # Do not resolve an old edge using identity first seen later.
                if 0 <= row.get("ts", 0) - identity.get("ts", 0) <= max(60,min(3600,3*int(manager.settings.get("snmp_poll_interval") or 300))):
                    item.update(managed_neighbor=True, neighbor_device=target, resolution_state="RESOLVED", resolution_evidence="current typed chassis MAC")
        elif len(candidates) > 1:
            item["resolution_state"] = "AMBIGUOUS"
        output.append(item)
    return output


def interface_source(dev, source):
    from .interface_channels import context
    return hashlib.sha256((context(dev)+":"+source).encode()).hexdigest() if source else context(dev)


def system_state(manager, device):
    owner = ownership(manager, device)
    facts = manager.inv.get_facts(device)
    if not owner:
        from .stop_checks import presentation, SNMP_BUNDLE_KEY, central
        if central(manager) and presentation(manager,device,facts["last_polled"] if facts else 0,key=SNMP_BUNDLE_KEY):
            return "unknown"
        if facts and marker(manager, device, "system") and observation_source(manager, {"name":device}, "system", facts["last_polled"]) is None:
            return "unknown"
        return None
    from .site_stop_checks import current_gate
    if current_gate(manager, device, facts["last_polled"] if facts else 0):
        return "unknown"
    if not facts or not observation_source(manager, {"name":device}, "system", facts["last_polled"]):
        return "unknown"
    if not 0 <= time.time()-facts["last_polled"] <= max(60, 3*int(manager.settings.get("snmp_poll_interval") or 300)):
        return "unknown"
    return "up"


def _canonical_latest(manager, device, category):
    conn = manager.db.conn
    # Only fixed table/column names are selected; no input becomes SQL syntax.
    table, field = {"system":("device_facts","last_polled"), "interfaces":("interface_stats","ts"),
                    "vendor":("mib_poll_status","ts"), "ip_neighbors":("ip_neighbors","ts"),
                    "vlan_fdb":("vlan_fdb","ts"), "lldp":("l2_neighbors","ts"),
                    "identity":("topology_device_identity","ts"), "cdp":("l2_neighbors","ts")}[category]
    where = " AND protocol=?" if category in {"lldp","cdp"} else ""
    args = (device,category) if where else (device,)
    latest=float(conn.execute(f"SELECT MAX({field}) AS latest FROM {table} WHERE device=?"+where,args).fetchone()["latest"] or 0)
    saved=marker(manager,device,category)
    # A successful empty projection has no canonical rows, but retains its
    # freshness watermark across reassignment and archive eviction.
    return max(latest,float(saved["observed_at"]) if saved else 0)


def _prior(conn, raw, category, same_job=True):
    sql = ("SELECT * FROM site_snmp_history WHERE site=? AND generation=? AND instance=? AND device=? AND category=? "
           "AND observed_at<? AND disposition IN ('live','history')")
    args = (raw["site"],raw["generation"],raw["instance"],raw["device"],category,raw["observed_at"])
    if category == "interfaces":
        sql = sql.replace("disposition IN ('live','history')", "disposition IN ('live','history','resource_capacity')")
    if same_job:
        sql += " AND job_key=?"
        args += (raw["job_key"],)
    return conn.execute(sql+" ORDER BY observed_at DESC,seq DESC LIMIT 1",args).fetchone()


def _prior_interfaces(conn, raw, dev, job, source, *, manager=None):
    from .interface_counters import derive
    previous = _prior(conn,raw,"interfaces")
    if previous is None:
        if job.get("positive_interfaces"):
            if manager is not None:
                manager.interface_channels.invalidate(dev["name"])
            return {}
        return None
    count=conn.execute("SELECT COUNT(*) AS n FROM site_snmp_history WHERE site=? AND generation=? AND instance=? AND device=? AND category='interfaces' AND job_key=? AND observed_at=? AND disposition IN ('live','history','resource_capacity')", (raw["site"],raw["generation"],raw["instance"],raw["device"],raw["job_key"],previous["observed_at"])).fetchone()["n"]
    if count != 1 or previous['disposition'] == 'resource_capacity':
        if manager is not None:
            manager.interface_channels.invalidate(dev["name"])
        return {}  # A conflicting/equal-timestamp predecessor is not a rate baseline.
    if manager is not None:
        # Preserve the canonical Counter generation when there is no intervening
        # replay. A history-only or Unknown predecessor breaks alert continuity.
        current = float(conn.execute("SELECT MAX(ts) AS ts FROM interface_counter_state WHERE device=?", (dev["name"],)).fetchone()["ts"] or 0)
        if previous["observed_at"] <= current:
            if job.get("positive_interfaces") and previous["observed_at"] != current:
                manager.interface_channels.invalidate(dev["name"])
                return {}
            return None
        manager.interface_channels.invalidate(dev["name"])
    if previous["status"] != "observed":
        return {}
    gap=max(60,min(3600,3*job["interval_seconds"]))
    return {r["ifindex"]:derive(r,None,previous["observed_at"],source=interface_source(dev,source),max_gap=gap,exact_identity=True)
            for r in json.loads(previous["body"])[0]["evidence"]}


def _vendor_entries(manager, evidence, profile, ts=None):
    from .vendor_profiles import is_excluded
    entries=[]
    for oid,val in evidence:
        if profile and is_excluded(profile,oid):
            continue
        detail=manager.mibindex.resolve_detail(oid)
        entries.append(dict(oid=oid,value=val,name=detail["name"],mib_source=detail["source"] or ("Vendor Profile "+profile.id if profile else "Uploaded MIB"),ts=ts))
    return entries



def _hardware(rows, **kw):
    from .hardware_mib import hardware_measurements
    return hardware_measurements(rows, **kw)


def _omitted_vendor_history(manager,conn,raw,dev,profile,evidence,job,diagnostic):
    """Null-valued history for a known previous typed resource omitted now.

    Only a unique immediately preceding live receipt under the exact current
    job and existing typed Channel schema is eligible. No history backfill of
    older retained resources or current alert/confirmation clock advancement.
    """
    from . import snmp_channels
    from .vendor_profiles import normalize
    prior=conn.execute("SELECT * FROM site_snmp_history WHERE site=? AND generation=? AND instance=? AND device=? AND category='vendor' AND job_key=? AND observed_at<? ORDER BY observed_at DESC,seq DESC LIMIT 2",(raw['site'],raw['generation'],raw['instance'],raw['device'],raw['job_key'],raw['observed_at'])).fetchall()
    if not prior or prior[0]['status']!='observed' or prior[0]['disposition']!='live' or (len(prior)>1 and prior[0]['observed_at']==prior[1]['observed_at']):
        manager.snmp_channels.invalidate(dev['name'])
        return
    previous=json.loads(prior[0]['body'])[0]
    if previous.get('positive_only') is not True:
        manager.snmp_channels.invalidate(dev['name'])
        return
    ts=raw['observed_at']
    def specs(pairs):
        rows=_vendor_entries(manager,pairs,profile,ts)
        return vendor_identity.unique_specs((normalize(profile,rows,include_evidence=True) if profile else [])+snmp_channels.host_measurements(rows,include_evidence=True)+_hardware(rows,include_evidence=True))
    observed={(r['sensor_type'],r['resource']):r for r in specs(evidence)}
    source=f"snmp:site:{raw['site']}:{raw['generation']}:{raw['instance']}:{raw['job_key']}"
    for spec in specs(previous['evidence']):
        key=(spec['sensor_type'],spec['resource'])
        existing=manager.channels.for_device(dev['name'],*key)
        if key in observed:
            current=observed[key]
            if existing and (existing['observed_at']!=prior[0]['observed_at'] or existing['source_key']!=source or
                             (spec['source'],spec['evidence_oids'])!=(current['source'],current['evidence_oids'])):
                conn.execute("UPDATE channel_sensors SET result_revision='' WHERE id=?",(existing['id'],))
            continue
        definitions=snmp_channels.definition(spec)
        if not definitions or not existing or existing['channels']!=definitions or existing['source_key']!=source or existing['observed_at']!=prior[0]['observed_at']:
            continue
        manager.channels.append_history_only(conn=conn,sensor_type=key[0],device=dev['name'],resource=key[1],
            definitions=definitions,values={},primary='value',quality='unknown',unknown_reason=vendor_identity.omitted_measurement_reason(
                job,diagnostic,spec.get('required_evidence_oids',spec['evidence_oids']),{oid for oid,_ in evidence}),
            observed_at=ts,context_key=snmp_channels.context(dev,profile if spec['source']!=snmp_channels.HOST_SOURCE else None),
            observer='site:'+raw['site'],source_key=source,sample_token=source+':'+str(ts),preserve_current=True)

def _history_only(manager, conn, raw, dev, job, result, *, revise_history=False):
    """Backfill typed channels, not current state or alert/confirmation clocks."""
    from . import snmp_channels, interface_channels, interface_counters
    from .history_policy import history_space_available
    from .vendor_profiles import normalize
    ts, category = raw["observed_at"], raw["category"]
    unknown = result["status"] != "observed"
    from .site_snmp_quality import archived_diagnostic
    unknown_reason = archived_diagnostic(result,category)["reason"] if unknown else None
    evidence_ts = ts
    if unknown:
        if category not in {"vendor", "interfaces"} or revise_history:
            return
        # Only a retained, earlier, observed snapshot from this exact job can
        # establish the typed resources. No current or foreign-source inference.
        previous = conn.execute("SELECT * FROM site_snmp_history WHERE site=? AND generation=? AND instance=? AND device=? AND category=? AND job_key=? AND observed_at<? AND status='observed' AND disposition IN ('live','history') ORDER BY observed_at DESC,seq DESC LIMIT 1", (raw["site"],raw["generation"],raw["instance"],raw["device"],category,raw["job_key"],ts)).fetchone()
        if not previous:
            return
        count=conn.execute("SELECT COUNT(*) AS n FROM site_snmp_history WHERE site=? AND generation=? AND instance=? AND device=? AND category=? AND job_key=? AND observed_at=? AND disposition IN ('live','history')", (raw["site"],raw["generation"],raw["instance"],raw["device"],category,raw["job_key"],previous["observed_at"])).fetchone()["n"]
        if count != 1:
            return  # archive Unknown, but never invent a typed resource from conflicting evidence
        result = json.loads(previous["body"])[0]
        evidence_ts = previous["observed_at"]
    epoch=f'site:{raw["site"]}:{raw["generation"]}:{raw["instance"]}'
    source=epoch+":"+raw["job_key"]
    observer="site:"+raw["site"]
    if not history_space_available(conn):
        raise RuntimeError("Site SNMP historical replay paused by disk reserve; pending retained")
    if category == "vendor":
        basis = dict(raw, observed_at=evidence_ts)
        previous=_prior(conn,basis,"system",same_job=False)
        facts = {}
        if previous and previous["status"] == "observed":
            count=conn.execute("SELECT COUNT(*) AS n FROM site_snmp_history WHERE site=? AND generation=? AND instance=? AND device=? AND category='system' AND observed_at=? AND disposition IN ('live','history')",(raw["site"],raw["generation"],raw["instance"],raw["device"],previous["observed_at"])).fetchone()["n"]
            if count==1:
                facts=json.loads(previous["body"])[0]["evidence"]
        elif not previous:
            current=manager.inv.get_facts(dev["name"]) or {}
            saved=marker(manager,dev["name"],"system")
            if saved and saved["epoch"]==epoch and current.get("last_polled",0)<evidence_ts and saved["observed_at"]==current.get("last_polled"):
                facts=current
        profile=manager.vendor_profiles.match(facts.get("sysobjectid",""))
        current_profile=manager.vendor_profiles.match((manager.inv.get_facts(dev["name"]) or {}).get("sysobjectid",""))
        if profile != current_profile:
            profile = None
        # Without time-valid system identity, only standard host OIDs have
        # sufficient semantics. Never infer a historical vendor from today's model.
        rows=_vendor_entries(manager,result["evidence"],profile,ts)
        specs=(normalize(profile,rows) if profile else [])+snmp_channels.host_measurements(rows)+_hardware(rows)
        if result.get('positive_only') is True:
            specs=vendor_identity.unique_specs(specs)
        for spec in specs:
            definitions=snmp_channels.definition(spec)
            if not definitions or spec.get("observed_at") != ts:
                continue
            current=manager.channels.for_device(dev["name"],spec["sensor_type"],spec["resource"])
            if current and current["channels"] != definitions:
                continue  # raw archive retains evidence for explicit schema migration
            values,limits=snmp_channels.channel_values(spec,definitions)
            manager.channels.append_history_only(conn=conn,sensor_type=spec["sensor_type"],device=dev["name"],resource=spec["resource"],
                definitions=definitions,values=values,primary="value",default_limits={"value":limits} if limits else {},
                quality="unknown" if unknown or spec["status"]=="UNKNOWN" else "valid",unknown_reason=unknown_reason,observed_at=ts,
                context_key=snmp_channels.context(dev,profile if spec["source"]!=snmp_channels.HOST_SOURCE else None),
                observer=observer,source_key="snmp:"+source,sample_token="snmp:"+source+":"+str(ts),preserve_current=True)
    elif category == "interfaces":
        prior=_prior_interfaces(conn,raw,dev,job,source) or {}
        gap=max(60,min(3600,3*job["interval_seconds"]))
        for row in result["evidence"]:
            idx=row["ifindex"]
            state=interface_counters.derive(row,prior.get(idx),ts,source=interface_source(dev,source),max_gap=gap,exact_identity=True)
            values,_=interface_channels.channel_values(row,state)
            existing=manager.channels.for_device(dev["name"],"interface.status",idx)
            if existing and existing["channels"] != interface_channels.DEFINITIONS:
                continue
            manager.channels.append_history_only(conn=conn,sensor_type="interface.status",device=dev["name"],resource=idx,
                definitions=interface_channels.DEFINITIONS,values=values,primary="oper",default_limits={},
                observed_at=ts,context_key=interface_channels.observation_context(dev,state),observer=observer,
                source_key="interface:"+source,sample_token="interface:"+source+":"+str(ts),preserve_current=True,
                quality="unknown" if unknown else "valid", unknown_reason=unknown_reason, revise_history=revise_history)
        if not unknown:
            _omitted_interface_history(manager,conn,raw,dev,result,revise_history=revise_history)


def _omitted_interface_history(manager, conn, raw, dev, result, *, revise_history=False):
    """Record a first known omission, not a synthetic measurement or alert.

    The immediate, unique, same-job observed predecessor is the only basis.
    Older retained resources are not forward-filled into historical evidence.
    """
    if result.get('positive_only') is not True:
        return
    previous = _prior(conn,raw,'interfaces')
    if not previous or previous['status'] != 'observed' or previous['disposition'] not in {'live','history'}:
        return
    scope = (raw['site'],raw['generation'],raw['instance'],raw['device'],raw['job_key'],previous['observed_at'])
    count = conn.execute("SELECT COUNT(*) AS n FROM site_snmp_history WHERE site=? AND generation=? AND instance=? AND device=? AND job_key=? AND observed_at=? AND category='interfaces' AND disposition IN ('live','history','resource_capacity')",scope).fetchone()['n']
    if count != 1:
        return
    from . import interface_channels
    from .site_snmp_quality import omitted_interface_reason
    observed = {r['ifindex'] for r in result['evidence']}
    source = f"site:{raw['site']}:{raw['generation']}:{raw['instance']}:{raw['job_key']}"
    for row in json.loads(previous['body'])[0]['evidence']:
        idx = row['ifindex']
        if idx in observed:
            continue
        existing = manager.channels.for_device(dev['name'],'interface.status',idx)
        if existing and existing['channels'] != interface_channels.DEFINITIONS:
            continue
        manager.channels.append_history_only(conn=conn,sensor_type='interface.status',device=dev['name'],resource=idx,
            definitions=interface_channels.DEFINITIONS,values={},primary='oper',default_limits={},
            observed_at=raw['observed_at'],observer='site:'+raw['site'],source_key='interface:'+source,
            sample_token='interface:'+source+':'+str(raw['observed_at']),preserve_current=True,
            quality='unknown',unknown_reason=omitted_interface_reason(result, idx),revise_history=revise_history)


def _repair_historical_successor(manager, conn, raw, dev, job):
    """Repair the immediate retained history-only successor after late insertion.

    Live samples are immutable alert evidence; never rewrite their decisions.
    An ambiguous predecessor breaks rate continuity; do not rewrite a
    successor whose own timestamp is ambiguous.
    """
    if raw["category"] != "interfaces":
        return
    scope = (raw["site"],raw["generation"],raw["instance"],raw["device"],raw["job_key"])
    where = "site=? AND generation=? AND instance=? AND device=? AND job_key=? AND category='interfaces' AND disposition IN ('live','history')"
    successor = conn.execute("SELECT * FROM site_snmp_history WHERE "+where+" AND observed_at>? ORDER BY observed_at,seq LIMIT 1",scope+(raw["observed_at"],)).fetchone()
    if not successor or successor["disposition"] != "history" or successor["status"] != "observed":
        return
    if conn.execute("SELECT COUNT(*) AS n FROM site_snmp_history WHERE "+where+" AND observed_at=?",scope+(successor["observed_at"],)).fetchone()["n"] != 1:
        return
    # Archive capacity may have removed the inserted predecessor. Revisions
    # must not infer rates from a different predecessor in that case.
    prior = _prior(conn,successor,"interfaces")
    if not prior or prior["observed_at"] != raw["observed_at"]:
        return
    _history_only(manager,conn,successor,dev,job,json.loads(successor["body"])[0],revise_history=True)


@guarded(projection=True)
def project(manager, site):
    """Each snapshot commits canonical data, Channel history, transitions, alerts,
    raw archive and pending deletion together; admission ACK is a durable journal.
    The shared PG transaction lock serializes all participating controller writers.
    """
    conn = manager.db.conn
    for _ in range(500):  # bounded by the admission pending budget
        with credential_transaction(manager, projection=True):
            if not feature_enabled(manager,"site_snmp") or not feature_enabled(manager,"site_collectors"):
                return
            suffix=" FOR UPDATE" if getattr(manager.db,"dialect","sqlite")=="postgres" else ""
            state=conn.execute("SELECT * FROM site_collectors WHERE site=?"+suffix,(site,)).fetchone()
            if not state or not state["enabled"] or not pair_current(manager.paths.home, state["token_hash"]) or not is_authority(manager) or not vault_ready(manager):
                return
            raw=conn.execute("SELECT * FROM site_snmp_pending WHERE site=? ORDER BY observed_at,seq LIMIT 1",(site,)).fetchone()
            if not raw:
                return
            from .history_policy import history_space_available
            if not history_space_available(conn):
                raise SiteSNMPUnavailable("Site SNMP projection paused by disk reserve; pending retained.")
            _project_one(manager,conn,site,state,raw)


def _project_one(manager,conn,site,state,raw):
    device, category, ts = raw["device"], raw["category"], raw["observed_at"]
    dev = manager.inv.get(device)
    owner = ownership(manager, device)
    job = next((j for j in credential_jobs(manager, dev, state) if j["key"] == raw["job_key"]),None) if dev else None
    require_authority(manager)
    accepted = bool(owner and owner["site"] == site and raw["generation"] == state["generation"] and raw["instance"] == state["instance"] and job)
    latest=conn.execute("SELECT observed_at,generation,seq FROM site_snmp_observations WHERE site=? AND device=? AND category=?",(site,device,category)).fetchone()
    newer=bool(latest and (latest["observed_at"]>ts or (latest["observed_at"]==ts and (latest["generation"]!=raw["generation"] or latest["seq"]!=raw["seq"]))))
    if not accepted:
        _finish(conn,raw,-1,"retired")
        return
    result = json.loads(raw["body"])[0]
    if ts < time.time()-ARCHIVE_SECONDS:
        _finish(conn,raw,-1,"expired")
        return
    if category in {"routes","route_neighbors"}:
        # History-only route evidence; no canonical SSH route or health mutation.
        if job.get("positive_route_resources"):
            site_snmp.validate_result(job,[result])
        _finish(conn,raw,-1,"history")
        return
    if newer or ts <= _canonical_latest(manager,device,category) or not 0 <= time.time()-ts <= 120:
        _history_only(manager,conn,raw,dev,job,result)
        _finish(conn,raw,-1,"history")
        _repair_historical_successor(manager,conn,raw,dev,job)
        return
    if adjacency.FIELD in result or entity.FIELD in result:
        site_snmp.validate_result(job,[result])
    removal = []
    previous_mapping = None
    if category in disappearance.CATEGORIES:
        from . import site04_permanent_ledger
        if site04_permanent_ledger.enabled(conn):
            previous_mapping = conn.execute("SELECT * FROM site_snmp_observations WHERE site=? AND device=? AND category=?",(site,device,category)).fetchone()
    if disappearance.enabled(job) and disappearance.FIELD in result and disappearance.has_negative(result[disappearance.FIELD]):
        # Independently revalidate the exact pending body at the mutation boundary.
        site_snmp.validate_result(job,[result])
        previous = previous_mapping if previous_mapping is not None else conn.execute("SELECT * FROM site_snmp_observations WHERE site=? AND device=? AND category=?",(site,device,category)).fetchone()
        removal = disappearance.plan(conn,raw,job,result,previous,marker(manager,device,category))
    _save_latest(conn,raw)
    positive = result.get('positive_only') is True
    identity_resource_only = False
    if positive and vendor_identity.enabled(job):
        site_snmp.validate_result(job,[result])
    if positive and category == 'interfaces':
        # No automatic eviction of retained resource evidence. Bound the union
        # across both canonical tables before any resource mutation.
        indices = {r['ifindex'] for r in result['evidence']}
        for table in ('interface_stats','interface_counter_state','topology_interface_identity'):
            indices.update(r['ifindex'] for r in conn.execute(f'SELECT ifindex FROM {table} WHERE device=?',(device,)))
        if len(indices) > 4096:
            manager.interface_channels.invalidate(device)
            _finish(conn,raw,-1,'resource_capacity')
            return
        _omitted_interface_history(manager,conn,raw,dev,result)
    if result["status"] == "observed":
        e = result["evidence"]
        epoch = f'site:{site}:{state["generation"]}:{state["instance"]}'
        source = epoch + ":" + raw["job_key"]
        db = manager.db
        from . import site04_positive_network as positive_network
        if category == "system":
            manager.inv.set_facts(device, **e, last_polled=ts)
        elif category == "interfaces":
            if not e:
                manager.interface_channels.invalidate(device)
            manager.inv.set_interfaces(device,e,history_seconds=7*86400,observed_at=ts,
                                       source_identity=interface_source(dev,source),max_gap_seconds=max(60,min(3600,3*job["interval_seconds"])),
                                       prior_states=_prior_interfaces(conn,raw,dev,job,source,manager=manager),exact_identity=True,
                                       positive_only=result.get('positive_only') is True)
            db.set_topology_interfaces(device,e,observed_at=ts,positive_only=result.get('positive_only') is True)
        elif category == "vendor":
            facts = manager.inv.get_facts(device) or {}
            profile = manager.vendor_profiles.match(facts.get("sysobjectid",""))
            entries=_vendor_entries(manager,e,profile,ts)
            if positive:
                # Current site system identity, bound to the assignment's exact
                # sysObjectID, is required before using vendor profile semantics.
                if (system_state(manager,device) != 'up' or not 0<=ts-float(facts.get('last_polled') or 0)<=max(60,3*int(job['interval_seconds']))):
                    manager.snmp_channels.invalidate(device)
                    _finish(conn,raw,-1,'vendor_identity_unverified')
                    return
                if not entries:
                    manager.snmp_channels.invalidate(device)
                    _finish(conn,raw,-1,'unparseable')
                    return
                keys={r['oid'] for r in entries}
                keys.update(r['oid'] for r in conn.execute('SELECT oid FROM mib_values WHERE device=?',(device,)))
                if len(keys)>vendor_identity.CAPACITY:
                    manager.snmp_channels.invalidate(device)
                    _finish(conn,raw,-1,'resource_capacity')
                    return
                _omitted_vendor_history(manager,conn,raw,dev,profile,e,job,quality.decode(result['detail']))
                db.set_mib_values(device,entries,roots=len(job['roots']),observed_at=ts,positive_only=True,error=vendor_identity.POLL_PARTIAL)
            else:
                db.set_mib_values(device,entries,roots=len(job["roots"]),observed_at=ts)
        elif category == "ip_neighbors":
            if _lower_fidelity_snapshot(manager,device,category,e):
                _finish(conn,raw,-1,"lower_fidelity")
                return
            names = {str(i["ifindex"]): i.get("descr","") for i in current_topology_rows(manager,manager.inv.get_interfaces(device),"interfaces")}
            evidence = [dict(r,ifdescr=names.get(r["ifindex"],r["ifdescr"])) for r in e]
            mirror = [r for r in evidence if r["address_family"]=="ipv4"]
            if positive:
                if not positive_network.capacity_ok(conn,device,'ip_neighbors',evidence):
                    _finish(conn,raw,-1,'resource_capacity')
                    return
                mirror = positive_network.unambiguous_mirror(mirror,'ip',db.get_ip_neighbors(device),'ifindex')
                if not positive_network.capacity_ok(conn,device,'arp_entries',mirror):
                    _finish(conn,raw,-1,'resource_capacity')
                    return
                db.set_ip_neighbors(device,evidence,observed_at=ts,positive_only=True)
                db.set_arp(device,mirror,observed_at=ts,positive_only=True)
            else:
                db.set_ip_neighbors(device,evidence,observed_at=ts)
                db.set_arp(device,mirror,observed_at=ts)
        elif category == "vlan_fdb":
            if _lower_fidelity_snapshot(manager,device,category,e):
                _finish(conn,raw,-1,"lower_fidelity")
                return
            names = {str(i["ifindex"]): i.get("descr","") for i in current_topology_rows(manager,manager.inv.get_interfaces(device),"interfaces")}
            evidence = [dict(r,ifdescr=names.get(r["ifindex"],r["ifdescr"])) for r in e]
            mirror = [dict(r,port=r["bridge_port"]) for r in evidence]
            if positive:
                if not positive_network.capacity_ok(conn,device,'vlan_fdb',evidence):
                    _finish(conn,raw,-1,'resource_capacity')
                    return
                mirror = positive_network.unambiguous_mirror(mirror,'mac',db.get_vlan_fdb(device),'fdb_id')
                mirror = [r for r in mirror if r['bridge_port'] != '0']
                if not positive_network.capacity_ok(conn,device,'mac_table',mirror):
                    _finish(conn,raw,-1,'resource_capacity')
                    return
                db.set_vlan_fdb(device,evidence,observed_at=ts,positive_only=True)
                db.set_mac_table(device,mirror,observed_at=ts,positive_only=True)
            else:
                db.set_vlan_fdb(device,evidence,observed_at=ts)
                db.set_mac_table(device,mirror,observed_at=ts)
        elif category in {"lldp","cdp"}:
            from . import topology
            entries = neighbor_evidence(category,e)
            if not entries:
                # No parseable identity cannot erase existing links.
                _finish(conn,raw,-1,"unparseable")
                return
            # Preserve original timestamps of the other protocol using the existing
            # table's protocol-scoped replacement path.
            names={str(i["ifindex"]):i.get("descr","") for i in current_topology_rows(manager,manager.inv.get_interfaces(device),"interfaces")}
            if category=="cdp":
                for item in entries:
                    item["local_port"]=names.get(item["local_port_num"],item["local_port"])
            entries=topology.analyze(entries,manager._inventory_with_sysname(),db.get_topology_device_identities())
            if positive:
                # Names can change or collide after local interface resolution.
                try:
                    positive_network.validate_rows(category,entries)
                except ValueError:
                    _finish(conn,raw,-1,'unparseable')
                    return
                if not positive_network.capacity_ok(conn,device,'l2_neighbors',entries,category):
                    _finish(conn,raw,-1,'resource_capacity')
                    return
                db.set_neighbors(device,entries,observed_at=ts,protocol=category,positive_only=True)
            else:
                db.set_neighbors(device,entries,observed_at=ts,protocol=category)
        elif category == "identity":
            from . import topology
            entries = {}
            for oid,value in e["entity"]:
                for col in topology.ENTITY_COLUMNS.values():
                    base=col.lstrip(".")
                    if oid.startswith(base+"."):
                        entries.setdefault(oid[len(base)+1:],{})[col]=value
            if positive:
                identity=vendor_identity.coherent_identity(result)
                if identity is None:
                    # Raw OIDs are independent positive evidence in the existing
                    # archive. Keep canonical identity intact but fence its time.
                    identity_resource_only=True
                else:
                    db.set_topology_device_identity(device,identity,observed_at=ts)
            else:
                identity=topology.parse_device_identity(e["local"],entries,manager.inv.get_facts(device) or {})
                db.set_topology_device_identity(device,identity,observed_at=ts)
    # Defer removal until all existing positive capacity and fidelity checks pass.
    # The outer credential/projection transaction covers both canonical writes
    # and the archive receipt. Unknown-only proof does not make retained rows fresh.
    removed = disappearance.apply(conn,device,category,removal) if removal else 0
    if result['status'] == 'observed' or removed:
        epoch = f'site:{site}:{state["generation"]}:{state["instance"]}'
        from .site_roster import job_membership
        member=job_membership(conn,site,state["generation"],device)
        if not member:
            raise RuntimeError("SNMP projection lost administrative membership")
        conn.execute("INSERT INTO site_snmp_projection(device,category,epoch,job_key,observed_at,managed_id,member_since) VALUES(?,?,?,?,?,?,?) "
                     "ON CONFLICT(device,category) DO UPDATE SET epoch=excluded.epoch,job_key=excluded.job_key,observed_at=excluded.observed_at,managed_id=excluded.managed_id,member_since=excluded.member_since",
                     (device,category,epoch,raw["job_key"],ts,member["managed_id"],member["member_since"]))
        conn.commit()
    if result["status"] == "unknown":
        _history_only(manager,conn,raw,dev,job,result)
    # Unknown observations retain previous canonical evidence. The readers
    # fence it using the latest raw status; no fake Down or recovery.
    if category == "system" and result["status"] == "unknown":
        manager.snmp_channels.invalidate(device)
        manager.interface_channels.invalidate(device)
    elif category == "interfaces" and result["status"] == "unknown":
        manager.interface_channels.invalidate(device)
    elif category == "vendor" and result["status"] == "unknown":
        manager.snmp_channels.invalidate(device)
    manager._refresh_sensors_and_bridge_events(device)
    if positive and category=='vendor':
        # An unobserved/ambiguous/unprojectable typed resource must not carry
        # a pending alert confirmation clock across its Unknown interval.
        conn.execute("UPDATE channel_sensors SET result_revision='' WHERE device=? AND observed_at<>? AND "
                     "id IN (SELECT sensor_id FROM channel_conditions WHERE substr(source_key,1,5)='snmp:')",(device,ts))
    ledger = tombstones.build(conn,raw,result,removal if removed else [])
    _finish(conn,raw,1,"scoped_disappearance" if removed else "identity_resource_only" if identity_resource_only else None,ledger,previous_mapping)


class SiteOwnershipChanged(RuntimeError):
    pass


def central_write(manager, device):
    @contextmanager
    def guard():
        conn = manager.db.conn
        # SQLite retains its existing local serialization. PostgreSQL must
        # hold the distributed fence through the last canonical statement.
        scope = write_transaction(conn) if getattr(conn, "dialect", "sqlite") == "postgres" else conn.lock
        with scope:
            if ownership(manager,device):
                raise SiteOwnershipChanged("SNMP is assigned to a site collector")
            yield
    return guard()
