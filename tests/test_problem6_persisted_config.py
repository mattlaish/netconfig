"""SQLite configuration-only migration, identity and offline preview."""
import sqlite3
from types import SimpleNamespace

import pytest
from netconfig import monitor_checks, monitor
from netconfig.db import Database
from netconfig.inventory import Inventory
from netconfig.web_forms import save_device


def rows(db, device='local'):
    return {(r['kind'],r['target']):dict(r) for r in db.conn.execute(
        'SELECT * FROM monitor_checks WHERE device=? ORDER BY kind,target',(device,)).fetchall()}


def legacy_fixture(path):
    db=Database(str(path))
    inv=Inventory(db.conn)
    inv.upsert(name='local',host='service.example.test',device_type='system,application',
               monitor_ports='tcp/25,dns-a=192.0.2.7',monitor_urls='https://service.example.test/health 200')
    db.record_result('local','port','tcp/25','open',observed_at=123)
    db.conn.execute('DROP TABLE monitor_checks')
    db.conn.execute('DELETE FROM storage_meta WHERE key=?',(monitor_checks._STORAGE_KEY,))
    db.conn.commit()
    before=inv.get('local')
    history=[dict(r) for r in db.conn.execute('SELECT * FROM monitor_results').fetchall()]
    db.close()
    return before,history


def test_actual_legacy_backfill_preserves_rows_and_reopen(tmp_path):
    path=tmp_path/'core.db'
    before,history=legacy_fixture(path)
    db=Database(str(path))
    assert Inventory(db.conn).get('local')==before
    assert [dict(r) for r in db.conn.execute('SELECT * FROM monitor_results').fetchall()]==history
    first=rows(db)
    assert set(first)==set(monitor.saved_check_targets(before))
    assert all(r['revision']==1 for r in first.values())
    db.close()
    db=Database(str(path))
    assert rows(db)==first
    assert monitor_checks.stored_config_summary(db.conn,'local')['state']=='CONSISTENT'
    db.close()


def test_migration_failure_rolls_back_table_and_marker(tmp_path,monkeypatch):
    path=tmp_path/'core.db'
    legacy_fixture(path)
    original=monitor_checks._sync_config
    def fail(conn,before,after):
        original(conn,before,after)
        raise RuntimeError('fixture migration interruption')
    monkeypatch.setattr(monitor_checks,'_sync_config',fail)
    with pytest.raises(RuntimeError,match='fixture migration interruption'):
        Database(str(path))
    with sqlite3.connect(path) as raw:
        assert raw.execute("SELECT 1 FROM sqlite_master WHERE name='monitor_checks'").fetchone() is None
        assert raw.execute('SELECT 1 FROM storage_meta WHERE key=?',(monitor_checks._STORAGE_KEY,)).fetchone() is None
        assert raw.execute('SELECT count(*) FROM devices').fetchone()[0]==1
        assert raw.execute('SELECT count(*) FROM monitor_results').fetchone()[0]==1
    monkeypatch.setattr(monitor_checks,'_sync_config',original)
    db=Database(str(path))
    assert len(rows(db))==3
    db.close()


def test_edit_rename_recreate_identity_and_history(tmp_path):
    db=Database(str(tmp_path/'core.db')); inv=Inventory(db.conn)
    inv.upsert(name='local',host='service.example.test',device_type='application',monitor_urls='https://service.example.test/ 200')
    key=('http','https://service.example.test/')
    first=rows(db)[key]
    inv.upsert(name='local',monitor_urls='https://service.example.test/ 204')
    second=rows(db)[key]
    assert second['id']==first['id'] and second['revision']==2 and second['expected_json']=='204'
    inv.upsert(name='local',notes='non-configuration edit')
    assert rows(db)[key]==second
    inv.rename('local','renamed')
    assert rows(db,'renamed')[key]['id']==first['id'] and not rows(db)
    inv.delete('renamed')
    inv.upsert(name='renamed',host='service.example.test',device_type='application',monitor_urls='https://service.example.test/ 204')
    assert rows(db,'renamed')[key]['id']!=first['id']
    db.close()


