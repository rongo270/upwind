"""Leaves the load balancer's SUCCESSFUL health checks out of the server log, so they don't drown the real visits.

On AWS the load balancer asks every server "GET /api/health" about 8 times a minute. Without this, each one
is a line in the log (→ CloudWatch), and the real visits get lost between them.
A FAILING health check (an error answer) is still written; only the "200 OK" ones are skipped.

Called by:  main.py (skip_health_check_lines, when the server starts)
"""

import logging

HEALTH_PATH = "/api/health"


class SkipSuccessfulHealthChecks(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        # Uvicorn's visit line: '%s - "%s %s HTTP/%s" %d' → (client, method, path, http version, status code)
        args = record.args
        if isinstance(args, tuple) and len(args) == 5:
            path, status = str(args[2]).split("?")[0], args[4]
            if path == HEALTH_PATH and isinstance(status, int) and status < 400:
                return False
        return True


def skip_health_check_lines() -> None:
    logging.getLogger("uvicorn.access").addFilter(SkipSuccessfulHealthChecks())
