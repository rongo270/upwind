#!/bin/bash
# Checks ONE email from the terminal and prints the summary (backend/check_email.py):
#   ./dev/check-email.sh path/to/email.eml
#   ./dev/check-email.sh path/to/email.eml --language he
#   ./dev/check-email.sh path/to/email.eml --json
# The exit code is the level: 0 Low · 1 Medium · 2 High · 3 Very High · 4 couldn't read the file.
# Installs the backend's packages the first time (setup-backend.sh).

project="$(cd "$(dirname "$0")/.." && pwd)"
if [ -e "$1" ]; then
  file="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"   # the file's full path, before moving into backend/
else
  file="$1"
fi
shift
"$project/dev/setup-backend.sh" > /dev/null || exit 4
cd "$project/backend" && exec .venv/bin/python check_email.py "$file" "$@"
