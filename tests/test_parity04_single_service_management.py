"""Independent single-service lifecycle without rewriting Site contract terms."""
import re
import sqlite3
import time
from types import SimpleNamespace
import pytest

from netconfig import site_sla_contracts as c
from netconfig.availability_daily import save_target
from test_parity04_site_sla_contracts import console, _start, RULE


def initial(m, sensor, count=2):
    defs=[dict(name=name,required=[sensor],target=99,coverage=90,service_id='new')
          for name in ('Mail','DNS')[:count]]
    args=(m,'branch',30,RULE,[],98,85)
    obj,digest=c.preview(*args,services=defs)
    return c.save(*args,digest,'tester',services=defs),obj


def edit(m, rid, op, sid, definition):
    args=(m,'branch',rid,op,sid,definition)
    obj,digest=c.preview_service_change(*args)
    new=c.save_service_change(*args,digest,'tester')
    return new,obj


def definition(sensor,name='Renamed'):
    return dict(name=name,required=[sensor],target=97,coverage=92)


def test_single_service_update_retirement_and_create_preserve_terms(console):
    m,_,_,_,sensor=_start(console)
    rid,old=initial(m,sensor)
    a,b=old['named_services']
    two,obj=edit(m,rid,'update',a['service_id'],definition(sensor))
    assert obj['named_services'][1]==b
    assert obj['named_services'][0]['service_id']==a['service_id']
    assert obj['named_services'][0]['name']=='Renamed'
    assert {k:v for k,v in old.items() if k not in ('previous','named_services')}=={k:v for k,v in obj.items() if k not in ('previous','named_services')}
    three,obj3=edit(m,two,'retire',a['service_id'],None)
    assert obj3['named_services']==[b]
    four,obj4=edit(m,three,'create','',definition(sensor,'Mail'))
    assert obj4['named_services'][0]==b
    assert obj4['named_services'][1]['service_id']!=a['service_id']
    assert c.report(m,'branch',rid)['definition']==old
    assert c.report(m,'branch',four)['definition']['expires_at']==old['expires_at']
    assert {x['service_id']:x['state'] for x in c.service_catalog(m,'branch')}[a['service_id']]=='RETIRED'


def test_stale_preview_and_changed_scope_refused(console):
    m,_,_,_,sensor=_start(console)
    rid,old=initial(m,sensor)
    ident=old['named_services'][0]['service_id']
    args=(m,'branch',rid,'update',ident,definition(sensor))
    _,digest=c.preview_service_change(*args)
    new,_=edit(m,rid,'retire',old['named_services'][1]['service_id'],None)
    with pytest.raises(ValueError,match='Latest contract changed'):
        c.save_service_change(*args,digest,'tester')
    args=(m,'branch',new,'update',ident,definition(sensor))
    _,digest=c.preview_service_change(*args)
    save_target(m,sensor,85,80,'tester')
    with pytest.raises(ValueError,match='scope or goals changed'):
        c.save_service_change(*args,digest,'tester')
    assert len(c.revisions(m,'branch'))==2


def test_no_calendar_recompute_and_no_renewal(console,monkeypatch):
    m,_,_,_,sensor=_start(console)
    rid,old=initial(m,sensor)
    monkeypatch.setattr(c,'_calendar',lambda *a: pytest.fail('must use saved calendar'))
    now=time.time()+86400
    monkeypatch.setattr(c,'time',SimpleNamespace(time=lambda:now))
    two,obj=edit(m,rid,'create','',definition(sensor))
    assert obj['windows']==old['windows'] and obj['expires_at']==old['expires_at']
    monkeypatch.setattr(c,'time',SimpleNamespace(time=lambda:old['expires_at']))
    with pytest.raises(ValueError,match='unexpired'):
        c.preview_service_change(m,'branch',two,'retire',obj['named_services'][0]['service_id'],None)


def test_legacy_service_cannot_be_selected_and_noop_refused(console):
    m,_,_,_,sensor=_start(console)
    rid,old=initial(m,sensor)
    item=old['named_services'][0]
    with pytest.raises(ValueError,match='active stable'):
        c.preview_service_change(m,'branch',rid,'retire','',None)
    with pytest.raises(ValueError,match='No service changes'):
        c.preview_service_change(m,'branch',rid,'update',item['service_id'],{k:v for k,v in item.items() if k!='service_id'})
    with pytest.raises(ValueError,match='distinct'):
        c.preview_service_change(m,'branch',rid,'create','',definition(sensor,'DNS'))


def test_atomic_audit_failure(console):
    m,_,_,_,sensor=_start(console)
    rid,_=initial(m,sensor)
    args=(m,'branch',rid,'create','',definition(sensor))
    _,digest=c.preview_service_change(*args)
    m.db.conn.execute("CREATE TRIGGER reject_change BEFORE INSERT ON audit WHEN NEW.action='site_sla_contract_save' BEGIN SELECT RAISE(ABORT,'fixture'); END")
    m.db.conn.commit()
    with pytest.raises(sqlite3.IntegrityError):
        c.save_service_change(*args,digest,'tester')
    assert len(c.revisions(m,'branch'))==1


def test_web_single_service_review_csrf_permissions_and_retire(console):
    m,_,_,_,sensor=_start(console)
    rid,old=initial(m,sensor)
    token=console.session()
    path='/site-sla-contracts'
    assert 'Manage a single stable service' in console.request('GET',path+'?site=branch',token=token)[2]
    form=dict(site='branch',action='service_preview',predecessor=rid,service_operation='retire',
              service_id=old['named_services'][0]['service_id'],service_name='',service_required='',
              service_target='',service_coverage='',csrf='ux-csrf')
    status,_,body=console.request('POST',path,form,token=token)
    assert status==200 and 'Confirm single service change' in body
    form.update(action='service_save',review=re.search(r'name=review value="([a-f0-9]{64})"',body).group(1))
    assert console.request('POST',path,{**form,'csrf':'bad'},token=token)[0]==403
    assert console.request('POST',path,form,token=console.session('viewer'))[0]==403
    assert len(c.revisions(m,'branch'))==1
    assert console.request('POST',path,form,token=token)[0] in (302,303)
    assert c.service_catalog(m,'branch')[0]['state']=='RETIRED'
    assert c.service_catalog(m,'branch')[1]['state']=='ACTIVE'
