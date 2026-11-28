#!/bin/bash
# custom-traffic.sh - sends EXACTLY the traffic you choose to OUR website, so the dashboard shows it:
# how many page visits, scans, missing pages (404) and empty emails (422), and how fast.
# (send-traffic.sh is the quick fixed one: "rounds" of the same mix.)
#
#   ./dev/custom-traffic.sh --pages 100 --scans 50 --missing 20 --empty 10 --minutes 5
#   ./dev/custom-traffic.sh --scans 200 --emails test-mails           Ron's 50 realistic emails, round and round
#   ./dev/custom-traffic.sh http://localhost:8000 --pages 20          the app on this Mac
#
#   --pages N      open the main page N times                              → 200
#   --scans N      scan N emails (each one saved to this browser's History) → 200
#   --missing N    ask N times for a page that doesn't exist                → 404 (the visitor's mistake)
#   --empty N      send N empty emails                                      → 422 = a failed scan (errorEmptyFile)
#   --minutes N    spread it all evenly over N minutes (a steady line on the graphs);
#                  0 or left out = as fast as one browser can, one request at a time (one spike)
#   --emails samples | test-mails
#                  which emails the scans use: backend/tests/sample_emails/ (22 fake - the default) or
#                  test-mails/ (Ron's 50 realistic ones); round and round until N
#
# A number left out = 0. Each at most 2000, minutes at most 60. The kinds go out mixed, in a random order.
# All of it is ONE browser (one cookie) - one line in the dashboard's "busiest browsers". Over 300 requests
# a minute for 2 minutes, the alarm one-visitor-flooding rings (that is what it is for).
# At the end: how many answers of each kind, code and server (000 = no answer at all). Ctrl+C stops it and
# still prints them. The graphs show it after 1-2 minutes.
#
# Called by:  you, the test panel (test-panel/tool_commands.py)
# Uses:       our-aws-site.sh (only OUR site), backend/tests/sample_emails/ (all fake), test-mails/

set -uo pipefail
DEV="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(cd "$DEV/.." && pwd)"
source "$DEV/our-aws-site.sh"

MAX_COUNT=2000     # each kind at most 2000 requests ...
MAX_MINUTES=60     # ... spread over at most an hour (more = load-test.sh's job)
FLOOD_LIMIT=300    # one browser over 300 a minute → one-visitor-flooding (terraform/monitoring-alarms.tf)

# ── 1. Read the options ───────────────────────────────────────────────────────────────────────────────────────

stop_with() {
  echo "$1" >&2
  echo "Example: ./dev/custom-traffic.sh --pages 100 --scans 50 --missing 20 --empty 10 --minutes 5" >&2
  exit 1
}

check_number() {   # option, value, highest - stops with a clear sentence unless it's a whole number 0..highest
  case "$2" in
    '' | *[!0-9]*) stop_with "$1 needs a whole number from 0 to $3 (got '$2')." ;;
  esac
  if [ "${#2}" -gt 4 ] || [ "$((10#$2))" -gt "$3" ]; then stop_with "$1: at most $3."; fi
}

PAGES=0; SCANS=0; MISSING=0; EMPTY=0; MINUTES=0; EMAILS="samples"; SITE_GIVEN=""
while [ $# -gt 0 ]; do
  case "$1" in
    --pages | --scans | --missing | --empty | --minutes)
      [ $# -ge 2 ] || stop_with "$1 needs a number after it."
      if [ "$1" = "--minutes" ]; then check_number "$1" "$2" "$MAX_MINUTES"; else check_number "$1" "$2" "$MAX_COUNT"; fi
      number=$((10#$2))
      case "$1" in
        --pages) PAGES=$number ;;
        --scans) SCANS=$number ;;
        --missing) MISSING=$number ;;
        --empty) EMPTY=$number ;;
        --minutes) MINUTES=$number ;;
      esac
      shift 2 ;;
    --emails)
      [ $# -ge 2 ] || stop_with "--emails needs: samples or test-mails."
      case "$2" in
        samples | test-mails) EMAILS="$2" ;;
        *) stop_with "--emails: samples or test-mails (got '$2')." ;;
      esac
      shift 2 ;;
    --*) stop_with "Unknown option $1." ;;
    *)
      [ -z "$SITE_GIVEN" ] || stop_with "Only one website address, please."
      SITE_GIVEN="$1"
      shift ;;
  esac
done

TOTAL=$((PAGES + SCANS + MISSING + EMPTY))
[ "$TOTAL" -gt 0 ] || stop_with "Nothing to send: give at least one of --pages, --scans, --missing, --empty."
SITE="$(find_our_website "$SITE_GIVEN")" || exit 1

