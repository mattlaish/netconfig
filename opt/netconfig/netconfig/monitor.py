"""Background monitor engine: runs per-device checks, records history, and
evaluates alert rules, opening/resolving alerts and sending email on change.

Metrics an alert rule can target (kind -> what is compared):
  port_state    (port)  status  is/is_not  open|closed|filtered
  http_status   (http)  value   ==/!=/>/</>=/<=  <code>   (down => always breach)
  response_time (http)  value   >/<   <milliseconds>
  tls_expiry    (tls)   value   </<=/>  <days>
  tls_valid     (tls)   status  is   valid|invalid
"""
import re
import time
import uuid

from . import portmon, appmon, mailer
from .workspaces import enabled as workspace_enabled
from .adapter_kinds import ADAPTER_KINDS

_METRIC_KIND = {
    "port_state": "port",
    "http_status": "http",
    "response_time": "http",
    "tls_expiry": "tls",
    "tls_valid": "tls",
}

METRIC_LABELS = [
    ("port_state", "Port state (system)"),
    ("http_status", "HTTP status (application)"),
    ("response_time", "Response time ms (application)"),
    ("tls_expiry", "TLS days to expiry (application)"),
    ("tls_valid", "TLS certificate valid (application)"),
]

OPS_BY_METRIC = {
    "port_state": ["is", "is_not"],
    "http_status": ["==", "!=", ">", "<", ">=", "<="],
    "response_time": [">", "<", ">=", "<="],
    "tls_expiry": ["<", "<=", ">", ">="],
    "tls_valid": ["is"],
}


def _types(dev):
    raw = dev.get("device_type") or ""
    ts = {t for t in re.split(r"[,\s]+", raw) if t}
    return ts or {"network"}


def saved_check_targets(dev):
    """Use the same targets as the background and on-demand checks."""
    from .monitor_checks import saved_targets
    return saved_targets(dev, _types(dev))


def check_availability(kind, status, expected=None):
    if kind=="cloud_read":
        return "unknown"
    if kind in {"sql_health","vcenter","hyperv","azure_health"}:
        return "up" if status=="normal" else "down" if status=="abnormal" else "unknown"
    if kind == "mail":
        from .mail_adapter import availability
        return availability(status)
    if kind == "ldap":
        from .ldap_adapter import availability
        return availability(status)
    if kind == "script":
        from .script_adapter import availability
        return availability(status)
    if kind == "k8s":
        from .k8s_adapter import availability
        return availability(status)
    if kind == "radius":
        from .radius_adapter import availability
        return availability(status)
    if kind == "http_content":
        from .http_content_adapter import availability
        return availability(status)
    if kind == "ntp":
        return "up" if status == "within_limit" else "down" if status in {"offset_exceeded","unsynchronized"} else "unknown"
    if kind == "dns":
        return "up" if status == "match" else "down" if status in {"mismatch", "not_found"} else "unknown"
    if kind == "port":
        if status == "open":
            return "up"
        if status == "open|filtered":
            return "unknown"
        return "down" if status in {"closed", "filtered", "error"} else "unknown"
    if status == "down":
        return "down"
    if str(status).isdigit():
        code = int(status)
        ok = code == expected if expected is not None else 200 <= code < 400
        return "up" if ok else "down"
    return "unknown"


def status_max_age(interval):
    seconds = int(interval or 0)
    return max(3600, 3 * seconds) if seconds > 0 else 86400


def status_is_current(timestamp, interval, now=None):
    now = time.time() if now is None else now
    try:
        return 0 <= now - float(timestamp) <= status_max_age(interval)
    except (ValueError, TypeError):
        return False


def snmp_availability(facts, settings, now=None, *, manager=None, device=None):
    if manager is not None and device:
        from .site_snmp_controller import system_state
        state=system_state(manager,device)
        if state is not None:
            return "out of date" if state=="unknown" else state
    if not facts:
        return "not polled"
    if not status_is_current(facts.get("last_polled"), settings.get("snmp_poll_interval"), now):
        return "out of date"
    from .monitor_diagnostics import snmp_fact_reason
    if snmp_fact_reason(facts):
        return "unknown"
    return "up" if facts.get("reachable") else "unreachable"


