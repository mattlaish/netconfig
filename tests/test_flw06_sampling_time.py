"""FLW-06: sampled NetFlow is scaled to estimates; exporter time places flows."""
import struct

import pytest

from test_web_ux import console  # noqa: F401

from netconfig.netflow import NetflowParser, analyze_traffic
from netconfig.netflow_history import FlowHistory, _timing

NOW = 1_800_000_000.0


def v5(*, unix_secs=int(NOW), sys_uptime=100_000, sampling=0, first=40_000, last=90_000, pkts=3, octets=400):
    header = struct.pack('!HHIIIIBBH', 5, 1, sys_uptime, unix_secs, 0, 0, 0, 0, sampling)
    record = bytearray(48)
    struct.pack_into('!II', record, 0, 0xc0000201, 0xc6336402)
    struct.pack_into('!IIII', record, 16, pkts, octets, first, last)
    struct.pack_into('!HH', record, 32, 50000, 443)
    record[38] = 6
    return header + bytes(record)


def test_v5_header_sampling_scales_to_estimates():
    flow, = NetflowParser().parse(v5(sampling=(1 << 14) | 100), '192.0.2.10', now=NOW)
    assert (flow['bytes'], flow['packets'], flow['raw_bytes'], flow['raw_packets']) == (40000, 300, 400, 3)
    assert flow['sampling'] == 100 and flow['sampling_source'] == 'header'
    flow, = NetflowParser().parse(v5(sampling=0), '192.0.2.10', now=NOW)
    assert flow['bytes'] == 400 and flow['sampling'] == 1 and flow['sampling_source'] == 'none'


def test_v5_exporter_time_and_its_sanity_window():
    flow, = NetflowParser().parse(v5(), '192.0.2.10', now=NOW + 2)
    assert flow['time_source'] == 'exporter' and flow['ts'] == NOW - 10 and flow['start'] == NOW - 60
    # Exporter clock two hours behind or ten minutes ahead: receive time is used.
    for skew in (-7200, 600):
        flow, = NetflowParser().parse(v5(unix_secs=int(NOW) + skew), '192.0.2.10', now=NOW)
        assert flow['time_source'] == 'received' and flow['ts'] == flow['start'] == NOW


def test_v5_uptime_wraparound():
    flow, = NetflowParser().parse(v5(sys_uptime=5_000, first=0xFFFF_0000, last=0xFFFF_F000), '192.0.2.10', now=NOW)
    assert flow['time_source'] == 'exporter'
    assert flow['ts'] == pytest.approx(NOW - (5_000 + 0x1000) / 1000)
    assert flow['start'] == pytest.approx(NOW - (5_000 + 0x10000) / 1000)


def v9(*flowsets, sys_uptime=100_000, unix_secs=int(NOW), source_id=7):
    body = b''.join(struct.pack('!HH', fsid, 4 + len(data)) + data for fsid, data in flowsets)
    return struct.pack('!HHIIII', 9, len(flowsets), sys_uptime, unix_secs, 1, source_id) + body


TEMPLATE = struct.pack('!HH', 256, 7) + b''.join(struct.pack('!HH', t, n) for t, n in
                                                 ((8, 4), (12, 4), (4, 1), (1, 4), (2, 4), (21, 4), (22, 4)))


def record(octets=1000, pkts=10, last=95_000, first=35_000):
    return struct.pack('!IIBIIII', 0xc0000201, 0xc6336402, 6, octets, pkts, last, first)


