"""Controller-created lifecycle receipts retained with raw history.
Never a deletion, resurrection, topology, or permanent identity authority.
"""
import json
import math
import time
from . import site04_disappearance as d

COLUMN = 'resource_ledger'
MAX_EVENTS = 1024  # <=512 prior plus <=512 current normalized rows
MAX_BYTES = 512 * 1024
LOOKBACK = 128
LOOKBACK_BYTES = 2 * 1024 * 1024


def column_present(conn):
    if getattr(conn, 'dialect', 'sqlite') == 'postgres':
        return bool(conn.execute("SELECT 1 FROM information_schema.columns WHERE table_schema=current_schema() AND table_name='site_snmp_history' AND column_name='resource_ledger'").fetchone())
    return any(r['name'] == COLUMN for r in conn.execute('PRAGMA table_info(site_snmp_history)'))


def ensure_schema(conn):
    # Same guarded/backup/retention table; never backfill assumed keys.
    if not column_present(conn):
        conn.execute("ALTER TABLE site_snmp_history ADD COLUMN resource_ledger TEXT NOT NULL DEFAULT ''")


def key(category, row):
    return tuple(row[k] for k in (('ifindex', 'ip') if category == 'ip_neighbors' else ('fdb_id', 'mac')))


def mapping(category, row):
    fields = ('ifindex','ip','mac','source','address_family','neighbor_type','state') if category == 'ip_neighbors' else ('fdb_id','mac','ifindex','bridge_port','source','status','vlan_id')
    return {k: row[k] for k in fields}


def read(encoded, category, *, disposition=None, seq=None, observed_at=None):
    """Display/re-observation only; malformed legacy data grants no claim."""
    if category not in d.CATEGORIES or not isinstance(encoded,str) or not encoded or len(encoded)>MAX_BYTES:
        return None
    try:
        value=json.loads(encoded)
        if set(value)!={'version','identity','uptime_after','events'} or type(value['version']) is not int or value['version']!=1:
            return None
        # Reuse the exact engine/bridge identity syntax validator via an
        # anchor-only report, without granting any new admission authority.
        d.validate_report(category,dict(target=category,status='observed',positive_only=True,
            resource_authority=dict(identity=value['identity'],uptime_before=value['uptime_after'],uptime_after=value['uptime_after'],scopes=[])))
        events=value['events']
        if not isinstance(events,list) or not 0 < len(events)<=MAX_EVENTS:
            return None
        for event in events:
            if not isinstance(event,dict) or set(event)!={'event','reason','prior_seq','prior_observed_at','mapping'}:
                return None
            if (type(event['prior_seq']) is not int or not 0<event['prior_seq']<2**63
                    or type(event['prior_observed_at']) not in (int,float) or not math.isfinite(event['prior_observed_at'])
                    or not 0<=event['prior_observed_at']<253402300799
                    or seq is not None and event['prior_seq']>=seq
                    or observed_at is not None and event['prior_observed_at']>=observed_at):
                return None
            if event['event']=='removed':
                if event['reason'] not in ({'ip_invalid'} if category=='ip_neighbors' else {'fdb_invalid','fdb_dynamic_zero'}):
                    return None
            elif event['event']=='reobserved':
                if event['reason'] not in {'same_mapping','changed_mapping'}:
                    return None
            else:
                return None
            m=event['mapping']
            if not isinstance(m,dict) or mapping(category,m)!=m or not all(isinstance(v,str) and len(v)<=1024 for v in m.values()):
                return None
            if m['source'] != ('ipNetToPhysicalTable' if category=='ip_neighbors' else 'Q-BRIDGE-MIB'):
                return None
            d.positive.validate_rows(category,[m])
            if event['event']=='removed' and (m.get('neighbor_type')!='dynamic' if category=='ip_neighbors' else m.get('status')!='learned'):
                return None
        if len({(event['event'],key(category,event['mapping'])) for event in events})!=len(events):
            return None
        if disposition is not None and (disposition not in {'live','scoped_disappearance'} or
                any(e['event']=='removed' for e in events)!=(disposition=='scoped_disappearance')):
            return None
        return value
    except (ValueError,TypeError,KeyError,AttributeError,OverflowError,RecursionError):
        return None


def _reobservations(conn,raw,result,report):
    category=raw['category']
    if result['status']!='observed' or result.get('positive_only') is not True:
        return []
    from .site_snmp_controller import ARCHIVE_SECONDS
    candidates={key(category,r):mapping(category,r) for r in result['evidence']
                if r['source']==('ipNetToPhysicalTable' if category=='ip_neighbors' else 'Q-BRIDGE-MIB')}
    if not candidates:
        return []
    rows=conn.execute("WITH recent AS (SELECT seq,observed_at,disposition,resource_ledger FROM site_snmp_history WHERE site=? AND generation=? AND instance=? AND device=? AND category=? AND job_key=? AND observed_at>=? AND observed_at<? AND resource_ledger<>'' AND disposition IN ('live','scoped_disappearance') ORDER BY observed_at DESC,seq DESC LIMIT ?), bounded AS (SELECT *,SUM(LENGTH(resource_ledger)) OVER (ORDER BY observed_at DESC,seq DESC ROWS UNBOUNDED PRECEDING) AS total_bytes FROM recent) SELECT seq,observed_at,disposition,resource_ledger FROM bounded WHERE total_bytes<=? ORDER BY observed_at DESC,seq DESC",
                      (raw['site'],raw['generation'],raw['instance'],raw['device'],category,raw['job_key'],time.time()-ARCHIVE_SECONDS,raw['observed_at'],LOOKBACK,LOOKBACK_BYTES)).fetchall()
    events=[]
    for prior in rows:
        ledger=read(prior['resource_ledger'],category,disposition=prior['disposition'],seq=prior['seq'],observed_at=prior['observed_at'])
        if not ledger or ledger['identity']!=report['identity'] or ledger['uptime_after']>report['uptime_before']:
            break
        for event in ledger['events']:
            k=key(category,event['mapping'])
            current=candidates.pop(k,None)
            if current is not None and event['event']=='removed':
                events.append(dict(event='reobserved',reason='same_mapping' if current==event['mapping'] else 'changed_mapping',
                                   prior_seq=prior['seq'],prior_observed_at=prior['observed_at'],mapping=current))
        if not candidates:
            break
    return events


def build(conn,raw,result,removed):
    """After successful canonical writes, before archival in same transaction."""
    if raw['category'] not in d.CATEGORIES or d.FIELD not in result:
        if removed:
            raise RuntimeError('Missing authority for lifecycle receipt')
        return ''
    report=d.validate_report(raw['category'],result)
    events=[dict(event='removed',reason=r['reason'],prior_seq=r['prior_seq'],prior_observed_at=r['ts'],mapping=mapping(raw['category'],r)) for r in removed]
    events.extend(_reobservations(conn,raw,result,report))
    if not events:
        return ''
    encoded=json.dumps(dict(version=1,identity=report['identity'],uptime_after=report['uptime_after'],events=events),sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)
    if not read(encoded,raw['category'],disposition='scoped_disappearance' if removed else 'live',seq=raw['seq'],observed_at=raw['observed_at']):
        raise RuntimeError('Resource lifecycle receipt exceeds bounds or is invalid; roll back')
    return encoded
