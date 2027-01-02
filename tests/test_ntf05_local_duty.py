"""Administrative-only, disposable SQLite and local HTTP fixtures."""
import concurrent.futures
import csv
import io
import sqlite3
from types import SimpleNamespace

import pytest

from netconfig import duty_planning_local as duty
from netconfig.db import Database
from netconfig.users import Users
from netconfig.postgres_core import build_core_database, migrate_sqlite_to_postgres
from test_web_ux import console


@pytest.fixture
def local(tmp_path):
    db=Database(tmp_path/'test.sqlite')
    Users(db.conn).create('admin','fixture',role='admin')
    yield db,duty.LocalDutyPlanning(db)
    db.close()


def state(s):
    return s.snapshot('admin')['state']
def change(s,action,**kw):
    return s.change('admin',s.snapshot('admin')['revision'],action,**kw)
def setup(s):
    change(s,'timezone',timezone='Asia/Taipei')
    change(s,'team-add',label='Team A'); team=next(iter(state(s)['teams']))
    change(s,'person-add',label='Person A',team=team)
    change(s,'person-add',label='Person B',team=team)
    a,b=state(s)['people']
    change(s,'assign',team=team,day='2026-12-18',person=a)
    change(s,'assign',team=team,day='2026-12-22',person=b)
    return team,a,b


def exchange(s):
    team,a,b=setup(s)
    change(s,'exchange-create',team=team,day_a='2026-12-18',day_b='2026-12-22')
    return team,a,b,next(iter(state(s)['exchanges']))


def test_empty_and_read_only(local):
    db,s=local; before=db.conn.total_changes
    data=s.snapshot('admin'); assert data['revision']==0 and not data['history']
    assert duty.month_rows(data['state'],'2026-12')==[]
    assert db.conn.total_changes==before and not duty.contains_local_data(db.conn)


def test_month_coverage_holiday_and_leap_year(local):
    _,s=local; team,a,b=setup(s)
    change(s,'holiday-set',day='2026-12-25',label='Holiday')
    rows=duty.month_rows(state(s),'2026-12')
    assert len(rows)==31 and sum(r['status']=='Assigned draft' for r in rows)==2
    assert rows[24]['holiday']=='Holiday' and rows[24]['status']=='Unassigned'
    assert len(duty.month_rows(state(s),'2028-02'))==29
    assert len(duty.month_rows(state(s),'2027-02'))==28


@pytest.mark.parametrize('zone',['','Unknown/Zone','../UTC','/etc/passwd','EST5EDT','a'*81])
def test_invalid_zone(local,zone):
    _,s=local
    with pytest.raises(ValueError):
        change(s,'timezone',timezone=zone)
    assert s.snapshot('admin')['revision']==0


@pytest.mark.parametrize('day',['2026-02-30','2026-2-01','2026-13-01','1999-01-01','2101-01-01','2026-12-18T12:00:00'])
def test_invalid_day(local,day):
    _,s=local; team,a,b=setup(s)
    with pytest.raises(ValueError):
        change(s,'assign',team=team,day=day,person=a)


def test_timezone_frozen_and_cross_team_rejected(local):
    _,s=local; team,a,b=setup(s)
    with pytest.raises(ValueError):
        change(s,'timezone',timezone='UTC')
    change(s,'team-add',label='Team B'); other=next(k for k in state(s)['teams'] if k!=team)
    with pytest.raises(ValueError):
        change(s,'assign',team=other,day='2026-12-18',person=a)
    with pytest.raises(ValueError):
        change(s,'person-add',team=other,label='person a')


def test_lifecycle_and_identity_history(local):
    _,s=local; team,a,b=setup(s); old=s.snapshot('admin')['revision']
    with pytest.raises(ValueError):
        change(s,'person-state',person=a,active='no')
    with pytest.raises(ValueError):
        change(s,'team-state',team=team,active='no')
    change(s,'unassign',team=team,day='2026-12-18')
    change(s,'person-state',person=a,active='no')
    with pytest.raises(ValueError):
        change(s,'assign',team=team,day='2026-12-18',person=a)
    with pytest.raises(ValueError):
        change(s,'restore',from_revision=old)
    change(s,'person-state',person=a,active='yes')
    change(s,'restore',from_revision=old)
    assert state(s)['slots'][team+'/2026-12-18']==a
    assert s.snapshot('admin')['history'][0]['restored_from']==old


