"""Synthetic local administrative reference history; no external access."""
import concurrent.futures
from datetime import datetime, timedelta, timezone, UTC
import re
import sqlite3
import pytest
from netconfig.db import Database
from netconfig.device_templates import file_contains_local_data
from netconfig.local_support_lifecycle import Lifecycle, contains_local_data
from netconfig.postgres_core import build_core_database
from netconfig.web_support_lifecycle_review import PATH
from test_web_ux import console, _device

PRODUCTS = 'vendor,model,release\nExample,Model A,1.0'
HEADER = 'vendor,model,release,source,reported_date,review_until,support_end'

def refs(days=10, source='Bulletin A', until=30):
    today = datetime.now(UTC).date()
    return HEADER+'\n'+','.join(['Example','Model A','1.0',source,today.isoformat(),(today+timedelta(days=until)).isoformat(),(today+timedelta(days=days)).isoformat()])

@pytest.fixture
def local(console):
    return Lifecycle(console.m.db)

def save(svc, rev='0', days=10):
    return svc.change('tester',rev,'catalog',products=PRODUCTS,references=refs(days))

def link(svc, name='fixture', rev='1'):
    chosen=svc.select_asset('tester',rev,name,'0')
    return svc.change('tester',rev,'link',name=name,index='0',stamp=chosen['stamp'])

def test_version_restore_reference_only(console,local):
    _device(console.m,'fixture','192.0.2.1',enabled=False)
    assert save(local)==1 and link(local)==2 and save(local,'2',20)==3
    assert local.snapshot('tester')['links'][0]['status']=='Reconfirmation required'
    assert local.change('tester','3','restore',origin='1')==4
    snap=local.snapshot('tester')
    assert snap['history'][-1]['restored_from']==1 and snap['state']['references']==snap['history'][0]['state']['references']
    assert snap['links'][0]['comparison']=='Unknown'
    assert link(local,rev='4')==5
    assert local.snapshot('tester')['links'][0]['comparison']=='Before supplied support date'
    assert local.change('tester','5','unlink',name='fixture')==6
    snap=local.snapshot('tester');assert not snap['links'] and 'fixture' in snap['history'][1]['state']['links']
    other=Database(local.db.path)
    try:
        assert Lifecycle(other).snapshot('tester')['state']==snap['state']
    finally:
        other.close()

@pytest.mark.parametrize('products,references',[
    ('bad',HEADER), (PRODUCTS,HEADER+'\nOther,Model,1.0,Bulletin,2026-01-01,2027-01-01,2027-01-01'),
    (PRODUCTS,HEADER+'\nExample,Model A,1.0,https://example.invalid,2026-01-01,2027-01-01,2027-01-01'),
    (PRODUCTS+'\nExample,Model A,1.0',HEADER),
])
def test_invalid_catalog_atomic(local,products,references):
    with pytest.raises(ValueError):
        local.change('tester','0','catalog',products=products,references=references)
    assert local.snapshot('tester')['revision']==0

def test_reference_comparison_semantics(local):
    a=refs(10);b=refs(20,'Bulletin B').splitlines()[1]
    local.change('tester','0','catalog',products=PRODUCTS,references=a+'\n'+b)
    row=local.snapshot('tester')['report']['rows'][0]
    assert row['comparison']=='Supplied dates disagree' and row['actual_support']=='Unknown'
    local.change('tester','1','catalog',products=PRODUCTS,references=HEADER)
    assert local.snapshot('tester')['report']['rows'][0]['comparison']=='No exact supplied reference'

def test_catalog_stale_and_noop(local):
    save(local)
    with pytest.raises(ValueError):
        save(local,'0',20)
    with pytest.raises(ValueError):
        save(local,'1')
    with pytest.raises(ValueError):
        local.change('tester','1','restore',origin='1')
    assert local.snapshot('tester')['revision']==1

def test_asset_read_only_no_target(console,local):
    _device(console.m,'fixture','192.0.2.1',enabled=False,notes='private-test-notes')
    save(local);before=local.conn.total_changes
    selected=local.select_asset('tester','1','fixture','0')
    assert local.conn.total_changes==before and '192.0.2.1' not in str(selected) and 'private-test-notes' not in str(selected)
    fields='name,host,created,updated,availability_epoch,notes'
    original=[tuple(r) for r in local.conn.execute('SELECT '+fields+' FROM devices')]
    local.change('tester','1','link',name='fixture',index='0',stamp=selected['stamp'])
    assert [tuple(r) for r in local.conn.execute('SELECT '+fields+' FROM devices')]==original
    snap=local.snapshot('tester');assert '192.0.2.1' not in str(snap) and 'private-test-notes' not in str(snap)

