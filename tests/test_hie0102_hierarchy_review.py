"""Local saved hierarchy review only; no runtime or live network work."""
import json
from urllib.parse import urlencode
import pytest
from test_web_ux import console
from test_parity03_inheritance_discovery import setup, apply
from netconfig import hierarchy_review as review, monitor_inheritance as policy


def configured(console):
    m=setup(console)
    policy.apply(m,policy.preview(m,'group','root',seconds=120,link_delay=45),'tester')
    apply(m,'group','leaf','root')
    apply(m,'device','a','leaf')
    return m


def query(kind='device',name='a'):
    return '/groups?'+urlencode({'policy_review':kind,'policy_target':name})


def test_device_chain_and_effective_source(console):
    m=configured(console)
    result=review.review(m,'tester','device','a')
    assert [(r['kind'],r['name']) for r in result['chain']]==[('device','a'),('group','leaf'),('group','root'),('global','global')]
    assert result['interval']==policy.effective(m,'a')=={'seconds':120,'source':'group:root'}
    assert result['link_delay']==policy.effective_link_delay(m,'a')=={'seconds':45,'source':'group:root'}
    assert result['history'][0]['latest_exact_current'] is True
    assert result['history'][0]['prior']==['',None,None]
    assert result['history'][0]['after_values']=='Unavailable (digest only)'
    assert 'other' not in [r['name'] for r in result['chain']]


def test_group_without_members_is_configured_fallback(console):
    m=configured(console)
    result=review.review(m,'tester','group','root')
    assert result['authority']=='group-fallback-only' and result['device_enabled'] is None
    assert result['interval']=={'seconds':120,'source':'group:root'}
    assert not result['history'][0]['latest_exact_current']


def test_global_off_retains_dormant_source_and_zero_quiet_period(console):
    m=configured(console)
    policy.apply(m,policy.preview(m,'device','a','leaf',90,link_delay=0),'tester')
    m.settings['monitor_poll_interval']=0
    result=review.review(m,'tester','device','a')
    assert result['background_off'] and result['interval']=={'seconds':0,'source':'global (background off)'}
    assert result['configured_interval']=={'seconds':90,'source':'device:a'}
    assert result['link_delay']=={'seconds':0,'source':'device:a'}
    assert not result['history'][0]['latest_exact_current']


def test_site_managed_does_not_claim_central_authority(console):
    from netconfig.site_collectors import Sites
    m=configured(console);m.settings['optional_site_collectors']=True
    Sites(m).configure('remote','Remote',['a'],'tester')
    result=review.review(m,'tester','device','a')
    assert result['authority']=='site-managed' and result['interval']=={'seconds':60,'source':'site-managed (not inherited)'}
    assert result['configured_interval']['seconds']==120


def test_disabled_device_still_not_runtime_proof(console):
    m=configured(console);m.inv.upsert(name='a',enabled=False)
    result=review.review(m,'tester','device','a')
    assert result['device_enabled'] is False and result['interval']['seconds']==120


def test_retained_prior_not_reconstructed_and_exact_latest_only(console):
    m=configured(console);apply(m,'device','a','leaf',90);apply(m,'device','a','leaf',180)
    r=review.review(m,'tester','device','a')
    assert [x['prior'][1] for x in r['history']]==[90,None,None]
    assert [x['latest_exact_current'] for x in r['history']]==[True,False,False]
    assert r['current'][1]==180
    apply(m,'device','b','leaf',80)
    assert not any(x['latest_exact_current'] for x in review.review(m,'tester','device','a')['history'])


def test_same_label_different_scope_not_joined(console):
    m=configured(console);m.inv.add_group('a');apply(m,'group','a',seconds=70)
    assert len(review.review(m,'tester','device','a')['history'])==1
    assert review.review(m,'tester','group','a')['history'][0]['prior']==['',None,None]


