"""NET-10 device-page panel: saved BGP/OSPF neighbour sessions (read-only)."""
from html import escape as _e

from .routing_neighbors import is_up
from .web_ui import _fmt_ts


def _duration(text):
    if not str(text).isdigit():
        return ""
    seconds = int(text)
    days, rest = divmod(seconds, 86400)
    hours, rest = divmod(rest, 3600)
    minutes = rest // 60
    return (f"{days}d " if days else "") + f"{hours}h {minutes:02d}m"


def panel(manager, device):
    rows = manager.db.get_routing_neighbors(device)
    if not rows:
        return ('<div class="panel"><h2>Routing neighbors</h2><p class="muted">No BGP or OSPF neighbors '
                'reported over SNMP (BGP4-MIB / OSPF-MIB, IPv4 peers).</p></div>')
    body = ''.join(
        f'<tr><td>{_e(r["protocol"].upper())}</td><td>{_e(r["neighbor"])}</td>'
        f'<td>{_e(("AS " + r["remote_as"]) if r["remote_as"] else r["router_id"])}</td>'
        f'<td><span class="badge {"b-ok" if is_up(r) else ("b-dim" if r["admin_state"] == "stop" else "b-bad")}">'
        f'{_e(r["state"] + (" (admin stop)" if r["admin_state"] == "stop" else ""))}</span></td>'
        f'<td>{_e(_duration(r["established_seconds"]) if is_up(r) else "")}</td>'
        f'<td>{_e(r["transitions"])}</td><td>{_fmt_ts(r["ts"])}</td></tr>'
        for r in rows)
    return ('<div class="panel"><h2>Routing neighbors</h2>'
            '<p class="muted">From the last successful SNMP poll. An alert opens when an Established/Full '
            'neighbor leaves that state or disappears, and resolves when it returns.</p>'
            '<table><tr><th>Protocol</th><th>Neighbor</th><th>AS / router ID</th><th>State</th>'
            '<th>Up for</th><th>Transitions / events</th><th>Observed</th></tr>' + body + '</table></div>')
