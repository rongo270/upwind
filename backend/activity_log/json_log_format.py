"""Every log line of OUR server as one line of JSON - so AWS CloudWatch can search it by field
(e.g. "every scanFailed today", "how long scans take on each server").

    {"time": "2026-11-26T10:42:07.123+00:00", "level": "INFO", "logger": "mail_detector.activity",
     "server": "ip-10-0-1-23", "message": "scanFinished", "action": "scanFinished", "visitor": "3f9a1c0b",
     "emailId": "…", "riskLevel": "high", "score": 72, "milliseconds": 410}

A line can carry extra fields: log.info("…", extra={"fields": {...}}) - record_action.py does that.
The extra fields can never replace the five fixed ones (time, level, logger, server, message).
(Uvicorn's own lines, like "GET /api/health 200", keep their usual plain format.)

Called by:  main.py (setup_json_logs, when the server starts)
Uses:       activity_log/server_name.py
"""

import json
import logging
from datetime import datetime, timezone

from activity_log.server_name import SERVER_NAME


class JsonLogFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        line = {
            "time": datetime.fromtimestamp(record.created, timezone.utc).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "server": SERVER_NAME,
            "message": record.getMessage(),
        }
        for name, value in getattr(record, "fields", {}).items():
            line.setdefault(name, value)
        if record.exc_info:
            line["error"] = self.formatException(record.exc_info)
        return json.dumps(line, ensure_ascii=False, default=str)


def setup_json_logs() -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(JsonLogFormatter())
    logging.basicConfig(level=logging.INFO, handlers=[handler], force=True)
