"""ENTITY lifecycle: reported identities, synthetic SNMP, actual SQLite admission."""
import copy
import time
import pytest
from netconfig import site04_entity as e, site_snmp as site, snmp, topology
from netconfig import site_snmp_controller as ctrl
from test_site_snmp import job
from test_site_snmp_controller import setup, assignment, send, samples
from test_site_collectors import console


def component(cls,parent,pos,serial,model=b'model',manufacturer=b'Acme'):
    return dict(descr=b'component',name=b'component',class_=cls,serial=serial,model=model,parent=parent,position=pos,manufacturer=manufacturer,fru=1)


def fixture_rows():
    return {1:component(3,0,0,b'CHASSIS'),2:component(6,1,1,b'PSU'),3:component(7,1,2,b'FAN'),4:component(9,1,3,b'MODULE'),5:component(10,4,1,b'PORT')}


def assigned():
    return job('identity',version='v3',credential={'username':'fixture','auth_proto':'sha256','auth_pass':'fixture-auth'},chunked=True,positive_vendor_identity=True,entity_lifecycle=True)


def report(rows=None,up=100,change=20):
    rows=fixture_rows() if rows is None else rows
    cols={}; bounds={}; evidence=[]
    for name,base in e.COLUMNS.items():
        root=base.lstrip('.'); cols[name]=[]
        for idx,r in sorted(rows.items()):
            v=r['class_' if name=='class' else name]; typed=['int',v] if type(v) is int else ['bytes',v.hex()]
            cols[name].append([str(idx),typed])
            if name in topology.ENTITY_COLUMNS:
                evidence.append([root+'.'+str(idx),snmp._fmt_value(v)])
        bounds[name]=root.rsplit('.',1)[0]+'.'+str(int(root.rsplit('.',1)[1])+1)
    local={'chassis_id_subtype':'4','chassis_id':'02:00:00:00:00:11','sys_name':'sw','sys_cap_supported':'0x14','sys_cap_enabled':'0x14'}
    return dict(kind='snmp',target='identity',status='observed',value=None,detail='',positive_only=True,evidence={'entity':evidence,'local':[[o.lstrip('.'),local[n]] for n,o in topology.LLDP_LOCAL_IDENTITY.items()]},**{e.FIELD:dict(identity={'engine':'a'*64,'boots':1},uptime_before=up,uptime_after=up+1,last_change=change,columns=cols,boundaries=[bounds.copy(),bounds.copy()])})


def test_wire():
    r=report(); assert site.validate_result(assigned(),[r])==[r]


@pytest.mark.parametrize('change',['unassigned','v2c','noauth','nochunk','no_positive','false_flag','target','boot','engine','uptime','change','missing_column','missing_row','duplicate','index','cycle','orphan','bad_position','bad_class','bad_fru','bad_hex','wrong_type','missing_boundary','inside','raw_mismatch','unknown','oversize'])
def test_wire_refusal(change):
    j=assigned();r=report();p=r[e.FIELD];c=p['columns']
    if change=='unassigned':
        j.pop(e.FLAG)
    elif change=='v2c':
        j.update(version='v2c',credential={'community':'fixture'})
    elif change=='noauth':
        j['credential']={'username':'fixture'}
    elif change=='nochunk':
        j.pop('chunked')
    elif change=='no_positive':
        j.pop('positive_vendor_identity')
    elif change=='false_flag':
        j[e.FLAG]=False
    elif change=='target':
        j['target']='lldp'
    elif change=='boot':
        p['identity']['boots']=True
    elif change=='engine':
        p['identity']['engine']='bad'
    elif change=='uptime':
        p['uptime_after']=99
    elif change=='change':
        p['last_change']=101
    elif change=='missing_column':
        c.pop('parent')
    elif change=='missing_row':
        c['parent'].pop()
    elif change=='duplicate':
        c['parent'].insert(0,copy.deepcopy(c['parent'][0]))
    elif change=='index':
        c['parent'][0][0]='01'
    elif change=='cycle':
        c['parent'][0][1]=['int',5]
    elif change=='orphan':
        c['parent'][1][1]=['int',99]
    elif change=='bad_position':
        c['position'][0][1]=['int',-2]
    elif change=='bad_class':
        c['class'][0][1]=['int',99]
    elif change=='bad_fru':
        c['fru'][0][1]=['int',0]
    elif change=='bad_hex':
        c['manufacturer'][0][1]=['bytes','a']
    elif change=='wrong_type':
        c['parent'][0][1]=['bytes','30']
    elif change=='missing_boundary':
        p['boundaries'].pop()
    elif change=='inside':
        p['boundaries'][0]['parent']=e.COLUMNS['parent'].lstrip('.')+'.99'
    elif change=='raw_mismatch':
        c['serial'][0][1]=['bytes','4141']
    elif change=='unknown':
        r['status']='unknown'
    elif change=='oversize':
        c['manufacturer']=[[str(i),['bytes','41']] for i in range(1,130)]
    with pytest.raises(ValueError):
        site.validate_job(j);site.validate_result(j,[r])


