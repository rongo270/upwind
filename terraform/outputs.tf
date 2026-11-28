# outputs.tf - what `terraform apply` prints at the end (see it again any time: `terraform output`).
#
# Used by:  you (open the links in the browser), dev/our-aws-site.sh (terraform output -raw website /
#           load_balancer - every test tool finds the site through it)
# Uses:     https.tf, load-balancer.tf, monitoring-dashboard.tf, monitoring-logs.tf

output "website" {
  description = "The site's address: open it in the browser (https through CloudFront when it's on, else plain http)"
  value = (var.https_through_cloudfront ? "https://${aws_cloudfront_distribution.main[0].domain_name}"
  : "http://${aws_lb.main.dns_name}")
}

output "load_balancer" {
  description = "The load balancer's own address (with https on: closed to everyone but our CloudFront - check-site.sh tries it)"
  value       = "http://${aws_lb.main.dns_name}"
}

output "dashboard" {
  description = "The monitoring screen: the 5 questions + every alarm (sign in to the AWS website first)"
  value       = "${local.cloudwatch_console}#dashboards/dashboard/${aws_cloudwatch_dashboard.main.dashboard_name}"
}

output "app_logs" {
  description = "The app's log book: one stream per server, named by its ID"
  value       = "${local.cloudwatch_console}#logsV2:log-groups/log-group/${replace(aws_cloudwatch_log_group.app.name, "/", "$252F")}"
}

output "alarms" {
  description = "All the alarms (green = OK, red = ringing)"
  value       = "${local.cloudwatch_console}#alarmsV2:"
}
