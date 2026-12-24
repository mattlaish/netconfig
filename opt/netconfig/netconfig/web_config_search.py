"""CFG-02 config archive search page (read-only GET, any signed-in role)."""
from html import escape as _e
import urllib.parse

from .config_search import MAX_FILES, MAX_PER_FILE, MAX_RESULTS, search


def _q(value):
    return urllib.parse.quote(str(value), safe='')


def _highlight(line, needle, case_sensitive):
    if not needle:
        return _e(line)
    hay = line if case_sensitive else line.lower()
    key = needle if case_sensitive else needle.lower()
    out, i = [], 0
    while True:
        j = hay.find(key, i)
        if j < 0:
            out.append(_e(line[i:]))
            return ''.join(out)
        out.append(_e(line[i:j]) + '<mark>' + _e(line[j:j + len(key)]) + '</mark>')
        i = j + len(key)


def page(handler, q, sess):
    def g(key):
        return str((q.get(key) or [''])[0]).strip()
    query, device, since, until = g('q')[:200], g('device'), g('from'), g('to')
    history, case = g('history') == '1', g('case') == '1'
    m = handler.manager
    names = sorted(d['name'] for d in m.inv.all())
    options = '<option value="">All devices</option>' + ''.join(
        f'<option value="{_e(n)}"{" selected" if n == device else ""}>{_e(n)}</option>' for n in names)
    form = ('<div class="panel"><h2>Search saved configurations</h2>'
            '<form method=get action="/config-search" class="row">'
            f'<div><label>Text</label><input name=q value="{_e(query)}" required minlength=2 maxlength=200 autofocus></div>'
            f'<div><label>Device</label><select name=device>{options}</select></div>'
            f'<div><label>From (UTC)</label><input type=date name=from value="{_e(since)}"></div>'
            f'<div><label>To (UTC)</label><input type=date name=to value="{_e(until)}"></div>'
            f'<div><label><input type=checkbox name=history value=1{" checked" if history else ""}> Include older versions</label>'
            f'<label><input type=checkbox name=case value=1{" checked" if case else ""}> Match case</label></div>'
            '<div><button>Search</button></div></form>'
            '<p class="muted">Plain text, not a pattern. Without “Include older versions” only each device’s newest saved '
            'configuration is searched; dates filter by when a version was saved. Secrets are always shown masked.</p></div>')
    if not query:
        return handler._send(handler._page('Config search', form, sess))
    try:
        found = search(m, sess.get('role'), query, device=device, since=since, until=until,
                       history=history, case_sensitive=case)
    except PermissionError:
        return handler._send(handler._page('Config search', '<div class="err">Not permitted.</div>', sess), 403)
    except ValueError as exc:
        return handler._send(handler._page('Config search', form + f'<div class="err">{_e(str(exc))}</div>', sess), 400)
    rows = ''.join(
        f'<tr><td><a href="/device?name={_q(r["device"])}">{_e(r["device"])}</a></td>'
        f'<td>{_e(r["when"])}</td><td>{r["line_no"]}</td>'
        f'<td><code>{_highlight(r["line"], query, case)}</code></td></tr>'
        for r in found['results'])
    summary = (f'<p>{len(found["results"])} matching line(s) in {found["files_scanned"]} saved configuration(s).</p>')
    if found['matched_redacted_only']:
        summary += '<p class="muted">Matched against the masked text: secret values cannot be searched with your role.</p>'
    if found['truncated']:
        summary += (f'<p class="warn">Results stopped at a limit ({MAX_RESULTS} lines, {MAX_PER_FILE} per file, '
                    f'{MAX_FILES} files or the read budget). Narrow the device or dates.</p>')
    for note in found['notes']:
        summary += f'<p class="muted">{_e(note)}</p>'
    table = ('<table><tr><th>Device</th><th>Saved (UTC)</th><th>Line</th><th>Text</th></tr>' + rows + '</table>'
             if rows else '<p>No matches.</p>')
    return handler._send(handler._page('Config search', form + '<div class="panel">' + summary + table + '</div>', sess))
