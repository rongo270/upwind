# checklist-lines.sh - prints a checklist's lines and its result at the end.
# Read in (source) by the checking tools - not run by itself.
#
#   passed "text"        ✓ green
#   failed "text"        ✗ red - counted
#   warned "text"        ! yellow - worth a look, not counted as a failure
#   detail "text"        a grey line under the one above (which servers, which alarms …)
#   checklist_result     "All passed." or "N failed." - exit code 0 / 1
#
# Called by:  check-site.sh, check-destroyed.sh
# Uses:       nothing

FAILED_COUNT=0
if [ -t 1 ]; then   # colours only on a real terminal (not when the output goes into a file)
  GREEN=$'\033[32m'; RED=$'\033[31m'; YELLOW=$'\033[33m'; GREY=$'\033[90m'; BOLD=$'\033[1m'; PLAIN=$'\033[0m'
else
  GREEN=""; RED=""; YELLOW=""; GREY=""; BOLD=""; PLAIN=""
fi

heading() { echo; echo "${BOLD}$1${PLAIN}"; }
passed()  { echo "  ${GREEN}✓${PLAIN} $1"; }
failed()  { echo "  ${RED}✗${PLAIN} $1"; FAILED_COUNT=$((FAILED_COUNT + 1)); }
warned()  { echo "  ${YELLOW}!${PLAIN} $1"; }
detail()  { echo "      ${GREY}$1${PLAIN}"; }

checklist_result() {
  echo
  if [ "$FAILED_COUNT" -eq 0 ]; then
    echo "${GREEN}${BOLD}All passed.${PLAIN}"
    return 0
  fi
  echo "${RED}${BOLD}$FAILED_COUNT failed.${PLAIN}"
  return 1
}
