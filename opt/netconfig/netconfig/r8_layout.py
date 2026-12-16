"""Approved R8 shared-data layout, offline service bundle and read-only prestart review.

No CIB application, systemd modification, database initialization, credential
copy, data migration, unhold or startup. The bundle is a review input; all
units remain stopped and its service overrides explicitly refuse startup.
The trusted platform owner must provision/label the exact paths separately.
"""
import argparse
from contextlib import contextmanager
import hashlib
import io
import os
from pathlib import Path
import pwd
import re
import stat
import sys
import zipfile

from . import r8_cluster_plan as cluster, r8_publish as pub, r8_quarantine as quarantine, r8_hold
from .trusted_https import strict_json

PLAN = 'shared-layout-plan.json'
FIELDS = {'schema', 'cluster_plan_sha256', 'postgres_major', 'dbname', 'dbuser', 'port', 'evidence_signing'}
SECRET_DIR = Path('/etc/netconfig-r8-secrets')
SOCKET_DIR = '/run/postgresql'
SQL_NAME = re.compile(r'[a-z][a-z0-9_]{0,62}')
HBA_SPECIAL = {'all', 'sameuser', 'samerole', 'samegroup', 'replication', 'postgres', 'public', 'pg_database_owner', 'template0', 'template1'}
DROPIN = '90-netconfig-r8-hold.conf'


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def parse(raw, confirm, cluster_raw):
    if not isinstance(confirm, str) or digest(raw) != confirm:
        raise ValueError('Exact independently approved layout plan required')
    p = strict_json(raw)
    if (not isinstance(p, dict) or set(p) != FIELDS or type(p['schema']) is not int or p['schema'] != 1
            or pub.canonical(p) != raw or p['cluster_plan_sha256'] != digest(cluster_raw)
            or type(p['postgres_major']) is not int or p['postgres_major'] not in (16, 17)
            or type(p['port']) is not int or not 1 <= p['port'] <= 65535
            or type(p['evidence_signing']) is not bool
            or any(not isinstance(p[k], str) or not SQL_NAME.fullmatch(p[k]) or p[k] in HBA_SPECIAL or p[k].startswith('pg_')
                   for k in ('dbname', 'dbuser'))):
        raise ValueError('Invalid exact shared layout plan')
    c = cluster.parse_plan(cluster_raw, p['cluster_plan_sha256'])
    if c['postgres_unit'] not in ('postgresql.service', f"postgresql-{p['postgres_major']}.service"):
        raise ValueError('PostgreSQL unit/version mismatch')
    # Names fixed under the exact enrolled XFS mount; no arbitrary host paths.
    return p, c


def paths(c):
    mount = Path(c['mountpoint'])
    return mount/'netconfig', mount/'postgresql'


def overlay(p):
    # Merge explicitly into existing settings; do not replace or silently disable
    # other settings. A separate history DB is outside this initial local profile.
    return {'core_db_backend':'postgres', 'pg_host':SOCKET_DIR, 'pg_dbname':p['dbname'],
            'pg_user':p['dbuser'], 'pg_port':p['port'], 'pg_sslmode':'disable'} | (
            {'evidence_signing_required':True} if p['evidence_signing'] else {})


def pg_config(p, c):
    _, pg = paths(c)
    return ("# Initial R8 local-socket-only review configuration; not applied\n"
            f"data_directory = '{pg}'\n"
            f"hba_file = '{pg}/pg_hba.conf'\n"
            f"ident_file = '{pg}/pg_ident.conf'\n"
            "listen_addresses = ''\n"
            f"port = {p['port']}\n"
            f"unix_socket_directories = '{SOCKET_DIR}'\n"
            "password_encryption = 'scram-sha-256'\n").encode('ascii')


def pg_hba(p):
    return ("# Initial R8 review profile; no TCP ingress\n"
            "local all postgres peer\n"
            f"local {p['dbname']} {p['dbuser']} scram-sha-256\n"
            "local all all reject\n"
            "host all all 0.0.0.0/0 reject\n"
            "host all all ::/0 reject\n").encode('ascii')


def credentials(p):
    names = ['vault-master', 'postgres-core-password']
    if p['evidence_signing']:
        names.append('evidence-signing-key.pem')
    return names


