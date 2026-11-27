# Mail Detector

> **How I built it, step by step (Hebrew, with screenshots):** download the repo and double-click
> **[`00 - HOW I BUILT IT/OPEN ME.html`](00%20-%20HOW%20I%20BUILT%20IT/)** - it opens in your browser, no install or internet
> needed. (GitHub shows `.html` files as code, so open it on your computer.)

An email **phishing detector** with a simple web page and a command-line script, deployed on **AWS with
Terraform**: 2 EC2 servers behind an Application Load Balancer, Amazon RDS (PostgreSQL) and CloudWatch monitoring.
Built for the Upwind *Cloud Monitoring Engineer* home assignment.

The full write-up (every check, every decision, every limit): **[WHAT_WE_BUILT.md](WHAT_WE_BUILT.md)**.
Where each file is and what it does: **[CLAUDE.md](CLAUDE.md)**. Screenshots: **[00 - HOW I BUILT IT/screenshots/](00%20-%20HOW%20I%20BUILT%20IT/screenshots/)**.

## What it does

Upload an email (`.eml` / `.txt`) or paste it, and get **one grade** (a score 0-100: Low / Medium / High / Very High)
with the reasons behind it:

| Check | Examples |
|---|---|
| **Suspicious links** | raw / disguised IP addresses, brand look-alikes (`paypa1.com`, mixed alphabets, 25 Israeli brands too), shorteners, hidden redirects, the text shows one site but the link goes to another |
| **Known bad sites** | ~385,000 active phishing sites (Phishing.Database) in ONE plain text file (no database, in git) - a link or a sender on it is **Very High**; real sites are filtered out with Tranco + Cisco Umbrella; refreshed by hand: `./dev/update-domain-lists.sh` |
| **Spoofed sender** | SPF / DKIM / DMARC failures, a brand's name from free mail, look-alike domains, odd Reply-To, fake "RE:" |
| **Suspicious wording** | urgency, threats, prizes, password / payment requests (English + Hebrew) |
| **Attachments** | disguised programs, double extensions, Office macros, PDF scripts, locked or bomb archives (read in memory, never opened) |
| **Risk scoring** | one grade for the whole email, plus a level for every link, the sender, the wording and every file |
| **History of actions** | every scan saved per browser + an activity log (PostgreSQL / RDS), kept 60 days |

Also:
- **A command-line script** that reads a file and prints the summary: `./dev/check-email.sh email.eml`
  (the exit code is the level).
- **Safe by design:** no link is ever opened, email content is never shown as HTML (except a sandboxed reader view),
  and no email content ever goes into the logs.

## Architecture on AWS (Stockholm, `eu-north-1`)

```mermaid
flowchart LR
    user(["Browser"])
    subgraph vpc["VPC 10.0.0.0/16 - 2 availability zones"]
        subgraph public["Public subnets"]
            alb["Application Load Balancer<br/>port 80"]
            nat["NAT gateway<br/>(the servers' way out)"]
        end
        subgraph private["Private subnets - no public addresses"]
            s1["EC2 server 1 (zone a)<br/>Docker: the app"]
            s2["EC2 server 2 (zone b)<br/>Docker: the app"]
            rds[("RDS PostgreSQL 16")]
        end
    end
    ecr["ECR<br/>the Docker image"]
    sm["Secrets Manager<br/>2 database passwords"]
    cw["CloudWatch<br/>dashboard, 25 alarms, logs,<br/>an outside robot"]

    user -->|"http :80"| alb
    alb -->|":8000 + health check"| s1
    alb -->|":8000 + health check"| s2
    s1 -->|"5432, SSL"| rds
    s2 -->|"5432, SSL"| rds
    s1 & s2 -->|"out only"| nat
    ecr -.-> s1 & s2
    sm -.-> s1 & s2
    s1 & s2 & alb & rds -.->|"metrics + logs"| cw
```

| Decision | Why |
|---|---|
| Servers in **private subnets**, no SSH (Session Manager instead) | nothing on the internet can reach them except through the load balancer |
| Guards in a chain: internet → 80 → load balancer → 8000 → servers → 5432 → database | each part accepts only the one before it |
| **Auto Scaling group** of 2 (one per zone), judged by the load balancer's health check | a dead server **or a dead app** is replaced by AWS by itself; updates replace one server at a time |
| **Docker image in ECR**, built during `terraform apply` | the same tested box on every server; the image's name is a fingerprint of the code |
| **Least privilege** | the app's database user may only read / add / delete rows; the servers' IAM role may only read our 2 secrets, pull our image, write into our 2 log groups and use Session Manager; the container can't use the role (IMDSv2, hop limit 1) |
| **The visitor's real address** | the app believes `X-Forwarded-For` only from inside our network (the load balancer), so a visitor can't fake it |
| **No secrets in git or in the Terraform state** | RDS keeps the main password; the app's password is made "write-only" |
| One NAT, one-zone database, 1 day of backups | cost, and the Free plan (no Multi-AZ, at most 1 day of backups) |

