"""Scratch filesystem and command doubles only; never control a real cluster."""
import copy
from contextlib import contextmanager
import hashlib
import subprocess
import time
import xml.etree.ElementTree as ET

import pytest
from netconfig import r8_cluster_fence as f, r8_fence_observation as b, r8_publish as p
from netconfig import r8_cluster_stop as s, r8_cluster_plan as cluster, r8_custody as c
from test_site04_r8_fence_cluster_plan import prepared as bmc_prepared, bind, CLUSTER_PLAN, plan_for
from test_site04_r8_publication import provision
from test_site04_r8_custody import REC, HIGH
from test_site04_r8_cluster_stop import status


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def config():
    root=ET.Element('configuration'); rs=ET.SubElement(root,'resources')
    raw=p.canonical(CLUSTER_PLAN); rs.append(ET.fromstring(cluster.render(raw,sha(raw))))
    ET.SubElement(rs,'primitive',{'id':'fence-ipmi','class':'stonith','type':'fence_ipmilan'})
    return ET.tostring(root)


def report(obs,offline=False):
    root=ET.fromstring(status(0)); tree=root.find('crm_mon'); ns=tree.find('nodes')
    old=ns.find('node'); old.set('name',obs['retired_owner']); old.set('standby','true'); old.set('online','false' if offline else 'true')
    new=copy.deepcopy(old); new.set('name',obs['target']['owner']); new.set('standby','false'); new.set('online','true'); ns.append(new)
    ET.SubElement(tree.find('resources'),'resource',{'id':'fence-ipmi','managed':'true','failed':'false','blocked':'false','orphaned':'false','role':'Stopped','active':'false','nodes_running_on':'0'})
    return ET.tostring(root)


@pytest.fixture
def setup(bmc_prepared,monkeypatch):
    d=bmc_prepared; state=d['state']; obs=d['plan']; config_raw=config(); craw=p.canonical(CLUSTER_PLAN)
    fp={'schema':1,'observation_plan_sha256':d['confirm'],'cluster_plan_sha256':sha(craw),'configuration_sha256':s.fingerprint(ET.fromstring(config_raw))}
    d['write'](f.PLAN,fp); d['write'](cluster.PLAN,craw)
    model={'offline':False,'calls':[],'config':config_raw,'error':None,'drain':True}
    real_lock=p.locked_state
    @contextmanager
    def lock(path):
        with real_lock(str(state) if path==CLUSTER_PLAN['state_dir'] else path) as fd:
            yield fd
    @contextmanager
    def fake_root(path):
        yield None
    monkeypatch.setattr(p,'locked_state',lock)
    monkeypatch.setattr('netconfig.r8_layout.root_directory',fake_root)
    monkeypatch.setattr(f,'protected_publication_state',lambda *a:None)
    monkeypatch.setattr('netconfig.r8_precommit.protected_publication_state',lambda *a:None)
    monkeypatch.setattr(f,'identity',lambda *a:None)
    monkeypatch.setattr(f.transfer,'verify_remote',lambda *a:{'record':REC,'mod_revision':HIGH['min_revision']})
    monkeypatch.setattr(s,'run',lambda *a:model['config'])
    monkeypatch.setattr(f.q,'run',lambda *a:report(obs,model['offline']))
    def off(node):
        assert (state/f'cluster-fence-intent-{HIGH["epoch"]}.json').is_file()
        model['calls'].append(node)
        if model['drain']:
            model['offline']=True
        if model['error']:
            raise model['error']
    monkeypatch.setattr(f,'request_off',off)
    return d,model,sha(p.canonical(fp))


def run(setup,**kw):
    d,_,pin=setup
    return f.execute(CLUSTER_PLAN['state_dir'],pin,**kw)


def test_execute_and_bound_publication(setup):
    d,m,pin=setup; out=run(setup)
    assert m['calls']==[REC['owner']] and all(out[k] is False for k in f.FLAGS)
    d['write'](f.IMPORTED,out)
    receipt=b.observe(str(d['state']),d['confirm'],confirm_execution=sha(p.canonical(out)))
    assert receipt['cluster_execution']==out
    assert p.publish(**bind(d))['state']=='custody_published'
    with pytest.raises(ValueError):
        run(setup)


