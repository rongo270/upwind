"""panel_server.py - THE TEST PANEL's small web server (its table of contents): serves the page in page/ and
the API below. Only on this Mac (127.0.0.1:8002) - nobody else on the network can reach it.
Built-in Python only (no packages to install).

    GET  /                       the page (page/index.html + its JS / CSS)
    POST /api/run                {"tool": "check-site", "target": "aws", "options": {...}} → starts it
    GET  /api/output?run=N&from=M  the running (or last) tool's output from letter M on + running / finished
    POST /api/enter              types Enter for the tool (break-it waits for one before it breaks anything)
    POST /api/stop               stops the tool, like Ctrl+C

Safety: it runs ONLY the tools in tool_commands.py, with options it checked there - never a command from the
page. Every request must name our own address (Host), and a button press must come from our own page (Origin
+ JSON) - so another website open in the browser can't press the buttons for you.

    python3 panel_server.py      (start-test-panel.sh does it, and opens the page)

Called by:  start-test-panel.sh
Uses:       tool_commands.py (which command), running_tool.py (runs it, keeps its output), page/
"""
import json
import signal
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from running_tool import RunningTool, ToolBusyError        # → running_tool.py
from tool_commands import ToolOptionError, build_tool_command   # → tool_commands.py

PORT = 8002   # 8000 = the app, 8001 = the Docker box
OUR_HOSTS = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}
OUR_ORIGINS = {f"http://{host}" for host in OUR_HOSTS}
PAGE_DIR = Path(__file__).resolve().parent / "page"
CONTENT_TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
                 ".css": "text/css; charset=utf-8"}
MAX_REQUEST_BYTES = 10_000

running_tool = RunningTool()


def page_files():
    """The only files the server hands out: "/" + each file in page/ (nothing else on the disk)."""
    files = {"/" + file.name: file for file in PAGE_DIR.iterdir() if file.suffix in CONTENT_TYPES}
    files["/"] = PAGE_DIR / "index.html"
    return files


class PanelRequestHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if not self.is_our_address():
            return
        address = urlsplit(self.path)
        if address.path == "/api/output":
            query = parse_qs(address.query)
            self.send_json(200, running_tool.output_since(read_number(query, "run"), read_number(query, "from")))
            return
        file = page_files().get(address.path)
        if file is None:
            self.send_json(404, {"error": "No such page."})
            return
        self.send_answer(200, CONTENT_TYPES[file.suffix], file.read_bytes())

    def do_POST(self):
        if not self.is_our_address() or not self.is_from_our_page():
            return
        path = urlsplit(self.path).path
        if path == "/api/run":
            self.start_tool()
        elif path == "/api/enter":
            running_tool.press_enter()
            self.send_json(200, {"ok": True})
        elif path == "/api/stop":
            running_tool.stop()
            self.send_json(200, {"ok": True})
        else:
            self.send_json(404, {"error": "No such address."})

    def start_tool(self):
        request = self.read_json()
        if request is None:
            return
        tool = request.get("tool")
        try:
            command = build_tool_command(tool, request.get("target"), request.get("options") or {})
            running_tool.start(tool, command)
        except ToolOptionError as problem:
            self.send_json(400, {"error": str(problem)})
            return
        except ToolBusyError:
            self.send_json(409, {"error": "Another test is still running - wait for it, or press Stop."})
            return
        self.send_json(200, {"ok": True})

    # ── Safety checks ─────────────────────────────────────────────────────────────────────────────────────

    def is_our_address(self):
        """The browser must be asking for OUR address (stops "DNS rebinding": another site's name pointed
        at this Mac)."""
        if self.headers.get("Host") in OUR_HOSTS:
            return True
        self.send_json(403, {"error": "Open the panel at http://localhost:8002."})
        return False

    def is_from_our_page(self):
        """A button press must come from our own page: the browser says where it comes from (Origin), and
        JSON can't be sent from another website without asking us first (we never say yes)."""
        content_type = self.headers.get("Content-Type", "").split(";")[0].strip()
        if self.headers.get("Origin") in OUR_ORIGINS and content_type == "application/json":
            return True
        self.send_json(403, {"error": "Only the panel's own page can press its buttons."})
        return False

    # ── Reading and answering ─────────────────────────────────────────────────────────────────────────────

    def read_json(self):
        length = int(self.headers.get("Content-Length") or 0)
        if not 0 < length <= MAX_REQUEST_BYTES:
            self.send_json(400, {"error": "Bad request."})
            return None
        try:
            request = json.loads(self.rfile.read(length))
        except ValueError:
            request = None
        if not isinstance(request, dict):
            self.send_json(400, {"error": "Bad request."})
            return None
        return request

    def send_json(self, status, answer):
        self.send_answer(status, "application/json", json.dumps(answer).encode())

    def send_answer(self, status, content_type, body):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *arguments):
        pass   # no line per request (the page asks for the output twice a second)


def read_number(query, name):
    try:
        return int(query.get(name, ["0"])[0])
    except ValueError:
        return 0


def close_panel(signal_number, frame):
    raise KeyboardInterrupt   # pkill (SIGTERM) closes the panel the same way as Ctrl+C


if __name__ == "__main__":
    # Started in the background (nohup ... &), the panel was told to IGNORE Ctrl+C - and every tool it starts
    # would ignore it too, so Stop couldn't stop them nicely. Listening to it again here gives the tools back
    # the normal Ctrl+C (break-it.sh's "Stopped.", load_test.py's "Stopped.").
    signal.signal(signal.SIGINT, signal.default_int_handler)
    signal.signal(signal.SIGTERM, close_panel)
    server = ThreadingHTTPServer(("127.0.0.1", PORT), PanelRequestHandler)
    print(f"Test panel on http://localhost:{PORT} (stop: pkill -f panel_server.py)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        running_tool.stop(wait=True)   # don't leave a tool running with nobody watching
