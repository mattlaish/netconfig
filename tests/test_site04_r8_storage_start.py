"""Scratch journal, approved transfer, CIB and platform doubles. No live resources."""
import copy
from contextlib import contextmanager
import time
import xml.etree.ElementTree as ET
import pytest
from netconfig import r8_storage_start as a, r8_cluster_stop as s, r8_cluster_fence as f
from netconfig import r8_publish as p, r8_custody as c, r8_quarantine as q, r8_layout as l
from netconfig import r8_cluster_plan as cluster, r8_precommit as pre, r8_transfer as t
from netconfig import r8_fence_observation as b, r8_ocf as ocf, r8_retirement_distribution as d
from test_site04_r8_fence_cluster_plan import CLUSTER_PLAN, plan_for, NEXT_BOOT
from test_site04_r8_cluster_fence import report
from test_site04_r8_custody import HIGH, REC
from test_site04_r8_layout_hold import PLAN as LAYOUT
from test_site04_r8_cluster_stop import OWNER
from test_site04_r8_retirement_distribution import INVENTORY

sha=s.digest


def config(craw, owner, retired, role='Stopped',maintenance=False):
    root=ET.Element('configuration'); rs=ET.SubElement(root,'resources'); group=a.held_group(craw,sha(craw),maintenance=maintenance)
    group.find('meta_attributes/nvpair').set('value',role); rs.append(group)
    ET.SubElement(rs,'primitive',{'id':'fence-ipmi','class':'stonith','type':'fence_ipmilan'})
    cons=ET.SubElement(root,'constraints')
    for node,score,ident in ((owner,'INFINITY','place-new'),(retired,'-INFINITY','ban-old')):
        ET.SubElement(cons,'rsc_location',{'id':ident,'rsc':s.GROUP,'node':node,'score':score})
    return ET.tostring(root)


def running_report(obs,count):
    root=ET.fromstring(report(obs,offline=True)); tree=root.find('crm_mon')
    owner=obs['target']['owner']; node=next(n for n in tree.findall('nodes/node') if n.get('name')==owner)
    node.set('resources_running',str(count))
    for row in tree.findall('resources/group/resource')[:count]:
        row.attrib.update(role='Started',active='true',nodes_running_on='1'); ET.SubElement(row,'node',{'name':owner})
    return ET.tostring(root)


