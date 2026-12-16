import html

class WebDatabaseMixin:
    """R67.2 Core/History PostgreSQL settings and fail-closed preflight."""

    def _database_settings_content(self, s, form):
        from . import ifhistory as _ifh
        from .credentials import postgres_core_password
        history_pw_set = False
        if self.manager.vault_ready():
            try:
                history_pw_set = bool(self.manager.vault.get_secret(
                    _ifh.VAULT_SECRET).get("password"))
            except Exception:
                pass
        try:
            _core_secret, core_secret_source = postgres_core_password()
        except Exception:
            core_secret_source = None
        core_secret_label = (
            f"configured via {html.escape(core_secret_source)}" if core_secret_source
            else "NOT configured"
        )
        modes = ("disable", "allow", "prefer", "require", "verify-ca", "verify-full")
        core_sslmodes = "".join(
            f'<option value="{v}"{" selected" if s.get("pg_sslmode")==v else ""}>{v}</option>'
            for v in modes)

        history_dedicated = bool((s.get("if_history_pg_host") or "").strip() or
                                 (s.get("if_history_pg_dbname") or "").strip())
        def hv(name, legacy):
            return s.get(name) if history_dedicated else s.get(legacy)
        def field(key, label, hint=""):
            return (f'<div><label>{html.escape(label)}</label>'
                    f'<input name="{key}" value="{html.escape(str(s.get(key, "")))}">'
                    f'{f"<div class=muted>{hint}</div>" if hint else ""}</div>')
        def hfield(key, legacy, label, hint=""):
            value = hv(key, legacy)
            return (f'<div><label>{html.escape(label)}</label>'
                    f'<input name="{key}" value="{html.escape(str(value or ""))}">'
                    f'{f"<div class=muted>{hint}</div>" if hint else ""}</div>')
        hist_ssl = hv("if_history_pg_sslmode", "pg_sslmode") or "prefer"
        history_sslmodes = "".join(
            f'<option value="{v}"{" selected" if hist_ssl==v else ""}>{v}</option>'
            for v in modes)
        from .postgres_core import RETIRED_SOURCE_FENCE
        custody_note = ('<p class="muted">Core connection settings are bound to a retired-source custody record; online changes are refused.</p>'
                        if RETIRED_SOURCE_FENCE in s else '')
        core_form = form + '<input type=hidden name=db_scope value="core">'
        history_form = form + '<input type=hidden name=db_scope value="history">'
        return f"""<div class="panel"><h2>Core Database</h2>
<p class="muted">The main database stores NetConfig settings and operational records separately from Interface History.
Before saving PostgreSQL settings, NetConfig checks the required driver, connection, protected credentials
and database setup. If a check fails, the settings are not saved. Restart NetConfig after a successful change.
Main database credential status: <b>{core_secret_label}</b>.</p>
{custody_note}{core_form}<div class="row"><div><label>Core database backend</label>
<select name=core_db_backend><option value="sqlite"{" selected" if s.get("core_db_backend","sqlite")=="sqlite" else ""}>SQLite — single node</option><option value="postgres"{" selected" if s.get("core_db_backend")=="postgres" else ""}>PostgreSQL — distributed capable</option></select>
<div class=muted>Backend changes require a process restart.</div></div>
{field("core_db_application_name","PostgreSQL application name","netconfig")}</div>
<div class="row">{field("pg_host","Core PostgreSQL host","hostname or IP")}
{field("pg_port","Core PostgreSQL port","default 5432")}{field("pg_dbname","Core database name")}</div>
<div class="row">{field("pg_user","Core database username")}
<div><label>Core SSL mode</label><select name=pg_sslmode>{core_sslmodes}</select></div></div>
<div class="row">{field("cluster_node_id","Cluster node ID","blank = hostname:pid")}
{field("cluster_failure_domain","Failure domain","rack/AZ/site; required for multi-node HA readiness")}</div>
<div class="row">{field("cluster_stale_seconds","Node stale threshold (s)","default 90")}
{field("distributed_task_lease_seconds","Task lease (s)","default 60")}</div>
<button>Save Core Database settings</button>
<button formaction="/core-db-test" formmethod="post" class=ghost style="margin-left:8px">Test &amp; prepare Core PostgreSQL</button></form></div>

<div class="panel"><h2>History database · NetFlow &amp; interface graphs</h2>
<p class="muted">Optional long-term interface-rate history. This connection is independent from
the Core Database. Existing installations temporarily inherit legacy shared PostgreSQL fields until
these History settings are saved.</p>
<p class=muted>NetFlow can reuse this connection to save flow records for 7 days of detail and daily exporter totals through 30 days. Enable it and check saving status in <a href="/settings?section=netflow">NetFlow settings</a>. The interface-history switch and retention below do not control NetFlow.</p>
{history_form}<div class="row"><div><label>Interface history store</label>
<label style="color:var(--text);font-weight:400"><input type=checkbox name=if_history_enabled value=1 style="width:auto" {"checked" if s.get("if_history_enabled") else ""}> enabled</label></div>
{hfield("if_history_pg_host","pg_host","History PostgreSQL host","hostname or IP")}
{hfield("if_history_pg_port","pg_port","History PostgreSQL port","default 5432")}</div>
<div class="row">{hfield("if_history_pg_dbname","pg_dbname","History database name")}
{hfield("if_history_pg_user","pg_user","History database username")}
<div><label>History SSL mode</label><select name=if_history_pg_sslmode>{history_sslmodes}</select></div></div>
<div class="row"><div><label>History database password{" ✓ set" if history_pw_set else ""}</label>
<input type=password name=if_history_pg_password placeholder="interface and flow history; kept in vault"></div>
<div><label>History retention</label><input name=if_history_hours value=168 readonly><div class=muted>7 days of detail; daily summaries through 30 days.</div></div>
{field("if_history_bucket_seconds","Downsample bucket (s)","points averaged into this bucket")}</div>
<p class=muted>The test uses saved connection settings and the saved Vault password. Save any edits first.</p>
<button>Save Interface History settings</button>
<button formaction="/history-db-test" formmethod="post" class=ghost style="margin-left:8px">Test saved History + NetFlow</button></form></div>"""

    def _save_database_settings(self, form, sess, g):
        from .web_forms import numeric_value, safe_draft, commit_settings
        def invalid(message):
            return self._settings_page_v2(sess, q={"section": ["db"]}, flash=message,
                                          draft=safe_draft(form), status=400)
        s = self.manager.settings
        scope = g("db_scope") or "core"
        if scope == "core":
            from .postgres_core import RETIRED_SOURCE_FENCE
            if RETIRED_SOURCE_FENCE in s:
                return invalid('Core settings are bound to an offline retired-source custody record; changing them requires a qualified recovery operation.')
            candidate = dict(s)
            for key in ("core_db_backend", "core_db_application_name", "cluster_node_id",
                        "cluster_failure_domain", "pg_host", "pg_dbname", "pg_user", "pg_sslmode"):
                candidate[key] = g(key)
            for key in ("pg_port", "cluster_stale_seconds", "distributed_task_lease_seconds"):
                if g(key):
                    try:
                        candidate[key] = numeric_value(key, g(key))
                    except ValueError as exc:
                        return invalid(f"Settings not saved. {exc}")
            backend = (candidate.get("core_db_backend") or "sqlite").lower()
            if backend not in {"sqlite", "postgres"}:
                return self._settings_page_v2(sess, q={"section": ["db"]},
                                              flash="Invalid Core Database backend.")
            if backend == "postgres":
                from .ipam_local import file_contains_local_data
                try:
                    if file_contains_local_data(self.manager.paths.inventory_db):
                        return invalid("Local IPAM data cannot be moved to PostgreSQL; keep SQLite until a qualified recovery path exists.")
                except (OSError, RuntimeError, ValueError):
                    return invalid("Local IPAM storage could not be verified; backend switch refused.")
                from .duty_planning_local import file_contains_local_data as duty_data
                try:
                    if duty_data(self.manager.paths.inventory_db):
                        return invalid("Local duty planning cannot be moved to PostgreSQL; keep SQLite until qualified recovery exists.")
                except (OSError, RuntimeError, ValueError):
                    return invalid("Local duty planning storage could not be verified; backend switch refused.")
                from .device_templates import file_contains_local_data as template_data
                try:
                    if template_data(self.manager.paths.inventory_db):
                        return invalid("Saved setup templates cannot be moved to PostgreSQL; keep SQLite until qualified recovery exists.")
                except (OSError, RuntimeError, ValueError):
                    return invalid("Saved template storage could not be verified; backend switch refused.")
                from .credentials import postgres_core_password
                from .postgres_core import preflight_core_postgres
                try:
                    password, _source = postgres_core_password()
                except Exception as exc:
                    return self._settings_page_v2(
                        sess, q={"section": ["db"]},
                        flash="Core PostgreSQL preflight failed at credential: " + str(exc)[:240])
                result = preflight_core_postgres(candidate, password=password)
                if not result.get("ok"):
                    return self._settings_page_v2(
                        sess, q={"section": ["db"]},
                        flash=("Core PostgreSQL settings NOT saved — preflight failed at "
                               f"{result.get('stage','unknown')}: {result.get('error','unknown error')}"))
            try:
                commit_settings(self.manager, candidate)
            except ValueError as exc:
                return invalid(str(exc))
            self.manager.db.audit(sess["username"], "settings_save", "db-core", backend)
            suffix = " Restart NetConfig to activate the backend change."
            if backend == "postgres":
                suffix = " Core PostgreSQL connection and setup checks passed." + suffix
            if form.get("ui_return_to"):
                from .web_forms import feedback
                return feedback(self, sess, "/settings?section=db", "Core Database settings saved." + suffix)
            return self._settings_page_v2(sess, q={"section": ["db"]},
                                          flash="Core Database settings saved." + suffix)

        if scope == "history":
            from . import ifhistory as _ifh
            candidate = dict(s)
            candidate["if_history_enabled"] = bool(form.get("if_history_enabled"))
            for key in ("if_history_pg_host", "if_history_pg_dbname", "if_history_pg_user",
                        "if_history_pg_sslmode"):
                candidate[key] = g(key)
            for key in ("if_history_pg_port", "if_history_hours", "if_history_bucket_seconds"):
                if g(key):
                    try:
                        candidate[key] = numeric_value(key, g(key))
                    except ValueError as exc:
                        return invalid(f"Settings not saved. {exc}")
            pw = (form.get("if_history_pg_password") or [""])[0]
            try:
                commit_settings(self.manager, candidate, [(_ifh.VAULT_SECRET, {"password": pw})] if pw else [])
            except ValueError as exc:
                return invalid(str(exc))
            self.manager._ifhist_key = None
            self.manager.db.audit(sess["username"], "settings_save", "db-history", "")
            flash = "Interface History settings saved."
            if s.get("if_history_enabled"):
                backend = self.manager._history_backend()
                if backend is None:
                    flash += " History is enabled but host/database is incomplete."
                else:
                    res = backend.ensure_ready()
                    flash += (" Interface history table ready. Run Test saved History + NetFlow to verify flow access." if res["ok"]
                              else " History connection failed: " + (res["error"] or "unknown error"))
            if form.get("ui_return_to"):
                from .web_forms import feedback
                return feedback(self, sess, "/settings?section=db", flash)
            return self._settings_page_v2(sess, q={"section": ["db"]}, flash=flash)

        return self._settings_page_v2(sess, q={"section": ["db"]}, flash="Invalid Database settings scope.")

    def _do_core_db_test(self, form, sess):
        if not self._database_settings_allowed(sess):
            return self._settings_page_v2(sess, q={"section": ["db"]}, flash="Not permitted.")
        from .credentials import postgres_core_password
        from .postgres_core import preflight_core_postgres
        def g(k):
            return (form.get(k) or [""])[0].strip()
        candidate = dict(self.manager.settings)
        for key in ("core_db_application_name", "pg_host", "pg_dbname", "pg_user", "pg_sslmode"):
            if g(key):
                candidate[key] = g(key)
        if g("pg_port"):
            try:
                candidate["pg_port"] = int(g("pg_port"))
            except ValueError:
                return self._settings_page_v2(sess, q={"section": ["db"]}, flash="Invalid Core PostgreSQL port.")
        try:
            password, _source = postgres_core_password()
        except Exception as exc:
            return self._settings_page_v2(sess, q={"section": ["db"]},
                                          flash="Core PostgreSQL credential failed: " + str(exc)[:240])
        from .postgres_core import RETIRED_SOURCE_FENCE
        kwargs = {}
        if RETIRED_SOURCE_FENCE in candidate:
            if candidate != self.manager.settings:
                return self._settings_page_v2(sess, q={"section": ["db"]},
                    flash="Custody-bound Core Database tests must use the saved settings.", status=400)
            kwargs['home'] = self.manager.paths.home
        result = preflight_core_postgres(candidate, password=password, **kwargs)
        if result.get("ok"):
            msg = "Core PostgreSQL connection and database setup passed — settings were not changed."
        else:
            msg = ("Core PostgreSQL test failed at " + str(result.get("stage", "unknown")) +
                   ": " + str(result.get("error", "unknown error")))
        return self._settings_page_v2(sess, q={"section": ["db"]}, flash=msg)

    def _do_history_db_test(self, form, sess):
        section = "netflow" if (form.get("return_section") or [""])[0] == "netflow" else "db"
        if not self._database_settings_allowed(sess):
            return self._settings_page_v2(sess, q={"section": [section]}, flash="Not permitted.")
        from . import ifhistory
        from .netflow_history import backend_for
        from .history_diagnostics import failure_verdict, verdict_text

        saved = ifhistory.build_backend(self.manager.settings, password=self.manager._pg_password())
        candidate = dict(self.manager.settings)
        for key in ("if_history_pg_host", "if_history_pg_dbname", "if_history_pg_user",
                    "if_history_pg_sslmode", "if_history_pg_port"):
            if key in form:
                candidate[key] = (form[key] or [""])[0].strip()
        proposed = ifhistory.build_backend(candidate, password=self.manager._pg_password())
        typed_password = (form.get("if_history_pg_password") or [""])[0]
        if typed_password or (proposed and saved and (
                proposed.params != saved.params or proposed.conninfo != saved.conninfo)):
            msg = "Save History settings first. This test uses the saved connection and saved Vault password."
        elif saved is None or proposed is None:
            msg = "Set and save History PostgreSQL host and database first."
        else:
            stage = "prepare interface history table"
            try:
                saved.ensure_schema()
                result = backend_for(self.manager).check_flow_ready()
                msg = (result["message"] if result["ok"] else
                       f'NetFlow check failed during {result["stage"]}. {result["message"]}')
                if result["ok"]:
                    msg += " Check NetFlow saving status to confirm that live records are being saved."
            except Exception as exc:
                context = "locked" if not self.manager.vault_ready() else "missing"
                verdict = failure_verdict(exc, stage, credential_state=context)
                msg = f'History check failed during {stage}. {verdict_text(verdict)}'
        if section == "netflow":
            from .web_forms import feedback
            return feedback(self, sess, "/settings?section=netflow", msg)
        return self._settings_page_v2(sess, q={"section": [section]}, flash=msg)

    def _database_settings_allowed(self, sess):
        from .users import can
        return can(sess["role"], "settings")
