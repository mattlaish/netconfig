"""Prospective, paired Site read-only check admission hold.

SQLite or PostgreSQL. Existing Collector authentication (including its
pairing check) and R8 guards remain the authority. A receipt is a point observation of tracked workers, never a
physical stop attestation, a new credential or SLA exclusion.
"""
import hashlib
import json
import math
import re
import secrets
import time

from .restore_fence import pair_current
from .site_snmp_controller import write_transaction
from .topology_snapshot import snapshot
from .stop_checks import central
from .notification_pauses import DURATIONS

MAX_HISTORY=4096
LEASE=120


def _clock():
    now=time.time()
    if not isinstance(now,(int,float)) or not math.isfinite(now) or now<0:
        raise ValueError('Invalid Site hold clock.')
    return now


def _state(manager,site):
    return manager.db.conn.execute('SELECT * FROM site_collectors WHERE site=?',(site,)).fetchone()


def _current(manager,state):
    return bool(state and state['enabled'] and state['instance'] and
                pair_current(manager.paths.home,state['token_hash']))


def _active(conn,state,now):
    # A backwards wall-clock jump must not re-admit work before a hold start.
    if not state or not state['enabled'] or not state['instance']:
        return None
    rows=conn.execute('SELECT * FROM site_stop_holds WHERE site=? AND generation=? AND instance=? '
                      'AND cancelled_ts IS NULL AND end_ts>? ORDER BY start_ts DESC LIMIT 2',
                      (state['site'],state['generation'],state['instance'],now)).fetchall()
    if len(rows)>1:
        raise ValueError('Overlapping Site holds; refuse dispatch.')
    return dict(rows[0]) if rows else None


def _preview(manager,site,minutes,reason):
    if not central(manager):
        raise ValueError('Remote Site Stop-check requires SQLite or PostgreSQL storage.')
    if (type(minutes) is not int or minutes not in DURATIONS or not isinstance(reason,str)
            or not reason.strip() or len(reason)>500 or '\\x00' in reason):
        raise ValueError('Choose a quick duration and nonempty reason (max 500 characters).')
    state=_state(manager,site)
    if not _current(manager,state):
        raise ValueError('Choose an enabled, currently paired Site.')
    conn=manager.db.conn
    if _active(conn,state,_clock()):
        raise ValueError('Resume the active Site Stop-check before creating another.')
    checkpoint=conn.execute('SELECT revision,body FROM site_roster_checkpoints WHERE site=? ORDER BY revision DESC LIMIT 1',(site,)).fetchone()
    if not checkpoint:
        raise ValueError('Site roster checkpoint missing.')
    roster=json.loads(checkpoint['body'])
    if roster.get('generation')!=state['generation'] or roster.get('enabled') is not True:
        raise ValueError('Site roster checkpoint does not match current pairing.')
    obj={'site':site,'generation':state['generation'],'instance':state['instance'],
         'roster_revision':checkpoint['revision'],
         'members':[x['name'] for x in roster['members']],
         'minutes':minutes,'reason':reason.strip()}
    digest=hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    return obj,digest


def preview(manager,site,minutes,reason):
    with snapshot(manager.db.conn):
        return _preview(manager,site,minutes,reason)


def pause(manager,site,minutes,reason,review,actor):
    if not isinstance(review,str) or not re.fullmatch(r'[a-f0-9]{64}',review):
        raise ValueError('Review the paired Site scope first.')
    conn=manager.db.conn
    with write_transaction(conn):
        obj,digest=_preview(manager,site,minutes,reason)
        if not secrets.compare_digest(digest,review):
            raise ValueError('Reviewed Site scope changed; preview again.')
        if conn.execute('SELECT COUNT(*) AS n FROM site_stop_holds WHERE site=?',(site,)).fetchone()['n']>=MAX_HISTORY:
            raise ValueError('Site hold history budget reached; preserve existing evidence.')
        now=_clock();ident=secrets.token_hex(16)
        conn.execute('INSERT INTO site_stop_holds(id,site,generation,instance,start_ts,end_ts,reason,actor,review_digest) '
                     'VALUES(?,?,?,?,?,?,?,?,?)',(ident,site,obj['generation'],obj['instance'],now,now+minutes*60,obj['reason'],str(actor)[:128],digest))
        manager.db.audit(actor,'site_stop_check_request',site,json.dumps({**obj,'id':ident,'start':now,'end':now+minutes*60,'review':digest},sort_keys=True))
    return ident


