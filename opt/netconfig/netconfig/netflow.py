"""Zero-dependency NetFlow collector (v5 fully, v9 template-based).

A small UDP listener that receives NetFlow export packets from network devices,
parses flow records, and keeps a bounded in-memory ring of recent flows per
exporter (keyed by the exporter's source IP, which maps to a device host).

The receiver uses only the Python standard library. Optional seven-day detailed PostgreSQL
history is written by a separate bounded background worker. D01 IPFIX (v10)
uses a separate explicitly authorized admission path on the same listener.
"""
import ipaddress
import queue
import socket
import struct
import threading
import time
from collections import deque, defaultdict

# Receiver accounting (FLW-07). Separates traffic that never arrived
# (sequence gaps), arrived but was discarded by the OS socket buffer, and
# arrived but could not be decoded (no current template, malformed).
SEQ_MAX_GAP = 1 << 20          # larger jumps are a counter reset, not loss
SEQ_REORDER_WINDOW = 1000      # this far behind = a late packet, not a reset
TEMPLATE_MAX_AGE = 2 * 3600    # v9 templates not refreshed for 2 h are dropped
MAX_TRACKED_EXPORTERS = 4096
_UPTIME_WRAP = 1 << 32         # sysUpTime is milliseconds modulo 2^32
HEALTH_KEYS = ("packets", "flows", "missing_flows", "missing_packets", "late_packets",
               "sequence_resets", "exporter_restarts", "no_template_flowsets",
               "no_template_bytes", "templates_expired", "malformed", "unsupported_version")
SO_RXQ_OVFL = getattr(socket, "SO_RXQ_OVFL", 40)

_PROTO = {1: "ICMP", 2: "IGMP", 6: "TCP", 17: "UDP", 47: "GRE", 50: "ESP",
          51: "AH", 58: "ICMPv6", 89: "OSPF", 132: "SCTP"}


def proto_name(n):
    return _PROTO.get(n, str(n))


def _ip(v):
    return f"{(v >> 24) & 0xFF}.{(v >> 16) & 0xFF}.{(v >> 8) & 0xFF}.{v & 0xFF}"


# v9 field type -> (our key, length-agnostic reader)
_V9_FIELDS = {
    1: "bytes",       # IN_BYTES
    2: "packets",     # IN_PKTS
    4: "proto",       # PROTOCOL
    7: "sport",       # L4_SRC_PORT
    8: "src",         # IPV4_SRC_ADDR
    11: "dport",      # L4_DST_PORT
    12: "dst",        # IPV4_DST_ADDR
    27: "src",        # IPV6_SRC_ADDR
    28: "dst",        # IPV6_DST_ADDR
    21: "last",       # LAST_SWITCHED (exporter sysUptime ms)
    22: "first",      # FIRST_SWITCHED (exporter sysUptime ms)
    34: "sampling",   # SAMPLING_INTERVAL (per record)
    48: "sampler",    # FLOW_SAMPLER_ID (per record)
    152: "start_ms",  # flowStartMilliseconds (absolute)
    153: "end_ms",    # flowEndMilliseconds (absolute)
    # FLW-09 classification, all as reported by the exporter.
    5: "tos",         # SRC_TOS (DSCP is the top six bits)
    10: "in_if",      # INPUT_SNMP
    14: "out_if",     # OUTPUT_SNMP
    16: "src_as",     # SRC_AS
    17: "dst_as",     # DST_AS
    61: "direction",  # DIRECTION: 0 ingress, 1 egress
    95: "app_id",     # APPLICATION_ID (classification engine + selector, e.g. NBAR)
}
MAX_APP_NAMES = 4096   # per exporter
# Common DSCP names (RFC 2474/2597/3246/5865); others are shown as numbers.
DSCP_NAMES = {0: "BE (CS0)", 8: "CS1", 10: "AF11", 12: "AF12", 14: "AF13", 16: "CS2", 18: "AF21",
              20: "AF22", 22: "AF23", 24: "CS3", 26: "AF31", 28: "AF32", 30: "AF33", 32: "CS4",
              34: "AF41", 36: "AF42", 38: "AF43", 40: "CS5", 44: "VOICE-ADMIT", 46: "EF",
              48: "CS6", 56: "CS7"}


def dscp_name(value):
    return DSCP_NAMES.get(value, f"DSCP {value}")


def _classify(rec):
    """Derived classification fields; absent when the exporter did not send them."""
    tos = rec.pop("tos", None)
    if tos is not None:
        rec["dscp"] = (int(tos) >> 2) & 0x3F
    for key in ("src_as", "dst_as", "in_if", "out_if"):
        if key in rec and not rec[key]:
            del rec[key]            # 0 = not known to the exporter
    if "direction" in rec:
        rec["direction"] = {0: "ingress", 1: "egress"}.get(rec["direction"])
        if rec["direction"] is None:
            del rec["direction"]
    return rec

# Exporter flow times are trusted only inside this window around receipt:
# no more than an hour old (active timeouts are shorter) or 5 minutes ahead.
MAX_FLOW_AGE = 3600
MAX_CLOCK_AHEAD = 300
MAX_FLOW_SPAN = 86400
MAX_SAMPLING = 1 << 24


def _sampling(value):
    return value if type(value) is int and 1 <= value <= MAX_SAMPLING else None


MAX_OVERRIDES = 256


def parse_sampling_overrides(text):
    """Administrator-entered rates for exporters that sample without reporting it.

    One ``ADDRESS N`` per line (``ADDRESS = N`` and ``ADDRESS 1:N`` also accepted,
    ``#`` starts a comment). Returns {canonical address: N}.
    """
    import re
    result = {}
    for number, line in enumerate(str(text or "").splitlines(), 1):
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        m = re.fullmatch(r"(\S+?)\s*(?:=|\s)\s*(?:1:)?(\d{1,9})", line)
        if not m:
            raise ValueError(f"Sampling line {number}: use “ADDRESS N”, for example 192.0.2.1 100.")
        try:
            address = str(ipaddress.ip_address(m.group(1)))
        except ValueError:
            raise ValueError(f"Sampling line {number}: {m.group(1)!r} is not an IP address.") from None
        rate = int(m.group(2))
        if not 2 <= rate <= MAX_SAMPLING:
            raise ValueError(f"Sampling line {number}: the rate must be 2 to {MAX_SAMPLING:,} (1 in N packets).")
        if address in result:
            raise ValueError(f"Sampling line {number}: {address} is listed twice.")
        result[address] = rate
        if len(result) > MAX_OVERRIDES:
            raise ValueError(f"At most {MAX_OVERRIDES} exporters can have a sampling rate.")
    return result


