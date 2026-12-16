"""Reviewed, bounded manual IPv4 discovery using the existing ICMP adapter.

No automatic enrollment, credentials, DNS, SNMP write, Site assignment, or
canonical Sensor changes. Saved ARP/identity hints are evidence, not ownership.
"""
from __future__ import annotations

import ipaddress
import hashlib
import json
import time
import uuid
import threading
from .optional_features import require
from .site_snmp_controller import write_transaction
from . import icmp

MAX_HOSTS = 16
MAX_SCOPE_ADDRESSES = 32
MAX_RUNS = 100
MIN_START_GAP = .25
RUN_SECONDS = 60
_SCAN_LOCK = threading.Lock()


def _net(value):
    try:
        net = ipaddress.ip_network(str(value).strip(), strict=True)
    except ValueError as exc:
        raise ValueError('Use exact literal IPv4 addresses or canonical CIDRs; no hostnames.') from exc
    if net.version != 4 or net.num_addresses>MAX_SCOPE_ADDRESSES:
        raise ValueError('Each approved scope is IPv4 with at most 32 addresses.')
    return net


def plan(scopes, excludes):
    if len(scopes)>16 or len(excludes)>16 or not scopes:
        raise ValueError('Provide 1–16 approved scopes and at most 16 exclusions.')
    nets = [_net(s) for s in scopes]
    # Exclusions may be broader than an included prefix; never expand them.
    try:
        omitted = [ipaddress.IPv4Network(str(x).strip(),strict=True) for x in excludes]
    except ValueError as exc:
        raise ValueError('Exclusions must be exact literal IPv4 addresses or canonical CIDRs.') from exc
    hosts=set()
    for net in nets:
        for ip in net.hosts():
            if any(ip in n for n in omitted):
                continue
            if ip.is_multicast or ip.is_unspecified or ip.is_loopback or ip.is_link_local or ip.is_reserved or str(ip)=='255.255.255.255':
                raise ValueError('Discovery supports ordinary unicast destinations only.')
            hosts.add(ip)
    if not 1<=len(hosts)<=MAX_HOSTS:
        raise ValueError('Approved discovery must contain 1–16 unique hosts after exclusions.')
    return {'scopes':sorted(set(map(str,nets))), 'excludes':sorted(set(map(str,omitted))),
            'hosts':[str(ip) for ip in sorted(hosts)], 'packets':1, 'timeout_ms':500,
            'min_start_gap_seconds':MIN_START_GAP, 'parallelism':1}


def _features(manager):
    from .r8_hold import require_unheld
    require_unheld()
    require(manager,'discovery_enrollment')
    require(manager,'icmp_checks')


def _managed(manager, host):
    # Literal address equality; do not resolve arbitrary inventory DNS names.
    out=[]
    for d in manager.inv.all():
        try:
            equal=str(ipaddress.ip_address(d['host']))==host
        except ValueError:
            equal=False
        if equal:
            out.append(d['name'])
    return sorted(out)


