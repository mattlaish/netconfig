"""CFG-08 (part 1): firmware image catalog and upgrade readiness. Never touches a device.

Images are placed by an OS administrator in the firmware directory
(``NETCONFIG_FIRMWARE_DIR`` or ``$NETCONFIG_HOME/firmware``) and registered
with the checksum the vendor publishes (SHA-256, SHA-512 or MD5). An image
whose computed checksum does not match is refused.

A readiness check for one device and one image records, with evidence:
image still present and unchanged, device model matches the image, the
running version is known and differs, a recent configuration backup
exists, a maintenance window is scheduled, and the device answered its last
poll. "Ready" means every check passed. Copying, installing or rebooting is
not implemented: this is the planning step that must precede any approved
upgrade.
"""
import calendar
import fnmatch
import hashlib
import json
import os
import re
import stat
import time

MAX_IMAGE_BYTES = 4 * 1024 ** 3
BACKUP_MAX_AGE = 24 * 3600
_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,199}")
_ALGORITHMS = {32: "md5", 64: "sha256", 128: "sha512"}


def image_dir(manager):
    return os.environ.get("NETCONFIG_FIRMWARE_DIR") or os.path.join(manager.paths.home, "firmware")


def _text(value, field, limit, required=True):
    value = str(value or "").strip()
    if (required and not value) or len(value) > limit or not value.isprintable():
        raise ValueError(f"{field} is required, printable and at most {limit} characters.")
    return value


def _open_image(manager, filename):
    if not isinstance(filename, str) or not _NAME.fullmatch(filename):
        raise ValueError("Use the image file name only (letters, digits, '.', '_', '+', '-').")
    base = image_dir(manager)
    path = os.path.join(base, filename)
    try:
        st = os.lstat(path)
    except FileNotFoundError:
        raise ValueError(f"{filename} is not in {base}.") from None
    if not stat.S_ISREG(st.st_mode):
        raise ValueError(f"{filename} must be a regular file, not a link or directory.")
    if st.st_size <= 0 or st.st_size > MAX_IMAGE_BYTES:
        raise ValueError("The image must be between 1 byte and 4 GiB.")
    return path, st


def _digests(path, names):
    hashes = {n: hashlib.new(n) for n in names}
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1024 * 1024), b""):
            for h in hashes.values():
                h.update(block)
    return {n: h.hexdigest() for n, h in hashes.items()}


def register(manager, actor, *, vendor, model_pattern, version, filename, published_checksum, notes=""):
    vendor = _text(vendor, "Vendor", 64)
    model_pattern = _text(model_pattern, "Model pattern", 128)
    version = _text(version, "Version", 64)
    notes = _text(notes, "Notes", 200, required=False)
    checksum = str(published_checksum or "").strip().lower()
    if not re.fullmatch(r"[0-9a-f]+", checksum) or len(checksum) not in _ALGORITHMS:
        raise ValueError("Enter the vendor's published MD5 (32), SHA-256 (64) or SHA-512 (128) hex checksum.")
    algorithm = _ALGORITHMS[len(checksum)]
    path, st = _open_image(manager, filename)
    digests = _digests(path, {"sha256", algorithm})
    if digests[algorithm] != checksum:
        raise ValueError(f"The {algorithm.upper()} of {filename} does not match the published checksum; "
                         "the image was not registered.")
    now = time.time()
    db = manager.db
    cur = db.conn.execute(
        "INSERT INTO firmware_images (vendor, model_pattern, version, filename, size, sha256, published_algorithm, "
        "published_checksum, notes, added_by, added_ts) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        (vendor, model_pattern, version, filename, st.st_size, digests["sha256"], algorithm, checksum, notes,
         actor, now))
    image_id = cur.lastrowid if getattr(cur, "lastrowid", None) else db.conn.execute(
        "SELECT MAX(id) AS id FROM firmware_images").fetchone()["id"]
    db.conn.commit()
    db.audit(actor, "firmware_image_register", filename,
             json.dumps({"id": image_id, "version": version, "sha256": digests["sha256"], "verified_with": algorithm}))
    return image_id


def images(manager):
    return [dict(r) for r in manager.db.conn.execute("SELECT * FROM firmware_images ORDER BY vendor, version, id")]


def _check(cid, label, state, detail):
    return {"id": cid, "label": label, "state": state, "detail": detail}


