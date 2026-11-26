# monitoring-alarms.tf - THE ALARM BELLS: 25 alarms, each watching one number.
#
#   OK (green) · ALARM (red, ringing) · INSUFFICIENT_DATA (grey: no numbers yet - normal right after apply).
#   No email (Ron's choice): you see them on the dashboard's top row and in CloudWatch → Alarms.
#   Each alarm's description says what it means and WHERE TO LOOK FIRST - the troubleshooting starts there.
#   "Balanced" (Ron's choice): each rings after a few minutes of CLEAR trouble, not at the first odd number.
#
#   1. Are the servers healthy?   server-unhealthy, site-down, servers-missing (15 min), startup-failed,
#                                 app-restarting (crash loop), outside-check-failed (the outside robot)
#   2. CPU / memory / disk?       servers-cpu-high, servers-memory-high, servers-disk-full, cpu-extra-cost,
#                                 database-cpu-high, database-storage-low, database-connections-high,
#                                 database-memory-low
#   3. How many requests?         one-visitor-flooding (one browser, 300+ a minute)
#   4. Succeeding or failing?     app-5xx, load-balancer-5xx, slow-answers, app-errors, scans-failing (30%),
#                                 many-4xx (robots scanning)
#   5. The database               database-slow-queries, database-login-failed, cleanup-stopped, database-event
#   (Still to come: traffic-high for ALL visitors together - its number comes from a load test.)
#
# Cost: the first 10 alarms are free, then $0.10 a month each ($0.20 for one that adds 2 numbers) - about
# $1.70 a month for the other 15, only while they exist.
#
# Used by:  monitoring-dashboard.tf (the alarms row)
# Uses:     load-balancer.tf, servers.tf, database.tf, monitoring-logs.tf (the counters, the namespace, the
#           busiest-browsers rule), monitoring-outside-check.tf (the robot), setup.tf

locals {
  load_balancer_dimensions = { LoadBalancer = aws_lb.main.arn_suffix }
  target_group_dimensions  = { LoadBalancer = aws_lb.main.arn_suffix, TargetGroup = aws_lb_target_group.servers.arn_suffix }
}

# ── 1. Are the servers healthy? ────────────────────────────────────────────────────────────────────────

resource "aws_cloudwatch_metric_alarm" "server_unhealthy" {
  alarm_name        = "${var.project}-server-unhealthy"
  alarm_description = "A server has failed the load balancer's health check (/api/health) for 2 minutes. The other server takes every visit, and AWS replaces the sick one by itself. Look: EC2 > Target Groups > ${aws_lb_target_group.servers.name} > Targets (which one, and why); its lines in the log book /${var.project}/app (stream = its ID); its start-up in /${var.project}/startup."

  namespace           = "AWS/ApplicationELB"
  metric_name         = "UnHealthyHostCount"
  dimensions          = local.target_group_dimensions
  statistic           = "Maximum"
  period              = 60
  evaluation_periods  = 2
  comparison_operator = "GreaterThanOrEqualToThreshold"
  threshold           = 1
  treat_missing_data  = "notBreaching"
}

resource "aws_cloudwatch_metric_alarm" "site_down" {
  alarm_name        = "${var.project}-site-down"
  alarm_description = "NO healthy server: the site is down (visitors get 503). Look: EC2 > Target Groups > Targets (why are they unhealthy?), EC2 > Auto Scaling groups > ${aws_autoscaling_group.servers.name} > Activity (are servers being replaced?), the log books /${var.project}/startup and /${var.project}/app. (Grey or red for a few minutes right after apply is normal: the servers are still starting.)"

  namespace           = "AWS/ApplicationELB"
  metric_name         = "HealthyHostCount"
  dimensions          = local.target_group_dimensions
  statistic           = "Minimum"
  period              = 60
  evaluation_periods  = 1
  comparison_operator = "LessThanThreshold"
  threshold           = 1
  treat_missing_data  = "breaching" # no number at all = no healthy server either
}

