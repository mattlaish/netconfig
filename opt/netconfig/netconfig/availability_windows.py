"""Bounded day interval evidence and explicit UTC+8 weekday reporting.
Legacy daily totals cannot be split across business hours. Missing interval
snapshots remain Unknown, without modifying the existing all-day SLA.
"""
import math
from datetime import datetime, timezone, timedelta
from .availability_reports import _number

STATES = ('UP', 'DOWN', 'UNKNOWN', 'PAUSED')
MAX_INTERVALS = 1024
ZONE = timezone(timedelta(hours=8))


def freeze(intervals, start, end, seconds):
    if len(intervals) > MAX_INTERVALS:
        return None
    return validate([[x['start'], x['end'], x['state']] for x in intervals], start, end, seconds)


def validate(intervals, start, end, seconds):
    if intervals is None:
        return None
    if not isinstance(intervals, list) or not 1 <= len(intervals) <= MAX_INTERVALS:
        raise ValueError('Invalid archived availability intervals.')
    cursor = start
    totals = dict.fromkeys(STATES, 0.)
    for row in intervals:
        if (not isinstance(row, list) or len(row) != 3 or not _number(row[0]) or
                not _number(row[1]) or row[0] != cursor or not row[0] < row[1] <= end or
                row[2] not in STATES):
            raise ValueError('Invalid archived availability interval.')
        totals[row[2]] += row[1]-row[0]
        cursor = row[1]
    if cursor != end or any(not math.isclose(totals[s], seconds[s], abs_tol=1e-5, rel_tol=0) for s in STATES):
        raise ValueError('Archived intervals disagree with daily totals.')
    return intervals


def business_minutes(opening, closing):
    """Validate the shared current UTC+8 weekday report hours."""
    def minutes(value):
        if not isinstance(value, str) or len(value) != 5 or value[2] != ':' or not (value[:2]+value[3:]).isascii() or not (value[:2]+value[3:]).isdigit():
            raise ValueError('Use HH:MM for business hours.')
        h,m = int(value[:2]),int(value[3:])
        if h > 23 or m > 59:
            raise ValueError('Invalid business hours.')
        return h*60+m
    a,b=minutes(opening),minutes(closing)
    if a>=b:
        raise ValueError('Business closing must be later than opening on the same day.')
    return a,b


def business_report(result, opening, closing):
    """Current, user-selected Monday–Friday UTC+8 hours; no holiday policy."""
    a,b=business_minutes(opening,closing)
    totals=dict.fromkeys(STATES,0.); missing=0; period=0.
    for day in result['daily']:
        if datetime.fromtimestamp(day['day'],ZONE).weekday()>=5:
            continue
        left=day['day']+a*60; right=min(day['end'],day['day']+b*60)
        if right<=left:
            continue
        period+=right-left
        rows=validate(day.get('state_intervals'),day['day'],day['end'],day['seconds'])
        if rows is None:
            totals['UNKNOWN']+=right-left;missing+=1;continue
        for x,y,state in rows:
            totals[state]+=max(0,min(right,y)-max(left,x))
    known=totals['UP']+totals['DOWN'];eligible=period-totals['PAUSED']
    return {'opening':opening,'closing':closing,'seconds':totals,'period_seconds':period,
            'availability':100*totals['UP']/known if known else None,
            'coverage':100*known/eligible if eligible>0 else None,'missing_interval_days':missing}


def down_intervals(result):
    """List actual observed agreeing Down spans; never infer from totals.

    Do not stitch across missing interval evidence. Boundaries are incomplete,
    even when contiguous spans cross archived days.
    """
    out=[]; missing=0
    for day in result['daily']:
        rows=validate(day.get('state_intervals'),day['day'],day['end'],day['seconds'])
        if rows is None:
            missing+=1;continue
        for a,b,s in rows:
            if s!='DOWN':
                continue
            if out and out[-1]['end']==a:
                out[-1]['end']=b
                out[-1]['seconds']=b-out[-1]['start']
            else:
                out.append({'start':a,'end':b,'seconds':b-a,'incomplete':True})
    return {'intervals':out,'missing_interval_days':missing}
