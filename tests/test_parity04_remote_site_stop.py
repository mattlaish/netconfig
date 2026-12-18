"""Paired remote Site hold control, local synthetic collector and real HTTP API."""
import json
import re
import time
import urllib.parse
import pytest

from netconfig.site_collectors import Sites, assigned_devices
from netconfig.site_agent import Agent, Spool
from netconfig import site_stop_checks as stop
from test_site_collectors import console, setup


def _hold(site,cfg,minutes=5):
    obj,digest=site.stop_preview(cfg['site'],minutes,'maintenance')
    return site.stop_pause(cfg['site'],minutes,'maintenance',digest,'tester')


def _assignment(site,cfg):
    return site.assignment(cfg['site'],cfg['token'],cfg['instance'])


def _ack(site,cfg,receipt):
    return site.ingest(cfg['site'],cfg['token'],cfg['instance'],
                       {'generation':cfg['generation'],'samples':[],'stop_check_ack':receipt})


def test_pairing_review_lease_receipt_resume_and_replay(console):
    site,cfg=setup(console)
    assert len(_assignment(site,cfg)['jobs'])==1
    hold=_hold(site,cfg)
    m=console.m
    assert stop.history(m,'branch')[0]['state']=='WAITING_CONFIRMATION'
    assert assigned_devices(m)=={'remote'}
    first=_assignment(site,cfg)
    assert first['jobs']==[] and first['stop_check']['id']==hold
    assert site.all()[0]['enabled']
    with pytest.raises(ValueError,match='Stale or unissued'):
        _ack(site,cfg,dict(first['stop_check'],challenge='a'*64))
    with pytest.raises(PermissionError):
        _ack(site,{**cfg,'instance':'b'*32},first['stop_check'])
    with pytest.raises(ValueError,match='must not contain'):
        site.ingest(cfg['site'],cfg['token'],cfg['instance'],
                    {'generation':cfg['generation'],'samples':[{}],'stop_check_ack':first['stop_check']})
    assert _ack(site,cfg,first['stop_check'])['stop_check_ack']==first['stop_check']
    row=stop.history(m,'branch')[0]
    assert row['state']=='DRAIN_REPORTED'
    assert row['confirmed_at']==row['first_confirmed_at']
    assert _ack(site,cfg,first['stop_check'])['stop_check_ack']==first['stop_check']
    assert stop.history(m,'branch')[0]['confirmed_at']==row['confirmed_at']
    second=_assignment(site,cfg)
    assert second['stop_check']!=first['stop_check']
    assert stop.history(m,'branch')[0]['state']=='WAITING_CONFIRMATION'
    with pytest.raises(ValueError,match='Stale or unissued'):
        _ack(site,cfg,first['stop_check'])
    _ack(site,cfg,second['stop_check'])
    site.stop_resume('branch',hold,'tester')
    assert stop.history(m,'branch')[0]['state']=='RESUMED'
    assert len(_assignment(site,cfg)['jobs'])==1
    with pytest.raises(ValueError,match='Stale or unissued'):
        _ack(site,cfg,second['stop_check'])


def test_expiry_and_pairing_rotation_never_inherit_hold(console,monkeypatch):
    site,cfg=setup(console);_assignment(site,cfg)
    _,digest=site.stop_preview('branch',5,'maintenance')
    rotated=site.configure('branch','Branch',['remote'],'tester')
    cfg={**cfg,**rotated};_assignment(site,cfg)
    with pytest.raises(ValueError,match='scope changed'):
        site.stop_pause('branch',5,'maintenance',digest,'tester')
    hold=_hold(site,cfg)
    old=_assignment(site,cfg)
    from types import SimpleNamespace
    expiry=stop.history(console.m,'branch')[0]['end_ts']
    with monkeypatch.context() as patch:
        patch.setattr(stop,'time',SimpleNamespace(time=lambda:expiry+1))
        assert len(_assignment(site,cfg)['jobs'])==1
        assert stop.history(console.m,'branch')[0]['state']=='EXPIRED'
        with pytest.raises(ValueError,match='Stale or unissued'):
            _ack(site,cfg,old['stop_check'])
    rotated=site.configure('branch','Branch',['remote'],'tester')
    new={**cfg,**rotated}
    assert len(_assignment(site,new)['jobs'])==1
    assert stop.history(console.m,'branch')[0]['state']=='PAIRING_UNAVAILABLE'
    with pytest.raises(PermissionError):
        _ack(site,cfg,old['stop_check'])


