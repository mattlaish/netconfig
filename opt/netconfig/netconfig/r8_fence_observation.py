"""Independent custodian's *reported* BMC power observation, never a fence.

The separately enrolled BMC/host association, read-only USER account, management
ACL, custodian independence, trusted clocks and prohibition of repower are external
prerequisites. No command to power on/off, fence, edit CIB or admit writers.
"""
import argparse
import fcntl
import hashlib
import ipaddress
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time

from . import r8_custody as custody, r8_publish as pub, r8_ocf as ocf, r8_transfer as transfer
from .trusted_https import strict_json

# Linux memfd seal ABI (<linux/fcntl.h>). Some Python builds do not export these
# names even though the kernel supports them; the values are fixed kernel ABI.
F_ADD_SEALS = getattr(fcntl, "F_ADD_SEALS", 1024 + 9)
F_GET_SEALS = getattr(fcntl, "F_GET_SEALS", 1024 + 10)
F_SEAL_SEAL = getattr(fcntl, "F_SEAL_SEAL", 0x0001)
F_SEAL_SHRINK = getattr(fcntl, "F_SEAL_SHRINK", 0x0002)
F_SEAL_GROW = getattr(fcntl, "F_SEAL_GROW", 0x0004)
F_SEAL_WRITE = getattr(fcntl, "F_SEAL_WRITE", 0x0008)

KIND = 'netconfig.r8.bmc-off-observation/v1'
PLAN = 'bmc-observation-plan.json'
CONNECTION = 'bmc-custody-config.json'
PASSWORD = 'bmc-read-password'
IPMITOOL = '/usr/bin/ipmitool'
MAX_AGE = 300  # bounded approval window, not sustained exclusion
MAX_SAMPLE_SECONDS = 60
TARGET_FIELDS = {'owner','boot_id','database_identity','storage_identity','recovery_plan_sha256',
                 'writer_exclusion_sha256','rejoin_approval_sha256'}
FIELDS = {'schema','checkpoint','retired_owner','retired_boot_id','authority_id','custodian_node',
          'custodian_boot_id','bmc_ipv4','bmc_user','target'}
FLAGS = transfer.FALSE_AUTHORITY | {'all_writer_exclusion':False}
HOST = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,127}')
USER = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,15}')


def _matches(pattern, value):
    return isinstance(value,str) and pattern.fullmatch(value) is not None


def plan(raw, confirm):
    if not _matches(custody.HEX,confirm) or hashlib.sha256(raw).hexdigest()!=confirm:
        raise ValueError('Exact independently approved BMC observation plan required')
    p=strict_json(raw)
    if (not isinstance(p,dict) or set(p)!=FIELDS or type(p['schema']) is not int or p['schema']!=1
            or pub.canonical(p)!=raw or not all(_matches(HOST,p[k]) for k in ('retired_owner','custodian_node'))
            or not _matches(custody.NAME,p['authority_id'])
            or not all(_matches(custody.BOOT,p[k]) for k in ('retired_boot_id','custodian_boot_id'))
            or not _matches(USER,p['bmc_user'])):
        raise ValueError('Invalid observation plan')
    high=custody.checkpoint(p['checkpoint'])
    if high!=p['checkpoint']:
        raise ValueError('Noncanonical checkpoint types')
    target=p['target']
    if (not isinstance(target,dict) or set(target)!=TARGET_FIELDS or not _matches(HOST,target['owner'])
            or not _matches(custody.BOOT,target['boot_id'])
            or not all(_matches(custody.HEX,target[k]) for k in TARGET_FIELDS-{'owner','boot_id'})
            or len({p['retired_owner'],p['custodian_node'],target['owner']})!=3
            or len({p['retired_boot_id'],p['custodian_boot_id'],target['boot_id']})!=3):
        raise ValueError('Expected distinct retired, replacement and independent custodian identities')
    if not isinstance(p['bmc_ipv4'],str):
        raise ValueError('Exact enrolled BMC address required')
    ip=ipaddress.IPv4Address(p['bmc_ipv4'])
    if (str(ip)!=p['bmc_ipv4'] or ip.is_loopback or ip.is_link_local or ip.is_multicast
            or ip.is_unspecified or ip.is_reserved or int(ip)>>24==0):
        raise ValueError('Expected enrolled unicast BMC IPv4 address')
    return p


def connection(raw):
    c=strict_json(raw)
    if not isinstance(c,dict) or set(c)!={'host','port','pin','ca','cert','key'} or pub.canonical(c)!=raw:
        raise ValueError('Exact read-only custody connection required')
    # Reuse the existing TLS config parser, without pretending to be an owner.
    ocf.config(pub.canonical(c|{'owner':'custodian-reader','database_identity':'0'*64,
                               'storage_identity':'0'*64,'recovery_plan_sha256':'0'*64}))
    ocf.check_tls_files(c)
    return c


def local_identity(p):
    if (os.uname().nodename!=p['custodian_node']
            or Path('/proc/sys/kernel/random/boot_id').read_text().strip()!=p['custodian_boot_id']):
        raise ValueError('Independent custodian identity differs from approved plan')


