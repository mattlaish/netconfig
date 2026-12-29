"""DSC-05: candidate eligibility classification, shared-MAC exclusion, and stale review refusal."""
import json
import time

import pytest

from netconfig import manual_discovery as discovery


def _obs(host, state="RESPONDED", *, arp=(), conflict=False, truncated=False, ts=None):
    return {
        "host": host,
        "state": state,
        "observed_at": time.time() if ts is None else ts,
        "hints": {"arp": list(arp), "conflict": conflict, "hints_truncated": truncated},
    }


def test_candidate_status_and_eligible_hosts():
    now = time.time()
    run = {
        "results": [
            _obs("192.0.2.10", "RESPONDED", arp=[{"mac": "00:11:22:33:44:55"}], ts=now),
            _obs("192.0.2.11", "ALREADY_MANAGED", ts=now),
            _obs("192.0.2.12", "NO_ICMP_REPLY", arp=[], ts=now),
            _obs("192.0.2.13", "NO_ICMP_REPLY", arp=[{"mac": "00:11:22:33:44:66"}], ts=now),
            _obs("192.0.2.14", "RESPONDED", conflict=True, ts=now),
            _obs("192.0.2.15", "RESPONDED", ts=now - 601),
            # Shared MAC between .16 and .17 should exclude both from eligible_hosts
            _obs("192.0.2.16", "RESPONDED", arp=[{"mac": "aa:bb:cc:dd:ee:01"}], ts=now),
            _obs("192.0.2.17", "RESPONDED", arp=[{"mac": "aa:bb:cc:dd:ee:01"}], ts=now),
        ]
    }
    statuses = {r["host"]: discovery.candidate_status(r, now) for r in run["results"]}
    assert statuses["192.0.2.10"] == "eligible"
    assert statuses["192.0.2.11"] == "already_managed"
    assert statuses["192.0.2.12"] == "no_evidence"
    assert statuses["192.0.2.13"] == "eligible"
    assert statuses["192.0.2.14"] == "conflict"
    assert statuses["192.0.2.15"] == "expired"
    assert discovery.eligible_hosts(run, now) == ["192.0.2.10", "192.0.2.13"]


def test_review_rejects_expired_run(tmp_path):
    from netconfig.db import Database
    import types

    db = Database(str(tmp_path / "disc.db"))
    try:
        m = types.SimpleNamespace(db=db, settings={"optional_discovery_enrollment": True})
        old_ts = time.time() - 700
        db.conn.execute(
            "INSERT INTO manual_discovery_runs (id, created, completed, state, actor, plan_json, results_json) "
            "VALUES (?, ?, ?, 'PENDING_REVIEW', 'admin', '{}', ?)",
            ("stale-run", old_ts - 5, old_ts, json.dumps([])),
        )
        db.conn.commit()
        with pytest.raises(ValueError, match="older than ten minutes"):
            discovery.review(m, "stale-run", "admin")
        row = db.conn.execute("SELECT state FROM manual_discovery_runs WHERE id='stale-run'").fetchone()
        assert row["state"] == "PENDING_REVIEW"
    finally:
        db.close()


def test_diff_runs_new_disappeared_and_managed():
    now = time.time()
    prev = {
        "id": "r1",
        "state": "REVIEWED",
        "plan": {"scopes": ["192.0.2.0/29"], "hosts": ["192.0.2.1", "192.0.2.2", "192.0.2.3"]},
        "results": [
            _obs("192.0.2.1", "RESPONDED", ts=now - 300),
            _obs("192.0.2.2", "RESPONDED", ts=now - 300),
            _obs("192.0.2.3", "NO_ICMP_REPLY", ts=now - 300),
        ],
    }
    curr = {
        "id": "r2",
        "state": "PENDING_REVIEW",
        "plan": {"scopes": ["192.0.2.0/29"], "hosts": ["192.0.2.1", "192.0.2.2", "192.0.2.3"]},
        "results": [
            _obs("192.0.2.1", "ALREADY_MANAGED", ts=now),
            _obs("192.0.2.2", "NO_ICMP_REPLY", ts=now),
            _obs("192.0.2.3", "RESPONDED", ts=now),
        ],
    }
    d = discovery.diff_runs(prev, curr)
    assert d == {
        "new": ["192.0.2.3"],
        "disappeared": ["192.0.2.2"],
        "still_present": [],
        "already_managed": ["192.0.2.1"],
    }


def test_pending_queue_groups_by_scope(tmp_path):
    from netconfig.db import Database
    import types

    db = Database(str(tmp_path / "pq.db"))
    try:
        m = types.SimpleNamespace(db=db, settings={"optional_discovery_enrollment": True})
        now = time.time()
        plan = json.dumps({"scopes": ["192.0.2.0/30"], "hosts": ["192.0.2.1", "192.0.2.2"]})
        r1 = json.dumps([_obs("192.0.2.1", "RESPONDED", ts=now - 200), _obs("192.0.2.2", "NO_ICMP_REPLY", ts=now - 200)])
        r2 = json.dumps([_obs("192.0.2.1", "NO_ICMP_REPLY", ts=now - 20), _obs("192.0.2.2", "RESPONDED", ts=now - 20)])
        db.conn.execute(
            "INSERT INTO manual_discovery_runs (id, created, completed, state, actor, plan_json, results_json) "
            "VALUES ('r1', ?, ?, 'REVIEWED', 'admin', ?, ?)", (now - 205, now - 200, plan, r1)
        )
        db.conn.execute(
            "INSERT INTO manual_discovery_runs (id, created, completed, state, actor, plan_json, results_json) "
            "VALUES ('r2', ?, ?, 'PENDING_REVIEW', 'admin', ?, ?)", (now - 25, now - 20, plan, r2)
        )
        db.conn.commit()
        pq = discovery.pending_queue(m, now=now)
        assert pq["pending_runs"] == 2
        assert pq["stale_runs"] == 0
        assert pq["new_count"] == 1
        assert pq["disappeared_count"] == 1
        assert pq["items"][0]["new"] == ["192.0.2.2"]
        assert pq["items"][0]["disappeared"] == ["192.0.2.1"]
    finally:
        db.close()
