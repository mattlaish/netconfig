"""ADP-21 fixed, read-only central cloud observations; no arbitrary endpoints.

Credentials are provisioned in the existing Vault, projected only to the admitted
child. Provider budget is a durable local reservation, not a distributed quota.
"""
import hashlib
import http.client
import json
import math
import os
import re
import ssl
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from urllib.parse import urlencode, quote
from .azure_health_adapter import RESOURCE, _provider_time, SUFFIX as HEALTH_SUFFIX, API_VERSION as HEALTH_VERSION, STATES as HEALTH_STATES
from .vcenter_adapter import ALIAS, REV, _unique
from .monitor_diagnostics import DiagnosticError, REASONS, DEFERRED_CODES, retry_after_seconds

KIND = 'cloud_read'
SENSOR = 'cloud.read_observation'
PREFIX = 'cloud-read='
ENV = 'NETCONFIG_CLOUD_READ_WORKER'
MAX_BODY = 262144
SPACING = 15  # per provider, across aliases, at most four reservations/60s (two HTTP attempts each)
AWS_REGION = re.compile(r'(?:us|eu|ap|ca|sa|me|af|il|mx)-(?:[a-z]+-)[1-9][0-9]?', re.ASCII)
UUID = re.compile(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}', re.ASCII)
GRAPH_STATES = {'serviceoperational':'normal', 'servicedegradation':'abnormal',
                'serviceinterruption':'abnormal', 'restoringservice':'abnormal',
                'extendedrecovery':'abnormal'}
class BudgetExhausted(ValueError):
    def __init__(self, message, retry_at=None, blocked_buckets=()):
        super().__init__(message)
        self.retry_at = retry_at
        self.blocked_buckets = tuple(blocked_buckets)

class VaultWait(BudgetExhausted):
    """No provider request was executed; unlock the Vault before admission."""
    reason_code = 'DEFERRED_VAULT'


class ManualIntentGone(ValueError):
    """An independently queued intent was consumed or cancelled."""


class ProviderSampleNotAdvanced(ValueError):
    """No new measurement: retain current observation and original timestamp."""
    pass

# Separate explicit profiles preserve the legacy CPU sensor definition and history.
AZURE_METRICS = {
    'azure': ('Percentage CPU','Percent','Average','average','cpu_sample','cpu_percent',100),
    'azure-disk-read': ('Disk Read Bytes','Bytes','Total','total','disk_read_sample','disk_read_bytes',2**53-1),
    'azure-disk-write': ('Disk Write Bytes','Bytes','Total','total','disk_write_sample','disk_write_bytes',2**53-1),
}
AZURE_PROVIDERS = frozenset((*AZURE_METRICS,'azure-health'))

AWS_PROVIDERS = {'aws','aws-cpu'}

AWS_STATES = {'ok','impaired','initializing','insufficient-data','not-applicable'}

def identity(profile):
    if not isinstance(profile,str):
        return None
    parts=profile.split('@')
    if len(parts)!=4 or not ALIAS.fullmatch(parts[0]) or not REV.fullmatch(parts[3]):
        return None
    alias,provider,resource,revision=parts
    if provider in AZURE_PROVIDERS and RESOURCE.fullmatch(resource):
        return tuple(parts)
    if provider=='m365' and (UUID.fullmatch(resource) or (resource.endswith('/Exchange') and UUID.fullmatch(resource.removesuffix('/Exchange')))):
        return tuple(parts)
    if provider in AWS_PROVIDERS:
        r=resource.split('/')
        if len(r)==3 and AWS_REGION.fullmatch(r[0]) and re.fullmatch(r'[0-9]{12}',r[1],re.ASCII) and re.fullmatch(r'i-(?:[0-9a-f]{8}|[0-9a-f]{17})',r[2],re.ASCII):
            return tuple(parts)
    return None

def host_for(ident):
    if ident[1] in AZURE_PROVIDERS:
        return 'management.azure.com'
    return {'m365':'graph.microsoft.com','aws':'ec2.'+ident[2].split('/')[0]+'.amazonaws.com','aws-cpu':'monitoring.'+ident[2].split('/')[0]+'.amazonaws.com'}[ident[1]]

def target_for(ident):
    return ident[1]+'/'+ident[0]

def configured(dev, *, strict=False):
    values=[t[len(PREFIX):] for t in re.split(r'[,\s]+',str(dev.get('monitor_ports') or '')) if t.lower().startswith(PREFIX)]
    if not values:
        return {}
    ident=identity(values[0])
    if len(values)!=1 or not ident or dev.get('host')!=host_for(ident):
        if strict:
            raise ValueError('Cloud read requires one cloud-read=ALIAS@PROVIDER@RESOURCE@REVISION and its fixed provider hostname.')
        return {}
    return {(KIND,target_for(ident)):values[0]}

def binding(host,expected):
    ident=identity(expected)
    raw=os.environ.get('NETCONFIG_CLOUD_READ_BINDINGS','')
    if not ident or host!=host_for(ident) or len(raw)>32768:
        return None
    try:
        bindings=json.loads(raw,object_pairs_hook=_unique)
        if not isinstance(bindings,dict) or len(bindings)>64 or any(not identity(v) or identity(v)[0]!=k for k,v in bindings.items()):
            return None
        return ident if bindings.get(ident[0])==expected else None
    except (ValueError,TypeError,RecursionError):
        return None

