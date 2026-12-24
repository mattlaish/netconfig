"""Bounded operator reconciliation evidence; never changes SMTP facts or retries."""
import html
import re
from . import notification_policy as policy
from .storage_transactions import write_transaction

ACTION='notification_unknown_observation'
INCOMPLETE='notification_incomplete_observation'
LEGACY='notification_legacy_route_intent'
ROUTE='notification_route_authority'
OUTCOMES={'REPORTED_ACCEPTED','REPORTED_REJECTED','UNRESOLVED'}

def _eligible(conn,delivery_id,recipient,attempt,*,incomplete=False):
    completion="IS NULL" if incomplete else "IS NOT NULL"
    return conn.execute(f'''SELECT a.recipient,a.attempt FROM notification_recipient_attempts a
        JOIN notification_recipient_receipts r ON r.delivery_id=a.delivery_id AND r.recipient=a.recipient
        JOIN notification_deliveries d ON d.id=a.delivery_id
        WHERE a.delivery_id=? AND a.recipient=? AND a.attempt=? AND a.attempt=d.attempts
        AND r.state='UNKNOWN' AND a.state='UNKNOWN' AND a.completed_ts {completion} AND d.state='FAILED' ''',
        (delivery_id,recipient,attempt)).fetchone()



def _save_observation(manager,actor,action,target,data):
    """Confirm the existing audit-only publication inside its transaction."""
    conn=manager.db.conn
    detail=policy.canonical(data)
    manager.db.audit(actor,action,target,detail)
    rows=conn.execute('SELECT actor,detail FROM audit WHERE action=? AND target=? LIMIT 2',
                      (action,target)).fetchall()
    if len(rows)!=1 or dict(rows[0])!={'actor':actor or '', 'detail':detail}:
        raise ValueError('Observation audit publication unavailable; no observation confirmed.')


def record(manager,delivery_id,recipient,attempt,outcome,reference,actor,*,incomplete=False):
    conn=manager.db.conn
    if getattr(conn,'dialect','sqlite') not in {'sqlite','postgres'}:
        raise ValueError('Reconciliation evidence requires SQLite or PostgreSQL.')
    if type(delivery_id) is not int or not 1<=delivery_id<=2147483647 or type(attempt) is not int or not 1<=attempt<=32:
        raise ValueError('Invalid delivery or attempt.')
    if not isinstance(recipient,str) or len(recipient)>254 or not policy.EMAIL.fullmatch(recipient):
        raise ValueError('Invalid receipt recipient.')
    if outcome not in OUTCOMES or not isinstance(reference,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._:-]{0,127}',reference):
        raise ValueError('Use a bounded external evidence identifier; do not include secrets.')
    target=f'{delivery_id}:{attempt}:{policy.digest(recipient)}'
    action=INCOMPLETE if incomplete else ACTION
    with write_transaction(conn):
        if not _eligible(conn,delivery_id,recipient,attempt,incomplete=incomplete):
            raise ValueError('Attempt is not in the selected UNKNOWN evidence state.')
        if conn.execute('SELECT 1 FROM audit WHERE action=? AND target=? LIMIT 1',(action,target)).fetchone():
            raise ValueError('Operator observation already recorded; original evidence retained.')
        _save_observation(manager,actor,action,target,{'delivery':delivery_id,'attempt':attempt,'recipient':recipient,'observation':outcome,'reference':reference,'claim_incomplete_at_observation':incomplete})


def submit(manager,form,actor):
    if set(form)!={'csrf','action','delivery','recipient','attempt','outcome','reference'} or any(len(v)!=1 for v in form.values()):
        raise ValueError('Invalid reconciliation form.')
    def number(key):
        v=form[key][0]
        if not v.isascii() or not v.isdigit() or len(v)>10:
            raise ValueError('Invalid reconciliation identity.')
        return int(v)
    delivery_id=number('delivery')
    if form['action'][0] not in {'unknown_observation','incomplete_observation'}:
        raise ValueError('Invalid observation type.')
    record(manager,delivery_id,form['recipient'][0],number('attempt'),form['outcome'][0],form['reference'][0],actor,incomplete=form['action'][0]=='incomplete_observation')
    return delivery_id


def legacy_intent(manager,row,attempt,settings,raw,revision,effective,label):
    """Snapshot the settings passed to legacy SMTP; not a durable claim or receipt."""
    from . import notification_receipts as receipts, mailer
    data={'attempt':attempt,'kind':row['kind'],'authority':revision,
          'policy_digest':policy.digest(raw) if raw is not None else None,
          'effective_digest':policy.digest(policy.canonical({k:effective[k] for k in policy.FIELDS if k in effective})) if effective else None,
          'route':label or 'legacy SMTP',
          'recipient_digest':policy.digest(policy.canonical(mailer._recipients(mailer.smtp_config(settings)))),
          'transport_digest':receipts._route(settings),'evidence':'pre-send intent only'}
    # Pin the exact selected revision before the existing send path can use it.
    # Serialize with policy cleanup; a missing old revision cannot acquire a pin.
    with write_transaction(manager.db.conn):
        policy.validate_revision_reference(manager.db.conn, revision, data['policy_digest'])
        manager.db.audit('notification-policy',LEGACY,str(row['id']),policy.canonical(data))


