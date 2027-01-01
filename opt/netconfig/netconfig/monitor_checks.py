"""Problem 6 saved-check parsing and configuration storage (SQLite or PostgreSQL).

The existing inventory fields remain the execution authority. Preserve legacy
identity and parser behavior. No network or credential I/O is performed here.
"""
from . import appmon, portmon


def advanced_checks(dev, *, strict=False):
    """Parse existing explicit central adapter markers using their own validators."""
    from . import (dns_adapter, ntp_adapter, sql_health_adapter, vcenter_adapter, mail_adapter, ldap_adapter, script_adapter, k8s_adapter, radius_adapter, http_content_adapter,
                   hyperv_adapter, azure_health_adapter, cloud_read_adapter)
    result = {}
    for adapter in (dns_adapter, ntp_adapter, sql_health_adapter, vcenter_adapter, mail_adapter, ldap_adapter, script_adapter, k8s_adapter, radius_adapter, http_content_adapter,
                    hyperv_adapter, azure_health_adapter, cloud_read_adapter):
        result.update(adapter.configured(dev, strict=strict))
    if strict:
        # Process checks are SNMP sensors, not saved check targets; validate the syntax only.
        from .host_processes import configured as process_checks
        from .windows_services import configured as service_checks, configured_perf as perf_checks
        process_checks(dev, strict=True)
        service_checks(dev, strict=True)
        perf_checks(dev, strict=True)
    return result


def saved_targets(dev, types):
    """Canonical existing configuration identities; no new target or test admission."""
    result = {}
    if 'system' in types:
        result.update({('port', f'{proto}/{port}'): None
                       for proto, port in portmon.parse_ports(dev.get('monitor_ports'))})
        result.update(advanced_checks(dev))
    if 'application' in types:
        result.update({('http', url): expected for url, expected in
                       appmon.parse_targets(dev.get('monitor_urls'), dev['host'])})
    return result


# Configuration storage only. No dispatch, credential resolution or network I/O.
# The legacy fields remain the execution authority until separately qualified.
import hashlib
import json
import re
import time
import uuid

_STORAGE_KEY = 'monitor_checks_config_migration'
_STORAGE_VALUE = 'legacy-config-v1'
_TABLE = 'monitor_checks'
_DDL = '''CREATE TABLE monitor_checks (
            id TEXT PRIMARY KEY NOT NULL,
            device TEXT NOT NULL REFERENCES devices(name) ON UPDATE CASCADE ON DELETE CASCADE,
            kind TEXT NOT NULL, target TEXT NOT NULL, expected_json TEXT NOT NULL,
            host_digest TEXT NOT NULL, revision INTEGER NOT NULL CHECK(revision >= 1),
            UNIQUE(device,kind,target))'''
_MESSAGE = 'Monitor configuration migration state inconsistent.'


def _is_pg(conn):
    return getattr(conn, 'dialect', 'sqlite') == 'postgres'


def _ready(conn):
    """True when the catalog is in use; refuse an inconsistent one on either backend."""
    from .local_storage import marker, pg_verify, table_present
    if _is_pg(conn):
        return pg_verify(conn, key=_STORAGE_KEY, version=_STORAGE_VALUE, tables=(_TABLE,),
                         actions=('monitor_config_identity',), message=_MESSAGE)
    mark = marker(conn, _STORAGE_KEY)
    if mark is None:
        if table_present(conn, _TABLE):
            raise RuntimeError('Unmarked monitor configuration table; manual review required.')
        return False
    if mark != _STORAGE_VALUE:
        raise RuntimeError('Unknown monitor configuration storage marker.')
    return True


def _config_types(dev):
    return {t for t in re.split(r'[,\s]+', dev.get('device_type') or '') if t} or {'network'}


def _canonical_config(dev):
    return {key: json.dumps(value, ensure_ascii=False, sort_keys=True,
                            separators=(',', ':'), allow_nan=False)
            for key, value in saved_targets(dev, _config_types(dev)).items()}


def _host_digest(dev):
    return hashlib.sha256(str(dev.get('host') or '').encode('utf-8')).hexdigest()


def _read_config(conn, device):
    return {(r['kind'], r['target']): dict(r) for r in conn.execute(
        'SELECT * FROM monitor_checks WHERE device=? ORDER BY kind,target', (device,)).fetchall()}


