"""OPS-08: forward audit events and operational alerts to an existing SIEM over syslog.

NetConfig does not become a SIEM: it sends its own audit trail and new
operational alerts to the collector the organisation already runs, as
RFC 5424 syslog (structured data) or CEF inside RFC 5424, over UDP, TCP or
TLS (RFC 6587 octet-counted framing on TCP/TLS; TLS verifies the collector
certificate and name against the system trust store or a CA file).

Delivery position is saved per source (``siem_forward_cursor``), so a
restart resumes after the last row sent; on TCP/TLS the position moves only
after the whole batch was written, so a failure resends rather than loses
(at-least-once). UDP gives no delivery confirmation and is best-effort.
Forwarding starts at the rows present when it is enabled (no historical
flood). Each tick sends at most ``BATCH`` rows per source; when it is
switched off nothing is sent.
"""
import ipaddress
import re
import socket
import ssl
import time

SETTING = "siem_forward"
SOURCES = {"audit": "audit", "alerts": "operational_alerts"}
TRANSPORTS = ("udp", "tcp", "tls")
FORMATS = ("rfc5424", "cef")
BATCH = 500
MAX_MESSAGE = 2048
TIMEOUT = 5.0
INTERVAL = 10
PEN = 32473       # RFC 5612 documentation enterprise number for the structured-data ID
FACILITY = 20     # local4
_HOST = re.compile(r"(?=.{1,253}$)(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)*[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?")
_ALERT_SEVERITY = {"CRITICAL": 2, "MAJOR": 3, "MINOR": 4, "WARNING": 4, "INFO": 6}


# ---------------------------------------------------------------- configuration
def config(settings):
    cfg = settings.get(SETTING) or {}
    return cfg if isinstance(cfg, dict) else {}


def validate(form):
    host = str(form.get("host") or "").strip()
    try:
        ipaddress.ip_address(host)
    except ValueError:
        if not _HOST.fullmatch(host):
            raise ValueError("Enter the collector's host name or IP address.") from None
    try:
        port = int(str(form.get("port") or "").strip())
    except ValueError:
        port = 0
    if not 1 <= port <= 65535:
        raise ValueError("Port must be 1-65535.")
    transport = str(form.get("transport") or "")
    fmt = str(form.get("format") or "")
    if transport not in TRANSPORTS or fmt not in FORMATS:
        raise ValueError("Choose a transport (UDP, TCP, TLS) and a format (RFC 5424, CEF).")
    sources = [s for s in form.get("sources") or [] if s in SOURCES]
    if not sources:
        raise ValueError("Choose at least one source to forward.")
    ca_file = str(form.get("ca_file") or "").strip()
    if ca_file and (transport != "tls" or not ca_file.startswith("/") or len(ca_file) > 500):
        raise ValueError("A CA file is an absolute path and only applies to TLS.")
    return {"enabled": bool(form.get("enabled")), "host": host, "port": port, "transport": transport,
            "format": fmt, "sources": sorted(sources), "ca_file": ca_file}


# ---------------------------------------------------------------- formatting
def _sd(value):
    return str(value).replace("\\", "\\\\").replace('"', '\\"').replace("]", "\\]")


def _cef_header(value):
    return str(value).replace("\\", "\\\\").replace("|", "\\|").replace("\r", " ").replace("\n", " ")


def _cef_ext(value):
    return str(value).replace("\\", "\\\\").replace("=", "\\=").replace("\r", "\\r").replace("\n", "\\n")


def _stamp(ts):
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(ts)) + f".{int((ts % 1) * 1000):03d}Z"


def _clean(text, limit):
    return " ".join(str(text or "").split())[:limit]


def event(source, row):
    """Normalised event from an audit or alert row."""
    if source == "audit":
        return {"id": row["id"], "ts": float(row["ts"]), "severity": 5, "kind": "audit", "name": str(row["action"]),
                "fields": {"actor": row["actor"], "action": row["action"], "target": row["target"]},
                "text": _clean(row["detail"], 1200)}
    sev = _ALERT_SEVERITY.get(str(row["severity"]).upper(), 4)
    return {"id": row["id"], "ts": float(row["first_ts"]), "severity": sev, "kind": "alert", "name": str(row["event_type"]),
            "fields": {"device": row["device"], "event": row["event_type"], "severity": row["severity"],
                       "state": row["state"], "count": row["event_count"]},
            "text": _clean(row["message"], 1200)}


