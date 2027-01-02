"""Local administrative resource association; synthetic policies, no collection."""
import concurrent.futures
import json
import re
import sqlite3
from types import SimpleNamespace

import pytest
from netconfig.db import Database
from netconfig.local_policy_drafts import Drafts,_TYPES
from netconfig.local_resource_associations import Associations,contains_local_data,_ACTION
from netconfig.template_policy_draft import _specs
from netconfig.device_templates import file_contains_local_data
from netconfig.postgres_core import build_core_database,migrate_sqlite_to_postgres
from test_dsc0708_policy_draft import setup,blank
from test_web_ux import console,_device


@pytest.fixture
def local(console):
    svc,pack,form=setup(console,'linux',['cpu','memory','disk']);db=console.m.db
    values=blank(pack);values.update({'cpu.value.warning_above':'80.0','memory.value.warning_above':'70'})
    rev=form['revision'];Drafts(db).save('tester','pack',rev,'0',values)
    _device(console.m,'fixture','192.0.2.1',enabled=False)
    for cap,ident,limit in [('cpu','a'*32,80),('memory','b'*32,60),('disk','c'*32,90)]:
        db.conn.execute('INSERT INTO channel_sensors(id,sensor_type,device,resource,primary_channel,definitions,limits_json,revision) VALUES(?,?,?,?,?,?,?,?)',
                        (ident,_TYPES[cap],'fixture','private-resource-'+cap,'value',json.dumps(_specs(cap)[0]),json.dumps({'value':{'warning_above':limit}}),'d'*32))
    db.conn.commit()
    return db,Associations(db),svc,pack,rev


def args(local,cap='cpu',ident='a'*32,expected='0',draft='1'):
    return ('tester','pack',local[4],expected,draft,cap,ident)


def bind(local,**kw):
    a=args(local,**kw);token=local[1].preview(*a)[1];return local[1].confirm(*a,token)


def snap(local):
    return local[1].snapshot('tester','pack',local[4])


def test_group_compare_and_persistence(local):
    db,svc,*_=local
    assert bind(local)==1 and bind(local,cap='memory',ident='b'*32,expected='1')==2
    s=snap(local);g={r['capability']:r for r in s['groups']}
    assert ('cpu.value.warning_above',80,'80.0','Match') in g['cpu']['fields']
    assert ('memory.value.warning_above',60,'70','Difference') in g['memory']['fields']
    assert ('cpu.value.critical_above',None,'','Unspecified') in g['cpu']['fields']
    assert g['disk']['status']=='Unbound' and g['disk']['fields']==[]
    other=Database(db.path)
    try:
        assert Associations(other).snapshot('tester','pack',local[4])==s
    finally:
        other.close()


def test_cancel_and_reconfirm_history(local):
    assert bind(local)==1
    assert local[1].cancel('tester','pack',local[4],'1','cpu')==2
    assert snap(local)['groups'][0]['binding'] is None
    assert bind(local,expected='2')==3
    assert [r['action'] for r in snap(local)['history']]==['bind','cancel','bind']


@pytest.mark.parametrize('cap,ident',[('cpu','b'*32),('cpu','e'*32),('cpu','A'*32),('service','a'*32),('hardware','a'*32),('cpu','')])
def test_incompatible_selection(local,cap,ident):
    with pytest.raises(ValueError):
        local[1].preview(*args(local,cap=cap,ident=ident))
    assert snap(local)['history']==[]


@pytest.mark.parametrize('sql,status',[
    ("UPDATE channel_sensors SET revision='"+'e'*32+"' WHERE id='"+'a'*32+"'",'Reconfirmation required'),
    ("UPDATE channel_sensors SET limits_json='{}' WHERE id='"+'a'*32+"'",'Reconfirmation required'),
    ("UPDATE channel_sensors SET definitions='[]' WHERE id='"+'a'*32+"'",'Unavailable or incompatible'),
    ("UPDATE channel_sensors SET limits_json='invalid' WHERE id='"+'a'*32+"'",'Unavailable or incompatible'),
    ("DELETE FROM channel_sensors WHERE id='"+'a'*32+"'",'Unavailable or incompatible')])
