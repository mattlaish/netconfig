"""Seven-day detail and thirty-day daily summaries for monitoring history."""
import time

SUMMARY_DAYS = 30
SUMMARY_SECONDS = SUMMARY_DAYS * 86400
HISTORY_DAYS = 7
HISTORY_HOURS = HISTORY_DAYS * 24
HISTORY_SECONDS = HISTORY_DAYS * 86400

# Disposable monitoring history only. Current state, users, credentials,
# configuration archives, incidents, approvals and audit evidence are excluded.
CORE_HISTORY = (
    ("sensor_channel_samples", "observed_at", ("sample_id",)),
    ("sensor_observations", "observed_at", ("id",)),
    ("sensor_transitions", "observed_at", ("id",)),
    ("interface_samples", "ts", ("device", "ifindex", "ts")),
    ("monitor_results", "ts", ("id",)),
    ("ping_observer_samples", "observed_at", ("sample_id",)),
    ("telemetry_samples", "observed_ts", ("id",)),
    ("telemetry_points", "observed_ts", ("id",)),
)

def history_since(since=None, now=None):
    cutoff = (time.time() if now is None else float(now)) - HISTORY_SECONDS
    return max(cutoff, float(since)) if since is not None else cutoff

def enforce_settings(settings):
    settings["monitor_history_days"] = HISTORY_DAYS
    settings["if_history_hours"] = HISTORY_HOURS
    # This is a visible live-chart window, not the stored retention.
    try:
        window = int(settings.get("snmp_history_seconds") or 1800)
    except (TypeError, ValueError, OverflowError):
        window = 1800
    settings["snmp_history_seconds"] = max(1, min(HISTORY_SECONDS, window))
    return settings


_space_cache = {}

def history_space_available(conn):
    """SQLite host reserve; remote PostgreSQL capacity is managed separately."""
    import shutil
    path = getattr(conn, "history_space_path", None)
    if not path:
        return True
    now = time.monotonic()
    cached = _space_cache.get(path)
    if cached and now - cached[0] < 1:
        return cached[1]
    try:
        allowed = shutil.disk_usage(path).free >= 2 * 1024**3
    except OSError:
        allowed = False
    if len(_space_cache) >= 64:
        _space_cache.clear()
    _space_cache[path] = (now, allowed)
    return allowed