def test_host_change_and_removed_target_do_not_reuse_id(tmp_path):
    db=Database(str(tmp_path/'core.db')); inv=Inventory(db.conn)
    inv.upsert(name='local',host='a.example.test',device_type='system',monitor_ports='25,443')
    before=rows(db)
    inv.upsert(name='local',host='b.example.test')
    after=rows(db)
    assert all(before[k]['id']!=after[k]['id'] for k in before)
    inv.upsert(name='local',monitor_ports='443')
    inv.upsert(name='local',monitor_ports='25,443')
    assert rows(db)[('port','tcp/25')]['id']!=after[('port','tcp/25')]['id']
    assert rows(db)[('port','tcp/443')]['id']==after[('port','tcp/443')]['id']
    db.close()


def test_config_write_failure_rolls_back_legacy_inventory(tmp_path):
    db=Database(str(tmp_path/'core.db')); inv=Inventory(db.conn)
    inv.upsert(name='local',host='a.example.test',device_type='system',monitor_ports='25')
    before=inv.get('local'); old=rows(db)
    db.conn.execute("CREATE TRIGGER fail_config BEFORE INSERT ON monitor_checks BEGIN SELECT RAISE(ABORT,'fixture insert'); END")
    db.conn.commit()
    with pytest.raises(sqlite3.IntegrityError,match='fixture insert'):
        inv.upsert(name='local',monitor_ports='25,443')
    assert inv.get('local')==before and rows(db)==old
    db.close()


def test_drift_visible_and_not_silently_repaired(tmp_path):
    db=Database(str(tmp_path/'core.db')); inv=Inventory(db.conn)
    inv.upsert(name='local',host='a.example.test',device_type='application',monitor_urls='https://a.example.test/ 200')
    db.conn.execute("UPDATE monitor_checks SET expected_json='999' WHERE device='local'")
    db.conn.commit()
    before=inv.get('local'); old=rows(db)
    assert monitor_checks.stored_config_summary(db.conn,'local')['state']=='INCONSISTENT'
    with pytest.raises(ValueError,match='inconsistent'):
        inv.upsert(name='local',monitor_urls='https://a.example.test/ 204')
    assert inv.get('local')==before and rows(db)==old
    db.close()


def test_preview_no_manager_or_secret_reads_and_no_value_echo():
    class Handler:
        @property
        def manager(self):
            raise AssertionError('preview touched manager')
        def _send(self, body, status=200):
            return status,body
    form={'preview_checks':['1'],'device_type':['system','application'],'host':['service.example.test'],
          'monitor_ports':['25,dns-a=192.0.2.7'],'monitor_urls':['https://service.example.test/?secret=fixture-sensitive 200'],
          'ssh_password':['fixture-password']}
    status,body=save_device(Handler(),form,{'role':'admin'})
    assert status==200 and 'Offline check preview' in body and 'No settings saved' in body
    assert '<td>http</td><td>1</td><td>1</td>' in body
    assert '<td>dns</td><td>1</td><td>1</td>' in body
    assert 'fixture-sensitive' not in body and 'fixture-password' not in body and '192.0.2.7' not in body
    form['monitor_ports']=['dns-a=bad']
    assert save_device(Handler(),form,{'role':'admin'})[0]==400


def test_preview_permission_gate():
    class Handler:
        def _dashboard(self,sess,flash):
            return flash
        @property
        def manager(self):
            raise AssertionError('unauthorized preview touched manager')
    assert save_device(Handler(),{'preview_checks':['1']},{'role':'viewer'})=='Not permitted.'


def test_unknown_backend_configuration_storage_refused():
    # SQLite and PostgreSQL both carry the catalog now (native tests cover PG).
    with pytest.raises(ValueError,match='not qualified'):
        monitor_checks.migrate_config(SimpleNamespace(dialect='mysql'))


def test_damaged_catalog_refuses_portable_copy_before_target_access(tmp_path):
    from netconfig.postgres_core import migrate_sqlite_to_postgres
    path=tmp_path/'core.db'; db=Database(str(path))
    Inventory(db.conn).upsert(name='local',host='a.example.test',device_type='system',monitor_ports='25')
    db.conn.execute("UPDATE storage_meta SET value='other' WHERE key='monitor_checks_config_migration'"); db.conn.commit()
    db.close()
    class NoTarget:
        @property
        def conn(self):
            raise AssertionError('damaged copy accessed target')
    with pytest.raises(RuntimeError,match='marker'):
        migrate_sqlite_to_postgres(str(path),NoTarget())


