"""Cross-revision evidence only; existing SLA arithmetic is unchanged."""
import time
import pytest
from netconfig import site_sla_contracts as contracts, site_revision_events as events
from test_parity04_site_outage_evidence import _rows, _build, DAY, SCOPE
from test_parity04_site_sla_contracts import console, _start, _save
from test_parity04_service_identity import _definition, _save as _save_services
from test_parity04_site_archive import _retire
from test_site_collectors import sample

ITEM={'id':'s','device':'d','sensor_type':'service.port_state','resource':'tcp/25'}


def _group(parts):
    g={}
    for revision,a,b,scope,days in parts:
        events.record_sensor(g,revision,ITEM,(scope,0),a,b,days)
    return events.sensor_history(g)


def test_exact_sensor_chain_crosses_contiguous_revision():
    rows=_rows(['UP','DOWN','DOWN','UP'])
    r=_group([('a',0,25,SCOPE,[_build(rows,0,25)]),
              ('b',25,100,SCOPE,[_build(rows,25,100)])])
    assert len(r)==1 and r[0]['revisions']==['a','b']
    e=r[0]['outage_evidence']
    assert e['completed_count']==1 and e['detection_seconds']==20


@pytest.mark.parametrize('mode',['gap','scope','missing','conflict'])
def test_revision_boundaries_do_not_infer_recovery(mode):
    rows=_rows(['UP','DOWN','DOWN','UP'])
    a,b=0,25
    c=26 if mode=='gap' else b
    scope='d'*64 if mode=='scope' else SCOPE
    first=_build(rows,0,DAY)
    second=_build(rows,0,DAY)
    if mode=='missing':
        second['runs']=None
    if mode=='conflict':
        second['runs']=[]
    r=_group([('a',a,b,SCOPE,[first]),('b',c,100,scope,[second])])
    assert sum(x['outage_evidence']['completed_count'] for x in r)==0


def test_duplicate_archive_day_does_not_double_count():
    day=_build(_rows(['UP','DOWN','DOWN','UP']),0,DAY)
    r=_group([('a',0,25,SCOPE,[day]),('b',25,100,SCOPE,[day])])
    assert r[0]['outage_evidence']['completed_count']==1


def test_composite_observed_down_stitches_only_same_members():
    g={}
    members=[('s',SCOPE,0),('t',SCOPE,0)]
    events.record_service(g,'a','service',members,0,10,[(0,3,'UP'),(3,10,'DOWN')])
    events.record_service(g,'b','service',list(reversed(members)),10,20,[(10,14,'DOWN'),(14,20,'UNKNOWN')])
    events.record_service(g,'c','service',[members[0]],20,30,[(20,30,'DOWN')])
    r=events.service_history(g)['service']
    assert r['event_count']==2 and r['observed_down_seconds']==21
    assert [(x['start'],x['end']) for x in r['events']]==[(3,14),(20,30)]
    assert r['events'][0]['right_state']=='UNKNOWN'
    assert all(x['incomplete'] for x in r['events'])
    assert r['events'][1]['left_state']=='SCOPE_BOUNDARY'


def test_composite_no_gap_or_unknown_bridging_and_budget(monkeypatch):
    g={}
    members=[('s',SCOPE,0)]
    events.record_service(g,'a','svc',members,0,10,[(0,2,'DOWN'),(2,4,'UNKNOWN'),(4,10,'DOWN')])
    events.record_service(g,'b','svc',members,12,20,[(12,20,'DOWN')])
    monkeypatch.setattr(events,'MAX_DISPLAY_EVENTS',1)
    r=events.service_history(g)['svc']
    assert r['event_count']==3 and r['observed_down_seconds']==16
    assert r['events_truncated'] and len(r['events'])==1
    assert len(r['groups'])==2


def test_actual_cross_revision_detection_and_composite_before_after_archive(console):
    m,site,cfg,job,ident=_start(console)
    rid,obj=_save_services(m,[_definition(ident)])
    stable=obj['named_services'][0]['service_id']
    def send(seq,state):
        time.sleep(.025)
        stamp=time.time();row=sample(job,seq,stamp);row['rows'][0]['status']=state
        site.ingest(cfg['site'],cfg['token'],cfg['instance'],{'generation':cfg['generation'],'samples':[row]})
        return stamp
    send(2,'open'); down=send(3,'closed');send(4,'closed')
    second,_=_save_services(m,[_definition(ident,'Renamed',stable,85)])
    send(5,'closed'); recovery=send(6,'open');send(7,'open')
    end=time.time(); start=contracts.revisions(m,'branch')[-1]['effective_at']
    r=contracts.history(m,'branch',start,end,now=end)
    linked=r['sensor_outage_history'][0]
    assert linked['revisions']==[rid,second]
    assert linked['outage_evidence']['completed_count']==1
    assert linked['outage_evidence']['detection_seconds']==pytest.approx(recovery-down)
    svc=r['stable_services'][0]
    assert svc['observed_outage_episodes']['observed_down_seconds']==pytest.approx(svc['service']['seconds']['DOWN'])
    assert all(x['incomplete'] for x in svc['observed_outage_episodes']['events'])
    path='/site-sla-contracts?site=branch&history_days=1'
    assert console.request('GET',path,token=console.session('viewer'))[0]==403
    code,_,body=console.request('GET',path,token=console.session())
    assert code==200 and 'Cross-revision linked Sensor outages' in body and 'Composite observed Down episodes' in body
    _retire(m,end+8*DAY)
    after=contracts.history(m,'branch',start,end,now=end+8*DAY)
    assert after['sensor_outage_history']==r['sensor_outage_history']
    assert after['stable_services']==r['stable_services']
