"""Explicit notification-only holds for exact existing typed Sensor UUIDs.

A Device/Group is an operator-reviewed snapshot, not a future membership rule.
Checks, samples, alert transitions and SLA continue unchanged. This is not a
stop-check policy or an in-flight SMTP recall mechanism.
"""
import json
import hashlib
import time
import uuid
from .availability_reports import SUPPORTED, recovery_binding
from .site_roster import owner
from .storage_transactions import write_transaction
from .workspaces import enabled

MAX_MEMBERS = 128
MAX_ACTIVE = 2000
DURATIONS = (5,60,1440)


def _binding(manager, item, *, legacy=False):
    """Preserve legacy central bindings; new scope uses exact acquisition identity.

    No new authority from a label, a stale pairing or an unmaterialized scalar.
    """
    device=item['device']; kind=item['sensor_type']
    conn=manager.db.conn
    dev=manager.inv.get(device)
    if not dev or not dev['enabled']:
        return None
    site=owner(conn,device)
    if kind=="cloud.read_observation":
        from .cloud_read_adapter import context,configured,KIND
        from .service_channels import adapter_backend_allowed
        if (site or not adapter_backend_allowed(manager,KIND) or (KIND,item["resource"]) not in configured(dev)
                or item.get("source_key")!=str(getattr(manager,"cluster_owner_id","controller"))[:256]
                or item.get("context_key")!=context(manager,dev,item["resource"])):
            return None
        return 'v2:'+hashlib.sha256(json.dumps([recovery_binding(device,dev),item["id"],kind,item["resource"],item["source_key"],item["context_key"],item["revision"]],separators=(',',':')).encode()).hexdigest()
    if kind in {"application.dns_answer","application.ntp_sync","application.sql_health","virtualization.vcenter_resource","virtualization.hyperv_resource","cloud.azure_resource_health","application.mail_service","application.ldap_service","application.custom_program","container.kubernetes_cluster","application.radius_service","application.http_content"}:
        adapter = {"application.radius_service":"radius","application.http_content":"http_content","container.kubernetes_cluster":"k8s","application.custom_program":"script","application.mail_service":"mail","application.ldap_service":"ldap","application.dns_answer":"dns","application.ntp_sync":"ntp","application.sql_health":"sql_health","virtualization.vcenter_resource":"vcenter","virtualization.hyperv_resource":"hyperv","cloud.azure_resource_health":"azure_health"}[kind]
        from . import monitor, service_channels
        if (site or not service_channels.adapter_backend_allowed(manager,adapter) or (adapter,item["resource"]) not in monitor.saved_check_targets(dev)
                or item.get("source_key") != str(getattr(manager,"cluster_owner_id","controller"))[:256]
                or item.get("context_key") != service_channels.observation_context(manager,dev,adapter,item["resource"])):
            return None
        if adapter=="azure_health":
            from .azure_health_adapter import admitted
            if not admitted(dev["host"],monitor.saved_check_targets(dev)[(adapter,item["resource"])],manager=manager):
                return None
        if adapter=="hyperv":
            from .hyperv_adapter import admitted
            if not admitted(dev["host"],monitor.saved_check_targets(dev)[(adapter,item["resource"])]):
                return None
        if adapter=="vcenter":
            from .vcenter_adapter import admitted
            if not admitted(dev["host"],monitor.saved_check_targets(dev)[(adapter,item["resource"])]):
                return None
        if adapter=="sql_health":
            from .sql_health_adapter import admitted
            if not admitted(dev["host"],monitor.saved_check_targets(dev)[(adapter,item["resource"])]):
                return None
        return 'v2:'+hashlib.sha256(json.dumps([recovery_binding(device,dev),item["id"],kind,
            item["resource"],item["source_key"],item["context_key"],item["revision"]],
            separators=(',',':')).encode()).hexdigest()
    if not site and kind in SUPPORTED:
        return recovery_binding(device,dev)
    if legacy or getattr(conn,'dialect','sqlite') not in {'sqlite','postgres'}:
        return None
    source=item.get('source_key') or ''
    if not isinstance(source,str) or not source or not item.get('context_key'):
        return None
    pair=None
    if site:
        from .optional_features import enabled as feature_enabled
        from .site_stop_checks import _state, _current
        from .site_roster import job_membership
        state=_state(manager,site)
        if not feature_enabled(manager,'site_collectors') or not _current(manager,state):
            return None
        member=job_membership(conn,site,state['generation'],device)
        if not member:
            return None
        epoch='site:'+site+':'+state['generation']+':'+state['instance']
        pair=[epoch,member['managed_id'],member['member_since']]
    if kind in SUPPORTED:
        if not pair or source!=epoch:
            return None
    elif kind=='interface.status' or kind.startswith(('vendor.','snmp.host.')):
        if not dev.get('snmp_version'):
            return None
        if pair:
            from .optional_features import enabled as feature_enabled
            if not feature_enabled(manager,'site_snmp'):
                return None
            prefix=('interface:' if kind=='interface.status' else 'snmp:')+epoch+':'
            if not source.startswith(prefix) or not source[len(prefix):]:
                return None
        elif source!=('interface:'+item['context_key'] if kind=='interface.status' else 'snmp:'+dev['host']):
            return None
        if kind=='interface.status':
            counter=conn.execute('SELECT payload FROM interface_counter_state WHERE device=? AND ifindex=?',(device,item['resource'])).fetchone()
            if not counter:
                return None
            from .interface_channels import observation_context
            try:
                if item['context_key']!=observation_context(dev,json.loads(counter['payload'])):
                    return None
            except (ValueError,TypeError,AttributeError):
                return None
        else:
            scalar=conn.execute('SELECT source FROM sensors WHERE device=? AND sensor_type=? AND resource=?',(device,kind,item['resource'])).fetchone()
            if not scalar or not str(scalar['source']).startswith(('vendor-profile:','snmp-host-mib')):
                return None
    else:
        return None
    return 'v2:'+hashlib.sha256(json.dumps([recovery_binding(device,dev),pair,item['id'],
            kind,item['resource'],source,item['context_key'],item['revision']],
            separators=(',',':')).encode()).hexdigest()


