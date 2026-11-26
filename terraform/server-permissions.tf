# server-permissions.tf - the servers' ID BADGE (an IAM role): what the 2 servers may do in AWS.
#
#   ✓ take OUR box from OUR shelf (ECR)
#   ✓ open OUR 2 password boxes (Secrets Manager): the main user's (for the setup) + the app user's
#   ✓ let you in through Session Manager (no SSH, no open port)
#   ✓ write lines into OUR 2 log books (the app's + the first-day checklist's) - CloudWatch Logs
#   ✓ send numbers (memory, disk, CPU) - only under OUR name, MailDetector - CloudWatch
#   ✗ everything else - no other secrets, no reading logs, no creating or deleting anything
#
# The badge's keys are temporary and change by themselves - nothing is saved on the server's disk.
# Only the server itself can use the badge, never the app's box (servers.tf: hop limit 1).
#
# Used by:  servers.tf (the launch template puts the badge on every server)
# Uses:     database.tf (the 2 secrets), container-registry.tf (the shelf), monitoring-logs.tf (the log books,
#           the namespace), setup.tf (var.project)

# Who may wear this badge: EC2 servers only.
data "aws_iam_policy_document" "servers_trust" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["ec2.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "servers" {
  name               = "${var.project}-servers"
  description        = "The Mail Detector servers' badge: our box, our 2 secrets, Session Manager, our logs and numbers"
  assume_role_policy = data.aws_iam_policy_document.servers_trust.json

  tags = { Name = "${var.project}-servers" }
}

# The holder that attaches the badge to a server.
resource "aws_iam_instance_profile" "servers" {
  name = "${var.project}-servers"
  role = aws_iam_role.servers.name

  tags = { Name = "${var.project}-servers" }
}

# Session Manager - AWS's own ready-made list of what it needs.
resource "aws_iam_role_policy_attachment" "session_manager" {
  role       = aws_iam_role.servers.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore"
}

# Our own list - each line names exactly WHICH thing.
data "aws_iam_policy_document" "servers" {
  statement {
    sid     = "OpenOurTwoPasswordBoxes"
    actions = ["secretsmanager:GetSecretValue"]
    resources = [
      aws_db_instance.main.master_user_secret[0].secret_arn, # the main user's (made by AWS)
      aws_secretsmanager_secret.app_user.arn,                # the app user's
    ]
  }

  statement {
    sid       = "LogInToTheShelf"
    actions   = ["ecr:GetAuthorizationToken"]
    resources = ["*"] # AWS allows only "*" for this one - it opens nothing by itself
  }

  statement {
    sid       = "TakeOurBoxFromTheShelf"
    actions   = ["ecr:BatchGetImage", "ecr:GetDownloadUrlForLayer"] # download only - never upload or delete
    resources = [aws_ecr_repository.app.arn]
  }

  # Docker (the app's lines) and the CloudWatch agent (the checklist's lines) write - into our 2 books only.
  statement {
    sid     = "WriteIntoOurTwoLogBooks"
    actions = ["logs:CreateLogStream", "logs:PutLogEvents", "logs:DescribeLogStreams"] # write - never read or delete
    resources = [
      "${aws_cloudwatch_log_group.app.arn}:*",
      "${aws_cloudwatch_log_group.startup.arn}:*",
    ]
  }

  # The CloudWatch agent sends memory / disk / CPU. AWS allows only "*" here, so the condition does the
  # limiting: only numbers filed under OUR name.
  statement {
    sid       = "SendOurNumbers"
    actions   = ["cloudwatch:PutMetricData"]
    resources = ["*"]
    condition {
      test     = "StringEquals"
      variable = "cloudwatch:namespace"
      values   = [local.metrics_namespace]
    }
  }
}

resource "aws_iam_role_policy" "servers" {
  name   = "${var.project}-servers"
  role   = aws_iam_role.servers.id
  policy = data.aws_iam_policy_document.servers.json
}
