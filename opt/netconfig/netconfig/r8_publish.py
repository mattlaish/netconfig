"""External custodian ONLY: advance an already enrolled R8 committed epoch.

No genesis, automatic repair, failover, fencing, rejoin or writer activation. Run on the
independently protected custodian, with its separate mTLS write identity, never
on a NetConfig writer. Root/custodian and external evidence verification are
trusted. Hash binding is not a substitute for physical verification.
"""
import argparse
import base64
import fcntl
import hashlib
import json
import os
import stat
import sys
from contextlib import contextmanager
from . import r8_custody as custody
from .icmp import target_host
from .trusted_https import post, strict_json

CHECKPOINT = 'checkpoint.json'
PENDING = 'publication.pending.json'
NEXT = 'checkpoint.next.json'
AUDIT_PREFIX = '/netconfig/custody/v1/audit/'
EVIDENCE = {
    'recovery-plan.bin': 'recovery_plan_sha256',
    'fencing-evidence.bin': 'fencing_evidence_sha256',
    'writer-exclusion.bin': 'writer_exclusion_sha256',
    'rejoin-approval.bin': 'rejoin_approval_sha256',
}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False).encode('ascii')


def b64(value):
    return base64.b64encode(value).decode('ascii')


def audit_key(epoch):
    return AUDIT_PREFIX + str(custody.integer(epoch, 1))


@contextmanager
def locked_state(path):
    # The root-owned directory must be independently provisioned and located
    # outside all product backups. A local path cannot prove that independence.
    if os.geteuid() != 0:
        raise ValueError('Custodian root required')
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        st = os.fstat(fd)
        if st.st_uid != 0 or stat.S_IMODE(st.st_mode) != 0o700:
            raise ValueError('Expected private custodian directory (0700)')
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield fd
    finally:
        os.close(fd)


def read_file(fd, name, limit=8192, *, sync=False):
    f = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC, dir_fd=fd)
    try:
        st = os.fstat(f)
        if not stat.S_ISREG(st.st_mode) or st.st_uid != 0 or st.st_nlink != 1 or st.st_mode & 0o077 or not 1 <= st.st_size <= limit:
            raise ValueError('Unsafe custodian input')
        # A single bounded immutable input observation; trusted custodian must
        # exclude non-cooperating edits. Check size and metadata again.
        with os.fdopen(os.dup(f), 'rb') as stream:
            data = stream.read(limit + 1)
        after = os.fstat(f)
        if len(data) != st.st_size or (after.st_size, after.st_mtime_ns, after.st_ctime_ns) != (st.st_size, st.st_mtime_ns, st.st_ctime_ns):
            raise ValueError('Custodian input changed')
        if sync:
            os.fsync(f)
        return data
    finally:
        os.close(f)


def exists(fd, name):
    try:
        os.stat(name, dir_fd=fd, follow_symlinks=False)
        return True
    except FileNotFoundError:
        return False


def create(fd, name, value):
    # No overwrite, even after an interrupted previous attempt. A partial file
    # is intentionally a HOLD marker, not an opportunity for automatic retry.
    f = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600, dir_fd=fd)
    with os.fdopen(f, 'wb') as stream:
        stream.write(canonical(value))
        stream.flush()
        os.fsync(stream.fileno())
    os.fsync(fd)


def compare_payload(prior, raw, successor):
    key = b64(custody.KEY.encode('ascii'))
    audit = b64(audit_key(successor['epoch']).encode('ascii'))
    value = b64(canonical(successor))
    return {
        'compare': [
            {'key': key, 'target': 'MOD', 'result': 'EQUAL', 'mod_revision': str(prior['mod_revision'])},
            {'key': key, 'target': 'VALUE', 'result': 'EQUAL', 'value': raw},
            {'key': audit, 'target': 'VERSION', 'result': 'EQUAL', 'version': '0'},
        ],
        'success': [{'request_put': {'key': key, 'value': value}}, {'request_put': {'key': audit, 'value': value}}],
        'failure': [],
    }


