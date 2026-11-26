# network.tf — our own private network in AWS (option B: the servers in PRIVATE subnets).
#
#   internet ─► internet gateway ─► PUBLIC subnets  (zone a, zone b): the load balancer + the NAT
#                                   PRIVATE subnets (zone a, zone b): the 2 servers + the database
#
#   The servers have NO public address — nobody on the internet can reach them; only the load
#   balancer can (its guard rules: security-groups.tf). They go OUT (installs, logs) through
#   the NAT, a one-way exit: nothing can come in through it.
#
# Cost: everything here is free EXCEPT the NAT (about $1.20 a day while it exists).
#       `terraform destroy` removes it.
#
# Used by:  security-groups.tf (the VPC), database.tf + servers.tf (the private subnets, the zones),
#           later load-balancer.tf (the public subnets)
# Uses:     setup.tf (var.project)

# The first 2 zones (separate data centers) of the region. The load balancer and the database
# both require 2 zones, and one server goes in each — so the site survives one zone failing.
data "aws_availability_zones" "available" {
  state = "available"

  filter {
    name   = "opt-in-status"
    values = ["opt-in-not-required"] # real zones only, not "Local Zones" in other cities
  }
}

locals {
  zones = slice(data.aws_availability_zones.available.names, 0, 2)
}

# The VPC: the addresses 10.0.0.0 – 10.0.255.255, used only inside our network.
resource "aws_vpc" "main" {
  cidr_block           = "10.0.0.0/16"
  enable_dns_support   = true # names work inside the network (the database's address is a name)
  enable_dns_hostnames = true # … and AWS gives names to what's inside

  tags = { Name = "${var.project}-vpc" }
}

# AWS gives every VPC a "default" security group that lets everything inside talk to everything.
# Listed here with NO rules = Terraform empties it, so nothing can use it by mistake.
# (Our own guards: security-groups.tf.)
resource "aws_default_security_group" "unused" {
  vpc_id = aws_vpc.main.id

  tags = { Name = "${var.project}-default-unused" }
}

# The network's door to the internet.
resource "aws_internet_gateway" "main" {
  vpc_id = aws_vpc.main.id

  tags = { Name = "${var.project}-internet-gateway" }
}

# 2 PUBLIC subnets, one per zone: 10.0.1.0/24 (zone a) and 10.0.2.0/24 (zone b), 256 addresses each.
# Their route goes to the internet gateway. Here: the load balancer and the NAT.
resource "aws_subnet" "public" {
  count = 2

  vpc_id                  = aws_vpc.main.id
  availability_zone       = local.zones[count.index]
  cidr_block              = "10.0.${count.index + 1}.0/24"
  map_public_ip_on_launch = false # nothing gets a public address by itself (the NAT gets its own below)

  tags = { Name = "${var.project}-public-${local.zones[count.index]}" }
}

# 2 PRIVATE subnets, one per zone: 10.0.11.0/24 (zone a) and 10.0.12.0/24 (zone b).
# No way in from the internet. Here: the 2 servers (one per zone) and the database.
resource "aws_subnet" "private" {
  count = 2

  vpc_id            = aws_vpc.main.id
  availability_zone = local.zones[count.index]
  cidr_block        = "10.0.${count.index + 11}.0/24"

  tags = { Name = "${var.project}-private-${local.zones[count.index]}" }
}

# The NAT's own fixed public address.
resource "aws_eip" "nat" {
  domain     = "vpc"
  depends_on = [aws_internet_gateway.main]

  tags = { Name = "${var.project}-nat-address" }
}

# The NAT: the one-way exit for the private subnets. ONE, in zone a, to save money —
# if zone a fails, the site still works (the load balancer reaches the server in zone b);
# only that server's trips out (installs, sending logs) stop until zone a is back.
resource "aws_nat_gateway" "main" {
  allocation_id = aws_eip.nat.id
  subnet_id     = aws_subnet.public[0].id
  depends_on    = [aws_internet_gateway.main]

  tags = { Name = "${var.project}-nat" }
}

# Routes = the signposts. Inside the network (10.0.x.x) always works by itself;
# these say where EVERYTHING ELSE (0.0.0.0/0 = the internet) goes.

# Public subnets: the internet → through the internet gateway.
resource "aws_route_table" "public" {
  vpc_id = aws_vpc.main.id

  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.main.id
  }

  tags = { Name = "${var.project}-public-routes" }
}

resource "aws_route_table_association" "public" {
  count = 2

  subnet_id      = aws_subnet.public[count.index].id
  route_table_id = aws_route_table.public.id
}

# Private subnets: the internet → out through the NAT (one-way).
resource "aws_route_table" "private" {
  vpc_id = aws_vpc.main.id

  route {
    cidr_block     = "0.0.0.0/0"
    nat_gateway_id = aws_nat_gateway.main.id
  }

  tags = { Name = "${var.project}-private-routes" }
}

resource "aws_route_table_association" "private" {
  count = 2

  subnet_id      = aws_subnet.private[count.index].id
  route_table_id = aws_route_table.private.id
}

# A FREE private path from the private subnets to S3 (AWS's file storage). Our Docker box's pieces are
# stored in S3 behind the ECR shelf, so the servers download them this way — not through the NAT
# (faster, and no NAT fee per GB). Amazon Linux's own updates come from S3 this way too.
resource "aws_vpc_endpoint" "s3" {
  vpc_id            = aws_vpc.main.id
  service_name      = "com.amazonaws.${var.region}.s3"
  vpc_endpoint_type = "Gateway"
  route_table_ids   = [aws_route_table.private.id]

  tags = { Name = "${var.project}-s3-path" }
}
