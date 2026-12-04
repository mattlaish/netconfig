"""Operator controls for endpoint port filtering."""
import html
import urllib.parse

from .users import can


def port_filter_panel(handler, device, sess):
    if not device:
        return '<p class="muted">Choose an evidence device to review trunk port filtering.</p>'
    manager = handler.manager
    rules = {port: reason for port, reason in
             manager.endpoint_port_filters.rules([device]).get(device, {}).items() if reason}
    items = "".join(f'<li><code>{html.escape(port)}</code> · {html.escape(reason)}</li>'
                    for port, reason in sorted(rules.items()))
    content = (f'<div class="panel"><details><summary>Port filtering · {len(rules)} excluded port(s)</summary>'
               '<p>MACs on excluded ports stay saved as transit observations. '
               'Other ports remain possible locations, never proven direct connections. '
               'Automatic recognition uses explicit trunk settings in the last collected '
               'Cisco IOS/NX-OS, Arista or Aruba CX configuration. Other platforms can use manual ports.</p>'
               f'<ul>{items or "<li>No trunk ports identified. Collect configuration or specify ports below.</li>"}</ul>')
    if can(sess["role"], "manage_devices"):
        manual = (manager.settings.get("endpoint_port_filters") or {}).get(device) or {}
        excluded = html.escape(", ".join(manual.get("exclude") or []), quote=True)
        included = html.escape(", ".join(manual.get("include") or []), quote=True)
        content += (
            '<form method="post" action="/endpoint-port-filter">'
            f'<input type="hidden" name="csrf" value="{html.escape(sess["csrf"], quote=True)}">'
            f'<input type="hidden" name="device" value="{html.escape(device, quote=True)}">'
            '<label>Additional ports to exclude (trunk or switch uplink)</label>'
            f'<input name="excluded" value="{excluded}" maxlength="25000" placeholder="e.g. 1/1/48, Gi1/0/48, lag1">'
            '<label>Keep as endpoint candidates (AP / server exceptions)</label>'
            f'<input name="included" value="{included}" maxlength="25000" placeholder="e.g. 1/1/20">'
            '<p class="muted">Use interface names separated by commas. Use ifindex:48 for an SNMP index. '
            'Exceptions override trunk filtering; known neighbor-facing ports remain transit. '
            'Clear both lists to remove manual rules. No device configuration is changed.</p>'
            '<button>Save port filtering</button></form>')
    return content + '</details></div>'


def save_port_filters(handler, form, sess):
    if not can(sess["role"], "manage_devices"):
        return handler._send("Not permitted.", 403, "text/plain")
    device = (form.get("device") or [""])[0]
    try:
        handler.manager.endpoint_port_filters.save(
            device, (form.get("excluded") or [""])[0], (form.get("included") or [""])[0])
    except ValueError as error:
        return handler._send(html.escape(str(error)), 400, "text/plain")
    handler.manager.db.audit(sess["username"], "endpoint_port_filter", device, "Port filtering updated")
    return handler._redirect("/endpoints?" + urllib.parse.urlencode({"device": device}))
