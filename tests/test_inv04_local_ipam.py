"""INV-04 local administrative state only. Synthetic RFC documentation addresses.
No device calls, network probes, external services, or native PG operations.
"""
import concurrent.futures
import sqlite3
from pathlib import Path
from types import SimpleNamespace

import pytest

from netconfig import ipam_local as ipam
from netconfig.db import Database
from netconfig.users import Users
from netconfig.postgres_core import build_core_database, migrate_sqlite_to_postgres
from test_web_ux import console as _ux_console, _managed_login


@pytest.fixture
def console(_ux_console):
    """Local IPAM is an optional feature (default off); these tests exercise it on."""
    _ux_console.m.settings["optional_ipam"] = True
    return _ux_console


@pytest.fixture
def local(tmp_path):
    db=Database(tmp_path/'local.sqlite')
    Users(db.conn).create('admin','fixture',role='admin')
    svc=ipam.LocalIPAM(db)
    yield db,svc
    db.close()


def sub(svc, cidr='192.0.2.0/24'):
    sid=svc.add_subnet('admin',cidr,'fixture')
    return sid,svc.snapshot('admin',sid)['selected']['revision']


def record(svc, sid, rev, address='192.0.2.1', kind='reservation',days=1):
    return svc.add_record('admin',sid,rev,address,kind,'test purpose',days)


def row(svc,sid,rid):
    return next(r for r in svc.snapshot('admin',sid)['records'] if r['id']==rid)


@pytest.mark.parametrize('cidr',['192.0.2.1/24','192.0.2.0/255.255.255.0','192.0.2.0','::/0','0.0.0.0/0','::ffff:192.0.2.0/120','2001:db8::%eth0/64','2001:db8::/129','garbage'])
def test_bad_subnet(local,cidr):
    db,svc=local
    with pytest.raises(ValueError):
        sub(svc,cidr)
    assert svc.snapshot('admin')['subnets']==[]


@pytest.mark.parametrize('address',['192.0.3.1','192.0.2.0','192.0.2.255','2001:db8::1','192.0.2.01','192.0.2.1/24','garbage'])
def test_invalid_address(local,address):
    db,svc=local;sid,rev=sub(svc)
    with pytest.raises(ValueError):
        record(svc,sid,rev,address)
    assert svc.snapshot('admin',sid)['records']==[]


@pytest.mark.parametrize('days',[0,-1,366,'1.5','nan','inf',True,'1e2','', '9'*100])
def test_invalid_expiry(local,days):
    db,svc=local;sid,rev=sub(svc)
    with pytest.raises(ValueError):
        record(svc,sid,rev,days=days)


def test_ipv6_canonical_and_conflict(local):
    db,svc=local;sid,rev=sub(svc,'2001:0db8:0000::/64')
    rid=record(svc,sid,rev,'2001:0db8:0:0:0:0:0:1')
    assert row(svc,sid,rid)['address']=='2001:db8::1'
    with pytest.raises(ValueError,match='current local record'):
        record(svc,sid,rev,'2001:db8::1','reported_use')
    with pytest.raises(ValueError,match='overlaps'):
        sub(svc,'2001:db8::/80')
    with pytest.raises(ValueError):
        record(svc,sid,rev,'2001:db8::2%eth0')


def test_ipv4_host_prefixes(local):
    _,svc=local;sid,rev=sub(svc,'192.0.2.0/31')
    record(svc,sid,rev,'192.0.2.0');record(svc,sid,rev,'192.0.2.1')
    sid,rev=sub(svc,'192.0.2.5/32');record(svc,sid,rev,'192.0.2.5')