def _credential_value(ident, value):
    if not isinstance(value,str) or len(value)>12000:
        raise ValueError('Invalid cloud credential')
    data=json.loads(value,object_pairs_hook=_unique)
    if ident[1] not in AWS_PROVIDERS:
        keys={'client_id','client_secret'} | ({'tenant'} if ident[1] in AZURE_PROVIDERS else set())
        if not isinstance(data,dict) or set(data)!=keys or not isinstance(data['client_id'],str) or not UUID.fullmatch(data['client_id']) or not isinstance(data['client_secret'],str) or not 1<=len(data['client_secret'])<=4096 or any(ord(c)<33 or ord(c)>126 for c in data['client_secret']):
            raise ValueError('Invalid Microsoft application credential')
        if ident[1] in AZURE_PROVIDERS and (not isinstance(data['tenant'],str) or not UUID.fullmatch(data['tenant'])):
            raise ValueError('Invalid Azure tenant')
        return data
    if not isinstance(data,dict) or set(data) not in ({'access_key','secret_key','session_token'},{'access_key','secret_key','session_token','expires_at'}) or any(not isinstance(data[k],str) for k in ('access_key','secret_key','session_token')):
        raise ValueError('AWS temporary credential required')
    if not re.fullmatch(r'ASIA[A-Z0-9]{16}',data['access_key'],re.ASCII) or not re.fullmatch(r'[A-Za-z0-9/+]{40}',data['secret_key'],re.ASCII) or not re.fullmatch(r'[A-Za-z0-9/+=._-]{1,10000}',data['session_token'],re.ASCII):
        raise ValueError('Invalid AWS temporary credential')
    if 'expires_at' in data and (type(data['expires_at']) not in (int,float) or not math.isfinite(data['expires_at']) or data['expires_at']<=time.time()+15):
        raise ValueError('AWS temporary credential expired or too close to expiry')
    return data

def credential(manager,host,expected):
    ident=binding(host,expected)
    if ident is None or not manager.vault.exists() or not manager.vault_ready():
        raise ValueError('Cloud binding or unlocked Vault unavailable')
    material,epoch=manager.vault.cloud_monitor_credential('cloud-monitor-'+ident[0],expected)
    _credential_value(ident,material)
    return material,epoch

def context(manager,dev,target,*,epoch=None):
    expected=configured(dev).get((KIND,target))
    if epoch is None:
        try:
            _,epoch=credential(manager,dev['host'],expected)
        except (ValueError,RuntimeError,OSError,KeyError,TypeError,RecursionError):
            epoch='unavailable'
    return hashlib.sha256(json.dumps([dev['host'],KIND,target,expected,dev.get('created'),dev.get('updated'),dev.get('availability_epoch'),epoch],sort_keys=True).encode()).hexdigest()

def reserve_budget(conn,keys,now):
    """DB-only all-or-none budget reservation under the shared write fence.

    This does not grant provider/worker admission. The existing scheduler and
    adapter backend restrictions remain in force until native qualification.
    """
    from .storage_transactions import write_transaction
    keys=tuple(sorted(set(keys)))
    if not keys or not set(keys)<=BUDGET_KEYS:
        raise ValueError('Invalid cloud budget authority')
    with write_transaction(conn):
        if not math.isfinite(now) or now<=0:
            raise ValueError('Cloud clock unavailable')
        waits = []
        for key in keys:
            old=conn.execute('SELECT next_ts FROM cloud_read_budget WHERE provider=?',(key,)).fetchone()
            if old:
                if not math.isfinite(old['next_ts']):
                    raise ValueError('Cloud budget clock unavailable')
                if now < old['next_ts']:
                    waits.append((old['next_ts'],key))
        if waits:
            raise BudgetExhausted('Cloud provider request budget exhausted', max(ts for ts,_ in waits), (key for _,key in waits))
        for key in keys:
            conn.execute('INSERT INTO cloud_read_budget(provider,next_ts) VALUES(?,?) ON CONFLICT(provider) DO UPDATE SET next_ts=excluded.next_ts',(key,now+SPACING))


# Scheduled and explicit queued manual checks share one durable place per
# exact configured job. Unqueued reservation callers cannot create waiters.
WAIT_LEASE = 120
MAX_WAITERS = 4096
# Bound the offline retention of an explicitly credential-bound queue entry.
# Never extend the original deadline merely because the Vault stays locked.
WAIT_CREDENTIAL_MAX_AGE = 86400 + WAIT_LEASE


def waiter_revision(epoch):
    if not isinstance(epoch,str) or not re.fullmatch(r'[0-9a-f]{64}',epoch):
        raise ValueError('Invalid cloud credential revision')
    return hashlib.sha256(('netconfig:cloud-waiter-v1:'+epoch).encode('ascii')).hexdigest()

BUDGET_KEYS = frozenset({'aws','azure','m365','microsoft_identity'})

def waiter_identity(job, dev):
    return hashlib.sha256(json.dumps([job['key'],dev['created'],dev['updated']],separators=(',',':')).encode()).hexdigest()


def pending_waiter_keys(conn, jobs, devices, now):
    """Only currently eligible scheduler jobs may consume queued intent.

    No credentials, extra target discovery or unconfigured job execution.
    The reservation transaction remains the ordering authority.
    """
    rows=conn.execute('SELECT job_id FROM cloud_budget_waiters WHERE expires_ts>? ORDER BY seq LIMIT ?',
                      (now,MAX_WAITERS+1)).fetchall()
    if len(rows)>MAX_WAITERS:
        raise ValueError('Cloud waiting queue exceeds configured bound')
    pending={r['job_id'] for r in rows}
    return {key for key,job in jobs.items() if job['kind'] in {'cloud_read','azure_health'}
            and waiter_identity(job,devices[job['device']]) in pending}


