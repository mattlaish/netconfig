"""SLA-03 linked Site evidence; no live device, inferred transitions or SLA changes."""
import json
import time
import pytest
from netconfig import site_availability as sla, site_availability_archive as archive
from netconfig import site_outage_evidence as evidence
from netconfig import site_sla_contracts as contracts
from netconfig.history_rollup import day_start
from test_parity04_site_archive import _site_row, _retire
from test_parity04_site_sla_contracts import _start, _save
from test_site_collectors import console, sample

DAY=86400
SCOPE='c'*64


def _build(rows, start, end):
    return {'day':start,'end':end,'runs':evidence.build(archive.groups_for(rows),start,end)}


def _rows(states, first=10):
    return [_site_row(first+i*10,str(i),str(i-1) if i else '',state)
            for i,state in enumerate(states)]


def test_linked_detection_and_recovery_across_midnight():
    rows=_rows(['UP','DOWN','DOWN','UP'],DAY-20)
    days=[_build(rows,0,DAY),_build(rows,DAY,2*DAY)]
    r=evidence.summarize(days,(SCOPE,0),DAY-30,DAY+30)
    assert r['completed_count']==1 and r['incomplete_count']==0
    assert r['detection_seconds']==20
    assert r['events'][0]['event_id']==days[0]['runs'][0][2][1]
    assert {k:v for k,v in r['events'][0].items() if k!='event_id'}==dict(failure_observed_at=DAY-10,last_up_at=DAY-20,
        first_down_at=DAY-10,last_down_at=DAY,recovery_observed_at=DAY+10,
        boundary='linked_detection_recovery',detection_seconds=20)
    # The original SLA still credits agreeing pairs only.
    assert archive.spans(rows,DAY-30,DAY+30)==[[DAY-10,DAY,'DOWN',SCOPE]]


@pytest.mark.parametrize('kind',['duplicate','missing_link','changed_scope','unknown','gap','missing_day'])
def test_no_completion_across_broken_evidence(kind):
    rows=_rows(['UP','DOWN','DOWN','UP'],DAY-20)
    if kind=='duplicate':
        rows.insert(2,dict(sample_id='duplicate',observed_at=DAY,payload='{}'))
    elif kind=='missing_link':
        rows[2]=_site_row(DAY,'2','wrong')
    elif kind=='changed_scope':
        rows[2]=_site_row(DAY,'2','1',scope='d'*64)
    elif kind=='unknown':
        rows[2]=_site_row(DAY,'2','1','UNKNOWN')
    elif kind=='gap':
        rows[2]=_site_row(DAY+300,'2','1')
        rows[3]=_site_row(DAY+310,'3','2','UP')
    days=[_build(rows,0,DAY),_build(rows,DAY,2*DAY)]
    if kind=='missing_day':
        days[0]['runs']=None
    r=evidence.summarize(days,(SCOPE,0),DAY-30,DAY+500)
    assert r['completed_count']==0
    assert r['mean_detection_recovery_seconds'] is None
    assert all(x['detection_seconds'] is None for x in r['events'])


def test_window_and_scope_boundaries_are_censored():
    rows=_rows(['UP','DOWN','DOWN','UP'])
    days=[_build(rows,0,DAY)]
    assert evidence.summarize(days,(SCOPE,0),11,100)['completed_count']==0
    assert evidence.summarize(days,(SCOPE,0),0,40)['completed_count']==0
    assert evidence.summarize(days,(SCOPE,15),0,100)['completed_count']==0
    assert evidence.summarize(days,('d'*64,0),0,100)['event_count']==0


def test_legacy_and_budget_preserve_base_spans(monkeypatch):
    rows=_rows(['UP','DOWN','DOWN','UP'])
    spans=archive.spans(rows,0,DAY)
    old=archive.validate(json.dumps(dict(schema=1,finalized_at=DAY,reason='archived_evidence',spans=spans)),0)
    assert old['spans']==spans and 'outage_runs' not in old
    monkeypatch.setattr(evidence,'MAX_RUNS',1)
    assert _build(rows,0,DAY)['runs'] is None
    assert archive.spans(rows,0,DAY)==spans
    r=evidence.summarize([dict(day=0,end=DAY,runs=None)],(SCOPE,0),0,100)
    assert r['missing_evidence_days']==1 and r['completed_count']==0


def test_invalid_archive_endpoints_refuse():
    rows=_rows(['UP','DOWN','DOWN','UP'])
    runs=_build(rows,0,DAY)['runs']
    runs[1][1][1]='f'*64  # equal timestamp, inconsistent predecessor
    raw=dict(schema=2,finalized_at=DAY,reason='archived_evidence',
             spans=archive.spans(rows,0,DAY),outage_runs=runs)
    with pytest.raises(ValueError,match='Invalid archived Site'):
        archive.validate(json.dumps(raw),0)


