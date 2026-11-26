#!/bin/bash
# Prepares the backend's Python packages in backend/.venv - only does work when needed:
# the first time, and again whenever requirements*.txt change.

cd "$(dirname "$0")/../backend" || exit 1
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"

if [ ! -x .venv/bin/python ]; then
  echo "Creating backend/.venv …"
  python3 -m venv .venv || exit 1
fi

WANTED="$(cat requirements.txt requirements-dev.txt)"
INSTALLED="$(cat .venv/installed-requirements.txt 2>/dev/null)"
if [ "$WANTED" != "$INSTALLED" ]; then
  echo "Installing Python packages …"
  .venv/bin/pip install -q -r requirements.txt -r requirements-dev.txt || exit 1
  echo "$WANTED" > .venv/installed-requirements.txt
fi