def reconcile_waiters(manager, periodic, *, now):
    """Cancel stale intents; return exact eligible explicit manual jobs.

    Legacy waiters have no independent manual authority. A locked Vault is
    not evidence that a configured binding has been removed.
    """
    from .storage_transactions import write_transaction
    from .site_collectors import assigned_devices
    from .stop_checks import blocked_keys
    from .monitor_schedule import jobs_for
    from .azure_health_adapter import admitted as azure_admitted, vault_profile as azure_vault_profile
    conn=manager.db.conn
    if not conn.execute('SELECT 1 FROM cloud_budget_waiters LIMIT 1').fetchone():
        return {}
    from contextlib import ExitStack
    with conn.lock, ExitStack() as stack:
        can_read=False
        if manager.vault.exists() and manager.vault_ready():
            try:
                stack.enter_context(manager.vault.guard())
                can_read=True
            except (RuntimeError,OSError):
                pass
        stack.enter_context(write_transaction(conn))
        rows=conn.execute('SELECT seq,job_id,buckets,first_ts,expires_ts,manual_requested,credential_revision FROM cloud_budget_waiters ORDER BY seq LIMIT ?',
                          (MAX_WAITERS+1,)).fetchall()
        if not rows:
            return {}
        if len(rows)>MAX_WAITERS:
            raise ValueError('Cloud waiting queue exceeds configured bound')
        if not math.isfinite(now) or now<=0 or any(
                type(row['first_ts']) not in (int,float) or type(row['expires_ts']) not in (int,float)
                or not math.isfinite(row['first_ts']) or not math.isfinite(row['expires_ts'])
                or row['first_ts']<=0 or row['first_ts']>now or row['expires_ts']<=row['first_ts'] for row in rows):
            # No expiry, cancellation or manual replay under unknown time.
            return {}
        def queue_snapshot():
            return conn.execute('SELECT seq,job_id,buckets,first_ts,expires_ts,manual_requested,credential_revision FROM cloud_budget_waiters ORDER BY seq LIMIT ?',
                                (MAX_WAITERS+1,)).fetchall()
        def cooldown_snapshot():
            return tuple(dict(r) for r in conn.execute(
                "SELECT provider,next_ts FROM cloud_read_budget WHERE provider IN (?,?,?,?) ORDER BY provider",
                tuple(sorted(BUDGET_KEYS))).fetchall())
        initial = tuple(dict(row) for row in rows)
        cooldowns = cooldown_snapshot()
        remote=assigned_devices(manager)
        candidates={}
        for dev in manager.inv.all(only_enabled=True):
            if dev['name'] in remote:
                continue
            jobs=[j for j in jobs_for(dev) if j['kind'] in {'cloud_read','azure_health'}]
            held=blocked_keys(manager,dev['name'],[j['key'] for j in jobs]) if jobs else set()
            for job in jobs:
                if job['key'] in held:
                    continue
                if job['kind']=='azure_health' and not azure_admitted(job['host'],job['expected']):
                    continue
                if job['kind']==KIND and not binding(job['host'],job['expected']):
                    continue
                candidates[waiter_identity(job,dev)]=job
        manual={}
        retained={row['seq']:dict(row) for row in rows}
        retired=[]
        def retire(row):
            retired.append(row)
            del retained[row['seq']]
        for row in rows:
            ident=row['job_id']; job=candidates.get(ident)
            if (not math.isfinite(row['expires_ts']) or row['expires_ts']<=now or not job
                    or (not row['manual_requested'] and job['key'] not in periodic)):
                retire(row)
                continue
            profile=job['expected'] if job['kind']==KIND else azure_vault_profile(job['host'],job['expected'])
            keys=budget_keys(identity(profile)) if profile else ['azure']
            if row['buckets']!=json.dumps(sorted(keys)):
                retire(row)
                continue
            if not profile and row['credential_revision'] is not None:
                retire(row)
                continue
            if profile:
                # Old rows cannot authorize use of a new credential. A locked
                # Vault alone is not a change of authority: retain bound intent.
                revision=row['credential_revision']
                if not isinstance(revision,str) or not re.fullmatch(r'[0-9a-f]{64}',revision) or not manager.vault.exists():
                    retire(row)
                    continue
                if can_read:
                    try:
                        _,epoch=credential(manager,job['host'],profile)
                        matches=waiter_revision(epoch)==revision
                    except (RuntimeError,OSError):
                        matches=True  # temporarily unavailable; reserve revalidates
                    except (ValueError,KeyError,TypeError,RecursionError):
                        matches=False
                    if not matches:
                        retire(row)
                        continue
            if row['manual_requested']:
                manual[job['key']]=dict(job,manual_intent=ident,manual_seq=row['seq'])
        # Candidate evaluation must not change either source of recovery evidence.
        # In particular, do not hide a changed retired row by deleting it first.
        if tuple(dict(row) for row in queue_snapshot()) != initial or cooldown_snapshot() != cooldowns:
            raise ValueError('Cloud recovery evidence changed')
        for row in retired:
            live = conn.execute('SELECT seq,job_id,buckets,first_ts,expires_ts,manual_requested,credential_revision FROM cloud_budget_waiters WHERE seq=?',
                                (row['seq'],)).fetchone()
            if not live or dict(live) != dict(row):
                raise ValueError('Cloud recovery evidence changed')
            changed=conn.execute('DELETE FROM cloud_budget_waiters WHERE job_id=? AND seq=?',
                                 (row['job_id'],row['seq']))
            if changed.rowcount!=1:
                raise ValueError('Cloud recovery evidence changed')
        final=queue_snapshot()
        if (len(final)!=len(retained) or any(retained.get(r['seq'])!=dict(r) for r in final)
                or cooldown_snapshot()!=cooldowns):
            raise ValueError('Cloud recovery evidence changed')
        return manual


