"""Approved R6 fixed NX-API diagnostic acquisition (reference target only).

TLS and exact reported identity authenticate an enrolled endpoint to the
collector, not an ASIC. Until a physical FX3 fixture qualifies report semantics
we archive only command completion, bounded envelope digests and scope. Raw
output is not persisted, and no forwarding/import/removal authority is granted.
"""
import base64
import ipaddress
import math
import os
import re
import secrets
import time
from .icmp import target_host
from .trusted_https import post

ENV='NETCONFIG_SITE04_NXAPI'
CATEGORY='nxapi_report'
MODEL='N9K-C93180YC-FX3'
RELEASE='10.4(8)M'
MAX_SCOPES=4
DEADLINE=30
HEX=re.compile('[a-f0-9]{64}')
ID=re.compile('[a-f0-9]{32}')
NAME=re.compile('[A-Za-z0-9_.:-]{1,64}')
SERIAL=re.compile('[A-Za-z0-9_-]{1,64}')
# Exact fixed commands, never a caller-provided command or CLI fragment.
OPERATIONS=('version_before','inventory','module','forwarding','bgp','version_after')


def scope(vrf,prefix):
    if (not isinstance(vrf,str) or not NAME.fullmatch(vrf) or vrf.startswith('-') or vrf.lower()=='all'
            or not isinstance(prefix,str) or len(prefix)>32
            or str(ipaddress.IPv4Network(prefix,strict=True))!=prefix):
        raise ValueError('Invalid NX-API VRF or exact IPv4 prefix')
    return {'vrf':vrf,'prefix':prefix}


def enrollment(*,site,managed_id,host,serial,pin,username,password,scopes):
    if (not isinstance(site,str) or not re.fullmatch('[A-Za-z0-9_-]{1,64}',site)
            or not isinstance(managed_id,str) or not ID.fullmatch(managed_id)
            or not isinstance(host,str) or target_host(host)!=host or '%' in host
            or not isinstance(serial,str) or not SERIAL.fullmatch(serial)
            or not isinstance(pin,str) or not HEX.fullmatch(pin)
            or not isinstance(username,str) or not re.fullmatch('[A-Za-z0-9_.@-]{1,64}',username)
            or username.lower() in {'admin','root'}
            or not isinstance(password,str) or not 1<=len(password.encode('utf-8'))<=512
            or any(ord(c)<32 or ord(c)==127 for c in password)
            or not isinstance(scopes,list) or not 1<=len(scopes)<=MAX_SCOPES):
        raise ValueError('Invalid dedicated NX-API enrollment')
    normalized=[scope(**item) for item in scopes]
    if len({(x['vrf'],x['prefix']) for x in normalized})!=len(normalized):
        raise ValueError('Duplicate NX-API scope')
    return dict(site=site,managed_id=managed_id,host=host,serial=serial,pin=pin,
                username=username,password=password,scopes=normalized,model=MODEL,release=RELEASE)


def reference(managed_id):
    if not isinstance(managed_id,str) or not ID.fullmatch(managed_id):
        raise ValueError('Invalid managed identity')
    return 'site-nxapi-'+managed_id


def enroll(manager, site, device, *, serial,pin,username,password,scopes):
    """Operator-only local Vault setup. No connection or equipment changes."""
    from . import site_snmp_controller as controller,site_roster
    with controller.credential_transaction(manager) as conn:
        state=conn.execute('SELECT * FROM site_collectors WHERE site=?',(site,)).fetchone()
        dev=manager.inv.get(device)
        if (not state or not state['enabled'] or not dev or not dev.get('enabled')
                or not controller.is_authority(manager) or not controller.vault_ready(manager)
                or site_roster.owner(conn,device)!=site):
            raise ValueError('Current site authority and enabled enrollment required')
        member=site_roster.job_membership(conn,site,state['generation'],device)
        if not member or member['host']!=dev['host']:
            raise ValueError('Current roster required')
        cfg=enrollment(site=site,managed_id=member['managed_id'],host=target_host(dev['host']),serial=serial,
                       pin=pin,username=username,password=password,scopes=scopes)
        ref=reference(member['managed_id'])
        # Dedicated fields only, never an SSH or SNMP credential. Reject
        # reuse of another enrolled NX-API device password under this Vault.
        for other,fields in manager.vault.list_secrets().items():
            if other!=ref and 'nxapi_enrollment' in fields:
                existing=manager.vault.get_secret(other).get('nxapi_enrollment')
                if not isinstance(existing,dict) or existing.get('password')==password:
                    raise ValueError('Dedicated per-device NX-API credentials required')
        manager.vault.set_secret(ref,nxapi_enrollment=cfg)
        return ref


