"""NTF-10 compact notification content: reason, value, time and a link back to NetConfig.

Links need the address operators use to reach the console
(``web_public_url`` in Settings → General; otherwise the existing
``NETCONFIG_NOTIFICATION_EMAIL_ACTION_BASE``). Without one, no link is
written rather than guessing from the bind address.
"""
import os
import time
from urllib.parse import quote, urlsplit


def validate_public_url(value):
    """'' or a canonical scheme://host[:port] with no path, query, fragment or credentials."""
    value = str(value or "").strip()
    if not value:
        return ""
    p = urlsplit(value)
    if (p.scheme not in ("https", "http") or not p.hostname or p.username or p.password
            or p.path not in ("", "/") or p.query or p.fragment or any(c.isspace() for c in value)):
        raise ValueError("Public web address must look like https://netconfig.example.com (no path).")
    try:
        port = p.port
    except ValueError:
        raise ValueError("Public web address has an invalid port.") from None
    host = p.hostname if ":" not in p.hostname else f"[{p.hostname}]"
    return f"{p.scheme}://{host}" + (f":{port}" if port else "")


def public_base(manager):
    try:
        return validate_public_url(manager.settings.get("web_public_url")) or validate_public_url(
            os.environ.get("NETCONFIG_NOTIFICATION_EMAIL_ACTION_BASE", ""))
    except ValueError:
        return ""


def _utc(ts):
    return time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime(ts)) if ts else "—"


def alert_body(manager, alert, primary):
    lines = [alert["message"] or alert["event_type"]]
    if primary is not None:
        value = primary["value"]
        shown = "Unknown" if value is None else str(value)
        lines.append(f'Current primary at delivery: {primary["label"]}: {shown} {primary["unit"]} ({primary["status"]})')
    lines.append(f'Device: {alert["device"] or "—"} · Severity: {alert["severity"]} · State: {alert["state"]}')
    lines.append(f'Since: {_utc(alert.get("first_ts"))} · Last: {_utc(alert.get("last_ts"))} · Events: {alert.get("event_count", 1)}')
    base = public_base(manager)
    if base:
        lines.append(f"Open alerts: {base}/alerts?view=active")
        if alert["device"]:
            lines.append(f'Device page: {base}/device?name={quote(alert["device"], safe="")}')
    lines.append(f'Alert #{alert["id"]} · Event: {alert["event_type"]}')
    return "\n".join(lines) + "\n"


def alert_subject(kind, alert):
    reason = " ".join(str(alert["message"] or "").split())
    if len(reason) > 80:
        reason = reason[:79] + "…"
    head = f'NetConfig {kind.replace("_", " ").title()}: {alert["device"] or alert["event_type"]}'
    return head + (f" — {reason}" if reason else "")
