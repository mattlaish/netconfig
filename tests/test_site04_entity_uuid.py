"""RFC 6933 positive UUID acquisition, controller admission and historical search.

Synthetic device responses, real local SQLite and HTTP; no native device proof.
"""
import copy
import time
import uuid
from urllib.parse import urlencode
import pytest
from netconfig import site04_entity as e, site_snmp as site, snmp
from netconfig import site04_durable_inventory as inv, site04_permanent_ledger as ledger
from netconfig import site_snmp_controller as ctrl
from test_site04_entity import assigned, report, fixture_rows
from test_site04_durable_components import configure, emit, scope
from test_site_snmp_controller import setup, assignment, count
from test_site_collectors import console
from test_web_ux import _device

U='7dc53df5-703e-49b3-8670-b1c468f47f1f'
V='e29bd078-0bb2-4be8-bf17-a81c37d8bf98'
W='bcdd3be1-4041-4697-8701-23b4fe8c2c04'

def typed(value):
    return ['bytes', uuid.UUID(value).hex if value is not None else '']

def proof(rows=None,up=100,change=20,values=None,boots=1):
    rows=fixture_rows() if rows is None else rows
    values={2:U} if values is None else values
    r=report(rows,up,change);p=r[e.FIELD];p['identity']['boots']=boots
    p[e.UUID_FIELD]=dict(rows=[[str(i),typed(values.get(i))] for i in sorted(rows)],
                         boundaries=['1.3.6.1.2.1.47.1.1.2']*2)
    return r


def job():
    return dict(assigned(),entity_uuid=True)


@pytest.mark.parametrize('case',['unnegotiated','no_lifecycle','false_flag','v2c','missing_row','duplicate_index',
                               'foreign_index','wrong_type','ascii_uuid','invalid_length','bad_boundary','one_boundary','extra_field'])
def test_refuse_malformed_uuid_contract(case):
    j=job();r=proof();p=r[e.FIELD][e.UUID_FIELD];rows=p['rows']
    if case=='unnegotiated':
        j.pop(e.UUID_FLAG)
    elif case=='no_lifecycle':
        j.pop(e.FLAG)
    elif case=='false_flag':
        j[e.UUID_FLAG]=False
    elif case=='v2c':
        j.update(version='v2c',credential={'community':'fixture'})
    elif case=='missing_row':
        rows.pop()
    elif case=='duplicate_index':
        rows[1][0]='1'
    elif case=='foreign_index':
        rows[-1][0]='6'
    elif case=='wrong_type':
        rows[1][1]=['int',123]
    elif case=='ascii_uuid':
        rows[1][1]=['bytes',U.encode().hex()]
    elif case=='invalid_length':
        rows[1][1]=['bytes','aa'*15]
    elif case=='bad_boundary':
        p['boundaries'][1]=e.UUID_ROOT+'.99'
    elif case=='one_boundary':
        p['boundaries'].pop()
    elif case=='extra_field':
        p['extra']='unexpected'
    with pytest.raises(ValueError):
        site.validate_job(j);site.validate_result(j,[r])


def test_uuid_unknown_and_duplicate_no_candidate():
    r=proof(values={1:U,2:U,3:'00000000-0000-0000-0000-000000000000',5:V})
    assert site.validate_result(job(),[r])==[r]
    p,rows=e.validate(r);v=e.reported_uuids(p,rows)
    assert v['1']==v['2']==dict(reported_uuid=None,reported_uuid_state='ambiguous_duplicate')
    assert v['3']==v['4']==dict(reported_uuid=None,reported_uuid_state='unknown_not_reported')
    assert v['5']==dict(reported_uuid=V,reported_uuid_state='reported_unique_in_view')
    legacy=report();p,rows=e.validate(legacy)
    assert all(x['reported_uuid'] is None and x['reported_uuid_state']=='not_collected_or_unproven' for x in e.reported_uuids(p,rows).values())


