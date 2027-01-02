"""SITE-08: Local site health snapshot and deduplicated alert outbox.

Keeps local site status readable while the central console is unreachable and
prevents duplicate notifications when connectivity resumes.
"""
from __future__ import annotations

import hashlib
import html
import sqlite3
import time


OUTBOX_DDL = (
    "CREATE TABLE IF NOT EXISTS site_local_alert_outbox (event_id TEXT PRIMARY KEY, site_id TEXT NOT NULL, "
    "alert_key TEXT NOT NULL, state TEXT NOT NULL, summary TEXT NOT NULL DEFAULT '', created_ts REAL NOT NULL, "
    "synced_ts REAL)"
)
_KEYS = ("event_id", "site_id", "alert_key", "state", "summary", "created_ts")


def _row(r, keys):
    """Row as a dict whether the driver returns tuples, sqlite3.Row or dict rows."""
    return {k: (r[k] if hasattr(r, "keys") else r[i]) for i, k in enumerate(keys)}


class LocalAlertOutbox:
    """SQLite-backed outbox that deduplicates site alert transitions across outages."""

    def __init__(self, conn):
        # NetConfig's own database (SQLite or PostgreSQL) gets this table from the
        # shared schema in db.py. Only a standalone sqlite3 connection (a Site's
        # local store, tests) creates it here.
        self.conn = conn
        if isinstance(conn, sqlite3.Connection):
            conn.execute(OUTBOX_DDL)
            conn.commit()

    @staticmethod
    def _event_id(site_id: str, alert_key: str, state: str, epoch: int) -> str:
        raw = f"{site_id}\x00{alert_key}\x00{state}\x00{int(epoch)}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]

    def record(
        self,
        site_id: str,
        alert_key: str,
        state: str,
        summary: str = "",
        *,
        epoch: int = 0,
        now: float | None = None,
    ) -> tuple[str, bool]:
        """Record an alert transition idempotently.

        Returns ``(event_id, inserted)`` where ``inserted=False`` means this
        exact transition was already recorded and will not notify again.
        """
        eid = self._event_id(str(site_id), str(alert_key), str(state).upper(), int(epoch))
        ts = time.time() if now is None else float(now)
        cur = self.conn.execute(
            """
            INSERT OR IGNORE INTO site_local_alert_outbox
            (event_id, site_id, alert_key, state, summary, created_ts, synced_ts)
            VALUES (?, ?, ?, ?, ?, ?, NULL)
            """,
            (eid, str(site_id), str(alert_key), str(state).upper(), str(summary)[:512], ts),
        )
        self.conn.commit()
        return eid, cur.rowcount == 1

    def pending_for_sync(self, site_id: str | None = None) -> list[dict]:
        """Return unsent alert transitions awaiting central acknowledgement."""
        if site_id is not None:
            rows = self.conn.execute(
                "SELECT event_id, site_id, alert_key, state, summary, created_ts "
                "FROM site_local_alert_outbox WHERE site_id=? AND synced_ts IS NULL "
                "ORDER BY created_ts ASC, event_id ASC",
                (str(site_id),),
            ).fetchall()
        else:
            rows = self.conn.execute(
                "SELECT event_id, site_id, alert_key, state, summary, created_ts "
                "FROM site_local_alert_outbox WHERE synced_ts IS NULL "
                "ORDER BY created_ts ASC, event_id ASC"
            ).fetchall()
        return [_row(r, _KEYS) for r in rows]

    def acknowledge_synced(self, event_ids: list[str], *, now: float | None = None) -> int:
        """Mark events as acknowledged by central so recovery does not replay them."""
        ids = [str(e) for e in event_ids if e]
        if not ids:
            return 0
        ts = time.time() if now is None else float(now)
        placeholders = ",".join("?" for _ in ids)
        cur = self.conn.execute(
            f"UPDATE site_local_alert_outbox SET synced_ts=? "
            f"WHERE synced_ts IS NULL AND event_id IN ({placeholders})",
            (ts, *ids),
        )
        self.conn.commit()
        return cur.rowcount

    def export_unsent_batch(self, site_id: str | None = None, *, limit: int = 100) -> list[dict]:
        """Return a capped FIFO batch of unsent transitions for central sync."""
        cap = max(1, min(int(limit), 1000))
        if site_id is not None:
            rows = self.conn.execute(
                "SELECT event_id, site_id, alert_key, state, summary, created_ts "
                "FROM site_local_alert_outbox WHERE site_id=? AND synced_ts IS NULL "
                "ORDER BY created_ts ASC, event_id ASC LIMIT ?",
                (str(site_id), cap),
            ).fetchall()
        else:
            rows = self.conn.execute(
                "SELECT event_id, site_id, alert_key, state, summary, created_ts "
                "FROM site_local_alert_outbox WHERE synced_ts IS NULL "
                "ORDER BY created_ts ASC, event_id ASC LIMIT ?",
                (cap,),
            ).fetchall()
        return [_row(r, _KEYS) for r in rows]

    def sync_status_summary(self, site_id: str | None = None) -> dict:
        """Summarize pending vs. synced counts and oldest unsent timestamp."""
        if site_id is not None:
            rows = self.conn.execute(
                "SELECT synced_ts, created_ts FROM site_local_alert_outbox WHERE site_id=?",
                (str(site_id),),
            ).fetchall()
        else:
            rows = self.conn.execute(
                "SELECT synced_ts, created_ts FROM site_local_alert_outbox"
            ).fetchall()
        pending_ts = []
        synced = 0
        for r in rows:
            d = _row(r, ("synced_ts", "created_ts"))
            if d["synced_ts"] is None:
                pending_ts.append(float(d["created_ts"]))
            else:
                synced += 1
        return {
            "site_id": str(site_id) if site_id is not None else "all",
            "pending_count": len(pending_ts),
            "synced_count": synced,
            "oldest_pending_ts": min(pending_ts) if pending_ts else None,
        }