## Run it on a Mac

Needs Python 3.12+ and PostgreSQL 16 (`brew install postgresql@16`).

```bash
./dev/update-domain-lists.sh   # optional: a fresher list of known bad sites (~25 s; the file in git works as is)
./dev/open-app.sh          # installs what's missing, starts the database + the server → http://localhost:8000
./dev/run-tests.sh         # 748 tests
./dev/check-email.sh backend/tests/sample_emails/01-simple-phishing.eml
```

The 22 fake sample emails in `backend/tests/sample_emails/` can be dragged straight into the page.

## Deploy on AWS

Needs the AWS CLI signed in with `aws login` (short-lived credentials, no access keys), Terraform 1.11+ and
Docker Desktop running (the image is built during `apply`).

```bash
./dev/update-domain-lists.sh   # optional: refresh the list of known bad sites - it goes INTO the box
cd terraform
terraform init        # again after an add-on is added (e.g. "archive", for the outside robot)
terraform plan        # Plan: 99 to add
terraform apply       # about 15 minutes (the database takes ~10); prints website, dashboard, app_logs, alarms
cd .. && ./dev/send-traffic.sh "$(cd terraform && terraform output -raw website)"   # traffic for the graphs
cd terraform && terraform destroy   # then check in the AWS website that nothing is left
```

## Monitoring: the assignment's 5 questions

Everything is on one CloudWatch dashboard (`terraform output dashboard`), one row per question:

| Question | Where the answer is |
|---|---|
| Are the EC2 instances healthy? | the load balancer's healthy / unhealthy servers, servers running vs wanted, EC2's machine check, an **outside robot** (CloudWatch Synthetics, every 15 min over the internet), app restarts, failed start-ups |
| How much CPU / system resources? | CPU, memory and disk per server (the CloudWatch agent, every minute), CPU credits saved / borrowed, the database's CPU / connections / memory / storage |
| How many requests reach the load balancer? | requests per minute, the total for the chosen time range, and the **10 busiest browsers** (Contributor Insights) |
| Are requests succeeding or failing? | 2xx / 4xx / 5xx (the app's and the load balancer's own), answer time p50 / p95 / p99, scans finished vs failed (and %), the database's slow queries / failed logins / AWS's events about it |
| Where can the application logs be viewed? | CloudWatch Logs `/mail-detector/app` (one stream per server, named by its instance ID, the same ID as the `X-Served-By` header; one JSON line per request and per action), `/mail-detector/startup`, the database's log, AWS's database events; 7 saved Logs Insights searches; Live Tail |

**25 alarms**, "balanced" (they ring after a few minutes of clear trouble), each saying in its description what
it means and where to look first:

| Area | Alarms |
|---|---|
| Site up | `site-down`, `server-unhealthy`, `servers-missing` (15 min), `startup-failed`, `app-restarting` (crash loop), `outside-check-failed` |
| Capacity | `servers-cpu-high`, `servers-memory-high`, `servers-disk-full`, `cpu-extra-cost`, `one-visitor-flooding` (one browser, 300+ requests a minute) |
| Errors | `app-5xx`, `load-balancer-5xx`, `slow-answers` (p95 > 3 s), `app-errors`, `scans-failing` (30%+), `many-4xx` (someone scanning the site) |
| Database | `database-cpu-high`, `database-storage-low`, `database-connections-high`, `database-memory-low`, `database-slow-queries`, `database-login-failed`, `cleanup-stopped`, `database-event` |

Tested by stopping the app on one server: the site kept working on the other, `server-unhealthy` turned red,
and AWS replaced the server by itself.

## Cost

About **$3.35 a day** while everything runs (AWS's Stockholm price list): the NAT $1.10, the load balancer $0.58,
the 2 servers $0.45, the database $0.46, 3 public IPv4 addresses $0.36, CloudWatch (alarms, counters, the
outside robot) and secrets ~$0.35.
Almost all of it is per hour, so the setup is destroyed after every test.

## Known limits

Plain http (https needs a domain, or CloudFront in front) · a one-zone database · no alert emails (the alarms show
on the dashboard) · a flood is detected but not stopped (no rate limit / WAF yet) · the checks are local only
(no domain age yet) · the list of known bad sites is as fresh as its last refresh, and knows sites, not single
pages on big shared sites.
The full list: [WHAT_WE_BUILT.md, section 11](WHAT_WE_BUILT.md#11-known-limits-honest-list).
