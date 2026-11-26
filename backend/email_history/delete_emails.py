"""Deletes saved emails - one, or all of a person's ("Delete all" in the History window).

Only the person's OWN emails can be deleted. Their activity rows stay (the log of what happened),
but the link to the deleted email is emptied by the database (ON DELETE SET NULL in tables.sql).

Called by:  api/history_route.py (DELETE /api/history/{id}, DELETE /api/history)
Uses:       database/connect.py
"""

from database.connect import database_connection


def delete_saved_email(visitor_id: str, email_id: str) -> bool:
    """True if it was deleted, False if there was no such email (or it isn't theirs)."""
    with database_connection() as connection:  # → database/connect.py
        deleted = connection.execute(
            "DELETE FROM saved_emails WHERE id = %s AND visitor_id = %s", (email_id, visitor_id),
        ).rowcount
    return deleted == 1


def delete_all_saved_emails(visitor_id: str) -> int:
    """How many were deleted."""
    with database_connection() as connection:
        return connection.execute("DELETE FROM saved_emails WHERE visitor_id = %s", (visitor_id,)).rowcount