resource "aws_cloudwatch_metric_alarm" "servers_missing" {
  alarm_name        = "${var.project}-servers-missing"
  alarm_description = "Fewer than 2 healthy servers for 15 minutes in a row. Replacing a sick server normally takes 5-8 minutes, so AWS is NOT fixing it by itself (e.g. every new server fails its start-up, or can't be launched). Look: EC2 > Auto Scaling groups > ${aws_autoscaling_group.servers.name} > Activity (failed launches?), the alarm startup-failed, Logs Insights > mail-detector/5 server start-up steps."

  namespace           = "AWS/ApplicationELB"
  metric_name         = "HealthyHostCount"
  dimensions          = local.target_group_dimensions
  statistic           = "Minimum"
  period              = 60
  evaluation_periods  = 15
  comparison_operator = "LessThanThreshold"
  threshold           = 2
  treat_missing_data  = "breaching"
}

resource "aws_cloudwatch_metric_alarm" "startup_failed" {
  alarm_name        = "${var.project}-startup-failed"
  alarm_description = "A new server's first-day checklist (server-startup.sh) stopped with an error: its line START-UP FAILED says at which step (Docker, the box, the passwords, the database setup, the app). That server never becomes healthy; AWS replaces it, and the next one may fail the same way. Look: Logs Insights > mail-detector/5 server start-up steps, or the log book /${var.project}/startup (stream = its ID)."

  namespace           = local.metrics_namespace
  metric_name         = "StartupFailed" # a counter from monitoring-logs.tf
  statistic           = "Sum"
  period              = 300
  evaluation_periods  = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  threshold           = 1
  treat_missing_data  = "notBreaching"

  depends_on = [aws_cloudwatch_log_metric_filter.counters]
}

resource "aws_cloudwatch_metric_alarm" "app_restarting" {
  alarm_name        = "${var.project}-app-restarting"
  alarm_description = "The app started more than 12 times in 10 minutes: it keeps crashing and Docker keeps restarting it (a crash loop). A normal deploy makes 4 starts (2 servers x 2 copies), a rolling update about 8. Look: Logs Insights > mail-detector/1 errors and warnings (the error before each start), the memory graph (out of memory?)."

  namespace           = local.metrics_namespace
  metric_name         = "AppStarts" # a counter from monitoring-logs.tf (serverStarted lines)
  statistic           = "Sum"
  period              = 600
  evaluation_periods  = 1
  comparison_operator = "GreaterThanThreshold"
  threshold           = 12
  treat_missing_data  = "notBreaching"

  depends_on = [aws_cloudwatch_log_metric_filter.counters]
}

resource "aws_cloudwatch_metric_alarm" "outside_check_failed" {
  alarm_name        = "${var.project}-outside-check-failed"
  alarm_description = "The outside robot (every 15 minutes, over the internet, like a real visitor) failed 2 runs in a row: the page or the health check didn't answer properly from OUTSIDE. If the other alarms are green, the problem is on the way in (the public address, the load balancer's door). Look: CloudWatch > Synthetics > ${local.outside_check_name} > the failed run (its steps and the reason), then the load balancer."

  namespace           = "CloudWatchSynthetics"
  metric_name         = "SuccessPercent"
  dimensions          = { CanaryName = aws_synthetics_canary.outside.name }
  statistic           = "Average"
  period              = 900 # one run every 15 minutes
  evaluation_periods  = 2
  datapoints_to_alarm = 2
  comparison_operator = "LessThanThreshold"
  threshold           = 100
  treat_missing_data  = "missing" # no run yet = grey, not red
}

# ── 2. CPU, memory, storage ────────────────────────────────────────────────────────────────────────────

resource "aws_cloudwatch_metric_alarm" "servers_cpu_high" {
  alarm_name        = "${var.project}-servers-cpu-high"
  alarm_description = "A server's CPU has been over 80% for 10 minutes (the CloudWatch agent's number, the busiest server). A t4g.micro is a small, 'burstable' server: look at the dashboard's CPU and CPU-credits graphs, and the requests graph (a traffic jump?), then Logs Insights > mail-detector/3 slowest scans."

  namespace           = local.metrics_namespace
  metric_name         = "cpu_usage_active" # no dimensions = all servers together (the agent sends this too)
  statistic           = "Maximum"
  period              = 60
  evaluation_periods  = 10
  comparison_operator = "GreaterThanThreshold"
  threshold           = 80
  treat_missing_data  = "notBreaching"
}

resource "aws_cloudwatch_metric_alarm" "servers_memory_high" {
  alarm_name        = "${var.project}-servers-memory-high"
  alarm_description = "A server's memory has been over 85% for 5 minutes (a t4g.micro has only 1 GB). If it fills up, Linux stops the app, Docker restarts it and the load balancer drops the server for a moment. Look: the dashboard's memory graph (one server or both?), then the app's log for restarts (serverStarted)."

  namespace           = local.metrics_namespace
  metric_name         = "mem_used_percent"
  statistic           = "Maximum"
  period              = 60
  evaluation_periods  = 5
  comparison_operator = "GreaterThanThreshold"
  threshold           = 85
  treat_missing_data  = "notBreaching"
}

