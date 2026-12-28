"""FLW-07: separate exports never received, discarded by the OS, and not decoded."""
import socket
import struct
import time

from netconfig import netflow, web_traffic
from netconfig.netflow import Collector, NetflowParser
from netconfig.netflow_history import FlowHistory

NOW = 1_800_000_000.0
EXP = "192.0.2.30"


def v5(seq, count=1, uptime=100_000, engine=b"\x01\x02"):
    header = struct.pack(">HHIIIIBBH", 5, count, uptime, int(NOW), 0, seq, engine[0], engine[1], 0)
    rec = bytearray(48)
    rec[0:8] = struct.pack(">II", 0xC0000201, 0xC6336402)
    rec[16:32] = struct.pack(">IIII", 1, 100, uptime - 50, uptime - 10)
    rec[38] = 6
    return header + bytes(rec) * count


TEMPLATE = struct.pack("!HH", 256, 3) + b"".join(struct.pack("!HH", t, n) for t, n in ((8, 4), (12, 4), (1, 4)))


def data_record(n=1):
    return struct.pack("!III", 0xC0000201, 0xC6336402, 500) * n


def v9(seq, *flowsets, uptime=100_000, source_id=7):
    body = b"".join(struct.pack("!HH", fsid, 4 + len(d)) + d for fsid, d in flowsets)
    return struct.pack("!HHIIII", 9, 255, uptime, int(NOW), seq, source_id) + body


def health(parser, exporter=EXP):
    return parser.health_snapshot()[exporter]


def test_v5_flow_sequence_gaps_are_missing_flows():
    p = NetflowParser()
    p.parse(v5(100, count=2), EXP, now=NOW)       # next expected 102
    p.parse(v5(102, count=3), EXP, now=NOW)       # next 105
    p.parse(v5(115, count=1), EXP, now=NOW)       # 10 flows never arrived
    h = health(p)
    assert h["missing_flows"] == 10 and h["packets"] == 3 and h["flows"] == 6
    # Separate engines keep separate sequences.
    p.parse(v5(5000, engine=b"\x09\x09"), EXP, now=NOW)
    assert health(p)["missing_flows"] == 10


def test_late_packet_corrects_the_gap_it_caused():
    p = NetflowParser()
    p.parse(v9(1, (0, TEMPLATE)), EXP, now=NOW)
    p.parse(v9(3, (256, data_record())), EXP, now=NOW)   # 2 looks missing
    assert health(p)["missing_packets"] == 1
    p.parse(v9(2, (256, data_record())), EXP, now=NOW)   # arrives late
    h = health(p)
    assert h["missing_packets"] == 0 and h["late_packets"] == 1 and h["flows"] == 2


def test_v9_restart_clears_templates_and_claims_no_loss():
    p = NetflowParser()
    p.parse(v9(500, (0, TEMPLATE), uptime=900_000), EXP, now=NOW)
    assert len(p.parse(v9(501, (256, data_record()), uptime=901_000), EXP, now=NOW)) == 1
    # Rebooted: uptime went back, sequence restarted at 0, old template IDs void.
    assert p.parse(v9(0, (256, data_record()), uptime=5_000), EXP, now=NOW) == []
    h = health(p)
    assert h["exporter_restarts"] == 1 and h["missing_packets"] == 0
    assert h["no_template_flowsets"] == 1 and h["no_template_bytes"] == len(data_record())
    flows = p.parse(v9(1, (0, TEMPLATE), (256, data_record(2)), uptime=6_000), EXP, now=NOW)
    assert len(flows) == 2


def test_uptime_wrap_is_not_a_restart():
    p = NetflowParser()
    p.parse(v9(10, (0, TEMPLATE), uptime=(1 << 32) - 1000), EXP, now=NOW)
    p.parse(v9(11, (256, data_record()), uptime=2000), EXP, now=NOW)
    h = health(p)
    assert h["exporter_restarts"] == 0 and h["missing_packets"] == 0 and h["flows"] == 1


def test_huge_jump_is_a_reset_not_loss():
    p = NetflowParser()
    p.parse(v9(10, (0, TEMPLATE)), EXP, now=NOW)
    p.parse(v9(10 + (1 << 24), (256, data_record())), EXP, now=NOW)
    h = health(p)
    assert h["sequence_resets"] == 1 and h["missing_packets"] == 0


def test_unrefreshed_template_expires():
    p = NetflowParser()
    p.parse(v9(1, (0, TEMPLATE)), EXP, now=NOW)
    assert len(p.parse(v9(2, (256, data_record())), EXP, now=NOW + 60)) == 1
    late = NOW + netflow.TEMPLATE_MAX_AGE + 1
    assert p.parse(v9(3, (256, data_record())), EXP, now=late) == []
    h = health(p)
    assert h["templates_expired"] == 1 and h["no_template_flowsets"] == 1
    # A refreshed template restarts the clock.
    p.parse(v9(4, (0, TEMPLATE)), EXP, now=late)
    assert len(p.parse(v9(5, (256, data_record())), EXP, now=late + 3600)) == 1


