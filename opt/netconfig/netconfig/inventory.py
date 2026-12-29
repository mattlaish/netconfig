"""
inventory.py -- Device inventory + groups over the shared DB connection.

Credentials are never stored here -- only a reference (`secret_ref`) into the
encrypted vault, so the inventory carries no secret material and backs up freely.

v2 adds device groups and a target resolver: bulk automation, compliance runs,
and the approval workflow all describe their target as (kind, value) where kind
is one of device|group|tag|all. `resolve_target` turns that into a device list,
so every feature shares one consistent notion of "which devices".
"""

import contextlib
import json
import time

from .history_policy import history_space_available


def _identity_write(fn):
    """Serialize identity/assignment edits against site projection across nodes."""
    from functools import wraps
    @wraps(fn)
    def wrapped(self, *args, **kwargs):
        conn = self._conn
        from .site_snmp_controller import write_transaction
        from . import site_roster
        with write_transaction(conn):
            tracked = site_roster.recording_enabled(conn)
            old_name = kwargs.get("name", args[0] if args else "")
            new_name = args[1] if fn.__name__ == "rename" and len(args)>1 else kwargs.get("new", old_name)
            if fn.__name__ == "rename":
                old_name = kwargs.get("old", old_name)
            prior_site = site_roster.owner(conn, old_name) if tracked else None
            before = self.get(old_name)
            prior_config_identity = None
            if before and fn.__name__ in {"rename", "delete"}:
                from .monitor_checks import identity_metadata
                prior_config_identity = identity_metadata(conn, old_name)
            result = fn(self, *args, **kwargs)
            after = self.get(new_name)
            if fn.__name__ == "upsert" and after:
                from .monitor_checks import sync_inventory_config
                sync_inventory_config(conn, before, after)
            if prior_config_identity is not None:
                from .monitor_checks import identity_metadata, record_identity_changes
                if fn.__name__ == "rename":
                    record_identity_changes(conn, old_name, prior_config_identity,
                                            identity_metadata(conn, new_name), renamed_to=new_name)
                else:
                    remaining = identity_metadata(conn, old_name)
                    if remaining != {}:
                        raise ValueError("Deleted device retained monitor configuration identity.")
                    record_identity_changes(conn, old_name, prior_config_identity, remaining)
            if before and (old_name != new_name or not after or any(before.get(k)!=after.get(k) for k in ('host','enabled'))):
                from .ping_observers import revoke_device
                revoke_device(conn,old_name)
                # A reviewed group-maintenance scope must not revive on name/host reuse.
                conn.execute("UPDATE maintenance_windows SET cancelled_by='inventory-change',cancelled_ts=? "
                             "WHERE device=? AND policy_batch<>'' AND cancelled_ts IS NULL",(time.time(),old_name))
                if old_name != new_name:
                    revoke_device(conn,new_name)
            if tracked:
                site_roster.inventory_changed(conn, fn.__name__, old_name, new_name, prior_site)
            return result
    return wrapped


_FIELDS = ["name", "host", "port", "platform", "device_type", "secret_ref", "enable_ref",
           "use_key", "legacy", "scrub", "enabled", "tags", "notes",
           "snmp_version", "snmp_ref", "netflow", "monitor_ports", "monitor_urls",
           "config_collect_command"]