@pytest.mark.parametrize('change',['edit','delete_recreate','delete','catalog'])
def test_stale_asset_confirmation(console,local,change):
    _device(console.m,'fixture','192.0.2.1',enabled=False);save(local)
    selected=local.select_asset('tester','1','fixture','0')
    if change=='edit':
        console.m.inv.upsert(name='fixture',notes='changed')
    elif change=='delete_recreate':
        console.m.inv.delete('fixture');_device(console.m,'fixture','192.0.2.1',enabled=False)
    elif change=='delete':
        console.m.inv.delete('fixture')
    else:
        save(local,'1',20)
    with pytest.raises(ValueError):
        local.change('tester','1','link',name='fixture',index='0',stamp=selected['stamp'])
    assert not local.snapshot('tester')['links']

def test_existing_association_requires_reconfirmation(console,local):
    _device(console.m,'fixture','192.0.2.1',enabled=False);save(local);link(local)
    console.m.inv.upsert(name='fixture',notes='changed')
    assert local.snapshot('tester')['links'][0]['status']=='Reconfirmation required'
    console.m.inv.delete('fixture');_device(console.m,'fixture','192.0.2.1',enabled=False)
    assert local.snapshot('tester')['links'][0]['comparison']=='Unknown'
    link(local,rev='2');assert local.snapshot('tester')['links'][0]['status']=='Administrative association'

def test_invalid_asset_and_index(local):
    save(local)
    for name,index in [('missing','0'),('missing','1'),('missing','-1')]:
        with pytest.raises(ValueError):
            local.select_asset('tester','1',name,index)
    assert local.snapshot('tester')['revision']==1

def test_audit_failure_rolls_back(local,monkeypatch):
    save(local)
    def fail(*a,**kw):
        raise RuntimeError('audit unavailable')
    with monkeypatch.context() as m:
        m.setattr(local.db,'audit',fail)
        with pytest.raises(RuntimeError):
            save(local,'1',20)
    assert local.snapshot('tester')['revision']==1

@pytest.mark.parametrize('sql', ['DELETE FROM local_support_lifecycle_revisions', "DELETE FROM audit WHERE action='local_support_lifecycle_revision'", "UPDATE local_support_lifecycle_revisions SET payload='{}'", "UPDATE local_support_lifecycle_revisions SET restored_from=1"])
def test_damaged_history_refused(local,sql):
    save(local);local.conn.execute(sql);local.conn.commit()
    with pytest.raises(ValueError):
        local.snapshot('tester')
    with pytest.raises(ValueError):
        save(local,'1',20)

def test_schema_loss_refused(local):
    save(local);local.conn.execute('DROP TABLE local_support_lifecycle_revisions');local.conn.commit()
    with pytest.raises(RuntimeError):
        contains_local_data(local.conn)
    with pytest.raises(RuntimeError):
        local.snapshot('tester')

def test_backend_switch_carries_lifecycle(local,monkeypatch):
    # The journal now migrates to PostgreSQL: saved revisions no longer block
    # the backend switch, and they are still verified on the SQLite source.
    assert not contains_local_data(local.conn);save(local)
    assert contains_local_data(local.conn)
    assert not file_contains_local_data(local.db.path)
    opened=[]
    monkeypatch.setattr('netconfig.postgres_core.PostgresDatabase',lambda **kw: opened.append(kw) or 'pg')
    assert build_core_database({'core_db_backend':'postgres','pg_host':'db.invalid','pg_dbname':'nc'},local.db.path)=='pg' and opened

def test_concurrent_revision(local):
    save(local)
    def writer(days):
        other=Database(local.db.path)
        try:
            try:
                return save(Lifecycle(other),'1',days)
            except ValueError:
                return 'stale'
        finally:
            other.close()
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        result=list(pool.map(writer,[20,25]))
    assert sorted(map(str,result))==['2','stale'] and local.snapshot('tester')['revision']==2

