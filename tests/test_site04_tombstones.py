"""Extended negative authority and applied lifecycle receipts (simulated wire, SQLite)."""
import copy
import json
import time
import pytest
from urllib.parse import urlencode
from netconfig import site04_disappearance as d, site04_tombstones as ledger, site_snmp as site, site_snmp_controller as controller, historical_topology, site_snmp_quality as q, snmp
from test_site04_disappearance import configure, spec, wire, fdbvalues, ipvalues, positive, invalid, zero, FDB1, FDB2, FDBSTATIC, IP1, IP2
from test_site_snmp_controller import setup, assignment, send, samples
from test_web_ux import console, _device

FLAG=d.EXTENDED
INDEX='10.2.0.0.0.0.1'


def cfg_extended(setup, monkeypatch):
    m,s,cfg,jobs,t=configure(setup,monkeypatch)
    assert all(FLAG not in j for j in jobs.values())
    monkeypatch.setenv('NETCONFIG_SITE04_EXTENDED_NEGATIVE_AUTHORITY','1')
    new=assignment(s,cfg)
    assert new['vlan_fdb'][FLAG] is True and new['vlan_fdb']['key']!=jobs['vlan_fdb']['key']
    assert all(new[k]==jobs[k] for k in jobs if k!='vlan_fdb')
    return m,s,cfg,new,t


def neg_fdb(monkeypatch,j,with_sibling=False,**kwargs):
    values=fdbvalues([(*FDB1[:3],2)]+([FDB2] if with_sibling else []))
    wire(monkeypatch,values,ticks=1200,**kwargs)
    return site.collect(j)


def detail(m,cfg,seq):
    return controller.topology_history_detail(m,'branch',cfg['generation'],seq)


@pytest.mark.parametrize('with_sibling',[False,True])
def test_exact_invalid_fdb_removal_and_raw_receipt(setup,monkeypatch,with_sibling):
    m,s,cfg,jobs,t=cfg_extended(setup,monkeypatch); j=jobs['vlan_fdb']
    # Same MAC in another FDB and static learned-status exception retained.
    alternate=(30,FDB1[1],4,3)
    first=positive(monkeypatch,j,fdbvalues([FDB1,FDB2,FDBSTATIC,alternate]))
    assert send(s,cfg,samples(j,first,t))=={'ack':1}
    old=m.db.get_vlan_fdb('sw')
    neg=neg_fdb(monkeypatch,j,with_sibling)
    assert neg[0][d.FIELD][d.INVALID_FDB]==[INDEX],neg
    assert neg[0]['status']==('observed' if with_sibling else 'unknown')
    assert send(s,cfg,samples(j,neg,t+2,2))=={'ack':2}
    new=m.db.get_vlan_fdb('sw')
    assert len(new)==3 and not any(r['fdb_id']=='10' and r['mac']=='02:00:00:00:00:01' for r in new)
    for fid in ('30',):
        assert next(r for r in new if r['fdb_id']==fid)==next(r for r in old if r['fdb_id']==fid)
    rec=detail(m,cfg,2); assert rec['body']==neg and detail(m,cfg,1)['body']==first
    assert rec['scoped_disappearance_applied']; events=rec['resource_lifecycle']['events']; assert len(events)==1
    event=events[0];assert event['event']=='removed' and event['reason']=='fdb_invalid' and event['prior_seq']==1 and event['prior_observed_at']==t
    assert event['mapping']['fdb_id']=='10' and event['mapping']['mac']=='02:00:00:00:00:01'
    obs=historical_topology.graph(m,'branch',t+3)['nodes'][0]['observations']['vlan_fdb']
    assert obs['invalid_fdb_indexes']==[INDEX] and obs['scoped_disappearance_applied'] and 'empty_scope' not in obs
    assert len(controller.current_topology_rows(m,new,'vlan_fdb'))==int(with_sibling)


