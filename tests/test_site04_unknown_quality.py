"""Typed SNMP diagnostic and scoped non-IF zero evidence; synthetic only."""
import json
import time
import pytest
from netconfig import site_snmp as site, site_snmp_quality as q, snmp, site_snmp_controller as controller
from test_site_snmp import job
from test_site_snmp_controller import setup, assignment, send, samples, result, count


def v3job(target='vlan_fdb'):
    return job(target, version='v3', credential={'username':'fixture-user','auth_proto':'sha256','auth_pass':'fixture-secret'})


@pytest.mark.parametrize('target', ['vendor','ip_neighbors','vlan_fdb','cdp','lldp','identity','route_neighbors'])
def test_empty_is_not_authority(monkeypatch,target):
    monkeypatch.setattr(snmp,'poll_ip_neighbors',lambda *a,**k:[])
    monkeypatch.setattr(snmp,'poll_vlan_fdb',lambda *a,**k:[])
    monkeypatch.setattr(snmp,'walk_subtree',lambda *a,**k:[])
    monkeypatch.setattr(snmp,'get_oids',lambda *a,**k:[])
    j=job(target) if target!='route_neighbors' else dict(v3job(target),route_scope={'context_name':'blue','vrf_label':'BLUE'})
    r=site.collect(j)
    expected=site.unknown(target,job=j,reason='empty_unproven')
    assert dict(r[0],detail=expected[0]['detail'])==expected[0]
    assert q.decode(r[0]['detail'])['reason']=='empty_unproven'
    if target in {'vendor','cdp','lldp','identity'}:
        assert set(q.decode(r[0]['detail'])['tables'].values())=={'empty_unproven'}
    assert site.validate_result(j,r)==r


@pytest.mark.parametrize('error,reason', [(TimeoutError,'timeout'),(snmp.SNMPNoResponse,'no_response'),(snmp.SNMPAccessError,'reported_access_denied'),(snmp.SNMPBudgetError,'budget_exceeded'),(snmp.SNMPError,'snmp_failure'),(ValueError,'invalid_snapshot'),(RuntimeError,'internal_failure')])
def test_failure_types_redacted(monkeypatch,error,reason):
    def fail(*a,**k):
        raise error('fixture-secret')
    monkeypatch.setattr(snmp,'poll_ip_neighbors',fail)
    r=site.collect(job('ip_neighbors'))
    assert r==site.unknown('ip_neighbors',job=job('ip_neighbors'),reason=reason,unreturned=True)
    assert 'fixture-secret' not in json.dumps(r)


def zero_mock(monkeypatch, *, second=None, up2=101, poll_changed=False):
    readings=iter([100,up2]); walks=iter([[(q.FDB_COUNT+'.7',0),(q.FDB_COUNT+'.19',0)], second if second is not None else [(q.FDB_COUNT+'.19',0),(q.FDB_COUNT+'.7',0)]])
    polls=iter([[],[{'changed':True}] if poll_changed else []])
    monkeypatch.setattr(snmp,'poll_vlan_fdb',lambda *a,**k:next(polls))
    monkeypatch.setattr(snmp,'get_oids',lambda host,oids,**k:[(oids[0],next(readings))])
    monkeypatch.setattr(snmp,'walk_subtree',lambda host,root,**k:next(walks))


def test_scoped_dynamic_zero(monkeypatch):
    zero_mock(monkeypatch)
    j=v3job();r=site.collect(j)
    assert q.decode(r[0]['detail'])=={'reason':'dynamic_fdb_zero_reported','proof':{'ids':[7,19],'uptime_before':100,'uptime_after':101},'tables':dict.fromkeys(q.TABLES['vlan_fdb'],'not_collected')}
    assert r[0]['status']=='unknown' and 'evidence' not in r[0]
    assert site.validate_result(j,r)==r
    with pytest.raises(ValueError):
        site.validate_result(job('vlan_fdb'),r)
    with pytest.raises(ValueError):
        site.validate_result(v3job('ip_neighbors'),[dict(r[0],target='ip_neighbors')])


@pytest.mark.parametrize('opts',[{'second':[]},{'second':[(q.FDB_COUNT+'.7',0)]},{'second':[(q.FDB_COUNT+'.7',1),(q.FDB_COUNT+'.19',0)]},{'second':[(q.FDB_COUNT+'.7',False),(q.FDB_COUNT+'.19',0)]},{'second':[(q.FDB_COUNT+'.7',0),(q.FDB_COUNT+'.7',0)]},{'up2':99},{'poll_changed':True}])
def test_zero_proof_failure_stays_unknown(monkeypatch,opts):
    zero_mock(monkeypatch,**opts)
    r=site.collect(v3job())
    assert r[0]['status']=='unknown' and q.decode(r[0]['detail'])['reason']!='dynamic_fdb_zero_reported'


