"""Local administrative publication contracts; no native PG or device activity."""
import sqlite3
import pytest
from netconfig import ipam_local as ipam
from netconfig.db import Database
from netconfig.users import Users
from netconfig.local_policy_drafts import Drafts
from netconfig.local_support_lifecycle import Lifecycle
from test_web_ux import console
from test_dsc0708_policy_draft import setup, blank
from test_cfg07_persistent_lifecycle import PRODUCTS, refs


def inject(db, monkeypatch, fault):
    original = db.audit
    def bad(actor, action, target='', detail=''):
        if fault == 'missing':
            return
        if fault == 'different':
            return original(actor, action, target, 'different')
        original(actor, action, target, detail)
        original(actor, action, target, detail)
    monkeypatch.setattr(db, 'audit', bad)


@pytest.mark.parametrize('fault', ['missing', 'different', 'duplicate'])
def test_lifecycle_unconfirmed_revision_rollback(console, monkeypatch, fault):
    db = console.m.db; svc = Lifecycle(db)
    assert svc.change('tester','0','catalog',products=PRODUCTS,references=refs()) == 1
    before = svc.snapshot('tester')['history']
    with monkeypatch.context() as m:
        inject(db,m,fault)
        with pytest.raises(ValueError):
            svc.change('tester','1','catalog',products=PRODUCTS,references=refs(20))
    assert svc.snapshot('tester')['history'] == before
    other = Database(db.path)
    try:
        assert Lifecycle(other).snapshot('tester')['history'] == before
    finally:
        other.close()
    assert svc.change('tester','1','catalog',products=PRODUCTS,references=refs(20)) == 2


@pytest.mark.parametrize('fault', ['missing', 'different', 'duplicate'])
def test_draft_unconfirmed_restore_rollback(console, monkeypatch, fault):
    db=console.m.db; _,pack,form=setup(console,'linux',['cpu']); rev=form['revision']
    svc=Drafts(db)
    for i,value in enumerate(('80','90')):
        assert svc.save('tester','pack',rev,str(i),dict(blank(pack), **{'cpu.value.warning_above':value})) == i+1
    before=svc.snapshot('tester','pack',rev)['history']
    with monkeypatch.context() as m:
        inject(db,m,fault)
        with pytest.raises(ValueError):
            svc.save('tester','pack',rev,'2',restore='1')
    assert svc.snapshot('tester','pack',rev)['history']==before
    assert svc.save('tester','pack',rev,'2',restore='1')==3


@pytest.fixture
def registry(tmp_path):
    db=Database(tmp_path/'registry.sqlite'); Users(db.conn).create('admin','fixture',role='admin')
    try:
        yield db,ipam.LocalIPAM(db)
    finally:
        db.close()


@pytest.mark.parametrize('operation', ['subnet','archive','restore_subnet','record','cancel','restore_record','renew'])
def test_ipam_unconfirmed_publication_rollback(registry,monkeypatch,operation):
    db,svc=registry
    sid=svc.add_subnet('admin','192.0.2.0/24','fixture')
    if operation=='restore_subnet':
        svc.subnet_lifecycle('admin',sid,svc._subnet(sid)['revision'],True)
    if operation in ('cancel','restore_record','renew'):
        rid=svc.add_record('admin',sid,svc._subnet(sid)['revision'],'192.0.2.1','reservation','fixture',1)
        if operation=='restore_record':
            svc.cancel_record('admin',rid,svc._record(rid)['revision'])
    def state():
        return [list(map(tuple, db.conn.execute('SELECT * FROM '+table+' ORDER BY id').fetchall())) for table in ('ipam_local_subnets','ipam_local_records','audit')]
    before=state()
    def perform():
        if operation=='subnet':
            return svc.add_subnet('admin','198.51.100.0/24','other')
        if operation in ('archive','restore_subnet'):
            return svc.subnet_lifecycle('admin',sid,svc._subnet(sid)['revision'],operation=='archive')
        if operation=='record':
            return svc.add_record('admin',sid,svc._subnet(sid)['revision'],'192.0.2.2','reservation','fixture',1)
        if operation=='cancel':
            return svc.cancel_record('admin',rid,svc._record(rid)['revision'])
        if operation=='restore_record':
            return svc.restore_record('admin',rid,svc._record(rid)['revision'],2)
        return svc.renew_reservation('admin',rid,svc._record(rid)['revision'],2)
    with monkeypatch.context() as m:
        inject(db,m,'missing')
        with pytest.raises(ValueError):
            perform()
    assert state()==before
    assert perform()
    ipam.validate_saved_registry(db.conn)


@pytest.mark.parametrize('drop_schema',[False,True])
def test_ipam_retained_audit_blocks_empty_registry_portability(registry,drop_schema):
    db,svc=registry; svc.add_subnet('admin','192.0.2.0/24','fixture')
    db.conn.execute('DELETE FROM ipam_local_subnets'); db.conn.commit()
    if drop_schema:
        db.conn.execute('DROP TABLE ipam_local_records'); db.conn.execute('DROP TABLE ipam_local_subnets')
        db.conn.execute("DELETE FROM storage_meta WHERE key='ipam_local_schema'"); db.conn.commit()
        with pytest.raises(RuntimeError):
            ipam.file_contains_local_data(db.path)
        with pytest.raises(RuntimeError):
            ipam.initialize(db)
    else:
        assert ipam.file_contains_local_data(db.path)
        with pytest.raises(ValueError):
            svc.snapshot('admin')
