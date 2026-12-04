"""Versioned setup snapshots. Templates create devices; they never inherit changes."""
from __future__ import annotations

import csv
import hashlib
import io
import json
import secrets
import time

from .optional_features import require

FIELDS = ("port", "platform", "device_type", "secret_ref", "enable_ref", "use_key",
          "legacy", "scrub", "tags", "snmp_version", "snmp_ref", "netflow",
          "monitor_ports", "monitor_urls", "config_collect_command")


class DeviceTemplates:
    def __init__(self, manager):
        self.manager = manager
        self.conn = manager.db.conn

    def _ready(self):
        require(self.manager, "device_templates")
        self.conn.execute(
            "CREATE TABLE IF NOT EXISTS device_setup_templates ("
            "name TEXT PRIMARY KEY, revision TEXT NOT NULL, data TEXT NOT NULL, updated DOUBLE PRECISION NOT NULL)")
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

    def save_from_device(self, name, device, actor):
        self._ready()
        name = str(name).strip()
        if not name or len(name) > 100 or any(ord(c) < 32 for c in name):
            raise ValueError("Enter a template name up to 100 characters.")
        dev = self.manager.inv.get(device)
        if not dev:
            raise ValueError("Choose an existing device to copy its setup.")
        if len(self.all()) >= 100 and not any(row["name"] == name for row in self.all()):
            raise ValueError("Keep at most 100 setup templates.")
        data = {key: dev.get(key) for key in FIELDS}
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
        self.conn.execute(
            "INSERT INTO device_setup_templates(name,revision,data,updated) VALUES(?,?,?,?) "
            "ON CONFLICT(name) DO UPDATE SET revision=excluded.revision,data=excluded.data,updated=excluded.updated",
            (name, revision, body, time.time()))
        self.conn.commit()
        self.manager.db.audit(actor, "device_template_save", name, "Setup snapshot saved; no devices changed.")
        return revision

    def delete(self, name, revision, actor):
        self._ready()
        cur = self.conn.execute("DELETE FROM device_setup_templates WHERE name=? AND revision=?", (name, revision))
        self.conn.commit()
        if not cur.rowcount:
            raise ValueError("Template changed. Reload before deleting.")
        self.manager.db.audit(actor, "device_template_delete", name, "Existing devices kept.")

    def preview(self, name, text):
        from .web_ux import parse_device_csv
        item = self.get(name)
        if len(text.encode()) > 65536:
            raise ValueError("Paste at most 64 KB of device names and addresses.")
        reader = csv.DictReader(io.StringIO(text))
        if reader.fieldnames != ["name", "host"]:
            raise ValueError("Use a CSV header of name,host followed by one device per row.")
        pairs = list(reader)
        if not pairs or len(pairs) > 100:
            raise ValueError("Preview between 1 and 100 devices at a time.")
        data = json.loads(item["data"])
        # Reuse the import validator for names, addresses, platforms and secret references.
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["name","host","port","platform","type","tags","ssh_secret","enable_secret",
                         "snmp_version","snmp_secret","netflow","config_command"])
        for pair in pairs:
            writer.writerow([pair.get("name",""),pair.get("host",""),data.get("port") or 22,
                             data.get("platform") or "generic",data.get("device_type") or "network",
                             " ".join(data.get("tags") or []),data.get("secret_ref") or "",
                             data.get("enable_ref") or "",data.get("snmp_version") or "",
                             data.get("snmp_ref") or "", "yes" if data.get("netflow") else "no",
                             data.get("config_collect_command") or ""])
        rows, error = parse_device_csv(buf.getvalue(), self.manager)
        if error:
            raise ValueError(error)
        for row in rows:
            values = row["values"]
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
            row["warnings"] = list(row["warnings"])
        return {"name": name, "revision": item["revision"], "text": text, "rows": rows,
                "digest": hashlib.sha256(item["data"].encode()).hexdigest(), "created": time.time()}

    def apply(self, preview, actor):
        require(self.manager, "device_templates")
        if time.time() - preview["created"] > 600:
            raise ValueError("The preview expired. Preview the devices again.")
        item = self.get(preview["name"])
        if item["revision"] != preview["revision"]:
            raise ValueError("The template changed. Preview the devices again.")
        fresh = self.preview(preview["name"], preview["text"])
        if any(row["errors"] for row in fresh["rows"]):
            raise ValueError("Inventory or credentials changed. Preview the devices again.")
        saved, failed = [], []
        for row in fresh["rows"]:
            name = row["values"]["name"]
            try:
                self.manager.inv.upsert(**row["values"], create_only=True)
                saved.append(name)
            except Exception:
                failed.append(name)
        self.manager.db.audit(actor, "device_template_apply", preview["name"],
                              f"created={len(saved)};not_created={len(failed)}")
        return {"saved": saved, "failed": failed}
