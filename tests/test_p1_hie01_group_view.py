"""Synthetic read-only presentation tests; no network or runtime initialization."""
from html.parser import HTMLParser
from netconfig.web_group_view import ordinary_unassigned, policy_tree, site_members, site_unassigned
import pytest


class Links(HTMLParser):
    def __init__(self, markup):
        super().__init__()
        self.links = []
        self.feed(markup)

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            self.links.append(dict(attrs)['href'])


GROUPS = [{'name': 'root', 'members': []},
          {'name': 'leaf', 'members': ['a', 'b']},
          {'name': 'other', 'members': ['a']}]
DEVICES = ['a', 'b', 'c']


def test_classification_is_not_selected_parent():
    assert Links(ordinary_unassigned(GROUPS, DEVICES)).links == ['/device?name=c']
    view = policy_tree(GROUPS, DEVICES, [{'name': 'leaf', 'parent_name': 'root'}],
                       [{'device': 'a', 'group_name': 'leaf'}])
    assert 'Group: root' in view and 'Group: leaf' in view
    assert view.index('Group: root') < view.index('Group: leaf') < view.index('No selected policy parent')
    assert sorted(Links(view).links) == ['/device?name=a', '/device?name=b', '/device?name=c']
    assert Links(view.split('No selected policy parent')[1]).links == ['/device?name=b', '/device?name=c']


@pytest.mark.parametrize('parents,selected', [
    ([{'name': 'root', 'parent_name': 'leaf'}, {'name': 'leaf', 'parent_name': 'root'}], []),
    ([{'name': 'leaf', 'parent_name': 'missing'}], []),
    ([], [{'device': 'b', 'group_name': 'other'}]),
    ([], [{'device': 'missing', 'group_name': 'leaf'}]),
    ([{'name': 'leaf', 'parent_name': None}]*2, []),
    ([], [{'device': 'a', 'group_name': 'leaf'}]*2),
])
def test_inconsistent_records_refuse_tree(parents, selected):
    view = policy_tree(GROUPS, DEVICES, parents, selected)
    assert 'unavailable' in view and not Links(view).links


def test_depth_bound():
    groups = [{'name': str(i), 'members': []} for i in range(9)]
    rows = [{'name': str(i), 'parent_name': str(i-1)} for i in range(1, 9)]
    assert 'unavailable' in policy_tree(groups, [], rows, [])
    assert 'unavailable' not in policy_tree(groups[:8], [], rows[:7], [])


def test_empty_and_explicit_no_parent():
    assert 'No groups' in policy_tree([], [], [], [])
    view = policy_tree(GROUPS, DEVICES, [], [{'device': 'a', 'group_name': None}])
    assert sorted(Links(view.split('No selected policy parent')[1]).links) == ['/device?name=a', '/device?name=b', '/device?name=c']


def test_site_roster_and_unassigned_are_separate():
    sites = [{'devices': ['a', 'b']}]
    assert Links(site_members(sites[0]['devices'])).links == ['/device?name=a', '/device?name=b']
    assert Links(site_unassigned(sites, DEVICES)).links == ['/device?name=c']
    assert 'does not establish central check ownership' in site_unassigned(sites, DEVICES)


def test_escaping_and_fixed_relative_destination():
    value = '<script> & "台北"'
    view = policy_tree([{'name': value, 'members': [value]}], [value], [],
                       [{'device': value, 'group_name': value}])
    assert '<script>' not in view and '&lt;script&gt;' in view
    assert Links(view).links == ['/device?name=%3Cscript%3E+%26+%22%E5%8F%B0%E5%8C%97%22']
    assert '<script>' not in site_members([value])


def test_existing_groups_page_integration(monkeypatch):
    from types import SimpleNamespace
    from netconfig import web, monitor_inheritance, local_channel_batches

    class Rows:
        def execute(self, sql):
            if sql == 'SELECT * FROM monitor_group_policies ORDER BY name':
                result = [{'name': 'leaf', 'parent_name': 'root', 'interval_seconds': None, 'link_delay_seconds': None}]
            elif sql == 'SELECT * FROM monitor_device_policies ORDER BY device':
                result = [{'device': 'a', 'group_name': 'leaf', 'interval_seconds': None, 'link_delay_seconds': None}]
            else:
                raise AssertionError('Unexpected database access')
            return SimpleNamespace(fetchall=lambda: result)

    groups = [dict(g, description='') for g in GROUPS]
    m = SimpleNamespace(inv=SimpleNamespace(groups=lambda: groups, all=lambda: [{'name': n} for n in DEVICES]),
                        settings={'workspace_alerts': 'off', 'optional_site_collectors': True, 'optional_policy_inheritance': True},
                        db=SimpleNamespace(dialect="sqlite", conn=Rows()))
    monkeypatch.setattr(monitor_inheritance, 'effective_map', lambda *a, **k: {})
    monkeypatch.setattr(monitor_inheritance, 'latest_revision', lambda *a: None)
    # This is a narrow presentation fixture: preserve the unexpected-SQL
    # guard and substitute only the independent history read service.
    history_calls = []
    def empty_history(manager, actor):
        assert manager is m and actor == 'tester'
        history_calls.append(actor)
        return []
    monkeypatch.setattr(local_channel_batches, 'history', empty_history)
    page = SimpleNamespace(manager=m, _page=lambda title, body, sess, **k: body, _send=lambda body: body,
                           _csrf_field=lambda: '')
    page._send = lambda body: setattr(page, 'body', body)
    web.Console._groups_page(page, {'role': 'viewer'})
    viewer = page.body
    assert 'Configured policy hierarchy' in viewer
    assert 'Site assignments (separate roster)' not in viewer
    assert 'Saved Channel batch history and recovery' not in viewer
    assert not history_calls
    web.Console._groups_page(page, {'role': 'admin', 'username': 'tester'})
    admin = page.body
    assert 'Site assignments (separate roster)' in admin
    assert 'Configured policy hierarchy' in admin
    assert 'Saved Channel batch history and recovery' in admin
    assert history_calls == ['tester']
    m.settings['optional_policy_inheritance'] = False
    m.settings['optional_site_collectors'] = False
    web.Console._groups_page(page, {'role': 'admin', 'username': 'tester'})
    disabled = page.body
    assert 'Configured policy hierarchy' not in disabled
    assert 'Site assignments (separate roster)' not in disabled
    assert 'No ordinary group membership' in disabled
    assert 'Saved Channel batch history and recovery' not in disabled
    assert history_calls == ['tester']


