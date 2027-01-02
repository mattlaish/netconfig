"""Actual policy application, passive review and bounded discovery enrollment."""
import re
import time
import pytest
from test_web_ux import console as console_fixture, _device
from test_monitor_schedule import schedule
from test_optional_templates import setup as template_setup
from netconfig import monitor_inheritance as policy, manual_discovery as discovery, icmp
from netconfig.device_templates import DeviceTemplates
console=console_fixture


def setup(console):
    m=console.m
    m.settings.update(optional_policy_inheritance=True,monitor_poll_interval=60)
    for name in ('a','b'):
        _device(m,name,'192.0.2.'+str(1 if name=='a' else 2),device_type='system',monitor_ports='tcp/25')
    for group in ('root','leaf','other'):
        m.inv.add_group(group)
    m.inv.set_group_members('leaf',['a','b'])
    m.inv.set_group_members('other',['a'])
    return m


def apply(m,kind,name,parent='',seconds=None):
    return policy.apply(m,policy.preview(m,kind,name,parent,seconds),'tester')


def test_inheritance_nearest_selected_parent_and_override(console):
    m=setup(console)
    apply(m,'group','root',seconds=120)
    apply(m,'group','leaf','root')
    apply(m,'group','other',seconds=10)
    apply(m,'device','a','leaf')
    assert policy.effective(m,'a')=={'seconds':120,'source':'group:root'}
    assert policy.effective(m,'b')['seconds']==60
    apply(m,'group','leaf','root',30)
    assert policy.effective(m,'a')['seconds']==30
    apply(m,'device','a','leaf',90)
    assert policy.effective_map(m)['a']==policy.effective(m,'a')=={'seconds':90,'source':'device:a'}
    apply(m,'device','a')
    assert policy.effective(m,'a')['seconds']==60


def test_cycle_and_membership_refused(console):
    m=setup(console)
    apply(m,'group','leaf','root')
    with pytest.raises(ValueError,match='cycle'):
        policy.preview(m,'group','root','leaf')
    with pytest.raises(ValueError,match='membership'):
        policy.preview(m,'device','b','other')
    apply(m,'device','a','leaf')
    with pytest.raises(ValueError,match='Detach'):
        m.inv.set_group_members('leaf',['b'])
    with pytest.raises(ValueError,match='Detach'):
        m.inv.delete_group('root')
    m.inv.add_group('leaf','changed')
    assert m.db.conn.execute('SELECT parent_name FROM monitor_group_policies WHERE name=?',('leaf',)).fetchone()[0]=='root'


def test_preview_refuses_changed_inventory_and_global_policy(console):
    m=setup(console)
    p=policy.preview(m,'device','a','leaf',120)
    m.settings['monitor_poll_interval']=70
    with pytest.raises(ValueError,match='changed'):
        policy.apply(m,p,'tester')
    p=policy.preview(m,'device','a','leaf',120)
    m.inv.add_group('new')
    with pytest.raises(ValueError,match='changed'):
        policy.apply(m,p,'tester')


def test_global_off_and_dormant_preview(console):
    m=setup(console);m.settings['monitor_poll_interval']=0
    p=apply(m,'device','a','leaf',30)
    assert p['changes'][0]['dormant'] is True
    assert policy.effective(m,'a')['seconds']==0
    assert policy.effective_map(m)['a']['seconds']==0
    m.settings['monitor_poll_interval']=60
    assert policy.effective(m,'a')['seconds']==30
    m.settings['optional_policy_inheritance']=False
    assert policy.effective(m,'a')['seconds']==60 and not policy.effective_map(m)


def test_scheduler_consumes_effective_interval(console):
    m=setup(console);apply(m,'device','a','leaf',120)
    s,clock=schedule(console)
    try:
        s.tick()
        assert sorted(s.due.values())==[60,120]
        apply(m,'device','a','leaf',180)
        clock[0]=1;s.tick()
        assert sorted(s.due.values())==[60,180]
        m.settings['monitor_poll_interval']=0;s.tick()
        assert not s.due and not s.active
    finally:
        s.close()


def test_rename_retains_selected_policy(console):
    m=setup(console);apply(m,'device','a','leaf',30)
    m.inv.rename('a','renamed')
    assert policy.effective(m,'renamed')['seconds']==30
    assert not m.db.conn.execute('SELECT 1 FROM monitor_device_policies WHERE device=?',('a',)).fetchone()