def dropins(p, c):
    app, pg = paths(c)
    # Never add RequiresMountsFor= to activate a cluster-owned filesystem via
    # systemd. The cluster group remains the only proposed placement authority.
    head = f"[Unit]\nConditionPathIsMountPoint={c['mountpoint']}\nRefuseManualStart=yes\n[Service]\n"
    hold = 'ExecStartPre=\nExecStartPre=/usr/bin/false\nRestart=no\nUMask=0077\n'
    web = (head + hold + 'EnvironmentFile=\n'
           + f'Environment=NETCONFIG_HOME={app}\nEnvironment=NETCONFIG_R8_EXTERNAL_PROFILE=1\n'
           + 'UnsetEnvironment=NETCONFIG_MASTER NETCONFIG_MASTER_FILE NETCONFIG_DB_PASSWORD NETCONFIG_DB_PASSWORD_FILE NETCONFIG_EVIDENCE_SIGNING_KEY_FILE\n'
           + f'StateDirectory=\nReadWritePaths=\nReadWritePaths={app}\nLoadCredential=\n'
           + ''.join(f'LoadCredential={name}:{SECRET_DIR}/{name}\n' for name in credentials(p)))
    pg_unit = head + hold + f'EnvironmentFile=\nEnvironment=PGDATA={pg}\n'
    # Timer has no Service section; its paired oneshot refuses all starts.
    result = {'netconfig-web.service':web, c['postgres_unit']:pg_unit,
              'netconfig-backup.service':'[Unit]\nRefuseManualStart=yes\n[Service]\n'+hold,
              'netconfig-site.service':'[Unit]\nRefuseManualStart=yes\n[Service]\n'+hold,
              'netconfig-backup.timer':'[Unit]\nRefuseManualStart=yes\n'}
    return {f'etc/systemd/system/{name}.d/{DROPIN}':text.encode('ascii') for name,text in result.items()}


def bundle(raw, confirm, cluster_raw):
    p,c = parse(raw,confirm,cluster_raw)
    app,pg = paths(c)
    files = dropins(p,c) | {
        'cluster-group.xml':cluster.render(cluster_raw,p['cluster_plan_sha256']),
        'settings-overlay.json':pub.canonical(overlay(p)),
        'postgresql/postgresql.conf':pg_config(p,c),
        'postgresql/pg_hba.conf':pg_hba(p),
        'postgresql/pg_ident.conf':b'# No user maps in this profile\n',
        'etc/netconfig-r8-writer-hold':pub.canonical({'schema':1,'state':'prepared_profile_hold','layout_plan_sha256':confirm}),
        'shared-layout-plan.json':raw,
        'cluster-resource-plan.json':cluster_raw,
    }
    manifest = {'schema':1,'state':'OFFLINE_REVIEW_ONLY','layout_plan_sha256':confirm,
                'shared_app_home':str(app),'shared_pgdata':str(pg),'credential_sources':[str(SECRET_DIR/n) for n in credentials(p)],
                'custody_dir':c['state_dir'],'runtime_dir':c['runtime_dir'],
                'writer_admission':False,'fencing_verified':False,'ha_rejoin_authorized':False,
                'files':{name:digest(data) for name,data in sorted(files.items())}}
    files['manifest.json'] = pub.canonical(manifest)
    out = io.BytesIO()
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED) as z:
        for name,data in sorted(files.items()):
            i = zipfile.ZipInfo('review/'+name,(2026,12,9,0,0,0)); i.create_system=3
            i.external_attr=(stat.S_IFREG|0o600)<<16
            z.writestr(i,data,compress_type=zipfile.ZIP_DEFLATED)
    return out.getvalue()


@contextmanager
def root_directory(path):
    """Open each absolute component without following links; root-owned chain."""
    path=Path(path)
    if not path.is_absolute() or '..' in path.parts:
        raise ValueError('Expected exact absolute directory')
    fd=os.open('/',os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC)
    try:
        for part in path.parts[1:]:
            new=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fd)
            os.close(fd); fd=new
            s=os.fstat(fd)
            if s.st_uid!=0 or s.st_mode & 0o022:
                raise ValueError('Unprotected directory chain')
        yield fd
    finally:
        os.close(fd)


@contextmanager
def child_dir(parent, name, device, uid, gid, mode=None):
    fd=os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=parent)
    try:
        s=os.fstat(fd)
        if (s.st_dev!=device or (s.st_uid,s.st_gid)!=(uid,gid) or s.st_mode & 0o022
                or (mode is not None and stat.S_IMODE(s.st_mode)!=mode)):
            raise ValueError('Unexpected shared directory ownership, permissions or device')
        yield fd
    finally:
        os.close(fd)


def regular(parent,name,device,uid,gid,*,private=False,read=False,limit=1024*1024):
    fd=os.open(name,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=parent)
    try:
        s=os.fstat(fd)
        if (not stat.S_ISREG(s.st_mode) or s.st_dev!=device or (s.st_uid,s.st_gid)!=(uid,gid)
                or s.st_nlink!=1 or s.st_mode & (0o077 if private else 0o022) or not s.st_size):
            raise ValueError('Unexpected shared file ownership, permissions, links or device')
        if read:
            if s.st_size>limit:
                raise ValueError('Layout configuration exceeds limit')
            with os.fdopen(os.dup(fd),'rb') as stream:
                data=stream.read(limit+1)
            after=os.fstat(fd)
            if len(data)!=s.st_size or (after.st_size,after.st_mtime_ns,after.st_ctime_ns)!=(s.st_size,s.st_mtime_ns,s.st_ctime_ns):
                raise ValueError('Layout configuration changed')
            return data
    finally:
        os.close(fd)


