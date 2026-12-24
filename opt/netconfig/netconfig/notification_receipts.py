"""Opt-in fixed SMTP route, durable claim and per-recipient submission outcome.

Per-recipient receipts (claim/complete) work on SQLite and PostgreSQL.
Without receipts, PostgreSQL uses the legacy admission (claim_legacy), policy-routed under an exact policy revision with its route
intent written in the admission transaction; an attempt known not to have
been submitted is retried with backoff. Never repeat an uncertain in-flight
send after a crash. A known
4xx RCPT rejection is retryable; accepted recipients never re-enter the envelope.
No SMTP operation occurs in a DB transaction. Not final mailbox delivery.
"""
import time
import math
from . import mailer, notification_policy as policy
from .storage_transactions import write_transaction


_RECEIPT_BACKENDS = {"sqlite", "postgres"}


def records(conn,delivery_id):
    if getattr(conn,"dialect","sqlite") not in _RECEIPT_BACKENDS:
        return []
    return [dict(r) for r in conn.execute(
        "SELECT * FROM notification_recipient_receipts WHERE delivery_id=? ORDER BY ordinal LIMIT 33",(delivery_id,)).fetchall()]


# Legacy PostgreSQL SMTP has no per-recipient receipt protocol. Admit once,
# durably, before external I/O. Ambiguous prior attempts are never taken over.
LEGACY_UNKNOWN = 'Legacy SMTP submission outcome unknown; no automatic replay'
LEGACY_ADMITTED = 'Legacy SMTP attempt admitted; submission outcome unknown until receipt'
# Prefix of last_error for an attempt known not to have been submitted.
LEGACY_NOT_SENT = 'Legacy SMTP not submitted; retry scheduled: '
LEGACY_REJECTED = 'Legacy SMTP message rejected by the server; not retried'


def _max_attempts(lifecycle):
    return max(1, int(lifecycle.manager.settings.get("operational_notification_max_attempts", 5)))


