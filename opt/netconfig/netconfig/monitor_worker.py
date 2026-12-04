"""One bounded network check in an expendable process; never opens the database."""
import json
import sys

from . import appmon, portmon
from .monitor import endpoint_detail


def collect(job):
    if job["kind"] == "port":
        check = portmon.check_tcp if job["proto"] == "tcp" else portmon.check_udp
        result = check(job["host"], job["port"], timeout=float(job["timeout"]))
        detail = result.get("detail") or ""
        if result["state"] == "open|filtered":
            detail = "No UDP reply; the port may be open or filtered."
        return [{"kind": "port", "target": job["target"], "status": result["state"],
                 "value": result.get("ms"), "detail": detail}]
    result = appmon.check_http(job["target"], timeout=float(job["timeout"]),
                               expect=job.get("expected"))
    rows = [{"kind": "http", "target": job["target"],
             "status": str(result["status"]) if result.get("status") is not None else "down",
             "value": result.get("ms"), "detail": endpoint_detail(result)}]
    tls = result.get("tls")
    if tls:
        rows.append({"kind": "tls", "target": job["target"],
                     "status": "valid" if tls.get("valid") else "invalid",
                     "value": tls.get("expires_days"), "detail": endpoint_detail(result, tls=True)})
    return rows


def main():
    job = json.loads(sys.stdin.buffer.read(16385))
    rows = collect(job)
    for row in rows:
        row["detail"] = str(row.get("detail") or "")[:1500]
    body = json.dumps(rows, allow_nan=False).encode("utf-8")
    if len(body) > 16000:
        raise ValueError("Check result exceeds its size limit")
    sys.stdout.buffer.write(body)


if __name__ == "__main__":
    main()
