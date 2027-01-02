"""Documented vendor telemetry, bounded profile scope and receipt-local Unknown."""
import copy
import json
import time
from pathlib import Path
import pytest
from netconfig import site_snmp, snmp, site_snmp_quality as quality
from netconfig import site04_vendor_identity as vi
from netconfig.vendor_profiles import VendorProfileRegistry, load_profile_file, validate_profile, normalize
from netconfig.snmp_channels import channel_values, definition
from test_site_snmp_controller import setup, assignment, send, samples, result, facts
from test_site04_vendor_identity_projection import vendor_wire, configure
from test_web_ux import console, _device

PROFILE_DIR=Path(__file__).resolve().parents[1]/'usr/share/netconfig/snmp-profiles'
ARUBA=PROFILE_DIR/'aruba.arubaos-controller.json'
FORTI=PROFILE_DIR/'fortinet.fortigate.json'
A='1.3.6.1.4.1.14823.2.2.1.2.1'
F='1.3.6.1.4.1.12356.101.7.2'

def rows(values):
    return [dict(oid=k,value=v,ts=20) for k,v in values.items()]

def aruba():
    return load_profile_file(ARUBA)
def forti():
    return load_profile_file(FORTI)
def specs(p,values):
    return {(s['sensor_type'],s['resource']):s for s in normalize(p,rows(values),include_evidence=True)}

@pytest.mark.parametrize('oid,matched', [('1.3.6.1.4.1.14823.1.1.39',True),('1.3.6.1.4.1.14823.1.1.42',True),('1.3.6.1.4.1.14823.1.2.35',False),('1.3.6.1.4.1.47196.4.1.1.1.111',False),('1.3.6.1.4.1.14823.1.10.39',False),('1.3.6.1.4.1.14823.1.1.039',False)])
def test_aruba_identity_family(oid,matched):
    assert aruba().matches(oid)==matched

@pytest.mark.parametrize('scope',['1.3.6.1.4.1.9.9','1.3.6.1.2.1','1.3.6.1.4.1.14823','1.3.6.1.4.1.14823.02','1.3.6.1.4.1.14823.4294967296'])
def test_cross_enterprise_and_noncanonical_scope_refused(scope):
    p=json.loads(ARUBA.read_text());p['collection_prefixes']=[scope]
    with pytest.raises(ValueError):
        validate_profile(p)

@pytest.mark.parametrize('kind',['collections','metrics','tables','exclude'])
def test_declared_scope_bounds_all_fields(kind):
    p=json.loads(ARUBA.read_text());bad='1.3.6.1.4.1.14823.9.1'
    if kind=='collections':
        p[kind][0]['root']=bad
    elif kind=='metrics':
        p[kind][0]['oid']=bad
    elif kind=='tables':
        p[kind][0]['columns']['load']=bad
    else:
        p[kind]=[bad]
    with pytest.raises(ValueError):
        validate_profile(p)

def test_longest_actually_matching_prefix(tmp_path):
    raw=json.loads(ARUBA.read_text()); raw['id']='a.broad';raw['match']['sysobject_prefixes'].append('1.3.6.1.4.1.14823.9.99.99.99')
    other=copy.deepcopy(raw);other['id']='z.specific';other['match']['sysobject_prefixes']=['1.3.6.1.4.1.14823.1.1.39']
    reg=VendorProfileRegistry(tmp_path);reg.profiles={p['id']:validate_profile(p) for p in (raw,other)}
    assert reg.match('1.3.6.1.4.1.14823.1.1.39').id=='z.specific'

@pytest.mark.parametrize('value,expected',[('0','0'),('100','100'),('101',''),('-1',''),('2.5',''),('NaN','')])
def test_aruba_cpu_numeric_semantics(value,expected):
    s=specs(aruba(),{A+'.30.0':value})['vendor.aruba.cpu','']
    assert s['value']==expected and s['status']=='UNKNOWN'
    assert channel_values(s,definition(s))[0]['value']==(float(expected) if expected else None)

