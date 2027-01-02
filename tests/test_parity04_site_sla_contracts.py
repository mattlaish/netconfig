"""Prospective contract integration against actual local Site projection."""
from datetime import datetime
from zoneinfo import ZoneInfo
import re
import time
import sqlite3
import pytest
from netconfig import site_sla_contracts as c
from netconfig.availability_daily import save_target
from test_site_collectors import console, setup, sample
from test_parity04_site_archive import _retire

RULE={'shifts':['00:00-23:59'],'weekdays':'1,2,3,4,5,6,7','holidays':'','makeup':'','zone':'Asia/Taipei'}


def _start(console):
    m=console.m;m.settings['optional_availability_reports']=True
    site,cfg=setup(console)
    job=site.assignment(cfg['site'],cfg['token'],cfg['instance'])['jobs'][0]
    site.ingest(cfg['site'],cfg['token'],cfg['instance'],{'generation':cfg['generation'],'samples':[sample(job,1)]})
    ident=m.channels.for_device('remote','service.port_state','tcp/25')['id']
    return m,site,cfg,job,ident


def _save(m, ident, rule=RULE, goal=99, coverage=90):
    args=(m,'branch',30,rule,[ident] if ident else [],goal,coverage)
    obj,digest=c.preview(*args)
    rid=c.save(*args,digest,'tester')
    return rid,obj


def _observations(site,cfg,job,first=2):
    times=[]
    for seq,state in enumerate(('open','open','closed','closed'),first):
        time.sleep(.025);t=time.time();s=sample(job,seq,t);s['rows'][0]['status']=state
        site.ingest(cfg['site'],cfg['token'],cfg['instance'],{'generation':cfg['generation'],'samples':[s]});times.append(t)
    return times


def test_saved_contract_retains_original_scope_target_and_calendar_after_rotation_and_retirement(console):
    m,site,cfg,job,ident=_start(console)
    save_target(m,ident,98,85,'tester')
    rid,obj=_save(m,ident)
    ts=_observations(site,cfg,job)
    r=c.report(m,'branch',rid,now=ts[-1])
    assert r['start']>obj['calendar_start'] and r['end']==ts[-1]
    assert r['site']['seconds']['UP']>0 and r['site']['seconds']['DOWN']>0
    assert r['site']['seconds']==r['service']['seconds']
    assert r['sensors'][0]['evaluation']['availability_target']==98
    save_target(m,ident,75,20,'tester')
    next_id,_=_save(m,ident,goal=75,coverage=20)
    before=c.report(m,'branch',rid,now=time.time())
    assert before['end']==c.revisions(m,'branch')[0]['effective_at']
    assert before['definition']==obj and before['site']['target']['availability_target']==99
    assert before['sensors'][0]['evaluation']['availability_target']==98
    site.configure('branch','Replacement',['remote'],'tester')
    now=ts[-1]+8*86400
    _retire(m,now)
    after=c.report(m,'branch',rid,now=now)
    assert after['site']==before['site'] and after['service']==before['service']
    assert after['definition']==before['definition']
    assert c.report(m,'branch',next_id,now=now)['definition']['target']==75
    assert c.revisions(m,'branch')[1]['id']==rid
    assert m.db.conn.execute("SELECT count(*) FROM audit WHERE action='site_sla_contract_save'").fetchone()[0]==2


def test_stale_review_refuses_scope_and_target_changes(console):
    m,site,cfg,job,ident=_start(console)
    args=(m,'branch',30,RULE,[ident],99,90)
    _,digest=c.preview(*args)
    save_target(m,ident,97,80,'tester')
    with pytest.raises(ValueError,match='changed'):
        c.save(*args,digest,'tester')
    assert c.revisions(m,'branch')==[]
    _,digest=c.preview(*args)
    site.configure('branch','Replacement',['remote'],'tester')
    with pytest.raises(ValueError,match='paired'):
        c.save(*args,digest,'tester')
    assert c.revisions(m,'branch')==[]


