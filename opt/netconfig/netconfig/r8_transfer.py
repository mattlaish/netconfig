"""Explicit transfer of a published external high-water checkpoint.

Trusted custodian exports exact canonical bytes; an independent approval channel
supplies the digest to an offline/quarantined recipient. The recipient already
has a protected enrolled predecessor. Never bootstrap, skip epochs, mint, write
etcd, grant storage/DB authority or admit writers. Reuses publisher durability.
"""
import argparse
import hashlib
import os
import sys

from . import r8_custody as custody, r8_publish as pub
from .trusted_https import strict_json

STAGED = 'checkpoint.transfer.next.json'
LIMIT = 16384
FALSE_AUTHORITY = dict(writer_admission=False, fencing_verified=False, ha_rejoin_authorized=False)
FIELDS = {'schema', 'prior_checkpoint', 'prior_mod_revision', 'prior_revision', 'successor',
          'committed_checkpoint', 'state', *FALSE_AUTHORITY}


def validate_bundle(bundle):
    if (not isinstance(bundle, dict) or set(bundle) not in (FIELDS, FIELDS | {'precommit_sha256'}) or type(bundle['schema']) is not int
            or bundle['schema'] != 1 or bundle['state'] != 'remote_commit_observed'
            or any(bundle[k] is not False for k in FALSE_AUTHORITY)):
        raise ValueError('Expected completed external publication receipt')
    if 'precommit_sha256' in bundle and (not isinstance(bundle['precommit_sha256'],str) or not custody.HEX.fullmatch(bundle['precommit_sha256'])):
        raise ValueError('Invalid precommit evidence binding')
    prior = custody.checkpoint(bundle['prior_checkpoint'])
    successor = custody.record(bundle['successor'])
    high = custody.checkpoint(bundle['committed_checkpoint'])
    last = custody.integer(bundle['prior_revision'], prior['min_revision'])
    custody.integer(bundle['prior_mod_revision'], prior['min_revision'], last)
    if (high['cluster_id'] != prior['cluster_id'] or high['epoch'] != prior['epoch'] + 1
            or successor['previous_epoch'] != prior['epoch'] or successor['epoch'] != high['epoch']
            or high['min_revision'] <= last or high['record_sha256'] != custody.digest(successor)):
        raise ValueError('Transfer is not the exact committed successor')
    return prior, high, successor


def verify_remote(read, high, successor=None):
    """Require same committed and audit revision; no cached success or writes."""
    observed = custody.decode_range(read(custody.KEY), high)
    if observed['mod_revision'] != high['min_revision'] or (successor is not None and observed['record'] != successor):
        raise ValueError('Published custody changed')
    audit = read(pub.audit_key(high['epoch']))
    pub.validate_audit(audit, observed['record'], high)
    audit_revision = custody.integer(audit['header']['revision'], observed['revision'])
    again = custody.decode_range(read(custody.KEY), high)
    if (again['mod_revision'] != observed['mod_revision'] or again['record'] != observed['record']
            or again['revision'] < audit_revision):
        raise ValueError('Custody changed during verification')
    return again


def export_bundle(*, state, host, port, pin, ca, cert, key):
    _, read = pub.transport(host=host, port=port, pin=pin, ca=ca, cert=cert, key=key)
    with pub.locked_state(state) as fd:
        if any(pub.exists(fd, name) for name in (pub.PENDING, pub.NEXT, STAGED)):
            raise ValueError('Unfinished custody operation')
        high = custody.checkpoint(strict_json(pub.read_file(fd, pub.CHECKPOINT)))
        bundle = strict_json(pub.read_file(fd, 'receipt-'+str(high['epoch'])+'.json', LIMIT))
        _, committed, successor = validate_bundle(bundle)
        if high != committed:
            raise ValueError('Local published checkpoint mismatch')
        verify_remote(read, high, successor)
        return pub.canonical(bundle)


def import_bundle(*, state, host, port, pin, ca, cert, key, confirm):
    """Import transfer.json in provisioned receiver directory (0600, root).

    Only exact next epoch or exact retry of a previously recorded transfer.
    Local staging can be resumed after interruption if identical. No mutation
    before fresh readback. Directory must be outside product restore scope.
    Independent approval of the exact digest is an operational prerequisite,
    not a signature or proof of custody infrastructure independence.
    """
    _, read = pub.transport(host=host, port=port, pin=pin, ca=ca, cert=cert, key=key)
    with pub.locked_state(state) as fd:
        if any(pub.exists(fd, name) for name in (pub.PENDING, pub.NEXT)):
            raise ValueError('Unfinished publication')
        raw = pub.read_file(fd, 'transfer.json', LIMIT)
        if not isinstance(confirm, str) or not custody.HEX.fullmatch(confirm) or hashlib.sha256(raw).hexdigest() != confirm:
            raise ValueError('Exact independently approved transfer digest required')
        bundle = strict_json(raw)
        if pub.canonical(bundle) != raw:
            raise ValueError('Expected canonical transfer bytes')
        prior, high, successor = validate_bundle(bundle)
        local = custody.checkpoint(strict_json(pub.read_file(fd, pub.CHECKPOINT)))
        receipt_name = 'transfer-receipt-'+str(high['epoch'])+'.json'
        receipt = {'schema': 1, 'transfer_sha256': confirm, 'bundle': bundle}
        saved = pub.exists(fd, receipt_name)
        if saved and strict_json(pub.read_file(fd, receipt_name, LIMIT*2, sync=True)) != receipt:
            raise ValueError('Conflicting transfer receipt')
        if local != prior and not (local == high and saved):
            raise ValueError('Local predecessor differs; no genesis, rollback or skipped epoch')
        staged = pub.exists(fd, STAGED)
        if staged and (not saved or local != prior or strict_json(pub.read_file(fd, STAGED, sync=True)) != high):
            raise ValueError('Conflicting unfinished checkpoint transfer')
        verify_remote(read, high, successor)
        if local == prior:
            if not saved:
                pub.create(fd, receipt_name, receipt)
            if not staged:
                pub.create(fd, STAGED, high)
            os.replace(STAGED, pub.CHECKPOINT, src_dir_fd=fd, dst_dir_fd=fd)
        os.fsync(fd)
        return dict(state='checkpoint_distributed', checkpoint=high, transfer_sha256=confirm, **FALSE_AUTHORITY)


def main(argv=None):
    parser = argparse.ArgumentParser(description='External custody checkpoint transfer; no writer admission')
    parser.add_argument('action', choices=('export','import'))
    for flag in ('state','host','pin','ca','cert','key'):
        parser.add_argument('--'+flag, required=True)
    parser.add_argument('--port', type=int, default=2379)
    parser.add_argument('--confirm-transfer-sha256')
    args = vars(parser.parse_args(argv))
    action = args.pop('action'); confirm = args.pop('confirm_transfer_sha256')
    try:
        if action == 'export':
            if confirm is not None:
                raise ValueError('Digest is supplied only on recipient')
            sys.stdout.buffer.write(export_bundle(**args))
        else:
            print(pub.canonical(import_bundle(**args, confirm=confirm)).decode('ascii'))
        return 0
    except Exception:
        print('HOLD: checkpoint transfer refused or interrupted; no writer admission', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
