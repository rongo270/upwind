#!/bin/bash
# check-site.sh - AFTER `terraform apply`: does everything REALLY work? A green / red checklist in about a
# minute, from the terminal - the same questions the dashboard answers.
#
#   ./dev/check-site.sh                          our AWS site (the address `terraform apply` printed)
#   ./dev/check-site.sh http://localhost:8000    the app on this Mac (the AWS parts are skipped)
#
#   1. The site       with https on (terraform/setup.tf): https (the lock - CloudFront), http:// is sent on to
#                     https://, the load balancer's own address is closed to everyone else (https off: one
#                     yellow line); it answers, the page opens, BOTH servers answer (the load balancer takes
#                     turns - the X-Served-By header says which server answered)
#   2. The servers    both "healthy" on the load balancer's list, 2 of 2 running in the server group
#   3. A scan         a fake phishing sample → High / Very High; the list of known bad sites is inside the box
#   4. The database   the scan was saved, and History shows it
#   5. The logs       the visits and the scan reached CloudWatch, from both servers
#   6. The alarms     how many are OK / ringing / still waiting for their first numbers
#   7. The dashboard  it exists (+ its link)
# Changes nothing: the test scan goes into the History of a new, throwaway "browser" and is deleted at the end.
# Exit code: 0 = all passed, 1 = something failed.
#
# Uses: our-aws-site.sh, checklist-lines.sh, backend/tests/sample_emails/01-simple-phishing.eml (fake)

set -uo pipefail
DEV="$(cd "$(dirname "$0")" && pwd)"
source "$DEV/our-aws-site.sh"
source "$DEV/checklist-lines.sh"

SITE="$(find_our_website "${1:-}")" || exit 1
SAMPLE="$DEV/../backend/tests/sample_emails/01-simple-phishing.eml"
WORK="$(mktemp -d)"   # the cookie + the answers, deleted at the end
trap 'rm -rf "$WORK"' EXIT
STARTED_MS=$(( ($(date +%s) - 5) * 1000 ))   # the log search (step 5) looks from here on
if is_aws_site "$SITE"; then require_aws_login; fi
echo "Checking $SITE"


heading "1. The site"

if is_aws_site "$SITE" && [ "${SITE#http://}" != "$SITE" ]; then
  warned "plain http - https (CloudFront) is switched off (terraform/setup.tf: https_through_cloudfront)"
elif is_aws_site "$SITE"; then
  # The https door (terraform/https.tf): the lock, http:// → https://, and nobody gets past CloudFront.
  passed "https - the address has the lock (CloudFront)"
  redirect="$(curl -s -o /dev/null --max-time 10 -w '%{http_code} %{redirect_url}' "http://${SITE#https://}/")"
  if [ "${redirect%% *}" = 301 ] && [ "${redirect#* }" = "$SITE/" ]; then
    passed "http:// is sent on to https://"
  else
    failed "http:// isn't sent on to https:// (answer: $redirect)"
  fi
  door="$(our_load_balancer)"
  if [ -z "$door" ]; then
    warned "the load balancer's own address wasn't found (terraform output load_balancer) - not tried"
  else
    direct="$(curl -s -o /dev/null --max-time 5 -w '%{http_code}' "$door/api/health")"
    if [ "$direct" = 000 ] || [ "$direct" = 403 ]; then
      passed "the load balancer is closed to everyone but our CloudFront"
    else
      failed "the load balancer answers a direct visit ($direct) - its guard or the door key isn't working"
    fi
    if [ "$direct" = 000 ]; then detail "$door - a direct visit gets no answer"; else detail "$door - a direct visit: $direct"; fi
  fi
fi

if [ "$(curl -s --max-time 10 "$SITE/api/health" | jq -r '.status' 2>/dev/null)" = "ok" ]; then
  passed "it answers (/api/health says ok)"
else
  failed "no answer from /api/health"
fi

# 12 visits to the page: each one says which server answered (X-Served-By).
pages_ok=0
for visit in 1 2 3 4 5 6 7 8 9 10 11 12; do
  answer="$(curl -s -o "$WORK/page" --max-time 10 -w '%{http_code} %header{x-served-by}' "$SITE/")"
  if [ "${answer%% *}" = 200 ] && grep -q "Mail Detector" "$WORK/page"; then
    pages_ok=$((pages_ok + 1))
    echo "${answer#* }" >> "$WORK/servers"
  fi
