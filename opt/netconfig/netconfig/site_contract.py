"""SITE-04 cooperative controller admission, bound to registered instances.

New code refuses SNMP authority when any non-drained registered peer lacks
the same contract. An explicitly installed PostgreSQL trigger barrier also
rejects legacy writes to the scoped tables. Old binaries must be stopped
before activation; this is not isolation against a malicious database owner.
"""
LEGACY_CONTRACT = 'site04-vault-epoch-v6'
PREVIOUS_CONTRACT = 'site04-offline-restore-v7'
ROUTE_INVENTORY_CONTRACT = 'site04-durable-route-inventory-v8'
COMPONENT_INVENTORY_CONTRACT = 'site04-unified-durable-inventory-v9'
CONTRACT = 'site04-permanent-resource-ledger-v10'


def register(manager):
    from .site_snmp_controller import write_transaction
    conn=manager.db.conn
    with write_transaction(conn):
        conn.execute('CREATE TABLE IF NOT EXISTS site_controller_contracts (node_id TEXT PRIMARY KEY,instance_id TEXT NOT NULL,contract TEXT NOT NULL)')
        if getattr(conn,"dialect","sqlite")=="postgres":
            upgrade_previous_fence(manager)
        conn.execute('INSERT INTO site_controller_contracts(node_id,instance_id,contract) VALUES(?,?,?) ON CONFLICT(node_id) DO UPDATE SET instance_id=excluded.instance_id,contract=excluded.contract',(manager.cluster_node_id,manager.cluster_instance_id,CONTRACT))


def compatible(manager, *, required=()):
    from .site_snmp_controller import table_present
    conn=manager.db.conn
    if not table_present(conn,'site_controller_contracts'):
        return False
    rows=conn.execute('SELECT n.node_id,n.instance_id,n.state,c.instance_id AS contract_instance,c.contract FROM cluster_nodes n LEFT JOIN site_controller_contracts c ON n.node_id=c.node_id').fetchall()
    required=set(required)|{manager.cluster_node_id}
    seen=set()
    for row in rows:
        if row['state']=='DRAINED' and row['node_id'] not in required:
            continue
        if not row['instance_id'] or row['instance_id']!=row['contract_instance'] or row['contract']!=CONTRACT:
            return False
        if row['node_id']==manager.cluster_node_id and (row['instance_id']!=manager.cluster_instance_id or row['state']!='ACTIVE'):
            return False
        seen.add(row['node_id'])
    return required<=seen


# Narrow, database-enforced compatibility fence. This is an upgrade barrier,
# not an authorization boundary against a DBA or a malicious same-role client.
# Do not include generic alert/history tables used by unrelated workflows.
PREVIOUS_GUARDED_TABLES = (
    'devices','device_facts','interface_stats','arp_entries','mac_table',
    'ip_neighbors','vlan_fdb','l2_neighbors','topology_device_identity',
    'topology_interface_identity','mib_values','mib_poll_status',
    'optional_feature_controls','optional_ha_owner','site_controller_contracts',
    'site_collectors','site_device_assignments','site_snmp_projection',
    'site_snmp_assembly','site_snmp_pending','site_snmp_observations',
    'site_snmp_history','site_snmp_history_stats','site_snmp_authority_witness',
    'site_roster_ids','site_roster_checkpoints',
)
from .site04_durable_inventory import TABLE as INVENTORY_TABLE

from .site04_permanent_ledger import TABLE as LEDGER_TABLE

INVENTORY_GUARDED_TABLES = PREVIOUS_GUARDED_TABLES + (INVENTORY_TABLE,)
GUARDED_TABLES = INVENTORY_GUARDED_TABLES + (LEDGER_TABLE,)
FUNCTION = 'netconfig_site04_contract_guard_v1'
TRIGGER = 'netconfig_site04_contract_guard_v1'
SETTING = 'netconfig.site04_contract'


def function_body(contract=CONTRACT):
    from .site_snmp_controller import WRITE_FENCE
    return f'''BEGIN
    IF pg_catalog.current_setting('{SETTING}', true) IS DISTINCT FROM '{contract}' THEN
        RAISE EXCEPTION 'SITE-04 incompatible writer; guarded database upgrade required' USING ERRCODE = '55000';
    END IF;
    PERFORM pg_catalog.pg_advisory_xact_lock({WRITE_FENCE}::bigint);
    RETURN NULL;
END;'''


def _guards(conn):
    return conn.execute('''SELECT c.relname AS table_name,t.tgenabled AS enabled,t.tgtype AS kind,
        p.proname AS function_name,p.prosrc AS body,pn.nspname AS function_schema,
        n.nspname AS table_schema
        FROM pg_catalog.pg_trigger t JOIN pg_catalog.pg_class c ON c.oid=t.tgrelid
        JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
        JOIN pg_catalog.pg_proc p ON p.oid=t.tgfoid
        JOIN pg_catalog.pg_namespace pn ON pn.oid=p.pronamespace
        WHERE n.nspname=current_schema() AND t.tgname=? AND NOT t.tgisinternal''',(TRIGGER,)).fetchall()


def fence_ready(conn, contract=CONTRACT):
    if getattr(conn,'dialect','sqlite')!='postgres':
        return False
    if contract not in (CONTRACT, COMPONENT_INVENTORY_CONTRACT, ROUTE_INVENTORY_CONTRACT, PREVIOUS_CONTRACT, LEGACY_CONTRACT):
        return False
    tables = GUARDED_TABLES if contract == CONTRACT else INVENTORY_GUARDED_TABLES if contract in (COMPONENT_INVENTORY_CONTRACT, ROUTE_INVENTORY_CONTRACT) else PREVIOUS_GUARDED_TABLES
    rows=_guards(conn)
    return (len(rows)==len(tables) and {r['table_name'] for r in rows}==set(tables)
            and all(r['enabled']=='A' and r['kind']==62 and r['function_name']==FUNCTION
                    and r['function_schema']==r['table_schema'] and r['body'].strip()==function_body(contract)
                    for r in rows))