resource "aws_cloudwatch_metric_alarm" "database_cpu_high" {
  alarm_name        = "${var.project}-database-cpu-high"
  alarm_description = "The database's CPU has been over 80% for 10 minutes. Look: the log book /aws/rds/instance/${local.database_identifier}/postgresql (queries slower than 1 second are written there), and the dashboard's database graphs (connections)."

  namespace           = "AWS/RDS"
  metric_name         = "CPUUtilization"
  dimensions          = { DBInstanceIdentifier = aws_db_instance.main.identifier }
  statistic           = "Average"
  period              = 60
  evaluation_periods  = 10
  comparison_operator = "GreaterThanThreshold"
  threshold           = 80
  treat_missing_data  = "notBreaching"
}

resource "aws_cloudwatch_metric_alarm" "database_storage_low" {
  alarm_name        = "${var.project}-database-storage-low"
  alarm_description = "The database has less than 2 GB of its 20 GB left. When it's full, nothing new can be saved (scans still work, but History stops). The 60-day cleanup should prevent this; look in the app's log for oldEmailsCleaned (is the cleanup running?)."

  namespace           = "AWS/RDS"
  metric_name         = "FreeStorageSpace"
  dimensions          = { DBInstanceIdentifier = aws_db_instance.main.identifier }
  statistic           = "Minimum"
  period              = 300
  evaluation_periods  = 1
  comparison_operator = "LessThanThreshold"
  threshold           = 2 * 1024 * 1024 * 1024 # 2 GB, in bytes
  treat_missing_data  = "notBreaching"
}

resource "aws_cloudwatch_metric_alarm" "servers_disk_full" {
  alarm_name        = "${var.project}-servers-disk-full"
  alarm_description = "A server's disk has been over 85% full for 5 minutes (8 GB each: the system, Docker and our box). When it's full, Docker can't write and the app can fail. Look: the dashboard's disk graph (which server); on that server (Session Manager): sudo df -h and sudo docker system df."

  namespace           = local.metrics_namespace
  metric_name         = "disk_used_percent" # no dimensions = all servers together (the agent sends this too)
  statistic           = "Maximum"
  period              = 60
  evaluation_periods  = 5
  comparison_operator = "GreaterThanThreshold"
  threshold           = 85
  treat_missing_data  = "notBreaching"
}

resource "aws_cloudwatch_metric_alarm" "cpu_extra_cost" {
  alarm_name        = "${var.project}-cpu-extra-cost"
  alarm_description = "A server has used more than 30 CPU credits beyond its free share, for 15 minutes (30 credits = half an hour of a full CPU). It's never slowed down (servers.tf: unlimited), but if it doesn't fall back under 10% CPU, the extra is charged ($0.04 per CPU-hour). Starting up uses only a few. Look: the dashboard's CPU and CPU-credits graphs, then the requests graph (more visitors, or one heavy one?)."

  comparison_operator = "GreaterThanThreshold"
  threshold           = 30
  evaluation_periods  = 3
  treat_missing_data  = "notBreaching"

  metric_query {
    id          = "borrowed"
    label       = "CPU credits borrowed (the server with the most)"
    expression  = "SELECT MAX(CPUSurplusCreditBalance) FROM SCHEMA(\"AWS/EC2\", InstanceId)" # every server, also new ones
    period      = 300                                                                        # AWS sends this number every 5 minutes
    return_data = true
  }
}

resource "aws_cloudwatch_metric_alarm" "database_connections_high" {
  alarm_name        = "${var.project}-database-connections-high"
  alarm_description = "More than 40 connections to the database for 5 minutes. Our 2 servers open at most 20 (2 servers x 2 copies x 5, backend/email_parsing/limits.py); the database allows about 80. So connections are leaking, or something else is connecting. Look: the dashboard's database graphs, the database log (Logs Insights > mail-detector/7)."

  namespace           = "AWS/RDS"
  metric_name         = "DatabaseConnections"
  dimensions          = { DBInstanceIdentifier = aws_db_instance.main.identifier }
  statistic           = "Maximum"
  period              = 60
  evaluation_periods  = 5
  comparison_operator = "GreaterThanThreshold"
  threshold           = 40
  treat_missing_data  = "notBreaching"
}