def test_invalid_legacy_marker_preserved_and_visible(tmp_path):
    db=Database(str(tmp_path/'core.db')); inv=Inventory(db.conn)
    inv.upsert(name='local',host='a.example.test',device_type='system',monitor_ports='25,dns-a=bad')
    assert inv.get('local')['monitor_ports']=='25,dns-a=bad'
    assert set(rows(db))=={('port','tcp/25')}
    assert monitor_checks.stored_config_summary(db.conn,'local')['state']=='LEGACY_INVALID'
    db.close()


def test_per_kind_replacement_preserves_other_legacy_text_and_existing_identities():
    original={'monitor_ports':'25, dns-a=192.0.2.7, 443', 'monitor_urls':'https://fixture.example.test/private?token=old 200'}
    assert monitor_checks.materialize_editor({},original,{'system','application'}) == (original['monitor_ports'],original['monitor_urls'])
    ports,urls=monitor_checks.materialize_editor({'monitor_replace':['dns'],'monitor_edit_dns':['dns-a=192.0.2.8']},original,{'system','application'})
    assert ports=='25,dns-a=192.0.2.8,443' and urls==original['monitor_urls']
    ports,urls=monitor_checks.materialize_editor({'monitor_replace':['dns'],'monitor_edit_dns':['']},original,{'system','application'})
    assert ports=='25,443' and urls==original['monitor_urls']


@pytest.mark.parametrize('form,types', [
    ({'monitor_ports':['443']},{'system'}),
    ({'monitor_replace':['dns','dns'],'monitor_edit_dns':['']},{'system'}),
    ({'monitor_replace':['unknown']},{'system'}),
    ({'monitor_edit_dns':['dns-a=192.0.2.7']},{'system'}),
    ({'monitor_replace':['dns'],'monitor_edit_dns':['25']},{'system'}),
    ({'monitor_replace':['dns'],'monitor_edit_dns':['']},{'network'}),
    ({'monitor_replace':['port'],'monitor_edit_port':['bogus']},{'system'}),
    ({'monitor_replace':['http']},{'application'}),
])
def test_editor_rejects_ambiguous_or_cross_kind_replacements(form,types):
    with pytest.raises(ValueError):
        monitor_checks.materialize_editor(form,{},types)


def test_editor_token_is_session_bound_and_changes_on_revision_or_identity(tmp_path):
    db=Database(str(tmp_path/'core.db')); inv=Inventory(db.conn)
    inv.upsert(name='local',host='a.example.test',device_type='application',monitor_urls='https://a.example.test/ 200')
    sess={}; key=monitor_checks.editor_session_key(sess,create=True)
    assert key==monitor_checks.editor_session_key(sess) and key!=monitor_checks.editor_session_key({},create=True)
    first=monitor_checks.editor_token(db.conn,'local',key)
    assert first==monitor_checks.editor_token(db.conn,'local',key)
    assert first!=monitor_checks.editor_token(db.conn,'local','other-key')
    inv.upsert(name='local',monitor_urls='https://a.example.test/ 204')
    assert first!=monitor_checks.editor_token(db.conn,'local',key)
    second=monitor_checks.editor_token(db.conn,'local',key)
    inv.delete('local');inv.upsert(name='local',host='a.example.test',device_type='application',monitor_urls='https://a.example.test/ 204')
    assert second!=monitor_checks.editor_token(db.conn,'local',key)
    db.close()


@pytest.mark.parametrize('kind,prefix', [(k,p[0]) for k,_,p in monitor_checks.EDITOR_GROUPS if p])
def test_existing_adapter_group_boundaries_only(kind,prefix):
    # These strings are deliberately offline syntax fixtures, not executable settings.
    original={'monitor_ports':','.join(['25']+[p[0]+'old' for k,_,p in monitor_checks.EDITOR_GROUPS if p])}
    form={'monitor_replace':[kind],'monitor_edit_'+kind:[prefix+'replacement']}
    ports,_=monitor_checks.materialize_editor(form,original,{'system'})
    assert ports==original['monitor_ports'].replace(prefix+'old',prefix+'replacement')


def _status_fixture(spec=' service.example.test/?private=fixture 200 ,\n https://service.example.test/other\t204 '):
    return {'name':'local','host':'service.example.test','device_type':'application','monitor_urls':spec,'monitor_ports':''}


def _status_form(row='2',status='206',**kwargs):
    return dict({'orig_name':['local'],'host':['service.example.test'],
                 'monitor_edit_http_row':[row],'monitor_edit_http_status':[status]},**kwargs)


