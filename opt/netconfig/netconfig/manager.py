"""
manager.py -- Orchestration layer.

Ties inventory + vault + transport + driver + store + scrubber + session recorder
into two operations the rest of the app calls:

    collect(device_name)          -> fetch & archive one device's config
    run(device_name, command)     -> run one bounded read-only command, return output

The vault must be unlocked (unlock_vault) before collecting devices that use
password/enable secrets. Key-only devices need no vault.

Errors are captured per-device so a batch run over 200 switches doesn't abort on
the one that's powered off; each device's outcome is logged to the run table.
"""

import os
import concurrent.futures
import time

from . import config as _cfg
from . import automation as _auto
from . import snmp as _snmp
from . import ifhistory as _ifhistory
from .inventory import Inventory
from .topology_snapshot import atomic_read
from .users import Users
from .incidents import Incidents
from .caseexport import SupportCaseExporter
from .protocoltrace import ProtocolTraceStore
from .operational_events import OperationalEventStore
from .operational_alerts import OperationalAlertLifecycle
from .vault import Vault
from .store import ConfigStore
from .session import SessionRecorder
from .transport import SSHTransport, TransportError, AuthError
from .drivers import get_driver, DriverError, validate_config_output as validate_driver_config_output
from . import configmodel as _configmodel
from .observability import METRICS, event as _obs_event
from . import topology as _topology
from . import network_intelligence as _network_intelligence
from .structured_protocols import ProtocolProfiles, StructuredCollector


def _remediation_lines(baseline_text):
    """Legacy compatibility helper returning cleaned baseline commands.

    New remediation uses a fresh running-config plus semantic planning so added
    rogue lines can be removed. This helper remains for callers/tests that only
    need normalized baseline text.
    """
    return _configmodel.clean_lines(baseline_text)


def validate_read_only_command(command, *, label="command"):
    """Fail closed unless one bounded, non-chained CLI read command is supplied.

    This is the common authority boundary for legacy exec surfaces.  Configuration
    mutation belongs to the durable request/approve/execute workflow; an
    approver/admin role alone is not authority to bypass that workflow.
    """
    command = str(command or "").strip()
    if not command:
        raise ValueError(f"{label} is required")
    if len(command) > 240 or any(x in command for x in ("\n", "\r", ";", "&&", "||", "|", "`")):
        raise ValueError(f"{label} must be one bounded command without chaining")
    lower = command.lower()
    if not (lower.startswith(("show ", "display ", "get ")) or lower == "/export"):
        raise ValueError(f"{label} must be read-only: show/display/get or exact /export")
    return command


def validate_config_collect_command(command):
    """Validate one stored read-only CLI command used for config collection."""
    command = str(command or "").strip()
    if not command:
        return ""
    return validate_read_only_command(command, label="config collection override")


class CollectionResult:
    def __init__(self, device, ok, changed=False, message="", version=None,
                 diff="", config=None, session_path=None, l3=None):
        self.device = device
        self.ok = ok
        self.changed = changed
        self.message = message
        self.version = version
        self.diff = diff
        self.config = config
        self.session_path = session_path
        self.l3 = l3 or {}

    def __repr__(self):
        state = "OK" if self.ok else "FAIL"
        ch = " changed" if self.changed else ""
        return f"<{self.device} {state}{ch}: {self.message}>"


def _dtypes_m(dev):
    import re as _re
    raw = (dev.get("device_type") or "") if dev else ""
    ts = {t for t in _re.split(r"[,\s]+", raw) if t}
    return ts or {"network"}


