#!/bin/bash
# Opens Mail Detector in the browser.
#   1. makes sure the backend's Python packages are installed (dev/setup-backend.sh)
#   2. (re)starts the backend from THIS folder — it serves the page and the API
#   3. opens http://localhost:8000
# "Mail Detector.app" runs this file when you double-click it.
# The server's log is written to backend/server.log.

cd "$(dirname "$0")/.." || exit 1
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
URL="http://localhost:8000"

./dev/setup-backend.sh || exit 1

# Stop an old server (it may be running old code, or from an old folder location).
pkill -f "uvicorn main:app"
pkill -f serve-frontend.py   # the server we used before the backend existed
sleep 0.5

cd backend || exit 1
nohup .venv/bin/uvicorn main:app --host 127.0.0.1 --port 8000 > server.log 2>&1 &

# Wait up to ~10 seconds for the server to answer.
for _ in $(seq 1 30); do
  curl -sf -o /dev/null "$URL/api/health" && break
  sleep 0.3
done

open "$URL"
