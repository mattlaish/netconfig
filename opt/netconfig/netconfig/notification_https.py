"""Opt-in, fixed-route HTTPS companion delivery after confirmed SMTP submission.
No generic HTTP proxy, arbitrary event body, redirect or replay of uncertain sends.
"""
import http.client
import ipaddress
import json
import os
import re
import socket
import ssl
import subprocess
import sys
import time
from urllib.parse import urlsplit
from . import notification_policy as policy
from .storage_transactions import write_transaction
from .workspaces import enabled

ENV = 'NETCONFIG_NOTIFICATION_HTTPS'
ALIAS = re.compile(r'[A-Z][A-Z0-9_-]{0,23}')
HOST = re.compile(r'(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z](?:[a-z0-9-]{0,61}[a-z0-9])?')
KINDS = {'webhook', 'slack', 'teams'}


def routes():
    raw = os.environ.get(ENV)
    if not raw:
        return {}
    from .trusted_https import strict_json
    if len(raw)>4096:
        raise ValueError('Invalid HTTPS integration configuration')
    items = strict_json(raw)
    if not isinstance(items,dict) or len(items)>3:
        raise ValueError('Invalid HTTPS integration configuration')
    for alias, item in items.items():
        if not ALIAS.fullmatch(alias) or not isinstance(item,dict) or set(item)!={'kind','host'}:
            raise ValueError('Invalid HTTPS integration route')
        kind,host=item['kind'],item['host']
        if not isinstance(kind,str) or kind not in KINDS or not isinstance(host,str) or not HOST.fullmatch(host):
            raise ValueError('Invalid HTTPS integration route')
        if kind=='slack' and host!='hooks.slack.com':
            raise ValueError('Slack host refused')
        if kind=='teams' and not host.endswith(('.logic.azure.com','.api.powerplatform.com','.webhook.office.com')):
            raise ValueError('Teams host refused')
    return items


def endpoint(alias,url):
    route=routes().get(alias)
    if not route or not isinstance(url,str) or not 1<=len(url)<=4096 or not url.isascii() or any(ord(c)<=32 or ord(c)==127 or c=='\\' for c in url):
        raise ValueError('HTTPS endpoint refused')
    p=urlsplit(url)
    if p.scheme!='https' or p.netloc!=route['host'] or not p.path.startswith('/') or p.path.startswith('//') or p.fragment or p.username or p.password:
        raise ValueError('HTTPS endpoint refused')
    if route['kind']=='slack' and (p.query or not re.fullmatch(r'/services/[A-Za-z0-9]+/[A-Za-z0-9]+/[A-Za-z0-9]+',p.path)):
        raise ValueError('Slack endpoint refused')
    return route['kind'],p.hostname,p.path+('?' + p.query if p.query else '')


def enabled_here(manager):
    return (getattr(manager.db.conn,'dialect','sqlite') in {'sqlite','postgres'} and enabled(manager.settings,'alerts')
            and bool(manager.settings.get('operational_notifications_enabled')))


def snapshot(alert):
    return policy.digest(policy.canonical([alert[k] for k in ('id','event_id','first_ts','correlation_key','device','state','resolved_ts','severity','last_ts','last_event_id')]))


def cycle_current(lifecycle,delivery,alert):
    latest=policy._latest_open(lifecycle.db.conn,alert['id'])
    if not latest or latest['id']>delivery['id']:
        return False
    if delivery['kind']=='ALERT_RESOLVED':
        return alert['state']=='RESOLVED' and not lifecycle.db.active_operational_alert_for_correlation(alert['correlation_key'])
    return alert['state'] in ('OPEN','ACKNOWLEDGED') and (delivery['kind']=='ALERT_OPEN' or alert['state']=='OPEN')


def authority(manager):
    raw,revision=policy._authority(manager.settings,manager.db.conn)
    return policy.digest(policy.canonical([raw,revision,manager.settings.get('smtp_to')]))


def claim_current(manager,delivery,alert):
    """Require the actual tracked admission authority, not a newly selected policy."""
    conn=manager.db.conn
    raw,revision=policy._authority(manager.settings,conn)
    if raw is None:
        return False
    p=policy.effective(manager,policy.parse(manager.settings,raw),alert)
    r=conn.execute("SELECT detail FROM audit WHERE action='notification_route_authority' AND target=? ORDER BY id DESC LIMIT 1",(str(delivery['id']),)).fetchone()
    if not r:
        return False
    saved=json.loads(r['detail'])
    return (saved.get('attempt')==delivery['attempts'] and saved.get('authority')==revision
            and saved.get('policy_digest')==policy.digest(raw)
            and saved.get('effective_digest')==policy.digest(policy.canonical({k:p[k] for k in policy.FIELDS if k in p})))


