"""Short-lived, revocable alert actions; email is not authentication."""
import html
import json
import math
import os
import re
import secrets
import time
from urllib.parse import urlsplit
from . import notification_policy as policy, notification_pauses as pauses
from .notification_https import HOST, snapshot, enabled_here, authority, claim_current
from ipaddress import ip_address
from .storage_transactions import write_transaction
from .restore_fence import current

ENV='NETCONFIG_NOTIFICATION_EMAIL_ACTION_BASE'
ACCOUNT_ENV='NETCONFIG_NOTIFICATION_EMAIL_ACCOUNTS'
TOKEN=re.compile(r'[0-9a-f]{64}')
TTL=600


def config(manager):
    raw=os.environ.get(ENV,'')
    if not raw or not enabled_here(manager):
        raise ValueError('Email actions disabled')
    p=urlsplit(raw)
    if p.scheme!='https' or p.netloc!=p.hostname or not p.hostname or not HOST.fullmatch(p.hostname) or p.path not in ('','/') or p.query or p.fragment:
        raise ValueError('Invalid email action base')
    base='https://'+p.hostname
    material=[base,current(os.path.dirname(manager.vault.path)),authority(manager)]
    mapping=accounts(manager)
    if mapping is not None:
        material.append(['recipient-bound',mapping])
    return base,policy.digest(policy.canonical(material))


def accounts(manager):
    """Optional explicit OS recipient/account mapping; never infer from username."""
    raw=os.environ.get(ACCOUNT_ENV)
    if raw is None:
        return None
    if len(raw)>16384:
        raise ValueError('Invalid email account mapping')
    mapping=json.loads(raw,object_pairs_hook=policy._unique)
    if not isinstance(mapping,dict) or len(mapping)>32:
        raise ValueError('Invalid email account mapping')
    from . import mailer
    policy._recipients(list(mapping),set(mailer._recipients(mailer.smtp_config(manager.settings))))
    if any(not isinstance(u,str) or not 1<=len(u)<=128 or any(ord(c)<32 for c in u) for u in mapping.values()) or len(set(mapping.values()))!=len(mapping):
        raise ValueError('Invalid email account mapping')
    return mapping


def recipient_proof(manager,delivery_id,proof,username=None):
    mapping=accounts(manager)
    if mapping is None:
        return proof
    from .notification_receipts import records
    rows=records(manager.db.conn,delivery_id)
    # SMTP submits one shared body. Never place a personalized action in a
    # multi-recipient message, including retries of an originally shared route.
    if len(rows)!=1 or rows[0]['recipient'] not in mapping:
        raise ValueError('Action unavailable')
    recipient=rows[0]['recipient']; account=mapping[recipient]
    user=manager.users.get(account)
    if (username is not None and username!=account) or not user or user['disabled'] or user['role'] not in {'operator','approver','admin'}:
        raise ValueError('Action unavailable')
    created=user['created']; salt=user['pw_salt']
    if type(created) not in (int,float) or not math.isfinite(created) or created<=0 or not isinstance(salt,bytes) or not salt:
        raise ValueError('Action unavailable')
    return policy.digest(policy.canonical([proof,recipient,account,created,user['role'],salt.hex()]))


def scope(manager,alert):
    key=alert['correlation_key']
    if not key.startswith('sensor:'):
        return None
    kind=key[7:].split('|',1)[0]; prefix='sensor:'+kind+'|'+alert['device']+'|'
    if not key.startswith(prefix):
        return None
    row=manager.db.conn.execute('SELECT id FROM channel_sensors WHERE device=? AND sensor_type=? AND resource=?',(alert['device'],kind,key[len(prefix):])).fetchone()
    if not row:
        return None
    try:
        approved=pauses.preview(manager,'sensor',row['id'])
        if len(approved['members'])==1 and approved['members'][0]['key']==key[7:]:
            return approved
    except ValueError:
        pass
    return None


