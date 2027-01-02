"""Source/local-only recovery durability and historical identity traversal."""
import json
import os
from pathlib import Path
import pytest
from netconfig import lifecycle as lc, restore_fence as fence
from netconfig import site04_permanent_ledger as ledger
from test_site04_restore_fence import snapshot, restore, CONF
from test_site04_confirmed_route_progress import setup, configure, emit, adj_report, assignment, _device
from test_site_collectors import console


def make_snapshot(tmp_path, *, config=False):
    home=tmp_path/'home'; home.mkdir(); (home/'nested').mkdir()
    (home/'nested'/'state').write_bytes(b'prior')
    snap=tmp_path/'snap'; cfg=tmp_path/'config'
    if config:
        cfg.write_text(f'NETCONFIG_HOME={home}\n')
    assert lc.create_local_snapshot(str(home),str(snap),config_path=str(cfg),min_free_bytes=0)['verified']
    (home/'nested'/'state').write_bytes(b'new')
    return home,snap,cfg


@pytest.mark.parametrize('kind',['extra','duplicate','symlink_directory','symlink_file'])
def test_snapshot_refuses_unsafe_members_before_epoch(tmp_path,kind):
    home,snap,_=make_snapshot(tmp_path)
    state=snap/'state'
    if kind=='extra':
        (state/'unexpected').write_text('extra')
    elif kind=='duplicate':
        p=snap/'manifest.json'; m=json.loads(p.read_text());m['files'].append(m['files'][0]);p.write_text(json.dumps(m))
    elif kind=='symlink_directory':
        d=state/'nested';d.rename(tmp_path/'outside');d.symlink_to(tmp_path/'outside',target_is_directory=True)
    else:
        f=state/'nested'/'state';f.unlink();(tmp_path/'outside').write_bytes(b'prior');f.symlink_to(tmp_path/'outside')
    assert not lc.verify_local_snapshot(str(snap))['verified']
    with pytest.raises(lc.LifecycleError,match='verification failed'):
        restore(home,snap)
    assert (home/'nested'/'state').read_bytes()==b'new'
    assert not fence.marker_path(home).exists()


@pytest.mark.parametrize('location',['live','snapshot'])
def test_disabled_ha_with_retained_witness_refused(tmp_path,location):
    home=tmp_path/'home';home.mkdir();(home/'settings.json').write_text('{"optional_high_availability": false}')
    marker=home/'.ha-storage';snap=tmp_path/'snap'
    if location=='snapshot':
        marker.mkdir();(marker/'identity').write_text('a'*64)
    snapshot(home,snap)
    if location=='snapshot':
        (marker/'identity').unlink();marker.rmdir()
    else:
        marker.mkdir();(marker/'identity').write_text('a'*64)
    with pytest.raises(lc.LifecycleError,match='HA storage witness'):
        restore(home,snap)
    assert not fence.marker_path(home).exists()
    assert (marker/'identity' if location=='live' else snap/'state'/'.ha-storage'/'identity').read_text()=='a'*64


def test_pg_repoint_refuses_retained_shared_storage(tmp_path):
    home=tmp_path/'home';home.mkdir();p=home/'settings.json'
    p.write_text('{"core_db_backend":"postgres","pg_dbname":"prod","optional_high_availability":false}')
    (home/'.ha-storage').mkdir();original=p.read_bytes()
    with pytest.raises(lc.LifecycleError,match='HA storage witness'):
        lc.switch_postgres_database(str(home),'backup',confirm='SWITCH_POSTGRES_ROLLBACK',offline_confirm=CONF)
    assert p.read_bytes()==original and not fence.marker_path(home).exists()


@pytest.mark.parametrize('overlap',['source','home','external'])
def test_restore_config_cannot_overwrite_preserved_inputs(tmp_path,overlap):
    home,snap,cfg=make_snapshot(tmp_path,config=True)
    if overlap=='source':
        target=snap/'manifest.json'
    elif overlap=='home':
        target=home/'nested'/'state'
    else:
        target=tmp_path/'secret';target.write_text('secret')
        mpath=snap/'manifest.json';m=json.loads(mpath.read_text());m['external_fingerprints'].append(lc._file_record(target,copied=False));mpath.write_text(json.dumps(m))
    original=target.read_bytes()
    with pytest.raises(lc.LifecycleError,match='overlaps preserved'):
        lc.restore_local_snapshot(str(snap),home=str(home),config_path=str(target),confirm=lc.CONFIRM_RESTORE,offline_confirm=CONF)
    assert target.read_bytes()==original and not fence.marker_path(home).exists()