def companion_authority(manager):
    """Non-secret exact companion selection at SMTP claim; invalid config cannot authorize a send."""
    try:
        configured=routes()
        proofs={}
        if configured:
            with manager.vault.guard():
                for alias in configured:
                    try:
                        _,proof=manager.vault.notification_endpoint(alias)
                        proofs[alias]=proof
                    except (ValueError,KeyError,RuntimeError,OSError):
                        proofs[alias]=None
        return policy.digest(policy.canonical([configured,proofs])),proofs
    except (ValueError,TypeError,KeyError,RuntimeError,OSError):
        return None,{}


def stage(lifecycle,row,now,alert_before):
    """Called only for a newly completed tracked SMTP SENT, never scan old SENT rows."""
    manager=lifecycle.manager; conn=manager.db.conn
    if not enabled_here(manager) or not os.environ.get(ENV) or row['state']!='SENT' or row['kind'] not in policy.ALERT_KINDS:
        return
    try:
        configured=routes()
        with write_transaction(conn):
            suffix=' FOR UPDATE' if getattr(conn,'dialect','sqlite')=='postgres' else ''
            live=conn.execute('SELECT * FROM notification_deliveries WHERE id=?'+suffix,(row['id'],)).fetchone()
            if not live or live['state']!='SENT' or live['attempts']!=row['attempts'] or not policy._tracked_sent(conn,live):
                return
            alert=lifecycle.get(live['alert_id'])
            if not alert or not alert_before or snapshot(alert)!=snapshot(alert_before) or not cycle_current(lifecycle,live,alert) or not claim_current(manager,live,alert):
                return
            stamp=authority(manager)
            claim=conn.execute("SELECT detail FROM audit WHERE action='notification_route_authority' AND target=? ORDER BY id DESC LIMIT 1",(str(row['id']),)).fetchone()
            companion,proofs=companion_authority(manager)
            if companion is None or not claim or json.loads(claim['detail']).get('companion_proof')!=companion:
                manager.db.audit('notification-https','notification_https_stage_refused',str(row['id']),'Companion authority changed during SMTP')
                return
            for alias in configured:
                try:
                    url,proof=manager.vault.notification_endpoint(alias)
                    kind,_,_=endpoint(alias,url)
                    if proofs.get(alias)!=proof:
                        raise ValueError('Companion credential authority changed')
                except (ValueError,KeyError,RuntimeError,OSError):
                    manager.db.audit('notification-https','notification_https_unavailable',str(row['id']),alias)
                    continue
                conn.execute('''INSERT OR IGNORE INTO notification_https_deliveries
                    (delivery_id,alias,kind,route_proof,policy_proof,alert_proof,state,attempts,next_ts,created_ts)
                    VALUES(?,?,?,?,?,?,'PENDING',0,?,?)''',(row['id'],alias,kind,proof,stamp,snapshot(alert),now,now))
    except (ValueError,TypeError,RuntimeError,OSError,KeyError):
        manager.db.audit('notification-https','notification_https_stage_refused',str(row['id']),'Configuration or credential unavailable')


# Explicit fixed-route OS delegation. An absent value keeps companion-only mode.
INDEPENDENT_ENV = 'NETCONFIG_NOTIFICATION_HTTPS_ONLY'


def independent_alias():
    alias=os.environ.get(INDEPENDENT_ENV)
    if alias is None:
        return None
    if alias=='@policy':
        return alias
    if not ALIAS.fullmatch(alias) or alias not in routes():
        raise ValueError('Independent HTTPS route unavailable')
    return alias


def planned_marker(marker):
    return bool(marker and marker['alias'].startswith('@policy:'))


def marker_aliases(marker,kind):
    if not planned_marker(marker):
        return [marker['alias']]
    try:
        plan=json.loads(marker['alias'][8:])
        aliases=plan.get(kind,plan['default'])
        if not isinstance(aliases,list) or not 1<=len(aliases)<=3 or any(not isinstance(a,str) or not ALIAS.fullmatch(a) for a in aliases) or len(set(aliases))!=len(aliases):
            return []
        return aliases
    except (ValueError,TypeError,KeyError,AttributeError):
        return []