def test_backup_reopen(local,tmp_path):
    save(local);target=tmp_path/'backup.sqlite'
    with sqlite3.connect(local.db.path) as source, sqlite3.connect(target) as dest:
        source.backup(dest)
        assert dest.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        assert not dest.execute('PRAGMA foreign_key_check').fetchall()
    db=Database(target)
    try:
        assert Lifecycle(db).snapshot('tester')['state']==local.snapshot('tester')['state']
    finally:
        db.close()

def test_web_full_workflow(console,local,monkeypatch):
    _device(console.m,'fixture','192.0.2.1',enabled=False)
    def forbid(*a,**kw):
        pytest.fail('Unexpected device operation')
    monkeypatch.setattr(console.m,'_connect',forbid)
    token=console.session()
    def req(action,**kw):
        return console.request('POST',PATH,{'csrf':'ux-csrf','action':'catalog_'+action,**kw},token=token)
    assert 'Manage saved product lifecycle references' in console.request('GET',PATH,token=token)[2]
    assert req('open')[0]==200
    assert req('save',expected='0',products=PRODUCTS,references=refs())[0]==200
    code,h,body=req('select',expected='1',name='fixture',index='0');assert code==200 and 'Confirm selected association' in body
    stamp=re.search(r'name="stamp" value="([0-9a-f]{64})"',body).group(1)
    assert req('link',expected='1',name='fixture',index='0',stamp=stamp)[0]==400
    code,h,body=req('link',expected='1',name='fixture',index='0',stamp=stamp,confirm='yes')
    assert code==200 and h['Cache-Control']=='no-store' and 'Administrative association recorded' in body
    assert '192.0.2.1' not in body and 'Actual support: Unknown' in body
    assert req('save',expected='2',products=PRODUCTS,references=refs(20))[0]==200
    assert 'Historical revision 1 compared with current 3' in req('view',view='1')[2]
    assert req('restore',expected='3',origin='1')[0]==200
    assert req('unlink',expected='4',name='fixture')[0]==200

def test_web_authorization_and_fields(console,local):
    data={'csrf':'ux-csrf','action':'catalog_open'}
    assert console.request('POST',PATH,data)[0]==303
    assert console.request('POST',PATH,data,token=console.session('viewer','tester'))[0]==403
    token=console.session()
    assert console.request('POST',PATH,dict(data,csrf='wrong'),token=token)[0]==403
    assert console.request('POST',PATH,dict(data,extra='x'),token=token)[0]==400
    console.m.users.set_disabled('tester',True)
    assert console.request('POST',PATH,data,token=token)[0]==403
    with pytest.raises(PermissionError):
        local.snapshot('tester')


def test_confirmation_binds_product_selection(console,local):
    _device(console.m,'fixture','192.0.2.1',enabled=False)
    local.change('tester','0','catalog',products=PRODUCTS+'\nExample,Model B,2.0',references=refs())
    chosen=local.select_asset('tester','1','fixture','0')
    with pytest.raises(ValueError):
        local.change('tester','1','link',name='fixture',index='1',stamp=chosen['stamp'])
    assert not local.snapshot('tester')['links']


def test_stale_and_missing_dates_remain_unknown(local):
    today=datetime.now(UTC).date()
    old=(today-timedelta(days=2)).isoformat(); expired=(today-timedelta(days=1)).isoformat()
    local.change('tester','0','catalog',products=PRODUCTS,references=HEADER+'\nExample,Model A,1.0,Old bulletin,'+old+','+expired+','+old)
    row=local.snapshot('tester')['report']['rows'][0]
    assert row['comparison']=='Supplied review window expired' and row['days_to_supplied_end'] is None and row['actual_support']=='Unknown'
    local.change('tester','1','catalog',products=PRODUCTS,references=refs().rsplit(',',1)[0]+',')
    row=local.snapshot('tester')['report']['rows'][0]
    assert row['comparison']=='Supplied support date missing' and row['actual_support']=='Unknown'


def test_admin_role_rechecked(console,local):
    save(local);console.m.users.set_role('tester','viewer')
    with pytest.raises(PermissionError):
        save(local,'1',20)
    with pytest.raises(PermissionError):
        local.snapshot('tester')


def test_no_asset_rename_following(console,local):
    _device(console.m,'fixture','192.0.2.1',enabled=False);save(local);link(local)
    console.m.inv.rename('fixture','other')
    snap=local.snapshot('tester');assert snap['links'][0]['name']=='fixture' and snap['links'][0]['status']=='Reconfirmation required'