def checked_prior(read,p):
    # Initial enrollment may not have an audit entry (legacy first epoch); require
    # exact protected current record and mod revision. No new authority minted.
    prior=custody.decode_range(read(custody.KEY),p['checkpoint'])
    rec=prior['record']
    if (rec['authority_id']!=p['authority_id'] or rec['owner']!=p['retired_owner']
            or rec['boot_id']!=p['retired_boot_id'] or prior['mod_revision']!=p['checkpoint']['min_revision']):
        raise ValueError('Current committed owner differs from approved retirement')
    return prior


def password_bytes(fd):
    raw=pub.read_file(fd,PASSWORD,21)
    # IPMI v2 passwords are at most 20 bytes. No NUL/newlines or truncation.
    if not re.fullmatch(rb'[!-~]{1,20}\n?',raw):
        raise ValueError('Invalid restricted BMC credential file')
    return raw.rstrip(b'\n')+b'\n'


def sample_power(p,password):
    """Fixed status-only RMCP+ operation. Secret is not in argv or environment."""
    # Linux memfd keeps the password out of the persistent filesystem/command
    # line and seals the exact bytes for the trusted child. No password logging.
    fd=os.memfd_create('netconfig-bmc-credential',os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING)
    try:
        if os.write(fd,password)!=len(password):
            raise OSError('Credential write incomplete')
        os.lseek(fd,0,os.SEEK_SET)
        fcntl.fcntl(fd,F_ADD_SEALS,F_SEAL_WRITE|F_SEAL_SHRINK|F_SEAL_GROW|F_SEAL_SEAL)
        result=subprocess.run([IPMITOOL,'-I','lanplus','-C','17','-L','USER','-H',p['bmc_ipv4'],
                               '-p','623','-U',p['bmc_user'],'-f',f'/proc/self/fd/{fd}',
                               '-N','2','-R','1','chassis','power','status'],
                              env={'PATH':'/usr/bin:/usr/sbin','LANG':'C','LC_ALL':'C'},
                              stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                              pass_fds=(fd,),timeout=10,check=True)
        if result.stdout!=b'Chassis Power is off\n' or result.stderr:
            raise ValueError('BMC did not report an unambiguous off observation')
        return 'off'
    finally:
        os.close(fd)


def observe(state,confirm,*,confirm_execution=None):
    """Acquire two bounded reported off samples before successor publication.

    The output is immutable exact bytes intended for fencing-evidence.bin. The
    operator separately approves the resulting successor digest. No claims of
    physical fencing or all-writer exclusion follow from this observation.
    """
    if not Path(state).is_absolute():
        raise ValueError('Absolute independently protected custodian directory required')
    with pub.locked_state(state) as fd:
        if any(pub.exists(fd,n) for n in (pub.PENDING,pub.NEXT,transfer.STAGED,'fencing-evidence.bin')):
            raise ValueError('Unresolved custody or existing evidence; no overwrite')
        p=plan(pub.read_file(fd,PLAN),confirm)
        if custody.checkpoint(strict_json(pub.read_file(fd,pub.CHECKPOINT)))!=p['checkpoint']:
            raise ValueError('Local protected checkpoint differs')
        for name in ('recovery-plan.bin','writer-exclusion.bin','rejoin-approval.bin'):
            if hashlib.sha256(pub.read_file(fd,name,1024*1024)).hexdigest()!=p['target'][pub.EVIDENCE[name]]:
                raise ValueError('Approved successor evidence input differs')
        execution=None
        from . import r8_cluster_fence as cluster_fence
        if confirm_execution is not None or pub.exists(fd,cluster_fence.IMPORTED):
            from .r8_precommit import protected_publication_state
            protected_publication_state(fd,state)
            raw=pub.read_file(fd,cluster_fence.IMPORTED,16384)
            if hashlib.sha256(raw).hexdigest()!=confirm_execution:
                raise ValueError('Exact independently transferred execution receipt required')
            execution=strict_json(raw)
            if pub.canonical(execution)!=raw:
                raise ValueError('Noncanonical cluster execution receipt')
            cluster_fence.validate_execution(execution,p,confirm)
            if execution['observed_ns']>time.time_ns():
                raise ValueError('Execution receipt from future')
        cfg=connection(pub.read_file(fd,CONNECTION)); secret=password_bytes(fd)
        _,read=pub.transport(**cfg)
        local_identity(p)
        start=time.monotonic_ns(); prior=checked_prior(read,p)
        observations=[]
        for _ in range(2):
            value=sample_power(p,secret)
            if value!='off':
                raise ValueError('BMC power status is not off')
            observations.append({'power':'off','utc_ns':time.time_ns()})
            again=checked_prior(read,p)
            if (again['record']!=prior['record'] or again['mod_revision']!=prior['mod_revision']
                    or again['revision']<prior['revision']):
                raise ValueError('Custody changed during BMC observation')
            prior=again
        local_identity(p)
        elapsed=time.monotonic_ns()-start
        if (not 0<=elapsed<=MAX_SAMPLE_SECONDS*10**9
                or observations[1]['utc_ns']<observations[0]['utc_ns']
                or observations[1]['utc_ns']-observations[0]['utc_ns']>MAX_SAMPLE_SECONDS*10**9):
            raise ValueError('Observation interval invalid')
        receipt={'kind':KIND,'plan':p,'plan_sha256':confirm,'observations':observations,
                 'elapsed_ns':elapsed,'state':'bmc_reported_off_twice',**FLAGS}
        if execution is not None:
            if execution['observed_ns']>observations[0]['utc_ns']:
                raise ValueError('BMC samples precede cluster execution receipt')
            receipt['cluster_execution']=execution
        # Bind exact bytes to the existing publication evidence contract; never
        # manufacture or overwrite the successor or other evidence inputs.
        pub.create(fd,'fencing-evidence.bin',receipt)
        return receipt


