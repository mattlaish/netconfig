"""Opt-in native SITE-04 acceptance in a disposable PostgreSQL schema."""
import os
import time
import concurrent.futures
import threading
import pytest

from test_postgres_core_live import isolated_schema, _db_in_schema  # noqa: F401

pytestmark = pytest.mark.skipif(
    os.environ.get('NETCONFIG_SITE_SNMP_LIVE_POSTGRES') != '1',
    reason='explicit isolated SITE-04 PostgreSQL qualification required')


def test_site_snmp_primary_fence_atomic_replay(isolated_schema,tmp_path,monkeypatch):
    from netconfig.manager import Manager
    from netconfig import optional_features, site_snmp_controller as site
    from netconfig.site_collectors import Sites
    params,schema=isolated_schema
    monkeypatch.setattr('netconfig.postgres_core.build_core_database',lambda *a,**kw: _db_in_schema(params,schema))
    monkeypatch.setenv('NETCONFIG_NODE_ID','site04-primary')
    monkeypatch.setenv('NETCONFIG_SITE04_DB_FENCE','1')
    m=Manager(str(tmp_path/'primary'))
    other=None
    try:
        m.settings.update(optional_site_collectors=True,optional_site_snmp=True,snmp_poll_interval=60)
        optional_features.publish(m,m.settings)
        m.vault.create('test-only-password',iters=1000)
        m.unlock_vault('test-only-password')
        m.vault.set_secret('test-snmp',community='test-only-community')
        m.inv.upsert(name='sw',host='192.0.2.1',platform='generic',port=22,device_type='network',enabled=True,
                     snmp_version='v2c',snmp_ref='test-snmp',secret_ref='',enable_ref='',tags=[],notes='')
        service=Sites(m); cfg=service.configure('branch','Branch',['sw'],'test'); args=('branch',cfg['token'],'b'*32)
        j=next(j for j in service.assignment(*args)['jobs'] if j['target']=='system')
        monkeypatch.setenv('NETCONFIG_NODE_ID','site04-secondary')
        other=Manager(str(tmp_path/'secondary'))
        secondary=Sites(other)
        from netconfig.site_contract import fence_ready
        assert fence_ready(m.db.conn) and fence_ready(other.db.conn)
        # Raw old-version session cannot change inventory, source evidence,
        # ownership or sequencing, even if the old advisory fence is acquired.
        for sql in ("UPDATE devices SET enabled=0 WHERE name='sw'",
                    "UPDATE site_collectors SET last_seq=77 WHERE site='branch'",
                    "DELETE FROM topology_device_identity WHERE device='sw'",
                    "TRUNCATE TABLE site_roster_checkpoints"):
            with pytest.raises(Exception,match='incompatible writer'):
                with other.db.conn.transaction():
                    other.db.conn.execute('SELECT pg_advisory_xact_lock(?)',(site.WRITE_FENCE,))
                    other.db.conn.execute(sql)
        assert m.inv.get('sw')['enabled'] and service.all()[0]['last_seq']==0
        with pytest.raises(site.SiteSNMPUnavailable):
            secondary.assignment(*args)
        now=time.time()-10
        def payload(seq,ts):
            rows=[dict(kind='snmp',target='system',status='observed',value=None,detail='',evidence=dict(reachable=True,sysname='sw',sysdescr='fixture',sysobjectid='.1.3.6.1.4.1.12356.101.1',uptime='100',uptime_ticks=10000,contact='',location=''))]
            return dict(generation=cfg['generation'],samples=[dict(seq=seq,key=j['key'],observed_at=ts,rows=site.chunks(rows)[0])])
        with pytest.raises(site.SiteSNMPUnavailable):
            secondary.ingest(*args,payload(1,now))
        assert service.all()[0]['last_seq']==0
        finish=site._finish
        def fail(*a,**kw):
            finish(*a,**kw)
            raise RuntimeError('injected')
        monkeypatch.setattr(site,'_finish',fail)
        with pytest.raises(RuntimeError,match='injected'):
            service.ingest(*args,payload(1,now))
        assert m.inv.get_facts('sw') is None
        assert other.db.conn.execute('SELECT COUNT(*) AS n FROM site_snmp_pending').fetchone()['n']==1
        monkeypatch.setattr(site,'_finish',finish)
        assert service.ingest(*args,payload(1,now))=={'ack':1}
        assert other.inv.get_facts('sw')['last_polled']==now
        assert service.ingest(*args,payload(2,now-500))=={'ack':2}
        assert other.inv.get_facts('sw')['last_polled']==now
        assert other.db.conn.execute('SELECT COUNT(*) AS n FROM site_snmp_history').fetchone()['n']==2
        entered=threading.Event()
        def competing():
            entered.set()
            with site.write_transaction(other.db.conn):
                return True
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            with site.write_transaction(m.db.conn):
                future=pool.submit(competing)
                assert entered.wait(5)
                time.sleep(.1)
                assert not future.done()
            assert future.result(timeout=5)
    finally:
        if other:
            other.close()
        m.close()


