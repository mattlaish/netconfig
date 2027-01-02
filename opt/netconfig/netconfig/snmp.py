"""
snmp.py -- SNMP client for inventory enrichment, pure stdlib.

Purpose: SSH collection tells you a device's *config*; SNMP tells you cheaply what
a device *is* and whether it's alive -- sysName, sysDescr, sysObjectID, uptime,
contact, location. NetConfig uses it to enrich the inventory and flag
unreachable devices, not to pull configs (SNMP is a poor fit for that).

What's implemented, all in stdlib (socket + hashlib + hmac + the local AES):
  * A minimal BER/ASN.1 encoder+decoder (the subset SNMP needs).
  * SNMP v2c GET.
  * SNMP v3 (USM): engine discovery, then noAuthNoPriv / authNoPriv (HMAC-MD5 or
    HMAC-SHA) / authPriv (AES-128-CFB, RFC 3826), with RFC 3414 key localization.

Security note for the network estate: v2c sends its community string in
cleartext, so prefer v3 authPriv on any network where that matters. v2c remains
available as a fallback for gear that can't do v3.
"""

import hashlib
import ipaddress
import hmac
import os
import socket
import struct
import binascii
import re
import sys
import time as _time
from contextlib import contextmanager
from contextvars import ContextVar
from . import aes

_DEBUG = int(os.environ.get("NETCONFIG_SNMP_DEBUG", "0") or 0)
_TRACE_CALLBACK = ContextVar("netconfig_snmp_trace_callback", default=None)
_STRICT_WALKS = ContextVar("netconfig_snmp_strict_walks", default=False)


@contextmanager
def strict_walks():
    """Reject ambiguous/limited snapshots in the remote read-only worker only."""
    token = _STRICT_WALKS.set(True)
    try:
        yield
    finally:
        _STRICT_WALKS.reset(token)


def _oid_order(value):
    return tuple(int(part) for part in value.lstrip(".").split("."))


@contextmanager
def trace_capture(callback):
    """Attach a context-local metadata-only SNMP trace callback."""
    token = _TRACE_CALLBACK.set(callback)
    try:
        yield
    finally:
        _TRACE_CALLBACK.reset(token)

def _trace(event):
    callback = _TRACE_CALLBACK.get()
    if callback:
        try:
            callback(event)
        except Exception:
            pass


def set_debug(level):
    global _DEBUG
    _DEBUG = int(level)


def _dbg(level, msg):
    if _DEBUG >= level and not _STRICT_WALKS.get():
        sys.stderr.write("[snmp] " + msg + "\n")
        sys.stderr.flush()


def _hx(b, n=80):
    h = binascii.hexlify(b[:n]).decode()
    return h + ("..." if len(b) > n else "")


# ---- BER/ASN.1 ----------------------------------------------------------
# universal tags
INTEGER = 0x02
OCTET_STRING = 0x04
NULL = 0x05
OID = 0x06
SEQUENCE = 0x30
# application tags seen in responses
IPADDRESS = 0x40
COUNTER32 = 0x41
GAUGE32 = 0x42
TIMETICKS = 0x43
COUNTER64 = 0x46
NOSUCHOBJECT = 0x80
NOSUCHINSTANCE = 0x81
ENDOFMIBVIEW = 0x82
# PDU tags
GET_REQUEST = 0xA0
GET_NEXT = 0xA1
GET_RESPONSE = 0xA2
REPORT = 0xA8


class SNMPError(Exception):
    pass


class SNMPNoResponse(SNMPError):
    """No response from any attempted endpoint; cause not established."""


class SNMPAccessError(SNMPError):
    """A matching strict response reports noAccess or authorizationError."""


class SNMPBudgetError(SNMPError):
    """Strict bounded walk exhausted its collection budget."""


def _enc_len(n):
    if n < 0x80:
        return bytes([n])
    b = []
    while n:
        b.insert(0, n & 0xFF)
        n >>= 8
    return bytes([0x80 | len(b)]) + bytes(b)


def _tlv(tag, value):
    return bytes([tag]) + _enc_len(len(value)) + value


def enc_int(n):
    if n == 0:
        return _tlv(INTEGER, b"\x00")
    neg = n < 0
    v = n if not neg else (~n)
    b = []
    while v:
        b.insert(0, v & 0xFF)
        v >>= 8
    if not b:
        b = [0]
    if not neg and (b[0] & 0x80):
        b.insert(0, 0)
    if neg:
        # two's complement
        val = n & ((1 << (8 * len(b))) - 1)
        b = list(val.to_bytes(len(b), "big"))
        if not (b[0] & 0x80):
            b.insert(0, 0xFF)
    return _tlv(INTEGER, bytes(b))


def enc_octet(b):
    if isinstance(b, str):
        b = b.encode()
    return _tlv(OCTET_STRING, b)


def enc_null():
    return _tlv(NULL, b"")


def enc_oid(oid):
    parts = [int(x) for x in oid.strip(".").split(".")]
    if len(parts) < 2:
        raise SNMPError("bad OID")
    first = 40 * parts[0] + parts[1]
    body = bytearray([first])
    for p in parts[2:]:
        if p < 0x80:
            body.append(p)
        else:
            chunk = []
            while p:
                chunk.insert(0, p & 0x7F)
                p >>= 7
            for i in range(len(chunk) - 1):
                chunk[i] |= 0x80
            body += bytes(chunk)
    return _tlv(OID, bytes(body))


def enc_seq(*chunks):
    return _tlv(SEQUENCE, b"".join(chunks))


def _read_len(data, i):
    first = data[i]
    i += 1
    if first < 0x80:
        return first, i
    n = first & 0x7F
    val = int.from_bytes(data[i:i + n], "big")
    return val, i + n


