#!/bin/bash
# server-startup.sh - each server's FIRST-DAY CHECKLIST. AWS runs it once, as root, when a server first
# starts (the launch template's "user data"). servers.tf fills in the $${...} values below.
#   1. install Docker + the CloudWatch agent, and start the agent (memory / disk / CPU every minute, and
#      THIS checklist's output → the log book /mail-detector/startup)
#   2. take our box from the shelf (ECR)
#   3. open our 2 password boxes (Secrets Manager)
#   4. the database setup, ONCE per server (tables + the limited user) - as the MAIN user, only here
#   5. start the app - as the LIMITED user, read-only, restarted by itself if it crashes; its lines go
#      to the log book /mail-detector/app (stream = this server's ID). It believes the visitor's address
#      ("X-Forwarded-For") only from our own network (the load balancer) and CloudFront's addresses
#      (FORWARDED_ALLOW_IPS, from servers.tf: believed_forwarders).
#   If a step fails: one line "START-UP FAILED at step …" → the alarm startup-failed.
#
# The passwords are never printed (never add "set -x" here) and touch the disk only in one root-only file.
# This script's output: CloudWatch → Log groups → /mail-detector/startup → this server's ID
# (or on the server, through Session Manager: sudo tail -50 /var/log/cloud-init-output.log)
#
# Called by: servers.tf (templatefile → the launch template's user data)
# Uses:      the box from ../Dockerfile (its setup command: backend/database/setup_database.py),
#            the log books from monitoring-logs.tf

set -euo pipefail

# If ANY step fails, say so in ONE clear line at the end - the alarm startup-failed looks for
# "START-UP FAILED" in the log book (monitoring-logs.tf). step() names each step as it starts.
STEP="0. getting ready"
step() { STEP="$1"; echo "== $1"; }
trap 'code=$?; if [ "$code" != 0 ]; then echo "START-UP FAILED at step $STEP (exit code $code)"; fi' EXIT

REGION="${region}"
IMAGE="${image_uri}"
CERT=/app/certs/rds-global-bundle.pem   # AWS's database certificate - inside the box (the Dockerfile put it there)
# The database's address. sslmode=verify-full: encrypted AND checked that it really is our RDS.
DATABASE="host=${database_host} port=${database_port} dbname=${database_name} sslmode=verify-full sslrootcert=$CERT"
# How the box runs: read-only, no special Linux powers, can't gain any.
LOCKED_DOWN=(--read-only --tmpfs /tmp --cap-drop ALL --security-opt no-new-privileges)

# Which server am I (its EC2 ID) - the name on its log streams and in the app's lines.
TOKEN="$(curl -s -X PUT http://169.254.169.254/latest/api/token -H 'X-aws-ec2-metadata-token-ttl-seconds: 60')"
SERVER_NAME="$(curl -s -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id)"
unset TOKEN

step "1. Docker + the CloudWatch agent ($SERVER_NAME)"
dnf install -y docker amazon-cloudwatch-agent
systemctl enable --now docker

# The agent (an AWS program on the server, outside the box) sends every minute: CPU, memory and disk -
# per server (InstanceId) AND for all servers together (the alarms use that one) - and THIS checklist's output.
# The quotes around 'AGENT' keep $${aws:InstanceId} as it is: the agent fills it in itself.
AGENT_SETTINGS=/opt/aws/amazon-cloudwatch-agent/etc/mail-detector.json
cat > "$AGENT_SETTINGS" <<'AGENT'
{
  "agent": { "metrics_collection_interval": 60 },
  "metrics": {
    "namespace": "${metrics_namespace}",
    "append_dimensions": { "InstanceId": "$${aws:InstanceId}" },
    "aggregation_dimensions": [["InstanceId"], []],
    "metrics_collected": {
      "cpu":  { "measurement": ["cpu_usage_active"], "totalcpu": true },
      "mem":  { "measurement": ["mem_used_percent"] },
      "disk": { "measurement": ["used_percent"], "resources": ["/"] }
    }
  },
  "logs": {
    "logs_collected": {
      "files": {
        "collect_list": [
          { "file_path": "/var/log/cloud-init-output.log", "log_group_name": "${startup_log_group}", "log_stream_name": "{instance_id}" }
        ]
      }
    }
  }
}
AGENT
# Watching must never stop the site: if the agent can't start, the app still starts (only the memory graph is missing).
/opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl -a fetch-config -m ec2 -s -c "file:$AGENT_SETTINGS" \
  || echo "WARNING: the CloudWatch agent didn't start; the app starts anyway"