def txn_revision(reply, prior):
    if not isinstance(reply, dict) or reply.get('succeeded') is not True:
        raise ValueError('Custody CAS refused or indeterminate')
    header = reply['header']
    if str(custody.integer(header['cluster_id'], 1, 2**64-1)) != prior['cluster_id']:
        raise ValueError('Custody transaction cluster mismatch')
    rev = custody.integer(header['revision'], prior['revision'] + 1)
    responses = reply['responses']
    if not isinstance(responses, list) or len(responses) != 2:
        raise ValueError('Incomplete custody transaction response')
    for result in responses:
        if set(result) != {'response_put'} or custody.integer(result['response_put']['header']['revision'], 1) != rev:
            raise ValueError('Invalid custody put receipt')
    return rev


def validate_audit(reply, successor, highwater):
    header = reply['header']
    rev = highwater['min_revision']
    if (custody.integer(header['cluster_id'], 1, 2**64-1) != highwater['cluster_id']
            or custody.integer(header['revision'], rev) < rev or reply.get('more', False) is not False
            or custody.integer(reply['count'], 1, 1) != 1 or len(reply['kvs']) != 1):
        raise ValueError('Audit readback mismatch')
    kv = reply['kvs'][0]
    if (kv['key'] != b64(audit_key(successor['epoch']).encode('ascii'))
            or custody.integer(kv['version'], 1, 1) != 1 or custody.integer(kv.get('lease', 0)) != 0
            or custody.integer(kv['create_revision'], rev, rev) != rev
            or custody.integer(kv['mod_revision'], rev, rev) != rev
            or kv['value'] != b64(canonical(successor))):
        raise ValueError('Audit record changed or missing')


def evidence_check(fd, successor):
    fence_raw = None
    for name, field in EVIDENCE.items():
        raw = read_file(fd, name, 1024*1024)
        if hashlib.sha256(raw).hexdigest() != successor[field]:
            raise ValueError('Custodian evidence digest mismatch')
        if name == 'fencing-evidence.bin':
            fence_raw = raw
    # Once an independent execution receipt is enrolled on the custodian,
    # its exact bytes must be present in the successor-bound BMC evidence.
    from .r8_cluster_fence import IMPORTED
    from .r8_precommit import required_profile
    if required_profile(fd)==2 or exists(fd, IMPORTED):
        execution = read_file(fd, IMPORTED, 16384)
        evidence = strict_json(fence_raw)
        if (not isinstance(evidence, dict) or evidence.get('kind') != 'netconfig.r8.bmc-off-observation/v1'
                or 'cluster_execution' not in evidence or canonical(evidence['cluster_execution']) != execution):
            raise ValueError('Enrolled cluster execution evidence missing or changed')
    return fence_raw


def transport(*, host, port, pin, ca, cert, key):
    if target_host(host) != host or '%' in host or not all(isinstance(x, str) and x for x in (ca, cert, key)):
        raise ValueError('Exact custodian mTLS endpoint required')
    def request(path, payload):
        reply, _ = post(host, port, path, payload, pin=pin, cafile=ca, certfile=cert, keyfile=key, custodian_write=(path=='/v3/kv/txn'))
        return reply
    def read(name):
        return request('/v3/kv/range', {'key': b64(name.encode('ascii')), 'serializable': False, 'limit': '1'})
    return request, read


def finish(fd, intent, highwater, *, reconcile=False):
    receipt = intent | {'committed_checkpoint': highwater, 'state': 'remote_commit_observed',
                        'writer_admission': False, 'fencing_verified': False, 'ha_rejoin_authorized': False}
    receipt_name = 'receipt-' + str(highwater['epoch']) + '.json'
    # In explicit reconciliation, accept only the identical durable receipt
    # and checkpoint staging file. Never overwrite a conflicting record.
    missing = []
    for name, value in ((receipt_name, receipt), (NEXT, highwater)):
        if reconcile and exists(fd, name):
            if strict_json(read_file(fd, name, 16384, sync=True)) != value:
                raise ValueError('Conflicting local publication artifact')
        else:
            missing.append((name, value))
    os.fsync(fd)
    for name, value in missing:
        create(fd, name, value)
    os.replace(NEXT, CHECKPOINT, src_dir_fd=fd, dst_dir_fd=fd)
    os.fsync(fd)
    os.unlink(PENDING, dir_fd=fd)
    os.fsync(fd)
    return receipt | {'state': 'custody_published'}


