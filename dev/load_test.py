"""load_test.py - the load test's engine: sends scans at a steady speed, step by step, and measures the answers.
Run by dev/load-test.sh (it checks the address is OUR site first) - not by hand.

    python load_test.py <site> <scans a second, one number per step …> [--seconds 60]

Each step, for --seconds: starts N scans every second ON TIME, whether or not the earlier ones have answered.
Real visitors don't wait for each other - so when the site slows down, the queue grows, like in real life.
Each scan = one of the 22 fake sample emails, in turn, with NO cookie: every scan is a new visitor. This tests
ALL visitors together ("one browser flooding" is dev/break-it.sh flood).
For each step it prints: sent, OK, failed (by answer code / no answer), the answer time (normal = half are
faster, the slowest 5%, the slowest one) and which server answered how many.
A step HELD when under 1% failed and the slowest 5% answered within 3 seconds (the slow-answers alarm's line).
It stops after the first step that didn't hold - that's past the limit.
At the end: the highest step that held, and 70% of it - the number for a "traffic-high" alarm.

Called by:  dev/load-test.sh
Uses:       backend/tests/sample_emails/ (fake), httpx (backend/.venv, from requirements-dev.txt)
"""
import argparse
import asyncio
import http.cookiejar
import sys
import time
from collections import Counter
from pathlib import Path

import httpx

SAMPLES = Path(__file__).resolve().parent.parent / "backend" / "tests" / "sample_emails"
MAX_FAILED_SHARE = 0.01      # a step holds with under 1% failed …
MAX_SLOWEST_5_PERCENT = 3.0  # … and the slowest 5% within 3 s (terraform/monitoring-alarms.tf: slow-answers)
ALARM_SHARE = 0.7            # a traffic alarm: at 70% of the highest step that held
ANSWER_TIMEOUT = 30          # seconds - no answer by then = failed
BREATHER_SECONDS = 10        # a short pause between steps, so each step starts from a calm site


def main():
    arguments = read_arguments()
    emails = read_sample_emails()
    print(f"Load test of {arguments.site}: steps of {', '.join(f'{rate:g}' for rate in arguments.steps)} scans a"
          f" second, {arguments.seconds} s each ({len(emails)} fake sample emails, in turn). Ctrl+C stops it.")
    try:
        asyncio.run(run_all_steps(arguments.site, arguments.steps, arguments.seconds, emails))
    except KeyboardInterrupt:
        print("\nStopped.")
        sys.exit(130)


def read_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Load test of OUR site (run through dev/load-test.sh).")
    parser.add_argument("site")
    parser.add_argument("steps", nargs="+", type=float, help="scans a second, one number per step")
    parser.add_argument("--seconds", type=int, default=60, help="how long each step lasts (default 60)")
    return parser.parse_args()


def read_sample_emails() -> list[tuple[str, bytes]]:
    return [(path.name, path.read_bytes()) for path in sorted(SAMPLES.iterdir()) if path.is_file()]


async def run_all_steps(site: str, steps: list[float], seconds: int, emails: list[tuple[str, bytes]]):
    highest_held = None
    async with new_client() as client:
        for number, rate in enumerate(steps, start=1):
            print(f"\nStep {number}: {rate:g} scans a second for {seconds} s …", flush=True)
            answers, sending_seconds = await run_one_step(client, site, rate, seconds, emails)
            if not print_step(answers, sending_seconds):
                break
            highest_held = rate
            if number < len(steps):
                await asyncio.sleep(BREATHER_SECONDS)
    print_result(highest_held, steps)


def new_client() -> httpx.AsyncClient:
    # A cookie jar that keeps NOTHING: the app gives every answer an ID cookie, and we never send it back,
    # so every scan is a new visitor.
    keeps_no_cookies = http.cookiejar.CookieJar(http.cookiejar.DefaultCookiePolicy(allowed_domains=[]))
    return httpx.AsyncClient(
        cookies=keeps_no_cookies,
        timeout=ANSWER_TIMEOUT,
        limits=httpx.Limits(max_connections=1000, max_keepalive_connections=200),
    )


