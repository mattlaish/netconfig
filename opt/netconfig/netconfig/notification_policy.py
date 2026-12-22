"""PARITY-05 opt-in, bounded global notification routing and follow-up.

OS-admin policy, existing SMTP allow-list and outbox only. No arbitrary recipient,
new transport, new alert authority, or independent physical duration claim.
"""
import json
import hashlib
import math
import os
import re
import secrets
import time
from datetime import date, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from . import mailer
from .storage_transactions import write_transaction

ENV="NETCONFIG_NOTIFICATION_POLICY"
WEB_ENV="NETCONFIG_NOTIFICATION_POLICY_WEB"
FIELDS={"repeat_seconds","max_repeats","escalation_seconds","timezone","shifts","fallback","escalation_recipients","down_delay_seconds","recovery_delay_seconds","holidays","recipient_receipts","rotation","escalation_levels","https_routes","https_escalation_seconds"}
ESCALATIONS=("ALERT_ESCALATION","ALERT_ESCALATION_2","ALERT_ESCALATION_3")
FOLLOWUPS={"ALERT_REMINDER",*ESCALATIONS}
ALERT_KINDS={"ALERT_OPEN","ALERT_RESOLVED"}|FOLLOWUPS
EMAIL=re.compile(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9.-]+\.[A-Za-z0-9-]{2,63}",re.ASCII)

def _unique(pairs):
    out={}
    for key,value in pairs:
        if key in out:
            raise ValueError("Duplicate notification policy key.")
        out[key]=value
    return out

def _recipients(values,allowed):
    if not isinstance(values,list) or len(values)>32 or any(not isinstance(v,str) or len(v)>254 or not EMAIL.fullmatch(v) or v not in allowed for v in values) or len(set(values))!=len(values):
        raise ValueError("Notification route must use existing SMTP recipients.")
    return values

def _integer(v,lo,hi):
    if type(v) is not int or not lo<=v<=hi:
        raise ValueError("Invalid notification policy interval or budget.")
    return v

def _minute(v,end=False):
    if end and v=="24:00":
        return 1440
    if not isinstance(v,str) or not re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]",v):
        raise ValueError("Invalid shift clock time.")
    h,m=map(int,v.split(":"))
    return h*60+m