resource "aws_cloudwatch_metric_alarm" "database_memory_low" {
  alarm_name        = "${var.project}-database-memory-low"
  alarm_description = "The database has had less than 100 MB of free memory for 10 minutes (it has 1 GB). It gets slow, and may restart. Look: the dashboard's database graphs (connections, CPU), the database log (slow queries)."

  namespace           = "AWS/RDS"
  metric_name         = "FreeableMemory"
  dimensions          = { DBInstanceIdentifier = aws_db_instance.main.identifier }
  statistic           = "Minimum"
  period              = 60
  evaluation_periods  = 10
  comparison_operator = "LessThanThreshold"
  threshold           = 100 * 1024 * 1024 # 100 MB, in bytes
  treat_missing_data  = "notBreaching"
}

# ── 3. How many requests? ──────────────────────────────────────────────────────────────────────────────

resource "aws_cloudwatch_metric_alarm" "one_visitor_flooding" {
  alarm_name        = "${var.project}-one-visitor-flooding"
  alarm_description = "ONE browser sent more than 300 requests a minute, 2 minutes in a row. Opening our page is about 65 requests (61 small files), so this is 5 full page loads every minute - no person does that; a script does. Look: the dashboard's 'busiest browsers' box (which one), then Logs Insights > mail-detector/6 busiest browsers and addresses (its address, what it asks for) and /4 one visitor's actions."

  comparison_operator = "GreaterThanThreshold"
  threshold           = 300
  evaluation_periods  = 2
  treat_missing_data  = "notBreaching"

  metric_query {
    id          = "busiest"
    label       = "requests a minute from the busiest browser"
    expression  = "INSIGHT_RULE_METRIC('${aws_cloudwatch_contributor_insight_rule.requests_per_browser.rule_name}', 'MaxContributorValue')"
    period      = 60
    return_data = true
  }
}

# ── 4. Are requests succeeding or failing? ─────────────────────────────────────────────────────────────

resource "aws_cloudwatch_metric_alarm" "app_5xx" {
  alarm_name        = "${var.project}-app-5xx"
  alarm_description = "Our app answered with a 5xx error 5+ times in 5 minutes (e.g. 503 = History unavailable: the database can't be reached). Look: Logs Insights > mail-detector/1 errors and warnings (which server, what error)."

  namespace           = "AWS/ApplicationELB"
  metric_name         = "HTTPCode_Target_5XX_Count"
  dimensions          = local.load_balancer_dimensions
  statistic           = "Sum"
  period              = 300
  evaluation_periods  = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  threshold           = 5
  treat_missing_data  = "notBreaching" # no 5xx at all = no number = fine
}

resource "aws_cloudwatch_metric_alarm" "load_balancer_5xx" {
  alarm_name        = "${var.project}-load-balancer-5xx"
  alarm_description = "The load balancer ITSELF answered with an error 5+ times in 5 minutes: 502 (a server answered badly or hung up), 503 (no healthy server), 504 (a server took too long). Look: Target Groups > Targets, the site-down / server-unhealthy alarms, the slow-answers graph."

  namespace           = "AWS/ApplicationELB"
  metric_name         = "HTTPCode_ELB_5XX_Count"
  dimensions          = local.load_balancer_dimensions
  statistic           = "Sum"
  period              = 300
  evaluation_periods  = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  threshold           = 5
  treat_missing_data  = "notBreaching"
}

resource "aws_cloudwatch_metric_alarm" "slow_answers" {
  alarm_name        = "${var.project}-slow-answers"
  alarm_description = "The slowest 5% of answers have taken over 3 seconds, 5 minutes in a row. Look: the dashboard's CPU, CPU credits and database graphs, Logs Insights > mail-detector/3 slowest scans (one huge email, or everything?), and the database log (slow queries)."

  namespace           = "AWS/ApplicationELB"
  metric_name         = "TargetResponseTime" # seconds, from the load balancer to the server and back
  dimensions          = local.load_balancer_dimensions
  extended_statistic  = "p95" # the slowest 5% - an average would hide them
  period              = 60
  evaluation_periods  = 5
  comparison_operator = "GreaterThanThreshold"
  threshold           = 3
  treat_missing_data  = "notBreaching"
}

