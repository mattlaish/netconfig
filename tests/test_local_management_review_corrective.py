"""Owner-approved R01/R02/R04/R05 local data integrity; disposable fixtures only."""
import json
import sqlite3
from types import SimpleNamespace

import pytest
from netconfig import device_templates as templates, ipam_local as ipam, duty_planning_local as duty
from netconfig.db import Database
from netconfig.users import Users
from netconfig.postgres_core import build_core_database, migrate_sqlite_to_postgres
from test_web_ux import console, _device
from test_inv04_local_ipam import sub, record, row
from test_ntf05_local_duty import change, setup, exchange, state


@pytest.fixture
def local_db(tmp_path):
    db=Database(tmp_path/'fixture.sqlite')
    Users(db.conn).create('admin','fixture',role='admin')
    yield db
    db.close()


def packs(console):
    console.m.settings['optional_device_templates']=True
    s=templates.DeviceTemplates(console.m)
    s.save_preset('pack','linux','tester',capabilities=['cpu'])
    return s


def test_template_portability_missing_empty_valid_and_unrecognized(local_db,tmp_path):
    db=local_db
    assert not templates.file_contains_local_data(tmp_path/'absent')
    assert not (tmp_path/'absent').exists()
    assert not templates.file_contains_local_data(db.path)
    db.conn.execute(templates._TEMPLATE_DDL);db.conn.commit()
    assert not templates.file_contains_local_data(db.path)
    db.conn.execute('INSERT INTO device_setup_templates VALUES(?,?,?,?)',('fixture','revision','{}',1));db.conn.commit()
    assert templates.file_contains_local_data(db.path)
    db.conn.execute('ALTER TABLE device_setup_templates ADD COLUMN extra TEXT');db.conn.commit()
    with pytest.raises(RuntimeError,match='storage contract'):
        templates.file_contains_local_data(db.path)


def test_template_guard_missing_audited_table(console):
    s=packs(console)
    s.conn.execute('DROP TABLE device_setup_templates');s.conn.commit()
    with pytest.raises(RuntimeError,match='missing despite'):
        templates.file_contains_local_data(console.m.db.path)


def test_templates_no_longer_block_backend_switch(console,monkeypatch):
    s=packs(console); before=s.get('pack')
    def forbidden(*a,**k):
        pytest.fail('No PostgreSQL or external preflight allowed')
    monkeypatch.setattr('netconfig.postgres_core.PostgresDatabase',forbidden)
    seen=[]
    monkeypatch.setattr('netconfig.postgres_core.preflight_core_postgres',lambda *a,**k:seen.append(1) or {'ok':False,'stage':'connection','error':'fixture'})
    path=console.m.db.path
    # Saved templates migrate now: no refusal before PostgreSQL contact.
    monkeypatch.setattr('netconfig.postgres_core.PostgresDatabase',lambda *a,**k:'pg')
    assert build_core_database({'core_db_backend':'postgres','pg_host':'db.invalid','pg_dbname':'nc'},path)=='pg'
    form={'csrf':'ux-csrf','section':'db','db_scope':'core','core_db_backend':'postgres','core_db_application_name':'fixture','pg_host':'db.example.test','pg_port':'5432','pg_dbname':'fixture','pg_user':'fixture','pg_sslmode':'require','cluster_node_id':'','cluster_failure_domain':'','cluster_stale_seconds':'90','distributed_task_lease_seconds':'60'}
    status,_,body=console.request('POST','/settings-save',form,token=console.session())
    # The template guard is gone; the (forbidden) PostgreSQL preflight is what refuses.
    assert seen and 'Saved setup templates cannot be moved' not in body
    assert console.m.settings['core_db_backend']=='sqlite' and s.get('pack')==before


def test_review_pack_implicit_overwrite_refused(console):
    s=packs(console); before=s.get('pack');audit=console.m.db.recent_audit()
    _device(console.m,'fixture','192.0.2.4')
    audit=console.m.db.recent_audit()
    with pytest.raises(ValueError,match='cannot be overwritten'):
        s.save_from_device('pack','fixture','tester')
    assert s.get('pack')==before and console.m.db.recent_audit()==audit


def test_template_explicit_delete_revision_and_audit_atomicity(console,monkeypatch):
    s=packs(console); before=s.get('pack'); audit=console.m.db.recent_audit()
    with pytest.raises(ValueError,match='changed'):
        s.delete('pack','stale','tester')
    with monkeypatch.context() as m:
        def fail(*a,**k):
            raise RuntimeError('fixture audit failure')
        m.setattr(console.m.db,'audit',fail)
        with pytest.raises(RuntimeError,match='fixture audit'):
            s.delete('pack',before['revision'],'tester')
    assert s.get('pack')==before and console.m.db.recent_audit()==audit
    s.delete('pack',before['revision'],'tester')
    assert not s.all()
    assert all(r in console.m.db.recent_audit() for r in audit)
    assert console.m.db.recent_audit()[0]['action']=='device_template_delete'