def parse(settings,raw):
    if len(raw)>16384:
        raise ValueError("Notification policy exceeds its budget.")
    p=json.loads(raw,object_pairs_hook=_unique)
    required={"repeat_seconds","max_repeats","escalation_seconds","timezone","shifts","fallback","escalation_recipients"}
    if not isinstance(p,dict) or not required<=set(p) or set(p)-required-{"down_delay_seconds","recovery_delay_seconds","holidays","scope_overrides","recipient_receipts","rotation","escalation_levels","roster_catalog","https_routes","https_escalation_seconds"}:
        raise ValueError("Invalid notification policy fields.")
    if "https_routes" in p:
        from .notification_https import ALIAS
        plan=p["https_routes"]
        if not isinstance(plan,dict) or "default" not in plan or set(plan)-{"default",*ESCALATIONS}:
            raise ValueError("Invalid HTTPS route plan.")
        for aliases in plan.values():
            if not isinstance(aliases,list) or not 1<=len(aliases)<=3 or any(not isinstance(a,str) or not ALIAS.fullmatch(a) for a in aliases) or len(set(aliases))!=len(aliases):
                raise ValueError("Invalid HTTPS route aliases.")
    if "https_escalation_seconds" in p:
        offsets=p["https_escalation_seconds"]
        if "https_routes" not in p or not isinstance(offsets,list) or len(offsets)>3:
            raise ValueError("Invalid independent HTTPS escalation offsets.")
        previous=0
        for offset in offsets:
            if _integer(offset,60,604800)<previous+60:
                raise ValueError("Independent HTTPS escalation requires increasing offsets.")
            previous=offset
    _integer(p.get("down_delay_seconds",0),0,86400)
    _integer(p.get("recovery_delay_seconds",0),0,86400)
    if type(p.get("recipient_receipts",False)) is not bool:
        raise ValueError("Invalid recipient receipt policy.")
    _integer(p["repeat_seconds"],60,86400)
    _integer(p["max_repeats"],0,3)
    _integer(p["escalation_seconds"],0,604800)
    if p["escalation_seconds"] and p["escalation_seconds"]<60:
        raise ValueError("Escalation interval must be at least 60 seconds.")
    if not isinstance(p["timezone"],str) or not 1<=len(p["timezone"])<=64:
        raise ValueError("Invalid notification timezone.")
    try:
        zone=ZoneInfo(p["timezone"])
    except (ZoneInfoNotFoundError,ValueError,TypeError):
        raise ValueError("Invalid notification timezone.") from None
    allowed=set(mailer._recipients(mailer.smtp_config(settings)))
    catalog=p.get("roster_catalog",{})
    if not isinstance(catalog,dict) or len(catalog)>32 or any(not isinstance(n,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 ._-]{0,63}",n) for n in catalog):
        raise ValueError("Invalid roster catalog.")
    _recipients(list(catalog.values()),allowed)
    _recipients(p["fallback"],allowed)
    _recipients(p["escalation_recipients"],allowed)
    if bool(p["escalation_seconds"])!=bool(p["escalation_recipients"]):
        raise ValueError("Escalation requires explicit approved recipients.")
    levels=p.get("escalation_levels",[])
    if not isinstance(levels,list) or len(levels)>2:
        raise ValueError("Additional escalation level budget exceeded.")
    if levels and (not p["escalation_seconds"] or not p.get("recipient_receipts",False)):
        raise ValueError("Multi-level escalation requires level one and tracked recipients.")
    previous=p["escalation_seconds"]
    for level in levels:
        if not isinstance(level,dict) or set(level)!={"after_seconds","recipients"}:
            raise ValueError("Invalid additional escalation level.")
        offset=_integer(level["after_seconds"],60,604800)
        if offset<previous+60 or not _recipients(level["recipients"],allowed):
            raise ValueError("Escalation levels require increasing offsets and approved recipients.")
        previous=offset
    if not isinstance(p["shifts"],list) or len(p["shifts"])>32:
        raise ValueError("Notification shift budget exceeded.")
    intervals={d:[] for d in range(1,8)}
    for shift in p["shifts"]:
        if not isinstance(shift,dict) or set(shift)!={"days","start","end","recipients"}:
            raise ValueError("Invalid notification shift.")
        days=shift["days"]
        if not isinstance(days,list) or not days or len(days)>7 or any(type(d) is not int or d not in intervals for d in days) or len(set(days))!=len(days):
            raise ValueError("Invalid notification shift weekdays.")
        start,end=_minute(shift["start"]),_minute(shift["end"],True)
        if start>=end or not _recipients(shift["recipients"],allowed):
            raise ValueError("Empty or overnight shift; split at midnight.")
        for d in days:
            if any(start<b and a<end for a,b,_ in intervals[d]):
                raise ValueError("Overlapping notification shifts.")
            intervals[d].append((start,end,shift["recipients"]))
    holidays=p.get("holidays",{})
    if not isinstance(holidays,dict) or len(holidays)>128:
        raise ValueError("Holiday route budget exceeded.")
    for day,recipients in holidays.items():
        if not isinstance(day,str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}",day):
            raise ValueError("Invalid holiday date.")
        try:
            date.fromisoformat(day)
        except ValueError:
            raise ValueError("Invalid holiday date.") from None
        _recipients(recipients,allowed)
    rotation=p.get("rotation")
    if rotation is not None:
        if not isinstance(rotation,dict) or set(rotation)!={"anchor","days","roster"}:
            raise ValueError("Invalid on-call rotation fields.")
        anchor=rotation["anchor"]
        if not isinstance(anchor,str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}",anchor):
            raise ValueError("Invalid rotation anchor date.")
        date.fromisoformat(anchor)
        _integer(rotation["days"],1,28)
        roster=_recipients(rotation["roster"],allowed)
        if not 2<=len(roster)<=8:
            raise ValueError("Rotation requires 2–8 distinct approved recipients.")
    overrides=p.get("scope_overrides",[])
    if not isinstance(overrides,list) or len(overrides)>64:
        raise ValueError("Notification scope budget exceeded.")
    scoped={}
    for entry in overrides:
        if not isinstance(entry,dict) or not {"scope","target","binding"}<=set(entry) or set(entry)-{"scope","target","binding"}-FIELDS or not (FIELDS&set(entry)):
            raise ValueError("Invalid notification scope fields.")
        kind,target,binding=entry["scope"],entry["target"],entry["binding"]
        if kind not in ("group","device","sensor") or not isinstance(target,str) or not 1<=len(target)<=255 or not isinstance(binding,str) or not re.fullmatch(r"[0-9a-f]{64}",binding):
            raise ValueError("Invalid notification scope identity.")
        if (kind,target) in scoped:
            raise ValueError("Duplicate notification scope.")
        fields=FIELDS & set(entry)
        # Escalation destination and enablement are one reviewed pair.
        pair={"escalation_seconds","escalation_recipients"}
        if fields & pair and not pair<=fields:
            raise ValueError("Scoped escalation requires both interval and recipients.")
        parse(settings,canonical({**{k:v for k,v in p.items() if k in FIELDS},
                                  **{k:entry[k] for k in fields}}))
        scoped[kind,target]=entry
    return {**p,"zone":zone,"intervals":intervals,"holidays":holidays,"scoped":scoped,
            "down_delay_seconds":p.get("down_delay_seconds",0),
            "recovery_delay_seconds":p.get("recovery_delay_seconds",0),
            "recipient_receipts":p.get("recipient_receipts",False),"rotation":rotation,"escalation_levels":levels}

def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)


def digest(raw):
    return hashlib.sha256(raw.encode()).hexdigest()


def web_enabled():
    return os.environ.get(WEB_ENV)=="1"


def _stored_authority(settings, conn, seed):
    """Resolve DB authority from an exact OS seed on either core backend."""
    if seed is None:
        raise ValueError("Web notification policy requires an OS seed.")
    parse(settings, seed)
    row = conn.execute("SELECT * FROM notification_policy_revisions ORDER BY revision DESC LIMIT 1").fetchone()
    if not row:
        return seed, "seed:" + digest(seed)
    if row["seed_digest"] != digest(seed) or row["body_digest"] != digest(row["body"]):
        raise ValueError("Stored notification policy authority changed or invalid.")
    return row["body"], "revision:" + str(row["revision"]) + ":" + row["body_digest"]