@pytest.mark.parametrize('scenario,expected',[('same','reported_identity_reobserved'),('reindex','reported_identity_reindexed'),('replacement','reported_identity_changed_at_slot'),('move','reported_identity_location_changed_or_unknown'),('missing','not_reobserved_identity_unknown'),('blank','slot_identity_changed_or_unknown'),('duplicate','slot_identity_changed_or_unknown'),('duplicate_old_at_new','slot_identity_changed_or_unknown'),('parent_changed','reported_identity_location_changed_or_unknown'),('unknown_position','reported_identity_location_changed_or_unknown'),('slot_duplicate','not_reobserved_identity_unknown'),('old_blank','reported_identity_unproven'),('epoch',None),('uptime',None),('stale_change',None)])
def test_compare(scenario,expected):
    old=fixture_rows(); new=fixture_rows(); up=120; changed=110
    if scenario=='reindex':
        new[8]=new.pop(2)
    elif scenario=='replacement':
        new[2]['serial']=b'NEW'
    elif scenario=='move':
        new[2]['position']=8
    elif scenario=='missing':
        new.pop(2)
    elif scenario=='blank':
        new[2]['serial']=b''
    elif scenario=='duplicate':
        new[2]['serial']=b'NEW';new[8]=dict(new[2],position=8)
    elif scenario=='duplicate_old_at_new':
        new[2]['serial']=b'NEW';new[8]=dict(old[2],position=8);new[9]=dict(old[2],position=9)
    elif scenario=='parent_changed':
        new[1]['serial']=b'NEW'
    elif scenario=='unknown_position':
        new[2]['position']=-1
    elif scenario=='slot_duplicate':
        new[2]['serial']=b'NEW';new[8]=dict(new[2],serial=b'ANOTHER')
    elif scenario=='old_blank':
        old[2]['serial']=b''
    elif scenario=='uptime':
        up=100;changed=20
    elif scenario=='stale_change':
        new[2]['serial']=b'NEW';changed=20
    a=report(old);b=report(new,up,changed)
    if scenario=='epoch':
        b[e.FIELD]['identity']['boots']=2
    events=e.compare(a,b); assert next((x['state'] for x in events if x['prior_index']=='2'),None)==expected


