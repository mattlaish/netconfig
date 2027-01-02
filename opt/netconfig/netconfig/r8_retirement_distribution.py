"""Independent custody-bound one-way Collector retirement distribution.

No genesis, epoch changes, remote shell, permission grants or device writes.
The custodian binds a typed non-secret inventory as writer-exclusion.bin in
existing committed custody. Endpoints are separately enrolled with its digest.
"""
import argparse
from contextlib import contextmanager
import hashlib
import os
from pathlib import Path
import re
import signal
import sys

from . import r8_collector_retirement as local, r8_custody as custody
from . import r8_publish as pub, r8_transfer as transfer, r8_ocf as ocf
from .r8_layout import root_directory
from .trusted_https import strict_json

LIMIT = 64 * 1024
SOURCE = 'writer-exclusion.bin'
INCOMING = 'collector-distribution.json'
INSTALLED = 'distributed-policy.json'
IFACE = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,14}')
FALSE_AUTHORITY = dict(transfer.FALSE_AUTHORITY, all_writer_exclusion=False,
                       device_credentials_revoked=False)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def machine(value):
    return isinstance(value, str) and local.MACHINE.fullmatch(value) and value != '0'*32


def manifest(raw, pin):
    if not 1 <= len(raw) <= LIMIT or not isinstance(pin, str) or not custody.HEX.fullmatch(pin) or sha(raw) != pin:
        raise ValueError('Exact approved retirement inventory required')
    m = strict_json(raw)
    if (not isinstance(m, dict) or set(m) != {'schema','authority_id','epoch','endpoints','gateways'}
            or pub.canonical(m) != raw or type(m['schema']) is not int or m['schema'] != 1
            or not isinstance(m['authority_id'],str) or not custody.NAME.fullmatch(m['authority_id'])
            or type(m['epoch']) is not int or not 1 <= m['epoch'] < 2**63):
        raise ValueError('Invalid retirement inventory')
    ids = set()
    for group, field in (('endpoints','sites'), ('gateways','interfaces')):
        rows = m[group]
        if not isinstance(rows,list) or not 1 <= len(rows) <= 64:
            raise ValueError('Missing or oversized retirement inventory')
        last = ''
        for row in rows:
            if (not isinstance(row,dict) or set(row) != {'machine_id',field}
                    or not machine(row['machine_id']) or row['machine_id'] in ids or row['machine_id'] <= last):
                raise ValueError('Duplicate, invalid or unordered machine identity')
            last = row['machine_id']; ids.add(last)
            values = row[field]
            if not isinstance(values,list) or not 1 <= len(values) <= 64:
                raise ValueError('Missing or oversized retirement scope')
            if field == 'sites':
                if values != [None]:
                    for v in values:
                        if v is None:
                            raise ValueError('Global retirement must stand alone')
                        local.marker(v)
                    if values != sorted(set(values)):
                        raise ValueError('Duplicate or unordered site')
            else:
                if not all(isinstance(v,str) and IFACE.fullmatch(v) and v != 'lo' for v in values):
                    raise ValueError('Invalid retired interface')
                if values != sorted(set(values)):
                    raise ValueError('Duplicate or unordered interface')
    return m


def scope(m, group, identity):
    matches = [r for r in m[group] if r['machine_id'] == identity]
    if len(matches) != 1:
        raise ValueError('Machine not independently enrolled for retirement')
    return matches[0]['sites' if group == 'endpoints' else 'interfaces']


def installed_scope(fd, pin):
    # Read on every existing shared admission lock, no cached allow. Old
    # markers continue to deny independently of distributed inventory.
    raw = local.read_checked(fd, INSTALLED, LIMIT)
    return scope(manifest(raw,pin), 'endpoints', local.machine_id())


@contextmanager
def state(path):
    with root_directory(Path(path).parent), pub.locked_state(path) as fd:
        if any(pub.exists(fd,n) for n in (pub.PENDING,pub.NEXT,transfer.STAGED)):
            raise ValueError('Unresolved custody state')
        yield fd