def preview(manager, scope, target, *, legacy=False):
    if not enabled(manager.settings,'alerts'):
        raise ValueError('Alerts workspace is off.')
    conn=manager.db.conn
    if scope=='sensor':
        where='s.id=?'; args=(target,)
    elif scope=='device':
        where='s.device=?'; args=(target,)
    elif scope=='group':
        where='EXISTS (SELECT 1 FROM group_members g WHERE g.group_name=? AND g.device_name=s.device)'; args=(target,)
    elif scope=='site' and not legacy:
        from .site_snmp_controller import table_present
        if not table_present(conn,'site_device_assignments'):
            raise ValueError('Choose a currently paired Site.')
        where='EXISTS (SELECT 1 FROM site_device_assignments a WHERE a.site=? AND a.device=s.device)'; args=(target,)
    else:
        raise ValueError('Unknown notification hold scope.')
    types=sorted(SUPPORTED)
    kind_filter='s.sensor_type IN ('+','.join('?' for _ in types)+')'
    if not legacy:
        kind_filter='('+kind_filter+" OR s.sensor_type='interface.status' OR s.sensor_type LIKE 'vendor.%' OR s.sensor_type LIKE 'snmp.host.%')"
    rows=conn.execute('SELECT s.id,s.device,s.sensor_type,s.resource,s.context_key,s.revision,c.source_key FROM channel_sensors s LEFT JOIN channel_conditions c ON c.sensor_id=s.id WHERE '+where+' AND '+kind_filter+' ORDER BY s.id LIMIT ?',(*args,*types,MAX_MEMBERS+1)).fetchall()
    if not rows or len(rows)>MAX_MEMBERS:
        raise ValueError('Choose 1–128 existing supported Sensors.')
    members=[]
    for raw in rows:
        row=dict(raw)
        key=manager.sensors.sensor_key(row['sensor_type'],row['device'],row['resource'])
        binding=_binding(manager,row,legacy=legacy)
        if not binding or len(key)>500 or '\\x00' in key or '|' in row['device']:
            raise ValueError('All selected supported Sensors must have enabled targets and exact current alert identities.')
        members.append({'id':row['id'],'device':row['device'],'key':key,'binding':binding})
    return {'scope':scope,'target':target,'members':members}


