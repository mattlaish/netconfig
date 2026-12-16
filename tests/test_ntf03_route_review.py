"""Read-only effective route plan; no endpoint credentials or delivery actions."""
import json
import pytest
from netconfig import notification_policy as np, notification_https as nh
from test_parity05_notification_policy import active_case, A, B, E
from test_parity05_route_plan import setup
from test_web_ux import console


def panel(console, alert, role='admin'):
    code, headers, page = console.request('GET', '/notification-policy?id='+str(alert['id']), token=console.session(role))
    assert code == 200 and headers['Cache-Control']=='no-store'
    return page.split('id="notification-route-review"',1)[1].split('</div>',1)[0]


def row(view, stage):
    return view.split(f'<th scope="row">{stage}</th>',1)[1].split('</tr>',1)[0]


def no_effects(m, monkeypatch):
    def fail(*args, **kwargs):
        pytest.fail('review attempted execution or read endpoint secret')
    monkeypatch.setattr(m.vault, 'notification_endpoint', fail)
    monkeypatch.setattr(nh, 'route_plan', fail)
    monkeypatch.setattr(nh, 'send', fail)
    monkeypatch.setattr(np, 'queue_due', fail)
    monkeypatch.setattr(m.alert_lifecycle, 'process_notifications', fail)
    tables=('operational_alerts','notification_deliveries','notification_recipient_receipts','notification_https_deliveries','notification_https_attempts','audit','notification_policy_revisions')
    def snapshot():
        return {table:[tuple(r) for r in m.db.conn.execute('SELECT * FROM '+table)] for table in tables}
    before=snapshot()
    return lambda: snapshot()==before


def test_smtp_full_plan_read_only(console,monkeypatch):
    monkeypatch.delenv(nh.INDEPENDENT_ENV,raising=False)
    monkeypatch.delenv(nh.ENV,raising=False)
    m,t,item,alert=active_case(console,monkeypatch,recipient_receipts=True,escalation_levels=[dict(after_seconds=240,recipients=[B]),dict(after_seconds=360,recipients=[A])])
    same=no_effects(m,monkeypatch)
    v=panel(console,alert)
    assert 'SMTP policy route' in v and A in row(v,'Opening')
    assert 'maximum 2' in row(v,'Reminder') and 'selected at delivery time' in row(v,'Reminder')
    for i,offset,address in ((1,120,E),(2,240,B),(3,360,A)):
        r=row(v,f'Escalation {i}');assert f'{offset} s after successful opening' in r and address in r
    assert 'Recovery delay' in row(v,'Recovery')
    assert 'Acknowledgement or resolution stops follow-ups' in v and 'not a historical admitted route' in v
    assert same()


def test_https_policy_offsets_and_aliases(console,monkeypatch):
    m,t,alert=setup(console,monkeypatch,{'default':['S','W'],'ALERT_ESCALATION':['T'],'ALERT_ESCALATION_3':['S']},https_escalation_seconds=[60,180,300])
    same=no_effects(m,monkeypatch); v=panel(console,alert)
    assert 'Independent HTTPS — current reviewed policy plan' in v
    assert 'S, W (default)' in row(v,'Opening') and 'T (explicit)' in row(v,'Escalation 1')
    assert '180 s' in row(v,'Escalation 2') and 'S, W (default)' in row(v,'Escalation 2')
    assert '300 s' in row(v,'Escalation 3') and 'S (explicit)' in row(v,'Escalation 3')
    assert 'https_escalation_seconds' in row(v,'Escalation 3') and 'S, W (default)' in row(v,'Recovery')
    assert 'hooks.slack.com' not in v and 'example.test' not in v
    assert same()


def test_fixed_alias_uses_ordinary_offsets(console,monkeypatch):
    m,t,alert=setup(console,monkeypatch,{'default':['S']},https_escalation_seconds=[60],escalation_seconds=120,escalation_recipients=[E])
    monkeypatch.setenv(nh.INDEPENDENT_ENV,'W')
    same=no_effects(m,monkeypatch);v=panel(console,alert)
    assert 'current fixed alias' in v and 'HTTPS alias: W' in row(v,'Opening')
    assert '120 s' in row(v,'Escalation 1') and 'Disabled' in row(v,'Escalation 2')
    assert same()


