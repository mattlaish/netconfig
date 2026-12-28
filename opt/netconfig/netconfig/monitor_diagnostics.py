"""Bounded public diagnostic vocabulary; never format provider exceptions or secrets."""
REASONS = {
    "COLLECTION_UNKNOWN": "No conclusive observation. Review the check configuration and collector diagnostics.",
    "DEPENDENCY_MISSING": "Required collector dependency unavailable. Review the installed adapter dependencies.",
    "AUTH_FAILED": "Credential or permission unavailable. Review the approved credential and read permissions.",
    "BINDING_UNAVAILABLE": "Reviewed acquisition binding unavailable. Review the configured target and binding.",
    "TLS_VERIFY_FAILED": "TLS verification failed. Review the certificate trust and hostname.",
    "TLS_NAME_MISMATCH": "Certificate name does not match the verified endpoint.",
    "TLS_CERT_EXPIRED": "Certificate verification reported an expired certificate in the path.",
    "TLS_CERT_NOT_YET_VALID": "Certificate verification reported a certificate not yet valid in the path.",
    "TLS_TRUST_PATH_FAILED": "Certificate verification could not establish a trusted path. Review the server chain and the monitor's trusted CAs.",
    "TLS_CHAIN_INCOMPLETE": "The server sent only its own certificate and the issuer is not trusted here. Usually the server is missing its intermediate certificate; otherwise add the private CA to the monitor's trusted CAs.",
    "TLS_UNTRUSTED_ROOT": "The certificate chain does not lead to a CA this monitor trusts. Add the CA to the monitor's trusted CAs if it is a private CA.",
    "TLS_SELF_SIGNED": "The server certificate is self-signed and not trusted here.",
    "TLS_CERT_REVOKED": "The certificate authority reports this certificate as revoked (verified OCSP or CRL answer). Replace the certificate.",
    "NETWORK_TIMEOUT": "Collector timed out. Review connectivity and the execution deadline.",
    "CONNECTION_REFUSED": "The target refused the connection. Review service availability.",
    "NETWORK_ERROR": "Collector network error. Review connectivity and DNS.",
    "RESPONSE_INVALID": "Provider response is invalid or inconclusive. Review provider status and adapter compatibility.",
    "SAMPLE_STALE": "Provider measurement is stale. Review provider measurement cadence.",
    "IDENTITY_MISMATCH": "Provider identity does not match the reviewed resource. Review the approved binding.",
    "PROVIDER_THROTTLED": "Provider rejected the request due to throttling. Review provider quotas.",
    "SNAPSHOT_UNAVAILABLE": "Trusted local snapshot unavailable. Review the snapshot publisher and file access.",
    "PERSISTENCE_FAILED": "Collected result could not be fully saved. Review storage and service diagnostics.",
    "WORKER_FAILED": "Collector worker could not complete. Review local service diagnostics.",
    "DEFERRED_QUOTA": "Waiting for cloud provider request budget. No check executed.",
    "DEFERRED_VAULT": "Cloud Vault is locked or temporarily unavailable. No check executed; unlock the Vault.",
    "DEFERRED_AUTHORITY": "Queued credential authority changed. No check executed; submit a new authorized request.",
}

TLS_VERIFICATION_CODES = frozenset({"TLS_VERIFY_FAILED", "TLS_NAME_MISMATCH", "TLS_CERT_EXPIRED",
                                    "TLS_CERT_NOT_YET_VALID", "TLS_TRUST_PATH_FAILED", "TLS_CERT_REVOKED",
                                    "TLS_CHAIN_INCOMPLETE", "TLS_UNTRUSTED_ROOT", "TLS_SELF_SIGNED"})


def tls_verification_reason(exc):
    """Classify only a verified OpenSSL error, never exception text or a peer claim.

    Unknown verification codes retain the generic failure. This is a diagnostic
    of the existing handshake, not a separate chain or revocation check.
    """
    import ssl
    if not isinstance(exc, ssl.SSLCertVerificationError):
        raise TypeError("Expected certificate verification error")
    code = getattr(exc, "verify_code", None)
    if type(code) is not int:
        return "TLS_VERIFY_FAILED"
    return {2: "TLS_TRUST_PATH_FAILED", 9: "TLS_CERT_NOT_YET_VALID", 10: "TLS_CERT_EXPIRED",
            18: "TLS_TRUST_PATH_FAILED", 19: "TLS_TRUST_PATH_FAILED", 20: "TLS_TRUST_PATH_FAILED",
            21: "TLS_TRUST_PATH_FAILED", 23: "TLS_CERT_REVOKED", 62: "TLS_NAME_MISMATCH",
            64: "TLS_NAME_MISMATCH"}.get(code, "TLS_VERIFY_FAILED")


