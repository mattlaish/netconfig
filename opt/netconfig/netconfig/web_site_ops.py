"""SITE-05 / SITE-08 / SITE-14 Web UI: Site operations workspace."""
from __future__ import annotations

from html import escape as _e
import json

from . import site_agent_lifecycle as sal
from . import site_local_health as slh
from . import site_readonly_ssh as srs

_SSH_BADGE = {"ok": "b-ok", "rejected": "b-bad", "error": "b-bad", "unsupported": "b-dim"}


def page(
    handler,
    query,
    sess,
    *,
    ssh_result=None,
    agent_result=None,
    retire_result=None,
    outbox_batch=None,
    flash="",
    error="",
    status=200,
):
    from .web import _can

    if not _can(sess["role"], "manage_devices"):
        return handler._send(
            handler._page("Site operations", '<div class="err">Not permitted.</div>', sess),
            403,
            headers=[("Cache-Control", "no-store")],
        )

    csrf = handler._csrf_field()
    outbox = slh.LocalAlertOutbox(handler.manager.db.conn)
    pending = outbox.pending_for_sync()
    summary = outbox.sync_status_summary()
    snap = slh.build_local_status(
        "local",
        [{"name": "local-alert-outbox", "status": "OK", "detail": f"{len(pending)} pending alert(s)"}],
        central_reachable=True,
        pending_alerts=len(pending),
    )

    note = ""
    if flash:
        note += f'<div class="flash">{_e(flash)}</div>'
    if error:
        note += f'<div class="err">{_e(error)}</div>'

    # --- SITE-05: Read-only SSH allowlist checker ---
    plat_opts = "".join(
        f'<option value="{p}">{_e(p)}</option>' for p in sorted(srs.ALLOWLIST)
    )
    ssh_html = ""
    if ssh_result is not None:
        st = ssh_result.get("status", "unsupported")
        ssh_html = (
            f'<p style="margin-top:8px"><span class="badge {_SSH_BADGE.get(st, "b-dim")}">{_e(st)}</span> '
            f'<code>{_e(ssh_result.get("platform", ""))}</code> · <code>{_e(ssh_result.get("command", ""))}</code>'
            + (f' — {_e(ssh_result.get("error", ""))}' if ssh_result.get("error") else "")
            + '</p>'
            + (f'<pre style="max-height:420px;overflow:auto">{_e(ssh_result["output"])}</pre>'
               '<p class="muted">Secrets in the output are masked.</p>' if ssh_result.get("output") else "")
        )
    site05 = (
        '<div class="panel"><h3>Read-only remote SSH command check</h3>'
        '<p class="muted">Accepts only fixed read-only show/display/get commands per platform; anything else is refused. '
        'When Target is a managed device, the command runs over the normal SSH collection path with its saved '
        'credentials (platform from the inventory) and the output is shown with secrets masked. Otherwise the '
        'command is only checked.</p>'
        f'<form method=post action="/site-operations">{csrf}'
        '<input type=hidden name=action value=ssh_check>'
        '<div class="row">'
        f'<div style="flex:0"><label>Platform</label><select name=platform>{plat_opts}</select></div>'
        '<div><label>Target (managed device name, optional)</label><input name=target maxlength=128 placeholder="foc-cisco"></div>'
        '<div><label>Command</label><input name=command required maxlength=128 placeholder="show ip route"></div>'
        '</div>'
        '<button>Check command</button></form>'
        + ssh_html
        + '</div>'
    )

    # --- SITE-08: Local site status & deduplicated alert outbox ---
    pending_rows = "".join(
        f'<tr><td>{_e(r["site_id"])}</td><td><code>{_e(r["alert_key"])}</code></td>'
        f'<td>{_e(r["state"])}</td><td>{_e(r["summary"])}</td></tr>'
        for r in pending
    ) or '<tr><td colspan=4 class="muted">No unsent local alerts queued.</td></tr>'
    ack_form = ""
    if pending:
        ids = ",".join(r["event_id"] for r in pending)
        ack_form = (
            f'<form method=post action="/site-operations" style="display:inline;margin-left:8px">{csrf}'
            '<input type=hidden name=action value=outbox_ack>'
            f'<input type=hidden name=event_ids value="{_e(ids)}">'
            '<button class=ghost>Mark queued alerts synced</button></form>'
            f'<form method=post action="/site-operations" style="display:inline;margin-left:8px">{csrf}'
            '<input type=hidden name=action value=outbox_export>'
            '<button class=ghost>Export unsent batch</button></form>'
        )
    summary_line = (
        f'<p class="muted">Pending: <strong>{summary["pending_count"]}</strong> · '
        f'Synced: <strong>{summary["synced_count"]}</strong>'
        + (f' · Oldest pending ts: <code>{summary["oldest_pending_ts"]:.0f}</code>' if summary["oldest_pending_ts"] is not None else '')
        + '</p>'
    )
    batch_html = ""
    if outbox_batch is not None:
        batch_html = (
            '<pre style="margin-top:8px;max-height:180px;overflow:auto">'
            f'{_e(json.dumps(outbox_batch, indent=2, sort_keys=True))}</pre>'
        )
    site08 = (
        '<div class="panel"><h3>Local site status &amp; alert queue</h3>'
        + slh.render_local_status_html(snap)
        + summary_line
        + f'<form method=post action="/site-operations" style="margin-top:10px">{csrf}'
        '<input type=hidden name=action value=outbox_record>'
        '<div class="row">'
        '<div><label>Site ID</label><input name=site_id required maxlength=64 placeholder="foc"></div>'
        '<div><label>Alert key</label><input name=alert_key required maxlength=128 placeholder="wan-down"></div>'
        '<div style="flex:0"><label>State</label><select name=state><option value=OPEN>OPEN</option><option value=RESOLVED>RESOLVED</option></select></div>'
        '<div style="flex:0"><label>Epoch</label><input name=epoch type=number min=0 value=1></div>'
        '</div>'
        '<div><label>Summary</label><input name=summary maxlength=240 placeholder="HGC Metro link unreachable"></div>'
        '<button>Queue local alert</button></form>'
        + ack_form
        + batch_html
        + '<table style="margin-top:10px"><thead><tr><th>Site</th><th>Alert key</th><th>State</th><th>Summary</th></tr></thead>'
        f'<tbody>{pending_rows}</tbody></table></div>'
    )

    # --- SITE-14: Agent version compatibility & retirement planner ---
    agent_html = ""
    if agent_result is not None:
        ok = agent_result.get("accepted")
        agent_html = (
            f'<p style="margin-top:8px"><span class="badge {"b-ok" if ok else "b-bad"}">'
            f'{"accepted" if ok else "rejected"}</span> '
            f'<code>{_e(agent_result.get("reason", ""))}</code></p>'
        )
    retire_html = ""
    if retire_result is not None:
        plan_info = retire_result.get("plan") if isinstance(retire_result.get("plan"), dict) else retire_result
        applied = bool(retire_result.get("applied"))
        outcome_state = ""
        if applied and isinstance(retire_result.get("outcome"), dict):
            outcome_state = f' · marker=<code>{_e(str(retire_result["outcome"].get("state", "")))}</code>'
        retire_html = (
            f'<p style="margin-top:8px"><span class="badge b-ok">{_e(plan_info.get("next_state", ""))}</span> '
            f'disposition=<code>{_e(plan_info.get("disposition", ""))}</code> · '
            f'pending={int(plan_info.get("pending_count") or 0)} · '
            f'audit_required={_e(str(bool(plan_info.get("requires_audit"))))} · '
            f'applied={_e(str(applied))}{outcome_state}</p>'
        )
    site14 = (
        '<div class="panel"><h3>Agent compatibility &amp; retirement</h3>'
        f'<form method=post action="/site-operations">{csrf}'
        '<input type=hidden name=action value=agent_check>'
        '<div class="row">'
        '<div><label>Agent ID</label><input name=agent_id required maxlength=64 placeholder="site-foc-1"></div>'
        '<div style="flex:0"><label>Version</label><input name=agent_version required maxlength=32 placeholder="1.4.0"></div>'
        '<div style="flex:0"><label>Min</label><input name=min_version maxlength=32 value="1.0.0"></div>'
        '<div style="flex:0"><label>Max</label><input name=max_version maxlength=32 value="2.99.99"></div>'
        '<div style="flex:0"><label>State</label><select name=agent_state><option value=ACTIVE>ACTIVE</option><option value=RETIRED>RETIRED</option><option value=DECOMMISSIONED>DECOMMISSIONED</option></select></div>'
        '<div><label>Payload schema</label><input name=schema maxlength=64 value="site.v1"></div>'
        '</div>'
        '<button>Check payload admission</button></form>'
        + agent_html
        + f'<form method=post action="/site-operations" style="margin-top:12px">{csrf}'
        '<input type=hidden name=action value=agent_retire>'
        '<div class="row">'
        '<div><label>Agent ID</label><input name=agent_id required maxlength=64 placeholder="site-foc-1"></div>'
        '<div><label>Pending result IDs (comma-separated)</label><input name=pending_ids maxlength=255 placeholder="r1,r2"></div>'
        '<div style="flex:0"><label>Disposition</label><select name=disposition><option value=drain>drain</option><option value=export>export</option><option value=discard_with_audit>discard_with_audit</option></select></div>'
        '</div>'
        '<p class="muted">Preview only. The one-way local retirement is applied by an administrator with the root '
        'command <code>python -m netconfig.r8_collector_retirement</code> and an approved plan digest.</p>'
        '<button class=ghost>Preview retirement plan</button></form>'
        + retire_html
        + '</div>'
    )

    body = (
        '<div class="panel"><h2>Site operations</h2>'
        '<p class="muted">Manage fixed read-only remote SSH checks, local site status alerts, and agent version compatibility or retirement planning.</p></div>'
        + note
        + site05
        + site08
        + site14
    )
    return handler._send(
        handler._page("Site operations", body, sess),
        status,
        headers=[("Cache-Control", "no-store")],
    )


