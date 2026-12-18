"""Console usability round: navigation, sign-in return, Devices home, dashboard,
device tabs, Add Device form + connection test, CSV import, search, paging and
first-admin setup."""
import http.client
import json
import os
import stat
import threading
import time
import urllib.parse

import pytest

from netconfig.apitokens import ApiTokens  # noqa: F401  (import keeps module graph identical to other web tests)
from netconfig.manager import Manager
import netconfig.web as web
import netconfig.web_ux as web_ux
from netconfig.web import Console, _Server
from netconfig.web_ux import parse_device_csv, safe_next_path


def _device(m, name, host, **kw):
    base = dict(name=name, host=host, port=22, platform="generic", device_type="network", secret_ref="",
                enable_ref="", use_key=False, legacy=False, scrub=True, enabled=True, tags=[], notes="",
                snmp_version="", snmp_ref=None)
    base.update(kw)
    m.inv.upsert(**base)


class _Console:
    def __init__(self, manager):
        self.m = manager
        Console.manager = manager
        Console.tls_enabled = False
        self.server = _Server(("127.0.0.1", 0), Console)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def session(self, role="admin", username="tester"):
        web._SESSIONS["ux-" + role] = {"username": username, "role": role, "csrf": "ux-csrf", "created": 1.0}
        return "ux-" + role

    def request(self, method, path, form=None, token=None, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=10)
        hdrs = dict(headers or {})
        if token:
            hdrs["Cookie"] = f"ncsid={token}"
        body = None
        if form is not None:
            body = urllib.parse.urlencode(form, doseq=True)
            hdrs["Content-Type"] = "application/x-www-form-urlencoded"
        conn.request(method, path, body=body, headers=hdrs)
        res = conn.getresponse()
        data = res.read().decode("utf-8", "replace")
        out = (res.status, dict(res.getheaders()), data)
        conn.close()
        return out

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
        web._SESSIONS.clear()
        self.m.close()


@pytest.fixture
def console(tmp_path):
    web._SESSIONS.clear()
    m = Manager(str(tmp_path / "home"))
    m.users.create("tester", "tester-password-1", role="admin")
    c = _Console(m)
    yield c
    c.close()


# ---- navigation / shell -------------------------------------------------------

def test_sidebar_groups_are_collapsible_and_admin_links_reachable(console):
    status, _h, text = console.request("GET", "/devices-missing", token=console.session())
    status, _h, text = console.request("GET", "/", token=console.session())
    assert status == 200
    assert '<details class="side-group" data-group="Compliance" open>' in text
    assert 'data-group="Changes"' in text
    assert '<details class="side-group" data-group="Administration">' in text   # collapsed by default
    for href in ("/settings", "/users", "/audit", "/help", "/search"):
        assert f'href="{href}"' in text
    assert 'href="/requests"' in text
    first_nav = text.split('<nav class="nav-sidebar">', 1)[1].split("</nav>", 1)[0]
    assert 'href="/protocols"' not in first_nav
    assert ">Collection<" not in first_nav
    assert 'id="menu-toggle"' in text and "Times shown in" in text
    assert 'action="/search"' in text                                             # header search


def test_viewer_sidebar_hides_admin_only_pages(console):
    _s, _h, text = console.request("GET", "/", token=console.session("viewer", "viewer1"))
    assert 'href="/settings"' not in text and 'href="/users"' not in text and 'href="/vault"' not in text


def test_active_group_opens_even_when_collapsed_by_default(console):
    _s, _h, text = console.request("GET", "/runs", token=console.session())
    assert '<details class="side-group" data-group="Collection" open>' in text


# ---- sign-in return -------------------------------------------------------------

@pytest.mark.parametrize("value,expected", [
    ("/alerts?view=active", "/alerts?view=active"),
    ("/device?name=sw1#tab-config", "/device?name=sw1#tab-config"),
    ("//evil.example/x", ""), ("https://evil.example/", ""), ("/\\evil", ""),
    ("/login", ""), ("/logout", ""), ("/api/v1/inventory", ""), ("", ""), ("alerts", ""),
])
def test_safe_next_path(value, expected):
    assert safe_next_path(value) == expected


def test_signed_out_get_returns_to_requested_page_after_login(console):
    status, headers, _ = console.request("GET", "/alerts?view=active")
    assert status == 303
    assert headers["Location"] == "/login?next=%2Falerts%3Fview%3Dactive"
    status, _h, page = console.request("GET", headers["Location"])
    assert 'name=next value="/alerts?view=active"' in page
    status, headers, _ = console.request("POST", "/login", {"username": "tester", "password": "tester-password-1",
                                                            "next": "/alerts?view=active"})
    assert status == 303 and headers["Location"] == "/alerts?view=active"


def test_login_ignores_offsite_next(console):
    status, headers, _ = console.request("POST", "/login", {"username": "tester", "password": "tester-password-1",
                                                            "next": "//evil.example/"})
    assert status == 303 and headers["Location"] == "/"


def test_settings_page_has_a_single_heading(console):
    _s, _h, text = console.request("GET", "/settings", token=console.session())
    assert text.count("<h1>Settings</h1>") == 1


# ---- Devices home / device page --------------------------------------------------

def _open_alert(m, device, severity="CRITICAL", message="uplink down"):
    c = m.db.conn
    c.execute("INSERT INTO operational_events(first_ts,last_ts,event_count,source_type,source,device,event_type,"
              "severity,message,dedup_key) VALUES(?,?,?,?,?,?,?,?,?,?)",
              (time.time(), time.time(), 1, "test", "test", device, "LINK_DOWN", severity, message, f"ux-{device}"))
    event_id = c.execute("SELECT max(id) AS id FROM operational_events").fetchone()["id"]
    c.execute("INSERT INTO operational_alerts(event_id,correlation_key,last_event_id,state,severity,device,event_type,"
              "message,first_ts,last_ts,event_count) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
              (event_id, f"ux:{device}", event_id, "OPEN", severity, device, "LINK_DOWN", message,
               time.time(), time.time(), 1))
    c.commit()


def test_devices_home_is_open_and_shows_alert_counts(console):
    m = console.m
    m.settings["web_alerts_enabled"] = True
    _device(m, "sw1", "192.0.2.10")
    _device(m, "sw2", "192.0.2.11")
    _open_alert(m, "sw1")
    _s, _h, text = console.request("GET", "/", token=console.session())
    assert '<details class="devgroup" open>' in text
    assert 'class="sensor-grid device-grid"' in text
    assert 'href="/device-import"' in text and "Import CSV" in text
    row1 = text.split('href="/device?name=sw1"', 1)[1].split("</article>", 1)[0]
    row2 = text.split('href="/device?name=sw2"', 1)[1].split("</article>", 1)[0]
    assert '<span class="badge b-bad">1 open</span>' in row1
    assert "open</span>" not in row2


