"""RFC 4293 conforming-agent index acquisition, synthetic wire and real SQLite.

The modern MIB's three INDEX objects are not-accessible. These fixtures omit
all index column values, while returning exact readable instance OIDs.
"""
import ipaddress
import time

import pytest

from netconfig import site04_disappearance as d, site04_neighbor_negative as n
from netconfig import site04_positive_network as p, site_snmp as site
from netconfig import site_snmp_quality as q, site04_durable_inventory as inv
from test_site04_disappearance import IP1, IP2, IP3, configure, ipvalues, spec, wire
from test_site04_neighbor_negative import enable, checkpoint
from test_site_snmp_controller import setup, send, samples


def readable(entries):
    return {oid: val for oid, val in ipvalues(entries).items()
            if not oid.startswith((d.IP_BASE+'2.', d.IP_BASE+'3.'))}


def index(entry):
    i, ip, *_ = entry
    a = ipaddress.ip_address(ip)
    return '.'.join([str(i), str(1 if a.version==4 else 2), str(len(a.packed)), *map(str,a.packed)])


@pytest.mark.parametrize('entry',[IP1,IP3])
def test_readable_only_modern_positive(monkeypatch,entry):
    j=spec('ip_neighbors')
    wire(monkeypatch,readable([entry]))
    r=site.collect(j)[0]
    assert r['status']=='observed' and r['positive_only']
    assert len(r['evidence'])==1 and r['evidence'][0]['ip']==entry[1]
    assert r['evidence'][0]['ifindex']==str(entry[0]) and r['evidence'][0]['source']=='ipNetToPhysicalTable'
    assert q.decode(r['detail'])['tables']=={'ip_net_to_physical':'walk_values_returned','ip_net_to_media':'not_collected'}
    assert not q.decode(r['detail']).get('resources')
    assert site.validate_result(j,[r])==[r]


@pytest.mark.parametrize('entry',[IP1,IP3])
def test_readable_only_unscoped_admission_and_invalidation(setup,monkeypatch,entry):
    m,s,cfg,jobs,t=configure(setup,monkeypatch); j=jobs['ip_neighbors']
    sibling=(9,entry[1],'020000000009',3)
    wire(monkeypatch,readable([entry,sibling]))
    first=site.collect(j); assert first[0]['status']=='observed'
    assert send(s,cfg,samples(j,first,t))=={'ack':1}
    before=m.db.get_ip_neighbors('sw'); assert len(before)==2
    calls=[]
    def check(oids,scalars,data):
        if oids[0].startswith(d.IP_BASE):
            calls.append(oids)
            assert oids==[d.IP_BASE+'6.'+index(entry)]
    wire(monkeypatch,readable([(*entry[:3],2)]),ticks=1200,exact_override=check)
    neg=site.collect(j); assert neg[0][d.FIELD]['scopes']==[index(entry)]
    assert len(calls)==2
    assert send(s,cfg,samples(j,neg,t+2,2))=={'ack':2}
    assert m.db.get_ip_neighbors('sw')==[r for r in before if r['ifindex']=='9']


@pytest.mark.parametrize('entry',[IP1,IP3])
def test_readable_only_mapped_history(setup,monkeypatch,entry):
    m,s,cfg,jobs=enable(setup,monkeypatch);j=jobs['ctx-red'];t=time.time()
    monkeypatch.setattr(inv.time,'time',lambda:t+10)
    wire(monkeypatch,readable([entry]),ticks=1000)
    first=site.collect(j); assert first[0]['status']=='observed' and first[0][n.FIELD]['invalid']==[]
    assert send(s,cfg,samples(j,first,t))=={'ack':1}
    calls=[]
    def check(oids,scalars,data):
        if oids[0].startswith(d.IP_BASE):
            calls.append(oids)
            assert oids==[d.IP_BASE+'4.'+index(entry),d.IP_BASE+'6.'+index(entry)]
    wire(monkeypatch,readable([(*entry[:3],2)]),ticks=1200,exact_override=check)
    neg=site.collect(j); assert len(calls)==2 and neg[0][n.FIELD]['invalid'][0]['index']==index(entry)
    assert send(s,cfg,samples(j,neg,t+2,2))=={'ack':2}
    resource=checkpoint(m,j)['resources'][0]
    assert resource['ip']==entry[1] and resource['latest_reason']=='explicit_invalidated_neighbor_mapping'
    assert resource['observed_at']==t
    assert not m.db.get_ip_neighbors('sw')  # mapped historical only


