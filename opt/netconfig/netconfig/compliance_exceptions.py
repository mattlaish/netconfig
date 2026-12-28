"""CFG-04: compliance exceptions (accepted risk) with reason, approver and expiry.

An approver records that a failing rule is accepted for one device, or for
every device, with a reason, an optional compensating control and ticket,
and an expiry of 1-365 days. Only a rule the latest audit reported (failing
or unknown for that device, when a device is named) can be excepted.

At each audit run, a failing or unknown result covered by an active
exception keeps its real status but is marked with the exception and is
not scored, so it no longer counts as a failure; the exception is copied
into the saved report, so history shows what was accepted at the time. A
covered rule that now passes is flagged as no longer needing the exception.
Expired or revoked exceptions stop applying at the next run.
"""
import json
import time

MAX_DAYS = 365


def _text(value, field, limit, required=True):
    value = str(value or "").strip()
    if (required and not value) or len(value) > limit or not value.isprintable():
        raise ValueError(f"{field} is required, printable and at most {limit} characters." if required
                         else f"{field} must be printable and at most {limit} characters.")
    return value


def latest_report(manager):
    row = manager.db.conn.execute("SELECT report FROM compliance_runs ORDER BY ts DESC, id DESC LIMIT 1").fetchone()
    if row is None:
        return None
    try:
        report = json.loads(row["report"])
    except (TypeError, ValueError):
        return None
    return report if isinstance(report, dict) and isinstance(report.get("devices"), list) else None


def _reported(report):
    """{(device, rule_id): status} from a saved report."""
    out = {}
    for dev in (report or {}).get("devices", []):
        if not isinstance(dev, dict):
            continue
        for row in dev.get("results") or []:
            if isinstance(row, dict) and row.get("id"):
                out[(str(dev.get("device") or ""), str(row["id"]))] = str(row.get("excepted_status") or row.get("status") or "")
    return out


def add(manager, actor, *, rule_id, device, reason, days, compensating="", ticket="", now=None):
    now = time.time() if now is None else float(now)
    rule_id = _text(rule_id, "Rule", 100)
    device = str(device or "").strip()
    reason = _text(reason, "Reason", 500)
    compensating = _text(compensating, "Compensating control", 300, required=False)
    ticket = _text(ticket, "Ticket", 100, required=False)
    try:
        days = int(str(days).strip())
    except (TypeError, ValueError):
        days = 0
    if not 1 <= days <= MAX_DAYS:
        raise ValueError(f"Valid for must be 1-{MAX_DAYS} days.")
    reported = _reported(latest_report(manager))
    if device:
        status = reported.get((device, rule_id))
        if status not in ("fail", "unknown"):
            raise ValueError(f"The latest audit did not report {rule_id} as failing or unknown on {device}.")
    elif not any(rid == rule_id for _, rid in reported):
        raise ValueError(f"The latest audit did not evaluate {rule_id}.")
    conn = manager.db.conn
    if conn.execute("SELECT 1 FROM compliance_exceptions WHERE rule_id=? AND device=? AND revoked_ts IS NULL AND expires_ts>?",
                    (rule_id, device, now)).fetchone():
        raise ValueError("An active exception already covers this rule and scope; revoke it first.")
    cur = conn.execute(
        "INSERT INTO compliance_exceptions (rule_id, device, reason, compensating, ticket, expires_ts, approved_by, "
        "approved_ts) VALUES (?,?,?,?,?,?,?,?)",
        (rule_id, device, reason, compensating, ticket, now + days * 86400, str(actor)[:128], now))
    exc_id = cur.lastrowid if getattr(cur, "lastrowid", None) else conn.execute(
        "SELECT MAX(id) AS id FROM compliance_exceptions").fetchone()["id"]
    conn.commit()
    manager.db.audit(actor, "compliance_exception_add", f"{rule_id}@{device or 'all devices'}", json.dumps(
        {"id": exc_id, "days": days, "reason": reason, "compensating": compensating, "ticket": ticket}))
    return exc_id