def test_device_card_shows_latest_configured_monitor_status(console):
    m = console.m
    _device(m, "mail server", "192.0.2.15", device_type="system", monitor_ports="tcp/25")
    _device(m, "core", "192.0.2.16", device_type="network")
    _device(m, "portal", "192.0.2.17", device_type="application",
            monitor_urls="https://example.test/status 401")
    m.db.record_result("mail server", "port", "tcp/25", "closed")
    m.db.record_result("mail server", "port", "tcp/25", "open", 1)
    m.db.record_result("mail server", "port", "tcp/26", "closed")
    m.db.record_result("portal", "http", "https://example.test/status", "401")
    token = console.session()
    status, _, text = console.request("GET", "/", token=token)
    assert status == 200
    assert 'href="/protocols"' not in text
    for name in ("mail%20server", "portal"):
        card = text.split(f'href="/device?name={name}"', 1)[1].split("</article>", 1)[0]
        assert '<div class="sensor-value">Up</div>' in card
    status, _, details = console.request("GET", "/device?name=mail%20server", token=token)
    assert status == 200 and ">open</span>" in details and "tcp/26" not in details
    status, _, core = console.request("GET", "/device?name=core", token=token)
    assert status == 200 and 'href="/protocols?device=core"' in core
    status, _, _ = console.request("GET", "/protocols?device=core", token=token)
    assert status == 200
    m.db.record_result("mail server", "port", "tcp/25", "closed")
    status, _, text = console.request("GET", "/", token=token)
    assert status == 200
    card = text.split('href="/device?name=mail%20server"', 1)[1].split("</article>", 1)[0]
    assert '<div class="sensor-value">Down</div>' in card


def test_sign_in_and_authenticated_footer_show_the_same_package_version(console, monkeypatch):
    monkeypatch.setattr(web_ux, "APP_VERSION", "2.0.0-67.13.el10")
    status, _, sign_in = console.request("GET", "/login")
    assert status == 200 and "v2.0.0-67.13.el10" in sign_in
    status, _, devices = console.request("GET", "/", token=console.session())
    assert status == 200 and "NetConfig v2.0.0-67.13.el10" in devices


def test_device_page_uses_tabs(console):
    _device(console.m, "sw1", "192.0.2.10")
    _s, _h, text = console.request("GET", "/device?name=sw1", token=console.session())
    assert 'class="tabset" id="device-tabs"' in text
    assert 'data-tab="overview"' in text and 'data-tab="config"' in text and 'data-tab="addresses"' in text


# ---- dashboard -------------------------------------------------------------------

def test_dashboard_is_network_first(console):
    m = console.m
    m.settings.update(web_alerts_enabled=True, web_incidents_enabled=True, web_changes_enabled=True)
    _device(m, "core-sw1", "192.0.2.250", snmp_version="v2c")
    m.inv.set_facts("core-sw1", reachable=False, sysname="CORE", sysdescr="d", uptime="", sysobjectid="",
                    contact="", location="", error="timeout after 2.0s")
    m.inv.log_run("core-sw1", True, changed=True, message="4 lines changed")
    _s, _h, text = console.request("GET", "/dashboard", token=console.session("viewer", "viewer1"))
    assert _s == 200
    assert "Devices reachable" in text and "0 / 1" in text
    assert "Needs attention" in text and "core-sw1" in text and "Legacy SNMP diagnostic is unclassified" in text and "timeout after 2.0s" not in text
    assert "Recent configuration changes" in text and "4 lines changed" in text
    assert "No active incidents, impacted services" in text                  # empty sections collapsed
    assert '<details class="panel"><summary><b>Analysis service health</b>' in text


# ---- Add Device form and connection test -------------------------------------------

def test_device_form_offers_credential_modes_and_connection_test(console):
    _s, _h, text = console.request("GET", "/device-new", token=console.session())
    assert 'id=device_form' in text
    assert 'name=cred_mode value=saved' in text and 'name=cred_mode value=manual' in text
    assert 'data-snmp="v3"' in text and 'data-snmp="v2c"' in text
    assert 'id=test_conn' in text
    status, _h, _t = console.request("GET", "/device-new", token=console.session("operator", "op1"))
    assert status == 403


def test_device_test_endpoint_is_role_gated_validated_and_audited(console, monkeypatch):
    calls = []

    def fake_test(host, **kw):
        calls.append((host, kw))
        return [{"check": "SSH login", "ok": False, "detail": "Connection refused"}]
    monkeypatch.setattr(console.m, "test_device_connection", fake_test)
    form = {"csrf": "ux-csrf", "host": "192.0.2.5", "port": "22", "device_type": "network",
            "ssh_username": "admin", "ssh_password": "s3cret-value", "snmp_version": ""}
    status, _h, body = console.request("POST", "/device-test", form, token=console.session("operator", "op1"))
    assert status == 403 and "approvers" in json.loads(body)["error"]
    status, _h, body = console.request("POST", "/device-test", dict(form, host=""), token=console.session())
    assert status == 400
    status, _h, body = console.request("POST", "/device-test", form, token=console.session())
    payload = json.loads(body)
    assert status == 200 and payload["results"][0]["check"] == "SSH login"
    assert "s3cret-value" not in body
    assert calls[0][0] == "192.0.2.5" and calls[0][1]["ssh"]["username"] == "admin"
    assert any(a["action"] == "device_connection_test" for a in console.m.db.recent_audit(10))


# SSHTransport spawns ssh via forkpty(); in a threaded test process Python warns about
# forkpty in multi-threaded programs. Console collection already runs this way.
@pytest.mark.filterwarnings("ignore:This process .* is multi-threaded:DeprecationWarning")
def test_connection_test_reports_failures_without_raising(tmp_path):
    m = Manager(str(tmp_path / "home"))
    m.settings["connect_timeout"] = 2
    m.settings["snmp_timeout"] = 0.3
    try:
        results = m.test_device_connection(
            "127.0.0.1", port=1, ssh={"username": "admin", "password": "x"},
            snmp={"version": "v2c", "community": "public", "snmp_port": "1"})
    finally:
        m.close()
    assert [r["check"] for r in results] == ["SSH login", "SNMP v2c"]
    assert all(r["ok"] is False and r["detail"] for r in results)
    assert all("x" != r["detail"] for r in results)


# ---- CSV import ----------------------------------------------------------------------

CSV = ("name,host,port,platform,type,tags,ssh_secret,snmp_version,netflow,enabled\n"
       "sw-a,10.0.0.1,22,generic,network,core dc1,,v2c,yes,yes\n"
       "sw-b,,22,generic,network,,,,no,yes\n"
       "sw-c,10.0.0.3,22,not-a-platform,network,,,,no,yes\n"
       "sw-a,10.0.0.4,22,generic,network,,,,no,yes\n"
       "exists,10.0.0.5,22,generic,network,,,,no,yes\n"
       "sw-d,10.0.0.6,99999,generic,network,,needs-vault,,maybe,yes\n")


