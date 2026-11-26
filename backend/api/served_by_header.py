"""Adds "X-Served-By: <this server's name>" to every answer — which of the two AWS servers answered.

On AWS the load balancer sends each visit to one of the two servers. This hidden line in every answer
says which one (the EC2's ID, like i-0d13…), so you can watch them take turns:
    curl -sI http://<the website>/api/health | grep -i served-by
(in the browser: Developer Tools → Network → any request → its answer's headers).
The name is not a secret and opens nothing — it's the same name the logs and the activity rows use.

Called by:  main.py (registers add_served_by_header for every request)
Uses:       activity_log/server_name.py (SERVER_NAME)
"""

import re

from fastapi import Request

from activity_log.server_name import SERVER_NAME

HEADER_NAME = "X-Served-By"


def header_safe_name(name: str) -> str:
    """Only letters, digits, dot, dash and underscore, at most 64 — a header line can never be broken by it."""
    return re.sub(r"[^A-Za-z0-9._-]", "", name)[:64] or "unknown"


SERVED_BY = header_safe_name(SERVER_NAME)


async def add_served_by_header(request: Request, call_next):
    response = await call_next(request)
    response.headers[HEADER_NAME] = SERVED_BY
    return response
