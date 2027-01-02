"""CFG-07: firmware advisory (CVE) and end-of-support matching. Never contacts a vendor or a device.

An administrator obtains a vendor's security advisories or end-of-life list,
writes it in the ``netconfig-advisories-1`` JSON format below and places the
file in the advisory directory (``NETCONFIG_ADVISORY_DIR`` or
``$NETCONFIG_HOME/advisories``). Importing it records where it came from
(source name, optional URL, the date it was retrieved, file SHA-256) and
replaces any earlier import of the same source. Nothing is downloaded.

    {"format": "netconfig-advisories-1",
     "source": "Cisco PSIRT", "source_url": "https://...", "retrieved": "2026-12-20",
     "advisories": [{"id": "CVE-2025-0001", "vendor": "Cisco", "models": ["C9300-*"],
                     "affected": ["<17.9.5", ">=17.12 <17.12.4"], "fixed": "17.12.4",
                     "severity": "high", "title": "...", "url": "https://..."}],
     "lifecycle": [{"vendor": "Cisco", "models": ["WS-C2960X-*"],
                    "end_of_sale": "2022-10-30", "end_of_support": "2027-10-31"}]}

Each ``affected`` item is one range; a version is affected when any range
holds. A range is either a version (``*`` allowed) or space-separated
comparisons (``<``, ``<=``, ``>``, ``>=``, ``=``) that must all hold.

Matching uses only the model and software version the device itself reports
in ENTITY-MIB (see ``hardware_mib.hardware_inventory``). A device that has
not reported its model cannot be checked and is listed as such; a device
whose model matches but whose version is unknown is "unknown", never "not
affected". A source retrieved more than ``STALE_DAYS`` ago is marked stale on
every result that relies on it.
"""
import calendar
import fnmatch
import hashlib
import json
import os
import re
import stat
import time

FORMAT = "netconfig-advisories-1"
STALE_DAYS = 90
SUPPORT_WARNING_DAYS = 365
MAX_FILE_BYTES = 4 * 1024 * 1024
MAX_ADVISORIES = 5000
MAX_LIFECYCLE = 2000
MAX_LIST = 32
SEVERITIES = ("critical", "high", "medium", "low", "info")
_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,199}")
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
_COMPARISON = re.compile(r"(<=|>=|<|>|=)(.+)")
_VERSION = re.compile(r"v?\d[0-9a-z.()_+-]{0,63}")
_GLOB = re.compile(r"v?\d[0-9a-z.()_+*-]{0,63}")


def advisory_dir(manager):
    return os.environ.get("NETCONFIG_ADVISORY_DIR") or os.path.join(manager.paths.home, "advisories")


# ---------------------------------------------------------------- versions
def normalize_version(value):
    """Lower-case, without a leading 'v' and anything after whitespace or a
    comma (FortiOS "v7.2.5,build1517" -> "7.2.5")."""
    text = re.split(r"[\s,]", str(value or "").strip().lower(), maxsplit=1)[0]
    return text[1:] if text.startswith("v") and text[1:2].isdigit() else text


def version_key(value):
    """Ordering key: numbers compare as numbers, letters as text, and a
    number sorts after letters at the same position (17.9.4a > 17.9.4,
    15.2(7)E3 > 15.2(7)E2)."""
    return tuple((1, int(t), "") if t.isdigit() else (0, 0, t)
                 for t in re.findall(r"\d+|[a-z]+", normalize_version(value)))


def _compare(op, left, right):
    a, b = version_key(left), version_key(right)
    return {"<": a < b, "<=": a <= b, ">": a > b, ">=": a >= b, "=": a == b}[op]


def parse_range(text):
    """Return a list of (op, version) for a comparison range, or [("glob", pattern)]."""
    text = str(text or "").strip().lower()
    if not text or len(text) > 100 or not text.isprintable():
        raise ValueError("an affected range must be 1-100 printable characters")
    parts = text.split()
    if not any(p[0] in "<>=" for p in parts):
        if len(parts) != 1 or not _GLOB.fullmatch(parts[0]):
            raise ValueError(f"'{text}' is not a version or comparison range")
        return [("glob", normalize_version(parts[0]))]
    out = []
    for part in parts:
        m = _COMPARISON.fullmatch(part)
        if not m or not _VERSION.fullmatch(m.group(2)):
            raise ValueError(f"'{part}' in '{text}' is not a comparison such as <17.9.5 or >=7.2")
        out.append((m.group(1), m.group(2)))
    return out