def test_parse_device_csv_validates_each_row(tmp_path):
    m = Manager(str(tmp_path / "home"))
    try:
        _device(m, "exists", "10.9.9.9")
        rows, note = parse_device_csv(CSV, m)
    finally:
        m.close()
    by_line = {r["line"]: r for r in rows}
    assert not by_line[2]["errors"] and by_line[2]["values"]["tags"] == ["core", "dc1"]
    assert "SNMP is set but no snmp_secret is given" in by_line[2]["warnings"]
    assert "host is empty" in by_line[3]["errors"]
    assert any("unknown platform" in e for e in by_line[4]["errors"])
    assert "name appears more than once in this file" in by_line[5]["errors"]
    assert "a device with this name already exists" in by_line[6]["errors"]
    errs = " ".join(by_line[7]["errors"])
    assert "port must be 1-65535" in errs and "netflow must be yes or no" in errs
    assert "no vault secret named 'needs-vault' (ssh_secret)" in errs       # vault open: unknown name is an error
    assert parse_device_csv("host\n1.2.3.4\n", m)[1].startswith("The first row must be a header")


def test_parse_device_csv_warns_when_vault_is_locked(tmp_path, monkeypatch):
    m = Manager(str(tmp_path / "home"))
    try:
        monkeypatch.setattr(m, "vault_ready", lambda: False)
        rows, _note = parse_device_csv("name,host,ssh_secret\nsw-x,10.0.0.9,lab-admins\n", m)
    finally:
        m.close()
    assert not rows[0]["errors"] and any("vault is locked" in w for w in rows[0]["warnings"])


def test_csv_import_preview_then_create(console):
    _device(console.m, "exists", "10.9.9.9")
    tok = console.session()
    status, _h, text = console.request("POST", "/device-import", {"csrf": "ux-csrf", "action": "preview", "csv": CSV}, token=tok)
    assert status == 200 and "1 ready" in text and "will be skipped" in text
    assert console.m.inv.get("sw-a") is None                          # preview saves nothing
    status, _h, text = console.request("POST", "/device-import", {"csrf": "ux-csrf", "action": "create", "csv": CSV}, token=tok)
    assert status == 200 and "Imported 1 device(s); 5 skipped." in text
    dev = console.m.inv.get("sw-a")
    assert dev and dev["host"] == "10.0.0.1" and dev["netflow"]
    assert console.m.inv.get("sw-c") is None
    assert any(a["action"] == "device_import" and a["target"] == "sw-a" for a in console.m.db.recent_audit(10))


def test_csv_import_is_role_gated_and_csrf_protected(console):
    status, _h, _t = console.request("GET", "/device-import", token=console.session("operator", "op1"))
    assert status == 403
    status, _h, _t = console.request("POST", "/device-import", {"csrf": "wrong", "action": "create", "csv": CSV},
                                     token=console.session())
    assert status == 403 and console.m.inv.get("sw-a") is None
    status, headers, body = console.request("GET", "/device-import?template=1", token=console.session())
    assert status == 200 and headers["Content-Type"].startswith("text/csv") and body.startswith("name,host,")


# ---- search ----------------------------------------------------------------------------

def test_global_search_finds_devices_addresses_and_escapes_input(console):
    m = console.m
    _device(m, "edge-fw", "198.51.100.7", tags=["branch42"])
    m.db.set_arp("edge-fw", [{"ip": "10.20.30.40", "mac": "aa:bb:cc:dd:ee:ff", "ifindex": "3"}])
    tok = console.session("viewer", "viewer1")
    _s, _h, text = console.request("GET", "/search?q=branch42", token=tok)
    assert "edge-fw" in text and "Devices" in text
    _s, _h, text = console.request("GET", "/search?q=aa:bb:cc", token=tok)
    assert "10.20.30.40" in text and "learned on edge-fw" in text
    _s, _h, text = console.request("GET", "/search?q=" + urllib.parse.quote("<script>x</script>"), token=tok)
    assert "<script>x</script>" not in text and "&lt;script&gt;x&lt;/script&gt;" in text
    _s, _h, text = console.request("GET", "/search?q=a", token=tok)
    assert "Type at least two characters" in text


# ---- paging -----------------------------------------------------------------------------

def test_audit_log_pages_instead_of_truncating(console):
    for i in range(230):
        console.m.db.audit("bulk", "test_event", f"t{i}", "")
    tok = console.session()
    _s, _h, page1 = console.request("GET", "/audit", token=tok)
    assert 'href="/audit?page=2">Older' in page1 and "Newer" not in page1
    _s, _h, page3 = console.request("GET", "/audit?page=3", token=tok)
    assert 'href="/audit?page=2">' in page3 and "Older" not in page3
    assert page3.count("test_event") >= 30


# ---- first admin setup -------------------------------------------------------------------

@pytest.fixture
def empty_console(tmp_path):
    web._SESSIONS.clear()
    web_ux._SETUP.update(hash="", expires=0.0)
    m = Manager(str(tmp_path / "home"))
    c = _Console(m)
    yield c
    web_ux._SETUP.update(hash="", expires=0.0)
    c.close()


def test_first_admin_setup_with_one_time_code(empty_console):
    c = empty_console
    status, _h, text = c.request("GET", "/login")
    assert status == 200 and "First-time setup" in text and 'action="/setup-admin"' in text
    path = os.path.join(c.m.paths.home, web_ux.SETUP_CODE_FILE)
    if os.name == "posix":
        assert stat.S_IMODE(os.stat(path).st_mode) == 0o600
    code = open(path, encoding="utf-8").read().strip()
    form = {"setup_code": "wrong-code", "username": "root-admin", "password": "a-long-enough-password",
            "password2": "a-long-enough-password"}
    status, _h, text = c.request("POST", "/setup-admin", form)
    assert status == 400 and c.m.users.count() == 0
    status, _h, text = c.request("POST", "/setup-admin", dict(form, setup_code=code, password2="different-password!"))
    assert status == 400 and "do not match" in text
    status, _h, text = c.request("POST", "/setup-admin", dict(form, setup_code=code, password="short", password2="short"))
    assert status == 400 and c.m.users.count() == 0
    status, headers, _ = c.request("POST", "/setup-admin", dict(form, setup_code=code))
    assert status == 303 and headers["Location"] == "/" and "ncsid=" in headers.get("Set-Cookie", "")
    assert c.m.users.get("root-admin")["role"] == "admin"
    assert not os.path.exists(path)
    # The setup path is closed once a user exists.
    status, headers, _ = c.request("POST", "/setup-admin", dict(form, username="second", setup_code=code))
    assert status == 303 and headers["Location"] == "/login" and c.m.users.count() == 1
    status, _h, text = c.request("GET", "/login")
    assert "First-time setup" not in text


def test_table_enhancement_script_is_served_with_pages(console):
    _s, _h, text = console.request("GET", "/runs", token=console.session())
    assert "th.classList.add('sortable')" in text and "Filter these rows" in text


# ---- account / self-service password -------------------------------------------

def _managed_login(console, username, password):
    code, headers, _ = console.request("POST", "/login", {"username": username, "password": password})
    assert code == 303
    return headers["Set-Cookie"].split("ncsid=", 1)[1].split(";", 1)[0]


