"""Legacy service identity, shared channel policy, freshness and site replay."""

import json
import time
from unittest.mock import Mock

import pytest

from test_web_ux import console as console_fixture, _device
from netconfig import monitor
from netconfig.service_channels import current
from netconfig.monitor_schedule import MonitorSchedule
from netconfig.apitokens import ApiTokens

console = console_fixture


def setup(console):
    m = console.m
    _device(
        m,
        "app",
        "127.0.0.1",
        device_type="system,application",
        monitor_ports="tcp/25,udp/53",
        monitor_urls="https://example.com/",
    )
    return m


def rows(code="200", ms=2, tls="valid", days=60):
    return [
        {"kind": "http", "target": "https://example.com/", "status": code, "value": ms},
        {"kind": "tls", "target": "https://example.com/", "status": tls, "value": days},
    ]


def save(m, results, ts=None):
    monitor.normalize_results(m, m.inv.get("app"), results, observed_at=ts)
    return m.channels.list("app")


def counts(m, table):
    return m.db.conn.execute("SELECT COUNT(*) FROM " + table).fetchone()[0]


def test_existing_sensors_and_alert_ids_survive_channel_projection(console):
    m = setup(console)
    data = rows("503", 600, "invalid", 5)
    legacy = monitor._monitor_sensor_specs(m, m.inv.get("app"), data)
    for spec in legacy:
        m.sensors.upsert(
            spec["sensor_type"],
            device="app",
            resource=spec["resource"],
            value=spec["value"],
            unit=spec["unit"],
            status=spec["status"],
        )
    ids = {x["sensor_type"]: x["id"] for x in m.sensors.list(device="app")}
    items = save(m, data)
    assert len(items) == 2 and len(m.sensors.list(device="app")) == 4
    assert {x["sensor_type"]: x["id"] for x in m.sensors.list(device="app")} == ids
    assert {x["sensor_type"] for x in items} == {"application.http_status", "application.tls_valid"}
    assert counts(m, "sensor_channel_samples") == 2
    assert not any(s["sensor_type"] in {"application.http", "application.tls"} for s in m.sensors.list())


def test_default_http_tls_values_and_units_and_unknown_udp(console):
    m = setup(console)
    items = save(m, rows() + [{"kind": "port", "target": "udp/53", "status": "open|filtered", "value": None}])
    http = next(x for x in items if x["sensor_type"] == "application.http_status")
    tls = next(x for x in items if x["sensor_type"] == "application.tls_valid")
    port = next(x for x in items if x["sensor_type"] == "service.port_state")
    assert http["values"] == {"availability": "up", "status_code": 200, "latency_ms": 2.0}
    assert tls["values"] == {"valid": True, "expiry_days": 60.0}
    assert port["status"] == "UNKNOWN" and port["values"]["state"] == "open|filtered"
    assert not m.db.list_operational_alerts(state="OPEN")


def test_udp_ambiguity_is_unknown_even_with_a_legacy_not_open_rule(console):
    m = setup(console)
    m.db.add_rule("not open", "app", "port_state", "udp/53", "is_not", "open", severity="critical")
    save(m, [{"kind": "port", "target": "udp/53", "status": "open|filtered", "value": None}])
    sensor = m.sensors.list(device="app", sensor_type="service.port_state")[0]
    assert sensor["status"] == "UNKNOWN"
    assert not m.db.list_operational_alerts(state="OPEN")


