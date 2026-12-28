"""Bounded, offline RFC 7011 fixed-width IPFIX subset.

One decoder per explicitly supplied exporter transport session, in capture
order. No inference of identity, time coverage or sampling. Unsupported messages
fail atomically; discard the decoder on a capture gap or session change. Optional
monotonic template TTL for the separately authorized runtime; offline default
has no expiry. No withdrawal/redefinition.
"""
from dataclasses import dataclass
from ipaddress import ip_address
import struct
import math


class IPFIXDecodeError(ValueError):
    """Invalid or unsupported offline input (no payload included)."""


# Standard Information Elements only; name, minimum length, maximum length.
_FIELDS = {
    1: ('octetDeltaCount', 1, 8),
    2: ('packetDeltaCount', 1, 8),
    4: ('protocolIdentifier', 1, 1),
    7: ('sourceTransportPort', 1, 2),
    8: ('sourceIPv4Address', 4, 4),
    11: ('destinationTransportPort', 1, 2),
    12: ('destinationIPv4Address', 4, 4),
    27: ('sourceIPv6Address', 16, 16),
    28: ('destinationIPv6Address', 16, 16),
    150: ('flowStartSeconds', 4, 4),
    151: ('flowEndSeconds', 4, 4),
    # FLW-09 classification IEs (fixed width, RFC 7012 / IANA registry).
    5: ('ipClassOfService', 1, 1),
    10: ('ingressInterface', 1, 4),
    14: ('egressInterface', 1, 4),
    16: ('bgpSourceAsNumber', 1, 4),
    17: ('bgpDestinationAsNumber', 1, 4),
    61: ('flowDirection', 1, 1),
}
_ADDRESS = frozenset((8, 12, 27, 28))
MAX_TEMPLATES = 128
MAX_FIELDS = 32
MAX_RECORDS = 4096


@dataclass(frozen=True)
class IPFIXRecord:
    template_id: int
    fields: tuple[tuple[str, int | str], ...]


@dataclass(frozen=True)
class IPFIXMessage:
    export_time: int
    sequence_number: int
    observation_domain_id: int
    records: tuple[IPFIXRecord, ...]


class OfflineIPFIXDecoder:
    """Decode complete, caller-supplied message bytes; no I/O or shared state.

    Strict subset: known fixed-width standard IEs, regular template/data sets,
    zero padding shorter than a record, identical template refresh only.
    Missing IEs stay absent. Counts are raw exported values, not scaled totals.
    A rejected message leaves the template cache unchanged and invalidates
    this decoder. A new decoder and known templates are required afterward.
    """

    def __init__(self, *, template_ttl=None):
        self._templates = {}
        self._refresh = {}
        self._template_ttl = template_ttl
        self._last_clock = None
        self._invalidated = False

    def decode(self, data: bytes, *, observed_at=None) -> IPFIXMessage:
        if self._invalidated:
            raise IPFIXDecodeError('session invalidated; new decoder required')
        try:
            if self._template_ttl is not None:
                if (type(observed_at) not in (int, float) or not math.isfinite(observed_at) or
                        (self._last_clock is not None and observed_at < self._last_clock)):
                    raise IPFIXDecodeError("invalid template clock")
            return self._decode(data, observed_at)
        except IPFIXDecodeError:
            self._invalidated = True
            raise

    def _decode(self, data: bytes, observed_at=None) -> IPFIXMessage:
        if not isinstance(data, bytes) or not 16 <= len(data) <= 65535:
            raise IPFIXDecodeError('invalid message size or type')
        version, length, export_time, sequence, domain = struct.unpack_from('!HHIII', data)
        if version != 10 or length != len(data):
            raise IPFIXDecodeError('invalid IPFIX version or length')
        templates = self._templates.copy()
        refresh = self._refresh.copy()
        records = []
        offset = 16
        while offset < length:
            if length - offset < 4:
                raise IPFIXDecodeError('truncated set header')
            set_id, size = struct.unpack_from('!HH', data, offset)
            if size <= 4 or size > length - offset:
                raise IPFIXDecodeError('invalid set length')
            payload = data[offset + 4:offset + size]
            if set_id == 2:
                self._read_templates(payload, domain, templates, refresh, observed_at)
            elif set_id >= 256:
                fields = templates.get((domain, set_id))
                if fields is None:
                    raise IPFIXDecodeError('missing session/domain template')
                if self._template_ttl is not None and observed_at - refresh[(domain, set_id)] >= self._template_ttl:
                    raise IPFIXDecodeError('expired template')
                width = sum(n for _, n in fields)
                count, padding = divmod(len(payload), width)
                if not count or (padding and any(payload[-padding:])):
                    raise IPFIXDecodeError('invalid data record length or padding')
                if len(records) + count > MAX_RECORDS:
                    raise IPFIXDecodeError('record limit exceeded')
                for index in range(count):
                    pos = index * width
                    values = []
                    for ie, n in fields:
                        raw = payload[pos:pos + n]
                        value = str(ip_address(raw)) if ie in _ADDRESS else int.from_bytes(raw, 'big')
                        values.append((_FIELDS[ie][0], value))
                        pos += n
                    records.append(IPFIXRecord(set_id, tuple(values)))
            else:
                raise IPFIXDecodeError('unsupported set type')
            offset += size
        result = IPFIXMessage(export_time, sequence, domain, tuple(records))
        self._templates = templates
        self._refresh = refresh
        self._last_clock = observed_at
        return result

    @staticmethod
    def _read_templates(payload, domain, templates, refresh, observed_at):
        offset = 0
        while offset < len(payload):
            remaining = len(payload) - offset
            if remaining < 4:
                if offset and not any(payload[offset:]):
                    return
                raise IPFIXDecodeError('invalid template padding')
            template_id, count = struct.unpack_from('!HH', payload, offset)
            offset += 4
            if template_id < 256 or not 1 <= count <= MAX_FIELDS or count * 4 > len(payload) - offset:
                raise IPFIXDecodeError('invalid or unsupported template')
            fields = []
            seen = set()
            for _ in range(count):
                ie, n = struct.unpack_from('!HH', payload, offset)
                offset += 4
                spec = _FIELDS.get(ie)
                if spec is None or ie in seen or not spec[1] <= n <= spec[2]:
                    raise IPFIXDecodeError('unsupported field, duplicate or length')
                seen.add(ie)
                fields.append((ie, n))
            key = (domain, template_id)
            definition = tuple(fields)
            if key in templates and templates[key] != definition:
                raise IPFIXDecodeError('template redefinition unsupported; new session required')
            if key not in templates and len(templates) >= MAX_TEMPLATES:
                raise IPFIXDecodeError('template limit exceeded')
            templates[key] = definition
            refresh[key] = observed_at
