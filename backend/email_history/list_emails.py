"""One person's saved emails, newest first - the list in the History window.

Only the list line comes back (not the full results), so the list stays small and fast.
Only the person's OWN emails are ever read.

Called by:  api/history_route.py (GET /api/history)
Uses:       database/connect.py, email_parsing/limits.py
"""

from database.connect import database_connection
from email_parsing.limits import MAX_LISTED_EMAILS


def list_saved_emails(visitor_id: str) -> list[dict]:
    with database_connection() as connection:  # → database/connect.py
        rows = connection.execute(
            "SELECT id, scanned_at, file_name, sender, subject, level, score, result IS NOT NULL AS can_open"
            " FROM saved_emails WHERE visitor_id = %s"
            " ORDER BY scanned_at DESC LIMIT %s",
            (visitor_id, MAX_LISTED_EMAILS),
        ).fetchall()
    return [
        {
            "id": str(row["id"]),
            "scannedAt": row["scanned_at"].isoformat(timespec="milliseconds"),
            "fileName": row["file_name"],
            "sender": row["sender"],
            "subject": row["subject"],
            "level": row["level"],
            "score": row["score"],
            "canOpen": row["can_open"],
        }
        for row in rows
    ]
