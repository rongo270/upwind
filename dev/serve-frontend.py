"""Tiny local server for the frontend while we build it (there is no backend yet).

Serves the frontend/ folder at http://localhost:8000. Browsers only allow
`import` between JS files when the page comes from a server, not from a file.
It also tells the browser not to cache, so a refresh always shows the latest code.

Run:  python3 dev/serve-frontend.py      (or just double-click "Mail Detector.app")
Stop: Ctrl+C, or  pkill -f serve-frontend.py
"""

import functools
import http.server
from pathlib import Path

PORT = 8000
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"


class NoCacheHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


if __name__ == "__main__":
    handler = functools.partial(NoCacheHandler, directory=str(FRONTEND_DIR))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), handler)
    print(f"Serving {FRONTEND_DIR} at http://localhost:{PORT}")
    server.serve_forever()
