# syntax=docker/dockerfile:1
#
# Dockerfile - the recipe for the "box" (image) the AWS servers run: Linux + Python 3.12 + our packages
# + the app (backend/ + frontend/) + the story's pages (00 - HOW I BUILT IT/, served at /how-i-built-it/).
# Built once on the Mac - the SAME box on every server.
#
# NO passwords or secrets in here, ever. The database address + password are handed to the box only
# when it starts (on AWS: by the server's startup script, from Secrets Manager).
# What may go into the box at all: .dockerignore (an allow-list - only backend/, frontend/ and the story).
#
#   Build:  docker build -t mail-detector .                                  (from job/)
#   Run:    docker run --rm -p 8001:8000 -e DATABASE_URL=… mail-detector
#   Setup:  docker run --rm -e SETUP_DATABASE_URL=… mail-detector python -m database.setup_database
#
# Used by: terraform/ (step 5: put on the ECR shelf, run by the servers)

# The official Python 3.12 on a small Debian Linux ("slim") - ARM, like the Mac and the t4g servers.
# An exact version, so the box comes out the same every time it's built.
FROM python:3.12.16-slim-trixie

# No .pyc files written (the box is read-only on AWS), and log lines go out at once (docker logs → CloudWatch).
# XDG_CACHE_HOME: the only place a package may write (URLExtract looks for a cache folder) - /tmp, which
# stays writable when the box is read-only. It then uses the list of web-address endings it ships with.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    XDG_CACHE_HOME=/tmp/cache

WORKDIR /app

# 1. The packages FIRST: Docker remembers this step, so after a code change only the steps below run again.
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

# 2. AWS's certificate for its databases - so the app can check the database really IS our RDS
#    (DATABASE_URL with sslmode=verify-full&sslrootcert=/app/certs/rds-global-bundle.pem).
#    (The folder is made first, open for reading - otherwise ADD makes it locked and the app can't read it.)
RUN mkdir -m 755 /app/certs
ADD --chmod=644 https://truststore.pki.rds.amazonaws.com/global/global-bundle.pem /app/certs/rds-global-bundle.pem

# 3. The app itself.
COPY backend/ backend/
COPY frontend/ frontend/
# The story for the reviewers, "How I built it" - only page files (~12 MB, mostly screenshots) → backend/api/story_pages.py
COPY ["00 - HOW I BUILT IT/", "00 - HOW I BUILT IT/"]

# 4. A user with NO rights - the app runs as it, never as root (the box's boss).
RUN useradd --system --uid 10001 --no-create-home --shell /usr/sbin/nologin mailapp
USER mailapp

WORKDIR /app/backend
EXPOSE 8000

# Docker asks the app "are you OK?" every 30 seconds - `docker ps` shows healthy / unhealthy.
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=2)"]

# Start the app on port 8000, with 2 copies inside (one per CPU of a t4g.micro).
#   --proxy-headers    read the "X-Forwarded-…" lines (the visitor's real address) - but ONLY what the
#                      addresses in FORWARDED_ALLOW_IPS added: on AWS our own network (the load balancer) and
#                      CloudFront's addresses (server-startup.sh sets it). A visitor's own fake "X-Forwarded-For"
#                      is never believed. Not set = only this box itself (127.0.0.1) - safe by default.
#   --no-access-log    uvicorn's plain-text visit lines off - ours are JSON (backend/activity_log/log_every_request.py)
#   --no-server-header don't tell the world which web server we use
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2", \
     "--proxy-headers", "--no-access-log", "--no-server-header"]
