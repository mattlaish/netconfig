"""NOC-08 side-by-side interface traffic on one shared time grid.

Read-only over saved samples: the seven-day history database when it is
configured, otherwise the local interface samples. Every series is averaged
into the same buckets; a bucket with no sample is ``None`` (a gap), never 0.
"""
from __future__ import annotations

import math
import time

MAX_SERIES = 6
WINDOWS = {"1h": (3600, 60), "6h": (21600, 300), "24h": (86400, 600), "7d": (604800, 3600)}
DIRECTIONS = ("in", "out")


def parse_series(values):
    """[(device, ifindex, direction)] from 'device|ifindex|in' strings (empty ones skipped)."""
    out = []
    for value in values or ():
        value = str(value or "").strip()
        if not value:
            continue
        parts = value.rsplit("|", 2)
        if len(parts) != 3 or not parts[0] or not parts[1] or parts[2] not in DIRECTIONS:
            raise ValueError("Choose a device interface and a direction for each series.")
        if parts not in [list(x) for x in out]:
            out.append(tuple(parts))
    if not out:
        raise ValueError("Choose at least one interface to compare.")
    if len(out) > MAX_SERIES:
        raise ValueError(f"Compare at most {MAX_SERIES} series at a time.")
    return out


def _points(manager, device, window, bucket, now):
    """{ifindex: [(ts, in_bps, out_bps)]} and the source label for one device."""
    backend = manager._history_backend()
    if backend is not None:
        series = backend.read(device, hours=window / 3600.0, bucket_seconds=bucket)
        return {str(k): [tuple(p) for p in v["points"]] for k, v in series.items()}, "history database"
    series = manager.inv.get_samples(device, since=now - window)
    return {str(k): [tuple(p) for p in v["points"]] for k, v in series.items()}, "local samples"


def compare(manager, chosen, window_key, *, now=None):
    if window_key not in WINDOWS:
        raise ValueError("Choose a time window.")
    window, bucket = WINDOWS[window_key]
    now = time.time() if now is None else float(now)
    start = (int(now - window) // bucket + 1) * bucket
    grid = list(range(start, int(now) // bucket * bucket + 1, bucket))
    cache, sources, out = {}, set(), []
    for device, ifindex, direction in chosen:
        if not manager.inv.get(device):
            raise ValueError(f"Unknown device {device!r}.")
        if device not in cache:
            cache[device] = _points(manager, device, window, bucket, now)
        points, source = cache[device]
        sources.add(source)
        column = 1 if direction == "in" else 2
        sums, counts = {}, {}
        for point in points.get(str(ifindex), ()):
            ts, value = float(point[0]), point[column]
            if value is None or not math.isfinite(float(value)) or not start <= ts < grid[-1] + bucket:
                continue
            slot = int(ts) // bucket * bucket
            sums[slot] = sums.get(slot, 0.0) + float(value)
            counts[slot] = counts.get(slot, 0) + 1
        values = [sums[t] / counts[t] if t in counts else None for t in grid]
        present = [v for v in values if v is not None]
        descr = next((i.get("descr") or "" for i in manager.inv.get_interfaces(device)
                      if str(i.get("ifindex")) == str(ifindex)), "")
        out.append({"device": device, "ifindex": str(ifindex), "direction": direction,
                    "label": f"{device} · {descr or 'ifIndex ' + str(ifindex)} · {direction}",
                    "values": values,
                    "min": min(present) if present else None, "max": max(present) if present else None,
                    "avg": sum(present) / len(present) if present else None,
                    "last": next((v for v in reversed(values) if v is not None), None),
                    "coverage": len(present) / len(grid) if grid else 0.0})
    return {"grid": grid, "bucket": bucket, "window": window, "series": out, "sources": sorted(sources)}


def choices(manager, limit=3000):
    """Saved interfaces as (value, label) for the picker, bounded."""
    out = []
    for dev in sorted(manager.inv.all(), key=lambda d: d["name"]):
        for i in manager.inv.get_interfaces(dev["name"]):
            out.append((f'{dev["name"]}|{i["ifindex"]}', f'{dev["name"]} · {i.get("descr") or i["ifindex"]}'))
            if len(out) >= limit:
                return out
    return out