DEFERRED_CODES = frozenset({"DEFERRED_QUOTA", "DEFERRED_VAULT", "DEFERRED_AUTHORITY"})

class DiagnosticError(ValueError):
    def __init__(self, code):
        if code not in REASONS or code in DEFERRED_CODES:
            raise ValueError("Invalid diagnostic code")
        super().__init__(code)
        self.code = code


def fields(status, detail):
    if status not in {"unknown","open|filtered"}:
        code = detail if isinstance(detail,str) and ((status == "down" and detail == "CONNECTION_REFUSED") or (status == "invalid" and detail in TLS_VERIFICATION_CODES)) else ""
        return {"quality": "valid", "reason_code": code, "reason_summary": REASONS.get(code,""), "retry_at": None}
    code = detail if isinstance(detail,str) and detail in REASONS and detail not in DEFERRED_CODES else "COLLECTION_UNKNOWN"
    return {"quality": "unknown", "reason_code": code, "reason_summary": REASONS[code], "retry_at": None}


def accepted_unknown_detail(detail):
    return isinstance(detail,str) and (detail == "" or (detail in REASONS and detail not in DEFERRED_CODES))


def exception_code(exc):
    import ssl
    if isinstance(exc, DiagnosticError):
        return exc.code
    if isinstance(exc, ImportError):
        return "DEPENDENCY_MISSING"
    if isinstance(exc, ssl.SSLCertVerificationError):
        return "TLS_VERIFY_FAILED"
    if isinstance(exc, TimeoutError):
        return "NETWORK_TIMEOUT"
    if isinstance(exc, OSError):
        return "NETWORK_ERROR"
    return "RESPONSE_INVALID"


def http_reason(status):
    if status in (401,403):
        return "AUTH_FAILED"
    if status == 429:
        return "PROVIDER_THROTTLED"
    return "RESPONSE_INVALID"


def deferred_quota(job, retry_at, *, code="DEFERRED_QUOTA"):
    if code not in DEFERRED_CODES:
        raise ValueError("Invalid deferred diagnostic")
    return {"kind":job["kind"], "target":job["target"], "status":"not_executed", "value":None,
            "detail":code, "quality":"not_executed", "reason_code":code,
            "reason_summary":REASONS[code], "retry_at":retry_at}


def retry_after_seconds(header, now):
    """Bounded HTTP Retry-After parser; never retain raw provider header text.

    Unsupported/invalid/overlong values have no explicit hold. The existing
    base request spacing remains in force. Positive values up to 24h supported.
    """
    import math
    import re
    from email.utils import parsedate_to_datetime
    if not isinstance(header,str) or len(header)>64 or not math.isfinite(now):
        return None
    try:
        if re.fullmatch(r'[0-9]{1,5}',header):
            delay=int(header)
        else:
            stamp=parsedate_to_datetime(header)
            if stamp.tzinfo is None:
                return None
            delay=math.ceil(stamp.timestamp()-now)
        return max(1,delay) if 0<=delay<=86400 else None
    except (ValueError,TypeError,OverflowError,OSError):
        return None


def ping_reason(detail):
    """Classify only fixed collector messages; keep the Site wire shape intact."""
    return {
        "Ping is not installed. Install iputils on this collector.":"DEPENDENCY_MISSING",
        "Ping exceeded its execution limit, including name lookup.":"NETWORK_TIMEOUT",
        "Ping exceeded its execution deadline; result is unknown.":"NETWORK_TIMEOUT",
        "Check exceeded its execution deadline; result is unknown.":"NETWORK_TIMEOUT",
        "Ping could not start. Check the utility and service permissions.":"WORKER_FAILED",
        "Ping could not run. Check its installation, permissions and target name.":"WORKER_FAILED",
        "Ping output was not understood. Check the utility and its output language.":"RESPONSE_INVALID",
        "Ping packet counts are outside the supported probe budget.":"RESPONSE_INVALID",
        "Ping did not finish the requested probe count; no availability verdict.":"RESPONSE_INVALID",
        "Ping returned invalid measurements.":"RESPONSE_INVALID",
        "Ping reply count and timing summary are inconsistent.":"RESPONSE_INVALID",
    }.get(detail,"COLLECTION_UNKNOWN")


