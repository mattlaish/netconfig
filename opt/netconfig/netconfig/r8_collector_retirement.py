"""One-way Collector exclusion outside restorable application state.

Local enforcement on participating controllers/collectors, not device credential
revocation or physical fencing. Independently protected provisioning, exact plan
approval and distribution to every enrolled endpoint are operator obligations.
"""
import argparse
from contextlib import contextmanager, ExitStack
from functools import wraps
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys

POLICY = Path('/etc/netconfig-r8-collector-retirement')
REQUIRED = 'NETCONFIG_R8_COLLECTOR_RETIREMENT_REQUIRED'
ENROLLMENT = b'netconfig-r8-collector-retirement-v1\n'
DISTRIBUTED_PREFIX = b'netconfig-r8-collector-retirement-v2:'
SITE = re.compile(r'[A-Za-z0-9_-]{1,64}')
HEX = re.compile(r'[a-f0-9]{64}')
MACHINE = re.compile(r'[a-f0-9]{32}')
FIELDS = {'schema', 'site', 'machine_id', 'epoch', 'custody_sha256'}


def marker(site):
    if site is None:
        return 'retired-all.json'
    if not isinstance(site, str) or not SITE.fullmatch(site):
        raise ValueError('Invalid Collector retirement site')
    return 'retired-site-' + site + '.json'


def exists(fd, name):
    try:
        os.stat(name, dir_fd=fd, follow_symlinks=False)
        return True
    except FileNotFoundError:
        return False


def read_checked(fd, name, limit):
    f = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC, dir_fd=fd)
    try:
        st = os.fstat(f)
        if (not stat.S_ISREG(st.st_mode) or st.st_uid != 0 or st.st_nlink != 1
                or st.st_mode & 0o022 or not 1 <= st.st_size <= limit):
            raise ValueError('Unsafe Collector retirement file')
        with os.fdopen(os.dup(f), 'rb') as stream:
            raw = stream.read(limit + 1)
        after = os.fstat(f)
        if len(raw) != st.st_size or (st.st_mtime_ns, st.st_ctime_ns, st.st_size) != (after.st_mtime_ns, after.st_ctime_ns, after.st_size):
            raise ValueError('Collector retirement file changed')
        return raw
    finally:
        os.close(f)


@contextmanager
def policy(*, exclusive=False, required=False):
    """Hold same directory inode across participating operation; never create it.

    Enrollment must be provisioned offline; trusted administrators may not
    replace/unmount the directory or remove retirement files. No remote lock
    semantics are claimed. Missing policy is legacy only when not required.
    """
    mode = os.environ.get(REQUIRED)
    if mode not in (None, '', '0', '1'):
        raise PermissionError('Invalid Collector retirement policy mode')
    required = required or mode == '1' or os.environ.get('NETCONFIG_R8_EXTERNAL_PROFILE') not in (None, '', '0')
    if os.name != 'posix':
        if required or os.path.lexists(POLICY):
            raise PermissionError('Collector retirement policy requires Linux/POSIX provisioning')
        yield None
        return
    import fcntl
    from .r8_layout import root_directory
    with ExitStack() as stack:
        try:
            parent = stack.enter_context(root_directory(POLICY.parent))
            try:
                fd = os.open(POLICY.name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=parent)
            except FileNotFoundError:
                if required:
                    raise PermissionError('Required Collector retirement policy absent') from None
                fd = None
            if fd is not None:
                stack.callback(os.close, fd)
                st = os.fstat(fd)
                if st.st_uid != 0 or st.st_mode & 0o022:
                    raise ValueError('Unsafe Collector retirement directory')
                fcntl.flock(fd, (fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH) | fcntl.LOCK_NB)
                enrollment_pin(fd)
        except (OSError, ValueError) as exc:
            raise PermissionError('Collector retirement policy unavailable; HOLD') from exc
        yield fd


def enrollment_pin(fd):
    raw = read_checked(fd, 'enrolled', 128)
    if raw == ENROLLMENT:
        return None
    if raw.startswith(DISTRIBUTED_PREFIX) and raw.endswith(b'\n'):
        pin = raw[len(DISTRIBUTED_PREFIX):-1].decode('ascii')
        if HEX.fullmatch(pin):
            return pin
    raise ValueError('Invalid Collector retirement enrollment')