def test_scoped_origins_and_stale_binding(console,monkeypatch):
    m,t,alert=setup(console,monkeypatch,{'default':['S']},https_escalation_seconds=[60])
    dev=m.inv.get(alert['device']); data=json.loads(__import__('os').environ[np.ENV]); data['scope_overrides']=[dict(scope='device',target=alert['device'],binding=np.scope_binding('device',alert['device'],dev['host'],dev['created']),https_routes={'default':['T']},https_escalation_seconds=[120])]
    monkeypatch.setenv(np.ENV,json.dumps(data));same=no_effects(m,monkeypatch);v=panel(console,alert)
    assert 'T (default)' in row(v,'Opening') and 'https_routes: device:' in row(v,'Opening')
    assert '120 s' in row(v,'Escalation 1') and 'https_escalation_seconds: device:' in row(v,'Escalation 1')
    data['scope_overrides'][0]['binding']='0'*64;monkeypatch.setenv(np.ENV,json.dumps(data));v=panel(console,alert)
    assert 'S (default)' in row(v,'Opening') and 'https_routes: global' in row(v,'Opening')
    assert '60 s' in row(v,'Escalation 1') and same()


@pytest.mark.parametrize('mode',['BAD','@policy'])
def test_invalid_config_no_fallback(console,monkeypatch,mode):
    m,t,alert=setup(console,monkeypatch,{'default':['MISSING']})
    monkeypatch.setenv(nh.INDEPENDENT_ENV,mode);same=no_effects(m,monkeypatch);v=panel(console,alert)
    assert 'Invalid or unavailable HTTPS configuration' in v and 'No alternative route is inferred' in v
    assert '<table>' not in v and 'MISSING' not in v and same()


def test_disabled_and_permissions(console,monkeypatch):
    monkeypatch.delenv(nh.INDEPENDENT_ENV,raising=False);monkeypatch.delenv(nh.ENV,raising=False)
    m,t,item,alert=active_case(console,monkeypatch,max_repeats=0,escalation_seconds=0,escalation_recipients=[])
    m.settings['operational_notifications_enabled']=False
    same=no_effects(m,monkeypatch);v=panel(console,alert)
    assert 'Notifications setting: Off' in v and 'Disabled' in row(v,'Reminder')
    assert all('Disabled' in row(v,f'Escalation {i}') for i in (1,2,3))
    code,_,page=console.request('GET','/notification-policy?id='+str(alert['id']),token=console.session('viewer'))
    assert code==403 and 'Configured notification route plan' not in page
    assert same()


def test_companion_not_independent_and_historical_opening(console,monkeypatch):
    from test_parity05_https_email import case
    m,t,item,alert,mail=case(console,monkeypatch,('S','W'))
    monkeypatch.delenv(nh.INDEPENDENT_ENV,raising=False)
    monkeypatch.setattr(nh,'send',lambda *a:('ACCEPTED',200,None))
    opening=m.alert_lifecycle.process_notifications(now=t+1)[0]
    assert opening['state']=='SENT'
    # Change the configured mode AFTER historical SMTP admission; neither the
    # old receipts nor the opening's route authority may be reconstructed.
    same=no_effects(m,monkeypatch);v=panel(console,alert)
    assert 'configured companion aliases: S, W (conditional on tracked SMTP acceptance)' in v
    assert 'SMTP now' in row(v,'Opening') and 'Latest opening #'+str(opening['id'])+': SENT.' in v
    monkeypatch.setenv(nh.INDEPENDENT_ENV,'W');v=panel(console,alert)
    assert 'current fixed alias' in v and 'HTTPS alias: W' in row(v,'Opening')
    assert 'not a historical admitted route' in v and 'Historical delivery records remain authoritative' in v
    assert same()


def test_invalid_transport_metadata_is_not_rendered(console,monkeypatch):
    m,t,alert=setup(console,monkeypatch)
    monkeypatch.setenv(nh.ENV,'{"S":{"kind":"webhook","host":"secretFixture<script>"}}')
    same=no_effects(m,monkeypatch);v=panel(console,alert)
    assert 'Invalid or unavailable HTTPS configuration' in v
    assert 'secretFixture' not in v and '<script>' not in v and same()


def test_policy_off_has_no_plan(console,monkeypatch):
    m,t,item,alert=active_case(console,monkeypatch)
    monkeypatch.delenv(np.ENV)
    same=no_effects(m,monkeypatch)
    code,headers,page=console.request('GET','/notification-policy?id='+str(alert['id']),token=console.session())
    assert code==200 and headers['Cache-Control']=='no-store'
    assert 'Optional policy is off' in page and 'id="notification-route-review"' not in page and same()