def test_viewer_can_change_own_password_and_other_sessions_end(console):
    m = console.m
    m.users.create("vera", "vera-password-1", role="viewer")
    tok = _managed_login(console, "vera", "vera-password-1")
    other = _managed_login(console, "vera", "vera-password-1")
    csrf = web._SESSIONS[tok]["csrf"]
    code, _, page = console.request("GET", "/account", token=tok)
    assert code == 200 and "Change password" in page and 'href="/account"' in page
    code, _, page = console.request("POST", "/account-password", {"csrf": csrf, "current_password": "wrong-password-1",
                                    "new_password": "vera-password-2", "confirm_password": "vera-password-2"}, token=tok)
    assert code == 400 and "Current password is incorrect" in page and "vera-password-2" not in page
    code, _, page = console.request("POST", "/account-password", {"csrf": csrf, "current_password": "vera-password-1",
                                    "new_password": "short", "confirm_password": "short"}, token=tok)
    assert code == 400 and "at least" in page
    code, headers, _ = console.request("POST", "/account-password", {"csrf": csrf, "current_password": "vera-password-1",
                                       "new_password": "vera-password-2", "confirm_password": "vera-password-2"}, token=tok)
    assert code == 303 and headers["Location"].endswith("/account")
    fresh = headers["Set-Cookie"].split("ncsid=", 1)[1].split(";", 1)[0]
    assert m.users.verify("vera", "vera-password-2") and not m.users.verify("vera", "vera-password-1")
    code, _, page = console.request("GET", "/account", token=fresh)
    assert code == 200 and "Password changed" in page
    assert console.request("GET", "/account", token=other)[0] in (302, 303)   # signed out
    assert console.request("GET", "/account", token=tok)[0] in (302, 303)
    assert any(r["action"] == "password_change" for r in m.db.recent_audit(20))


def test_account_password_change_requires_csrf(console):
    console.m.users.create("vera", "vera-password-1", role="viewer")
    tok = _managed_login(console, "vera", "vera-password-1")
    code, _, _ = console.request("POST", "/account-password", {"current_password": "vera-password-1",
                                 "new_password": "vera-password-2", "confirm_password": "vera-password-2"}, token=tok)
    assert code in (400, 403)
    assert console.m.users.verify("vera", "vera-password-1")


# ---- device page never runs live checks; explicit Check now ------------------------

def test_device_page_shows_saved_checks_without_contacting_the_device(console, monkeypatch):
    from netconfig import portmon, appmon
    def boom(*a, **kw):
        raise AssertionError("page render must not contact the device")
    monkeypatch.setattr(portmon, "check_ports", boom)
    monkeypatch.setattr(appmon, "check_all", boom)
    m = console.m
    _device(m, "srv1", "192.0.2.10", device_type="system,application",
            monitor_ports="tcp/22", monitor_urls="https://192.0.2.10/health 200")
    m.db.record_result("srv1", "port", "tcp/22", "open", 3)
    m.db.record_result("srv1", "http", "https://192.0.2.10/health", "200", 41)
    m.db.record_result("srv1", "tls", "https://192.0.2.10/health", "valid", 90)
    code, _, page = console.request("GET", "/device?name=srv1", token=console.session())
    assert code == 200
    assert "tcp/22" in page and "open" in page and "valid · 90d left" in page
    assert "does not contact the device" in page and "Check now" in page
    _, _, viewer_page = console.request("GET", "/device?name=srv1", token=console.session("viewer", "viewer1"))
    assert "Check now" not in viewer_page


def _stub_manual_worker(monkeypatch):
    # Preserve existing controlled acquisition fixtures at the new Worker boundary.
    from netconfig import monitor_schedule, monitor_worker
    class Process:
        expired=False
        def __init__(self,job):
            assert job.get("_local_claim_fds") and job.get("hard_deadline")
            self.rows=monitor_worker.collect(job)
        def done(self):
            return True
        def result(self):
            return self.rows
        def stop(self):
            pass
    monkeypatch.setattr(monitor_schedule,"CheckProcess",Process)


def test_check_now_runs_checks_saves_results_and_is_role_gated(console, monkeypatch):
    from netconfig import portmon
    calls = []
    _stub_manual_worker(monkeypatch)
    monkeypatch.setattr(portmon, "check_tcp", lambda host, port, timeout=1.5: calls.append(host) or
                        {"state": "closed", "ms": None})
    m = console.m
    _device(m, "srv1", "192.0.2.10", device_type="system", monitor_ports="tcp/22")
    code, _, _ = console.request("POST", "/device-monitor-check", {"csrf": "ux-csrf", "name": "srv1"},
                                 token=console.session("viewer", "viewer1"))
    assert code == 303 and calls == []
    code, headers, _ = console.request("POST", "/device-monitor-check", {"csrf": "ux-csrf", "name": "srv1"},
                                       token=console.session())
    assert code == 303 and headers["Location"].endswith("#tab-monitoring") and calls == ["192.0.2.10"]
    assert m.db.result_history("srv1", kind="port")[0]["status"] == "closed"
    assert any(r["action"] == "device_monitor_check" for r in m.db.recent_audit(10))


def test_viewer_cannot_start_a_compliance_audit(console):
    viewer = console.session("viewer", "viewer1")
    _, _, page = console.request("GET", "/compliance", token=viewer)
    assert "Run compliance audit" not in page
    code, _, _ = console.request("POST", "/compliance-run", {"csrf": "ux-csrf"}, token=viewer)
    assert code == 403
    assert console.m.db.conn.execute("SELECT COUNT(*) FROM compliance_runs").fetchone()[0] == 0
    code, _, _ = console.request("POST", "/compliance-run", {"csrf": "ux-csrf"}, token=console.session("operator", "op1"))
    assert code == 303