def test_http_policy_preview_apply_and_replay(console):
    m=setup(console);admin=console.session()
    p={'csrf':'ux-csrf','action':'preview','kind':'device','name':'a','parent':'leaf','seconds':'30'}
    assert console.request('POST','/monitor-inheritance',p,token=console.session('viewer'))[0]==403
    assert console.request('POST','/monitor-inheritance',{**p,'csrf':'bad'},token=admin)[0]==403
    code,_,body=console.request('POST','/monitor-inheritance',p,token=admin)
    assert code==200 and 'Review policy edit' in body and policy.effective(m,'a')['seconds']==60
    token=re.search(r'name=token value="([^"]+)"',body)[1]
    request={'csrf':'ux-csrf','action':'apply','token':token}
    assert 'Reviewed interval policy applied' in console.request('POST','/monitor-inheritance',request,token=admin)[2]
    assert policy.effective(m,'a')['seconds']==30
    assert 'Preview the policy again' in console.request('POST','/monitor-inheritance',request,token=admin)[2]


@pytest.mark.parametrize('scope',['example.com','192.0.2.1/28','192.0.2.0/24','::1','127.0.0.1','224.0.0.1','169.254.1.1','0.0.0.0'])
def test_scope_rejects_unsupported_addresses(scope):
    with pytest.raises(ValueError):
        discovery.plan([scope],[])


def test_scope_dedup_exclusions():
    assert discovery.plan(['192.0.2.0/29','192.0.2.2'],['192.0.2.1','192.0.2.4/31'])['hosts']==['192.0.2.2','192.0.2.3','192.0.2.6']


def discovery_setup(console,monkeypatch):
    m=console.m;m.settings.update(optional_discovery_enrollment=True,optional_icmp_checks=True)
    seen=[]
    def check(host,**kw):
        seen.append((host,kw))
        return icmp.parse_output('1 packets transmitted, 1 received\nrtt min/avg/max/mdev = 1/1/1/0 ms',0,1)
    monkeypatch.setattr(icmp,'check',check);monkeypatch.setattr(discovery,'MIN_START_GAP',0)
    return m,seen


def test_scan_review_no_automatic_enrollment(console,monkeypatch):
    m,seen=discovery_setup(console,monkeypatch)
    _device(m,'managed','192.0.2.1')
    plan=discovery.plan(['192.0.2.0/30'],[])
    ident=discovery.scan(m,plan,'tester')
    assert seen==[('192.0.2.2',{'count':1,'timeout_limit':1,'timeout_ms':500})]
    run=discovery.runs(m)[0]
    assert run['state']=='PENDING_REVIEW' and [r['state'] for r in run['results']]==['ALREADY_MANAGED','RESPONDED']
    assert len(m.inv.all())==1
    discovery.review(m,ident,'tester')
    assert discovery.runs(m)[0]['state']=='REVIEWED'
    with pytest.raises(ValueError):
        discovery.review(m,ident,'tester')


def test_interrupted_probe_keeps_completed_evidence(console,monkeypatch):
    m,seen=discovery_setup(console,monkeypatch)
    original=icmp.check
    def check(host,**kw):
        if seen:
            raise RuntimeError('fixture fault')
        return original(host,**kw)
    monkeypatch.setattr(icmp,'check',check)
    discovery.scan(m,discovery.plan(['192.0.2.0/30'],[]),'tester')
    run=discovery.runs(m)[0]
    assert run['state']=='INTERRUPTED' and len(run['results'])==1 and not m.inv.all()


def test_http_discovery_preview_passive_role_csrf_and_one_use(console,monkeypatch):
    m,seen=discovery_setup(console,monkeypatch);admin=console.session()
    assert console.request('GET','/discovery',token=admin)[0]==200 and not seen
    p={'csrf':'ux-csrf','action':'preview','scopes':'192.0.2.2'}
    assert console.request('POST','/discovery-action',p,token=console.session('viewer'))[0]==403
    assert console.request('POST','/discovery-action',{**p,'csrf':'bad'},token=admin)[0]==403
    code,_,body=console.request('POST','/discovery-action',p,token=admin)
    assert code==200 and not seen
    token=re.search(r'name=token value="([^"]+)"',body)[1]
    request={'csrf':'ux-csrf','action':'scan','token':token}
    assert console.request('POST','/discovery-action',request,token=admin)[0]==200 and len(seen)==1
    assert console.request('POST','/discovery-action',request,token=admin)[0]==400 and len(seen)==1


