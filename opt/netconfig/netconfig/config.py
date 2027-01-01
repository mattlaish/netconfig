"""
config.py -- Filesystem layout and settings for a netconfig instance.

Everything lives under one data directory (default: ./netconfig-data, overridable
via $NETCONFIG_HOME). Kept as plain paths so the operator can see and back up
exactly what exists.
"""

import os
import json
from .history_policy import enforce_settings

DEFAULT_HOME = os.environ.get("NETCONFIG_HOME", os.path.abspath("netconfig-data"))


class Paths:
    def __init__(self, home=None):
        self.home = home or DEFAULT_HOME
        os.makedirs(self.home, exist_ok=True)

    @property
    def inventory_db(self):
        return os.path.join(self.home, "inventory.db")

    @property
    def vault_file(self):
        return os.path.join(self.home, "credentials.vault")

    @property
    def configs_dir(self):
        return os.path.join(self.home, "configs")

    @property
    def sessions_dir(self):
        return os.path.join(self.home, "sessions")

    @property
    def known_hosts(self):
        return os.path.join(self.home, "known_hosts")

    @property
    def settings_file(self):
        return os.path.join(self.home, "settings.json")


DEFAULT_SETTINGS = {
    "keep_versions": 30,
    "record_sessions": True,
    "scrub_sessions": False,
    "connect_timeout": 15,
    "command_timeout": 60,
    "host_key_policy": "accept-new",   # accept-new | yes | no
    "web_bind": "127.0.0.1",
    "web_port": 8778,
    "web_tls_cert": "",               # optional PEM certificate for built-in TLS
    "web_tls_key": "",                # optional PEM private key for built-in TLS
    "cookie_secure": False,            # add Secure to the session cookie; enable when
                                       # the console is fronted by the WAF for TLS
    "optional_icmp_checks": False,
    "optional_device_templates": False,
    "optional_policy_inheritance": False,
    "optional_availability_reports": False,
    "optional_discovery_enrollment": False,
    "optional_site_collectors": False,
    "optional_site_snmp": False,
    "optional_high_availability": False,
    "optional_ipam": False,
    "workspace_alerts": None,
    "workspace_incidents": None,
    "workspace_changes": None,
    "workspace_security_intake": None,
    "endpoint_port_filters": None,       # per-device excluded ports and AP/server exceptions
    "bulk_workers": 5,                 # concurrent SSH sessions for bulk jobs
    "snmp_workers": 8,                 # bounded concurrent SNMP polls
    "snmp_timeout": 2.0,
    "snmp_standard_hardware": True,     # ADP-19 ENTITY-SENSOR / ENTITY-STATE / UPS-MIB walks
    "snmp_port": 161,
    "snmp_poll_interval": 0,           # seconds; >0 enables the background poller
    "snmp_history_seconds": 1800,      # rolling window kept for live graphs
    "network_intelligence_max_age_seconds": 1800, # freshness budget for endpoint correlation
    "core_db_backend": "sqlite",       # sqlite (single-node dev) | postgres (PH-2 production core)
    "core_db_application_name": "netconfig",
    "pg_max_concurrent_transactions": 8, # bounded dedicated DB-only transactions (R62)
    "pg_transaction_acquire_timeout_seconds": 5.0, # fail bounded on pool/budget pressure
    "pg_transaction_retry_attempts": 3, # serialization/deadlock only; never replay connection-loss writes
    "cluster_node_id": "",             # optional stable node id; generated from host/pid when blank
    "cluster_failure_domain": "",       # explicit rack/AZ/site identity for R63 HA readiness
    "cluster_stale_seconds": 90,         # heartbeat freshness budget for HA membership
    "distributed_task_lease_seconds": 60, # bounded PH-6/R63 worker ownership lease
    "if_history_enabled": False,       # persist long interface throughput history
    "if_history_hours": 168,            # retention / default history window (hours)
    "if_history_bucket_seconds": 600,   # downsample bucket for 24h history reads
    # PostgreSQL connection for the history store (Settings -> Database). The
    # password is kept in the vault, never here. if_history_dsn is a legacy
    # single-string override; when set it wins over the discrete columns.
    "pg_host": "",
    "pg_port": 5432,
    "pg_dbname": "",
    "pg_user": "",
    "pg_sslmode": "prefer",            # disable|allow|prefer|require|verify-ca|verify-full
    "if_history_pg_host": "",
    "if_history_pg_port": 5432,
    "if_history_pg_dbname": "",
    "if_history_pg_user": "",
    "if_history_pg_sslmode": "prefer",
    "if_history_dsn": "",
    "backup_keep": 5,                  # config copies kept per device by the weekly backup
    "netflow_enabled": False,          # run the NetFlow collector in the console
    "netflow_port": 2055,              # UDP port to receive NetFlow exports
    "netflow_max_flows": 10000,        # recent flows kept per exporter (in memory, ~1 KB each)
    "netflow_sampling_overrides": {},
    "netflow_exporter_aliases": {},
    "discovery_rescan_enabled": False,  # DSC-10 scheduled rescans of approved ranges (Discovery page)
    "discovery_rescan_intervals": {},   # {range id: hours}; 0 or absent = manual only
    "siem_forward": {},                 # OPS-08 syslog/CEF forwarding of audit and alerts (Administration → SIEM forwarding)
    "web_public_url": "",               # NTF-10 links in notifications; blank = no links     # FLW-03 {exporter IP: device name} for exports from another address  # {exporter IP: N} for exporters that sample without reporting it
    "netflow_resolve_names": False,    # reverse-DNS host names on traffic views (background, cached)
    "netflow_history_enabled": True,   # 24h PostgreSQL flows using History DB credentials
    "syslog_enabled": False,          # bounded UDP syslog receiver for change-triggered collect
    "syslog_bind": "0.0.0.0",
    "syslog_port": 5514,               # non-privileged default; forward udp/514 if desired
    "syslog_queue_size": 256,
    "syslog_debounce_seconds": 30,
    "snmp_trap_enabled": False,          # NI-3 bounded SNMP v1/v2c trap receiver
    "snmp_trap_bind": "0.0.0.0",
    "snmp_trap_port": 5162,              # non-privileged default; forward udp/162 if desired
    "snmp_trap_queue_size": 256,
    "snmp_trap_targeted_repoll": True,
    "snmp_trap_repoll_debounce_seconds": 30,
    "operational_event_dedup_seconds": 30,
    "operational_suppression_ttl_seconds": 300,
    "interface_flap_window_seconds": 300,  # 0 disables summary
    "interface_flap_min_transitions": 4,
    "interface_flap_notification_delay_seconds": 0,  # opt-in unsent short-cycle coalescing
    "operational_impact_max_depth": 16,
    "operational_alert_min_severity": "WARNING", # NI-4 minimum severity promoted to alert lifecycle
    "operational_notifications_enabled": False, # enqueue/send NI-4 alert/report SMTP notifications
    "operational_lifecycle_interval": 0, # seconds; 0=off; processes due reports and delivery retries
    "telemetry_scheduler_interval": 0, # NI-5 seconds; 0=off; runs due bounded gNMI telemetry windows
    "operational_notification_max_attempts": 5,
    "operational_notification_backoff_base_seconds": 60,
    "operational_notification_backoff_max_seconds": 3600,
    "digest_interval": 0,              # seconds; 0=off, e.g. 86400 daily
    "evidence_signing_required": False, # require signatures for newly-created evidence bundles
    "evidence_trusted_fingerprints": [], # independent Ed25519 SHA-256 SPKI trust pins
    "diagnostic_maintenance_interval": 0, # seconds; 0=off, min 60 when enabled
    "debug_bundle_keep": 10,              # newest support bundles kept per maintenance pass
    "case_export_retention_days": 0,      # 0=retain archives; metadata always remains
    "protocol_trace_retention_days": 0,   # 0=retain; only unlinked inactive traces auto-prune
    "monitor_poll_interval": 0,        # seconds; 0 = off. Background port/http/tls polling
    "monitor_workers": 8,              # bounded isolated target checks
    "monitor_check_deadline": 20,      # hard process deadline, including DNS
    "monitor_history_days": 7,         # how long to keep monitor history
    "smtp_enabled": False,             # send alert emails
    "smtp_host": "",
    "smtp_port": 587,
    "smtp_starttls": True,
    "smtp_user": "",
    "smtp_from": "",
    "smtp_to": "",                     # comma-separated recipients
    "o365_enabled": False,             # use Microsoft Entra (O365) OAuth for SMTP
    "o365_tenant": "",                 # Entra tenant ID (GUID or domain)
    "o365_client_id": "",              # app (client) ID
    "o365_authority": "https://login.microsoftonline.com",
    "o365_scope": "https://outlook.office365.com/.default"
}


def load_settings(paths):
    s = dict(DEFAULT_SETTINGS)
    if os.path.exists(paths.settings_file):
        try:
            with open(paths.settings_file) as f:
                s.update(json.load(f))
        except (json.JSONDecodeError, OSError):
            pass
    return enforce_settings(s)


def save_settings(paths, settings):
    from .r8_hold import require_unheld
    require_unheld()
    settings = enforce_settings(dict(settings))
    tmp = paths.settings_file + ".tmp"
    with open(tmp, "w") as f:
        json.dump(settings, f, indent=2)
    os.replace(tmp, paths.settings_file)
