#!/bin/bash
# server-startup.sh — each server's FIRST-DAY CHECKLIST. AWS runs it once, as root, when a server first
# starts (the launch template's "user data"). servers.tf fills in the $${...} values below.
#   1. install Docker
#   2. take our box from the shelf (ECR)
#   3. open our 2 password boxes (Secrets Manager)
#   4. the database setup, ONCE per server (tables + the limited user) — as the MAIN user, only here
#   5. start the app — as the LIMITED user, read-only, restarted by itself if it crashes
#
# The passwords are never printed (never add "set -x" here) and touch the disk only in one root-only file.
# This script's output, on the server (Session Manager): sudo tail -50 /var/log/cloud-init-output.log
#
# Called by: servers.tf (templatefile → the launch template's user data)
# Uses:      the box from ../Dockerfile (its setup command: backend/database/setup_database.py)

set -euo pipefail

REGION="${region}"
IMAGE="${image_uri}"
CERT=/app/certs/rds-global-bundle.pem   # AWS's database certificate — inside the box (the Dockerfile put it there)
# The database's address. sslmode=verify-full: encrypted AND checked that it really is our RDS.
DATABASE="host=${database_host} port=${database_port} dbname=${database_name} sslmode=verify-full sslrootcert=$CERT"
# How the box runs: read-only, no special Linux powers, can't gain any.
LOCKED_DOWN=(--read-only --tmpfs /tmp --cap-drop ALL --security-opt no-new-privileges)

echo "== 1. Docker"
dnf install -y docker
systemctl enable --now docker

echo "== 2. Our box from the shelf"
aws ecr get-login-password --region "$REGION" \
  | docker login --username AWS --password-stdin "$${IMAGE%%/*}"
for try in 1 2 3 4 5; do
  docker pull "$IMAGE" && break
  [ "$try" = 5 ] && exit 1
  sleep 10
done

echo "== 3. The 2 password boxes"
secret() { aws secretsmanager get-secret-value --region "$REGION" --secret-id "$1" --query SecretString --output text; }
field()  { python3 -c 'import json, sys; print(json.load(sys.stdin)[sys.argv[1]])' "$1"; }
MAIN_SECRET="$(secret "${main_secret_arn}")"
APP_SECRET="$(secret "${app_secret_arn}")"
MAIN_USER="$(field username <<<"$MAIN_SECRET")"
MAIN_PASSWORD="$(field password <<<"$MAIN_SECRET")"
APP_USER="$(field username <<<"$APP_SECRET")"
APP_PASSWORD="$(field password <<<"$APP_SECRET")"
unset MAIN_SECRET APP_SECRET

echo "== 4. Database setup: the tables + $APP_USER (as the main user — only here)"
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
  echo "The database isn't ready yet — trying again in 15 seconds"
  sleep 15
done
unset MAIN_PASSWORD   # the main password is never kept on this server

echo "== 5. Start the app (as $APP_USER)"
TOKEN="$(curl -s -X PUT http://169.254.169.254/latest/api/token -H 'X-aws-ec2-metadata-token-ttl-seconds: 60')"
SERVER_NAME="$(curl -s -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id)"

# The app's settings — in a file only root can read (the box gets them when it starts).
install -d -m 700 /etc/mail-detector
umask 077
cat > /etc/mail-detector/app.env <<SETTINGS
DATABASE_URL=$DATABASE user=$APP_USER
PGPASSWORD=$APP_PASSWORD
SERVER_NAME=$SERVER_NAME
SETTINGS
unset APP_PASSWORD

docker rm -f mail-detector >/dev/null 2>&1 || true
docker run -d --name mail-detector --restart always "$${LOCKED_DOWN[@]}" \
  -p ${app_port}:8000 --env-file /etc/mail-detector/app.env "$IMAGE"

echo "== Done: the app runs on port ${app_port} (server $SERVER_NAME)"
