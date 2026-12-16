"""Configuration-only shared parser tests, with no collection or credential access."""
import pytest
from netconfig import monitor, monitor_checks, monitor_schedule


def test_shared_config_matches_legacy_saved_identity_and_existing_jobs():
    dev=dict(name='fixture',host='service.example.test',device_type='system,application',
             monitor_ports='tcp/25,dns-a=192.0.2.7 dns-aaaa=2001:db8::7',
             monitor_urls='https://service.example.test/health 200')
    expected={('port','tcp/25'):None,('dns','dns/a'):'192.0.2.7',
              ('dns','dns/aaaa'):'2001:db8::7',('http','https://service.example.test/health'):200}
    assert monitor.saved_check_targets(dev)==expected
    assert monitor_checks.advanced_checks(dev,strict=True)=={k:v for k,v in expected.items() if k[0]=='dns'}
    assert {(j['kind'],j['target']):j.get('expected') for j in monitor_schedule.jobs_for(dev)}==expected
    assert {j['kind'] for j in monitor_schedule.jobs_for(dev,central=False)}=={'port','http'}


def test_invalid_adapter_stays_excluded_and_editor_rejects():
    dev=dict(name='fixture',host='service.example.test',device_type='system',monitor_ports='25,dns-a=bad')
    assert monitor.saved_check_targets(dev)=={('port','tcp/25'):None}
    with pytest.raises(ValueError,match='DNS check'):
        monitor_checks.advanced_checks(dev,strict=True)


def test_existing_application_identity_default_and_last_expectation():
    dev=dict(name='fixture',host='service.example.test',device_type='application',monitor_urls='')
    assert monitor.saved_check_targets(dev)=={('http','https://service.example.test/'):None}
    dev['monitor_urls']='https://service.example.test/ 200,https://service.example.test/ 204'
    assert monitor.saved_check_targets(dev)=={('http','https://service.example.test/'):204}
    # Preserve the pre-existing scheduler list vs saved-map distinction; no new job is created.
    assert [j['expected'] for j in monitor_schedule.jobs_for(dev)]==[200,204]
