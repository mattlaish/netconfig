"""D01: explicitly authorized, bounded UDP IPFIX subset on the existing receiver.

Local single-console authority only. A saved policy is not device authentication.
No socket creation, discovery, transmission, sampling extrapolation or device writes.
"""
from dataclasses import dataclass, field
from contextlib import nullcontext
import ipaddress
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import struct
import tempfile
import threading
import time
import uuid

from .ipfix_offline import OfflineIPFIXDecoder, IPFIXDecodeError
from .r8_hold import require_unheld

MAX_PROFILES = 16
MAX_POLICY_BYTES = 65536
TEMPLATE_TTL = 300
MAX_EXPORT_SKEW = 300
_TOKEN = re.compile(r'[A-Za-z0-9_.:-]{1,128}')
_ID = re.compile(r'[0-9a-f]{32}')
_DRAFT = {'device', 'source_port', 'domain', 'evidence_ref', 'unsampled', 'controlled_udp'}
_SAVED = _DRAFT | {'source', 'device_created', 'device_updated', 'profile_id'}
_EMPTY = {'revision': '', 'profiles': []}
_ACTION = 'ipfix_policy_change_intent'
_CONFIRM = 'ipfix_policy_publication_confirmed'


def _policy_bytes(policy):
    return json.dumps(policy, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def _intent_detail(policy):
    return f'sha256={hashlib.sha256(_policy_bytes(policy)).hexdigest()}; profiles={len(policy["profiles"])}; restart required to enable'


class PolicyError(ValueError):
    pass


def _integer(value, low, high):
    return type(value) is int and low <= value <= high


def _stamp(value):
    return type(value) in (int, float) and 0 < value < 10**12 and math.isfinite(value)


def _valid_id(value):
    return isinstance(value, str) and _ID.fullmatch(value) is not None


def _draft_ok(p):
    return (isinstance(p, dict) and set(p) == _DRAFT and
            isinstance(p['device'], str) and 0 < len(p['device']) <= 128 and
            _integer(p['source_port'], 1, 65535) and _integer(p['domain'], 0, 0xffffffff) and
            isinstance(p['evidence_ref'], str) and _TOKEN.fullmatch(p['evidence_ref']) and
            p['unsampled'] is True and p['controlled_udp'] is True)


def _address(value):
    try:
        addr = ipaddress.IPv4Address(value)
    except (ValueError, TypeError):
        return False
    return isinstance(value, str) and str(addr) == value and not (addr.is_unspecified or addr.is_multicast or addr == ipaddress.IPv4Address('255.255.255.255'))


def source_key(p):
    # Under the existing 64-character exporter filter bound. Includes immutable
    # revision identity; never equal to a legacy source IP or another profile.
    return f"ipfix:{p['source']}:{p['domain']:08x}:{p['profile_id']}"


def _valid_saved(p):
    return (isinstance(p, dict) and set(p) == _SAVED and
            _draft_ok({k: p[k] for k in _DRAFT}) and _address(p['source']) and
            _valid_id(p['profile_id']) and _stamp(p['device_created']) and
            _stamp(p['device_updated']))


def _strict_json(data):
    def pairs(items):
        result = {}
        for k, v in items:
            if k in result:
                raise PolicyError('Duplicate policy field.')
            result[k] = v
        return result
    try:
        return json.loads(data, object_pairs_hook=pairs,
                          parse_constant=lambda _: (_ for _ in ()).throw(PolicyError('Invalid policy number.')))
    except (ValueError, TypeError, RecursionError, UnicodeError) as exc:
        raise PolicyError('Invalid IPFIX policy JSON.') from exc


def _validate_policy(obj):
    if (not isinstance(obj, dict) or set(obj) != {'revision', 'profiles'} or
            not _valid_id(obj['revision']) or not isinstance(obj['profiles'], list) or
            len(obj['profiles']) > MAX_PROFILES or not all(_valid_saved(p) for p in obj['profiles'])):
        raise PolicyError('Invalid saved IPFIX policy.')
    profiles = obj['profiles']
    if any(len({p[k] for p in profiles}) != len(profiles) for k in ('source', 'device', 'profile_id')):
        raise PolicyError('Ambiguous saved IPFIX policy.')
    return obj


def _device_matches(p, rows):
    matches = [d for d in rows if d.get('host') == p['source']]
    return (len(matches) == 1 and matches[0].get('name') == p['device'] and
            matches[0].get('enabled') is True and matches[0].get('netflow') is True and
            matches[0].get('created') == p['device_created'] and
            matches[0].get('updated') == p['device_updated'])


def _local_core(manager):
    # No new multi-node authority or Core-backend migration. Reject HA/site
    # configurations rather than silently extending this local policy.
    return (getattr(manager.db, 'dialect', None) == 'sqlite' and
            not manager.settings.get('optional_high_availability') and
            not manager.settings.get('optional_site_collectors') and
            not manager.settings.get('optional_site_snmp'))


class PolicyStore:
    """One local policy file; kept separate from legacy settings saves so a
    stale unrelated settings form cannot restore revoked IPFIX authorization.
    All mutations are explicit, versioned, audited and restart-to-enable.
    """
    def __init__(self, manager):
        self.manager = manager
        self.path = Path(manager.paths.home) / 'ipfix-policy.json'
        self.lock = threading.RLock()

    def read(self):
        with self.lock:
            try:
                fd = os.open(self.path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            except FileNotFoundError:
                return {'revision': '', 'profiles': []}
            except OSError:
                raise PolicyError('IPFIX policy unavailable.') from None
            try:
                st = os.fstat(fd)
                if (not stat.S_ISREG(st.st_mode) or st.st_uid != os.geteuid() or
                        st.st_mode & 0o077 or st.st_size > MAX_POLICY_BYTES):
                    raise PolicyError('Unsafe IPFIX policy file.')
                with os.fdopen(fd, 'rb') as f:
                    fd = None
                    raw = f.read(MAX_POLICY_BYTES + 1)
                if len(raw) > MAX_POLICY_BYTES:
                    raise PolicyError('IPFIX policy too large.')
                return _validate_policy(_strict_json(raw))
            finally:
                if fd is not None:
                    os.close(fd)

    def authorized_snapshot(self):
        """Called under the local DB lock before the policy lock. An old file
        cannot revive a revoked profile, and a failed publication after audit
        intent leaves admission off until explicit administrator review.
        """
        saved = self.read()
        if saved['profiles']:
            # Require both the latest intent and a subsequent confirmation of
            # durable file publication. Pre-confirmation policies require an
            # explicit administrator re-save; no implicit migration/admission.
            events = self.manager.db.conn.execute(
                'SELECT action,target,detail FROM audit WHERE action IN (?,?) ORDER BY id DESC LIMIT 2',
                (_ACTION, _CONFIRM)).fetchall()
            expected = (saved['revision'], _intent_detail(saved))
            if (len(events) != 2 or events[0]['action'] != _CONFIRM or
                    events[1]['action'] != _ACTION or
                    any((row['target'], row['detail']) != expected for row in events)):
                raise PolicyError('IPFIX policy lacks confirmed audited publication; review and re-save.')
        return saved

    def replace(self, actor, expected_revision, raw):
        # Only the existing admin settings handler calls this. The runtime
        # holds the same lock through admission/publication, so this is the
        # local revocation linearization point.
        if not isinstance(raw, str) or len(raw.encode('utf-8')) > MAX_POLICY_BYTES:
            raise PolicyError('IPFIX policy too large.')
        drafts = _strict_json(raw)
        if (not isinstance(drafts, list) or len(drafts) > MAX_PROFILES or
                not all(_draft_ok(p) for p in drafts)):
            raise PolicyError('Enter explicit device, source port, domain, evidence reference and both attestations.')
        require_unheld()
        if not _local_core(self.manager):
            raise PolicyError('IPFIX policy supports local SQLite Core only; HA/Site integration is not authorized.')
        with self.manager.db.conn.lock, self.lock:
            require_unheld()
            if not _local_core(self.manager):
                raise PolicyError('IPFIX policy supports local SQLite Core only; HA/Site integration is not authorized.')
            old = self.read()
            if expected_revision != old['revision']:
                raise PolicyError('IPFIX policy changed; reload before saving.')
            with self.manager.db.conn.lock:
                rows = self.manager.inv.all()
                profiles = []
                for d in drafts:
                    current = next((x for x in rows if x['name'] == d['device']), None)
                    if current is None or not _address(current.get('host')):
                        raise PolicyError('Use an existing enabled NetFlow device with an exact IPv4 Host.')
                    p = dict(d, source=current['host'], device_created=current['created'],
                             device_updated=current['updated'], profile_id=uuid.uuid4().hex)
                    if not _valid_saved(p) or not _device_matches(p, rows):
                        raise PolicyError('Device binding is disabled, ambiguous or changed.')
                    profiles.append(p)
                result = _validate_policy({'revision': uuid.uuid4().hex, 'profiles': profiles})
                encoded = _policy_bytes(result)
                if len(encoded) > MAX_POLICY_BYTES:
                    raise PolicyError('IPFIX policy too large.')
                # Audit intent before publishing. If audit fails, no policy
                # change. The DB and filesystem are not one transaction.
                self.manager.db.audit(actor, _ACTION, result['revision'], _intent_detail(result))
                fd, path = tempfile.mkstemp(prefix='.ipfix-policy-', dir=self.path.parent)
                try:
                    with os.fdopen(fd, 'wb') as f:
                        f.write(encoded)
                        f.flush()
                        os.fsync(f.fileno())
                    os.replace(path, self.path)
                    parent = os.open(self.path.parent, os.O_RDONLY | os.O_DIRECTORY)
                    try:
                        os.fsync(parent)
                    finally:
                        os.close(parent)
                finally:
                    if os.path.exists(path):
                        os.unlink(path)
                # Confirm only after file and directory sync and exact readback.
                # A failed/uncertain confirmation requires operator review;
                # no automatic retry or restoration of the previous revision.
                if self.read() != result:
                    raise PolicyError('IPFIX policy publication could not be verified.')
                self.manager.db.audit(actor, _CONFIRM, result['revision'], _intent_detail(result))
                return result


_STORE_LOCK = threading.Lock()


def store_for(manager):
    with _STORE_LOCK:
        if not hasattr(manager, '_ipfix_policy_store'):
            manager._ipfix_policy_store = PolicyStore(manager)
        return manager._ipfix_policy_store


def current_links(manager, dev):
    """Current exact binding only; historical profile scopes stay independent."""
    try:
        if not _local_core(manager):
            return []
        store = store_for(manager)
        with manager.db.conn.lock, store.lock:
            rows = manager.inv.all()
            return [source_key(p) for p in store.authorized_snapshot()['profiles']
                    if p['device'] == dev.get('name') and _device_matches(p, rows)]
    except Exception:
        return []


_PROV = {'version', 'policy_revision', 'profile_id', 'source', 'source_port', 'domain',
         'device', 'device_created', 'device_updated', 'evidence_ref', 'sampling',
         'session_epoch', 'export_time', 'sequence', 'template_id', 'record_index',
         'flow_start_seconds', 'flow_end_seconds'}


def validated_provenance(value, exporter):
    """Only fixed, typed metadata is accepted by history. Never raw datagrams."""
    if not isinstance(value, dict) or set(value) != _PROV:
        raise ValueError('Invalid IPFIX provenance')
    p = dict(value)
    saved = {k: p[k] for k in _SAVED - {'unsampled', 'controlled_udp'}}
    saved.update(unsampled=True, controlled_udp=True)
    if (type(p['version']) is not int or p['version'] != 10 or not _valid_saved(saved) or
            source_key(saved) != exporter or not _valid_id(p['policy_revision']) or
            not _valid_id(p['session_epoch']) or p['sampling'] != 'operator_attested_unsampled' or
            not _integer(p['export_time'], 0, 0xffffffff) or not _integer(p['sequence'], 0, 0xffffffff) or
            not _integer(p['template_id'], 256, 65535) or not _integer(p['record_index'], 0, 4095)):
        raise ValueError('Invalid IPFIX provenance')
    start, end = p['flow_start_seconds'], p['flow_end_seconds']
    if not ((start is None and end is None) or
            (_integer(start, 0, 0xffffffff) and _integer(end, start, p['export_time']))):
        raise ValueError('Invalid IPFIX flow time')
    return p


def _canonical(message, profile, revision, epoch, now):
    from .netflow import proto_name
    rows = []
    common = {'octetDeltaCount', 'packetDeltaCount', 'protocolIdentifier',
              'sourceTransportPort', 'destinationTransportPort'}
    times = {'flowStartSeconds', 'flowEndSeconds'}
    # Optional exporter classification (FLW-09); never part of provenance.
    classification = {'ipClassOfService', 'ingressInterface', 'egressInterface',
                      'bgpSourceAsNumber', 'bgpDestinationAsNumber', 'flowDirection'}
    for index, record in enumerate(message.records):
        values = dict(record.fields)
        v4 = {'sourceIPv4Address', 'destinationIPv4Address'}
        v6 = {'sourceIPv6Address', 'destinationIPv6Address'}
        keys = set(values) - classification
        pair = v4 if v4 <= keys else v6
        if keys not in (common | pair, common | pair | times):
            raise IPFIXDecodeError('unsupported canonical field profile')
        if pair == v4:
            src, dst = values['sourceIPv4Address'], values['destinationIPv4Address']
        else:
            src, dst = values['sourceIPv6Address'], values['destinationIPv6Address']
        prov = {k: profile[k] for k in _SAVED - {'unsampled', 'controlled_udp'}}
        prov.update(version=10, policy_revision=revision, sampling='operator_attested_unsampled',
                    session_epoch=epoch, export_time=message.export_time, sequence=message.sequence_number,
                    template_id=record.template_id, record_index=index,
                    flow_start_seconds=values.get('flowStartSeconds'), flow_end_seconds=values.get('flowEndSeconds'))
        exporter = source_key(profile)
        row = dict(ts=now, exporter=exporter, src=src, dst=dst,
                   sport=values['sourceTransportPort'], dport=values['destinationTransportPort'],
                   proto=proto_name(values['protocolIdentifier']), packets=values['packetDeltaCount'],
                   bytes=values['octetDeltaCount'], ipfix_provenance=validated_provenance(prov, exporter))
        if 'ipClassOfService' in values:
            row['dscp'] = (values['ipClassOfService'] >> 2) & 0x3F
        for ie, key in (('bgpSourceAsNumber', 'src_as'), ('bgpDestinationAsNumber', 'dst_as'),
                        ('ingressInterface', 'in_if'), ('egressInterface', 'out_if')):
            if values.get(ie):                       # 0 = not known to the exporter
                row[key] = values[ie]
        if values.get('flowDirection') in (0, 1):
            row['direction'] = ('ingress', 'egress')[values['flowDirection']]
        rows.append(row)
    return rows


@dataclass
class _Session:
    decoder: OfflineIPFIXDecoder = field(default_factory=lambda: OfflineIPFIXDecoder(template_ttl=TEMPLATE_TTL))
    epoch: str = field(default_factory=lambda: uuid.uuid4().hex)
    expected: int | None = None
    last_export: int | None = None
    blocked: bool = False


class Admission:
    """Only the existing Collector calls this; publication is a passed-in local
    callback, held under the authorization lock. No implicit resynchronization.
    """
    def __init__(self, store):
        self.store = store
        self.counts = dict.fromkeys(('disabled', 'unauthorized', 'binding_changed', 'format_rejected',
                                    'sequence_anomaly', 'session_blocked', 'publication_error', 'accepted_messages', 'accepted_records'), 0)
        self.revoked = False
        try:
            require_unheld()
            if not _local_core(store.manager):
                raise PolicyError('Local Core required.')
            with store.manager.db.conn.lock, store.lock:
                self.applied = store.authorized_snapshot()
        except Exception:
            self.applied = _EMPTY
            self.revoked = True
        self.profiles = {p['source']: p for p in self.applied['profiles']}
        self.sessions = {}

    def status(self):
        guard = self.store.manager.db.conn.lock if _local_core(self.store.manager) else nullcontext()
        with guard, self.store.lock:
            try:
                require_unheld()
                if not _local_core(self.store.manager):
                    raise PolicyError('Local Core required.')
                saved = self.store.authorized_snapshot()
                pending = saved != self.applied
                if pending or self.store.manager.settings.get('netflow_enabled') is not True:
                    self.revoked = True
                    self.sessions.clear()
            except Exception:
                pending = True
                self.revoked = True
                self.sessions.clear()
            if not self.revoked:
                try:
                    self._check_bindings()
                except Exception:
                    self.stop()
            active = len(self.profiles) - sum(state.blocked for state in self.sessions.values())
            return {**self.counts, 'enabled': active > 0 and not self.revoked,
                    'restart_required': pending or self.revoked or active != len(self.applied['profiles']),
                    'active_profiles': active if not self.revoked else 0,
                    'capture_completeness': 'UNKNOWN'}

    def _check_bindings(self):
        """Caller owns the Core and policy locks; stale bindings latch off."""
        rows = self.store.manager.inv.all()
        for source, profile in tuple(self.profiles.items()):
            if not _device_matches(profile, rows):
                self.profiles.pop(source)
                self.sessions.pop(source, None)
                self.counts['binding_changed'] += 1

    def stop(self):
        with self.store.lock:
            self.revoked = True
            self.sessions.clear()

    def accept(self, data, addr, publish, *, now=None, monotonic=None):
        now = time.time() if now is None else now
        monotonic = time.monotonic() if monotonic is None else monotonic
        # Cheap, bounded precheck: default-OFF or unrelated v10 datagrams do
        # not touch the Core or policy file, or allocate any decoder state.
        with self.store.lock:
            if self.revoked or not self.profiles:
                self.counts['disabled'] += 1
                return False
            p = self.profiles.get(addr[0])
            if p is None or addr[1] != p['source_port']:
                self.counts['unauthorized'] += 1
                return False
            if len(data) < 16 or struct.unpack_from('!I', data, 12)[0] != p['domain']:
                self.counts['unauthorized'] += 1
                return False
        guard = self.store.manager.db.conn.lock if _local_core(self.store.manager) else nullcontext()
        with guard, self.store.lock:
            try:
                require_unheld()
                if (self.revoked or not _local_core(self.store.manager) or
                        self.store.manager.settings.get('netflow_enabled') is not True or
                        self.store.authorized_snapshot() != self.applied):
                    self.stop()
            except Exception:
                self.stop()
            if self.revoked or self.profiles.get(addr[0]) != p:
                self.counts['disabled'] += 1
                return False
            with self.store.manager.db.conn.lock:
                try:
                    self._check_bindings()
                except Exception:
                    self.stop()
                if self.revoked or self.profiles.get(p['source']) != p:
                    return False
                state = self.sessions.setdefault(p['source'], _Session())
                if state.blocked:
                    self.counts['session_blocked'] += 1
                    return False
                try:
                    export_time, seq = struct.unpack_from('!II', data, 4)
                    if (not math.isfinite(now) or abs(export_time - now) > MAX_EXPORT_SKEW or
                            (state.last_export is not None and export_time < state.last_export) or
                            (state.expected is not None and seq != state.expected)):
                        self.counts['sequence_anomaly'] += 1
                        state.blocked = True
                        return False
                    if len(data) == 16:
                        raise IPFIXDecodeError('empty IPFIX message')
                    message = state.decoder.decode(data, observed_at=monotonic)
                    rows = _canonical(message, p, self.applied['revision'], state.epoch, now)
                except (IPFIXDecodeError, ValueError, TypeError, struct.error):
                    state.blocked = True
                    self.counts['format_rejected'] += 1
                    return False
                state.expected = (seq + len(message.records)) & 0xffffffff
                state.last_export = export_time
                # Recheck the existing local guards at the publication boundary.
                # This is cooperative local admission, not a physical fence.
                try:
                    require_unheld()
                    if (not _local_core(self.store.manager) or
                            self.store.manager.settings.get('netflow_enabled') is not True or
                            self.store.authorized_snapshot() != self.applied):
                        raise PolicyError('IPFIX admission changed.')
                    self._check_bindings()
                    if self.profiles.get(p['source']) != p:
                        raise PolicyError('IPFIX binding changed.')
                except Exception:
                    self.stop()
                    self.counts['disabled'] += 1
                    return False
                try:
                    publish(source_key(p), rows)
                except Exception:
                    # Publication may already have reached the ring. Never replay
                    # or assert a successful history commit on uncertain outcome.
                    state.blocked = True
                    self.counts['publication_error'] += 1
                    return False
                self.counts['accepted_messages'] += 1
                self.counts['accepted_records'] += len(rows)
                return True
