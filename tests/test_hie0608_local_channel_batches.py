"""Isolated saved Channel policy history; no device or live monitoring calls."""
import copy
import json
import re
import sqlite3
import time

import pytest

from test_web_ux import console, _device
from test_parity03_channel_rollout_scheduled_maintenance import rollout_setup, sample
from test_parity03_inheritance_discovery import apply
from netconfig import local_channel_batches as batches, monitor_inheritance as policy
from netconfig.local_channel_batches import contains_local_data


def setup(console, multiple=False):
    m,a,b = rollout_setup(console)
    if multiple:
        _device(m,'c','192.0.2.3',device_type='system',monitor_ports='tcp/25')
        m.inv.set_group_members('leaf',['a','b','c'])
        apply(m,'device','c','leaf')
        c = sample(m,'c')
        m.channels.save_policy(c['id'],c['revision'],'state',{'latency_ms':{'critical_above':55}},'tester')
    p = policy.preview_channel_rollout(m,'root',a['id'])
    return m,p


def saved(console, multiple=False):
    m,p=setup(console,multiple)
    assert policy.apply_channel_rollout(m,p,'tester') == len(p['targets'])
    row=batches.history(m,'tester')[0]
    return m,p,row['id']


def projection(m, ids):
    return {i:dict(m.db.conn.execute('SELECT * FROM channel_sensors WHERE id=?',(i,)).fetchone()) for i in ids}


def targets(p):
    return [t['id'] for t in p['targets']]


def test_full_batch_restore_preserves_unselected_fields_and_observations(console):
    m,p=setup(console,True); ids=targets(p)
    all_ids=ids+[p['source_id']]
    before=projection(m,all_ids)
    history={i:m.channels.history(i) for i in all_ids}
    assert policy.apply_channel_rollout(m,p,'tester')==2
    batch=batches.history(m,'tester')[0]['id']
    row=batches.history(m,'tester',batch)
    assert row['payload']['source_id']==p['source_id'] and row['payload']['group']=='root'
    applied=projection(m,all_ids)
    for t in row['payload']['targets']:
        i=t['id']
        assert t['before']['limits']==json.loads(before[i]['limits_json'])
        assert t['after']['revision']==applied[i]['revision']
    review=batches.preview_restore(m,'tester',batch)
    assert projection(m,all_ids)==applied
    assert batches.restore(m,'tester',review)==2
    restored=projection(m,all_ids)
    assert restored[p['source_id']]==before[p['source_id']]
    for i in ids:
        assert restored[i]['revision'] not in {applied[i]['revision'],before[i]['revision']}
        assert restored[i]['primary_channel']==before[i]['primary_channel']
        assert json.loads(restored[i]['limits_json'])==json.loads(before[i]['limits_json'])
        assert {k:v for k,v in restored[i].items() if k not in {'primary_channel','limits_json','revision'}}=={k:v for k,v in before[i].items() if k not in {'primary_channel','limits_json','revision'}}
    assert {i:m.channels.history(i) for i in all_ids}==history
    original=batches.history(m,'tester',batch)
    child=batches.history(m,'tester',original['restored_by'])
    assert child['restored_from']==batch
    assert len(batches.history(m,'tester'))==2
    for ident in (batch,child['id']):
        with pytest.raises(ValueError,match='not previously restored'):
            batches.preview_restore(m,'tester',ident)