def build_local_status(
    site_id: str,
    checks: list[dict],
    *,
    central_reachable: bool,
    pending_alerts: int = 0,
    now: float | None = None,
) -> dict:
    """Build a self-contained local health snapshot usable during central outage."""
    ts = time.time() if now is None else float(now)
    normalized = []
    degraded = 0
    for chk in checks or []:
        status = str(chk.get("status") or "UNKNOWN").upper()
        if status not in {"OK", "UP"}:
            degraded += 1
        normalized.append({
            "name": str(chk.get("name") or ""),
            "status": status,
            "detail": str(chk.get("detail") or "")[:240],
        })
    overall = "OK" if normalized and degraded == 0 else ("DEGRADED" if normalized else "UNKNOWN")
    return {
        "site_id": str(site_id),
        "generated_ts": ts,
        "central_link": "CONNECTED" if central_reachable else "UNREACHABLE",
        "overall_status": overall,
        "check_count": len(normalized),
        "degraded_count": degraded,
        "pending_alert_sync": max(0, int(pending_alerts)),
        "checks": normalized,
    }


def render_local_status_html(snapshot: dict) -> str:
    """Render an escaped, standalone HTML fragment for local site status display."""
    sid = html.escape(str(snapshot.get("site_id") or ""))
    overall = html.escape(str(snapshot.get("overall_status") or "UNKNOWN"))
    central = html.escape(str(snapshot.get("central_link") or "UNREACHABLE"))
    pending = int(snapshot.get("pending_alert_sync") or 0)
    rows = "".join(
        f'<tr><td>{html.escape(c["name"])}</td>'
        f'<td>{html.escape(c["status"])}</td>'
        f'<td>{html.escape(c["detail"])}</td></tr>'
        for c in (snapshot.get("checks") or [])
    )
    return (
        f'<section class="site-local-status" data-site="{sid}">'
        f'<h2>Site {sid} — {overall}</h2>'
        f'<p>Central link: <strong>{central}</strong> · Pending alert sync: {pending}</p>'
        f'<table><thead><tr><th>Check</th><th>Status</th><th>Detail</th></tr></thead>'
        f'<tbody>{rows}</tbody></table>'
        f'</section>'
    )
