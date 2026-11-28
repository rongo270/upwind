"""Gives every browser its own random ID in a cookie - that's how the History knows whose emails are whose.

No login and no passwords: the first visit gets a new random ID (a UUID - impossible to guess),
and the browser sends it back on every request. Each server reads it the same way, so on AWS it
doesn't matter which of the two servers answers.

The cookie:   HttpOnly  - the page's JavaScript can't read it (a script can't steal it)
              SameSite  - other websites can't use it to act for the person
              Secure    - only sent over https (when the site is on https - on AWS it is: CloudFront)
              renewed on every visit, so an active person's History never disappears; the emails
              themselves are still deleted after 60 days.
A cookie that isn't a proper random ID is ignored and replaced.

Called by:  main.py (registers give_every_browser_an_id for every request)
            api/parse_route.py, api/history_route.py, api/activity_route.py (visitor_id_of)
"""

import uuid

from fastapi import Request

COOKIE_NAME = "visitor"
COOKIE_DAYS = 365
NO_COOKIE_PATHS = {"/api/health"}  # the load balancer's health checks get no ID


async def give_every_browser_an_id(request: Request, call_next):
    visitor_id = valid_visitor_id(request.cookies.get(COOKIE_NAME)) or str(uuid.uuid4())
    request.state.visitor_id = visitor_id

    response = await call_next(request)
    if request.url.path not in NO_COOKIE_PATHS:
        response.set_cookie(
            COOKIE_NAME, visitor_id, max_age=COOKIE_DAYS * 24 * 60 * 60, path="/",
            httponly=True, samesite="lax", secure=is_https(request),
        )
    return response


def visitor_id_of(request: Request) -> str:
    return request.state.visitor_id


def valid_visitor_id(value: str | None) -> str | None:
    try:
        visitor_id = uuid.UUID(value or "")
    except ValueError:
        return None
    return str(visitor_id) if visitor_id.version == 4 else None


def is_https(request: Request) -> bool:
    # On AWS: browser ─https─► CloudFront ─http─► load balancer ─http─► this server. The load balancer's note
    # ("X-Forwarded-Proto") only knows CloudFront's plain http; CloudFront's own note says what the BROWSER used
    # (terraform/https.tf). A faked note can only lock the faker's own cookie.
    return (request.url.scheme == "https"
            or request.headers.get("x-forwarded-proto") == "https"
            or request.headers.get("cloudfront-forwarded-proto") == "https")
