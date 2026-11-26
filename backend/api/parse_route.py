"""POST /api/parse - receives one email and sends back its headers, content and files.

The request body is the email itself: the raw bytes of a .eml/.txt file, or pasted text.
It never answers with a crash (500): every problem becomes a clear error key
that the page shows in English or Hebrew (frontend/language/texts.js).

Every scan is also SAVED to the person's History (the reply's "savedId" - null when the database
is down: the scan still works, it just isn't saved), and its steps go into the activity log:
emailUploaded → scanFinished, or scanFailed.

Called by:  the page - frontend/api/parse-email.js sends the email here
Uses:       read_upload.py                - reads the email (stops at 25 MB) and its file name
            email_parsing/split_email.py  - splits it (and finds the links, via link_finding/find_links.py)
            email_history/save_email.py   - saves it to the History
            activity_log/record_action.py - the activity log
            visitor/visitor_cookie.py     - whose History it goes into
"""

import asyncio
import logging
from time import monotonic

from fastapi import APIRouter, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse

from activity_log.record_action import log_server_event, record_action
from api.read_upload import EmailTooBigError, read_request_bytes, uploaded_file_name
from database.connect import DatabaseUnavailableError
from email_history.save_email import save_scanned_email
from email_parsing.limits import MAX_EMAIL_BYTES, PARSE_TIMEOUT_SECONDS
from email_parsing.split_email import EmailTooComplexError, split_email
from visitor.visitor_cookie import visitor_id_of

router = APIRouter()
logger = logging.getLogger("mail_detector.parse")

# Lets the /docs test page offer "choose a file" or "type text" for this route.
REQUEST_BODY_DOCS = {
    "requestBody": {
        "required": True,
        "content": {
            "message/rfc822": {"schema": {"type": "string", "format": "binary"}},
            "text/plain": {"schema": {"type": "string"}},
        },
    }
}


@router.post("/api/parse", openapi_extra=REQUEST_BODY_DOCS)
async def parse_email(request: Request):
    visitor_id = visitor_id_of(request)       # → visitor/visitor_cookie.py
    file_name = uploaded_file_name(request)   # → read_upload.py (None = pasted)
    source = "file" if file_name else "paste"

    try:
        raw_email = await read_request_bytes(request, MAX_EMAIL_BYTES)
    except EmailTooBigError:
        await note(visitor_id, "scanFailed", errorCode="errorTooBig", source=source)
        return error_reply(413, "errorTooBig")

    if not raw_email.strip():
        await note(visitor_id, "scanFailed", errorCode="errorEmptyFile", source=source)
        return error_reply(422, "errorEmptyFile")

    await note(visitor_id, "emailUploaded", size=len(raw_email), source=source)
    started = monotonic()
    try:
        # Splitting runs in a worker thread, with a time limit, so one strange email
        # can't freeze the whole server.
        result = await asyncio.wait_for(
            run_in_threadpool(split_email, raw_email), timeout=PARSE_TIMEOUT_SECONDS
        )
    except (EmailTooComplexError, TimeoutError):
        logger.warning("Email too complex to split (%d bytes)", len(raw_email))
        await note(visitor_id, "scanFailed", errorCode="errorTooComplex", milliseconds=since(started))
        return error_reply(422, "errorTooComplex")
    except Exception:
        logger.exception("Could not split an email (%d bytes)", len(raw_email))
        await note(visitor_id, "scanFailed", errorCode="errorCannotParse", milliseconds=since(started))
        return error_reply(422, "errorCannotParse")

    milliseconds = since(started)
    saved_id = await run_in_threadpool(save_if_possible, visitor_id, result, file_name)
    await note(visitor_id, "scanFinished", saved_id, riskLevel=result["verdict"]["level"],
               score=result["verdict"]["score"], milliseconds=milliseconds, saved=saved_id is not None)
    return {**result, "savedId": saved_id}


def save_if_possible(visitor_id: str, result: dict, file_name: str | None) -> str | None:
    try:
        return save_scanned_email(visitor_id, result, file_name)  # → email_history/save_email.py
    except DatabaseUnavailableError:
        log_server_event("databaseUnavailable", during="saveEmail")
        return None
    except Exception:
        logger.exception("Could not save a scanned email")  # the person still gets their result
        return None


async def note(visitor_id: str, action: str, email_id: str | None = None, **details) -> None:
    # The database is slow next to the page - so it runs in a worker thread too.
    await run_in_threadpool(record_action, visitor_id, action, email_id, **details)  # → activity_log/record_action.py


def since(started: float) -> int:
    return round((monotonic() - started) * 1000)


def error_reply(status: int, error_key: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"errorKey": error_key})
