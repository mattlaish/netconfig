"""SITE-04 positive vendor/identity receipts: synthetic SNMP, actual SQLite."""
import copy
import time
import pytest
from netconfig import site_snmp as site, site_snmp_controller as controller, site_snmp_quality as q, snmp, topology
from netconfig import site04_vendor_identity as vi
from test_site_snmp import job
from test_site_snmp_controller import setup, assignment, send, samples, result, facts, CPU

ROOTS=[{'root':'1.3.6.1.4.1.9','max_values':2},{'root':'1.3.6.1.4.1.10','max_values':2}]

def vendor_wire(monkeypatch, values, errors=None):
    def walk(host,root,**kwargs):
        if root in (errors or {}):
            raise errors[root]('fixture-secret-not-exported')
        return [(oid,str(v)) for oid,v in values.items() if oid==root or oid.startswith(root+'.')]
    monkeypatch.setattr(snmp,'walk_subtree',walk)

@pytest.mark.parametrize('error,state',[(None,'empty_unproven'),(snmp.SNMPAccessError,'reported_access_denied'),(snmp.SNMPNoResponse,'no_response'),(TimeoutError,'timeout')])
def test_vendor_completed_sibling_root_is_positive(monkeypatch,error,state):
    j=job('vendor',roots=ROOTS,positive_vendor_identity=True)
    vendor_wire(monkeypatch,{ROOTS[0]['root']+'.1':'17'}, {ROOTS[1]['root']:error} if error else {})
    rows=site.collect(j); r=rows[0]
    assert r['status']=='observed' and r['positive_only'] is True
    assert r['evidence']==[[ROOTS[0]['root']+'.1','17']]
    assert q.decode(r['detail'])['tables']=={'vendor_root_01':'walk_values_returned','vendor_root_02':state}
    assert 'fixture-secret' not in r['detail']
    assert site.validate_result(j,rows)==rows
    with pytest.raises(ValueError):
        site.validate_result(job('vendor',roots=ROOTS),rows)
    bad=copy.deepcopy(rows);bad[0]['detail']=''
    with pytest.raises(ValueError):
        site.validate_result(j,bad)
    bad=copy.deepcopy(rows);bad[0]['evidence'].append([ROOTS[1]['root']+'.1','19'])
    with pytest.raises(ValueError):
        site.validate_result(j,bad)

@pytest.mark.parametrize('error',[snmp.SNMPBudgetError,ValueError,RuntimeError])
def test_vendor_malformed_or_budget_failure_is_whole_unknown(monkeypatch,error):
    j=job('vendor',roots=ROOTS,positive_vendor_identity=True)
    vendor_wire(monkeypatch,{ROOTS[0]['root']+'.1':'17'},{ROOTS[1]['root']:error})
    r=site.collect(j)[0]; assert r['status']=='unknown' and 'evidence' not in r

def identity_wire(monkeypatch, *, missing_local=(), missing_columns=(), additional_chassis=False, serial='SN-1', mac='02:00:00:00:00:11', column_error=None):
    local={'chassis_id_subtype':4,'chassis_id':mac,'sys_name':'branch-sw','sys_cap_supported':'0x14','sys_cap_enabled':'0x14'}
    entity={'descr':'chassis','class':3,'name':'sw','serial':serial,'model':'model-1'}
    monkeypatch.setattr(snmp,'get_oids',lambda h,oids,**k:[(o,local[n]) for n,o in topology.LLDP_LOCAL_IDENTITY.items() if n not in missing_local])
    def walk(h,r,**kw):
        name=next(k for k,v in topology.ENTITY_COLUMNS.items() if v.lstrip('.')==r)
        if name==column_error:
            raise snmp.SNMPAccessError('fixture-secret')
        if name in missing_columns:
            return []
        return [(r+'.1',str(entity[name]))]+([(r+'.2',str(entity[name]))] if additional_chassis else [])
    monkeypatch.setattr(snmp,'walk_subtree',walk)

@pytest.mark.parametrize('kwargs', [dict(missing_local=('chassis_id',)),dict(missing_columns=('serial',)),dict(column_error='serial'),dict(additional_chassis=True),dict(mac='00:00:00:00:00:00')])
def test_identity_incomplete_or_ambiguous_not_coherent(monkeypatch,kwargs):
    j=job('identity',positive_vendor_identity=True)
    identity_wire(monkeypatch,**kwargs)
    rows=site.collect(j)
    assert rows[0]['status']=='observed' and rows[0]['positive_only'] is True
    assert vi.coherent_identity(rows[0]) is None
    assert site.validate_result(j,rows)==rows
    with pytest.raises(ValueError):
        site.validate_result(job('identity'),rows)

