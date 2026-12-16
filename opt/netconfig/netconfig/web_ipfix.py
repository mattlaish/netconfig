"""D01 administration on existing Settings/NetFlow; no device or socket action."""
import html
import json
import urllib.parse

from .ipfix_runtime import PolicyError, store_for, source_key, current_links, _DRAFT
from .users import can


def _e(value):
    return html.escape(str(value), quote=True)


def status_text(status):
    if not status:
        return ''
    names = ('disabled', 'unauthorized', 'binding_changed', 'format_rejected',
             'sequence_anomaly', 'session_blocked', 'publication_error', 'accepted_messages', 'accepted_records')
    return ('<p class="muted">IPFIX receiver-instance counters (not packet-loss estimates): '
            + ' · '.join(f'{_e(key)}={int(status.get(key, 0))}' for key in names)
            + '. Capture completeness: Unknown.</p>')


def settings_panel(handler):
    try:
        saved = store_for(handler.manager).read()
    except Exception:
        return ('<div class="panel"><h2>IPFIX source policy</h2>'
                '<p class="err">Saved IPFIX policy cannot be validated. Admission is disabled; '
                'review the protected local policy before making changes.</p></div>')
    drafts = [{k: p[k] for k in sorted(_DRAFT)} for p in saved['profiles']]
    rows = ''.join(f'<li>{_e(p["device"])} · {_e(p["source"])}:{p["source_port"]} · '
                   f'domain {p["domain"]} · <code>{_e(source_key(p))}</code></li>' for p in saved['profiles'])
    col = getattr(handler, 'netflow', None)
    status = col.status().get('ipfix', {}) if col is not None else {}
    state = ('Applied local policy' if status.get('enabled') else 'Admission off')
    if status.get('restart_required') or (drafts and not status.get('enabled')):
        state += ' — restart and review required'
    return (f'<div class="panel"><h2>IPFIX source policy (restricted UDP profile)</h2>'
            f'<p>{_e(state)} · saved profiles: {len(drafts)}</p>{status_text(status)}'
            '<p>Default off. Uses the existing NetFlow UDP port. Only exact, enabled inventory devices '
            'with NetFlow selected, a unique IPv4 Host, source port and Observation Domain are allowed. '
            'The administrator must have independently verified an unsampled fixed-field exporter configuration '
            'and controlled UDP network. The evidence reference is an opaque review identifier, not a secret. '
            'UDP address/port matching is not cryptographic authentication.</p>'
            '<p>Saving replaces the whole policy and stops all current IPFIX admissions; restart is required '
            'for new authorization. Policies saved before publication confirmation was introduced must be explicitly '
            'reviewed and re-saved before admission. Save an empty list to revoke all. Previously admitted history and pending '
            'writes remain; memory is volatile. No device configuration or test traffic is sent.</p>'
            '<p>Local SQLite Core only; no HA or Site admission. Each profile requires the exact keys '
            '<code>device, source_port, domain, evidence_ref, unsampled, controlled_udp</code>. '
            'Both attestations must be true. A changed device binding, unsupported format or sequence anomaly '
            'blocks admission until reviewed. Do not enable a real source before qualification.</p>'
            f'<ul>{rows}</ul><form method="post" action="/settings-save">{handler._csrf_field()}'
            '<input type="hidden" name="section" value="ipfix">'
            f'<input type="hidden" name="ipfix_revision" value="{_e(saved["revision"])}">'
            '<label>IPFIX source profiles (JSON list)</label>'
            f'<textarea name="ipfix_profiles" rows="10" maxlength="65536" required>{_e(json.dumps(drafts, indent=2))}</textarea>'
            '<button>Save IPFIX policy (restart to enable)</button></form></div>')


def save_policy(handler, form, sess):
    if not can(sess['role'], 'settings'):
        return handler._send(handler._page('Settings', '<div class="err">Admin only.</div>', sess), 403)
    def reply(message, status=200):
        return handler._settings_page_v2(sess, q={'section': ['netflow']}, flash=message, status=status)
    if (len(form.get('ipfix_revision', [])) != 1 or len(form.get('ipfix_profiles', [])) != 1 or
            form.get('section') != ['ipfix']):
        return reply('IPFIX policy not saved: reload the form.', 400)
    try:
        store_for(handler.manager).replace(sess['username'], form['ipfix_revision'][0], form['ipfix_profiles'][0])
    except PolicyError as exc:
        return reply(str(exc), 400)
    except Exception:
        # Do not leak filesystem details or promise rollback of a completed replace.
        return reply('IPFIX policy save could not be confirmed. Review saved policy and Audit before retrying.', 400)
    return reply('IPFIX policy saved. Current admissions revoked; restart after review to apply new profiles.')


def device_links(manager, dev):
    keys = current_links(manager, dev)
    if not keys:
        return ''
    links = ''.join('<li><a href="/traffic?' + _e(urllib.parse.urlencode({'exporter': k, 'window': '3600'})) +
                    '">' + _e(k) + '</a></li>' for k in keys)
    return ('<div class="panel"><h3>Saved IPFIX profile scopes</h3><p>These current policy bindings '
            'have separate exporter keys. They do not establish live admission or physical identity. '
            'Legacy IP-based records are not automatically merged.</p><ul>' + links + '</ul></div>')


def raw_provenance(flow):
    p = flow.get('ipfix_provenance')
    if not p:
        return ''
    # No evidence-reference or raw policy data is exposed in the traffic view.
    text = (f"IPFIX v10 · saved device {p['device']} · source {p['source']}:{p['source_port']} · "
            f"domain {p['domain']} · policy {p['policy_revision']} · session {p['session_epoch']} · "
            f"sequence {p['sequence']} · template {p['template_id']} · record {p['record_index']} · "
            f"export time {p['export_time']} (epoch seconds) · operator-attested unsampled · "
            f"flow start/end {p['flow_start_seconds'] if p['flow_start_seconds'] is not None else 'Unknown'}/"
            f"{p['flow_end_seconds'] if p['flow_end_seconds'] is not None else 'Unknown'}")
    return '<span class="nf-sub">' + _e(text) + '</span>'