def _assert_config(conn, dev):
    rows = _read_config(conn, dev['name'])
    expected = _canonical_config(dev)
    if ({key: r['expected_json'] for key, r in rows.items()} != expected or
            any(r['host_digest'] != _host_digest(dev) for r in rows.values())):
        raise ValueError('Saved monitor configuration is inconsistent; review existing settings before editing.')
    return rows


def _sync_config(conn, before, after):
    """Called only inside the existing inventory write transaction."""
    if not getattr(conn, '_transaction_depth', 0):
        raise RuntimeError('Monitor configuration requires an owned transaction.')
    if before is not None:
        old = _assert_config(conn, before)
    else:
        old = _read_config(conn, after['name'])
        if old:
            raise ValueError('Unexpected monitor configuration for new device.')
    new = _canonical_config(after)
    host = _host_digest(after)
    for key, row in old.items():
        if key not in new or row['host_digest'] != host:
            conn.execute('DELETE FROM monitor_checks WHERE id=?', (row['id'],))
    for key, expected in new.items():
        row = old.get(key)
        if row and row['host_digest'] == host:
            if row['expected_json'] != expected:
                conn.execute('UPDATE monitor_checks SET expected_json=?, revision=revision+1 WHERE id=?',
                             (expected, row['id']))
        else:
            conn.execute('INSERT INTO monitor_checks(id,device,kind,target,expected_json,host_digest,revision) '
                         'VALUES(?,?,?,?,?,?,1)', (uuid.uuid4().hex, after['name'], *key, expected, host))
    return old, _assert_config(conn, after)


def _backfill(conn):
    # Page by existing name; no new configuration, no credentials or history writes.
    last = None
    while True:
        if last is None:
            batch = conn.execute('SELECT * FROM devices ORDER BY name LIMIT 128').fetchall()
        else:
            batch = conn.execute('SELECT * FROM devices WHERE name>? ORDER BY name LIMIT 128', (last,)).fetchall()
        if not batch:
            break
        for row in batch:
            _sync_config(conn, None, dict(row))
        last = batch[-1]['name']


def migrate_config(conn):
    """Atomic local additive migration, never a runtime admission or history rewrite."""
    if _is_pg(conn):
        from types import SimpleNamespace
        from .local_storage import pg_initialize
        return pg_initialize(SimpleNamespace(conn=conn), key=_STORAGE_KEY, version=_STORAGE_VALUE,
                             tables=(_TABLE,), ddls=(_DDL,), actions=('monitor_config_identity',),
                             message=_MESSAGE, shadow=('devices',), on_create=_backfill)
    if getattr(conn, 'dialect', 'sqlite') != 'sqlite':
        raise ValueError('Monitor configuration migration is not qualified on this backend.')
    with conn.transaction():
        present = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='monitor_checks'").fetchone()
        marker = conn.execute('SELECT value FROM storage_meta WHERE key=?', (_STORAGE_KEY,)).fetchone()
        if marker:
            if marker['value'] != _STORAGE_VALUE or not present:
                raise RuntimeError(_MESSAGE)
            return
        if present:
            raise RuntimeError('Unmarked monitor configuration table; manual review required.')
        conn.execute(_DDL)
        _backfill(conn)
        conn.execute('INSERT INTO storage_meta(key,value,updated_ts) VALUES(?,?,?)',
                     (_STORAGE_KEY, _STORAGE_VALUE, time.time()))


def contains_local_data(source):
    """Verify a SQLite source catalog before migration; True when it has rows."""
    return bool(_ready(source) and source.execute('SELECT 1 FROM monitor_checks LIMIT 1').fetchone())


def migrate(source, target):
    """Copy the catalog verbatim (stable IDs kept), then prove it matches every device."""
    from .local_storage import copy_rows
    if not _ready(source):
        return 0
    moved = copy_rows(source, target, _TABLE)
    conn = target.conn
    last = None
    while True:
        batch = conn.execute('SELECT * FROM devices WHERE name>? ORDER BY name LIMIT 128' if last is not None
                             else 'SELECT * FROM devices ORDER BY name LIMIT 128',
                             (last,) if last is not None else ()).fetchall()
        if not batch:
            break
        for row in batch:
            _assert_config(conn, dict(row))
        last = batch[-1]['name']
    return moved


