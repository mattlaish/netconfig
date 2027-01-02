"""NET-09 Web UI: Wireless AP, radio, client observations, and roaming events."""
from __future__ import annotations

import sqlite3

from html import escape as _e
import time

from . import wireless_inventory as wi


def _ensure_table(conn):
    # NetConfig's own database (SQLite or PostgreSQL) gets this table from the
    # shared schema in db.py; only a standalone sqlite3 connection creates it here.
    if not isinstance(conn, sqlite3.Connection):
        return
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS wireless_observations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_kind TEXT NOT NULL,
            controller TEXT NOT NULL,
            source_ref TEXT NOT NULL,
            ap_name TEXT NOT NULL,
            band TEXT NOT NULL DEFAULT '',
            channel INTEGER,
            tx_power_dbm INTEGER,
            client_mac TEXT NOT NULL DEFAULT '',
            ssid TEXT NOT NULL DEFAULT '',
            rssi_dbm INTEGER,
            observed_ts REAL NOT NULL
        )
        """
    )
    conn.commit()


def _list_observations(conn, limit: int = 200) -> list[dict]:
    _ensure_table(conn)
    rows = conn.execute(
        "SELECT source_kind, controller, source_ref, ap_name, band, channel, "
        "tx_power_dbm, client_mac, ssid, rssi_dbm, observed_ts "
        "FROM wireless_observations ORDER BY observed_ts DESC, id DESC LIMIT ?",
        (int(limit),),
    ).fetchall()
    keys = (
        "source_kind", "controller", "source_ref", "ap_name", "band", "channel",
        "tx_power_dbm", "client_mac", "ssid", "rssi_dbm", "observed_ts",
    )
    return [{k: (r[k] if hasattr(r, "keys") else r[i]) for i, k in enumerate(keys)} for r in rows]


def _compute_roaming(obs: list[dict]) -> list[dict]:
    # Group client observations in chronological order and compare consecutive APs.
    by_mac: dict[str, list[dict]] = {}
    for row in reversed(obs):
        if row.get("client_mac"):
            by_mac.setdefault(row["client_mac"], []).append(row)
    events: list[dict] = []
    for _mac, seq in by_mac.items():
        for prev, cur in zip(seq, seq[1:], strict=False):
            events.extend(wi.detect_roaming_events([prev], [cur]))
    events.sort(key=lambda e: (e["observed_ts"], e["client_mac"]), reverse=True)
    return events


def page(handler, query, sess, *, flash="", error="", status=200):
    from .web import _can

    conn = handler.manager.db.conn
    obs = _list_observations(conn)
    roaming = _compute_roaming(obs)
    can_manage = _can(sess["role"], "manage_devices")

    note = ""
    if flash:
        note += f'<div class="flash">{_e(flash)}</div>'
    if error:
        note += f'<div class="err">{_e(error)}</div>'

    form_html = ""
    if can_manage:
        csrf = handler._csrf_field()
        src_opts = "".join(
            f'<option value="{s}">{_e(s)}</option>' for s in sorted(wi.VALID_SOURCES)
        )
        form_html = (
            '<div class="panel"><h3>Record wireless observation</h3>'
            '<p class="muted">Live controller polling is not connected yet; records entered here require an explicit controller and source reference.</p>'
            f'<form method=post action="/wireless">{csrf}'
            '<div class="row">'
            f'<div style="flex:0"><label>Source</label><select name=source_kind>{src_opts}</select></div>'
            '<div><label>Controller</label><input name=controller required maxlength=128 placeholder="eh-wlc1"></div>'
            '<div><label>Source ref</label><input name=source_ref required maxlength=255 placeholder="api:/clients/1"></div>'
            '<div><label>AP name</label><input name=ap_name required maxlength=128 placeholder="eh-ap-2f-01"></div>'
            '</div>'
            '<div class="row">'
            '<div style="flex:0"><label>Band</label><input name=band maxlength=32 placeholder="5GHz"></div>'
            '<div style="flex:0"><label>Channel</label><input name=channel type=number min=1 max=233></div>'
            '<div style="flex:0"><label>Client MAC</label><input name=client_mac maxlength=32 placeholder="aa:bb:cc:dd:ee:01"></div>'
            '<div><label>SSID</label><input name=ssid maxlength=64 placeholder="EH-STAFF"></div>'
            '<div style="flex:0"><label>RSSI (dBm)</label><input name=rssi_dbm type=number min=-120 max=0></div>'
            '</div>'
            '<button>Save observation</button></form></div>'
        )

    obs_rows = "".join(
        f'<tr><td><span class="badge b-dim">{_e(r["source_kind"])}</span></td>'
        f'<td>{_e(r["controller"])}</td>'
        f'<td>{_e(r["ap_name"])}</td>'
        f'<td>{_e(r["band"] or "—")}</td>'
        f'<td>{_e("" if r["channel"] is None else str(r["channel"]))}</td>'
        f'<td><code>{_e(r["client_mac"] or "—")}</code></td>'
        f'<td>{_e(r["ssid"] or "—")}</td>'
        f'<td>{_e("" if r["rssi_dbm"] is None else str(r["rssi_dbm"]))}</td>'
        f'<td><code>{_e(r["source_ref"])}</code></td></tr>'
        for r in obs
    ) or '<tr><td colspan=9 class="muted">No wireless observations recorded yet.</td></tr>'

    roam_rows = "".join(
        f'<tr><td><code>{_e(e["client_mac"])}</code></td>'
        f'<td>{_e(e["from_ap"])} → {_e(e["to_ap"])}</td>'
        f'<td>{_e(e["from_controller"])} → {_e(e["to_controller"])}</td>'
        f'<td>{_e(e["ssid"] or "—")}</td>'
        f'<td><code>{_e(e["from_source_ref"])}</code> → <code>{_e(e["to_source_ref"])}</code></td></tr>'
        for e in roaming
    ) or '<tr><td colspan=5 class="muted">No roaming transitions detected yet.</td></tr>'

    body = (
        '<div class="panel"><h2>Wireless AP, radio &amp; clients</h2>'
        '<p class="muted">Shows controller, AP, radio, and client records together with their reported source references. Roaming events are only computed from named AP transitions with valid source labels.</p></div>'
        + note
        + form_html
        + '<div class="panel"><h3>Roaming events</h3>'
        '<table><thead><tr><th>Client MAC</th><th>AP transition</th><th>Controller</th><th>SSID</th><th>Source refs</th></tr></thead>'
        f'<tbody>{roam_rows}</tbody></table></div>'
        + '<div class="panel"><h3>Recent observations</h3>'
        '<table><thead><tr><th>Source</th><th>Controller</th><th>AP</th><th>Band</th><th>Ch</th><th>Client MAC</th><th>SSID</th><th>RSSI</th><th>Source ref</th></tr></thead>'
        f'<tbody>{obs_rows}</tbody></table></div>'
    )
    return handler._send(handler._page("Wireless", body, sess), status)


def action(handler, form, sess):
    from .web import _can

    if not _can(sess["role"], "manage_devices"):
        return handler._send(handler._page("Wireless", '<div class="err">Not permitted.</div>', sess), 403)
    def g(k):
        return (form.get(k) or [""])[0].strip()
    try:
        try:
            ch = int(g("channel")) if g("channel") else None
            rssi = int(g("rssi_dbm")) if g("rssi_dbm") else None
        except ValueError:
            raise ValueError("Channel and RSSI must be whole numbers.") from None
        obs = wi.normalize_wireless_observation(
            source_kind=g("source_kind"),
            controller=g("controller"),
            source_ref=g("source_ref"),
            ap_name=g("ap_name"),
            band=g("band"),
            channel=ch,
            client_mac=g("client_mac"),
            ssid=g("ssid"),
            rssi_dbm=rssi,
            observed_ts=time.time(),
        )
    except ValueError as exc:
        return page(handler, {}, sess, error=str(exc), status=400)

    conn = handler.manager.db.conn
    _ensure_table(conn)
    conn.execute(
        "INSERT INTO wireless_observations "
        "(source_kind, controller, source_ref, ap_name, band, channel, tx_power_dbm, client_mac, ssid, rssi_dbm, observed_ts) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            obs["source_kind"], obs["controller"], obs["source_ref"], obs["ap_name"],
            obs["band"], obs["channel"], obs["tx_power_dbm"], obs["client_mac"],
            obs["ssid"], obs["rssi_dbm"], obs["observed_ts"],
        ),
    )
    conn.commit()
    handler.manager.db.audit(
        sess["username"],
        "wireless_observation_add",
        obs["ap_name"],
        f"source={obs['source_kind']};controller={obs['controller']}",
    )
    return page(handler, {}, sess, flash=f"Saved observation for {obs['ap_name']}.")
