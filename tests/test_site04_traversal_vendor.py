"""Bounded admitted cross-window evidence and Cisco CPU/memory profile.
Synthetic wire observations; real SQLite ingestion and admin HTTP access.
"""
import copy
import json
import time
from pathlib import Path
from urllib.parse import urlencode

import pytest
from netconfig import site04_durable_inventory as inv, site_route_evidence as route
from netconfig import site_agent as agent, site_snmp as site, snmp
from netconfig.vendor_profiles import load_profile_file, normalize
from test_site04_resumable_route_windows import assigned, collect, drain, wire
from test_site_snmp_controller import setup, assignment, send, samples, facts, result
from test_site04_vendor_identity_projection import vendor_wire
from test_web_ux import console, _device

PROFILE = Path(__file__).resolve().parents[1]/'usr/share/netconfig/snmp-profiles/cisco.process-monitor.json'
BASE = '1.3.6.1.4.1.9.9.109.1.1.1.1'
PRODUCT = '1.3.6.1.4.1.9.1.1208'


def upload(spool,s,cfg,j,rows,ts=None):
    assert spool.append_snapshot(j['key'], rows, time.time() if ts is None else ts, resume=True)
    drain(spool,s,cfg)


def raw_scope(m):
    return json.loads(m.db.conn.execute(f'SELECT body FROM {inv.TABLE}').fetchone()['body'])[0]


def stored_scope(m,scope):
    body=inv._dump([scope])
    with m.db.conn.transaction():
        m.db.conn.execute(f'UPDATE {inv.TABLE} SET body=?,digest=?', (body,inv._digest(body)))


def current(m):
    return inv.view(m,'branch')['scopes'][0]


@pytest.mark.parametrize('mode',['unknown','gap','restart','count','engine','disabled','cap','expired'])
def test_traversal_discontinuity(setup,monkeypatch,tmp_path,mode):
    spool=agent.Spool(tmp_path/'spool.db', setup[2]['generation'])
    try:
        m,s,cfg,j=assigned(setup,monkeypatch,spool)
        wire(monkeypatch,n=600);first=collect(j);upload(spool,s,cfg,j,first)
        assert current(m)['traversal_evidence']['window_count']==1
        cursor=spool.route_cursor(j['key']); assert cursor
        if mode=='expired':
            scope=raw_scope(m); cutoff=scope['receipt']['observed_at']+0.01
            # Make a newer linked window, then expire only the root.
            wire(monkeypatch,n=600,start_ticks=10000);upload(spool,s,cfg,j,collect(dict(j,route_resume_cursor=cursor)))
            newer=raw_scope(m)
            cutoff=(newer['receipt']['observed_at']+scope['receipt']['observed_at'])/2
            retained=inv._expire([newer],cutoff)[0]
            assert 'route_traversal' not in retained and len(retained['resources'])==256
            return
        if mode=='unknown':
            # The prior exact cursor may exist at the collector, but the
            # intervening Unknown breaks the controller's reported chain.
            rows=site.unknown('routes',job=j,reason='timeout')
            upload(spool,s,cfg,j,rows)
        if mode=='gap':
            wire(monkeypatch,n=600,start_ticks=10000)
            skipped=collect(dict(j,route_resume_cursor=cursor))
            cursor=route.next_resume_cursor(skipped)
        if mode=='restart':
            cursor=None
        if mode=='disabled':
            monkeypatch.delenv(route.RESUME_ENV)
        if mode=='cap':
            monkeypatch.setattr(inv,'MAX_TRAVERSAL_WINDOWS',1)
        wire(monkeypatch,n=601 if mode=='count' else 600,start_ticks=20000,
             engine=b'new-engine' if mode=='engine' else b'engine-fixture')
        next_rows=collect(dict(j,route_resume_cursor=cursor) if cursor else j)
        if mode=='disabled':
            # Disabling resume retires the negotiated job, not just a view.
            assert inv._traversal_view(raw_scope(m)) is None
            return
        upload(spool,s,cfg,j,next_rows)
        found=current(m).get('traversal_evidence')
        if mode in {'restart','count'}:
            assert found['window_count']==1 and found['state']=='root_prefix_reported'
        else:
            assert found is None
    finally:
        spool.close()