def test_optional_workspace_visibility_is_saved_and_compliance_stays_separate(console):
    from netconfig.workflow import Workflow

    token = console.session()
    _, _, page = console.request("GET", "/", token=token)
    assert 'data-group="Compliance"' in page
    assert 'href="/alerts"' in page and 'href="/incidents"' in page
    assert 'data-group="Changes"' in page
    code, _, _ = console.request("POST", "/settings-save", {
        "csrf": "ux-csrf", "section": "features",
        "workspace_alerts": "hidden", "workspace_incidents": "hidden",
        "workspace_changes": "hidden", "workspace_security_intake": "on",
    }, token=token)
    assert code == 200
    _, _, page = console.request("GET", "/", token=token)
    assert 'href="/alerts"' not in page and 'href="/incidents"' not in page
    assert 'data-group="Changes"' not in page
    assert console.request("GET", "/incidents", token=token)[0] == 200
    m = console.m
    assert m.settings["workspace_alerts"] == "hidden"
    m.incidents.create("Open incident", created_by="tester")
    _open_alert(m, "sw1")
    Workflow(m.db, m).submit(title="Review change", body="show version", target_kind="device",
                             target_value="sw1", mode="command", requested_by="tester")
    _, _, page = console.request("GET", "/", token=token)
    assert 'href="/alerts"' in page and 'href="/incidents"' in page
    assert 'data-group="Changes"' in page and 'href="/compliance"' in page
    code, _, _ = console.request("POST", "/settings-save", {
        "csrf": "ux-csrf", "section": "features", "workspace_changes": "off",
        "workspace_incidents": "off", "workspace_alerts": "off", "workspace_security_intake": "off",
    }, token=token)
    assert code == 200
    from netconfig.config import load_settings
    assert load_settings(m.paths)["workspace_security_intake"] == "off"
    _, _, page = console.request("GET", "/dashboard", token=token)
    assert "Waiting for approval" in page and "Requests are retained" in page
    for path in ("/requests", "/alerts", "/incidents", "/settings?section=integrations"):
        assert console.request("GET", path, token=token)[0] == 403
    assert m.alert_lifecycle.tick() == {"reports": [], "deliveries": []}
    _, bearer = ApiTokens(m.db.conn).create("workspace-test", {"incident:read"}, "tester")
    status, _, page = console.request("GET", "/api/v1/incidents", headers={"Authorization": f"Bearer {bearer}"})
    assert status == 403 and '"workspace_off"' in page
    from netconfig.cli import main
    from netconfig.external_evidence import ExternalEvidenceError
    with pytest.raises(SystemExit, match="Incidents workspace is off"):
        main(["--home", m.paths.home, "incident", "list"])
    with pytest.raises(ExternalEvidenceError, match="intake is off"):
        m.external_evidence.ingest("test", {}, None)


def test_device_saved_credentials_require_admin_and_master_password(console):
    m = console.m
    m.vault.create("vault-master-123")
    m.unlock_vault("vault-master-123")
    m.vault.set_secret("ssh-main", username="admin", password="p<&secret")
    m.vault.set_secret("snmp-main", community="private")
    from netconfig.vault import Vault
    m.vault = Vault(m.vault.path)
    m._vault_unlocked = False
    _device(m, "sw-secret", "192.0.2.80", secret_ref="ssh-main", snmp_version="v2c", snmp_ref="snmp-main")
    admin = console.session()
    code, _, page = console.request("GET", "/device?name=sw-secret", token=admin)
    assert code == 200 and "Reveal saved values once" in page and "p&lt;&amp;secret" not in page
    code, _, page = console.request("GET", "/device?name=sw-secret", token=console.session("approver", "ap1"))
    assert code == 200 and "Reveal saved values once" not in page
    code, _, _ = console.request("POST", "/device-secret-reveal", {
        "csrf": "ux-csrf", "name": "sw-secret", "master": "vault-master-123",
    }, token=console.session("approver", "ap1"))
    assert code == 403
    code, headers, page = console.request("POST", "/device-secret-reveal", {
        "csrf": "ux-csrf", "name": "sw-secret", "master": "wrong",
    }, token=admin)
    assert code == 403 and "Wrong Vault master password" in page and "p&lt;&amp;secret" not in page
    code, headers, page = console.request("POST", "/device-secret-reveal", {
        "csrf": "ux-csrf", "name": "sw-secret", "master": "vault-master-123",
    }, token=admin)
    assert code == 200 and "p&lt;&amp;secret" in page and "private" in page
    assert not m.vault_ready()
    assert headers["Cache-Control"].startswith("no-store")
    _, _, page = console.request("GET", "/device?name=sw-secret", token=admin)
    assert "p&lt;&amp;secret" not in page


def test_vault_master_attempt_budget_is_shared_between_web_actions(console, monkeypatch):
    from netconfig.security import LoginThrottle

    m = console.m
    m.vault.create("vault-master-123", iters=1000)
    monkeypatch.setattr(web, "_VAULT_THROTTLE", LoginThrottle(max_failures=3))
    _device(m, "sw", "192.0.2.81", secret_ref="ssh-main")
    approver = console.session("approver", "ap1")
    admin = console.session()
    unlock = {"csrf": "ux-csrf", "master": "wrong"}
    reveal = {**unlock, "name": "sw"}
    for _ in range(2):
        assert console.request("POST", "/unlock-vault", unlock, token=approver)[0] == 303
    assert console.request("POST", "/device-secret-reveal", reveal, token=admin)[0] == 403
    assert console.request("POST", "/unlock-vault", unlock, token=approver)[0] == 429
    assert console.request("POST", "/device-secret-reveal", reveal, token=admin)[0] == 429
    rows = m.db.conn.execute("SELECT action FROM audit").fetchall()
    assert {"unlock_vault_failed", "vault_secret_reveal_failed", "unlock_vault_throttled"} <= {
        row["action"] for row in rows
    }


def test_workspace_auto_refresh_does_not_extend_managed_session(console):
    _device(console.m, "sw", "192.0.2.82")
    token, record = web._create_managed_session(console.m.users.get("tester"))
    record["last_seen"] -= 60
    before = record["last_seen"]
    for path, headers in (
        ("/traffic", {"X-NetConfig-Traffic": "refresh"}),
        ("/device-monitoring-trends?name=sw", {}),
    ):
        assert console.request("GET", path, token=token, headers=headers)[0] == 200
        assert record["last_seen"] == before
    assert console.request("GET", "/traffic", token=token)[0] == 200
    assert record["last_seen"] > before
    record["last_seen"] -= 1801
    assert console.request("GET", "/traffic", token=token, headers={"X-NetConfig-Traffic": "refresh"})[0] == 303


def test_devices_reject_old_manual_checks_and_snmp_evidence(console):
    m = console.m
    m.settings.update(monitor_poll_interval=0, snmp_poll_interval=0)
    _device(m, "mail", "192.0.2.83", device_type="system", monitor_ports="tcp/25")
    _device(m, "core", "192.0.2.84", snmp_version="v2c")
    m.db.record_result("mail", "port", "tcp/25", "open")
    stale = time.time() - 2 * 86400
    m.db.conn.execute("UPDATE monitor_results SET ts=? WHERE device='mail'", (stale,))
    m.db.conn.commit()
    m.inv.set_facts("core", reachable=True, last_polled=stale)
    _, _, page = console.request("GET", "/", token=console.session())
    assert '<div class="sensor-value">Not checked</div>' in page
    assert '<div class="sensor-value">Out of date</div>' in page
    assert '<div class="sensor-value">Up</div>' not in page


def test_compliance_summary_uses_device_widgets_and_detail_is_drilled_down(console):
    m = console.m
    _device(m, "sw-audit", "192.0.2.90")
    m.store.save("sw-audit", "hostname sw-audit\nno ip http server\n")
    token = console.session()
    code, _, _ = console.request("POST", "/compliance-run", {"csrf": "ux-csrf"}, token=token)
    assert code == 303
    code, _, page = console.request("GET", "/compliance", token=token)
    assert code == 200 and "Select a device" in page and "Evidence / remediation" not in page
    assert "/compliance?device=sw-audit" in page
    code, _, page = console.request("GET", "/compliance?device=sw-audit", token=token)
    assert code == 200 and "Evidence / remediation" in page and "Back to all devices" in page