def reserve_ordered(conn, keys, now, job, dev, *, scheduled=False, enqueue_manual=False, credential_revision=None):
    """Return a deferral (rather than raise) so the caller commits its waiter.

    This is local durable fairness, not an execution lease or HA authority.
    Overlapping buckets share the oldest live waiter, nonoverlapping jobs may
    proceed. Waiters expire when the scheduler no longer revisits them.
    """
    from .storage_transactions import write_transaction
    with write_transaction(conn):
        return _reserve_ordered_locked(conn, keys, now, job, dev, scheduled=scheduled,
                                       enqueue_manual=enqueue_manual, credential_revision=credential_revision)


def _reserve_ordered_locked(conn, keys, now, job, dev, *, scheduled, enqueue_manual, credential_revision):
    keys = tuple(sorted(set(keys)))
    if not math.isfinite(now) or now<=0 or not keys or not set(keys)<=BUDGET_KEYS:
        raise ValueError('Invalid cloud budget authority')
    if credential_revision is not None and (not isinstance(credential_revision, str) or not re.fullmatch(r'[0-9a-f]{64}', credential_revision)):
        raise ValueError('Invalid cloud credential revision')
    ident=waiter_identity(job,dev)
    durable=scheduled or enqueue_manual
    rows=conn.execute('SELECT seq,job_id,buckets,first_ts,expires_ts,manual_requested,credential_revision FROM cloud_budget_waiters ORDER BY seq LIMIT ?', (MAX_WAITERS+1,)).fetchall()
    if len(rows)>MAX_WAITERS:
        raise ValueError('Cloud waiting queue exceeds configured bound')
    for r in rows:
        if (not math.isfinite(r['first_ts']) or not math.isfinite(r['expires_ts'])
                or r['first_ts']>now or r['expires_ts']<=r['first_ts']):
            return BudgetExhausted('Cloud waiting queue clock unavailable',now+1,keys)
    conn.execute('DELETE FROM cloud_budget_waiters WHERE expires_ts<=?',(now,))
    rows=[r for r in rows if r['expires_ts']>now]
    own=next((r for r in rows if r['job_id']==ident),None)
    if job.get('manual_intent') and (job['manual_intent']!=ident or not own or not own['manual_requested'] or own['seq']!=job.get('manual_seq')):
        raise ManualIntentGone('Manual cloud request no longer queued')
    if own and (own['credential_revision'] != credential_revision or own['buckets'] != json.dumps(list(keys))):
        # Retire only this exact incarnation; do not inherit its FIFO position.
        conn.execute('DELETE FROM cloud_budget_waiters WHERE job_id=? AND seq=?', (ident, own['seq']))
        return ManualIntentGone('Queued cloud credential authority changed')
    older=[]
    for r in rows:
        buckets=set(json.loads(r['buckets']))
        if not buckets or not buckets<=BUDGET_KEYS:
            raise ValueError('Cloud waiting queue invalid')
        if set(keys)&buckets and (not durable or not own or r['seq']<own['seq']):
            older.append(r)
    blocked=None
    if older:
        # Wait for the actual bucket deadline when possible, not a busy loop.
        deadlines=[now+1]
        for key in keys:
            row=conn.execute('SELECT next_ts FROM cloud_read_budget WHERE provider=?',(key,)).fetchone()
            if row and math.isfinite(row['next_ts']):
                deadlines.append(row['next_ts'])
        blocked=BudgetExhausted('Cloud budget waiting for an earlier check',max(deadlines),keys)
    else:
        try:
            reserve_budget(conn,keys,now)
        except BudgetExhausted as exc:
            blocked=exc
    if blocked is None:
        if durable and own:
            conn.execute('DELETE FROM cloud_budget_waiters WHERE job_id=? AND seq=?',(ident,own['seq']))
        return None
    if durable:
        if not own and len(rows) >= MAX_WAITERS:
            return BudgetExhausted('Cloud waiting queue capacity exhausted', blocked.retry_at, keys)
        # Known provider holds can outlast the heartbeat lease. Keep ordering
        # through a restart during a bounded hold, with a grace period after it.
        # Do not extend arbitrarily from untrusted/corrupt clock data.
        expires = now + WAIT_LEASE
        if blocked.retry_at is not None and now + WAIT_LEASE < blocked.retry_at <= now + 86400:
            expires = max(expires, blocked.retry_at + WAIT_LEASE)
        if credential_revision is not None:
            # A bounded offline window preserves the exact FIFO position across
            # a locked restart. Do not turn this into an indefinitely renewed lease.
            expires=(own['first_ts'] if own else now)+WAIT_CREDENTIAL_MAX_AGE
        if own:
            conn.execute('UPDATE cloud_budget_waiters SET expires_ts=?,manual_requested=CASE WHEN manual_requested=1 OR ?=1 THEN 1 ELSE 0 END WHERE job_id=? AND seq=?',(expires,int(enqueue_manual),ident,own['seq']))
        elif len(rows)<MAX_WAITERS:
            conn.execute('INSERT INTO cloud_budget_waiters(job_id,buckets,first_ts,expires_ts,manual_requested,credential_revision) VALUES(?,?,?,?,?,?)',
                         (ident,json.dumps(sorted(set(keys))),now,expires,int(enqueue_manual),credential_revision))
    return blocked


def cancel_manual_intent(manager,job):
    # Exact queued identity only, no deletion of another incarnation's work.
    from .storage_transactions import write_transaction
    with write_transaction(manager.db.conn):
        manager.db.conn.execute('DELETE FROM cloud_budget_waiters WHERE job_id=? AND seq=? AND manual_requested=1',
                                (job['manual_intent'],job['manual_seq']))