@pytest.fixture
def lab(tmp_path,monkeypatch):
    state=tmp_path/'custody'; state.mkdir(mode=0o700); state.chmod(0o700)
    def write(name,value):
        target=state/name; target.write_bytes(value if isinstance(value,bytes) else p.canonical(value)); target.chmod(0o600)
    craw=p.canonical(CLUSTER_PLAN); lraw=p.canonical(LAYOUT|{'cluster_plan_sha256':sha(craw)})
    inv=INVENTORY|{'epoch':9,'authority_id':REC['authority_id']}; iraw=p.canonical(inv)
    successor=REC|{'epoch':9,'previous_epoch':8,'owner':'node-b','boot_id':NEXT_BOOT,'writer_exclusion_sha256':sha(iraw)}
    obs=plan_for(successor); opin=sha(p.canonical(obs)); now=time.time_ns()
    fp={'schema':1,'observation_plan_sha256':opin,'cluster_plan_sha256':sha(craw),'configuration_sha256':'f'*64}
    execution={'schema':1,'state':'cluster_power_off_observed','plan':fp,'plan_sha256':sha(p.canonical(fp)),
               'observation_plan_sha256':opin,'intent_ns':now-10,'observed_ns':now-9,**f.FLAGS}
    eraw=p.canonical({'kind':b.KIND,'plan':obs,'plan_sha256':opin,'observations':[{'power':'off','utc_ns':now-8},{'power':'off','utc_ns':now-7}],
                      'elapsed_ns':1,'state':'bmc_reported_off_twice','cluster_execution':execution,**b.FLAGS})
    successor['fencing_evidence_sha256']=sha(eraw)
    high=c.checkpoint(HIGH)|{'epoch':9,'min_revision':c.integer(HIGH['min_revision'])+10,'record_sha256':c.digest(successor)}
    bundle={'schema':1,'prior_checkpoint':c.checkpoint(HIGH),'prior_revision':c.integer(HIGH['min_revision']),
            'prior_mod_revision':c.integer(HIGH['min_revision']),'successor':successor,'committed_checkpoint':high,
            'state':'remote_commit_observed','precommit_sha256':'a'*64,**t.FALSE_AUTHORITY}
    trpin=sha(p.canonical(bundle)); tr={'schema':1,'transfer_sha256':trpin,'bundle':bundle}
    rows=[pre.receipt(pre.post_base(inv,high,group,row['machine_id']),NEXT_BOOT,phase='postcommit') for group in ('endpoints','gateways') for row in inv[group]]
    post=p.canonical({'schema':1,'receipts':rows})
    review={'state':'retirement_prerequisites_observed','checkpoint':high,'precommit_sha256':'a'*64,'postcommit_sha256':sha(post),
            'retired_owner_power':{'state':'bmc_reported_off_twice','execution_sha256':sha(p.canonical(execution)),'observed_ns':[now-4,now-3]},**pre.FLAGS}
    o=OWNER|{'node':'node-b','active_owner':'node-b','boot_id':NEXT_BOOT,'checkpoint_sha256':high['record_sha256'],
             **{k:CLUSTER_PLAN[k] for k in ('vg_uuid','lv_uuid','mountpoint','postgres_unit')}}
    oraw=p.canonical(o); plan={'schema':1,'cluster_plan_sha256':sha(craw),'layout_plan_sha256':sha(lraw),'owner_plan_sha256':sha(oraw),
                              'configuration_sha256':s.fingerprint(ET.fromstring(config(craw,o['node'],REC['owner']))),
                              'review_sha256':sha(p.canonical(review)),'transfer_sha256':trpin,'retired_owner':REC['owner']}
    pin=sha(p.canonical(plan))
    for name,value in ((a.PLAN,plan),(cluster.PLAN,craw),(l.PLAN,lraw),(q.OWNER_PLAN,oraw),(p.CHECKPOINT,high),
                       (pre.REQUIRED,{'schema':2,'required':True}),(f'transfer-receipt-{high["epoch"]}.json',tr),
                       ('fencing-evidence.bin',eraw),(a.REVIEW,review),(d.SOURCE,iraw),(pre.POST_BUNDLE,post)):
        write(name,value)
    real_lock=p.locked_state
    @contextmanager
    def lock(path):
        assert str(path)==CLUSTER_PLAN['state_dir']
        with real_lock(state) as fd:
            yield fd
    monkeypatch.setattr(p,'locked_state',lock)
    monkeypatch.setattr(pre,'protected_publication_state',lambda *_:None)
    monkeypatch.setattr(q,'local_node',lambda _:None)
    monkeypatch.setattr(q,'verify_authority',lambda *_a,**_kw:high)
    monkeypatch.setattr(l,'verify_service_files',lambda *_a,**_kw:l.prepared_hold_sha(plan['layout_plan_sha256']))
    monkeypatch.setattr(s,'stopped_units',lambda _:None)
    monkeypatch.setattr(s,'stopped_local',lambda *_a,**_kw:None)
    monkeypatch.setattr(q,'read_owner_storage',lambda _:{'device':'253:1','mountpoint':o['mountpoint']})
    monkeypatch.setattr(a.time,'sleep',lambda _:None)
    model={'role':'Stopped','count':0,'calls':[],'error':None,'badconfig':False,'complete':True,'repower':False,'maintenance':False,'pg_prestarts':0}
    def run(tool,*args):
        if tool=='cibadmin':
            result=config(craw,o['node'],REC['owner'],model['role'],maintenance=model['maintenance'])
            return result.replace(b'INFINITY',b'1000') if model['badconfig'] else result
        assert tool=='crm_resource'; role=args[-1]; assert role in ('Started','Stopped')
        assert args[:-1]==('--resource',s.GROUP,'--set-parameter','target-role','--meta','--set-name',s.SET_ID,'--nvpair',s.PAIR_ID,'--parameter-value')
        # Crucial: OCF must be able to acquire the actual checkpoint lock during scheduling.
        with lock(CLUSTER_PLAN['state_dir']) as fd:
            assert p.exists(fd,f'storage-{"start" if role=="Started" else "stop"}-intent-9.json')
            model['role']=role; model['count']=(3 if role=='Started' else 0) if model['complete'] else 1
            if role=='Started':
                a.guard(fd,CLUSTER_PLAN['state_dir'],{'checkpoint':high})
        model['calls'].append(role)
        if role=='Started' and model['maintenance'] and model['complete']:
            a.postgres_prestart(CLUSTER_PLAN['state_dir']); model['pg_prestarts']+=1; model['count']=4
        if model['error']:
            raise model['error']
        return b''
    monkeypatch.setattr(s,'run',run)
    def crm(*_):
        raw=running_report(obs,model['count'])
        if model['repower']:
            root=ET.fromstring(raw); next(n for n in root.findall('crm_mon/nodes/node') if n.get('name')==REC['owner']).set('online','true'); raw=ET.tostring(root)
        return raw
    monkeypatch.setattr(q,'run',crm)
    return dict(state=state,write=write,plan=plan,pin=pin,review=review,model=model,high=high,owner=o,craw=craw,obs=obs,lock=lock)