def revoke(manager, actor, exc_id, *, now=None):
    now = time.time() if now is None else float(now)
    conn = manager.db.conn
    row = conn.execute("SELECT * FROM compliance_exceptions WHERE id=? AND revoked_ts IS NULL", (int(exc_id),)).fetchone()
    if row is None:
        raise ValueError("That exception is not active.")
    conn.execute("UPDATE compliance_exceptions SET revoked_ts=?, revoked_by=? WHERE id=?", (now, str(actor)[:128], row["id"]))
    conn.commit()
    manager.db.audit(actor, "compliance_exception_revoke", f"{row['rule_id']}@{row['device'] or 'all devices'}",
                     json.dumps({"id": row["id"]}))
    return row["rule_id"]


def active(manager, *, now=None):
    now = time.time() if now is None else float(now)
    return [dict(r) for r in manager.db.conn.execute(
        "SELECT * FROM compliance_exceptions WHERE revoked_ts IS NULL AND expires_ts>? ORDER BY rule_id, device", (now,))]


def listing(manager, limit=200):
    return [dict(r) for r in manager.db.conn.execute(
        "SELECT * FROM compliance_exceptions ORDER BY approved_ts DESC, id DESC LIMIT ?", (int(limit),))]


def _recount(dev):
    scored = [r for r in dev.get("results") or [] if r.get("scored", True)]
    dev["passed"] = sum(r["status"] == "pass" for r in scored)
    dev["failed"] = sum(r["status"] == "fail" for r in scored)
    dev["unknown"] = sum(r["status"] == "unknown" for r in scored)
    dev["not_applicable"] = sum(r["status"] == "not_applicable" for r in scored)


def apply(manager, report, *, now=None):
    """Mark covered results in a freshly evaluated report and recount it."""
    from .compliance import saved_device_summary
    rules = active(manager, now=now)
    if not rules:
        report["exceptions_applied"] = 0
        return report
    by_key = {(e["rule_id"], e["device"]): e for e in rules}
    applied = 0
    for dev in report.get("devices", []):
        name = str(dev.get("device") or "")
        touched = False
        for row in dev.get("results") or []:
            exc = by_key.get((str(row.get("id") or ""), name)) or by_key.get((str(row.get("id") or ""), ""))
            if exc is None:
                continue
            info = {"id": exc["id"], "reason": exc["reason"], "compensating": exc["compensating"],
                    "ticket": exc["ticket"], "approved_by": exc["approved_by"], "expires_ts": exc["expires_ts"],
                    "scope": exc["device"] or "all devices"}
            if row.get("status") in ("fail", "unknown") and row.get("scored", True):
                row["exception"] = info
                row["excepted_status"] = row["status"]
                row["scored"] = False
                applied += 1
                touched = True
            elif row.get("status") == "pass":
                row["exception_unneeded"] = info
        if touched:
            _recount(dev)
    totals = report.setdefault("totals", {})
    devices = [d for d in report.get("devices", []) if not d.get("skipped")]
    for key, field in (("pass", "passed"), ("fail", "failed"), ("unknown", "unknown"), ("not_applicable", "not_applicable")):
        totals[key] = sum(int(d.get(field) or 0) for d in devices)
    totals["checks"] = totals["pass"] + totals["fail"] + totals["unknown"]
    if report.get("mode") == "saved-config":
        totals["compliant_devices"] = sum(saved_device_summary(d)["state"] == "ok" for d in report["devices"])
    else:
        totals["compliant_devices"] = sum(1 for d in devices if d["failed"] == 0 and d.get("unknown", 0) == 0)
    report["exceptions_applied"] = applied
    return report


def coverage(report):
    """{exception id: number of results it covered} in a saved report."""
    out = {}
    for dev in (report or {}).get("devices", []):
        for row in dev.get("results") or []:
            if isinstance(row, dict) and isinstance(row.get("exception"), dict):
                out[row["exception"]["id"]] = out.get(row["exception"]["id"], 0) + 1
    return out


def candidates(report):
    """Failing or unknown (device, rule id, title) in a saved report, for the add form."""
    out = []
    for dev in (report or {}).get("devices", []):
        for row in dev.get("results") or []:
            if isinstance(row, dict) and row.get("id") and row.get("status") in ("fail", "unknown") and not row.get("exception") \
                    and row.get("scored", True):
                out.append((str(dev.get("device") or ""), str(row["id"]), str(row.get("title") or "")))
    return sorted(set(out))[:500]
