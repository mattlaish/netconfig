"""Small background loops started with the Web console.

Each loop checks its own switch every pass and does nothing while off, and
only the scheduler leader acts (PostgreSQL advisory lock; SQLite is single
node). Failures are recorded in the audit log and never stop the console.
"""
import threading

RESCAN_INTERVAL = 300


def _discovery_rescan_loop(manager, stop):
    """DSC-10: start one due approved-range rescan per pass when enabled."""
    from .manual_discovery import run_scheduled_rescan_tick
    while not stop.wait(RESCAN_INTERVAL):
        try:
            run_scheduled_rescan_tick(manager)
        except Exception as exc:     # never let discovery scheduling stop the console
            try:
                manager.db.audit("scheduler", "discovery_rescan_failed", "", str(exc)[:300])
            except Exception:
                pass


def start(manager, stop):
    from . import siem_forward
    threading.Thread(target=siem_forward.poller, args=(manager, stop), daemon=True, name="siem-forward").start()
    threading.Thread(target=_discovery_rescan_loop, args=(manager, stop), daemon=True, name="discovery-rescan").start()