@pytest.mark.parametrize('mode',['valid','old','absent','denied','changed','missing','bad_length','extra','epoch'])
def test_actual_collector_uuid_bracket(monkeypatch,mode):
    r=proof();p=r[e.FIELD];pool=[];ids=[];passes=[];engine=b'fixture-engine'
    for name,base in e.COLUMNS.items():
        pool.extend((base.lstrip('.')+'.'+i,e._decode(name,v)) for i,v in p['columns'][name])
    base=list(pool)
    uuids=[(e.UUID_ROOT+'.'+i,bytes.fromhex(v[1])) for i,v in p[e.UUID_FIELD]['rows']]
    if mode=='absent':
        uuids=[]
    if mode=='missing':
        uuids.pop(1)
    if mode=='bad_length':
        uuids[1]=(uuids[1][0],b'x'*15)
    if mode=='extra':
        uuids.append((e.UUID_ROOT+'.99',b''))
    all_rows=sorted(base+uuids,key=lambda x:e.boundary._oid(x[0]))
    def get(host,oids,**kw):
        if e.identity.ENGINE_ID in oids:
            ids.append(1);boot=2 if mode=='epoch' and len(ids)>1 else 1
            kw['v3']._engines[(host,161)]=(engine,boot,100)
            return list(zip(oids,[engine,boot,100+len(ids)], strict=False))
        if oids==[e.LAST_CHANGE]:
            return [(e.LAST_CHANGE,20)]
        return [('.'+o,v) for o,v in r['evidence']['local']]
    def nxt(host,params,oids,*args):
        cursor=oids[0].lstrip('.')
        if cursor==e.UUID_ROOT:
            passes.append(1)
        if mode=='denied' and cursor==e.UUID_ROOT:
            raise snmp.SNMPAccessError('fixture')
        for oid,val in all_rows:
            if e.boundary._oid(oid)>e.boundary._oid(cursor):
                if mode=='changed' and len(passes)>1 and cursor.startswith(e.UUID_ROOT) and oid==e.UUID_ROOT+'.2':
                    val=uuid.UUID(V).bytes
                return [('.'+oid,val)]
        return [('.1.3.6.1.2.1.47.1.1.2',1)]
    def walk(h,root,**kw):
        return [(o,v) for o,v in r['evidence']['entity'] if o.startswith(root+'.')]
    monkeypatch.setattr(snmp,'get_oids',get);monkeypatch.setattr(snmp,'_engine_for',lambda *a,**k:engine)
    monkeypatch.setattr(snmp,'getnext_v3',nxt);monkeypatch.setattr(snmp,'walk_subtree',walk)
    actual=site.collect(assigned() if mode=='old' else job())[0]
    assert actual['status']=='observed'
    assert (e.FIELD in actual)==(mode!='epoch'),actual
    if mode!='epoch':
        assert (e.UUID_FIELD in actual[e.FIELD])==(mode=='valid'),actual
    if mode=='old':
        assert not passes
    elif mode=='valid':
        assert len(passes)==2 and e.reported_uuids(*e.validate(actual))['2']['reported_uuid']==U


def enabled_setup(setup,monkeypatch,*,capture=True):
    m,s,cfg,j=configure(setup,monkeypatch)
    old=j['identity'];monkeypatch.setenv(e.UUID_ENV,'1')
    if capture:
        monkeypatch.setenv(ledger.FLAG,'1')
    else:
        monkeypatch.delenv(ledger.FLAG,raising=False)
    assert 'identity' not in assignment(s,cfg,allow_entity_lifecycle=True)
    j=assignment(s,cfg,allow_entity_lifecycle=True,allow_entity_uuid=True)['identity']
    assert j[e.UUID_FLAG] and j['key']!=old['key']
    return m,s,cfg,j


def clock(monkeypatch):
    now=[time.time()+0.01];monkeypatch.setattr(inv.time,'time',lambda:now[0]);return now


def events(m,**kw):
    return [(r,event) for r in ledger.view(m,'branch',**kw)['records'] for event in r['events'] if event['authority']==ledger.UUID_AUTHORITY]


def resource(m,index):
    return next(r for r in scope(m,'identity')['resources'] if r['index']==str(index))


