"""Versioned setup snapshots. Templates create devices; they never inherit changes."""
from __future__ import annotations

import csv
import hashlib
import io
import ipaddress
import json
import secrets
import sqlite3
from pathlib import Path
import time

from .optional_features import require
from . import template_catalog

PRESETS = {
    'router': ('network', 'router'), 'switch': ('network','switch'),
    'firewall': ('network','firewall'), 'linux': ('system','linux'),
    'windows': ('system','windows'), 'application': ('application','application'),
}

FIELDS = ("port", "platform", "device_type", "secret_ref", "enable_ref", "use_key",
          "legacy", "scrub", "tags", "snmp_version", "snmp_ref", "netflow",
          "monitor_ports", "monitor_urls", "config_collect_command")


def starter_data(preset):
    """Exact existing credential-free disabled setup; review choices cannot alter it."""
    kind, tag = PRESETS[preset]
    data = dict.fromkeys(FIELDS)
    data.update(port=22,platform='generic',device_type=kind,secret_ref='',enable_ref='',use_key=False,
                legacy=False,scrub=True,tags=[tag],snmp_version='',snmp_ref='',netflow=False,
                monitor_ports='',monitor_urls='',config_collect_command='',enabled=False)
    return data


def validated_review_pack(data):
    if 'review_pack' not in data:
        return None
    pack = template_catalog.saved_selection(data['review_pack'])
    expected = dict(starter_data(pack['preset']), review_pack=pack)
    # JSON comparison preserves strict value types (False is not integer 0).
    if json.dumps(data, sort_keys=True) != json.dumps(expected, sort_keys=True):
        raise ValueError('Saved review pack is not a disabled credential-free starter; review refused.')
    return pack


_TEMPLATE_DDL = ("CREATE TABLE device_setup_templates ("
                 "name TEXT PRIMARY KEY, revision TEXT NOT NULL, data TEXT NOT NULL, updated DOUBLE PRECISION NOT NULL)")


def contains_local_data(conn):
    """A portable copy must not silently omit any saved setup snapshot."""
    from .local_channel_batches import contains_local_data as batch_data
    if batch_data(conn):
        return True
    from .local_resource_associations import contains_local_data as association_data
    if association_data(conn):
        return True
    from .local_policy_drafts import contains_local_data as draft_data
    if draft_data(conn):
        return True
    from .local_support_lifecycle import contains_local_data as lifecycle_data
    if lifecycle_data(conn):
        return True
    row = conn.execute("SELECT type,sql FROM sqlite_master WHERE name='device_setup_templates' COLLATE NOCASE").fetchone()
    if row is None:
        if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='audit'").fetchone() and conn.execute(
            "SELECT 1 FROM audit WHERE action IN ('device_template_save','device_template_preset') LIMIT 1").fetchone():
            raise RuntimeError('Saved template table missing despite retained audit; backend switch refused.')
        return False
    if row[0] != 'table' or row[1] != _TEMPLATE_DDL:
        raise RuntimeError('Saved template storage contract missing or changed; backend switch refused.')
    return bool(conn.execute('SELECT 1 FROM device_setup_templates LIMIT 1').fetchone())


def file_contains_local_data(path):
    path = Path(path)
    if not path.exists():
        return False
    try:
        conn = sqlite3.connect(path.resolve().as_uri()+'?mode=ro', uri=True, timeout=2)
        try:
            return contains_local_data(conn)
        finally:
            conn.close()
    except sqlite3.Error as exc:
        raise RuntimeError('Saved template storage could not be verified.') from exc


def decode_saved_template(text):
    """Reject unreadable snapshots and invalid review packs before use or display."""
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError('Duplicate saved template field.')
            result[key] = value
        return result
    def invalid_constant(value):
        raise ValueError('Invalid saved template constant.')
    try:
        if not isinstance(text, str) or len(text.encode()) > 32768:
            raise ValueError('Invalid saved template size.')
        data = json.loads(text, object_pairs_hook=unique, parse_constant=invalid_constant)
        if not isinstance(data, dict):
            raise ValueError('Invalid saved template object.')
    except (ValueError, RecursionError, UnicodeError) as exc:
        raise ValueError('Invalid saved template; review refused.') from exc
    validated_review_pack(data)
    return data


