"""Controlled application-login retirement on an isolated held R8 primary.

Source-only operation for an independently prepared maintenance instance.
Never starts PostgreSQL, terminates sessions, enables login, removes HOLD,
changes CIB/storage/fencing, or admits a writer. Trusted administrators must
exclude concurrent administrative changes and maintain host/network isolation.
"""
import argparse
import hashlib
import os
from pathlib import Path
import pwd
import re
import signal
import stat
import subprocess
import sys

from . import r8_custody as custody, r8_publish as pub, r8_cluster_plan as cluster
from . import r8_layout as layout, r8_quarantine as quarantine, r8_transfer as transfer
from .trusted_https import strict_json

PLAN = 'database-retirement-plan.json'
FIELDS = {'schema', 'layout_plan_sha256', 'owner_plan_sha256', 'checkpoint_sha256',
          'system_identifier', 'timeline_id', 'database_oid', 'role_oid'}


def parse(raw, confirm, layout_raw, cluster_raw, owner_raw):
    p = strict_json(raw)
    if (not isinstance(confirm, str) or hashlib.sha256(raw).hexdigest() != confirm
            or not isinstance(p, dict) or set(p) != FIELDS or pub.canonical(p) != raw
            or type(p['schema']) is not int or p['schema'] != 1
            or not all(isinstance(p[k], str) and custody.HEX.fullmatch(p[k])
                       for k in ('layout_plan_sha256', 'owner_plan_sha256', 'checkpoint_sha256'))
            or not isinstance(p['system_identifier'], str)
            or not re.fullmatch(r'[1-9][0-9]{0,19}', p['system_identifier'])
            or int(p['system_identifier']) >= 2**64
            or any(type(p[k]) is not int or not 1 <= p[k] < 2**32
                   for k in ('timeline_id', 'database_oid', 'role_oid'))):
        raise ValueError('Exact independently approved retirement plan required')
    l, c = layout.parse(layout_raw, p['layout_plan_sha256'], cluster_raw)
    o = quarantine.plan(owner_raw, p['owner_plan_sha256'])
    if (o['checkpoint_sha256'] != p['checkpoint_sha256'] or o['node'] != o['active_owner']
            or any(o[k] != c[k] for k in ('mountpoint', 'vg_uuid', 'lv_uuid', 'postgres_unit'))):
        raise ValueError('Retirement plan differs from enrolled owner/layout')
    return p, l, c, o


def owner_check(fd, p, l, c, o):
    high = quarantine.verify_authority(fd, o, owner=True)
    if high['record_sha256'] != p['checkpoint_sha256']:
        raise ValueError('Retirement checkpoint changed')
    quarantine.local_node(o)
    current = quarantine.cluster_state(quarantine.run('crm_mon', '--one-shot', '--inactive', '--output-as=xml'), o['node'], standby=False)
    storage = quarantine.read_owner_storage(o)
    hold = layout.verify_service_files(l, c, p['layout_plan_sha256'])
    units = {}
    for unit in (*quarantine.UNITS, c['postgres_unit']):
        values = quarantine.read_unit_values(unit)
        if (values.get('Id') != unit or values.get('LoadState') not in ('loaded','masked')
                or values.get('ActiveState') != 'inactive' or values.get('SubState') != 'dead'
                or values.get('ControlGroup') != '' or values.get('Job') not in ('','0')
                or (unit.endswith('.service') and any(values.get(k) != '0' for k in ('MainPID','ControlPID')))):
            raise ValueError('Expected held and stopped shipped service units')
        units[unit] = values
    # Maintenance PostgreSQL is separately prepared by the trusted DBA, not
    # started by this tool. The shipped held services remain held.
    postgres = pwd.getpwnam('postgres')
    if not postgres.pw_uid:
        raise ValueError('Nonroot PostgreSQL account required')
    with layout.root_directory(c['mountpoint']) as mountfd:
        dev = os.fstat(mountfd).st_dev
        if f'{os.major(dev)}:{os.minor(dev)}' != storage['device']:
            raise ValueError('Shared mount changed')
        with layout.child_dir(mountfd, 'postgresql', dev, postgres.pw_uid, postgres.pw_gid, mode=0o700) as pg:
            expected = {'PG_VERSION': f"{l['postgres_major']}\n".encode(),
                        'postgresql.conf': layout.pg_config(l,c),
                        'pg_hba.conf': layout.pg_hba(l),
                        'pg_ident.conf': b'# No user maps in this profile\n'}
            for name, value in expected.items():
                if layout.regular(pg, name, dev, postgres.pw_uid, postgres.pw_gid, read=True) != value:
                    raise ValueError('Unexpected PostgreSQL configuration')
            auto = layout.regular(pg, 'postgresql.auto.conf', dev, postgres.pw_uid, postgres.pw_gid, read=True)
            if any(line.strip() and not line.lstrip().startswith(b'#') for line in auto.splitlines()):
                raise ValueError('Unreviewed ALTER SYSTEM override')
    # Reject a writable or symlinked socket directory controlled by non-DBA users.
    sock = os.lstat(layout.SOCKET_DIR)
    if not stat.S_ISDIR(sock.st_mode) or sock.st_uid not in (0, postgres.pw_uid) or sock.st_mode & 0o022:
        raise ValueError('Unprotected PostgreSQL socket directory')
    return {'checkpoint': high, 'cluster': current, 'storage': storage, 'hold_sha256': hold, 'units': units}


