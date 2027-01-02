"""NET-07 measured hop-by-hop path from this controller, with saved history.

Runs the platform ``tracepath`` utility (unprivileged UDP probes; no shell, no
raw socket), bounded in hops, time and output. This is a measured path from
the controller only; it is kept separate from the saved route simulation and
never feeds it. One trace per device per minute and at most two at a time.
"""
from __future__ import annotations

import ipaddress
import json
import re
import shutil
import subprocess
import threading
import time

from .icmp import target_host

MAX_HOPS = 30
TIMEOUT = 60
MAX_OUTPUT = 64000
KEEP_PER_DEVICE = 50
KEEP_SECONDS = 7 * 86400
COOLDOWN = 60
STALE = TIMEOUT + 60
_SLOTS = threading.BoundedSemaphore(2)
_HOP = re.compile(r"\s*(\d+)\??:\s+(\S+)(?:\s+(\d+(?:\.\d+)?)ms)?(.*)$")


def parse(text):
    """tracepath -n output -> (hops, reached). Hops: [{hop, addresses, rtt_ms}]."""
    hops, reached = {}, False
    for line in str(text or "").splitlines()[:400]:
        m = _HOP.match(line)
        if not m or m.group(2) == "[LOCALHOST]":
            continue
        number, token, rtt, rest = int(m.group(1)), m.group(2), m.group(3), m.group(4) or ""
        if not 1 <= number <= MAX_HOPS:
            continue
        hop = hops.setdefault(number, {"hop": number, "addresses": [], "rtt_ms": None})
        if token == "no" and rest.strip().startswith("reply"):
            continue
        try:
            address = str(ipaddress.ip_address(token))
        except ValueError:
            continue
        if address not in hop["addresses"] and len(hop["addresses"]) < 4:
            hop["addresses"].append(address)
        if rtt is not None:
            value = float(rtt)
            hop["rtt_ms"] = value if hop["rtt_ms"] is None else min(hop["rtt_ms"], value)
        if "reached" in rest:
            reached = True
    return [hops[n] for n in sorted(hops)], reached


def trace(host, *, max_hops=MAX_HOPS, timeout=TIMEOUT):
    """{'hops', 'reached', 'error'} for one bounded tracepath run."""
    target = target_host(host)
    binary = shutil.which("tracepath")
    if not binary:
        return {"hops": [], "reached": False, "error": "tracepath is not installed on this server"}
    family = ["-6"] if ":" in target else []
    try:
        done = subprocess.run([binary, *family, "-n", "-m", str(int(max_hops)), target], capture_output=True,
                              timeout=timeout, text=True, errors="replace", check=False)
    except subprocess.TimeoutExpired as exc:
        text = (exc.stdout or "") if isinstance(exc.stdout, str) else (exc.stdout or b"").decode("utf-8", "replace")
        hops, reached = parse(text[:MAX_OUTPUT])
        return {"hops": hops, "reached": reached, "error": f"stopped after {timeout} s"}
    except OSError as exc:
        return {"hops": [], "reached": False, "error": f"could not run tracepath: {exc.strerror or exc}"}
    hops, reached = parse(done.stdout[:MAX_OUTPUT])
    error = "" if hops else (done.stderr.strip().splitlines() or ["no hops reported"])[-1][:200]
    return {"hops": hops, "reached": reached, "error": error}


def _known_addresses(manager):
    """{address: device} for managed devices and their observed interface addresses."""
    out = {}
    conn = manager.db.conn
    for row in conn.execute("SELECT device, ip_address FROM l3_interface_observations").fetchall():
        try:
            out.setdefault(str(ipaddress.ip_address(row["ip_address"])), row["device"])
        except ValueError:
            continue
    for dev in manager.inv.all():
        try:
            out[str(ipaddress.ip_address(dev["host"]))] = dev["name"]
        except ValueError:
            continue
    return out


def _route(hops):
    return [tuple(h["addresses"]) for h in hops]


def history(manager, device, limit=KEEP_PER_DEVICE):
    rows = manager.db.conn.execute(
        "SELECT * FROM path_traces WHERE device=? ORDER BY started_ts DESC, id DESC LIMIT ?",
        (device, int(limit))).fetchall()
    known = _known_addresses(manager)
    out, now = [], time.time()
    for row in rows:
        item = dict(row)
        item["hops"] = json.loads(item["hops"] or "[]")
        for hop in item["hops"]:
            hop["devices"] = [known[a] for a in hop["addresses"] if a in known]
        item["running"] = item["finished_ts"] is None and now - item["started_ts"] < STALE
        item["interrupted"] = item["finished_ts"] is None and not item["running"]
        out.append(item)
    finished = [i for i in out if i["finished_ts"] is not None and i["hops"]]
    for newer, older in zip(finished, finished[1:], strict=False):
        newer["changed_hops"] = [n + 1 for n, (a, b) in enumerate(
            zip(_route(newer["hops"]) + [()] * 64, _route(older["hops"]) + [()] * 64, strict=False))
            if n < max(len(newer["hops"]), len(older["hops"])) and a != b]
    return out


def _prune(conn, device, now):
    conn.execute("DELETE FROM path_traces WHERE started_ts < ?", (now - KEEP_SECONDS,))
    keep = conn.execute("SELECT id FROM path_traces WHERE device=? ORDER BY started_ts DESC, id DESC LIMIT 1 OFFSET ?",
                        (device, KEEP_PER_DEVICE - 1)).fetchone()
    if keep:
        conn.execute("DELETE FROM path_traces WHERE device=? AND id < ?", (device, keep["id"]))


def start(manager, device, actor, *, runner=None, background=True):
    """Begin one trace; returns its id. Refuses while one is recent or running."""
    dev = manager.inv.get(device)
    if not dev:
        raise ValueError("Unknown device.")
    host = target_host(dev["host"])
    now = time.time()
    with manager.db.conn.transaction():
        last = manager.db.conn.execute(
            "SELECT started_ts, finished_ts FROM path_traces WHERE device=? ORDER BY started_ts DESC LIMIT 1",
            (device,)).fetchone()
        if last and (now - last["started_ts"] < COOLDOWN
                     or (last["finished_ts"] is None and now - last["started_ts"] < STALE)):
            raise ValueError("A path trace for this device ran less than a minute ago or is still running.")
        trace_id = manager.db.conn.execute(
            "INSERT INTO path_traces (device,target,started_ts,finished_ts,reached,hops,actor,error) "
            "VALUES (?,?,?,?,?,?,?,?)", (device, host, now, None, 0, "[]", actor, "")).lastrowid
        _prune(manager.db.conn, device, now)
    manager.db.audit(actor, "path_trace", device, host)
    if not _SLOTS.acquire(blocking=False):
        _finish(manager, trace_id, {"hops": [], "reached": False, "error": "two path traces already running; try again"})
        return trace_id

    runner = runner or trace

    def work():
        try:
            result = runner(host)
        except Exception as exc:     # never leave a row running forever
            result = {"hops": [], "reached": False, "error": f"trace failed: {exc}"[:200]}
        finally:
            _SLOTS.release()
        _finish(manager, trace_id, result)
    if background:
        threading.Thread(target=work, name=f"path-trace-{device}", daemon=True).start()
    else:
        work()
    return trace_id


def _finish(manager, trace_id, result):
    with manager.db.conn.transaction():
        manager.db.conn.execute(
            "UPDATE path_traces SET finished_ts=?, reached=?, hops=?, error=? WHERE id=?",
            (time.time(), 1 if result.get("reached") else 0,
             json.dumps(result.get("hops") or [], separators=(",", ":")), str(result.get("error") or "")[:200],
             trace_id))