def test_latency_confirmation_uses_original_response_time_alert_identity(console, monkeypatch):
    m = setup(console)
    m.settings["operational_notifications_enabled"] = True
    clock = [time.time()]
    monkeypatch.setattr("netconfig.sensor_channels.time.time", lambda: clock[0])
    item = save(m, rows())[0]
    item = m.channels.for_device("app", "application.http_status", "https://example.com/")
    m.channels.save_policy(
        item["id"],
        item["revision"],
        "latency_ms",
        {
            "latency_ms": {
                "warning_above": 100,
                "trigger_seconds": 30,
                "recovery_seconds": 20,
                "hysteresis": 10,
            }
        },
        "tester",
    )

    def poll(seconds, latency):
        clock[0] += seconds
        save(m, rows(ms=latency))

    poll(1, 2)
    poll(20, 2)
    poll(10, 200)
    assert not m.db.list_operational_alerts(state="OPEN")
    poll(30, 200)
    alerts = m.db.list_operational_alerts(state="OPEN")
    assert len(alerts) == 1
    assert alerts[0]["correlation_key"] == "sensor:application.response_time|app|https://example.com/"
    assert "Response time" in alerts[0]["message"]
    assert "200" in alerts[0]["message"] and "ms" in alerts[0]["message"]
    m.settings["operational_notifications_enabled"] = True
    send = Mock(return_value=(True, "sent"))
    monkeypatch.setattr("netconfig.operational_alerts.mailer.resolve_auth", lambda manager: (None, None))
    monkeypatch.setattr("netconfig.operational_alerts.mailer.send_mail", send)
    m.alert_lifecycle.process_notifications()
    assert send.called and "Response time" in send.call_args.args[2]
    poll(10, 95)
    assert len(m.db.list_operational_alerts(state="OPEN")) == 1
    poll(10, 90)
    poll(20, 90)
    assert not m.db.list_operational_alerts(state="OPEN")
    assert m.channels.get(item["id"])["primary_channel"] == "latency_ms"
    scalar = m.sensors.list(device="app", sensor_type="application.http_status")[0]
    assert scalar["value"] == "200" and scalar["unit"] == "http"


def test_legacy_latency_rule_remains_effective_without_a_new_policy(console):
    m = setup(console)
    m.db.add_rule("slow", "app", "response_time", "https://example.com/", ">", "100", severity="critical")
    save(m, rows(ms=500))
    alias = m.sensors.list(device="app", sensor_type="application.response_time")[0]
    assert alias["status"] == "CRITICAL"
    assert len(m.db.list_operational_alerts(state="OPEN")) == 1


def test_expected_code_mapping_and_explicit_legacy_rules(console, monkeypatch):
    m = setup(console)
    original = monitor.saved_check_targets
    monkeypatch.setattr(monitor, "saved_check_targets", lambda dev: {("http", "https://example.com/"): 404})
    save(m, rows("404"))
    assert m.channels.for_device("app", "application.http_status", "https://example.com/")["status"] == "OK"
    m.db.add_rule(
        "explicit 404", "app", "http_status", "https://example.com/", "==", "404", severity="critical"
    )
    save(m, rows("404"))
    assert m.sensors.list(device="app", sensor_type="application.http_status")[0]["status"] == "CRITICAL"
    monkeypatch.setattr(monitor, "saved_check_targets", original)


def test_replay_and_out_of_order_do_not_duplicate_or_overwrite(console):
    m = setup(console)
    at = time.time() - 20
    data = rows()
    save(m, data, at)
    assert counts(m, "sensor_channel_samples") == 2 and counts(m, "sensor_observations") == 4
    save(m, data, at)
    assert counts(m, "sensor_channel_samples") == 2 and counts(m, "sensor_observations") == 4
    save(m, rows("503"), at - 1)
    assert counts(m, "sensor_channel_samples") == 2 and counts(m, "sensor_observations") == 4
    assert (
        m.channels.for_device("app", "application.http_status", "https://example.com/")["values"][
            "status_code"
        ]
        == 200
    )


def test_old_history_is_retained_without_backfill(console):
    m = setup(console)
    m.db.record_result("app", "http", "https://example.com/", "200", 1, observed_at=time.time() - 3600)
    m.sensors.upsert(
        "application.http_status", device="app", resource="https://example.com/", value="200", status="OK"
    )
    before = counts(m, "sensor_observations")
    save(m, rows()[:1])
    assert counts(m, "monitor_results") == 1
    assert counts(m, "sensor_observations") == before + 2
    assert counts(m, "sensor_channel_samples") == 1


def test_stale_removed_and_disabled_services_do_not_stay_current_or_notify(console, monkeypatch):
    m = setup(console)
    save(m, rows("503"))
    assert m.db.list_operational_alerts(state="OPEN")
    now = time.time()
    m.db.conn.execute("UPDATE channel_sensors SET observed_at=?", (now - 86401,))
    m.db.conn.commit()
    assert m.sensors.list(device="app", sensor_type="application.http_status", status="UNKNOWN")
    m.settings["operational_notifications_enabled"] = True
    send = Mock()
    monkeypatch.setattr("netconfig.operational_alerts.mailer.send_mail", send)
    m.alert_lifecycle.process_notifications()
    assert not send.called
    _device(m, "app", "127.0.0.1", device_type="system", monitor_ports="tcp/25")
    assert current(m, "app", "application.http_status", "https://example.com/")["state"] == "paused"


