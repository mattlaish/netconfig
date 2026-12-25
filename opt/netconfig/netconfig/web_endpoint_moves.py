"""INV-03 endpoint moves: a MAC that left one direct switch port for another."""
import urllib.parse
from html import escape as _e

from . import endpoint_history as eh
from .web_ui import _fmt_ts


def _table(rows):
    body = "".join(
        f'<tr><td>{_fmt_ts(r["ts"])}</td><td><a href="/endpoints?{_e(urllib.parse.urlencode({"q": r["mac"]}))}">'
        f'<code>{_e(r["mac"])}</code></a></td><td>{_e(r["from_device"])} {_e(r["from_port"])}</td>'
        f'<td>{_e(r["to_device"])} {_e(r["to_port"])}</td><td>{_e(r["vlan"] or "—")}</td></tr>' for r in rows)
    return ('<table><tr><th>When</th><th>MAC</th><th>From</th><th>To</th><th>VLAN</th></tr>'
            + (body or '<tr><td colspan=5 class=muted>No moves recorded.</td></tr>') + '</table>')


NOTE = ('A move is recorded only when a MAC seen on exactly one direct switch port is next seen on a '
        'different direct port. MACs learned along trunks, uplinks or neighbour-facing ports are the path, '
        'not a location, and never count as a move. History is kept 30 days.')


def panel(manager, now):
    if getattr(manager.db, "conn", None) is None:
        return ""
    rows = eh.recent_moves(manager.db, since=now - 86400, limit=20)
    return ('<div class="panel"><h2>Endpoint moves · last 24 hours</h2>'
            f'<p class="muted">{_e(NOTE)} <a href="/endpoint-moves">All moves (30 days)</a></p>' + _table(rows) + '</div>')


def page(handler, query, sess):
    import time
    mac = (query.get("mac") or [""])[0].strip().lower()[:64]
    rows = eh.recent_moves(handler.manager.db, since=time.time() - eh.RETENTION, limit=500, mac=mac or None)
    sight = eh.sightings(handler.manager.db, [mac]).get(mac) if mac else None
    head = ""
    if sight:
        head = (f'<p>First seen {_fmt_ts(sight["first_seen"])} · last seen {_fmt_ts(sight["last_seen"])}'
                + (f' · current location {_e(sight["device"])} {_e(sight["port"])}' if sight["device"] else '')
                + (f' · last IP {_e(sight["last_ip"])}' if sight["last_ip"] else '') + '</p>')
    title = f"Moves for {mac}" if mac else "Endpoint moves · 30 days"
    inner = (f'<div class="panel"><h2>{_e(title)}</h2>{head}<p class="muted">{_e(NOTE)}</p>'
             + _table(rows) + '<p><a href="/endpoints">Back to endpoints</a></p></div>')
    return handler._send(handler._page("Endpoint moves", inner, sess))