def test_existing_site_page_admin_and_feature_boundary(monkeypatch):
    from types import SimpleNamespace
    from netconfig import web_optional, site_collectors, site_stop_checks
    calls = []
    site = {'site': 's', 'label': 'Site S', 'devices': ['a'], 'status': 'Off', 'dropped': 0, 'enabled': False}
    monkeypatch.setattr(site_collectors, 'Sites', lambda manager: SimpleNamespace(all=lambda: calls.append('roster') or [site]))
    monkeypatch.setattr(site_stop_checks, 'central', lambda manager: False)

    class Page(web_optional.WebOptionalMixin):
        manager = SimpleNamespace(settings={'workspace_alerts': 'off', 'optional_site_collectors': True},
                                  inv=SimpleNamespace(all=lambda: [{'name': n} for n in DEVICES]))
        def _page(self, title, body, sess, **kw):
            return body
        def _send(self, body, status=200, **kw):
            self.response = status, body
        def _csrf_field(self):
            return ''

    p = Page()
    p._sites_page({'role': 'viewer'})
    assert p.response[0] == 403 and not calls
    p.manager.settings['optional_site_collectors'] = False
    p._sites_page({'role': 'admin'})
    assert p.response[0] == 403 and not calls
    p.manager.settings['optional_site_collectors'] = True
    p._sites_page({'role': 'admin'})
    assert p.response[0] == 200 and calls == ['roster']
    assert 'No recorded Site assignment' in p.response[1]
    assert '/device?name=a' in p.response[1] and '/device?name=c' in p.response[1]


def test_groups_page_real_sqlite_history_boundary(tmp_path):
    """Exercise the actual history read, without mocking authorization or starting a server."""
    from types import SimpleNamespace
    from netconfig.db import Database
    from netconfig.inventory import Inventory
    from netconfig.users import Users
    from netconfig import web

    db = Database(str(tmp_path / 'groups.sqlite'))
    try:
        inv = Inventory(db.conn)
        users = Users(db.conn)
        users.create('tester', 'synthetic-password-1', role='admin')
        users.create('reader', 'synthetic-password-2', role='viewer')
        inv.add_group('root')
        m = SimpleNamespace(db=db, inv=inv, settings={
            'workspace_alerts': 'off', 'optional_site_collectors': False,
            'optional_policy_inheritance': True, 'monitor_poll_interval': 60})
        page = SimpleNamespace(manager=m, _page=lambda title, body, sess, **k: body,
                               _csrf_field=lambda: '')
        page._send = lambda body: setattr(page, 'body', body)
        def snapshot():
            return [list(map(dict, db.conn.execute('SELECT * FROM ' + table).fetchall()))
                    for table in ('audit', 'monitor_group_policies',
                                  'monitor_device_policies', 'local_channel_policy_batches')]
        before = snapshot()
        web.Console._groups_page(page, {'role': 'admin', 'username': 'tester'})
        assert 'Configured policy hierarchy' in page.body
        assert 'Saved Channel batch history and recovery' in page.body
        assert 'Local Channel batch history unavailable' not in page.body
        web.Console._groups_page(page, {'role': 'viewer', 'username': 'reader'})
        assert 'Configured policy hierarchy' in page.body
        assert 'Saved Channel batch history and recovery' not in page.body
        # A stale admin presentation role cannot authorize the real history read.
        web.Console._groups_page(page, {'role': 'admin', 'username': 'reader'})
        assert 'Local Channel batch history unavailable' in page.body
        assert 'Saved Channel batch history and recovery' not in page.body
        m.settings['optional_policy_inheritance'] = False
        web.Console._groups_page(page, {'role': 'admin', 'username': 'tester'})
        assert 'Configured policy hierarchy' not in page.body
        assert 'Saved Channel batch history and recovery' not in page.body
        assert snapshot() == before
    finally:
        db.conn.close()