def test_dashboard_reachability_ignores_old_polls(console):
    import time as _t
    m = console.m
    for name, host in (("fresh", "192.0.2.21"), ("old", "192.0.2.22")):
        _device(m, name, host, snmp_version="v2c")
    m.inv.set_facts("fresh", reachable=True, last_polled=_t.time() - 60)
    m.inv.set_facts("old", reachable=True, last_polled=_t.time() - 3 * 86400)
    _, _, page = console.request("GET", "/dashboard", token=console.session())
    assert "1 / 2" in page and "0 not polled · 1 out of date · 0 unknown" in page


def test_devices_home_uses_light_drift_check_not_full_diff(console, monkeypatch):
    m = console.m
    _device(m, "sw1", "192.0.2.31")
    m.store.save("sw1", "hostname sw1\n")
    m.store.set_baseline("sw1")
    m.store.save("sw1", "hostname sw1-changed\n")
    assert m.store.drift_state("sw1") == {"baselined": True, "drifted": True}
    assert m.store.drift("sw1")["drifted"] is True

    def no_full_diff(*a, **kw):
        raise AssertionError("list pages must not build full diffs")
    monkeypatch.setattr(m.store, "drift", no_full_diff)
    for path in ("/", "/dashboard"):
        code, _, page = console.request("GET", path, token=console.session())
        assert code == 200, path
    _, _, home = console.request("GET", "/", token=console.session())
    assert "drift" in home


def test_busy_vault_checks_are_distinct_from_password_guess_limits(console, monkeypatch):
    from netconfig.security import LoginThrottle
    m = console.m
    m.vault.create("vault-master-123", iters=1000)
    _device(m, "busy-vault", "192.0.2.86", secret_ref="ssh-main")
    throttle = LoginThrottle(max_failures=3)
    monkeypatch.setattr(web, "_VAULT_THROTTLE", throttle)
    token = console.session()
    assert web._VAULT_ATTEMPT_LOCK.acquire(blocking=False)
    try:
        for path in ("/unlock-vault", "/device-secret-reveal"):
            code, headers, body = console.request("POST", path, {
                "csrf": "ux-csrf", "name": "busy-vault", "master": "wrong",
            }, token=token)
            assert code == 409 and headers["Retry-After"] == "1"
            assert "Another Vault password check is in progress" in body
            assert "Too many incorrect attempts" not in body
    finally:
        web._VAULT_ATTEMPT_LOCK.release()
    assert throttle.retry_after("vault", "master") == 0
    actions = [row[0] for row in m.db.conn.execute("SELECT action FROM audit").fetchall()]
    assert "unlock_vault_failed" not in actions and "vault_secret_reveal_failed" not in actions


def test_saved_history_check_uses_background_password_and_checks_flow_sql(console, monkeypatch, tmp_path):
    from test_netflow_history import SqlBridge
    from netconfig import ifhistory, netflow_history

    m = console.m
    m.settings.update(if_history_pg_host="history", if_history_pg_dbname="flows", if_history_pg_user="writer")
    m.vault.create("master-password", iters=1000)
    m.unlock_vault("master-password")
    m.vault.set_secret(ifhistory.VAULT_SECRET, password="saved-password")
    path = str(tmp_path / "saved-flow-check.db")
    connections = []

    def connect(backend):
        connections.append(dict(backend.params))
        assert backend.params["password"] == "saved-password"
        return SqlBridge(path)
    monkeypatch.setattr(ifhistory.PgHistory, "_connect", connect)
    monkeypatch.setattr(netflow_history.PgFlowHistory, "_connect", connect)
    token = console.session()
    code, _, body = console.request("POST", "/history-db-test", {
        "csrf": "ux-csrf", "if_history_pg_password": "temporary-password",
    }, token=token)
    assert code == 200 and "Save History settings first" in body and not connections
    code, _, body = console.request("POST", "/history-db-test", {
        "csrf": "ux-csrf", "if_history_pg_host": "unsaved-host",
    }, token=token)
    assert "Save History settings first" in body and not connections
    code, _, body = console.request("POST", "/history-db-test", {"csrf": "ux-csrf"}, token=token)
    assert code == 200 and "passed NetFlow table setup, write, read and cleanup checks" in body
    assert connections and all(c["password"] == "saved-password" for c in connections)
    with SqlBridge(path) as c:
        assert c.execute("SELECT COUNT(*) FROM netconfig_flow_history").fetchone()[0] == 0


def test_saved_history_test_reports_locked_vault_without_using_form_password(console, monkeypatch):
    from netconfig import ifhistory
    m = console.m
    m.vault.create("master-password", iters=1000)
    m.settings.update(if_history_pg_host="history", if_history_pg_dbname="flows")
    def no_password(backend):
        assert not backend.params.get("password")
        raise RuntimeError("fe_sendauth: no password supplied; host=private")
    monkeypatch.setattr(ifhistory.PgHistory, "_connect", no_password)
    code, _, body = console.request("POST", "/history-db-test",
                                    {"csrf": "ux-csrf"}, token=console.session())
    assert code == 200 and "Vault is locked" in body and "host=private" not in body


def test_persisted_check_preview_route_is_csrf_gated_and_read_only(console,monkeypatch):
    _device(console.m,'preview-fixture','service.example.test',device_type='application',monitor_urls='https://service.example.test/ 200')
    before=console.m.inv.get('preview-fixture')
    saved=[dict(r) for r in console.m.db.conn.execute('SELECT * FROM monitor_checks').fetchall()]
    token=console.session()
    status,_,body=console.request('GET','/device-new?name=preview-fixture',token=token)
    assert status==200 and 'Stored configuration: CONSISTENT' in body and 'data-offline-check-preview' in body
    def forbidden(*a,**kw):
        raise AssertionError('preview used a credential or execution path')
    monkeypatch.setattr(console.m.inv,'upsert',forbidden)
    monkeypatch.setattr(console.m,'test_device_connection',forbidden)
    monkeypatch.setattr(console.m.vault,'get_secret',forbidden)
    form={'name':'preview-fixture','preview_checks':'1','device_type':'application','host':'service.example.test',
          'monitor_urls':'https://service.example.test/?fixture=private-marker 204','ssh_password':'secret-fixture'}
    status,_,_=console.request('POST','/device-save',form,token=token)
    assert status==403
    form['csrf']='ux-csrf'
    status,_,body=console.request('POST','/device-save',form,token=token)
    assert status==200 and 'Offline check preview' in body and '<td>http</td><td>1</td><td>1</td>' in body
    assert 'private-marker' not in body and 'secret-fixture' not in body
    assert console.m.inv.get('preview-fixture')==before
    assert [dict(r) for r in console.m.db.conn.execute('SELECT * FROM monitor_checks').fetchall()]==saved