done
servers="$(sort -u "$WORK/servers" 2>/dev/null | tr '\n' ' ')"
server_count="$(sort -u "$WORK/servers" 2>/dev/null | grep -c .)"
if [ "$pages_ok" -eq 12 ]; then passed "the page opens (12 of 12 visits)"; else failed "the page opened in only $pages_ok of 12 visits"; fi
if is_aws_site "$SITE"; then
  if [ "$server_count" -ge 2 ]; then passed "BOTH servers answer - the load balancer takes turns"
  else failed "only $server_count server answered (expected 2)"; fi
  detail "X-Served-By: $servers"
else
  passed "the server answers ($servers)"
fi


heading "2. The servers"

if is_aws_site "$SITE"; then
  list_arn="$(aws elbv2 describe-target-groups --names "$PROJECT-servers" \
    --query 'TargetGroups[0].TargetGroupArn' --output text 2>/dev/null)"
  on_list="$(aws elbv2 describe-target-health --target-group-arn "$list_arn" \
    --query 'TargetHealthDescriptions[].[Target.Id,TargetHealth.State]' --output text 2>/dev/null)"
  healthy="$(echo "$on_list" | awk '$2 == "healthy"' | grep -c .)"
  if [ "$healthy" -ge 2 ]; then passed "$healthy healthy on the load balancer's list"
  else failed "$healthy healthy on the load balancer's list (expected 2)"; fi
  echo "$on_list" | while read -r server state; do [ -n "$server" ] && detail "$server  $state"; done

  in_group="$(aws autoscaling describe-auto-scaling-groups --auto-scaling-group-names "$PROJECT-servers" \
    --query 'AutoScalingGroups[0].Instances[].[InstanceId,AvailabilityZone,LifecycleState]' --output text 2>/dev/null)"
  running="$(echo "$in_group" | awk '$3 == "InService"' | grep -c .)"
  zones="$(echo "$in_group" | awk '$3 == "InService" {print $2}' | sort -u | tr '\n' ' ')"
  if [ "$running" -ge 2 ]; then passed "$running of 2 running in the server group, in zones: $zones"
  else failed "$running of 2 running in the server group"; fi
else
  detail "(skipped - not on AWS)"
fi


heading "3. A scan"

scan_code="$(curl -s -o "$WORK/scan" --max-time 60 -b "$WORK/cookie" -c "$WORK/cookie" \
  -H "X-File-Name: 01-simple-phishing.eml" --data-binary @"$SAMPLE" -w '%{http_code}' "$SITE/api/parse")"
level="$(jq -r '.verdict.level // empty' "$WORK/scan" 2>/dev/null)"
score="$(jq -r '.verdict.score // empty' "$WORK/scan" 2>/dev/null)"
saved_id="$(jq -r '.savedId // empty' "$WORK/scan" 2>/dev/null)"
case "$level" in
  high | veryHigh) passed "a fake phishing email → $level ($score/100)" ;;
  "")              failed "the scan failed (answer $scan_code)" ;;
  *)               failed "a fake phishing email → only $level ($score/100) - expected high or veryHigh" ;;
esac
if [ -n "$level" ]; then
  if [ "$(jq -r '[.verdict.notChecked[]?.code] | index("badListMissing") == null' "$WORK/scan")" = "true" ]; then
    passed "the list of known bad sites is loaded (on AWS: it's inside the box)"
  else
    failed "the list of known bad sites is MISSING (the scan says \"not checked\")"
  fi
fi


heading "4. The database"

if [ -n "$saved_id" ]; then
  passed "the scan was saved (History)"
  history_code="$(curl -s -o "$WORK/history" --max-time 15 -b "$WORK/cookie" -w '%{http_code}' "$SITE/api/history")"
  if [ "$(jq -r --arg id "$saved_id" '[.emails[]?.id] | index($id) != null' "$WORK/history" 2>/dev/null)" = "true" ]; then
    passed "History shows it (read back from the database)"
  else
    failed "History doesn't show it (answer $history_code)"
  fi
  curl -s -o /dev/null --max-time 15 -b "$WORK/cookie" -X DELETE "$SITE/api/history"
  detail "(the test scan was deleted again)"