def format_sampling_overrides(table):
    return "\n".join(f"{address} {rate}" for address, rate in sorted((table or {}).items()))


MAX_ALIASES = 512


def parse_exporter_aliases(text):
    """FLW-03: exporters that send from an address other than the device's
    configured host (a loopback, a management VRF). One ``ADDRESS DEVICE`` per
    line (``ADDRESS = DEVICE`` also accepted, ``#`` starts a comment).
    Returns {canonical address: device name}."""
    import re
    result = {}
    for number, line in enumerate(str(text or "").splitlines(), 1):
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        m = re.fullmatch(r"(\S+?)\s*(?:=|\s)\s*(\S.{0,127})", line)
        if not m:
            raise ValueError(f"Exporter alias line {number}: use “ADDRESS DEVICE”, for example 10.255.0.1 core-rtr1.")
        try:
            address = str(ipaddress.ip_address(m.group(1)))
        except ValueError:
            raise ValueError(f"Exporter alias line {number}: {m.group(1)!r} is not an IP address.") from None
        name = m.group(2).strip()
        if not name.isprintable():
            raise ValueError(f"Exporter alias line {number}: the device name has control characters.")
        if address in result:
            raise ValueError(f"Exporter alias line {number}: {address} is listed twice.")
        result[address] = name
        if len(result) > MAX_ALIASES:
            raise ValueError(f"At most {MAX_ALIASES} exporter aliases.")
    return result


def format_exporter_aliases(table):
    return "\n".join(f"{address} {name}" for address, name in sorted((table or {}).items()))


def override_for(table, exporter):
    """The saved rate for one exporter; anything malformed is ignored."""
    if not isinstance(table, dict) or not table:
        return None
    try:
        key = str(ipaddress.ip_address(exporter))
    except ValueError:
        return None
    rate = table.get(key)
    return rate if _sampling(rate) and rate >= 2 else None


def _finish(rec, now, *, sampling, source, start=None, end=None):
    """Apply exporter time and sampling to one decoded record.

    ``bytes``/``packets`` become estimated totals (observed x sampling
    interval); the observed counters are kept in ``raw_bytes``/``raw_packets``.
    """
    rec["raw_bytes"], rec["raw_packets"] = rec["bytes"], rec["packets"]
    interval = _sampling(sampling) or 1
    rec["sampling"] = interval
    rec["sampling_source"] = source if _sampling(sampling) else "none"
    rec["bytes"], rec["packets"] = rec["bytes"] * interval, rec["packets"] * interval
    if (end is not None and now - MAX_FLOW_AGE <= end <= now + MAX_CLOCK_AHEAD):
        if start is None or not end - MAX_FLOW_SPAN <= start <= end:
            start = end
        rec["ts"], rec["start"], rec["time_source"] = end, start, "exporter"
    else:
        rec["ts"], rec["start"], rec["time_source"] = now, now, "received"
    return rec


def _uptime_time(unix_secs, sys_uptime, mark):
    """Absolute time of a sysUptime millisecond mark (32-bit wrap safe)."""
    if not unix_secs:          # exporter clock not set: never trust it
        return None
    behind = (sys_uptime - mark) & 0xFFFFFFFF
    if behind >= 1 << 31:      # mark after the export: not a valid past time
        return None
    return unix_secs - behind / 1000.0


def _int(b):
    return int.from_bytes(b, "big")


def _addr(raw):
    """Render a 4-byte IPv4 or 16-byte IPv6 address field; '' otherwise."""
    if len(raw) == 4:
        return _ip(_int(raw))
    if len(raw) == 16:
        return str(ipaddress.IPv6Address(bytes(raw)))
    return ""


