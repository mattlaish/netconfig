"""OPS-08 web page: SIEM syslog forwarding settings, test message and delivery status (admin only)."""
from html import escape as _e

from . import siem_forward as sf
from .web_ui import _fmt_ts

_LABELS = {"audit": "Audit trail", "alerts": "Operational alerts (new)"}


def page(handler, query, sess, *, flash="", status=200):
    from .web import _can
    if not _can(sess["role"], "settings"):
        return handler._send(handler._page("SIEM forwarding", '<div class="err">Admin only.</div>', sess), 403)
    m = handler.manager
    cfg = sf.config(m.settings)
    csrf = handler._csrf_field()
    def opt(name, values, current):
        return "".join(f'<option value="{v}"{" selected" if v == current else ""}>{label}</option>'
                       for v, label in values)
    boxes = "".join(
        f'<label style="font-weight:400"><input type=checkbox name=sources value="{k}" style="width:auto"'
        f'{" checked" if k in (cfg.get("sources") or ["audit", "alerts"]) else ""}> {label}</label> '
        for k, label in _LABELS.items())
    form = ('<div class="panel"><h2>SIEM forwarding</h2><p class="muted">Sends NetConfig\'s audit trail and new '
            'operational alerts to your existing SIEM or syslog collector as RFC 5424 syslog, or CEF inside syslog. '
            'Forwarding starts with events recorded after it is enabled and resumes after a restart from the last event '
            'sent. TCP and TLS resend a batch that failed (an event can arrive twice); UDP is best-effort.</p>'
            f'<form method=post action="/siem-forwarding">{csrf}<input type=hidden name=action value=save>'
            f'<label style="font-weight:400"><input type=checkbox name=enabled value=1 style="width:auto"'
            f'{" checked" if cfg.get("enabled") else ""}> Forward events</label>'
            f'<div class="row"><div><label>Collector host</label><input name=host required maxlength=253 value="{_e(cfg.get("host", ""))}"></div>'
            f'<div style="flex:0"><label>Port</label><input name=port type=number min=1 max=65535 required value="{_e(str(cfg.get("port") or 514))}"></div>'
            f'<div style="flex:0"><label>Transport</label><select name=transport>'
            + opt("transport", (("udp", "UDP"), ("tcp", "TCP"), ("tls", "TLS")), cfg.get("transport", "tcp")) + '</select></div>'
            '<div style="flex:0"><label>Format</label><select name=format>'
            + opt("format", (("rfc5424", "RFC 5424"), ("cef", "CEF")), cfg.get("format", "rfc5424")) + '</select></div></div>'
            f'<label>Forward</label><div>{boxes}</div>'
            f'<label>CA file for TLS (optional, absolute path; blank = system trust store)</label>'
            f'<input name=ca_file maxlength=500 value="{_e(cfg.get("ca_file", ""))}">'
            '<button>Save</button></form>'
            + (f'<form method=post action="/siem-forwarding" style="margin-top:8px">{csrf}<input type=hidden name=action value=test>'
               '<button class="btn ghost">Send test message</button></form>' if cfg.get("host") else "")
            + '</div>')
    rows = "".join(
        f'<tr><td>{_e(_LABELS[s["source"]])}</td><td>{"—" if s["last_id"] is None else s["last_id"]}</td>'
        f'<td>{"—" if s["pending"] is None else s["pending"]}</td><td>{s["sent_count"]}</td>'
        f'<td>{_fmt_ts(s["last_sent_ts"]) if s["last_sent_ts"] else "—"}</td>'
        f'<td>{(_e(s["last_error"]) + " · " + _fmt_ts(s["last_error_ts"])) if s["last_error"] else "<span class=muted>none</span>"}</td></tr>'
        for s in sf.status(m))
    state = ("on" if cfg.get("enabled") else "off")
    table = (f'<div class="panel"><h2>Delivery status</h2><p>Forwarding is <b>{state}</b>'
             + (f' to {_e(cfg["transport"].upper())} {_e(cfg["host"])}:{cfg["port"]} ({_e(cfg["format"])}).' if cfg.get("host") else '.')
             + f' Up to {sf.BATCH} events per source every {sf.INTERVAL} s.</p>'
             '<table><tr><th>Source</th><th>Last event sent</th><th>Waiting</th><th>Sent</th><th>Last sent</th><th>Last error</th></tr>'
             + rows + '</table></div>')
    note = f'<div class="flash">{_e(flash)}</div>' if flash else ""
    return handler._send(handler._page("SIEM forwarding", note + form + table, sess), status)


def action(handler, form, sess):
    from .web import _can
    from .config import save_settings
    if not _can(sess["role"], "settings"):
        return handler._send(handler._page("SIEM forwarding", '<div class="err">Admin only.</div>', sess), 403)
    m = handler.manager
    def g(k):
        return (form.get(k) or [""])[0]
    act = g("action")
    try:
        if act == "test":
            sf.send_test(m, sess["username"])
            return page(handler, {}, sess, flash="Test message sent.")
        if act != "save":
            raise ValueError("Unknown action.")
        cfg = sf.validate({"enabled": g("enabled"), "host": g("host"), "port": g("port"), "transport": g("transport"),
                           "format": g("format"), "sources": form.get("sources") or [], "ca_file": g("ca_file")})
        settings = dict(m.settings)
        settings[sf.SETTING] = cfg
        save_settings(m.paths, settings)
        m.settings[sf.SETTING] = cfg
        if cfg["enabled"]:
            sf.start_positions(m, cfg["sources"])
        m.db.audit(sess["username"], "siem_forward_save", f"{cfg['transport']}://{cfg['host']}:{cfg['port']}",
                   f"enabled={cfg['enabled']};format={cfg['format']};sources={','.join(cfg['sources'])}")
    except ValueError as exc:
        return page(handler, {}, sess, flash=f"Not saved: {exc}" if g("action") != "test" else str(exc), status=400)
    return page(handler, {}, sess, flash="SIEM forwarding " + ("enabled." if cfg["enabled"] else "saved (off)."))