def test_expired_is_not_available_and_recovery_lineage(local,monkeypatch):
    db,svc=local;sid,rev=sub(svc);clock=[100000.0]
    monkeypatch.setattr(ipam.time,'time',lambda:clock[0])
    rid=record(svc,sid,rev);first=row(svc,sid,rid)
    assert ipam.record_state(first,clock[0])=='Reserved'
    clock[0]+=86400
    assert ipam.record_state(first,clock[0])=='Reservation expired'
    before=db.conn.total_changes
    with pytest.raises(ValueError):
        record(svc,sid,rev)
    assert db.conn.total_changes==before
    svc.cancel_record('admin',rid,first['revision'])
    cancelled=row(svc,sid,rid);assert cancelled['cancelled_by']=='admin'
    with pytest.raises(ValueError):
        svc.restore_record('admin',rid,first['revision'],1)
    svc.restore_record('admin',rid,cancelled['revision'],2)
    restored=next(r for r in svc.snapshot('admin',sid)['records'] if r['restored_from']==rid)
    assert restored['id']!=rid and restored['expires']==clock[0]+172800
    assert row(svc,sid,rid)==cancelled
    with pytest.raises(ValueError):
        svc.restore_record('admin',rid,cancelled['revision'],2)
    svc.cancel_record('admin',restored['id'],restored['revision'])
    with pytest.raises(ValueError,match='already been restored'):
        svc.restore_record('admin',rid,cancelled['revision'],2)
    assert [r['action'] for r in db.recent_audit() if r['action'].startswith('ipam_local_')].count('ipam_local_record_restore')==1


def test_reported_use_is_not_observation(local):
    _,svc=local;sid,rev=sub(svc);rid=record(svc,sid,rev,kind='reported_use')
    r=row(svc,sid,rid)
    assert ipam.record_state(r,r['created'])=='Recorded use (administrative)'
    assert ipam.record_state(r,r['expires'])=='Use record expired'
    assert 'observed' not in r


def test_archive_requires_explicit_cancellation_and_stale_refusal(local):
    _,svc=local;sid,rev=sub(svc);rid=record(svc,sid,rev)
    with pytest.raises(ValueError):
        svc.subnet_lifecycle('admin',sid,rev,True)
    svc.cancel_record('admin',rid,row(svc,sid,rid)['revision'])
    svc.subnet_lifecycle('admin',sid,rev,True)
    new=svc.snapshot('admin',sid)['selected'];assert new['archived'] is not None
    with pytest.raises(ValueError):
        sub(svc,'192.0.2.0/25')
    with pytest.raises(ValueError):
        record(svc,sid,new['revision'],'192.0.2.5')
    with pytest.raises(ValueError):
        svc.subnet_lifecycle('admin',sid,rev,False)
    svc.subnet_lifecycle('admin',sid,new['revision'],False)
    assert svc.snapshot('admin',sid)['selected']['archived'] is None


@pytest.mark.parametrize('role',['viewer','operator','approver','disabled','missing'])
def test_service_auth(local,role):
    db,svc=local
    if role!='missing':
        Users(db.conn).create('other','fixture',role='admin' if role=='disabled' else role)
        if role=='disabled':
            Users(db.conn).set_disabled('other',True)
    for action in (lambda:svc.snapshot('other'),lambda:svc.add_subnet('other','192.0.2.0/24','fixture')):
        with pytest.raises(PermissionError):
            action()
    assert not svc.snapshot('admin')['subnets']


def test_audit_failure_rolls_back(local,monkeypatch):
    db,svc=local;sid,rev=sub(svc)
    def fail(*args):
        raise RuntimeError('synthetic audit failure')
    with monkeypatch.context() as mp:
        mp.setattr(db,'audit',fail)
        with pytest.raises(RuntimeError):
            record(svc,sid,rev)
    assert svc.snapshot('admin',sid)['records']==[]
    rid=record(svc,sid,rev)
    original=row(svc,sid,rid)
    with monkeypatch.context() as mp:
        mp.setattr(db,'audit',fail)
        with pytest.raises(RuntimeError):
            svc.cancel_record('admin',rid,original['revision'])
    assert row(svc,sid,rid)==original


def test_two_connections_one_reservation(local):
    db,svc=local;sid,rev=sub(svc)
    second=Database(db.path)
    try:
        def attempt(service):
            try:
                return record(service,sid,rev)
            except ValueError:
                return 'conflict'
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(attempt,[svc,ipam.LocalIPAM(second)]))
        assert results.count('conflict')==1
        assert len(svc.snapshot('admin',sid)['records'])==1
    finally:
        second.close()


def test_capacity_no_auto_purge_and_paging(local,monkeypatch):
    _,svc=local;sid,rev=sub(svc)
    monkeypatch.setattr(ipam,'MAX_SUBNETS',1)
    with pytest.raises(ValueError):
        sub(svc,'198.51.100.0/24')
    monkeypatch.setattr(ipam,'MAX_RECORDS',2);monkeypatch.setattr(ipam,'PAGE_SIZE',1)
    rid=record(svc,sid,rev);svc.cancel_record('admin',rid,row(svc,sid,rid)['revision'])
    record(svc,sid,rev,'192.0.2.2')
    assert svc.snapshot('admin',sid)['has_more']
    assert len(svc.snapshot('admin',sid,2)['records'])==1
    with pytest.raises(ValueError,match='capacity'):
        record(svc,sid,rev,'192.0.2.3')


