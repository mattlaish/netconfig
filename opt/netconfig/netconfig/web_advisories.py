"""CFG-07 web page: imported advisories and end-of-support dates matched to devices. Never contacts a device."""
import csv
import io
from html import escape as _e
from urllib.parse import quote as _q

from . import advisories
from .web_ui import _fmt_ts

_STATE = {"affected": ("b-bad", "affected"), "unknown": ("b-dim", "version unknown"),
          "not_affected": ("b-ok", "not affected")}
_LIFE = {"past": ("b-bad", "past end of support"), "soon": ("b-chg", "support ends soon"),
         "supported": ("b-ok", "supported")}
_SEV = {"critical": "b-bad", "high": "b-bad", "medium": "b-chg", "low": "b-dim", "info": "b-dim"}


def _link(text, url):
    return f'<a href="{_e(url)}" rel="noopener noreferrer" target="_blank">{_e(text)}</a>' if url else _e(text)


def _source_cell(f):
    stale = ' <span class="badge b-chg">stale source</span>' if f["stale"] else ""
    return f'<span class="muted">{_e(f["source"])} · {_e(f["retrieved"])}</span>{stale}'


def _dev(name):
    return f'<a href="/device?name={_q(name, safe="")}">{_e(name)}</a>'


def csv_text(result):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["kind", "device", "model", "version", "advisory_or_date", "severity", "state", "fixed",
                "source", "retrieved", "source_stale"])
    for f in result["findings"]:
        if f["state"] != "not_affected":
            w.writerow(["advisory", f["device"], f["model"], f["version"], f["advisory"], f["severity"], f["state"],
                        f["fixed"], f["source"], f["retrieved"], "yes" if f["stale"] else "no"])
    for f in result["lifecycle"]:
        w.writerow(["end_of_support", f["device"], f["model"], f["version"], f["end_of_support"], "", f["state"], "",
                    f["source"], f["retrieved"], "yes" if f["stale"] else "no"])
    for u in result["unchecked"]:
        w.writerow(["not_checked", u["device"], "", "", "", "", u["reason"], "", "", "", ""])
    return buf.getvalue()


def _sanitize_rows(result):
    """Spreadsheet formula injection: device names and models are operator/device text."""
    def clean(value):
        value = str(value)
        return "'" + value if value[:1] in ("=", "+", "-", "@", "\t", "\r") else value
    for group in ("findings", "lifecycle", "unchecked"):
        for row in result[group]:
            for key in ("device", "model", "version", "advisory", "fixed", "source"):
                if key in row:
                    row[key] = clean(row[key])
    return result