def test_v9_options_sampling_and_switched_times():
    parser = NetflowParser()
    options = struct.pack('!HHH', 300, 4, 4) + struct.pack('!HH', 1, 4) + struct.pack('!HH', 34, 4)
    parser.parse(v9((0, TEMPLATE), (1, options)), '192.0.2.20', now=NOW)
    flows = parser.parse(v9((300, struct.pack('!II', 7, 64)), (256, record())), '192.0.2.20', now=NOW)
    flow, = flows
    assert (flow['bytes'], flow['raw_bytes'], flow['sampling'], flow['sampling_source']) == (64000, 1000, 64, 'options')
    assert flow['ts'] == NOW - 5 and flow['start'] == NOW - 65 and flow['time_source'] == 'exporter'
    # Sampling learned for one exporter never applies to another.
    other = NetflowParser()
    other.parse(v9((0, TEMPLATE)), '192.0.2.21', now=NOW)
    assert other.parse(v9((256, record())), '192.0.2.21', now=NOW)[0]['sampling'] == 1


def test_v9_sampler_id_map_and_per_record_interval():
    parser = NetflowParser()
    template = struct.pack('!HH', 257, 4) + b''.join(struct.pack('!HH', t, n) for t, n in ((8, 4), (12, 4), (1, 4), (48, 1)))
    options = struct.pack('!HHH', 301, 4, 8) + struct.pack('!HH', 1, 4) + struct.pack('!HHHH', 48, 1, 50, 4)
    parser.parse(v9((0, template), (1, options)), '192.0.2.30', now=NOW)
    parser.parse(v9((301, struct.pack('!IBI', 7, 3, 1000) + b'\0\0\0')), '192.0.2.30', now=NOW)
    flow, = parser.parse(v9((257, struct.pack('!IIIB', 1, 2, 500, 3))), '192.0.2.30', now=NOW)
    assert flow['bytes'] == 500_000 and flow['sampling_source'] == 'options'
    template = struct.pack('!HH', 258, 3) + b''.join(struct.pack('!HH', t, n) for t, n in ((8, 4), (1, 4), (34, 2)))
    parser.parse(v9((0, template)), '192.0.2.30', now=NOW)
    flow, = parser.parse(v9((258, struct.pack('!IIH', 1, 500, 10))), '192.0.2.30', now=NOW)
    assert flow['bytes'] == 5000 and flow['sampling_source'] == 'record'


def flow(**kw):
    base = dict(src='10.0.0.5', dst='203.0.113.9', sport=50000, dport=443, proto='TCP', packets=100, bytes=60000)
    return dict(base, **kw)


def test_long_flow_is_spread_over_the_intervals_it_ran():
    result = analyze_traffic([flow(start=NOW - 600, ts=NOW)], window_seconds=3600, now=NOW, bucket_seconds=300)
    assert [r['bytes'] for r in result['trend']] == [30000, 30000]
    assert result['totals']['bytes'] == 60000
    assert result['totals']['peak_bps'] == pytest.approx(30000 * 8 / 300)
    # Old behaviour (receive time only) would have put everything in one interval.
    point = analyze_traffic([flow(ts=NOW)], window_seconds=3600, now=NOW, bucket_seconds=300)
    assert [r['bytes'] for r in point['trend']] == [60000]


def test_only_the_part_inside_the_window_counts():
    result = analyze_traffic([flow(start=NOW - 7200, ts=NOW)], window_seconds=3600, now=NOW, bucket_seconds=300)
    assert result['totals']['bytes'] == 30000 and result['totals']['packets'] == 50
    assert analyze_traffic([flow(start=NOW - 9000, ts=NOW - 4000)], window_seconds=3600, now=NOW)['totals']['records'] == 0


def test_totals_report_sampling():
    result = analyze_traffic([flow(ts=NOW, sampling=100), flow(ts=NOW)], now=NOW)
    assert result['totals']['sampling'] == [1, 100]


def test_history_timing_validation():
    assert _timing({'start': NOW - 60, 'sampling': 100}, NOW) == (NOW - 60, 100)
    assert _timing({'start': NOW + 5}, NOW) == (NOW, 1)
    assert _timing({}, NOW) == (NOW, 1)
    with pytest.raises(ValueError):
        _timing({'sampling': 0}, NOW)
    queue = FlowHistory(lambda: None)
    queue.submit([dict(flow(ts=NOW, exporter='192.0.2.1'), sampling=0)])
    assert queue.status()['dropped'] == 1