def test_identity_complete_and_typed_row_gaps(monkeypatch):
    j=job('identity',positive_vendor_identity=True)
    identity_wire(monkeypatch)
    r=site.collect(j)[0]
    assert vi.coherent_identity(r)['chassis_serial']=='SN-1'
    identity_wire(monkeypatch,missing_columns=('serial',))
    r=site.collect(j)[0]
    d=q.decode(r['detail']);assert ['entity_physical','1','partial_columns'] in d['resources']
    bad=copy.deepcopy(r);bad['detail']=''
    with pytest.raises(ValueError):
        site.validate_result(j,[bad])
    bad=copy.deepcopy(r);bad['evidence']['entity'][0][0]+='.2'
    with pytest.raises(ValueError):
        site.validate_result(j,[bad])

def configure(setup,monkeypatch):
    m,s,cfg=setup
    j=assignment(s,cfg);t=time.time()-30
    assert send(s,cfg,samples(j['system'],result('system',facts()),t))=={'ack':1}
    old=assignment(s,cfg)
    monkeypatch.setenv('NETCONFIG_SITE04_POSITIVE_VENDOR_IDENTITY','1')
    jobs=assignment(s,cfg)
    assert all(jobs[k]['positive_vendor_identity'] is True and jobs[k]['key']!=old[k]['key'] for k in ('vendor','identity'))
    assert jobs['system']==old['system']
    return m,s,cfg,jobs,t

def test_vendor_live_positive_retains_omitted_resources(setup,monkeypatch):
    m,s,cfg,j,t=configure(setup,monkeypatch);v=j['vendor']
    p=m.vendor_profiles.match(facts()['sysobjectid'])
    memory=next(metric['oid'] for metric in p.metrics if metric['sensor_type']=='vendor.fortigate.memory')
    vendor_wire(monkeypatch,{CPU:'90',memory:'70'})
    first=site.collect(v);assert first[0]['status']=='observed'
    assert send(s,cfg,samples(v,first,t+1,2))=={'ack':2}
    before={r['oid']:r for r in m.db.get_mib_values('sw')}
    assert set(before)=={CPU,memory}
    assert m.snmp_channels.current('sw','vendor.fortigate.memory','')['state']=='up'
    vendor_wire(monkeypatch,{CPU:'10'})
    second=site.collect(v);assert send(s,cfg,samples(v,second,t+2,3))=={'ack':3}
    after={r['oid']:r for r in m.db.get_mib_values('sw')}
    assert after[memory]==before[memory] and after[CPU]['ts']==t+2
    assert m.snmp_channels.current('sw','vendor.fortigate.cpu','')['state']=='up'
    assert m.snmp_channels.current('sw','vendor.fortigate.memory','')['state']=='unknown'
    item=m.channels.for_device('sw','vendor.fortigate.memory','')
    assert item['result_revision']==''
    last=m.channels.history(item['id'])['samples'][-1]
    assert last['observed_at']==t+2 and last['unknown_reason']=='resource_not_observed'
    assert {r['oid'] for r in controller.vendor_current_rows(m,'sw',list(after.values()))}=={CPU}
    detail=controller.topology_history_detail(m,'branch',cfg['generation'],3,all_categories=True)
    assert (memory,'not_observed_unknown') in detail['vendor_identity_resources']['entries']
    assert not m.snmp_channels.can_prune('sw')
    m.settings['optional_site_snmp']=False
    assert controller.vendor_current_rows(m,'sw',list(after.values()))==[]

def test_identity_partial_archive_preserves_canonical_and_fences_after_disable(setup,monkeypatch):
    m,s,cfg,j,t=configure(setup,monkeypatch);i=j['identity']
    identity_wire(monkeypatch)
    assert send(s,cfg,samples(i,site.collect(i),t+1,2))=={'ack':2}
    before=m.db.get_topology_device_identities('sw');assert before[0]['chassis_serial']=='SN-1'
    assert controller.current_topology_rows(m,before,'identity')==before
    identity_wire(monkeypatch,missing_columns=('serial',),mac='02:00:00:00:00:22')
    assert send(s,cfg,samples(i,site.collect(i),t+2,3))=={'ack':3}
    assert m.db.get_topology_device_identities('sw')==before
    assert controller.current_topology_rows(m,before,'identity')==[]
    detail=controller.topology_history_detail(m,'branch',cfg['generation'],3)
    assert detail['disposition']=='identity_resource_only'
    assert detail['vendor_identity_resources']['known_omitted']==1
    current=controller.current_identity_resources(m,detail)
    assert current['retained_unknown']==1
    retained=[r for r in current['entries'] if r['state']=='retained_unknown']
    assert retained[0]['value']=='SN-1' and retained[0]['observed_at']==t+1
    assert all(r['observed_at']==t+2 for r in current['entries'] if r['state']=='current_raw')
    identity_wire(monkeypatch,serial='SN-2',mac='02:00:00:00:00:22')
    assert send(s,cfg,samples(i,site.collect(i),t+3,4))=={'ack':4}
    assert m.db.get_topology_device_identities('sw')[0]['chassis_serial']=='SN-2'
    assert controller.current_identity_resources(m,detail) is None
    identity_wire(monkeypatch,missing_local=('chassis_id',))
    assert send(s,cfg,samples(i,site.collect(i),t+4,5))=={'ack':5}
    m.settings['optional_site_snmp']=False
    assert controller.current_topology_rows(m,m.db.get_topology_device_identities('sw'),'identity')==[]

