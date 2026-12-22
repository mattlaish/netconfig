"""New opt-in capabilities; PostgreSQL publishes switches across controller nodes."""
import time

LABELS = {
    "icmp_checks": "ICMP Ping",
    "device_templates": "Device setup templates",
    "policy_inheritance": "Central service interval inheritance",
    "availability_reports": "Availability and coverage reports",
    "discovery_enrollment": "Reviewed manual discovery",
    "site_collectors": "Site collectors",
    "site_snmp": "Site SNMP collection",
    "high_availability": "High availability",
    "ipam": "Local IP address management",
}


def enabled(manager, feature):
    if feature not in LABELS:
        raise ValueError("Unknown optional feature")
    if getattr(getattr(manager,"db",None),"dialect","sqlite")!="postgres":
        return getattr(manager,"settings",{}).get("optional_" + feature) is True
    cache=getattr(manager,"_optional_switch_cache",{})
    entry=cache.get(feature)
    if entry and time.monotonic()-entry[0]<1:
        manager._optional_policy_lookup_failed=entry[2]
        return entry[1]
    try:
        from .storage_transactions import table_present
        conn=manager.db.conn
        # On PostgreSQL a failed statement aborts the caller's open
        # transaction, so check for the table instead of letting the read fail.
        row=(conn.execute("SELECT enabled FROM optional_feature_controls WHERE feature=?",(feature,)).fetchone()
             if table_present(conn,"optional_feature_controls") else None)
        state=bool(row and row["enabled"])
        failed=False
        if row:
            manager._optional_policy_seen=True
    except Exception:
        state=False  # A missing/unreachable policy must not enable distributed work.
        failed=True
    manager._optional_policy_lookup_failed=failed
    cache[feature]=(time.monotonic(),state,failed)
    manager._optional_switch_cache=cache
    return state


def require(manager, feature):
    if not enabled(manager, feature):
        raise ValueError(LABELS[feature] + " is off. Turn it on in Settings → Features.")



def publish(manager,settings):
    if getattr(manager.db,"dialect","sqlite")!="postgres":
        return
    conn=manager.db.conn
    from .site_snmp_controller import write_transaction
    with write_transaction(conn):
        conn.execute("CREATE TABLE IF NOT EXISTS optional_feature_controls(feature TEXT PRIMARY KEY,enabled INTEGER NOT NULL)")
        conn.execute("CREATE TABLE IF NOT EXISTS optional_ha_owner(id INTEGER PRIMARY KEY,primary_node TEXT NOT NULL)")
        conn.execute("INSERT INTO optional_ha_owner(id,primary_node) VALUES(1,?) ON CONFLICT(id) DO NOTHING",
                     (getattr(manager,"cluster_owner_id",manager.cluster_node_id),))
        for feature in LABELS:
            conn.execute("INSERT INTO optional_feature_controls(feature,enabled) VALUES(?,?) "
                         "ON CONFLICT(feature) DO UPDATE SET enabled=excluded.enabled",
                         (feature,int(settings.get("optional_"+feature) is True)))
    manager._optional_switch_cache={}



def primary_node(manager):
    if getattr(manager.db,"dialect","sqlite")!="postgres":
        return None
    try:
        row=manager.db.conn.execute("SELECT primary_node FROM optional_ha_owner WHERE id=1").fetchone()
        if row and getattr(manager,"_optional_policy_lookup_failed",False):
            return "[policy unavailable]"
        return row["primary_node"] if row else None
    except Exception:
        return "[ownership unavailable]" if getattr(manager,"_optional_policy_seen",False) else None