def _offline_editor_form(console, name, *, copy=False):
    import re
    token=console.session()
    query=urllib.parse.urlencode({'copy' if copy else 'name':name})
    status,headers,body=console.request('GET','/device-new?'+query,token=token)
    assert status==200
    match=re.search(r'name=monitor_editor_token value="([0-9a-f]{64})"',body)
    assert match and headers.get('Cache-Control')=='no-store'
    form={'csrf':'ux-csrf','monitor_editor':'1','monitor_editor_token':match.group(1),
          'orig_name':'' if copy else name,'copy_from':name if copy else '',
          'name':'copy-fixture' if copy else name,'host':'new.example.test' if copy else 'service.example.test',
          'device_type':['system','application'],'cred_mode':'saved','platform':'generic',
          'enabled':'1','save_action':'return'}
    return token,form,body


def test_structured_editor_preview_save_and_history_identity(console,monkeypatch):
    _device(console.m,'editor-fixture','service.example.test',device_type='system,application',
            monitor_ports='25,dns-a=192.0.2.7',monitor_urls='https://service.example.test/?private=stored-marker 200')
    db=console.m.db; db.record_result('editor-fixture','port','tcp/25','open',observed_at=123)
    before=[dict(r) for r in db.conn.execute('SELECT * FROM monitor_results').fetchall()]
    ids={r['kind']:r['id'] for r in db.conn.execute('SELECT * FROM monitor_checks').fetchall()}
    token,form,body=_offline_editor_form(console,'editor-fixture')
    assert 'stored-marker' not in body and '192.0.2.7' not in body
    for kind in ('port','dns','ntp','sql','vcenter','hyperv','azure','cloud','http'):
        assert f'name="monitor_edit_{kind}"' in body
    form.update(monitor_replace=['dns'],monitor_edit_dns='dns-a=192.0.2.8')
    def forbidden(*a,**kw):
        raise AssertionError('network or credential read')
    monkeypatch.setattr(console.m,'test_device_connection',forbidden)
    monkeypatch.setattr(console.m.vault,'get_secret',forbidden)
    prior=console.m.inv.get('editor-fixture')
    status,_,body=console.request('POST','/device-save',dict(form,preview_checks='1'),token=token)
    assert status==200 and '<td>dns</td><td>1</td><td>1</td>' in body and '192.0.2.8' not in body
    assert console.m.inv.get('editor-fixture')==prior
    status,_,body=console.request('POST','/device-save',form,token=token)
    assert status in (302,303), (status,body[:500])
    after=console.m.inv.get('editor-fixture')
    assert after['monitor_ports']=='25,dns-a=192.0.2.8' and after['monitor_urls']==prior['monitor_urls']
    assert {r['kind']:r['id'] for r in db.conn.execute('SELECT * FROM monitor_checks').fetchall()}==ids
    assert [dict(r) for r in db.conn.execute('SELECT * FROM monitor_results').fetchall()]==before
    assert db.conn.execute("SELECT revision FROM monitor_checks WHERE kind='dns'").fetchone()['revision']==2


def test_structured_editor_stale_preview_save_and_no_draft_echo(console):
    _device(console.m,'editor-fixture','service.example.test',device_type='system,application',monitor_ports='25',monitor_urls='https://service.example.test/?private=stored-marker 200')
    token,form,_=_offline_editor_form(console,'editor-fixture')
    console.m.inv.upsert(name='editor-fixture',monitor_ports='25,443')
    prior=console.m.inv.get('editor-fixture')
    form.update(monitor_replace=['http'],monitor_edit_http='https://service.example.test/?secret=submitted-marker 204')
    for extra in ({'preview_checks':'1'},{}):
        status,_,body=console.request('POST','/device-save',dict(form,**extra),token=token)
        assert status==400 and 'submitted-marker' not in body and 'stored-marker' not in body
        assert console.m.inv.get('editor-fixture')==prior


def test_structured_editor_live_test_and_save_check_remain_closed(console,monkeypatch):
    _device(console.m,'editor-fixture','service.example.test',device_type='system',monitor_ports='25')
    token,form,_=_offline_editor_form(console,'editor-fixture')
    prior=console.m.inv.get('editor-fixture')
    def forbidden(*a,**kw):
        raise AssertionError('unexpected execution')
    monkeypatch.setattr(console.m,'test_device_connection',forbidden)
    status,_,_=console.request('POST','/device-test',form,token=token)
    assert status==400
    status,_,_=console.request('POST','/device-save',dict(form,save_action='check'),token=token)
    assert status==400 and console.m.inv.get('editor-fixture')==prior


def test_structured_copy_preview_and_save_same_legacy_retarget(console):
    _device(console.m,'editor-fixture','service.example.test',device_type='application',monitor_urls='https://service.example.test/ 200')
    token,form,body=_offline_editor_form(console,'editor-fixture',copy=True)
    form['device_type']=['application']
    status,_,body=console.request('POST','/device-save',dict(form,preview_checks='1'),token=token)
    assert status==200 and '<td>http</td><td>1</td><td>1</td>' in body
    assert console.m.inv.get('copy-fixture') is None
    status,_,body=console.request('POST','/device-save',form,token=token)
    assert status in (302,303), (status,body[:500])
    assert console.m.inv.get('copy-fixture')['monitor_urls']=='https://new.example.test/ 200'
    ids=[r['id'] for r in console.m.db.conn.execute('SELECT * FROM monitor_checks').fetchall()]
    assert len(ids)==len(set(ids))==2


def test_structured_editor_refuses_catalog_drift_even_with_fresh_form(console):
    _device(console.m,'editor-fixture','service.example.test',device_type='application',monitor_urls='https://service.example.test/ 200')
    console.m.db.conn.execute("UPDATE monitor_checks SET expected_json='999' WHERE device='editor-fixture'")
    console.m.db.conn.commit()
    token,form,body=_offline_editor_form(console,'editor-fixture')
    assert 'INCONSISTENT' in body
    form['device_type']=['application']
    before=console.m.inv.get('editor-fixture')
    for extra in ({'preview_checks':'1'},{}):
        status,_,body=console.request('POST','/device-save',dict(form,**extra),token=token)
        assert status==400 and console.m.inv.get('editor-fixture')==before


def test_typed_http_status_preview_save_preserves_history(console,monkeypatch):
    spec='https://service.example.test/?private=typed-hidden 200,https://service.example.test/other 204'
    _device(console.m,'editor-fixture','service.example.test',device_type='application',monitor_urls=spec)
    db=console.m.db
    db.record_result('editor-fixture','http','https://service.example.test/other','up',observed_at=123)
    history=[dict(r) for r in db.conn.execute('SELECT * FROM monitor_results').fetchall()]
    before={r['target']:dict(r) for r in db.conn.execute('SELECT * FROM monitor_checks').fetchall()}
    token,form,body=_offline_editor_form(console,'editor-fixture')
    assert 'name="monitor_edit_http_row"' in body and 'Saved row 2' in body and 'typed-hidden' not in body
    form.update(device_type=['application'],monitor_edit_http_row='2',monitor_edit_http_status='206')
    def forbidden(*a,**kw):
        raise AssertionError('unexpected external operation')
    monkeypatch.setattr(console.m,'test_device_connection',forbidden)
    monkeypatch.setattr(console.m.vault,'get_secret',forbidden)
    status,_,body=console.request('POST','/device-save',dict(form,preview_checks='1'),token=token)
    assert status==200 and 'typed-hidden' not in body and console.m.inv.get('editor-fixture')['monitor_urls']==spec
    status,_,body=console.request('POST','/device-save',form,token=token)
    assert status in (302,303), (status,body[:500])
    after={r['target']:dict(r) for r in db.conn.execute('SELECT * FROM monitor_checks').fetchall()}
    assert after.keys()==before.keys()
    for target in before:
        expected=dict(before[target])
        if target.endswith('/other'):
            expected['revision']+=1;expected['expected_json']='206'
        assert after[target]==expected
    assert [dict(r) for r in db.conn.execute('SELECT * FROM monitor_results').fetchall()]==history
    status,_,body=console.request('POST','/device-save',form,token=token)
    assert status==400 and 'typed-hidden' not in body
    # Omitting the editor marker must not turn a typed request into a connection test.
    form.pop('monitor_editor')
    status,_,_=console.request('POST','/device-test',form,token=token)
    assert status==400


