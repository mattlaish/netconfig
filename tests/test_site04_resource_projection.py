"""SITE-04 negotiated positive-only interface projection; local synthetic devices."""
import copy
import json
import time

import pytest

from netconfig import site_snmp as site, site_snmp_quality as q, snmp
from netconfig import site_snmp_controller as controller
from test_site04_resource_continuity import if_values, wire
from test_site_snmp import job, FACTS
from test_site_snmp_controller import setup, assignment, send, samples, result
from test_web_ux import console, _device


def configure(setup, monkeypatch):
    m,s,cfg=setup
    old=assignment(s,cfg)['interfaces']
    assert 'positive_interfaces' not in old
    monkeypatch.setenv('NETCONFIG_SITE04_POSITIVE_INTERFACES','1')
    jobs=assignment(s,cfg)
    assert jobs['interfaces']['positive_interfaces'] is True
    assert jobs['interfaces']['key'] != old['key']
    t=time.time()-30
    assert send(s,cfg,samples(jobs['system'],result('system',FACTS),t))=={'ack':1}
    return m,s,cfg,jobs['interfaces'],t


def poll(monkeypatch,j,rows):
    wire(monkeypatch,rows)
    return site.collect(j)


def saved(m):
    return {r['ifindex']:r for r in m.inv.get_interfaces('sw')}


@pytest.mark.parametrize('gap',['orphan','missing_counter','hidden'])
def test_independent_projection_and_freshness(setup,monkeypatch,gap):
    m,s,cfg,j,t=configure(setup,monkeypatch)
    good=poll(monkeypatch,j,{'1':if_values('1'),'2':if_values('2')})
    assert good[0]['positive_only'] is True
    assert send(s,cfg,samples(j,good,t+1,2))=={'ack':2}
    before=saved(m)
    rows={'1':if_values('1',count=300),'2':if_values('2',count=300)}
    if gap=='orphan':
        rows['2']={snmp.IF['name']:b'orphan'}
    elif gap=='missing_counter':
        del rows['2'][snmp.IF['in_octets']]
    else:
        del rows['2']
    partial=poll(monkeypatch,j,rows)
    assert partial[0]['status']=='observed' and partial[0]['positive_only'] is True
    assert [r['ifindex'] for r in partial[0]['evidence']]==['1']
    if gap!='hidden':
        assert q.decode(partial[0]['detail'])['reason']=='missing_identity'
    assert send(s,cfg,samples(j,partial,t+3,3))=={'ack':3}
    after=saved(m)
    assert after['1']['ts']==t+3 and after['1']['in_bps']==800
    assert after['2']==before['2']
    assert m.interface_channels.current('sw','interface.status','1')['state']=='up'
    assert m.interface_channels.current('sw','interface.status','2')['state']=='unknown'
    assert m.alert_lifecycle._sensor_current('interface.status|sw|1','sw',time.time())
    assert not m.alert_lifecycle._sensor_current('interface.status|sw|2','sw',time.time())
    assert {r['ifindex'] for r in controller.current_topology_rows(m,m.db.get_topology_interfaces('sw'),'interfaces')}=={'1'}
    assert len(m.db.get_topology_interfaces('sw'))==2
    history=m.channels.history(m.channels.for_device('sw','interface.status','2')['id'])['samples']
    omission=next(x for x in history if x['observed_at']==t+3)
    assert omission['unknown_reason']=={'orphan':'orphan_ifx','missing_counter':'mixed_resource_coverage','hidden':'resource_not_observed'}[gap] and all(v is None for v in omission['values'].values())
    if gap!='hidden':
        d=controller.topology_history_detail(m,'branch',cfg['generation'],3)
        assert d['resource_coverage']['entries']
    again=poll(monkeypatch,j,{'1':if_values('1',count=500),'2':if_values('2',count=500)})
    assert send(s,cfg,samples(j,again,t+5,4))=={'ack':4}
    assert saved(m)['1']['in_bps']==800 and saved(m)['2']['in_bps'] is None
    # Omission never makes an old site row central when the feature is disabled.
    partial=poll(monkeypatch,j,{'1':if_values('1',count=700)})
    assert send(s,cfg,samples(j,partial,t+7,5))=={'ack':5}
    m.settings['optional_site_snmp']=False
    assert not controller.current_topology_rows(m,m.db.get_topology_interfaces('sw'),'interfaces')
    assert controller.observation_source(m,m.inv.get('sw'),'interfaces',t+5) is None


