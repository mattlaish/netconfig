"""
vault.py -- Encrypted credential store, pure stdlib.

Master password -> PBKDF2-HMAC-SHA256 -> 32-byte key -> ChaCha20-Poly1305 over
the JSON credential blob. The file on disk is:

    magic(4) | version(1) | kdf_iters(4, BE) | salt(16) | nonce(12) | ciphertext+tag

Design notes / honest limits:
  * This protects credentials AT REST. Once unlocked in a running process the
    plaintext secrets live in memory; that's unavoidable for a tool that has to
    hand a password to ssh. Prefer SSH key auth where the device supports it.
  * There is no key escrow / backdoor by design (consistent with VaultGate).
    Lose the master password and the store is gone. That is the intended property.
  * KDF iteration count is stored in the header so it can be raised later without
    breaking existing vaults.
"""

import json
import os
import hashlib
import struct
import time
import copy
import fcntl
import stat
import tempfile
import threading
from contextlib import contextmanager
from functools import wraps

from . import aead

_MAGIC = b"NCV1"
_VERSION = 1
_ROUTE_HISTORY_MAX_EVENTS = 1024
_ROUTE_HISTORY_MAX_BYTES = 2 * 1024 * 1024
_DEFAULT_ITERS = 600_000  # OWASP-ish floor for PBKDF2-HMAC-SHA256 (2024)


def _derive(password, salt, iters):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iters, dklen=32)


_LOCK_SECONDS = 5.0


def _serialized(method):
    @wraps(method)
    def call(self, *args, **kwargs):
        with self.guard():
            return method(self, *args, **kwargs)
    return call