def test_ready_is_after_real_file_and_directory_flush(tmp_path,monkeypatch):
    home,snap,cfg=make_snapshot(tmp_path,config=True)
    original_file,original_dir,publish=lc._sync_regular,lc._sync_directory,fence._publish
    flushed=[]
    def file(path):
        original_file(path);flushed.append(('file',Path(path)))
    def directory(path):
        original_dir(path);flushed.append(('dir',Path(path)))
    def marker(path,value):
        if value.startswith('ready:'):
            assert ('file',home/'nested'/'state') in flushed
            assert ('dir',home/'nested') in flushed and ('dir',home) in flushed
            assert ('dir',home.parent) in flushed
            assert any(k=='file' and v.parent==cfg.parent and '.r60-restore.tmp' in v.name for k,v in flushed)
        publish(path,value)
    monkeypatch.setattr(lc,'_sync_regular',file);monkeypatch.setattr(lc,'_sync_directory',directory);monkeypatch.setattr(fence,'_publish',marker)
    assert restore(home,snap)['restored'];assert len(fence.current(home))==64
    assert (home/'nested'/'state').read_bytes()==b'prior'


@pytest.mark.parametrize('which',['file','directory'])
def test_restore_sync_failure_never_ready(tmp_path,monkeypatch,which):
    home,snap,_=make_snapshot(tmp_path)
    attr='_sync_regular' if which=='file' else '_sync_directory';original=getattr(lc,attr)
    def fail(path):
        if path== (home/'nested'/'state' if which=='file' else home/'nested'):
            raise OSError('fixture fsync failure')
        return original(path)
    monkeypatch.setattr(lc,attr,fail)
    with pytest.raises(lc.LifecycleError,match='fsync failure'):
        restore(home,snap)
    assert fence.marker_path(home).read_text().startswith('pending:')
    assert (home/'nested'/'state').read_bytes()==b'new'
    monkeypatch.setattr(lc,attr,original)
    assert restore(home,snap)['restored'] and len(fence.current(home))==64


def identity_fixture(setup,monkeypatch):
    monkeypatch.setenv(ledger.FLAG,'1');m,s,cfg,j=configure(setup,monkeypatch)
    def record(j,cfg,seq):
        emit(s,cfg,j['lldp'],adj_report('lldp',((1,1,'a'),(2,2,'b'))),seq)
        emit(s,cfg,j['lldp'],adj_report('lldp',((1,1,'a'),),up=120),seq+1)
    record(j,cfg,1);first=ledger.view(m,'branch')['records'][0];original=first['managed_identity']['managed_id']
    m.inv.rename('sw','renamed');j=assignment(s,cfg,allow_adjacency_lifecycle=True,allow_entity_lifecycle=True);record(j,cfg,3)
    m.inv.delete('renamed');_device(m,'sw','192.0.2.1',snmp_version='v3',snmp_ref='branch-snmp')
    cfg=s.configure('branch','Branch',['sw'],'tester');cfg['instance']='c'*32
    j=assignment(s,cfg,allow_adjacency_lifecycle=True,allow_entity_lifecycle=True);record(j,cfg,1)
    return m,original


def test_identity_pagination_across_rename_recreation_and_sparse_pages(setup,monkeypatch):
    m,identity=identity_fixture(setup,monkeypatch)
    monkeypatch.setattr(ledger,'MAX_DISPLAY',1)
    a=ledger.view(m,'branch',managed_id=identity)
    assert a['state']=='identity_not_found_in_page' and a['records']==[] and a['truncated'] and a['next_before']
    b=ledger.view(m,'branch',managed_id=identity,before=a['next_before'])
    assert [r['device'] for r in b['records']]==['renamed'] and b['truncated']
    c=ledger.view(m,'branch',managed_id=identity,before=b['next_before'])
    assert [r['device'] for r in c['records']]==['sw'] and not c['truncated']
    assert a['scanned_count']==b['scanned_count']==c['scanned_count']==1
    assert not ledger.view(m,'other',managed_id=identity)['records']
    with pytest.raises(ValueError):
        ledger.view(m,'branch','sw',managed_id=identity)
    with pytest.raises(ValueError):
        ledger.view(m,'branch',managed_id='bad')


