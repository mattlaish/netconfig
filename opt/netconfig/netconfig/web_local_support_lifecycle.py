"""Administrator-only local reference journal. No runtime or external access."""
from html import escape
from .local_storage import DB_ERRORS
from difflib import unified_diff

from .local_support_lifecycle import Lifecycle, _rev
from .support_lifecycle_review import PRODUCT_HEADER
from .web_support_lifecycle_review import PATH, _send, _allowed


def _e(v):
    return escape(str(v), quote=True)


def _form(csrf, **fields):
    return f'<form method="post" action="{PATH}">' + csrf + ''.join(
        f'<input type="hidden" name="{_e(k)}" value="{_e(v)}">' for k,v in fields.items())


def open_button(csrf):
    return _form(csrf) + '<button name="action" value="catalog_open">Manage saved product lifecycle references</button></form>'


def _rows(report):
    body = '<table><tr><th>Product descriptor</th><th>Supplied date comparison</th><th>Source / reported / review through / support through</th><th>Actual support</th></tr>'
    for row in report['rows']:
        refs = '<ul>' + ''.join(f'<li>{_e(r["source"])} — {_e(r["reported_date"])} / {_e(r["review_until"])} / {_e(r["support_end"] or "Unknown")}</li>' for r in row['references']) + '</ul>'
        body += '<tr><td>' + _e(' / '.join(row[k] for k in PRODUCT_HEADER)) + '</td><td>' + _e(row['comparison'])
        if row['days_to_supplied_end'] is not None:
            body += f' ({row["days_to_supplied_end"]} days to supplied end)'
        body += f'</td><td>{refs}</td><td>Unknown</td></tr>'
    return body + '</table>'


