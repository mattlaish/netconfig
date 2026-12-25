"""Channel adapters for existing service checks; legacy Sensor identities stay intact."""

import hashlib
import json
import math
import time
import uuid

from . import monitor

# Typed adapter checks that never fall back to a legacy scalar.
from .adapter_kinds import ADAPTER_KINDS  # noqa: E402

# Adapters verified end to end on native PostgreSQL storage. Cloud quota and
# queued manual intents are shared database rows; credentials come from the
# local Vault of the node that holds scheduler leadership, so a queued intent
# bound to another node's credential revision is cancelled, never replayed.
POSTGRES_ADAPTER_KINDS = ADAPTER_KINDS


def adapter_backend_allowed(manager, kind):
    """True unless kind is an adapter not yet verified on this storage backend."""
    if kind not in ADAPTER_KINDS:
        return True
    dialect = getattr(getattr(manager, "db", None), "dialect", "sqlite")
    return dialect == "sqlite" or (dialect == "postgres" and kind in POSTGRES_ADAPTER_KINDS)


PARENTS = {"port": "service.port_state", "http": "application.http_status", "tls": "application.tls_valid", "dns": "application.dns_answer", "ntp":"application.ntp_sync", "sql_health":"application.sql_health","vcenter":"virtualization.vcenter_resource","hyperv":"virtualization.hyperv_resource","azure_health":"cloud.azure_resource_health","cloud_read":"cloud.read_observation","mail":"application.mail_service","ldap":"application.ldap_service","script":"application.custom_program","k8s":"container.kubernetes_cluster","radius":"application.radius_service","http_content":"application.http_content"}
ALIASES = {
    "cloud.read_observation":"cloud.read_observation",
    "cloud.azure_resource_health":"cloud.azure_resource_health",
    "virtualization.hyperv_resource":"virtualization.hyperv_resource",
    "virtualization.vcenter_resource":"virtualization.vcenter_resource",
    "application.sql_health":"application.sql_health",
    "application.dns_answer": "application.dns_answer",
    "application.ntp_sync": "application.ntp_sync",
    "application.mail_service": "application.mail_service",
    "application.ldap_service": "application.ldap_service",
    "application.custom_program": "application.custom_program",
    "container.kubernetes_cluster": "container.kubernetes_cluster",
    "application.radius_service": "application.radius_service",
    "application.http_content": "application.http_content",
    "service.port_state": "service.port_state",
    "application.http_status": "application.http_status",
    "application.response_time": "application.http_status",
    "application.tls_valid": "application.tls_valid",
    "application.tls_expiry": "application.tls_valid",
}
LABELS = {
    "cloud.read_observation":"Cloud read-only observation (not physical availability)",
    "cloud.azure_resource_health":"Azure Resource Health (explicit VM)",
    "virtualization.hyperv_resource":"Hyper-V resource (trusted local snapshot)",
    "virtualization.vcenter_resource":"vCenter resource (explicit read-only profile)",
    "application.sql_health":"SQL Server fixed health view / configured database profile (operator DSN)",
    "application.dns_answer": "DNS expected answer (system resolver)",
    "application.ntp_sync": "NTP synchronization (Controller-relative)",
    "application.mail_service": "Mail service greeting (SMTP / IMAP / POP3, no login)",
    "application.ldap_service": "Directory root DSE (LDAP / LDAPS, anonymous, no bind)",
    "application.custom_program": "Custom program sensor (administrator-registered program)",
    "container.kubernetes_cluster": "Kubernetes cluster health (read-only counts)",
    "application.radius_service": "RADIUS Status-Server (RFC 5997, authenticated reply)",
    "application.http_content": "HTTP content / JSON assertions",
    "service.port_state": "TCP / UDP",
    "application.http_status": "HTTP",
    "application.tls_valid": "TLS certificate",
}
DEFINITIONS = {
    "cloud_read":[
        {"id":"availability","label":"Provider observation status (not device availability)","type":"lookup","unit":"","required":True,"lookup":{"up":"OK","down":"CRITICAL","unknown":"UNKNOWN"}},
        {"id":"cpu_percent","label":"Azure VM platform CPU average","type":"number","unit":"%"},
        {"id":"sample_age_seconds","label":"Observation sample age","type":"number","unit":"s"},
        {"id":"sample_timestamp","label":"Sample timestamp (Unix UTC seconds)","type":"number","unit":"s"},
    ],
    "azure_health":[
        {"id":"availability","label":"Azure provider resource health","type":"lookup","unit":"","required":True,"lookup":{"up":"OK","down":"CRITICAL","unknown":"UNKNOWN"}},
        {"id":"latency_ms","label":"Azure API check duration","type":"number","unit":"ms"},
        {"id":"resource_state","label":"Azure reported health state","type":"lookup","unit":"","lookup":{"Available":"OK","Unavailable":"CRITICAL","Degraded":"CRITICAL"}},
        {"id":"provider_age_seconds","label":"Provider report age at collection","type":"number","unit":"s"},
    ],
    "hyperv":[
        {"id":"availability","label":"Resource observation policy","type":"lookup","unit":"","required":True,"lookup":{"up":"OK","down":"CRITICAL","unknown":"UNKNOWN"}},
        {"id":"latency_ms","label":"Windows query duration","type":"number","unit":"ms"},
        {"id":"resource_state","label":"Resource state","type":"lookup","unit":"","lookup":{"Running":"OK","Off":"CRITICAL","Paused":"CRITICAL","Saved":"CRITICAL","Critical":"CRITICAL","Available":"OK","Up":"OK","Down":"CRITICAL"}},
        {"id":"cpu_percent","label":"VM reported CPU usage","type":"number","unit":"%"},
        {"id":"cpu_count","label":"Configured VM vCPU / host logical processors","type":"number","unit":""},
        {"id":"memory_mib","label":"VM assigned / host reported memory","type":"number","unit":"MiB"},
    ],
    "vcenter":[
        {"id":"availability","label":"Resource observation policy","type":"lookup","unit":"","required":True,"lookup":{"up":"OK","down":"CRITICAL","unknown":"UNKNOWN"}},
        {"id":"latency_ms","label":"vCenter check duration","type":"number","unit":"ms"},
        {"id":"resource_state","label":"Resource state","type":"lookup","unit":"","lookup":{"POWERED_ON":"OK","POWERED_OFF":"CRITICAL","SUSPENDED":"CRITICAL","CONNECTED_ON":"OK","CONNECTED_OFF":"CRITICAL","DISCONNECTED":"CRITICAL","NOT_RESPONDING":"CRITICAL","ACCESSIBLE":"OK","INACCESSIBLE":"CRITICAL"}},
        {"id":"cpu_count","label":"Configured vCPU count","type":"number","unit":""},
        {"id":"memory_mib","label":"Configured VM memory","type":"number","unit":"MiB"},
        {"id":"free_gib","label":"Datastore reported free space","type":"number","unit":"GiB"},
    ],
    "sql_health":[
        {"id":"availability","label":"SQL health policy","type":"lookup","unit":"","required":True,"lookup":{"up":"OK","down":"CRITICAL","unknown":"UNKNOWN"}},
        {"id":"latency_ms","label":"SQL check duration","type":"number","unit":"ms"},
        {"id":"is_abnormal","label":"Explicit abnormal flag","type":"boolean","unit":"","lookup":{"true":"CRITICAL","false":"OK"}},
    ],
    "radius": [
        {"id":"availability","label":"Authenticated Status-Server reply","type":"lookup","unit":"","required":True,
         "lookup":{"up":"OK","down":"CRITICAL","unknown":"UNKNOWN"}},
        {"id":"latency_ms","label":"Reply time","type":"number","unit":"ms"},
    ],
    "http_content": [
        {"id":"availability","label":"Content and JSON assertions","type":"lookup","unit":"","required":True,
         "lookup":{"up":"OK","down":"CRITICAL","unknown":"UNKNOWN"}},
        {"id":"latency_ms","label":"Response time","type":"number","unit":"ms"},
        {"id":"status_code","label":"HTTP status","type":"number","unit":"HTTP"},
        {"id":"value_1","label":"First extracted value","type":"number","unit":""},
        {"id":"value_2","label":"Second extracted value","type":"number","unit":""},
    ],
    "k8s": [
        {"id":"availability","label":"Cluster verdict","type":"lookup","unit":"","required":True,
         "lookup":{"up":"OK","down":"CRITICAL","unknown":"UNKNOWN"}},
        {"id":"problem_pods","label":"Pods not Running or Succeeded","type":"number","unit":""},
        {"id":"nodes_ready","label":"Nodes Ready","type":"number","unit":""},
        {"id":"nodes_total","label":"Nodes","type":"number","unit":""},
        {"id":"deployments_unavailable","label":"Deployments below desired replicas","type":"number","unit":""},
        {"id":"latency_ms","label":"API response time","type":"number","unit":"ms"},
    ],
    "script": [
        {"id":"availability","label":"Program verdict","type":"lookup","unit":"","required":True,
         "lookup":{"up":"OK","down":"CRITICAL","unknown":"UNKNOWN"}},
        {"id":"result","label":"Reported status","type":"lookup","unit":"",
         "lookup":{"ok":"OK","warning":"WARNING","critical":"CRITICAL","invalid_output":"UNKNOWN","unknown":"UNKNOWN"}},
        {"id":"value","label":"Reported value","type":"number","unit":""},
    ],
    "ldap": [
        {"id":"availability","label":"Directory answer","type":"lookup","unit":"","required":True,
         "lookup":{"up":"OK","down":"CRITICAL","unknown":"UNKNOWN"}},
        {"id":"latency_ms","label":"Root DSE response time","type":"number","unit":"ms"},
        {"id":"naming_contexts","label":"Naming contexts served","type":"number","unit":""},
        {"id":"starttls","label":"StartTLS offered","type":"boolean","unit":"","lookup":{"true":"OK","false":"OK"}},
        {"id":"tls_verified","label":"Certificate valid for host","type":"boolean","unit":"",
         "lookup":{"true":"OK","false":"WARNING"}},
    ],
    "mail": [
        {"id":"availability","label":"Mail service greeting","type":"lookup","unit":"","required":True,
         "lookup":{"up":"OK","down":"CRITICAL","unknown":"UNKNOWN"}},
        {"id":"latency_ms","label":"Greeting and capability time","type":"number","unit":"ms"},
        {"id":"starttls","label":"STARTTLS offered","type":"boolean","unit":"","lookup":{"true":"OK","false":"OK"}},
        {"id":"tls_verified","label":"Certificate valid for host","type":"boolean","unit":"",
         "lookup":{"true":"OK","false":"WARNING"}},
    ],
    "ntp": [
        {"id":"availability","label":"Synchronization policy","type":"lookup","unit":"","required":True,
         "lookup":{"up":"OK","down":"CRITICAL","unknown":"UNKNOWN"}},
        {"id":"offset_ms","label":"Signed clock offset","type":"number","unit":"ms"},
        {"id":"delay_ms","label":"Round trip delay","type":"number","unit":"ms"},
        {"id":"stratum","label":"Server stratum","type":"number","unit":""},
        {"id":"leap_indicator","label":"Server leap indicator","type":"number","unit":""},
        {"id":"synchronized","label":"Server synchronization claim","type":"boolean","unit":"",
         "lookup":{"true":"OK","false":"CRITICAL"}},
    ],
    "dns": [
        {"id":"availability", "label":"Expected answer", "type":"lookup", "unit":"",
         "required":True, "lookup":{"up":"OK","down":"CRITICAL","unknown":"UNKNOWN"}},
        {"id":"latency_ms", "label":"Resolver response time", "type":"number", "unit":"ms"},
    ],
    "port": [
        {
            "id": "state",
            "label": "Port state",
            "type": "lookup",
            "unit": "",
            "required": True,
            "lookup": {
                "open": "OK",
                "closed": "CRITICAL",
                "filtered": "CRITICAL",
                "error": "CRITICAL",
                "open|filtered": "UNKNOWN",
                "unknown": "UNKNOWN",
            },
        },
        {"id": "latency_ms", "label": "Response time", "type": "number", "unit": "ms"},
    ],
    "http": [
        {
            "id": "availability",
            "label": "HTTP availability",
            "type": "lookup",
            "unit": "",
            "required": True,
            "lookup": {"up": "OK", "down": "CRITICAL", "unexpected": "WARNING", "unknown": "UNKNOWN"},
        },
        {"id": "status_code", "label": "HTTP status", "type": "number", "unit": "HTTP"},
        {"id": "latency_ms", "label": "Response time", "type": "number", "unit": "ms"},
    ],
    "tls": [
        {
            "id": "valid",
            "label": "Certificate valid",
            "type": "boolean",
            "unit": "",
            "required": True,
            "lookup": {"true": "OK", "false": "CRITICAL"},
        },
        {"id": "expiry_days", "label": "Days to expiry", "type": "number", "unit": "days"},
    ],
}
DEFAULT_PRIMARY = {"port": "state", "http": "status_code", "tls": "valid", "dns": "availability","ntp":"availability","sql_health":"availability","vcenter":"availability","hyperv":"availability","azure_health":"availability","cloud_read":"availability","mail":"availability","ldap":"availability","script":"availability","k8s":"availability","radius":"availability","http_content":"availability"}


