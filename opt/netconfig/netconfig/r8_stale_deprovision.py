"""One-way removal of shipped node-local writer credentials on a quarantined host.

Not credential rotation, secure erasure, physical exclusion or rejoin authority.
Requires independent custodial approval, backups/recovery of required secrets,
exclusive local administration and a separately isolated stale host. No secret
contents are read, copied or logged. Never run on the current owner.
"""
import argparse
import os
from pathlib import Path
import signal
import stat
import subprocess
import sys

from . import r8_custody as custody, r8_publish as pub, r8_quarantine as q
from . import r8_cluster_plan as cluster, r8_layout as layout, r8_hold as hold
from . import r8_transfer as transfer
from .trusted_https import strict_json

PLAN = 'stale-credential-deprovision-plan.json'
FIELDS = {'schema', 'quarantine_plan_sha256', 'quarantine_receipt_sha256', 'layout_plan_sha256'}


def parse(raw, confirm):
    p = strict_json(raw)
    if (not isinstance(p, dict) or set(p) != FIELDS or type(p['schema']) is not int
            or p['schema'] != 1 or pub.canonical(p) != raw or layout.digest(raw) != confirm
            or any(not isinstance(p[k], str) or not custody.HEX.fullmatch(p[k]) for k in FIELDS-{'schema'})):
        raise ValueError('Exact independently approved stale credential deprovision plan required')
    return p


def verify_quarantine(fd, p, qp):
    high = q.verify_authority(fd, qp)
    raw = pub.read_file(fd, f'quarantine-receipt-{high["epoch"]}.json', 16384, sync=True)
    local = q.inspect_host(qp)
    units = {unit: q.read_unit(unit) for unit in q.UNITS}
    expected = {'schema': 1, 'state': 'local_quarantine_observed', 'plan_sha256': p['quarantine_plan_sha256'],
                'checkpoint': high, 'boot_id': qp['boot_id'], 'local': local, 'units': units,
                'writer_hold_sha256': hold.observed_sha256(), **transfer.FALSE_AUTHORITY,
                'all_writer_exclusion': False}
    if (raw != pub.canonical(expected) or layout.digest(raw) != p['quarantine_receipt_sha256']
            or q.verify_authority(fd, qp) != high):
        raise ValueError('Exact fresh quarantine and writer HOLD required')
    return high


def directory_identity(s):
    if (not stat.S_ISDIR(s.st_mode) or (s.st_uid, s.st_gid, stat.S_IMODE(s.st_mode)) != (0, 0, 0o700)):
        raise ValueError('Expected private root-owned credential directory')
    return [s.st_dev, s.st_ino]


def file_identity(fd, name, device):
    s = os.stat(name, dir_fd=fd, follow_symlinks=False)
    if (not stat.S_ISREG(s.st_mode) or s.st_dev != device or (s.st_uid, s.st_gid) != (0, 0)
            or s.st_nlink != 1 or stat.S_IMODE(s.st_mode) not in (0o400, 0o600) or not s.st_size):
        raise ValueError('Unsafe enrolled credential file')
    return [s.st_dev, s.st_ino, s.st_size, s.st_ctime_ns, s.st_mtime_ns, stat.S_IMODE(s.st_mode)]


def verify_directory(parent, fd, identity):
    name = layout.SECRET_DIR.name
    if (directory_identity(os.fstat(fd)) != identity
            or directory_identity(os.stat(name, dir_fd=parent, follow_symlinks=False)) != identity
            or os.fstat(parent).st_dev != identity[0]):
        raise ValueError('Credential directory changed or is on a different device')
    # Reject a separate mount or bind mount at the path or beneath it, and any
    # non-root ancestor mount. This narrow local /etc profile is not proof of
    # the underlying physical storage topology; the custodian must verify it.
    path = layout.SECRET_DIR
    mounts = list(q.mounts(q.host_mountinfo()))
    roots = [m for m in mounts if m['target'] == '/']
    if (len(roots) != 1 or roots[0]['root'] != '/' or roots[0]['fstype'] not in ('xfs','ext4')
            or any('rw' not in roots[0][k] or 'ro' in roots[0][k] for k in ('options','super_options'))):
        raise ValueError('Unambiguous writable local-profile root mount required')
    for mount in mounts:
        target = Path(mount['target'])
        if target != Path('/') and (target.is_relative_to(path) or path.is_relative_to(target)):
            raise ValueError('Unexpected credential mount or ancestor mount')


def inventory(fd, names, device):
    entries = set(os.listdir(fd))
    if not entries <= set(names):
        raise ValueError('Unexpected credential directory entry; do not remove anything')
    return {name: file_identity(fd, name, device) for name in sorted(entries)}