if [ "$EMAILS" = "test-mails" ]; then
  EMAIL_FILES=("$PROJECT_DIR/test-mails"/*.eml)
  EMAILS_NAME="test-mails/, ${#EMAIL_FILES[@]} realistic"
else
  EMAIL_FILES=("$PROJECT_DIR/backend/tests/sample_emails"/*)
  EMAILS_NAME="sample_emails/, ${#EMAIL_FILES[@]} fake"
fi
if [ "$SCANS" -gt 0 ] && [ ! -f "${EMAIL_FILES[0]}" ]; then stop_with "No emails found for --emails $EMAILS."; fi

# ── 2. The plan: one line per request, mixed in a random order ────────────────────────────────────────────────

WORK="$(mktemp -d)"   # the plan, the answers and this browser's cookie - thrown away at the end
trap 'rm -rf "$WORK"' EXIT
PLAN="$WORK/plan"
ANSWERS="$WORK/answers"   # one line per answer: "<kind> <code> <which server>"
COOKIES="$WORK/cookies"
: > "$ANSWERS"

write_lines() {   # text, how many times
  local i=0
  while [ "$i" -lt "$2" ]; do echo "$1"; i=$((i + 1)); done
}

{
  write_lines "page" "$PAGES"
  i=0
  while [ "$i" -lt "$SCANS" ]; do
    echo "scan ${EMAIL_FILES[$((i % ${#EMAIL_FILES[@]}))]}"   # the emails in turn, round and round
    i=$((i + 1))
  done
  write_lines "missing" "$MISSING"
  write_lines "empty" "$EMPTY"
} | awk 'BEGIN { srand() } { print rand() "\t" $0 }' | sort -n | cut -f2- > "$PLAN"

# ── 3. Say what will happen ───────────────────────────────────────────────────────────────────────────────────

format_time() {   # seconds → "4 min 10 s" / "35 s"
  if [ "$1" -ge 60 ]; then echo "$(($1 / 60)) min $(($1 % 60)) s"; else echo "$1 s"; fi
}

echo "Sending to: $SITE"
echo "  $PAGES page visits (200) · $SCANS scans (200) · $MISSING missing pages (404) · $EMPTY empty emails (422)"
[ "$SCANS" -gt 0 ] && echo "  the scans use $EMAILS_NAME emails"
if [ "$MINUTES" -gt 0 ]; then
  PER_MINUTE=$(( (TOTAL + MINUTES - 1) / MINUTES ))
  echo "  = $TOTAL requests as ONE browser, spread over $MINUTES min (about $PER_MINUTE a minute)"
  if [ "$PER_MINUTE" -gt "$FLOOD_LIMIT" ]; then
    echo "  ! over $FLOOD_LIMIT a minute from one browser: the alarm one-visitor-flooding will probably ring"
  fi
else
  echo "  = $TOTAL requests as ONE browser, as fast as it can (one at a time)"
  if [ "$TOTAL" -gt "$FLOOD_LIMIT" ]; then
    echo "  ! that may go over $FLOOD_LIMIT a minute from one browser: one-visitor-flooding may ring"
  fi
fi
echo

# ── 4. Send them ──────────────────────────────────────────────────────────────────────────────────────────────

ask() {   # curl options + address → "<code> <which server>" (000 = no answer at all)
  curl -s -o /dev/null -b "$COOKIES" -c "$COOKIES" --max-time 60 \
    -w '%{http_code} %header{x-served-by}' "$@" < /dev/null || true
}

send_one() {   # kind [email file] → one line in ANSWERS
  local kind="$1" email="${2:-}" answer=""
  case "$kind" in
    page)    answer="$(ask "$SITE/")" ;;
    scan)    answer="$(ask -H "X-File-Name: $(basename "$email")" --data-binary @"$email" "$SITE/api/parse")" ;;
    missing) answer="$(ask "$SITE/no-such-page")" ;;
    empty)   answer="$(ask --data-binary "" "$SITE/api/parse")" ;;
  esac
  echo "$kind $answer" >> "$ANSWERS"
}

print_answers() {
  echo
  echo "Answers (how many · what · code · which server):"
  awk '{ printf "%-8s %s  %s\n", $1, $2, ($3 == "" ? "(no server)" : $3) }' "$ANSWERS" \
    | sort | uniq -c | sort -k2,2 -k1,1rn
}

stopped() {
  echo
  echo "Stopped - $(wc -l < "$ANSWERS" | tr -d ' ') of $TOTAL were sent."
  print_answers
  exit 130
}
trap stopped INT

TOTAL_SECONDS=$((MINUTES * 60))
PROGRESS_EVERY=$(( (TOTAL + 9) / 10 ))   # a progress line every 10%
STARTED=$SECONDS
sent=0
while read -r kind email; do
  if [ "$TOTAL_SECONDS" -gt 0 ]; then   # spread evenly: request number N goes out at N × (the time / the total)
    wait_seconds=$(( STARTED + sent * TOTAL_SECONDS / TOTAL - SECONDS ))
    if [ "$wait_seconds" -gt 0 ]; then sleep "$wait_seconds"; fi
  fi
  send_one "$kind" "$email"
  sent=$((sent + 1))
  if [ $((sent % PROGRESS_EVERY)) -eq 0 ] || [ "$sent" -eq "$TOTAL" ]; then
    echo "$(date +%H:%M:%S)  $sent / $TOTAL sent  ($(format_time $((SECONDS - STARTED))))"
  fi
done < "$PLAN"

# ── 5. The result ─────────────────────────────────────────────────────────────────────────────────────────────

TOOK=$((SECONDS - STARTED))
print_answers
echo
echo "Done: $TOTAL sent in $(format_time "$TOOK")."
if [ "$TOTAL_SECONDS" -gt 0 ] && [ "$TOOK" -gt $((TOTAL_SECONDS + 30)) ]; then
  echo "Slower than the $MINUTES min asked: one browser, one request at a time, can't go faster (more: load-test.sh)."
fi
if [ "$SCANS" -gt 0 ]; then
  echo "The $SCANS scans are saved in this browser's History (the 60-day cleanup removes them)."
fi
if is_aws_site "$SITE"; then
  echo "The graphs show it after 1-2 minutes: cd terraform && terraform output dashboard"
fi

NO_ANSWER="$(awk '$2 == "000"' "$ANSWERS" | wc -l | tr -d ' ')"
if [ "$NO_ANSWER" -gt 0 ]; then
  echo "✗ $NO_ANSWER got no answer at all (000): the site is down, or too slow (over 60 s)."
  exit 1
fi