def readiness(manager, device, image_id, *, now=None):
    now = time.time() if now is None else float(now)
    image = manager.db.conn.execute("SELECT * FROM firmware_images WHERE id=?", (int(image_id),)).fetchone()
    dev = manager.inv.get(device)
    if image is None or dev is None:
        raise ValueError("Choose an existing device and registered image.")
    image = dict(image)
    checks = []
    try:
        path, st = _open_image(manager, image["filename"])
        same = st.st_size == image["size"] and _digests(path, {"sha256"})["sha256"] == image["sha256"]
        checks.append(_check("image", "Image present and unchanged", "pass" if same else "fail",
                             "SHA-256 matches the registered image." if same else "The file changed since it was registered."))
    except ValueError as exc:
        checks.append(_check("image", "Image present and unchanged", "fail", str(exc)))
    from .web_hardware_inventory import device_inventory
    chassis = [i for i in device_inventory(manager, device) if i["class"] in ("chassis", "stack")]
    model = chassis[0]["model"] if chassis else ""
    running = chassis[0]["sw_rev"] if chassis else ""
    if not model:
        checks.append(_check("model", "Device model matches the image", "unknown",
                             "The device has not reported its model (ENTITY-MIB); it cannot be confirmed."))
    else:
        ok = fnmatch.fnmatch(model.lower(), image["model_pattern"].lower())
        checks.append(_check("model", "Device model matches the image", "pass" if ok else "fail",
                             f"Reported model {model}; image is for {image['model_pattern']}."))
    if not running:
        checks.append(_check("version", "Running version known and different", "unknown",
                             "The device has not reported its software version (ENTITY-MIB)."))
    else:
        same = running.strip().lower() == image["version"].strip().lower()
        checks.append(_check("version", "Running version known and different", "fail" if same else "pass",
                             f"Running {running}; target {image['version']}." + (" Already on the target version." if same else "")))
    meta = manager.store._load_meta(device) if hasattr(manager.store, "_load_meta") else {}
    collected = meta.get("last_collected") if isinstance(meta, dict) else None
    age = None
    if collected:
        try:
            age = now - calendar.timegm(time.strptime(collected, "%Y%m%dT%H%M%SZ"))
        except (ValueError, OverflowError):
            age = None
    if age is None:
        checks.append(_check("backup", "Recent configuration backup", "fail", "No configuration backup has been collected."))
    else:
        recent = age <= BACKUP_MAX_AGE
        checks.append(_check("backup", "Recent configuration backup", "pass" if recent else "fail",
                             f"Last collected {collected} ({int(age // 3600)} h ago); must be within 24 h."))
    window = manager.db.conn.execute(
        "SELECT * FROM maintenance_windows WHERE cancelled_ts IS NULL AND end_ts>? AND (device=? OR device='') "
        "ORDER BY start_ts LIMIT 1", (now, device)).fetchone()
    checks.append(_check("maintenance", "Maintenance window scheduled", "pass" if window else "fail",
                         f"Window {window['name']} until {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime(window['end_ts']))}."
                         if window else "No current or future maintenance window covers this device."))
    facts = manager.inv.get_facts(device) or {}
    if not facts:
        checks.append(_check("reachable", "Device answered its last poll", "unknown", "The device has not been polled."))
    else:
        checks.append(_check("reachable", "Device answered its last poll", "pass" if facts.get("reachable") else "fail",
                             "Reachable at the last poll." if facts.get("reachable") else "Not reachable at the last poll."))
    return image, checks, all(c["state"] == "pass" for c in checks)


def plan(manager, actor, device, image_id, *, now=None):
    now = time.time() if now is None else float(now)
    image, checks, ready = readiness(manager, device, image_id, now=now)
    body = json.dumps(checks, sort_keys=True)
    cur = manager.db.conn.execute(
        "INSERT INTO firmware_plans (device, image_id, created_by, created_ts, ready, checks) VALUES (?,?,?,?,?,?)",
        (device, image["id"], actor, now, 1 if ready else 0, body))
    plan_id = cur.lastrowid if getattr(cur, "lastrowid", None) else manager.db.conn.execute(
        "SELECT MAX(id) AS id FROM firmware_plans").fetchone()["id"]
    manager.db.conn.commit()
    manager.db.audit(actor, "firmware_readiness_check", device,
                     json.dumps({"plan": plan_id, "image": image["id"], "version": image["version"], "ready": ready}))
    return plan_id, checks, ready


def plans(manager, limit=50):
    rows = manager.db.conn.execute(
        "SELECT p.*, i.version, i.filename FROM firmware_plans p JOIN firmware_images i ON i.id=p.image_id "
        "ORDER BY p.created_ts DESC, p.id DESC LIMIT ?", (int(limit),)).fetchall()
    out = []
    for r in rows:
        item = dict(r)
        item["checks"] = json.loads(item["checks"])
        out.append(item)
    return out
