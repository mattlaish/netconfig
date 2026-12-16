"""Offline recovery epoch outside the replaceable state directory.

The parent directory is an operator-controlled trust boundary. This is not a
counter against rollback of that parent, privileged writers or old binaries.
"""
import hashlib
import os
from pathlib import Path
import re
import secrets
import stat
import tempfile
import fcntl
from contextlib import contextmanager

OFFLINE_CONFIRM = 'ALL_NETCONFIG_WRITERS_STOPPED'


def marker_path(home):
    root = Path(home).resolve()
    if root == root.parent:
        raise RuntimeError('Invalid recovery state directory')
    return root.parent / ('.' + root.name + '.site-restore-epoch')


def _open_checked(path, flags, *, mode=0o600):
    fd = os.open(path, flags | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC, mode)
    try:
        st = os.fstat(fd)
        if (not stat.S_ISREG(st.st_mode) or st.st_nlink != 1 or st.st_mode & 0o022
                or st.st_uid not in (0, path.parent.stat().st_uid)):
            raise RuntimeError('Unsafe recovery epoch storage')
        return fd
    except BaseException:
        os.close(fd)
        raise


def _read(path):
    try:
        fd = _open_checked(path, os.O_RDONLY)
    except FileNotFoundError:
        return None
    try:
        data = os.read(fd, 80)
        if not re.fullmatch(rb'(ready|pending):[0-9a-f]{64}\n', data):
            raise RuntimeError('Invalid recovery epoch')
        return data.decode('ascii').strip()
    finally:
        os.close(fd)


def current(home):
    path = marker_path(home)
    value = _read(path)
    if value is not None and path.parent.stat().st_mode & 0o022:
        raise RuntimeError("Unsafe recovery epoch parent")
    if value is None:
        return ''  # pre-fence legacy deployments only
    if not value.startswith('ready:'):
        raise RuntimeError('Offline recovery incomplete; Site admission refused')
    return value[6:]


def ha_rejoin_allowed(home):
    """A local recovery epoch is not shared HA custody or rejoin authority."""
    try:
        return current(home) == ''
    except (OSError, RuntimeError):
        return False


def pair_hash(home, token):
    epoch = current(home)
    if not epoch:
        return hashlib.sha256(str(token).encode()).hexdigest()
    return epoch + ':' + hashlib.sha256(b'netconfig:restore-pair-v1\0' + epoch.encode() + b'\0' + str(token).encode()).hexdigest()


def pair_current(home, stored):
    try:
        epoch = current(home)
        pattern = (re.escape(epoch) + ':' if epoch else '') + '[0-9a-f]{64}'
        return bool(re.fullmatch(pattern, str(stored)))
    except (OSError, RuntimeError):
        return False


def _publish(path, value):
    fd, tmp = tempfile.mkstemp(prefix='.site-restore-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            os.fchmod(stream.fileno(), 0o644)  # public nonce, not a secret
            stream.write((value + '\n').encode('ascii'))
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
        dfd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(dfd)
        finally:
            os.close(dfd)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


@contextmanager
def offline_recovery(home, confirm, *, preflight=None):
    from .r8_hold import require_unheld
    require_unheld()
    if confirm != OFFLINE_CONFIRM:
        raise RuntimeError('Offline recovery requires --offline-confirm ' + OFFLINE_CONFIRM)
    path = marker_path(home)
    parent = path.parent.stat()
    if parent.st_mode & 0o022:
        raise RuntimeError('Recovery epoch parent must not be group/world writable')
    lock = path.with_name(path.name + '.lock')
    fd = _open_checked(lock, os.O_RDWR | os.O_CREAT)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError('Another offline recovery is active') from None
        _read(path)  # refuse unsafe/corrupt existing markers; pending is retryable
        # Detect a participating local Vault operation on the current inode.
        # Absence of contention does NOT attest that all services are stopped.
        vault_lock = Path(home).resolve() / 'credentials.vault.lock'
        old_fd = None
        try:
            if os.path.lexists(vault_lock):
                old_fd = _open_checked(vault_lock, os.O_RDWR)
                try:
                    fcntl.flock(old_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    raise RuntimeError('Active Vault operation; offline recovery refused') from None
            # Optional read-only admission under the existing recovery lock.
            # A refusal must precede any epoch/state mutation.
            if preflight is not None:
                preflight()
            epoch = secrets.token_hex(32)
            _publish(path, 'pending:' + epoch)
            yield epoch
            try:
                require_unheld()
                _publish(path, 'ready:' + epoch)
            except BaseException:
                # A replace may have occurred before directory fsync failed.
                # Best effort restore pending; never claim recovery succeeded.
                try:
                    _publish(path, 'pending:' + epoch)
                except Exception as exc:
                    raise RuntimeError('Recovery epoch publication ambiguous; keep all writers stopped') from exc
                raise
        finally:
            if old_fd is not None:
                os.close(old_fd)
    finally:
        os.close(fd)
