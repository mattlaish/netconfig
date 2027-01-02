"""SQLite/HTTP retained paging, authenticated epoch fences and AP TimeTicks.
SNMP transport is synthetic; no native equipment qualification."""
import html
import re
import time
from urllib.parse import urlencode
import pytest
from netconfig import site04_durable_inventory as inv, site_route_evidence as route
from netconfig import site_snmp as site, historical_topology as history, site04_disappearance as d, site_snmp_quality as q
from netconfig.vendor_profiles import load_profile_file, normalize
from test_site04_r3_r4_continuation import paged_wire, PROFILE, AP, AP_ID, MAC, SCOPE
from test_site04_multivrf_path import scopes
from test_site_snmp_controller import setup, samples, send, count, assignment, facts, result
from test_site04_vendor_identity_projection import vendor_wire
from test_site04_tombstones import neg_fdb, INDEX
from test_site04_disappearance import spec
from test_web_ux import console, _device


def configure_paged(setup, monkeypatch):
    m,s,cfg=setup
    for flag in (route.LARGE_SAMPLE_ENV,route.LARGE_PAGES_ENV,'NETCONFIG_SITE04_POSITIVE_ROUTE_RESOURCES',inv.FLAG):
        monkeypatch.setenv(flag,'1')
    m.vault.set_secret('branch-snmp',snmp_user='u',snmp_auth_proto='sha256',snmp_auth_pass='fixture-auth',snmp_route_contexts=scopes())
    m.inv.upsert(name='sw',snmp_version='v3')
    jobs=s.assignment(cfg['site'],cfg['token'],cfg['instance'],allow_routes=True,allow_positive_routes=True,allow_route_large_sample=True,allow_route_large_pages=True)['jobs']
    return m,s,cfg,next(j for j in jobs if j['target']=='routes' and j['route_scope']==SCOPE)


def emit(s,cfg,j,monkeypatch,seq=1,ts=None,**kwargs):
    paged_wire(monkeypatch,**kwargs)
    r=site.collect(j)
    assert r[0]['status']=='observed',r
    parts=samples(j,r,time.time() if ts is None else ts,seq)
    assert send(s,cfg,parts)=={'ack':seq+len(parts)-1}
    return seq+len(parts)


def flat(view):
    return [r for s in view['scopes'] for r in s['resources']]


def test_large_paged_read_all_resources_and_no_mutation(setup,monkeypatch):
    m,s,cfg,j=configure_paged(setup,monkeypatch)
    emit(s,cfg,j,monkeypatch,n=256)
    original=dict(m.db.conn.execute(f'SELECT * FROM {inv.TABLE}').fetchone())
    a=inv.view(m,'branch'); b=inv.view(m,'branch',cursor=a['next_cursor'])
    assert a['count']==b['count']==256 and a['displayed_count']==b['displayed_count']==128
    assert a['page_offset']==0 and b['page_offset']==128 and not b['next_cursor']
    assert len({r['index'] for r in flat(a)+flat(b)})==256
    assert all(r['resource_state']=='retained_unknown' for r in flat(a)+flat(b))
    assert [r['index'] for r in flat(inv.view(m,'branch',cursor=b['previous_cursor']))]==[r['index'] for r in flat(a)]
    assert dict(m.db.conn.execute(f'SELECT * FROM {inv.TABLE}').fetchone())==original
    assert history.graph(m,'branch',time.time())['routes']==[] and count(m,'site_snmp_projection')==0


@pytest.mark.parametrize('change',['receipt','device','cutoff','tamper','past_end','roster','expire','disabled'])
def test_cursor_cannot_mix_views(setup,monkeypatch,change):
    m,s,cfg,j=configure_paged(setup,monkeypatch)
    t=time.time()
    seq=emit(s,cfg,j,monkeypatch,n=130,ts=t)
    a=inv.view(m,'branch'); cursor=a['next_cursor']; kwargs={}
    if change=='receipt':
        emit(s,cfg,j,monkeypatch,seq=seq,ts=time.time(),n=130,start_ticks=1000)
    elif change=='device':
        kwargs['device']='sw'
    elif change=='cutoff':
        kwargs['as_of']=time.time()
    elif change=='tamper':
        cursor=cursor.split(':')[0]+':'+('0'*64)
    elif change=='past_end':
        cursor='256:'+cursor.split(':')[1]
    elif change=='roster':
        monkeypatch.setattr(inv.site_roster,'as_of',lambda *a:dict(state='missing',members=[]))
    elif change=='expire':
        monkeypatch.setattr(inv.time,'time',lambda:t+inv.RETENTION_SECONDS+1)
    elif change=='disabled':
        m.settings['optional_site_snmp']=False
    b=inv.view(m,'branch',cursor=cursor,**kwargs)
    assert b['state'] in {'inventory_page_changed','retention_expired','disabled_or_unsupported'}
    assert not flat(b) and b['count']==0 and b['next_cursor'] is None


