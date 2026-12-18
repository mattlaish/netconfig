"""Actual mutual TLS reader and adversarial synthetic etcd range responses.
No native etcd cluster, Pacemaker, fencing or storage activation is exercised.
"""
import base64
import json
import os
import pytest
from netconfig import r8_custody as r8
from netconfig.manager import Manager
from test_site04_approved_nxapi import tls_fixture,Server

BOOT='12345678-1234-1234-1234-123456789abc'
REC=dict(schema=1,authority_id='external-a',epoch=8,previous_epoch=7,owner='node-a',boot_id=BOOT,
         database_identity='a'*64,storage_identity='b'*64,recovery_plan_sha256='c'*64,
         fencing_evidence_sha256='d'*64,writer_exclusion_sha256='e'*64,rejoin_approval_sha256='f'*64)
HIGH=dict(cluster_id='18446744073709551614',min_revision=50,epoch=8,record_sha256=r8.digest(REC))
TARGET={k:REC[k] for k in ('owner','boot_id','database_identity','storage_identity','recovery_plan_sha256')}


def response(value=REC):
    return dict(header={'cluster_id':HIGH['cluster_id'],'revision':'55'},count='1',kvs=[dict(key=base64.b64encode(r8.KEY.encode()).decode(),
                  value=base64.b64encode(json.dumps(value).encode()).decode(),create_revision='3',mod_revision='50',version='8')])


def test_custody_match_no_admission():
    value=r8.decode_range(response(),HIGH);result=r8.inspect(value,**TARGET)
    assert result['state']=='custody_matches_expected_target' and result['epoch']==8
    assert result['writer_admission'] is result['ha_rejoin_authorized'] is result['fencing_verified'] is False


@pytest.mark.parametrize('field,value',[('owner','node-b'),('boot_id','stale'),('database_identity','0'*64),('storage_identity','0'*64),('recovery_plan_sha256','0'*64)])
def test_stale_host_or_plan_hold(field,value):
    assert r8.inspect(r8.decode_range(response(),HIGH),**(TARGET|{field:value}))['state']=='HOLD'


@pytest.mark.parametrize('field,value',[('cluster_id','1'),('revision','49'),('revision',True),('revision','055')])
def test_header_mismatch(field,value):
    r=response();r['header'][field]=value
    with pytest.raises(ValueError):
        r8.decode_range(r,HIGH)


@pytest.mark.parametrize('field,value',[('lease','1'),('key','YQ=='),('mod_revision','49'),('mod_revision','56'),('create_revision','51'),('version','0')])
def test_invalid_key_lineage(field,value):
    r=response();r['kvs'][0][field]=value
    with pytest.raises(ValueError):
        r8.decode_range(r,HIGH)


@pytest.mark.parametrize('field,value',[('epoch',7),('previous_epoch',8),('owner','node-b'),('fencing_evidence_sha256','0'*64),('authority_id','foreign'),('schema',True)])
def test_record_rollback_or_replacement(field,value):
    with pytest.raises(ValueError):
        r8.decode_range(response(REC|{field:value}),HIGH)


def test_more_or_missing_key():
    for reply in (response()|{'more':True},response()|{'count':'0','kvs':[]}):
        with pytest.raises(ValueError):
            r8.decode_range(reply,HIGH)


def test_actual_mutual_tls_read_only(tls_fixture):
    root,pin=tls_fixture
    with Server(tls_fixture,lambda payload:(200,response()),mtls=True) as server:
        args=dict(host='127.0.0.1',port=server.port,pin=pin,ca=str(root/'ca.pem'),cert=str(root/'client.pem'),key=str(root/'client.key'),highwater=HIGH)
        result=r8.read_custody(**args);assert result['record']==REC
        assert server.calls==[('/v3/kv/range',{'key':base64.b64encode(r8.KEY.encode()).decode(),'serializable':False,'limit':'1'},None,True)]
        with pytest.raises(ValueError):
            r8.read_custody(**(args|{'pin':'0'*64}))
        assert len(server.calls)==1


def test_checkpoint_and_symlink(tmp_path):
    path=tmp_path/'checkpoint';path.write_text(json.dumps(HIGH));path.chmod(0o600)
    if os.getuid()==0:
        assert r8.read_checkpoint(path)==r8.checkpoint(HIGH)
    else:
        with pytest.raises(ValueError):
            r8.read_checkpoint(path)
    symlink=tmp_path/'link';symlink.symlink_to(path)
    with pytest.raises(OSError):
        r8.read_checkpoint(symlink)
    path.chmod(0o666)
    with pytest.raises(ValueError):
        r8.read_checkpoint(path)


def test_unqualified_external_profile_does_not_bootstrap(tmp_path,monkeypatch):
    monkeypatch.setenv('NETCONFIG_R8_EXTERNAL_PROFILE','1')
    path=tmp_path/'no-bootstrap'
    with pytest.raises(RuntimeError,match='not admitted'):
        Manager(str(path))
    assert not path.exists()