def _hints(manager, host, now):
    from .topology_snapshot import snapshot
    max_age=max(60,min(3600,3*int(manager.settings.get('snmp_poll_interval') or 300)))
    with snapshot(manager.db.conn):
        # Preserve multiple positive ARP witnesses instead of collapsing a
        # conflicting address into the newest one.
        rows=manager.db.conn.execute('SELECT device,ip,mac,ifindex,ts FROM arp_entries WHERE ip=? ORDER BY ts DESC LIMIT 65',(host,)).fetchall()
        if len(rows)>64:
            return {'arp':[], 'conflict':True, 'hints_truncated':True}
        rows=manager.current_evidence([dict(r) for r in rows],'ip_neighbors')
        from .historical_topology import valid_mac
        arp=[]
        for r in rows:
            mac=valid_mac(r.get('mac'))
            if mac and isinstance(r.get('ts'),(int,float)) and 0<=now-r['ts']<=max_age:
                arp.append({'device':r['device'],'mac':mac,'ifindex':r['ifindex'],'ts':r['ts']})
        macs={r['mac'] for r in arp}
        # Existing identity hints only; not a guessed vendor for an unknown IP.
        names=_managed(manager,host)
        profiles=[]
        for name in names:
            facts=manager.inv.get_facts(name) or {}
            ts=facts.get('last_polled')
            if not isinstance(ts,(int,float)) or not 0<=now-ts<=max_age:
                continue
            current=manager.current_evidence([dict(facts,device=name,ts=ts)],'system')
            if not current:
                continue
            oid=str(facts.get('sysobjectid') or '')
            profile=manager.vendor_profiles.match(oid)
            profiles.append({'device':name,'sysobjectid':oid,'profile':profile.id if profile else None})
        # Correlate only already-collected authoritative chassis evidence. An
        # ARP-to-chassis match is a duplicate/alias review hint, never a new
        # managed identity or an automatic merge. No device access occurs here.
        matches=[]
        if macs:
            identities=manager.db.conn.execute('SELECT * FROM topology_device_identity ORDER BY device LIMIT 2001').fetchall()
            if len(identities)>2000:
                return {'arp':arp,'conflict':True,'hints_truncated':True,'profiles':profiles,'managed_identity_matches':[]}
            for identity in manager.current_evidence([dict(r) for r in identities],'identity'):
                ts=identity.get('ts')
                mac=valid_mac(identity.get('chassis_mac'))
                if (mac not in macs or not isinstance(ts,(int,float)) or not 0<=now-ts<=max_age
                        or not manager.inv.get(identity['device'])):
                    continue
                matches.append({'device':identity['device'],'chassis_mac':mac,'observed_at':ts,
                                'chassis_serial':str(identity.get('chassis_serial') or '')[:128],
                                'chassis_model':str(identity.get('chassis_model') or '')[:128]})
        alias_conflict=any(r['device'] not in names for r in matches)
        return {'arp':arp,'conflict':len(macs)>1 or len(names)>1 or alias_conflict,
                'hints_truncated':False,'profiles':profiles,'managed_identity_matches':matches}


def scan(manager, approved, actor):
    """Reserve one bounded scan; release DB lock before every actual probe."""
    _features(manager)
    fresh=plan(approved['scopes'],approved['excludes'])
    if fresh!=approved:
        raise ValueError('Approved discovery scope changed; preview again.')
    if not _SCAN_LOCK.acquire(blocking=False):
        raise ValueError('A discovery is already running on this controller.')
    conn=manager.db.conn
    ident=uuid.uuid4().hex
    created=time.time()
    try:
        with write_transaction(conn):
            _features(manager)
            if conn.execute("SELECT 1 FROM manual_discovery_runs WHERE state='RUNNING' AND created>?",(created-RUN_SECONDS,)).fetchone():
                raise ValueError('A discovery is already running; review its result first.')
            if conn.execute('SELECT COUNT(*) AS n FROM manual_discovery_runs').fetchone()['n']>=MAX_RUNS:
                raise ValueError('Discovery evidence budget reached; retain and review previous runs.')
            conn.execute("UPDATE manual_discovery_runs SET state='INTERRUPTED',completed=? WHERE state='RUNNING'",(created,))
            conn.execute("INSERT INTO manual_discovery_runs(id,created,state,actor,plan_json) VALUES(?,?,'RUNNING',?,?)",
                         (ident,created,str(actor)[:128],json.dumps(fresh,sort_keys=True)))
            manager.db.audit(actor,'manual_discovery_start',ident,f"hosts={len(fresh['hosts'])};one packet;sequential")
        results=[]
        deadline=time.monotonic()+RUN_SECONDS-5
        last=None
        try:
            for host in fresh['hosts']:
                _features(manager)
                if time.monotonic()>=deadline or time.time()-created>=RUN_SECONDS-5:
                    raise RuntimeError('Discovery deadline exceeded.')
                current=conn.execute("SELECT state FROM manual_discovery_runs WHERE id=?",(ident,)).fetchone()
                if not current or current['state']!='RUNNING':
                    raise RuntimeError('Discovery claim no longer current.')
                known=_managed(manager,host)
                if known:
                    state='ALREADY_MANAGED'
                else:
                    if last is not None:
                        time.sleep(max(0,MIN_START_GAP-(time.monotonic()-last)))
                    _features(manager)
                    last=time.monotonic()
                    result=icmp.check(host,count=1,timeout_limit=1,timeout_ms=500)
                    try:
                        icmp.validate_result(result,{'packets':1})
                        state={'up':'RESPONDED','down':'NO_ICMP_REPLY','unknown':'UNKNOWN'}[result['status']]
                    except (KeyError,ValueError,TypeError):
                        state='UNKNOWN'
                now=time.time()
                result={'host':host,'state':state,'managed':known,'observed_at':now,'hints':_hints(manager,host,now)}
                results.append(result)
                with write_transaction(conn):
                    if not conn.execute("UPDATE manual_discovery_runs SET results_json=? WHERE id=? AND state='RUNNING'",(json.dumps(results,sort_keys=True),ident)).rowcount:
                        raise RuntimeError('Discovery claim lost.')
            state='PENDING_REVIEW'
        except Exception:
            state='INTERRUPTED'
        with write_transaction(conn):
            conn.execute("UPDATE manual_discovery_runs SET state=?,completed=? WHERE id=? AND state='RUNNING'",(state,time.time(),ident))
            manager.db.audit(actor,'manual_discovery_finish',ident,f"state={state};observations={len(results)}")
        return ident
    finally:
        _SCAN_LOCK.release()


