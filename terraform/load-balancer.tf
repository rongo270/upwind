# load-balancer.tf - THE FRONT DOOR: one web address for the whole site, shared by the 2 servers.
#
#   browser ──https──► CloudFront ──80 + the door key──► the load balancer (public subnets, zone a + b)
#                                                             │  sends each visit to a HEALTHY server, one after the other
#                                                             ▼
#                                        server 1 (zone a)  or  server 2 (zone b)   ──8000── the app in its Docker box
#
#   The load balancer = the reception desk.  The target group = the desk's list of servers, and how it
#   checks them (every 15 seconds: "GET /api/health - are you OK?").  The listener = the rule
#   "a visit on port 80 WITH our CloudFront's door key → hand it to someone on the list" (https.tf).
#   A server that stops answering is taken off the list in about 30 seconds; the other one takes every visit.
#   The Auto Scaling group (servers.tf) puts its servers on the list by itself - also the new ones.
#
# Cost: about $0.85 a day while it exists (the load balancer + its 2 public addresses, plus a tiny bit per
#       visit). `terraform destroy` removes it.
#
# Used by:  servers.tf (the Auto Scaling group joins the target group), https.tf (CloudFront sends the visits
#           here), outputs.tf (its own address), monitoring-*.tf (its numbers)
# Uses:     network.tf (the VPC, the public subnets), security-groups.tf (the load balancer's guard),
#           https.tf (the door key), setup.tf (var.project, local.app_port),
#           ../backend/api/health_route.py (the health check)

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
  # up to 30 seconds - instead of the default 5 minutes, so updates and destroy stay quick.
  deregistration_delay = 30

  # Not "sticky": each visit may go to either server. That's fine - the History lives in the shared database,
  # so both servers know every browser's emails.

  tags = { Name = "${var.project}-servers" }
}

# The door on port 80, plain http (https here would need our own domain name + a certificate).
#   https on  (setup.tf: https_through_cloudfront): CloudFront ↔ load balancer is http, the visitor ↔ CloudFront
#             part is https; a visit WITHOUT our CloudFront's door key → 403 (the rule below lets the rest in)
#   https off: every visit → the list of servers
resource "aws_lb_listener" "http" {
  load_balancer_arn = aws_lb.main.arn
  port              = 80
  protocol          = "HTTP"

  default_action {
    type             = var.https_through_cloudfront ? "fixed-response" : "forward"
    target_group_arn = var.https_through_cloudfront ? null : aws_lb_target_group.servers.arn

    dynamic "fixed_response" {
      for_each = var.https_through_cloudfront ? [1] : []
      content {
        content_type = "text/plain"
        message_body = "Forbidden - use the site's https address."
        status_code  = "403"
      }
    }
  }

  tags = { Name = "${var.project}-http" }
}

# The rule at the door (only with https on): a visit carrying OUR CloudFront's door key (https.tf) → the list
# of servers. Only CloudFront can reach this door at all (its guard, security-groups.tf); only ours knows the key.
resource "aws_lb_listener_rule" "from_our_cloudfront" {
  count        = var.https_through_cloudfront ? 1 : 0
  listener_arn = aws_lb_listener.http.arn
  priority     = 1

  condition {
    http_header {
      http_header_name = local.door_key_header
      values           = [random_password.door_key[0].result]
    }
  }

  action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.servers.arn
  }

  tags = { Name = "${var.project}-from-our-cloudfront" }
}