def _require_runtime_backend(conn):
    # Both core backends: saves are a reviewed compare-and-save inside the
    # shared write fence (PostgreSQL advisory lock), verified natively.
    if conn is None or getattr(conn, "dialect", "sqlite") not in {"sqlite", "postgres"}:
        raise ValueError("Web notification policy requires SQLite or PostgreSQL.")


def _authority(settings, conn):
    """OS seed and allow-list remain explicit authority; DB edits opt-in only."""
    seed = os.environ.get(ENV)
    if not web_enabled():
        return seed, "os"
    _require_runtime_backend(conn)
    return _stored_authority(settings, conn, seed)


def read(settings, conn=None):
    raw, _ = _authority(settings, conn)
    return parse(settings, raw) if raw is not None else None


def _review_storage(manager, raw):
    """Internal storage review; not an advanced-notification runtime grant."""
    conn = manager.db.conn
    if not web_enabled():
        raise ValueError("OS administrator has not enabled Web policy management.")
    seed = os.environ.get(ENV)
    settings = dict(manager.settings)
    recipients = sorted(set(mailer._recipients(mailer.smtp_config(settings))))
    from .topology_snapshot import snapshot
    with snapshot(conn):
        old, revision = _stored_authority(settings, conn, seed)
        parse(settings, old)
        parse(settings, raw)
        body = canonical(json.loads(raw, object_pairs_hook=_unique))
        parse(settings, body)
        stamp = digest(canonical([revision, digest(seed), recipients, body]))
    return body, stamp, revision, seed, recipients


def review(manager, raw):
    if not web_enabled():
        raise ValueError("OS administrator has not enabled Web policy management.")
    _require_runtime_backend(manager.db.conn)
    return _review_storage(manager, raw)[:3]


def _check_review_authority(manager, seed, recipients):
    if (not web_enabled() or os.environ.get(ENV) != seed or
            sorted(set(mailer._recipients(mailer.smtp_config(manager.settings)))) != recipients):
        raise ValueError("Notification policy review changed; review again.")


def _save_storage(manager, raw, stamp, actor):
    """Atomic revision + audit CAS. No transport, runtime admission or replay."""
    conn = manager.db.conn
    if not isinstance(stamp, str) or not re.fullmatch(r"[0-9a-f]{64}", stamp):
        raise ValueError("Review notification policy before saving.")
    with conn.lock:
        if getattr(conn, "dialect", "sqlite") == "postgres" and conn._transaction_depth:
            raise RuntimeError("Notification policy CAS requires an owning transaction")
        return _save_storage_transaction(manager, raw, stamp, actor)


# Problem 4: revision retention uses durable, explicit historical policy identities.
# Save-audit lineage is not a consumer reference: otherwise every revision is pinned.
REVISION_WINDOW = 128
REVISION_PRUNE_BATCH = 32
_REFERENCE_ACTIONS = ('notification_route_authority', 'notification_legacy_route_intent',
                      'notification_https_policy_reference')
_REVISION_IDENTITY = re.compile(r"revision:([1-9][0-9]{0,18}):([0-9a-f]{64})")


def validate_revision_reference(conn, identity, body_digest):
    """Validate a recorded identity without adopting it as runtime authority."""
    if identity == 'os':
        if body_digest is None or isinstance(body_digest, str) and re.fullmatch(r'[0-9a-f]{64}', body_digest):
            return None
    if isinstance(identity, str) and re.fullmatch(r'seed:[0-9a-f]{64}', identity) and identity[5:] == body_digest:
        return None
    match = _REVISION_IDENTITY.fullmatch(identity) if isinstance(identity, str) else None
    if match and match[2] == body_digest and int(match[1]) <= 9223372036854775807:
        revision = int(match[1])
        row = conn.execute('SELECT body,body_digest FROM notification_policy_revisions WHERE revision=?', (revision,)).fetchone()
        if row and row['body_digest'] == body_digest and digest(row['body']) == body_digest:
            return revision
    raise ValueError('Notification policy historical reference unavailable or invalid; no revision cleanup.')


def _audit_attempt(detail):
    """Integer 'attempt' of a JSON object audit detail; None when absent or invalid.

    Invalid JSON, duplicate keys, non-finite constants and non-integers count as
    no reference, which can only block revision cleanup, never allow it.
    """
    def refuse(_):
        raise ValueError('non-finite')
    try:
        data = json.loads(detail, object_pairs_hook=_unique, parse_constant=refuse)
    except (ValueError, TypeError, RecursionError):
        return None
    value = data.get('attempt') if isinstance(data, dict) else None
    return value if type(value) is int else None


def _audit_attempts(conn, delivery_ids, actions):
    """{str(delivery_id): set(attempt)} from audit rows with the given actions."""
    found = {}
    if not delivery_ids:
        return found
    targets = [str(i) for i in delivery_ids]
    rows = conn.execute(
        "SELECT target,detail FROM audit WHERE action IN (%s) AND target IN (%s)"
        % (','.join('?' for _ in actions), ','.join('?' for _ in targets)),
        (*actions, *targets)).fetchall()
    for row in rows:
        attempt = _audit_attempt(row['detail'])
        if attempt is not None:
            found.setdefault(row['target'], set()).add(attempt)
    return found


