"""Read existing administrative Site checkpoints and target update audit.

No reconstruction from today's inventory, no historic contract edits or new
authority. Legacy unbound audit rows remain unbound.
"""
import json
import re
import time
from . import site_roster
from .topology_snapshot import snapshot
from .history_rollup import summary_since
from .availability_reports import _number
from .stop_checks import local
from .site_snmp_controller import table_present

MAX_ROSTER=4096
MAX_TARGETS=4096


def target_context(manager,item,effective_at):
    if not local(manager):
        return None
    conn=manager.db.conn
    owner=site_roster.owner(conn,item['device'])
    if not owner:
        return None
    # Use the existing committed roster rather than creating a new checkpoint.
    roster=site_roster.as_of(conn,owner,effective_at)
    member=next((m for m in roster['members'] if m['name']==item['device']),None)
    if not member or roster['state']!='administrative_checkpoint':
        return None
    return {'site':owner,'revision':roster['revision'],'generation':roster['generation'],
            'managed_id':member['managed_id'],'device':item['device'],
            'sensor_type':item['sensor_type'],'resource':item['resource']}


def _checkpoint(row):
    body=json.loads(row['body'])
    return {'revision':row['revision'],'recorded_at':row['recorded_at'],'reason':row['reason'],
            'generation':body['generation'],'enabled':body['enabled'],
            'members':[{k:m[k] for k in ('name','managed_id','enabled','member_since')} for m in body['members']]}


def report(manager,site,start,end,*,now=None):
    from .optional_features import enabled
    from .availability_daily import target_result
    now=time.time() if now is None else now
    if not local(manager) or not enabled(manager,'site_collectors') or not enabled(manager,'availability_reports'):
        raise ValueError('Local Site availability history is unavailable.')
    if not isinstance(site,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,64}',site) or not all(_number(t) for t in (start,end,now)) or not summary_since(now)<=start<end<=now:
        raise ValueError('Choose a Site history period within thirty UTC+8 calendar days.')
    conn=manager.db.conn
    with snapshot(conn):
        if not table_present(conn,'site_roster_checkpoints'):
            raise ValueError('Site roster history unavailable.')
        anchor=conn.execute('SELECT * FROM site_roster_checkpoints WHERE site=? AND recorded_at<=? ORDER BY revision DESC LIMIT 1',(site,start)).fetchone()
        rows=conn.execute('SELECT * FROM site_roster_checkpoints WHERE site=? AND recorded_at>? AND recorded_at<=? ORDER BY revision LIMIT ?',
                          (site,start,end,MAX_ROSTER+1)).fetchall()
        if not anchor and not rows and not conn.execute('SELECT 1 FROM site_collectors WHERE site=?',(site,)).fetchone():
            raise ValueError('Choose an existing or historically recorded Site.')
        if len(rows)>MAX_ROSTER:
            raise ValueError('Site roster history budget exceeded.')
        checkpoints=[_checkpoint(row) for row in rows]
        if anchor:
            checkpoints.insert(0,_checkpoint(anchor))
        missing=[]
        if not anchor:
            missing.append({'start':start,'end':checkpoints[0]['recorded_at'] if checkpoints else end})
        for a,b in zip(checkpoints,checkpoints[1:], strict=False):
            if b['revision']!=a['revision']+1 or b['recorded_at']<=a['recorded_at']:
                raise ValueError('Site roster history contains a missing or invalid revision.')
        # Audit ts is recorded immediately after the target write. Use ts for
        # indexed receipt selection and expose exact effective_at separately.
        audits=conn.execute("SELECT id,ts,actor,target,detail FROM audit WHERE action='availability_target_update' "
                            'AND ts>=? AND ts<=? ORDER BY ts,id LIMIT ?',(start,end,MAX_TARGETS+1)).fetchall()
        if len(audits)>MAX_TARGETS:
            raise ValueError('Target update history budget exceeded.')
        targets=[];unbound=0
        for row in audits:
            data=json.loads(row['detail'])
            context=data.get('site_context')
            if context is None:
                unbound+=1
                continue
            if not isinstance(context,dict) or context.get('site')!=site:
                continue
            effective=data.get('effective_at')
            if not _number(effective) or effective>row['ts']:
                raise ValueError('Invalid recorded Site target effective time.')
            if not start<=effective<=end:
                continue
            goal=data['target'];coverage=data['minimum_coverage']
            if (goal is not None or coverage is not None) and target_result(None,None,goal,coverage) is None:
                raise ValueError('Invalid recorded Site target.')
            targets.append({'id':row['id'],'effective_at':effective,'recorded_at':row['ts'],'actor':row['actor'],
                            'sensor_id':row['target'],'context':context,'target':goal,'minimum_coverage':coverage})
        return {'start':start,'end':end,'roster':checkpoints,'roster_missing':missing,
                'targets':targets,'unbound_target_updates':unbound}