def claim_legacy(lifecycle, row, now, *, alert_before=None, route=None):
    """Root DB-only admission; returns (admitted, terminal/deferred row).

    Cooperating callers share the existing transaction fence. This is not a
    mixed-version or cross-node destination/credential authority guarantee.
    """
    db=lifecycle.db; conn=db.conn
    if not math.isfinite(now) or now<=0:
        raise ValueError('SMTP admission clock unavailable')
    if getattr(conn,'_transaction_depth',0):
        raise RuntimeError('SMTP admission must commit before external submission')
    with write_transaction(conn):
        suffix=' FOR UPDATE' if getattr(conn,'dialect','sqlite')=='postgres' else ''
        live=conn.execute('SELECT * FROM notification_deliveries WHERE id=?'+suffix,(row['id'],)).fetchone()
        if not live or dict(live)!=dict(row) or live['state'] not in {'PENDING','RETRY'} or live['next_attempt_ts']>now or live['created_ts']>now:
            return None,None
        # A migration does not grant authority to discard or bypass fixed route evidence.
        for table in ('notification_recipient_receipts','notification_recipient_attempts',
                      'notification_https_independent','notification_https_deliveries',
                      'notification_https_attempts','notification_email_actions'):
            if conn.execute(f'SELECT 1 FROM {table} WHERE delivery_id=? LIMIT 1',(live['id'],)).fetchone():
                return None,db.defer_notification(live['id'],now,now+60,'Fixed transport evidence requires supported reconciliation')
        if live['kind'] in policy.ALERT_KINDS:
            from .notification_https import INDEPENDENT_ENV
            import os
            raw,revision=policy._authority(lifecycle.manager.settings,conn)
            if INDEPENDENT_ENV in os.environ:
                return None,db.defer_notification(live['id'],now,now+60,'Notification policy unavailable on legacy transport')
            if raw is not None and (route is None or route['raw']!=raw or route['revision']!=revision):
                # The route was chosen under another policy revision; re-evaluate.
                return None,None
            if raw is None and route is not None and route.get('raw') is not None:
                return None,None
            alert=db.get_operational_alert(live['alert_id']) if live['alert_id'] else None
            if not alert or alert!=alert_before:
                return None,None
            from .notification_pauses import active
            if (lifecycle.active_maintenance(alert['device'],now) or active(lifecycle.manager,alert.get('correlation_key'),alert['device'],now)
                    or not lifecycle._sensor_current(alert.get('correlation_key'),alert['device'],now)
                    or (live['kind']=='ALERT_OPEN' and not lifecycle._link_admitted(alert.get('correlation_key'),alert['device']))):
                return None,None
        elif live['kind']!='REPORT':
            return None,None
        # A retry is admitted only after an attempt known not to have been
        # submitted. Any other previously attempted envelope lacks an exact
        # recipient proof and is reconciled as terminal, never resent.
        retry = (live['state']=='RETRY' and live['attempts']>=1
                 and str(live['last_error']).startswith(LEGACY_NOT_SENT)
                 and live['attempts']<_max_attempts(lifecycle))
        if not retry and (live['state']!='PENDING' or live['attempts']!=0):
            # This is terminal reconciliation only, never a new submission.
            previous = live['last_attempt_ts']
            if previous is not None and (not math.isfinite(previous) or now < previous):
                raise ValueError('Legacy SMTP recovery clock unavailable')
            saved = db.update_notification(live['id'],'FAILED',live['attempts'],now,error=LEGACY_UNKNOWN)
            expected = dict(live,state='FAILED',last_attempt_ts=float(now),
                            next_attempt_ts=float(now),sent_ts=None,last_error=LEGACY_UNKNOWN)
            final = conn.execute('SELECT * FROM notification_deliveries WHERE id=?',(live['id'],)).fetchone()
            if saved != expected or not final or dict(final) != expected:
                raise ValueError('Legacy SMTP recovery evidence changed')
            return None,saved
        attempt=live['attempts']+1
        changed=conn.execute("UPDATE notification_deliveries SET state='FAILED',attempts=?,last_attempt_ts=?,next_attempt_ts=?,sent_ts=NULL,last_error=? WHERE id=? AND state=? AND attempts=? AND next_attempt_ts<=?",
                             (attempt,now,now,LEGACY_ADMITTED,live['id'],live['state'],live['attempts'],now))
        if changed.rowcount!=1:
            return None,None
        if live['kind'] in policy.ALERT_KINDS and route is not None:
            # Same transaction as the admission: route intent and revision pin.
            from . import notification_reconciliation as reconciliation
            reconciliation.legacy_intent(lifecycle.manager,live,attempt,route['settings'],route['raw'],
                                         route['revision'],route['effective'],route['label'])
        return dict(conn.execute('SELECT * FROM notification_deliveries WHERE id=?',(live['id'],)).fetchone()),None