resource "aws_cloudwatch_metric_alarm" "app_errors" {
  alarm_name        = "${var.project}-app-errors"
  alarm_description = "The app wrote an ERROR line, or couldn't reach the database (databaseUnavailable), in the last 5 minutes. Look: Logs Insights > mail-detector/1 errors and warnings; every line says which server, and an error has its full trace."

  namespace           = local.metrics_namespace
  metric_name         = "AppErrors" # a counter from monitoring-logs.tf
  statistic           = "Sum"
  period              = 300
  evaluation_periods  = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  threshold           = 1
  treat_missing_data  = "notBreaching"

  depends_on = [aws_cloudwatch_log_metric_filter.counters]
}

resource "aws_cloudwatch_metric_alarm" "scans_failing" {
  alarm_name        = "${var.project}-scans-failing"
  alarm_description = "Over 30% of the scans failed in 10 minutes (only counted when there were at least 20 scans, so one odd email doesn't ring). Someone may be sending broken or booby-trapped emails (an attack), or a new version can't read normal ones (a bug). Look: Logs Insights > mail-detector/1 errors and warnings, and the scanFailed lines' errorCode (too big / empty / can't read / too complex)."

  comparison_operator = "GreaterThanThreshold"
  threshold           = 30
  evaluation_periods  = 1
  treat_missing_data  = "notBreaching"

  metric_query {
    id = "failed"
    metric {
      namespace   = local.metrics_namespace
      metric_name = "ScansFailed"
      stat        = "Sum"
      period      = 600
    }
  }
  metric_query {
    id = "finished"
    metric {
      namespace   = local.metrics_namespace
      metric_name = "ScansFinished"
      stat        = "Sum"
      period      = 600
    }
  }
  metric_query {
    id          = "failedPercent"
    label       = "% of scans failed (when at least 20 scans)"
    expression  = "IF((failed + finished) >= 20, 100 * failed / (failed + finished), 0)"
    return_data = true
  }

  depends_on = [aws_cloudwatch_log_metric_filter.counters]
}

resource "aws_cloudwatch_metric_alarm" "many_4xx" {
  alarm_name        = "${var.project}-many-4xx"
  alarm_description = "More than 100 'visitor's mistake' answers (4xx: page not found, bad request) in 5 minutes, twice in a row. A robot like the router one (/boaform/...) sends a few; hundreds = someone is scanning our site for weak spots, or the page asks for a file that's missing. Look: Logs Insights > mail-detector/6 busiest browsers and addresses (who; differentPages = scanning), and the request lines with status 404."

  comparison_operator = "GreaterThanThreshold"
  threshold           = 100
  evaluation_periods  = 2
  treat_missing_data  = "notBreaching"

  metric_query {
    id = "app4xx"
    metric {
      namespace   = "AWS/ApplicationELB"
      metric_name = "HTTPCode_Target_4XX_Count" # answered by our app
      dimensions  = local.load_balancer_dimensions
      stat        = "Sum"
      period      = 300
    }
  }
  metric_query {
    id = "door4xx"
    metric {
      namespace   = "AWS/ApplicationELB"
      metric_name = "HTTPCode_ELB_4XX_Count" # refused by the load balancer itself (broken requests)
      dimensions  = local.load_balancer_dimensions
      stat        = "Sum"
      period      = 300
    }
  }
  metric_query {
    id          = "all4xx"
    label       = "4xx answers in 5 minutes"
    expression  = "FILL(app4xx, 0) + FILL(door4xx, 0)"
    return_data = true
  }
}

# ── 5. The database ────────────────────────────────────────────────────────────────────────────────────

resource "aws_cloudwatch_metric_alarm" "database_slow_queries" {
  alarm_name        = "${var.project}-database-slow-queries"
  alarm_description = "5 or more database queries took over 1 second in 5 minutes (ours normally take a few milliseconds). Scans and History get slow. Look: Logs Insights > mail-detector/7 database slow queries and failed logins (which query - never its values), the database's CPU and memory graphs."

  namespace           = local.metrics_namespace
  metric_name         = "SlowQueries" # a counter from monitoring-logs.tf (the database's log)
  statistic           = "Sum"
  period              = 300
  evaluation_periods  = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  threshold           = 5
  treat_missing_data  = "notBreaching"

  depends_on = [aws_cloudwatch_log_metric_filter.counters]
}