def test_renaming_preserves_bundle_history_sensor_and_active_alert(console):
    m = setup(console)
    save(m, rows("503"))
    item = m.channels.for_device("app", "application.http_status", "https://example.com/")
    ids = {x["sensor_type"]: x["id"] for x in m.sensors.list(device="app")}
    alert = m.db.list_operational_alerts(state="OPEN")[0]
    m.inv.rename("app", "renamed")
    assert (
        m.channels.for_device("renamed", "application.http_status", "https://example.com/")["id"]
        == item["id"]
    )
    assert len(m.channels.history(item["id"])["samples"]) == 1
    assert {x["sensor_type"]: x["id"] for x in m.sensors.list(device="renamed")} == ids
    assert m.db.get_operational_alert(alert["id"])["correlation_key"].startswith(
        "sensor:application.http_status|renamed|"
    )
    monitor.normalize_results(m, m.inv.get("renamed"), rows("503"))
    assert len(m.db.list_operational_alerts(state="OPEN")) == 1
    assert m.db.list_operational_alerts(state="OPEN")[0]["id"] == alert["id"]


def test_site_projection_replay_preserves_original_time_and_channel_budget(console):
    from test_site_collectors import setup as setup_site, sample

    site, cfg = setup_site(console)
    m = console.m
    job = site.assignment(cfg["site"], cfg["token"], cfg["instance"])["jobs"][0]
    at = time.time() - 15
    data = sample(job, 1, at)
    payload = {"generation": cfg["generation"], "samples": [data]}
    site.ingest(cfg["site"], cfg["token"], cfg["instance"], payload)
    item = m.channels.for_device("remote", "service.port_state", "tcp/25")
    assert item["observed_at"] == at and item["observer"] == "site:branch"
    assert m.sensors.list(device="remote")[0]["updated_at"] == at
    assert counts(m, "sensor_channel_samples") == 1
    assert counts(m, "sensor_observations") == 1
    # Crash replay after the raw/normalized writes but before projection clearing.
    projection = {
        job["key"]: {"device": "remote", "at": at, "rows": data["rows"], "token": cfg["generation"] + ":1"}
    }
    m.db.conn.execute(
        "UPDATE site_collectors SET projection=? WHERE site=?", (json.dumps(projection), cfg["site"])
    )
    m.db.conn.commit()
    site.project(cfg["site"])
    assert counts(m, "sensor_channel_samples") == 1 and counts(m, "sensor_observations") == 1
    assert current(m, "remote", "service.port_state", "tcp/25", at + 121)["state"] == "unknown"
    m.inv.rename("remote", "remote-renamed")
    assert m.db.conn.execute("SELECT device FROM site_device_assignments").fetchone()[0] == "remote-renamed"


def test_actual_web_and_api_expose_service_channels_without_device_io(console, monkeypatch):
    m = setup(console)
    save(m, rows())
    monkeypatch.setattr("netconfig.appmon.check_http", lambda *a, **k: pytest.fail("GET must not poll"))
    token = console.session()
    status, _, page = console.request("GET", "/device?name=app", token=token)
    assert status == 200 and "Service monitoring trends" in page and "Response time" in page
    assert "Certificate days remaining" in page and "data-channel-live" in page
    item = m.channels.for_device("app", "application.http_status", "https://example.com/")
    reader = ApiTokens(m.db.conn).create(
        "service-reader", {"analytics:read"}, created_by="test", role="viewer"
    )[1]
    status, _, body = console.request(
        "GET", "/api/v1/sensor-channels/" + item["id"], headers={"Authorization": "Bearer " + reader}
    )
    assert status == 200 and json.loads(body)["values"]["status_code"] == 200
    status, headers, body = console.request("GET", "/service-channel-fragment?name=app", token=token)
    assert status == 200 and headers["Cache-Control"] == "no-store" and "Service monitoring trends" in body


