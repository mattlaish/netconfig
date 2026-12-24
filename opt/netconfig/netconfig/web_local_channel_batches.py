"""Render only non-secret saved Channel batch settings on existing admin page."""
import html
import json
import secrets
import time

from . import local_channel_batches as batches


def _escape(v):
    return html.escape(str(v), quote=True)


def _table(targets, *, reverse=False):
    inner = '<table><tr><th>Device / Sensor ID</th><th>Before</th><th>After</th></tr>'
    for target in targets:
        before, after = target['before'], target['after']
        if reverse:
            before, after = after, dict(primary=before['primary'],limits=before['limits'],revision='New revision on confirmation')
        inner += '<tr><td>'+_escape(target['device'])+'<br>'+_escape(target['id'])+'</td><td>'+_escape(json.dumps(before,sort_keys=True))+'</td><td>'+_escape(json.dumps(after,sort_keys=True))+'</td></tr>'
    return inner+'</table>'


def panel(handler, sess, *, selected=None, preview=None):
    manager = handler.manager
    if not batches.supported(manager.db):
        return '<p>Persistent Channel batch history and recovery require SQLite or PostgreSQL.</p>'
    csrf = handler._csrf_field()
    form = '<form method=post action="/monitor-inheritance">'+csrf
    inner = '<h3>Saved Channel batch history and recovery</h3><p>Only complete new local batches are restorable. Legacy audit entries cannot reconstruct prior settings. Recovery changes local primary and limits only, requires the exact original scope and current target revisions, and never runs checks.</p>'
    rows = batches.history(manager, sess['username'])
    inner += '<table><tr><th>Batch ID</th><th>Group</th><th>Saved UTC</th><th>Actor</th><th>Targets</th><th>Status</th></tr>'
    for row in rows:
        state = 'Restore record' if row['restored_from'] else 'Restored' if row['restored_by'] else 'Not restored (eligibility requires preview)'
        inner += '<tr>'+''.join('<td>'+_escape(x)+'</td>' for x in (row['id'],row['group'],row['saved_at'],row['actor'],row['count'],state))+'</tr>'
    inner += '</table><p>Latest 50 records; older complete batches may be opened by exact ID.</p>'
    inner += form+'<label>Saved batch ID</label><input name=batch_id required maxlength=32><button name=action value=channel-history>Open batch history</button></form>'
    if selected:
        inner += '<h3>Saved batch '+_escape(selected['id'])+'</h3><p>Group: '+_escape(selected['payload']['group'])+'; source Sensor: '+_escape(selected['payload']['source_id'])+'</p>'+_table(selected['payload']['targets'])
        if selected['restored_from']:
            inner += '<p>Restored from '+_escape(selected['restored_from'])+'</p>'
        elif selected['restored_by']:
            inner += '<p>Restored by '+_escape(selected['restored_by'])+'</p>'
        else:
            inner += form+'<input type=hidden name=batch_id value="'+_escape(selected['id'])+'"><button name=action value=channel-restore-preview>Preview whole batch restore</button></form>'
    if preview:
        token = secrets.token_urlsafe(24)
        sess['channel_batch_restore_preview'] = dict(token=token,created=time.time(),preview=preview)
        inner += '<h3>Review exact whole Channel batch restore</h3><p>Batch '+_escape(preview['batch'])+'; '+str(len(preview['payload']['targets']))+' Sensors. All or none. No device commands or checks.</p>'+_table(preview['payload']['targets'],reverse=True)
        inner += form+'<input type=hidden name=token value="'+token+'"><button name=action value=channel-restore-apply>Restore reviewed Channel batch</button></form>'
    return inner