def reserve(manager,job,*,scheduled=False,enqueue_manual=False):
    """Commit budget before child launch; no refund on failed or unknown outcome."""
    from .storage_transactions import write_transaction
    from .site_collectors import assigned_devices
    from .stop_checks import active
    from .monitor_schedule import jobs_for
    conn=manager.db.conn
    from .service_channels import adapter_backend_allowed
    if not adapter_backend_allowed(manager,KIND):
        raise ValueError('Cloud monitoring is not available on this storage backend')
    ident=binding(job.get('host'),job.get('expected'))
    if not ident or job.get('kind')!=KIND or job.get('target')!=target_for(ident):
        raise ValueError('Cloud job not admitted')
    from contextlib import ExitStack
    with conn.lock, ExitStack() as stack:
        if not manager.vault.exists():
            raise DiagnosticError('AUTH_FAILED')
        if not manager.vault_ready():
            raise VaultWait('Cloud Vault is locked; no check executed',time.time()+15)
        try:
            stack.enter_context(manager.vault.guard())
        except (RuntimeError,OSError):
            raise VaultWait('Cloud Vault is temporarily unavailable; no check executed',time.time()+15) from None
        stack.enter_context(write_transaction(conn))
        dev=manager.inv.get(job['device'])
        if (not dev or not dev['enabled'] or dev['host']!=job['host'] or configured(dev).get((KIND,job['target']))!=job['expected'] or job['device'] in assigned_devices(manager) or not any(saved['key']==job['key'] and saved['target']==job['target'] and saved['kind']==KIND and saved['expected']==job['expected'] for saved in jobs_for(dev)) or active(manager,job['device'],key=job['key'])):
            raise ValueError('Cloud job no longer admitted')
        now=time.time()
        job_id=waiter_identity(job,dev)
        own=conn.execute('SELECT seq,manual_requested,credential_revision,expires_ts,buckets FROM cloud_budget_waiters WHERE job_id=?',(job_id,)).fetchone()
        if job.get('manual_intent') and (job['manual_intent']!=job_id or not own or not own['manual_requested'] or own['seq']!=job.get('manual_seq') or own['expires_ts']<=now):
            raise ManualIntentGone('Manual cloud request no longer queued')
        if own and own['expires_ts']<=now:
            conn.execute('DELETE FROM cloud_budget_waiters WHERE seq=?',(own['seq'],))
            own=None
        if not manager.vault.exists():
            raise DiagnosticError('AUTH_FAILED')
        if not manager.vault_ready():
            # No secret and no provider admission. Existing bound rows remain
            # untouched; an unbound/new manual request is not silently queued.
            raise VaultWait('Cloud Vault is locked; no check executed',now+15)
        try:
            material,epoch=credential(manager,job['host'],job['expected'])
            revision=waiter_revision(epoch)
        except (RuntimeError,OSError):
            raise VaultWait('Cloud Vault is temporarily unavailable; no check executed',now+15) from None
        except (ValueError,KeyError,TypeError,RecursionError):
            raise DiagnosticError('AUTH_FAILED') from None
        keys=budget_keys(ident)
        if own and (own['credential_revision']!=revision or own['buckets']!=json.dumps(sorted(keys))):
            # Commit exact stale-row retirement before refusing this admission.
            # The caller may make a new explicit request; a periodic job can
            # independently start a later cycle. Never adopt a stale manual row.
            conn.execute('DELETE FROM cloud_budget_waiters WHERE job_id=? AND seq=?',(job_id,own['seq']))
            blocked=ManualIntentGone('Queued cloud credential authority changed')
        else:
            blocked=reserve_ordered(conn,keys,now,job,dev,scheduled=scheduled,enqueue_manual=enqueue_manual,credential_revision=revision)
    if blocked is not None:
        raise blocked
    return json.dumps({'profile':job['expected'],'credential':material,'epoch':epoch},separators=(',',':'))

def budget_keys(ident):
    keys=['azure' if ident[1] in AZURE_PROVIDERS else 'aws' if ident[1] in AWS_PROVIDERS else ident[1]]
    if ident[1] in AZURE_PROVIDERS or ident[1]=='m365':
        keys.append('microsoft_identity')
    return keys


class ProviderThrottle(DiagnosticError):
    def __init__(self, delay):
        super().__init__('PROVIDER_THROTTLED')
        self.delay=delay


def unknown(target, code=''):
    return {'kind':KIND,'target':target,'status':'unknown','value':None,'detail':code if code in REASONS and code not in DEFERRED_CODES else ''}

def _json(data):
    return json.loads(data,object_pairs_hook=_unique)

def _request(host,path,headers,content_types,*,body=None):
    conn=http.client.HTTPSConnection(host,443,timeout=3,context=ssl.create_default_context())
    try:
        conn.request('GET' if body is None else 'POST',path,body=body,headers=headers)
        response=conn.getresponse()
        if response.status in (401,403) or (host=='login.microsoftonline.com' and response.status==400):
            raise DiagnosticError('AUTH_FAILED')
        if response.status==429:
            raise ProviderThrottle(retry_after_seconds(response.getheader('Retry-After',''),time.time()))
        if response.status!=200 or response.getheader('Content-Type','').split(';')[0].strip().lower() not in content_types:
            raise DiagnosticError('RESPONSE_INVALID')
        data=response.read(MAX_BODY+1)
        if len(data)>MAX_BODY:
            raise ValueError('Cloud response exceeds budget')
        return data
    finally:
        conn.close()

def _get(host,path,headers,content_types):
    return _request(host,path,headers,content_types)

