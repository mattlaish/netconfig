"""One bounded network check in an expendable process; never opens the database."""
import json
import sys
from .adapter_kinds import ADAPTER_KINDS

# Adapter imports stay inside collection, after local deadline admission.

def collect(job, *, central_local=False):
    # Local-only metadata injected by Agent, never part of the assigned job or
    # HMAC. Hold the same retirement lock through actual network I/O.
    if "_r8_collector_site" in job:
        if job.get("kind") in ADAPTER_KINDS:
            raise ValueError("Central-only Azure adapter is not a Site assignment." if job.get("kind")=="azure_health" else "Central-only Hyper-V adapter is not a Site assignment." if job.get("kind")=="hyperv" else "Central-only vCenter adapter is not a Site assignment." if job.get("kind")=="vcenter" else "Central-only mail check is not a Site assignment." if job.get("kind")=="mail" else "Central-only LDAP check is not a Site assignment." if job.get("kind")=="ldap" else "Central-only custom program sensor is not a Site assignment." if job.get("kind")=="script" else "Central-only Kubernetes check is not a Site assignment." if job.get("kind")=="k8s" else "Central-only RADIUS check is not a Site assignment." if job.get("kind")=="radius" else "Central-only HTTP content check is not a Site assignment." if job.get("kind")=="http_content" else "Central-only DNS/NTP/SQL adapter is not a Site assignment.")
        from .r8_collector_retirement import admission
        site = job["_r8_collector_site"]
        from .r8_hold import require_unheld
        with admission(site):
            require_unheld()
            return _collect({k:v for k,v in job.items() if k != "_r8_collector_site"})
    # Revocation lookups reach the certificate's CA; central checks only.
    return _collect(job, central_local=central_local, revocation=True)


def _collect(job, *, central_local=False, revocation=False):
    if job["kind"] == "nxapi":
        from .site_nxapi import collect as collect_nxapi
        return collect_nxapi({k:v for k,v in job.items() if k!="hard_deadline"})
    if job["kind"] == "snmp":
        from .site_snmp import collect as collect_snmp
        return collect_snmp(job)
    if job["kind"] == "ping":
        from .icmp import check
        return [check(job["host"], count=job["packets"],timeout_limit=float(job.get("hard_deadline") or 20)-2,timeout_ms=job["timeout_ms"])]
    if job["kind"] == "cloud_read":
        from .cloud_read_adapter import collect
        return [collect(job)]
    if job["kind"] == "azure_health":
        from .azure_health_adapter import collect
        return [collect(job)]
    if job["kind"] == "hyperv":
        from .hyperv_adapter import collect
        return [collect(job)]
    if job["kind"] == "vcenter":
        from .vcenter_adapter import collect
        return [collect(job)]
    if job["kind"] == "sql_health":
        from .sql_health_adapter import collect
        return [collect(job)]
    if job["kind"] == "ntp":
        from .ntp_adapter import collect
        return [collect(job)]
    if job["kind"] == "mail":
        from .mail_adapter import collect
        return [collect(job)]
    if job["kind"] == "ldap":
        from .ldap_adapter import collect
        return [collect(job)]
    if job["kind"] == "script":
        from .script_adapter import collect
        return [collect(job)]
    if job["kind"] == "k8s":
        from .k8s_adapter import collect
        return [collect(job)]
    if job["kind"] == "http_content":
        from .http_content_adapter import collect
        return [collect(job)]
    if job["kind"] == "radius":
        from .radius_adapter import collect
        return [collect(job)]
    if job["kind"] == "dns":
        from .dns_adapter import collect
        return [collect(job)]
    if job["kind"] == "port":
        from . import portmon
        check = portmon.check_tcp if job["proto"] == "tcp" else portmon.check_udp
        result = check(job["host"], job["port"], timeout=float(job["timeout"]))
        detail = result.get("detail") or ""
        if result["state"] == "open|filtered" and not detail:
            detail = "No UDP reply; the port may be open or filtered."
        return [{"kind": "port", "target": job["target"], "status": result["state"],
                 "value": result.get("ms"), "detail": detail}]
    from . import appmon
    from .monitor import endpoint_detail
    result = appmon.check_http(job["target"], timeout=float(job["timeout"]),
                               expect=job.get("expected"), revocation=revocation)
    if central_local:
        from .monitor_diagnostics import REASONS, DEFERRED_CODES, TLS_VERIFICATION_CODES
        def reason(evidence):
            code = evidence.get("reason_code")
            return code if isinstance(code,str) and code in REASONS and code not in DEFERRED_CODES else "COLLECTION_UNKNOWN"
        code = result.get("status")
        if type(code) is int and 100 <= code <= 599:
            http = {"status":str(code), "value":result.get("ms"),
                    "detail":"" if result.get("ok") else f'HTTP {code}; expected {job.get("expected") or "200–399"}.'}
        else:
            why = reason(result)
            http = {"status":"down" if why=="CONNECTION_REFUSED" else "unknown",
                    "value":None, "detail":why}
        rows = [dict(http,kind="http",target=job["target"])]
        tls = result.get("tls")
        if tls:
            why = reason(tls)
            valid = tls.get("valid") is True
            verdict = "valid" if valid else "invalid" if why in TLS_VERIFICATION_CODES else "unknown"
            rows.append({"kind":"tls", "target":job["target"], "status":verdict,
                         "value":tls.get("expires_days") if valid else None,
                         "detail":_revocation_detail(tls) if valid else why})
        return rows
    rows = [{"kind": "http", "target": job["target"],
             "status": str(result["status"]) if result.get("status") is not None else "down",
             "value": result.get("ms"), "detail": endpoint_detail(result)}]
    tls = result.get("tls")
    if tls:
        rows.append({"kind": "tls", "target": job["target"],
                     "status": "valid" if tls.get("valid") else "invalid",
                     "value": tls.get("expires_days"), "detail": endpoint_detail(result, tls=True)})
    return rows


