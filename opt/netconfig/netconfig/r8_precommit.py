"""Independent pre-commit exclusion for the existing typed retirement inventory.

Deny-only actions on independently enrolled endpoints/gateways. A receipt is a
trusted-custodian observation, not a signature, physical fence or writer grant.
"""
import argparse
import os
from pathlib import Path
import signal
import sys
import time

from . import r8_custody as c, r8_publish as p, r8_transfer as t
from . import r8_retirement_distribution as d, r8_collector_retirement as l
from . import r8_gateway_retirement as g, r8_ocf as ocf
from .r8_layout import root_directory
from .trusted_https import strict_json

BUNDLE = 'precommit-exclusion.json'
POST_BUNDLE = 'postcommit-exclusion.json'
REQUIRED = 'precommit-required.json'
GATEWAY = 'gateway-precommit.json'
MAX_AGE_NS = 300 * 10**9
LIMIT = 512 * 1024
FLAGS = d.FALSE_AUTHORITY


def typed(raw):
    try:
        obj = strict_json(raw)
    except (ValueError, UnicodeError, RecursionError):
        return False
    return isinstance(obj, dict) and ('endpoints' in obj or 'gateways' in obj)


def boot_id():
    value = Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    if not c.BOOT.fullmatch(value):
        raise ValueError('Invalid local boot identity')
    return value


def protected_publication_state(fd, path):
    # Check the exact locked inode through a root-owned, non-symlink ancestor
    # chain. Legacy opaque publication retains its existing path contract.
    with root_directory(Path(path)) as verified:
        a,b=os.fstat(fd),os.fstat(verified)
        if (a.st_dev,a.st_ino)!=(b.st_dev,b.st_ino):
            raise ValueError('Protected publication directory changed')


def inputs(fd, confirm):
    raw = p.read_file(fd, d.INCOMING, d.LIMIT)
    successor = c.record(strict_json(p.read_file(fd, 'successor.json')))
    high = c.checkpoint(strict_json(p.read_file(fd, p.CHECKPOINT)))
    pin = successor['writer_exclusion_sha256']
    m = d.manifest(raw, pin)
    if (c.digest(successor) != confirm or successor['previous_epoch'] != high['epoch']
            or m['epoch'] != successor['epoch'] or m['authority_id'] != successor['authority_id']):
        raise ValueError('Exact approved successor inventory and predecessor required')
    return m, high, successor


def prior(fd, high, successor):
    cfg = ocf.config(p.read_file(fd, ocf.CONFIG))
    for k in ('ca', 'cert', 'key'):
        with root_directory(Path(cfg[k]).parent):
            pass
    ocf.check_tls_files(cfg)
    _, read = p.transport(**{k:cfg[k] for k in ('host','port','pin','ca','cert','key')})
    observed = t.verify_remote(read, high)
    record = observed['record']
    if (record['authority_id'] != successor['authority_id'] or
            any(record[k] != cfg[k] for k in ('owner','database_identity','storage_identity','recovery_plan_sha256'))):
        raise ValueError('Predecessor authority or independently enrolled identity changed')
    return observed


def common(m, high, successor, group, identity):
    return dict(schema=1, group=group, machine_id=identity, scope=d.scope(m,group,identity),
                predecessor=high, successor_sha256=c.digest(successor),
                manifest_sha256=successor['writer_exclusion_sha256'])


def receipt(base, boot, *, phase='precommit'):
    return dict(base, boot_id=boot, observed_ns=time.time_ns(),
                state=phase+'_deny_observed', **FLAGS)


def endpoint(path, confirm):
    # Do not publish the manifest before commit: v2 enrollment stays global HOLD.
    # Existing prior-epoch markers survive the later committed install.
    with d.state(path) as fd:
        m, high, successor = inputs(fd, confirm)
        prior(fd, high, successor)
        base = common(m, high, successor, 'endpoints', l.machine_id())
        boot = boot_id()
        with l.policy(exclusive=True, required=True) as policy_fd:
            if l.enrollment_pin(policy_fd) != base['manifest_sha256'] or l.exists(policy_fd,d.INSTALLED):
                raise ValueError('Expected independently pinned, not-yet-published enrollment')
            for site in base['scope']:
                marker = l.marker(site)
                expected = dict(schema=1,site=site,machine_id=base['machine_id'],epoch=high['epoch'],custody_sha256=high['record_sha256'])
                if l.exists(policy_fd,marker):
                    raw = l.read_checked(policy_fd,marker,8192)
                    old = l.parse(raw,d.sha(raw))
                    if (old['machine_id'] != base['machine_id'] or old['site'] != site or
                        old['epoch'] > high['epoch'] or (old['epoch']==high['epoch'] and old!=expected)):
                        raise ValueError('Conflicting retirement marker')
                    expected = old
                l.persist_marker(policy_fd,expected)
            prior(fd,high,successor)
            if boot_id()!=boot or l.machine_id()!=base['machine_id']:
                raise ValueError('Endpoint identity changed')
            return receipt(base,boot)