def publish(*, state, host, port, pin, ca, cert, key, confirm, require_bmc_observation=False, confirm_precommit=None):
    """Publish a custodian-approved successor; never infer writer admission.

    Inputs are independently provisioned by the trusted custodian. Evidence
    files are exact opaque bytes whose semantics must have been verified by
    that custodian, not merely provided by an untrusted application host.
    A failed/uncertain CAS or local commit preserves a durable pending marker;
    no retry, automatic rollback, repair or checkpoint reset is implemented.
    """
    request, read = transport(host=host, port=port, pin=pin, ca=ca, cert=cert, key=key)
    with locked_state(state) as fd:
        if exists(fd, PENDING) or exists(fd, NEXT):
            raise ValueError('Unresolved custody publication: manual external reconciliation required')
        old = custody.checkpoint(strict_json(read_file(fd, CHECKPOINT)))
        successor = custody.record(strict_json(read_file(fd, 'successor.json')))
        if custody.digest(successor) != confirm or successor['previous_epoch'] != old['epoch']:
            raise ValueError('Exact approved successor and prior epoch required')
        receipt_name = 'receipt-' + str(successor['epoch']) + '.json'
        if exists(fd, receipt_name):
            raise ValueError('Successor already recorded; no replay')
        fence_raw = evidence_check(fd, successor)
        observed = read(custody.KEY)
        prior = custody.decode_range(observed, old)
        if successor['authority_id'] != prior['record']['authority_id']:
            raise ValueError('Authority replacement not supported')
        # Recognize the new typed receipt even without the strict option. Legacy
        # opaque custodian evidence remains supported; neither path grants fencing.
        # The explicit option refuses opaque bytes instead of silently treating
        # them as typed evidence. Validate the same bytes whose hash was checked.
        from .r8_fence_observation import is_observation, validate_for_publication
        if require_bmc_observation or is_observation(fence_raw):
            validate_for_publication(fence_raw, prior, successor)
        from .r8_precommit import REQUIRED as PRECOMMIT_REQUIRED, validate_publication, protected_publication_state
        approved = validate_publication(fd, old, successor, confirm_precommit)
        if approved is not None:
            protected_publication_state(fd, state)
            from .r8_transfer import verify_remote
            again = verify_remote(read, old)
            if (again['mod_revision'] != prior['mod_revision'] or again['record'] != prior['record']
                    or again['revision'] < prior['revision']):
                raise ValueError('Predecessor changed before typed publication')
            prior = again
            if exists(fd, PRECOMMIT_REQUIRED):
                validate_for_publication(fence_raw, prior, successor)
        payload = compare_payload(prior, observed['kvs'][0]['value'], successor)
        intent = {'schema': 1, 'prior_checkpoint': old, 'prior_mod_revision': prior['mod_revision'], 'prior_revision': prior['revision'], 'successor': successor}
        if approved is not None:
            intent['precommit_sha256'] = approved
        create(fd, PENDING, intent)
        if approved is not None:
            validate_publication(fd, old, successor, approved)
            if require_bmc_observation or is_observation(fence_raw) or exists(fd, PRECOMMIT_REQUIRED):
                validate_for_publication(fence_raw, prior, successor)
        # No retry even if HTTP response is lost after commit.
        revision = txn_revision(request('/v3/kv/txn', payload), prior)
        highwater = custody.checkpoint({'cluster_id': old['cluster_id'], 'min_revision': revision,
                                         'epoch': successor['epoch'], 'record_sha256': confirm})
        latest = custody.decode_range(read(custody.KEY), highwater)
        if latest['mod_revision'] != revision or latest['record'] != successor:
            raise ValueError('Committed record changed after CAS')
        validate_audit(read(audit_key(successor['epoch'])), successor, highwater)
        return finish(fd, intent, highwater)