class NetflowParser:
    """Parses packets. Holds v9 templates per (exporter, source_id, template_id)."""

    def __init__(self, overrides=None):
        # overrides: callable returning {exporter address: N}, read on every packet
        self.overrides = overrides
        self.templates = {}
        self.option_templates = {}
        # (exporter, source_id) -> interval; (exporter, source_id, sampler) -> interval
        self.sampling = {}
        self.template_seen = {}
        self.app_names = {}      # exporter -> {(source_id, app_id hex): name}
        self.domains = {}        # exporter -> observation domains seen (v9 source ID, v5 engine)
        self._seq = {}
        self.health = {}
        self._health_lock = threading.Lock()
        self._now = None

    # ---- receiver accounting -------------------------------------------
    def count(self, exporter, key, n=1):
        with self._health_lock:
            h = self.health.get(exporter)
            if h is None:
                if len(self.health) >= MAX_TRACKED_EXPORTERS:
                    return
                h = self.health[exporter] = dict.fromkeys(HEALTH_KEYS, 0)
            h[key] = max(0, h[key] + n)

    def health_snapshot(self):
        with self._health_lock:
            out = {e: dict(h) for e, h in self.health.items()}
        for exporter, seen in list(self.domains.items()):
            if exporter in out:
                out[exporter]["domains"] = sorted(seen)
        for (exporter, _source, _tid) in list(self.templates):
            if exporter in out:
                out[exporter]["templates"] = out[exporter].get("templates", 0) + 1
        return out

    def _sequence(self, exporter, key, seq, uptime, advance, unit):
        """Track one export sequence. Returns True when the exporter restarted.

        v5 counts flows (``advance`` = records in the packet); v9 counts export
        packets (``advance`` = 1, RFC 3954). A backwards sysUpTime that is not
        the 49.7-day wrap is a restart: no loss is claimed across it.
        """
        prev = self._seq.get(key)
        nxt = (seq + advance) % (1 << 32)
        if prev is None:
            if len(self._seq) < MAX_TRACKED_EXPORTERS * 4:
                self._seq[key] = (nxt, uptime)
            return False
        expected, last_uptime = prev
        wrapped = last_uptime > _UPTIME_WRAP - 3600_000 and uptime < 3600_000
        if uptime + 1000 < last_uptime and not wrapped:
            self.count(exporter, "exporter_restarts")
            self._seq[key] = (nxt, uptime)
            return True
        diff = (seq - expected) % (1 << 32)
        if diff == 0:
            self._seq[key] = (nxt, uptime)
        elif diff <= SEQ_MAX_GAP:
            self.count(exporter, unit, diff)
            self._seq[key] = (nxt, uptime)
        elif diff >= (1 << 32) - SEQ_REORDER_WINDOW * max(1, advance):
            # Arrived after a later packet; it was counted missing then.
            self.count(exporter, "late_packets")
            self.count(exporter, unit, -advance)
        else:
            self.count(exporter, "sequence_resets")
            self._seq[key] = (nxt, uptime)
        return False

    def _domain(self, exporter, label):
        with self._health_lock:
            seen = self.domains.get(exporter)
            if seen is None:
                if len(self.domains) >= MAX_TRACKED_EXPORTERS:
                    return
                seen = self.domains[exporter] = set()
            if len(seen) < 32:
                seen.add(label)

    def _forget_source(self, exporter, source_id):
        for table in (self.templates, self.option_templates, self.template_seen):
            for key in [k for k in table if k[0] == exporter and k[1] == source_id]:
                del table[key]
        for key in [k for k in self.sampling if k[0] == exporter and k[1] == source_id]:
            del self.sampling[key]

    def _reported_or_override(self, exporter, sampling, source):
        """Exporter-reported sampling wins; else the administrator's rate."""
        if _sampling(sampling) and sampling > 1:
            return sampling, source
        rate = override_for(self.overrides() if self.overrides else None, exporter)
        return (rate, "operator") if rate else (None, "none")

    def parse(self, data, exporter, now=None):
        now = now or time.time()
        self.count(exporter, "packets")
        if len(data) < 2:
            self.count(exporter, "malformed")
            return []
        version = struct.unpack(">H", data[:2])[0]
        if version == 5:
            out = self._v5(data, exporter, now)
        elif version == 9:
            out = self._v9(data, exporter, now)
        else:
            self.count(exporter, "unsupported_version")
            return []
        if out:
            self.count(exporter, "flows", len(out))
        return out

    # ---- NetFlow v5: fixed 24-byte header + 48-byte records ----
    def _v5(self, data, exporter, now):
        if len(data) < 24:
            self.count(exporter, "malformed")
            return []
        count = struct.unpack(">H", data[2:4])[0]
        sys_uptime, unix_secs, unix_nsecs = struct.unpack(">III", data[4:16])
        flow_sequence = struct.unpack(">I", data[16:20])[0]
        if 24 + 48 * count > len(data):
            self.count(exporter, "malformed")
        self._sequence(exporter, (exporter, 5, data[20:22]), flow_sequence, sys_uptime,
                       count, "missing_flows")
        self._domain(exporter, f"v5 engine {data[20]}/{data[21]}")
        clock = unix_secs + unix_nsecs / 1e9
        # Header sampling: top 2 bits mode, low 14 bits interval (0 = none).
        interval = struct.unpack(">H", data[22:24])[0] & 0x3FFF
        out = []
        off = 24
        for _ in range(count):
            if off + 48 > len(data):
                break
            r = data[off:off + 48]
            src, dst = struct.unpack(">II", r[0:8])
            d_pkts, d_oct, first, last = struct.unpack(">IIII", r[16:32])
            sport, dport = struct.unpack(">HH", r[32:36])
            prot = r[38]
            in_if, out_if = struct.unpack(">HH", r[12:16])
            src_as, dst_as = struct.unpack(">HH", r[40:44])
            rec = _classify({"ts": now, "exporter": exporter, "src": _ip(src), "dst": _ip(dst),
                             "sport": sport, "dport": dport, "proto": proto_name(prot),
                             "packets": d_pkts, "bytes": d_oct, "tos": r[39], "in_if": in_if,
                             "out_if": out_if, "src_as": src_as, "dst_as": dst_as})
            sampling, source = self._reported_or_override(exporter, interval, "header")
            out.append(_finish(rec, now, sampling=sampling, source=source,
                               start=_uptime_time(clock, sys_uptime, first),
                               end=_uptime_time(clock, sys_uptime, last)))
            off += 48
        return out

    # ---- NetFlow v9: template-based ----
    def _v9(self, data, exporter, now):
        if len(data) < 20:
            self.count(exporter, "malformed")
            return []
        count = struct.unpack(">H", data[2:4])[0]
        sys_uptime, unix_secs, sequence = struct.unpack(">III", data[4:16])
        source_id = struct.unpack(">I", data[16:20])[0]
        header = (sys_uptime, unix_secs, source_id)
        self._now = now
        self._domain(exporter, f"v9 source ID {source_id}")
        if self._sequence(exporter, (exporter, 9, source_id), sequence, sys_uptime, 1, "missing_packets"):
            # Template IDs are not stable across an exporter restart.
            self._forget_source(exporter, source_id)
        out = []
        off = 20
        seen = 0
        while off + 4 <= len(data) and seen < count:
            fsid, length = struct.unpack(">HH", data[off:off + 4])
            if length < 4 or off + length > len(data):
                self.count(exporter, "malformed")
                break
            body = data[off + 4:off + length]
            if fsid == 0:               # template flowset
                self._v9_templates(body, exporter, source_id)
            elif fsid == 1:             # options template
                self._v9_option_templates(body, exporter, source_id)
            elif fsid >= 256:           # data flowset
                key = (exporter, source_id, fsid)
                if (key in self.template_seen and now - self.template_seen[key] > TEMPLATE_MAX_AGE):
                    self.templates.pop(key, None)
                    self.option_templates.pop(key, None)
                    del self.template_seen[key]
                    self.count(exporter, "templates_expired")
                tmpl = self.templates.get(key)
                if tmpl:
                    records = self._v9_records(body, tmpl, exporter, now, header)
                    out.extend(records)
                    seen += len(records)
                elif key in self.option_templates:
                    self._v9_options(body, self.option_templates[key], exporter, source_id)
                else:
                    self.count(exporter, "no_template_flowsets")
                    self.count(exporter, "no_template_bytes", len(body))
            off += length
        return out

    def _v9_templates(self, body, exporter, source_id):
        o = 0
        while o + 4 <= len(body):
            tid, fcount = struct.unpack(">HH", body[o:o + 4])
            o += 4
            fields = []
            for _ in range(fcount):
                if o + 4 > len(body):
                    break
                ftype, flen = struct.unpack(">HH", body[o:o + 4])
                fields.append((ftype, flen))
                o += 4
            if fields:
                self.templates[(exporter, source_id, tid)] = fields
                self.template_seen[(exporter, source_id, tid)] = self._now or time.time()

    def _v9_option_templates(self, body, exporter, source_id):
        o = 0
        while o + 6 <= len(body):
            tid, scope_len, option_len = struct.unpack(">HHH", body[o:o + 6])
            o += 6
            if tid < 256 or scope_len % 4 or option_len % 4 or o + scope_len + option_len > len(body):
                return
            fields = [struct.unpack(">HH", body[p:p + 4]) for p in range(o, o + scope_len + option_len, 4)]
            # Scope field types are a separate namespace; keep only their lengths.
            scopes = scope_len // 4
            self.option_templates[(exporter, source_id, tid)] = [
                (None if i < scopes else ftype, flen) for i, (ftype, flen) in enumerate(fields)]
            self.template_seen[(exporter, source_id, tid)] = self._now or time.time()
            o += scope_len + option_len
            if len(body) - o < 6:        # padding
                return

    def _v9_options(self, body, tmpl, exporter, source_id):
        """Sampler options: SAMPLING_INTERVAL (34) or sampler ID (48) + interval (50)."""
        rec_len = sum(flen for _, flen in tmpl)
        if rec_len == 0:
            return
        o = 0
        while o + rec_len <= len(body):
            values, p = {}, o
            for ftype, flen in tmpl:
                if ftype in (34, 48, 50) and 1 <= flen <= 8:
                    values[ftype] = _int(body[p:p + flen])
                elif ftype == 95 and 1 <= flen <= 16:
                    values[95] = body[p:p + flen].hex()
                elif ftype == 96 and 1 <= flen <= 256:
                    values[96] = body[p:p + flen].split(b"\0", 1)[0].decode("utf-8", "replace").strip()
                p += flen
            if values.get(95) and values.get(96):
                # NBAR/AVC application table: application ID -> name.
                names = self.app_names.setdefault(exporter, {})
                if (source_id, values[95]) in names or len(names) < MAX_APP_NAMES:
                    names[(source_id, values[95])] = "".join(
                        c for c in values[96][:64] if c.isprintable())
            if 48 in values and _sampling(values.get(50)):
                self.sampling[(exporter, source_id, values[48])] = values[50]
            elif _sampling(values.get(34)):
                self.sampling[(exporter, source_id)] = values[34]
            o += rec_len

    def _v9_records(self, body, tmpl, exporter, now, header=None):
        rec_len = sum(flen for _, flen in tmpl)
        if rec_len == 0:
            return []
        out = []
        o = 0
        while o + rec_len <= len(body):
            rec = {"ts": now, "exporter": exporter, "src": "", "dst": "",
                   "sport": 0, "dport": 0, "proto": "", "packets": 0, "bytes": 0}
            p = o
            for ftype, flen in tmpl:
                raw = body[p:p + flen]
                p += flen
                key = _V9_FIELDS.get(ftype)
                if not key:
                    continue
                if key in ("src", "dst"):
                    addr = _addr(raw)
                    # A template may carry both IPv4 and IPv6 address fields;
                    # the unused family is all-zero and must not overwrite.
                    if addr and (not rec[key] or any(raw)):
                        rec[key] = addr
                elif key == "proto":
                    rec[key] = proto_name(_int(raw))
                elif key == "app_id":
                    if 1 <= len(raw) <= 16 and any(raw):
                        rec[key] = raw.hex()
                else:
                    rec[key] = _int(raw)
            out.append(self._v9_finish(rec, exporter, now, header))
            o += rec_len
        return out

    def _v9_finish(self, rec, exporter, now, header):
        sys_uptime, unix_secs, source_id = header or (None, None, None)
        start = end = None
        if rec.get("end_ms"):
            end = rec["end_ms"] / 1000.0
            start = rec["start_ms"] / 1000.0 if rec.get("start_ms") else None
        elif "last" in rec and header is not None:
            end = _uptime_time(unix_secs, sys_uptime, rec["last"])
            start = _uptime_time(unix_secs, sys_uptime, rec["first"]) if "first" in rec else None
        if _sampling(rec.get("sampling")):
            sampling, source = rec["sampling"], "record"
        elif "sampler" in rec and (exporter, source_id, rec["sampler"]) in self.sampling:
            sampling, source = self.sampling[(exporter, source_id, rec["sampler"])], "options"
        else:
            sampling, source = self.sampling.get((exporter, source_id)), "options"
        for key in ("first", "last", "sampler", "start_ms", "end_ms"):
            rec.pop(key, None)
        app_id = rec.pop("app_id", None)
        if app_id:
            name = self.app_names.get(exporter, {}).get((source_id, app_id))
            engine, selector = int(app_id[:2], 16), app_id[2:]
            rec["app"] = name or f"app {engine}:{int(selector, 16) if selector else 0}"
            rec["app_source"] = "exporter"
        _classify(rec)
        rec.pop("sampling", None)
        sampling, source = self._reported_or_override(exporter, sampling, source)
        return _finish(rec, now, sampling=sampling, source=source, start=start, end=end)


