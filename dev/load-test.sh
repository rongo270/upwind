#!/bin/bash
# load-test.sh - HOW MUCH can our site take? Sends scans at a steady speed, in steps - 10, 25, 50, then 100
# a second, 1 minute each - and prints for each step: how fast the answers came (normal and the slowest 5%),
# how many failed, and which server answered. It stops at the first step the site can't keep up with: the limit.
# At the end: the number for a "traffic-high" alarm (70% of the highest step that held).
#
#   ./dev/load-test.sh                                          our AWS site, steps 10 25 50 100 (~5 minutes)
#   ./dev/load-test.sh 5 10 20 40                               other steps (scans a second)
#   ./dev/load-test.sh http://localhost:8000 2 5 --seconds 15   the app on this Mac, shorter steps
#
# While it runs, watch the dashboard: requests, CPU, answer time (p95), the database's connections.
# Each scan is a new visitor (no cookie) and is saved to that visitor's History, like a real one
# (a full run = 11,100 rows, ~50 MB; the 60-day cleanup or `terraform destroy` removes them).
# Costs a few cents (the servers' extra CPU). Only our own site.
#
# Uses: our-aws-site.sh, load_test.py (the sending + the numbers), setup-backend.sh (backend/.venv with httpx)

set -uo pipefail
DEV="$(cd "$(dirname "$0")" && pwd)"
source "$DEV/our-aws-site.sh"

site_given=""
case "${1:-}" in
  http://* | https://*) site_given="$1"; shift ;;
esac
SITE="$(find_our_website "$site_given")" || exit 1
if [ $# -eq 0 ]; then set -- 10 25 50 100; fi

"$DEV/setup-backend.sh" > /dev/null || exit 1
ulimit -n 4096 2>/dev/null || true   # many answers on the way at once = many open connections (macOS allows 256)
exec "$DEV/../backend/.venv/bin/python" "$DEV/load_test.py" "$SITE" "$@"
