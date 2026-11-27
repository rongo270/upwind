#!/bin/bash
# break-it.sh - breaks ONE thing on our AWS site ON PURPOSE, so you can watch the monitoring catch it
# (for the demo, and to prove each alarm really rings). Every break ENDS BY ITSELF - nothing to undo.
#
#   ./dev/break-it.sh stop-app        stops the app on ONE server. The site keeps working on the other one;
#                                     server-unhealthy rings (~2 min); AWS replaces the server by itself (~5-10 min)
#   ./dev/break-it.sh flood           ONE browser asks for our page ~15 times a second for 5 minutes (a script,
#                                     not a person) → one-visitor-flooding rings (~3-4 min); the dashboard's
#                                     "busiest browsers" box shows it on top
#   ./dev/break-it.sh bad-requests    11 minutes of a "robot" asking for pages that don't exist (404) and sending
#                                     empty emails → many-4xx and scans-failing ring (~10 min)
#   ./dev/break-it.sh busy-cpu        ONE server's CPU at 100% for 13 minutes, at the lowest priority (the site
#                                     stays fast) → servers-cpu-high rings (~11 min). About 2 cents of extra CPU.
#
# It says what will happen and waits for Enter. Then, every 30 seconds, it prints what the monitoring sees
# (the alarm, the site's answer, the servers). Ctrl+C stops the watching (and a flood / the bad requests);
# stop-app and busy-cpu end by themselves on the server anyway.
# Only our own site: the address `terraform apply` printed. Reaches the servers through Session Manager (no SSH).
#
# Uses: our-aws-site.sh

set -uo pipefail
DEV="$(cd "$(dirname "$0")" && pwd)"
source "$DEV/our-aws-site.sh"

BREAK="${1:-}"
case "$BREAK" in
  stop-app | flood | bad-requests | busy-cpu) ;;
  *) echo "Which break? One of:"; grep -E '^#   \./dev/break-it\.sh|^#      ' "$0" | sed 's/^#//'; exit 1 ;;
esac
SITE="$(find_our_website "${2:-}")" || exit 1
is_aws_site "$SITE" || { echo "break-it.sh works only on our AWS site."; exit 1; }
require_aws_login

FLOOD_SECONDS=300        # 5 minutes: the alarm needs 2 minutes in a row over 300 a minute, + CloudWatch's delay
BAD_REQUESTS_SECONDS=660 # 11 minutes: many-4xx needs two 5-minute windows in a row with 100+
BUSY_CPU_SECONDS=780     # 13 minutes: servers-cpu-high needs 10 minutes in a row over 80%
ROBOT_PATHS=(/.env /wp-login.php /admin /phpmyadmin/ /.git/config /backup.zip /config.json /xmlrpc.php /server-status)

WORK="$(mktemp -d)"      # the throwaway browser's cookie + the answers
trap 'rm -rf "$WORK"' EXIT
trap 'echo; echo "Stopped."; kill $(jobs -p) 2>/dev/null; exit 130' INT TERM
if [ -t 1 ]; then RED=$'\033[31m'; GREEN=$'\033[32m'; PLAIN=$'\033[0m'; else RED=""; GREEN=""; PLAIN=""; fi

LIST_ARN="$(aws elbv2 describe-target-groups --names "$PROJECT-servers" \
  --query 'TargetGroups[0].TargetGroupArn' --output text 2>/dev/null)"


# ── What the monitoring sees ──────────────────────────────────────────────────────────────────────────────

clock() { date +%H:%M:%S; }

alarm_state() {   # "server-unhealthy: RINGING" / ": ok" / ": waiting for numbers"
  local state
  state="$(aws cloudwatch describe-alarms --alarm-names "$PROJECT-$1" \
    --query 'MetricAlarms[0].StateValue' --output text 2>/dev/null)"
  case "$state" in
    ALARM) echo "${RED}$1: RINGING${PLAIN}" ;;
    OK)    echo "${GREEN}$1: ok${PLAIN}" ;;
    *)     echo "$1: waiting for numbers" ;;
  esac
}

site_answer() {   # "200 from i-0abc in 0.09 s"
  curl -s -o /dev/null --max-time 10 -w '%{http_code} from %header{x-served-by} in %{time_total} s' "$SITE/" \
    || echo "NO ANSWER"
}

servers_on_list() {   # "i-0abc healthy, i-0def unhealthy" - the load balancer's list
  aws elbv2 describe-target-health --target-group-arn "$LIST_ARN" \
    --query "TargetHealthDescriptions[].join(' ', [Target.Id, TargetHealth.State])" --output text 2>/dev/null \
    | tr '\t' '\n' | paste -s -d ',' - | sed 's/,/, /g'
}