def render_legacy(conn,delivery_id):
    if getattr(conn,'dialect','sqlite') not in {'sqlite','postgres'}:
        return ''
    rows=conn.execute('SELECT detail FROM audit WHERE action=? AND target=? ORDER BY id DESC LIMIT 33',(LEGACY,str(delivery_id))).fetchall()
    return ('<div class="panel"><h3>Legacy SMTP pre-send route intent</h3><p>Not a durable admission or recipient receipt. Older sends are not reconstructed.</p>'+(''.join('<pre>'+html.escape(r['detail'])+'</pre>' for r in rows[:32]) or '<p>No recorded legacy route intent.</p>')+('<p>Older records retained; display truncated.</p>' if len(rows)>32 else '')+'</div>')


def render(conn,delivery_id,attempts,csrf):
    if getattr(conn,'dialect','sqlite') not in {'sqlite','postgres'}:
        return ''
    route_rows=conn.execute('SELECT detail FROM audit WHERE action=? AND target=? ORDER BY id DESC LIMIT 33',(ROUTE,str(delivery_id))).fetchall()
    body='<div class="panel"><h3>Historical route authority (tracked admissions)</h3>'
    body+=''.join('<pre>'+html.escape(r['detail'])+'</pre>' for r in route_rows[:32]) or '<p>No historical route authority snapshot; do not infer it from current policy.</p>'
    if len(route_rows)>32:
        body+='<p>Older snapshots retained; display truncated.</p>'
    body+='</div><div class="panel"><h3>UNKNOWN reconciliation evidence</h3><p>Operator observations are unverified external evidence only. They never change receipt state, authorize replay, or prove mailbox delivery. Incomplete claims may still be in flight; an observation is not confirmation of interruption or completion.</p>'
    for r in attempts[:64]:
        target=f'{delivery_id}:{r["attempt"]}:{policy.digest(r["recipient"])}'
        notes=conn.execute('SELECT actor,action,detail FROM audit WHERE action IN (?,?) AND target=? ORDER BY id LIMIT 2',(ACTION,INCOMPLETE,target)).fetchall()
        for note in notes:
            body+='<p>'+html.escape(note['actor'])+'</p><pre>'+html.escape(note['detail'])+'</pre>'
        incomplete=r['completed_ts'] is None
        action=INCOMPLETE if incomplete else ACTION
        if r['state']!='UNKNOWN' or any(note['action']==action for note in notes) or not _eligible(conn,delivery_id,r['recipient'],r['attempt'],incomplete=incomplete):
            continue
        body+=('<form method="post" action="/notification-policy">'+csrf+
               f'<input type="hidden" name="delivery" value="{delivery_id}"><input type="hidden" name="attempt" value="{r["attempt"]}">'
               '<input type="hidden" name="recipient" value="'+html.escape(r['recipient'],quote=True)+'">'
               '<p>Recipient: '+html.escape(r['recipient'])+f' · attempt {r["attempt"]}</p>'
               '<label>External observation</label><select name="outcome">'+''.join(f'<option>{x}</option>' for x in sorted(OUTCOMES))+'</select>'
               '<label>External evidence ID (no secrets)</label><input name="reference" maxlength="128" required>'+
               ('<button name="action" value="incomplete_observation">Record incomplete-claim observation only</button></form>' if incomplete else '<button name="action" value="unknown_observation">Record observation only</button></form>'))
    return body+'</div>'


HTTPS_OBSERVATION='notification_https_unknown_observation'
HTTPS_INCOMPLETE='notification_https_incomplete_observation'


def _https_eligible(conn,delivery_id,alias,attempt,*,incomplete):
    from .notification_https import marker_aliases, planned_marker, independent_marker
    marker=independent_marker(conn,delivery_id)
    parent=conn.execute("SELECT kind,attempts FROM notification_deliveries WHERE id=?",(delivery_id,)).fetchone()
    if not marker or not parent or alias not in marker_aliases(marker,parent['kind']) or (not planned_marker(marker) and parent['attempts']!=attempt):
        return None
    completion='IS NULL' if incomplete else 'IS NOT NULL'
    return conn.execute(f'''SELECT a.completed_ts FROM notification_https_attempts a
        JOIN notification_https_independent i ON i.delivery_id=a.delivery_id
        JOIN notification_https_deliveries h ON h.delivery_id=a.delivery_id AND h.alias=a.alias
        JOIN notification_deliveries d ON d.id=a.delivery_id
        WHERE a.delivery_id=? AND a.alias=? AND a.attempt=? AND a.attempt=h.attempts
        AND a.state='UNKNOWN' AND h.state='UNKNOWN' AND d.state='FAILED'
        AND a.completed_ts {completion}''',(delivery_id,alias,attempt)).fetchone()