@pytest.mark.parametrize('change',['revision','body','definition','missing','host','scope','feature','remote','target','disabled','new-id'])
def test_restore_refuses_any_target_or_scope_change(console,change):
    m,p,batch=saved(console,True); ids=targets(p); i=ids[-1]
    review=batches.preview_restore(m,'tester',batch)
    row=m.channels.get(i); name=row['device']; conn=m.db.conn
    if change=='revision':
        m.channels.save_policy(i,row['revision'],row['primary_channel'],row['limits'],'tester')
    elif change=='body':
        conn.execute('UPDATE channel_sensors SET limits_json=? WHERE id=?',('{}',i));conn.commit()
    elif change=='definition':
        definitions=row['channels']; definitions[1]['unit']='s'
        conn.execute('UPDATE channel_sensors SET definitions=? WHERE id=?',(json.dumps(definitions),i));conn.commit()
    elif change=='missing':
        conn.execute('DELETE FROM channel_sensors WHERE id=?',(i,));conn.commit()
    elif change=='host':
        m.inv.upsert(name=name,host='192.0.2.99')
    elif change=='scope':
        apply(m,'device',name)
    elif change=='feature':
        m.settings['optional_policy_inheritance']=False
    elif change=='remote':
        from netconfig.site_collectors import Sites
        m.settings['optional_site_collectors']=True; Sites(m).configure('remote','Remote',[name],'tester')
    elif change=='target':
        m.inv.upsert(name=name,monitor_ports='tcp/26')
    elif change=='disabled':
        m.inv.upsert(name=name,enabled=False)
    elif change=='new-id':
        conn.execute('DELETE FROM channel_sensors WHERE id=?',(i,));conn.commit(); sample(m,name)
    unaffected=projection(m,ids[:-1])
    with pytest.raises(ValueError):
        batches.restore(m,'tester',review)
    assert projection(m,ids[:-1])==unaffected
    assert conn.execute('SELECT COUNT(*) FROM local_channel_policy_batches').fetchone()[0]==1


@pytest.mark.parametrize('action',['sensor_channel_policy_rollout','local_channel_policy_batch'])
def test_rollout_journal_failure_rolls_back_all(console,monkeypatch,action):
    m,p=setup(console,True); before=projection(m,targets(p)); audit=m.db.recent_audit(1000)
    original=m.db.audit
    def fail(actor,event,*args):
        if event==action:
            raise RuntimeError('injected audit failure')
        return original(actor,event,*args)
    monkeypatch.setattr(m.db,'audit',fail)
    with pytest.raises(RuntimeError):
        policy.apply_channel_rollout(m,p,'tester')
    assert projection(m,targets(p))==before and m.db.recent_audit(1000)==audit
    assert batches.history(m,'tester')==[]


@pytest.mark.parametrize('action',['sensor_channel_policy_batch_restore','local_channel_policy_batch','local_channel_policy_batch_restore_link'])
def test_restore_failure_rolls_back_all(console,monkeypatch,action):
    m,p,batch=saved(console,True); before=projection(m,targets(p)); audit=m.db.recent_audit(1000)
    review=batches.preview_restore(m,'tester',batch)
    original=m.db.audit; seen=0
    def fail(actor,event,*args):
        nonlocal seen
        if event==action:
            seen+=1
            if seen==(2 if action=='sensor_channel_policy_batch_restore' else 1):
                raise RuntimeError('injected audit failure')
        return original(actor,event,*args)
    monkeypatch.setattr(m.db,'audit',fail)
    with pytest.raises(RuntimeError):
        batches.restore(m,'tester',review)
    assert projection(m,targets(p))==before and m.db.recent_audit(1000)==audit
    assert len(batches.history(m,'tester'))==1


@pytest.mark.parametrize('change',['payload','audit','duplicate-audit','missing-row'])
def test_missing_or_corrupt_history_refused(console,change):
    m,p,batch=saved(console); conn=m.db.conn; before=projection(m,targets(p))
    if change=='payload':
        conn.execute('UPDATE local_channel_policy_batches SET payload=? WHERE id=?',('{}',batch))
    elif change=='audit':
        conn.execute('DELETE FROM audit WHERE action=? AND target=?',(batches._ACTION,batch))
    elif change=='duplicate-audit':
        row=conn.execute('SELECT actor,detail FROM audit WHERE action=? AND target=?',(batches._ACTION,batch)).fetchone()
        m.db.audit(row['actor'],batches._ACTION,batch,row['detail'])
    else:
        conn.execute('DELETE FROM local_channel_policy_batches WHERE id=?',(batch,))
    conn.commit()
    with pytest.raises(ValueError):
        batches.preview_restore(m,'tester',batch)
    assert projection(m,targets(p))==before