def saved_availability(manager, dev, now, rows=None):
    targets = saved_check_targets(dev)
    if rows is None:
        rows = manager.db.latest_monitor_results(dev["name"], targets)
    from .monitor_inheritance import effective
    interval = effective(manager,dev["name"])["seconds"]
    counts = dict(up=0, down=0, unknown=0)
    for key, expected in targets.items():
        # Provider observations (including CPU sampling) are not device availability.
        if key[0]=="cloud_read":
            continue
        row = rows.get(key)
        from .service_channels import current,PARENTS
        service=current(manager,dev["name"],PARENTS[key[0]],key[1],now)
        if service:
            counts[service["state"] if service["state"] in counts else "unknown"]+=1
            continue
        if key[0] in ADAPTER_KINDS:
            # No legacy scalar fallback for a new, typed, context-bound check.
            counts["unknown"] += 1
            continue
        if row and status_is_current(row["ts"], interval, now):
            state = check_availability(key[0], row["status"], expected)
        else:
            state = "unknown"
        counts[state] += 1
    ping = getattr(manager,"ping",None)
    if ping and ping.active(dev["name"]):
        counts[ping.current(dev["name"],now)["state"]] += 1
    return counts


def safe_check_detail(text):
    """Keep a bounded diagnostic while removing URL credentials and secret values."""
    from urllib.parse import urlsplit
    from .scrub import scrub
    def url_host(match):
        try:
            parsed = urlsplit(match.group(0))
            return parsed.scheme + "://" + (parsed.hostname or "[host]")
        except ValueError:
            return "[URL]"
    text = re.sub(r"https?://[^\s<>\"']+", url_host, str(text or ""))
    text = re.sub(r"(?i)\bauthorization\s*:\s*(?:Bearer|Basic)\s+\S+",
                  "authorization=[redacted]", text)
    text = re.sub(r"""(?i)\b(password|community|token|secret|authorization|snmp_auth_pass|snmp_priv_pass|key_passphrase|enable_password)["']?\s*[:=]\s*(?:"[^"]*"|'[^']*'|[^\s,;]+)""",
                  r"\1=[redacted]", text)
    text, _ = scrub(text)
    return text[:1500]


def endpoint_detail(result, tls=False):
    evidence = result.get("tls") or {} if tls else result
    error = evidence.get("error") or evidence.get("handshake_error")
    if error:
        detail = safe_check_detail(error)
        low = detail.lower()
        if "revoked" in low:
            detail += " The certificate authority has revoked this certificate; replace it."
        elif "issuer" in low or "self-signed" in low:
            detail += " Check the server certificate chain and the monitor's trusted CA certificates."
        elif "expired" in low:
            detail += " Renew the server certificate."
        elif "hostname" in low or "not valid for" in low:
            detail += " Check the URL hostname and certificate names."
        elif "timed out" in low or "timeout" in low:
            detail += " Check reachability, firewall rules and server response time."
        return detail
    if tls:
        from .tls_revocation import DETAILS
        rev = evidence.get("revocation") or {}
        if evidence.get("valid") and rev.get("status") in {"good", "unknown", "not_checked"}:
            return DETAILS.get(rev.get("code"), "")
    if not tls and not result.get("ok"):
        return f'HTTP {result.get("status") or "unavailable"}; expected {result.get("expect") or "200–399"}.'
    return ""


