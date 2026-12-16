"""Stable service identities over reviewed prospective Site contracts."""
import re
import time
import pytest
from netconfig import site_sla_contracts as c
from test_parity04_site_sla_contracts import console, _start, _observations, RULE


def _definition(sensor, name='Mail', identity='new', target=99):
    return dict(name=name,required=[sensor],target=target,coverage=90,service_id=identity)


def _save(m, defs):
    args=(m,'branch',30,RULE,[],99,90)
    obj,digest=c.preview(*args,services=defs)
    rid=c.save(*args,digest,'tester',services=defs)
    return rid,obj


def test_stable_create_rename_retire_recreate_and_history(console):
    m,site,cfg,job,sensor=_start(console)
    start=time.time()
    one,obj=_save(m,[_definition(sensor)])
    identity=obj['named_services'][0]['service_id']
    assert re.fullmatch('[a-f0-9]{32}',identity)
    _observations(site,cfg,job)
    two,obj2=_save(m,[_definition(sensor,'Renamed Mail',identity,85)])
    assert obj2['named_services'][0]['service_id']==identity
    _observations(site,cfg,job,6)
    three,_=_save(m,[])
    catalog=c.service_catalog(m,'branch')
    assert catalog[0]['state']=='RETIRED'
    assert catalog[0]['retired_at']==c.revisions(m,'branch')[0]['effective_at']
    with pytest.raises(ValueError,match='immediate predecessor'):
        _save(m,[_definition(sensor,'Mail',identity)])
    four,obj4=_save(m,[_definition(sensor,'Mail')])
    new=obj4['named_services'][0]['service_id']
    assert new!=identity
    _observations(site,cfg,job,10)
    end=time.time()
    history=c.history(m,'branch',start,end,now=end)
    by={x['service_id']:x for x in history['stable_services']}
    assert set(by)=={identity,new}
    prior=by[identity]
    assert [x['revision'] for x in prior['segments']]==[one,two]
    assert [x['name'] for x in prior['segments']]==['Mail','Renamed Mail']
    assert [x['target']['availability_target'] for x in prior['segments']]==[99,85]
    assert sum(prior['service']['seconds'].values())==pytest.approx(prior['contracted_seconds'])
    assert prior['uncontracted_seconds']>0
    assert 'target' not in prior['service']
    assert by[new]['segments'][0]['revision']==four
    assert c.report(m,'branch',one,now=end)['definition']==obj


def test_legacy_not_linked_and_rejected_unknown_duplicate(console):
    m,site,cfg,job,sensor=_start(console)
    legacy={k:v for k,v in _definition(sensor).items() if k!='service_id'}
    rid,_=_save(m,[legacy])
    assert c.service_catalog(m,'branch')==[]
    with pytest.raises(ValueError,match='immediate predecessor'):
        _save(m,[_definition(sensor,identity='a'*32)])
    _,obj=_save(m,[_definition(sensor)])
    identity=obj['named_services'][0]['service_id']
    with pytest.raises(ValueError,match='Duplicate stable service ID'):
        _save(m,[_definition(sensor,identity=identity),_definition(sensor,'Other',identity)])
    assert 'service_id' not in c.report(m,'branch',rid)['definition']['named_services'][0]


def test_identity_expiry_gap_preserves_id_without_credit(console,monkeypatch):
    from types import SimpleNamespace
    m,site,cfg,job,sensor=_start(console)
    args=(m,'branch',1,RULE,[],99,90)
    defs=[_definition(sensor)]
    obj,digest=c.preview(*args,services=defs)
    one=c.save(*args,digest,'tester',services=defs)
    identity=obj['named_services'][0]['service_id']
    next_time=obj['expires_at']+120
    assert c.service_catalog(m,'branch',now=next_time)[0]['state']=='EXPIRED'
    monkeypatch.setattr(c,'time',SimpleNamespace(time=lambda:next_time))
    two,_=_save(m,[_definition(sensor,identity=identity)])
    end=next_time+30
    entry=c.history(m,'branch',obj['expires_at']-30,end,now=end)['stable_services'][0]
    assert [s['revision'] for s in entry['segments']]==[one,two]
    assert entry['contracted_seconds']==60 and entry['uncontracted_seconds']==120
    assert entry['service']['seconds']['UNKNOWN']==60


def test_stale_review_cannot_retire_new_service(console):
    m,site,cfg,job,sensor=_start(console)
    args=(m,'branch',30,RULE,[],99,90)
    _,digest=c.preview(*args,services=[])
    _save(m,[_definition(sensor)])
    with pytest.raises(ValueError,match='changed'):
        c.save(*args,digest,'tester',services=[])
    assert c.service_catalog(m,'branch')[0]['state']=='ACTIVE'


def test_web_identity_create_and_retirement_review(console):
    m,site,cfg,job,sensor=_start(console)
    token=console.session();path='/site-sla-contracts'
    form=dict(site='branch',action='preview',days='30',shifts='09:00-17:00',weekdays='1,2,3,4,5',holidays='',makeup='',zone='Asia/Taipei',required='',target='99',coverage='90',csrf='ux-csrf',named_services=f'Mail | {sensor} | 99 | 90 | new')
    status,_,body=console.request('POST',path,form,token=token)
    assert status==200
    form.update(action='save',review=re.search(r'name=review value="([a-f0-9]{64})"',body).group(1))
    assert console.request('POST',path,{**form,'csrf':'invalid'},token=token)[0]==403
    assert console.request('POST',path,form,token=console.session('viewer'))[0]==403
    assert console.request('POST',path,form,token=token)[0] in (302,303)
    identity=c.service_catalog(m,'branch')[0]['service_id']
    status,_,body=console.request('GET',path+'?site=branch&history_days=1',token=token)
    assert status==200 and identity in body and 'Stable service history:' in body
    form.update(action='preview',named_services='')
    status,_,body=console.request('POST',path,form,token=token)
    assert status==200 and 'permanently retires these identities' in body and identity in body
    assert c.service_catalog(m,'branch')[0]['state']=='ACTIVE'


def test_corrupt_lineage_blocks_new_revision(console):
    m,site,cfg,job,sensor=_start(console)
    one,obj=_save(m,[_definition(sensor)])
    _save(m,[_definition(sensor,identity=obj['named_services'][0]['service_id'])])
    m.db.conn.execute('DELETE FROM site_sla_contracts WHERE id=?',(one,));m.db.conn.commit()
    with pytest.raises(ValueError,match='revision chain'):
        _save(m,[])