def append(lifecycle,admitted,body):
    """After tracked claim, before SMTP. No action link in previews or legacy mail."""
    manager=lifecycle.manager;conn=manager.db.conn
    if not os.environ.get(ENV) or not enabled_here(manager) or admitted['kind'] not in {'ALERT_OPEN',*policy.FOLLOWUPS}:
        return body
    try:
        with write_transaction(conn):
            base,proof=config(manager)
            live=conn.execute('SELECT * FROM notification_deliveries WHERE id=?',(admitted['id'],)).fetchone()
            if not live or live['state']!='FAILED' or live['attempts']!=admitted['attempts']:
                return body
            alert=lifecycle.get(live['alert_id'])
            if not alert or alert['state']!='OPEN' or not claim_current(manager,live,alert):
                return body
            # Existing tracked claim must be in-flight; never adopt legacy attempts.
            if not conn.execute("SELECT 1 FROM notification_recipient_attempts WHERE delivery_id=? AND attempt=? AND state='UNKNOWN' AND completed_ts IS NULL LIMIT 1",(live['id'],live['attempts'])).fetchone():
                return body
            proof=recipient_proof(manager,live['id'],proof)
            now=time.time(); approved=scope(manager,alert)
            actions=[('ack','Acknowledge alert','')]
            if approved:
                actions.append(('pause','Pause exact Sensor notifications for 5 minutes',policy.digest(policy.canonical(approved))))
            links=[]
            for action,label,scope_proof in actions:
                token=secrets.token_hex(32)
                conn.execute('INSERT INTO notification_email_actions(token_hash,delivery_id,attempt,action,alert_proof,scope_proof,config_proof,issued_ts,expires_ts) VALUES(?,?,?,?,?,?,?,?,?)',
                    (policy.digest(token),live['id'],live['attempts'],action,snapshot(alert),scope_proof,proof,now,now+TTL))
                links.append(label+': '+base+'/email-action#'+token)
            # A newer attempt supersedes old links even if some recipients accepted them.
            conn.execute('UPDATE notification_email_actions SET revoked_ts=? WHERE delivery_id=? AND attempt<? AND revoked_ts IS NULL AND consumed_ts IS NULL',(now,live['id'],live['attempts']))
            manager.db.audit('notification-email','notification_email_action_issued',str(live['id']),f'attempt {live["attempts"]}; {len(links)} actions')
        return body+'\nOptional authenticated actions (10 minutes; sign in then reopen link; only after complete SMTP acceptance):\n'+'\n'.join(links)+'\n'
    except (ValueError,TypeError,RuntimeError,OSError,KeyError):
        return body  # No link, and no token or credential printed.


def _role(manager,sess):
    user=manager.users.get(sess['username'])
    if not user or user['disabled'] or user['role']!=sess['role'] or user['role'] not in {'operator','approver','admin'}:
        raise ValueError('Action unavailable')
    return user['role']


def inspect(manager,token,sess):
    role=_role(manager,sess); conn=manager.db.conn
    if not isinstance(token,str) or not TOKEN.fullmatch(token):
        raise ValueError('Action unavailable')
    _,proof=config(manager); now=time.time()
    r=conn.execute('SELECT * FROM notification_email_actions WHERE token_hash=?',(policy.digest(token),)).fetchone()
    if r:
        proof=recipient_proof(manager,r['delivery_id'],proof,sess['username'])
    if (not r or r['consumed_ts'] is not None or r['revoked_ts'] is not None or not r['issued_ts']<=now<r['expires_ts'] or r['config_proof']!=proof or r['action'] not in {'ack','pause'} or (r['action']=='pause' and role!='admin')):
        raise ValueError('Action unavailable')
    d=conn.execute('SELECT * FROM notification_deliveries WHERE id=?',(r['delivery_id'],)).fetchone()
    if not d or d['state']!='SENT' or d['attempts']!=r['attempt'] or not policy._tracked_sent(conn,d):
        raise ValueError('Action unavailable')
    alert=manager.alert_lifecycle.get(d['alert_id'])
    if not alert or alert['state']!='OPEN' or snapshot(alert)!=r['alert_proof'] or not claim_current(manager,d,alert):
        raise ValueError('Action unavailable')
    latest=policy._latest_open(conn,alert['id'])
    if not latest or latest['id']>d['id'] or latest['state']!='SENT':
        raise ValueError('Action unavailable')
    approved=None
    if r['action']=='pause':
        approved=scope(manager,alert)
        if not approved or policy.digest(policy.canonical(approved))!=r['scope_proof']:
            raise ValueError('Action unavailable')
    return r,alert,approved