def run_device_checks(manager, dev, *, include_events=False):
    from .site_collectors import assigned_devices
    if dev["name"] in assigned_devices(manager):
        raise ValueError("This device is checked by its site collector. Review the site's connection or release its assignment before checking from this server.")
    from .monitor_schedule import claim_check, release_check, require_work_claim
    from .stop_checks import active
    if active(manager, dev["name"],key="*"):
        raise ValueError("Central Ping/Service Stop-check hold is active.")
    if not claim_check(manager, dev["name"], "*"):
        raise ValueError("A check is already running for this device. Wait for its result before checking again.")
    try:
        require_work_claim(manager,dev["name"],"*")
        rows = _run_device_checks(manager, dev)
        from .monitor_diagnostics import DEFERRED_CODES
        executed = [r for r in rows if not (r.get("status")=="not_executed" and
                    r.get("kind") in {"cloud_read","azure_health"} and r.get("reason_code") in DEFERRED_CODES)]
        if getattr(manager.db,"dialect","sqlite")=="postgres":
            with manager.db.conn.transaction():
                require_work_claim(manager,dev["name"],"*")
                events = persist_results(manager, dev, executed)
                require_work_claim(manager,dev["name"],"*")
        else:
            events = persist_results(manager, dev, executed)
        from .monitor_diagnostics import fields
        for row in executed:
            row.update(fields(row["status"],row.get("detail") or ""))
            if "retry_after_seconds" in row:
                row["retry_at"]=row["observed_at"]+row["retry_after_seconds"]
        return (rows, events) if include_events else rows
    finally:
        release_check(manager, dev["name"], "*")


def _run_device_checks(manager, dev):
    """Acquire completed checks; persistence is owned by run_device_checks.
    Returns a list of result dicts: {kind, target, status, value}."""
    out = []
    types = _types(dev)
    host = dev["host"]
    if "system" in types and (dev.get("monitor_ports") or "").strip():
        # Existing admitted Port checks share the bounded child lifecycle.
        # No advanced PostgreSQL adapter admission is granted here.
        from .monitor_schedule import manual_service_checks
        out.extend(manual_service_checks(manager,dev,"port"))
    if "system" in types and dev.get("enabled") and getattr(manager.db,"dialect","sqlite") == "sqlite":
        from .dns_adapter import manual
        out.extend(manual(dev, manager=manager))
        from .ntp_adapter import manual as ntp_manual
        out.extend(ntp_manual(dev, manager=manager))
        from .sql_health_adapter import manual as sql_manual
        out.extend(sql_manual(dev, manager=manager))
        from .vcenter_adapter import manual as vc_manual
        out.extend(vc_manual(dev, manager=manager))
        from .hyperv_adapter import manual as hv_manual
        out.extend(hv_manual(dev, manager=manager))
        from .azure_health_adapter import manual as az_manual
        out.extend(az_manual(manager,dev))
        from .cloud_read_adapter import manual as cloud_manual
        out.extend(cloud_manual(manager,dev))
        from .mail_adapter import manual as mail_manual
        out.extend(mail_manual(dev, manager=manager))
        from .ldap_adapter import manual as ldap_manual
        out.extend(ldap_manual(dev, manager=manager))
        from .script_adapter import manual as script_manual
        out.extend(script_manual(dev, manager=manager))
        from .k8s_adapter import manual as k8s_manual
        out.extend(k8s_manual(dev, manager=manager))
        from .radius_adapter import manual as radius_manual
        out.extend(radius_manual(dev, manager=manager))
        from .http_content_adapter import manual as http_content_manual
        out.extend(http_content_manual(dev, manager=manager))
    if "application" in types:
        from .monitor_schedule import manual_service_checks
        out.extend(manual_service_checks(manager,dev,"http"))
    return out