def _revocation_detail(tls):
    """Fixed-vocabulary revocation note for a valid certificate row."""
    from .tls_revocation import DETAILS
    rev = tls.get("revocation") or {}
    return DETAILS.get(rev.get("code"), "") if rev.get("status") in {"good","unknown","not_checked"} else ""


def _start_local_watchdog():
    """The inherited local claim lives until the isolated worker exits.
    Bound that worker's own session even if its launching Manager is killed.
    No Site/R8 change and no signal to an unrelated process group.
    """
    import os
    import math
    import signal
    import threading
    import time
    raw=os.environ.pop("NETCONFIG_LOCAL_WORKER_DEADLINE",None)
    if raw is None:
        return None
    seconds=float(raw)-time.monotonic()
    if (not sys.platform.startswith("linux") or not math.isfinite(seconds) or seconds>120
            or os.getpgrp()!=os.getpid() or os.getsid(0)!=os.getpid()):
        raise ValueError("Invalid local worker isolation or deadline")
    def expire():
        os.killpg(os.getpid(),signal.SIGKILL)
    if seconds<=0:
        expire()
        raise RuntimeError("Local worker deadline elapsed before startup")
    timer=threading.Timer(seconds,expire)
    timer.daemon=True
    timer.start()
    return timer


def main():
    timer=_start_local_watchdog()
    try:
        job = json.loads(sys.stdin.buffer.read(16385))
        rows = collect(job, central_local=True) if timer is not None else collect(job)
        for row in rows:
            row["detail"] = str(row.get("detail") or "")[:1500]
        body = json.dumps(rows, allow_nan=False).encode("utf-8")
        if len(body) > (512 * 1024 if job.get("kind") == "snmp" and job.get("chunked") else 16000):
            raise ValueError("Check result exceeds its size limit")
        sys.stdout.buffer.write(body)
        sys.stdout.buffer.flush()
    finally:
        if timer is not None:
            timer.cancel()


if __name__ == "__main__":
    main()