def complete_legacy(db, admitted, accepted, now, *, outcome=None, detail='', max_attempts=1, base=60, cap=3600):
    """Only the exact still-admitted attempt may publish its SMTP outcome.

    `outcome` is a mailer.send_mail_outcome() class. ACCEPTED -> SENT.
    NOT_SENT -> RETRY with backoff while attempts remain, else FAILED.
    REJECTED -> FAILED. UNKNOWN / PARTIAL (or no outcome) -> FAILED with the
    no-replay marker. `accepted` is kept for callers without an outcome.
    """
    conn=db.conn
    if getattr(conn,'_transaction_depth',0):
        raise RuntimeError('SMTP completion must own its transaction')
    if (admitted.get('state')!='FAILED' or type(admitted.get('attempts')) is not int
            or admitted['attempts']<1 or admitted.get('last_error')!=LEGACY_ADMITTED):
        raise ValueError('Invalid legacy SMTP admission')
    if not math.isfinite(now) or now<=0 or now<admitted['last_attempt_ts']:
        raise ValueError('SMTP completion clock unavailable; outcome remains unknown')
    if outcome is None:
        outcome = mailer.ACCEPTED if accepted is True else mailer.UNKNOWN
    attempts=admitted['attempts']
    if outcome==mailer.ACCEPTED:
        state,sent,nxt,error='SENT',now,now,''
    elif outcome==mailer.NOT_SENT and attempts<max_attempts:
        delay=min(cap,base*(2**(attempts-1)))
        state,sent,nxt,error='RETRY',None,now+delay,(LEGACY_NOT_SENT+str(detail))[:500]
    elif outcome==mailer.NOT_SENT:
        state,sent,nxt,error='FAILED',None,now,('Legacy SMTP not submitted; attempts exhausted: '+str(detail))[:500]
    elif outcome==mailer.REJECTED:
        state,sent,nxt,error='FAILED',None,now,LEGACY_REJECTED
    else:
        state,sent,nxt,error='FAILED',None,now,LEGACY_UNKNOWN
    with write_transaction(conn):
        suffix=' FOR UPDATE' if getattr(conn,'dialect','sqlite')=='postgres' else ''
        live=conn.execute('SELECT * FROM notification_deliveries WHERE id=?'+suffix,(admitted['id'],)).fetchone()
        if not live or dict(live)!=dict(admitted):
            return None
        changed=conn.execute("UPDATE notification_deliveries SET state=?,sent_ts=?,next_attempt_ts=?,last_error=? WHERE id=? AND state='FAILED' AND attempts=? AND last_attempt_ts=? AND last_error=?",
                             (state,sent,nxt,error,admitted['id'],attempts,admitted['last_attempt_ts'],LEGACY_ADMITTED))
        if changed.rowcount!=1:
            return None
        expected=dict(admitted,state=state,sent_ts=sent,next_attempt_ts=nxt,last_error=error)
        saved=conn.execute('SELECT * FROM notification_deliveries WHERE id=?',(admitted['id'],)).fetchone()
        if not saved or dict(saved)!=expected:
            raise ValueError('Legacy SMTP completion evidence changed.')
        return dict(saved)


def _route(settings):
    cfg=mailer.smtp_config(settings)
    return policy.digest(policy.canonical([cfg, bool(settings.get("o365_enabled"))]))


def cancel(conn,delivery_id):
    """Cancel only known not-yet-accepted retryable recipients; preserve uncertainty."""
    if getattr(conn,"dialect","sqlite") in _RECEIPT_BACKENDS:
        conn.execute("UPDATE notification_recipient_receipts SET state='SUPPRESSED' WHERE delivery_id=? AND state='RETRY'",(delivery_id,))


def _terminal_recovery(db, live, now, *, state, error, retry_state=None, prior_receipts=None):
    """Persist an existing terminal decision inside its owning transaction.

    Never grants submission authority. Only the existing RETRY projection may
    be changed; prior attempts and all unrelated envelope fields are retained.
    """
    conn=db.conn
    if not getattr(conn,'_transaction_depth',0):
        raise RuntimeError('Notification terminal recovery requires an owning transaction.')
    if (type(now) not in (int,float) or not math.isfinite(now) or now<=0 or
            any(value is not None and (type(value) not in (int,float) or not math.isfinite(value) or now<value)
                for value in (live['created_ts'],live['last_attempt_ts']))):
        raise ValueError('Notification terminal recovery clock unavailable.')
    ident=live['id']
    local=getattr(conn,'dialect','sqlite') in _RECEIPT_BACKENDS
    def journal():
        return [dict(r) for r in conn.execute(
            'SELECT * FROM notification_recipient_attempts WHERE delivery_id=? ORDER BY recipient,attempt LIMIT 1025',
            (ident,)).fetchall()]
    if local:
        before=records(conn,ident); history=journal()
        if len(before)>32 or len(history)>1024:
            raise ValueError('Notification terminal recovery evidence exceeds existing scope.')
        if prior_receipts is not None and before!=prior_receipts:
            raise ValueError('Notification terminal recovery evidence changed.')
        expected_receipts=[dict(r,state=retry_state) if retry_state is not None and r['state']=='RETRY' else r for r in before]
    actual=conn.execute('SELECT * FROM notification_deliveries WHERE id=?',(ident,)).fetchone()
    if not actual or dict(actual)!=dict(live):
        raise ValueError('Notification terminal recovery evidence changed.')
    if retry_state=='SUPPRESSED':
        cancel(conn,ident)
    elif retry_state=='EXHAUSTED' and local:
        conn.execute("UPDATE notification_recipient_receipts SET state='EXHAUSTED' WHERE delivery_id=? AND state='RETRY'",(ident,))
    saved=db.update_notification(ident,state,live['attempts'],now,error=error)
    expected=dict(live,state=state,last_attempt_ts=float(now),next_attempt_ts=float(now),sent_ts=None,last_error=error)
    final=conn.execute('SELECT * FROM notification_deliveries WHERE id=?',(ident,)).fetchone()
    if saved!=expected or not final or dict(final)!=expected or (local and (records(conn,ident)!=expected_receipts or journal()!=history)):
        raise ValueError('Notification terminal recovery evidence changed.')
    return saved


