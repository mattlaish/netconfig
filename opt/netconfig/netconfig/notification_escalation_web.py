"""Global and existing-scoped escalation editor; writes only through existing policy review/save."""
import html
import json
from . import notification_policy as policy, mailer


def editor(manager,raw,revision,csrf,index=None):
    p=json.loads(raw)
    scoped=index is not None
    if scoped:
        entries=p.get('scope_overrides',[])
        if type(index) is not int or not 0<=index<len(entries):
            raise ValueError('Invalid escalation scope')
        p=entries[index]
    trio={'escalation_seconds','escalation_recipients','escalation_levels'}
    mode='override' if not scoped or trio&set(p) else 'inherit'
    allowed=sorted(set(mailer._recipients(mailer.smtp_config(manager.settings))))
    levels=[dict(after_seconds=p.get('escalation_seconds',0),recipients=p.get('escalation_recipients',[]))]+p.get('escalation_levels',[])
    title='Global escalation levels' if not scoped else 'Scoped escalation: '+p['scope']+' / '+p['target']
    body=('<div class="panel"><h2>'+html.escape(title)+'</h2><p>Offsets are seconds from the successful opening; use 0 to disable a level. '
          'Additional levels require tracked receipts and increasing offsets. Scoped overrides still take precedence. '
          'Only existing approved recipients are selectable; no messages are sent by this editor.</p><form method="post" action="/notification-policy">'+csrf+
          '<input type="hidden" name="base" value="'+html.escape(revision,quote=True)+'">')
    if scoped:
        body+=f'<input type="hidden" name="scope_index" value="{index}"><label>Escalation mode</label><select name="mode">'+''.join('<option value="'+v+'"'+(' selected' if v==mode else '')+'>'+v.title()+'</option>' for v in ('inherit','override'))+'</select>'
    for i in range(3):
        level=levels[i] if i<len(levels) else {'after_seconds':0,'recipients':[]}
        opts=''.join('<option value="'+html.escape(a,quote=True)+'"'+(' selected' if a in level['recipients'] else '')+'>'+html.escape(a)+'</option>' for a in allowed)
        body+=f'<h3>Level {i+1}</h3><label>Offset (seconds)</label><input type="number" name="offset{i}" min="0" max="604800" value="{level["after_seconds"]}" required><label>Recipients</label><select name="recipients{i}" multiple size="4">{opts}</select>'
    return body+'<button name="action" value="escalation_review">Review escalation change</button></form></div>'


def proposal(manager,form):
    required={'csrf','action','base',*(f'offset{i}' for i in range(3))}
    optional={f'recipients{i}' for i in range(3)}
    scoped='scope_index' in form or 'mode' in form
    if scoped:
        required|={'scope_index','mode'}
    if not required<=set(form) or set(form)-required-optional or any(len(form[k])!=1 for k in required):
        raise ValueError('Invalid escalation form.')
    if not policy.web_enabled():
        raise ValueError('OS administrator has not enabled Web policy management.')
    raw,revision=policy._authority(manager.settings,manager.db.conn)
    if form['base'][0]!=revision:
        raise ValueError('Escalation editor is stale; reopen policy.')
    data=json.loads(raw); target=data; levels=[]; disabled=False
    if scoped:
        raw_index=form['scope_index'][0]; mode=form['mode'][0]
        if not raw_index.isascii() or not raw_index.isdigit() or len(raw_index)>2 or mode not in ('inherit','override'):
            raise ValueError('Invalid escalation scope or mode')
        index=int(raw_index);entries=data.get('scope_overrides',[])
        if not 0<=index<len(entries):
            raise ValueError('Invalid escalation scope')
        target=entries[index]
        if mode=='inherit':
            for key in ('escalation_seconds','escalation_recipients','escalation_levels'):
                target.pop(key,None)
            if set(target)=={'scope','target','binding'}:
                del entries[index]
            result=policy.canonical(data);policy.parse(manager.settings,result)
            return result,revision
    for i in range(3):
        offset=form[f'offset{i}'][0];recipients=form.get(f'recipients{i}',[])
        if not offset.isascii() or not offset.isdigit() or len(offset)>6:
            raise ValueError('Invalid escalation offset.')
        offset=int(offset)
        if bool(offset)!=bool(recipients) or (offset and disabled):
            raise ValueError('Use contiguous levels with explicit recipients, or disable with no recipients.')
        if not offset:
            disabled=True
        if i==0:
            target['escalation_seconds']=offset;target['escalation_recipients']=recipients
        elif offset:
            levels.append({'after_seconds':offset,'recipients':recipients})
    target['escalation_levels']=levels
    result=policy.canonical(data);policy.parse(manager.settings,result)
    return result,revision


