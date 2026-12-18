"""Site daily archive custody and current-scope denominator; local fixtures only."""
import json
import sqlite3
import time
from types import SimpleNamespace

import pytest
from test_site_collectors import console, setup, sample
from test_parity04_availability_cadence import row
from test_seven_day_retention import rebuild_tool
from netconfig import site_availability as site_sla, site_availability_archive as archive
from netconfig import availability_reports as detail
from netconfig.history_rollup import retire_batch, expire_daily, day_start
from netconfig.manager import Manager

DAY = 86400


def _retire(m, now, limit=1000):
    with m.db.conn.transaction():
        return retire_batch(m.db.conn, 'sensor_channel_samples', now=now, limit=limit)


def _fresh(m):
    m.settings['optional_availability_reports'] = True
    site, cfg = setup(SimpleNamespace(m=m))
    job = site.assignment(cfg['site'], cfg['token'], cfg['instance'])['jobs'][0]
    times = []
    for seq, state in enumerate(('open', 'open', 'closed', 'closed'), 1):
        time.sleep(.02)
        t = time.time()
        s = sample(job, seq, t)
        s['rows'][0]['status'] = state
        site.ingest(cfg['site'], cfg['token'], cfg['instance'], {'generation':cfg['generation'], 'samples':[s]})
        times.append(t)
    item = m.channels.for_device('remote','service.port_state','tcp/25')
    return site, item['id'], times


def test_actual_projection_retirement_and_scope_rotation(console):
    m=console.m; site,ident,times=_fresh(m); a,b,c,d=times
    raw=site_sla.report(m,'branch',a,d,now=d)
    assert raw['seconds']['UP']==pytest.approx(b-a)
    assert raw['seconds']['DOWN']==pytest.approx(d-c)
    assert raw['downtime_count']==1 and raw['downtime'][0]['incomplete']
    now=d+8*DAY
    assert _retire(m,now,limit=1)==1
    frozen=archive.saved(m.db.conn,ident,day_start(a))
    assert frozen and frozen['reason']=='archived_evidence'
    assert site_sla.report(m,'branch',a,d,now=now)['seconds']==raw['seconds']
    assert _retire(m,now)==3
    assert archive.saved(m.db.conn,ident,day_start(a))==frozen
    r=site_sla.report(m,'branch',a,d,now=now)
    assert r['seconds']==raw['seconds'] and r['downtime']==raw['downtime']
    assert r['archived_days']>=1
    assert detail.report(m,ident,a,d,now=d)['seconds']['UP']==0
    site.configure('branch','Branch',['remote'],'admin')
    after=site_sla.report(m,'branch',a,d,now=now)
    assert after['seconds']['UNKNOWN']==pytest.approx(d-a) and after['downtime_count']==0


def test_unmaterialized_current_configuration_is_unknown(console):
    m=console.m;m.settings['optional_availability_reports']=True
    site,cfg=setup(console)
    site.assignment(cfg['site'],cfg['token'],cfg['instance'])
    end=time.time()
    r=site_sla.report(m,'branch',end-300,end,now=end)
    assert r['expected_sensors']==1 and r['unmaterialized_sensors']==1
    assert r['represented_devices']==0 and r['configured_devices']==1
    assert r['seconds']['UNKNOWN']==300 and r['coverage']==0 and r['availability'] is None
    assert r['sensors'][0]['id'] is None and r['downtime_count']==0
    code,_,page=console.request('GET','/site-availability?site=branch&days=30',token=console.session())
    assert code==200 and '(not materialized)' in page and 'Observed downtime intervals' in page
    assert console.request('GET','/site-availability?site=branch&days=31',token=console.session())[0]==400


def _site_row(t, name, previous='', state='DOWN', scope='c'*64):
    sample=row(t,name,previous,state,gap=120)
    obj=json.loads(sample['payload'])['availability_evidence'];obj['site_scope']=scope
    return {**sample,'payload':json.dumps({'site_availability_evidence':obj,'values':{}})}


def _insert(m,ident,r):
    m.db.conn.execute('INSERT INTO sensor_channel_samples(sample_id,sensor_key,schema_key,device,sensor_type,resource,observed_at,status,payload) VALUES(?,?,?,?,?,?,?,?,?)',
                      (r['sample_id'],ident,'schema','remote','service.port_state','tcp/25',r['observed_at'],'OK',r['payload']))


