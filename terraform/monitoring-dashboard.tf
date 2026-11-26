# monitoring-dashboard.tf - THE GUARD ROOM'S SCREEN: one CloudWatch dashboard, "mail-detector".
#
#   top      a title with links + every alarm (green / red / grey)
#   row 1    Are the servers healthy?          the load balancer's list, servers running, EC2's machine check
#   row 2    How much CPU, memory, disk?       per server (the CloudWatch agent, every minute), CPU credits,
#                                              the database
#   row 3    How many requests?                the load balancer's request count
#   row 4    Succeeding or failing?            2xx / 4xx / 5xx, answer time, scans finished / failed
#   row 5    Where are the app's logs?         links + the latest problems and the latest actions, live from the logs
#
#   "Per server" graphs use a SEARCH, so they show whichever servers exist now - also the new ones AWS makes.
#   Open it: `terraform output dashboard`. Change the time range at its top right (e.g. 1h, 3h).
#
# Cost: free (3 dashboards are free). The 2 log boxes read a few KB of logs each time you open it.
#
# Used by:  outputs.tf (the link)
# Uses:     load-balancer.tf, servers.tf, database.tf, monitoring-logs.tf, monitoring-alarms.tf, setup.tf

locals {
  cloudwatch_console = "https://${var.region}.console.aws.amazon.com/cloudwatch/home?region=${var.region}"

  # A line per server: SEARCH finds every server that sent this number; the label is the server's ID.
  # (AWS wants "metrics" as a LIST OF LISTS - hence the double [[ ]].)
  per_server = { for metric in ["cpu_usage_active", "mem_used_percent", "disk_used_percent"] :
    metric => [[{ expression = "SEARCH('{${local.metrics_namespace},InstanceId} MetricName=\"${metric}\"', 'Average', 60)", id = "servers", label = "$${PROP('Dim.InstanceId')}" }]]
  }

  lb_suffix = aws_lb.main.arn_suffix                 # how CloudWatch names the load balancer
  tg_suffix = aws_lb_target_group.servers.arn_suffix # … and the list of servers

  # Small helpers to keep the widgets below short.
  title_row = { type = "text", x = 0, width = 24, height = 1 }
  graph     = { type = "metric", width = 8, height = 6 }
}