@pytest.mark.parametrize('mode',['missing','wrong_hash','wrong_index','duplicate','bad_window'])
def test_retained_provenance_not_count_alone(setup,monkeypatch,tmp_path,mode):
    spool=agent.Spool(tmp_path/'spool.db',setup[2]['generation'])
    try:
        m,s,cfg,j=assigned(setup,monkeypatch,spool)
        wire(monkeypatch,n=300);upload(spool,s,cfg,j,collect(j))
        cursor=spool.route_cursor(j['key'])
        wire(monkeypatch,n=300,start_ticks=10000);upload(spool,s,cfg,j,collect(dict(j,route_resume_cursor=cursor)))
        scope=raw_scope(m);assert current(m)['traversal_evidence']['state']=='root_to_tail_count_matches'
        if mode=='missing':
            scope['resources'].pop()
        elif mode=='wrong_hash':
            scope['resources'][0]['observed_sha256']='0'*64
        elif mode=='wrong_index':
            # Preserve the count and receipt reference but substitute a valid
            # different index within the first window's numeric bounds.
            first=scope['route_traversal']['windows'][0]['receipt']['seq']
            row=next(x for x in scope['resources'] if x['observed_seq']==first)
            row['index']=row['index'].rsplit('.',2)[0]+'.0.0'
        elif mode=='duplicate':
            scope['resources'].append(copy.deepcopy(scope['resources'][0]))
        else:
            scope['route_traversal']['windows'][1]['start']=None
        stored_scope(m,scope)
        found=current(m).get('traversal_evidence')
        if mode=='bad_window':
            assert found is None
        else:
            assert found['state'] in {'positive_provenance_gap','invalid_traversal_metadata'} and not found['complete']
    finally:
        spool.close()


def test_reported_count_difference_is_not_complete(setup,monkeypatch,tmp_path):
    spool=agent.Spool(tmp_path/'spool.db',setup[2]['generation'])
    try:
        m,s,cfg,j=assigned(setup,monkeypatch,spool)
        wire(monkeypatch,n=300);upload(spool,s,cfg,j,collect(j))
        cursor=spool.route_cursor(j['key'])
        wire(monkeypatch,n=300,start_ticks=10000);rows=collect(dict(j,route_resume_cursor=cursor))
        # Model a same-count mutation with an extra reported skipped row
        # before the tail: the valid per-window contract is unchanged.
        ev=rows[0]['evidence']; report=ev[route.LARGE_PAGES_FIELD]
        last=report['pages'][-1]['scanned'][-1][0]
        new=last.rsplit('.',1)[0]+'.'+str(int(last.rsplit('.',1)[1])+1)
        report['pages'][-1]['scanned'].append([new,2])
        route.validate(ev,positive_only=True)
        upload(spool,s,cfg,j,rows)
        found=current(m)['traversal_evidence']
        assert found['state']=='root_to_tail_count_differs' and found['scanned_status_rows']==301 and not found['complete']
    finally:
        spool.close()


def test_http_reported_traversal_and_prior_cutoff(console,monkeypatch,tmp_path):
    from netconfig.site_collectors import Sites
    m=console.m;m.settings.update(optional_site_collectors=True,optional_site_snmp=True,snmp_poll_interval=60)
    m.vault.create('fixture-only-password',iters=1000);m.unlock_vault('fixture-only-password')
    m.vault.set_secret('branch-snmp',community='fixture-community');_device(m,'sw','192.0.2.1',snmp_version='v2c',snmp_ref='branch-snmp')
    s=Sites(m);cfg=s.configure('branch','Branch',['sw'],'tester')
    spool=agent.Spool(tmp_path/'spool.db',cfg['generation'])
    try:
        monkeypatch.setenv(inv.VERSION_FLAG,'1');m,s,cfg,j=assigned((m,s,cfg),monkeypatch,spool)
        wire(monkeypatch,n=300);upload(spool,s,cfg,j,collect(j))
        cutoff=time.time();cursor=spool.route_cursor(j['key'])
        wire(monkeypatch,n=300,start_ticks=10000);upload(spool,s,cfg,j,collect(dict(j,route_resume_cursor=cursor)))
        path='/site-snmp-history?'+urlencode(dict(site='branch',view='inventory'))
        status,headers,body=console.request('GET',path,token=console.session())
        assert status==200 and headers['Cache-Control']=='no-store' and 'root_to_tail_count_matches' in body and 'retained positives 300 of 300' in body
        assert 'Not an atomic snapshot, complete route table, withdrawal or forwarding authority.' in body
        old=inv.view(m,'branch',as_of=cutoff)['scopes'][0]['traversal_evidence']
        assert old['state']=='root_prefix_reported' and old['window_count']==1
        assert console.request('GET',path,token=console.session('viewer'))[0]==403
        filtered=path+'&inventory_traversal=1'
        status,_,body=console.request('GET',filtered,token=console.session())
        assert status==200 and 'Only linked reported traversal rows' in body and 'inventory_traversal=1' in body
        assert 'Showing retained rows 1–128 of 300' in body
        assert console.request('GET',path+'&inventory_traversal=bad',token=console.session())[0]==400
        assert console.request('GET',path.replace('view=inventory','view=component-inventory')+'&inventory_traversal=1',token=console.session())[0]==400
    finally:
        spool.close()


@pytest.mark.parametrize('oid,matched',[(PRODUCT,True),('1.3.6.1.4.1.9.10.1',False),('1.3.6.1.4.1.9.12.3',False),('1.3.6.1.4.1.9.1.01',False),('1.3.6.1.4.1.12356.101.1',False)])
def test_cisco_profile_match(oid,matched):
    p=load_profile_file(PROFILE);assert p.matches(oid)==matched and p.total_limit==192