@pytest.mark.parametrize('cursor',[True,0,'','01:'+('a'*64),'128:'+('A'*64),'4096:'+('a'*64),'129:'+('a'*64),'1:'+('a'*64),'128:'+('a'*65),'128:bad'])
def test_cursor_strict_syntax(setup,cursor):
    with pytest.raises(ValueError):
        inv.view(setup[0],'branch',cursor=cursor)


def test_real_http_navigation_and_cutoff(console,monkeypatch):
    from netconfig.site_collectors import Sites
    m=console.m;m.settings.update(optional_site_collectors=True,optional_site_snmp=True,snmp_poll_interval=60)
    m.vault.create('fixture-only-password',iters=1000);m.unlock_vault('fixture-only-password')
    m.vault.set_secret('branch-snmp',community='fixture-community');_device(m,'sw','192.0.2.1',snmp_version='v2c',snmp_ref='branch-snmp')
    s=Sites(m);cfg=s.configure('branch','Branch',['sw'],'tester');cfg['instance']='b'*32
    m,s,cfg,j=configure_paged((m,s,cfg),monkeypatch)
    t=time.time();seq=emit(s,cfg,j,monkeypatch,n=130,ts=t)
    path='/site-snmp-history?'+urlencode(dict(site='branch',view='inventory',inventory_as_of=time.time()))
    code,headers,body=console.request('GET',path,token=console.session());assert code==200 and headers['Cache-Control']=='no-store'
    assert 'Showing retained rows 1–128 of 130' in body
    nxt=html.unescape(re.search(r'href="([^"]+)"\s*>Next page</a>',body).group(1))
    code,headers,body=console.request('GET',nxt,token=console.session());assert code==200 and headers['Cache-Control']=='no-store'
    assert 'Showing retained rows 129–130 of 130' in body and 'Previous page' in body and 'Next page' not in body
    assert console.request('GET',nxt,token=console.session('viewer'))[0]==403
    assert console.request('GET',path+'&inventory_page=bad',token=console.session())[0]==400
    emit(s,cfg,j,monkeypatch,n=130,seq=seq,ts=time.time(),start_ticks=1000)
    code,_,body=console.request('GET',nxt,token=console.session());assert code==409 and 'Restart inventory review' in body
    assert 'fixture-auth' not in body and 'fixture-community' not in body


@pytest.mark.parametrize('mode',['same','engine','boot'])
def test_paged_epoch_continuity_in_both_retained_readers(setup,monkeypatch,mode):
    m,s,cfg,j=configure_paged(setup,monkeypatch)
    t=time.time();seq=emit(s,cfg,j,monkeypatch,n=130,ts=t)
    r=site.unknown('routes',job=j,reason='timeout');parts=samples(j,r,time.time(),seq)
    assert send(s,cfg,parts)=={'ack':seq+len(parts)-1};seq+=len(parts)
    emit(s,cfg,j,monkeypatch,n=130,ts=time.time(),seq=seq,start_ticks=1000,inactive=(130,),
         engine=b'another-engine' if mode=='engine' else b'fixture-engine',boot_count=2 if mode=='boot' else 1)
    cp=next(x for x in inv.view(m,'branch')['scopes'] if x['category']=='routes')
    assert cp['resource_count']==(130 if mode=='same' else 129)
    assert cp['boundary']==(None if mode=='same' else 'authenticated_page_epoch_discontinuity')
    assert 'withdrawal_anchor' not in cp and 'complete_observation' not in cp
    g=history.graph(m,'branch',time.time());assert not g['routes']
    view=next(v for n in g['nodes'] for v in n.get('route_views',[]) if v['scope']==route.mapped_scope(**SCOPE))
    assert len(view['resources'])==(130 if mode=='same' else 129)
    assert (view.get('replay_boundary') or {}).get('reason')==(None if mode=='same' else 'authenticated_page_epoch_discontinuity')