def test_mode_is_explicit_and_bound_to_assignment(monkeypatch):
    j=job('interfaces',positive_interfaces=True)
    r=poll(monkeypatch,j,{'1':if_values('1')})
    assert site.validate_result(j,r)==r
    with pytest.raises(ValueError):
        site.validate_result(job('interfaces'),r)
    bad=copy.deepcopy(r);del bad[0]['positive_only']
    with pytest.raises(ValueError):
        site.validate_result(j,bad)
    bad=copy.deepcopy(r);bad[0]['positive_only']=1
    with pytest.raises(ValueError):
        site.validate_result(j,bad)
    bad=copy.deepcopy(r);del bad[0]['evidence'][0]['in_octets']
    with pytest.raises(ValueError):
        site.validate_result(j,bad)
    with pytest.raises(ValueError):
        site.validate_job(job('lldp',positive_interfaces=True))
    with pytest.raises(ValueError):
        site.validate_job(job('interfaces',positive_interfaces=False))


def test_critical_hint_cannot_grant_positive_authority(monkeypatch):
    j=job('interfaces',positive_interfaces=True)
    r=poll(monkeypatch,j,{'1':if_values('1'),'2':{snmp.IF['name']:b'orphan'}})
    bad=copy.deepcopy(r)
    bad[0]['detail']=q.encode_resources('missing_identity',{'if_table':'walk_values_returned','ifx_table':'invalid_or_incomplete'},[['ifx_table','1','orphan_ifx']],False)
    with pytest.raises(ValueError):
        site.validate_result(j,bad)


def test_all_invalid_and_transport_failure_do_not_become_positive(monkeypatch):
    j=job('interfaces',positive_interfaces=True)
    r=poll(monkeypatch,j,{'1':{snmp.IF['name']:b'orphan'}})
    assert r[0]['status']=='unknown' and 'positive_only' not in r[0]
    assert 'evidence' not in r[0]
    def fail(*a,**kw):
        raise TimeoutError('fixture-secret')
    monkeypatch.setattr(snmp,'getnext_v2c',fail)
    r=site.collect(j)
    assert r[0]['status']=='unknown' and 'evidence' not in r[0] and 'fixture-secret' not in json.dumps(r)


def test_explicit_zero_still_clears_and_unproved_empty_does_not(setup,monkeypatch):
    m,s,cfg,j,t=configure(setup,monkeypatch)
    assert send(s,cfg,samples(j,poll(monkeypatch,j,{'1':if_values('1')}),t+1,2))=={'ack':2}
    wire(monkeypatch,{})
    monkeypatch.setattr(snmp,'get_oids',lambda h,o,**k:[])
    unknown=site.collect(j);assert unknown[0]['status']=='unknown'
    assert send(s,cfg,samples(j,unknown,t+3,3))=={'ack':3}
    assert len(saved(m))==1
    monkeypatch.setattr(snmp,'get_oids',lambda h,o,**k:[(o[0],0),(o[1],6000)])
    zero=site.collect(j);assert zero[0]['status']=='observed' and not zero[0]['evidence'] and 'positive_only' not in zero[0]
    assert send(s,cfg,samples(j,zero,t+5,4))=={'ack':4}
    assert not saved(m) and not m.db.get_topology_interfaces('sw')
    assert controller.current_interface_zero(m,'sw')
    m.settings['optional_site_snmp']=False
    assert not controller.current_interface_zero(m,'sw')