def in_range(version, clauses):
    if clauses[0][0] == "glob":
        return fnmatch.fnmatchcase(normalize_version(version), clauses[0][1])
    return all(_compare(op, version, bound) for op, bound in clauses)


def is_affected(version, ranges):
    return any(in_range(version, parse_range(r)) for r in ranges)


# ---------------------------------------------------------------- import
def _text(value, field, limit, required=True):
    value = "" if value is None else str(value).strip()
    if (required and not value) or len(value) > limit or not value.isprintable():
        raise ValueError(f"{field} is required, printable and at most {limit} characters." if required
                         else f"{field} must be printable and at most {limit} characters.")
    return value


def _date(value, field, required=True):
    value = "" if value is None else str(value).strip()
    if not value and not required:
        return ""
    if not _DATE.fullmatch(value):
        raise ValueError(f"{field} must be a date in YYYY-MM-DD form.")
    try:
        time.strptime(value, "%Y-%m-%d")
    except ValueError:
        raise ValueError(f"{field} is not a real date: {value}.") from None
    return value


def _url(value, field):
    value = _text(value, field, 500, required=False)
    if value and not value.startswith("https://"):
        raise ValueError(f"{field} must start with https://.")
    return value


def _models(value, where):
    if not isinstance(value, list) or not value or len(value) > MAX_LIST:
        raise ValueError(f"{where}: models must be a list of 1-{MAX_LIST} model patterns.")
    return [_text(v, f"{where}: model pattern", 128) for v in value]


def _day(text):
    return calendar.timegm(time.strptime(text, "%Y-%m-%d"))


def parse_document(raw, *, now=None):
    """Validate a whole advisory file. Any invalid entry refuses the file;
    the message names the entry."""
    now = time.time() if now is None else float(now)
    try:
        doc = json.loads(raw)
    except (ValueError, UnicodeDecodeError) as exc:
        raise ValueError(f"The file is not valid JSON: {exc}.") from None
    if not isinstance(doc, dict) or doc.get("format") != FORMAT:
        raise ValueError(f'The file must be a JSON object with "format": "{FORMAT}".')
    source = _text(doc.get("source"), "source", 100)
    retrieved = _date(doc.get("retrieved"), "retrieved")
    if _day(retrieved) > now + 86400:
        raise ValueError("retrieved is in the future; enter the date the list was obtained.")
    advisories, lifecycle = doc.get("advisories") or [], doc.get("lifecycle") or []
    if not isinstance(advisories, list) or not isinstance(lifecycle, list):
        raise ValueError("advisories and lifecycle must be lists.")
    if not advisories and not lifecycle:
        raise ValueError("The file has no advisories or lifecycle entries.")
    if len(advisories) > MAX_ADVISORIES or len(lifecycle) > MAX_LIFECYCLE:
        raise ValueError(f"At most {MAX_ADVISORIES} advisories and {MAX_LIFECYCLE} lifecycle entries per file.")
    out_adv, seen = [], set()
    for n, item in enumerate(advisories, 1):
        where = f"advisories[{n}]"
        if not isinstance(item, dict):
            raise ValueError(f"{where} must be an object.")
        ident = _text(item.get("id"), f"{where}: id", 64)
        if ident.lower() in seen:
            raise ValueError(f"{where}: {ident} appears twice.")
        seen.add(ident.lower())
        ranges = item.get("affected")
        if not isinstance(ranges, list) or not ranges or len(ranges) > MAX_LIST:
            raise ValueError(f"{where}: affected must be a list of 1-{MAX_LIST} version ranges.")
        try:
            ranges = [str(r).strip() for r in ranges]
            for r in ranges:
                parse_range(r)
        except ValueError as exc:
            raise ValueError(f"{where} ({ident}): {exc}.") from None
        severity = _text(item.get("severity") or "info", f"{where}: severity", 16).lower()
        if severity not in SEVERITIES:
            raise ValueError(f"{where}: severity must be one of {', '.join(SEVERITIES)}.")
        fixed = _text(item.get("fixed"), f"{where}: fixed", 64, required=False)
        out_adv.append({"ident": ident, "vendor": _text(item.get("vendor"), f"{where}: vendor", 64),
                        "models": _models(item.get("models"), where), "affected": ranges, "fixed": fixed,
                        "severity": severity, "title": _text(item.get("title"), f"{where}: title", 300, required=False),
                        "url": _url(item.get("url"), f"{where}: url")})
    out_life = []
    for n, item in enumerate(lifecycle, 1):
        where = f"lifecycle[{n}]"
        if not isinstance(item, dict):
            raise ValueError(f"{where} must be an object.")
        eos = _date(item.get("end_of_support"), f"{where}: end_of_support")
        sale = _date(item.get("end_of_sale"), f"{where}: end_of_sale", required=False)
        out_life.append({"vendor": _text(item.get("vendor"), f"{where}: vendor", 64),
                         "models": _models(item.get("models"), where), "end_of_sale": sale,
                         "end_of_support": eos, "url": _url(item.get("url"), f"{where}: url")})
    return {"source": source, "source_url": _url(doc.get("source_url"), "source_url"), "retrieved": retrieved,
            "advisories": out_adv, "lifecycle": out_life}


