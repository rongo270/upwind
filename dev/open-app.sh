#!/bin/bash
# Opens the Mail Detector page in the browser.
# Always (re)starts the local server (dev/serve-frontend.py) from THIS folder first,
# so it still works after the project folder is moved.
# "Mail Detector.app" runs this file when you double-click it.

cd "$(dirname "$0")/.." || exit 1
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
URL="http://localhost:8000"

# Stop an old server (it may be serving an old copy or an old folder location).
pkill -f serve-frontend.py
sleep 0.3

nohup python3 dev/serve-frontend.py > /dev/null 2>&1 &

# Wait up to ~3 seconds for the server to be ready.
for _ in 1 2 3 4 5 6 7 8 9 10; do
  curl -s -o /dev/null "$URL" && break
  sleep 0.3
done

open "$URL"