def _literal(value):
    # Inputs already come from exact validated plans; quote again and reject
    # unsafe characters independently. No user-provided SQL or options.
    if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9_./-]+', value):
        raise ValueError('Unsafe SQL literal')
    return "'" + value + "'"


def predicate(p, l, c):
    _, pg = layout.paths(c)
    database, role = _literal(l['dbname']), _literal(l['dbuser'])
    path = _literal(str(pg))
    major = l['postgres_major'] * 10000
    # Every SQL statement is fixed except validated literal identifiers, paths,
    # and bounded integers. Role membership is rejected in either direction;
    # only trusted postgres and the enrolled app role may have LOGIN.
    return f"""session_user = 'postgres' AND current_user = 'postgres'
      AND EXISTS (SELECT 1 FROM pg_roles WHERE rolname='postgres' AND rolsuper)
      AND current_database() = {database} AND inet_server_addr() IS NULL
      AND NOT pg_is_in_recovery()
      AND current_setting('server_version_num')::integer >= {major}
      AND current_setting('server_version_num')::integer < {major+10000}
      AND current_setting('data_directory') = {path}
      AND current_setting('config_file') = { _literal(str(pg/'postgresql.conf')) }
      AND current_setting('hba_file') = { _literal(str(pg/'pg_hba.conf')) }
      AND current_setting('ident_file') = { _literal(str(pg/'pg_ident.conf')) }
      AND current_setting('listen_addresses') = ''
      AND current_setting('unix_socket_directories') = { _literal(layout.SOCKET_DIR) }
      AND current_setting('port')::integer = {l['port']}
      AND current_setting('max_prepared_transactions')::integer = 0
      AND (SELECT system_identifier::text FROM pg_control_system()) = {_literal(p['system_identifier'])}
      AND (SELECT timeline_id FROM pg_control_checkpoint()) = {p['timeline_id']}
      AND EXISTS (SELECT 1 FROM pg_database WHERE oid={p['database_oid']}::oid AND datname={database}
                  AND datallowconn AND NOT datistemplate)
      AND EXISTS (SELECT 1 FROM pg_roles WHERE oid={p['role_oid']}::oid AND rolname={role}
                  AND NOT (rolsuper OR rolcreaterole OR rolcreatedb OR rolreplication OR rolbypassrls))
      AND NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolcanlogin AND rolname NOT IN ('postgres', {role}))
      AND NOT EXISTS (SELECT 1 FROM pg_auth_members WHERE roleid={p['role_oid']}::oid OR member={p['role_oid']}::oid)
      AND NOT EXISTS (SELECT 1 FROM pg_stat_activity WHERE pid<>pg_backend_pid()
                  AND COALESCE(backend_type,'') NOT IN ('autovacuum launcher','autovacuum worker','checkpointer',
                      'background writer','walwriter','archiver','logical replication launcher'))
      AND NOT EXISTS (SELECT 1 FROM pg_prepared_xacts)
      AND NOT EXISTS (SELECT 1 FROM pg_replication_slots)
      AND NOT EXISTS (SELECT 1 FROM pg_subscription)
      AND NOT EXISTS (SELECT 1 FROM pg_file_settings WHERE error IS NOT NULL)
      AND NOT EXISTS (SELECT 1 FROM pg_hba_file_rules WHERE error IS NOT NULL)"""


