"""Operator controls for explicitly enabled extension services."""
from __future__ import annotations
import html
import json
import secrets
from . import optional_features
from .device_templates import DeviceTemplates


def e(value):
    return html.escape(str(value if value is not None else ""), quote=True)


def value(form, key):
    return (form.get(key) or [""])[0]


class WebOptionalMixin:
    def _optional_allowed(self, sess, feature):
        if sess["role"] != "admin":
            self._send(self._page("Not permitted", "<p>Only administrators can manage this feature.</p>", sess), 403)
            return False
        if not optional_features.enabled(self.manager, feature):
            self._send(self._page(optional_features.LABELS[feature],
                '<p>This feature is off. Enable it in <a href="/settings?section=features">Settings → Features</a>.</p>', sess), 403)
            return False
        return True

    def _templates_page(self, sess, flash=None, preview=None, status=200):
        if not self._optional_allowed(sess, "device_templates"):
            return
        service = DeviceTemplates(self.manager)
        items = service.all()
        opts = "".join(f'<option value="{e(d["name"])}">{e(d["name"])}</option>' for d in self.manager.inv.all())
        rows = ""
        for item in items:
            data = json.loads(item["data"])
            summary = json.dumps(data, ensure_ascii=False, indent=2)
            rows += (f'<tr><td>{e(item["name"])}</td><td>{e(data.get("device_type"))}</td>'
                     f'<td>{e(data.get("platform"))}</td><td><details><summary>Setup details</summary>'
                     f'<pre>{e(summary)}</pre></details></td><td>'
                     f'<form method=post action="/device-template-action">{self._csrf_field()}'
                     f'<input type=hidden name=name value="{e(item["name"])}">'
                     f'<input type=hidden name=revision value="{e(item["revision"])}">'
                     '<button class=ghost name=action value=delete>Delete template</button></form></td></tr>')
        body = ('<div class=panel><h2>Save a setup template</h2><p>Copy the settings of an existing device. '
                'Passwords stay in the vault. Addresses matching the original device become {host} in application URLs. '
                'Other URLs stay fixed. Existing devices never inherit later template changes.</p>'
                f'<form method=post action="/device-template-action">{self._csrf_field()}'
                '<label>Template name</label><input name=name required maxlength=100>'
                f'<label>Copy setup from</label><select name=device>{opts}</select>'
                '<button name=action value=save>Save template</button></form></div>'
                '<div class=panel><h2>Saved templates</h2><table><tr><th>Name</th><th>Type</th>'
                f'<th>Platform</th><th>Settings</th><th></th></tr>{rows}</table></div>')
        if items:
            opts = "".join(f'<option value="{e(item["name"])}">{e(item["name"])}</option>' for item in items)
            body += ('<div class=panel><h2>Add devices with a template</h2>'
                     f'<form method=post action="/device-template-action">{self._csrf_field()}'
                     f'<label>Template</label><select name=name>{opts}</select>'
                     '<label>Device names and addresses (up to 100)</label>'
                     '<textarea name=devices rows=6 required placeholder="name,host&#10;Switch A,192.0.2.10"></textarea>'
                     '<p>Only new devices are added. Review the setup before confirming.</p>'
                     '<button name=action value=preview>Preview devices</button></form></div>')
        if preview:
            token = secrets.token_urlsafe(24)
            sess["template_preview"] = {"token": token, "preview": preview}
            rows = "".join('<tr><td>' + e(r["values"]["name"]) + '</td><td>' + e(r["values"]["host"]) +
                '</td><td>' + e("; ".join(r["errors"] + r["warnings"]) or "Ready") +
                '</td><td><details><summary>Review setup</summary><pre>' + e(json.dumps(r["values"],indent=2)) +
                '</pre></details></td></tr>' for r in preview["rows"])
            disabled = " disabled" if any(r["errors"] for r in preview["rows"]) else ""
            body += ('<div class=panel id=preview><h2>Review new devices</h2><table>'
                     f'<tr><th>Name</th><th>Address</th><th>Validation</th><th>Settings</th></tr>{rows}</table>'
                     f'<form method=post action="/device-template-action">{self._csrf_field()}'
                     f'<input type=hidden name=preview_token value="{e(token)}">'
                     f'<button name=action value=apply{disabled}>Add these devices</button></form></div>')
        return self._send(self._page("Device setup templates", body, sess, flash=flash), status)

    def _template_action(self, form, sess):
        if not self._optional_allowed(sess, "device_templates"):
            return
        service = DeviceTemplates(self.manager)
        action = value(form, "action")
        try:
            if action == "save":
                service.save_from_device(value(form,"name"), value(form,"device"), sess["username"])
                message = "Template saved. Existing devices kept their settings."
            elif action == "delete":
                service.delete(value(form,"name"), value(form,"revision"), sess["username"])
                message = "Template deleted. Existing devices kept their settings."
            elif action == "preview":
                return self._templates_page(sess, preview=service.preview(value(form,"name"),value(form,"devices")))
            elif action == "apply":
                pending = sess.pop("template_preview", None)
                if not pending or not secrets.compare_digest(pending["token"], value(form,"preview_token")):
                    raise ValueError("Preview the devices again before adding them.")
                result = service.apply(pending["preview"], sess["username"])
                message = f'{len(result["saved"])} device(s) added; {len(result["failed"])} need review.'
                if result["failed"]:
                    message += " Creation not confirmed: " + ", ".join(result["failed"])
            else:
                raise ValueError("Choose a template action.")
        except ValueError as exc:
            return self._templates_page(sess, flash=str(exc), status=400)
        return self._templates_page(sess, flash=message)


    def _sites_page(self,sess,flash=None,setup=None,status=200):
        if not self._optional_allowed(sess,"site_collectors"):
            return
        from .site_collectors import Sites
        sites=Sites(self.manager).all()
        rows=""
        for site in sites:
            rows+=(f'<tr><td>{e(site["label"])} ({e(site["site"])})</td><td>{e(site["status"])}</td>'
                   f'<td>{e(", ".join(site["devices"]))}</td><td>{site["dropped"]}</td><td>'
                   f'<form method=post action="/site-action">{self._csrf_field()}'
                   f'<input type=hidden name=site value="{e(site["site"])}">'
                   f'<button name=action value={"pause" if site["enabled"] else "resume"}>'
                   f'{"Pause" if site["enabled"] else "Resume"}</button>'
                   '<button class=ghost name=action value=release>Return checks to this server</button></form></td></tr>')
        choices="".join(f'<label><input type=checkbox name=devices value="{e(d["name"])}"> {e(d["name"])}</label>'
                        for d in self.manager.inv.all() if d.get("monitor_ports") or "application" in (d.get("device_type") or ""))
        body=('<div class=panel><h2>Site service checks</h2>'
              '<p>Sites check TCP/UDP ports and HTTP/TLS endpoints. SNMP and SSH collection still run on the central server. '
              'Each device belongs to one site. A lost site connection is shown separately from a device outage.</p>'
              '<p>The collector sends results over HTTPS. It keeps at most 10,000 pending checks in a local database capped at '
              '100 MiB. Checks pause if the controller cannot renew access for 120 seconds. Replayed history keeps its original time.</p>'
              f'<table><tr><th>Site</th><th>Connection</th><th>Devices</th><th>Checks not saved</th><th></th></tr>{rows}</table></div>'
              '<div class=panel><h2>Set up or replace a collector</h2>'
              '<p>Replacing a site rotates its token and requires a new collector setup and spool. '
              'Keep the old spool if you need to review unsent results.</p>'
              f'<form method=post action="/site-action">{self._csrf_field()}'
              '<label>Site ID</label><input name=site required pattern="[A-Za-z0-9_-]{1,64}">'
              '<label>Site name</label><input name=label maxlength=100>'
              '<label>Controller HTTPS base address</label><input name=controller required placeholder="https://netconfig.example">'
              f'<fieldset><legend>Devices checked here (up to 100 devices / 500 checks)</legend>{choices}</fieldset>'
              '<button name=action value=setup>Create collector setup</button></form></div>')
        if setup:
            body+=('<div class=panel><h2>Save this collector setup now</h2>'
                   '<p>The access token is shown once. On the site host save this JSON as '
                   '<code>/etc/netconfig/site-agent.json</code>, owned by the service account with permissions 600. '
                   'Use the same NetConfig source/package version on that host.</p>'
                   f'<textarea readonly rows=12>{e(json.dumps(setup,indent=2))}</textarea>'
                   '<p>Start the supplied <code>netconfig-site.service</code> after setting up its service account and paths. '
                   'Do not run the Web service on the collector unless you also need it there.</p></div>')
        return self._send(self._page("Site collectors",body,sess,flash=flash),status,
                          headers=[("Cache-Control","no-store")])

    def _site_action(self,form,sess):
        if not self._optional_allowed(sess,"site_collectors"):
            return
        from .site_collectors import Sites
        from .site_agent import validate_config
        service=Sites(self.manager)
        try:
            action,site=value(form,"action"),value(form,"site")
            if action=="setup":
                controller=value(form,"controller").strip().rstrip("/")
                validate_config({"controller":controller,"token":"pending","site":site,"generation":"pending"})
                setup=service.configure(site,value(form,"label"),form.get("devices") or [],sess["username"])
                setup["controller"]=controller
                return self._sites_page(sess,setup=setup)
            if action in {"pause","resume"}:
                service.set_enabled(site,action=="resume",sess["username"])
            elif action=="release":
                service.release(site,sess["username"])
            else:
                raise ValueError("Choose a site action.")
        except ValueError as exc:
            return self._sites_page(sess,flash=str(exc),status=400)
        return self._sites_page(sess,flash="Site settings updated.")

    def _site_api(self,path,query,form=None):
        if not path.startswith("/api/v1/site-collector/"):
            return False
        if not self.tls_enabled and self._client_ip() not in {"127.0.0.1","::1","localhost"}:
            self._api_json({"error":"Use HTTPS for collector credentials."},403)
            return True
        from .site_collectors import Sites
        from .optional_features import enabled
        if not enabled(self.manager,"site_collectors"):
            self._api_json({"error":"Site collectors are off."},403)
            return True
        auth=self.headers.get("Authorization","")
        if not auth.startswith("Bearer "):
            self._api_json({"error":"Collector credentials required."},401)
            return True
        try:
            service=Sites(self.manager)
            args=(value(query,"site"),auth[7:],value(query,"instance"))
            if path.endswith("/assignment") and form is None:
                response=service.assignment(*args)
            elif path.endswith("/results") and form is not None:
                raw=value(form,"samples")
                payload={"generation":value(form,"generation"),"samples":json.loads(raw) if raw else [],
                         "dropped":int(value(form,"dropped") or 0)}
                response=service.ingest(*args,payload)
            else:
                self._api_json({"error":"Collector operation not found."},404)
                return True
            self._api_json(response)
        except PermissionError:
            self._api_json({"error":"Collector access refused. Review the site setup."},403)
        except (ValueError,TypeError,KeyError,AttributeError) as exc:
            self._api_json({"error":str(exc)},400)
        return True


    def _ha_management_page(self,sess):
        if not self._optional_allowed(sess,"high_availability"):
            return
        from .optional_features import primary_node
        owner=primary_node(self.manager)
        primary_control=(
            f'<p>Server used when HA is off: <strong>{e(owner or "Not selected")}</strong></p>'
            f'<form method=post action="/ha-primary-action">{self._csrf_field()}'
            '<button>Use this server when HA is off</button></form>')
        readiness=self.manager.ha.readiness()
        runtime=getattr(self.manager,"ha_runtime",None)
        st=runtime.status if runtime else {"state":"Restart required","reason":"Restart the Web service to begin participation."}
        if readiness["backend"]!="postgres":
            st={"state":"Blocked","reason":"Switch the Core database to PostgreSQL before using scheduler failover."}
        nodes="".join(f'<tr><td>{e(n["node_id"])}</td><td>{e(n.get("failure_domain"))}</td>'
                      f'<td>{e(n.get("state"))}</td><td>{e(n.get("hostname"))}</td></tr>'
                      for n in readiness["fresh_nodes"])
        body=('<div class=panel><h2>Scheduler failover</h2>'+primary_control+
              f'<p><strong>{e(st["state"])}</strong> {e(st.get("reason"))}</p>'
              '<p>Requires a shared PostgreSQL Core database, a shared NetConfig data directory, and separate '
              'failure domains. One node owns each background scheduler; PostgreSQL connection locks prevent '
              'two nodes from owning the same scheduler at once. A standby waits until that ownership is released.</p>'
              '<p>Database replication/failover and the HTTPS load balancer are managed outside NetConfig. '
              'Browser sessions are local to a node; users may need to sign in again after a node fails. '
              'Uncertain device-changing work still requires recovery review.</p>'
              '<p>Set a unique <code>NETCONFIG_NODE_ID</code> and <code>NETCONFIG_FAILURE_DOMAIN</code> '
              'in each node’s service environment. Set <code>NETCONFIG_HA_STANDBY=1</code> on standby nodes so '
              'turning this feature off also stops them from taking scheduled work.</p>'
              '<p>Both nodes must read and write the same data directory and see each other’s storage check '
              'before scheduled checks start. Use service credentials to unlock the vault independently on both nodes.</p>'
              '<p><a href="/operations?tab=ha">Node draining and recovery review</a></p>'
              f'<table><tr><th>Node</th><th>Failure domain</th><th>State</th><th>Host</th></tr>{nodes}</table></div>')
        return self._send(self._page("High availability",body,sess))


    def _ha_primary_action(self,sess):
        if not self._optional_allowed(sess,"high_availability"):
            return
        if getattr(self.manager.db,"dialect","sqlite")!="postgres":
            return self._send(self._page("High availability","<p>Select a PostgreSQL Core database first.</p>",sess),400)
        self.manager.db.conn.execute(
            "UPDATE optional_ha_owner SET primary_node=? WHERE id=1",(self.manager.cluster_owner_id,))
        self.manager.db.conn.commit()
        self.manager.db.audit(sess["username"],"ha_primary_select",self.manager.cluster_node_id,
                              "Selected the server used when HA is off.")
        return self._redirect("/ha-management")
