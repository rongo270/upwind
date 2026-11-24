"""POST /api/parse — receives one email and sends back its headers, content and files.

The request body is the email itself: the raw bytes of a .eml/.txt file, or pasted text.
It never answers with a crash (500): every problem becomes a clear error key
that the page shows in English or Hebrew (frontend/language/texts.js).

Called by:  the page — frontend/api/parse-email.js sends the email here
Uses:       read_upload.py                — reads the email, stops at 25 MB
            email_parsing/split_email.py  — splits it (and finds the links, via link_finding/find_links.py)
"""

import asyncio
import logging

from fastapi import APIRouter, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse

from api.read_upload import EmailTooBigError, read_request_bytes
from email_parsing.limits import MAX_EMAIL_BYTES, PARSE_TIMEOUT_SECONDS
from email_parsing.split_email import EmailTooComplexError, split_email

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
    try:
        raw_email = await read_request_bytes(request, MAX_EMAIL_BYTES)
    except EmailTooBigError:
        return error_reply(413, "errorTooBig")

    if not raw_email.strip():
        return error_reply(422, "errorEmptyFile")

    try:
        # Splitting runs in a worker thread, with a time limit, so one strange email
        # can't freeze the whole server.
        return await asyncio.wait_for(
            run_in_threadpool(split_email, raw_email), timeout=PARSE_TIMEOUT_SECONDS
        )
    except (EmailTooComplexError, TimeoutError):
        logger.warning("Email too complex to split (%d bytes)", len(raw_email))
        return error_reply(422, "errorTooComplex")
    except Exception:
        logger.exception("Could not split an email (%d bytes)", len(raw_email))
        return error_reply(422, "errorCannotParse")


def error_reply(status: int, error_key: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"errorKey": error_key})
