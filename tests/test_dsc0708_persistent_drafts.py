"""Synthetic local management records only; no observation, execution or external services."""
import json
import sqlite3
import concurrent.futures
from types import SimpleNamespace
import pytest
from netconfig.local_policy_drafts import Drafts, contains_local_data
from netconfig.template_policy_draft import _specs
from netconfig.device_templates import file_contains_local_data
from netconfig.db import Database
from netconfig.postgres_core import build_core_database, migrate_sqlite_to_postgres
from test_dsc0708_policy_draft import setup, blank
from test_web_ux import console, _device


@pytest.fixture
def local(console):
    service,pack,form=setup(console,'linux',['cpu'])
    return console.m.db,Drafts(console.m.db),service,pack,form['revision']


def values(pack,value='80'):
    return dict(blank(pack), **{'cpu.value.warning_above':value})


def save(local,value='80',expected='0'):
    db,drafts,service,pack,rev=local
    return drafts.save('tester','pack',rev,expected,values(pack,value))


def snap(local):
    return local[1].snapshot('tester','pack',local[4])


def test_version_restore_and_restart(local):
    db,drafts,service,pack,rev=local
    assert save(local)==1 and save(local,'90','1')==2
    assert drafts.save('tester','pack',rev,'2',restore='1')==3
    history=snap(local)['history']
    assert [r['proposal']['cpu.value.warning_above'] for r in history]==['80','90','80']
    assert history[2]['restored_from']==1 and history[0]['restored_from'] is None
    other=Database(db.path)
    try:
        assert Drafts(other).snapshot('tester','pack',rev)['history']==history
    finally: other.close()


@pytest.mark.parametrize('expected,value',[('1','80'),('0','101'),('0','-1'),('0','NaN'),('0','<invalid>')])
def test_invalid_initial_save(local,expected,value):
    with pytest.raises(ValueError):
        save(local,value,expected)
    assert snap(local)['history']==[]


def test_stale_noop_and_restore_rejected(local):
    save(local)
    for expected,value in [('0','90'),('1','80')]:
        with pytest.raises(ValueError):
            save(local,value,expected)
    with pytest.raises(ValueError):
        local[1].save('tester','pack',local[4],'1',restore='1')
    assert len(snap(local)['history'])==1


def test_audit_failure_rolls_back(local,monkeypatch):
    db,drafts,service,pack,rev=local
    def fail(*a,**kw):
        raise RuntimeError('audit unavailable')
    with monkeypatch.context() as m:
        m.setattr(db,'audit',fail)
        with pytest.raises(RuntimeError):
            save(local)
    assert snap(local)['history']==[]


def test_deleted_pack_retains_history_no_rebind(local):
    db,drafts,service,pack,rev=local
    save(local);service.delete('pack',rev,'tester')
    replacement=service.save_preset('pack','linux','tester',capabilities=['cpu'])
    assert replacement!=rev and not snap(local)['editable'] and len(snap(local)['history'])==1
    assert drafts.snapshot('tester','pack',replacement)['history']==[]
    with pytest.raises(ValueError):
        save(local,'90','1')
    assert ('pack',rev) in drafts.series('tester')


@pytest.mark.parametrize('sql',["DELETE FROM local_policy_draft_revisions", "DELETE FROM audit WHERE action='local_policy_draft_revision'", "UPDATE local_policy_draft_revisions SET actor='changed'", "UPDATE local_policy_draft_revisions SET payload='{}'"])
def test_damage_refused(local,sql):
    save(local);local[0].conn.execute(sql);local[0].conn.commit()
    with pytest.raises(ValueError):
        snap(local)
    with pytest.raises(ValueError):
        save(local,'90','1')


def test_migration_guard_even_after_pack_deletion(local,monkeypatch):
    db,drafts,service,pack,rev=local
    save(local);service.delete('pack',rev,'tester')
    assert file_contains_local_data(db.path)
    def forbidden(*a,**kw):
        pytest.fail('External backend must not be opened')
    monkeypatch.setattr('netconfig.postgres_core.PostgresDatabase',forbidden)
    with pytest.raises(RuntimeError,match='Saved setup templates'):
        build_core_database({'core_db_backend':'postgres'},db.path)
    with pytest.raises(RuntimeError,match='saved setup templates'):
        migrate_sqlite_to_postgres(db.path,object())


def test_empty_storage_and_missing_schema(local):
    db,drafts,service,pack,rev=local
    assert not contains_local_data(db.conn)
    db.conn.execute('DROP TABLE local_policy_draft_revisions');db.conn.commit()
    with pytest.raises(RuntimeError):
        contains_local_data(db.conn)
    with pytest.raises(RuntimeError):
        snap(local)


def test_concurrent_revision_cas(local):
    db,drafts,service,pack,rev=local
    save(local)
    def writer(v):
        other=Database(db.path)
        try:
            try:
                return Drafts(other).save('tester','pack',rev,'1',values(pack,v))
            except ValueError:
                return 'stale'
        finally:other.close()
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        result=list(pool.map(writer,['85','90']))
    assert sorted(map(str,result))==['2','stale'] and len(snap(local)['history'])==2