def run(lab,**kw):
    return a.execute(CLUSTER_PLAN['state_dir'],lab['pin'],**kw)


def repin(lab,**changes):
    lab['plan'].update(changes); lab['write'](a.PLAN,lab['plan']); lab['pin']=sha(p.canonical(lab['plan']))


def test_start_and_stop(lab):
    out=run(lab); assert out['resources']==list(a.PREFIX) and all(out[k] is False for k in a.FLAGS)
    assert lab['model']['calls']==['Started']
    with pytest.raises(ValueError):
        run(lab)
    assert run(lab,shutdown=True)['state']=='storage_stop_observed'
    assert lab['model']['calls']==['Started','Stopped']
    with pytest.raises(ValueError):
        run(lab)


def test_uncertain_start_reconciles(lab):
    lab['model']['error']=TimeoutError()
    with pytest.raises(TimeoutError):
        run(lab)
    with pytest.raises(ValueError):
        run(lab)
    assert run(lab,reconcile=True)['state']=='storage_start_observed'
    assert lab['model']['calls']==['Started']


def test_uncertain_stop_reconciles(lab):
    run(lab);lab['model']['error']=TimeoutError()
    with pytest.raises(TimeoutError):
        run(lab,shutdown=True)
    assert run(lab,shutdown=True,reconcile=True)['state']=='storage_stop_observed'
    assert lab['model']['calls']==['Started','Stopped']


def test_stop_with_unavailable_authority(lab,monkeypatch):
    run(lab)
    def down(*a,**kw):
        raise OSError('unavailable')
    monkeypatch.setattr(q,'verify_authority',down)
    assert run(lab,shutdown=True)['state']=='storage_stop_observed'


def test_partial_start_can_stop(lab):
    lab['model']['complete']=False
    with pytest.raises(ValueError):
        run(lab)
    assert not (lab['state']/'storage-start-receipt-9.json').exists()
    lab['model']['complete']=True
    assert run(lab,shutdown=True)['state']=='storage_stop_observed'


