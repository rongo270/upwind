"""The History web addresses - a person's saved emails.

    GET    /api/history        the list, newest first (only the list lines)
    GET    /api/history/{id}   one email with its full result - to open it again
    DELETE /api/history/{id}   delete one
    DELETE /api/history        delete all of this person's emails

Everything is for THIS browser only (its visitor cookie). Someone else's email ID → 404,
the same as an ID that doesn't exist. If the database is down → 503 "historyUnavailable".

Called by:  the page - frontend/api/history-api.js
Uses:       visitor/visitor_cookie.py, email_history/list_emails.py, email_history/get_email.py,
            email_history/delete_emails.py, activity_log/record_action.py
"""

import uuid

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from activity_log.record_action import log_server_event, record_action
from database.connect import DatabaseUnavailableError
from email_history.delete_emails import delete_all_saved_emails, delete_saved_email
from email_history.get_email import get_saved_email
from email_history.list_emails import list_saved_emails
from visitor.visitor_cookie import visitor_id_of

router = APIRouter()


@router.get("/api/history")
def list_history(request: Request):
    try:
        return {"emails": list_saved_emails(visitor_id_of(request))}  # → email_history/list_emails.py
    except DatabaseUnavailableError:
        return history_unavailable()


@router.get("/api/history/{email_id}")
def open_saved_email(email_id: uuid.UUID, request: Request):
    visitor_id = visitor_id_of(request)
    try:
        saved = get_saved_email(visitor_id, str(email_id))  # → email_history/get_email.py
    except DatabaseUnavailableError:
        return history_unavailable()
    if saved is None or saved["result"] is None:
        return not_found()
    record_action(visitor_id, "savedEmailOpened", saved["id"])  # → activity_log/record_action.py
    return saved


@router.delete("/api/history/{email_id}")
def delete_one(email_id: uuid.UUID, request: Request):
    visitor_id = visitor_id_of(request)
    try:
        deleted = delete_saved_email(visitor_id, str(email_id))  # → email_history/delete_emails.py
    except DatabaseUnavailableError:
        return history_unavailable()
    if not deleted:
        return not_found()
    record_action(visitor_id, "savedEmailDeleted")
    return {"deleted": 1}


@router.delete("/api/history")
def delete_all(request: Request):
    visitor_id = visitor_id_of(request)
    try:
        count = delete_all_saved_emails(visitor_id)  # → email_history/delete_emails.py
    except DatabaseUnavailableError:
        return history_unavailable()
    record_action(visitor_id, "historyCleared", count=count)
    return {"deleted": count}


def history_unavailable() -> JSONResponse:
    log_server_event("databaseUnavailable", during="history")
    return JSONResponse(status_code=503, content={"errorKey": "historyUnavailable"})


def not_found() -> JSONResponse:
    return JSONResponse(status_code=404, content={"errorKey": "savedEmailNotFound"})