def route_review(effective, recipients, label, opening, alert_state, notifications_enabled):
    """Render current configuration, not the admission plan of an existing delivery.

    The existing effective-policy preview supplies all policy fields and SMTP
    recipients. Never obtain Vault proofs, resolve destinations or queue work here.
    """
    from . import notification_https as https

    def esc(value):
        return html.escape(str(value), quote=True)

    sources=effective.get('scope_sources',{})
    def origins(*fields):
        return '; '.join(f'{field}: {sources.get(field,"global")}' for field in fields)

    def names(values):
        return ', '.join(values) if values else 'None — deferred'

    # A configured policy and an actual admitted historical route are different.
    # Do not reconstruct an opening marker or obtain endpoint credentials.
    try:
        mode=https.independent_alias()
        configured=https.routes()
    except (ValueError,TypeError,AttributeError,RecursionError):
        mode='invalid'
        configured={}
    plan=effective.get('https_routes')
    if mode=='@policy' and (not plan or any(a not in configured for group in plan.values() for a in group)):
        mode='invalid'
    if mode=='invalid':
        return ('<div class="panel" id="notification-route-review"><h2>Configured notification route plan</h2>'
                '<p>Invalid or unavailable HTTPS configuration — no route readiness established. '
                'No alternative route is inferred. Current configuration review only; no delivery guarantee.</p></div>')
    elif mode=='@policy':
        mode_text='Independent HTTPS — current reviewed policy plan'
    elif mode is not None:
        mode_text='Independent HTTPS — current fixed alias'
    else:
        mode_text='SMTP policy route'
        if configured:
            mode_text+='; configured companion aliases: '+names(sorted(configured))+' (conditional on tracked SMTP acceptance)'

    rows=[]
    def row(stage, timing, destination, source):
        rows.append('<tr><th scope="row">'+esc(stage)+'</th><td>'+esc(timing)+'</td><td>'+esc(destination)+'</td><td>'+esc(source)+'</td></tr>')

    def destination(kind, smtp=None):
        if mode=='@policy':
            return 'HTTPS aliases: '+names(plan.get(kind,plan['default']))+(' (explicit)' if kind in plan else ' (default)')
        if mode is not None:
            return 'HTTPS alias: '+mode
        return smtp if smtp is not None else 'SMTP route selected at delivery time'

    def route_origin(*smtp_fields):
        if mode=='@policy':
            return origins('https_routes')
        if mode is not None:
            return 'OS fixed alias'
        return origins(*smtp_fields)

    row('Opening',f'Down delay: {effective["down_delay_seconds"]} s (where applicable)',
        destination('ALERT_OPEN',f'SMTP now ({label}): {names(recipients)}'),
        origins('down_delay_seconds')+'; '+route_origin('timezone','shifts','holidays','rotation','fallback'))
    count=effective['max_repeats']
    row('Reminder',f'Interval {effective["repeat_seconds"]} s after latest opening or follow-up attempt/creation; maximum {count}' if count else 'Disabled',
        destination('ALERT_REMINDER') if count else 'Not configured',origins('repeat_seconds','max_repeats')+'; '+route_origin('timezone','shifts','holidays','rotation','fallback'))
    levels=[{'after_seconds':effective['escalation_seconds'],'recipients':effective['escalation_recipients']}]+effective.get('escalation_levels',[])
    # Separate offset configuration applies only to a policy-planned opening.
    custom=mode=='@policy' and 'https_escalation_seconds' in effective
    offsets=effective['https_escalation_seconds'] if custom else [level['after_seconds'] for level in levels]
    for i,kind in enumerate(policy.ESCALATIONS):
        offset=offsets[i] if i<len(offsets) else 0
        fields=('https_escalation_seconds',) if custom else (('escalation_seconds',) if i==0 else ('escalation_levels',))
        smtp=names(levels[i]['recipients']) if i<len(levels) else 'None — deferred'
        row(f'Escalation {i+1}',f'{offset} s after successful opening' if offset else 'Disabled',
            destination(kind,smtp) if offset else 'Not configured',origins(*fields)+'; '+route_origin('escalation_recipients' if i==0 else 'escalation_levels'))
    row('Recovery',f'Recovery delay: {effective["recovery_delay_seconds"]} s (where applicable)',
        destination('ALERT_RESOLVED'),origins('recovery_delay_seconds')+'; '+route_origin('timezone','shifts','holidays','rotation','fallback'))
    opening_text=('No retained opening row.' if not opening else
                  f'Latest opening #{opening["id"]}: {opening["state"]}.')
    return ('<div class="panel" id="notification-route-review"><h2>Configured notification route plan</h2>'
            '<p>Current configuration for a new opening, not a historical admitted route, due-time prediction or delivery guarantee. '
            'Endpoint credentials, authority proofs and readiness are not checked here.</p>'
            '<p>'+esc(mode_text)+'</p><p>Notifications setting: '+('On' if notifications_enabled else 'Off')+
            '; alert state: '+esc(alert_state)+'. '+esc(opening_text)+'</p>'
            '<table><thead><tr><th>Stage</th><th>Configured timing</th><th>Configured destination</th><th>Field origin</th></tr></thead><tbody>'+
            ''.join(rows)+'</tbody></table>'
            '<p>Reminders and escalations require an OPEN alert, current firing evidence, a successful opening and applicable predecessor receipts. '
            'Acknowledgement or resolution stops follow-ups; maintenance, pauses, dependencies, pending work, changed authority and other delivery checks can prevent admission. '
            'No future shift, send time, receipt or actual route is predicted. Historical delivery records remain authoritative for admitted attempts.</p></div>')
