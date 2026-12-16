"""Local saved interface/service observation comparison, never flow attribution."""
from collections import Counter
from datetime import datetime, timedelta, timezone
import math
import re
import time
import urllib.parse

from .history_policy import HISTORY_SECONDS
from .web_history import esc

_ZONE = timezone(timedelta(hours=8))
_LIMIT = 4000  # existing history display bound; refuse incomplete comparison
_HOUR = 3600
_BUCKET = 600


class ReviewError(ValueError):
    pass


def _window(hour, now):
    if not isinstance(hour, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:00", hour):
        raise ReviewError("Select a whole hour (UTC+8).")
    try:
        start = datetime.strptime(hour, "%Y-%m-%dT%H:%M").replace(tzinfo=_ZONE).timestamp()
    except (ValueError, OverflowError, OSError):
        raise ReviewError("Select a valid whole hour (UTC+8).") from None
    if start < now-HISTORY_SECONDS or start+_HOUR > now:
        raise ReviewError("Choose a completed hour entirely within the seven-day detail window.")
    return start


def _label(value):
    # Do not expose arbitrary legacy messages or target strings as state labels.
    if isinstance(value, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}|[0-9]{3}", value):
        return value
    return "Other/unknown"


def _rate(values, count):
    valid = [v for v in values if type(v) in (int, float) and math.isfinite(v) and v >= 0]
    if not valid:
        return "Unknown"
    return f"{max(valid):.12g} ({len(valid)}/{count} numeric)"


def _clock(ts):
    return datetime.fromtimestamp(ts, _ZONE).strftime("%H:%M:%S")


def compare(manager, device, ifindex, hour, *, now=None):
    """Only selected device/ifIndex and one exact hour, in a root SQLite read snapshot."""
    now = time.time() if now is None else now
    start = _window(hour, now)
    if not isinstance(ifindex, str) or not re.fullmatch(r"[1-9][0-9]{0,9}", ifindex) or int(ifindex) > 2147483647:
        raise ReviewError("Enter an exact positive saved ifIndex.")
    if getattr(manager.db, "dialect", None) != "sqlite":
        raise ReviewError("This comparison supports local SQLite detail only.")
    conn = manager.db.conn
    with conn.read_transaction():
        if not conn.execute("SELECT name FROM devices WHERE name=?", (device,)).fetchone():
            raise ReviewError("Device no longer exists.")
        rates = conn.execute(
            "SELECT ts,in_bps,out_bps FROM interface_samples "
            "WHERE device=? AND ifindex=? AND ts>=? AND ts<? ORDER BY ts LIMIT ?",
            (device, ifindex, start, start+_HOUR, _LIMIT+1)).fetchall()
        checks = conn.execute(
            "SELECT ts,kind,status FROM monitor_results "
            "WHERE device=? AND ts>=? AND ts<? ORDER BY ts LIMIT ?",
            (device, start, start+_HOUR, _LIMIT+1)).fetchall()
    if len(rates) > _LIMIT or len(checks) > _LIMIT:
        raise ReviewError("Saved observation limit exceeded; comparison unavailable (not a complete result).")
    rows = []
    for b in range(6):
        lo = start + b*_BUCKET
        hi = lo + _BUCKET
        r = [x for x in rates if lo <= x["ts"] < hi]
        c = [x for x in checks if lo <= x["ts"] < hi]
        counts = Counter((_label(x["kind"]), _label(x["status"])) for x in c)
        rows.append({"start": _clock(lo), "end": _clock(hi), "rate_count": len(r),
                     "in": _rate([x["in_bps"] for x in r], len(r)),
                     "out": _rate([x["out_bps"] for x in r], len(r)),
                     "rate_span": f'{_clock(r[0]["ts"])} – {_clock(r[-1]["ts"])}' if r else "Unknown",
                     "health_count": len(c),
                     "health_span": f'{_clock(c[0]["ts"])} – {_clock(c[-1]["ts"])}' if c else "Unknown",
                     "states": "; ".join(f"{k}/{s}: {n}" for (k,s),n in sorted(counts.items())) or "Unknown"})
    return rows


def link(device):
    url = "/device-history?" + urllib.parse.urlencode({"name":device, "kind":"traffic_health"})
    return f'<a class="btn ghost" href="{esc(url)}">Compare saved interface traffic and health</a>'


def render(handler, device, q, *, now=None):
    now = time.time() if now is None else now
    default = datetime.fromtimestamp(math.floor(now/_HOUR)*_HOUR-_HOUR, _ZONE).strftime("%Y-%m-%dT%H:%M")
    ix = q.get("ifindex", [])
    hours = q.get("hour", [])
    ifindex = ix[0] if len(ix)==1 else ""
    hour = hours[0] if len(hours)==1 else default
    back = "/device-history?" + urllib.parse.urlencode({"name":device})
    body = (f'<p><a href="{esc(back)}">Back to daily history</a></p><div class="panel">'
            '<h2>Saved interface traffic and service health · same-hour review</h2>'
            '<p>Local SQLite detail only, for the selected saved device name and ifIndex. '
            'Choose a completed hour in UTC+8. Ten-minute bins compare peak saved rate samples '
            'and device-wide saved service state counts, not simultaneous measurements or measured downtime. '
            'Missing observations are Unknown, not zero or healthy. Counts are not SLA coverage. '
            'Names and ifIndex do not establish historical physical identity. '
            'No exporter-to-interface attribution, source/destination drill-down, Site or external History data, '
            'causation, or live health claim.</p>'
            '<form method="get" action="/device-history" class="row">'
            f'<input type="hidden" name="name" value="{esc(device)}"><input type="hidden" name="kind" value="traffic_health">'
            f'<label>Saved ifIndex <input name="ifindex" required maxlength="10" value="{esc(ifindex[:10])}"></label>'
            f'<label>Hour (UTC+8) <input type="datetime-local" name="hour" required step="3600" value="{esc(hour[:16])}"></label>'
            '<button>Compare saved observations</button></form>')
    if not ix and not hours:
        return body + '<p>Select an interface and hour to read saved observations.</p></div>'
    try:
        if len(ix)!=1 or len(hours)!=1:
            raise ReviewError("Select exactly one ifIndex and hour.")
        rows = compare(handler.manager, device, ifindex, hour, now=now)
    except ReviewError as exc:
        return body + f'<p class="err">{esc(exc)}</p></div>'
    except Exception:
        return body + '<p class="err">Saved local observations could not be read; comparison unavailable.</p></div>'
    keys = ("start","end","rate_count","in","out","rate_span","health_count","states","health_span")
    return (body + f'<p>Selected hour: {esc(hour)} (UTC+8) · ifIndex {esc(ifindex)}</p>'
            '<div class="table-wrap"><table><tr><th>From</th><th>Before</th><th>Rate rows</th>'
            '<th>Peak in bps</th><th>Peak out bps</th><th>Rate observed span</th>'
            '<th>Service rows</th><th>Saved kind/state counts</th><th>Service observed span</th></tr>'
            + ''.join('<tr>'+''.join('<td>'+esc(row[k])+'</td>' for k in keys)+'</tr>' for row in rows)
            + '</table></div></div>')
