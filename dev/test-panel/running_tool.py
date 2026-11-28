"""running_tool.py - runs ONE test tool at a time, and keeps what it prints so the page can show it live.

    start(name, command)     starts it (ToolBusyError while another one still runs)
    output_since(run, from)  what it printed from letter N on + running / finished (+ its exit code)
    press_enter()            types Enter for it (break-it waits for one before it breaks anything)
    stop()                   stops it like Ctrl+C - and, if it doesn't end, harder after 5 s, then 10 s
                             (also when the panel itself is closed: no tool left running unwatched)

The tool runs from job/ with no terminal: the tools then print no colours, and the page colours the lines.
Its output is kept only in memory, for the last run (a reload of the page shows it again from the start).

Called by:  panel_server.py
Uses:       tool_commands.py (PROJECT_DIR, ToolCommand)
"""
import os
import signal
import subprocess
import threading
import time

from tool_commands import PROJECT_DIR   # → tool_commands.py

MAX_OUTPUT_LETTERS = 2_000_000   # a tool's output kept for the page (a long load test prints ~5,000)
STOP_GRACE_SECONDS = 5           # Ctrl+C first; still running after 5 s → "terminate"; after 10 s → "kill"
EXTRA_PATH = "/opt/homebrew/bin:/usr/local/bin"   # aws, terraform, jq (a double-clicked app starts without them)


class ToolBusyError(Exception):
    """Another tool still runs - one at a time."""


class RunningTool:
    def __init__(self):
        self._lock = threading.Lock()
        self._process = None
        self._run_number = 0        # 0 = nothing run yet; +1 on every start (the page notices a new run)
        self._tool_name = ""
        self._command_as_typed = ""
        self._output = ""
        self._started_at = 0.0
        self._finished_at = None
        self._exit_code = None
        self._waits_for_enter = False
        self._stopping = False

    def start(self, tool_name, command):
        with self._lock:
            if self._process is not None and self._exit_code is None:
                raise ToolBusyError()
            environment = dict(os.environ, PYTHONUNBUFFERED="1",   # load_test.py's lines come out right away
                               PATH=f"{EXTRA_PATH}:{os.environ.get('PATH', '/usr/bin:/bin')}")
            self._process = subprocess.Popen(
                command.arguments, cwd=PROJECT_DIR, env=environment,
                stdin=subprocess.PIPE if command.waits_for_enter else subprocess.DEVNULL,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                start_new_session=True)   # its own group: Stop reaches it AND everything it started
            self._run_number += 1
            self._tool_name = tool_name
            self._command_as_typed = command.as_typed()
            self._output = f"$ {self._command_as_typed}\n"
            self._started_at = time.time()
            self._finished_at = None
            self._exit_code = None
            self._waits_for_enter = command.waits_for_enter
            self._stopping = False
            process, run_number = self._process, self._run_number
        threading.Thread(target=self._keep_output, args=(process, run_number), daemon=True).start()
        threading.Thread(target=self._wait_for_end, args=(process, run_number), daemon=True).start()

    def output_since(self, run_number, start):
        """The page asks with the run it knows + how many letters it has. A new run → from the start."""
        with self._lock:
            if run_number != self._run_number:
                start = 0
            start = max(0, min(start, len(self._output)))
            until = self._finished_at or time.time()
            return {
                "runNumber": self._run_number,
                "tool": self._tool_name,
                "command": self._command_as_typed,
                "running": self._process is not None and self._exit_code is None,
                "exitCode": self._exit_code,
                "waitsForEnter": self._waits_for_enter and self._exit_code is None,
                "stopping": self._stopping and self._exit_code is None,
                "stoppedByYou": self._stopping and self._exit_code is not None,   # Stop was pressed
                "seconds": round(until - self._started_at) if self._run_number else 0,   # how long it ran
                "text": self._output[start:],
                "next": len(self._output),
            }

    def press_enter(self):
        with self._lock:
            process = self._process
            if process is None or self._exit_code is not None or not self._waits_for_enter:
                return
            self._waits_for_enter = False
        try:
            process.stdin.write(b"\n")
            process.stdin.flush()
        except (BrokenPipeError, OSError):
            pass   # it ended in the meantime

    def stop(self, wait=False):
        """wait=True (the panel itself is closing): stops it right here, before the panel ends."""
        with self._lock:
            process = self._process
            if process is None or self._exit_code is not None or self._stopping:
                return
            self._stopping = True
            self._waits_for_enter = False
        if wait:
            stop_process_group(process.pid)
        else:
            threading.Thread(target=stop_process_group, args=(process.pid,), daemon=True).start()

    def _keep_output(self, process, run_number):
        for line in iter(process.stdout.readline, b""):
            with self._lock:
                if run_number != self._run_number:
                    return
                if len(self._output) < MAX_OUTPUT_LETTERS:
                    self._output += line.decode("utf-8", errors="replace")
                    if len(self._output) >= MAX_OUTPUT_LETTERS:
                        self._output += "\n(The panel stopped showing the output here - too long.)\n"

    def _wait_for_end(self, process, run_number):
        exit_code = process.wait()
        time.sleep(0.3)   # the last lines on their way
        with self._lock:
            if run_number == self._run_number:
                self._exit_code = exit_code
                self._finished_at = time.time()
                ran_for = format_duration(self._finished_at - self._started_at)
                self._output += f"\n(Finished after {ran_for} - exit code {exit_code}.)\n"


def stop_process_group(group_id):
    """Like Ctrl+C in a terminal: the whole group gets SIGINT (break-it then stops its own helpers).
    Anything still alive 5 s later gets SIGTERM, and 5 s after that SIGKILL."""
    for stop_signal in (signal.SIGINT, signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(group_id, stop_signal)
        except ProcessLookupError:
            return   # the whole group has ended
        deadline = time.time() + STOP_GRACE_SECONDS
        while time.time() < deadline:
            time.sleep(0.2)
            try:
                os.killpg(group_id, 0)   # 0 = only asks "is anyone in the group still alive?"
            except ProcessLookupError:
                return


def format_duration(seconds):
    seconds = round(seconds)
    return f"{seconds // 60} min {seconds % 60} s" if seconds >= 60 else f"{seconds} s"
