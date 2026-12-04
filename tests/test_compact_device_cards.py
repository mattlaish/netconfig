"""Compact device summaries, hidden details and unchanged permission boundaries."""
from html.parser import HTMLParser

from test_web_ux import console as _console_fixture, _device, _open_alert

console = _console_fixture


class CardParts(HTMLParser):
    def __init__(self):
        super().__init__()
        self.depth = 0
        self.cards = []
        self.current = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "article" and "device-card" in attrs.get("class", "").split():
            self.current = {"summary": "", "details": "", "attrs": attrs, "templates": 0, "selectable": False}
            self.cards.append(self.current)
        if tag == "input" and self.current is not None and "data-select-device" in attrs:
            self.current["selectable"] = True
        if tag == "template" and self.current is not None:
            self.depth += 1
            self.current["templates"] += 1

    def handle_endtag(self, tag):
        if tag == "template":
            self.depth -= 1
        if tag == "article":
            self.current = None

    def handle_data(self, text):
        if self.current is not None:
            self.current["details" if self.depth else "summary"] += text


def parts(body):
    parser = CardParts()
    parser.feed(body)
    return parser.cards


def test_devices_summary_stays_small_and_details_keep_existing_actions(console):
    m = console.m
    name = "A very long router name for a remote office with multiple words"
    _device(m, name, "192.0.2.10", device_type="network",
            platform="cisco_ios", secret_ref="saved-ssh-reference", snmp_version="v2c")
    _open_alert(m, name)
    status, _, body = console.request("GET", "/", token=console.session())
    assert status == 200
    card = parts(body)[0]
    assert card["templates"] == 1
    assert name in card["summary"] and "192.0.2.10" in card["summary"]
    assert "Last collected" not in card["summary"] and "Config" not in card["summary"]
    assert "Collect" not in card["summary"] and "Credentials" not in card["summary"]
    assert "Last collected" in card["details"] and "cisco_ios" in card["details"]
    assert "Collect" in card["details"] and "Credentials" in card["details"]
    assert "data-device-details-trigger" in body and 'aria-haspopup="dialog"' in body
    assert "data-select-device" in body and "1 open" in card["summary"]
    assert "saved-ssh-reference" not in body


def test_application_details_preserve_application_only_isolation(console):
    _device(console.m, "booking", "https://example.test/app", device_type="application",
            platform="arista_eos", secret_ref="stale", snmp_version="v2c")
    status, _, body = console.request("GET", "/", token=console.session())
    assert status == 200
    card = parts(body)[0]
    assert "https://example.test/app" in card["summary"]
    assert "Config" not in card["details"] and "Last collected" not in card["details"]
    assert "arista_eos" not in body and ":22" not in card["summary"]
    assert "Collect" not in card["details"]


def test_viewer_details_have_no_hidden_privileged_actions(console):
    _device(console.m, "switch", "192.0.2.11", secret_ref="saved-ssh", snmp_version="v2c")
    status, _, body = console.request("GET", "/", token=console.session("viewer", "readonly"))
    assert status == 200
    assert "data-device-details-trigger" in body
    assert "Credentials" not in parts(body)[0]["details"]
    assert "Collect" not in parts(body)[0]["details"]
    assert not parts(body)[0]["selectable"]


def test_live_fragment_contains_fresh_details_and_escaped_untrusted_names(console):
    name = 'edge <img src=x onerror=alert(1)> "site"'
    _device(console.m, name, "192.0.2.12", device_type="system", monitor_ports="tcp/25")
    console.m.db.record_result(name, "port", "tcp/25", "open", 2)
    status, _, body = console.request("GET", "/devices-live", token=console.session())
    assert status == 200
    assert "<img src=x" not in body and "&lt;img" in body
    assert 'data-state="up"' in body and "Last checked" in parts(body)[0]["details"]
    assert "Last checked" not in parts(body)[0]["summary"]
    assert "#tab-monitoring" in body
    assert body.count("data-device-details-trigger") == 1