def _retention_references(conn):
    """Read explicit consumer references in pages; never infer an old policy from today's configuration."""
    # Existing legacy/recipient audit contains the actual authority, not just a route hash.
    # Independent HTTPS before this change has only opaque proofs. Likewise an old
    # attempted alert with incomplete route history cannot safely authorize deletion.
    # Paged, backend-neutral equivalent of the former SQLite json_* query.
    marks = ','.join('?' for _ in ALERT_KINDS)
    after = 0
    while True:
        deliveries = conn.execute(f"""SELECT d.id,d.attempts FROM notification_deliveries d
            WHERE d.kind IN ({marks}) AND d.attempts>0 AND d.id>?
            AND NOT EXISTS (SELECT 1 FROM notification_https_independent i WHERE i.delivery_id=d.id)
            ORDER BY d.id LIMIT 256""", (*sorted(ALERT_KINDS), after)).fetchall()
        if not deliveries:
            break
        attempts = _audit_attempts(conn, [d['id'] for d in deliveries],
                                   ('notification_route_authority', 'notification_legacy_route_intent'))
        for d in deliveries:
            seen = {a for a in attempts.get(str(d['id']), ()) if 1 <= a <= d['attempts']}
            if len(seen) != d['attempts']:
                raise ValueError('Notification policy retention blocked by incomplete historical attempt references.')
        after = deliveries[-1]['id']
    if conn.execute("""SELECT 1 FROM notification_https_independent i WHERE NOT EXISTS (
        SELECT 1 FROM audit a WHERE a.target=CAST(i.delivery_id AS TEXT)
        AND a.action='notification_https_policy_reference') LIMIT 1""").fetchone():
        raise ValueError('Notification policy retention blocked by opaque independent HTTPS history.')
    if conn.execute("""SELECT 1 FROM notification_https_deliveries h WHERE NOT EXISTS (
        SELECT 1 FROM audit a WHERE a.target=CAST(h.delivery_id AS TEXT)
        AND a.action IN ('notification_route_authority','notification_https_policy_reference')) LIMIT 1""").fetchone():
        raise ValueError('Notification policy retention blocked by opaque HTTPS history.')
    after = ''
    while True:
        actions = conn.execute("SELECT token_hash,delivery_id,attempt FROM notification_email_actions "
                               "WHERE token_hash>? ORDER BY token_hash LIMIT 256", (after,)).fetchall()
        if not actions:
            break
        attempts = _audit_attempts(conn, sorted({a['delivery_id'] for a in actions}), ('notification_route_authority',))
        if any(a['attempt'] not in attempts.get(str(a['delivery_id']), ()) for a in actions):
            raise ValueError('Notification policy retention blocked by opaque email action history.')
        after = actions[-1]['token_hash']
    pinned = set()
    after = 0
    while True:
        rows = conn.execute("SELECT id,detail FROM audit WHERE action IN (?,?,?) AND id>? ORDER BY id LIMIT 256",
                            (*_REFERENCE_ACTIONS, after)).fetchall()
        if not rows:
            return pinned
        for row in rows:
            try:
                data = json.loads(row['detail'], object_pairs_hook=_unique)
                revision = validate_revision_reference(conn, data['authority'], data['policy_digest'])
            except (ValueError, TypeError, KeyError, RecursionError) as exc:
                raise ValueError('Notification policy historical reference unavailable or invalid; no revision cleanup.') from exc
            if revision is not None:
                pinned.add(revision)
        after = rows[-1]['id']


def _prune_revisions(manager, actor):
    """Delete at most one bounded batch, in the owning policy save transaction."""
    conn = manager.db.conn
    cutoff = conn.execute('SELECT revision FROM notification_policy_revisions ORDER BY revision DESC LIMIT 1 OFFSET ?',
                          (REVISION_WINDOW-1,)).fetchone()
    if not cutoff or not conn.execute('SELECT 1 FROM notification_policy_revisions WHERE revision<? LIMIT 1', (cutoff['revision'],)).fetchone():
        return
    pinned = _retention_references(conn)
    removed = []
    after = 0
    while len(removed) < REVISION_PRUNE_BATCH:
        rows = conn.execute('SELECT revision,body,body_digest FROM notification_policy_revisions WHERE revision>? AND revision<? ORDER BY revision LIMIT ?',
                            (after, cutoff['revision'], REVISION_PRUNE_BATCH)).fetchall()
        if not rows:
            break
        for row in rows:
            after = row['revision']
            if after in pinned:
                continue
            if digest(row['body']) != row['body_digest']:
                raise ValueError('Notification policy revision invalid; no revision cleanup.')
            result = conn.execute('DELETE FROM notification_policy_revisions WHERE revision=? AND body_digest=?', (after,row['body_digest']))
            if result.rowcount != 1:
                raise RuntimeError('Notification policy cleanup changed.')
            removed.append({'revision':after,'digest':row['body_digest']})
            if len(removed) == REVISION_PRUNE_BATCH:
                break
    if removed:
        manager.db.audit(actor, 'notification_policy_prune', 'notification_policy_revisions', canonical(removed))


