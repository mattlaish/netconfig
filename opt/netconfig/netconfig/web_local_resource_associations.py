"""Existing administrator-only template action; no execution or policy export."""
from .local_storage import DB_ERRORS
from .local_resource_associations import Associations
from .local_policy_drafts import _TYPES
from .web_local_policy_drafts import _e,_form,_value,open_button


def page(handler,sess,form):
    def send(body,status=200):
        return handler._send(handler._page('Saved resource associations',body,sess),status,headers=[('Cache-Control','no-store')])
    try:
        if sess.get('role')!='admin':
            raise PermissionError('Administrator required.')
        if any(type(v) is not list or len(v)!=1 or type(v[0]) is not str for v in form.values()):
            raise ValueError('Choose single association values.')
        f={k:v[0] for k,v in form.items()};base={'csrf','action','name','revision'}
        if not base.issubset(f):
            raise ValueError('Choose a saved draft.')
        actor=sess.get('username','');name,rev=f['name'],f['revision'];action=f['action'];csrf=handler._csrf_field()
        service=Associations(handler.manager.db);ref=dict(name=name,revision=rev)
        assoc=base|{'expected','draft_revision','capability','sensor_id'}
        if action=='resource_assoc_preview' and set(f)==assoc:
            binding,token,rows=service.preview(actor,name,rev,f['expected'],f['draft_revision'],f['capability'],f['sensor_id'])
            body=(f'<div class=panel><h2>Confirm administrative resource association</h2><p>{_e(name)} · {_e(rev)} · Draft revision {_e(f["draft_revision"])}</p>'
                  f'<p>Capability {_e(binding["capability"])} · Saved Sensor ID {_e(binding["sensor_id"])} · revision {_e(binding["sensor_revision"])}</p>'
                  '<p>This is an administrative association only, not physical identity, active configuration or execution authority.</p>'
                  '<table><tr><th>Field</th><th>Saved setting</th><th>Draft</th></tr>')
            for k,a,b in rows:
                body+=f'<tr><td>{_e(k)}</td><td>{_value(a)}</td><td>{_value(b)}</td></tr>'
            body+='</table>'+_form(csrf,**ref,expected=f['expected'],draft_revision=f['draft_revision'],capability=f['capability'],sensor_id=f['sensor_id'],confirmation=token)
            body+='<button name=action value=resource_assoc_confirm>Confirm and save administrative association</button></form></div>'
            return send(body+_form(csrf,**ref)+'<button name=action value=resource_assoc_open>Return without saving</button></form>')
        message=''
        if action=='resource_assoc_confirm' and set(f)==assoc|{'confirmation'}:
            service.confirm(actor,name,rev,f['expected'],f['draft_revision'],f['capability'],f['sensor_id'],f['confirmation']);message='Administrative association saved.'
        elif action=='resource_assoc_cancel' and set(f)==base|{'expected','capability'}:
            service.cancel(actor,name,rev,f['expected'],f['capability']);message='Administrative association cancelled; history retained.'
        elif action!='resource_assoc_open' or set(f)!=base:
            raise ValueError('Unknown or incomplete association action.')
        snap=service.snapshot(actor,name,rev)
        body=(f'<div class=panel><h2>Saved resource associations and group differences</h2><p>{_e(name)} · {_e(rev)}</p>'
              f'<p>Draft revision {snap["draft_revision"]}; association revision {snap["revision"]}. {_e(message)}</p>'
              '<p>Only explicitly selected saved Channel Sensor IDs. Stored limits, not effective runtime proof. Actual device identity and compatibility: Unknown. No Apply or activation.</p>')
        if not snap['editable']:
            body+='<p>Original pack changed or unavailable. No new associations; cancellation and history remain available.</p>'
        body+='<h3>Group review</h3>'
        for g in snap['groups']:
            cap=g['capability'];b=g['binding'];body+=f'<h4>{_e(cap)} — {_e(g["status"])}</h4>'
            if b:
                body+=f'<p>Saved Sensor ID {_e(b["sensor_id"])} · confirmed Sensor revision {_e(b["sensor_revision"])} · draft revision {b["draft_revision"]}</p>'
                body+=_form(csrf,**ref,expected=snap['revision'],capability=cap)+'<button name=action value=resource_assoc_cancel>Cancel administrative association</button></form>'
            if snap['editable'] and cap in _TYPES:
                body+=_form(csrf,**ref,expected=snap['revision'],draft_revision=snap['draft_revision'],capability=cap)
                body+=f'<label>Exact saved Sensor ID <input name=sensor_id required maxlength=32 value="{_e(b["sensor_id"] if b else "")}"></label><button name=action value=resource_assoc_preview>Review explicit resource association</button></form>'
            if g['fields']:
                body+='<table><tr><th>Field</th><th>Saved setting</th><th>Draft</th><th>Comparison</th></tr>'
                for k,a,b,state in g['fields']:
                    body+=f'<tr><td>{_e(k)}</td><td>{_value(a)}</td><td>{_value(b)}</td><td>{_e(state)}</td></tr>'
                body+='</table>'
        body+='<h3>Retained association history</h3><table><tr><th>Revision</th><th>Time / Actor</th><th>Action</th><th>Capability</th><th>Sensor ID / Revision</th><th>Draft revision</th></tr>'
        for r in reversed(snap['history']):
            body+=f'<tr><td>{r["revision"]}</td><td>{_e(r["saved_at"])} · {_e(r["actor"])}</td><td>{_e(r["action"])}</td><td>{_e(r["capability"])}</td><td>{_e(r["sensor_id"])} · {_e(r["sensor_revision"])}</td><td>{r["draft_revision"]}</td></tr>'
        body+='</table></div>'+open_button(name,rev,csrf)
        return send(body)
    except PermissionError:
        return send('<p>Administrator required.</p>',403)
    except ValueError as exc:
        return send('<p class=err>'+_e(exc)+'</p><p><a href="/device-templates">Reopen saved templates</a></p>',400)
    except (*DB_ERRORS,RuntimeError):
        return send('<p class=err>Local association storage unavailable. No automatic repair; reopen or recover from verified backup.</p>',409)
