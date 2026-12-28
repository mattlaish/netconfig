"""INV-03: endpoint first/last seen and real moves, separate from the learned path."""
import time

from netconfig import endpoint_history as eh
from test_monitor_resilience import m  # noqa: F401
from test_web_ux import _device, console  # noqa: F401

MAC = "00:11:22:33:44:aa"


def row(status="CANDIDATE", device="acc1", port="Gi1/0/5", ifindex="5", vlan="10", ip="10.0.0.5", fresh=True):
    loc = {"device": device, "ifdescr": port, "ifindex": ifindex, "vlan_id": vlan, "bridge_port": ""}
    obs = [{"device": device, "fresh": fresh}]
    return {"mac": MAC, "ipv4": [ip] if ip else [], "status": status,
            "observed_location": loc if status == "CANDIDATE" else None,
            "candidates": obs if status == "CANDIDATE" else [],
            "transit_observations": obs if status == "TRANSIT_ONLY" else []}


def test_first_last_seen_and_real_move(m):  # noqa: F811
    t = time.time() - 1000
    assert eh.record(m, now=t, rows=[row()]) == (1, 0)
    eh.record(m, now=t + 300, rows=[row()])
    s = eh.sightings(m.db, [MAC])[MAC]
    assert (s["first_seen"], s["last_seen"], s["device"], s["port"], s["last_ip"]) == (t, t + 300, "acc1", "Gi1/0/5", "10.0.0.5")
    assert eh.record(m, now=t + 600, rows=[row(device="acc2", port="Gi2/0/9", ifindex="9")]) == (1, 1)
    move, = eh.recent_moves(m.db, since=0)
    assert (move["from_device"], move["from_port"], move["to_device"], move["to_port"]) == ("acc1", "Gi1/0/5", "acc2", "Gi2/0/9")


def test_learned_path_and_ambiguity_never_move(m):  # noqa: F811
    t = time.time() - 1000
    eh.record(m, now=t, rows=[row()])
    eh.record(m, now=t + 300, rows=[row(status="TRANSIT_ONLY", device="core", port="Te1/1")])
    eh.record(m, now=t + 600, rows=[row(status="AMBIGUOUS")])
    eh.record(m, now=t + 900, rows=[row()])
    s = eh.sightings(m.db, [MAC])[MAC]
    assert eh.recent_moves(m.db, since=0) == [] and s["last_seen"] == t + 900 and s["device"] == "acc1"


def test_stale_observations_are_not_sightings(m):  # noqa: F811
    eh.record(m, now=time.time(), rows=[row(fresh=False)])
    assert eh.sightings(m.db, [MAC]) == {}


def test_retention_and_cap(m, monkeypatch):  # noqa: F811
    old = time.time() - 40 * 86400
    eh.record(m, now=old, rows=[row()])
    eh.record(m, now=old + 10, rows=[row(device="acc2", ifindex="9")])
    eh.record(m, now=time.time(), rows=[])
    assert eh.sightings(m.db, [MAC]) == {} and eh.recent_moves(m.db, since=0) == []
    monkeypatch.setattr(eh, "MAX_SIGHTINGS", 2)
    t = time.time()
    for i in range(4):
        eh.record(m, now=t + i, rows=[dict(row(), mac=f"00:00:00:00:00:0{i}")])
    assert m.db.conn.execute("SELECT COUNT(*) AS n FROM endpoint_sightings").fetchone()["n"] == 2


def test_throttle_and_rename(m, monkeypatch):  # noqa: F811
    calls = []
    monkeypatch.setattr(m, "endpoint_inventory", lambda *a, **k: calls.append(1) or [row()])
    t = time.time()
    assert eh.maybe_record(m, now=t) == (1, 0)
    assert eh.maybe_record(m, now=t + 30) is None and len(calls) == 1
    m._endpoint_history_at = 0.0          # another node: the saved time still throttles
    assert eh.maybe_record(m, now=t + 60) is None
    assert eh.maybe_record(m, now=t + 400) == (1, 0)
    _device(m, "acc1", "192.0.2.5")
    eh.record(m, now=t + 800, rows=[row(device="acc2", ifindex="9")])
    m.inv.rename("acc1", "access-1")
    assert eh.recent_moves(m.db, since=0)[0]["from_device"] == "access-1"


def test_pages(console):  # noqa: F811
    m = console.m
    t = time.time() - 600
    eh.record(m, now=t, rows=[row()])
    eh.record(m, now=t + 300, rows=[row(device="acc2", port="Gi2/0/9", ifindex="9")])
    token = console.session()
    body = console.request("GET", "/endpoints", token=token)[2]
    assert "Endpoint moves · last 24 hours" in body and "Gi2/0/9" in body
    code, _, page = console.request("GET", "/endpoint-moves?mac=" + MAC, token=token)
    assert code == 200 and "current location acc2 Gi2/0/9" in page and "acc1 Gi1/0/5" in page
