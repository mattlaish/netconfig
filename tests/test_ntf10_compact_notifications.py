"""NTF-10: compact alert emails with reason, value, time and a link back to NetConfig."""
import pytest

from netconfig.notification_links import validate_public_url, public_base, alert_subject
from test_web_ux import console  # noqa: F401


@pytest.mark.parametrize("raw, expected", [
    ("", ""), ("https://nc.example.com", "https://nc.example.com"), ("https://nc.example.com/", "https://nc.example.com"),
    ("http://10.0.0.5:8080", "http://10.0.0.5:8080"), ("https://[2001:db8::1]:8443", "https://[2001:db8::1]:8443"),
])
def test_public_url_accepted(raw, expected):
    assert validate_public_url(raw) == expected


@pytest.mark.parametrize("raw", ["ftp://x", "https://", "https://nc/alerts", "https://u:p@nc", "https://nc?x=1",
                                 "https://nc#f", "nc.example.com", "https://nc :8", "https://nc:99999"])
def test_public_url_rejected(raw):
    with pytest.raises(ValueError):
        validate_public_url(raw)


def open_alert(m):
    m.inv.upsert(name="sw1", host="192.0.2.1", platform="generic")
    m.events.record(source_type="syslog", device="sw1", event_type="LINK_DOWN", severity="MAJOR",
                    message="Gi1/0/1 went down", now=1_800_000_000)
    return m.alert_lifecycle.list()[0]


def test_email_leads_with_reason_time_and_links(console, monkeypatch):  # noqa: F811
    m = console.m
    monkeypatch.delenv("NETCONFIG_NOTIFICATION_EMAIL_ACTION_BASE", raising=False)
    alert = open_alert(m)
    subject, body = m.alert_lifecycle._delivery_message({"kind": "ALERT_OPEN", "alert_id": alert["id"]})
    assert subject == "NetConfig Alert Open: sw1 — Gi1/0/1 went down"
    lines = body.splitlines()
    assert lines[0] == "Gi1/0/1 went down"
    assert "Device: sw1 · Severity: MAJOR · State: OPEN" in body and "Since: 2027-01-15 08:00:00 UTC" in body
    assert "http" not in body                                   # no address configured: no guessed link
    m.settings["web_public_url"] = "https://nc.example.com"
    _, body = m.alert_lifecycle._delivery_message({"kind": "ALERT_OPEN", "alert_id": alert["id"]})
    assert "Open alerts: https://nc.example.com/alerts?view=active" in body
    assert "Device page: https://nc.example.com/device?name=sw1" in body
    assert body.splitlines()[-1] == f"Alert #{alert['id']} · Event: LINK_DOWN"


def test_fallback_base_and_bad_setting(console, monkeypatch):  # noqa: F811
    m = console.m
    monkeypatch.setenv("NETCONFIG_NOTIFICATION_EMAIL_ACTION_BASE", "https://actions.example.com")
    assert public_base(m) == "https://actions.example.com"
    m.settings["web_public_url"] = "not a url"
    assert public_base(m) == ""


def test_long_reason_is_trimmed_in_subject():
    alert = {"message": "x" * 200, "device": "d", "event_type": "E"}
    assert len(alert_subject("ALERT_OPEN", alert)) < 120 and alert_subject("ALERT_OPEN", alert).endswith("…")


def test_settings_save(console):  # noqa: F811
    token = console.session("admin")
    form = {"csrf": "ux-csrf", "section": "general", "web_bind": "127.0.0.1", "web_port": "8080",
            "web_public_url": "https://nc.example.com/"}
    status, _h, _b = console.request("POST", "/settings-save", form, token=token)
    assert status in (200, 303) and console.m.settings["web_public_url"] == "https://nc.example.com"
    status, _h, body = console.request("POST", "/settings-save", dict(form, web_public_url="nc/x"), token=token)
    assert status == 400 and "Public web address" in body
    assert console.m.settings["web_public_url"] == "https://nc.example.com"