@pytest.mark.parametrize('index,valid',[('1',True),('2147483648',True),('4294967295',True),('0',False),('01',False),('4294967296',False),('1.2',False)])
def test_cisco_unsigned_index(index,valid):
    p=load_profile_file(PROFILE);r=normalize(p,[dict(oid=f'{BASE}.7.{index}',value='22',ts=20)])
    assert bool(r)==valid
    if valid:
        assert r[0]['resource']=='cpu-row-'+index and r[0]['status']=='UNKNOWN'


@pytest.mark.parametrize('col,value,expected',[(7,'0','0'),(8,'100','100'),(31,'101',''),(6,'-1',''),(7,'1.5',''),(17,'4294967296','4294967296'),(19,'0','0'),(17,'1000000000001',''),(19,'NaN','')])
def test_cisco_numeric_and_units(col,value,expected):
    p=load_profile_file(PROFILE);r=normalize(p,[dict(oid=f'{BASE}.{col}.1',value=value,ts=20)],include_evidence=True)[0]
    assert r['value']==expected and r['status']=='UNKNOWN' and r['unit']==('kB' if col in (17,19) else '%')
    assert r['required_evidence_oids']==(f'{BASE}.{col}.1',)


def test_cisco_site_projection_and_typed_omission(setup,monkeypatch):
    m,s,cfg=setup;monkeypatch.setenv('NETCONFIG_SITE04_POSITIVE_VENDOR_IDENTITY','1')
    j=assignment(s,cfg);t=time.time()-10
    assert send(s,cfg,samples(j['system'],result('system',dict(facts(),sysobjectid=PRODUCT)),t))=={'ack':1}
    j=assignment(s,cfg)['vendor'];assert len(j['roots'])==6 and sum(r['max_values'] for r in j['roots'])==192
    cpu,mem=BASE+'.7.7',BASE+'.17.7';vendor_wire(monkeypatch,{cpu:'17',mem:'4294967296'})
    r=site.collect(j);assert r[0]['status']=='observed'
    assert send(s,cfg,samples(j,r,t+1,2))=={'ack':2}
    assert m.channels.for_device('sw','vendor.cisco.cpu_1min','cpu-row-7')['values']['value']==17
    ch=m.channels.for_device('sw','vendor.cisco.memory_hc_used','cpu-row-7');assert ch['values']['value']==4294967296
    vendor_wire(monkeypatch,{cpu:'0'},{BASE+'.17':snmp.SNMPAccessError})
    assert send(s,cfg,samples(j,site.collect(j),t+2,3))=={'ack':3}
    assert m.channels.for_device('sw','vendor.cisco.cpu_1min','cpu-row-7')['values']['value']==0
    assert m.channels.for_device('sw','vendor.cisco.memory_hc_used','cpu-row-7')['observed_at']==t+1
    last=m.channels.history(ch['id'])['samples'][-1]
    assert last['unknown_reason']=='reported_access_denied' and all(v is None for v in last['values'].values())


def test_traversal_filter_excludes_old_cycle_and_pins_pages(setup,monkeypatch,tmp_path):
    spool=agent.Spool(tmp_path/'spool.db',setup[2]['generation'])
    try:
        m,s,cfg,j=assigned(setup,monkeypatch,spool)
        wire(monkeypatch,n=600);upload(spool,s,cfg,j,collect(j))
        cursor=spool.route_cursor(j['key'])
        wire(monkeypatch,n=600,start_ticks=10000);upload(spool,s,cfg,j,collect(dict(j,route_resume_cursor=cursor)))
        # Start a fresh root at a new reported count. Old positive rows survive
        # in the historical union but cannot appear in this traversal selection.
        wire(monkeypatch,n=301,start_ticks=20000);upload(spool,s,cfg,j,collect(j))
        full=inv.view(m,'branch');selected=inv.view(m,'branch',traversal_only=True)
        assert full['count']==512 and selected['count']==256
        assert selected['scopes'][0]['traversal_evidence']['state']=='root_prefix_reported'
        assert inv.view(m,'branch',cursor=selected['next_cursor'])['state']=='inventory_page_changed'
        assert inv.view(m,'branch',cursor=full['next_cursor'],traversal_only=True)['state']=='inventory_page_changed'
        page2=inv.view(m,'branch',cursor=selected['next_cursor'],traversal_only=True)
        rows=selected['scopes'][0]['resources']+page2['scopes'][0]['resources']
        assert len(rows)==256 and len({r['observed_seq'] for r in rows})==1 and page2['next_cursor'] is None
        scope=raw_scope(m);scope['resources'][0]['observed_sha256']='0'*64;stored_scope(m,scope)
        rejected=inv.view(m,'branch',traversal_only=True)
        assert rejected['count']==0 and rejected['withheld_traversal_scopes']==1
        assert inv.view(m,'branch',cursor=selected['next_cursor'],traversal_only=True)['state']=='inventory_page_changed'
    finally:
        spool.close()


def test_traversal_filter_rejects_component_scope(setup):
    with pytest.raises(ValueError):
        inv.view(setup[0],'branch',component_view=True,traversal_only=True)
    with pytest.raises(ValueError):
        inv.view(setup[0],'branch',traversal_only='1')
