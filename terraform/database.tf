# database.tf - the database (RDS PostgreSQL 16): where the History lives on AWS
#   (saved_emails + activity_log - the same two tables as on your Mac: backend/database/tables.sql).
#
#   ONE zone (zone a): two zones (Multi-AZ) isn't included in the Free plan. If zone a fails, the
#   History is down until it's back - the site still scans emails, it just doesn't save them.
#   Backups: 1 day, automatic - they protect the data against mistakes (a wrong delete). 1 day is the most
#   the Free plan allows (AWS refused 7: "FreeTierRestrictionError"); a Paid plan allows up to 35.
#
# Two database users - "least privilege" (each part gets only what it needs):
#   main user  mail_detector_admin  made by AWS with the database. Its password is made AND kept by AWS
#                                   (Secrets Manager). Used only ONCE when a server starts (step 5):
#                                   to create the 2 tables and the app user.
#   app user   mail_detector_app    the ONLY user the app runs with: read / add / delete rows in our
#                                   2 tables, nothing else. Its password is made below, kept in Secrets Manager.
#   Nobody ever sees or types either password, and neither is saved in terraform.tfstate.
#
# Its own log (failed logins, SSL problems, errors, and queries slower than 1 second) goes to CloudWatch:
# /aws/rds/instance/mail-detector-database/postgresql (monitoring-logs.tf), kept 7 days. Never any values
# from the queries - so never any email content.
#
# Cost: about $0.50 a day for the database + a few cents for the 2 passwords (Secrets Manager).
# `terraform apply` takes about 5-10 minutes for the database; `terraform destroy` about the same.
#
# Used by:  servers.tf (the address, the 2 secrets), monitoring-alarms.tf + monitoring-dashboard.tf
# Uses:     network.tf (the private subnets, the zones), security-groups.tf (the database's guard),
#           monitoring-logs.tf (its log book), setup.tf (var.project, local.database_port)

locals {
  database_identifier = "${var.project}-database" # its name in AWS (its log book's name is built from it)
  database_name       = "mail_detector"           # the same name as on your Mac
  database_app_user   = "mail_detector_app"       # the limited user the app runs with (created in step 5)
}

# Which subnets the database may live in: the 2 private ones. AWS asks for 2 zones here
# even for a one-zone database (so it could be moved to the other zone later).
resource "aws_db_subnet_group" "main" {
  name       = "${var.project}-database"
  subnet_ids = aws_subnet.private[*].id

  tags = { Name = "${var.project}-database" }
}

# The database's settings. SSL REQUIRED: a connection without encryption is refused.
# (AWS already does this by default for PostgreSQL 15 and newer - written here so it's visible
# and can't change by accident.) + what its log writes (it goes to CloudWatch).
resource "aws_db_parameter_group" "main" {
  name   = "${var.project}-postgres16"
  family = "postgres16"

  parameter {
    name         = "rds.force_ssl"
    value        = "1"
    apply_method = "pending-reboot" # set when the database starts - it's new, so from its very first start
  }

  # A query that takes over 1 second is written to the log - the first place to look when the site is slow.
  parameter {
    name         = "log_min_duration_statement"
    value        = "1000" # milliseconds
    apply_method = "immediate"
  }

  # …but only the query's TEXT ("INSERT … VALUES ($1, $2 …)"), never the values filled in - those would be
  # email content. 0 = no values, for slow queries AND for queries that fail.
  parameter {
    name         = "log_parameter_max_length"
    value        = "0"
    apply_method = "immediate"
  }
  parameter {
    name         = "log_parameter_max_length_on_error"
    value        = "0"
    apply_method = "immediate"
  }

  tags = { Name = "${var.project}-postgres16" }
}

resource "aws_db_instance" "main" {
  identifier     = local.database_identifier
  engine         = "postgres"
  engine_version = "16"           # the same main version as on your Mac; AWS picks the newest 16.x
  instance_class = "db.t4g.micro" # the smallest (2 CPUs, 1 GB memory) - in the Free plan

  allocated_storage = 20    # GB - the smallest allowed (and the Free plan's size)
  storage_type      = "gp3" # a normal SSD
  storage_encrypted = true  # the disk and its backups are encrypted (free - AWS's own key)

  db_name                     = local.database_name
  username                    = "mail_detector_admin" # the main user
  manage_master_user_password = true                  # AWS makes its password and keeps it in Secrets Manager

  # Where it lives + who may come in
  db_subnet_group_name   = aws_db_subnet_group.main.name
  availability_zone      = local.zones[0]                   # zone a - with server 1 and the NAT
  multi_az               = false                            # one zone: two zones isn't in the Free plan
  publicly_accessible    = false                            # no public address, ever
  vpc_security_group_ids = [aws_security_group.database.id] # only the servers (security-groups.tf)
  port                   = local.database_port
  parameter_group_name   = aws_db_parameter_group.main.name

  # Backups + updates
  backup_retention_period    = 1    # day of automatic backups (the Free plan's most): back to any minute in it
  auto_minor_version_upgrade = true # small 16.x security updates, done by AWS in its maintenance time
  apply_immediately          = true # OUR changes happen now, not in the next maintenance time

  # Its log → CloudWatch, into the log book made first in monitoring-logs.tf (kept 7 days, deleted by destroy).
  enabled_cloudwatch_logs_exports = ["postgresql"]

  # So `terraform destroy` really deletes everything - no paid leftovers:
  skip_final_snapshot      = true  # no last copy kept after the delete
  delete_automated_backups = true  # the backups go too
  deletion_protection      = false # Terraform is allowed to delete it

  tags = { Name = "${var.project}-database" }

  # Our log book must exist first - otherwise AWS makes its own one, kept forever and left behind by destroy.
  depends_on = [aws_cloudwatch_log_group.database]
}

# ── The app user's password ────────────────────────────────────────────────────────────

# Made at `terraform apply` by Secrets Manager's own password maker. "ephemeral" = Terraform uses
# it once and never writes it down (not in terraform.tfstate, not on the screen).
ephemeral "aws_secretsmanager_random_password" "app_user" {
  password_length     = 40
  exclude_punctuation = true # letters + digits only: safe inside a database address (a URL)
}

# The secret: a locked box in Secrets Manager. Only the servers will be allowed to open it (step 5).
resource "aws_secretsmanager_secret" "app_user" {
  name                    = "${var.project}/database-app-user"
  description             = "The app's limited database user (only read / add / delete rows in our 2 tables)"
  recovery_window_in_days = 0 # deleted at once by destroy (otherwise it waits 30 days and blocks the name)

  tags = { Name = "${var.project}/database-app-user" }
}

# What goes in the box: the user name + the password. "_wo" = write-only: sent to AWS, never saved by Terraform.
resource "aws_secretsmanager_secret_version" "app_user" {
  secret_id = aws_secretsmanager_secret.app_user.id
  secret_string_wo = jsonencode({
    username = local.database_app_user
    password = ephemeral.aws_secretsmanager_random_password.app_user.random_password
  })
  secret_string_wo_version = 1 # change to 2 to make a NEW password at the next apply
}