def test_backup_restore_disposable_database(local,tmp_path):
    db,svc=local;sid,rev=sub(svc);rid=record(svc,sid,rev)
    svc.cancel_record('admin',rid,row(svc,sid,rid)['revision'])
    svc.restore_record('admin',rid,row(svc,sid,rid)['revision'],3)
    before=svc.snapshot('admin',sid)
    target=tmp_path/'restored.sqlite'
    src=sqlite3.connect(db.path);dst=sqlite3.connect(target)
    try:
        src.backup(dst);assert dst.execute('PRAGMA integrity_check').fetchone()[0]=='ok';assert dst.execute('PRAGMA foreign_key_check').fetchall()==[]
    finally:
        dst.close();src.close()
    restored=Database(target)
    try:
        actual=ipam.LocalIPAM(restored).snapshot('admin',sid)
        assert {k:v for k,v in actual.items() if k!='now'}=={k:v for k,v in before.items() if k!='now'}
        assert restored.recent_audit()==db.recent_audit()
    finally:
        restored.close()


def test_bootstrap_idempotence_and_missing_constraint_refused(local):
    db,svc=local;sid,rev=sub(svc);rid=record(svc,sid,rev)
    ipam.initialize(db)
    assert row(svc,sid,rid)['id']==rid
    db.conn.execute('DROP INDEX ipam_local_one_current');db.conn.commit()
    with pytest.raises(RuntimeError,match='schema contract'):
        ipam.initialize(db)


def test_postgres_carries_registry_but_refuses_damage(local,monkeypatch,tmp_path):
    db,svc=local
    assert not ipam.file_contains_local_data(db.path)
    assert not ipam.file_contains_local_data(tmp_path/'absent')
    assert not (tmp_path/'absent').exists()
    sub(svc)
    assert ipam.file_contains_local_data(db.path)
    def refuse(*a,**k):
        pytest.fail('No PostgreSQL connection allowed')
    import netconfig.postgres_core as pg
    monkeypatch.setattr(pg,'PostgresDatabase',refuse)
    # The registry migrates now; only a damaged registry refuses the switch.
    monkeypatch.setattr(pg,'PostgresDatabase',lambda *a,**k:'pg')
    assert build_core_database({'core_db_backend':'postgres','pg_host':'db.invalid','pg_dbname':'nc'},db.path)=='pg'
    db.conn.execute('DROP INDEX ipam_local_records_page');db.conn.commit()
    monkeypatch.setattr(pg,'PostgresDatabase',refuse)
    with pytest.raises(RuntimeError,match='Local IPAM'):
        build_core_database({'core_db_backend':'postgres','pg_host':'db.invalid','pg_dbname':'nc'},db.path)
    with pytest.raises(RuntimeError,match='Local IPAM'):
        migrate_sqlite_to_postgres(db.path,object())
    with pytest.raises(ValueError):
        ipam.LocalIPAM(SimpleNamespace(dialect='mysql',conn=None))