def suppress(lifecycle,row,now,*,error):
    conn=lifecycle.db.conn
    with write_transaction(conn):
        suffix=' FOR UPDATE' if getattr(conn,'dialect','sqlite')=='postgres' else ''
        live=conn.execute("SELECT * FROM notification_deliveries WHERE id=?"+suffix,(row["id"],)).fetchone()
        if not live or dict(live)!=dict(row) or live["state"] not in {"PENDING","RETRY"}:
            return dict(live) if live else None
        if (type(now) not in (int,float) or not math.isfinite(now) or now<=0 or
                any(value is not None and (type(value) not in (int,float) or not math.isfinite(value) or now<value)
                    for value in (live["created_ts"],live["last_attempt_ts"]))):
            raise ValueError("Notification suppression clock unavailable.")
        local=getattr(conn,"dialect","sqlite") in _RECEIPT_BACKENDS
        def journal():
            return [dict(r) for r in conn.execute(
                "SELECT * FROM notification_recipient_attempts WHERE delivery_id=? ORDER BY recipient,attempt LIMIT 1025",
                (row["id"],)).fetchall()]
        if local:
            before=records(conn,row["id"]); history=journal()
            if len(before)>32 or len(history)>1024:
                raise ValueError("Notification suppression evidence exceeds existing scope.")
            expected_receipts=[dict(r,state="SUPPRESSED") if r["state"]=="RETRY" else r for r in before]
        cancel(conn,row["id"])
        saved=lifecycle.db.update_notification(row["id"],"SUPPRESSED",row["attempts"],now,error=error)
        expected=dict(live,state="SUPPRESSED",last_attempt_ts=float(now),next_attempt_ts=float(now),sent_ts=None,last_error=error)
        final=conn.execute("SELECT * FROM notification_deliveries WHERE id=?",(row["id"],)).fetchone()
        if saved!=expected or not final or dict(final)!=expected or (local and (records(conn,row["id"])!=expected_receipts or journal()!=history)):
            raise ValueError("Notification suppression evidence changed.")
        return saved