def _http_content_text(detail):
    from .http_content_adapter import failure_text
    return failure_text(detail)


def number(value):
    if isinstance(value, bool):
        return None
    try:
        value = float(value)
        return value if math.isfinite(value) and abs(value) <= 1e12 else None
    except (TypeError, ValueError, OverflowError):
        return None


def context(dev, kind, target):
    expected = monitor.saved_check_targets(dev).get(("http", target)) if kind in {"http", "tls"} else None
    if kind in ADAPTER_KINDS:
        expected = monitor.saved_check_targets(dev).get((kind, target))
    return hashlib.sha256(
        json.dumps([dev["host"], kind, target, expected], sort_keys=True).encode()
    ).hexdigest()


def observation_context(manager, dev, kind, target, *, epoch=None):
    if kind=="azure_health":
        from .azure_health_adapter import observation_context as azure_context
        return azure_context(manager,dev,target,epoch=epoch)
    return context(dev,kind,target)


def current(manager, device, sensor_type, resource, now=None):
    parent = ALIASES.get(sensor_type)
    if not parent:
        return None
    item = manager.channels.for_device(device, parent, resource)
    if not item:
        return None
    dev = manager.inv.get(device)
    kind = next(k for k, v in PARENTS.items() if v == parent)
    key = ("http" if kind == "tls" else kind, resource)
    if not dev or not dev["enabled"] or key not in monitor.saved_check_targets(dev):
        return {"state": "paused", "item": item, "observed_at": item["observed_at"]}
    from .site_collectors import assigned_devices

    remote = device in assigned_devices(manager)
    if kind in ADAPTER_KINDS and (remote or not adapter_backend_allowed(manager, kind)):
        return {"state":"unknown","item":item,"observed_at":item["observed_at"],
                "reason":"Azure adapter runs only on the central controller" if kind=="azure_health" else "Hyper-V adapter runs only on the central controller" if kind=="hyperv" else "vCenter adapter runs only on the central controller" if kind=="vcenter" else "Mail check runs only on the central controller" if kind=="mail" else "LDAP check runs only on the central controller" if kind=="ldap" else "Custom program sensor runs only on the central controller" if kind=="script" else "Kubernetes check runs only on the central controller" if kind=="k8s" else "RADIUS check runs only on the central controller" if kind=="radius" else "HTTP content check runs only on the central controller" if kind=="http_content" else "DNS/NTP/SQL adapter runs only on the central controller"}
    if kind == "cloud_read":
        from .cloud_read_adapter import context as cloud_context
        if item["context_key"]!=cloud_context(manager,dev,resource):
            return {"state":"unknown","item":item,"observed_at":item["observed_at"],"reason":"Cloud credential or acquisition binding changed"}
    if kind == "azure_health":
        from .azure_health_adapter import admitted
        if not admitted(dev["host"],monitor.saved_check_targets(dev)[key],manager=manager):
            return {"state":"unknown","item":item,"observed_at":item["observed_at"],"reason":"Azure operator binding or credential unavailable"}
    if kind == "hyperv":
        from .hyperv_adapter import admitted
        if not admitted(dev["host"],monitor.saved_check_targets(dev)[key]):
            return {"state":"unknown","item":item,"observed_at":item["observed_at"],"reason":"Hyper-V operator binding unavailable"}
    if kind == "vcenter":
        from .vcenter_adapter import admitted
        if not admitted(dev["host"],monitor.saved_check_targets(dev)[key]):
            return {"state":"unknown","item":item,"observed_at":item["observed_at"],"reason":"vCenter operator binding unavailable"}
    if kind == "sql_health":
        from .sql_health_adapter import admitted
        if not admitted(dev["host"],monitor.saved_check_targets(dev)[key]):
            return {"state":"unknown","item":item,"observed_at":item["observed_at"],"reason":"SQL operator binding unavailable"}
    if remote:
        from .optional_features import enabled

        if not enabled(manager, "site_collectors"):
            return {"state": "paused", "item": item, "observed_at": item["observed_at"]}
        owner = manager.db.conn.execute(
            "SELECT s.site,s.enabled,s.generation,s.instance FROM site_collectors s JOIN site_device_assignments a ON a.site=s.site WHERE a.device=?",
            (device,),
        ).fetchone()
        if not owner or not owner["enabled"]:
            return {"state": "paused", "item": item, "observed_at": item["observed_at"]}
    expected_source = (
        f"site:{owner['site']}:{owner['generation']}:{owner['instance']}"
        if remote
        else str(getattr(manager, "cluster_owner_id", "controller"))[:256]
    )
    now = time.time() if now is None else float(now)
    if remote:
        from .site_stop_checks import current_gate
        gate = current_gate(manager, device, item["observed_at"], now)
        if gate:
            return {"state":gate["state"],"item":item,"observed_at":item["observed_at"],"reason":gate["reason"]}
    else:
        from .stop_checks import presentation, sensor_job
        job=sensor_job(manager,dev,parent,resource)
        held=presentation(manager,device,item["observed_at"],now,key=job["key"] if job else None)
        if held:
            return {"state":held,"item":item,"observed_at":item["observed_at"],
                    "reason":"Stop-check hold" if held=="paused" else "Awaiting post-hold observation"}
    from .service_cadence import effective_target
    budget = monitor.status_max_age(effective_target(manager,device,kind,resource)["seconds"])
    if remote or kind=="hyperv":
        budget = min(120, budget)
    if kind=="cloud_read":
        age=number(item["values"].get("sample_age_seconds"))
        max_age=600 if resource.startswith(("azure/","azure-health/","azure-disk-read/","azure-disk-write/","aws-cpu/")) else 120
        budget=min(budget,max_age-age) if age is not None and 0<=age<=max_age else -1
    if kind=="azure_health":
        age=number(item["values"].get("provider_age_seconds"))
        budget=min(budget,600-age) if age is not None and 0<=age<=600 else -1
    fresh = (
        item["result_revision"] == item["revision"]
        and item.get("source_key") == expected_source
        and (kind=="cloud_read" or item["context_key"] == observation_context(manager,dev, kind, resource))
        and 0 <= now - item["observed_at"] <= budget
    )
    if not fresh:
        state = "unknown"
    elif kind == "port":
        state = monitor.check_availability("port", item["values"].get("state"))
    elif kind in ADAPTER_KINDS:
        value = item["values"].get("availability")
        state = value if value in {"up","down"} else "unknown"
    elif kind == "http":
        value = item["values"].get("availability")
        state = "up" if value == "up" else "down" if value in {"down", "unexpected"} else "unknown"
    else:
        value = item["values"].get("valid")
        state = "up" if value is True else "down" if value is False else "unknown"
    return {"state": state, "item": item, "observed_at": item["observed_at"]}