def upgrade_previous_fence(manager):
    """Opt-in, coordinated upgrade of an exact installed v9, v8, v7 or v6 guard.

    Existing peers must be stopped/drained and operator must approve the
    maintenance window. Never drop or disable the guard, even on failure.
    """
    import os
    conn=manager.db.conn
    if getattr(conn,"dialect","sqlite")!="postgres" or not getattr(conn,"_transaction_depth",0):
        raise RuntimeError("SITE-04 guard upgrade requires the owning PostgreSQL transaction")
    if not _guards(conn) or fence_ready(conn):
        return
    previous = next((c for c in (COMPONENT_INVENTORY_CONTRACT, ROUTE_INVENTORY_CONTRACT, PREVIOUS_CONTRACT, LEGACY_CONTRACT) if fence_ready(conn, c)), None)
    if previous is None:
        raise RuntimeError('SITE-04 unknown or incomplete database guard; explicit repair required')
    if os.environ.get('NETCONFIG_SITE04_DB_FENCE_UPGRADE')!='1':
        raise RuntimeError('SITE-04 previous guard requires explicit coordinated upgrade to v10')
    peers=conn.execute("SELECT node_id,state FROM cluster_nodes WHERE node_id<>?",(manager.cluster_node_id,)).fetchall()
    if any(p['state']!='DRAINED' for p in peers):
        raise RuntimeError('SITE-04 guard upgrade requires all other registered peers drained')
    # Take the old peer identity locks as transaction locks. A still-running
    # drained peer must not race the barrier migration.
    for peer in sorted(peers,key=lambda p:p['node_id']):
        key=manager.db._lock_key('netconfig:cluster-node:'+peer['node_id'])
        if not conn.execute('SELECT pg_try_advisory_xact_lock(?) AS locked',(key,)).fetchone()['locked']:
            raise RuntimeError('SITE-04 guard upgrade refused: old peer session remains live')
    conn.execute("SET LOCAL lock_timeout = '5s'")
    tables = INVENTORY_GUARDED_TABLES if previous in (COMPONENT_INVENTORY_CONTRACT, ROUTE_INVENTORY_CONTRACT) else PREVIOUS_GUARDED_TABLES
    conn.execute('LOCK TABLE '+','.join(tables)+' IN ACCESS EXCLUSIVE MODE')
    if not fence_ready(conn,previous):
        raise RuntimeError('SITE-04 old guard changed during upgrade')
    from .site04_durable_inventory import create_guarded_postgres_schema
    if previous not in (COMPONENT_INVENTORY_CONTRACT, ROUTE_INVENTORY_CONTRACT):
        create_guarded_postgres_schema(conn)
    from .site04_permanent_ledger import create_guarded_postgres_schema as create_ledger_schema
    create_ledger_schema(conn)
    conn.execute('CREATE OR REPLACE FUNCTION '+FUNCTION+'() RETURNS trigger LANGUAGE plpgsql AS $$'+function_body()+'$$')
    if previous not in (COMPONENT_INVENTORY_CONTRACT, ROUTE_INVENTORY_CONTRACT):
        _install_table_trigger(conn, INVENTORY_TABLE)
    _install_table_trigger(conn, LEDGER_TABLE)
    if not fence_ready(conn):
        raise RuntimeError('SITE-04 upgraded database guard verification failed')


def _install_table_trigger(conn, table):
    conn.execute('CREATE TRIGGER '+TRIGGER+' BEFORE INSERT OR UPDATE OR DELETE OR TRUNCATE ON '+table+' FOR EACH STATEMENT EXECUTE FUNCTION '+FUNCTION+'()')
    conn.execute('ALTER TABLE '+table+' ENABLE ALWAYS TRIGGER '+TRIGGER)


def install_fence(manager):
    """Explicit, durable upgrade admission; never silently replace a partial guard.

    The caller already holds the common write transaction/fence. All DDL and
    verification must commit together. Stop/drain legacy processes first.
    Turning off the installation switch does NOT remove the guard.
    """
    conn=manager.db.conn
    if getattr(conn,'dialect','sqlite')!='postgres' or not conn._transaction_depth:
        raise RuntimeError('SITE-04 database guard requires PostgreSQL owning transaction')
    if not compatible(manager):
        raise RuntimeError('SITE-04 database guard refused: incompatible registered controller')
    if fence_ready(conn):
        return
    if _guards(conn) or conn.execute('SELECT 1 FROM pg_catalog.pg_proc p JOIN pg_catalog.pg_namespace n ON n.oid=p.pronamespace WHERE n.nspname=current_schema() AND p.proname=?',(FUNCTION,)).fetchone():
        raise RuntimeError('SITE-04 database guard incomplete or changed; explicit repair required')
    conn.execute("SET LOCAL lock_timeout = '5s'")
    from .site04_durable_inventory import create_guarded_postgres_schema
    create_guarded_postgres_schema(conn)
    from .site04_permanent_ledger import create_guarded_postgres_schema as create_ledger_schema
    create_ledger_schema(conn)
    conn.execute('CREATE FUNCTION '+FUNCTION+'() RETURNS trigger LANGUAGE plpgsql AS $$'+function_body()+'$$')
    # Names are compile-time constants. The current core schema is authoritative.
    for table in GUARDED_TABLES:
        _install_table_trigger(conn, table)
    if not fence_ready(conn):
        raise RuntimeError('SITE-04 database guard catalog verification failed')