def verify_files(p,c,mountfd,secretfd,app_ids,pg_ids,*,maintenance=False,running=False):
    """Inspect actual prepared files, never read credential/vault contents."""
    dev=os.fstat(mountfd).st_dev; secret=os.fstat(secretfd)
    if (secret.st_uid,secret.st_gid,stat.S_IMODE(secret.st_mode))!=(0,0,0o700) or secret.st_dev==dev:
        raise ValueError('Credentials must be private and outside the shared filesystem')
    for name in credentials(p):
        regular(secretfd,name,secret.st_dev,0,0,private=True)
    with child_dir(mountfd,'netconfig',dev,*app_ids,mode=0o750) as app:
        settings=strict_json(regular(app,'settings.json',dev,*app_ids,private=True,read=True))
        expected=overlay(p)
        if (not isinstance(settings,dict) or any(type(settings.get(k)) is not type(v) or settings[k]!=v for k,v in expected.items())
                or (not p['evidence_signing'] and settings.get('evidence_signing_required'))
                or any(settings.get(k) for k in ('if_history_dsn','if_history_pg_host','if_history_pg_dbname','pg_retired_source_fence'))):
            raise ValueError('Existing settings do not match local PostgreSQL profile; review separate writer surfaces')
        regular(app,'credentials.vault',dev,*app_ids,private=True)
    with child_dir(mountfd,'postgresql',dev,*pg_ids,mode=0o700) as pg:
        hba = maintenance_hba() if maintenance else pg_hba(p)
        if running and not maintenance:
            raise ValueError('Running verification only for held maintenance profile')
        for name,expected in {'PG_VERSION':f"{p['postgres_major']}\n".encode(),
                              'postgresql.conf':pg_config(p,c),'pg_hba.conf':hba,
                              'pg_ident.conf':b'# No user maps in this profile\n'}.items():
            if regular(pg,name,dev,*pg_ids,read=True)!=expected:
                raise ValueError('Unexpected PostgreSQL version or exact configuration')
        auto=regular(pg,'postgresql.auto.conf',dev,*pg_ids,read=True)
        if any(line.strip() and not line.lstrip().startswith(b'#') for line in auto.splitlines()):
            raise ValueError('Unreviewed ALTER SYSTEM override')
        if maintenance and any(pub.exists(pg,name) for name in ('standby.signal','recovery.signal','backup_label','tablespace_map')):
            raise ValueError('Held startup requires planned clean primary, not recovery or tablespace restore')
        if not running and pub.exists(pg,'postmaster.pid'):
            raise ValueError('Offline inspection requires no postmaster pid file')
        for name in ('base','pg_wal','pg_tblspc','global'):
            with child_dir(pg,name,dev,*pg_ids) as child:
                if name=='pg_tblspc' and os.listdir(child):
                    raise ValueError('External or unreviewed tablespace')
                if name=='global':
                    regular(child,'pg_control',dev,*pg_ids)
    return {'state':'prepared_layout_observed','layout_authority':False,'writer_admission':False,
            'fencing_verified':False,'ha_rejoin_authorized':False,'secrets_read':False,
            'shared_app_home':str(paths(c)[0]),'shared_pgdata':str(paths(c)[1])}


def prepared_hold_sha(confirm):
    return digest(pub.canonical({'schema':1,'state':'prepared_profile_hold','layout_plan_sha256':confirm}))


def maintenance_hba():
    # No application login even if the database role was not actually retired.
    return (b'# R8 held PostgreSQL maintenance only; no application ingress\n'
            b'local all postgres peer\nlocal all all reject\n'
            b'host all all 0.0.0.0/0 reject\nhost all all ::/0 reject\n')


