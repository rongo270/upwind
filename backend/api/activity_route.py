"""The Activity web addresses — what a person did, and the few actions only the page can see.

    GET  /api/activity   this browser's activity, newest first (the Activity list in the History window)
    POST /api/activity   the page reports an action the server can't see happen.
                         Only the codes in PAGE_ACTIONS are accepted, with a fixed set of fields:
                         { "action": "exactLinkCopied", "emailId": "…", "linkNumber": 3, "linkLevel": "high" }
                         Anything else → 422. An emailId that isn't this person's is dropped.

Called by:  the page — frontend/api/activity-api.js
Uses:       visitor/visitor_cookie.py, activity_log/list_actions.py, activity_log/record_action.py,
            activity_log/action_codes.py, email_history/get_email.py
"""

import uuid
from typing import Literal

from fastapi import APIRouter, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from activity_log.list_actions import list_actions
from activity_log.record_action import log_server_event, record_action
from database.connect import DatabaseUnavailableError
from email_history.get_email import email_belongs_to
from email_parsing.limits import MAX_LINKS
from visitor.visitor_cookie import visitor_id_of

router = APIRouter()


class PageAction(BaseModel):
    """What the page may report — nothing more (extra fields are refused)."""
    model_config = ConfigDict(extra="forbid")

    action: Literal["exactLinkCopied"]  # = activity_log/action_codes.py PAGE_ACTIONS
    emailId: uuid.UUID | None = None
    linkNumber: int = Field(ge=1, le=MAX_LINKS)
    linkLevel: Literal["high", "veryHigh"]


@router.get("/api/activity")
def list_activity(request: Request):
    try:
        return {"actions": list_actions(visitor_id_of(request))}  # → activity_log/list_actions.py
    except DatabaseUnavailableError:
        log_server_event("databaseUnavailable", during="activity")
        return JSONResponse(status_code=503, content={"errorKey": "historyUnavailable"})


@router.post("/api/activity", status_code=204)
def report_page_action(page_action: PageAction, request: Request):
    visitor_id = visitor_id_of(request)
    email_id = str(page_action.emailId) if page_action.emailId else None
    if email_id and not is_theirs(visitor_id, email_id):
        email_id = None
    record_action(visitor_id, page_action.action, email_id,  # → activity_log/record_action.py
                  linkNumber=page_action.linkNumber, linkLevel=page_action.linkLevel)
    return Response(status_code=204)


def is_theirs(visitor_id: str, email_id: str) -> bool:
    try:
        return email_belongs_to(visitor_id, email_id)  # → email_history/get_email.py
    except DatabaseUnavailableError:
        return False