def page(handler, query, sess, *, flash="", converted_json="", status=200):
    from .web import _can
    m = handler.manager
    result = advisories.evaluate(m)
    if (query.get("format") or [""])[0] == "csv":
        return handler._send(csv_text(_sanitize_rows(result)), 200, "text/csv; charset=utf-8",
                             headers=[("Content-Disposition", 'attachment; filename="netconfig-advisories.csv"'),
                                      ("Cache-Control", "no-store")])
    csrf = handler._csrf_field()
    admin = _can(sess["role"], "settings")
    src_rows = "".join(
        f'<tr><td>{_link(s["name"], s["source_url"])}</td><td>{_e(s["retrieved"])} '
        f'<span class="nf-sub">{s["age_days"]} days ago</span>'
        + (' <span class="badge b-chg">stale</span>' if s["stale"] else "")
        + f'</td><td>{s["advisory_count"]}</td><td>{s["lifecycle_count"]}</td>'
        f'<td><code>{_e(s["filename"])}</code><span class="nf-sub"><code title="{_e(s["sha256"])}">{_e(s["sha256"][:16])}…</code></span></td>'
        f'<td class="muted">{_e(s["imported_by"])} · {_fmt_ts(s["imported_ts"])}</td>'
        + (f'<td><form method=post action="/advisory-delete" style="margin:0">{csrf}'
           f'<input type=hidden name=source value="{s["id"]}"><button class="btn ghost">Remove</button></form></td>'
           if admin else "") + '</tr>'
        for s in result["sources"])
    head = "<th></th>" if admin else ""
    src = ('<div class="panel"><h2>Advisory sources</h2>'
           f'<p class="muted">Results are only as current as the imported lists. A source retrieved more than '
           f'{advisories.STALE_DAYS} days ago is marked stale. NetConfig does not download advisories.</p>'
           '<table><tr><th>Source</th><th>Retrieved</th><th>Advisories</th><th>Lifecycle</th><th>File</th>'
           f'<th>Imported</th>{head}</tr>'
           + (src_rows or f'<tr><td colspan={7 if admin else 6} class=muted>No advisory lists imported.</td></tr>')
           + '</table>')
    if admin:
        src += ('<form method=post action="/advisory-import">' + csrf
                + f'<p class="muted">Place a <code>{advisories.FORMAT}</code> JSON file in '
                  f'<code>{_e(advisories.advisory_dir(m))}</code> (OS administrator). Importing a source again replaces '
                  'its earlier entries. An invalid entry refuses the whole file.</p>'
                  '<label>File name in the advisory directory</label><input name=filename required maxlength=200>'
                  '<button>Validate and import</button></form>'
                  '<form method=post action="/advisory-import" style="margin-top:12px">' + csrf
                  + '<input type=hidden name=action value=convert_csv>'
                  '<p class="muted">Convert a vendor CSV batch (columns: <code>id,vendor,models,affected,fixed,severity,title,url</code>; '
                  f'separate multiple models/ranges with <code>;</code>) into validated <code>{advisories.FORMAT}</code> JSON.</p>'
                  '<div class="row">'
                  '<div><label>Source name</label><input name=source required maxlength=100 placeholder="Cisco PSIRT CSV"></div>'
                  '<div style="flex:0"><label>Retrieved (YYYY-MM-DD)</label><input name=retrieved required maxlength=10 placeholder="2026-12-20"></div>'
                  '<div><label>Source URL (optional)</label><input name=source_url maxlength=500 placeholder="https://..."></div>'
                  '</div>'
                  '<label>CSV content</label><textarea name=csv_text rows=4 style="width:100%"></textarea>'
                  '<button class="ghost">Convert &amp; validate CSV</button></form>')
        if converted_json:
            src += (f'<pre style="margin-top:10px;max-height:220px;overflow:auto">{_e(converted_json)}</pre>')
    src += '</div>'
    shown = [f for f in result["findings"] if f["state"] != "not_affected"]
    clear = sum(1 for f in result["findings"] if f["state"] == "not_affected")
    rows = "".join(
        f'<tr><td>{_dev(f["device"])}</td><td>{_e(f["model"])}</td><td>{_e(f["version"]) or "<span class=muted>not reported</span>"}</td>'
        f'<td>{_link(f["advisory"], f["url"])}<span class="nf-sub">{_e(f["title"])}</span></td>'
        f'<td><span class="badge {_SEV[f["severity"]]}">{_e(f["severity"])}</span></td>'
        f'<td><span class="badge {_STATE[f["state"]][0]}">{_STATE[f["state"]][1]}</span></td>'
        f'<td>{_e(f["fixed"]) or "<span class=muted>—</span>"}</td><td>{_source_cell(f)}</td></tr>'
        for f in shown)
    exposure = ('<div class="panel"><h2>Device exposure</h2>'
                '<p class="muted">Matched on the model and software version each device reports in ENTITY-MIB. '
                '"Version unknown" means the model matches but the device has not reported its version; it is not '
                f'treated as safe. {clear} matching device/advisory pair(s) are not affected. '
                '<a href="/advisories?format=csv">Download CSV</a></p>'
                '<table><tr><th>Device</th><th>Model</th><th>Running</th><th>Advisory</th><th>Severity</th>'
                '<th>State</th><th>Fixed in</th><th>Source</th></tr>'
                + (rows or '<tr><td colspan=8 class=muted>No device is affected by, or unknown for, an imported advisory.</td></tr>')
                + '</table></div>')
    life_rows = "".join(
        f'<tr><td>{_dev(f["device"])}</td><td>{_e(f["model"])}</td><td>{_e(f["end_of_sale"]) or "—"}</td>'
        f'<td>{_e(f["end_of_support"])}<span class="nf-sub">'
        + (f'{-f["days"]} days ago' if f["days"] < 0 else f'in {f["days"]} days') + '</span></td>'
        f'<td><span class="badge {_LIFE[f["state"]][0]}">{_LIFE[f["state"]][1]}</span></td><td>{_source_cell(f)}</td></tr>'
        for f in result["lifecycle"])
    life = ('<div class="panel"><h2>End of support</h2><table><tr><th>Device</th><th>Model</th><th>End of sale</th>'
            '<th>End of support</th><th>State</th><th>Source</th></tr>'
            + (life_rows or '<tr><td colspan=6 class=muted>No device model matches an imported lifecycle entry.</td></tr>')
            + '</table></div>')
    unchecked = ""
    if result["unchecked"] and result["sources"]:
        names = ", ".join(_dev(u["device"]) for u in result["unchecked"][:200])
        more = f' and {len(result["unchecked"]) - 200} more' if len(result["unchecked"]) > 200 else ""
        unchecked = ('<div class="panel"><h2>Not checked</h2><p class="muted">These devices have not reported their '
                     f'model in ENTITY-MIB, so no advisory or lifecycle entry can be matched: {names}{more}.</p></div>')
    note = f'<div class="flash">{_e(flash)}</div>' if flash else ""
    return handler._send(handler._page("Advisories & EoS", note + src + exposure + life + unchecked, sess), status)


def do_import(handler, form, sess):
    from .web import _can
    if not _can(sess["role"], "settings"):
        return handler._send(handler._page("Advisories & EoS", '<div class="err">Admin only.</div>', sess), 403)
    if (form.get("action") or [""])[0].strip() == "convert_csv":
        def g(k):
            return (form.get(k) or [""])[0].strip()
        try:
            raw = advisories.normalize_csv_feed(
                g("csv_text"), source=g("source"), retrieved=g("retrieved"), source_url=g("source_url")
            )
        except ValueError as exc:
            return page(handler, {}, sess, flash=f"CSV conversion failed: {exc}", status=400)
        return page(handler, {}, sess, converted_json=raw.decode("utf-8"),
                    flash=f"Converted and validated CSV batch for {g('source')}.")
    filename = (form.get("filename") or [""])[0].strip()
    try:
        _, doc, replaced = advisories.import_file(handler.manager, sess["username"], filename)
    except ValueError as exc:
        return page(handler, {}, sess, flash=f"Not imported: {exc}", status=400)
    return page(handler, {}, sess, flash=(
        f'{"Replaced" if replaced else "Imported"} {doc["source"]} (retrieved {doc["retrieved"]}): '
        f'{len(doc["advisories"])} advisories, {len(doc["lifecycle"])} lifecycle entries.'))


def do_delete(handler, form, sess):
    from .web import _can
    if not _can(sess["role"], "settings"):
        return handler._send(handler._page("Advisories & EoS", '<div class="err">Admin only.</div>', sess), 403)
    try:
        name = advisories.delete_source(handler.manager, sess["username"], int((form.get("source") or ["0"])[0] or 0))
    except ValueError as exc:
        return page(handler, {}, sess, flash=str(exc), status=400)
    return page(handler, {}, sess, flash=f"Removed {name} and its entries.")