async def run_one_step(client, site, rate, seconds, emails) -> tuple[list[tuple], float]:
    """Starts round(rate × seconds) scans, each one on its own moment. → (the answers, how long the sending took)"""
    answers: list[tuple] = []
    scans = []
    loop = asyncio.get_running_loop()
    started = loop.time()
    for number in range(round(rate * seconds)):
        wait = started + number / rate - loop.time()
        if wait > 0:
            await asyncio.sleep(wait)
        name, body = emails[number % len(emails)]
        scans.append(asyncio.create_task(send_one_scan(client, site, name, body, answers)))
    sending_seconds = loop.time() - started
    await asyncio.gather(*scans)
    return answers, sending_seconds


async def send_one_scan(client, site, name, body, answers):
    """One scan → one answer: (200 / the error code / "no answer …", seconds, which server)"""
    started = time.perf_counter()
    try:
        response = await client.post(f"{site}/api/parse", content=body, headers={"X-File-Name": name})
        outcome, server = response.status_code, response.headers.get("x-served-by", "?")
    except httpx.TimeoutException:
        outcome, server = f"no answer in {ANSWER_TIMEOUT} s", "?"
    except httpx.HTTPError as error:
        outcome, server = f"no answer ({type(error).__name__})", "?"
    answers.append((outcome, time.perf_counter() - started, server))


def print_step(answers: list[tuple], sending_seconds: float) -> bool:
    """Prints the step's numbers → did it hold?"""
    times = sorted(seconds for _, seconds, _ in answers)
    failed = Counter(outcome for outcome, _, _ in answers if outcome != 200)
    servers = Counter(server for outcome, _, server in answers if outcome == 200)
    failed_count = sum(failed.values())
    failed_share = failed_count / len(answers)
    slowest_5_percent = percentile(times, 0.95)

    print(f"  sent {len(answers)} in {sending_seconds:.0f} s · OK {len(answers) - failed_count}"
          f" · failed {failed_count} ({failed_share:.1%})")
    if failed:
        print("  failed: " + ", ".join(f"{count} × {outcome}" for outcome, count in failed.most_common()))
    print(f"  answer time: normal {as_time(percentile(times, 0.5))} · slowest 5% {as_time(slowest_5_percent)}"
          f" · slowest {as_time(times[-1])}")
    print("  servers: " + (", ".join(f"{server} {count}" for server, count in sorted(servers.items())) or "none"))

    held = failed_share < MAX_FAILED_SHARE and slowest_5_percent <= MAX_SLOWEST_5_PERCENT
    print("  → HELD" if held else "  → did NOT hold (too many failed, or the slowest 5% over 3 s)", flush=True)
    return held


def print_result(highest_held: float | None, steps: list[float]):
    print()
    if highest_held is None:
        print("Not even the first step held - look at the failures above, and the dashboard.")
        return
    per_minute = highest_held * 60
    print(f"Highest step that held: {highest_held:g} scans a second ({per_minute:,.0f} a minute).")
    if highest_held == steps[-1]:
        print("It held EVERY step, so the limit wasn't reached - run again with bigger steps"
              f" (e.g. {steps[-1] * 1.5:g} {steps[-1] * 2:g}) before choosing an alarm number.")
        return
    print(f"A 'traffic-high' alarm at 70% of that: about {per_minute * ALARM_SHARE:,.0f} scans a minute,"
          f" all visitors together.")


def percentile(sorted_values: list[float], share: float) -> float:
    return sorted_values[min(len(sorted_values) - 1, round(share * (len(sorted_values) - 1)))]


def as_time(seconds: float) -> str:
    return f"{seconds * 1000:.0f} ms" if seconds < 1 else f"{seconds:.1f} s"


if __name__ == "__main__":
    main()