def test_typed_ntp_limit_preview_save_preserves_history(console,monkeypatch):
    _device(console.m,'editor-fixture','192.0.2.10',device_type='system',monitor_ports='25, ntp-offset-ms=100')
    db=console.m.db
    db.record_result('editor-fixture','ntp','ntp/offset','within_limit',observed_at=123)
    history=[dict(r) for r in db.conn.execute('SELECT * FROM monitor_results').fetchall()]
    before={r['kind']:dict(r) for r in db.conn.execute('SELECT * FROM monitor_checks').fetchall()}
    token,form,body=_offline_editor_form(console,'editor-fixture')
    assert 'name="monitor_edit_ntp_limit"' in body and 'Saved expectation: 100 ms' in body
    form.update(device_type=['system'],host='192.0.2.10',monitor_edit_ntp_limit='125')
    def forbidden(*a,**kw):
        raise AssertionError('unexpected external operation')
    monkeypatch.setattr(console.m,'test_device_connection',forbidden)
    monkeypatch.setattr(console.m.vault,'get_secret',forbidden)
    status,_,body=console.request('POST','/device-save',dict(form,preview_checks='1'),token=token)
    assert status==200 and console.m.inv.get('editor-fixture')['monitor_ports']=='25, ntp-offset-ms=100'
    status,_,body=console.request('POST','/device-save',form,token=token)
    assert status in (302,303), (status,body[:500])
    after={r['kind']:dict(r) for r in db.conn.execute('SELECT * FROM monitor_checks').fetchall()}
    assert after['port']==before['port'] and after['ntp']==dict(before['ntp'],revision=2,expected_json='125')
    assert [dict(r) for r in db.conn.execute('SELECT * FROM monitor_results').fetchall()]==history


def test_offline_identity_evidence_redacted_and_preview_does_not_audit(console,monkeypatch):
    host='https://service.example.test/?private=host-audit-fixture'
    spec='https://service.example.test/health?private=check-audit-fixture 200'
    _device(console.m,'editor-fixture',host,device_type='application',monitor_urls=spec)
    db=console.m.db
    uid=db.conn.execute('SELECT id FROM monitor_checks').fetchone()['id']
    token,form,body=_offline_editor_form(console,'editor-fixture')
    assert 'Configuration identity evidence' in body and uid in body
    assert 'no historical attribution is asserted' in body and 'check-audit-fixture' not in body
    form.update(device_type=['application'],host=host,monitor_edit_http_row='1',monitor_edit_http_status='204')
    def forbidden(*a,**kw):
        raise AssertionError('unexpected external operation')
    monkeypatch.setattr(console.m,'test_device_connection',forbidden)
    monkeypatch.setattr(console.m.vault,'get_secret',forbidden)
    before=[dict(r) for r in db.conn.execute('SELECT * FROM audit ORDER BY id').fetchall()]
    status,_,body=console.request('POST','/device-save',dict(form,preview_checks='1'),token=token)
    assert status==200 and 'host-audit-fixture' not in body and 'check-audit-fixture' not in body
    assert [dict(r) for r in db.conn.execute('SELECT * FROM audit ORDER BY id').fetchall()]==before
    status,_,body=console.request('POST','/device-save',form,token=token)
    assert status in (302,303), (status,body[:500])
    all_rows=[dict(r) for r in db.conn.execute('SELECT * FROM audit ORDER BY id').fetchall()]
    new=all_rows[len(before):]
    assert [r['action'] for r in new]==['monitor_config_identity','device_save']
    event=json.loads(new[0]['detail'])
    assert event=={'id':uid,'kind':'http','transition':'revised','before_revision':1,'after_revision':2}
    assert new[1]['actor']=='tester' and new[1]['detail']=='Offline configuration editor'
    assert 'host-audit-fixture' not in str(new) and 'check-audit-fixture' not in str(new)


@pytest.mark.parametrize('race', ['edit', 'copy_source', 'copy_destination'])
def test_offline_editor_rejects_independent_writer_at_save_boundary(console, monkeypatch, race):
    from netconfig.db import Database
    from netconfig.inventory import Inventory
    _device(console.m, 'editor-fixture', 'service.example.test', device_type='application',
            monitor_urls='https://service.example.test/ 200')
    db = console.m.db
    db.record_result('editor-fixture', 'http', 'https://service.example.test/', 'up', observed_at=123)
    history = [dict(r) for r in db.conn.execute('SELECT * FROM monitor_results').fetchall()]
    token, form, _ = _offline_editor_form(console, 'editor-fixture', copy=race != 'edit')
    form.update(device_type=['application'], notes='stale form note')
    other = Database(db.path)
    second = Inventory(other.conn)
    original = console.m.inv.upsert
    captured = []
    def competing_write(**kw):
        if race == 'copy_destination':
            second.upsert(name='copy-fixture', host='other.example.test', device_type='application', notes='winning note')
        else:
            second.upsert(name='editor-fixture', notes='winning note')
        captured.append((second.get('editor-fixture'), second.get('copy-fixture'),
                         [dict(r) for r in other.conn.execute('SELECT * FROM monitor_checks ORDER BY id').fetchall()],
                         [dict(r) for r in other.conn.execute('SELECT * FROM audit ORDER BY id').fetchall()]))
        return original(**kw)
    monkeypatch.setattr(console.m.inv, 'upsert', competing_write)
    try:
        status, _, _ = console.request('POST', '/device-save', form, token=token)
        assert captured, 'fixture did not reach final save boundary'
        assert status == 400
        source, dest, catalog, audit = captured[0]
        assert console.m.inv.get('editor-fixture') == source
        assert console.m.inv.get('copy-fixture') == dest
        assert [dict(r) for r in db.conn.execute('SELECT * FROM monitor_checks ORDER BY id').fetchall()] == catalog
        assert [dict(r) for r in db.conn.execute('SELECT * FROM audit ORDER BY id').fetchall()] == audit
        assert [dict(r) for r in db.conn.execute('SELECT * FROM monitor_results').fetchall()] == history
    finally:
        other.close()
