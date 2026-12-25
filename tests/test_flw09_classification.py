"""FLW-09: DSCP, AS, interfaces, direction and exporter application IDs, with their source stated."""
import struct

from netconfig import web_traffic
from netconfig.netflow import NetflowParser, analyze_traffic, dscp_name, flow_matches_query
from netconfig.netflow_history import FlowHistory

NOW = 1_800_000_000.0
EXP = "192.0.2.40"


def v5(tos=0xB8, src_as=64512, dst_as=15169, in_if=3, out_if=7):
    header = struct.pack(">HHIIIIBBH", 5, 1, 100_000, int(NOW), 0, 1, 0, 0, 0)
    rec = bytearray(48)
    rec[0:8] = struct.pack(">II", 0x0A000002, 0xCB007102)
    rec[12:16] = struct.pack(">HH", in_if, out_if)
    rec[16:32] = struct.pack(">IIII", 2, 300, 99_000, 99_900)
    rec[32:36] = struct.pack(">HH", 50000, 443)
    rec[38], rec[39] = 6, tos
    rec[40:44] = struct.pack(">HH", src_as, dst_as)
    return header + bytes(rec)


def v9(seq, *flowsets):
    body = b"".join(struct.pack("!HH", fsid, 4 + len(d)) + d for fsid, d in flowsets)
    return struct.pack("!HHIIII", 9, 255, 100_000, int(NOW), seq, 7) + body


FIELDS = ((8, 4), (12, 4), (4, 1), (1, 4), (2, 4), (5, 1), (16, 4), (17, 4), (61, 1), (95, 4))
TEMPLATE = struct.pack("!HH", 256, len(FIELDS)) + b"".join(struct.pack("!HH", t, n) for t, n in FIELDS)
# Options template 300: scope system (1,4); APPLICATION_ID (95,4) + APPLICATION_NAME (96,24).
OPTIONS = struct.pack("!HHH", 300, 4, 8) + struct.pack("!HH", 1, 4) + struct.pack("!HHHH", 95, 4, 96, 24)
APP_ID = bytes([13, 0, 0, 83])   # engine 13 (NBAR2), selector 83


def record(tos=0x88, app=APP_ID, direction=1):
    return struct.pack("!IIBIIBIIB", 0x0A000003, 0xCB007103, 17, 1200, 4, tos, 0, 3356, direction) + app


def test_v5_carries_tos_as_and_interfaces():
    f, = NetflowParser().parse(v5(), EXP, now=NOW)
    assert (f["dscp"], f["src_as"], f["dst_as"], f["in_if"], f["out_if"]) == (46, 64512, 15169, 3, 7)
    assert dscp_name(f["dscp"]) == "EF" and "app" not in f
    g, = NetflowParser().parse(v5(src_as=0, dst_as=0, in_if=0, out_if=0), EXP, now=NOW)
    assert not {"src_as", "dst_as", "in_if", "out_if"} & set(g)       # 0 = unknown, not AS0


def test_v9_application_named_from_exporter_table():
    p = NetflowParser()
    p.parse(v9(1, (0, TEMPLATE), (1, OPTIONS)), EXP, now=NOW)
    f, = p.parse(v9(2, (256, record())), EXP, now=NOW)
    assert f["app"] == "app 13:83" and f["app_source"] == "exporter"     # name table not yet seen
    name = b"ms-office-365".ljust(24, b"\0")
    p.parse(v9(3, (300, struct.pack("!I", 0) + APP_ID + name)), EXP, now=NOW)
    f, = p.parse(v9(4, (256, record())), EXP, now=NOW)
    assert (f["app"], f["dscp"], f["dst_as"], f["direction"]) == ("ms-office-365", 34, 3356, "egress")
    assert "src_as" not in f
    # Names learned from one exporter never label another's IDs.
    other = NetflowParser()
    other.parse(v9(1, (0, TEMPLATE)), "192.0.2.41", now=NOW)
    assert other.parse(v9(2, (256, record())), "192.0.2.41", now=NOW)[0]["app"] == "app 13:83"
    # An all-zero application ID is "not classified".
    assert "app" not in p.parse(v9(5, (256, record(app=bytes(4)))), EXP, now=NOW)[0]


def flows():
    base = {"ts": NOW - 30, "start": NOW - 30, "exporter": EXP, "proto": "TCP", "sport": 50000, "dport": 443}
    return [dict(base, src="10.0.0.2", dst="203.0.113.5", bytes=9000, packets=9, dscp=46, src_as=64512,
                 dst_as=15169, app="ms-teams", app_source="exporter"),
            dict(base, src="10.0.0.3", dst="203.0.113.6", bytes=1000, packets=1, dscp=0, app="ms-teams",
                 app_source="exporter"),
            dict(base, src="10.0.0.4", dst="203.0.113.7", bytes=500, packets=1)]


def test_analysis_ranks_only_reported_values():
    c = analyze_traffic(flows(), now=NOW, window_seconds=3600)["classification"]
    assert c["reported"] == {"dscp": 2, "as": 1, "app": 2, "records": 3}
    assert [(r["name"], r["bytes"]) for r in c["dscp"]] == [("EF", 9000), ("BE (CS0)", 1000)]
    assert c["applications"][0]["app"] == "ms-teams" and c["applications"][0]["source_count"] == 2
    assert c["as_pairs"] == [dict(src_as=64512, dst_as=15169, bytes=9000, packets=9, records=1,
                                  avg_bps=c["as_pairs"][0]["avg_bps"])]
    assert flow_matches_query(flows()[0], "teams") and not flow_matches_query(flows()[2], "teams")


def test_view_states_sources_and_coverage():
    a = analyze_traffic(flows(), now=NOW, window_seconds=3600)
    html = web_traffic.classification_tables(a, "/traffic", {"view": "classification", "window": 3600, "q": "", "exporter": ""})
    assert "classified by the exporter" in html and "only guesses from port numbers" in html
    assert "2 of 3 records carried an application ID" in html and "ms-teams" in html and "AS64512" in html
    empty = web_traffic.classification_tables(analyze_traffic([], now=NOW), "/traffic", {"view": "classification"})
    assert "nothing is inferred" in empty
    assert ("classification", "QoS / AS / Apps") in web_traffic.VIEWS
    assert web_traffic._flow_class(flows()[0]) == "ms-teams · EF · AS64512→AS15169"


def test_history_queue_validates_classification():
    w = FlowHistory(lambda: None)
    w._configured = True
    good = flows()[0]
    w.submit([good, dict(good, dscp=99), dict(good, src_as=-1), dict(flows()[2], app="x", app_source="port")])
    st = w.status()
    assert st["rejected"] == 2 and st["pending"] == 2
    saved = list(w._pending)
    assert (saved[0]["dscp"], saved[0]["app"]) == (46, "ms-teams") and "app" not in saved[1]
