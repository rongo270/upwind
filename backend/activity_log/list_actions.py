"""One person's activity, newest first — for the Activity list in the History window.

Each row also gets the email's name (its file name, or else its subject) when that email
is still saved — so the list can say "Scanned invoice.eml" instead of just "Scanned an email".
Only the person's OWN rows are ever read.

Called by:  api/activity_route.py (GET /api/activity)
Uses:       database/connect.py, email_parsing/limits.py
"""

from database.connect import database_connection
from email_parsing.limits import MAX_LISTED_ACTIONS


def list_actions(visitor_id: str) -> list[dict]:
    with database_connection() as connection:  # → database/connect.py
        rows = connection.execute(
            "SELECT a.happened_at, a.action, a.email_id, a.details, s.file_name, s.subject"
            " FROM activity_log a"
            " LEFT JOIN saved_emails s ON s.id = a.email_id AND s.visitor_id = a.visitor_id"
            " WHERE a.visitor_id = %s"
            " ORDER BY a.happened_at DESC, a.id DESC LIMIT %s",
            (visitor_id, MAX_LISTED_ACTIONS),
        ).fetchall()
    return [
        {
            "happenedAt": row["happened_at"].isoformat(timespec="milliseconds"),
            "action": row["action"],
            "emailId": str(row["email_id"]) if row["email_id"] else None,
            "emailName": row["file_name"] or row["subject"] or None,
            "details": row["details"],
        }
        for row in rows
    ]