def route_plan(manager,alert):
    """Bind every endpoint in the effective plan, including future escalation levels."""
    raw,_=policy._authority(manager.settings,manager.db.conn)
    current=policy.effective(manager,policy.parse(manager.settings,raw),alert)
    plan=current.get('https_routes')
    if not plan:
        raise ValueError('Reviewed HTTPS route plan required')
    proofs={}
    with manager.vault.guard():
        for alias in sorted({a for group in plan.values() for a in group}):
            url,proof=manager.vault.notification_endpoint(alias)
            kind,_,_=endpoint(alias,url)
            proofs[alias]=(kind,proof)
    marker='@policy:'+policy.canonical(plan)
    stamp=policy.digest(policy.canonical([marker,routes(),authority(manager),proofs,{k:current[k] for k in policy.FIELDS if k in current},current.get('scope_sources',{})]))
    return marker,stamp,proofs


def independent_proof(manager,alert):
    alias=independent_alias()
    if alias is None:
        raise ValueError('Independent HTTPS route disabled')
    if alias=='@policy':
        return route_plan(manager,alert)[1]
    raw,_=policy._authority(manager.settings,manager.db.conn)
    current=policy.effective(manager,policy.parse(manager.settings,raw),alert)
    effective={k:current[k] for k in policy.FIELDS if k in current}
    return policy.digest(policy.canonical([alias,routes(),authority(manager),effective,current.get("scope_sources",{})]))


def independent_marker(conn,ident):
    return conn.execute('SELECT * FROM notification_https_independent WHERE delivery_id=?',(ident,)).fetchone()


def independent_current(lifecycle,row,alert,now):
    manager=lifecycle.manager
    if not alert or not enabled_here(manager) or not cycle_current(lifecycle,row,alert):
        raise ValueError('Independent alert no longer current')
    raw,_=policy._authority(manager.settings,manager.db.conn)
    if raw is None:
        raise ValueError('Reviewed notification policy required')
    current=policy.effective(manager,policy.parse(manager.settings,raw),alert)
    from .notification_pauses import active
    if lifecycle.active_maintenance(alert['device'],now) or active(manager,alert['correlation_key'],alert['device'],now):
        return False
    if not lifecycle._sensor_current(alert['correlation_key'],alert['device'],now):
        raise ValueError('Sensor no longer current')
    if row['kind']=='ALERT_OPEN':
        if not lifecycle._link_admitted(alert['correlation_key'],alert['device']):
            raise ValueError('Opening no longer admitted')
        verdict=policy.down_delay(lifecycle,alert,now,current['down_delay_seconds'],since=row['created_ts'])
    elif row['kind']=='ALERT_RESOLVED':
        verdict=policy.recovery_delay(lifecycle,alert,now,current['recovery_delay_seconds'],since=row['created_ts'])
    elif row['kind'] in policy.FOLLOWUPS:
        if not policy.followup_current(lifecycle,row,alert,now,current):
            raise ValueError('Follow-up no longer current')
        verdict='ready'
    else:
        raise ValueError('Unsupported independent delivery')
    if verdict=='closed':
        raise ValueError('Delivery superseded')
    if policy.route(current,row['kind'],now)[1]=='no matching holiday route':
        return False
    return verdict!='wait'