@pytest.mark.parametrize('mutation',['unassigned','scope_count','wrong_index','bool','extra','duplicate','table_missing','mapping_bad','positive_conflict'])
def test_extended_report_admission_fences(monkeypatch,mutation):
    j=spec('vlan_fdb',**{FLAG:True}); neg=neg_fdb(monkeypatch,j,True)
    assert neg[0][d.FIELD][d.INVALID_FDB]==[INDEX],neg
    a=neg[0][d.FIELD]
    if mutation=='unassigned':
        j.pop(FLAG)
    if mutation=='scope_count':
        a['scopes']=[10]
    if mutation=='wrong_index':
        a[d.INVALID_FDB]=['10.2.0.0.0.0.2']
    if mutation=='bool':
        a[d.INVALID_FDB]=[True]
    if mutation=='extra':
        a['other']=True
    if mutation=='duplicate':
        a[d.INVALID_FDB]=[INDEX,INDEX]
    if mutation in {'table_missing','mapping_bad'}:
        r=q.decode(neg[0]['detail'])
        if mutation=='table_missing':
            r['tables'].pop('bridge_fdb')
        else:
            r['tables']['vlan_fdb_mapping']='empty_unproven'
        neg[0]['detail']=q.encode_resources(r['reason'],r['tables'],r['resources'],r.get('resources_truncated',False))
    if mutation=='positive_conflict':
        good=positive(monkeypatch,j,fdbvalues([FDB1]));neg[0]['evidence']=good[0]['evidence']
    with pytest.raises(ValueError):
        site.validate_result(j,neg)


@pytest.mark.parametrize('fault',['missing','flapping','bool','denied','changed_engine','no_mapping','truncated'])
def test_invalid_fdb_requires_exact_authenticated_reads(monkeypatch,fault):
    j=spec('vlan_fdb',**{FLAG:True}); hits=[]
    def override(oids,scalars,data):
        if oids==[d.FDB_STATUS+'.'+INDEX]:
            hits.append(1)
            if fault=='denied':
                raise snmp.SNMPAccessError('fixture')
            return [(oids[0], None if fault=='missing' else True if fault=='bool' else 3 if fault=='flapping' and len(hits)==2 else 2)]
        if fault=='changed_engine' and hits and d.ENGINE_BOOTS in oids:
            return [(o,99 if o==d.ENGINE_BOOTS else scalars[o]) for o in oids]
    if fault in {'no_mapping','truncated'}:
        vals=fdbvalues([(*FDB1[:3],2)])
        if fault=='no_mapping':
            vals={k:v for k,v in vals.items() if not k.startswith('.1.3.6.1.2.1.17.7.1.4.2.1.3')}
        else:
            vals=fdbvalues([(i+10,'020000000001',1,2) for i in range(20)])
        wire(monkeypatch,vals,ticks=1200,exact_override=override);r=site.collect(j)
    else:
        r=neg_fdb(monkeypatch,j,exact_override=override)
    assert not r[0].get(d.FIELD,{}).get(d.INVALID_FDB),r


@pytest.mark.parametrize('mode',['same','changed','engine','replay'])
def test_reobserved_mapping_is_new_scoped_receipt(setup,monkeypatch,mode):
    m,s,cfg,jobs,t=cfg_extended(setup,monkeypatch);j=jobs['vlan_fdb']
    first=positive(monkeypatch,j,fdbvalues([FDB1,FDB2]));send(s,cfg,samples(j,first,t))
    neg=neg_fdb(monkeypatch,j);send(s,cfg,samples(j,neg,t+2,2))
    original=detail(m,cfg,2)['resource_lifecycle']
    entry=FDB1 if mode!='changed' else (10,FDB1[1],9,3)
    again=positive(monkeypatch,j,fdbvalues([entry]),ticks=1500,**({'engine':b'\x80\x00\x01\x02\x03\x09'} if mode=='engine' else {}))
    send(s,cfg,samples(j,again,t-1 if mode=='replay' else t+3,3))
    rec=detail(m,cfg,3)
    if mode in {'engine','replay'}:
        assert 'resource_lifecycle' not in rec
    else:
        e=rec['resource_lifecycle']['events'];assert len(e)==1 and e[0]['event']=='reobserved' and e[0]['prior_seq']==2
        assert e[0]['reason']==('same_mapping' if mode=='same' else 'changed_mapping')
        send(s,cfg,samples(j,again,t+4,4));assert 'resource_lifecycle' not in detail(m,cfg,4)
    assert detail(m,cfg,2)['resource_lifecycle']==original