healthy_count() {
  aws elbv2 describe-target-health --target-group-arn "$LIST_ARN" \
    --query "length(TargetHealthDescriptions[?TargetHealth.State=='healthy'])" --output text 2>/dev/null
}

pick_one_healthy_server() {
  aws elbv2 describe-target-health --target-group-arn "$LIST_ARN" \
    --query "TargetHealthDescriptions[?TargetHealth.State=='healthy'].Target.Id | [0]" --output text 2>/dev/null
}

busiest_server_cpu() {   # the CloudWatch agent's number, the busiest server, the last minute
  local value
  value="$(aws cloudwatch get-metric-statistics --namespace MailDetector --metric-name cpu_usage_active \
    --start-time "$(date -u -v-5M +%Y-%m-%dT%H:%M:%SZ)" --end-time "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
    --period 60 --statistics Maximum --query 'sort_by(Datapoints, &Timestamp)[-1].Maximum' --output text 2>/dev/null)"
  case "$value" in
    "" | None) echo "?" ;;
    *) printf '%.0f%%' "$value" ;;
  esac
}

count_answers() {   # every answer the throwaway browser got: "412 × 200"
  cat "$WORK"/answers.* 2>/dev/null | sort | uniq -c | awk '{printf "%s%s × %s", sep, $1, $2; sep=", "}'
}


# ── Doing things ──────────────────────────────────────────────────────────────────────────────────────────

confirm() {
  echo
  read -r -p "Press Enter to start (Ctrl+C to cancel) " _
  echo
}

run_on_server() {   # a shell command on one server, through Session Manager → the command's ID
  aws ssm send-command --instance-ids "$1" --document-name AWS-RunShellScript --comment "break-it.sh: $BREAK" \
    --parameters "$(jq -n --arg command "$2" '{commands: [$command]}')" \
    --query 'Command.CommandId' --output text
}

get_browser_cookie() {   # the app gives every browser an ID cookie - from now on we're ONE browser
  curl -s -o /dev/null --max-time 10 -c "$WORK/cookie" "$SITE/"
}


# ── The breaks ────────────────────────────────────────────────────────────────────────────────────────────

stop_app_on_one_server() {
  local server
  server="$(pick_one_healthy_server)"
  if [ -z "$server" ] || [ "$server" = "None" ]; then echo "No healthy server to stop."; exit 1; fi
  echo "Will stop the app on server $server (docker stop mail-detector - the box stays stopped)."
  echo "Expect: the site keeps answering from the other server; the load balancer takes $server off its list"
  echo "(2 failed health checks, ~30 s); server-unhealthy rings (~2 min); AWS replaces $server with a new"
  echo "server by itself (~5-10 min) - back to 2 healthy."
  confirm

  local command_id
  command_id="$(run_on_server "$server" "docker stop mail-detector")" || exit 1
  if aws ssm wait command-executed --command-id "$command_id" --instance-id "$server" 2>/dev/null; then
    echo "$(clock)  the app on $server is stopped."
  else
    echo "$(clock)  the stop command didn't finish OK - look: Systems Manager → Run Command → $command_id"
  fi

  local started
  started="$(date +%s)"
  while [ $(( $(date +%s) - started )) -lt 900 ]; do
    sleep 30
    echo "$(clock)  site: $(site_answer)  |  list: $(servers_on_list)  |  $(alarm_state server-unhealthy)"
    if [ "$(healthy_count)" -ge 2 ] && ! servers_on_list | grep -q "$server"; then
      echo
      echo "AWS replaced $server by itself - 2 healthy servers again. server-unhealthy turns green within minutes."
      return
    fi
  done
  echo "15 minutes and not replaced yet - look: EC2 → Auto Scaling groups → $PROJECT-servers → Activity."
}

flood_from_one_browser() {
  echo "ONE browser (one cookie) will ask for our page as fast as 3 loops can, for $((FLOOD_SECONDS / 60)) minutes"
  echo "(about 15 a second - 900 a minute). The alarm rings above 300 a minute, 2 minutes in a row."
  echo "Expect: one-visitor-flooding rings (~3-4 min); the dashboard's 'busiest browsers' box shows this browser on top."
  echo "Then Logs Insights → mail-detector/6 busiest browsers and addresses shows its address."
  confirm

  get_browser_cookie
  local started end
  started="$(date +%s)"
  end=$(( started + FLOOD_SECONDS ))
  for loop in 1 2 3; do
    ( while [ "$(date +%s)" -lt "$end" ]; do
        curl -s -o /dev/null -b "$WORK/cookie" --max-time 10 -w '%{http_code}\n' "$SITE/" >> "$WORK/answers.$loop"
      done ) &
  done
  while [ "$(date +%s)" -lt "$end" ]; do
    sleep 30
    echo "$(clock)  sent: $(count_answers)  |  $(alarm_state one-visitor-flooding)"
  done
  wait
  local seconds=$(( $(date +%s) - started ))
  local total
  total="$(cat "$WORK"/answers.* | grep -c .)"
  echo
  echo "Flood over: $total requests in $seconds s (about $(( total * 60 / seconds )) a minute)."
  watch_alarms_after 240 one-visitor-flooding
}

