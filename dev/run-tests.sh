#!/bin/bash
# Runs all the backend tests (backend/tests/).  Usage:  ./dev/run-tests.sh
# Add -v to see every test's name:                   ./dev/run-tests.sh -v

cd "$(dirname "$0")/.." || exit 1
./dev/setup-backend.sh || exit 1
cd backend && .venv/bin/python -m pytest -p no:warnings "$@"