def gateway(path, confirm, *, reconcile=False):
    with d.state(path) as fd:
        m, high, successor = inputs(fd,confirm)
        prior(fd,high,successor)
        base = common(m,high,successor,'gateways',l.machine_id())
        boot = boot_id(); pin = base['manifest_sha256']; interfaces = base['scope']
        indexes = g.local_interfaces(interfaces)
        if p.exists(fd,GATEWAY):
            if not reconcile or p.read_file(fd,GATEWAY,sync=True)!=p.canonical(base):
                raise ValueError('Existing or conflicting gateway intent; reconcile only')
        else:
            if reconcile:
                raise ValueError('No gateway intent')
            g.observe(pin,interfaces,absent=True)
            prior(fd,high,successor)
            if boot_id()!=boot or g.local_interfaces(interfaces)!=indexes:
                raise ValueError('Gateway identity changed before deny')
            p.create(fd,GATEWAY,base)
            # Durable per-boot intent precedes mutation, including initial boot.
            p.create(fd,boot_name(boot),base)
            g.nft('-f','-',data=g.batch(pin,interfaces))
        g.observe(pin,interfaces)
        prior(fd,high,successor)
        if boot_id()!=boot or l.machine_id()!=base['machine_id'] or g.local_interfaces(interfaces)!=indexes:
            raise ValueError('Gateway identity changed after deny')
        g.observe(pin,interfaces)
        return receipt(base,boot)


def boot_name(boot):
    if not c.BOOT.fullmatch(boot):
        raise ValueError('Invalid boot identity')
    return 'gateway-boot-'+boot+'.json'


def gateway_base(fd):
    """Exact durable original intent; no checkpoint/online allow dependency."""
    raw = p.read_file(fd,GATEWAY,sync=True)
    base = strict_json(raw)
    successor = c.record(strict_json(p.read_file(fd,'successor.json')))
    pin = successor['writer_exclusion_sha256']
    m = d.manifest(p.read_file(fd,d.INCOMING,d.LIMIT),pin)
    high = c.checkpoint(base['predecessor'])
    if (successor['previous_epoch']!=high['epoch'] or m['epoch']!=successor['epoch'] or
        m['authority_id']!=successor['authority_id'] or
        raw!=p.canonical(common(m,high,successor,'gateways',l.machine_id()))):
        raise ValueError('Gateway boot intent changed')
    return base


def same_namespace_as_pid1():
    """True only when this process provably shares PID 1's network namespace.

    An unreadable PID 1 namespace (containers, hardened /proc) cannot prove it,
    so it counts as a different namespace: the gateway refuses, never guesses."""
    try:
        return os.path.samefile('/proc/self/ns/net','/proc/1/ns/net')
    except OSError:
        return False


def boot_restore(path):
    """Boot-local deny replay only. Same-boot uncertainty never retries mutation.

    Interface names are pinned by the independent topology custodian; early boot
    does not require that the interfaces exist. No automatic installation or
    enablement. An existing exact table is accepted read-only.
    """
    with root_directory(Path(path).parent), p.locked_state(path) as fd:
        base = gateway_base(fd); boot = boot_id(); name = boot_name(boot)
        pin, interfaces = base['manifest_sha256'],base['scope']
        if not same_namespace_as_pid1():
            raise ValueError('Gateway namespace differs from PID1 or cannot be verified')
        if p.exists(fd,name):
            if p.read_file(fd,name,sync=True)!=p.canonical(base):
                raise ValueError('Conflicting boot intent')
            g.observe(pin,interfaces)  # never reapply in the same boot
        else:
            # Do not interpret a general readback failure as absence. Only an
            # exact successful absence observation permits create-only replay.
            try:
                g.observe(pin,interfaces,absent=True)
            except ValueError:
                g.observe(pin,interfaces)
                p.create(fd,name,base)
            else:
                p.create(fd,name,base)
                g.nft('-f','-',data=g.batch(pin,interfaces))
        g.observe(pin,interfaces)
        if boot_id()!=boot or gateway_base(fd)!=base:
            raise ValueError('Gateway boot identity or policy changed')
        g.observe(pin,interfaces)
        return dict(state='gateway_boot_deny_observed',boot_id=boot,**FLAGS)