def test_site04_v3_route_admission_and_old_writer_guard(isolated_schema,tmp_path,monkeypatch):
    """Opt-in real PostgreSQL: V3 scope continuity and V2 writer rejection."""
    from netconfig.manager import Manager
    from netconfig import optional_features, site_roster, site_contract as contract
    from netconfig.site_collectors import Sites
    params,schema=isolated_schema
    monkeypatch.setattr('netconfig.postgres_core.build_core_database',lambda *a,**kw: _db_in_schema(params,schema))
    monkeypatch.setenv('NETCONFIG_NODE_ID','site04-v3-primary')
    monkeypatch.setenv('NETCONFIG_SITE04_DB_FENCE','1')
    m=Manager(str(tmp_path/'v3-primary'))
    try:
        m.settings.update(optional_site_collectors=True,optional_site_snmp=True,snmp_poll_interval=60)
        optional_features.publish(m,m.settings)
        m.vault.create('test-only-password',iters=1000)
        m.unlock_vault('test-only-password')
        scopes=[dict(context_name='ctx-blue',vrf_label='BLUE'),dict(context_name='ctx-red',vrf_label='RED')]
        secret=dict(snmp_user='fixture-user',snmp_auth_proto='sha256',snmp_auth_pass='fixture-auth-password')
        def set_scopes(items):
            m.vault.set_secret('test-snmp',**secret,snmp_route_contexts=items)
        set_scopes(scopes)
        m.inv.upsert(name='sw',host='192.0.2.1',platform='generic',port=22,device_type='network',enabled=True,
                     snmp_version='v3',snmp_ref='test-snmp',secret_ref='',enable_ref='',tags=[],notes='')
        service=Sites(m);cfg=service.configure('branch','Branch',['sw'],'test');args=('branch',cfg['token'],'c'*32)
        conn=m.db.conn
        def dispatch():
            service.assignment(*args,allow_routes=True,allow_route_neighbors=True,allow_route_metrics=True)
            return site_roster.as_of(conn,'branch',float(conn.execute('SELECT EXTRACT(EPOCH FROM clock_timestamp()) AS now').fetchone()['now']))
        assert contract.fence_ready(conn)
        first=dispatch();assert first['reason']=='route_admission'
        assert {e['context_name'] for e in first['route_admission']['sw']}=={'ctx-blue','ctx-red'}
        assert dispatch()['revision']==first['revision']
        set_scopes(scopes[:1]);second=dispatch()
        assert second['revision']>first['revision'] and {e['context_name'] for e in second['route_admission']['sw']}=={'ctx-blue'}
        set_scopes(scopes);third=dispatch()
        assert all(e['since']>first['recorded_at'] for e in third['route_admission']['sw'] if e['context_name']=='ctx-red')
        assert 'fixture-auth-password' not in str(third)
        with pytest.raises(Exception,match='incompatible writer'):
            with conn.transaction():
                conn.execute('SELECT set_config(?, ?, true)',(contract.SETTING,contract.PREVIOUS_CONTRACT))
                conn.execute("UPDATE site_roster_checkpoints SET reason='legacy' WHERE site='branch'")
        assert dispatch()['revision']==third['revision']
    finally:
        m.close()