def claim(lifecycle,row,settings,now,enabled,max_attempts=32):
    """Return (pending recipients, admitted attempt) or ([], terminal row/None)."""
    db=lifecycle.db; conn=db.conn
    ident=row['id']
    with write_transaction(conn):
        suffix=' FOR UPDATE' if getattr(conn,'dialect','sqlite')=='postgres' else ''
        live=conn.execute("SELECT * FROM notification_deliveries WHERE id=?"+suffix,(ident,)).fetchone()
        if not live or live['state'] not in {'PENDING','RETRY'} or live['attempts']!=row['attempts'] or live['next_attempt_ts']>now:
            return [],None
        saved=records(conn,ident)
        manager=lifecycle.manager
        alert=db.get_operational_alert(live['alert_id']) if live['alert_id'] else None
        raw,revision=policy._authority(manager.settings,conn)
        current=policy.parse(manager.settings,raw) if raw is not None else None
        current=policy.effective(manager,current,alert) if current and alert else current
        if not current or not current.get('recipient_receipts'):
            if saved:
                return [],_terminal_recovery(db,live,now,state='SUPPRESSED',error='Receipt authority revoked',retry_state='SUPPRESSED',prior_receipts=saved)
            raise ValueError('Receipt authority changed before admission.')
        current_route,route_label=policy.route(current,live['kind'],now)
        current_settings=dict(manager.settings,smtp_to=','.join(current_route))
        if _route(current_settings)!=_route(settings):
            raise ValueError('Notification route changed before admission.')
        if alert:
            from .notification_pauses import active
            if lifecycle.active_maintenance(alert['device'],now) or active(manager,alert.get('correlation_key'),alert['device'],now) or not lifecycle._sensor_current(alert.get('correlation_key'),alert['device'],now):
                raise ValueError('Notification suppressed before admission.')
            if live['kind']=='ALERT_OPEN':
                verdict=policy.down_delay(lifecycle,alert,now,current['down_delay_seconds'],since=live['created_ts'])
                if alert['state']=='RESOLVED' or verdict in {'wait','closed'} or not lifecycle._link_admitted(alert.get('correlation_key'),alert['device']):
                    raise ValueError('Opening evidence changed before admission.')
            elif live['kind']=='ALERT_RESOLVED':
                if alert['state']!='RESOLVED' or policy.recovery_delay(lifecycle,alert,now,current['recovery_delay_seconds'],since=live['created_ts']) in {'wait','closed'}:
                    raise ValueError('Recovery evidence changed before admission.')
            elif live['kind'] in policy.FOLLOWUPS and not policy.followup_current(lifecycle,dict(live),alert,now,current):
                raise ValueError('Follow-up no longer current before admission.')
        if not saved and not enabled:
            raise ValueError('Recipient receipt admission disabled.')
        route=mailer._recipients(mailer.smtp_config(settings)); binding=_route(settings)
        if not route or len(route)>32 or len(set(route))!=len(route):
            raise ValueError('Invalid receipt route.')
        if saved:
            if len(saved)>32 or any(r['state'] not in {'ACCEPTED','RETRY','REJECTED','EXHAUSTED','SUPPRESSED'} or r['attempts']<1 or r['attempts']>live['attempts'] for r in saved):
                return [],_terminal_recovery(db,live,now,state='FAILED',error='Recipient evidence invalid or uncertain; no retry',retry_state='SUPPRESSED',prior_receipts=saved)
            if live['attempts']>=min(32,max_attempts):
                return [],_terminal_recovery(db,live,now,state='FAILED',error='Recipient retry budget exhausted',retry_state='EXHAUSTED',prior_receipts=saved)
            if not enabled or [r['recipient'] for r in saved]!=route or any(r['route_digest']!=binding for r in saved):
                return [],_terminal_recovery(db,live,now,state='FAILED',error='Fixed SMTP route changed; no retarget or retry',retry_state='SUPPRESSED',prior_receipts=saved)
            pending=[r['recipient'] for r in saved if r['state']=='RETRY']
            if not pending:
                return [],_terminal_recovery(db,live,now,state='FAILED',error='No known retryable recipients',prior_receipts=saved)
        else:
            # Do not adopt a previous legacy attempt, whose acceptance is unknown.
            if live['attempts']:
                return [],_terminal_recovery(db,live,now,state='FAILED',error='Legacy attempt cannot acquire recipient authority',prior_receipts=saved)
            for i,a in enumerate(route):
                conn.execute("INSERT INTO notification_recipient_receipts(delivery_id,recipient,ordinal,route_digest,state) VALUES(?,?,?,?,'RETRY')",(ident,a,i,binding))
            pending=route
        for a in pending:
            conn.execute("UPDATE notification_recipient_receipts SET state='UNKNOWN',attempts=attempts+1,attempted_ts=?,smtp_code=NULL WHERE delivery_id=? AND recipient=? AND state='RETRY'",(now,ident,a))
            conn.execute("INSERT INTO notification_recipient_attempts(delivery_id,recipient,attempt,admitted_ts,state) VALUES(?,?,?,?,'UNKNOWN')",(ident,a,live['attempts']+1,now))
        # Terminal until the receipt commits. A crash cannot replay this envelope.
        admitted=db.update_notification(ident,'FAILED',live['attempts']+1,now,error='SMTP attempt admitted; submission outcome unknown until receipt')
        effective_body={k:current[k] for k in policy.FIELDS if k in current}
        from .notification_https import companion_authority
        companion,_=companion_authority(manager)
        snapshot={"companion_proof":companion,"attempt":live['attempts']+1,"kind":live['kind'],"alert_id":live['alert_id'],
                  "authority":revision,"policy_digest":policy.digest(raw),
                  "effective_digest":policy.digest(policy.canonical(effective_body)),
                  "origins":current.get('scope_sources',{}),"route":route_label,
                  "recipient_digest":policy.digest(policy.canonical(route)),"transport_digest":binding}
        db.audit('notification-policy','notification_route_authority',str(ident),policy.canonical(snapshot))
        db.audit('notification-policy','notification_recipient_claim',str(ident),binding)
        return pending,admitted