def action(handler, form, sess):
    from .web import _can

    if not _can(sess["role"], "manage_devices"):
        return handler._send(
            handler._page("Site operations", '<div class="err">Not permitted.</div>', sess),
            403,
            headers=[("Cache-Control", "no-store")],
        )
    def g(k):
        return (form.get(k) or [""])[0].strip()
    act = g("action")

    if act == "ssh_check":
        target = g("target")
        inv = getattr(handler.manager, "inv", None)
        if target and inv is not None and inv.get(target) is not None and _can(sess["role"], "collect"):
            # Managed device: run the allowed command over the normal SSH collection path.
            try:
                res = srs.run_on_device(handler.manager, target, g("command"))
            except Exception as exc:
                res = {"status": "error", "platform": "", "target": target, "command": g("command"),
                       "output": "", "error": f"{type(exc).__name__}: {str(exc)[:200]}"}
        else:
            res = srs.collect_readonly(g("platform"), g("command"), target=target)
        handler.manager.db.audit(
            sess["username"],
            "site_readonly_ssh_check",
            g("target") or g("platform"),
            f"status={res['status']};platform={res['platform']}",
        )
        return page(handler, {}, sess, ssh_result=res)

    if act == "outbox_record":
        outbox = slh.LocalAlertOutbox(handler.manager.db.conn)
        try:
            epoch = int(g("epoch") or 0)
        except ValueError:
            return page(handler, {}, sess, error="Epoch must be an integer.", status=400)
        eid, inserted = outbox.record(g("site_id"), g("alert_key"), g("state"), g("summary"), epoch=epoch)
        handler.manager.db.audit(sess["username"], "site_local_alert_record", g("site_id"),
                                 f"key={g('alert_key')};state={g('state')};epoch={epoch};inserted={inserted}")
        msg = f"Queued alert {eid[:8]}." if inserted else f"Duplicate alert ignored ({eid[:8]})."
        return page(handler, {}, sess, flash=msg)

    if act == "outbox_ack":
        outbox = slh.LocalAlertOutbox(handler.manager.db.conn)
        ids = [x.strip() for x in g("event_ids").split(",") if x.strip()]
        count = outbox.acknowledge_synced(ids)
        handler.manager.db.audit(sess["username"], "site_local_alert_ack", "", f"requested={len(ids)};marked={count}")
        return page(handler, {}, sess, flash=f"Marked {count} alert(s) synced.")

    if act == "outbox_export":
        outbox = slh.LocalAlertOutbox(handler.manager.db.conn)
        batch = outbox.export_unsent_batch(limit=50)
        handler.manager.db.audit(sess["username"], "site_local_alert_export", "", f"count={len(batch)}")
        return page(handler, {}, sess, outbox_batch=batch, flash=f"Exported {len(batch)} unsent alert(s).")

    if act == "agent_check":
        payload = {"schema": g("schema")} if g("schema") else {}
        res = sal.admit_agent_payload(
            g("agent_id"),
            g("agent_version"),
            payload,
            min_version=g("min_version") or "1.0.0",
            max_version=g("max_version") or "2.99.99",
            state=g("agent_state") or "ACTIVE",
        )
        return page(handler, {}, sess, agent_result=res)

    if act == "agent_retire":
        pending = [{"id": x.strip()} for x in g("pending_ids").split(",") if x.strip()]
        try:
            if g("state_dir") or g("confirm_plan_sha256"):
                # Retirement is one-way, root-only and custody-bound; it is never
                # applied from the Web console (R8 stays a root command procedure).
                raise ValueError("Retirement is applied only by the root command "
                                 "python -m netconfig.r8_collector_retirement --state DIR --confirm-plan-sha256 DIGEST, "
                                 "not from the Web console. This page previews the plan only.")
            res = sal.plan_retirement(g("agent_id"), pending, disposition=g("disposition"))
            audit_action = "site_agent_retire_plan"
            audit_detail = f"disposition={res['disposition']};pending={res['pending_count']}"
        except ValueError as exc:
            return page(handler, {}, sess, error=str(exc), status=400)
        handler.manager.db.audit(sess["username"], audit_action, g("agent_id"), audit_detail)
        return page(handler, {}, sess, retire_result=res)

    return page(handler, {}, sess, error="Unknown action.", status=400)