elif [ -n "$level" ]; then
  failed "the scan was NOT saved - the database can't be reached (the scan itself still worked)"
else
  failed "nothing to check - the scan failed"
fi


heading "5. The logs"

if is_aws_site "$SITE"; then
  # The app's log book: one stream per server, named by its ID. Lines arrive a few seconds late.
  for attempt in 1 2 3 4 5 6 7 8; do
    log_servers="$(aws logs filter-log-events --log-group-name "/$PROJECT/app" --start-time "$STARTED_MS" \
      --filter-pattern '{ $.message = "request" }' --query 'events[].logStreamName' --output text 2>/dev/null \
      | tr '\t' '\n' | grep -v -e '^$' -e '^None$' | sort -u)"
    scan_lines="$(aws logs filter-log-events --log-group-name "/$PROJECT/app" --start-time "$STARTED_MS" \
      --filter-pattern '{ $.action = "scanFinished" }' --query 'events[].eventId' --output text 2>/dev/null \
      | tr '\t' '\n' | grep -v -e '^$' -e '^None$' | grep -c .)"
    if [ "$(echo "$log_servers" | grep -c .)" -ge 2 ] && [ "$scan_lines" -ge 1 ]; then break; fi
    [ "$attempt" -eq 1 ] && detail "(waiting for the lines to arrive - up to a minute)"
    sleep 8
  done
  log_server_count="$(echo "$log_servers" | grep -c .)"
  if [ "$log_server_count" -ge 2 ]; then passed "the visits reached CloudWatch from both servers (/$PROJECT/app)"
  else failed "visit lines from $log_server_count server(s) in /$PROJECT/app (expected 2)"; fi
  [ -n "$log_servers" ] && detail "streams: $(echo "$log_servers" | tr '\n' ' ')"
  if [ "$scan_lines" -ge 1 ]; then passed "the scan's line is there (scanFinished)"
  else failed "the scan's line (scanFinished) didn't arrive"; fi
else
  detail "(skipped - on this Mac the log is backend/server.log)"
fi


heading "6. The alarms"

if is_aws_site "$SITE"; then
  alarms="$(aws cloudwatch describe-alarms --alarm-name-prefix "$PROJECT-" \
    --query 'MetricAlarms[].[AlarmName,StateValue]' --output text 2>/dev/null)"
  total="$(echo "$alarms" | grep -c .)"
  ok_count="$(echo "$alarms" | awk '$2 == "OK"' | grep -c .)"
  ringing="$(echo "$alarms" | awk '$2 == "ALARM" {print $1}')"
  waiting="$(echo "$alarms" | awk '$2 == "INSUFFICIENT_DATA" {print $1}')"
  if [ "$total" -eq 0 ]; then
    failed "no alarms found"
  else
    if [ -z "$ringing" ]; then passed "$ok_count of $total OK, none ringing"
    else failed "$(echo "$ringing" | grep -c .) of $total ringing:"
      echo "$ringing" | while read -r name; do detail "${name#$PROJECT-}"; done
    fi
    if [ -n "$waiting" ]; then
      warned "$(echo "$waiting" | grep -c .) still waiting for their first numbers (normal in the first ~15 minutes):"
      detail "$(echo "$waiting" | sed "s/^$PROJECT-//" | tr '\n' ' ')"
    fi
  fi
else
  detail "(skipped - not on AWS)"
fi


heading "7. The dashboard"

if is_aws_site "$SITE"; then
  if aws cloudwatch get-dashboard --dashboard-name "$PROJECT" > /dev/null 2>&1; then
    passed "the dashboard '$PROJECT' exists"
    detail "$(cd "$TERRAFORM_DIR" && terraform output -raw dashboard 2>/dev/null)"
  else
    failed "no dashboard '$PROJECT' - did terraform apply finish? (run it again)"
  fi
else
  detail "(skipped - not on AWS)"
fi

checklist_result
