import html
import http.server
import json
import re
import os
import secrets
import socketserver
import ssl
import sys
import threading
import time
import urllib.parse
from pathlib import Path

from . import compliance as _compliance
from . import web_support_lifecycle_review as _support_lifecycle_review
from .users import can as _can
from .monitor import snmp_availability
from .history_policy import HISTORY_SECONDS, HISTORY_HOURS
from . import workspaces, optional_features
from .web_optional import WebOptionalMixin
from .web_ipam_local import WebIPAMLocalMixin
from .web_duty_planning import WebDutyPlanningMixin
from .web_channels import WebChannelsMixin
from .workflow import Workflow, Scripts
from .drivers import get_driver as _get_driver
from . import config as _config
from .security import LoginThrottle, security_headers

from .observability import METRICS, event as _obs_event
from .credentials import service_master_password
from .debug import DebugBundle
from .incidents import EVIDENCE_TYPES as _INCIDENT_EVIDENCE_TYPES
from .incidents import SEVERITIES as _INCIDENT_SEVERITIES
from .incidents import STATUSES as _INCIDENT_STATUSES
from .web_api import WebApiMixin
from .manager import validate_config_collect_command as _validate_config_collect_command
from .web_ops import WebOpsMixin
from .web_dependencies import WebDependenciesMixin
from .web_integrations import WebIntegrationsMixin
from .web_mc9 import WebMC9Mixin
from .web_supportability import WebSupportabilityMixin
from .web_database import WebDatabaseMixin
from .web_feature_controls import WebFeatureControlsMixin
from .web_ux import WebUxMixin, render_tabs, safe_next_path
from .web_operator_workflow import WebWorkflowMixin

from .web_security_runtime import (
    SESSION_IDLE_SECONDS as SESSION_IDLE_SECONDS, SESSION_ABSOLUTE_SECONDS as SESSION_ABSOLUTE_SECONDS, MAX_CONSOLE_SESSIONS as MAX_CONSOLE_SESSIONS,
    MAX_SESSIONS_PER_USER as MAX_SESSIONS_PER_USER, MAX_FORM_BODY_BYTES, MAX_MIB_UPLOAD_BODY_BYTES,
    MAX_MIB_FILES_PER_REQUEST, MAX_MULTIPART_PARTS, MAX_MULTIPART_BOUNDARY_BYTES,
    RequestRejected, _SESSIONS, _SESSIONS_LOCK, _auth_fingerprint as _auth_fingerprint,
    _managed_session_expired as _managed_session_expired, create_managed_session as _create_managed_session,
    session_for as _session_for, content_length as _bounded_content_length,
)

from .web_ui import (
    _CSS, _THEME_JS, _GRAPH_JS, _STATUS_BADGE,
    _fmt_ts, _colorize_diff, _q, _render_markdown, _load_doc,
    _dtypes, _is_managed_device, _ok_badge, _fmt_bps,
    _fmt_speed, _oper_badge, apply_csp_nonce,
    render_snmp_health_summary, render_topology_page, render_events_page,
    render_netflow_section, render_incident_correlation,
    render_vendor_profile_admin,
)

_LOGIN_THROTTLE = LoginThrottle()
_VAULT_THROTTLE = LoginThrottle(max_failures=3, max_delay=60)
_VAULT_ATTEMPT_LOCK = threading.Lock()


