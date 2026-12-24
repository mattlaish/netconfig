"""Existing template-console entry for an unpersisted, unbound policy review."""
from html import escape
import re

from .device_templates import decode_saved_template, validated_review_pack
from .template_policy_draft import fields, review, channel_summary


def _e(x):
    return escape(str(x), quote=True)


def button(item, csrf):
    return (f'<form method=post action="/device-template-action">{csrf}'
            f'<input type=hidden name=name value="{_e(item["name"])}">'
            f'<input type=hidden name=revision value="{_e(item["revision"])}">'
            '<button name=action value=draft_open>Review disabled policy draft</button></form>')


def page(handler, sess, form):
    def send(body, status=200):
        return handler._send(handler._page('Disabled monitoring policy draft', body, sess), status,
                             headers=[('Cache-Control', 'no-store')])
    user = handler.manager.users.get(sess.get('username', ''))
    if not user or user.get('disabled') or user.get('role') != 'admin' or sess.get('role') != 'admin':
        return send('<p>Administrator required.</p>', 403)
    try:
        base = {'csrf', 'action', 'name', 'revision'}
        if not base.issubset(form) or any(type(v) is not list or len(v) != 1 or type(v[0]) is not str for v in form.values()):
            raise ValueError('Choose a single saved template and revision.')
        name, revision, action = (form[k][0] for k in ('name','revision','action'))
        if not name or len(name) > 100 or not re.fullmatch(r'[0-9a-f]{32}', revision):
            raise ValueError('Invalid saved template reference.')
        # Read exactly the same stored snapshot fields as DeviceTemplates.get,
        # without its lazy table initialization/commit on this read-only path.
        from .local_storage import DB_ERRORS
        try:
            row = handler.manager.db.conn.execute(
                'SELECT name,revision,data FROM device_setup_templates WHERE name=? AND revision=?',
                (name, revision)).fetchone()
        except (*DB_ERRORS, RuntimeError):
            raise ValueError('Saved template storage unavailable.') from None
        if not row:
            raise ValueError('Template changed or no longer exists. Reopen from the template list.')
        pack = validated_review_pack(decode_saved_template(row['data']))
        if pack is None:
            raise ValueError('Choose a valid saved monitoring review pack.')
        schema = fields(pack)
        if action == 'draft_open' and set(form) == base:
            supplied = {f['key']: '' for f in schema}
            result = None
        elif action == 'draft_review' and set(form) == base | {f['key'] for f in schema}:
            supplied = {f['key']: form[f['key']][0] for f in schema}
            result = review(pack, supplied)
        else:
            raise ValueError('Unknown, missing or duplicate draft fields. Reopen the saved pack.')
        body = ('<div class=panel><h2>Disabled, unbound monitoring policy draft</h2>'
                f'<p>Saved pack: {_e(name)} · {_e(pack["preset"])} · Revision {_e(revision)}</p>'
                '<p>Actual compatibility: Unknown. No approved device, profile, interface, service or URL is bound. '
                'This is an unsaved human review only, not an executable configuration. '
                'Blank means unspecified, not zero or inherited policy. No default limits are applied. '
                'There is no Apply, activation, download or deployment action.</p>'
                f'<form method=post action="/device-template-action">{handler._csrf_field()}'
                f'<input type=hidden name=name value="{_e(name)}"><input type=hidden name=revision value="{_e(revision)}">')
        from .template_catalog import CAPABILITIES
        from .template_policy_draft import BLOCKED
        descriptions = {x['capability']: x['channels'] for x in channel_summary(pack)}
        for capability in pack['selected']:
            body += f'<h3>{_e(CAPABILITIES[capability][0])}</h3><p>{_e(BLOCKED.get(capability, CAPABILITIES[capability][1]))}</p>'
            if capability in BLOCKED:
                body += '<p>Unresolved profile — no generic limits are proposed.</p>'
            if descriptions[capability]:
                body += '<p>Reference channel shape (not actual device channels):</p><ul>'
                for ch in descriptions[capability]:
                    body += ('<li>'+_e(ch['label'])+' ('+_e(ch['type'])+'; '+_e(ch['unit'] or 'unitless')+') — '+
                             ('proposal fields below' if ch['editable'] else 'reference only')+'</li>')
                body += '</ul>'
            for f in schema:
                if f['capability'] != capability:
                    continue
                k = f['key']
                body += (f'<label>{_e(f["label"])} — {_e(f["rule"].replace("_", " "))} ({_e(f["unit"] or "unitless")}) '
                         f'<input name="{_e(k)}" maxlength=24 inputmode=decimal value="{_e(supplied[k])}"></label>')
        body += '<button name=action value=draft_review>Validate and compare proposal</button></form></div>'
        if result is not None:
            body += ('<div class=panel><h2>Draft difference review</h2><p>Proposed field validation passed; '
                     'this does not establish operational compatibility. Baseline is the saved pack, not active device policy.</p>'
                     '<table><tr><th>Capability / channel</th><th>Field</th><th>Saved pack</th><th>Proposed</th><th>Difference</th></tr>')
            for group in result:
                if not group['fields']:
                    body += f'<tr><td>{_e(group["label"])}</td><td colspan=4>Unresolved profile — no draft fields</td></tr>'
                for f in group['fields']:
                    v = 'Unspecified' if f['proposed'] is None else f'{f["proposed"]} {f["unit"]}'.strip()
                    body += (f'<tr><td>{_e(group["label"])} / {_e(f["label"])}</td><td>{_e(f["rule"])}</td>'
                             f'<td>Not recorded</td><td>{_e(v)}</td><td>{_e(f["change"])}</td></tr>')
            body += '</table><p>Disabled / not deployable. No data was saved.</p></div>'
        from .web_local_policy_drafts import open_button
        body += open_button(name, revision, handler._csrf_field())
        return send(body + '<p><a href="/device-templates">Return to saved templates</a></p>')
    except ValueError as exc:
        return send(f'<p class=err>{_e(exc)}</p><p><a href="/device-templates">Reopen saved template</a></p>', 400)