def summarize_flows(flows, limit=8):
    """Return FortiView-style bounded summaries from already-collected flows."""
    flows = list(flows or [])
    limit = max(1, min(int(limit), 20))
    total_bytes = sum(max(0, int(f.get("bytes") or 0)) for f in flows)
    total_packets = sum(max(0, int(f.get("packets") or 0)) for f in flows)

    def aggregate(key_fn, label_fn=None):
        buckets = {}
        for f in flows:
            key = key_fn(f)
            if key in (None, "", ("", "")):
                continue
            item = buckets.setdefault(key, {"bytes": 0, "packets": 0, "flows": 0})
            item["bytes"] += max(0, int(f.get("bytes") or 0))
            item["packets"] += max(0, int(f.get("packets") or 0))
            item["flows"] += 1
        rows = []
        for key, values in buckets.items():
            label = label_fn(key) if label_fn else str(key)
            rows.append({"key": key, "label": label, **values,
                         "byte_share": (values["bytes"] / total_bytes) if total_bytes else 0.0})
        rows.sort(key=lambda x: (x["bytes"], x["packets"], x["flows"]), reverse=True)
        return rows[:limit]

    top_sources = aggregate(lambda f: f.get("src"))
    top_destinations = aggregate(lambda f: f.get("dst"))
    protocols = aggregate(lambda f: f.get("proto") or "UNKNOWN")
    top_ports = aggregate(lambda f: (str(f.get("proto") or "UNKNOWN"), int(f.get("dport") or 0)),
                          lambda k: f"{k[0]}/{k[1]}" if k[1] else str(k[0]))
    conversations = aggregate(
        lambda f: (str(f.get("src") or ""), str(f.get("dst") or ""),
                   str(f.get("proto") or "UNKNOWN"), int(f.get("dport") or 0)),
        lambda k: f"{k[0]} → {k[1]} {k[2]}/{k[3]}" if k[3] else f"{k[0]} → {k[1]} {k[2]}")

    insights = []
    if top_sources and total_bytes:
        lead = top_sources[0]
        insights.append(f'Top source {lead["label"]} accounts for {lead["byte_share"]*100:.0f}% of observed bytes.')
    if protocols and total_bytes:
        lead = protocols[0]
        insights.append(f'{lead["label"]} is the largest protocol by bytes ({lead["byte_share"]*100:.0f}%).')
    if top_ports:
        lead = top_ports[0]
        insights.append(f'Most observed destination traffic is {lead["label"]} ({lead["flows"]} flow records).')
    if not flows:
        insights.append("No recent flow records are available for this exporter.")

    times = [float(f.get("ts") or 0) for f in flows if f.get("ts")]
    return {
        "flow_count": len(flows), "total_bytes": total_bytes, "total_packets": total_packets,
        "unique_sources": len({f.get("src") for f in flows if f.get("src")}),
        "unique_destinations": len({f.get("dst") for f in flows if f.get("dst")}),
        "first_ts": min(times) if times else None, "last_ts": max(times) if times else None,
        "top_sources": top_sources, "top_destinations": top_destinations,
        "protocols": protocols, "top_ports": top_ports, "conversations": conversations,
        "insights": insights,
    }


