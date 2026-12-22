"""Zero-dependency SMTP mailer for alert notifications (stdlib smtplib + email).

SMTP configuration lives in settings (host/port/from/to/starttls/user). The
password, if any, is kept in the vault under the reserved secret name
``__smtp__`` (key ``password``) so it is never written to settings.json.
"""
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formatdate

SMTP_SECRET = "__smtp__"
PARTIAL_ACCEPTANCE = "SMTP partial recipient acceptance; automatic retry suppressed"


def smtp_config(settings):
    return {
        "enabled": bool(settings.get("smtp_enabled")),
        "host": settings.get("smtp_host", ""),
        "port": int(settings.get("smtp_port", 587) or 587),
        "starttls": bool(settings.get("smtp_starttls", True)),
        "user": settings.get("smtp_user", ""),
        "from": settings.get("smtp_from", ""),
        "to": settings.get("smtp_to", ""),
    }


def _recipients(cfg):
    return [a.strip() for a in (cfg.get("to") or "").replace(";", ",").split(",") if a.strip()]


def resolve_auth(manager):
    """Return (password, oauth_token) for the SMTP send, based on settings.
    O365 OAuth (XOAUTH2) takes precedence when enabled; else the vault SMTP
    password; else neither (open relay)."""
    settings = manager.settings
    if settings.get("o365_enabled"):
        from . import oauth
        secret = None
        try:
            if manager.vault_ready():
                secret = manager.vault.get_secret(oauth.O365_SECRET).get("client_secret")
        except Exception:
            secret = None
        tok, _err = oauth.get_token(settings, secret)
        return None, (tok.get("access_token") if tok else None)
    pw = None
    try:
        if manager.vault_ready():
            pw = manager.vault.get_secret(SMTP_SECRET).get("password")
    except Exception:
        pw = None
    return pw, None


def _send_message(cfg, subject, body, password, oauth_token, timeout, factory, progress=None):
    to = _recipients(cfg)
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = cfg["from"] or (cfg["user"] or "netconfig@localhost")
    msg["To"] = ", ".join(to)
    msg["Date"] = formatdate(localtime=True)
    msg.set_content(body)
    server = factory(cfg["host"], cfg["port"], timeout=timeout)
    try:
        server.ehlo()
        if cfg["starttls"]:
            server.starttls(context=ssl.create_default_context())
            server.ehlo()
        if oauth_token and cfg["user"]:
            from . import oauth
            server.auth("XOAUTH2",lambda: oauth.xoauth2_string(cfg["user"], oauth_token))
        elif cfg["user"] and password:
            server.login(cfg["user"], password)
        if progress is not None:
            progress["submitting"] = True
        return server.send_message(msg)
    finally:
        try:
            server.quit()
        except Exception:
            pass


def send_mail(settings, subject, body, password=None, oauth_token=None,
              timeout=10, _smtp=smtplib.SMTP):
    """Legacy transport result. Keep existing whole-batch retry semantics."""
    cfg = smtp_config(settings)
    if not cfg["host"]:
        return False, "no SMTP host configured"
    to = _recipients(cfg)
    if not to:
        return False, "no recipients configured"
    try:
        refused = _send_message(cfg,subject,body,password,oauth_token,timeout,_smtp)
        if refused:
            return False, PARTIAL_ACCEPTANCE
        return True, f"sent to {', '.join(to)}"
    except Exception as e:
        return False, f"{type(e).__name__}: {e}"


ACCEPTED, NOT_SENT, REJECTED, UNKNOWN, PARTIAL = "ACCEPTED", "NOT_SENT", "REJECTED", "UNKNOWN", "PARTIAL"


def _code(exc):
    code = getattr(exc, "smtp_code", None)
    return code if type(code) is int else None


def send_mail_outcome(settings, subject, body, password=None, oauth_token=None,
                      timeout=10, _smtp=smtplib.SMTP):
    """Whole-envelope send with a retry-safety classification.

    NOT_SENT: definitely not submitted (failure before the message handover,
    sender or every recipient refused, or an explicit temporary rejection of
    the message) -- safe to retry. REJECTED: explicit permanent refusal.
    UNKNOWN: failure during the handover -- never retry. PARTIAL: some
    recipients accepted -- never retry the whole envelope.
    """
    cfg = smtp_config(settings)
    if not cfg["host"]:
        return NOT_SENT, "no SMTP host configured"
    to = _recipients(cfg)
    if not to:
        return NOT_SENT, "no recipients configured"
    progress = {"submitting": False}
    try:
        refused = _send_message(cfg, subject, body, password, oauth_token, timeout, _smtp, progress)
    except smtplib.SMTPRecipientsRefused as exc:
        codes = [v[0] if isinstance(v, (list, tuple)) and v and type(v[0]) is int else None
                 for v in (exc.recipients or {}).values()]
        permanent = bool(codes) and all(c is not None and c >= 500 for c in codes)
        return (REJECTED if permanent else NOT_SENT), "SMTPRecipientsRefused"
    except (smtplib.SMTPSenderRefused, smtplib.SMTPDataError) as exc:
        code = _code(exc)
        if code is not None and 400 <= code < 500:
            return NOT_SENT, f"{type(exc).__name__}: {code}"
        if code is not None and 500 <= code < 600:
            return REJECTED, f"{type(exc).__name__}: {code}"
        return UNKNOWN, type(exc).__name__
    except Exception as exc:
        if not progress["submitting"]:
            return NOT_SENT, f"{type(exc).__name__}: {exc}"
        return UNKNOWN, type(exc).__name__
    if refused:
        return PARTIAL, PARTIAL_ACCEPTANCE
    return ACCEPTED, f"sent to {', '.join(to)}"


def send_mail_receipts(settings,subject,body,password=None,oauth_token=None,
                       timeout=10,_smtp=smtplib.SMTP):
    """One SMTP envelope with exact per-RCPT outcomes; no retry on ambiguity.

    ACCEPTED is submission-server acceptance, not final mailbox delivery.
    Do not retain arbitrary remote response text or exception contents.
    """
    cfg=smtp_config(settings)
    to=_recipients(cfg)
    unknown={a:("UNKNOWN",None) for a in to}
    if not cfg["host"] or not to or len(to)!=len(set(to)):
        return unknown
    all_refused=False
    try:
        refused=_send_message(cfg,subject,body,password,oauth_token,timeout,_smtp)
    except smtplib.SMTPRecipientsRefused as exc:
        refused=exc.recipients
        all_refused=True
    except Exception:
        return unknown
    if not isinstance(refused,dict) or set(refused)-set(to) or (all_refused and set(refused)!=set(to)):
        return unknown
    result={}
    for a in to:
        if a not in refused:
            result[a]=("ACCEPTED",None)
            continue
        v=refused[a]
        if not isinstance(v,(list,tuple)) or len(v)!=2 or type(v[0]) is not int or not 400<=v[0]<600:
            return unknown
        result[a]=("RETRY" if v[0]<500 else "REJECTED",v[0])
    return result