class Manager:
    def __init__(self, home=None):
        # Approved external custody reader does not yet establish all-writer
        # fencing or rejoin. Do not interpret its record match as startup authority.
        from .r8_hold import require_unheld
        require_unheld()
        self.paths = _cfg.Paths(home)
        self.settings = _cfg.load_settings(self.paths)
        from .credentials import postgres_core_password
        from .postgres_core import build_core_database
        db_password, db_password_source = postgres_core_password()
        self.db = build_core_database(
            self.settings, self.paths.inventory_db, password=db_password)
        self.core_db_password_source = db_password_source
        from .storage_backend import StorageBackend
        self.storage = StorageBackend(self.db)
        import socket as _socket
        import uuid as _uuid
        self.cluster_node_id = (str(os.environ.get("NETCONFIG_NODE_ID") or self.settings.get("cluster_node_id") or "").strip() or
                                f"{_socket.gethostname()}:{os.getpid()}")
        self.cluster_owner_id=(str(os.environ.get("NETCONFIG_NODE_ID") or self.settings.get("cluster_node_id") or "").strip()
                               or _socket.gethostname())
        self.cluster_instance_id = _uuid.uuid4().hex
        self.cluster_failure_domain = str(os.environ.get("NETCONFIG_FAILURE_DOMAIN") or self.settings.get("cluster_failure_domain") or "").strip()[:256]
        self.cluster_identity_lock = f"netconfig:cluster-node:{self.cluster_node_id}"
        def register_node():
            self.db.register_cluster_node(
                self.cluster_node_id, _socket.gethostname(), os.getpid(), time.time(),
                failure_domain=self.cluster_failure_domain, instance_id=self.cluster_instance_id)

        try:
            if getattr(self.db, "dialect", "sqlite") == "postgres":
                if not self.db.try_advisory_lock(self.cluster_identity_lock):
                    raise RuntimeError(
                        f"cluster node id {self.cluster_node_id!r} is already owned by another live PostgreSQL session"
                    )
                from .site_snmp_controller import write_transaction
                from .site_contract import register
                # Roll back node identity metadata together with a refused or
                # failed guard upgrade; do not strand an incompatible ACTIVE
                # registration if the old controller must be restarted.
                with write_transaction(self.db.conn):
                    register_node()
                    register(self)
            else:
                register_node()
        except Exception:
            # PostgreSQL selection itself is fail-closed at connection/schema time;
            # heartbeat metadata must not block SQLite development startup.
            if getattr(self.db, "dialect", "sqlite") == "postgres":
                try:
                    self.db.close()
                except Exception:
                    pass  # preserve the startup failure
                raise
        self.inv = Inventory(self.storage.conn)
        from .sensor import SensorEngine
        self.sensors = SensorEngine(self.storage.conn)
        self.sensors.topology_row_filter = self.current_evidence
        self.sensors.topology_neighbor_filter = self.topology
        from .sensor_channels import SensorChannels
        self.channels = SensorChannels(self)
        from .ping_monitor import PingMonitor
        self.ping = PingMonitor(self)
        self.sensors.ping_current = self.ping.current
        from .site_snmp_controller import system_state
        self.sensors.site_snmp_state = lambda device: system_state(self, device)
        from .service_channels import current as service_current
        self.sensors.service_current = lambda device,kind,target: service_current(self,device,kind,target)
        from .snmp_channels import SnmpChannels
        self.snmp_channels = SnmpChannels(self)
        from .site_snmp_controller import vendor_current_rows
        self.sensors.vendor_row_filter = lambda device, rows: vendor_current_rows(self, device, rows)
        self.sensors.vendor_project = self.snmp_channels.project
        self.sensors.vendor_complete = self.snmp_channels.complete
        self.sensors.vendor_prune = self.snmp_channels.can_prune
        self.sensors.snmp_current = self.snmp_channels.current
        from .interface_channels import InterfaceChannels
        self.interface_channels = InterfaceChannels(self)
        self.sensors.interface_refresh = self.interface_channels.refresh
        self.sensors.interface_current = self.interface_channels.current
        self.users = Users(self.storage.conn)
        self.vault = Vault(self.paths.vault_file)
        self.store = ConfigStore(self.paths.configs_dir,
                                 keep_versions=self.settings["keep_versions"])
        from .endpoint_ports import EndpointPortFilters
        self.endpoint_port_filters = EndpointPortFilters(self)
        self.incidents = Incidents(
            self.db, os.path.join(str(self.paths.home), "debug-bundles"), self.store)
        self.case_exports = SupportCaseExporter(self)
        self.protocol_traces = ProtocolTraceStore(self)
        self.protocol_profiles = ProtocolProfiles(self)
        self.structured_collector = StructuredCollector(self)
        from .vendor_models import VendorModelRegistry
        from .structured_changes import StructuredChangeEngine
        from .telemetry import TelemetryService
        from .desired_state import DesiredStateService
        from .campaigns import CampaignService
        from .ha import HAService
        from .analytics import AnalyticsService
        from .dependencies import ServiceDependencyGraph
        from .l3topology import L3TopologyService
        from .correlation_hardening import CorrelationHardeningService
        from .correlation import CorrelationEngine
        from .external_evidence import ExternalEvidenceService
        from .operations_correlation import OperationsCorrelationConsole
        from .change_planning import TopologyChangePlanningService
        from .operator_workflow import OperatorWorkflowService
        from .supportability import SupportabilityService
        self.vendor_models = VendorModelRegistry(self)
        self.structured_changes = StructuredChangeEngine(self)
        self.telemetry = TelemetryService(self)
        self.desired_state = DesiredStateService(self)
        self.campaigns = CampaignService(self)
        self.ha = HAService(self)
        self.analytics = AnalyticsService(self)
        self.dependencies = ServiceDependencyGraph(self)
        from .sensor_dependencies import SensorDependencies
        self.sensor_dependencies = SensorDependencies(self)
        self.l3_topology = L3TopologyService(self)
        self.correlation_hardening = CorrelationHardeningService(self)
        self.correlation = CorrelationEngine(self)
        self.external_evidence = ExternalEvidenceService(self)
        self.operations_console = OperationsCorrelationConsole(self)
        self.change_planning = TopologyChangePlanningService(self)
        self.operator_workflow = OperatorWorkflowService(self)
        self.runtime_collectors = {}
        self.supportability = SupportabilityService(self)
        self.alert_lifecycle = OperationalAlertLifecycle(self)
        self.events = OperationalEventStore(self)
        self.recorder = SessionRecorder(
            self.paths.sessions_dir,
            enabled=self.settings["record_sessions"],
            do_scrub=self.settings["scrub_sessions"])
        self._vault_unlocked = False
        # optional long-term interface-history backend (PostgreSQL); rebuilt when
        # the relevant settings change. None when disabled or unconfigured.
        self._ifhist = None
        self._ifhist_key = None
        from . import mib as _mib
        from .vendor_profiles import VendorProfileRegistry
        self.mibindex = _mib.MibIndex(os.path.join(str(self.paths.home), "mibs"))
        if not self.mibindex.load():
            try:
                self.mibindex.rebuild()
            except Exception:
                pass
        self.vendor_profiles = VendorProfileRegistry(str(self.paths.home))

    def rebuild_mibindex(self):
        try:
            return self.mibindex.rebuild()
        except Exception:
            return 0
    def unlock_vault(self, master_password):
        if self.vault.exists():
            self.vault.unlock(master_password)
            self._vault_unlocked = True

    def vault_ready(self):
        if not self.vault.exists():
            return True
        if not self._vault_unlocked:
            return False
        try:
            return self.vault.is_unlocked()
        except (OSError,RuntimeError,ValueError):
            return False

    def _creds_for(self, device):
        """Return (password, key_path, key_passphrase, enable_password)."""
        password = key_path = key_pass = enable_pw = None
        ref = device.get("secret_ref")
        if ref:
            if not self._vault_unlocked:
                raise RuntimeError(f"vault locked; needed for device {device['name']}")
            try:
                sec = self.vault.get_secret(ref)
            except KeyError as exc:
                raise RuntimeError(
                    f"{device['name']} points at vault secret '{ref}', which does not exist.") from exc
            password = sec.get("password")
            key_path = sec.get("key_path")
            key_pass = sec.get("key_passphrase")
            enable_pw = sec.get("enable_password")
        en_ref = device.get("enable_ref")
        if en_ref and self._vault_unlocked:
            try:
                enable_secret = self.vault.get_secret(en_ref)
                # A device-owned Web secret can be both secret_ref and
                # enable_ref. In that case it contains the SSH login password
                # and a distinct enable_password; never let the login password
                # overwrite the explicitly saved enable credential.
                enable_pw = (
                    enable_secret.get("enable_password")
                    or enable_secret.get("password")
                    or enable_pw
                )
            except KeyError:
                pass
        return password, key_path, key_pass, enable_pw

    def device_by_host(self, host):
        return self.inv.get_by_host(host)

    def _inventory_with_sysname(self):
        """Inventory rows enriched with each device's SNMP sysName, using a single
        bulk facts query instead of one get_facts() call per device (avoids N+1
        on topology/graph rendering)."""
        facts_by = self.inv.all_facts()
        facts_by = {row["device"]: row for row in self.current_evidence(
            [dict(facts, device=name, ts=facts.get("last_polled")) for name, facts in facts_by.items()], "system")}
        out = []
        for item in self.inv.all():
            enriched = dict(item)
            enriched["sysname"] = (facts_by.get(item["name"]) or {}).get("sysname", "")
            out.append(enriched)
        return out

    def current_evidence(self, rows, category=None):
        from .site_snmp_controller import current_topology_rows
        from .monitor_persistence import central_network_current
        return central_network_current(self,current_topology_rows(self, rows, category),category)

    @atomic_read
    def current_arp_index(self):
        return {r["ip"]: r for r in self.current_evidence(self.db.arp_observations(), "ip_neighbors")}

    @atomic_read
    def current_arp(self, device):
        return self.current_evidence(self.db.get_arp(device), "ip_neighbors")

    @atomic_read
    def mac_endpoint_context(self, device):
        return (self.current_evidence(self.db.get_mac_table(device), "vlan_fdb"),
                self.current_arp(device), self.endpoint_inventory(device=device))

    @atomic_read
    def address_search_context(self, query):
        return self.inv.all(), self.endpoint_inventory(query=query), self.current_arp_index()

    @atomic_read
    def physical_topology_context(self):
        return self.topology(), self.topology_identities(include_source=True), self.topology_graph()

    @atomic_read
    def current_interface_identities(self, device):
        return self.current_evidence(self.db.get_topology_interfaces(device), "interfaces")

    @atomic_read
    def topology(self, device=None):
        from .site_snmp_controller import current_neighbors
        from .monitor_persistence import central_network_current
        return central_network_current(self,current_neighbors(self, self.db.get_neighbors(device)))

    @atomic_read
    def topology_identities(self, *, include_source=False):
        inventory = self._inventory_with_sysname()
        from .site_snmp_controller import current_topology_rows
        return _topology.identity_view(
            inventory, current_topology_rows(self,self.db.get_topology_device_identities(),"identity"),
            current_topology_rows(self,self.db.get_topology_interfaces(),"interfaces"),
            include_source=include_source)

    @atomic_read
    def topology_graph(self):
        """Return a read-only managed topology graph from persisted evidence.

        No device I/O occurs here.  LLDP/CDP rows are OBSERVED adjacency;
        FDB matches against managed interface/chassis MACs are INFERRED path
        evidence only.  Every managed inventory device is represented.
        """
        inventory = self._inventory_with_sysname()
        from .site_snmp_controller import current_topology_rows
        fdb_rows = self.current_evidence(self.db.get_vlan_fdb(),"vlan_fdb")
        seen = {(r.get("device", ""), str(r.get("mac", "")).lower(),
                 str(r.get("ifindex", "")), str(r.get("bridge_port", ""))) for r in fdb_rows}
        # Preserve compatibility with older databases that have only the legacy
        # mac_table populated.  This is persisted evidence reuse, not extra I/O.
        for dev in inventory:
            for row in self.current_evidence(self.db.get_mac_table(dev["name"]),"vlan_fdb"):
                key = (dev["name"], str(row.get("mac", "")).lower(),
                       str(row.get("ifindex", "")), str(row.get("port", "")))
                if key in seen:
                    continue
                fdb_rows.append({
                    "device": dev["name"], "mac": row.get("mac", ""),
                    "bridge_port": row.get("port", ""), "ifindex": row.get("ifindex", ""),
                    "ifdescr": row.get("ifdescr", ""), "vlan_id": "",
                    "source": "legacy-mac-table", "ts": row.get("ts"),
                })
                seen.add(key)
        return _topology.build_graph(
            self.topology(), inventory,
            current_topology_rows(self,self.db.get_topology_device_identities(),"identity"),
            current_topology_rows(self,self.db.get_topology_interfaces(),"interfaces"), fdb_rows)

    @atomic_read
    def l3_topology_graph(self, include_stale=False):
        """Return persisted Layer-3 routing topology without device I/O."""
        return self.l3_topology.graph(include_stale=bool(include_stale))

    @atomic_read
    def combined_topology_graph(self, include_stale=False):
        """Overlay physical L2 evidence and persisted L3 routing evidence."""
        return self.l3_topology.combined_graph(
            self.topology_graph(), include_stale=bool(include_stale))

    def l3_collection_status(self, device=None):
        return self.l3_topology.collection_status(device=device)

    @atomic_read
    def downstream_impact(self, device, port=None, max_depth=16):
        if not self.inv.get(device):
            raise ValueError("unknown root device")
        return _topology.downstream_impact(
            self.topology(), device, root_port=port, max_depth=max_depth)

    def _refresh_topology_identity(self, dev, version, community, v3, port, facts=None,
                                   interfaces=None, credential_proof=None, collect_only=False):
        """Best-effort bounded local identity collection for NI-2.

        Missing LLDP/ENTITY-MIB support never fails the parent SNMP poll.  The
        inventory/facts identity remains available, while unsupported fields
        stay empty instead of being guessed from arbitrary components.
        """
        from .monitor_diagnostics import snmp_reason
        observed_at = time.time()
        timeout = self.settings.get("snmp_timeout", 2.0)
        trace_cb = self.protocol_traces.callback(dev["name"], "snmp")
        local_pairs = []
        entity_rows = {}
        try:
            with _snmp.trace_capture(trace_cb):
                local_pairs = _snmp.get_oids(
                    dev["host"], list(_topology.LLDP_LOCAL_IDENTITY.values()),
                    version=version, community=community, v3=v3, port=port,
                    timeout=timeout)
        except Exception as exc:
            _obs_event("topology_local_identity_lldp_failed", device=dev["name"], error=snmp_reason(exc))
        try:
            with _snmp.trace_capture(trace_cb):
                entity_rows = _snmp.walk_table(
                    dev["host"], list(_topology.ENTITY_COLUMNS.values()),
                    version=version, community=community, v3=v3, port=port,
                    timeout=timeout, max_rows=256)
        except Exception as exc:
            _obs_event("topology_local_identity_entity_failed", device=dev["name"], error=snmp_reason(exc))
        identity = _topology.parse_device_identity(
            local_pairs, entity_rows, facts or self.inv.get_facts(dev["name"]) or {})
        if collect_only:
            return identity,observed_at
        from .monitor_persistence import central_raw_write, persist_snmp_raw
        if self._durable_snmp():
            from .monitor_persistence import bound_snmp_snapshot
            snapshot=bound_snmp_snapshot(self,dev,"topology",{"identity":identity,"interfaces":interfaces},observed_at,credential_proof)
            persist_snmp_raw(self,dev,snapshot[0],snapshot[1],observed_at=snapshot[2],sample_token=snapshot[3],credential_proof=snapshot[4])
        else:
            with central_raw_write(self,dev["name"]):
                self.db.set_topology_device_identity(dev["name"], identity)
                if interfaces is not None:
                    self.db.set_topology_interfaces(dev["name"], interfaces)
        return identity

    @atomic_read
    def endpoint_inventory(self, device=None, query=None):
        import os
        from .site_snmp_controller import ownership
        inventory = self.inv.all()
        # Positive-only adjacency cannot classify an unseen neighbor as absent.
        unknown_adjacency = {d['name'] for d in inventory if ownership(self,d['name'])} if os.environ.get('NETCONFIG_SITE04_POSITIVE_NETWORK_RESOURCES') == '1' else set()
        if getattr(self.db,"dialect",None)=="sqlite":
            for d in inventory:
                if ownership(self,d["name"]):
                    continue
                results=self.db.latest_monitor_results(d["name"],[("snmp_raw","lldp"),("snmp_raw","cdp")])
                if any(r.get("quality")=="unknown" for r in results.values()):
                    unknown_adjacency.add(d["name"])
        rows = _network_intelligence.correlate(
            self.db, device, inventory=inventory,
            max_age=self.settings.get("network_intelligence_max_age_seconds", 1800),
            port_filters=self.endpoint_port_filters.rules(),
            row_filter=self.current_evidence, neighbor_filter=self.topology, unknown_adjacency_devices=unknown_adjacency)
        needle = str(query or "").strip().lower()
        if not needle:
            return rows
        return [row for row in rows if _network_intelligence.endpoint_matches(row, needle)]

    def endpoint_summary(self, device=None):
        return _network_intelligence.summary(self.endpoint_inventory(device))

    def discover_neighbors(self, device_name):
        """Existing read-only discovery under the central SNMP admission claim."""
        from .stop_checks import central, SNMP_BUNDLE_KEY
        from .site_snmp_controller import ownership
        if ownership(self,device_name):
            return self.topology(device_name)
        if not central(self):
            return self._discover_neighbors_legacy(device_name)
        from .monitor_schedule import claim_check, release_check
        if not claim_check(self,device_name,SNMP_BUNDLE_KEY):
            return []
        try:
            return self._discover_neighbors_admitted(device_name)
        finally:
            release_check(self,device_name,SNMP_BUNDLE_KEY)

    def _discover_neighbors_admitted(self, device_name, *, snapshot_sink=None, staged_facts=None, staged_topology=None):
        """Existing discovery, with central per-protocol sample receipts.

        No new network acquisition. Legacy empty walks cannot prove absence.
        """
        dev=self.inv.get(device_name)
        if not dev or not dev.get("enabled"):
            return []
        from .site_snmp_controller import ownership, SiteOwnershipChanged
        if ownership(self,device_name):
            if snapshot_sink is not None:
                raise SiteOwnershipChanged("SNMP ownership changed during collection")
            return self.topology(device_name)
        if not self._durable_snmp():
            if snapshot_sink is not None:
                raise ValueError("Staged central discovery requires SQLite or PostgreSQL")
            return self._discover_neighbors_legacy(device_name)
        from .monitor_persistence import persist_snmp_bundle, central_credential_proof
        from .monitor_diagnostics import snmp_reason
        import uuid
        entries=[]
        snapshots=[]
        topology_snapshot=staged_topology
        if dev.get("snmp_version"):
            try:
                stamp=time.time()
                params,proof=self._central_snmp_params(dev)
                version,community,v3,port=params
                trace_cb=self.protocol_traces.callback(device_name,"snmp")
                with _snmp.trace_capture(trace_cb):
                    remote=_snmp.walk_subtree(dev["host"],_topology.LLDP_REM_BASE,version=version,
                        community=community,v3=v3,port=port,timeout=self.settings.get("snmp_timeout",2.0),max_vars=512)
                    local=_snmp.walk_subtree(dev["host"],_topology.LLDP_LOC_PORT_DESC,version=version,
                        community=community,v3=v3,port=port,timeout=self.settings.get("snmp_timeout",2.0),max_vars=256)
                entries=_topology.parse_lldp_walk(remote,local)
            except Exception as exc:
                _obs_event("topology_lldp_failed",device=device_name,error=snmp_reason(exc))
            else:
                # Acquisition identity is captured before the walk, not at save.
                snapshots.append(("lldp",entries,stamp,proof))
                # The enclosing poll already acquired its local identity. Do
                # not walk the same target again or introduce a second category.
                if snapshot_sink is None:
                    identity_sample=self._refresh_topology_identity(dev,version,community,v3,port,
                        facts=self.inv.get_facts(device_name) or {},credential_proof=proof,collect_only=True)
                    if identity_sample is not None:
                        identity,identity_stamp=identity_sample
                        topology_snapshot=("topology",{"identity":identity,"interfaces":None},identity_stamp,uuid.uuid4().hex,proof)
        if not entries and dev.get("secret_ref") and self.vault_ready():
            tp=None
            try:
                stamp=time.time()
                proof=central_credential_proof(self,dev,("secret_ref","enable_ref"))
                tp,enable_pw=self._connect(dev)
                driver=get_driver(dev["platform"])
                tp.discover_prompt(); driver.initialize(tp,enable_password=enable_pw)
                out=driver.run(tp,"show cdp neighbors detail")
                entries=_topology.parse_cdp_detail(out)
            except Exception as exc:
                entries=[]
                _obs_event("topology_cdp_failed",device=device_name,error=snmp_reason(exc))
            else:
                snapshots.append(("cdp",entries,stamp,proof))
            finally:
                if tp is not None:
                    tp.close()
        inventory=self._inventory_with_sysname()
        if staged_facts is not None:
            inventory=[dict(row,sysname=staged_facts.get("sysname", "")) if row["name"]==device_name else row for row in inventory]
        identities=self.current_evidence(self.db.get_topology_device_identities(),"identity")
        if topology_snapshot is not None:
            identities=[row for row in identities if row["device"]!=device_name]
            identities.append(dict(topology_snapshot[1]["identity"],device=device_name,ts=topology_snapshot[2]))
        entries=_topology.analyze(entries,inventory,identities)
        try:
            # Stage all acquired protocol categories and local identity before
            # writing. A failure in one member rolls back every member.
            batch=[topology_snapshot] if topology_snapshot is not None and snapshot_sink is None else []
            for protocol,rows,stamp,proof in snapshots:
                analyzed=_topology.analyze(rows,inventory,identities)
                batch.append((protocol,analyzed,stamp,uuid.uuid4().hex,proof))
            if snapshot_sink is not None:
                snapshot_sink.extend(batch)
                return entries
            if batch:
                from .monitor_persistence import bound_snmp_snapshot
                persist_snmp_bundle(self,dev,[bound_snmp_snapshot(self,dev,a,b,c,e) for a,b,c,d,e in batch])
        except SiteOwnershipChanged:
            return self.topology(device_name)
        unmanaged=sum(1 for e in entries if e.get("unmanaged"))
        METRICS.set("netconfig_topology_unmanaged_neighbors",unmanaged)
        return entries

    def _discover_neighbors_legacy(self, device_name):
        """Discover LLDP over SNMP, with read-only CDP CLI fallback."""
        dev = self.inv.get(device_name)
        if not dev:
            return []
        from .site_snmp_controller import ownership
        if ownership(self,device_name):
            return self.topology(device_name)
        entries = []
        if dev.get("snmp_version"):
            try:
                version, community, v3, port = self._snmp_params_for(dev)
                trace_cb = self.protocol_traces.callback(device_name, "snmp")
                with _snmp.trace_capture(trace_cb):
                    remote = _snmp.walk_subtree(
                        dev["host"], _topology.LLDP_REM_BASE, version=version,
                        community=community, v3=v3, port=port,
                        timeout=self.settings.get("snmp_timeout", 2.0), max_vars=512)
                    local = _snmp.walk_subtree(
                        dev["host"], _topology.LLDP_LOC_PORT_DESC, version=version,
                        community=community, v3=v3, port=port,
                        timeout=self.settings.get("snmp_timeout", 2.0), max_vars=256)
                entries = _topology.parse_lldp_walk(remote, local)
                self._refresh_topology_identity(
                    dev, version, community, v3, port,
                    facts=self.inv.get_facts(device_name) or {})
            except Exception as exc:
                from .monitor_diagnostics import snmp_reason
                _obs_event("topology_lldp_failed", device=device_name, error=snmp_reason(exc))
        if not entries and dev.get("secret_ref") and self.vault_ready():
            tp = None
            try:
                tp, enable_pw = self._connect(dev)
                driver = get_driver(dev["platform"])
                tp.discover_prompt(); driver.initialize(tp, enable_password=enable_pw)
                out = driver.run(tp, "show cdp neighbors detail")
                entries = _topology.parse_cdp_detail(out)
            except Exception:
                entries = []
            finally:
                if tp is not None:
                    tp.close()
        inventory = self._inventory_with_sysname()
        entries = _topology.analyze(
            entries, inventory, self.current_evidence(self.db.get_topology_device_identities(), "identity"))
        from .site_snmp_controller import SiteOwnershipChanged
        from .monitor_persistence import central_raw_write
        try:
            with central_raw_write(self,device_name):
                self.db.set_neighbors(device_name, entries)
        except SiteOwnershipChanged:
            return self.topology(device_name)
        unmanaged = sum(1 for e in entries if e.get("unmanaged"))
        METRICS.set("netconfig_topology_unmanaged_neighbors", unmanaged)
        return entries

    # ---- core ops --------------------------------------------------------
    def _connect(self, device):
        name = device["name"]
        ref = device.get("secret_ref")
        if not ref:
            raise RuntimeError(
                f"{name} has no SSH credential. Add one with "
                f"`netconfig device set-cred {name} --username U --ask-password`. "
                f"If this device is SNMP-only, use `netconfig snmp poll {name}` instead of collect.")
        if not self._vault_unlocked:
            raise RuntimeError(
                "vault is locked (needed to read SSH credentials). Provide the master via "
                "NETCONFIG_MASTER, or run in a terminal to be prompted; under sudo use `sudo -E`.")
        try:
            sec = self.vault.get_secret(ref)
        except KeyError as exc:
            raise RuntimeError(
                f"{name} points at vault secret '{ref}', which does not exist. "
                f"`--secret` takes a vault label, not a password. Create it with "
                f"`netconfig vault set {ref} --username U --ask-password`, or fix the device.") from exc
        username = sec.get("username")
        if not username:
            raise RuntimeError(
                f"vault secret '{ref}' has no username (SSH needs one). "
                f"Set it: `netconfig vault set {ref} --username U`.")
        password, key_path, key_pass, enable_pw = self._creds_for(device)
        trace_cb = self.protocol_traces.callback(name, "cli_ssh")
        tp = SSHTransport(
            device["host"], username, port=device["port"],
            password=None if device["use_key"] else password,
            key_path=key_path if device["use_key"] else None,
            key_passphrase=key_pass,
            connect_timeout=self.settings["connect_timeout"],
            command_timeout=self.settings["command_timeout"],
            known_hosts=self.paths.known_hosts,
            host_key_policy=self.settings["host_key_policy"],
            legacy=device["legacy"], trace_callback=trace_cb)
        try:
            tp.connect()
        except Exception as exc:
            if trace_cb:
                try:
                    trace_cb({"event_type": "connect", "operation": "ssh connect",
                              "status": "error", "error_type": type(exc).__name__,
                              "host": device["host"], "port": device["port"]})
                except Exception:
                    pass
            raise
        return tp, enable_pw

    def test_device_connection(self, host, *, port=22, use_key=False, legacy=False, ssh=None, snmp=None):
        """Explicit, read-only reachability test for an unsaved device definition.

        Logs in over SSH and waits for the CLI prompt (no commands are sent), and
        reads the SNMP system group. Nothing is stored except what any first SSH
        connection does under the configured host-key policy (pinning the host key).
        Returns [{"check", "ok", "detail"}]; credentials never appear in results.
        """
        def short(exc):
            text = str(exc).strip() or type(exc).__name__
            return text[:300]
        results = []
        if ssh is not None:
            username = str(ssh.get("username") or "").strip()
            if not username:
                results.append({"check": "SSH login", "ok": False,
                                "detail": "No SSH username: enter one or choose a saved secret that has one."})
            else:
                tp = SSHTransport(
                    host, username, port=int(port),
                    password=None if use_key else (ssh.get("password") or None),
                    key_path=(ssh.get("key_path") or None) if use_key else None,
                    key_passphrase=ssh.get("key_passphrase") or None,
                    connect_timeout=self.settings["connect_timeout"],
                    command_timeout=min(15, int(self.settings["command_timeout"])),
                    known_hosts=self.paths.known_hosts, host_key_policy=self.settings["host_key_policy"],
                    legacy=bool(legacy))
                try:
                    tp.connect()
                    prompt = tp.discover_prompt()
                    if isinstance(prompt, bytes):
                        prompt = prompt.decode("utf-8", "replace")
                    results.append({"check": "SSH login", "ok": True,
                                    "detail": f"signed in as {username}" + (f", prompt {str(prompt)[:60]}" if prompt else "")})
                except Exception as exc:
                    results.append({"check": "SSH login", "ok": False, "detail": short(exc)})
                finally:
                    try:
                        tp.close()
                    except Exception:
                        pass
        if snmp is not None:
            version = snmp.get("version") or "v2c"
            try:
                sport = int(snmp.get("snmp_port") or self.settings.get("snmp_port", 161))
                if version == "v3":
                    v3 = _snmp.V3Params(snmp.get("snmp_user") or snmp.get("username") or "",
                                        auth_proto=snmp.get("snmp_auth_proto") or None,
                                        auth_pass=snmp.get("snmp_auth_pass") or None,
                                        priv_proto=snmp.get("snmp_priv_proto") or None,
                                        priv_pass=snmp.get("snmp_priv_pass") or None)
                    facts = _snmp.poll_system(host, port=sport, version="v3", v3=v3,
                                              timeout=self.settings.get("snmp_timeout", 2.0))
                else:
                    community = snmp.get("community") or snmp.get("snmp_community") or "public"
                    facts = _snmp.poll_system(host, port=sport, version="v2c", community=community,
                                              timeout=self.settings.get("snmp_timeout", 2.0))
                name = facts.get("sysname") or "no system name"
                descr = (facts.get("sysdescr") or "").splitlines()[0][:120] if facts.get("sysdescr") else ""
                results.append({"check": f"SNMP {version}", "ok": True,
                                "detail": name + (f" ({descr})" if descr else "")})
            except Exception as exc:
                results.append({"check": f"SNMP {version}", "ok": False, "detail": short(exc)})
        return results

    @staticmethod
    def _validate_config_collect_command(command):
        return validate_config_collect_command(command)

    def config_collection_method(self, device_name):
        """Describe the effective config collection path without device I/O."""
        device = self.inv.get(device_name)
        if not device:
            return None
        profile = self.protocol_profiles.get(device_name)
        if profile and profile.get("enabled") and profile.get("protocol") != "cli_ssh":
            return {
                "mode": "structured", "protocol": profile.get("protocol"),
                "path": profile.get("path") or "", "command": "",
                "source": "protocol_profile",
            }
        driver = get_driver(device["platform"])
        override = self._validate_config_collect_command(device.get("config_collect_command") or "")
        return {
            "mode": "cli_ssh", "protocol": "cli_ssh", "path": "",
            "command": override or (driver.config_command or ""),
            "source": "device_override" if override else "platform_default",
        }

    def collect(self, device_name):
        device = self.inv.get(device_name)
        if not device:
            return CollectionResult(device_name, False, message="unknown device")
        if not (_dtypes_m(device) & {"system", "network"}):
            return CollectionResult(
                device_name, False,
                message="application-only endpoint has no SSH configuration to collect")
        profile = self.protocol_profiles.get(device_name)
        if profile and profile.get("enabled") and profile.get("protocol") != "cli_ssh":
            try:
                raw, meta = self.structured_collector.collect(device, profile)
                from . import scrub as _scrub
                stored = raw
                if device["scrub"]:
                    stored, _ = _scrub.scrub(raw)
                result = self.store.save(device_name, stored)
                proto = meta.get("protocol", profile.get("protocol"))
                self.inv.log_run(device_name, True, result["changed"], f"{proto}: " + ("changed" if result["changed"] else "no change"))
                return CollectionResult(device_name, True, changed=result["changed"],
                    message=f"{proto}: " + ("changed" if result["changed"] else "no change"),
                    version=result["version"], diff=result["diff"], config=stored)
            except Exception as exc:
                # Selected structured profiles are fail-closed.  Unexpected adapter
                # errors are normalized here rather than escaping into Web/API callers.
                if not profile.get("allow_cli_fallback"):
                    msg = f"StructuredProtocolError: {exc}"
                    self.inv.log_run(device_name, False, False, msg)
                    return CollectionResult(device_name, False, message=msg)
        tp = None
        try:
            tp, enable_pw = self._connect(device)
            driver = get_driver(device["platform"])
            tp.discover_prompt()
            driver.initialize(tp, enable_password=enable_pw)
            override = self._validate_config_collect_command(device.get("config_collect_command") or "")
            command = override or (driver.config_command or "")
            raw = driver.run(tp, override) if override else driver.fetch_config(tp)
            validator = getattr(driver, "validate_config_output", None)
            raw = (validator(raw, command=command) if callable(validator)
                   else validate_driver_config_output(raw, command=command, platform=device.get("platform") or "generic"))
            l3_result = {"status": "NOT_APPLICABLE", "routes": 0, "interfaces": 0}
            if "network" in _dtypes_m(device):
                # Reuse the authenticated CLI session. L3 evidence is an
                # independent best-effort read: a parse/command failure must not
                # discard a valid configuration snapshot.
                try:
                    l3_result = self.l3_topology.collect_from_session(
                        device, driver, tp, config_text=raw)
                except Exception as exc:
                    l3_result = {"status": "ERROR", "routes": 0, "interfaces": 0, "error": str(exc)[:200]}
            from . import scrub as _scrub
            stored = raw
            if device["scrub"]:
                stored, _ = _scrub.scrub(raw)
            result = self.store.save(device_name, stored)
            spath = self.recorder.write(device_name, tp.transcript)
            method = self.config_collection_method(device_name) or {}
            method_note = ("cli override" if method.get("source") == "device_override" else "cli default")
            msg = ("changed" if result["changed"] else "no change") + f" ({method_note})"
            self.inv.log_run(device_name, True, result["changed"], msg)
            return CollectionResult(
                device_name, True, changed=result["changed"],
                message=msg,
                version=result["version"], diff=result["diff"],
                config=stored, session_path=spath, l3=l3_result)
        except (AuthError, TransportError, DriverError, RuntimeError) as e:
            msg = f"{type(e).__name__}: {e}"
            if tp is not None:
                self.recorder.write(device_name, tp.transcript)
            self.inv.log_run(device_name, False, False, msg)
            return CollectionResult(device_name, False, message=msg)
        finally:
            if tp is not None:
                tp.close()

    def collect_all(self, only_enabled=True):
        results = []
        for dev in self.inv.all(only_enabled=only_enabled):
            if not (_dtypes_m(dev) & {"system", "network"}):
                continue
            results.append(self.collect(dev["name"]))
        return results

    def rename_device(self, old, new):
        """Rename a device everywhere: inventory + facts/stats + groups + the
        config archive directory."""
        new = (new or "").strip()
        if not new:
            raise ValueError("new name is empty")
        self.inv.rename(old, new)
        try:
            self.protocol_profiles.rename(old, new)
        except Exception:
            pass
        try:
            self.store.rename(old, new)
        except Exception:
            pass
        self.db.audit("system", "device_rename", old, new)

    def protocol_status(self, device=None):
        if device:
            dev = self.inv.get(device)
            if not dev:
                raise ValueError("unknown device")
            return {"device": device, "profile": self.protocol_profiles.get(device)}
        return [{"device": d["name"], "profile": self.protocol_profiles.get(d["name"])} for d in self.inv.all()]

    def protocol_collect(self, device):
        return self.collect(device)

    def _structured_profile_for(self, device):
        dev = self.inv.get(device)
        if not dev:
            raise ValueError("unknown device")
        profile = self.protocol_profiles.get(device)
        if not profile or not profile.get("enabled") or profile.get("protocol") == "cli_ssh":
            raise ValueError("device does not have an enabled structured protocol profile")
        return dev, profile

    def protocol_capabilities(self, device):
        dev, profile = self._structured_profile_for(device)
        return self.structured_collector.capabilities(dev, profile)

    def protocol_read_state(self, device, path=None):
        dev, profile = self._structured_profile_for(device)
        text, meta = self.structured_collector.read_state(dev, profile, path=path)
        return {"device": device, "metadata": meta, "data": text}

    def protocol_subscribe_once(self, device, path=None):
        dev, profile = self._structured_profile_for(device)
        text, meta = self.structured_collector.subscribe_once(dev, profile, path=path)
        return {"device": device, "metadata": meta, "data": text}

    def structured_change(self, device, resource, selectors, value, actor, approved=False,
                          source_kind="manual", source_ref=""):
        return self.structured_changes.execute_resource(
            device=device, resource=resource, selectors=selectors, value=value,
            actor=actor, approved=approved, source_kind=source_kind, source_ref=source_ref)

    def automation_status(self):
        subscriptions = self.telemetry.list()
        campaigns = self.campaigns.list()
        desired_states = self.desired_state.list()
        transactions = self.structured_changes.list(limit=10_000)
        now = time.time()
        return {
            "implementation_tracks": {
                "PH-4": "IMPLEMENTED_TESTING_DEFERRED",
                "NI-5": "IMPLEMENTED_TESTING_DEFERRED",
                "VM-1": "IMPLEMENTED_TESTING_DEFERRED",
                "NA-1": "IMPLEMENTED_TESTING_DEFERRED",
                "NA-2": "IMPLEMENTED_TESTING_DEFERRED",
                "HA-1": "IMPLEMENTED_TESTING_DEFERRED",
            },
            "structured_transactions": len(transactions),
            "structured_recovery_required": sum(
                1 for item in transactions if item.get("state") == "RECOVERY_REQUIRED"
            ),
            "telemetry_subscriptions": len(subscriptions),
            "telemetry_enabled": sum(1 for item in subscriptions if item.get("enabled")),
            "telemetry_due": sum(
                1
                for item in subscriptions
                if item.get("enabled") and float(item.get("next_run_ts") or 0) <= now
            ),
            "telemetry_errors": sum(1 for item in subscriptions if item.get("state") == "ERROR"),
            "desired_states": len(desired_states),
            "desired_published": sum(1 for item in desired_states if item.get("state") == "PUBLISHED"),
            "desired_state_runs": len(self.desired_state.runs(limit=10_000)),
            "campaigns": len(campaigns),
            "campaigns_active": sum(1 for item in campaigns if item.get("state") in {"RUNNING", "PAUSED"}),
            "vendor_model_packs": len(self.vendor_models.list()),
            "explicit_model_bindings": len(self.vendor_models.list_bindings()),
            "ha": self.ha.readiness(),
        }

    def backup(self, keep=5, only_enabled=True):
        """Weekly-style backup: collect every (enabled) device's current config
        and trim each device's archive to `keep` copies. Returns a summary list
        of {device, ok, changed, kept, error}."""
        summary = []
        for dev in self.inv.all(only_enabled=only_enabled):
            name = dev["name"]
            r = self.collect(name)
            kept = None
            try:
                kept = self.store.prune(name, keep)
            except Exception:
                pass
            summary.append({"device": name, "ok": r.ok,
                            "changed": getattr(r, "changed", None),
                            "kept": kept,
                            "error": None if r.ok else r.message})
        return summary

    def run(self, device_name, command):
        command = validate_read_only_command(command)
        device = self.inv.get(device_name)
        if not device:
            raise RuntimeError("unknown device")
        tp = None
        try:
            tp, enable_pw = self._connect(device)
            driver = get_driver(device["platform"])
            tp.discover_prompt()
            driver.initialize(tp, enable_password=enable_pw)
            out = driver.run(tp, command)
            self.recorder.write(device_name, tp.transcript)
            return out
        finally:
            if tp is not None:
                tp.close()

    # ---- bulk automation -------------------------------------------------
    def _apply_one(self, device, mode, body=None, extra_vars=None, save=False):
        """Run one device's part of a bulk job. Returns a result dict. Opens its
        own transport so callers can run these concurrently. No DB writes here --
        the caller persists results, keeping SQLite single-writer."""
        name = device["name"]
        tp = None
        try:
            base = None
            if mode == "remediate":
                if device.get("scrub"):
                    return {"device": name, "ok": False, "changed": False,
                            "output": "safe remediation disabled: stored config is scrubbed; "
                                      "a sanitized baseline cannot be replayed as device config"}
                base = self.store.baseline_text(name)
                if base is None:
                    return {"device": name, "ok": False, "changed": False,
                            "output": "no baseline set"}
                lines = []  # planned after a fresh live config is collected
                resolved_unresolved = []
            else:
                text, unresolved = _auto.substitute(body or "", device, extra_vars)
                lines = _auto.commands(text)
                resolved_unresolved = unresolved
            if resolved_unresolved:
                return {"device": name, "ok": False, "changed": False,
                        "output": "unresolved variables: "
                                  + ", ".join(sorted(set(resolved_unresolved)))}
            tp, enable_pw = self._connect(device)
            driver = get_driver(device["platform"])
            tp.discover_prompt()
            driver.initialize(tp, enable_password=enable_pw)
            if mode == "command":
                lines = [validate_read_only_command(c) for c in lines]
                out = "\n".join(driver.run(tp, c) for c in lines)
                errors = []
            elif mode == "remediate":
                current = driver.fetch_config(tp)
                plan = driver.remediation_plan(base, current)
                lines = plan["commands"]
                if not lines:
                    return {"device": name, "ok": True, "changed": False,
                            "output": "already matches baseline"}
                guard = driver.begin_rollback_guard(tp)
                try:
                    out, errors = driver.apply_lines(tp, lines, save=False, remediation=True)
                    if errors:
                        raise DriverError("remediation command errors: " +
                                          "; ".join(f"{line}: {e}" for line, e in errors))
                    verify = driver.fetch_config(tp)
                    post = driver.remediation_plan(base, verify)
                    if post["commands"]:
                        raise DriverError("post-change verification still differs from baseline")
                    driver.commit_rollback_guard(tp, guard, save=save)
                    out = (out + "\n[verified] semantic baseline match").strip()
                    errors = []
                except Exception:
                    driver.leave_rollback_guard_armed(tp, guard)
                    raise
            else:  # config
                out, errors = driver.apply_lines(tp, lines, save=save)
            self.recorder.write(name, tp.transcript)
            ok = not errors
            msg = out if ok else (out + "\n[errors] " +
                                  "; ".join(f"{line}: {e}" for line, e in errors))
            return {"device": name, "ok": ok, "changed": bool(lines and mode != "command"),
                    "output": msg}
        except (AuthError, TransportError, DriverError, RuntimeError) as e:
            if tp is not None:
                self.recorder.write(name, tp.transcript)
            return {"device": name, "ok": False, "changed": False,
                    "output": f"{type(e).__name__}: {e}"}
        finally:
            if tp is not None:
                tp.close()

    def bulk(self, devices, *, mode="command", body=None, extra_vars=None,
             save=False, max_workers=None, on_result=None):
        """Run `mode` across `devices` concurrently. mode in command|config|
        remediate. Returns a list of per-device result dicts. `on_result` is an
        optional callback(result) invoked as each finishes (in the main thread)."""
        if not self._vault_unlocked and not self.vault_ready():
            raise RuntimeError("vault locked; unlock before running jobs")
        workers = max_workers or self.settings.get("bulk_workers", 5)
        results = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            futs = {ex.submit(self._apply_one, d, mode, body, extra_vars, save): d
                    for d in devices}
            for fut in concurrent.futures.as_completed(futs):
                r = fut.result()
                results.append(r)
                if on_result:
                    on_result(r)
        results.sort(key=lambda r: r["device"])
        return results

    # ---- drift / remediation --------------------------------------------
    def check_drift(self, device_name):
        return self.store.drift(device_name)

    def remediate(self, device_name, save=False):
        dev = self.inv.get(device_name)
        if not dev:
            return {"device": device_name, "ok": False, "output": "unknown device"}
        return self._apply_one(dev, "remediate", save=save)

    # ---- SNMP ------------------------------------------------------------
    def _snmp_params_for(self, device):
        ref = device.get("snmp_ref")
        sec = {}
        if ref:
            if not self._vault_unlocked:
                raise RuntimeError("vault locked; needed for SNMP credentials")
            sec = self.vault.get_secret(ref)
        version = device.get("snmp_version") or "v2c"
        port = int(sec.get("snmp_port") or self.settings.get("snmp_port", 161))
        if version == "v3":
            v3 = _snmp.V3Params(
                sec.get("snmp_user") or sec.get("username") or "",
                auth_proto=sec.get("snmp_auth_proto"),
                auth_pass=sec.get("snmp_auth_pass"),
                priv_proto=sec.get("snmp_priv_proto"),
                priv_pass=sec.get("snmp_priv_pass"))
            return version, None, v3, port
        community = sec.get("community") or sec.get("snmp_community") or "public"
        return version, community, None, port

    def _durable_snmp(self):
        """Central SNMP polls use the durable evidence cycle on this backend."""
        from .monitor_persistence import CENTRAL_SNMP_BACKENDS
        return getattr(self.db,"dialect","sqlite") in CENTRAL_SNMP_BACKENDS

    def _central_snmp_params(self, dev):
        from .monitor_persistence import central_credential_proof
        from contextlib import nullcontext
        with self.vault.guard() if dev.get("snmp_ref") else nullcontext():
            params=self._snmp_params_for(dev)
            proof=central_credential_proof(self,dev,("snmp_ref",))
        return params,proof

    def snmp_walk(self, device_name, root="1.3.6.1.2.1.1", max_vars=400):
        """Walk an OID subtree and resolve each OID to a name via the MIB automap.
        Returns list of {oid, name, value}."""
        dev = self.inv.get(device_name)
        if not dev:
            raise RuntimeError("unknown device")
        version, community, v3, port = self._snmp_params_for(dev)
        trace_cb = self.protocol_traces.callback(device_name, "snmp")
        with _snmp.trace_capture(trace_cb):
            pairs = _snmp.walk_subtree(dev["host"], root, version=version, community=community,
                                       v3=v3, port=port,
                                       timeout=self.settings.get("snmp_timeout", 2.0),
                                       max_vars=max_vars)
        out = []
        for oid, val in pairs:
            mapped = self.mibindex.resolve_detail(oid)
            out.append({"oid": oid, "name": mapped["name"], "value": val,
                        "mib_source": mapped["source"], "mapped": mapped["mapped"]})
        return out

    def _poll_vendor_mibs(self, device_name, dev, facts, version, community, v3, port, force=False, credential_proof=None, *, snapshot_sink=None):
        from .vendor_profiles import collection_specs, is_excluded
        from .monitor_persistence import central_raw_write, persist_snmp_raw
        from .monitor_diagnostics import snmp_reason
        observed_at=time.time()
        def save_vendor(entries,roots,error=""):
            if self._durable_snmp():
                import uuid
                snapshot=("vendor",{"entries":entries,"roots":roots,"error":error},observed_at,uuid.uuid4().hex,credential_proof)
                if snapshot_sink is not None:
                    snapshot_sink.append(snapshot)
                else:
                    from .monitor_persistence import bound_snmp_snapshot
                    snapshot=bound_snmp_snapshot(self,dev,snapshot[0],snapshot[1],snapshot[2],snapshot[4])
                    persist_snmp_raw(self,dev,snapshot[0],snapshot[1],observed_at=snapshot[2],sample_token=snapshot[3],credential_proof=snapshot[4])
            else:
                with central_raw_write(self,device_name):
                    self.db.set_mib_values(device_name,entries,roots=roots,error=error)
        profile=self.vendor_profiles.match(facts.get("sysobjectid", ""))
        roots=collection_specs(profile) if profile else self.mibindex.collection_roots(facts.get("sysobjectid", ""), max_roots=12)
        if not roots:
            save_vendor([],0)
            return {"objects": 0, "roots": 0, "skipped": "no matching vendor profile or MIB objects"}
        previous = self.db.get_mib_poll_status(device_name)
        min_interval = max(300, int(self.settings.get("snmp_poll_interval", 0) or 0) * 10)
        if not force and previous and time.time()-float(previous.get("ts") or 0)<min_interval:
            return {"objects":previous.get("objects",0),"roots":previous.get("roots",0),"skipped":"not due","profile":profile.id if profile else ""}
        found={}; errors=[]; total_limit=profile.total_limit if profile else 400
        for spec in roots:
            remaining=total_limit-len(found)
            if remaining <= 0:
                break
            try:
                pairs=_snmp.walk_subtree(dev["host"],spec["root"],version=version,community=community,v3=v3,port=port,timeout=self.settings.get("snmp_timeout",2.0),max_vars=min(int(spec.get("max_values",80)) if profile else 80,remaining))
                root=str(spec["root"]).lstrip(".")
                for oid,value in pairs:
                    oid=str(oid or "").lstrip(".")
                    if profile and (is_excluded(profile, oid) or not (oid == root or oid.startswith(root + "."))):
                        continue
                    detail = self.mibindex.resolve_detail(oid)
                    source = detail["source"] or (
                        f"Vendor Profile {profile.id}:{spec['id']}" if profile
                        else spec.get("source", "Uploaded MIB"))
                    found[oid]={"oid":oid,"name":detail["name"],"value":value,"mib_source":source}
            except Exception as exc:
                errors.append(snmp_reason(exc))
        error='; '.join(errors[:5])
        save_vendor(list(found.values()),len(roots),error)
        return {"objects":len(found),"roots":len(roots),"error":error,"profile":profile.id if profile else ""}

    def storage_status(self):
        try:
            self.db.heartbeat_cluster_node(
                self.cluster_node_id, time.time(), getattr(self, "cluster_instance_id", None))
        except Exception:
            pass
        out = self.db.readiness()
        out["node_id"] = self.cluster_node_id
        out["core_db_password_source"] = self.core_db_password_source or "none"
        return out

    def scheduler_leader(self, name):
        """True when this ACTIVE node may start a singleton background scheduler.

        SQLite deliberately stays single-node. PostgreSQL uses a session-scoped
        advisory lock, released automatically if the DB connection dies. A node
        in DRAINING/DRAINED state never acquires new scheduler leadership.
        """
        from .ha_runtime import scheduler_allowed
        if not scheduler_allowed(self):
            try:
                self.db.advisory_unlock(f"netconfig:scheduler:{name}")
            except Exception:
                pass
            return False
        if hasattr(self, "ha") and not self.ha.accepts_automation_work():
            return False
        return bool(self.db.try_advisory_lock(f"netconfig:scheduler:{name}"))

    def _pg_password(self):
        """DB password from the vault (like the SMTP/O365 secrets), or "" when
        the vault is locked or no password is stored."""
        try:
            if self._vault_unlocked:
                return self.vault.get_secret(_ifhistory.VAULT_SECRET).get("password") or ""
        except Exception:
            pass
        return ""

    def _history_backend(self):
        """Current interface-history backend, rebuilt if its settings (or the
        resolved DB password) changed. Returns None when disabled/unconfigured."""
        pw = self._pg_password()
        key = (bool(self.settings.get("if_history_enabled")),
               (self.settings.get("if_history_dsn") or "").strip(),
               self.settings.get("if_history_pg_host"), self.settings.get("if_history_pg_port"),
               self.settings.get("if_history_pg_dbname"), self.settings.get("if_history_pg_user"),
               self.settings.get("if_history_pg_sslmode"),
               # legacy fallback remains part of the cache key for upgrades
               self.settings.get("pg_host"), self.settings.get("pg_port"),
               self.settings.get("pg_dbname"), self.settings.get("pg_user"),
               self.settings.get("pg_sslmode"),
               168, bool(pw))
        if key != self._ifhist_key:
            self._ifhist_key = key
            self._ifhist = _ifhistory.get_backend(self.settings, password=pw)
        return self._ifhist

    def _refresh_sensors_and_bridge_events(self, device_name, *, refresh_aggregate=True):
        """Refresh canonical Sensors and bridge only newly durable transitions.

        The high-water mark is captured before the DB-only Sensor refresh.  This
        preserves MC-1/MC-2 no-extra-device-I/O behavior and prevents unchanged
        refreshes from generating MC-3 operational events.
        """
        before_id = self.sensors.latest_transition_id()
        facts=self.inv.get_facts(device_name) or {}
        if facts and not facts.get("reachable"):
            self.snmp_channels.invalidate(device_name)
            self.interface_channels.invalidate(device_name)
        else:
            self.sensors.refresh_vendor_profile(device_name, self.vendor_profiles.match(facts.get("sysobjectid", "")))
        self.sensors.refresh_device_health(device_name)
        if refresh_aggregate:
            self.sensors.refresh_endpoint_evidence("")
        bridged = []
        transitioned_links = set()
        for transition in self.sensors.transitions_after_id(before_id, device=device_name):
            if transition.get("sensor_type") == "interface.status":
                transitioned_links.add(transition["resource"])
            row = self.events.record_sensor_transition(transition)
            if row is not None:
                bridged.append(row)
        self.events.refresh_poll_suppressions(device_name, transitioned_links)
        self.alert_lifecycle.reconcile_sensor_conditions(device=device_name)
        return bridged

    def snmp_poll(self, device_name, interfaces=True, vendor_force=False, *, refresh_aggregate=True):
        # Both scheduled and explicit monitoring polls use the same admission
        # claim on SQLite and PostgreSQL; a reviewed Stop-check cannot activate
        # during this bundle, and a held device is not polled.
        from .stop_checks import central, SNMP_BUNDLE_KEY
        if not central(self):
            return self._snmp_poll_admitted(device_name, interfaces, vendor_force,
                                            refresh_aggregate=refresh_aggregate)
        from .monitor_schedule import claim_check, release_check
        if not claim_check(self, device_name, SNMP_BUNDLE_KEY):
            return {"ok": False, "skipped": "monitor-admission",
                    "error": "Monitoring poll is held or an overlapping check has not drained."}
        try:
            return self._snmp_poll_admitted(device_name, interfaces, vendor_force,
                                            refresh_aggregate=refresh_aggregate)
        finally:
            release_check(self, device_name, SNMP_BUNDLE_KEY)

    def _snmp_poll_admitted(self, device_name, interfaces=True, vendor_force=False, *, refresh_aggregate=True):
        dev = self.inv.get(device_name)
        if not dev:
            return {"ok": False, "error": "unknown device"}
        from .site_snmp_controller import ownership, central_write, SiteOwnershipChanged
        if ownership(self,device_name):
            return {"ok":False,"error":"SNMP is assigned to a site collector","skipped":"site-owned"}
        # Durable evidence cycle (all categories saved and projected together)
        # on SQLite and PostgreSQL; crash recovery is local-only by design.
        local = self._durable_snmp()
        recovery_flags=(bool(interfaces),bool(vendor_force),bool(refresh_aggregate))
        if local:
            from . import snmp_recovery as recovery
            try:
                resumed=recovery.apply(self,dev,recovery_flags)
            except recovery.StageInvalid as exc:
                return {"ok":False,"reason_code":"DEFERRED_AUTHORITY","error":str(exc)}
            except Exception:
                # A temporarily unavailable Vault or failed DB commit must
                # not turn a retained acquisition into a new Down observation.
                return {"ok":False,"reason_code":"PERSISTENCE_PENDING",
                        "error":"Stored SNMP acquisition could not be resumed; review Vault and storage."}
            if resumed is not None:
                snapshots,saved=resumed
                try:
                    samples=next((value for snapshot,value in zip(snapshots,saved) if snapshot[0]=="interfaces"),None)
                    if samples:
                        backend=self._history_backend()
                        if backend is not None:
                            backend.write(device_name,samples)
                except Exception:
                    pass
                facts=self.inv.get_facts(device_name) or {}
                return {"ok":True,"recovered":True,"interfaces":next((len(x[1]) for x in snapshots if x[0]=="interfaces"),None),
                        **{key:facts.get(key,"") for key in ("sysname","sysdescr","uptime","sysobjectid","reachable")}}
        # Capture the effective definitions before acquisition; changing them
        # while collecting must not mint a new authority for the old payload.
        try:
            recovery_request = recovery._request(self,dev,recovery_flags) if local else None
        except Exception:
            return {"ok":False,"reason_code":"DEFERRED_AUTHORITY",
                    "error":"SNMP acquisition definitions unavailable; no check executed."}
        system_acquired = False
        system_saved = False
        preflight = True
        credential_proof=None
        try:
            if local:
                params,credential_proof=self._central_snmp_params(dev)
            else:
                params=self._snmp_params_for(dev)
            version,community,v3,port=params
            preflight = False
            system_stamp=time.time()
            trace_cb = self.protocol_traces.callback(device_name, "snmp")
            with _snmp.trace_capture(trace_cb):
                facts = _snmp.poll_system(dev["host"], port=port, version=version,
                                          community=community, v3=v3,
                                          timeout=self.settings.get("snmp_timeout", 2.0))
            system_acquired = True
            # Stage local observations in memory. No monitoring DB transaction
            # spans network I/O, and no external history is published precommit.
            batch=[]
            topology_snapshot=None
            if local:
                import uuid
                batch.append(("system",facts,system_stamp,uuid.uuid4().hex,credential_proof))
                identity_sample=self._refresh_topology_identity(
                    dev,version,community,v3,port,facts=facts,credential_proof=credential_proof,collect_only=True)
                if identity_sample is not None:
                    identity,identity_stamp=identity_sample
                    topology_snapshot=("topology",{"identity":identity,"interfaces":None},identity_stamp,uuid.uuid4().hex,credential_proof)
                    batch.append(topology_snapshot)
            else:
                with central_write(self,device_name):
                    self.inv.set_facts(device_name, **facts)
                self._refresh_topology_identity(
                    dev,version,community,v3,port,facts=facts,credential_proof=credential_proof)
                system_saved = True
            with _snmp.trace_capture(trace_cb):
                vendor_result = self._poll_vendor_mibs(
                    device_name, dev, facts, version, community, v3, port,
                    force=vendor_force,credential_proof=credential_proof,**({"snapshot_sink":batch} if local else {}))
            iface_count = None
            invalidate_interface = False
            network_reason = None
            network_collected = False
            discovered_entries = None
            if interfaces:
                try:
                    interface_stamp=time.time()
                    with _snmp.trace_capture(trace_cb):
                        ifs = _snmp.poll_interfaces(
                            dev["host"], port=port, version=version, community=community,
                            v3=v3, timeout=self.settings.get("snmp_timeout", 2.0))
                    if not ifs:
                        raise _snmp.SNMPError("No interface evidence returned; saved evidence retained")
                    ifs=[dict(row,uptime_ticks=facts.get("uptime_ticks")) for row in ifs]
                    from .interface_channels import context as interface_context
                    from .site_snmp_controller import write_transaction
                    if local:
                        batch.append(("interfaces",ifs,interface_stamp,uuid.uuid4().hex,credential_proof))
                        samples=[]
                        iface_count = len(ifs)
                    else:
                        with write_transaction(self.db.conn), central_write(self,device_name):
                            samples = self.inv.set_interfaces(
                                device_name, ifs, history_seconds=7 * 86400,
                                source_identity=interface_context(dev),
                                max_gap_seconds=max(60,min(3600,3*int(self.settings.get("snmp_poll_interval") or 300))))
                            iface_count = len(ifs)
                            self.db.set_topology_interfaces(device_name, ifs)
                    backend = self._history_backend() if not local else None
                    if backend is not None and samples:
                        # best-effort: a history-store failure must never abort a poll
                        try:
                            backend.write(device_name, samples)
                        except Exception:
                            pass
                    if "network" in _dtypes_m(dev):
                        try:
                            network_stamp=time.time()
                            ifdescr = {str(i["ifindex"]): i.get("descr", "") for i in ifs}
                            with _snmp.trace_capture(trace_cb):
                                ip_neighbors = _snmp.poll_ip_neighbors(
                                    dev["host"], port=port, version=version, community=community,
                                    v3=v3, timeout=self.settings.get("snmp_timeout", 2.0),
                                    ifdescr=ifdescr)
                                vlan_fdb = _snmp.poll_vlan_fdb(
                                    dev["host"], port=port, version=version, community=community,
                                    v3=v3, timeout=self.settings.get("snmp_timeout", 2.0),
                                    ifdescr=ifdescr)
                            if local:
                                batch.append(("network_tables",{"ip_neighbors":ip_neighbors,"vlan_fdb":vlan_fdb},network_stamp,uuid.uuid4().hex,credential_proof))
                            else:
                                from .monitor_persistence import central_raw_write
                                with central_raw_write(self,device_name):
                                    self.db.set_ip_neighbors(device_name, ip_neighbors)
                                    self.db.set_vlan_fdb(device_name, vlan_fdb)
                                    # Keep legacy device-detail views populated from the new
                                    # authoritative tables without an extra SNMP walk.
                                    self.db.set_arp(device_name, [
                                        {"ip": r.get("ip", ""), "mac": r.get("mac", ""),
                                         "ifindex": r.get("ifindex", "")}
                                        for r in ip_neighbors if r.get("address_family") == "ipv4"
                                    ])
                                    self.db.set_mac_table(device_name, [
                                        {"mac": r.get("mac", ""), "port": r.get("bridge_port", ""),
                                         "ifindex": r.get("ifindex", ""), "ifdescr": r.get("ifdescr", "")}
                                        for r in vlan_fdb
                                    ])
                            if local:
                                # Do not leave a partially appended discovery on
                                # an unexpected staging failure.
                                adjacency=[]
                                discovered_entries=self._discover_neighbors_admitted(device_name,snapshot_sink=adjacency,
                                    staged_facts=facts,staged_topology=topology_snapshot)
                                batch.extend(adjacency)
                                network_collected=True
                            else:
                                self._discover_neighbors_admitted(device_name)
                                eps = self.endpoint_inventory()
                                summ = _network_intelligence.summary(eps)
                                METRICS.set("netconfig_endpoints_total", summ["total"])
                                METRICS.set("netconfig_endpoints_attached", summ["attached"])
                                METRICS.set("netconfig_endpoints_ambiguous", summ["ambiguous"])
                        except SiteOwnershipChanged:
                            raise
                        except Exception as exc:
                            if local:
                                from .monitor_diagnostics import snmp_reason
                                # Acquisition errors may retain previous raw
                                # evidence. No acquired snapshot has been saved.
                                network_reason=snmp_reason(exc)
                                _obs_event("central_network_tables_failed",device=device_name,error=network_reason)
                except SiteOwnershipChanged:
                    raise
                except Exception as e:
                    if local:
                        # Optional acquisition failure: keep raw data, and apply
                        # the existing inconclusive interface presentation only
                        # inside the same commit as the successful System sample.
                        invalidate_interface=True
                    else:
                        with central_write(self,device_name):
                            self.interface_channels.invalidate(device_name)
                    from .monitor_diagnostics import snmp_reason
                    iface_count = ("iface walk failed: saved evidence retained; "+snmp_reason(e)) if local else f"iface walk failed: {e}"
            # MC-1/MC-2: collection produces persisted evidence and canonical Sensor
            # state. MC-3 bridges only durable state transitions into the event stream.
            projection_error = False
            def callback():
                if local:
                    recovery.require_request(self,dev,recovery_flags,recovery_request)
                    if invalidate_interface:
                        self.interface_channels.invalidate(device_name)
                value=self._refresh_sensors_and_bridge_events(device_name,refresh_aggregate=refresh_aggregate)
                if local:
                    recovery.require_request(self,dev,recovery_flags,recovery_request)
                return value
            try:
                from .monitor_persistence import central_snmp_projection, persist_complete_snmp_cycle
                if local:
                    from .monitor_persistence import bound_snmp_snapshot
                    batch=[bound_snmp_snapshot(self,dev,category,payload,stamp,proof)
                           for category,payload,stamp,_,proof in batch]
                    if recovery.stage(self,dev,batch,recovery_flags,invalidate_interface,expected_request=recovery_request):
                        applied=recovery.apply(self,dev,recovery_flags)
                        if applied is None:
                            raise RuntimeError("Central SNMP staged acquisition disappeared.")
                        batch,saved=applied
                    else:
                        saved=persist_complete_snmp_cycle(self,dev,batch,callback)
                    system_saved=True
                else:
                    central_snmp_projection(self,device_name,callback)
            except SiteOwnershipChanged:
                raise
            except Exception:
                if local:
                    return {"ok":False,"raw_system_saved":False,"reason_code":"PERSISTENCE_FAILED",
                            "projection_error":"Central SNMP transaction rolled back; previous evidence retained.",
                            "error":"SNMP result could not be fully saved; retained evidence was not marked Down."}
                projection_error = True
            if local:
                # External feeds and noncanonical metrics are best-effort and
                # strictly after the root commit. No remote success is inferred.
                try:
                    samples=next((value for snapshot,value in zip(batch,saved) if snapshot[0]=="interfaces"),None)
                    if samples:
                        backend=self._history_backend()
                        if backend is not None:
                            backend.write(device_name,samples)
                    if discovered_entries is not None:
                        METRICS.set("netconfig_topology_unmanaged_neighbors",sum(1 for e in discovered_entries if e.get("unmanaged")))
                    if network_collected:
                        summ=_network_intelligence.summary(self.endpoint_inventory())
                        METRICS.set("netconfig_endpoints_total",summ["total"])
                        METRICS.set("netconfig_endpoints_attached",summ["attached"])
                        METRICS.set("netconfig_endpoints_ambiguous",summ["ambiguous"])
                except Exception:
                    pass
            return {"ok": True, "interfaces": iface_count,
                    "vendor_mib": vendor_result, **facts,
                    **({"network_quality":"unknown","network_reason_code":network_reason}
                       if network_reason else {}),
                    **({"projection_error": "Derived Sensor projection failed; raw evidence retained."}
                       if projection_error else {})}
        except SiteOwnershipChanged:
            return {"ok":False,"error":"SNMP ownership changed during collection","skipped":"site-owned"}
        except Exception as e:
            if local and system_acquired:
                return {"ok":False,"raw_system_saved":system_saved,"reason_code":"PERSISTENCE_FAILED",
                        "error":"SNMP result could not be fully saved; retained evidence was not marked Down."}
            if local:
                from .monitor_diagnostics import snmp_reason, REASONS
                from .monitor_persistence import central_raw_write, central_snmp_projection, persist_snmp_raw, bound_snmp_snapshot
                code=snmp_reason(e,preflight=preflight)
                try:
                    snapshot=bound_snmp_snapshot(self,dev,"system",{"reachable":False,"error":code},system_stamp if not preflight else time.time(),credential_proof)
                    with central_raw_write(self,device_name):
                        persist_snmp_raw(self,dev,snapshot[0],snapshot[1],observed_at=snapshot[2],sample_token=snapshot[3],credential_proof=snapshot[4])
                        central_snmp_projection(self,device_name,lambda:self._refresh_sensors_and_bridge_events(
                            device_name,refresh_aggregate=refresh_aggregate))
                except SiteOwnershipChanged:
                    return {"ok":False,"error":"SNMP ownership changed during collection","skipped":"site-owned"}
                except Exception:
                    return {"ok":False,"reason_code":"PERSISTENCE_FAILED","error":REASONS["PERSISTENCE_FAILED"]}
                detail=REASONS[code]
                if str(e)=="SNMPv3 authentication password is missing. Enter it in the SNMP credentials.":
                    detail="SNMPv3 authentication password is missing. Enter it in the SNMP credentials."
                return {"ok":False,"quality":"unknown","reason_code":code,"reason_summary":detail,"error":detail}
            try:
                with central_write(self,device_name):
                    self.inv.set_facts(device_name, reachable=False, error=str(e))
                try:
                    from .monitor_persistence import central_snmp_projection
                    central_snmp_projection(self, device_name,
                                            lambda: self._refresh_sensors_and_bridge_events(
                                                device_name, refresh_aggregate=refresh_aggregate))
                except SiteOwnershipChanged:
                    raise
                except Exception:
                    pass
            except SiteOwnershipChanged:
                return {"ok":False,"error":"SNMP ownership changed during collection","skipped":"site-owned"}
            return {"ok": False, "error": str(e)}

    def snmp_poll_all(self, vendor_force=False):
        """Poll every SNMP-enabled device with a bounded worker pool."""
        from .site_snmp_controller import ownership
        devices = [d for d in self.inv.all() if d.get("snmp_version") and not ownership(self,d["name"])]
        workers = max(1, min(int(self.settings.get("snmp_workers", 8) or 8),
                             max(1, len(devices))))
        out = {}
        started = time.monotonic()
        METRICS.set("netconfig_snmp_poll_queue_depth", len(devices))
        if not devices:
            return out
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers,
                                                   thread_name_prefix="snmp") as ex:
            futs = {ex.submit(self.snmp_poll, d["name"], vendor_force=vendor_force, refresh_aggregate=False): d
                    for d in devices}
            pending = len(futs)
            for fut in concurrent.futures.as_completed(futs):
                d = futs[fut]
                try:
                    result = fut.result()
                except Exception as e:
                    result = {"ok": False, "error": str(e)}
                out[d["name"]] = result
                pending -= 1
                METRICS.set("netconfig_snmp_poll_queue_depth", pending)
                METRICS.inc("netconfig_snmp_polls_total")
                if not result.get("ok") and result.get("skipped") != "monitor-admission":
                    METRICS.inc("netconfig_snmp_poll_failures_total")
        # The global endpoint Sensor is written once after this central round,
        # not once for every device. Manual and remote paths keep their prior
        # semantics. The summary is derived from retained evidence only.
        self.snmp_aggregate_error = ""
        try:
            from .monitor_persistence import central_aggregate_projection
            central_aggregate_projection(self, lambda: self.sensors.refresh_endpoint_evidence(""))
        except Exception:
            self.snmp_aggregate_error = "Endpoint aggregate projection failed; raw evidence retained."
            _obs_event("snmp_aggregate_projection_failed")
        failures = sum(1 for r in out.values() if not r.get("ok") and r.get("skipped") != "monitor-admission")
        reachable = sum(1 for r in out.values() if r.get("reachable") is True)
        METRICS.set("netconfig_snmp_poll_last_duration_seconds",
                    time.monotonic() - started)
        METRICS.set("netconfig_snmp_devices_total", len(devices))
        METRICS.set("netconfig_snmp_devices_reachable", reachable)
        _obs_event("snmp_poll_all", devices=len(devices), workers=workers,
                   failures=failures)
        return out

    def close(self):
        if hasattr(self, "_history_maintenance"):
            self._history_maintenance.close()
        if hasattr(self, "_console_operations"):
            self._console_operations.close()
        self.db.close()
