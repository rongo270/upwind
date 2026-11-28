"""Mail Detector backend - the starting point of the server.

Creates the FastAPI app, adds the API routes (api/), and serves the web page (../frontend)
and the project's story, "How I built it" (../00 - HOW I BUILT IT, at /how-i-built-it/).
Run from backend/:  .venv/bin/uvicorn main:app --port 8000
API test page:      http://localhost:8000/docs
The database (PostgreSQL - AWS RDS later) is found through DATABASE_URL → database/connect.py
"""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from activity_log.json_log_format import setup_json_logs
from activity_log.log_every_request import log_every_request
from activity_log.record_action import log_server_event
from api.activity_route import router as activity_router
from api.health_route import router as health_router
from api.history_route import router as history_router
from api.parse_route import router as parse_router
from api.served_by_header import add_served_by_header
from api.story_pages import add_story_pages
from database.connect import close_database
from database.delete_old_rows import start_daily_cleanup
from visitor.visitor_cookie import give_every_browser_an_id

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

setup_json_logs()  # every log line as JSON, for CloudWatch → activity_log/json_log_format.py


@asynccontextmanager
async def server_life(app: FastAPI):
    log_server_event("serverStarted")      # → activity_log/record_action.py
    cleanup = start_daily_cleanup()        # the 60-day cleanup → database/delete_old_rows.py
    yield
    cleanup.cancel()
    close_database()                       # → database/connect.py


app = FastAPI(
    title="Mail Detector API",
    description="Grades an email for phishing, and keeps each browser's History.",
    lifespan=server_life,
)

app.include_router(health_router)
app.include_router(parse_router)
app.include_router(history_router)   # saved emails  → api/history_route.py
app.include_router(activity_router)  # activity log  → api/activity_route.py

app.middleware("http")(give_every_browser_an_id)  # the visitor cookie → visitor/visitor_cookie.py
app.middleware("http")(add_served_by_header)      # which server answered → api/served_by_header.py


@app.middleware("http")
async def always_send_latest_page_files(request, call_next):
    """Tells the browser to check for a newer copy of the page files every time."""
    response = await call_next(request)
    if not request.url.path.startswith("/api"):
        response.headers["Cache-Control"] = "no-cache"
    return response


# Added LAST = runs FIRST, around everything else: it sees the final answer and the whole time it took.
app.middleware("http")(log_every_request)  # one JSON line per request → activity_log/log_every_request.py


# "How I built it" at /how-i-built-it/ → api/story_pages.py (before the page files: "/" would catch it)
add_story_pages(app)

# Must be last: everything that isn't an API route is a page file from frontend/.
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