def resume(manager,site,ident,actor):
    if not central(manager):
        raise ValueError('Remote Site Stop-check requires SQLite or PostgreSQL storage.')
    conn=manager.db.conn
    with write_transaction(conn):
        now=_clock();state=_state(manager,site)
        hold=_active(conn,state,now) if _current(manager,state) else None
        if not hold or hold['id']!=ident:
            raise ValueError('No matching active Site Stop-check for this pairing.')
        conn.execute('UPDATE site_stop_holds SET cancelled_ts=?,cancelled_by=? WHERE id=?',(now,str(actor)[:128],ident))
        manager.db.audit(actor,'site_stop_check_resume',site,ident)


def issue(manager,conn,state):
    """Inside existing authenticated assignment transaction; no jobs admitted."""
    if not central(manager):
        return None
    now=_clock()
    hold=_active(conn,state,now)
    if not hold:
        return None
    # Rotating one-use challenge binds a fresh observation to this dispatch.
    # On clock rollback, continue withholding jobs but do not issue new proof.
    if hold['issued_at'] is None or now>hold['issued_at']:
        challenge=secrets.token_hex(32)
        conn.execute('UPDATE site_stop_holds SET challenge=?,issued_at=? WHERE id=?',(challenge,now,hold['id']))
    else:
        challenge=hold['challenge']
    return {'id':hold['id'],'challenge':challenge}


def acknowledge(manager,state,receipt):
    """Authenticate in Sites.ingest first. Never accept a result-bearing ACK."""
    if (not central(manager) or not isinstance(receipt,dict) or set(receipt)!={'id','challenge'}
            or not isinstance(receipt['id'],str) or not re.fullmatch(r'[a-f0-9]{32}',receipt['id'])
            or not isinstance(receipt['challenge'],str) or not re.fullmatch(r'[a-f0-9]{64}',receipt['challenge'])):
        raise ValueError('Invalid paired Site stop receipt.')
    conn=manager.db.conn
    with write_transaction(conn):
        current=_state(manager,state['site']);now=_clock()
        if not _current(manager,current) or any(current[k]!=state[k] for k in ('generation','instance','token_hash')):
            raise PermissionError('Collector pairing changed.')
        hold=_active(conn,current,now)
        if (not hold or hold['id']!=receipt['id'] or not secrets.compare_digest(hold['challenge'],receipt['challenge'])
                or hold['issued_at'] is None or not hold['start_ts']<=hold['issued_at']<=now<hold['issued_at']+LEASE):
            raise ValueError('Stale or unissued Site stop receipt.')
        if hold['ack_challenge']!=receipt['challenge']:
            if conn.execute('SELECT COUNT(*) AS n FROM site_stop_receipts WHERE hold_id=?',(hold['id'],)).fetchone()['n']>=4096:
                raise ValueError('Site stop receipt budget reached; work remains withheld.')
            conn.execute('INSERT INTO site_stop_receipts(hold_id,challenge,issued_at,observed_at) VALUES(?,?,?,?)',
                         (hold['id'],receipt['challenge'],hold['issued_at'],now))
            conn.execute('UPDATE site_stop_holds SET ack_challenge=?,confirmed_at=?,first_confirmed_at=COALESCE(first_confirmed_at,?) WHERE id=?',
                         (receipt['challenge'],now,now,hold['id']))
            if hold['first_confirmed_at'] is None:
                manager.db.audit('site:'+state['site'],'site_stop_check_observed',state['site'],
                                 json.dumps({'id':hold['id'],'generation':state['generation'],'instance':state['instance'],'observed_at':now},sort_keys=True))
        return {'ack':current['last_seq'],'stop_check_ack':receipt}


