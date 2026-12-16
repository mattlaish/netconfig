"""Offline synthetic evidence only; no collection or topology inference changes."""
import http.client
import time

import pytest
from netconfig.manager import Manager
from netconfig.apitokens import ApiTokens
from netconfig.web_ui import _topology_canvas_edges
from test_mc6_l3_topology_followup import _add, _api, _start_api


@pytest.fixture
def saved(tmp_path):
    m = Manager(str(tmp_path / 'home'))
    _add(m, 'fixture', '192.0.2.10')
    now = time.time()
    # Two observations of one existing subnet; newest first, older one expired.
    for address, age in [('192.0.2.10', 5), ('192.0.2.11', 7200)]:
        m.db.conn.execute(
            "INSERT INTO l3_interface_observations(tenant_id,device,vrf,interface,ip_address,prefix_length,network_prefix,source_kind,collection_id,evidence_ref,observed_ts,received_ts,max_age_seconds) "
            "VALUES('default','fixture','default','fixture-port',?,24,'192.0.2.0/24','MANUAL','','fixture',?,?,3600)",
            (address, now-age, now-age))
    m.db.conn.execute(
        "INSERT INTO l3_route_observations(device,destination_prefix,protocol,terminal,observed_ts,received_ts,max_age_seconds) "
        "VALUES('fixture','198.51.100.0/24','CONNECTED',1,?,?,3600)", (now-7200,now-7200))
    m.db.conn.commit()
    try:
        yield m, now
    finally:
        m.close()


def test_saved_freshness_metadata_preserves_filters_and_rows(saved):
    m, now = saved
    before = (m.l3_topology.interfaces(), m.l3_topology.routes())
    default = m.l3_topology.graph(now=now)
    historical = m.l3_topology.graph(now=now, include_stale=True)
    assert default['summary']['stale_routes_excluded'] == 1
    assert default['summary']['stale_interfaces_excluded'] == 1
    assert historical['summary']['stale_routes_excluded'] == 0
    assert historical['summary']['stale_routes_observed'] == 1
    assert historical['summary']['stale_interfaces_observed'] == 1
    assert [e['freshness_state'] for e in default['edges']] == ['FRESH']
    assert {e['freshness_state'] for e in historical['edges']} == {'MIXED', 'STALE'}
    assert (m.l3_topology.interfaces(), m.l3_topology.routes()) == before


@pytest.mark.parametrize('reverse', [False, True])
def test_reciprocal_canvas_does_not_mask_stale_metadata(reverse):
    rows = [dict(kind='NEXT_HOP', **{'from':'fixture-a', 'to':'fixture-b'}, vrf='default', fresh=True, freshness_state='FRESH'),
            dict(kind='NEXT_HOP', **{'from':'fixture-b', 'to':'fixture-a'}, vrf='default', fresh=False, freshness_state='STALE')]
    if reverse:
        rows.reverse()
    canvas = _topology_canvas_edges(rows, show_shared_nexthops=True)
    assert len(canvas) == 1
    assert canvas[0]['freshness_state'] == 'MIXED'
    assert {r['freshness_state'] for r in rows} == {'FRESH', 'STALE'}


def test_existing_views_and_api_label_stale_without_io(saved, monkeypatch):
    import netconfig.web as web
    m, _ = saved
    def refuse(*a, **k):
        raise AssertionError('unexpected device I/O')
    monkeypatch.setattr(m, '_connect', refuse)
    allowed = ApiTokens(m.db.conn).create('fixture-reader', {'topology:read'}, created_by='fixture', role='viewer')[1]
    denied = ApiTokens(m.db.conn).create('fixture-denied', {'inventory:read'}, created_by='fixture', role='viewer')[1]
    web._SESSIONS.clear()
    web._SESSIONS['fixture-viewer'] = {'username':'viewer','role':'viewer','csrf':'x','created':time.time()}
    server, thread = _start_api(m)
    def page(path):
        conn = http.client.HTTPConnection('127.0.0.1', server.server_address[1], timeout=5)
        try:
            conn.request('GET', path, headers={'Cookie':'ncsid=fixture-viewer'})
            response = conn.getresponse()
            assert response.status == 200
            return response.read().decode()
        finally:
            conn.close()
    try:
        status, value = _api(server, allowed, '/api/v1/topology/l3?include_stale=1')
        assert status == 200
        assert {e['freshness_state'] for e in value['edges']} == {'MIXED','STALE'}
        assert _api(server, denied, '/api/v1/topology/l3?include_stale=1')[0] == 403
        default = page('/topology?view=combined&show_unconnected=1')
        assert '1 outdated interface observation(s)' in default
        assert 'view=combined&amp;show_unconnected=1&amp;include_stale=1' in default
        for view in ('l3','combined'):
            body = page('/topology?view='+view+'&include_stale=1')
            assert 'Historical evidence is not current forwarding proof.' in body
            assert 'MIXED freshness' in body
            assert 'STALE freshness' in body
        body = page('/topology?view=l3&include_stale=1')
        assert 'topology-edge l3-connected freshness-stale' in body
        assert 'topology-edge l3-connected freshness-mixed' in body
    finally:
        server.shutdown(); server.server_close(); thread.join(timeout=5)
        web._SESSIONS.clear()
