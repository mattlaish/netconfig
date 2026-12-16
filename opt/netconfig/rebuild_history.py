#!/usr/bin/env python3
"""Offline verified SQLite rebuild: seven-day detail, thirty-day daily summaries.

Default builds a compact candidate beside the source; --apply atomically replaces
the source after verification. Source must have no other open users. No DBSTAT,
VACUUM or full-history COUNT is used. Original data is untouched until --apply.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import pickle
import shutil
import sqlite3
import stat
import subprocess
import sys
import time

DAYS = 7
SECONDS = DAYS * 86400
HISTORY = {
    "sensor_channel_samples": "observed_at",
    "sensor_observations": "observed_at",
    "sensor_transitions": "observed_at",
    "interface_samples": "ts",
    "monitor_results": "ts",
    "ping_observer_samples": "observed_at",
    "telemetry_samples": "observed_ts",
    "telemetry_points": "observed_ts",
}
RESERVE = 2 * 1024**3
MASK = (1 << 256) - 1

def quote(name):
    return '"' + name.replace('"', '""') + '"'

def row_hash(row):
    return int.from_bytes(hashlib.sha256(pickle.dumps(tuple(row), protocol=4)).digest(), "big")

def fingerprint(path):
    s = Path(path).stat()
    wal = Path(str(path) + "-wal")
    w = wal.stat() if wal.exists() else None
    return (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns,
            (w.st_size, w.st_mtime_ns) if w and w.st_size else None)

def open_users(path):
    """Linux checks the actual inode, including bind-mount aliases."""
    identity = (path.stat().st_dev, path.stat().st_ino)
    users = []
    if sys.platform != "linux":
        return users
    for proc in Path("/proc").iterdir():
        if not proc.name.isdigit() or int(proc.name) == os.getpid():
            continue
        try:
            for fd in (proc / "fd").iterdir():
                try:
                    s = fd.stat()
                    if (s.st_dev, s.st_ino) == identity:
                        users.append(int(proc.name))
                        break
                except (FileNotFoundError, PermissionError):
                    pass
        except (FileNotFoundError, PermissionError):
            pass
    return users

def free_space(path, reserve=RESERVE):
    free = shutil.disk_usage(path).free
    if free < reserve:
        raise RuntimeError(f"Less than {reserve//1024**3} GiB remains on {path}; original DB kept.")

def time_index(db, table, column):
    for item in db.execute("PRAGMA index_list(" + quote(table) + ")").fetchall():
        fields = db.execute("PRAGMA index_info(" + quote(item[1]) + ")").fetchall()
        if fields and fields[0][2] == column and not item[4]:
            return item[1]
    return None

def rollup_module():
    # Use the exact runtime implementation; never duplicate aggregation logic.
    source_tree = Path(__file__).resolve().parent
    if not (source_tree / "netconfig" / "history_rollup.py").is_file():
        source_tree = Path(__file__).resolve().parents[1] / "opt" / "netconfig"
    if not (source_tree / "netconfig" / "history_rollup.py").is_file():
        source_tree = Path("/opt/netconfig")
    if (source_tree / "netconfig" / "history_rollup.py").is_file():
        sys.path.insert(0, str(source_tree))
    try:
        from netconfig import history_rollup
        return history_rollup
    except ImportError as exc:
        raise RuntimeError("Use this tool from the complete updated source tree, or install "
                           "the updated NetConfig package before offline rebuilding.") from exc

def rebuild(source, output, *, now=None, apply=False, allow_scan=False,
            reserve=RESERVE, require_idle=True):
    source, output = Path(source).resolve(), Path(output).resolve()
    if not source.is_file() or output == source or output.exists():
        raise ValueError("Source must exist; candidate must be a different, absent file.")
    if output.parent.stat().st_dev != source.parent.stat().st_dev and apply:
        raise ValueError("--apply requires the candidate on the same filesystem as the source.")
    if require_idle:
        users = open_users(source)
        if users:
            raise RuntimeError("Stop NetConfig and audit/backup jobs first. Open DB PIDs: " + str(users))
    free_space(output.parent, reserve)
    if apply:
        # A clean checkpoint prevents an old WAL from being attached to the new DB.
        check = sqlite3.connect(source.as_uri() + "?mode=rw", uri=True, timeout=3)
        try:
            result = check.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
            if result and result[0]:
                raise RuntimeError("Source WAL is busy; original DB kept.")
        finally:
            check.close()
    now = time.time() if now is None else float(now)
    cutoff = now - SECONDS
    rollup = rollup_module()
    src = sqlite3.connect(source.as_uri() + "?mode=ro", uri=True, timeout=3)
    dst = None
    manifest = {"retention_days": DAYS, "summary_days": 30, "cutoff": cutoff, "tables": {}, "applied": False}
    try:
        src.execute("BEGIN")
        before = fingerprint(source)
        schema = src.execute(
            "SELECT type,name,tbl_name,sql FROM sqlite_master "
            "WHERE sql IS NOT NULL AND name NOT LIKE 'sqlite_%' ORDER BY rowid").fetchall()
        dst = sqlite3.connect(output)
        dst.execute("PRAGMA foreign_keys=OFF")
        dst.execute("PRAGMA journal_mode=DELETE")
        dst.execute("PRAGMA synchronous=FULL")
        dst.execute("PRAGMA temp_store=FILE")
        checked, heartbeat = [0.0], [time.monotonic()]
        def disk_guard():
            tick = time.monotonic()
            if tick-checked[0] < 0.5:
                return 0
            checked[0] = tick
            try:
                free_space(output.parent, reserve)
                free_space(Path(os.environ.get("SQLITE_TMPDIR", "/var/tmp")) if sys.platform == "linux"
                           else output.parent, reserve)
                if tick-heartbeat[0] >= 10:
                    print(f"WORKING: candidate {output.stat().st_size/1024**3:.2f} GiB",flush=True)
                    heartbeat[0] = tick
            except RuntimeError as exc:
                print("STOPPED: "+str(exc),flush=True)
                return 1
            except (OSError, BrokenPipeError):
                return 1
            return 0
        dst.set_progress_handler(disk_guard, 10000)
        for kind, _name, _owner, sql in schema:
            if kind == "table":
                dst.execute(sql)
        dst.commit()
        for kind, table, _owner, _sql in schema:
            if kind != "table":
                continue
            columns = [r[1] for r in src.execute("PRAGMA table_info(" + quote(table) + ")")]
            cols = ",".join(map(quote, columns))
            query = "SELECT " + cols + " FROM " + quote(table)
            args = ()
            if table == "site_sla_report_schedules":
                # Keep the schedule/attempt watermark, not expired report data.
                condition = "status='GENERATED' AND (expires_at<=? OR report_start<?)"
                expressions = [
                    ("CASE WHEN "+condition+" THEN NULL ELSE "+quote(k)+" END") if k in ("content","digest")
                    else ("CASE WHEN "+condition+" THEN 'EXPIRED' ELSE "+quote(k)+" END") if k=="status"
                    else quote(k) for k in columns]
                query = "SELECT "+",".join(expressions)+" FROM "+quote(table)
                args = (now,rollup.summary_since(now))*3
                manifest["site_sla_report_retention"]={"expiry_applied":True,"summary_since":rollup.summary_since(now)}
            if table == "history_daily":
                query += " WHERE day>=?"
                args = (rollup.summary_since(now),)
            if table in HISTORY:
                stamp = HISTORY[table]
                index = time_index(src, table, stamp)
                if index:
                    query += " INDEXED BY " + quote(index)
                elif table == "sensor_observations" and not allow_scan:
                    raise RuntimeError("Sensor time index missing. Candidate kept; use --allow-table-scan "
                                       "only if a full old-history scan is acceptable.")
                query += " WHERE " + quote(stamp) + ">=?"
                args = (cutoff,)
            insert = "INSERT INTO " + quote(table) + "(" + cols + ") VALUES (" +                      ",".join("?" for _ in columns) + ")"
            count, digest, shown = 0, 0, time.monotonic()
            cur = src.execute(query, args)
            print("COPY", table, flush=True)
            while True:
                batch = cur.fetchmany(2000)
                if not batch:
                    break
                free_space(output.parent, reserve)
                dst.executemany(insert, batch)
                dst.commit()
                count += len(batch)
                for row in batch:
                    digest = (digest + row_hash(row)) & MASK
                if time.monotonic() - shown >= 5:
                    print(f"  {table}: {count:,} retained rows; "
                          f"candidate {output.stat().st_size/1024**3:.2f} GiB", flush=True)
                    shown = time.monotonic()
            cur.close()
            verified_count, verified_digest = 0, 0
            for row in dst.execute("SELECT " + cols + " FROM " + quote(table)):
                verified_count += 1
                verified_digest = (verified_digest + row_hash(row)) & MASK
            if (count, digest) != (verified_count, verified_digest):
                raise RuntimeError("Content verification failed for " + table)
            manifest["tables"][table] = {"rows": count, "content_sum_sha256": f"{digest:064x}"}
            print("VERIFIED", table, count, flush=True)

        rollup.ensure_schema(dst)
        # Retain existing daily summaries only within their thirty-day boundary.
        rollup.expire_daily(dst, now, limit=1000000000)
        for table, stamp in HISTORY.items():
            if not any(kind == "table" and name == table for kind,name,_owner,_sql in schema):
                continue
            index = time_index(src, table, stamp)
            query = "SELECT * FROM " + quote(table)
            if index:
                query += " INDEXED BY " + quote(index)
            query += " WHERE " + quote(stamp) + ">=? AND " + quote(stamp) + "<?"
            cur = src.execute(query, (rollup.summary_since(now)-(3*86400 if table=="sensor_channel_samples" else 0), cutoff))
            columns = [d[0] for d in cur.description]
            total, boundary_candidates, shown = 0, 0, time.monotonic()
            print("SUMMARIZE", table, flush=True)
            expected = {}
            if any(kind=="table" and name=="history_daily" for kind,name,_owner,_sql in schema):
                for key,day,stats in src.execute(
                        "SELECT series_key,day,stats_json FROM history_daily WHERE kind=? AND day>=?",
                        (table,rollup.summary_since(now))):
                    expected[(key,day)] = json.loads(stats)
            while True:
                batch = cur.fetchmany(2000)
                if not batch:
                    break
                free_space(output.parent, reserve)
                rows = [dict(zip(columns,row,strict=True)) for row in batch]
                if table == "sensor_channel_samples":
                    from netconfig.availability_daily import preserve_before_retire
                    preserve_before_retire(src,dst,rows,now=now,max_new_days=None)
                    from netconfig.site_availability_archive import preserve_before_retire as preserve_site
                    preserve_site(src,dst,rows,now=now,max_new_days=None)
                rollup.summarize_rows(dst, table, rows, now=now)
                dst.commit()
                for row in rows:
                    if row[stamp]<rollup.summary_since(now):
                        boundary_candidates+=1
                        continue
                    total+=1
                    identity = {k:row.get(k,"") for k in rollup.SPECS[table][1]}
                    encoded = json.dumps(identity,sort_keys=True,separators=(",",":"),ensure_ascii=True)
                    key = hashlib.sha256(encoded.encode()).hexdigest()
                    day = rollup.day_start(row[stamp])
                    stats = expected.setdefault((key,day),rollup.empty_stats())
                    rollup.add_row(stats,row,rollup.SPECS[table])
                if time.monotonic()-shown >= 5:
                    print(f"  {table}: {total:,} old samples summarized",flush=True)
                    shown = time.monotonic()
            # Candidate summaries are checked against source daily counts plus any
            # pre-existing summaries, not merely against a successful INSERT.
            actual = {(key,day):json.loads(stats) for key,day,stats in dst.execute(
                "SELECT series_key,day,stats_json FROM history_daily WHERE kind=?", (table,))}
            if actual.keys() != expected.keys():
                raise RuntimeError("Daily summary identity verification failed for "+table)
            def equivalent(left,right):
                if isinstance(left,dict):
                    return left.keys()==right.keys() and all(equivalent(left[k],right[k]) for k in left)
                if isinstance(left,(int,float)) and isinstance(right,(int,float)):
                    import math
                    return left==right or math.isclose(left,right,rel_tol=1e-12,abs_tol=1e-9)
                return left==right
            if any(not equivalent(actual[key],stats) for key,stats in expected.items()):
                raise RuntimeError("Daily summary statistics verification failed for "+table)
            manifest.setdefault("summaries",{})[table] = {
                "source_samples":total, "daily_counts_verified":True,
                "daily_statistics_verified":True, "summary_rows":len(actual)}
            if table=="sensor_channel_samples":
                manifest["summaries"][table]["sla_boundary_candidates"]=boundary_candidates
            print("SUMMARY VERIFIED", table, total, flush=True)
        # Validate archived SLA snapshots, not merely generic sample-count summaries.
        from netconfig.availability_daily import KIND, validate_archive
        archived=0
        for (stats,) in dst.execute('SELECT stats_json FROM history_daily WHERE kind=?',(KIND,)):
            validate_archive(stats);archived+=1
        manifest['availability_daily']={'snapshots_validated':archived,'calendar_days':30}
        from netconfig.site_availability_archive import KIND as SITE_KIND, validate as validate_site
        site_archived=0
        for day,stats in dst.execute('SELECT day,stats_json FROM history_daily WHERE kind=?',(SITE_KIND,)):
            validate_site(stats,day);site_archived+=1
        manifest['site_availability_daily']={'snapshots_validated':site_archived,'calendar_days':30}
        from netconfig.availability_policy_time import KIND as POLICY_KIND, validate as validate_policy
        policy_archived=0
        for day,stats in dst.execute('SELECT day,stats_json FROM history_daily WHERE kind=?',(POLICY_KIND,)):
            validate_policy(stats,day);policy_archived+=1
        manifest['availability_policy_time']={'snapshots_validated':policy_archived,'calendar_days':30}
        dst.commit()
        # Preserve AUTOINCREMENT high-water marks even when old history was removed.
        if src.execute("SELECT 1 FROM sqlite_master WHERE name='sqlite_sequence'").fetchone():
            dst.execute("DELETE FROM sqlite_sequence")
            dst.executemany("INSERT INTO sqlite_sequence(name,seq) VALUES(?,?)",
                            src.execute("SELECT name,seq FROM sqlite_sequence").fetchall())
        for kind, name, _owner, sql in schema:
            if kind != "table":
                if dst.execute("SELECT 1 FROM sqlite_master WHERE name=?", (name,)).fetchone():
                    continue
                print("CREATE", kind, name, flush=True)
                dst.execute(sql)
                dst.commit()
        for pragma in ("user_version", "application_id"):
            value = int(src.execute("PRAGMA " + pragma).fetchone()[0])
            dst.execute("PRAGMA " + pragma + "=" + str(value))
        dst.commit()
        checks = dst.execute("PRAGMA quick_check").fetchall()
        if checks != [("ok",)]:
            raise RuntimeError("Candidate quick_check failed")
        if dst.execute("PRAGMA foreign_key_check").fetchone():
            raise RuntimeError("Candidate foreign-key verification failed")
        if fingerprint(source) != before:
            raise RuntimeError("Source changed during rebuild. Original kept; candidate not applied.")
    finally:
        if dst is not None:
            dst.close()
        src.close()
    report = output.with_suffix(output.suffix + ".json")
    report.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    if apply:
        if require_idle and open_users(source):
            raise RuntimeError("Another DB user appeared. Candidate verified, original not replaced.")
        if fingerprint(source) != before:
            raise RuntimeError("Source changed before replacement; original kept.")
        if any(Path(str(source) + suffix).exists() and Path(str(source) + suffix).stat().st_size
               for suffix in ("-wal", "-journal")):
            raise RuntimeError("A nonempty source journal remains; original kept.")
        original = source.stat()
        os.chmod(output, stat.S_IMODE(original.st_mode))
        if hasattr(os, "chown"):
            os.chown(output, original.st_uid, original.st_gid)
        with output.open("rb+") as f:
            os.fsync(f.fileno())
        # Inactive shared-memory sidecar cannot be reused with the replacement.
        shm = Path(str(source) + "-shm")
        if shm.exists():
            shm.unlink()
        wal = Path(str(source) + "-wal")
        if wal.exists():
            wal.unlink()  # verified empty after a successful offline checkpoint
        os.replace(output, source)
        if sys.platform == "linux":
            fd = os.open(source.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
            if shutil.which("restorecon"):
                subprocess.run(["restorecon", str(source)], check=True)
        manifest["applied"] = True
        report.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default="/var/lib/netconfig/inventory.db")
    parser.add_argument("--output")
    parser.add_argument("--apply", action="store_true",
                        help="Replace the source after full verification; keeps seven-day detail and daily summaries through thirty days.")
    parser.add_argument("--allow-table-scan", action="store_true")
    args = parser.parse_args()
    source = Path(args.source)
    if sys.platform == "linux" and shutil.which("systemctl"):
        active = subprocess.run(["systemctl", "is-active", "--quiet", "netconfig-web"])
        if active.returncode == 0:
            raise SystemExit("Stop netconfig-web and its audit/backup jobs before rebuilding.")
    output = Path(args.output) if args.output else source.with_name(source.name + ".7day-new")
    result = rebuild(source, output, apply=args.apply, allow_scan=args.allow_table_scan)
    print("Applied." if result["applied"] else "Candidate verified; original unchanged.")
    print("Install the seven-day detail / thirty-day summary runtime repair before restarting NetConfig.")

if __name__ == "__main__":
    main()