@pytest.mark.parametrize('change',['wrong-pin','profile','badconfig','repower','writer-running','stale','future','wrong-review','missing-post','changed-post','transfer','fence','conflict','active'])
def test_preflight_refusal(lab,change):
    m=lab['model']
    if change=='wrong-pin':
        lab['pin']='0'*64
    elif change=='profile':
        lab['write'](pre.REQUIRED,{'schema':1,'required':True})
    elif change=='badconfig':
        m['badconfig']=True
    elif change=='repower':
        m['repower']=True
    elif change=='writer-running':
        m['count']=4
    elif change=='active':
        m['count']=1
    elif change in ('stale','future','wrong-review'):
        r=lab['review']; power=r['retired_owner_power']; n=time.time_ns()
        if change=='stale':
            power['observed_ns']=[n-pre.MAX_AGE_NS-100,n-pre.MAX_AGE_NS-99]
        if change=='future':
            power['observed_ns']=[n+10**10,n+10**10]
        if change=='wrong-review':
            power['execution_sha256']='0'*64
        lab['write'](a.REVIEW,r); repin(lab,review_sha256=sha(p.canonical(r)))
    elif change=='missing-post':
        (lab['state']/pre.POST_BUNDLE).unlink()
    elif change=='changed-post':
        lab['write'](pre.POST_BUNDLE,b'bad')
    elif change=='transfer':
        repin(lab,transfer_sha256='0'*64)
    elif change=='fence':
        lab['write']('fencing-evidence.bin',b'bad')
    elif change=='conflict':
        lab['write']('database-retirement-intent-9.json',{})
    with pytest.raises((ValueError,OSError)):
        run(lab)
    assert m['calls']==[] and not (lab['state']/'storage-start-intent-9.json').exists()


@pytest.mark.parametrize('change',['no-ban','web-start','no-stop-policy','extra-resource','wrong-owner'])
def test_config_refuses_even_with_new_approval(lab,change):
    raw=config(lab['craw'],lab['owner']['node'],REC['owner']); root=ET.fromstring(raw)
    if change=='no-ban':
        root.find('constraints').remove(root.findall('constraints/rsc_location')[1])
    elif change=='web-start':
        root.findall('resources/group/primitive')[-1].find("meta_attributes/nvpair[@name='target-role']").set('value','Started')
    elif change=='no-stop-policy':
        del root.find('resources/group/primitive/operations/op').attrib['on-fail']
    elif change=='extra-resource':
        ET.SubElement(root.find('resources'),'primitive',{'id':'other','class':'systemd'})
    elif change=='wrong-owner':
        root.find('constraints/rsc_location').set('node','other')
    plan=lab['plan']|{'configuration_sha256':s.fingerprint(root)}
    with pytest.raises(ValueError):
        a.configuration(ET.tostring(root),lab['craw'],plan,lab['owner'])


def test_guard_expiry_and_stop_after_expiry(lab,monkeypatch):
    run(lab); now=time.time_ns(); monkeypatch.setattr(a.time,'time_ns',lambda:now+pre.MAX_AGE_NS+10**9)
    with lab['lock'](CLUSTER_PLAN['state_dir']) as fd:
        with pytest.raises(ValueError):
            a.guard(fd,CLUSTER_PLAN['state_dir'],{'checkpoint':lab['high']})
    assert run(lab,shutdown=True)['state']=='storage_stop_observed'


def test_guard_wrong_checkpoint(lab):
    run(lab)
    with lab['lock'](CLUSTER_PLAN['state_dir']) as fd:
        with pytest.raises(ValueError):
            a.guard(fd,CLUSTER_PLAN['state_dir'],{'checkpoint':HIGH})


def test_stop_request_even_if_repowered(lab):
    run(lab);lab['model']['repower']=True
    with pytest.raises(ValueError):
        run(lab,shutdown=True)
    assert lab['model']['calls']==['Started','Stopped'] and not (lab['state']/'storage-stop-receipt-9.json').exists()


def test_guard_no_intent(lab):
    lab['model']['role']='Started'
    with lab['lock'](CLUSTER_PLAN['state_dir']) as fd:
        with pytest.raises(OSError):
            a.guard(fd,CLUSTER_PLAN['state_dir'],{'checkpoint':lab['high']})


