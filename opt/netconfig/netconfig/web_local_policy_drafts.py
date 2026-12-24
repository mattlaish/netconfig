"""Admin-only HTML review of saved non-executable proposals; no apply route."""
from html import escape
from .local_storage import DB_ERRORS

from .local_policy_drafts import Drafts, _TYPES, _rev
from .template_policy_draft import fields


def _e(value):
    return escape(str(value),quote=True)


def _hidden(key,value):
    return f'<input type=hidden name="{_e(key)}" value="{_e(value)}">'


def _form(csrf,**values):
    return '<form method=post action="/device-template-action">'+csrf+''.join(_hidden(k,v) for k,v in values.items())


def list_button(csrf):
    return _form(csrf)+'<button name=action value=persistent_draft_list>Saved disabled policy drafts and history</button></form>'


def open_button(name,revision,csrf):
    return _form(csrf,name=name,revision=revision)+'<button name=action value=persistent_draft_open>Manage persistent disabled draft</button></form>'


def _value(value):
    return 'Unspecified' if value is None or value=='' else _e(value)


def page(handler,sess,form):
    def send(body,status=200):
        return handler._send(handler._page('Saved disabled policy drafts',body,sess),status,headers=[('Cache-Control','no-store')])
    try:
        if sess.get('role')!='admin':
            raise PermissionError('Administrator required.')
        if any(type(v) is not list or len(v)!=1 or type(v[0]) is not str for v in form.values()):
            raise ValueError('Choose single draft values.')
        f={k:v[0] for k,v in form.items()};actor=sess.get('username','');action=f.get('action')
        service=Drafts(handler.manager.db);csrf=handler._csrf_field()
        if action=='persistent_draft_list' and set(f)=={'action','csrf'}:
            body='<div class=panel><h2>Saved disabled policy draft history</h2><p>Retained even when the original template is deleted.</p>'
            for name,rev in service.series(actor):
                body+=f'<p>{_e(name)} · {_e(rev)}</p>'+open_button(name,rev,csrf)
            return send(body+'</div><p><a href="/device-templates">Return to templates</a></p>')
        base={'action','csrf','name','revision'}
        if not base.issubset(f):
            raise ValueError('Choose a saved pack and revision.')
        name,rev=f['name'],f['revision'];snap=service.snapshot(actor,name,rev);history=snap['history'];pack=snap['pack'];schema=fields(pack)
        expected=base|{'expected'}
        comparison=None;message=''
        if action=='persistent_draft_save' and set(f)==expected|{x['key'] for x in schema}:
            service.save(actor,name,rev,f['expected'],{x['key']:f[x['key']] for x in schema});message='Draft revision saved.'
        elif action=='persistent_draft_restore' and set(f)==expected|{'origin'}:
            service.save(actor,name,rev,f['expected'],restore=f['origin']);message='Historical proposal restored as a new revision.'
        elif action=='persistent_draft_compare' and set(f)==base|{'view','capability','sensor_id'}:
            comparison=service.compare(actor,name,rev,f['view'],f['capability'],f['sensor_id'])
        elif action!='persistent_draft_open' or set(f) not in (base,base|{'view'},base|{'view','baseline'}):
            raise ValueError('Unknown or incomplete draft action.')
        if message:
            snap=service.snapshot(actor,name,rev);history=snap['history'];pack=snap['pack']
        current=len(history);view=_rev(f['view']) if 'view' in f else current
        if not 0<=view<=current or (current and view==0):
            raise ValueError('Draft revision unavailable.')
        values=history[view-1]['proposal'] if view else {x['key']:'' for x in schema}
        baseline=_rev(f['baseline']) if 'baseline' in f else max(0,view-1)
        if baseline>current:
            raise ValueError('Comparison revision unavailable.')
        previous=history[baseline-1]['proposal'] if baseline else {x['key']:'' for x in schema}
        body=(f'<div class=panel><h2>Persistent disabled policy draft</h2><p>{_e(name)} · {_e(rev)} · {_e(pack["preset"])}</p>'
              f'<p>Current draft revision {current}; viewing {view}. {_e(message)}</p>'
              '<p>Disabled / not deployable. Actual compatibility: Unknown. This journal is not an executable configuration. No Apply or activation.</p>')
        if not snap['editable']:
            body+='<p>Original pack unavailable or changed. Retained history is read-only.</p>'
        if snap['editable'] and view==current:
            body+=_form(csrf,name=name,revision=rev,expected=current)
            for x in schema:
                k=x['key'];body+=f'<label>{_e(k)} ({_e(x["unit"])}) <input name="{_e(k)}" maxlength=24 value="{_e(values[k])}"></label>'
            body+='<button name=action value=persistent_draft_save>Validate and save new draft revision</button></form>'
        body+=f'<h3>Historical field comparison</h3><p>Baseline revision {baseline}; selected revision {view}. Blank is unspecified, not zero or inherited.</p>'
        if view:
            body+=_form(csrf,name=name,revision=rev,view=view)+'<label>Baseline revision <select name=baseline>'
            for n in range(current+1):
                body+=f'<option value={n}'+(' selected' if n==baseline else '')+f'>{n}</option>'
            body+='</select></label><button name=action value=persistent_draft_open>Compare revisions</button></form>'
        body+='<table><tr><th>Field</th><th>Baseline revision</th><th>Selected revision</th></tr>'
        for x in schema:
            k=x['key'];body+=f'<tr><td>{_e(k)}</td><td>{_value(previous[k])}</td><td>{_value(values[k])}</td></tr>'
        body+='</table><h3>Retained revisions</h3>'
        for item in reversed(history):
            n=item['revision'];body+=f'<p>Revision {n} · {_e(item["saved_at"])} · {_e(item["actor"])} · Restored from {_e(item["restored_from"] or "—")}</p>'
            body+=_form(csrf,name=name,revision=rev,view=n)+'<button name=action value=persistent_draft_open>View revision</button></form>'
        if snap['editable'] and 1<=view<current:
            body+=_form(csrf,name=name,revision=rev,expected=current,origin=view)+'<button name=action value=persistent_draft_restore>Restore selected proposal as new revision</button></form>'
        if view and any(k in _TYPES for k in pack['selected']):
            body+='<h3>Compare with explicitly selected saved channel settings</h3><p>Use the exact saved Channel Sensor ID from existing channel management. Only exact type and definition matches are accepted. No target, samples or credentials are read; this is stored limits, not observed state or effective runtime proof.</p>'
            body+=_form(csrf,name=name,revision=rev,view=view)+'<label>Capability <select name=capability>'
            for k in pack['selected']:
                if k in _TYPES:
                    body+=f'<option value="{_e(k)}">{_e(k)}</option>'
            body+='</select></label><label>Saved Channel Sensor ID <input name=sensor_id required maxlength=32></label><button name=action value=persistent_draft_compare>Read saved settings and compare</button></form>'
        if current:
            body+=_form(csrf,name=name,revision=rev)+'<button name=action value=resource_assoc_open>Manage saved resource associations and group differences</button></form>'
        if comparison is not None:
            sensor_rev,rows=comparison;body+=f'<h3>Saved channel setting difference</h3><p>Selected saved sensor ID {_e(f["sensor_id"])} · revision {_e(sensor_rev)}; no binding or change.</p><table><tr><th>Field</th><th>Saved setting</th><th>Proposal</th></tr>'
            for k,a,b in rows:
                body+=f'<tr><td>{_e(k)}</td><td>{_value(a)}</td><td>{_value(b)}</td></tr>'
            body+='</table>'
        return send(body+'</div>'+list_button(csrf)+'<p><a href="/device-templates">Return to templates</a></p>')
    except PermissionError:
        return send('<p>Administrator required.</p>',403)
    except ValueError as exc:
        return send('<p class=err>'+_e(exc)+'</p><p><a href="/device-templates">Reopen saved templates</a></p>',400)
    except (*DB_ERRORS,RuntimeError):
        return send('<p class=err>Local draft storage unavailable. No automatic repair; reopen or recover from verified backup.</p>',409)