def reconcile_committed(*, state, host, port, pin, ca, cert, key, confirm):
    """Explicitly finish local publication after an uncertain response.

    Only a provably committed exact successor and its matching nonleased,
    write-once transaction audit may be accepted. No transaction, rollback,
    skipped epoch, genesis or authority replacement is performed. Custodian
    must separately reconfirm actual fencing/exclusion before admission.
    """
    _, read = transport(host=host, port=port, pin=pin, ca=ca, cert=cert, key=key)
    with locked_state(state) as fd:
        intent = strict_json(read_file(fd, PENDING, 16384))
        if not isinstance(intent, dict) or set(intent) not in ({'schema','prior_checkpoint','prior_mod_revision','prior_revision','successor'}, {'schema','prior_checkpoint','prior_mod_revision','prior_revision','successor','precommit_sha256'}) or type(intent['schema']) is not int or intent['schema'] != 1:
            raise ValueError('Invalid pending publication')
        prior = custody.checkpoint(intent['prior_checkpoint'])
        last = custody.integer(intent['prior_revision'], 1)
        custody.integer(intent['prior_mod_revision'], prior['min_revision'], last)
        successor = custody.record(intent['successor'])
        if successor['previous_epoch'] != prior['epoch'] or custody.digest(successor) != confirm:
            raise ValueError('Exact pending successor approval required')
        if custody.record(strict_json(read_file(fd, 'successor.json'))) != successor:
            raise ValueError('Pending successor input changed')
        evidence_check(fd, successor)
        if 'precommit_sha256' in intent:
            from .r8_precommit import validate_publication, protected_publication_state
            protected_publication_state(fd, state)
            if (not isinstance(intent['precommit_sha256'],str) or not custody.HEX.fullmatch(intent['precommit_sha256'])
                    or validate_publication(fd, prior, successor, intent['precommit_sha256'], fresh=False) != intent['precommit_sha256']):
                raise ValueError('Pending precommit receipt binding differs')
        local = custody.checkpoint(strict_json(read_file(fd, CHECKPOINT)))
        observed = read(custody.KEY)
        # Do not trust a high-water derived solely from a live range. It is
        # accepted only when bound to the protected pending intent, exact
        # successor, same cluster, and atomic audit with the same revision.
        rev = custody.integer(observed['kvs'][0]['mod_revision'], last+1)
        highwater = custody.checkpoint({'cluster_id':prior['cluster_id'],'min_revision':rev,
                                       'epoch':successor['epoch'],'record_sha256':confirm})
        latest = custody.decode_range(observed, highwater)
        if latest['record'] != successor or local not in (prior, highwater):
            raise ValueError('Pending publication or local high-water mismatch')
        validate_audit(read(audit_key(successor['epoch'])), successor, highwater)
        return finish(fd, intent, highwater, reconcile=True) | {'reconciled':True}


def main(argv=None):
    parser = argparse.ArgumentParser(description='External custodian-only publication; never admits writers or rejoin')
    for flag in ('state', 'host', 'pin', 'ca', 'cert', 'key', 'confirm-record-sha256'):
        parser.add_argument('--'+flag, required=True)
    parser.add_argument('--port', type=int, default=2379)
    parser.add_argument('--reconcile-committed', action='store_true', help='Explicitly finish local commit; no remote writes')
    parser.add_argument('--require-bmc-observation', action='store_true', help='Require exact recent typed BMC observation before publication (not fencing proof)')
    parser.add_argument('--confirm-precommit-sha256', help='Independently approved typed precommit exclusion bundle')
    args = parser.parse_args(argv)
    try:
        if args.reconcile_committed and (args.require_bmc_observation or args.confirm_precommit_sha256 is not None):
            raise ValueError('Reconciliation never revalidates sample freshness or repeats publication')
        operation = reconcile_committed if args.reconcile_committed else publish
        options = {'require_bmc_observation': args.require_bmc_observation, 'confirm_precommit': args.confirm_precommit_sha256} if not args.reconcile_committed else {}
        result = operation(state=args.state, host=args.host, port=args.port, pin=args.pin, ca=args.ca,
                         cert=args.cert, key=args.key, confirm=args.confirm_record_sha256, **options)
        print(json.dumps(result, sort_keys=True))
        return 0
    except Exception:
        print(json.dumps({'state': 'HOLD', 'writer_admission': False, 'fencing_verified': False,
                          'ha_rejoin_authorized': False, 'reason': 'Publication refused or uncertain; no automatic retry or repair'}))
        return 2


if __name__ == '__main__':
    sys.exit(main())
