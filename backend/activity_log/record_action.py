"""Records ONE action — the heart of the activity log.

record_action(visitor, "scanFinished", email_id, level="high", score=72, milliseconds=410) does two things:
    1. a JSON line in the server log  → on AWS: CloudWatch (for whoever runs the servers)
    2. a row in the activity_log table → the person's Activity list in the History window
log_server_event("serverStarted") does only 1 — the server's own events belong to no person.

Never any email text, links or addresses — only codes, numbers and IDs.
The log shows the visitor only as a short fingerprint ("visitor": "3f9a1c0b"): enough to follow one
person's actions, but it can't be used as their cookie to open their History.
Recording never fails a request: if the database is down, the log line is still written.

Called by:  api/parse_route.py, api/history_route.py, api/activity_route.py, database/delete_old_rows.py, main.py
Uses:       action_codes.py, server_name.py, database/connect.py
"""

import hashlib
import logging

from psycopg.types.json import Jsonb

from activity_log.action_codes import SERVER_EVENTS, VISITOR_ACTIONS
from activity_log.server_name import SERVER_NAME
from database.connect import DatabaseUnavailableError, database_connection

log = logging.getLogger("mail_detector.activity")


def record_action(visitor_id: str, action: str, email_id: str | None = None, **details) -> None:
    if action not in VISITOR_ACTIONS:
        raise ValueError(f"unknown action: {action}")  # a mistake in OUR code — every code is in action_codes.py

    log.info(action, extra={"fields": {
        "action": action, "visitor": visitor_fingerprint(visitor_id), "emailId": email_id, **details,
    }})
    try:
        with database_connection() as connection:  # → database/connect.py
            connection.execute(
                "INSERT INTO activity_log (visitor_id, action, email_id, details, server_name)"
                " VALUES (%s, %s, %s, %s, %s)",
                (visitor_id, action, email_id, Jsonb(details), SERVER_NAME),
            )
    except DatabaseUnavailableError:
        log_server_event("databaseUnavailable", during=action)
    except Exception:
        log.exception("Could not write an activity row")  # the log line above is still there


def log_server_event(event: str, **details) -> None:
    if event not in SERVER_EVENTS:
        raise ValueError(f"unknown server event: {event}")
    level = logging.WARNING if event == "databaseUnavailable" else logging.INFO
    log.log(level, event, extra={"fields": {"action": event, **details}})


def visitor_fingerprint(visitor_id: str) -> str:
    return hashlib.sha256(visitor_id.encode()).hexdigest()[:8]