def validate_bundle(raw, approved, inventory, high, successor, *, fresh=True, now=None):
    if not isinstance(approved,str) or not c.HEX.fullmatch(approved) or d.sha(raw)!=approved:
        raise ValueError('Exact independently approved exclusion bundle required')
    m = d.manifest(inventory,successor['writer_exclusion_sha256'])
    if m['epoch']!=successor['epoch'] or m['authority_id']!=successor['authority_id'] or successor['previous_epoch']!=high['epoch']:
        raise ValueError('Exclusion inventory differs from successor')
    expected=[common(m,high,successor,group,row['machine_id']) for group in ('endpoints','gateways') for row in m[group]]
    return validate_rows(raw,expected,'precommit',fresh=fresh,now=now)


def validate_rows(raw, expected, phase, *, fresh=True, now=None):
    obj = strict_json(raw)
    if not isinstance(obj,dict) or set(obj)!={'schema','receipts'} or type(obj['schema']) is not int or obj['schema']!=1 or p.canonical(obj)!=raw:
        raise ValueError('Invalid exclusion bundle')
    rows=obj['receipts']
    if not isinstance(rows,list) or len(rows)!=len(expected):
        raise ValueError('Incomplete exclusion inventory receipts')
    now=time.time_ns() if now is None else now
    for r,base in zip(rows,expected, strict=False):
        if (not isinstance(r,dict) or set(r)!=set(base)|{'boot_id','observed_ns','state',*FLAGS}
            or any(p.canonical(r[k])!=p.canonical(v) for k,v in base.items())
            or any(r[k] is not False for k in FLAGS) or r['state']!=phase+'_deny_observed'
            or not isinstance(r['boot_id'],str) or not c.BOOT.fullmatch(r['boot_id'])
            or type(r['observed_ns']) is not int or r['observed_ns']<=0
            or (fresh and not 0<=now-r['observed_ns']<=MAX_AGE_NS)):
            raise ValueError('Missing, stale or inconsistent exclusion observation')
    return obj


def post_base(m, high, group, identity):
    return dict(schema=1,group=group,machine_id=identity,scope=d.scope(m,group,identity),
                committed_checkpoint=high,successor_sha256=high['record_sha256'],manifest_sha256=d.sha(p.canonical(m)))


def post_observe(path, confirm, group):
    """Read-only fresh observation on a committed participant. Never repair."""
    if group not in ('endpoints','gateways'):
        raise ValueError('Invalid participant kind')
    with d.state(path) as fd:
        raw=p.read_file(fd,d.INCOMING,d.LIMIT)
        m,high=d.authority(fd,raw,confirm)
        identity=l.machine_id(); boot=boot_id()
        base=post_base(m,high,group,identity)
        if group=='endpoints':
            with l.policy(required=True) as pf:
                if l.enrollment_pin(pf)!=confirm or d.installed_scope(pf,confirm)!=base['scope']:
                    raise ValueError('Committed endpoint policy differs')
                for site in base['scope']:
                    mark=l.read_checked(pf,l.marker(site),8192)
                    previous=l.parse(mark,d.sha(mark))
                    if (previous['machine_id']!=identity or previous['site']!=site or previous['epoch']>m['epoch']
                        or (previous['epoch']==m['epoch'] and previous['custody_sha256']!=high['record_sha256'])):
                        raise ValueError('Endpoint retirement evidence differs')
                if d.authority(fd,raw,confirm)!=(m,high) or boot_id()!=boot or l.machine_id()!=identity:
                    raise ValueError('Committed endpoint identity changed')
                return receipt(base,boot,phase='postcommit')
        original=gateway_base(fd)
        if (original['successor_sha256']!=high['record_sha256'] or original['manifest_sha256']!=confirm
            or original['scope']!=base['scope'] or p.read_file(fd,boot_name(boot))!=p.canonical(original)):
            raise ValueError('Gateway lacks exact current-boot deny intent')
        indexes=g.local_interfaces(base['scope'])
        g.observe(confirm,base['scope'])
        if d.authority(fd,raw,confirm)!=(m,high) or boot_id()!=boot or l.machine_id()!=identity or g.local_interfaces(base['scope'])!=indexes:
            raise ValueError('Committed gateway identity changed')
        g.observe(confirm,base['scope'])
        return receipt(base,boot,phase='postcommit')


