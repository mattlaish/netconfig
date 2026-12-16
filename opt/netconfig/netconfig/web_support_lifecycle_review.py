"""Admin-only offline support planning helper; no operational authority."""
from datetime import datetime, timezone
from html import escape

from .support_lifecycle_review import MAX_BYTES, review

PATH = '/compliance-lifecycle-review'
MAX_REQUEST_BYTES = 3 * (2 * MAX_BYTES) + 4096


def _e(value):
    return escape(str(value), quote=True)


def _send(handler, sess, body, status=200):
    return handler._send(handler._page('Offline product support review', body, sess), status,
                         headers=[('Cache-Control', 'no-store')])


def _allowed(handler, sess):
    # Reuse the existing account check; do not create a role or a new identity.
    if sess.get('role') != 'admin':
        return False
    user = handler.manager.users.get(sess.get('username', ''))
    return bool(user and user.get('role') == 'admin' and not user.get('disabled'))


def _form(handler):
    return ('<div class="panel"><h2>Compare supplied product support references</h2>'
            '<p>Use only authorized offline product descriptions and vendor reference statements. '
            'No device names, addresses, credentials, URLs or CVE identifiers. '
            'No external lookup, inventory access, file storage or update. '
            'Vendor/model/release must match exactly (case-sensitive). A support_end value is the reported '
            'last supported day, not a verified entitlement. Leave it empty if unknown. '
            'A header-only reference CSV is allowed when no reference is available. The reported_date and review_until are administrator-supplied, not independently verified. '
            'Review uses the server UTC date; actual support status always remains Unknown.</p>'
            f'<form method="post" action="{PATH}">{handler._csrf_field()}'
            '<label>Products CSV (vendor,model,release; max 100 rows)'
            '<textarea name="products" required rows="6" maxlength="16384" placeholder="vendor,model,release"></textarea></label>'
            '<label>Reference CSV (vendor,model,release,source,reported_date,review_until,support_end; max 100 rows)'
            '<textarea name="references" required rows="8" maxlength="16384" '
            'placeholder="vendor,model,release,source,reported_date,review_until,support_end"></textarea></label>'
            '<button>Compare supplied support dates</button></form></div>')


def _result(data):
    body = (f'<div class="panel"><h2>Offline comparison — {_e(data["as_of_utc"])} UTC</h2>'
            '<p>All source labels and dates are supplied, not independently verified. '
            'Exact text match is not physical product identity, vendor entitlement or a vulnerability assessment. '
            'Missing, stale or conflicting references do not establish support. No result is persisted.</p>'
            f'<p>Products: {len(data["rows"])}; supplied reference rows: {data["reference_count"]}; '
            f'unmatched reference rows: {data["unmatched_reference_rows"]}.</p>'
            '<div class="table-wrap"><table><tr><th>Product description</th><th>Supplied reference comparison</th>'
            '<th>Source / reported / review through / support through</th><th>Actual support</th></tr>')
    for row in data['rows']:
        details = '<ul>' + ''.join(
            f'<li>{_e(ref["source"])} — {_e(ref["reported_date"])} / {_e(ref["review_until"])} / '
            f'{_e(ref["support_end"] or "Unknown")} ({"review window expired" if ref["stale"] else "within supplied review window"})</li>'
            for ref in row['references']) + '</ul>' if row['references'] else 'None'
        comparison = _e(row['comparison'])
        if row['days_to_supplied_end'] is not None:
            comparison += f'<br>Days to supplied end: {row["days_to_supplied_end"]}'
        body += (f'<tr><td>{_e(row["vendor"])} / {_e(row["model"])} / {_e(row["release"])}</td>'
                 f'<td>{comparison}</td><td>{details}</td><td>Unknown</td></tr>')
    return body + '</table></div></div>'


def page(handler, sess, q):
    if not _allowed(handler, sess):
        return _send(handler, sess, '<p>Administrator required.</p>', 403)
    if q:
        return _send(handler, sess, '<p>Unexpected filter.</p>', 400)
    from .web_local_support_lifecycle import open_button
    return _send(handler, sess, _form(handler) + open_button(handler._csrf_field()) + '<p><a href="/compliance">Return to compliance</a></p>')


def post(handler, sess, form):
    if not _allowed(handler, sess):
        return _send(handler, sess, '<p>Administrator required.</p>', 403)
    if 'action' in form:
        from .web_local_support_lifecycle import page as lifecycle_page
        return lifecycle_page(handler, sess, form)
    try:
        if set(form) != {'csrf', 'products', 'references'} or any(len(v) != 1 for v in form.values()):
            raise ValueError('Invalid form fields.')
        result = review(form['products'][0], form['references'][0], datetime.now(timezone.utc).date())
    except ValueError:
        # Parser messages contain no submitted values; do not echo the inputs.
        return _send(handler, sess, '<p class="err">Invalid offline review input. Check headers, row count, exact descriptors, duplicates and ISO date fields. No partial result.</p>' + _form(handler), 400)
    # No new state, execution, remote access or audit writer; only render the supplied comparison.
    return _send(handler, sess, _result(result) + _form(handler) + '<p><a href="/compliance">Return to compliance</a></p>')
