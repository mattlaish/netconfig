"""Read-only review of existing inheritance authority and retained policy audit.

No historical state reconstruction, no target/credential output, no runtime changes.
"""
from __future__ import annotations

import json
import math
import re
from . import monitor_inheritance as policy
from .optional_features import require
from .topology_snapshot import snapshot

HISTORY_LIMIT = 50


def _identity(value):
    if not isinstance(value, str) or not value or len(value) > 256 or any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise ValueError('Invalid policy review identity.')
    return value


def _entry(row):
    """Parse only the existing producer's non-secret prior-policy contract."""
    try:
        if type(row['id']) is not int or row['id'] <= 0 or type(row['ts']) not in (int, float) or not math.isfinite(row['ts']) or not 0 < row['ts'] < 253402300799:
            raise ValueError()
        _identity(row['actor']); _identity(row['target'])
        detail = row['detail']
        if not isinstance(detail, str) or len(detail) > 4096:
            raise ValueError()
        data = json.loads(detail)
        if not isinstance(data, dict) or set(data) != {'kind','name','before','after_revision'} or data['kind'] not in ('group','device') or data['name'] != row['target']:
            raise ValueError()
        prior = data['before']
        if not isinstance(prior,list) or len(prior) != 3 or not isinstance(prior[0],str):
            raise ValueError()
        if prior[0]:
            _identity(prior[0])
        policy._interval(prior[1]); policy._delay(prior[2])
        if not isinstance(data['after_revision'],str) or not re.fullmatch('[0-9a-f]{64}', data['after_revision']):
            raise ValueError()
        # Producer emits canonical sorted JSON. Reject duplicate keys and extra data.
        if json.dumps(data,sort_keys=True) != detail:
            raise ValueError()
        return {'id':row['id'],'ts':row['ts'],'actor':row['actor'],**data}
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError) as exc:
        raise ValueError('Retained hierarchy audit cannot be verified; preserve it for review.') from exc


def review(manager, actor, kind, name):
    """Current configured chain and historical prior values, not job execution proof."""
    require(manager,'policy_inheritance')
    if kind not in ('group','device'):
        raise ValueError('Select group or device.')
    _identity(name)
    conn = manager.db.conn
    with snapshot(conn):
        user = conn.execute('SELECT role,disabled FROM users WHERE username=?',(actor,)).fetchone()
        if not user or user['role'] != 'admin' or user['disabled'] != 0:
            raise PermissionError('Administrator required.')
        state = policy._snapshot(manager)
        policy._validate(state)
        if name not in state['groups' if kind=='group' else 'devices']:
            raise ValueError('Selected policy target no longer exists.')
        # Reuse the exact current snapshot resolver for device values. For a group,
        # report the configured fallback chain, not an invented runnable device.
        key = 'gp' if kind=='group' else 'dp'
        current = state[key].get(name,['',None,None])
        chain = [{'kind':kind,'name':name,'configured':list(current)}]
        parent = current[0]
        while parent:
            values = state['gp'].get(parent,['',None,None])
            chain.append({'kind':'group','name':parent,'configured':list(values)})
            parent = values[0]
        chain.append({'kind':'global','name':'global','configured':['',state['default'],state['link_default']]})
        def configured(field):
            for layer in chain:
                value=layer['configured'][field]
                if value is not None:
                    return {'seconds':value,'source':layer['kind']+':'+layer['name'] if layer['kind']!='global' else 'global'}
        if kind=='device':
            interval=policy._resolve(state,name)
            delay=policy._resolve_delay(state,name)
            authority='site-managed' if name in state['remote'] else 'central-configured'
            device_enabled=state['device_identity'][name]['enabled']
        else:
            interval=configured(1); delay=configured(2)
            authority='group-fallback-only'; device_enabled=None
        latest = policy.latest_revision(manager)
        rows = conn.execute("SELECT id,ts,actor,target,detail FROM audit WHERE action='monitor_inheritance_revision' AND target=? ORDER BY id DESC LIMIT ?",(name,HISTORY_LIMIT+1)).fetchall()
        digest=policy._digest(state)
        records=[]
        for row in rows[:HISTORY_LIMIT]:
            entry=_entry(row)
            if entry['kind']!=kind:
                continue
            # Even a matching whole-state digest is not proof of uninterrupted identity.
            exact=bool(latest and latest['id']==entry['id'] and digest==entry['after_revision'])
            records.append({'id':entry['id'],'ts':entry['ts'],'actor':entry['actor'],'prior':entry['before'],
                            'latest_exact_current':exact,'after_values':'Unavailable (digest only)'})
        return {'kind':kind,'name':name,'chain':chain,'current':list(current),'interval':interval,'link_delay':delay,
                'configured_interval':configured(1),'configured_link_delay':configured(2),'authority':authority,
                'device_enabled':device_enabled,'background_off':state['default']<=0,
                'history':records,'more_history':len(rows)>HISTORY_LIMIT}
