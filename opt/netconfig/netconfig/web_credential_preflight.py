"""DSC-09 web page: test unsaved credentials and permissions without storing secrets."""
from html import escape as _e

from . import credential_preflight as cp

_BADGE = {
    "ok": "b-ok",
    "auth_error": "b-bad",
    "permission_error": "b-chg",
    "protocol_error": "b-bad",
    "unsupported": "b-dim",
}


def page(handler, query, sess, *, result=None, flash="", status=200):
    from .web import _can
    if not _can(sess["role"], "manage_devices"):
        return handler._send(
            handler._page("Credential check", '<div class="err">Not permitted.</div>', sess),
            403,
            headers=[("Cache-Control", "no-store")],
        )
    csrf = handler._csrf_field()
    opts = "".join(f'<option value="{p}">{_e(p.upper())}</option>' for p in cp.SUPPORTED_PROTOCOLS)
    intro = (
        '<div class="panel"><h2>Credential &amp; permission check</h2>'
        '<p class="muted">Tests unsaved connection values and classifies failures as authentication, '
        'permission, protocol, or unsupported. Values are never saved to the Vault, inventory or audit log. HTTPS verifies certificates (self-signed certificates report <code>protocol_error</code>).</p>'
        f'<form method=post action="/credential-preflight">{csrf}'
        '<div class="row">'
        '<div><label>Host / IP</label><input name=target required maxlength=253 placeholder="192.0.2.10"></div>'
        f'<div style="flex:0"><label>Protocol</label><select name=protocol>{opts}</select></div>'
        '<div style="flex:0"><label>Port (optional)</label><input name=port type=number min=1 max=65535></div>'
        '</div>'
        '<div class="row">'
        '<div><label>Username (SSH / SNMPv3 / HTTP Basic)</label><input name=username autocomplete=off></div>'
        '<div><label>Password (unsaved)</label><input name=password type=password autocomplete=new-password></div>'
        '</div>'
        '<div class="row">'
        '<div><label>Community (SNMPv2c, unsaved)</label><input name=community type=password autocomplete=new-password></div>'
        '<div><label>Bearer token (HTTP/HTTPS, unsaved)</label><input name=token type=password autocomplete=new-password></div>'
        '</div>'
        '<button>Test unsaved values</button></form></div>'
    )
    res_html = ""
    if result is not None:
        cat = result.get("category", "unsupported")
        badge = _BADGE.get(cat, "b-dim")
        res_html = (
            '<div class="panel"><h3>Result</h3>'
            f'<p><span class="badge {badge}">{_e(cat)}</span> '
            f'<code>{_e(result.get("protocol", ""))}</code> → <code>{_e(result.get("target", ""))}</code></p>'
            f'<p>{_e(result.get("detail", ""))}</p>'
            '<p class="muted">Stored in Vault/inventory: <strong>No</strong>.</p></div>'
        )
    note = f'<div class="flash">{_e(flash)}</div>' if flash else ""
    return handler._send(
        handler._page("Credential check", note + intro + res_html, sess),
        status,
        headers=[("Cache-Control", "no-store")],
    )


def action(handler, form, sess):
    from .web import _can
    if not _can(sess["role"], "manage_devices"):
        return handler._send(
            handler._page("Credential check", '<div class="err">Not permitted.</div>', sess),
            403,
            headers=[("Cache-Control", "no-store")],
        )
    def g(k):
        return (form.get(k) or [""])[0]
    creds = {
        "username": g("username"),
        "password": g("password"),
        "community": g("community"),
        "token": g("token"),
        "port": g("port"),
        # Not secrets: the controller's own host-key store and policy, so an SSH
        # login test verifies host keys exactly as normal collection does.
        "known_hosts": handler.manager.paths.known_hosts,
        "host_key_policy": handler.manager.settings.get("host_key_policy", "accept-new"),
    }
    from . import discovery_ranges
    active_ranges = discovery_ranges.active(handler.manager)
    res = cp.preflight(g("target"), protocol=g("protocol"), credentials=creds, runner=cp.live_runner, allowed_ranges=active_ranges)
    # Audit only non-secret outcome metadata (never log credentials).
    handler.manager.db.audit(
        sess["username"],
        "credential_preflight",
        res.get("target", ""),
        f"protocol={res.get('protocol', '')};category={res.get('category', '')}",
    )
    return page(handler, {}, sess, result=res)