def execute(manager,token,sess):
    conn=manager.db.conn
    with write_transaction(conn):
        r,alert,approved=inspect(manager,token,sess)
        now=time.time()
        if now>=r['expires_ts']:
            raise ValueError('Action unavailable')
        changed=conn.execute('UPDATE notification_email_actions SET consumed_ts=?,consumed_by=? WHERE token_hash=? AND consumed_ts IS NULL AND revoked_ts IS NULL',(now,sess['username'],r['token_hash']))
        if changed.rowcount!=1:
            raise ValueError('Action unavailable')
        if r['action']=='ack':
            manager.alert_lifecycle.acknowledge(alert['id'],sess['username'],'Confirmed email action',now=now)
        else:
            pauses.pause(manager,approved,5,'Confirmed email action',sess['username'],now=now)
        manager.db.audit(sess['username'],'notification_email_action_consumed',str(r['delivery_id']),r['action'])
        return r['action']


def revoke(manager,delivery,sess):
    if _role(manager,sess)!='admin' or getattr(manager.db.conn,'dialect','sqlite') not in {'sqlite','postgres'} or type(delivery) is not int or not 1<=delivery<=2147483647:
        raise ValueError('Action unavailable')
    with write_transaction(manager.db.conn):
        count=manager.db.conn.execute('UPDATE notification_email_actions SET revoked_ts=? WHERE delivery_id=? AND revoked_ts IS NULL AND consumed_ts IS NULL',(time.time(),delivery)).rowcount
        manager.db.audit(sess['username'],'notification_email_action_revoked',str(delivery),str(count))


def secure_transport(handler):
    # Built-in TLS or the existing explicit Secure-cookie reverse-proxy mode
    # on a loopback-only listener. Never trust client forwarding headers.
    if handler.tls_enabled:
        return True
    try:
        return (handler.manager.settings.get('cookie_secure') is True and
                ip_address(handler.server.server_address[0]).is_loopback and
                ip_address(handler.client_address[0]).is_loopback)
    except (ValueError,TypeError,IndexError):
        return False


def page(handler,sess):
    try:
        if not secure_transport(handler):
            raise ValueError('Secure transport required')
        _role(handler.manager,sess);config(handler.manager)
    except (ValueError,RuntimeError,OSError):
        return handler._send('Action unavailable',403,'text/plain',headers=[('Cache-Control','no-store')])
    # Fragment is never sent as a request target. No third party script, no token in logs.
    body=('<div class="panel"><h2>Review email action</h2><p>Opening this page does not perform any action. '
          'If you signed in just now, reopen the email link or paste its code.</p><form method=post action="/email-action">'+handler._csrf_field()+
          '<label>Action code</label><input id="email-action-code" name="code" type=password autocomplete=off maxlength=64 required>'
          '<button name="action" value="review">Review action</button></form></div>'
          '<script>(function(){const h=location.hash.slice(1);if(/^[0-9a-f]{64}$/.test(h)){document.getElementById("email-action-code").value=h;history.replaceState(null,"",location.pathname);}})();</script>')
    return handler._send(handler._page('Email action',body,sess),headers=[('Cache-Control','no-store')])


def post(handler,form,sess):
    headers=[('Cache-Control','no-store')]
    try:
        if not secure_transport(handler) or any(len(v)!=1 for v in form.values()) or set(form)!={'csrf','action','code'}:
            raise ValueError('Action unavailable')
        token=form['code'][0]; action=form['action'][0]
        if action=='review':
            r,alert,approved=inspect(handler.manager,token,sess)
            label='Acknowledge alert' if r['action']=='ack' else 'Pause exact Sensor notifications for 5 minutes (checks continue)'
            # Bind confirmation to the authenticated session, not just possession of a code.
            sess['email_action_review']=(policy.digest(token),time.monotonic()+120)
            body=f'<div class="panel"><h2>{label}</h2><p>Alert {alert["id"]} · {html.escape(alert["device"])}</p>'
            if approved:
                body+='<p>'+html.escape(approved['members'][0]['key'])+'</p>'
            body+='<form method=post action="/email-action">'+handler._csrf_field()+f'<input type=hidden name=code value="{token}"><button name=action value=confirm>Confirm action</button></form></div>'
            return handler._send(handler._page('Confirm email action',body,sess),headers=headers)
        if action=='confirm':
            pending=sess.pop('email_action_review',None)
            if not pending or pending[0]!=policy.digest(token) or time.monotonic()>=pending[1]:
                raise ValueError('Action unavailable')
            execute(handler.manager,token,sess)
            return handler._send(handler._page('Action completed','<p>Confirmed action recorded.</p><a href="/alerts">Return to alerts</a>',sess),headers=headers)
        raise ValueError('Action unavailable')
    except (ValueError,TypeError,RuntimeError,OSError,KeyError):
        return handler._send('Action unavailable or stale; no action authorized.',400,'text/plain',headers=headers)
