"""Connects to the PostgreSQL database — on Ron's Mac now, on AWS RDS later. Same code, only the address changes.

Where the database is comes from ONE setting, the DATABASE_URL environment variable:
    on the Mac (the default):  postgresql://localhost:5432/mail_detector
    on AWS:                    the RDS address — its password comes from AWS Secrets Manager, never from git
A few connections are kept open and reused (a "pool"), so a scan doesn't wait for a new connection.
The pool opens the first time it's needed, and the tables are made then (create_tables.py).

If the database can't be reached within DATABASE_WAIT_SECONDS, DatabaseUnavailableError is raised.
Every caller catches it and carries on: a scan still works, it just isn't saved.
After a failure it isn't tried again for DATABASE_RETRY_SECONDS, so scans don't each wait for it.

Called by:  email_history/*.py, activity_log/record_action.py, activity_log/list_actions.py,
            database/delete_old_rows.py, main.py (close_database when the server stops)
Uses:       create_tables.py, email_parsing/limits.py
"""

import logging
import os
import threading
from contextlib import contextmanager
from time import monotonic

import psycopg
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool, PoolTimeout

from database.create_tables import create_tables
from email_parsing.limits import DATABASE_RETRY_SECONDS, DATABASE_WAIT_SECONDS, MAX_DATABASE_CONNECTIONS

DEFAULT_DATABASE_URL = "postgresql://localhost:5432/mail_detector"

# The pool writes a line for EVERY connection it hands out — too much for the server log.
logging.getLogger("psycopg.pool").setLevel(logging.WARNING)


class DatabaseUnavailableError(Exception):
    """The database can't be reached right now (not running, wrong address, network problem)."""


_pool: ConnectionPool | None = None
_tables_ready = False
_failed_at: float | None = None  # when the database last failed (monotonic seconds)
_lock = threading.Lock()


def database_url() -> str:
    return os.environ.get("DATABASE_URL") or DEFAULT_DATABASE_URL


@contextmanager
def database_connection():
    """One connection from the pool. Everything done with it is saved together at the end
    (or undone together, if something fails on the way). Rows come back as dicts."""
    global _failed_at
    if _failed_at is not None and monotonic() - _failed_at < DATABASE_RETRY_SECONDS:
        raise DatabaseUnavailableError("the database failed a moment ago — not trying again yet")
    try:
        with _get_pool().connection(timeout=DATABASE_WAIT_SECONDS) as connection:
            _make_tables_once(connection)
            yield connection
    except (PoolTimeout, psycopg.OperationalError) as error:
        _failed_at = monotonic()
        raise DatabaseUnavailableError(str(error)) from error
    _failed_at = None


def close_database() -> None:
    global _pool
    with _lock:
        if _pool is not None:
            _pool.close()
            _pool = None


def _get_pool() -> ConnectionPool:
    global _pool
    with _lock:
        if _pool is None:
            _pool = ConnectionPool(
                database_url(),
                min_size=1,
                max_size=MAX_DATABASE_CONNECTIONS,
                timeout=DATABASE_WAIT_SECONDS,
                reconnect_timeout=60,                    # stop retrying after a minute; the next request tries again
                check=ConnectionPool.check_connection,   # a connection broken by a database restart is replaced
                kwargs={"row_factory": dict_row, "connect_timeout": DATABASE_WAIT_SECONDS},
                name="mail_detector",
                open=False,
            )
            _pool.open(wait=False)  # connect in the background: the server starts even if the database is down
        return _pool


def _make_tables_once(connection) -> None:
    global _tables_ready
    if _tables_ready:
        return
    with _lock:
        if not _tables_ready:
            create_tables(connection)  # → create_tables.py
            _tables_ready = True