@pytest.mark.parametrize('detail',[q.PREFIX+'{}',q.PREFIX+'{"reason":"unsupported"}',q.PREFIX+'{"reason":"timeout","extra":"secret"}',q.PREFIX+'{"reason":[]}',q.PREFIX+'{"reason":"dynamic_fdb_zero_reported","proof":{"ids":[7,7],"uptime_before":1,"uptime_after":2}}'])
def test_bad_diagnostic_rejected(detail):
    r=site.unknown('vlan_fdb');r[0]['detail']=detail
    with pytest.raises(ValueError):
        site.validate_result(v3job(),r)


def test_legacy_compatibility():
    j=job('ip_neighbors');r=site.unknown('ip_neighbors')
    assert site.validate_result(j,r)==r
    assert q.decode(r[0]['detail'])=={'reason':'legacy_unclassified'}


def test_fdb_history_keeps_prior_canonical_and_records_reason(setup):
    m,s,cfg=setup
    m.vault.set_secret('branch-snmp',snmp_user='u',snmp_auth_proto='sha256',snmp_auth_pass='fixture-auth')
    m.inv.upsert(name='sw',snmp_version='v3')
    j=assignment(s,cfg)['vlan_fdb'];t=time.time()-10
    entry=dict(vlan_id='10',fdb_id='7',mac='02:00:00:00:00:02',bridge_port='1',ifindex='1',ifdescr='',status='mgmt',source='Q-BRIDGE-MIB')
    assert send(s,cfg,samples(j,result('vlan_fdb',[entry]),t))=={'ack':1}
    before=m.db.get_vlan_fdb('sw');assert before
    r=site.unknown('vlan_fdb',job=j,reason='dynamic_fdb_zero_reported',proof=dict(ids=[7],uptime_before=100,uptime_after=101))
    assert send(s,cfg,samples(j,r,t+1,2))=={'ack':2}
    assert m.db.get_vlan_fdb('sw')==before
    assert count(m,'site_snmp_history')==2
    archived=controller.topology_history_detail(m,'branch',cfg['generation'],2)
    assert archived['unknown_diagnostic']==q.decode(r[0]['detail']) and archived['status']=='unknown'


def test_zero_route_view_is_not_unknown(setup):
    from netconfig import historical_topology as history
    from test_site04_route_history import proof
    m,s,cfg=setup;j=assignment(s,cfg,allow_routes=True)['routes'];t=time.time()-20
    assert send(s,cfg,samples(j,result('routes',proof([])),t))=={'ack':1}
    o=history.graph(m,'branch',t+1)['nodes'][0]['observations']['routes']
    assert o['state']=='observed' and o['empty_scope']=='ip_forward_mib_view' and o['count']==0
    r=site.unknown('routes',job=j,reason='missing_count_proof')
    assert send(s,cfg,samples(j,r,t+2,2))=={'ack':2}
    o=history.graph(m,'branch',t+3)['nodes'][0]['observations']['routes']
    assert o['state']=='unavailable' and o['unknown_reason']=='missing_count_proof' and 'empty_scope' not in o


def test_route_count_budget_is_typed(monkeypatch):
    from netconfig import site_route_evidence as route
    monkeypatch.setattr(snmp,'get_oids',lambda host,oids,**k:[(oids[0],route.MAX_ROUTES+1),(oids[1],100)])
    assert site.collect(job('routes'))==site.unknown('routes',job=job('routes'),reason='budget_exceeded',unreturned=True)


@pytest.mark.parametrize('status,cls',[(1,snmp.SNMPBudgetError),(6,snmp.SNMPAccessError),(16,snmp.SNMPAccessError)])
def test_strict_pdu_explicit_error_codes(status,cls):
    pdu=(snmp.GET_RESPONSE,[(snmp.INTEGER,1),(snmp.INTEGER,status),(snmp.INTEGER,0),(snmp.SEQUENCE,[])])
    with pytest.raises(cls):
        snmp._strict_pdu(pdu,1,['.1.3.6.1.2.1.1.1.0'])
    with pytest.raises(snmp.SNMPError) as exc:
        snmp._strict_pdu(pdu,2,['.1.3.6.1.2.1.1.1.0'])
    assert type(exc.value) is snmp.SNMPError