class Worker:
    def __init__(self,job):
        self.job=job;self.stopped=False;self.fail=True
    def done(self):
        return self.stopped
    def stop(self):
        if self.fail:
            raise OSError('fixture drain failure')
        self.stopped=True


def test_agent_no_ack_on_failed_drain_no_new_work_until_valid_resume(console,tmp_path):
    site,cfg=setup(console)
    spool=Spool(tmp_path/'spool.db',cfg['generation'])
    cfg={**cfg,'instance':spool.instance}
    now=[0.0];offline=[False];receipts=[]
    def transport(config,method,payload=None):
        if offline[0]:
            raise OSError('fixture disconnect')
        if method=='GET':
            return _assignment(site,config)
        if 'stop_check_ack' in payload:
            receipts.append(payload['stop_check_ack'])
        return site.ingest(config['site'],config['token'],config['instance'],payload)
    agent=Agent(cfg,spool,clock=lambda:now[0],transport=transport,process_factory=Worker)
    try:
        agent.tick()
        key=next(iter(agent.active));worker=agent.active[key][0]
        hold=_hold(site,cfg)
        now[0]=30
        agent.tick()
        assert agent.stop_pending and not agent.jobs and not agent.due
        assert key in agent.active and not receipts
        assert stop.history(console.m,'branch')[0]['state']=='WAITING_CONFIRMATION'
        worker.fail=False
        now[0]=60
        agent.tick()
        assert worker.stopped and not agent.active and len(receipts)==1
        assert stop.history(console.m,'branch')[0]['state']=='DRAIN_REPORTED'
        site.stop_resume('branch',hold,'tester')
        offline[0]=True
        now[0]=90;agent.tick()
        assert agent.stop_pending and not agent.active
        offline[0]=False
        now[0]=120;agent.tick()
        assert not agent.stop_pending and key in agent.active
        agent.active[key][0].fail=False
    finally:
        for p,_ in agent.active.values():
            p.fail=False
        agent.close();spool.close()


def test_web_admin_review_and_real_authenticated_receipt(console):
    site,cfg=setup(console);_assignment(site,cfg)
    token=console.session();path='/site-action'
    form=dict(site='branch',action='stop-preview',minutes='5',reason='maintenance <test>',csrf='ux-csrf')
    assert console.request('POST',path,form,token=console.session('viewer'))[0]==403
    status,_,body=console.request('POST',path,form,token=token)
    assert status==200 and 'Confirm Site Stop-check' in body and 'maintenance &lt;test&gt;' in body
    form.update(action='stop-confirm',review=re.search(r'name=review value="([a-f0-9]{64})"',body).group(1))
    assert console.request('POST',path,{**form,'csrf':'wrong'},token=token)[0]==403
    assert console.request('POST',path,form,token=token)[0]==200
    query=urllib.parse.urlencode({'site':'branch','instance':cfg['instance']})
    base='/api/v1/site-collector/'
    headers={'Authorization':'Bearer '+cfg['token']}
    status,_,body=console.request('GET',base+'assignment?'+query,headers=headers)
    assert status==200
    ass=json.loads(body);assert ass['jobs']==[]
    payload=dict(generation=cfg['generation'],samples='[]',stop_check_ack=json.dumps(ass['stop_check']))
    assert console.request('POST',base+'results?'+query,payload,headers={'Authorization':'Bearer bad'})[0]==403
    status,_,body=console.request('POST',base+'results?'+query,payload,headers=headers)
    assert status==200 and json.loads(body)['stop_check_ack']==ass['stop_check']
    status,_,page=console.request('GET','/sites',token=token)
    assert status==200 and 'DRAIN_REPORTED' in page and 'not physical stop proof' in page
    form=dict(site='branch',action='stop-resume',hold=ass['stop_check']['id'],csrf='ux-csrf')
    assert console.request('POST',path,form,token=token)[0]==200
    assert stop.history(console.m,'branch')[0]['state']=='RESUMED'


