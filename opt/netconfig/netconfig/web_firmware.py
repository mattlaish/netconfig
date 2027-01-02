"""CFG-08 (part 1) web page: firmware catalog and readiness checks. Never contacts a device."""
from html import escape as _e
from urllib.parse import quote as _q

from . import advisories, firmware
from .web_ui import _fmt_ts

_BADGE = {"pass": "b-ok", "fail": "b-bad", "unknown": "b-dim"}


def _checks_html(checks):
    return "".join(f'<div><span class="badge {_BADGE[c["state"]]}">{_e(c["state"])}</span> '
                   f'{_e(c["label"])} <span class="muted">— {_e(c["detail"])}</span></div>' for c in checks)


def page(handler, query, sess, *, flash="", status=200):
    from .web import _can
    m = handler.manager
    imgs = firmware.images(m)
    csrf = handler._csrf_field()
    findings = advisories.evaluate(m)["findings"] if imgs else []

    def fixes(image):
        found = advisories.fixes_for_image(m, image, findings=findings)
        if not found:
            return '<span class="muted">—</span>'
        ids = sorted({f["advisory"] for f in found})
        devs = sorted({f["device"] for f in found})
        return (f'<a href="/advisories" title="{_e(", ".join(ids[:20]))}">{len(ids)} advisor{"y" if len(ids) == 1 else "ies"}</a>'
                f'<span class="nf-sub">on {len(devs)} device{"" if len(devs) == 1 else "s"}</span>')
    rows = "".join(
        f'<tr><td>{_e(i["vendor"])}</td><td>{_e(i["model_pattern"])}</td><td>{_e(i["version"])}</td>'
        f'<td><code>{_e(i["filename"])}</code><span class="nf-sub">{i["size"]:,} bytes</span></td>'
        f'<td><code title="{_e(i["sha256"])}">{_e(i["sha256"][:16])}…</code><span class="nf-sub">matched vendor '
        f'{_e(i["published_algorithm"].upper())}</span></td><td class="muted">{_e(i["added_by"])} · {_fmt_ts(i["added_ts"])}</td><td>{fixes(i)}</td></tr>'
        for i in imgs)
    catalog = ('<div class="panel"><h2>Firmware images</h2>'
               f'<p class="muted">Place image files in <code>{_e(firmware.image_dir(m))}</code> (OS administrator), then '
               'register each with the checksum the vendor publishes. An image whose checksum does not match is refused.</p>'
               '<table><tr><th>Vendor</th><th>Model pattern</th><th>Version</th><th>File</th><th>SHA-256</th><th>Registered</th><th>Fixes</th></tr>'
               + (rows or '<tr><td colspan=7 class=muted>No images registered.</td></tr>') + '</table>'
               + '<p class="muted">Fixes: imported advisories that currently affect a matching device and that this '
                 'version is outside of (see Advisories &amp; EoS).</p>')
    if _can(sess["role"], "settings"):
        catalog += ('<form method=post action="/firmware-register">' + csrf
                    + '<div class="row"><div><label>Vendor</label><input name=vendor required maxlength=64></div>'
                      '<div><label>Model pattern</label><input name=model_pattern required maxlength=128 placeholder="C9300-*"></div>'
                      '<div><label>Version</label><input name=version required maxlength=64 placeholder="17.12.4"></div></div>'
                      '<div class="row"><div><label>File name in the firmware directory</label><input name=filename required maxlength=200></div>'
                      '<div><label>Vendor-published checksum (MD5, SHA-256 or SHA-512)</label><input name=checksum required maxlength=128></div></div>'
                      '<label>Notes</label><input name=notes maxlength=200><button>Verify and register</button></form>')
    catalog += '</div>'
    plan_form = ""
    if imgs and _can(sess["role"], "collect"):
        devs = "".join(f'<option value="{_e(d["name"])}">{_e(d["name"])}</option>' for d in m.inv.all())
        opts = "".join(f'<option value="{i["id"]}">{_e(i["vendor"])} {_e(i["version"])} ({_e(i["model_pattern"])})</option>' for i in imgs)
        plan_form = ('<div class="panel"><h2>Check upgrade readiness</h2>'
                     '<p class="muted">Records whether one device is ready for one image: image unchanged, model match, '
                     'running version known and different, configuration backup within 24 hours, a maintenance window '
                     'scheduled, and the device reachable. NetConfig does not copy, install or reboot anything.</p>'
                     '<form method=post action="/firmware-plan">' + csrf
                     + f'<div class="row"><div><label>Device</label><select name=device>{devs}</select></div>'
                       f'<div><label>Image</label><select name=image>{opts}</select></div></div><button>Check readiness</button></form></div>')
    history = "".join(
        f'<tr><td>{_fmt_ts(p["created_ts"])}</td><td><a href="/device?name={_q(p["device"], safe="")}">{_e(p["device"])}</a></td>'
        f'<td>{_e(p["version"])}</td><td><span class="badge {"b-ok" if p["ready"] else "b-bad"}">'
        f'{"ready" if p["ready"] else "not ready"}</span></td><td>{_checks_html(p["checks"])}</td>'
        f'<td class="muted">{_e(p["created_by"])}</td></tr>' for p in firmware.plans(m))
    plans = ('<div class="panel"><h2>Readiness checks</h2><table><tr><th>When</th><th>Device</th><th>Target</th>'
             '<th>Result</th><th>Checks</th><th>By</th></tr>'
             + (history or '<tr><td colspan=6 class=muted>No readiness checks yet.</td></tr>') + '</table></div>')
    note = f'<div class="flash">{_e(flash)}</div>' if flash else ""
    return handler._send(handler._page("Firmware", note + catalog + plan_form + plans, sess), status)


def register(handler, form, sess):
    from .web import _can
    if not _can(sess["role"], "settings"):
        return handler._send(handler._page("Firmware", '<div class="err">Admin only.</div>', sess), 403)
    def g(k):
        return (form.get(k) or [""])[0]
    try:
        firmware.register(handler.manager, sess["username"], vendor=g("vendor"), model_pattern=g("model_pattern"),
                          version=g("version"), filename=g("filename"), published_checksum=g("checksum"), notes=g("notes"))
    except ValueError as exc:
        return page(handler, {}, sess, flash=str(exc), status=400)
    return page(handler, {}, sess, flash=f"Registered {g('filename')}: checksum verified.")


def check(handler, form, sess):
    from .web import _can
    if not _can(sess["role"], "collect"):
        return handler._send(handler._page("Firmware", '<div class="err">Not permitted.</div>', sess), 403)
    def g(k):
        return (form.get(k) or [""])[0]
    try:
        _, checks, ready = firmware.plan(handler.manager, sess["username"], g("device"), int(g("image") or 0))
    except ValueError as exc:
        return page(handler, {}, sess, flash=str(exc), status=400)
    failed = [c["label"] for c in checks if c["state"] != "pass"]
    return page(handler, {}, sess, flash=f"{g('device')}: ready." if ready else
                f"{g('device')}: not ready — " + "; ".join(failed) + ".")
