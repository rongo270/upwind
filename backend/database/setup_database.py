"""Sets the database up for the app — run BEFORE the app starts, with the database's MAIN user:
    1. the two tables (tables.sql), if they're missing          → create_tables.py
    2. the app's own limited user (mail_detector_app), if it's missing
    3. that user's rights: ONLY read / add / delete rows in our 2 tables (SELECT, INSERT, DELETE —
       the only things the app ever does). It can't create, change, empty or drop tables, or make users.
All of it is saved together (or nothing), and one setup at a time (a lock) — both AWS servers may
start at the same moment. Safe to run again and again: every new AWS server runs it.

    python -m database.setup_database            (from backend/)

Settings (environment variables):
    SETUP_DATABASE_URL     the database, as its MAIN user. Default: postgresql://localhost:5432/mail_detector
                           (on the Mac: you; on AWS: the RDS main user, password from Secrets Manager)
    APP_DATABASE_USER      the app's user. Default: mail_detector_app
    APP_DATABASE_PASSWORD  its password (AWS: from Secrets Manager). None on the Mac (Mac logins need no password).
The password is turned into a SCRAM hash HERE, before it's sent — the database's logs never see the real one.

Called by:  dev/start-database.sh (on the Mac), the AWS servers' startup script (terraform/), tests/conftest.py
Uses:       create_tables.py
"""

import os
import sys

import psycopg
from psycopg import sql

from database.create_tables import create_tables

DEFAULT_SETUP_DATABASE_URL = "postgresql://localhost:5432/mail_detector"
DEFAULT_APP_USER = "mail_detector_app"
APP_RIGHTS = "SELECT, INSERT, DELETE"  # read / add / delete rows — nothing else
APP_TABLES = ("saved_emails", "activity_log")
SETUP_LOCK = 4_720_001  # any fixed number — the same on every server: one setup at a time


def setup_database(connection: psycopg.Connection, app_user: str, app_password: str | None = None) -> None:
    """Tables + the app user + its rights — all saved together at the end, or nothing."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_advisory_xact_lock(%s)", (SETUP_LOCK,))  # waits if another server is here
    create_tables(connection)  # → create_tables.py
    with connection.cursor() as cursor:
        _make_app_user(cursor, app_user, app_password)
        _give_app_rights(cursor, app_user)
    connection.commit()  # saves it all and lets go of the lock


def _make_app_user(cursor, app_user: str, app_password: str | None) -> None:
    user = sql.Identifier(app_user)
    cursor.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (app_user,))
    if cursor.fetchone() is None:
        cursor.execute(sql.SQL("CREATE ROLE {} LOGIN").format(user))
    if app_password:
        # Hashed here (SCRAM), so the real password is never in the command the database sees or logs.
        hashed = cursor.connection.pgconn.encrypt_password(
            app_password.encode(), app_user.encode(), b"scram-sha-256").decode()
        cursor.execute(sql.SQL("ALTER ROLE {} WITH LOGIN PASSWORD {}").format(user, sql.Literal(hashed)))


def _give_app_rights(cursor, app_user: str) -> None:
    user = sql.Identifier(app_user)
    tables = sql.SQL(", ").join(sql.Identifier(name) for name in APP_TABLES)
    database = sql.Identifier(cursor.connection.info.dbname)
    cursor.execute(sql.SQL("GRANT CONNECT ON DATABASE {} TO {}").format(database, user))
    cursor.execute(sql.SQL("GRANT USAGE ON SCHEMA public TO {}").format(user))  # may LOOK in, not create
    # First take EVERYTHING away, then give exactly the 3 rights — so it never has more than these.
    cursor.execute(sql.SQL("REVOKE ALL ON {} FROM {}").format(tables, user))
    cursor.execute(sql.SQL("GRANT " + APP_RIGHTS + " ON {} TO {}").format(tables, user))


def main() -> int:
    url = os.environ.get("SETUP_DATABASE_URL") or DEFAULT_SETUP_DATABASE_URL
    app_user = os.environ.get("APP_DATABASE_USER") or DEFAULT_APP_USER
    app_password = os.environ.get("APP_DATABASE_PASSWORD") or None
    try:
        with psycopg.connect(url, connect_timeout=10) as connection:
            setup_database(connection, app_user, app_password)
            database = connection.info.dbname
    except psycopg.Error as error:
        print(f"Database setup FAILED: {error}", file=sys.stderr)
        return 1
    print(f"Database setup done: {database} — tables ready; {app_user} may only {APP_RIGHTS} rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