def test_ip_and_count_removal_receipts(setup,monkeypatch):
    m,s,cfg,jobs,t=configure(setup,monkeypatch)
    j=jobs['ip_neighbors'];first=positive(monkeypatch,j,ipvalues([IP1,IP2]));send(s,cfg,samples(j,first,t))
    send(s,cfg,samples(j,invalid(monkeypatch,j),t+2,2))
    assert detail(m,cfg,2)['resource_lifecycle']['events'][0]['reason']=='ip_invalid'
    j=jobs['vlan_fdb'];first=positive(monkeypatch,j,fdbvalues([FDB1,FDB2]));send(s,cfg,samples(j,first,t+3,3))
    send(s,cfg,samples(j,zero(monkeypatch,j),t+4,4))
    assert detail(m,cfg,4)['resource_lifecycle']['events'][0]['reason']=='fdb_dynamic_zero'


def test_ledger_failure_rolls_back_removal_and_pending_can_retry(setup,monkeypatch):
    m,s,cfg,jobs,t=cfg_extended(setup,monkeypatch);j=jobs['vlan_fdb']
    first=positive(monkeypatch,j,fdbvalues([FDB1,FDB2]));send(s,cfg,samples(j,first,t));old=m.db.get_vlan_fdb('sw')
    neg=neg_fdb(monkeypatch,j)
    with monkeypatch.context() as patch:
        patch.setattr(ledger,'MAX_BYTES',1)
        with pytest.raises(RuntimeError,match='Resource lifecycle receipt'):
            send(s,cfg,samples(j,neg,t+2,2))
    assert m.db.get_vlan_fdb('sw')==old and detail(m,cfg,2) is None
    assert m.db.conn.execute('SELECT COUNT(*) AS n FROM site_snmp_pending').fetchone()['n']==1
    controller.project(m,'branch');assert len(m.db.get_vlan_fdb('sw'))==1 and detail(m,cfg,2)['resource_lifecycle']


def test_legacy_history_no_backfill_and_idempotent_migration(setup,monkeypatch):
    m,s,cfg,jobs,t=configure(setup,monkeypatch);j=jobs['vlan_fdb']
    first=positive(monkeypatch,j,fdbvalues([FDB1]));send(s,cfg,samples(j,first,t))
    send(s,cfg,samples(j,zero(monkeypatch,j),t+2,2))
    conn=m.db.conn
    conn.execute('ALTER TABLE site_snmp_history DROP COLUMN resource_ledger');conn.commit()
    assert detail(m,cfg,2)['resource_lifecycle_unavailable']
    ledger.ensure_schema(conn);ledger.ensure_schema(conn);conn.commit()
    assert detail(m,cfg,2)['resource_lifecycle_unavailable'] and detail(m,cfg,1)['body']==first


def test_ledger_is_counted_in_archive_retention(setup,monkeypatch):
    m,s,cfg,jobs,t=configure(setup,monkeypatch);j=jobs['vlan_fdb']
    first=positive(monkeypatch,j,fdbvalues([FDB1]));send(s,cfg,samples(j,first,t))
    neg=zero(monkeypatch,j)
    # Budget admits both raw bodies, but not the additional ledger.
    raw_prior=m.db.conn.execute('SELECT LENGTH(body) AS n FROM site_snmp_history').fetchone()['n']
    raw_neg=len(json.dumps(neg,sort_keys=True,separators=(',',':'),ensure_ascii=True))
    monkeypatch.setattr(controller,'ARCHIVE_BYTES',raw_prior+raw_neg+32)
    send(s,cfg,samples(j,neg,t+2,2))
    assert detail(m,cfg,1) is None and detail(m,cfg,2)['resource_lifecycle']
    assert m.db.conn.execute('SELECT capacity_evicted FROM site_snmp_history_stats WHERE site=?',('branch',)).fetchone()['capacity_evicted']==1


