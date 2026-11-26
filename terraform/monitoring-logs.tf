# monitoring-logs.tf - THE DIARY (CloudWatch Logs): every line the site writes, in one place, searchable.
#
#   /mail-detector/app       the app's lines (Docker on each server sends them) - ONE STREAM PER SERVER, named
#                            by its ID (the same ID as the X-Served-By header). Our lines are JSON
#                            (backend/activity_log/json_log_format.py), so CloudWatch can search them by field.
#   /mail-detector/startup   each server's first-day checklist (server-startup.sh) - sent by the CloudWatch agent.
#                            The first place to look when a server never becomes healthy.
#   /aws/rds/…/postgresql    the database's own log (failed logins, errors, queries slower than 1 second).
#   (/aws/events/… - AWS's news about the database - is in monitoring-database-events.tf.)
#
#   All kept 7 days, and `terraform destroy` deletes them (we make them here, so nothing is left behind).
#   Never any email content in any of them (the app's rule; the database logs no query values).
#
#   + 10 COUNTERS read from the log books' lines → numbers for the dashboard and the alarms.
#   + the BUSIEST BROWSERS (Contributor Insights): requests per browser, every minute.
#   + 7 SAVED SEARCHES: CloudWatch → Logs Insights → Saved queries → mail-detector.
#
# Cost: lines free up to 5 GB a month (we write a few MB a day); each counter ~$0.30 a month (only while it
# exists); the busiest-browsers rule $0.50 a month.
#
# Used by:  servers.tf (the log books' names → server-startup.sh), server-permissions.tf (may write into them),
#           database.tf (its log book), monitoring-alarms.tf + monitoring-dashboard.tf (the counters), outputs.tf
# Uses:     database.tf (local.database_identifier), monitoring-database-events.tf (its log book), setup.tf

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

# The database writes into exactly this name - made here first (database.tf waits for it), so it's kept
# 7 days and deleted by destroy (otherwise AWS makes it itself: kept forever, left behind).
resource "aws_cloudwatch_log_group" "database" {
  name              = "/aws/rds/instance/${local.database_identifier}/postgresql"
  retention_in_days = local.log_days

  tags = { Name = "${var.project}-database-log" }
}

# ── The 10 counters: every matching line of a log book adds 1 ──────────────────────────────────────────

locals {
  log_counters = {
    # From the app's JSON lines (/mail-detector/app):
    ScansFinished       = { log = aws_cloudwatch_log_group.app.name, pattern = "{ $.action = \"scanFinished\" }" }        # a grade was given
    ScansFailed         = { log = aws_cloudwatch_log_group.app.name, pattern = "{ $.action = \"scanFailed\" }" }          # an email couldn't be read (too big, empty …)
    DatabaseUnavailable = { log = aws_cloudwatch_log_group.app.name, pattern = "{ $.action = \"databaseUnavailable\" }" } # the database couldn't be reached
    # Anything that needs a person to look: an ERROR line, or the database unreachable.
    AppErrors   = { log = aws_cloudwatch_log_group.app.name, pattern = "{ ($.level = \"ERROR\") || ($.level = \"CRITICAL\") || ($.action = \"databaseUnavailable\") }" }
    AppStarts   = { log = aws_cloudwatch_log_group.app.name, pattern = "{ $.action = \"serverStarted\" }" }    # each of the 2 copies of the app on each server, at each start
    CleanupRuns = { log = aws_cloudwatch_log_group.app.name, pattern = "{ $.action = \"oldEmailsCleaned\" }" } # the 60-day cleanup ran (at start, then every 24 hours)

    # From each server's first-day checklist (/mail-detector/startup) - server-startup.sh writes this line:
    StartupFailed = { log = aws_cloudwatch_log_group.startup.name, pattern = "\"START-UP FAILED\"" }

    # From the database's own log - its exact words:
    SlowQueries         = { log = aws_cloudwatch_log_group.database.name, pattern = "\"duration:\"" } # a query over 1 second (database.tf: log_min_duration_statement)
    DatabaseLoginFailed = { log = aws_cloudwatch_log_group.database.name, pattern = "?\"password authentication failed\" ?\"no pg_hba.conf entry\"" }

    # From AWS's news about our database (monitoring-database-events.tf): a failure, or storage running out.
    DatabaseProblemEvents = { log = aws_cloudwatch_log_group.database_events.name, pattern = "{ ($.detail.EventCategories[0] = \"failure\") || ($.detail.EventCategories[0] = \"low storage\") }" }
  }
}

resource "aws_cloudwatch_log_metric_filter" "counters" {
  for_each = local.log_counters

  name           = "${var.project}-${each.key}"
  log_group_name = each.value.log
  pattern        = each.value.pattern

  metric_transformation {
    namespace     = local.metrics_namespace
    name          = each.key
    value         = "1"
    default_value = "0" # a line that doesn't match counts 0 - so the graphs show 0, not an empty gap
    unit          = "Count"
  }
}

# ── 5 saved searches (Logs Insights) - one click each ──────────────────────────────────────────────────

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
        | fields @timestamp, server, action, path, status, emailId, riskLevel, errorCode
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
    "6 busiest browsers and addresses" = {
      log_group = aws_cloudwatch_log_group.app.name
      query     = <<-QUERY
        # Who is sending the most? (after one-visitor-flooding rings) - each browser AND each address.
        filter message = "request"
        | stats count(*) as requests, count_distinct(path) as differentPages by visitor, ip
        | sort requests desc
        | limit 20
      QUERY
    }
    "7 database slow queries and failed logins" = {
      log_group = aws_cloudwatch_log_group.database.name
      query     = <<-QUERY
        filter @message like /duration:|authentication failed|pg_hba|FATAL|ERROR/
        | fields @timestamp, @message
        | sort @timestamp desc
        | limit 100
      QUERY
    }
  }
}

# ── The busiest browsers: CloudWatch counts the request lines per browser, every minute ────────────────
# (Contributor Insights - its "top 10" is on the dashboard, and the alarm one-visitor-flooding watches the
# busiest one.) A browser = its cookie's fingerprint (backend/activity_log/log_every_request.py); lines
# with no cookie (a first visit, a robot that keeps no cookies) aren't counted here - the saved search 6
# shows the addresses too.

resource "aws_cloudwatch_contributor_insight_rule" "requests_per_browser" {
  rule_name  = "${var.project}-requests-per-browser"
  rule_state = "ENABLED"

  rule_definition = jsonencode({
    Schema        = { Name = "CloudWatchLogRule", Version = 1 }
    LogGroupNames = [aws_cloudwatch_log_group.app.name]
    LogFormat     = "JSON"
    Contribution = {
      Keys    = ["$.visitor"]
      Filters = [{ Match = "$.message", In = ["request"] }, { Match = "$.visitor", IsPresent = true }]
    }
    AggregateOn = "Count"
  })
}

resource "aws_cloudwatch_query_definition" "saved" {
  for_each = local.saved_searches

  name            = "${var.project}/${each.key}" # the part before "/" = a folder in the Saved queries list
  log_group_names = [each.value.log_group]
  query_string    = each.value.query
}
