"""Negotiated LLDP cache counters, not per-neighbor negative authority."""
import copy
import time
import pytest
from netconfig import site04_adjacency as a, site_snmp as site, snmp
from netconfig import site_snmp_controller as ctrl
from test_site04_adjacency import assigned, report, IDENT
from test_site_snmp_controller import setup, assignment, send, samples
from test_web_ux import console, _device


def values(**changes):
    return dict(last_change_ticks=50,inserts=10,deletes=2,drops=1,ageouts=2) | changes


def envelope(entries=((1,1,'remote'),), up=100, **changes):
    r=report('lldp',entries,up=up)
    r[a.FIELD][a.STATS_FIELD]={'before':values(**changes),'after':values(**changes)}
    return r


def enabled_job():
    return dict(assigned('lldp'), **{a.STATS_FLAG:True})


@pytest.mark.parametrize('case',['unassigned','missing','cdp','bool','negative','overflow','future_change','mismatch','extra','missing_scalar','bad_shape'])
def test_statistics_contract(case):
    j=enabled_job();r=envelope();p=r[a.FIELD][a.STATS_FIELD]
    if case=='unassigned':
        j.pop(a.STATS_FLAG)
    elif case=='missing':
        r[a.FIELD].pop(a.STATS_FIELD)
    elif case=='cdp':
        j=assigned('cdp');j[a.STATS_FLAG]=True;r=report('cdp');r[a.FIELD][a.STATS_FIELD]=p
    elif case=='bool':
        p['before']['drops']=True
    elif case=='negative':
        p['after']['drops']=-1
    elif case=='overflow':
        p['after']['drops']=2**32
    elif case=='future_change':
        p['before']['last_change_ticks']=101
    elif case=='mismatch':
        p['after']['inserts']+=1
    elif case=='extra':
        p['after']['extra']=0
    elif case=='missing_scalar':
        p['before'].pop('deletes')
    elif case=='bad_shape':
        r[a.FIELD][a.STATS_FIELD]=[]
    with pytest.raises(ValueError):
        site.validate_job(j);site.validate_result(j,[r])


@pytest.mark.parametrize('mode',['stable','empty','changed','denied','missing','reboot'])
def test_collect_stats_bracket(monkeypatch,mode):
    expected=envelope(() if mode=='empty' else ((1,1,'remote'),))
    p=expected[a.FIELD];base={k:v for k,v in expected.items() if k!=a.FIELD};calls=[];epochs=[]
    def epoch(*args):
        epochs.append(1)
        return (dict(IDENT,boots=2) if mode=='reboot' and len(epochs)>1 else IDENT,100+len(epochs)-1)
    def exact(host,oids,kwargs):
        if oids!=list(a.STATS_OIDS.values()):
            assert all(x.startswith(a.PORT_AGEOUT_ROOT+'.') for x in oids)
            return [None]*len(oids)
        calls.append(1)
        if mode=='denied':
            raise snmp.SNMPAccessError('fixture')
        v=list(values().values())
        if mode=='missing':
            v[2]=None
        if mode=='changed' and len(calls)>1:
            v[1]+=1
        return v
    monkeypatch.setattr(a.identity,'identity_sample',epoch)
    monkeypatch.setattr(a.identity,'_exact_get',exact)
    monkeypatch.setattr(a,'_sample',lambda *args:({k:p[k] for k in ('raw','ports','local')},p['boundaries'][:2]))
    rows=a.collect(enabled_job(),lambda *args:[copy.deepcopy(base)])
    assert (a.FIELD in rows[0])==(mode in {'stable','empty'})
    if mode in {'stable','empty'}:
        assert rows==[expected] and len(calls)==2
    else:
        assert rows==[base]


def configure(m,monkeypatch):
    m.vault.set_secret('branch-snmp',snmp_user='fixture',snmp_auth_proto='sha256',snmp_auth_pass='fixture-auth')
    m.inv.upsert(name='sw',snmp_version='v3')
    for flag in ('NETCONFIG_SITE04_POSITIVE_NETWORK_RESOURCES',a.ENV,a.STATS_ENV):
        monkeypatch.setenv(flag,'1')