def _read_file(manager, filename):
    if not isinstance(filename, str) or not _NAME.fullmatch(filename):
        raise ValueError("Use the advisory file name only (letters, digits, '.', '_', '+', '-').")
    base = advisory_dir(manager)
    path = os.path.join(base, filename)
    try:
        st = os.lstat(path)
    except FileNotFoundError:
        raise ValueError(f"{filename} is not in {base}.") from None
    if not stat.S_ISREG(st.st_mode):
        raise ValueError(f"{filename} must be a regular file, not a link or directory.")
    if st.st_size <= 0 or st.st_size > MAX_FILE_BYTES:
        raise ValueError("The advisory file must be between 1 byte and 4 MiB.")
    with open(path, "rb") as fh:
        return fh.read(MAX_FILE_BYTES + 1)


def import_file(manager, actor, filename, *, now=None):
    now = time.time() if now is None else float(now)
    raw = _read_file(manager, filename)
    doc = parse_document(raw, now=now)
    digest = hashlib.sha256(raw).hexdigest()
    conn = manager.db.conn
    try:
        old = conn.execute("SELECT id FROM advisory_sources WHERE name=?", (doc["source"],)).fetchone()
        if old is not None:
            conn.execute("DELETE FROM advisory_entries WHERE source_id=?", (old["id"],))
            conn.execute("DELETE FROM advisory_sources WHERE id=?", (old["id"],))
        cur = conn.execute(
            "INSERT INTO advisory_sources (name, source_url, retrieved, filename, sha256, advisory_count, "
            "lifecycle_count, imported_by, imported_ts) VALUES (?,?,?,?,?,?,?,?,?)",
            (doc["source"], doc["source_url"], doc["retrieved"], filename, digest, len(doc["advisories"]),
             len(doc["lifecycle"]), actor, now))
        source_id = cur.lastrowid if getattr(cur, "lastrowid", None) else conn.execute(
            "SELECT id FROM advisory_sources WHERE name=?", (doc["source"],)).fetchone()["id"]
        for a in doc["advisories"]:
            conn.execute(
                "INSERT INTO advisory_entries (source_id, kind, ident, vendor, models, affected, fixed, severity, "
                "title, url, end_of_sale, end_of_support) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                (source_id, "advisory", a["ident"], a["vendor"], json.dumps(a["models"]), json.dumps(a["affected"]),
                 a["fixed"], a["severity"], a["title"], a["url"], "", ""))
        for item in doc["lifecycle"]:
            conn.execute(
                "INSERT INTO advisory_entries (source_id, kind, ident, vendor, models, affected, fixed, severity, "
                "title, url, end_of_sale, end_of_support) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                (source_id, "lifecycle", "", item["vendor"], json.dumps(item["models"]), "[]", "", "", "",
                 item["url"], item["end_of_sale"], item["end_of_support"]))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    manager.db.audit(actor, "advisory_import", doc["source"], json.dumps(
        {"file": filename, "sha256": digest, "retrieved": doc["retrieved"], "advisories": len(doc["advisories"]),
         "lifecycle": len(doc["lifecycle"]), "replaced": old is not None}))
    return source_id, doc, old is not None


