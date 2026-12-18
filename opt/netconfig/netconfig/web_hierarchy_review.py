"""Existing Groups admin read-only hierarchy review, no POST or mutation."""
import html
import datetime
from . import hierarchy_review
from .optional_features import enabled


def e(value):
    return html.escape(str(value),quote=True)


def _value(value):
    return 'Inherit' if value is None else e(value)


def _table_values(values):
    return ''.join('<td>'+_value(v)+'</td>' for v in values)


def panel(data):
    body='<div class=panel><h2>Hierarchy source and retained revision review</h2>'
    body+='<p>'+e(data['kind'])+' · '+e(data['name'])+'</p><p>Saved configuration only; no proof of polling, live identity or actual runtime cadence. Site and Sensor-specific policy authorities remain separate.</p>'
    body+='<p>Authority: '+e(data['authority'])+'; global background '+('off' if data['background_off'] else 'configured on')+'; device enabled: '+e(data['device_enabled'] if data['device_enabled'] is not None else 'Not applicable')+'.</p>'
    body+='<p>Central policy resolver / group fallback: '+e(data['interval']['seconds'])+' seconds · '+e(data['interval']['source'])+'; Link quiet period '+e(data['link_delay']['seconds'])+' seconds · '+e(data['link_delay']['source'])+'.</p>'
    body+='<p>Configured chain fallback (may be dormant or outside central authority): '+e(data['configured_interval']['seconds'])+' seconds · '+e(data['configured_interval']['source'])+'</p>'
    body+='<table><tr><th>Layer</th><th>Name</th><th>Parent</th><th>Interval seconds</th><th>Link quiet seconds</th></tr>'
    for row in data['chain']:
        body+='<tr><td>'+e(row['kind'])+'</td><td>'+e(row['name'])+'</td>'+_table_values(row['configured'])+'</tr>'
    body+='</table><h3>Retained prior policy records</h3><p>Historical after-values were not stored. Compare recorded prior values with the current configured row only; this is not a historical replay or proof of identity continuity. Latest exact match compares the existing whole-state digest.</p>'
    body+='<table><tr><th>Audit / actor / UTC</th><th>Prior parent</th><th>Prior interval</th><th>Prior quiet period</th><th>Latest exact current digest</th></tr>'
    for row in data['history']:
        stamp=datetime.datetime.fromtimestamp(row['ts'],datetime.timezone.utc).isoformat()
        body+='<tr><td>'+e(row['id'])+' · '+e(row['actor'])+' · '+e(stamp)+'</td>'+_table_values(row['prior'])+'<td>'+('Yes' if row['latest_exact_current'] else 'Not established')+'</td></tr>'
    if not data['history']:
        body+='<tr><td colspan=5>No matching retained revision evidence.</td></tr>'
    body+='</table><p>Current configured row: '+e(data['current'])+'</p>'
    if data['more_history']:
        body+='<p>Only the latest 50 audit records for this exact name were inspected; older records are not included.</p>'
    return body+'</div>'


def page(handler, query, sess):
    if sess['role']!='admin' or not enabled(handler.manager,'policy_inheritance'):
        return handler._send('Not permitted',403,'text/plain')
    try:
        if any(len(query.get(k,[]))!=1 for k in ('policy_review','policy_target')):
            raise ValueError('Select one policy scope and target.')
        result=hierarchy_review.review(handler.manager,sess['username'],query['policy_review'][0],query['policy_target'][0])
        body=panel(result)
    except PermissionError:
        return handler._send('Not permitted',403,'text/plain')
    except (ValueError, RuntimeError, OverflowError):
        return handler._send(handler._page('Groups','<p>Hierarchy review unavailable; return to Groups and review current saved records.</p><a href="/groups">Back to Groups</a>',sess),409)
    return handler._send(handler._page('Groups','<p><a href="/groups">Back to Groups</a></p>'+body,sess))