def test_uncertain_reconciliation(setup):
    d,m,_=setup;m['error']=TimeoutError()
    with pytest.raises(TimeoutError):
        run(setup)
    with pytest.raises(ValueError):
        run(setup)
    assert run(setup,reconcile=True)['state']=='cluster_power_off_observed'
    assert len(m['calls'])==1


def test_no_offline_no_receipt(setup):
    d,m,_=setup;m['drain']=False
    with pytest.raises(ValueError):
        run(setup)
    with pytest.raises(ValueError):
        run(setup,reconcile=True)
    assert len(m['calls'])==1


@pytest.mark.parametrize('kind',['config','offline','pending','checkpoint','wrong_digest','missing_fence'])
def test_refusal(setup,kind):
    d,m,pin=setup
    if kind=='config':
        m['config']=m['config'].replace(b'</configuration>',b'<constraints/></configuration>')
    elif kind=='offline':
        m['offline']=True
    elif kind=='pending':
        d['write'](p.PENDING,b'pending')
    elif kind=='checkpoint':
        d['write'](p.CHECKPOINT,HIGH|{'record_sha256':'0'*64})
    elif kind=='wrong_digest':
        setup=(d,m,'0'*64)
    elif kind=='missing_fence':
        m['config']=m['config'].replace(b'class="stonith"',b'class="ocf"')
    with pytest.raises(ValueError):
        run(setup)
    assert m['calls']==[]


@pytest.mark.parametrize('change',[{'schema':True},{'configuration_sha256':'z'*64},{'extra':1}])
def test_plan_refused(change):
    raw=p.canonical({'schema':1,'observation_plan_sha256':'a'*64,'cluster_plan_sha256':'b'*64,'configuration_sha256':'c'*64}|change)
    with pytest.raises(ValueError):
        f.plan(raw,sha(raw))


def test_exact_command(monkeypatch):
    # Call only a subprocess double; never invoke pcs.
    calls=[];monkeypatch.setattr(f.subprocess,'run',lambda args,**kw:calls.append((args,kw)))
    f.request_off('node-a')
    assert calls[0][0]==['/usr/sbin/pcs','stonith','fence','node-a','--off']
    assert calls[0][1]['check'] is True and calls[0][1]['timeout']==90
    with pytest.raises(ValueError):
        f.request_off('--all')


@pytest.mark.parametrize('kind',['wrong_pin','future','changed_plan','forged_flag','missing_binding'])
def test_import_refused(setup,kind):
    d,m,_=setup;out=run(setup)
    if kind=='future':
        out['observed_ns']=time.time_ns()+10**12
    if kind=='changed_plan':
        out['observation_plan_sha256']='0'*64
    if kind=='forged_flag':
        out['writer_admission']=True
    if kind=='missing_binding':
        b.observe(str(d['state']),d['confirm']);d['write'](f.IMPORTED,out)
        with pytest.raises(ValueError):
            p.publish(**bind(d))
        return
    d['write'](f.IMPORTED,out); pin=sha(p.canonical(out)) if kind!='wrong_pin' else '0'*64
    with pytest.raises(ValueError):
        b.observe(str(d['state']),d['confirm'],confirm_execution=pin)
    assert not (d['state']/'fencing-evidence.bin').exists()


def test_wrong_state_directory(setup):
    d,m,pin=setup
    with pytest.raises(ValueError):
        f.execute(str(d['state']),pin)
    assert not m['calls']


@pytest.mark.parametrize('old,new',[(b'with_quorum="true"',b'with_quorum="false"'),(b'unclean="false"',b'unclean="true"'),(b'id="fence-ipmi"',b'id="unknown"'),(b'standby="true"',b'standby="false"')])
def test_cluster_status_refusal(setup,old,new):
    d,m,pin=setup
    raw=report(d['plan']).replace(old,new)
    with pytest.raises(ValueError):
        f.cluster_status(raw,d['plan'],offline=False,fence_ids=('fence-ipmi',))
