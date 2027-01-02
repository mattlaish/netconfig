"""Structured global and existing-scoped rotation editor; existing reviewed policy is sole write path."""
import html
import json
from . import notification_policy as policy, mailer


def editor(manager,raw,revision,csrf,index=None):
    data=json.loads(raw)
    labels={addr:name for name,addr in data.get("roster_catalog",{}).items()}
    scoped=index is not None
    if scoped:
        entries=data.get('scope_overrides',[])
        if type(index) is not int or not 0<=index<len(entries):
            raise ValueError('Invalid rotation scope')
        data=entries[index]
    rotation=data.get('rotation') or {}
    title='Global on-call rotation and roster' if not scoped else 'Scoped rotation: '+data['scope']+' / '+data['target']
    mode='inherit' if scoped and 'rotation' not in data else '1' if rotation else '0'
    scope_fields=(f'<input type="hidden" name="scope_index" value="{index}">' if scoped else '')
    modes=('<option value="inherit"'+(' selected' if mode=='inherit' else '')+'>Inherit</option>' if scoped else '')
    modes+='<option value="0"'+(' selected' if mode=='0' else '')+'>Off</option><option value="1"'+(' selected' if mode=='1' else '')+'>On</option>'
    roster=rotation.get('roster',[])
    allowed=sorted(set(mailer._recipients(mailer.smtp_config(manager.settings))))
    fields=[]
    prefix=f"rotation-{index if scoped else 'global'}"
    for i in range(8):
        selected=roster[i] if i<len(roster) else ''
        options='<option value="">Unused</option>'+''.join(
            '<option value="'+html.escape(addr,quote=True)+'"'+
            (' selected' if addr==selected else '')+'>'+html.escape(labels[addr]+' ('+addr+')' if addr in labels else addr)+'</option>'
            for addr in allowed)
        fields.append(f'<label for="{prefix}-{i}">Roster position {i+1}</label><select id="{prefix}-{i}" name="member{i}">{options}</select>')
    return ('<div class="panel"><h2>'+html.escape(title)+'</h2>'
            '<p>Holiday routes take precedence. From the anchor date, rotation overrides weekly shifts; before it, weekly shifts and fallback remain active. Scoped overrides may replace the global rotation. Calendar days use the effective policy timezone.</p>'
            '<form method="post" action="/notification-policy">'+csrf+
            '<input type="hidden" name="base" value="'+html.escape(revision,quote=True)+'">'+
            scope_fields+'<label>Rotation mode</label><select name="enabled">'+modes+'</select>'
            '<label>First roster member starts on</label><input type="date" name="anchor" value="'+html.escape(rotation.get('anchor',''),quote=True)+'">'
            '<label>Calendar days per member (1–28)</label><input type="number" name="days" min="1" max="28" value="'+str(rotation.get('days',7))+'">'+''.join(fields)+
            '<button name="action" value="rotation_review">Review rotation change</button></form></div>')


def proposal(manager,form):
    keys={'csrf','action','base','enabled','anchor','days'}|{f'member{i}' for i in range(8)}
    if set(form) not in (keys,keys|{'scope_index'}) or any(len(v)!=1 for v in form.values()):
        raise ValueError('Invalid rotation form.')
    if not policy.web_enabled():
        raise ValueError('OS administrator has not enabled Web policy management.')
    raw,revision=policy._authority(manager.settings,manager.db.conn)
    if form['base'][0]!=revision:
        raise ValueError('Rotation editor is stale; reopen policy.')
    data=json.loads(raw)
    target=data
    scoped='scope_index' in form
    if scoped:
        raw_index=form['scope_index'][0]
        if not raw_index.isascii() or not raw_index.isdigit() or len(raw_index)>2:
            raise ValueError('Invalid rotation scope')
        index=int(raw_index);entries=data.get('scope_overrides',[])
        if not 0<=index<len(entries):
            raise ValueError('Invalid rotation scope')
        target=entries[index]
    mode=form['enabled'][0]
    if mode=='inherit' and scoped:
        target.pop('rotation',None)
        if set(target)=={'scope','target','binding'}:
            del entries[index]
    elif mode=='0':
        if scoped:
            target['rotation']=None
        else:
            target.pop('rotation',None)
    elif mode=='1':
        days=form['days'][0]
        if not days.isascii() or not days.isdigit() or len(days)>2:
            raise ValueError('Invalid rotation cadence.')
        target['rotation']={'anchor':form['anchor'][0],'days':int(days),
                          'roster':[form[f'member{i}'][0] for i in range(8) if form[f'member{i}'][0]]}
    else:
        raise ValueError('Invalid rotation mode.')
    result=policy.canonical(data)
    policy.parse(manager.settings,result)
    return result,revision
