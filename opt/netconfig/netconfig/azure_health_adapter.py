"""ADP-21 bounded Azure public-cloud Resource Health observation.

One explicitly configured VM ARM resource, one fixed GET, no discovery or
management operations. OS-admin provisioned short-lived ARM access token.
"""
import http.client
import json
import math
import os
import re
import ssl
import time
from datetime import datetime
from .vcenter_adapter import _unique, ALIAS, REV

KIND = "azure_health"
PREFIX = "azure-health="
HOST = "management.azure.com"
MAX_BODY = 262144
SUFFIX = "/providers/Microsoft.ResourceHealth/availabilityStatuses/current"
API_VERSION = "2025-05-01"
RESOURCE = re.compile(r"/subscriptions/[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}/resourceGroups/[A-Za-z0-9_.()-]{1,90}/providers/Microsoft\.Compute/virtualMachines/[A-Za-z0-9_-]{1,64}", re.ASCII)
STATES = {"Available":"normal","Unavailable":"abnormal","Degraded":"abnormal"}

from .monitor_diagnostics import accepted_unknown_detail, exception_code, http_reason, retry_after_seconds

def identity(value):
    if not isinstance(value,str):
        return None
    parts=value.split("@")
    if len(parts)!=3 or not ALIAS.fullmatch(parts[0]) or not RESOURCE.fullmatch(parts[1]) or not REV.fullmatch(parts[2]):
        return None
    return tuple(parts)

def target_for(ident):
    return "azure/vm/"+ident[0]

def configured(dev, *, strict=False):
    values=[t[len(PREFIX):] for t in re.split(r"[,\s]+",str(dev.get("monitor_ports") or "")) if t.lower().startswith(PREFIX)]
    if not values:
        return {}
    identities=[identity(v) for v in values]
    if len(values)!=1 or dev.get("host")!=HOST or not all(identities):
        if strict:
            raise ValueError("Azure requires management.azure.com and one azure-health=ALIAS@VM_ARM_ID@REVISION.")
        return {}
    return {(KIND,target_for(identities[0])):values[0]}

def _operator_binding(host,expected):
    ident=identity(expected)
    raw=os.environ.get("NETCONFIG_AZURE_HEALTH_BINDINGS","")
    if not ident or host!=HOST or len(raw)>32768:
        return None
    try:
        bindings=json.loads(raw,object_pairs_hook=_unique)
        if not isinstance(bindings,dict) or len(bindings)>64 or any(not identity(v) or identity(v)[0]!=k for k,v in bindings.items()):
            return None
        return ident if bindings.get(ident[0])==expected else None
    except (ValueError,TypeError,RecursionError):
        return None


def vault_profile(host,expected):
    """Explicit OS-admin opt-in; no fallback to a token after a failed opt-in."""
    raw=os.environ.get("NETCONFIG_AZURE_HEALTH_VAULT_BINDINGS", "{}")
    ident=identity(expected)
    try:
        if len(raw)>32768:
            raise ValueError
        bindings=json.loads(raw,object_pairs_hook=_unique)
        if not isinstance(bindings,dict) or len(bindings)>64 or any(not identity(v) or identity(v)[0]!=k for k,v in bindings.items()):
            raise ValueError
        if not ident or ident[0] not in bindings:
            return None
        if bindings[ident[0]]!=expected or not _operator_binding(host,expected):
            raise ValueError
        from .cloud_read_adapter import binding
        profile=ident[0]+"@azure-health@"+ident[1]+"@"+ident[2]
        if not binding(host,profile):
            raise ValueError
        return profile
    except (ValueError,TypeError,RecursionError):
        raise ValueError("Legacy Azure Vault binding unavailable.") from None


def _credential(host,expected):
    ident=_operator_binding(host,expected)
    if not ident:
        return None
    token=os.environ.get("NETCONFIG_AZURE_HEALTH_TOKEN_"+ident[0],"")
    return token if re.fullmatch(r"[A-Za-z0-9._~-]{1,8192}",token,re.ASCII) else None


def admitted(host,expected,*,manager=None):
    try:
        profile=vault_profile(host,expected)
        if profile:
            if manager is not None:
                from .cloud_read_adapter import credential
                credential(manager,host,profile)
            return True
        return _credential(host,expected) is not None
    except (ValueError,RuntimeError,OSError,KeyError,TypeError,RecursionError):
        return False


