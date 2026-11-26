"""One saved email with its full result — to open it again from the History window.

The row must belong to THIS visitor: someone else's email ID gives "not found",
exactly like an ID that doesn't exist (so nobody can even learn that it exists).

Called by:  api/history_route.py (GET /api/history/{id}), api/activity_route.py (email_belongs_to)
Uses:       database/connect.py
"""

from database.connect import database_connection


def get_saved_email(visitor_id: str, email_id: str) -> dict | None:
    with database_connection() as connection:  # → database/connect.py
        row = connection.execute(
            "SELECT id, scanned_at, file_name, result FROM saved_emails WHERE id = %s AND visitor_id = %s",
            (email_id, visitor_id),
        ).fetchone()
    if row is None:
        return None
    return {
        "id": str(row["id"]),
        "scannedAt": row["scanned_at"].isoformat(timespec="milliseconds"),
        "fileName": row["file_name"],
        "result": row["result"],  # None when it was too big to keep
    }


def email_belongs_to(visitor_id: str, email_id: str) -> bool:
    with database_connection() as connection:
        row = connection.execute(
            "SELECT 1 FROM saved_emails WHERE id = %s AND visitor_id = %s", (email_id, visitor_id),
        ).fetchone()
    return row is not None