class Console(WebDutyPlanningMixin, WebIPAMLocalMixin, WebChannelsMixin, WebOptionalMixin, WebWorkflowMixin, WebUxMixin, WebFeatureControlsMixin, WebDatabaseMixin, WebSupportabilityMixin, WebMC9Mixin, WebOpsMixin, WebApiMixin, WebDependenciesMixin, WebIntegrationsMixin, http.server.BaseHTTPRequestHandler):
    manager = None
    tls_enabled = False
    netflow = None
    syslog = None
    server_version = "netconfig-console"

    @property
    def wf(self):
        if not hasattr(self.manager, "_wf"):
            self.manager._wf = Workflow(self.manager.db, self.manager)
            self.manager._scripts = Scripts(self.manager.db.conn)
        return self.manager._wf

    @property
    def scripts(self):
        _ = self.wf  # ensure lazy init
        return self.manager._scripts

    def _session(self):
        path = urllib.parse.urlsplit(getattr(self, "path", "")).path
        passive = getattr(self, "command", "") == "GET" and (
            path in {"/interface-channel-fragment", "/service-channel-fragment", "/ping-fragment", "/device-monitoring-trends", "/snmp-series", "/devices-live", "/collection-status", "/netflow-saving-status"} or
            (path == "/traffic" and self.headers.get("X-NetConfig-Traffic") == "refresh") or
            (path == "/dashboard" and self.headers.get("X-NetConfig-Dashboard") == "refresh"))
        return _session_for(self, touch=not passive)

    def _require_auth(self):
        _, sess = self._session()
        if sess is None:
            nxt = safe_next_path(self.path) if self.command == "GET" else ""
            self._redirect("/login" + (f"?next={urllib.parse.quote(nxt, safe='')}" if nxt and nxt != "/" else ""))
            return None
        return sess

    def _send(self, body, status=200, ctype="text/html; charset=utf-8", headers=None):
        self._responded = True
        nonce = secrets.token_urlsafe(18)
        if isinstance(body, str) and ctype.lower().startswith("text/html"):
            body = apply_csp_nonce(body, nonce)
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Request-ID", getattr(self, "_request_id", ""))
        for h, v in security_headers(tls=self.tls_enabled, csp_nonce=nonce):
            self.send_header(h, v)
        for h, v in (headers or []):
            self.send_header(h, v)
        self.end_headers()
        self.wfile.write(data)

    def _send_file(self, path, ctype="application/octet-stream", headers=None):
        """Stream a managed file without loading the complete payload into memory."""
        path = Path(path)
        self._responded = True
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(path.stat().st_size))
        self.send_header("X-Request-ID", getattr(self, "_request_id", ""))
        nonce = secrets.token_urlsafe(18)
        for h, v in security_headers(tls=self.tls_enabled, csp_nonce=nonce):
            self.send_header(h, v)
        for h, v in (headers or []):
            self.send_header(h, v)
        self.end_headers()
        with path.open("rb") as stream:
            while True:
                chunk = stream.read(1024 * 1024)
                if not chunk:
                    break
                self.wfile.write(chunk)

    def _redirect(self, loc, headers=None):
        self._responded = True
        self.send_response(303)
        self.send_header("Location", loc)
        self.send_header("X-Request-ID", getattr(self, "_request_id", ""))
        nonce = secrets.token_urlsafe(18)
        for h, v in security_headers(tls=self.tls_enabled, csp_nonce=nonce):
            self.send_header(h, v)
        for h, v in (headers or []):
            self.send_header(h, v)
        self.end_headers()

    def _csrf_field(self):
        _, sess = self._session()
        tok = sess["csrf"] if sess else ""
        return f'<input type=hidden name=csrf value="{html.escape(tok)}">'

    def _content_length(self, max_bytes):
        return _bounded_content_length(self.headers, max_bytes)

    def _read_post(self, max_bytes=MAX_FORM_BODY_BYTES):
        length = self._content_length(max_bytes)
        raw = self.rfile.read(length).decode("utf-8") if length else ""
        ctype = self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
        if ctype == "application/json":
            if not raw.strip():
                return {}
            value = json.loads(raw)
            if not isinstance(value, dict):
                raise ValueError("JSON request body must be an object")
            out = {}
            for key, item in value.items():
                if isinstance(item, dict):
                    out[str(key)] = [json.dumps(item, separators=(",", ":"), sort_keys=True)]
                elif isinstance(item, list):
                    if any(isinstance(v, (dict, list)) for v in item):
                        out[str(key)] = [json.dumps(item, separators=(",", ":"), sort_keys=True)]
                    else:
                        out[str(key)] = [str(v) for v in item]
                elif item is None:
                    out[str(key)] = [""]
                else:
                    out[str(key)] = [str(item)]
            return out
        return urllib.parse.parse_qs(raw, keep_blank_values=True)

    def _check_csrf(self, form):
        _, sess = self._session()
        if not sess:
            return False
        got = (form.get("csrf") or [""])[0]
        return secrets.compare_digest(got, sess["csrf"])

    def log_message(self, fmt, *args):
        _obs_event("http_access", request_id=getattr(self, "_request_id", ""),
                   source_ip=self.client_address[0] if self.client_address else "",
                   method=getattr(self, "command", ""), path=getattr(self, "path", ""),
                   message=(fmt % args if args else fmt))

    def _client_ip(self):
        # Deliberately trust only the actual peer. Reverse proxies should preserve
        # source identity in their own logs unless an explicit trusted-proxy model
        # is added later.
        return self.client_address[0] if self.client_address else "unknown"

    def _health(self, ready=False):
        ok = True
        detail = {"status": "ok"}
        if ready:
            storage = self.manager.storage_status()
            ok = bool(storage.get("ok") and storage.get("reachable", True))
            detail.update({"status": "ready" if ok else "not-ready",
                           "vault_ready": bool(self.manager.vault_ready()),
                           "storage": storage})
        return self._send(json.dumps(detail), 200 if ok else 503,
                          "application/json; charset=utf-8")

    def _metrics(self):
        METRICS.set("netconfig_vault_ready", 1 if self.manager.vault_ready() else 0)
        METRICS.set("netconfig_sessions", len(_SESSIONS))
        self.manager.supportability.publish_metrics(METRICS)
        return self._send(METRICS.render(), 200, "text/plain; version=0.0.4; charset=utf-8")

    def do_GET(self):
        self._request_id = secrets.token_hex(8)
        self._responded = False
        try:
            self._route_get()
        except Exception:
            self._server_error()

    def do_POST(self):
        self._request_id = secrets.token_hex(8)
        self._responded = False
        try:
            self._route_post()
        except RequestRejected as exc:
            self._send(str(exc), exc.status, "text/plain; charset=utf-8")
        except Exception:
            self._server_error()

    def _server_error(self):
        import traceback
        tb = traceback.format_exc()
        error_id = getattr(self, "_request_id", "") or secrets.token_hex(8)
        try:
            sys.stderr.write(f"NetConfig 500 [{error_id}] on {self.command} {self.path}\n{tb}\n")
            sys.stderr.flush()
        except Exception:
            pass
        if getattr(self, "_responded", False):
            return  # a response was already (partly) sent; don't corrupt it
        body = (f'<!doctype html><html><head><meta charset=utf-8><title>Error</title>'
                f'<style>{_CSS}</style>{_THEME_JS}</head><body><div class="login-wrap"><div class="panel" '
                f'style="max-width:640px"><h2 style="color:var(--red)">Server error</h2>'
                f'<p class="muted">The request failed. Reference ID: <code>{error_id}</code>.</p>'
                f'</div></div></body></html>')
        try:
            self._send(body, 500)
        except Exception:
            pass

    def _debug_download(self, q, sess):
        if not _can(sess["role"], "settings"):
            return self._send("forbidden", 403, "text/plain")
        name = (q.get("name") or [""])[0]
        p = DebugBundle(self.manager).get_bundle(name)
        if p is None:
            return self._send("not found", 404, "text/plain")
        self.manager.db.audit(sess["username"], "debug_bundle_download", p.name, "diagnostics")
        return self._send_file(p, "application/gzip", [("Content-Disposition", f"attachment; filename=\"{p.name}\"")])

    @staticmethod
    def _incident_write_allowed(sess):
        return bool(sess and sess.get("role") in {"operator", "approver", "admin"})

    @staticmethod
    def _incident_notice(q):
        code = (q.get("notice") or [""])[0]
        return {
            "created": "Incident created.",
            "updated": "Incident metadata updated.",
            "status": "Incident status updated.",
            "bundle-linked": "Diagnostic bundle linked.",
            "bundle-unlinked": "Diagnostic bundle unlinked.",
            "evidence-linked": "Evidence reference linked.",
            "evidence-unlinked": "Evidence reference unlinked.",
            "correlated": "Deterministic correlation completed.",
            "trace-started": "Protocol trace started and linked to the incident.",
            "trace-stopped": "Protocol trace stopped.",
            "export-created": "Support-case export created.",
            "export-verified": "Support-case signature/integrity verification passed.",
        }.get(code)

    @staticmethod
    def _human_bytes(value):
        size = float(value or 0)
        for unit in ("B", "KiB", "MiB", "GiB"):
            if size < 1024 or unit == "GiB":
                return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} GiB"

    def _events_page(self, q, sess):
        return render_events_page(self, q, sess)

    def _op_alerts_page(self, q, sess, flash=None):
        """Compatibility route: NI-4 content is consolidated under /alerts."""
        state = str((q.get("state") or [""])[0] or "").upper()
        view = "active" if state in {"OPEN", "ACKNOWLEDGED", ""} else "reports"
        return self._redirect(f"/alerts?view={view}")

    def _do_op_alert_action(self, form, sess):
        if sess.get("role") not in {"operator","approver","admin"}:
            return self._send(self._page("Ops Alerts", '<div class="err">Not permitted.</div>', sess), 403)
        try:
            aid=int((form.get("id") or [0])[0]); action=(form.get("action") or [""])[0]; note=(form.get("note") or [""])[0]
            if action=="ack":
                self.manager.alert_lifecycle.acknowledge(aid,sess["username"],note)
            elif action=="resolve":
                self.manager.alert_lifecycle.resolve(aid,sess["username"],note)
            else:
                raise ValueError("invalid alert action")
        except (ValueError,TypeError) as exc:
            return self._alerts_page({"view": ["active"]}, sess, flash=str(exc))
        return self._redirect("/alerts?view=active")

    def _do_maintenance_add(self, form, sess):
        if sess.get("role") not in {"operator","approver","admin"}:
            return self._send(self._page("Ops Alerts", '<div class="err">Not permitted.</div>', sess), 403)
        try:
            action=(form.get("action") or [""])[0]
            if action in {"group-preview","group-apply"}:
                if not _can(sess["role"], "settings"):
                    return self._send("Not permitted",403,"text/plain")
                from . import monitor_inheritance as policy
                import secrets
                if action=="group-preview":
                    from datetime import datetime, timezone
                    start=(form.get("start_utc") or [""])[0].strip()
                    stamp=datetime.strptime(start,"%Y-%m-%dT%H:%M").replace(tzinfo=timezone.utc).timestamp() if start else None
                    local=(form.get("start_local") or [""])[0].strip()
                    schedule={"local_start":local,"zone":(form.get("schedule_zone") or ["UTC"])[0].strip(),"weeks":int((form.get("weeks") or [1])[0])} if local else None
                    approved=policy.preview_maintenance(self.manager,(form.get("group") or [""])[0],(form.get("name") or [""])[0],int((form.get("minutes") or [60])[0]),(form.get("reason") or [""])[0],start_ts=stamp,schedule=schedule)
                    return self._alerts_page({"view":["maintenance"]},sess,group_preview=approved)
                pending=sess.pop("group_maintenance_preview",None)
                if not pending or not secrets.compare_digest(pending["token"],(form.get("token") or [""])[0]):
                    raise ValueError("Preview group maintenance again.")
                policy.apply_maintenance(self.manager,pending["approved"],sess["username"])
                return self._redirect("/alerts?view=maintenance")
            if action:
                raise ValueError("Unknown maintenance action.")
            duration=(form.get("quick_minutes") or [""])[0] or (form.get("minutes") or [60])[0]
            self.manager.alert_lifecycle.add_maintenance((form.get("name") or [""])[0],sess["username"],minutes=int(duration),device=(form.get("device") or [""])[0],reason=(form.get("reason") or [""])[0],recovery_seconds=int((form.get("recovery_seconds") or [0])[0]))
        except (ValueError,TypeError) as exc:
            return self._alerts_page({"view": ["maintenance"]}, sess, flash=str(exc))
        return self._redirect("/alerts?view=maintenance")

    def _do_maintenance_cancel(self, form, sess):
        if sess.get("role") not in {"operator","approver","admin"}:
            return self._send(self._page("Ops Alerts", '<div class="err">Not permitted.</div>', sess), 403)
        try:
            self.manager.alert_lifecycle.cancel_maintenance(int((form.get("id") or [0])[0]),sess["username"])
        except (ValueError,TypeError) as exc:
            return self._alerts_page({"view": ["maintenance"]}, sess, flash=str(exc))
        return self._redirect("/alerts?view=maintenance")

    def _do_report_schedule_add(self, form, sess):
        if sess.get("role") not in {"operator","approver","admin"}:
            return self._send(self._page("Ops Alerts", '<div class="err">Not permitted.</div>', sess), 403)
        try:
            self.manager.alert_lifecycle.add_report_schedule((form.get("name") or [""])[0],sess["username"],interval_seconds=int((form.get("interval_seconds") or [86400])[0]),lookback_hours=int((form.get("lookback_hours") or [24])[0]))
        except (ValueError,TypeError) as exc:
            return self._alerts_page({"view": ["reports"]}, sess, flash=str(exc))
        return self._redirect("/alerts?view=reports")

    def _do_report_schedule_action(self, form, sess):
        if sess.get("role") not in {"operator","approver","admin"}:
            return self._send(self._page("Ops Alerts", '<div class="err">Not permitted.</div>', sess), 403)
        try:
            sid=int((form.get("id") or [0])[0]); action=(form.get("action") or [""])[0]
            if action=="run":
                self.manager.alert_lifecycle.run_report(schedule_id=sid,actor=sess["username"])
            elif action in {"enable","disable"}:
                self.manager.alert_lifecycle.set_report_schedule_enabled(sid,action=="enable",sess["username"])
            else:
                raise ValueError("invalid report action")
        except (ValueError,TypeError) as exc:
            return self._alerts_page({"view": ["reports"]}, sess, flash=str(exc))
        return self._redirect("/alerts?view=reports")

    def _incidents_page(self, q, sess):
        status = (q.get("status") or [""])[0].strip().upper()
        severity = (q.get("severity") or [""])[0].strip().upper()
        if status not in _INCIDENT_STATUSES:
            status = ""
        if severity not in _INCIDENT_SEVERITIES:
            severity = ""
        rows = self.manager.incidents.list(status=status or None, severity=severity or None, limit=500)
        body_rows = []
        for item in rows:
            sev_class = "b-bad" if item["severity"] in {"HIGH", "CRITICAL"} else ("b-chg" if item["severity"] == "MEDIUM" else "b-dim")
            state_class = "b-ok" if item["status"] == "CLOSED" else ("b-chg" if item["status"] in {"OPEN", "INVESTIGATING"} else "b-brass")
            tags = ", ".join(item.get("tags") or [])
            body_rows.append(
                f'<tr><td><a href="/incident?ref={_q(item["incident_key"])}"><b>{html.escape(item["incident_key"])}</b></a></td>'
                f'<td>{html.escape(item["title"])}</td>'
                f'<td><span class="badge {sev_class}">{html.escape(item["severity"])}</span></td>'
                f'<td><span class="badge {state_class}">{html.escape(item["status"])}</span></td>'
                f'<td>{html.escape(tags) if tags else "<span class=muted>—</span>"}</td>'
                f'<td>{html.escape(_fmt_ts(item.get("updated_ts")))}</td></tr>')
        status_opts = '<option value="">All statuses</option>' + ''.join(
            f'<option value="{s}" {"selected" if status == s else ""}>{s}</option>' for s in _INCIDENT_STATUSES)
        sev_opts = '<option value="">All severities</option>' + ''.join(
            f'<option value="{s}" {"selected" if severity == s else ""}>{s}</option>' for s in _INCIDENT_SEVERITIES)
        filters = f'''<div class="panel"><form method=get action="/incidents"><div class=row>
<div><label>Status</label><select name=status>{status_opts}</select></div>
<div><label>Severity</label><select name=severity>{sev_opts}</select></div>
<div style="align-self:end"><button>Filter</button> <a class="btn ghost" href="/incidents">Clear</a></div>
</div></form></div>'''
        table = (f'<div class="panel"><h2>Incident register · {len(rows)}</h2><table>'
                 f'<tr><th>Incident</th><th>Title</th><th>Severity</th><th>Status</th><th>Tags</th><th>Updated</th></tr>'
                 f'{"".join(body_rows) or "<tr><td colspan=6 class=muted>No incidents match this filter.</td></tr>"}</table></div>')
        create = ""
        if self._incident_write_allowed(sess):
            sev_create = ''.join(f'<option value="{s}" {"selected" if s == "MEDIUM" else ""}>{s}</option>' for s in _INCIDENT_SEVERITIES)
            create = f'''<div class="panel"><h2>Create incident</h2>
<form method=post action="/incident-create">{self._csrf_field()}
<label>Title</label><input name=title maxlength=200 required>
<div class=row><div><label>Severity</label><select name=severity>{sev_create}</select></div>
<div><label>Tags <span class=muted>(comma-separated)</span></label><input name=tags maxlength=512></div></div>
<label>Description</label><textarea name=description maxlength=10000></textarea>
<button>Create incident</button></form></div>'''
        notice = self._incident_notice(q)
        tabs = self._correlation_workspace_tabs("incidents")
        return self._send(self._page("Incidents", tabs + filters + table + create, sess, flash=notice))

    def _incident_page(self, q, sess):
        ref = (q.get("ref") or [""])[0].strip()
        incident = self.manager.incidents.get(ref)
        if not incident:
            return self._send(self._page("Incident", '<div class="err">Incident not found.</div><p><a href="/incidents">Back to incidents</a></p>', sess), 404)
        key = incident["incident_key"]
        can_write = self._incident_write_allowed(sess)
        tags = ", ".join(incident.get("tags") or [])
        sev_class = "b-bad" if incident["severity"] in {"HIGH", "CRITICAL"} else ("b-chg" if incident["severity"] == "MEDIUM" else "b-dim")
        status_class = "b-ok" if incident["status"] == "CLOSED" else ("b-chg" if incident["status"] in {"OPEN", "INVESTIGATING"} else "b-brass")
        summary = f'''<div class="panel"><div style="display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap">
<div><h2 style="margin-bottom:4px">{html.escape(key)} · {html.escape(incident["title"])}</h2>
<span class="badge {sev_class}">{html.escape(incident["severity"])}</span> <span class="badge {status_class}">{html.escape(incident["status"])}</span></div>
<div><a class="btn ghost" href="/incidents">Back to incidents</a></div></div>
<table><tr><th>Created</th><td>{html.escape(_fmt_ts(incident.get("created_ts")))}</td><th>Created by</th><td>{html.escape(incident.get("created_by") or "—")}</td></tr>
<tr><th>Updated</th><td>{html.escape(_fmt_ts(incident.get("updated_ts")))}</td><th>Updated by</th><td>{html.escape(incident.get("updated_by") or "—")}</td></tr>
<tr><th>Tags</th><td colspan=3>{html.escape(tags) if tags else "—"}</td></tr></table>
<p>{html.escape(incident.get("description") or "No description.")}</p></div>'''

        controls = ""
        if can_write:
            sev_options = ''.join(f'<option value="{s}" {"selected" if s == incident["severity"] else ""}>{s}</option>' for s in _INCIDENT_SEVERITIES)
            allowed_transitions = {
                "OPEN": ("INVESTIGATING", "RESOLVED", "CLOSED"),
                "INVESTIGATING": ("RESOLVED", "CLOSED"),
                "RESOLVED": ("INVESTIGATING", "CLOSED"),
                "CLOSED": ("INVESTIGATING",),
            }.get(incident["status"], ())
            status_options = ''.join(f'<option value="{s}">{s}</option>' for s in allowed_transitions)
            controls = f'''<div class=row><div class="panel"><h2>Edit incident</h2>
<form method=post action="/incident-update">{self._csrf_field()}<input type=hidden name=ref value="{html.escape(key)}">
<label>Title</label><input name=title maxlength=200 required value="{html.escape(incident["title"])}">
<label>Severity</label><select name=severity>{sev_options}</select>
<label>Tags</label><input name=tags maxlength=512 value="{html.escape(tags)}">
<label>Description</label><textarea name=description maxlength=10000>{html.escape(incident.get("description") or "")}</textarea>
<button>Save metadata</button></form></div>
<div class="panel"><h2>Lifecycle</h2><form method=post action="/incident-status">{self._csrf_field()}
<input type=hidden name=ref value="{html.escape(key)}"><label>New status</label><select name=status {"" if status_options else "disabled"}>{status_options or '<option>No valid transition</option>'}</select>
<label>Change note</label><textarea name=note maxlength=500 style="min-height:80px"></textarea><button>Update status</button></form>
<p class=muted>Invalid lifecycle transitions are rejected server-side. Closed incidents may only reopen to INVESTIGATING.</p></div></div>'''

        linked = self.manager.incidents.bundles(incident["id"])
        bundle_rows = []
        for item in linked:
            action = ""
            if can_write:
                action = (f'<form method=post action="/incident-bundle-unlink" style="margin:0">{self._csrf_field()}'
                          f'<input type=hidden name=ref value="{html.escape(key)}"><input type=hidden name=bundle value="{html.escape(item["bundle_name"])}">'
                          f'<button class="ghost">Unlink</button></form>')
            bundle_rows.append(f'<tr><td>{html.escape(item["bundle_name"])}</td><td>{html.escape(_fmt_ts(item.get("linked_ts")))}</td><td>{html.escape(item.get("linked_by") or "")}</td><td>{action}</td></tr>')
        link_form = ""
        if can_write:
            linked_names = {x["bundle_name"] for x in linked}
            choices = [b for b in DebugBundle(self.manager).list_bundles() if b["name"] not in linked_names]
            opts = ''.join(f'<option value="{html.escape(b["name"])}">{html.escape(b["name"])} · {self._human_bytes(b["size"])}</option>' for b in choices)
            link_form = (f'<form method=post action="/incident-bundle-link">{self._csrf_field()}<input type=hidden name=ref value="{html.escape(key)}">'
                         f'<label>Link diagnostic bundle</label><select name=bundle {"" if opts else "disabled"}>{opts or "<option>No unlinked bundles available</option>"}</select>'
                         f'<button {"" if opts else "disabled"}>Link bundle</button></form>')
        bundles_panel = (f'<div class="panel"><h2>Diagnostic bundles · {len(linked)}</h2><table><tr><th>Bundle</th><th>Linked</th><th>By</th><th></th></tr>'
                         f'{"".join(bundle_rows) or "<tr><td colspan=4 class=muted>No diagnostic bundles linked.</td></tr>"}</table>{link_form}</div>')

        evidence = self.manager.incidents.evidence_links(incident["id"])
        ev_rows = []
        for item in evidence:
            action = ""
            if can_write:
                action = (f'<form method=post action="/incident-evidence-unlink" style="margin:0">{self._csrf_field()}'
                          f'<input type=hidden name=ref value="{html.escape(key)}"><input type=hidden name=link_id value="{item["id"]}">'
                          f'<button class="ghost">Unlink</button></form>')
            ev_rows.append(f'<tr><td>{html.escape(item["source_type"])}</td><td><code>{html.escape(str(item["source_ref"]))}</code></td><td>{html.escape(item.get("note") or "")}</td><td>{html.escape(_fmt_ts(item.get("linked_ts")))}</td><td>{action}</td></tr>')
        evidence_form = ""
        if can_write:
            ev_options = ''.join(f'<option value="{html.escape(t)}">{html.escape(t)}</option>' for t in _INCIDENT_EVIDENCE_TYPES if t != "protocol_trace")
            evidence_form = f'''<form method=post action="/incident-evidence-link">{self._csrf_field()}<input type=hidden name=ref value="{html.escape(key)}">
<div class=row><div><label>Evidence type</label><select name=type>{ev_options}</select></div>
<div><label>Source ID / device for drift</label><input name=source_ref required></div></div>
<label>Note</label><input name=note maxlength=1000><button>Link evidence reference</button></form>'''
        evidence_panel = (f'<div class="panel"><h2>Evidence references · {len(evidence)}</h2><p class=muted>Links reference authoritative stores; raw evidence is not copied into the incident.</p>'
                          f'<table><tr><th>Type</th><th>Source</th><th>Note</th><th>Linked</th><th></th></tr>{"".join(ev_rows) or "<tr><td colspan=5 class=muted>No external evidence linked.</td></tr>"}</table>{evidence_form}</div>')

        traces = self.manager.protocol_traces.list(incident_ref=key, limit=200)
        trace_rows = []
        for tr in traces:
            view = f'<a href="/incident?ref={_q(key)}&trace={_q(tr["trace_key"])}">events</a>'
            stop = ""
            if can_write and tr["status"] == "ACTIVE":
                stop = (f' <form method=post action="/incident-trace-stop" style="display:inline;margin:0">{self._csrf_field()}'
                        f'<input type=hidden name=ref value="{html.escape(key)}"><input type=hidden name=trace value="{html.escape(tr["trace_key"])}">'
                        f'<button class="ghost" style="padding:4px 9px">Stop</button></form>')
            trace_rows.append(f'<tr><td><code>{html.escape(tr["trace_key"])}</code></td><td>{html.escape(tr["device"])}</td><td>{html.escape(tr["protocol"])}</td><td>{html.escape(tr["status"])}</td><td>{tr["event_count"]}/{tr["max_events"]}</td><td>{view}{stop}</td></tr>')
        trace_form = ""
        if can_write:
            devices = ''.join(f'<option value="{html.escape(d["name"])}">{html.escape(d["name"])}</option>' for d in self.manager.inv.all())
            trace_form = f'''<form method=post action="/incident-trace-start">{self._csrf_field()}<input type=hidden name=ref value="{html.escape(key)}">
<div class=row><div><label>Device</label><select name=device {"" if devices else "disabled"}>{devices or "<option>No devices</option>"}</select></div>
<div><label>Protocol</label><select name=protocol><option value=cli_ssh>CLI / SSH</option><option value=snmp>SNMP</option></select></div>
<div><label>TTL seconds</label><input type=number min=30 max=3600 name=ttl value=900></div></div>
<label>Reason</label><input name=reason maxlength=1000><button {"" if devices else "disabled"}>Start trace</button></form>'''
        trace_events = ""
        selected_trace = (q.get("trace") or [""])[0].strip()
        if selected_trace:
            tr = self.manager.protocol_traces.get(selected_trace)
            if tr and tr.get("incident_id") == incident["id"]:
                events = self.manager.protocol_traces.events(selected_trace, 500)
                trs = ''.join(
                    f'<tr><td>{e.get("seq")}</td><td>{html.escape(_fmt_ts(e.get("ts")))}</td><td>{html.escape(e.get("event_type") or "")}</td>'
                    f'<td>{html.escape(e.get("operation") or "")}</td><td>{html.escape(e.get("status") or "")}</td><td>{html.escape(str(e.get("duration_ms") if e.get("duration_ms") is not None else "—"))}</td>'
                    f'<td>{int(e.get("tx_bytes") or 0)} / {int(e.get("rx_bytes") or 0)}</td></tr>' for e in events)
                trace_events = (f'<div class="panel"><h3>Trace events · {html.escape(selected_trace)}</h3><table><tr><th>#</th><th>Time</th><th>Event</th><th>Operation</th><th>Status</th><th>ms</th><th>Tx/Rx</th></tr>'
                                f'{trs or "<tr><td colspan=7 class=muted>No captured events.</td></tr>"}</table></div>')
        traces_panel = (f'<div class="panel"><h2>Protocol traces · {len(traces)}</h2><p class=muted>Metadata-only capture. Raw SSH output, SNMP packets and credentials are never stored.</p>'
                        f'<table><tr><th>Trace</th><th>Device</th><th>Protocol</th><th>Status</th><th>Events</th><th></th></tr>{"".join(trace_rows) or "<tr><td colspan=6 class=muted>No traces linked.</td></tr>"}</table>{trace_form}</div>{trace_events}')

        exports = self.manager.case_exports.list_exports(key, 200)
        export_rows = []
        for item in exports:
            signature = html.escape(item.get("signature_state") or "UNSIGNED")
            avail = "available" if item.get("available") else "missing"
            actions = ""
            if can_write and item.get("available"):
                actions = (f'<a href="/incident-export-download?incident={_q(key)}&export={_q(item["export_key"])}">Download</a> '
                           f'<form method=post action="/incident-export-verify" style="display:inline;margin:0">{self._csrf_field()}'
                           f'<input type=hidden name=ref value="{html.escape(key)}"><input type=hidden name=export value="{html.escape(item["export_key"])}">'
                           f'<button class="ghost" style="padding:4px 9px">Verify</button></form>')
            export_rows.append(f'<tr><td><code>{html.escape(item["export_key"])}</code></td><td>{html.escape(_fmt_ts(item.get("created_ts")))}</td><td>{self._human_bytes(item.get("size"))}</td><td>{signature}</td><td>{avail}</td><td>{actions}</td></tr>')
        export_form = ""
        if can_write:
            checks = ''.join(f'<label style="font-weight:400"><input style="width:auto;margin-right:6px" type=checkbox name=bundle value="{html.escape(b["bundle_name"])}">{html.escape(b["bundle_name"])}</label>' for b in linked)
            export_form = f'''<form method=post action="/incident-export-create">{self._csrf_field()}<input type=hidden name=ref value="{html.escape(key)}">
<label>Reason</label><input name=reason maxlength=1000>
<div><label>Diagnostic bundles <span class=muted>(leave all unchecked to include all linked bundles)</span></label>{checks or '<span class=muted>No bundles linked.</span>'}</div>
<label style="font-weight:400;margin-top:10px"><input style="width:auto;margin-right:6px" type=checkbox name=require_signature value=1>Require evidence signature</label>
<button>Create support-case export</button></form>'''
        exports_panel = (f'<div class="panel"><h2>Support-case exports · {len(exports)}</h2><table><tr><th>Export</th><th>Created</th><th>Size</th><th>Signature</th><th>State</th><th></th></tr>'
                         f'{"".join(export_rows) or "<tr><td colspan=6 class=muted>No case exports.</td></tr>"}</table>{export_form}</div>')

        investigation = self.manager.incidents.investigation_view(key, 500)
        investigation_panels = render_incident_correlation(self, key, can_write, investigation)

        notice = self._incident_notice(q)
        body = summary + controls + investigation_panels + evidence_panel + traces_panel + bundles_panel + exports_panel
        return self._send(self._page("Incident", body, sess, flash=notice))

    def _incident_error(self, sess, ref, exc, status=400):
        link = f'/incident?ref={_q(ref)}' if ref else "/incidents"
        body = f'<div class="err">{html.escape(str(exc))}</div><p><a href="{link}">Return to incident console</a></p>'
        return self._send(self._page("Incident operation failed", body, sess), status)

    def _incident_export_download(self, q, sess):
        if not self._incident_write_allowed(sess):
            return self._send("forbidden", 403, "text/plain")
        ref = (q.get("incident") or [""])[0].strip()
        export_key = (q.get("export") or [""])[0].strip()
        try:
            item, path = self.manager.case_exports.record_download(ref, export_key, sess["username"])
        except ValueError as exc:
            return self._incident_error(sess, ref, exc, 409 if "integrity" in str(exc) or "signature" in str(exc) else 404)
        return self._send_file(path, "application/gzip", [("Content-Disposition", f'attachment; filename="{item["filename"]}"')])

    def _do_incident_create(self, form, sess):
        if not self._incident_write_allowed(sess):
            return self._send("forbidden", 403, "text/plain")
        try:
            item = self.manager.incidents.create(
                (form.get("title") or [""])[0],
                (form.get("description") or [""])[0],
                (form.get("severity") or ["MEDIUM"])[0],
                sess["username"], (form.get("tags") or [""])[0])
        except ValueError as exc:
            return self._incident_error(sess, "", exc)
        return self._redirect(f'/incident?ref={_q(item["incident_key"])}&notice=created')

    def _do_incident_update(self, form, sess):
        ref = (form.get("ref") or [""])[0]
        if not self._incident_write_allowed(sess):
            return self._send("forbidden", 403, "text/plain")
        try:
            self.manager.incidents.update(
                ref, sess["username"], title=(form.get("title") or [""])[0],
                description=(form.get("description") or [""])[0],
                severity=(form.get("severity") or ["MEDIUM"])[0],
                tags=(form.get("tags") or [""])[0])
        except ValueError as exc:
            return self._incident_error(sess, ref, exc)
        return self._redirect(f'/incident?ref={_q(ref)}&notice=updated')

    def _do_incident_status(self, form, sess):
        ref = (form.get("ref") or [""])[0]
        if not self._incident_write_allowed(sess):
            return self._send("forbidden", 403, "text/plain")
        try:
            self.manager.incidents.set_status(ref, (form.get("status") or [""])[0], sess["username"], (form.get("note") or [""])[0])
        except ValueError as exc:
            return self._incident_error(sess, ref, exc)
        return self._redirect(f'/incident?ref={_q(ref)}&notice=status')

    def _do_incident_bundle_link(self, form, sess, unlink=False):
        ref = (form.get("ref") or [""])[0]
        bundle = (form.get("bundle") or [""])[0]
        if not self._incident_write_allowed(sess):
            return self._send("forbidden", 403, "text/plain")
        try:
            if unlink:
                self.manager.incidents.unlink_bundle(ref, bundle, sess["username"])
            else:
                self.manager.incidents.link_bundle(ref, bundle, sess["username"])
        except ValueError as exc:
            return self._incident_error(sess, ref, exc)
        return self._redirect(f'/incident?ref={_q(ref)}&notice={"bundle-unlinked" if unlink else "bundle-linked"}')

    def _do_incident_evidence_link(self, form, sess):
        ref = (form.get("ref") or [""])[0]
        kind = (form.get("type") or [""])[0]
        source = (form.get("source_ref") or [""])[0]
        note = (form.get("note") or [""])[0]
        if not self._incident_write_allowed(sess):
            return self._send("forbidden", 403, "text/plain")
        try:
            if kind == "drift":
                self.manager.incidents.link_drift(ref, source, sess["username"], note)
            else:
                self.manager.incidents.link_evidence(ref, kind, source, sess["username"], note)
        except ValueError as exc:
            return self._incident_error(sess, ref, exc)
        return self._redirect(f'/incident?ref={_q(ref)}&notice=evidence-linked')

    def _do_incident_evidence_unlink(self, form, sess):
        ref = (form.get("ref") or [""])[0]
        if not self._incident_write_allowed(sess):
            return self._send("forbidden", 403, "text/plain")
        try:
            self.manager.incidents.unlink_evidence(ref, int((form.get("link_id") or ["0"])[0]), sess["username"])
        except (ValueError, TypeError) as exc:
            return self._incident_error(sess, ref, exc)
        return self._redirect(f'/incident?ref={_q(ref)}&notice=evidence-unlinked')

    def _do_incident_trace_start(self, form, sess):
        ref = (form.get("ref") or [""])[0]
        if not self._incident_write_allowed(sess):
            return self._send("forbidden", 403, "text/plain")
        try:
            self.manager.protocol_traces.start(
                (form.get("device") or [""])[0], (form.get("protocol") or [""])[0],
                actor=sess["username"], incident_ref=ref,
                ttl=int((form.get("ttl") or ["900"])[0]), reason=(form.get("reason") or [""])[0])
        except (ValueError, TypeError) as exc:
            return self._incident_error(sess, ref, exc)
        return self._redirect(f'/incident?ref={_q(ref)}&notice=trace-started')

    def _do_incident_trace_stop(self, form, sess):
        ref = (form.get("ref") or [""])[0]
        trace_ref = (form.get("trace") or [""])[0]
        if not self._incident_write_allowed(sess):
            return self._send("forbidden", 403, "text/plain")
        try:
            incident = self.manager.incidents.get(ref)
            trace = self.manager.protocol_traces.get(trace_ref)
            if not incident or not trace or trace.get("incident_id") != incident["id"]:
                raise ValueError("protocol trace is not linked to this incident")
            self.manager.protocol_traces.stop(trace_ref, sess["username"])
        except ValueError as exc:
            return self._incident_error(sess, ref, exc)
        return self._redirect(f'/incident?ref={_q(ref)}&notice=trace-stopped')

    def _do_incident_export_create(self, form, sess):
        ref = (form.get("ref") or [""])[0]
        if not self._incident_write_allowed(sess):
            return self._send("forbidden", 403, "text/plain")
        bundles = form.get("bundle") or []
        try:
            self.manager.case_exports.export_case(
                ref, sess["username"], bundle_names=bundles or None,
                reason=(form.get("reason") or [""])[0],
                require_signature=(form.get("require_signature") or [""])[0] == "1")
        except ValueError as exc:
            return self._incident_error(sess, ref, exc)
        return self._redirect(f'/incident?ref={_q(ref)}&notice=export-created')

    def _do_incident_export_verify(self, form, sess):
        ref = (form.get("ref") or [""])[0]
        export_key = (form.get("export") or [""])[0]
        if not self._incident_write_allowed(sess):
            return self._send("forbidden", 403, "text/plain")
        try:
            self.manager.case_exports.verify_signature(ref, export_key, actor=sess["username"])
        except ValueError as exc:
            return self._incident_error(sess, ref, exc, 409)
        return self._redirect(f'/incident?ref={_q(ref)}&notice=export-verified')

    def _route_get(self):
        from . import notification_email_actions
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)
        if u.path.startswith("/api/v1/") and self._handle_api_get(u.path, q):
            return
        if u.path == "/healthz":
            return self._health(False)
        if u.path == "/readyz":
            return self._health(True)
        if u.path == "/metrics":
            return self._metrics()
        if u.path == "/login":
            return self._login_page()
        routes = {
            "/": lambda s: self._dashboard(s),
            "/dashboard": lambda s: self._mc9_dashboard_page(s),
            "/traffic": lambda s: self._mc9_traffic_page(q, s),
            "/device": lambda s: self._device_page(q, s),
            "/ping-fragment": lambda s: self._ping_fragment(q,s),
            "/service-channel-fragment": lambda s: self._services_fragment(q,s),
            "/sensor-channels": lambda s: self._channels_page(q,s),
            "/notification-pause": lambda s: self._notification_pause_page(q,s),
            "/device-monitoring-trends": lambda s: self._device_monitoring_trends(q, s),
            "/interface-channel-fragment": lambda s: self._interface_fragment(q,s),
            "/device-new": lambda s: self._device_form(q, s),
            "/raw": lambda s: self._raw(q),
            "/diff": lambda s: self._diff_page(q, s),
            "/groups": lambda s: self._hierarchy_review_page(q,s) if "policy_review" in q else self._group_availability_page(q,s) if q.get("availability_group") else self._groups_page(s),
            "/automation": lambda s: self._automation_page(s),
            "/operations": lambda s: self._operations_page(q, s),
            "/requests": lambda s: self._requests_page(s),
            "/request": lambda s: self._request_page(q, s),
            "/compliance": lambda s: self._compliance_page(q, s),
            _support_lifecycle_review.PATH: lambda s: _support_lifecycle_review.page(self, s, q),
            "/alerts": lambda s: self._alerts_page(q, s),
            "/notification-policy": lambda s: self._notification_policy_page(q, s),
            "/email-action": lambda s: notification_email_actions.page(self,s),
            "/snmp": lambda s: self._snmp_page(q, s),
            "/protocols": lambda s: self._protocols_page(q, s),
            "/topology": lambda s: self._topology_page(q, s),
            "/dependencies": lambda s: self._dependencies_page(q, s),
            "/endpoints": lambda s: self._endpoints_page(q, s),
            "/ipam": lambda s: self._ipam_page(q, s),
            "/duty-planning": lambda s: self._duty_page(q, s),
            "/events": lambda s: self._events_page(q, s),
            "/op-alerts": lambda s: self._op_alerts_page(q, s),
            "/incidents": lambda s: self._incidents_page(q, s),
            "/incident": lambda s: self._incident_page(q, s),
            "/incident-export-download": lambda s: self._incident_export_download(q, s),
            "/diagnostics": lambda s: self._diagnostics_page(s),
            "/traces": lambda s: self._traces_page(q, s),
            "/debug-download": lambda s: self._debug_download(q, s),
            "/device-history": lambda s: self._device_history_page(q, s),
            "/snmp-series": lambda s: self._snmp_series(q, s),
            "/snmp-history": lambda s: self._snmp_history(q, s),
            "/secret-info": lambda s: self._secret_info(q, s),
            "/vault": lambda s: self._vault_page(q, s),
            "/settings": lambda s: self._settings_page_v2(s, q=q),
            "/users": lambda s: self._users_page(s),
            "/audit": lambda s: self._audit_page(s, q),
            "/runs": lambda s: self._runs_page(s, q),
            "/search": lambda s: self._search_page(q, s),
            "/account": lambda s: self._account_page(s),
            "/device-import": lambda s: self._device_import_page(q, s),
            "/device-templates": lambda s: self._templates_page(s),
            "/discovery": lambda s: self._discovery_page(s),
            "/sites": lambda s: self._sites_page(s),
            "/site-availability": lambda s: self._site_availability_page(q,s),
            "/site-sla-contracts": lambda s: self._site_sla_contracts_page(q,s),
            "/site-snmp-history": lambda s: self._site_snmp_history_page(q,s),
            "/ha-management": lambda s: self._ha_management_page(s),
            "/help": lambda s: self._help_page(s),
            "/mib": lambda s: self._mib_page(q, s),
        }
        routes.update(self._workflow_routes(q))
        h = routes.get(u.path)
        if not h:
            return self._send("not found", 404, "text/plain")
        sess = self._require_auth()
        if sess is None:
            return
        if area := workspaces.disabled_web_area(self.manager.settings, u.path):
            return self._workspace_off(area, sess)
        return h(sess)

    def _monitor_schedule_panel(self):
        st = getattr(self.manager, "monitor_schedule_status", None)
        if not st:
            return '<p class="muted">Checks are off or will start after the console restarts.</p>'
        lag = float(st.get("max_lag_seconds") or 0)
        verdict = ("Checks are paused." if not st.get("running") else
                   "Checks are behind schedule. Increase simultaneous checks or allow a longer interval."
                   if lag >= int(self.manager.settings.get("monitor_poll_interval") or 60) else
                   "Checks are running.")
        return (f'<p>{html.escape(verdict)}</p><p class="muted">'
                f'{int(st.get("inflight") or 0)} running · {int(st.get("due") or 0)} waiting · '
                f'{int(st.get("expired") or 0)} timed out · longest wait {lag:.1f}s</p>'
                f'<p class="muted">{len(st.get("quota_waiting", {}))} waiting for cloud quota or Vault unlock (not executed).</p>')

    def _workspace_off(self, area, sess):
        from .features import off_message
        link = ('<p><a class="btn" href="/settings?section=features">Open Settings → Features</a></p>'
                if _can(sess["role"], "settings") else
                '<p class="muted">Ask an administrator if you need it.</p>')
        return self._send(self._page(workspaces.LABELS[area],
                                     '<div class="panel"><p class="muted">This workspace is off.</p>'
                                     f'<p>{html.escape(off_message(area))}</p>{link}</div>', sess), 403)

    def _route_post(self):
        from . import notification_email_actions
        u = urllib.parse.urlparse(self.path)
        if u.path.startswith("/api/v1/"):
            if u.path.startswith("/api/v1/external-evidence/"):
                length = int(self.headers.get("Content-Length", 0) or 0)
                if length > self.manager.external_evidence.global_payload_limit():
                    return self._api_json({"error": "PAYLOAD_TOO_LARGE", "detail": "request body exceeds global external evidence limit"}, 413)
            form = self._read_post()
            if self._handle_api_post(u.path, form):
                return
        if u.path == "/mib-upload":
            return self._do_mib_upload_raw()
        if u.path == "/vendor-profile-upload":
            return self._do_vendor_profile_upload_raw()
        if u.path == _support_lifecycle_review.PATH:
            if u.query or self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower() != "application/x-www-form-urlencoded":
                raise RequestRejected("Invalid offline review request", 400)
            form = self._read_post(max_bytes=_support_lifecycle_review.MAX_REQUEST_BYTES)
        else:
            form = self._read_post()
        if u.path == "/login":
            return self._do_login(form)
        if u.path == "/setup-admin":
            return self._do_setup_admin(form)
        if not self._require_auth():
            return
        _, sess = self._session()
        if not self._check_csrf(form):
            return self._send(self._page("Error",
                              '<div class="err">CSRF check failed.</div>', sess), 403)
        if area := workspaces.disabled_web_area(self.manager.settings, u.path):
            return self._workspace_off(area, sess)
        if u.path.startswith("/ops-"):
            if self._dispatch_ops_post(u.path, form, sess):
                return
            return self._send("not found", 404, "text/plain")
        handlers = {
            "/logout": lambda: self._do_logout(),
            "/ipam": lambda: self._ipam_action(form, sess),
            "/duty-planning": lambda: self._duty_action(form, sess),
            "/ping-action": lambda: self._ping_action(form,sess),
            "/channel-policy": lambda: self._channel_policy(form,sess),
            "/service-cadence": lambda: self._cadence_action(form,sess),
            "/availability-target": lambda: self._availability_target_action(form,sess),
            "/site-sla-contracts": lambda: self._site_sla_contracts_action(form,sess),
            "/notification-pause": lambda: self._notification_pause_action(form,sess),
            "/notification-policy": lambda: self._notification_policy_action(form,sess),
            "/email-action": lambda: notification_email_actions.post(self,form,sess),
            "/device-template-action": lambda: self._template_action(form, sess),
            "/discovery-action": lambda: self._discovery_action(form, sess),
            "/site-action": lambda: self._site_action(form,sess),
            "/ha-primary-action": lambda: self._ha_primary_action(sess),
            "/unlock-vault": lambda: self._do_unlock(form, sess),
            "/collect": lambda: self._do_collect(form, sess),
            "/snmp-poll": lambda: self._do_snmp(form, sess),
            "/protocol-save": lambda: self._do_protocol_save(form, sess),
            "/protocol-collect": lambda: self._do_protocol_collect(form, sess),
            "/protocol-delete": lambda: self._do_protocol_delete(form, sess),
            "/protocol-inspect": lambda: self._do_protocol_inspect(form, sess),
            "/debug-create": lambda: self._do_debug_create(form, sess),
            "/debug-verify": lambda: self._do_debug_verify(form, sess),
            "/debug-cleanup": lambda: self._do_debug_cleanup(form, sess),
            "/trace-start": lambda: self._do_trace_start(form, sess),
            "/trace-stop": lambda: self._do_trace_stop(form, sess),
            "/topology-discover": lambda: self._do_topology_discover(form, sess),
            "/endpoint-port-filter": lambda: self._do_endpoint_port_filter(form, sess),
            "/dependency-entity-save": lambda: self._do_dependency_entity_save(form, sess),
            "/dependency-edge-save": lambda: self._do_dependency_edge_save(form, sess),
            "/sensor-dependency-save": lambda: self._do_sensor_dependency(form, sess),
            "/sensor-dependency-remove": lambda: self._do_sensor_dependency(form, sess, remove=True),
            "/integration-source-save": lambda: self._do_integration_source_save(form, sess),
            "/integration-source-state": lambda: self._do_integration_source_state(form, sess),
            "/api-token-create": lambda: self._do_api_token_create(form, sess),
            "/api-token-revoke": lambda: self._do_api_token_revoke(form, sess),
            "/incident-create": lambda: self._do_incident_create(form, sess),
            "/incident-update": lambda: self._do_incident_update(form, sess),
            "/incident-status": lambda: self._do_incident_status(form, sess),
            "/incident-bundle-link": lambda: self._do_incident_bundle_link(form, sess),
            "/incident-bundle-unlink": lambda: self._do_incident_bundle_link(form, sess, True),
            "/incident-evidence-link": lambda: self._do_incident_evidence_link(form, sess),
            "/incident-evidence-unlink": lambda: self._do_incident_evidence_unlink(form, sess),
            "/incident-correlate": lambda: self._do_incident_correlate(form, sess),
            "/incident-trace-start": lambda: self._do_incident_trace_start(form, sess),
            "/incident-trace-stop": lambda: self._do_incident_trace_stop(form, sess),
            "/incident-export-create": lambda: self._do_incident_export_create(form, sess),
            "/incident-export-verify": lambda: self._do_incident_export_verify(form, sess),
            "/device-save": lambda: self._do_device_save(form, sess),
            "/device-delete": lambda: self._do_device_delete(form, sess),
            "/device-test": lambda: self._do_device_test(form, sess),
            "/device-monitor-check": lambda: self._do_device_monitor_check(form, sess),
            "/device-secret-reveal": lambda: self._do_device_secret_reveal(form, sess),
            "/account-password": lambda: self._do_account_password(form, sess),
            "/device-import": lambda: self._do_device_import(form, sess),
            "/device-run": lambda: self._do_device_run(form, sess),
            "/group-save": lambda: self._do_group_save(form, sess),
            "/group-delete": lambda: self._do_group_delete(form, sess),
            "/monitor-inheritance": lambda: self._do_monitor_inheritance(form, sess),
            "/baseline-set": lambda: self._do_baseline(form, sess, True),
            "/baseline-clear": lambda: self._do_baseline(form, sess, False),
            "/request-submit": lambda: self._do_request_submit(form, sess),
            "/request-approve": lambda: self._do_request_action(form, sess, "approve"),
            "/request-reject": lambda: self._do_request_action(form, sess, "reject"),
            "/request-execute": lambda: self._do_request_execute(form, sess),
            "/run-adhoc": lambda: self._do_run_adhoc(form, sess),
            "/script-save": lambda: self._do_script_save(form, sess),
            "/script-delete": lambda: self._do_script_delete(form, sess),
            "/mib-delete": lambda: self._do_mib_delete(form, sess),
            "/vendor-profile-delete": lambda: self._do_vendor_profile_delete(form, sess),
            "/vendor-profile-reload": lambda: self._do_vendor_profile_reload(form, sess),
            "/compliance-run": lambda: self._do_compliance_run(form, sess),
            _support_lifecycle_review.PATH: lambda: _support_lifecycle_review.post(self, sess, form),
            "/alert-rule-add": lambda: self._do_alert_rule_add(form, sess),
            "/alert-rule-delete": lambda: self._do_alert_rule_delete(form, sess),
            "/op-alert-action": lambda: self._do_op_alert_action(form, sess),
            "/maintenance-add": lambda: self._do_maintenance_add(form, sess),
            "/maintenance-cancel": lambda: self._do_maintenance_cancel(form, sess),
            "/report-schedule-add": lambda: self._do_report_schedule_add(form, sess),
            "/report-schedule-action": lambda: self._do_report_schedule_action(form, sess),
            "/smtp-test": lambda: self._do_smtp_test(form, sess),
            "/oauth-test": lambda: self._do_oauth_test(form, sess),
            "/db-test": lambda: self._do_history_db_test(form, sess),  # legacy alias
            "/history-db-test": lambda: self._do_history_db_test(form, sess),
            "/core-db-test": lambda: self._do_core_db_test(form, sess),
            "/vault-create": lambda: self._do_vault_create(form, sess),
            "/vault-secret-save": lambda: self._do_vault_secret_save(form, sess),
            "/vault-secret-delete": lambda: self._do_vault_secret_delete(form, sess),
            "/settings-save": lambda: self._do_settings_save_v2(form, sess),
            "/user-create": lambda: self._do_user_create(form, sess),
            "/user-update": lambda: self._do_user_update(form, sess),
            "/user-access": lambda: self._do_user_access(form, sess),
        }
        handlers.update(self._workflow_posts(form, sess))
        h = handlers.get(u.path)
        if h:
            return h()
        self._send("not found", 404, "text/plain")

    def _do_login(self, form):
        user = (form.get("username") or [""])[0].strip()
        pw = (form.get("password") or [""])[0]
        ip = self._client_ip()
        retry = _LOGIN_THROTTLE.retry_after(ip, user)
        if retry:
            self.manager.db.audit(user or "(blank)", "login_throttled", "console", f"source={ip}")
            _obs_event("auth_throttled", username=user, source_ip=ip, retry_after=retry)
            return self._send("<!doctype html><html><body><h1>Too many failed attempts</h1><p>Try again shortly.</p></body></html>",
                              429, headers=[("Retry-After", str(retry))])
        u = self.manager.users.verify(user, pw)
        if not u:
            retry = _LOGIN_THROTTLE.failure(ip, user)
            self.manager.db.audit(user or "(blank)", "login_failure", "console", f"source={ip}")
            METRICS.inc("netconfig_auth_failures_total")
            _obs_event("auth_failure", username=user, source_ip=ip)
            return self._login_page(error="Invalid username or password.")
        _LOGIN_THROTTLE.success(ip, user)
        token, _session_record = _create_managed_session(u)
        self.manager.db.audit(u["username"], "login", "console", f"source={ip}")
        METRICS.inc("netconfig_logins_total")
        _obs_event("auth_success", username=u["username"], source_ip=ip)
        secure = "; Secure" if (self.manager.settings.get("cookie_secure") or self.tls_enabled) else ""
        self._redirect(safe_next_path((form.get("next") or [""])[0]) or "/", headers=[
            ("Set-Cookie", f"ncsid={token}; HttpOnly; SameSite=Strict; Path=/{secure}")])

    def _do_logout(self):
        tok, sess = self._session()
        with _SESSIONS_LOCK:
            _SESSIONS.pop(tok, None)
        if sess:
            self.manager.db.audit(sess["username"], "logout", "console", f"source={self._client_ip()}")
            _obs_event("auth_logout", username=sess["username"], source_ip=self._client_ip())
        self._redirect("/login", headers=[("Set-Cookie", "ncsid=; Max-Age=0; HttpOnly; SameSite=Strict; Path=/")])

    def _try_vault_password(self, sess, action, target, operation):
        """Use one process-local attempt budget for the single master password."""
        user = sess["username"]
        source = self._client_ip()
        key = ("vault", "master")
        if not _VAULT_ATTEMPT_LOCK.acquire(blocking=False):
            return None, False, None
        try:
            retry = _VAULT_THROTTLE.retry_after(*key)
            if retry:
                self.manager.db.audit(user, action + "_throttled", target, f"source={source}")
                return retry, False, None
            try:
                result = operation()
            except (ValueError, OSError):
                _VAULT_THROTTLE.failure(*key)
                self.manager.db.audit(user, action + "_failed", target, f"source={source}")
                return 0, False, None
            _VAULT_THROTTLE.success(*key)
            return 0, True, result
        finally:
            _VAULT_ATTEMPT_LOCK.release()

    def _do_unlock(self, form, sess):
        from .web_forms import feedback
        target = safe_next_path((form.get("next") or [""])[0]) or "/vault"
        if not _can(sess["role"], "unlock_vault"):
            return feedback(self, sess, target, "Not permitted to unlock the vault.")
        pw = (form.get("master") or [""])[0]
        if not self.manager.vault.exists():
            return feedback(self, sess, target, "No Vault has been created.")
        retry, ok, _ = self._try_vault_password(
            sess, "unlock_vault", "", lambda: self.manager.unlock_vault(pw))
        if retry is None:
            return self._send(self._page("Vault",
                              '<div class="err">Another Vault password check is in progress. Try again shortly.</div>',
                              sess), 409, headers=[("Retry-After", "1")])
        if retry:
            return self._send(self._page("Vault", '<div class="err">Too many attempts. Try again shortly.</div>',
                                         sess), 429, headers=[("Retry-After", str(retry))])
        if ok:
            self.manager.db.audit(sess["username"], "unlock_vault", "", "")
            return feedback(self, sess, target, "Vault unlocked. Continue your previous task.")
        return feedback(self, sess, target, "Wrong master password or the Vault could not be read.")

    def _device_secret_panel(self, dev, sess, revealed=None, error=""):
        if not _can(sess["role"], "reveal_secrets"):
            return ""
        refs = []
        for usage, key in (("SSH", "secret_ref"), ("Enable", "enable_ref"), ("SNMP", "snmp_ref")):
            ref = str(dev.get(key) or "").strip()
            if ref:
                refs.append((usage, ref))
        if not refs:
            return ('<div class="panel" id="saved-credentials"><h2>Saved credentials</h2>'
                    '<p class="muted">This device does not reference a saved Vault credential.</p></div>')
        error_html = f'<div class="err">{html.escape(error)}</div>' if error else ""
        result = ""
        if revealed is not None:
            labels = {
                "username": "Username", "password": "Password",
                "enable_password": "Enable password", "key_path": "SSH key path",
                "key_passphrase": "SSH key passphrase", "community": "SNMP community",
                "snmp_user": "SNMPv3 user", "snmp_auth_proto": "SNMP auth protocol",
                "snmp_auth_pass": "SNMP auth password", "snmp_priv_proto": "SNMP privacy protocol",
                "snmp_priv_pass": "SNMP privacy password", "snmp_port": "SNMP port",
            }
            blocks = []
            for ref, item in revealed.items():
                uses = ", ".join(usage for usage, candidate in refs if candidate == ref)
                rows = "".join(
                    f'<tr><th>{html.escape(labels.get(key, key.replace("_", " ").title()))}</th>'
                    f'<td><code>{html.escape(str(value))}</code></td></tr>'
                    for key, value in item.items() if value not in (None, ""))
                blocks.append(f'<h3>{html.escape(ref)} <span class="badge b-dim">{html.escape(uses)}</span></h3>'
                              + (f'<table>{rows}</table>' if rows else '<p class="muted">The saved entry has no values.</p>'))
            result = ('<div class="err" style="border-color:var(--ok);background:var(--ok10);color:var(--text)">'
                      'Sensitive values are shown only in this response. Close or reload this page when finished.</div>'
                      + "".join(blocks))
        refs_text = " · ".join(f'{usage}: {html.escape(ref)}' for usage, ref in refs)
        return (f'<div class="panel" id="saved-credentials"><h2>Saved credentials</h2>{error_html}{result}'
                f'<p class="muted">{refs_text}</p>'
                '<p class="muted">Administrator only. Enter the Vault master password each time. '
                'Use this only over HTTPS or a trusted administrator network.</p>'
                f'<form method=post action="/device-secret-reveal" class="row">{self._csrf_field()}'
                f'<input type=hidden name=name value="{html.escape(dev["name"])}">'
                '<input type=password name=master autocomplete=current-password maxlength=1024 '
                'placeholder="Vault master password" required>'
                '<div style="flex:0"><button>Reveal saved values once</button></div></form></div>')

    def _device_history_page(self, q, sess):
        name = (q.get("name") or [""])[0]
        if not self.manager.inv.get(name):
            return self._send("unknown device",404,"text/plain")
        if (q.get("kind") or [""]) == ["traffic_health"]:
            from .web_traffic_health import render
            body = render(self, name, q)
            return self._send(self._page("Saved traffic and health · "+name, body, sess),
                              headers=[("Cache-Control", "no-store")])
        from .web_history import device_history
        body = device_history(self,name,(q.get("kind") or ["sensor_observations"])[0])
        return self._send(self._page("Daily history · "+name,body,sess))

    def _device_monitoring_trends(self, q, sess):
        name = (q.get("name") or [""])[0].strip()
        dev = self.manager.inv.get(name)
        if not dev:
            return self._send("unknown device", 404, "text/plain")
        from .web_evidence import vendor_measurements_overview_content
        content = vendor_measurements_overview_content(self, name)
        if not content:
            content = ('<div class="telemetry-panel-head"><div><h2>Monitoring trends</h2>'
                       '<p class="muted">No mapped numeric monitoring data is currently saved.</p></div></div>'
                       '<p class="muted" data-monitoring-refresh-status>Auto-update will check for newly saved monitoring values.</p>')
        return self._send(content, headers=[("Cache-Control", "no-store, max-age=0")])

    def _do_device_secret_reveal(self, form, sess):
        name = (form.get("name") or [""])[0].strip()
        dev = self.manager.inv.get(name)
        if not _can(sess["role"], "reveal_secrets"):
            return self._send(self._page("Saved credentials", '<div class="err">Admin only.</div>', sess), 403)
        if not dev:
            return self._send(self._page("Device", '<div class="err">Unknown device.</div>', sess), 404)
        headers = [("Cache-Control", "no-store, max-age=0"), ("Pragma", "no-cache")]
        ip = self._client_ip()
        master = (form.get("master") or [""])[0]
        if not self.manager.vault.exists():
            return self._device_page({"name": [name]}, sess, reveal_error="No Vault has been created.",
                                     reveal_status=409, reveal_headers=headers)
        refs = dict.fromkeys(
            ref for key in ("secret_ref", "enable_ref", "snmp_ref")
            if (ref := str(dev.get(key) or "").strip()))
        retry, ok, revealed = self._try_vault_password(
            sess, "vault_secret_reveal", name,
            lambda: self.manager.vault.read_secrets_once(master, refs))
        if retry is None:
            return self._device_page(
                {"name": [name]}, sess,
                reveal_error="Another Vault password check is in progress. Try again shortly.",
                reveal_status=409, reveal_headers=headers + [("Retry-After", "1")])
        if retry:
            return self._device_page({"name": [name]}, sess, reveal_error="Too many incorrect attempts. Try again shortly.",
                                     reveal_status=429, reveal_headers=headers + [("Retry-After", str(retry))])
        if not ok:
            return self._device_page({"name": [name]}, sess, reveal_error="Wrong Vault master password.",
                                     reveal_status=403, reveal_headers=headers)
        self.manager.db.audit(sess["username"], "vault_secret_reveal", name,
                              f"source={ip}; references={len(revealed)}")
        return self._device_page({"name": [name]}, sess, revealed=revealed,
                                 reveal_status=200, reveal_headers=headers)

    def _device_page(self, q, sess, revealed=None, reveal_error="", reveal_status=200, reveal_headers=None):
        name = (q.get("name") or [""])[0]
        m = self.manager
        dev = m.inv.get(name)
        if not dev:
            return self._send(self._page("Device", '<div class="err">Unknown device.</div>', sess), 404)
        _dt = _dtypes(dev)
        managed = _is_managed_device(dev)
        application_only = _dt == {"application"}
        cur = m.store.current(name) if managed else None
        versions = m.store.versions(name) if managed else []
        cfg_html = f'<pre>{html.escape(cur)}</pre>' if cur else '<p class="muted">No config stored yet.</p>'

        drift = m.store.saved_comparison(name, include_diff=True) if managed else None
        drift_html = ""
        base = m.store.get_baseline(name) if managed else None
        base_ctrl = ""
        if _can(sess["role"], "manage_devices") and versions:
            if base:
                base_ctrl = (f'<form method=post action="/baseline-clear" style="display:inline">'
                             f'{self._csrf_field()}<input type=hidden name=name value="{html.escape(name)}">'
                             f'<button class=ghost>Clear baseline</button></form>')
            base_ctrl += (f'<form method=post action="/baseline-set" style="display:inline;margin-left:6px">'
                          f'{self._csrf_field()}<input type=hidden name=name value="{html.escape(name)}">'
                          f'<button>Set current as baseline</button></form>')
        if drift and drift["comparison_state"] == "NOT_BASELINED":
            drift_html = ('<div class="panel"><h2>Baseline <span class="badge b-dim">No baseline selected</span></h2>'
                          '<p class="muted">No saved baseline comparison is available.</p></div>')
        elif drift:
            baseline_info = (f'<p class="muted">Baseline snapshot: {html.escape(str(drift["baseline_stamp"] or "Unknown"))}'
                             f' · Selected: {html.escape(str(drift["baseline_ts"] or "Unknown"))}</p>'
                             '<p class="muted">Saved configuration evidence only; not live device proof.</p>')
            if drift["comparison_state"] == "UNAVAILABLE":
                drift_html = ('<div class="panel"><h2>Baseline <span class="badge b-dim">Unable to compare</span></h2>'
                              + baseline_info + f'<p class="muted">{html.escape(drift["reason"])}</p></div>')
            elif drift["comparison_state"] == "DRIFTED":
                rem = ""
                if _can(sess["role"], "remediate"):
                    rem = (f'<form method=post action="/request-submit" style="display:inline;margin-left:8px">'
                           f'{self._csrf_field()}'
                           f'<input type=hidden name=title value="Remediate drift on {html.escape(name)}">'
                           f'<input type=hidden name=body value="(replay baseline)">'
                           f'<input type=hidden name=target_kind value="device">'
                           f'<input type=hidden name=target_value value="{html.escape(name)}">'
                           f'<input type=hidden name=mode value="remediate">'
                           f'<button class=danger>Submit remediation request</button></form>')
                drift_html = (f'<div class="panel"><h2>Drift from baseline '
                              f'<span class="badge b-bad">drifted</span></h2>'
                              f'{baseline_info}<pre class="diff">{_colorize_diff(drift["diff"])}</pre>{rem}</div>')
            else:
                drift_html = ('<div class="panel"><h2>Baseline '
                              '<span class="badge b-ok">in sync</span></h2>'
                              + baseline_info + '<p class="muted">Current saved config matches the baseline.</p></div>')

        opts = "".join(f'<option value="{html.escape(v["stamp"])}">{html.escape(v["stamp"])}</option>'
                       for v in reversed(versions))
        diff_picker = ""
        if len(versions) >= 2:
            diff_picker = (f'<div class="panel"><h2>Compare versions</h2>'
                           f'<form method=get action="/diff" class="row">'
                           f'<input type=hidden name=name value="{html.escape(name)}">'
                           f'<div><label>Older</label><select name=a>{opts}</select></div>'
                           f'<div><label>Newer</label><select name=b>{opts}</select></div>'
                           f'<div style="flex:0;align-self:end"><button>Diff</button></div>'
                           f'</form></div>')

        vrows = "".join(
            f'<tr><td class="muted">{html.escape(v["stamp"])}</td>'
            f'<td class="muted">{html.escape(v["hash"][:16])}</td>'
            f'<td class="right"><a href="/raw?name={_q(name)}&version={_q(v["stamp"])}" target=_blank>raw</a></td></tr>'
            for v in reversed(versions)) or '<tr><td class="muted" colspan=3>none</td></tr>'

        fx = m.inv.get_facts(name) if managed else None
        snmp_html = ""
        if fx:
            _oid = (fx.get("sysobjectid") or "").strip()
            if _oid:
                _mapping = self.manager.mibindex.resolve_detail(_oid)
                _resolved = _mapping["name"]
                _source = _mapping["source"]
                _source_html = (f' <span class="muted">MIB: {html.escape(_source)}</span>'
                                if _source else "")
                _clean = _resolved.lstrip(".")
                if _resolved and _clean != _oid.lstrip("."):
                    if re.search(r"[A-Za-z][\w-]*\.\d", _resolved):   # name + numeric tail = partial
                        _oid_cell = (f'<b>{html.escape(_resolved)}</b> '
                                     f'<span class="muted">{html.escape(_oid)} \u00b7 upload the '
                                     f'vendor MIB to fully name it</span>{_source_html}')
                    else:                                             # fully named
                        _oid_cell = (f'<b>{html.escape(_resolved)}</b> '
                                     f'<span class="muted">{html.escape(_oid)}</span>{_source_html}')
                else:
                    _oid_cell = (f'<code>{html.escape(_oid)}</code> '
                                 f'<span class="muted">(no MIB match)</span>')
                _oid_row = f'<tr><th>Model (sysObjectID)</th><td>{_oid_cell}</td></tr>'
            else:
                _oid_row = ""
            from .monitor_diagnostics import snmp_public_error
            snmp_html = (f'<table>'
                         f'<tr><th>Reachability</th><td>{snmp_availability(fx, getattr(m, "settings", {}), manager=m, device=name)}</td></tr>'
                         f'<tr><th>Last error</th><td>{html.escape(snmp_public_error(fx) or "—")}</td></tr>'
                         f'<tr><th>sysName</th><td>{html.escape(fx["sysname"])}</td></tr>'
                         f'<tr><th>sysDescr</th><td>{html.escape(fx["sysdescr"])}</td></tr>'
                         f'{_oid_row}'
                         f'<tr><th>Uptime</th><td>{html.escape(fx["uptime"])}</td></tr>'
                         f'<tr><th>Contact</th><td>{html.escape(fx.get("contact", ""))}</td></tr>'
                         f'<tr><th>Location</th><td>{html.escape(fx["location"])}</td></tr>'
                         f'<tr><th>Polled</th><td>{_fmt_ts(fx["last_polled"])}</td></tr></table>')
        if managed and getattr(m.db,"dialect",None)=="sqlite":
            from .monitor_persistence import pending_snmp_cycle
            pending=pending_snmp_cycle(m,name)
            from .snmp_recovery import summary
            staged=summary(m,name)
            if staged:
                snmp_html+=f'<p class="warn">Stored SNMP acquisition awaiting authorized recovery (collected {_fmt_ts(staged["created_ts"])}; expires {_fmt_ts(staged["expires_ts"])}). It is not yet committed evidence.</p>'
            if pending:
                snmp_html+=f'<p class="err">{html.escape(pending["reason_code"])} · {html.escape(pending["reason_summary"])} Started {_fmt_ts(pending["started_ts"])}.</p>'
        snmp_btn = ""
        if _can(sess["role"], "collect") and dev.get("snmp_version"):
            snmp_btn = (f'<form method=post action="/snmp-poll" style="margin-top:10px">'
                        f'{self._csrf_field()}<input type=hidden name=name value="{html.escape(name)}">'
                        f'<button>Poll SNMP</button></form>')

        collect_btn = ""
        if managed and _can(sess["role"], "collect"):
            collect_btn = (f'<form method=post action="/collect" style="margin-top:14px">'
                           f'{self._csrf_field()}<input type=hidden name=name value="{html.escape(name)}">'
                           f'<button>Collect now</button>'
                           f'<a class="btn" style="margin-left:8px" href="/raw?name={_q(name)}" target=_blank>Current raw</a>'
                           f'</form>')
        edit_link = ""
        if _can(sess["role"], "manage_devices"):
            edit_link = (f'<a class="btn ghost" href="/device-new?name={_q(name)}" '
                         'style="float:right;padding:4px 12px">Edit</a>')
        if "network" in _dtypes(dev) and _can(sess["role"], "collect"):
            edit_link += (f'<a class="btn ghost" href="/protocols?device={_q(name)}" '
                          'style="float:right;padding:4px 12px;margin-right:6px">Collection settings</a>')
        address = html.escape(dev["host"])
        address_row = (f'<tr><th>Primary hostname</th><td>{address}</td></tr>'
                       if application_only else
                       f'<tr><th>Address</th><td>{address}:{dev["port"]}</td></tr>')
        managed_rows = ""
        if managed:
            if hasattr(m, "config_collection_method"):
                method = m.config_collection_method(name) or {}
            else:
                try:
                    drv = _get_driver(dev.get("platform") or "generic")
                    override = _validate_config_collect_command(dev.get("config_collect_command") or "")
                    method = {"mode": "cli_ssh", "command": override or (drv.config_command or ""),
                              "source": "device_override" if override else "platform_default"}
                except Exception:
                    method = {}
            if method.get("mode") == "structured":
                collect_method = f'{html.escape(str(method.get("protocol") or "structured"))} {html.escape(str(method.get("path") or ""))}'.strip()
            else:
                source = "device override" if method.get("source") == "device_override" else "platform default"
                collect_method = f'<code>{html.escape(str(method.get("command") or "—"))}</code> <span class="muted">({source})</span>'
            managed_rows = (f'<tr><th>Platform</th><td>{html.escape(dev["platform"])}</td></tr>'
                            f'<tr><th>Config collection</th><td>{collect_method}</td></tr>'
                            f'<tr><th>Auth</th><td>{"SSH key" if dev["use_key"] else "password"}'
                            f'{" · legacy algos" if dev["legacy"] else ""}'
                            f'{" · scrubbed" if dev["scrub"] else ""}</td></tr>'
                            f'<tr><th>SNMP</th><td>{html.escape(dev.get("snmp_version") or "—")}</td></tr>')
        base_html = ('<div style="margin-top:12px">' + base_ctrl + '</div>') if base_ctrl else ""
        meta = (f'<div class="panel"><h2>{html.escape(name)}{edit_link}</h2><table>'
                f'{address_row}<tr><th>Type</th><td>'
                f'{html.escape(", ".join(t.capitalize() for t in sorted(_dt)))}</td></tr>'
                f'{managed_rows}</table>{collect_btn}{base_html}</div>'
                + self._device_secret_panel(dev, sess, revealed=revealed, error=reveal_error))
        run_panel = ""
        if managed and _can(sess["role"], "execute"):
            run_panel = (f'<div class="panel"><h2>Run command</h2>'
                         f'<p class="muted">Runs one server-validated read-only command on the device now (audited). '
                         f'Only show/display/get or exact /export is accepted; all config changes use the approval workflow.</p>'
                         f'<form method=post action="/device-run" class="row">{self._csrf_field()}'
                         f'<input type=hidden name=name value="{html.escape(name)}">'
                         f'<input name=command placeholder="show version" style="margin:0">'
                         f'<div style="flex:0"><button>Run</button></div></form></div>')
        iface_tbl = self._interface_table(name) if managed else ""
        iface_section = ""
        if iface_tbl:
            iface_section = (f'<h2 style="margin-top:14px">Interfaces</h2>{iface_tbl}')
        snmp_link = (f'<a class="btn ghost" href="/snmp?device={_q(name)}" '
                     f'style="margin-left:8px;padding:4px 12px">SNMP page</a>') if dev.get("snmp_version") else ""
        snmp_panel = ((f'<div class="panel"><h2>SNMP facts</h2>'
                       f'{snmp_html or "<p class=muted>Not polled yet.</p>"}'
                       f'{snmp_btn}{snmp_link}{iface_section}</div>') if managed else "")
        # diff of the two most recent stored versions (green added / red deleted)
        lastchange_html = ""
        if len(versions) >= 2:
            a, b = versions[-2]["stamp"], versions[-1]["stamp"]
            try:
                d_lc = m.store.diff_versions(name, a, b)
            except Exception:
                d_lc = ""
            body_lc = (f'<pre class="diff">{_colorize_diff(d_lc)}</pre>' if d_lc
                       else '<p class="muted">No line changes between the last two saved copies.</p>')
            lastchange_html = (f'<div class="panel"><h2>Changes in last backup</h2>'
                               f'<p class="muted">Difference between the previous saved copy and '
                               f'the current one \u2014 <span style="color:var(--ok)">green = added</span>, '
                               f'<span style="color:var(--red)">red = deleted</span>.</p>{body_lc}</div>')
        elif len(versions) == 1:
            lastchange_html = ('<div class="panel"><h2>Changes in last backup</h2>'
                               '<p class="muted">Only one saved copy so far \u2014 a comparison '
                               'appears once the config changes and a second copy is stored.</p></div>')
        netflow_panel = self._netflow_section(dev) if "network" in _dt else ""
        if "network" in _dt and hasattr(m, "l3_topology"):
            from .web_evidence import route_learning_panel
            meta += route_learning_panel(self, sess, device=name)
        monitoring_trends = ""
        if dev.get("snmp_version") and _dt.intersection({"network", "system"}):
            from .web_evidence import vendor_measurements_overview
            monitoring_trends = vendor_measurements_overview(self, name)
        self._viewing_sess = sess  # per-request handler; panels keep their one-argument form
        portmon_panel = self._portmon_section(dev) if "system" in _dt else ""
        appmon_panel = self._appmon_section(dev) if "application" in _dt else ""
        ping_panel = self._ping_panel(dev,sess)+self._services_panel(name)
        monitoring_trends = self._ping_panel(dev,sess,compact=True) + self._services_panel(name,compact=True) + monitoring_trends
        if managed and getattr(m.db,"dialect",None)=="sqlite":
            receipt_overflow=m.db.conn.execute("SELECT omitted FROM monitor_receipt_overflow WHERE id=1").fetchone()
            if receipt_overflow:
                monitoring_trends += (f'<div class="panel"><h2>Compact replay detail capacity exceeded</h2><p class="warn">Controller-wide omitted compact receipts: {int(receipt_overflow["omitted"])}. Latest exact identities retained; superseded omitted identities refuse stale replay. Not an availability observation.</p></div>')
        config_tab = ""
        if managed:
            config_tab = (drift_html + diff_picker
                          + f'<div class="panel"><h2>Current configuration</h2>{cfg_html}</div>' + lastchange_html
                          + f'<div class="panel"><h2>Config backups \u00b7 {len(versions)} saved</h2>'
                            f'<p class="muted">Each snapshot is a saved copy of the running config. '
                            f'The weekly backup keeps the newest {self.manager.settings.get("backup_keep",5)} per device.</p>'
                            f'<table><tr><th>Snapshot</th><th>SHA-256</th><th></th></tr>{vrows}</table></div>')
        addresses = (self._arp_section(dev) + self._mac_port_section(dev)) if "network" in _dt else ""
        inner = render_tabs([
            ("overview", "Overview", monitoring_trends + meta + (run_panel if managed else "")),
            ("config", "Configuration", config_tab),
            ("snmp", "SNMP", snmp_panel if managed else ""),
            ("traffic", "Traffic", netflow_panel),
            ("monitoring", "Monitoring", ping_panel + portmon_panel + appmon_panel),
            ("addresses", "ARP / MAC", addresses),
        ], "device-tabs")
        daily_link = "/device-history?" + urllib.parse.urlencode({"name": name})
        inner = self._device_tools(dev, sess) + f'<p><a href="{html.escape(daily_link, quote=True)}">Daily history · days 8–30</a></p>' + inner
        if workspaces.enabled(m.settings,'alerts'):
            url='/notification-pause?'+urllib.parse.urlencode({'scope':'device','target':name})
            inner=f'<p><a href="{html.escape(url,quote=True)}">Notification-only pause</a></p>'+inner
        self._send(self._page(f"Device \u00b7 {name}", inner, sess), reveal_status,
                   headers=reveal_headers)

    def _secret_datalist(self, list_id):
        """A <datalist> of vault secret names when the vault is unlocked."""
        try:
            names = list(self.manager.vault.list_secrets().keys()) if self.manager.vault_ready() else []
        except Exception:
            names = []
        opts = "".join(f'<option value="{html.escape(n)}">' for n in names)
        return f'<datalist id="{list_id}">{opts}</datalist>'

    def _secret_select(self, field_id, name, current, none_label="\u2014 none \u2014"):
        """A <select> of saved vault secret names (like the SNMP-version dropdown).
        Preserves the currently-saved value as an option even if the vault is
        locked, so editing never silently drops a reference."""
        try:
            names = sorted(self.manager.vault.list_secrets().keys()) if self.manager.vault_ready() else []
        except Exception:
            names = []
        cur = (current or "").strip()
        if cur and cur not in names:
            names = [cur] + names
        opts = [f'<option value="">{html.escape(none_label)}</option>']
        for n in names:
            sel = " selected" if n == cur else ""
            opts.append(f'<option value="{html.escape(n)}"{sel}>{html.escape(n)}</option>')
        idattr = f' id="{field_id}"' if field_id else ""
        return f'<select{idattr} name="{name}">{"".join(opts)}</select>'

    def _do_device_save(self, form, sess):
        from .web_forms import save_device
        return save_device(self, form, sess)

    def _do_device_delete(self, form, sess):
        if not _can(sess["role"], "manage_devices"):
            return self._dashboard(sess, flash="Not permitted.")
        name = (form.get("name") or [""])[0]
        self.manager.inv.delete(name)
        self.manager.db.audit(sess["username"], "device_delete", name, "")
        return self._dashboard(sess, flash=f"Device '{name}' deleted.")

    def _do_device_run(self, form, sess):
        if not _can(sess["role"], "execute"):
            return self._device_page({"name": [(form.get("name") or [""])[0]]}, sess)
        name = (form.get("name") or [""])[0]
        cmd = (form.get("command") or [""])[0].strip()
        if not self.manager.vault_ready():
            return self._dashboard(sess, flash="Vault locked \u2014 unlock to run commands.")
        try:
            out = self.manager.run(name, cmd)
        except Exception as e:
            out = f"{type(e).__name__}: {e}"
        self.manager.db.audit(sess["username"], "device_run", name, cmd)
        body = (f'<div class="panel"><h2>{html.escape(name)} \u2014 <code>{html.escape(cmd)}</code></h2>'
                f'<pre>{html.escape(out)}</pre>'
                f'<a class="btn ghost" href="/device?name={_q(name)}">Back to device</a></div>')
        self._send(self._page(f"Run \u00b7 {name}", body, sess))

    def _vault_page(self, q, sess):
        next_path = html.escape(safe_next_path((q.get("next") or [""])[0]) or "/vault")
        if not _can(sess["role"], "manage_devices"):
            return self._send(self._page("Vault", '<div class="err">Not permitted.</div>', sess), 403)
        m = self.manager
        if not m.vault.exists():
            body = (f'<div class="panel"><h2>Create the credential vault</h2>'
                    f'<p class="muted">The vault encrypts device credentials. '
                    f'Choose a master password \u2014 it is never stored '
                    f'and cannot be recovered.</p>'
                    f'<form method=post action="/vault-create" class="row">{self._csrf_field()}'
                    f'<input type=password name=master placeholder="Master password">'
                    f'<div style="flex:0"><button>Create vault</button></div></form></div>')
            return self._send(self._page("Vault", body, sess))
        if not m.vault_ready():
            body = (f'<div class="panel"><h2>Vault locked</h2>'
                    f'<p class="muted">Unlock to view and manage credentials.</p>'
                    f'<form method=post action="/unlock-vault" class="row">{self._csrf_field()}'
                    f'<input type=hidden name=next value="{next_path}">'
                    f'<input type=password name=master placeholder="Vault master password">'
                    f'<div style="flex:0"><button>Unlock</button></div></form></div>')
            return self._send(self._page("Vault", body, sess))

        edit = (q.get("edit") or [""])[0]
        secrets_map = m.vault.list_secrets()
        rows = ""
        for nm, present in sorted(secrets_map.items()):
            fields = ", ".join(present)
            rows += (f'<tr><td><b>{html.escape(nm)}</b></td>'
                     f'<td class=muted>{html.escape(fields)}</td>'
                     f'<td class=right><a href="/vault?edit={_q(nm)}">edit</a> \u00b7 '
                     f'<form method=post action="/vault-secret-delete" style="display:inline" '
                     f'data-confirm="Delete this vault secret?">'
                     f'{self._csrf_field()}<input type=hidden name=name value="{html.escape(nm)}">'
                     f'<button class=ghost style="padding:2px 8px">delete</button></form></td></tr>')
        listing = (f'<div class="panel"><h2>Stored secrets</h2>'
                   f'<p class="muted">Values are never displayed \u2014 only which fields are set. '
                   f'Re-enter a field to change it; leave blank to keep it.</p>'
                   f'<table><tr><th>Name</th><th>Fields present</th><th></th></tr>'
                   f'{rows or "<tr><td colspan=3 class=muted>none yet</td></tr>"}</table></div>')

        listing+='<p><a href="/vault?route_history=1">VRF mapping configuration history</a></p>'
        if (q.get('route_history') or [''])[0]=='1':
            from datetime import datetime, timezone
            try:
                cursor=(q.get('before_revision') or [''])[0]
                if cursor and (not cursor.isascii() or not cursor.isdecimal() or len(cursor)>19):
                    raise ValueError('Invalid cursor')
                page=m.vault.route_context_history(before=int(cursor) if cursor else None)
                listing+='<div class="panel"><h2>VRF mapping configuration history</h2><p>Encrypted Vault save/delete checkpoints; no pre-upgrade history, no credential values. Older writers and simultaneous Vault edits are not covered. Separate from device route admission.</p>'
                listing+=f'<p>Evicted events: {page["evicted"]}</p><table><tr><th>Revision / UTC time</th><th>Secret reference</th><th>Before</th><th>After</th></tr>'
                def mapping_text(mapping):
                    return html.escape(mapping['state']+': '+', '.join(x['context_name']+' / '+x['vrf_label'] for x in mapping['scopes']))
                for event in page['events']:
                    ts=datetime.fromtimestamp(event['recorded_at'],timezone.utc).isoformat(timespec='seconds')
                    listing+=f'<tr><td>{event["revision"]} / {html.escape(ts)}</td><td>{html.escape(event["secret"])}</td><td>{mapping_text(event["before"])}</td><td>{mapping_text(event["after"])}</td></tr>'
                listing+='</table>'
                if page['next_before'] is not None:
                    listing+=f'<a href="/vault?route_history=1&amp;before_revision={page["next_before"]}">Older checkpoints</a>'
                listing+='</div>'
            except (ValueError,RuntimeError,OSError,OverflowError):
                listing+='<p>VRF configuration history unavailable or invalid cursor.</p>'

        ev = m.vault.list_secrets().get(edit, []) if edit else None
        title = f"Edit secret \u00b7 {edit}" if edit else "New secret"
        nm_field = (f'<input name=name value="{html.escape(edit)}" readonly>' if edit
                    else '<input name=name placeholder="e.g. core-creds">')
        has = (lambda f: (" \u2713 set" if ev and f in ev else "")) if edit else (lambda f: "")
        from .site_route_evidence import route_context_limit
        context_limit=route_context_limit()
        form = f"""<div class="panel"><h2>{html.escape(title)}</h2>
<form method=post action="/vault-secret-save">{self._csrf_field()}
<label>Secret name</label>{nm_field}
<h2 style="margin-top:14px">SSH</h2>
<div class="row">
  <div><label>Username</label><input name=username placeholder="admin"></div>
  <div><label>Password{has('password')}</label><input type=password name=password></div>
  <div><label>Enable password{has('enable_password')}</label><input type=password name=enable_password></div>
</div>
<div class="row">
  <div><label>Private key path{has('key_path')}</label><input name=key_path placeholder="/opt/netconfig/keys/id_ed25519"></div>
  <div><label>Key passphrase{has('key_passphrase')}</label><input type=password name=key_passphrase></div>
</div>
<h2 style="margin-top:14px">HTTPS notification integration (optional)</h2>
<p class=muted>Dedicated notification-webhook-ALIAS, admin only. Exact OS-approved destination; URL never displayed.</p>
<label>Webhook URL{has('notification_url')}</label><input type=password name=notification_url autocomplete=new-password maxlength=4096>
<h2 style="margin-top:14px">Cloud monitoring (optional)</h2>
<p class=muted>Dedicated cloud-monitor-ALIAS entry; supply exact approved cloud profile and its new application or temporary AWS credential JSON together. Values are never displayed.</p>
<label>Cloud profile{has('cloud_profile')}</label><input name=cloud_profile autocomplete=off maxlength=512>
<label>Cloud credential{has('cloud_credential')}</label><input type=password name=cloud_credential autocomplete=new-password maxlength=12000>
<h2 style="margin-top:14px">SNMP (optional)</h2>
<div class="row">
  <div><label>SNMPv3 username{has('snmp_user')}</label><input name=snmp_user placeholder="snmp-admin"></div>
  <div><label>v2c community{has('community')}</label><input type=password name=community></div>
  <div><label>SNMP port</label><input name=snmp_port placeholder="161"></div>
</div>
<div class="row">
  <div><label>v3 auth proto</label><select name=snmp_auth_proto>
    <option value="">\u2014</option><option value=sha>SHA-1</option><option value=sha224>SHA-224</option>
    <option value=sha256>SHA-256</option><option value=sha384>SHA-384</option>
    <option value=sha512>SHA-512</option><option value=md5>MD5</option></select></div>
  <div><label>v3 auth pass{has('snmp_auth_pass')}</label><input type=password name=snmp_auth_pass></div>
  <div><label>v3 priv proto</label><select name=snmp_priv_proto>
    <option value="">\u2014</option><option value=aes>AES-128</option>
    <option value=aes192>AES-192</option><option value=aes256>AES-256</option>
    <option value=aes192c>AES-192-C (Cisco/Reeder)</option><option value=aes256c>AES-256-C (Cisco/Reeder)</option></select></div>
  <div><label>v3 priv pass{has('snmp_priv_pass')}</label><input type=password name=snmp_priv_pass></div>
</div>
<div class="row">
  <div><label>Site route SNMPv3 context{has('snmp_route_context')}</label><input name=snmp_route_context maxlength=32 autocomplete=off></div>
  <div><label>Site route VRF label (operator mapping){has('snmp_route_vrf')}</label><input name=snmp_route_vrf maxlength=64 autocomplete=off></div>
</div>
<label>Multiple route contexts (JSON array, max {context_limit}){has('snmp_route_contexts')}</label><textarea name=snmp_route_contexts rows=3 maxlength={context_limit*256} placeholder='[{{"context_name":"ctx-blue","vrf_label":"BLUE"}}]'></textarea>
<p class=muted>Set either the single mapping or the complete JSON list; blank retains the existing mapping.</p>
<p class=muted>Optional named route evidence only, with authenticated SNMPv3. Does not change other SNMP checks. Leave both blank to retain the mapping.</p>
<label><input type=checkbox name=clear_snmp_route_scope value=1> Remove route context mapping</label>
<button>{"Save changes" if edit else "Create secret"}</button>
{'<a class="btn ghost" href="/vault" style="margin-left:8px">Cancel</a>' if edit else ''}
</form></div>"""
        self._send(self._page("Vault", listing + form, sess))

    def _do_vault_create(self, form, sess):
        if not _can(sess["role"], "unlock_vault"):
            return self._vault_page({}, sess)
        pw = (form.get("master") or [""])[0]
        if not pw:
            return self._vault_page({}, sess)
        if not self.manager.vault.exists():
            self.manager.vault.create(pw)
            self.manager.unlock_vault(pw)
            self.manager.db.audit(sess["username"], "vault_create", "", "")
        return self._redirect("/vault")

    def _do_vault_secret_save(self, form, sess):
        if not _can(sess["role"], "manage_devices"):
            return self._vault_page({}, sess)
        if not self.manager.vault_ready():
            return self._dashboard(sess, flash="Vault locked.")
        def g(k):
            return (form.get(k) or [""])[0].strip()
        name = g("name")
        if not name:
            return self._redirect("/vault")
        # Build a patch; merge under the Vault lock after validation.
        fields = {}
        clear = set()
        for k in ("username", "password", "enable_password", "key_path",
                  "key_passphrase", "community", "snmp_user", "snmp_auth_proto",
                  "snmp_auth_pass", "snmp_priv_proto", "snmp_priv_pass", "snmp_port"):
            val = g(k)
            if val:
                fields[k] = val
        if name.startswith("notification-webhook-") or g("notification_url"):
            try:
                if sess["role"]!="admin" or not name.startswith("notification-webhook-") or fields or any(g(k) for k in ("cloud_profile","cloud_credential","clear_snmp_route_scope","snmp_route_context","snmp_route_vrf","snmp_route_contexts")):
                    raise ValueError
                self.manager.vault.set_notification_endpoint(name[len("notification-webhook-"):],g("notification_url"))
            except (ValueError,TypeError,KeyError,RecursionError,RuntimeError,OSError):
                return self._send("Notification credential refused",403,"text/plain")
            self.manager.db.audit(sess["username"],"vault_secret_save",name,"notification_url")
            return self._redirect("/vault")
        if name.startswith("cloud-monitor-") or g("cloud_profile") or g("cloud_credential"):
            try:
                if sess["role"]!="admin" or fields or any(g(k) for k in ("clear_snmp_route_scope","snmp_route_context","snmp_route_vrf","snmp_route_contexts")):
                    raise ValueError
                self.manager.vault.set_cloud_monitor_credential(name,g("cloud_profile"),g("cloud_credential"))
            except (ValueError,TypeError,KeyError,RecursionError,RuntimeError,OSError):
                return self._dashboard(sess,flash="Cloud credential refused; admin, exact approved profile and dedicated valid credential required.")
            self.manager.db.audit(sess["username"],"vault_secret_save",name,"cloud_profile, cloud_credential")
            return self._redirect("/vault")
        if g("clear_snmp_route_scope")=="1":
            if g("snmp_route_context") or g("snmp_route_vrf") or g("snmp_route_contexts"):
                return self._dashboard(sess,flash="Remove or set a route context mapping, not both.")
            clear.add("snmp_route_context")
            clear.add("snmp_route_vrf")
            clear.add("snmp_route_contexts")
        elif g("snmp_route_contexts"):
            from .site_route_evidence import configured_scopes, route_context_limit
            context_limit=route_context_limit()
            try:
                if len(g("snmp_route_contexts"))>context_limit*256 or g("snmp_route_context") or g("snmp_route_vrf"):
                    raise ValueError("Ambiguous route mapping")
                scopes=configured_scopes({"snmp_route_contexts":json.loads(g("snmp_route_contexts"))},limit=context_limit)
            except (ValueError,TypeError):
                return self._dashboard(sess,flash=f"Enter a valid JSON list of unique route context and VRF mappings (max {context_limit}).")
            clear.add("snmp_route_context")
            clear.add("snmp_route_vrf")
            fields["snmp_route_contexts"]=scopes
        elif g("snmp_route_context") or g("snmp_route_vrf"):
            from .site_route_evidence import mapped_scope
            try:
                mapped_scope(g("snmp_route_context"),g("snmp_route_vrf"))
            except ValueError:
                return self._dashboard(sess,flash="Enter both a valid SNMPv3 context and VRF label.")
            clear.add("snmp_route_contexts")
            fields.update(snmp_route_context=g("snmp_route_context"),snmp_route_vrf=g("snmp_route_vrf"))
        saved_fields = self.manager.vault.merge_secret(name, fields, clear=clear)
        self.manager.db.audit(sess["username"], "vault_secret_save", name,
                              ", ".join(saved_fields))
        return self._redirect("/vault")

    def _do_vault_secret_delete(self, form, sess):
        if not _can(sess["role"], "manage_devices"):
            return self._vault_page({}, sess)
        if not self.manager.vault_ready():
            return self._dashboard(sess, flash="Vault locked.")
        name = (form.get("name") or [""])[0]
        if name.startswith(("cloud-monitor-","notification-webhook-")) and sess["role"]!="admin":
            return self._send("Cloud credential administration requires admin",403,"text/plain")
        self.manager.vault.delete_secret(name)
        self.manager.db.audit(sess["username"], "vault_secret_delete", name, "")
        return self._redirect("/vault")

    def _settings_page_v2(self, sess, q=None, flash=None, draft=None, status=200):
        if not _can(sess["role"], "settings"):
            return self._send(self._page("Settings", '<div class="err">Admin only.</div>', sess), 403)
        q = q or {}
        section = (q.get("section") or ["general"])[0]
        sections = (("general", "General & SSH"), ("features", "Optional workspaces"),
                    ("snmp", "SNMP polling"),
                    ("netflow", "NetFlow"), ("monitoring", "Monitoring"),
                    ("integrations", "Integrations"), ("email", "Email & OAuth"),
                    ("db", "Database"), ("evidence", "Evidence signing"))
        if section == "integrations" and not workspaces.enabled(self.manager.settings, "security_intake"):
            return self._workspace_off("security_intake", sess)
        if section != "integrations" and section not in dict(sections):
            section = "general"
        if not workspaces.visible(self.manager, "security_intake"):
            sections = tuple(pair for pair in sections if pair[0] != "integrations")
        s = dict(self.manager.settings)
        if draft:
            from .web_forms import SECRET_FIELDS
            s.update({k: values[0] for k, values in draft.items()
                      if k in s and k not in SECRET_FIELDS and values})
            for k in ("record_sessions", "scrub_sessions", "netflow_enabled", "netflow_resolve_names", "netflow_history_enabled", "syslog_enabled", "snmp_trap_enabled", "snmp_trap_targeted_repoll", "operational_notifications_enabled", "smtp_enabled", "smtp_starttls", "o365_enabled"):
                if section in {"general", "features", "netflow", "monitoring", "email"}:
                    s[k] = bool(draft.get(k))

        def field(key, label, hint=""):
            return (f'<div><label>{html.escape(label)}</label>'
                    f'<input name="{key}" value="{html.escape(str(s.get(key,"")))}">'
                    f'{f"<div class=muted>{hint}</div>" if hint else ""}</div>')

        menu = "".join(
            f'<a href="/settings?section={key}" class="{"active" if key == section else ""}">'
            f'{html.escape(label)}</a>' for key, label in sections)
        form = (f'<form method=post action="/settings-save" data-unsaved-initial="{1 if draft is not None else 0}">{self._csrf_field()}'
                f'<input type=hidden name=section value="{html.escape(section)}">')
        hostkey = "".join(
            f'<option value="{v}"{" selected" if s.get("host_key_policy")==v else ""}>{v}</option>'
            for v in ("accept-new", "yes", "no"))

        if section == "general":
            content = f"""<div class="panel"><h2>General &amp; SSH</h2>
<p class="muted">Console, archive and SSH execution defaults. Bind and port changes apply after restart.</p>
{form}<div class="row">{field("web_bind","Console bind address","127.0.0.1 recommended; front with WAF for TLS")}
{field("web_port","Console port")}</div>
<div class="row">{field("keep_versions","Config copies to keep (manual collects)")}
{field("backup_keep","Config copies to keep (weekly backup)")}</div>
<div class="row">{field("connect_timeout","SSH connect timeout (s)")}
{field("command_timeout","SSH command timeout (s)")}{field("bulk_workers","Bulk concurrent workers")}</div>
<div class="row"><div><label>Host key policy</label><select name=host_key_policy>{hostkey}</select>
<div class=muted>accept-new trusts new hosts once, then pins</div></div>
<div><label>Session recording</label>
<label style="color:var(--text);font-weight:400"><input type=checkbox name=record_sessions value=1 style="width:auto" {"checked" if s.get("record_sessions") else ""}> record transcripts</label>
<label style="color:var(--text);font-weight:400"><input type=checkbox name=scrub_sessions value=1 style="width:auto" {"checked" if s.get("scrub_sessions") else ""}> mask passwords and secrets in session recordings</label></div></div>
<button>Save general settings</button></form></div>"""
        elif section == "features":
            fields = []
            for area, label in workspaces.LABELS.items():
                current = workspaces.mode(s, area)
                options = "".join(f'<option value="{choice}"{" selected" if current == choice else ""}>'
                                  f'{choice.title()}</option>' for choice in workspaces.MODES)
                fields.append(f'<label for="workspace_{area}">{label}</label>'
                              f'<select id="workspace_{area}" name="workspace_{area}">{options}</select>')
            options = []
            links = {"icmp_checks": "/?view=devices", "device_templates": "/device-templates", "site_collectors": "/sites", "site_snmp": "/sites",
                     "high_availability": "/ha-management", "policy_inheritance": "/groups", "discovery_enrollment": "/discovery", "availability_reports": "/sensor-channels", "ipam": "/ipam"}
            descriptions={
                "icmp_checks":"ICMP reachability, delay and packet loss. Enable Ping on each device’s Monitoring tab; unassigned checks run here and assigned checks run on their site collector when Site collectors is also on.",
                "availability_reports":"Estimated availability and coverage from linked retained central samples. Unknown is not credited as Up; seven-day detail and thirty-calendar-day estimated summaries.",
                "device_templates":"Create new devices from reviewed setup snapshots; existing devices do not inherit changes.",
                "policy_inheritance":"Explicit nested group/device central service cadence. Does not alter Site, Ping, credentials or global off.",
                "discovery_enrollment":"Review exact literal IPv4 scope and exclusions before a bounded manual Ping discovery; requires ICMP Ping enabled. No automatic enrollment.",
                "site_collectors":"Read-only remote TCP/UDP and HTTP/TLS checks, plus ICMP Ping when ICMP Ping is also enabled. Assigned checks pause when this feature is off.",
                "site_snmp":"Opt-in site SNMP v2c/v3 collection with explicit assigned Vault credentials and HTTPS. Requires Site collectors. PostgreSQL source support requires uniform controller versions and the designated primary Vault authority; native qualification is deferred. Source candidate; not qualified for production.",
                "high_availability":"Requires PostgreSQL Core and verified shared storage. Turning this on pauses scheduled work until ready; restart participating Web services.",
                "ipam":"Local subnet and IP address records, reservations and conflict review for administrators. SQLite only; not qualified for PostgreSQL or HA."
            }
            for feature, label in optional_features.LABELS.items():
                active = optional_features.enabled(self.manager, feature)
                options.append(f'<label><input type=checkbox name="optional_{feature}" value=1 '
                               f'{"checked" if active else ""}> {html.escape(label)}</label>'
                               + f'<p class="muted">{html.escape(descriptions[feature])}</p>'
                               + (f'<a href="{links[feature]}">Manage {html.escape(label.lower())}</a>' if active else ""))
            content = f"""<div class="panel"><h2>Optional workspaces</h2>
<p class="muted">On shows the workspace. Hidden keeps it running and shows it in navigation when action is needed. Off stops workspace operations while keeping saved records.</p>
{form}
{"".join(fields)}
<h3>Additional features</h3><p class=muted>These features start off. Off prevents new work and keeps saved settings.</p>
{"".join(options)}
<button>Save feature settings</button></form></div>"""
        elif section == "snmp":
            content = f"""<div class="panel"><h2>SNMP polling</h2>
<p class="muted">Defaults for device polling and live interface history.</p>
{form}<div class="row">{field("snmp_timeout","SNMP timeout (s)")}{field("snmp_port","Default SNMP port")}</div>
<div class="row">{field("snmp_poll_interval","Background poll interval (s)","0 = off; restart the console after changing this value")}
{field("snmp_history_seconds","Live-graph history window (s)")}
{field("network_intelligence_max_age_seconds","Mark endpoint data outdated after (s)","older FDB/neighbor observations are marked stale")}</div>
<button>Save SNMP settings</button></form></div>"""
        elif section == "netflow":
            content = f"""<div class="panel"><h2>NetFlow</h2>
<p class="muted">UDP flow collector settings. Changes apply after console restart.</p>
{form}<div class="row"><div><label>NetFlow collector</label>
<label style="color:var(--text);font-weight:400"><input type=checkbox name=netflow_enabled value=1 style="width:auto" {"checked" if s.get("netflow_enabled") else ""}> receive NetFlow</label>
<div class=muted>UDP listener for flow exports from network devices</div></div>
{field("netflow_port","NetFlow UDP port","default 2055")}{field("netflow_max_flows","Recent flows kept per device","memory fallback only; default 10000")}</div>
<label><input type=checkbox name=netflow_history_enabled value=1 {"checked" if s.get("netflow_history_enabled", True) else ""}> Save 7-day flow detail and daily totals through 30 days</label>
<p class=muted>Uses the History PostgreSQL connection and vault password from <a href="/settings?section=db">Database settings</a>, in a separate flow table. Independent of interface-history retention. Starts saving new records after restart; previously discarded flows cannot be recovered. Traffic pages show database failures and incomplete results.</p>
<label style="color:var(--text);font-weight:400"><input type=checkbox name=netflow_resolve_names value=1 style="width:auto" {"checked" if s.get("netflow_resolve_names") else ""}> Look up host names (reverse DNS)</label>
<div class=muted>Names are looked up in the background using this server's DNS resolver and cached; pages never wait for DNS.</div>
<button>Save NetFlow settings</button></form></div>"""
            content += self._netflow_setup()
            from .web_ipfix import settings_panel
            content += settings_panel(self)
            history = getattr(getattr(self, "netflow", None), "history", None)
            if history is not None:
                from .web_traffic import history_notice
                st = history.status()
                content += ('<details><summary>Saving details</summary>' +
                            history_notice({"source": "postgres" if st.get("last_write_ts") else "memory",
                                            "status": st}) + '</details>')
        elif section == "monitoring":
            content = f"""<div class="panel"><h2>Monitoring &amp; alerts</h2>
<p class="muted">Background port, HTTP and TLS monitoring schedule and retention.</p>
{form}<div class="row">{field("monitor_poll_interval","Monitor poll interval (s)","0 = off; e.g. 60 enables background polling")}
<div><label>Monitoring history retention</label><input name=monitor_history_days value=7 readonly></div></div>
<div class="row">{field("monitor_workers","Simultaneous checks","1–32; slow targets cannot hold every other check")}
{field("monitor_check_deadline","Maximum check duration (s)","5–120; an unfinished check becomes Unknown")}</div>
{self._monitor_schedule_panel()}
<h3>Event-driven collection &amp; digest</h3>
<div class="row"><div><label>Syslog change receiver</label><label style="color:var(--text);font-weight:400"><input type=checkbox name=syslog_enabled value=1 style="width:auto" {"checked" if s.get("syslog_enabled") else ""}> enabled (restart required)</label></div>
{field("syslog_port","Syslog UDP port","default 5514; forward udp/514 if required")}{field("syslog_queue_size","Maximum queued Syslog messages")}{field("syslog_debounce_seconds","Minimum time between change collections (s)")}</div>
<h3>SNMP traps &amp; operational events</h3>
<div class="row"><div><label>SNMP trap receiver</label><label style="color:var(--text);font-weight:400"><input type=checkbox name=snmp_trap_enabled value=1 style="width:auto" {"checked" if s.get("snmp_trap_enabled") else ""}> enabled (restart required)</label></div>
{field("snmp_trap_port","Trap UDP port","default 5162; forward udp/162 if required")}{field("snmp_trap_queue_size","Maximum queued SNMP traps")}{field("operational_event_dedup_seconds","Ignore repeated events within (s)")}</div>
<div class="row">{field("operational_suppression_ttl_seconds","Related-alert suppression duration (s)")}{field("snmp_trap_repoll_debounce_seconds","Minimum time between trap-triggered polls (s)")}<div><label>Targeted re-poll</label><label style="color:var(--text);font-weight:400"><input type=checkbox name=snmp_trap_targeted_repoll value=1 style="width:auto" {"checked" if s.get("snmp_trap_targeted_repoll", True) else ""}> poll matched managed device after accepted trap</label></div></div>
<div class="row">{field("interface_flap_window_seconds","Flap summary window (s)","0 = off; 60–3600")}{field("interface_flap_min_transitions","Flap transition count","2–64")}{field("interface_flap_notification_delay_seconds","Link notification quiet period (s)","0 = immediate; max 300; unsent recovered cycles only")}</div>
<div class="row">{field("digest_interval","Compliance/drift digest interval (s)","0 = off; 86400 = daily; uses configured email")}</div>
<h3>Alerts & scheduled reports</h3>
<div class="row">{field("operational_alert_min_severity","Alert minimum severity","INFO / NOTICE / WARNING / MINOR / MAJOR / CRITICAL")}{field("operational_lifecycle_interval","Alert and report check interval (s)","0 = off; processes report schedules and notification retries")}</div>
<h3>Streaming monitoring</h3>
<div class="row">{field("telemetry_scheduler_interval","Streaming collection check interval (s)","0 = off; checks when gNMI monitoring sessions are due")}</div>
<div class="row">{field("operational_notification_max_attempts","Notification max attempts")}{field("operational_notification_backoff_base_seconds","Initial retry delay (s)")}{field("operational_notification_backoff_max_seconds","Maximum retry delay (s)")}</div>
<label style="color:var(--text);font-weight:400"><input type=checkbox name=operational_notifications_enabled value=1 style="width:auto" {"checked" if s.get("operational_notifications_enabled") else ""}> enable email notifications for alerts and scheduled reports</label>
<h3>Diagnostic retention</h3>
<p class="muted">Automatic cleanup is off unless enabled. Export history is kept after archive files expire; traces linked to incidents are never removed automatically.</p>
<div class="row">{field("diagnostic_maintenance_interval","Maintenance interval (s)","0 = off; minimum 60 when enabled")}{field("debug_bundle_keep","Support bundles to keep","newest N; minimum 1")}</div>
<div class="row">{field("case_export_retention_days","Case archive retention (days)","0 = keep archive files indefinitely; export history is always kept")}{field("protocol_trace_retention_days","Unlinked trace retention (days)","0 = retain; incident-linked traces excluded")}</div>
<button>Save monitoring settings</button></form></div>"""
        elif section == "monitoring":
            s["syslog_enabled"] = bool(form.get("syslog_enabled"))
        elif section == "integrations":
            issued_token = str((q.get("_issued_token") or [""])[0] or "")
            content = self._integration_settings_content(sess, issued_token=issued_token)
        elif section == "email":
            from . import mailer as _mailer
            from . import oauth as _oauth
            smtp_pw_set = o365_secret_set = False
            if self.manager.vault_ready():
                try:
                    smtp_pw_set = bool(self.manager.vault.get_secret(_mailer.SMTP_SECRET).get("password"))
                except Exception:
                    pass
                try:
                    o365_secret_set = bool(self.manager.vault.get_secret(_oauth.O365_SECRET).get("client_secret"))
                except Exception:
                    pass
            content = f"""<div class="panel"><h2>Email &amp; OAuth</h2>
<p class="muted">SMTP delivery and Microsoft 365 OAuth authentication for alert email.</p>
{form}<h3>SMTP</h3><div class="row"><div><label>Send alert email</label>
<label style="color:var(--text);font-weight:400"><input type=checkbox name=smtp_enabled value=1 style="width:auto" {"checked" if s.get("smtp_enabled") else ""}> enabled</label></div>
{field("smtp_host","SMTP host")}{field("smtp_port","SMTP port","587 STARTTLS / 25 relay")}
<div><label>STARTTLS</label><label style="color:var(--text);font-weight:400"><input type=checkbox name=smtp_starttls value=1 style="width:auto" {"checked" if s.get("smtp_starttls") else ""}> use STARTTLS</label></div></div>
<div class="row">{field("smtp_from","From address")}{field("smtp_to","To (comma-separated)")}
{field("smtp_user","SMTP username (optional)")}<div><label>SMTP password{" ✓ set" if smtp_pw_set else ""}</label>
<input type=password name=smtp_password placeholder="kept in vault; blank keeps current"></div></div>
<h3>Microsoft 365 OAuth (Entra ID)</h3><div class="row"><div><label>Use O365 OAuth for email</label>
<label style="color:var(--text);font-weight:400"><input type=checkbox name=o365_enabled value=1 style="width:auto" {"checked" if s.get("o365_enabled") else ""}> enabled</label></div>
{field("o365_tenant","Tenant ID","GUID or domain")}{field("o365_client_id","Client (application) ID")}
<div><label>Client secret{" ✓ set" if o365_secret_set else ""}</label><input type=password name=o365_client_secret placeholder="kept in vault; blank keeps current"></div></div>
<div class="row">{field("o365_authority","Authority")}{field("o365_scope","Scope","e.g. https://outlook.office365.com/.default")}</div>
<button>Save email settings</button>
<button formaction="/smtp-test" formmethod="post" class=ghost style="margin-left:8px">Send test email</button>
<button formaction="/oauth-test" formmethod="post" class=ghost style="margin-left:8px">Test O365 sign-in</button></form></div>"""

        elif section == "db":
            content = self._database_settings_content(s, form)
        elif section == "evidence":
            content = self._evidence_settings_content(sess)

        body = (f'<p class="muted" style="margin-bottom:14px">Stored in '
                f'<code>settings.json</code> in the data directory.</p><div class="settings-shell">'
                f'<aside class="settings-menu" aria-label="Settings sections">{menu}</aside>'
                f'<section class="settings-content">{content}</section></div>')
        self._send(self._page("Settings", body, sess, flash=flash), status)

    def _settings_page(self, sess, flash=None):
        if not _can(sess["role"], "settings"):
            return self._send(self._page("Settings", '<div class="err">Admin only.</div>', sess), 403)
        s = self.manager.settings
        from . import mailer as _mailer
        _smtp_pw_set = False
        _o365_secret_set = False
        try:
            if self.manager.vault_ready():
                _smtp_pw_set = bool(self.manager.vault.get_secret(_mailer.SMTP_SECRET).get("password"))
        except Exception:
            _smtp_pw_set = False
        try:
            from . import oauth as _oauth
            if self.manager.vault_ready():
                _o365_secret_set = bool(self.manager.vault.get_secret(_oauth.O365_SECRET).get("client_secret"))
        except Exception:
            _o365_secret_set = False
        def field(key, label, hint=""):
            return (f'<div><label>{html.escape(label)}</label>'
                    f'<input name="{key}" value="{html.escape(str(s.get(key,"")))}">'
                    f'{f"<div class=muted>{hint}</div>" if hint else ""}</div>')
        hostkey = "".join(
            f'<option value="{v}"{" selected" if s.get("host_key_policy")==v else ""}>{v}</option>'
            for v in ("accept-new", "yes", "no"))
        body = f"""<div class="panel"><h2>Settings</h2>
<p class="muted">Stored in <code>settings.json</code> in the data directory. Web
bind/port changes take effect on next console restart.</p>
<form method=post action="/settings-save">{self._csrf_field()}
<div class="row">{field("web_bind","Console bind address","127.0.0.1 recommended; front with WAF for TLS")}
{field("web_port","Console port")}</div>
<div class="row">{field("keep_versions","Config copies to keep (manual collects)")}
{field("backup_keep","Config copies to keep (weekly backup)","the weekly job keeps this many per device")}
{field("connect_timeout","SSH connect timeout (s)")}
{field("command_timeout","SSH command timeout (s)")}</div>
<div class="row">{field("bulk_workers","Bulk concurrent workers")}
{field("snmp_timeout","SNMP timeout (s)")}
{field("snmp_port","Default SNMP port")}</div>
<div class="row">{field("snmp_poll_interval","SNMP background poll interval (s)","0 = off; e.g. 15 enables live graphs")}
{field("snmp_history_seconds","Live-graph history window (s)")}</div>
<div class="row"><div><label>NetFlow collector</label>
<label style="color:var(--text);font-weight:400"><input type=checkbox name=netflow_enabled value=1 style="width:auto" {"checked" if s.get("netflow_enabled") else ""}> receive NetFlow (restart to apply)</label>
<div class=muted>UDP listener for flow exports from network devices</div></div>
{field("netflow_port","NetFlow UDP port","default 2055; change requires restart")}
{field("netflow_max_flows","Recent flows kept per device")}</div>
<h2 style="margin-top:18px">Monitoring &amp; alerts</h2>
<div class="row">{field("monitor_poll_interval","Monitor poll interval (s)","0 = off; e.g. 60 polls port/http/tls in the background")}
<div><label>Monitoring history retention</label><input name=monitor_history_days value=7 readonly></div></div>
<h2 style="margin-top:18px">SMTP (alert email)</h2>
<div class="row"><div><label>Send alert email</label>
<label style="color:var(--text);font-weight:400"><input type=checkbox name=smtp_enabled value=1 style="width:auto" {"checked" if s.get("smtp_enabled") else ""}> enabled</label></div>
{field("smtp_host","SMTP host")}
{field("smtp_port","SMTP port","587 STARTTLS / 25 relay")}
<div><label>STARTTLS</label>
<label style="color:var(--text);font-weight:400"><input type=checkbox name=smtp_starttls value=1 style="width:auto" {"checked" if s.get("smtp_starttls") else ""}> use STARTTLS</label></div></div>
<div class="row">{field("smtp_from","From address")}
{field("smtp_to","To (comma-separated)")}
{field("smtp_user","SMTP username (optional)")}
<div><label>SMTP password{" \u2713 set" if _smtp_pw_set else ""}</label><input type=password name=smtp_password placeholder="kept in vault; blank keeps current"></div></div>
<h2 style="margin-top:18px">Microsoft 365 OAuth (Entra ID)</h2>
<p class="muted">Modern auth for Office 365 email (replaces the SMTP password). Register an
app in Entra ID, grant it the mail permission, and enter its details below. When enabled,
alert email authenticates to <code>smtp.office365.com</code> with an OAuth token (XOAUTH2).
The client secret is stored in the vault.</p>
<div class="row"><div><label>Use O365 OAuth for email</label>
<label style="color:var(--text);font-weight:400"><input type=checkbox name=o365_enabled value=1 style="width:auto" {"checked" if s.get("o365_enabled") else ""}> enabled</label></div>
{field("o365_tenant","Tenant ID","GUID or domain")}
{field("o365_client_id","Client (application) ID")}
<div><label>Client secret{" \u2713 set" if _o365_secret_set else ""}</label><input type=password name=o365_client_secret placeholder="kept in vault; blank keeps current"></div></div>
<div class="row">{field("o365_authority","Authority")}
{field("o365_scope","Scope","e.g. https://outlook.office365.com/.default")}
<div style="align-self:end"><button formaction="/oauth-test" formmethod="post" class=ghost style="width:100%">Test O365 sign-in</button></div></div>
<div class="row"><div><label>Host key policy</label>
<select name=host_key_policy>{hostkey}</select>
<div class=muted>accept-new trusts new hosts once, then pins</div></div>
<div><label>Session recording</label>
<label style="color:var(--text);font-weight:400"><input type=checkbox name=record_sessions value=1 style="width:auto" {"checked" if s.get("record_sessions") else ""}> record transcripts</label>
<label style="color:var(--text);font-weight:400"><input type=checkbox name=scrub_sessions value=1 style="width:auto" {"checked" if s.get("scrub_sessions") else ""}> mask passwords and secrets in session recordings</label>
</div></div>
<button>Save settings</button>
<button formaction="/smtp-test" formmethod="post" class=ghost style="margin-left:8px">Send test email</button></form></div>"""
        self._send(self._page("Settings", body, sess, flash=flash))

    def _do_settings_save(self, form, sess):
        if not _can(sess["role"], "settings"):
            return self._settings_page(sess, flash="Admin only.")
        s = self.manager.settings
        def g(k):
            return (form.get(k) or [""])[0].strip()
        for k in ("web_bind", "host_key_policy"):
            if g(k):
                s[k] = g(k)
        for k in ("web_port", "keep_versions", "connect_timeout", "command_timeout",
                  "bulk_workers", "snmp_port", "snmp_poll_interval", "snmp_history_seconds",
                  "network_intelligence_max_age_seconds",
                  "backup_keep", "netflow_port", "netflow_max_flows",
                  "monitor_poll_interval", "monitor_history_days", "smtp_port"):
            if g(k):
                try:
                    s[k] = int(g(k))
                except ValueError:
                    pass
        for k in ("smtp_host", "smtp_user", "smtp_from", "smtp_to",
                  "o365_tenant", "o365_client_id", "o365_authority", "o365_scope"):
            s[k] = g(k)
        s["netflow_enabled"] = bool(form.get("netflow_enabled"))
        s["smtp_enabled"] = bool(form.get("smtp_enabled"))
        s["smtp_starttls"] = bool(form.get("smtp_starttls"))
        s["o365_enabled"] = bool(form.get("o365_enabled"))
        pw = (form.get("smtp_password") or [""])[0]
        if pw:
            from . import mailer as _mailer
            try:
                if self.manager.vault_ready():
                    self.manager.vault.set_secret(_mailer.SMTP_SECRET, password=pw)
            except Exception:
                pass
        osec = (form.get("o365_client_secret") or [""])[0]
        if osec:
            from . import oauth as _oauth
            try:
                if self.manager.vault_ready():
                    self.manager.vault.set_secret(_oauth.O365_SECRET, client_secret=osec)
            except Exception:
                pass
        if g("snmp_timeout"):
            try:
                s["snmp_timeout"] = float(g("snmp_timeout"))
            except ValueError:
                pass
        s["record_sessions"] = bool(form.get("record_sessions"))
        s["scrub_sessions"] = bool(form.get("scrub_sessions"))
        _config.save_settings(self.manager.paths, s)
        self.manager.db.audit(sess["username"], "settings_save", "", "")
        return self._settings_page(sess, flash="Settings saved.")

    def _do_settings_save_v2(self, form, sess):
        if not _can(sess["role"], "settings"):
            return self._settings_page_v2(sess, flash="Admin only.")
        from .web_forms import numeric_value, safe_draft, commit_settings
        s = dict(self.manager.settings)
        def g(k):
            return (form.get(k) or [""])[0].strip()
        section = g("section") or "general"
        if section == "evidence":
            return self._save_evidence_settings(form, sess)
        if section == "ipfix":
            from .web_ipfix import save_policy
            return save_policy(self, form, sess)
        valid_sections = {"general", "features", "snmp", "netflow", "monitoring", "email", "db"}
        if section not in valid_sections:
            section = "general"

        if section == "db":
            return self._save_database_settings(form, sess, g)
        def invalid(message):
            return self._settings_page_v2(sess, q={"section": [section]},
                                          flash=message, draft=safe_draft(form), status=400)

        string_keys = {
            "general": ("web_bind", "host_key_policy"),
            "email": ("smtp_host", "smtp_user", "smtp_from", "smtp_to",
                      "o365_tenant", "o365_client_id", "o365_authority", "o365_scope"),
        }.get(section, ())
        for key in string_keys:
            value = g(key)
            if value or section == "email":
                s[key] = value

        int_keys = {
            "general": ("web_port", "keep_versions", "backup_keep", "connect_timeout",
                        "command_timeout", "bulk_workers"),
            "snmp": ("snmp_port", "snmp_poll_interval", "snmp_history_seconds", "network_intelligence_max_age_seconds"),
            "netflow": ("netflow_port", "netflow_max_flows"),
            "monitoring": ("monitor_poll_interval", "monitor_workers", "monitor_check_deadline", "monitor_history_days", "syslog_port", "syslog_queue_size", "syslog_debounce_seconds", "snmp_trap_port", "snmp_trap_queue_size", "snmp_trap_repoll_debounce_seconds", "operational_event_dedup_seconds", "operational_suppression_ttl_seconds", "interface_flap_window_seconds", "interface_flap_min_transitions", "interface_flap_notification_delay_seconds", "operational_lifecycle_interval", "operational_notification_max_attempts", "operational_notification_backoff_base_seconds", "operational_notification_backoff_max_seconds", "digest_interval", "telemetry_scheduler_interval", "diagnostic_maintenance_interval", "debug_bundle_keep", "case_export_retention_days", "protocol_trace_retention_days"),
            "email": ("smtp_port",),
        }.get(section, ())
        for key in int_keys:
            if g(key):
                try:
                    s[key] = numeric_value(key, g(key))
                except ValueError as exc:
                    return invalid(f"Settings not saved. {exc}")

        if section == "snmp" and g("snmp_timeout"):
            try:
                s["snmp_timeout"] = numeric_value("snmp_timeout", g("snmp_timeout"))
            except ValueError as exc:
                return invalid(f"Settings not saved. {exc}")
        elif section == "general":
            s["record_sessions"] = bool(form.get("record_sessions"))
            s["scrub_sessions"] = bool(form.get("scrub_sessions"))
        elif section == "features":
            for feature in optional_features.LABELS:
                s["optional_" + feature] = bool(form.get("optional_" + feature))
            selected = {area: g(f"workspace_{area}") for area in workspaces.LABELS}
            if any(value not in workspaces.MODES for value in selected.values()):
                return invalid("Choose On, Hidden or Off for every workspace.")
            for area, value in selected.items():
                s[f"workspace_{area}"] = value
                s.pop(f"web_{area}_enabled", None)
        elif section == "netflow":
            s["netflow_enabled"] = bool(form.get("netflow_enabled"))
            s["netflow_resolve_names"] = bool(form.get("netflow_resolve_names"))
            s["netflow_history_enabled"] = bool(form.get("netflow_history_enabled"))
        elif section == "monitoring":
            s["syslog_enabled"] = bool(form.get("syslog_enabled"))
            s["snmp_trap_enabled"] = bool(form.get("snmp_trap_enabled"))
            s["snmp_trap_targeted_repoll"] = bool(form.get("snmp_trap_targeted_repoll"))
            s["operational_notifications_enabled"] = bool(form.get("operational_notifications_enabled"))
            sev = g("operational_alert_min_severity").upper()
            if sev in {"DEBUG","INFO","NOTICE","WARNING","MINOR","MAJOR","ERROR","CRITICAL"}:
                s["operational_alert_min_severity"] = sev
        elif section == "email":
            s["smtp_enabled"] = bool(form.get("smtp_enabled"))
            s["smtp_starttls"] = bool(form.get("smtp_starttls"))
            s["o365_enabled"] = bool(form.get("o365_enabled"))
        secrets = []
        if section == "email":
            from .mailer import SMTP_SECRET
            from .oauth import O365_SECRET
            for field, name, key in (("smtp_password", SMTP_SECRET, "password"),
                                     ("o365_client_secret", O365_SECRET, "client_secret")):
                value = (form.get(field) or [""])[0]
                if value:
                    secrets.append((name, {key: value}))
        try:
            commit_settings(self.manager, s, secrets)
            if section=="features":
                try:
                    optional_features.publish(self.manager,s)
                    if not optional_features.enabled(self.manager,"icmp_checks"):
                        self.manager.ping.pause()
                except Exception:
                    return invalid("Local preferences were saved, but the shared feature switches could not be updated. Restore the Core database connection and save Features again.")
        except ValueError as exc:
            return invalid(str(exc))
        self.manager.db.audit(sess["username"], "settings_save", section, "")
        labels = {"general": "General & SSH", "features": "Optional workspaces", "snmp": "SNMP polling",
                  "netflow": "NetFlow", "monitoring": "Monitoring",
                  "email": "Email & OAuth"}
        if form.get("ui_return_to"):
            from .web_forms import feedback
            return feedback(self, sess, "/settings?section=" + _q(section), f"{labels[section]} settings saved.")
        return self._settings_page_v2(
            sess, q={"section": [section]}, flash=f"{labels[section]} settings saved.")

    def _interface_table(self, device):
        ifs = self.manager.inv.get_interfaces(device)
        from .site_snmp_controller import current_topology_rows, current_interface_zero
        from .web_channels import interface_link_policy_review
        review = interface_link_policy_review(self.manager.channels.list(device=device, limit=500))
        if not ifs:
            return review + ('<p>0 interfaces in the count-proven IF-MIB view.</p>' if current_interface_zero(self.manager,device) else '<p class="muted">No saved interface inventory.</p>')
        current = {r['ifindex'] for r in current_topology_rows(self.manager,ifs,'interfaces')}
        rows = ""
        for i in ifs:
            if i['ifindex'] not in current:
                rows += (f'<tr><td class=muted>{html.escape(str(i["ifindex"]))}</td>'
                         f'<td><b>{html.escape(i["descr"])}</b></td>'
                         '<td colspan="6">Unknown · retained last observation (not current)</td></tr>')
                continue
            errs = (i["in_errors"] or 0) + (i["out_errors"] or 0)
            state=i.get("counter_state") or {}
            error_deltas=[state.get("deltas",{}).get(k) for k in ("in_errors","out_errors")]
            recent=sum(v for v in error_deltas if v is not None)
            err_cell=(f'<span class="badge b-chg">+{recent} since previous poll</span> · total {errs}'
                      if recent else f'<span class=muted>{errs} total</span>')
            counters=state.get("counters",{})
            incoming=counters.get("in_octets",i["in_octets"])
            outgoing=counters.get("out_octets",i["out_octets"])
            octets=" / ".join("—" if v is None else f"{int(v):,}" for v in (incoming,outgoing))
            rows += (f'<tr><td class=muted>{html.escape(str(i["ifindex"]))}</td>'
                     f'<td><b>{html.escape(i["descr"])}</b></td>'
                     f'<td>{_oper_badge(i["oper"])}'
                     f'{"" if i["admin"]=="up" else " <span class=muted>(admin "+html.escape(i["admin"])+")</span>"}</td>'
                     f'<td class=muted>{_fmt_speed(i["speed"])}</td>'
                     f'<td>{_fmt_bps(i["in_bps"])}</td>'
                     f'<td>{_fmt_bps(i["out_bps"])}</td>'
                     f'<td class=muted>{octets}</td>'
                     f'<td>{err_cell}</td></tr>')
        return (review+self._interface_channel_panel(device)+f'<table><tr><th>#</th><th>Interface</th><th>Status</th><th>Speed</th>'
                f'<th>In rate</th><th>Out rate</th><th>In/Out octets</th><th>Total errors</th></tr>'
                f'{rows}</table>'
                f'<p class="muted" style="margin-top:6px">Rates are computed between the last '
                f'two polls. If the background poller is on (Settings \u2192 SNMP poll interval) '
                f'this table refreshes on every poll \u2014 reload the page to see the latest '
                f'numbers; the live graph above updates on its own. High-capacity counters are preferred; uncertain rate intervals remain blank. Errors below are cumulative totals; alerts use newly observed errors.</p>')

    def _snmp_walk_panel(self, device, q):
        requested = bool((q.get("walk") or [""])[0].strip())
        root = (q.get("walk") or [""])[0].strip() or "1.3.6.1.2.1.1"
        shortcuts = [("System", "1.3.6.1.2.1.1"), ("Interfaces", "1.3.6.1.2.1.2"),
                     ("IF-MIB ext", "1.3.6.1.2.1.31"), ("IP / ARP", "1.3.6.1.2.1.4"),
                     ("Full mib-2", "1.3.6.1.2.1"), ("Enterprises", "1.3.6.1.4.1")]
        chips = " ".join(
            f'<a class="btn ghost" style="padding:2px 10px" '
            f'href="/snmp?device={_q(device)}&walk={_q(o)}">{html.escape(n)}</a>'
            for n, o in shortcuts)
        rows = ""
        note = ('Choose a subtree only when you need raw SNMP/OID troubleshooting. '
                'Other NetConfig features use their own collection settings.')
        if requested:
            try:
                data = self.manager.snmp_walk(device, root=root, max_vars=400)
                named = sum(1 for r in data if not re.match(r"^[\d.]+$", r["name"]))
                for r in data:
                    is_named = not re.match(r"^[\d.]+$", r["name"])
                    nm = (f'<b>{html.escape(r["name"])}</b>' if is_named
                          else f'<span class="muted">{html.escape(r["name"])}</span>')
                    rows += (f'<tr><td>{nm}</td><td class="muted"><code>{html.escape(r["oid"])}</code></td>'
                             f'<td>{html.escape(r.get("mib_source", "") or "Unmapped")}</td>'
                             f'<td>{html.escape(r["value"][:200])}</td></tr>')
                note = (f'{len(data)} object(s) walked · <b>{named}</b> resolved to names by uploaded MIBs.')
                if not data:
                    note = ('No objects returned. The agent may not expose this subtree, or SNMP '
                            'credentials/reachability need checking.')
            except Exception as e:
                note = f'<span class="err">Walk failed: {html.escape(str(e))}</span>'
        table = (f'<table><tr><th>Resolved name</th><th>Raw OID</th><th>Source MIB</th><th>Value</th></tr>'
                 f'{rows}</table>' if rows else "")
        open_attr = " open" if requested else ""
        return (f'<div class="panel"><details{open_attr}><summary><b>Advanced SNMP / OID explorer</b></summary>'
                f'<p class="muted" style="margin-top:10px">MIBs make OIDs readable; this explorer is for troubleshooting, not the primary operations view.</p>'
                f'<div style="margin:6px 0">{chips}</div>'
                f'<form method=get action="/snmp" style="display:flex;gap:8px;max-width:640px;margin:8px 0">'
                f'<input type=hidden name=device value="{html.escape(device)}">'
                f'<input name=walk value="{html.escape(root)}" placeholder="root OID or name">'
                f'<button class=ghost>Walk</button></form>'
                f'<p class="muted">{note}</p>{table}</details></div>')

    def _protocols_page(self, q, sess):
        from .web_ui import render_protocols_page
        flash = "Protocol operation completed." if (q.get("notice") or [""])[0] else None
        content = render_protocols_page(self, sess, q)
        device = (q.get("device") or [""])[0]
        if device and self.manager.inv.get(device):
            content += self._protocol_inspection_controls(device, sess)
        return self._send(self._page("Device Collection", content, sess, flash))

    def _do_protocol_save(self, form, sess):
        if not _can(sess["role"], "manage_devices"):
            return self._send("forbidden", 403, "text/plain")
        device = (form.get("device") or [""])[0]
        try:
            self.manager.protocol_profiles.set(
                device, (form.get("protocol") or [""])[0],
                port=int((form.get("port") or [0])[0] or 0), path=(form.get("path") or [""])[0],
                secret_ref=(form.get("secret_ref") or [""])[0], ca_file=(form.get("ca_file") or [""])[0],
                tls_verify=(form.get("tls_verify") or [""])[0] == "1",
                allow_cli_fallback=(form.get("allow_cli_fallback") or [""])[0] == "1")
        except (ValueError, TypeError) as exc:
            return self._send(self._page("Structured Protocols", f'<div class=err>{html.escape(str(exc))}</div>', sess), 400)
        return self._redirect(f"/protocols?device={_q(device)}&notice=saved")

    def _do_protocol_collect(self, form, sess):
        if not _can(sess["role"], "collect"):
            return self._send("forbidden", 403, "text/plain")
        device = (form.get("device") or [""])[0]
        result = self.manager.protocol_collect(device)
        if not result.ok:
            return self._send(self._page("Structured Protocols", f'<div class=err>{html.escape(result.message)}</div>', sess), 502)
        return self._redirect(f"/protocols?device={_q(device)}&notice=collected")

    def _snmp_page(self, q, sess):
        m = self.manager
        device = (q.get("device") or [""])[0]
        if device:
            dev = m.inv.get(device)
            if not dev:
                return self._send(self._page("SNMP", '<div class="err">Unknown device.</div>', sess), 404)
            fx = m.inv.get_facts(device) or {}
            poll_btn = ""
            if _can(sess["role"], "collect") and dev.get("snmp_version"):
                poll_btn = (f'<form method=post action="/snmp-poll" style="margin-bottom:14px">'
                            f'{self._csrf_field()}<input type=hidden name=name value="{html.escape(device)}">'
                            f'<input type=hidden name=back value="snmp">'
                            f'<button>Poll now</button></form>')
            facts_tbl = ""
            if fx:
                from .monitor_diagnostics import snmp_public_error
                error_text=snmp_public_error(fx)
                raw_oid = (fx.get("sysobjectid") or "").strip()
                oid_map = m.mibindex.resolve_detail(raw_oid) if raw_oid else None
                model = ""
                if oid_map:
                    model = (f'<b>{html.escape(oid_map["name"])}</b><br>'
                             f'<code>{html.escape(raw_oid)}</code>'
                             + (f' <span class="muted">MIB: {html.escape(oid_map["source"])}</span>'
                                if oid_map["source"] else ' <span class="muted">Unmapped</span>'))
                facts_tbl = (f'<table>'
                             f'<tr><th>Reachability</th><td>{snmp_availability(fx, m.settings, manager=m, device=device)}</td>'
                             f'<th>sysName</th><td>{html.escape(fx.get("sysname",""))}</td></tr>'
                             f'<tr><th>Uptime</th><td>{html.escape(fx.get("uptime",""))}</td>'
                             f'<th>Polled</th><td>{_fmt_ts(fx.get("last_polled"))}</td></tr>'
                             f'<tr><th>Descr</th><td colspan=3>{html.escape(fx.get("sysdescr",""))}</td></tr>'
                             f'<tr><th>sysObjectID</th><td colspan=3>{model or "—"}</td></tr>'
                             f'<tr><th>Contact</th><td>{html.escape(fx.get("contact","")) or "—"}</td>'
                             f'<th>Location</th><td>{html.escape(fx.get("location","")) or "—"}</td></tr>'
                             f'<tr><th>Last error</th><td colspan=3>{html.escape(error_text) or "—"}</td></tr>'
                             f'</table>')
            iftbl = self._interface_table(device) or '<p class="muted">No interface data yet \u2014 poll the device.</p>'
            if getattr(m.db,"dialect",None)=="sqlite":
                raw=m.db.latest_monitor_results(device,[("snmp_raw","interfaces")]).get(("snmp_raw","interfaces"))
                if raw and raw.get("history_paused"):
                    iftbl=(f'<p class="warn">Interface rate history paused since {_fmt_ts(raw["gap_start"])}; '
                           f'{int(raw["gap_skipped"])} rate rows skipped. Current interface results are retained.</p>'+iftbl)
                gaps=m.db.recent_monitor_history_gaps(device,"snmp_raw","interfaces")
                if gaps:
                    iftbl += '<details><summary>Recent interface rate history gaps</summary><ul>'+''.join(
                        f'<li>{_fmt_ts(g["start_ts"])} – {_fmt_ts(g["end_ts"])}: {int(g["skipped"])} rate rows skipped</li>' for g in gaps)+'</ul></details>'
            graph = self._live_graph(device) if dev.get("snmp_version") else ""
            walk_panel = self._snmp_walk_panel(device, q) if dev.get("snmp_version") else ""
            profile_panel = self._vendor_profile_section(device, q) if dev.get("snmp_version") else ""
            vendor_panel = self._vendor_mib_section(device) if dev.get("snmp_version") else ""
            if getattr(m.db,"dialect","sqlite")=="sqlite":
                raw=m.db.latest_monitor_results(device,[("snmp_raw",key) for key in ("network_tables","lldp","cdp")])
                lines=[]
                for key,label in (("network_tables","IP Neighbor / FDB"),("lldp","LLDP"),("cdp","CDP")):
                    item=raw.get(("snmp_raw",key))
                    if not item:
                        continue
                    quality="Positive observation; completeness not proven" if item["quality"]=="valid" else "Inconclusive; prior rows retained where no rows were returned"
                    lines.append(f'<li>{label}: {quality} · {_fmt_ts(item["ts"])}</li>')
                if lines:
                    vendor_panel+='<div class="panel"><h2>Network evidence collection</h2><ul>'+''.join(lines)+'</ul><p class="muted">Legacy discovery does not prove absence. Per-row observation times are not refreshed by an empty collection.</p></div>'
                from .monitor_persistence import projection_scope
                from .history_policy import history_since
                projection_gaps=m.db.conn.execute("SELECT * FROM monitor_projection_history_gaps WHERE scope IN (?,?) AND (end_ts IS NULL OR end_ts>=?) ORDER BY (end_ts IS NULL) DESC,start_ts DESC LIMIT 8",
                    (projection_scope(m,device),projection_scope(m,""),history_since())).fetchall()
                if projection_gaps:
                    vendor_panel+='<div class="panel"><h2>Derived monitoring history gaps</h2><ul>'+''.join(
                        f'<li>{"Global" if not g["device"] else "Device"}: {_fmt_ts(g["start_ts"])} – {"still paused" if g["end_ts"] is None else _fmt_ts(g["end_ts"])}: {int(g["scalar_skipped"])} scalar and {int(g["channel_skipped"])} Channel rows skipped</li>'
                        for g in projection_gaps)+'</ul><p class="muted">Actual omitted detail rows; not SLA coverage or a reconstructed sample history.</p></div>'

                receipt_overflow=m.db.conn.execute("SELECT * FROM monitor_receipt_overflow WHERE id=1").fetchone()
                if receipt_overflow:
                    vendor_panel+=(f'<div class="panel"><h2>Compact replay detail capacity exceeded</h2><p class="warn">Controller-wide omitted compact receipts: {int(receipt_overflow["omitted"])}. Latest exact identities retained; superseded omitted identities refuse stale replay rather than claim a historical receipt. Not an availability observation.</p></div>')
                overflow=m.db.conn.execute("SELECT * FROM monitor_projection_gap_overflow WHERE id=1").fetchone()
                if overflow:
                    vendor_panel += (f'<div class="panel"><h2>Derived history gap capacity exceeded</h2>'
                        f'<p class="warn">Controller-wide omitted detail: {int(overflow["scalar_skipped"])} scalar and '
                        f'{int(overflow["channel_skipped"])} Channel rows between {_fmt_ts(overflow["first_ts"])} and {_fmt_ts(overflow["last_ts"])}. '
                        'Exact device intervals unavailable; this is not continuous downtime or per-device coverage.</p></div>')

            health = render_snmp_health_summary(self, device, dev, fx)
            inner = (f'<div class="panel"><h2>{html.escape(device)} \u00b7 SNMP '
                     f'<a class="btn ghost" href="/snmp" style="float:right;padding:4px 12px">All devices</a></h2>'
                     f'{poll_btn}{facts_tbl}</div>'
                     f'{health}'
                     f'{profile_panel}'
                     f'{graph}'
                     f'<div class="panel"><h2>Interfaces</h2>{iftbl}</div>')
            if "network" in _dtypes(dev):
                inner += self._arp_section(dev) + self._mac_port_section(dev)
            inner += walk_panel + vendor_panel
            return self._send(self._page(f"SNMP \u00b7 {device}", inner, sess))

        # fleet view
        facts = m.inv.all_facts()
        counts = m.inv.interface_counts()
        snmp_devs = [d for d in m.inv.all(only_enabled=False) if d.get("snmp_version")]
        rows = ""
        for d in snmp_devs:
            fx = facts.get(d["name"], {})
            state = snmp_availability(fx, m.settings, manager=m, device=d["name"])
            tone = {"up": "b-ok", "unreachable": "b-bad"}.get(state, "b-dim")
            reach = f'<span class="badge {tone}">{state}</span>'
            up, tot = counts.get(d["name"], (0, 0))
            ifcell = (f'{up}/{tot} up' if tot else '<span class=muted>\u2014</span>')
            from .site_snmp_controller import ownership, marker, current_topology_rows, current_interface_zero
            if ownership(m,d['name']) or marker(m,d['name'],'interfaces'):
                saved = m.inv.get_interfaces(d['name'])
                current = current_topology_rows(m,saved,'interfaces')
                ifcell = f'{sum(r["oper"]=="up" for r in current)}/{len(current)} observed up'
                if len(saved) > len(current):
                    ifcell += f' · {len(saved)-len(current)} retained Unknown'
                if not current:
                    ifcell = ('0 in count-proven IF-MIB view' if current_interface_zero(m,d['name'])
                              else 'Unknown (no current interface evidence)')
            model = (fx.get("sysdescr", "") or "")[:46]
            poll_btn = ""
            if _can(sess["role"], "collect"):
                poll_btn = (f'<form method=post action="/snmp-poll" style="display:inline">'
                            f'{self._csrf_field()}<input type=hidden name=name value="{html.escape(d["name"])}">'
                            f'<input type=hidden name=back value="snmp">'
                            f'<button style="padding:3px 10px">Poll</button></form>')
            rows += (f'<tr><td><a href="/snmp?device={_q(d["name"])}">{html.escape(d["name"])}</a></td>'
                     f'<td class=muted>{html.escape(d.get("snmp_version",""))}</td>'
                     f'<td>{reach}</td>'
                     f'<td>{html.escape(fx.get("sysname",""))}</td>'
                     f'<td class=muted>{html.escape(model)}</td>'
                     f'<td class=muted>{html.escape(fx.get("uptime",""))}</td>'
                     f'<td>{ifcell}</td>'
                     f'<td class=muted>{_fmt_ts(fx.get("last_polled"))}</td>'
                     f'<td class=right>{poll_btn}</td></tr>')
        poll_all = ""
        if _can(sess["role"], "collect") and snmp_devs:
            poll_all = (f'<form method=post action="/snmp-poll" style="margin-left:auto">'
                        f'{self._csrf_field()}<input type=hidden name=all value=1>'
                        f'<button {"disabled" if not m.vault_ready() else ""}>Poll all</button></form>')
        note = ""
        if not m.vault_ready():
            note = '<p class="muted">Vault locked \u2014 unlock (on Devices) to poll SNMP.</p>'
        banner = ""
        p_notice = (q.get("profile_notice") or [""])[0]
        p_error = (q.get("profile_error") or [""])[0]
        if p_notice:
            banner += f'<div class="ok">Vendor profile: {html.escape(p_notice)}</div>'
        if p_error:
            banner += f'<div class="err">Vendor profile: {html.escape(p_error)}</div>'
        body = (f'{banner}<div class="panel">'
                f'<div style="display:flex;align-items:center;margin-bottom:12px">'
                f'<h2 style="border:none;margin:0">SNMP \u00b7 {len(snmp_devs)} device(s)</h2>{poll_all}</div>'
                f'{note}'
                f'<table><tr><th>Device</th><th>Ver</th><th>Reachable</th><th>sysName</th>'
                f'<th>Model</th><th>Uptime</th><th>Interfaces</th><th>Last poll</th><th></th></tr>'
                f'{rows or "<tr><td colspan=9 class=muted>No SNMP-enabled devices. Set an SNMP version on a device to enable.</td></tr>"}'
                f'</table></div>'
                f'{self._vendor_profile_admin_section(sess)}')
        self._send(self._page("SNMP", body, sess))

    def _secret_info(self, q, sess):
        m = self.manager
        out = {"name": (q.get("name") or [""])[0], "exists": False,
               "ready": m.vault_ready(), "fields": {}, "set": {}}
        if not _can(sess["role"], "manage_devices"):
            return self._send(json.dumps({"error": "forbidden"}), 403, ctype="application/json")
        name = out["name"]
        if name and m.vault_ready():
            try:
                sec = m.vault.get_secret(name)
                out["exists"] = True
                for k in ("username", "snmp_user", "snmp_auth_proto", "snmp_priv_proto", "snmp_port"):
                    if sec.get(k):
                        out["fields"][k] = sec[k]
                for k in ("password", "enable_password", "key_path", "community",
                          "snmp_auth_pass", "snmp_priv_pass"):
                    out["set"][k] = bool(sec.get(k))
            except KeyError:
                pass
        self._send(json.dumps(out), ctype="application/json")

    def _snmp_series(self, q, sess):
        device = (q.get("device") or [""])[0]
        m = self.manager
        window = float(m.settings.get("snmp_history_seconds", 1800))
        window = max(1, min(window, HISTORY_SECONDS))
        series = m.inv.get_samples(device, since=time.time() - window,
                                   bucket_seconds=max(1, int((window + 398) // 399)))
        def _idx(k):
            return int(k) if str(k).isdigit() else 0
        interfaces = [{"ifindex": k, "descr": v["descr"], "points": v["points"][-400:]}
                      for k, v in sorted(series.items(), key=lambda kv: _idx(kv[0]))]
        payload = {"device": device, "now": time.time(),
                   "interval": m.settings.get("snmp_poll_interval", 0),
                   "interfaces": interfaces}
        self._send(json.dumps(payload), ctype="application/json")

    def _snmp_history(self, q, sess):
        """Seven-day interface throughput from the optional history
        backend. Same JSON shape as _snmp_series so the graph JS is reused;
        `enabled: false` tells the client no backend is configured."""
        device = (q.get("device") or [""])[0]
        m = self.manager
        backend = m._history_backend()
        if backend is None:
            return self._send(json.dumps(
                {"device": device, "enabled": False, "interfaces": []}),
                ctype="application/json")
        hours = float(HISTORY_HOURS)
        bucket = int(m.settings.get("if_history_bucket_seconds", 600) or 600)
        try:
            series = backend.read(device, hours=hours, bucket_seconds=bucket)
        except Exception as e:
            return self._send(json.dumps(
                {"device": device, "enabled": True, "error": str(e),
                 "interfaces": []}), ctype="application/json")
        # descriptions come from the live SQLite stats so labels stay current
        descrs = {str(i["ifindex"]): i.get("descr", "")
                  for i in m.inv.get_interfaces(device)}

        def _idx(k):
            return int(k) if str(k).isdigit() else 0
        interfaces = [{"ifindex": k, "descr": descrs.get(str(k), k),
                       "points": v["points"][-2000:]}
                      for k, v in sorted(series.items(), key=lambda kv: _idx(kv[0]))]
        payload = {"device": device, "enabled": True, "now": time.time(),
                   "hours": hours, "interfaces": interfaces}
        self._send(json.dumps(payload), ctype="application/json")

    def _live_graph(self, device):
        iv = int(self.manager.settings.get("snmp_poll_interval", 0) or 0)
        refresh = iv if iv > 0 else 5
        poller_note = (f"Updates every {iv}s from the background poller."
                       if iv > 0 else
                       "The background poller is off (Settings \u2192 SNMP poll interval); "
                       "this still refreshes as you poll manually.")
        window = float(self.manager.settings.get("snmp_history_seconds", 1800))
        series = self.manager.inv.get_samples(device, since=time.time() - window)
        def _idx(k):
            return int(k) if str(k).isdigit() else 0
        seed = [{"ifindex": k, "descr": v["descr"], "points": v["points"][-400:]}
                for k, v in sorted(series.items(), key=lambda kv: _idx(kv[0]))]
        seed_json = json.dumps(seed).replace("<", "\\u003c")
        dev_json = json.dumps(device).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
        js = _GRAPH_JS.replace("__DEV__", dev_json).replace("__IV__", str(refresh))
        hist_hours = int(HISTORY_HOURS)
        mode_ctrl = ""
        if self.manager._history_backend() is not None:
            mode_ctrl = (
                f'<select id=ifmode style="margin:0;flex:0 0 auto">'
                f'<option value="live">Live throughput</option>'
                f'<option value="history">{hist_hours}h history</option></select>')
        return (f'<div class="panel"><h2>Interface throughput '
                f'<span id=livestatus class=muted style="float:right;font-weight:400"></span></h2>'
                f'<div id=charts></div>'
                f'<div id=addrow style="display:flex;gap:8px;align-items:center;margin-top:6px;flex-wrap:wrap">'
                f'{mode_ctrl}'
                f'<select id=ifadd style="margin:0;max-width:300px;flex:0 0 auto"></select>'
                f'<button type=button class=ghost id=addbtn style="padding:6px 12px">+ Add interface</button>'
                f'<span class="muted">Add interfaces to watch \u2014 they tile two per row '
                f'(2\u00d71, then 2\u00d72\u2026); resets when you leave the page.</span></div>'
                f'<p class="muted" style="margin-top:8px">'
                f'<span style="color:var(--ok)">\u25cf inbound</span> \u00b7 '
                f'<span style="color:var(--warn)">\u25cf outbound</span>. {poller_note}</p>'
                f'<script id=ifseed type="application/json">{seed_json}</script>{js}</div>')

    def _help_page(self, sess):
        md = _load_doc("WEBGUI.md")
        if md is None:
            body = ('<div class="panel"><h2>Help</h2>'
                    '<p class="muted">The operator guide (WEBGUI.md) was not found on this '
                    'install. It ships at <code>/opt/netconfig/WEBGUI.md</code>.</p></div>')
            return self._send(self._page("Help", body, sess))
        rendered = _render_markdown(md)
        body = (f'<div class="panel help">{rendered}</div>'
                f'<style>.help h1{{color:var(--navy);border:none}}'
                f'.help h2{{color:var(--warn);border-bottom:1px solid var(--line);padding-bottom:4px}}'
                f'.help h3{{color:var(--text)}}.help ul{{margin:6px 0 6px 20px}}'
                f'.help li{{margin:3px 0}}.help p{{margin:8px 0}}'
                f'.help table{{margin:10px 0}}.help code{{white-space:nowrap}}</style>')
        self._send(self._page("Help", body, sess))

    def _mib_dir(self):
        return os.path.join(str(self.manager.paths.home), "mibs")

    def _read_multipart(self):
        ctype = self.headers.get("Content-Type", "")
        length = self._content_length(MAX_MIB_UPLOAD_BODY_BYTES)
        fields, files = {}, {}
        m = re.search(r"boundary=(.+)$", ctype)
        if not m:
            return fields, files
        boundary_text = m.group(1).strip('"')
        if not boundary_text or len(boundary_text.encode("utf-8", "replace")) > MAX_MULTIPART_BOUNDARY_BYTES:
            raise RequestRejected("invalid multipart boundary", 400)
        body = self.rfile.read(length) if length else b""
        boundary = ("--" + boundary_text).encode()
        parts = body.split(boundary)
        if len(parts) > MAX_MULTIPART_PARTS + 2:
            raise RequestRejected("multipart request has too many parts", 413)
        for part in parts:
            part = part.strip(b"\r\n")
            if not part or part == b"--" or b"\r\n\r\n" not in part:
                continue
            head, val = part.split(b"\r\n\r\n", 1)
            val = val.rstrip(b"\r\n")
            headtxt = head.decode("utf-8", "replace")
            nm = re.search(r'name="([^"]*)"', headtxt)
            if not nm:
                continue
            fn = re.search(r'filename="([^"]*)"', headtxt)
            if fn:
                files.setdefault(nm.group(1), []).append((fn.group(1), val))
            else:
                fields[nm.group(1)] = val.decode("utf-8", "replace")
        return fields, files

    @staticmethod
    def _parse_mib(text):
        mod = ""
        mm = re.search(r"([A-Za-z0-9-]+)\s+DEFINITIONS\s*::=\s*BEGIN", text)
        if mm:
            mod = mm.group(1)
        objs = len(re.findall(r"\bOBJECT-TYPE\b", text))
        nodes = len(re.findall(r"OBJECT\s+IDENTIFIER\s*::=", text))
        imports = len(re.findall(r"\bIMPORTS\b", text))
        return {"module": mod, "objects": objs, "nodes": nodes, "imports": imports}

    def _do_mib_upload_raw(self):
        if not self._require_auth():
            return
        _, sess = self._session()
        if not _can(sess["role"], "manage_devices"):
            return self._send(self._page("MIB", '<div class="err">Not permitted.</div>', sess), 403)
        fields, files = self._read_multipart()
        if not secrets.compare_digest(fields.get("csrf", ""), sess["csrf"]):
            return self._send(self._page("Error", '<div class="err">CSRF check failed.</div>', sess), 403)
        d = self._mib_dir()
        os.makedirs(d, exist_ok=True)
        saved, skipped = [], []
        uploads = files.get("mibfile", [])
        if len(uploads) > MAX_MIB_FILES_PER_REQUEST:
            raise RequestRejected("too many MIB files in one request", 413)
        for fname, content in uploads:
            if not fname:
                continue
            safe = re.sub(r"[^A-Za-z0-9._-]", "_", os.path.basename(fname))
            if len(content) > 8 * 1024 * 1024:
                skipped.append(safe + " (too large)")
                continue
            with open(os.path.join(d, safe), "wb") as fh:
                fh.write(content)
            saved.append(safe)
        self.manager.db.audit(sess["username"], "mib_upload", ", ".join(saved), "")
        self.manager.rebuild_mibindex()
        return self._redirect("/mib")

    def _do_mib_delete(self, form, sess):
        if not _can(sess["role"], "manage_devices"):
            return self._mib_page(sess)
        fn = re.sub(r"[^A-Za-z0-9._-]", "_", os.path.basename((form.get("name") or [""])[0]))
        try:
            os.remove(os.path.join(self._mib_dir(), fn))
        except OSError:
            pass
        self.manager.db.audit(sess["username"], "mib_delete", fn, "")
        self.manager.rebuild_mibindex()
        return self._redirect("/mib")

    def _mib_page(self, q, sess):
        d = self._mib_dir()
        files = sorted(os.listdir(d)) if os.path.isdir(d) else []
        idx = self.manager.mibindex
        rows = ""
        for fn in files:
            path = os.path.join(d, fn)
            try:
                txt = open(path, encoding="utf-8", errors="replace").read()
                info = self._parse_mib(txt)
                size = os.path.getsize(path)
            except OSError:
                continue
            stats = idx.file_stats.get(fn, {})
            unresolved = stats.get("unresolved_names", [])
            mapping = (f'<span class="badge b-ok">{stats.get("resolved", 0)} named</span> '
                       f'<span class="badge b-ok">{stats.get("collectible", 0)} pollable</span> '
                       f'<span class="badge {"b-chg" if stats.get("unresolved", 0) else "b-dim"}">'
                       f'{stats.get("unresolved", 0)} unresolved</span>')
            if unresolved:
                mapping += (f'<div class="muted" style="margin-top:4px">Missing parents: '
                            f'{html.escape(", ".join(unresolved[:8]))}'
                            f'{" …" if len(unresolved) > 8 else ""}</div>')
            dele = ""
            if _can(sess["role"], "manage_devices"):
                dele = (f'<form method=post action="/mib-delete" style="display:inline" data-confirm="Delete this MIB file?">'
                        f'{self._csrf_field()}<input type=hidden name=name value="{html.escape(fn)}">'
                        f'<button class=ghost style="padding:2px 8px">delete</button></form>')
            rows += (f'<tr><td><b>{html.escape(fn)}</b></td><td>{html.escape(info["module"] or "—")}</td>'
                     f'<td>{info["objects"]} objects, {info["nodes"]} nodes</td><td>{mapping}</td>'
                     f'<td class=muted>{max(size // 1024, 1)} KB</td><td class=right>{dele}</td></tr>')
        n_names = len(idx.name_source)
        n_collectible = len(idx.collection_objects)
        unresolved_total = sum(v.get("unresolved", 0) for v in idx.file_stats.values())
        devices_with_values = sum(1 for dev in self.manager.inv.all()
                                  if self.manager.db.get_mib_values(dev["name"], limit=1))
        lookup_q = (q.get("q") or [""])[0].strip()
        lookup_html = ""
        if lookup_q:
            if re.match(r"^[\d.]+$", lookup_q):
                detail = idx.resolve_detail(lookup_q)
                lookup_html = (f'<p style="margin-top:8px"><code>{html.escape(lookup_q)}</code> → '
                               f'<b>{html.escape(detail["name"])}</b> <span class="muted">Source: '
                               f'{html.escape(detail["source"] or "Unmapped")}</span></p>')
            else:
                detail = idx.lookup_detail(lookup_q)
                oid = detail["oid"]
                lookup_html = (f'<p style="margin-top:8px"><b>{html.escape(lookup_q)}</b> → ' +
                               (f'<code>{html.escape(oid)}</code> <span class="muted">Source: {html.escape(detail["source"])}</span>'
                                if oid else '<span class="muted">not found</span>') + '</p>')
        purpose = (f'<div class="panel"><h2>MIB support</h2>'
                   f'<p><b>MIB files are dictionaries, not features.</b> NetConfig promotes useful collected values into device health cards on each device SNMP page; raw OIDs stay here for lookup and troubleshooting.</p>'
                   f'<div class="sensor-grid">'
                   f'<div class="sensor-card dim"><div class="sensor-head"><span class="sensor-dot"></span>MIB definitions</div><div class="sensor-value">{len(files)}</div><div class="sensor-detail">reference files installed</div></div>'
                   f'<div class="sensor-card ok"><div class="sensor-head"><span class="sensor-dot"></span>Named OIDs</div><div class="sensor-value">{n_names}</div><div class="sensor-detail">OID/name mappings available</div></div>'
                   f'<div class="sensor-card ok"><div class="sensor-head"><span class="sensor-dot"></span>Pollable objects</div><div class="sensor-value">{n_collectible}</div><div class="sensor-detail">vendor measurements available for collection</div></div>'
                   f'<div class="sensor-card {"ok" if devices_with_values else "dim"}"><div class="sensor-head"><span class="sensor-dot"></span>Devices with telemetry</div><div class="sensor-value">{devices_with_values}</div><div class="sensor-detail">have stored extended MIB values</div></div>'
                   f'</div><p class="muted" style="margin-top:10px">Unresolved definitions: {unresolved_total} · conflicts: {len(idx.conflicts)}. '
                   f'For useful status such as Loop Protection, interface health, FDB and ARP evidence, open the device SNMP page.</p></div>')
        lookup = (f'<div class="panel"><h2>OID / name lookup</h2>'
                  f'<form method=get action="/mib" style="display:flex;gap:8px;max-width:640px">'
                  f'<input name=q placeholder="OID or name, e.g. ifDescr" value="{html.escape(lookup_q)}">'
                  f'<button class=ghost>Look up</button></form>{lookup_html}</div>')
        upload = ""
        if _can(sess["role"], "manage_devices"):
            upload = (f'<div style="margin:10px 0"><form method=post action="/mib-upload" enctype="multipart/form-data">'
                      f'{self._csrf_field()}<input type=file name=mibfile multiple accept=".mib,.txt,.my,.mib.txt">'
                      f'<button>Upload MIB</button></form></div>')
        library = (f'<div class="panel"><details><summary><b>Advanced: MIB library · {len(files)} file(s)</b></summary>'
                   f'<p class="muted" style="margin-top:10px">Manage raw vendor definitions only when a device/model or OID lookup requires them.</p>{upload}'
                   f'<table><tr><th>File</th><th>Module</th><th>Contents</th><th>Mapping</th><th>Size</th><th></th></tr>'
                   f'{rows or "<tr><td colspan=6 class=muted>No MIBs uploaded yet.</td></tr>"}</table></details></div>')
        self._send(self._page("MIB Library", purpose + lookup + library, sess))

    def _netflow_section(self, dev):
        return render_netflow_section(self, dev, Console.netflow)

    def _portmon_section(self, dev):
        from .web_ux import saved_port_checks
        return saved_port_checks(self, dev, getattr(self, "_viewing_sess", None))

    def _appmon_section(self, dev):
        from .web_ux import saved_endpoint_checks
        return saved_endpoint_checks(self, dev, getattr(self, "_viewing_sess", None))

    def _arp_section(self, dev):
        entries = self.manager.current_arp(dev["name"])
        rows = "".join(
            f'<tr><td>{html.escape(e.get("ip", ""))}</td>'
            f'<td><code>{html.escape(e.get("mac", ""))}</code></td>'
            f'<td class="muted">{html.escape(str(e.get("ifindex", "")))}</td>'
            f'<td class="muted">{_fmt_ts(e.get("ts"))}</td></tr>'
            for e in entries)
        table = (f'<table><tr><th>IP address</th><th>MAC address</th>'
                 f'<th>Interface index</th><th>Collected</th></tr>{rows}</table>' if rows else
                 '<p class="muted">No ARP entries collected yet.</p>')
        return (f'<div class="panel"><h2>ARP table · {len(entries)} entries</h2>'
                f'<p class="muted">Auto-collected from IP-MIB during SNMP polling. Current observations only; positive-only Site coverage does not establish total inventory or absence.</p>{table}</div>')

    def _vendor_profile_admin_section(self, sess):
        return render_vendor_profile_admin(self, sess)

    def _do_vendor_profile_upload_raw(self):
        if not self._require_auth():
            return
        _, sess = self._session()
        if not _can(sess["role"], "manage_devices"):
            return self._send(self._page("SNMP", '<div class="err">Not permitted.</div>', sess), 403)
        fields, files = self._read_multipart()
        if not secrets.compare_digest(fields.get("csrf", ""), sess["csrf"]):
            return self._send(self._page("Error", '<div class="err">CSRF check failed.</div>', sess), 403)
        uploads = [u for u in files.get("profile", []) if u[0]]
        if not uploads:
            return self._redirect("/snmp?profile_error=no+file")
        fname, content = uploads[0]
        if len(content) > 1024 * 1024:
            return self._redirect("/snmp?profile_error=file+exceeds+1+MiB")
        import tempfile
        fd, tmp = tempfile.mkstemp(prefix="upload-", suffix=".json")
        try:
            with os.fdopen(fd, "wb") as fh:
                fh.write(content)
            profile, target = self.manager.vendor_profiles.install(tmp)
        except Exception as exc:
            return self._redirect("/snmp?profile_error=" + _q(f"invalid profile: {exc}"))
        finally:
            try:
                os.unlink(tmp)
            except OSError:
                pass
        self.manager.db.audit(sess["username"], "vendor_profile_install", profile.id, "snmp")
        return self._redirect("/snmp?profile_notice=" + _q(f"installed {profile.id}"))

    def _do_vendor_profile_delete(self, form, sess):
        if not _can(sess["role"], "manage_devices"):
            return self._redirect("/snmp")
        pid = (form.get("id") or [""])[0]
        try:
            removed, _target = self.manager.vendor_profiles.remove_runtime(pid)
        except ValueError:
            return self._redirect("/snmp?profile_error=invalid+profile+id")
        if removed:
            self.manager.db.audit(sess["username"], "vendor_profile_remove", pid, "snmp")
            return self._redirect("/snmp?profile_notice=" + _q(f"removed {pid}"))
        return self._redirect("/snmp?profile_error=" + _q("not an operator-installed profile"))

    def _do_vendor_profile_reload(self, form, sess):
        if not _can(sess["role"], "manage_devices"):
            return self._redirect("/snmp")
        n = self.manager.vendor_profiles.reload()
        self.manager.db.audit(sess["username"], "vendor_profile_reload", str(n), "snmp")
        return self._redirect("/snmp?profile_notice=" + _q(f"reloaded {n} profile(s)"))

    def _vendor_profile_section(self, device, q=None):
        from .web_evidence import vendor_measurements_panel
        return vendor_measurements_panel(self, device, q)

    def _vendor_mib_section(self, device):
        values = self.manager.db.get_mib_values(device)
        status = self.manager.db.get_mib_poll_status(device) or {}
        from .site_snmp_controller import vendor_current_rows
        current_oids={r['oid'] for r in vendor_current_rows(self.manager,device,values)}
        rows = "".join(
            f'<tr><td>{html.escape(v.get("mib_source", "") or "Uploaded MIB")}</td>' 
            f'<td><b>{html.escape(v.get("name", ""))}</b></td>'
            f'<td class="muted"><code>{html.escape(v.get("oid", ""))}</code></td>'
            f'<td>{html.escape(str(v.get("value", ""))[:300])}</td>'
            f'<td class="muted">{_fmt_ts(v.get("ts"))}</td><td>{"Source-valid" if v["oid"] in current_oids else "Retained / Unknown"}</td></tr>'
            for v in values)
        from .monitor_diagnostics import vendor_public_error
        error = vendor_public_error(status.get("error", ""))
        error_html = (f'<p class="err">Some vendor roots failed: {html.escape(error)}</p>' if error else "")
        summary = (f'{len(values)} raw value(s) from {status.get("roots", 0)} vendor collection group(s)'
                   + (f' · last collection {_fmt_ts(status.get("ts"))}' if status else ''))
        if rows:
            detail = (f'<details><summary>Show {len(values)} raw vendor MIB values</summary>'
                      f'<table style="margin-top:10px"><tr><th>Source MIB</th><th>Name</th><th>Raw OID</th><th>Value</th><th>Collected</th><th>Source evidence</th></tr>'
                      f'{rows}</table></details>')
        elif status.get("roots", 0):
            detail = ('<p class="muted">Matching MIB trees exist, but the device returned no values. '
                      'The agent may not expose them or the SNMP view may deny them.</p>')
        else:
            detail = '<p class="muted">No vendor-specific collection tree matches this device.</p>'
        return (f'<div class="panel"><h2>Vendor MIB telemetry <span class="badge b-dim">advanced</span></h2>'
                f'<p class="muted">{summary}. These are raw vendor values; NetConfig only promotes data into normal operational views when a feature explicitly consumes it.</p>'
                f'{error_html}{detail}</div>')

    def _mac_port_section(self, dev):
        from .web_evidence import mac_port_section
        return mac_port_section(self, dev)

    def _diff_page(self, q, sess):
        name = (q.get("name") or [""])[0]
        a = (q.get("a") or [""])[0]
        b = (q.get("b") or [""])[0]
        m = self.manager
        try:
            d = m.store.diff_versions(name, a, b)
        except FileNotFoundError:
            return self._send(self._page("Diff", '<div class="err">Version not found.</div>', sess), 404)
        body = (f'<div class="panel"><h2>{html.escape(name)}: {html.escape(a)} \u2192 {html.escape(b)}</h2>'
                f'<pre class="diff">{_colorize_diff(d) if d else "(identical)"}</pre>'
                f'<a class="btn ghost" href="/device?name={_q(name)}">Back</a></div>')
        self._send(self._page("Compare", body, sess))

    def _raw(self, q):
        name = (q.get("name") or [""])[0]
        version = (q.get("version") or [""])[0]
        m = self.manager
        try:
            text = m.store.read_version(name, version) if version else m.store.current(name)
        except FileNotFoundError:
            return self._send("not found", 404, "text/plain")
        if text is None:
            return self._send("no config", 404, "text/plain")
        self._send(text, ctype="text/plain; charset=utf-8")

    def _hierarchy_review_page(self, query, sess):
        from .web_hierarchy_review import page
        return page(self, query, sess)

    def _groups_page(self, sess, flash=None, policy_preview=None, channel_preview=None, channel_batch=None, channel_restore=None):
        m = self.manager
        groups = m.inv.groups()
        all_devs = [d["name"] for d in m.inv.all()]
        rows = ""
        for g in groups:
            del_btn = ""
            if _can(sess["role"], "manage_devices"):
                del_btn = (f'<form method=post action="/group-delete" style="display:inline">'
                           f'{self._csrf_field()}<input type=hidden name=name value="{html.escape(g["name"])}">'
                           f'<button class=ghost style="padding:3px 10px">delete</button></form>')
            report_link = ''
            if optional_features.enabled(m,"availability_reports"):
                url='/groups?'+urllib.parse.urlencode({'availability_group':g['name'],'days':30})
                report_link=f'<a href="{html.escape(url)}">Availability overview</a> '
            if workspaces.enabled(m.settings,'alerts'):
                url='/notification-pause?'+urllib.parse.urlencode({'scope':'group','target':g['name']})
                report_link+=f'<a href="{html.escape(url,quote=True)}">Notification-only pause</a> '
            rows += (f'<tr><td><b>{html.escape(g["name"])}</b><br>' 
                     f'<span class=muted>{html.escape(g["description"])}</span></td>'
                     f'<td>{html.escape(", ".join(g["members"]) or "\u2014")}</td>'
                     f'<td class=right>{report_link}{del_btn}</td></tr>')
        create = ""
        if _can(sess["role"], "manage_devices"):
            checks = "".join(
                f'<label style="display:inline-flex;gap:6px;align-items:center;margin:0 12px 8px 0;font-size:13px;color:var(--text)">'
                f'<input type=checkbox name=members value="{html.escape(d)}" style="width:auto;margin:0"> {html.escape(d)}</label>'
                for d in all_devs)
            create = (f'<div class="panel"><h2>New / update group</h2>'
                      f'<form method=post action="/group-save">{self._csrf_field()}'
                      f'<div class="row"><div><label>Group name</label>'
                      f'<input name=name placeholder="e.g. all-h3c-switches"></div>'
                      f'<div><label>Description</label><input name=description></div></div>'
                      f'<label>Members</label><div>{checks or "<span class=muted>no devices</span>"}</div>'
                      f'<button>Save group</button></form></div>')
        inner = (f'<div class="panel"><table><tr><th>Group</th><th>Members</th><th></th></tr>'
                 f'{rows or "<tr><td colspan=3 class=muted>no groups</td></tr>"}</table></div>{create}')
        from .web_group_view import ordinary_unassigned, policy_tree
        inner += '<div class="panel">' + ordinary_unassigned(groups, all_devs) + '</div>'
        if sess["role"] == "admin" and optional_features.enabled(m, "site_collectors"):
            inner += '<p><a href="/sites">Site assignments (separate roster)</a></p>'
        if optional_features.enabled(m, "policy_inheritance"):
            from .monitor_inheritance import effective_map, latest_revision
            try:
                effective = effective_map(m, include_link=True)
                inner += '<div class=panel><h2>Explicit central Service interval and Link quiet period inheritance</h2><p>Only the selected policy parent applies. Ordinary group membership and Site/Ping authority are unchanged. Blank interval inherits; global off stays off.</p>'
                inner += '<table><tr><th>Device</th><th>Effective seconds</th><th>Source</th><th>Link quiet period (seconds)</th><th>Link policy source</th></tr>' + ''.join(
                    f'<tr><td>{html.escape(d)}</td><td>{v["seconds"]}</td><td>{html.escape(v["source"])}</td><td>{v["link"]["seconds"]}</td><td>{html.escape(v["link"]["source"])}</td></tr>' for d,v in sorted(effective.items())) + '</table>'
                inner += '<h3>Configured policy parents</h3><table><tr><th>Scope</th><th>Target</th><th>Parent</th><th>Interval</th><th>Link quiet period</th></tr>'
                group_records = m.db.conn.execute("SELECT * FROM monitor_group_policies ORDER BY name").fetchall()
                device_records = m.db.conn.execute("SELECT * FROM monitor_device_policies ORDER BY device").fetchall()
                for records,kind,key,parent in ((group_records,"Group","name","parent_name"),(device_records,"Device","device","group_name")):
                    for record in records:
                        inner += '<tr>'+''.join('<td>'+html.escape(str(v))+'</td>' for v in (kind,record[key],record[parent] or 'None',record['interval_seconds'] or 'Inherit',record['link_delay_seconds'] if record['link_delay_seconds'] is not None else 'Inherit'))+'</tr>'
                inner += '</table>' + policy_tree(groups, all_devs, group_records, device_records)
                if _can(sess["role"], "settings"):
                    inner += '<h3>Hierarchy source and retained revision review</h3>'
                    for kind,names in (("group",[g["name"] for g in groups]),("device",all_devs)):
                        opts = ''.join(f'<option value="{html.escape(n,quote=True)}">{html.escape(n)}</option>' for n in names)
                        inner += f'<form method=get action="/groups"><input type=hidden name=policy_review value="{kind}"><label>Review {kind} policy source and history</label><select name=policy_target>{opts}</select><button>Review saved hierarchy</button></form>'
                    parents = '<option value="">No parent</option>' + ''.join(f'<option value="{html.escape(g["name"])}">{html.escape(g["name"])}</option>' for g in groups)
                    for kind,names in (("group",[g["name"] for g in groups]),("device",all_devs)):
                        opts = ''.join(f'<option value="{html.escape(n)}">{html.escape(n)}</option>' for n in names)
                        inner += (f'<form method=post action="/monitor-inheritance">{self._csrf_field()}<input type=hidden name=kind value="{kind}">'
                                  f'<label>{kind.title()}</label><select name=name>{opts}</select><label>Policy parent group</label><select name=parent>{parents}</select>'
                                  '<label>Interval seconds (blank inherits)</label><input type=number min=10 max=86400 name=seconds>'
                                  '<label>Link quiet period (blank inherits; 0 immediate)</label><input type=number min=0 max=300 name=link_delay>'
                                  '<button name=action value=preview>Preview policy edit</button><p>For a selective edit, select only fields to change:</p>'
                                  '<label><input type=checkbox name=change_field value=parent>Parent</label>'
                                  '<label><input type=checkbox name=change_field value=seconds>Interval</label>'
                                  '<label><input type=checkbox name=change_field value=link_delay>Link quiet period</label>'
                                  '<button name=action value=preview-selected>Preview selected fields</button></form>')
                    inner += (f'<h3>Reviewed typed Service Channel policy rollout</h3><p>Copy primary and limits from an existing Service Sensor to matching existing Sensors in the selected central hierarchy. This is a snapshot, not automatic inheritance. Units and definitions must match.</p><form method=post action="/monitor-inheritance">{self._csrf_field()}'
                              f'<label>Policy group</label><select name=name>{parents}</select><label>Source Sensor UUID (from Sensor Channels)</label><input name=source_id required maxlength=32><button name=action value=channel-preview>Preview Channel rollout</button></form>')
                    if channel_preview:
                        import secrets
                        token=secrets.token_urlsafe(24)
                        sess['channel_rollout_preview']={'token':token,'created':time.time(),'preview':channel_preview}
                        inner += '<h3>Review exact Channel rollout</h3><p>'+html.escape(str({k:channel_preview[k] for k in ('sensor_type','resource','primary','limits','definitions')}))+'</p><table><tr><th>Device</th><th>Prior policy</th></tr>'
                        inner += ''.join('<tr><td>'+html.escape(t['device'])+'</td><td>'+html.escape(str({'primary':t['primary'],'limits':t['limits']}))+'</td></tr>' for t in channel_preview['targets'])+'</table>'
                        inner += '<p>Skipped: '+html.escape(str(channel_preview['skipped']))+'</p>'
                        inner += f'<form method=post action="/monitor-inheritance">{self._csrf_field()}<input type=hidden name=token value="{token}"><button name=action value=channel-apply>Apply reviewed Channel rollout</button></form>'
                    from .web_local_channel_batches import panel as batch_panel
                    try:
                        inner += batch_panel(self,sess,selected=channel_batch,preview=channel_restore)
                    except (ValueError, RuntimeError):
                        inner += '<p>Local Channel batch history unavailable; verified recovery required.</p>'
                    latest = latest_revision(m)
                    if latest:
                        inner += (f'<h3>Restore latest reviewed policy change</h3><p>Target: {html.escape(latest["target"])}. Only available while the exact post-change policy and inventory remain current.</p>'
                                  f'<form method=post action="/monitor-inheritance">{self._csrf_field()}<input type=hidden name=revision value="{latest["id"]}"><button name=action value=restore-preview>Preview policy restore</button></form>')
                    if policy_preview:
                        import secrets
                        token=secrets.token_urlsafe(24)
                        sess["monitor_inheritance_preview"]={"token":token,"preview":policy_preview,"created":time.time()}
                        inner += '<h3>Review policy edit</h3><p>' + html.escape(str({k:policy_preview[k] for k in ("kind","name","parent","seconds","link_delay")})) + '</p><table><tr><th>Device</th><th>Before</th><th>After</th></tr>' + ''.join(
                            f'<tr><td>{html.escape(x["device"])}</td><td>{html.escape(str(x["before"]))}</td><td>{html.escape(str(x["after"]))}</td></tr>' for x in policy_preview['changes']) + '</table>'
                        inner += '<h3>Link quiet period changes</h3><table><tr><th>Device</th><th>Before</th><th>After</th></tr>' + ''.join(f'<tr><td>{html.escape(x["device"])}</td><td>{html.escape(str(x["before"]))}</td><td>{html.escape(str(x["after"]))}</td></tr>' for x in policy_preview['link_changes']) + '</table>'
                        inner += f'<form method=post action="/monitor-inheritance">{self._csrf_field()}<input type=hidden name=token value="{token}"><button name=action value=apply>Apply reviewed policy</button></form>'
                inner += '</div>'
            except ValueError as exc:
                inner += '<div class=panel>Inheritance unavailable: '+html.escape(str(exc))+'</div>'
        self._send(self._page("Groups", inner, sess, flash=flash))

    def _do_monitor_inheritance(self, form, sess):
        if not _can(sess["role"], "settings"):
            return self._send("Not permitted",403,"text/plain")
        import secrets
        from . import monitor_inheritance as policy
        def g(key):
            return (form.get(key) or [""])[0].strip()
        try:
            if g("action")=="channel-preview":
                return self._groups_page(sess,channel_preview=policy.preview_channel_rollout(self.manager,g("name"),g("source_id")))
            if g("action")=="channel-apply":
                pending=sess.pop('channel_rollout_preview',None)
                if not pending or not 0 <= time.time()-pending['created'] <= 600 or not secrets.compare_digest(pending['token'],g('token')):
                    raise ValueError('Preview the Channel rollout again before applying.')
                count=policy.apply_channel_rollout(self.manager,pending['preview'],sess['username'])
                return self._groups_page(sess,flash=f'Reviewed Channel rollout applied to {count} Sensors.')
            if g("action") in ("channel-history", "channel-restore-preview", "channel-restore-apply"):
                from . import local_channel_batches as batches
                if g("action")=="channel-history":
                    return self._groups_page(sess,channel_batch=batches.history(self.manager,sess['username'],g('batch_id')))
                if g("action")=="channel-restore-preview":
                    sess.pop('channel_batch_restore_preview',None)
                    return self._groups_page(sess,channel_restore=batches.preview_restore(self.manager,sess['username'],g('batch_id')))
                pending=sess.pop('channel_batch_restore_preview',None)
                if not pending or not 0 <= time.time()-pending['created'] <= 600 or not secrets.compare_digest(pending['token'],g('token')):
                    raise ValueError('Preview the Channel batch restore again before confirming.')
                count=batches.restore(self.manager,sess['username'],pending['preview'])
                return self._groups_page(sess,flash=f'Reviewed Channel batch restored for {count} Sensors.')
            if g("action")=="preview":
                seconds=int(g("seconds")) if g("seconds") else None
                args = {"link_delay":int(g("link_delay")) if g("link_delay") else None} if "link_delay" in form else {}
                result=policy.preview(self.manager,g("kind"),g("name"),g("parent"),seconds,**args)
                return self._groups_page(sess,policy_preview=result)
            if g("action")=="preview-selected":
                selected=form.get("change_field",[])
                if not selected or set(selected)-{"parent","seconds","link_delay"}:
                    raise ValueError("Select at least one supported policy field.")
                fields={k:(g(k) if k=="parent" else int(g(k)) if g(k) else None) for k in selected}
                return self._groups_page(sess,policy_preview=policy.preview_fields(self.manager,g("kind"),g("name"),fields))
            if g("action")=="restore-preview":
                result=policy.preview_restore(self.manager,int(g("revision")))
                return self._groups_page(sess,policy_preview=result)
            if g("action")!="apply":
                raise ValueError("Unknown inheritance action.")
            pending=sess.pop("monitor_inheritance_preview",None)
            if not pending or time.time()-pending["created"]>600 or not secrets.compare_digest(pending["token"],g("token")):
                raise ValueError("Preview the policy again before applying.")
            policy.apply(self.manager,pending["preview"],sess["username"])
            return self._groups_page(sess,flash="Reviewed interval policy applied.")
        except ValueError as exc:
            return self._groups_page(sess,flash=str(exc))

    def _do_group_save(self, form, sess):
        if not _can(sess["role"], "manage_devices"):
            return self._groups_page(sess, flash="Not permitted.")
        name = (form.get("name") or [""])[0].strip()
        if not name:
            return self._groups_page(sess, flash="Group name required.")
        desc = (form.get("description") or [""])[0]
        members = form.get("members") or []
        from .site_snmp_controller import write_transaction
        try:
            with write_transaction(self.manager.db.conn):
                self.manager.inv.add_group(name, desc)
                self.manager.inv.set_group_members(name, members)
                self.manager.db.audit(sess["username"], "group_save", name, f"{len(members)} members")
        except ValueError as exc:
            return self._groups_page(sess,flash=str(exc))
        return self._groups_page(sess, flash=f"Group '{name}' saved with {len(members)} members.")

    def _do_group_delete(self, form, sess):
        if not _can(sess["role"], "manage_devices"):
            return self._groups_page(sess, flash="Not permitted.")
        name = (form.get("name") or [""])[0]
        try:
            self.manager.inv.delete_group(name)
        except ValueError as exc:
            return self._groups_page(sess,flash=str(exc))
        self.manager.db.audit(sess["username"], "group_delete", name, "")
        return self._groups_page(sess, flash=f"Group '{name}' deleted.")

    def _automation_page(self, sess, flash=None):
        m = self.manager
        groups = [g["name"] for g in m.inv.groups()]
        gopts = "".join(f'<option value="{html.escape(g)}">{html.escape(g)}</option>' for g in groups)
        target_select = (f'<div class="row"><div><label>Target type</label>'
                         f'<select name=target_kind><option value=group>group</option>'
                         f'<option value=tag>tag</option><option value=device>device(s)</option>'
                         f'<option value=all>all devices</option></select></div>'
                         f'<div><label>Target value</label>'
                         f'<input name=target_value list=grouplist placeholder="group name / tag / device names">'
                         f'<datalist id=grouplist>{gopts}</datalist></div></div>')
        sections = []

        # 1) change request (operator+)
        if _can(sess["role"], "submit"):
            sections.append(
                f'<div class="panel"><h2>New change request</h2>'
                f'<p class="muted">Commands (one per line). Variables: '
                f'<code>${{NodeName}}</code>, <code>${{IP_Address}}</code>, '
                f'<code>${{Platform}}</code>. An approver reviews before it runs.</p>'
                f'<form method=post action="/request-submit">{self._csrf_field()}'
                f'<label>Title</label><input name=title placeholder="e.g. Add NTP to core switches">'
                f'{target_select}<input type=hidden name=mode value=config>'
                f'<label>Commands</label>'
                f'<textarea name=body placeholder="ntp server 10.0.0.254&#10;logging host 10.0.0.9"></textarea>'
                f'<button>Submit for approval</button></form></div>')

        # 2) ad-hoc run (approver/admin) -- no approval, audited
        if _can(sess["role"], "execute"):
            locked = "" if m.vault_ready() else ' <span class="vault-lock">vault locked \u2014 unlock first</span>'
            sections.append(
                f'<div class="panel"><h2>Run now (read-only)</h2>'
                f'<p class="muted">Runs read-only commands immediately on the selected devices. '
                f'Only <code>show</code>, <code>display</code>, <code>get</code>, or exact <code>/export</code> commands are accepted; '
                f'configuration mutation must use a change request / Structured Change approval path. Everything is audited.{locked}</p>'
                f'<form method=post action="/run-adhoc">{self._csrf_field()}'
                f'{target_select}<input type=hidden name=mode value=command>'
                f'<label>Read-only commands</label><textarea name=body placeholder="show version"></textarea>'
                f'<button {"disabled" if not m.vault_ready() else ""}>Run read-only</button></form></div>')

        # 3) saved scripts library (operator+ to author)
        if _can(sess["role"], "author_scripts"):
            srows = ""
            for sc in self.scripts.all():
                srows += (f'<tr><td><b>{html.escape(sc["name"])}</b><br>'
                          f'<span class=muted>{html.escape(sc["description"] or "")}</span></td>'
                          f'<td><pre style="margin:0;max-height:120px">{html.escape(sc["body"])}</pre></td>'
                          f'<td class=right><form method=post action="/script-delete" style="display:inline">'
                          f'{self._csrf_field()}<input type=hidden name=id value="{sc["id"]}">'
                          f'<button class=ghost style="padding:2px 8px">delete</button></form></td></tr>')
            sections.append(
                f'<div class="panel"><h2>Script library</h2>'
                f'<table><tr><th>Name</th><th>Body</th><th></th></tr>'
                f'{srows or "<tr><td colspan=3 class=muted>no saved scripts</td></tr>"}</table>'
                f'<h2 style="margin-top:16px">Save a script</h2>'
                f'<form method=post action="/script-save">{self._csrf_field()}'
                f'<div class="row"><div><label>Name</label><input name=name></div>'
                f'<div><label>Description</label><input name=description></div></div>'
                f'<label>Commands</label><textarea name=body></textarea>'
                f'<button>Save script</button></form></div>')

        if not sections:
            sections.append('<div class="panel"><p class="muted">Your role has no automation actions.</p></div>')
        self._send(self._page("Automation", "".join(sections), sess, flash=flash))

    def _do_run_adhoc(self, form, sess):
        if not _can(sess["role"], "execute"):
            return self._automation_page(sess, flash="Not permitted to run ad-hoc.")
        if not self.manager.vault_ready():
            return self._automation_page(sess, flash="Vault locked \u2014 unlock to run.")
        kind = (form.get("target_kind") or ["group"])[0]
        value = (form.get("target_value") or [""])[0].strip()
        mode = (form.get("mode") or ["command"])[0]
        body = (form.get("body") or [""])[0]
        save = (form.get("save") or [""])[0] == "1"
        if mode != "command" or save:
            return self._automation_page(
                sess, flash="Ad-hoc execution is read-only; submit network changes for approval.")
        devices = self.manager.inv.resolve_target(kind, value, only_enabled=True)
        if not devices:
            return self._automation_page(sess, flash="No devices matched that target.")
        try:
            job = self.wf.run_adhoc(devices=devices, mode=mode, body=body,
                                    run_by=sess["username"], title=f"ad-hoc {mode}", save=save)
        except (ValueError, RuntimeError) as e:
            return self._automation_page(sess, flash=f"Run failed: {e}")
        j = self.wf.get_job(job["id"])
        jr = ""
        for x in j["results"]:
            jr += (f'<tr><td>{html.escape(x["device"])}</td><td>{_ok_badge(x["ok"])}</td>'
                   f'<td><pre style="margin:0;max-height:160px">{html.escape(x["output"][:3000])}</pre></td></tr>')
        body_html = (f'<div class="panel"><h2>Ad-hoc {html.escape(mode)} \u00b7 {html.escape(j["summary"])}</h2>'
                     f'<table><tr><th>Device</th><th>Result</th><th>Output</th></tr>{jr}</table>'
                     f'<a class="btn ghost" href="/automation">Back</a></div>')
        self._send(self._page("Ad-hoc run", body_html, sess))

    def _do_script_save(self, form, sess):
        if not _can(sess["role"], "author_scripts"):
            return self._automation_page(sess, flash="Not permitted.")
        name = (form.get("name") or [""])[0].strip()
        body = (form.get("body") or [""])[0]
        if not name or not body.strip():
            return self._automation_page(sess, flash="Script name and body required.")
        self.scripts.create(name, body, description=(form.get("description") or [""])[0],
                            created_by=sess["username"])
        self.manager.db.audit(sess["username"], "script_save", name, "")
        return self._automation_page(sess, flash=f"Script '{name}' saved.")

    def _do_script_delete(self, form, sess):
        if not _can(sess["role"], "author_scripts"):
            return self._automation_page(sess, flash="Not permitted.")
        sid = int((form.get("id") or ["0"])[0] or 0)
        self.scripts.delete(sid)
        self.manager.db.audit(sess["username"], "script_delete", str(sid), "")
        return self._automation_page(sess, flash="Script deleted.")

    def _do_request_submit(self, form, sess):
        if not _can(sess["role"], "submit"):
            return self._automation_page(sess, flash="Not permitted to submit.")
        title = (form.get("title") or [""])[0].strip() or "(untitled)"
        body = (form.get("body") or [""])[0]
        tk = (form.get("target_kind") or ["group"])[0]
        tv = (form.get("target_value") or [""])[0].strip()
        mode = (form.get("mode") or ["config"])[0]
        rid = self.wf.submit(title=title, body=body, target_kind=tk,
                             target_value=tv, mode=mode, requested_by=sess["username"])
        return self._redirect(f"/request?id={rid}")

    def _requests_page(self, sess, flash=None):
        reqs = self.wf.list()
        rows = ""
        for r in reqs:
            badge = _STATUS_BADGE.get(r["status"], "b-dim")
            rows += (f'<tr><td><a href="/request?id={r["id"]}">CR#{r["id"]}</a></td>'
                     f'<td>{html.escape(r["title"])}</td>'
                     f'<td class=muted>{html.escape(r["mode"])} \u00b7 {html.escape(r["target_kind"])}:{html.escape(r["target_value"])}</td>'
                     f'<td>{html.escape(r["requested_by"])}</td>'
                     f'<td><span class="badge {badge}">{html.escape(r["status"])}</span></td>'
                     f'<td class=muted>{_fmt_ts(r["requested_ts"])}</td></tr>')
        inner = (f'<div class="panel"><table>'
                 f'<tr><th>ID</th><th>Title</th><th>Change</th><th>Requested by</th><th>Status</th><th>When</th></tr>'
                 f'{rows or "<tr><td colspan=6 class=muted>no requests</td></tr>"}</table></div>')
        self._send(self._page("Change Requests", inner, sess, flash=flash))

    def _request_page(self, q, sess):
        rid = int((q.get("id") or ["0"])[0] or 0)
        prev = self.wf.preview(rid)
        if not prev:
            return self._send(self._page("Request", '<div class="err">No such request.</div>', sess), 404)
        cr = prev["request"]
        if prev.get("automation"):
            return self._send(self._page("Change Request", self._ops_request_detail(prev, sess), sess))
        badge = _STATUS_BADGE.get(cr["status"], "b-dim")
        tgt_rows = ""
        for t in prev["targets"]:
            un = (' <span class="badge b-bad">unresolved: ' + html.escape(", ".join(t["unresolved"])) + '</span>') if t["unresolved"] else ""
            lines = html.escape("\n".join(t["lines"]))
            tgt_rows += (f'<tr><td>{html.escape(t["device"])}{un}</td>'
                         f'<td class=muted>{html.escape(t["host"])}</td>'
                         f'<td><pre style="margin:0;max-height:160px">{lines}</pre></td></tr>')
        detail = (f'<div class="panel"><h2>CR#{cr["id"]} \u00b7 {html.escape(cr["title"])} '
                  f'<span class="badge {badge}">{html.escape(cr["status"])}</span></h2>'
                  f'<table><tr><th>Mode</th><td>{html.escape(cr["mode"])}</td></tr>'
                  f'<tr><th>Target</th><td>{html.escape(cr["target_kind"])}:{html.escape(cr["target_value"])}</td></tr>'
                  f'<tr><th>Requested by</th><td>{html.escape(cr["requested_by"])} \u00b7 {_fmt_ts(cr["requested_ts"])}</td></tr>'
                  + (f'<tr><th>Reviewed by</th><td>{html.escape(cr["reviewed_by"] or "\u2014")} \u00b7 {_fmt_ts(cr["reviewed_ts"])}</td></tr>' if cr["reviewed_by"] else "")
                  + (f'<tr><th>Note</th><td>{html.escape(cr["review_note"])}</td></tr>' if cr["review_note"] else "")
                  + '</table>')
        detail += (f'<h2 style="margin-top:16px">Submitted commands</h2>'
                   f'<pre>{html.escape(cr["body"])}</pre>')
        actions = ""
        if cr["status"] == "pending" and _can(sess["role"], "approve"):
            actions = (f'<form method=post action="/request-approve" style="display:inline">'
                       f'{self._csrf_field()}<input type=hidden name=id value="{cr["id"]}">'
                       f'<button>Approve</button></form> '
                       f'<form method=post action="/request-reject" style="display:inline">'
                       f'{self._csrf_field()}<input type=hidden name=id value="{cr["id"]}">'
                       f'<input name=note placeholder="reason" style="width:200px;display:inline-block;margin:0 6px 0 12px">'
                       f'<button class=danger>Reject</button></form>')
        elif cr["status"] == "approved" and _can(sess["role"], "execute"):
            locked = not self.manager.vault_ready()
            vault_note = "" if not locked else ' <span class="vault-lock">vault locked \u2014 unlock first</span>'
            actions = (f'<form method=post action="/request-execute" style="display:inline">'
                       f'{self._csrf_field()}<input type=hidden name=id value="{cr["id"]}">'
                       f'<label style="display:inline;color:var(--text)"><input type=checkbox name=save value=1 style="width:auto"> save to startup-config</label> '
                       f'<button {"disabled" if locked else ""}>Execute now</button></form>{vault_note}')
        detail += (f'<div style="margin-top:14px">{actions}</div></div>')
        targets = (f'<div class="panel"><h2>Resolved plan \u00b7 {len(prev["targets"])} device(s)</h2>'
                   f'<table><tr><th>Device</th><th>Address</th><th>Commands to run</th></tr>'
                   f'{tgt_rows or "<tr><td colspan=3 class=muted>no matching devices</td></tr>"}</table></div>')
        job_html = ""
        if cr.get("job_id"):
            job = self.wf.get_job(cr["job_id"])
            if job:
                jr = ""
                for x in job["results"]:
                    jr += (f'<tr><td>{html.escape(x["device"])}</td>'
                           f'<td>{_ok_badge(x["ok"])}</td>'
                           f'<td><pre style="margin:0;max-height:140px">{html.escape(x["output"][:2000])}</pre></td></tr>')
                job_html = (f'<div class="panel"><h2>Execution result \u00b7 {html.escape(job["summary"])}</h2>'
                            f'<table><tr><th>Device</th><th>Result</th><th>Output</th></tr>{jr}</table></div>')
        self._send(self._page(f"CR#{cr['id']}", detail + targets + job_html, sess))

    def _do_request_action(self, form, sess, action):
        if not _can(sess["role"], "approve"):
            return self._requests_page(sess, flash="Not permitted to review requests.")
        rid = int((form.get("id") or ["0"])[0] or 0)
        try:
            if action == "approve":
                self.wf.approve(rid, sess["username"])
            else:
                self.wf.reject(rid, sess["username"], (form.get("note") or [""])[0])
        except ValueError as e:
            return self._requests_page(sess, flash=str(e))
        return self._redirect(f"/request?id={rid}")

    def _do_request_execute(self, form, sess):
        if not _can(sess["role"], "execute"):
            return self._requests_page(sess, flash="Not permitted to execute.")
        rid = int((form.get("id") or ["0"])[0] or 0)
        save = (form.get("save") or [""])[0] == "1"
        if not self.manager.vault_ready():
            return self._request_page({"id": [str(rid)]}, sess)
        try:
            self.wf.execute(rid, sess["username"], save=save)
        except (ValueError, RuntimeError) as e:
            return self._requests_page(sess, flash=f"Execute failed: {e}")
        return self._redirect(f"/request?id={rid}")

    def _notification_policy_page(self,q,sess):
        """Preview and explicitly delegated policy editing; no delivery side effect."""
        if not _can(sess["role"],"settings"):
            return self._send("Forbidden",403,"text/plain")
        if not workspaces.visible(self.manager,"alerts"):
            return self._workspace_off("alerts",sess)
        from . import notification_policy as policy, notification_receipts as receipts
        headers=[("Cache-Control","no-store")]
        body='<div class=panel><h2>Notification policy preview</h2><p>Preview does not send mail or change policy. Editing requires explicit OS delegation.</p><form method=get action="/notification-policy"><label>Existing alert ID</label><input type=number name=id min=1 max=2147483647 required><button>Preview effective policy</button></form></div>'
        body+='<div class=panel><h2>HTTPS companion delivery and email actions</h2><p>Companion delivery follows confirmed tracked SMTP. Explicit OS independent HTTPS routing uses a fixed alias or reviewed scope-inherited route plan without SMTP. No automatic replay of UNKNOWN.</p><form method=post action="/notification-policy">'+self._csrf_field()+'<label>Delivery ID</label><input type=number name=delivery min=1 max=2147483647 required><button name=action value=revoke_email_actions>Revoke unused email actions</button></form></div>'
        if getattr(self.manager.db.conn,'dialect','sqlite')=='sqlite':
            delivery_id=(q.get('delivery') or [''])[0]
            if delivery_id.isascii() and delivery_id.isdigit() and len(delivery_id)<=10:
                records=self.manager.db.conn.execute('SELECT alias,kind,state,attempts FROM notification_https_deliveries WHERE delivery_id=? ORDER BY alias LIMIT 3',(int(delivery_id),)).fetchall()
                attempts=self.manager.db.conn.execute('SELECT alias,attempt,state,status,completed_ts FROM notification_https_attempts WHERE delivery_id=? ORDER BY alias,attempt LIMIT 9',(int(delivery_id),)).fetchall()
                independent=self.manager.db.conn.execute('SELECT alias,config_proof FROM notification_https_independent WHERE delivery_id=?',(int(delivery_id),)).fetchone()
                body+='<div class=panel><h3>HTTPS submission history</h3><pre>'+html.escape(json.dumps({'independent_route':dict(independent) if independent else None,'deliveries':[dict(r) for r in records],'attempts':[dict(r) for r in attempts]},indent=2))+'</pre><p>Acceptance is endpoint response, not downstream channel delivery.</p></div>'
                from . import notification_reconciliation as reconciliation
                body+=reconciliation.https_render(self.manager.db.conn,int(delivery_id),independent,attempts,self._csrf_field())
        body+='<div class=panel><h2>Recipient submission history</h2><form method=get action="/notification-policy"><label>Delivery ID</label><input type=number name=delivery min=1 max=2147483647 required><button>View recipients</button></form><p>Accepted means submission server accepted the message, not mailbox delivery.</p></div>'
        delivery=(q.get("delivery") or [""])[0]
        if delivery:
            if not delivery.isascii() or not delivery.isdigit() or len(delivery)>10 or not 1<=int(delivery)<=2147483647:
                return self._send("Invalid delivery ID",400,"text/plain",headers=headers)
            from . import notification_reconciliation as reconciliation
            body+=reconciliation.render_legacy(self.manager.db.conn,int(delivery))
            rows=receipts.records(self.manager.db.conn,int(delivery))
            body+='<div class=panel><table><tr><th>Recipient</th><th>Submission state</th><th>Attempts</th><th>SMTP code</th></tr>'+''.join(
                f'<tr><td>{html.escape(r["recipient"])}</td><td>{html.escape(r["state"])}</td><td>{r["attempts"]}</td><td>{r["smtp_code"] if r["smtp_code"] is not None else "—"}</td></tr>' for r in rows[:32])+'</table>'+('' if rows else '<p>No individual receipt evidence.</p>')+'</div>'
            if rows:
                attempts=self.manager.db.conn.execute("SELECT * FROM notification_recipient_attempts WHERE delivery_id=? ORDER BY attempt DESC,recipient LIMIT 65",(int(delivery),)).fetchall()
                body+='<div class=panel><h3>Most recent submission attempts (64)</h3><table><tr><th>Recipient</th><th>Attempt</th><th>Admitted</th><th>Completed</th><th>Outcome</th><th>SMTP code</th></tr>'+''.join(
                    f'<tr><td>{html.escape(r["recipient"])}</td><td>{r["attempt"]}</td><td>{_fmt_ts(r["admitted_ts"])}</td><td>{_fmt_ts(r["completed_ts"]) if r["completed_ts"] is not None else "Unknown"}</td><td>{html.escape(r["state"])}</td><td>{r["smtp_code"] if r["smtp_code"] is not None else "—"}</td></tr>' for r in attempts[:64])+'</table>'+('<p>Older attempts retained; display truncated.</p>' if len(attempts)>64 else '')+'</div>'

                from . import notification_reconciliation as reconciliation
                body+=reconciliation.render(self.manager.db.conn,int(delivery),attempts,self._csrf_field())

        try:
            config=policy.read(self.manager.settings,self.manager.db.conn)
            if policy.web_enabled() and getattr(self.manager.db.conn,"dialect","sqlite")=="sqlite":
                raw,revision=policy._authority(self.manager.settings,self.manager.db.conn)
                body+=('<div class=panel><h2>Review and edit notification policy</h2>'
                    '<p>OS administrator has delegated policy editing. SMTP allow-list remains authoritative. No mail is sent by this form.</p>'
                    f'<p>Current authority: {html.escape(revision)}</p><form method=post action="/notification-policy">{self._csrf_field()}'
                    f'<label>Policy JSON</label><textarea name=policy rows=18 maxlength=16384 required>{html.escape(json.dumps(json.loads(raw),indent=2,ensure_ascii=True))}</textarea>'
                    '<button name=action value=review>Review policy</button></form></div>')
                from . import notification_rotation_web as rotation_web
                body+=rotation_web.editor(self.manager,raw,revision,self._csrf_field())
                from . import notification_escalation_web
                body+=notification_escalation_web.editor(self.manager,raw,revision,self._csrf_field())
                from . import notification_schedule_web
                body+=notification_schedule_web.editor(self.manager,raw,revision,self._csrf_field())
                entries=json.loads(raw).get('scope_overrides',[])
                if entries:
                    options=''.join(f'<option value="{i}">'+html.escape(entry['scope']+' / '+entry['target'])+'</option>' for i,entry in enumerate(entries))
                    body+='<div class=panel><h3>Edit an existing scoped rotation or escalation</h3><form method=get action="/notification-policy"><select name=scope_index>'+options+'</select><button>Open scoped editors</button></form></div>'
                    index=(q.get('scope_index') or [''])[0]
                    if index.isascii() and index.isdigit() and len(index)<=2 and int(index)<len(entries):
                        body+=rotation_web.editor(self.manager,raw,revision,self._csrf_field(),int(index))
                        body+=notification_escalation_web.editor(self.manager,raw,revision,self._csrf_field(),int(index))
                revisions=self.manager.db.conn.execute("SELECT revision,actor,created_ts,body_digest FROM notification_policy_revisions ORDER BY revision DESC LIMIT 20").fetchall()
                retained_count=self.manager.db.conn.execute("SELECT COUNT(*) AS n FROM notification_policy_revisions").fetchone()["n"]
                body+=f'<p>Retained policy revisions: {retained_count}. Keep the latest 128 and older referenced revisions. Cleanup is bounded and refused if historical references cannot be established.</p>'
                body+='<div class=panel><h2>Recent policy revisions</h2><table><tr><th>Revision</th><th>Actor</th><th>Saved</th><th>Digest</th></tr>'+''.join(f'<tr><td>{r["revision"]}</td><td>{html.escape(r["actor"])}</td><td>{_fmt_ts(r["created_ts"])}</td><td>{html.escape(r["body_digest"])}</td></tr>' for r in revisions)+'</table></div>' 
            if config is None:
                body+='<p>Optional policy is off; legacy routing remains active.</p>' 
            elif getattr(self.manager.db.conn,"dialect","sqlite")!="sqlite":
                body+='<p>Optional policy unsupported on this database; delivery deferred.</p>'
            else:
                body+=f'<p>Timezone: {html.escape(config["timezone"])}; weekly shifts: {len(config["shifts"])}; holiday overrides: {len(config["holidays"])}; scoped overrides: {len(config["scoped"])}.</p>'
                raw=(q.get("id") or [""])[0]
                if raw:
                    if not raw.isascii() or not raw.isdigit() or len(raw)>10 or not 1<=int(raw)<=2147483647:
                        return self._send("Invalid alert ID",400,"text/plain",headers=headers)
                    alert=self.manager.alert_lifecycle.get(int(raw))
                    if not alert:
                        return self._send("Alert not found",404,"text/plain",headers=headers)
                    effective=policy.effective(self.manager,config,alert)
                    now=time.time()
                    recipients,label=policy.route(effective,"ALERT_OPEN",now)
                    sources=effective.get("scope_sources",{})
                    bindings=policy.bindings_for_alert(self.manager,alert)
                    if policy.web_enabled():
                        body+='<div class=panel><h3>Current exact scope identities</h3><p>Use a current scope, target and binding in scope_overrides. A stale binding never transfers authority.</p><pre>'+html.escape(json.dumps([dict(scope=k,target=t,binding=b) for k,t,b in bindings],indent=2))+'</pre></div>'
                    opening=policy._latest_open(self.manager.db.conn,alert["id"])
                    verdict=policy.down_delay(self.manager.alert_lifecycle,alert,now,effective["down_delay_seconds"],since=opening["created_ts"] if opening else None)
                    body+=('<div class=panel><h2>Effective policy now</h2>'
                        f'<p>Alert #{alert["id"]} · {html.escape(alert["device"])} · {html.escape(alert["state"])}</p>'
                        f'<p>Down delay: {effective["down_delay_seconds"]} seconds ({html.escape(sources.get("down_delay_seconds","global"))}); evidence: {html.escape(verdict)}.</p>'
                        f'<p>Fallback source: {html.escape(sources.get("fallback","global"))}.</p>'
                        f'<p>Recovery delay: {effective["recovery_delay_seconds"]} seconds; repeat: {effective["repeat_seconds"]}; max repeats: {effective["max_repeats"]}; escalation: {effective["escalation_seconds"]}; timezone: {html.escape(effective["timezone"])}.</p>'
                        f'<p>Effective field origins: {html.escape(json.dumps(sources,sort_keys=True))}.</p>' 
                        f'<p>Opening route (SMTP policy preview only): {html.escape(label)}; recipients: {html.escape(", ".join(recipients) or "None — deferred")}.</p>'
                        '<p>Preview only; maintenance, notification pauses, current state, queue deadline and authorization are rechecked by the delivery path. No delivery guarantee.</p></div>')
                    from . import notification_escalation_web
                    body+=notification_escalation_web.route_review(effective,recipients,label,opening,alert["state"],
                        bool(self.manager.settings.get("operational_notifications_enabled")))
        except (ValueError,TypeError,RecursionError,OverflowError):
            body+='<p>Notification policy or scope invalid; delivery deferred. Review OS configuration.</p>'
        return self._send(self._page("Notification policy",body,sess),headers=headers)

    def _stage_duty_review(self,sess,inputs,digest):
        # A preview ticket is not a policy review stamp or an approval token.
        # Keep only one request-local proposal per existing authenticated session.
        sid,current=self._session()
        with _SESSIONS_LOCK:
            if current is not sess or _SESSIONS.get(sid) is not sess or sess.get("role")!="admin":
                raise ValueError("Session changed; preview again.")
            sess.pop("duty_policy_handoff",None)
            if digest is None:
                return None
            token=secrets.token_hex(32)
            sess["duty_policy_handoff"]=(token,time.monotonic()+300,inputs,digest)
            return token

    def _consume_duty_review(self,form,sess):
        import sqlite3
        from . import duty_policy_draft
        if set(form)!={"csrf","action","ticket"} or any(len(v)!=1 for v in form.values()) or form["action"]!=["policy-handoff"]:
            raise ValueError("Invalid duty review handoff form.")
        sid,current=self._session()
        with _SESSIONS_LOCK:
            if current is not sess or _SESSIONS.get(sid) is not sess or sess.get("role")!="admin":
                raise ValueError("Session changed; preview again.")
            ticket=sess.get("duty_policy_handoff")
            if not ticket or not secrets.compare_digest(form["ticket"][0],ticket[0]) or time.monotonic()>=ticket[1]:
                raise ValueError("Duty review handoff expired or not authorized in this session.")
            sess.pop("duty_policy_handoff",None)
            prior=sess.get("notification_policy_review")
        try:
            reviewed=duty_policy_draft.formal_review(self.manager,sess["username"],ticket[2],ticket[3])
        except (PermissionError,RuntimeError,sqlite3.Error):
            raise ValueError("Duty review unavailable; preview again.") from None
        return reviewed,prior,(ticket[2],ticket[3])

    def _notification_policy_action(self,form,sess,*,duty_handoff=False):
        from . import notification_policy as policy
        headers=[("Cache-Control","no-store")]
        if sess.get("role")!="admin":
            return self._send("Forbidden",403,"text/plain",headers=headers)
        if not workspaces.visible(self.manager,"alerts"):
            return self._workspace_off("alerts",sess)
        try:
            if form.get("action")==["revoke_email_actions"]:
                from . import notification_email_actions
                if set(form)!={"csrf","action","delivery"} or any(len(v)!=1 for v in form.values()) or not form["delivery"][0].isascii() or not form["delivery"][0].isdigit() or len(form["delivery"][0])>10:
                    raise ValueError("Invalid delivery identity")
                notification_email_actions.revoke(self.manager,int(form["delivery"][0]),sess)
                return self._send(self._page("Email actions revoked",'<p>Unused email actions revoked.</p><a href="/notification-policy">Return to policy</a>',sess),headers=headers)
            if form.get("action") in (["https_observation"],["https_incomplete_observation"]):
                from . import notification_reconciliation as reconciliation
                delivery_id=reconciliation.https_submit(self.manager,form,sess["username"])
                return self._send(self._page("Observation recorded",f'<p>Operator observation recorded; HTTPS state unchanged.</p><a href="/notification-policy?delivery={delivery_id}">Return to delivery</a>',sess),headers=headers)
            if form.get("action") in (["unknown_observation"],["incomplete_observation"]):
                from . import notification_reconciliation as reconciliation
                delivery_id=reconciliation.submit(self.manager,form,sess["username"])
                return self._send(self._page("Observation recorded",f'<p>Operator observation recorded; SMTP state unchanged.</p><a href="/notification-policy?delivery={delivery_id}">Return to delivery</a>',sess),headers=headers)
            duty_reviewed=None
            if duty_handoff:
                duty_reviewed,prior_review,duty_source=self._consume_duty_review(form,sess)
                raw,_,base_revision=duty_reviewed
                form={"csrf":form.get("csrf",[]),"action":["review"],"policy":[raw]}
            elif form.get("action")==["schedule_review"]:
                from . import notification_schedule_web
                raw,base_revision=notification_schedule_web.proposal(self.manager,form)
                form={"csrf":form.get("csrf",[]),"action":["review"],"policy":[raw]}
            elif form.get("action")==["escalation_review"]:
                from . import notification_escalation_web
                raw,base_revision=notification_escalation_web.proposal(self.manager,form)
                form={"csrf":form.get("csrf",[]),"action":["review"],"policy":[raw]}
            elif form.get("action")==["rotation_review"]:
                from . import notification_rotation_web as rotation_web
                raw,base_revision=rotation_web.proposal(self.manager,form)
                form={"csrf":form.get("csrf",[]),"action":["review"],"policy":[raw]}
            else:
                base_revision=None
            if any(len(v)!=1 for v in form.values()) or set(form)-{"csrf","action","policy","review"}:
                raise ValueError("Invalid notification policy form.")
            action=(form.get("action") or [""])[0]
            raw=(form.get("policy") or [""])[0]
            if action=="review" and "review" not in form:
                body,stamp,revision=duty_reviewed if duty_handoff else policy.review(self.manager,raw)
                if base_revision is not None and revision!=base_revision:
                    raise ValueError("Policy editor is stale; reopen policy.")
                rendered=html.escape(json.dumps(json.loads(body),indent=2,ensure_ascii=True))
                token=secrets.token_hex(32)
                if duty_handoff and not workspaces.visible(self.manager,"alerts"):
                    raise ValueError("Alerts workspace changed; preview again.")
                sid,current=self._session()
                with _SESSIONS_LOCK:
                    if current is not sess or _SESSIONS.get(sid) is not sess or sess.get("role")!="admin":
                        raise ValueError("Session changed; review again.")
                    if duty_handoff and (sess.get("notification_policy_review") is not prior_review or "duty_policy_handoff" in sess):
                        raise ValueError("Another review changed this session; preview again.")
                    sess["notification_policy_review"]=(token,stamp,time.monotonic()+300) + ((duty_source,) if duty_handoff else ())
                origin=('<p>From local duty planning: explicit human policy review only. No policy saved and no notification sent. '
                        'A separate manual Save rechecks the exact duty source and policy authority before committing. '
                        'Downstream HTTPS and escalation effects have not been evaluated.</p>') if duty_handoff else ''
                page=('<div class=panel><h2>Confirm reviewed notification policy</h2>'
                      f'<p>Previous authority: {html.escape(revision)}</p>{origin}<pre>{rendered}</pre>'
                      f'<form method=post action="/notification-policy">{self._csrf_field()}'
                      f'<input type=hidden name=review value="{token}">'
                      f'<textarea name=policy hidden>{html.escape(body)}</textarea>'
                      '<button name=action value=save>Save reviewed policy</button></form></div>')
                return self._send(self._page("Review notification policy",page,sess),headers=headers)
            if action=="save":
                token=(form.get("review") or [""])[0]
                sid,current=self._session()
                with _SESSIONS_LOCK:
                    if current is not sess or _SESSIONS.get(sid) is not sess or sess.get("role")!="admin":
                        raise ValueError("Session changed; review again.")
                    reviewed=sess.get("notification_policy_review")
                    if not reviewed or not secrets.compare_digest(token,reviewed[0]) or time.monotonic()>=reviewed[2]:
                        raise ValueError("Review expired or not authorized in this session.")
                    sess.pop("notification_policy_review",None)
                if len(reviewed)==4:
                    from . import duty_policy_draft
                    inputs,proposal_digest=reviewed[3]
                    revision=duty_policy_draft.save_reviewed_duty(self.manager,sess["username"],raw,reviewed[1],reviewed[2],inputs,proposal_digest)
                elif len(reviewed)==3:
                    revision=policy.save(self.manager,raw,reviewed[1],sess["username"])
                else:
                    raise ValueError("Review expired or invalid; review again.")
                return self._send(self._page("Notification policy saved",f'<p>Saved revision {revision}.</p><a href="/notification-policy">Return to policy</a>',sess),headers=headers)
            raise ValueError("Review notification policy before saving.")
        except (ValueError,TypeError,RecursionError,OverflowError) as exc:
            return self._send(self._page("Notification policy refused",'<p>'+html.escape(str(exc)[:500])+'</p>',sess),400,headers=headers)

    def _alerts_page(self, q, sess, flash=None, group_preview=None):
        from . import monitor as _mon
        m = self.manager
        life = m.alert_lifecycle
        can_write = sess.get("role") in {"operator", "approver", "admin"}
        can_manage = _can(sess["role"], "settings")
        view = str((q.get("view") or ["overview"])[0] or "overview").lower()
        if view not in {"overview", "active", "maintenance", "reports", "legacy"}:
            view = "overview"
        incident_tab = ('<a class="tab" href="/incidents">Incidents</a>'
                        if workspaces.visible(m, "incidents") else "")
        tabs = (
            '<div class="tabs">'
            f'<a class="tab {"active" if view=="overview" else ""}" href="/alerts">Overview</a>'
            f'<a class="tab {"active" if view=="active" else ""}" href="/alerts?view=active">Active Alerts</a>'
            '<a class="tab" href="/events">Events</a>'
            f'{incident_tab}'
            + ('<a class="tab" href="/notification-policy">Notification policy</a>' if can_manage else '')
            + f'<a class="tab {"active" if view=="maintenance" else ""}" href="/alerts?view=maintenance">Maintenance</a>'
            f'<a class="tab {"active" if view=="reports" else ""}" href="/alerts?view=reports">Reports</a>'
            f'<a class="tab {"active" if view=="legacy" else ""}" href="/alerts?view=legacy">Legacy history</a>'
            '</div>')
        from .monitor_diagnostics import public_alerts
        alerts = public_alerts(m,life.list(limit=1000))
        open_alerts = [a for a in alerts if a["state"] in {"OPEN", "ACKNOWLEDGED"}]
        resolved = [a for a in alerts if a["state"] == "RESOLVED"]
        events = m.events.list(limit=2000)
        suppressed = sum(1 for e in events if e.get("suppressed"))
        maint_active = life.maintenance(active_only=True)
        cards = (
            '<div class="sensor-grid">'
            f'<div class="sensor-card {"bad" if open_alerts else "ok"}"><div class="sensor-head"><span class="sensor-dot"></span>Active alerts</div><div class="sensor-value">{len(open_alerts)}</div><div class="sensor-detail">active monitoring alerts</div></div>'
            f'<div class="sensor-card ok"><div class="sensor-head"><span class="sensor-dot"></span>Events</div><div class="sensor-value">{len(events)}</div><div class="sensor-detail">normalized evidence rows</div></div>'
            f'<div class="sensor-card {"warn" if suppressed else "ok"}"><div class="sensor-head"><span class="sensor-dot"></span>Suppressed events</div><div class="sensor-value">{suppressed}</div><div class="sensor-detail">dependency suppression preserved</div></div>'
            f'<div class="sensor-card {"warn" if maint_active else "ok"}"><div class="sensor-head"><span class="sensor-dot"></span>Maintenance</div><div class="sensor-value">{len(maint_active)}</div><div class="sensor-detail">active windows</div></div>'
            '</div>')

        def alert_table(rows, title):
            body = []
            for a in rows:
                actions = ""
                if can_write and a["state"] != "RESOLVED":
                    if a["state"] == "OPEN":
                        actions += (f'<form method=post action="/op-alert-action" class="inline-form">{self._csrf_field()}'
                                    f'<input type=hidden name=id value="{a["id"]}"><input type=hidden name=action value=ack><button class=ghost>Acknowledge</button></form> ')
                    actions += (f'<form method=post action="/op-alert-action" class="inline-form">{self._csrf_field()}'
                                f'<input type=hidden name=id value="{a["id"]}"><input type=hidden name=action value=resolve><button class=ghost>Resolve</button></form>')
                body.append(f'<tr><td>#{a["id"]}</td><td><span class="badge {"b-bad" if a["severity"] in {"CRITICAL","MAJOR","ERROR"} else "b-chg"}">{html.escape(a["severity"])}</span></td><td>{html.escape(a["state"])}</td><td>{html.escape(a["device"] or "-")}</td><td>{html.escape(a["event_type"])}</td><td>{a["event_count"]}</td><td>{html.escape(a["message"])}</td><td>{actions}</td></tr>')
            return (f'<div class="panel"><h2>{html.escape(title)}</h2><div class="table-wrap"><table><tr><th>ID</th><th>Severity</th><th>State</th><th>Device</th><th>Event</th><th>Count</th><th>Message</th><th>Actions</th></tr>{"".join(body) or "<tr><td colspan=8 class=muted>None.</td></tr>"}</table></div></div>')

        body = tabs
        if view == "active":
            body += ('<div class="panel"><p class="muted">Each monitored condition has one alert. A worsening condition updates that alert; recovery can resolve it automatically.</p></div>'
                     + alert_table(open_alerts, f"Active Alerts · {len(open_alerts)}"))
        elif view == "maintenance":
            windows = life.maintenance(False); now = time.time(); rows=[]
            for w in windows[:200]:
                active = not w.get("cancelled_ts") and w["start_ts"] <= now < w["end_ts"]
                cancel = ""
                if can_write and not w.get("cancelled_ts") and w["end_ts"]+int(w.get("recovery_seconds") or 0)>now:
                    cancel = f'<form method=post action="/maintenance-cancel" class="inline-form">{self._csrf_field()}<input type=hidden name=id value="{w["id"]}"><button class=ghost>Cancel</button></form>'
                rows.append(f'<tr><td>#{w["id"]}</td><td>{html.escape(w["name"])}</td><td>{html.escape(w["device"] or "all")}<br>{html.escape("Reviewed group: "+w["policy_group"]) if w.get("policy_group") else ""}</td><td>{_fmt_ts(w["start_ts"])}</td><td>{_fmt_ts(w["end_ts"])}</td><td>{html.escape(w.get("created_by") or "—")}<br>{html.escape(w.get("reason") or "—")}<br>Recovery wait: {int(w.get("recovery_seconds") or 0)} s</td><td><span class="badge {"b-ok" if active else "b-dim"}">{"active" if active else "inactive"}</span></td><td>{cancel}</td></tr>')
            body += f'<div class="panel"><h2>Maintenance windows</h2><div class="table-wrap"><table><tr><th>ID</th><th>Name</th><th>Device</th><th>Start</th><th>End</th><th>Reason / actor / wait</th><th>State</th><th></th></tr>{"".join(rows) or "<tr><td colspan=8 class=muted>None.</td></tr>"}</table></div></div>'
            if can_write:
                devopts='<option value="">all devices</option>'+''.join(f'<option value="{html.escape(d["name"])}">{html.escape(d["name"])}</option>' for d in m.inv.all())
                body += (f'<div class="panel"><h3>Add maintenance window</h3><form method=post action="/maintenance-add">{self._csrf_field()}<div class=row><div><label>Name</label><input name=name required></div><div><label>Device</label><select name=device>{devopts}</select></div><div><label>Minutes</label><input name=minutes value=60></div><div><label>Reason</label><input name=reason></div><div><label>Recovery wait (seconds; 0–3600)</label><input type=number name=recovery_seconds min=0 max=3600 value=0></div></div><p>Maintenance suppresses new alerts; collection continues. Optional wait is for named central Ping/Service only, and requires a fresh post-wait observation.</p><button>Add maintenance</button> <button name=quick_minutes value=5>5 minutes</button> <button name=quick_minutes value=60>60 minutes</button> <button name=quick_minutes value=1440>24 hours</button></form></div>')
            if can_manage and optional_features.enabled(m,"policy_inheritance"):
                groupopts=''.join(f'<option value="{html.escape(g["name"])}">{html.escape(g["name"])}</option>' for g in m.inv.groups())
                body += (f'<div class=panel><h3>Reviewed group maintenance</h3><p>Selected policy ancestry only; exact enabled central devices, no automatic expansion.</p><form method=post action="/maintenance-add">{self._csrf_field()}'
                         f'<label>Policy group</label><select name=group>{groupopts}</select><label>Name</label><input name=name required maxlength=160>'
                         '<label>Minutes (1–1440)</label><input type=number name=minutes min=1 max=1440 value=60><label>Reason</label><input name=reason required maxlength=1024>'
                         '<label>Scheduled start (UTC; leave both starts blank for immediate maintenance)</label><input type=datetime-local name=start_utc><p>Or choose a finite local-time schedule (leave UTC start blank).</p><label>Local start</label><input type=datetime-local name=start_local><label>IANA zone</label><input name=schedule_zone value=Asia/Taipei maxlength=100><label>Weekly occurrences (1–4)</label><input type=number min=1 max=4 name=weeks value=1><button name=action value=group-preview>Preview maintenance scope</button></form></div>')
                if group_preview:
                    import secrets
                    token=secrets.token_urlsafe(24)
                    sess['group_maintenance_preview']={'token':token,'approved':group_preview}
                    body += '<div class=panel><h3>Review group maintenance</h3><p>'+html.escape(str({k:group_preview[k] for k in ('group','name','minutes','reason')}))+'</p><p>Start: '+html.escape('; '.join((time.strftime('%Y-%m-%d %H:%M UTC',time.gmtime(ts))+' to '+time.strftime('%Y-%m-%d %H:%M UTC',time.gmtime(ts+group_preview['minutes']*60))) if ts is not None else 'Immediately on confirmation' for ts in group_preview['starts']))+'</p><p>Schedule: '+html.escape(str(group_preview['schedule'] or 'Single window'))+'</p><ul>'
                    body += ''.join('<li>'+html.escape(t['device']+' — '+t['host'])+'</li>' for t in group_preview['targets'])+'</ul>'
                    body += f'<form method=post action="/maintenance-add">{self._csrf_field()}<input type=hidden name=token value="{token}"><button name=action value=group-apply>Apply exact reviewed scope</button></form></div>'
        elif view == "reports":
            schedules = life.report_schedules(); rows = []
            for item in schedules:
                actions = ""
                if can_write:
                    next_action = "disable" if item["enabled"] else "enable"
                    actions = (f'<form method=post action="/report-schedule-action" class="inline-form">{self._csrf_field()}'
                               f'<input type=hidden name=id value="{item["id"]}"><input type=hidden name=action value=run><button class=ghost>Run now</button></form> '
                               f'<form method=post action="/report-schedule-action" class="inline-form">{self._csrf_field()}'
                               f'<input type=hidden name=id value="{item["id"]}"><input type=hidden name=action value="{next_action}"><button class=ghost>{"Disable" if item["enabled"] else "Enable"}</button></form>')
                rows.append(f'<tr><td>#{item["id"]}</td><td>{html.escape(item["name"])}</td><td>{"on" if item["enabled"] else "off"}</td><td>{item["interval_seconds"]}s</td><td>{item["lookback_hours"]}h</td><td>{_fmt_ts(item["next_run_ts"])}</td><td>{actions}</td></tr>')
            body += f'<div class="panel"><h2>Operational report schedules</h2><p class=muted>Create and manage scheduled monitoring summary reports here.</p><div class="table-wrap"><table><tr><th>ID</th><th>Name</th><th>State</th><th>Interval</th><th>Lookback</th><th>Next run</th><th>Actions</th></tr>{"".join(rows) or "<tr><td colspan=7 class=muted>No schedules.</td></tr>"}</table></div></div>'
            if can_write:
                body += (f'<div class="panel"><h3>Add report schedule</h3><form method=post action="/report-schedule-add">{self._csrf_field()}'
                         f'<div class=row><div><label>Name</label><input name=name required></div><div><label>Interval seconds</label><input name=interval_seconds value=86400></div><div><label>Lookback hours</label><input name=lookback_hours value=24></div></div><button>Add schedule</button></form></div>')
        elif view == "legacy":
            legacy = m.db.alerts(limit=200)
            rows = ''.join(f'<tr><td>#{a["id"]}</td><td>{html.escape(a["state"])}</td><td>{html.escape(a["severity"])}</td><td>{html.escape(a["device"])}</td><td>{html.escape(a["message"])}</td><td>{_fmt_ts(a["last_ts"])}</td></tr>' for a in legacy)
            body += ('<div class="panel"><h2>Legacy monitor alert history</h2><p class="muted">Previous monitoring alerts are kept here for reference only. New alerts appear under Active Alerts; existing alert rules still set monitoring thresholds.</p>'
                     f'<div class="table-wrap"><table><tr><th>ID</th><th>State</th><th>Severity</th><th>Device</th><th>Message</th><th>Last seen</th></tr>{rows or "<tr><td colspan=6 class=muted>No legacy rows.</td></tr>"}</table></div></div>')
        else:
            body += ('<div class="panel"><h2>Unified Alert Plane</h2><p class="muted">Sensor transitions and normalized cross-domain events feed the operational alert lifecycle. Legacy monitor alert rows remain readable, but new service/HTTP/TLS alerting is authoritative here.</p></div>'
                     + cards + alert_table(open_alerts[:20], "Current operational alerts"))
            rules = m.db.rules(); rulerows=""
            for r in rules:
                state = '<span class="badge b-ok">on</span>' if r["enabled"] else '<span class="badge b-dim">off</span>'
                delete = ""
                if can_manage:
                    delete = f'<form method=post action="/alert-rule-delete" class="inline-form" data-confirm="Delete this alert rule?">{self._csrf_field()}<input type=hidden name=id value="{r["id"]}"><button class=ghost>delete</button></form>'
                rulerows += f'<tr><td>{html.escape(r["name"])}</td><td>{html.escape(r["device"] or "all")}</td><td>{html.escape(r["metric"])} {html.escape(r["op"])} {html.escape(r["threshold"])}</td><td>{html.escape(r["target"] or "any")}</td><td>{html.escape(r["severity"])}</td><td>{state}</td><td>{delete}</td></tr>'
            body += f'<div class="panel"><h2>Service / application monitor rules</h2><p class="muted">These existing rules now set Sensor severity thresholds; they do not write a second legacy alert lifecycle.</p><div class="table-wrap"><table><tr><th>Name</th><th>Device</th><th>Condition</th><th>Target</th><th>Severity</th><th>State</th><th></th></tr>{rulerows or "<tr><td colspan=7 class=muted>No rules yet.</td></tr>"}</table></div></div>'
            if can_manage:
                devopts = '<option value="">all devices</option>' + ''.join(f'<option value="{html.escape(d["name"])}">{html.escape(d["name"])}</option>' for d in m.inv.all())
                metopts = ''.join(f'<option value="{v}">{html.escape(lbl)}</option>' for v,lbl in _mon.METRIC_LABELS)
                opts_json = json.dumps(_mon.OPS_BY_METRIC)
                body += (f'<div class="panel"><h2>New monitor rule</h2><form method=post action="/alert-rule-add">{self._csrf_field()}<div class=row><div><label>Name</label><input name=name required></div><div><label>Device</label><select name=device>{devopts}</select></div><div><label>Severity</label><select name=severity><option value=high>high</option><option value=medium selected>medium</option><option value=low>low</option></select></div></div><div class=row><div><label>Monitor</label><select name=metric id=metric>{metopts}</select></div><div><label>Condition</label><select name=op id=op></select></div><div><label>Threshold</label><input name=threshold id=threshold></div><div><label>Target</label><input name=target placeholder="blank = any"></div></div><button>Create rule</button></form><script>(function(){{var OPS={opts_json},m=document.getElementById("metric"),o=document.getElementById("op");function u(){{o.innerHTML="";(OPS[m.value]||[]).forEach(function(x){{var e=document.createElement("option");e.value=x;e.textContent=x;o.appendChild(e);}});}}m.addEventListener("change",u);u();}})();</script></div>')
            if resolved:
                body += alert_table(resolved[:10], "Recently resolved")
        self._send(self._page("Alerts", body, sess, flash))

    def _do_alert_rule_add(self, form, sess):
        if not _can(sess["role"], "settings"):
            return self._alerts_page({}, sess, flash="Not permitted.")
        def g(k, d=""):
            return (form.get(k) or [d])[0].strip()
        name = g("name")
        metric = g("metric")
        if not name or metric not in ("port_state","http_status","response_time","tls_expiry","tls_valid"):
            return self._alerts_page({}, sess, flash="Name and a valid monitor are required.")
        self.manager.db.add_rule(name, g("device"), metric, g("target"),
                                 g("op") or "is", g("threshold"), g("severity") or "medium")
        self.manager.db.audit(sess["username"], "alert_rule_add", name, metric)
        return self._redirect("/alerts")

    def _do_alert_rule_delete(self, form, sess):
        if not _can(sess["role"], "settings"):
            return self._alerts_page({}, sess, flash="Not permitted.")
        try:
            self.manager.db.delete_rule(int((form.get("id") or ["0"])[0]))
        except ValueError:
            pass
        return self._redirect("/alerts")

    def _do_smtp_test(self, form, sess):
        if not _can(sess["role"], "settings"):
            return self._settings_page_v2(sess, q={"section": ["email"]}, flash="Not permitted.")
        from . import mailer
        pw, tok = mailer.resolve_auth(self.manager)
        ok, msg = mailer.send_mail(self.manager.settings,
                                   "NetConfig SMTP test",
                                   "This is a test email from NetConfig alerts.",
                                   password=pw, oauth_token=tok)
        return self._settings_page_v2(
            sess, q={"section": ["email"]},
            flash=("Test email " + ("sent: " if ok else "failed: ") + msg))

    def _do_oauth_test(self, form, sess):
        if not _can(sess["role"], "settings"):
            return self._settings_page_v2(sess, q={"section": ["email"]}, flash="Not permitted.")
        from . import oauth
        secret = None
        try:
            if self.manager.vault_ready():
                secret = self.manager.vault.get_secret(oauth.O365_SECRET).get("client_secret")
        except Exception:
            secret = None
        if not self.manager.vault_ready():
            return self._settings_page_v2(
                sess, q={"section": ["email"]},
                flash="Unlock the vault first (the client secret is stored there).")
        tok, err = oauth.get_token(self.manager.settings, secret, use_cache=False)
        if tok:
            msg = "O365 OAuth OK \u2014 access token acquired from Entra."
        else:
            msg = "O365 OAuth failed: " + (err or "unknown error")
        return self._settings_page_v2(sess, q={"section": ["email"]}, flash=msg)


    def _compliance_page(self, q, sess, flash=None):
        standard = (q.get("standard") or [""])[0] or None
        selected_device = (q.get("device") or [""])[0].strip()
        m = self.manager
        stds = _compliance.standards()
        sel = "".join(
            f'<option value="{html.escape(s)}"{" selected" if s==standard else ""}>{html.escape(s)}</option>'
            for s in stds)
        controls = ('<div class="panel"><h2>Run audit</h2><p class="muted">Viewers can read the latest results; '
                    'an operator, approver or administrator starts a new audit.</p></div>') if not _can(sess["role"], "collect") else (
                    f'<div class="panel"><h2>Run audit</h2>'
                    f'<form method=post action="/compliance-run" class="row">{self._csrf_field()}'
                    f'<div><label>Standard</label><select name=standard>'
                    f'<option value="">All standards</option>{sel}</select></div>'
                    f'<div style="flex:0;align-self:end"><button>Run compliance audit</button></div>'
                    f'<div style="flex:0;align-self:end"><button name="mode" value="saved-config">Audit saved configurations only</button></div>'
                    f'</form><p class="muted" style="margin-top:8px">Audits stored configs '
                    f'(collect devices first). Starter rule packs \u2014 extend for your estate.</p></div>')
        if sess["role"] == "admin":
            controls += '<div class="panel"><h2>Offline product support review</h2><p>Compare manually supplied product support dates without external access.</p><a class="btn" href="/compliance-lifecycle-review">Open offline review</a></div>'
        last = m.db.conn.execute(
            "SELECT * FROM compliance_runs ORDER BY ts DESC LIMIT 1").fetchone()
        report_html = ""
        if last:
            try:
                rep = json.loads(last["report"])
            except (ValueError, TypeError):
                rep = None
            saved = _compliance.saved_report_summary(rep)
            if saved is None:
                return self._send(self._page("Compliance", controls + '<div class="panel"><h2>Not fully evaluated</h2>'
                                  '<p>Saved audit report unavailable or inconsistent.</p></div>', sess, flash=flash))
            t = saved["totals"]
            summary = (f'<div class="panel"><h2>Last audit · {html.escape(last["standard"] or "all")} '
                       f'· {_fmt_ts(last["ts"])}</h2>'
                       f'<p>Passing saved checks: <b>{t["passing_devices"]}/{t["device_count"]}</b> devices · '
                       f'{t["passed"]} pass · {t["failed"]} fail · {t["unknown"]} unknown · '
                       f'{t["not_applicable"]} not applicable · {t["unscored"]} unscored</p>'
                       f'<p>{t["incomplete_devices"]} device(s) not fully evaluated. '
                       'Saved results only; not full standard compliance or current device proof.</p>'
                       f'<p class="muted">Historical recorded totals: {int(last["passed"] or 0)} pass / '
                       f'{int(last["failed"] or 0)} fail. Original report unchanged.</p></div>')
            if rep.get("mode") == "saved-config":
                summary += ('<div class="panel"><b>Saved configuration audit only</b>'
                            '<p>No live checks were performed. Verified archive snapshots, not current device proof.</p></div>')
            devices = saved["devices"]
            detail = next((dr for dr in devices if str(dr.get("device") or "") == selected_device), None)
            if selected_device and detail is None:
                report_html = summary + '<div class="err">That device is not present in the latest audit.</div>'
                self._send(self._page("Compliance", controls + report_html, sess, flash=flash), 404)
                return
            if not selected_device:
                cards = []
                for dr, interpretation in zip(devices, saved["rows"]):
                    state, value = interpretation["state"], interpretation["label"]
                    counts = (f'{interpretation["passed"]} pass · {interpretation["failed"]} fail · '
                              f'{interpretation["unknown"]} unknown · {interpretation["not_applicable"]} not applicable · '
                              f'{interpretation["unscored"]} unscored')
                    if interpretation["inconsistent"]:
                        counts += ' · Saved results and counts inconsistent'
                    href = "/compliance?" + urllib.parse.urlencode(
                        {k: v for k, v in {"device": dr.get("device") or "", "standard": standard or ""}.items() if v})
                    cards.append(f'<a class="sensor-card {state}" href="{html.escape(href)}">'
                                 f'<div class="sensor-head"><span class="sensor-dot"></span>{html.escape(dr.get("device") or "Unknown device")}</div>'
                                 f'<div class="sensor-value">{value}</div><div class="sensor-detail">{counts}</div></a>')
                report_html = (summary + '<div class="panel"><h2>Devices</h2>'
                               '<p class="muted">Select a device to open its full control results and remediation guidance.</p>'
                               f'<div class="sensor-grid">{"".join(cards)}</div></div>')
            else:
                dr = detail
                back = "/compliance" + (f"?standard={_q(standard)}" if standard else "")
                interpretation = _compliance.saved_device_summary(dr)
                if interpretation["label"] == "No config":
                    report_html = (summary + f'<div class="panel"><p><a href="{back}">← Back to all devices</a></p>'
                                   f'<h2>{html.escape(dr["device"])} <span class="badge b-dim">No config or saved results</span></h2>'
                                   '<p class="muted">The saved report contains no evaluated results for this device.</p></div>')
                else:
                    rrows = ""
                    for r in dr.get("results") if isinstance(dr.get("results"), list) else []:
                        if not isinstance(r, dict):
                            continue
                        status = str(r.get("status") or "unknown")
                        scored = r.get("scored", True) is True
                        b = ("b-ok" if status == "pass" and scored else
                             "b-bad" if status == "fail" and scored else "b-dim")
                        ev = html.escape(str(r.get("evidence") or "")[:200])
                        rem = "" if status == "pass" else f'<div class="muted">↳ {html.escape(str(r.get("remediation") or ""))}</div>'
                        kind = ('<br><span class="muted">operational evidence · not scored</span>' if not scored else '')
                        severity = str(r.get("severity") or "")
                        severity = severity if severity in {"low", "medium", "high", "critical"} else "low"
                        rrows += (f'<tr><td><span class="sev-{severity}">●</span> {html.escape(str(r.get("title") or "Saved control"))}<br>'
                                  f'<span class=muted>{html.escape(str(r.get("id") or ""))} · {html.escape(str(r.get("refs") or ""))}</span>{kind}</td>'
                                  f'<td>{rem}{f"<div class=muted>{ev}</div>" if ev else ""}</td>'
                                  f'<td><span class="badge {b}">{html.escape(status)}</span></td></tr>')
                    dh = {"bad": "b-bad", "dim": "b-dim", "ok": "b-ok"}[interpretation["state"]]
                    warning = '<p class="muted">Saved results and counts inconsistent.</p>' if interpretation["inconsistent"] else ''
                    provenance = dr.get("saved_config")
                    if rep.get("mode") == "saved-config" and isinstance(provenance, dict):
                        warning += ('<p>Saved version: ' + html.escape(str(provenance.get("version", "")))
                                    + ' · SHA-256: ' + html.escape(str(provenance.get("sha256", ""))) + '</p>')
                    report_html = (summary + f'<div class="panel"><p><a href="{back}">← Back to all devices</a></p>'
                                   f'<h2>{html.escape(dr["device"])} <span class="badge {dh}">{interpretation["label"]}</span></h2>'
                                   f'<p>{interpretation["passed"]} pass / {interpretation["failed"]} fail / '
                                   f'{interpretation["unknown"]} unknown</p>{warning}'
                                   f'<div class="table-wrap"><table><tr><th>Control</th><th>Evidence / remediation</th><th>Result</th></tr>{rrows}</table></div></div>')
        self._send(self._page("Compliance", controls + report_html, sess, flash=flash))

    def _do_compliance_run(self, form, sess):
        if not _can(sess["role"], "collect"):
            return self._send(self._page("Compliance", '<div class="err">Not permitted to run a compliance audit.</div>', sess), 403)
        standard = (form.get("standard") or [""])[0] or None
        m = self.manager
        devices = m.inv.all(only_enabled=False)
        mode = (form.get("mode") or [""])[0]
        if mode == "saved-config":
            if m.db.dialect != "sqlite" or (standard and standard not in _compliance.standards()):
                return self._send(self._page("Compliance", '<div class="err">Saved audit unavailable for this backend or standard.</div>', sess), 400)
            report = _compliance.evaluate_saved_config_fleet(m.store, devices, standard)
            t = report["totals"]
            try:
                with m.db.conn.transaction():
                    saved = m.db.conn.execute(
                        "INSERT INTO compliance_runs (ts, standard, run_by, total, passed, failed, report) "
                        "VALUES (?,?,?,?,?,?,?)",
                        (time.time(), standard or "", sess["username"], t["checks"], t["pass"],
                         t["fail"], json.dumps(report)))
                    audit = m.db.conn.execute(
                        "INSERT INTO audit (ts, actor, action, target, detail) VALUES (?,?,?,?,?)",
                        (time.time(), sess["username"], "compliance_saved_config_run", standard or "all",
                         f'{t["compliant_devices"]}/{t["device_count"]} passing saved checks; report {saved.lastrowid}'))
                    if saved.rowcount != 1 or audit.rowcount != 1:
                        raise RuntimeError("Saved audit publication was not confirmed")
            except Exception:
                return self._send(self._page("Compliance", '<div class="err">Saved audit could not be committed.</div>', sess), 503)
            return self._redirect("/compliance" + (f"?standard={_q(standard)}" if standard else ""))
        if mode:
            return self._send(self._page("Compliance", '<div class="err">Unsupported audit mode.</div>', sess), 400)
        report = _compliance.evaluate_fleet(m.store, devices, standard)
        t = report["totals"]
        m.db.conn.execute(
            "INSERT INTO compliance_runs (ts, standard, run_by, total, passed, failed, report) "
            "VALUES (?,?,?,?,?,?,?)",
            (time.time(), standard or "", sess["username"], t["checks"], t["pass"],
             t["fail"], json.dumps(report)))
        m.db.conn.commit()
        m.db.audit(sess["username"], "compliance_run", standard or "all",
                   f'{t["compliant_devices"]}/{t["device_count"]} compliant')
        return self._redirect("/compliance" + (f"?standard={_q(standard)}" if standard else ""))

    def _do_collect(self, form, sess):
        if form.get("background"):
            return self._start_collection(form, sess, "collect")
        from .web_forms import feedback
        name = (form.get("name") or [""])[0]
        target = f"/device?name={_q(name)}#tab-config" if name else "/"
        back = (form.get("back") or [""])[0]
        routing = back in {"routes", "device-routes"}
        if back == "routes":
            target = "/topology?view=l3"
        elif back == "device-routes" and name:
            target = f"/device?name={_q(name)}#tab-overview"
        if not _can(sess["role"], "collect"):
            return feedback(self, sess, target, "Not permitted to collect.")
        if not self.manager.vault_ready():
            return feedback(self, sess, target, "Vault locked — unlock to collect, then try again.")
        m = self.manager
        if (form.get("all") or [""])[0] == "1":
            results = m.collect_all()
            ok = sum(1 for r in results if r.ok)
            ch = sum(1 for r in results if r.changed)
            m.db.audit(sess["username"], "collect_all", "", f"{ok}/{len(results)} ok")
            return self._dashboard(sess, flash=f"Collected {ok}/{len(results)} devices, {ch} changed.")
        name = (form.get("name") or [""])[0]
        r = m.collect(name)
        m.db.audit(sess["username"], "collect", name, r.message)
        detail = ""
        if routing:
            l3 = getattr(r, "l3", None) or {}
            if not r.ok:
                detail = " Route learning was not attempted because configuration collection failed before route commands ran."
            elif l3.get("status") == "OK":
                detail = f' Routes learned: {int(l3.get("routes") or 0)}; interface addresses: {int(l3.get("interfaces") or 0)}.'
            else:
                detail = " Route learning did not complete. Check the collection status and configured CLI method below."
        return feedback(self, sess, target, f"{name}: {r.message}" + (" (changed)" if r.changed else "") + detail)

    def _do_snmp(self, form, sess):
        if form.get("background"):
            return self._start_collection(form, sess, "snmp")
        from .web_forms import feedback
        name = (form.get("name") or [""])[0]
        target = (f"/snmp?device={_q(name)}" if (form.get("back") or [""])[0] == "snmp"
                  else f"/device?name={_q(name)}#tab-snmp") if name else "/snmp"
        if not _can(sess["role"], "collect"):
            return feedback(self, sess, target, "Not permitted to poll SNMP.")
        if not self.manager.vault_ready():
            return feedback(self, sess, target, "Vault locked — unlock to poll SNMP, then try again.")
        if (form.get("all") or [""])[0] == "1":
            res = self.manager.snmp_poll_all(vendor_force=True)
            ok = sum(1 for r in res.values() if r.get("ok"))
            self.manager.db.audit(sess["username"], "snmp_poll_all", "",
                                  f"{ok}/{len(res)} polls reported success")
            return feedback(self, sess, "/snmp", f"SNMP polling complete: {ok}/{len(res)} polls reported success. Review unsuccessful polls for collection or storage errors.")
        name = (form.get("name") or [""])[0]
        res = self.manager.snmp_poll(name, vendor_force=True)
        self.manager.db.audit(sess["username"], "snmp_poll", name,
                              "ok" if res.get("ok") else res.get("error", "fail"))
        message = "SNMP poll completed." if res.get("ok") else "SNMP poll failed: " + str(res.get("error") or "No response. Check credentials and connectivity.")
        return feedback(self, sess, target, message)

    def _topology_page(self, q, sess):
        self._send(self._page("Topology", render_topology_page(self, q, sess), sess))

    def _do_endpoint_port_filter(self, form, sess):
        from .web_endpoint_ports import save_port_filters
        return save_port_filters(self, form, sess)

    def _endpoints_page(self, q, sess):
        from . import network_intelligence as _ni
        from .endpoint_ports import visible_endpoints
        from .web_endpoint_ports import port_filter_panel
        device = (q.get("device") or [""])[0].strip() or None
        search = (q.get("q") or [""])[0].strip()
        show_trunk = (q.get("show_trunk") or [""])[0] == "1"
        all_rows = self.manager.endpoint_inventory(device=device, query=search)
        rows = visible_endpoints(all_rows, device, show_trunk=show_trunk)
        hidden_trunks = len(all_rows) - len(visible_endpoints(all_rows, device))
        if (q.get("format") or [""])[0] == "csv":
            from .web_evidence import endpoints_csv
            return self._send(endpoints_csv(rows), 200, "text/csv; charset=utf-8",
                              headers=[("Content-Disposition", 'attachment; filename="netconfig-endpoints.csv"'),
                                       ("Cache-Control", "no-store")])
        export_params = {"format": "csv"}
        if show_trunk:
            export_params["show_trunk"] = "1"
        if search:
            export_params["q"] = search
        if device:
            export_params["device"] = device
        export_url = html.escape("/endpoints?" + urllib.parse.urlencode(export_params), quote=True)
        stats = _ni.summary(rows)
        devices = self.manager.inv.all()
        opts = ['<option value="">All evidence devices</option>']
        for d in devices:
            name = d.get("name", "")
            sel = " selected" if device == name else ""
            opts.append(f'<option value="{html.escape(name)}"{sel}>{html.escape(name)}</option>')
        body_rows = []
        for r in rows:
            att = r.get("attachment") or r.get("observed_location") or {}
            ips = (r.get("ipv4") or []) + (r.get("ipv6") or [])
            ip_html = "<br>".join(html.escape(x) for x in ips) or '<span class="muted">—</span>'
            if att:
                port = att.get("ifdescr") or (f'if{att.get("ifindex")}' if att.get("ifindex") else att.get("bridge_port", ""))
                loc = f'<b>{html.escape(att.get("device", ""))}</b><br><span class="muted">{html.escape(str(port))} · candidate, not proven direct</span>'
                vlan = html.escape(att.get("vlan_id", "")) or '<span class="muted">unresolved</span>'
            else:
                loc = '<span class="muted">not uniquely resolved</span>'; vlan = '<span class="muted">—</span>'
            badge = "b-ok" if r.get("status") == "ATTACHED" else ("b-bad" if r.get("status") == "AMBIGUOUS" else "b-dim")
            evidence = r.get("evidence_chain") or {}
            ip_obs = evidence.get("ip_neighbors") or []
            fdb_obs = evidence.get("fdb_candidates") or []
            ip_sources = sorted({x.get("device", "") for x in ip_obs if x.get("device")})
            direct_ports = []
            transit_ports = []
            unknown_ports = []
            for x in fdb_obs:
                if x.get("trunk_filtered") and not show_trunk:
                    continue
                port = x.get("ifdescr") or x.get("ifindex") or x.get("bridge_port") or "?"
                label = f'{x.get("device") or "?"}:{port}'
                if x.get("trunk_filtered"):
                    label += " (filtered trunk / uplink)"
                (transit_ports if x.get("transit") else unknown_ports if x.get("adjacency_coverage_unknown") else direct_ports).append(label)
            chain = []
            if ips:
                chain.append(f'IP {", ".join(ips[:3])}')
            if ip_sources:
                chain.append('ARP/IP-neighbor on ' + ', '.join(ip_sources[:3]))
            chain.append('MAC ' + str(r.get("mac") or ""))
            if direct_ports:
                chain.append('FDB candidate ' + ', '.join(sorted(set(direct_ports))[:4]))
            if unknown_ports:
                chain.append('FDB observed; adjacency coverage Unknown ' + ', '.join(sorted(set(unknown_ports))[:4]))
            if transit_ports:
                chain.append('transit evidence ' + ', '.join(sorted(set(transit_ports))[:4]))
            evidence_html = '<br><span class="muted">→</span> '.join(html.escape(x) for x in chain)
            candidates = len(r.get("candidates") or [])
            body_rows.append(
                f'<tr><td>{ip_html}</td><td><code>{html.escape(r.get("mac", ""))}</code></td>'
                f'<td>{loc}</td><td>{vlan}</td><td><span class="badge {badge}">{html.escape(r.get("status", ""))}</span><br><span class="muted">{html.escape(r.get("confidence", ""))}</span></td>'
                f'<td>{evidence_html}</td><td class=right>{candidates}</td></tr>')
        summary = (f'<b>{stats["total"]}</b> observed · <b>{stats["candidate"]}</b> candidate location(s) · '
                   f'<b>{stats["ambiguous"]}</b> ambiguous · <b>{stats["transit_only"]}</b> transit-only · '
                   f'<b>{stats["stale"]}</b> stale · <b>{stats["with_ipv4"]}</b> with IPv4')
        empty_message = (
            "Matching MACs are on filtered trunk / uplink ports. Enable Show trunk MACs to review them."
            if hidden_trunks and not show_trunk else
            "No endpoint matches. Poll the L3 gateway/firewall for ARP/IP-neighbor evidence and switches for FDB/MAC evidence.")
        table = "".join(body_rows) or f'<tr><td colspan="7" class="muted">{empty_message}</td></tr>'
        inner = (f'<div class="panel"><h2>Endpoint lookup</h2><p><a class="btn ghost" href="{export_url}">Export CSV</a> <span class="muted">Export matching results; one row per IP address.</span></p><p class="muted">Search an IP or MAC. NetConfig joins ARP/IP-neighbor evidence from L3 devices to FDB/MAC evidence from switches before applying the device filter, so the gateway and access switch do not need to be the same device.</p>'
                 f'<p class="muted">{hidden_trunks} trunk-only result(s) hidden by default. Collected MAC/IP data is preserved.</p>'
                 f'<form method=get action="/endpoints"><label><input type="checkbox" name="show_trunk" value="1" {"checked" if show_trunk else ""}> Show trunk MACs</label><div class="row"><div><label>IP / MAC / switch / port</label><input name=q value="{html.escape(search)}" placeholder="e.g. 192.168.1.25"></div><div><label>Evidence device</label><select name=device>{"".join(opts)}</select></div><div style="flex:0"><label>&nbsp;</label><button>Find endpoint</button></div></div></form><p>{summary}</p>'
                 '<p class="muted">A single FDB candidate is a possible observation location, not proof of direct attachment. Known neighbor-facing ports are transit observations. Multiple candidates, outdated data and unknown locations remain explicit; an unseen downstream switch may still exist.</p></div>'
                 + port_filter_panel(self, device, sess)
                 + f'<div class="panel"><div class="table-wrap"><table><tr><th>IP</th><th>MAC</th><th>Likely switch / port</th><th>VLAN</th><th>Result</th><th>Evidence chain</th><th>Candidates</th></tr>{table}</table></div></div>')
        self._send(self._page("Endpoints", inner, sess))

    def _do_topology_discover(self, form, sess):
        if not _can(sess["role"], "collect"):
            return self._send(self._page("Topology", '<div class="err">Not permitted.</div>', sess), 403)
        if not self.manager.vault_ready():
            return self._send(self._page(
                "Topology", '<div class="err">Vault locked — unlock it before topology discovery so SNMP/SSH credentials are available.</div>', sess), 409)
        total = unmanaged = 0
        for d in self.manager.inv.all():
            if not d.get("snmp_version") and not d.get("secret_ref"):
                continue
            rows = self.manager.discover_neighbors(d["name"])
            total += len(rows); unmanaged += sum(1 for r in rows if r.get("unmanaged"))
        self.manager.db.audit(sess["username"], "topology_discover", "fleet", f"neighbors={total} unmanaged={unmanaged}")
        return self._redirect("/topology")

    def _do_baseline(self, form, sess, set_it):
        if not _can(sess["role"], "manage_devices"):
            return self._dashboard(sess, flash="Not permitted.")
        name = (form.get("name") or [""])[0]
        if set_it:
            self.manager.store.set_baseline(name)
            self.manager.db.audit(sess["username"], "baseline_set", name, "")
        else:
            self.manager.store.clear_baseline(name)
            self.manager.db.audit(sess["username"], "baseline_clear", name, "")
        return self._redirect(f"/device?name={_q(name)}")


class _Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def _snmp_poller(manager, interval, stop):
    """Background thread: while the console runs and the vault is unlocked, poll
    every SNMP-enabled device on an interval so live graphs keep updating without
    anyone clicking. Best-effort -- never dies on a poll error."""
    while not stop.is_set():
        stop.wait(interval)
        if stop.is_set():
            break
        try:
            if manager.scheduler_leader("snmp-poller") and manager.vault_ready():
                manager.snmp_poll_all()
        except Exception:
            pass


def _check_writable(manager):
    """Warn loudly if the data dir / DB isn't writable by this process -- the most
    common cause of 'works for reads, dies on the first write' (e.g. unlock)."""
    home = str(manager.paths.home)
    try:
        probe = os.path.join(home, ".write-test")
        with open(probe, "w") as fh:
            fh.write("ok")
        os.remove(probe)
    except OSError as e:
        print(f"  WARNING: data directory {home} is NOT writable by this user "
              f"({e.__class__.__name__}: {e}).", file=sys.stderr)
        print("           If files here are root-owned (from running the CLI as root), fix with:",
              file=sys.stderr)
        print(f"             sudo chown -R netconfig:netconfig {home}", file=sys.stderr)
        return
    # Storage backend write probe. SQLite failures often mean ownership/WAL
    # sidecar problems; PostgreSQL failures should be diagnosed at the server.
    try:
        manager.db.audit("system", "startup_write_check", "", "")
    except Exception as e:
        if getattr(manager.db, "dialect", "sqlite") == "sqlite":
            hint = f" Check ownership of {home}/*.db* -- `sudo chown -R netconfig:netconfig {home}`."
        else:
            hint = " Check PostgreSQL connectivity, credentials, privileges, TLS policy, and database setup."
        print(f"  WARNING: the database is not writable ({e.__class__.__name__}: {e}).{hint}",
              file=sys.stderr)


def serve(manager, bind="127.0.0.1", port=8778):
    manager._console_applied_settings = dict(manager.settings)
    manager._console_start_overrides = {key: value for key, value in (
        ("web_bind", bind), ("web_port", port)) if manager.settings.get(key) != value}
    Console.manager = manager
    _check_writable(manager)
    master, master_source = service_master_password()
    if master and manager.vault.exists() and not manager.vault_ready():
        try:
            manager.unlock_vault(master)
            _obs_event("vault_service_unlock", source=master_source)
        except ValueError:
            _obs_event("vault_service_unlock_failed", source=master_source)
    stop = threading.Event()
    if optional_features.enabled(manager,"high_availability"):
        from .ha_runtime import supervisor as _ha_supervisor
        threading.Thread(target=_ha_supervisor,args=(manager,stop),daemon=True).start()
    interval = int(manager.settings.get("snmp_poll_interval", 0) or 0)
    if interval > 0:
        threading.Thread(target=_snmp_poller, args=(manager, interval, stop),
                         daemon=True).start()
    Console.netflow = None
    manager.runtime_collectors = {}
    if manager.settings.get("netflow_enabled"):
        try:
            from . import netflow as _nf
            from .netflow_history import FlowHistory, backend_for
            history = (FlowHistory(lambda: backend_for(manager))
                       if manager.settings.get("netflow_history_enabled", True) else None)
            from .ipfix_runtime import Admission, store_for
            col = _nf.Collector(bind="0.0.0.0",
                                port=int(manager.settings.get("netflow_port", 2055)),
                                max_flows=int(manager.settings.get("netflow_max_flows", 10000)),
                                history=history, ipfix=Admission(store_for(manager)))
            col.start()
            Console.netflow = col
            manager.runtime_collectors["netflow"] = col
            print(f"  NetFlow collector: listening on udp/{col.port}")
        except Exception as e:
            print(f"  NetFlow collector NOT started: {e}", file=sys.stderr)
    Console.syslog = None
    if manager.settings.get("syslog_enabled"):
        try:
            from . import syslog_receiver as _syslog
            col = _syslog.Collector(manager,
                bind=manager.settings.get("syslog_bind", "0.0.0.0"),
                port=int(manager.settings.get("syslog_port", 5514)),
                queue_size=int(manager.settings.get("syslog_queue_size", 256)),
                debounce_seconds=int(manager.settings.get("syslog_debounce_seconds", 30)))
            col.start(); Console.syslog = col
            manager.runtime_collectors["syslog"] = col
            print(f"  Syslog collector: listening on udp/{col.port} (change-triggered collection)")
        except Exception as e:
            print(f"  Syslog collector NOT started: {e}", file=sys.stderr)
    Console.snmp_trap = None
    if manager.settings.get("snmp_trap_enabled"):
        try:
            from . import snmp_trap as _snmp_trap
            col = _snmp_trap.Collector(manager,
                bind=manager.settings.get("snmp_trap_bind", "0.0.0.0"),
                port=int(manager.settings.get("snmp_trap_port", 5162)),
                queue_size=int(manager.settings.get("snmp_trap_queue_size", 256)))
            col.start(); Console.snmp_trap = col
            manager.runtime_collectors["snmp_trap"] = col
            print(f"  SNMP trap collector: listening on udp/{col.port} (monitoring events)")
        except Exception as e:
            print(f"  SNMP trap collector NOT started: {e}", file=sys.stderr)
    digest_iv = int(manager.settings.get("digest_interval", 0) or 0)
    if digest_iv > 0:
        from . import digest as _digest
        threading.Thread(target=_digest.poller, args=(manager, digest_iv, stop), daemon=True).start()
        print(f"  Compliance/drift digest: every {digest_iv}s")
    mon_iv = int(manager.settings.get("monitor_poll_interval", 0) or 0)
    # The controller stays idle when all checks are off; new Ping profiles can
    # become active from Settings without restarting the Web console.
    from . import monitor as _monitor
    threading.Thread(target=_monitor.poller, args=(manager, max(1,mon_iv), stop), daemon=True).start()
    if mon_iv > 0:
        print(f"  Monitor poller: every {mon_iv}s (port/http/tls history + alerts)")
    life_iv = int(manager.settings.get("operational_lifecycle_interval", 0) or 0)
    if life_iv > 0:
        from . import operational_alerts as _op_alerts
        threading.Thread(target=_op_alerts.poller, args=(manager, life_iv, stop), daemon=True).start()
        print(f"  Alert checks and scheduled reports: every {max(30,life_iv)}s")
    telemetry_iv = int(manager.settings.get("telemetry_scheduler_interval", 0) or 0)
    if telemetry_iv > 0:
        if telemetry_iv < 5:
            telemetry_iv = 5
        from . import telemetry as _telemetry
        threading.Thread(
            target=_telemetry.poller, args=(manager, telemetry_iv, stop), daemon=True
        ).start()
        print(f"  Streaming monitoring: every {telemetry_iv}s")
    diag_iv = int(manager.settings.get("diagnostic_maintenance_interval", 0) or 0)
    if diag_iv > 0:
        if diag_iv < 60:
            diag_iv = 60
        from . import diagnostic_maintenance as _diag_maint
        threading.Thread(target=_diag_maint.poller, args=(manager, diag_iv, stop),
                         daemon=True).start()
        print(f"  Diagnostic retention maintenance: every {diag_iv}s")
    httpd = _Server((bind, port), Console)
    tls_cert = (manager.settings.get("web_tls_cert") or "").strip()
    tls_key = (manager.settings.get("web_tls_key") or "").strip()
    if bool(tls_cert) != bool(tls_key):
        raise RuntimeError("built-in TLS requires both web_tls_cert and web_tls_key")
    scheme = "http"
    if tls_cert and tls_key:
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.minimum_version = ssl.TLSVersion.TLSv1_2
        ctx.load_cert_chain(tls_cert, tls_key)
        httpd.socket = ctx.wrap_socket(httpd.socket, server_side=True)
        Console.tls_enabled = True
        scheme = "https"
    else:
        Console.tls_enabled = False
    from .history_maintenance import HistoryMaintenance
    manager._history_maintenance = HistoryMaintenance(manager, stop)
    manager._history_maintenance.start()
    manager.sensors.history.external_maintenance = True
    print(f"NetConfig console on {scheme}://{bind}:{port}  (Ctrl-C to stop)")
    if interval > 0:
        print(f"  background SNMP poller: every {interval}s (vault must be unlocked)")
    if not Console.tls_enabled and bind not in ("127.0.0.1", "localhost", "::1"):
        print("  WARNING: bound to a non-local address over plain HTTP. "
              "Enable built-in TLS or front this with the WAF, or bind 127.0.0.1.")
    if manager.users.count() == 0:
        print("  No users yet \u2014 create the first admin: netconfig user add <name> --role admin")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nshutting down")
    finally:
        stop.set()
        manager._history_maintenance.close()
        if Console.netflow:
            Console.netflow.stop()
        if Console.syslog:
            Console.syslog.stop()
        httpd.shutdown()