@pytest.mark.parametrize('mode',['valid','changed','null','epoch','last_change','denied','base_mismatch','partial'])
def test_actual_collect(monkeypatch,mode):
    r=report();p=r[e.FIELD]; pool=[]; ids=[]; changes=[]; scans=[]; engine=b'fixture-engine'
    for name,base in e.COLUMNS.items():
        pool.extend([(base.lstrip('.')+'.'+idx,e._decode(name,val)) for idx,val in p['columns'][name]])
    pool.sort(key=lambda x:e.boundary._oid(x[0]))
    def get(host,oids,**kw):
        if e.identity.ENGINE_ID in oids:
            ids.append(1);boot=2 if mode=='epoch' and len(ids)>1 else 1;kw['v3']._engines[(host,161)]=(engine,boot,100)
            return list(zip(oids,[engine,boot,100+len(ids)], strict=False))
        if oids==[e.LAST_CHANGE]:
            changes.append(1);return [(e.LAST_CHANGE,20+len(changes) if mode=='last_change' else 20)]
        return [('.'+o,v) for o,v in r['evidence']['local']]
    def next_(host,params,oids,*args):
        cursor=oids[0].lstrip('.')
        if cursor==e.COLUMNS['descr'].lstrip('.'):
            scans.append(1)
        if mode=='denied':
            raise snmp.SNMPAccessError('fixture')
        for oid,val in pool:
            if e.boundary._oid(oid)>e.boundary._oid(cursor):
                if mode=='changed' and len(scans)>1 and isinstance(val,bytes):
                    val=b'changed'
                return [('.'+oid,val)]
        return [('.1.3.6.1.2.1.47.1.1.2',None if mode=='null' else 1)]
    def walk(h,root,**kw):
        vals=[(o,v) for o,v in r['evidence']['entity'] if o.startswith(root+'.')]
        if mode=='base_mismatch' and root==e.COLUMNS['serial'].lstrip('.'):
            return [(o,'different') for o,v in vals]
        if mode=='partial' and root==e.COLUMNS['serial'].lstrip('.'):
            return vals[:-1]
        return vals
    monkeypatch.setattr(snmp,'get_oids',get);monkeypatch.setattr(snmp,'_engine_for',lambda *a,**k:engine);monkeypatch.setattr(snmp,'getnext_v3',next_);monkeypatch.setattr(snmp,'walk_subtree',walk)
    actual=site.collect(assigned())[0];assert (e.FIELD in actual)==(mode=='valid'),actual


def configure(setup,monkeypatch):
    m,s,cfg=setup;m.vault.set_secret('branch-snmp',snmp_user='fixture',snmp_auth_proto='sha256',snmp_auth_pass='fixture-auth');m.inv.upsert(name='sw',snmp_version='v3')
    monkeypatch.setenv('NETCONFIG_SITE04_POSITIVE_VENDOR_IDENTITY','1');monkeypatch.setenv(e.ENV,'1')
    assert 'identity' not in assignment(s,cfg)
    j=assignment(s,cfg,allow_entity_lifecycle=True)['identity'];assert j[e.FLAG]
    return m,s,cfg,j


@pytest.mark.parametrize('scenario',['replacement','unknown','late','epoch','rotated'])
def test_controller_history(setup,monkeypatch,scenario):
    m,s,cfg,j=configure(setup,monkeypatch);t=time.time()-30
    assert send(s,cfg,samples(j,[report()],t))['ack']==1
    seq=2
    if scenario=='unknown':
        assert send(s,cfg,samples(j,site.unknown('identity',reason='timeout'),t+1,2))['ack']==2;seq=3
    if scenario=='late':
        assert send(s,cfg,samples(j,site.unknown('identity',reason='timeout'),t-1,2))['ack']==2;seq=3
    if scenario=='rotated':
        m.vault.set_secret('branch-snmp',snmp_user='fixture',snmp_auth_proto='sha256',snmp_auth_pass='new-fixture');j=assignment(s,cfg,allow_entity_lifecycle=True)['identity']
    new=fixture_rows();new[2]['serial']=b'NEW';r=report(new,120,110)
    if scenario=='epoch':
        r[e.FIELD]['identity']['boots']=2
    assert send(s,cfg,samples(j,[r],t+2,seq))['ack']==seq
    v=ctrl.topology_history_detail(m,cfg['site'],cfg['generation'],seq)['entity_lifecycle']
    assert len(v['components'])==5
    assert any(x['state']=='reported_identity_changed_at_slot' for x in v['events'])==(scenario=='replacement')
    assert v['prior_seq']==(1 if scenario=='replacement' else None)



