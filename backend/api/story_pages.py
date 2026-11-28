"""Serves "How I built it" (the folder 00 - HOW I BUILT IT/) at /how-i-built-it/ - the project's story for the
reviewers: the same pages that open with a double-click on the Mac, now also one click away on the live site
(the "How I built it" button at the top of the app). Only page files (HTML, CSS, JS, pictures) - nothing about
anyone's emails.

    /how-i-built-it      → /how-i-built-it/  (the pages' links are relative, so the address must end with "/")
    /how-i-built-it/     → its home page, OPEN ME.html
    /how-i-built-it/…    → its other files: chapters/, look/, screenshots/

On AWS the folder is inside the box (the Dockerfile copies it; .dockerignore lets it in).
No folder (a box built without it) → no pages; the app itself works the same.

Called by:  main.py (add_story_pages)
Uses:       ../00 - HOW I BUILT IT/ (the pages)
"""

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

STORY_DIR = Path(__file__).resolve().parents[2] / "00 - HOW I BUILT IT"  # next to backend/ - on the Mac and in the box
STORY_ADDRESS = "/how-i-built-it"
HOME_PAGE = "OPEN ME.html"


def add_story_pages(app: FastAPI) -> None:
    if not STORY_DIR.is_dir():
        return

    @app.get(STORY_ADDRESS, include_in_schema=False)
    def story_address_with_slash():
        return RedirectResponse(f"{STORY_ADDRESS}/")

    @app.get(f"{STORY_ADDRESS}/", include_in_schema=False)
    def story_home_page():
        return FileResponse(STORY_DIR / HOME_PAGE)

    app.mount(STORY_ADDRESS, StaticFiles(directory=STORY_DIR), name="story")
