"""Makes the two tables (tables.sql) if they don't exist yet.

Both AWS servers may start at the same moment and try this together — a database "lock"
lets only one of them do it at a time, so they can't trip over each other.

Called by:  database/connect.py — once, the first time a connection works
Uses:       tables.sql
"""

from pathlib import Path

TABLES_SQL = Path(__file__).with_name("tables.sql")
CREATE_TABLES_LOCK = 4_720_001  # any fixed number — the same on every server


def create_tables(connection) -> None:
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_advisory_xact_lock(%s)", (CREATE_TABLES_LOCK,))
        cursor.execute(TABLES_SQL.read_text(encoding="utf-8"))
    connection.commit()