@pytest.mark.parametrize('suffix',['0','1','2147483647','1.2','2147483648'])
def test_aruba_processor_single_index(suffix):
    result=specs(aruba(),{A+'.13.1.3.'+suffix:'20'})
    assert bool(result)==(suffix in ('0','1','2147483647'))

@pytest.mark.parametrize('suffix',['1','7','0','1.2','2147483648'])
def test_fortigate_interface_index(suffix):
    result=specs(forti(),{F+'.1.1.4.'+suffix:'120'})
    assert bool(result)==(suffix in ('1','7'))
    if result:
        s=next(iter(result.values()));assert s['value']=='120' and s['unit']=='Kbps' and s['status']=='UNKNOWN'

def test_fortigate_vlan_and_independent_bandwidth():
    vals={F+'.1.1.1.7':'3',F+'.1.1.2.7':'9000',F+'.1.1.4.7':'0',F+'.2.1.1.7':'vlan30',F+'.2.1.2.7':'30',F+'.2.1.3.7':'port1'}
    s=specs(forti(),vals); assert len(s)==4
    assert s['vendor.fortigate.interface_measured_up','ifindex-7']['value']=='0'
    assert s['vendor.fortigate.vlan_id','ifindex-7']['value']=='30'
    assert 'vendor.fortigate.interface_measured_down' not in {k[0] for k in s}
    vals.pop(F+'.2.1.3.7');assert ('vendor.fortigate.vlan_id','ifindex-7') not in specs(forti(),vals)

def test_uncollected_excluded_duplicate_and_missing_dependencies():
    p=json.loads(ARUBA.read_text());p['exclude']=[A+'.31'];p['metrics'].append(dict(p['metrics'][0],id='foreign',oid=A+'.32.0',sensor_type='vendor.aruba.uncollected'))
    loaded=validate_profile(p)
    raw=rows({A+'.30.0':'20',A+'.31.0':'40',A+'.32.0':'3'})+rows({'.'+A+'.30.0':'21'})
    assert normalize(loaded,raw)==[]
    p=json.loads(FORTI.read_text());t=next(t for t in p['tables'] if t['id']=='hardware');t['sensors'][0]['required_fields']=[]
    assert not normalize(validate_profile(p),rows({'1.3.6.1.4.1.12356.101.4.3.2.1.2.7':'CPU Temp'}))

@pytest.mark.parametrize('reason',['reported_access_denied','no_response','timeout','empty_unproven','walk_values_returned'])
def test_omission_reason_only_from_exact_failed_root(reason):
    job={'roots':[{'root':A+'.30'},{'root':A+'.31'}]};d={'tables':{'vendor_root_01':'walk_values_returned','vendor_root_02':reason}}
    expected=reason if reason in ('reported_access_denied','no_response','timeout') else 'resource_not_observed'
    assert vi.omitted_measurement_reason(job,d,[A+'.31.0'],[A+'.30.0'])==expected
    assert vi.omitted_measurement_reason(job,d,[A+'.30.0',A+'.31.0'],[])=='resource_not_observed'