def _num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def _breach(rule, result):
    """Does this result breach the rule? Returns (breached, evidence)."""
    metric = rule["metric"]
    op = rule["op"]
    thr = rule["threshold"]
    status = result["status"]
    val = result.get("value")
    if metric == "port_state":
        actual = status
        hit = (actual == thr) if op == "is" else (actual != thr)
        return hit, f"{result['target']} is {actual}"
    if metric == "tls_valid":
        hit = (status == "invalid") if thr == "invalid" else (status != "valid")
        return (status == "invalid"), f"cert {status}"
    if metric == "http_status":
        if status == "down":
            return True, "endpoint down"
        a = _num(status)
        t = _num(thr)
        if a is None or t is None:
            return False, ""
        hit = _cmp(a, op, t)
        return hit, f"HTTP {int(a)}"
    if metric in ("response_time", "tls_expiry"):
        a = _num(val)
        t = _num(thr)
        if a is None or t is None:
            return False, ""
        unit = "ms" if metric == "response_time" else "d"
        return _cmp(a, op, t), f"{result['target']} = {int(a)}{unit}"
    return False, ""


def _cmp(a, op, b):
    return {"==": a == b, "!=": a != b, ">": a > b, "<": a < b,
            ">=": a >= b, "<=": a <= b}.get(op, False)




def _sensor_status_for_metric(manager, dev, metric, result):
    """Map one legacy monitor observation into the canonical Sensor status.

    Existing alert rules remain threshold inputs during MC-4 migration, but
    the authoritative alert lifecycle is operational_events -> operational_alerts.
    """
    if str(result.get("status") or "").lower() == "unknown":
        return "UNKNOWN", []
    rules = [r for r in manager.db.rules(enabled_only=True)
             if r["metric"] == metric
             and (not r["device"] or r["device"] == dev["name"])
             and (not r["target"] or r["target"] == result["target"])]
    breached = []
    for rule in rules:
        hit, _ = _breach(rule, result)
        if hit:
            breached.append(rule)
    if breached:
        rank = {"low": 1, "medium": 2, "warning": 2, "high": 3,
                "major": 3, "critical": 3}
        highest = max(rank.get(str(r.get("severity") or "medium").lower(), 2)
                      for r in breached)
        return "CRITICAL" if highest >= 3 else "WARNING", breached

    status = str(result.get("status") or "").lower()
    value = result.get("value")
    if metric in {"sql_health","vcenter","hyperv","azure_health","cloud_read"}:
        return {"normal":"OK","abnormal":"CRITICAL"}.get(status,"UNKNOWN"), []
    if metric == "http_content":
        return {"match":"OK","mismatch":"CRITICAL","unreachable":"CRITICAL"}.get(status,"UNKNOWN"), []
    if metric == "radius_service":
        return {"ok":"OK","unexpected_reply":"CRITICAL","unreachable":"CRITICAL"}.get(status,"UNKNOWN"), []
    if metric == "k8s_cluster":
        return {"normal":"OK","degraded":"WARNING","abnormal":"CRITICAL","unreachable":"CRITICAL"}.get(status,"UNKNOWN"), []
    if metric == "script_result":
        return {"ok":"OK","warning":"WARNING","critical":"CRITICAL"}.get(status,"UNKNOWN"), []
    if metric == "ldap_service":
        return {"ok":"OK","tls_unverified":"WARNING","invalid_response":"CRITICAL",
                "unreachable":"CRITICAL"}.get(status,"UNKNOWN"), []
    if metric == "mail_service":
        return {"ok":"OK","tls_unverified":"WARNING","rejected":"CRITICAL","invalid_response":"CRITICAL",
                "unreachable":"CRITICAL"}.get(status,"UNKNOWN"), []
    if metric == "ntp_sync":
        return {"within_limit":"OK","offset_exceeded":"CRITICAL","unsynchronized":"CRITICAL"}.get(status,"UNKNOWN"), []
    if metric == "dns_answer":
        return {"match":"OK", "mismatch":"CRITICAL", "not_found":"CRITICAL"}.get(status, "UNKNOWN"), []
    if metric == "port_state":
        if status == "open|filtered":
            return "UNKNOWN", []
        return ("OK" if status == "open" else "CRITICAL"), []
    if metric == "http_status":
        if status == "down":
            return "CRITICAL", []
        code = _num(status)
        if code is None:
            return "UNKNOWN", []
        if code >= 500:
            return "CRITICAL", []
        if code >= 400:
            return "WARNING", []
        return "OK", []
    if metric == "tls_valid":
        if not status:
            return "UNKNOWN", []
        return ("OK" if status == "valid" else "CRITICAL"), []
    if metric in {"response_time", "tls_expiry"}:
        return ("OK" if _num(value) is not None else "UNKNOWN"), []
    return "UNKNOWN", []