class Vault:
    def __init__(self, path):
        # Resolve directory aliases, not the final file (which is atomically replaced).
        path = os.path.abspath(os.fspath(path))
        self.path = os.path.join(os.path.realpath(os.path.dirname(path)), os.path.basename(path))
        self._thread_lock = threading.RLock()
        self._guard_depth = 0
        self._identity = None
        self._data = {"secrets": {}}
        self._key = None
        self._mtime = None
        self._iters = _DEFAULT_ITERS

    @contextmanager
    def guard(self):
        """Bounded cooperative lock on a stable sibling inode, not the replaced Vault.

        All supported writers and readers use this lock. Never unlink it while
        processes may use the Vault. Native shared-filesystem locking needs qualification.
        """
        from .r8_hold import require_unheld
        require_unheld()
        deadline = time.monotonic() + _LOCK_SECONDS
        if not self._thread_lock.acquire(timeout=_LOCK_SECONDS):
            raise RuntimeError("Vault busy; retry")
        fd = None
        try:
            if not self._guard_depth:
                lock_path = self.path + '.lock'
                fd = os.open(lock_path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
                st = os.fstat(fd)
                if not stat.S_ISREG(st.st_mode) or st.st_mode & 0o077 or st.st_nlink != 1:
                    raise RuntimeError("Unsafe Vault lock file")
                while True:
                    try:
                        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                        break
                    except BlockingIOError:
                        if time.monotonic() >= deadline:
                            raise RuntimeError("Vault busy; retry") from None
                        time.sleep(0.01)
                path_stat = os.stat(lock_path, follow_symlinks=False)
                if (st.st_dev, st.st_ino) != (path_stat.st_dev, path_stat.st_ino):
                    raise RuntimeError("Vault lock changed")
            # A failed/interrupted offline restore must not reopen any Vault API.
            from .restore_fence import current
            current(os.path.dirname(self.path))
            self._guard_depth += 1
            try:
                yield
            finally:
                self._guard_depth -= 1
        finally:
            if fd is not None:
                os.close(fd)
            self._thread_lock.release()

    @staticmethod
    def _file_identity(st):
        return (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns)

    def _forget(self):
        self._key = None
        self._data = {"secrets": {}}
        self._identity = None
        self._mtime = None

    def _current_identity(self):
        st = os.stat(self.path, follow_symlinks=False)
        if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1:
            raise RuntimeError("Unsafe Vault file")
        return self._file_identity(st)

    # ---- lifecycle -------------------------------------------------------
    def exists(self):
        return os.path.exists(self.path)

    @_serialized
    def create(self, master_password, iters=_DEFAULT_ITERS):
        if self.exists():
            raise FileExistsError(self.path)
        salt = os.urandom(16)
        self._iters = iters
        self._key = _derive(master_password, salt, iters)
        self._salt = salt
        self._data = {"secrets": {}}
        try:
            self._flush()
        except BaseException:
            self._forget()
            raise

    def _decrypt_file(self, master_password):
        before = self._current_identity()
        with open(self.path, "rb") as f:
            if self._file_identity(os.fstat(f.fileno())) != before:
                raise RuntimeError("Vault changed")
            blob = f.read()
        if self._current_identity() != before:
            raise RuntimeError("Vault changed")
        if len(blob) < 53 or blob[:4] != _MAGIC:
            raise ValueError("not a netconfig vault")
        ver = blob[4]
        if ver != _VERSION:
            raise ValueError(f"unsupported vault version {ver}")
        iters = struct.unpack(">I", blob[5:9])[0]
        salt = blob[9:25]
        nonce = blob[25:37]
        ct = blob[37:]
        key = _derive(master_password, salt, iters)
        try:
            pt = aead.decrypt(key, nonce, ct, aad=_MAGIC)
        except ValueError as exc:
            raise ValueError("wrong master password or corrupt vault") from exc
        return json.loads(pt.decode("utf-8")), key, salt, iters

    @_serialized
    def read_secrets_once(self, master_password, references):
        """Authenticate a single read without changing the process vault state."""
        data, _, _, _ = self._decrypt_file(master_password)
        secrets = data["secrets"]
        return {ref: ({} if set(secrets.get(ref) or {}) & {'cloud_credential','notification_url'} else dict(secrets.get(ref) or {})) for ref in references}

    @_serialized
    def unlock(self, master_password):
        try:
            before = self._current_identity()
            data, key, salt, iters = self._decrypt_file(master_password)
            if self._current_identity() != before:
                raise RuntimeError("Vault changed")
        except BaseException:
            # A failed password attempt must not discard a still-current unlocked view.
            if self._identity is not None:
                try:
                    if self._current_identity() != self._identity:
                        self._forget()
                except (OSError, RuntimeError):
                    self._forget()
            raise
        self._data, self._key, self._salt, self._iters = data, key, salt, iters
        self._identity = before
        self._mtime = os.path.getmtime(self.path)

    def _reload_if_changed(self):
        """Reload authenticated same-key changes; never serve a stale view."""
        if self._key is None:
            return
        try:
            before = self._current_identity()
            if before == self._identity:
                return
            with open(self.path, "rb") as f:
                if self._file_identity(os.fstat(f.fileno())) != before:
                    raise RuntimeError("Vault changed")
                blob = f.read()
            if (len(blob)<53 or blob[:4]!=_MAGIC or blob[4]!=_VERSION
                    or blob[9:25]!=self._salt or struct.unpack(">I",blob[5:9])[0]!=self._iters):
                raise RuntimeError("Vault key revision changed")
            data = json.loads(aead.decrypt(self._key, blob[25:37], blob[37:], aad=_MAGIC).decode("utf-8"))
            if self._current_identity() != before:
                raise RuntimeError("Vault changed")
            self._data = data
            self._identity = before
            self._mtime = os.path.getmtime(self.path)
        except Exception:
            self._forget()
            raise RuntimeError("Vault unavailable or changed; unlock again") from None

    def _flush(self):
        from .r8_hold import require_unheld
        require_unheld()
        if self._key is None:
            raise RuntimeError("vault locked")
        # Refuse to overwrite an unexpected revision even if an old, nonparticipating
        # writer ignored the lock. This check cannot fence hostile filesystem writers.
        if self._identity is None:
            if os.path.lexists(self.path):
                raise RuntimeError("Vault appeared during creation")
        elif self._current_identity() != self._identity:
            raise RuntimeError("Vault changed before write")
        pt = json.dumps(self._data, separators=(",", ":")).encode("utf-8")
        nonce = aead.random_nonce()
        ct = aead.encrypt(self._key, nonce, pt, aad=_MAGIC)
        header = _MAGIC + bytes([_VERSION]) + struct.pack(">I", self._iters) + self._salt + nonce
        fd, tmp = tempfile.mkstemp(prefix=".vault-write-", dir=os.path.dirname(self.path))
        published = False
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(header + ct)
                f.flush()
                os.fsync(f.fileno())
            if self._identity is None:
                if os.path.lexists(self.path):
                    raise RuntimeError("Vault appeared during creation")
            elif self._current_identity() != self._identity:
                raise RuntimeError("Vault changed before publish")
            os.replace(tmp, self.path)
            published = True
            self._identity = self._current_identity()
            self._mtime = os.path.getmtime(self.path)
            dirfd = os.open(os.path.dirname(self.path), os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(dirfd)
            except OSError:
                # Publication may already have occurred. Do not pretend rollback.
                self._forget()
                raise RuntimeError("Vault publication durability uncertain; unlock and review") from None
            finally:
                os.close(dirfd)
        except BaseException:
            if published:
                self._forget()
            raise
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)

    # ---- secret CRUD -----------------------------------------------------
    @staticmethod
    def _route_mapping(fields):
        """Extract only validated route metadata; never copy secret material."""
        if fields is None:
            return dict(state='absent',scopes=[])
        from .site_route_evidence import configured_scopes, MAX_EXPANDED_CONTEXTS
        try:
            scopes=configured_scopes(fields,limit=MAX_EXPANDED_CONTEXTS)
        except (ValueError,TypeError):
            return dict(state='invalid_mapping',scopes=[])
        return dict(state='unidentified' if scopes==[{}] else 'mapped',scopes=[] if scopes==[{}] else scopes)

    def _replace_secret(self, name, fields):
        """Publish mapping history and credential in the same encrypted file.

        The caller owns the stable Vault lock. No pre-upgrade history is inferred.
        """
        self._reload_if_changed()
        if self._key is None or self._identity!=self._current_identity():
            raise RuntimeError('Vault is unavailable or changed')
        original=self._data
        secrets=dict(original['secrets'])
        before=self._route_mapping(secrets.get(name))
        after=self._route_mapping(fields)
        if fields is None:
            secrets.pop(name,None)
        else:
            secrets[name]=copy.deepcopy(fields)
        replacement=dict(original,secrets=secrets)
        # An encrypted random per-reference epoch prevents ABA (delete/recreate,
        # or rotate away and back). No tombstone accumulation for deleted names.
        epochs=dict(original.get('credential_epochs', {}))
        if fields is None:
            epochs.pop(name,None)
        else:
            epochs[name]=os.urandom(32).hex()
        replacement['credential_epochs']=epochs
        if before!=after and (before['state'] in {'mapped','invalid_mapping'} or after['state'] in {'mapped','invalid_mapping'}):
            if not isinstance(name,str) or not name or len(name)>128:
                raise ValueError('Route mapping history requires a secret name of 1–128 characters')
            prior=original.get('route_context_history',dict(revision=0,evicted=0,events=[]))
            events=list(prior['events']); revision=prior['revision']+1; evicted=prior['evicted']
            now=time.time()
            if events and now<=events[-1]['recorded_at']:
                raise RuntimeError('Vault route history clock did not advance')
            events.append(dict(revision=revision,recorded_at=now,secret=name,before=before,after=after))
            while len(events)>_ROUTE_HISTORY_MAX_EVENTS or len(json.dumps(events,ensure_ascii=True,separators=(',',':')).encode('utf-8'))>_ROUTE_HISTORY_MAX_BYTES:
                events.pop(0);evicted+=1
            replacement['route_context_history']=dict(revision=revision,evicted=evicted,events=events)
        self._data=replacement
        try:
            self._flush()
        except BaseException:
            if self._key is not None:
                self._data=original
            raise

    @_serialized
    def set_secret(self, name, **fields):
        """Store a named credential. Mapping changes have encrypted metadata history."""
        self._replace_secret(name,{k:v for k,v in fields.items() if v is not None})

    @_serialized
    def merge_secret(self, name, fields, *, clear=()):
        """Apply a patch to the current revision without a stale read/merge/write."""
        self._reload_if_changed()
        if self._key is None:
            raise RuntimeError("vault locked")
        merged=copy.deepcopy(self._data['secrets'].get(name, {}))
        for field in clear:
            merged.pop(field,None)
        merged.update({k:v for k,v in fields.items() if v is not None})
        self.set_secret(name, **merged)
        return sorted(merged)

    @_serialized
    def is_unlocked(self):
        self._reload_if_changed()
        return self._key is not None

    @_serialized
    def route_context_history(self, *, before=None, limit=50):
        """Bounded metadata-only view, no credential values or current-state inference."""
        if type(limit) is not int or not 1<=limit<=50 or (before is not None and (type(before) is not int or before<1)):
            raise ValueError('Invalid route history cursor')
        self._reload_if_changed()
        if self._key is None or self._identity!=self._current_identity():
            raise RuntimeError('Vault is unavailable or changed')
        ledger=self._data.get('route_context_history',dict(revision=0,evicted=0,events=[]))
        events=[event for event in reversed(ledger['events']) if before is None or event['revision']<before]
        # Return a detached copy of the metadata, never mutable Vault state.
        return json.loads(json.dumps(dict(revision=ledger['revision'],evicted=ledger['evicted'],events=events[:limit],next_before=events[limit-1]['revision'] if len(events)>limit else None)))

    @_serialized
    def get_secret(self, name):
        self._reload_if_changed()
        if name not in self._data["secrets"] or set(self._data["secrets"][name]) & {"cloud_credential","notification_url"}:
            raise KeyError(name)
        return copy.deepcopy(self._data["secrets"][name])

    @_serialized
    def set_cloud_monitor_credential(self, reference, profile, material):
        """Dedicated cloud entry; never merge it with device/SMTP credentials."""
        from .cloud_read_adapter import identity, binding, host_for, _credential_value
        self._reload_if_changed()
        ident=identity(profile)
        if not ident or reference!='cloud-monitor-'+ident[0] or not binding(host_for(ident),profile):
            raise ValueError("Cloud Vault binding unavailable")
        _credential_value(ident,material)
        old=self._data['secrets'].get(reference)
        if old is not None and set(old)!={'cloud_profile','cloud_credential'}:
            raise ValueError("Cloud Vault name conflicts with another credential")
        self._replace_secret(reference,{'cloud_profile':profile,'cloud_credential':material})

    @_serialized
    def cloud_monitor_credential(self, reference, profile):
        """Read one dedicated credential and its opaque revision under the Vault lock."""
        import hmac
        self._reload_if_changed()
        if self._key is None or self._identity != self._current_identity():
            raise RuntimeError("Vault is unavailable or changed")
        fields=self._data['secrets'].get(reference, {})
        epoch=self._data.get('credential_epochs', {}).get(reference)
        if set(fields)!={'cloud_profile','cloud_credential'} or fields.get('cloud_profile')!=profile or not isinstance(fields.get('cloud_credential'),str) or not isinstance(epoch,str) or len(epoch)!=64 or any(c not in '0123456789abcdef' for c in epoch):
            raise ValueError("Cloud Vault binding unavailable")
        from .restore_fence import current
        payload=json.dumps([reference,profile,epoch,current(os.path.dirname(self.path))],separators=(',',':')).encode()
        proof=hmac.new(self._key,b'netconfig:cloud-monitor-v1\x00'+payload,hashlib.sha256).hexdigest()
        return fields['cloud_credential'],proof

    @_serialized
    def set_notification_endpoint(self, alias, url):
        from .notification_https import endpoint
        endpoint(alias,url)
        self._reload_if_changed()
        name='notification-webhook-'+alias
        old=self._data['secrets'].get(name)
        if old is not None and set(old)!={'notification_url'}:
            raise ValueError('Notification Vault name conflicts with another credential')
        self._replace_secret(name,{'notification_url':url})

    @_serialized
    def notification_endpoint(self, alias):
        from .notification_https import endpoint
        self._reload_if_changed()
        if self._key is None or self._identity!=self._current_identity():
            raise RuntimeError('Notification Vault unavailable')
        name='notification-webhook-'+alias
        fields=self._data['secrets'].get(name,{})
        if set(fields)!={'notification_url'}:
            raise ValueError('Notification Vault binding unavailable')
        url=fields['notification_url']; kind,host,_=endpoint(alias,url)
        proof=self.site_snmp_assignment_digest(json.dumps(['notification-https',alias,kind,host,url],separators=(',',':')).encode(),reference=name)
        return url,proof

    @_serialized
    def site_snmp_assignment_digest(self, payload, *, reference=None):
        """Opaque job identity bound to the unlocked Vault, not a DB-known key."""
        import hashlib
        import hmac
        self._reload_if_changed()
        if self._key is None or self._identity != self._current_identity():
            raise RuntimeError("Vault is unavailable or changed.")
        if reference is not None:
            if reference not in self._data['secrets']:
                raise KeyError(reference)
            epoch=self._data.get('credential_epochs', {}).get(reference, 'legacy')
            if epoch != 'legacy' and (not isinstance(epoch,str) or len(epoch)!=64 or any(c not in '0123456789abcdef' for c in epoch)):
                raise RuntimeError("Invalid credential epoch")
            # Epoch stays inside the encrypted Vault and opaque HMAC input.
            payload=b"netconfig:site-snmp-credential-epoch-v1\x00"+epoch.encode('ascii')+b"\x00"+payload
        from .restore_fence import current
        epoch = current(os.path.dirname(self.path))
        if epoch:
            payload = b"netconfig:site-snmp-restore-epoch-v1\x00" + epoch.encode() + b"\x00" + payload
        return hmac.new(self._key, b"netconfig:site-snmp-job-v1\x00"+payload, hashlib.sha256).hexdigest()

    @_serialized
    def site_snmp_authority_proof(self):
        """Proof of the exact authenticated, currently loaded Vault revision.

        Used only for explicitly controlled HA authority transfer. A copied or
        stale in-memory view must not authorize transfer to another revision.
        """
        import hmac
        self._reload_if_changed()
        key=self._key
        if key is None:
            raise RuntimeError("Vault locked")
        def identity(st):
            return (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
        with open(self.path,"rb") as stream:
            before=identity(os.fstat(stream.fileno()))
            if before[2] > 16*1024*1024:
                raise RuntimeError("Vault exceeds authority proof budget")
            blob=stream.read(16*1024*1024+1)
            if before != identity(os.fstat(stream.fileno())) or len(blob)!=before[2]:
                raise RuntimeError("Vault changed during authority proof")
        if (before != identity(os.stat(self.path)) or len(blob)<53 or blob[:4]!=_MAGIC
                or blob[4]!=_VERSION or blob[9:25]!=self._salt
                or struct.unpack(">I",blob[5:9])[0]!=self._iters):
            raise RuntimeError("Vault identity changed")
        data=json.loads(aead.decrypt(key,blob[25:37],blob[37:],aad=_MAGIC).decode("utf-8"))
        if data != self._data or self._key != key or before != identity(os.stat(self.path)):
            raise RuntimeError("Vault revision changed")
        from .restore_fence import current
        epoch = current(os.path.dirname(self.path))
        payload = hashlib.sha256(blob).digest()
        if epoch:
            payload += b"\x00restore-epoch-v1\x00" + epoch.encode()
        return hmac.new(key,b"netconfig:site-snmp-authority-v1\x00"+payload,hashlib.sha256).hexdigest()

    @_serialized
    def delete_secret(self, name):
        self._replace_secret(name,None)

    @_serialized
    def list_secrets(self):
        self._reload_if_changed()
        # Never returns secret material -- just names + which fields are present.
        out = {}
        for name, fields in self._data["secrets"].items():
            out[name] = sorted(fields.keys())
        return out

    @_serialized
    def change_master(self, new_password, iters=None):
        self._reload_if_changed()
        if self._key is None:
            raise RuntimeError("vault locked")
        old = (self._key, self._salt, self._iters)
        self._salt = os.urandom(16)
        if iters:
            self._iters = iters
        try:
            self._key = _derive(new_password, self._salt, self._iters)
            self._flush()
        except BaseException:
            if self._key is not None:
                self._key, self._salt, self._iters = old
            raise