class Collector:
    """UDP NetFlow collector. Keeps a bounded ring of recent flows per exporter."""

    def __init__(self, bind="0.0.0.0", port=2055, max_flows=500, history=None, ipfix=None,
                 sampling_overrides=None):
        self.history = history
        self.ipfix = ipfix
        self.bind = bind
        self.port = int(port)
        self.max_flows = int(max_flows)
        self._parser = NetflowParser(overrides=sampling_overrides)
        self._flows = defaultdict(lambda: deque(maxlen=self.max_flows))
        self._counts = defaultdict(int)
        self._sock = None
        self._thread = None
        self._running = False
        self._lock = threading.Lock()
        self.started_at = None
        self.last_error = None
        self.total_packets = 0
        self.total_flows = 0
        # Cumulative datagrams the kernel discarded because the socket buffer
        # was full (Linux SO_RXQ_OVFL); None where the OS cannot report it.
        self.socket_drops = None

    def start(self):
        if self._running:
            return
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind((self.bind, self.port))
        except OSError as e:
            self.last_error = str(e)
            s.close()
            raise
        s.settimeout(0.5)
        try:
            s.setsockopt(socket.SOL_SOCKET, SO_RXQ_OVFL, 1)
            self.socket_drops = 0
        except (OSError, AttributeError):
            self.socket_drops = None
        self._sock = s
        self._running = True
        self.started_at = time.time()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        if self.history is not None:
            self.history.start()

    def _loop(self):
        counted = self.socket_drops is not None
        while self._running:
            try:
                if counted:
                    data, ancillary, _flags, addr = self._sock.recvmsg(65535, socket.CMSG_SPACE(4))
                    self._note_drops(ancillary)
                else:
                    data, addr = self._sock.recvfrom(65535)
            except socket.timeout:
                continue
            except OSError:
                break
            self.accept_datagram(data, addr)

    def _note_drops(self, ancillary):
        for level, kind, value in ancillary:
            if level == socket.SOL_SOCKET and kind == SO_RXQ_OVFL and len(value) >= 4:
                self.socket_drops = struct.unpack("=I", value[:4])[0]

    def accept_datagram(self, data, addr, *, now=None, monotonic=None):
        """The existing UDP receive path, also callable with isolated fixtures.

        IPFIX rejection never populates legacy exporter maps or parser state.
        """
        if self.ipfix is not None and data[:2] == b"\x00\x0a":
            return self.ipfix.accept(data, addr, self._publish, now=now, monotonic=monotonic)
        exporter = addr[0]
        try:
            flows = self._parser.parse(data, exporter, now=now)
        except Exception:
            self._parser.count(exporter, "malformed")
            return False
        self._publish(exporter, flows)
        return True

    def _publish(self, exporter, flows):
        with self._lock:
            self.total_packets += 1
            self._counts[exporter] += 1
            if flows:
                self.total_flows += len(flows)
                self._flows[exporter].extend(flows)
        if flows and self.history is not None:
            self.history.submit(flows)

    def stop(self):
        if self.ipfix is not None:
            self.ipfix.stop()
        self._running = False
        if self._sock:
            try:
                self._sock.close()
            except OSError:
                pass
        if self._thread is not None:
            self._thread.join(timeout=1)
        if self.history is not None:
            self.history.stop()

    def flows_for(self, exporter_ip, limit=100):
        with self._lock:
            fl = list(self._flows.get(exporter_ip, ()))
        return list(reversed(fl))[:limit]

    def packet_count(self, exporter_ip):
        with self._lock:
            return self._counts.get(exporter_ip, 0)

    def exporters(self):
        with self._lock:
            return dict(self._counts)

    def receiver_health(self):
        """Per-exporter loss accounting for NetFlow v5/v9 since this collector started."""
        exporters = self._parser.health_snapshot()
        totals = dict.fromkeys(HEALTH_KEYS, 0)
        for h in exporters.values():
            for key in HEALTH_KEYS:
                totals[key] += h.get(key, 0)
        return {"socket_drops": self.socket_drops, "totals": totals, "exporters": exporters,
                "template_max_age": TEMPLATE_MAX_AGE}

    def status(self):
        result = {"running": self._running, "port": self.port, "bind": self.bind,
                  "started_at": self.started_at, "total_packets": self.total_packets,
                  "total_flows": self.total_flows, "exporters": len(self._counts),
                  "last_error": self.last_error,
                  "receiver": self.receiver_health()}
        if self.ipfix is not None:
            result["ipfix"] = self.ipfix.status()
        return result