def login_predicate(p, expected):
    return f"EXISTS (SELECT 1 FROM pg_roles WHERE oid={p['role_oid']}::oid AND rolcanlogin IS {'TRUE' if expected else 'FALSE'})"


def sql(p, l, c, *, retire=False):
    pred = predicate(p,l,c)
    header = ("BEGIN " + ("READ WRITE" if retire else "READ ONLY") + ";\n"
              "SET LOCAL search_path = pg_catalog;\nSET LOCAL statement_timeout = '10s';\n"
              "SET LOCAL lock_timeout = '3s';\nSET LOCAL stats_fetch_consistency = 'none';\n"
              "SELECT pg_stat_clear_snapshot();\n")
    if not retire:
        return header + (f"SELECT CASE WHEN ({pred}) AND {login_predicate(p, True)} THEN 'login' "
                         f"WHEN ({pred}) AND {login_predicate(p, False)} THEN 'nologin' ELSE 'hold' END;\nCOMMIT;\n")
    name = l['dbuser']
    if not layout.SQL_NAME.fullmatch(name) or name in layout.HBA_SPECIAL or name.startswith('pg_'):
        raise ValueError('Unsafe role')
    def guard(expected):
        return ("DO $guard$ BEGIN IF NOT COALESCE((" + pred + ") AND " + login_predicate(p,expected)
                + ", FALSE) THEN RAISE EXCEPTION 'R8 retirement precondition failed'; END IF; END $guard$;\n")
    return (header + guard(True) + f'ALTER ROLE "{name}" NOLOGIN;\n'
            + "SELECT pg_stat_clear_snapshot();\n" + guard(False) + "COMMIT;\nSELECT 'retired';\n")


def run_psql(l, script):
    # PGDG initial profile, fixed absolute executable and Unix socket. No
    # inherited PG*, startup file, password, TCP fallback, shell or user SQL.
    result = subprocess.run(['/usr/sbin/runuser','-u','postgres','--',
        f"/usr/pgsql-{l['postgres_major']}/bin/psql",'-X','-qAt','--no-password',
        '--set=ON_ERROR_STOP=1','--host='+layout.SOCKET_DIR,'--port='+str(l['port']),
        '--username=postgres','--dbname='+l['dbname'],'--file=-'],
        input=script.encode('ascii'),stdout=subprocess.PIPE,stderr=subprocess.PIPE,
        env={'PATH':'/usr/sbin:/usr/bin','LANG':'C','LC_ALL':'C','PGCONNECT_TIMEOUT':'5'},
        timeout=30,check=True)
    if len(result.stdout)>4096 or len(result.stderr)>4096:
        raise ValueError('Unexpected PostgreSQL output')
    lines = [line for line in result.stdout.decode('ascii','strict').splitlines() if line]
    if len(lines)!=1 or lines[0] not in ('login','nologin','hold','retired'):
        raise ValueError('Unexpected PostgreSQL observation')
    return lines[0]