def snmp_reason(exc, *, preflight=False):
    """Classify central collection failures without exposing exception text."""
    from .snmp import SNMPNoResponse, SNMPAccessError, SNMPError
    if preflight or isinstance(exc,SNMPAccessError):
        return "AUTH_FAILED"
    if isinstance(exc,SNMPNoResponse):
        return "NETWORK_TIMEOUT"
    if isinstance(exc,SNMPError):
        # Only exact built-in credential errors, never arbitrary remote text.
        if str(exc) in {
            "SNMPv3 authentication password is missing. Enter it in the SNMP credentials.",
            "SNMPv3 privacy password is missing. Enter it in the SNMP credentials.",
            "SNMPv3 username is missing. Enter it in the SNMP credentials.",
            "SNMPv3 password is missing. Enter the authentication or privacy password in the SNMP credentials.",
            "SNMPv3 response authentication failed",
        }:
            return "AUTH_FAILED"
        return "RESPONSE_INVALID"
    return exception_code(exc)


def snmp_fact_reason(facts):
    """New central inconclusive facts use a closed code, legacy facts remain compatible."""
    code=facts.get("error") if facts and not facts.get("reachable") else None
    return code if code in REASONS and code not in DEFERRED_CODES else None


def snmp_public_error(facts):
    """Read-only presentation of legacy/current facts; never echo raw text.

    Do not derive a new reachability verdict from a historical message.
    """
    raw=(facts or {}).get("error")
    if not raw:
        return ""
    if isinstance(raw,str) and raw in REASONS and raw not in DEFERRED_CODES:
        return raw+": "+REASONS[raw]
    return "Legacy SNMP diagnostic is unclassified. Run a fresh authorized check for a safe reason code."


def public_sensor_diagnostic(row):
    """Copy device-facts and service Sensor rows for public reads.

    Preserve identity, status and measured values. Only known closed messages
    are presented. Original observations and signed evidence are untouched.
    """
    result=dict(row)
    source=result.get("source")
    service_result=source=="monitor_results"
    service_unknown=service_result and (result.get("status")=="UNKNOWN" or result.get("new_status")=="UNKNOWN")
    if not service_result and (source!="device_facts" or result.get("sensor_type") not in {"device.reachability","device.polling"}):
        return result
    fixed={"No current confirmed site SNMP observation","No reachability observation collected",
           "Device has not been polled","Latest persisted reachability observation",
           "Latest persisted poll completed without an error",
           "Legacy SNMP diagnostic is unclassified. Run a fresh authorized check for a safe reason code."}
    fixed.update(REASONS.values())
    fixed.update(code+": "+message for code,message in REASONS.items() if code not in DEFERRED_CODES)
    if "message" in result and (not isinstance(result["message"],str) or result["message"] not in fixed):
        # A stable exact reason suffix from the older generated service message
        # is useful; never retain the preceding target or arbitrary text.
        detail=result.get("message")
        code=detail.rsplit(": ",1)[-1] if service_result and isinstance(detail,str) else ""
        if code in REASONS and code not in DEFERRED_CODES:
            result["message"]=code+": "+REASONS[code]
        else:
            result["message"]=REASONS["COLLECTION_UNKNOWN"] if service_unknown else "Service monitoring observation. Review current Sensor measurements." if service_result else "Legacy SNMP diagnostic is unclassified. Run a fresh authorized check for a safe reason code."
    # This source's normal metadata is empty or a fixed transition reason.
    # Do not pass through arbitrary legacy metadata diagnostic strings.
    if "metadata_json" in result:
        import json
        try:
            raw=json.loads(result["metadata_json"])
        except (TypeError,ValueError,RecursionError):
            raw={}
        reasons={"evidence_recovered","evidence_lost","severity_increased","severity_recovered","status_change"}
        clean={}
        if isinstance(raw,dict) and raw.get("generator")=="SensorEngine":
            clean["generator"]="SensorEngine"
            if isinstance(raw.get("reason"),str) and raw["reason"] in reasons:
                clean["reason"]=raw["reason"]
        result["metadata_json"]=json.dumps(clean,sort_keys=True,separators=(",",":"))
    return result