@pytest.mark.parametrize('mode',['increase','unchanged','reset','epoch','local','unknown_gap'])
def test_admission_and_history(setup,monkeypatch,mode):
    m,s,cfg=setup;configure(m,monkeypatch)
    assert 'lldp' not in assignment(s,cfg,allow_adjacency_lifecycle=True)
    j=assignment(s,cfg,allow_adjacency_lifecycle=True,allow_lldp_cache_stats=True)['lldp']
    assert j[a.STATS_FLAG] is True
    t=time.time()-20
    assert send(s,cfg,samples(j,[envelope()],t))['ack']==1
    original=m.db.get_neighbors('sw'); assert original
    r=envelope((),up=110,last_change_ticks=105,inserts=11,deletes=3,drops=1,ageouts=3)
    if mode=='unchanged':
        r=envelope((),up=110)
    if mode=='reset':
        r=envelope((),up=110,inserts=1)
    if mode=='epoch':
        r[a.FIELD]['identity']['boots']=2
    if mode=='local':
        r[a.FIELD]['local'][1]='6e6577'
    seq=2
    if mode=='unknown_gap':
        assert send(s,cfg,samples(j,site.unknown('lldp',reason='timeout'),t+1,2))['ack']==2
        seq=3
    assert send(s,cfg,samples(j,[r],t+seq,seq))['ack']==seq
    detail=ctrl.topology_history_detail(m,cfg['site'],cfg['generation'],seq)['adjacency_lifecycle']
    stats=detail[a.STATS_FIELD]
    assert stats['reported']==r[a.FIELD][a.STATS_FIELD]['after']
    if mode in {'increase','unchanged'}:
        assert stats['prior_seq']==1 and stats['comparison']=='nondecreasing_reported_samples'
        assert stats['observed_difference']['ageouts']==(1 if mode=='increase' else 0)
    else:
        assert stats['prior_seq'] is None and stats['observed_difference'] is None
    assert m.db.get_neighbors('sw')==original


def test_admin_http(console,monkeypatch):
    from netconfig.site_collectors import Sites
    m=console.m;m.settings.update(optional_site_collectors=True,optional_site_snmp=True,snmp_poll_interval=60)
    m.vault.create('fixture-only-password',iters=1000);m.unlock_vault('fixture-only-password')
    _device(m,'sw','192.0.2.1',snmp_version='v3',snmp_ref='branch-snmp');configure(m,monkeypatch)
    s=Sites(m);cfg=s.configure('branch','Branch',['sw'],'tester');cfg['instance']='b'*32
    j=assignment(s,cfg,allow_adjacency_lifecycle=True,allow_lldp_cache_stats=True)['lldp'];t=time.time()-25
    for seq,r in enumerate((envelope(),envelope((),up=110,ageouts=3)),1):
        assert send(s,cfg,samples(j,[r],t+seq,seq))['ack']==seq
    path=f'/site-snmp-history?site=branch&generation={cfg["generation"]}&seq=2'
    status,headers,body=console.request('GET',path,token=console.session())
    assert status==200 and headers['Cache-Control']=='no-store' and 'Reported LLDP cache statistics' in body
    assert 'Statistics comparison' in body and 'fixture-auth' not in body
    assert console.request('GET',path,token=console.session('viewer'))[0]==403


@pytest.mark.parametrize('mode',['stable','partial','changed','denied'])
def test_collect_port_ageouts(monkeypatch,mode):
    expected=envelope();p=expected[a.FIELD];base={k:v for k,v in expected.items() if k!=a.FIELD};calls=[];epoch=[]
    def epoch_sample(*args):
        epoch.append(1);return IDENT,99+len(epoch)
    def exact(host,oids,kwargs):
        if oids==list(a.STATS_OIDS.values()):
            return list(values().values())
        assert oids==[a.PORT_AGEOUT_ROOT+'.1',a.PORT_AGEOUT_ROOT+'.2'];calls.append(1)
        if mode=='denied':
            raise snmp.SNMPAccessError('fixture')
        return [2,None] if mode=='partial' else [2,4 if mode=='changed' and len(calls)>1 else 3]
    monkeypatch.setattr(a.identity,'identity_sample',epoch_sample);monkeypatch.setattr(a.identity,'_exact_get',exact)
    monkeypatch.setattr(a,'_sample',lambda *args:({k:p[k] for k in ('raw','ports','local')},p['boundaries'][:2]))
    r=a.collect(enabled_job(),lambda *args:[copy.deepcopy(base)])[0]
    if mode=='changed':
        assert r==base
        return
    assert a.FIELD in r
    stats=r[a.FIELD][a.STATS_FIELD]
    assert ('port_ageouts' in stats)==(mode=='stable')
    if mode=='stable':
        assert stats['port_ageouts']=={'before':{'1':2,'2':3},'after':{'1':2,'2':3}}