@pytest.mark.parametrize('change',['contradictory','missing_table','truncated'])
def test_fdb_negative_hint_parity(monkeypatch,change):
    j=spec('vlan_fdb',**{d.EXTENDED:True});r=neg_fdb(monkeypatch,j,True)
    assert r[0][d.FIELD][d.INVALID_FDB]==[INDEX]
    diagnostic=q.decode(r[0]['detail'])
    if change=='contradictory':
        diagnostic['resources']=sorted(diagnostic['resources']+[['q_bridge_fdb',INDEX,'missing_join']])
    elif change=='missing_table':
        diagnostic['tables'].pop('bridge_fdb')
    else:
        diagnostic['resources_truncated']=True
    r[0]['detail']=q.encode_resources(diagnostic['reason'],diagnostic['tables'],diagnostic['resources'],diagnostic.get('resources_truncated',False))
    assert not d.invalid_fdb_scopes(j,{},r[0]) and d.archived('vlan_fdb',r[0]) is None
    with pytest.raises(ValueError):
        site.validate_result(j,r)


@pytest.mark.parametrize('raw,valid',[('0',True),('4294967295',True),('4294967296',False),('-1',False),('1.25',False),('NaN',False)])
def test_ap_timeticks_range(raw,valid):
    profile=load_profile_file(PROFILE);r=normalize(profile,[dict(oid=f'{AP}.9.{MAC}',value=raw,ts=20)])[0]
    assert r['unit']=='centiseconds' and r['status']=='UNKNOWN' and bool(r['value'])==valid


def test_ap_uptime_site_channel_and_omission(setup,monkeypatch):
    m,s,cfg=setup;monkeypatch.setenv('NETCONFIG_SITE04_POSITIVE_VENDOR_IDENTITY','1')
    jobs=assignment(s,cfg);t=time.time()-10
    assert send(s,cfg,samples(jobs['system'],result('system',dict(facts(),sysobjectid=AP_ID)),t))=={'ack':1}
    v=assignment(s,cfg)['vendor'];assert len(v['roots'])==5 and sum(r['max_values'] for r in v['roots'])==160
    oid=f'{AP}.9.{MAC}';vendor_wire(monkeypatch,{oid:'123456',f'{AP}.7.{MAC}':'42'})
    assert send(s,cfg,samples(v,site.collect(v),t+1,2))=={'ack':2}
    channel='vendor.aruba.instant_ap_uptime';resource=f'ap-{MAC}'
    assert m.channels.for_device('sw',channel,resource)['values']['value']==123456
    vendor_wire(monkeypatch,{f'{AP}.7.{MAC}':'43'})
    assert send(s,cfg,samples(v,site.collect(v),t+2,3))=={'ack':3}
    assert m.snmp_channels.current('sw',channel,resource)['state']=='unknown'
    assert m.channels.for_device('sw',channel,resource)['observed_at']==t+1


def test_component_pages_cross_scopes_without_mutation(setup,monkeypatch):
    from test_site04_durable_components import configure, emit as component_emit, adj_report, ent_report
    m,s,cfg,j=configure(setup,monkeypatch)
    component_emit(s,cfg,j['lldp'],adj_report('lldp',((1,1,'a'),(2,2,'b'))))
    component_emit(s,cfg,j['identity'],ent_report(),2)
    monkeypatch.setattr(inv,'MAX_DISPLAY',2)
    before=dict(m.db.conn.execute(f'SELECT * FROM {inv.TABLE}').fetchone())
    pages=[inv.view(m,'branch',component_view=True)]
    while pages[-1]['next_cursor']:
        pages.append(inv.view(m,'branch',component_view=True,cursor=pages[-1]['next_cursor']))
    rows=[(s['category'],r['resource_key']) for p in pages for s in p['scopes'] for r in s['resources']]
    assert len(rows)==len(set(rows))==7
    assert [p['displayed_count'] for p in pages]==[2,2,2,1]
    assert all(p['count']==7 for p in pages)
    assert inv.view(m,'branch',cursor=pages[0]['next_cursor'])['count']==0
    assert dict(m.db.conn.execute(f'SELECT * FROM {inv.TABLE}').fetchone())==before