def test_sensor_change_requires_new_review(local,sql,status):
    bind(local);db=local[0];db.conn.execute(sql);db.conn.commit()
    group=snap(local)['groups'][0]
    assert group['status']==status and group['fields']==[]
    assert group['binding']['sensor_id']=='a'*32


def test_replaced_id_not_followed(local):
    bind(local);db=local[0]
    db.conn.execute('UPDATE channel_sensors SET id=?,revision=? WHERE id=?',('e'*32,'f'*32,'a'*32));db.conn.commit()
    assert snap(local)['groups'][0]['status']=='Unavailable or incompatible'
    assert bind(local,ident='e'*32,expected='1')==2
    assert snap(local)['groups'][0]['binding']['sensor_id']=='e'*32


def test_draft_change_and_restore_requires_reconfirm(local):
    bind(local);db,_,_,pack,rev=local
    d=Drafts(db);d.save('tester','pack',rev,'1',blank(pack))
    assert snap(local)['groups'][0]['status']=='Reconfirmation required'
    d.save('tester','pack',rev,'2',restore='1')
    assert snap(local)['groups'][0]['status']=='Reconfirmation required'
    assert bind(local,expected='1',draft='3')==2
    assert snap(local)['groups'][0]['status']=='Compared saved settings'


def test_deleted_pack_keeps_history_and_allows_cancellation(local):
    bind(local);db,svc,templates,pack,rev=local
    templates.delete('pack',rev,'tester');replacement=templates.save_preset('pack','linux','tester',capabilities=pack['selected'])
    assert replacement!=rev and not snap(local)['editable']
    with pytest.raises(ValueError):
        svc.preview(*args(local,expected='1'))
    assert svc.cancel('tester','pack',rev,'1','cpu')==2
    assert len(snap(local)['history'])==2
    Drafts(db).save('tester','pack',replacement,'0',blank(pack))
    assert svc.snapshot('tester','pack',replacement)['history']==[]


@pytest.mark.parametrize('alter',['sensor','draft','association','tamper'])
def test_confirm_rechecks_exact_preview(local,alter):
    a=args(local);token=local[1].preview(*a)[1];db,svc,_,pack,rev=local
    if alter=='sensor':
        db.conn.execute('UPDATE channel_sensors SET revision=? WHERE id=?',('f'*32,'a'*32));db.conn.commit()
    if alter=='draft':
        Drafts(db).save('tester','pack',rev,'1',blank(pack))
    if alter=='association':
        bind(local,cap='memory',ident='b'*32)
    if alter=='tamper':
        a=args(local,cap='memory',ident='b'*32)
    with pytest.raises(ValueError):
        svc.confirm(*a,token)
    assert len(snap(local)['history'])==(1 if alter=='association' else 0)


def test_noop_and_replay_refused(local):
    a=args(local);token=local[1].preview(*a)[1];assert local[1].confirm(*a,token)==1
    with pytest.raises(ValueError):
        local[1].confirm(*a,token)
    with pytest.raises(ValueError):
        local[1].preview(*args(local,expected='1'))
    assert len(snap(local)['history'])==1


def test_atomic_audit_failure(local,monkeypatch):
    a=args(local);token=local[1].preview(*a)[1]
    with monkeypatch.context() as m:
        def fail(*a):
            raise RuntimeError('audit unavailable')
        m.setattr(local[0],'audit',fail)
        with pytest.raises(RuntimeError):
            local[1].confirm(*a,token)
    assert snap(local)['history']==[]
    assert local[1].confirm(*a,token)==1


def test_two_connections_stale_revision(local):
    db,svc,*_=local
    requests=[args(local),args(local,cap='memory',ident='b'*32)]
    tokens=[svc.preview(*a)[1] for a in requests]
    def writer(pair):
        other=Database(db.path)
        try:
            try:
                return Associations(other).confirm(*pair[0],pair[1])
            except ValueError:
                return 'stale'
        finally:
            other.close()
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        result=list(pool.map(writer,zip(requests,tokens, strict=False)))
    assert sorted(map(str,result))==['1','stale'] and len(snap(local)['history'])==1