def project(manager, dev, result, legacy_specs, *, observed_at, source_key):
    # Public normalizer retains the original backend admission boundary.
    if not adapter_backend_allowed(manager, result["kind"]):
        return []
    return _project_storage(manager, dev, result, legacy_specs, observed_at=observed_at, source_key=source_key)


def _project_storage(manager, dev, result, legacy_specs, *, observed_at, source_key):
    kind = result["kind"]
    parent = PARENTS[kind]
    target = str(result["target"])
    old = manager.channels.for_device(dev["name"], parent, target)
    if kind in ADAPTER_KINDS:
        from .site_collectors import assigned_devices
        if (dev["name"] in assigned_devices(manager)
                or source_key != str(getattr(manager,"cluster_owner_id","controller"))):
            return []
        if getattr(manager.db, "dialect", "sqlite") != "sqlite":
            conn = manager.db.conn
            if (getattr(conn, "dialect", None) != "postgres" or not conn._transaction_depth
                    or not conn.strict_site_projection):
                raise RuntimeError("Advanced adapter projection requires the owning strict storage transaction")
    if kind == "dns":
        if result.get("status") not in {"match","mismatch","not_found","unknown"}:
            raise ValueError("Unsupported DNS observation.")
        raw = result.get("value")
        if (result["status"] in {"match","mismatch"} and
                (type(raw) not in (int,float) or number(raw) is None or raw < 0)) or (
                result["status"] in {"unknown","not_found"} and raw is not None):
            raise ValueError("Invalid DNS observation measurement.")
    configured = ("http" if kind == "tls" else kind, target) in monitor.saved_check_targets(dev)
    if not configured:
        # The low-level normalizer is also used for legacy evidence that was not
        # a configured check. Preserve that contract without inventing a live
        # Channel target. Removed, previously configured targets are not revived.
        if old or kind in ADAPTER_KINDS:
            return []
        for spec in legacy_specs:
            spec["observed_at"] = observed_at
        return legacy_specs
    if old and old["observed_at"] > observed_at:
        return []
    status = str(result.get("status") or "unknown")
    spec_by_metric = {s["metric"]: s for s in legacy_specs}
    unknown = status == "unknown"
    if kind == "cloud_read":
        from .cloud_read_adapter import validate, require_current_scope, context as cloud_context
        expected=monitor.saved_check_targets(dev)[(kind,target)]
        row=dict(result,observed_at=observed_at)
        values=validate(row,expected)
        require_current_scope(manager,dev,row)
        bases={"availability":spec_by_metric["cloud_read"]["status"]}
    elif kind == "azure_health":
        from .azure_health_adapter import validate, admitted, require_current_scope
        expected=monitor.saved_check_targets(dev)[(kind,target)]
        if status!="unknown" and not admitted(dev["host"],expected):
            raise ValueError("Azure operator binding unavailable.")
        values=validate(dict(result,observed_at=observed_at),expected)
        require_current_scope(manager,dev,dict(result,observed_at=observed_at))
        values["availability"]=monitor.check_availability(kind,status)
        bases={"availability":spec_by_metric["azure_health"]["status"]}
    elif kind == "hyperv":
        from .hyperv_adapter import validate, admitted, require_current_scope
        expected=monitor.saved_check_targets(dev)[(kind,target)]
        if status!="unknown" and not admitted(dev["host"],expected):
            raise ValueError("Hyper-V operator binding unavailable.")
        values=validate(result,expected,dev["host"])
        require_current_scope(manager,dev,result)
        values["availability"]=monitor.check_availability(kind,status)
        bases={"availability":spec_by_metric["hyperv"]["status"]}
    elif kind == "vcenter":
        from .vcenter_adapter import validate, admitted
        expected=monitor.saved_check_targets(dev)[(kind,target)]
        if status!="unknown" and not admitted(dev["host"],expected):
            raise ValueError("vCenter operator binding unavailable.")
        values=validate(result,expected)
        values["availability"]=monitor.check_availability(kind,status)
        bases={"availability":spec_by_metric["vcenter"]["status"]}
    elif kind == "sql_health":
        from .sql_health_adapter import validate, admitted
        expected=monitor.saved_check_targets(dev)[(kind,target)]
        if status!="unknown" and not admitted(dev["host"],expected):
            raise ValueError("SQL operator binding unavailable.")
        values=validate(result,expected)
        values["availability"]=monitor.check_availability(kind,status)
        bases={"availability":spec_by_metric["sql_health"]["status"]}
    elif kind == "radius":
        from .radius_adapter import validate
        values = validate(result,monitor.saved_check_targets(dev)[(kind,target)])
        values["availability"] = monitor.check_availability(kind,status)
        bases = {"availability":spec_by_metric["radius_service"]["status"]}
    elif kind == "http_content":
        from .http_content_adapter import validate
        values = validate(result,monitor.saved_check_targets(dev)[(kind,target)])
        values["availability"] = monitor.check_availability(kind,status)
        bases = {"availability":spec_by_metric["http_content"]["status"]}
    elif kind == "k8s":
        from .k8s_adapter import validate
        values = validate(result,monitor.saved_check_targets(dev)[(kind,target)])
        values["availability"] = monitor.check_availability(kind,status)
        bases = {"availability":spec_by_metric["k8s_cluster"]["status"]}
    elif kind == "script":
        from .script_adapter import validate
        values = validate(result,monitor.saved_check_targets(dev)[(kind,target)])
        values["availability"] = monitor.check_availability(kind,status)
        bases = {"availability":spec_by_metric["script_result"]["status"]}
    elif kind == "ldap":
        from .ldap_adapter import validate
        values = validate(result,monitor.saved_check_targets(dev)[(kind,target)])
        values["availability"] = monitor.check_availability(kind,status)
        bases = {"availability":spec_by_metric["ldap_service"]["status"]}
    elif kind == "mail":
        from .mail_adapter import validate
        values = validate(result,monitor.saved_check_targets(dev)[(kind,target)])
        values["availability"] = monitor.check_availability(kind,status)
        bases = {"availability":spec_by_metric["mail_service"]["status"]}
    elif kind == "ntp":
        from .ntp_adapter import validate
        values = validate(result,monitor.saved_check_targets(dev)[(kind,target)])
        values["availability"] = monitor.check_availability(kind,status)
        bases = {"availability":spec_by_metric["ntp_sync"]["status"]}
    elif kind == "dns":
        availability = monitor.check_availability("dns", status)
        values = {"availability":availability,"latency_ms":number(result.get("value"))}
        bases = {"availability":spec_by_metric["dns_answer"]["status"]}
    elif kind == "port":
        values = {"state": status, "latency_ms": number(result.get("value"))}
        bases = {"state": spec_by_metric["port_state"]["status"]}
    elif kind == "http":
        code = int(status) if status.isdigit() and 100 <= int(status) <= 599 else None
        expected = monitor.saved_check_targets(dev).get(("http", target))
        availability = (
            "unknown"
            if unknown
            else "down"
            if status == "down"
            else "up"
            if monitor.check_availability("http", status, expected) == "up"
            else "unexpected"
        )
        values = {
            "availability": availability,
            "status_code": code,
            "latency_ms": number(result.get("value")),
        }
        observed = spec_by_metric["http_status"]["status"]
        if availability == "up" and not spec_by_metric["http_status"]["threshold"]:
            observed = "OK"
        elif availability == "unexpected" and observed == "OK":
            observed = "WARNING"
        bases = {"availability": observed, "latency_ms": spec_by_metric["response_time"]["status"]}
    else:
        values = {
            "valid": True if status == "valid" else False if status == "invalid" else None,
            "expiry_days": number(result.get("value")),
        }
        bases = {
            "valid": spec_by_metric["tls_valid"]["status"],
            "expiry_days": spec_by_metric["tls_expiry"]["status"],
        }
    token = result.setdefault("sample_token", uuid.uuid4().hex)
    interval = int(manager.settings.get("monitor_poll_interval") or 60)
    if kind=="cloud_read":
        from .service_cadence import effective_target
        interval=max(60,effective_target(manager,dev["name"],kind,target)["seconds"])
    definitions=DEFINITIONS[kind]
    if kind=='cloud_read':
        if target.startswith('aws-cpu/'):
            definitions=[dict(d,label='AWS EC2 CPU utilization (five-minute average)') if d['id']=='cpu_percent' else d for d in definitions]
        for direction in ('read','write'):
            if target.startswith('azure-disk-'+direction+'/'):
                definitions=[dict(d,id='disk_'+direction+'_bytes',label='Azure VM disk '+direction+' bytes (one-minute total)',unit='B') if d['id']=='cpu_percent' else d for d in definitions]
    from .monitor_diagnostics import fields as diagnostic_fields
    recorded = manager.channels.record(
        sensor_type=parent,
        device=dev["name"],
        resource=target,
        definitions=definitions,
        values=values,
        primary=DEFAULT_PRIMARY[kind],
        quality="unknown" if unknown else "valid",
        base_states=bases,
        message=(diagnostic_fields(status,result.get("detail") or "")["reason_summary"]
                 if unknown and (kind in {"cloud_read","azure_health","hyperv","vcenter","sql_health","ntp","dns","mail","ldap","script","k8s","radius","http_content"} or str(result.get("detail")) in {"NETWORK_TIMEOUT","WORKER_FAILED"})
                 else _http_content_text(result.get("detail")) if kind == "http_content"
                 else monitor.safe_check_detail(result.get("detail") or "")),
        observed_at=observed_at,
        context_key=(cloud_context(manager,dev,target,epoch=json.loads(result["detail"])["epoch"] if not unknown else None) if kind=="cloud_read" else observation_context(manager,dev,kind,target,epoch=json.loads(result["detail"]).get("epoch") if kind=="azure_health" and not unknown else None)),
        source_key=source_key,
        observer=str(result.get("observer") or getattr(manager, "cluster_node_id", "controller")),
        max_gap_seconds=max(30, min(259200, interval * 3)),
        sample_token=token,
    )
    if not recorded["projection_allowed"]:
        return []
    states = recorded["channel_states"]
    limits = manager.channels.get(recorded["bundle_id"])["limits"]
    rank = {"OK": 0, "UNKNOWN": 1, "WARNING": 2, "CRITICAL": 3}

    def worst(keys):
        return max((states[k] for k in keys), key=rank.get)

    for spec in legacy_specs:
        if kind == "cloud_read":
            spec["status"] = worst(["availability"]+[key for key in ("cpu_percent","disk_read_bytes","disk_write_bytes","sample_age_seconds","sample_timestamp") if key in limits])
        elif kind == "azure_health":
            spec["status"] = worst(["availability"]+[key for key in ("latency_ms","provider_age_seconds") if key in limits])
        elif kind == "hyperv":
            spec["status"] = worst(["availability"]+[key for key in ("latency_ms","cpu_percent","cpu_count","memory_mib") if key in limits])
        elif kind == "vcenter":
            spec["status"] = worst(["availability"]+[key for key in ("latency_ms","cpu_count","memory_mib","free_gib") if key in limits])
        elif kind == "sql_health":
            spec["status"] = worst(["availability"]+(["latency_ms"] if "latency_ms" in limits else []))
        elif kind == "radius":
            spec["status"] = worst(["availability"] + (["latency_ms"] if "latency_ms" in limits else []))
        elif kind == "http_content":
            spec["status"] = worst(["availability"] + [k for k in ("latency_ms","status_code","value_1","value_2") if k in limits])
        elif kind == "k8s":
            # Problem pods alone are a warning, never an outage.
            extra = ["WARNING"] if status == "degraded" else []
            spec["status"] = max([states["availability"], *extra] + [states[k] for k in ("problem_pods","nodes_ready","deployments_unavailable","latency_ms") if k in limits], key=rank.get)
        elif kind == "script":
            spec["status"] = worst(["availability", "result"] + (["value"] if "value" in limits else []))
        elif kind in {"mail", "ldap"}:
            # Plain ports have no certificate: an empty channel must not make the check Unknown.
            spec["status"] = worst(["availability"] + (["tls_verified"] if values.get("tls_verified") is not None else [])
                                   + (["latency_ms"] if "latency_ms" in limits else []))
        elif kind == "ntp":
            spec["status"] = worst(["availability"] + [key for key in ("offset_ms","delay_ms","stratum","leap_indicator","synchronized") if key in limits])
        elif kind == "dns":
            spec["status"] = worst(["availability"] + (["latency_ms"] if "latency_ms" in limits else []))
        elif kind == "port":
            spec["status"] = worst(
                ["state"]
                + (
                    ["latency_ms"]
                    if "latency_ms" in limits or states["latency_ms"] in {"WARNING", "CRITICAL"}
                    else []
                )
            )
        elif spec["metric"] == "http_status":
            spec["status"] = worst(
                ["availability"]
                + (
                    ["status_code"]
                    if "status_code" in limits or states["status_code"] in {"WARNING", "CRITICAL"}
                    else []
                )
            )
        else:
            key = {"response_time": "latency_ms", "tls_valid": "valid", "tls_expiry": "expiry_days"}[
                spec["metric"]
            ]
            spec["status"] = states[key]
        spec["message"] = recorded["message"] + f" {spec['metric']}: {spec['status']}."
        spec["observed_at"] = recorded["observed_at"]
        spec["replayed"] = recorded["replayed"]
        spec["bundle_id"] = recorded["bundle_id"]
        spec["sample_token"] = str(token)
        if limits:
            spec["threshold"] = (spec["threshold"] + "; " if spec["threshold"] else "") + json.dumps(
                limits, sort_keys=True
            )
    return legacy_specs


