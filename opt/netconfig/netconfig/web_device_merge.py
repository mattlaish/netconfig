"""DSC-04 web page: duplicate device candidates, manual merge and undo."""
from html import escape as _e
from urllib.parse import quote as _q

from . import device_merge as dm
from .web_ui import _fmt_ts

_KIND = {"serial": "serial number", "mac": "chassis MAC", "name": "sysName / sysObjectID"}


def _dev(name):
    return f'<a href="/device?name={_q(name, safe="")}">{_e(name)}</a>'


def page(handler, query, sess, *, flash="", status=200):
    from .web import _can
    m = handler.manager
    may = _can(sess["role"], "manage_devices")
    csrf = handler._csrf_field()
    groups = dm.candidates(m)
    cards = []
    for g in groups:
        evidence = "; ".join(f'{_KIND[e["kind"]]} <code>{_e(e["value"])}</code>' for e in g["evidence"])
        member_rows = []
        for n in g["devices"]:
            bits = [_e(g["hosts"][n])]
            dtype = g.get("device_types", {}).get(n)
            if dtype:
                bits.append(_e(dtype))
            if not g["enabled"][n]:
                bits.append("disabled")
            alerts = g.get("open_alerts", {}).get(n, 0)
            if alerts:
                bits.append(f"{alerts} open alert{'s' if alerts != 1 else ''}")
            member_rows.append(f'<li>{_dev(n)} <span class="muted">{" · ".join(bits)}</span></li>')
        members = "".join(member_rows)
        warnings = []
        if g["strength"] == "weak":
            warnings.append(
                '<p class="muted"><strong>Weak match:</strong> devices only share sysName and sysObjectID. '
                'Confirm they are the same physical chassis before merging.</p>'
            )
        if g.get("type_mismatch"):
            warnings.append(
                '<p class="muted"><strong>Type mismatch:</strong> these entries have different device types. '
                'Verify before merging.</p>'
            )
        form = ""
        if may and len(g["devices"]) >= 2:
            keep = "".join(f'<option value="{_e(n)}">{_e(n)}</option>' for n in g["devices"])
            dup = "".join(
                f'<option value="{_e(n)}"{" selected" if i == 1 else ""}>{_e(n)}</option>'
                for i, n in enumerate(g["devices"])
            )
            confirm_attr = ""
            if g["strength"] == "weak" or g.get("type_mismatch"):
                confirm_attr = ' data-confirm="Confirm merge of weak/mismatched device entries?"'
            form = (
                f'<form method=post action="/device-duplicates"{confirm_attr}>{csrf}'
                f'<input type=hidden name=action value=merge>'
                f'<div class="row"><div><label>Keep</label><select name=keep>{keep}</select></div>'
                f'<div><label>Merge (disable)</label><select name=duplicate>{dup}</select></div>'
                '<div><label>Reason</label><input name=reason required maxlength=300></div>'
                '<div style="flex:0"><label>&nbsp;</label><button>Merge</button></div></div></form>'
            )
        badge = "b-bad" if g["strength"] == "strong" else "b-chg"
        cards.append(
            f'<div class="panel"><h3><span class="badge {badge}">{g["strength"]} match</span> '
            f'{len(g["devices"])} entries</h3><p>Shared: {evidence}</p>'
            + "".join(warnings)
            + f'<ul>{members}</ul>{form}</div>'
        )
    intro = (
        '<div class="panel"><h2>Duplicate devices</h2><p class="muted">Entries that report the same chassis serial '
        'number or chassis MAC (strong), or the same sysName and sysObjectID (weak — check before merging). Merging keeps '
        'one entry and disables the duplicate: the duplicate stays in the inventory with its history, is no longer collected, '
        'monitored or SNMP-polled, receives a <code>merged-into:</code> tag, and its missing group memberships are copied to '
        'the kept device. Undo restores the duplicate\'s previous enabled state, clears its tag, and removes copied group '
        'memberships not bound to a policy. Nothing is merged automatically.</p></div>'
    )
    found = "".join(cards) or '<div class="panel"><p class="muted">No duplicate candidates in the collected identity evidence.</p></div>'
    hist = "".join(
        f'<tr><td>{_fmt_ts(h["merged_ts"])}</td><td>{_dev(h["keep"])}</td><td>{_dev(h["duplicate"])}</td>'
        f'<td>{"; ".join(_KIND[e["kind"]] + " " + _e(e["value"]) for e in h["evidence"])}</td><td>{_e(h["reason"])}'
        + (f'<span class="nf-sub">groups added: {_e(", ".join(h["groups_added"]))}</span>' if h["groups_added"] else "")
        + f'</td><td class="muted">{_e(h["merged_by"])}</td><td>'
        + (
            f'undone {_fmt_ts(h["undone_ts"])} by {_e(h["undone_by"] or "")}'
            if h["undone_ts"]
            else (
                f'<form method=post action="/device-duplicates" style="margin:0">{csrf}'
                f'<input type=hidden name=action value=undo>'
                f'<input type=hidden name=id value="{h["id"]}"><button class="btn ghost">Undo</button></form>'
                if may
                else "active"
            )
        )
        + '</td></tr>'
        for h in dm.history(m)
    )
    history = (
        '<div class="panel"><h2>Merge history</h2><table><tr><th>When</th><th>Kept</th><th>Merged</th><th>Evidence</th>'
        '<th>Reason</th><th>By</th><th></th></tr>'
        + (hist or '<tr><td colspan=7 class=muted>No merges.</td></tr>')
        + '</table></div>'
    )
    note = f'<div class="flash">{_e(flash)}</div>' if flash else ""
    return handler._send(handler._page("Duplicate devices", note + intro + found + history, sess), status)


def action(handler, form, sess):
    from .web import _can
    if not _can(sess["role"], "manage_devices"):
        return handler._send(handler._page("Duplicate devices", '<div class="err">Not permitted.</div>', sess), 403)
    def g(k):
        return (form.get(k) or [""])[0]
    act = g("action")
    try:
        if act == "undo":
            raw_id = g("id").strip()
            if not raw_id.isdigit() or int(raw_id) <= 0:
                raise ValueError("Invalid merge ID.")
            name = dm.undo(handler.manager, sess["username"], int(raw_id))
            flash = f"Merge undone; {name} has its previous enabled state again."
        elif act == "merge":
            dm.merge(handler.manager, sess["username"], g("keep"), g("duplicate"), g("reason"))
            flash = f"{g('duplicate')} merged into {g('keep')} and disabled."
        else:
            raise ValueError("Unknown action.")
    except ValueError as exc:
        return page(handler, {}, sess, flash=str(exc), status=400)
    return page(handler, {}, sess, flash=flash)


def merged_banner(dev):
    """Notice on the device page of a merged duplicate (DSC-04)."""
    merged_into = next((str(t)[len("merged-into:"):].strip() for t in (dev.get("tags") or [])
                        if isinstance(t, str) and t.startswith("merged-into:")), "")
    if not merged_into:
        return ""
    return (f'<div class="warn" style="margin-bottom:12px">This device was merged into '
            f'<a href="/device?name={_q(merged_into, safe="")}"><b>{_e(merged_into)}</b></a> '
            f'and is retained for history only. <a href="/device-duplicates">Review or undo merges</a>.</div>')