def validate_job(job):
    fields={'kind','target','key','device','site','generation','instance','managed_id','member_since',
            'host','serial','pin','username','password','model','release','scope','interval_seconds'}
    if (not isinstance(job,dict) or set(job)!=fields or job['kind']!='nxapi' or job['target']!=CATEGORY
            or not isinstance(job['key'],str) or not HEX.fullmatch(job['key'])
            or not isinstance(job['device'],str) or not 1<=len(job['device'])<=128
            or not all(isinstance(job[k],str) and ID.fullmatch(job[k]) for k in ('generation','instance'))
            or type(job['member_since']) not in (int,float) or not math.isfinite(job['member_since']) or job['member_since']<=0
            or job['interval_seconds']!=300 or job['model']!=MODEL or job['release']!=RELEASE):
        raise ValueError('Invalid NX-API assignment')
    enrollment(**{k:job[k] for k in ('site','managed_id','host','serial','pin','username','password')},scopes=[job['scope']])
    return job


def jobs(manager,dev,state):
    """Same authority, membership and encrypted credential epoch as Site SNMP."""
    from . import site_snmp_controller as controller,site_roster
    from .manager import _dtypes_m
    if (os.environ.get(ENV)!='1' or not dev.get('enabled') or not dev.get('snmp_ref')
            or dev.get('snmp_version') not in {'v2c','v3'} or 'network' not in _dtypes_m(dev)
            or not controller.feature_enabled(manager,'site_snmp')
            or not controller.feature_enabled(manager,'site_collectors')
            or not controller.is_authority(manager) or not controller.vault_ready(manager)):
        return []
    try:
        with manager.db.conn.lock,manager.vault.guard():
            member=site_roster.job_membership(manager.db.conn,state['site'],state['generation'],dev['name'])
            if not member or member['host']!=dev['host'] or site_roster.owner(manager.db.conn,dev['name'])!=state['site']:
                return []
            ref=reference(member['managed_id'])
            secret=manager.vault.get_secret(ref)
            if set(secret)!={'nxapi_enrollment'}:
                return []
            stored=secret['nxapi_enrollment']
            cfg=enrollment(**{k:stored[k] for k in ('site','managed_id','host','serial','pin','username','password','scopes')})
            if stored!=cfg or (cfg['site'],cfg['managed_id'],cfg['host'])!=(state['site'],member['managed_id'],target_host(dev['host'])):
                return []
            result=[]
            for selected in cfg['scopes']:
                job=dict(kind='nxapi',target=CATEGORY,device=dev['name'],generation=state['generation'],instance=state['instance'],
                         member_since=member['member_since'],interval_seconds=300,scope=selected,**{k:v for k,v in cfg.items() if k!='scopes'})
                job['key']=manager.vault.site_snmp_assignment_digest(controller.encode(['nxapi-v1',ref,job]),reference=ref)
                result.append(validate_job(job))
            return result
    except (ValueError,TypeError,KeyError,RuntimeError,OSError,AttributeError):
        return []


def command(operation,selected):
    vrf,prefix=scope(**selected).values()
    commands={'version_before':'show version','version_after':'show version','inventory':'show inventory','module':'show module',
              'forwarding':f'show forwarding vrf {vrf} ipv4 route {prefix} platform',
              'bgp':f'show bgp vrf {vrf} ipv4 unicast {prefix}'}
    return commands[operation]


def request(job,operation):
    cmd=command(operation,job['scope'])
    typ='cli_show' if operation.startswith('version') or operation=='module' else 'cli_show_ascii'
    body={'ins_api':{'version':'1.0','type':typ,'chunk':'0','sid':'1','input':cmd,'output_format':'json'}}
    auth=base64.b64encode((job['username']+':'+job['password']).encode()).decode('ascii')
    envelope,digest=post(job['host'],443,'/ins',body,pin=job['pin'],headers={'Authorization':'Basic '+auth})
    api=envelope['ins_api']; output=api['outputs']['output']
    if (api.get('version')!='1.0' or api.get('type')!=typ or str(api.get('sid'))!='eoc'
            or not isinstance(output,dict) or output.get('input')!=cmd or str(output.get('code'))!='200'):
        raise ValueError('NX-API command not completed')
    result=output['body']
    if operation.startswith('version'):
        # Documented NX-API show version fields; other layouts remain Unknown.
        if (not isinstance(result,dict) or result.get('chassis_id') not in {'Nexus9000 C93180YC-FX3 Chassis','Nexus9000 C93180YC-FX3 chassis',MODEL}
                or result.get('nxos_ver_str')!=RELEASE or result.get('proc_board_id')!=job['serial']):
            raise ValueError('Reference platform identity not established')
        fields=('kern_uptm_days','kern_uptm_hrs','kern_uptm_mins','kern_uptm_secs')
        numbers=[decimal(result[k],maximum=m) for k,m in zip(fields,(36500,23,59,59), strict=False)]
        return digest, ((numbers[0]*24+numbers[1])*60+numbers[2])*60+numbers[3]
    elif operation=='module':
        # Documented NX-API structured show module layout. Slots are reported,
        # not expected ASIC coverage. No other raw fields are retained.
        slots=result['TABLE_modinfo']['ROW_modinfo']
        if isinstance(slots,dict):
            slots=[slots]
        if not isinstance(slots,list) or not 1<=len(slots)<=32:
            raise ValueError('Invalid module report')
        ids=[decimal(row['modinf'],minimum=1,maximum=4096) for row in slots]
        if len(set(ids))!=len(ids) or not any(row.get('model')==MODEL for row in slots):
            raise ValueError('Unrecognized module inventory')
        return digest, sorted(ids)
    elif not isinstance(result,str) or not result.strip():
        raise ValueError('Unrecognized report body')
    return digest,None


