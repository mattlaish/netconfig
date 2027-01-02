"""Local Linux cooperative execution exclusion, not distributed HA authority.

Bounded lock stripes live beside the canonical SQLite database. Never unlink
lock files while participating controllers may be alive. A collision defers
work conservatively; it does not permit duplicate execution.
"""
import hashlib
import os
import stat
import sys
from contextlib import contextmanager

STRIPES = 4096


def _stripe(*parts):
    import json
    return int.from_bytes(hashlib.sha256(json.dumps(parts).encode()).digest()[:4], 'big') % STRIPES


def acquire(manager, device, key):
    """Return open descriptors (empty for unchanged nonlocal/platform paths).

    None means busy. Unexpected filesystem failures refuse admission, never
    fall back to process-local claims on the supported Linux local path.
    """
    path=getattr(manager.db,'path',None)
    if not sys.platform.startswith('linux') or getattr(manager.db,'dialect',None)!='sqlite' or not path or path==':memory:':
        return ()
    import fcntl
    from .r8_hold import require_unheld
    require_unheld()
    root=os.path.realpath(path)+'.monitor-locks'
    os.makedirs(root,mode=0o700,exist_ok=True)
    directory=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    fds=[]
    success=False
    try:
        info=os.fstat(directory)
        if info.st_uid!=os.geteuid() or info.st_mode & 0o077:
            raise ValueError('Unsafe local monitor lock directory')
        specs=[(f'device-{_stripe(device):04x}',fcntl.LOCK_EX if key=='*' else fcntl.LOCK_SH)]
        if key!='*':
            specs.append((f'job-{_stripe(device,key):04x}',fcntl.LOCK_EX))
        for name,mode in specs:
            fd=os.open(name,os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK,0o600,dir_fd=directory)
            fds.append(fd)
            info=os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.geteuid() or info.st_nlink!=1 or info.st_mode & 0o077:
                raise ValueError('Unsafe local monitor lock file')
            try:
                fcntl.flock(fd,mode|fcntl.LOCK_NB)
            except BlockingIOError:
                return None
        success=True
        return tuple(fds)
    finally:
        os.close(directory)
        if not success:
            release(fds)


def release(fds):
    # Close rather than LOCK_UN: an admitted isolated child may still own the
    # open file description if its parent terminated unexpectedly.
    for fd in reversed(fds):
        os.close(fd)


@contextmanager
def guard(manager,device,key):
    fds=acquire(manager,device,key)
    if fds is None:
        raise ValueError('Existing check has not drained; retry after completion.')
    try:
        yield
    finally:
        release(fds)
