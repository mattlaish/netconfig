"""Validated console form changes and same-site operation feedback."""
from __future__ import annotations

import time
import math
import re
import uuid
import urllib.parse
from contextlib import ExitStack

from . import config
from .users import can
from .manager import validate_config_collect_command


SECRET_FIELDS = {"ssh_password", "enable_password", "key_passphrase", "community",
                 "snmp_auth_pass", "snmp_priv_pass", "smtp_password",
                 "o365_client_secret", "if_history_pg_password", "master", "cloud_credential"}


def safe_draft(form):
    # Do not reflect submitted raw configuration, which may contain private
    # URLs or binding values. A rejected structured edit requires re-entry.
    from .monitor_checks import EDITOR_FIELDS
    return {k: list(v) for k, v in form.items()
            if k not in SECRET_FIELDS and k not in EDITOR_FIELDS
            and k not in {'monitor_ports', 'monitor_urls'}}


def feedback(handler, sess, target, message):
    from .web_ux import safe_next_path
    target = safe_next_path(target) or "/"
    sess["operation_feedback"] = {"target": target.split("#", 1)[0],
                                  "message": str(message)[:1000], "expires": time.time() + 120}
    return handler._redirect(target)


def take_feedback(handler, sess):
    if not sess:
        return None
    item = sess.get("operation_feedback")
    if not item:
        return None
    if item["expires"] < time.time():
        sess.pop("operation_feedback", None)
    elif getattr(handler, "path", "").split("#", 1)[0] == item["target"]:
        sess.pop("operation_feedback", None)
        return item["message"]
    return None


def numeric_value(key, raw):
    """Zero means off only for interval/retention fields which support it."""
    label = {"netflow_max_flows": "Recent flows kept per device",
             "web_port": "Web port", "netflow_port": "NetFlow port",
             "snmp_timeout": "SNMP timeout"}.get(key, key.replace("_", " ").capitalize())
    low, high = 0, 31536000
    from .history_policy import HISTORY_SECONDS
    if key == "snmp_history_seconds":
        low, high = 1, HISTORY_SECONDS
    elif key == "monitor_history_days":
        low, high = 7, 7
    elif key == "if_history_hours":
        low, high = 168, 168
    elif key.endswith("port"):
        low, high = 1, 65535
    elif key == "netflow_max_flows":
        low, high = 1, 1000000
    elif key == "interface_flap_window_seconds":
        low, high = 0, 3600
        if 0 < int(raw) < 60:
            raise ValueError("Flap window must be 0 or 60–3600 seconds.")
    elif key == "interface_flap_min_transitions":
        low, high = 2, 64
    elif key == "interface_flap_notification_delay_seconds":
        low, high = 0, 300
    elif key == "monitor_workers":
        low, high = 1, 32
    elif key == "monitor_check_deadline":
        low, high = 5, 120
    elif key == "bulk_workers":
        low, high = 1, 256
    elif key in {"connect_timeout", "command_timeout", "snmp_timeout"}:
        low, high = 0.1 if key == "snmp_timeout" else 1, 3600
    elif key.endswith("queue_size"):
        low, high = 1, 1000000
    elif key in {"keep_versions", "backup_keep", "debug_bundle_keep",
                 "operational_notification_max_attempts", "cluster_stale_seconds",
                 "distributed_task_lease_seconds", "if_history_hours", "if_history_bucket_seconds"}:
        low, high = 1, 1000000
    try:
        value = float(raw) if key == "snmp_timeout" else int(raw)
        if not math.isfinite(value) or not low <= value <= high:
            raise ValueError
    except (ValueError, OverflowError):
        kind = "a number" if key == "snmp_timeout" else "a whole number"
        raise ValueError(f"{label}: enter {kind} from {low} to {high}.") from None
    return value


