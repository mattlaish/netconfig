"""Renew the existing held profile; real protected journal, platform doubles only."""
import copy
import time
import pytest
from netconfig import r8_storage_start as a, r8_publish as p, r8_precommit as pre, r8_quarantine as q
from test_site04_r8_storage_start import lab, run, sha, enable_pg, CLUSTER_PLAN


def proposal(lab, now=None):
    with lab['lock'](CLUSTER_PLAN['state_dir']) as fd:
        _,pin,_,count,*_=a.review(fd,lab['plan'],lab['owner'],lab['high'],details=True)
    now=time.time_ns() if now is None else now
    post=copy.deepcopy(a.strict_json((lab['state']/pre.POST_BUNDLE).read_bytes()))
    for r in post['receipts']:
        r['observed_ns']=now
    review=copy.deepcopy(lab['review']); review['retired_owner_power']['observed_ns']=[now,now]
    review['postcommit_sha256']=sha(p.canonical(post))
    return {'schema':1,'sequence':count+1,'plan_sha256':lab['pin'],'checkpoint':lab['high'],
            'previous_sha256':pin,'review':review,'postcommit':post}


def renew(lab, value, pin=None):
    lab['write'](a.RENEW_INCOMING,value)
    return a.renew(CLUSTER_PLAN['state_dir'],lab['pin'],pin or sha(p.canonical(value)))


def guard(lab):
    with lab['lock'](CLUSTER_PLAN['state_dir']) as fd:
        a.guard(fd,CLUSTER_PLAN['state_dir'],{'checkpoint':lab['high']})


def test_renew_extends_held_start_without_commands(lab,monkeypatch):
    run(lab); initial=time.time_ns(); real_mono=time.monotonic_ns()
    clock={'wall':initial+200*10**9,'mono':real_mono+200*10**9}
    monkeypatch.setattr(a.time,'time_ns',lambda:clock['wall'])
    monkeypatch.setattr(a.time,'monotonic_ns',lambda:clock['mono'])
    out=renew(lab,proposal(lab)); assert out['sequence']==1 and all(out[k] is False for k in a.FLAGS)
    clock['wall']+=150*10**9; clock['mono']+=150*10**9
    guard(lab)  # original evidence expired, new evidence still valid
    out2=renew(lab,proposal(lab)); assert out2['sequence']==2
    assert lab['model']['calls']==['Started']
    clock['wall']+=301*10**9; clock['mono']+=301*10**9
    with pytest.raises(ValueError):
        guard(lab)
    assert run(lab,shutdown=True)['state']=='storage_stop_observed'


def test_postgres_maintenance_renewal(lab,monkeypatch):
    enable_pg(lab,monkeypatch);run(lab)
    result=renew(lab,proposal(lab)); assert result['sequence']==1
    guard(lab);assert lab['model']['pg_prestarts']==1 and lab['model']['calls']==['Started']


@pytest.mark.parametrize('change',['digest','sequence','previous','plan','epoch','power','power_future','row_future','row_stale','boot','missing','flag','precommit','execution','old'])
def test_reject_invalid_renewal(lab,change):
    run(lab);v=proposal(lab); pin=None
    if change=='digest':
        pin='0'*64
    elif change=='sequence':
        v['sequence']=2
    elif change=='previous':
        v['previous_sha256']='0'*64
    elif change=='plan':
        v['plan_sha256']='0'*64
    elif change=='epoch':
        v['checkpoint']=dict(v['checkpoint'],epoch=99)
    elif change=='power':
        v['review']['retired_owner_power']['state']='on'
    elif change=='power_future':
        v['review']['retired_owner_power']['observed_ns']=[time.time_ns()+10**12]*2
    elif change=='row_future':
        v['postcommit']['receipts'][0]['observed_ns']=time.time_ns()+10**12
    elif change=='row_stale':
        v['postcommit']['receipts'][0]['observed_ns']=1
    elif change=='boot':
        v['postcommit']['receipts'][0]['boot_id']='00000000-0000-4000-8000-000000000001'
    elif change=='missing':
        v['postcommit']['receipts'].pop()
    elif change=='flag':
        v['review'][next(iter(a.FLAGS))]=True
    elif change=='precommit':
        v['review']['precommit_sha256']='0'*64
    elif change=='execution':
        v['review']['retired_owner_power']['execution_sha256']='0'*64
    elif change=='old':
        v['review']=lab['review'];v['postcommit']=a.strict_json((lab['state']/pre.POST_BUNDLE).read_bytes())
    v['review']['postcommit_sha256']=sha(p.canonical(v['postcommit']))
    with pytest.raises((ValueError,OSError)):
        renew(lab,v,pin)
    assert not list(lab['state'].glob('storage-renewal-9-*')) and lab['model']['calls']==['Started']


