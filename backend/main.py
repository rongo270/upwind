"""Mail Detector backend — the starting point of the server.

Creates the FastAPI app, adds the API routes (api/), and serves the web page (../frontend).
Run from backend/:  .venv/bin/uvicorn main:app --port 8000
API test page:      http://localhost:8000/docs
"""

import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from api.health_route import router as health_router
from api.parse_route import router as parse_router

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

app = FastAPI(
    title="Mail Detector API",
    description="Splits an email into headers, content and files.",
)

app.include_router(health_router)
app.include_router(parse_router)


@app.middleware("http")
async def always_send_latest_page_files(request, call_next):
    """Tells the browser to check for a newer copy of the page files every time."""
    response = await call_next(request)
    if not request.url.path.startswith("/api"):
        response.headers["Cache-Control"] = "no-cache"
    return response


# Must be last: everything that isn't an API route is a page file from frontend/.
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
