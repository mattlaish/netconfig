"""Fixed synthetic RFC 7011 messages; no sockets or production ingestion."""
import ipaddress
import struct
import pytest
from netconfig.ipfix_offline import OfflineIPFIXDecoder, IPFIXDecodeError
from netconfig.netflow import NetflowParser


def set_(kind, payload):
    return struct.pack('!HH', kind, len(payload) + 4) + payload


def template(fields, tid=256):
    return set_(2, struct.pack('!HH', tid, len(fields)) + b''.join(struct.pack('!HH', *f) for f in fields))


def message(*sets, domain=4, sequence=9, time=123456, version=10):
    body = b''.join(sets)
    return struct.pack('!HHIII', version, len(body) + 16, time, sequence, domain) + body


def test_ipv4_precise_counter_and_explicit_zero():
    p = OfflineIPFIXDecoder()
    fields = [(8, 4), (12, 4), (1, 8), (2, 3), (4, 1), (7, 2), (11, 2)]
    raw = bytes([192, 0, 2, 1, 198, 51, 100, 2]) + (2**64-1).to_bytes(8, 'big') + b'\0\0\0\x06' + struct.pack('!HH', 0, 443)
    result = p.decode(message(template(fields), set_(256, raw + raw + b'\0\0')))
    assert (result.export_time, result.sequence_number, result.observation_domain_id) == (123456, 9, 4)
    assert len(result.records) == 2 and result.records[0] == result.records[1]
    assert dict(result.records[0].fields) == dict(sourceIPv4Address='192.0.2.1', destinationIPv4Address='198.51.100.2', octetDeltaCount=2**64-1, packetDeltaCount=0, protocolIdentifier=6, sourceTransportPort=0, destinationTransportPort=443)


def test_ipv6_and_absent_not_zero():
    p = OfflineIPFIXDecoder()
    p.decode(message(template([(27, 16), (28, 16), (1, 5)])))
    raw = ipaddress.IPv6Address('2001:db8::1').packed + ipaddress.IPv6Address('2001:db8::2').packed + b'\x01\x02\x03\x04\x05'
    result = p.decode(message(set_(256, raw)))
    assert dict(result.records[0].fields) == {'sourceIPv6Address':'2001:db8::1','destinationIPv6Address':'2001:db8::2','octetDeltaCount':0x0102030405}


def test_domain_session_and_identical_refresh():
    p = OfflineIPFIXDecoder()
    t = template([(1, 4)])
    assert p.decode(message(t)).records == ()
    p.decode(message(t))
    isolated = OfflineIPFIXDecoder()
    isolated.decode(message(t))
    for decoder, domain in [(isolated, 5), (OfflineIPFIXDecoder(), 4)]:
        with pytest.raises(IPFIXDecodeError, match='missing'):
            decoder.decode(message(set_(256, b'\x00\x00\x00\x01'), domain=domain))
    p.decode(message(template([(2, 4)]), domain=5))
    assert dict(p.decode(message(set_(256, b'\0\0\0\1'), domain=5)).records[0].fields) == {'packetDeltaCount':1}
    assert dict(p.decode(message(set_(256, b'\0\0\0\1'))).records[0].fields) == {'octetDeltaCount':1}


@pytest.mark.parametrize('packet', [b'', b'x'*15, message(version=9), message()[:-1], message()+b'x', message(b'\0'), message(struct.pack('!HH', 2, 3)), message(struct.pack('!HH', 2, 9)+b'x'), message(set_(3,b'1234')), message(set_(4,b'1234')), message(template([(1, 65535)])), message(template([(1,0)])), message(template([(8,3)])), message(template([(4,2)])), message(template([(1,1),(1,1)])), message(template([(0x8001,4)])), message(template([(999,4)])), message(template([])), message(template([(1,4)],tid=255)), message(set_(2,b'\0\xff\0\x02\0\x01\0\x04'))])
def test_reject_malformed_or_unsupported(packet):
    with pytest.raises(IPFIXDecodeError):
        OfflineIPFIXDecoder().decode(packet)