def sensor(console,typ='snmp.host.cpu',definitions=None,limits=None):
    _device(console.m,'fixture','192.0.2.1',enabled=False)
    ident='a'*32;revision='b'*32
    defs=_specs('cpu')[0] if definitions is None else definitions
    db=console.m.db
    db.conn.execute('INSERT INTO channel_sensors(id,sensor_type,device,resource,primary_channel,definitions,limits_json,revision) VALUES(?,?,?,?,?,?,?,?)',
                    (ident,typ,'fixture','private-resource','value',json.dumps(defs),json.dumps({'value':{'warning_above':70}} if limits is None else limits),revision))
    db.conn.commit();return ident,revision


def test_current_saved_comparison_is_read_only(console,local):
    save(local);ident,revision=sensor(console);db,drafts,_,_,rev=local
    before=db.conn.total_changes
    actual,rows=drafts.compare('tester','pack',rev,'1','cpu',ident)
    assert actual==revision and ('cpu.value.warning_above',70,'80') in rows
    assert db.conn.total_changes==before
    assert 'private-resource' not in str(rows)


@pytest.mark.parametrize('kind',['wrong_type','wrong_definitions','invalid_limits','missing'])
def test_incompatible_saved_channel(console,local,kind):
    save(local)
    kw={'wrong_type':{'typ':'snmp.host.memory'},'wrong_definitions':{'definitions':[]},'invalid_limits':{'limits':{'invalid':{'warning_above':70}}},'missing':{}}[kind]
    ident,_=sensor(console,**kw)
    with pytest.raises(ValueError):
        local[1].compare('tester','pack',local[4],'1','cpu','c'*32 if kind=='missing' else ident)


def test_web_saved_lifecycle(console,local):
    db,drafts,svc,pack,rev=local;admin=console.session()
    base={'csrf':'ux-csrf','name':'pack','revision':rev}
    def req(action,**f):
        return console.request('POST','/device-template-action',{**base,'action':'persistent_draft_'+action,**f},token=admin)
    assert req('open')[0]==200
    status,h,body=req('save',expected='0',**values(pack));assert status==200 and 'Draft revision saved' in body and h['Cache-Control']=='no-store'
    assert req('save',expected='0',**values(pack,'90'))[0]==400
    assert req('save',expected='1',**values(pack,'90'))[0]==200
    assert 'Baseline revision 0; selected revision 1' in req('open',view='1')[2]
    assert 'Baseline revision 2; selected revision 1' in req('open',view='1',baseline='2')[2]
    assert req('open',view='1',baseline='99')[0]==400
    assert req('restore',expected='2',origin='1')[0]==200
    ident,rev_sensor=sensor(console)
    before=db.conn.total_changes
    body=req('compare',view='3',capability='cpu',sensor_id=ident)[2]
    assert 'Saved channel setting difference' in body and rev_sensor in body and 'private-resource' not in body
    assert db.conn.total_changes==before
    assert 'value=apply' not in body
    assert console.request('POST','/device-template-action',{'csrf':'ux-csrf','action':'persistent_draft_list'},token=admin)[0]==200


def test_web_gates_and_strict_forms(console,local):
    _,_,_,pack,rev=local
    f={'csrf':'ux-csrf','action':'persistent_draft_save','name':'pack','revision':rev,'expected':'0',**values(pack)}
    admin=console.session()
    assert console.request('POST','/device-template-action',f,token=console.session('viewer'))[0]==403
    assert console.request('POST','/device-template-action',{**f,'csrf':'bad'},token=admin)[0]==403
    assert console.request('POST','/device-template-action',{**f,'enabled':'true'},token=admin)[0]==400
    assert console.request('POST','/device-template-action',{**f,'expected':['0','1']},token=admin)[0]==400
    console.m.settings['optional_device_templates']=False
    assert console.request('POST','/device-template-action',f,token=admin)[0]==403
    assert snap(local)['history']==[]


def test_non_sqlite_rejected():
    with pytest.raises(ValueError):
        Drafts(SimpleNamespace(dialect='postgres'))


def test_backup_reopen_retains_draft_history(local,tmp_path):
    db,drafts,_,_,rev=local;save(local);save(local,'95','1')
    path=tmp_path/'copy.sqlite'
    with sqlite3.connect(db.path) as src, sqlite3.connect(path) as dest:
        src.backup(dest)
    other=Database(path)
    try:
        assert Drafts(other).snapshot('tester','pack',rev)==snap(local)
        assert other.conn.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
    finally:other.close()


def test_disabled_admin_rechecked(console,local):
    from netconfig.users import Users
    save(local)
    Users(local[0].conn).set_disabled('tester',True)
    with pytest.raises(PermissionError):
        snap(local)
    with pytest.raises(PermissionError):
        save(local,'90','1')


@pytest.mark.parametrize('family',['router','switch','firewall','linux','windows','application'])
def test_all_families_persist(console,family):
    svc,pack,form=setup(console,family);d=Drafts(console.m.db)
    assert d.save('tester','pack',form['revision'],'0',blank(pack))==1
    assert d.snapshot('tester','pack',form['revision'])['history'][0]['pack']==pack