@pytest.mark.parametrize('mode',['wrong_oid','duplicate','missing_type','bool_type','valid_type','changed_type','changed_epoch','denied'])
def test_readable_only_negative_fail_closed(monkeypatch,mode):
    j=spec('ip_neighbors');calls=[];epochs=[]
    def override(oids,scalars,data):
        if d.ENGINE_ID in oids:
            epochs.append(1)
            if mode=='changed_epoch' and len(epochs)>1:
                return [(o,scalars[o] if o!=d.ENGINE_BOOTS else 99) for o in oids]
        if oids[0].startswith(d.IP_BASE):
            calls.append(1);oid=oids[0];val=data[oid]
            assert len(oids)==1 and oid==d.IP_BASE+'6.'+index(IP1)
            if mode=='wrong_oid':
                return [(oid.rsplit('.',1)[0]+'.255',val)]
            if mode=='duplicate':
                return [(oid,val),(oid,val)]
            if mode=='missing_type':
                return [(oid,None)]
            if mode=='bool_type':
                return [(oid,True)]
            if mode=='valid_type' or mode=='changed_type' and len(calls)>1:
                return [(oid,3)]
            if mode=='denied':
                from netconfig.snmp import SNMPAccessError
                raise SNMPAccessError('fixture')
    wire(monkeypatch,readable([(*IP1[:3],2)]),exact_override=override)
    r=site.collect(j)[0]
    assert r['status']=='unknown' and d.FIELD not in r


@pytest.mark.parametrize('conflict',['family','address'])
def test_conflicting_optional_index_cannot_authorize_negative(monkeypatch,conflict):
    j=spec('ip_neighbors');values=ipvalues([(*IP1[:3],2)])
    values[d.IP_BASE+('2.' if conflict=='family' else '3.')+index(IP1)]=2 if conflict=='family' else b'\xc0\x00\x02\xff'
    def no_exact(oids,scalars,data):
        assert not oids[0].startswith(d.IP_BASE), 'contradictory identity must not reach negative read'
    wire(monkeypatch,values,exact_override=no_exact)
    r=site.collect(j)[0];assert r['status']=='unknown' and d.FIELD not in r
    assert ['ip_net_to_physical',index(IP1),'missing_join'] in q.decode(r['detail'])['resources']


@pytest.mark.parametrize('bad',['0.1.4.192.0.2.10','01.1.4.192.0.2.10','2147483648.1.4.192.0.2.10',
    '1.2.4.192.0.2.10','1.1.5.192.0.2.10','1.1.4.192.0.2.256','1.1.4.0.0.0.0',
    '1.1.4.224.0.0.1','1.3.4.192.0.2.10','1.1.4.192.0.2.10.0','1.1.4.192.0.2.010'])
def test_malformed_index_rejected(bad):
    with pytest.raises(ValueError):
        p.modern_neighbor_index(bad)


@pytest.mark.parametrize('col',[4,6,7])
def test_missing_readable_column_not_full_coverage(monkeypatch,col):
    j=spec('ip_neighbors'); values=readable([IP1]);values.pop(d.IP_BASE+str(col)+'.'+index(IP1))
    wire(monkeypatch,values)
    r=site.collect(j)[0]; diag=q.decode(r['detail'])
    assert diag['tables']['ip_net_to_physical'] in {'partial_columns','invalid_or_incomplete'}
    assert not r.get(d.FIELD,{}).get('scopes')
