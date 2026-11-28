"""tool_commands.py - THE LIST of the test tools the panel may run, and the exact command for each.
The page sends only a tool's name + the options picked on it; this file checks every option and builds the
command itself - so the panel can never run anything that is not on this list.

    check-site       ./dev/check-site.sh [http://localhost:8000]                       AWS or this Mac
    send-traffic     ./dev/send-traffic.sh <our AWS site> <rounds>                      AWS only
    custom-traffic   ./dev/custom-traffic.sh [http://localhost:8000] --pages N --scans N  AWS or this Mac
                     --missing N --empty N --minutes N --emails samples|test-mails
    load-test        ./dev/load-test.sh [http://localhost:8000] <steps ...> --seconds N  AWS or this Mac
    break-it         ./dev/break-it.sh stop-app | flood | bad-requests | busy-cpu       AWS only, waits for Enter
    check-destroyed  ./dev/check-destroyed.sh                                           AWS only

Called by:  panel_server.py (build_tool_command)
Uses:       dev/*.sh (the tools themselves), dev/our-aws-site.sh (our AWS site's address, for send-traffic)
"""
import shlex
import subprocess
from dataclasses import dataclass
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent.parent   # job/ - the tools run from here
THIS_MAC_SITE = "http://localhost:8000"                          # the app on this Mac (Mail Detector.app)
BREAK_KINDS = ("stop-app", "flood", "bad-requests", "busy-cpu")
MAX_ROUNDS = 20             # send-traffic: 20 rounds = 520 visits
MAX_STEPS = 8               # load-test: at most 8 steps ...
MAX_SCANS_A_SECOND = 200    # ... each at most 200 scans a second
MIN_SECONDS, MAX_SECONDS = 5, 300   # load-test: how long each step lasts
TRAFFIC_KINDS = {"pages": "Page visits", "scans": "Scans", "missing": "Missing pages", "empty": "Empty emails"}
MAX_TRAFFIC_COUNT = 2000    # custom-traffic: each kind at most 2000 requests ...
MAX_TRAFFIC_MINUTES = 60    # ... spread over at most an hour
EMAIL_CHOICES = ("samples", "test-mails")   # custom-traffic: which emails the scans use


class ToolOptionError(Exception):
    """A tool's name or option the panel won't accept - the message says why (shown on the page)."""


@dataclass
class ToolCommand:
    arguments: list          # the command, word by word (never through a shell)
    waits_for_enter: bool    # break-it says what will happen, then waits for Enter

    def as_typed(self):
        """The command as you would type it in the terminal (shown at the top of the output)."""
        return shlex.join(self.arguments)


def build_tool_command(tool, target, options):
    """tool + "aws" / "mac" + the page's options → the ToolCommand, or ToolOptionError."""
    if target not in ("aws", "mac"):
        raise ToolOptionError("Pick where to test: our AWS site or this Mac.")
    if tool == "check-site":
        return ToolCommand(["./dev/check-site.sh"] + site_argument(target), waits_for_enter=False)
    if tool == "load-test":
        steps = read_steps(options.get("steps"))
        seconds = read_whole_number(options.get("seconds"), MIN_SECONDS, MAX_SECONDS, "Seconds per step")
        return ToolCommand(["./dev/load-test.sh"] + site_argument(target) + steps + ["--seconds", str(seconds)],
                           waits_for_enter=False)
    if tool == "custom-traffic":
        return ToolCommand(["./dev/custom-traffic.sh"] + site_argument(target) + read_traffic_options(options),
                           waits_for_enter=False)
    if target != "aws":
        raise ToolOptionError(f"{tool} works only on our AWS site - switch to 'Our AWS site'.")
    if tool == "send-traffic":
        rounds = read_whole_number(options.get("rounds"), 1, MAX_ROUNDS, "Rounds")
        return ToolCommand(["./dev/send-traffic.sh", find_our_aws_site(), str(rounds)], waits_for_enter=False)
    if tool == "break-it":
        kind = options.get("kind")
        if kind not in BREAK_KINDS:
            raise ToolOptionError("Pick which thing to break.")
        return ToolCommand(["./dev/break-it.sh", kind], waits_for_enter=True)
    if tool == "check-destroyed":
        return ToolCommand(["./dev/check-destroyed.sh"], waits_for_enter=False)
    raise ToolOptionError("The panel doesn't know that tool.")


def site_argument(target):
    """No address = the tool finds our AWS site by itself; this Mac = localhost:8000."""
    return [] if target == "aws" else [THIS_MAC_SITE]


def read_whole_number(value, lowest, highest, name):
    try:
        number = int(str(value).strip())
    except ValueError:
        raise ToolOptionError(f"{name}: a whole number from {lowest} to {highest}.") from None
    if not lowest <= number <= highest:
        raise ToolOptionError(f"{name}: a whole number from {lowest} to {highest}.")
    return number


def read_traffic_options(options):
    """custom-traffic's boxes → ["--pages", "100", "--scans", "50", ...]. A 0 is left out; at least one above 0."""
    arguments = []
    for kind, name in TRAFFIC_KINDS.items():
        count = read_whole_number(options.get(kind, 0), 0, MAX_TRAFFIC_COUNT, name)
        if count:
            arguments += [f"--{kind}", str(count)]
    if not arguments:
        raise ToolOptionError("Nothing to send: put a number above 0 in at least one box.")
    minutes = read_whole_number(options.get("minutes", 0), 0, MAX_TRAFFIC_MINUTES, "Minutes")
    if minutes:
        arguments += ["--minutes", str(minutes)]
    emails = options.get("emails", "samples")
    if emails not in EMAIL_CHOICES:
        raise ToolOptionError("Pick which emails the scans use.")
    if "--scans" in arguments:
        arguments += ["--emails", emails]
    return arguments


def read_steps(value):
    """ "10 25 50 100" (spaces or commas) → ["10", "25", "50", "100"] - each a number of scans a second."""
    words = str(value or "").replace(",", " ").split()
    problem = f"Steps: 1 to {MAX_STEPS} numbers of scans a second, each above 0 and at most {MAX_SCANS_A_SECOND}."
    if not 1 <= len(words) <= MAX_STEPS:
        raise ToolOptionError(problem)
    steps = []
    for word in words:
        try:
            rate = float(word)
        except ValueError:
            raise ToolOptionError(problem) from None
        if not 0 < rate <= MAX_SCANS_A_SECOND:
            raise ToolOptionError(problem)
        steps.append(f"{rate:g}")
    return steps


def find_our_aws_site():
    """Our AWS site's address (whatever terraform printed), by the SAME rules the other tools use (dev/our-aws-site.sh
    refuses any other site). send-traffic.sh needs it written out - the other tools find it by themselves."""
    try:
        answer = subprocess.run(
            ["bash", "-c", "source ./dev/our-aws-site.sh && site=\"$(find_our_website)\" && is_aws_site \"$site\""
                           " && echo \"$site\""],
            cwd=PROJECT_DIR, capture_output=True, text=True, timeout=60)
    except subprocess.TimeoutExpired:
        raise ToolOptionError("Finding our AWS site took too long (terraform output).") from None
    if answer.returncode != 0 or not answer.stdout.strip():
        raise ToolOptionError(answer.stderr.strip() or "Our AWS site wasn't found - run 'terraform apply' first.")
    return answer.stdout.strip()