def test_unconfigured_legacy_evidence_keeps_old_contract_without_ghost_channel_targets(console):
    m = setup(console)
    result = {"kind": "port", "target": "tcp/9999", "status": "closed", "value": None}
    monitor.normalize_results(m, m.inv.get("app"), [result])
    assert m.channels.for_device("app", "service.port_state", "tcp/9999") is None
    assert len(m.db.list_operational_alerts(state="OPEN")) == 1
    assert (
        m.db.list_operational_alerts(state="OPEN")[0]["correlation_key"]
        == "sensor:service.port_state|app|tcp/9999"
    )


def test_real_local_http_worker_saves_bundle_and_existing_scalar_channels(console):
    import http.server
    import threading
    from netconfig.monitor_schedule import CheckProcess, jobs_for

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"ok")

        def log_message(self, *args):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    m = console.m
    url = f"http://127.0.0.1:{server.server_port}/"
    _device(m, "actual", "127.0.0.1", device_type="application", monitor_urls=url)
    job = jobs_for(m.inv.get("actual"))[0]
    process = CheckProcess(job)
    try:
        end = time.monotonic() + 10
        while not process.done() and time.monotonic() < end:
            time.sleep(0.05)
        assert process.done()
        MonitorSchedule(m, 60)._save(job, process.result())
        item = m.channels.for_device("actual", "application.http_status", url)
        assert item["values"]["status_code"] == 200 and item["values"]["availability"] == "up"
        assert item["values"]["latency_ms"] >= 0
        assert len(m.sensors.list(device="actual")) == 2
        assert counts(m, "monitor_results") == 1 and counts(m, "sensor_channel_samples") == 1
        assert counts(m, "sensor_observations") == 2
    finally:
        process.stop()
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_service_refresh_does_not_extend_idle_session(console):
    import netconfig.web as web

    m = setup(console)
    save(m, rows())
    token = console.session()
    session = web._SESSIONS[token]
    session["absolute_expires"] = time.time() + 43200
    session["last_seen"] = time.time() - 10
    before = session["last_seen"]
    assert console.request("GET", "/service-channel-fragment?name=app", token=token)[0] == 200
    assert session["last_seen"] == before
    session["last_seen"] = time.time() - 1801
    assert console.request("GET", "/service-channel-fragment?name=app", token=token)[0] == 303


def test_policy_edit_between_site_projection_and_retry_does_not_duplicate_legacy_history(console):
    from test_site_collectors import setup as setup_site, sample

    site, cfg = setup_site(console)
    m = console.m
    job = site.assignment(cfg["site"], cfg["token"], cfg["instance"])["jobs"][0]
    at = time.time() - 5
    data = sample(job, 1, at)
    site.ingest(
        cfg["site"], cfg["token"], cfg["instance"], {"generation": cfg["generation"], "samples": [data]}
    )
    item = m.channels.for_device("remote", "service.port_state", "tcp/25")
    m.channels.save_policy(
        item["id"], item["revision"], "latency_ms", {"latency_ms": {"warning_above": 100}}, "tester"
    )
    projection = {
        job["key"]: {"device": "remote", "at": at, "rows": data["rows"], "token": cfg["generation"] + ":1"}
    }
    m.db.conn.execute(
        "UPDATE site_collectors SET projection=? WHERE site=?", (json.dumps(projection), cfg["site"])
    )
    m.db.conn.commit()
    site.project(cfg["site"])
    assert counts(m, "sensor_channel_samples") == 1 and counts(m, "sensor_observations") == 1
    assert current(m, "remote", "service.port_state", "tcp/25")["state"] == "unknown"


