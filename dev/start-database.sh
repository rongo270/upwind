#!/bin/bash
# Makes sure the PostgreSQL database runs on Ron's Mac — the same engine AWS RDS runs later.
#   1. starts PostgreSQL 16 (Homebrew) if it isn't running — it then keeps running in the background
#   2. creates the two databases if they are missing:
#        mail_detector       — the real History (saved emails + activity log)
#        mail_detector_test  — only for the tests, so they never touch the real History
#   3. sets both up, like an AWS server does at start (backend/database/setup_database.py):
#        the 2 tables + the app's LIMITED user mail_detector_app (only read / add / delete rows)
#      The app then connects as mail_detector_app — the same as on AWS.
# Called by: dev/open-app.sh, dev/run-tests.sh (both run dev/setup-backend.sh first — the setup needs backend/.venv)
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

cd "$(dirname "$0")/../backend" || exit 1
for name in mail_detector mail_detector_test; do
  SETUP_DATABASE_URL="postgresql://localhost:5432/$name" .venv/bin/python -m database.setup_database >/dev/null || exit 1
done