def _monitor_sensor_specs(manager, dev, results):
    specs = []
    for result in results:
        kind = result.get("kind")
        target = str(result.get("target") or "")
        metrics = []
        if kind == "cloud_read":
            metrics = [("cloud_read","cloud.read_observation",result.get("status"),"")]
        elif kind == "azure_health":
            metrics = [("azure_health","cloud.azure_resource_health",result.get("status"),"")]
        elif kind == "hyperv":
            metrics = [("hyperv","virtualization.hyperv_resource",result.get("status"),"")]
        elif kind == "vcenter":
            metrics = [("vcenter","virtualization.vcenter_resource",result.get("status"),"")]
        elif kind == "sql_health":
            metrics = [("sql_health","application.sql_health",result.get("status"),"")]
        elif kind == "ntp":
            metrics = [("ntp_sync","application.ntp_sync",result.get("status"),"")]
        elif kind == "mail":
            metrics = [("mail_service","application.mail_service",result.get("status"),"")]
        elif kind == "ldap":
            metrics = [("ldap_service","application.ldap_service",result.get("status"),"")]
        elif kind == "script":
            metrics = [("script_result","application.custom_program",result.get("status"),"")]
        elif kind == "k8s":
            metrics = [("k8s_cluster","container.kubernetes_cluster",result.get("status"),"")]
        elif kind == "radius":
            metrics = [("radius_service","application.radius_service",result.get("status"),"")]
        elif kind == "http_content":
            metrics = [("http_content","application.http_content",result.get("status"),"")]
        elif kind == "dns":
            metrics = [("dns_answer", "application.dns_answer", result.get("status"), "")]
        elif kind == "port":
            metrics = [("port_state", "service.port_state", result.get("status"), "")]
        elif kind == "http":
            metrics = [
                ("http_status", "application.http_status", result.get("status"), "http"),
                ("response_time", "application.response_time", result.get("value"), "ms"),
            ]
        elif kind == "tls":
            metrics = [
                ("tls_valid", "application.tls_valid", result.get("status"), ""),
                ("tls_expiry", "application.tls_expiry", result.get("value"), "days"),
            ]
        for metric, sensor_type, value, unit in metrics:
            status, breached = _sensor_status_for_metric(manager, dev, metric, result)
            threshold = "; ".join(
                f'{r["metric"]} {r["op"]} {r["threshold"]}' for r in breached[:4])
            message = f'{metric} {status.lower()} for {target}'
            detail = result.get("detail")
            if kind == "http_content" and detail:
                from .http_content_adapter import failure_text
                detail = failure_text(detail) or ("" if status == "OK" else detail)
            if detail:
                message += ": " + detail
            specs.append({
                "metric": metric, "sensor_type": sensor_type, "device": dev["name"],
                "resource": target, "value": "" if value is None else value,
                "unit": unit, "status": status, "message": message,
                "threshold": threshold, "source": "monitor_results",
            })
    return specs


def persist_results(manager, dev, results):
    """Commit one completed central service acquisition and all projections.

    The retained raw identity is the transaction receipt. Legacy and Site
    ingestion retain their separate existing contracts; no device I/O here.
    """
    from .monitor_persistence import persist
    return persist(manager, dev, results)


def normalize_results(manager, dev, results, *, observed_at=None, source_key=None, target_only=False):
    from . import service_channels
    return _normalize_results(manager, dev, results, observed_at=observed_at, source_key=source_key,
                              target_only=target_only, projector=service_channels.project)