def admission_review(path, confirm):
    """Custodian review of both evidence phases, not writer admission.

    The independent custodian must verify provenance and continued exclusion;
    old/unmanaged writers, direct storage/DB and physical fencing are separate.
    """
    with d.state(path) as fd:
        inventory=p.read_file(fd,d.SOURCE,d.LIMIT)
        pin=d.sha(inventory); m,high=d.authority(fd,inventory,pin)
        published=strict_json(p.read_file(fd,'receipt-'+str(high['epoch'])+'.json',t.LIMIT))
        previous,committed,successor=t.validate_bundle(published)
        if committed!=high or 'precommit_sha256' not in published or successor['writer_exclusion_sha256']!=pin:
            raise ValueError('No exact published precommit binding')
        validate_bundle(p.read_file(fd,BUNDLE,LIMIT),published['precommit_sha256'],inventory,previous,successor,fresh=False)
        raw=p.read_file(fd,POST_BUNDLE,LIMIT)
        if not isinstance(confirm,str) or not c.HEX.fullmatch(confirm) or d.sha(raw)!=confirm:
            raise ValueError('Exact independently approved postcommit evidence required')
        expected=[post_base(m,high,group,row['machine_id']) for group in ('endpoints','gateways') for row in m[group]]
        validate_rows(raw,expected,'postcommit')
        power={}
        if required_profile(fd)==2:
            from .r8_cluster_fence import postcommit_power
            protected_publication_state(fd,path)
            power={'retired_owner_power':postcommit_power(fd,previous,high,successor)}
        if d.authority(fd,inventory,pin)!=(m,high):
            raise ValueError('Custody changed during review')
        validate_rows(raw,expected,'postcommit')
        return dict(state='retirement_prerequisites_observed',checkpoint=high,
                    precommit_sha256=published['precommit_sha256'],postcommit_sha256=confirm,**FLAGS,**power)


def required_profile(fd):
    if not p.exists(fd,REQUIRED):
        return 0
    raw=p.read_file(fd,REQUIRED)
    for version in (1,2):
        if raw==p.canonical({'schema':version,'required':True}):
            return version
    raise ValueError('Invalid protected precommit profile')


def validate_publication(fd, high, successor, approved, *, fresh=True):
    raw=p.read_file(fd,d.SOURCE,d.LIMIT if approved else 1024*1024)
    if d.sha(raw)!=successor['writer_exclusion_sha256']:
        raise ValueError('Writer exclusion input changed')
    required = required_profile(fd)
    if not typed(raw) and approved is None and not required:
        return None  # historical opaque custodian evidence contract only
    validate_bundle(p.read_file(fd,BUNDLE,LIMIT),approved,raw,high,successor,fresh=fresh)
    return approved


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('endpoint','gateway','gateway-reconcile','gateway-boot','post-endpoint','post-gateway','admission-review'))
    parser.add_argument('--state',required=True)
    parser.add_argument('--confirm-successor-sha256')
    parser.add_argument('--confirm-manifest-sha256')
    parser.add_argument('--confirm-postcommit-sha256')
    args=parser.parse_args(argv)
    def timeout(*_):
        raise TimeoutError('Precommit deadline')
    signal.signal(signal.SIGALRM,timeout); signal.alarm(90)
    try:
        if args.action in ('post-endpoint','post-gateway'):
            if args.confirm_successor_sha256 is not None or args.confirm_postcommit_sha256 is not None:
                raise ValueError('Unexpected approval')
            result=post_observe(args.state,args.confirm_manifest_sha256,'endpoints' if args.action=='post-endpoint' else 'gateways')
        elif args.action=='admission-review':
            if args.confirm_successor_sha256 is not None or args.confirm_manifest_sha256 is not None:
                raise ValueError('Unexpected approval')
            result=admission_review(args.state,args.confirm_postcommit_sha256)
        elif args.confirm_manifest_sha256 is not None or args.confirm_postcommit_sha256 is not None:
            raise ValueError('Unexpected approval')
        elif args.action=='gateway-boot':
            if args.confirm_successor_sha256 is not None:
                raise ValueError('Boot uses durable intent only')
            result=boot_restore(args.state)
        elif args.action=='endpoint':
            result=endpoint(args.state,args.confirm_successor_sha256)
        else:
            result=gateway(args.state,args.confirm_successor_sha256,reconcile=args.action=='gateway-reconcile')
        print(p.canonical(result).decode('ascii')); return 0
    except Exception:
        print('HOLD: precommit exclusion refused or uncertain',file=sys.stderr); return 2
    finally:
        signal.alarm(0)


if __name__=='__main__':
    sys.exit(main())