def test_identity_cutoff_and_legacy_exclusion(setup,monkeypatch):
    m,identity=identity_fixture(setup,monkeypatch)
    data=ledger.view(m,'branch',managed_id=identity)['records'];assert len(data)==2
    cutoff=data[-1]['observed_at']; assert len(ledger.view(m,'branch',managed_id=identity,as_of=cutoff)['records'])==1
    old=data[-1];old.pop('managed_identity_state');old.pop('managed_identity');body=ledger._dump(old)
    with m.db.conn.transaction():
        m.db.conn.execute(f'UPDATE {ledger.TABLE} SET body=?,digest=? WHERE generation=? AND seq=?',(body,ledger._digest(body),old['generation'],old['seq']))
    assert [r['device'] for r in ledger.view(m,'branch',managed_id=identity)['records']]==['renamed']
    assert len(ledger.view(m,'branch')['records'])==3


def test_identity_web_admin_scope_and_sparse_cursor(console,monkeypatch):
    from netconfig.site_collectors import Sites
    m=console.m;m.settings.update(optional_site_collectors=True,optional_site_snmp=True,snmp_poll_interval=60)
    m.vault.create('fixture-only-password',iters=1000);m.unlock_vault('fixture-only-password')
    m.vault.set_secret('branch-snmp',community='fixture-community');_device(m,'sw','192.0.2.1',snmp_version='v2c',snmp_ref='branch-snmp')
    s=Sites(m);cfg=s.configure('branch','Branch',['sw'],'tester');cfg['instance']='b'*32
    m,identity=identity_fixture((m,s,cfg),monkeypatch)
    monkeypatch.setattr(ledger,'MAX_DISPLAY',1)
    path='/site-snmp-history?site=branch&view=permanent-ledger&managed_id='+identity
    status,headers,body=console.request('GET',path,token=console.session())
    assert status==200 and headers['Cache-Control']=='no-store' and 'identity_not_found_in_page' in body and 'Older receipts' in body
    assert console.request('GET',path,token=console.session('viewer'))[0]==403
    assert console.request('GET',path+'&device=sw',token=console.session())[0]==400
    from html import unescape
    import re
    older=unescape(re.search(r'href="([^"]+)">Older receipts',body)[1]);assert 'managed_id='+identity in older
    status,headers,body=console.request('GET',older,token=console.session());assert status==200 and 'renamed / lldp' in body

@pytest.mark.parametrize('marker',['ready','pending','invalid'])
def test_local_epoch_cannot_rejoin_ha_or_use_cached_scheduler(tmp_path,monkeypatch,marker):
    from netconfig.ha_runtime import HASupervisor,scheduler_allowed
    from test_optional_ha import nodes
    managers,rows=nodes(tmp_path,monkeypatch);a,b=map(HASupervisor,managers)
    a.tick();b.tick();assert a.tick()['ready'] and scheduler_allowed(managers[0])
    p=fence.marker_path(managers[0].paths.home)
    p.write_text(marker+':'+('a'*64)+'\n')
    assert not scheduler_allowed(managers[0])
    managers[0].ha.heartbeat=lambda:pytest.fail('local recovered parent cannot publish a peer heartbeat')
    assert not a.tick()['ready'] and not a.verified_storage
    assert 'custody/rejoin' in a.status['reason']

@pytest.mark.parametrize('kind',['single','feature','disk_witness','database_witness','pending'])
def test_local_epoch_site_authority_requires_non_ha_scope(setup,kind,monkeypatch):
    from netconfig import site_snmp_controller as ctrl
    m,s,cfg=setup;conn=m.db.conn
    home=Path(m.paths.home)
    with fence.offline_recovery(home,CONF):
        pass
    conn.execute('CREATE TABLE optional_ha_owner(id INTEGER PRIMARY KEY,primary_node TEXT NOT NULL)')
    conn.execute('INSERT INTO optional_ha_owner VALUES(1,?)',(m.cluster_owner_id,))
    conn.execute('CREATE TABLE optional_feature_controls(feature TEXT PRIMARY KEY,enabled INTEGER NOT NULL)')
    conn.execute('INSERT INTO optional_feature_controls VALUES(?,?)',('high_availability',int(kind=='feature')))
    if kind=='disk_witness':
        (home/'.ha-storage').mkdir()
    if kind=='database_witness':
        conn.execute('INSERT INTO site_snmp_authority_witness VALUES(1,?,?,?)',(m.cluster_owner_id,'a'*64,'proof'))
    if kind=='pending':
        fence.marker_path(home).write_text('pending:'+'a'*64+'\n')
    conn.commit();m.db.dialect='postgres'
    try:
        assert ctrl.is_authority(m)==(kind=='single')
        assert ctrl.authority_proof(m) is None
        with pytest.raises(ValueError,match='local recovery epoch'):
            ctrl.select_primary(m)
    finally:
        m.db.dialect='sqlite'
