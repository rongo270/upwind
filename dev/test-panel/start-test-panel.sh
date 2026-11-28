#!/bin/bash
# start-test-panel.sh - opens the TEST PANEL: a page on this Mac with one button per AWS test tool.
#   1. starts the panel's small server (panel_server.py, built-in Python only) - unless it already runs
#   2. opens http://localhost:8002
# "Test Panel.app" (in job/) runs this file when you double-click it.
# The server keeps running in the background; its own lines go to dev/test-panel/panel.log.
# Stop it:  pkill -f panel_server.py   (a test still running is stopped with it)
#
# Called by:  Test Panel.app
# Uses:       panel_server.py

cd "$(dirname "$0")" || exit 1
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"   # python3, aws, terraform, jq (an app starts without them)
URL="http://localhost:8002"

# Already running → nothing to start (a test may be running in it - the page shows it again).
if ! curl -sf -o /dev/null "$URL/api/output"; then
  nohup python3 panel_server.py > panel.log 2>&1 &
  for _ in $(seq 1 30); do   # wait up to ~10 seconds for it to answer
    curl -sf -o /dev/null "$URL/api/output" && break
    sleep 0.3
  done
fi

open "$URL"