def enable_pg(lab,monkeypatch):
    from netconfig import r8_db_retire as db
    plan={'schema':1,'layout_plan_sha256':lab['plan']['layout_plan_sha256'],'owner_plan_sha256':lab['plan']['owner_plan_sha256'],
          'checkpoint_sha256':lab['high']['record_sha256'],'system_identifier':'123456789123456789','timeline_id':1,'database_oid':16384,'role_oid':16385}
    lab['write'](db.PLAN,plan)
    repin(lab,schema=2,database_plan_sha256=sha(p.canonical(plan)),
          configuration_sha256=s.fingerprint(ET.fromstring(config(lab['craw'],lab['owner']['node'],REC['owner'],maintenance=True))))
    lab['model']['maintenance']=True
    observations=[]
    def files(*_a,**kw):
        observations.append(('files',kw.get('running',False)));return {'device':'253:1'}
    monkeypatch.setattr(a,'maintenance_files',files)
    monkeypatch.setattr(a,'offline_lineage',lambda *_:observations.append(('control',False)))
    monkeypatch.setattr(a,'running_postgres',lambda _: {'MainPID':'45'})
    def sql(l,script):
        assert 'ALTER ROLE' not in script and 'READ ONLY' in script and 'rolcanlogin IS FALSE' in script
        observations.append(('SQL',True)); return lab['model'].get('sql','nologin')
    monkeypatch.setattr(db,'run_psql',sql)
    return observations,plan


def test_maintenance_start_and_stop(lab,monkeypatch):
    observations,_=enable_pg(lab,monkeypatch)
    result=run(lab)
    assert result['resources']==list(s.IDS[:4]) and result['maintenance_application_nologin_observed']
    assert result['writer_admission'] is False and lab['model']['pg_prestarts']==1
    assert ('control',False) in observations and ('SQL',True) in observations and ('files',True) in observations
    assert run(lab,shutdown=True)['resources']==[]
    assert lab['model']['calls']==['Started','Stopped']


def test_maintenance_sql_login_refused_and_stop(lab,monkeypatch):
    enable_pg(lab,monkeypatch); lab['model']['sql']='login'
    with pytest.raises(ValueError):
        run(lab)
    assert lab['model']['calls']==['Started'] and not (lab['state']/'storage-start-receipt-9.json').exists()
    assert run(lab,shutdown=True)['state']=='storage_stop_observed'


def test_maintenance_control_data_wrong(lab,monkeypatch):
    enable_pg(lab,monkeypatch)
    def wrong(*_):
        raise ValueError('Wrong system identifier')
    monkeypatch.setattr(a,'offline_lineage',wrong)
    with pytest.raises(ValueError):
        run(lab)
    assert lab['model']['calls']==['Started'] and lab['model']['count']==3 and not (lab['state']/'storage-start-receipt-9.json').exists()
    assert run(lab,shutdown=True)['state']=='storage_stop_observed'


def test_maintenance_prestart_refuses_without_intent(lab,monkeypatch):
    enable_pg(lab,monkeypatch); lab['model'].update(role='Started',count=3)
    with pytest.raises(OSError):
        a.postgres_prestart(CLUSTER_PLAN['state_dir'])


def test_maintenance_prestart_refuses_storage_only(lab):
    with pytest.raises(ValueError):
        a.postgres_prestart(CLUSTER_PLAN['state_dir'])


def test_maintenance_plan_lineage_binding(lab,monkeypatch):
    from netconfig import r8_db_retire as db
    _,plan=enable_pg(lab,monkeypatch); lab['write'](db.PLAN,plan|{'role_oid':1234})
    with pytest.raises(ValueError):
        run(lab)
    assert lab['model']['calls']==[]


@pytest.mark.parametrize('change',['none','system','timeline','state','duplicate','malformed'])
def test_offline_lineage(lab,monkeypatch,change):
    import subprocess
    _,plan=enable_pg(lab,monkeypatch)
    # Restore actual function after setup replaced it; import implementation
    # via fixture's pre-monkeypatch callable captured below.
    monkeypatch.setattr(a,'offline_lineage',ORIGINAL_LINEAGE)
    raw=b"Database system identifier: 123456789123456789\nDatabase cluster state: shut down\nLatest checkpoint's TimeLineID: 1\n"
    if change=='system':
        raw=raw.replace(b'123456789123456789',b'999')
    elif change=='timeline':
        raw=raw.replace(b'TimeLineID: 1',b'TimeLineID: 2')
    elif change=='state':
        raw=raw.replace(b'shut down',b'in production')
    elif change=='duplicate':
        raw+=b'Database cluster state: shut down\n'
    elif change=='malformed':
        raw+=b'bad\n'
    def command(args,**kw):
        assert args==['/usr/sbin/runuser','-u','postgres','--','/usr/pgsql-17/bin/pg_controldata','/srv/netconfig-ha/postgresql']
        assert kw['env']=={'PATH':'/usr/sbin:/usr/bin','LANG':'C','LC_ALL':'C'} and kw['check']
        return subprocess.CompletedProcess(args,0,raw,b'')
    monkeypatch.setattr(a.subprocess,'run',command)
    if change=='none':
        a.offline_lineage(LAYOUT,CLUSTER_PLAN,plan)
    else:
        with pytest.raises(ValueError):
            a.offline_lineage(LAYOUT,CLUSTER_PLAN,plan)