def page(handler, sess, form):
    def send(body, status=200):
        return _send(handler, sess, body + '<p><a href="'+PATH+'">Return to offline support review</a></p>', status)
    if not _allowed(handler, sess):
        return send('<p>Administrator required.</p>',403)
    try:
        if any(type(v) is not list or len(v)!=1 or type(v[0]) is not str for v in form.values()):
            raise ValueError('Invalid lifecycle form.')
        f={k:v[0] for k,v in form.items()}; action=f.get('action'); base={'action','csrf'}; actor=sess['username']; csrf=handler._csrf_field()
        svc=Lifecycle(handler.manager.db); message=''; selected=None; view=None
        if action=='catalog_open' and set(f)==base:
            pass
        elif action=='catalog_save' and set(f)==base|{'expected','products','references'}:
            svc.change(actor,f['expected'],'catalog',products=f['products'],references=f['references']);message='Reference catalog revision saved; existing associations require reconfirmation.'
        elif action=='catalog_restore' and set(f)==base|{'expected','origin'}:
            svc.change(actor,f['expected'],'restore',origin=f['origin']);message='Historical reference catalog restored as a new revision; associations not restored.'
        elif action=='catalog_view' and set(f)==base|{'view'}:
            view=_rev(f['view'])
        elif action=='catalog_select' and set(f)==base|{'expected','name','index'}:
            selected=svc.select_asset(actor,f['expected'],f['name'],f['index'])
        elif action=='catalog_link' and set(f)==base|{'expected','name','index','stamp','confirm'} and f['confirm']=='yes':
            svc.change(actor,f['expected'],'link',name=f['name'],index=f['index'],stamp=f['stamp']);message='Administrative association recorded.'
        elif action=='catalog_unlink' and set(f)==base|{'expected','name'}:
            svc.change(actor,f['expected'],'unlink',name=f['name']);message='Administrative association removed; history retained.'
        else:
            raise ValueError('Invalid lifecycle action.')
        snap=svc.snapshot(actor); state=snap['state']; current=snap['revision']; history=snap['history']; report=snap['report']
        body='<div class="panel"><h2>Local product lifecycle management</h2><p>Administrator-supplied reference statements, not independently verified vendor data. No external retrieval or firmware inference. Actual support and physical identity remain Unknown.</p>'
        body+=f'<p>Revision {current}; catalog revision {state["catalog_revision"]}; UTC review date {_e(report["as_of_utc"])}. {_e(message)}</p>'
        body+=_rows(report)
        body+='<h3>Save reference catalog revision</h3><p>Replace the supplied catalog explicitly; previous versions are retained. Every catalog change invalidates association confirmation until manually reconfirmed.</p>'
        body+=_form(csrf,expected=current)+f'<label>Products CSV<textarea name="products" required rows="5" maxlength="16384">{_e(state["products"])}</textarea></label><label>Reference CSV<textarea name="references" required rows="7" maxlength="16384">{_e(state["references"])}</textarea></label><button name="action" value="catalog_save">Save new reference catalog revision</button></form>'
        body+='<h3>Administrative asset associations</h3><p>Exact saved asset name only. No device discovery, host, credentials, observations or version inference. Association is not actual product identity.</p>'
        for link in snap['links']:
            body+=f'<p>{_e(link["name"])} — {_e(" / ".join(link["key"]))} · {_e(link["status"])} · {_e(link["comparison"])} · Actual support: Unknown</p>'
            body+=_form(csrf,expected=current,name=link['name'])+'<button name="action" value="catalog_unlink">Remove administrative association (retain history)</button></form>'
        if report['rows']:
            body+=_form(csrf,expected=current)+'<label>Exact saved asset name <input name="name" required maxlength="128"></label><label>Catalog product <select name="index">'
            for i,r in enumerate(report['rows']):
                body+=f'<option value="{i}">{_e(" / ".join(r[k] for k in PRODUCT_HEADER))}</option>'
            body+='</select></label><button name="action" value="catalog_select">Review explicit administrative association</button></form>'
        if selected:
            # Preserve original expected revision rather than silently accepting a later snapshot.
            if _rev(f['expected']) != current:
                raise ValueError('Lifecycle revision changed; reopen review.')
            body+=f'<h3>Confirm selected association</h3><p>{_e(selected["name"])} → {_e(" / ".join(selected["key"]))}. No inventory modification or identity proof.</p>'
            body+=_form(csrf,expected=f['expected'],name=selected['name'],index=f['index'],stamp=selected['stamp'])+'<label><input type="checkbox" name="confirm" value="yes" required> Confirm administrative reference association</label><button name="action" value="catalog_link">Save association</button></form>'
        body+='<h3>Revision history</h3>'
        for row in reversed(history):
            n=row['revision'];body+=f'<p>Revision {n} · {_e(row["operation"])} · {_e(row["actor"])} · {_e(row["saved_at"])} · Restored from {_e(row["restored_from"] or "—")}</p>'
            body+=_form(csrf,view=n)+'<button name="action" value="catalog_view">View historical revision and differences</button></form>'
        if view is not None:
            if not 1<=view<=current:
                raise ValueError('Historical revision unavailable.')
            old=history[view-1]['state'];body+=f'<h3>Historical revision {view} compared with current {current}</h3>'
            for key in ('products','references'):
                diff='\n'.join(unified_diff(old[key].splitlines(),state[key].splitlines(),fromfile='historical',tofile='current',lineterm=''))
                body+=f'<h4>{_e(key)}</h4><pre>{_e(old[key])}</pre><pre>{_e(diff or "No difference")}</pre>'
            body+='<h4>Historical administrative associations (not current)</h4>'
            for name,link in sorted(old['links'].items()):
                body+=f'<p>{_e(name)} — {_e(" / ".join(link["key"]))} · catalog revision {link["catalog_revision"]}</p>'
            if view<current and any(old[k]!=state[k] for k in ('products','references')):
                body+=_form(csrf,expected=current,origin=view)+'<button name="action" value="catalog_restore">Restore historical references as new revision (not associations)</button></form>'
        return send(body+'</div>')
    except PermissionError:
        return send('<p>Administrator required.</p>',403)
    except ValueError:
        return send('<p class="err">Lifecycle input, revision or retained history invalid. No automatic repair. Reopen and review.</p>'+open_button(handler._csrf_field()),400)
    except (*DB_ERRORS, RuntimeError):
        return send('<p class="err">Local lifecycle storage unavailable. Verified recovery required.</p>',409)