def test_unmaterialized_frozen_denominator_and_no_precontract_credit(console):
    m=console.m;m.settings['optional_availability_reports']=True
    site,cfg=setup(console);job=site.assignment(cfg['site'],cfg['token'],cfg['instance'])['jobs'][0]
    rid,obj=_save(m,None)
    assert obj['sensors'][0]['id'] is None
    ts=_observations(site,cfg,job,1)
    r=c.report(m,'branch',rid,now=ts[-1])
    assert r['site']['seconds']['UNKNOWN']==pytest.approx(r['end']-r['start'])
    assert r['site']['availability'] is None
    assert r['site']['target']['status']=='INDETERMINATE'


def test_calendar_multishift_and_overnight_no_double_count():
    zone=ZoneInfo('Asia/Taipei')
    a=datetime(2026,12,10,tzinfo=zone).timestamp();b=a+86400
    rule={**RULE,'shifts':['09:00-12:00','13:00-17:00','22:00-06:00']}
    assert sum(y-x for x,y in c._calendar(a,b,rule))==15*3600
    with pytest.raises(ValueError,match='Overlapping'):
        c._calendar(a,b,{**rule,'shifts':['22:00-06:00','05:00-08:00']})
    assert c._calendar(a,b,{**rule,'holidays':'2026-12-10'})==[]


def test_atomic_audit_failure_and_corrupt_contract_refusal(console):
    m,site,cfg,job,ident=_start(console)
    args=(m,'branch',30,RULE,[ident],99,90)
    _,digest=c.preview(*args)
    m.db.conn.execute("CREATE TRIGGER reject_contract BEFORE INSERT ON audit WHEN NEW.action='site_sla_contract_save' BEGIN SELECT RAISE(ABORT,'fixture'); END")
    m.db.conn.commit()
    with pytest.raises(sqlite3.IntegrityError):
        c.save(*args,digest,'tester')
    assert not c.revisions(m,'branch')
    m.db.conn.execute('DROP TRIGGER reject_contract');m.db.conn.commit()
    rid=c.save(*args,digest,'tester')
    m.db.conn.execute('UPDATE site_sla_contracts SET body=? WHERE id=?',('{}',rid));m.db.conn.commit()
    with pytest.raises(ValueError,match='digest'):
        c.report(m,'branch',rid)


def test_web_preview_save_history_admin_csrf_and_no_get_write(console):
    m,site,cfg,job,ident=_start(console)
    token=console.session();path='/site-sla-contracts?site=branch'
    assert console.request('GET',path,token=console.session('viewer'))[0]==403
    assert console.request('GET',path,token=token)[0]==200
    assert not c.revisions(m,'branch')
    form=dict(site='branch',action='preview',days='30',shifts='09:00-12:00,13:00-17:00',weekdays='1,2,3,4,5',holidays='',makeup='',zone='Asia/Taipei',required=ident,target='99',coverage='90',csrf='ux-csrf')
    status,_,body=console.request('POST','/site-sla-contracts',form,token=token)
    assert status==200 and 'Confirm and save contract' in body
    digest=re.search(r'name=review value="([a-f0-9]{64})"',body).group(1)
    assert not c.revisions(m,'branch')
    form.update(action='save',review=digest)
    assert console.request('POST','/site-sla-contracts',{**form,'csrf':'wrong'},token=token)[0]==403
    assert console.request('POST','/site-sla-contracts',form,token=console.session('viewer'))[0]==403
    status,headers,_=console.request('POST','/site-sla-contracts',form,token=token)
    assert status in (302,303)
    status,_,body=console.request('GET',headers['Location'],token=token)
    assert status==200 and 'Historical contract report' in body and 'Frozen Sensor results' in body
    assert console.request('POST','/site-sla-contracts',form,token=token)[0]==400
    assert len(c.revisions(m,'branch'))==1