def decimal(value,*,minimum=0,maximum=2**63-1):
    if type(value) is int:
        n=value
    elif isinstance(value,str) and re.fullmatch(r'0|[1-9][0-9]{0,19}',value):
        n=int(value)
    else:
        raise ValueError('Invalid reported integer')
    if not minimum<=n<=maximum:
        raise ValueError('Reported integer outside bounds')
    return n


def unknown(job):
    return [dict(kind='nxapi',target=CATEGORY,status='unknown',detail='NX-API observation unavailable',value=None)]


def collect(job):
    try:
        validate_job(job)
        nonce=secrets.token_hex(16)
        start=time.monotonic()
        reports={op:request(job,op) for op in OPERATIONS}
        elapsed=time.monotonic()-start
        first,last=reports['version_before'][1],reports['version_after'][1]
        if elapsed>DEADLINE or not first<=last<=first+math.ceil(elapsed)+2:
            raise ValueError('Reported uptime discontinuity')
        digests={op:report[0] for op,report in reports.items()}
        result=[dict(kind='nxapi',target=CATEGORY,status='observed',value=None,detail='Collector-reported NX-API command completion; hardware and import semantics unverified',
                     evidence=dict(adapter='nxapi_https_v1',scope=job['scope'],managed_id=job['managed_id'],serial=job['serial'],model=MODEL,release=RELEASE,
                                   certificate_sha256=job['pin'],nonce=nonce,digests=digests,reported_slots=reports['module'][1],uptime_seconds=[first,last],
                                   source_authentication='collector_reported_verified_https',hardware_fib='unverified',import_origin='unverified',packet_forwarding='unverified'))]
        return validate_result(job,result)
    except Exception:
        # No command output, exception details, endpoint passwords or headers in spool/logs.
        return unknown(job)


def validate_result(job,rows):
    if not isinstance(rows,list) or len(rows)!=1 or not isinstance(rows[0],dict):
        raise ValueError('Invalid NX-API result')
    r=rows[0]
    if r==unknown(job)[0]:
        return rows
    expected={'kind':'nxapi','target':CATEGORY,'status':'observed','value':None,'detail':'Collector-reported NX-API command completion; hardware and import semantics unverified'}
    if set(r)!=set(expected)|{'evidence'} or any(r[k]!=v for k,v in expected.items()):
        raise ValueError('Invalid NX-API evidence envelope')
    e=r['evidence']; identity=dict(adapter='nxapi_https_v1',scope=job['scope'],managed_id=job['managed_id'],serial=job['serial'],model=MODEL,release=RELEASE,
                                    certificate_sha256=job['pin'],source_authentication='collector_reported_verified_https',hardware_fib='unverified',import_origin='unverified',packet_forwarding='unverified')
    if (not isinstance(e,dict) or set(e)!=set(identity)|{'nonce','digests','reported_slots','uptime_seconds'} or any(e[k]!=v for k,v in identity.items())
            or not isinstance(e['nonce'],str) or not ID.fullmatch(e['nonce']) or not isinstance(e['digests'],dict)
            or set(e['digests'])!=set(OPERATIONS) or not all(isinstance(v,str) and HEX.fullmatch(v) for v in e['digests'].values())):
        raise ValueError('Invalid NX-API evidence binding')
    slots=e['reported_slots']; uptime=e['uptime_seconds']
    if (not isinstance(slots,list) or not 1<=len(slots)<=32 or any(type(v) is not int or not 1<=v<=4096 for v in slots)
            or slots!=sorted(set(slots)) or not isinstance(uptime,list) or len(uptime)!=2
            or any(type(v) is not int or not 0<=v<=36501*86400 for v in uptime)
            or not uptime[0]<=uptime[1]<=uptime[0]+DEADLINE+2):
        raise ValueError('Invalid reported slots or uptime bracket')
    return rows


def archive(conn,site,state,job,seq,ts,rows):
    from .site_snmp_controller import _archive,encode
    validate_result(job,rows)
    if ts<job['member_since']:
        return
    if rows[0]['status']=='observed':
        nonce=rows[0]['evidence']['nonce']
        # Existing history index bounds the per-job replay lookup. Transport
        # retry of the original seq is already idempotent at ordered ingest.
        if conn.execute("SELECT 1 FROM site_snmp_history WHERE site=? AND generation=? AND instance=? AND category=? AND job_key=? AND body LIKE ? LIMIT 1",
                        (site,state['generation'],state['instance'],CATEGORY,job['key'],'%"nonce":"'+nonce+'"%')).fetchone():
            return
    _archive(conn,dict(site=site,generation=state['generation'],instance=state['instance'],device=job['device'],category=CATEGORY,
                       job_key=job['key'],observed_at=ts,seq=seq,body=encode(rows).decode('ascii'),status=rows[0]['status']),
             'nxapi_diagnostic_only')
