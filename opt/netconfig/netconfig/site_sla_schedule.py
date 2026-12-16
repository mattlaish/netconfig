"""Opt-in, bounded local daily or weekly Site SLA exports, using existing report authority.

Store only the latest export, with retention bounded by its earliest day.
No SMTP, external destination, backfill, or new monitoring authority.
"""
import hashlib
import re
import time

from . import site_sla_contracts as contracts, site_sla_export as export
from .history_rollup import day_start, summary_since
from .site_snmp_controller import write_transaction
from .topology_snapshot import snapshot
from .r8_hold import require_unheld
from .optional_features import enabled

DAY=86400
MAX_SCHEDULES=16
MAX_PER_TICK=2
# -1 retains the existing daily cadence. 0–6 = Monday–Sunday in fixed UTC+8.
DAILY=-1
WEEKDAYS=("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def _weekday(day):
    return (int((day+28800)//DAY)+3)%7


def _valid_weekday(value):
    return type(value) is int and DAILY<=value<=6


def _eligible(day, weekday):
    return _valid_weekday(weekday) and (weekday==DAILY or _weekday(day)==weekday)


def cadence_label(weekday):
    if not _valid_weekday(weekday):
        return "Invalid cadence — not eligible"
    return "Daily" if weekday==DAILY else "Weekly — "+WEEKDAYS[weekday]


def _site(site):
    if not isinstance(site,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,64}',site):
        raise ValueError('Choose an existing Site.')


def configure(manager,site,days,fmt,actor,*,now=None,weekday=None):
    contracts._ready(manager)
    _site(site)
    now=time.time() if now is None else now
    if type(days) is not int or not 1<=days<=29 or fmt not in export.FORMATS:
        raise ValueError('Choose 1–29 completed days and CSV, HTML or PDF.')
    if weekday is not None and not _valid_weekday(weekday):
        raise ValueError('Choose daily or a single weekday.')
    conn=manager.db.conn
    with write_transaction(conn):
        if not conn.execute('SELECT 1 FROM site_collectors WHERE site=?',(site,)).fetchone():
            raise ValueError('Choose an existing Site.')
        old=conn.execute('SELECT attempted_day,weekday FROM site_sla_report_schedules WHERE site=?',(site,)).fetchone()
        if weekday is None:
            if old and old['weekday']!=DAILY:
                raise ValueError('Review the existing weekly schedule and choose its cadence explicitly.')
            weekday=DAILY
        if old is None and conn.execute('SELECT COUNT(*) FROM site_sla_report_schedules').fetchone()[0]>=MAX_SCHEDULES:
            raise ValueError('Site report schedule budget reached.')
        # Changes start prospectively; never trigger an immediate replay.
        start=max(day_start(now)+DAY,(old['attempted_day']+DAY) if old and old['attempted_day'] is not None else 0)
        if weekday!=DAILY:
            start+=((weekday-_weekday(start))%7)*DAY
        conn.execute('DELETE FROM site_sla_report_schedules WHERE site=?',(site,))
        conn.execute('INSERT INTO site_sla_report_schedules(site,days,format,actor,start_day,status,weekday) VALUES(?,?,?,?,?,?,?)',
                     (site,days,fmt,str(actor)[:128],start,'SCHEDULED',weekday))
        manager.db.audit(actor,'site_sla_report_schedule_save',site,f'{days} completed days; {fmt}; start={start}; cadence={cadence_label(weekday)}')


def remove(manager,site,actor):
    contracts._ready(manager)
    _site(site)
    conn=manager.db.conn
    with write_transaction(conn):
        if not conn.execute('SELECT 1 FROM site_sla_report_schedules WHERE site=?',(site,)).fetchone():
            raise ValueError('No saved Site report schedule.')
        conn.execute('DELETE FROM site_sla_report_schedules WHERE site=?',(site,))
        manager.db.audit(actor,'site_sla_report_schedule_remove',site,'Schedule and latest export removed.')


def status(manager,site,*,now=None):
    contracts._ready(manager)
    _site(site)
    now=time.time() if now is None else now
    with snapshot(manager.db.conn) as conn:
        row=conn.execute('SELECT site,days,format,actor,start_day,attempted_day,status,generated_at,'
                         'report_start,report_end,expires_at,weekday FROM site_sla_report_schedules WHERE site=?',(site,)).fetchone()
        if not row:
            return None
        result=dict(row)
        result['available']=bool(_valid_weekday(row['weekday']) and row['status']=='GENERATED' and row['expires_at'] is not None and
                                 row['report_start'] is not None and row['report_start']>=summary_since(now)
                                 and row['generated_at'] is not None and now<row['expires_at'] and row['generated_at']<=now)
        return result


def download(manager,site,*,now=None):
    contracts._ready(manager)
    _site(site)
    now=time.time() if now is None else now
    with snapshot(manager.db.conn) as conn:
        s=status(manager,site,now=now)
        if not s or not s['available']:
            raise ValueError('No retained scheduled report available.')
        row=conn.execute('SELECT content,digest FROM site_sla_report_schedules WHERE site=?',(site,)).fetchone()
        body=row['content']
        if not isinstance(body,str) or len(body.encode('utf-8'))>export.MAX_BYTES or hashlib.sha256(body.encode('utf-8')).hexdigest()!=row['digest']:
            raise ValueError('Stored scheduled report integrity check failed.')
        fmt=s['format']
        if fmt not in export.FORMATS:
            raise ValueError('Invalid stored scheduled report format.')
        if fmt == 'pdf':
            if not body.isascii() or not body.startswith('%PDF-1.4\n') or not body.endswith('%%EOF\n'):
                raise ValueError('Stored scheduled PDF integrity check failed.')
            body = body.encode('ascii')
        return body,fmt


def run_due(manager,*,now=None,stop=None):
    """Called from the existing maintenance loop; one durable attempt per day.

    No missed-day backfill. All report input and publication use one local
    transaction; a failed calculation is recorded without a success artifact.
    """
    if stop is not None and stop.is_set():
        return []
    if getattr(manager.db.conn,'dialect','sqlite')!='sqlite':
        return []
    require_unheld()
    if not manager.scheduler_leader('site-sla-report'):
        return []
    now=time.time() if now is None else now
    today=day_start(now)
    conn=manager.db.conn
    # Expiry is bounded even when the optional reporting feature is disabled.
    with write_transaction(conn):
        conn.execute("UPDATE site_sla_report_schedules SET content=NULL,digest=NULL,status='EXPIRED' "
                     "WHERE status='GENERATED' AND (expires_at<=? OR report_start<?)",(now,summary_since(now)))
        if not enabled(manager,'site_collectors') or not enabled(manager,'availability_reports'):
            return []
        due=conn.execute('SELECT site FROM site_sla_report_schedules WHERE start_day<=? AND '
                         '(attempted_day IS NULL OR attempted_day<?) AND (weekday=-1 OR weekday=?) ORDER BY site LIMIT ?',
                         (today,today,_weekday(today),MAX_PER_TICK)).fetchall()
    completed=[]
    for item in due:
        if stop is not None and stop.is_set():
            break
        with write_transaction(conn):
            if stop is not None and stop.is_set():
                break
            site=item['site']
            row=conn.execute('SELECT * FROM site_sla_report_schedules WHERE site=?',(site,)).fetchone()
            if (not row or row['start_day']>today or not _eligible(today,row['weekday'])
                    or (row['attempted_day'] is not None and row['attempted_day']>=today)):
                continue
            if not enabled(manager,'site_collectors') or not enabled(manager,'availability_reports'):
                continue
            days,fmt=row['days'],row['format']
            try:
                if type(days) is not int or not 1<=days<=29 or fmt not in export.FORMATS:
                    raise ValueError('Invalid saved report schedule.')
                if not conn.execute('SELECT 1 FROM site_collectors WHERE site=?',(site,)).fetchone():
                    raise ValueError('Scheduled Site no longer exists.')
                start=today-days*DAY
                result=contracts.history(manager,site,start,today,now=now)
                body,_=export.render(site,result,format=fmt)
                if fmt == 'pdf':
                    # The bounded PDF writer emits only ASCII. Keep the existing TEXT column.
                    body=body.decode('ascii')
                digest=hashlib.sha256(body.encode('utf-8')).hexdigest()
            except ValueError:
                if stop is not None and stop.is_set():
                    break
                conn.execute("UPDATE site_sla_report_schedules SET attempted_day=?,status='FAILED',"
                             'generated_at=NULL,report_start=NULL,report_end=NULL,expires_at=NULL,content=NULL,digest=NULL WHERE site=?',
                             (today,site))
                manager.db.audit('scheduler','site_sla_report_failed',site,'Report unavailable or outside bounded evidence/export budget.')
                completed.append((site,'FAILED'))
            else:
                if stop is not None and stop.is_set():
                    break
                conn.execute("UPDATE site_sla_report_schedules SET attempted_day=?,status='GENERATED',"
                             'generated_at=?,report_start=?,report_end=?,expires_at=?,content=?,digest=? WHERE site=?',
                             (today,now,start,today,start+30*DAY,body,digest,site))
                manager.db.audit('scheduler','site_sla_report_generated',site,f'{fmt}; start={start}; end={today}; sha256={digest}')
                completed.append((site,'GENERATED'))
    return completed