def pause(manager, approved, minutes, reason, actor, *, now=None):
    if type(minutes) is not int or minutes not in DURATIONS or not isinstance(reason,str) or not reason.strip() or len(reason)>500 or '\x00' in reason:
        raise ValueError('Choose a quick duration and a nonempty reason (max 500 characters).')
    now=time.time() if now is None else now
    conn=manager.db.conn
    with write_transaction(conn):
        current=preview(manager,approved['scope'],approved['target'])
        if current!=approved:
            raise ValueError('Scope changed; review exact members again.')
        n=conn.execute('SELECT COUNT(*) AS n FROM monitor_notification_pauses WHERE end_ts>? AND cancelled_ts IS NULL',(now,)).fetchone()['n']
        if n+len(current['members'])>MAX_ACTIVE:
            raise ValueError('Active notification hold budget exceeded.')
        batch=uuid.uuid4().hex
        for m in current['members']:
            conn.execute('INSERT INTO monitor_notification_pauses(batch,sensor_id,device,sensor_key,binding,scope,target,start_ts,end_ts,reason,actor) VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                         (batch,m['id'],m['device'],m['key'],m['binding'],current['scope'],current['target'],now,now+minutes*60,reason.strip(),str(actor)[:128]))
        manager.db.audit(actor,'notification_pause',batch,json.dumps({'scope':current['scope'],'target':current['target'],'members':[m['id'] for m in current['members']],'end':now+minutes*60,'reason':reason.strip()}))
    return batch


def resume(manager,batch,actor,*,now=None,scope=None,target=None):
    now=time.time() if now is None else now
    with write_transaction(manager.db.conn):
        query='UPDATE monitor_notification_pauses SET cancelled_ts=?,cancelled_by=? WHERE batch=? AND cancelled_ts IS NULL AND end_ts>?'
        args=(now,str(actor)[:128],batch,now)
        if scope is not None:
            query+=' AND scope=? AND target=?';args+=scope,target
        cur=manager.db.conn.execute(query,args)
        if not cur.rowcount:
            raise ValueError('No active notification hold in this batch.')
        manager.db.audit(actor,'notification_resume',batch)


def history(manager,scope,target):
    rows=manager.db.conn.execute('SELECT batch,scope,target,start_ts,end_ts,reason,actor,cancelled_ts,cancelled_by,COUNT(*) AS members FROM monitor_notification_pauses WHERE scope=? AND target=? GROUP BY batch,scope,target,start_ts,end_ts,reason,actor,cancelled_ts,cancelled_by ORDER BY CASE WHEN cancelled_ts IS NULL AND end_ts>? THEN 0 ELSE 1 END,start_ts DESC,batch LIMIT 101',(scope,target,time.time())).fetchall()
    return [dict(r) for r in rows]


def active(manager, key, device, now):
    # Exact canonical Sensor alerts only. No scalar alias expansion, unrelated
    # reports, partial keys, newly added members or replaced source identities.
    if not isinstance(key,str) or not key.startswith('sensor:') or len(key)>507:
        return None
    key=key[7:]; kind=key.split('|',1)[0]; prefix=kind+'|'+device+'|'
    if not key.startswith(prefix):
        return None
    if kind not in SUPPORTED and kind!='interface.status' and not kind.startswith(('vendor.','snmp.host.')):
        return None
    conn=manager.db.conn
    # Most queued alerts have no hold; skip all source/identity work for them.
    row=conn.execute('SELECT s.id,s.device,s.sensor_type,s.resource,s.context_key,s.revision,c.source_key FROM channel_sensors s LEFT JOIN channel_conditions c ON c.sensor_id=s.id WHERE s.device=? AND s.sensor_type=? AND s.resource=? AND EXISTS (SELECT 1 FROM monitor_notification_pauses h WHERE h.sensor_id=s.id AND h.sensor_key=? AND h.start_ts<=? AND h.end_ts>? AND h.cancelled_ts IS NULL)',(device,kind,key[len(prefix):],key,now,now)).fetchone()
    if not row:
        return None
    binding=_binding(manager,dict(row))
    if not binding:
        return None
    found=conn.execute('SELECT batch,end_ts FROM monitor_notification_pauses WHERE sensor_id=? AND device=? AND sensor_key=? AND binding=? AND start_ts<=? AND end_ts>? AND cancelled_ts IS NULL ORDER BY end_ts DESC,batch LIMIT 1',(row['id'],device,key,binding,now,now)).fetchone()
    return dict(found) if found else None