def delete_source(manager, actor, source_id):
    conn = manager.db.conn
    row = conn.execute("SELECT * FROM advisory_sources WHERE id=?", (int(source_id),)).fetchone()
    if row is None:
        raise ValueError("That advisory source does not exist.")
    try:
        conn.execute("DELETE FROM advisory_entries WHERE source_id=?", (row["id"],))
        conn.execute("DELETE FROM advisory_sources WHERE id=?", (row["id"],))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    manager.db.audit(actor, "advisory_source_delete", row["name"], json.dumps({"sha256": row["sha256"]}))
    return row["name"]


def sources(manager, *, now=None):
    now = time.time() if now is None else float(now)
    out = []
    for r in manager.db.conn.execute("SELECT * FROM advisory_sources ORDER BY name"):
        item = dict(r)
        item["age_days"] = max(0, int((now - _day(item["retrieved"])) // 86400))
        item["stale"] = item["age_days"] > STALE_DAYS
        out.append(item)
    return out


# ---------------------------------------------------------------- matching
def _entries(manager):
    rows = manager.db.conn.execute(
        "SELECT e.*, s.name AS source FROM advisory_entries e JOIN advisory_sources s ON s.id=e.source_id "
        "ORDER BY e.id").fetchall()
    out = []
    for r in rows:
        item = dict(r)
        item["models"] = json.loads(item["models"])
        item["affected"] = json.loads(item["affected"])
        out.append(item)
    return out


def _model_matches(model, patterns):
    return any(fnmatch.fnmatchcase(model.lower(), p.lower()) for p in patterns)


def device_identity(manager, device):
    from .web_hardware_inventory import device_inventory
    chassis = [i for i in device_inventory(manager, device) if i["class"] in ("chassis", "stack")]
    if not chassis:
        return "", ""
    return chassis[0]["model"] or "", chassis[0]["sw_rev"] or ""


def evaluate(manager, *, now=None, devices=None):
    """Exposure of every device (or the named ones) to imported advisories
    and lifecycle dates."""
    now = time.time() if now is None else float(now)
    srcs = {s["name"]: s for s in sources(manager, now=now)}
    entries = _entries(manager)
    names = devices if devices is not None else [d["name"] for d in manager.inv.all()]
    findings, lifecycle, unchecked = [], [], []
    for name in names:
        model, version = device_identity(manager, name)
        if not model:
            unchecked.append({"device": name, "reason": "model not reported (ENTITY-MIB)"})
            continue
        for e in entries:
            if not _model_matches(model, e["models"]):
                continue
            src = srcs[e["source"]]
            base = {"device": name, "model": model, "version": version, "source": e["source"],
                    "retrieved": src["retrieved"], "stale": src["stale"], "vendor": e["vendor"], "url": e["url"]}
            if e["kind"] == "lifecycle":
                days = int((_day(e["end_of_support"]) - now) // 86400)
                state = ("past" if days < 0 else "soon" if days <= SUPPORT_WARNING_DAYS else "supported")
                lifecycle.append(dict(base, end_of_sale=e["end_of_sale"], end_of_support=e["end_of_support"],
                                      days=days, state=state))
                continue
            if not version:
                state = "unknown"
            else:
                state = "affected" if is_affected(version, e["affected"]) else "not_affected"
            findings.append(dict(base, advisory=e["ident"], severity=e["severity"], title=e["title"],
                                 fixed=e["fixed"], affected=e["affected"], state=state))
    order = {s: i for i, s in enumerate(SEVERITIES)}
    findings.sort(key=lambda f: ({"affected": 0, "unknown": 1, "not_affected": 2}[f["state"]],
                                 order[f["severity"]], f["device"], f["advisory"]))
    lifecycle.sort(key=lambda f: (f["days"], f["device"]))
    return {"findings": findings, "lifecycle": lifecycle, "unchecked": unchecked, "sources": list(srcs.values())}


def fixes_for_image(manager, image, *, now=None, findings=None):
    """Advisories currently affecting devices whose model matches the image
    and that the image's version is outside of (CFG-08 planning aid)."""
    out = []
    if findings is None:
        findings = evaluate(manager, now=now)["findings"]
    for f in findings:
        if f["state"] != "affected" or not fnmatch.fnmatchcase(f["model"].lower(), image["model_pattern"].lower()):
            continue
        if not is_affected(image["version"], f["affected"]):
            out.append(f)
    return out


_SEVERITY_RANK = {s: i for i, s in enumerate(SEVERITIES)}


def deduplicate_advisories(entries):
    """Merge duplicate advisory IDs across batches, keeping highest severity."""
    merged = {}
    for raw in entries or ():
        if not isinstance(raw, dict):
            continue
        ident = str(raw.get("id") or "").strip()
        if not ident:
            continue
        key = ident.lower()
        cur = merged.get(key)
        models = [str(m).strip() for m in (raw.get("models") or []) if str(m).strip()]
        affected = [str(a).strip() for a in (raw.get("affected") or []) if str(a).strip()]
        sev = str(raw.get("severity") or "medium").strip().lower()
        if sev not in _SEVERITY_RANK:
            sev = "medium"
        if cur is None:
            merged[key] = {
                "id": ident,
                "vendor": str(raw.get("vendor") or "").strip(),
                "models": list(dict.fromkeys(models)),
                "affected": list(dict.fromkeys(affected)),
                "fixed": str(raw.get("fixed") or "").strip(),
                "severity": sev,
                "title": str(raw.get("title") or "").strip(),
                "url": str(raw.get("url") or "").strip(),
            }
        else:
            cur["models"] = list(dict.fromkeys(cur["models"] + models))
            cur["affected"] = list(dict.fromkeys(cur["affected"] + affected))
            if _SEVERITY_RANK[sev] < _SEVERITY_RANK[cur["severity"]]:
                cur["severity"] = sev
            if not cur["fixed"] and raw.get("fixed"):
                cur["fixed"] = str(raw.get("fixed")).strip()
            if not cur["title"] and raw.get("title"):
                cur["title"] = str(raw.get("title")).strip()
            if not cur["url"] and raw.get("url"):
                cur["url"] = str(raw.get("url")).strip()
    return list(merged.values())


def normalize_csv_feed(raw_csv, *, source, retrieved, source_url="", now=None):
    """Convert a vendor CSV advisory export into validated ``netconfig-advisories-1`` JSON bytes."""
    import csv
    import io

    text = raw_csv.decode("utf-8") if isinstance(raw_csv, (bytes, bytearray)) else str(raw_csv or "")
    reader = csv.DictReader(io.StringIO(text))
    raw_entries = []
    for row in reader:
        ident = str(row.get("id") or "").strip()
        if not ident:
            continue
        models = [m.strip() for m in str(row.get("models") or "").split(";") if m.strip()]
        affected = [a.strip() for a in str(row.get("affected") or "").split(";") if a.strip()]
        raw_entries.append({
            "id": ident,
            "vendor": str(row.get("vendor") or "").strip(),
            "models": models,
            "affected": affected,
            "fixed": str(row.get("fixed") or "").strip(),
            "severity": str(row.get("severity") or "medium").strip().lower(),
            "title": str(row.get("title") or "").strip(),
            "url": str(row.get("url") or "").strip(),
        })
    deduped = deduplicate_advisories(raw_entries)
    doc = {
        "format": FORMAT,
        "source": source,
        "source_url": source_url,
        "retrieved": retrieved,
        "advisories": deduped,
        "lifecycle": [],
    }
    raw_json = json.dumps(doc, indent=2, sort_keys=True)
    parse_document(raw_json, now=now)
    return raw_json.encode("utf-8")
