"""One JSON log line for EVERY web request: which page or API, the answer code, how long it took, from which
address and which browser. On AWS, CloudWatch counts these lines per browser (Contributor Insights,
terraform/monitoring-logs.tf) and rings "one-visitor-flooding" when one browser sends too many a minute.

    {"time": "…", "level": "INFO", "logger": "mail_detector.requests", "server": "i-0abc…", "message": "request",
     "method": "GET", "path": "/api/history", "status": 200, "milliseconds": 12, "ip": "203.0.113.7",
     "visitor": "3f9a1c0b"}

- "visitor": the short fingerprint of the browser's cookie (the same one as in the activity lines) - only when
  the browser SENT a proper one. A first visit, or a robot that keeps no cookies, has none.
- "path": WITHOUT the part after "?", and cut to 200 letters - a robot's junk (…?username=admin&psd=admin)
  stays out of the log.
- "ip": the visitor's address as CloudFront saw it (on AWS: browser → CloudFront → the load balancer → us,
  each one adding the address it saw to "X-Forwarded-For"). Uvicorn believes those additions only from our
  own network (the load balancer) and CloudFront's addresses (FORWARDED_ALLOW_IPS, terraform/servers.tf:
  believed_forwarders), so a visitor can't fake it.
- The load balancer's SUCCESSFUL health checks are left out (about 8 a minute per server would drown the
  real visits); a FAILING one is still written.
It replaces uvicorn's own plain-text visit lines (switched off: --no-access-log in the Dockerfile and
dev/open-app.sh), so every line of our server is JSON.

Called by:  main.py (registers log_every_request for every request)
Uses:       activity_log/record_action.py (visitor_fingerprint), visitor/visitor_cookie.py (the cookie)
"""

import logging
import time

from fastapi import Request

from activity_log.record_action import visitor_fingerprint
from visitor.visitor_cookie import COOKIE_NAME, valid_visitor_id

HEALTH_PATH = "/api/health"
MAX_PATH_LETTERS = 200

log = logging.getLogger("mail_detector.requests")


async def log_every_request(request: Request, call_next):
    started = time.perf_counter()
    status = 500  # if the app breaks before it answers, the line still says so
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        if not is_successful_health_check(request, status):
            log.info("request", extra={"fields": request_fields(request, status, started)})


def is_successful_health_check(request: Request, status: int) -> bool:
    return request.url.path == HEALTH_PATH and status < 400


def request_fields(request: Request, status: int, started: float) -> dict:
    fields = {
        "method": request.method,
        "path": request.url.path[:MAX_PATH_LETTERS],
        "status": status,
        "milliseconds": round((time.perf_counter() - started) * 1000),
        "ip": request.client.host if request.client else None,
    }
    visitor_id = valid_visitor_id(request.cookies.get(COOKIE_NAME))
    if visitor_id:
        fields["visitor"] = visitor_fingerprint(visitor_id)
    return fields
