"""INV-06 web page: imported DHCP leases and their comparison with observed use. Read-only."""
import csv
import io
from html import escape as _e
from urllib.parse import quote as _q

from . import dhcp_leases
from .web_ui import _fmt_ts

_BADGE = {"mac_mismatch": "b-bad", "used_after_expiry": "b-chg", "managed_on_lease": "b-chg",
          "mac_multiple_leases": "b-dim", "hostname_differs": "b-dim"}


def _safe(value):
    value = str(value)
    return "'" + value if value[:1] in ("=", "+", "-", "@", "\t", "\r") else value


def csv_text(findings):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["finding", "ip", "mac", "hostname", "source", "detail"])
    for f in findings:
        w.writerow([f["kind"], f["ip"], f["mac"], _safe(f["hostname"]), _safe(f["source"]), _safe(f["detail"])])
    return buf.getvalue()


def _when(ts):
    return _fmt_ts(ts) if ts else '<span class="muted">—</span>'


def page(handler, query, sess, *, flash="", status=200):
    from .web import _can
    m = handler.manager
    findings = dhcp_leases.evaluate(m)
    if (query.get("format") or [""])[0] == "csv":
        return handler._send(csv_text(findings), 200, "text/csv; charset=utf-8",
                             headers=[("Content-Disposition", 'attachment; filename="netconfig-dhcp-findings.csv"'),
                                      ("Cache-Control", "no-store")])
    admin = _can(sess["role"], "settings")
    csrf = handler._csrf_field()
    srcs = dhcp_leases.sources(m)
    rows = "".join(
        f'<tr><td>{_e(s["name"])}</td><td>{_e(s["format"])}</td><td>{s["lease_count"]:,} <span class="nf-sub">'
        f'{s["active_count"]:,} active at import</span></td><td><code>{_e(s["filename"])}</code><span class="nf-sub">'
        f'file modified {_when(s["file_mtime"])}</span></td><td class="muted">{_e(s["imported_by"])} · {_fmt_ts(s["imported_ts"])}</td>'
        + (f'<td><form method=post action="/dhcp-lease-delete" style="margin:0">{csrf}<input type=hidden name=source '
           f'value="{s["id"]}"><button class="btn ghost">Remove</button></form></td>' if admin else "") + '</tr>'
        for s in srcs)
    body = ('<div class="panel"><h2>DHCP lease sources</h2><p class="muted">Copies of DHCP server lease files, imported '
            'by an administrator. NetConfig never connects to or changes a DHCP server; results are as current as the '
            'imported file. Supported: ISC dhcpd, Kea CSV, dnsmasq and Windows <code>Get-DhcpServerv4Lease | Export-Csv</code>.</p>'
            '<table><tr><th>Source</th><th>Format</th><th>Leases</th><th>File</th><th>Imported</th>'
            + ("<th></th>" if admin else "") + '</tr>'
            + (rows or f'<tr><td colspan={6 if admin else 5} class=muted>No lease files imported.</td></tr>') + '</table>')
    if admin:
        body += ('<form method=post action="/dhcp-lease-import">' + csrf
                 + f'<p class="muted">Copy the lease file into <code>{_e(dhcp_leases.lease_dir(m))}</code> (OS administrator). '
                   'Importing the same source again replaces its leases.</p>'
                   '<div class="row"><div><label>Source name (for example the DHCP server)</label><input name=source required maxlength=80></div>'
                   '<div><label>File name in the lease directory</label><input name=filename required maxlength=200></div></div>'
                   '<button>Import leases</button></form>')
    body += '</div>'
    if srcs:
        found = "".join(
            f'<tr><td><span class="badge {_BADGE[f["kind"]]}">{_e(dhcp_leases.LABELS[f["kind"]])}</span></td>'
            f'<td><a href="/endpoints?q={_q(f["ip"], safe="")}">{_e(f["ip"])}</a></td><td><code>{_e(f["mac"]) or "—"}</code></td>'
            f'<td>{_e(f["hostname"]) or "—"}</td><td class="muted">{_e(f["source"])}</td><td>{_e(f["detail"])}</td></tr>'
            for f in findings[:1000])
        body += ('<div class="panel"><h2>Findings</h2><p class="muted">Compared with ARP history (last 24 hours for '
                 'current use), managed device addresses and the latest DNS check. '
                 '<a href="/dhcp-leases?format=csv">Download CSV</a></p>'
                 '<table><tr><th>Finding</th><th>Address</th><th>MAC</th><th>Lease hostname</th><th>Source</th><th>Detail</th></tr>'
                 + (found or '<tr><td colspan=6 class=muted>No findings.</td></tr>') + '</table></div>')
        q = (query.get("q") or [""])[0].strip()[:100]
        listed = dhcp_leases.leases(m, q, limit=200) if q else []
        lease_rows = "".join(
            f'<tr><td>{_e(r["ip"])}</td><td><code>{_e(r["mac"]) or "—"}</code></td><td>{_e(r["hostname"]) or "—"}</td>'
            f'<td>{_e(r["state"])}</td><td>{_when(r["starts"])}</td><td>{_when(r["ends"])}</td><td class="muted">{_e(r["source"])}</td></tr>'
            for r in listed)
        body += ('<div class="panel"><h2>Find a lease</h2><form method=get action="/dhcp-leases"><div class="row">'
                 f'<div><label>IP, MAC or hostname</label><input name=q value="{_e(q)}" maxlength=100></div>'
                 '<div style="flex:0"><label>&nbsp;</label><button>Find</button></div></div></form>'
                 + (('<table><tr><th>Address</th><th>MAC</th><th>Hostname</th><th>State</th><th>Starts</th><th>Ends</th><th>Source</th></tr>'
                     + (lease_rows or '<tr><td colspan=7 class=muted>No matching lease.</td></tr>') + '</table>') if q else "")
                 + '</div>')
    note = f'<div class="flash">{_e(flash)}</div>' if flash else ""
    return handler._send(handler._page("DHCP leases", note + body, sess), status)


def do_import(handler, form, sess):
    from .web import _can
    if not _can(sess["role"], "settings"):
        return handler._send(handler._page("DHCP leases", '<div class="err">Admin only.</div>', sess), 403)
    def g(k):
        return (form.get(k) or [""])[0]
    try:
        result = dhcp_leases.import_file(handler.manager, sess["username"], g("source"), g("filename").strip())
    except ValueError as exc:
        return page(handler, {}, sess, flash=f"Not imported: {exc}", status=400)
    return page(handler, {}, sess, flash=(
        f'{"Replaced" if result["replaced"] else "Imported"} {result["source"]} ({result["format"]}): '
        f'{result["leases"]:,} leases, {result["active"]:,} active.'))


def do_delete(handler, form, sess):
    from .web import _can
    if not _can(sess["role"], "settings"):
        return handler._send(handler._page("DHCP leases", '<div class="err">Admin only.</div>', sess), 403)
    try:
        name = dhcp_leases.delete_source(handler.manager, sess["username"], int((form.get("source") or ["0"])[0] or 0))
    except ValueError as exc:
        return page(handler, {}, sess, flash=str(exc), status=400)
    return page(handler, {}, sess, flash=f"Removed {name} and its leases.")