class Inventory:
    def __init__(self, conn):
        self._conn = conn

    # ---- devices ---------------------------------------------------------
    @_identity_write
    def upsert(self, **kw):
        name = kw["name"]
        if kw.get("_editor_guard") is not None:
            from .monitor_checks import require_editor_write_snapshot
            require_editor_write_snapshot(self._conn, kw["_editor_guard"], name,
                                          create_only=bool(kw.get("create_only")))
        now = time.time()
        existing = self.get(name)
        if existing and kw.get("create_only"):
            raise ValueError("A device with this name already exists.")
        data = {k: kw.get(k) for k in _FIELDS}
        if isinstance(data.get("tags"), (list, tuple)):
            data["tags"] = json.dumps(list(data["tags"]))
        for b in ("use_key", "legacy", "scrub", "enabled", "netflow"):
            if data.get(b) is not None:
                data[b] = int(bool(data[b]))
        if existing:
            merged = dict(existing)
            for k, v in data.items():
                if v is not None:
                    merged[k] = v
            merged["updated"] = now
            if isinstance(merged.get("tags"), (list, tuple)):
                merged["tags"] = json.dumps(list(merged["tags"]))
            for b in ("use_key", "legacy", "scrub", "enabled", "netflow"):
                merged[b] = int(bool(merged.get(b)))
            cols = ", ".join(f"{k}=?" for k in _FIELDS + ["updated"])
            self._conn.execute(f"UPDATE devices SET {cols} WHERE name=?",
                               tuple(merged[k] for k in _FIELDS + ["updated"]) + (name,))
            if any(existing.get(k)!=merged.get(k) for k in ("host","enabled","snmp_version","snmp_ref")):
                self._conn.execute("UPDATE channel_sensors SET result_revision='' "
                    "WHERE device=? AND sensor_type='interface.status'",(name,))
        else:
            if data.get("host") is None:
                raise ValueError("host is required for a new device")
            if data.get("port") is None:
                data["port"] = 22
            if data.get("platform") is None:
                data["platform"] = "generic"
            if not data.get("device_type"):
                data["device_type"] = "network"
            if not data.get("tags"):
                data["tags"] = "[]"
            if data.get("notes") is None:
                data["notes"] = ""
            if data.get("snmp_version") is None:
                data["snmp_version"] = ""
            if data.get("monitor_ports") is None:
                data["monitor_ports"] = ""
            if data.get("monitor_urls") is None:
                data["monitor_urls"] = ""
            if data.get("config_collect_command") is None:
                data["config_collect_command"] = ""
            for b in ("use_key", "legacy", "scrub", "netflow"):
                data[b] = int(bool(data.get(b)))
            data["enabled"] = 0 if data.get("enabled") in (0, False) else 1
            data["created"] = now
            data["updated"] = now
            cols = ", ".join(_FIELDS + ["created", "updated"])
            ph = ", ".join("?" for k in _FIELDS + ["created", "updated"])
            self._conn.execute(f"INSERT INTO devices ({cols}) VALUES ({ph})", tuple(data[k] for k in _FIELDS + ["created", "updated"]))
        self._conn.commit()

    @_identity_write
    def update_operator_fields(self, name, *, enabled=None, add_tags=()):
        """Update only selected inventory fields; tag additions use compare-and-swap."""
        if enabled is not None:
            result = self._conn.execute(
                "UPDATE devices SET enabled=?,updated=? WHERE name=?",
                (int(bool(enabled)), time.time(), name))
            self._conn.commit()
            if not result.rowcount:
                raise ValueError("Device no longer exists.")
            return
        for _ in range(5):
            row = self._conn.execute("SELECT tags FROM devices WHERE name=?", (name,)).fetchone()
            if row is None:
                raise ValueError("Device no longer exists.")
            before = row["tags"] or ""
            try:
                tags = json.loads(before) if before else []
            except json.JSONDecodeError:
                tags = []
            updated = list(dict.fromkeys(tags + list(add_tags)))
            result = self._conn.execute(
                "UPDATE devices SET tags=?,updated=? WHERE name=? AND COALESCE(tags,'')=?",
                (json.dumps(updated), time.time(), name, before))
            self._conn.commit()
            if result.rowcount:
                return
        raise ValueError("Device changed while adding tags. Retry this device.")

    def get(self, name):
        r = self._conn.execute("SELECT * FROM devices WHERE name=?", (name,)).fetchone()
        return self._row(r) if r else None

    def _has_table(self, name):
        sql = ("SELECT 1 FROM information_schema.tables WHERE table_schema=current_schema() AND table_name=?"
               if getattr(self._conn, "dialect", "sqlite") == "postgres" else
               "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?")
        return bool(self._conn.execute(sql, (name,)).fetchone())

    @_identity_write
    def rename(self, old, new):
        """Rename a device and cascade to all current-state tables. Historical
        rows (job_results, change_requests) keep the old name on purpose."""
        if not self.get(old):
            raise KeyError(old)
        if self.get(new):
            raise ValueError(f"a device named '{new}' already exists")
        lock = getattr(self._conn, "lock", None)
        with (lock if lock is not None else contextlib.nullcontext()):
            for tbl, col in (("devices", "name"), ("device_facts", "device"),
                             ("interface_stats", "device"), ("interface_samples", "device"),
                             ("runs", "device"), ("group_members", "device_name"),
                             ("routing_neighbors", "device"), ("path_traces", "device"),
                             ("ip_mac_history", "device"), ("ip_mac_changes", "device"),
                             ("firmware_plans", "device"), ("compliance_exceptions", "device"),
                             ("device_merges", "keep"), ("device_merges", "duplicate")):
                self._conn.execute(f"UPDATE {tbl} SET {col}=? WHERE {col}=?", (new, old))
            # DSC-04: keep merged-into:<keep> tags aligned when the kept device is renamed.
            old_tag, new_tag = f"merged-into:{old}", f"merged-into:{new}"
            for trow in self._conn.execute("SELECT name, tags FROM devices WHERE tags LIKE ?", (f"%{old_tag}%",)).fetchall():
                try:
                    tlist = json.loads(trow["tags"] or "[]")
                except json.JSONDecodeError:
                    continue
                if isinstance(tlist, list) and old_tag in tlist:
                    updated_tags = [new_tag if t == old_tag else t for t in tlist]
                    self._conn.execute("UPDATE devices SET tags=? WHERE name=?", (json.dumps(updated_tags), trow["name"]))
            # Cascade additional current-state / evidence tables when present.
            for opt_tbl in ("topology_device_identity", "topology_interface_identity",
                            "mib_values", "mib_poll_status", "arp_entries", "mac_table",
                            "ip_neighbors", "vlan_fdb", "l2_neighbors",
                            "l3_route_observations", "l3_interface_observations", "l3_collection_state",
                            "interface_counter_state", "monitor_device_policies",
                            "monitor_notification_pauses", "monitor_stop_holds",
                            "monitor_scoped_stop_holds", "monitor_current_results",
                            "protocol_profiles", "alert_rules",
                            "device_model_bindings", "telemetry_subscriptions",
                            "fleet_campaign_targets", "structured_change_transactions"):
                if self._has_table(opt_tbl):
                    self._conn.execute(f"UPDATE {opt_tbl} SET device=? WHERE device=?", (new, old))
            # INV-03 history keeps the MAC history but follows the device name.
            self._conn.execute("UPDATE endpoint_sightings SET device=? WHERE device=?", (new, old))
            self._conn.execute("UPDATE endpoint_moves SET from_device=? WHERE from_device=?", (new, old))
            self._conn.execute("UPDATE endpoint_moves SET to_device=? WHERE to_device=?", (new, old))
            # Inventory also runs without SensorEngine (CLI/selftest/low-level
            # consumers); do not require the optional Sensor snapshot schema.
            sensor_table = ("SELECT 1 FROM information_schema.tables WHERE table_schema=current_schema() AND table_name='sensors'"
                            if getattr(self._conn,"dialect","sqlite")=="postgres" else
                            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='sensors'")
            if self._conn.execute(sensor_table).fetchone():
                from .sensor import rename_scalar_history
                rename_scalar_history(self._conn, old, new)
                self._conn.execute("UPDATE sensors SET device=? WHERE device=?",(new,old))
            self._conn.execute("UPDATE operational_alerts SET device=?,correlation_key=? WHERE correlation_key=?",
                               (new,"sensor:network.ping|"+new+"|icmp","sensor:network.ping|"+old+"|icmp"))
            for alert in self._conn.execute(
                    "SELECT id,correlation_key FROM operational_alerts WHERE device=? AND state IN ('OPEN','ACKNOWLEDGED')",(old,)).fetchall():
                key=alert["correlation_key"]
                kinds=("service.port_state","application.http_status","application.response_time","application.tls_valid","application.tls_expiry")
                observed_kind=key[len("sensor:"):].split("|",1)[0] if key.startswith("sensor:") else ""
                vendor_kind=self._conn.execute(
                    "SELECT 1 FROM sensors WHERE device=? AND sensor_type=? AND substr(source,1,15)='vendor-profile:' LIMIT 1",
                    (new,observed_kind)).fetchone() if observed_kind else None
                if observed_kind.startswith(("vendor.","snmp.host.","interface.")) or vendor_kind:
                    kinds += (observed_kind,)
                for kind in kinds:
                    prefix="sensor:"+kind+"|"+old+"|"
                    if key.startswith(prefix):
                        self._conn.execute("UPDATE operational_alerts SET device=?,correlation_key=? WHERE id=?",
                                           (new,"sensor:"+kind+"|"+new+"|"+key[len(prefix):],alert["id"]))
                        break
            site_table=("SELECT 1 FROM information_schema.tables WHERE table_schema=current_schema() AND table_name='site_device_assignments'"
                        if getattr(self._conn,"dialect","sqlite")=="postgres" else
                        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='site_device_assignments'")
            if self._conn.execute(site_table).fetchone():
                self._conn.execute("UPDATE site_device_assignments SET device=? WHERE device=?",(new,old))
                for tbl in ("site_snmp_projection","site_snmp_observations","site_snmp_pending"):
                    sql = ("SELECT 1 FROM information_schema.tables WHERE table_schema=current_schema() AND table_name=?"
                           if getattr(self._conn,"dialect","sqlite")=="postgres" else
                           "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?")
                    if self._conn.execute(sql,(tbl,)).fetchone():
                        self._conn.execute(f"UPDATE {tbl} SET device=? WHERE device=?",(new,old))
            self._conn.commit()

    @_identity_write
    def delete(self, name):
        self._conn.execute("DELETE FROM devices WHERE name=?", (name,))
        self._conn.execute("DELETE FROM group_members WHERE device_name=?", (name,))
        self._conn.execute("DELETE FROM protocol_profiles WHERE device=?", (name,))
        self._conn.execute("DELETE FROM routing_neighbors WHERE device=?", (name,))
        self._conn.execute("DELETE FROM path_traces WHERE device=?", (name,))
        self._conn.execute("DELETE FROM ip_mac_history WHERE device=?", (name,))
        self._conn.execute("DELETE FROM ip_mac_changes WHERE device=?", (name,))
        # CFG-04: an exception for a deleted device must not pass to a new device of the same name.
        now_ts = time.time()
        self._conn.execute("UPDATE compliance_exceptions SET revoked_ts=?, revoked_by='device deleted' "
                           "WHERE device=? AND revoked_ts IS NULL", (now_ts, name))
        # DSC-04: close active merges referencing a deleted device so a future device with the same name is unaffected.
        self._conn.execute("UPDATE device_merges SET undone_ts=?, undone_by='device deleted' "
                           "WHERE (duplicate=? OR keep=?) AND undone_ts IS NULL", (now_ts, name, name))
        # Clear live/current state and device-bound policies/holds so a future device
        # created with the same name cannot inherit stale operational state.
        # Historical/audit records (runs, job_results, change_requests, alerts,
        # operational_alerts, endpoint_sightings/moves) are intentionally retained.
        for live_tbl in ("device_facts", "interface_stats", "interface_counter_state",
                         "mib_values", "mib_poll_status", "topology_device_identity",
                         "topology_interface_identity", "arp_entries", "mac_table",
                         "ip_neighbors", "vlan_fdb", "l2_neighbors", "l3_collection_state",
                         "monitor_device_policies", "monitor_stop_holds",
                         "monitor_scoped_stop_holds", "monitor_notification_pauses",
                         "monitor_current_results", "device_model_bindings",
                         "alert_rules", "telemetry_subscriptions"):
            if self._has_table(live_tbl):
                self._conn.execute(f"DELETE FROM {live_tbl} WHERE device=?", (name,))
        self._conn.commit()

    def all(self, only_enabled=False):
        q = "SELECT * FROM devices"
        if only_enabled:
            q += " WHERE enabled=1"
        q += " ORDER BY name"
        return [self._row(r) for r in self._conn.execute(q).fetchall()]

    @staticmethod
    def _row(r):
        d = dict(r)
        try:
            d["tags"] = json.loads(d.get("tags") or "[]")
        except json.JSONDecodeError:
            d["tags"] = []
        for b in ("use_key", "legacy", "scrub", "enabled", "netflow"):
            d[b] = bool(d.get(b))
        return d

    # ---- groups ----------------------------------------------------------
    def add_group(self, name, description=""):
        from .site_snmp_controller import write_transaction
        with write_transaction(self._conn):
            # UPDATE instead of REPLACE: SQLite REPLACE deletes the group and
            # would cascade away its explicit inheritance policy.
            self._conn.execute(
                "INSERT INTO groups(name,description,created) VALUES(?,?,?) "
                "ON CONFLICT(name) DO UPDATE SET description=excluded.description",
                (name, description, time.time()))

    def delete_group(self, name):
        from .site_snmp_controller import write_transaction
        with write_transaction(self._conn):
            if (self._conn.execute("SELECT 1 FROM monitor_group_policies WHERE name=? OR parent_name=?",(name,name)).fetchone()
                    or self._conn.execute("SELECT 1 FROM monitor_device_policies WHERE group_name=?",(name,)).fetchone()):
                raise ValueError("Detach explicit inheritance policies before deleting this group.")
            self._conn.execute("DELETE FROM groups WHERE name=?", (name,))
            self._conn.execute("DELETE FROM group_members WHERE group_name=?", (name,))

    def groups(self):
        rows = self._conn.execute("SELECT * FROM groups ORDER BY name").fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["members"] = self.group_members(d["name"])
            out.append(d)
        return out

    def group_members(self, name):
        rows = self._conn.execute(
            "SELECT device_name FROM group_members WHERE group_name=? ORDER BY device_name",
            (name,)).fetchall()
        return [r["device_name"] for r in rows]

    def set_group_members(self, name, devices):
        from .site_snmp_controller import write_transaction
        with write_transaction(self._conn):
            selected=set(devices)
            bindings=self._conn.execute("SELECT device FROM monitor_device_policies WHERE group_name=?",(name,)).fetchall()
            if any(r["device"] not in selected for r in bindings):
                raise ValueError("Detach explicit inheritance policies before removing group membership.")
            self._conn.execute("DELETE FROM group_members WHERE group_name=?", (name,))
            for d in devices:
                self._conn.execute(
                    "INSERT OR IGNORE INTO group_members (group_name, device_name) VALUES (?,?)",
                    (name, d))

    def add_to_group(self, name, device):
        from .site_snmp_controller import write_transaction
        with write_transaction(self._conn):
            self._conn.execute(
                "INSERT OR IGNORE INTO group_members (group_name, device_name) VALUES (?,?)",
                (name, device))

    # ---- target resolution ----------------------------------------------
    def resolve_target(self, kind, value, only_enabled=True):
        """Return a list of device dicts for a (kind, value) target spec.
        kind: device | group | tag | all."""
        kind = (kind or "all").lower()
        if kind == "all":
            return self.all(only_enabled=only_enabled)
        if kind == "device":
            names = [v.strip() for v in value.replace(",", " ").split() if v.strip()]
            out = []
            for n in names:
                d = self.get(n)
                if d and (d["enabled"] or not only_enabled):
                    out.append(d)
            return out
        if kind == "group":
            names = self.group_members(value)
            out = []
            for n in names:
                d = self.get(n)
                if d and (d["enabled"] or not only_enabled):
                    out.append(d)
            return out
        if kind == "tag":
            out = []
            for d in self.all(only_enabled=only_enabled):
                if value in d["tags"]:
                    out.append(d)
            return out
        raise ValueError(f"unknown target kind {kind!r}")

    # ---- run log ---------------------------------------------------------
    def log_run(self, device, ok, changed=False, message=""):
        self._conn.execute(
            "INSERT INTO runs (device, ts, ok, changed, message) VALUES (?,?,?,?,?)",
            (device, time.time(), int(ok), int(changed), message))
        self._conn.commit()

    def recent_runs(self, limit=100, device=None, offset=0):
        offset = max(0, int(offset))
        if device:
            rows = self._conn.execute(
                "SELECT * FROM runs WHERE device=? ORDER BY ts DESC, id DESC LIMIT ? OFFSET ?",
                (device, limit, offset)).fetchall()
        else:
            rows = self._conn.execute(
                "SELECT * FROM runs ORDER BY ts DESC, id DESC LIMIT ? OFFSET ?", (limit, offset)).fetchall()
        return [dict(r) for r in rows]

    # ---- SNMP facts ------------------------------------------------------
    def set_facts(self, device, **f):
        f.setdefault("last_polled", time.time())
        cols = ["reachable", "sysname", "sysdescr", "sysobjectid", "uptime",
                "contact", "location", "last_polled", "error"]
        vals = {c: f.get(c) for c in cols}
        vals["reachable"] = int(bool(vals.get("reachable")))
        for c in ("sysname", "sysdescr", "sysobjectid", "uptime", "contact",
                  "location", "error"):
            if vals.get(c) is None:
                vals[c] = ""
        vals["device"] = device
        placeholders = ", ".join(["device"] + cols)
        binds = ", ".join("?" for _ in ["device"] + cols)
        self._conn.execute(
            f"INSERT OR REPLACE INTO device_facts ({placeholders}) VALUES ({binds})",
            tuple(vals[c] for c in ["device"] + cols))
        self._conn.commit()

    def get_facts(self, device):
        r = self._conn.execute(
            "SELECT * FROM device_facts WHERE device=?", (device,)).fetchone()
        return dict(r) if r else None

    def all_facts(self):
        rows = self._conn.execute("SELECT * FROM device_facts").fetchall()
        return {r["device"]: dict(r) for r in rows}

    def get_by_host(self, host):
        """Look up a single device by host/IP (case-insensitive) with one query.

        Used on the syslog/SNMP-trap ingestion hot path, so it must not scan and
        re-parse the whole device table per packet."""
        needle = str(host or "").strip()
        if not needle:
            return None
        r = self._conn.execute(
            "SELECT * FROM devices WHERE LOWER(host)=LOWER(?) ORDER BY name LIMIT 1",
            (needle,)).fetchone()
        return self._row(r) if r else None

    # ---- SNMP interface stats -------------------------------------------
    def set_interfaces(self, device, rows, history_seconds=1800, *,
                       observed_at=None, source_identity="", max_gap_seconds=900, prior_states=None, exact_identity=False, positive_only=False, history_report=None, history_allowed=True):
        """Atomically save actual interface evidence and bounded derived rates."""
        from .interface_counters import derive, integer
        now=time.time() if observed_at is None else float(observed_at)
        import math
        if not math.isfinite(now) or now<0 or now>time.time()+30:
            raise ValueError("Invalid interface observation time")
        if not isinstance(max_gap_seconds,(int,float)) or not math.isfinite(max_gap_seconds) or not 1<=max_gap_seconds<=259200:
            raise ValueError("Invalid interface interval budget")
        rows=list(rows)
        if len(rows)>4096 or len({str(r.get("ifindex")) for r in rows})!=len(rows):
            raise ValueError("Interface collection is oversized or has duplicate indexes")
        if positive_only:
            from .site_snmp_quality import interface_core
            if not exact_identity or not source_identity or not rows or not all(interface_core(r) for r in rows):
                raise ValueError('Positive-only interface projection requires complete typed resource evidence')
        written=[]
        skipped_history=0
        save_history=history_allowed and history_space_available(self._conn)
        if not save_history and getattr(self._conn,"strict_site_projection",False):
            raise RuntimeError("Site SNMP history reserve unavailable")
        lock=getattr(self._conn,"lock",None)
        with (lock if lock is not None else contextlib.nullcontext()):
            previous={r["ifindex"]:json.loads(r["payload"]) for r in self._conn.execute(
                "SELECT ifindex,payload FROM interface_counter_state WHERE device=?",(device,)).fetchall()}
            if previous and now<=max(r["ts"] for r in previous.values()):
                return []  # Never overwrite newer evidence or duplicate a batch.
            if positive_only:
                # A retained omitted row is evidence, never a predecessor for
                # a new rate. Only the immediately preceding batch can qualify.
                newest = max((r['ts'] for r in previous.values()), default=None)
                if len(set(previous) | {str(r['ifindex']) for r in rows}) > 4096:
                    raise RuntimeError('Retained interface inventory exceeds safe projection limit')
                previous = {idx: state for idx, state in previous.items() if state['ts'] == newest}
            if prior_states is not None:
                previous = prior_states
            prepared=[]
            for row in rows:
                idx=str(row.get("ifindex"))
                if not idx.isdigit() or not 1<=int(idx)<=2**31-1:
                    raise ValueError("Invalid interface index")
                state=derive(row,previous.get(idx),now,source=source_identity,max_gap=max_gap_seconds,exact_identity=exact_identity)
                prepared.append((idx,row,state))
            # PostgreSQL only allows SAVEPOINT inside a transaction block.
            outer=(self._conn.transaction() if getattr(self._conn,"dialect","sqlite")=="postgres"
                   and not getattr(self._conn,"_transaction_depth",0) else contextlib.nullcontext())
            with outer:
                self._conn.execute("SAVEPOINT interface_collection")
                try:
                    if positive_only:
                        for idx, _, _ in prepared:
                            self._conn.execute("DELETE FROM interface_stats WHERE device=? AND ifindex=?",(device,idx))
                            self._conn.execute("DELETE FROM interface_counter_state WHERE device=? AND ifindex=?",(device,idx))
                    else:
                        self._conn.execute("DELETE FROM interface_stats WHERE device=?",(device,))
                        self._conn.execute("DELETE FROM interface_counter_state WHERE device=?",(device,))
                    for idx,row,state in prepared:
                        in_bps=state["rates"]["in_octets"]
                        out_bps=state["rates"]["out_octets"]
                        self._conn.execute(
                            "INSERT INTO interface_stats(device,ifindex,descr,admin,oper,speed,"
                            "in_octets,out_octets,in_errors,out_errors,in_bps,out_bps,ts) "
                            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                            (device,idx,str(row.get("descr") or "")[:512],str(row.get("admin") or ""),
                             str(row.get("oper") or ""),state["speed"],
                             integer(row.get("in_octets"),32) or 0,integer(row.get("out_octets"),32) or 0,
                             integer(row.get("in_errors"),32) or 0,integer(row.get("out_errors"),32) or 0,
                             in_bps,out_bps,now))
                        self._conn.execute(
                            "INSERT INTO interface_counter_state(device,ifindex,ts,payload) VALUES(?,?,?,?)",
                            (device,idx,now,json.dumps(state,separators=(",",":"),allow_nan=False)))
                        if in_bps is not None or out_bps is not None:
                            if save_history:
                                self._conn.execute(
                                    "INSERT INTO interface_samples(device,ifindex,ts,in_bps,out_bps) VALUES(?,?,?,?,?)",
                                    (device,idx,now,in_bps,out_bps))
                                written.append((idx,row.get("descr",""),in_bps,out_bps,now))
                            else:
                                skipped_history+=1
                except Exception:
                    self._conn.execute("ROLLBACK TO SAVEPOINT interface_collection")
                    self._conn.execute("RELEASE SAVEPOINT interface_collection")
                    raise
                self._conn.execute("RELEASE SAVEPOINT interface_collection")
            self._conn.commit()
        if history_report is not None:
            history_report.update(available=bool(save_history),skipped=skipped_history)
        return written

    def get_samples(self, device, since=None, bucket_seconds=None):
        """Return {ifindex: {descr, points: [[ts, in_bps, out_bps], ...]}}."""
        from .history_policy import history_since
        since = history_since(since)
        args = [device]
        q = "SELECT * FROM interface_samples WHERE device=?"
        if since is not None:
            q += " AND ts >= ?"
            args.append(since)
        if bucket_seconds:
            bucket = max(1, int(bucket_seconds))
            q = ("SELECT ifindex, CAST(ts / ? AS INTEGER) * ? AS ts, "
                 "AVG(in_bps) AS in_bps, AVG(out_bps) AS out_bps "
                 "FROM interface_samples WHERE device=? AND ts>=? "
                 "GROUP BY ifindex, CAST(ts / ? AS INTEGER)")
            args = [bucket, bucket, device, since, bucket]
        q += " ORDER BY ts"
        descrs = {r["ifindex"]: r["descr"] for r in self._conn.execute(
            "SELECT ifindex, descr FROM interface_stats WHERE device=?", (device,))}
        out = {}
        for r in self._conn.execute(q, args):
            idx = r["ifindex"]
            d = out.setdefault(idx, {"descr": descrs.get(idx, idx), "points": []})
            d["points"].append([r["ts"], r["in_bps"], r["out_bps"]])
        return out

    def get_interfaces(self, device):
        lock=getattr(self._conn,"lock",None)
        with (lock if lock is not None else contextlib.nullcontext()):
            rows = self._conn.execute(
                "SELECT * FROM interface_stats WHERE device=?", (device,)).fetchall()
            states={r["ifindex"]:json.loads(r["payload"]) for r in self._conn.execute(
                "SELECT ifindex,payload FROM interface_counter_state WHERE device=?",(device,)).fetchall()}
            def _key(r):
                try:
                    return int(r["ifindex"])
                except (ValueError, TypeError):
                    return 0
            return [dict(r, counter_state=states.get(r["ifindex"])) for r in sorted(rows, key=_key)]

    def interface_counts(self):
        """Return {device: (up_count, total_count)} for the fleet."""
        out = {}
        for r in self._conn.execute(
                "SELECT device, oper, COUNT(*) c FROM interface_stats GROUP BY device, oper"):
            up, tot = out.get(r["device"], (0, 0))
            tot += r["c"]
            if r["oper"] == "up":
                up += r["c"]
            out[r["device"]] = (up, tot)
        return out