@pytest.mark.parametrize('sql',[
    'DELETE FROM local_resource_association_revisions',
    "DELETE FROM audit WHERE action='local_resource_association_revision'",
    "UPDATE local_resource_association_revisions SET sensor_revision='"+'e'*32+"'",
    "UPDATE local_resource_association_revisions SET capability='memory'",
])
def test_corrupt_history_refused(local,sql):
    bind(local);db=local[0];db.conn.execute(sql);db.conn.commit()
    with pytest.raises(ValueError):
        snap(local)
    with pytest.raises(ValueError):
        local[1].cancel('tester','pack',local[4],'1','cpu')


def test_read_only_projection_authorizer(local):
    db=local[0];raw=db.conn._c;reads=set()
    def auth(op,table,column,*rest):
        if op==sqlite3.SQLITE_READ and table=='channel_sensors':
            reads.add(column)
            if column not in {'id','sensor_type','revision','definitions','limits_json'}:
                return sqlite3.SQLITE_DENY
        if op in (sqlite3.SQLITE_INSERT,sqlite3.SQLITE_UPDATE,sqlite3.SQLITE_DELETE) and table not in {'local_resource_association_revisions','audit'}:
            return sqlite3.SQLITE_DENY
        if op==sqlite3.SQLITE_READ and table in {'devices','sensor_channel_samples','channel_conditions'}:
            return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_OK
    raw.set_authorizer(auth)
    try:
        before=db.conn.total_changes;a=args(local);_,token,rows=local[1].preview(*a)
        assert db.conn.total_changes==before
        local[1].confirm(*a,token);before=db.conn.total_changes;s=snap(local)
        assert db.conn.total_changes==before and 'private-resource' not in str(s)
        assert reads=={'id','sensor_type','revision','definitions','limits_json'}
    finally:
        raw.set_authorizer(None)


def test_disabled_admin(local):
    from netconfig.users import Users
    a=args(local);token=local[1].preview(*a)[1];Users(local[0].conn).set_disabled('tester',True)
    with pytest.raises(PermissionError):
        snap(local)
    with pytest.raises(PermissionError):
        local[1].confirm(*a,token)


def test_non_sqlite():
    with pytest.raises(ValueError):
        Associations(SimpleNamespace(dialect='mysql'))


def test_migration_guard_and_missing_schema(local,monkeypatch):
    db=local[0];assert not contains_local_data(db.conn);bind(local)
    local[1].cancel('tester','pack',local[4],'1','cpu')
    assert contains_local_data(db.conn) and file_contains_local_data(db.path)
    # Associations migrate now; the backend switch opens PostgreSQL.
    monkeypatch.setattr('netconfig.postgres_core.PostgresDatabase',lambda *a,**kw:'pg')
    assert build_core_database({'core_db_backend':'postgres','pg_host':'db.invalid','pg_dbname':'nc'},db.path)=='pg'
    db.conn.execute('DROP TABLE local_resource_association_revisions');db.conn.commit()
    # A damaged journal still refuses the switch before any PostgreSQL contact.
    monkeypatch.setattr('netconfig.postgres_core.PostgresDatabase',lambda *a,**kw:pytest.fail('No external backend'))
    with pytest.raises(RuntimeError):
        build_core_database({'core_db_backend':'postgres','pg_host':'db.invalid','pg_dbname':'nc'},db.path)
    with pytest.raises(RuntimeError):
        migrate_sqlite_to_postgres(db.path,object())
    with pytest.raises(RuntimeError):
        contains_local_data(db.conn)
    with pytest.raises(RuntimeError):
        snap(local)


def test_backup_reopen(local,tmp_path):
    bind(local);dest=tmp_path/'copy.sqlite'
    with sqlite3.connect(local[0].path) as src,sqlite3.connect(dest) as out:
        src.backup(out)
    other=Database(dest)
    try:
        assert Associations(other).snapshot('tester','pack',local[4])==snap(local)
    finally:
        other.close()


