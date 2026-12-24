"""Saved configs are masked in every web view unless the role may reveal secrets."""
import pytest

from netconfig import config_search, store as store_mod
from test_web_ux import console, _device  # noqa: F401

OLD = 'hostname core1\nsnmp-server community oldsecret RO\nusername ops secret 5 $1$hash\n'
NEW = ('hostname core1\nsnmp-server community newsecret RO\nusername ops secret 5 $1$hash\n'
       '-----BEGIN RSA PRIVATE KEY-----\nMIIEkeybody\n-----END RSA PRIVATE KEY-----\n')
SECRETS = ('oldsecret', 'newsecret', '$1$hash', 'MIIEkeybody')


@pytest.fixture
def device(console, monkeypatch):
    m = console.m
    _device(m, 'core1', '192.0.2.1')
    for stamp, text in (('20260101T000000Z', OLD), ('20260102T000000Z', NEW)):
        monkeypatch.setattr(store_mod, '_utc_stamp', lambda s=stamp: s)
        m.store.save('core1', text)
    m.store.set_baseline('core1', '20260101T000000Z.cfg')
    return m


@pytest.mark.parametrize('role', ['viewer', 'operator', 'approver'])
def test_every_web_view_is_masked_without_reveal(console, device, role):
    token = console.session(role)
    pages = [
        console.request('GET', '/raw?name=core1', token=token),
        console.request('GET', '/raw?name=core1&version=20260101T000000Z.cfg', token=token),
        console.request('GET', '/diff?name=core1&a=20260101T000000Z.cfg&b=20260102T000000Z.cfg', token=token),
        console.request('GET', '/device?name=core1', token=token),
    ]
    for status, _, body in pages:
        assert status == 200
        assert not any(s in body for s in SECRETS), body
    assert '<scrubbed:snmp>' in pages[0][2] and 'hostname core1' in pages[0][2]
    assert 'Secrets are shown masked' in pages[3][2]


def test_admin_still_sees_the_saved_text(console, device):
    token = console.session('admin')
    status, _, body = console.request('GET', '/raw?name=core1', token=token)
    assert status == 200 and body == NEW


def test_changed_secret_shows_as_changed_without_values():
    diff = store_mod.ConfigStore._unified(OLD, NEW, 'core1')
    masked = config_search.viewable_diff('viewer', diff)
    assert '-snmp-server community <scrubbed:snmp> RO' in masked
    assert '+snmp-server community <scrubbed:snmp> RO' in masked
    assert '+<scrubbed:privkey>' in masked and not any(s in masked for s in SECRETS)
    assert config_search.viewable_diff('admin', diff) == diff


def test_masked_text_keeps_line_count_and_trailing_newline():
    masked = config_search.viewable_text('viewer', NEW)
    assert masked.endswith('\n') and masked.count('\n') == NEW.count('\n')
    assert config_search.viewable_text('viewer', None) is None


@pytest.mark.parametrize('line,expected', [
    ('username ops secret 5 $1$abc', 'username ops secret 5 <scrubbed:hash>'),
    ('username ops privilege 15 secret 9 $9$abc', 'username ops privilege 15 secret 9 <scrubbed:hash>'),
    ('enable secret 9 $9$abc', 'enable secret 9 <scrubbed:hash>'),
    ('username ops password 7 0822455D0A16', 'username ops password 7 <scrubbed:password7>'),
    ('username ops password 0 plain', 'username ops password 0 <scrubbed:password>'),
    ('service password-encryption', 'service password-encryption'),
    ('security passwords min-length 8', 'security passwords min-length 8'),
])
def test_username_secrets_are_masked(line, expected):
    from netconfig.scrub import scrub
    assert scrub(line)[0] == expected