@pytest.mark.parametrize('bad',[{'extra':'secret'}, {'before':['',True,None]}, {'after_revision':'bad'}, {'name':'other'}, {'before':['',None,301]}])
def test_malformed_saved_audit_fails_closed(console,bad):
    m=configured(console);r=policy.latest_revision(m);data=json.loads(r['detail']);data.update(bad)
    m.db.conn.execute('UPDATE audit SET detail=? WHERE id=?',(json.dumps(data,sort_keys=True),r['id']));m.db.conn.commit()
    with pytest.raises(ValueError,match='audit cannot be verified'):
        review.review(m,'tester','device','a')


def test_corrupt_hierarchy_refused(console):
    m=configured(console);m.db.conn.execute("UPDATE monitor_group_policies SET parent_name='leaf' WHERE name='root'");m.db.conn.commit()
    with pytest.raises(ValueError,match='cycle'):
        review.review(m,'tester','device','a')


def test_missing_and_disabled_actor_and_feature(console):
    m=configured(console)
    with pytest.raises(PermissionError):
        review.review(m,'missing','device','a')
    m.users.set_disabled('tester',True)
    with pytest.raises(PermissionError):
        review.review(m,'tester','device','a')
    m.users.set_disabled('tester',False)
    with pytest.raises(ValueError,match='no longer exists'):
        review.review(m,'tester','device','missing')
    m.settings['optional_policy_inheritance']=False
    with pytest.raises(ValueError):
        review.review(m,'tester','device','a')


def test_snapshot_read_only_no_new_audit_or_settings(console):
    m=configured(console);conn=m.db.conn
    def state():
        return [list(map(dict,conn.execute('SELECT * FROM '+t).fetchall())) for t in ('audit','monitor_group_policies','monitor_device_policies','monitor_service_cadence','channel_sensors')]
    before=state();review.review(m,'tester','device','a');assert state()==before


def test_web_existing_groups_entry_and_no_store(console):
    m=configured(console);token=console.session()
    code,_,body=console.request('GET','/groups',token=token)
    assert code==200 and 'Review saved hierarchy' in body
    code,headers,body=console.request('GET',query(),token=token)
    assert code==200 and headers['Cache-Control']=='no-store'
    assert 'Hierarchy source and retained revision review' in body and 'group:root' in body and 'Historical after-values were not stored' in body
    assert '192.0.2.' not in body and 'tcp/25' not in body
    assert console.request('GET',query(),token=console.session('viewer'))[0]==403
    assert console.request('GET',query()+'&policy_target=b',token=token)[0]==409
    assert console.request('GET',query(name='missing'),token=token)[0]==409
    m.settings['optional_policy_inheritance']=False
    assert console.request('GET',query(),token=token)[0]==403


def test_bad_timestamp_is_refused(console):
    m=configured(console);r=policy.latest_revision(m)
    m.db.conn.execute('UPDATE audit SET ts=? WHERE id=?',(1e20,r['id']));m.db.conn.commit()
    with pytest.raises(ValueError,match='audit cannot be verified'):
        review.review(m,'tester','device','a')


def test_history_bound_and_no_inferred_after_values(console):
    m=configured(console)
    for i in range(51):
        apply(m,'device','a','leaf',120+i)
    result=review.review(m,'tester','device','a')
    assert len(result['history'])==50 and result['more_history']
    assert sum(x['latest_exact_current'] for x in result['history'])==1
    assert all(x['after_values']=='Unavailable (digest only)' for x in result['history'])


def test_web_escapes_saved_actor_and_names(console):
    m=configured(console);name='<script>alert(1)</script>'
    m.inv.add_group(name);policy.apply(m,policy.preview(m,'group',name,seconds=80),'<actor>')
    code,_,body=console.request('GET',query('group',name),token=console.session())
    assert code==200 and '&lt;script&gt;alert(1)&lt;/script&gt;' in body and '&lt;actor&gt;' in body
    assert name not in body and '<actor>' not in body
