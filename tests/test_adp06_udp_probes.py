"""ADP-06: protocol-level UDP checks; only a valid matching reply proves the port answers."""
import socket
import struct
import threading

import pytest

from netconfig import portmon, snmp, udp_probes

ORIGINAL = dict(udp_probes.PROBES)


class Responder:
    """UDP server on 127.0.0.1 answering with reply(request) -> list of (datagram, from_other_port)."""

    def __init__(self, reply, family=socket.AF_INET, host="127.0.0.1"):
        self.sock = socket.socket(family, socket.SOCK_DGRAM)
        self.sock.bind((host, 0))
        self.sock.settimeout(5)
        self.port = self.sock.getsockname()[1]
        self.seen = []
        self.other = socket.socket(family, socket.SOCK_DGRAM)
        self.other.bind((host, 0))

        def run():
            try:
                while True:
                    data, addr = self.sock.recvfrom(4096)
                    self.seen.append(data)
                    for out, from_other in reply(data):
                        (self.other if from_other else self.sock).sendto(out, addr)
            except OSError:
                pass
        threading.Thread(target=run, daemon=True).start()

    def close(self):
        self.sock.close()
        self.other.close()


def check(monkeypatch, port_key, responder, host="127.0.0.1"):
    """Run check_udp for a well-known port's probe against the responder's real port."""
    probe = ORIGINAL[port_key]
    monkeypatch.setattr(udp_probes, "PROBES", {responder.port: probe})
    return portmon.check_udp(host, responder.port, timeout=1.0)


def dns_reply(req, rcode=0, ident=None):
    rid = struct.unpack("!H", req[:2])[0] if ident is None else ident
    return struct.pack("!HHHHHH", rid, 0x8000 | rcode, 1, 0, 0, 0) + req[12:]


@pytest.fixture
def responders():
    made = []
    yield lambda reply, **kw: made.append(Responder(reply, **kw)) or made[-1]
    for r in made:
        r.close()


def test_dns_valid_reply_any_rcode(monkeypatch, responders):
    r = responders(lambda req: [(dns_reply(req, rcode=5), False)])
    out = check(monkeypatch, 53, r)
    assert out["state"] == "open" and out["detail"] == "DNS reply verified (rcode 5)." and out["ms"] is not None
    req = r.seen[0]
    assert struct.unpack("!HHHHHH", req[:12])[1:] == (0, 1, 0, 0, 0) and req[12:] == b"\x00\x00\x02\x00\x01"


def test_mismatched_reply_is_ignored_until_the_valid_one(monkeypatch, responders):
    r = responders(lambda req: [(dns_reply(req, ident=(struct.unpack("!H", req[:2])[0] + 1) & 0xFFFF), False),
                                (dns_reply(req), False)])
    assert check(monkeypatch, 53, r)["detail"] == "DNS reply verified (rcode 0)."


def test_wrong_protocol_reply_is_open_but_says_so(monkeypatch, responders):
    r = responders(lambda req: [(b"hello", False)])
    out = check(monkeypatch, 53, r)
    assert out["state"] == "open" and "not with a valid DNS response" in out["detail"]


def test_ntp_must_echo_transmit_timestamp(monkeypatch, responders):
    def ntp(req, echo=True, mode=4):
        pkt = bytearray(48)
        pkt[0] = (4 << 3) | mode
        pkt[1] = 2
        pkt[24:32] = req[40:48] if echo else b"\x01" * 8
        return bytes(pkt)
    r = responders(lambda req: [(ntp(req), False)])
    assert check(monkeypatch, 123, r)["detail"] == "NTP reply verified (stratum 2)."
    assert r.seen[0][0] == 0x23 and len(r.seen[0]) == 48
    bad = responders(lambda req: [(ntp(req, echo=False), False), (ntp(req, mode=3), False)])
    assert "not with a valid NTP response" in check(monkeypatch, 123, bad)["detail"]


