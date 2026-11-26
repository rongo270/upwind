# load-balancer.tf — THE FRONT DOOR: one web address for the whole site, shared by the 2 servers.
#
#   browser ──80──► the load balancer (public subnets, zone a + b)
#                        │  sends each visit to a HEALTHY server, one after the other
#                        ▼
#                   server 1 (zone a)  or  server 2 (zone b)   ──8000── the app in its Docker box
#
#   The load balancer = the reception desk.  The target group = the desk's list of servers, and how it
#   checks them (every 15 seconds: "GET /api/health — are you OK?").  The listener = the rule
#   "a visit on port 80 → hand it to someone on the list".
#   A server that stops answering is taken off the list in about 30 seconds; the other one takes every visit.
#   The Auto Scaling group (servers.tf) puts its servers on the list by itself — also the new ones.
#
# Cost: about $0.85 a day while it exists (the load balancer + its 2 public addresses, plus a tiny bit per
#       visit). `terraform destroy` removes it.
#
# Used by:  servers.tf (the Auto Scaling group joins the target group), outputs.tf (the website address),
#           later monitoring.tf
# Uses:     network.tf (the VPC, the public subnets), security-groups.tf (the load balancer's guard),
#           setup.tf (var.project, local.app_port), ../backend/api/health_route.py (the health check)

resource "aws_lb" "main" {
  name               = var.project # → the address: mail-detector-<number>.eu-north-1.elb.amazonaws.com
  load_balancer_type = "application"
  internal           = false                                 # open to the internet
  subnets            = aws_subnet.public[*].id               # in BOTH public subnets: it survives one zone failing
  security_groups    = [aws_security_group.load_balancer.id] # its guard: port 80 in, only port 8000 out to the servers

  drop_invalid_header_fields = true  # a request with a broken or tricky header line is cleaned before it reaches us
  enable_deletion_protection = false # `terraform destroy` must be able to delete it

  tags = { Name = "${var.project}-load-balancer" }
}

# The list of servers + how each one is checked.
resource "aws_lb_target_group" "servers" {
  name        = "${var.project}-servers"
  vpc_id      = aws_vpc.main.id
  target_type = "instance" # the list holds servers (EC2s); the Auto Scaling group adds and removes them
  protocol    = "HTTP"     # load balancer → server: plain http inside our private network
  port        = local.app_port

  health_check {
    path                = "/api/health"  # → backend/api/health_route.py: "ok", never touches the database
    port                = "traffic-port" # the same port 8000 the visits go to
    protocol            = "HTTP"
    matcher             = "200" # only "200 OK" counts as healthy
    interval            = 15    # seconds between checks
    timeout             = 5     # no answer in 5 seconds = a failed check
    unhealthy_threshold = 2     # 2 failed checks in a row → off the list (~30 seconds)
    healthy_threshold   = 2     # 2 good checks in a row  → back on the list
  }

  # A server leaving the list (an update, a replacement, destroy) finishes the visits it is answering, for
  # up to 30 seconds — instead of the default 5 minutes, so updates and destroy stay quick.
  deregistration_delay = 30

  # Not "sticky": each visit may go to either server. That's fine — the History lives in the shared database,
  # so both servers know every browser's emails.

  tags = { Name = "${var.project}-servers" }
}

# The rule at the door: everything on port 80 → the list of servers.
resource "aws_lb_listener" "http" {
  load_balancer_arn = aws_lb.main.arn
  port              = 80
  protocol          = "HTTP" # not https: that needs our own domain name + a certificate (later, maybe CloudFront)

  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.servers.arn
  }

  tags = { Name = "${var.project}-http" }
}