def test_missing_restore_child_detected(console):
    m,p,batch=saved(console)
    batches.restore(m,'tester',batches.preview_restore(m,'tester',batch))
    child=batches.history(m,'tester',batch)['restored_by']
    m.db.conn.execute('DELETE FROM local_channel_policy_batches WHERE id=?',(child,));m.db.conn.commit()
    with pytest.raises(ValueError,match='restore history missing'):
        batches.preview_restore(m,'tester',batch)


def test_legacy_audit_is_not_restore_authority(console):
    m,p=setup(console); old='a'*32
    m.db.audit('tester','sensor_channel_policy_rollout',p['targets'][0]['id'],'before='+old)
    with pytest.raises(ValueError,match='legacy audit'):
        batches.preview_restore(m,'tester',old)
    assert batches.history(m,'tester')==[]


def test_review_body_tamper_rejected(console):
    m,p,batch=saved(console); preview=batches.preview_restore(m,'tester',batch)
    altered=copy.deepcopy(preview);altered['payload']['targets'][0]['before']['limits']={'latency_ms':{'warning_above':42}}
    before=projection(m,targets(p))
    with pytest.raises(ValueError,match='review changed'):
        batches.restore(m,'tester',altered)
    assert projection(m,targets(p))==before


@pytest.mark.parametrize('change',['viewer','disabled','deleted'])
def test_current_admin_required(console,change):
    m,p,batch=saved(console); review=batches.preview_restore(m,'tester',batch)
    if change=='viewer':
        m.users.set_role('tester','viewer')
    elif change=='disabled':
        m.users.set_disabled('tester',True)
    else:
        m.users.delete('tester')
    with pytest.raises(ValueError,match='Administrator'):
        batches.restore(m,'tester',review)
    with pytest.raises(ValueError,match='Administrator'):
        batches.history(m,'tester')


def test_restore_second_writer_excluded_until_commit(console,monkeypatch):
    m,p,batch=saved(console,True); review=batches.preview_restore(m,'tester',batch)
    dbpath=m.db.conn.execute('PRAGMA database_list').fetchone()[2]
    other=sqlite3.connect(dbpath,timeout=0)
    original=m.db.audit; seen=[]; first=targets(p)[0]
    applied=m.channels.get(first)['revision']
    def check(actor,action,*args):
        if action in {'sensor_channel_policy_batch_restore',batches._ACTION,batches._LINK}:
            with pytest.raises(sqlite3.OperationalError,match='locked'):
                other.execute('BEGIN IMMEDIATE')
            assert other.execute('SELECT revision FROM channel_sensors WHERE id=?',(first,)).fetchone()[0]==applied
            seen.append(action)
        return original(actor,action,*args)
    monkeypatch.setattr(m.db,'audit',check)
    try:
        assert batches.restore(m,'tester',review)==2 and len(seen)==4
        assert other.execute('SELECT revision FROM channel_sensors WHERE id=?',(first,)).fetchone()[0]!=applied
        other.execute('BEGIN IMMEDIATE'); other.rollback()
    finally:
        other.close()


def test_backup_and_damage_guard(console,tmp_path):
    m,p,batch=saved(console); conn=m.db.conn
    assert contains_local_data(conn)
    path=m.db.conn.execute('PRAGMA database_list').fetchone()[2]
    with sqlite3.connect(path) as source, sqlite3.connect(tmp_path/'backup.db') as target:
        source.backup(target)
        assert contains_local_data(target)
        assert target.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        assert target.execute('PRAGMA foreign_key_check').fetchall()==[]
        assert target.execute('SELECT id FROM local_channel_policy_batches').fetchone()[0]==batch
        target.execute('DROP TABLE local_channel_policy_batches');target.commit()
        with pytest.raises(RuntimeError,match='storage incomplete'):
            contains_local_data(target)


