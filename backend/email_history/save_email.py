"""Saves one scanned email into the saved_emails table - so it shows in the person's History.

What is saved: the line the History list shows (file name, sender, subject, level, score)
and the FULL result, so every tab opens again exactly as it was. The original email file is NOT saved.
A result bigger than MAX_SAVED_RESULT_BYTES keeps only its list line (it can't be opened again).

Called by:  api/parse_route.py (after every successful scan)
Uses:       database/connect.py, database/safe_text.py, email_parsing/limits.py
"""

import json
import uuid

from psycopg.types.json import Jsonb

from database.connect import database_connection
from database.safe_text import safe_json_value, safe_text
from email_parsing.limits import MAX_SAVED_RESULT_BYTES, MAX_SAVED_TEXT_CHARS


def save_scanned_email(visitor_id: str, result: dict, file_name: str | None) -> str:
    """Returns the new saved email's ID. Raises DatabaseUnavailableError if the database is down."""
    email_id = str(uuid.uuid4())  # random - nobody can guess another person's email
    full_result = safe_json_value(result)  # → database/safe_text.py
    if len(json.dumps(full_result, ensure_ascii=False).encode()) > MAX_SAVED_RESULT_BYTES:
        full_result = None

    with database_connection() as connection:  # → database/connect.py
        connection.execute(
            "INSERT INTO saved_emails (id, visitor_id, file_name, sender, subject, level, score, result)"
            " VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
            (
                email_id,
                visitor_id,
                short_text(file_name) or None,
                short_text(main_header(result, "From")),
                short_text(main_header(result, "Subject")),
                result["verdict"]["level"],
                result["verdict"]["score"],
                Jsonb(full_result) if full_result is not None else None,
            ),
        )
    return email_id


def main_header(result: dict, name: str) -> str:
    return next((header["value"] for header in result["headers"]["main"] if header["name"] == name), "")


def short_text(text: str | None) -> str:
    return safe_text(" ".join((text or "").split()))[:MAX_SAVED_TEXT_CHARS]