def runs(manager):
    require(manager,'discovery_enrollment')
    return [dict(r,plan=json.loads(r['plan_json']),results=json.loads(r['results_json'])) for r in manager.db.conn.execute(
        'SELECT * FROM manual_discovery_runs ORDER BY created DESC LIMIT 100').fetchall()]


def review(manager, ident, actor):
    require(manager,'discovery_enrollment')
    with write_transaction(manager.db.conn):
        cur=manager.db.conn.execute("UPDATE manual_discovery_runs SET state='REVIEWED' WHERE id=? AND state='PENDING_REVIEW'",(ident,))
        if not cur.rowcount:
            raise ValueError('Discovery run is not pending review.')
        manager.db.audit(actor,'manual_discovery_review',ident,'Reviewed; no inventory mutation.')


def dismiss(manager, ident, reason, actor):
    """Reject a run for enrollment without destroying its original evidence."""
    require(manager,'discovery_enrollment')
    if not isinstance(reason,str) or not reason.strip() or len(reason)>512 or any(ord(c)<32 for c in reason):
        raise ValueError('Enter a dismissal reason up to 512 characters.')
    with write_transaction(manager.db.conn):
        cur=manager.db.conn.execute("UPDATE manual_discovery_runs SET state='DISMISSED' WHERE id=? AND state IN ('PENDING_REVIEW','REVIEWED')",(ident,))
        if not cur.rowcount:
            raise ValueError('Only a pending or reviewed discovery can be dismissed.')
        manager.db.audit(actor,'manual_discovery_dismiss',ident,reason.strip())


def validate_template_rows(manager, ident, rows):
    """Only reviewed, fresh, positive unconflicted candidates; recheck at apply."""
    _features(manager)
    row=manager.db.conn.execute("SELECT * FROM manual_discovery_runs WHERE id=? AND state='REVIEWED'",(ident,)).fetchone()
    now=time.time()
    if not row or not row['completed'] or not 0<=now-row['completed']<=600:
        raise ValueError('Review a completed discovery from the last ten minutes.')
    results=json.loads(row['results_json'])
    eligible={r['host']:r for r in results
              if r['state']!='ALREADY_MANAGED' and not r['hints']['conflict'] and not r['hints']['hints_truncated']
              and 0<=now-r['observed_at']<=600 and (r['state']=='RESPONDED' or r['hints']['arp'])}
    for item in rows:
        host=item['values']['host']
        old=eligible.get(host)
        if not old or _managed(manager,host):
            raise ValueError('Enrollment includes an unreviewed, expired, conflicting or already managed address.')
        current=_hints(manager,host,now)
        previous_macs={r['mac'] for r in old['hints']['arp']}
        current_macs={r['mac'] for r in current['arp']}
        # A MAC shared with another reviewed address is ambiguous (e.g. proxy ARP or alias).
        # Never merge identities or treat the witness as ownership. Refuse reviewed enrollment.
        for peer in results:
            if peer['host']==host or not 0<=now-peer['observed_at']<=600:
                continue
            if (previous_macs|current_macs) & {w['mac'] for w in peer['hints']['arp']}:
                raise ValueError('Candidate shares reviewed MAC evidence with another address; resolve identity ambiguity.')
        if (current['conflict'] or current['hints_truncated'] or (previous_macs and current_macs and previous_macs!=current_macs)
                or (old['state']!='RESPONDED' and not (previous_macs & current_macs))):
            raise ValueError('Candidate identity changed, expired or is conflicting; discover again.')

    # Bind the retained reviewed run, not a claim of physical identity. Current
    # hints and freshness are still independently checked at every apply.
    if manager.db.dialect == 'sqlite':
        return hashlib.sha256(json.dumps(dict(row),sort_keys=True,allow_nan=False).encode()).hexdigest()