def _save_storage_transaction(manager, raw, stamp, actor):
    conn = manager.db.conn
    with write_transaction(conn):
        body, expected, revision, seed, recipients = _review_storage(manager, raw)
        if not secrets.compare_digest(stamp, expected):
            raise ValueError("Notification policy review changed; review again.")
        _check_review_authority(manager, seed, recipients)
        actor = str(actor)[:128]
        row = conn.execute("INSERT INTO notification_policy_revisions(seed_digest,body,body_digest,actor,created_ts) VALUES(?,?,?,?,?)",
                           (digest(seed), body, digest(body), actor, time.time()))
        if row.lastrowid is None or row.rowcount != 1:
            raise RuntimeError("Notification policy revision receipt unavailable.")
        manager.db.audit(actor, "notification_policy_save", str(row.lastrowid), canonical({"previous": revision, "digest": digest(body)}))
        _prune_revisions(manager, actor)
        _check_review_authority(manager, seed, recipients)
        saved, saved_revision = _stored_authority(dict(manager.settings), conn, seed)
        if saved != body or saved_revision != "revision:" + str(row.lastrowid) + ":" + digest(body):
            raise ValueError("Notification policy review changed; review again.")
        return row.lastrowid


def save(manager, raw, stamp, actor):
    _require_runtime_backend(manager.db.conn)
    return _save_storage(manager, raw, stamp, actor)


