"""INV-07 CMDB export page (CSV / JSON)."""
from html import escape as _e

from . import cmdb_export as cx


def page(handler, query, sess):
    m = handler.manager
    fields_q = query.get("field") or []
    group = (query.get("group") or [""])[0]
    tag = (query.get("tag") or [""])[0].strip()[:64]
    fmt = (query.get("format") or [""])[0]
    error = ""
    if fmt in ("csv", "json"):
        try:
            fields = cx.parse_fields(fields_q)
            data = cx.rows(m, fields, group=group, tag=tag)
        except ValueError as exc:
            error = str(exc)
        else:
            m.db.audit(sess["username"], "cmdb_export", group or tag or "all",
                       f"format={fmt}; fields={','.join(fields)}; devices={len(data)}")
            if fmt == "csv":
                return handler._send(cx.to_csv(fields, data), 200, "text/csv; charset=utf-8",
                                     headers=[("Content-Disposition", 'attachment; filename="netconfig-cmdb.csv"'),
                                              ("Cache-Control", "no-store")])
            return handler._send(cx.to_json(fields, data), 200, "application/json",
                                 headers=[("Content-Disposition", 'attachment; filename="netconfig-cmdb.json"'),
                                          ("Cache-Control", "no-store")])
    checks = "".join(
        f'<label style="display:inline-block;margin-right:12px"><input type=checkbox name=field value="{k}"'
        f'{" checked" if k in cx.DEFAULT_FIELDS else ""}> {_e(label)}</label>' for k, (label, _) in cx.FIELDS.items())
    groups = "".join(f'<option value="{_e(g["name"])}">{_e(g["name"])}</option>' for g in m.inv.groups())
    body = ((f'<div class="err">{_e(error)}</div>' if error else "")
            + '<div class="panel"><h2>CMDB export</h2>'
            '<p class="muted">Choose fields and scope. Credentials and credential references, monitor markers and '
            'notes are never exported. Model, serial and software come from the device\'s ENTITY-MIB report and are '
            'empty when not reported. The API equivalent is <code>GET /api/v1/inventory-export</code> '
            '(scope inventory:read).</p>'
            f'<form method=get action="/cmdb-export"><fieldset><legend>Fields</legend>{checks}</fieldset>'
            f'<div class="row"><div><label>Group</label><select name=group><option value="">All devices</option>{groups}</select></div>'
            '<div><label>Tag (optional)</label><input name=tag maxlength=64></div>'
            '<div><label>Format</label><select name=format><option value=csv>CSV</option><option value=json>JSON</option></select></div></div>'
            '<button>Export</button></form></div>')
    return handler._send(handler._page("CMDB export", body, sess), 400 if error else 200)