def test_site_aruba_assignment_projection_omission_and_retention(setup,monkeypatch):
    m,s,cfg=setup
    monkeypatch.setenv('NETCONFIG_SITE04_POSITIVE_VENDOR_IDENTITY','1')
    j=assignment(s,cfg); t=time.time()-25
    assert send(s,cfg,samples(j['system'],result('system',dict(facts(),sysobjectid='.1.3.6.1.4.1.14823.1.1.39')),t))=={'ack':1}
    j=assignment(s,cfg)['vendor']; assert len(j['roots'])==6 and sum(r['max_values'] for r in j['roots'])==69
    vendor_wire(monkeypatch,{A+'.30.0':'20',A+'.31.0':'40'})
    first=site_snmp.collect(j);assert first[0]['status']=='observed';assert send(s,cfg,samples(j,first,t+1,2))=={'ack':2}
    item=m.channels.for_device('sw','vendor.aruba.memory','');assert item['values']['value']==40
    assert m.channels.for_device('sw','vendor.aruba.cpu','')['values']['value']==20
    vendor_wire(monkeypatch,{A+'.30.0':'30'},{A+'.31':snmp.SNMPAccessError})
    second=site_snmp.collect(j);assert quality.decode(second[0]['detail'])['tables']['vendor_root_02']=='reported_access_denied'
    assert send(s,cfg,samples(j,second,t+2,3))=={'ack':3}
    item=m.channels.for_device('sw','vendor.aruba.memory',''); assert item['observed_at']==t+1
    assert m.snmp_channels.current('sw','vendor.aruba.memory','')['state']=='unknown'
    last=m.channels.history(item['id'])['samples'][-1];assert last['unknown_reason']=='reported_access_denied' and all(v is None for v in last['values'].values())
    assert m.channels.for_device('sw','vendor.aruba.cpu','')['observed_at']==t+2

def test_site_fortigate_extension_real_projection(setup,monkeypatch):
    m,s,cfg,j,t=configure(setup,monkeypatch);v=j['vendor']
    vendor_wire(monkeypatch,{F+'.1.1.4.7':'120',F+'.1.1.5.7':'0'})
    assert send(s,cfg,samples(v,site_snmp.collect(v),t+1,2))=={'ack':2}
    assert m.channels.for_device('sw','vendor.fortigate.interface_measured_up','ifindex-7')['values']['value']==120
    assert m.channels.for_device('sw','vendor.fortigate.interface_measured_down','ifindex-7')['values']['value']==0
    vendor_wire(monkeypatch,{F+'.1.1.4.7':'121'})
    assert send(s,cfg,samples(v,site_snmp.collect(v),t+2,3))=={'ack':3}
    assert m.snmp_channels.current('sw','vendor.fortigate.interface_measured_down','ifindex-7')['state']=='unknown'


@pytest.mark.parametrize('vendor,identity,data,labels',[
    ('aruba','1.3.6.1.4.1.14823.1.1.39',{A+'.30.0':'25',A+'.31.0':'40',A+'.28.0':'8.10'},('ArubaOS Mobility Controller','CPU usage','vendor.aruba.memory')),
    ('fortigate','1.3.6.1.4.1.12356.101.1',{F+'.1.1.4.7':'300',F+'.1.1.5.7':'400',F+'.1.1.1.7':'3'},('Measured upstream bandwidth','Measured downstream bandwidth','Reported interface VDOM index')),
])
def test_vendor_measurements_actual_http(console,monkeypatch,vendor,identity,data,labels):
    m=console.m;_device(m,'vendor-switch','192.0.2.88',device_type='network',snmp_version='v2c')
    m.inv.set_facts('vendor-switch',reachable=True,sysobjectid=identity)
    m.db.set_mib_values('vendor-switch',[dict(oid=k,value=v,name=k,mib_source='fixture') for k,v in data.items()],roots=2)
    m._refresh_sensors_and_bridge_events('vendor-switch')
    monkeypatch.setattr(snmp,'walk_subtree',lambda *a,**k:pytest.fail('GET must not poll'))
    status,_,body=console.request('GET','/snmp?device=vendor-switch',token=console.session())
    assert status==200 and all(label in body for label in labels)
    assert 'Unknown is not a healthy result' in body
    assert 'metric-vendor.fortigate.interface_vdom_index' not in body

def test_profile_column_named_value_is_a_required_dependency():
    p=json.loads(ARUBA.read_text()); t=p['tables'][0];t['columns']['value']=t['columns'].pop('load');t['sensors'][0].update(value_from='value',required_fields=[])
    loaded=validate_profile(p);s=normalize(loaded,rows({A+'.13.1.3.1':'20'}),include_evidence=True)[0]
    assert s['observed_at']==20 and s['required_evidence_oids']==(A+'.13.1.3.1',)