def retire(state, confirm, *, reconcile=False):
    if not Path(state).is_absolute():
        raise ValueError('Absolute independent custody directory required')
    with pub.locked_state(state) as fd:
        raw = pub.read_file(fd, PLAN)
        cluster_raw = pub.read_file(fd,cluster.PLAN)
        p,l,c,o = parse(raw,confirm,pub.read_file(fd,layout.PLAN),cluster_raw,pub.read_file(fd,quarantine.OWNER_PLAN))
        if Path(state)!=Path(c['state_dir']):
            raise ValueError('Retirement plan and independent custody directory differ')
        before = owner_check(fd,p,l,c,o)
        epoch = before['checkpoint']['epoch']
        # Held startup is not permission to perform a new role mutation.
        if pub.exists(fd, f'storage-start-intent-{epoch}.json'):
            raise ValueError('Storage startup journal present; database retirement is not admitted')
        from .r8_cluster_stop import ensure_maintenance_compatible
        ensure_maintenance_compatible(fd,before['checkpoint'],p,layout.digest(cluster_raw))
        intent_name=f'database-retirement-intent-{epoch}.json'
        receipt_name=f'database-retirement-receipt-{epoch}.json'
        intent={'schema':1,'plan_sha256':confirm,'plan':p,'owner':before,'state':'retirement_intent'}
        if pub.exists(fd,receipt_name):
            raise ValueError('Existing retirement receipt; no new action')
        if reconcile:
            if pub.read_file(fd,intent_name,16384,sync=True)!=pub.canonical(intent):
                raise ValueError('Different or absent retirement intent')
        else:
            if pub.exists(fd,intent_name) or run_psql(l,sql(p,l,c))!='login':
                raise ValueError('Retirement requires fresh login state; unresolved intent requires reconciliation')
            if owner_check(fd,p,l,c,o)!=before:
                raise ValueError('Owner changed before retirement')
            pub.create(fd,intent_name,intent)
            # A lost response or failed call leaves the intent. Never retry the
            # role change automatically, even if the previous attempt failed.
            if run_psql(l,sql(p,l,c,retire=True))!='retired':
                raise ValueError('Uncertain retirement result')
        # Reconciliation never issues ALTER ROLE. Verify twice with fresh
        # owner/custody observations between, then persist only an observation.
        for _ in range(2):
            if owner_check(fd,p,l,c,o)!=before or run_psql(l,sql(p,l,c))!='nologin':
                raise ValueError('Database retirement state not established')
        if owner_check(fd,p,l,c,o)!=before:
            raise ValueError('Owner changed after retirement')
        receipt={'schema':1,'state':'application_login_retired_observed','plan_sha256':confirm,
                 'checkpoint':before['checkpoint'],'role_oid':p['role_oid'],'database_oid':p['database_oid'],
                 'system_identifier':p['system_identifier'],'timeline_id':p['timeline_id'],
                 'owner':before,'no_other_client_or_prepared_observed':True,
                 'all_writer_exclusion':False,**transfer.FALSE_AUTHORITY}
        pub.create(fd,receipt_name,receipt)
        return receipt


def main(argv=None):
    parser=argparse.ArgumentParser(description='Retire enrolled application login on isolated held PostgreSQL; never enable or start')
    parser.add_argument('--state',required=True);parser.add_argument('--confirm-plan-sha256',required=True)
    action=parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--retire-app-login',action='store_true');action.add_argument('--reconcile-retirement',action='store_true')
    args=parser.parse_args(argv)
    def deadline(*_):
        raise TimeoutError('Retirement deadline')
    signal.signal(signal.SIGALRM,deadline);signal.alarm(180)
    try:
        print(pub.canonical(retire(args.state,args.confirm_plan_sha256,reconcile=args.reconcile_retirement)).decode('ascii'))
        return 0
    except Exception:
        print(pub.canonical({'state':'HOLD',**transfer.FALSE_AUTHORITY,'all_writer_exclusion':False,
              'reason':'Retirement incomplete or uncertain; inspect durable intent; no automatic reversal or retry'}).decode('ascii'))
        return 2
    finally:
        signal.alarm(0)


if __name__=='__main__':
    sys.exit(main())
