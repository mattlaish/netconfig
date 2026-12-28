"""NET-07 measured path: tracepath parsing, bounded runs, history and change detection."""
import shutil
import subprocess
import time

import pytest

from netconfig import path_probe
from test_web_ux import _device, console  # noqa: F401

TWO_HOPS = """ 1?: [LOCALHOST]                      pmtu 1500
 1:  192.0.2.1                                             0.338ms
 1:  192.0.2.1                                             0.339ms
 2:  no reply
 3:  198.51.100.7                                          4.120ms asymm  4
 3:  198.51.100.8                                          3.900ms
 4:  203.0.113.9                                           9.500ms reached
     Resume: pmtu 1500 hops 4 back 4
"""


def test_parse_hops_ecmp_no_reply_and_reached():
    hops, reached = path_probe.parse(TWO_HOPS)
    assert reached
    assert hops == [{"hop": 1, "addresses": ["192.0.2.1"], "rtt_ms": 0.338},
                    {"hop": 2, "addresses": [], "rtt_ms": None},
                    {"hop": 3, "addresses": ["198.51.100.7", "198.51.100.8"], "rtt_ms": 3.9},
                    {"hop": 4, "addresses": ["203.0.113.9"], "rtt_ms": 9.5}]
    hops, reached = path_probe.parse(" 1:  192.0.2.1   1.0ms\n 2:  no reply\n     Too many hops: pmtu 1500\n")
    assert not reached and [h["hop"] for h in hops] == [1, 2]
    assert path_probe.parse(" 1:  ; rm -rf /   1.0ms\n 99:  192.0.2.1  1.0ms\n") == ([{"hop": 1, "addresses": [], "rtt_ms": None}], False)


@pytest.mark.skipif(not shutil.which("tracepath"), reason="tracepath not installed")
def test_real_tracepath_to_localhost():
    result = path_probe.trace("127.0.0.1", max_hops=3, timeout=20)
    assert result["reached"] and result["hops"][-1]["addresses"] == ["127.0.0.1"], result


def test_trace_refuses_bad_targets_and_reports_timeouts(monkeypatch):
    with pytest.raises(ValueError):
        path_probe.trace("-n 1.2.3.4")
    monkeypatch.setattr(path_probe.shutil, "which", lambda name: "/usr/bin/tracepath")

    def slow(*a, **k):
        raise subprocess.TimeoutExpired(a[0], 1, output=" 1:  192.0.2.1   1.0ms\n")
    monkeypatch.setattr(path_probe.subprocess, "run", slow)
    result = path_probe.trace("192.0.2.50", timeout=1)
    assert result["hops"][0]["addresses"] == ["192.0.2.1"] and "stopped after" in result["error"]
    monkeypatch.setattr(path_probe.shutil, "which", lambda name: None)
    assert "not installed" in path_probe.trace("192.0.2.50")["error"]


def runner(*paths):
    queue = list(paths)
    return lambda host: {"hops": queue.pop(0), "reached": True, "error": ""}


def hop(n, *addresses):
    return {"hop": n, "addresses": list(addresses), "rtt_ms": 1.0}


def test_history_names_managed_hops_flags_changes_and_cools_down(console, monkeypatch):
    m = console.m
    _device(m, "edge", "192.0.2.1")
    _device(m, "srv", "203.0.113.9")
    clock = [1_800_000_000.0]
    monkeypatch.setattr(path_probe.time, "time", lambda: clock[0])
    run = runner([hop(1, "192.0.2.1"), hop(2, "198.51.100.7"), hop(3, "203.0.113.9")],
                 [hop(1, "192.0.2.1"), hop(2, "198.51.100.99"), hop(3, "203.0.113.9")])
    path_probe.start(m, "srv", "tester", runner=run, background=False)
    with pytest.raises(ValueError, match="less than a minute"):
        path_probe.start(m, "srv", "tester", runner=run, background=False)
    clock[0] += 61
    path_probe.start(m, "srv", "tester", runner=run, background=False)
    latest, older = path_probe.history(m, "srv")
    assert latest["reached"] == 1 and latest["changed_hops"] == [2] and "changed_hops" not in older
    assert latest["hops"][0]["devices"] == ["edge"] and latest["hops"][2]["devices"] == ["srv"]
    assert m.db.conn.execute("SELECT COUNT(*) AS n FROM audit WHERE action='path_trace'").fetchone()["n"] == 2


def test_history_is_bounded_and_interrupted_runs_are_shown(console, monkeypatch):
    m = console.m
    _device(m, "srv", "203.0.113.9")
    clock = [1_800_000_000.0]
    monkeypatch.setattr(path_probe.time, "time", lambda: clock[0])
    for _ in range(path_probe.KEEP_PER_DEVICE + 5):
        path_probe.start(m, "srv", "t", runner=lambda h: {"hops": [hop(1, "203.0.113.9")], "reached": True, "error": ""},
                         background=False)
        clock[0] += 61
    assert m.db.conn.execute("SELECT COUNT(*) AS n FROM path_traces").fetchone()["n"] == path_probe.KEEP_PER_DEVICE
    clock[0] += path_probe.KEEP_SECONDS
    m.db.conn.execute("INSERT INTO path_traces (device,target,started_ts,hops) VALUES ('srv','203.0.113.9',?,'[]')",
                      (clock[0] - 500,))
    m.db.conn.commit()
    assert path_probe.history(m, "srv", limit=1)[0]["interrupted"]
    path_probe.start(m, "srv", "t", runner=lambda h: {"hops": [], "reached": False, "error": "x"}, background=False)
    assert m.db.conn.execute("SELECT COUNT(*) AS n FROM path_traces").fetchone()["n"] == 2   # old ones aged out


def test_failed_runner_never_leaves_a_running_row(console):
    m = console.m
    _device(m, "srv", "203.0.113.9")

    def boom(host):
        raise RuntimeError("kaput")
    path_probe.start(m, "srv", "t", runner=boom, background=False)
    item = path_probe.history(m, "srv")[0]
    assert item["finished_ts"] is not None and "kaput" in item["error"]


def test_web_button_permissions_and_redirect(console, monkeypatch):
    m = console.m
    _device(m, "srv", "203.0.113.9")
    monkeypatch.setattr(path_probe, "trace", lambda host: {"hops": [hop(1, "203.0.113.9")], "reached": True, "error": ""})
    viewer = console.session("viewer")
    body = console.request("GET", "/device?name=srv", token=viewer)[2]
    assert "Measured path from this controller" in body and "Trace path now" not in body
    assert console.request("POST", "/path-trace", {"csrf": "ux-csrf", "name": "srv"}, token=viewer)[0] == 403
    operator = console.session("operator")
    status, headers, _ = console.request("POST", "/path-trace", {"csrf": "ux-csrf", "name": "srv"}, token=operator)
    assert status == 303 and headers["Location"].endswith("#tab-monitoring")
    for _ in range(50):
        if path_probe.history(m, "srv")[0]["finished_ts"]:
            break
        time.sleep(.05)
    body = console.request("GET", "/device?name=srv", token=operator)[2]
    assert "reached in 1 hop(s)" in body and "Trace path now" in body
    assert console.request("POST", "/path-trace", {"csrf": "ux-csrf", "name": "srv"}, token=operator)[0] == 409
    m.inv.delete("srv")
    assert m.db.conn.execute("SELECT COUNT(*) AS n FROM path_traces").fetchone()["n"] == 0