def test_web_roundtrip_and_gates(console,local):
    admin=console.session();base={'csrf':'ux-csrf','name':'pack','revision':local[4]}
    def req(action,**f):
        return console.request('POST','/device-template-action',{**base,'action':'resource_assoc_'+action,**f},token=admin)
    assert 'Manage saved resource associations' in console.request('POST','/device-template-action',{**base,'action':'persistent_draft_open'},token=admin)[2]
    assert req('open')[0]==200
    p=dict(expected='0',draft_revision='1',capability='cpu',sensor_id='a'*32)
    status,h,body=req('preview',**p);assert status==200 and h['Cache-Control']=='no-store' and 'private-resource' not in body
    assert snap(local)['history']==[]
    token=re.search(r'name="confirmation" value="([0-9a-f]{64})"',body)[1]
    assert req('confirm',**p,confirmation='invalid')[0]==400
    status,h,body=req('confirm',**p,confirmation=token);assert status==200 and 'Compared saved settings' in body and 'private-resource' not in body
    assert req('confirm',**p,confirmation=token)[0]==400
    assert req('cancel',expected='1',capability='cpu')[0]==200
    assert req('open',enabled='true')[0]==400
    assert req('open',revision=['a','b'])[0]==400
    assert req('open',csrf='invalid')[0]==403
    assert console.request('POST','/device-template-action',{**base,'action':'resource_assoc_open'},token=console.session('viewer'))[0]==403
    console.m.settings['optional_device_templates']=False
    assert req('open')[0]==403


def test_interface_capabilities_and_unresolved_profiles(console):
    svc,pack,form=setup(console,'firewall',['interfaces','interface_alerts','hardware','vpn']);db=console.m.db;rev=form['revision']
    Drafts(db).save('tester','pack',rev,'0',blank(pack));_device(console.m,'fixture','192.0.2.1',enabled=False)
    ident='a'*32
    db.conn.execute('INSERT INTO channel_sensors(id,sensor_type,device,resource,primary_channel,definitions,limits_json,revision) VALUES(?,?,?,?,?,?,?,?)',
                    (ident,'interface.status','fixture','private-interface','oper',json.dumps(_specs('interfaces')[0]),'{}','b'*32));db.conn.commit()
    local=(db,Associations(db),svc,pack,rev)
    assert bind(local,cap='interfaces')==1 and bind(local,cap='interface_alerts',expected='1')==2
    groups={g['capability']:g for g in snap(local)['groups']}
    assert all(k.startswith('interfaces.') and '.oper.' not in k for k,*_ in groups['interfaces']['fields'])
    assert all(k.startswith('interface_alerts.oper.') for k,*_ in groups['interface_alerts']['fields'])
    assert groups['hardware']['status']==groups['vpn']['status']=='Unresolved profile'
    with pytest.raises(ValueError):
        local[1].preview(*args(local,cap='hardware',expected='2'))


def test_stale_group_does_not_hide_other_comparisons(local):
    bind(local);bind(local,cap='memory',ident='b'*32,expected='1')
    local[0].conn.execute('UPDATE channel_sensors SET revision=? WHERE id=?',('e'*32,'a'*32));local[0].conn.commit()
    groups={g['capability']:g for g in snap(local)['groups']}
    assert groups['cpu']['status']=='Reconfirmation required' and not groups['cpu']['fields']
    assert groups['memory']['status']=='Compared saved settings' and groups['memory']['fields']
    with pytest.raises(ValueError):
        local[1].cancel('tester','pack',local[4],'1','cpu')
    assert local[1].cancel('tester','pack',local[4],'2','cpu')==3


def test_missing_draft_history_blocks_association(local):
    bind(local);local[0].conn.execute('DELETE FROM local_policy_draft_revisions');local[0].conn.commit()
    with pytest.raises(ValueError):
        snap(local)
    with pytest.raises(ValueError):
        local[1].cancel('tester','pack',local[4],'1','cpu')


def test_confirmation_bound_to_actor(console,local):
    a=args(local);token=local[1].preview(*a)[1]
    console.m.users.create('another','another-password-1',role='admin')
    with pytest.raises(ValueError):
        local[1].confirm('another',*a[1:],token)
    assert snap(local)['history']==[]