step "2. Our box from the shelf"
aws ecr get-login-password --region "$REGION" \
  | docker login --username AWS --password-stdin "$${IMAGE%%/*}"
for try in 1 2 3 4 5; do
  docker pull "$IMAGE" && break
  [ "$try" = 5 ] && exit 1
  sleep 10
done

step "3. The 2 password boxes"
secret() { aws secretsmanager get-secret-value --region "$REGION" --secret-id "$1" --query SecretString --output text; }
field()  { python3 -c 'import json, sys; print(json.load(sys.stdin)[sys.argv[1]])' "$1"; }
MAIN_SECRET="$(secret "${main_secret_arn}")"
APP_SECRET="$(secret "${app_secret_arn}")"
MAIN_USER="$(field username <<<"$MAIN_SECRET")"
MAIN_PASSWORD="$(field password <<<"$MAIN_SECRET")"
APP_USER="$(field username <<<"$APP_SECRET")"
APP_PASSWORD="$(field password <<<"$APP_SECRET")"
unset MAIN_SECRET APP_SECRET

step "4. Database setup: the tables + $APP_USER (as the main user - only here)"
# The passwords go to the box by NAME only (-e PGPASSWORD), so they're never on a command line.
for try in $(seq 1 10); do
  if PGPASSWORD="$MAIN_PASSWORD" APP_DATABASE_PASSWORD="$APP_PASSWORD" \
     docker run --rm "$${LOCKED_DOWN[@]}" \
       -e SETUP_DATABASE_URL="$DATABASE user=$MAIN_USER" -e PGPASSWORD \
       -e APP_DATABASE_USER="$APP_USER" -e APP_DATABASE_PASSWORD \
       "$IMAGE" python -m database.setup_database; then
    break
  fi
  [ "$try" = 10 ] && exit 1
  echo "The database isn't ready yet - trying again in 15 seconds"
  sleep 15
done
unset MAIN_PASSWORD   # the main password is never kept on this server

step "5. Start the app (as $APP_USER)"
# The app's settings - in a file only root can read (the box gets them when it starts).
install -d -m 700 /etc/mail-detector
umask 077
cat > /etc/mail-detector/app.env <<SETTINGS
DATABASE_URL=$DATABASE user=$APP_USER
PGPASSWORD=$APP_PASSWORD
SERVER_NAME=$SERVER_NAME
FORWARDED_ALLOW_IPS=${believed_forwarders}
SETTINGS
unset APP_PASSWORD

# The app's lines → CloudWatch Logs. DOCKER on the server sends them (with the badge) - the box itself still
# can't reach the badge. non-blocking: if CloudWatch is slow, lines can be lost, but the app never waits for it.
# (`sudo docker logs mail-detector` on the server still works too.)
SEND_LOGS=(--log-driver awslogs --log-opt awslogs-region="$REGION" --log-opt awslogs-group="${app_log_group}"
           --log-opt awslogs-stream="$SERVER_NAME" --log-opt mode=non-blocking --log-opt max-buffer-size=4m)

docker rm -f mail-detector >/dev/null 2>&1 || true
docker run -d --name mail-detector --restart always "$${LOCKED_DOWN[@]}" "$${SEND_LOGS[@]}" \
  -p ${app_port}:8000 --env-file /etc/mail-detector/app.env "$IMAGE"

echo "== Done: the app runs on port ${app_port} (server $SERVER_NAME)"