def stage_independent(lifecycle,row,now):
    """One fixed HTTPS alias per alert delivery, atomically staged before any I/O."""
    manager=lifecycle.manager; db=manager.db; conn=db.conn
    from .notification_receipts import records,cancel
    with write_transaction(conn):
        live=conn.execute('SELECT * FROM notification_deliveries WHERE id=?',(row['id'],)).fetchone()
        if not live or live['state'] not in ('PENDING','RETRY') or live['next_attempt_ts']>now:
            return None
        if live['attempts'] or records(conn,row['id']) or independent_marker(conn,row['id']):
            cancel(conn,row['id'])
            return db.update_notification(row['id'],'FAILED',live['attempts'],now,error='Existing attempt cannot change transport')
        alert=lifecycle.get(live['alert_id'])
        alias=independent_alias()
        if alias is None or not independent_current(lifecycle,live,alert,now):
            return db.defer_notification(row['id'],now,now+60,'Independent HTTPS authority or evidence unavailable')
        raw,revision=policy._authority(manager.settings,conn)
        policy_digest=policy.digest(raw) if raw is not None else None
        revision_proof=policy.digest(policy.canonical([raw,revision,manager.settings.get('smtp_to')]))
        # Existing single-alias markers remain byte-compatible. Planned routes
        # bind every future endpoint, not just the currently selected subset.
        if alias=='@policy':
            marker,stamp,proofs=route_plan(manager,alert)
            selected=marker_aliases({'alias':marker},live['kind'])
        else:
            marker=alias; stamp=independent_proof(manager,alert)
            url,proof=manager.vault.notification_endpoint(alias)
            kind,_,_=endpoint(alias,url)
            proofs={alias:(kind,proof)};selected=[alias]
        opening=policy._latest_open(conn,alert['id'])
        if live['kind']!='ALERT_OPEN' and opening:
            prior=independent_marker(conn,opening['id'])
            if not prior or prior['alias']!=marker or prior['config_proof']!=stamp:
                return db.update_notification(row['id'],'SUPPRESSED',0,now,error='Opening transport or policy differs')
            if not planned_marker(prior):
                previous=conn.execute('SELECT route_proof FROM notification_https_deliveries WHERE delivery_id=? AND alias=?',(opening['id'],alias)).fetchone()
                if not previous or previous['route_proof']!=proofs[alias][1]:
                    return db.update_notification(row['id'],'SUPPRESSED',0,now,error='Opening credential authority differs')
        if authority(manager)!=revision_proof:
            raise ValueError('Independent HTTPS policy authority changed during staging')
        conn.execute('INSERT INTO notification_https_independent(delivery_id,alias,config_proof) VALUES(?,?,?)',(row['id'],marker,stamp))
        for selected_alias in selected:
            kind,proof=proofs[selected_alias]
            conn.execute("""INSERT INTO notification_https_deliveries
                (delivery_id,alias,kind,route_proof,policy_proof,alert_proof,state,attempts,next_ts,created_ts)
                VALUES(?,?,?,?,?,?,'PENDING',0,?,?)""",(row['id'],selected_alias,kind,proof,revision_proof,snapshot(alert),now,now))
        result=db.update_notification(row['id'],'FAILED',0,now,error='Independent HTTPS staged; endpoint acceptance not established')
        # Retention identity only; the existing configuration proof remains the
        # execution authority and no delivery or retry semantics change.
        if authority(manager)!=revision_proof:
            raise ValueError('Independent HTTPS policy authority changed during staging')
        policy.validate_revision_reference(conn,revision,policy_digest)
        db.audit('notification-https','notification_https_policy_reference',str(row['id']),
                 policy.canonical({'authority':revision,'policy_digest':policy_digest}))
        db.audit('notification-https','notification_https_independent_staged',str(row['id']),marker+' '+stamp)
        return result


def payload(kind,delivery,alert):
    # Intentionally exclude raw event text, device hostname, recipient and tokens.
    data={'delivery_id':delivery['id'],'alert_id':alert['id'],'kind':delivery['kind'],'severity':alert['severity']}
    text='NetConfig '+data['kind']+' / '+str(data['severity'])+' / alert '+str(data['alert_id'])+' / delivery '+str(data['delivery_id'])
    if kind=='slack':
        return {'text':text,'mrkdwn':False,'unfurl_links':False,'unfurl_media':False}
    if kind=='teams':
        return {'type':'message','attachments':[{'contentType':'application/vnd.microsoft.card.adaptive','contentUrl':None,
                  'content':{'$schema':'http://adaptivecards.io/schemas/adaptive-card.json','type':'AdaptiveCard','version':'1.2','body':[{'type':'TextBlock','text':text,'wrap':True}]}}]}
    return data


