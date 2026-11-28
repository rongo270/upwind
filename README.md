# Mail Detector

An email phishing detector: upload an email and get one grade (Low / Medium / High / Very High) with the reasons -
suspicious links, a spoofed sender, phishing wording, dangerous attachments - and a history of every scan.
It runs on AWS (2 EC2 servers behind a load balancer, RDS, CloudWatch), built with Terraform.
Built for the Upwind *Cloud Monitoring Engineer* home assignment.

## Start here - the live site

Everything is on one page, live on AWS during the review:

**[http://mail-detector-1005514028.eu-north-1.elb.amazonaws.com](http://mail-detector-1005514028.eu-north-1.elb.amazonaws.com)**

- ### Your browser may warn you first ("Connection is not secure"): the site is plain http, so click Continue to site. https (CloudFront) is built in, but it needs an approval from AWS that I don't have.
- ### Read how I built it: press 📖 How I built it at the top of the app - every step, what I chose and why, with screenshots (also at the address above + `/how-i-built-it/`).
- **Try the app:** press **Try an example** under the upload box (20 realistic made-up emails - some phishing,
  some normal), then **Scan**. Or drop in your own `.eml` / `.txt` email.

After the review the site is taken down (`terraform destroy`) - then use the copy on your computer:

## "How I built it" on your computer (always works)

Download the repo (**Code → Download ZIP**, then unzip it) and double-click **`00 - HOW I BUILT IT/OPEN ME.html`**.
It opens in your browser - no install, no internet. (GitHub shows `.html` files as code, so open it on your computer.)

## Run it

**On a Mac** - needs Python 3.12+ and PostgreSQL 16 (`brew install postgresql@16`):

```bash
git clone https://github.com/rongo270/upwind.git
cd upwind
./dev/open-app.sh      # installs what's missing, starts the database + the app, opens http://localhost:8000
```

Or double-click **`Mail Detector.app`**. Then press **Try an example** under the upload box (20 realistic made-up
emails), or drag a sample email from `backend/tests/sample_emails/` into the page.
To stop it: `pkill -f "uvicorn main:app"`.

**On any computer, Windows too** - needs [Docker Desktop](https://www.docker.com/products/docker-desktop/):

```bash
git clone https://github.com/rongo270/upwind.git
cd upwind
docker build -t mail-detector .
docker run --rm -p 8000:8000 mail-detector
```

Then open **http://localhost:8000**. Every scan works; only the History needs a database
(`-e DATABASE_URL=postgresql://...`).

## On AWS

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
    cw["CloudWatch<br/>dashboard, 24 alarms, logs"]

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

In the interview I deploy it live with Terraform. These are the commands, in order
(they need the AWS CLI signed in with `aws login`, Terraform 1.11+ and Docker Desktop running):

```bash
cd terraform
terraform init && terraform apply    # ~15 minutes; prints the website and the dashboard
cd ..
./dev/check-site.sh                  # does everything work? a ✓ / ✗ checklist
./dev/load-test.sh                   # how much can it take? 10 → 100 scans a second
./dev/break-it.sh stop-app           # break one thing on purpose and watch its alarm ring
                                     #   (also: flood, bad-requests, busy-cpu)
cd terraform && terraform destroy    # delete everything
cd .. && ./dev/check-destroyed.sh    # ask AWS that nothing of ours is left
```

Or double-click **`Test Panel.app`**: the same test tools as buttons, with the output live.
