"""INV-06 web page: read-only DNS reconciliation runs. Never writes to DNS, DHCP or inventory."""
import csv
import io
from html import escape as _e
from urllib.parse import quote as _q

from . import dns_reconcile
from .web_ui import _fmt_ts

_BADGE = {"ok": "b-ok", "no_ptr": "b-chg", "unknown": "b-dim", "ptr_mismatch": "b-bad",
          "ptr_name_missing": "b-bad", "name_not_found": "b-bad"}


def _safe(value):
    value = str(value)
    return "'" + value if value[:1] in ("=", "+", "-", "@", "\t", "\r") else value


def _who(row):
    if not row["device"]:
        return '<span class="muted">observed</span>'
    return f'<a href="/device?name={_q(row["device"], safe="")}">{_e(row["device"])}</a>'


def csv_text(run):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["device", "host", "address", "ptr", "state", "note"])
    for r in run["results"]:
        w.writerow([_safe(r["device"]), _safe(r["host"]), r["address"], _safe(r["ptr"]), r["state"], r["note"]])
    return buf.getvalue()


def page(handler, query, sess, *, flash="", draft=None, status=200):
    from .web import _can
    m = handler.manager
    history = dns_reconcile.runs(m)
    latest = history[0] if history else None
    if (query.get("format") or [""])[0] == "csv":
        if latest is None:
            return handler._send("No DNS check has been run.\n", 404, "text/plain; charset=utf-8")
        return handler._send(csv_text(latest), 200, "text/csv; charset=utf-8",
                             headers=[("Content-Disposition", f'attachment; filename="netconfig-dns-check-{latest["id"]}.csv"'),
                                      ("Cache-Control", "no-store")])
    intro = ('<div class="panel"><h2>DNS check</h2><p class="muted">Asks this server\'s resolver for each managed '
             'device: does its name resolve, does its address have a PTR record, and does that PTR name resolve back to '
             'the same address. Optionally also checks addresses seen in ARP within one subnet. Read-only: nothing is '
             f'changed in DNS, DHCP or the inventory. Lookups not finished within {int(dns_reconcile.DEADLINE)} s are '
             'shown as unknown, not as a mismatch.</p>')
    if _can(sess["role"], "collect"):
        intro += ('<form method=post action="/dns-check">' + handler._csrf_field()
                  + '<div class="row"><div><label>Also check addresses seen in this subnet (optional)</label>'
                    '<input name=cidr maxlength=43 placeholder="10.20.0.0/24"></div>'
                    '<div style="flex:0"><label>&nbsp;</label><button>Run DNS check</button></div></div></form>')
    intro += '</div>'
    body = ""
    if latest is None:
        body = '<div class="panel"><p class="muted">No DNS check has been run.</p></div>'
    else:
        counts = " · ".join(f'<span class="badge {_BADGE[s]}">{latest["summary"].get(s, 0)} {_e(dns_reconcile.LABELS[s])}</span>'
                            for s in dns_reconcile.STATES if latest["summary"].get(s))
        changed = ""
        if len(history) > 1:
            diff = dns_reconcile.changes(latest, history[1])
            if diff:
                changed = ('<h3>Changed since the previous run</h3><table><tr><th>Device</th><th>Address</th><th>Was</th><th>Now</th></tr>'
                           + "".join(f'<tr><td>{_e(c["device"]) or "<span class=muted>observed</span>"}</td><td>{_e(c["address"])}</td>'
                                     f'<td>{_e(dns_reconcile.LABELS[c["was"]])} <span class="nf-sub">{_e(c["ptr_was"])}</span></td>'
                                     f'<td>{_e(dns_reconcile.LABELS[c["now"]])} <span class="nf-sub">{_e(c["ptr_now"])}</span></td></tr>'
                                     for c in diff) + '</table>')
            else:
                changed = '<p class="muted">No change since the previous run.</p>'
        rows = "".join(
            '<tr><td>' + _who(r)
            + (f'<span class="nf-sub">{_e(r["host"])}</span>' if r["host"] and r["host"] != r["address"] else "")
            + f'</td><td>{_e(r["address"]) or "—"}</td><td>{_e(r["ptr"]) or "—"}</td>'
            f'<td><span class="badge {_BADGE[r["state"]]}">{_e(dns_reconcile.LABELS[r["state"]])}</span></td>'
            f'<td class="muted">{_e(r["note"])}</td></tr>' for r in latest["results"])
        scope = f' and addresses seen in {_e(latest["scope"])}' if latest["scope"] else ""
        draft_form = ""
        if _can(sess["role"], "collect"):
            draft_form = (
                f'<form method=post action="/dns-check" style="margin:8px 0">{handler._csrf_field()}'
                '<input type=hidden name=action value=draft>'
                '<div class="row"><div><label>Default domain for change draft (optional)</label>'
                '<input name=domain maxlength=128 placeholder="hosp.local"></div>'
                '<div style="flex:0"><label>&nbsp;</label><button class="ghost">Build change draft</button></div></div></form>'
            )
        draft_html = ""
        if draft is not None:
            drows = "".join(
                f'<tr><td>{_e(p["action"])}</td><td>{_e(p["record_type"])}</td>'
                f'<td><code>{_e(p["name"])}</code></td><td><code>{_e(p["value"] or "—")}</code></td>'
                f'<td class="muted">{_e(p["reason"])}</td></tr>'
                for p in (draft.get("proposals") or ())
            ) or '<tr><td colspan=5 class="muted">No change proposals needed.</td></tr>'
            draft_html = (
                '<div class="panel"><h3>DNS change draft (not applied)</h3>'
                f'<p class="muted">{int(draft.get("count") or 0)} proposal(s); every item requires manual approval outside NetConfig.</p>'
                '<table><tr><th>Action</th><th>Type</th><th>Name</th><th>Value</th><th>Reason</th></tr>'
                f'{drows}</table></div>'
            )
        body = (draft_html
                + f'<div class="panel"><h2>Latest run</h2><p>{_fmt_ts(latest["created_ts"])} by {_e(latest["actor"])}: managed '
                f'devices{scope}. {counts} <a href="/dns-check?format=csv">Download CSV</a></p>{draft_form}{changed}'
                '<table><tr><th>Device</th><th>Address</th><th>PTR name</th><th>Result</th><th>Note</th></tr>'
                + rows + '</table></div>')
    note = f'<div class="flash">{_e(flash)}</div>' if flash else ""
    return handler._send(handler._page("DNS check", note + intro + body, sess), status)


def do_run(handler, form, sess):
    from .web import _can
    if not _can(sess["role"], "collect"):
        return handler._send(handler._page("DNS check", '<div class="err">Not permitted.</div>', sess), 403)
    if (form.get("action") or [""])[0].strip() == "draft":
        history = dns_reconcile.runs(handler.manager, limit=1)
        if not history:
            return page(handler, {}, sess, flash="No DNS check has been run.", status=400)
        domain = (form.get("domain") or [""])[0].strip()
        draft = dns_reconcile.record_change_draft(handler.manager, sess["username"], history[0]["results"], domain=domain)
        return page(handler, {}, sess, draft=draft,
                    flash=f"Built reviewable change draft ({draft['count']} proposal(s), not applied).")
    cidr = (form.get("cidr") or [""])[0].strip()
    try:
        dns_reconcile.run(handler.manager, sess["username"], cidr)
    except ValueError as exc:
        return page(handler, {}, sess, flash=str(exc), status=400)
    return page(handler, {}, sess, flash="DNS check finished.")