@contextmanager
def admission(site):
    # Validate names even for legacy calls only when policy is enrolled; legacy
    # authentication/validation semantics remain unchanged otherwise.
    with policy() as fd:
        if fd is not None:
            try:
                if site is None or exists(fd, marker(None)) or exists(fd, marker(site)):
                    raise PermissionError('Collector retired; HOLD')
                pin = enrollment_pin(fd)
                if pin is not None:
                    from .r8_retirement_distribution import installed_scope
                    sites = installed_scope(fd, pin)
                    if None in sites or site in sites:
                        raise PermissionError('Collector retired by distributed policy; HOLD')
            except (OSError, ValueError) as exc:
                raise PermissionError('Collector retirement policy refuses admission') from exc
        yield


def guarded(*, admin=False, projection=False):
    """Wrap methods/functions with site as their second argument."""
    def decorate(fn):
        @wraps(fn)
        def invoke(owner, site, *args, **kwargs):
            with ExitStack() as stack:
                try:
                    stack.enter_context(admission(site))
                except PermissionError as exc:
                    if projection:
                        return None  # retain existing pending evidence; no replay
                    if admin:
                        raise ValueError('Collector retirement policy refuses this site') from exc
                    raise
                return fn(owner, site, *args, **kwargs)
        return invoke
    return decorate


def parse(raw, confirm):
    from .r8_publish import canonical
    from .trusted_https import strict_json
    p = strict_json(raw)
    if (not isinstance(confirm, str) or not HEX.fullmatch(confirm)
            or hashlib.sha256(raw).hexdigest() != confirm or not isinstance(p, dict)
            or set(p) != FIELDS or canonical(p) != raw or type(p['schema']) is not int or p['schema'] != 1
            or type(p['epoch']) is not int or not 1 <= p['epoch'] < 2**63
            or not isinstance(p['machine_id'], str) or not MACHINE.fullmatch(p['machine_id']) or p['machine_id'] == '0'*32
            or not isinstance(p['custody_sha256'], str) or not HEX.fullmatch(p['custody_sha256'])):
        raise ValueError('Exact independently approved Collector retirement plan required')
    marker(p['site'])
    return p


def machine_id():
    from .r8_layout import root_directory
    with root_directory(Path('/etc')) as fd:
        return read_checked(fd, 'machine-id', 128).decode('ascii').strip()


def persist_marker(fd, p):
    """Existing one-way marker authority; callers hold exclusive policy lock."""
    from . import r8_publish as pub
    name = marker(p['site'])
    raw = pub.canonical(p)
    if exists(fd, name):
        if read_checked(fd, name, 8192) != raw:
            raise ValueError('Conflicting retirement marker; retain HOLD')
    else:
        pub.create(fd, name, p)
    if read_checked(fd, name, 8192) != raw:
        raise ValueError('Collector retirement marker differs; retain HOLD')
    f = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=fd)
    try:
        os.fsync(f)
    finally:
        os.close(f)
    os.fsync(fd)


def retire(state, confirm):
    """Apply exact approved local retirement, never enable/rotate/erase secrets.

    The custodian must independently verify the plan's current custody and
    endpoint mapping. The digest binds approval; it is NOT a remote attestation.
    The same approved plan can finish fsync verification on exact retry only.
    """
    from . import r8_publish as pub
    from .r8_layout import root_directory
    if os.geteuid() != 0:
        raise ValueError('Root required for Collector retirement')
    with root_directory(Path(state).parent), pub.locked_state(state) as sfd:
        raw = pub.read_file(sfd, 'collector-retirement-plan.json', 8192)
        p = parse(raw, confirm)
        if p['machine_id'] != machine_id():
            raise ValueError('Collector retirement plan targets another machine')
        with policy(exclusive=True, required=True) as fd:
            persist_marker(fd, p)
    return {'state': 'local_collector_retirement_persisted', 'site': p['site'],
            'plan_sha256': confirm, 'epoch': p['epoch'], 'custody_sha256': p['custody_sha256'],
            'all_writer_exclusion': False, 'writer_admission': False, 'fencing_verified': False,
            'ha_rejoin_authorized': False, 'device_credentials_revoked': False}


def main(argv=None):
    parser = argparse.ArgumentParser(description='One-way local Collector retirement; no writer admission')
    parser.add_argument('--state', required=True)
    parser.add_argument('--confirm-plan-sha256', required=True)
    args = parser.parse_args(argv)
    try:
        result = retire(args.state, args.confirm_plan_sha256)
    except Exception:
        result = {'state': 'HOLD', 'writer_admission': False, 'all_writer_exclusion': False,
                  'ha_rejoin_authorized': False, 'fencing_verified': False, 'device_credentials_revoked': False}
        print(json.dumps(result, sort_keys=True))
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == '__main__':
    sys.exit(main())