def test_admin_history_view(console,monkeypatch):
    from netconfig.site_collectors import Sites
    from test_web_ux import _device
    m=console.m;m.settings.update(optional_site_collectors=True,optional_site_snmp=True,snmp_poll_interval=60)
    m.vault.create('fixture-only-password',iters=1000);m.unlock_vault('fixture-only-password')
    m.vault.set_secret('branch-snmp',snmp_user='fixture',snmp_auth_proto='sha256',snmp_auth_pass='fixture-auth')
    _device(m,'sw','192.0.2.1',snmp_version='v3',snmp_ref='branch-snmp');s=Sites(m);cfg=s.configure('branch','Branch',['sw'],'tester');cfg['instance']='b'*32
    monkeypatch.setenv('NETCONFIG_SITE04_POSITIVE_VENDOR_IDENTITY','1');monkeypatch.setenv(e.ENV,'1')
    j=assignment(s,cfg,allow_entity_lifecycle=True)['identity'];t=time.time()-25
    new=fixture_rows();new[2]['serial']=b'NEW'
    for seq,r in enumerate((report(),report(new,120,110)),1):
        assert send(s,cfg,samples(j,[r],t+seq,seq))['ack']==seq
    path=f'/site-snmp-history?site=branch&generation={cfg["generation"]}&seq=2'
    status,headers,body=console.request('GET',path,token=console.session())
    assert status==200 and headers['Cache-Control']=='no-store' and 'Historical ENTITY component lifecycle' in body
    assert 'reported_identity_changed_at_slot' in body and 'power supply' in body and 'fixture-auth' not in body
    assert console.request('GET',path,token=console.session('viewer'))[0]==403


def test_resource_only_component_view_without_canonical_chassis(setup,monkeypatch):
    m,s,cfg,j=configure(setup,monkeypatch);t=time.time()-30
    rows=fixture_rows();rows[1]['serial']=b''
    for seq,r in enumerate((report(rows),report(rows,120,20)),1):
        assert send(s,cfg,samples(j,[r],t+seq,seq))['ack']==seq
    v=ctrl.topology_history_detail(m,cfg['site'],cfg['generation'],2)
    assert v['disposition']=='identity_resource_only' and v['entity_lifecycle']['prior_seq']==1
    assert v['entity_lifecycle']['events'][0]['state']=='reported_identity_unproven'


def test_parent_reindex_and_child_continuity():
    old=fixture_rows();new=fixture_rows();new[11]=new.pop(1)
    for r in new.values():
        if r['parent']==1:
            r['parent']=11
    events=e.compare(report(old),report(new,120,110))
    assert next(x for x in events if x['prior_index']=='2')['state']=='reported_identity_reobserved'
    assert next(x for x in events if x['prior_index']=='1')['state']=='reported_identity_reindexed'


def test_duplicate_ancestor_slot_no_replacement():
    old=fixture_rows();new=fixture_rows();new[5]['serial']=b'NEW';new[9]=dict(new[4],serial=b'OTHER')
    events=e.compare(report(old),report(new,120,110))
    assert next(x for x in events if x['prior_index']=='5')['state']=='not_reobserved_identity_unknown'


def test_no_extra_probes_after_failed_base(monkeypatch):
    monkeypatch.setattr(e.identity,'identity_sample',lambda *a:({'engine':'a'*64,'boots':1},100))
    monkeypatch.setattr(e,'_last_change',lambda *a:20)
    monkeypatch.setattr(e,'_sample',lambda *a:pytest.fail('No extra probes after failed base'))
    rows=site.unknown('identity',reason='timeout')
    assert e.collect(assigned(),lambda *a:copy.deepcopy(rows))==rows