def sync_inventory_config(conn, before, after):
    """Mirror only existing configuration edits, not unrelated inventory changes."""
    if before is not None and all(before.get(k) == after.get(k) for k in
            ('host', 'device_type', 'monitor_ports', 'monitor_urls')):
        return
    # Low-level legacy Inventory consumers can use a schema without the migration.
    if not _ready(conn):
        return
    old_rows, new_rows = _sync_config(conn, before, after)
    record_identity_changes(conn, after['name'], _identity_metadata(old_rows.values()),
                            _identity_metadata(new_rows.values()))


# Configuration lineage only. Historical observations lack this UUID and must
# never be attributed by matching a name, target string or timestamp.
_IDENTITY_KINDS = frozenset(('port', 'http', 'dns', 'ntp', 'sql_health', 'mail', 'ldap', 'script', 'k8s', 'radius', 'http_content',
                             'vcenter', 'hyperv', 'azure_health', 'cloud_read'))


def _identity_metadata(rows):
    result = {}
    for row in rows:
        uid, kind, revision = row['id'], row['kind'], row['revision']
        if (not isinstance(uid, str) or not re.fullmatch(r'[0-9a-f]{32}', uid)
                or kind not in _IDENTITY_KINDS or type(revision) is not int
                or revision < 1 or uid in result):
            raise ValueError('Invalid monitor configuration identity; review storage.')
        result[uid] = (kind, revision)
    return result


def identity_metadata(conn, device):
    """Read only existing identity metadata; never return targets or expectations."""
    if not _ready(conn):
        return None
    rows = conn.execute('SELECT id,kind,revision FROM monitor_checks WHERE device=?', (device,)).fetchall()
    return _identity_metadata(rows)


def record_identity_changes(conn, device, before, after, *, renamed_to=None):
    """Use the existing audit transaction; record metadata, not sample linkage.

    The actor identifies the inventory subsystem, not an inferred human user.
    No audit entry is backfilled for an existing sample or migration.
    """
    if not getattr(conn, '_transaction_depth', 0):
        raise RuntimeError('Monitor identity audit requires an owned transaction.')
    if renamed_to is not None and before != after:
        raise ValueError('Rename did not preserve monitor configuration identity.')
    for uid in sorted(before.keys() | after.keys()):
        previous, current = before.get(uid), after.get(uid)
        if previous and current and previous[0] != current[0]:
            raise ValueError('Monitor configuration identity changed kind.')
        if renamed_to is not None:
            event = 'renamed'
        elif previous is None:
            event = 'created'
        elif current is None:
            event = 'retired'
        elif previous != current:
            event = 'revised'
        else:
            continue
        detail = {'id': uid, 'kind': (current or previous)[0], 'transition': event,
                  'before_revision': previous[1] if previous else None,
                  'after_revision': current[1] if current else None}
        if renamed_to is not None:
            detail['renamed_to'] = renamed_to
        conn.execute('INSERT INTO audit(ts,actor,action,target,detail) VALUES(?,?,?,?,?)',
                     (time.time(), 'system:inventory', 'monitor_config_identity', device,
                      json.dumps(detail, sort_keys=True, separators=(',', ':'))))


def config_preview(dev):
    """Pure offline preview of the existing saved-map shape, not execution admission.

    Report only per-kind counts and expectation presence. Never echo target strings,
    binding aliases, URL query strings or any credential values to a preview page.
    """
    types = _config_types(dev)
    if 'system' in types:
        advanced_checks(dev, strict=True)
    groups = {}
    for (kind, _target), expected in saved_targets(dev, types).items():
        row = groups.setdefault(kind, {'configured': 0, 'with_expectation': 0})
        row['configured'] += 1
        row['with_expectation'] += expected is not None
    return groups