def test_controller_first_reindex_reboot_archive_eviction(setup,monkeypatch):
    m,s,cfg,j=enabled_setup(setup,monkeypatch);now=clock(monkeypatch)
    monkeypatch.setattr(ctrl,'ARCHIVE_ROWS',1)
    emit(s,cfg,j,proof(),1,now[0]);assert resource(m,2)['reported_uuid']==U
    data=events(m,reported_uuid=U);assert len(data)==1
    managed_id=data[0][0]['managed_identity']['managed_id']
    assert data[0][1]['evidence']['receipt']['seq']==1
    now[0]+=1;emit(s,cfg,j,proof(up=120),2,now[0]);assert len(events(m,reported_uuid=U))==1
    new=fixture_rows();new[8]=new.pop(2)
    now[0]+=1;emit(s,cfg,j,proof(new,140,130,{8:U}),3,now[0]);assert resource(m,8)['reported_uuid']==U
    now[0]+=1;emit(s,cfg,j,proof(new,100,20,{8:U},boots=2),4,now[0]);assert scope(m,'identity')['boundary']=='authenticated_epoch_discontinuity'
    assert count(m,'site_snmp_history')==1
    found=events(m,reported_uuid=U,managed_id=managed_id)
    assert [(r['seq'],x['evidence']['index'],x['evidence']['identity']['boots']) for r,x in found]==[(4,'8',2),(3,'8',1),(1,'2',1)]
    assert not events(m,reported_uuid=W)
    assert not ledger.view(m,'other',reported_uuid=U)['records']
    assert [r['seq'] for r,x in events(m,reported_uuid=U,as_of=found[-1][0]['observed_at'])]==[1]


def test_ambiguous_and_missing_do_not_refresh_uuid(setup,monkeypatch):
    m,s,cfg,j=enabled_setup(setup,monkeypatch);now=clock(monkeypatch)
    emit(s,cfg,j,proof(),1,now[0]);assert len(events(m,reported_uuid=U))==1
    now[0]+=1;emit(s,cfg,j,proof(up=120,change=110,values={1:U,2:U}),2,now[0]);assert resource(m,2)['reported_uuid'] is None
    assert resource(m,2)['reported_uuid_state']=='ambiguous_duplicate'
    now[0]+=1;emit(s,cfg,j,report(up=140,change=110),3,now[0]);assert resource(m,2)['reported_uuid'] is None
    assert resource(m,2)['reported_uuid_state']=='not_collected_or_unproven'
    assert len(events(m,reported_uuid=U))==1
    now[0]+=1;emit(s,cfg,j,proof(up=160,change=150),4,now[0]);assert len(events(m,reported_uuid=U))==2


def test_uuid_change_with_stale_last_change_withheld_across_gap(setup,monkeypatch):
    m,s,cfg,j=enabled_setup(setup,monkeypatch);now=clock(monkeypatch)
    emit(s,cfg,j,proof(),1,now[0])
    now[0]+=1;emit(s,cfg,j,report(up=120),2,now[0])
    now[0]+=1;emit(s,cfg,j,proof(up=140,values={2:V}),3,now[0]);r=resource(m,2)
    assert r['observed_seq']==3 and r['reported_uuid'] is None and r['reported_uuid_state']=='uuid_change_continuity_unproven'
    assert not events(m,reported_uuid=V)
    now[0]+=1;emit(s,cfg,j,proof(up=160,change=150,values={2:V}),4,now[0]);assert resource(m,2)['reported_uuid']==V
    assert len(events(m,reported_uuid=V))==1


def test_ledger_toggle_and_atomic_capacity_refusal(setup,monkeypatch):
    m,s,cfg,j=enabled_setup(setup,monkeypatch,capture=False);now=clock(monkeypatch)
    emit(s,cfg,j,proof(),1,now[0]);assert not events(m,reported_uuid=U)
    monkeypatch.setenv(ledger.FLAG,'1');now[0]+=1;emit(s,cfg,j,proof(up=120),2,now[0]);assert len(events(m,reported_uuid=U))==1
    before=dict(m.db.conn.execute(f'SELECT * FROM {inv.TABLE} WHERE site=?',('branch',)).fetchone());monkeypatch.setattr(ledger,'MAX_BATCHES',1);now[0]+=1
    with pytest.raises(RuntimeError,match='capacity exceeded'):
        emit(s,cfg,j,proof(up=140,change=130,values={2:V}),3,now[0])
    assert dict(m.db.conn.execute(f'SELECT * FROM {inv.TABLE} WHERE site=?',('branch',)).fetchone())==before and count(m,'site_snmp_pending')==1
    monkeypatch.setattr(ledger,'MAX_BATCHES',100000);ctrl.project(m,'branch')
    assert resource(m,2)['reported_uuid']==V and len(events(m,reported_uuid=V))==1


