#!/bin/bash
# Makes sure the PostgreSQL database runs on Ron's Mac — the same engine AWS RDS runs later.
#   1. starts PostgreSQL 16 (Homebrew) if it isn't running — it then keeps running in the background
#   2. creates the two databases if they are missing:
#        mail_detector       — the real History (saved emails + activity log)
#        mail_detector_test  — only for the tests, so they never touch the real History
# The tables themselves are made by the server when it starts (backend/database/tables.sql).
# Called by: dev/open-app.sh, dev/run-tests.sh
# Stop PostgreSQL:  brew services stop postgresql@16

export PATH="/opt/homebrew/opt/postgresql@16/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"

if ! pg_isready -q -h localhost; then
  echo "Starting PostgreSQL …"
  brew services start postgresql@16 >/dev/null || exit 1
  for _ in $(seq 1 30); do
    pg_isready -q -h localhost && break
    sleep 0.3
  done
  pg_isready -q -h localhost || { echo "PostgreSQL didn't start — see: brew services info postgresql@16"; exit 1; }
fi

for name in mail_detector mail_detector_test; do
  if ! psql -h localhost -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname = '$name'" | grep -q 1; then
    echo "Creating the database $name …"
    createdb -h localhost "$name" || exit 1
  fi
done