def stored_config_summary(conn, device):
    """Read-only editor summary; do not disclose target or expectation strings."""
    with conn.read_transaction():
        dev = conn.execute('SELECT * FROM devices WHERE name=?', (device,)).fetchone()
        if dev is None:
            return {'state': 'MISSING', 'groups': {}}
        try:
            rows = _assert_config(conn, dict(dev))
            identities = _identity_metadata(rows.values())
        except ValueError:
            return {'state': 'INCONSISTENT', 'groups': {}}
        groups = {}
        for (kind, _target), row in rows.items():
            group = groups.setdefault(kind, {'configured': 0, 'max_revision': 0})
            group['configured'] += 1
            group['max_revision'] = max(group['max_revision'], row['revision'])
        try:
            if 'system' in _config_types(dict(dev)):
                advanced_checks(dict(dev), strict=True)
        except ValueError:
            return {'state': 'LEGACY_INVALID', 'groups': groups}
        return {'state': 'CONSISTENT', 'groups': groups,
                'identities': [(uid, kind, revision) for uid, (kind, revision)
                               in sorted(identities.items())]}


# Existing configuration syntax only. No dispatch, target discovery or test admission.
EDITOR_GROUPS = (
    ('port', 'TCP / UDP ports', ()),
    ('dns', 'DNS', ('dns-a=', 'dns-aaaa=')),
    ('ntp', 'NTP', ('ntp-offset-ms=',)),
    ('sql', 'SQL health', ('sql-health=',)),
    ('vcenter', 'vCenter', ('vcenter-read=',)),
    ('hyperv', 'Hyper-V', ('hyperv-read=',)),
    ('azure', 'Azure health', ('azure-health=',)),
    ('cloud', 'Cloud read', ('cloud-read=',)),
    ('mail', 'Mail services', ('mail-check=',)),
    ('ldap', 'Directory (LDAP)', ('ldap-check=',)),
    ('script', 'Custom program sensors', ('script-check=',)),
    ('k8s', 'Kubernetes cluster', ('k8s-check=',)),
    ('radius', 'RADIUS', ('radius-check=',)),
    ('http_content', 'HTTP content / JSON', ('http-check=',)),
    ('process', 'Processes (SNMP)', ('process=',)),
    ('winservice', 'Windows services (SNMP)', ('winservice=',)),
    ('winperf', 'Windows CPU / memory / disk (SNMP)', ('winperf=',)),
)
EDITOR_FIELDS = ('monitor_editor', 'monitor_editor_token', 'monitor_replace',
                 'monitor_edit_http', 'monitor_edit_http_row', 'monitor_edit_http_status', 'monitor_edit_ntp_limit') + tuple('monitor_edit_'+kind for kind, _, _ in EDITOR_GROUPS)


def _editor_kind(token):
    lower = token.lower()
    return next((kind for kind, _, prefixes in EDITOR_GROUPS if lower.startswith(prefixes)), 'port')


def _editor_tokens(value):
    return [token for token in re.split(r'[,\s]+', value or '') if token]


def editor_session_key(sess, *, create=False):
    """Private per-session MAC key; do not reuse a browser-visible CSRF value."""
    import secrets
    if create:
        return sess.setdefault('_monitor_editor_key', secrets.token_hex(32))
    return sess.get('_monitor_editor_key', '')


def editor_snapshot(conn, device, session_key, *, validate=False):
    """Session-bound opaque snapshot of saved settings and their identities.

    Only the token leaves the server; raw settings are not included in the form.
    This is a stale-editor guard, not an authorization credential.
    """
    if not session_key:
        raise ValueError('Configuration editor not qualified.')
    with conn.read_transaction():
        return _editor_snapshot_rows(conn, device, session_key, validate=validate)