def _normalize_results(manager, dev, results, *, observed_at=None, source_key=None, target_only=False, projector):
    """Persist monitor observations as Sensors and bridge only state changes.

    The function performs no network I/O. First-seen WARNING/CRITICAL evidence is
    emitted once so an already-broken service is visible immediately; later
    observations rely on durable Sensor transitions.
    """
    before = manager.sensors.latest_transition_id()
    initial_events = []
    specs=[]
    stamp=time.time() if observed_at is None else float(observed_at)
    from . import service_channels
    # An adapter retry of the same completed result retains its acquisition
    # identity. A later real check returns a new result object/token.
    for result in results:
        if result.get("kind") in service_channels.PARENTS or result.get("kind") == "ping":
            result.setdefault("observed_at", stamp)
            result.setdefault("sample_token", uuid.uuid4().hex)
    from .storage_transactions import write_transaction
    # Group the Channel writes for this completed target batch. Keep legacy
    # scalar and alert projection on their existing recoverable path; no I/O
    # or fleet-wide refresh runs inside this transaction.
    with write_transaction(manager.db.conn):
        for result in results:
            if result.get("kind") in service_channels.PARENTS:
                legacy=_monitor_sensor_specs(manager,dev,[result])
                specs.extend(projector(manager,dev,result,legacy,
                    observed_at=float(result.get("observed_at",stamp)),
                    source_key=source_key or getattr(manager,"cluster_owner_id","controller")))
        for result in results:
            if result.get("kind")=="ping":
                from .icmp import DEFINITIONS,DEFAULT_LIMITS
                specs.append(manager.channels.record(
                    sensor_type="network.ping",device=dev["name"],resource="icmp",
                    definitions=DEFINITIONS,values=result["values"],primary="latency",
                    default_limits=DEFAULT_LIMITS,quality="unknown" if result["status"]=="unknown" else "valid",
                    message=result.get("detail") or "",
                    observed_at=float(result.get("observed_at",stamp)),
                    context_key=result.get("assignment_key") or result.get("context_key", ""),
                    observer=result.get("observer") or getattr(manager,"cluster_node_id","controller"),
                    source_key=source_key or result.get("source_key") or getattr(manager,"cluster_owner_id","controller"),
                    max_gap_seconds=max(30,min(259200,manager.ping.config(dev["name"])["interval_seconds"]*3)),
                    sample_token=result.get("sample_token", "")))
    for spec in specs:
        if not spec.get("projection_allowed", True):
            continue
        previous = manager.db.conn.execute(
            "SELECT * FROM sensors WHERE sensor_type=? AND device=? AND resource=?",
            (spec["sensor_type"], spec["device"], spec["resource"])).fetchone()
        repaired=service_channels.repair_alert_projection(manager,spec,previous)
        if repaired is not None:
            initial_events.append(repaired)
        if spec.get("replayed") and previous and previous["updated_at"]>=spec["observed_at"]:
            continue
        manager.sensors.upsert(
            spec["sensor_type"], device=spec["device"], resource=spec["resource"],
            value=spec["value"], unit=spec["unit"], status=spec["status"],
            message=spec["message"], threshold=spec["threshold"], source=spec["source"],
            observed_at=spec.get("observed_at"))
        if previous is None and spec["status"] in {"WARNING", "CRITICAL"}:
            sensor_key = manager.sensors.sensor_key(
                spec["sensor_type"], spec["device"], spec["resource"])
            event = manager.events.record(
                source_type="sensor_transition", source="monitor_results",
                device=spec["device"], event_type=f'{spec["sensor_type"]}.{spec["status"].lower()}',
                severity=spec["status"], message=spec["message"],
                metadata={"sensor_key": sensor_key, "sensor_type": spec["sensor_type"],
                          "previous_status": "UNKNOWN", "new_status": spec["status"],
                          "transition_reason": "initial_bad_state"},
                domain="APPLICATION" if spec["sensor_type"].startswith("application.") else "SYSTEM",
                entity_type="application" if spec["sensor_type"].startswith("application.") else "service",
                entity_id=spec["resource"], resource=spec["resource"], status=spec["status"],
                now=spec.get("observed_at"))
            initial_events.append(event)
    bridged = list(initial_events)
    for transition in manager.sensors.transitions_after_id(before, device=dev["name"]):
        event = manager.events.record_sensor_transition(transition)
        if event is not None:
            bridged.append(event)
    if target_only:
        identities = {(s["sensor_type"], s["resource"]) for s in specs if s.get("projection_allowed", True)}
        manager.alert_lifecycle.reconcile_sensor_conditions(device=dev["name"], identities=identities)
    else:
        manager.alert_lifecycle.reconcile_sensor_conditions(device=dev["name"])
    return bridged