resource "aws_cloudwatch_dashboard" "main" {
  dashboard_name = var.project

  dashboard_body = jsonencode({
    widgets = [
      # ── Top: title, links, alarms ──────────────────────────────────────────────────────────────────
      {
        type = "text", x = 0, y = 0, width = 24, height = 2
        properties = {
          markdown = join("", [
            "# Mail Detector: monitoring\n",
            "The assignment's 5 questions, one row each. Time range: top right. ",
            "[All alarms](${local.cloudwatch_console}#alarmsV2:) · ",
            "[App logs](${local.cloudwatch_console}#logsV2:log-groups/log-group/$252F${var.project}$252Fapp) · ",
            "[Live Tail](${local.cloudwatch_console}#logsV2:live-tail) · ",
            "[Logs Insights (saved searches: mail-detector)](${local.cloudwatch_console}#logsV2:logs-insights) · ",
            "[Target group health](https://${var.region}.console.aws.amazon.com/ec2/home?region=${var.region}#TargetGroups:)",
          ])
        }
      },
      {
        type = "alarm", x = 0, y = 2, width = 24, height = 3
        properties = {
          title  = "Alarms: green = OK, red = ringing, grey = no numbers yet"
          alarms = [for alarm in local.all_alarms : alarm.arn]
        }
      },

      # ── 1. Are the servers healthy? ────────────────────────────────────────────────────────────────
      merge(local.title_row, { y = 5, properties = { markdown = "## 1. Are the servers healthy?" } }),
      merge(local.graph, {
        x = 0, y = 6
        properties = {
          title = "Servers on the load balancer's list", region = var.region, view = "timeSeries", period = 60
          metrics = [
            ["AWS/ApplicationELB", "HealthyHostCount", "TargetGroup", local.tg_suffix, "LoadBalancer", local.lb_suffix, { label = "healthy", stat = "Minimum", color = "#2ca02c" }],
            ["AWS/ApplicationELB", "UnHealthyHostCount", "TargetGroup", local.tg_suffix, "LoadBalancer", local.lb_suffix, { label = "unhealthy", stat = "Maximum", color = "#d62728" }],
          ]
          yAxis = { left = { min = 0 } }
        }
      }),
      merge(local.graph, {
        x = 8, y = 6
        properties = {
          title = "Servers running (the Auto Scaling group)", region = var.region, view = "timeSeries", period = 60
          metrics = [
            ["AWS/AutoScaling", "GroupInServiceInstances", "AutoScalingGroupName", aws_autoscaling_group.servers.name, { label = "running", stat = "Minimum" }],
            ["AWS/AutoScaling", "GroupDesiredCapacity", "AutoScalingGroupName", aws_autoscaling_group.servers.name, { label = "wanted", stat = "Maximum" }],
          ]
          yAxis = { left = { min = 0 } }
        }
      }),
      merge(local.graph, {
        x = 16, y = 6
        properties = {
          title   = "EC2's machine check failing (1 = failing)", region = var.region, view = "timeSeries", period = 60
          metrics = [[{ expression = "SEARCH('{AWS/EC2,InstanceId} MetricName=\"StatusCheckFailed\"', 'Maximum', 60)", id = "checks", label = "$${PROP('Dim.InstanceId')}" }]]
          yAxis   = { left = { min = 0, max = 1 } }
        }
      }),

      # ── 2. How much CPU, memory and disk? ──────────────────────────────────────────────────────────
      merge(local.title_row, { y = 12, properties = { markdown = "## 2. How much CPU, memory and disk?" } }),
      merge(local.graph, {
        x = 0, y = 13
        properties = {
          title       = "CPU % per server", region = var.region, view = "timeSeries", period = 60
          metrics     = local.per_server["cpu_usage_active"]
          yAxis       = { left = { min = 0, max = 100 } }
          annotations = { horizontal = [{ value = 80, label = "alarm" }] }
        }
      }),
      merge(local.graph, {
        x = 8, y = 13
        properties = {
          title       = "Memory % per server (1 GB each)", region = var.region, view = "timeSeries", period = 60
          metrics     = local.per_server["mem_used_percent"]
          yAxis       = { left = { min = 0, max = 100 } }
          annotations = { horizontal = [{ value = 85, label = "alarm" }] }
        }
      }),
      merge(local.graph, {
        x = 16, y = 13
        properties = {
          title   = "Disk % per server (8 GB each)", region = var.region, view = "timeSeries", period = 60
          metrics = local.per_server["disk_used_percent"]
          yAxis   = { left = { min = 0, max = 100 } }
        }
      }),
      merge(local.graph, {
        x = 0, y = 19
        properties = {
          title   = "CPU credits left per server (0 = slowed down to 10% of a CPU)", region = var.region, view = "timeSeries", period = 300
          metrics = [[{ expression = "SEARCH('{AWS/EC2,InstanceId} MetricName=\"CPUCreditBalance\"', 'Minimum', 300)", id = "credits", label = "$${PROP('Dim.InstanceId')}" }]]
          yAxis   = { left = { min = 0 } }
        }
      }),
      merge(local.graph, {
        x = 8, y = 19
        properties = {
          title = "Database: CPU % and connections", region = var.region, view = "timeSeries", period = 60
          metrics = [
            ["AWS/RDS", "CPUUtilization", "DBInstanceIdentifier", local.database_identifier, { label = "CPU %", stat = "Average" }],
            ["AWS/RDS", "DatabaseConnections", "DBInstanceIdentifier", local.database_identifier, { label = "connections", stat = "Maximum", yAxis = "right" }],
          ]
          yAxis = { left = { min = 0, max = 100 }, right = { min = 0 } }
        }
      }),
      merge(local.graph, {
        x = 16, y = 19
        properties = {
          title = "Database: free memory and free storage", region = var.region, view = "timeSeries", period = 300
          metrics = [
            ["AWS/RDS", "FreeableMemory", "DBInstanceIdentifier", local.database_identifier, { label = "free memory", stat = "Minimum" }],
            ["AWS/RDS", "FreeStorageSpace", "DBInstanceIdentifier", local.database_identifier, { label = "free storage (of 20 GB)", stat = "Minimum", yAxis = "right" }],
          ]
          yAxis = { left = { min = 0 }, right = { min = 0 } }
        }
      }),

      # ── 3. How many requests reach the load balancer? ──────────────────────────────────────────────
      merge(local.title_row, { y = 25, properties = { markdown = "## 3. How many requests reach the load balancer?" } }),
      {
        type = "metric", x = 0, y = 26, width = 16, height = 6
        properties = {
          title   = "Requests per minute", region = var.region, view = "timeSeries", period = 60, stat = "Sum"
          metrics = [["AWS/ApplicationELB", "RequestCount", "LoadBalancer", local.lb_suffix, { label = "requests" }]]
          yAxis   = { left = { min = 0 } }
        }
      },
      {
        type = "metric", x = 16, y = 26, width = 8, height = 6
        properties = {
          title                = "Requests in the whole time range", region = var.region, view = "singleValue", stat = "Sum"
          setPeriodToTimeRange = true
          metrics              = [["AWS/ApplicationELB", "RequestCount", "LoadBalancer", local.lb_suffix, { label = "requests" }]]
        }
      },

      # ── 4. Are requests succeeding or failing? ─────────────────────────────────────────────────────
      merge(local.title_row, { y = 32, properties = { markdown = "## 4. Are requests succeeding or failing?" } }),
      merge(local.graph, {
        x = 0, y = 33
        properties = {
          title = "Answers per minute: OK / visitor's mistake / our failure", region = var.region, view = "timeSeries", period = 60, stat = "Sum"
          metrics = [
            ["AWS/ApplicationELB", "HTTPCode_Target_2XX_Count", "LoadBalancer", local.lb_suffix, { label = "2xx OK", color = "#2ca02c" }],
            ["AWS/ApplicationELB", "HTTPCode_Target_4XX_Count", "LoadBalancer", local.lb_suffix, { label = "4xx (bad request, missing page)", color = "#ff7f0e" }],
            ["AWS/ApplicationELB", "HTTPCode_Target_5XX_Count", "LoadBalancer", local.lb_suffix, { label = "5xx from our app", color = "#d62728" }],
            ["AWS/ApplicationELB", "HTTPCode_ELB_5XX_Count", "LoadBalancer", local.lb_suffix, { label = "5xx from the load balancer (no server)", color = "#9467bd" }],
          ]
          yAxis = { left = { min = 0 } }
        }
      }),
      merge(local.graph, {
        x = 8, y = 33
        properties = {
          title = "Answer time in seconds (typical / slowest 5% / slowest 1%)", region = var.region, view = "timeSeries", period = 60
          metrics = [
            ["AWS/ApplicationELB", "TargetResponseTime", "LoadBalancer", local.lb_suffix, { label = "p50 (typical)", stat = "p50" }],
            ["AWS/ApplicationELB", "TargetResponseTime", "LoadBalancer", local.lb_suffix, { label = "p95", stat = "p95" }],
            ["AWS/ApplicationELB", "TargetResponseTime", "LoadBalancer", local.lb_suffix, { label = "p99", stat = "p99" }],
          ]
          yAxis       = { left = { min = 0 } }
          annotations = { horizontal = [{ value = 3, label = "alarm (p95)" }] }
        }
      }),
      merge(local.graph, {
        x = 16, y = 33
        properties = {
          title = "Scans per minute (from the app's log)", region = var.region, view = "timeSeries", period = 60, stat = "Sum"
          metrics = [
            [local.metrics_namespace, "ScansFinished", { label = "finished", color = "#2ca02c" }],
            [local.metrics_namespace, "ScansFailed", { label = "failed (too big, empty, unreadable)", color = "#ff7f0e" }],
            [local.metrics_namespace, "AppErrors", { label = "app errors", color = "#d62728" }],
            [local.metrics_namespace, "DatabaseUnavailable", { label = "database unreachable", color = "#9467bd" }],
          ]
          yAxis = { left = { min = 0 } }
        }
      }),

      # ── 5. Where are the app's logs? ───────────────────────────────────────────────────────────────
      {
        type = "text", x = 0, y = 39, width = 24, height = 3
        properties = {
          markdown = join("", [
            "## 5. Where are the app's logs?\n",
            "CloudWatch > Log groups > [/${var.project}/app](${local.cloudwatch_console}#logsV2:log-groups/log-group/$252F${var.project}$252Fapp): ",
            "one stream per server, named by its ID (the same ID as the X-Served-By header). ",
            "[/${var.project}/startup](${local.cloudwatch_console}#logsV2:log-groups/log-group/$252F${var.project}$252Fstartup): each server's first-day checklist. ",
            "/aws/rds/instance/${local.database_identifier}/postgresql: the database. Kept 7 days. ",
            "Search them: Logs Insights > Saved queries > mail-detector. Watch them live: Live Tail. Below: live from the app's log.",
          ])
        }
      },
      {
        type = "log", x = 0, y = 42, width = 12, height = 7
        properties = {
          title = "Latest problems (errors and warnings)", region = var.region, view = "table"
          query = "SOURCE '${aws_cloudwatch_log_group.app.name}' | fields @timestamp, server, level, message | filter level in [\"ERROR\", \"CRITICAL\", \"WARNING\"] | sort @timestamp desc | limit 20"
        }
      },
      {
        type = "log", x = 12, y = 42, width = 12, height = 7
        properties = {
          title = "Latest actions (which server did what)", region = var.region, view = "table"
          query = "SOURCE '${aws_cloudwatch_log_group.app.name}' | fields @timestamp, server, action, riskLevel, score, milliseconds, errorCode | filter ispresent(action) | sort @timestamp desc | limit 20"
        }
      },
    ]
  })
}