def _bearer(host,path,token):
    return _json(_get(host,path,{'Accept':'application/json','Authorization':'Bearer '+token},{'application/json'}))

def _microsoft_token(ident,creds):
    tenant=ident[2].split('/')[0] if ident[1]=='m365' else creds['tenant']
    scope='https://graph.microsoft.com/.default' if ident[1]=='m365' else 'https://management.azure.com/.default'
    body=urlencode({'grant_type':'client_credentials','client_id':creds['client_id'],'client_secret':creds['client_secret'],'scope':scope}).encode('ascii')
    data=_json(_request('login.microsoftonline.com','/'+tenant+'/oauth2/v2.0/token',{'Content-Type':'application/x-www-form-urlencoded','Accept':'application/json'},{'application/json'},body=body))
    token=data['access_token']; expires=data['expires_in']
    if data['token_type'].lower()!='bearer' or type(expires) is not int or not 60<=expires<=86400 or not isinstance(token,str) or not re.fullmatch(r'[A-Za-z0-9._~-]{1,8192}',token,re.ASCII):
        raise ValueError('Invalid access token response')
    return token

def _azure(ident,token):
    now=time.time()
    name,unit,aggregation,field,state,channel,maximum=AZURE_METRICS[ident[1]]
    def stamp(t):
        return datetime.fromtimestamp(t,timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    path=ident[2]+'/providers/Microsoft.Insights/metrics'
    query=urlencode({'api-version':'2023-10-01','metricnames':name,'metricnamespace':'Microsoft.Compute/virtualMachines','aggregation':aggregation,'interval':'PT1M','timespan':stamp(now-600)+'/'+stamp(now)})
    data=_bearer(host_for(ident),path+'?'+query,token)
    metrics=data['value']
    if not isinstance(metrics,list) or len(metrics)!=1:
        raise ValueError('Metric identity ambiguous')
    metric=metrics[0]
    if metric['id'].lower()!=(path+'/'+name).lower() or metric['name']['value']!=name or metric['unit']!=unit or metric.get('errorCode','Success')!='Success':
        raise DiagnosticError('IDENTITY_MISMATCH')
    series=metric['timeseries']
    if not isinstance(series,list) or len(series)!=1 or series[0].get('metadatavalues') or series[0].get('metadataValues'):
        raise ValueError('Unexpected metric dimensions')
    points=series[0]['data']
    if not isinstance(points,list) or not 1<=len(points)<=20:
        raise ValueError('Unexpected metric points')
    seen=set(); valid=[]
    for point in points:
        t=_provider_time(point['timeStamp']); v=point.get(field)
        if t in seen or not -5<=now-t<=660:
            raise ValueError('Metric time invalid')
        seen.add(t)
        if v is not None:
            if type(v) not in (int,float) or not math.isfinite(v) or not 0<=v<=maximum:
                raise ValueError('Metric value invalid')
            valid.append((t,v))
    if not valid:
        raise ValueError('No observed metric measurement')
    t,v=max(valid)
    if now-t>600:
        raise DiagnosticError('SAMPLE_STALE')
    return 'normal',v,state,t

def _azure_health(ident,token):
    path=ident[2]+HEALTH_SUFFIX
    data=_bearer(host_for(ident),path+'?api-version='+HEALTH_VERSION,token)
    if data['id'].lower()!=path.lower():
        raise DiagnosticError('IDENTITY_MISMATCH')
    props=data['properties']; state=props['availabilityState']
    stamp=_provider_time(props['reportedTime'])
    if time.time()-stamp>600:
        raise DiagnosticError('SAMPLE_STALE')
    return HEALTH_STATES[state],None,state,stamp


def _m365(ident,token):
    # Legacy suite path is retained. Exchange is a second explicit service,
    # not arbitrary Graph discovery or mailbox access.
    name,service_id=('Exchange Online','Exchange') if ident[2].endswith('/Exchange') else ('Microsoft 365 suite','OSDPPlatform')
    path='/v1.0/admin/serviceAnnouncement/healthOverviews/'+quote(name,safe='')
    data=_bearer(host_for(ident),path,token)
    if data['id']!=service_id or data['service']!=name:
        raise DiagnosticError('IDENTITY_MISMATCH')
    state=data['status'].lower()
    return GRAPH_STATES[state],None,state,time.time()

def _aws_xml(host,region,service,params,creds):
    # Optional standard signing library only; no SDK clients, metadata provider,
    # credential discovery, pagination, retry, or endpoint redirection.
    from botocore.auth import SigV4Auth
    from botocore.awsrequest import AWSRequest
    from botocore.credentials import Credentials
    path='/?'+urlencode(params,quote_via=quote)
    req=AWSRequest(method='GET',url='https://'+host+path,headers={'Host':host,'Accept':'text/xml'})
    SigV4Auth(Credentials(creds['access_key'],creds['secret_key'],creds['session_token']),service,region).add_auth(req)
    body=_get(host,path,dict(req.headers.items()),{'text/xml','application/xml'})
    if b'<!' in body.upper():
        raise ValueError('Unsafe XML')
    return ET.fromstring(body)

def _one_text(node,path):
    matches=node.findall(path)
    if len(matches)!=1 or list(matches[0]) or matches[0].text is None:
        raise ValueError('Ambiguous AWS response')
    return matches[0].text

def _aws_account(ident,creds):
    region,account,instance=ident[2].split('/')
    sts=_aws_xml('sts.'+region+'.amazonaws.com',region,'sts',{'Action':'GetCallerIdentity','Version':'2011-06-15'},creds)
    n='{https://sts.amazonaws.com/doc/2011-06-15/}'
    if sts.tag!=n+'GetCallerIdentityResponse' or _one_text(sts,n+'GetCallerIdentityResult/'+n+'Account')!=account:
        raise DiagnosticError('IDENTITY_MISMATCH')
    return region,instance

def _aws(ident,creds):
    region,instance=_aws_account(ident,creds)
    ec2=_aws_xml(host_for(ident),region,'ec2',{'Action':'DescribeInstanceStatus','Version':'2016-11-15','InstanceId.1':instance,'IncludeAllInstances':'true'},creds)
    n='{http://ec2.amazonaws.com/doc/2016-11-15/}'
    if ec2.tag!=n+'DescribeInstanceStatusResponse' or ec2.findall(n+'nextToken'):
        raise ValueError('Unexpected EC2 response')
    rows=ec2.findall(n+'instanceStatusSet/'+n+'item')
    if len(rows)!=1 or _one_text(rows[0],n+'instanceId')!=instance:
        raise DiagnosticError('IDENTITY_MISMATCH')
    row=rows[0]; state=_one_text(row,n+'instanceState/'+n+'name')
    a=_one_text(row,n+'instanceStatus/'+n+'status'); b=_one_text(row,n+'systemStatus/'+n+'status')
    if state in {'stopped','stopping','shutting-down','terminated'}:
        return 'abnormal',None,'not_running',time.time()
    if state!='running' or a not in AWS_STATES or b not in AWS_STATES:
        raise ValueError('Instance state unknown')
    if 'impaired' in (a,b):
        return 'abnormal',None,'impaired',time.time()
    if a==b=='ok':
        return 'normal',None,'ok',time.time()
    raise ValueError('Status checks inconclusive')

def _aws_cpu(ident,creds):
    """One fixed instance metric, five-minute completed average; no discovery."""
    region,instance=_aws_account(ident,creds)
    now=time.time(); end=int(now//300)*300; start=end-900
    def stamp(value):
        return datetime.fromtimestamp(value,timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    root=_aws_xml(host_for(ident),region,'monitoring',{
        'Action':'GetMetricStatistics','Version':'2010-08-01','Namespace':'AWS/EC2','MetricName':'CPUUtilization',
        'Dimensions.member.1.Name':'InstanceId','Dimensions.member.1.Value':instance,
        'StartTime':stamp(start),'EndTime':stamp(end),'Period':'300','Statistics.member.1':'Average','Unit':'Percent'},creds)
    n='{http://monitoring.amazonaws.com/doc/2010-08-01/}'
    if root.tag!=n+'GetMetricStatisticsResponse':
        raise ValueError('Unexpected CloudWatch response')
    result=root.findall(n+'GetMetricStatisticsResult')
    if len(result)!=1 or _one_text(result[0],n+'Label')!='CPUUtilization' or result[0].findall(n+'NextToken'):
        raise ValueError('Unexpected metric identity')
    points=result[0].findall(n+'Datapoints/'+n+'member')
    if not 1<=len(points)<=3:
        raise ValueError('Metric sample unavailable')
    samples={}
    for point in points:
        ts=_provider_time(_one_text(point,n+'Timestamp')); value=float(_one_text(point,n+'Average'))
        if _one_text(point,n+'Unit')!='Percent' or ts in samples or ts%300 or not start<=ts<end or not math.isfinite(value) or not 0<=value<=100:
            raise ValueError('Invalid CloudWatch sample')
        samples[ts]=value
    ts=max(samples)
    if not 300<=now-ts<=600:
        raise DiagnosticError('SAMPLE_STALE')
    return 'normal',samples[ts],'aws_cpu_sample',ts


def collect(job):
    ident=binding(job.get('host'),job.get('expected')); target=job.get('target')
    if not ident or target!=target_for(ident):
        return unknown(target,'BINDING_UNAVAILABLE')
    try:
        raw=os.environ.pop(ENV,'')
        if len(raw)>16384:
            raise ValueError('Worker credential too large')
        try:
            data=_json(raw)
            if not isinstance(data,dict) or set(data)!={'profile','credential','epoch'} or data['profile']!=job['expected'] or not isinstance(data['epoch'],str) or not re.fullmatch(r'[0-9a-f]{64}',data['epoch'],re.ASCII):
                raise ValueError('Worker credential mismatch')
            material=_credential_value(ident,data['credential'])
        except (ValueError,TypeError,KeyError,RecursionError):
            return unknown(target,'AUTH_FAILED')
        if ident[1] not in AWS_PROVIDERS:
            material=_microsoft_token(ident,material)
        status,value,state,stamp=(_azure if ident[1] in AZURE_METRICS else {'azure-health':_azure_health,'m365':_m365,'aws':_aws,'aws-cpu':_aws_cpu}[ident[1]])(ident,material)
        detail=json.dumps({'provider':ident[1],'state':state,'sample_ts':stamp,'epoch':data['epoch']},sort_keys=True,separators=(',',':'),allow_nan=False)
        row={'kind':KIND,'target':target,'status':status,'value':value,'detail':detail}
        validate(row,job['expected']);return row
    except ProviderThrottle as exc:
        row=unknown(target,exc.code)
        if exc.delay is not None:
            row['retry_after_seconds']=exc.delay
        return row
    except DiagnosticError as exc:
        return unknown(target,exc.code)
    except ImportError:
        return unknown(target,'DEPENDENCY_MISSING')
    except ssl.SSLCertVerificationError:
        return unknown(target,'TLS_VERIFY_FAILED')
    except TimeoutError:
        return unknown(target,'NETWORK_TIMEOUT')
    except OSError:
        return unknown(target,'NETWORK_ERROR')
    except (ValueError,TypeError,AttributeError,KeyError,RecursionError,OverflowError,http.client.HTTPException,ET.ParseError):
        return unknown(target,'RESPONSE_INVALID')

def validate(row,expected,now=None):
    ident=identity(expected)
    if not ident or row.get('kind')!=KIND or row.get('target')!=target_for(ident):
        raise ValueError('Cloud result identity mismatch')
    status,value,detail=(row.get(k) for k in ('status','value','detail'))
    channel=AZURE_METRICS.get(ident[1],AZURE_METRICS['azure'])[5]
    if status=='unknown' and value is None and isinstance(detail,str) and (detail=='' or (detail in REASONS and detail not in DEFERRED_CODES)):
        return {'availability':'unknown',channel:None,'sample_age_seconds':None,'sample_timestamp':None}
    try:
        data=_json(detail)
        if set(data)!={'provider','state','sample_ts','epoch'} or data['provider']!=ident[1] or not re.fullmatch(r'[0-9a-f]{64}',data['epoch'],re.ASCII):
            raise ValueError
        if detail!=json.dumps(data,sort_keys=True,separators=(',',':'),allow_nan=False):
            raise ValueError
        stamp=data['sample_ts']; observed=row.get('observed_at',time.time() if now is None else now)
        if type(stamp) not in (int,float) or not math.isfinite(stamp) or not -5<=observed-stamp<=600:
            raise ValueError
        if ident[1] in AZURE_METRICS:
            spec=AZURE_METRICS[ident[1]]
            if data['state']!=spec[4] or status!='normal' or type(value) not in (int,float) or not math.isfinite(value) or not 0<=value<=spec[6]:
                raise ValueError
        elif ident[1]=='aws-cpu':
            if data['state']!='aws_cpu_sample' or status!='normal' or type(value) not in (int,float) or not math.isfinite(value) or not 0<=value<=100 or stamp%300 or observed-stamp<300:
                raise ValueError
        elif ident[1]=='azure-health':
            if value is not None or HEALTH_STATES.get(data['state'])!=status or status not in {'normal','abnormal'}:
                raise ValueError
        else:
            states=GRAPH_STATES if ident[1]=='m365' else {'ok':'normal','impaired':'abnormal','not_running':'abnormal'}
            if value is not None or states.get(data['state'])!=status or status not in {'normal','abnormal'} or observed-stamp>120:
                raise ValueError
    except (ValueError,TypeError,KeyError,AttributeError,RecursionError,OverflowError):
        raise ValueError('Invalid cloud observation') from None
    return {'availability':'up' if status=='normal' else 'down',channel:value,'sample_age_seconds':max(0,math.ceil(observed-stamp)),'sample_timestamp':stamp}

def require_current_scope(manager,dev,row,*,now=None):
    if row['status']=='unknown':
        return
    from .stop_checks import presentation,sensor_job
    data=_json(row['detail']); expected=configured(dev).get((KIND,row['target']))
    _,epoch=credential(manager,dev['host'],expected)
    job=sensor_job(manager,dev,SENSOR,row['target']); observed=row['observed_at']
    if epoch!=data['epoch'] or not job or min(observed,data['sample_ts'])<max(dev['created'],dev['updated']) or presentation(manager,dev['name'],observed,now,key=job['key']) or presentation(manager,dev['name'],data['sample_ts'],now,key=job['key']):
        raise ValueError('Cloud credential or acquisition authority changed')
    if data['provider'] in AZURE_PROVIDERS or data['provider']=='aws-cpu':
        previous=manager.channels.for_device(dev['name'],SENSOR,row['target'])
        if previous and previous['context_key']==context(manager,dev,row['target'],epoch=epoch):
            last=previous['values'].get('sample_timestamp')
            if last is not None and data['sample_ts']<=last and row.get('sample_token')!=previous.get('evaluation',{}).get('sample_token'):
                if data['sample_ts']==last:
                    channel=AZURE_METRICS.get(data['provider'],AZURE_METRICS['azure'])[5]
                    if (row['value']==previous['values'].get(channel)
                            and previous['values'].get('availability')==('up' if row['status']=='normal' else 'down')):
                        raise ProviderSampleNotAdvanced('Cloud provider sample has not advanced')
                raise ValueError('Cloud provider sample has not advanced or conflicts')

def manual(manager,dev):
    from .monitor_schedule import CheckProcess,jobs_for,worker_job
    rows=[]
    for job in jobs_for(dev):
        if job['kind']!=KIND:
            continue
        process=None
        try:
            material=reserve(manager,job,enqueue_manual=True)
            process=CheckProcess(worker_job(manager,dict(job,hard_deadline=15),"*"),cloud_material=material)
            deadline=time.monotonic()+16
            while not process.done() and time.monotonic()<deadline:
                time.sleep(.02)
            if not process.done() or process.expired:
                raise TimeoutError('Cloud deadline')
            result=process.result()
            if len(result)!=1:
                raise ValueError('Cloud result count')
            validate(result[0],job['expected']);rows.extend(result)
        except BudgetExhausted as exc:
            from .monitor_diagnostics import deferred_quota
            rows.append(deferred_quota(job,exc.retry_at,code=getattr(exc,"reason_code","DEFERRED_QUOTA")))
        except ManualIntentGone:
            from .monitor_diagnostics import deferred_quota
            rows.append(deferred_quota(job,None,code="DEFERRED_AUTHORITY"))
        except (OSError,ValueError,RuntimeError,TimeoutError,KeyError,TypeError) as exc:
            from .monitor_diagnostics import exception_code
            rows.append(unknown(job['target'],exception_code(exc)))
        finally:
            if process is not None and not process.done():
                process.stop()
    return rows
