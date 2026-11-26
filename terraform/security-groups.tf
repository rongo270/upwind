# security-groups.tf — the guards: WHO may talk to WHOM, all on one page.
#
#   anyone ──80──► load balancer ──8000──► servers ──5432──► database
#                                          servers ──443───► the internet (out through the NAT)
#
# Nothing else gets in. No SSH (port 22 stays closed): to get into a server we use
# Session Manager in the AWS website (step 5), which needs no open port.
#
# A guard lets through ONLY what's listed. The answer to an allowed connection always
# gets back by itself (guards remember connections), so no extra rules for replies.
# (The guards are free.)
#
# Used by:  later load-balancer.tf, servers.tf, database.tf (each puts its guard on)
# Uses:     network.tf (the VPC), setup.tf (var.project, local.app_port, local.database_port)

# ── The load balancer's guard ──────────────────────────────────────────────────────────

resource "aws_security_group" "load_balancer" {
  name        = "${var.project}-load-balancer"
  description = "The load balancer: http from anyone, out only to the servers"
  vpc_id      = aws_vpc.main.id

  tags = { Name = "${var.project}-load-balancer" }
}

# http (port 80) from anyone. Not https: that needs our own domain name + a certificate.
resource "aws_vpc_security_group_ingress_rule" "load_balancer_from_anyone" {
  security_group_id = aws_security_group.load_balancer.id
  description       = "http from anyone"
  ip_protocol       = "tcp"
  from_port         = 80
  to_port           = 80
  cidr_ipv4         = "0.0.0.0/0"
}

# Out only to the servers' app port (the visitors' requests + the health checks).
resource "aws_vpc_security_group_egress_rule" "load_balancer_to_servers" {
  security_group_id            = aws_security_group.load_balancer.id
  description                  = "to the app on the servers"
  ip_protocol                  = "tcp"
  from_port                    = local.app_port
  to_port                      = local.app_port
  referenced_security_group_id = aws_security_group.servers.id
}

# ── The servers' guard ─────────────────────────────────────────────────────────────────

resource "aws_security_group" "servers" {
  name        = "${var.project}-servers"
  description = "The app servers: in only from the load balancer, no SSH"
  vpc_id      = aws_vpc.main.id

  tags = { Name = "${var.project}-servers" }
}

# In: the app port, ONLY from the load balancer.
resource "aws_vpc_security_group_ingress_rule" "servers_from_load_balancer" {
  security_group_id            = aws_security_group.servers.id
  description                  = "the app, only from the load balancer"
  ip_protocol                  = "tcp"
  from_port                    = local.app_port
  to_port                      = local.app_port
  referenced_security_group_id = aws_security_group.load_balancer.id
}

# Out: https to the internet — installing the app, sending logs to CloudWatch, Session Manager.
resource "aws_vpc_security_group_egress_rule" "servers_to_https" {
  security_group_id = aws_security_group.servers.id
  description       = "https out: installs, CloudWatch logs, Session Manager"
  ip_protocol       = "tcp"
  from_port         = 443
  to_port           = 443
  cidr_ipv4         = "0.0.0.0/0"
}

# Out: the database.
resource "aws_vpc_security_group_egress_rule" "servers_to_database" {
  security_group_id            = aws_security_group.servers.id
  description                  = "to the database"
  ip_protocol                  = "tcp"
  from_port                    = local.database_port
  to_port                      = local.database_port
  referenced_security_group_id = aws_security_group.database.id
}

# ── The database's guard ───────────────────────────────────────────────────────────────

# No "out" rules at all: the database never starts a connection, it only answers.
resource "aws_security_group" "database" {
  name        = "${var.project}-database"
  description = "The database: in only from the servers"
  vpc_id      = aws_vpc.main.id

  tags = { Name = "${var.project}-database" }
}

# In: PostgreSQL, ONLY from the servers.
resource "aws_vpc_security_group_ingress_rule" "database_from_servers" {
  security_group_id            = aws_security_group.database.id
  description                  = "PostgreSQL, only from the servers"
  ip_protocol                  = "tcp"
  from_port                    = local.database_port
  to_port                      = local.database_port
  referenced_security_group_id = aws_security_group.servers.id
}