def identity_history(setup,monkeypatch):
    m,s,cfg,j=enabled_setup(setup,monkeypatch);emit(s,cfg,j,proof(),1)
    managed_id=events(m,reported_uuid=U)[0][0]['managed_identity']['managed_id']
    m.inv.rename('sw','renamed');j=assignment(s,cfg,allow_entity_lifecycle=True,allow_entity_uuid=True)['identity'];emit(s,cfg,j,proof(),2)
    m.inv.delete('renamed');_device(m,'sw','192.0.2.1',snmp_version='v3',snmp_ref='branch-snmp')
    cfg=s.configure('branch','Branch',['sw'],'tester');cfg['instance']='c'*32
    j=assignment(s,cfg,allow_entity_lifecycle=True,allow_entity_uuid=True)['identity'];emit(s,cfg,j,proof(),1)
    return m,managed_id


def test_exact_uuid_search_separate_managed_ids_and_sparse_pages(setup,monkeypatch):
    m,managed_id=identity_history(setup,monkeypatch)
    assert len(events(m,reported_uuid=U))==3
    assert [r['device'] for r,x in events(m,reported_uuid=U,managed_id=managed_id)]==['renamed','sw']
    monkeypatch.setattr(ledger,'MAX_DISPLAY',1)
    first=ledger.view(m,'branch',reported_uuid=U,managed_id=managed_id)
    assert first['records']==[] and first['truncated'] and first['next_before']
    second=ledger.view(m,'branch',reported_uuid=U,managed_id=managed_id,before=first['next_before'])
    assert second['records'][0]['device']=='renamed' and second['truncated']
    third=ledger.view(m,'branch',reported_uuid=U,managed_id=managed_id,before=second['next_before'])
    assert third['records'][0]['device']=='sw' and not third['truncated']


@pytest.mark.parametrize('value',['bad',U.upper(),'00000000-0000-0000-0000-000000000000'])
def test_invalid_search(setup,value):
    m,_,_=setup
    with pytest.raises(ValueError):
        ledger.view(m,'branch',reported_uuid=value)
    with pytest.raises(ValueError):
        ledger.view(m,'branch','sw',reported_uuid=U)


def test_tampered_uuid_record_binding_refused(setup,monkeypatch):
    m,s,cfg,j=enabled_setup(setup,monkeypatch);emit(s,cfg,j,proof(),1)
    row=m.db.conn.execute(f'SELECT body FROM {ledger.TABLE}').fetchone();data=__import__('json').loads(row['body'])
    data['events'][0]['evidence']['receipt']['seq']=99;body=ledger._dump(data)
    with m.db.conn.transaction():
        m.db.conn.execute(f'UPDATE {ledger.TABLE} SET body=?,digest=?',(body,ledger._digest(body)))
    assert ledger.view(m,'branch',reported_uuid=U)['state']=='invalid_receipt'


def test_uuid_history_admin_http(console,monkeypatch):
    from netconfig.site_collectors import Sites
    m=console.m;m.settings.update(optional_site_collectors=True,optional_site_snmp=True,snmp_poll_interval=60)
    m.vault.create('fixture-only-password',iters=1000);m.unlock_vault('fixture-only-password')
    m.vault.set_secret('branch-snmp',community='fixture-community');_device(m,'sw','192.0.2.1',snmp_version='v2c',snmp_ref='branch-snmp')
    s=Sites(m);cfg=s.configure('branch','Branch',['sw'],'tester');cfg['instance']='b'*32
    m,managed_id=identity_history((m,s,cfg),monkeypatch)
    path='/site-snmp-history?'+urlencode(dict(site='branch',view='permanent-ledger',managed_id=managed_id,reported_uuid=U))
    monkeypatch.setattr(ledger,'MAX_DISPLAY',1)
    code,headers,body=console.request('GET',path,token=console.session())
    assert code==200 and headers['Cache-Control']=='no-store' and 'identity_not_found_in_page' in body and 'Older receipts' in body
    from html import unescape
    import re
    older=unescape(re.search(r'href="([^"]+)">Older receipts',body)[1]);assert 'reported_uuid='+U in older and 'managed_id='+managed_id in older
    assert console.request('GET',older,token=console.session())[0]==200
    assert console.request('GET',path,token=console.session('viewer'))[0]==403
    assert console.request('GET',path+'&device=sw',token=console.session())[0]==400
    code,_,body=console.request('GET','/site-snmp-history?site=branch&view=component-inventory',token=console.session())
    assert code==200 and U in body and 'not physical identity proof' in body