def test_hold_audit_rollback_and_persisted_pairing_state(console):
    import sqlite3
    from netconfig.manager import Manager
    site,cfg=setup(console);_assignment(site,cfg)
    m=console.m
    _,digest=site.stop_preview('branch',5,'maintenance')
    conn=m.db.conn
    conn.execute("CREATE TRIGGER reject_hold BEFORE INSERT ON audit WHEN NEW.action='site_stop_check_request' BEGIN SELECT RAISE(ABORT,'fixture'); END")
    conn.commit()
    with pytest.raises(sqlite3.IntegrityError):
        site.stop_pause('branch',5,'maintenance',digest,'tester')
    assert stop.history(m,'branch')==[]
    conn.execute('DROP TRIGGER reject_hold');conn.commit()
    hold=_hold(site,cfg);receipt=_assignment(site,cfg)['stop_check'];_ack(site,cfg,receipt)
    other=Manager(str(m.paths.home))
    try:
        other.settings['optional_site_collectors']=True
        assert _assignment(Sites(other),cfg)['jobs']==[]
        assert stop.history(other,'branch')[0]['id']==hold
        assert stop.history(other,'branch')[0]['state']=='WAITING_CONFIRMATION'
    finally:
        other.close()

def test_stop_breaks_site_sla_pairs_without_rewriting_raw_history(console):
    from netconfig import site_availability as sla
    from test_site_collectors import sample
    m=console.m;m.settings['optional_availability_reports']=True
    site,cfg=setup(console);job=_assignment(site,cfg)['jobs'][0]
    stamps=[]
    def send(seq):
        time.sleep(.025)
        stamp=time.time()
        site.ingest(cfg['site'],cfg['token'],cfg['instance'],
                    {'generation':cfg['generation'],'samples':[sample(job,seq,stamp)]})
        stamps.append(stamp)
    send(1);send(2)
    hold=_hold(site,cfg);receipt=_assignment(site,cfg)['stop_check']
    _ack(site,cfg,receipt);_ack(site,cfg,receipt)
    assert stop.history(m,'branch')[0]['receipt_count']==1
    # A check under the older lease may still arrive; preserve its raw row
    # but do not use it as an agreeing SLA link.
    send(3)
    site.stop_resume('branch',hold,'tester')
    assert _assignment(site,cfg)['jobs']
    send(4);send(5)
    a,b,c,d,e=stamps
    report=sla.report(m,'branch',a,e,now=e)
    assert report['seconds']['UP']==pytest.approx(b-a+e-d)
    assert report['seconds']['UNKNOWN']==pytest.approx(d-b)
    assert report['seconds']['PAUSED']==0
    assert len(m.db.result_history('remote'))==5


def test_short_hold_without_samples_does_not_bridge_agreeing_pairs(console):
    from netconfig import site_availability as sla
    from test_site_collectors import sample
    m=console.m;m.settings['optional_availability_reports']=True
    site,cfg=setup(console);job=_assignment(site,cfg)['jobs'][0]
    first=time.time()
    site.ingest(cfg['site'],cfg['token'],cfg['instance'],{'generation':cfg['generation'],'samples':[sample(job,1,first)]})
    hold=_hold(site,cfg);site.stop_resume('branch',hold,'tester')
    time.sleep(.025);end=time.time()
    site.ingest(cfg['site'],cfg['token'],cfg['instance'],{'generation':cfg['generation'],'samples':[sample(job,2,end)]})
    report=sla.report(m,'branch',first,end,now=end)
    assert report['seconds']['UNKNOWN']==pytest.approx(end-first)
    assert report['seconds']['UP']==0

def test_actual_json_loopback_transport_with_existing_agent(console,tmp_path):
    from netconfig.site_agent import _exchange
    site,cfg=setup(console)
    spool=Spool(tmp_path/'real-http-spool.db',cfg['generation'])
    cfg={**cfg,'controller':f'http://127.0.0.1:{console.server.server_address[1]}','instance':spool.instance}
    now=[0.]
    def transport(config,method,payload=None):
        return _exchange({'config':config,'method':method,'payload':payload})
    agent=Agent(cfg,spool,clock=lambda:now[0],transport=transport,process_factory=Worker)
    try:
        agent.tick()
        assert agent.active
        worker=next(iter(agent.active.values()))[0];worker.fail=False
        hold=_hold(site,cfg)
        now[0]=30.;agent.tick()
        assert not agent.active and worker.stopped
        assert 'receipt accepted' in agent.status['state']
        assert stop.history(console.m,'branch')[0]['receipt_count']==1
        site.stop_resume('branch',hold,'tester')
        now[0]=60.;agent.tick()
        assert agent.active and not agent.stop_pending
    finally:
        for worker,_ in agent.active.values():
            worker.fail=False
        agent.close();spool.close()
