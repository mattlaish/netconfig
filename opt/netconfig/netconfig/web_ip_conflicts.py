"""INV-05 IP conflicts page: addresses whose MAC keeps alternating in ARP."""
import urllib.parse
from html import escape as _e

from . import ip_conflicts
from .web_ui import _fmt_ts

_BADGE = {"conflict": "b-bad", "suspected": "b-chg", "redundancy": "b-dim", "changed": "b-dim"}


def _interface_names(db, rows):
    names = {}
    for r in rows:
        for ifindex in r["ifindexes"]:
            key = (r["device"], ifindex)
            if key in names:
                continue
            row = db.conn.execute("SELECT ifname, ifdescr FROM topology_interface_identity WHERE device=? AND ifindex=?",
                                  key).fetchone()
            names[key] = (row["ifname"] or row["ifdescr"]) if row else f"ifIndex {ifindex}"
    return names


def _locations(manager, mac):
    """Switch-port candidate for a MAC from the existing endpoint evidence."""
    try:
        rows = manager.endpoint_inventory(query=mac)
    except Exception:
        return ""
    for r in rows:
        if ip_conflicts.normalize_mac(r.get("mac")) != mac:
            continue
        att = r.get("attachment") or r.get("observed_location") or {}
        if att:
            port = att.get("ifdescr") or (f'if{att.get("ifindex")}' if att.get("ifindex") else att.get("bridge_port", ""))
            return f'{att.get("device", "")} {port}'.strip()
    return ""


def rows_html(manager, rows, *, locate=True):
    names = _interface_names(manager.db, rows)
    out = []
    for r in rows:
        iface = ", ".join(names.get((r["device"], i), i) for i in r["ifindexes"]) or "—"
        macs = []
        for m in r["macs"]:
            where = _locations(manager, m["mac"]) if locate and r["kind"] in ("conflict", "suspected") else ""
            macs.append(f'<code>{_e(m["mac"])}</code> <span class="muted">{m["polls"]} polls · '
                        f'{_fmt_ts(m["first_seen"])} – {_fmt_ts(m["last_seen"])}'
                        + (" · virtual gateway MAC" if m["fhrp"] else "")
                        + (f' · seen at {_e(where)}' if where else "") + '</span>')
        timeline = " → ".join(_e(t["new_mac"][-8:]) for t in r["timeline"][-8:])
        out.append(
            f'<tr><td><span class="badge {_BADGE[r["kind"]]}">{_e(ip_conflicts.KIND_LABELS[r["kind"]])}</span></td>'
            f'<td><a href="/endpoints?{_e(urllib.parse.urlencode({"q": r["ip"]}))}">{_e(r["ip"])}</a></td>'
            f'<td>{_e(r["device"])}<br><span class="muted">{_e(iface)}</span></td>'
            f'<td>{"<br>".join(macs)}</td>'
            f'<td>{r["changes"]} changes, {r["returns"]} returns<br><span class="muted">{timeline}</span></td>'
            f'<td>{_fmt_ts(r["last_change"])}</td></tr>')
    return "".join(out)


def page(handler, query, sess):
    show_all = (query.get("all") or [""])[0] == "1"
    try:
        rows = ip_conflicts.analyze(handler.manager.db)
    except Exception:
        return handler._send(handler._page("IP conflicts", '<div class="err">Saved ARP history could not be read.</div>', sess), 503)
    counts = {k: sum(1 for r in rows if r["kind"] == k) for k in ip_conflicts.KINDS}
    shown = rows if show_all else [r for r in rows if r["kind"] in ("conflict", "suspected")]
    table = rows_html(handler.manager, shown) or (
        '<tr><td colspan="6" class="muted">No conflicting or suspected addresses in the last 24 hours.</td></tr>')
    toggle = ('<a href="/ip-conflicts">Show conflicts only</a>' if show_all else
              '<a href="/ip-conflicts?all=1">Also show MAC changes and first-hop redundancy</a>')
    body = (
        '<div class="panel"><h2>IP address conflicts</h2>'
        f'<p><b>{counts["conflict"]}</b> conflict(s) · <b>{counts["suspected"]}</b> suspected · '
        f'{counts["changed"]} changed MAC · {counts["redundancy"]} first-hop redundancy (last 24 hours)</p>'
        '<p class="muted">From ARP tables polled over SNMP (history kept 7 days). A router keeps one MAC per IP, '
        'so two hosts on one address show as the MAC flipping between polls on the same interface. '
        '<b>Conflict</b>: the address returned to a MAC it already had at least twice and each MAC was seen in at '
        'least two polls. <b>Suspected</b>: one return so far. <b>Changed MAC</b>: a one-way change (new NIC, new '
        'DHCP lease, moved host). VRRP/HSRP/GLBP virtual MACs are never counted as conflicts. The same address on '
        'different routers is not compared (it may be separate VRFs). Detection depends on the polling interval; '
        f'a conflict between polls can be missed.</p><p>{toggle}</p></div>'
        '<div class="panel"><div class="table-wrap"><table><tr><th>Result</th><th>IP</th><th>Router / interface</th>'
        f'<th>MACs (polls, first – last seen, switch port)</th><th>Changes</th><th>Last change</th></tr>{table}'
        '</table></div></div>')
    return handler._send(handler._page("IP conflicts", body, sess))