def public_sensor_event(row):
    """Safe ordinary read/export of device-facts and service events.

    Keep their identities, timestamps and verdicts. Do not alter canonical
    event/evidence records or signed case exports. Other sources are unchanged.
    """
    import json
    result=dict(row)
    if result.get("source_type")!="sensor_transition":
        return result
    service_result=result.get("source")=="monitor_results"
    service_unknown=service_result and result.get("status")=="UNKNOWN"
    if not service_result and result.get("source")!="device_facts":
        return result
    raw=result.get("metadata")
    try:
        meta=json.loads(raw) if isinstance(raw,str) else raw
    except (ValueError,TypeError,RecursionError):
        meta={}
    if not isinstance(meta,dict):
        meta={}
    kind=meta.get("sensor_type")
    if service_result:
        from .service_channels import ALIASES
        if not isinstance(kind,str) or kind not in ALIASES:
            kind="service_check"
    elif not isinstance(kind,str) or kind not in {"device.reachability","device.polling"}:
        kind="device_facts"
    states={"OK","WARNING","CRITICAL","UNKNOWN","PAUSED","DOWN","UP"}
    prev=meta.get("previous_status"); current=meta.get("new_status")
    prev=prev if isinstance(prev,str) and prev in states else "UNKNOWN"
    current=current if isinstance(current,str) and current in states else "UNKNOWN"
    clean={"sensor_type":kind,"previous_status":prev,"new_status":current}
    transition_id=meta.get("transition_id")
    if type(transition_id) is int and transition_id>0:
        clean["transition_id"]=transition_id
    if kind not in {"device_facts","service_check"}:
        from .sensor import SensorEngine
        expected=SensorEngine.sensor_key(kind,str(result.get("device") or ""),str(result.get("resource") or ""))
        if meta.get("sensor_key")==expected:
            clean["sensor_key"]=expected
    for key in ("reason","transition_reason"):
        value=meta.get(key)
        if isinstance(value,str) and value in {"status_change","evidence_lost","evidence_recovered","severity_increased","severity_recovered"}:
            clean[key]=value
    result["message"]=REASONS["COLLECTION_UNKNOWN"] if service_unknown else f"{kind} {prev}→{current}. Review current Sensor for a safe diagnostic summary."
    result["metadata"]=json.dumps(clean,sort_keys=True,separators=(",",":")) if isinstance(raw,str) else clean
    return result


def vendor_public_error(value):
    """Fixed public summaries for a bounded list of known vendor root errors."""
    if not value:
        return ""
    if not isinstance(value,str) or len(value)>512:
        return "Legacy vendor diagnostic is unclassified. Run a fresh authorized check."
    codes=value.split("; ")
    if 1<=len(codes)<=5 and all(code in REASONS and code not in DEFERRED_CODES for code in codes):
        return "; ".join(code+": "+REASONS[code] for code in dict.fromkeys(codes))
    return "Legacy vendor diagnostic is unclassified. Run a fresh authorized check."


def public_alerts(manager, rows):
    """Read-only alert projection for collector diagnostics and missing provenance.

    Link to actual source events in bounded batches, not mutable alert text.
    Preserve operator notes and signed case/export evidence. Machine-generated
    alert messages with missing provenance use a generic summary, never an
    inferred source or verdict.
    """
    ids=sorted({v for row in rows for v in (row.get("event_id"),row.get("last_event_id")) if type(v) is int and v>0})
    legacy=set(); seen=set()
    for start in range(0,len(ids),128):
        batch=ids[start:start+128]
        marks=",".join("?" for _ in batch)
        for event in manager.db.conn.execute(
                f"SELECT id,source_type,source,status FROM operational_events WHERE id IN ({marks})",batch):
            seen.add(event["id"])
            if event["source_type"]=="sensor_transition" and (event["source"]=="device_facts" or
                    event["source"]=="monitor_results"):
                legacy.add(event["id"])
    out=[]
    for row in rows:
        item=dict(row)
        refs={v for v in (item.get("event_id"),item.get("last_event_id")) if type(v) is int and v>0}
        orphan=not refs or not refs<=seen
        if orphan or refs & legacy:
            item["message"]=("Historical alert source is unavailable. Review current evidence; no source is inferred."
                             if orphan else "Device monitoring condition. Review the current Sensor for a safe diagnostic summary.")
            if item.get("resolved_by")=="sensor-recovery":
                item["resolution_note"]="Monitoring recovery was recorded. Review available evidence for a safe diagnostic summary."
        out.append(item)
    return out
