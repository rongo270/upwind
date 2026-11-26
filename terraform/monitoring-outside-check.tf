# monitoring-outside-check.tf - THE OUTSIDE ROBOT (CloudWatch Synthetics "canary").
#
#   Every 15 minutes a small AWS robot opens our website from OUTSIDE, over the internet, like a real visitor
#   (outside-check.js: the page + the health check). The load balancer's own checks run INSIDE our network;
#   this one also catches what only a visitor would see (the public address, the door, the internet path).
#   Its result → the number SuccessPercent → the alarm outside-check-failed (2 failed runs in a row).
#
#   What it needs:
#     a bucket (S3) for each run's report and notes - private, emptied and deleted by destroy, kept 7 days
#     a badge (IAM role) - may ONLY write into that bucket and send its result number. Deliberately NOT
#       allowed to make a log book: AWS would make one that destroy can't delete (a leftover). Its notes
#       are in its reports (CloudWatch → Synthetics → mail-detector-outside → a run).
#   The robot's program (AWS Lambda) is deleted with it (delete_lambda), so destroy leaves nothing behind.
#
# Cost: $0.0012 a run → 96 runs a day = about $0.12 a day while it runs (the first 100 runs a month are free).
#
# Used by:  monitoring-alarms.tf (outside_check_failed), monitoring-dashboard.tf
# Uses:     outside-check.js, load-balancer.tf (the address), servers.tf (waits for them), setup.tf

locals {
  outside_check_name   = "${var.project}-outside" # at most 21 letters (AWS's limit for a canary's name)
  outside_check_script = "${path.module}/outside-check.js"
}

# The script → a .zip, in the folder AWS expects (nodejs/node_modules/). Made on the Mac, in .build/ (not in
# git). Its name holds a fingerprint of the script, so a changed script is uploaded again.
data "archive_file" "outside_check" {
  type        = "zip"
  output_path = "${path.module}/.build/outside-check-${substr(filesha256(local.outside_check_script), 0, 12)}.zip"

  source {
    content  = file(local.outside_check_script)
    filename = "nodejs/node_modules/outside-check.js"
  }
}

# ── Its bucket: the reports of each run ────────────────────────────────────────────────────────────────

resource "aws_s3_bucket" "outside_check" {
  bucket_prefix = "${var.project}-outside-check-" # AWS adds a random ending (bucket names are worldwide)
  force_destroy = true                            # destroy empties it first

  tags = { Name = "${var.project}-outside-check" }
}

resource "aws_s3_bucket_public_access_block" "outside_check" {
  bucket                  = aws_s3_bucket.outside_check.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_lifecycle_configuration" "outside_check" {
  bucket = aws_s3_bucket.outside_check.id

  rule {
    id     = "keep-7-days"
    status = "Enabled"
    filter {}
    expiration {
      days = local.log_days # the same 7 days as the log books
    }
  }
}

# ── Its badge ──────────────────────────────────────────────────────────────────────────────────────────

resource "aws_iam_role" "outside_check" {
  name        = "${var.project}-outside-check"
  description = "The Mail Detector outside robot: write its reports into its bucket, send its result number"

  assume_role_policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Principal = { Service = "lambda.amazonaws.com" }, Action = "sts:AssumeRole" }]
  })
}

resource "aws_iam_role_policy" "outside_check" {
  name = "${var.project}-outside-check"
  role = aws_iam_role.outside_check.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid      = "WriteItsReports"
        Effect   = "Allow"
        Action   = ["s3:PutObject", "s3:GetObject"]
        Resource = "${aws_s3_bucket.outside_check.arn}/*"
      },
      {
        Sid      = "FindItsBucket"
        Effect   = "Allow"
        Action   = ["s3:GetBucketLocation", "s3:ListAllMyBuckets"] # AWS's robot asks these before it writes
        Resource = "*"
      },
      {
        Sid       = "SendItsResult"
        Effect    = "Allow"
        Action    = "cloudwatch:PutMetricData"
        Resource  = "*"
        Condition = { StringEquals = { "cloudwatch:namespace" = "CloudWatchSynthetics" } }
      },
    ]
  })
}

# ── The robot ──────────────────────────────────────────────────────────────────────────────────────────

resource "aws_synthetics_canary" "outside" {
  name                 = local.outside_check_name
  artifact_s3_location = "s3://${aws_s3_bucket.outside_check.bucket}/"
  execution_role_arn   = aws_iam_role.outside_check.arn
  runtime_version      = "syn-nodejs-puppeteer-19.0" # AWS's newest Node.js robot (Nov 2026)
  handler              = "outside-check.handler"     # the file outside-check.js, its "handler"
  zip_file             = data.archive_file.outside_check.output_path

  start_canary  = true
  delete_lambda = true # destroy deletes its program too - nothing left behind

  success_retention_period = local.log_days
  failure_retention_period = local.log_days

  schedule {
    expression = "rate(15 minutes)"
  }

  run_config {
    timeout_in_seconds    = 60
    environment_variables = { WEBSITE = "http://${aws_lb.main.dns_name}" }
  }

  # Start only when the site really works (the servers are healthy) - otherwise its first run fails.
  depends_on = [aws_autoscaling_group.servers, aws_iam_role_policy.outside_check]
}