def _worker_request(kind,host,path,body):
    # Resolve once; connect only to a verified public address with TLS SNI for the
    # exact approved hostname. No proxy env, no IP-literal URL or redirect.
    addresses=socket.getaddrinfo(host,443,type=socket.SOCK_STREAM)
    if not addresses or any(not ipaddress.ip_address(a[4][0]).is_global or ipaddress.ip_address(a[4][0]).is_multicast for a in addresses):
        return ['REFUSED',None,None]
    address=addresses[0][4][0]
    context=ssl.create_default_context();context.minimum_version=ssl.TLSVersion.TLSv1_2
    conn=http.client.HTTPSConnection(host,443,timeout=3,context=context)
    conn._create_connection=lambda _address,timeout,source_address=None: socket.create_connection((address,443),timeout,source_address)
    conn.auto_open=False
    try:
        conn.connect()
        conn.request('POST',path,json.dumps(body,ensure_ascii=True,allow_nan=False).encode(),headers={'Content-Type':'application/json','Accept-Encoding':'identity'})
        with conn.getresponse() as r:
            status=r.status
            if status==429 and kind=='slack':
                delay=r.getheader('Retry-After','')
                if re.fullmatch(r'[0-9]{1,4}',delay) and 1<=int(delay)<=3600:
                    return ['RATE_LIMIT',429,max(60,int(delay))]
                return ['REFUSED',429,None]
            if status in (400,401,403,404,410,413,422,429):
                return ['REFUSED',status,None]
            if kind=='slack':
                if status==200 and r.read(65)==b'ok':
                    return ['ACCEPTED',status,None]
            elif 200<=status<300:
                return ['ACCEPTED',status,None]
            return ['UNKNOWN',status,None]
    finally:
        conn.close()


def send(kind,host,path,body):
    """Hard wall deadline including DNS; credential path only through stdin."""
    try:
        env={k:os.environ[k] for k in ('PATH','PYTHONPATH','LANG','LC_ALL') if k in os.environ}
        result=subprocess.run([sys.executable,'-m','netconfig.notification_https'],input=json.dumps([kind,host,path,body]),
                              capture_output=True,text=True,timeout=10,env=env,check=False)
        if result.returncode or len(result.stdout)>128:
            return ('UNKNOWN',None,None)
        state,status,delay=json.loads(result.stdout)
        if state not in {'ACCEPTED','REFUSED','UNKNOWN','RATE_LIMIT'} or (status is not None and (type(status) is not int or not 100<=status<=599)):
            return ('UNKNOWN',None,None)
        if state=='RATE_LIMIT' and (kind!='slack' or status!=429 or type(delay) is not int or not 60<=delay<=3600):
            return ('UNKNOWN',None,None)
        return state,status,delay
    except (OSError,ValueError,TypeError,subprocess.TimeoutExpired):
        return ('UNKNOWN',None,None)


