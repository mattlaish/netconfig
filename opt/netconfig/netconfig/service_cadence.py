"""Reviewed cadence for existing central TCP/UDP and HTTP jobs only.

TLS follows its existing HTTP job. No new targets, no Site reassignment, and
no global-background enablement. A stale identity is not an active override.
"""
from __future__ import annotations

import hashlib
import json
import uuid

from .optional_features import enabled, require
from .monitor_inheritance import effective, _interval
from .storage_transactions import write_transaction
from .site_roster import owner

KINDS = {'service.port_state': 'port', 'application.http_status': 'http', 'application.dns_answer': 'dns', 'application.ntp_sync': 'ntp', 'application.sql_health':'sql_health','virtualization.vcenter_resource':'vcenter','virtualization.hyperv_resource':'hyperv','cloud.azure_resource_health':'azure_health','cloud.read_observation':'cloud_read','application.mail_service':'mail','application.ldap_service':'ldap','application.custom_program':'script','container.kubernetes_cluster':'k8s','application.radius_service':'radius','application.http_content':'http_content'}
MAX_POLICIES = 2000


def _binding(dev, item, kind):
    from .service_channels import context
    return hashlib.sha256(json.dumps([dev['created'], dev['updated'], dev.get('availability_epoch',''),
        item['id'], context(dev,kind,item['resource'])], separators=(',', ':')).encode()).hexdigest()


def _target(manager, ident):
    from .monitor import saved_check_targets
    item=manager.channels.get(ident)
    if not item or item['sensor_type'] not in KINDS:
        raise ValueError('Select an existing central TCP/UDP or HTTP Sensor (TLS follows HTTP).')
    dev=manager.inv.get(item['device']);kind=KINDS[item['sensor_type']]
    if (not dev or not dev['enabled'] or owner(manager.db.conn,item['device'])
            or (kind,item['resource']) not in saved_check_targets(dev)):
        raise ValueError('Sensor target is not currently enabled and centrally configured.')
    return item,dev,kind


def preview(manager, ident, seconds):
    require(manager,'policy_inheritance')
    _interval(seconds)
    from .topology_snapshot import snapshot
    with snapshot(manager.db.conn):
        item,dev,kind=_target(manager,ident)
        old=manager.db.conn.execute('SELECT * FROM monitor_service_cadence WHERE sensor_id=?',(ident,)).fetchone()
        return {'id':ident,'device':dev['name'],'kind':kind,'target':item['resource'],
                'binding':_binding(dev,item,kind),'sensor_revision':item['revision'],
                'previous':dict(old) if old else None,'seconds':seconds,'inherited':effective(manager,dev['name'])}


def apply(manager, approved, actor):
    conn=manager.db.conn
    with write_transaction(conn):
        fresh=preview(manager,approved['id'],approved['seconds'])
        if fresh!=approved:
            raise ValueError('Sensor, inventory or inherited policy changed; preview again.')
        if fresh['seconds'] is None:
            conn.execute('DELETE FROM monitor_service_cadence WHERE sensor_id=?',(fresh['id'],))
        else:
            if not fresh['previous'] and conn.execute('SELECT COUNT(*) AS n FROM monitor_service_cadence').fetchone()['n']>=MAX_POLICIES:
                raise ValueError('Cadence policy budget reached.')
            conn.execute('INSERT INTO monitor_service_cadence(sensor_id,binding,interval_seconds,revision) VALUES(?,?,?,?) '
                         'ON CONFLICT(sensor_id) DO UPDATE SET binding=excluded.binding,interval_seconds=excluded.interval_seconds,revision=excluded.revision',
                         (fresh['id'],fresh['binding'],fresh['seconds'],uuid.uuid4().hex))
        manager.db.audit(actor,'service_cadence_reviewed',fresh['id'],f"interval={fresh['seconds']}; inherited={fresh['inherited']['seconds']}")


def overrides(manager, devices):
    """One bounded read per tick; inventory snapshot is already available."""
    if not enabled(manager,'policy_inheritance') or not int(manager.settings.get('monitor_poll_interval') or 0):
        return {}
    from .monitor import saved_check_targets
    rows=manager.db.conn.execute('SELECT p.*,s.id,s.device,s.sensor_type,s.resource FROM monitor_service_cadence p JOIN channel_sensors s ON s.id=p.sensor_id LIMIT ?', (MAX_POLICIES+1,)).fetchall()
    if len(rows)>MAX_POLICIES:
        raise ValueError('Cadence policy budget exceeded.')
    out={}
    for row in rows:
        item=dict(row);dev=devices.get(item['device']);kind=KINDS.get(item['sensor_type'])
        if (not dev or not kind or (kind,item['resource']) not in saved_check_targets(dev)
                or item['binding']!=_binding(dev,item,kind)):
            continue
        out[(item['device'],kind,item['resource'])]=_interval(item['interval_seconds'])
    return out


def effective_target(manager, device, kind, target):
    def bounded(policy):
        return dict(policy,seconds=max(60,policy['seconds'])) if kind in {'azure_health','cloud_read'} and policy['seconds']>0 else policy
    inherited=effective(manager,device)
    if inherited['seconds']<=0 or not enabled(manager,'policy_inheritance') or owner(manager.db.conn,device):
        return bounded(inherited)
    if kind=='tls':
        kind='http'
    sensor_type=next((k for k,v in KINDS.items() if v==kind),None)
    if sensor_type is None:
        return bounded(inherited)
    row=manager.db.conn.execute('SELECT p.*,s.id,s.device,s.sensor_type,s.resource FROM monitor_service_cadence p JOIN channel_sensors s ON s.id=p.sensor_id WHERE s.device=? AND s.sensor_type=? AND s.resource=?',(device,sensor_type,target)).fetchone()
    dev=manager.inv.get(device)
    if row and dev and dev['enabled'] and row['binding']==_binding(dev,dict(row),kind):
        return bounded({'seconds':_interval(row['interval_seconds']),'source':'sensor:'+row['id']})
    return bounded(inherited)
