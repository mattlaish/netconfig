"""Coherent database read scope for public topology computations.

SQLite uses a read-only deferred WAL snapshot; PostgreSQL root reads use a
read-only repeatable-read snapshot. A caller already in a transaction retains
its own isolation (e.g. projection); do not upgrade a transaction mid-flight.
External files, settings and wall-clock values are not database snapshots.
"""
from functools import wraps
from contextlib import contextmanager


@contextmanager
def snapshot(conn):
    with conn.lock:
        if conn._transaction_depth:
            yield conn
        elif getattr(conn,'dialect','sqlite')=='postgres':
            with conn.transaction():
                conn.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY')
                yield conn
        else:
            with conn.read_transaction():
                yield conn


def atomic_read(fn):
    @wraps(fn)
    def wrapped(manager,*args,**kwargs):
        with snapshot(manager.db.conn):
            return fn(manager,*args,**kwargs)
    return wrapped
