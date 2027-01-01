"""Independent Linux L3 gateway retirement, deny-only optional profile.

Requires an independently administered dedicated retired interface and verified
no bypass topology. Does not modify device AAA or any other firewall table.
No live execution, boot integration, re-enable or fencing authority implied.
"""
import argparse
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys

from . import r8_retirement_distribution as dist, r8_collector_retirement as local
from . import r8_publish as pub
from .trusted_https import strict_json

NFT = '/usr/sbin/nft'
LIMIT = 1024 * 1024


def table_name(pin):
    if not isinstance(pin,str) or not local.HEX.fullmatch(pin):
        raise ValueError('Invalid inventory digest')
    return 'nc_r8_' + pin


def objects(pin, interfaces):
    name = table_name(pin)
    result = [{'table': {'family':'inet','name':name}}]
    for hook, directions in (('input',('iifname',)),('forward',('iifname','oifname')),('output',('oifname',))):
        result.append({'chain': {'family':'inet','table':name,'name':hook,
                                 'type':'filter','hook':hook,'prio':-300,'policy':'accept'}})
        for direction in directions:
            for interface in interfaces:
                if not dist.IFACE.fullmatch(interface) or interface == 'lo':
                    raise ValueError('Invalid interface')
                result.append({'rule': {'family':'inet','table':name,'chain':hook,'expr':[
                    {'match':{'op':'==','left':{'meta':{'key':direction}},'right':interface}}, {'drop':None}]}})
    return result


def batch(pin, interfaces):
    # Exclusive table/chain creation, additive deny only; never flush/delete.
    # nft executes the input file as a single transaction.
    return pub.canonical({'nftables': [({'add' if 'rule' in x else 'create':x}) for x in objects(pin,interfaces)]})


def nft(*args, data=None):
    result = subprocess.run([NFT,'-j',*args],input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                            env={'PATH':'/usr/sbin:/usr/bin','LANG':'C','LC_ALL':'C'},timeout=10,check=True)
    if len(result.stdout)>LIMIT or len(result.stderr)>LIMIT:
        raise ValueError('Firewall response outside budget')
    return result.stdout


def local_interfaces(interfaces):
    # Narrow profile: actual gateway root network namespace, interface names
    # cannot be recycled or changed by another administrator during operation.
    try:
        same = os.path.samefile('/proc/self/ns/net','/proc/1/ns/net')
    except OSError:
        same = False     # unreadable PID 1 namespace cannot be proven: refuse
    if not same:
        raise ValueError('Gateway network namespace differs from PID1 or cannot be verified')
    indexes = [socket.if_nametoindex(i) for i in interfaces]
    if not all(indexes) or len(set(indexes)) != len(indexes):
        raise ValueError('Gateway interface identity mismatch')
    return indexes


def observe(pin, interfaces, *, absent=False):
    raw = nft('list','ruleset')
    if len(raw)>LIMIT:
        raise ValueError('Firewall response outside budget')
    value = strict_json(raw)
    if not isinstance(value,dict) or set(value) != {'nftables'} or not isinstance(value['nftables'],list):
        raise ValueError('Unexpected firewall report')
    target = table_name(pin); found = []
    for entry in value['nftables']:
        if not isinstance(entry,dict) or len(entry)!=1:
            raise ValueError('Unexpected firewall object')
        kind,obj = next(iter(entry.items()))
        if not isinstance(obj,dict):
            raise ValueError('Unexpected firewall object')
        # Flowtables can bypass forward filtering, including established flows.
        # This deliberately narrow profile refuses any reported flowtable.
        if kind == 'flowtable':
            raise ValueError('Flow offload unsupported')
        if kind == 'metainfo':
            continue
        if obj.get('family') == 'inet' and (obj.get('table') == target or (kind=='table' and obj.get('name') == target)):
            found.append({kind:{k:v for k,v in obj.items() if k!='handle'}})
    if absent:
        if found:
            raise ValueError('Target firewall table already exists without intent')
    elif found != objects(pin,interfaces):
        raise ValueError('Independent gateway deny table differs')


def isolate(path, confirm, *, reconcile=False):
    with dist.state(path) as fd:
        raw = pub.read_file(fd,dist.INCOMING,dist.LIMIT)
        m,high = dist.authority(fd,raw,confirm)
        identity = local.machine_id()
        interfaces = dist.scope(m,'gateways',identity)
        indexes = local_interfaces(interfaces)
        record = dict(schema=1,epoch=m['epoch'],manifest_sha256=confirm,machine_id=identity,
                      custody_sha256=high['record_sha256'],interfaces=interfaces,ifindexes=indexes)
        intent = 'gateway-intent-'+confirm+'.json'; receipt = 'gateway-receipt-'+confirm+'.json'
        saved = pub.exists(fd,intent)
        from . import r8_precommit as pre
        if pub.exists(fd,pre.GATEWAY):
            base = pre.gateway_base(fd)
            if (base['successor_sha256'] != high['record_sha256'] or base['manifest_sha256'] != confirm
                    or base['scope'] != interfaces or base['machine_id'] != identity):
                raise ValueError('Precommit gateway intent conflicts with committed custody')
            # Existing deny must still be live. Never replay here; boot restore
            # has its own exact durable one-way contract.
            observe(confirm,interfaces)
            if not saved:
                if reconcile or pub.exists(fd,receipt):
                    raise ValueError('Missing postcommit intent')
                pub.create(fd,intent,record)
                saved = True
            reconcile = True
        if reconcile:
            if not saved or pub.read_file(fd,intent,sync=True)!=pub.canonical(record):
                raise ValueError('No exact gateway retirement intent')
        else:
            if saved or pub.exists(fd,receipt):
                raise ValueError('Existing intent; explicit read-only reconciliation required')
            observe(confirm,interfaces,absent=True)
            if dist.authority(fd,raw,confirm)!=(m,high) or local_interfaces(interfaces)!=indexes:
                raise ValueError('Gateway or custody changed before mutation')
            pub.create(fd,intent,record)
            # No second mutation after any uncertain result; no rollback.
            nft('-f','-',data=batch(confirm,interfaces))
        observe(confirm,interfaces)
        if dist.authority(fd,raw,confirm)!=(m,high) or local_interfaces(interfaces)!=indexes:
            raise ValueError('Gateway or custody changed after mutation')
        observe(confirm,interfaces)
        result = dict(record,state='gateway_deny_observed',**dist.FALSE_AUTHORITY)
        if pub.exists(fd,receipt):
            if pub.read_file(fd,receipt,sync=True)!=pub.canonical(result):
                raise ValueError('Conflicting gateway receipt')
        else:
            pub.create(fd,receipt,result)
        os.fsync(fd)
        return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('isolate','reconcile'))
    parser.add_argument('--state',required=True)
    parser.add_argument('--confirm-manifest-sha256',required=True)
    args = parser.parse_args(argv)
    def timeout(*_):
        raise TimeoutError('Gateway retirement deadline')
    signal.signal(signal.SIGALRM,timeout); signal.alarm(90)
    try:
        print(pub.canonical(isolate(args.state,args.confirm_manifest_sha256,reconcile=args.action=='reconcile')).decode('ascii'))
        return 0
    except Exception:
        print('HOLD: gateway retirement refused or interrupted',file=sys.stderr)
        return 2
    finally: signal.alarm(0)


if __name__=='__main__':
    sys.exit(main())
