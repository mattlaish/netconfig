"""Explicit non-authoritative Ping grants for already paired sites.

No credential distribution, canonical health projection, or change of ownership.
Grant validity binds to the existing Sensor, target/profile, owner and pairing.
"""
import hashlib
import json
import re
import uuid
from . import site_roster
from .history_policy import history_space_available
from .ping_monitor import job_for

MAX_SITE_GRANTS = 20
MAX_GRANTS = 100
MAX_SITE_SAMPLES = 2048


def observer_job(base, site, generation, grant_id):
    if (not isinstance(site, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,64}', site)
            or not isinstance(generation, str) or not re.fullmatch(r'[a-f0-9]{32}', generation)
            or not isinstance(grant_id, str) or not re.fullmatch(r'[a-f0-9]{32}', grant_id)):
        raise ValueError('Invalid Ping observer authority.')
    key = hashlib.sha256(json.dumps(['netconfig-ping-observer-v1', site, generation, grant_id, base['key']], separators=(',', ':')).encode()).hexdigest()
    return dict(base, key=key, observer_site=site, observer_generation=generation, observer_grant=grant_id)


def target(manager, sensor_id):
    item = manager.channels.get(sensor_id)
    if not item or item['sensor_type'] != 'network.ping' or item['resource'] != 'icmp':
        return None
    dev = manager.inv.get(item['device'])
    profile = manager.ping.config(item['device'])
    if not dev or not dev.get('enabled') or not profile['enabled']:
        return None
    owner = site_roster.owner(manager.db.conn, item['device'])
    return job_for(dev, profile), 'site:' + owner if owner else 'central'


def jobs(manager, site, state):
    from .site_snmp_controller import feature_enabled
    if not feature_enabled(manager, 'icmp_checks') or not feature_enabled(manager, 'site_collectors') or not state['enabled']:
        return []
    out = []
    rows = manager.db.conn.execute('SELECT * FROM ping_observer_grants WHERE site=? ORDER BY sensor_id LIMIT ?',
                                   (site, MAX_SITE_GRANTS + 1)).fetchall()
    if len(rows) > MAX_SITE_GRANTS:
        return []
    for row in rows:
        if row['generation'] != state['generation']:
            continue
        current = target(manager, row['sensor_id'])
        if not current:
            continue
        base, scope = current
        if scope == 'site:' + site or scope != row['owner_scope'] or base['key'] != row['base_key']:
            continue
        out.append(observer_job(base, site, state['generation'], row['grant_id']))
    return out


def set_grant(manager, site, sensor_id, enabled, actor):
    from .site_snmp_controller import write_transaction, feature_enabled
    conn = manager.db.conn
    with write_transaction(conn):
        if not enabled:
            conn.execute('DELETE FROM ping_observer_grants WHERE site=? AND sensor_id=?', (site,sensor_id))
            manager.db.audit(actor, 'ping_observer_revoke', site, sensor_id)
            return
        if not feature_enabled(manager, 'icmp_checks') or not feature_enabled(manager, 'site_collectors'):
            raise ValueError('Ping and Site collectors must be enabled.')
        state = conn.execute('SELECT generation,enabled FROM site_collectors WHERE site=?', (site,)).fetchone()
        current = target(manager, sensor_id)
        if not state or not state['enabled'] or not current:
            raise ValueError('Select an active paired site and an existing enabled Ping Sensor.')
        base, scope = current
        if scope == 'site:' + site:
            raise ValueError('The canonical owner cannot also observe this Sensor.')
        existing = conn.execute('SELECT 1 FROM ping_observer_grants WHERE site=? AND sensor_id=?',(site,sensor_id)).fetchone()
        if not existing:
            if (conn.execute('SELECT COUNT(*) AS n FROM ping_observer_grants WHERE site=?',(site,)).fetchone()['n'] >= MAX_SITE_GRANTS
                    or conn.execute('SELECT COUNT(*) AS n FROM ping_observer_grants').fetchone()['n'] >= MAX_GRANTS):
                raise ValueError('Ping observer grant budget exceeded.')
        grant_id = uuid.uuid4().hex
        conn.execute('INSERT INTO ping_observer_grants(site,sensor_id,grant_id,generation,base_key,owner_scope) VALUES(?,?,?,?,?,?) '
                     'ON CONFLICT(site,sensor_id) DO UPDATE SET grant_id=excluded.grant_id,generation=excluded.generation,base_key=excluded.base_key,owner_scope=excluded.owner_scope',
                     (site,sensor_id,grant_id,state['generation'],base['key'],scope))
        manager.db.audit(actor, 'ping_observer_grant', site, f'{sensor_id};grant={grant_id};scope={scope}')


def archive(conn, site, state, job, seq, ts, rows):
    # Called only within the existing authenticated, fenced ingest transaction.
    # No use of monitor_results, channel samples, scalar state or projection.
    grant = conn.execute('SELECT sensor_id FROM ping_observer_grants WHERE site=? AND grant_id=? AND generation=?',
                         (site,job['observer_grant'],state['generation'])).fetchone()
    if not grant or len(rows)!=1:
        raise ValueError('Ping observer grant changed.')
    if not history_space_available(conn):
        raise ValueError('Ping observer history reserve unavailable; retry.')
    ident = hashlib.sha256(json.dumps([site,state['generation'],state['instance'],seq],separators=(',',':')).encode()).hexdigest()
    conn.execute('INSERT INTO ping_observer_samples(sample_id,site,generation,instance,seq,grant_id,sensor_id,device,observed_at,status,payload) VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                 (ident,site,state['generation'],state['instance'],seq,job['observer_grant'],grant['sensor_id'],job['device'],ts,rows[0]['status'],json.dumps(rows[0],sort_keys=True,allow_nan=False)))


def prune(conn, site, now):
    # Age expiry uses normal daily compaction; cap eviction is intentional
    # bounded detail loss and cannot enter canonical history.
    conn.execute('DELETE FROM ping_observer_samples WHERE sample_id IN (SELECT sample_id FROM ping_observer_samples WHERE site=? ORDER BY observed_at DESC,sample_id DESC LIMIT 200 OFFSET ?)',(site,MAX_SITE_SAMPLES))


def revoke_device(conn, device):
    conn.execute("DELETE FROM ping_observer_grants WHERE sensor_id IN (SELECT id FROM channel_sensors WHERE device=? AND sensor_type='network.ping')", (device,))
