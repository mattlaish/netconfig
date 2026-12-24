"""CFG-02 config archive search: read-only, bounded, permission and redaction aware."""
import os

import pytest

from netconfig import config_search, store as store_mod
from test_web_ux import console, _device  # noqa: F401


def saved(m, name, text, stamp, monkeypatch):
    monkeypatch.setattr(store_mod, '_utc_stamp', lambda: stamp)
    m.store.save(name, text)


@pytest.fixture
def archive(console, monkeypatch):
    m = console.m
    _device(m, 'core1', '192.0.2.1')
    _device(m, 'edge1', '192.0.2.2')
    saved(m, 'core1', 'hostname core1\ninterface Vlan10\n description Users\n', '20260101T000000Z', monkeypatch)
    saved(m, 'core1', 'hostname core1\ninterface Vlan20\n description Servers\nsnmp-server community s3cret RO\n',
          '20260301T000000Z', monkeypatch)
    saved(m, 'edge1', 'hostname edge1\ninterface Vlan20\n', '20260201T000000Z', monkeypatch)
    return m


def test_newest_versions_only_by_default_and_history_on_request(archive):
    found = config_search.search(archive, 'viewer', 'vlan')
    assert {(r['device'], r['line']) for r in found['results']} == {('core1', 'interface Vlan20'), ('edge1', 'interface Vlan20')}
    found = config_search.search(archive, 'viewer', 'Vlan10', history=True)
    assert [(r['device'], r['when'], r['line_no']) for r in found['results']] == [('core1', '2026-01-01 00:00:00Z', 2)]
    assert config_search.search(archive, 'viewer', 'vlan10')['results'] == []


def test_case_device_and_date_filters(archive):
    assert config_search.search(archive, 'viewer', 'vlan20', case_sensitive=True)['results'] == []
    assert len(config_search.search(archive, 'viewer', 'Vlan20', case_sensitive=True)['results']) == 2
    assert {r['device'] for r in config_search.search(archive, 'viewer', 'vlan', device='edge1')['results']} == {'edge1'}
    found = config_search.search(archive, 'viewer', 'hostname', history=True, since='2026-02-01', until='2026-02-28')
    assert [(r['device'], r['when']) for r in found['results']] == [('edge1', '2026-02-01 00:00:00Z')]
    # The "to" day is inclusive.
    assert config_search.search(archive, 'viewer', 'hostname', history=True, until='2026-01-01')['results'][0]['device'] == 'core1'


def test_secret_values_are_never_searchable_or_shown_without_reveal(archive):
    assert config_search.search(archive, 'viewer', 's3cret')['results'] == []
    assert config_search.search(archive, 'approver', 's3cret')['results'] == []
    admin = config_search.search(archive, 'admin', 's3cret')
    assert [r['line'] for r in admin['results']] == ['snmp-server community <scrubbed:snmp> RO']
    assert not admin['matched_redacted_only']
    # The masked keyword itself stays searchable for everyone.
    assert config_search.search(archive, 'viewer', 'snmp-server community')['results'][0]['line_no'] == 4


def test_private_key_blocks_masked_and_line_numbers_kept():
    lines = ['a', '-----BEGIN RSA PRIVATE KEY-----', 'MIIEsecretbody', 'moresecret', '-----END RSA PRIVATE KEY-----', 'b']
    shown = config_search.redacted_lines(lines)
    assert len(shown) == len(lines) and shown[0] == 'a' and shown[-1] == 'b'
    assert not any('secret' in line for line in shown)
    assert shown[4] == '-----END RSA PRIVATE KEY-----'


@pytest.mark.parametrize('kwargs,message', [
    (dict(query='x'), 'characters'), (dict(query='ab\x07'), 'control'),
    (dict(query='host', since='2026/01/01'), 'YYYY-MM-DD'), (dict(query='host', since='2026-02-30'), 'Invalid'),
    (dict(query='host', since='2026-03-01', until='2026-02-01'), 'before'),
    (dict(query='host', device='missing'), 'inventory'),
])
def test_invalid_input_refused(archive, kwargs, message):
    query = kwargs.pop('query')
    with pytest.raises(ValueError, match=message):
        config_search.search(archive, 'viewer', query, **kwargs)


def test_unknown_role_refused(archive):
    with pytest.raises(PermissionError):
        config_search.search(archive, 'guest', 'host')


def test_limits_and_oversized_files(archive, monkeypatch):
    monkeypatch.setattr(config_search, 'MAX_PER_FILE', 1)
    found = config_search.search(archive, 'viewer', 'er', device='core1')
    assert len(found['results']) == 1 and found['truncated']
    monkeypatch.setattr(config_search, 'MAX_FILE_BYTES', 10)
    found = config_search.search(archive, 'viewer', 'hostname')
    assert found['results'] == [] and found['files_scanned'] == 0 and len(found['notes']) == 2


def test_search_never_creates_archive_directories(archive):
    _device(archive, 'never-collected', '192.0.2.9')
    config_search.search(archive, 'viewer', 'hostname')
    assert not os.path.exists(os.path.join(archive.store.root, 'never-collected'))


def test_web_page_escapes_highlights_and_links(console, archive, monkeypatch):
    saved(archive, 'edge1', 'hostname edge1\nbanner <script>alert(1)</script>\n', '20260401T000000Z', monkeypatch)
    token = console.session('viewer')
    status, _, body = console.request('GET', '/config-search?q=script', token=token)
    assert status == 200 and '<script>alert' not in body and '&lt;<mark>script</mark>&gt;' in body
    status, _, body = console.request('GET', '/config-search?q=s3cret', token=token)
    assert status == 200 and 'No matches.' in body and 's3cret' not in body.replace('value="s3cret"', '')
    assert console.request('GET', '/config-search?q=host&from=bad', token=token)[0] == 400
    assert 'href="/config-search"' in console.request('GET', '/', token=token)[2]
    assert '/config-search?q=edge1' in console.request('GET', '/search?q=edge1', token=token)[2]
