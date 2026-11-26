"""Deletes saved emails and activity rows older than KEEP_DAYS (60) — the promise the History window makes.

Runs when the server starts, then every CLEANUP_EVERY_HOURS. On AWS both servers run it — that's
harmless: deleting what is already deleted does nothing.

Called by:  main.py (start_daily_cleanup, when the server starts)
Uses:       connect.py, activity_log/record_action.py (log_server_event), email_parsing/limits.py
"""

import asyncio
import logging

from fastapi.concurrency import run_in_threadpool

from activity_log.record_action import log_server_event
from database.connect import DatabaseUnavailableError, database_connection
from email_parsing.limits import CLEANUP_EVERY_HOURS, KEEP_DAYS

log = logging.getLogger("mail_detector.cleanup")


def delete_old_rows() -> dict:
    """{"emails": how many deleted, "actions": how many deleted}"""
    with database_connection() as connection:  # → connect.py
        emails = connection.execute(
            "DELETE FROM saved_emails WHERE scanned_at < now() - make_interval(days => %s)", (KEEP_DAYS,),
        ).rowcount
        actions = connection.execute(
            "DELETE FROM activity_log WHERE happened_at < now() - make_interval(days => %s)", (KEEP_DAYS,),
        ).rowcount
    return {"emails": emails, "actions": actions}


def start_daily_cleanup() -> asyncio.Task:
    return asyncio.create_task(_clean_forever())


async def _clean_forever() -> None:
    while True:
        try:
            deleted = await run_in_threadpool(delete_old_rows)
            log_server_event("oldEmailsCleaned", **deleted)  # → activity_log/record_action.py
        except DatabaseUnavailableError:
            log_server_event("databaseUnavailable", during="cleanup")
        except Exception:
            log.exception("The 60-day cleanup failed")  # try again next time — never stop the server
        await asyncio.sleep(CLEANUP_EVERY_HOURS * 60 * 60)
