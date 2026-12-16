"""Read-only external recovery-custody inspection for approved R8 architecture.

This module cannot publish epochs, operate STONITH, promote a database, acquire
storage or authorize writers. A matching record is necessary but never
sufficient for external-profile activation. The trusted platform custodian
provides an independently protected checkpoint, not part of NetConfig backups.
"""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
from .icmp import target_host
from .trusted_https import post,strict_json

KEY='/netconfig/custody/v1/committed'
HEX=re.compile('[a-f0-9]{64}')
NAME=re.compile('[A-Za-z0-9_.:-]{1,128}')
BOOT=re.compile('[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}')
RECORD_FIELDS={'schema','authority_id','epoch','previous_epoch','owner','boot_id','database_identity',
               'storage_identity','recovery_plan_sha256','fencing_evidence_sha256','writer_exclusion_sha256','rejoin_approval_sha256'}


def integer(v,minimum=0,maximum=2**63-1):
    if type(v) is not int and not (isinstance(v,str) and re.fullmatch('0|[1-9][0-9]{0,19}',v)):
        raise ValueError('Invalid custody integer')
    n=int(v)
    if not minimum<=n<=maximum:
        raise ValueError('Custody integer outside bounds')
    return n


def record(value):
    if (not isinstance(value,dict) or set(value)!=RECORD_FIELDS or type(value['schema']) is not int or value['schema']!=1
            or type(value['epoch']) is not int or type(value['previous_epoch']) is not int
            or integer(value['epoch'],minimum=1)!=integer(value['previous_epoch'])+1
            or not all(isinstance(value[k],str) and NAME.fullmatch(value[k]) for k in ('authority_id','owner'))
            or not isinstance(value['boot_id'],str) or not BOOT.fullmatch(value['boot_id'])
            or not all(isinstance(value[k],str) and HEX.fullmatch(value[k]) for k in ('database_identity','storage_identity','recovery_plan_sha256','fencing_evidence_sha256','writer_exclusion_sha256','rejoin_approval_sha256'))):
        raise ValueError('Invalid committed custody record')
    return value


def digest(value):
    return hashlib.sha256(json.dumps(record(value),sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')).hexdigest()


def checkpoint(value):
    # Require an exact externally protected record digest, not merely a lower
    # bound on the revision (etcd snapshot restore can roll back application data).
    if (not isinstance(value,dict) or set(value)!={'cluster_id','min_revision','epoch','record_sha256'}
            or not isinstance(value['record_sha256'],str) or not HEX.fullmatch(value['record_sha256'])):
        raise ValueError('Invalid external custody checkpoint')
    return dict(cluster_id=integer(value['cluster_id'],1,2**64-1),min_revision=integer(value['min_revision'],1),
                epoch=integer(value['epoch'],1),record_sha256=value['record_sha256'])


def decode_range(reply,highwater):
    expected=checkpoint(highwater)
    if not isinstance(reply,dict) or reply.get('more',False) is not False or integer(reply.get('count'),1,1)!=1:
        raise ValueError('Expected one exact custody key')
    header=reply['header']; cluster=integer(header['cluster_id'],1,2**64-1); revision=integer(header['revision'],1)
    if cluster!=expected['cluster_id'] or revision<expected['min_revision']:
        raise ValueError('Authority cluster or revision mismatch')
    kvs=reply['kvs']
    if not isinstance(kvs,list) or len(kvs)!=1:
        raise ValueError('Expected one custody record')
    kv=kvs[0]
    if (base64.b64decode(kv['key'],validate=True)!=KEY.encode('ascii') or integer(kv.get('lease',0))!=0
            or not 1<=integer(kv['create_revision'])<=integer(kv['mod_revision'])<=revision
            or integer(kv['mod_revision'])<expected['min_revision'] or integer(kv['version'],1)<1):
        raise ValueError('Invalid custody key lineage or leased record')
    raw=base64.b64decode(kv['value'],validate=True)
    if not 1<=len(raw)<=8192:
        raise ValueError('Custody record outside budget')
    committed=record(strict_json(raw))
    if committed['epoch']!=expected['epoch'] or digest(committed)!=expected['record_sha256']:
        raise ValueError('External high-water record mismatch')
    return dict(cluster_id=str(cluster),revision=revision,mod_revision=integer(kv['mod_revision']),record=committed)


def read_custody(*,host,port,pin,ca,cert,key,highwater):
    if target_host(host)!=host or '%' in host or not all(isinstance(x,str) and x for x in (ca,cert,key)):
        raise ValueError('Exact mTLS custody endpoint required')
    # Explicit linearizable range; never request serializable cached reads,
    # prefixes, writes, watches or lease creation. No product backup fallback.
    payload={'key':base64.b64encode(KEY.encode('ascii')).decode('ascii'),'serializable':False,'limit':'1'}
    reply,_=post(host,port,'/v3/kv/range',payload,pin=pin,cafile=ca,certfile=cert,keyfile=key)
    return decode_range(reply,highwater)


def inspect(custody,*,owner,boot_id,database_identity,storage_identity,recovery_plan_sha256):
    observed=record(custody['record'])
    expected={'owner':owner,'boot_id':boot_id,'database_identity':database_identity,'storage_identity':storage_identity,'recovery_plan_sha256':recovery_plan_sha256}
    matches=all(observed[k]==v for k,v in expected.items())
    return dict(state='custody_matches_expected_target' if matches else 'HOLD',epoch=observed['epoch'],cluster_id=custody['cluster_id'],
                record_sha256=digest(observed),writer_admission=False,ha_rejoin_authorized=False,
                fencing_verified=False,reason='External record match does not attest current fencing, database/storage ownership or all-writer exclusion')


def read_checkpoint(path):
    # This is a separately provisioned trusted platform file. Reject symlinks,
    # group/world writable files and a checkpoint under a writable parent.
    path=Path(path)
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    try:
        st=os.fstat(fd)
        if (not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or st.st_uid!=0 or st.st_mode&0o022
                or path.parent.stat().st_uid!=0 or path.parent.stat().st_mode&0o022 or not 1<=st.st_size<=8192):
            raise ValueError('Unsafe external high-water checkpoint')
        return checkpoint(strict_json(os.read(fd,8193)))
    finally:
        os.close(fd)


def main(argv=None):
    parser=argparse.ArgumentParser(description='Read-only R8 custody inspection; no writer admission or fencing')
    for flag in ('host','pin','ca','cert','key','checkpoint','owner','database-identity','storage-identity','recovery-plan-sha256'):
        parser.add_argument('--'+flag,required=True)
    parser.add_argument('--port',type=int,default=2379)
    args=parser.parse_args(argv)
    try:
        boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
        value=read_custody(host=args.host,port=args.port,pin=args.pin,ca=args.ca,cert=args.cert,key=args.key,highwater=read_checkpoint(args.checkpoint))
        outcome=inspect(value,owner=args.owner,boot_id=boot_id,database_identity=args.database_identity,storage_identity=args.storage_identity,recovery_plan_sha256=args.recovery_plan_sha256)
        print(json.dumps(outcome,sort_keys=True))
        # Distinguish custody comparison from actual operational readiness.
        return 0 if outcome['state']=='custody_matches_expected_target' else 2
    except Exception:
        print(json.dumps(dict(state='HOLD',writer_admission=False,ha_rejoin_authorized=False,fencing_verified=False,reason='External custody unavailable or invalid')))
        return 2


if __name__=='__main__':
    sys.exit(main())