def test_discovery_requires_feature_and_exact_plan(console,monkeypatch):
    m,seen=discovery_setup(console,monkeypatch);p=discovery.plan(['192.0.2.1'],[])
    p['hosts']=['192.0.2.2']
    with pytest.raises(ValueError,match='changed'):
        discovery.scan(m,p,'tester')
    m.settings['optional_icmp_checks']=False
    with pytest.raises(ValueError,match='off'):
        discovery.scan(m,discovery.plan(['192.0.2.1'],[]),'tester')
    assert not seen


def test_template_duplicate_identity_and_atomic_rollback(console,monkeypatch):
    s=template_setup(console)
    p=s.preview('web','name,host\na,OLD.EXAMPLE.\nb,new.example\nc,NEW.EXAMPLE')
    assert p['rows'][0]['errors'] and p['rows'][2]['errors']
    p=s.preview('web','name,host\na,192.0.2.1\nb,192.0.2.2')
    orig=console.m.inv.upsert
    def upsert(**kw):
        if kw['name']=='b':
            raise RuntimeError('injected')
        return orig(**kw)
    monkeypatch.setattr(console.m.inv,'upsert',upsert)
    with pytest.raises(ValueError,match='no reviewed'):
        s.apply(p,'tester')
    assert not console.m.inv.get('a') and not console.m.inv.get('b')


def test_reviewed_discovery_template_binding_and_stale_refusal(console,monkeypatch):
    m,seen=discovery_setup(console,monkeypatch);s=template_setup(console)
    ident=discovery.scan(m,discovery.plan(['192.0.2.2'],[]),'tester')
    p=s.preview('web','name,host\nnew,192.0.2.2')
    with pytest.raises(ValueError,match='Review'):
        discovery.validate_template_rows(m,ident,p['rows'])
    discovery.review(m,ident,'tester')
    discovery.validate_template_rows(m,ident,p['rows']);p['discovery_run_id']=ident
    wrong=s.preview('web','name,host\nwrong,192.0.2.3')
    with pytest.raises(ValueError,match='unreviewed'):
        discovery.validate_template_rows(m,ident,wrong['rows'])
    m.settings['optional_icmp_checks']=False
    with pytest.raises(ValueError,match='off'):
        s.apply(p,'tester')
    m.settings['optional_icmp_checks']=True
    assert s.apply(p,'tester')['saved']==['new']


def test_site_service_cadence_is_not_inherited(console):
    from netconfig.site_collectors import Sites
    m=setup(console);apply(m,'device','a','leaf',30)
    m.settings['optional_site_collectors']=True
    Sites(m).configure('remote','Remote',['a'],'tester')
    assert policy.effective(m,'a')=={'seconds':60,'source':'site-managed (not inherited)'}
    assert policy.effective_map(m)['a']==policy.effective(m,'a')


def test_conflicting_arp_witnesses_refuse_candidate(console,monkeypatch):
    m,seen=discovery_setup(console,monkeypatch);s=template_setup(console)
    _device(m,'r1','192.0.2.10',snmp_version='v2c');_device(m,'r2','192.0.2.11',snmp_version='v2c')
    for name,mac in [('r1','00:11:22:33:44:55'),('r2','00:11:22:33:44:66')]:
        m.inv.set_facts(name,reachable=True,sysobjectid='1.3.6.1.4.1.9')
        m.db.set_arp(name,[{'ip':'192.0.2.2','mac':mac,'ifindex':'1'}])
    ident=discovery.scan(m,discovery.plan(['192.0.2.2'],[]),'tester')
    r=discovery.runs(m)[0]['results'][0]
    assert r['hints']['conflict'] and len(r['hints']['arp'])==2
    discovery.review(m,ident,'tester')
    p=s.preview('web','name,host\nnew,192.0.2.2')
    with pytest.raises(ValueError,match='conflicting'):
        discovery.validate_template_rows(m,ident,p['rows'])
