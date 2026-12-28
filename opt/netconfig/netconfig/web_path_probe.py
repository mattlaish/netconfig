"""NET-07 device-page panel: measured path from this controller, with history."""
from html import escape as _e
import urllib.parse

from .path_probe import history, start
from .users import can
from .web_ui import _fmt_ts


def _rtt(value):
    return "" if value is None else f"{value:.1f} ms"


def _hops_table(item):
    rows = ''.join(
        f'<tr><td>{h["hop"]}</td><td>{_e(", ".join(h["addresses"]) or "no reply")}</td>'
        f'<td>{_e(", ".join(h.get("devices") or []))}</td><td>{_rtt(h["rtt_ms"])}</td></tr>'
        for h in item["hops"])
    return ('<table><tr><th>Hop</th><th>Address(es)</th><th>Managed device</th><th>Best RTT</th></tr>'
            + rows + '</table>') if rows else ''


def _state(item):
    if item["running"]:
        return "running…"
    if item["interrupted"]:
        return "interrupted"
    if item["error"] and not item["hops"]:
        return "failed: " + item["error"]
    text = ("reached" if item["reached"] else "not reached") + f' in {len(item["hops"])} hop(s)'
    if item.get("changed_hops"):
        text += " · path changed at hop " + ", ".join(map(str, item["changed_hops"][:5]))
    return text + (f' ({item["error"]})' if item["error"] else "")


def panel(handler, manager, device, sess):
    if getattr(manager.db, "conn", None) is None:   # minimal page-rendering stand-ins
        return ""
    items = history(manager, device, limit=10)
    button = ''
    if can(sess.get("role"), "collect"):
        button = (f'<form method=post action="/path-trace" style="display:inline">{handler._csrf_field()}'
                  f'<input type=hidden name=name value="{_e(device)}"><button class=ghost>Trace path now</button></form>')
    refresh = '<meta http-equiv="refresh" content="5">' if items and items[0]["running"] else ''
    latest = items[0] if items else None
    body = (f'<p>Latest: {_e(_state(latest))} · {_fmt_ts(latest["started_ts"])}</p>' + _hops_table(latest)) if latest else \
        '<p class="muted">No path traced yet.</p>'
    older = ''.join(f'<li>{_fmt_ts(i["started_ts"])} — {_e(_state(i))} · by {_e(i["actor"])}</li>' for i in items[1:])
    return (f'<div class="panel">{refresh}<h2>Measured path from this controller</h2>'
            '<p class="muted">Hop-by-hop tracepath from this server (unprivileged UDP probes, up to 30 hops, 60 s). '
            'A measurement only: it is separate from the saved route simulation and never changes it. '
            'One trace per device per minute.</p>'
            + button + body + (f'<details><summary>Earlier traces</summary><ul>{older}</ul></details>' if older else '')
            + '</div>')


def post(handler, form, sess):
    name = (form.get("name") or [""])[0].strip()
    back = "/device?name=" + urllib.parse.quote(name, safe="") + "#tab-monitoring"
    if not can(sess.get("role"), "collect"):
        return handler._send(handler._page("Path trace", '<div class="err">Not permitted.</div>', sess), 403)
    try:
        start(handler.manager, name, sess["username"])
    except ValueError as exc:
        return handler._send(handler._page("Path trace", f'<div class="err">{_e(str(exc))}</div>'
                                           f'<p><a href="{_e(back)}">Back to device</a></p>', sess), 409)
    return handler._redirect(back)
