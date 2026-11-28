# servers.tf - the 2 SERVERS (EC2) that run our Docker box, kept alive by an Auto Scaling group.
#
#   The launch template = the "job description" every server is made from: Amazon Linux 2023 (ARM),
#   t4g.micro, the badge (server-permissions.tf), the servers' guard (security-groups.tf), no public
#   address, an encrypted disk, and the first-day checklist (server-startup.sh).
#   The Auto Scaling group = the "agency": ALWAYS 2 servers, one in each private subnet (zone a, zone b).
#   If one dies, AWS makes a new one by itself. When the job description changes (new code = a new box,
#   or a new Amazon Linux), `terraform apply` replaces the servers ONE AT A TIME - one keeps working.
#
#   The Auto Scaling group puts every server it makes on the load balancer's list (load-balancer.tf),
#   and a server whose APP stops answering the load balancer is replaced too - not only a dead machine.
#
# Cost: about $0.45 a day for the 2 servers.
# Used by:  monitoring-alarms.tf, monitoring-dashboard.tf
# Uses:     server-startup.sh, server-permissions.tf, security-groups.tf, network.tf, database.tf,
#           container-registry.tf, load-balancer.tf (the list of servers), monitoring-logs.tf (the log books), setup.tf

# The newest Amazon Linux 2023 for ARM servers - AWS keeps its ID in this public setting.
data "aws_ssm_parameter" "amazon_linux" {
  name = "/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-arm64"
}

resource "aws_launch_template" "servers" {
  name                   = "${var.project}-servers"
  description            = "The job description of every Mail Detector server"
  image_id               = data.aws_ssm_parameter.amazon_linux.insecure_value # a public ID, not a secret
  instance_type          = "t4g.micro"                                        # the smallest ARM server: 2 CPUs, 1 GB
  update_default_version = true

  iam_instance_profile {
    name = aws_iam_instance_profile.servers.name # the badge
  }

  vpc_security_group_ids = [aws_security_group.servers.id] # the guard: only the load balancer gets in

  # A t4g.micro may use 10% of its CPUs for free. "unlimited" (AWS's normal for t4g - written here so it's
  # a choice, not a hidden default): above that the server is NEVER slowed down; if it stays above for
  # long, the extra costs $0.04 per CPU-hour. The alarm cpu-extra-cost (monitoring-alarms.tf) warns early.
  credit_specification {
    cpu_credits = "unlimited"
  }

  # The badge's pickup point inside the server (the "metadata service"):
  metadata_options {
    http_endpoint               = "enabled"
    http_tokens                 = "required" # only the safe kind of request (IMDSv2) - blocks a known trick
    http_put_response_hop_limit = 1          # answers go ONE step only: the server itself, NOT the box
  }                                          # → the app's box can never use the badge

  block_device_mappings {
    device_name = "/dev/xvda"
    ebs {
      volume_size           = 8 # GB - the system + Docker + our box
      volume_type           = "gp3"
      encrypted             = true
      delete_on_termination = true # the disk goes with the server - no paid leftovers
    }
  }

  user_data = base64encode(templatefile("${path.module}/server-startup.sh", { # → server-startup.sh
    region          = var.region
    image_uri       = local.image_uri
    database_host   = aws_db_instance.main.address
    database_port   = local.database_port
    database_name   = local.database_name
    main_secret_arn = aws_db_instance.main.master_user_secret[0].secret_arn
    app_secret_arn  = aws_secretsmanager_secret.app_user.arn
    app_port        = local.app_port
    # the app believes "X-Forwarded-For" (the visitor's address) only from these: our network (the load
    # balancer) + CloudFront's addresses (https.tf) - so the address CloudFront saw is the one in the logs
    believed_forwarders = join(",", concat([aws_vpc.main.cidr_block],
    sort([for entry in data.aws_ec2_managed_prefix_list.cloudfront.entries : entry.cidr])))
    # step 7: where the logs and numbers go (monitoring-logs.tf)
    app_log_group     = aws_cloudwatch_log_group.app.name
    startup_log_group = aws_cloudwatch_log_group.startup.name
    metrics_namespace = local.metrics_namespace
  }))

  # Tags for the servers and their disks (the Auto Scaling group makes them, so they need their own).
  tag_specifications {
    resource_type = "instance"
    tags          = { Name = "${var.project}-server", Project = var.project, ManagedBy = "terraform" }
  }
  tag_specifications {
    resource_type = "volume"
    tags          = { Name = "${var.project}-server-disk", Project = var.project, ManagedBy = "terraform" }
  }

  tags = { Name = "${var.project}-servers" }
}

resource "aws_autoscaling_group" "servers" {
  name                = "${var.project}-servers"
  min_size            = 2
  max_size            = 2
  desired_capacity    = 2
  vpc_zone_identifier = aws_subnet.private[*].id # one server per private subnet: zone a + zone b

  launch_template {
    id      = aws_launch_template.servers.id
    version = aws_launch_template.servers.latest_version
  }

  # Every server joins the load balancer's list (load-balancer.tf) - also the new ones AWS makes later.
  target_group_arns = [aws_lb_target_group.servers.arn]

  # Is a server healthy? "Does the APP answer the load balancer's check" (/api/health) - not only "is the
  # machine on". A server that keeps failing it is replaced by AWS by itself.
  health_check_type         = "ELB"
  health_check_grace_period = 300 # seconds a new server gets to start (Docker, the box, the setup) before it's judged

  # The FIRST apply waits until both servers are healthy on the load balancer's list - so when it says
  # "Apply complete", the website already works.
  min_elb_capacity = 2

  # A new job description → replace the servers one at a time (at least half = 1 server always up).
  # Each new server must pass the load balancer's check before the next old one goes → the site never stops.
  instance_refresh {
    strategy = "Rolling"
    preferences {
      min_healthy_percentage = 50
      instance_warmup        = 180 # seconds to wait for a new server before replacing the next one
    }
  }

  force_delete = true # destroy doesn't wait for the servers to stop politely

  # The group's own numbers for the dashboard ("servers wanted / running / starting / stopping") - free.
  enabled_metrics = [
    "GroupDesiredCapacity", "GroupInServiceInstances", "GroupPendingInstances",
    "GroupTerminatingInstances", "GroupTotalInstances",
  ]
  metrics_granularity = "1Minute"

  # If a launch fails for a moment, AWS tries again by itself - so Terraform keeps waiting (up to 10 minutes)
  # instead of giving up at the first failure. (It happened once: AWS's own Auto Scaling helper role was made
  # 5 seconds before the first launch and wasn't ready yet; the second try a minute later worked.)
  ignore_failed_scaling_activities = true

  # The Auto Scaling group itself doesn't get the provider's default tags - so here.
  tag {
    key                 = "Project"
    value               = var.project
    propagate_at_launch = false # the servers get theirs from the launch template
  }
  tag {
    key                 = "ManagedBy"
    value               = "terraform"
    propagate_at_launch = false
  }

  # The box must be on the shelf, the badge's list ready, and the door's rule in place (so the health
  # checks really run) before the first server starts.
  depends_on = [
    terraform_data.app_image, aws_iam_role_policy.servers, aws_iam_role_policy_attachment.session_manager,
    aws_lb_listener.http,
  ]
}