@pytest.mark.parametrize('mode,reason',[('expired','worker_deadline'),('deadline','worker_deadline'),('exception','worker_failure'),('invalid','invalid_snapshot'),('none','invalid_snapshot')])
def test_agent_spools_scoped_worker_failures(tmp_path,mode,reason):
    from netconfig.site_agent import Agent, Spool
    spec=dict(v3job('route_neighbors'),route_scope={'context_name':'blue','vrf_label':'BLUE'})
    clock=[0.0]
    class Worker:
        expired=mode=='expired'
        def __init__(self,assigned):
            pass
        def done(self):
            return mode!='deadline'
        def result(self):
            if mode=='exception':
                raise RuntimeError('fixture-secret')
            if mode=='none':
                return None
            return [{'bad':'fixture-secret'}]
        def stop(self):
            pass
    def transport(config,method,payload=None):
        if method=='GET':
            return dict(generation='g',jobs=[spec],lease_seconds=120,interval=60,last_seq=0)
        return {'ack':0}
    spool=Spool(tmp_path/'spool.db','g')
    agent=Agent({'generation':'g'},spool,clock=lambda:clock[0],transport=transport,process_factory=Worker)
    try:
        agent.tick();clock[0]=91 if mode=='deadline' else 1;agent.tick()
        assert spool.pending()==1
        saved=spool.batch()[0]['rows']
        assert saved==site.unknown('route_neighbors',job=spec,reason=reason,unreturned=True)
        assert 'fixture-secret' not in json.dumps(saved)
    finally:
        agent.close();spool.close()


def test_known_channel_unknown_reason_history_only(setup):
    from test_interface_channels import row
    m,s,cfg=setup;j=assignment(s,cfg)['interfaces'];t=time.time()-600
    assert send(s,cfg,samples(j,result('interfaces',[row()]),t))=={'ack':1}
    r=site.unknown('interfaces',job=j,reason='no_response')
    assert send(s,cfg,samples(j,r,t+1,2))=={'ack':2}
    p=json.loads(m.db.conn.execute("SELECT payload FROM sensor_channel_samples WHERE sensor_type='interface.status' AND observed_at=?",(t+1,)).fetchone()['payload'])
    assert p['history_only'] is True and p['unknown_reason']=='no_response'
    assert all(v is None for v in p['values'].values())
    assert not m.inv.get_interfaces('sw')


def test_known_vendor_unknown_reason_preserves_current(setup):
    from test_site_snmp_controller import facts,CPU
    m,s,cfg=setup;t=time.time()-600
    j=assignment(s,cfg)['system']
    send(s,cfg,samples(j,result('system',facts()),time.time()-10))
    v=assignment(s,cfg)['vendor']
    send(s,cfg,samples(j,result('system',facts()),t,2))
    send(s,cfg,samples(v,result('vendor',[[CPU,'10']]),t+1,3))
    send(s,cfg,samples(v,result('vendor',[[CPU,'99']]),time.time()-5,4))
    before=m.channels.for_device('sw','vendor.fortigate.cpu','')
    alerts=m.db.list_operational_alerts(state='OPEN',device='sw')
    send(s,cfg,samples(v,site.unknown('vendor',reason='reported_access_denied'),t+2,5))
    p=json.loads(m.db.conn.execute("SELECT payload FROM sensor_channel_samples WHERE sensor_type='vendor.fortigate.cpu' AND observed_at=?",(t+2,)).fetchone()['payload'])
    assert p['unknown_reason']=='reported_access_denied' and p['values']['value'] is None
    assert m.channels.for_device('sw','vendor.fortigate.cpu','')==before
    assert m.db.list_operational_alerts(state='OPEN',device='sw')==alerts


from test_site_collectors import console, setup as console_setup


def test_http_unknown_reason_and_view_count(console):
    from test_historical_topology import archive
    from urllib.parse import urlencode
    from test_site04_route_history import proof
    _,cfg=console_setup(console);m=console.m;m.settings['optional_site_snmp']=True;t=time.time()-10
    archive(m,cfg,1,'remote','routes',t,proof([]))
    r=site.unknown('vlan_fdb',reason='dynamic_fdb_zero_reported',proof=dict(ids=[7,19],uptime_before=100,uptime_after=101))
    archive(m,cfg,2,'remote','vlan_fdb',t+1,None,status='unknown',body=json.dumps(r))
    base='/site-snmp-history?'+urlencode(dict(site='branch'));token=console.session()
    status,_,body=console.request('GET',base+'&'+urlencode(dict(view='graph',as_of=t+2)),token=token)
    assert status==200 and 'dynamic_fdb_zero_reported' in body and 'not measured' in body and 'proven zero in observed SNMP view' in body
    detail=base+'&'+urlencode(dict(generation=cfg['generation'],seq=2))
    status,_,body=console.request('GET',detail,token=token)
    assert status==200 and 'FDB IDs 7, 19' in body and 'not a full FDB empty proof' in body
    assert console.request('GET',detail,token=console.session('viewer'))[0]==403
