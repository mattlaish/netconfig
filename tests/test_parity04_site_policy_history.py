"""Administrative history over real existing roster and target transactions."""
import json
import time
import sqlite3
import pytest
from netconfig import site_policy_history as history
from netconfig.availability_daily import save_target, saved_target
from test_parity04_site_sla_contracts import console, _start, _save
from test_web_ux import _device


def test_automatic_target_and_roster_events_without_contract_mutation(console):
    m,site,cfg,job,ident=_start(console)
    start=time.time()
    rid,obj=_save(m,ident)
    save_target(m,ident,99,90,'tester')
    saved=saved_target(m,ident)
    save_target(m,ident,95,80,'tester')
    save_target(m,ident,None,None,'tester')
    _device(m,'new','127.0.0.2',device_type='system',monitor_ports='tcp/25')
    site.configure('branch','Branch',['remote','new'],'tester')
    end=time.time()
    result=history.report(m,'branch',start,end,now=end)
    assert [x['target'] for x in result['targets']]==[99,95,None]
    assert result['targets'][0]['effective_at']==saved['updated_at']
    assert len({x['context']['managed_id'] for x in result['targets']})==1
    assert [x['name'] for x in result['roster'][-1]['members']]==['new','remote']
    assert result['roster_missing']==[]
    from netconfig import site_sla_contracts
    assert site_sla_contracts.report(m,'branch',rid,now=end)['definition']==obj
    assert len(site_sla_contracts.revisions(m,'branch'))==1


def test_legacy_audit_not_assigned_and_failed_update_atomic(console):
    m,site,cfg,job,ident=_start(console)
    start=time.time()
    m.db.audit('tester','availability_target_update',ident,json.dumps({'target':55,'minimum_coverage':80}))
    save_target(m,ident,99,90,'tester')
    conn=m.db.conn
    conn.execute("CREATE TRIGGER fail_target BEFORE INSERT ON audit WHEN NEW.action='availability_target_update' BEGIN SELECT RAISE(ABORT,'fixture'); END")
    conn.commit()
    with pytest.raises(sqlite3.IntegrityError):
        save_target(m,ident,10,10,'tester')
    assert saved_target(m,ident)['target']==99
    end=time.time()
    result=history.report(m,'branch',start,end,now=end)
    assert result['unbound_target_updates']==1
    assert [x['target'] for x in result['targets']]==[99]


def test_admin_page_and_no_synthetic_roster_before_first_checkpoint(console):
    m,site,cfg,job,ident=_start(console)
    save_target(m,ident,99,90,'tester')
    end=time.time()
    from netconfig.history_rollup import day_start
    start=day_start(end)
    result=history.report(m,'branch',start,end,now=end)
    assert result['roster_missing'][0]['start']==start
    assert result['roster_missing'][0]['end']==result['roster'][0]['recorded_at']
    path='/site-sla-contracts?site=branch&policy_days=1'
    assert console.request('GET',path,token=console.session('viewer'))[0]==403
    status,_,body=console.request('GET',path,token=console.session())
    assert status==200 and 'Administrative policy history' in body and ident in body
    assert console.request('GET',path+'&history_days=1',token=console.session())[0]==400