def test_contract_persists_after_new_manager_and_metadata_corruption_refuses(console):
    from netconfig.manager import Manager
    m,site,cfg,job,ident=_start(console)
    rid,obj=_save(m,ident)
    _observations(site,cfg,job)
    other=Manager(str(m.paths.home))
    try:
        other.settings['optional_site_collectors']=True
        other.settings['optional_availability_reports']=True
        assert c.report(other,'branch',rid)['definition']==obj
        assert c.revisions(other,'branch')[0]['id']==rid
    finally:
        other.close()
    m.db.conn.execute('UPDATE site_sla_contracts SET actor=? WHERE id=?',('tampered',rid));m.db.conn.commit()
    with pytest.raises(ValueError,match='Invalid stored contract'):
        c.report(m,'branch',rid)


def test_contract_expiry_retention_and_no_timezone_reinterpretation(console,monkeypatch):
    m,site,cfg,job,ident=_start(console)
    args=(m,'branch',1,RULE,[ident],99,90)
    obj,digest=c.preview(*args)
    rid=c.save(*args,digest,'tester')
    _observations(site,cfg,job)
    def unavailable(*a,**kw):
        raise AssertionError('Historical calendar must not be recomputed')
    monkeypatch.setattr(c.calendar,'windows',unavailable)
    report=c.report(m,'branch',rid,now=obj['expires_at']+86400)
    assert report['end']==obj['expires_at']
    with pytest.raises(ValueError,match='No retained time'):
        c.report(m,'branch',rid,now=obj['expires_at']+31*86400)


def test_existing_db_adds_contract_table_and_portable_ddl(tmp_path):
    from netconfig.db import Database
    from netconfig.postgres_core import postgres_schema_statements
    path=tmp_path/'legacy.db';db=Database(str(path));db.close()
    with sqlite3.connect(path) as conn:
        conn.execute('DROP TABLE site_sla_contracts')
    db=Database(str(path))
    try:
        assert db.conn.execute('SELECT count(*) FROM site_sla_contracts').fetchone()[0]==0
    finally:
        db.close()
    ddl='\n'.join(postgres_schema_statements())
    assert 'CREATE TABLE IF NOT EXISTS site_sla_contracts' in ddl
    assert 'CREATE INDEX IF NOT EXISTS idx_site_sla_contracts_site' in ddl


def test_offline_rebuild_preserves_contract_record_and_archived_report(tmp_path):
    from types import SimpleNamespace
    from netconfig.manager import Manager
    from test_seven_day_retention import rebuild_tool
    home=tmp_path/'home';m=Manager(str(home))
    try:
        m,site,cfg,job,ident=_start(SimpleNamespace(m=m))
        rid,obj=_save(m,ident)
        ts=_observations(site,cfg,job)
        _save(m,ident,goal=95)
        before=c.report(m,'branch',rid)
        stored=tuple(m.db.conn.execute('SELECT * FROM site_sla_contracts WHERE id=?',(rid,)).fetchone())
    finally:
        m.close()
    source=home/'inventory.db';new=tmp_path/'rebuild.db';raw=source.read_bytes()
    rebuild_tool().rebuild(source,new,now=ts[-1]+8*86400,reserve=0,require_idle=False)
    assert source.read_bytes()==raw
    with sqlite3.connect(new) as conn:
        assert conn.execute('SELECT * FROM site_sla_contracts WHERE id=?',(rid,)).fetchone()==stored
    # Only a scratch destination is opened; do not replace the source database.
    newhome=tmp_path/'newhome';newhome.mkdir()
    import shutil
    shutil.copyfile(new,newhome/'inventory.db')
    other=Manager(str(newhome))
    try:
        other.settings['optional_site_collectors']=True
        other.settings['optional_availability_reports']=True
        r=c.report(other,'branch',rid,now=ts[-1]+8*86400)
        assert r['definition']==obj and r['site']==before['site']
    finally:
        other.close()
