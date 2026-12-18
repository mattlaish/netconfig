"""Synthetic template-list presentation only; no runtime service or writes."""
import copy
import json
from types import SimpleNamespace

import pytest
from netconfig import web_optional as web


def test_snapshot_fields_are_not_effective_authority():
    data = {'tags': ['台北', '<script>'], 'monitor_ports': 'private-port-data',
            'monitor_urls': 'private-url-data', 'snmp_version': 'private-version',
            'netflow': True, 'ping_profile': {'private': 'value'}, 'secret_ref': 'private-ref'}
    before = copy.deepcopy(data)
    tags, fields = web.template_snapshot_summary(data)
    assert data == before
    assert '台北' in tags and '&lt;script&gt;' in tags and '<script>' not in tags
    assert all(x in fields for x in ('Port settings', 'URL settings', 'SNMP settings',
                                     'Flow setting recorded as on', 'Ping profile field recorded'))
    assert 'private' not in fields and 'private' not in tags


@pytest.mark.parametrize('data', [{}, {'tags': [], 'monitor_ports': '', 'monitor_urls': ' ',
                                   'snmp_version': None, 'netflow': False}, {'tags': None, 'netflow': 0}])
def test_empty_saved_values(data):
    tags, fields = web.template_snapshot_summary(data)
    assert 'None recorded' in tags
    assert 'No listed fields recorded' in fields


@pytest.mark.parametrize('tags', ['not-a-list', [None], [' '], {'secret': 'value'}])
def test_malformed_tag_shapes_not_rendered(tags):
    summary, fields = web.template_snapshot_summary({'tags': tags, 'monitor_ports': ['private'], 'netflow': 'private'})
    assert 'Unrecognized saved tags' in summary
    assert 'unrecognized value' in fields and 'private' not in fields


class Page(web.WebOptionalMixin):
    def __init__(self, enabled=True):
        self.manager = SimpleNamespace(settings={'optional_device_templates': enabled},
                                       inv=SimpleNamespace(all=lambda: [{'name': 'existing'}]),
                                       db=SimpleNamespace(dialect='sqlite', conn=SimpleNamespace(
                                           execute=lambda sql: SimpleNamespace(fetchall=lambda: [{'name': 'core'}]))))
    def _page(self, title, body, sess, **kwargs):
        return body
    def _send(self, body, status=200):
        self.response = status, body
    def _csrf_field(self):
        return ''


def test_existing_page_gate_and_snapshot_list(monkeypatch):
    calls = []
    item = {'name': 'example', 'revision': 'saved-revision', 'data': json.dumps({'tags': ['tag-one'], 'monitor_urls': 'not-a-live-target'})}
    monkeypatch.setattr(web, 'DeviceTemplates', lambda manager: SimpleNamespace(all=lambda: calls.append('all') or [item]))
    page = Page()
    page._templates_page({'role': 'viewer'})
    assert page.response[0] == 403 and not calls
    page.manager.settings['optional_device_templates'] = False
    page._templates_page({'role': 'admin'})
    assert page.response[0] == 403 and not calls
    page.manager.settings['optional_device_templates'] = True
    page._templates_page({'role': 'admin'})
    status, body = page.response
    assert status == 200 and calls == ['all']
    assert 'Saved tags' in body and 'Saved monitoring fields' in body
    assert '<li>tag-one</li>' in body and '<li>URL settings</li>' in body
    assert 'not effective policy' in body and 'running Sensors' in body
    assert 'not-a-live-target' not in body.split('<summary>Setup details</summary>')[0]
    assert 'Existing devices never inherit later template changes.' in body
    assert 'name=revision value="saved-revision"' in body
    assert 'Preview devices' in body


def test_empty_page_preserves_preset_form(monkeypatch):
    monkeypatch.setattr(web, 'DeviceTemplates', lambda manager: SimpleNamespace(all=lambda: []))
    page = Page()
    page._templates_page({'role': 'admin'})
    assert 'No saved templates' in page.response[1]
    assert 'Save starter preset' in page.response[1]
    assert 'Preview devices' not in page.response[1]