def test_all_data_flowsets_in_one_packet_are_decoded():
    # Previously a cumulative counter stopped after the second data set.
    p = NetflowParser()
    p.parse(v9(1, (0, TEMPLATE)), EXP, now=NOW)
    pkt = struct.pack("!HHIIII", 9, 3, 100_000, int(NOW), 2, 7) + b"".join(
        struct.pack("!HH", 256, 4 + 12) + data_record() for _ in range(3))
    assert len(p.parse(pkt, EXP, now=NOW)) == 3


def test_malformed_and_unsupported_are_counted():
    p = NetflowParser()
    p.parse(b"\x00", EXP, now=NOW)
    p.parse(struct.pack(">H", 5) + b"\x00" * 10, EXP, now=NOW)
    p.parse(v9(1, (0, TEMPLATE))[:-3] + b"\x00", EXP, now=NOW)  # short template set
    p.parse(struct.pack(">H", 7) + b"\x00" * 30, EXP, now=NOW)
    h = health(p)
    assert h["malformed"] >= 2 and h["unsupported_version"] == 1 and h["packets"] == 4


def test_collector_counts_parse_exceptions(monkeypatch):
    c = Collector(port=0)
    monkeypatch.setattr(c._parser, "parse", lambda *a, **k: (_ for _ in ()).throw(ValueError("x")))
    assert c.accept_datagram(b"\x00\x05", (EXP, 2055)) is False
    assert c.receiver_health()["exporters"][EXP]["malformed"] == 1


def test_os_socket_drops_are_reported():
    c = Collector(bind="127.0.0.1", port=0)
    c.start()
    try:
        c._sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 2048)
        port = c._sock.getsockname()[1]
        if c.socket_drops is None:
            return  # OS without SO_RXQ_OVFL: reported as Unknown
        c._running = False
        c._thread.join(timeout=2)
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        for _ in range(300):
            s.sendto(v5(1) + b"\x00" * 900, ("127.0.0.1", port))
        c._sock.settimeout(0.3)
        while True:
            try:
                data, anc, _f, _a = c._sock.recvmsg(65535, socket.CMSG_SPACE(4))
            except socket.timeout:
                break
            c._note_drops(anc)
        for _ in range(2):
            s.sendto(v5(1), ("127.0.0.1", port))
            data, anc, _f, _a = c._sock.recvmsg(65535, socket.CMSG_SPACE(4))
            c._note_drops(anc)
        assert c.socket_drops > 0
        assert c.status()["receiver"]["socket_drops"] == c.socket_drops
    finally:
        c._running = False
        c.stop()


def test_live_receive_loop_feeds_accounting():
    c = Collector(bind="127.0.0.1", port=0)
    c.start()
    try:
        port = c._sock.getsockname()[1]
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.sendto(v5(10), ("127.0.0.1", port))
        s.sendto(v5(20), ("127.0.0.1", port))
        deadline = time.time() + 3
        while time.time() < deadline and c.total_packets < 2:
            time.sleep(0.02)
        h = c.receiver_health()["exporters"]["127.0.0.1"]
        assert h["missing_flows"] == 9 and h["packets"] == 2
    finally:
        c.stop()


def test_history_splits_invalid_and_queue_full():
    w = FlowHistory(lambda: None, capacity=1)
    w._configured = True
    good = {"ts": NOW, "exporter": EXP, "src": "192.0.2.1", "dst": "198.51.100.2", "sport": 1, "dport": 2,
            "proto": "TCP", "packets": 1, "bytes": 10}
    w.submit([good, dict(good), dict(good, sport=-1)])
    st = w.status()
    assert st["dropped"] == 2 and st["queue_full"] == 1 and st["rejected"] == 1


def test_traffic_page_shows_what_was_lost_and_where():
    p = NetflowParser()
    p.parse(v5(1), EXP, now=NOW)
    p.parse(v5(40), EXP, now=NOW)
    p.parse(v9(1, (256, data_record())), "192.0.2.31", now=NOW)
    receiver = {"socket_drops": 5, "totals": {}, "exporters": p.health_snapshot()}
    for k in netflow.HEALTH_KEYS:
        receiver["totals"][k] = sum(h.get(k, 0) for h in receiver["exporters"].values())
    html = web_traffic.receiver_health(receiver)
    assert "Traffic totals are incomplete" in html and "38" in html and "5 datagrams discarded" in html
    assert "Exporters with loss" in html and EXP in html and "192.0.2.31" in html
    one = web_traffic.receiver_health(receiver, "192.0.2.31")
    assert "no current template" in one and "Exporters with loss" not in one
    assert web_traffic.receiver_health(receiver, "203.0.113.9") == ""
    clean = web_traffic.receiver_health({"socket_drops": None, "totals": dict.fromkeys(netflow.HEALTH_KEYS, 0),
                                          "exporters": {}})
    assert "incomplete" not in clean and "Unknown on this system" in clean
    text = web_traffic._history_completeness({"pending": 0, "written": 1, "dropped": 3, "rejected": 1,
                                              "queue_full": 2, "expired": 0})
    assert "invalid records: 1 · save queue full: 2" in text and "Unknown here" not in text