def history(manager,site):
    if not central(manager):
        return []
    conn=manager.db.conn;now=_clock()
    state=_state(manager,site)
    rows=conn.execute('SELECT * FROM site_stop_holds WHERE site=? ORDER BY start_ts DESC LIMIT 20',(site,)).fetchall()
    result=[]
    for raw in rows:
        row=dict(raw)
        if row['cancelled_ts'] is not None:
            status='RESUMED'
        elif row['end_ts']<=now:
            status='EXPIRED'
        elif not _current(manager,state) or any(row[k]!=state[k] for k in ('generation','instance')):
            status='PAIRING_UNAVAILABLE'
        elif (row['confirmed_at'] is not None and row['ack_challenge']==row['challenge']
              and row['issued_at'] is not None and row['issued_at']<=row['confirmed_at']<=now<row['issued_at']+LEASE):
            status='DRAIN_REPORTED'
        else:
            status='WAITING_CONFIRMATION'
        count=conn.execute('SELECT COUNT(*) AS n FROM site_stop_receipts WHERE hold_id=?',(row['id'],)).fetchone()['n']
        result.append({k:v for k,v in row.items() if k not in ('challenge','ack_challenge')}|{'state':status,'receipt_count':count})
    return result

def sample_continuity(manager,site,source,observed_at):
    """No credit during a recorded hold; break pairs across its boundary.

    The raw observation is still retained by the existing ingest path.
    Return (held, marker); never alter a historic sample or its site scope.
    """
    if not central(manager):
        return False,''
    conn=manager.db.conn
    state=_state(manager,site)
    if not state or source!=f"site:{site}:{state['generation']}:{state['instance']}":
        return True,''
    row=conn.execute('SELECT id,start_ts,end_ts,cancelled_ts FROM site_stop_holds '
                     'WHERE site=? AND generation=? AND instance=? AND start_ts<=? '
                     'ORDER BY start_ts DESC,id LIMIT 1',
                     (site,state['generation'],state['instance'],observed_at)).fetchone()
    if not row:
        return False,''
    end=min(row['end_ts'],row['cancelled_ts']) if row['cancelled_ts'] is not None else row['end_ts']
    return observed_at<end,row['id']


def current_gate(manager, device, observed_at, now=None):
    """Read-only paired Site current-state gate, not a physical stop proof.

    Unconfirmed admission hold is Unknown; a current drain receipt is Paused.
    A resumed or expired hold requires a strictly newer observation. Callers
    must still validate their own adapter's source, membership and freshness.
    No history, alert, lease or SLA denominator is mutated.
    """
    if not central(manager):
        return None
    from .site_snmp_controller import table_present
    conn = manager.db.conn
    if not table_present(conn, 'site_stop_holds') or not table_present(conn, 'site_device_assignments'):
        return None
    now = _clock() if now is None else now
    if type(now) not in (float, int) or not math.isfinite(now) or now < 0:
        raise ValueError('Invalid Site hold clock.')
    row = conn.execute('SELECT s.* FROM site_collectors s JOIN site_device_assignments a '
                       'ON a.site=s.site WHERE a.device=?', (device,)).fetchone()
    if not row:
        return None
    hold = _active(conn, row, now)
    if hold:
        confirmed = (_current(manager, row) and hold['start_ts'] <= now
                     and hold['confirmed_at'] is not None and hold['issued_at'] is not None
                     and hold['ack_challenge'] == hold['challenge']
                     and hold['start_ts'] <= hold['issued_at'] <= hold['confirmed_at'] <= now
                     < hold['issued_at'] + LEASE
                     and 0 <= now-float(row['heartbeat'] or 0) <= LEASE)
        return {'state': 'paused' if confirmed else 'unknown', 'hold': hold['id'],
                'reason': 'Paired Site drain reported (not physical stop proof)' if confirmed
                else 'Site Stop-check awaiting current drain confirmation'}
    # Scope is the exact current pairing; do not transfer holds to replacements.
    prior = conn.execute('SELECT id,start_ts,end_ts,cancelled_ts FROM site_stop_holds '
                         'WHERE site=? AND generation=? AND instance=? AND start_ts<=? '
                         'ORDER BY start_ts DESC,id LIMIT 1',
                         (row['site'],row['generation'],row['instance'],now)).fetchone()
    if prior:
        end = min(prior['end_ts'],prior['cancelled_ts']) if prior['cancelled_ts'] is not None else prior['end_ts']
        if type(observed_at) not in (int,float) or not math.isfinite(observed_at) or observed_at <= end:
            return {'state': 'unknown', 'hold': prior['id'], 'recovery_after': end,
                    'reason': 'Awaiting fresh post-Site-hold observation'}
    return None