def test_typed_http_status_only_preserves_identity_and_other_text():
    from netconfig import appmon
    dev=_status_fixture()
    assert monitor_checks.http_expectation_options(dev)==[(1,200),(2,204)]
    _,spec=monitor_checks.materialize_editor(_status_form(),dev,{'application'})
    assert spec==' service.example.test/?private=fixture 200 ,\n https://service.example.test/other 206 '
    assert appmon.parse_targets(spec,dev['host'])==[('https://service.example.test/?private=fixture',200),('https://service.example.test/other',206)]
    assert monitor_checks.materialize_editor(_status_form(status='204'),dev,{'application'})[1]==dev['monitor_urls']
    assert monitor_checks.materialize_editor(_status_form(status=''),dev,{'application'})[1].endswith('/other ')


@pytest.mark.parametrize('spec', ['', 'https://a.example.test/ 200,https://a.example.test/ 204',
    'https://a.example.test/ 200 ignored', 'https://a.example.test/ 999',
    ','.join(f'https://fixture.example.test/{i} 200' for i in range(33))])
def test_typed_http_status_ambiguous_legacy_refused(spec):
    dev=_status_fixture(spec)
    assert monitor_checks.http_expectation_options(dev)==[]
    with pytest.raises(ValueError):
        monitor_checks.materialize_editor(_status_form(row='1'),dev,{'application'})


@pytest.mark.parametrize('patch,types', [
    ({'monitor_edit_http_row':['0']},{'application'}),
    ({'monitor_edit_http_row':['3']},{'application'}),
    ({'monitor_edit_http_row':['1','2']},{'application'}),
    ({'monitor_edit_http_status':['200','204']},{'application'}),
    ({'monitor_edit_http_status':['099']},{'application'}),
    ({'monitor_edit_http_status':['600']},{'application'}),
    ({'monitor_edit_http_status':['200 https://other.example.test/']},{'application'}),
    ({'monitor_edit_http_row':['']},{'application'}),
    ({'monitor_edit_http_status':[]},{'application'}),
    ({'host':['different.example.test']},{'application'}),
    ({'copy_from':['local']},{'application'}),
    ({'orig_name':['']},{'application'}),
    ({},{'system','application'}),
    ({'monitor_replace':['http'],'monitor_edit_http':['https://different.example.test/']},{'application'}),
])
def test_typed_http_status_rejects_scope_and_ambiguity(patch,types):
    with pytest.raises(ValueError):
        monitor_checks.materialize_editor(_status_form(**patch),_status_fixture(),types)


def test_typed_ntp_limit_changes_only_existing_expectation():
    dev={'name':'local','host':'192.0.2.10','device_type':'system','monitor_ports':'25, NTP-OFFSET-MS=100, 443','monitor_urls':''}
    form={'orig_name':['local'],'host':[dev['host']],'monitor_edit_ntp_limit':['125']}
    assert monitor_checks.ntp_expectation_option(dev)==100
    assert monitor_checks.materialize_editor(form,dev,{'system'})==('25, NTP-OFFSET-MS=125, 443','')
    assert monitor_checks.materialize_editor(dict(form,monitor_edit_ntp_limit=['100']),dev,{'system'})[0]==dev['monitor_ports']
    assert monitor_checks.materialize_editor(dict(form,monitor_edit_ntp_limit=['']),dev,{'system'})[0]==dev['monitor_ports']


@pytest.mark.parametrize('spec,limit,patch', [
    ('25','100',{}), ('ntp-offset-ms=1,ntp-offset-ms=2','100',{}),
    ('ntp-offset-ms=100','0',{}),('ntp-offset-ms=100','60001',{}),
    ('ntp-offset-ms=100','1.5',{}),('ntp-offset-ms=100','100,443',{}),
    ('ntp-offset-ms=100','100',{'host':['192.0.2.11']}),
    ('ntp-offset-ms=100','100',{'monitor_replace':['port'],'monitor_edit_port':['443']}),
    ('ntp-offset-ms=100','100',{'copy_from':['local']}),
])
def test_typed_ntp_limit_refuses_new_check_scope_and_invalid_value(spec,limit,patch):
    dev={'name':'local','host':'192.0.2.10','device_type':'system','monitor_ports':spec}
    form=dict({'orig_name':['local'],'host':[dev['host']],'monitor_edit_ntp_limit':[limit]},**patch)
    with pytest.raises(ValueError):
        monitor_checks.materialize_editor(form,dev,{'system'})