def test_snmpv3_discovery_request_and_report(monkeypatch, responders):
    def report(req):
        _, msg, _ = snmp.decode(req)
        version, header, usm, scoped = msg
        assert version == (snmp.INTEGER, 3) and usm[0] == snmp.OCTET_STRING
        msg_id = header[1][0][1]
        assert header[1][2] == (snmp.OCTET_STRING, b"\x04")          # reportable, no auth
        _, inner, _ = snmp.decode(usm[1])
        assert [v for _, v in inner] == [b"", 0, 0, b"", b"", b""]  # no user, no credentials
        hdr = snmp.enc_seq(snmp.enc_int(msg_id), snmp.enc_int(65507), snmp.enc_octet(b"\x00"), snmp.enc_int(3))
        return [(snmp.enc_seq(snmp.enc_int(3), hdr, snmp.enc_octet(b""), snmp.enc_seq()), False)]
    r = responders(report)
    assert check(monkeypatch, 161, r)["detail"] == "SNMP reply verified (SNMPv3 engine discovery)."


def test_tftp_reply_from_new_port_counts_only_from_the_device(monkeypatch, responders):
    error = b"\x00\x05\x00\x01File not found\x00"
    r = responders(lambda req: [(error, True)])
    out = check(monkeypatch, 69, r)
    assert out["detail"] == "TFTP reply verified (error reply)."
    assert r.seen[0].startswith(b"\x00\x01netconfig-probe-") and r.seen[0].endswith(b"\x00octet\x00")


def test_nbns_ssdp_and_sip(monkeypatch, responders):
    nb = responders(lambda req: [(req[:2] + b"\x84\x00" + req[4:], False)])
    assert check(monkeypatch, 137, nb)["detail"] == "NetBIOS reply verified (node status)."
    ssdp = responders(lambda req: [(b"HTTP/1.1 200 OK\r\nST: upnp:rootdevice\r\n\r\n", False)])
    assert check(monkeypatch, 1900, ssdp)["detail"] == "SSDP reply verified (M-SEARCH reply)."

    def sip(req, echo=True):
        call = [line for line in req.decode().split("\r\n") if line.startswith("Call-ID:")][0]
        return (b"SIP/2.0 200 OK\r\n" + (call.encode() if echo else b"Call-ID: other") + b"\r\n\r\n", False)
    good = responders(lambda req: [sip(req)])
    assert check(monkeypatch, 5060, good)["detail"] == "SIP reply verified (status 200)."
    bad = responders(lambda req: [sip(req, echo=False)])
    assert "not with a valid SIP response" in check(monkeypatch, 5060, bad)["detail"]


def test_silence_is_open_filtered_and_icmp_is_closed(monkeypatch, responders):
    silent = responders(lambda req: [])
    out = check(monkeypatch, 53, silent)
    assert out["state"] == "open|filtered" and "No DNS reply" in out["detail"]
    assert len(silent.seen) == 2                      # one resend inside the timeout
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", 0))
    free = s.getsockname()[1]
    s.close()
    assert portmon.check_udp("127.0.0.1", free, timeout=1.0)["state"] == "closed"


def test_unknown_port_any_reply_from_device_and_ipv6(monkeypatch, responders):
    monkeypatch.setattr(udp_probes, "PROBES", {})
    r = responders(lambda req: [(b"x", False)])
    out = portmon.check_udp("127.0.0.1", r.port, timeout=1.0)
    assert out["state"] == "open" and out["detail"] == "UDP reply (protocol not verified)."
    if socket.has_ipv6:
        try:
            v6 = responders(lambda req: [(dns_reply(req), False)], family=socket.AF_INET6, host="::1")
        except OSError:
            return
        assert check(monkeypatch, 53, v6, host="::1")["state"] == "open"


def test_worker_keeps_probe_detail(monkeypatch):
    from netconfig import monitor_worker
    monkeypatch.setattr(portmon, "check_udp", lambda *a, **k: {"state": "open", "ms": 3,
                                                               "detail": "DNS reply verified (rcode 0)."})
    row, = monitor_worker.collect({"kind": "port", "proto": "udp", "port": 53, "target": "udp/53",
                                   "host": "127.0.0.1", "timeout": 1})
    assert row["status"] == "open" and row["detail"] == "DNS reply verified (rcode 0)."
    monkeypatch.setattr(portmon, "check_udp", lambda *a, **k: {"state": "open|filtered", "ms": None})
    row, = monitor_worker.collect({"kind": "port", "proto": "udp", "port": 9999, "target": "udp/9999",
                                   "host": "127.0.0.1", "timeout": 1})
    assert row["detail"] == "No UDP reply; the port may be open or filtered."