def _parse_oid(body):
    if not body:
        return ""
    first = body[0]
    parts = [first // 40, first % 40]
    val = 0
    for b in body[1:]:
        val = (val << 7) | (b & 0x7F)
        if not (b & 0x80):
            parts.append(val)
            val = 0
    return "." + ".".join(str(p) for p in parts)


def decode(data, i=0):
    """Recursive TLV decode -> (tag, value, next_index). Constructed types
    return a list of children as value; primitives return python scalars/bytes."""
    tag = data[i]
    length, j = _read_len(data, i + 1)
    body = data[j:j + length]
    end = j + length
    if tag in (SEQUENCE, GET_REQUEST, GET_NEXT, GET_RESPONSE, REPORT):
        children = []
        k = 0
        while k < len(body):
            t, v, k = decode(body, k)
            children.append((t, v))
        return tag, children, end
    if tag == INTEGER or tag in (COUNTER32, GAUGE32, TIMETICKS, COUNTER64):
        # ASN.1 INTEGER is signed; application counters remain unsigned.
        # Preserve the legacy central display path while correcting strict SITE collection.
        return tag, int.from_bytes(body, "big", signed=(tag == INTEGER and _STRICT_WALKS.get())), end
    if tag == OID:
        return tag, _parse_oid(body), end
    if tag == OCTET_STRING:
        return tag, body, end
    if tag == IPADDRESS:
        return tag, ".".join(str(b) for b in body), end
    if tag == NULL or tag in (NOSUCHOBJECT, NOSUCHINSTANCE, ENDOFMIBVIEW):
        return tag, None, end
    return tag, body, end


# ---- common OIDs --------------------------------------------------------
SYS = {
    "sysDescr": ".1.3.6.1.2.1.1.1.0",
    "sysObjectID": ".1.3.6.1.2.1.1.2.0",
    "sysUpTime": ".1.3.6.1.2.1.1.3.0",
    "sysContact": ".1.3.6.1.2.1.1.4.0",
    "sysName": ".1.3.6.1.2.1.1.5.0",
    "sysLocation": ".1.3.6.1.2.1.1.6.0",
}


def _fmt_uptime(ticks):
    if ticks is None:
        return ""
    secs = ticks // 100
    d, rem = divmod(secs, 86400)
    h, rem = divmod(rem, 3600)
    m, s = divmod(rem, 60)
    return f"{d}d {h}h {m}m {s}s"


# ---- v2c ----------------------------------------------------------------
def _build_get_pdu(request_id, oids, pdu_tag=GET_REQUEST):
    varbinds = enc_seq(*[enc_seq(enc_oid(o), enc_null()) for o in oids])
    return _tlv(pdu_tag,
                enc_int(request_id) + enc_int(0) + enc_int(0) + varbinds)


def _extract_varbinds(pdu_children):
    """pdu_children: decoded list; find the varbind sequence and return
    [(oid, value)]."""
    # PDU: [req_id, err_status, err_index, varbind-list]
    vb = pdu_children[3][1]
    out = []
    for _, entry in vb:
        oid = entry[0][1]
        val = entry[1][1]
        out.append((oid, val))
    return out


def _strict_udp_exchange(host, port, payload, timeout, retries):
    # Connected UDP accepts packets only from the selected remote endpoint.
    # The parent worker bounds DNS and the aggregate duration independently.
    targets = socket.getaddrinfo(host, port, type=socket.SOCK_DGRAM)
    for family, socktype, proto, _, address in targets[:4]:
        for _attempt in range(retries + 1):
            try:
                with socket.socket(family, socktype, proto) as sock:
                    sock.settimeout(timeout)
                    sock.connect(address)
                    sock.send(payload)
                    return sock.recv(65535)
            except OSError:
                continue
    raise SNMPNoResponse("No response from the assigned SNMP endpoint")


def _udp_exchange(host, port, payload, timeout, retries=1):
    if _STRICT_WALKS.get():
        return _strict_udp_exchange(host, port, payload, timeout, retries)
    last = None
    for attempt in range(retries + 1):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(timeout)
        try:
            _dbg(1, f"send {len(payload)}B -> {host}:{port} (timeout {timeout}s, attempt {attempt + 1})")
            _dbg(2, f"  tx {_hx(payload)}")
            t0 = _time.time()
            s.sendto(payload, (host, port))
            data, _ = s.recvfrom(65535)
            elapsed = (_time.time() - t0) * 1000
            _dbg(1, f"recv {len(data)}B in {elapsed:.0f}ms")
            _dbg(2, f"  rx {_hx(data)}")
            _trace({"event_type": "udp_exchange", "operation": "SNMP request", "status": "ok",
                    "duration_ms": elapsed, "tx_bytes": len(payload), "rx_bytes": len(data),
                    "host": host, "port": port, "attempt": attempt + 1})
            return data
        except TimeoutError as e:
            last = e
            elapsed = (_time.time() - t0) * 1000
            _trace({"event_type": "udp_exchange", "operation": "SNMP request", "status": "timeout",
                    "duration_ms": elapsed, "tx_bytes": len(payload), "rx_bytes": 0,
                    "host": host, "port": port, "attempt": attempt + 1})
            _dbg(1, f"timeout after {timeout}s")
        finally:
            s.close()
    raise SNMPError(f"no SNMP response from {host}:{port} ({last})")


def get_v3(host, params, oids, port=161, timeout=2.0, retries=1):
    engine = _engine_for(params, host, port, timeout, retries)
    return _v3_request(host, params, oids, GET_REQUEST, engine, port, timeout, retries)


def getnext_v3(host, params, oids, engine, port=161, timeout=2.0, retries=1):
    return _v3_request(host, params, oids, GET_NEXT, engine, port, timeout, retries)


def _strict_tlv(data, pos, limit):
    if pos < 0 or pos + 2 > limit or limit > len(data):
        raise SNMPError("Invalid SNMP response encoding")
    tag, first = data[pos], data[pos + 1]
    start = pos + 2
    if first & 0x80:
        count = first & 0x7f
        if not 1 <= count <= 4 or start + count > limit:
            raise SNMPError("Invalid SNMP response length")
        length = int.from_bytes(data[start:start + count], "big")
        start += count
    else:
        length = first
    end = start + length
    if end > limit:
        raise SNMPError("Truncated SNMP response")
    return tag, start, end


def _strict_fields(data, start, end, tags):
    fields = []
    for expected in tags:
        tag, value, stop = _strict_tlv(data, start, end)
        if tag != expected:
            raise SNMPError("Unexpected SNMP response field")
        fields.append((value, stop))
        start = stop
    if start != end:
        raise SNMPError("Unexpected trailing SNMP response data")
    return fields


def _strict_pdu(pdu, rid, oids, *, getnext=False):
    if pdu[0] != GET_RESPONSE or len(pdu[1]) != 4:
        raise SNMPError("Unexpected SNMP response PDU")
    fields = pdu[1]
    if [x[0] for x in fields] != [INTEGER, INTEGER, INTEGER, SEQUENCE]:
        raise SNMPError("Malformed SNMP response PDU")
    if fields[0][1] == rid and fields[1][1] in (6, 16):
        raise SNMPAccessError("SNMP response reports denied access")
    if fields[0][1] == rid and fields[1][1] == 1:
        raise SNMPBudgetError("SNMP response reports tooBig")
    if fields[0][1] != rid or fields[1][1] or fields[2][1]:
        raise SNMPError("SNMP response does not match the request or reports an error")
    pairs = _extract_varbinds(fields)
    if len(pairs) != len(oids):
        raise SNMPError("Incomplete SNMP response")
    for expected, (returned, value) in zip(oids, pairs, strict=False):
        if not isinstance(returned, str) or (not getnext and _oid_order(returned) != _oid_order(expected)):
            raise SNMPError("SNMP response OID does not match the request")
        if getnext and value is not None and _oid_order(returned) <= _oid_order(expected):
            raise SNMPError("Non-advancing SNMP response OID")
    return pairs


def _strict_v2c(data, community, rid, oids, *, getnext=False):
    tag, start, end = _strict_tlv(data, 0, len(data))
    if tag != SEQUENCE or end != len(data):
        raise SNMPError("Invalid SNMPv2c response frame")
    _strict_fields(data, start, end, [INTEGER, OCTET_STRING, GET_RESPONSE])
    _, children, _ = decode(data)
    if children[0][1] != 1 or not hmac.compare_digest(children[1][1], community.encode() if isinstance(community, str) else community):
        raise SNMPError("SNMPv2c response credentials/version mismatch")
    return _strict_pdu(children[2], rid, oids, getnext=getnext)


def _strict_v3_header(data, msg_id, *, encrypted=False):
    tag, start, end = _strict_tlv(data, 0, len(data))
    if tag != SEQUENCE or end != len(data):
        raise SNMPError("Invalid SNMPv3 response frame")
    version, header, security, _scoped = _strict_fields(data, start, end, [INTEGER, SEQUENCE, OCTET_STRING, OCTET_STRING if encrypted else SEQUENCE])
    if data[version[0]:version[1]] != b"\x03":
        raise SNMPError("SNMPv3 version mismatch")
    msg, _size, flags, model = _strict_fields(data, *header, [INTEGER, INTEGER, OCTET_STRING, INTEGER])
    if int.from_bytes(data[msg[0]:msg[1]], "big") != msg_id or data[model[0]:model[1]] != b"\x03":
        raise SNMPError("SNMPv3 message identity/security model mismatch")
    flag = data[flags[0]:flags[1]]
    if len(flag) != 1 or flag[0] & ~7:
        raise SNMPError("Invalid SNMPv3 security flags")
    sec_tag, sec_start, sec_end = _strict_tlv(data, security[0], security[1])
    if sec_tag != SEQUENCE or sec_end != security[1]:
        raise SNMPError("Invalid SNMPv3 security parameters")
    fields = _strict_fields(data, sec_start, sec_end, [OCTET_STRING, INTEGER, INTEGER, OCTET_STRING, OCTET_STRING, OCTET_STRING])
    return flag[0], fields


def _strict_v3_security(data, msg_id, params, engine, hash_ctor, tag_len, auth_key):
    flags, fields = _strict_v3_header(data, msg_id, encrypted=bool(params.priv_proto))
    engine_id, boots, etime = engine
    values = [data[start:end] for start, end in fields]
    if flags & 3 != params.flags()[0] & 3 or values[0] != engine_id or values[3] != params.username.encode():
        raise SNMPError("SNMPv3 response security identity/level mismatch")
    if params.auth_proto:
        start, end = fields[4]
        if end - start != tag_len:
            raise SNMPError("Invalid SNMPv3 authentication field")
        message = data[:start] + bytes(tag_len) + data[end:]
        expected = hmac.new(auth_key, message, hash_ctor).digest()[:tag_len]
        if not hmac.compare_digest(expected, values[4]):
            raise SNMPError("SNMPv3 response authentication failed")
        if int.from_bytes(values[1], "big") != boots or abs(int.from_bytes(values[2], "big") - etime) > 150:
            raise SNMPError("SNMPv3 response is outside the authoritative engine time window")
    elif values[4]:
        raise SNMPError("Unexpected SNMPv3 authentication field")
    if (params.priv_proto and len(values[5]) != 8) or (not params.priv_proto and values[5]):
        raise SNMPError("Invalid SNMPv3 privacy field")


def getnext_v2c(host, community, oids, port=161, timeout=2.0, retries=1):
    rid = struct.unpack(">I", os.urandom(4))[0] & 0x7FFFFFFF
    pdu = _build_get_pdu(rid, oids, GET_NEXT)
    msg = enc_seq(enc_int(1), enc_octet(community), pdu)
    data = _udp_exchange(host, port, msg, timeout, retries)
    if _STRICT_WALKS.get():
        return _strict_v2c(data, community, rid, oids, getnext=True)
    _, children, _ = decode(data)
    return _extract_varbinds(children[2][1])


def _walk_table_impl(host, columns, *, version="v2c", community="public", v3=None,
               port=161, timeout=2.0, retries=1, max_rows=512, single=False):
    """Walk a set of table columns (base OIDs) in lock-step via GETNEXT and
    return {row_index: {column_base: value}}. Works for v2c and v3; for v3 the
    engine is discovered once and reused for the whole walk.

    single=True walks one OID per request (like `snmpwalk`), for agents that
    reject multi-varbind GETNEXT."""
    if single:
        merged = {}
        for c in columns:
            part = _walk_table_impl(host, [c], version=version, community=community, v3=v3,
                              port=port, timeout=timeout, retries=retries,
                              max_rows=max_rows, single=False)
            for idx, d in part.items():
                merged.setdefault(idx, {}).update(d)
        if _STRICT_WALKS.get() and len(merged) >= max_rows:
            raise SNMPBudgetError("Merged table snapshot limit reached")
        return merged
    engine = _engine_for(v3, host, port, timeout, retries) if version == "v3" else None
    active = [[c, c] for c in columns]
    rows = {}
    guard = 0
    _dbg(1, f"walk: {len(columns)} columns, version={version}, max_rows={max_rows}")
    while active and guard < max_rows:
        guard += 1
        send = [a[1] for a in active]
        _dbg(2, f"  iter {guard}: GETNEXT {len(send)} varbinds")
        if version == "v3":
            vbs = getnext_v3(host, v3, send, engine, port, timeout, retries)
        else:
            vbs = getnext_v2c(host, community, send, port, timeout, retries)
        if len(vbs) != len(active):
            if _STRICT_WALKS.get():
                raise SNMPError("Incomplete table response")
            _dbg(1, f"  WARNING: asked {len(active)} varbinds, agent returned {len(vbs)} "
                    f"(agent may not support multi-varbind GETNEXT)")
        still = []
        for (base, _cur), (oid, val) in zip(active, vbs, strict=False):
            if oid.startswith(base + ".") and val is not None:
                if _STRICT_WALKS.get() and _oid_order(oid) <= _oid_order(_cur):
                    raise SNMPError("Non-advancing table walk")
                idx = oid[len(base) + 1:]
                rows.setdefault(idx, {})[base] = val
                still.append([base, oid])
        active = still
    if _STRICT_WALKS.get() and (active or len(rows) >= max_rows):
        raise SNMPBudgetError("Table snapshot limit reached")
    _dbg(1, f"walk done: {len(rows)} rows in {guard} iteration(s)")
    return rows


def walk_table(host, columns, *, version="v2c", community="public", v3=None,
               port=161, timeout=2.0, retries=1, max_rows=512, single=False):
    # Only a context-local SITE-04 capture records fixed table names, never values.
    from . import site_snmp_quality as quality
    try:
        rows = _walk_table_impl(host, columns, version=version, community=community, v3=v3,
                                port=port, timeout=timeout, retries=retries, max_rows=max_rows, single=single)
    except Exception as exc:
        quality.record_columns(columns, error=exc)
        raise
    quality.record_columns(columns, rows)
    return rows


# ---- interface table (IF-MIB) ------------------------------------------
IF = {
    "descr": ".1.3.6.1.2.1.2.2.1.2",
    "type": ".1.3.6.1.2.1.2.2.1.3",
    "phys": ".1.3.6.1.2.1.2.2.1.6",
    "name": ".1.3.6.1.2.1.31.1.1.1.1",
    "alias": ".1.3.6.1.2.1.31.1.1.1.18",
    "speed": ".1.3.6.1.2.1.2.2.1.5",
    "admin": ".1.3.6.1.2.1.2.2.1.7",
    "oper": ".1.3.6.1.2.1.2.2.1.8",
    "in_octets": ".1.3.6.1.2.1.2.2.1.10",
    "in_errors": ".1.3.6.1.2.1.2.2.1.14",
    "in_discards": ".1.3.6.1.2.1.2.2.1.13",
    "out_octets": ".1.3.6.1.2.1.2.2.1.16",
    "out_errors": ".1.3.6.1.2.1.2.2.1.20",
    "out_discards": ".1.3.6.1.2.1.2.2.1.19",
    "in_hc_octets": ".1.3.6.1.2.1.31.1.1.1.6",
    "out_hc_octets": ".1.3.6.1.2.1.31.1.1.1.10",
    "high_speed": ".1.3.6.1.2.1.31.1.1.1.15",
    "discontinuity": ".1.3.6.1.2.1.31.1.1.1.19",
}
_IF_STATUS = {1: "up", 2: "down", 3: "testing", 4: "unknown", 5: "dormant",
              6: "notPresent", 7: "lowerLayerDown"}


def _mac_from_octets(val):
    """SNMP OctetString MAC -> aa:bb:cc:dd:ee:ff."""
    if not _STRICT_WALKS.get():
        if isinstance(val, bytes):
            return ":".join(f"{v:02x}" for v in val) if len(val) == 6 else ""
        if isinstance(val, str):
            text = val.strip()
            if (re.fullmatch(r"(?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}", text)
                    or re.fullmatch(r"(?:[0-9a-fA-F]{2}-){5}[0-9a-fA-F]{2}", text)
                    or re.fullmatch(r"(?:[0-9a-fA-F]{2}\s+){5}[0-9a-fA-F]{2}", text)
                    or re.fullmatch(r"(?:[0-9a-fA-F]{4}\.){2}[0-9a-fA-F]{4}", text)):
                text = re.sub(r"[:.\s-]", "", text)
            if re.fullmatch(r"[0-9a-fA-F]{12}", text):
                return ":".join(text[i:i+2].lower() for i in range(0, 12, 2))
        return ""
    if isinstance(val, bytes):
        b = val
    elif isinstance(val, str):
        # net-snmp may render as 'aa:bb:..' or raw; try hex-pairs
        parts = re.split(r"[:\s]", val.strip())
        try:
            b = bytes(int(p, 16) for p in parts if p)
        except ValueError:
            return val
    else:
        return str(val)
    return ":".join(f"{x:02x}" for x in b) if b else ""


def _mac_from_oid_tail(tail):
    """Six trailing OID sub-ids -> MAC string."""
    if not _STRICT_WALKS.get():
        parts = tail.split(".")
        if len(parts) != 6 or any(not re.fullmatch(r"[0-9]{1,3}", p) or int(p) > 255 for p in parts):
            return ""
        return ":".join(f"{int(p):02x}" for p in parts)
    nums = [int(x) for x in tail.split(".") if x != ""]
    if len(nums) >= 6:
        return ":".join("%02x" % (n & 0xFF) for n in nums[-6:])
    return ""


def poll_arp(host, *, port=161, version="v2c", community="public",
             v3=None, timeout=2.0, retries=1):
    """IP-MIB ipNetToMediaTable -> list of {ip, mac, ifindex}."""
    PHYS = ".1.3.6.1.2.1.4.22.1.2"   # ipNetToMediaPhysAddress
    NET = ".1.3.6.1.2.1.4.22.1.3"    # ipNetToMediaNetAddress
    from . import site_snmp_quality as quality
    typ_oid = '.1.3.6.1.2.1.4.22.1.4'
    typed = _STRICT_WALKS.get() and quality.typed_legacy_neighbors()
    columns = [PHYS, NET, typ_oid] if typed else [PHYS, NET]
    rows = walk_table(host, columns, version=version, community=community,
                      v3=v3, port=port, timeout=timeout, retries=retries)
    if not rows:
        rows = walk_table(host, columns, version=version, community=community,
                          v3=v3, port=port, timeout=timeout, retries=retries, single=True)
    out = []
    for idx, cols in rows.items():
        # index is ifIndex.a.b.c.d
        parts = idx.split(".")
        ifindex = parts[0] if parts else ""
        ip = ".".join(parts[1:5]) if len(parts) >= 5 else cols.get(NET, "")
        mac = _mac_from_octets(cols.get(PHYS))
        if _STRICT_WALKS.get() and not re.fullmatch(r"(?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}",mac):
            from . import site_snmp_quality as quality
            quality.record("ip_net_to_media", "invalid_or_incomplete", replace=True)
            quality.record_resource("ip_net_to_media", idx, "missing_identity")
            if quality.positive_network():
                continue
            raise SNMPError("Legacy neighbor row lacks a usable MAC")
        if mac:
            if _STRICT_WALKS.get() and (len(parts)!=5 or not all(part.isdigit() for part in parts)
                    or not 0<int(ifindex)<2**31 or any(int(part)>255 for part in parts[1:])):
                from . import site_snmp_quality as quality
                quality.record("ip_net_to_media", "invalid_or_incomplete", replace=True)
                quality.record_resource("ip_net_to_media", idx, "invalid_snapshot")
                if quality.positive_network():
                    continue
                raise SNMPError("Invalid legacy neighbor index")
            if _STRICT_WALKS.get():
                from . import site_snmp_quality as quality
                from .site04_positive_network import inet_index_matches
                if quality.positive_network():
                    family, reported = _inet_address(cols.get(NET))
                    if (family != 'ipv4' or reported != ip or not inet_index_matches(idx,ip,ifindex,legacy=True)
                            or ipaddress.ip_address(ip).is_unspecified or ipaddress.ip_address(ip).is_multicast
                            or mac == '00:00:00:00:00:00' or int(mac[:2],16) & 1):
                        quality.record('ip_net_to_media','invalid_or_incomplete',replace=True)
                        quality.record_resource('ip_net_to_media',idx,'invalid_snapshot')
                        continue
            if typed and (type(cols.get(typ_oid)) is not int or cols[typ_oid] not in (3,4)):
                quality.record('ip_net_to_media','invalid_or_incomplete',replace=True)
                quality.record_resource('ip_net_to_media',idx,'invalid_snapshot')
                continue
            row = {"ip": ip, "mac": mac, "ifindex": ifindex}
            if typed:
                row['neighbor_type'] = {3:'dynamic',4:'static'}[cols[typ_oid]]
            out.append(row)
    if _STRICT_WALKS.get() and rows and not out:
        from . import site_snmp_quality as quality
        if quality.positive_network():
            raise quality.EvidenceError("missing_identity")
    return out


def _inet_address(value, addr_type=None):
    """Best-effort InetAddress -> (family, text) without guessing malformed rows."""
    try:
        if isinstance(value, bytes):
            if len(value) in (4, 16):
                ip = ipaddress.ip_address(value)
                return ("ipv4" if ip.version == 4 else "ipv6", str(ip))
            return ("", "")
        text = str(value or "").strip()
        if not text:
            return ("", "")
        ip = ipaddress.ip_address(text)
        return ("ipv4" if ip.version == 4 else "ipv6", str(ip))
    except ValueError:
        return ("", "")


BGP_STATES = {1: "idle", 2: "connect", 3: "active", 4: "opensent", 5: "openconfirm", 6: "established"}
OSPF_STATES = {1: "down", 2: "attempt", 3: "init", 4: "twoWay", 5: "exchangeStart",
               6: "exchange", 7: "loading", 8: "full"}
ROUTING_UP = {("bgp", "established"), ("ospf", "full")}
MAX_ROUTING_NEIGHBORS = 1024


def _dotted(value):
    """IpAddress-typed value as dotted quad; '' when it is not one."""
    if isinstance(value, (bytes, bytearray)) and len(value) == 4:
        return ".".join(str(b) for b in value)
    if isinstance(value, str):
        try:
            return str(ipaddress.IPv4Address(value))
        except ValueError:
            return ""
    return ""


def _count(value):
    return str(value) if type(value) is int and value >= 0 else ""


def poll_routing_neighbors(host, *, port=161, version="v2c", community="public",
                           v3=None, timeout=2.0, retries=1):
    """BGP4-MIB bgpPeerTable and OSPF-MIB ospfNbrTable (standard MIB-2, IPv4 peers).

    Read-only. An agent without these MIBs returns no rows, never an error.
    Rows whose index is not a valid IPv4 address are skipped.
    """
    BGP = ".1.3.6.1.2.1.15.3.1"
    B_STATE, B_ADMIN, B_AS = BGP + ".2", BGP + ".3", BGP + ".9"
    B_TRANS, B_TIME = BGP + ".15", BGP + ".16"
    OSPF = ".1.3.6.1.2.1.14.10.1"
    O_RID, O_STATE, O_EVENTS = OSPF + ".3", OSPF + ".6", OSPF + ".7"
    kw = dict(version=version, community=community, v3=v3, port=port, timeout=timeout, retries=retries,
              max_rows=MAX_ROUTING_NEIGHBORS)
    out = []
    for idx, cols in walk_table(host, [B_STATE, B_ADMIN, B_AS, B_TRANS, B_TIME], **kw).items():
        neighbor = _dotted(idx)
        if not neighbor or type(cols.get(B_STATE)) is not int:
            continue
        out.append({"protocol": "bgp", "neighbor": neighbor, "remote_as": _count(cols.get(B_AS)),
                    "router_id": "", "state": BGP_STATES.get(cols[B_STATE], "unknown"),
                    "admin_state": {1: "stop", 2: "start"}.get(cols.get(B_ADMIN), ""),
                    "established_seconds": _count(cols.get(B_TIME)), "transitions": _count(cols.get(B_TRANS))})
    for idx, cols in walk_table(host, [O_RID, O_STATE, O_EVENTS], **kw).items():
        parts = idx.split(".")
        neighbor = _dotted(".".join(parts[:4])) if len(parts) == 5 else ""
        if not neighbor or type(cols.get(O_STATE)) is not int:
            continue
        # Address-less (unnumbered) neighbours are keyed by interface index.
        if neighbor == "0.0.0.0":
            neighbor = "ifindex:" + parts[4]
        out.append({"protocol": "ospf", "neighbor": neighbor, "remote_as": "",
                    "router_id": _dotted(cols.get(O_RID)), "state": OSPF_STATES.get(cols[O_STATE], "unknown"),
                    "admin_state": "", "established_seconds": "", "transitions": _count(cols.get(O_EVENTS))})
    return out[:MAX_ROUTING_NEIGHBORS]


def poll_ip_neighbors(host, *, port=161, version="v2c", community="public",
                      v3=None, timeout=2.0, retries=1, ifdescr=None):
    """IP-MIB ipNetToPhysicalTable, with legacy IPv4 fallback.

    Returns normalized records with source/provenance; malformed or secret-like
    data is never persisted.
    """
    ADDR_TYPE = ".1.3.6.1.2.1.4.35.1.2"
    NET = ".1.3.6.1.2.1.4.35.1.3"
    PHYS = ".1.3.6.1.2.1.4.35.1.4"
    NTYPE = ".1.3.6.1.2.1.4.35.1.6"
    STATE = ".1.3.6.1.2.1.4.35.1.7"
    from . import site_snmp_quality as quality
    from .site04_positive_network import modern_neighbor_index
    indexed = _STRICT_WALKS.get() and quality.positive_network()
    # RFC 4293: address family and address are not-accessible index objects.
    # GETNEXT starting at these bases is legal; retain optional compatibility
    # diagnostics for agents that expose them. They are not required values
    # in negotiated Site evidence and cannot override the instance OID.
    columns = [ADDR_TYPE, NET, PHYS, NTYPE, STATE]
    rows = walk_table(host, columns, version=version,
                      community=community, v3=v3, port=port, timeout=timeout, retries=retries)
    if not rows:
        rows = walk_table(host, columns, version=version,
                          community=community, v3=v3, port=port, timeout=timeout, retries=retries,
                          single=True)
    ifdescr = ifdescr or {}
    type_map = {1: "other", 2: "invalid", 3: "dynamic", 4: "static", 5: "local"}
    state_map = {1: "reachable", 2: "stale", 3: "delay", 4: "probe", 5: "invalid",
                 6: "unknown", 7: "incomplete"}
    out = []
    for idx, cols in rows.items():
        parts = idx.split(".")
        ifindex = parts[0] if parts else ""
        family, ip = _inet_address(cols.get(NET), cols.get(ADDR_TYPE))
        if indexed:
            try:
                ifindex, ip = modern_neighbor_index(idx)
                address = ipaddress.ip_address(ip)
                family = 'ipv4' if address.version == 4 else 'ipv6'
                # Retain consistency checks for nonstandard agents that
                # return index columns. Never override the instance.
                if (ADDR_TYPE in cols and (type(cols[ADDR_TYPE]) is not int or
                        cols[ADDR_TYPE] != (1 if address.version == 4 else 2))) or (
                        NET in cols and _inet_address(cols[NET]) != (family, ip)):
                    raise ValueError('Contradictory index objects')
            except ValueError:
                quality.record('ip_net_to_physical','invalid_or_incomplete',replace=True)
                quality.record_resource('ip_net_to_physical',idx,'missing_join')
                continue
        mac = _mac_from_octets(cols.get(PHYS))
        if not family or not ip or not mac or (_STRICT_WALKS.get() and not re.fullmatch(r"(?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}",mac)):
            if _STRICT_WALKS.get():
                from . import site_snmp_quality as quality
                quality.record("ip_net_to_physical", "invalid_or_incomplete", replace=True)
                quality.record_resource("ip_net_to_physical", idx, "missing_identity")
                if quality.positive_network():
                    continue
                raise SNMPError("IP neighbor row cannot be projected completely")
            continue
        ntype = cols.get(NTYPE)
        state = cols.get(STATE)
        if _STRICT_WALKS.get():
            from . import site_snmp_quality as quality
            from .site04_positive_network import inet_index_matches
            if quality.positive_network() and (not inet_index_matches(idx,ip,ifindex,cols.get(ADDR_TYPE))
                    or ipaddress.ip_address(ip).is_unspecified or ipaddress.ip_address(ip).is_multicast
                    or ntype == 2 or state in (5,7) or mac == '00:00:00:00:00:00' or int(mac[:2],16) & 1):
                quality.record('ip_net_to_physical','invalid_or_incomplete',replace=True)
                quality.record_resource('ip_net_to_physical',idx,'invalid_snapshot')
                continue
        out.append({
            "ip": ip, "address_family": family, "mac": mac, "ifindex": ifindex,
            "ifdescr": ifdescr.get(str(ifindex), ""),
            "neighbor_type": type_map.get(ntype, str(ntype or "")),
            "state": state_map.get(state, str(state or "")),
            "source": "ipNetToPhysicalTable",
        })
    if out:
        return out
    if _STRICT_WALKS.get() and rows:
        from . import site_snmp_quality as quality
        if quality.positive_network():
            raise quality.EvidenceError('missing_identity')
    # Compatibility fallback for older agents.  This cannot provide IPv6 or
    # neighbour-state metadata, so provenance remains explicit.
    for row in poll_arp(host, port=port, version=version, community=community,
                        v3=v3, timeout=timeout, retries=retries):
        try:
            ip = str(ipaddress.ip_address(row.get("ip", "")))
        except ValueError:
            continue
        out.append({
            "ip": ip, "address_family": "ipv4", "mac": row.get("mac", ""),
            "ifindex": row.get("ifindex", ""),
            "ifdescr": ifdescr.get(str(row.get("ifindex", "")), ""),
            "neighbor_type": row.get("neighbor_type", ""), "state": "", "source": "ipNetToMediaTable",
        })
    return out


def _bridge_port_map(rows, column):
    """Preserve central compatibility; strict Site evidence cannot coerce bad joins."""
    mapped = {}
    for port, cols in rows.items():
        value = cols.get(column)
        if _STRICT_WALKS.get() and (not re.fullmatch(r"[1-9][0-9]{0,4}", port)
                or int(port) > 65535 or type(value) is not int or not 0 < value < 2**31):
            continue
        try:
            mapped[str(port)] = str(int(value))
        except (TypeError, ValueError):
            pass
    return mapped


def _valid_bridge_join(port, ifindex):
    return (bool(re.fullmatch(r"0|[1-9][0-9]{0,4}", port)) and int(port) <= 65535
            and (port == "0" or (bool(re.fullmatch(r"[1-9][0-9]{0,9}", ifindex))
                                 and int(ifindex) < 2**31)))


def poll_vlan_fdb(host, *, port=161, version="v2c", community="public",
                  v3=None, timeout=2.0, retries=1, ifdescr=None):
    """Q-BRIDGE-MIB FDB with explicit FDB-ID -> VLAN mapping.

    VLAN is emitted only when the Q-BRIDGE mapping is unambiguous.  Shared-VLAN
    learning contexts therefore remain unresolved rather than being guessed.
    """
    FDB_PORT = ".1.3.6.1.2.1.17.7.1.2.2.1.2"
    FDB_STATUS = ".1.3.6.1.2.1.17.7.1.2.2.1.3"
    VLAN_FDB_ID = ".1.3.6.1.2.1.17.7.1.4.2.1.3"
    BP_IFINDEX = ".1.3.6.1.2.1.17.1.4.1.2"
    fdb = walk_table(host, [FDB_PORT, FDB_STATUS], version=version, community=community,
                     v3=v3, port=port, timeout=timeout, retries=retries)
    if not fdb:
        fdb = walk_table(host, [FDB_PORT, FDB_STATUS], version=version, community=community,
                         v3=v3, port=port, timeout=timeout, retries=retries, single=True)
    vlan_rows = walk_table(host, [VLAN_FDB_ID], version=version, community=community,
                           v3=v3, port=port, timeout=timeout, retries=retries)
    bp = walk_table(host, [BP_IFINDEX], version=version, community=community,
                    v3=v3, port=port, timeout=timeout, retries=retries)
    bp_map = _bridge_port_map(bp, BP_IFINDEX)
    fdb_to_vlans = {}
    vlan_to_fdbs = {}
    for idx, cols in vlan_rows.items():
        value = cols.get(VLAN_FDB_ID)
        if _STRICT_WALKS.get() and (not re.fullmatch(r"(?:0|[1-9][0-9]{0,9})\.[1-9][0-9]{0,9}", idx)
                or int(idx.split(".")[0]) >= 2**32 or type(value) is not int or not 0 <= value < 2**32):
            continue
        try:
            vlan = str(int(idx.split(".")[-1]))
            fdb_id = str(int(value))
        except (TypeError, ValueError):
            continue
        if 1 <= int(vlan) <= 4094:
            fdb_to_vlans.setdefault(fdb_id, set()).add(vlan)
            vlan_to_fdbs.setdefault(vlan,set()).add(fdb_id)
    status_map = {1: "other", 2: "invalid", 3: "learned", 4: "self", 5: "mgmt"}
    ifdescr = ifdescr or {}
    from . import site_snmp_quality as quality
    positive = _STRICT_WALKS.get() and quality.positive_network()
    conflicting_fdbs = {f for ids in vlan_to_fdbs.values() if len(ids) > 1 for f in ids} if positive else set()
    out = []
    for idx, cols in fdb.items():
        parts = [p for p in idx.split(".") if p]
        if _STRICT_WALKS.get() and (len(parts)!=7 or not all(p.isdigit() for p in parts)
                or any(int(p)>255 for p in parts[1:])):
            raise SNMPError("Invalid Q-BRIDGE FDB index")
        if len(parts) < 7:
            continue
        fdb_id = parts[0]
        mac = _mac_from_oid_tail(".".join(parts[-6:]))
        bridge_port = cols.get(FDB_PORT)
        if not mac or bridge_port in (None, ""):
            if _STRICT_WALKS.get():
                from . import site_snmp_quality as quality
                quality.record("q_bridge_fdb", "invalid_or_incomplete", replace=True)
                quality.record_resource("q_bridge_fdb",idx,"missing_identity")
                if positive:
                    continue
                raise SNMPError("Q-BRIDGE FDB row cannot be projected completely")
            continue
        if _STRICT_WALKS.get() and (type(bridge_port) is not int or not 0 <= bridge_port <= 65535):
            from . import site_snmp_quality as quality
            quality.record("q_bridge_fdb", "invalid_or_incomplete", replace=True)
            quality.record_resource("q_bridge_fdb", idx, "invalid_snapshot")
            if positive:
                continue
            raise quality.EvidenceError("invalid_snapshot")
        bridge_port = str(int(bridge_port)) if str(bridge_port).lstrip("-").isdigit() else str(bridge_port)
        ifindex = bp_map.get(bridge_port, "")
        vlans = sorted(fdb_to_vlans.get(str(fdb_id), set()), key=lambda x: int(x))
        vlan_id = vlans[0] if len(vlans) == 1 else ""
        if positive:
            if not _valid_bridge_join(bridge_port,ifindex) or not vlans or fdb_id in conflicting_fdbs:
                if not _valid_bridge_join(bridge_port,ifindex):
                    quality.record('bridge_ports','invalid_or_incomplete',replace=True)
                if not vlans or fdb_id in conflicting_fdbs:
                    quality.record('vlan_fdb_mapping','invalid_or_incomplete',replace=True)
                quality.record('q_bridge_fdb','invalid_or_incomplete',replace=True)
                quality.record_resource('q_bridge_fdb',idx,'missing_join')
                continue
            if cols.get(FDB_STATUS) == 2:
                quality.record('q_bridge_fdb','invalid_or_incomplete',replace=True)
                quality.record_resource('q_bridge_fdb',idx,'invalid_snapshot')
                continue
            if bridge_port == '0':
                ifindex = ''
        out.append({
            "vlan_id": vlan_id, "fdb_id": str(fdb_id), "mac": mac,
            "bridge_port": bridge_port, "ifindex": ifindex,
            "ifdescr": ifdescr.get(ifindex, ""),
            "status": status_map.get(cols.get(FDB_STATUS), str(cols.get(FDB_STATUS) or "")),
            "source": "Q-BRIDGE-MIB",
        })
    if out:
        if _STRICT_WALKS.get() and not positive:
            from . import site_snmp_quality as quality
            # A positive FDB row must join to the corresponding observed
            # bridge-port and FDB-ID mappings, not merely any mapping row.
            # Port zero is a legitimate non-forwarding/unknown-port value;
            # a shared FDB remains ambiguous rather than selecting one VLAN.
            invalid_ports = any(not _valid_bridge_join(row["bridge_port"], row["ifindex"]) for row in out)
            invalid_vlans = any(not fdb_to_vlans.get(row["fdb_id"]) for row in out)
            if invalid_ports:
                quality.record("bridge_ports", "invalid_or_incomplete", replace=True)
            if invalid_vlans:
                quality.record("vlan_fdb_mapping", "invalid_or_incomplete", replace=True)
            if invalid_ports or invalid_vlans:
                for idx, row in zip(fdb, out, strict=False):
                    if not _valid_bridge_join(row['bridge_port'],row['ifindex']) or not fdb_to_vlans.get(row['fdb_id']):
                        quality.record_resource('q_bridge_fdb',idx,'missing_join')
                raise quality.EvidenceError("missing_identity")
        return out
    if positive and fdb:
        raise quality.EvidenceError("missing_identity")
    # Compatibility fallback preserves legacy visibility but deliberately leaves
    # vlan_id empty because BRIDGE-MIB has no VLAN context.
    legacy = poll_mac_table(host, port=port, version=version, community=community,
                            v3=v3, timeout=timeout, retries=retries, ifdescr=ifdescr)
    return [{
        "vlan_id": "", "fdb_id": "", "mac": r.get("mac", ""),
        "bridge_port": r.get("port", ""), "ifindex": r.get("ifindex", ""),
        "ifdescr": r.get("ifdescr", ""), "status": "", "source": "BRIDGE-MIB",
    } for r in legacy]


def poll_mac_table(host, *, port=161, version="v2c", community="public",
                   v3=None, timeout=2.0, retries=1, ifdescr=None):
    """BRIDGE-MIB dot1dTpFdbTable -> list of {mac, port, ifindex, ifdescr}.
    Maps bridge port -> ifIndex via dot1dBasePortIfIndex, then ifIndex -> name
    via the supplied ifdescr map (from poll_interfaces)."""
    FDB_PORT = ".1.3.6.1.2.1.17.4.3.1.2"     # dot1dTpFdbPort (index = MAC)
    BP_IFINDEX = ".1.3.6.1.2.1.17.1.4.1.2"   # dot1dBasePortIfIndex
    fdb = walk_table(host, [FDB_PORT], version=version, community=community,
                     v3=v3, port=port, timeout=timeout, retries=retries)
    if not fdb:
        fdb = walk_table(host, [FDB_PORT], version=version, community=community,
                         v3=v3, port=port, timeout=timeout, retries=retries, single=True)
    bp = walk_table(host, [BP_IFINDEX], version=version, community=community,
                    v3=v3, port=port, timeout=timeout, retries=retries)
    bp_map = _bridge_port_map(bp, BP_IFINDEX)
    ifdescr = ifdescr or {}
    from . import site_snmp_quality as quality
    positive = _STRICT_WALKS.get() and quality.positive_network()
    out = []
    for tail, cols in fdb.items():
        if _STRICT_WALKS.get() and (len(tail.split("."))!=6 or not all(p.isdigit() and int(p)<=255 for p in tail.split("."))):
            raise SNMPError("Invalid BRIDGE FDB index")
        mac = _mac_from_oid_tail(tail)
        bport = cols.get(FDB_PORT)
        if not mac or bport in (None, ""):
            if _STRICT_WALKS.get():
                from . import site_snmp_quality as quality
                quality.record("bridge_fdb", "invalid_or_incomplete", replace=True)
                quality.record_resource("bridge_fdb",tail,"missing_identity")
                if positive:
                    continue
                raise SNMPError("BRIDGE FDB row cannot be projected completely")
            continue
        if _STRICT_WALKS.get() and (type(bport) is not int or not 0 <= bport <= 65535):
            from . import site_snmp_quality as quality
            quality.record("bridge_fdb", "invalid_or_incomplete", replace=True)
            quality.record_resource("bridge_fdb", tail, "invalid_snapshot")
            if positive:
                continue
            raise quality.EvidenceError("invalid_snapshot")
        ifindex = bp_map.get(str(int(bport))) if str(bport).lstrip("-").isdigit() else ""
        if positive and not _valid_bridge_join(str(bport),ifindex or ''):
            quality.record('bridge_ports','invalid_or_incomplete',replace=True)
            quality.record('bridge_fdb','invalid_or_incomplete',replace=True)
            quality.record_resource('bridge_fdb',tail,'missing_join')
            continue
        if positive and bport == 0:
            ifindex = ''
        out.append({"mac": mac, "port": str(bport), "ifindex": ifindex or "",
                    "ifdescr": ifdescr.get(ifindex or "", "")})
    if positive and fdb and not out:
        raise quality.EvidenceError("missing_identity")
    if _STRICT_WALKS.get() and not positive and any(not _valid_bridge_join(row["port"], row["ifindex"]) for row in out):
        from . import site_snmp_quality as quality
        quality.record("bridge_ports", "invalid_or_incomplete", replace=True)
        for idx, row in zip(fdb, out, strict=False):
            if not _valid_bridge_join(row['port'],row['ifindex']):
                quality.record_resource('bridge_fdb',idx,'missing_join')
        raise quality.EvidenceError("missing_identity")
    return out


def poll_interfaces(host, *, port=161, version="v2c", community="public",
                    v3=None, timeout=2.0, retries=1):
    """Return a list of per-interface dicts from the IF-MIB ifTable."""
    cols = list(IF.values())
    rows = walk_table(host, cols, version=version, community=community, v3=v3,
                      port=port, timeout=timeout, retries=retries,max_rows=4096)
    if not rows:
        _dbg(1, "interface walk empty via multi-varbind GETNEXT; retrying one OID at a time")
        rows = walk_table(host, cols, version=version, community=community, v3=v3,
                          port=port, timeout=timeout, retries=retries,max_rows=4096,single=True)
    if len(rows)>=4096:
        raise SNMPBudgetError("Interface table limit reached; refusing a possibly incomplete snapshot")
    rev = {v: k for k, v in IF.items()}
    out = []
    for idx in sorted(rows, key=lambda x: [int(p) for p in x.split(".") if p.isdigit()] or [0]):
        r = rows[idx]
        rec = {"ifindex": idx}
        for base, val in r.items():
            key = rev[base]
            if key in ("descr", "name", "alias"):
                rec[key] = val.decode("utf-8", "replace").strip() if isinstance(val, bytes) else ("" if val is None else str(val))
            elif key == "phys":
                rec[key] = _mac_from_octets(val)
            elif key in ("admin", "oper"):
                rec[key] = _IF_STATUS.get(val, str(val))
            else:
                rec[key] = val
        out.append(rec)
    if _STRICT_WALKS.get():
        from . import site_snmp_quality as quality
        core = {v for v in IF.values() if '.1.3.6.1.2.1.2.2.1.' in v}
        extended = set(IF.values()) - core
        invalid = set()
        has_ifx = any(extended.intersection(raw) for raw in rows.values())
        for rec in out:
            idx = rec['ifindex']
            raw = rows[idx]
            if not core.intersection(raw):
                quality.record('ifx_table','invalid_or_incomplete',replace=True)
                quality.record_resource('ifx_table',idx,'orphan_ifx')
                invalid.add(idx)
            elif (not quality.valid_resource_index(idx) or '.' in idx or not 0 < int(idx) < 2**31
                    or not quality.interface_core(rec)
                    or type(raw.get(IF['admin'])) is not int or type(raw.get(IF['oper'])) is not int):
                quality.record('if_table','invalid_or_incomplete',replace=True)
                quality.record_resource('if_table',idx,'missing_identity' if not quality.interface_identity(rec) else 'invalid_snapshot')
                invalid.add(idx)
            elif not extended.intersection(raw):
                if has_ifx:
                    quality.record('ifx_table','partial_columns')
                quality.record_resource('ifx_table',idx,'optional_ifx_missing')
        if invalid:
            if not quality.positive_interfaces() or len(invalid) == len(out):
                raise quality.EvidenceError('missing_identity')
            out = [row for row in out if row['ifindex'] not in invalid]
    return out


def _extend_priv_key_blumenthal(kul, hash_ctor, keylen):
    """Extend a localized privacy key for AES-192/AES-256.

    Net-SNMP's ``AES-192``/``AES-256`` names use the Blumenthal draft
    extension.  Starting with Kul, append H(Kul) (and, if ever needed,
    H(Kul || H(Kul)) ...) until the requested AES key length is available.
    This intentionally differs from the Cisco/Reeder localization variant.
    """
    key = bytearray(kul)
    while len(key) < keylen:
        key += hash_ctor(bytes(key)).digest()
    return bytes(key[:keylen])


def _extend_priv_key_reeder(kul, engine_id, hash_ctor, keylen):
    """Extend Kul using the Cisco/Reeder algorithm.

    Kept as an explicit compatibility option (``aes192c``/``aes256c``).
    Historically NetConfig applied this algorithm to the generic AES-192/256
    names, which is not compatible with Net-SNMP's standard AES-192/AES-256
    mapping and caused authPriv timeouts against devices such as FortiGate.
    """
    key = bytearray(kul)
    while len(key) < keylen:
        ku = hash_ctor(bytes(key)).digest()
        next_kul = hash_ctor(ku + engine_id + ku).digest()
        key += next_kul
    return bytes(key[:keylen])


def _localized_for(params, engine_id):
    """Return cached USM keys for one engine (RFC 3414 KDF is intentionally costly)."""
    cached = params._localized_keys.get(engine_id)
    ctor, tag_len = _AUTH[params.auth_proto]
    if cached:
        return ctor, tag_len, cached[0], cached[1]
    auth_key = password_to_key(params.auth_pass, engine_id, ctor)
    priv_key = None
    if params.priv_proto:
        keylen = _PRIV_KEYLEN[params.priv_proto]
        base = password_to_key(params.priv_pass, engine_id, ctor)
        if len(base) >= keylen:
            priv_key = base[:keylen]
        elif params.priv_proto in ("aes192c", "aes256c"):
            priv_key = _extend_priv_key_reeder(base, engine_id, ctor, keylen)
        else:
            priv_key = _extend_priv_key_blumenthal(base, ctor, keylen)
    params._localized_keys[engine_id] = (auth_key, priv_key)
    return ctor, tag_len, auth_key, priv_key


def _v3_request(host, params, oids, pdu_tag, engine, port=161, timeout=2.0, retries=1):
    engine_id, boots, etime = engine
    if params.context_name and (not _STRICT_WALKS.get() or not params.auth_proto):
        raise SNMPError("Named SNMPv3 context requires authenticated strict collection")
    hash_ctor = None
    auth_key = priv_key = None
    tl = 12
    if params.auth_proto:
        hash_ctor, tl, auth_key, priv_key = _localized_for(params, engine_id)

    msg_id = struct.unpack(">I", os.urandom(4))[0] & 0x7FFFFFFF
    scoped = enc_seq(enc_octet(engine_id), enc_octet(params.context_name),
                     _build_get_pdu(msg_id & 0x7FFFFFFF, oids, pdu_tag))

    priv_param = b""
    scoped_field = scoped
    encrypted = False
    if params.priv_proto:
        salt = os.urandom(8)
        iv = struct.pack(">II", boots, etime) + salt
        enc = aes.cfb128_encrypt(priv_key, iv, scoped)
        scoped_field = enc
        priv_param = salt
        encrypted = True

    auth_param = b"\x00" * tl if params.auth_proto else b""
    sec = _usm_params(engine_id, boots, etime, params.username.encode(),
                      auth_param, priv_param)
    msg = _v3_message(msg_id, params.flags(), sec, scoped_field, encrypted)

    if params.auth_proto:
        digest = hmac.new(auth_key, msg, hash_ctor).digest()[:tl]
        if _STRICT_WALKS.get():
            _, fields = _strict_v3_header(msg, msg_id, encrypted=encrypted)
            start, end = fields[4]
            if end - start != tl or msg[start:end] != bytes(tl):
                raise SNMPError("Invalid outgoing SNMPv3 authentication field")
            msg = msg[:start] + digest + msg[end:]
        else:
            placeholder = b"\x04" + bytes([tl]) + b"\x00" * tl
            idx = msg.find(placeholder)
            if idx < 0:
                raise SNMPError("internal: auth placeholder not found")
            msg = msg[:idx + 2] + digest + msg[idx + 2 + tl:]

    data = _udp_exchange(host, port, msg, timeout, retries)
    if _STRICT_WALKS.get():
        _strict_v3_security(data, msg_id, params, engine, hash_ctor, tl, auth_key)
    _, top, _ = decode(data)
    resp_sec_octets = top[2][1]
    _, rsec, _ = decode(resp_sec_octets)
    resp_boots = rsec[1][1]
    resp_time = rsec[2][1]
    resp_priv = rsec[5][1]
    data_field = top[3]
    if data_field[0] == OCTET_STRING:  # encrypted response
        if not params.priv_proto:
            raise SNMPError("got encrypted response but no priv configured")
        iv = struct.pack(">II", resp_boots, resp_time) + resp_priv
        dec = aes.cfb128_decrypt(priv_key, iv, data_field[1])
        _, scoped_resp, _ = decode(dec)
    else:
        scoped_resp = data_field[1]
    pdu = scoped_resp[2]
    if _STRICT_WALKS.get():
        if scoped_resp[0][1] != engine_id or scoped_resp[1][1] != params.context_name:
            raise SNMPError("SNMPv3 scoped response identity mismatch")
        return _strict_pdu(pdu, msg_id, oids, getnext=pdu_tag == GET_NEXT)
    if pdu[0] == REPORT:
        raise SNMPError("SNMP v3 report (auth/priv/user error) from agent")
    return _extract_varbinds(pdu[1])


def get_v2c(host, community, oids, port=161, timeout=2.0, retries=1):
    rid = struct.unpack(">I", os.urandom(4))[0] & 0x7FFFFFFF
    pdu = _build_get_pdu(rid, oids)
    msg = enc_seq(enc_int(1), enc_octet(community), pdu)  # version 1 == v2c
    data = _udp_exchange(host, port, msg, timeout, retries)
    if _STRICT_WALKS.get():
        return _strict_v2c(data, community, rid, oids)
    _, children, _ = decode(data)
    return _extract_varbinds(children[2][1])


# ---- v3 USM -------------------------------------------------------------
def password_to_key(password, engine_id, hash_ctor):
    """RFC 3414 password-to-key with engine localization."""
    if not isinstance(password, str) or not password:
        raise SNMPError("SNMPv3 password is missing. Enter the authentication or privacy password in the SNMP credentials.")
    pw = password.encode()
    plen = len(pw)
    h = hash_ctor()
    count = 0
    idx = 0
    while count < 1048576:
        block = bytearray(64)
        for i in range(64):
            block[i] = pw[idx % plen]
            idx += 1
        h.update(block)
        count += 64
    ku = h.digest()
    return hash_ctor(ku + engine_id + ku).digest()


_AUTH = {
    "md5": (hashlib.md5, 12),
    "sha": (hashlib.sha1, 12),
    "sha1": (hashlib.sha1, 12),
    "sha224": (hashlib.sha224, 16),   # RFC 7860: usmHMAC128SHA224, 128-bit tag
    "sha256": (hashlib.sha256, 24),   # usmHMAC192SHA256, 192-bit tag
    "sha384": (hashlib.sha384, 32),   # usmHMAC256SHA384, 256-bit tag
    "sha512": (hashlib.sha512, 48),   # usmHMAC384SHA512, 384-bit tag
}


def _norm_auth(p):
    if not p:
        return None
    k = str(p).lower().replace("-", "").replace("_", "").replace(" ", "")
    aliases = {"sha": "sha1", "hmacsha": "sha1", "sha1": "sha1", "md5": "md5",
               "sha2224": "sha224", "sha224": "sha224",
               "sha2256": "sha256", "sha256": "sha256",
               "sha2384": "sha384", "sha384": "sha384",
               "sha2512": "sha512", "sha512": "sha512"}
    if k not in aliases:
        raise SNMPError(f"unsupported auth protocol {p!r} "
                        f"(use md5, sha, sha224, sha256, sha384, sha512)")
    return aliases[k]


def _norm_priv(p):
    if not p:
        return None
    k = str(p).lower().replace("-", "").replace("_", "").replace(" ", "")
    aliases = {"aes": "aes128", "aes128": "aes128", "aescfb128": "aes128",
               "aes192": "aes192", "aes256": "aes256",
               "aes192c": "aes192c", "aes256c": "aes256c",
               "aes192cisco": "aes192c", "aes256cisco": "aes256c",
               "des": "des"}
    if k not in aliases:
        raise SNMPError(f"unsupported privacy protocol {p!r} "
                        f"(use aes/aes128, aes192, aes256, aes192c, aes256c)")
    if aliases[k] == "des":
        raise SNMPError("DES privacy is deprecated and not supported; use AES")
    return aliases[k]


# priv protocol -> AES key length in bytes
_PRIV_KEYLEN = {"aes128": 16, "aes192": 24, "aes256": 32, "aes192c": 24, "aes256c": 32}


def net_snmp_priv_name(proto):
    """Return the Net-SNMP command-line spelling for a normalized protocol."""
    return {
        "aes128": "AES",
        "aes192": "AES-192",
        "aes256": "AES-256",
        "aes192c": "AES-192-C",
        "aes256c": "AES-256-C",
    }.get(_norm_priv(proto), str(proto or "").upper())


class V3Params:
    def __init__(self, username, auth_proto=None, auth_pass=None,
                 priv_proto=None, priv_pass=None, *, context_name=""):
        if not isinstance(username, str) or not username:
            raise SNMPError("SNMPv3 username is missing. Enter it in the SNMP credentials.")
        if not isinstance(context_name,str) or (context_name and not re.fullmatch(r"[A-Za-z0-9_.:/-]{1,32}",context_name)):
            raise SNMPError("Invalid named SNMPv3 context")
        self.context_name = context_name.encode("ascii")
        self.username = username
        self.auth_proto = _norm_auth(auth_proto)          # md5|sha1|sha224|sha256|sha384|sha512
        self.auth_pass = auth_pass
        self.priv_proto = _norm_priv(priv_proto)          # aes128|aes192|aes256|aes192c|aes256c
        self.priv_pass = priv_pass or auth_pass
        self._localized_keys = {}
        self._engines = {}
        if self.priv_proto and not self.auth_proto:
            raise SNMPError("SNMPv3 encryption requires an authentication protocol (authPriv).")
        if self.auth_proto and (not isinstance(self.auth_pass, str) or not self.auth_pass):
            raise SNMPError("SNMPv3 authentication password is missing. Enter it in the SNMP credentials.")
        if self.priv_proto and (not isinstance(self.priv_pass, str) or not self.priv_pass):
            raise SNMPError("SNMPv3 privacy password is missing. Enter it in the SNMP credentials.")

    @property
    def level(self):
        if self.priv_proto:
            return "authPriv"
        if self.auth_proto:
            return "authNoPriv"
        return "noAuthNoPriv"

    def flags(self):
        f = 0x04  # reportable
        if self.auth_proto:
            f |= 0x01
        if self.priv_proto:
            f |= 0x02
        return bytes([f])


def _usm_params(engine_id, boots, time_, user, auth_param, priv_param):
    return enc_octet(enc_seq(
        enc_octet(engine_id), enc_int(boots), enc_int(time_),
        enc_octet(user), enc_octet(auth_param), enc_octet(priv_param)))


def _v3_message(msg_id, flags, sec_params, scoped_or_enc, encrypted):
    header = enc_seq(enc_int(msg_id), enc_int(65507),
                     enc_octet(flags), enc_int(3))
    data = enc_octet(scoped_or_enc) if encrypted else scoped_or_enc
    return enc_seq(enc_int(3), header, sec_params, data)


def _discover_engine(host, port, timeout, retries):
    """Send an unauthenticated get for engine discovery; parse the Report."""
    msg_id = struct.unpack(">I", os.urandom(4))[0] & 0x7FFFFFFF
    sec = _usm_params(b"", 0, 0, b"", b"", b"")
    scoped = enc_seq(enc_octet(b""), enc_octet(b""),
                     _build_get_pdu(1, [], GET_REQUEST))
    msg = _v3_message(msg_id, bytes([0x04]), sec, scoped, False)
    data = _udp_exchange(host, port, msg, timeout, retries)
    if _STRICT_WALKS.get():
        flags, _ = _strict_v3_header(data, msg_id)
        if flags & 3:
            raise SNMPError("Invalid engine discovery security level")
    _, top, _ = decode(data)
    # top: [version, header, secParams(OCTET), data]
    sec_octets = top[2][1]
    _, secseq, _ = decode(sec_octets)
    engine_id = secseq[0][1]
    boots = secseq[1][1]
    etime = secseq[2][1]
    if not engine_id:
        raise SNMPError("engine discovery returned no engineID")
    _dbg(1, f"v3 engine: id={binascii.hexlify(engine_id).decode()} boots={boots} time={etime}")
    return engine_id, boots, etime


def _engine_for(params, host, port, timeout, retries):
    """Discover an SNMPv3 engine once per target for this poll operation."""
    key = (str(host), int(port))
    engine = params._engines.get(key)
    if engine is None:
        engine = _discover_engine(host, port, timeout, retries)
        params._engines[key] = engine
    return engine


# ---- high-level: poll system group -------------------------------------
def _fmt_value(val):
    """Render a decoded SNMP value for display."""
    if isinstance(val, bytes):
        try:
            s = val.decode("utf-8")
            if all((32 <= ord(c) < 127) or c in "\t\r\n" for c in s):
                return s.strip()
        except Exception:
            pass
        return "0x" + val.hex()
    return str(val)


def walk_subtree(host, root, *, version="v2c", community="public", v3=None,
                 port=161, timeout=2.0, retries=1, max_vars=400, raw_values=False):
    """Walk every OID under `root` via GETNEXT (one at a time, like snmpwalk).
    Returns a list of (oid, value_str). Bounded by max_vars."""
    engine = _engine_for(v3, host, port, timeout, retries) if version == "v3" else None
    root = root.lstrip(".")
    cur = "." + root
    out = []
    guard = 0
    while guard < max_vars:
        guard += 1
        if version == "v3":
            vbs = getnext_v3(host, v3, [cur], engine, port, timeout, retries)
        else:
            vbs = getnext_v2c(host, community, [cur], port, timeout, retries)
        if _STRICT_WALKS.get() and len(vbs) != 1:
            raise SNMPError("Incomplete subtree response")
        if not vbs:
            break
        oid, val = vbs[0]
        noid = oid.lstrip(".")
        if val is None or not (noid == root or noid.startswith(root + ".")):
            break
        if _STRICT_WALKS.get() and _oid_order(oid) <= _oid_order(cur):
            raise SNMPError("Non-advancing subtree walk")
        out.append((noid, val if raw_values else _fmt_value(val)))
        cur = oid
    if _STRICT_WALKS.get() and len(out) >= max_vars:
        raise SNMPBudgetError("Subtree snapshot limit reached")
    return out


def get_oids(host, oids, *, port=161, version="v2c", community="public",
             v3=None, timeout=2.0, retries=1):
    """Read an explicit bounded OID set without exposing credential material."""
    if version == "v3":
        if v3 is None:
            raise SNMPError("v3 requested but no credentials given")
        return get_v3(host, v3, list(oids), port=port, timeout=timeout, retries=retries)
    return get_v2c(host, community, list(oids), port=port, timeout=timeout, retries=retries)


def poll_system(host, *, port=161, version="v2c", community="public",
                v3=None, timeout=2.0, retries=1):
    """Return a facts dict for the system group. Raises SNMPError on failure."""
    oids = [SYS["sysDescr"], SYS["sysObjectID"], SYS["sysUpTime"],
            SYS["sysContact"], SYS["sysName"], SYS["sysLocation"]]
    if version == "v3":
        if v3 is None:
            raise SNMPError("v3 requested but no credentials given")
        vbs = get_v3(host, v3, oids, port=port, timeout=timeout, retries=retries)
    else:
        vbs = get_v2c(host, community, oids, port=port, timeout=timeout, retries=retries)
    by_oid = {o: v for o, v in vbs}

    def s(oid):
        v = by_oid.get(oid)
        if isinstance(v, bytes):
            return v.decode("utf-8", "replace").strip()
        return "" if v is None else str(v)

    return {
        "reachable": True,
        "sysdescr": s(SYS["sysDescr"]),
        "sysobjectid": by_oid.get(SYS["sysObjectID"]) or "",
        "uptime": _fmt_uptime(by_oid.get(SYS["sysUpTime"])),
        "uptime_ticks": by_oid.get(SYS["sysUpTime"]),
        "contact": s(SYS["sysContact"]),
        "sysname": s(SYS["sysName"]),
        "location": s(SYS["sysLocation"]),
    }