def test_web_admin_only_csrf_and_saved_records(console,monkeypatch):
    m=console.m
    monkeypatch.setattr(m,'_connect',lambda *a,**k:pytest.fail('Device connection not allowed'))
    assert console.request('GET','/ipam')[0]==303
    token=console.session('viewer','tester')
    assert console.request('GET','/ipam',token=token)[0]==403
    form={'action':'subnet-create','csrf':'ux-csrf','cidr':'192.0.2.0/24','label':'<fixture>'}
    assert console.request('POST','/ipam',form,token=token)[0]==403
    token=console.session('admin')
    assert console.request('POST','/ipam',dict(form,csrf='invalid'),token=token)[0]==403
    assert console.request('POST','/ipam',dict(form,actor='other'),token=token)[0]==400
    assert console.request('POST','/ipam',dict(form,label=['one','two']),token=token)[0]==400
    status,headers,_=console.request('POST','/ipam',form,token=token)
    assert status==303
    path=headers['Location'];sid=path.split('=')[1]
    svc=ipam.LocalIPAM(m.db);rev=svc.snapshot('tester',sid)['selected']['revision']
    rec={'action':'record-create','csrf':'ux-csrf','subnet':sid,'revision':rev,'address':'192.0.2.5','kind':'reported_use','label':'<script>','days':'1'}
    assert console.request('POST','/ipam',rec,token=token)[0]==303
    before=m.db.conn.total_changes
    status,headers,body=console.request('GET',path,token=token)
    assert status==200 and headers['Cache-Control']=='no-store'
    assert '&lt;fixture&gt;' in body and '&lt;script&gt;' in body and 'Actual network use' in body
    assert 'Recorded use (administrative)' in body and 'Actual use is from polled ARP tables' in body
    assert m.db.conn.total_changes==before
    assert console.request('POST','/ipam',rec,token=token)[0]==400
    assert 'href="/ipam"' in body
    m.users.set_role('tester','viewer')
    assert console.request('GET',path,token=token)[0] in (303,403)
    assert console.request('POST','/ipam',rec,token=token)[0] in (303,403)


def test_registry_stays_available_on_pending_backend_switch(console):
    # The registry migrates with the core data, so a pending switch no longer hides it.
    token=console.session('admin')
    console.m.settings['core_db_backend']='postgres'
    try:
        assert console.request('GET','/ipam',token=token)[0]!=403
    finally:
        console.m.settings['core_db_backend']='sqlite'


def test_exact_lookup_unknown_and_no_scope_expansion(local):
    db,svc=local;sid,rev=sub(svc);rid=record(svc,sid,rev)
    before=db.conn.total_changes
    data=svc.snapshot('admin',sid,address='192.0.2.1')
    assert data['current']['id']==rid and len(data['records'])==1
    data=svc.snapshot('admin',sid,address='192.0.2.2')
    assert data['current'] is None and data['records']==[]
    with pytest.raises(ValueError):
        svc.snapshot('admin',sid,address='198.51.100.1')
    with pytest.raises(ValueError):
        svc.snapshot('admin',address='192.0.2.1')
    assert db.conn.total_changes==before


def test_web_backend_switch_with_registry_reaches_preflight_unless_damaged(console,monkeypatch):
    svc=ipam.LocalIPAM(console.m.db);svc.add_subnet('tester','192.0.2.0/24','fixture')
    token=console.session('admin'); seen=[]
    monkeypatch.setattr('netconfig.postgres_core.preflight_core_postgres',lambda *a,**k:seen.append(1) or {'ok':False,'stage':'connection','error':'fixture'})
    form={'csrf':'ux-csrf','section':'db','db_scope':'core','core_db_backend':'postgres','core_db_application_name':'fixture','pg_host':'db.example.test','pg_port':'5432','pg_dbname':'fixture','pg_user':'fixture','pg_sslmode':'require','cluster_node_id':'','cluster_failure_domain':'','cluster_stale_seconds':'90','distributed_task_lease_seconds':'60'}
    status,_,body=console.request('POST','/settings-save',form,token=token)
    # Saved registry data migrates: the switch proceeds to the PostgreSQL preflight.
    assert seen and 'Local IPAM data cannot be moved' not in body
    assert console.m.settings['core_db_backend']=='sqlite'
    seen.clear(); console.m.db.conn.execute('DROP INDEX ipam_local_records_page'); console.m.db.conn.commit()
    status,_,body=console.request('POST','/settings-save',form,token=token)
    assert status==400 and 'could not be verified' in body and not seen


def test_incomplete_registry_refuses_portability(local):
    db,svc=local
    db.conn.execute('DROP INDEX ipam_local_one_current');db.conn.commit()
    with pytest.raises(RuntimeError,match='contract'):
        ipam.file_contains_local_data(db.path)


def test_ipam_is_off_by_default_and_hidden(_ux_console):
    token = _ux_console.session()
    code, _, page = _ux_console.request('GET', '/ipam', token=token)
    assert code == 403 and 'Local IP address management is off' in page
    _, _, home = _ux_console.request('GET', '/', token=token)
    assert 'href="/ipam"' not in home
    _ux_console.m.settings["optional_ipam"] = True
    _, _, home = _ux_console.request('GET', '/', token=token)
    assert 'href="/ipam"' in home
    assert _ux_console.request('GET', '/ipam', token=token)[0] == 200