ORIGINAL_LINEAGE=a.offline_lineage


def test_maintenance_dropin_is_narrow():
    data=l.maintenance_dropin(LAYOUT,CLUSTER_PLAN)
    assert b'User=postgres\nGroup=postgres\n' in data
    assert b'ExecStart=/usr/pgsql-17/bin/postgres -D /srv/netconfig-ha/postgresql' in data
    assert b'ExecStartPre=+/usr/bin/python3 -I' in data and b'--verify-postgres-start' in data
    assert b'RefuseManualStart=no' in data and b'Restart=no' in data
    assert l.maintenance_hba()==b'# R8 held PostgreSQL maintenance only; no application ingress\nlocal all postgres peer\nlocal all all reject\nhost all all 0.0.0.0/0 reject\nhost all all ::/0 reject\n'


def test_maintenance_prestart_one_shot(lab,monkeypatch):
    enable_pg(lab,monkeypatch); run(lab)
    assert (lab['state']/'storage-postgres-permit-9.json').exists()
    lab['model']['count']=3
    with pytest.raises(ValueError):
        a.postgres_prestart(CLUSTER_PLAN['state_dir'])


def test_maintenance_guard_refuses_missing_permit(lab,monkeypatch):
    enable_pg(lab,monkeypatch);run(lab)
    (lab['state']/'storage-postgres-permit-9.json').unlink()
    with lab['lock'](CLUSTER_PLAN['state_dir']) as fd:
        with pytest.raises(OSError):
            a.guard(fd,CLUSTER_PLAN['state_dir'],{'checkpoint':lab['high']})


def test_required_ocf_profile_refuses_missing_plan(lab):
    (lab['state']/a.PLAN).unlink()
    with lab['lock'](CLUSTER_PLAN['state_dir']) as fd:
        a.guard(fd,CLUSTER_PLAN['state_dir'],{'checkpoint':lab['high']})  # legacy unchanged
        with pytest.raises(ValueError):
            a.guard(fd,CLUSTER_PLAN['state_dir'],{'checkpoint':lab['high']},required=True)


def test_stop_already_stopped_no_repeat_command(lab):
    run(lab);lab['model'].update(role='Stopped',count=0)
    assert run(lab,shutdown=True)['state']=='storage_stop_observed'
    assert lab['model']['calls']==['Started']


@pytest.mark.parametrize('vg_owner,allowed',[('node-a',True),('node-b',True),('',True),('other',False)])
def test_inactive_vg_prior_owner_allowed_only_for_held_start(monkeypatch,vg_owner,allowed):
    from test_site04_r8_quarantine import lv_report,MOUNT
    from pathlib import Path
    owner=OWNER|{'node':'node-b','active_owner':'node-b','mountpoint':CLUSTER_PLAN['mountpoint']}
    monkeypatch.setattr(s,'stopped_units',lambda _:None)
    monkeypatch.setattr(q,'local_system_id',lambda _:owner['node'])
    monkeypatch.setattr(q,'run',lambda *a:lv_report(vg_sysid=vg_owner))
    monkeypatch.setattr(q,'host_mountinfo',lambda:MOUNT)
    monkeypatch.setattr(Path,'glob',lambda self,pattern:iter(()))
    if allowed:
        s.stopped_local(owner,retired_owner='node-a')
    else:
        with pytest.raises(ValueError):
            s.stopped_local(owner,retired_owner='node-a')
    if vg_owner not in ('','node-b'):
        with pytest.raises(ValueError):
            s.stopped_local(owner)