@pytest.mark.parametrize('mode',['missing','extra','mismatch','bool','negative'])
def test_port_ageout_invalid(mode):
    r=envelope();stats=r[a.FIELD][a.STATS_FIELD];stats['port_ageouts']={'before':{'1':2,'2':3},'after':{'1':2,'2':3}}
    p=stats['port_ageouts']['after']
    if mode=='missing':
        p.pop('2')
    elif mode=='extra':
        p['3']=3
    elif mode=='mismatch':
        p['1']=4
    elif mode=='bool':
        p['1']=True
    elif mode=='negative':
        p['1']=-1
    with pytest.raises(ValueError):
        site.validate_result(enabled_job(),[r])


@pytest.mark.parametrize('mode',['increase','port_changed','disabled','reset','no_prior_port'])
def test_port_ageout_history(setup,monkeypatch,mode):
    m,s,cfg=setup;configure(m,monkeypatch)
    j=assignment(s,cfg,allow_adjacency_lifecycle=True,allow_lldp_cache_stats=True)['lldp'];t=time.time()-20
    prior=envelope();current=envelope((),up=110,ageouts=3)
    if mode!='no_prior_port':
        prior[a.FIELD][a.STATS_FIELD]['port_ageouts']={'before':{'1':2,'2':1},'after':{'1':2,'2':1}}
    after={'1':1 if mode=='reset' else 3,'2':1}
    current[a.FIELD][a.STATS_FIELD]['port_ageouts']={'before':after,'after':after.copy()}
    if mode=='port_changed':
        current[a.FIELD]['ports'][0][3]='6e6577'
    if mode=='disabled':
        current[a.FIELD]['ports'][0][1]=4
    assert send(s,cfg,samples(j,[prior],t))['ack']==1
    assert send(s,cfg,samples(j,[current],t+1,2))['ack']==2
    stats=ctrl.topology_history_detail(m,cfg['site'],cfg['generation'],2)['adjacency_lifecycle'][a.STATS_FIELD]
    assert stats['port_ageouts']['1']['observed_difference']==(1 if mode=='increase' else None)


def test_full_collector_wire(monkeypatch):
    j=enabled_job();expected=envelope();p=expected[a.FIELD];engine=b'fixture-engine';epochs=[];scalar_reads=[];port_reads=[]
    remote=[(oid,a._value(v)) for oid,v in p['raw']]
    configs=[(a.PORT_ROOT['lldp']+'.'+row[0],row[1]) for row in p['ports']]
    def get(host,oids,**kw):
        if a.identity.ENGINE_ID in oids:
            epochs.append(1);kw['v3']._engines[(host,j['port'])]=(engine,1,100)
            return list(zip(oids,[engine,1,99+len(epochs)], strict=False))
        if oids==list(a.STATS_OIDS.values()):
            scalar_reads.append(1);return list(zip(oids,values().values(), strict=False))
        if oids==[a.PORT_AGEOUT_ROOT+'.1',a.PORT_AGEOUT_ROOT+'.2']:
            port_reads.append(1);return list(zip(oids,[2,1], strict=False))
        if oids[0]==a.topology.LLDP_LOCAL_IDENTITY['chassis_id_subtype']:
            return list(zip(oids,[7,b'sw'], strict=False))
        idx=oids[0].rsplit('.',1)[1]
        return list(zip(oids,[5,('Gi'+idx).encode()], strict=False))
    def next_(host,params,oids,*args):
        cursor=oids[0].lstrip('.');root=a.TABLE['lldp'] if cursor.startswith(a.TABLE['lldp']) else a.PORT_ROOT['lldp']
        pool=remote if root==a.TABLE['lldp'] else configs
        for oid,val in pool:
            if a.boundary._oid(oid)>a.boundary._oid(cursor):
                return [('.'+oid,val)]
        return [('.'+root.rsplit('.',1)[0]+'.'+str(int(root.rsplit('.',1)[1])+1),1)]
    monkeypatch.setattr(snmp,'get_oids',get);monkeypatch.setattr(snmp,'_engine_for',lambda *a,**k:engine)
    monkeypatch.setattr(snmp,'getnext_v3',next_)
    monkeypatch.setattr(snmp,'walk_subtree',lambda h,root,**kw:[[oid,snmp._fmt_value(v)] for oid,v in remote] if root==a.BASE['lldp'] else [])
    result=site.collect(j)[0]
    assert result[a.FIELD][a.STATS_FIELD]['port_ageouts']['after']=={'1':2,'2':1}
    assert len(epochs)==len(scalar_reads)==len(port_reads)==2
    assert site.validate_result(j,[result])==[result]
