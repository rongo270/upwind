# monitoring-alarms.tf — THE ALARM BELLS: 10 alarms (CloudWatch's free amount), each watching one number.
#
#   OK (green) · ALARM (red, ringing) · INSUFFICIENT_DATA (grey: no numbers yet — normal right after apply).
#   No email (Ron's choice): you see them on the dashboard's top row and in CloudWatch → Alarms.
#   Each alarm's description says what it means and WHERE TO LOOK FIRST — the troubleshooting starts there.
#
#   1. Are the servers healthy?   server-unhealthy, site-down
#   2. CPU / memory?              servers-cpu-high, servers-memory-high, database-cpu-high, database-storage-low
#   4. Succeeding or failing?     app-5xx, load-balancer-5xx, slow-answers, app-errors
#
# Cost: free (10 alarms).
#
# Used by:  monitoring-dashboard.tf (the alarms row)
# Uses:     load-balancer.tf, database.tf, monitoring-logs.tf (the counters, the namespace), setup.tf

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
  extended_statistic  = "p95" # the slowest 5% — an average would hide them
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

locals {
  all_alarms = [
    aws_cloudwatch_metric_alarm.site_down, aws_cloudwatch_metric_alarm.server_unhealthy,
    aws_cloudwatch_metric_alarm.app_5xx, aws_cloudwatch_metric_alarm.load_balancer_5xx,
    aws_cloudwatch_metric_alarm.slow_answers, aws_cloudwatch_metric_alarm.app_errors,
    aws_cloudwatch_metric_alarm.servers_cpu_high, aws_cloudwatch_metric_alarm.servers_memory_high,
    aws_cloudwatch_metric_alarm.database_cpu_high, aws_cloudwatch_metric_alarm.database_storage_low,
  ]
}