def authority(fd, raw, pin):
    m = manifest(raw,pin)
    high = custody.checkpoint(strict_json(pub.read_file(fd,pub.CHECKPOINT)))
    cfg = ocf.config(pub.read_file(fd,ocf.CONFIG))
    # TLS material belongs to independently managed root custody; verify the
    # ancestor chain as well as final files before use by OpenSSL.
    for k in ('ca','cert','key'):
        with root_directory(Path(cfg[k]).parent):
            pass
    ocf.check_tls_files(cfg)
    _, read = pub.transport(**{k:cfg[k] for k in ('host','port','pin','ca','cert','key')})
    observed = transfer.verify_remote(read,high)
    record = observed['record']
    if (m['epoch'] != high['epoch'] or m['authority_id'] != record['authority_id']
            or pin != record['writer_exclusion_sha256']
            or any(record[k] != cfg[k] for k in ('owner','database_identity','storage_identity','recovery_plan_sha256'))):
        raise ValueError('Inventory not bound to current committed custody')
    return m, high


def export(path, confirm):
    with state(path) as fd:
        raw = pub.read_file(fd,SOURCE,LIMIT)
        authority(fd,raw,confirm)
        return raw


def publish_manifest(fd, raw):
    # New file only. A partial or missing file is global HOLD in v2 mode.
    if not local.exists(fd,INSTALLED):
        f = os.open(INSTALLED,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o644,dir_fd=fd)
        with os.fdopen(f,'wb') as stream:
            os.fchmod(stream.fileno(),0o644)
            stream.write(raw); stream.flush(); os.fsync(stream.fileno())
    if local.read_checked(fd,INSTALLED,LIMIT) != raw:
        raise ValueError('Conflicting distributed policy; retain HOLD')
    f = os.open(INSTALLED,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fd)
    try:
        os.fsync(f)
    finally:
        os.close(f)
    os.fsync(fd)


def install(path, confirm):
    with state(path) as fd:
        raw = pub.read_file(fd,INCOMING,LIMIT)
        m, high = authority(fd,raw,confirm)
        identity = local.machine_id()
        sites = scope(m,'endpoints',identity)
        with local.policy(exclusive=True,required=True) as policy_fd:
            if local.enrollment_pin(policy_fd) != confirm:
                raise ValueError('Endpoint not pinned to approved distributed inventory')
            # Check existing publication before any further local changes.
            if local.exists(policy_fd,INSTALLED) and local.read_checked(policy_fd,INSTALLED,LIMIT) != raw:
                raise ValueError('Conflicting distributed policy')
            if authority(fd,raw,confirm) != (m,high):
                raise ValueError('Custody changed')
            for site in sites:
                p = dict(schema=1,site=site,machine_id=identity,epoch=m['epoch'],custody_sha256=high['record_sha256'])
                # Preserve exact older valid denies; never overwrite evidence.
                name = local.marker(site)
                if local.exists(policy_fd,name):
                    old = local.read_checked(policy_fd,name,8192)
                    previous = local.parse(old,sha(old))
                    if previous['machine_id'] != identity or previous['site'] != site or previous['epoch'] > m['epoch'] or (previous['epoch'] == m['epoch'] and previous != p):
                        raise ValueError('Conflicting prior retirement')
                    local.persist_marker(policy_fd,previous)
                else:
                    local.persist_marker(policy_fd,p)
            if authority(fd,raw,confirm) != (m,high):
                raise ValueError('Custody changed before publication')
            publish_manifest(policy_fd,raw)
            if installed_scope(policy_fd,confirm) != sites:
                raise ValueError('Distributed policy readback differs')
        return dict(state='collector_distribution_installed',epoch=m['epoch'],manifest_sha256=confirm,
                    machine_id=identity,sites=sites,**FALSE_AUTHORITY)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('export','install'))
    parser.add_argument('--state',required=True)
    parser.add_argument('--confirm-manifest-sha256',required=True)
    args = parser.parse_args(argv)
    def timeout(*_):
        raise TimeoutError('Retirement distribution deadline')
    signal.signal(signal.SIGALRM,timeout); signal.alarm(90)
    try:
        if args.action == 'export':
            sys.stdout.buffer.write(export(args.state,args.confirm_manifest_sha256))
        else:
            print(pub.canonical(install(args.state,args.confirm_manifest_sha256)).decode('ascii'))
        return 0
    except Exception:
        print('HOLD: retirement distribution refused or interrupted',file=sys.stderr)
        return 2
    finally:
        signal.alarm(0)


if __name__ == '__main__':
    sys.exit(main())