# ---------------------------------------------------------------------------
# Direction-aware traffic analytics (FortiView-style views over the flow ring)
# ---------------------------------------------------------------------------
#
# NetFlow v5/v9 records are unidirectional and carry no application identity,
# so names here are PORT-BASED service labels, not DPI application detection.

def _ports(proto, ports, name):
    return {(proto, p): name for p in ports}


_SERVICES = {}
for _proto in ("TCP", "UDP"):
    _SERVICES.update(_ports(_proto, (53,), "DNS"))
    _SERVICES.update(_ports(_proto, (3478, 3479, 5349), "STUN/TURN"))
    _SERVICES.update(_ports(_proto, (5060,), "SIP"))
    _SERVICES.update(_ports(_proto, range(6881, 6890), "BitTorrent"))
    _SERVICES.update(_ports(_proto, (51413,), "BitTorrent"))
_SERVICES.update({
    ("TCP", 80): "HTTP", ("TCP", 443): "HTTPS", ("UDP", 443): "QUIC",
    ("TCP", 8080): "HTTP-alt", ("TCP", 8443): "HTTPS-alt", ("TCP", 9443): "HTTPS-alt",
    ("TCP", 853): "DNS over TLS", ("UDP", 853): "DNS over QUIC", ("UDP", 5353): "mDNS",
    ("UDP", 123): "NTP", ("UDP", 67): "DHCP", ("UDP", 68): "DHCP",
    ("UDP", 546): "DHCPv6", ("UDP", 547): "DHCPv6", ("UDP", 1900): "SSDP",
    ("TCP", 22): "SSH", ("TCP", 23): "Telnet", ("TCP", 21): "FTP", ("TCP", 3389): "RDP",
    ("TCP", 445): "SMB", ("TCP", 139): "NetBIOS", ("UDP", 137): "NetBIOS", ("UDP", 138): "NetBIOS",
    ("TCP", 25): "SMTP", ("TCP", 465): "SMTPS", ("TCP", 587): "SMTP submission",
    ("TCP", 143): "IMAP", ("TCP", 993): "IMAPS", ("TCP", 110): "POP3", ("TCP", 995): "POP3S",
    ("TCP", 5223): "Apple Push", ("TCP", 5228): "Google Push", ("TCP", 5061): "SIP TLS",
    ("UDP", 500): "IPsec IKE", ("UDP", 4500): "IPsec NAT-T", ("UDP", 1194): "OpenVPN",
    ("TCP", 1194): "OpenVPN", ("UDP", 51820): "WireGuard",
    ("UDP", 161): "SNMP", ("UDP", 162): "SNMP trap", ("UDP", 514): "Syslog",
    ("UDP", 2055): "NetFlow", ("UDP", 4739): "IPFIX", ("TCP", 179): "BGP",
    ("TCP", 1883): "MQTT", ("TCP", 8883): "MQTT over TLS", ("TCP", 554): "RTSP",
    ("TCP", 3306): "MySQL", ("TCP", 5432): "PostgreSQL", ("TCP", 1433): "MS SQL",
    ("TCP", 6379): "Redis", ("TCP", 8291): "Winbox", ("TCP", 3128): "HTTP proxy",
})
_PORTLESS = {"ICMP", "ICMPv6", "GRE", "ESP", "AH", "OSPF", "IGMP"}
_CGNAT = ipaddress.ip_network("100.64.0.0/10")


def service_for(proto, sport, dport):
    """Return (name, port, server_side) for one flow record.

    server_side is "dst" when the destination port is the service port, else
    "src" (a reply record). Ephemeral client ports are never used as labels.
    """
    proto = str(proto or "").upper() or "UNKNOWN"
    sport, dport = int(sport or 0), int(dport or 0)
    if proto in _PORTLESS or (not sport and not dport):
        return proto, 0, "dst"
    known_d, known_s = (proto, dport) in _SERVICES, (proto, sport) in _SERVICES
    if known_d and not known_s:
        port, side = dport, "dst"
    elif known_s and not known_d:
        port, side = sport, "src"
    elif (known_d and known_s) or min(sport, dport) >= 1024:
        # Both well-known (e.g. DNS 53<->53) or both high: the lower port is
        # the service; the higher one is the client's ephemeral port.
        port, side = (dport, "dst") if dport <= sport else (sport, "src")
    elif dport < 1024:
        port, side = dport, "dst"
    else:
        port, side = sport, "src"
    return _SERVICES.get((proto, port), f"{proto}/{port}"), port, side


def ip_scope(ip):
    """private | public | multicast | loopback | unknown (for labelling)."""
    try:
        addr = ipaddress.ip_address(str(ip))
    except ValueError:
        return "unknown"
    if addr.is_loopback:
        return "loopback"
    if addr.is_multicast or str(addr) == "255.255.255.255":
        return "multicast"
    if addr.is_private or addr.is_link_local or (addr.version == 4 and addr in _CGNAT):
        return "private"
    return "public"


def flow_matches_query(flow, query):
    """Match the same address/service fields used by traffic summary filters."""
    needle = str(query or "").strip().lower()
    if not needle:
        return True
    src, dst = str(flow.get("src") or ""), str(flow.get("dst") or "")
    name, _port, _side = service_for(
        flow.get("proto"), flow.get("sport"), flow.get("dport"))
    return (needle in src.lower() or needle in dst.lower() or needle in name.lower()
            or needle in str(flow.get("app") or "").lower())