@pytest.mark.parametrize('change',['not_started','stopped','repower','drift','receipt_missing','expired','authority_down'])
def test_refuse_lifecycle_drift(lab,monkeypatch,change):
    if change!='not_started':
        run(lab)
    v=proposal(lab)
    if change=='stopped':
        run(lab,shutdown=True)
    elif change=='repower':
        lab['model']['repower']=True
    elif change=='drift':
        lab['model']['badconfig']=True
    elif change=='receipt_missing':
        (lab['state']/'storage-start-receipt-9.json').unlink()
    elif change=='expired':
        now=time.time_ns();monkeypatch.setattr(a.time,'time_ns',lambda:now+301*10**9)
    elif change=='authority_down':
        def unavailable(*_,**kw):
            raise OSError('unavailable')
        monkeypatch.setattr(q,'verify_authority',unavailable)
    with pytest.raises((ValueError,OSError)):
        renew(lab,v)
    assert not list(lab['state'].glob('storage-renewal-9-*'))


def test_partial_write_is_hold(lab,monkeypatch):
    run(lab);v=proposal(lab);real=p.create
    def partial(fd,name,value):
        if name.startswith('storage-renewal-9-'):
            lab['write'](name,b'{');raise OSError('interrupted')
        real(fd,name,value)
    monkeypatch.setattr(p,'create',partial)
    with pytest.raises(OSError):
        renew(lab,v)
    with pytest.raises(ValueError):
        guard(lab)
    with pytest.raises(ValueError):
        renew(lab,v)
    assert run(lab,shutdown=True)['state']=='storage_stop_observed'


def test_replay_and_missing_chain(lab):
    run(lab);v=proposal(lab);renew(lab,v)
    with pytest.raises(ValueError):
        renew(lab,v)
    renew(lab,proposal(lab));(lab['state']/'storage-renewal-9-0001.json').unlink()
    with pytest.raises(ValueError):
        guard(lab)


def test_monotonic_deadline_cannot_be_extended_by_wall_clock(lab,monkeypatch):
    run(lab);renew(lab,proposal(lab));now=time.monotonic_ns()
    monkeypatch.setattr(a.time,'monotonic_ns',lambda:now+301*10**9)
    with pytest.raises(ValueError):
        guard(lab)


@pytest.mark.parametrize('missing',['storage-renewal-9-0001.json','storage-renewal-intent-9-0001.json'])
def test_missing_terminal_record_is_hold(lab,missing):
    run(lab);renew(lab,proposal(lab));(lab['state']/missing).unlink()
    with pytest.raises(ValueError):
        guard(lab)
    assert run(lab,shutdown=True)['state']=='storage_stop_observed'


def test_conflicting_intent_is_hold(lab):
    run(lab);renew(lab,proposal(lab));lab['write']('storage-renewal-intent-9-0001.json',{})
    with pytest.raises(ValueError):
        guard(lab)


def test_expiry_during_intent_write(lab,monkeypatch):
    run(lab);v=proposal(lab);now=time.time_ns();clock={'wall':now};real=p.create
    monkeypatch.setattr(a.time,'time_ns',lambda:clock['wall'])
    def delay(fd,name,value):
        real(fd,name,value)
        if name.startswith('storage-renewal-intent-9-'):
            clock['wall']+=301*10**9
    monkeypatch.setattr(p,'create',delay)
    with pytest.raises(ValueError):
        renew(lab,v)
    assert (lab['state']/'storage-renewal-intent-9-0001.json').exists()
    assert not (lab['state']/'storage-renewal-9-0001.json').exists()
    with pytest.raises(ValueError):
        guard(lab)