def observation_context(manager,dev,target,*,epoch=None):
    """Retain the legacy Sensor/context in OS-token mode; bind Vault epochs otherwise."""
    import hashlib
    from .service_channels import context
    base=context(dev,KIND,target)
    expected=configured(dev).get((KIND,target))
    try:
        profile=vault_profile(dev['host'],expected)
        if not profile:
            return base
        if epoch is None:
            from .cloud_read_adapter import credential
            _,epoch=credential(manager,dev['host'],profile)
    except (ValueError,RuntimeError,OSError,KeyError,TypeError,RecursionError):
        epoch='unavailable'
    return hashlib.sha256(json.dumps([base,'legacy-azure-vault-v1',epoch],separators=(',',':')).encode()).hexdigest()


def budget_keys(host,expected):
    return ['azure','microsoft_identity'] if vault_profile(host,expected) else ['azure']


def isolate_worker_env(env,job):
    ident=identity(job.get("expected")) if job.get("kind")==KIND else None
    try:
        allowed=("NETCONFIG_AZURE_HEALTH_TOKEN_"+ident[0] if ident and job.get("target")==target_for(ident) and not vault_profile(job.get("host"),job['expected']) and admitted(job.get("host"),job["expected"]) else None)
    except ValueError:
        allowed=None
    for key in tuple(env):
        if key.startswith("NETCONFIG_AZURE_HEALTH_TOKEN_") and key!=allowed:
            del env[key]

def unknown(target, code=""):
    return {"kind":KIND,"target":target,"status":"unknown","value":None,"detail":code}

def _provider_time(value):
    if not isinstance(value,str) or len(value)>64:
        raise ValueError("Invalid provider timestamp.")
    stamp=datetime.fromisoformat(value.replace("Z","+00:00"))
    if stamp.tzinfo is None:
        raise ValueError("Provider timestamp must be timezone aware.")
    return stamp.timestamp()

def validate(result,expected,now=None):
    ident=identity(expected)
    if not ident or result.get("kind")!=KIND or result.get("target")!=target_for(ident):
        raise ValueError("Invalid Azure identity.")
    status,value,detail=(result.get(k) for k in ("status","value","detail"))
    if status=="unknown" and value is None and accepted_unknown_detail(detail):
        return {"latency_ms":None,"resource_state":None,"provider_age_seconds":None}
    if status not in {"normal","abnormal"} or type(value) not in (int,float) or not math.isfinite(value) or not 0<=value<=10000:
        raise ValueError("Invalid Azure observation.")
    try:
        data=json.loads(detail,object_pairs_hook=_unique)
        if not isinstance(data,dict) or set(data) not in ({"resource_state","provider_reported_ts"},{"resource_state","provider_reported_ts","epoch"}) or STATES.get(data["resource_state"])!=status:
            raise ValueError
        if "epoch" in data and (not isinstance(data['epoch'],str) or not re.fullmatch(r'[0-9a-f]{64}',data['epoch'])):
            raise ValueError
        stamp=data["provider_reported_ts"]
        observed=result.get("observed_at",time.time() if now is None else now)
        if type(stamp) not in (int,float) or not math.isfinite(stamp) or not -5<=observed-stamp<=600:
            raise ValueError
        if detail!=json.dumps(data,sort_keys=True,separators=(",",":"),allow_nan=False):
            raise ValueError
    except (ValueError,TypeError,KeyError,RecursionError,OverflowError):
        raise ValueError("Invalid Azure evidence.") from None
    return {"latency_ms":value,"resource_state":data["resource_state"],"provider_age_seconds":max(0,math.ceil(observed-stamp))}