def format_message(ev, fmt, hostname):
    pri = FACILITY * 8 + ev["severity"]
    head = f"<{pri}>1 {_stamp(ev['ts'])} {hostname or '-'} netconfig - {ev['kind'].upper()}"
    if fmt == "cef":
        cef_sev = {2: 10, 3: 8, 4: 6, 5: 3, 6: 1}.get(ev["severity"], 3)
        ext = [f"rt={int(ev['ts'] * 1000)}", f"externalId={ev['id']}"]
        if ev["kind"] == "audit":
            ext += [f"suser={_cef_ext(ev['fields']['actor'])}", "cs1Label=target", f"cs1={_cef_ext(ev['fields']['target'])}"]
        else:
            ext += [f"dvchost={_cef_ext(ev['fields']['device'])}", "cs1Label=state", f"cs1={_cef_ext(ev['fields']['state'])}",
                    f"cnt={int(ev['fields']['count'] or 1)}"]
        ext.append(f"msg={_cef_ext(ev['text'])}")
        body = (f"CEF:0|NetConfig|NetConfig|2.0|{_cef_header(ev['kind'] + ':' + ev['name'])[:100]}|"
                f"{_cef_header(ev['name'])[:128]}|{cef_sev}|" + " ".join(ext))
        message = f"{head} - {body}"
    else:
        params = " ".join(f'{k}="{_sd(v)}"' for k, v in ev["fields"].items())
        message = f'{head} [netconfig@{PEN} id="{ev["id"]}" {params}] {ev["text"]}'
    data = message.encode("utf-8")
    return data[:MAX_MESSAGE].decode("utf-8", "ignore").encode("utf-8")


# ---------------------------------------------------------------- transport
class Sender:
    def __init__(self, cfg):
        self.cfg = cfg
        self.sock = None

    def __enter__(self):
        host, port, transport = self.cfg["host"], int(self.cfg["port"]), self.cfg["transport"]
        if transport == "udp":
            family = socket.AF_INET6 if ":" in host else socket.AF_INET
            self.sock = socket.socket(family, socket.SOCK_DGRAM)
            self.sock.settimeout(TIMEOUT)
            self.sock.connect((host, port))
        else:
            raw = socket.create_connection((host, port), timeout=TIMEOUT)
            if transport == "tls":
                ctx = ssl.create_default_context(cafile=self.cfg.get("ca_file") or None)
                ctx.minimum_version = ssl.TLSVersion.TLSv1_2
                raw = ctx.wrap_socket(raw, server_hostname=host)
            self.sock = raw
        return self

    def send(self, data):
        if self.cfg["transport"] == "udp":
            self.sock.send(data)
        else:
            self.sock.sendall(str(len(data)).encode() + b" " + data)

    def __exit__(self, *exc):
        # TLS: send close_notify first, so the collector sees a clean end of stream
        # (OpenSSL 3 receivers treat an abrupt TCP close as a truncation error).
        if isinstance(self.sock, ssl.SSLSocket):
            try:
                self.sock.unwrap()
            except (OSError, ValueError):
                pass
        try:
            self.sock.close()
        except (OSError, AttributeError):
            pass


# ---------------------------------------------------------------- forwarding
def _cursor(conn, source):
    return conn.execute("SELECT * FROM siem_forward_cursor WHERE source=?", (source,)).fetchone()


def _max_id(conn, source):
    row = conn.execute(f"SELECT MAX(id) AS id FROM {SOURCES[source]}").fetchone()
    return int(row["id"] or 0)