def evaluate_alerts(manager, dev, results):
    """Apply enabled rules to this device's fresh results; open/resolve alerts.
    Returns a list of newly-opened alert dicts (for notification)."""
    if not workspace_enabled(getattr(manager, "settings", {}), "alerts"):
        return []
    db = manager.db
    rules = [r for r in db.rules(enabled_only=True)
             if not r["device"] or r["device"] == dev["name"]]
    newly = []
    for rule in rules:
        kind = _METRIC_KIND.get(rule["metric"])
        matches = [r for r in results if r["kind"] == kind
                   and (not rule["target"] or rule["target"] == r["target"])]
        for res in matches:
            breached, evidence = _breach(rule, res)
            existing = db.firing_alert(rule["id"], dev["name"], res["target"])
            if breached and not existing:
                msg = (f'{rule["name"]}: {dev["name"]} {res["target"]} \u2014 {evidence} '
                       f'({rule["metric"]} {rule["op"]} {rule["threshold"]})')
                aid = db.open_alert(rule["id"], rule["name"], dev["name"], res["target"],
                                    rule["metric"], rule["severity"], msg)
                newly.append({"id": aid, "device": dev["name"], "target": res["target"],
                              "severity": rule["severity"], "message": msg})
                db.audit("monitor", "alert_firing", dev["name"], msg)
            elif breached and existing:
                db.touch_alert(existing["id"])
            elif not breached and existing:
                db.resolve_alert(existing["id"])
                db.audit("monitor", "alert_resolved", dev["name"],
                         f'{rule["name"]}: {res["target"]}')
    return newly


def notify(manager, newly):
    """Email newly-opened alerts if SMTP is enabled."""
    if not newly or not workspace_enabled(manager.settings, "alerts") or not manager.settings.get("smtp_enabled"):
        return
    password = None
    try:
        if manager.vault_ready():
            password = manager.vault.get_secret(mailer.SMTP_SECRET).get("password")
    except Exception:
        password = None
    lines = [f'[{a["severity"].upper()}] {a["message"]}' for a in newly]
    subject = f"NetConfig: {len(newly)} alert(s) firing"
    mailer.send_mail(manager.settings, subject, "\n".join(lines), password=password)


def poll_once(manager):
    """One pass over enabled devices using the MC-4 canonical alert plane.

    Legacy ``alerts`` rows remain readable as historical compatibility data, but
    new monitor observations now flow through Sensor -> Event -> Operational Alert.
    Existing ``alert_rules`` remain threshold inputs.
    """
    checks = 0
    events = []
    for dev in manager.inv.all(only_enabled=True):
        try:
            results, observed_events = run_device_checks(manager, dev, include_events=True)
        except Exception:
            continue
        checks += sum(r.get("status")!="not_executed" and r.get("sample_disposition") not in {"unchanged","replayed"} for r in results)
        events.extend(observed_events)
    return checks, events


def poller(manager, interval, stop):
    """Run target deadlines without making slow checks block the fleet."""
    from .monitor_schedule import poller as scheduled_poller
    return scheduled_poller(manager, interval, stop)
