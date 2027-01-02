"""Bounded graphical global schedule/catalog editor; no separate routing authority."""
import html
import json
import re
from datetime import date
from . import mailer, notification_policy as policy


def _allowed(manager):
    return sorted(set(mailer._recipients(mailer.smtp_config(manager.settings))))


def _label(value):
    return html.escape(str(value), quote=True)


def editor(manager, raw, revision, csrf):
    data = json.loads(raw)
    catalog = data.get('roster_catalog', {})
    labels = {addr: name for name, addr in catalog.items()}
    def choices(selected=(), multiple=True):
        return '<select name="recipients"'+(' multiple size="4"' if multiple else ' required')+'>'+''.join(
            f'<option value="{_label(a)}"'+(' selected' if a in selected else '')+f'>{_label(labels.get(a,a))} ({_label(a)})</option>' for a in _allowed(manager))+'</select>'
    def form(op, extra):
        return '<form method="post" action="/notification-policy">'+csrf+f'<input type="hidden" name="base" value="{_label(revision)}"><input type="hidden" name="operation" value="{op}">'+extra+'<button name="action" value="schedule_review">Review change</button></form>'
    def week(i, shift):
        weekdays=''.join(f'<label><input type="checkbox" name="days" value="{d}"'+(' checked' if d in shift.get('days',[]) else '')+f'>{n}</label>' for d,n in enumerate(('Mon','Tue','Wed','Thu','Fri','Sat','Sun'),1))
        return form('weekly',f'<input type="hidden" name="index" value="{i}">'+weekdays+f'<label>Start (HH:MM)</label><input name="start" value="{_label(shift.get("start","09:00"))}" required maxlength="5"><label>End (24:00 allowed)</label><input name="end" value="{_label(shift.get("end","18:00"))}" required maxlength="5"><label>Approved recipients</label>'+choices(shift.get('recipients',[])))
    body='<div class="panel"><h2>Named roster catalog</h2><p>Labels identify existing approved addresses; no new recipient authority.</p>'
    for name,addr in sorted(catalog.items()):
        body+=f'<p>{_label(name)} — {_label(addr)}</p>'+form('catalog_delete',f'<input type="hidden" name="name" value="{_label(name)}">')
    body+=form('catalog_set','<label>Roster name (existing name replaces address)</label><input name="name" required maxlength="64">'+choices(multiple=False))+'</div><div class="panel"><h2>Weekly schedule</h2><p>Rotation takes precedence after its anchor date. Split overnight shifts at midnight.</p>'
    for i,shift in enumerate(data['shifts']):
        body+=week(i,shift)+form('weekly_delete',f'<input type="hidden" name="index" value="{i}">')
    body+=week('new',{})+'</div><div class="panel"><h2>Holiday schedule and date swaps</h2><p>Empty recipients means hold. Existing date is replaced; remove to resume normal routing.</p>'
    for day,recipients in sorted(data.get('holidays',{}).items()):
        body+=form('holiday',f'<label>Holiday</label><input type="date" name="date" value="{_label(day)}" required>'+choices(recipients))+form('holiday_delete',f'<input type="hidden" name="date" value="{_label(day)}">')
    body+=form('holiday','<label>Holiday</label><input type="date" name="date" required>'+choices())
    body+=form('swap','<p>Swap two global rotation dates with different members and no existing holiday override. Saves two explicit date overrides; no recurring roster change.</p><label>First date</label><input type="date" name="first" required><label>Second date</label><input type="date" name="second" required>')
    return body+'</div>'


def proposal(manager, form):
    def one(k):
        values=form.get(k,[])
        if len(values)!=1:
            raise ValueError('Invalid schedule field.')
        return values[0]
    if not policy.web_enabled():
        raise ValueError('Web policy management disabled.')
    raw,revision=policy._authority(manager.settings,manager.db.conn)
    if one('base')!=revision:
        raise ValueError('Schedule editor is stale.')
    op=one('operation')
    fields={'catalog_set':{'name','recipients'},'catalog_delete':{'name'},'weekly':{'index','days','start','end','recipients'},'weekly_delete':{'index'},'holiday':{'date','recipients'},'holiday_delete':{'date'},'swap':{'first','second'}}
    if op not in fields or set(form)-({'csrf','action','base','operation'}|fields[op]):
        raise ValueError('Invalid schedule operation.')
    data=json.loads(raw)
    recipients=form.get('recipients',[])
    policy._recipients(recipients,set(_allowed(manager)))
    if op.startswith('catalog'):
        catalog=data.setdefault('roster_catalog',{})
        name=one('name')
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9 ._-]{0,63}',name):
            raise ValueError('Invalid roster name.')
        if op=='catalog_set':
            if len(recipients)!=1:
                raise ValueError('Select one approved address.')
            catalog[name]=recipients[0]
        else:
            if name not in catalog:
                raise ValueError('Unknown roster name.')
            del catalog[name]
    elif op.startswith('weekly'):
        index=one('index'); shifts=data['shifts']
        if index=='new' and op=='weekly':
            i=len(shifts)
        elif index.isascii() and index.isdigit() and len(index)<=2 and int(index)<len(shifts):
            i=int(index)
        else:
            raise ValueError('Invalid shift identity.')
        if op=='weekly_delete':
            del shifts[i]
        else:
            days=form.get('days',[])
            if any(d not in '1234567' or len(d)!=1 for d in days):
                raise ValueError('Invalid weekdays.')
            shifts[i:i+1]=[{'days':[int(d) for d in days],'start':one('start'),'end':one('end'),'recipients':recipients}]
    elif op in {'holiday','holiday_delete'}:
        day=one('date'); holidays=data.setdefault('holidays',{})
        if op=='holiday_delete':
            if day not in holidays:
                raise ValueError('Unknown holiday.')
            del holidays[day]
        else:
            holidays[day]=recipients
    else:
        first,second=one('first'),one('second'); holidays=data.setdefault('holidays',{})
        rotation=data.get('rotation')
        if not rotation or first==second or first in holidays or second in holidays:
            raise ValueError('Swap requires two unoverridden rotation dates.')
        def member(day):
            if not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}',day):
                raise ValueError('Invalid date.')
            elapsed=(date.fromisoformat(day)-date.fromisoformat(rotation['anchor'])).days
            if elapsed<0:
                raise ValueError('Date precedes rotation.')
            return rotation['roster'][(elapsed//rotation['days'])%len(rotation['roster'])]
        a,b=member(first),member(second)
        if a==b:
            raise ValueError('Swap requires different roster members.')
        holidays[first]=[b]; holidays[second]=[a]
    result=policy.canonical(data)
    policy.parse(manager.settings,result)
    return result,revision