def test_http_lifecycle_authorized_detail(console,monkeypatch):
    from netconfig.site_collectors import Sites
    m=console.m;m.settings.update(optional_site_collectors=True,optional_site_snmp=True,snmp_poll_interval=60)
    m.vault.create('fixture-only-password',iters=1000);m.unlock_vault('fixture-only-password')
    m.vault.set_secret('branch-snmp',community='fixture-community')
    _device(m,'sw','192.0.2.1',snmp_version='v2c',snmp_ref='branch-snmp')
    s=Sites(m);cfg=s.configure('branch','Branch',['sw'],'tester');cfg['instance']='b'*32
    m,s,cfg,jobs,t=cfg_extended((m,s,cfg),monkeypatch);j=jobs['vlan_fdb']
    first=positive(monkeypatch,j,fdbvalues([FDB1]));send(s,cfg,samples(j,first,t));send(s,cfg,samples(j,neg_fdb(monkeypatch,j),t+2,2))
    path='/site-snmp-history?'+urlencode(dict(site='branch',generation=cfg['generation'],seq=2))
    status,headers,body=console.request('GET',path,token=console.session())
    assert status==200 and headers['Cache-Control']=='no-store' and 'Resource lifecycle ledger' in body and 'fdb_invalid' in body and '02:00:00:00:00:01' in body
    assert console.request('GET',path,token=console.session('viewer'))[0]==403
    status,_,listing=console.request('GET','/site-snmp-history?site=branch&lifecycle=1',token=console.session())
    assert status==200 and listing.count('View snapshot')==1 and 'Resource lifecycle receipts only' in listing
    assert console.request('GET','/site-snmp-history?site=branch&lifecycle=bad',token=console.session())[0]==400


@pytest.mark.parametrize('condition',['unanchored','prior_static','wrong_key','older_retained','engine_change','ordinary_unknown','flag_retired'])
def test_report_only_does_not_create_tombstone(setup,monkeypatch,condition):
    m,s,cfg,jobs,t=cfg_extended(setup,monkeypatch);j=jobs['vlan_fdb']
    first=positive(monkeypatch,j,fdbvalues([(*FDB1[:3],5) if condition=='prior_static' else FDB1,FDB2]))
    if condition=='unanchored':
        first[0].pop(d.FIELD)
    send(s,cfg,samples(j,first,t));seq=2
    if condition=='wrong_key':
        m.db.conn.execute("UPDATE vlan_fdb SET ifindex='999' WHERE device='sw' AND fdb_id='10'");m.db.conn.commit()
    if condition=='older_retained':
        send(s,cfg,samples(j,positive(monkeypatch,j,fdbvalues([FDB2]),ticks=1100),t+1,seq));seq+=1
    if condition=='flag_retired':
        monkeypatch.delenv('NETCONFIG_SITE04_EXTENDED_NEGATIVE_AUTHORITY');j=assignment(s,cfg)['vlan_fdb']
    before=m.db.get_vlan_fdb('sw')
    neg=neg_fdb(monkeypatch,j,**({'engine':b'\x80\x00\x01\x02\x03\x09'} if condition=='engine_change' else {}))
    if condition=='ordinary_unknown':
        neg=site.unknown('vlan_fdb',job=j)
    send(s,cfg,samples(j,neg,t+2,seq))
    assert m.db.get_vlan_fdb('sw')==before
    assert 'resource_lifecycle' not in detail(m,cfg,seq)


def test_ipv6_style_scope_invalid_mac_and_index_rejected():
    for idx in ('10.0.0.0.0.0.0','10.3.0.0.0.0.1','10.2.0.0.0.0.256','010.2.0.0.0.0.1','10.2.0.0.0.0','4294967296.2.0.0.0.0.1'):
        with pytest.raises(ValueError):
            d.fdb_index_scope(idx)
    assert d.fdb_index_scope(INDEX)==('10','02:00:00:00:00:01')


@pytest.mark.parametrize('category',['lldp','cdp','ip_neighbors','routes','identity','interfaces'])
def test_no_extended_negative_authority_for_other_categories(category):
    with pytest.raises(ValueError):
        site.validate_job(spec(category,**{FLAG:True}))