send_bad_requests() {
  echo "For $((BAD_REQUESTS_SECONDS / 60)) minutes, a 'robot': every 2 s a page that doesn't exist (/.env, /wp-login.php …"
  echo "→ 404), every 6 s an empty email (→ 422, scanFailed). That's 40 'visitor's mistakes' a minute."
  echo "Expect: many-4xx rings (100+ in 5 minutes, twice in a row, ~10 min); scans-failing rings (over 30% of the"
  echo "scans failed in 10 minutes - here 100%, ~10 min)."
  confirm

  get_browser_cookie
  local end=$(( $(date +%s) + BAD_REQUESTS_SECONDS ))
  ( while [ "$(date +%s)" -lt "$end" ]; do
      for path in "${ROBOT_PATHS[@]}"; do
        curl -s -o /dev/null -b "$WORK/cookie" --max-time 10 -w '%{http_code}\n' "$SITE$path" >> "$WORK/answers.pages"
        sleep 2
      done
    done ) &
  ( while [ "$(date +%s)" -lt "$end" ]; do
      curl -s -o /dev/null -b "$WORK/cookie" --max-time 10 -w '%{http_code}\n' --data-binary "" "$SITE/api/parse" \
        >> "$WORK/answers.emails"
      sleep 6
    done ) &
  while [ "$(date +%s)" -lt "$end" ]; do
    sleep 60
    echo "$(clock)  sent: $(count_answers)  |  $(alarm_state many-4xx)  |  $(alarm_state scans-failing)"
  done
  wait
  echo
  echo "Bad requests over: $(count_answers)."
  watch_alarms_after 300 many-4xx scans-failing
}

make_one_server_busy() {
  local server
  server="$(pick_one_healthy_server)"
  if [ -z "$server" ] || [ "$server" = "None" ]; then echo "No healthy server to use."; exit 1; fi
  echo "Server $server: every CPU at 100% for $((BUSY_CPU_SECONDS / 60)) minutes ('yes' at the lowest priority -"
  echo "the app still goes first, so the site stays fast). It stops by itself."
  echo "Expect: the CPU graph jumps within ~2 minutes; servers-cpu-high rings after 10 minutes in a row over 80%"
  echo "(~11-12 min); maybe cpu-extra-cost too (t4g 'unlimited' borrows CPU - about 2 cents)."
  confirm

  local command_id
  command_id="$(run_on_server "$server" \
    "for cpu in \$(seq \$(nproc)); do nice -n 19 timeout $BUSY_CPU_SECONDS yes > /dev/null & done; wait")" || exit 1
  sleep 5
  echo "$(clock)  on $server: $(aws ssm get-command-invocation --command-id "$command_id" --instance-id "$server" \
    --query 'Status' --output text 2>/dev/null) (InProgress = busy)"

  local started
  started="$(date +%s)"
  while [ $(( $(date +%s) - started )) -lt $(( BUSY_CPU_SECONDS + 120 )) ]; do
    sleep 30
    echo "$(clock)  CPU (busiest server): $(busiest_server_cpu)  |  site: $(site_answer)  |  $(alarm_state servers-cpu-high)"
  done
}

watch_alarms_after() {   # CloudWatch counts a few minutes late - keep watching until every alarm rings
  local seconds="$1"; shift
  local until=$(( $(date +%s) + seconds ))
  echo "Watching for up to $((seconds / 60)) more minutes (CloudWatch counts a few minutes late) ..."
  while [ "$(date +%s)" -lt "$until" ]; do
    local line="" all_ringing=yes alarm state
    for alarm in "$@"; do
      state="$(alarm_state "$alarm")"
      line="${line:+$line  |  }$state"
      case "$state" in *RINGING*) ;; *) all_ringing=no ;; esac
    done
    echo "$(clock)  $line"
    if [ "$all_ringing" = yes ]; then return; fi
    sleep 30
  done
}


case "$BREAK" in
  stop-app)     stop_app_on_one_server ;;
  flood)        flood_from_one_browser ;;
  bad-requests) send_bad_requests ;;
  busy-cpu)     make_one_server_busy ;;
esac