def test_late_partial_only_records_history(setup,monkeypatch):
    m,s,cfg,j,t=configure(setup,monkeypatch)
    first=poll(monkeypatch,j,{'1':if_values('1'),'2':if_values('2')})
    assert send(s,cfg,samples(j,first,t+10,2))=={'ack':2}
    before=saved(m)
    older=t-600
    assert send(s,cfg,samples(j,first,older,3))=={'ack':3}
    partial=poll(monkeypatch,j,{'1':if_values('1',count=300)})
    assert send(s,cfg,samples(j,partial,older+10,4))=={'ack':4}
    assert saved(m)==before
    history=m.channels.history(m.channels.for_device('sw','interface.status','2')['id'])['samples']
    assert next(x for x in history if x['observed_at']==older+10)['unknown_reason']=='resource_not_observed'


def test_credential_rotation_fences_positive_result(setup,monkeypatch):
    m,s,cfg,j,t=configure(setup,monkeypatch)
    first=poll(monkeypatch,j,{'1':if_values('1'),'2':if_values('2')})
    assert send(s,cfg,samples(j,first,t+1,2))=={'ack':2}
    before=saved(m)
    m.vault.set_secret('branch-snmp',community='changed-fixture-community')
    assert assignment(s,cfg)['interfaces']['key']!=j['key']
    partial=poll(monkeypatch,j,{'1':if_values('1',count=300)})
    assert send(s,cfg,samples(j,partial,t+3,3))=={'ack':3}
    assert saved(m)==before
    assert not controller.current_topology_rows(m,m.db.get_topology_interfaces('sw'),'interfaces')


def test_historical_graph_labels_positive_count_not_total(setup,monkeypatch):
    from netconfig import historical_topology
    m,s,cfg,j,t=configure(setup,monkeypatch)
    first=poll(monkeypatch,j,{'1':if_values('1'),'2':if_values('2')})
    assert send(s,cfg,samples(j,first,t+1,2))=={'ack':2}
    partial=poll(monkeypatch,j,{'1':if_values('1'),'2':{snmp.IF['name']:b'orphan'}})
    assert send(s,cfg,samples(j,partial,t+3,3))=={'ack':3}
    # Historical reads do not require today's environment flag.
    monkeypatch.delenv('NETCONFIG_SITE04_POSITIVE_INTERFACES')
    data=historical_topology.graph(m,'branch',t+4)
    obs=next(n['observations']['interfaces'] for n in data['nodes'] if n['device']=='sw')
    assert obs['state']=='observed' and obs['count']==1
    assert obs['coverage_scope']=='positive_resources_only' and obs['count_scope']=='returned_validated_resources'
    assert 'empty_scope' not in obs and obs['table_coverage']['ifx_table']=='invalid_or_incomplete'


def test_archive_loss_restarts_rate_baseline(setup,monkeypatch):
    m,s,cfg,j,t=configure(setup,monkeypatch)
    assert send(s,cfg,samples(j,poll(monkeypatch,j,{'1':if_values('1')}),t+1,2))=={'ack':2}
    m.db.conn.execute("DELETE FROM site_snmp_history WHERE category='interfaces'");m.db.conn.commit()
    assert send(s,cfg,samples(j,poll(monkeypatch,j,{'1':if_values('1',count=300)}),t+3,3))=={'ack':3}
    assert saved(m)['1']['in_bps'] is None


def test_retained_capacity_refuses_without_partial_write(setup,monkeypatch):
    m,s,cfg,j,t=configure(setup,monkeypatch)
    assert send(s,cfg,samples(j,poll(monkeypatch,j,{'1':if_values('1')}),t+1,2))=={'ack':2}
    before=saved(m)
    m.db.set_topology_interfaces('sw',[{'ifindex':str(i)} for i in range(1,4097)],observed_at=t+1)
    assert send(s,cfg,samples(j,poll(monkeypatch,j,{'4097':if_values('4097')}),t+3,3))=={'ack':3}
    assert saved(m)==before and len(m.db.get_topology_interfaces('sw'))==4096
    assert not controller.current_topology_rows(m,m.db.get_topology_interfaces('sw'),'interfaces')
    assert controller.topology_history_detail(m,'branch',cfg['generation'],3)['disposition']=='resource_capacity'
    # Explicit fixture cleanup simulates removal of synthetic rows, not runtime eviction.
    m.db.conn.execute("DELETE FROM topology_interface_identity WHERE device='sw' AND ifindex<>'1'");m.db.conn.commit()
    assert send(s,cfg,samples(j,poll(monkeypatch,j,{'1':if_values('1',count=500)}),t+5,4))=={'ack':4}
    assert saved(m)['1']['in_bps'] is None