class DeviceTemplates:
    def __init__(self, manager):
        self.manager = manager
        self.conn = manager.db.conn

    def _ready(self):
        require(self.manager, "device_templates")
        self.conn.execute(_TEMPLATE_DDL.replace('CREATE TABLE ', 'CREATE TABLE IF NOT EXISTS ', 1))
        self.conn.commit()

    def all(self):
        self._ready()
        return [dict(row) for row in self.conn.execute(
            "SELECT name,revision,data,updated FROM device_setup_templates ORDER BY name").fetchall()]

    def get(self, name):
        self._ready()
        row = self.conn.execute("SELECT * FROM device_setup_templates WHERE name=?", (name,)).fetchone()
        if not row:
            raise ValueError("Template no longer exists.")
        return dict(row)

    def save_from_device(self, name, device, actor, *, include_ping=False):
        self._ready()
        name = str(name).strip()
        if not name or len(name) > 100 or any(ord(c) < 32 for c in name):
            raise ValueError("Enter a template name up to 100 characters.")
        dev = self.manager.inv.get(device)
        if not dev:
            raise ValueError("Choose an existing device to copy its setup.")
        data = {key: dev.get(key) for key in FIELDS}
        if include_ping:
            require(self.manager,'icmp_checks')
            profile=self.conn.execute('SELECT packets,interval_seconds,timeout_ms FROM ping_checks WHERE device=?',(device,)).fetchone()
            if not profile:
                raise ValueError('Save an explicit Ping profile on the source device first.')
            data['ping_profile']=dict(profile,enabled=False)
            self._ping_profile(data)
        urls=str(dev.get("monitor_urls") or "")
        from urllib.parse import urlsplit,parse_qsl
        from .appmon import parse_targets
        sensitive={"token","access_token","password","secret","api_key","apikey","authorization"}
        for url,_ in parse_targets(urls):
            parsed=urlsplit(url)
            if parsed.username or parsed.password or any(k.lower() in sensitive for k,v in parse_qsl(parsed.query)):
                raise ValueError("This setup contains credentials in an application URL. Remove embedded passwords or tokens before saving a template.")
        if "application" in str(dev.get("device_type") or "").split(","):
            from .web_forms import copied_monitor_urls
            data["monitor_urls"] = copied_monitor_urls(dev.get("monitor_urls") or "", dev["host"], "{host}")
        body = json.dumps(data, sort_keys=True)
        if len(body.encode()) > 32768:
            raise ValueError("This device setup is too large for a template.")
        revision = secrets.token_hex(16)
        from .site_snmp_controller import write_transaction
        with write_transaction(self.conn):
            existing = self.conn.execute('SELECT data,revision FROM device_setup_templates WHERE name=?',(name,)).fetchone()
            if existing:
                if 'review_pack' in decode_saved_template(existing['data']):
                    raise ValueError('Saved review pack cannot be overwritten by a device snapshot; choose another name.')
                # Preserve the legacy overwrite contract for ordinary snapshots only.
                cur = self.conn.execute('UPDATE device_setup_templates SET revision=?,data=?,updated=? WHERE name=? AND revision=?',
                                        (revision,body,time.time(),name,existing['revision']))
                if cur.rowcount != 1:
                    raise ValueError('Template changed. Reload before saving.')
            else:
                if self.conn.execute('SELECT COUNT(*) AS n FROM device_setup_templates').fetchone()['n'] >= 100:
                    raise ValueError('Keep at most 100 setup templates.')
                self.conn.execute('INSERT INTO device_setup_templates(name,revision,data,updated) VALUES(?,?,?,?)',
                                  (name,revision,body,time.time()))
            self.manager.db.audit(actor, "device_template_save", name, "Setup snapshot saved; no devices changed.")
        return revision

    def save_preset(self, name, preset, actor, *, capabilities=None):
        """Create a reviewed setup starting point, never auto-enable probing."""
        from .site_snmp_controller import write_transaction
        self._ready()
        name = str(name).strip()
        if not name or len(name)>100 or any(ord(c)<32 for c in name) or preset not in PRESETS:
            raise ValueError('Choose a known preset and enter a template name up to 100 characters.')
        data = starter_data(preset)
        if capabilities is not None:
            data['review_pack'] = template_catalog.selection(preset, capabilities)
            validated_review_pack(data)
        revision=secrets.token_hex(16)
        with write_transaction(self.conn):
            if self.conn.execute('SELECT 1 FROM device_setup_templates WHERE name=?',(name,)).fetchone():
                raise ValueError('Template already exists; choose another name.')
            if self.conn.execute('SELECT COUNT(*) AS n FROM device_setup_templates').fetchone()['n']>=100:
                raise ValueError('Keep at most 100 setup templates.')
            self.conn.execute('INSERT INTO device_setup_templates(name,revision,data,updated) VALUES(?,?,?,?)',
                              (name,revision,json.dumps(data,sort_keys=True),time.time()))
            self.manager.db.audit(actor,'device_template_preset',name,'Disabled credential-free '+preset+' snapshot; no devices changed.' + (' Review-only items: '+str(len(data['review_pack']['selected']))+'.' if 'review_pack' in data else ''))
        return revision

    def delete(self, name, revision, actor):
        self._ready()
        from .site_snmp_controller import write_transaction
        with write_transaction(self.conn):
            row = self.conn.execute('SELECT data FROM device_setup_templates WHERE name=? AND revision=?',(name,revision)).fetchone()
            if not row:
                raise ValueError("Template changed. Reload before deleting.")
            decode_saved_template(row['data'])  # invalid records remain for recovery, not deletion
            cur = self.conn.execute("DELETE FROM device_setup_templates WHERE name=? AND revision=?", (name, revision))
            if cur.rowcount != 1:
                raise ValueError("Template changed. Reload before deleting.")
            self.manager.db.audit(actor, "device_template_delete", name, "Existing devices kept.")

    def _ping_profile(self,data):
        # Opt-in snapshot of configuration only. Never copy the enabled flag,
        # a source assignment, credentials, history or Observer grants.
        if 'ping_profile' not in data:
            return None
        require(self.manager,'icmp_checks')
        p=data['ping_profile']
        if (not isinstance(p,dict) or set(p)!={'enabled','packets','interval_seconds','timeout_ms'} or p['enabled'] is not False
                or type(p['packets']) is not int or not 1<=p['packets']<=10
                or type(p['interval_seconds']) is not int or not 10<=p['interval_seconds']<=86400
                or type(p['timeout_ms']) is not int or not 100<=p['timeout_ms']<=5000):
            raise ValueError('Invalid disabled template Ping profile.')
        return dict(p)

    def _reference_preflight(self, data):
        """Validate saved reference shape only; never perform authentication or read values."""
        refs={key:str(data.get(key) or '') for key in ('secret_ref','enable_ref','snmp_ref')}
        errors=[]
        if data.get('snmp_version') and not refs['snmp_ref']:
            errors.append('Choose an explicit SNMP Vault reference; implicit community defaults are not a preflight.')
        if not any(refs.values()):
            return errors
        try:
            if not self.manager.vault_ready():
                raise RuntimeError('locked')
            present=self.manager.vault.list_secrets()
        except (OSError, RuntimeError, ValueError):
            return errors+['Vault reference preflight unavailable; unlock and preview again.']
        for key,ref in refs.items():
            if not ref:
                continue
            fields=set(present.get(ref,[]))
            if not fields:
                errors.append(key+' does not reference an available Vault entry.')
            elif key=='secret_ref' and not fields.intersection({'password','key_path'}):
                errors.append('SSH reference lacks password or key-path metadata.')
            elif key=='enable_ref' and not fields.intersection({'enable_password','password'}):
                errors.append('Enable reference lacks enable-password metadata.')
            elif key=='snmp_ref':
                version=data.get('snmp_version')
                if version=='v2c' and not fields.intersection({'community','snmp_community'}):
                    errors.append('SNMPv2c reference lacks community metadata.')
                elif version=='v3':
                    if not fields.intersection({'snmp_user','username'}):
                        errors.append('SNMPv3 reference lacks user metadata.')
                    if ('snmp_auth_proto' in fields)!=('snmp_auth_pass' in fields) or ('snmp_priv_proto' in fields)!=('snmp_priv_pass' in fields) or ('snmp_priv_proto' in fields and 'snmp_auth_proto' not in fields):
                        errors.append('SNMPv3 reference has incomplete authentication/privacy metadata.')
                elif not version:
                    errors.append('SNMP reference requires an explicit version.')
        return errors

    def _classification_snapshot(self, group):
        """Explicit existing local group; never select a policy parent or Site."""
        if self.manager.db.dialect != 'sqlite':
            raise ValueError('Grouped disabled enrollment requires local SQLite.')
        if type(group) is not str or not group or len(group)>160 or any(ord(c)<32 for c in group):
            raise ValueError('Choose an existing classification group.')
        row = self.conn.execute('SELECT name,description,created FROM groups WHERE name=?',(group,)).fetchone()
        if not row or row['created'] is None:
            raise ValueError('Classification group no longer exists or lacks identity evidence.')
        members = self.conn.execute('SELECT device_name FROM group_members WHERE group_name=? ORDER BY device_name LIMIT 2001',(group,)).fetchall()
        if len(members)>2000:
            raise ValueError('Classification group exceeds the existing local review budget.')
        body = dict(row, members=[r['device_name'] for r in members])
        return {'name':group,'member_count':len(members),
                'digest':hashlib.sha256(json.dumps(body,sort_keys=True,allow_nan=False).encode()).hexdigest()}

    def preview(self, name, text, *, classification_group='', discovery_run_id=None):
        from .site_snmp_controller import write_transaction
        if self.manager.db.dialect != 'sqlite':
            if classification_group:
                raise ValueError('Grouped disabled enrollment requires local SQLite.')
            # Preserve the existing non-local reviewed enrollment path. The new
            # local evidence binding is not a distributed transaction claim.
            result = self._preview(name,text,'',None)
            if discovery_run_id is not None:
                from .manual_discovery import validate_template_rows
                validate_template_rows(self.manager,discovery_run_id,result['rows'])
                result['discovery_run_id'] = discovery_run_id
            return result
        if classification_group or discovery_run_id is not None:
            with write_transaction(self.conn):
                return self._preview(name,text,classification_group,discovery_run_id)
        return self._preview(name,text,'',None)

    def _preview(self, name, text, classification_group, discovery_run_id):
        from .web_ux import parse_device_csv
        item = self.get(name)
        if len(text.encode()) > 65536:
            raise ValueError("Paste at most 64 KB of device names and addresses.")
        reader = csv.DictReader(io.StringIO(text))
        if reader.fieldnames != ["name", "host"]:
            raise ValueError("Use a CSV header of name,host followed by one device per row.")
        try:
            pairs = list(reader)
        except csv.Error as exc:
            raise ValueError('Invalid device CSV.') from exc
        if any(None in pair or any(pair.get(k) is None for k in ('name','host')) for pair in pairs):
            raise ValueError('Every device CSV row must have exactly name and host.')
        if not pairs or len(pairs) > 100:
            raise ValueError("Preview between 1 and 100 devices at a time.")
        data = decode_saved_template(item["data"])
        review_pack = validated_review_pack(data)
        if not set(FIELDS).issubset(data) or set(data)-set(FIELDS)-{'enabled','ping_profile','review_pack'}:
            raise ValueError('Incomplete or unsupported saved template; review refused.')
        tags=data.get('tags')
        if tags is not None and (not isinstance(tags,list) or any(not isinstance(t,str) for t in tags)):
            raise ValueError('Invalid saved template tags; review refused.')
        ping_profile=self._ping_profile(data)
        # Reuse the import validator for names, addresses, platforms and secret references.
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["name","host","port","platform","type","tags","ssh_secret","enable_secret",
                         "snmp_version","snmp_secret","netflow","config_command","enabled"])
        for pair in pairs:
            writer.writerow([pair.get("name",""),pair.get("host",""),data.get("port") or 22,
                             data.get("platform") or "generic",data.get("device_type") or "network",
                             " ".join(data.get("tags") or []),data.get("secret_ref") or "",
                             data.get("enable_ref") or "",data.get("snmp_version") or "",
                             data.get("snmp_ref") or "", "yes" if data.get("netflow") else "no",
                             data.get("config_collect_command") or "", "no" if data.get("enabled") is False else "yes"])
        rows, error = parse_device_csv(buf.getvalue(), self.manager)
        if error:
            raise ValueError(error)
        def host_identity(value):
            value=str(value or "").strip().rstrip(".")
            try:
                return str(ipaddress.ip_address(value))
            except ValueError:
                return value.casefold()
        existing_hosts={host_identity(d["host"]) for d in self.manager.inv.all()}
        seen_hosts=set()
        ref_errors=None
        for row in rows:
            values = row["values"]
            identity=host_identity(values["host"])
            if identity in existing_hosts or identity in seen_hosts:
                row["errors"].append("Address already exists in inventory or this preview; review duplicate identity.")
            seen_hosts.add(identity)
            for field in ("use_key", "legacy", "scrub", "monitor_ports", "monitor_urls"):
                values[field] = data.get(field)
            # Templates must use {host} in URLs when the target varies per device.
            from .web_forms import copied_monitor_urls
            values["monitor_urls"] = copied_monitor_urls(
                str(values.get("monitor_urls") or ""), "{host}", values["host"]) if values.get("monitor_urls") else ""
            if set(values["device_type"].split(",")) == {"application"}:
                values.update(platform="generic", port=22, secret_ref="", enable_ref="", snmp_ref="",
                              snmp_version="", use_key=False, legacy=False, monitor_ports="",
                              config_collect_command="", netflow=False)
            if ref_errors is None:
                ref_errors=self._reference_preflight(values)
            row["errors"].extend(ref_errors)
            row["warnings"] = list(row["warnings"])
            if ping_profile is not None:
                from .icmp import target_host
                try:
                    target_host(values['host'])
                except ValueError:
                    row['errors'].append('Invalid destination for saved disabled Ping profile.')
                row['ping_profile']=dict(ping_profile)
        result = {"name": name, "revision": item["revision"], "text": text, "rows": rows,
                  "digest": hashlib.sha256(item["data"].encode()).hexdigest(), "created": time.time()}
        if review_pack is not None:
            result['review_pack'] = review_pack
        if classification_group:
            if data.get('enabled') is not False or any(row['values']['enabled'] is not False for row in rows):
                raise ValueError('Group classification is available only for explicitly disabled setup snapshots.')
            classification = self._classification_snapshot(classification_group)
            if classification['member_count']+len(rows)>2000:
                raise ValueError('Grouped enrollment exceeds the existing local review budget.')
            result['classification'] = classification
        if discovery_run_id is not None:
            from .manual_discovery import validate_template_rows
            result['discovery_binding'] = validate_template_rows(self.manager,discovery_run_id,rows)
            result['discovery_run_id'] = discovery_run_id
        return result

    def apply(self, preview, actor):
        from .site_snmp_controller import write_transaction
        require(self.manager, "device_templates")
        if time.time() - preview["created"] > 600 or preview["created"] > time.time():
            raise ValueError("The preview expired. Preview the devices again.")
        with write_transaction(self.conn):
            classification = preview.get('classification')
            if classification is not None:
                user = self.conn.execute('SELECT role,disabled FROM users WHERE username=?',(actor,)).fetchone()
                if not user or user['disabled'] or user['role']!='admin':
                    raise ValueError('Administrator required for grouped enrollment.')
            fresh = self.preview(preview["name"], preview["text"],
                                 classification_group=classification['name'] if classification else '',
                                 discovery_run_id=preview.get('discovery_run_id') if 'discovery_binding' in preview else None)
            if fresh.get('classification') != classification or fresh.get('discovery_binding') != preview.get('discovery_binding'):
                raise ValueError('Classification group or discovery evidence changed. Preview again.')
            if classification and preview.get('discovery_run_id') and 'discovery_binding' not in preview:
                raise ValueError('Grouped discovery requires a fresh bound preview.')
            if (fresh["revision"] != preview["revision"] or fresh["digest"] != preview["digest"]
                    or fresh["rows"] != preview["rows"] or any(row["errors"] for row in fresh["rows"])):
                raise ValueError("Template, inventory or credential validation changed. Preview the devices again.")
            if preview.get("discovery_run_id") and 'discovery_binding' not in preview:
                from .manual_discovery import validate_template_rows
                validate_template_rows(self.manager,preview["discovery_run_id"],fresh["rows"])
            saved = []
            try:
                for row in fresh["rows"]:
                    name = row["values"]["name"]
                    self.manager.inv.upsert(**row["values"], create_only=True)
                    if 'ping_profile' in row:
                        self.manager.ping.configure(name,actor=actor,**row['ping_profile'])
                    if classification:
                        self.manager.inv.add_to_group(classification['name'],name)
                    saved.append(name)
            except Exception as exc:
                raise ValueError("Device creation failed; no reviewed devices were committed.") from exc
            self.manager.db.audit(actor, "device_template_apply", preview["name"],
                                  f"created={len(saved)};atomic_reviewed_snapshot")
            if classification:
                self.manager.db.audit(actor,'device_template_group_apply',classification['name'],
                                      json.dumps({'template':fresh['name'],'template_revision':fresh['revision'],
                                                  'group_review':classification['digest'],'created':saved},sort_keys=True))
            if 'discovery_binding' in fresh:
                self.manager.db.audit(actor,'device_template_discovery_apply',preview['discovery_run_id'],
                                      json.dumps({'template':fresh['name'],'template_revision':fresh['revision'],
                                                  'review':fresh.get('discovery_binding'),'created':saved},sort_keys=True))
        return {"saved": saved, "failed": []}