def https_record(manager,delivery_id,alias,attempt,outcome,reference,actor,*,incomplete=False):
    """Record evidence only for the explicitly selected UNKNOWN claim phase.

    An annotation is not an authenticated endpoint receipt and cannot replay,
    mark SENT, or permit an escalation. Separate pre/post receipt observations.
    """
    from .notification_https import ALIAS
    conn=manager.db.conn
    if getattr(conn,'dialect','sqlite') not in {'sqlite','postgres'} or type(delivery_id) is not int or not 1<=delivery_id<=2147483647 or type(attempt) is not int or not 1<=attempt<=3 or not isinstance(alias,str) or not ALIAS.fullmatch(alias) or type(incomplete) is not bool:
        raise ValueError('Invalid HTTPS evidence identity.')
    if outcome not in OUTCOMES or not isinstance(reference,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._:-]{0,127}',reference):
        raise ValueError('Use a bounded external evidence identifier; no secrets.')
    target=f'{delivery_id}:{alias}:{attempt}'
    action=HTTPS_INCOMPLETE if incomplete else HTTPS_OBSERVATION
    with write_transaction(conn):
        if not _https_eligible(conn,delivery_id,alias,attempt,incomplete=incomplete):
            raise ValueError('Attempt is not in the selected HTTPS UNKNOWN evidence state; review again.')
        if conn.execute('SELECT 1 FROM audit WHERE action=? AND target=? LIMIT 1',(action,target)).fetchone():
            raise ValueError('Observation already recorded.')
        _save_observation(manager,actor,action,target,{'delivery':delivery_id,'alias':alias,'attempt':attempt,'observation':outcome,'reference':reference,'claim_incomplete_at_observation':incomplete})


def https_submit(manager,form,actor):
    if set(form)!={'csrf','action','delivery','alias','attempt','outcome','reference'} or any(len(v)!=1 for v in form.values()):
        raise ValueError('Invalid HTTPS observation form.')
    def number(k):
        v=form[k][0]
        if not v.isascii() or not v.isdigit() or len(v)>10:
            raise ValueError('Invalid identity.')
        return int(v)
    ident=number('delivery')
    if form['action'][0] not in {'https_observation','https_incomplete_observation'}:
        raise ValueError('Invalid HTTPS observation type.')
    https_record(manager,ident,form['alias'][0],number('attempt'),form['outcome'][0],form['reference'][0],actor,incomplete=form['action'][0]=='https_incomplete_observation')
    return ident


def https_render(conn,ident,independent,attempts,csrf):
    if not independent:
        return ''
    body='<div class="panel"><h3>Independent HTTPS reconciliation observations</h3><p>Operator reports only; no change to delivery state, no replay. Incomplete claims may still be in flight; review again if completion changes.</p>'
    from .notification_https import marker_aliases
    parent=conn.execute('SELECT kind FROM notification_deliveries WHERE id=?',(ident,)).fetchone()
    for r in attempts:
        if not parent or r['alias'] not in marker_aliases(independent,parent['kind']):
            continue
        target=f'{ident}:{r["alias"]}:{r["attempt"]}'
        notes=conn.execute('SELECT actor,action,detail FROM audit WHERE action IN (?,?) AND target=? ORDER BY id LIMIT 2',(HTTPS_OBSERVATION,HTTPS_INCOMPLETE,target)).fetchall()
        body+=''.join('<p>'+html.escape(n['actor'])+'</p><pre>'+html.escape(n['detail'])+'</pre>' for n in notes)
        incomplete=r['completed_ts'] is None
        action=HTTPS_INCOMPLETE if incomplete else HTTPS_OBSERVATION
        if r['state']!='UNKNOWN' or any(n['action']==action for n in notes) or not _https_eligible(conn,ident,r['alias'],r['attempt'],incomplete=incomplete):
            continue
        body+='<form method="post" action="/notification-policy">'+csrf+f'<input type="hidden" name="delivery" value="{ident}"><input type="hidden" name="attempt" value="{r["attempt"]}"><input type="hidden" name="alias" value="{html.escape(r["alias"],quote=True)}"><label>Observation</label><select name="outcome">'+''.join(f'<option>{x}</option>' for x in sorted(OUTCOMES))+'</select><label>External evidence ID (no secrets)</label><input name="reference" maxlength="128" required><button name="action" value="'+('https_incomplete_observation' if incomplete else 'https_observation')+'">Record HTTPS observation'+(' (incomplete claim only)' if incomplete else ' (completed UNKNOWN)')+'</button></form>'
    return body+'</div>'