def commit_settings(manager, candidate, secrets=()):
    """Save secrets before publishing settings; compensate failed writes."""
    from .history_policy import enforce_settings
    candidate = enforce_settings(dict(candidate))
    if secrets and (not manager.vault_ready() or not manager.vault.exists()):
        raise ValueError("Settings not saved. Unlock or create the vault before saving a new password or client secret. Re-enter secret fields after unlocking.")
    if not hasattr(manager, "_console_applied_settings"):
        manager._console_applied_settings = dict(manager.settings)
    # Hold the same writer lock through compensation, not just individual writes.
    with ExitStack() as stack:
        if secrets:
            try:
                stack.enter_context(manager.vault.guard())
            except (OSError,RuntimeError):
                raise ValueError("Settings not saved: Vault busy or unavailable. Re-enter secret fields.") from None
        before, attempted = {}, []
        try:
            for name, fields in secrets:
                try:
                    before[name] = dict(manager.vault.get_secret(name))
                except KeyError:
                    before[name] = None
                attempted.append(name)
                manager.vault.set_secret(name, **{**(before[name] or {}), **fields})
            config.save_settings(manager.paths, candidate)
        except Exception:
            restored = True
            for name in reversed(attempted):
                try:
                    if before[name] is None:
                        manager.vault.delete_secret(name)
                    else:
                        manager.vault.set_secret(name, **before[name])
                except Exception:
                    restored = False
            suffix = (" Previous credentials restored." if attempted and restored else
                      " Credential recovery needs administrator review." if attempted else "")
            raise ValueError("Settings not saved: storage could not be updated. Check storage access and try again. Re-enter secret fields." + suffix) from None
        manager.settings.update(candidate)


_OWNED_SUFFIX = re.compile(r"-(?:ssh|snmp)-[0-9a-f]{32}")


def device_owned_ref(ref, name):
    """True for vault entries created by the device form for this device only:
    ``<name>-ssh-<uuid>`` / ``<name>-snmp-<uuid>``, or the legacy ``<name>-cred``."""
    ref, name = str(ref or ""), str(name or "")
    if not name or not ref.startswith(name + "-"):
        return False
    return ref == name + "-cred" or bool(_OWNED_SUFFIX.fullmatch(ref[len(name):]))


def _release_replaced_refs(m, old, names, keep):
    """Delete this device's previous own credential entries once nothing uses them.

    Shared (user-named) secrets are never deleted. Failures are ignored: an
    orphaned entry is harmless, deleting a referenced one is not."""
    candidates = {old.get(k) for k in ("secret_ref", "snmp_ref", "enable_ref")} - set(keep) - {None, ""}
    candidates = {r for r in candidates if any(device_owned_ref(r, n) for n in names)}
    if not candidates or not m.vault_ready():
        return
    try:
        used = set()
        for dev in m.inv.all():
            used.update(dev.get(k) for k in ("secret_ref", "snmp_ref", "enable_ref"))
        for prof in m.protocol_profiles.list():
            used.add(prof.get("secret_ref"))
    except Exception:
        return
    for ref in candidates - used:
        try:
            m.vault.delete_secret(ref)
        except Exception:
            pass


def copied_monitor_urls(spec, source_host, new_host):
    """Retarget source-host endpoints when copying a device."""
    from .appmon import parse_targets
    source = urllib.parse.urlsplit(source_host if "://" in source_host else "//" + source_host)
    target = urllib.parse.urlsplit(new_host if "://" in new_host else "//" + new_host)
    rows = []
    for url, expected in parse_targets(spec, source_host):
        parsed = urllib.parse.urlsplit(url)
        if parsed.hostname == source.hostname and target.netloc:
            parsed = parsed._replace(netloc=target.netloc, scheme=target.scheme or parsed.scheme)
        rows.append(urllib.parse.urlunsplit(parsed) + (f" {expected}" if expected is not None else ""))
    return "\n".join(rows)


