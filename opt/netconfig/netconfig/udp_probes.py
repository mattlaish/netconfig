"""ADP-06 protocol-level UDP probes.

UDP has no handshake: silence can mean open (the service ignored a
meaningless packet) or filtered, so silence is only ever ``open|filtered``.
For well-known services NetConfig sends a real, harmless protocol request
and accepts the port as answering only when the reply is a valid response
to *that* request (matching transaction ID / timestamp / Call-ID):

- DNS 53: query for the root NS (recursion off); any response code counts.
- NTP 123: client request; the server must echo our transmit timestamp.
- SNMP 161: SNMPv3 engine discovery (no community or credentials); agents
  answer with a Report. v1/v2c-only agents stay silent.
- TFTP 69: read request for a random non-existent file; ERROR or DATA from
  the device counts. Replies come from a new server port, so ICMP refusal
  cannot be seen for TFTP.
- NetBIOS 137: node status query.
- SSDP 1900: unicast M-SEARCH.
- SIP 5060: OPTIONS; the reply must echo our Call-ID.

No probe carries credentials or asks for amplification-prone data.
"""
import secrets
import struct


class Probe:
    def __init__(self, name, build, verify, reply_from_any_port=False):
        self.name, self.build, self.verify = name, build, verify
        self.reply_from_any_port = reply_from_any_port


# -- DNS ---------------------------------------------------------------------
def _dns(host):
    ident = secrets.randbits(16)
    packet = struct.pack("!HHHHHH", ident, 0x0000, 1, 0, 0, 0) + b"\x00" + struct.pack("!HH", 2, 1)
    return packet, ident


def _dns_ok(data, ident):
    if len(data) < 12:
        return None
    rid, flags = struct.unpack("!HH", data[:4])
    if rid != ident or not flags & 0x8000 or (flags >> 11) & 0xF != 0:
        return None
    return f"rcode {flags & 0xF}"


# -- NTP ---------------------------------------------------------------------
def _ntp(host):
    transmit = secrets.token_bytes(8)
    packet = bytes([0x23]) + bytes(39) + transmit      # LI 0, VN 4, mode 3 (client)
    return packet, transmit


def _ntp_ok(data, transmit):
    if len(data) < 48 or data[24:32] != transmit:
        return None
    mode, version, stratum = data[0] & 0x7, (data[0] >> 3) & 0x7, data[1]
    if mode != 4 or not 1 <= version <= 4:
        return None
    return "kiss-o'-death" if stratum == 0 else f"stratum {stratum}"