def route(policy,kind,now):
    if kind in ESCALATIONS:
        level=ESCALATIONS.index(kind)
        if level==0:
            return policy["escalation_recipients"],"escalation"
        levels=policy.get("escalation_levels",[])
        return (levels[level-1]["recipients"],"escalation level "+str(level+1)) if level<=len(levels) else ([],"escalation disabled")
    local=datetime.fromtimestamp(now,policy["zone"])
    day=local.date().isoformat()
    if day in policy.get("holidays",{}):
        recipients=policy["holidays"][day]
        return recipients,"holiday" if recipients else "no matching holiday route"
    rotation=policy.get("rotation")
    if rotation is not None:
        elapsed=(local.date()-date.fromisoformat(rotation["anchor"])).days
        if elapsed>=0:
            roster=rotation["roster"]
            return [roster[(elapsed//rotation["days"])%len(roster)]],"on-call rotation"
    minute=local.hour*60+local.minute
    for a,b,recipients in policy["intervals"][local.isoweekday()]:
        if a<=minute<b:
            return recipients,"on-call"
    return policy["fallback"],"fallback" if policy["fallback"] else "no matching on-call route"

def scope_binding(kind,target,*identity):
    """Exact scope incarnation; no authority from a display name alone."""
    return hashlib.sha256(json.dumps([kind,target,*identity],separators=(",",":"),ensure_ascii=True).encode()).hexdigest()

def _sensor_parts(alert):
    key=str(alert.get("correlation_key") or "")
    if not key.startswith("sensor:"):
        return None
    key=key[7:]
    kind=key.split("|",1)[0]
    prefix=kind+"|"+alert["device"]+"|"
    return (kind,key[len(prefix):]) if key.startswith(prefix) else None

def bindings_for_alert(manager,alert):
    """Exact currently selected central scope identities for reviewed editing."""
    from .topology_snapshot import snapshot
    from .site_roster import owner
    from .optional_features import enabled
    conn=manager.db.conn
    with snapshot(conn):
        device=alert["device"]
        dev=manager.inv.get(device)
        if not dev or owner(conn,device):
            return []
        bindings=[]
        if enabled(manager,"policy_inheritance"):
            dp=conn.execute("SELECT group_name FROM monitor_device_policies WHERE device=?",(device,)).fetchone()
            group=dp["group_name"] if dp else ""
            if group and not conn.execute("SELECT 1 FROM group_members WHERE group_name=? AND device_name=?",(group,device)).fetchone():
                raise ValueError("Notification policy membership changed.")
            seen=set()
            while group:
                g=conn.execute("SELECT created FROM groups WHERE name=?",(group,)).fetchone()
                if not g or group in seen or len(seen)>=8:
                    raise ValueError("Invalid notification policy hierarchy.")
                seen.add(group)
                if type(g["created"]) in (int,float) and math.isfinite(g["created"]):
                    bindings.append(("group",group,scope_binding("group",group,g["created"])))
                gp=conn.execute("SELECT parent_name FROM monitor_group_policies WHERE name=?",(group,)).fetchone()
                group=gp["parent_name"] if gp else ""
        bindings.reverse()
        device_binding=None
        if type(dev["created"]) in (int,float) and math.isfinite(dev["created"]):
            device_binding=scope_binding("device",device,dev["host"],dev["created"])
            bindings.append(("device",device,device_binding))
        parts=_sensor_parts(alert)
        if parts and device_binding:
            item=manager.channels.for_device(device,*parts)
            if item:
                bindings.append(("sensor",item["id"],scope_binding("sensor",item["id"],device_binding,item["revision"])))
        return bindings


def effective(manager,policy,alert):
    """Independent fields on the existing explicit central policy tree."""
    if not policy or not policy["scoped"] or not alert:
        return policy
    from .topology_snapshot import snapshot
    with snapshot(manager.db.conn):
        bindings=bindings_for_alert(manager,alert)
        if not bindings:
            return policy
        out={**policy,"scope_sources":{}}
        for kind,target,binding in bindings:
            entry=policy["scoped"].get((kind,target))
            if entry and entry["binding"]==binding:
                for field in sorted(FIELDS):
                    if field in entry:
                        out[field]=entry[field]
                        out["scope_sources"][field]=kind+":"+target
        validated=parse(manager.settings,canonical({k:out[k] for k in FIELDS if k in out}))
        return {**out,**{k:validated[k] for k in FIELDS|{"zone","intervals"} if k in validated}}

def down_delay(lifecycle,alert,now,seconds,*,since=None):
    return _linked_delay(lifecycle,alert,now,seconds,since=since)

def recovery_delay(lifecycle,alert,now,seconds,*,since=None):
    return _linked_delay(lifecycle,alert,now,seconds,since=since,recovery=True)

def _linked_delay(lifecycle,alert,now,seconds,*,since=None,recovery=False):
    """Return 'ready', 'wait', 'closed' or 'not-applicable'.

    Independent of alert age: agree only on retained, exact, linked Down samples.
    No extrapolation to now, no use of Site or legacy scalar history.
    """
    if not seconds or not alert:
        return "not-applicable"
    parts=_sensor_parts(alert)
    from . import availability_reports as availability
    if not parts or parts[0] not in availability.SUPPORTED:
        return "not-applicable"
    manager=lifecycle.manager
    from .site_roster import owner
    from .topology_snapshot import snapshot
    from .service_channels import current
    conn=manager.db.conn
    with snapshot(conn):
        device=alert["device"]
        if owner(conn,device):
            return "not-applicable"
        if recovery:
            if alert["state"]!="RESOLVED" or alert.get("resolved_by")!="sensor-recovery" or alert.get("resolved_ts") is None:
                return "not-applicable"
            if lifecycle.db.active_operational_alert_for_correlation(alert["correlation_key"]):
                return "closed"
        elif alert["state"]=="RESOLVED":
            return "closed"
        kind,resource=parts
        sample=manager.ping.current(device,now) if kind=="network.ping" else current(manager,device,kind,resource,now)
        if not sample or sample["state"] not in {"up","down"}:
            return "wait"
        # A firing threshold while availability is Up is not a Down alert.
        if recovery and sample["state"]!="up":
            return "wait"
        if not recovery and sample["state"]=="up":
            return "not-applicable"
        if lifecycle.active_maintenance(device,now) or manager.sensor_dependencies.decision(alert["correlation_key"][7:],device,now) or lifecycle.db.active_operational_suppressions(device,now) or availability.recovery_wait(manager,alert["correlation_key"],device,now):
            return "wait"
        item=sample.get("item") or {}
        dev=manager.inv.get(device)
        if not dev or item.get("source_key")!=str(getattr(manager,"cluster_owner_id","controller"))[:256]:
            return "wait"
        origin=alert["resolved_ts"] if recovery else alert["first_ts"]
        boundary=max(origin,since if since is not None else origin)
        desired="UP" if recovery else "DOWN"
        observed=sample["observed_at"]
        anchor=item.get("evaluation",{}).get("sla_sample_id")
        if not anchor or observed-seconds<boundary:
            return "wait"
        # Need one predecessor at/before threshold. All retained observations
        # in the examined span participate, including ambiguous timestamps.
        left=observed-seconds
        rows=conn.execute("SELECT sample_id,observed_at,payload FROM sensor_channel_samples WHERE sensor_key=? AND observed_at>=? AND observed_at<=? ORDER BY observed_at,sample_id LIMIT 513",(item["id"],left,observed)).fetchall()
        if len(rows)>512:
            return "wait"
        if not rows or rows[0]["observed_at"]>left:
            before=conn.execute("SELECT sample_id,observed_at,payload FROM sensor_channel_samples WHERE sensor_key=? AND observed_at<? AND observed_at>=? ORDER BY observed_at DESC,sample_id DESC LIMIT 2",(item["id"],left,max(boundary,left-259200))).fetchall()
            # Include all possible duplicates of the immediate predecessor.
            if before:
                rows=[r for r in reversed(before) if r["observed_at"]==before[0]["observed_at"]]+list(rows)
        groups=availability._groups(rows)
        if len(groups)<2 or groups[0][0]>left or groups[-1][0]!=observed:
            return "wait"
        last=groups[-1][1]
        if not last or last["sample_id"]!=anchor or last["device_binding"]!=availability._binding(device,dev["host"],dev["created"]):
            return "wait"
        for (a,x),(b,y) in zip(groups,groups[1:]):
            if a<boundary or not availability._linked(a,x,b,y) or x["state"]!=desired or y["state"]!=desired:
                return "wait"
        try:
            pauses=availability.historical_pauses(conn,rows,groups[0][0],observed,device_created=dev["created"])
        except ValueError:
            return "wait"
        return "wait" if pauses else "ready"


def firing(lifecycle,alert,now):
    """Require known, current, exact Sensor condition; never a bare event age."""
    if not alert or alert["state"]!="OPEN":
        return False
    key=str(alert.get("correlation_key") or "")
    if not key.startswith("sensor:"):
        return False
    key=key[7:]
    kind=key.split("|",1)[0]
    prefix=kind+"|"+alert["device"]+"|"
    if not key.startswith(prefix):
        return False
    row=lifecycle.db.conn.execute("SELECT status FROM sensors WHERE device=? AND sensor_type=? AND resource=?",
                                  (alert["device"],kind,key[len(prefix):])).fetchone()
    from .availability_reports import recovery_wait
    return bool(row and row["status"] in {"WARNING","CRITICAL"} and
                not recovery_wait(lifecycle.manager,key,alert["device"],now) and
                lifecycle._sensor_current(key,alert["device"],now,require_known=True) and
                lifecycle._link_admitted("sensor:"+key,alert["device"]) and
                not lifecycle.manager.sensor_dependencies.decision(key,alert["device"],now) and
                not lifecycle.db.active_operational_suppressions(alert["device"],now))

def _latest_open(conn,alert_id):
    row=conn.execute("SELECT * FROM notification_deliveries WHERE alert_id=? AND kind='ALERT_OPEN' ORDER BY id DESC LIMIT 1",(alert_id,)).fetchone()
    return dict(row) if row else None

def _tracked_sent(conn,row):
    if not row or row["state"]!="SENT":
        return False
    receipts=conn.execute("SELECT state FROM notification_recipient_receipts WHERE delivery_id=? LIMIT 33",(row["id"],)).fetchall()
    return bool(receipts and len(receipts)<=32 and all(r["state"]=="ACCEPTED" for r in receipts))

def _escalation_sent(conn,row,opening):
    """Verified predecessor in the same transport lane, not an operator report."""
    if not row or row['state']!='SENT':
        return False
    from .notification_https import independent_marker
    anchor=independent_marker(conn,opening['id'])
    marker=independent_marker(conn,row['id'])
    if not anchor:
        return not marker and _tracked_sent(conn,row)
    if not marker or marker['alias']!=anchor['alias'] or marker['config_proof']!=anchor['config_proof']:
        return False
    from .notification_https import planned_marker, marker_aliases
    if planned_marker(marker):
        full=conn.execute('SELECT kind FROM notification_deliveries WHERE id=?',(row['id'],)).fetchone()
        aliases=marker_aliases(marker,full['kind']) if full else []
        if conn.execute('SELECT 1 FROM notification_recipient_receipts WHERE delivery_id=? LIMIT 1',(row['id'],)).fetchone():
            return False
        children=conn.execute("SELECT alias,state,attempts FROM notification_https_deliveries WHERE delivery_id=?",(row['id'],)).fetchall()
        if not aliases or set(aliases)!={r['alias'] for r in children} or any(r['state']!='ACCEPTED' for r in children):
            return False
        return all(conn.execute("SELECT 1 FROM notification_https_attempts WHERE delivery_id=? AND alias=? AND attempt=? AND state='ACCEPTED' AND completed_ts IS NOT NULL",(row['id'],r['alias'],r['attempts'])).fetchone() for r in children)

    if conn.execute('SELECT 1 FROM notification_recipient_receipts WHERE delivery_id=? LIMIT 1',(row['id'],)).fetchone():
        return False
    accepted=conn.execute("""SELECT h.route_proof FROM notification_https_deliveries h
        JOIN notification_https_attempts a ON a.delivery_id=h.delivery_id AND a.alias=h.alias AND a.attempt=h.attempts
        JOIN notification_deliveries d ON d.id=h.delivery_id AND d.attempts=h.attempts
        WHERE h.delivery_id=? AND h.alias=? AND h.state='ACCEPTED' AND a.state='ACCEPTED' AND a.completed_ts IS NOT NULL""",(row['id'],marker['alias'])).fetchone()
    prior=conn.execute('SELECT route_proof FROM notification_https_deliveries WHERE delivery_id=? AND alias=?',(opening['id'],anchor['alias'])).fetchone()
    return bool(accepted and prior and accepted['route_proof']==prior['route_proof'])


def escalation_offsets(conn,policy,opening):
    from .notification_https import independent_marker, planned_marker
    marker=independent_marker(conn,opening['id'])
    if planned_marker(marker) and 'https_escalation_seconds' in policy:
        return policy['https_escalation_seconds']
    return [policy['escalation_seconds']]+[level['after_seconds'] for level in policy.get('escalation_levels',[])]


def followup_current(lifecycle,row,alert,now,policy):
    if not firing(lifecycle,alert,now):
        return False
    opening=_latest_open(lifecycle.db.conn,alert["id"])
    if not (opening and opening["state"]=="SENT" and opening["id"]<row["id"] and opening["sent_ts"] is not None and opening["sent_ts"]<=now):
        return False
    from .notification_https import independent_marker, planned_marker
    planned=planned_marker(independent_marker(lifecycle.db.conn,opening['id']))
    if planned and not _escalation_sent(lifecycle.db.conn,opening,opening):
        return False
    if row["kind"] in ESCALATIONS:
        index=ESCALATIONS.index(row["kind"])
        if planned:
            offsets=escalation_offsets(lifecycle.db.conn,policy,opening)
            if index>=len(offsets) or not offsets[index] or now-opening['sent_ts']<offsets[index]:
                return False
            for predecessor in ESCALATIONS[:index]:
                prior=lifecycle.db.conn.execute("SELECT id,state FROM notification_deliveries WHERE alert_id=? AND id>? AND id<? AND kind=? ORDER BY id DESC LIMIT 1",(alert['id'],opening['id'],row['id'],predecessor)).fetchone()
                if not _escalation_sent(lifecycle.db.conn,prior,opening):
                    return False
            return True
        if index==0:
            return bool(policy["escalation_seconds"] and now-opening["sent_ts"]>=policy["escalation_seconds"])
        levels=policy.get("escalation_levels",[])
        if not policy.get("recipient_receipts") or index>len(levels) or now-opening["sent_ts"]<levels[index-1]["after_seconds"]:
            return False
        if not _escalation_sent(lifecycle.db.conn,opening,opening):
            return False
        for predecessor in ESCALATIONS[:index]:
            prior=lifecycle.db.conn.execute("SELECT id,state FROM notification_deliveries WHERE alert_id=? AND id>? AND id<? AND kind=? ORDER BY id DESC LIMIT 1",(alert["id"],opening["id"],row["id"],predecessor)).fetchone()
            if not _escalation_sent(lifecycle.db.conn,prior,opening):
                return False
        return True
    count=lifecycle.db.conn.execute("SELECT COUNT(*) AS n FROM notification_deliveries WHERE alert_id=? AND id>? AND id<=? AND kind='ALERT_REMINDER'",
                                      (alert["id"],opening["id"],row["id"])).fetchone()["n"]
    prior=lifecycle.db.conn.execute("SELECT MAX(COALESCE(last_attempt_ts,created_ts)) AS ts FROM notification_deliveries WHERE alert_id=? AND id>? AND id<? AND kind IN ('ALERT_REMINDER','ALERT_ESCALATION','ALERT_ESCALATION_2','ALERT_ESCALATION_3')",
                                     (alert["id"],opening["id"],row["id"])).fetchone()["ts"]
    last=max(opening["sent_ts"],prior if prior is not None else opening["sent_ts"])
    return bool(count<=policy["max_repeats"] and now-last>=policy["repeat_seconds"])

def queue_due(lifecycle,policy,now):
    """One follow-up per alert/tick, at most 32 candidates; no missed-day replay."""
    conn=lifecycle.db.conn
    # Policy-routed delivery (and so follow-up queuing) stays SQLite-only;
    # on PostgreSQL the delivery worker holds alert email under a policy.
    if getattr(conn,"dialect","sqlite")!="sqlite" or not policy:
        return []
    if not policy["scoped"] and not policy["max_repeats"] and not policy["escalation_seconds"] and not policy.get("https_escalation_seconds"):
        return []
    result=[]
    with write_transaction(conn):
        # Newest successful opening only; bounded candidate list. Pending work
        # is not duplicated; terminal attempts count toward the repeat budget.
        cursor=getattr(lifecycle,"_notification_policy_cursor",0)
        candidates=conn.execute("""
            SELECT a.* FROM operational_alerts a
            WHERE a.state='OPEN' AND a.id>? AND EXISTS (
                SELECT 1 FROM notification_deliveries n WHERE n.alert_id=a.id
                AND n.kind='ALERT_OPEN' AND n.state='SENT' AND n.sent_ts<=?)
            ORDER BY a.id LIMIT 32""",(cursor,now-60 if policy["scoped"] or policy.get("https_escalation_seconds") else now-min(policy["repeat_seconds"],policy["escalation_seconds"] or policy["repeat_seconds"]))).fetchall()
        lifecycle._notification_policy_cursor=candidates[-1]["id"] if len(candidates)==32 else 0
        for candidate in candidates:
            alert=dict(candidate)
            try:
                active_policy=effective(lifecycle.manager,policy,alert)
            except (ValueError,TypeError,RecursionError,OverflowError):
                continue
            opening=_latest_open(conn,alert["id"])
            if not opening or opening["state"]!="SENT" or opening["sent_ts"] is None or opening["sent_ts"]>now or not firing(lifecycle,alert,now):
                continue
            if lifecycle.active_maintenance(alert["device"],now):
                continue
            from .notification_pauses import active
            if active(lifecycle.manager,alert["correlation_key"],alert["device"],now):
                continue
            rows=conn.execute("SELECT * FROM notification_deliveries WHERE alert_id=? AND id>? AND kind IN ('ALERT_REMINDER','ALERT_ESCALATION','ALERT_ESCALATION_2','ALERT_ESCALATION_3') ORDER BY id LIMIT 7",(alert["id"],opening["id"])).fetchall()
            if len(rows)>=7 or any(r["state"] in {"PENDING","RETRY"} for r in rows):
                continue
            kind=None
            from .notification_https import independent_marker, planned_marker
            if planned_marker(independent_marker(conn,opening['id'])) and not _escalation_sent(conn,opening,opening):
                continue
            offsets=escalation_offsets(conn,active_policy,opening)
            for index,offset in enumerate(offsets):
                if not offset or now-opening["sent_ts"]<offset:
                    break
                if index and not _escalation_sent(conn,opening,opening):
                    break
                candidate_kind=ESCALATIONS[index]
                previous=[r for r in rows if r["kind"]==candidate_kind]
                if previous:
                    if any(r["state"]!="SENT" for r in previous) or (index+1<len(offsets) and not all(_escalation_sent(conn,r,opening) for r in previous)):
                        break
                    continue
                kind=candidate_kind
                break
            if kind is None and sum(r["kind"]=="ALERT_REMINDER" for r in rows)<active_policy["max_repeats"]:
                last=max([opening["sent_ts"]]+[float(r["last_attempt_ts"] or r["created_ts"]) for r in rows])
                if now-last>=active_policy["repeat_seconds"]:
                    kind="ALERT_REMINDER"
            if kind:
                item=lifecycle.db.enqueue_notification(kind,now,alert_id=alert["id"])
                lifecycle.db.audit("notification-policy","notification_followup_queued",str(item["id"]),kind)
                result.append(item)
    return result