def maintenance_dropin(p,c):
    # Replace only the exact existing PG hold drop-in when independently
    # provisioned. Pacemaker uses systemctl, so RefuseManualStart cannot be
    # yes; the root ExecStartPre validates the actual enrolled CIB and intent.
    # No installer writes this file and no other service HOLD is removed.
    _,pg=paths(c)
    guard=("/usr/bin/python3 -I -c 'import sys; sys.path.insert(0,\"/opt/netconfig\"); "
           "from netconfig.r8_storage_start import main; sys.exit(main([\"--state\",\""+c['state_dir']+"\",\"--verify-postgres-start\"]))'")
    return (f'[Unit]\nConditionPathIsMountPoint={c["mountpoint"]}\nRefuseManualStart=no\n[Service]\nType=notify\nUser=postgres\nGroup=postgres\n'
            f'ExecStartPre=\nExecStartPre=+{guard}\nExecStart=\n'
            f'ExecStart=/usr/pgsql-{p["postgres_major"]}/bin/postgres -D {pg} -c config_file={pg}/postgresql.conf\n'
            f'ExecStartPost=\nExecReload=\nEnvironmentFile=\nEnvironment=PGDATA={pg}\nRestart=no\nUMask=0077\n').encode('ascii')


def verify_service_files(p,c,confirm,*,maintenance=False):
    # Exact files, not a claim about merged/effective systemd configuration.
    # Unknown additional vendor/local drop-ins still need native qualification.
    expected_hold=prepared_hold_sha(confirm)
    if r8_hold.observed_sha256()!=expected_hold:
        raise ValueError('Exact prepared-profile HOLD missing or changed')
    files=dropins(p,c)
    if maintenance:
        files[f'etc/systemd/system/{c["postgres_unit"]}.d/{DROPIN}']=maintenance_dropin(p,c)
    for name,expected in files.items():
        path=Path('/')/name
        with root_directory(path.parent) as fd:
            if regular(fd,path.name,os.fstat(fd).st_dev,0,0,read=True)!=expected:
                raise ValueError('Held service drop-in differs')
    return expected_hold


def inspect(state, raw, confirm, cluster_raw, owner_confirm):
    p,c=parse(raw,confirm,cluster_raw)
    # Exact existing owner plan, same enrolled storage. observe_owner already
    # performs fresh custody and kernel/storage observations; reuse it.
    with pub.locked_state(state) as fd:
        owner=quarantine.plan(pub.read_file(fd,quarantine.OWNER_PLAN),owner_confirm)
    if any(owner[k]!=c[k] for k in ('mountpoint','vg_uuid','lv_uuid','postgres_unit')):
        raise ValueError('Layout and owner plan differ')
    if Path(state)!=Path(c['state_dir']):
        raise ValueError('Layout and custody directory differ')
    before=quarantine.observe_owner(state,owner_confirm)
    service_hold=verify_service_files(p,c,confirm)
    app=pwd.getpwnam('netconfig'); pg=pwd.getpwnam('postgres')
    if not app.pw_uid or not pg.pw_uid or app.pw_uid==pg.pw_uid:
        raise ValueError('Expected distinct nonroot service accounts')
    with root_directory(c['mountpoint']) as mountfd, root_directory(SECRET_DIR) as secretfd:
        dev=os.fstat(mountfd).st_dev
        if f'{os.major(dev)}:{os.minor(dev)}'!=before['storage']['device']:
            raise ValueError('Prepared mount device differs')
        result=verify_files(p,c,mountfd,secretfd,(app.pw_uid,app.pw_gid),(pg.pw_uid,pg.pw_gid))
    after=quarantine.observe_owner(state,owner_confirm)
    if before!=after or verify_service_files(p,c,confirm)!=service_hold:
        raise ValueError('Owner, storage or held service observation changed')
    return result | {'layout_plan_sha256':confirm,'owner_plan_sha256':owner_confirm,'checkpoint':before['checkpoint'],
                     'writer_hold_sha256':service_hold,'exact_held_dropins_observed':True,
                     'effective_systemd_configuration_qualified':False}


def main(argv=None):
    parser=argparse.ArgumentParser(description='Offline held R8 shared-data layout; never install/start')
    parser.add_argument('--state',required=True); parser.add_argument('--confirm-plan-sha256',required=True)
    parser.add_argument('--observe-owner-layout',action='store_true');parser.add_argument('--confirm-owner-plan-sha256')
    args=parser.parse_args(argv)
    try:
        if not Path(args.state).is_absolute():
            raise ValueError('Absolute protected state directory required')
        with pub.locked_state(args.state) as fd:
            raw=pub.read_file(fd,PLAN); cluster_raw=pub.read_file(fd,cluster.PLAN)
        if args.observe_owner_layout:
            print(pub.canonical(inspect(args.state,raw,args.confirm_plan_sha256,cluster_raw,args.confirm_owner_plan_sha256)).decode('ascii'))
        else:
            if args.confirm_owner_plan_sha256 is not None:
                raise ValueError('Unexpected owner plan approval')
            sys.stdout.buffer.write(bundle(raw,args.confirm_plan_sha256,cluster_raw))
        return 0
    except Exception:
        print('HOLD: layout review refused; no live service or database changes',file=sys.stderr)
        return 2


if __name__=='__main__':
    sys.exit(main())