def test_atomic_rejection_does_not_publish_template_or_partial_result():
    p = OfflineIPFIXDecoder()
    with pytest.raises(IPFIXDecodeError):
        p.decode(message(template([(1,4)]),set_(256,b'\0\0\0\x02\x01')))
    with pytest.raises(IPFIXDecodeError, match='invalidated'):
        p.decode(message(set_(256,b'\0\0\0\x02')))
    p = OfflineIPFIXDecoder()
    p.decode(message(template([(2,4)])))
    with pytest.raises(IPFIXDecodeError, match='redefinition'):
        p.decode(message(template([(1,4)])))
    with pytest.raises(IPFIXDecodeError, match='invalidated'):
        p.decode(message(set_(256,b'\0\0\0\x02')))
    assert p._templates == {(4,256): ((2,4),)}


def test_limits_and_rollback():
    p = OfflineIPFIXDecoder()
    with pytest.raises(IPFIXDecodeError, match='template limit'):
        p.decode(message(*(template([(1,1)],tid=256+i) for i in range(129))))
    assert p._templates == {}
    with pytest.raises(IPFIXDecodeError, match='invalidated'):
        p.decode(message(set_(256,b'\x01')))
    p = OfflineIPFIXDecoder()
    p.decode(message(template([(1,1)])))
    assert len(p.decode(message(set_(256,b'\x01'*4096))).records) == 4096
    with pytest.raises(IPFIXDecodeError, match='record limit'):
        p.decode(message(set_(256,b'\x01'*4097)))


def test_no_live_collector_authority():
    data = message(template([(1,4)]),set_(256,b'\0\0\0\x02'))
    assert len(OfflineIPFIXDecoder().decode(data).records) == 1
    p = NetflowParser()
    assert p.parse(data,'192.0.2.1') == [] and p.templates == {}


def test_invalidated_after_unknown_template_even_if_template_arrives_later():
    p = OfflineIPFIXDecoder()
    with pytest.raises(IPFIXDecodeError, match="missing"):
        p.decode(message(set_(256, b"\x01")))
    with pytest.raises(IPFIXDecodeError, match="invalidated"):
        p.decode(message(template([(1,1)])))

def test_template_padding_and_multiple_template_sets():
    p = OfflineIPFIXDecoder()
    a = struct.pack("!HHHH", 256, 1, 1, 4)
    b = struct.pack("!HHHH", 257, 1, 2, 2)
    result = p.decode(message(set_(2, a+b+b"\0\0"), set_(256, b"\0\0\0\x05"), set_(257, b"\0\x02")))
    assert [dict(r.fields) for r in result.records] == [{"octetDeltaCount":5}, {"packetDeltaCount":2}]


def test_explicit_empty_message_and_mixed_family_preserved():
    p = OfflineIPFIXDecoder()
    assert p.decode(message()).records == ()
    raw = b'\0'*4 + ipaddress.IPv6Address('2001:db8::1').packed
    r = p.decode(message(template([(8,4),(27,16)]),set_(256,raw)))
    assert dict(r.records[0].fields) == {'sourceIPv4Address':'0.0.0.0','sourceIPv6Address':'2001:db8::1'}


def test_existing_v5_parser_unchanged():
    header = struct.pack('!HH',5,1) + bytes(20)
    record = bytearray(48)
    struct.pack_into('!II',record,0,0xc0000201,0xc6336402)
    struct.pack_into('!II',record,16,3,400)
    struct.pack_into('!HH',record,32,12345,443)
    record[38] = 6
    # Decoded fields unchanged; FLW-06 adds time/sampling provenance. A zero
    # exporter clock and zero sampling field mean receive time, unsampled.
    # FLW-09 adds the v5 ToS byte as DSCP (always present in v5; 0 = best effort).
    flow = NetflowParser().parse(header+record,'192.0.2.10',now=100)
    assert flow == [dict(ts=100,exporter='192.0.2.10',src='192.0.2.1',dst='198.51.100.2',sport=12345,dport=443,proto='TCP',packets=3,bytes=400,
                         dscp=0,raw_bytes=400,raw_packets=3,sampling=1,sampling_source='none',start=100,time_source='received')]
