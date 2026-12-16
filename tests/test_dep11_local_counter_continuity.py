"""Local saved interface evidence: display truncation is not continuity."""
import time
import pytest
from test_interface_channels import row, setup, save, console
from netconfig.interface_counters import derive

@pytest.mark.parametrize('field,prefix', [('name','a'*128), ('phys','b'*64)])
def test_changed_full_value_rebases_without_inventing_rate(field,prefix):
    a=derive(row(**{field:prefix+'1'}),None,100)
    b=derive(row(in_errors=100,**{field:prefix+'2'}),a,110)
    assert a['identity']==b['identity']
    assert a['continuity_digest']!=b['continuity_digest']
    assert b['generation']==a['generation']+1
    assert all(v is None for v in b['rates'].values())
    assert all(v is None for v in b['deltas'].values())
    c=derive(row(in_errors=110,**{field:prefix+'2'}),b,120)
    assert c['rates']['in_errors']==1


def test_legacy_snapshot_requires_one_new_baseline():
    a=derive(row(),None,100)
    a.pop('continuity_digest')
    b=derive(row(in_errors=15),a,110)
    assert b['rates']['in_errors'] is None
    assert b['generation']==a['generation']+1
    c=derive(row(in_errors=20),b,120)
    assert c['rates']['in_errors']==0.5


def test_site_exact_identity_contract_unchanged():
    a=derive(row(),None,100,exact_identity=True)
    b=derive(row(in_errors=20),a,110,exact_identity=True)
    assert 'continuity_digest' not in a and 'continuity_digest' not in b
    assert a['identity_digest']==b['identity_digest']
    assert b['rates']['in_errors']==1


def test_existing_local_channel_lifecycle_rebases_then_uses_fresh_delta(console):
    m=setup(console)
    at=time.time()-50
    prefix='a'*128
    save(m,[row(name=prefix+'1')],at)
    item=m.channels.for_device('sw','interface.status','1')
    m.channels.save_policy(item['id'],item['revision'],'oper',{'in_errors_ps':{'warning_above':0}},'test')
    save(m,[row(name=prefix+'2',in_errors=100,uptime_ticks=101000)],at+10)
    item=m.channels.for_device('sw','interface.status','1')
    assert item['values']['in_errors_ps'] is None
    assert not m.db.list_operational_alerts(state='OPEN')
    save(m,[row(name=prefix+'2',in_errors=110,uptime_ticks=102000)],at+20)
    item=m.channels.for_device('sw','interface.status','1')
    assert item['values']['in_errors_ps']==1
    alerts=m.db.list_operational_alerts(state='OPEN')
    assert len(alerts)==1 and alerts[0]['correlation_key']=='sensor:interface.errors|sw|1'
    save(m,[row(name=prefix+'2',in_errors=110,uptime_ticks=103000)],at+30)
    assert m.db.get_operational_alert(alerts[0]['id'])['state']=='RESOLVED'