@pytest.mark.parametrize('duplicate',[False,True])
def test_cross_midnight_before_first_delete(console,duplicate):
    m=console.m;_,ident,_=_fresh(m); midnight=day_start(time.time())-8*DAY
    with m.db.conn.transaction():
        if duplicate:
            _insert(m,ident,{'sample_id':'legacy','observed_at':midnight-10,'payload':'{"values":{}}'})
        _insert(m,ident,_site_row(midnight-10,'a'))
        _insert(m,ident,_site_row(midnight+10,'b','a'))
        _insert(m,ident,_site_row(midnight+20,'c','b'))
    assert _retire(m,midnight+8*DAY,limit=1)==1
    first=archive.saved(m.db.conn,ident,midnight-DAY)
    nextday=archive.saved(m.db.conn,ident,midnight)
    assert first['spans']==([] if duplicate else [[midnight-10,midnight,'DOWN','c'*64]])
    assert nextday['spans']==[[midnight+(10 if duplicate else 0),midnight+20,'DOWN','c'*64]]
    _retire(m,midnight+8*DAY)
    assert archive.saved(m.db.conn,ident,midnight)==nextday


@pytest.mark.parametrize('trigger',["BEFORE INSERT ON history_daily WHEN NEW.kind='site_availability_time_v1'", 'BEFORE DELETE ON sensor_channel_samples'])
def test_archive_retirement_is_atomic(console,trigger):
    m=console.m;_,ident,times=_fresh(m);a=times[0];now=a+8*DAY
    m.db.conn.execute('CREATE TRIGGER fail_site '+trigger+" BEGIN SELECT RAISE(ABORT,'fixture'); END")
    m.db.conn.commit()
    with pytest.raises(sqlite3.IntegrityError):
        _retire(m,now)
    assert m.db.conn.execute('SELECT count(*) FROM sensor_channel_samples WHERE sensor_key=?',(ident,)).fetchone()[0]==4
    assert archive.saved(m.db.conn,ident,day_start(a)) is None


def test_offline_rebuild_matches_online_and_retains_source(tmp_path):
    home=tmp_path/'home'; m=Manager(str(home))
    try:
        _,ident,times=_fresh(m)
    finally:
        m.close()
    source=home/'inventory.db'; before=source.read_bytes(); dest=tmp_path/'rebuilt.db'; now=times[-1]+8*DAY
    rebuild_tool().rebuild(source,dest,now=now,reserve=0,require_idle=False)
    assert source.read_bytes()==before
    with sqlite3.connect(dest) as c:
        result=archive.saved(c,ident,day_start(times[0]))
        assert result and len(result['spans'])>=2
    m=Manager(str(home))
    try:
        _retire(m,now)
        assert archive.saved(m.db.conn,ident,day_start(times[0]))==result
        with m.db.conn.transaction():
            expire_daily(m.db.conn,now+31*DAY)
        assert archive.saved(m.db.conn,ident,day_start(times[0])) is None
    finally:
        m.close()


def test_archive_budget_and_missing_history_never_credit(console,monkeypatch):
    m=console.m;_,ident,times=_fresh(m);a,b,c,d=times; now=d+8*DAY
    r=site_sla.report(m,'branch',a,d,now=now)
    assert r['seconds']['UNKNOWN']==pytest.approx(d-a) and r['missing_archive_days']>=1
    monkeypatch.setattr(detail,'MAX_SAMPLES',1)
    _retire(m,now)
    assert archive.saved(m.db.conn,ident,day_start(a))['reason']=='sample_budget_exceeded'
    r=site_sla.report(m,'branch',a,d,now=now)
    assert r['seconds']['UNKNOWN']==pytest.approx(d-a) and r['budget_refused_archive_days']>=1


def test_scope_mismatch_and_invalid_archived_intervals():
    a,b=_site_row(10,'a'),_site_row(20,'b','a',scope='d'*64)
    assert archive.spans([a,b],0,30)==[]
    assert archive.intervals([[10,20,'UP','c'*64]],0,30,('d'*64,0))==[(0,30,'UNKNOWN')]
    assert archive.intervals([[10,20,'UP','c'*64]],0,30,('c'*64,15))==[(0,30,'UNKNOWN')]
    raw={'schema':1,'finalized_at':DAY,'reason':'archived_evidence','spans':[[0,10,'DOWN','c'*64],[9,20,'UP','c'*64]]}
    with pytest.raises(ValueError,match='Invalid archived Site'):
        archive.validate(json.dumps(raw),0)


def test_disabled_site_ping_stays_in_current_configured_denominator(console):
    from test_site_collectors import ping_setup
    m=console.m;m.settings['optional_availability_reports']=True
    site,cfg,_=ping_setup(console,service=False)
    site.set_enabled(cfg['site'],False,'admin')
    now=time.time();r=site_sla.report(m,cfg['site'],now-120,now,now=now)
    assert r['expected_sensors']==1 and r['seconds']['UNKNOWN']==120
    assert r['availability'] is None and r['coverage']==0
