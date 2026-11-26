#!/bin/bash
# send-traffic.sh - sends real visits to OUR website on AWS, so the dashboard's graphs move (test + demo).
# Only point it at our own site.
#
#   ./dev/send-traffic.sh "$(cd terraform && terraform output -raw website)"        3 rounds
#   ./dev/send-traffic.sh http://mail-detector-123.eu-north-1.elb.amazonaws.com 10    10 rounds
#
# Each round, like one browser: the page → the 22 sample emails scanned (each one saved to this "browser's"
# History) → the History list → 2 bad requests ON PURPOSE (an empty email → 422, a missing page → 404),
# so the dashboard shows 2xx AND 4xx. At the end: how many answers of each code, from which server.
# The graphs show it after 1-2 minutes.
#
# Uses: backend/tests/sample_emails/ (all fake)

set -euo pipefail

SITE="${1:?Give the website address, e.g. http://mail-detector-123.eu-north-1.elb.amazonaws.com}"
SITE="${SITE%/}"
ROUNDS="${2:-3}"
SAMPLES="$(cd "$(dirname "$0")/../backend/tests/sample_emails" && pwd)"
COOKIES="$(mktemp)"
ANSWERS="$(mktemp)"
trap 'rm -f "$COOKIES" "$ANSWERS"' EXIT

# One visit → one line in ANSWERS: "<answer code> <which server answered>" (000 = no answer at all).
visit() {
  curl -s -o /dev/null -b "$COOKIES" -c "$COOKIES" --max-time 60 \
    -w '%{http_code} %header{x-served-by}\n' "$@" >> "$ANSWERS" || true
}

for round in $(seq 1 "$ROUNDS"); do
  echo "Round $round of $ROUNDS"
  visit "$SITE/"
  for email in "$SAMPLES"/*; do
    visit -H "X-File-Name: $(basename "$email")" --data-binary @"$email" "$SITE/api/parse"
  done
  visit "$SITE/api/history"
  visit --data-binary "" "$SITE/api/parse"   # an empty email → 422, on purpose
  visit "$SITE/no-such-page"                 # a missing page → 404, on purpose
done

echo
echo "Answers (how many · code · server):"
sort "$ANSWERS" | uniq -c | sort -rn
echo
echo "Now open the dashboard: cd terraform && terraform output dashboard"
