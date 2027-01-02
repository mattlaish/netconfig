"""DSC-10: scheduled rescans of approved ranges, set on the Discovery page, run by the background tick."""
import time

from netconfig import discovery_ranges as ranges, manual_discovery as discovery
from test_dsc01_discovery_ranges import approve, disc  # noqa: F401
from test_web_ux import console  # noqa: F401


def wait_done(m):
    for _ in range(300):
        if discovery.runs(m) and discovery.runs(m)[0]["state"] != "RUNNING":
            return discovery.runs(m)[0]
        time.sleep(0.02)
    raise AssertionError("scan did not finish")


def test_schedule_saved_tick_scans_and_off_stops(disc):  # noqa: F811
    client, seen, _ = disc
    m = client.m
    rid = approve(m, cidr="198.51.100.0/28", excludes=[], max_hosts=16)
    admin, oper = client.session("admin"), client.session("operator")
    form = {"csrf": "ux-csrf", "action": "rescan-settings", "rescan_enabled": "1", f"rescan_{rid}": "6"}
    assert client.request("POST", "/discovery-action", form, token=oper)[0] == 403
    code, _, body = client.request("POST", "/discovery-action", form, token=admin)
    assert code == 200 and "Rescan schedule saved and on" in body
    assert m.settings["discovery_rescan_intervals"] == {str(rid): 6}
    assert client.request("POST", "/discovery-action", dict(form, **{f"rescan_{rid}": "x"}), token=admin)[0] == 400
    code, _, body = client.request("GET", "/discovery", token=admin)
    assert "Scheduled rescans" in body and f'name="rescan_{rid}"' in body and 'value="6"' in body
    result = discovery.run_scheduled_rescan_tick(m)
    assert result["ran"] and result["range_id"] == rid
    run = wait_done(m)
    assert run["state"] == "PENDING_REVIEW" and len(run["results"]) == 14 and run["actor"] == "scheduler"
    assert discovery.run_scheduled_rescan_tick(m)["reason"] == "none_due"        # not due again for 6 hours
    assert discovery.run_scheduled_rescan_tick(m, now=time.time() + 7 * 3600)["ran"]
    wait_done(m)
    client.request("POST", "/discovery-action", {"csrf": "ux-csrf", "action": "rescan-settings", f"rescan_{rid}": "6"},
                   token=admin)
    assert m.settings["discovery_rescan_enabled"] is False
    assert discovery.run_scheduled_rescan_tick(m, now=time.time() + 30 * 3600)["reason"] == "disabled"
    ranges.revoke(m, "admin", rid)
    actions = [r["action"] for r in m.db.conn.execute(
        "SELECT action FROM audit WHERE action='discovery_rescan_schedule' ORDER BY id")]
    assert actions == ["discovery_rescan_schedule", "discovery_rescan_schedule"]


def test_background_pollers_start_and_stop(console, monkeypatch):  # noqa: F811
    import threading
    from netconfig import background_pollers
    monkeypatch.setattr(background_pollers, "RESCAN_INTERVAL", 0.01)
    calls = []
    monkeypatch.setattr(discovery, "run_scheduled_rescan_tick", lambda manager: calls.append(1) or {})
    stop = threading.Event()
    background_pollers.start(console.m, stop)
    for _ in range(200):
        if calls:
            break
        time.sleep(0.01)
    stop.set()
    assert calls, "the rescan loop should tick"