def process(lifecycle,now,limit=3):
    manager=lifecycle.manager; conn=manager.db.conn
    if not enabled_here(manager) or not os.environ.get(ENV):
        return
    for item in conn.execute("SELECT * FROM notification_https_deliveries WHERE state IN ('PENDING','RETRY') AND next_ts<=? ORDER BY next_ts,delivery_id,alias LIMIT ?",(now,min(3,max(1,limit)))).fetchall():
        ident,alias=item['delivery_id'],item['alias']
        with write_transaction(conn):
            suffix=' FOR UPDATE' if getattr(conn,'dialect','sqlite')=='postgres' else ''
            live=conn.execute('SELECT * FROM notification_https_deliveries WHERE delivery_id=? AND alias=?'+suffix,(ident,alias)).fetchone()
            if not live or live['state'] not in ('PENDING','RETRY') or live['next_ts']>now:
                continue
            try:
                if not enabled_here(manager) or not os.environ.get(ENV):
                    return
                delivery=conn.execute('SELECT * FROM notification_deliveries WHERE id=?',(ident,)).fetchone()
                alert=lifecycle.get(delivery['alert_id']) if delivery else None
                url,proof=manager.vault.notification_endpoint(alias)
                kind,host,path=endpoint(alias,url)
                marker=independent_marker(conn,ident)
                if (not alert or proof!=live['route_proof'] or kind!=live['kind']
                    or authority(manager)!=live['policy_proof'] or snapshot(alert)!=live['alert_proof']
                    or not 0<=now-live['created_ts']<=3600 or live['attempts']>=3
                    or not cycle_current(lifecycle,delivery,alert)):
                    raise ValueError('Stale route or alert')
                if marker:
                    if delivery['state']!='FAILED' or alias not in marker_aliases(marker,delivery['kind']) or marker['config_proof']!=independent_proof(manager,alert) or (planned_marker(marker) and independent_alias()!='@policy'):
                        raise ValueError('Independent route changed')
                    if planned_marker(marker):
                        children=conn.execute('SELECT alias FROM notification_https_deliveries WHERE delivery_id=?',(ident,)).fetchall()
                        if set(marker_aliases(marker,delivery['kind']))!={r['alias'] for r in children}:
                            raise ValueError('Independent HTTPS route membership differs')
                    if not independent_current(lifecycle,delivery,alert,now):
                        conn.execute('UPDATE notification_https_deliveries SET next_ts=? WHERE delivery_id=? AND alias=?',(now+60,ident,alias))
                        continue
                elif delivery['state']!='SENT' or not policy._tracked_sent(conn,delivery) or not claim_current(manager,delivery,alert):
                    raise ValueError('Companion SMTP authority changed')
                from .notification_pauses import active
                if lifecycle.active_maintenance(alert['device'],now) or active(manager,alert['correlation_key'],alert['device'],now):
                    conn.execute('UPDATE notification_https_deliveries SET next_ts=? WHERE delivery_id=? AND alias=?',(now+60,ident,alias))
                    continue
                if not lifecycle._sensor_current(alert['correlation_key'],alert['device'],now):
                    raise ValueError('Sensor no longer current')
                body=payload(kind,delivery,alert)
            except (ValueError,TypeError,RuntimeError,KeyError,OSError):
                conn.execute("UPDATE notification_https_deliveries SET state='SUPPRESSED' WHERE delivery_id=? AND alias=?",(ident,alias))
                if independent_marker(conn,ident):
                    lifecycle.db.update_notification(ident,'FAILED',max(live['attempts'],conn.execute('SELECT attempts FROM notification_deliveries WHERE id=?',(ident,)).fetchone()['attempts']),now,error='Independent HTTPS authority no longer current')
                continue
            attempt=live['attempts']+1
            conn.execute("UPDATE notification_https_deliveries SET state='UNKNOWN',attempts=? WHERE delivery_id=? AND alias=?",(attempt,ident,alias))
            if marker:
                lifecycle.db.update_notification(ident,'FAILED',max(attempt,delivery['attempts']),now,error='Independent HTTPS attempt admitted; outcome unknown')
            conn.execute("INSERT INTO notification_https_attempts(delivery_id,alias,attempt,admitted_ts,state) VALUES(?,?,?,?,'UNKNOWN')",(ident,alias,attempt,now))
        # No DB lock during network work. A killed process leaves UNKNOWN, never retried.
        try:
            state,status,delay=send(kind,host,path,body)
        except Exception:
            state,status,delay='UNKNOWN',None,None
        with write_transaction(conn):
            receipt=conn.execute('UPDATE notification_https_attempts SET state=?,status=?,completed_ts=? WHERE delivery_id=? AND alias=? AND attempt=? AND completed_ts IS NULL',(state,status,time.time(),ident,alias,attempt))
            if receipt.rowcount!=1:
                raise ValueError('HTTPS receipt claim no longer current')
            final=('RETRY' if attempt<3 and now+delay<=live['created_ts']+3600 else 'EXHAUSTED') if state=='RATE_LIMIT' else state
            changed=conn.execute('UPDATE notification_https_deliveries SET state=?,next_ts=? WHERE delivery_id=? AND alias=? AND attempts=? AND state=\'UNKNOWN\'',(final,now+(delay or 0),ident,alias,attempt))
            if changed.rowcount!=1:
                raise ValueError('HTTPS delivery claim no longer current')
            if marker:
                if planned_marker(marker):
                    children=conn.execute('SELECT alias,state,attempts FROM notification_https_deliveries WHERE delivery_id=?',(ident,)).fetchall()
                    accepted=set(marker_aliases(marker,delivery['kind']))=={r['alias'] for r in children} and all(r['state']=='ACCEPTED' and conn.execute("SELECT 1 FROM notification_https_attempts WHERE delivery_id=? AND alias=? AND attempt=? AND state='ACCEPTED' AND completed_ts IS NOT NULL",(ident,r['alias'],r['attempts'])).fetchone() for r in children)
                    lifecycle.db.update_notification(ident,'SENT' if accepted else 'FAILED',max(r['attempts'] for r in children),now,error='' if accepted else 'Independent HTTPS route not fully accepted')
                else:
                    lifecycle.db.update_notification(ident,'SENT' if final=='ACCEPTED' else 'FAILED',attempt,now,error='' if final=='ACCEPTED' else 'Independent HTTPS '+final)
            manager.db.audit('notification-https','notification_https_receipt',str(ident),f'{alias} {attempt} {final}')


if __name__=='__main__':
    try:
        args=json.loads(sys.stdin.read(16385))
        print(json.dumps(_worker_request(*args)))
    except Exception:
        print('["UNKNOWN",null,null]')
