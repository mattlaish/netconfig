"""Fresh Site projection provenance and bounded raw SLA, no external targets."""
import json
import time
import pytest
from test_site_collectors import console,setup,sample,ping_setup,ping_sample
from netconfig import site_availability as site_sla, availability_reports as central, stop_checks
from netconfig.availability_daily import save_target


def test_site_ingest_real_projection_and_web(console):
    m=console.m;m.settings['optional_availability_reports']=True
    site,cfg=setup(console);job=site.assignment(cfg['site'],cfg['token'],cfg['instance'])['jobs'][0]
    t=time.time();time.sleep(.02)
    t1=time.time();site.ingest(cfg['site'],cfg['token'],cfg['instance'],{'generation':cfg['generation'],'samples':[sample(job,1,t1)]})
    time.sleep(.02);t2=time.time();site.ingest(cfg['site'],cfg['token'],cfg['instance'],{'generation':cfg['generation'],'samples':[sample(job,2,t2)]})
    item=m.channels.for_device('remote','service.port_state','tcp/25')
    r=site_sla.report(m,'branch',t,t2,now=t2)
    assert r['seconds']['UP']==pytest.approx(t2-t1) and r['seconds']['UNKNOWN']==pytest.approx(t1-t)
    assert r['availability']==100 and r['represented_devices']==1
    assert central.report(m,item['id'],t,t2,now=t2)['seconds']['UP']==0
    save_target(m,item['id'],99,99,'admin')
    assert site_sla.report(m,'branch',t,t2,now=t2)['sensors'][0]['target']['status']=='INDETERMINATE'
    admin=console.session('admin');viewer=console.session('viewer')
    assert console.request('GET','/site-availability?site=branch',token=viewer)[0]==403
    code,_,page=console.request('GET','/site-availability?site=branch',token=admin)
    assert code==200 and 'Site availability' in page and 'remote' in page
    assert 'Site availability' in console.request('GET','/sites',token=admin)[2]
    code,_,page=console.request('GET','/site-availability?site=branch&opening=09%3A00&closing=17%3A00',token=admin)
    assert code==200 and 'Business availability / coverage' in page
    assert console.request('GET','/site-availability?site=branch&opening=09%3A00',token=admin)[0]==400
    assert console.request('GET','/site-availability?site=branch&days=31',token=admin)[0]==400
    # Rotating pairing starts a different authority; old source cannot credit it.
    site.configure('branch','Branch',['remote'],'admin')
    assert site_sla.report(m,'branch',t,t2,now=t2)['seconds']['UP']==0


def test_source_label_alone_and_old_replay_not_credited(console):
    m=console.m;m.settings['optional_availability_reports']=True
    site,cfg=setup(console);job=site.assignment(cfg['site'],cfg['token'],cfg['instance'])['jobs'][0]
    t=time.time();time.sleep(.02)
    site.ingest(cfg['site'],cfg['token'],cfg['instance'],{'generation':cfg['generation'],'samples':[sample(job,1,t-3600)]})
    from netconfig import monitor
    monitor.normalize_results(m,m.inv.get('remote'),sample(job,2)['rows'],source_key=f"site:branch:{cfg['generation']}:{cfg['instance']}")
    item=m.channels.for_device('remote','service.port_state','tcp/25')
    rows=m.db.conn.execute('SELECT payload FROM sensor_channel_samples WHERE sensor_key=?',(item['id'],)).fetchall()
    assert all('site_availability_evidence' not in json.loads(r['payload']) for r in rows)
    end=time.time();assert site_sla.report(m,'branch',t,end,now=end)['seconds']['UP']==0
    with pytest.raises(ValueError,match='central'):
        stop_checks.scoped_preview(m,'sensor',item['id'])


def test_site_ping_fresh_accepted_evidence(console):
    m=console.m;m.settings['optional_availability_reports']=True
    site,cfg,job=ping_setup(console,service=False)
    t1=time.time();site.ingest(cfg['site'],cfg['token'],cfg['instance'],{'generation':cfg['generation'],'samples':[ping_sample(job,1,t1)]})
    time.sleep(.02);t2=time.time();site.ingest(cfg['site'],cfg['token'],cfg['instance'],{'generation':cfg['generation'],'samples':[ping_sample(job,2,t2)]})
    r=site_sla.report(m,'branch',t1,t2,now=t2)
    assert r['seconds']['UP']==pytest.approx(t2-t1)
    assert r['sensors'][0]['sensor_type']=='network.ping'


def test_site_business_hours_clip_partial_days_and_weekend():
    from datetime import datetime,timezone,timedelta
    zone=timezone(timedelta(hours=8))
    def stamp(day,h):
        return datetime(2026,12,day,h,tzinfo=zone).timestamp()
    # Friday 10:00 to Monday 10:00; only Friday 10–17 and Monday 09–10 count.
    a,b=stamp(11,10),stamp(14,10)
    rows=[{'start':a,'end':stamp(11,12),'state':'UP'}, {'start':stamp(11,12),'end':b,'state':'UNKNOWN'}]
    assert site_sla.business_seconds(rows,a,b,'09:00','17:00')=={'UP':7200,'DOWN':0,'UNKNOWN':21600,'PAUSED':0}
    with pytest.raises(ValueError):
        site_sla.business_seconds(rows,a,b,'17:00','09:00')
