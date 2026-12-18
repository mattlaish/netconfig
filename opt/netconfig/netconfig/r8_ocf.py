"""Pacemaker OCF resource for *custody readiness only*.

No direct services, fencing, CIB edits, storage operations or writer enablement.
Optional storage startup profile interlocks its existing readiness resource.
External platform custodian provisions two separate private directories:
checkpoint/config outside restore scope, and per-resource volatile run state.
The existing Manager external-profile refusal remains in force.
"""
import hashlib
import os
from pathlib import Path
import signal
import ssl
import stat
import sys

from . import r8_custody as custody, r8_publish as pub, r8_transfer as transfer
from .icmp import target_host
from .trusted_https import strict_json

MARKER = 'custody-ready.json'
CONFIG = 'ocf-config.json'
OK, ERROR, INVALID, UNIMPLEMENTED, PERMISSION, NOT_RUNNING = 0, 1, 2, 3, 4, 7
FIELDS = {'host','port','pin','ca','cert','key','owner','database_identity','storage_identity','recovery_plan_sha256'}
META = '''<?xml version="1.0"?>
<!DOCTYPE resource-agent SYSTEM "ra-api-1.dtd">
<resource-agent name="custody-ready" version="1.0">
 <version>1.0</version>
 <longdesc lang="en">Checks external NetConfig custody and optional held storage startup interlock. Not a writer admission or fencing resource. Requires separately provisioned protected state and volatile instance directories. Do not use to activate NetConfig.</longdesc>
 <shortdesc lang="en">NetConfig external custody readiness</shortdesc>
 <parameters>
  <parameter name="state_dir" required="1" unique="0"><longdesc lang="en">Protected external checkpoint and ocf-config.json directory, outside restore scope.</longdesc><shortdesc lang="en">Custody state directory</shortdesc><content type="string"/></parameter>
  <parameter name="runtime_dir" required="1" unique="1"><longdesc lang="en">Private per-instance volatile directory, distinct from state_dir.</longdesc><shortdesc lang="en">Volatile resource directory</shortdesc><content type="string"/></parameter>
  <parameter name="storage_start_required" required="0" unique="0"><longdesc lang="en">Require the protected one-shot held startup plan and current exclusion window.</longdesc><shortdesc lang="en">Held startup interlock</shortdesc><content type="string" default="0"/></parameter>
 </parameters>
 <actions><action name="start" timeout="25s"/><action name="stop" timeout="20s"/><action name="monitor" timeout="25s" interval="30s"/><action name="validate-all" timeout="20s"/><action name="meta-data" timeout="5s"/></actions>
</resource-agent>'''


def config(raw):
    value = strict_json(raw)
    if (not isinstance(value, dict) or set(value) != FIELDS
            or not isinstance(value['host'], str) or target_host(value['host']) != value['host'] or '%' in value['host']
            or type(value['port']) is not int or not 1 <= value['port'] <= 65535
            or not all(isinstance(value[k], str) and custody.HEX.fullmatch(value[k]) for k in ('pin','database_identity','storage_identity','recovery_plan_sha256'))
            or not isinstance(value['owner'], str) or not custody.NAME.fullmatch(value['owner'])
            or not all(isinstance(value[k], str) and Path(value[k]).is_absolute() and '\x00' not in value[k] for k in ('ca','cert','key'))):
        raise ValueError('Invalid custody resource configuration')
    return value


def check_tls_files(cfg, *, parse=False):
    # Paths and all ancestor directories are provisioned by trusted root.
    # Check final objects before handing them to OpenSSL. Private keys must
    # not be accessible to other users; no automatic credential enrollment.
    for name in ('ca','cert','key'):
        info = os.stat(cfg[name], follow_symlinks=False)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1
                or info.st_mode & (0o077 if name == 'key' else 0o022)):
            raise ValueError('Unsafe custody TLS file')
    if parse:
        context = ssl.create_default_context(cafile=cfg['ca'])
        context.load_cert_chain(cfg['cert'], cfg['key'])


def expected_marker(fd, *, verify):
    if any(pub.exists(fd, name) for name in (pub.PENDING, pub.NEXT, transfer.STAGED)):
        raise ValueError('Unresolved custody state')
    raw = pub.read_file(fd, CONFIG)
    cfg = config(raw)
    high = custody.checkpoint(strict_json(pub.read_file(fd, pub.CHECKPOINT)))
    check_tls_files(cfg, parse=not verify)
    if not verify:
        return None
    _, read = pub.transport(**{k: cfg[k] for k in ('host','port','pin','ca','cert','key')})
    observed = transfer.verify_remote(read, high)
    boot_id = Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    result = custody.inspect(observed, boot_id=boot_id, **{k: cfg[k] for k in ('owner','database_identity','storage_identity','recovery_plan_sha256')})
    if result['state'] != 'custody_matches_expected_target':
        raise ValueError('Local target is not committed owner/boot/plan')
    return dict(schema=1, boot_id=boot_id, checkpoint=high, config_sha256=hashlib.sha256(raw).hexdigest(), **transfer.FALSE_AUTHORITY)


def action(name, state_dir, runtime_dir, storage_start_required="0"):
    if storage_start_required not in ('0','1'):
        return INVALID
    if name not in ('start','stop','monitor','validate-all'):
        return UNIMPLEMENTED
    if os.geteuid() != 0:
        return PERMISSION
    if not runtime_dir or not Path(runtime_dir).is_absolute():
        return INVALID
    try:
        with pub.locked_state(runtime_dir) as fd:
            present = pub.exists(fd, MARKER)
            if name == 'stop':
                if present:
                    os.unlink(MARKER, dir_fd=fd)
                os.fsync(fd)
                return OK
            if name == 'monitor' and not present:
                return NOT_RUNNING
            if not state_dir or not Path(state_dir).is_absolute() or os.path.samefile(state_dir, runtime_dir):
                return INVALID
            # Hold the same checkpoint lock used by import through marker
            # creation/comparison. Do not publish a stale local observation
            # while a cooperating transfer advances the protected checkpoint.
            with pub.locked_state(state_dir) as state_fd:
                expected = expected_marker(state_fd, verify=name != 'validate-all')
                from . import r8_storage_start as startup
                if name == 'validate-all':
                    if storage_start_required=='1' and not pub.exists(state_fd,startup.PLAN):
                        return ERROR
                    return OK
                startup.guard(state_fd, state_dir, expected, required=storage_start_required=='1')
                if present:
                    if strict_json(pub.read_file(fd, MARKER)) != expected:
                        return ERROR  # no silent replacement of a stale running marker
                elif name == 'start':
                    pub.create(fd, MARKER, expected)
                else:
                    return NOT_RUNNING
                return OK
    except Exception:
        return ERROR


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        return INVALID
    if args[0] == 'meta-data':
        print(META)
        return OK
    # Pacemaker has its own action timeouts; bound this executable's network
    # and filesystem wait as well. A killed action is not a success receipt.
    def timed_out(_signum, _frame):
        raise TimeoutError('Custody resource deadline')
    signal.signal(signal.SIGALRM, timed_out)
    signal.alarm(18)
    try:
        return action(args[0], os.environ.get('OCF_RESKEY_state_dir'), os.environ.get('OCF_RESKEY_runtime_dir'),
                      os.environ.get('OCF_RESKEY_storage_start_required','0'))
    finally:
        signal.alarm(0)


if __name__ == '__main__':
    sys.exit(main())
