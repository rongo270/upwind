# monitoring-database-events.tf - AWS'S NEWS ABOUT OUR DATABASE, written into a log book.
#
#   AWS announces everything that happens to the database: created, backed up, maintenance, a setting
#   changed, a FAILURE, storage running LOW … (RDS "events"). They come for free on AWS's own message
#   line (EventBridge). This rule picks OUR database's news and writes each one, as JSON, into
#   /aws/events/mail-detector-database (kept 7 days).
#
#   The dashboard shows the latest news; the alarm database-event rings on "failure" or "low storage"
#   (the counter DatabaseProblemEvents, monitoring-logs.tf). The rule is made BEFORE the database, so even
#   its "created" news is in the log book.
#
# Cost: free (AWS's own news on EventBridge), a few lines in the log book.
#
# Used by:  monitoring-logs.tf (the counter), monitoring-dashboard.tf (the latest news)
# Uses:     database.tf (local.database_identifier), monitoring-logs.tf (local.log_days), setup.tf

resource "aws_cloudwatch_log_group" "database_events" {
  name              = "/aws/events/${local.database_identifier}" # EventBridge's log books live under /aws/events/
  retention_in_days = local.log_days

  tags = { Name = "${var.project}-database-events" }
}

# Which news: from RDS, about a database, and only OUR database (by its name - known before it exists).
resource "aws_cloudwatch_event_rule" "database_events" {
  name        = "${var.project}-database-events"
  description = "AWS's news about the Mail Detector database, into a log book"

  event_pattern = jsonencode({
    source        = ["aws.rds"]
    "detail-type" = ["RDS DB Instance Event"]
    detail        = { SourceIdentifier = [local.database_identifier] }
  })
}

resource "aws_cloudwatch_event_target" "database_events" {
  rule = aws_cloudwatch_event_rule.database_events.name
  arn  = aws_cloudwatch_log_group.database_events.arn

  depends_on = [aws_cloudwatch_log_resource_policy.database_events]
}

# The log book's door: EventBridge may write into THIS log book - and only for THIS rule.
resource "aws_cloudwatch_log_resource_policy" "database_events" {
  policy_name = "${var.project}-database-events"

  policy_document = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid       = "AwsNewsAboutOurDatabase"
      Effect    = "Allow"
      Principal = { Service = ["events.amazonaws.com", "delivery.logs.amazonaws.com"] }
      Action    = ["logs:CreateLogStream", "logs:PutLogEvents"]
      Resource  = "${aws_cloudwatch_log_group.database_events.arn}:*"
      Condition = { ArnEquals = { "aws:SourceArn" = aws_cloudwatch_event_rule.database_events.arn } }
    }]
  })
}