def _identity_audit(db):
    import json
    return [(r['target'], json.loads(r['detail'])) for r in db.conn.execute(
        "SELECT target,detail FROM audit WHERE action='monitor_config_identity' ORDER BY id").fetchall()]


def test_config_identity_receipts_preserve_lifecycle_and_unattributed_samples(tmp_path):
    db=Database(str(tmp_path/'core.db')); inv=Inventory(db.conn)
    url='https://service.example.test/?private=receipt-private-fixture'
    inv.upsert(name='local',host='service.example.test',device_type='application',monitor_urls=url+' 200')
    uid=rows(db)[('http',url)]['id']
    db.record_result('local','http',url,'up',observed_at=123)
    history=[dict(r) for r in db.conn.execute('SELECT * FROM monitor_results').fetchall()]
    inv.upsert(name='local',monitor_urls=url+' 204')
    inv.upsert(name='local',notes='unchanged check')
    inv.rename('local','renamed')
    inv.delete('renamed')
    inv.upsert(name='renamed',host='service.example.test',device_type='application',monitor_urls=url+' 204')
    other=rows(db,'renamed')[('http',url)]['id']
    assert other!=uid
    events=_identity_audit(db)
    assert [(name,e['id'],e['transition'],e['before_revision'],e['after_revision']) for name,e in events]==[
        ('local',uid,'created',None,1),('local',uid,'revised',1,2),
        ('local',uid,'renamed',2,2),('renamed',uid,'retired',2,None),
        ('renamed',other,'created',None,1)]
    assert events[2][1]['renamed_to']=='renamed'
    assert all(e['kind']=='http' for _,e in events)
    assert 'receipt-private-fixture' not in str(events) and 'service.example.test' not in str(events)
    assert [dict(r) for r in db.conn.execute('SELECT * FROM monitor_results').fetchall()]==history
    summary=monitor_checks.stored_config_summary(db.conn,'renamed')
    assert summary['identities']==[(other,'http',1)] and url not in str(summary)
    db.close()


@pytest.mark.parametrize('operation',['revise','rename','delete'])
def test_identity_audit_failure_rolls_back_owned_configuration_change(tmp_path,operation):
    db=Database(str(tmp_path/'core.db')); inv=Inventory(db.conn)
    inv.upsert(name='local',host='service.example.test',device_type='application',monitor_urls='https://service.example.test/ 200')
    before=inv.get('local'); saved=rows(db); evidence=_identity_audit(db)
    db.conn.execute("CREATE TRIGGER fail_identity_audit BEFORE INSERT ON audit WHEN NEW.action='monitor_config_identity' BEGIN SELECT RAISE(ABORT,'fixture audit failure'); END")
    db.conn.commit()
    with pytest.raises(sqlite3.IntegrityError,match='fixture audit failure'):
        if operation=='revise':
            inv.upsert(name='local',monitor_urls='https://service.example.test/ 204')
        elif operation=='rename':
            inv.rename('local','renamed')
        else:
            inv.delete('local')
    assert inv.get('local')==before and rows(db)==saved and inv.get('renamed') is None
    assert _identity_audit(db)==evidence
    db.close()


def test_existing_migration_does_not_fabricate_identity_or_history_receipts(tmp_path):
    path=tmp_path/'core.db'
    legacy_fixture(path)
    with sqlite3.connect(path) as raw:
        raw.execute("DELETE FROM audit WHERE action='monitor_config_identity'")
    db=Database(str(path))
    assert len(rows(db))==3 and not _identity_audit(db)
    assert db.conn.execute('SELECT count(*) AS n FROM monitor_results').fetchone()['n']==1
    db.close()


def test_invalid_catalog_identity_is_not_presented_as_proof(tmp_path):
    db=Database(str(tmp_path/'core.db')); inv=Inventory(db.conn)
    inv.upsert(name='local',host='service.example.test',device_type='application',monitor_urls='https://service.example.test/ 200')
    db.conn.execute("UPDATE monitor_checks SET id='fixture-sensitive-invalid-id'")
    db.conn.commit()
    summary=monitor_checks.stored_config_summary(db.conn,'local')
    assert summary=={'state':'INCONSISTENT','groups':{}}
    db.close()