def complete(lifecycle,admitted,pending,outcomes,now,max_attempts,base,cap,*,alert_before=None):
    db=lifecycle.db; conn=db.conn; ident=admitted['id']; attempt=admitted['attempts']
    if getattr(conn,'dialect','sqlite') not in _RECEIPT_BACKENDS:
        raise ValueError('Recipient receipt completion requires qualified storage.')
    if getattr(conn,'_transaction_depth',0):
        raise RuntimeError('Recipient receipt completion must own its transaction.')
    admitted_ts=admitted.get('last_attempt_ts')
    if (type(attempt) is not int or not 1<=attempt<=32 or
            admitted.get('state')!='FAILED' or
            admitted.get('last_error')!='SMTP attempt admitted; submission outcome unknown until receipt' or
            type(admitted_ts) not in (int,float) or not math.isfinite(admitted_ts) or admitted_ts<=0 or
            type(now) not in (int,float) or not math.isfinite(now) or now<admitted_ts):
        raise ValueError('Invalid recipient admission or completion clock.')
    with write_transaction(conn):
        suffix=' FOR UPDATE' if getattr(conn,'dialect','sqlite')=='postgres' else ''
        live=conn.execute("SELECT * FROM notification_deliveries WHERE id=?"+suffix,(ident,)).fetchone()
        if not live or dict(live)!=dict(admitted):
            raise ValueError('Receipt claim no longer current.')
        saved=records(conn,ident)
        unknown=[r['recipient'] for r in saved if r['state']=='UNKNOWN']
        # Both projections must identify the same admitted attempt. Never
        # manufacture an acceptance from incomplete or altered evidence.
        if not pending or len(saved)>32 or unknown!=pending or len(set(pending))!=len(pending):
            raise ValueError('Receipt claim membership changed.')
        journal=[dict(r) for r in conn.execute(
            "SELECT * FROM notification_recipient_attempts WHERE delivery_id=? AND attempt=? ORDER BY recipient LIMIT 33",
            (ident,attempt)).fetchall()]
        if ([r['recipient'] for r in journal]!=sorted(pending) or
                any(r['state']!='UNKNOWN' or r['completed_ts'] is not None or r['smtp_code'] is not None or
                    r['admitted_ts']!=admitted_ts for r in journal) or
                any(r['attempted_ts']!=admitted_ts or r['smtp_code'] is not None or
                    not 1<=r['attempts']<=attempt for r in saved if r['state']=='UNKNOWN')):
            raise ValueError('Recipient attempt evidence no longer current.')
        if not isinstance(outcomes,dict) or set(outcomes)!=set(pending):
            outcomes={a:('UNKNOWN',None) for a in pending}
        # The existing route and attempt bounds limit one delivery to 32*32 rows.
        # Preserve all non-current attempt rows, not just the current receipt.
        def historical_journal():
            return [dict(r) for r in conn.execute(
                "SELECT * FROM notification_recipient_attempts WHERE delivery_id=? AND attempt<>? ORDER BY attempt,recipient LIMIT 1025",
                (ident,attempt)).fetchall()]
        history=historical_journal()
        if len(history)+len(journal)>32*32 or any(not 1<=r['attempt']<attempt for r in history):
            raise ValueError('Recipient historical evidence inconsistent.')
        expected_projection={r['recipient']:dict(r) for r in saved}
        expected_journal={r['recipient']:dict(r) for r in journal}
        for a in pending:
            value=outcomes[a]
            state,code=value if isinstance(value,(tuple,list)) and len(value)==2 else ('UNKNOWN',None)
            if not isinstance(state,str) or state not in {'ACCEPTED','RETRY','REJECTED','UNKNOWN'} or (state=='RETRY' and (type(code) is not int or not 400<=code<500)) or (state=='REJECTED' and (type(code) is not int or not 500<=code<600)) or (state in {'ACCEPTED','UNKNOWN'} and code is not None):
                state,code='UNKNOWN',None
            if state=='RETRY' and attempt>=min(32,max_attempts):
                state='EXHAUSTED'
            projected=conn.execute("UPDATE notification_recipient_receipts SET state=?,smtp_code=? WHERE delivery_id=? AND recipient=? AND state='UNKNOWN'",(state,code,ident,a))
            if projected.rowcount!=1:
                raise ValueError('Missing recipient receipt projection.')
            completed_ts=time.time()
            changed=conn.execute("UPDATE notification_recipient_attempts SET state=?,smtp_code=?,completed_ts=? WHERE delivery_id=? AND recipient=? AND attempt=? AND completed_ts IS NULL",(state,code,completed_ts,ident,a,attempt))
            if changed.rowcount!=1:
                raise ValueError('Missing or already completed recipient attempt receipt.')
            expected_projection[a].update(state=state,smtp_code=code)
            expected_journal[a].update(state=state,smtp_code=code,completed_ts=completed_ts)
        states=[r['state'] for r in expected_projection.values()]
        if all(s=='ACCEPTED' for s in states):
            terminal,deadline,error='SENT',now,''
        elif 'UNKNOWN' in states:
            # A mixed ambiguous envelope is terminal. Do not send even known
            # transient recipients again without independent reconciliation.
            cancel(conn,ident)
            for r in expected_projection.values():
                if r['state']=='RETRY':
                    r['state']='SUPPRESSED'
            terminal,deadline,error='FAILED',now,'SMTP submission outcome uncertain; retry suppressed'
        elif 'RETRY' in states:
            delay=min(cap,base*(2**(attempt-1)))
            terminal,deadline,error='RETRY',now+delay,'Known transient recipient rejection; fixed route only'
        else:
            terminal,deadline,error='FAILED',now,'One or more recipients rejected or exhausted'
        result=db.update_notification(ident,terminal,attempt,now,next_attempt_ts=deadline,error=error)
        expected_delivery=dict(admitted,state=terminal,attempts=attempt,last_attempt_ts=now,
                               next_attempt_ts=deadline,sent_ts=now if terminal=='SENT' else None,last_error=error)
        if result!=expected_delivery:
            raise ValueError('Recipient completion evidence changed.')
        db.audit('notification-policy','notification_recipient_receipt',str(ident),result['state'])
        if result['state']=='SENT' and alert_before is not None:
            from . import notification_https
            notification_https.stage(lifecycle,result,now,alert_before)
        final=records(conn,ident)
        final_journal=[dict(r) for r in conn.execute(
            "SELECT * FROM notification_recipient_attempts WHERE delivery_id=? AND attempt=? ORDER BY recipient LIMIT 33",
            (ident,attempt)).fetchall()]
        final_delivery=conn.execute("SELECT * FROM notification_deliveries WHERE id=?",(ident,)).fetchone()
        if (len(final)!=len(expected_projection) or any(expected_projection.get(r['recipient'])!=r for r in final)
                or len(final_journal)!=len(expected_journal) or any(expected_journal.get(r['recipient'])!=r for r in final_journal)
                or historical_journal()!=history
                or not final_delivery or dict(final_delivery)!=expected_delivery or result!=expected_delivery):
            raise ValueError('Recipient completion evidence changed.')
        return result
