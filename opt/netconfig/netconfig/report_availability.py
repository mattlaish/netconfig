"""SLA-09 scheduled group availability in operational report runs (CSV and printable HTML).

Built from ``availability_daily.group_report`` (current group membership,
UTC+8 calendar days, frozen daily estimates and retained detail). Unknown
time is never counted as up; a report covering days without evidence is
marked incomplete rather than silently shortened. The saved run keeps a
bounded copy (at most MAX_SENSORS rows) so later downloads match what was
sent.
"""
import csv
import html
import io
import time

MAX_SENSORS = 500


def _pct(value):
    return None if value is None else round(float(value), 4)


def availability_section(manager, group, days, *, now=None):
    from .availability_daily import group_report
    now = time.time() if now is None else now
    try:
        result = group_report(manager, group, days, now=now)
    except ValueError as exc:
        return {"group": group, "days": days, "error": str(exc)[:300]}
    sensors = []
    for s in result["sensors"][:MAX_SENSORS]:
        secs = s["seconds"]
        sensors.append({"device": s["device"], "sensor_type": s["sensor_type"], "resource": s["resource"],
                        "availability": _pct(s["availability"]), "coverage": _pct(s["coverage"]),
                        "down_seconds": round(secs.get("DOWN", 0.0), 1), "unknown_seconds": round(secs.get("UNKNOWN", 0.0), 1),
                        "target": (s.get("target") or {}).get("status") if isinstance(s.get("target"), dict) else None})
    incomplete = any(s["coverage"] is None or s["coverage"] < 100 for s in sensors) or len(result["sensors"]) > MAX_SENSORS
    return {"group": group, "days": days, "availability": _pct(result["availability"]),
            "coverage": _pct(result["coverage"]), "represented_devices": result["represented_devices"],
            "excluded_members": result["excluded_members"], "sensor_count": len(result["sensors"]),
            "sensors": sensors, "incomplete": incomplete,
            "truncated": len(result["sensors"]) > MAX_SENSORS}


def _shown(value):
    return "Unknown" if value is None else f"{value:.3f}%"


def email_text(run):
    a = (run.get("summary") or {}).get("availability")
    if not a:
        return ""
    if a.get("error"):
        return f'Availability ({a.get("group")}, {a.get("days")} days): not produced — {a["error"]}\n\n'
    worst = sorted(a["sensors"], key=lambda s: (s["availability"] is not None, s["availability"] or 0))[:10]
    lines = [f'Availability for group {a["group"]}, last {a["days"]} UTC+8 days: {_shown(a["availability"])} '
             f'(coverage {_shown(a["coverage"])}, {a["sensor_count"]} sensors, {a["represented_devices"]} devices).']
    if a.get("incomplete"):
        lines.append("Incomplete: some sensors have Unknown time (no evidence); it is not counted as up.")
    lines.append("Lowest availability:")
    lines += [f'  {s["device"]} {s["sensor_type"]} {s["resource"]}: {_shown(s["availability"])} '
              f'(coverage {_shown(s["coverage"])}, down {s["down_seconds"]:.0f} s)' for s in worst]
    return "\n".join(lines) + "\n\nFull data (CSV and printable report) is on the Alerts → Reports page.\n\n"


CSV_FIELDS = ("device", "sensor_type", "resource", "availability_percent", "coverage_percent",
              "down_seconds", "unknown_seconds", "target_status")


def _safe(value):
    text = "" if value is None else str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


def run_csv(run):
    a = (run.get("summary") or {}).get("availability") or {}
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(("# report_run", run["id"], "group", a.get("group", ""), "days", a.get("days", ""),
                     "availability_percent", a.get("availability"), "coverage_percent", a.get("coverage"),
                     "incomplete", a.get("incomplete", ""), "truncated", a.get("truncated", "")))
    writer.writerow(CSV_FIELDS)
    for s in a.get("sensors") or ():
        writer.writerow([_safe(v) for v in (s["device"], s["sensor_type"], s["resource"], s["availability"],
                                            s["coverage"], s["down_seconds"], s["unknown_seconds"], s["target"])])
    return buf.getvalue()


def run_html(run):
    """Self-contained printable page (print to PDF from the browser)."""
    e = html.escape
    a = (run.get("summary") or {}).get("availability") or {}
    when = time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(run.get("finished_ts") or 0))
    rows = "".join(
        f'<tr><td>{e(s["device"])}</td><td>{e(s["sensor_type"])}</td><td>{e(str(s["resource"]))}</td>'
        f'<td>{e(_shown(s["availability"]))}</td><td>{e(_shown(s["coverage"]))}</td>'
        f'<td>{s["down_seconds"]:.0f}</td><td>{s["unknown_seconds"]:.0f}</td></tr>' for s in a.get("sensors") or ())
    note = ('<p class="warn">Incomplete: some sensors have Unknown time (no evidence); it is not counted as up.</p>'
            if a.get("incomplete") else "")
    err = f'<p class="warn">Not produced: {e(a["error"])}</p>' if a.get("error") else ""
    return ('<!doctype html><html><head><meta charset="utf-8"><title>NetConfig availability report</title>'
            '<style>body{font:13px/1.4 sans-serif;margin:24px;color:#111}table{border-collapse:collapse;width:100%}'
            'th,td{border:1px solid #bbb;padding:4px 6px;text-align:left}th{background:#eee}.warn{color:#a00}'
            '@media print{a{display:none}}</style></head><body>'
            f'<h1>Availability report · group {e(str(a.get("group", "")))}</h1>'
            f'<p>Report run #{run["id"]} · {e(when)} · last {e(str(a.get("days", "")))} UTC+8 calendar days · '
            f'status {e(run.get("status", ""))}</p>{err}'
            f'<p>Availability <b>{e(_shown(a.get("availability")))}</b> · coverage <b>{e(_shown(a.get("coverage")))}</b> · '
            f'{a.get("sensor_count", 0)} sensors on {a.get("represented_devices", 0)} devices '
            f'({a.get("excluded_members", 0)} group members without a supported sensor).</p>{note}'
            '<table><tr><th>Device</th><th>Sensor</th><th>Resource</th><th>Availability</th><th>Coverage</th>'
            f'<th>Down (s)</th><th>Unknown (s)</th></tr>{rows}</table>'
            '<p>Unknown time has no evidence and is excluded from availability; current group membership is used. '
            'Use the browser\'s print dialog to save as PDF.</p></body></html>')