def collect(job):
    ident=identity(job.get("expected"))
    if not ident or job.get("target")!=target_for(ident):
        raise ValueError("Invalid Azure job.")
    target=job["target"]
    conn=None
    epoch=None
    try:
        profile=vault_profile(job.get("host"),job["expected"])
        if profile:
            from .cloud_read_adapter import ENV, _credential_value, _microsoft_token, identity as cloud_identity
            raw=os.environ.pop(ENV,'')
            if len(raw)>16384:
                return unknown(target,"AUTH_FAILED")
            try:
                material=json.loads(raw,object_pairs_hook=_unique)
                if not isinstance(material,dict) or set(material)!={'profile','credential','epoch'} or material['profile']!=profile or not isinstance(material['epoch'],str) or not re.fullmatch(r'[0-9a-f]{64}',material['epoch']):
                    raise ValueError
                creds=_credential_value(cloud_identity(profile),material['credential'])
            except (ValueError,TypeError,KeyError,RecursionError):
                return unknown(target,"AUTH_FAILED")
            token=_microsoft_token(cloud_identity(profile),creds)
            epoch=material['epoch']
        else:
            token=_credential(job.get("host"),job["expected"])
        if token is None:
            return unknown(target,"AUTH_FAILED")
        start=time.monotonic()
        conn=http.client.HTTPSConnection(HOST,443,timeout=3,context=ssl.create_default_context())
        conn.request("GET",ident[1]+SUFFIX+"?api-version="+API_VERSION,headers={"Accept":"application/json","Authorization":"Bearer "+token})
        response=conn.getresponse()
        if response.status!=200 or response.getheader("Content-Type","").split(";")[0].strip().lower()!="application/json":
            row=unknown(target,http_reason(response.status))
            if response.status==429:
                delay=retry_after_seconds(response.getheader('Retry-After',''),time.time())
                if delay is not None:
                    row['retry_after_seconds']=delay
            return row
        body=response.read(MAX_BODY+1)
        elapsed=(time.monotonic()-start)*1000
        if len(body)>MAX_BODY or not 0<=elapsed<=10000:
            return unknown(target,"RESPONSE_INVALID")
        data=json.loads(body,object_pairs_hook=_unique)
        if not isinstance(data,dict) or not isinstance(data.get("id"),str) or data["id"].lower()!=(ident[1]+SUFFIX).lower():
            return unknown(target,"IDENTITY_MISMATCH")
        props=data["properties"]
        state=props["availabilityState"]
        if state not in STATES:
            return unknown(target,"RESPONSE_INVALID")
        stamp=_provider_time(props["reportedTime"])
        if time.time()-stamp>600:
            return unknown(target,"SAMPLE_STALE")
        evidence={"resource_state":state,"provider_reported_ts":stamp}
        if epoch is not None:
            evidence['epoch']=epoch
        row={"kind":KIND,"target":target,"status":STATES[state],"value":round(elapsed,3),"detail":json.dumps(evidence,sort_keys=True,separators=(",",":"),allow_nan=False)}
        validate(row,job["expected"])
        return row
    except (OSError,ValueError,TypeError,AttributeError,KeyError,RecursionError,OverflowError,http.client.HTTPException) as exc:
        row=unknown(target,exception_code(exc))
        from .cloud_read_adapter import ProviderThrottle
        if isinstance(exc,ProviderThrottle) and exc.delay is not None:
            row['retry_after_seconds']=exc.delay
        return row
    finally:
        if conn is not None:
            try:
                conn.close()
            except OSError:
                pass

def require_current_scope(manager,dev,result,*,now=None):
    """Current API observation may not close a hold using an old provider report."""
    if result.get("status")=="unknown":
        return
    from .stop_checks import presentation,sensor_job
    observed=result["observed_at"]
    data=json.loads(result["detail"])
    expected=configured(dev).get((KIND,result['target']))
    profile=vault_profile(dev['host'],expected)
    if profile:
        from .cloud_read_adapter import credential
        _,epoch=credential(manager,dev['host'],profile)
        if data.get('epoch')!=epoch:
            raise ValueError('Legacy Azure credential authority changed')
    elif 'epoch' in data:
        raise ValueError('Legacy Azure credential authority changed')
    job=sensor_job(manager,dev,"cloud.azure_resource_health",result["target"])
    if (not job or observed<max(dev["created"],dev["updated"]) or
            presentation(manager,dev["name"],observed,now,key=job["key"]) or
            presentation(manager,dev["name"],data["provider_reported_ts"],now,key=job["key"])):
        raise ValueError("Azure evidence predates current acquisition or recovery.")