def test_atomic_failure_retains_pending_and_rolls_back(setup,monkeypatch):
    m,s,cfg,j,t=configure(setup,monkeypatch)
    first=poll(monkeypatch,j,{'1':if_values('1'),'2':if_values('2')})
    assert send(s,cfg,samples(j,first,t+1,2))=={'ack':2}
    before=saved(m)
    original=m.db.set_topology_interfaces
    def fail(*args,**kwargs):
        raise RuntimeError('fixture projection fault')
    monkeypatch.setattr(m.db,'set_topology_interfaces',fail)
    partial=poll(monkeypatch,j,{'1':if_values('1',count=300)})
    # Ingest is a durable ACK; projection failure does not silently lose the receipt.
    try:
        send(s,cfg,samples(j,partial,t+3,3))
    except RuntimeError:
        pass
    assert saved(m)==before
    assert m.db.conn.execute("SELECT COUNT(*) AS n FROM site_snmp_pending WHERE seq=3").fetchone()['n']==1
    monkeypatch.setattr(m.db,'set_topology_interfaces',original)
    controller.project(m,'branch')
    assert saved(m)['1']['ts']==t+3 and saved(m)['2']==before['2']
    assert m.db.conn.execute("SELECT COUNT(*) AS n FROM site_snmp_pending WHERE seq=3").fetchone()['n']==0


def test_positive_rejects_failed_table_and_legacy_detail(monkeypatch):
    j=job('interfaces',positive_interfaces=True)
    r=poll(monkeypatch,j,{'1':if_values('1')})
    for detail in ('legacy claim',q.encode_tables('partial_coverage',{'if_table':'timeout','ifx_table':'walk_values_returned'}),q.encode_tables('partial_coverage',{'if_table':'partial_columns'})):
        bad=copy.deepcopy(r);bad[0]['detail']=detail
        with pytest.raises(ValueError):
            site.validate_result(j,bad)




def test_web_and_cli_distinguish_retained_unknown(console,monkeypatch,capsys):
    from netconfig.site_collectors import Sites
    from netconfig.cli import cmd_snmp
    from types import SimpleNamespace
    from urllib.parse import urlencode
    m=console.m
    m.settings.update(optional_site_collectors=True,optional_site_snmp=True,snmp_poll_interval=60)
    m.vault.create('fixture-only-password',iters=1000);m.unlock_vault('fixture-only-password')
    m.vault.set_secret('branch-snmp',community='fixture-community')
    _device(m,'sw','192.0.2.1',snmp_version='v2c',snmp_ref='branch-snmp')
    s=Sites(m);cfg=s.configure('branch','Branch',['sw'],'tester');cfg['instance']='b'*32
    m,s,cfg,j,t=configure((m,s,cfg),monkeypatch)
    assert send(s,cfg,samples(j,poll(monkeypatch,j,{'1':if_values('1'),'2':if_values('2')}),t+1,2))=={'ack':2}
    assert send(s,cfg,samples(j,poll(monkeypatch,j,{'1':if_values('1',count=300)}),t+3,3))=={'ack':3}
    token=console.session()
    code,_,body=console.request('GET','/snmp?device=sw',token=token)
    assert code==200 and 'Unknown · retained last observation (not current)' in body
    code,_,body=console.request('GET','/snmp',token=token)
    assert code==200 and '1/1 observed up' in body and '1 retained Unknown' in body
    path='/site-snmp-history?'+urlencode(dict(site='branch',generation=cfg['generation'],seq=3))
    code,_,body=console.request('GET',path,token=token)
    assert code==200 and 'Positive-only interface evidence' in body
    assert console.request('GET',path,token=console.session('viewer'))[0]==403
    cmd_snmp(m,SimpleNamespace(action='stats',name='sw'))
    assert 'Unknown (retained observation)' in capsys.readouterr().out