def test_queued_rows_have_the_same_shape_as_saved_rows():
    class Backend:
        def read(self, since, until, exporter=None, limit=None):
            return [], False
    queue = FlowHistory(lambda: Backend())
    queue.submit([dict(flow(ts=NOW, start=NOW - 60, sampling=10, exporter='192.0.2.1'))])
    row, = queue.read_window(NOW - 100, NOW + 1)['flows']
    assert row['start'] == NOW - 60 and row['sampling'] == 10 and 'start_ts' not in row


# ---- administrator-entered sampling for exporters that do not report it ----

from netconfig.netflow import format_sampling_overrides, parse_sampling_overrides  # noqa: E402


def test_override_text_is_validated_and_canonical():
    table = parse_sampling_overrides('192.0.2.1 100\n# core\n2001:DB8::0:1 = 1:512\n\n198.51.100.7 64  # edge')
    assert table == {'192.0.2.1': 100, '2001:db8::1': 512, '198.51.100.7': 64}
    assert parse_sampling_overrides(format_sampling_overrides(table)) == table
    for bad, message in (('192.0.2.1', 'ADDRESS N'), ('router1 100', 'not an IP'), ('192.0.2.1 1', '2 to'),
                         ('192.0.2.1 100\n192.0.2.1 50', 'twice'), ('192.0.2.1 99999999', '2 to')):
        with pytest.raises(ValueError, match=message):
            parse_sampling_overrides(bad)


def test_override_applies_only_when_the_exporter_reports_nothing():
    table = {'192.0.2.10': 50}
    parser = NetflowParser(overrides=lambda: table)
    flow, = parser.parse(v5(), '192.0.2.10', now=NOW)
    assert (flow['bytes'], flow['sampling'], flow['sampling_source']) == (20000, 50, 'operator')
    flow, = parser.parse(v5(sampling=100), '192.0.2.10', now=NOW)   # reported rate wins
    assert (flow['sampling'], flow['sampling_source']) == (100, 'header')
    flow, = parser.parse(v5(), '192.0.2.99', now=NOW)               # other exporters untouched
    assert flow['sampling'] == 1
    table['192.0.2.10'] = 'bad'                                      # malformed saved value ignored
    assert parser.parse(v5(), '192.0.2.10', now=NOW)[0]['sampling'] == 1
    v9parser = NetflowParser(overrides=lambda: {'192.0.2.20': 8})
    v9parser.parse(v9((0, TEMPLATE)), '192.0.2.20', now=NOW)
    flow, = v9parser.parse(v9((256, record())), '192.0.2.20', now=NOW)
    assert (flow['bytes'], flow['sampling_source']) == (8000, 'operator')


def test_settings_page_saves_and_rejects_override_text(console):
    token = console.session('admin')
    form = {'csrf': 'ux-csrf', 'section': 'netflow', 'netflow_port': '2055', 'netflow_max_flows': '10000',
            'netflow_sampling_overrides': '192.0.2.1 100'}
    status, _h, body = console.request('POST', '/settings-save', form, token=token)
    assert status in (200, 303) and console.m.settings['netflow_sampling_overrides'] == {'192.0.2.1': 100}
    assert '192.0.2.1 100' in console.request('GET', '/settings?section=netflow', token=token)[2]
    status, _h, body = console.request('POST', '/settings-save', dict(form, netflow_sampling_overrides='router1 5'), token=token)
    assert status == 400 and 'not an IP' in body and 'router1 5' in body
    assert console.m.settings['netflow_sampling_overrides'] == {'192.0.2.1': 100}
    console.request('POST', '/settings-save', dict(form, netflow_sampling_overrides='192.0.2.1 7'), token=console.session('operator'))
    assert console.m.settings['netflow_sampling_overrides'] == {'192.0.2.1': 100}  # admin only