resource "aws_cloudwatch_metric_alarm" "database_login_failed" {
  alarm_name        = "${var.project}-database-login-failed"
  alarm_description = "3 or more failed logins to the database in 5 minutes. Nothing on the internet can reach the database (database.tf: private, only the servers' guard), so it's OUR side: the app's password is wrong or was changed, or a connection without SSL. History stops saving. Look: Logs Insights > mail-detector/7 (which user), the secret in Secrets Manager, the alarm app-errors."

  namespace           = local.metrics_namespace
  metric_name         = "DatabaseLoginFailed" # a counter from monitoring-logs.tf (the database's log)
  statistic           = "Sum"
  period              = 300
  evaluation_periods  = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  threshold           = 3
  treat_missing_data  = "notBreaching"

  depends_on = [aws_cloudwatch_log_metric_filter.counters]
}

resource "aws_cloudwatch_metric_alarm" "cleanup_stopped" {
  alarm_name        = "${var.project}-cleanup-stopped"
  alarm_description = "The 60-day cleanup hasn't run for 25 hours (it runs when the app starts, then every 24 hours). Old emails stay, and the database slowly fills up. (In a test of an hour it has no chance to ring - it matters for a site that stays up.) Look: the app's log for oldEmailsCleaned and 'The 60-day cleanup failed', the alarm database-login-failed."

  namespace           = local.metrics_namespace
  metric_name         = "CleanupRuns" # a counter from monitoring-logs.tf (oldEmailsCleaned lines)
  statistic           = "Sum"
  period              = 25 * 60 * 60 # 25 hours: 24 + an hour of slack
  evaluation_periods  = 1
  comparison_operator = "LessThanThreshold"
  threshold           = 1
  treat_missing_data  = "missing" # no lines at all yet (right after apply) = grey, not red

  depends_on = [aws_cloudwatch_log_metric_filter.counters]
}

resource "aws_cloudwatch_metric_alarm" "database_event" {
  alarm_name        = "${var.project}-database-event"
  alarm_description = "AWS reported a FAILURE or LOW STORAGE event for our database (e.g. a failed backup, a crash, storage nearly full). Look: the dashboard's 'AWS's news about the database' box, the log book /aws/events/${local.database_identifier}, RDS > Databases > ${local.database_identifier} > Logs & events."

  namespace           = local.metrics_namespace
  metric_name         = "DatabaseProblemEvents" # a counter from monitoring-logs.tf (AWS's news)
  statistic           = "Sum"
  period              = 300
  evaluation_periods  = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  threshold           = 1
  treat_missing_data  = "notBreaching"

  depends_on = [aws_cloudwatch_log_metric_filter.counters]
}

locals {
  all_alarms = [
    # 1. Are the servers healthy?
    aws_cloudwatch_metric_alarm.site_down, aws_cloudwatch_metric_alarm.server_unhealthy,
    aws_cloudwatch_metric_alarm.servers_missing, aws_cloudwatch_metric_alarm.startup_failed,
    aws_cloudwatch_metric_alarm.app_restarting, aws_cloudwatch_metric_alarm.outside_check_failed,
    # 4. Succeeding or failing?
    aws_cloudwatch_metric_alarm.app_5xx, aws_cloudwatch_metric_alarm.load_balancer_5xx,
    aws_cloudwatch_metric_alarm.slow_answers, aws_cloudwatch_metric_alarm.app_errors,
    aws_cloudwatch_metric_alarm.scans_failing, aws_cloudwatch_metric_alarm.many_4xx,
    # 3. Requests
    aws_cloudwatch_metric_alarm.one_visitor_flooding,
    # 2. CPU, memory, disk, cost
    aws_cloudwatch_metric_alarm.servers_cpu_high, aws_cloudwatch_metric_alarm.servers_memory_high,
    aws_cloudwatch_metric_alarm.servers_disk_full, aws_cloudwatch_metric_alarm.cpu_extra_cost,
    # 5. The database
    aws_cloudwatch_metric_alarm.database_cpu_high, aws_cloudwatch_metric_alarm.database_storage_low,
    aws_cloudwatch_metric_alarm.database_connections_high, aws_cloudwatch_metric_alarm.database_memory_low,
    aws_cloudwatch_metric_alarm.database_slow_queries, aws_cloudwatch_metric_alarm.database_login_failed,
    aws_cloudwatch_metric_alarm.cleanup_stopped, aws_cloudwatch_metric_alarm.database_event,
  ]
}