def deprovision(state, confirm, *, resume=False):
    """Remove only exact shipped credentials, after durable intent and checks.

    Resume is explicit, only for the same boot/epoch/plan and original file
    identities. Completed operations are read-only, never delete reintroduced
    credentials. Missing or ambiguous evidence refuses. Root is trusted;
    concurrent root provisioning and other writer paths must be excluded.
    """
    if not Path(state).is_absolute():
        raise ValueError('Absolute protected custody state required')
    with layout.root_directory(state) as protected, pub.locked_state(state) as fd:
        a, b = os.fstat(protected), os.fstat(fd)
        if (a.st_dev, a.st_ino) != (b.st_dev, b.st_ino):
            raise ValueError('Protected custody path changed')
        p = parse(pub.read_file(fd, PLAN), confirm)
        qp = q.plan(pub.read_file(fd, q.PLAN), p['quarantine_plan_sha256'])
        lp, cp = layout.parse(pub.read_file(fd, layout.PLAN), p['layout_plan_sha256'],
                              pub.read_file(fd, cluster.PLAN))
        if (qp['node'] == qp['active_owner'] or any(qp[k] != cp[k] for k in ('vg_uuid','lv_uuid','mountpoint','postgres_unit'))
                or Path(state).resolve().is_relative_to(Path(qp['mountpoint']).resolve())):
            raise ValueError('Stale host and approved layout differ')
        high = verify_quarantine(fd, p, qp)
        epoch = high['epoch']
        intent_name = f'stale-deprovision-intent-{epoch}.json'
        receipt_name = f'stale-deprovision-receipt-{epoch}.json'
        names = layout.credentials(lp)
        with layout.root_directory(layout.SECRET_DIR.parent) as parent:
            secrets = os.open(layout.SECRET_DIR.name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=parent)
            try:
                ident = directory_identity(os.fstat(secrets))
                verify_directory(parent, secrets, ident)
                base = {'schema': 1, 'plan_sha256': confirm, 'checkpoint': high, 'boot_id': qp['boot_id'],
                        'node': qp['node'], 'directory_identity': ident}
                present = inventory(secrets, names, ident[0])
                done = pub.exists(fd, receipt_name)
                if pub.exists(fd, intent_name):
                    raw = pub.read_file(fd, intent_name, 16384, sync=True)
                    intent = strict_json(raw)
                    if (not isinstance(intent, dict) or set(intent) != set(base)|{'files'}
                            or pub.canonical(intent) != raw or type(intent['schema']) is not int
                            or any(intent[k] != v for k,v in base.items())
                            or not isinstance(intent['files'], dict) or set(intent['files']) != set(names)
                            or any(not isinstance(v, list) or len(v)!=6 or any(type(x) is not int for x in v)
                                   for v in intent['files'].values())
                            or any(intent['files'][k] != v for k,v in present.items())):
                        raise ValueError('Existing deprovision intent differs or credential replaced')
                    if not done and not resume:
                        raise ValueError('Unresolved deprovision intent; explicit exact resume required')
                else:
                    if done or resume or set(present) != set(names):
                        raise ValueError('Missing exact initial credential inventory or intent')
                    intent = base | {'files': present}
                    pub.create(fd, intent_name, intent)
                result = base | {'state': 'node_local_writer_credentials_absent', 'intent_sha256': layout.digest(pub.canonical(intent)),
                                 'credential_names': sorted(names), **transfer.FALSE_AUTHORITY,
                                 'all_writer_exclusion': False, 'credential_revocation_verified': False}
                if done:
                    if present or pub.read_file(fd, receipt_name, 16384, sync=True) != pub.canonical(result):
                        raise ValueError('Completed deprovision evidence differs or credentials reintroduced')
                else:
                    for name in sorted(names):
                        if verify_quarantine(fd, p, qp) != high:
                            raise ValueError('Custody changed')
                        verify_directory(parent, secrets, ident)
                        current = inventory(secrets, names, ident[0])
                        if any(intent['files'][k] != v for k,v in current.items()):
                            raise ValueError('Credential changed after intent')
                        if name in current:
                            os.unlink(name, dir_fd=secrets)
                            os.fsync(secrets)
                    os.fsync(secrets)
                if verify_quarantine(fd, p, qp) != high:
                    raise ValueError('Custody changed')
                verify_directory(parent, secrets, ident)
                if inventory(secrets, names, ident[0]):
                    raise ValueError('Credential directory not empty')
                if not done:
                    pub.create(fd, receipt_name, result)
                return result
            finally:
                os.close(secrets)


def main(argv=None):
    parser = argparse.ArgumentParser(description='Explicit quarantined stale-host local credential deprovision; never rejoin')
    parser.add_argument('--state', required=True)
    parser.add_argument('--confirm-plan-sha256', required=True)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--deprovision', action='store_true')
    action.add_argument('--resume', action='store_true')
    args = parser.parse_args(argv)
    def timeout(*_):
        raise TimeoutError('Stale deprovision deadline')
    signal.signal(signal.SIGALRM, timeout)
    signal.alarm(180)
    try:
        print(pub.canonical(deprovision(args.state, args.confirm_plan_sha256, resume=args.resume)).decode('ascii'))
        return 0
    except (ValueError, OSError, RuntimeError, subprocess.SubprocessError):
        # Never print raw platform/credential details. Durable intent is retained.
        print(pub.canonical({'state': 'HOLD', **transfer.FALSE_AUTHORITY, 'all_writer_exclusion': False}).decode('ascii'))
        return 2
    finally:
        signal.alarm(0)


if __name__ == '__main__':
    sys.exit(main())