def test_legacy_snapshot_overwrite_atomicity(console,monkeypatch):
    s=packs(console);_device(console.m,'fixture','192.0.2.4')
    s.save_from_device('legacy','fixture','tester');before=s.get('legacy')
    def fail(*a,**k):
        raise RuntimeError('fixture audit failure')
    monkeypatch.setattr(console.m.db,'audit',fail)
    with pytest.raises(RuntimeError):
        s.save_from_device('legacy','fixture','tester')
    assert s.get('legacy')==before


@pytest.mark.parametrize('bad',['{','null','[]','"private-fixture"','{"review_pack":null}','{"review_pack":null,"review_pack":null}'])
def test_invalid_template_isolated_and_retained(console,bad):
    s=packs(console);s.save_preset('good','linux','tester',capabilities=['cpu'])
    before=s.get('pack'); s.conn.execute('UPDATE device_setup_templates SET data=? WHERE name=?',(bad,'pack'));s.conn.commit()
    code,_,body=console.request('GET','/device-templates',token=console.session())
    assert code==200 and 'Invalid saved template; preview refused' in body and 'Record retained for recovery' in body
    assert 'private-fixture' not in body and '<option value="pack">' not in body and '<option value="good">' in body
    with pytest.raises(ValueError):
        s.preview('pack','name,host\nfixture,192.0.2.5')
    with pytest.raises(ValueError):
        s.delete('pack',before['revision'],'tester')
    assert s.get('pack')['data']==bad and not s.preview('good','name,host\nfixture,192.0.2.5')['rows'][0]['errors']


@pytest.mark.parametrize('damage', ['address','same-subnet-address','missing-audit','index','orphan-audit','lineage','archive-audit'])
def test_ipam_integrity_refuses_read_and_mutation(local_db,damage):
    db=local_db;s=ipam.LocalIPAM(db);sid,rev=sub(s);rid=record(s,sid,rev)
    if damage=='address':
        db.conn.execute('UPDATE ipam_local_records SET address=? WHERE id=?',('198.51.100.1',rid))
    elif damage=='same-subnet-address':
        db.conn.execute('UPDATE ipam_local_records SET address=? WHERE id=?',('192.0.2.9',rid))
    elif damage=='archive-audit':
        s.cancel_record('admin',rid,row(s,sid,rid)['revision']); s.subnet_lifecycle('admin',sid,rev,True)
        db.conn.execute('DELETE FROM audit WHERE action=?',('ipam_local_subnet_archive',))
    elif damage=='missing-audit':
        db.conn.execute('DELETE FROM audit WHERE action=?',('ipam_local_record_create',))
    elif damage=='index':
        db.conn.execute('DROP INDEX ipam_local_one_current')
    elif damage=='orphan-audit':
        db.conn.execute('DELETE FROM ipam_local_records WHERE id=?',(rid,))
    elif damage=='lineage':
        s.cancel_record('admin',rid,row(s,sid,rid)['revision'])
        s.restore_record('admin',rid,row(s,sid,rid)['revision'],1)
        db.conn.execute('UPDATE ipam_local_records SET label=? WHERE restored_from=?',('altered',rid))
    db.conn.commit()
    before=[tuple(r) for r in db.conn.execute('SELECT * FROM ipam_local_records').fetchall()]
    with pytest.raises(ValueError,match='integrity unavailable'):
        s.snapshot('admin',sid)
    with pytest.raises(ValueError,match='integrity unavailable'):
        record(s,sid,rev,'192.0.2.2')
    assert before==[tuple(r) for r in db.conn.execute('SELECT * FROM ipam_local_records').fetchall()]


@pytest.mark.parametrize('damage',['prior-payload','missing-middle','missing-tail','missing-audit','origin'])
def test_duty_history_integrity_refuses_read_and_mutation(local_db,damage):
    db=local_db;s=duty.LocalDutyPlanning(db);team,a,b=setup(s)
    current=s.snapshot('admin')['revision']
    if damage=='prior-payload':
        db.conn.execute('UPDATE duty_local_revisions SET payload=? WHERE revision=1',('{}',))
    elif damage=='missing-middle':
        db.conn.execute('DELETE FROM duty_local_revisions WHERE revision=2')
    elif damage=='missing-tail':
        db.conn.execute('DELETE FROM duty_local_revisions WHERE revision=?',(current,))
    elif damage=='missing-audit':
        db.conn.execute('DELETE FROM audit WHERE action=? AND target=?',('duty_local_team-add','2'))
    elif damage=='origin':
        db.conn.execute('UPDATE duty_local_revisions SET restored_from=1 WHERE revision=?',(current,))
    db.conn.commit()
    before=[tuple(r) for r in db.conn.execute('SELECT * FROM duty_local_revisions').fetchall()]
    with pytest.raises(ValueError,match='Saved planning data'):
        s.snapshot('admin')
    with pytest.raises(ValueError,match='Saved planning data'):
        s.change('admin',current,'team-add',label='Refused')
    assert before==[tuple(r) for r in db.conn.execute('SELECT * FROM duty_local_revisions').fetchall()]


def test_incomplete_legacy_snapshot_cannot_preview(console):
    s=packs(console)
    s.conn.execute('UPDATE device_setup_templates SET data=? WHERE name=?',('{}','pack'));s.conn.commit()
    with pytest.raises(ValueError,match='Incomplete or unsupported'):
        s.preview('pack','name,host\nfixture,192.0.2.5')
    assert not console.m.inv.all()