def _editor_snapshot_rows(conn, device, session_key, *, validate=False):
    """Read the same snapshot within a caller-owned database transaction."""
    import hmac
    if not session_key:
        raise ValueError('Configuration editor not qualified.')
    row = conn.execute('SELECT * FROM devices WHERE name=?', (device,)).fetchone() if device else None
    if device and row is None:
        raise ValueError('Saved device no longer exists.')
    dev = dict(row) if row else {}
    catalog = (_assert_config(conn, dev) if validate else _read_config(conn, device)) if row else {}
    snapshot = [device, dev, list(catalog.values())]
    data = json.dumps(snapshot, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    token = hmac.new(session_key.encode('utf-8'), ('monitor-editor-v1:'+data).encode('utf-8'), hashlib.sha256).hexdigest()
    return token, dev


class EditorConflict(ValueError):
    """A saved configuration or destination changed before publication."""


def require_editor_write_snapshot(conn, guard, destination, *, create_only):
    """Database-only final check under the existing SQLite write transaction.

    No external callbacks, credential access or new execution authority.
    """
    import hmac
    # On PostgreSQL the caller's inventory write transaction holds the shared
    # write fence, so this check and the write cannot interleave across nodes.
    if not getattr(conn, '_transaction_depth', 0):
        raise EditorConflict('Configuration write transaction unavailable.')
    source, session_key, token = guard
    if not create_only and source != destination:
        raise EditorConflict('Configuration identity changed.')
    try:
        current, _ = _editor_snapshot_rows(conn, source, session_key, validate=True)
        if not hmac.compare_digest(token, current):
            raise EditorConflict('Configuration changed; reload the editor.')
    except (ValueError, TypeError, UnicodeError):
        raise EditorConflict('Configuration changed; reload the editor.') from None
    if create_only and conn.execute('SELECT 1 FROM devices WHERE name=?', (destination,)).fetchone():
        raise EditorConflict('Destination already exists; reload the editor.')


def editor_token(conn, device, session_key):
    return editor_snapshot(conn, device, session_key)[0]


def _explicit_http_rows(dev):
    """Only unambiguous existing explicit rows; never create or retarget one."""
    if 'application' not in _config_types(dev):
        return []
    spec = dev.get('monitor_urls') or ''
    parts = re.split(r'([,\n])', spec)
    rows = []
    for index in range(0, len(parts), 2):
        text = parts[index]
        if not text.strip():
            continue
        match = re.fullmatch(r'(\s*)(\S+)(?:[ \t]+([0-9]{3}))?([ \t\r]*)', text)
        if not match:
            return []
        code = int(match[3]) if match[3] else None
        if code is not None and not 100 <= code <= 599:
            return []
        rows.append((index, match, code))
    parsed = appmon.parse_targets(spec, dev.get('host') or '')
    if (not rows or len(rows) > 32 or len(parsed) != len(rows) or
            len({url for url, _ in parsed}) != len(rows) or
            [code for _, _, code in rows] != [code for _, code in parsed]):
        return []
    return rows


def http_expectation_options(dev):
    """Redacted row ordinals and numeric expectations, not URL or credential data."""
    return [(i + 1, code) for i, (_, _, code) in enumerate(_explicit_http_rows(dev))]


def _require_expectation_scope(form, original, types, kind):
    """Typed expectations never add a check, change its host, or retarget a copy."""
    if (kind not in types or set(types) != _config_types(original) or
            form.get('monitor_replace') or form.get('copy_from', [''])[0] or
            form.get('host', [''])[0].strip() != original.get('host') or
            form.get('orig_name', [''])[0].strip() != original.get('name')):
        raise ValueError('Expectation-only edit requires unchanged saved scope.')


def ntp_expectation_option(dev):
    """Return only the numeric expectation for an existing valid check."""
    from . import ntp_adapter
    if 'system' not in _config_types(dev):
        return None
    return ntp_adapter.configured(dev).get(('ntp', ntp_adapter.TARGET))


def _replace_ntp_expectation(form, original, types):
    from . import ntp_adapter
    values = form.get('monitor_edit_ntp_limit', [])
    if len(values) > 1:
        raise ValueError('Ambiguous NTP expectation edit.')
    value = values[0] if values else ''
    if not value:
        return None
    _require_expectation_scope(form, original, types, 'system')
    old = ntp_expectation_option(original)
    if (old is None or not re.fullmatch(r'[0-9]{1,5}', value) or
            not 1 <= int(value) <= 60000):
        raise ValueError('Invalid existing NTP expectation.')
    spec = original.get('monitor_ports') or ''
    if int(value) == old:
        return spec
    pattern = r'(?<![^,\s])(' + re.escape(ntp_adapter.PREFIX) + r')[0-9]{1,5}(?![^,\s])'
    result, count = re.subn(pattern, lambda m: m[1] + value, spec, flags=re.IGNORECASE)
    if (count != 1 or ntp_adapter.configured(dict(original, monitor_ports=result), strict=True)
            != {('ntp', ntp_adapter.TARGET): int(value)}):
        raise ValueError('Invalid existing NTP expectation.')
    return result


def _replace_http_expectation(form, original, types):
    choices = form.get('monitor_edit_http_row', [])
    statuses = form.get('monitor_edit_http_status', [])
    if len(choices) > 1 or len(statuses) > 1:
        raise ValueError('Ambiguous status edit.')
    choice = choices[0] if choices else ''
    status = statuses[0] if statuses else ''
    if not choice:
        if status:
            raise ValueError('Select an existing status row.')
        return None
    if len(statuses) != 1:
        raise ValueError('Status value missing.')
    _require_expectation_scope(form, original, types, 'application')
    rows = _explicit_http_rows(original)
    if not re.fullmatch(r'[1-9][0-9]?', choice) or int(choice) > len(rows):
        raise ValueError('Invalid saved status row.')
    if status and (not re.fullmatch(r'[0-9]{3}', status) or not 100 <= int(status) <= 599):
        raise ValueError('Invalid expected HTTP status.')
    index, match, old_code = rows[int(choice)-1]
    new_code = int(status) if status else None
    spec = original.get('monitor_urls') or ''
    if new_code == old_code:
        return spec
    parts = re.split(r'([,\n])', spec)
    parts[index] = match[1] + match[2] + (' ' + status if status else '') + match[4]
    result = ''.join(parts)
    before = appmon.parse_targets(spec, original['host'])
    expected = list(before)
    expected[int(choice)-1] = (before[int(choice)-1][0], new_code)
    if appmon.parse_targets(result, original['host']) != expected:
        raise ValueError('Status edit changed saved target identity.')
    return result


def materialize_editor(form, original, types):
    """Return existing legacy fields from explicit whole-group replacements.

    Unselected groups retain their saved text; values are never implicitly added
    from an unselected input. Preserve the original string if nothing is changed.
    Only existing parser syntax is accepted, and no connection is performed.
    """
    allowed = {kind for kind, _, _ in EDITOR_GROUPS} | {'http'}
    if any(k in form for k in ('monitor_ports', 'monitor_urls')):
        raise ValueError('Mixed configuration fields.')
    selected = form.get('monitor_replace', [])
    if len(set(selected)) != len(selected) or not set(selected) <= allowed:
        raise ValueError('Invalid replacement selection.')
    fields = {}
    for kind in allowed:
        values = form.get('monitor_edit_'+kind, [])
        if len(values) > 1 or (kind not in selected and any(v.strip() for v in values)):
            raise ValueError('Ambiguous replacement.')
        if kind in selected:
            if len(values) != 1:
                raise ValueError('Replacement value missing.')
            if (kind == 'http' and 'application' not in types) or (kind != 'http' and 'system' not in types):
                raise ValueError('Replacement group is inactive.')
            fields[kind] = values[0]
    ports = original.get('monitor_ports') or ''
    changed = {kind for kind in fields if kind != 'http'}
    if changed:
        replacements = {kind: _editor_tokens(fields[kind]) for kind in changed}
        for kind, tokens in replacements.items():
            if any(_editor_kind(t) != kind or (kind == 'port' and not portmon.parse_ports(t)) for t in tokens):
                raise ValueError('Replacement contains a different or invalid check kind.')
        output, inserted = [], set()
        for token in _editor_tokens(ports):
            kind = _editor_kind(token)
            if kind not in changed:
                output.append(token)
            elif kind not in inserted:
                output.extend(replacements[kind]); inserted.add(kind)
        for kind, _, _ in EDITOR_GROUPS:
            if kind in changed and kind not in inserted:
                output.extend(replacements[kind])
        ports = ','.join(output)
    urls = fields.get('http', original.get('monitor_urls') or '')
    ntp_only = _replace_ntp_expectation(form, original, types)
    if ntp_only is not None:
        ports = ntp_only
    status_only = _replace_http_expectation(form, original, types)
    if status_only is not None:
        urls = status_only
    # Match the established application-only save path. Disabled kinds retain
    # their legacy data for mixed/network devices; no new execution is admitted.
    if set(types) == {'application'}:
        ports = ''
    return ports, urls
