"""SLA-09: scheduled group availability in report runs, with CSV, printable HTML and email text."""
import csv
import io
import time

import pytest

from netconfig.report_availability import email_text, run_csv, run_html
from test_parity04_daily_availability_recovery import check, setup
from test_web_ux import console  # noqa: F401


def group(m):
    t = time.time() - 20
    ident = check(m, t)["id"]
    check(m, t + 10)
    m.inv.upsert(name="empty", host="192.0.2.2", platform="generic")
    m.inv.add_group("Core")
    m.inv.set_group_members("Core", ["a", "empty"])
    return ident, t


def test_schedule_validates_group_and_days(console):  # noqa: F811
    m = setup(console.m)
    group(m)
    life = m.alert_lifecycle
    with pytest.raises(ValueError, match="existing group"):
        life.add_report_schedule("x", "admin", availability_group="nope", availability_days=7)
    with pytest.raises(ValueError, match="1..30"):
        life.add_report_schedule("x", "admin", availability_group="Core", availability_days=40)
    row = life.add_report_schedule("weekly", "admin", availability_group="Core", availability_days=7)
    assert (row["availability_group"], row["availability_days"]) == ("Core", 7)
    plain = life.add_report_schedule("plain", "admin")
    assert (plain["availability_group"], plain["availability_days"]) == ("", 0)


def test_run_includes_availability_and_exports(console):  # noqa: F811
    m = setup(console.m)
    ident, t = group(m)
    life = m.alert_lifecycle
    schedule = life.add_report_schedule("weekly", "admin", availability_group="Core", availability_days=1)
    run = life.run_report(schedule_id=schedule["id"], now=t + 15)
    a = run["summary"]["availability"]
    assert a["group"] == "Core" and a["sensor_count"] == 1 and a["excluded_members"] == 1
    assert a["sensors"][0]["device"] == "a" and run["status"] in ("COMPLETE", "PARTIAL")
    assert (run["status"] == "PARTIAL") == a["incomplete"]
    rows = list(csv.reader(io.StringIO(run_csv(run))))
    assert rows[0][:4] == ["# report_run", str(run["id"]), "group", "Core"] and rows[1][0] == "device"
    assert rows[2][0] == "a"
    page = run_html(run)
    assert "Availability report · group Core" in page and "print dialog" in page
    text = email_text(run)
    assert text.startswith("Availability for group Core, last 1 UTC+8 days") and "Lowest availability" in text


def test_errors_are_reported_not_hidden(console):  # noqa: F811
    m = setup(console.m)
    group(m)
    life = m.alert_lifecycle
    schedule = life.add_report_schedule("weekly", "admin", availability_group="Core", availability_days=1)
    m.settings["optional_availability_reports"] = False
    run = life.run_report(schedule_id=schedule["id"])
    assert run["status"] == "PARTIAL" and "off" in run["summary"]["availability"]["error"]
    assert "not produced" in email_text(run)


def test_plain_schedule_unchanged(console):  # noqa: F811
    m = setup(console.m)
    life = m.alert_lifecycle
    run = life.run_report(schedule_id=life.add_report_schedule("plain", "admin")["id"])
    assert run["status"] == "COMPLETE" and "availability" not in run["summary"] and email_text(run) == ""


def test_email_body_and_web(console, monkeypatch):  # noqa: F811
    m = setup(console.m)
    ident, t = group(m)
    m.settings["operational_notifications_enabled"] = True
    life = m.alert_lifecycle
    schedule = life.add_report_schedule("weekly", "admin", availability_group="Core", availability_days=1)
    run = life.run_report(schedule_id=schedule["id"], now=t + 15)
    delivery = m.db.conn.execute("SELECT * FROM notification_deliveries WHERE report_run_id=?", (run["id"],)).fetchone()
    subject, body = life._delivery_message(dict(delivery))
    assert subject == f"NetConfig operational report #{run['id']}" and body.startswith("Availability for group Core")
    token = console.session("operator")
    code, _, page = console.request("GET", "/alerts?view=reports", token=token)
    assert code == 200 and "Recent report runs" in page and f"/report-run?id={run['id']}&amp;format=csv" in page
    code, headers, body = console.request("GET", f"/report-run?id={run['id']}&format=csv", token=token)
    assert code == 200 and headers["Content-Type"].startswith("text/csv") and "Core" in body
    code, _, body = console.request("GET", f"/report-run?id={run['id']}&format=html", token=token)
    assert code == 200 and "Availability report" in body
    assert console.request("GET", "/report-run?id=999999", token=token)[0] == 404
    form = {"csrf": "ux-csrf", "name": "web", "interval_seconds": "86400", "lookback_hours": "24",
            "availability_group": "Core", "availability_days": "7"}
    assert console.request("POST", "/report-schedule-add", form, token=token)[0] in (200, 303)
    assert any(s["name"] == "web" and s["availability_days"] == 7 for s in life.report_schedules())
