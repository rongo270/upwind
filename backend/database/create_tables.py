"""Makes the two tables (tables.sql) if they don't exist yet — one step of the database setup.

It doesn't save (commit) by itself: setup_database.py saves the whole setup together, under its lock
(both AWS servers may start at the same moment).

Called by:  database/setup_database.py
Uses:       tables.sql
"""

from pathlib import Path

TABLES_SQL = Path(__file__).with_name("tables.sql")


def create_tables(connection) -> None:
    with connection.cursor() as cursor:
        cursor.execute(TABLES_SQL.read_text(encoding="utf-8"))