def analyze_traffic(flows, *, window_seconds=3600, now=None, bucket_seconds=300,
                    local_ips=(), query="", limit=50):
    """Direction-aware Sources / Destinations / Services / Connections.

    A host is "local" when its address is private/CGNAT/link-local or it is a
    known managed/ARP host (``local_ips``). Per local host, bytes it sent and
    received are tracked separately. When both ends are local (or both remote)
    the client side, i.e. the side NOT using the service port, is the source.
    Sessions are unique client/server 5-tuples, so both directions and repeated
    active-timeout records of one connection count once.
    """
    now = time.time() if now is None else float(now)
    window_seconds = max(60, int(window_seconds or 3600))
    bucket_seconds = max(10, int(bucket_seconds or 300))
    limit = max(1, int(limit or 50))
    known = {str(x) for x in (local_ips or ()) if x}
    needle = str(query or "").strip().lower()
    scope_cache = {}

    def is_local(ip):
        if ip in known:
            return True
        sc = scope_cache.get(ip)
        if sc is None:
            sc = scope_cache[ip] = ip_scope(ip)
        return sc in ("private", "loopback")

    def bucket():
        return {"sent": 0, "received": 0, "packets": 0, "sessions": set(),
                "services": defaultdict(int), "peers": set()}

    sources = defaultdict(bucket)
    dests = defaultdict(bucket)
    services = defaultdict(lambda: {"bytes": 0, "packets": 0, "sessions": set(),
                                    "sources": set(), "destinations": set(),
                                    "labels": defaultdict(int)})
    convs = defaultdict(lambda: {"sent": 0, "received": 0, "sessions": set()})
    trend = defaultdict(float)
    # FLW-09: only what the exporter reported; records without a field are counted, not guessed.
    dscp = defaultdict(lambda: {"bytes": 0, "packets": 0, "records": 0})
    as_pairs = defaultdict(lambda: {"bytes": 0, "packets": 0, "records": 0})
    apps = defaultdict(lambda: {"bytes": 0, "packets": 0, "records": 0, "sources": set()})
    reported = {"dscp": 0, "as": 0, "app": 0}
    sampled = set()
    first_ts = None
    total_b = total_p = records = 0
    all_sessions = set()

    for f in flows or ():
        src, dst = str(f.get("src") or ""), str(f.get("dst") or "")
        if not src or not dst:
            continue
        proto = str(f.get("proto") or "")
        sport, dport = int(f.get("sport") or 0), int(f.get("dport") or 0)
        b = max(0, int(f.get("bytes") or 0))
        p = max(0, int(f.get("packets") or 0))
        ts = float(f.get("ts") or now)
        # Exporter time: the flow ran from ``start`` to ``ts``. Count only the
        # part inside the window, spread over the intervals it covered.
        start = min(float(f.get("start") or ts), ts)
        window_start = now - window_seconds
        lo = max(start, window_start)
        if ts < window_start:
            continue
        if ts > lo and start < lo:
            share = (ts - lo) / (ts - start)
            b, p = int(round(b * share)), int(round(p * share))
        name, port, side = service_for(proto, sport, dport)
        src_l, dst_l = is_local(src), is_local(dst)
        if src_l != dst_l:
            local, remote = (src, dst) if src_l else (dst, src)
        else:  # both local or both remote: client is the source
            local, remote = (src, dst) if side == "dst" else (dst, src)
        outbound = (src == local)
        if needle and not flow_matches_query(f, needle):
            continue
        lport = sport if outbound else dport
        sess = (local, lport, remote, port, proto)
        records += 1
        total_b += b
        total_p += p
        first_ts = lo if first_ts is None else min(first_ts, lo)
        all_sessions.add(sess)
        if ts > lo:
            edge = int(lo // bucket_seconds) * bucket_seconds
            while edge < ts:
                overlap = min(ts, edge + bucket_seconds) - max(lo, edge)
                if overlap > 0:
                    trend[edge] += b * overlap / (ts - lo)
                edge += bucket_seconds
        else:
            trend[int(ts // bucket_seconds) * bucket_seconds] += b
        sampled.add(int(f.get("sampling") or 1))
        for agg, peer in ((sources[local], remote), (dests[remote], local)):
            agg["sent" if outbound else "received"] += b
            agg["packets"] += p
            agg["sessions"].add(sess)
            agg["services"][name] += b
            agg["peers"].add(peer)
        sv = services[name]
        sv["bytes"] += b
        sv["packets"] += p
        sv["sessions"].add(sess)
        sv["sources"].add(local)
        sv["destinations"].add(remote)
        sv["labels"][f"{proto}/{port}" if port else proto] += b
        cv = convs[(local, remote, name)]
        cv["sent" if outbound else "received"] += b
        cv["sessions"].add(sess)
        if f.get("dscp") is not None:
            reported["dscp"] += 1
            row = dscp[int(f["dscp"])]
            row["bytes"] += b; row["packets"] += p; row["records"] += 1
        if f.get("src_as") or f.get("dst_as"):
            reported["as"] += 1
            row = as_pairs[(int(f.get("src_as") or 0), int(f.get("dst_as") or 0))]
            row["bytes"] += b; row["packets"] += p; row["records"] += 1
        if f.get("app") and f.get("app_source") == "exporter":
            reported["app"] += 1
            row = apps[str(f["app"])]
            row["bytes"] += b; row["packets"] += p; row["records"] += 1
            row["sources"].add(local)

    # Coverage is measured on the interval grid (first spanned interval through
    # the current one), so the average is the mean interval rate and can never
    # exceed the peak interval rate.
    if first_ts is None:
        first_bucket, coverage = None, window_seconds
    else:
        first_bucket = int(first_ts // bucket_seconds) * bucket_seconds
        coverage = int(now // bucket_seconds) * bucket_seconds + bucket_seconds - first_bucket

    def rate(nbytes):
        return nbytes * 8.0 / coverage if coverage else 0.0

    def top_services(counter, n=3):
        return [k for k, _ in sorted(counter.items(), key=lambda kv: kv[1], reverse=True)[:n]]

    def host_rows(table):
        rows = []
        for ip, a in table.items():
            total = a["sent"] + a["received"]
            svc = top_services(a["services"])
            rows.append({"ip": ip, "scope": scope_cache.get(ip) or ip_scope(ip),
                         "sent": a["sent"], "received": a["received"], "bytes": total,
                         "packets": a["packets"], "sessions": len(a["sessions"]),
                         "avg_bps": rate(total), "services": svc,
                         "service_count": len(a["services"]), "peer_count": len(a["peers"])})
        rows.sort(key=lambda r: (r["bytes"], r["sessions"], r["ip"]), reverse=True)
        return rows[:limit]

    def port_label(labels):
        ranked = [k for k, _ in sorted(labels.items(), key=lambda kv: kv[1], reverse=True)]
        return ", ".join(ranked[:2]) + (f" +{len(ranked) - 2}" if len(ranked) > 2 else "")

    svc_rows = [{"name": k, "label": port_label(v["labels"]), "bytes": v["bytes"], "packets": v["packets"],
                 "sessions": len(v["sessions"]), "source_count": len(v["sources"]),
                 "destination_count": len(v["destinations"]), "avg_bps": rate(v["bytes"])}
                for k, v in services.items()]
    svc_rows.sort(key=lambda r: (r["bytes"], r["sessions"], r["name"]), reverse=True)
    conv_rows = [{"local": k[0], "remote": k[1], "service": k[2], "sent": v["sent"],
                  "received": v["received"], "bytes": v["sent"] + v["received"],
                  "sessions": len(v["sessions"]), "avg_bps": rate(v["sent"] + v["received"])}
                 for k, v in convs.items()]
    conv_rows.sort(key=lambda r: (r["bytes"], r["sessions"]), reverse=True)
    trend_rows = [{"ts": t, "bytes": int(round(trend[t])), "bps": trend[t] * 8.0 / bucket_seconds}
                  for t in sorted(trend)]
    def ranked(table, make):
        rows = [make(k, v) for k, v in table.items()]
        rows.sort(key=lambda r: (r["bytes"], r["records"]), reverse=True)
        return rows[:limit]
    classification = {
        "reported": dict(reported, records=records),
        "dscp": ranked(dscp, lambda k, v: {"dscp": k, "name": dscp_name(k), "bytes": v["bytes"],
                                           "packets": v["packets"], "records": v["records"],
                                           "avg_bps": rate(v["bytes"])}),
        "as_pairs": ranked(as_pairs, lambda k, v: {"src_as": k[0], "dst_as": k[1], "bytes": v["bytes"],
                                                   "packets": v["packets"], "records": v["records"],
                                                   "avg_bps": rate(v["bytes"])}),
        "applications": ranked(apps, lambda k, v: {"app": k, "bytes": v["bytes"], "packets": v["packets"],
                                                   "records": v["records"], "source_count": len(v["sources"]),
                                                   "avg_bps": rate(v["bytes"])}),
    }
    return {
        "window_seconds": window_seconds, "bucket_seconds": bucket_seconds,
        "coverage_seconds": coverage, "first_bucket_ts": first_bucket, "query": needle,
        "totals": {"bytes": total_b, "packets": total_p, "records": records,
                   "sessions": len(all_sessions), "avg_bps": rate(total_b),
                   "peak_bps": max((r["bps"] for r in trend_rows), default=0.0),
                   "sources": len(sources), "destinations": len(dests),
                   "services": len(services),
                   # Sampling intervals seen (1 = unsampled); totals are estimates when >1.
                   "sampling": sorted(sampled)},
        "sources": host_rows(sources), "destinations": host_rows(dests),
        "services": svc_rows[:limit], "conversations": conv_rows[:limit], "trend": trend_rows,
        "classification": classification,
    }


class ReverseDnsCache:
    """Non-blocking, bounded reverse-DNS cache for traffic views.

    ``name(ip)`` never waits on DNS: a miss is queued for a small pool of daemon
    workers and the page simply shows the IP until a later refresh. Results
    (including failures) are cached with a TTL; queue and cache are bounded.
    """

    def __init__(self, ttl=3600, negative_ttl=900, max_entries=4096, max_queue=512, workers=3,
                 resolver=None):
        self.ttl, self.negative_ttl = ttl, negative_ttl
        self.max_entries = max_entries
        self._resolver = resolver or (lambda ip: socket.gethostbyaddr(ip)[0])
        self._cache = {}
        self._pending = set()
        self._queue = queue.Queue(maxsize=max_queue)
        self._lock = threading.Lock()
        self._workers = workers
        self._started = False

    def _ensure_started(self):
        if self._started:
            return
        self._started = True
        for _ in range(self._workers):
            threading.Thread(target=self._work, daemon=True).start()

    def name(self, ip, now=None):
        ip = str(ip or "")
        if not ip or ip_scope(ip) in ("multicast", "unknown"):
            return ""
        now = time.time() if now is None else now
        with self._lock:
            hit = self._cache.get(ip)
            if hit and hit[1] > now:
                return hit[0]
            if ip in self._pending:
                return ""
            try:
                self._queue.put_nowait(ip)
            except queue.Full:
                return ""
            self._pending.add(ip)
            self._ensure_started()
        return ""

    def cached_name(self, ip, now=None):
        """Read an existing result without scheduling another DNS request."""
        now = time.time() if now is None else now
        with self._lock:
            hit = self._cache.get(ip)
            return hit[0] if hit and hit[1] > now else ""

    def _work(self):
        while True:
            ip = self._queue.get()
            try:
                name = str(self._resolver(ip) or "").rstrip(".")
            except Exception:
                name = ""
            if name == ip:
                name = ""
            expires = time.time() + (self.ttl if name else self.negative_ttl)
            with self._lock:
                self._pending.discard(ip)
                if len(self._cache) >= self.max_entries:
                    for old in sorted(self._cache, key=lambda k: self._cache[k][1])[:self.max_entries // 10 or 1]:
                        self._cache.pop(old, None)
                self._cache[ip] = (name, expires)


REVERSE_DNS = ReverseDnsCache()