def test_exchange_full_administrative_lifecycle(local):
    db,s=local; team,a,b,xid=exchange(s); old=s.snapshot('admin')['revision']-1
    for action,kw in [('exchange-resolve',{'exchange':xid,'decision':'Approved'}),('assign',{'team':team,'day':'2026-12-18','person':b}),('exchange-create',{'team':team,'day_a':'2026-12-18','day_b':'2026-12-22'}),('restore',{'from_revision':old})]:
        with pytest.raises(ValueError):
            change(s,action,**kw)
    change(s,'exchange-confirm',exchange=xid,side='a')
    with pytest.raises(ValueError):
        change(s,'exchange-confirm',exchange=xid,side='a')
    with pytest.raises(ValueError):
        change(s,'exchange-resolve',exchange=xid,decision='Approved')
    change(s,'exchange-confirm',exchange=xid,side='b')
    change(s,'exchange-resolve',exchange=xid,decision='Approved')
    st=state(s); assert st['slots'][team+'/2026-12-18']==b and st['slots'][team+'/2026-12-22']==a
    x=st['exchanges'][xid]; assert x['state']=='Approved' and x['confirm_a']['actor']==x['confirm_b']['actor']=='admin'
    with pytest.raises(ValueError):
        change(s,'exchange-resolve',exchange=xid,decision='Cancelled')
    change(s,'restore',from_revision=old)
    assert state(s)['exchanges'][xid]==x and state(s)['slots'][team+'/2026-12-18']==a
    assert len([r for r in db.recent_audit() if r['action']=='duty_local_exchange-resolve'])==1


@pytest.mark.parametrize('decision',['Rejected','Cancelled'])
def test_exchange_terminal_no_swap(local,decision):
    _,s=local; team,a,b,xid=exchange(s)
    change(s,'exchange-resolve',exchange=xid,decision=decision)
    assert state(s)['slots'][team+'/2026-12-18']==a and state(s)['exchanges'][xid]['state']==decision
    with pytest.raises(ValueError):
        change(s,'exchange-confirm',exchange=xid,side='b')
    change(s,'unassign',team=team,day='2026-12-18')


def test_stale_revision_and_audit_atomicity(local,monkeypatch):
    db,s=local; rev=change(s,'team-add',label='First')
    with pytest.raises(ValueError):
        s.change('admin',0,'team-add',label='stale')
    def fail(*args):
        raise RuntimeError('fixture audit failure')
    monkeypatch.setattr(db,'audit',fail)
    with pytest.raises(RuntimeError):
        s.change('admin',rev,'team-add',label='Not saved')
    assert s.snapshot('admin')['revision']==rev and len(state(s)['teams'])==1


def test_concurrent_same_revision(local):
    db,s=local
    def run(label):
        try:
            return s.change('admin',0,'team-add',label=label)
        except ValueError:
            return None
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
        results=list(ex.map(run,['One','Two']))
    assert sorted(results,key=lambda x:x is None)==[1,None]
    assert len(state(s)['teams'])==1


@pytest.mark.parametrize('role',['viewer','operator','approver'])
def test_non_admin(local,role):
    db,s=local;Users(db.conn).create('other','fixture',role=role)
    with pytest.raises(PermissionError):
        s.snapshot('other')
    with pytest.raises(PermissionError):
        s.change('other',0,'team-add',label='No')


def test_capacity_and_no_purge(local,monkeypatch):
    _,s=local;monkeypatch.setattr(duty,'MAX_REVISIONS',2)
    change(s,'team-add',label='One');change(s,'team-add',label='Two')
    with pytest.raises(ValueError):
        change(s,'team-add',label='Three')
    assert len(s.snapshot('admin')['history'])==2


def test_storage_backup_and_reopen(local,tmp_path):
    db,s=local; team,a,b,xid=exchange(s); change(s,'exchange-confirm',exchange=xid,side='a')
    original=s.snapshot('admin')
    # Native SQLite backup API on an isolated disposable fixture.
    raw=db.conn._c; out=sqlite3.connect(tmp_path/'backup.sqlite'); raw.backup(out)
    assert out.execute('PRAGMA integrity_check').fetchone()[0]=='ok' and not out.execute('PRAGMA foreign_key_check').fetchall();out.close()
    restored=Database(tmp_path/'backup.sqlite')
    try:
        assert duty.LocalDutyPlanning(restored).snapshot('admin')==original
    finally:
        restored.close()


