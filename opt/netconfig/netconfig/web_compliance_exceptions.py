"""CFG-04 compliance exceptions panel (list, add, revoke) on the Compliance page."""
import time
from html import escape as _e

from . import compliance_exceptions as cx
from .web_ui import _fmt_ts


def panel(handler, sess):
    from .web import _can
    m = handler.manager
    if getattr(m.db, "conn", None) is None:
        return ""
    now = time.time()
    report = cx.latest_report(m)
    covered = cx.coverage(report)
    approver = _can(sess["role"], "approve")
    csrf = handler._csrf_field()

    def state(e):
        if e["revoked_ts"]:
            return f'<span class="badge b-dim">revoked</span> <span class="nf-sub">by {_e(e["revoked_by"] or "")}</span>'
        if e["expires_ts"] <= now:
            return '<span class="badge b-dim">expired</span>'
        days = int((e["expires_ts"] - now) // 86400)
        return f'<span class="badge b-chg">active</span> <span class="nf-sub">until {time.strftime("%Y-%m-%d", time.gmtime(e["expires_ts"]))} ({days} d)</span>'
    rows = "".join(
        f'<tr><td><code>{_e(e["rule_id"])}</code></td><td>{_e(e["device"]) or "<i>all devices</i>"}</td>'
        f'<td>{_e(e["reason"])}' + (f'<span class="nf-sub">compensating: {_e(e["compensating"])}</span>' if e["compensating"] else "")
        + (f'<span class="nf-sub">ticket {_e(e["ticket"])}</span>' if e["ticket"] else "") + '</td>'
        f'<td>{state(e)}</td><td>{covered.get(e["id"], 0)}</td>'
        f'<td class="muted">{_e(e["approved_by"])} · {_fmt_ts(e["approved_ts"])}</td>'
        + (f'<td><form method=post action="/compliance-exception" style="margin:0">{csrf}<input type=hidden name=action value=revoke>'
           f'<input type=hidden name=id value="{e["id"]}"><button class="btn ghost">Revoke</button></form></td>'
           if approver and not e["revoked_ts"] and e["expires_ts"] > now else ("<td></td>" if approver else ""))
        + '</tr>' for e in cx.listing(m))
    body = ('<div class="panel" id="compliance-exceptions"><h2>Exceptions (accepted risk)</h2>'
            '<p class="muted">A failing or unknown control covered by an active exception keeps its real result but is not '
            'scored at the next audit; the exception is recorded in that audit\'s report. Expired or revoked exceptions stop '
            'applying at the next audit. "Covered" counts results in the latest audit.</p>'
            '<table><tr><th>Rule</th><th>Scope</th><th>Reason</th><th>State</th><th>Covered</th><th>Approved</th>'
            + ("<th></th>" if approver else "") + '</tr>'
            + (rows or f'<tr><td colspan={7 if approver else 6} class=muted>No exceptions.</td></tr>') + '</table>')
    if approver:
        options = cx.candidates(report)
        if options:
            choice = "".join(f'<option value="{_e(d)}|{_e(r)}">{_e(d)} · {_e(r)} — {_e(t[:60])}</option>' for d, r, t in options)
            body += ('<form method=post action="/compliance-exception">' + csrf + '<input type=hidden name=action value=add>'
                     f'<div class="row"><div><label>Failing control in the latest audit</label><select name=target>{choice}</select></div>'
                     '<div style="flex:0"><label>Scope</label><select name=scope><option value=device>This device</option>'
                     '<option value=all>All devices</option></select></div>'
                     '<div style="flex:0"><label>Valid for (days)</label><input name=days type=number min=1 max=365 value=90 required></div></div>'
                     '<label>Reason</label><input name=reason required maxlength=500>'
                     '<div class="row"><div><label>Compensating control (optional)</label><input name=compensating maxlength=300></div>'
                     '<div><label>Ticket (optional)</label><input name=ticket maxlength=100></div></div>'
                     '<button>Accept exception</button></form>')
        else:
            body += '<p class="muted">Run an audit; failing or unknown controls from the latest audit can be excepted here.</p>'
    return body + '</div>'


def action(handler, form, sess):
    from .web import _can
    if not _can(sess["role"], "approve"):
        return handler._send(handler._page("Compliance", '<div class="err">Approvers and administrators only.</div>', sess), 403)
    def g(k):
        return (form.get(k) or [""])[0]
    try:
        if g("action") == "revoke":
            rule = cx.revoke(handler.manager, sess["username"], int(g("id") or 0))
            flash = f"Exception for {rule} revoked; it stops applying at the next audit."
        elif g("action") == "add":
            device, _, rule = g("target").partition("|")
            cx.add(handler.manager, sess["username"], rule_id=rule, device="" if g("scope") == "all" else device,
                   reason=g("reason"), days=g("days"), compensating=g("compensating"), ticket=g("ticket"))
            flash = f"Exception for {rule} accepted; it applies from the next audit."
        else:
            raise ValueError("Unknown exception action.")
    except ValueError as exc:
        return handler._compliance_page({}, sess, flash=str(exc))
    return handler._compliance_page({}, sess, flash=flash)


def result_note(row, badge, status, kind):
    """Badge, status text and note for one saved result that an exception covered."""
    exc = row.get("exception") if isinstance(row.get("exception"), dict) else None
    if exc:
        until = time.strftime("%Y-%m-%d", time.gmtime(float(exc.get("expires_ts") or 0)))
        note = (f'accepted exception #{_e(str(exc.get("id", "")))} for {_e(str(exc.get("scope", "")))} by '
                f'{_e(str(exc.get("approved_by", "")))} until {until}: {_e(str(exc.get("reason", ""))[:200])}')
        if exc.get("compensating"):
            note += f' · compensating: {_e(str(exc["compensating"])[:200])}'
        if exc.get("ticket"):
            note += f' · ticket {_e(str(exc["ticket"]))}'
        return "b-chg", "excepted (" + str(row.get("excepted_status") or "fail") + ")", f'<br><span class="muted">{note}</span>'
    if isinstance(row.get("exception_unneeded"), dict):
        kind += (f'<br><span class="muted">passes now; exception #{_e(str(row["exception_unneeded"].get("id", "")))} '
                 'is no longer needed</span>')
    return badge, status, kind