def test_history_contains_only_policy_and_digest_fields(console):
    m,p,batch=saved(console); row=batches.history(m,'tester',batch)
    payload=row['payload']; raw=json.dumps(payload)
    assert set(payload)=={'scope','group','source_id','targets'}
    for t in payload['targets']:
        assert set(t)=={'id','device','identity','definitions','before','after'}
        assert all(set(t[k])=={'primary','limits','revision'} for k in ('before','after'))
    assert '192.0.2.' not in raw and 'tcp/25' not in raw and 'secret_ref' not in raw


def test_web_manual_history_restore_csrf_rbac_and_replay(console):
    m,p,batch=saved(console); admin=console.session()
    form={'csrf':'ux-csrf','action':'channel-history','batch_id':batch}
    assert console.request('POST','/monitor-inheritance',form,token=console.session('viewer'))[0]==403
    assert console.request('POST','/monitor-inheritance',{**form,'csrf':'bad'},token=admin)[0]==403
    code,_,body=console.request('POST','/monitor-inheritance',form,token=admin)
    assert code==200 and 'Saved batch '+batch in body and 'Preview whole batch restore' in body
    code,_,body=console.request('POST','/monitor-inheritance',{**form,'action':'channel-restore-preview'},token=admin)
    assert code==200 and 'Review exact whole Channel batch restore' in body
    token=re.search(r'name=token value="([^"]+)"><button name=action value=channel-restore-apply',body)[1]
    save={'csrf':'ux-csrf','action':'channel-restore-apply','token':token}
    assert 'restored for 1 Sensors' in console.request('POST','/monitor-inheritance',save,token=admin)[2]
    assert 'Preview the Channel batch restore again' in console.request('POST','/monitor-inheritance',save,token=admin)[2]


def test_web_expired_review_refused(console):
    import netconfig.web as web
    m,p,batch=saved(console); admin=console.session()
    form={'csrf':'ux-csrf','action':'channel-restore-preview','batch_id':batch}
    code,_,body=console.request('POST','/monitor-inheritance',form,token=admin)
    token=re.search(r'name=token value="([^"]+)"><button name=action value=channel-restore-apply',body)[1]
    web._SESSIONS[admin]['channel_batch_restore_preview']['created']=time.time()-601
    body=console.request('POST','/monitor-inheritance',{'csrf':'ux-csrf','action':'channel-restore-apply','token':token},token=admin)[2]
    assert 'Preview the Channel batch restore again' in body and len(batches.history(m,'tester'))==1


def test_review_bound_to_original_admin(console):
    m,p,batch=saved(console); preview=batches.preview_restore(m,'tester',batch)
    m.users.create('second','second-password-123',role='admin')
    with pytest.raises(ValueError,match='review changed'):
        batches.restore(m,'second',preview)
    assert batches.restore(m,'tester',preview)==1


def test_web_other_session_cannot_confirm(console):
    import netconfig.web as web
    m,p,batch=saved(console); admin=console.session()
    m.users.create('second','second-password-123',role='admin')
    web._SESSIONS['other-admin']={'username':'second','role':'admin','csrf':'ux-csrf','created':1.0}
    _,_,body=console.request('POST','/monitor-inheritance',{'csrf':'ux-csrf','action':'channel-restore-preview','batch_id':batch},token=admin)
    token=re.search(r'name=token value="([^"]+)"><button name=action value=channel-restore-apply',body)[1]
    form={'csrf':'ux-csrf','action':'channel-restore-apply','token':token}
    assert 'Preview the Channel batch restore again' in console.request('POST','/monitor-inheritance',form,token='other-admin')[2]
    assert len(batches.history(m,'tester'))==1
    assert 'restored for 1 Sensors' in console.request('POST','/monitor-inheritance',form,token=admin)[2]