def test_vendor_capacity_and_epoch_retirement(setup,monkeypatch):
    m,s,cfg,j,t=configure(setup,monkeypatch);v=j['vendor']
    vendor_wire(monkeypatch,{CPU:'50'})
    assert send(s,cfg,samples(v,site.collect(v),t+1,2))=={'ack':2}
    before=m.db.get_mib_values('sw')
    monkeypatch.setattr(vi,'CAPACITY',0)
    vendor_wire(monkeypatch,{CPU:'10'})
    assert send(s,cfg,samples(v,site.collect(v),t+2,3))=={'ack':3}
    assert m.db.get_mib_values('sw')==before
    assert controller.topology_history_detail(m,'branch',cfg['generation'],3,all_categories=True)['disposition']=='resource_capacity'
    assert controller.vendor_current_rows(m,'sw',before)==[]
    m.vault.set_secret('branch-snmp',community='new-fixture-community')
    assert assignment(s,cfg)['vendor']['key']!=v['key']

def test_positive_mode_rejects_unsupported_jobs():
    for target,flag in [('interfaces',True),('identity',False),('identity',1),('vendor',None)]:
        with pytest.raises(ValueError):
            site.validate_job(job(target,positive_vendor_identity=flag))


def test_history_replay_partial_identity_never_joins_chassis(setup,monkeypatch):
    from netconfig import historical_topology as history
    from test_historical_topology import archive
    import json
    m,s,cfg=setup;t=time.time()-100
    j=job('identity',positive_vendor_identity=True)
    identity_wire(monkeypatch)
    full=site.collect(j)
    identity_wire(monkeypatch,missing_columns=('serial',))
    partial=site.collect(j)
    archive(m,cfg,1,'historical-sw','identity',t,None,body=json.dumps(full))
    archive(m,cfg,2,'historical-sw','identity',t+10,None,body=json.dumps(partial))
    before=history.graph(m,'branch',t+1)['nodes'][0]
    assert before['identity']['chassis_serial']=='SN-1'
    after=history.graph(m,'branch',t+11)['nodes'][0]
    assert after['identity']=={} and after['observations']['identity']['state']=='unavailable'
    assert after['observations']['identity']['unknown_reason']!='coherent_receipt'


def test_duplicate_typed_mapping_and_oid_provenance(setup):
    from netconfig.vendor_profiles import normalize
    m,_,_=setup
    p=m.vendor_profiles.match(facts()['sysobjectid'])
    rows=[dict(oid=CPU,value='12',ts=1)]
    spec=normalize(p,rows,include_evidence=True)[0]
    assert spec['evidence_oids']==(CPU,)
    assert 'evidence_oids' not in normalize(p,rows)[0]
    assert vi.unique_specs([spec])==[spec]
    assert vi.unique_specs([spec,{**spec,'evidence_oids':('1.3.6.9',)}])==[]


from test_web_ux import console, _device


def test_raw_identity_history_admin_http(console,monkeypatch):
    from netconfig.site_collectors import Sites
    from urllib.parse import urlencode
    m=console.m;m.settings.update(optional_site_collectors=True,optional_site_snmp=True,snmp_poll_interval=60)
    m.vault.create('fixture-only-password',iters=1000);m.unlock_vault('fixture-only-password')
    m.vault.set_secret('branch-snmp',community='fixture-community')
    _device(m,'sw','192.0.2.1',snmp_version='v2c',snmp_ref='branch-snmp')
    s=Sites(m);cfg=s.configure('branch','Branch',['sw'],'tester');cfg['instance']='b'*32
    m,s,cfg,j,t=configure((m,s,cfg),monkeypatch);i=j['identity']
    identity_wire(monkeypatch,serial='<fixture>')
    send(s,cfg,samples(i,site.collect(i),t+1,2))
    identity_wire(monkeypatch,missing_columns=('serial',))
    send(s,cfg,samples(i,site.collect(i),t+2,3))
    path='/site-snmp-history?'+urlencode(dict(site='branch',generation=cfg['generation'],seq=3))
    status,headers,body=console.request('GET',path,token=console.session())
    assert status==200 and headers['Cache-Control']=='no-store'
    assert 'Current raw identity resources' in body and 'retained_unknown' in body
    assert '&lt;fixture&gt;' in body and '<fixture>' not in body
    assert console.request('GET',path,token=console.session('viewer'))[0]==403