# -- SNMPv3 discovery --------------------------------------------------------
def _ber(tag, payload):
    n = len(payload)
    if n < 0x80:
        return bytes([tag, n]) + payload
    size = n.to_bytes((n.bit_length() + 7) // 8, "big")
    return bytes([tag, 0x80 | len(size)]) + size + payload


def _int(value):
    return _ber(0x02, value.to_bytes(max(1, (value.bit_length() + 8) // 8), "big", signed=True))


def _snmp(host):
    msg_id, req_id = secrets.randbelow(1 << 30) + 1, secrets.randbelow(1 << 30) + 1
    header = _ber(0x30, _int(msg_id) + _int(65507) + _ber(0x04, b"\x04") + _int(3))
    usm = _ber(0x30, _ber(0x04, b"") + _int(0) + _int(0) + _ber(0x04, b"") + _ber(0x04, b"") + _ber(0x04, b""))
    pdu = _ber(0xA0, _int(req_id) + _int(0) + _int(0) + _ber(0x30, b""))
    scoped = _ber(0x30, _ber(0x04, b"") + _ber(0x04, b"") + pdu)
    return _ber(0x30, _int(3) + header + _ber(0x04, usm) + scoped), msg_id


def _tlv(data, pos):
    tag = data[pos]
    n = data[pos + 1]
    pos += 2
    if n & 0x80:
        k = n & 0x7F
        if not 1 <= k <= 4:
            raise ValueError
        n = int.from_bytes(data[pos:pos + k], "big")
        pos += k
    if pos + n > len(data):
        raise ValueError
    return tag, pos, pos + n


def _snmp_ok(data, msg_id):
    try:
        tag, start, end = _tlv(data, 0)
        if tag != 0x30:
            return None
        tag, a, b = _tlv(data, start)                 # msgVersion
        if tag != 0x02 or int.from_bytes(data[a:b], "big") != 3:
            return None
        tag, a, b = _tlv(data, b)                     # msgGlobalData
        if tag != 0x30:
            return None
        tag, c, d = _tlv(data, a)                     # msgID
        if tag != 0x02 or int.from_bytes(data[c:d], "big", signed=True) != msg_id:
            return None
    except (ValueError, IndexError):
        return None
    return "SNMPv3 engine discovery"


# -- TFTP ----------------------------------------------------------------------
def _tftp(host):
    name = b"netconfig-probe-" + secrets.token_hex(6).encode()
    return b"\x00\x01" + name + b"\x00octet\x00", None


def _tftp_ok(data, _state):
    if len(data) < 4:
        return None
    opcode = struct.unpack("!H", data[:2])[0]
    if opcode == 5:
        return "error reply"
    if opcode == 3:
        return "data reply"
    return None


# -- NetBIOS name service -------------------------------------------------------
def _nbns(host):
    ident = secrets.randbits(16)
    name = b"\x20" + b"CK" + b"A" * 30 + b"\x00"     # "*" encoded
    return struct.pack("!HHHHHH", ident, 0x0000, 1, 0, 0, 0) + name + struct.pack("!HH", 0x21, 1), ident


def _nbns_ok(data, ident):
    if len(data) < 12:
        return None
    rid, flags = struct.unpack("!HH", data[:4])
    return "node status" if rid == ident and flags & 0x8000 else None


# -- SSDP ------------------------------------------------------------------------
def _ssdp(host):
    target = f"[{host}]" if ":" in host else host
    return (f"M-SEARCH * HTTP/1.1\r\nHOST: {target}:1900\r\nMAN: \"ssdp:discover\"\r\nMX: 1\r\n"
            f"ST: ssdp:all\r\n\r\n").encode(), None


def _ssdp_ok(data, _state):
    return "M-SEARCH reply" if data.startswith(b"HTTP/1.1 200") else None


# -- SIP ---------------------------------------------------------------------------
def _sip(host):
    call_id = secrets.token_hex(12)
    branch = "z9hG4bK" + secrets.token_hex(8)
    target = f"[{host}]" if ":" in host else host
    msg = (f"OPTIONS sip:{target} SIP/2.0\r\nVia: SIP/2.0/UDP netconfig.invalid;branch={branch};rport\r\n"
           f"Max-Forwards: 70\r\nFrom: <sip:monitor@netconfig.invalid>;tag={secrets.token_hex(4)}\r\n"
           f"To: <sip:{target}>\r\nCall-ID: {call_id}\r\nCSeq: 1 OPTIONS\r\nContent-Length: 0\r\n\r\n")
    return msg.encode(), call_id


def _sip_ok(data, call_id):
    if not data.startswith(b"SIP/2.0 "):
        return None
    text = data[:4096].decode("utf-8", "replace").lower()
    if f"call-id: {call_id}" not in text and f"\ni: {call_id}" not in text:
        return None
    return "status " + data[8:11].decode("ascii", "replace")


PROBES = {
    53: Probe("DNS", _dns, _dns_ok),
    69: Probe("TFTP", _tftp, _tftp_ok, reply_from_any_port=True),
    123: Probe("NTP", _ntp, _ntp_ok),
    137: Probe("NetBIOS", _nbns, _nbns_ok),
    161: Probe("SNMP", _snmp, _snmp_ok),
    1900: Probe("SSDP", _ssdp, _ssdp_ok),
    5060: Probe("SIP", _sip, _sip_ok),
}
