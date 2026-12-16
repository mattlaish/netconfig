"""Explicit Site report calendar, independent of historical policy authority.

A holiday suppresses the entire local date, including overnight carry-in.
A make-up date opens a normal shift even on a nonworking weekday. Overnight
shifts are anchored to their start date. Ambiguous or nonexistent local shift
boundaries refuse rather than silently select a DST interpretation.
"""
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
import re

MAX_EXCEPTIONS = 64
DEFAULT_ZONE = "Asia/Taipei"
DEFAULT_WEEKDAYS = "1,2,3,4,5"


def _days(raw):
    if not isinstance(raw, str) or len(raw) > MAX_EXCEPTIONS * 11:
        raise ValueError("Invalid calendar date list.")
    values = raw.split(",") if raw else []
    if len(values) > MAX_EXCEPTIONS:
        raise ValueError("Too many calendar exceptions.")
    out = set()
    for value in values:
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
            raise ValueError("Use YYYY-MM-DD dates, separated by commas.")
        try:
            d = date.fromisoformat(value)
        except ValueError as exc:
            raise ValueError("Invalid calendar date.") from exc
        if d in out:
            raise ValueError("Duplicate calendar date.")
        out.add(d)
    return out


def _minutes(raw):
    if not isinstance(raw, str) or not re.fullmatch(r"[0-9]{2}:[0-9]{2}", raw):
        raise ValueError("Use HH:MM for business hours.")
    h, m = map(int, raw.split(":"))
    if h >= 24 or m >= 60:
        raise ValueError("Invalid business hours.")
    return h * 60 + m


def _boundary(day, minute, zone):
    naive = datetime.combine(day, time()) + timedelta(minutes=minute)
    stamps = set()
    for fold in (0, 1):
        candidate = naive.replace(tzinfo=zone, fold=fold)
        stamp = candidate.timestamp()
        if datetime.fromtimestamp(stamp, zone).replace(tzinfo=None) == naive:
            stamps.add(stamp)
    if len(stamps) != 1:
        raise ValueError("Ambiguous or nonexistent calendar boundary; choose another shift.")
    return stamps.pop()


def windows(start, end, opening, closing, *, weekdays=DEFAULT_WEEKDAYS,
            holidays="", makeup="", zone=DEFAULT_ZONE, overnight=False):
    from .availability_reports import _number
    if not all(_number(x) for x in (start, end)) or not 0 <= start < end or end-start > 31*86400:
        raise ValueError("Invalid business report period.")
    if not isinstance(weekdays, str) or not re.fullmatch(r"[1-7](,[1-7]){0,6}", weekdays):
        raise ValueError("Use weekday numbers 1–7, separated by commas.")
    days = weekdays.split(",")
    if len(set(days)) != len(days):
        raise ValueError("Duplicate calendar weekday.")
    selected = set(map(int, days))
    closed, extra = _days(holidays), _days(makeup)
    if closed & extra:
        raise ValueError("A date cannot be both a holiday and a make-up day.")
    if not isinstance(zone, str) or len(zone) > 80 or not re.fullmatch(r"[A-Za-z0-9_+-]+(?:/[A-Za-z0-9_+-]+)*", zone):
        raise ValueError("Invalid calendar time zone.")
    try:
        tz = ZoneInfo(zone)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ValueError("Unknown calendar time zone.") from exc
    a, b = _minutes(opening), _minutes(closing)
    if type(overnight) is not bool or a == b or (b < a) != overnight:
        raise ValueError("Overnight must be selected exactly when closing is earlier than opening.")
    first = datetime.fromtimestamp(start, tz).date()
    last = datetime.fromtimestamp(end, tz).date()
    cursor = first
    spans = []
    while cursor <= last:
        if cursor not in closed:
            previous = cursor - timedelta(days=1)
            work_today = cursor in extra or cursor.isoweekday() in selected
            work_previous = previous not in closed and (previous in extra or previous.isoweekday() in selected)
            shifts = []
            if work_today:
                shifts.append((a, 1440 if overnight else b))
            if overnight and work_previous and b:
                shifts.append((0, b))
            for left, right in shifts:
                lo, hi = max(start, _boundary(cursor, left, tz)), min(end, _boundary(cursor, right, tz))
                if lo < hi:
                    spans.append((lo, hi))
        cursor += timedelta(days=1)
    merged = []
    for lo, hi in sorted(spans):
        if merged and lo <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], hi))
        else:
            merged.append((lo, hi))
    return merged


def clip(spans, calendar):
    """Intersect already disjoint state intervals with disjoint calendar windows."""
    result = []
    i = 0
    for start, end, state in spans:
        while i < len(calendar) and calendar[i][1] <= start:
            i += 1
        j = i
        while j < len(calendar) and calendar[j][0] < end:
            a, b = max(start, calendar[j][0]), min(end, calendar[j][1])
            if a < b:
                result.append((a, b, state))
            j += 1
    return result