def reserve(manager,job,*,scheduled=False,enqueue_manual=False):
    """Same durable queue and budgets as cloud-read; optional exact Vault proof."""
    from .cloud_read_adapter import reserve_ordered, credential, waiter_revision, waiter_identity, VaultWait, ManualIntentGone
    from .storage_transactions import write_transaction
    from .site_collectors import assigned_devices
    from .stop_checks import active
    from .monitor_schedule import jobs_for
    from contextlib import ExitStack
    conn=manager.db.conn
    from .service_channels import adapter_backend_allowed
    if not adapter_backend_allowed(manager,KIND):
        raise ValueError('Azure Health is not available on this storage backend')
    profile=vault_profile(job['host'],job['expected'])
    material=revision=None
    with conn.lock, ExitStack() as stack:
        if profile:
            if not manager.vault.exists():
                raise ValueError('Azure Vault unavailable')
            if not manager.vault_ready():
                raise VaultWait('Azure Vault locked; no check executed',time.time()+15)
            try:
                stack.enter_context(manager.vault.guard())
            except (RuntimeError,OSError):
                raise VaultWait('Azure Vault unavailable; no check executed',time.time()+15) from None
        stack.enter_context(write_transaction(conn))
        dev=manager.inv.get(job['device'])
        if (not dev or not dev['enabled'] or dev['host']!=job['host'] or job['kind']!=KIND
                or configured(dev).get((KIND,job['target']))!=job['expected']
                or job['device'] in assigned_devices(manager) or active(manager,job['device'],key=job['key'])
                or not any(all(job.get(k)==v for k,v in saved.items()) for saved in jobs_for(dev)) or not admitted(job['host'],job['expected'])):
            raise ValueError('Azure Health job no longer admitted')
        if profile!=vault_profile(job['host'],job['expected']):
            raise ValueError('Azure binding changed')
        now=time.time(); job_id=waiter_identity(job,dev)
        own=conn.execute('SELECT seq,manual_requested,credential_revision,expires_ts,buckets FROM cloud_budget_waiters WHERE job_id=?',(job_id,)).fetchone()
        if job.get('manual_intent') and (job['manual_intent']!=job_id or not own or not own['manual_requested'] or own['seq']!=job.get('manual_seq') or own['expires_ts']<=now):
            raise ManualIntentGone('Manual Azure request no longer queued')
        if own and own['expires_ts']<=now:
            conn.execute('DELETE FROM cloud_budget_waiters WHERE seq=?',(own['seq'],));own=None
        if profile:
            secret,epoch=credential(manager,job['host'],profile)
            revision=waiter_revision(epoch)
            material=json.dumps({'profile':profile,'credential':secret,'epoch':epoch},separators=(',',':'))
        keys=budget_keys(job['host'],job['expected'])
        if own and (own['credential_revision']!=revision or own['buckets']!=json.dumps(sorted(keys))):
            conn.execute('DELETE FROM cloud_budget_waiters WHERE seq=?',(own['seq'],))
            blocked=ManualIntentGone('Queued Azure credential authority changed')
        else:
            blocked=reserve_ordered(conn,keys,now,job,dev,scheduled=scheduled,enqueue_manual=enqueue_manual,credential_revision=revision)
    if blocked is not None:
        raise blocked
    return material

def manual(manager,dev):
    from .monitor_schedule import CheckProcess,jobs_for,worker_job
    rows=[]
    for job in jobs_for(dev):
        if job["kind"]!=KIND:
            continue
        process=None
        complete=False
        try:
            material=reserve(manager,job,enqueue_manual=True)
            seconds=15 if material is not None else 10
            process=CheckProcess(worker_job(manager,dict(job,hard_deadline=seconds),"*"),**({'cloud_material':material} if material is not None else {}))
            deadline=time.monotonic()+seconds+1
            while not process.done() and time.monotonic()<deadline:
                time.sleep(.02)
            if not process.done() or process.expired:
                raise TimeoutError("Azure worker deadline")
            result=process.result()
            if len(result)!=1:
                raise ValueError("Azure worker result count")
            validate(result[0],job["expected"])
            rows.extend(result)
            complete=True
        except (OSError,ValueError,TimeoutError) as exc:
            from .cloud_read_adapter import BudgetExhausted, ManualIntentGone
            if isinstance(exc, BudgetExhausted):
                from .monitor_diagnostics import deferred_quota
                rows.append(deferred_quota(job,exc.retry_at,code=getattr(exc,'reason_code','DEFERRED_QUOTA')))
            elif isinstance(exc,ManualIntentGone):
                from .monitor_diagnostics import deferred_quota
                rows.append(deferred_quota(job,None,code='DEFERRED_AUTHORITY'))
            else:
                rows.append(unknown(job["target"],exception_code(exc)))
        finally:
            if process is not None and not complete:
                process.stop()
    return rows