def test_pg_switch_carries_plan_and_partial_schema(local,tmp_path,monkeypatch):
    db,s=local; path=tmp_path/'test.sqlite'
    assert not duty.file_contains_local_data(path)
    change(s,'team-add',label='Team')
    assert duty.file_contains_local_data(path)
    # Duty planning migrates now: the switch opens PostgreSQL.
    monkeypatch.setattr('netconfig.postgres_core.PostgresDatabase',lambda *a,**k:'pg')
    assert build_core_database({'core_db_backend':'postgres','pg_host':'db.invalid','pg_dbname':'nc'},path)=='pg'
    db.conn.execute('DROP TABLE duty_local_revisions')
    with pytest.raises(RuntimeError,match='schema'):
        duty.file_contains_local_data(path)
    # A damaged journal still refuses before any PostgreSQL contact.
    monkeypatch.setattr('netconfig.postgres_core.PostgresDatabase',lambda *a,**k:pytest.fail('no PostgreSQL'))
    with pytest.raises(RuntimeError,match='schema'):
        build_core_database({'core_db_backend':'postgres','pg_host':'db.invalid','pg_dbname':'nc'},path)
    with pytest.raises(RuntimeError,match='schema'):
        migrate_sqlite_to_postgres(path,SimpleNamespace())


def test_web_access_csv_and_policy_unchanged(console):
    m=console.m; token=console.session('admin')
    assert console.request('GET','/duty-planning')[0]==303
    viewer=console.session('viewer','tester')
    assert console.request('GET','/duty-planning?format=csv',token=viewer)[0]==403
    form={'action':'team-add','csrf':'ux-csrf','revision':'0','month':'2026-12','label':'=fixture<script>'}
    assert console.request('POST','/duty-planning',form,token=viewer)[0]==403
    assert console.request('POST','/duty-planning',dict(form,csrf='bad'),token=token)[0]==403
    assert console.request('POST','/duty-planning',dict(form,actor='other'),token=token)[0]==400
    assert console.request('POST','/duty-planning',dict(form,label=['A','B']),token=token)[0]==400
    policy_before=dict(m.settings)
    assert console.request('POST','/duty-planning',form,token=token)[0]==303
    before=m.db.conn.total_changes
    st,h,body=console.request('GET','/duty-planning?month=2026-12',token=token)
    assert st==200 and h['Cache-Control']=='no-store' and '=fixture&lt;script&gt;' in body and 'not proof of personal consent' in body
    st,h,body=console.request('GET','/duty-planning?month=2026-12&format=csv',token=token)
    assert st==200 and h['Content-Disposition'].startswith('attachment') and h['Cache-Control']=='no-store'
    rows=list(csv.reader(io.StringIO(body.lstrip('\ufeff')))); assert len(rows)==32 and rows[1][3].startswith("'=fixture") and rows[1][5]=='Unassigned'
    assert m.db.conn.total_changes==before and m.settings==policy_before
    assert console.request('POST','/duty-planning',form,token=token)[0]==400
    m.users.set_role('tester','viewer')
    assert console.request('GET','/duty-planning',token=token)[0] in (303,403)


def test_web_workspace_off_and_pending_backend(console):
    token=console.session('admin'); m=console.m
    m.settings['workspace_alerts']='off'
    assert console.request('GET','/duty-planning',token=token)[0]==403
    # A pending backend switch no longer hides the plan: it migrates with the data.
    m.settings['workspace_alerts']='on';m.settings['core_db_backend']='postgres'
    try:
        assert console.request('GET','/duty-planning',token=token)[0]==200
    finally:
        m.settings['core_db_backend']='sqlite'


def test_web_historical_read_only(console):
    s=duty.LocalDutyPlanning(console.m.db)
    s.change('tester',0,'team-add',label='First')
    s.change('tester',1,'team-add',label='Second')
    status,headers,body=console.request('GET','/duty-planning?revision=1&month=2026-12',token=console.session('admin'))
    assert status==200 and 'Historical view — read-only.' in body and 'name="action" value="team-add"' not in body


def test_separate_connections_revision_conflict(local):
    db,s=local; other=Database(db.path)
    try:
        svc=duty.LocalDutyPlanning(other)
        def run(item):
            service,label=item
            try:
                return service.change('admin',0,'team-add',label=label)
            except ValueError:
                return None
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(run,[(s,'One'),(svc,'Two')]))
        assert sorted(results,key=lambda x:x is None)==[1,None]
        assert len(state(s)['teams'])==1
    finally:
        other.close()


