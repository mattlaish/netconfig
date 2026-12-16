"""Shared core database transaction contract, including the existing Site fence.

No new lock key or Site/R8 authority is introduced. Callbacks inside these
scopes must be database-only; the backend owns commit/rollback and savepoints.
"""
from contextlib import contextmanager

# Same key for feature publication, ownership mutation, canonical SNMP writes,
# and projection. It is deliberately coarse; no device-controlled lock names.
WRITE_FENCE = 0x4E43534954453034


def pg_fence(conn):
    if getattr(conn, "dialect", "sqlite") == "postgres":
        if not getattr(conn, "_transaction_depth", 0):
            raise RuntimeError("Site SNMP fence requires a PostgreSQL transaction")
        conn.execute("SELECT pg_advisory_xact_lock(?)", (WRITE_FENCE,))
        from .site_contract import CONTRACT, SETTING
        conn.execute("SELECT set_config(?,?,true)",(SETTING,CONTRACT))


@contextmanager
def write_transaction(conn):
    with conn.transaction():
        pg_fence(conn)
        yield conn


def table_present(conn, name):
    if getattr(conn, "dialect", "sqlite") == "postgres":
        return bool(conn.execute("SELECT to_regclass(?) AS present", (name,)).fetchone()["present"])
    return bool(conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone())



@contextmanager
def projection_transaction(conn):
    with write_transaction(conn):
        before = conn.strict_site_projection
        conn.strict_site_projection = True
        try:
            yield conn
        finally:
            conn.strict_site_projection = before

