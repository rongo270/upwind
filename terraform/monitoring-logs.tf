# monitoring-logs.tf — THE DIARY (CloudWatch Logs): every line the site writes, in one place, searchable.
#
#   /mail-detector/app       the app's lines (Docker on each server sends them) — ONE STREAM PER SERVER, named
#                            by its ID (the same ID as the X-Served-By header). Our lines are JSON
#                            (backend/activity_log/json_log_format.py), so CloudWatch can search them by field.
#   /mail-detector/startup   each server's first-day checklist (server-startup.sh) — sent by the CloudWatch agent.
#                            The first place to look when a server never becomes healthy.
#   /aws/rds/…/postgresql    the database's own log (failed logins, errors, queries slower than 1 second).
#
#   All kept 7 days, and `terraform destroy` deletes them (we make them here, so nothing is left behind).
#   Never any email content in any of them (the app's rule; the database logs no query values).
#
#   + 4 COUNTERS read from the app's JSON lines → numbers for the dashboard and the alarms.
#   + 5 SAVED SEARCHES: CloudWatch → Logs Insights → Saved queries → mail-detector.
#
# Cost: free up to 5 GB of lines a month (we write a few MB a day).
#
# Used by:  servers.tf (the log books' names → server-startup.sh), server-permissions.tf (may write into them),
#           database.tf (its log book), monitoring-alarms.tf + monitoring-dashboard.tf (the counters), outputs.tf
# Uses:     database.tf (local.database_identifier), setup.tf (var.project)

locals {
  metrics_namespace = "MailDetector" # where OUR numbers are filed (the agent's + the 4 counters)
  log_days          = 7              # how long every log book keeps its lines
}

resource "aws_cloudwatch_log_group" "app" {
  name              = "/${var.project}/app"
  retention_in_days = local.log_days

  tags = { Name = "/${var.project}/app" }
}

resource "aws_cloudwatch_log_group" "startup" {
  name              = "/${var.project}/startup"
  retention_in_days = local.log_days

  tags = { Name = "/${var.project}/startup" }
}

# The database writes into exactly this name — made here first (database.tf waits for it), so it's kept
# 7 days and deleted by destroy (otherwise AWS makes it itself: kept forever, left behind).
resource "aws_cloudwatch_log_group" "database" {
  name              = "/aws/rds/instance/${local.database_identifier}/postgresql"
  retention_in_days = local.log_days

  tags = { Name = "${var.project}-database-log" }
}

# ── The 4 counters: every matching line of the app's log adds 1 ────────────────────────────────────────

locals {
  log_counters = {
    ScansFinished       = "{ $.action = \"scanFinished\" }"        # a grade was given
    ScansFailed         = "{ $.action = \"scanFailed\" }"          # an email couldn't be read (too big, empty …)
    DatabaseUnavailable = "{ $.action = \"databaseUnavailable\" }" # the database couldn't be reached
    # Anything that needs a person to look: an ERROR line, or the database unreachable.
    AppErrors = "{ ($.level = \"ERROR\") || ($.level = \"CRITICAL\") || ($.action = \"databaseUnavailable\") }"
  }
}

resource "aws_cloudwatch_log_metric_filter" "counters" {
  for_each = local.log_counters

  name           = "${var.project}-${each.key}"
  log_group_name = aws_cloudwatch_log_group.app.name
  pattern        = each.value

  metric_transformation {
    namespace     = local.metrics_namespace
    name          = each.key
    value         = "1"
    default_value = "0" # a line that doesn't match counts 0 — so the graphs show 0, not an empty gap
    unit          = "Count"
  }
}

# ── 5 saved searches (Logs Insights) — one click each ──────────────────────────────────────────────────

locals {
  saved_searches = {
    "1 errors and warnings" = {
      log_group = aws_cloudwatch_log_group.app.name
      query     = <<-QUERY
        fields @timestamp, server, level, message, action, error
        | filter level in ["ERROR", "CRITICAL", "WARNING"]
        | sort @timestamp desc
        | limit 100
      QUERY
    }
    "2 scans per server and level" = {
      log_group = aws_cloudwatch_log_group.app.name
      query     = <<-QUERY
        filter action = "scanFinished"
        | stats count(*) as scans, avg(milliseconds) as averageMs, max(milliseconds) as slowestMs by server, riskLevel
        | sort scans desc
      QUERY
    }
    "3 slowest scans" = {
      log_group = aws_cloudwatch_log_group.app.name
      query     = <<-QUERY
        filter action = "scanFinished"
        | fields @timestamp, server, milliseconds, riskLevel, score
        | sort milliseconds desc
        | limit 20
      QUERY
    }
    "4 one visitor's actions" = {
      log_group = aws_cloudwatch_log_group.app.name
      query     = <<-QUERY
        # Put the visitor's 8-letter fingerprint (the "visitor" field of any of their lines) between the quotes:
        filter visitor = "abcd1234"
        | fields @timestamp, server, action, emailId, riskLevel, errorCode
        | sort @timestamp asc
      QUERY
    }
    "5 server start-up steps" = {
      log_group = aws_cloudwatch_log_group.startup.name
      query     = <<-QUERY
        filter @message like /^== |FAILED|rror/
        | fields @timestamp, @logStream as server, @message
        | sort @timestamp asc
        | limit 200
      QUERY
    }
  }
}

resource "aws_cloudwatch_query_definition" "saved" {
  for_each = local.saved_searches

  name            = "${var.project}/${each.key}" # the part before "/" = a folder in the Saved queries list
  log_group_names = [each.value.log_group]
  query_string    = each.value.query
}