def is_observation(raw):
    """Recognize the reserved typed record; other bytes retain legacy semantics."""
    try:
        value=strict_json(raw)
    except (ValueError, UnicodeError, RecursionError):
        return False
    return isinstance(value,dict) and value.get("kind")==KIND


def validate_for_publication(raw,prior,successor,*,now_ns=None):
    """Explicit opt-in publication of typed evidence; no automatic BMC command."""
    if not isinstance(raw,bytes) or not 1<=len(raw)<=16384:
        raise ValueError('Typed BMC receipt outside budget')
    value=strict_json(raw)
    fields={'kind','plan','plan_sha256','observations','elapsed_ns','state',*FLAGS}
    if (not isinstance(value,dict) or set(value) not in (fields,fields|{'cluster_execution'}) or pub.canonical(value)!=raw
            or value['kind']!=KIND or value['state']!='bmc_reported_off_twice'
            or any(value[k] is not False for k in FLAGS)):
        raise ValueError('Exact BMC observation receipt required')
    p=plan(pub.canonical(value['plan']),value['plan_sha256'])
    rec=prior['record']; high=p['checkpoint']
    if (str(high['cluster_id'])!=prior['cluster_id'] or high['min_revision']!=prior['mod_revision']
            or high['epoch']!=rec['epoch'] or high['record_sha256']!=custody.digest(rec)
            or p['authority_id']!=rec['authority_id'] or p['retired_owner']!=rec['owner']
            or p['retired_boot_id']!=rec['boot_id'] or successor['authority_id']!=rec['authority_id']
            or successor['previous_epoch']!=rec['epoch'] or successor['epoch']!=rec['epoch']+1
            or any(successor[k]!=p['target'][k] for k in TARGET_FIELDS)
            or successor['fencing_evidence_sha256']!=hashlib.sha256(raw).hexdigest()):
        raise ValueError('BMC receipt not bound to exact predecessor and successor')
    obs=value['observations']
    if (not isinstance(obs,list) or len(obs)!=2 or any(not isinstance(s,dict) or set(s)!={'power','utc_ns'}
            or s['power']!='off' or type(s['utc_ns']) is not int for s in obs)
            or type(value['elapsed_ns']) is not int or not 0<=value['elapsed_ns']<=MAX_SAMPLE_SECONDS*10**9):
        raise ValueError('Invalid BMC samples')
    now=time.time_ns() if now_ns is None else now_ns
    if not 0<obs[0]['utc_ns']<=obs[1]['utc_ns']<=now or now-obs[0]['utc_ns']>MAX_AGE*10**9 or obs[1]['utc_ns']-obs[0]['utc_ns']>MAX_SAMPLE_SECONDS*10**9:
        raise ValueError('Stale or inconsistent BMC observation interval')
    if 'cluster_execution' in value:
        from .r8_cluster_fence import validate_execution
        execution=validate_execution(value['cluster_execution'],p,value['plan_sha256'])
        if execution['observed_ns']>obs[0]['utc_ns']:
            raise ValueError('BMC samples precede cluster execution receipt')
    # Only a sampled device report, no proof of continuing power exclusion.
    return True


def main(argv=None):
    parser=argparse.ArgumentParser(description='Independent read-only BMC status observation; never fence or admit')
    parser.add_argument('--state',required=True); parser.add_argument('--confirm-plan-sha256',required=True)
    parser.add_argument('--confirm-execution-sha256')
    args=parser.parse_args(argv)
    def deadline(*_):
        raise TimeoutError('BMC observation deadline')
    signal.signal(signal.SIGALRM,deadline); signal.alarm(MAX_SAMPLE_SECONDS)
    try:
        receipt=observe(args.state,args.confirm_plan_sha256,confirm_execution=args.confirm_execution_sha256)
        print(pub.canonical({'state':receipt['state'],'evidence_sha256':hashlib.sha256(pub.canonical(receipt)).hexdigest(),**FLAGS}).decode('ascii'))
        return 0
    except Exception:
        print(pub.canonical({'state':'HOLD','reason':'BMC observation incomplete or uncertain; no fencing action',**FLAGS}).decode('ascii'))
        return 2
    finally:
        signal.alarm(0)


if __name__=='__main__':
    sys.exit(main())