def save_device(handler, form, sess):
    if not can(sess["role"], "manage_devices"):
        return handler._dashboard(sess, flash="Not permitted.")
    def g(key, default=""):
        return (form.get(key) or [default])[0]
    from .monitor_checks import EDITOR_FIELDS, editor_session_key
    structured = g("monitor_editor") == "1"
    if any(k in form for k in EDITOR_FIELDS) and form.get("monitor_editor") != ["1"]:
        return handler._send("Invalid configuration editor request.", 400)
    def resolve_editor():
        from .monitor_checks import editor_snapshot, materialize_editor
        import hmac
        m = handler.manager
        if (len(form.get("monitor_editor_token", [])) != 1 or
                (g("orig_name") and g("copy_from")) or not g("host").strip()):
            raise ValueError("Ambiguous or incomplete editor request.")
        source_name = g("orig_name").strip() or g("copy_from")
        with m.db.conn.lock:
            current, original = editor_snapshot(m.db.conn, source_name, editor_session_key(sess), validate=True)
            if not hmac.compare_digest(g("monitor_editor_token"), current):
                raise ValueError("Configuration changed; reload the editor.")
            types = [t for t in form.get("device_type", []) if t in {"system", "network", "application"}] or ["network"]
            ports, urls = materialize_editor(form, original, types)
            if g("copy_from") and not g("orig_name") and (urls.strip() or "application" in types):
                urls = copied_monitor_urls(urls, original["host"], g("host").strip())
            return ports, urls
    if g("preview_checks") == "1":
        # Same authorized POST/CSRF route; structured edits read saved configuration
        # only. No write, Vault access or network test.
        from .monitor_checks import config_preview
        import html
        def page(body):
            return ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
                    '<meta name="viewport" content="width=device-width,initial-scale=1">'
                    '<title>Offline check preview</title></head><body>' + body + '</body></html>')
        types = [t for t in form.get("device_type", []) if t in {"system", "network", "application"}] or ["network"]
        try:
            ports, urls = resolve_editor() if structured else (g("monitor_ports"), g("monitor_urls"))
            groups = config_preview({"host": g("host").strip(), "device_type": ",".join(types),
                                     "monitor_ports": ports, "monitor_urls": urls})
        except (ValueError, TypeError, UnicodeError):
            return handler._send(page('<div class="err">Configuration is invalid, stale or unavailable. Reload the editor and correct it. No settings saved.</div>'), 400)
        rows = "".join(f"<tr><td>{html.escape(kind)}</td><td>{row['configured']}</td><td>{row['with_expectation']}</td></tr>"
                       for kind, row in sorted(groups.items()))
        body = ('<div class="panel"><h2>Offline check preview</h2>'
                '<p>No settings saved. No network or credential check performed. Counts show the existing saved-target map, not execution admission.</p>'
                '<table><thead><tr><th>Check kind</th><th>Configured</th><th>With expectation</th></tr></thead><tbody>'
                + rows + '</tbody></table><p>Return using your browser Back button to continue editing.</p></div>')
        return handler._send(page(body))
    m = handler.manager
    name, orig = g("name").strip(), g("orig_name").strip()
    copy_from = g("copy_from")

    def error(message):
        return handler._device_form({"name": [orig]}, sess, draft=safe_draft(form),
                                    flash=message + " Secret fields must be re-entered.", status=400)
    types = [t for t in form.get("device_type", []) if t in {"system", "network", "application"}] or ["network"]
    app = set(types) == {"application"}
    old = m.inv.get(orig or name) or {}
    mode = g("cred_mode") or ("manual" if any(g(k) for k in ("ssh_username", "ssh_password", "snmp_user", "community")) else "saved")
    try:
        if structured and g("save_action") == "check":
            raise ValueError("This configuration editor supports save and offline preview only.")
        if not name or not g("host").strip():
            raise ValueError("Device name and host are required.")
        if orig and not old:
            raise ValueError("The original device no longer exists. Reload Devices before trying again.")
        if orig != name and m.inv.get(name):
            raise ValueError("That device name is already in use.")
        if not orig and old:
            raise ValueError("That device name is already in use. Open Edit device instead.")
        port = 22 if app else numeric_value("ssh_port", g("port", "22") or "22")
        command = "" if app else validate_config_collect_command(g("config_collect_command"))
        if structured:
            try:
                ports, urls = resolve_editor()
                form = dict(form, monitor_ports=[ports], monitor_urls=[urls])
            except (ValueError, TypeError, UnicodeError):
                raise ValueError("Configuration is stale, invalid or unavailable. Reload and re-enter replacements.") from None
        if copy_from and not orig and not structured:
            source = m.inv.get(copy_from)
            if not source:
                raise ValueError("The source device no longer exists. Reload the copy form.")
            if g("monitor_urls").strip() or "application" in types:
                form = dict(form)
                form["monitor_urls"] = [copied_monitor_urls(g("monitor_urls"), source["host"], g("host").strip())]

        if mode not in {"manual", "saved"}:
            raise ValueError("Choose saved credentials or credentials for this device.")
        if not app and g("snmp_port"):
            numeric_value("snmp_port", g("snmp_port"))
        if "system" in types:
            from .monitor_checks import advanced_checks
            advanced_checks({"host":g("host").strip(),"monitor_ports":g("monitor_ports")}, strict=True)
    except ValueError as exc:
        return error("Device not saved: invalid or stale configuration. Reload and re-enter replacements."
                     if structured else f"Device not saved: {exc}")
    # A device credential fork must not copy an old secret after a concurrent
    # rotation. Keep local DB -> Vault ordering through reference publication.
    with m.db.conn.lock, ExitStack() as stack:
        if structured:
            from .monitor_checks import editor_token
            import hmac
            try:
                current = editor_token(m.db.conn, orig or copy_from, editor_session_key(sess))
                if not hmac.compare_digest(g("monitor_editor_token"), current):
                    raise ValueError("Stale editor")
            except (ValueError, TypeError, UnicodeError):
                return error("Device not saved: configuration changed; reload the editor.")
        # Application-only entries never use credentials; lock the Vault only when
        # this save can create, keep or release a credential reference.
        touches_credentials = not app or any(old.get(k) for k in ("secret_ref", "snmp_ref", "enable_ref"))
        if touches_credentials and m.vault.exists():
            try:
                stack.enter_context(m.vault.guard())
            except (OSError,RuntimeError):
                return error("Device not saved: Vault busy or unavailable.")
        if (m.inv.get(orig or name) or {}) != old:
            return error("Device not saved: inventory changed; reload the form.")
        ssh_ref = g("secret_ref", old.get("secret_ref") or "").strip()
        snmp_ref = g("snmp_ref", old.get("snmp_ref") or "").strip()
        enable_ref = g("enable_ref", old.get("enable_ref") or "").strip()
        if not app and any(str(ref or "").startswith("cloud-monitor-") for ref in (ssh_ref,snmp_ref,enable_ref,old.get("secret_ref"),old.get("snmp_ref"),old.get("enable_ref"))):
            return error("Device not saved: dedicated cloud credentials cannot be reused for SSH or SNMP.")
        staged = []
        renamed = False
        try:
            if not app and mode == "manual":
                ssh = {key: g(field) for key, field in (("username", "ssh_username"), ("password", "ssh_password"),
                       ("enable_password", "enable_password"), ("key_path", "key_path"), ("key_passphrase", "key_passphrase"))}
                snmp = {k: g(k) for k in ("snmp_user", "community", "snmp_auth_proto", "snmp_auth_pass", "snmp_priv_proto", "snmp_priv_pass", "snmp_port")}
                if any(ssh.values()) or any(snmp.values()):
                    if not m.vault_ready() or not m.vault.exists():
                        return error("Device not saved: unlock or create the vault before saving credentials.")
                    for fields, previous, kind in ((ssh, old.get("secret_ref"), "ssh"), (snmp, old.get("snmp_ref"), "snmp")):
                        if not any(fields.values()):
                            continue
                        merged = dict(m.vault.get_secret(previous)) if previous else {}
                        if kind == "ssh" and old.get("enable_ref"):
                            enabled = m.vault.get_secret(old["enable_ref"])
                            merged["enable_password"] = enabled.get("enable_password") or enabled.get("password", "")
                        unchanged = dict(merged)
                        merged.update({k: v for k, v in fields.items() if v})
                        if previous and merged == unchanged and device_owned_ref(previous, orig or name) and not (orig and orig != name):
                            continue  # nothing new for this device's own entry; keep it
                        ref = f"{name}-{kind}-{uuid.uuid4().hex}"
                        staged.append(ref)
                        m.vault.set_secret(ref, **merged)
                        if kind == "ssh":
                            ssh_ref = ref
                            if merged.get("enable_password"):
                                enable_ref = ref
                        else:
                            snmp_ref = ref
            if orig and orig != name:
                m.rename_device(orig, name)
                renamed = True
            # Same-name edits and new/copy destinations must compare their
            # reviewed snapshot inside the inventory write transaction, not
            # merely under the process-local lock. Rename is a separate legacy
            # cross-storage operation and is not covered by this guard.
            editor_write = {}
            if structured and not renamed:
                editor_write = {"_editor_guard": (orig or copy_from, editor_session_key(sess),
                                                  g("monitor_editor_token")),
                                "create_only": not bool(orig)}
            m.inv.upsert(name=name, host=g("host").strip(), port=port,
                platform="generic" if app else g("platform").strip() or "generic", device_type=",".join(types),
                secret_ref="" if app else ssh_ref, snmp_ref="" if app else snmp_ref,
                enable_ref="" if app else enable_ref, snmp_version="" if app else g("snmp_version").strip(),
                use_key=False if app else bool(form.get("use_key")), legacy=False if app else bool(form.get("legacy")),
                scrub=False if app else bool(form.get("scrub")), enabled=bool(form.get("enabled")),
                netflow=False if app else bool(form.get("netflow")), monitor_ports="" if app else g("monitor_ports"),
                monitor_urls=g("monitor_urls"), config_collect_command=command,
                tags=g("tags").replace(",", " ").split(), notes=g("notes"), **editor_write)
        except Exception as exc:
            # Cross-file vault/archive/inventory changes are not one DB transaction.
            # Do not claim an atomic rollback after a storage failure.
            try:
                current = m.inv.get(name) or {}
                renamed = renamed or bool(orig and orig != name and current and not m.inv.get(orig))
                attached = any(current.get(k) in staged for k in ("secret_ref", "snmp_ref", "enable_ref"))
            except Exception:
                # Outcome cannot be established. Never delete possibly referenced secrets.
                return handler._dashboard(sess, flash="Device save outcome could not be confirmed. Review inventory and credentials before retrying.")
            if renamed or attached:
                detail = f" after renaming to '{name}'" if renamed else ""
                return handler._dashboard(sess, flash=f"Device save interrupted{detail}. Review this device and its credentials before retrying.")
            for ref in staged:
                try:
                    m.vault.delete_secret(ref)
                except Exception:
                    pass
            from .monitor_checks import EditorConflict
            if isinstance(exc, EditorConflict):
                return error("Device not saved: configuration or destination changed; reload the editor.")
            return error("Device not saved: credentials or inventory could not be updated. Check storage access and saved credential names.")
        # A structured offline edit can contain a URL with private components.
        # Preserve the operator audit, without duplicating raw target text.
        m.db.audit(sess["username"], "device_save", name,
                   "Offline configuration editor" if structured else g("host"))
        if not app:
            _release_replaced_refs(m, old, {orig, name}, {ssh_ref, snmp_ref, enable_ref})
        else:
            _release_replaced_refs(m, old, {orig, name}, set())
    from .web_ux import safe_next_path
    target = safe_next_path(g("return_to")) or "/device?" + urllib.parse.urlencode({"name": name})
    action = g("save_action")
    if action == "stay":
        return handler._redirect("/device-new?" + urllib.parse.urlencode({"name": name, "next": target}))
    if action == "check":
        return handler._start_collection({"name": [name], "return_to": [target]}, sess, "check")
    return handler._redirect(target)