def test_ip_reobserved_changed_mapping_is_not_hardware_identity(setup,monkeypatch):
    m,s,cfg,jobs,t=configure(setup,monkeypatch);j=jobs['ip_neighbors']
    send(s,cfg,samples(j,positive(monkeypatch,j,ipvalues([IP1])),t))
    send(s,cfg,samples(j,invalid(monkeypatch,j),t+2,2))
    entry=(IP1[0],IP1[1],'0200000000ff',3)
    send(s,cfg,samples(j,positive(monkeypatch,j,ipvalues([entry]),ticks=1500),t+3,3))
    event=detail(m,cfg,3)['resource_lifecycle']['events'][0]
    assert event['event']=='reobserved' and event['reason']=='changed_mapping' and event['mapping']['mac']=='02:00:00:00:00:ff'


def test_receipt_disposition_and_bounds_fail_closed(setup,monkeypatch):
    m,s,cfg,jobs,t=configure(setup,monkeypatch);j=jobs['vlan_fdb']
    send(s,cfg,samples(j,positive(monkeypatch,j,fdbvalues([FDB1])),t));send(s,cfg,samples(j,zero(monkeypatch,j),t+2,2))
    conn=m.db.conn
    saved=conn.execute('SELECT resource_ledger FROM site_snmp_history WHERE seq=2').fetchone()['resource_ledger']
    assert ledger.read(saved,'vlan_fdb',disposition='scoped_disappearance',seq=2,observed_at=t+2)
    assert ledger.read(saved,'vlan_fdb',disposition='live') is None
    assert ledger.read(saved,'vlan_fdb',seq=1) is None
    assert ledger.read(saved,'vlan_fdb',observed_at=t) is None
    monkeypatch.setattr(ledger,'LOOKBACK_BYTES',1)
    send(s,cfg,samples(j,positive(monkeypatch,j,fdbvalues([FDB1]),ticks=1500),t+3,3))
    assert 'resource_lifecycle' not in detail(m,cfg,3)  # bounded scan not fabricated


def test_lifecycle_timeline_filter_is_metadata_only_and_site_scoped(setup,monkeypatch):
    m,s,cfg,jobs,t=cfg_extended(setup,monkeypatch);j=jobs['vlan_fdb']
    send(s,cfg,samples(j,positive(monkeypatch,j,fdbvalues([FDB1])),t))
    send(s,cfg,samples(j,neg_fdb(monkeypatch,j),t+2,2))
    send(s,cfg,samples(j,positive(monkeypatch,j,fdbvalues([FDB1]),ticks=1500),t+3,3))
    rows=controller.topology_history(m,'branch',lifecycle_only=True,device='sw')
    assert [r['seq'] for r in rows]==[3,2]
    assert all('resource_ledger' not in r and 'body' not in r for r in rows)
    cursor=(rows[0]['observed_at'],rows[0]['generation'],rows[0]['seq'])
    assert [r['seq'] for r in controller.topology_history(m,'branch',lifecycle_only=True,before=cursor)]==[2]
    assert controller.topology_history(m,'other',lifecycle_only=True)==[]
    assert controller.topology_history(m,'branch',lifecycle_only=True,device='central')==[]


def test_archive_collision_rolls_back_exact_removal(setup,monkeypatch):
    m,s,cfg,jobs,t=cfg_extended(setup,monkeypatch);j=jobs['vlan_fdb']
    send(s,cfg,samples(j,positive(monkeypatch,j,fdbvalues([FDB1])),t));old=m.db.get_vlan_fdb('sw')
    neg=neg_fdb(monkeypatch,j)
    conn=m.db.conn
    conn.execute("INSERT INTO site_snmp_history(site,generation,instance,device,category,job_key,observed_at,seq,body,status,disposition) SELECT site,generation,instance,device,category,job_key,observed_at-3,2,body,status,disposition FROM site_snmp_history WHERE seq=1");conn.commit()
    with pytest.raises(RuntimeError,match='archive collision'):
        send(s,cfg,samples(j,neg,t+2,2))
    assert m.db.get_vlan_fdb('sw')==old and 'resource_lifecycle' not in detail(m,cfg,2)
    assert conn.execute('SELECT COUNT(*) AS n FROM site_snmp_pending').fetchone()['n']==1
