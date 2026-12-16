"""Persistent local cooperative HOLD for the approved external HA profile.

No release operation: external writer admission is not implemented. The marker
is outside the shared application/PG data and is deliberately checked even when
an unmanaged process omits the external-profile environment variable. This is
not a physical fence, nor protection against old code, root, direct SQL or
already dispatched I/O. Native host provisioning remains operator-controlled.
"""
import hashlib
import os
from pathlib import Path
import stat

HOLD_PATH = Path('/etc/netconfig-r8-writer-hold')


def require_unheld():
    if os.environ.get('NETCONFIG_R8_EXTERNAL_PROFILE') not in (None, '', '0'):
        raise RuntimeError('External HA profile is not admitted: verified all-writer fencing and rejoin integration required')
    # lstat is intentional: even a broken symlink or an interrupted empty
    # creation is HOLD. No parsing, secret access or trust in file contents is
    # required for refusal. An inaccessible path is also HOLD.
    try:
        os.lstat(HOLD_PATH)
    except FileNotFoundError:
        return
    except OSError as exc:
        raise RuntimeError(f'Cannot establish absence of local R8 writer HOLD at {HOLD_PATH} '
                           f'({type(exc).__name__}); NetConfig will not write until this path can be checked') from None
    raise RuntimeError(f'External HA profile is not admitted: persistent local R8 writer HOLD at {HOLD_PATH}. '
                       'This host was retired or quarantined by the HA tools and must not write shared data; '
                       'do not delete the file to start NetConfig. Use the documented HA reconciliation procedure.')


def establish(value, *, accept_prepared=False):
    """Trusted root; preserve exact existing intent or validated prepared HOLD.

    A prepared layout HOLD never needs removal or replacement just to retire a
    host. Its bytes are bound to the quarantine receipt instead. Conflicting,
    unreadable or legacy quarantine markers require explicit reconciliation.
    """
    from . import r8_publish as pub
    if os.geteuid() != 0:
        raise ValueError('Root required to establish local writer HOLD')
    fd = os.open(HOLD_PATH.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        info = os.fstat(fd)
        if info.st_uid != 0 or info.st_mode & 0o022 or not stat.S_ISDIR(info.st_mode):
            raise ValueError('Unsafe local writer HOLD parent')
        expected = pub.canonical(value)
        if pub.exists(fd, HOLD_PATH.name):
            raw = pub.read_file(fd, HOLD_PATH.name, 16384, sync=True)
            if raw != expected:
                if not accept_prepared:
                    raise ValueError('Existing writer HOLD differs; retain HOLD for explicit reconciliation')
                from .trusted_https import strict_json
                from .r8_custody import HEX
                obj = strict_json(raw)
                if (not isinstance(obj, dict) or set(obj) != {'schema','state','layout_plan_sha256'}
                        or type(obj['schema']) is not int or obj['schema'] != 1 or obj['state'] != 'prepared_profile_hold'
                        or not isinstance(obj['layout_plan_sha256'], str) or not HEX.fullmatch(obj['layout_plan_sha256'])
                        or pub.canonical(obj) != raw):
                    raise ValueError('Existing writer HOLD differs; retain HOLD for explicit reconciliation')
            os.fsync(fd)
        else:
            pub.create(fd, HOLD_PATH.name, value)
            raw = pub.read_file(fd, HOLD_PATH.name, 16384, sync=True)
            if raw != expected:
                raise ValueError('Writer HOLD changed')
        return hashlib.sha256(raw).hexdigest()
    finally:
        os.close(fd)


def observed_sha256():
    """Observe the protected exact local marker; no admission authority."""
    from . import r8_publish as pub
    fd = os.open(HOLD_PATH.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        info = os.fstat(fd)
        if info.st_uid != 0 or info.st_mode & 0o022:
            raise ValueError('Unsafe local writer HOLD parent')
        return hashlib.sha256(pub.read_file(fd,HOLD_PATH.name,16384)).hexdigest()
    finally:
        os.close(fd)
