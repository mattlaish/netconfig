"""Bounded IF-MIB counter arithmetic, preserving integer precision (RFC 2863)."""

import math
import hashlib
import json
from decimal import Decimal
import re

MOD32 = 1 << 32
MAX64 = (1 << 64) - 1


def integer(value, bits=64):
    if isinstance(value, bool) or value is None:
        return None
    try:
        # Never round a Counter64 through float or silently truncate a fraction.
        if isinstance(value, float):
            if not value.is_integer() or abs(value) > 2**53:
                return None
        elif isinstance(value, Decimal):
            if not value.is_finite() or value < 0 or value >= 1 << bits or value != value.to_integral_value():
                return None
        elif isinstance(value, str):
            value = value.strip()
            if len(value) > 20 or not re.fullmatch(r"[0-9]+", value):
                return None
        elif not isinstance(value, int):
            return None
        result = int(value)
        return result if 0 <= result < 1 << bits else None
    except (ValueError, TypeError, OverflowError):
        return None


def capacity(row):
    high = integer(row.get("high_speed"), 32)
    if high:
        return high * 1_000_000
    speed = integer(row.get("speed"), 32)
    return speed if speed is not None and speed != MOD32 - 1 else 0


def select(row, direction):
    high = integer(row.get(direction + "_hc_octets"))
    if high is not None:
        return high, 64
    return integer(row.get(direction + "_octets"), 32), 32


def derive(row, previous, now, *, source="", max_gap=900, exact_identity=False):
    speed = capacity(row)
    incoming, bits_in = select(row, "in")
    outgoing, bits_out = select(row, "out")
    counters = {"in_octets": incoming, "out_octets": outgoing}
    for name in ("in_errors", "out_errors", "in_discards", "out_discards"):
        counters[name] = integer(row.get(name), 32)
    uptime = integer(row.get("uptime_ticks"), 32)
    discontinuity = integer(row.get("discontinuity"), 32)
    full_identity = [str(row.get("name") or row.get("descr") or ""), str(row.get("phys") or "")]
    identity = [full_identity[0][:128], full_identity[1][:64]]
    payload = {
        "counters": {k: None if v is None else str(v) for k, v in counters.items()},
        "bits": {"in_octets": bits_in, "out_octets": bits_out},
        "uptime_ticks": uptime,
        "discontinuity": discontinuity,
        "identity": identity,
        "source": str(source)[:128],
        "speed": speed,
        "ts": now,
        "rates": {},
        "deltas": {},
        "reasons": {},
    }
    if exact_identity:
        # Site history retains full normalized names and type; do not compare
        # only the display-truncated label or silently equate a missing field.
        fields = [row.get(k) for k in ('ifindex','name','descr','phys','type')]
        payload['identity_digest'] = (hashlib.sha256(json.dumps(fields,ensure_ascii=True,separators=(',', ':')).encode()).hexdigest()
                                      if any(isinstance(row.get(k),str) and row[k].strip() for k in ('name','descr')) else None)
    else:
        # Local display labels remain bounded; continuity must compare the
        # complete already-collected values, not their truncated presentation.
        # Existing snapshots lack this evidence and must establish a new baseline.
        payload["continuity_digest"] = hashlib.sha256(
            json.dumps(full_identity, ensure_ascii=True, separators=(",", ":")).encode()
        ).hexdigest()
    elapsed = now - previous["ts"] if previous else 0
    common = ""
    if not previous:
        common = "Waiting for a second observation"
    elif elapsed <= 0 or elapsed > max_gap:
        common = "Observation interval is invalid or too long"
    elif previous.get("source") != source or previous.get("identity") != identity:
        common = "Interface or polling target changed"
    elif exact_identity and (not payload['identity_digest'] or previous.get('identity_digest') != payload['identity_digest']):
        common = "Exact interface identity changed or is unavailable; waiting for a new baseline"
    elif not exact_identity and previous.get("continuity_digest") != payload["continuity_digest"]:
        common = "Interface continuity evidence changed or is unavailable; waiting for a new baseline"
    elif previous.get("speed") != speed:
        common = "Interface capacity changed"
    elif (previous.get("uptime_ticks") is None) != (uptime is None):
        common = "Device uptime evidence changed; waiting for a new baseline"
    elif (
        previous.get("uptime_ticks") is not None and uptime is not None and uptime < previous["uptime_ticks"]
    ):
        common = "Device uptime decreased; waiting for a new baseline"
    elif previous.get("discontinuity") != discontinuity:
        common = "Interface counters were reinitialized or continuity metadata changed"
    payload["generation"] = int((previous or {}).get("generation", 0)) + (1 if previous and common else 0)
    proof = bool(
        previous
        and uptime is not None
        and previous.get("uptime_ticks") is not None
        and discontinuity is not None
        and previous.get("discontinuity") == discontinuity
    )
    for name, current in counters.items():
        octets = name.endswith("_octets")
        bits = payload["bits"].get(name, 32)
        old = integer((previous or {}).get("counters", {}).get(name), bits)
        reason = common
        delta = None
        bound = (speed * elapsed / 8) * 1.02 if speed and elapsed > 0 else None
        if not reason:
            if current is None or old is None:
                reason = "Counter is unavailable or invalid"
            elif octets and previous.get("bits", {}).get(name) != bits:
                reason = "Counter width changed; waiting for a new baseline"
            elif octets and bits == 32 and (bound is None or bound >= MOD32):
                reason = "32-bit wrap count is ambiguous; use high-capacity counters or a shorter interval"
            elif current < old:
                if octets and bits == 32 and proof:
                    delta = current + MOD32 - old
                    if bound is None or delta > bound:
                        delta = None
                        reason = "Counter decrease cannot be explained by one valid wrap"
                else:
                    reason = "Counter decreased; reset or wrap is not proven"
            else:
                delta = current - old
            if delta is not None and octets and bound is not None and delta > bound:
                delta = None
                reason = "Counter change exceeds interface capacity"
        rate = None if delta is None else delta * (8.0 if octets else 1.0) / elapsed
        if rate is not None and (not math.isfinite(rate) or rate > 1e12):
            rate = delta = None
            reason = "Computed rate is outside the supported range"
        payload["rates"][name] = rate
        payload["deltas"][name] = delta
        payload["reasons"][name] = reason
    return payload