def test_disabled_actor(local):
    db,s=local
    db.conn.execute('UPDATE users SET disabled=1 WHERE username=?',('admin',));db.conn.commit()
    with pytest.raises(PermissionError):
        s.snapshot('admin')
    with pytest.raises(PermissionError):
        s.change('admin',0,'team-add',label='Refused')


def test_web_backend_switch_reaches_preflight_unless_damaged(console,monkeypatch):
    s=duty.LocalDutyPlanning(console.m.db);s.change('tester',0,'team-add',label='Fixture'); seen=[]
    monkeypatch.setattr('netconfig.postgres_core.preflight_core_postgres',lambda *a,**k:seen.append(1) or {'ok':False,'stage':'connection','error':'fixture'})
    form={'csrf':'ux-csrf','section':'db','db_scope':'core','core_db_backend':'postgres','core_db_application_name':'fixture','pg_host':'db.example.test','pg_port':'5432','pg_dbname':'fixture','pg_user':'fixture','pg_sslmode':'require','cluster_node_id':'','cluster_failure_domain':'','cluster_stale_seconds':'90','distributed_task_lease_seconds':'60'}
    token=console.session('admin')
    status,_,body=console.request('POST','/settings-save',form,token=token)
    # The plan migrates: the switch proceeds to the PostgreSQL preflight.
    assert seen and 'Local duty planning cannot be moved' not in body
    assert console.m.settings['core_db_backend']=='sqlite'
    seen.clear(); console.m.db.conn.execute("UPDATE storage_meta SET value='9' WHERE key='duty_local_schema'"); console.m.db.conn.commit()
    status,_,body=console.request('POST','/settings-save',form,token=token)
    assert status==400 and 'could not be verified' in body and not seen


def test_web_exchange_and_policy_storage_separation(console,monkeypatch):
    m=console.m;tok=console.session('admin');s=duty.LocalDutyPlanning(m.db)
    before=[tuple(r) for r in m.db.conn.execute('SELECT * FROM notification_policy_revisions').fetchall()]
    delivery_before=m.db.list_notifications();settings_before=dict(m.settings)
    def mutate(action,**f):
        revision=s.snapshot('tester')['revision']
        body={'csrf':'ux-csrf','action':action,'revision':str(revision),'month':'2026-12',**f}
        return console.request('POST','/duty-planning',body,token=tok)
    assert mutate('team-add',label='Team')[0]==303
    tid=next(iter(s.snapshot('tester')['state']['teams']))
    assert mutate('person-add',label='A',team=tid)[0]==303
    assert mutate('person-add',label='B',team=tid)[0]==303
    a,b=s.snapshot('tester')['state']['people']
    assert mutate('assign',team=tid,day='2026-12-18',person=a)[0]==303
    assert mutate('assign',team=tid,day='2026-12-22',person=b)[0]==303
    assert mutate('exchange-create',team=tid,day_a='2026-12-18',day_b='2026-12-22')[0]==303
    xid=next(iter(s.snapshot('tester')['state']['exchanges']))
    assert mutate('exchange-confirm',exchange=xid,side='a')[0]==303
    assert mutate('exchange-resolve',exchange=xid,decision='Approved')[0]==400
    assert mutate('exchange-confirm',exchange=xid,side='b')[0]==303
    assert mutate('exchange-resolve',exchange=xid,decision='Approved')[0]==303
    st,h,body=console.request('GET','/duty-planning?month=2026-12&format=exchanges',token=tok)
    assert st==200 and 'Approved' in body and 'tester' in body
    assert before==[tuple(r) for r in m.db.conn.execute('SELECT * FROM notification_policy_revisions').fetchall()]
    assert delivery_before==m.db.list_notifications() and settings_before==m.settings


def test_reject_corrupt_saved_snapshot(local):
    db,s=local;change(s,'team-add',label='Fixture')
    db.conn.execute('UPDATE duty_local_revisions SET payload=? WHERE revision=1',('{}',));db.conn.commit()
    with pytest.raises(ValueError,match='Saved planning data'):
        s.snapshot('admin')
    with pytest.raises(ValueError,match='Saved planning data'):
        s.change('admin',1,'team-add',label='Refused')