def test_site_rotation_and_release_need_fresh_evidence_from_the_new_owner(console):
    from test_site_collectors import setup as setup_site, sample

    site, cfg = setup_site(console)
    m = console.m
    job = site.assignment(cfg["site"], cfg["token"], cfg["instance"])["jobs"][0]
    site.ingest(
        cfg["site"],
        cfg["token"],
        cfg["instance"],
        {"generation": cfg["generation"], "samples": [sample(job)]},
    )
    assert current(m, "remote", "service.port_state", "tcp/25")["state"] == "up"
    rotated = site.configure("branch", "Branch", ["remote"], "tester")
    assert current(m, "remote", "service.port_state", "tcp/25")["state"] == "unknown"
    instance = "b" * 32
    new_job = site.assignment(rotated["site"], rotated["token"], instance)["jobs"][0]
    site.ingest(
        rotated["site"],
        rotated["token"],
        instance,
        {"generation": rotated["generation"], "samples": [sample(new_job)]},
    )
    assert current(m, "remote", "service.port_state", "tcp/25")["state"] == "up"
    site.release("branch", "tester")
    assert current(m, "remote", "service.port_state", "tcp/25")["state"] == "unknown"
    monitor.normalize_results(
        m, m.inv.get("remote"), [{"kind": "port", "target": "tcp/25", "status": "open", "value": 1}]
    )
    assert current(m, "remote", "service.port_state", "tcp/25")["state"] == "up"


def test_interrupted_first_bad_alias_write_still_creates_one_alert_on_retry(console, monkeypatch):
    m = setup(console)
    data = rows("503")[:1]
    at = time.time() - 2
    original = m.events.record

    def fail_event(*args, **kwargs):
        raise RuntimeError("simulate interruption after current Sensor committed")

    monkeypatch.setattr(m.events, "record", fail_event)
    with pytest.raises(RuntimeError):
        save(m, data, at)
    assert counts(m, "sensor_channel_samples") == 1
    assert counts(m, "sensor_observations") == 1
    monkeypatch.setattr(m.events, "record", original)
    save(m, data, at)
    active = m.db.list_operational_alerts(state="OPEN")
    assert (
        len(active) == 1
        and active[0]["correlation_key"] == "sensor:application.http_status|app|https://example.com/"
    )
    assert counts(m, "sensor_channel_samples") == 1
    assert counts(m, "sensor_observations") == 2  # only the previously unwritten response-time alias
    save(m, data, at)
    assert len(m.db.list_operational_alerts(state="OPEN")) == 1
    assert counts(m, "sensor_observations") == 2


def test_interrupted_recovery_projection_resolves_the_existing_alert_on_retry(console, monkeypatch):
    m = setup(console)
    save(m, rows("503")[:1])
    alert = m.db.list_operational_alerts(state="OPEN")[0]
    original = m.events.record_sensor_transition
    monkeypatch.setattr(
        m.events,
        "record_sensor_transition",
        lambda transition: (_ for _ in ()).throw(RuntimeError("interrupted recovery")),
    )
    data = rows("200")[:1]
    at = time.time()
    with pytest.raises(RuntimeError):
        save(m, data, at)
    assert m.db.get_operational_alert(alert["id"])["state"] == "OPEN"
    monkeypatch.setattr(m.events, "record_sensor_transition", original)
    before = counts(m, "sensor_observations")
    save(m, data, at)
    assert m.db.get_operational_alert(alert["id"])["state"] == "RESOLVED"
    assert counts(m, "sensor_observations") == before


def test_interrupted_escalation_reuses_alert_id_and_restores_critical_severity(console, monkeypatch):
    m = setup(console)
    save(m, rows("404")[:1])
    alert = m.db.list_operational_alerts(state="OPEN")[0]
    assert alert["severity"] == "WARNING"
    original = m.events.record_sensor_transition
    monkeypatch.setattr(
        m.events,
        "record_sensor_transition",
        lambda transition: (_ for _ in ()).throw(RuntimeError("interrupted escalation")),
    )
    data = rows("503")[:1]
    at = time.time()
    with pytest.raises(RuntimeError):
        save(m, data, at)
    monkeypatch.setattr(m.events, "record_sensor_transition", original)
    save(m, data, at)
    active = m.db.list_operational_alerts(state="OPEN")
    assert len(active) == 1 and active[0]["id"] == alert["id"]
    assert active[0]["severity"] == "CRITICAL"


def test_first_fault_event_retains_original_observation_time(console):
    m = setup(console)
    at = time.time() - 20
    save(m, rows("503")[:1], at)
    events = m.db.operational_events(device="app", source_type="sensor_transition")
    assert len(events) == 1
    assert events[0]["observed_at"] == at