def test_actual_site_projection_contract_and_retirement(console):
    m,site,cfg,job,ident=_start(console)
    rid,_=_save(m,ident)
    ts=[]
    for seq,state in enumerate(('open','open','closed','closed','open','open'),2):
        time.sleep(.025)
        t=time.time();s=sample(job,seq,t);s['rows'][0]['status']=state
        site.ingest(cfg['site'],cfg['token'],cfg['instance'],
                    {'generation':cfg['generation'],'samples':[s]})
        ts.append(t)
    a,end=ts[0],time.time()
    r=sla.report(m,'branch',a,end,now=end)
    result=r['sensors'][0]['outage_evidence']
    assert result['completed_count']==1
    assert result['detection_seconds']==pytest.approx(ts[4]-ts[2])
    saved=contracts.report(m,'branch',rid,now=end)
    assert saved['sensors'][0]['outage_evidence']['completed_count']==1
    # Freeze a revision boundary before retirement; existing target and time do not change.
    _save(m,ident)
    before=contracts.report(m,'branch',rid)
    assert console.request('GET','/site-sla-contracts?site=branch&id='+rid,token=console.session('viewer'))[0]==403
    code,_,page=console.request('GET','/site-sla-contracts?site=branch&id='+rid,token=console.session())
    assert code==200 and 'Linked Site outage evidence' in page and 'linked_detection_recovery' in page
    now=end+8*DAY
    assert _retire(m,now)>0
    frozen=archive.saved(m.db.conn,ident,day_start(a))
    assert frozen['schema']==2 and frozen['outage_runs']
    after=sla.report(m,'branch',a,end,now=now)
    assert after['seconds']==r['seconds']
    assert after['sensors'][0]['outage_evidence']==result
    after_contract=contracts.report(m,'branch',rid,now=now)
    assert after_contract['site']==before['site']
    assert after_contract['sensors'][0]['outage_evidence']==before['sensors'][0]['outage_evidence']

def test_stable_known_failure_identity_when_end_is_censored():
    rows=_rows(['UP','DOWN','DOWN','UP'])
    days=[_build(rows,0,DAY)]
    completed=evidence.summarize(days,(SCOPE,0),0,100)['events'][0]
    partial=evidence.summarize(days,(SCOPE,0),0,35)['events'][0]
    assert completed['event_id']==partial['event_id']
    assert partial['recovery_observed_at'] is None and partial['detection_seconds'] is None
    left=evidence.summarize(days,(SCOPE,0),15,100)['events'][0]
    assert left['event_id'] is None and left['detection_seconds'] is None


def test_real_site_hold_breaks_episode_and_recovery_authority(console):
    from test_parity04_remote_site_stop import _hold, _assignment, _ack
    m,site,cfg,job,ident=_start(console)
    stamps=[]
    def send(seq,state):
        time.sleep(.025)
        t=time.time()
        row=sample(job,seq,t)
        row['rows'][0]['status']=state
        site.ingest(cfg['site'],cfg['token'],cfg['instance'],
                    {'generation':cfg['generation'],'samples':[row]})
        stamps.append(t)
    send(2,'open');send(3,'closed');send(4,'closed')
    hold=_hold(site,cfg)
    receipt=_assignment(site,cfg)['stop_check']
    _ack(site,cfg,receipt)
    site.stop_resume('branch',hold,'tester')
    assert _assignment(site,cfg)['jobs']
    send(5,'closed');send(6,'open');send(7,'open')
    now=time.time()
    r=sla.report(m,'branch',stamps[0],now,now=now)
    result=r['sensors'][0]['outage_evidence']
    assert result['completed_count']==0
    assert result['event_count']>=1
    assert all(event['detection_seconds'] is None for event in result['events'])
    assert r['seconds']['UNKNOWN']>0
    assert r['seconds']['PAUSED']==0


def test_offline_rebuild_preserves_outage_runs(tmp_path):
    import sqlite3
    from types import SimpleNamespace
    from netconfig.manager import Manager
    from test_seven_day_retention import rebuild_tool
    home=tmp_path/'home'
    m=Manager(str(home))
    try:
        m,site,cfg,job,ident=_start(SimpleNamespace(m=m))
        stamps=[]
        for seq,state in enumerate(('open','closed','closed','open','open'),2):
            time.sleep(.025)
            t=time.time();row=sample(job,seq,t);row['rows'][0]['status']=state
            site.ingest(cfg['site'],cfg['token'],cfg['instance'],
                        {'generation':cfg['generation'],'samples':[row]})
            stamps.append(t)
        end=time.time()
        prior=sla.report(m,'branch',stamps[0],end,now=end)['sensors'][0]['outage_evidence']
        assert prior['completed_count']==1
    finally:
        m.close()
    source=home/'inventory.db';original=source.read_bytes()
    dest=tmp_path/'rebuilt.db';now=end+8*DAY
    rebuild_tool().rebuild(source,dest,now=now,reserve=0,require_idle=False)
    assert source.read_bytes()==original
    with sqlite3.connect(dest) as conn:
        frozen=archive.saved(conn,ident,day_start(stamps[0]))
        assert frozen['schema']==2 and frozen['outage_runs']
    m=Manager(str(home))
    try:
        _retire(m,now)
        assert archive.saved(m.db.conn,ident,day_start(stamps[0]))==frozen
        m.settings['optional_availability_reports']=True
        m.settings['optional_site_collectors']=True
        actual=sla.report(m,'branch',stamps[0],end,now=now)['sensors'][0]['outage_evidence']
        assert actual==prior
    finally:
        m.close()