def repair_alert_projection(manager, spec, previous):
    """Recover a fresh persisted fault whose alert projection was interrupted."""
    if (
        not previous
        or not spec.get("bundle_id")
        or spec["status"] not in {"OK", "WARNING", "CRITICAL"}
        or previous["status"] != spec["status"]
        or previous["updated_at"] > spec["observed_at"]
    ):
        return None
    state = current(manager, spec["device"], spec["sensor_type"], spec["resource"])
    if state is None and hasattr(manager, "snmp_channels"):
        state = manager.snmp_channels.current(spec["device"], spec["sensor_type"], spec["resource"])
    if state is None and hasattr(manager,"interface_channels"):
        state=manager.interface_channels.current(spec["device"],spec["sensor_type"],spec["resource"])
    if not state or state["state"] not in {"up", "down"}:
        return None
    key = manager.sensors.sensor_key(spec["sensor_type"], spec["device"], spec["resource"])
    alert = manager.db.latest_operational_alert_for_correlation("sensor:" + key)
    rank = {"OK": 0, "WARNING": 1, "CRITICAL": 2}
    if spec["status"] == "OK":
        if not alert or alert["state"] == "RESOLVED":
            return None
    elif alert:
        if alert["state"] == "RESOLVED":
            if alert.get("resolved_by") != "sensor-recovery":
                return None  # normal reconciliation owns manual resolution
        elif rank.get(alert.get("severity"), 2) >= rank[spec["status"]]:
            return None
    if alert is None:
        # Reuse existing evidence when event storage succeeded before projection.
        for event in manager.db.operational_events(
            limit=5000, device=spec["device"], include_suppressed=True, source_type="sensor_transition"
        ):
            meta = event.get("metadata") or {}
            if not isinstance(meta, dict):
                meta = json.loads(meta)
            if meta.get("sensor_key") == key:
                if event.get("status") == spec["status"]:
                    manager.alert_lifecycle.observe_event(event, now=spec["observed_at"])
                    return None
                break
    # This is explicitly a recovered observation, not an invented status change.
    snmp = str(spec.get("source") or "").startswith(("vendor-profile:", "snmp-host-mib","interface_channels"))
    semantics = manager.events._sensor_event_semantics(dict(spec, new_status=spec["status"]))
    return manager.events.record(
        source_type="sensor_transition",
        source=spec["source"] if snmp else "monitor_results",
        device=spec["device"],
        event_type=spec["sensor_type"] + "." + spec["status"].lower(),
        severity=spec["status"],
        message=spec["message"],
        status=spec["status"],
        resource=spec["resource"],
        entity_type=semantics["entity_type"]
        if snmp
        else "application"
        if spec["sensor_type"].startswith("application.")
        else "service",
        entity_id=semantics["entity_id"] if snmp else spec["resource"],
        domain=semantics["domain"]
        if snmp
        else "APPLICATION"
        if spec["sensor_type"].startswith("application.")
        else "SYSTEM",
        now=spec["observed_at"],
        evidence_ref="monitor-observation:"
        + spec["bundle_id"]
        + ":"
        + spec["sample_token"]
        + ":"
        + spec["sensor_type"],
        metadata={
            "sensor_key": key,
            "sensor_type": spec["sensor_type"],
            "new_status": spec["status"],
            "transition_reason": "interrupted_projection_recovered",
        },
    )