def _set(conn, source, **fields):
    current = _cursor(conn, source)
    if current is None:
        conn.execute("INSERT INTO siem_forward_cursor (source, last_id, sent_count, last_sent_ts, last_error, "
                     "last_error_ts, updated_ts) VALUES (?,?,?,?,?,?,?)",
                     (source, fields.get("last_id", 0), fields.get("sent_count", 0), fields.get("last_sent_ts"),
                      fields.get("last_error", ""), fields.get("last_error_ts"), time.time()))
    else:
        cols = ", ".join(f"{k}=?" for k in fields)
        conn.execute(f"UPDATE siem_forward_cursor SET {cols}, updated_ts=? WHERE source=?",
                     tuple(fields.values()) + (time.time(), source))
    conn.commit()


def start_positions(manager, sources):
    """Begin each newly enabled source at its current last row (no historical flood)."""
    conn = manager.db.conn
    for source in sources:
        if _cursor(conn, source) is None:
            _set(conn, source, last_id=_max_id(conn, source))


def tick(manager, *, sender=Sender, hostname=None):
    cfg = config(manager.settings)
    if not cfg.get("enabled"):
        return {}
    conn = manager.db.conn
    hostname = hostname or socket.gethostname().split(".")[0][:64] or "-"
    out = {}
    for source in cfg.get("sources") or []:
        if source not in SOURCES:
            continue
        current = _cursor(conn, source)
        if current is None:
            start_positions(manager, [source])
            current = _cursor(conn, source)
        rows = conn.execute(f"SELECT * FROM {SOURCES[source]} WHERE id>? ORDER BY id LIMIT ?",
                            (int(current["last_id"]), BATCH)).fetchall()
        if not rows:
            out[source] = 0
            continue
        sent, last = 0, int(current["last_id"])
        try:
            with sender(cfg) as link:
                for row in rows:
                    link.send(format_message(event(source, dict(row)), cfg["format"], hostname))
                    sent += 1
                    if cfg["transport"] == "udp":
                        last = int(row["id"])
                if cfg["transport"] != "udp":
                    last = int(rows[-1]["id"])
            _set(conn, source, last_id=last, sent_count=int(current["sent_count"]) + sent, last_sent_ts=time.time(),
                 last_error="")
        except (OSError, ssl.SSLError, ValueError) as exc:
            _set(conn, source, last_id=last, sent_count=int(current["sent_count"]) + (sent if cfg["transport"] == "udp" else 0),
                 last_error=f"{type(exc).__name__}: {str(exc)[:200]}", last_error_ts=time.time())
            sent = sent if cfg["transport"] == "udp" else 0
        out[source] = sent
    return out


def send_test(manager, actor, *, sender=Sender):
    cfg = config(manager.settings)
    if not cfg.get("host"):
        raise ValueError("Save the collector settings first.")
    ev = {"id": 0, "ts": time.time(), "severity": 6, "kind": "test", "name": "test",
          "fields": {"actor": actor}, "text": "NetConfig SIEM forwarding test message"}
    try:
        with sender(cfg) as link:
            link.send(format_message(ev, cfg["format"], socket.gethostname().split(".")[0][:64] or "-"))
    except (OSError, ssl.SSLError) as exc:
        raise ValueError(f"Test message not sent: {type(exc).__name__}: {str(exc)[:200]}") from None
    manager.db.audit(actor, "siem_forward_test", f"{cfg['transport']}://{cfg['host']}:{cfg['port']}", cfg["format"])


def status(manager):
    conn = manager.db.conn
    out = []
    for source in SOURCES:
        row = _cursor(conn, source)
        newest = _max_id(conn, source)
        item = dict(row) if row else {"source": source, "last_id": None, "sent_count": 0, "last_sent_ts": None,
                                      "last_error": "", "last_error_ts": None}
        item["pending"] = max(0, newest - int(item["last_id"])) if item["last_id"] is not None else None
        out.append(item)
    return out


def poller(manager, stop):
    while not stop.is_set():
        try:
            if config(manager.settings).get("enabled") and manager.scheduler_leader("siem-forward"):
                tick(manager)
        except Exception as exc:     # never let forwarding stop the console
            try:
                manager.db.audit("scheduler", "siem_forward_failed", "", str(exc)[:300])
            except Exception:
                pass
        stop.wait(INTERVAL)
